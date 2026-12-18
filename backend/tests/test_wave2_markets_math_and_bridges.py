"""Testes de regressão Onda 2: integridade quantitativa Markets/V-MICO, pontes macro e guards."""

from __future__ import annotations

import os
import sys
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

from flask import Flask, g

os.environ.setdefault("ALLOW_DEV_MOCKS", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars")

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.domain.catalog.market_ipo_history_catalog import synthesize_multiyear_daily_series
from app.domain.catalog.sadc_markets_seed import get_seed_market_companies, get_seed_sovereign_yields
from app.domain.enums.user_role import UserRole
from app.domain.financial.market_analytics import build_proprietary_indices, fit_nelson_siegel_curve
from app.domain.financial.portfolio_optimizer import compute_portfolio_backtest, optimize_markowitz_portfolio
from app.infrastructure.supabase.aeo_repository import SupabaseAeoRepository
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.market_routes import markets_bp


class Wave2MarketsMathAndBridgesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.companies = get_seed_market_companies()
        self.yields = get_seed_sovereign_yields()
        self.market_repo = SimpleNamespace(
            list_companies=lambda **_kw: self.companies,
            get_company_by_ticker=lambda ticker: next(
                (c for c in self.companies if str(c.get("ticker") or "").upper() == str(ticker).upper()),
                None,
            ),
            list_sovereign_yields=lambda: self.yields,
            list_ohlcv_history=lambda _ticker: [],
            list_ohlcv_history_bulk=lambda _tickers: {},
        )
        self.container = SimpleNamespace(
            market_repository=self.market_repo,
            fx_rate_repository=None,
        )
        self.app = Flask(__name__)
        register_error_handlers(self.app)
        markets_bp.container = self.container  # type: ignore[attr-defined]
        self.app.register_blueprint(markets_bp)

        @self.app.before_request
        def _inject_admin() -> None:
            g.current_user = SimpleNamespace(
                id=uuid4(),
                email="admin@viabiliza.test",
                full_name="Admin Teste",
                role=UserRole.ADMIN,
                is_active=True,
            )

        self.client = self.app.test_client()

    def test_single_indices_route_includes_exchange_hhi_and_horizon(self) -> None:
        rules = [r for r in self.app.url_map.iter_rules() if r.rule == "/api/v1/markets/indices"]
        self.assertEqual(len(rules), 1)
        resp = self.client.get("/api/v1/markets/indices?horizon=1A&currency=USD")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertEqual(body["horizon"], "1A")
        self.assertEqual(body["display_currency"], "USD")
        self.assertIn("exchange_hhi", body)
        self.assertTrue(len(body["indices"]) >= 4)

    def test_nelson_siegel_keeps_otme_usd_and_rejects_foreign_mix_when_empty(self) -> None:
        yields = [
            {"country": "AO", "currency": "USD", "instrument_code": "AO-OTME-USD-2Y", "issuer": "MINFIN", "source_provider": "BODIVA · Obrigações em Moeda Externa", "maturity_years": 2.0, "yield_pct": 8.6},
            {"country": "AO", "currency": "USD", "instrument_code": "AO-OTME-USD-3Y", "issuer": "MINFIN", "source_provider": "BODIVA · Obrigações em Moeda Externa", "maturity_years": 3.0, "yield_pct": 9.1},
            {"country": "AO", "currency": "USD", "instrument_code": "AO-OTME-USD-5Y", "issuer": "MINFIN", "source_provider": "BODIVA · Obrigações em Moeda Externa", "maturity_years": 5.0, "yield_pct": 9.6},
            {"country": "AO", "currency": "USD", "instrument_code": "AO-MCOP-USD-4Y", "issuer": "Sonangol MCOP", "source_provider": "BODIVA · Dívida Privada", "maturity_years": 4.0, "yield_pct": 12.8},
        ]
        ns_usd = fit_nelson_siegel_curve(yields, country="AO", currency="USD")
        pt_5y = next(p for p in ns_usd["curve_points"] if p["maturity_years"] == 5.0)
        self.assertLess(pt_5y["ns_yield_pct"], 10.5)

        empty_country = fit_nelson_siegel_curve(yields, country="ZZ", currency="ZZZ")
        self.assertEqual(empty_country["instruments"], [])

    def test_ivab_ot_starts_from_base_1000_across_horizons(self) -> None:
        yields = [{"country": "AO", "currency": "AOA", "yield_pct": 19.0}]
        for hz in ("60S", "1A"):
            idxs = build_proprietary_indices([], yields, horizon=hz)
            ot_idx = next(i for i in idxs if i["code"] == "iVAB-OT")
            self.assertEqual(ot_idx["base_value"], 1000.0)
            self.assertGreater(ot_idx["series"][0]["value"], 995.0)
            self.assertLess(ot_idx["series"][0]["value"], 1008.0)

    def test_weekend_ipo_history_keeps_distinct_business_dates(self) -> None:
        bars, _events = synthesize_multiyear_daily_series(
            {
                "ticker": "BAIAAAAA",
                "latest_price": 91000.0,
                "prev_close": 90000.0,
                "volume": 5000.0,
            },
            as_of_date=date(2026, 12, 20),  # Domingo
        )
        dates = [b["session_date"] for b in bars]
        self.assertEqual(len(dates), len(set(dates)))
        self.assertEqual(bars[-1]["session_date"], "2026-12-18")
        self.assertEqual(bars[-2]["session_date"], "2026-12-17")
        self.assertAlmostEqual(bars[-2]["close"], 90000.0, places=2)
        self.assertAlmostEqual(bars[-1]["close"], 91000.0, places=2)

    def test_template_iac_country_guard_and_recommended_rf_bridge(self) -> None:
        fake_yields = [
            {"instrument_code": "AO-OTNR-5Y", "country": "AO", "currency": "AOA", "maturity_years": 5.0, "yield_pct": 18.8, "exchange_code": "BODIVA"},
            {"instrument_code": "AO-OTME-5Y", "country": "AO", "currency": "USD", "maturity_years": 5.0, "yield_pct": 9.4, "exchange_code": "BODIVA"},
            {"instrument_code": "ZA-GOV-5Y", "country": "ZA", "currency": "ZAR", "maturity_years": 5.0, "yield_pct": 10.6, "exchange_code": "JSE"},
        ]
        self.market_repo.list_sovereign_yields = lambda: fake_yields
        resp = self.client.get("/api/v1/markets/portfolio/template")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIn("recommended_rf_pct", body)
        self.assertIn("rf_benchmarks", body)
        self.assertAlmostEqual(body["rf_benchmarks"]["ns_ao_5y_usd_pct"], 9.4, places=1)
        univ = {u["code"]: u for u in body["universe"]}
        self.assertTrue(univ["AO-OTNR-5Y"]["iac_exempt_eligible"])
        self.assertFalse(univ["ZA-GOV-5Y"]["iac_exempt_eligible"])

    def test_backtest_real_equity_returns_and_validation_guards(self) -> None:
        assets = [
            {"code": "BAIAAAAA", "asset_class": "equity", "expected_return_pct": 20.0, "volatility_pct": 16.0, "daily_volume_usd": 200000, "state_exposure_pct": 25.0, "usd_linked_pct": 25.0, "iac_exempt_eligible": True, "current_weight_pct": 50.0},
            {"code": "AO-OTNR-4Y", "asset_class": "bond", "expected_return_pct": 18.0, "volatility_pct": 5.5, "daily_volume_usd": 350000, "state_exposure_pct": 100.0, "usd_linked_pct": 0.0, "iac_exempt_eligible": True, "current_weight_pct": 50.0},
        ]
        opt = optimize_markowitz_portfolio(assets, max_state_exposure_pct=65.0, max_weight_pct=70.0, bootstrap_runs=15)
        self.assertEqual(len(opt["efficient_frontier"]), 20)

        bt = compute_portfolio_backtest(
            assets,
            [50.0, 50.0],
            [50.0, 50.0],
            months=6,
            asset_monthly_returns={"BAIAAAAA": [0.02, 0.01, -0.01, 0.03, 0.02, 0.015]},
        )
        self.assertEqual(bt["methodology"], "hybrid_historical_equity_calibrated")
        self.assertEqual(bt["history_backed_assets"], ["BAIAAAAA"])

        too_many = [{**assets[0], "code": f"T{i}"} for i in range(51)]
        r_cap = self.client.post("/api/v1/markets/portfolio/optimize", json={"holdings": too_many})
        self.assertEqual(r_cap.status_code, 400)

        r_nan_bt = self.client.post(
            "/api/v1/markets/portfolio/backtest",
            json={"holdings": assets, "optimal_weights_pct": ["NaN", 50]},
        )
        self.assertEqual(r_nan_bt.status_code, 400)

        r_nan_note = self.client.post(
            "/api/v1/markets/research/notes",
            json={"title": "Tese", "thesis_body": "Corpo", "target_price": "Infinity"},
        )
        self.assertEqual(r_nan_note.status_code, 400)

    def test_aeo_create_alert_blocks_unsafe_url_scheme(self) -> None:
        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.insert.return_value.execute.return_value = SimpleNamespace(data=[{"id": "1"}])
        repo = SupabaseAeoRepository(mock_client)
        repo.create_alert(
            {
                "country_code": "AO",
                "title_pt": "Teste",
                "summary_pt": "Resumo",
                "source_url": "javascript:alert(1)",
            }
        )
        inserted = mock_table.insert.call_args[0][0]
        self.assertIsNone(inserted["source_url"])

        repo.create_alert(
            {
                "country_code": "AO",
                "title_pt": "Teste OK",
                "summary_pt": "Resumo OK",
                "source_url": "https://www.bna.ao/nota",
            }
        )
        inserted_ok = mock_table.insert.call_args[0][0]
        self.assertEqual(inserted_ok["source_url"], "https://www.bna.ao/nota")


if __name__ == "__main__":
    unittest.main()
