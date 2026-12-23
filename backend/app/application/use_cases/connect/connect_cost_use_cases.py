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
from app.domain.repositories.aeo_repository import IAeoRepository
from app.domain.repositories.connect_cost_repository import IConnectCostRepository
from app.domain.repositories.fx_rate_repository import IFxRateRepository
from app.domain.repositories.ipo_mandate_repository import IIpoMandateRepository
from app.domain.services.connect_data_standardizer import (
    SUPPORTED_BANKS,
    SUPPORTED_ERP_SYSTEMS,
    standardize_banking_payload,
    standardize_erp_payload,
)
from app.domain.services.vmico_benchmark_engine import compute_price_benchmark
from app.domain.services.vmico_budget_engine import generate_dynamic_budget
from app.domain.services.vmico_forecast_engine import (
    SECTOR_INDEX_BASKETS,
    compute_composite_sector_indices,
    forecast_product_prices,
    forecast_product_sales,
)
from app.domain.services.vmico_mapping_engine import (
    map_item_to_master_product,
    normalize_product_text,
)
from app.domain.services.vmico_quality_engine import classify_price_observation
from app.infrastructure.financial.ipo_valuation_engine import compute_ipo_valuation
from app.infrastructure.market_data.numbeo_adapter import sync_numbeo_city_prices
from app.infrastructure.market_data.world_bank_adapter import sync_world_bank_icp
from app.infrastructure.pdf.vmico_market_report import generate_vmico_market_pdf


def _load_external_benchmark_caches(
    repo: IConnectCostRepository,
    *,
    country_code: str,
    city: str | None,
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    icp_rows = repo.list_external_icp_cache() if hasattr(repo, "list_external_icp_cache") else []
    icp_map = {str(r["country_code"]).upper(): r for r in icp_rows if r.get("country_code")}
    numbeo_rows = (
        repo.list_external_numbeo_cache(country_code=country_code, city=city)
        if hasattr(repo, "list_external_numbeo_cache")
        else []
    )
    numbeo_map = {str(r["product_code"]).lower(): r for r in numbeo_rows if r.get("product_code")}
    return icp_map, numbeo_map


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
            clean_items = [it for it in items if str(it.get("quality_status") or "VALID").upper() != "OUTLIER"]
            used_items = clean_items or items
            converted_vals = [
                fx_service.convert_amount(float(it["price"]), str(it.get("currency") or base_ccy), out_ccy)
                for it in used_items
            ]
            aggregated.append(
                {
                    "product_code": p_code,
                    "product": used_items[0]["product_name"],
                    "country": cc,
                    "province": prov,
                    "unit": used_items[0]["unit"],
                    "currency": out_ccy,
                    "averagePrice": round(sum(converted_vals) / len(converted_vals), 2),
                    "minimumPrice": round(min(converted_vals), 2),
                    "maximumPrice": round(max(converted_vals), 2),
                    "sources": len(used_items),
                    "suppliers": sorted({str(it["supplier_name"]) for it in used_items}),
                    "lastUpdate": max(str(it.get("collected_at") or "") for it in used_items),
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
    def __init__(self, repo: IConnectCostRepository, fx_repo: IFxRateRepository | None = None) -> None:
        self._repo = repo
        self._fx_repo = fx_repo

    def execute(self, *, user: User, payload: dict[str, Any]) -> dict[str, Any]:
        if user.role not in (UserRole.ADMIN, UserRole.FINANCIAL, UserRole.BANK, UserRole.USER):
            raise ValidationError("Sem permissão para registar preços na Cost DB.")
        if self._fx_repo is not None:
            fx_service.ensure_db_fx_loaded(self._fx_repo)
        p_code = str(payload.get("product_code") or "").strip().lower()
        px = payload.get("price")
        if not p_code or px is None or float(px) <= 0:
            raise ValidationError("Código do produto e preço positivo são obrigatórios.")
        ccy = fx_service.normalize_currency(str(payload.get("currency") or "AOA"), default="AOA")
        country_code = str(payload.get("country_code") or "AO").upper().strip()
        province = str(payload.get("province") or "Luanda").strip()
        prods = self._repo.list_products()
        prod = next((p for p in prods if p["product_code"] == p_code), None)

        px_float = float(px)
        px_usd = round(fx_service.convert_amount(px_float, ccy, "USD"), 4)
        fx_rate = round(fx_service.convert_amount(1.0, "USD", ccy), 6)

        peers = self._repo.list_prices(country_code=country_code, product_code=p_code, province=province)
        if not peers:
            peers = self._repo.list_prices(country_code=country_code, product_code=p_code)
        peer_usd = [
            float(p.get("price_usd") or fx_service.convert_amount(float(p["price"]), str(p.get("currency") or "AOA"), "USD"))
            for p in peers
            if float(p.get("price") or 0) > 0 and str(p.get("quality_status") or "VALID").upper() != "OUTLIER"
        ]
        ref_usd = (
            fx_service.convert_amount(float(prod["base_price_aoa"]), "AOA", "USD")
            if prod and float(prod.get("base_price_aoa") or 0) > 0
            else None
        )
        qa = classify_price_observation(
            candidate_price_usd=px_usd,
            peer_prices_usd=peer_usd,
            reference_price_usd=ref_usd,
        )

        return self._repo.add_market_price(
            {
                "product_code": p_code,
                "product_name": payload.get("product_name") or (prod["name_pt"] if prod else p_code),
                "country_code": country_code,
                "province": province,
                "city": payload.get("city") or province,
                "supplier_name": payload.get("supplier_name") or f"Recolha ({user.email})",
                "price": px_float,
                "currency": ccy,
                "exchange_rate": fx_rate,
                "price_usd": px_usd,
                "quantity": float(payload.get("quantity") or 1.0),
                "unit": payload.get("unit") or (prod["unit"] if prod else "Unidade"),
                "source_type": str(payload.get("source_type") or "user_proforma"),
                "verified": user.role in (UserRole.ADMIN, UserRole.FINANCIAL) and qa.quality_status == "VALID",
                "confidence_level": (
                    0.90
                    if (user.role in (UserRole.ADMIN, UserRole.FINANCIAL) and qa.quality_status == "VALID")
                    else 0.45
                ),
                # V-SEC-19 / VFTA-DQ-001: contribuições de utilizadores comuns entram em quarentena (PENDING)
                "quality_status": (
                    qa.quality_status if user.role in (UserRole.ADMIN, UserRole.FINANCIAL) else "PENDING"
                ),
                "z_score": qa.z_score,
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

        allowed_scopes = {
            "prices:read",
            "prices:write",
            "costing:write",
            "connect:read",
            "erp:read",
            "erp:write",
            "markets:read",
        }
        requested_scopes = scopes if scopes is not None else ["prices:read", "costing:write", "connect:read"]
        if not isinstance(requested_scopes, list) or not requested_scopes:
            raise ValidationError("Lista de 'scopes' inválida ou vazia.")
        normalized_scopes = [str(s).strip().lower() for s in requested_scopes if str(s).strip()]
        invalid_scopes = [s for s in normalized_scopes if s not in allowed_scopes]
        if invalid_scopes:
            raise ValidationError(
                f"Scope(s) de API não permitidos: {', '.join(invalid_scopes)}."
            )

        plain_key = f"vbz_live_{secrets.token_urlsafe(24)}"
        key_hash = hashlib.sha256(plain_key.encode("utf-8")).hexdigest()
        record = self._repo.create_api_key(
            {
                "owner_id": user.id,
                "key_name": key_name.strip(),
                "key_prefix": plain_key[:16],
                "key_hash": key_hash,
                "scopes": normalized_scopes,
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


# ── V-MICO Sprint 1: ERP Invoice Import, Product Mapping, Outliers & Benchmarks


class ImportErpInvoicesUseCase:
    """POST /api/v1/erp/import — Recolha de faturas ERP por linha, normalização e deteção Z-Score/IQR."""

    def __init__(self, repo: IConnectCostRepository, fx_repo: IFxRateRepository | None = None) -> None:
        self._repo = repo
        self._fx_repo = fx_repo

    def execute(self, *, owner_id: UUID, payload: dict[str, Any]) -> dict[str, Any]:
        if self._fx_repo is not None:
            fx_service.ensure_db_fx_loaded(self._fx_repo)

        items = payload.get("items") or payload.get("lines") or []
        if not isinstance(items, list) or not items:
            raise ValidationError("A fatura ERP deve conter pelo menos um item em `items[]`.")

        inv_number = str(payload.get("invoice_number") or payload.get("invoiceNumber") or "").strip()
        if not inv_number:
            raise ValidationError("O campo `invoice_number` é obrigatório.")

        country_code = str(payload.get("country") or payload.get("country_code") or "AO").upper().strip()
        province = str(payload.get("province") or payload.get("city") or "Luanda").strip()
        city = str(payload.get("city") or province).strip()
        ccy = fx_service.normalize_currency(str(payload.get("currency") or "AOA"), default="AOA")
        supplier = str(payload.get("supplier") or "Fornecedor ERP").strip()
        source_sys = str(payload.get("source_system") or "erp").strip().lower()
        company_name = str(payload.get("company_name") or f"Empresa #{payload.get('company_id') or 'ERP'}").strip()
        inv_date = str(payload.get("invoice_date") or datetime.now(timezone.utc).date().isoformat())

        products = self._repo.list_products()
        by_code = {str(p["product_code"]).lower(): p for p in products}
        aliases = self._repo.list_product_aliases()
        existing_country_prices = self._repo.list_prices(country_code=country_code)

        fx_rate_usd = round(fx_service.convert_amount(1.0, "USD", ccy), 6)
        processed_lines: list[dict[str, Any]] = []
        diagnostic_lines: list[dict[str, Any]] = []
        mapped_count = 0
        published_count = 0
        outliers_count = 0
        suspects_count = 0
        total_amount = 0.0
        affected_codes: set[str] = set()

        for raw_item in items:
            if not isinstance(raw_item, dict):
                continue
            desc = str(raw_item.get("description") or raw_item.get("name") or raw_item.get("product") or "").strip()
            raw_sku = str(raw_item.get("sku") or raw_item.get("product_code") or raw_item.get("code") or "").strip() or None
            if not desc and raw_sku:
                desc = raw_sku
            qty = float(raw_item.get("quantity") or 1.0)
            if qty <= 0:
                qty = 1.0
            unit_px = float(raw_item.get("unit_price") or raw_item.get("unitPrice") or raw_item.get("price") or 0.0)
            net_amt = float(raw_item.get("net_amount") or raw_item.get("netAmount") or (qty * unit_px))
            if unit_px <= 0 and net_amt > 0:
                unit_px = round(net_amt / qty, 4)
            if not desc or unit_px <= 0:
                continue

            total_amount += net_amt
            match = map_item_to_master_product(
                description=desc,
                products=products,
                custom_aliases=aliases,
                raw_sku=raw_sku,
            )

            quality_status = "VALID"
            z_score = 0.0
            qa_reason = "Observação não mapeada ao catálogo mestre."
            px_usd = round(fx_service.convert_amount(unit_px, ccy, "USD"), 4)

            if match.product_code and match.product_code.lower() in by_code:
                mapped_count += 1
                prod = by_code[match.product_code.lower()]
                peers_usd = [
                    float(
                        p.get("price_usd")
                        or fx_service.convert_amount(float(p["price"]), str(p.get("currency") or "AOA"), "USD")
                    )
                    for p in existing_country_prices
                    if p.get("product_code") == match.product_code
                    and float(p.get("price") or 0) > 0
                    and str(p.get("quality_status") or "VALID").upper() != "OUTLIER"
                ]
                ref_usd = (
                    fx_service.convert_amount(float(prod.get("base_price_aoa") or 0.0), "AOA", "USD")
                    if float(prod.get("base_price_aoa") or 0.0) > 0
                    else None
                )
                qa = classify_price_observation(
                    candidate_price_usd=px_usd,
                    peer_prices_usd=peers_usd,
                    reference_price_usd=ref_usd,
                )
                quality_status = qa.quality_status
                z_score = qa.z_score
                qa_reason = qa.reason
                if quality_status == "OUTLIER":
                    outliers_count += 1
                elif quality_status == "SUSPECT":
                    suspects_count += 1

                # Publicar cotação anonimizada em cost_market_prices (outliers marcados como OUTLIER não distorcem médias)
                self._repo.add_market_price(
                    {
                        "product_code": match.product_code,
                        "product_name": prod.get("name_pt") or desc,
                        "country_code": country_code,
                        "province": province,
                        "city": city,
                        "supplier_name": f"ERP Anonimizado ({source_sys.upper()} · {province})",
                        "price": round(unit_px, 2),
                        "currency": ccy,
                        "exchange_rate": fx_rate_usd,
                        "price_usd": px_usd,
                        "quantity": qty,
                        "unit": raw_item.get("unit") or match.canonical_unit or prod.get("unit") or "un",
                        "source_type": "erp_invoice",
                        "invoice_reference": inv_number,
                        "verified": quality_status == "VALID",
                        "confidence_level": round(float(match.confidence), 2),
                        "quality_status": quality_status,
                        "z_score": z_score,
                        "collected_at": inv_date,
                    }
                )
                published_count += 1
                affected_codes.add(match.product_code)

            line_rec = {
                "product_code": match.product_code,
                "raw_sku": raw_sku,
                "description": desc,
                "quantity": qty,
                "unit": str(raw_item.get("unit") or match.canonical_unit or "un"),
                "unit_price": round(unit_px, 4),
                "net_amount": round(net_amt, 2),
                "mapping_confidence": match.confidence,
                "quality_status": quality_status,
                "z_score": z_score,
            }
            processed_lines.append(line_rec)
            diagnostic_lines.append(
                {
                    **line_rec,
                    "product_name": match.product_name,
                    "mapping_method": match.method,
                    "price_usd": px_usd,
                    "quality_reason": qa_reason,
                }
            )

        if not processed_lines:
            raise ValidationError("Nenhuma linha válida com descrição e unit_price positivo foi encontrada na fatura.")

        saved_inv = self._repo.save_erp_invoice(
            header={
                "owner_id": owner_id,
                "company_id": payload.get("company_id"),
                "company_name": company_name,
                "source_system": source_sys,
                "invoice_number": inv_number,
                "supplier": supplier,
                "country_code": country_code,
                "province": province,
                "city": city,
                "invoice_date": inv_date,
                "currency": ccy,
                "total_amount": round(total_amount, 2),
                "mapped_lines_count": mapped_count,
                "published_observations_count": published_count,
            },
            lines=processed_lines,
        )

        # Recalcular e gravar snapshot de benchmarks para todos os códigos afectados
        icp_map, numbeo_map = _load_external_benchmark_caches(self._repo, country_code=country_code, city=city)
        updated_benchmarks: list[dict[str, Any]] = []
        for code in sorted(affected_codes):
            prod = by_code[code.lower()]
            obs = self._repo.list_prices(country_code=country_code, product_code=code)
            bm = compute_price_benchmark(
                product=prod,
                observations=obs,
                country_code=country_code,
                city=city,
                display_currency=ccy,
                icp_cache_by_country=icp_map,
                numbeo_cache_by_code=numbeo_map,
            )
            self._repo.upsert_price_benchmark(bm)
            updated_benchmarks.append(bm)

        return {
            "invoice_id": saved_inv.get("id"),
            "invoice_number": inv_number,
            "country": country_code,
            "province": province,
            "currency": ccy,
            "total_amount": round(total_amount, 2),
            "total_lines": len(processed_lines),
            "mapped_lines": mapped_count,
            "observations_published": published_count,
            "outliers_flagged": outliers_count,
            "suspects_flagged": suspects_count,
            "lines": diagnostic_lines,
            "benchmarks_updated": updated_benchmarks,
        }


class ListErpInvoicesUseCase:
    def __init__(self, repo: IConnectCostRepository) -> None:
        self._repo = repo

    def execute(self, *, owner_id: UUID) -> dict[str, Any]:
        items = self._repo.list_erp_invoices(owner_id=owner_id)
        return {"items": items, "total": len(items)}


class QueryPriceBenchmarkUseCase:
    """GET /api/v1/prices/benchmark — Comparativo ERP vs Numbeo vs World Bank ICP + Outliers."""

    def __init__(self, repo: IConnectCostRepository, fx_repo: IFxRateRepository | None = None) -> None:
        self._repo = repo
        self._fx_repo = fx_repo

    def execute(
        self,
        *,
        item_query: str | None = None,
        country_code: str = "AO",
        city: str | None = None,
        display_currency: str | None = None,
    ) -> dict[str, Any]:
        if self._fx_repo is not None:
            fx_service.ensure_db_fx_loaded(self._fx_repo)

        from app.domain.catalog.country_packs import get_country_pack

        cc = (country_code or "AO").upper().strip()
        tgt_ccy = (
            fx_service.normalize_currency(display_currency, default="AOA")
            if display_currency
            else str(get_country_pack(cc)["currency"])
        )

        products = self._repo.list_products()
        by_code = {str(p["product_code"]).lower(): p for p in products}
        aliases = self._repo.list_product_aliases()

        # Resolver produto alvo (via código exacto ou Mapping Engine lexical/aliases)
        target_code: str | None = None
        mapping_info: dict[str, Any] | None = None
        if item_query and item_query.strip():
            q_clean = item_query.strip().lower()
            if q_clean in by_code:
                target_code = by_code[q_clean]["product_code"]
                mapping_info = {"product_code": target_code, "confidence": 1.0, "method": "code_exact"}
            else:
                match = map_item_to_master_product(
                    description=item_query,
                    products=products,
                    custom_aliases=aliases,
                )
                if match.product_code:
                    target_code = match.product_code
                    mapping_info = match.to_dict()
                else:
                    raise EntityNotFoundError("Produto de Benchmark", item_query)

        if target_code:
            prod = by_code[target_code.lower()]
            icp_map, numbeo_map = _load_external_benchmark_caches(self._repo, country_code=cc, city=city)
            obs = self._repo.list_prices(
                country_code=cc,
                product_code=target_code,
                province=city if city and city.lower() not in ("all", "todas") else None,
            )
            # Fallback para todas as províncias do país se a cidade específica não tiver amostras directas
            if not obs and city:
                obs = self._repo.list_prices(country_code=cc, product_code=target_code)

            bm = compute_price_benchmark(
                product=prod,
                observations=obs,
                country_code=cc,
                city=city,
                display_currency=tgt_ccy,
                icp_cache_by_country=icp_map,
                numbeo_cache_by_code=numbeo_map,
            )
            outliers_sample = [
                {
                    "supplier": o.get("supplier_name"),
                    "price": float(o.get("price") or 0),
                    "currency": o.get("currency"),
                    "province": o.get("province"),
                    "quality_status": o.get("quality_status"),
                    "z_score": float(o.get("z_score") or 0),
                    "collected_at": str(o.get("collected_at") or ""),
                }
                for o in obs
                if str(o.get("quality_status") or "VALID").upper() in ("OUTLIER", "SUSPECT")
            ][:10]
            observations_sample = [
                {
                    "supplier": o.get("supplier_name"),
                    "price": round(
                        fx_service.convert_amount(float(o.get("price") or 0), str(o.get("currency") or "AOA"), tgt_ccy),
                        2,
                    ),
                    "currency": tgt_ccy,
                    "province": o.get("province"),
                    "source_type": o.get("source_type"),
                    "quality_status": str(o.get("quality_status") or "VALID").upper(),
                    "z_score": float(o.get("z_score") or 0),
                    "collected_at": str(o.get("collected_at") or ""),
                }
                for o in obs[:15]
            ]
            return {
                **bm,
                "mapping": mapping_info,
                "observations": observations_sample,
                "anomalies": outliers_sample,
            }

        # Sem item específico: devolver painel comparativo dos principais itens âncora no país
        anchor_codes = [
            "cimento_50kg",
            "aco_varao_ton",
            "bloco_betao",
            "painel_solar_550w",
            "gerador_60kva",
            "gasoleo_litro",
            "fertilizante_npk_50kg",
            "salario_operario_mes",
            "salario_engenheiro_mes",
            "frete_ton_km",
            "pos_agt_terminal",
        ]
        all_country_obs = self._repo.list_prices(country_code=cc)
        obs_by_code: dict[str, list[dict[str, Any]]] = {}
        for o in all_country_obs:
            obs_by_code.setdefault(str(o.get("product_code") or "").lower(), []).append(o)

        icp_map, numbeo_map = _load_external_benchmark_caches(self._repo, country_code=cc, city=city)
        items_out: list[dict[str, Any]] = []
        for code in anchor_codes:
            prod = by_code.get(code)
            if not prod:
                continue
            bm = compute_price_benchmark(
                product=prod,
                observations=obs_by_code.get(code, []),
                country_code=cc,
                city=city,
                display_currency=tgt_ccy,
                icp_cache_by_country=icp_map,
                numbeo_cache_by_code=numbeo_map,
            )
            items_out.append(bm)

        return {
            "country": cc,
            "city": city or "Todas",
            "currency": tgt_ccy,
            "items": items_out,
            "total": len(items_out),
        }


class LearnProductAliasUseCase:
    """POST /api/v1/prices/aliases — Ensina ao Mapping Engine um novo sinónimo ERP -> product_code."""

    def __init__(self, repo: IConnectCostRepository) -> None:
        self._repo = repo

    def execute(self, *, raw_description: str, product_code: str, source_system: str = "manual") -> dict[str, Any]:
        norm = normalize_product_text(raw_description)
        pcode = str(product_code or "").strip().lower()
        if not norm or not pcode:
            raise ValidationError("`raw_description` e `product_code` são obrigatórios.")
        prods = self._repo.list_products()
        if not any(p["product_code"] == pcode for p in prods):
            raise EntityNotFoundError("Produto Cost DB", pcode)
        return self._repo.save_product_alias(
            {
                "alias_normalized": norm,
                "raw_example": raw_description.strip(),
                "product_code": pcode,
                "source_system": source_system,
                "confidence": 1.0,
            }
        )


# ── V-MICO Sprint 2: Composite Indices, Forecasting & Market Intelligence PDF


def _macro_drivers_for_country(aeo_repo: IAeoRepository | None, country_code: str) -> tuple[float, float]:
    """Lê inflação anual (%) e crescimento PIB (%) do AEO com fallback regional seguro."""
    default_infl, default_gdp = 14.0, 3.6
    if aeo_repo is None:
        return default_infl, default_gdp
    try:
        row = aeo_repo.get_country((country_code or "AO").upper().strip())
        if not row:
            return default_infl, default_gdp
        infl = float(row.get("inflation_pct") or row.get("inflation_rate") or default_infl)
        gdp = float(row.get("gdp_growth_pct") or row.get("real_gdp_growth_pct") or default_gdp)
        return max(1.0, infl), gdp
    except Exception:
        return default_infl, default_gdp


class QuerySectorIndicesUseCase:
    """GET /api/v1/indices — Índices Sectoriais Compostos (Construção, Industrial, Agro Base 100)."""

    def __init__(
        self,
        repo: IConnectCostRepository,
        fx_repo: IFxRateRepository | None = None,
        aeo_repo: IAeoRepository | None = None,
    ) -> None:
        self._repo = repo
        self._fx_repo = fx_repo
        self._aeo_repo = aeo_repo

    def execute(self, *, country_code: str = "AO", display_currency: str | None = None) -> dict[str, Any]:
        if self._fx_repo is not None:
            fx_service.ensure_db_fx_loaded(self._fx_repo)
        from app.domain.catalog.country_packs import get_country_pack

        cc = (country_code or "AO").upper().strip()
        ccy = (
            fx_service.normalize_currency(display_currency, default="AOA")
            if display_currency
            else str(get_country_pack(cc)["currency"])
        )
        infl, _ = _macro_drivers_for_country(self._aeo_repo, cc)

        basket_codes = sorted({code for meta in SECTOR_INDEX_BASKETS.values() for code in meta["weights"]})
        hist_by_prod: dict[str, list[dict[str, Any]]] = {}
        for code in basket_codes:
            rows = self._repo.list_price_history(product_code=code, country_code=cc)
            if not rows:
                rows = self._repo.list_price_history(product_code=code, country_code="AO")
            hist_by_prod[code] = rows

        result = compute_composite_sector_indices(
            history_by_product=hist_by_prod,
            country_code=cc,
            display_currency=ccy,
            annual_inflation_pct=infl,
        )
        to_persist = [
            pt
            for idx_meta in (result.get("indices") or {}).values()
            for pt in (idx_meta.get("series") or [])
        ]
        self._repo.upsert_sector_indices(to_persist)
        return result


class ForecastProductPriceUseCase:
    """GET /api/v1/forecast/price — Previsão Holt-Winters Damped Trend (NumPy) + Banda 85%."""

    def __init__(
        self,
        repo: IConnectCostRepository,
        fx_repo: IFxRateRepository | None = None,
        aeo_repo: IAeoRepository | None = None,
    ) -> None:
        self._repo = repo
        self._fx_repo = fx_repo
        self._aeo_repo = aeo_repo

    def execute(
        self,
        *,
        item_query: str = "cimento_50kg",
        country_code: str = "AO",
        province: str | None = None,
        horizon_months: int = 6,
        display_currency: str | None = None,
    ) -> dict[str, Any]:
        if self._fx_repo is not None:
            fx_service.ensure_db_fx_loaded(self._fx_repo)
        from app.domain.catalog.country_packs import get_country_pack

        cc = (country_code or "AO").upper().strip()
        ccy = (
            fx_service.normalize_currency(display_currency, default="AOA")
            if display_currency
            else str(get_country_pack(cc)["currency"])
        )
        products = self._repo.list_products()
        by_code = {str(p["product_code"]).lower(): p for p in products}
        aliases = self._repo.list_product_aliases()

        q_clean = (item_query or "cimento_50kg").strip()
        if q_clean.lower() in by_code:
            prod = by_code[q_clean.lower()]
        else:
            match = map_item_to_master_product(description=q_clean, products=products, custom_aliases=aliases)
            if not match.product_code:
                raise EntityNotFoundError("Produto para Previsão", q_clean)
            prod = by_code[match.product_code.lower()]

        p_code = str(prod["product_code"])
        hist_uc = QueryPriceHistoryUseCase(self._repo, self._fx_repo or SimpleStubFxRepo())
        hist_res = hist_uc.execute(
            product_code=p_code,
            country_code=cc,
            province=province if province and province.lower() not in ("all", "todas") else None,
            display_currency=ccy,
        )
        hist_pts = hist_res.get("history") or []
        fallback_px = fx_service.convert_amount(float(prod.get("base_price_aoa") or 0.0), "AOA", ccy)
        infl, _ = _macro_drivers_for_country(self._aeo_repo, cc)

        fc = forecast_product_prices(
            history_points=hist_pts,
            horizon_months=horizon_months,
            fallback_price=fallback_px,
            annual_inflation_pct=infl,
        )
        prov_label = (province or "Todas").strip() or "Todas"
        persist_rows = [
            {
                "product_code": p_code,
                "country_code": cc,
                "province": prov_label,
                "currency": ccy,
                "forecast_ym": pt["date"],
                "predicted_price": pt["predicted_price"],
                "lower_bound": pt["lower_bound"],
                "upper_bound": pt["upper_bound"],
                "confidence": pt["confidence"],
                "model_name": fc["model_name"],
            }
            for pt in fc["forecast"]
        ]
        self._repo.upsert_price_forecasts(persist_rows)

        return {
            "product_code": p_code,
            "product_name": prod.get("name_pt") or prod.get("name_en") or p_code,
            "unit": prod.get("unit") or "un",
            "country": cc,
            "province": prov_label,
            "currency": ccy,
            "macro_inflation_anchor_pct": infl,
            "history": hist_pts,
            **fc,
        }


class SimpleStubFxRepo:
    """Fallback minimal quando ForecastProductPriceUseCase é instanciado em testes sem FX repo."""

    def list_rates(self) -> list[dict[str, Any]]:
        return []


class ForecastProductSalesUseCase:
    """POST|GET /api/v1/forecast/sales — Previsão de volume e receita (Sazonalidade SADC + AEO PIB)."""

    def __init__(
        self,
        repo: IConnectCostRepository,
        fx_repo: IFxRateRepository | None = None,
        aeo_repo: IAeoRepository | None = None,
    ) -> None:
        self._repo = repo
        self._fx_repo = fx_repo
        self._aeo_repo = aeo_repo

    def execute(
        self,
        *,
        product_code: str = "cimento_50kg",
        country_code: str = "AO",
        province: str | None = None,
        base_monthly_volume: float = 1000.0,
        horizon_months: int = 12,
        display_currency: str | None = None,
        override_unit_price: float | None = None,
    ) -> dict[str, Any]:
        price_uc = ForecastProductPriceUseCase(self._repo, self._fx_repo, self._aeo_repo)
        px_fc = price_uc.execute(
            item_query=product_code,
            country_code=country_code,
            province=province,
            horizon_months=horizon_months,
            display_currency=display_currency,
        )
        fc_pts = px_fc["forecast"]
        if override_unit_price and float(override_unit_price) > 0 and fc_pts:
            ratio = float(override_unit_price) / max(1e-6, float(fc_pts[0]["predicted_price"]))
            fc_pts = [
                {
                    **pt,
                    "predicted_price": round(float(pt["predicted_price"]) * ratio, 2),
                    "lower_bound": round(float(pt["lower_bound"]) * ratio, 2),
                    "upper_bound": round(float(pt["upper_bound"]) * ratio, 2),
                }
                for pt in fc_pts
            ]

        _, gdp_growth = _macro_drivers_for_country(self._aeo_repo, px_fc["country"])
        res = forecast_product_sales(
            product_code=px_fc["product_code"],
            product_name=px_fc["product_name"],
            country_code=px_fc["country"],
            province=px_fc["province"],
            currency=px_fc["currency"],
            base_monthly_volume=base_monthly_volume,
            price_forecast=fc_pts,
            gdp_growth_pct=gdp_growth,
        )
        persist_rows = [
            {
                "product_code": res["product_code"],
                "country_code": res["country"],
                "province": res["province"],
                "currency": res["currency"],
                "forecast_ym": pt["forecast_ym"],
                "predicted_volume": pt["predicted_volume"],
                "predicted_revenue": pt["predicted_revenue"],
                "lower_revenue": pt["lower_revenue"],
                "upper_revenue": pt["upper_revenue"],
                "confidence": pt["confidence"],
                "model_name": res["model_name"],
            }
            for pt in res["forecast"]
        ]
        self._repo.upsert_sales_forecasts(persist_rows)
        return res


class ExportVmicoMarketPdfUseCase:
    """GET /api/v1/prices/report.pdf — Relatório PDF de Inteligência de Mercado & Observatório V-MICO."""

    def __init__(
        self,
        repo: IConnectCostRepository,
        fx_repo: IFxRateRepository | None = None,
        aeo_repo: IAeoRepository | None = None,
    ) -> None:
        self._repo = repo
        self._fx_repo = fx_repo
        self._aeo_repo = aeo_repo

    def execute(
        self,
        *,
        item_query: str = "cimento_50kg",
        country_code: str = "AO",
        city: str | None = None,
        display_currency: str | None = None,
        horizon_months: int = 6,
    ) -> dict[str, Any]:
        cc = (country_code or "AO").upper().strip()
        indices = QuerySectorIndicesUseCase(self._repo, self._fx_repo, self._aeo_repo).execute(
            country_code=cc,
            display_currency=display_currency,
        )
        ccy = indices["currency"]
        bm_panel = QueryPriceBenchmarkUseCase(self._repo, self._fx_repo).execute(
            item_query=None,
            country_code=cc,
            city=city,
            display_currency=ccy,
        )
        focus_bm = QueryPriceBenchmarkUseCase(self._repo, self._fx_repo).execute(
            item_query=item_query,
            country_code=cc,
            city=city,
            display_currency=ccy,
        )
        px_fc = ForecastProductPriceUseCase(self._repo, self._fx_repo, self._aeo_repo).execute(
            item_query=focus_bm["product_code"],
            country_code=cc,
            province=city,
            horizon_months=horizon_months,
            display_currency=ccy,
        )

        pdf_bytes = generate_vmico_market_pdf(
            country_code=cc,
            city=city or "Todas",
            currency=ccy,
            indices_payload=indices,
            benchmarks_list=bm_panel.get("items") or [],
            focus_benchmark=focus_bm,
            price_forecast_payload=px_fc,
        )
        return {
            "filename": f"Viabiliza_VMICO_Market_{cc}_{focus_bm['product_code']}.pdf",
            "pdf_bytes": pdf_bytes,
        }


# ── V-MICO Sprint 3: Dynamic Formula Budget Generator & Project Cost Bridge


class ListVmicoBudgetTemplatesUseCase:
    """GET /api/v1/budget/templates — Lista templates dinâmicos configuráveis para /budget/generate."""

    def __init__(self, repo: IConnectCostRepository) -> None:
        self._repo = repo

    def execute(self) -> dict[str, Any]:
        templates = self._repo.list_budget_templates()
        return {
            "items": [
                {
                    "template_code": t["template_code"],
                    "name_pt": t["name_pt"],
                    "name_en": t["name_en"],
                    "sector": t["sector"],
                    "project_type": t["project_type"],
                    "project_size": t.get("project_size", "medium"),
                    "default_capacity": float(t.get("default_capacity") or 10000.0),
                    "capacity_unit": t.get("capacity_unit") or "un/ano",
                    "default_area_m2": float(t.get("default_area_m2") or 2500.0),
                    "default_employees": int(t.get("default_employees") or 40),
                    "lines_count": len(t.get("lines") or []),
                }
                for t in templates
            ],
            "total": len(templates),
        }


class GenerateDynamicBudgetUseCase:
    """POST /api/v1/budget/generate — Orçamentação por fórmulas V-MICO + injecção em Projecto."""

    def __init__(
        self,
        repo: IConnectCostRepository,
        fx_repo: IFxRateRepository | None = None,
        bulk_creator: Any = None,
    ) -> None:
        self._repo = repo
        self._fx_repo = fx_repo
        self._bulk_creator = bulk_creator

    def execute(
        self,
        *,
        project_type: str = "water_factory",
        country_code: str = "AO",
        province: str | None = None,
        capacity: float | None = None,
        area_m2: float | None = None,
        employees: int | None = None,
        display_currency: str | None = None,
        target_project_id: UUID | None = None,
        actor_id: UUID | None = None,
    ) -> dict[str, Any]:
        if self._fx_repo is not None:
            fx_service.ensure_db_fx_loaded(self._fx_repo)
        from app.domain.catalog.country_packs import get_country_pack

        cc = (country_code or "AO").upper().strip()
        ccy = (
            fx_service.normalize_currency(display_currency, default="AOA")
            if display_currency
            else str(get_country_pack(cc)["currency"])
        )
        prov = (province or "").strip() or (
            next((v["province"] for v in PROVINCE_LOGISTICS_FACTORS.values() if v["country"] == cc), "Luanda")
        )

        p_type = (project_type or "water_factory").strip().lower()
        templates = self._repo.list_budget_templates()
        tpl = next((t for t in templates if str(t["template_code"]).lower() == p_type), None)

        live_prices = self._repo.list_prices(country_code=cc)
        products = self._repo.list_products()

        if tpl is not None:
            budget = generate_dynamic_budget(
                template=tpl,
                products=products,
                live_prices=live_prices,
                country_code=cc,
                province=prov,
                display_currency=ccy,
                capacity=capacity,
                area_m2=area_m2,
                employees=employees,
            )
        else:
            # Fallback para tipologias clássicas de /project/costing (warehouse, clinic, hotel, retail_store)
            para = compute_parametric_project_costing(
                project_type=p_type,
                country_code=cc,
                province=prov,
                area_m2=float(area_m2 or 2500.0),
                employees=int(employees or 60),
                target_currency=ccy,
                live_prices=live_prices,
            )
            budget = {
                "template_code": p_type,
                "template_name": para["projectTypeLabel"],
                "sector": para["sectorCode"],
                "country": cc,
                "province": prov,
                "currency": ccy,
                "capacity": float(capacity or area_m2 or 2500.0),
                "capacity_unit": "m²",
                "area_m2": float(para["area_m2"]),
                "employees": int(para["employees"]),
                "regional_logistics_factor": para["regionalLogisticsFactor"],
                "capex_total": float(para.get("capexTotal") or para["totalCost"]),
                "opex_annual_total": float(para.get("opexTotalAnnual") or 0.0),
                "total_first_year_budget": round(
                    float(para.get("capexTotal") or para["totalCost"]) + float(para.get("opexTotalAnnual") or 0.0),
                    2,
                ),
                "capex_items": para.get("capexItems") or [],
                "opex_items": para.get("opexItems") or [],
            }

        injected_result: dict[str, Any] | None = None
        if target_project_id is not None:
            if actor_id is None or self._bulk_creator is None:
                raise ValidationError("Autenticação e conector de projecto necessários para injectar itens.")
            all_lines = [*budget["capex_items"], *budget["opex_items"]]
            bulk_payload = [
                {
                    "item_type": ln["item_type"],
                    "category": ln["category"],
                    "description": f"{ln['wbs_code'] + ' · ' if ln.get('wbs_code') else ''}{ln['description']}",
                    "quantity": ln["quantity"],
                    "unit": ln["unit"],
                    "unit_price": ln["unit_price"],
                    "currency": ccy,
                    "supplier_name": f"V-MICO Budget ({prov})",
                    "cost_center": ln.get("cost_center"),
                    "asset_class": ln.get("asset_class"),
                    "cost_group": "CAPEX" if ln["item_type"] == "capex" else "OPEX",
                }
                for ln in all_lines
            ]
            injected_result = self._bulk_creator.execute(
                actor_id=actor_id,
                project_id=target_project_id,
                items_data=bulk_payload,
            )

        return {
            **budget,
            "injected_to_project": injected_result,
        }


# ── Live External Benchmarks Sync & Provenance Status (WB ICP & Numbeo)


class SyncExternalBenchmarksUseCase:
    """POST /api/v1/prices/external/sync — Sincroniza World Bank ICP ao vivo (+ Numbeo API se configurada)."""

    def __init__(self, repo: IConnectCostRepository, numbeo_api_key: str = "") -> None:
        self._repo = repo
        self._numbeo_key = numbeo_api_key

    def execute(
        self,
        *,
        country_code: str = "AO",
        city: str = "Luanda",
    ) -> dict[str, Any]:
        icp_rows, icp_meta = sync_world_bank_icp()
        if icp_rows:
            self._repo.upsert_external_icp_cache(icp_rows)

        numbeo_rows, numbeo_meta = sync_numbeo_city_prices(
            country_code=country_code,
            city=city,
            api_key=self._numbeo_key,
        )
        if numbeo_rows:
            self._repo.upsert_external_numbeo_cache(numbeo_rows)

        return {
            "icp": icp_meta,
            "numbeo": numbeo_meta,
            "countries_cached": self._repo.list_external_icp_cache(),
        }


class GetExternalBenchmarksStatusUseCase:
    """GET /api/v1/prices/external/status — Estado real das fontes externas ICP e Numbeo."""

    def __init__(self, repo: IConnectCostRepository, numbeo_api_key: str = "") -> None:
        self._repo = repo
        self._numbeo_key = numbeo_api_key

    def execute(self, *, country_code: str = "AO", city: str | None = None) -> dict[str, Any]:
        icp_rows = self._repo.list_external_icp_cache()
        cc = (country_code or "AO").upper().strip()
        icp_country = next((r for r in icp_rows if str(r.get("country_code")).upper() == cc), None)
        numbeo_rows = self._repo.list_external_numbeo_cache(country_code=cc, city=city)
        return {
            "country": cc,
            "icp_live_cached": icp_country is not None,
            "icp_countries_count": len(icp_rows),
            "icp_country": icp_country,
            "numbeo_api_configured": bool(self._numbeo_key.strip()),
            "numbeo_cached_items": len(numbeo_rows),
        }
