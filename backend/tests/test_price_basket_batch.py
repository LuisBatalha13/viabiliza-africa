"""Testes da Cesta Multi-Sector (Primário -> Quaternário) e Recolha em Lote ReefAPI (SQL 080)."""

import unittest
from unittest.mock import MagicMock, patch

from app.application.services.price_observatory_service import run_price_basket_batch
from app.domain.catalog.price_collection_basket import (
    filter_price_basket,
    get_basket_summary,
)


class TestPriceBasketBatch(unittest.TestCase):
    def test_basket_covers_all_4_macro_sectors_and_hs_codes(self):
        summary = get_basket_summary()
        self.assertGreaterEqual(summary["total_queries"], 30)
        for sec in ("primary", "secondary", "tertiary", "quaternary"):
            self.assertGreaterEqual(summary["by_macro_sector"].get(sec, 0), 5)
        for item in summary["items"]:
            self.assertTrue(item["hs_code"])
            self.assertIn(item["price_type"], ("market_observed", "fob"))

    def test_filter_and_run_basket_tags_sql_080_columns(self):
        prim = filter_price_basket(macro_sector="primary")
        self.assertEqual(len(prim), 10)

        sb = MagicMock()
        q = sb.table.return_value
        q.upsert.return_value = q
        q.update.return_value = q
        q.eq.return_value = q
        q.execute.return_value = MagicMock(data=[])

        def fake_fetch(**kwargs):
            return {
                "ok": True,
                "stats": {"raw_count": 1, "canonical_count": 1, "quarantined_count": 0},
                "canonical": [
                    {
                        "observation_hash": "c" * 64,
                        "source_id": "REEF_API_AGGREGATOR",
                        "source_url": "https://example.com",
                        "country": kwargs["country"],
                        "category": "general",
                        "raw_name": kwargs["query"],
                        "normalized_key": kwargs["query"],
                        "observation_date": "2026-12-25",
                        "ingestion_timestamp": "2026-12-25T07:00:00+00:00",
                        "currency": "NGN",
                        "raw_price": 5000,
                        "base_unit": "kg",
                        "pack_qty_base": 5.0,
                        "unit_price_local": 1000.0,
                        "unit_price_usd": 0.63,
                        "quality_class": "D6",
                        "validation_status": "validated",
                        "quarantine_reason": None,
                    }
                ],
                "quarantined": [],
            }

        with patch("app.infrastructure.prices.reef_api_adapter.fetch_reef_prices", side_effect=fake_fetch):
            res = run_price_basket_batch(sb, macro_sector="primary", max_queries=2, offset=0)

        self.assertTrue(res["ok"])
        self.assertEqual(res["queries_run"], 2)
        self.assertEqual(res["next_offset"], 2)
        self.assertEqual(res["totals"]["inserted_raw"], 2)
        first_upsert = q.upsert.call_args_list[0][0][0][0]
        self.assertEqual(first_upsert["macro_sector"], "primary")
        self.assertEqual(first_upsert["hs_code"], "1006")
        self.assertEqual(first_upsert["evidence_level"], "E0")


if __name__ == "__main__":
    unittest.main()
