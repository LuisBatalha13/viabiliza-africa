"""Testes do pipeline de preços pan-africano (Apify/Reef) e fórmula viva =IRR() no Excel."""

from __future__ import annotations

import inspect
import unittest

from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter
from app.infrastructure.prices.apify_jumia_adapter import (
    DEFAULT_JUMIA_ACTOR_ID,
    JUMIA_COUNTRY_DOMAINS,
    fetch_jumia_prices_via_apify,
)
from app.infrastructure.prices.pan_african_price_pipeline import (
    extract_unit_price,
    normalize_and_validate_price_batch,
)
from app.infrastructure.prices.reef_api_adapter import fetch_reef_prices


class TestPricePipelineAndExcelIRR(unittest.TestCase):
    def test_excel_viability_sheet_has_live_irr_formula(self) -> None:
        src = inspect.getsource(IndicatorsExcelExporter._sheet_viability)
        self.assertIn("IFERROR(IRR(", src)
        self.assertIn("*100", src)

    def test_unit_extraction_normalizes_packs_and_weights(self) -> None:
        u1, q1, px1 = extract_unit_price("Arroz Agulha Saco 50kg", 50000.0)
        self.assertEqual(u1, "kg")
        self.assertEqual(q1, 50.0)
        self.assertEqual(px1, 1000.0)

        u2, q2, px2 = extract_unit_price("Café Torrado 500g", 2500.0)
        self.assertEqual(u2, "kg")
        self.assertEqual(q2, 0.5)
        self.assertEqual(px2, 5000.0)

        u3, q3, px3 = extract_unit_price("Óleo Vegetal 1,5L", 3000.0)
        self.assertEqual(u3, "L")
        self.assertEqual(q3, 1.5)
        self.assertEqual(px3, 2000.0)

    def test_pipeline_deduplicates_and_quarantines_iqr_outlier(self) -> None:
        raw = [
            {"product_name": "Cimento 50kg Marca A", "price": 5000},
            {"product_name": "Cimento 50kg Marca A", "price": 5000},  # duplicado exacto
            {"product_name": "Cimento 50kg Marca B", "price": 5200},
            {"product_name": "Cimento 50kg Marca C", "price": 5100},
            {"product_name": "Cimento 50kg Marca D", "price": 4900},
            {"product_name": "Cimento 50kg Marca E", "price": 5050},
            {"product_name": "Cimento 50kg Outlier", "price": 95000},  # anomalia IQR
        ]
        res = normalize_and_validate_price_batch(raw, source_id="TEST_SRC", country="AO", currency="AOA", quality_class="D6")
        self.assertEqual(res["stats"]["duplicates_removed"], 1)
        self.assertEqual(res["stats"]["quarantined_count"], 1)
        self.assertEqual(res["stats"]["canonical_count"], 5)
        self.assertEqual(res["quarantined"][0]["quarantine_reason"], "iqr_outlier")

    def test_apify_and_reef_adapters_fail_closed_without_keys(self) -> None:
        self.assertEqual(DEFAULT_JUMIA_ACTOR_ID, "E64Zgjyc8Kg23Dhf0")
        self.assertIn("AO", JUMIA_COUNTRY_DOMAINS)
        self.assertIn("NG", JUMIA_COUNTRY_DOMAINS)
        self.assertIn("KE", JUMIA_COUNTRY_DOMAINS)

        ap = fetch_jumia_prices_via_apify(country="NG", search_query="rice")
        self.assertFalse(ap["ok"])
        self.assertFalse(ap["configured"])

        rf = fetch_reef_prices(endpoint_path="/search", query="cement", country="AO")
        self.assertFalse(rf["ok"])
        self.assertFalse(rf["configured"])


if __name__ == "__main__":
    unittest.main()
