"""Casos de uso do Africa Economic Observatory (AEO) & Policy Intelligence Engine."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.application.services.ipo_entitlement import IpoEntitlementService
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.ipo.ipo_use_cases import _serialize_mandate
from app.domain.catalog.aeo_countries_seed import (
    build_default_top_reforms,
    compute_economic_scenarios,
    compute_policy_scores,
    simulate_policy_shock,
)
from app.domain.catalog.sadc_sector_intelligence import SADC_COUNTRY_SECTOR_CATALOG
from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthorizationError, EntityNotFoundError, ValidationError
from app.domain.repositories.aeo_repository import IAeoRepository
from app.domain.repositories.ipo_mandate_repository import IIpoMandateRepository
from app.infrastructure.financial.ipo_valuation_engine import compute_ipo_valuation
from app.infrastructure.market_data.world_bank_adapter import sync_world_bank_indicators
from app.infrastructure.pdf.aeo_outlook_pdf import generate_aeo_outlook_pdf


def _extract_sector_opportunities(country_code: str) -> list[dict[str, Any]]:
    entry = SADC_COUNTRY_SECTOR_CATALOG.get(country_code.upper()) or {}
    sectors = entry.get("sectors") or {}
    out: list[dict[str, Any]] = []
    for sec, meta in sectors.items():
        tags = meta.get("tags") or []
        note = meta.get("promoted_note_pt") or meta.get("deficit_note_pt") or ""
        niches = (meta.get("promoted_niches_pt") or []) + (meta.get("deficit_niches_pt") or [])
        out.append(
            {
                "sector": sec,
                "tags": tags,
                "niches": niches[:4],
                "note": note,
                "opportunity_score": 88 if len(tags) >= 2 else 74,
            }
        )
    out.sort(key=lambda x: x["opportunity_score"], reverse=True)
    return out


class GetAeoOverviewUseCase:
    def __init__(self, aeo_repository: IAeoRepository) -> None:
        self._aeo = aeo_repository

    def execute(
        self,
        *,
        country_code: str = "AO",
        region: str | None = None,
    ) -> dict[str, Any]:
        countries = self._aeo.list_countries(region=region)
        selected_code = (country_code or "AO").strip().upper()
        selected = next((c for c in countries if c["country_code"] == selected_code), None)
        if selected is None and countries:
            selected = self._aeo.get_country(selected_code) or countries[0]

        if selected is not None:
            if not selected.get("policy_scores"):
                selected["policy_scores"] = compute_policy_scores(selected)
            if not selected.get("scenarios"):
                selected["scenarios"] = compute_economic_scenarios(selected)
            if not selected.get("top_reforms"):
                selected["top_reforms"] = build_default_top_reforms(selected)

        alerts = self._aeo.list_alerts(country_code=None, limit=25)
        country_alerts = [a for a in alerts if a.get("country_code") == (selected or {}).get("country_code")]
        sector_ops = _extract_sector_opportunities((selected or {}).get("country_code", "AO"))

        avg_aeo = round(
            sum(float((c.get("policy_scores") or {}).get("overall_aeo_index") or 55.0) for c in countries)
            / max(1, len(countries)),
            1,
        )
        total_gdp = round(sum(float(c.get("gdp_usd_billions") or 0.0) for c in countries), 1)

        return {
            "summary": {
                "countries_covered": len(countries),
                "combined_gdp_usd_billions": total_gdp,
                "regional_avg_aeo_index": avg_aeo,
                "active_alerts_count": len(alerts),
            },
            "countries": countries,
            "selected_country": selected,
            "sector_opportunities": sector_ops,
            "regulatory_alerts": alerts,
            "selected_country_alerts": country_alerts,
        }


class SyncAeoWorldBankUseCase:
    def __init__(self, aeo_repository: IAeoRepository) -> None:
        self._aeo = aeo_repository

    def execute(self, *, user: User) -> dict[str, Any]:
        if user.role not in (UserRole.ADMIN, UserRole.FINANCIAL, UserRole.BANK, UserRole.USER):
            raise ValidationError("Sem permissão para sincronizar o Observatório Económico.")
        countries = self._aeo.list_countries()
        updated, meta = sync_world_bank_indicators(countries)
        if updated:
            self._aeo.upsert_countries(updated)
        return {
            **meta,
            "message": f"Observatório sincronizado via World Bank Open Data ({meta['synced_countries']} países, {meta['indicators_updated']} séries).",
        }


class SimulateAeoPolicyUseCase:
    def __init__(
        self,
        aeo_repository: IAeoRepository,
        subscription_service: SubscriptionService | None = None,
    ) -> None:
        self._aeo = aeo_repository
        self._subs = subscription_service

    def execute(
        self,
        *,
        country_code: str,
        new_vat_rate_pct: float | None = None,
        new_cit_rate_pct: float | None = None,
        policy_rate_delta_bps: float = 0.0,
        fx_depreciation_pct: float = 0.0,
        import_tariff_delta_pct: float = 0.0,
        user: User | None = None,
    ) -> dict[str, Any]:
        if user is not None and self._subs is not None and user.role not in (UserRole.ADMIN, UserRole.BANK):
            caps = self._subs.get_capabilities(user.id)
            if not caps.get("aeo_simulator_and_export"):
                raise AuthorizationError(
                    "Simulador de choques macro-fiscais AEO disponível a partir dos planos Markets Institucional / Business. Actualize em /planos."
                )
        country = self._aeo.get_country(country_code)
        if country is None:
            raise EntityNotFoundError("País AEO", country_code)
        return simulate_policy_shock(
            country,
            new_vat_rate_pct=new_vat_rate_pct,
            new_cit_rate_pct=new_cit_rate_pct,
            policy_rate_delta_bps=policy_rate_delta_bps,
            fx_depreciation_pct=fx_depreciation_pct,
            import_tariff_delta_pct=import_tariff_delta_pct,
        )


class CreateAeoAlertUseCase:
    def __init__(self, aeo_repository: IAeoRepository) -> None:
        self._aeo = aeo_repository

    def execute(self, *, user: User, payload: dict[str, Any]) -> dict[str, Any]:
        if user.role not in (UserRole.ADMIN, UserRole.FINANCIAL, UserRole.BANK):
            raise ValidationError("Apenas Administradores, Consultores e Bancos podem publicar alertas regulatórios.")
        if not payload.get("title_pt") or not payload.get("summary_pt"):
            raise ValidationError("Título e resumo do alerta regulatório são obrigatórios.")
        return self._aeo.create_alert(payload)


class ExportAeoOutlookPdfUseCase:
    def __init__(
        self,
        aeo_repository: IAeoRepository,
        subscription_service: SubscriptionService | None = None,
    ) -> None:
        self._aeo = aeo_repository
        self._subs = subscription_service

    def execute(
        self,
        *,
        country_code: str = "AO",
        language: str = "pt",
        user: User | None = None,
    ) -> tuple[bytes, str]:
        if user is not None and self._subs is not None and user.role not in (UserRole.ADMIN, UserRole.BANK, UserRole.FINANCIAL):
            caps = self._subs.get_capabilities(user.id)
            if not caps.get("aeo_simulator_and_export"):
                raise ValidationError(
                    "Exportação AEO Outlook PDF disponível a partir dos planos Business / Institucional. "
                    "Actualize a sua assinatura em /planos."
                )
        norm_lang = (language or "pt").strip().lower()
        if norm_lang not in ("pt", "en", "fr"):
            norm_lang = "pt"
        country = self._aeo.get_country(country_code)
        if country is None:
            raise EntityNotFoundError("País AEO", country_code)
        alerts = self._aeo.list_alerts(country_code=country["country_code"], limit=15)
        sector_ops = _extract_sector_opportunities(country["country_code"])
        pdf_bytes = generate_aeo_outlook_pdf(
            country=country,
            alerts=alerts,
            sector_opportunities=sector_ops,
            language=norm_lang,
        )
        fname = f"AEO_Outlook_{country['country_code']}_{norm_lang}.pdf"
        return pdf_bytes, fname


class ApplyAeoMacroToIpoUseCase:
    """Injecta CRP, inflação e crescimento PIB reais do AEO num Mandato IPO e recalcula Valuation."""

    def __init__(
        self,
        aeo_repository: IAeoRepository,
        ipo_mandate_repository: IIpoMandateRepository,
        ipo_entitlement_service: IpoEntitlementService,
    ) -> None:
        self._aeo = aeo_repository
        self._mandates = ipo_mandate_repository
        self._entitlement = ipo_entitlement_service

    def execute(self, *, user: User, mandate_id: UUID, country_code: str) -> dict[str, Any]:
        self._entitlement.ensure_can_access_ipo(user)
        mandate = self._mandates.find_by_id(mandate_id)
        if mandate is None:
            raise EntityNotFoundError("Mandato IPO", str(mandate_id))
        if user.role != UserRole.ADMIN and mandate.owner_id != user.id:
            raise ValidationError("Sem permissão para alterar este mandato IPO.")

        country = self._aeo.get_country(country_code)
        if country is None:
            raise EntityNotFoundError("País AEO", country_code)

        v_inputs = dict(mandate.valuation_inputs or {})
        macro = dict(v_inputs.get("macro") or {})
        macro["country_risk_premium_pct"] = round(float(country.get("country_risk_premium_pct") or 5.0), 2)
        macro["inflation_pct"] = round(float(country.get("inflation_pct") or 10.0), 2)
        macro["gdp_growth_pct"] = round(float(country.get("gdp_growth_pct") or 3.5), 2)
        macro["aeo_country_source"] = country["country_code"]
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
            "applied_country": country["country_code"],
            "applied_crp_pct": macro["country_risk_premium_pct"],
            "applied_inflation_pct": macro["inflation_pct"],
            "applied_gdp_growth_pct": macro["gdp_growth_pct"],
        }
