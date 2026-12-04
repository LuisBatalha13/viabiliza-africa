"""Testes de P0 + P1: Quotas API, Matriz Comercial, SSoT Cost DB -> Ingestão, Sync Paralelo & Cron."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import os
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from flask import Flask, g

from app.application.services.plan_capabilities import build_plan_capabilities
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.connect.connect_cost_use_cases import ManageConnectApiKeysUseCase
from app.application.use_cases.ingestion.auto_ingestion import RunAutoIngestionUseCase
from app.application.use_cases.markets.aeo_use_cases import ExportAeoOutlookPdfUseCase
from app.domain.catalog.aeo_countries_seed import get_seed_aeo_countries
from app.domain.catalog.plan_commercial_pricing import BILLING_PERIOD_DAYS, PLAN_AOA_PRICING
from app.domain.catalog.plan_feature_matrix import commercial_feature_overrides
from app.domain.catalog.sector_item_catalog import CatalogItem
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError
from app.infrastructure.market_data.market_feed_adapter import sync_yahoo_delayed_quotes
from app.infrastructure.market_data.world_bank_adapter import sync_world_bank_indicators
from app.infrastructure.supabase.connect_cost_repository import SupabaseConnectCostRepository
from app.presentation.api.v1.cron_routes import cron_bp
from tests.test_connect_and_cost_db import _MemConnectCostRepo
from tests.test_ipo_valuation_module import _StubSubRepo


class _FakeTableChain:
    def __init__(self, storage: list[dict], op: str = "select") -> None:
        self._storage = storage
        self._op = op
        self._filters: list[tuple[str, object]] = []
        self._update_payload: dict | None = None

    def select(self, *_args):
        return self

    def insert(self, payload):
        self._op = "insert"
        self._update_payload = payload
        return self

    def update(self, payload):
        self._op = "update"
        self._update_payload = payload
        return self

    def eq(self, key, val):
        self._filters.append((key, val))
        return self

    def order(self, *_args, **_kwargs):
        return self

    def limit(self, *_args):
        return self

    def execute(self):
        matched = [
            row
            for row in self._storage
            if all(str(row.get(k)) == str(v) for k, v in self._filters)
        ]
        if self._op == "insert" and self._update_payload is not None:
            row = {"id": str(uuid4()), "created_at": datetime.now(timezone.utc).isoformat(), **self._update_payload}
            self._storage.append(row)
            return SimpleNamespace(data=[dict(row)])
        if self._op == "update" and self._update_payload is not None:
            for row in matched:
                row.update(self._update_payload)
            return SimpleNamespace(data=[dict(r) for r in matched])
        return SimpleNamespace(data=[dict(r) for r in matched])


class _FakeSupabaseClient:
    def __init__(self) -> None:
        self.tables: dict[str, list[dict]] = {SupabaseConnectCostRepository.KEYS_TABLE: []}

    def table(self, name: str):
        return _FakeTableChain(self.tables.setdefault(name, []))


class P0P1HardeningTests(unittest.TestCase):
    def test_plan_matrix_and_capabilities_alignment(self) -> None:
        self.assertEqual(commercial_feature_overrides("free")["api_monthly_quota"], 100)
        self.assertEqual(commercial_feature_overrides("starter")["max_api_keys"], 1)
        self.assertEqual(commercial_feature_overrides("business")["api_monthly_quota"], 5000)
        self.assertEqual(commercial_feature_overrides("business")["max_api_keys"], 5)
        self.assertEqual(commercial_feature_overrides("ipo_advisory")["api_monthly_quota"], 100000)
        self.assertEqual(commercial_feature_overrides("enterprise")["max_api_keys"], 25)

        free_plan = _StubSubRepo("free").find_plan_by_code("free")
        biz_plan = _StubSubRepo("business").find_plan_by_code("business")
        free_caps = build_plan_capabilities(free_plan)
        biz_caps = build_plan_capabilities(biz_plan)

        self.assertFalse(free_caps["markets_terminal"])
        self.assertFalse(free_caps["aeo_simulator_and_export"])
        self.assertEqual(free_caps["api_monthly_quota"], 100)
        self.assertEqual(free_caps["max_api_keys"], 1)

        self.assertTrue(biz_caps["aeo_simulator_and_export"])
        self.assertTrue(biz_caps["connect_standardizer_full"])
        self.assertEqual(biz_caps["api_monthly_quota"], 5000)

        # Even if DB features JSONB lacks P0.2 keys, commercial_feature_overrides fallback keeps plan capabilities accurate
        legacy_biz = SimpleNamespace(
            code="business",
            name="Business",
            max_projects=None,
            max_users=10,
            max_monte_carlo_iterations=25000,
            features={},
        )
        legacy_caps = build_plan_capabilities(legacy_biz)  # type: ignore[arg-type]
        self.assertEqual(legacy_caps["api_monthly_quota"], 5000)
        self.assertEqual(legacy_caps["max_api_keys"], 5)

        # Semiannual & Annual only + IPO Valuation 1.500.000 Kz/semestre
        self.assertEqual(set(BILLING_PERIOD_DAYS.keys()), {"semiannual", "yearly"})
        self.assertEqual(PLAN_AOA_PRICING["ipo_advisory"]["semiannual"]["fixed"], 1_500_000)
        self.assertEqual(PLAN_AOA_PRICING["ipo_advisory"]["yearly"]["fixed"], 2_600_000)

    def test_api_key_max_limit_quota_enforcement_and_rollover(self) -> None:
        fake_client = _FakeSupabaseClient()
        repo = SupabaseConnectCostRepository(fake_client)  # type: ignore[arg-type]
        sub_svc = SubscriptionService(_StubSubRepo("free"))
        uc = ManageConnectApiKeysUseCase(repo, sub_svc)
        user = SimpleNamespace(id=uuid4(), role=UserRole.USER, email="sme@ao.test")

        # Free plan allows max 1 active key and 100 monthly calls
        created = uc.create_key(user=user, key_name="ERP Primário")
        self.assertEqual(created["api_key"]["monthly_quota"], 100)
        with self.assertRaises(ValidationError):
            uc.create_key(user=user, key_name="Segunda Chave")

        # Force usage to 100 on the current YYYY-MM
        stored_row = fake_client.tables[SupabaseConnectCostRepository.KEYS_TABLE][0]
        stored_row["requests_count"] = 100
        stored_row["quota_period_ym"] = datetime.now(timezone.utc).strftime("%Y-%m")
        with self.assertRaises(ValidationError):
            uc.authenticate_key(created["plain_secret_once"])

        # Simulate month rollover -> counter resets to 0 and call succeeds cleanly (1)
        stored_row["quota_period_ym"] = "2025-01"
        ok_rec = uc.authenticate_key(created["plain_secret_once"])
        self.assertIsNotNone(ok_rec)
        self.assertEqual(ok_rec["requests_count"], 1)
        self.assertEqual(ok_rec["quota_period_ym"], datetime.now(timezone.utc).strftime("%Y-%m"))

    def test_export_aeo_outlook_pdf_plan_gating(self) -> None:
        seed_ao = next(c for c in get_seed_aeo_countries() if c["country_code"] == "AO")

        class _MiniAeoRepo:
            def get_country(self, code: str):
                return seed_ao

            def list_alerts(self, **_kwargs):
                return []

        free_user = SimpleNamespace(id=uuid4(), role=UserRole.USER, email="free@ao.test")
        admin_user = SimpleNamespace(id=uuid4(), role=UserRole.ADMIN, email="admin@ao.test")

        uc_free = ExportAeoOutlookPdfUseCase(_MiniAeoRepo(), SubscriptionService(_StubSubRepo("free")))  # type: ignore[arg-type]
        with self.assertRaises(ValidationError):
            uc_free.execute(country_code="AO", language="pt", user=free_user)

        # Admin always allowed
        pdf_bytes, fname = uc_free.execute(country_code="AO", language="pt", user=admin_user)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        self.assertEqual(fname, "AEO_Outlook_AO_pt.pdf")

        # Business plan allowed
        uc_biz = ExportAeoOutlookPdfUseCase(_MiniAeoRepo(), SubscriptionService(_StubSubRepo("business")))  # type: ignore[arg-type]
        pdf_biz, _ = uc_biz.execute(country_code="AO", language="pt", user=free_user)
        self.assertTrue(pdf_biz.startswith(b"%PDF"))

    def test_cost_db_ssot_bridge_for_auto_ingestion(self) -> None:
        mem_cost = _MemConnectCostRepo()
        ao_rows = mem_cost.list_prices(country_code="AO")
        self.assertGreater(len(ao_rows), 0)

        stub_orchestrator = MagicMock()
        stub_orchestrator.search.return_value = []

        uc = RunAutoIngestionUseCase(
            context_resolver=MagicMock(),
            catalog=MagicMock(),
            orchestrator=stub_orchestrator,
            scraping_repository=MagicMock(),
            cost_item_repository=MagicMock(),
            budget_repository=MagicMock(),
            audit_trail_repository=MagicMock(),
            hash_builder=MagicMock(),
            hash_service=MagicMock(),
            qr_service=MagicMock(),
            config=MagicMock(),
            subscription_service=None,
            connect_cost_repository=mem_cost,
        )

        item = CatalogItem(
            key="cimento_obra",
            description="Cimento Portland 50kg",
            category="Construção",
            item_type="OPEX",
            unit="Saco",
            quantity=Decimal("100"),
            search_query="Cimento 50kg",
            reference_price=Decimal("8700"),
            pricing_mode="hybrid",
        )
        res = uc._resolve_price(item, [], currency="AOA", country="AO", cost_db_rows=ao_rows)
        self.assertEqual(res["source"], "africa_cost_db")
        self.assertEqual(res["price_origin_tier"], "africa_cost_db")
        self.assertGreater(res["unit_price"], Decimal("0"))

    def test_parallel_yahoo_and_world_bank_sync(self) -> None:
        companies = [
            {"ticker": "SHP.JSE", "yahoo_symbol": "SHP.JO", "currency": "ZAR", "latest_price": 250.0, "market_cap": 1e10},
            {"ticker": "MTN.JSE", "yahoo_symbol": "MTN.JO", "currency": "ZAR", "latest_price": 90.0, "market_cap": 1e10},
        ]
        yahoo_payload = {
            "chart": {
                "result": [
                    {
                        "meta": {"currency": "ZAc", "regularMarketPrice": 26500, "chartPreviousClose": 25000},
                        "timestamp": [1733000000],
                        "indicators": {"quote": [{"close": [26500]}]},
                    }
                ]
            }
        }
        wb_payload = [
            {"page": 1},
            [{"countryiso3code": "AGO", "value": 4.2, "date": "2025"}],
        ]
        with patch("app.infrastructure.market_data.market_feed_adapter.requests.get") as mock_y:
            mock_y.return_value = SimpleNamespace(status_code=200, json=lambda: yahoo_payload)
            updated, meta = sync_yahoo_delayed_quotes(companies)
        self.assertEqual(meta["synced_count"], 2)
        self.assertAlmostEqual(updated[0]["latest_price"], 265.0, places=2)

        countries = [{"country_code": "AO", "iso3_code": "AGO", "gdp_growth_pct": 3.0, "inflation_pct": 18.0}]
        with patch("app.infrastructure.market_data.world_bank_adapter.requests.get") as mock_wb:
            mock_wb.return_value = SimpleNamespace(status_code=200, json=lambda: wb_payload)
            wb_rows, wb_meta = sync_world_bank_indicators(countries)
        self.assertEqual(wb_meta["synced_countries"], 1)
        self.assertGreaterEqual(wb_meta["indicators_updated"], 1)
        self.assertEqual(len(wb_rows), 1)

    def test_cron_sync_all_fail_closed_and_authorized(self) -> None:
        app = Flask(__name__)
        fake_container = SimpleNamespace(
            market_repository=SimpleNamespace(list_companies=lambda: [], upsert_companies=lambda _r: None),
            aeo_repository=SimpleNamespace(list_countries=lambda: [], upsert_countries=lambda _r: None),
        )
        cron_bp.container = fake_container  # type: ignore[attr-defined]
        app.register_blueprint(cron_bp)
        client = app.test_client()

        with patch.dict(os.environ, {"CRON_SECRET": "super-secret-cron-token"}, clear=False):
            unauth = client.get("/api/v1/cron/sync-all")
            self.assertEqual(unauth.status_code, 401)

            wrong = client.get("/api/v1/cron/sync-all", headers={"Authorization": "Bearer wrong"})
            self.assertEqual(wrong.status_code, 401)

            ok = client.get("/api/v1/cron/sync-all", headers={"Authorization": "Bearer super-secret-cron-token"})
            self.assertEqual(ok.status_code, 200)
            body = ok.get_json()
            self.assertEqual(body["status"], "ok")
            self.assertIn("markets_sync", body)
            self.assertIn("aeo_sync", body)


if __name__ == "__main__":
    unittest.main()
