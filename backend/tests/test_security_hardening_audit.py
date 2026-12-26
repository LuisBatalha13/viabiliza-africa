"""Testes de regressão da auditoria de segurança (anti-SSRF CWE-918, headers nosniff/no-store e MIME/URL guard)."""

from __future__ import annotations

import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app import create_app
from app.config import Config
from app.infrastructure.erp.erp_billing_adapters import ErpBillingAdapterError, _http_json
from app.infrastructure.security.url_validator import UnsafeOutboundUrlError, validate_public_http_url
from app.infrastructure.supabase.partnerships_repository import SupabasePartnershipsRepository


class _DummyTable:
    def select(self, *_args, **_kwargs):
        return self

    def eq(self, *_args, **_kwargs):
        return self

    def limit(self, *_args, **_kwargs):
        return self

    def execute(self):
        return SimpleNamespace(data=[])


class _DummySupabase:
    def table(self, _name: str):
        return _DummyTable()


class TestSecurityHardeningAudit(unittest.TestCase):
    def test_url_validator_blocks_ssrf_targets_and_allows_public_https(self):
        blocked_urls = [
            "http://127.0.0.1:8080/health",
            "http://localhost:5000/api",
            "http://169.254.169.254/latest/meta-data/",
            "http://10.0.0.12/admin",
            "http://172.16.0.5/internal",
            "http://192.168.1.50/erp",
            "http://[::1]/",
            "file:///etc/passwd",
            "ftp://example.com/data",
            "http://user:secret@erp.example.com/health",
            "https://metadata.google.internal/computeMetadata/v1/",
        ]
        for target in blocked_urls:
            with self.subTest(target=target):
                with self.assertRaises(UnsafeOutboundUrlError):
                    validate_public_http_url(target)

        with patch(
            "app.infrastructure.security.url_validator.socket.getaddrinfo",
            return_value=[(2, 1, 6, "", ("93.184.216.34", 443))],
        ):
            self.assertEqual(
                validate_public_http_url("https://erp.example.com/api/health"),
                "https://erp.example.com/api/health",
            )

    def test_erp_adapter_blocks_ssrf_before_opening_socket(self):
        with patch("app.infrastructure.erp.erp_billing_adapters.urllib.request.urlopen") as mock_open:
            with self.assertRaises(ErpBillingAdapterError):
                _http_json("http://169.254.169.254/latest/meta-data/")
            mock_open.assert_not_called()

    def test_partnerships_repository_rejects_svg_logo_and_javascript_website(self):
        repo = SupabasePartnershipsRepository(client=object())  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            repo.create_partnership(
                {
                    "institution_name": "Test Inst",
                    "contact_email": "test@inst.ao",
                    "logo_data_uri": "data:image/svg+xml;base64,PHN2Zy8+",
                }
            )
        with self.assertRaises(ValueError):
            repo.create_partnership(
                {
                    "institution_name": "Test Inst",
                    "contact_email": "test@inst.ao",
                    "website_url": "javascript:alert(1)",
                }
            )

    def test_flask_security_headers_and_auth_no_store(self):
        cfg = Config(
            SECRET_KEY="a" * 64,
            JWT_SECRET_KEY="b" * 64,
            INTEGRATION_ENCRYPTION_KEY="c" * 64,
            FLASK_ENV="testing",
            DEBUG=False,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="test-service-role-key",
        )
        with patch("app.di.container.create_supabase_client", return_value=_DummySupabase()):
            app = create_app(cfg)
        client = app.test_client()

        health_res = client.get("/health")
        self.assertEqual(health_res.status_code, 200)
        self.assertEqual(health_res.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(health_res.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(health_res.headers.get("Referrer-Policy"), "strict-origin-when-cross-origin")

        auth_res = client.get("/api/v1/auth/registration/config")
        self.assertIn("no-store", auth_res.headers.get("Cache-Control", ""))


if __name__ == "__main__":
    unittest.main()
