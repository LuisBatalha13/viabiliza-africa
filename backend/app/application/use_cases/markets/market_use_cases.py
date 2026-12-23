"""Casos de uso do módulo ViabilizA+ Markets (Angola BODIVA + SADC & África)."""

from __future__ import annotations

from datetime import datetime, timezone
from statistics import median
from typing import Any
from uuid import UUID

from app.application.services import fx_service
from app.application.services.ipo_entitlement import IpoEntitlementService
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.ipo.ipo_use_cases import _serialize_mandate
from app.domain.catalog.sadc_markets_seed import MARKET_EXCHANGES
from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import EntityNotFoundError, ValidationError
from app.domain.financial.market_analytics import (
    build_company_ohlc_series,
    build_exchange_liquidity_and_hhi,
    build_issuer_360_analytics,
    build_proprietary_indices,
)
from app.domain.repositories.fx_rate_repository import IFxRateRepository
from app.domain.repositories.ipo_mandate_repository import IIpoMandateRepository
from app.domain.repositories.market_repository import IMarketRepository
from app.infrastructure.financial.ipo_valuation_engine import compute_ipo_valuation
from app.infrastructure.market_data.market_feed_adapter import (
    parse_bodiva_bulletin_file,
    sync_bodiva_bna_daily_feed,
    sync_yahoo_delayed_quotes,
)


def _mean(vals: list[float]) -> float:
    return round(sum(vals) / len(vals), 2) if vals else 0.0


def _repo_list_ohlcv(repo: Any, ticker: str) -> list[dict[str, Any]]:
    fn = getattr(repo, "list_ohlcv_history", None)
    return fn(ticker) if callable(fn) else []


def _repo_list_ohlcv_bulk(repo: Any, tickers: list[str]) -> dict[str, list[dict[str, Any]]]:
    fn = getattr(repo, "list_ohlcv_history_bulk", None)
    return fn(tickers) if callable(fn) else {}


def _repo_upsert_ohlcv(repo: Any, rows: list[dict[str, Any]]) -> int:
    fn = getattr(repo, "upsert_ohlcv_history", None)
    return int(fn(rows)) if callable(fn) else 0


def _median_clean(vals: list[float], default: float = 0.0) -> float:
    clean = [float(v) for v in vals if v is not None and float(v) > 0]
    return round(median(clean), 2) if clean else default


def _can_access_full_terminal(user: User, subscription_service: SubscriptionService, ipo_entitlement: IpoEntitlementService) -> bool:
    if user.role in (UserRole.ADMIN, UserRole.BANK, UserRole.FINANCIAL):
        return True
    if ipo_entitlement.has_ipo_access(user):
        return True
    plan = subscription_service.get_user_plan(user.id)
    features = plan.features or {}
    return bool(
        features.get("markets_terminal")
        or features.get("markets_full_access")
        or plan.code
        in (
            "markets_investor",
            "markets_institutional",
            "ipo_advisory",
            "enterprise",
            "academia_institutional",
            "government",
        )
    )


class GetMarketsOverviewUseCase:
    def __init__(
        self,
        market_repository: IMarketRepository,
        fx_rate_repository: IFxRateRepository,
        subscription_service: SubscriptionService,
        ipo_entitlement_service: IpoEntitlementService,
    ) -> None:
        self._markets = market_repository
        self._fx_repo = fx_rate_repository
        self._subs = subscription_service
        self._ipo_entitlement = ipo_entitlement_service

    def execute(
        self,
        *,
        user: User,
        exchange_code: str | None = None,
        sector: str | None = None,
        query: str | None = None,
        display_currency: str = "USD",
        index_horizon: str = "60S",
    ) -> dict[str, Any]:
        fx_service.ensure_db_fx_loaded(self._fx_repo)
        target_ccy = fx_service.normalize_currency(display_currency, default="USD")

        companies = self._markets.list_companies(exchange_code=exchange_code, sector=sector, query=query)
        has_filter = bool(
            (exchange_code and str(exchange_code).strip().upper() != "ALL")
            or (sector and str(sector).strip().upper() != "ALL")
            or (query and str(query).strip())
        )
        all_companies = self._markets.list_companies() if has_filter else companies
        yields = self._markets.list_sovereign_yields()

        enriched_companies: list[dict[str, Any]] = []
        total_mcap_display = 0.0
        for c in companies:
            src_ccy = str(c.get("currency") or "USD")
            mcap_native = float(c.get("market_cap") or 0.0)
            ev_native = float(c.get("enterprise_value") or 0.0)
            px_native = float(c.get("latest_price") or 0.0)
            mcap_conv = round(fx_service.convert_amount(mcap_native, src_ccy, target_ccy), 2)
            ev_conv = round(fx_service.convert_amount(ev_native, src_ccy, target_ccy), 2)
            px_conv = round(fx_service.convert_amount(px_native, src_ccy, target_ccy), 4)
            total_mcap_display += mcap_conv
            enriched_companies.append(
                {
                    **c,
                    "display_currency": target_ccy,
                    "price_display": px_conv,
                    "market_cap_display": mcap_conv,
                    "enterprise_value_display": ev_conv,
                }
            )

        # Estatísticas agregadas por bolsa + HHI concentração & liquidez (sobre todo o universo)
        hhi_map = build_exchange_liquidity_and_hhi(
            all_companies,
            target_ccy=target_ccy,
            convert_fn=fx_service.convert_amount,
        )
        exchange_stats: list[dict[str, Any]] = []
        for ex in MARKET_EXCHANGES:
            ex_rows = [r for r in all_companies if str(r.get("exchange_code") or "").upper() == ex["code"]]
            ex_mcap = sum(
                fx_service.convert_amount(float(r.get("market_cap") or 0.0), str(r.get("currency") or "USD"), target_ccy)
                for r in ex_rows
            )
            hhi_meta = hhi_map.get(ex["code"], {})
            exchange_stats.append(
                {
                    **ex,
                    "listed_count": len(ex_rows),
                    "total_market_cap_display": round(ex_mcap, 2),
                    "median_ev_ebitda": _median_clean([r.get("ev_ebitda") or 0.0 for r in ex_rows]),
                    "median_pe": _median_clean([r.get("pe_ratio") or 0.0 for r in ex_rows]),
                    "hhi": hhi_meta.get("hhi", 0),
                    "hhi_status": hhi_meta.get("hhi_status", "diversified"),
                    "top1_ticker": hhi_meta.get("top1_ticker", "—"),
                    "top1_weight_pct": hhi_meta.get("top1_weight_pct", 0.0),
                    "daily_turnover_display": hhi_meta.get("daily_turnover_display", 0.0),
                }
            )

        summary = {
            "total_companies": len(enriched_companies),
            "universe_total": len(all_companies),
            "display_currency": target_ccy,
            "total_market_cap_display": round(total_mcap_display, 2),
            "median_ev_ebitda": _median_clean([c.get("ev_ebitda") or 0.0 for c in enriched_companies], 5.2),
            "median_pe": _median_clean([c.get("pe_ratio") or 0.0 for c in enriched_companies], 9.4),
            "median_pbv": _median_clean([c.get("pbv_ratio") or 0.0 for c in enriched_companies], 1.6),
            "median_dividend_yield_pct": _median_clean([c.get("dividend_yield_pct") or 0.0 for c in enriched_companies], 5.8),
            "angola_otnr_5y_pct": next(
                (float(y["yield_pct"]) for y in yields if y.get("instrument_code") == "AO-OTNR-5Y"),
                19.65,
            ),
            "angola_otme_usd_pct": next(
                (float(y["yield_pct"]) for y in yields if y.get("instrument_code") == "AO-OTME-USD-5Y"),
                8.45,
            ),
        }

        idx_h = (index_horizon or "60S").strip().upper()
        # VFTA-DQ-001 / Sprint 12: carregar histórico real em TODOS os horizontes (paridade com market_routes.py)
        history_map = _repo_list_ohlcv_bulk(
            self._markets, [str(c.get("ticker") or "") for c in all_companies]
        )

        return {
            "has_full_access": _can_access_full_terminal(user, self._subs, self._ipo_entitlement),
            "has_ipo_access": self._ipo_entitlement.has_ipo_access(user),
            "display_currency": target_ccy,
            "fx_snapshot": fx_service.get_fx_snapshot(),
            "exchanges": exchange_stats,
            "indices": build_proprietary_indices(
                all_companies,
                yields,
                convert_fn=fx_service.convert_amount,
                horizon=idx_h,
                history_by_ticker=history_map,
            ),
            "summary": summary,
            "companies": enriched_companies,
            "sovereign_yields": yields,
            "disclaimer": (
                "Cotações JSE/Pan-Africanas via feed Yahoo Finance (Delayed 15m/EOD) e cotações BODIVA/SADC via "
                "Boletins Oficiais & Curadoria ViabilizA+ Markets para fins de Valuation e Análise Corporativa."
            ),
        }


class GetMarketCompanyDetailUseCase:
    def __init__(self, market_repository: IMarketRepository, fx_rate_repository: IFxRateRepository) -> None:
        self._markets = market_repository
        self._fx_repo = fx_rate_repository

    def execute(self, *, ticker: str, display_currency: str = "USD", horizon: str = "60S") -> dict[str, Any]:
        fx_service.ensure_db_fx_loaded(self._fx_repo)
        target_ccy = fx_service.normalize_currency(display_currency, default="USD")
        company = self._markets.get_company_by_ticker(ticker)
        if company is None:
            raise EntityNotFoundError("Empresa cotada", ticker)

        src_ccy = str(company.get("currency") or "USD")
        same_sector = [
            c
            for c in self._markets.list_companies(sector=company.get("sector"))
            if str(c.get("ticker")).upper() != str(company.get("ticker")).upper()
        ]
        yields = self._markets.list_sovereign_yields(country=company.get("country"))
        hist_bars = _repo_list_ohlcv(self._markets, ticker)
        ohlc = build_company_ohlc_series(
            company,
            target_ccy=src_ccy,
            convert_fn=fx_service.convert_amount,
            horizon=horizon,
            historical_bars=hist_bars,
        )
        analytics_360 = build_issuer_360_analytics(
            company,
            same_sector,
            yields,
            convert_fn=fx_service.convert_amount,
        )

        return {
            "company": {
                **company,
                "display_currency": target_ccy,
                "price_display": round(fx_service.convert_amount(float(company.get("latest_price") or 0.0), src_ccy, target_ccy), 4),
                "market_cap_display": round(fx_service.convert_amount(float(company.get("market_cap") or 0.0), src_ccy, target_ccy), 2),
                "ohlc_series": ohlc,
                "analytics_360": analytics_360,
            },
            "sector_peers": same_sector[:6],
            "country_sovereign_yields": yields,
        }


class GetSectorBenchmarksUseCase:
    def __init__(self, market_repository: IMarketRepository) -> None:
        self._markets = market_repository

    def execute(self, *, sector: str | None = None) -> dict[str, Any]:
        all_rows = self._markets.list_companies()
        yields = self._markets.list_sovereign_yields()
        bodiva_rows = [r for r in all_rows if r.get("exchange_code") == "BODIVA"]
        sadc_rows = [r for r in all_rows if r.get("country") in ("AO", "ZA", "MZ", "BW", "ZM", "NA", "MU")]

        sector_filter = (sector or "").strip().lower()
        sec_rows = [
            r for r in sadc_rows if str(r.get("sector") or "").strip().lower() == sector_filter
        ] if sector_filter else sadc_rows
        if not sec_rows:
            sec_rows = sadc_rows

        return {
            "bodiva_count": len(bodiva_rows),
            "sadc_count": len(sadc_rows),
            "bodiva_median_pe": _median_clean([r.get("pe_ratio") or 0.0 for r in bodiva_rows], 6.6),
            "bodiva_median_div_yield_pct": _median_clean([r.get("dividend_yield_pct") or 0.0 for r in bodiva_rows], 10.3),
            "sadc_median_ev_ebitda": _median_clean([r.get("ev_ebitda") or 0.0 for r in sec_rows], 5.1),
            "sadc_median_ebitda_margin_pct": _median_clean([r.get("ebitda_margin_pct") or 0.0 for r in sec_rows], 36.0),
            "sadc_median_roe_pct": _median_clean([r.get("roe_pct") or 0.0 for r in sec_rows], 20.5),
            "angola_bt_364d_pct": next((float(y["yield_pct"]) for y in yields if y.get("instrument_code") == "AO-BT-364D"), 17.85),
            "angola_otnr_5y_pct": next((float(y["yield_pct"]) for y in yields if y.get("instrument_code") == "AO-OTNR-5Y"), 19.65),
            "angola_otme_usd_5y_pct": next((float(y["yield_pct"]) for y in yields if y.get("instrument_code") == "AO-OTME-USD-5Y"), 8.45),
            "top_movers": sorted(
                sadc_rows,
                key=lambda x: abs(float(x.get("change_pct") or 0.0)),
                reverse=True,
            )[:5],
        }


class SyncMarketsLiveUseCase:
    def __init__(self, market_repository: IMarketRepository) -> None:
        self._markets = market_repository

    def execute(self, *, user: User) -> dict[str, Any]:
        if user.role not in (UserRole.ADMIN, UserRole.FINANCIAL, UserRole.BANK, UserRole.USER):
            raise ValidationError("Sem permissão para sincronizar cotações de mercado.")
        companies = self._markets.list_companies()
        yields = self._markets.list_sovereign_yields()
        updated_rows, meta = sync_yahoo_delayed_quotes(companies)
        ohlcv_rows = meta.pop("ohlcv_rows", [])
        if updated_rows:
            self._markets.upsert_companies(updated_rows)
        ohlcv_saved = _repo_upsert_ohlcv(self._markets, ohlcv_rows) if ohlcv_rows else 0
        bodiva_bna_meta = sync_bodiva_bna_daily_feed(companies, yields)
        return {
            **meta,
            "ohlcv_points_saved": ohlcv_saved,
            "bodiva_bna_sync": bodiva_bna_meta,
            "message": f"Sincronizadas {meta['synced_count']} cotações ao vivo (Delayed 15m/EOD · {ohlcv_saved} pts 5Y) + BODIVA/BNA ({bodiva_bna_meta['ao_fixed_income_instruments']} obrigações).",
        }


class ImportBodivaBulletinUseCase:
    def __init__(self, market_repository: IMarketRepository) -> None:
        self._markets = market_repository

    def execute(self, *, user: User, filename: str, raw_bytes: bytes) -> dict[str, Any]:
        if user.role not in (UserRole.ADMIN, UserRole.FINANCIAL, UserRole.BANK):
            raise ValidationError(
                "Apenas Administradores, Consultores Financeiros e Bancos podem importar boletins oficiais da BODIVA."
            )
        if not raw_bytes:
            raise ValidationError("Ficheiro vazio.")
        if len(raw_bytes) > 6 * 1024 * 1024:
            raise ValidationError("Boletim excede o limite de 6 MB.")

        companies = self._markets.list_companies(exchange_code="BODIVA")
        yields = self._markets.list_sovereign_yields()
        try:
            updated_rows, meta = parse_bodiva_bulletin_file(
                filename,
                raw_bytes,
                companies,
                existing_yields=yields,
            )
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        except Exception as exc:
            raise ValidationError("Boletim inválido ou ficheiro .csv/.xlsx corrompido.") from exc

        if updated_rows:
            self._markets.upsert_companies(updated_rows)
        ohlcv_rows = meta.pop("ohlcv_rows", [])
        ohlcv_saved = _repo_upsert_ohlcv(self._markets, ohlcv_rows) if ohlcv_rows else 0
        meta["ohlcv_points_saved"] = ohlcv_saved
        updated_yields = meta.pop("updated_yields", [])
        if updated_yields:
            self._markets.upsert_sovereign_yields(updated_yields)
        return meta


class ApplyMarketPeersToIpoUseCase:
    """Importa múltiplos reais & beta de empresas cotadas + taxa soberana Rf para um Mandato IPO."""

    def __init__(
        self,
        market_repository: IMarketRepository,
        ipo_mandate_repository: IIpoMandateRepository,
        ipo_entitlement_service: IpoEntitlementService,
    ) -> None:
        self._markets = market_repository
        self._mandates = ipo_mandate_repository
        self._entitlement = ipo_entitlement_service

    def execute(
        self,
        *,
        user: User,
        mandate_id: UUID,
        tickers: list[str],
        sovereign_instrument_code: str | None = None,
        apply_sector_beta: bool = True,
    ) -> dict[str, Any]:
        self._entitlement.ensure_can_access_ipo(user)
        mandate = self._mandates.find_by_id(mandate_id)
        if mandate is None:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        if user.role != UserRole.ADMIN and mandate.owner_id != user.id:
            raise ValidationError("Sem permissão para alterar este mandato IPO.")

        clean_tickers = [str(t).strip().upper() for t in tickers if str(t).strip()]
        if not clean_tickers:
            raise ValidationError("Seleccione pelo menos 1 empresa cotada em ViabilizA+ Markets.")

        selected_companies: list[dict[str, Any]] = []
        for tk in clean_tickers:
            comp = self._markets.get_company_by_ticker(tk)
            if comp is not None:
                selected_companies.append(comp)
        if not selected_companies:
            raise ValidationError("Nenhum dos tickers seleccionados foi encontrado no catálogo de mercados.")

        peers_payload = [
            {
                "name": f"{c['company_name']} ({c['ticker']})",
                "ticker": c["ticker"],
                "exchange": c["exchange_code"],
                "ev_ebitda": float(c.get("ev_ebitda") or 5.5),
                "ev_revenue": float(c.get("ev_revenue") or 1.4),
                "pe": float(c.get("pe_ratio") or 10.0),
                "peg": float(c.get("peg_ratio") or 1.0),
                "pbv": float(c.get("pbv_ratio") or 1.5),
                "psales": float(c.get("psales_ratio") or 1.2),
                "beta": float(c.get("beta") or 1.0),
                "source": c.get("source_provider") or "ViabilizA+ Markets",
            }
            for c in selected_companies
        ]

        v_inputs = dict(mandate.valuation_inputs or {})
        v_inputs["peers"] = peers_payload
        macro = dict(v_inputs.get("macro") or {})

        applied_rf: float | None = None
        if sovereign_instrument_code:
            code_u = sovereign_instrument_code.strip().upper()
            yields = self._markets.list_sovereign_yields()
            match_y = next((y for y in yields if str(y.get("instrument_code")).upper() == code_u), None)
            if match_y is not None:
                applied_rf = float(match_y["yield_pct"])
                macro["risk_free_rate_pct"] = round(applied_rf, 2)
                macro["sovereign_benchmark_code"] = code_u

        applied_beta: float | None = None
        if apply_sector_beta:
            betas = [float(c.get("beta") or 1.0) for c in selected_companies if float(c.get("beta") or 0) > 0]
            if betas:
                applied_beta = round(sum(betas) / len(betas), 2)
                macro["beta_unlevered"] = applied_beta

        v_inputs["macro"] = macro
        mandate.valuation_inputs = v_inputs

        result = compute_ipo_valuation(
            company_name=mandate.company_name,
            exchange_code=mandate.exchange_code,
            country=mandate.country,
            currency=mandate.currency,
            sector=mandate.sector,
            is_fintech=mandate.is_fintech,
            historical_financials=mandate.historical_financials,
            valuation_inputs=mandate.valuation_inputs,
            readiness_checklist=mandate.readiness_checklist,
        )
        mandate.last_valuation_result = result
        mandate.last_calculated_at = datetime.now(timezone.utc)
        saved = self._mandates.update(mandate)

        return {
            "mandate": _serialize_mandate(saved),
            "imported_peers_count": len(peers_payload),
            "applied_risk_free_pct": applied_rf,
            "applied_beta": applied_beta,
        }
