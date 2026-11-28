from decimal import Decimal
from types import SimpleNamespace
import unittest
from uuid import uuid4

from app.application.services.analysis_context_builder import AnalysisContextBuilder
from app.application.services.project_access_policy import ProjectAccessPolicy
from app.application.use_cases.financier.billing_integration_use_cases import (
    GetProjectBillingIntegrationUseCase,
)
from app.application.use_cases.projects.update_project import (
    UpdateProjectInput,
    UpdateProjectUseCase,
)
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.project_status import ProjectStatus
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError


class _StubRepo:
    def __init__(self, items=None):
        self._items = items or {}

    def find_by_id(self, key):
        return self._items.get(key)


class _StubShareRepo:
    def __init__(self, shared=True):
        self._shared = shared

    def find_by_project_and_user(self, project_id, user_id):
        return SimpleNamespace(project_id=project_id, user_id=user_id) if self._shared else None


class _StubBillingRepo:
    def find_by_project(self, project_id):
        return None


class TestPhase2StepA(unittest.TestCase):
    def test_live_cost_items_override_stale_saved_capex_and_opex(self):
        """Reproduz o caso GM INOVATION: cost_items (33.201.088) prevalece sobre saved obsoleto (3.261.088)."""
        builder = AnalysisContextBuilder()
        project = SimpleNamespace(
            sector="agriculture",
            investment_amount=Decimal("50000000"),
            discount_rate=Decimal("7.0"),
        )
        cost_items = [
            SimpleNamespace(item_type=CostItemType.CAPEX, total_amount=Decimal("30000000")),
            SimpleNamespace(item_type=CostItemType.CAPEX, total_amount=Decimal("3201088")),
            SimpleNamespace(item_type=CostItemType.OPEX, total_amount=Decimal("5913264")),
        ]
        stale_saved = {
            "capex_total": "3261088.0",
            "opex_annual": "6135264.0",
            "annual_revenue_year1": "4891632.00",
            "discount_rate": "7.0",
        }
        assumptions = builder.build_assumptions(project, cost_items, saved=stale_saved)
        self.assertEqual(assumptions.capex_total, Decimal("33201088"))
        self.assertEqual(assumptions.opex_annual, Decimal("5913264"))
        # Explicit override still wins
        overridden = builder.build_assumptions(
            project,
            cost_items,
            overrides={"capex_total": "40000000"},
            saved=stale_saved,
        )
        self.assertEqual(overridden.capex_total, Decimal("40000000"))

    def test_update_project_non_draft_raises_validation_error_not_typeerror(self):
        uid = uuid4()
        pid = uuid4()
        actor = SimpleNamespace(id=uid, is_active=True, role=UserRole.FINANCIAL)
        project = SimpleNamespace(
            id=pid,
            owner_id=uid,
            is_deleted=False,
            is_editable=False,
            status=ProjectStatus.APPROVED,
        )
        uc = UpdateProjectUseCase(
            user_repository=_StubRepo({uid: actor}),
            project_repository=_StubRepo({pid: project}),
            access_log_repository=SimpleNamespace(),
            access_policy=ProjectAccessPolicy(),
            cost_item_repository=SimpleNamespace(),
        )
        with self.assertRaises(ValidationError):
            uc.execute(UpdateProjectInput(actor_id=uid, project_id=pid, name="Teste"))

    def test_get_billing_integration_passes_is_shared_flag(self):
        owner_id = uuid4()
        viewer_id = uuid4()
        pid = uuid4()
        viewer = SimpleNamespace(id=viewer_id, is_active=True, role=UserRole.USER)
        project = SimpleNamespace(id=pid, owner_id=owner_id, is_deleted=False)
        uc = GetProjectBillingIntegrationUseCase(
            users=_StubRepo({viewer_id: viewer}),
            projects=_StubRepo({pid: project}),
            billing=_StubBillingRepo(),
            project_access=ProjectAccessPolicy(),
            project_shares=_StubShareRepo(shared=True),
        )
        res = uc.execute(actor_id=viewer_id, project_id=pid)
        self.assertIsNone(res["integration"])
        self.assertEqual(res["sync_header"], "X-Terminal-Api-Key")


if __name__ == "__main__":
    unittest.main()
