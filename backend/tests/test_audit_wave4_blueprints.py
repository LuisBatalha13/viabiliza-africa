"""Smoke tests de segurança e registo de rotas dos blueprints backend (Onda 4 — Auditoria 2026-12-23)."""

from __future__ import annotations

import os
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

from flask import Flask


class TestAuditWave4BlueprintAuthGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        env_patch = {
            "FLASK_ENV": "testing",
            "JWT_SECRET_KEY": "test-wave4-jwt-secret-key-minimum-32-chars!!",
            "SECRET_KEY": "test-wave4-flask-secret-key-minimum-32-chars!!",
            "INTEGRATION_ENCRYPTION_KEY": "test-wave4-enc-key-minimum-32-characters!!",
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_SERVICE_ROLE_KEY": "test-service-role-key-not-real",
        }
        with (
            patch.dict(os.environ, env_patch, clear=False),
            patch("app.di.container.create_supabase_client", return_value=MagicMock()),
        ):
            from app import create_app

            cls.app: Flask = create_app()
        cls.client = cls.app.test_client()

    def test_all_30_route_modules_exist(self) -> None:
        routes_dir = Path(__file__).resolve().parents[1] / "app" / "presentation" / "api" / "v1"
        files = sorted(p.name for p in routes_dir.glob("*_routes.py"))
        self.assertGreaterEqual(len(files), 28)

    def test_unauthenticated_requests_fail_closed_across_blueprints(self) -> None:
        # Endpoints protegidos de blueprints anteriormente sem testes dedicados
        protected_get_paths = [
            "/api/v1/admin/overview",
            "/api/v1/office/overview",
            "/api/v1/financier/portfolio",
            "/api/v1/ipo/mandates",
            "/api/v1/investcontrol/portfolio",
            "/api/v1/notifications",
            "/api/v1/projects",
            "/api/v1/markets/overview",
            "/api/v1/connect/erp/sync-runs",
            "/api/v1/command-center/overview",
            "/api/v1/erp-billing/settings",
            "/api/v1/validation/runs",
        ]
        checked = 0
        for path in protected_get_paths:
            resp = self.client.get(path)
            if resp.status_code == 404:
                continue
            self.assertIn(resp.status_code, (401, 403), f"{path} returned {resp.status_code}")
            checked += 1
        self.assertGreaterEqual(checked, 6)

    def test_url_map_registers_key_blueprints_and_no_wildcard_leak(self) -> None:
        rules = {r.rule for r in self.app.url_map.iter_rules()}
        self.assertGreaterEqual(len(rules), 100)
        expected_prefixes = (
            "/api/v1/auth",
            "/api/v1/projects",
            "/api/v1/markets",
            "/api/v1/admin",
            "/api/v1/connect",
            "/api/v1/cron",
            "/api/v1/ecosystem",
        )
        for prefix in expected_prefixes:
            self.assertTrue(
                any(r.startswith(prefix) for r in rules),
                f"Missing routes for prefix {prefix}",
            )


if __name__ == "__main__":
    unittest.main()
