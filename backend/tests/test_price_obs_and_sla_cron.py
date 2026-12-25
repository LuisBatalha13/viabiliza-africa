"""Testes do Observatório de Preços (SQL 079), FK source_id, SLA Monitor e /integrations-status."""

import os
import unittest
from unittest.mock import MagicMock, patch

from flask import Flask

from app.application.services.price_observatory_service import (
    get_integrations_status,
    persist_price_batch_to_observatory,
)
from app.infrastructure.prices.apify_jumia_adapter import fetch_jumia_prices_via_apify
from app.infrastructure.prices.reef_api_adapter import fetch_reef_prices
from app.presentation.api.v1.cron_routes import cron_bp


class TestPriceObservatoryAndSlaCron(unittest.TestCase):
    def test_adapters_use_seeded_fk_source_ids(self):
        apify_resp = MagicMock(status_code=200, content=b"[]")
        apify_resp.json.return_value = [
            {"name": "Arroz 5kg", "price": 12000, "category": "food", "url": "https://jumia.com.ng/p/1"}
        ]
        with patch.dict(os.environ, {"APIFY_API_TOKEN": "tok_test"}, clear=False):
            with patch("app.infrastructure.prices.apify_jumia_adapter.requests.post", return_value=apify_resp):
                out_a = fetch_jumia_prices_via_apify(country="NG", search_query="arroz")
        self.assertTrue(out_a["ok"])
        self.assertEqual(out_a["source_id"], "APIFY_JUMIA_SCRAPER")

        reef_resp = MagicMock(status_code=200, content=b"{}")
        reef_resp.json.return_value = {
            "ok": True,
            "data": {
                "products": [
                    {"title": "Rice 5kg", "price": "₦12,500", "category": "food", "url": "https://jumia.com.ng/1"}
                ]
            },
        }
        with patch.dict(os.environ, {"REEF_API_KEY": "rk_test"}, clear=False):
            with patch("app.infrastructure.prices.reef_api_adapter.requests.post", return_value=reef_resp) as mock_post:
                out_r = fetch_reef_prices(engine="jumia", query="rice 5kg", country="NG")
        self.assertTrue(out_r["ok"])
        self.assertEqual(out_r["source_id"], "REEF_API_AGGREGATOR")
        self.assertEqual(mock_post.call_args.kwargs["headers"]["x-api-key"], "rk_test")
        self.assertIn("/jumia/v1/search", mock_post.call_args.args[0])

    def test_persist_applies_k5_for_d3_and_appends_raw(self):
        sb = MagicMock()
        table_mock = sb.table.return_value
        table_mock.upsert.return_value.execute.return_value = MagicMock()
        batch = {
            "canonical": [
                {
                    "observation_hash": "a" * 64,
                    "source_id": "CONTABILIZA_ERP",
                    "source_url": None,
                    "country": "AO",
                    "category": "food",
                    "raw_name": "Arroz",
                    "normalized_key": "arroz",
                    "observation_date": "2026-12-24",
                    "ingestion_timestamp": "2026-12-24T12:00:00+00:00",
                    "currency": "AOA",
                    "raw_price": 1000,
                    "base_unit": "kg",
                    "pack_qty_base": 1,
                    "unit_price_local": 1000,
                    "unit_price_usd": 1.09,
                    "quality_class": "D3",
                    "validation_status": "validated",
                    "quarantine_reason": None,
                }
            ],
            "quarantined": [],
        }
        res = persist_price_batch_to_observatory(sb, batch)
        self.assertEqual(res["inserted_raw"], 1)
        self.assertEqual(res["canonical_upserted"], 1)
        agg_payload = table_mock.upsert.call_args_list[1][0][0]
        self.assertTrue(agg_payload[0]["suppressed_k5"])

    def test_integrations_status_returns_only_booleans(self):
        with patch.dict(os.environ, {"APIFY_API_TOKEN": "super_secret_should_never_leak"}, clear=False):
            st = get_integrations_status()
        self.assertTrue(st["integrations"]["apify_jumia"])
        for val in st["integrations"].values():
            self.assertIsInstance(val, bool)
        self.assertNotIn("super_secret", str(st))

    def test_cron_routes_fail_closed_and_dispatch(self):
        app = Flask(__name__)
        mock_container = MagicMock()
        mock_container.market_repository._client.table.return_value.select.return_value.execute.return_value.data = []
        cron_bp.container = mock_container  # type: ignore[attr-defined]
        app.register_blueprint(cron_bp)
        client = app.test_client()

        with patch.dict(os.environ, {"CRON_SECRET": "test_cron_123456"}, clear=False):
            self.assertEqual(client.get("/api/v1/cron/integrations-status").status_code, 401)
            self.assertEqual(client.get("/api/v1/cron/check-sla").status_code, 401)
            self.assertEqual(client.get("/api/v1/cron/sync-prices").status_code, 401)

            hdr = {"Authorization": "Bearer test_cron_123456"}
            r_int = client.get("/api/v1/cron/integrations-status", headers=hdr)
            self.assertEqual(r_int.status_code, 200)
            self.assertIn("integrations", r_int.get_json())

            r_sla = client.get("/api/v1/cron/check-sla", headers=hdr)
            self.assertEqual(r_sla.status_code, 200)
            self.assertTrue(r_sla.get_json()["source_sla"]["ok"])

            with patch.dict(os.environ, {"APIFY_API_TOKEN": "", "REEF_API_KEY": ""}, clear=False):
                r_px = client.get("/api/v1/cron/sync-prices", headers=hdr)
                self.assertEqual(r_px.status_code, 200)
                self.assertTrue(r_px.get_json()["price_observatory"]["apify_jumia"]["skipped"])
                self.assertTrue(r_px.get_json()["price_observatory"]["reef_api"]["skipped"])


if __name__ == "__main__":
    unittest.main()
