"""Testes de conformidade da Fase C — Sprints 09–12 (VFTA-DQ-001 & Motor Canónico iVAB v2)."""

from pathlib import Path
import unittest

from app.domain.financial.formula_registry import get_formula_spec
from app.domain.financial.market_analytics import (
    _build_sovereign_otnr_index,
    _historical_units_per_usd,
    build_ivab_methodology_spec,
    compute_canonical_ivab_equity_index,
    is_eligible_ivab_equity,
)


class TestVftaPhaseCIvabCanonical(unittest.TestCase):
    def test_migration_072_contains_vfta_dq_tables_and_rls(self):
        sql_path = (
            Path(__file__).resolve().parents[1]
            / "migrations"
            / "supabase"
            / "072_vfta_data_quality_and_ivab_governance.sql"
        )
        self.assertTrue(sql_path.exists())
        sql = sql_path.read_text(encoding="utf-8")
        for token in (
            "CREATE TABLE IF NOT EXISTS public.data_sources",
            "CREATE TABLE IF NOT EXISTS public.data_observations_raw",
            "CREATE TABLE IF NOT EXISTS public.fx_rates_history",
            "CREATE TABLE IF NOT EXISTS public.corporate_actions",
            "CREATE TABLE IF NOT EXISTS public.exchange_calendars",
            "CREATE TABLE IF NOT EXISTS public.ivab_index_snapshots",
            "'reference_baseline'",
            "ENABLE ROW LEVEL SECURITY",
        ):
            self.assertIn(token, sql, token)

    def test_untlaaaa_reference_baseline_excluded(self):
        untl = {"ticker": "UNTLAAAA", "latest_price": 27000.0, "data_freshness": "reference_baseline"}
        bai = {"ticker": "BAIAAAAA", "latest_price": 90000.0, "data_freshness": "bulletin_official", "listing_status": "listed"}
        self.assertFalse(is_eligible_ivab_equity(untl))
        self.assertTrue(is_eligible_ivab_equity(bai))

    def test_canonical_ivab_horizon_invariance_and_no_untlaaaa(self):
        companies = [
            {"ticker": "BAIAAAAA", "currency": "AOA", "latest_price": 90000.0, "market_cap": 1000.0, "data_freshness": "bulletin_official"},
            {"ticker": "BFAAAAAA", "currency": "AOA", "latest_price": 100000.0, "market_cap": 800.0, "data_freshness": "bulletin_official"},
            {"ticker": "UNTLAAAA", "currency": "AOA", "latest_price": 27000.0, "market_cap": 5000.0, "data_freshness": "reference_baseline"},
        ]
        hist = {
            "BAIAAAAA": {
                "2025-01-15": 50000.0,
                "2025-06-16": 65000.0,
                "2026-01-15": 80000.0,
                "2026-12-18": 90000.0,
            },
            "BFAAAAAA": {
                "2025-06-16": 80000.0,
                "2026-01-15": 95000.0,
                "2026-12-18": 100000.0,
            },
            "UNTLAAAA": {"2025-01-15": 27000.0, "2026-12-18": 27000.0},
        }
        r_60s = compute_canonical_ivab_equity_index(code="iVAB-AO20", companies=companies, horizon="60S", price_history_by_ticker=hist)
        r_1a = compute_canonical_ivab_equity_index(code="iVAB-AO20", companies=companies, horizon="1A", price_history_by_ticker=hist)
        r_max = compute_canonical_ivab_equity_index(code="iVAB-AO20", companies=companies, horizon="MAX_IPO", price_history_by_ticker=hist)

        self.assertEqual(r_60s["latest_value"], r_1a["latest_value"])
        self.assertEqual(r_1a["latest_value"], r_max["latest_value"])
        self.assertNotIn("UNTLAAAA", [w["ticker"] for w in r_max["weights"]])
        self.assertEqual(r_max["methodology_version"], "VFTA-iVAB-2.0.0")
        self.assertEqual(r_max["constituents_count"], 2)

    def test_nad_fx_proxy_and_clean_log_linear_no_ripple(self):
        # NAD está indexado 1:1 ao ZAR — deve devolver exactamente a âncora ZAR sem ripple
        nad_rate = _historical_units_per_usd("NAD", "2024-06-01", 18.1)
        zar_rate = _historical_units_per_usd("ZAR", "2024-06-01", 18.1)
        self.assertAlmostEqual(nad_rate, zar_rate, places=8)
        self.assertAlmostEqual(nad_rate, 18.4, places=4)

    def test_ivab_ot_excludes_bt_and_mcop(self):
        yields = [
            {"country": "AO", "currency": "AOA", "instrument_code": "BT-91D", "instrument_type": "tbill", "yield_pct": 14.0},
            {"country": "AO", "currency": "AOA", "instrument_code": "MCOP-BAI-2029", "instrument_type": "corporate", "yield_pct": 22.0},
            {"country": "AO", "currency": "AOA", "instrument_code": "OT-NR-2030", "instrument_type": "sovereign", "yield_pct": 18.5},
        ]
        idx = _build_sovereign_otnr_index(yields, horizon="60S")
        self.assertEqual(idx["constituents_count"], 1)
        self.assertAlmostEqual(idx["avg_yield_pct"], 18.5, places=2)

    def test_methodology_spec_exposes_document_code_and_registry_updated(self):
        spec = build_ivab_methodology_spec()
        self.assertEqual(spec["document_code"], "VAB-MKT-METH-iVAB-2026.2")
        self.assertEqual(get_formula_spec("VFTA-FIN-IVAB-EQ-001").validation_status, "Validated")


if __name__ == "__main__":
    unittest.main()
