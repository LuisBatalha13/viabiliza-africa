"""Testes da Prioridade 1 VFTA — 8 rotas upload, RPCs atómicos 073 & vfta_meta."""

from pathlib import Path
import re
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.auth.auth_rate_limiter import AuthRateLimiter
from app.infrastructure.financial.viability_calculator import ViabilityCalculator


class TestVftaPriority1UploadsRpcsMeta(unittest.TestCase):
    def test_zero_unbounded_file_reads_in_api_v1_routes(self):
        routes_dir = Path(__file__).resolve().parents[1] / "app" / "presentation" / "api" / "v1"
        offenders: list[str] = []
        for py in sorted(routes_dir.glob("*.py")):
            text = py.read_text(encoding="utf-8")
            for idx, line in enumerate(text.splitlines(), start=1):
                if re.search(r"\b(file|f|up|request\.files\[[^\]]+\])\.read\(\)", line):
                    offenders.append(f"{py.name}:{idx}: {line.strip()}")
        self.assertEqual(offenders, [], f"Uploads sem read_upload_bounded: {offenders}")

    def test_migration_073_defines_all_3_atomic_rpcs_with_locks_and_grants(self):
        sql_path = (
            Path(__file__).resolve().parents[1]
            / "migrations"
            / "supabase"
            / "073_vfta_atomic_rpcs.sql"
        )
        self.assertTrue(sql_path.exists())
        sql = sql_path.read_text(encoding="utf-8")
        for token in (
            "public.check_and_increment_rate_limit",
            "public.record_connect_api_key_usage_atomic",
            "public.increment_signup_otp_attempts_atomic",
            "FOR UPDATE",
            "SECURITY DEFINER",
            "SET search_path = public",
            "FROM PUBLIC, anon, authenticated",
            "TO service_role",
        ):
            self.assertIn(token, sql, token)

    def test_auth_rate_limiter_uses_atomic_rpc_when_available(self):
        called = {}

        class _FakeRpcExec:
            def __init__(self, allowed: bool):
                self._allowed = allowed

            def execute(self):
                return SimpleNamespace(data=[{"allowed": self._allowed, "current_count": 1}])

        class _FakeClient:
            def __init__(self, allowed: bool):
                self._allowed = allowed

            def rpc(self, name, params):
                called["name"] = name
                called["params"] = params
                return _FakeRpcExec(self._allowed)

        lim_ok = AuthRateLimiter(max_attempts=5, window_seconds=60, supabase_client=_FakeClient(True))
        lim_ok.check("login", "a@b.ao")
        self.assertEqual(called["name"], "check_and_increment_rate_limit")

        lim_block = AuthRateLimiter(max_attempts=5, window_seconds=60, supabase_client=_FakeClient(False))
        with self.assertRaises(ValidationError):
            lim_block.check("login", "a@b.ao")

    def test_viability_calculator_stamps_vfta_meta(self):
        calc = ViabilityCalculator()
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "100000",
                "opex_annual": "40000",
                "discount_rate": "12",
                "debt_ratio": "0",
                "depreciation_years": 5,
            }
        )
        cf = calc.build_cash_flows(assump, 5, 100000.0)
        res = calc.calculate_indicators(assump, cf, 100000.0, 5)
        meta = res.summary.get("vfta_meta")
        self.assertIsNotNone(meta)
        self.assertEqual(meta["norm"], "VFTA-FIN-001")
        self.assertEqual(meta["formula_versions"]["irr"], "2.0.0")
        self.assertEqual(meta["validation_status"], "validated")

    def test_markets_indices_stamps_vfta_meta(self):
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
        dummy_sb = SimpleNamespace(table=lambda _n: SimpleNamespace(select=lambda *_a, **_k: SimpleNamespace(eq=lambda *_a, **_k: SimpleNamespace(limit=lambda *_a, **_k: SimpleNamespace(execute=lambda: SimpleNamespace(data=[]))))))
        with patch("app.di.container.create_supabase_client", return_value=dummy_sb):
            app = create_app(cfg)
        container = app.extensions["container"]
        with (
            patch.object(container.market_repository, "list_companies", return_value=[{"ticker": "BAIAAAAA", "currency": "AOA", "latest_price": 90000.0, "exchange_code": "BODIVA"}]),
            patch.object(container.market_repository, "list_sovereign_yields", return_value=[]),
        ):
            r = app.test_client().get("/api/v1/public/markets/indices")
        self.assertEqual(r.status_code, 200)
        meta = r.get_json().get("vfta_meta")
        self.assertIsNotNone(meta)
        self.assertEqual(meta["document_code"], "VAB-MKT-METH-iVAB-2026.2")
        self.assertEqual(meta["methodology_version"], "VFTA-iVAB-2.0.0")


if __name__ == "__main__":
    unittest.main()
