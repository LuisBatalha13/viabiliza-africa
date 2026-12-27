"""Serviço de Aplicação do Viabiliza+ Decision Intelligence (VDI).

Orquestra:
- Leitura segura do projecto e última análise financeira (Camada A).
- Persistência de evidências de pressupostos e histórico append-only de pareceres (SQL 081).
- Execução do motor determinístico de decisão (Camada B).
- Fallback gracioso caso a migração 081 ainda não tenha sido aplicada no Supabase.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.domain.decision.alternatives_engine import compare_investment_alternatives
from app.domain.decision.assumption_validator import AssumptionStatus
from app.domain.decision.bankability_readiness import compute_bankability_readiness
from app.domain.decision.calculation_lineage import build_calculation_lineage
from app.domain.decision.continuous_revaluation import run_continuous_revaluation
from app.domain.decision.decision_engine import RISK_PROFILES, evaluate_investment_decision
from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.ai.gemini_executive_analyst import explain_vdi_decision
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.supabase.response_helpers import get_rows

_EVIDENCES_TABLE = "project_assumption_evidences"
_OPINIONS_TABLE = "project_decision_opinions"
_EVIDENCES_COLS = "id,project_id,assumption_key,status,reported_value,source,notes,validated_by,validated_by_name,validated_at,created_at,updated_at"
_OPINIONS_COLS = "id,project_id,user_id,risk_profile,decision_code,viri_score,viri_experimental,confidence_level,hard_gates_json,opinion_json,model_version,created_at"


def _is_missing_vdi_table(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(
        tok in msg
        for tok in (
            _EVIDENCES_TABLE,
            _OPINIONS_TABLE,
            "42p01",
            "pgrst205",
            "does not exist",
        )
    )


class DecisionIntelligenceService:
    def __init__(self, container: Any) -> None:
        self._container = container

    def _sb(self) -> Any:
        return getattr(self._container, "supabase_client", None)

    def _resolve_project_and_access(self, actor_id: UUID, project_id: UUID) -> tuple[Any, Any]:
        ctx = self._container.project_context_resolver.resolve(actor_id, project_id)
        is_shared = bool(getattr(ctx, "is_shared", False))
        if not self._container.analysis_access_policy.can_view_analysis(
            ctx.actor,
            ctx.project,
            is_shared=is_shared,
        ):
            from app.domain.exceptions.domain_exceptions import AuthorizationError

            raise AuthorizationError("Sem permissão para aceder ao parecer de decisão deste projecto.")
        return ctx.actor, ctx.project

    def list_assumption_evidences(self, actor_id: UUID, project_id: UUID) -> dict[str, Any]:
        self._resolve_project_and_access(actor_id, project_id)
        sb = self._sb()
        if sb is None:
            return {"items": [], "migration_required": False}
        try:
            res = (
                sb.table(_EVIDENCES_TABLE)
                .select(_EVIDENCES_COLS)
                .eq("project_id", str(project_id))
                .order("updated_at", desc=True)
                .execute()
            )
            return {"items": get_rows(res), "migration_required": False}
        except Exception as exc:
            if _is_missing_vdi_table(exc):
                return {"items": [], "migration_required": True}
            raise

    def upsert_assumption_evidence(
        self,
        actor_id: UUID,
        project_id: UUID,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        actor, _project = self._resolve_project_and_access(actor_id, project_id)
        key = str(payload.get("assumption_key") or "").strip().lower()
        if not key or len(key) > 80:
            raise ValidationError("Campo 'assumption_key' é obrigatório.")
        status_raw = str(payload.get("status") or "").strip().upper()
        valid_statuses = {s.value for s in AssumptionStatus}
        if status_raw not in valid_statuses:
            raise ValidationError(f"Estado inválido. Use um de: {', '.join(sorted(valid_statuses))}.")
        source = str(payload.get("source") or "").strip()[:300]
        if status_raw == AssumptionStatus.VERIFIED.value and not source:
            raise ValidationError("Para classificar como VERIFIED é obrigatório informar a fonte documental ('source').")

        now_iso = datetime.now(timezone.utc).isoformat()
        actor_name = getattr(actor, "full_name", None) or getattr(actor, "email", None) or str(actor_id)
        row = {
            "project_id": str(project_id),
            "assumption_key": key,
            "status": status_raw,
            "reported_value": str(payload.get("reported_value"))[:120] if payload.get("reported_value") is not None else None,
            "source": source,
            "notes": str(payload.get("notes") or "").strip()[:1000] or None,
            "validated_by": str(actor_id),
            "validated_by_name": str(actor_name)[:160],
            "validated_at": now_iso,
            "updated_at": now_iso,
        }

        sb = self._sb()
        if sb is None:
            return {"item": row, "persisted": False, "migration_required": False}
        try:
            res = sb.table(_EVIDENCES_TABLE).upsert(row, on_conflict="project_id,assumption_key").execute()
            rows = get_rows(res)
            return {"item": rows[0] if rows else row, "persisted": True, "migration_required": False}
        except Exception as exc:
            if _is_missing_vdi_table(exc):
                return {"item": row, "persisted": False, "migration_required": True}
            raise

    def list_decision_history(self, actor_id: UUID, project_id: UUID, limit: int = 20) -> dict[str, Any]:
        self._resolve_project_and_access(actor_id, project_id)
        sb = self._sb()
        if sb is None:
            return {"items": [], "migration_required": False}
        try:
            res = (
                sb.table(_OPINIONS_TABLE)
                .select(_OPINIONS_COLS)
                .eq("project_id", str(project_id))
                .order("created_at", desc=True)
                .limit(max(1, min(int(limit), 50)))
                .execute()
            )
            return {"items": get_rows(res), "migration_required": False}
        except Exception as exc:
            if _is_missing_vdi_table(exc):
                return {"items": [], "migration_required": True}
            raise

    def _lookup_observatory_fx_reference(self, country: str) -> tuple[float | None, int]:
        """Consulta taxa de câmbio oficial D1/E4 do Observatório de Preços para o país (ponte automática)."""
        sb = self._sb()
        if sb is None:
            return None, 0
        try:
            cc = str(country or "AO").strip().upper()[:2]
            res = (
                sb.table("price_canonical_aggregates")
                .select("normalized_key,median_price_local,period_month")
                .eq("country", cc)
                .eq("quality_class", "D1")
                .order("period_month", desc=True)
                .limit(20)
                .execute()
            )
            rows = get_rows(res)
            fx_row = next((r for r in rows if r.get("normalized_key") == "wb_official_fx_lcu_per_usd"), None)
            fx_val = float(fx_row["median_price_local"]) if fx_row and fx_row.get("median_price_local") else None
            return fx_val, len(rows)
        except Exception:
            return None, 0

    def evaluate_project_decision(
        self,
        actor_id: UUID,
        project_id: UUID,
        *,
        risk_profile: str = "dfi_balanced",
        regulatory_flags: dict[str, Any] | None = None,
        persist: bool = True,
        include_ai_explanation: bool = False,
        locale: str = "pt",
    ) -> dict[str, Any]:
        actor, project = self._resolve_project_and_access(actor_id, project_id)
        analyses = self._container.analysis_repository.find_by_project(project_id, limit=1)
        if not analyses:
            raise ValidationError(
                "Execute primeiro o cálculo de viabilidade financeira do projecto antes de emitir o Parecer Independente VDI."
            )
        latest = analyses[0]
        assump_dict = dict(getattr(latest, "assumptions", None) or {})
        summary = dict(getattr(latest, "indicators_summary", None) or {})
        horizon = int(getattr(latest, "horizon_years", 5) or 5)
        initial_investment = float(getattr(project, "investment_amount", 0.0) or 0.0)
        if initial_investment <= 0 and assump_dict.get("capex_total"):
            initial_investment = float(assump_dict["capex_total"])

        assumptions = FinancialAssumptions.from_dict(assump_dict)

        # Verificar reconciliação contabilística (hard-gate)
        reconciliation_ok = True
        try:
            cf = getattr(latest, "cash_flows", None)
            if cf is not None:
                rec = FinancialReconciliationEngine().validate(
                    assumptions=assumptions,
                    cash_flows=cf,
                    summary=summary,
                    validated_capex_items_sum=initial_investment,
                    horizon_years=horizon,
                )
                reconciliation_ok = bool(getattr(rec, "is_valid", True))
        except Exception:
            reconciliation_ok = True

        # Carregar evidências persistidas (se disponíveis)
        ev_res = self.list_assumption_evidences(actor_id, project_id)
        evidences = ev_res.get("items") or []
        migration_required = bool(ev_res.get("migration_required"))

        sector_val = getattr(project.sector, "value", str(project.sector)) if getattr(project, "sector", None) else "general"
        country_val = getattr(project.country, "value", str(project.country)) if getattr(project, "country", None) else "AO"
        currency_val = getattr(project.currency, "value", str(project.currency)) if getattr(project, "currency", None) else "AOA"
        actor_name = getattr(actor, "full_name", None) or getattr(actor, "email", None)

        market_fx_ref, obs_matched = self._lookup_observatory_fx_reference(country_val)
        result = evaluate_investment_decision(
            project_name=str(getattr(project, "name", "Projecto")),
            sector=sector_val,
            country=country_val,
            currency=currency_val,
            initial_investment=initial_investment,
            horizon_years=horizon,
            assumptions=assumptions,
            summary=summary,
            regulatory_flags=regulatory_flags,
            assumption_evidences=evidences,
            reconciliation_ok=reconciliation_ok,
            risk_profile=risk_profile,
            market_fx_reference=market_fx_ref,
            analyst_name=actor_name,
        )
        result["observatory_benchmarks_matched"] = obs_matched

        # Camada C opcional: explicação narrativa Gemini estritamente vinculada ao veredicto determinístico
        ai_explanation = None
        if include_ai_explanation:
            ai_explanation = explain_vdi_decision(result, locale=locale)
        result["ai_explanation"] = ai_explanation

        # Persistir parecer append-only (auditável)
        opinion_id: str | None = None
        if persist and self._sb() is not None and not migration_required:
            try:
                ins = (
                    self._sb()
                    .table(_OPINIONS_TABLE)
                    .insert(
                        {
                            "project_id": str(project_id),
                            "user_id": str(actor_id),
                            "risk_profile": result["risk_profile"],
                            "decision_code": result["decision"],
                            "viri_score": result["viri"]["score"],
                            "viri_experimental": True,
                            "confidence_level": result["independent_opinion"]["8_assessment_confidence"]["level"],
                            "hard_gates_json": result["hard_gates"],
                            "opinion_json": result,
                            "model_version": result["model_version"],
                        }
                    )
                    .execute()
                )
                rows = get_rows(ins)
                if rows:
                    opinion_id = str(rows[0].get("id"))
            except Exception as exc:
                if _is_missing_vdi_table(exc):
                    migration_required = True
                else:
                    raise

        result["opinion_id"] = opinion_id
        result["migration_required"] = migration_required
        return result

    def compare_project_alternatives(
        self,
        actor_id: UUID,
        project_id: UUID,
        *,
        risk_profile: str = "dfi_balanced",
        custom_alternatives: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        _actor, project = self._resolve_project_and_access(actor_id, project_id)
        analyses = self._container.analysis_repository.find_by_project(project_id, limit=1)
        if not analyses:
            raise ValidationError(
                "Execute primeiro o cálculo de viabilidade financeira do projecto antes de comparar alternativas."
            )
        latest = analyses[0]
        assump_dict = dict(getattr(latest, "assumptions", None) or {})
        horizon = int(getattr(latest, "horizon_years", 5) or 5)
        initial_investment = float(getattr(project, "investment_amount", 0.0) or 0.0)
        if initial_investment <= 0 and assump_dict.get("capex_total"):
            initial_investment = float(assump_dict["capex_total"])

        assumptions = FinancialAssumptions.from_dict(assump_dict)
        profile = RISK_PROFILES.get(risk_profile, RISK_PROFILES["dfi_balanced"])
        currency_val = getattr(project.currency, "value", str(project.currency)) if getattr(project, "currency", None) else "AOA"

        return compare_investment_alternatives(
            project_name=str(getattr(project, "name", "Projecto")),
            currency=currency_val,
            assumptions=assumptions,
            initial_investment=initial_investment,
            horizon_years=horizon,
            custom_alternatives=custom_alternatives,
            min_dscr_required=profile["min_dscr"],
        )

    def get_calculation_lineage(self, actor_id: UUID, project_id: UUID) -> dict[str, Any]:
        _actor, project = self._resolve_project_and_access(actor_id, project_id)
        analyses = self._container.analysis_repository.find_by_project(project_id, limit=1)
        if not analyses:
            raise ValidationError(
                "Execute primeiro o cálculo financeiro do projecto para consultar a rastreabilidade das fórmulas."
            )
        latest = analyses[0]
        assump_dict = dict(getattr(latest, "assumptions", None) or {})
        summary = dict(getattr(latest, "indicators_summary", None) or {})
        horizon = int(getattr(latest, "horizon_years", 5) or 5)
        initial_investment = float(getattr(project, "investment_amount", 0.0) or 0.0)
        if initial_investment <= 0 and assump_dict.get("capex_total"):
            initial_investment = float(assump_dict["capex_total"])

        assumptions = FinancialAssumptions.from_dict(assump_dict)
        currency_val = getattr(project.currency, "value", str(project.currency)) if getattr(project, "currency", None) else "AOA"
        return build_calculation_lineage(
            project_name=str(getattr(project, "name", "Projecto")),
            currency=currency_val,
            assumptions=assumptions,
            summary=summary,
            initial_investment=initial_investment,
            horizon_years=horizon,
        )

    def get_bankability_readiness(self, actor_id: UUID, project_id: UUID) -> dict[str, Any]:
        _actor, project = self._resolve_project_and_access(actor_id, project_id)
        country_val = getattr(project.country, "value", str(project.country)) if getattr(project, "country", None) else "AO"
        sector_val = getattr(project.sector, "value", str(project.sector)) if getattr(project, "sector", None) else "general"
        currency_val = getattr(project.currency, "value", str(project.currency)) if getattr(project, "currency", None) else "AOA"
        has_tax_id = bool(str(getattr(project, "company_tax_id", "") or "").strip())

        cost_items_count = 0
        try:
            ci_repo = getattr(self._container, "cost_item_repository", None)
            if ci_repo is not None:
                cost_items_count = len(ci_repo.find_by_project(project_id) or [])
        except Exception:
            cost_items_count = 0

        ev_res = self.list_assumption_evidences(actor_id, project_id)
        evidences = ev_res.get("items") or []
        market_fx_ref, obs_matched = self._lookup_observatory_fx_reference(country_val)

        analyses = self._container.analysis_repository.find_by_project(project_id, limit=1)
        has_analysis = bool(analyses)
        reconciliation_ok = True
        assumption_quality = 35.0
        stress_resilience = 0.0
        dscr_min = None
        has_debt = False

        if analyses:
            latest = analyses[0]
            assump_dict = dict(getattr(latest, "assumptions", None) or {})
            summary = dict(getattr(latest, "indicators_summary", None) or {})
            horizon = int(getattr(latest, "horizon_years", 5) or 5)
            inv = float(getattr(project, "investment_amount", 0.0) or 0.0)
            if inv <= 0 and assump_dict.get("capex_total"):
                inv = float(assump_dict["capex_total"])
            assumptions = FinancialAssumptions.from_dict(assump_dict)
            has_debt = float(assumptions.debt_ratio) > 0.0
            vdi = evaluate_investment_decision(
                project_name=str(getattr(project, "name", "Projecto")),
                sector=sector_val,
                country=country_val,
                currency=currency_val,
                initial_investment=max(1.0, inv),
                horizon_years=horizon,
                assumptions=assumptions,
                summary=summary,
                assumption_evidences=evidences,
                reconciliation_ok=reconciliation_ok,
                market_fx_reference=market_fx_ref,
            )
            assumption_quality = float(vdi["assumptions_validation"]["quality_score_0_100"])
            stress_resilience = float(vdi["stress_tests"]["resilience_score_0_100"])
            dscr_min = vdi["independent_opinion"]["2_financial_rationale"].get("dscr_min")

        return compute_bankability_readiness(
            project_name=str(getattr(project, "name", "Projecto")),
            country=country_val,
            has_tax_id=has_tax_id,
            has_analysis=has_analysis,
            reconciliation_ok=reconciliation_ok,
            cost_items_count=cost_items_count,
            evidences_count=len(evidences),
            assumption_quality_score=assumption_quality,
            stress_resilience_score=stress_resilience,
            dscr_min=dscr_min,
            has_debt=has_debt,
            observatory_benchmarks_matched=obs_matched,
        )

    def revaluate_project_with_actuals(
        self,
        actor_id: UUID,
        project_id: UUID,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        _actor, project = self._resolve_project_and_access(actor_id, project_id)
        analyses = self._container.analysis_repository.find_by_project(project_id, limit=1)
        if not analyses:
            raise ValidationError(
                "Execute primeiro o estudo de viabilidade financeira antes de reavaliar com o realizado."
            )
        latest = analyses[0]
        assump_dict = dict(getattr(latest, "assumptions", None) or {})
        horizon = int(getattr(latest, "horizon_years", 5) or 5)
        planned_inv = float(getattr(project, "investment_amount", 0.0) or 0.0)
        if planned_inv <= 0 and assump_dict.get("capex_total"):
            planned_inv = float(assump_dict["capex_total"])

        assumptions = FinancialAssumptions.from_dict(assump_dict)
        sector_val = getattr(project.sector, "value", str(project.sector)) if getattr(project, "sector", None) else "general"
        country_val = getattr(project.country, "value", str(project.country)) if getattr(project, "country", None) else "AO"
        currency_val = getattr(project.currency, "value", str(project.currency)) if getattr(project, "currency", None) else "AOA"

        def _opt_float(k: str) -> float | None:
            v = payload.get(k)
            if v is None or v == "":
                return None
            return float(v)

        return run_continuous_revaluation(
            project_name=str(getattr(project, "name", "Projecto")),
            sector=sector_val,
            country=country_val,
            currency=currency_val,
            planned_assumptions=assumptions,
            planned_investment=planned_inv,
            horizon_years=horizon,
            actual_capex_eac=_opt_float("actual_capex_eac"),
            actual_revenue_annualized=_opt_float("actual_revenue_annualized"),
            actual_opex_annualized=_opt_float("actual_opex_annualized"),
            schedule_delay_months=int(payload.get("schedule_delay_months") or 0),
            completion_pct=float(payload.get("completion_pct") or 0.0),
            risk_profile=str(payload.get("risk_profile") or "dfi_balanced"),
        )
