"""Testes unitários do ViabilizA+ Markets Sprint 6 (Backtest, Relatório PDF Markowitz e Centro de Research)."""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.domain.catalog.market_research_catalog import get_institutional_research_briefs
from app.domain.catalog.sadc_markets_seed import get_seed_market_companies, get_seed_sovereign_yields
from app.domain.financial.portfolio_optimizer import (
    compute_portfolio_backtest,
    default_angola_sadc_portfolio_template,
    optimize_markowitz_portfolio,
)
from app.infrastructure.pdf.portfolio_markowitz_pdf import generate_portfolio_markowitz_pdf
from app.presentation.api.v1.market_routes import markets_bp


class MarketsSprint6Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.companies = get_seed_market_companies()
        self.yields = get_seed_sovereign_yields()
        self.template = default_angola_sadc_portfolio_template(
            self.companies,
            self.yields,
            fx_usd_aoa=920.0,
        )

    def test_research_hub_filters_and_multilang_fields(self) -> None:
        all_res = get_institutional_research_briefs()
        self.assertGreaterEqual(all_res["total"], 5)
        for item in all_res["items"]:
            self.assertTrue(item["title_pt"])
            self.assertTrue(item["title_en"])
            self.assertTrue(item["title_fr"])
            self.assertGreater(len(item["catalysts"]), 0)

        bai_res = get_institutional_research_briefs(ticker="BAIAAAAA")
        self.assertEqual(bai_res["total"], 1)
        self.assertEqual(bai_res["items"][0]["ticker"], "BAIAAAAA")

        macro_res = get_institutional_research_briefs(category="fixed_income_macro")
        self.assertGreaterEqual(macro_res["total"], 1)

    def test_portfolio_backtest_computes_base_100_and_drawdowns(self) -> None:
        opt = optimize_markowitz_portfolio(self.template, objective="max_sharpe", bootstrap_runs=20)
        opt_w = [a["optimal_weight_pct"] for a in opt["allocations"]]
        cur_w = [a["current_weight_pct"] for a in opt["allocations"]]
        bt = compute_portfolio_backtest(self.template, opt_w, cur_w, months=12)

        self.assertEqual(len(bt["series"]), 13)
        self.assertEqual(bt["series"][0]["optimal_nav"], 100.0)
        self.assertEqual(bt["series"][0]["benchmark_nav"], 100.0)
        s = bt["summary"]
        self.assertGreaterEqual(s["optimal_max_drawdown_pct"], 0.0)
        self.assertGreaterEqual(s["monthly_win_rate_pct"], 0.0)
        self.assertLessEqual(s["monthly_win_rate_pct"], 100.0)

    def test_portfolio_markowitz_pdf_generates_valid_pdf_bytes(self) -> None:
        opt = optimize_markowitz_portfolio(self.template, objective="max_sharpe", bootstrap_runs=25)
        opt_w = [a["optimal_weight_pct"] for a in opt["allocations"]]
        cur_w = [a["current_weight_pct"] for a in opt["allocations"]]
        bt = compute_portfolio_backtest(self.template, opt_w, cur_w, months=12)

        for lang in ("pt", "en", "fr"):
            pdf_bytes, filename = generate_portfolio_markowitz_pdf(
                opt,
                portfolio_name="Carteira Teste Institucional",
                backtest=bt,
                language=lang,
                user_label="Analista Certificado",
            )
            self.assertTrue(pdf_bytes.startswith(b"%PDF-1."), f"Invalid PDF header for {lang}")
            self.assertGreater(len(pdf_bytes), 2500)
            self.assertTrue(filename.endswith(".pdf"))

    def test_sprint6_routes_registered_on_blueprint(self) -> None:
        from flask import Flask
        from app.presentation.api.v1.market_routes import _parse_portfolio_opt_params, _safe_finite_float

        test_app = Flask(__name__)
        test_app.register_blueprint(markets_bp)
        rules = {r.rule for r in test_app.url_map.iter_rules()}
        self.assertIn("/api/v1/markets/portfolio/backtest", rules)
        self.assertIn("/api/v1/markets/portfolio/report-pdf", rules)
        self.assertIn("/api/v1/markets/research/hub", rules)
        self.assertIn("/api/v1/markets/research/notes", rules)
        self.assertIn("/api/v1/markets/research/notes/<string:note_id>", rules)

        parsed = _parse_portfolio_opt_params({"objective": "max_sharpe", "portfolio_value_usd": 2_500_000}, 920.0)
        self.assertEqual(parsed["portfolio_value_usd"], 2_500_000.0)
        self.assertEqual(parsed["fx_usd_aoa"], 920.0)
        self.assertEqual(int(_safe_finite_float(None, "months", min_val=6.0, max_val=36.0, default=12.0)), 12)

    def test_onda1_security_and_math_audit_fixes(self) -> None:
        from app.domain.financial.market_analytics import build_issuer_360_analytics
        from app.infrastructure.market_data.market_feed_adapter import parse_bodiva_bulletin_file
        from app.infrastructure.pdf.sovereign_compare_pdf import generate_sovereign_compare_pdf
        from app.presentation.api.v1.market_routes import _csv_cell, _live_usd_aoa

        # 1. All 18 seeded issuers must pass build_issuer_360_analytics without NameError
        for c in self.companies:
            peers = [p for p in self.companies if p.get("sector") == c.get("sector") and p.get("ticker") != c.get("ticker")]
            a360 = build_issuer_360_analytics(c, peers, self.yields)
            self.assertIn("shareholders", a360)
            self.assertIn("subsidiaries", a360)
            self.assertGreaterEqual(len(a360["shareholders"]), 2)

        # 2. Live FX snapshot uses "rates" key
        self.assertEqual(_live_usd_aoa({"rates": {"AOA": 935.5}}), 935.5)

        # 3. CSV formula injection sanitization
        self.assertEqual(_csv_cell("=CMD()"), "'=CMD()")
        self.assertEqual(_csv_cell("+SUM(1,2)"), "'+SUM(1,2)")
        self.assertEqual(_csv_cell("BAIAAAAA"), "BAIAAAAA")

        # 4. XML escaping on benchmark_code in sovereign PDF
        pdf_bytes, _ = generate_sovereign_compare_pdf(
            {
                "benchmark_code": "AO&OT<NR>",
                "benchmark_yield_pct": 17.5,
                "aoa_inflation_assumption_pct": 18.0,
                "summary": {"count": 1, "avg_yield_pct": 17.5, "avg_duration_years": 3.5},
                "instruments": [],
            },
            language="pt",
        )
        self.assertTrue(pdf_bytes.startswith(b"%PDF-1."))

        # 5. BODIVA bulletin deduplicates duplicate tickers & avoids bond clean price corrupting yield
        csv_data = (
            "Ticker;Cotacao;Variacao;Volume\n"
            "BAIAAAAA;92000;1.1;100\n"
            "BAIAAAAA;93000;2.2;200\n"
            "AO-OTNR-4Y;98.50;0.1;500\n"
        ).encode("utf-8")
        upd_rows, meta = parse_bodiva_bulletin_file("boletim_test.csv", csv_data, self.companies, self.yields)
        self.assertEqual(len(upd_rows), 1)
        self.assertEqual(upd_rows[0]["latest_price"], 93000.0)
        self.assertEqual(meta["updated_yields_count"], 0)

        # 6. Markowitz preserves explicit 0.0% return & deduplicates identical asset codes
        res_zero = optimize_markowitz_portfolio(
            [
                {**self.template[0], "expected_return_pct": 0.0},
                {**self.template[1], "expected_return_pct": 10.0},
                dict(self.template[0]),
            ],
            objective="min_variance",
            bootstrap_runs=15,
        )
        self.assertEqual(len(res_zero["allocations"]), 2)


if __name__ == "__main__":
    unittest.main()
