"""Testes dos RPCs atómicos corrigidos (migração 074) e separação rf_eur_pct (VFTA-FIN-001)."""

from pathlib import Path
from types import SimpleNamespace
import unittest
from uuid import uuid4

from app.domain.catalog.country_packs import (
    DEFAULT_RF_EUR_PCT,
    DEFAULT_RF_USD_PCT,
    compute_capm_wacc,
    get_country_pack,
)
from app.infrastructure.financial.ipo_valuation_engine import _compute_wacc_capm
from app.infrastructure.supabase.connect_cost_repository import SupabaseConnectCostRepository
from app.infrastructure.supabase.user_repository import SupabaseUserRepository


class _ExecResult:
    def __init__(self, data):
        self.data = data


class _ExecSpy:
    def __init__(self, fn):
        self._fn = fn

    def execute(self):
        return self._fn()


class TestMigration074AndAtomicRpcs(unittest.TestCase):
    def test_migration_074_uses_real_table_and_column_names(self):
        sql_path = (
            Path(__file__).resolve().parents[1]
            / "migrations"
            / "supabase"
            / "074_fix_atomic_rpc_columns.sql"
        )
        self.assertTrue(sql_path.exists())
        sql = sql_path.read_text(encoding="utf-8")
        for token in (
            "DROP FUNCTION IF EXISTS public.record_connect_api_key_usage_atomic(TEXT, VARCHAR);",
            "requests_count",
            "DROP FUNCTION IF EXISTS public.increment_signup_otp_attempts_atomic(TEXT);",
            "public.email_otp_codes",
            "consumed_at IS NULL",
            "p_otp_id UUID",
            "FOR UPDATE",
            "SECURITY DEFINER",
            "SET search_path = public",
            "FROM PUBLIC, anon, authenticated",
            "TO service_role",
        ):
            self.assertIn(token, sql, token)
        self.assertNotIn("SET usage_count", sql)
        self.assertNotIn("UPDATE public.signup_otp_codes", sql)

    def test_connect_repo_uses_atomic_rpc_for_ok_exceeded_and_missing(self):
        calls: list[tuple[str, dict]] = []

        def _make_client(return_data):
            class _FakeClient:
                def rpc(self, name, params):
                    calls.append((name, params))
                    return _ExecSpy(lambda: _ExecResult(return_data))

                def table(self, _name):
                    raise AssertionError("Tabela não devia ser usada quando RPC respondeu.")

            return _FakeClient()

        # Caso 1: dentro da quota
        ok_row = {
            "id": str(uuid4()),
            "owner_id": str(uuid4()),
            "key_name": "ERP Prod",
            "key_prefix": "vbz_1234",
            "scopes": ["prices:read"],
            "monthly_quota": 100,
            "requests_count": 7,
            "quota_period_ym": "2026-12",
            "quota_exceeded": False,
        }
        res_ok = SupabaseConnectCostRepository(_make_client([ok_row])).record_api_key_usage(key_hash="abc")
        self.assertEqual(calls[-1][0], "record_connect_api_key_usage_atomic")
        self.assertEqual(calls[-1][1]["p_key_hash"], "abc")
        self.assertFalse(res_ok["quota_exceeded"])
        self.assertEqual(res_ok["requests_count"], 7)

        # Caso 2: quota excedida
        over_row = {**ok_row, "requests_count": 100, "quota_exceeded": True}
        res_over = SupabaseConnectCostRepository(_make_client([over_row])).record_api_key_usage(key_hash="abc")
        self.assertTrue(res_over["quota_exceeded"])
        self.assertEqual(res_over["requests_count"], 100)

        # Caso 3: chave inexistente/inactiva
        res_none = SupabaseConnectCostRepository(_make_client([])).record_api_key_usage(key_hash="missing")
        self.assertIsNone(res_none)

    def test_connect_repo_falls_back_to_table_when_rpc_unavailable(self):
        updated_payload: dict = {}

        class _Query:
            def __init__(self):
                self._mode = "select"

            def select(self, *_a):
                self._mode = "select"
                return self

            def update(self, payload):
                self._mode = "update"
                updated_payload.update(payload)
                return self

            def eq(self, *_a):
                return self

            def limit(self, *_a):
                return self

            def execute(self):
                if self._mode == "update":
                    return _ExecResult([updated_payload])
                return _ExecResult(
                    [
                        {
                            "id": "k1",
                            "owner_id": "u1",
                            "key_name": "Fallback Key",
                            "key_prefix": "vbz_fb",
                            "scopes": ["prices:read"],
                            "requests_count": 2,
                            "monthly_quota": 10,
                            "quota_period_ym": None,
                            "is_active": True,
                        }
                    ]
                )

        class _FakeClient:
            def rpc(self, _name, _params):
                raise RuntimeError("column usage_count does not exist")

            def table(self, _name):
                return _Query()

        out = SupabaseConnectCostRepository(_FakeClient()).record_api_key_usage(key_hash="fb")
        self.assertIsNotNone(out)
        self.assertFalse(out["quota_exceeded"])
        self.assertEqual(out["requests_count"], 3)
        self.assertEqual(updated_payload["requests_count"], 3)

    def test_user_repo_increment_otp_uses_atomic_rpc_and_fallback(self):
        otp_id = uuid4()
        called: dict = {}

        class _RpcScalarClient:
            def rpc(self, name, params):
                called["name"] = name
                called["params"] = params
                return _ExecSpy(lambda: _ExecResult(4))

            def table(self, _name):
                raise AssertionError("Tabela não devia ser usada quando RPC respondeu.")

        attempts = SupabaseUserRepository(_RpcScalarClient()).increment_signup_otp_attempts(otp_id)
        self.assertEqual(attempts, 4)
        self.assertEqual(called["name"], "increment_signup_otp_attempts_atomic")
        self.assertEqual(called["params"], {"p_otp_id": str(otp_id)})

        class _RpcDictListClient:
            def rpc(self, _name, _params):
                return _ExecSpy(lambda: _ExecResult([{"increment_signup_otp_attempts_atomic": 5}]))

        self.assertEqual(
            SupabaseUserRepository(_RpcDictListClient()).increment_signup_otp_attempts(otp_id),
            5,
        )

        # Fallback quando RPC falha
        updated: dict = {}

        class _OtpQuery:
            def __init__(self):
                self._mode = "select"

            def select(self, *_a):
                self._mode = "select"
                return self

            def update(self, payload):
                self._mode = "update"
                updated.update(payload)
                return self

            def eq(self, *_a):
                return self

            def limit(self, *_a):
                return self

            def execute(self):
                if self._mode == "update":
                    return _ExecResult([updated])
                return _ExecResult([{"attempts": 2}])

        class _FallbackClient:
            def rpc(self, _name, _params):
                raise RuntimeError("function does not exist")

            def table(self, _name):
                return _OtpQuery()

        self.assertEqual(
            SupabaseUserRepository(_FallbackClient()).increment_signup_otp_attempts(otp_id),
            3,
        )
        self.assertEqual(updated["attempts"], 3)


class TestRfEurSeparation(unittest.TestCase):
    def test_country_pack_and_capm_wacc_separate_eur_from_usd_and_local(self):
        pack = get_country_pack("AO")
        self.assertEqual(pack["rf_usd_pct"], DEFAULT_RF_USD_PCT)
        self.assertEqual(pack["rf_eur_pct"], DEFAULT_RF_EUR_PCT)

        w_eur = compute_capm_wacc(
            country_code="AO",
            currency="EUR",
            debt_ratio_pct=20.0,
            interest_rate_pct=11.0,
            tax_rate_pct=25.0,
        )
        w_usd = compute_capm_wacc(
            country_code="AO",
            currency="USD",
            debt_ratio_pct=20.0,
            interest_rate_pct=11.0,
            tax_rate_pct=25.0,
        )
        w_aoa = compute_capm_wacc(
            country_code="AO",
            currency="AOA",
            debt_ratio_pct=20.0,
            interest_rate_pct=19.5,
            tax_rate_pct=25.0,
        )

        self.assertEqual(w_eur["rf_pct"], DEFAULT_RF_EUR_PCT)
        self.assertIn("EUR 10Y Bund", w_eur["rf_basis"])
        self.assertEqual(w_eur["crp_pct"], 6.80)
        self.assertEqual(w_eur["sovereign_10y_yield_pct"], DEFAULT_RF_EUR_PCT)

        self.assertEqual(w_usd["rf_pct"], DEFAULT_RF_USD_PCT)
        self.assertIn("USD 10Y Treasury", w_usd["rf_basis"])
        self.assertEqual(w_usd["crp_pct"], 6.80)
        self.assertLess(w_eur["ke_pct"], w_usd["ke_pct"])

        self.assertEqual(w_aoa["rf_pct"], 16.50)
        self.assertEqual(w_aoa["crp_pct"], 0.0)
        self.assertIn("10Y Sovereign AOA", w_aoa["rf_basis"])

    def test_ipo_wacc_delegates_eur_and_usd_separately(self):
        ipo_eur = _compute_wacc_capm("AO", {}, debt_total=20.0, eq_approx=80.0, currency="EUR")
        ipo_usd = _compute_wacc_capm("AO", {}, debt_total=20.0, eq_approx=80.0, currency="USD")
        self.assertEqual(ipo_eur["risk_free_rate_pct"], DEFAULT_RF_EUR_PCT)
        self.assertEqual(ipo_usd["risk_free_rate_pct"], DEFAULT_RF_USD_PCT)
        self.assertLess(ipo_eur["cost_of_debt_pre_tax_pct"], ipo_usd["cost_of_debt_pre_tax_pct"])
        self.assertLess(ipo_eur["cost_of_equity_ke_pct"], ipo_usd["cost_of_equity_ke_pct"])


class TestVSec07DualModeRefreshCookie(unittest.TestCase):
    def _build_app(self):
        from unittest.mock import patch
        from app import create_app
        from app.config import Config

        cfg = Config(
            SECRET_KEY="a" * 64,
            JWT_SECRET_KEY="b" * 64,
            INTEGRATION_ENCRYPTION_KEY="c" * 64,
            FLASK_ENV="testing",
            DEBUG=False,
            SUPABASE_URL="https://example.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="key",
        )
        dummy_sb = SimpleNamespace(table=lambda _n: SimpleNamespace())
        with patch("app.di.container.create_supabase_client", return_value=dummy_sb):
            return create_app(cfg)

    def test_login_sets_httponly_cookie_and_refresh_enforces_csrf_for_cookie_only(self):
        from unittest.mock import patch

        app = self._build_app()
        container = app.extensions["container"]
        client = app.test_client()

        auth_payload = {
            "access_token": "acc-123",
            "refresh_token": "ref-456",
            "token_type": "bearer",
            "expires_in": 3600,
        }
        with patch.object(container.login_use_case, "execute", return_value=auth_payload):
            r = client.post(
                "/api/v1/auth/login",
                json={"email": "u@viabiliza.ao", "password": "Password123!"},
                headers={"X-Forwarded-Proto": "https"},
            )
        self.assertEqual(r.status_code, 200)
        set_cookie = r.headers.get("Set-Cookie", "")
        self.assertIn("va_refresh_token=ref-456", set_cookie)
        self.assertIn("HttpOnly", set_cookie)
        self.assertIn("Secure", set_cookie)
        self.assertIn("SameSite=Lax", set_cookie)
        self.assertIn("Path=/api/v1/auth", set_cookie)

        # Sem body e sem X-Requested-With / Origin -> bloqueado por CSRF (403)
        r_csrf = client.post(
            "/api/v1/auth/refresh",
            json={},
            headers={"Cookie": "va_refresh_token=ref-456"},
        )
        self.assertEqual(r_csrf.status_code, 403)
        self.assertEqual(r_csrf.get_json()["error"]["code"], "csrf_check_failed")

        # Cookie + X-Requested-With -> permitido e roda cookie
        with patch.object(container.refresh_token_use_case, "execute", return_value=auth_payload) as mock_exec:
            r_ok = client.post(
                "/api/v1/auth/refresh",
                json={},
                headers={
                    "Cookie": "va_refresh_token=ref-456",
                    "X-Requested-With": "viabiliza-web",
                },
            )
        self.assertEqual(r_ok.status_code, 200)
        self.assertEqual(mock_exec.call_args.args[0].refresh_token, "ref-456")

        # Cliente sem cookies e sem body -> 400 validation_error
        r_missing = app.test_client().post("/api/v1/auth/refresh", json={})
        self.assertEqual(r_missing.status_code, 400)


if __name__ == "__main__":
    unittest.main()
