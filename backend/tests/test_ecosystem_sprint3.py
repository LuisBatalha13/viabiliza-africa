"""Unit & Flask API tests for Sprint 3 Ecosystem Programs (Pilot 90D, EAC/CCI/OEAng Certs, Cohorts, Strict Split)."""

from __future__ import annotations

import os
from types import SimpleNamespace
import unittest
from uuid import uuid4

from flask import Flask, g, request

os.environ.setdefault("ALLOW_DEV_MOCKS", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars")

from app.domain.catalog.ecosystem_programs import (  # noqa: E402
    ELIGIBLE_JOINT_REVENUE_STREAMS,
    compute_joint_revenue_split,
)
from app.domain.enums.user_role import UserRole  # noqa: E402
from app.infrastructure.supabase.ecosystem_repository import SupabaseEcosystemRepository  # noqa: E402
from app.presentation.api.v1.ecosystem_routes import ecosystem_bp  # noqa: E402


class _FakeQuery:
    def __init__(self, table_name: str, db: dict[str, list[dict]]) -> None:
        self._table_name = table_name
        self._db = db
        self._op = "select"
        self._filters: list[tuple[str, object]] = []
        self._insert_payload: object = None
        self._update_payload: dict | None = None
        self._limit: int | None = None

    def select(self, *_args, **_kwargs):
        self._op = "select"
        return self

    def insert(self, payload):
        self._op = "insert"
        self._insert_payload = payload
        return self

    def update(self, payload: dict):
        self._op = "update"
        self._update_payload = dict(payload)
        return self

    def eq(self, col: str, val: object):
        self._filters.append((col, val))
        return self

    def order(self, *_args, **_kwargs):
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    def _matches(self, row: dict) -> bool:
        return all(str(row.get(c)) == str(v) for c, v in self._filters)

    def execute(self):
        rows = self._db.setdefault(self._table_name, [])
        if self._op == "insert":
            batch = self._insert_payload if isinstance(self._insert_payload, list) else [self._insert_payload]
            inserted = []
            for item in batch:
                copy = dict(item)
                copy.setdefault("id", str(uuid4()))
                copy.setdefault("created_at", "2026-12-15T12:00:00Z")
                copy.setdefault("issued_at", "2026-12-15T12:00:00Z")
                copy.setdefault("recorded_at", "2026-12-15T12:00:00Z")
                rows.append(copy)
                inserted.append(copy)
            return SimpleNamespace(data=inserted)

        if self._op == "update":
            updated = []
            for row in rows:
                if self._matches(row):
                    row.update(self._update_payload or {})
                    updated.append(dict(row))
            return SimpleNamespace(data=updated)

        matched = [dict(r) for r in rows if self._matches(r)]
        if self._limit is not None:
            matched = matched[: self._limit]
        return SimpleNamespace(data=matched)


class _FakeSupabaseClient:
    def __init__(self) -> None:
        self.db: dict[str, list[dict]] = {}

    def table(self, table_name: str) -> _FakeQuery:
        return _FakeQuery(table_name, self.db)


class _FakePartnershipsRepo:
    def list_partnerships(self, *, limit: int = 120) -> dict:
        return {
            "items": [
                {
                    "id": str(uuid4()),
                    "organization_name": "Ordem dos Economistas de Angola (OEA)",
                    "category": "professional_order",
                    "country": "AO",
                    "status": "active",
                }
            ][:limit],
            "total": 1,
        }


class EcosystemSprint3TestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.fake_sb = _FakeSupabaseClient()
        self.eco_repo = SupabaseEcosystemRepository(self.fake_sb)  # type: ignore[arg-type]
        self.container = SimpleNamespace(
            ecosystem_repository=self.eco_repo,
            partnerships_repository=_FakePartnershipsRepo(),
        )

        self.app = Flask(__name__)

        @self.app.before_request
        def _inject_user():
            auth = request.headers.get("Authorization", "")
            if auth == "Bearer admin-token":
                g.current_user = SimpleNamespace(
                    id=uuid4(),
                    email="admin@viabiliza-africa.com",
                    role=UserRole.ADMIN,
                    is_active=True,
                )
            elif auth == "Bearer user-token":
                g.current_user = SimpleNamespace(
                    id=uuid4(),
                    email="docente@uan.ao",
                    role=UserRole.USER,
                    is_active=True,
                )
            else:
                g.current_user = None

        ecosystem_bp.container = self.container  # type: ignore[attr-defined]
        self.app.register_blueprint(ecosystem_bp)
        self.client = self.app.test_client()

    # ── 1. Strict Revenue Split Domain Rules ────────────────────────────────
    def test_strict_joint_revenue_split_allows_only_training_and_certification(self) -> None:
        self.assertEqual(set(ELIGIBLE_JOINT_REVENUE_STREAMS.keys()), {"training", "certification"})

        training = compute_joint_revenue_split("training", 1000.0)
        self.assertEqual(training["viabiliza_share_pct"], 60.0)
        self.assertEqual(training["partner_share_pct"], 30.0)
        self.assertEqual(training["fund_share_pct"], 10.0)
        self.assertEqual(training["viabiliza_amount"], 600.0)
        self.assertEqual(training["partner_amount"], 300.0)
        self.assertEqual(training["fund_amount"], 100.0)
        self.assertAlmostEqual(
            training["viabiliza_amount"] + training["partner_amount"] + training["fund_amount"],
            1000.0,
            places=2,
        )

        # Decimal rounding check (rounding residual assigned consistently)
        cert = compute_joint_revenue_split("certification", 333.33)
        self.assertEqual(cert["viabiliza_share_pct"], 50.0)
        self.assertEqual(cert["partner_share_pct"], 40.0)
        self.assertEqual(cert["fund_share_pct"], 10.0)
        self.assertAlmostEqual(
            cert["viabiliza_amount"] + cert["partner_amount"] + cert["fund_amount"],
            333.33,
            places=2,
        )

        # Excluded streams MUST raise ValueError
        for forbidden in ("licensing", "institutional_licensing", "consulting", "subscription", "sponsorship", ""):
            with self.subTest(forbidden=forbidden):
                with self.assertRaises(ValueError):
                    compute_joint_revenue_split(forbidden, 5000.0)

        with self.assertRaises(ValueError):
            compute_joint_revenue_split("training", 0.0)

    # ── 2. Full API Flow: Pilot, Certs + Public QR, Cohorts, Revenue Splits ──
    def test_ecosystem_end_to_end_routes(self) -> None:
        # Anonymous catalog check
        cat_res = self.client.get("/api/v1/ecosystem/programs")
        self.assertEqual(cat_res.status_code, 200)
        cat_data = cat_res.get_json()
        self.assertIn("eac_oea", cat_data["certification_programs"])
        self.assertEqual(len(cat_data["pilot_90d_template"]), 6)

        # Admin seeds 90-Day Pilot for a partnership
        partnership_id = str(uuid4())
        seed_res = self.client.post(
            f"/api/v1/admin/ecosystem/pilot/seed/{partnership_id}",
            headers={"Authorization": "Bearer admin-token"},
        )
        self.assertEqual(seed_res.status_code, 201)
        milestones = seed_res.get_json()["items"]
        self.assertEqual(len(milestones), 6)

        # Patch Mês 2 Capacitação (target 100 profissionais -> actual 42)
        m_id = milestones[2]["id"]
        patch_res = self.client.patch(
            f"/api/v1/admin/ecosystem/pilot/{m_id}",
            json={"actual_value": 42, "status": "in_progress"},
            headers={"Authorization": "Bearer admin-token"},
        )
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(patch_res.get_json()["item"]["actual_value"], 42.0)

        # Issue Professional Certification (EAC · OEA)
        cert_res = self.client.post(
            "/api/v1/admin/ecosystem/certifications",
            json={
                "partnership_id": partnership_id,
                "program_code": "eac_oea",
                "holder_name": "Dra. Esperança Manuel",
                "holder_email": "esperanca@oea.ao",
                "order_license": "OEA-4412",
                "country": "AO",
                "final_score": 88.5,
            },
            headers={"Authorization": "Bearer admin-token"},
        )
        self.assertEqual(cert_res.status_code, 201)
        cert = cert_res.get_json()["item"]
        self.assertTrue(cert["certificate_code"].startswith("CERT-EAC-"))
        self.assertEqual(cert["status"], "issued")
        self.assertEqual(len(cert["verification_hash"]), 64)

        # Anonymous public certificate verification (by code AND by SHA-256 hash)
        pub_by_code = self.client.get(f"/api/v1/public/certificates/{cert['certificate_code']}")
        self.assertEqual(pub_by_code.status_code, 200)
        self.assertTrue(pub_by_code.get_json()["valid"])
        self.assertEqual(pub_by_code.get_json()["certificate"]["holder_name"], "Dra. Esperança Manuel")

        pub_by_hash = self.client.get(f"/api/v1/public/certificates/{cert['verification_hash']}")
        self.assertEqual(pub_by_hash.status_code, 200)
        self.assertTrue(pub_by_hash.get_json()["valid"])

        missing_pub = self.client.get("/api/v1/public/certificates/CERT-EAC-0000-FFFFFF")
        self.assertEqual(missing_pub.status_code, 404)

        # Create Academic Cohort & verify /ecosystem/academia/overview
        cohort_res = self.client.post(
            "/api/v1/admin/ecosystem/cohorts",
            json={
                "university_name": "Universidade Agostinho Neto",
                "cohort_code": "UAN-FE-2026-A",
                "course_name": "Engenharia Financeira & Viabilidade",
                "lecturer_name": "Prof. Dr. Domingos Silva",
                "lecturer_email": "domingos.silva@uan.ao",
                "country": "AO",
                "student_seats_total": 45,
                "student_seats_used": 32,
                "research_outputs_count": 6,
                "internships_placed_count": 4,
            },
            headers={"Authorization": "Bearer admin-token"},
        )
        self.assertEqual(cohort_res.status_code, 201)

        acad_res = self.client.get(
            "/api/v1/ecosystem/academia/overview",
            headers={"Authorization": "Bearer user-token"},
        )
        self.assertEqual(acad_res.status_code, 200)
        acad_data = acad_res.get_json()
        self.assertEqual(len(acad_data["cohorts"]), 1)
        self.assertEqual(acad_data["certifications_count"], 1)

        # Record valid training split (60/30/10) and certification split (50/40/10)
        split_train = self.client.post(
            "/api/v1/admin/ecosystem/revenue-splits",
            json={
                "partnership_id": partnership_id,
                "revenue_stream": "training",
                "description": "Turma EAC Luanda — Módulo Project Finance",
                "currency": "USD",
                "gross_amount": 10000,
                "fund_allocation_note": "Bolsas investigação UAN",
            },
            headers={"Authorization": "Bearer admin-token"},
        )
        self.assertEqual(split_train.status_code, 201)
        s_item = split_train.get_json()["item"]
        self.assertEqual(s_item["viabiliza_amount"], 6000.0)
        self.assertEqual(s_item["partner_amount"], 3000.0)
        self.assertEqual(s_item["fund_amount"], 1000.0)

        split_cert = self.client.post(
            "/api/v1/admin/ecosystem/revenue-splits",
            json={
                "partnership_id": partnership_id,
                "revenue_stream": "certification",
                "description": "Exame Nacional Certificação CCI — 10 Candidatos",
                "currency": "USD",
                "gross_amount": 2000,
            },
            headers={"Authorization": "Bearer admin-token"},
        )
        self.assertEqual(split_cert.status_code, 201)
        c_item = split_cert.get_json()["item"]
        self.assertEqual(c_item["viabiliza_amount"], 1000.0)
        self.assertEqual(c_item["partner_amount"], 800.0)
        self.assertEqual(c_item["fund_amount"], 200.0)

        # Excluded streams MUST return 400 validation_error
        for excluded_stream in ("licensing", "consulting", "subscription"):
            bad_res = self.client.post(
                "/api/v1/admin/ecosystem/revenue-splits",
                json={
                    "revenue_stream": excluded_stream,
                    "description": "Receita excluída de partilha",
                    "currency": "USD",
                    "gross_amount": 5000,
                },
                headers={"Authorization": "Bearer admin-token"},
            )
            self.assertEqual(bad_res.status_code, 400)

        # Admin overview aggregates totals by currency
        ov_res = self.client.get(
            "/api/v1/admin/ecosystem/overview",
            headers={"Authorization": "Bearer admin-token"},
        )
        self.assertEqual(ov_res.status_code, 200)
        usd_totals = ov_res.get_json()["revenue_totals_by_currency"]["USD"]
        self.assertEqual(usd_totals["gross"], 12000.0)
        self.assertEqual(usd_totals["viabiliza"], 7000.0)
        self.assertEqual(usd_totals["partner"], 3800.0)
        self.assertEqual(usd_totals["fund"], 1200.0)

        # Security: non-admin cannot call admin endpoint
        denied_res = self.client.get(
            "/api/v1/admin/ecosystem/overview",
            headers={"Authorization": "Bearer user-token"},
        )
        self.assertEqual(denied_res.status_code, 403)


if __name__ == "__main__":
    unittest.main()
