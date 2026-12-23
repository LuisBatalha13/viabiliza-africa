"""Testes: Send-to-IPO, Quarentena D6, Webhook Status, V-SEC-07 Fase 2 & Skills."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from app import create_app
from app.application.interfaces.token_service import TokenPayload
from app.config import Config
from app.domain.enums.user_role import UserRole


def _build_test_app():
    cfg = Config(
        SECRET_KEY="a" * 64,
        JWT_SECRET_KEY="b" * 64,
        INTEGRATION_ENCRYPTION_KEY="c" * 64,
        FLASK_ENV="testing",
        DEBUG=False,
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_SERVICE_ROLE_KEY="key",
        CONTABILIZA_BASE_URL="https://www.contabiliza.website",
        CONTABILIZA_API_KEY="dummy-test-key",
        CONTABILIZA_WEBHOOK_SECRET="dummy-wh-secret",
    )
    dummy_sb = SimpleNamespace(
        table=lambda _n: SimpleNamespace(
            select=lambda *_a, **_k: SimpleNamespace(
                eq=lambda *_a, **_k: SimpleNamespace(
                    limit=lambda *_a, **_k: SimpleNamespace(
                        execute=lambda: SimpleNamespace(data=[])
                    )
                )
            )
        )
    )
    with patch("app.di.container.create_supabase_client", return_value=dummy_sb):
        return create_app(cfg)


class TestErpIpoQuarantineWebhookAndVSec07(unittest.TestCase):
    def test_3_permanent_skills_saved_in_workspace(self):
        root = Path(__file__).resolve().parents[2] / ".agents" / "skills"
        for name in (
            "viabiliza-wise-minimal-ui",
            "viabiliza-vfta-assurance",
            "viabiliza-erp-ecosystem",
        ):
            p = root / name / "SKILL.md"
            self.assertTrue(p.exists(), f"Skill em falta: {p}")

    def test_vsec07_phase2_omits_refresh_token_from_json_for_web_client(self):
        app = _build_test_app()
        container = app.extensions["container"]
        client = app.test_client()
        auth_payload = {
            "access_token": "acc-web",
            "refresh_token": "ref-http-only",
            "token_type": "bearer",
            "expires_in": 3600,
        }
        with patch.object(container.login_use_case, "execute", return_value=auth_payload):
            r_web = client.post(
                "/api/v1/auth/login",
                json={"email": "u@viabiliza.ao", "password": "Password123!"},
                headers={"X-Forwarded-Proto": "https", "X-Requested-With": "viabiliza-web"},
            )
        self.assertEqual(r_web.status_code, 200)
        self.assertNotIn("refresh_token", r_web.get_json())
        self.assertIn("va_refresh_token=ref-http-only", r_web.headers.get("Set-Cookie", ""))
        self.assertIn("HttpOnly", r_web.headers.get("Set-Cookie", ""))

        # Clientes não-browser (sem header) mantêm retrocompatibilidade
        with patch.object(container.login_use_case, "execute", return_value=auth_payload):
            r_api = app.test_client().post(
                "/api/v1/auth/login",
                json={"email": "u@viabiliza.ao", "password": "Password123!"},
            )
        self.assertEqual(r_api.status_code, 200)
        self.assertEqual(r_api.get_json()["refresh_token"], "ref-http-only")

    def test_send_to_ipo_webhook_status_and_d6_quarantine_review(self):
        app = _build_test_app()
        container = app.extensions["container"]
        admin = SimpleNamespace(
            id=uuid4(),
            email="admin@viabiliza.ao",
            role=UserRole.ADMIN,
            is_active=True,
            admin_depts=(),
            admin_countries=(),
        )
        tok = container.token_service.create_access_token(
            TokenPayload(user_id=admin.id, email=admin.email, role=admin.role.value)
        )
        hdrs = {"Authorization": f"Bearer {tok}"}
        client = app.test_client()
        created_id = uuid4()
        price_id = uuid4()

        with (
            patch.object(container.user_repository, "find_by_id", return_value=admin),
            patch.object(container.erp_hub_repository, "count_webhook_runs", return_value=3),
            patch.object(container.erp_hub_repository, "list_quarantined_prices", return_value=[{"id": str(price_id), "price": 100.0}]),
            patch.object(container.erp_hub_repository, "list_quarantined_sync_runs", return_value=[]),
            patch.object(container.erp_hub_repository, "review_quarantined_price", return_value={"id": str(price_id), "decision": "approved", "verified": True}),
            patch.object(container.erp_hub_repository, "record_sync_run", return_value={"id": "r1"}),
            patch.object(
                container.ipo_mandate_repository,
                "create",
                return_value=SimpleNamespace(
                    id=created_id,
                    company_name="Empresa Demo SA",
                    exchange_code="BODIVA",
                    country="AO",
                    currency="AOA",
                ),
            ),
            patch(
                "app.infrastructure.erp.connectors.contabiliza_connector.safe_erp_get_json",
                side_effect=[
                    {
                        "entity": {"companyId": "c1", "name": "Empresa Demo SA", "countryCode": "AO", "currency": "AOA", "year": 2026},
                        "kpis": {"revenue": 100, "ebitda": 30, "totalAssets": 200, "totalEquity": 120, "totalLiabilities": 80},
                    },
                    {
                        "entity": {"companyId": "c1", "countryCode": "AO", "currency": "AOA"},
                        "dcfSummary": {"baseYear": 2026, "latestFreeCashFlow": 20, "latestEbitda": 30},
                        "historicalSeries": [{"year": 2025, "revenue": 90, "ebitda": 25, "freeCashFlow": 18}],
                    },
                ],
            ),
        ):
            r_wh = client.get("/api/v1/connect/erp/contabiliza/webhook-status", headers=hdrs)
            self.assertEqual(r_wh.status_code, 200)
            wh_json = r_wh.get_json()
            self.assertTrue(wh_json["configured"])
            self.assertEqual(wh_json["recent_webhook_count"], 3)
            self.assertNotIn("dummy-wh-secret", str(wh_json))

            r_ipo = client.post(
                "/api/v1/connect/erp/contabiliza/send-to-ipo",
                json={"company_id": "c1", "year": 2026},
                headers=hdrs,
            )
            self.assertEqual(r_ipo.status_code, 201)
            self.assertEqual(r_ipo.get_json()["mandate_id"], str(created_id))
            self.assertEqual(r_ipo.get_json()["historical_years"], 1)

            r_q = client.get("/api/v1/connect/erp/quarantine", headers=hdrs)
            self.assertEqual(r_q.status_code, 200)
            self.assertEqual(r_q.get_json()["totals"]["prices"], 1)

            r_rev = client.post(
                f"/api/v1/connect/erp/quarantine/prices/{price_id}/review",
                json={"decision": "approve"},
                headers=hdrs,
            )
            self.assertEqual(r_rev.status_code, 200)
            self.assertEqual(r_rev.get_json()["decision"], "approved")


if __name__ == "__main__":
    unittest.main()
