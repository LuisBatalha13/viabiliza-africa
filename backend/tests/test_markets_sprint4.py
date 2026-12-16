"""Testes do Sprint 4 do ViabilizA+ Markets: Nelson-Siegel, Calendário Cupões, Sessão/Treemap, Order Book & CSV."""

from __future__ import annotations

import unittest

from app.domain.catalog.sadc_markets_seed import (
    get_bna_reference_rates,
    get_seed_market_companies,
    get_seed_sovereign_yields,
)
from app.domain.financial.market_analytics import (
    build_bond_coupon_calendar,
    build_market_session_summary,
    build_order_book_depth,
    fit_nelson_siegel_curve,
)
from app.infrastructure.market_data.market_feed_adapter import parse_bodiva_bulletin_file


class TestMarketsSprint4(unittest.TestCase):
    def setUp(self) -> None:
        self.companies = get_seed_market_companies()
        self.yields = get_seed_sovereign_yields()

    def test_nelson_siegel_curve_fits_angola_sovereign_and_corporate_spreads(self):
        ns = fit_nelson_siegel_curve(self.yields, country="AO", currency="AOA")
        self.assertEqual(ns["country"], "AO")
        self.assertEqual(ns["currency"], "AOA")
        self.assertIn("beta0_level", ns["parameters"])
        self.assertLess(ns["parameters"]["rmse_pct"], 1.5)
        self.assertGreaterEqual(len(ns["curve_points"]), 10)
        codes = {i["instrument_code"] for i in ns["instruments"]}
        self.assertIn("AO-BT-364D", codes)
        self.assertIn("OG08J28A", codes)
        self.assertIn("BAIODOFA", codes)
        bna = get_bna_reference_rates()
        self.assertGreater(bna["policy_rate_pct"], 0)

    def test_bond_coupon_calendar_projects_12_months(self):
        cal = build_bond_coupon_calendar(self.yields, country="AO", months=12)
        self.assertEqual(len(cal["monthly_summary"]), 12)
        self.assertGreater(len(cal["events"]), 10)
        types = {ev["event_type"] for ev in cal["events"]}
        self.assertIn("coupon", types)
        self.assertIn("maturity", types)

    def test_session_summary_treemap_and_order_book_depth(self):
        sess = build_market_session_summary(self.companies, self.yields, exchange_code="BODIVA", target_ccy="AOA")
        self.assertGreater(sess["total_turnover_display"], 0)
        self.assertEqual(len(sess["segments"]), 4)
        self.assertGreaterEqual(len(sess["treemap_1m"]), 7)
        total_w = sum(item["weight_pct"] for item in sess["treemap_1m"])
        self.assertAlmostEqual(total_w, 100.0, delta=0.5)

        bai = next(c for c in self.companies if c["ticker"] == "BAIAAAAA")
        book = build_order_book_depth(bai, target_ccy="AOA")
        self.assertEqual(len(book["bids"]), 5)
        self.assertEqual(len(book["asks"]), 5)
        self.assertGreater(book["best_ask"], book["best_bid"])
        self.assertGreater(book["bids"][-1]["cumulative_quantity"], book["bids"][0]["cumulative_quantity"])

    def test_bodiva_bulletin_parser_updates_both_equities_and_bonds(self):
        csv_content = (
            "Codigo;ISIN;Ultimo Preco;Variacao;Volume\n"
            "BAIAAAAA;AOBAI0000018;92500,00;1,65;3200\n"
            "AO-OTNR-5Y;AOOTNR5Y;19,45;0,10;150\n"
        ).encode("utf-8")
        bodiva_co = [c for c in self.companies if c["exchange_code"] == "BODIVA"]
        rows, meta = parse_bodiva_bulletin_file("boletim_bodiva.csv", csv_content, bodiva_co, existing_yields=self.yields)
        self.assertEqual(meta["updated_count"], 1)
        self.assertEqual(rows[0]["latest_price"], 92500.0)
        self.assertEqual(meta["updated_yields_count"], 1)
        self.assertEqual(meta["updated_yields"][0]["instrument_code"], "AO-OTNR-5Y")
        self.assertEqual(meta["updated_yields"][0]["yield_pct"], 19.45)


if __name__ == "__main__":
    unittest.main()
