"""Casos de uso do módulo ViabilizA+ InvestControl 360 (PIPM / Viabiliza+ Execute)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from app.application.services.kanban_task_service import KanbanTaskService
from app.application.services.project_access_policy import ProjectAccessPolicy
from app.application.services.project_context_resolver import ProjectContextResolver
from app.application.services.shared_project_capability_policy import SharedProjectCapabilityPolicy
from app.application.services.subscription_service import SubscriptionService
from app.application.services.task_dependency_validator import TaskDependencyValidator
from app.application.services.terminal_monitoring_service import build_terminal_panel
from app.domain.enums.project_capability import ProjectCapability
from app.domain.catalog.investcontrol_evm_engine import (
    DEFAULT_COVENANT_TEMPLATES,
    build_approved_baseline_payload,
    compute_evm_and_wbs_variance,
    evaluate_covenants,
    simulate_change_order_impact,
)
from app.domain.catalog.pip_cpm_engine import build_default_pip_wbs_template, compute_pip_cpm_schedule
from app.domain.enums.project_status import ProjectStatus
from app.domain.enums.task_status import TaskStatus
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import (
    AuthorizationError,
    EntityNotFoundError,
    ValidationError,
)
from app.domain.repositories.analysis_repository import IFinancialAnalysisRepository
from app.domain.repositories.billing_integration_repository import IProjectBillingIntegrationRepository
from app.domain.repositories.connect_cost_repository import IConnectCostRepository
from app.domain.repositories.collaboration_repository import (
    IKanbanTaskRepository,
    ITaskDependencyRepository,
)
from app.domain.repositories.cost_item_repository import ICostItemRepository
from app.domain.repositories.investcontrol_repository import IInvestControlRepository
from app.domain.repositories.project_financing_repository import IProjectFinancingRepository
from app.domain.repositories.project_repository import IProjectRepository
from app.domain.repositories.project_share_repository import IProjectShareRepository
from app.domain.repositories.user_repository import IUserRepository
from app.domain.services.vmico_budget_engine import compute_vmico_investcontrol_risk_alerts
from app.infrastructure.pdf.investcontrol_report import build_investcontrol_executive_pdf


def _serialize_baseline(b) -> dict:
    return {
        "id": str(b.id),
        "project_id": str(b.project_id),
        "version": b.version,
        "is_active": b.is_active,
        "approval_source": b.approval_source,
        "approved_by": str(b.approved_by) if b.approved_by else None,
        "approved_at": b.approved_at.isoformat(),
        "currency": b.currency,
        "baseline_capex_total": float(b.baseline_capex_total),
        "baseline_opex_annual": float(b.baseline_opex_annual),
        "baseline_revenue_y1": float(b.baseline_revenue_y1),
        "target_npv": float(b.target_npv),
        "target_irr_pct": float(b.target_irr_pct),
        "target_payback_years": float(b.target_payback_years),
        "target_dscr": float(b.target_dscr),
        "baseline_hash": b.baseline_hash,
        "notes": b.notes,
    }


def _serialize_log(lg) -> dict:
    return {
        "id": str(lg.id),
        "wbs_code": lg.wbs_code,
        "cost_code": lg.cost_code,
        "cost_group": lg.cost_group,
        "period_label": lg.period_label,
        "physical_pct": float(lg.physical_pct),
        "planned_value": float(lg.planned_value),
        "earned_value": float(lg.earned_value),
        "committed_amount": float(lg.committed_amount),
        "actual_cost": float(lg.actual_cost),
        "revenue_actual": float(lg.revenue_actual),
        "evidence_ref": lg.evidence_ref,
        "notes": lg.notes,
        "logged_at": lg.logged_at.isoformat(),
    }


def _serialize_change(c) -> dict:
    return {
        "id": str(c.id),
        "request_type": c.request_type,
        "title": c.title,
        "justification": c.justification,
        "wbs_code": c.wbs_code,
        "cost_code": c.cost_code,
        "delta_capex": float(c.delta_capex),
        "delta_opex_annual": float(c.delta_opex_annual),
        "delta_days": int(c.delta_days),
        "simulated_npv": float(c.simulated_npv) if c.simulated_npv is not None else None,
        "simulated_irr_pct": float(c.simulated_irr_pct) if c.simulated_irr_pct is not None else None,
        "simulated_dscr": float(c.simulated_dscr) if c.simulated_dscr is not None else None,
        "status": c.status,
        "decided_at": c.decided_at.isoformat() if c.decided_at else None,
        "decision_notes": c.decision_notes,
        "created_at": c.created_at.isoformat(),
    }


def _has_active_financing_access(
    actor: Any,
    project_id: UUID,
    financing_repo: IProjectFinancingRepository | None = None,
) -> bool:
    """Verifica se o Banco ou Investidor financiou activamente o projecto (acesso automático ao InvestControl 360)."""
    if not getattr(actor, "is_active", False):
        return False
    # 1. Banco comercial/fomento com financiamento activo
    if actor.role == UserRole.BANK and financing_repo is not None and getattr(actor, "bank_code", None):
        try:
            rows = financing_repo.find_by_project(project_id, active_only=True)
            for row in rows:
                if row.is_portfolio_active() and row.bank_code.lower() == str(actor.bank_code).lower():
                    return True
        except Exception:
            pass
    # 2. Investidor (institucional ou individual) com compromisso/financiamento activo no Banco de Projectos (SQL 085)
    try:
        from flask import current_app

        container = current_app.extensions.get("container")
        sb = getattr(container, "supabase_client", None) if container is not None else None
        if sb is not None:
            res = (
                sb.table("deal_room_interests")
                .select("id")
                .eq("project_id", str(project_id))
                .eq("investor_user_id", str(actor.id))
                .eq("investcontrol_granted", True)
                .in_("status", ["committed", "funded"])
                .limit(1)
                .execute()
            )
            if res.data:
                return True
    except Exception:
        pass
    return False


def _can_write_investcontrol(
    ctx: Any,
    capability_policy: SharedProjectCapabilityPolicy | None,
    *capabilities: str,
) -> bool:
    """Impede utilizadores partilhados read-only de aprovar baseline, lançar EVM ou criar Change Orders."""
    if ctx.actor.role == UserRole.ADMIN or ctx.project.owner_id == ctx.actor.id:
        return True
    if not ctx.is_shared or capability_policy is None:
        return False
    return any(capability_policy.can(ctx.actor, ctx.project, cap) for cap in capabilities)


class ApproveStudyAndActivateInvestControlUseCase:
    """Aprova formalmente o estudo, congela a Linha de Base imutável e inicia o Terminal InvestControl 360."""

    def __init__(
        self,
        *,
        ctx_resolver: ProjectContextResolver,
        access_policy: ProjectAccessPolicy,
        projects: IProjectRepository,
        cost_items: ICostItemRepository,
        analyses: IFinancialAnalysisRepository,
        tasks: IKanbanTaskRepository,
        deps: ITaskDependencyRepository,
        investcontrol: IInvestControlRepository,
        kanban_task_service: KanbanTaskService,
        dep_validator: TaskDependencyValidator,
        subscriptions: SubscriptionService | None = None,
        capability_policy: SharedProjectCapabilityPolicy | None = None,
    ) -> None:
        self._ctx = ctx_resolver
        self._policy = access_policy
        self._projects = projects
        self._items = cost_items
        self._analyses = analyses
        self._tasks = tasks
        self._deps = deps
        self._ic = investcontrol
        self._kanban = kanban_task_service
        self._dep_validator = dep_validator
        self._subs = subscriptions
        self._caps = capability_policy

    def _ensure_entitlement(self, actor, project_id: UUID) -> None:
        if not self._subs or actor.role == UserRole.ADMIN:
            return
        caps = self._subs.get_capabilities(actor.id)
        if not caps.get("investcontrol_360"):
            raise ValidationError(
                "O módulo ViabilizA+ InvestControl 360 requer plano Starter ou superior. Actualize em /planos."
            )
        max_proj = caps.get("investcontrol_max_projects")
        if max_proj is not None:
            active_bases = self._ic.list_projects_with_active_baseline()
            other_ids = {b.project_id for b in active_bases if b.project_id != project_id}
            # Conta apenas projectos do próprio actor
            owned_count = 0
            for pid in other_ids:
                p = self._projects.find_by_id(pid)
                if p and p.owner_id == actor.id:
                    owned_count += 1
            if owned_count >= int(max_proj):
                raise ValidationError(
                    f"Limite de {max_proj} projectos activos no InvestControl 360 atingido no seu plano."
                )

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        approval_source: str = "project_approval",
        notes: str | None = None,
        seed_wbs_if_empty: bool = True,
        language: str = "pt",
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        is_financing_trigger = approval_source in ("financier_approval", "investor_approval")
        if not is_financing_trigger:
            if not _can_write_investcontrol(ctx, self._caps, ProjectCapability.EDIT_PROJECT.value):
                raise AuthorizationError("Sem permissão para aprovar e activar InvestControl 360 neste projecto")
            self._ensure_entitlement(ctx.actor, project_id)
        elif ctx.actor.role not in (UserRole.ADMIN, UserRole.BANK, UserRole.INVESTOR) and ctx.project.owner_id != ctx.actor.id:
            if not _has_active_financing_access(ctx.actor, project_id):
                raise AuthorizationError("Sem permissão de financiamento para activar InvestControl 360 neste projecto")

        tasks = self._tasks.find_by_project(project_id)
        if seed_wbs_if_empty and not tasks:
            packages, edges = build_default_pip_wbs_template(
                total_investment=float(ctx.project.investment_amount or 0),
                language=language,
            )
            pos = self._tasks.max_position(project_id, TaskStatus.TODO) + 1
            created_tasks = []
            for pkg in packages:
                t = self._kanban.create(
                    ctx.project,
                    title=pkg["title"],
                    description=pkg["description"],
                    assignee_id=None,
                    due_date=None,
                    status=TaskStatus.TODO,
                    position=pos,
                    created_by=actor_id,
                    wbs_code=pkg["wbs_code"],
                    duration_days=pkg["duration_days"],
                    optimistic_days=pkg["optimistic_days"],
                    most_likely_days=pkg["most_likely_days"],
                    pessimistic_days=pkg["pessimistic_days"],
                    raci_responsible=pkg["raci_responsible"],
                    raci_accountable=pkg["raci_accountable"],
                    raci_consulted=pkg["raci_consulted"],
                    raci_informed=pkg["raci_informed"],
                    phase_gate=pkg["phase_gate"],
                    budget_allocation=pkg["budget_allocation"],
                )
                created_tasks.append(t)
                pos += 1
            for pred_idx, succ_idx in edges:
                p_t, s_t = created_tasks[pred_idx], created_tasks[succ_idx]
                if not self._deps.exists(p_t.id, s_t.id):
                    self._dep_validator.validate_create(project_id, p_t.id, s_t.id)
                    self._deps.create(
                        project_id=project_id,
                        predecessor_task_id=p_t.id,
                        successor_task_id=s_t.id,
                        created_by=actor_id,
                    )
            tasks = self._tasks.find_by_project(project_id)

        cost_items = self._items.find_by_project(project_id)
        analyses = self._analyses.find_by_project(project_id, limit=1)
        latest_analysis = analyses[0] if analyses else None

        snap = build_approved_baseline_payload(
            project=ctx.project,
            cost_items=cost_items,
            analysis=latest_analysis,
            tasks=tasks,
        )
        baseline = self._ic.create_baseline(
            project_id=project_id,
            approval_source=approval_source,
            approved_by=actor_id,
            notes=notes,
            **snap,
        )
        self._ic.upsert_default_covenants(project_id, DEFAULT_COVENANT_TEMPLATES)

        updated_project = self._projects.update(
            project_id,
            status=ProjectStatus.APPROVED,
            vim_stage="implementar",
        )
        return {
            "activated": True,
            "project_status": updated_project.status.value,
            "vim_stage": getattr(updated_project, "vim_stage", "implementar"),
            "baseline": _serialize_baseline(baseline),
        }


class GetInvestControlDashboardUseCase:
    """Devolve o Cockpit InvestControl 360 completo do projecto."""

    def __init__(
        self,
        *,
        ctx_resolver: ProjectContextResolver,
        access_policy: ProjectAccessPolicy,
        analyses: IFinancialAnalysisRepository,
        tasks: IKanbanTaskRepository,
        deps: ITaskDependencyRepository,
        investcontrol: IInvestControlRepository,
        billing: IProjectBillingIntegrationRepository | None = None,
        financing: IProjectFinancingRepository | None = None,
        connect_cost: IConnectCostRepository | None = None,
        capability_policy: SharedProjectCapabilityPolicy | None = None,
    ) -> None:
        self._ctx = ctx_resolver
        self._policy = access_policy
        self._analyses = analyses
        self._tasks = tasks
        self._deps = deps
        self._ic = investcontrol
        self._billing = billing
        self._financing = financing
        self._connect_cost = connect_cost
        self._caps = capability_policy

    def execute(self, *, actor_id: UUID, project_id: UUID, language: str = "pt") -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        has_financing_access = _has_active_financing_access(ctx.actor, project_id, self._financing)
        if not self._policy.can_view(ctx.actor, ctx.project, is_shared=ctx.is_shared) and not has_financing_access:
            raise AuthorizationError("Sem acesso ao Terminal InvestControl 360 deste projecto")
        can_edit = _can_write_investcontrol(
            ctx,
            self._caps,
            ProjectCapability.EDIT_PROJECT.value,
            ProjectCapability.MANAGE_COSTS.value,
        )

        cur = (
            ctx.project.currency.value
            if hasattr(ctx.project.currency, "value")
            else str(ctx.project.currency or "AOA")
        )
        baseline = self._ic.get_active_baseline(project_id)
        if baseline is None:
            return {
                "activated": False,
                "can_edit": can_edit,
                "project_id": str(project_id),
                "project_name": ctx.project.name,
                "company_name": ctx.project.company_name,
                "project_status": ctx.project.status.value,
                "vim_stage": getattr(ctx.project, "vim_stage", "analisar"),
                "currency": cur,
                "baseline": None,
            }

        tasks = self._tasks.find_by_project(project_id)
        deps = self._deps.find_by_project(project_id)
        logs = self._ic.list_progress_logs(project_id, limit=250)
        changes = self._ic.list_change_requests(project_id)
        covenants = self._ic.list_covenants(project_id)
        integration = self._billing.find_by_project(project_id) if self._billing else None
        analyses = self._analyses.find_by_project(project_id, limit=1)
        latest_analysis = analyses[0] if analyses else None

        evm_data = compute_evm_and_wbs_variance(
            baseline=baseline,
            progress_logs=logs,
            tasks=tasks,
            change_requests=changes,
            billing_integration=integration,
        )
        terminal = build_terminal_panel(
            project=ctx.project,
            analysis=latest_analysis,
            integration=integration,
            physical_pct=float(evm_data["evm"]["weighted_physical_pct"]),
        )
        pip_schedule = compute_pip_cpm_schedule(tasks, deps, language=language)

        approved_capex_delta = float(evm_data["evm"]["approved_capex_changes"])
        approved_opex_delta = float(evm_data["evm"]["approved_opex_changes"])
        # Reflecte também eventual sobrecusto projectado (EAC - BAC) se positivo e EAC definido
        raw_eac = evm_data["evm"].get("eac")
        eac_over = max(0.0, float(raw_eac) - float(evm_data["evm"]["bac"])) if raw_eac is not None else 0.0
        live_impact = simulate_change_order_impact(
            baseline=baseline,
            delta_capex=approved_capex_delta + eac_over,
            delta_opex_annual=approved_opex_delta,
            delta_days=sum(int(c.delta_days) for c in changes if c.status == "approved"),
        )

        # DSCR real quando houver ERP ligado (EBITDA / Serviço Dívida) ou simulação
        erp_snap = (integration.latest_snapshot or {}) if integration else {}
        eb_real = float(erp_snap.get("ebitda") or 0)
        ds_real = float(erp_snap.get("debt_service") or 0)
        live_dscr = round(eb_real / ds_real, 2) if (eb_real > 0 and ds_real > 0) else float(live_impact["simulated_dscr"])

        cov_rows, blocking_breach = evaluate_covenants(
            covenants=covenants,
            metrics={
                "live_dscr": live_dscr,
                "cpi": float(evm_data["evm"]["cpi"]) if evm_data["evm"].get("cpi") is not None else None,
                "spi": float(evm_data["evm"]["spi"]) if evm_data["evm"].get("spi") is not None else None,
                "capex_overrun_pct": float(evm_data["evm"]["capex_overrun_pct"]),
                "liquidity_index": terminal.get("liquidity_index"),
            },
        )
        # Persiste estado avaliado nos covenants
        cov_by_id = {str(c.id): c for c in covenants}
        for cr in cov_rows:
            orig = cov_by_id.get(cr["id"])
            if orig and (orig.status != cr["status"] or orig.last_evaluated_value != (Decimal(str(cr["evaluated_value"])) if cr["evaluated_value"] is not None else None)):
                try:
                    self._ic.update_covenant_status(
                        orig.id,
                        status=cr["status"],
                        last_evaluated_value=Decimal(str(cr["evaluated_value"])) if cr["evaluated_value"] is not None else None,
                    )
                except Exception:
                    pass

        financings = self._financing.find_by_project(project_id, active_only=True) if self._financing else []
        cc_code = ctx.project.country.value if hasattr(ctx.project.country, "value") else str(ctx.project.country)
        sec_code = ctx.project.sector.value if hasattr(ctx.project.sector, "value") else str(ctx.project.sector)
        vmico_alerts = None
        if self._connect_cost is not None:
            try:
                vmico_alerts = compute_vmico_investcontrol_risk_alerts(
                    sector=sec_code,
                    country_code=cc_code,
                    currency=cur,
                    baseline_capex_total=float(baseline.baseline_capex_total),
                    baseline_opex_annual=float(baseline.baseline_opex_annual),
                    current_evm=evm_data["evm"],
                    products=self._connect_cost.list_products(),
                    live_prices=self._connect_cost.list_prices(country_code=cc_code),
                )
            except Exception:
                vmico_alerts = None

        return {
            "activated": True,
            "can_edit": can_edit,
            "project_id": str(project_id),
            "project_name": ctx.project.name,
            "company_name": ctx.project.company_name,
            "country": cc_code,
            "sector": sec_code,
            "project_status": ctx.project.status.value,
            "vim_stage": getattr(ctx.project, "vim_stage", "implementar"),
            "currency": cur,
            "baseline": _serialize_baseline(baseline),
            "evm": evm_data["evm"],
            "s_curve": evm_data["s_curve"],
            "wbs_packages": evm_data["wbs_packages"],
            "variance_items": evm_data["variance_items"],
            "erp_actuals": evm_data["erp_actuals"],
            "live_impact": {**live_impact, "live_dscr": live_dscr},
            "covenants": cov_rows,
            "disbursement_blocked_by_covenants": blocking_breach,
            "change_requests": [_serialize_change(c) for c in changes],
            "progress_logs": [_serialize_log(lg) for lg in logs[:60]],
            "pip_schedule": pip_schedule,
            "terminal": terminal,
            "has_bank_financing": bool(financings),
            "vmico_market_alerts": vmico_alerts,
        }


class ListInvestControlPortfolioUseCase:
    """Portefólio consolidado de todos os projectos activos no Terminal ViabilizA+InvestControl 360."""

    def __init__(
        self,
        *,
        users: IUserRepository,
        projects: IProjectRepository,
        shares: IProjectShareRepository,
        access_policy: ProjectAccessPolicy,
        investcontrol: IInvestControlRepository,
        tasks: IKanbanTaskRepository,
        billing: IProjectBillingIntegrationRepository | None = None,
    ) -> None:
        self._users = users
        self._projects = projects
        self._shares = shares
        self._policy = access_policy
        self._ic = investcontrol
        self._tasks = tasks
        self._billing = billing

    def execute(self, *, actor_id: UUID) -> dict:
        actor = self._users.find_by_id(actor_id)
        if actor is None:
            raise EntityNotFoundError("Utilizador", str(actor_id))

        baselines = self._ic.list_projects_with_active_baseline()
        project_cache: dict[UUID, object | None] = {}
        is_admin = actor.role.value == "admin"
        items: list[dict] = []
        for b in baselines:
            if b.project_id in project_cache:
                proj = project_cache[b.project_id]
            else:
                proj = self._projects.find_by_id(b.project_id)
                project_cache[b.project_id] = proj
            if proj is None or proj.is_deleted:
                continue
            # V-PERF-02: evita consulta de partilha quando admin ou proprietário directo
            is_shared = (
                False
                if (is_admin or proj.owner_id == actor_id)
                else (self._shares.find_by_project_and_user(proj.id, actor_id) is not None)
            )
            if not self._policy.can_view(actor, proj, is_shared=is_shared) and not _has_active_financing_access(actor, proj.id):
                continue
            tasks = self._tasks.find_by_project(proj.id)
            logs = self._ic.list_progress_logs(proj.id, limit=100)
            changes = self._ic.list_change_requests(proj.id)
            covenants = self._ic.list_covenants(proj.id)
            integration = self._billing.find_by_project(proj.id) if self._billing else None
            evm_data = compute_evm_and_wbs_variance(
                baseline=b,
                progress_logs=logs,
                tasks=tasks,
                change_requests=changes,
                billing_integration=integration,
            )
            breaches = sum(1 for c in covenants if c.status == "breached")
            evm = evm_data["evm"]
            items.append(
                {
                    "project_id": str(proj.id),
                    "project_name": proj.name,
                    "company_name": proj.company_name,
                    "country": proj.country.value if hasattr(proj.country, "value") else str(proj.country),
                    "currency": b.currency,
                    "baseline_version": b.version,
                    "approved_at": b.approved_at.isoformat(),
                    "vim_stage": getattr(proj, "vim_stage", "implementar"),
                    "bac": evm["bac"],
                    "ac": evm["ac"],
                    "ev": evm["ev"],
                    "eac": evm["eac"],
                    "cpi": evm["cpi"],
                    "spi": evm["spi"],
                    "weighted_physical_pct": evm["weighted_physical_pct"],
                    "covenant_breaches": breaches,
                    "billing_connected": bool(integration and integration.connection_status == "active"),
                }
            )
        return {"items": items, "total": len(items)}


class LogExecutionMeasurementUseCase:
    """Regista auto de medição físico/custo/receita pós-aprovação."""

    def __init__(
        self,
        *,
        ctx_resolver: ProjectContextResolver,
        access_policy: ProjectAccessPolicy,
        investcontrol: IInvestControlRepository,
        tasks: IKanbanTaskRepository,
        projects: IProjectRepository,
        capability_policy: SharedProjectCapabilityPolicy | None = None,
    ) -> None:
        self._ctx = ctx_resolver
        self._policy = access_policy
        self._ic = investcontrol
        self._tasks = tasks
        self._projects = projects
        self._caps = capability_policy

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        wbs_code: str,
        cost_code: str | None,
        cost_group: str,
        period_label: str,
        physical_pct: Decimal,
        planned_value: Decimal,
        earned_value: Decimal,
        committed_amount: Decimal,
        actual_cost: Decimal,
        revenue_actual: Decimal,
        evidence_ref: str | None = None,
        notes: str | None = None,
        task_id: UUID | None = None,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not _can_write_investcontrol(
            ctx,
            self._caps,
            ProjectCapability.EDIT_PROJECT.value,
            ProjectCapability.MANAGE_COSTS.value,
        ):
            raise AuthorizationError("Sem permissão para registar medições neste projecto")
        baseline = self._ic.get_active_baseline(project_id)
        if baseline is None:
            raise ValidationError("Active o InvestControl 360 (congelamento de linha de base) antes de registar medições.")

        # Se earned_value não foi enviado mas há avanço físico e orçamento no pacote WBS, calcula-o
        eff_ev = earned_value
        if eff_ev <= 0 and physical_pct > 0:
            w_match = next(
                (w for w in baseline.wbs_tasks_json if str(w.get("wbs_code", "")).upper() == wbs_code.strip().upper()),
                None,
            )
            if w_match and float(w_match.get("budget_allocation") or 0) > 0:
                eff_ev = (Decimal(str(w_match["budget_allocation"])) * physical_pct / Decimal("100")).quantize(Decimal("0.01"))

        row = self._ic.create_progress_log(
            project_id=project_id,
            baseline_id=baseline.id,
            task_id=task_id,
            wbs_code=wbs_code.strip().upper(),
            cost_code=cost_code.strip().upper() if cost_code else None,
            cost_group=cost_group.strip().upper(),
            period_label=period_label.strip(),
            physical_pct=physical_pct,
            planned_value=planned_value,
            earned_value=eff_ev,
            committed_amount=committed_amount,
            actual_cost=actual_cost,
            revenue_actual=revenue_actual,
            evidence_ref=evidence_ref,
            notes=notes,
            logged_by=actor_id,
        )

        # Sincroniza avanço na tarefa Kanban WBS correspondente, se existir
        project_tasks = self._tasks.find_by_project(project_id)
        matched_task = next(
            (
                t
                for t in project_tasks
                if (task_id and t.id == task_id)
                or (getattr(t, "wbs_code", None) and str(getattr(t, "wbs_code")).upper() == row.wbs_code)
            ),
            None,
        )
        if matched_task is not None:
            target_status = (
                TaskStatus.DONE
                if physical_pct >= Decimal("100")
                else (TaskStatus.IN_PROGRESS if physical_pct > Decimal("0") else None)
            )
            if target_status and matched_task.status != target_status:
                try:
                    self._tasks.update(matched_task.id, status=target_status)
                except Exception:
                    pass

        if getattr(ctx.project, "vim_stage", "") == "implementar" and (revenue_actual > 0 or cost_group == "REVENUE"):
            try:
                self._projects.update(project_id, vim_stage="monitorizar")
            except Exception:
                pass

        return {"measurement": _serialize_log(row)}


class SimulateChangeRequestUseCase:
    def __init__(self, *, ctx_resolver: ProjectContextResolver, access_policy: ProjectAccessPolicy, investcontrol: IInvestControlRepository) -> None:
        self._ctx = ctx_resolver
        self._policy = access_policy
        self._ic = investcontrol

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        delta_capex: float,
        delta_opex_annual: float,
        delta_days: int,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not self._policy.can_view(ctx.actor, ctx.project, is_shared=ctx.is_shared):
            raise AuthorizationError("Sem acesso ao projecto")
        baseline = self._ic.get_active_baseline(project_id)
        if baseline is None:
            raise ValidationError("Linha de base não congelada para simulação.")
        return simulate_change_order_impact(
            baseline=baseline,
            delta_capex=delta_capex,
            delta_opex_annual=delta_opex_annual,
            delta_days=delta_days,
        )


class CreateChangeRequestUseCase:
    def __init__(
        self,
        *,
        ctx_resolver: ProjectContextResolver,
        investcontrol: IInvestControlRepository,
        capability_policy: SharedProjectCapabilityPolicy | None = None,
    ) -> None:
        self._ctx = ctx_resolver
        self._ic = investcontrol
        self._caps = capability_policy

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        request_type: str,
        title: str,
        justification: str | None,
        wbs_code: str | None,
        cost_code: str | None,
        delta_capex: Decimal,
        delta_opex_annual: Decimal,
        delta_days: int,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not _can_write_investcontrol(
            ctx,
            self._caps,
            ProjectCapability.EDIT_PROJECT.value,
            ProjectCapability.MANAGE_COSTS.value,
        ):
            raise AuthorizationError("Sem permissão para criar pedido de alteração")
        baseline = self._ic.get_active_baseline(project_id)
        if baseline is None:
            raise ValidationError("Active o InvestControl 360 antes de submeter pedidos de alteração.")

        sim = simulate_change_order_impact(
            baseline=baseline,
            delta_capex=float(delta_capex),
            delta_opex_annual=float(delta_opex_annual),
            delta_days=int(delta_days),
        )
        created = self._ic.create_change_request(
            project_id=project_id,
            baseline_id=baseline.id,
            request_type=request_type,
            title=title.strip(),
            justification=justification,
            wbs_code=wbs_code.strip().upper() if wbs_code else None,
            cost_code=cost_code.strip().upper() if cost_code else None,
            delta_capex=delta_capex,
            delta_opex_annual=delta_opex_annual,
            delta_days=delta_days,
            simulated_npv=Decimal(str(sim["simulated_npv"])),
            simulated_irr_pct=Decimal(str(sim["simulated_irr_pct"])),
            simulated_dscr=Decimal(str(sim["simulated_dscr"])),
            requested_by=actor_id,
        )
        return {"change_request": _serialize_change(created), "simulation": sim}


class DecideChangeRequestUseCase:
    def __init__(self, *, ctx_resolver: ProjectContextResolver, investcontrol: IInvestControlRepository) -> None:
        self._ctx = ctx_resolver
        self._ic = investcontrol

    def execute(
        self,
        *,
        actor_id: UUID,
        project_id: UUID,
        change_id: UUID,
        status: str,
        decision_notes: str | None = None,
    ) -> dict:
        ctx = self._ctx.resolve(actor_id, project_id)
        if not (
            ctx.actor.role in (UserRole.ADMIN, UserRole.BANK, UserRole.INVESTOR)
            or ctx.project.owner_id == ctx.actor.id
            or _has_active_financing_access(ctx.actor, project_id)
        ):
            raise AuthorizationError("Apenas o promotor responsável, banco, investidor ou administrador pode decidir Change Orders")
        cr = self._ic.get_change_request(change_id)
        if cr is None or cr.project_id != project_id:
            raise EntityNotFoundError("ChangeRequest", str(change_id))
        if cr.status != "pending":
            raise ValidationError("Este pedido de alteração já foi decidido.")
        decided = self._ic.decide_change_request(
            change_id,
            status=status,
            decided_by=actor_id,
            decision_notes=decision_notes,
        )
        return {"change_request": _serialize_change(decided)}


class ExportInvestControlPdfUseCase:
    def __init__(
        self,
        *,
        projects: IProjectRepository,
        dashboard_use_case: GetInvestControlDashboardUseCase,
    ) -> None:
        self._projects = projects
        self._dash = dashboard_use_case

    def execute(self, *, actor_id: UUID, project_id: UUID, language: str = "pt") -> tuple[bytes, str]:
        dash = self._dash.execute(actor_id=actor_id, project_id=project_id, language=language)
        if not dash.get("activated"):
            raise ValidationError("Active primeiro o InvestControl 360 antes de exportar o relatório executivo.")
        project = self._projects.find_by_id(project_id)
        if project is None:
            raise EntityNotFoundError("Projeto", str(project_id))
        pdf_bytes = build_investcontrol_executive_pdf(
            project=project,
            dashboard=dash,
            language=language,
        )
        slug = "".join(ch if ch.isalnum() else "_" for ch in project.name[:32]).strip("_") or "project"
        return pdf_bytes, f"InvestControl_360_{slug}.pdf"
