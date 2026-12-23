"""Testes de regressão do Sprint E7 (Cron Modular por Job, Batch N+1 Office & Zero Write-on-GET)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import os
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from flask import Flask

from app.application.services.financier_portfolio_loader import FinancierPortfolioLoader
from app.application.use_cases.office.office_use_cases import AdminListOfficesUseCase
from app.domain.entities.project_financing import ProjectFinancing
from app.domain.enums.user_role import UserRole
from app.presentation.api.v1.cron_routes import cron_bp


class TestSprintE7PerfCronAndModularity(unittest.TestCase):
    def test_cron_modular_endpoints_fail_closed_and_dispatch_subsets(self) -> None:
        app = Flask(__name__)
        fake_container = MagicMock()
        fake_container.reconcile_pending_appypay_payments_use_case.execute.return_value = {"checked": 0}
        cron_bp.container = fake_container  # type: ignore[attr-defined]
        app.register_blueprint(cron_bp)
        client = app.test_client()

        with patch.dict(os.environ, {"CRON_SECRET": "test-cron-secret-value"}, clear=False):
            for path in (
                "/api/v1/cron/sync-fx",
                "/api/v1/cron/sync-markets",
                "/api/v1/cron/sync-macro",
                "/api/v1/cron/reconcile-payments",
                "/api/v1/cron/agenda-alerts",
            ):
                self.assertEqual(client.post(path).status_code, 401, path)

            r_pay = client.post(
                "/api/v1/cron/reconcile-payments",
                headers={"Authorization": "Bearer test-cron-secret-value"},
            )
            self.assertEqual(r_pay.status_code, 200)
            body = r_pay.get_json()
            self.assertEqual(body["jobs"], ["payments"])
            self.assertIn("payments_reconcile", body)

            r_bad = client.post(
                "/api/v1/cron/sync-all?jobs=unknown",
                headers={"Authorization": "Bearer test-cron-secret-value"},
            )
            self.assertEqual(r_bad.status_code, 400)

    def test_admin_list_offices_batches_without_n_plus_one(self) -> None:
        admin_id = uuid4()
        fin1_id = uuid4()
        fin2_id = uuid4()
        admin = SimpleNamespace(id=admin_id, role=UserRole.ADMIN, full_name="Admin", email="a@test.ao")
        fin1 = SimpleNamespace(id=fin1_id, role=UserRole.FINANCIAL, full_name="Ana", email="ana@test.ao")
        fin2 = SimpleNamespace(id=fin2_id, role=UserRole.FINANCIAL, full_name="Beto", email="beto@test.ao")

        proj_calls = 0

        class _FakeUsers:
            def find_by_id(self, uid):
                return {admin_id: admin, fin1_id: fin1, fin2_id: fin2}.get(uid)

            def find_all(self, *, role=None, limit=100, offset=0):
                if role == UserRole.FINANCIAL:
                    return [fin1, fin2]
                if role == UserRole.ADMIN:
                    return [admin]
                return []

        class _FakeOffice:
            def list_all_summaries(self, limit=500):
                return [{"owner_id": str(fin1_id), "active_members": 3}]

            def count_by_owner(self, _oid):
                raise AssertionError("Should not trigger N+1 count_by_owner")

        class _FakeProjects:
            def find_all(self, filters, limit=500, offset=0):
                nonlocal proj_calls
                proj_calls += 1
                self.assert_unfiltered = filters.owner_id is None
                if offset > 0:
                    return []
                return [
                    SimpleNamespace(owner_id=fin1_id),
                    SimpleNamespace(owner_id=fin1_id),
                    SimpleNamespace(owner_id=fin2_id),
                ]

        uc = AdminListOfficesUseCase(_FakeUsers(), _FakeOffice(), _FakeProjects())
        res = uc.execute(actor_id=admin_id)
        self.assertEqual(proj_calls, 1)  # Single bulk fetch!
        by_name = {i["owner_name"]: i for i in res["items"]}
        self.assertEqual(by_name["Ana"]["active_members"], 3)
        self.assertEqual(by_name["Ana"]["projects_count"], 2)
        self.assertEqual(by_name["Beto"]["active_members"], 0)
        self.assertEqual(by_name["Beto"]["projects_count"], 1)

    def test_financier_loader_enrich_item_no_write_on_get(self) -> None:
        fin_repo = MagicMock()
        fin_repo.update_monitoring_status.side_effect = AssertionError("Write-on-GET forbidden by default!")

        now = datetime.now(timezone.utc)
        f = ProjectFinancing(
            id=uuid4(),
            project_id=uuid4(),
            bank_code="bai",
            submission_id=None,
            decision="approved",
            workflow_status="active",
            approved_amount=Decimal("1000"),
            currency="AOA",
            interest_rate_pct=Decimal("15"),
            term_months=36,
            disbursed_amount=Decimal("500"),
            monitoring_status="green",
            notes=None,
            submitted_by=None,
            decided_by=uuid4(),
            decision_at=now,
            bank_decided_by=None,
            bank_decided_at=None,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        project = SimpleNamespace(
            id=f.project_id,
            name="Proj",
            company_name="Co",
            sector=SimpleNamespace(value="services"),
            status=SimpleNamespace(value="approved"),
            investment_amount=Decimal("1000"),
            updated_at=datetime.now(timezone.utc),
        )
        loader = FinancierPortfolioLoader(
            users=MagicMock(),
            projects=MagicMock(),
            financing_repo=fin_repo,
            cost_items=SimpleNamespace(find_by_project=lambda _pid: []),
            tasks=SimpleNamespace(find_by_project=lambda _pid: []),
            disbursements=SimpleNamespace(count_pending_by_financing=lambda _fid: 0),
            documents=SimpleNamespace(list_by_financing=lambda _fid: []),
            policy=MagicMock(),
        )
        # Should succeed with zero calls to update_monitoring_status
        out = loader.enrich_item(f, project)
        self.assertIsInstance(out, dict)
        fin_repo.update_monitoring_status.assert_not_called()


if __name__ == "__main__":
    unittest.main()
