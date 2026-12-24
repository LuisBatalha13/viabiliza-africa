"""Testes: Admin Price Observatory (SQL 079), Empirical Markowitz & Correlated Monte Carlo."""

import os
import unittest
from unittest.mock import MagicMock, patch

from flask import Flask

from app.application.services.price_observatory_service import (
    collect_prices_for_observatory,
    get_price_observatory_overview,
)
from app.domain.financial.portfolio_optimizer import optimize_markowitz_portfolio
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.monte_carlo_engine import NumpyMonteCarloEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.presentation.api.v1.admin_routes import admin_bp


class TestPriceObsAdminAndEmpiricalMC(unittest.TestCase):
    def test_markowitz_uses_empirical_ledoit_wolf_psd_covariance(self):
        assets = [
            {"code": "A1", "name": "Asset 1", "expected_return_pct": 14.0, "volatility_pct": 15.0, "asset_class": "equity"},
            {"code": "B1", "name": "Asset 2", "expected_return_pct": 11.0, "volatility_pct": 10.0, "asset_class": "bond"},
        ]
        # Without empirical series -> heuristic fallback
        res_h = optimize_markowitz_portfolio(assets, bootstrap_runs=10)
        self.assertEqual(res_h["covariance_source"], "heuristic_class_correlation")
        self.assertIsNone(res_h["empirical_calibration"])

        # With aligned empirical price series (>= 6 prices => >= 5 log returns)
        series = {
            "A1": [100.0, 102.0, 101.0, 104.5, 106.0, 105.0, 108.0, 110.0],
            "B1": [50.0, 50.5, 50.8, 51.0, 50.9, 51.4, 51.8, 52.1],
        }
        res_e = optimize_markowitz_portfolio(assets, bootstrap_runs=10, empirical_series_by_asset=series)
        self.assertEqual(res_e["covariance_source"], "empirical_ledoit_wolf_psd")
        self.assertIsNotNone(res_e["empirical_calibration"])
        self.assertEqual(res_e["empirical_calibration"]["n_obs"], 7)
        self.assertEqual(len(res_e["empirical_calibration"]["correlation_matrix"]), 2)

    def test_monte_carlo_accepts_non_psd_empirical_correlation_matrix(self):
        calc = ViabilityCalculator()
        engine = NumpyMonteCarloEngine(calc)
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "5000000",
                "opex_annual": "2000000",
                "capex_total": "2500000",
                "revenue_growth_rate": "10",
                "opex_growth_rate": "6",
                "discount_rate": "12",
            }
        )
        # Intentionally slightly non-PSD 3x3 matrix
        non_psd = [
            [1.0, 0.9, 0.9],
            [0.9, 1.0, -0.9],
            [0.9, -0.9, 1.0],
        ]
        res = engine.simulate(
            assump,
            5,
            2_500_000.0,
            iterations=1000,
            seed=7,
            distribution="correlated_normal",
            correlation_matrix=non_psd,
        )
        self.assertEqual(res.iterations, 1000)
        self.assertIn("var_95", res.statistics)
        self.assertIn("cvar_95", res.statistics)

    def test_price_observatory_overview_and_collect_validation(self):
        sb = MagicMock()
        q = sb.table.return_value
        q.select.return_value = q
        q.eq.return_value = q
        q.order.return_value = q
        q.limit.return_value = q
        q.upsert.return_value = q
        q.update.return_value = q
        q.execute.return_value = MagicMock(data=[], count=0)

        ov = get_price_observatory_overview(sb, country="NG", status="validated")
        self.assertTrue(ov["available"])
        self.assertIn("NG", ov["supported_apify_countries"])
        self.assertIn("apify_jumia", ov["integrations"])

        # Unsupported country rejected cleanly
        bad = collect_prices_for_observatory(sb, provider="apify_jumia", country="ZZ", query="rice")
        self.assertFalse(bad["ok"])

        # Valid mocked collection persists and returns exact stats
        fake_batch = {
            "ok": True,
            "stats": {"raw_count": 1, "canonical_count": 1, "quarantined_count": 0},
            "canonical": [
                {
                    "observation_hash": "b" * 64,
                    "source_id": "APIFY_JUMIA_SCRAPER",
                    "source_url": "https://www.jumia.com.ng/p",
                    "country": "NG",
                    "category": "food",
                    "raw_name": "Arroz 5kg",
                    "normalized_key": "arroz 5kg",
                    "observation_date": "2026-12-24",
                    "ingestion_timestamp": "2026-12-24T20:00:00+00:00",
                    "currency": "NGN",
                    "raw_price": 12000,
                    "base_unit": "kg",
                    "pack_qty_base": 5.0,
                    "unit_price_local": 2400.0,
                    "unit_price_usd": 1.5,
                    "quality_class": "D6",
                    "validation_status": "validated",
                    "quarantine_reason": None,
                }
            ],
            "quarantined": [],
        }
        with patch("app.infrastructure.prices.apify_jumia_adapter.fetch_jumia_prices_via_apify", return_value=fake_batch):
            ok_res = collect_prices_for_observatory(sb, provider="apify_jumia", country="NG", query="arroz 5kg")
        self.assertTrue(ok_res["ok"])
        self.assertEqual(ok_res["inserted_raw"], 1)
        self.assertEqual(ok_res["canonical_upserted"], 1)

    def test_admin_price_observatory_routes_require_auth(self):
        app = Flask(__name__)
        app.config["JWT_SECRET_KEY"] = "test_secret_key_for_unit_tests_32bytes!!"
        admin_bp.container = MagicMock()  # type: ignore[attr-defined]
        app.register_blueprint(admin_bp)
        client = app.test_client()
        self.assertEqual(client.get("/api/v1/admin/price-observatory/overview").status_code, 401)
        self.assertEqual(client.post("/api/v1/admin/price-observatory/collect", json={}).status_code, 401)


if __name__ == "__main__":
    unittest.main()
