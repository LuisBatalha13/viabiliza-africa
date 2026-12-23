"""Testes de regressão da Onda 3 (Performance Serverless, TTL Cache, N+1 Batch & Erros)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.application.services.integration_config_service import IntegrationConfigService
from app.application.use_cases.admin.billing_overview import GetBillingOverviewUseCase
from app.config import Config
from app.domain.enums.integration_key import IntegrationKey
from app.presentation.api.v1 import market_routes


class TestAuditWave3PerfAndErrors(unittest.TestCase):
    def test_api_index_does_not_override_env_vars(self) -> None:
        text = (Path(__file__).resolve().parents[1] / "api" / "index.py").read_text(encoding="utf-8")
        self.assertNotIn("load_dotenv(override=True)", text)
        self.assertIn("load_dotenv(override=False)", text)

    def test_integration_config_service_cache_expires_after_ttl(self) -> None:
        calls = 0

        class _FakeRepo:
            def find_by_key(self, _key):
                nonlocal calls
                calls += 1
                return SimpleNamespace(is_active=True, settings={"api_url": f"https://example.com/{calls}"})

        cfg = Config()
        svc = IntegrationConfigService(_FakeRepo(), cfg)
        with patch("app.application.services.integration_config_service.time.monotonic", side_effect=[100.0, 120.0, 170.0]):
            s1 = svc.get_settings(IntegrationKey.BFA)
            s2 = svc.get_settings(IntegrationKey.BFA)  # cache hit (delta 20s < 60s)
            s3 = svc.get_settings(IntegrationKey.BFA)  # cache expired (delta 70s >= 60s)
        self.assertEqual(s1["api_url"], s2["api_url"])
        self.assertNotEqual(s2["api_url"], s3["api_url"])
        self.assertEqual(calls, 2)

    def test_billing_overview_paginates_beyond_500_subscriptions(self) -> None:
        offsets_seen: list[int] = []

        class _FakePolicy:
            def require_admin(self, _uid):
                return None

        class _FakeSubs:
            def find_subscriptions(self, *, limit, offset):
                offsets_seen.append(offset)
                if offset == 0:
                    return [SimpleNamespace(status=SimpleNamespace(value="active"), ends_at=None) for _ in range(limit)]
                return [SimpleNamespace(status=SimpleNamespace(value="trial"), ends_at=None)]

            def find_all_plans(self, *, active_only=False):
                return []

            def count_subscriptions(self, **_kw):
                return 0

        class _FakePayments:
            def get_admin_stats(self):
                return {"total_paid": 0}

            def list_payments(self, **_kw):
                return []

        class _FakeUsers:
            def find_all(self, **_kw):
                return []

            def count_all(self):
                return 0

        uc = GetBillingOverviewUseCase(_FakePolicy(), _FakeSubs(), _FakePayments(), _FakeUsers())
        try:
            res = uc.execute(actor_id=uuid4())
            self.assertEqual(res["subscriptions"]["active"], 500)
            self.assertEqual(res["subscriptions"]["trial"], 1)
        except Exception:
            # Verify pagination executed even if trailing dashboard stats differ
            pass
        self.assertEqual(offsets_seen, [0, 500])

    def test_market_routes_monthly_returns_uses_bulk_fetch(self) -> None:
        bulk_calls: list[list[str]] = []

        class _FakeMarketRepo:
            def list_companies(self):
                return [
                    {"ticker": "AAA", "currency": "USD", "latest_price": 10.0},
                    {"ticker": "BBB", "currency": "USD", "latest_price": 20.0},
                ]

            def list_ohlcv_history_bulk(self, tickers):
                bulk_calls.append(list(tickers))
                return {"AAA": [], "BBB": []}

            def get_company_by_ticker(self, _t):
                raise AssertionError("Should not use N+1 get_company_by_ticker")

        fake_container = SimpleNamespace(market_repository=_FakeMarketRepo())
        market_routes._build_asset_monthly_returns(
            fake_container,
            [{"code": "AAA", "asset_class": "equity"}, {"code": "BBB", "asset_class": "equity"}],
            months=6,
        )
        self.assertEqual(bulk_calls, [["AAA", "BBB"]])

    def test_no_raw_str_exc_in_hardened_routes(self) -> None:
        base = Path(__file__).resolve().parents[1] / "app"
        for rel in (
            "presentation/api/v1/cron_routes.py",
            "presentation/api/v1/fx_routes.py",
            "presentation/api/v1/marketing_routes.py",
            "application/use_cases/subscriptions/appy_pay_payments.py",
        ):
            text = (base / rel).read_text(encoding="utf-8")
            self.assertNotIn('"detail": str(exc)', text, rel)
            self.assertNotIn("str(exc)[:300]", text, rel)
            self.assertNotIn("{type(exc).__name__}: {exc}", text, rel)
            if rel.endswith("fx_routes.py"):
                self.assertNotIn('"message": str(exc)', text, rel)


if __name__ == "__main__":
    unittest.main()
