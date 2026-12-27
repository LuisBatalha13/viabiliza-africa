"""Use cases da metodologia unificada VIM® & VIRI® (Sprint VIM-1)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.application.services.project_access_policy import ProjectAccessPolicy
from app.application.services.project_context_resolver import ProjectContextResolver
from app.application.services.shared_project_capability_policy import SharedProjectCapabilityPolicy
from app.domain.catalog.vim_methodology import (
    build_opportunity_profile,
    compute_vim_assessment,
)
from app.domain.enums.project_capability import ProjectCapability
from app.domain.enums.vim_enums import StudyTier, VIMStage
from app.domain.exceptions.domain_exceptions import AuthorizationError
from app.domain.repositories.analysis_repository import (
    IFinancialAnalysisRepository,
    IFinancialAssumptionsRepository,
    IMonteCarloRepository,
)
from app.domain.repositories.cost_item_repository import ICostItemRepository
from app.domain.repositories.project_financing_repository import IProjectFinancingRepository
from app.domain.repositories.project_repository import IProjectRepository


def _safe_validation_runs(repo: Any, project: Any) -> list[dict]:
    if repo is None:
        return []
    try:
        runs = repo.list_runs(owner_id=project.owner_id, limit=25)
    except Exception:
        return []
    pid = str(project.id)
    cname = (project.company_name or "").strip().lower()
    matched = [
        r for r in runs
        if str(r.get("source_id") or "") == pid
        or (cname and (r.get("company_name") or "").strip().lower() == cname)
    ]
    return matched or runs[:1]


class GetVimAssessmentUseCase:
    """Devolve o diagnóstico completo VIM® (7 Estágios, 10 Módulos, Stage-Gate UNIDO e VIRI®)."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        cost_item_repository: ICostItemRepository,
        assumptions_repository: IFinancialAssumptionsRepository,
        analysis_repository: IFinancialAnalysisRepository,
        monte_carlo_repository: IMonteCarloRepository,
        project_financing_repository: IProjectFinancingRepository | None = None,
        validation_lab_repository: Any = None,
    ) -> None:
        self._ctx = context_resolver
        self._items = cost_item_repository
        self._assumptions = assumptions_repository
        self._analyses = analysis_repository
        self._mc = monte_carlo_repository
        self._financings = project_financing_repository
        self._validation = validation_lab_repository

    def execute(self, *, actor_id: UUID, project_id: UUID, language: str = "pt") -> dict[str, Any]:
        ctx = self._ctx.resolve(actor_id, project_id)
        project = ctx.project

        analyses = self._analyses.find_by_project(project_id, limit=1)
        latest = analyses[0] if analyses else None
        saved_assump = self._assumptions.find_by_project(project_id) or {}
        cost_items_raw = self._items.find_by_project(project_id)
        mc_list = self._mc.find_by_project(project_id, limit=1)
        latest_mc = mc_list[0].results if mc_list else None

        financings: list[dict] = []
        if self._financings is not None:
            try:
                fin_objs = self._financings.find_by_project(project_id)
                financings = [{"id": str(f.id), "bank_code": f.bank_code, "decision": f.decision} for f in fin_objs]
            except Exception:
                financings = []

        cost_dicts = [
            {
                "name": getattr(ci, "description", None) or getattr(ci, "name", None) or "",
                "item_type": ci.item_type.value if hasattr(ci.item_type, "value") else str(ci.item_type),
                "total_amount": float(ci.total_amount or 0),
                "currency": getattr(ci, "currency", None) or project.currency.value,
            }
            for ci in cost_items_raw
        ]
        indicators_summary = (latest.indicators or {}).get("summary") if latest else {}
        cash_flows = latest.cash_flows if latest else {}
        assumptions = latest.assumptions if latest else saved_assump
        validation_runs = _safe_validation_runs(self._validation, project)

        return compute_vim_assessment(
            project=project,
            assumptions=assumptions,
            indicators_summary=indicators_summary,
            cash_flows=cash_flows,
            cost_items=cost_dicts,
            bankable_diagnostics=getattr(project, "bankable_dossier", None),
            monte_carlo=latest_mc,
            validation_runs=validation_runs,
            financings=financings,
            language=language,
        )


class GenerateOpportunityProfileUseCase:
    """Gera e persiste o Perfil de Oportunidade & Concept Note (VIM-OPP · UNIDO ±30%)."""

    def __init__(
        self,
        context_resolver: ProjectContextResolver,
        access_policy: ProjectAccessPolicy,
        project_repository: IProjectRepository,
        cost_item_repository: ICostItemRepository,
        capability_policy: SharedProjectCapabilityPolicy | None = None,
    ) -> None:
        self._ctx = context_resolver
        self._policy = access_policy
        self._projects = project_repository
        self._items = cost_item_repository
        self._capabilities = capability_policy

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        language: str = "pt",
        set_opportunity_tier: bool = False,
        advance_stage: bool = False,
    ) -> dict[str, Any]:
        ctx = self._ctx.resolve(actor_id, project_id)
        project = ctx.project

        shared_edit = (
            self._capabilities.can(ctx.actor, project, ProjectCapability.EDIT_PROJECT.value)
            if self._capabilities
            else False
        )
        can_write = (
            project.owner_id == ctx.actor.id
            or str(getattr(ctx.actor.role, "value", ctx.actor.role)) == "admin"
            or shared_edit
        )
        if not can_write:
            raise AuthorizationError("Não tem permissão para gerar o perfil de oportunidade")

        cost_count = len(self._items.find_by_project(project_id))
        profile = build_opportunity_profile(
            project=project,
            cost_items_count=cost_count,
            language=language,
        )

        new_tier = StudyTier.OPPORTUNITY.value if set_opportunity_tier else None
        new_stage = None
        if advance_stage and getattr(project, "vim_stage", VIMStage.IDEAR.value) == VIMStage.IDEAR.value:
            new_stage = VIMStage.ANALISAR.value

        updated = self._projects.update(
            project_id,
            opportunity_profile=profile,
            study_tier=new_tier,
            vim_stage=new_stage,
        )
        return {
            "project_id": str(updated.id),
            "vim_stage": updated.vim_stage,
            "study_tier": updated.study_tier,
            "project_mode": updated.project_mode,
            "opportunity_profile": profile,
        }
