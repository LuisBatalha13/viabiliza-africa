"""Testes de regressão do Sprint E8 (X-Request-ID / Correlation ID & Benchmarks Sectoriais k>=5)."""

from __future__ import annotations

import os
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from flask import Flask, g

from app.domain.enums.user_role import UserRole
from app.presentation.api.v1.connect_routes import connect_bp


class TestSprintE8ObservabilityAndBenchmarks(unittest.TestCase):
    def test_correlation_id_echoed_and_sanitized_on_health(self) -> None:
        env_patch = {
            "FLASK_ENV": "testing",
            "JWT_SECRET_KEY": "test-e8-jwt-secret-key-minimum-32-chars!!",
            "SECRET_KEY": "test-e8-flask-secret-key-minimum-32-chars!!",
            "INTEGRATION_ENCRYPTION_KEY": "test-e8-enc-key-minimum-32-characters!!",
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_SERVICE_ROLE_KEY": "test-key",
        }
        with (
            patch.dict(os.environ, env_patch, clear=False),
            patch("app.di.container.create_supabase_client", return_value=MagicMock()),
        ):
            from app import create_app

            app = create_app()
        client = app.test_client()

        r1 = client.get("/health")
        self.assertEqual(r1.status_code, 200)
        rid1 = r1.headers.get("X-Request-ID")
        self.assertTrue(rid1 and len(rid1) >= 8)
        self.assertEqual(r1.get_json()["request_id"], rid1)

        # Valid incoming X-Request-ID is propagated
        r2 = client.get("/health", headers={"X-Request-ID": "trace-abc-12345"})
        self.assertEqual(r2.headers.get("X-Request-ID"), "trace-abc-12345")

        # Malformed/injected header is replaced safely
        r3 = client.get("/health", headers={"X-Request-ID": "bad header <>;drop"})
        self.assertNotEqual(r3.headers.get("X-Request-ID"), "bad header <>;drop")

    def test_sector_benchmarks_aggregates_only_k_safe_entries(self) -> None:
        app = Flask(__name__)
        fake_repo = MagicMock()
        fake_repo.list_payroll_benchmarks.return_value = [
            {
                "country_code": "AO",
                "sector": "tecnologia",
                "currency": "AOA",
                "active_employees_count": 10,
                "k_anonymity_passed": True,
                "avg_gross_salary": 500_000.0,
                "avg_inss_employer_pct": 8.0,
                "avg_inss_employee_pct": 3.0,
                "avg_total_personnel_cost": 540_000.0,
            },
            {
                "country_code": "AO",
                "sector": "tecnologia",
                "currency": "AOA",
                "active_employees_count": 20,
                "k_anonymity_passed": True,
                "avg_gross_salary": 800_000.0,
                "avg_inss_employer_pct": 8.0,
                "avg_inss_employee_pct": 3.0,
                "avg_total_personnel_cost": 864_000.0,
            },
            {
                "country_code": "AO",
                "sector": "retalho",
                "currency": "AOA",
                "active_employees_count": 3,  # k < 5 MUST be excluded
                "k_anonymity_passed": False,
                "avg_gross_salary": 200_000.0,
            },
        ]
        fake_container = SimpleNamespace(erp_hub_repository=fake_repo)
        connect_bp.container = fake_container  # type: ignore[attr-defined]
        app.register_blueprint(connect_bp, url_prefix="/api/v1")

        @app.before_request
        def _inject_user() -> None:
            g.current_user = SimpleNamespace(id=uuid4(), role=UserRole.ADMIN, email="adm@viabiliza.ao")

        client = app.test_client()
        resp = client.get("/api/v1/connect/erp/contabiliza/sector-benchmarks?country=AO")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertTrue(body["zero_pii_guarantee"])
        self.assertEqual(body["min_k_anonymity"], 5)
        self.assertEqual(body["total_sectors"], 1)
        item = body["items"][0]
        self.assertEqual(item["sector"], "tecnologia")
        self.assertEqual(item["total_employees_covered"], 30)
        # Weighted avg: (10*500k + 20*800k) / 30 = 700,000
        self.assertAlmostEqual(item["weighted_avg_gross_salary"], 700_000.0, places=2)
        self.assertEqual(item["quality_class"], "D4")


if __name__ == "__main__":
    unittest.main()
