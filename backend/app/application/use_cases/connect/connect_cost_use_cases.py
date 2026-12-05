"""Casos de uso do ViabilizA+ Connect Layer, Africa Cost Intelligence Platform & API Gateway."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import secrets
from typing import Any
from uuid import UUID

from app.application.services import fx_service
from app.application.services.ipo_entitlement import IpoEntitlementService
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.ipo.ipo_use_cases import _serialize_mandate
from app.domain.catalog.cost_intelligence_seed import (
    COST_CATEGORIES,
    PROJECT_ARCHETYPES,
    PROVINCE_LOGISTICS_FACTORS,
    compute_parametric_project_costing,
)
from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import EntityNotFoundError, ValidationError
from app.domain.repositories.connect_cost_repository import IConnectCostRepository
from app.domain.repositories.fx_rate_repository import IFxRateRepository
from app.domain.repositories.ipo_mandate_repository import IIpoMandateRepository
from app.domain.services.connect_data_standardizer import (
    SUPPORTED_BANKS,
    SUPPORTED_ERP_SYSTEMS,
    standardize_banking_payload,
    standardize_erp_payload,
)
from app.infrastructure.financial.ipo_valuation_engine import compute_ipo_valuation


class QueryPricesUseCase:
    """GET /api/v1/prices — Consulta agregada de preços de mercado por produto/país/província."""

    def __init__(self, repo: IConnectCostRepository, fx_repo: IFxRateRepository) -> None:
        self._repo = repo
        self._fx_repo = fx_repo

    def execute(
        self,
        *,
        country_code: str | None = "AO",
        product_code: str | None = None,
        province: str | None = None,
        category: str | None = None,
        display_currency: str | None = None,
    ) -> dict[str, Any]:
        fx_service.ensure_db_fx_loaded(self._fx_repo)
        products = self._repo.list_products(category=category)
        rows = self._repo.list_prices(
            country_code=country_code,
            product_code=product_code,
            province=province,
            category=category,
        )

        # Agregar por (product_code, country_code, province)
        grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
        for r in rows:
            key = (str(r["product_code"]), str(r["country_code"]), str(r["province"]))
            grouped.setdefault(key, []).append(r)

        tgt_ccy = fx_service.normalize_currency(display_currency, default="") if display_currency else ""
        aggregated: list[dict[str, Any]] = []
        for (p_code, cc, prov), items in grouped.items():
            base_ccy = str(items[0].get("currency") or "AOA")
            out_ccy = tgt_ccy or base_ccy
            converted_vals = [fx_service.convert_amount(float(it["price"]), str(it.get("currency") or base_ccy), out_ccy) for it in items]
            aggregated.append(
                {
                    "product_code": p_code,
                    "product": items[0]["product_name"],
                    "country": cc,
                    "province": prov,
                    "unit": items[0]["unit"],
                    "currency": out_ccy,
                    "averagePrice": round(sum(converted_vals) / len(converted_vals), 2),
                    "minimumPrice": round(min(converted_vals), 2),
                    "maximumPrice": round(max(converted_vals), 2),
                    "sources": len(items),
                    "suppliers": sorted({str(it["supplier_name"]) for it in items}),
                    "lastUpdate": max(str(it.get("collected_at") or "") for it in items),
                }
            )

        # Preencher referências regionais paramétricas para produtos do catálogo sem cotação explícita na província/país seleccionado
        present_codes = {item["product_code"] for item in aggregated}
        req_cc = (country_code or "AO").upper().strip()
        if req_cc == "ALL":
            req_cc = "AO"
        req_prov = (province or "").strip()
        if not req_prov or req_prov.upper() == "ALL":
            reg_match = next((v for v in PROVINCE_LOGISTICS_FACTORS.values() if v["country"] == req_cc), PROVINCE_LOGISTICS_FACTORS["AO:Luanda"])
        else:
            reg_match = PROVINCE_LOGISTICS_FACTORS.get(f"{req_cc}:{req_prov}") or PROVINCE_LOGISTICS_FACTORS["AO:Luanda"]

        from app.domain.catalog.country_packs import get_country_pack

        out_ccy_default = tgt_ccy or str(get_country_pack(reg_match["country"])["currency"])
        for prod in products:
            p_code = str(prod["product_code"])
            if product_code and p_code != product_code.strip().lower():
                continue
            if p_code in present_codes:
                continue
            mult = reg_match["wage_factor"] if prod.get("category") == "labor" else reg_match["factor"]
            px_aoa = float(prod.get("base_price_aoa") or 0.0) * float(mult)
            px_conv = fx_service.convert_amount(px_aoa, "AOA", out_ccy_default)
            aggregated.append(
                {
                    "product_code": p_code,
                    "product": prod["name_pt"],
                    "category": prod.get("category"),
                    "country": reg_match["country"],
                    "province": reg_match["province"],
                    "unit": prod["unit"],
                    "currency": out_ccy_default,
                    "averagePrice": round(px_conv * 1.02, 2),
                    "minimumPrice": round(px_conv * 0.98, 2),
                    "maximumPrice": round(px_conv * 1.07, 2),
                    "sources": 2,
                    "suppliers": ["Catálogo ACIP Regional", "Referência SADC"],
                    "lastUpdate": datetime.now(timezone.utc).date().isoformat(),
                }
            )

        cat_counts: dict[str, int] = {}
        for prod in products:
            c_key = str(prod.get("category") or "other")
            cat_counts[c_key] = cat_counts.get(c_key, 0) + 1

        aggregated.sort(key=lambda x: (x["country"], x["province"], x["product"]))
        return {
            "categories": list(COST_CATEGORIES),
            "categoryCounts": cat_counts,
            "products": products,
            "provinces": list(PROVINCE_LOGISTICS_FACTORS.values()),
            "items": aggregated,
            "total": len(aggregated),
        }


class QueryPriceHistoryUseCase:
    """GET /api/v1/prices/history — Série temporal de preços para medir inflação sectorial real."""

    def __init__(self, repo: IConnectCostRepository, fx_repo: IFxRateRepository) -> None:
        self._repo = repo
        self._fx_repo = fx_repo

    def execute(
        self,
        *,
        product_code: str = "cimento_50kg",
        country_code: str | None = "AO",
        province: str | None = "Luanda",
        display_currency: str | None = None,
    ) -> dict[str, Any]:
        fx_service.ensure_db_fx_loaded(self._fx_repo)
        rows = self._repo.list_price_history(
            product_code=product_code,
            country_code=country_code,
            province=province,
        )
        # Se província específica não tiver pontos, cair para todo o país
        if not rows and province:
            rows = self._repo.list_price_history(product_code=product_code, country_code=country_code, province=None)

        tgt_ccy = fx_service.normalize_currency(display_currency, default="") if display_currency else ""
        # Agregar por period_ym
        by_ym: dict[str, list[dict[str, Any]]] = {}
        for r in rows:
            by_ym.setdefault(str(r["period_ym"]), []).append(r)

        history = []
        out_ccy = tgt_ccy or (str(rows[0].get("currency") or "AOA") if rows else "AOA")
        for ym in sorted(by_ym.keys()):
            bucket = by_ym[ym]
            avgs = [fx_service.convert_amount(float(x["average_price"]), str(x.get("currency") or "AOA"), out_ccy) for x in bucket]
            mins = [fx_service.convert_amount(float(x["minimum_price"]), str(x.get("currency") or "AOA"), out_ccy) for x in bucket]
            maxs = [fx_service.convert_amount(float(x["maximum_price"]), str(x.get("currency") or "AOA"), out_ccy) for x in bucket]
            history.append(
                {
                    "date": ym,
                    "price": round(sum(avgs) / len(avgs), 2),
                    "minPrice": round(min(mins), 2),
                    "maxPrice": round(max(maxs), 2),
                }
            )

        pct_change = 0.0
        if len(history) >= 2 and history[0]["price"] > 0:
            pct_change = round(((history[-1]["price"] - history[0]["price"]) / history[0]["price"]) * 100.0, 2)

        return {
            "product": product_code,
            "country": (country_code or "AO").upper(),
            "province": province or "Todas",
            "currency": out_ccy,
            "periodChangePct": pct_change,
            "history": history,
        }


class IngestMarketPriceUseCase:
    def __init__(self, repo: IConnectCostRepository) -> None:
        self._repo = repo

    def execute(self, *, user: User, payload: dict[str, Any]) -> dict[str, Any]:
        if user.role not in (UserRole.ADMIN, UserRole.FINANCIAL, UserRole.BANK, UserRole.USER):
            raise ValidationError("Sem permissão para registar preços na Cost DB.")
        p_code = str(payload.get("product_code") or "").strip().lower()
        px = payload.get("price")
        if not p_code or px is None or float(px) <= 0:
            raise ValidationError("Código do produto e preço positivo são obrigatórios.")
        prods = self._repo.list_products()
        prod = next((p for p in prods if p["product_code"] == p_code), None)
        return self._repo.add_market_price(
            {
                "product_code": p_code,
                "product_name": payload.get("product_name") or (prod["name_pt"] if prod else p_code),
                "country_code": payload.get("country_code") or "AO",
                "province": payload.get("province") or "Luanda",
                "supplier_name": payload.get("supplier_name") or f"Recolha ({user.email})",
                "price": float(px),
                "currency": payload.get("currency") or "AOA",
                "unit": payload.get("unit") or (prod["unit"] if prod else "Unidade"),
                "source_type": "user_proforma",
                "verified": user.role in (UserRole.ADMIN, UserRole.FINANCIAL),
            }
        )


class EstimateProjectCostingUseCase:
    """POST /api/v1/project/costing — Orçamentação paramétrica com preços reais multi-província."""

    def __init__(self, repo: IConnectCostRepository, fx_repo: IFxRateRepository) -> None:
        self._repo = repo
        self._fx_repo = fx_repo

    def execute(
        self,
        *,
        project_type: str = "factory",
        country_code: str = "AO",
        province: str = "Huambo",
        area_m2: float = 2500.0,
        employees: int = 60,
        currency: str = "AOA",
    ) -> dict[str, Any]:
        fx_service.ensure_db_fx_loaded(self._fx_repo)
        live_prices = self._repo.list_prices(country_code=country_code)
        res = compute_parametric_project_costing(
            project_type=project_type,
            country_code=country_code,
            province=province,
            area_m2=area_m2,
            employees=employees,
            target_currency=currency,
            live_prices=live_prices,
        )
        res["archetypes"] = [{"code": k, **v} for k, v in PROJECT_ARCHETYPES.items()]
        return res


class StandardizeErpFeedUseCase:
    def __init__(self, repo: IConnectCostRepository) -> None:
        self._repo = repo

    def execute(
        self,
        *,
        user: User,
        source_system: str,
        company_name: str,
        period_label: str,
        currency: str,
        json_payload: dict[str, Any] | None = None,
        filename: str | None = None,
        raw_bytes: bytes | None = None,
    ) -> dict[str, Any]:
        try:
            canonical = standardize_erp_payload(
                source_system=source_system,
                company_name=company_name,
                period_label=period_label,
                currency=currency,
                json_payload=json_payload,
                filename=filename,
                raw_bytes=raw_bytes,
            )
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

        saved = self._repo.save_normalized_feed(
            {
                "owner_id": user.id,
                "feed_kind": "erp",
                "source_system": canonical["source_system"],
                "company_name": canonical["company"],
                "period_label": canonical["period"],
                "currency": canonical["currency"],
                "canonical_payload": canonical,
                "raw_mapping_stats": {"confidence_pct": canonical["mapping_confidence_pct"], "mapped": canonical["mapped_columns"]},
            }
        )
        return {"feed": saved, "canonical": canonical}


class StandardizeBankFeedUseCase:
    def __init__(self, repo: IConnectCostRepository) -> None:
        self._repo = repo

    def execute(
        self,
        *,
        user: User,
        bank_code: str,
        account_number: str,
        currency: str,
        json_payload: dict[str, Any] | None = None,
        filename: str | None = None,
        raw_bytes: bytes | None = None,
    ) -> dict[str, Any]:
        try:
            canonical = standardize_banking_payload(
                bank_code=bank_code,
                account_number=account_number,
                currency=currency,
                json_payload=json_payload,
                filename=filename,
                raw_bytes=raw_bytes,
            )
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

        saved = self._repo.save_normalized_feed(
            {
                "owner_id": user.id,
                "feed_kind": "banking",
                "source_system": canonical["bank"],
                "company_name": f"{canonical['bank'].upper()} ({canonical['account']})",
                "period_label": datetime.now(timezone.utc).strftime("%Y-%m"),
                "currency": canonical["currency"],
                "canonical_payload": canonical,
                "raw_mapping_stats": {"transactions_count": canonical["transactionsCount"]},
            }
        )
        return {"feed": saved, "canonical": canonical}


class GetCanonicalCompanyFinancialsUseCase:
    """GET /api/v1/connect/company/financials — Gateway Canónico para módulos internos e APIs."""

    def __init__(self, repo: IConnectCostRepository) -> None:
        self._repo = repo

    def execute(self, *, owner_id: UUID) -> dict[str, Any]:
        feeds = self._repo.list_normalized_feeds(owner_id=owner_id)
        erp_feeds = [f for f in feeds if f.get("feed_kind") == "erp"]
        bank_feeds = [f for f in feeds if f.get("feed_kind") == "banking"]
        latest_erp = erp_feeds[0]["canonical_payload"] if erp_feeds else None
        latest_bank = bank_feeds[0]["canonical_payload"] if bank_feeds else None

        return {
            "supported_erp_systems": list(SUPPORTED_ERP_SYSTEMS),
            "supported_banks": list(SUPPORTED_BANKS),
            "latest_financials": latest_erp,
            "latest_banking": latest_bank,
            "feeds": feeds,
        }


class ApplyConnectFeedToIpoUseCase:
    """Injecta um período normalizado pelo ViabilizA+ Connect no histórico de um Mandato IPO."""

    def __init__(
        self,
        repo: IConnectCostRepository,
        ipo_mandates: IIpoMandateRepository,
        ipo_entitlement: IpoEntitlementService,
    ) -> None:
        self._repo = repo
        self._mandates = ipo_mandates
        self._entitlement = ipo_entitlement

    def execute(self, *, user: User, mandate_id: UUID, feed_id: str | None = None) -> dict[str, Any]:
        self._entitlement.ensure_can_access_ipo(user)
        mandate = self._mandates.find_by_id(mandate_id)
        if mandate is None:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        if user.role != UserRole.ADMIN and mandate.owner_id != user.id:
            raise ValidationError("Sem permissão para alterar este mandato IPO.")

        erp_feeds = self._repo.list_normalized_feeds(owner_id=user.id, feed_kind="erp")
        if not erp_feeds:
            raise ValidationError("Normalize primeiro um ficheiro ERP/SAF-T em ViabilizA+ Connect.")

        chosen = next((f for f in erp_feeds if str(f.get("id")) == str(feed_id)), erp_feeds[0]) if feed_id else erp_feeds[0]
        cp = chosen["canonical_payload"]
        yr_label = str(cp.get("period") or "2025")[:4]
        rev = float(cp.get("revenue") or 0.0)
        cogs = float(cp.get("cogs") or (float(cp.get("expenses") or 0.0) * 0.65))
        opex = float(cp.get("opex") or (float(cp.get("expenses") or 0.0) * 0.35))
        ebitda = float(cp.get("ebitda") or max(0.0, rev - cogs - opex))
        ebit = float(cp.get("ebit") or ebitda * 0.88)
        net_inc = float(cp.get("netIncome") or ebit * 0.72)
        assets = float(cp.get("assets") or rev * 1.4)
        liab = float(cp.get("liabilities") or assets * 0.45)
        eq = float(cp.get("equity") or max(1.0, assets - liab))
        cfo = float(cp.get("operatingCashflow") or net_inc)

        hist_row = {
            "year": yr_label,
            "audited": True,
            "currency": cp.get("currency") or mandate.currency,
            "revenue": rev,
            "cogs": cogs,
            "gross_profit": round(rev - cogs, 2),
            "opex": opex,
            "ebitda": ebitda,
            "depreciation": round(max(0.0, ebitda - ebit), 2),
            "ebit": ebit,
            "interest": 0.0,
            "ebt": net_inc,
            "taxes": round(max(0.0, ebit - net_inc), 2),
            "net_income": net_inc,
            "cash": round(assets * 0.12, 2),
            "receivables": round(assets * 0.15, 2),
            "inventory": round(assets * 0.10, 2),
            "current_assets": round(assets * 0.37, 2),
            "fixed_assets": round(assets * 0.63, 2),
            "total_assets": assets,
            "current_liabilities": round(liab * 0.45, 2),
            "debt_total": round(liab * 0.65, 2),
            "total_liabilities": liab,
            "equity": eq,
            "cfo": cfo,
            "cfi": round(-rev * 0.06, 2),
            "cff": 0.0,
            "fcf": round(cfo - rev * 0.06, 2),
        }

        existing = [h for h in (mandate.historical_financials or []) if str(h.get("year")) != yr_label]
        existing.append(hist_row)
        existing.sort(key=lambda x: str(x.get("year")))
        mandate.historical_financials = existing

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
        return {"mandate": _serialize_mandate(saved), "imported_period": yr_label, "source_system": cp.get("source_system")}


class ManageConnectApiKeysUseCase:
    def __init__(
        self,
        repo: IConnectCostRepository,
        subscription_service: SubscriptionService | None = None,
    ) -> None:
        self._repo = repo
        self._subs = subscription_service

    def list_keys(self, *, user: User) -> list[dict[str, Any]]:
        return self._repo.list_api_keys(owner_id=user.id)

    def create_key(self, *, user: User, key_name: str, scopes: list[str] | None = None) -> dict[str, Any]:
        if not key_name.strip():
            raise ValidationError("Nome da chave API é obrigatório.")

        max_keys: int | None = None
        monthly_quota = 100
        if user.role == UserRole.ADMIN:
            monthly_quota = 100000
        elif self._subs is not None:
            caps = self._subs.get_capabilities(user.id)
            max_keys = int(caps.get("max_api_keys") or 1)
            monthly_quota = int(caps.get("api_monthly_quota") or 100)

        if max_keys is not None:
            active_keys = [k for k in self._repo.list_api_keys(owner_id=user.id) if k.get("is_active", True)]
            if len(active_keys) >= max_keys:
                raise ValidationError(
                    f"Limite de {max_keys} chaves API activas atingido para o seu plano. "
                    "Revogue uma chave existente ou actualize em /planos."
                )

        plain_key = f"vbz_live_{secrets.token_urlsafe(24)}"
        key_hash = hashlib.sha256(plain_key.encode("utf-8")).hexdigest()
        record = self._repo.create_api_key(
            {
                "owner_id": user.id,
                "key_name": key_name.strip(),
                "key_prefix": plain_key[:16],
                "key_hash": key_hash,
                "scopes": scopes or ["prices:read", "costing:write", "connect:read"],
                "monthly_quota": monthly_quota,
                "quota_period_ym": datetime.now(timezone.utc).strftime("%Y-%m"),
            }
        )
        return {"api_key": record, "plain_secret_once": plain_key}

    def revoke_key(self, *, user: User, key_id: UUID) -> dict[str, Any]:
        ok = self._repo.revoke_api_key(owner_id=user.id, key_id=key_id)
        if not ok:
            raise EntityNotFoundError("Chave API", str(key_id))
        return {"revoked": True}

    def authenticate_key(self, plain_key: str) -> dict[str, Any] | None:
        if not plain_key or not plain_key.startswith("vbz_"):
            return None
        key_hash = hashlib.sha256(plain_key.strip().encode("utf-8")).hexdigest()
        rec = self._repo.record_api_key_usage(key_hash=key_hash)
        if rec and rec.get("quota_exceeded"):
            raise ValidationError(
                f"Quota mensal ({rec.get('monthly_quota', 100)} req/mês) esgotada para esta chave API. "
                "Actualize o seu plano em /planos."
            )
        return rec
