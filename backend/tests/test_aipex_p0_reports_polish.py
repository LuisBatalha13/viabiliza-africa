"""Regressão dos Quick-Wins P0 da Auditoria Executiva AIPEX (24/12/2026)."""

from __future__ import annotations

import inspect
import unittest
from types import SimpleNamespace

from app.application.interfaces.financial_calculator import (
    CashFlowProjection,
    FinancialAnalysisResult,
    IndicatorResult,
)
from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter
from app.infrastructure.pdf import fada_report, investcontrol_report, pdf_base, portfolio_markowitz_pdf
from app.infrastructure.pdf.report_themes import Paragraph as SafeParagraph
from app.infrastructure.pptx import pitch_deck_generator


class TestAipexP0ReportsPolish(unittest.TestCase):
    def test_fada_uses_xml_safe_paragraph(self) -> None:
        self.assertIs(fada_report.Paragraph, SafeParagraph)
        # Não pode lançar erro XML com &, <, >
        p = SafeParagraph("Fábrica A & B <Norte> > Sul")
        self.assertIsNotNone(p)

    def test_pdf_base_make_canvas_sets_country(self) -> None:
        src = inspect.getsource(pdf_base.PdfReportBuilder.build_pdf)
        self.assertIn("c.country =", src)

    def test_markowitz_pdf_has_no_double_sign_on_negative_returns(self) -> None:
        payload = {
            "current": {"volatility_pct": 12.0, "sharpe_ratio": 0.5, "var": {"var_99_10d_pct": -4.2, "cvar_99_10d_pct": -6.1}, "iac": {"net_return_pct": 8.0, "effective_rate_pct": 10.0}, "liquidity": {"weighted_exit_days": 5, "bottleneck_exit_days": 10}},
            "optimal": {"volatility_pct": 9.5, "sharpe_ratio": 1.1, "var": {"var_99_10d_pct": -2.8, "cvar_99_10d_pct": -4.0}, "iac": {"net_return_pct": 11.0, "effective_rate_pct": 10.0}, "liquidity": {"weighted_exit_days": 3, "bottleneck_exit_days": 7, "bottleneck_asset_code": "OT"}, "checks": {"state_exposure_pct": 60.0, "usd_linked_hedge_pct": 25.0}},
            "assets": [],
        }
        backtest = {"summary": {"optimal_total_return_pct": -3.5, "current_total_return_pct": -5.2, "benchmark_total_return_pct": -1.1, "alpha_vs_benchmark_pp": -2.4, "optimal_max_drawdown_pct": -7.8}}
        pdf_bytes, fname = portfolio_markowitz_pdf.generate_portfolio_markowitz_pdf(payload, backtest=backtest, language="pt")
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertTrue(fname.endswith(".pdf"))
        src = inspect.getsource(portfolio_markowitz_pdf.generate_portfolio_markowitz_pdf)
        self.assertNotIn("+{bs.get(", src)
        self.assertNotIn("-{cur_var.get(", src)

    def test_investcontrol_chart_uses_dynamic_value_step(self) -> None:
        src = inspect.getsource(investcontrol_report)
        self.assertNotIn("valueStep = 1\n", src)
        self.assertIn("valueStep = max(1,", src)

    def test_pitch_deck_replaces_hardcoded_12_slide_count(self) -> None:
        src = inspect.getsource(pitch_deck_generator)
        self.assertNotIn("{num_label}/12", src)
        self.assertIn("__TOTAL_SLIDES__", src)
        self.assertIn('font.name = "Calibri"', src)

    def test_excel_fx_scales_by_category_sensitivity_and_african_currencies(self) -> None:
        cf = CashFlowProjection(
            years=[0, 1],
            revenue=[0.0, 1000.0],
            opex=[0.0, 400.0],
            ebitda=[0.0, 600.0],
            depreciation=[0.0, 100.0],
            ebit=[0.0, 500.0],
            interest=[0.0, 0.0],
            ebt=[0.0, 500.0],
            tax=[0.0, 125.0],
            net_income=[0.0, 375.0],
            free_cash_flow=[-1000.0, 475.0],
            cumulative_fcf=[-1000.0, -525.0],
        )
        ind = IndicatorResult(key="vpl", label="VPL", value=1000.0, unit="XOF", category="rentabilidade")
        analysis = FinancialAnalysisResult(
            indicators=[ind],
            indicators_by_category={"rentabilidade": [ind]},
            cash_flows=cf,
            summary={"vpl": 1000.0},
        )
        sens = {"base_npv": 1000.0, "tornado_npv": [{"key": "rev", "label": "Receita", "impact": 200.0, "low_npv": 800.0, "high_npv": 1200.0}]}
        s_a, _items, s_sens, _assump, _inv = IndicatorsExcelExporter._scale_analysis_for_fx(
            analysis, 2.0, [], sens, {}, 1000.0
        )
        self.assertEqual(s_a.indicators[0].value, 2000.0)
        self.assertEqual(s_a.indicators_by_category["rentabilidade"][0].value, 2000.0)
        self.assertEqual(s_sens["base_npv"], 2000.0)
        self.assertEqual(s_sens["tornado_npv"][0]["impact"], 400.0)
        self.assertEqual(s_sens["tornado_npv"][0]["low_npv"], 1600.0)

    def test_docx_has_xml_page_and_numpages_fields(self) -> None:
        from app.infrastructure.docx import report_docx_generator

        src = inspect.getsource(report_docx_generator._InstitutionalDocxBuilder._configure_page)
        self.assertIn("PAGE", src)
        self.assertIn("NUMPAGES", src)
        self.assertIn("w:fldChar", src)


if __name__ == "__main__":
    unittest.main()
