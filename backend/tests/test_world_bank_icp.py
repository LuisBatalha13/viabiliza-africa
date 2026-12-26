"""Testes unitários do colector oficial D1 World Bank ICP & 4-Sector Benchmarks (29 países africanos)."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from app.infrastructure.prices.world_bank_icp_adapter import (
    AFRICAN_29_COUNTRIES,
    WB_INDICATORS,
    fetch_world_bank_icp_29_countries,
)


class TestWorldBankIcpAdapter(unittest.TestCase):
    def test_covers_all_29_african_countries_and_4_macro_sectors(self) -> None:
        self.assertEqual(len(AFRICAN_29_COUNTRIES), 29)
        self.assertIn("AO", AFRICAN_29_COUNTRIES)
        self.assertIn("ZA", AFRICAN_29_COUNTRIES)
        self.assertIn("NA", AFRICAN_29_COUNTRIES)
        self.assertEqual(len(WB_INDICATORS), 48)
        sectors = {ind["macro_sector"] for ind in WB_INDICATORS}
        self.assertEqual(sectors, {"primary", "secondary", "tertiary", "quaternary"})

    @patch("app.infrastructure.prices.world_bank_icp_adapter.requests.get")
    def test_parses_wb_json_into_d1_e4_canonical_observations(self, mock_get: MagicMock) -> None:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = [
            {"page": 1, "pages": 1, "total": 3},
            [
                {"countryiso3code": "AGO", "date": "2025", "value": 0.42},
                {"countryiso3code": "ZAF", "date": "2025", "value": 0.49},
                {"countryiso3code": "NAM", "date": "2025", "value": None},
            ],
        ]
        mock_get.return_value = mock_resp

        res = fetch_world_bank_icp_29_countries(timeout=5.0, years_depth=1)
        self.assertTrue(res["ok"])
        self.assertEqual(res["quality_class"], "D1")
        self.assertEqual(res["evidence_level"], "E4")
        self.assertEqual(res["countries_covered"], 2)
        self.assertEqual(len(res["canonical"]), 96)  # 2 countries x 48 indicators
        self.assertEqual(res["by_macro_sector"], {"primary": 24, "secondary": 24, "tertiary": 24, "quaternary": 24})
        self.assertTrue(all(o["quality_class"] == "D1" and o["evidence_level"] == "E4" for o in res["canonical"]))


if __name__ == "__main__":
    unittest.main()
