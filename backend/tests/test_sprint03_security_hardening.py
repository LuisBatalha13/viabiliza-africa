"""Testes de regressão do Sprint 03 (VFTA 2027) — Connect, SSRF, Sanitizers, Erros & Pins."""

from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from postgrest.exceptions import APIError as PostgrestAPIError

from app import create_app
from app.application.use_cases.connect.connect_cost_use_cases import (
    IngestMarketPriceUseCase,
    ManageConnectApiKeysUseCase,
)
from app.config import Config
from app.domain.entities.user import User
from app.domain.enums.bank_code import BankCode
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError
from app.infrastructure.bank.bank_api_client import BankApiClient
from app.infrastructure.scraping.http_utils import fetch_html
from app.infrastructure.security.input_sanitizers import (
    sanitize_filename,
    sanitize_postgrest_term,
    sanitize_spreadsheet_cell,
)
from app.infrastructure.security.url_validator import UnsafeOutboundUrlError, validate_public_http_url


def _make_user(role: UserRole = UserRole.USER) -> User:
    now = datetime.now(timezone.utc)
    return User(
        id=uuid4(),
        email="u@test.ao",
        password_hash="h",
        full_name="Test User",
        role=role,
        is_active=True,
        created_at=now,
        updated_at=now,
    )


class TestSprint03SecurityHardening(unittest.TestCase):
    def test_vsec17_connect_api_key_rejects_invalid_scopes(self):
        repo = SimpleNamespace(
            list_api_keys=lambda **_kw: [],
            create_api_key=lambda data: data,
        )
        uc = ManageConnectApiKeysUseCase(repo=repo)
        user = _make_user(UserRole.USER)
        with self.assertRaises(ValidationError):
            uc.create_key(user=user, key_name="evil", scopes=["admin:all", "prices:read"])

        ok = uc.create_key(user=user, key_name="valid", scopes=["prices:read", "connect:read"])
        self.assertEqual(ok["api_key"]["scopes"], ["prices:read", "connect:read"])

    def test_vsec19_user_price_contribution_enters_quarantine_pending(self):
        captured = {}

        class _Repo:
            def list_products(self):
                return [{"product_code": "cimento_50kg", "name_pt": "Cimento", "unit": "saco", "base_price_aoa": 5800}]

            def list_prices(self, **_kw):
                return []

            def add_market_price(self, payload):
                captured.update(payload)
                return payload

        uc = IngestMarketPriceUseCase(repo=_Repo())
        uc.execute(
            user=_make_user(UserRole.USER),
            payload={"product_code": "cimento_50kg", "price": 5900, "currency": "AOA"},
        )
        self.assertFalse(captured["verified"])
        self.assertEqual(captured["quality_status"], "PENDING")

    def test_vsec20_vsec21_ssrf_blocks_private_metadata_and_dns_error(self):
        for bad_url in (
            "http://127.0.0.1:8080/internal",
            "http://169.254.169.254/latest/meta-data/",
            "http://localhost/admin",
            "http://10.0.0.5/secret",
        ):
            with self.assertRaises(UnsafeOutboundUrlError):
                validate_public_http_url(bad_url)

        with patch("app.infrastructure.security.url_validator.socket.getaddrinfo", side_effect=OSError("DNS fail")):
            with self.assertRaises(UnsafeOutboundUrlError):
                validate_public_http_url("https://unresolvable.invalid/api")

        cfg = Config(BFA_API_URL="http://169.254.169.254/latest/meta-data/", FLASK_ENV="testing")
        client = BankApiClient(cfg)
        with self.assertRaises(ValidationError):
            client.submit(BankCode.BFA, project_payload={}, report_hash="h", pdf_size=1)

        with patch("app.infrastructure.scraping.http_utils.requests.get") as mock_get:
            with self.assertRaises(UnsafeOutboundUrlError):
                fetch_html("http://127.0.0.1/secret")
            mock_get.assert_not_called()

    def test_vsec22_vsec23_vsec26_sanitizers(self):
        self.assertEqual(sanitize_postgrest_term("foo,id.eq.1),bar%"), "foo id eq 1 bar")
        self.assertEqual(sanitize_spreadsheet_cell("=CMD|' /C calc'!A0"), "'=CMD|' /C calc'!A0")
        self.assertEqual(sanitize_spreadsheet_cell("+1+1"), "'+1+1")
        self.assertEqual(sanitize_spreadsheet_cell("Normal text"), "Normal text")
        self.assertEqual(sanitize_filename('../../evil"\r\nX-Inject: 1.xlsx'), "evil_X-Inject_1.xlsx")

    def test_vsec26_postgrest_error_does_not_leak_sql_message(self):
        cfg = Config(
            SECRET_KEY="a" * 64,
            JWT_SECRET_KEY="b" * 64,
            INTEGRATION_ENCRYPTION_KEY="c" * 64,
            FLASK_ENV="testing",
            DEBUG=False,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="key",
        )
        dummy_sb = SimpleNamespace(
            table=lambda _n: SimpleNamespace(
                select=lambda *_a, **_kw: SimpleNamespace(
                    eq=lambda *_a, **_kw: SimpleNamespace(
                        limit=lambda *_a, **_kw: SimpleNamespace(
                            execute=lambda: SimpleNamespace(data=[])
                        )
                    )
                )
            )
        )
        with patch("app.di.container.create_supabase_client", return_value=dummy_sb):
            app = create_app(cfg)

        @app.get("/__test_pg_err")
        def _boom():
            raise PostgrestAPIError({"code": "42P01", "message": 'relation "secret_table" does not exist'})

        res = app.test_client().get("/__test_pg_err")
        self.assertEqual(res.status_code, 500)
        body = res.get_json()
        self.assertNotIn("secret_table", str(body))

    def test_vsec27_requirements_pinned_exact(self):
        req_path = Path(__file__).resolve().parents[1] / "requirements.txt"
        lines = [
            ln.strip()
            for ln in req_path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        ]
        unpinned = [ln for ln in lines if ">=" in ln or "~=" in ln]
        self.assertEqual(unpinned, [], f"Dependências sem pin exacto: {unpinned}")


if __name__ == "__main__":
    unittest.main()
