"""Testes de regressão da Onda 1 (P0 Críticos: Segurança, Crashes, Financiador, Verify & Escopo País)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import os
from types import SimpleNamespace
import unittest
from uuid import uuid4

from flask import Flask, g

os.environ.setdefault("ALLOW_DEV_MOCKS", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars")

from app.application.services.admin_scope_service import AdminScopeService  # noqa: E402
from app.application.services.financier_access_policy import FinancierAccessPolicy  # noqa: E402
from app.application.use_cases.financier.financier_portal_use_cases import (  # noqa: E402
    UpdateFinancingDisbursementUseCase,
    _ensure_disbursement_ceiling_and_covenants,
)
from app.application.use_cases.reports.verify_report import VerifyReportUseCase  # noqa: E402
from app.domain.entities.project_financing import ProjectFinancing  # noqa: E402
from app.domain.enums.report_type import ReportType  # noqa: E402
from app.domain.enums.user_role import UserRole  # noqa: E402
from app.domain.exceptions.domain_exceptions import AuthorizationError, ValidationError  # noqa: E402
from app.domain.services.connect_data_standardizer import _parse_saft_ao_xml  # noqa: E402
from app.infrastructure.supabase.ecosystem_repository import SupabaseEcosystemRepository  # noqa: E402
from app.infrastructure.supabase.summit_repository import SupabaseSummitRepository  # noqa: E402
from app.presentation.api.error_handlers import register_error_handlers  # noqa: E402
from app.presentation.api.v1.command_center_routes import command_center_bp  # noqa: E402
from app.presentation.api.v1.connect_routes import connect_bp  # noqa: E402
from app.presentation.api.v1.ingestion_routes import ingestion_bp  # noqa: E402
from app.presentation.schemas.ingestion_schemas import WbsConverseSchema  # noqa: E402


class _FakeTableQuery:
    def __init__(self, rows: list[dict] | None = None) -> None:
        self._rows = rows or []
        self._inserted: dict | None = None

    def select(self, *_args, **_kwargs):
        return self

    def eq(self, *_args, **_kwargs):
        return self

    def limit(self, *_args, **_kwargs):
        return self

    def insert(self, row: dict):
        self._inserted = dict(row)
        self._inserted.setdefault("id", str(uuid4()))
        return self

    def execute(self):
        if self._inserted is not None:
            return SimpleNamespace(data=[self._inserted])
        return SimpleNamespace(data=self._rows)


class _FakeClient:
    def __init__(self, tables: dict[str, list[dict]] | None = None) -> None:
        self._tables = tables or {}

    def table(self, name: str):
        return _FakeTableQuery(self._tables.get(name, []))


class Wave1P0SecurityAndRuntimeTests(unittest.TestCase):
    def test_summit_public_mass_assignment_blocked(self) -> None:
        repo = SupabaseSummitRepository(_FakeClient())
        reg = repo.create_registration(
            {
                "full_name": "Atacante Teste",
                "email": "attacker@example.com",
                "pass_type": "delegate_paid",
                "fee_waived": True,
                "fee_usd": 0,
                "payment_status": "paid",
                "registration_status": "approved",
            }
        )
        self.assertFalse(reg["fee_waived"])
        self.assertEqual(reg["fee_usd"], 150.0)
        self.assertEqual(reg["payment_status"], "pending")
        self.assertEqual(reg["registration_status"], "pending")

        proj = repo.create_project_submission(
            {
                "project_title": "Projecto Falso Cat A",
                "promoter_name": "Atacante",
                "promoter_email": "attacker@example.com",
                "pipeline_phase": "6_investor_pitch",
                "fee_waived": True,
                "score_financial_25": 25.0,
                "weighted_score": 100.0,
                "maturity_category": "A",
            }
        )
        self.assertEqual(proj["pipeline_phase"], "1_identification")
        self.assertFalse(proj["fee_waived"])
        self.assertLess(proj["score_financial_25"], 25.0)

        sp = repo.create_sponsor(
            {
                "organization_name": "Fake Sponsor Corp",
                "contact_email": "sp@example.com",
                "tier": "platinum",
                "pledged_usd": 1,
                "paid_usd": 25000,
                "status": "paid",
                "stand_code": "A01",
            }
        )
        self.assertEqual(sp["status"], "prospect")
        self.assertEqual(sp["paid_usd"], 0.0)
        self.assertEqual(sp["pledged_usd"], 25000.0)
        self.assertIsNone(sp["stand_code"])

    def test_saft_xml_blocks_doctype_and_connect_enforces_api_key_scopes(self) -> None:
        xxe_payload = b'<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><AuditFile/>'
        with self.assertRaises(ValueError):
            _parse_saft_ao_xml(xxe_payload, default_company="Teste", default_period="2025", default_ccy="AOA")

        app = Flask(__name__)
        owner_id = uuid4()
        app.config["SECRET_KEY"] = "test-secret"
        register_error_handlers(app)
        connect_bp.container = SimpleNamespace(  # type: ignore[attr-defined]
            manage_connect_api_keys_use_case=SimpleNamespace(
                authenticate_key=lambda _k: {
                    "owner_id": str(owner_id),
                    "scopes": ["prices:read"],
                }
            ),
            list_vmico_budget_templates_use_case=SimpleNamespace(execute=lambda: {"items": []}),
            import_erp_invoices_use_case=SimpleNamespace(execute=lambda **_kw: {"ok": True}),
        )
        app.register_blueprint(connect_bp)
        client = app.test_client()

        r_ok = client.get("/api/v1/budget/templates", headers={"X-Viabiliza-Api-Key": "vbz_readonly"})
        self.assertEqual(r_ok.status_code, 200)

        r_denied = client.post(
            "/api/v1/erp/import",
            json={"items": []},
            headers={"X-Viabiliza-Api-Key": "vbz_readonly"},
        )
        self.assertEqual(r_denied.status_code, 403)

    def test_wbs_fr_schema_and_export_xlsx_with_project_detail_output(self) -> None:
        loaded = WbsConverseSchema().load({"message": "Dessalinizadora", "language": "fr"})
        self.assertEqual(loaded["language"], "fr")

        app = Flask(__name__)
        uid = uuid4()
        pid = uuid4()
        register_error_handlers(app)
        detail = SimpleNamespace(
            project=SimpleNamespace(id=pid, name="Fábrica Namibe", currency=SimpleNamespace(value="AOA")),
            shares=[],
        )
        ingestion_bp.container = SimpleNamespace(  # type: ignore[attr-defined]
            get_project_use_case=SimpleNamespace(execute=lambda **_kw: detail)
        )
        app.register_blueprint(ingestion_bp)

        @app.before_request
        def _inject():
            g.current_user = SimpleNamespace(id=uid, role=UserRole.FINANCIAL, email="a@viabiliza.ao")

        res = app.test_client().post(
            f"/api/v1/projects/{pid}/ingestion/wbs-chat/export.xlsx",
            json={"items": [{"code": "CAP-1001", "item_kind": "capex", "section_code": "1000", "description": "Terreno", "unit": "m2", "quantity": 100}]},
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"PK", res.data[:4])

    def test_financier_requested_counts_toward_ceiling_and_blocks_double_paid(self) -> None:
        fin = ProjectFinancing(
            id=uuid4(),
            project_id=uuid4(),
            bank_code="bfa",
            submission_id=None,
            decision="approved",
            workflow_status="active",
            approved_amount=Decimal("1000"),
            currency="AOA",
            interest_rate_pct=Decimal("14"),
            term_months=36,
            disbursed_amount=Decimal("0"),
            monitoring_status="green",
            notes=None,
            submitted_by=uuid4(),
            decided_by=uuid4(),
            decision_at=datetime.now(timezone.utc),
            bank_decided_by=uuid4(),
            bank_decided_at=datetime.now(timezone.utc),
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        existing = [
            SimpleNamespace(
                id=uuid4(),
                status="requested",
                requested_amount=Decimal("800"),
                approved_amount=None,
                paid_amount=Decimal("0"),
            )
        ]
        disb_repo = SimpleNamespace(
            find_by_financing=lambda _fid: existing,
            find_by_id=lambda _did: SimpleNamespace(
                id=_did,
                financing_id=fin.id,
                status="paid",
                requested_amount=Decimal("500"),
                approved_amount=Decimal("500"),
                paid_amount=Decimal("500"),
            ),
        )
        with self.assertRaises(ValidationError):
            _ensure_disbursement_ceiling_and_covenants(
                financing=fin,
                project_id=fin.project_id,
                disbursements_repo=disb_repo,
                investcontrol_repo=None,
                candidate_amount=Decimal("300"),
            )

        uc = UpdateFinancingDisbursementUseCase(
            users=SimpleNamespace(find_by_id=lambda _id: SimpleNamespace(id=_id, role=UserRole.BANK, bank_code="bfa", is_active=True, full_name="BFA")),
            projects=SimpleNamespace(find_by_id=lambda _id: None),
            financing_repo=SimpleNamespace(find_by_id=lambda _id: fin),
            disbursements=disb_repo,
            activity=SimpleNamespace(append=lambda **_kw: None),
            policy=FinancierAccessPolicy(),
        )
        with self.assertRaises(ValidationError):
            uc.execute(actor_id=uuid4(), disbursement_id=uuid4(), status="paid")

    def test_verify_certificate_fields_and_verify_report_whitelist(self) -> None:
        eco = SupabaseEcosystemRepository(
            _FakeClient(
                {
                    "professional_certifications": [
                        {
                            "id": "c1",
                            "certificate_code": "EAC-2026-001",
                            "verification_hash": "a" * 64,
                            "program_code": "eac_oea",
                            "holder_name": "Economista Teste",
                            "order_license": "OEA-1234",
                            "institution": "OEA",
                            "final_score": 18.5,
                            "status": "issued",
                            "issued_at": "2026-12-01T00:00:00Z",
                        }
                    ]
                }
            )
        )
        cert = eco.find_certification_public("EAC-2026-001")
        self.assertIsNotNone(cert)
        self.assertEqual(cert["order_license"], "OEA-1234")
        self.assertAlmostEqual(cert["final_score"], 18.5)

        rep = SimpleNamespace(
            id=uuid4(),
            project_id=uuid4(),
            generated_by=uuid4(),
            title="Estudo Industrial",
            report_type=ReportType.INTERNATIONAL,
            language=SimpleNamespace(value="pt"),
            currency="AOA",
            verification_hash="b" * 64,
            file_size_bytes=2048,
            qr_code_data="QR",
            created_at=datetime.now(timezone.utc),
            generated_at=datetime.now(timezone.utc),
            metadata={"signatory": {"name": "Dr. Batalha", "license": "OEA-99"}, "private_secret": "hide"},
        )
        out = VerifyReportUseCase(SimpleNamespace(find_by_verification_hash=lambda _h: rep)).execute("b" * 64)
        self.assertNotIn("project_id", out)
        self.assertNotIn("generated_by", out)
        self.assertNotIn("private_secret", out["metadata"])
        self.assertEqual(out["metadata"]["signatory"]["license"], "OEA-99")

    def test_command_center_country_scope_enforced_on_post_and_delete(self) -> None:
        mz_uid = uuid4()
        ao_staff_id = uuid4()
        assignments = [
            {"user_id": str(mz_uid), "department": "hr", "access_level": "director", "country_scope": ["MZ"], "is_active": True}
        ]

        class _FakeCCRepo:
            def __init__(self) -> None:
                self.deleted = False

            def list_staff_assignments(self, active_only=True):
                return {"items": assignments, "migration_required": False}

            def list_for_user(self, user_id):
                return [a for a in assignments if str(a.get("user_id")) == str(user_id)]

            def create_hr_staff(self, payload, *, created_by=None):
                return {"id": str(uuid4()), **{k: (str(v) if hasattr(v, "hex") else v) for k, v in payload.items()}}

            def get_hr_staff(self, sid):
                return {"id": str(sid), "country": "AO"}

            def delete_hr_staff(self, sid):
                self.deleted = True
                return True

        cc_repo = _FakeCCRepo()
        scope_svc = AdminScopeService(cc_repo)
        app = Flask(__name__)
        register_error_handlers(app)
        cc_container = SimpleNamespace(
            admin_scope_service=scope_svc,
            command_center_repository=cc_repo,
        )
        app.extensions["container"] = cc_container
        command_center_bp.container = cc_container  # type: ignore[attr-defined]
        app.register_blueprint(command_center_bp)

        @app.before_request
        def _inject():
            g.current_user = SimpleNamespace(id=mz_uid, role=UserRole.FINANCIAL, email="mz@viabiliza.ao", full_name="Dir MZ")

        client = app.test_client()
        # Omitting country defaults to director's allowed country ("MZ"), NOT "AO"
        r_create = client.post("/api/v1/admin/command/hr", json={"full_name": "Ana MZ", "email": "ana@mz.ao", "role_title": "Analista"})
        self.assertEqual(r_create.status_code, 201, msg=str(r_create.get_data(as_text=True)))
        self.assertEqual(r_create.get_json()["staff"]["country"], "MZ")

        # Deleting AO employee by MZ director is rejected BEFORE deletion
        r_del = client.delete(f"/api/v1/admin/command/hr/{ao_staff_id}")
        self.assertEqual(r_del.status_code, 403)
        self.assertFalse(cc_repo.deleted)


if __name__ == "__main__":
    unittest.main()
