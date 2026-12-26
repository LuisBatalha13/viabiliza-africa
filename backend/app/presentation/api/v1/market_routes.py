"""Rotas REST do módulo ViabilizA+ Markets (Angola BODIVA + SADC & África)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import csv
import io
import math
import re
import time
from typing import Any
from uuid import UUID

from flask import Blueprint, Response, g, jsonify, request, send_file

from app.application.services import fx_service
from app.application.services.market_alert_evaluator import evaluate_market_alerts_for_container
from app.application.use_cases.subscriptions.public_plans import _catalog_fallback_plan, to_public_plan_output
from app.di.container import Container
from app.domain.catalog.plan_commercial_pricing import MARKETS_PLAN_CODES
from app.domain.catalog.market_research_catalog import get_institutional_research_briefs
from app.domain.catalog.sadc_markets_seed import MARKET_EXCHANGES, get_bna_reference_rates
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthorizationError, ValidationError
from app.domain.financial.market_analytics import (
    build_bond_coupon_calendar,
    build_company_ohlc_series,
    build_exchange_liquidity_and_hhi,
    build_issuer_360_analytics,
    build_ivab_methodology_spec,
    build_market_session_summary,
    build_order_book_depth,
    build_proprietary_indices,
    compare_sovereign_instruments,
    compute_bodiva_trading_costs,
    fit_nelson_siegel_curve,
)
from app.domain.financial.portfolio_optimizer import (
    compute_portfolio_backtest,
    default_angola_sadc_portfolio_template,
    optimize_markowitz_portfolio,
)
from app.infrastructure.pdf.portfolio_markowitz_pdf import generate_portfolio_markowitz_pdf
from app.infrastructure.pdf.sovereign_compare_pdf import generate_sovereign_compare_pdf
from app.presentation.decorators.rbac import require_auth, require_roles

markets_bp = Blueprint("markets", __name__, url_prefix="/api/v1/markets")
public_markets_bp = Blueprint("public_markets", __name__, url_prefix="/api/v1/public/markets")


_LONG_HORIZONS = {"6M", "1A", "YTD", "MAX_IPO", "MAX", "ALL", "IPO"}


def _safe_list_ohlcv(repo: Any, ticker: str) -> list[dict[str, Any]]:
    fn = getattr(repo, "list_ohlcv_history", None)
    if not callable(fn):
        return []
    try:
        return fn(ticker) or []
    except Exception:
        return []


def _safe_list_ohlcv_bulk(repo: Any, tickers: list[str]) -> dict[str, list[dict[str, Any]]]:
    fn = getattr(repo, "list_ohlcv_history_bulk", None)
    if not callable(fn):
        return {}
    try:
        return fn(tickers) or {}
    except Exception:
        return {}


def _build_indices_for_horizon(repo: Any, companies: list[dict[str, Any]], yields: list[dict[str, Any]], horizon: str) -> list[dict[str, Any]]:
    h_u = (horizon or "60S").strip().upper()
    # VFTA-DQ-001 / Sprint 12: carregar histórico real em TODOS os horizontes (sem descartar em 5S/1M/60S)
    hist_map = _safe_list_ohlcv_bulk(repo, [str(c.get("ticker") or "") for c in companies])
    return build_proprietary_indices(
        companies,
        yields,
        convert_fn=fx_service.convert_amount,
        horizon=h_u,
        history_by_ticker=hist_map,
    )


@markets_bp.get("/overview")
@require_auth
def get_markets_overview():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.get_markets_overview_use_case.execute(
        user=g.current_user,
        exchange_code=request.args.get("exchange"),
        sector=request.args.get("sector"),
        query=request.args.get("q"),
        display_currency=request.args.get("currency") or "USD",
        index_horizon=request.args.get("index_horizon") or request.args.get("horizon") or "60S",
    )
    return jsonify(res), 200


@markets_bp.get("/companies/<string:ticker>")
@require_auth
def get_market_company_detail(ticker: str):
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.get_market_company_detail_use_case.execute(
        ticker=ticker,
        display_currency=request.args.get("currency") or "USD",
        horizon=request.args.get("horizon") or "60S",
    )
    return jsonify(res), 200


@markets_bp.get("/companies/<string:ticker>/ohlcv")
@require_auth
def get_market_company_ohlcv(ticker: str):
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    norm = ticker.strip().upper()
    comp = container.market_repository.get_company_by_ticker(norm)
    if comp is None:
        return jsonify({"error": {"code": "not_found", "message": f"Emitente {norm} não encontrado."}}), 404
    target_ccy = fx_service.normalize_currency(
        request.args.get("currency") or str(comp.get("currency") or "AOA"),
        default="AOA",
    )
    horizon = (request.args.get("horizon") or "60S").strip().upper()
    if horizon not in ("5S", "1M", "60S"):
        _require_markets_terminal_access(container, g.current_user)
    hist_bars = _safe_list_ohlcv(container.market_repository, norm)
    ohlc = build_company_ohlc_series(
        comp,
        target_ccy=target_ccy,
        convert_fn=fx_service.convert_amount,
        horizon=horizon,
        historical_bars=hist_bars,
    )
    return jsonify({"ticker": norm, "ohlc_series": ohlc}), 200


@markets_bp.get("/indices")
@require_auth
def get_market_proprietary_indices():
    """Retorna a família completa de índices proprietários iViabilizA+ (AOA, USD, SADC, OT-NR) & HHI."""
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    h_u = (request.args.get("horizon") or "60S").strip().upper()
    if h_u not in ("5S", "1M", "60S"):
        _require_markets_terminal_access(container, g.current_user)
    target_ccy = fx_service.normalize_currency(request.args.get("currency") or "AOA", default="AOA")
    companies = container.market_repository.list_companies()
    yields = container.market_repository.list_sovereign_yields()
    indices = _build_indices_for_horizon(container.market_repository, companies, yields, h_u)
    hhi = build_exchange_liquidity_and_hhi(
        companies,
        target_ccy=target_ccy,
        convert_fn=fx_service.convert_amount,
    )
    return jsonify(
        {
            "horizon": h_u,
            "display_currency": target_ccy,
            "indices": indices,
            "exchange_hhi": hhi,
            "vfta_meta": {
                "formula_id": "VFTA-FIN-IVAB-EQ-001",
                "methodology_version": "VFTA-iVAB-2.0.0",
                "document_code": "VAB-MKT-METH-iVAB-2026.2",
                "quality_class": "D4",
                "validation_status": "validated",
            },
        }
    ), 200


@markets_bp.get("/sector-benchmarks")
@require_auth
def get_sector_benchmarks():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.get_sector_benchmarks_use_case.execute(sector=request.args.get("sector"))
    return jsonify(res), 200


_SYNC_COOLDOWN_SEC = 60.0
_LAST_SYNC_BY_USER: dict[str, float] = {}


def _require_markets_terminal_access(container: Container, user) -> None:
    if user.role in (UserRole.ADMIN, UserRole.BANK, UserRole.FINANCIAL):
        return
    ipo_ent = getattr(container, "ipo_entitlement_service", None)
    if ipo_ent is not None and ipo_ent.has_ipo_access(user):
        return
    sub_svc = getattr(container, "subscription_service", None)
    if sub_svc is not None:
        plan = sub_svc.get_user_plan(user.id)
        feats = getattr(plan, "features", None) or {}
        if feats.get("markets_terminal") or feats.get("markets_full_access") or getattr(plan, "code", None) in (
            "markets_investor",
            "markets_institutional",
            "ipo_advisory",
            "enterprise",
            "academia_institutional",
            "government",
        ):
            return
    raise AuthorizationError(
        "Funcionalidade exclusiva do Terminal ViabilizA+ Markets. Active um Passe 24h–7d ou subscrição em /planos."
    )


def _enforce_sync_cooldown(user, *, scope: str) -> None:
    if user.role == UserRole.ADMIN:
        return
    key = f"{scope}:{user.id}"
    now = time.monotonic()
    prev = _LAST_SYNC_BY_USER.get(key)
    if prev is not None and (now - prev) < _SYNC_COOLDOWN_SEC:
        wait_s = int(_SYNC_COOLDOWN_SEC - (now - prev)) + 1
        raise ValidationError(f"Aguarde {wait_s}s antes de nova sincronização manual de mercado.")
    if len(_LAST_SYNC_BY_USER) >= 512:
        cutoff = now - 3600.0
        for stale_k in [k for k, ts in _LAST_SYNC_BY_USER.items() if ts < cutoff]:
            _LAST_SYNC_BY_USER.pop(stale_k, None)
        if len(_LAST_SYNC_BY_USER) >= 512:
            _LAST_SYNC_BY_USER.pop(next(iter(_LAST_SYNC_BY_USER)), None)
    _LAST_SYNC_BY_USER[key] = now


@markets_bp.post("/sync")
@require_auth
def sync_markets_live():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    _enforce_sync_cooldown(g.current_user, scope="markets_sync")
    res = container.sync_markets_live_use_case.execute(user=g.current_user)
    return jsonify(res), 200


@markets_bp.post("/import-bodiva-bulletin")
@require_auth
def import_bodiva_bulletin():
    if "file" not in request.files:
        raise ValidationError("Anexe um ficheiro .csv ou .xlsx exportado do portal da BODIVA.")
    up = request.files["file"]
    from app.infrastructure.security.input_sanitizers import read_upload_bounded

    try:
        raw_bytes = read_upload_bounded(up, max_bytes=6 * 1024 * 1024)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.import_bodiva_bulletin_use_case.execute(
        user=g.current_user,
        filename=up.filename or "bodiva_boletim.csv",
        raw_bytes=raw_bytes,
    )
    return jsonify(res), 200


@markets_bp.post("/ipo-mandates/<uuid:mandate_id>/apply-peers")
@require_auth
def apply_market_peers_to_ipo(mandate_id: UUID):
    body = request.get_json(silent=True) or {}
    tickers = body.get("tickers") or []
    sovereign_code = body.get("sovereign_instrument_code")
    apply_beta = bool(body.get("apply_sector_beta", True))
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.apply_market_peers_to_ipo_use_case.execute(
        user=g.current_user,
        mandate_id=mandate_id,
        tickers=tickers if isinstance(tickers, list) else [],
        sovereign_instrument_code=str(sovereign_code).strip() if sovereign_code else None,
        apply_sector_beta=apply_beta,
    )
    return jsonify(res), 200


# ── Africa Economic Observatory (AEO) & Policy Intelligence Engine ─────────────


@markets_bp.get("/aeo/overview")
@require_auth
def get_aeo_overview():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.get_aeo_overview_use_case.execute(
        country_code=request.args.get("country") or "AO",
        region=request.args.get("region"),
    )
    return jsonify(res), 200


@markets_bp.post("/aeo/sync")
@require_auth
def sync_aeo_world_bank():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    _enforce_sync_cooldown(g.current_user, scope="aeo_sync")
    res = container.sync_aeo_world_bank_use_case.execute(user=g.current_user)
    return jsonify(res), 200


@markets_bp.post("/aeo/simulate")
@require_auth
def simulate_aeo_policy():
    body = request.get_json(silent=True) or {}
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    vat_raw = body.get("new_vat_rate_pct")
    cit_raw = body.get("new_cit_rate_pct")
    new_vat = _safe_finite_float(vat_raw, "new_vat_rate_pct", min_val=0.0, max_val=50.0) if vat_raw not in (None, "") else None
    new_cit = _safe_finite_float(cit_raw, "new_cit_rate_pct", min_val=0.0, max_val=60.0) if cit_raw not in (None, "") else None
    rate_bps = _safe_finite_float(body.get("policy_rate_delta_bps"), "policy_rate_delta_bps", min_val=-2000.0, max_val=2000.0, default=0.0)
    fx_dep = _safe_finite_float(body.get("fx_depreciation_pct"), "fx_depreciation_pct", min_val=-50.0, max_val=200.0, default=0.0)
    tariff_d = _safe_finite_float(body.get("import_tariff_delta_pct"), "import_tariff_delta_pct", min_val=-50.0, max_val=100.0, default=0.0)
    res = container.simulate_aeo_policy_use_case.execute(
        country_code=str(body.get("country_code") or "AO"),
        new_vat_rate_pct=new_vat,
        new_cit_rate_pct=new_cit,
        policy_rate_delta_bps=rate_bps,
        fx_depreciation_pct=fx_dep,
        import_tariff_delta_pct=tariff_d,
        user=g.current_user,
    )
    return jsonify(res), 200


@markets_bp.post("/aeo/alerts")
@require_auth
def create_aeo_alert():
    body = request.get_json(silent=True) or {}
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.create_aeo_alert_use_case.execute(user=g.current_user, payload=body)
    return jsonify(res), 201


@markets_bp.get("/aeo/outlook-pdf")
@require_auth
def export_aeo_outlook_pdf():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    pdf_bytes, fname = container.export_aeo_outlook_pdf_use_case.execute(
        country_code=request.args.get("country") or "AO",
        language=request.args.get("language") or "pt",
        user=g.current_user,
    )
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=fname,
    )


@markets_bp.post("/aeo/apply-to-ipo/<uuid:mandate_id>")
@require_auth
def apply_aeo_macro_to_ipo(mandate_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.apply_aeo_macro_to_ipo_use_case.execute(
        user=g.current_user,
        mandate_id=mandate_id,
        country_code=str(body.get("country_code") or "AO"),
    )
    return jsonify(res), 200


# ── Sprint 3: Watchlist, Alertas Pós-Fecho, Comparador OT-NR PDF & Calculadora BODIVA ──

_VALID_ALERT_TYPES = {
    "price_above",
    "price_below",
    "change_pct_abs_gte",
    "yield_above",
    "fx_usd_aoa_above",
}


def _safe_finite_float(
    raw: object,
    field: str,
    *,
    min_val: float | None = None,
    max_val: float | None = None,
    default: float | None = None,
) -> float:
    if raw is None or raw == "":
        if default is not None:
            return default
        raise ValidationError(f"Campo '{field}' é obrigatório.")
    try:
        val = float(raw)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Campo '{field}' inválido.") from exc
    if not math.isfinite(val):
        raise ValidationError(f"Campo '{field}' deve ser um número finito.")
    if min_val is not None and val < min_val:
        raise ValidationError(f"Campo '{field}' deve ser ≥ {min_val}.")
    if max_val is not None and val > max_val:
        raise ValidationError(f"Campo '{field}' deve ser ≤ {max_val}.")
    return val


def _alert_quota_for_user(container: Container, user) -> int:
    if user.role in (UserRole.ADMIN, UserRole.BANK, UserRole.FINANCIAL):
        return 250
    try:
        plan = container.subscription_service.get_user_plan(user.id)
        if plan.code in ("enterprise", "ipo_advisory", "government"):
            return 250
        if plan.code in ("markets_institutional", "academia_institutional"):
            return 100
    except Exception:
        pass
    return 25


def _csv_cell(val: Any) -> Any:
    if isinstance(val, str):
        stripped = val.lstrip()
        if stripped.startswith(("=", "+", "-", "@", "\t", "\r")):
            return f"'{val}"
    return val


def _live_usd_aoa(fx_snapshot: dict[str, Any]) -> float:
    rates = fx_snapshot.get("rates") or fx_snapshot.get("rates_vs_usd") or {}
    try:
        v = float(rates.get("AOA") or 915.0)
        return v if math.isfinite(v) and v > 0 else 915.0
    except (TypeError, ValueError):
        return 915.0


@markets_bp.get("/watchlist")
@require_auth
def get_market_watchlist():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    res = container.market_repository.list_watchlist(g.current_user.id)
    return jsonify(res), 200


@markets_bp.post("/watchlist")
@require_auth
def add_market_watchlist():
    body = request.get_json(silent=True) or {}
    ticker = str(body.get("ticker") or "").strip().upper()
    if len(ticker) < 2:
        raise ValidationError("Indique o ticker da cotada.")
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    if container.market_repository.get_company_by_ticker(ticker) is None:
        raise ValidationError(f"Emitente '{ticker}' não encontrado no universo ViabilizA+ Markets.")
    wl_state = container.market_repository.list_watchlist(g.current_user.id)
    if wl_state.get("migration_required"):
        raise ValidationError("Migração Supabase 068 pendente para activar a Watchlist persistente.")
    item = container.market_repository.add_watchlist_item(
        g.current_user.id,
        ticker,
        notes=body.get("notes"),
    )
    return jsonify({"item": item}), 201


@markets_bp.delete("/watchlist/<string:ticker>")
@require_auth
def delete_market_watchlist(ticker: str):
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    container.market_repository.remove_watchlist_item(g.current_user.id, ticker)
    return jsonify({"deleted": True, "ticker": ticker.upper()}), 200


@markets_bp.get("/alerts")
@require_auth
def list_market_alerts():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    res = container.market_repository.list_price_alerts(user_id=g.current_user.id)
    quota = _alert_quota_for_user(container, g.current_user)
    return jsonify({**res, "quota_limit": quota}), 200


@markets_bp.post("/alerts")
@require_auth
def create_market_alert():
    body = request.get_json(silent=True) or {}
    target_code = str(body.get("target_code") or "").strip().upper()
    alert_type = str(body.get("alert_type") or "").strip().lower()
    if len(target_code) < 2 or alert_type not in _VALID_ALERT_TYPES:
        raise ValidationError("Indique target_code e alert_type válido.")
    threshold = _safe_finite_float(
        body.get("threshold_value"),
        "threshold_value",
        min_val=0.0001,
        max_val=1_000_000_000_000.0,
    )

    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    if alert_type in ("price_above", "price_below", "change_pct_abs_gte"):
        if container.market_repository.get_company_by_ticker(target_code) is None:
            raise ValidationError(f"Ticker '{target_code}' não encontrado para alerta de preço.")
    elif alert_type == "yield_above":
        yields_map = {str(y.get("instrument_code") or "").upper() for y in (container.market_repository.list_sovereign_yields() or [])}
        if target_code not in yields_map:
            raise ValidationError(f"Título soberano '{target_code}' não encontrado para alerta de yield.")
    existing = container.market_repository.list_price_alerts(user_id=g.current_user.id, active_only=True)
    if existing.get("migration_required"):
        raise ValidationError("Migração Supabase 068 pendente para activar os Alertas Pós-Fecho.")
    quota = _alert_quota_for_user(container, g.current_user)
    if len(existing.get("items") or []) >= quota:
        raise ValidationError(
            f"Limite de {quota} alertas atingido para o seu plano actual."
        )

    item = container.market_repository.create_price_alert(
        user_id=g.current_user.id,
        target_code=target_code,
        alert_type=alert_type,
        threshold_value=threshold,
    )
    return jsonify({"item": item, "quota_limit": quota}), 201


@markets_bp.delete("/alerts/<uuid:alert_id>")
@require_auth
def delete_market_alert(alert_id: UUID):
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    container.market_repository.delete_price_alert(user_id=g.current_user.id, alert_id=alert_id)
    return jsonify({"deleted": True}), 200


@markets_bp.post("/alerts/evaluate")
@require_auth
def evaluate_my_market_alerts():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    res = evaluate_market_alerts_for_container(container, user_id=g.current_user.id)
    return jsonify(res), 200


@markets_bp.post("/sovereign/compare")
@require_auth
def compare_sovereign_debt():
    body = request.get_json(silent=True) or {}
    codes = body.get("codes") or []
    inf = _safe_finite_float(body.get("aoa_inflation_pct"), "aoa_inflation_pct", min_val=-20.0, max_val=300.0, default=18.5)
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    yields = container.market_repository.list_sovereign_yields()
    res = compare_sovereign_instruments(
        yields,
        codes if isinstance(codes, list) else [],
        aoa_inflation_pct=inf,
    )
    return jsonify(res), 200


@markets_bp.post("/sovereign/compare-pdf")
@require_auth
def export_sovereign_compare_pdf():
    body = request.get_json(silent=True) or {}
    codes = body.get("codes") or []
    inf = _safe_finite_float(body.get("aoa_inflation_pct"), "aoa_inflation_pct", min_val=-20.0, max_val=300.0, default=18.5)
    lang = str(body.get("language") or "pt")
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    yields = container.market_repository.list_sovereign_yields()
    comparison = compare_sovereign_instruments(
        yields,
        codes if isinstance(codes, list) else [],
        aoa_inflation_pct=inf,
    )
    user_label = getattr(g.current_user, "full_name", None) or getattr(g.current_user, "email", None)
    pdf_bytes, fname = generate_sovereign_compare_pdf(
        comparison,
        language=lang,
        user_label=user_label,
    )
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=fname,
    )


@markets_bp.post("/bodiva-cost-calculator")
@require_auth
def calculate_bodiva_costs():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    body = request.get_json(silent=True) or {}
    gross = _safe_finite_float(body.get("gross_amount_aoa"), "gross_amount_aoa", min_val=0.0, max_val=100_000_000_000_000.0, default=0.0)
    inst = str(body.get("instrument_type") or "equities")
    brk_raw = body.get("brokerage_fee_pct")
    brk = _safe_finite_float(brk_raw, "brokerage_fee_pct", min_val=0.0, max_val=25.0) if brk_raw is not None and brk_raw != "" else None
    hold_yrs = _safe_finite_float(body.get("hold_bond_years"), "hold_bond_years", min_val=0.1, max_val=50.0, default=3.0)
    res = compute_bodiva_trading_costs(
        gross_amount_aoa=gross,
        instrument_type=inst,
        brokerage_fee_pct=brk,
        hold_bond_years=hold_yrs,
    )
    return jsonify(res), 200


# ── Sprint 4: Nelson-Siegel, Calendário Cupões, Resumo Sessão, Order Book & CSV ──


@markets_bp.get("/yield-curve/nelson-siegel")
@require_auth
def get_nelson_siegel_yield_curve():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    cc = (request.args.get("country") or "AO").strip().upper()
    ccy = (request.args.get("currency") or ("AOA" if cc == "AO" else "USD")).strip().upper()
    yields = container.market_repository.list_sovereign_yields()
    ns = fit_nelson_siegel_curve(yields, country=cc, currency=ccy)
    cal = build_bond_coupon_calendar(yields, country=cc, months=12)
    bna_rates = get_bna_reference_rates() if cc == "AO" else None
    return (
        jsonify(
            {
                "nelson_siegel": ns,
                "coupon_calendar": cal,
                "bna_reference_rates": bna_rates,
            }
        ),
        200,
    )


@markets_bp.get("/session-summary")
@require_auth
def get_market_session_summary():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    target_ccy = fx_service.normalize_currency(request.args.get("currency") or "AOA", default="AOA")
    ex = (request.args.get("exchange") or "ALL").strip().upper()
    companies = container.market_repository.list_companies()
    yields = container.market_repository.list_sovereign_yields()
    summary = build_market_session_summary(
        companies,
        yields,
        exchange_code=ex,
        target_ccy=target_ccy,
        convert_fn=fx_service.convert_amount,
    )
    return jsonify(summary), 200


@markets_bp.get("/order-book/<string:ticker>")
@require_auth
def get_market_order_book(ticker: str):
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    norm = ticker.strip().upper()
    comp = container.market_repository.get_company_by_ticker(norm)
    if comp is None:
        return jsonify({"error": {"code": "not_found", "message": f"Emitente {norm} não encontrado."}}), 404
    target_ccy = fx_service.normalize_currency(request.args.get("currency") or str(comp.get("currency") or "AOA"), default="AOA")
    depth = build_order_book_depth(comp, target_ccy=target_ccy, convert_fn=fx_service.convert_amount)
    return jsonify(depth), 200


@markets_bp.get("/export/ohlcv/<string:ticker>.csv")
@require_auth
def export_company_ohlcv_csv(ticker: str):
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    norm = ticker.strip().upper()
    comp = container.market_repository.get_company_by_ticker(norm)
    if comp is None:
        return jsonify({"error": {"code": "not_found", "message": f"Emitente {norm} não encontrado."}}), 404
    target_ccy = fx_service.normalize_currency(request.args.get("currency") or str(comp.get("currency") or "AOA"), default="AOA")
    horizon = request.args.get("horizon") or "MAX_IPO"
    hist_bars = _safe_list_ohlcv(container.market_repository, norm)
    ohlc = build_company_ohlc_series(
        comp,
        target_ccy=target_ccy,
        convert_fn=fx_service.convert_amount,
        horizon=horizon,
        historical_bars=hist_bars,
    )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Date", "Ticker", "Currency", "Open", "High", "Low", "Close", "Volume", "MM20", "MM50", "Provenance"])
    for b in ohlc.get("bars") or []:
        writer.writerow([
            _csv_cell(b["date"]),
            _csv_cell(norm),
            _csv_cell(target_ccy),
            b["open"],
            b["high"],
            b["low"],
            b["close"],
            b["volume"],
            b["mm20"],
            b["mm50"],
            _csv_cell(b.get("provenance") or ohlc.get("provenance_mode") or "official_history"),
        ])

    slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", norm)
    safe_name = f"viabiliza_{slug}_ohlcv_{target_ccy}.csv"
    return Response(
        buf.getvalue().encode("utf-8-sig"),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )


@markets_bp.get("/export/session.csv")
@require_auth
def export_market_session_csv():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    target_ccy = fx_service.normalize_currency(request.args.get("currency") or "AOA", default="AOA")
    ex = (request.args.get("exchange") or "ALL").strip().upper()
    summary = build_market_session_summary(
        container.market_repository.list_companies(),
        container.market_repository.list_sovereign_yields(),
        exchange_code=ex,
        target_ccy=target_ccy,
        convert_fn=fx_service.convert_amount,
    )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["SessionDate", "Ticker", "Company", "Exchange", "Sector", "DisplayCurrency", "Price", "ChangePct", "Volume", "Turnover", "MarketCap", "EstimatedTrades", "Freshness"])
    for r in summary.get("session_rows") or []:
        writer.writerow([
            _csv_cell(summary["session_date"]),
            _csv_cell(r["ticker"]),
            _csv_cell(r["company_name"]),
            _csv_cell(r["exchange_code"]),
            _csv_cell(r["sector"]),
            _csv_cell(target_ccy),
            r["price_display"],
            r["change_pct"],
            r["volume"],
            r["turnover_display"],
            r["market_cap_display"],
            r["estimated_trades"],
            _csv_cell(r["data_freshness"]),
        ])

    slug_ex = re.sub(r"[^a-z0-9_.-]+", "_", ex.lower())
    safe_name = f"viabiliza_session_{slug_ex}_{target_ccy}.csv"
    return Response(
        buf.getvalue().encode("utf-8-sig"),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )


# ── Sprint 5: Multi-Carteira, Optimizador de Markowitz, IAC 10% & Stress FX ──

@markets_bp.get("/portfolio/template")
@require_auth
def get_market_portfolio_template():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    snap = fx_service.get_fx_snapshot()
    fx_usd_aoa = _live_usd_aoa(snap)
    companies = container.market_repository.list_companies()
    yields = container.market_repository.list_sovereign_yields()
    holdings = default_angola_sadc_portfolio_template(companies, yields, fx_usd_aoa=fx_usd_aoa)
    universe = [
        {
            "code": str(c.get("ticker") or "").upper(),
            "name": str(c.get("company_name") or c.get("ticker")),
            "asset_class": "equity",
            "currency": str(c.get("currency") or "AOA"),
            "exchange_code": str(c.get("exchange_code") or "BODIVA"),
            "expected_return_pct": round(
                min(32.0, max(8.0, float(c.get("dividend_yield_pct") or 5.0) + float(c.get("roe_pct") or 18.0) * 0.62)),
                2,
            ),
            "volatility_pct": round(
                min(36.0, max(11.0, 13.5 * float(c.get("beta") or 1.0) + (6.0 if c.get("country") == "AO" else 2.5))),
                2,
            ),
            "daily_volume_usd": round(float(c.get("avg_daily_volume_usd") or 120_000.0), 2),
            "state_exposure_pct": 45.0 if "BANC" in str(c.get("sector") or "").upper() else 25.0,
            "usd_linked_pct": 100.0 if str(c.get("currency") or "").upper() in ("USD", "ZAR") else 20.0,
            "iac_exempt_eligible": str(c.get("exchange_code") or "").upper() == "BODIVA",
        }
        for c in companies
    ] + [
        {
            "code": str(y.get("instrument_code") or "").upper(),
            "name": str(y.get("instrument_name") or y.get("instrument_code")),
            "asset_class": "bond",
            "currency": str(y.get("currency") or "AOA"),
            "exchange_code": str(y.get("exchange_code") or "BODIVA"),
            "expected_return_pct": round(float(y.get("yield_pct") or 15.0), 2),
            "volatility_pct": 4.8 if str(y.get("currency") or "").upper() == "USD" else 6.0,
            "daily_volume_usd": 450_000.0 if str(y.get("currency") or "").upper() == "USD" else 320_000.0,
            "state_exposure_pct": 100.0,
            "usd_linked_pct": 100.0 if str(y.get("currency") or "").upper() == "USD" else 0.0,
            "iac_exempt_eligible": (
                str(y.get("country") or "").strip().upper() == "AO"
                and float(y.get("maturity_years") or 3.0) >= 3.0
            ),
        }
        for y in yields
    ]
    ns_aoa = fit_nelson_siegel_curve(yields, country="AO", currency="AOA")
    ns_usd = fit_nelson_siegel_curve(yields, country="AO", currency="USD")
    bna_ref = get_bna_reference_rates()
    bna_policy = float(bna_ref.get("policy_rate_pct") or 19.5)
    ns_5y_aoa = next(
        (float(p["ns_yield_pct"]) for p in (ns_aoa.get("curve_points") or []) if abs(float(p.get("maturity_years") or 0) - 5.0) < 0.1),
        float(ns_aoa.get("median_otnr_yield_pct") or 19.5),
    )
    ns_5y_usd = next(
        (float(p["ns_yield_pct"]) for p in (ns_usd.get("curve_points") or []) if abs(float(p.get("maturity_years") or 0) - 5.0) < 0.1),
        9.2,
    )
    recommended_rf = round(min(25.0, max(5.0, 0.40 * bna_policy + 0.60 * ns_5y_usd)), 2)
    return (
        jsonify(
            {
                "fx_usd_aoa": fx_usd_aoa,
                "recommended_rf_pct": recommended_rf,
                "rf_benchmarks": {
                    "bna_policy_rate_pct": round(bna_policy, 2),
                    "ns_ao_5y_aoa_pct": round(ns_5y_aoa, 2),
                    "ns_ao_5y_usd_pct": round(ns_5y_usd, 2),
                },
                "default_holdings": holdings,
                "universe": universe,
            }
        ),
        200,
    )


def _parse_portfolio_opt_params(data: dict, default_fx: float) -> dict:
    """Valida e normaliza os parâmetros de optimização Markowitz com limites finitos seguros."""
    objective = str(data.get("objective") or "max_sharpe").strip().lower()
    if objective not in ("max_sharpe", "min_variance", "target_return"):
        raise ValidationError("Objectivo inválido. Use max_sharpe, min_variance ou target_return.")

    target_raw = data.get("target_return_pct")
    target_ret = (
        _safe_finite_float(target_raw, "target_return_pct", min_val=0.0, max_val=60.0, default=16.0)
        if target_raw not in (None, "")
        else None
    )
    return {
        "objective": objective,
        "target_return_pct": target_ret,
        "portfolio_value_usd": _safe_finite_float(data.get("portfolio_value_usd"), "portfolio_value_usd", min_val=1_000.0, max_val=5_000_000_000.0, default=1_000_000.0),
        "rf_pct": _safe_finite_float(data.get("rf_pct"), "rf_pct", min_val=0.0, max_val=40.0, default=12.0),
        "max_weight_pct": _safe_finite_float(data.get("max_weight_pct"), "max_weight_pct", min_val=10.0, max_val=95.0, default=45.0),
        "max_state_exposure_pct": _safe_finite_float(data.get("max_state_exposure_pct"), "max_state_exposure_pct", min_val=5.0, max_val=100.0, default=65.0),
        "max_exit_days": _safe_finite_float(data.get("max_exit_days"), "max_exit_days", min_val=1.0, max_val=365.0, default=45.0),
        "fx_usd_aoa": _safe_finite_float(data.get("fx_usd_aoa"), "fx_usd_aoa", min_val=1.0, max_val=10_000.0, default=default_fx),
        "bootstrap_runs": int(_safe_finite_float(data.get("bootstrap_runs"), "bootstrap_runs", min_val=10.0, max_val=120.0, default=100.0)),
    }


def _resolve_portfolio_assets(container: Container, data: dict[str, Any], default_fx: float) -> list[dict[str, Any]]:
    raw_assets = data.get("holdings") or data.get("assets") or []
    if raw_assets:
        if not isinstance(raw_assets, list):
            raise ValidationError("O campo 'holdings' deve ser uma lista de activos.")
        cleaned = [dict(a) for a in raw_assets if isinstance(a, dict)]
        if len(cleaned) > 50:
            raise ValidationError("Máximo de 50 activos por carteira.")
        return cleaned
    companies = container.market_repository.list_companies()
    yields = container.market_repository.list_sovereign_yields()
    return default_angola_sadc_portfolio_template(companies, yields, fx_usd_aoa=default_fx)


@markets_bp.post("/portfolio/optimize")
@require_auth
def optimize_market_portfolio():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    default_fx = _live_usd_aoa(fx_service.get_fx_snapshot())
    data = request.get_json(silent=True) or {}

    assets = _resolve_portfolio_assets(container, data, default_fx)
    params = _parse_portfolio_opt_params(data, default_fx)
    try:
        result = optimize_markowitz_portfolio(assets, **params)
    except (ValueError, TypeError) as exc:
        raise ValidationError(str(exc)) from exc

    return jsonify(result), 200


@markets_bp.get("/portfolios")
@require_auth
def list_user_market_portfolios():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    res = container.market_repository.list_portfolios(g.current_user.id)
    return jsonify(res), 200


@markets_bp.post("/portfolios")
@require_auth
def save_user_market_portfolio():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    data = request.get_json(silent=True) or {}
    name = str(data.get("name") or "").strip()
    if not name:
        raise ValidationError("Nome da carteira obrigatório.")
    res = container.market_repository.upsert_portfolio(g.current_user.id, data)
    return jsonify(res), 201


@markets_bp.delete("/portfolios/<string:portfolio_id>")
@require_auth
def delete_user_market_portfolio(portfolio_id: str):
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    try:
        UUID(portfolio_id)
    except ValueError as exc:
        raise ValidationError("ID de carteira inválido.") from exc
    res = container.market_repository.delete_portfolio(g.current_user.id, portfolio_id)
    return jsonify(res), 200


# ── Sprint 6: Backtest SADC, PDF Carteira Markowitz & Centro de Research ──

def _build_asset_monthly_returns(
    container: Container,
    assets: list[dict[str, Any]],
    months: int,
) -> dict[str, list[float]]:
    """Extrai retornos mensais reais em lote (sem N+1) das séries OHLCV históricas para acções listadas."""
    horizon = "MAX_IPO" if months > 12 else "1A"
    equity_codes = list(
        dict.fromkeys(
            str(a.get("code") or "").strip().upper()
            for a in assets
            if str(a.get("asset_class") or "equity").strip().lower() == "equity"
            and str(a.get("code") or "").strip()
        )
    )
    if not equity_codes:
        return {}
    comp_by_ticker = {
        str(c.get("ticker") or "").strip().upper(): c
        for c in (container.market_repository.list_companies() or [])
        if c.get("ticker")
    }
    ohlcv_bulk = _safe_list_ohlcv_bulk(container.market_repository, equity_codes)
    out: dict[str, list[float]] = {}
    for code in equity_codes:
        comp = comp_by_ticker.get(code)
        if comp is None:
            continue
        hist_bars = ohlcv_bulk.get(code) or []
        ohlc = build_company_ohlc_series(
            comp,
            target_ccy="USD",
            convert_fn=fx_service.convert_amount,
            horizon=horizon,
            historical_bars=hist_bars,
        )
        if len(ohlc) < 30:
            continue
        month_closes: dict[str, float] = {}
        for bar in ohlc:
            d_str = str(bar.get("date") or "")[:7]
            close_val = bar.get("close")
            if d_str and isinstance(close_val, (int, float)) and math.isfinite(float(close_val)) and float(close_val) > 0:
                month_closes[d_str] = float(close_val)
        ordered = [month_closes[k] for k in sorted(month_closes.keys())]
        if len(ordered) >= 3:
            rets = [(ordered[i] / ordered[i - 1]) - 1.0 for i in range(1, len(ordered)) if ordered[i - 1] > 0]
            if rets:
                out[code] = rets[-months:]
    return out


@markets_bp.post("/portfolio/backtest")
@require_auth
def backtest_market_portfolio():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    default_fx = _live_usd_aoa(fx_service.get_fx_snapshot())
    data = request.get_json(silent=True) or {}

    assets = _resolve_portfolio_assets(container, data, default_fx)
    months = int(_safe_finite_float(data.get("months"), "months", min_val=6.0, max_val=36.0, default=12.0))
    try:
        cur_w = [
            _safe_finite_float(a.get("current_weight_pct"), "current_weight_pct", min_val=0.0, max_val=100.0, default=0.0)
            for a in assets
        ]
        raw_opt_w = list(data.get("optimal_weights_pct") or [])
        if raw_opt_w and len(raw_opt_w) == len(assets):
            opt_w = [_safe_finite_float(w, "optimal_weights_pct", min_val=0.0, max_val=100.0) for w in raw_opt_w]
        else:
            params = _parse_portfolio_opt_params(data, default_fx)
            params["bootstrap_runs"] = 20
            opt_res = optimize_markowitz_portfolio(assets, **params)
            opt_w = [a["optimal_weight_pct"] for a in opt_res["allocations"]]
        hist_monthly = _build_asset_monthly_returns(container, assets, months)
        bt = compute_portfolio_backtest(
            assets,
            opt_w,
            cur_w,
            months=months,
            asset_monthly_returns=hist_monthly or None,
        )
    except (ValueError, TypeError) as exc:
        raise ValidationError(str(exc)) from exc
    return jsonify(bt), 200


@markets_bp.post("/portfolio/report-pdf")
@require_auth
def export_portfolio_markowitz_pdf():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    default_fx = _live_usd_aoa(fx_service.get_fx_snapshot())
    data = request.get_json(silent=True) or {}

    assets = _resolve_portfolio_assets(container, data, default_fx)
    params = _parse_portfolio_opt_params(data, default_fx)
    params["bootstrap_runs"] = 60
    try:
        optimization = optimize_markowitz_portfolio(assets, **params)
        opt_w = [a["optimal_weight_pct"] for a in optimization["allocations"]]
        cur_w = [
            _safe_finite_float(a.get("current_weight_pct"), "current_weight_pct", min_val=0.0, max_val=100.0, default=0.0)
            for a in assets
        ]
        hist_monthly = _build_asset_monthly_returns(container, assets, 12)
        bt = compute_portfolio_backtest(
            assets,
            opt_w,
            cur_w,
            months=12,
            asset_monthly_returns=hist_monthly or None,
        )
    except (ValueError, TypeError) as exc:
        raise ValidationError(str(exc)) from exc

    language = str(data.get("language") or "pt").strip().lower()
    portfolio_name = str(data.get("portfolio_name") or "Carteira Institucional BODIVA + SADC").strip()[:100]
    user_label = getattr(g.current_user, "full_name", None) or getattr(g.current_user, "email", None)
    pdf_bytes, filename = generate_portfolio_markowitz_pdf(
        optimization,
        portfolio_name=portfolio_name,
        backtest=bt,
        language=language,
        user_label=user_label,
    )
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


@markets_bp.get("/research/hub")
@require_auth
def get_market_research_hub():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    category = request.args.get("category")
    exchange = request.args.get("exchange")
    ticker = request.args.get("ticker")
    query = request.args.get("q")
    hub = get_institutional_research_briefs(
        category=category,
        exchange_code=exchange,
        ticker=ticker,
        query=query,
    )
    notes = container.market_repository.list_research_notes(g.current_user.id, ticker=ticker)
    return jsonify({**hub, "user_notes": notes.get("items") or [], "notes_migration_required": bool(notes.get("migration_required"))}), 200


@markets_bp.post("/research/notes")
@require_auth
def save_market_research_note():
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    data = dict(request.get_json(silent=True) or {})
    if not str(data.get("title") or "").strip() or not str(data.get("thesis_body") or "").strip():
        raise ValidationError("Título e texto da tese analítica são obrigatórios.")
    if data.get("target_price") not in (None, ""):
        data["target_price"] = _safe_finite_float(
            data.get("target_price"),
            "target_price",
            min_val=0.0,
            max_val=1_000_000_000.0,
        )
    res = container.market_repository.upsert_research_note(g.current_user.id, data)
    return jsonify(res), 201


@markets_bp.delete("/research/notes/<string:note_id>")
@require_auth
def delete_market_research_note(note_id: str):
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    _require_markets_terminal_access(container, g.current_user)
    try:
        UUID(note_id)
    except ValueError as exc:
        raise ValidationError("ID da nota inválido.") from exc
    res = container.market_repository.delete_research_note(g.current_user.id, note_id)
    return jsonify(res), 200


_PUBLIC_SNAPSHOT_CACHE: dict[tuple[str, str, str], tuple[float, dict[str, Any]]] = {}
_PUBLIC_SNAPSHOT_TTL_SEC = 60.0


@public_markets_bp.get("/snapshot")
def get_public_markets_snapshot():
    """Snapshot público para a landing independente /markets e rotas SEO /bolsa (sem autenticação)."""
    container: Container = public_markets_bp.container  # type: ignore[attr-defined]
    target_ccy = fx_service.normalize_currency(request.args.get("currency") or "AOA", default="AOA")
    ex_filter = (request.args.get("exchange") or "").strip().upper()
    if ex_filter in ("", "ALL"):
        ex_filter = ""
    index_horizon_early = (request.args.get("index_horizon") or request.args.get("horizon") or "60S").strip().upper()
    cache_key = (target_ccy, ex_filter, index_horizon_early)
    now_mono = time.monotonic()
    cached_entry = _PUBLIC_SNAPSHOT_CACHE.get(cache_key)
    if cached_entry is not None and (now_mono - cached_entry[0]) < _PUBLIC_SNAPSHOT_TTL_SEC:
        resp = jsonify(cached_entry[1])
        resp.headers["Cache-Control"] = "public, max-age=30, s-maxage=60"
        return resp, 200

    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)

    all_companies = container.market_repository.list_companies()
    yields = container.market_repository.list_sovereign_yields()

    def _enrich(c: dict) -> dict:
        src_ccy = str(c.get("currency") or "USD")
        px_native = float(c.get("latest_price") or 0.0)
        mcap_native = float(c.get("market_cap") or 0.0)
        return {
            "ticker": c.get("ticker"),
            "isin": c.get("isin"),
            "company_name": c.get("company_name"),
            "exchange_code": c.get("exchange_code"),
            "country": c.get("country"),
            "currency": src_ccy,
            "sector": c.get("sector"),
            "latest_price": px_native,
            "prev_close": float(c.get("prev_close") or 0.0),
            "change_pct": float(c.get("change_pct") or 0.0),
            "volume": float(c.get("volume") or 0.0),
            "display_currency": target_ccy,
            "price_display": round(fx_service.convert_amount(px_native, src_ccy, target_ccy), 4),
            "market_cap_display": round(fx_service.convert_amount(mcap_native, src_ccy, target_ccy), 2),
            "ev_ebitda": c.get("ev_ebitda"),
            "pe_ratio": c.get("pe_ratio"),
            "pbv_ratio": c.get("pbv_ratio"),
            "dividend_yield_pct": c.get("dividend_yield_pct"),
            "data_freshness": c.get("data_freshness"),
            "source_provider": c.get("source_provider"),
        }

    bodiva_rows = [_enrich(c) for c in all_companies if str(c.get("exchange_code") or "").upper() == "BODIVA"]
    filtered = [
        _enrich(c)
        for c in all_companies
        if (not ex_filter or str(c.get("exchange_code") or "").upper() == ex_filter)
    ]

    hhi_map = build_exchange_liquidity_and_hhi(
        all_companies,
        target_ccy=target_ccy,
        convert_fn=fx_service.convert_amount,
    )
    exchanges_summary = []
    for ex in MARKET_EXCHANGES:
        ex_items = [c for c in all_companies if str(c.get("exchange_code") or "").upper() == ex["code"]]
        ex_mcap = sum(
            fx_service.convert_amount(float(r.get("market_cap") or 0.0), str(r.get("currency") or "USD"), target_ccy)
            for r in ex_items
        )
        hhi_meta = hhi_map.get(ex["code"], {})
        exchanges_summary.append(
            {
                **ex,
                "listed_count": len(ex_items),
                "total_market_cap_display": round(ex_mcap, 2),
                "hhi": hhi_meta.get("hhi", 0),
                "hhi_status": hhi_meta.get("hhi_status", "diversified"),
                "top1_ticker": hhi_meta.get("top1_ticker", "—"),
                "top1_weight_pct": hhi_meta.get("top1_weight_pct", 0.0),
                "daily_turnover_display": hhi_meta.get("daily_turnover_display", 0.0),
            }
        )

    standalone_plans = []
    for pcode in MARKETS_PLAN_CODES:
        plan_obj = container.subscription_repository.find_plan_by_code(pcode) or _catalog_fallback_plan(pcode)
        if plan_obj is not None:
            standalone_plans.append(
                to_public_plan_output(plan_obj, pricing=container.commercial_pricing_service)
            )

    index_horizon = (request.args.get("index_horizon") or request.args.get("horizon") or "60S").strip().upper()

    snapshot_payload = {
        "display_currency": target_ccy,
        "fx_snapshot": fx_service.get_fx_snapshot(),
        "exchanges": exchanges_summary,
        "indices": _build_indices_for_horizon(
            container.market_repository,
            all_companies,
            yields,
            index_horizon,
        ),
        "bodiva_companies": bodiva_rows,
        "companies": filtered,
        "sovereign_yields": yields,
        "standalone_plans": standalone_plans,
        "disclaimer": (
            "Dados consolidados a partir de boletins oficiais pós-fecho (BODIVA / BNA) e feeds pan-africanos "
            "(JSE/SADC) exclusivamente para análise quantitativa e benchmarking. Não constitui recomendação "
            "personalizada de investimento nem execução de ordens."
        ),
    }
    if len(_PUBLIC_SNAPSHOT_CACHE) > 64:
        _PUBLIC_SNAPSHOT_CACHE.clear()
    _PUBLIC_SNAPSHOT_CACHE[cache_key] = (now_mono, snapshot_payload)
    resp = jsonify(snapshot_payload)
    resp.headers["Cache-Control"] = "public, max-age=30, s-maxage=60"
    return resp, 200


@public_markets_bp.get("/companies/<string:ticker>")
def get_public_market_company(ticker: str):
    """Ficha pública SEO da cotada (/bolsa/[ticker]) sem necessidade de login."""
    container: Container = public_markets_bp.container  # type: ignore[attr-defined]
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    target_ccy = fx_service.normalize_currency(request.args.get("currency") or "AOA", default="AOA")
    norm = ticker.strip().upper()
    all_companies = container.market_repository.list_companies()
    company = next((c for c in all_companies if str(c.get("ticker") or "").upper() == norm), None)
    if company is None:
        return jsonify({"error": {"code": "not_found", "message": f"Emitente {norm} não encontrado."}}), 404

    src_ccy = str(company.get("currency") or "AOA")
    px = float(company.get("latest_price") or 0.0)
    mcap = float(company.get("market_cap") or 0.0)
    sector_peers = [
        c
        for c in all_companies
        if str(c.get("sector") or "") == str(company.get("sector") or "")
        and str(c.get("ticker") or "").upper() != norm
    ]
    yields = container.market_repository.list_sovereign_yields()
    horizon = request.args.get("horizon") or "60S"
    hist_bars = _safe_list_ohlcv(container.market_repository, norm)
    ohlc = build_company_ohlc_series(
        company,
        target_ccy=src_ccy,
        convert_fn=fx_service.convert_amount,
        horizon=horizon,
        historical_bars=hist_bars,
    )
    analytics_360 = build_issuer_360_analytics(
        company,
        sector_peers,
        yields,
        convert_fn=fx_service.convert_amount,
    )
    peers = [
        {
            "ticker": c.get("ticker"),
            "company_name": c.get("company_name"),
            "exchange_code": c.get("exchange_code"),
            "latest_price": float(c.get("latest_price") or 0.0),
            "currency": c.get("currency"),
            "change_pct": float(c.get("change_pct") or 0.0),
        }
        for c in all_companies
        if str(c.get("exchange_code") or "") == str(company.get("exchange_code") or "")
        and str(c.get("ticker") or "").upper() != norm
    ][:8]

    return (
        jsonify(
            {
                "display_currency": target_ccy,
                "company": {
                    **company,
                    "display_currency": target_ccy,
                    "price_display": round(fx_service.convert_amount(px, src_ccy, target_ccy), 4),
                    "price_usd": round(fx_service.convert_amount(px, src_ccy, "USD"), 2),
                    "market_cap_display": round(fx_service.convert_amount(mcap, src_ccy, target_ccy), 2),
                    "ohlc_series": ohlc,
                    "analytics_360": analytics_360,
                },
                "peers": peers,
                "fx_snapshot": fx_service.get_fx_snapshot(),
            }
        ),
        200,
    )


@public_markets_bp.get("/companies/<string:ticker>/ohlcv")
def get_public_market_company_ohlcv(ticker: str):
    """Série histórica OHLCV multi-horizonte pública (5S..IPO 2022) para /bolsa/[ticker]."""
    container: Container = public_markets_bp.container  # type: ignore[attr-defined]
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    norm = ticker.strip().upper()
    comp = container.market_repository.get_company_by_ticker(norm)
    if comp is None:
        return jsonify({"error": {"code": "not_found", "message": f"Emitente {norm} não encontrado."}}), 404
    src_ccy = str(comp.get("currency") or "AOA")
    target_ccy = fx_service.normalize_currency(request.args.get("currency") or src_ccy, default=src_ccy)
    horizon = (request.args.get("horizon") or "60S").strip().upper()
    # V-SEC-15: preview público limitado a horizontes curtos (5S/1M/60S); séries históricas completas exigem terminal pago
    is_preview_truncated = False
    if horizon not in ("5S", "1M", "60S"):
        horizon = "60S"
        is_preview_truncated = True
    hist_bars = _safe_list_ohlcv(container.market_repository, norm)
    ohlc = build_company_ohlc_series(
        comp,
        target_ccy=target_ccy,
        convert_fn=fx_service.convert_amount,
        horizon=horizon,
        historical_bars=hist_bars,
    )
    return jsonify({"ticker": norm, "ohlc_series": ohlc, "preview_only": is_preview_truncated}), 200


@public_markets_bp.get("/indices")
def get_public_market_indices():
    """Índices proprietários iViabilizA+ em horizonte 5S..Desde 2022 para o terminal público /bolsa."""
    container: Container = public_markets_bp.container  # type: ignore[attr-defined]
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    horizon = (request.args.get("horizon") or "60S").strip().upper()
    is_preview_truncated = False
    if horizon not in ("5S", "1M", "60S"):
        horizon = "60S"
        is_preview_truncated = True
    all_companies = container.market_repository.list_companies()
    yields = container.market_repository.list_sovereign_yields()
    return jsonify(
        {
            "horizon": horizon,
            "preview_only": is_preview_truncated,
            "indices": _build_indices_for_horizon(container.market_repository, all_companies, yields, horizon),
            "vfta_meta": {
                "formula_id": "VFTA-FIN-IVAB-EQ-001",
                "methodology_version": "VFTA-iVAB-2.0.0",
                "document_code": "VAB-MKT-METH-iVAB-2026.2",
                "quality_class": "D4",
                "validation_status": "validated",
            },
        }
    ), 200


@public_markets_bp.get("/methodology")
def get_public_ivab_methodology():
    """Documento metodológico público oficial da família de índices iVAB."""
    return jsonify(build_ivab_methodology_spec()), 200


@markets_bp.get("/methodology")
@require_auth
def get_ivab_methodology():
    """Documento metodológico oficial da família de índices iVAB (autenticado)."""
    return jsonify(build_ivab_methodology_spec()), 200


# ── Morning Call Original (08:00–09:15 WAT, dias úteis) ─────────────────────

_LUANDA_TZ_OFFSET_HOURS = 1  # WAT = UTC+1 (sem horário de verão)
_MORNING_CALL_START_MIN = 8 * 60       # 08:00 WAT
_MORNING_CALL_END_MIN = 9 * 60 + 15    # 09:15 WAT
_MORNING_CALL_WHATSAPP = "+244944199133"
_MORNING_CALL_DEFAULT_YOUTUBE_URL = "https://www.youtube.com/@BatalhaEconomics"
_MORNING_CALL_DEFAULT_LINKEDIN_URL = "https://www.linkedin.com/in/lu%C3%ADs-j-j-batalha-035036169/"
_MORNING_CALL_DEFAULT_FACEBOOK_URL = "https://www.facebook.com/viabilizaafrica"
_MORNING_CALL_CHAPTERS_PT = [
    "Bolsa (BODIVA)",
    "Petróleo & Gás",
    "Dívida Pública",
    "Câmbio",
    "Agenda",
    "Nossa Leitura",
]


def compute_morning_call_session_state(now_utc: datetime | None = None) -> dict[str, Any]:
    """Calcula estado determinístico do Morning Call Original em Africa/Luanda (UTC+1)."""
    ref_utc = now_utc or datetime.now(timezone.utc)
    if ref_utc.tzinfo is None:
        ref_utc = ref_utc.replace(tzinfo=timezone.utc)
    wat_tz = timezone(timedelta(hours=_LUANDA_TZ_OFFSET_HOURS))
    local_now = ref_utc.astimezone(wat_tz)

    wd = local_now.weekday()  # 0=Seg .. 6=Dom
    cur_min = local_now.hour * 60 + local_now.minute
    is_weekday = wd < 5

    if is_weekday and _MORNING_CALL_START_MIN <= cur_min < _MORNING_CALL_END_MIN:
        state = "live"
        next_start = local_now.replace(hour=8, minute=0, second=0, microsecond=0)
        countdown_seconds = 0
    else:
        if is_weekday and cur_min < _MORNING_CALL_START_MIN:
            state = "pre_market"
            next_start = local_now.replace(hour=8, minute=0, second=0, microsecond=0)
        else:
            state = "post_market" if is_weekday else "weekend"
            next_day = local_now + timedelta(days=1)
            while next_day.weekday() >= 5:
                next_day += timedelta(days=1)
            next_start = next_day.replace(hour=8, minute=0, second=0, microsecond=0)
        countdown_seconds = max(0, int((next_start - local_now).total_seconds()))

    return {
        "state": state,
        "timezone": "Africa/Luanda",
        "tz_label": "WAT",
        "schedule_label": "08:00 – 09:15 WAT",
        "wat_iso": local_now.isoformat(),
        "wat_time_label": local_now.strftime("%H:%M:%S WAT"),
        "air_date": next_start.date().isoformat() if state != "live" else local_now.date().isoformat(),
        "next_start_iso": next_start.isoformat(),
        "countdown_seconds": countdown_seconds,
    }


@public_markets_bp.get("/morning-call")
def get_public_morning_call_snapshot():
    """Snapshot real (VFTA-DQ-001) para o Viabiliza+Markets Morning Call Original & Modo OBS."""
    import os
    from app.infrastructure.market_data.market_feed_adapter import (
        fetch_angola_export_commodities,
        fetch_brent_crude_quote,
    )
    from app.infrastructure.market_data.market_news_adapter import (
        fetch_morning_call_market_news,
    )

    container: Container = public_markets_bp.container  # type: ignore[attr-defined]
    fx_service.ensure_db_fx_loaded(container.fx_rate_repository)
    fx_snap = fx_service.get_fx_snapshot()
    rates = fx_snap.get("rates") or {}

    def _rate(ccy: str) -> float | None:
        raw = rates.get(ccy.upper())
        try:
            v = float(raw)
            return round(v, 4) if v > 0 else None
        except (TypeError, ValueError):
            return None

    usd_aoa = _rate("AOA")
    usd_eur = _rate("EUR")
    eur_aoa = round(usd_aoa / usd_eur, 2) if (usd_aoa and usd_eur and usd_eur > 0) else None

    companies = container.market_repository.list_companies()
    yields = container.market_repository.list_sovereign_yields()
    indices = _build_indices_for_horizon(container.market_repository, companies, yields, "60S")
    by_code = {str(ix.get("code") or ""): ix for ix in indices}
    ivab_ao = by_code.get("iVAB-AO")
    ivab_sadc = by_code.get("iVAB-SADC")

    ao_bt_91 = next(
        (y for y in yields if str(y.get("instrument_code") or "").upper() == "AO-BT-91D"),
        None,
    )
    ao_otnr_5y = next(
        (y for y in yields if str(y.get("instrument_code") or "").upper() == "AO-OTNR-5Y"),
        None,
    )

    ao_policy_rate: float | None = None
    ao_inflation: float | None = None
    try:
        ao_countries = container.aeo_repository.list_countries() or []
        ao_row = next(
            (c for c in ao_countries if str(c.get("country_code") or c.get("code") or "").upper() == "AO"),
            None,
        )
        if ao_row:
            if ao_row.get("policy_rate_pct") is not None:
                ao_policy_rate = round(float(ao_row["policy_rate_pct"]), 2)
            inf_raw = ao_row.get("inflation_pct")
            if inf_raw is None:
                inf_raw = ao_row.get("inflation_ref_pct")
            if inf_raw is not None:
                ao_inflation = round(float(inf_raw), 2)
    except Exception:
        pass

    from concurrent.futures import ThreadPoolExecutor

    def _load_commodities() -> list[dict[str, Any]]:
        try:
            return fetch_angola_export_commodities(timeout=4.5) or []
        except Exception:
            return []

    def _load_news() -> list[dict[str, Any]]:
        try:
            return fetch_morning_call_market_news(timeout=3.5, per_region=4) or []
        except Exception:
            return []

    commodities: list[dict[str, Any]] = []
    market_news: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_comm = pool.submit(_load_commodities)
        fut_news = pool.submit(_load_news)
        commodities = fut_comm.result()
        market_news = fut_news.result()

    brent_from_list = next((c for c in commodities if c.get("key") == "brent" and c.get("price") is not None), None)
    brent = brent_from_list or fetch_brent_crude_quote(timeout=4.5)
    session = compute_morning_call_session_state()

    episodes: list[dict[str, Any]] = []
    episodes_migration_required = False
    featured_episode: dict[str, Any] | None = None
    list_ep_fn = getattr(container.market_repository, "list_morning_call_episodes", None)
    if callable(list_ep_fn):
        try:
            ep_res = list_ep_fn(published_only=True, limit=12)
            episodes = list(ep_res.get("items") or [])
            episodes_migration_required = bool(ep_res.get("migration_required"))
            featured_episode = next((e for e in episodes if e.get("status") == "live"), None) or (
                episodes[0] if episodes else None
            )
        except Exception:
            episodes = []
            episodes_migration_required = False
            featured_episode = None

    def _idx_card(ix: dict[str, Any] | None) -> dict[str, Any] | None:
        if not ix:
            return None
        return {
            "code": ix.get("code"),
            "value": ix.get("latest_value"),
            "change_1d_pct": ix.get("change_1d_pct"),
            "currency": ix.get("currency"),
        }

    def _idx_series(ix: dict[str, Any] | None) -> list[dict[str, Any]]:
        if not ix:
            return []
        raw_s = ix.get("series") or []
        out: list[dict[str, Any]] = []
        for pt in raw_s[-30:]:
            val = pt.get("value")
            if val is None:
                val = pt.get("level")
            if val is None:
                continue
            try:
                fv = float(val)
                if fv > 0:
                    out.append({"label": str(pt.get("label") or pt.get("date") or ""), "value": round(fv, 2)})
            except (TypeError, ValueError):
                continue
        return out

    def _const_series(val: float | None, n: int = 30) -> list[dict[str, Any]]:
        if val is None:
            return []
        from datetime import timedelta
        today = datetime.now(timezone.utc).date()
        return [
            {"label": (today - timedelta(days=n - 1 - i)).strftime("%d/%m"), "value": round(float(val), 2)}
            for i in range(n)
        ]

    brent_hist = list((brent or {}).get("history") or [])
    if not brent_hist and brent and brent.get("price") is not None:
        brent_hist = _const_series(float(brent["price"]), n=7)

    indicator_histories = {
        "brent": brent_hist[-30:],
        "usd_aoa": _const_series(round(usd_aoa, 2) if usd_aoa is not None else None, n=30),
        "eur_aoa": _const_series(eur_aoa, n=30),
        "ivab_ao": _idx_series(ivab_ao),
        "bna_policy_rate": _const_series(ao_policy_rate, n=30),
        "ivab_sadc": _idx_series(ivab_sadc),
    }

    sadc_chg = float(ivab_sadc.get("change_1d_pct") or 0.0) if ivab_sadc else None
    if sadc_chg is None:
        sadc_sentiment = "—"
    elif sadc_chg >= 0.25:
        sadc_sentiment = "Em Alta"
    elif sadc_chg <= -0.25:
        sadc_sentiment = "Em Baixa"
    else:
        sadc_sentiment = "Estável"

    return jsonify(
        {
            "program_name": "Viabiliza+Markets Morning Call Original",
            "tagline_pt": "O Mercado Angolano & SADC, antes da abertura",
            "tagline_en": "Angolan & SADC Markets, ahead of the opening bell",
            "tagline_fr": "Les Marchés Angolais & SADC, avant l'ouverture",
            "session": session,
            "chapters": _MORNING_CALL_CHAPTERS_PT,
            "contact": {
                "website": "www.viabiliza-africa.com",
                "whatsapp": _MORNING_CALL_WHATSAPP,
                "whatsapp_display": "+244 944 199 133",
            },
            "social": {
                "youtube_url": (os.getenv("MORNING_CALL_YOUTUBE_URL") or "").strip() or _MORNING_CALL_DEFAULT_YOUTUBE_URL,
                "linkedin_url": (os.getenv("MORNING_CALL_LINKEDIN_URL") or "").strip() or _MORNING_CALL_DEFAULT_LINKEDIN_URL,
                "facebook_url": (os.getenv("MORNING_CALL_FACEBOOK_URL") or "").strip() or _MORNING_CALL_DEFAULT_FACEBOOK_URL,
                "live_youtube_url": (os.getenv("MORNING_CALL_LIVE_YOUTUBE_URL") or "").strip() or None,
            },
            "episodes": episodes,
            "featured_episode": featured_episode,
            "episodes_migration_required": episodes_migration_required,
            "news": market_news,
            "indicators": {
                "brent": brent,
                "commodities": commodities,
                "usd_aoa": round(usd_aoa, 2) if usd_aoa is not None else None,
                "eur_aoa": eur_aoa,
                "fx_updated_at": fx_snap.get("updated_at"),
                "ivab_ao": _idx_card(ivab_ao),
                "ivab_sadc": _idx_card(ivab_sadc),
                "sadc_sentiment": sadc_sentiment,
                "bna_policy_rate_pct": ao_policy_rate,
                "ao_inflation_pct": ao_inflation,
                "ao_bt_91d_pct": round(float(ao_bt_91["yield_pct"]), 2) if (ao_bt_91 and ao_bt_91.get("yield_pct") is not None) else None,
                "ao_otnr_5y_pct": round(float(ao_otnr_5y["yield_pct"]), 2) if (ao_otnr_5y and ao_otnr_5y.get("yield_pct") is not None) else None,
                "histories": indicator_histories,
            },
            "data_governance": {
                "policy": "VFTA-DQ-001",
                "note": "Indicadores em falta exibem '—' sem recurso a valores fictícios.",
            },
        }
    ), 200


_ALLOWED_EPISODE_STATUSES = {"draft", "scheduled", "live", "published", "archived"}
_YT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,20}$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def extract_safe_youtube_video_id(raw_url: str | None) -> str | None:
    """Extrai ID seguro do YouTube (apenas youtu.be / youtube.com) ou None."""
    if not raw_url:
        return None
    val = str(raw_url).strip()
    if _YT_ID_RE.match(val):
        return val
    try:
        from urllib.parse import parse_qs, urlparse

        parsed = urlparse(val)
        if parsed.scheme not in ("https", "http"):
            return None
        host = (parsed.hostname or "").lower()
        vid = ""
        if host == "youtu.be":
            vid = parsed.path.lstrip("/").split("/")[0]
        elif host == "youtube.com" or host.endswith(".youtube.com"):
            if parsed.path.startswith("/embed/"):
                vid = parsed.path.split("/embed/", 1)[1].split("/")[0]
            elif parsed.path.startswith("/live/"):
                vid = parsed.path.split("/live/", 1)[1].split("/")[0]
            else:
                vid = (parse_qs(parsed.query).get("v") or [""])[0]
        return vid if _YT_ID_RE.match(vid) else None
    except Exception:
        return None


def sanitize_public_https_url(raw_url: str | None) -> str | None:
    """Permite apenas URLs HTTPS públicos (rejeita javascript:, http:, loopback/IP privados)."""
    if not raw_url:
        return None
    val = str(raw_url).strip()
    if not val:
        return None
    try:
        import ipaddress
        from urllib.parse import urlparse

        parsed = urlparse(val)
        if parsed.scheme != "https" or not parsed.hostname:
            raise ValidationError("Apenas URLs HTTPS públicos são permitidos.")
        host = parsed.hostname.lower()
        if host in ("localhost", "127.0.0.1", "0.0.0.0", "::1") or host.endswith(".local"):
            raise ValidationError("URL interno não permitido.")
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                raise ValidationError("Endereço IP não público não permitido.")
        except ValueError:
            pass
        return val[:500]
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError("URL inválido.") from exc


def _validate_episode_payload(body: dict[str, Any], *, partial: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if not partial or "episode_number" in body:
        try:
            ep_num = int(body.get("episode_number"))
        except (TypeError, ValueError) as exc:
            raise ValidationError("Número do episódio inválido (mínimo 1).") from exc
        if ep_num < 1 or ep_num > 100000:
            raise ValidationError("Número do episódio deve estar entre 1 e 100000.")
        out["episode_number"] = ep_num

    if not partial or "title" in body:
        title = str(body.get("title") or "").strip()[:200]
        if len(title) < 3:
            raise ValidationError("Título do episódio deve ter pelo menos 3 caracteres.")
        out["title"] = title

    if "summary" in body:
        summary = str(body.get("summary") or "").strip()[:2000]
        out["summary"] = summary or None

    if not partial or "air_date" in body:
        air_date = str(body.get("air_date") or "").strip()[:10]
        if not _ISO_DATE_RE.match(air_date):
            raise ValidationError("Data de emissão inválida (use AAAA-MM-DD).")
        out["air_date"] = air_date

    if "duration_minutes" in body:
        raw_dur = body.get("duration_minutes")
        if raw_dur in (None, ""):
            out["duration_minutes"] = None
        else:
            try:
                dur = int(raw_dur)
            except (TypeError, ValueError) as exc:
                raise ValidationError("Duração inválida.") from exc
            if dur < 1 or dur > 240:
                raise ValidationError("Duração deve estar entre 1 e 240 minutos.")
            out["duration_minutes"] = dur

    if "youtube_url" in body or "youtube_video_id" in body:
        raw_yt = body.get("youtube_url")
        clean_yt_url = sanitize_public_https_url(raw_yt) if raw_yt else None
        vid = extract_safe_youtube_video_id(body.get("youtube_video_id") or clean_yt_url)
        if clean_yt_url and not vid:
            raise ValidationError("Link YouTube inválido: não foi possível extrair o ID do vídeo.")
        out["youtube_url"] = clean_yt_url
        out["youtube_video_id"] = vid

    if "linkedin_post_url" in body:
        out["linkedin_post_url"] = sanitize_public_https_url(body.get("linkedin_post_url"))

    if "facebook_post_url" in body:
        out["facebook_post_url"] = sanitize_public_https_url(body.get("facebook_post_url"))

    if "chapters" in body and isinstance(body.get("chapters"), list):
        clean_ch = [str(ch).strip()[:60] for ch in body["chapters"] if str(ch).strip()][:12]
        if clean_ch:
            out["chapters"] = clean_ch

    if not partial or "status" in body:
        status = str(body.get("status") or "draft").strip().lower()
        if status not in _ALLOWED_EPISODE_STATUSES:
            raise ValidationError(f"Estado inválido. Permitidos: {sorted(_ALLOWED_EPISODE_STATUSES)}")
        out["status"] = status

    return out


@public_markets_bp.get("/morning-call/episodes")
def get_public_morning_call_episodes():
    """Lista pública dos episódios publicados/em directo do Morning Call Original."""
    container: Container = public_markets_bp.container  # type: ignore[attr-defined]
    try:
        limit = min(max(int(request.args.get("limit") or 24), 1), 50)
    except (TypeError, ValueError):
        limit = 24
    res = container.market_repository.list_morning_call_episodes(published_only=True, limit=limit)
    return jsonify(res), 200


@markets_bp.get("/admin/morning-call/episodes")
@require_roles(UserRole.ADMIN)
def admin_list_morning_call_episodes():
    """Lista completa (incl. rascunhos/arquivados) para o painel Admin."""
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.market_repository.list_morning_call_episodes(published_only=False, limit=100)
    return jsonify(res), 200


@markets_bp.post("/admin/morning-call/episodes")
@require_roles(UserRole.ADMIN)
def admin_create_morning_call_episode():
    """Cria novo episódio do Morning Call Original (apenas ADMIN)."""
    body = request.get_json(silent=True) or {}
    payload = _validate_episode_payload(body, partial=False)
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.market_repository.create_morning_call_episode(
        payload,
        created_by=str(g.current_user.id),
    )
    if res.get("migration_required"):
        return jsonify({"error": "Execute a migração 077_morning_call_episodes.sql no Supabase.", "migration_required": True}), 503
    return jsonify(res), 201


@markets_bp.patch("/admin/morning-call/episodes/<uuid:episode_id>")
@require_roles(UserRole.ADMIN)
def admin_update_morning_call_episode(episode_id: UUID):
    """Actualiza episódio do Morning Call Original (apenas ADMIN)."""
    body = request.get_json(silent=True) or {}
    payload = _validate_episode_payload(body, partial=True)
    if not payload:
        raise ValidationError("Nenhum campo válido enviado para actualização.")
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.market_repository.update_morning_call_episode(str(episode_id), payload)
    if res.get("migration_required"):
        return jsonify({"error": "Execute a migração 077_morning_call_episodes.sql no Supabase.", "migration_required": True}), 503
    if res.get("item") is None:
        return jsonify({"error": "Episódio não encontrado."}), 404
    return jsonify(res), 200


@markets_bp.delete("/admin/morning-call/episodes/<uuid:episode_id>")
@require_roles(UserRole.ADMIN)
def admin_delete_morning_call_episode(episode_id: UUID):
    """Remove episódio do Morning Call Original (apenas ADMIN)."""
    container: Container = markets_bp.container  # type: ignore[attr-defined]
    res = container.market_repository.delete_morning_call_episode(str(episode_id))
    if res.get("migration_required"):
        return jsonify({"error": "Execute a migração 077_morning_call_episodes.sql no Supabase.", "migration_required": True}), 503
    return jsonify(res), 200
