from datetime import datetime, timezone
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from app import create_app
from app.application.interfaces.token_service import TokenPayload
from app.application.services.integration_config_service import IntegrationConfigService, mask_settings
from app.application.use_cases.auth.signup_otp import RequestSignupOtpUseCase
from app.application.dto.auth_dto import SignupOtpRequestInput
from app.config import Config
from app.domain.entities.admin_config import IntegrationSetting
from app.domain.entities.user import User
from app.domain.enums.integration_key import IntegrationKey
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError
from app.infrastructure.auth.auth_rate_limiter import AuthRateLimiter
from app.infrastructure.security.secret_cipher import (
    decrypt_secret,
    encrypt_secret,
    is_encrypted_secret,
)


class _DummyTable:
    def select(self, *_args, **_kwargs):
        return self

    def eq(self, *_args, **_kwargs):
        return self

    def limit(self, *_args, **_kwargs):
        return self

    def upsert(self, *_args, **_kwargs):
        return self

    def execute(self):
        return SimpleNamespace(data=[])


class _DummySupabase:
    def table(self, _name: str):
        return _DummyTable()


class _FakeUserRepo:
    def __init__(self, users: list[User]) -> None:
        self._by_id = {u.id: u for u in users}
        self._by_email = {u.email: u for u in users}

    def find_by_id(self, user_id):
        return self._by_id.get(user_id)

    def find_by_email(self, email: str):
        return self._by_email.get(email.lower())

    def latest_signup_otp_created_at(self, _email: str):
        return None

    def save_signup_otp(self, **_kwargs):
        return None


class _FakeIntegrationRepo:
    def __init__(self) -> None:
        self.rows: dict[IntegrationKey, IntegrationSetting] = {}

    def find_by_key(self, key: IntegrationKey):
        return self.rows.get(key)

    def upsert(self, key: IntegrationKey, *, settings: dict, is_active: bool, updated_by):
        now = datetime.now(timezone.utc)
        row = IntegrationSetting(
            id=uuid4(),
            integration_key=key,
            settings=settings,
            is_active=is_active,
            updated_by=updated_by,
            updated_at=now,
            created_at=now,
        )
        self.rows[key] = row
        return row


class TestApiSecurityAndRoutes(unittest.TestCase):
    def _build_test_app(self):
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
        return app, cfg

    def test_health_and_unauthenticated_guards(self):
        app, _ = self._build_test_app()
        client = app.test_client()

        health = client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.get_json()["status"], "ok")

        me_res = client.get("/api/v1/auth/me")
        self.assertEqual(me_res.status_code, 401)

        proj_res = client.get("/api/v1/projects")
        self.assertEqual(proj_res.status_code, 401)

        term_res = client.post("/api/v1/terminal/billing/sync", json={})
        self.assertEqual(term_res.status_code, 401)

    def test_rbac_blocks_non_admin_and_allows_admin(self):
        app, _ = self._build_test_app()
        container = app.extensions["container"]

        now = datetime.now(timezone.utc)
        regular_user = User(
            id=uuid4(),
            email="user@viabiliza.africa",
            full_name="Analista",
            role=UserRole.USER,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        admin_user = User(
            id=uuid4(),
            email="admin@viabiliza.africa",
            full_name="Admin",
            role=UserRole.ADMIN,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        fake_repo = _FakeUserRepo([regular_user, admin_user])
        container.user_repository = fake_repo
        app.view_functions  # ensure app initialized

        # Re-register auth middleware user repo reference via container replacement
        from app.presentation.middleware.auth_middleware import register_auth_middleware

        app.before_request_funcs[None] = []
        register_auth_middleware(app, container.token_service, fake_repo)

        user_token = container.token_service.create_access_token(
            TokenPayload(user_id=regular_user.id, email=regular_user.email, role=regular_user.role.value)
        )
        admin_token = container.token_service.create_access_token(
            TokenPayload(user_id=admin_user.id, email=admin_user.email, role=admin_user.role.value)
        )

        container.list_integrations_use_case = SimpleNamespace(
            execute=lambda actor_id: {"items": [], "total": 0}
        )

        client = app.test_client()

        # Non-admin denied on admin route
        res_user = client.get(
            "/api/v1/admin/integrations",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        self.assertEqual(res_user.status_code, 403)

        # Admin allowed on admin route
        res_admin = client.get(
            "/api/v1/admin/integrations",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        self.assertEqual(res_admin.status_code, 200)

        # Authenticated /auth/me works for regular user
        container.get_current_user_use_case = SimpleNamespace(
            execute=lambda uid: {"id": str(uid), "email": regular_user.email, "role": "user"}
        )
        res_me = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        self.assertEqual(res_me.status_code, 200)
        self.assertEqual(res_me.get_json()["email"], "user@viabiliza.africa")

    def test_production_config_rejects_weak_secrets_and_debug(self):
        weak_cfg = Config(
            SECRET_KEY="viabiliza-africa-dev-secret-key-2026",
            JWT_SECRET_KEY="b" * 64,
            FLASK_ENV="production",
            DEBUG=False,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="key",
        )
        with self.assertRaises(ValueError):
            weak_cfg.validate()

        debug_cfg = Config(
            SECRET_KEY="a" * 64,
            JWT_SECRET_KEY="b" * 64,
            FLASK_ENV="production",
            DEBUG=True,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="key",
        )
        with self.assertRaises(ValueError):
            debug_cfg.validate()

    def test_secret_cipher_round_trip_and_integration_service(self):
        key = "x" * 64
        cipher = encrypt_secret("sk_live_secret_123", key)
        self.assertTrue(is_encrypted_secret(cipher))
        self.assertNotIn("sk_live_secret_123", cipher)
        self.assertEqual(decrypt_secret(cipher, key), "sk_live_secret_123")
        self.assertEqual(mask_settings({"api_key": cipher})["api_key"], "****")

        cfg = Config(
            SECRET_KEY="a" * 64,
            INTEGRATION_ENCRYPTION_KEY=key,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="key",
        )
        repo = _FakeIntegrationRepo()
        svc = IntegrationConfigService(repo, cfg)
        stored = svc.encrypt_settings({"host": "smtp.example.com", "password": "smtp-password-1"})
        self.assertTrue(is_encrypted_secret(stored["password"]))
        repo.upsert(IntegrationKey.SMTP, settings=stored, is_active=True, updated_by=None)
        resolved = svc.get_smtp_config()
        self.assertEqual(resolved["password"], "smtp-password-1")

    def test_rate_limiter_enforces_limit(self):
        limiter = AuthRateLimiter(max_attempts=2, window_seconds=60)
        limiter.check("login", "tester@viabiliza.africa")
        limiter.check("login", "tester@viabiliza.africa")
        with self.assertRaises(ValidationError):
            limiter.check("login", "tester@viabiliza.africa")

    def test_signup_otp_does_not_leak_dev_otp_in_production(self):
        cfg = Config(
            SECRET_KEY="a" * 64,
            JWT_SECRET_KEY="b" * 64,
            FLASK_ENV="production",
            DEBUG=False,
            REGISTRATION_MODE="open",
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="key",
        )
        fake_users = _FakeUserRepo([])
        fake_logs = SimpleNamespace(create=lambda **_kw: None)
        fake_hasher = SimpleNamespace(hash=lambda pw: f"hashed:{pw}")
        fake_tokens = SimpleNamespace(hash_token=lambda tok: f"hash:{tok}")
        fake_email = SimpleNamespace(send_signup_otp=lambda *_a: False)
        fake_policy = SimpleNamespace(validate_terms=lambda **_kw: None, decide_new_user=lambda _e: "open")
        limiter = AuthRateLimiter(max_attempts=5, window_seconds=60)

        uc = RequestSignupOtpUseCase(
            fake_users,
            fake_logs,
            fake_hasher,
            fake_tokens,
            fake_email,
            fake_policy,
            limiter,
            cfg,
        )
        with self.assertRaises(ValidationError):
            uc.execute(
                SignupOtpRequestInput(
                    email="novo@viabiliza.africa",
                    password="Password123!",
                    full_name="Novo Utilizador",
                    terms_accepted=True,
                )
            )

    def test_production_cors_excludes_localhost_and_uses_official_domain(self):
        import os

        with patch.dict(
            os.environ,
            {
                "FLASK_ENV": "production",
                "CORS_ORIGINS": "https://app.viabiliza-africa.com",
                "FRONTEND_BASE_URL": "auto",
                "VERCEL": "1",
            },
            clear=False,
        ):
            cfg = Config(
                SECRET_KEY="a" * 64,
                JWT_SECRET_KEY="b" * 64,
                FLASK_ENV="production",
                DEBUG=False,
                SUPABASE_URL="https://example.supabase.co",
                SUPABASE_SERVICE_ROLE_KEY="key",
            )
        self.assertEqual(cfg.FRONTEND_BASE_URL, "https://www.viabiliza-africa.com")
        self.assertNotIn("http://localhost:3000", cfg.CORS_ORIGINS)
        self.assertNotIn("http://127.0.0.1:3000", cfg.CORS_ORIGINS)
        self.assertIn("https://www.viabiliza-africa.com", cfg.CORS_ORIGINS)
        self.assertIn("https://app.viabiliza-africa.com", cfg.CORS_ORIGINS)

    def test_proforma_reportlab_fallback_renders_structured_pdf(self):
        import io
        from pypdf import PdfReader
        from app.application.services.proforma_generator_service import ProformaGeneratorService
        from app.application.use_cases.projects.generate_proforma_invoice import GenerateProformaInvoiceUseCase

        uc = GenerateProformaInvoiceUseCase(ProformaGeneratorService())
        proforma = uc.execute(
            sector="agricultura",
            target_budget=50_000_000,
            client_name="Agro Teste Lda",
            client_tax_id="5400112233",
        )
        with patch("app.application.use_cases.projects.generate_proforma_invoice.html_to_pdf", side_effect=RuntimeError("no chrome")):
            pdf_struct = uc.render_pdf(proforma["html"], proforma_data=proforma)
            pdf_html_only = uc.render_pdf(proforma["html"])

        for pdf_bytes in (pdf_struct, pdf_html_only):
            self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
            text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(pdf_bytes)).pages)
            self.assertIn("FACTURA", text.upper())
            self.assertIn("Agro Teste Lda", text)
            self.assertIn("TOTAL GERAL", text.upper())

    def test_budget_number_uses_max_sequence_and_retries_unique_collision(self):
        from datetime import datetime, timezone
        from decimal import Decimal
        from uuid import uuid4
        from app.infrastructure.supabase.budget_repository import SupabaseBudgetRepository

        year = datetime.now(timezone.utc).year
        existing_rows = [
            {"budget_number": f"ORC-{year}-0001"},
            {"budget_number": f"ORC-{year}-0010"},
            {"budget_number": f"ORC-{year}-0002"},
        ]
        attempts = {"count": 0}

        class _Query:
            def __init__(self, table_name: str):
                self._table = table_name
                self._payload = None
                self._is_insert = False

            def select(self, *_a):
                return self

            def like(self, *_a):
                return self

            def limit(self, *_a):
                return self

            def insert(self, payload):
                self._payload = payload
                self._is_insert = True
                return self

            def execute(self):
                if self._is_insert:
                    attempts["count"] += 1
                    if attempts["count"] == 1:
                        raise Exception('duplicate key value violates unique constraint "budgets_budget_number_key"')
                    row = {
                        "id": str(uuid4()),
                        "project_id": self._payload["project_id"],
                        "budget_number": self._payload["budget_number"],
                        "title": self._payload["title"],
                        "total_amount": self._payload["total_amount"],
                        "currency": self._payload["currency"],
                        "verification_hash": self._payload["verification_hash"],
                        "qr_code_data": self._payload["qr_code_data"],
                        "qr_code_image": self._payload["qr_code_image"],
                        "status": "draft",
                        "created_by": self._payload["created_by"],
                        "approved_by": None,
                        "approved_at": None,
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    }
                    return SimpleNamespace(data=[row])
                return SimpleNamespace(data=existing_rows)

        repo = SupabaseBudgetRepository(SimpleNamespace(table=lambda name: _Query(name)))
        nxt = repo.next_budget_number()
        self.assertEqual(nxt, f"ORC-{year}-0011")

        created = repo.create_budget(
            project_id=uuid4(),
            budget_number=nxt,
            title=f"Orçamento {nxt}",
            total_amount=Decimal("1000.00"),
            currency="AOA",
            verification_hash="h" * 64,
            qr_code_data="https://app.viabiliza-africa.com/verify/budget/h",
            qr_code_image="",
            created_by=uuid4(),
            items=[],
        )
        self.assertEqual(attempts["count"], 2)
        self.assertEqual(created.budget_number, f"ORC-{year}-0011")
