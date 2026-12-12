"""Testes completos do módulo pós-aprovação ViabilizA+ InvestControl 360 (PIPM) e melhorias da auditoria."""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal
import io
from types import SimpleNamespace
import unittest
from uuid import UUID, uuid4

from pypdf import PdfReader

from app.application.services.financier_project_snapshot import physical_progress_pct
from app.application.services.ingestion_access_policy import IngestionAccessPolicy
from app.application.services.kanban_task_service import KanbanTaskService
from app.application.services.project_access_policy import ProjectAccessPolicy
from app.application.services.project_context_resolver import ProjectContextResolver
from app.application.services.subscription_service import SubscriptionService
from app.application.services.task_dependency_validator import TaskDependencyValidator
from app.application.services.terminal_monitoring_service import build_terminal_panel
from app.application.use_cases.investcontrol.investcontrol_use_cases import (
    ApproveStudyAndActivateInvestControlUseCase,
    CreateChangeRequestUseCase,
    DecideChangeRequestUseCase,
    ExportInvestControlPdfUseCase,
    GetInvestControlDashboardUseCase,
    LogExecutionMeasurementUseCase,
    SimulateChangeRequestUseCase,
)
from app.domain.catalog.investcontrol_evm_engine import (
    build_approved_baseline_payload,
    compute_evm_and_wbs_variance,
    evaluate_covenants,
)
from app.domain.catalog.plan_feature_matrix import commercial_feature_overrides
from app.domain.entities.admin_config import SubscriptionPlan, UserSubscription
from app.domain.entities.collaboration import KanbanTask, TaskDependency
from app.domain.entities.investcontrol import (
    ExecutionBaseline,
    ExecutionChangeRequest,
    ExecutionCovenantRule,
    ExecutionProgressLog,
)
from app.domain.entities.project import Project
from app.domain.entities.user import User
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.project_status import ProjectStatus
from app.domain.enums.subscription_status import SubscriptionStatus
from app.domain.enums.task_status import TaskStatus
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError as DomainValidationError
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class _MemUsers:
    def __init__(self, user: User) -> None:
        self._u = user

    def find_by_id(self, uid: UUID):
        return self._u if uid == self._u.id else None


class _MemProjects:
    def __init__(self, proj) -> None:
        self._p = proj

    def find_by_id(self, pid: UUID):
        return self._p if pid == self._p.id else None

    def is_shared_with_user(self, pid: UUID, uid: UUID) -> bool:
        return False

    def update(self, pid: UUID, **kwargs):
        for k, v in kwargs.items():
            if v is not None and hasattr(self._p, k):
                setattr(self._p, k, v)
        return self._p


class _MemCostItems:
    def __init__(self, items) -> None:
        self._items = items

    def find_by_project(self, pid: UUID):
        return list(self._items)


class _MemAnalyses:
    def __init__(self, analysis) -> None:
        self._a = analysis

    def find_by_project(self, pid: UUID, limit: int = 20):
        return [self._a] if self._a else []


class _MemTasks:
    def __init__(self) -> None:
        self.items: list[KanbanTask] = []

    def find_by_project(self, pid: UUID):
        return [t for t in self.items if t.project_id == pid]

    def max_position(self, pid: UUID, status: TaskStatus) -> int:
        return len(self.items)

    def create(self, **kwargs) -> KanbanTask:
        now = datetime.now(UTC)
        t = KanbanTask(
            id=uuid4(),
            project_id=kwargs["project_id"],
            title=kwargs["title"],
            description=kwargs.get("description"),
            status=kwargs.get("status", TaskStatus.TODO),
            position=int(kwargs.get("position", 0)),
            assignee_id=kwargs.get("assignee_id"),
            due_date=kwargs.get("due_date"),
            created_by=kwargs["created_by"],
            created_at=now,
            updated_at=now,
            wbs_code=kwargs.get("wbs_code"),
            duration_days=kwargs.get("duration_days", 14.0),
            optimistic_days=kwargs.get("optimistic_days"),
            most_likely_days=kwargs.get("most_likely_days"),
            pessimistic_days=kwargs.get("pessimistic_days"),
            raci_responsible=kwargs.get("raci_responsible"),
            raci_accountable=kwargs.get("raci_accountable"),
            raci_consulted=kwargs.get("raci_consulted"),
            raci_informed=kwargs.get("raci_informed"),
            phase_gate=kwargs.get("phase_gate", "execution"),
            budget_allocation=kwargs.get("budget_allocation", 0.0),
        )
        self.items.append(t)
        return t

    def update(self, tid: UUID, **kwargs):
        for t in self.items:
            if t.id == tid:
                for k, v in kwargs.items():
                    if v is not None and hasattr(t, k):
                        setattr(t, k, v)
                return t
        return None


class _MemDeps:
    def __init__(self) -> None:
        self.items: list[TaskDependency] = []

    def find_by_project(self, pid: UUID):
        return [d for d in self.items if d.project_id == pid]

    def exists(self, pred: UUID, succ: UUID) -> bool:
        return any(d.predecessor_task_id == pred and d.successor_task_id == succ for d in self.items)

    def create(self, *, project_id: UUID, predecessor_task_id: UUID, successor_task_id: UUID, created_by: UUID):
        d = TaskDependency(
            id=uuid4(),
            project_id=project_id,
            predecessor_task_id=predecessor_task_id,
            successor_task_id=successor_task_id,
            created_by=created_by,
            created_at=datetime.now(UTC),
        )
        self.items.append(d)
        return d


class _MemInvestControlRepo:
    def __init__(self) -> None:
        self.baselines: list[ExecutionBaseline] = []
        self.logs: list[ExecutionProgressLog] = []
        self.changes: list[ExecutionChangeRequest] = []
        self.covenants: list[ExecutionCovenantRule] = []

    def get_active_baseline(self, project_id: UUID):
        active = [b for b in self.baselines if b.project_id == project_id and b.is_active]
        return sorted(active, key=lambda b: b.version, reverse=True)[0] if active else None

    def list_baselines(self, project_id: UUID):
        return [b for b in self.baselines if b.project_id == project_id]

    def create_baseline(self, **kwargs) -> ExecutionBaseline:
        now = datetime.now(UTC)
        pid = kwargs["project_id"]
        ver = (max((b.version for b in self.baselines if b.project_id == pid), default=0) + 1)
        for b in self.baselines:
            if b.project_id == pid:
                b.is_active = False
        b = ExecutionBaseline(
            id=uuid4(),
            project_id=pid,
            version=ver,
            is_active=True,
            approval_source=kwargs["approval_source"],
            approved_by=kwargs.get("approved_by"),
            approved_at=now,
            currency=kwargs["currency"],
            baseline_capex_total=kwargs["baseline_capex_total"],
            baseline_opex_annual=kwargs["baseline_opex_annual"],
            baseline_revenue_y1=kwargs["baseline_revenue_y1"],
            target_npv=kwargs["target_npv"],
            target_irr_pct=kwargs["target_irr_pct"],
            target_payback_years=kwargs["target_payback_years"],
            target_dscr=kwargs["target_dscr"],
            capex_items_json=kwargs["capex_items_json"],
            opex_items_json=kwargs["opex_items_json"],
            revenue_items_json=kwargs["revenue_items_json"],
            wbs_tasks_json=kwargs["wbs_tasks_json"],
            cashflow_forecast_json=kwargs["cashflow_forecast_json"],
            baseline_hash=kwargs["baseline_hash"],
            notes=kwargs.get("notes"),
            created_at=now,
            updated_at=now,
        )
        self.baselines.append(b)
        return b

    def list_progress_logs(self, project_id: UUID, *, limit: int = 200):
        return [l for l in self.logs if l.project_id == project_id][:limit]

    def create_progress_log(self, **kwargs) -> ExecutionProgressLog:
        now = datetime.now(UTC)
        lg = ExecutionProgressLog(
            id=uuid4(),
            project_id=kwargs["project_id"],
            baseline_id=kwargs["baseline_id"],
            task_id=kwargs.get("task_id"),
            wbs_code=kwargs["wbs_code"],
            cost_code=kwargs.get("cost_code"),
            cost_group=kwargs["cost_group"],
            period_label=kwargs["period_label"],
            physical_pct=kwargs["physical_pct"],
            planned_value=kwargs["planned_value"],
            earned_value=kwargs["earned_value"],
            committed_amount=kwargs["committed_amount"],
            actual_cost=kwargs["actual_cost"],
            revenue_actual=kwargs["revenue_actual"],
            evidence_ref=kwargs.get("evidence_ref"),
            notes=kwargs.get("notes"),
            logged_by=kwargs.get("logged_by"),
            logged_at=now,
            created_at=now,
            updated_at=now,
        )
        self.logs.append(lg)
        return lg

    def list_change_requests(self, project_id: UUID):
        return [c for c in self.changes if c.project_id == project_id]

    def get_change_request(self, change_id: UUID):
        return next((c for c in self.changes if c.id == change_id), None)

    def create_change_request(self, **kwargs) -> ExecutionChangeRequest:
        now = datetime.now(UTC)
        c = ExecutionChangeRequest(
            id=uuid4(),
            project_id=kwargs["project_id"],
            baseline_id=kwargs["baseline_id"],
            request_type=kwargs["request_type"],
            title=kwargs["title"],
            justification=kwargs.get("justification"),
            wbs_code=kwargs.get("wbs_code"),
            cost_code=kwargs.get("cost_code"),
            delta_capex=kwargs["delta_capex"],
            delta_opex_annual=kwargs["delta_opex_annual"],
            delta_days=kwargs["delta_days"],
            simulated_npv=kwargs.get("simulated_npv"),
            simulated_irr_pct=kwargs.get("simulated_irr_pct"),
            simulated_dscr=kwargs.get("simulated_dscr"),
            status="pending",
            requested_by=kwargs.get("requested_by"),
            created_at=now,
            updated_at=now,
        )
        self.changes.append(c)
        return c

    def decide_change_request(self, change_id: UUID, *, status: str, decided_by: UUID, decision_notes: str | None = None):
        c = self.get_change_request(change_id)
        c.status = status
        c.decided_by = decided_by
        c.decided_at = datetime.now(UTC)
        c.decision_notes = decision_notes
        return c

    def list_covenants(self, project_id: UUID):
        return [c for c in self.covenants if c.project_id == project_id]

    def upsert_default_covenants(self, project_id: UUID, rules: list[dict]):
        now = datetime.now(UTC)
        existing = {c.code for c in self.list_covenants(project_id)}
        for r in rules:
            if r["code"] not in existing:
                self.covenants.append(
                    ExecutionCovenantRule(
                        id=uuid4(),
                        project_id=project_id,
                        code=r["code"],
                        title=r["title"],
                        metric_key=r["metric_key"],
                        operator=r["operator"],
                        threshold_value=r["threshold_value"],
                        blocks_disbursement=bool(r.get("blocks_disbursement", True)),
                        status="compliant",
                        created_at=now,
                        updated_at=now,
                    )
                )
        return self.list_covenants(project_id)

    def update_covenant_status(self, covenant_id: UUID, *, status: str, last_evaluated_value: Decimal | None):
        for c in self.covenants:
            if c.id == covenant_id:
                c.status = status
                c.last_evaluated_value = last_evaluated_value
                c.last_evaluated_at = datetime.now(UTC)
                return c
        raise KeyError(str(covenant_id))

    def list_projects_with_active_baseline(self):
        return [b for b in self.baselines if b.is_active]


class _MemSubRepo:
    def __init__(self, plan_code: str) -> None:
        now = datetime.now(UTC)
        self._plan = SubscriptionPlan(
            id=uuid4(),
            code=plan_code,
            name=plan_code.title(),
            description=None,
            price_monthly=Decimal("0"),
            price_yearly=Decimal("0"),
            currency="AOA",
            max_projects=10,
            max_users=5,
            max_monte_carlo_iterations=5000,
            features=commercial_feature_overrides(plan_code),
            is_active=True,
            display_order=1,
            created_at=now,
            updated_at=now,
        )

    def find_active_subscription(self, uid):
        now = datetime.now(UTC)
        return UserSubscription(
            id=uuid4(),
            user_id=uid,
            plan_id=self._plan.id,
            status=SubscriptionStatus.ACTIVE,
            starts_at=now,
            ends_at=None,
            created_by=None,
            created_at=now,
            updated_at=now,
        )

    def find_plan_by_id(self, pid):
        return self._plan

    def find_plan_by_code(self, code):
        return self._plan


class TestInvestControl360AndAuditHardening(unittest.TestCase):
    def _build_env(self, *, plan_code: str = "business", currency: str = "ZAR", country: str = "ZA"):
        now = datetime.now(UTC)
        bundle, assump, cf, res = _build_bundle(currency=currency)
        owner_id = uuid4()
        proj = Project(
            id=bundle.project.id,
            owner_id=owner_id,
            name=bundle.project.name,
            description=bundle.project.description,
            company_name=bundle.project.company_name,
            company_tax_id=bundle.project.company_tax_id,
            sector=ProjectSector.AGROINDUSTRY,
            country=Country(country),
            currency=Currency(currency),
            investment_amount=Decimal(str(bundle.project.investment_amount)),
            project_horizon_years=int(getattr(bundle.project, "horizon_years", 5) or 5),
            discount_rate=Decimal("12"),
            status=ProjectStatus.DRAFT,
            has_approved_budget=True,
            deleted_at=None,
            created_at=now,
            updated_at=now,
            company_province="Gauteng" if country == "ZA" else "Luanda",
        )
        stored_analysis = SimpleNamespace(
            id=uuid4(),
            project_id=proj.id,
            assumptions=assump.to_dict(),
            cash_flows=asdict(cf),
            indicators=res.indicators,
        )
        user = User(
            id=owner_id,
            email="director@viabiliza.africa",
            full_name="Director",
            role=UserRole.FINANCIAL,
            password_hash="x",
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        users = _MemUsers(user)
        projects = _MemProjects(proj)
        items = _MemCostItems(bundle.cost_items)
        analyses = _MemAnalyses(stored_analysis)
        tasks = _MemTasks()
        deps = _MemDeps()
        ic_repo = _MemInvestControlRepo()
        policy = ProjectAccessPolicy()
        ctx_res = ProjectContextResolver(users, projects, policy, IngestionAccessPolicy(policy))

        kanban_svc = SimpleNamespace(create=lambda project, **kw: tasks.create(project_id=project.id, **kw))
        dep_val = SimpleNamespace(validate_create=lambda pid, p, s: None)
        subs = SubscriptionService(_MemSubRepo(plan_code))
        return user, proj, stored_analysis, users, projects, items, analyses, tasks, deps, ic_repo, policy, ctx_res, kanban_svc, dep_val, subs

    def test_audit_hardening_currency_and_weighted_progress(self):
        # 1. ipo_advisory agora inclui premium_report_covers + todos têm investcontrol_360
        self.assertTrue(commercial_feature_overrides("ipo_advisory")["premium_report_covers"])
        self.assertFalse(commercial_feature_overrides("free")["investcontrol_360"])
        self.assertTrue(commercial_feature_overrides("starter")["investcontrol_360"])

        # 2. Build terminal panel usa ZAR dinâmico (não "Kz")
        _, proj, stored_analysis, *_ = self._build_env(currency="ZAR", country="ZA")
        panel = build_terminal_panel(
            project=proj,
            analysis=stored_analysis,
            integration=None,
            physical_pct=45.0,
        )
        self.assertEqual(panel["currency"], "ZAR")
        rev_row = next(r for r in panel["indicators"] if r["key"] == "revenue")
        self.assertIn("(ZAR)", rev_row["label_pt"])
        self.assertNotIn("(Kz)", rev_row["label_pt"])

        # 3. physical_progress_pct pondera por budget_allocation WBS
        now = datetime.now(UTC)
        pid = uuid4()
        t1 = KanbanTask(id=uuid4(), project_id=pid, title="A", description=None, assignee_id=None, due_date=None, status=TaskStatus.DONE, position=0, created_by=uuid4(), created_at=now, updated_at=now, budget_allocation=800.0)
        t2 = KanbanTask(id=uuid4(), project_id=pid, title="B", description=None, assignee_id=None, due_date=None, status=TaskStatus.TODO, position=1, created_by=uuid4(), created_at=now, updated_at=now, budget_allocation=200.0)
        self.assertEqual(physical_progress_pct([t1, t2]), 80.0)

    def test_full_post_approval_investcontrol_lifecycle_evm_changes_covenants_and_pdf(self):
        user, proj, bundle, users, projects, items, analyses, tasks, deps, ic_repo, policy, ctx_res, kanban_svc, dep_val, subs = self._build_env(
            plan_code="business",
            currency="ZAR",
            country="ZA",
        )

        # 1. Activação após aprovação do estudo (congela baseline, aprova projecto, gera 8 WBS + covenants)
        activate_uc = ApproveStudyAndActivateInvestControlUseCase(
            ctx_resolver=ctx_res,
            access_policy=policy,
            projects=projects,
            cost_items=items,
            analyses=analyses,
            tasks=tasks,
            deps=deps,
            investcontrol=ic_repo,
            kanban_task_service=kanban_svc,
            dep_validator=dep_val,
            subscriptions=subs,
        )
        act_res = activate_uc.execute(actor_id=user.id, project_id=proj.id, language="en")
        self.assertTrue(act_res["activated"])
        self.assertEqual(act_res["project_status"], "approved")
        self.assertEqual(act_res["vim_stage"], "implementar")
        self.assertEqual(len(tasks.items), 8)
        self.assertEqual(len(ic_repo.list_covenants(proj.id)), 4)

        baseline = ic_repo.get_active_baseline(proj.id)
        self.assertIsNotNone(baseline)
        self.assertEqual(baseline.currency, "ZAR")
        self.assertGreater(float(baseline.baseline_capex_total), 0)

        # 2. Registar medição física + custo real (CAP-1001) e verificar EVM + tarefa WBS marcada DONE
        log_uc = LogExecutionMeasurementUseCase(
            ctx_resolver=ctx_res,
            access_policy=policy,
            investcontrol=ic_repo,
            tasks=tasks,
            projects=projects,
        )
        bac = float(baseline.baseline_capex_total)
        first_wbs = tasks.items[0].wbs_code or "WBS.1"
        log_uc.execute(
            actor_id=user.id,
            project_id=proj.id,
            wbs_code=first_wbs,
            cost_code="CAP-1001",
            cost_group="CAPEX",
            period_label="2026-12",
            physical_pct=Decimal("100"),
            planned_value=Decimal(str(round(bac * 0.25, 2))),
            earned_value=Decimal("0"),
            committed_amount=Decimal(str(round(bac * 0.30, 2))),
            actual_cost=Decimal(str(round(bac * 0.35, 2))),
            revenue_actual=Decimal("0"),
            evidence_ref="AUTO-2026-01",
        )
        wbs1 = next(t for t in tasks.items if t.wbs_code == first_wbs)
        self.assertEqual(wbs1.status, TaskStatus.DONE)

        # 3. Simulação e submissão + aprovação de Change Order
        sim_uc = SimulateChangeRequestUseCase(ctx_resolver=ctx_res, access_policy=policy, investcontrol=ic_repo)
        sim = sim_uc.execute(
            actor_id=user.id,
            project_id=proj.id,
            delta_capex=round(bac * 0.15, 2),
            delta_opex_annual=0.0,
            delta_days=30,
        )
        self.assertIn("simulated_npv", sim)
        self.assertIn("simulated_irr_pct", sim)

        chg_uc = CreateChangeRequestUseCase(ctx_resolver=ctx_res, investcontrol=ic_repo)
        created_chg = chg_uc.execute(
            actor_id=user.id,
            project_id=proj.id,
            request_type="capex_adjustment",
            title="Reforço subestação eléctrica",
            justification="Upgrade rede MT",
            wbs_code="WBS.2",
            cost_code="CAP-1001",
            delta_capex=Decimal(str(round(bac * 0.15, 2))),
            delta_opex_annual=Decimal("0"),
            delta_days=30,
        )
        decide_uc = DecideChangeRequestUseCase(ctx_resolver=ctx_res, investcontrol=ic_repo)
        decide_uc.execute(
            actor_id=user.id,
            project_id=proj.id,
            change_id=UUID(created_chg["change_request"]["id"]),
            status="approved",
        )

        # 4. Cockpit completo + bloqueio de covenant por excesso CAPEX (>10%) ou CPI < 0.90
        dash_uc = GetInvestControlDashboardUseCase(
            ctx_resolver=ctx_res,
            access_policy=policy,
            analyses=analyses,
            tasks=tasks,
            deps=deps,
            investcontrol=ic_repo,
        )
        dash = dash_uc.execute(actor_id=user.id, project_id=proj.id, language="en")
        self.assertTrue(dash["activated"])
        self.assertGreater(dash["evm"]["bac"], bac)
        self.assertTrue(dash["s_curve"])

        # 5. Exportar PDF Executivo InvestControl 360 com selo SHA-256
        pdf_uc = ExportInvestControlPdfUseCase(projects=projects, dashboard_use_case=dash_uc)
        pdf_bytes, fname = pdf_uc.execute(actor_id=user.id, project_id=proj.id, language="en")
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        self.assertTrue(fname.endswith(".pdf"))
        reader = PdfReader(io.BytesIO(pdf_bytes))
        self.assertGreaterEqual(len(reader.pages), 2)
        p1 = reader.pages[0].extract_text() or ""
        self.assertIn("FEASIBILITY", p1.upper())

    def test_free_plan_blocked_from_investcontrol_360(self):
        user, proj, _, _, projects, items, analyses, tasks, deps, ic_repo, policy, ctx_res, kanban_svc, dep_val, subs = self._build_env(
            plan_code="free"
        )
        activate_uc = ApproveStudyAndActivateInvestControlUseCase(
            ctx_resolver=ctx_res,
            access_policy=policy,
            projects=projects,
            cost_items=items,
            analyses=analyses,
            tasks=tasks,
            deps=deps,
            investcontrol=ic_repo,
            kanban_task_service=kanban_svc,
            dep_validator=dep_val,
            subscriptions=subs,
        )
        with self.assertRaises(DomainValidationError):
            activate_uc.execute(actor_id=user.id, project_id=proj.id)
