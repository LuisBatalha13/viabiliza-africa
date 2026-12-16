"""Testes unitários do ViabilizA+ Markets Sprint 5 (Markowitz, IAC Lei 14/25, Liquidez, Stress FX e Ficha 360)."""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.domain.catalog.sadc_markets_seed import get_seed_market_companies, get_seed_sovereign_yields
from app.domain.financial.market_analytics import build_issuer_360_analytics
from app.domain.financial.portfolio_optimizer import (
    default_angola_sadc_portfolio_template,
    optimize_markowitz_portfolio,
)
from app.presentation.api.v1.market_routes import markets_bp


def _stub_convert(amount: float, src: str, dst: str) -> float:
    rates_vs_usd = {"USD": 1.0, "AOA": 920.0, "ZAR": 18.2, "EUR": 0.92}
    s = rates_vs_usd.get(src.upper(), 1.0)
    d = rates_vs_usd.get(dst.upper(), 1.0)
    return float(amount) / s * d


class MarketsSprint5Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.companies = get_seed_market_companies()
        self.yields = get_seed_sovereign_yields()
        self.template = default_angola_sadc_portfolio_template(
            self.companies,
            self.yields,
            fx_usd_aoa=920.0,
        )

    def test_template_contains_angola_and_sadc_mix(self) -> None:
        codes = {h["code"] for h in self.template}
        self.assertGreaterEqual(len(self.template), 5)
        self.assertIn("BCGAAAAA", codes)
        self.assertIn("AO-OTNR-4Y", codes)
        self.assertAlmostEqual(sum(h["current_weight_pct"] for h in self.template), 100.0, places=2)

    def test_markowitz_max_sharpe_frontier_and_bootstrap(self) -> None:
        res = optimize_markowitz_portfolio(
            self.template,
            objective="max_sharpe",
            portfolio_value_usd=1_000_000.0,
            rf_pct=12.0,
            max_weight_pct=45.0,
            max_state_exposure_pct=65.0,
            max_exit_days=45.0,
            fx_usd_aoa=920.0,
            bootstrap_runs=100,
        )
        self.assertEqual(res["bootstrap_runs"], 100)
        self.assertEqual(len(res["efficient_frontier"]), 20)

        opt_weights = [a["optimal_weight_pct"] for a in res["allocations"]]
        self.assertAlmostEqual(sum(opt_weights), 100.0, places=0)
        self.assertLessEqual(max(opt_weights), 45.5)

        for st in res["allocations"]:
            self.assertLessEqual(st["bootstrap_p10_pct"], st["bootstrap_p90_pct"] + 1e-6)
            self.assertGreaterEqual(st["inclusion_freq_pct"], 0.0)
            self.assertLessEqual(st["inclusion_freq_pct"], 100.0)

        opt = res["optimal_portfolio"]
        cur = res["current_portfolio"]
        self.assertGreaterEqual(opt["sharpe_ratio"], cur["sharpe_ratio"] - 0.05)

        # IAC Lei 14/25
        self.assertGreater(opt["iac_lei_14_25"]["tax_drag_pp"], 0.0)
        self.assertLess(opt["iac_lei_14_25"]["net_return_pct"], opt["gross_return_pct"])
        self.assertGreaterEqual(opt["iac_lei_14_25"]["effective_rate_pct"], 10.0)
        self.assertLessEqual(opt["iac_lei_14_25"]["effective_rate_pct"], 15.0)

        # VaR 99% & CVaR
        self.assertGreater(opt["risk_metrics"]["var_99_10d_pct"], opt["risk_metrics"]["var_99_1d_pct"])
        self.assertGreater(opt["risk_metrics"]["cvar_99_10d_pct"], opt["risk_metrics"]["var_99_10d_pct"])

        # FX stress checks (+30% AOA devaluation lowers pure AOA USD value less when USD-linked > 0)
        shocks = {s["shock_label"]: s for s in opt["fx_stress_bank"]}
        self.assertIn("USD/AOA +30%", shocks)
        self.assertLess(shocks["USD/AOA +30%"]["portfolio_usd_change_pct"], 0.0)
        self.assertGreater(shocks["USD/AOA +30%"]["portfolio_aoa_change_pct"], 0.0)

    def test_markowitz_min_variance_reduces_volatility(self) -> None:
        res_mv = optimize_markowitz_portfolio(self.template, objective="min_variance", bootstrap_runs=30)
        res_ms = optimize_markowitz_portfolio(self.template, objective="max_sharpe", bootstrap_runs=30)
        self.assertLessEqual(
            res_mv["optimal_portfolio"]["volatility_pct"],
            res_ms["optimal_portfolio"]["volatility_pct"] + 0.25,
        )

    def test_markowitz_requires_two_assets(self) -> None:
        with self.assertRaises(ValueError):
            optimize_markowitz_portfolio(self.template[:1])

    def test_issuer_360_includes_shareholders_subsidiaries_and_quarterly(self) -> None:
        bcga = next(c for c in self.companies if c["ticker"] == "BCGAAAAA")
        peers = [c for c in self.companies if c["sector"] == bcga["sector"] and c["ticker"] != "BCGAAAAA"]
        a360 = build_issuer_360_analytics(
            bcga,
            peers,
            self.yields,
            convert_fn=_stub_convert,
        )
        self.assertIn("layers", a360["state_exposure"])
        self.assertEqual(len(a360["state_exposure"]["layers"]), 3)
        self.assertGreaterEqual(len(a360["shareholders"]), 3)
        self.assertAlmostEqual(sum(s["stake_pct"] for s in a360["shareholders"]), 100.0, places=1)
        self.assertGreaterEqual(len(a360["subsidiaries"]), 2)
        self.assertEqual(len(a360["quarterly_estimates"]), 4)

    def test_sprint5_routes_registered_on_blueprint(self) -> None:
        from flask import Flask

        test_app = Flask(__name__)
        test_app.register_blueprint(markets_bp)
        rules = {r.rule for r in test_app.url_map.iter_rules()}
        self.assertIn("/api/v1/markets/portfolio/template", rules)
        self.assertIn("/api/v1/markets/portfolio/optimize", rules)
        self.assertIn("/api/v1/markets/portfolios", rules)
        self.assertIn("/api/v1/markets/portfolios/<string:portfolio_id>", rules)


if __name__ == "__main__":
    unittest.main()
