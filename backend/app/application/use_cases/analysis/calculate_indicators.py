import json
from uuid import UUID

from app.application.interfaces.financial_calculator import IFinancialCalculator
from app.application.interfaces.hash_service import IHashService
from app.application.services.analysis_access_policy import AnalysisAccessPolicy
from app.application.services.analysis_context_builder import AnalysisContextBuilder
from app.application.services.project_context_resolver import ProjectContextResolver
from app.application.use_cases.analysis.mappers import to_analysis_output
from app.domain.enums.cost_item_type import CostItemType
from app.domain.exceptions.domain_exceptions import AuthorizationError, ValidationError
from app.domain.repositories.analysis_repository import (
    IFinancialAnalysisRepository,
    IFinancialAssumptionsRepository,
)
from app.domain.repositories.cost_item_repository import ICostItemRepository
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine


class CalculateIndicatorsUseCase:
    """UC19 — Calcular 60+ indicadores de viabilidade."""

    MIN_INDICATORS = 60

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        analysis_policy: AnalysisAccessPolicy,
        context_builder: AnalysisContextBuilder,
        cost_item_repository: ICostItemRepository,
        assumptions_repository: IFinancialAssumptionsRepository,
        analysis_repository: IFinancialAnalysisRepository,
        calculator: IFinancialCalculator,
        hash_service: IHashService,
    ) -> None:
        self._ctx = context_resolver
        self._policy = analysis_policy
        self._builder = context_builder
        self._items = cost_item_repository
        self._assumptions_repo = assumptions_repository
        self._analysis_repo = analysis_repository
        self._calculator = calculator
        self._hash = hash_service

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        assumptions_overrides: dict | None = None,
        language: str | None = None,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_execute_analysis(ctx.actor, ctx.project):
            raise AuthorizationError("Não tem permissão para calcular indicadores")

        cost_items = self._items.find_by_project(project_id)
        saved = self._assumptions_repo.find_by_project(project_id)
        assumptions = self._builder.build_assumptions(
            ctx.project, cost_items, overrides=assumptions_overrides, saved=saved
        )
        investment = self._builder.resolve_investment(
            ctx.project, cost_items, assumptions.to_dict()
        )
        horizon = ctx.project.project_horizon_years

        pref_lang = str(
            language
            or (assumptions_overrides or {}).get("language")
            or "pt"
        ).strip().lower()
        proj_currency = ctx.project.currency.value if hasattr(ctx.project.currency, "value") else str(ctx.project.currency or "AOA")
        cash_flows = self._calculator.build_cash_flows(assumptions, horizon, investment)
        result = self._calculator.calculate_indicators(
            assumptions,
            cash_flows,
            investment,
            horizon,
            currency=proj_currency,
            language=pref_lang,
        )

        if len(result.indicators) < self.MIN_INDICATORS:
            raise ValidationError(
                f"Cálculo incompleto: apenas {len(result.indicators)} indicadores"
            )

        capex_items_sum = sum(
            float(i.total_amount) for i in cost_items if i.item_type == CostItemType.CAPEX
        )
        opex_items_sum = sum(
            float(i.total_amount) for i in cost_items if i.item_type == CostItemType.OPEX
        )
        reconciliation = FinancialReconciliationEngine().validate(
            assumptions=assumptions,
            cash_flows=cash_flows,
            summary=result.summary,
            validated_capex_items_sum=capex_items_sum if (capex_items_sum > 0 and not (assumptions_overrides and assumptions_overrides.get("capex_total"))) else None,
            validated_opex_items_sum=opex_items_sum if (opex_items_sum > 0 and not (assumptions_overrides and assumptions_overrides.get("opex_annual"))) else None,
            horizon_years=horizon,
            currency=proj_currency,
        )
        if not reconciliation.is_reconciled:
            raise ValidationError(
                "Falha nos controlos de reconciliação financeira: "
                + "; ".join(reconciliation.errors[:3])
            )

        from app.domain.catalog.cost_centers import compute_cost_center_analytics
        from app.domain.catalog.depreciation_schedule import compute_legal_depreciation_schedule

        country_code = ctx.project.country.value if hasattr(ctx.project.country, "value") else str(ctx.project.country or "AO")
        legal_dep_sched = compute_legal_depreciation_schedule(
            cost_items,
            horizon_years=horizon,
            construction_years=int(getattr(assumptions, "construction_years", 0) or 0),
            salvage_value_pct=float(assumptions.salvage_value_pct),
            fallback_capex=float(investment),
            fallback_depreciation_years=int(assumptions.depreciation_years),
            country=country_code,
            language=pref_lang,
        )
        cc_analytics = compute_cost_center_analytics(
            cost_items,
            annual_revenue_y1=float(assumptions.annual_revenue_year1),
            fallback_capex=float(investment),
            fallback_opex=float(assumptions.opex_annual or 0.0),
            language=pref_lang,
        )

        assumptions_dict = assumptions.to_dict()
        self._assumptions_repo.upsert(project_id, assumptions_dict, actor_id)

        summary_with_rec = {
            **result.summary,
            "reconciliation_passed": reconciliation.is_reconciled,
            "reconciliation_controls_passed": f"{sum(1 for c in reconciliation.checks if c.passed)}/{len(reconciliation.checks)}",
            "reconciliation_warnings": reconciliation.warnings,
        }
        indicators_payload = {
            "items": [
                {
                    "key": i.key,
                    "label": i.label,
                    "value": i.value,
                    "unit": i.unit,
                    "category": i.category,
                }
                for i in result.indicators
            ],
            "by_category": result.indicators_by_category,
            "summary": summary_with_rec,
            "reconciliation": reconciliation.to_dict(),
            "legal_depreciation_schedule": legal_dep_sched,
            "cost_center_analytics": cc_analytics,
        }

        hash_input = json.dumps(
            {
                "assumptions": assumptions_dict,
                "cash_flows": cash_flows.to_dict(),
                "summary": result.summary,
            },
            sort_keys=True,
        )
        calculation_hash = self._hash.hash_string(hash_input)

        analysis = self._analysis_repo.create(
            project_id=project_id,
            assumptions=assumptions_dict,
            cash_flows=cash_flows.to_dict(),
            indicators=indicators_payload,
            indicators_count=len(result.indicators),
            calculation_hash=calculation_hash,
            created_by=actor_id,
        )

        output = to_analysis_output(analysis)
        output["summary"] = result.summary
        return output
