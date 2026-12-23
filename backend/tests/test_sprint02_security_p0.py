"""Testes de regressão do Sprint 02 (VFTA 2027) — Segurança P0, HTTP 500 & SSE."""

from datetime import datetime, timezone
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from werkzeug.middleware.proxy_fix import ProxyFix

from app import create_app
from app.application.dto.auth_dto import PasswordRecoveryInput
from app.application.interfaces.token_service import TokenPayload
from app.application.use_cases.auth.get_registration_status import GetRegistrationStatusUseCase
from app.application.use_cases.auth.recover_password import RecoverPasswordUseCase
from app.application.use_cases.markets.aeo_use_cases import CreateAeoAlertUseCase
from app.config import Config
from app.domain.entities.user import User
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthorizationError
from app.infrastructure.auth.auth_rate_limiter import AuthRateLimiter
from app.infrastructure.security.jwt_token_service import JwtTokenService
from app.infrastructure.supabase.summit_repository import SupabaseSummitRepository


class _DummyTable:
    def select(self, *_a, **_kw):
        return self

    def eq(self, *_a, **_kw):
        return self

    def limit(self, *_a, **_kw):
        return self

    def execute(self):
        return SimpleNamespace(data=[])


class _DummySupabase:
    def table(self, _name: str):
        return _DummyTable()


def _make_user(role: UserRole = UserRole.USER, is_active: bool = True, email: str = "u@test.ao") -> User:
    now = datetime.now(timezone.utc)
    return User(
        id=uuid4(),
        email=email,
        password_hash="hash",
        full_name="Test User",
        role=role,
        is_active=is_active,
        created_at=now,
        updated_at=now,
    )


class TestSprint02SecurityAndStability(unittest.TestCase):
    def _build_app(self, env: str = "testing"):
        cfg = Config(
            SECRET_KEY="a" * 64,
            JWT_SECRET_KEY="b" * 64,
            INTEGRATION_ENCRYPTION_KEY="c" * 64,
            FLASK_ENV=env,
            DEBUG=False,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="test-service-role-key",
        )
        with patch("app.di.container.create_supabase_client", return_value=_DummySupabase()):
            app = create_app(cfg)
        return app, cfg

    def _auth_header(self, cfg: Config, user: User) -> dict[str, str]:
        token = JwtTokenService(cfg).create_access_token(
            TokenPayload(user_id=user.id, email=user.email, role=user.role.value)
        )
        return {"Authorization": f"Bearer {token}"}

    def test_vsw01_admin_users_bad_limit_returns_400(self):
        app, cfg = self._build_app()
        admin = _make_user(UserRole.ADMIN, email="admin@test.ao")
        with patch.object(app.extensions["container"].user_repository, "find_by_id", return_value=admin):
            res = app.test_client().get("/api/v1/admin/users?limit=abc", headers=self._auth_header(cfg, admin))
        self.assertEqual(res.status_code, 400)

    def test_vsw02_chat_stream_bad_after_id_returns_400(self):
        app, cfg = self._build_app()
        user = _make_user(UserRole.USER)
        with patch.object(app.extensions["container"].user_repository, "find_by_id", return_value=user):
            res = app.test_client().get(
                f"/api/v1/projects/{uuid4()}/chat/stream?after_id=not-a-uuid",
                headers=self._auth_header(cfg, user),
            )
        self.assertEqual(res.status_code, 400)

    def test_vperf01_chat_stream_caps_polling_window(self):
        app, cfg = self._build_app()
        user = _make_user(UserRole.USER)
        polls = {"n": 0}

        def _fake_poll(**_kw):
            polls["n"] += 1
            return {"messages": []}

        container = app.extensions["container"]
        with (
            patch.object(container.user_repository, "find_by_id", return_value=user),
            patch.object(container.poll_chat_use_case, "execute", side_effect=_fake_poll),
            patch("app.presentation.api.v1.notification_routes.time.sleep", return_value=None),
        ):
            res = app.test_client().get(
                f"/api/v1/projects/{uuid4()}/chat/stream",
                headers=self._auth_header(cfg, user),
            )
            _ = res.get_data()
        self.assertEqual(res.status_code, 200)
        self.assertLessEqual(polls["n"], 5)

    def test_vsw03_vsec24_telemetry_validation_and_rate_limit(self):
        app, _ = self._build_app()
        client = app.test_client()
        self.assertEqual(
            client.post("/api/v1/telemetry/client-error", json={"message": "err", "http_status": "abc"}).status_code,
            400,
        )
        self.assertEqual(
            client.post("/api/v1/telemetry/client-error", json={"message": "err", "http_status": 999}).status_code,
            400,
        )
        container = app.extensions["container"]
        container.auth_rate_limiter = AuthRateLimiter(max_attempts=1, window_seconds=60)
        with patch.object(container.error_telemetry_repository, "record_event", return_value=None):
            r1 = client.post("/api/v1/telemetry/client-error", json={"message": "first", "http_status": 500})
            r2 = client.post("/api/v1/telemetry/client-error", json={"message": "second", "http_status": 500})
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r2.status_code, 429)

    def test_vsec08_recover_password_generic_response(self):
        cfg = Config(SECRET_KEY="a" * 64, JWT_SECRET_KEY="b" * 64, FLASK_ENV="testing")
        inactive = _make_user(is_active=False, email="inactive@test.ao")
        active = _make_user(is_active=True, email="active@test.ao")
        users = {"inactive@test.ao": inactive, "active@test.ao": active}
        uc = RecoverPasswordUseCase(
            user_repository=SimpleNamespace(find_by_email=lambda e: users.get(e), save_password_reset_token=lambda *_a: None),
            access_log_repository=SimpleNamespace(create=lambda **_kw: None),
            token_service=SimpleNamespace(hash_token=lambda t: t),
            email_service=SimpleNamespace(send_password_reset=lambda *_a: True),
            config=cfg,
        )
        r_missing = uc.execute(PasswordRecoveryInput(email="nobody@test.ao"))
        r_inactive = uc.execute(PasswordRecoveryInput(email="inactive@test.ao"))
        r_active = uc.execute(PasswordRecoveryInput(email="active@test.ao"))
        self.assertEqual(r_missing, r_inactive)
        self.assertEqual(r_inactive, r_active)

    def test_vsec09_registration_status_no_role_or_unknown_enum(self):
        inactive = _make_user(is_active=False, email="pend@test.ao")
        active = _make_user(role=UserRole.ADMIN, is_active=True, email="act@test.ao")
        users = {"pend@test.ao": inactive, "act@test.ao": active}
        uc = GetRegistrationStatusUseCase(
            user_repository=SimpleNamespace(find_by_email=lambda e: users.get(e)),
            rate_limiter=AuthRateLimiter(max_attempts=20, window_seconds=60),
        )
        r_miss = uc.execute(email="miss@test.ao")
        r_pend = uc.execute(email="pend@test.ao")
        r_act = uc.execute(email="act@test.ao")
        self.assertEqual(r_miss, r_pend)
        self.assertNotIn("role", r_act)
        self.assertEqual(r_act, {"status": "active", "can_sign_in": True})

    def test_vsec10_reset_ttl_default_is_1_hour(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PASSWORD_RESET_TOKEN_EXPIRES_HOURS", None)
            self.assertEqual(Config().PASSWORD_RESET_TOKEN_EXPIRES_HOURS, 1)

    def test_vsec11_proxy_fix_enabled_on_hosted_runtime(self):
        cfg = Config(
            SECRET_KEY="a" * 64,
            JWT_SECRET_KEY="b" * 64,
            INTEGRATION_ENCRYPTION_KEY="c" * 64,
            FLASK_ENV="production",
            DEBUG=False,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="test-key",
        )
        with (
            patch.dict(os.environ, {"RENDER": "true"}, clear=False),
            patch("app.di.container.create_supabase_client", return_value=_DummySupabase()),
        ):
            app = create_app(cfg)
        self.assertIsInstance(app.wsgi_app, ProxyFix)

    def test_vsec13_summit_staff_min_password_12_chars(self):
        app, cfg = self._build_app()
        admin = _make_user(UserRole.ADMIN, email="admin@test.ao")
        with patch.object(app.extensions["container"].user_repository, "find_by_id", return_value=admin):
            res = app.test_client().post(
                "/api/v1/summit/team",
                headers=self._auth_header(cfg, admin),
                json={"email": "staff@test.ao", "full_name": "Staff Member", "password": "short123"},
            )
        self.assertEqual(res.status_code, 400)

    def test_vsec14_summit_public_register_blocks_complimentary_pass(self):
        repo = SupabaseSummitRepository(_DummySupabase())
        with self.assertRaises(ValueError):
            repo.create_registration({"full_name": "Attacker", "email": "a@b.ao", "pass_type": "speaker_vip"})

        app, _ = self._build_app()
        res = app.test_client().post(
            "/api/v1/summit/public/register",
            json={"full_name": "Attacker", "email": "a@b.ao", "pass_type": "institutional_complimentary"},
        )
        self.assertEqual(res.status_code, 400)

    def test_vsec15_markets_paywall_caps_public_and_blocks_free_deep_history(self):
        app, cfg = self._build_app()
        container = app.extensions["container"]
        fake_company = {"ticker": "BAIAAAAA", "currency": "AOA", "latest_price": 90000.0, "exchange_code": "BODIVA"}
        with (
            patch.object(container.market_repository, "list_companies", return_value=[fake_company]),
            patch.object(container.market_repository, "list_sovereign_yields", return_value=[]),
            patch.object(container.market_repository, "get_company_by_ticker", return_value=fake_company),
            patch.object(container.market_repository, "list_ohlcv_history", return_value=[]),
        ):
            pub_res = app.test_client().get("/api/v1/public/markets/indices?horizon=MAX_IPO")
            self.assertEqual(pub_res.status_code, 200)
            pub_json = pub_res.get_json()
            self.assertEqual(pub_json["horizon"], "60S")
            self.assertTrue(pub_json["preview_only"])

            free_user = _make_user(UserRole.USER, email="free@test.ao")
            with (
                patch.object(container.user_repository, "find_by_id", return_value=free_user),
                patch.object(
                    container.subscription_service,
                    "get_user_plan",
                    return_value=SimpleNamespace(code="free", features={}),
                ),
            ):
                priv_idx = app.test_client().get(
                    "/api/v1/markets/indices?horizon=MAX_IPO",
                    headers=self._auth_header(cfg, free_user),
                )
                priv_ohlc = app.test_client().get(
                    "/api/v1/markets/companies/BAIAAAAA/ohlcv?horizon=MAX_IPO",
                    headers=self._auth_header(cfg, free_user),
                )
            self.assertEqual(priv_idx.status_code, 403)
            self.assertEqual(priv_ohlc.status_code, 403)

    def test_vsec16_aeo_alerts_admin_only(self):
        uc = CreateAeoAlertUseCase(SimpleNamespace(create_alert=lambda p: p))
        for role in (UserRole.USER, UserRole.FINANCIAL, UserRole.BANK):
            with self.assertRaises(AuthorizationError):
                uc.execute(user=_make_user(role), payload={"title_pt": "T", "summary_pt": "S"})
        out = uc.execute(user=_make_user(UserRole.ADMIN), payload={"title_pt": "T", "summary_pt": "S"})
        self.assertEqual(out["title_pt"], "T")


if __name__ == "__main__":
    unittest.main()
