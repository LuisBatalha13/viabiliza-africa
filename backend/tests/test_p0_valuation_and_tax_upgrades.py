"""Sprint P0 tests: NOL carryforward, FCFE@Ke & net-debt exit, VUIFF dynamic SSoT, multi-stream CAGR & Year-1 monthly cashflow."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4

import openpyxl
from pypdf import PdfReader

from app.application.dto.report_data import ReportDataBundle, ReportProjectData
from app.domain.catalog.economic_context import compute_equity_valuation_metrics
from app.domain.catalog.vuiff_framework import compute_vuiff_assessment
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter
from app.infrastructure.financial import financial_math as fm
from app.infrastructure.financial.ipo_valuation_engine import compute_ipo_valuation
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.pdf.international_report import InternationalReportPdf


class TestP0ValuationAndTaxUpgrades(unittest.TestCase):
    def setUp(self) -> None:
        self.calc = ViabilityCalculator()
        self.rec = FinancialReconciliationEngine()

    def test_fifo_tax_loss_carryforward_viability_and_ipo(self):
        taxes, offsets, pools = fm.apply_tax_loss_carryforward(
            [0.0, -1000.0, -500.0, 1200.0, 600.0],
            0.25,
            carryforward_years=5,
            includes_year_zero=True,
        )
        # Y1: -1000 -> pool 1000; Y2: -500 -> pool 1500; Y3: 1200 fully offset -> tax 0, pool 300; Y4: 600-300=300 taxable -> tax 75
        self.assertEqual(taxes, [0.0, 0.0, 0.0, 0.0, 75.0])
        self.assertEqual(offsets, [0.0, 0.0, 0.0, 1200.0, 300.0])
        self.assertEqual(pools, [0.0, 1000.0, 1500.0, 300.0, 0.0])

        # Multi-year construction with interest losses in Year 1 shields Year 2 taxable income
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "30000000",
                "revenue_growth_rate": "12",
                "opex_annual": "12000000",
                "opex_growth_rate": "5",
                "discount_rate": "14",
                "debt_ratio": "60",
                "interest_rate": "12",
                "tax_rate": "25",
                "construction_years": 1,
                "grace_period_years": 1,
                "loan_term_years": 5,
                "depreciation_years": 4,
            }
        )
        cf = self.calc.build_cash_flows(assump, 5, 25_000_000.0)
        res = self.calc.calculate_indicators(assump, cf, 25_000_000.0, 5, currency="AOA")
        rep = self.rec.validate(assumptions=assump, cash_flows=cf, summary=res.summary, horizon_years=5)
        self.assertTrue(rep.is_reconciled, rep.errors)
        # Year 1 has negative EBT from construction interest; Year 2 tax is shielded below raw 25% * EBT[2]
        self.assertLess(cf.ebt[1], 0.0)
        self.assertGreater(cf.ebt[2], 0.0)
        self.assertLess(cf.tax[2], round(cf.ebt[2] * 0.25, 2))

        # IPO valuation also respects carryforward for early-loss companies
        ipo = compute_ipo_valuation(
            company_name="AngoPay IPO",
            exchange_code="BODIVA",
            country="AO",
            currency="AOA",
            sector="technology",
            is_fintech=True,
            historical_financials=[
                {"year": "2024", "revenue": 100_000_000, "cogs": 60_000_000, "gross_profit": 40_000_000, "opex": 50_000_000, "ebitda": -10_000_000, "depreciation": 5_000_000, "ebit": -15_000_000, "interest": 1_000_000, "ebt": -16_000_000, "taxes": 0, "net_income": -16_000_000, "equity": 80_000_000, "total_assets": 120_000_000}
            ],
            valuation_inputs={
                "drivers": {"revenue_growth_pct": 25.0, "gross_margin_pct": 45.0, "ebitda_margin_pct": 12.0, "da_pct_revenue": 15.0}
            },
            readiness_checklist={},
        )
        y1 = ipo["projections"]["years"][0]
        self.assertLess(y1["ebit"], 0.0)
        self.assertEqual(y1["taxes"], 0.0)

    def test_fcfe_net_debt_terminal_ke_discount_and_no_exit_double_count(self):
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "55000000",
                "revenue_growth_rate": "10",
                "opex_annual": "20000000",
                "opex_growth_rate": "5",
                "discount_rate": "14",
                "debt_ratio": "60",
                "interest_rate": "12",
                "loan_term_years": 10,  # exceeds horizon 5 so debt remains at exit
                "terminal_value_method": "exit_multiple",
                "exit_ebitda_multiple": "5.0",
                "country": "AO",
                "cap_table": [
                    {"stakeholder": "Fundadores AngoPay", "instrument": "Ordinárias A", "share_pct": 65.0},
                    {"stakeholder": "Fundo SADC Venture", "instrument": "Preferenciais Série A", "share_pct": 35.0},
                ],
            }
        )
        cf = self.calc.build_cash_flows(assump, 5, 30_000_000.0)
        res = self.calc.calculate_indicators(assump, cf, 30_000_000.0, 5, currency="AOA")
        rep = self.rec.validate(assumptions=assump, cash_flows=cf, summary=res.summary, horizon_years=5)
        self.assertTrue(rep.is_reconciled, rep.errors)

        debt_end = cf.debt_balance[-1]
        self.assertGreater(debt_end, 0.0)
        self.assertAlmostEqual(
            cf.salvage_terminal_equity,
            round(max(0.0, cf.salvage_terminal - debt_end), 2),
            places=2,
        )
        # Cost of equity >= WACC on levered project
        self.assertGreaterEqual(res.summary["cost_of_equity_ke_pct"], float(assump.discount_rate))
        expected_vpl_eq = round(fm.npv(res.summary["cost_of_equity_ke_pct"] / 100.0, cf.fcfe), 2)
        self.assertAlmostEqual(res.summary["vpl_equity"], expected_vpl_eq, places=2)

        # Equity valuation metrics must strip terminal value before adding 5x exit EV-debt
        eq_val = compute_equity_valuation_metrics(
            cash_flows=cf.to_dict(),
            indicators_summary=res.summary,
            assumptions=assump.to_dict(),
        )
        fcfe_op_only_sum = sum(cf.fcfe[1:]) - cf.salvage_terminal_equity
        self.assertAlmostEqual(eq_val["fcfe_total_operational"], round(fcfe_op_only_sum, 2), places=2)
        self.assertEqual(len(eq_val["cap_table"]), 2)
        self.assertEqual(eq_val["cap_table"][0]["stakeholder"], "Fundadores AngoPay")
        self.assertAlmostEqual(eq_val["cap_table"][0]["share_pct"], 65.0)

    def test_dynamic_vuiff_ssot_distinguishes_strong_vs_weak_projects(self):
        strong = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "60000000",
                "revenue_growth_rate": "16",
                "opex_annual": "18000000",
                "opex_growth_rate": "5",
                "discount_rate": "13",
                "debt_ratio": "40",
                "interest_rate": "10",
                "sector": "energy",
                "revenue_streams": [
                    {"name": "PPA Industrial", "annual_amount": 40_000_000, "growth_rate_pct": 18, "enabled": True},
                    {"name": "Comercial", "annual_amount": 20_000_000, "growth_rate_pct": 12, "enabled": True},
                ],
                "opex_breakdown": [
                    {"group_code": "tech", "group_label": "Tecnologia", "annual_amount": 6_000_000, "cost_behavior": "fixed"},
                    {"group_code": "reg", "group_label": "Regulação", "annual_amount": 4_000_000, "cost_behavior": "fixed"},
                    {"group_code": "ops", "group_label": "Operações", "annual_amount": 8_000_000, "cost_behavior": "variable"},
                ],
            }
        )
        weak = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "8000000",
                "revenue_growth_rate": "2",
                "opex_annual": "9500000",
                "opex_growth_rate": "12",
                "discount_rate": "18",
                "debt_ratio": "70",
                "interest_rate": "20",
                "sector": "services",
            }
        )
        cf_s = self.calc.build_cash_flows(strong, 5, 35_000_000.0)
        res_s = self.calc.calculate_indicators(strong, cf_s, 35_000_000.0, 5, currency="AOA")
        cf_w = self.calc.build_cash_flows(weak, 5, 35_000_000.0)
        res_w = self.calc.calculate_indicators(weak, cf_w, 35_000_000.0, 5, currency="AOA")

        self.assertGreater(res_s.summary["vuiff_score"] - res_w.summary["vuiff_score"], 20.0)
        self.assertLess(res_w.summary["vuiff_score"], 60.0)
        self.assertEqual(len(res_s.summary["vuiff_pillars"]), 8)

        # SSoT parity between ViabilityCalculator and compute_vuiff_assessment when given matching inputs
        proj = SimpleNamespace(
            id=uuid4(),
            name="Solar Angola",
            sector="energy",
            country="AO",
            currency="AOA",
            promoter_type="private_corporate",
            investment_amount=Decimal("35000000"),
            discount_rate=Decimal("13"),
        )
        vu_pdf = compute_vuiff_assessment(
            project=proj,
            assumptions=strong.to_dict(),
            indicators_summary=res_s.summary,
            cash_flows=cf_s.to_dict(),
            cost_items=[],
        )
        self.assertEqual(len(vu_pdf["vuiff_index"]["pillars"]), 8)
        self.assertGreater(vu_pdf["vuiff_index"]["overall_score"], 65.0)

    def test_multi_stream_cagr_fixed_variable_opex_and_year1_monthly_treasury(self):
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "100000000",
                "revenue_growth_rate": "10",
                "opex_annual": "50000000",
                "opex_growth_rate": "5",
                "discount_rate": "14",
                "debt_ratio": "30",
                "interest_rate": "12",
                "year1_ramp_months": 4,
                "revenue_streams": [
                    {"name": "Pagamentos API", "category": "API", "billing_model": "Por chamada", "annual_amount": 60_000_000, "growth_rate_pct": 25.0, "enabled": True},
                    {"name": "Subscrição B2B", "category": "B2B", "billing_model": "Mensalidade", "annual_amount": 40_000_000, "growth_rate_pct": 5.0, "enabled": True},
                ],
                "opex_breakdown": [
                    {"group_code": "tech_costs", "group_label": "Custos tecnológicos", "annual_amount": 30_000_000, "cost_behavior": "fixed"},
                    {"group_code": "commercial_costs", "group_label": "Custos comerciais", "annual_amount": 20_000_000, "cost_behavior": "variable"},
                ],
            }
        )
        cf = self.calc.build_cash_flows(assump, 5, 40_000_000.0)
        res = self.calc.calculate_indicators(assump, cf, 40_000_000.0, 5, currency="AOA")
        rep = self.rec.validate(assumptions=assump, cash_flows=cf, summary=res.summary, horizon_years=5)
        self.assertTrue(rep.is_reconciled, rep.errors)

        # Year 2 revenue reflects distinct 25% & 5% CAGRs: 60M*1.25 + 40M*1.05 = 75M + 42M = 117M (vs 110M at flat 10%)
        self.assertAlmostEqual(cf.revenue[2], 117_000_000.0, places=2)
        # Year 2 OPEX reflects 30M*(1.05)=31.5M fixed + 20M*(117/100)=23.4M variable -> 54.9M
        self.assertAlmostEqual(cf.opex[2], 54_900_000.0, places=2)
        self.assertEqual(len(cf.monthly_year1), 12)
        self.assertIsNotNone(res.summary["year1_cash_trough"])
        self.assertEqual(sum(round(m["revenue"], 2) for m in cf.monthly_year1) - cf.revenue[1] < 1.0, True)

        # Verify Excel and PDF surface Ke, Equity NPV & M1..M12 treasury cleanly
        xlsx = IndicatorsExcelExporter().export(
            res,
            project_name="Fintech P0 Test",
            sector="technology",
            country="AO",
            currency="AOA",
            assumptions=assump.to_dict(),
            horizon_years=5,
            language="pt",
        )
        wb = openpyxl.load_workbook(io.BytesIO(xlsx), data_only=False)
        cf_txt = " ".join(str(c.value) for r in wb["Cash Flow"].iter_rows() for c in r if c.value is not None)
        viab_txt = " ".join(str(c.value) for r in wb["Viabilidade"].iter_rows() for c in r if c.value is not None)
        self.assertIn("TESOURARIA MENSAL — ANO 1", cf_txt)
        self.assertIn("VPL do Accionista", viab_txt)

        bundle = ReportDataBundle(
            project=ReportProjectData(
                id=uuid4(),
                name="Fintech P0 Test",
                description="Plataforma de pagamentos multi-receita.",
                company_name="Fintech P0 S.A.",
                company_tax_id="5401234567",
                sector="technology",
                country="AO",
                currency="AOA",
                investment_amount=Decimal("40000000"),
                horizon_years=5,
                discount_rate=Decimal("14"),
                status="analyzed",
            ),
            cost_items=[],
            capex_total=Decimal("40000000"),
            opex_total=Decimal("50000000"),
            assumptions=assump.to_dict(),
            indicators_summary=res.summary,
            cash_flows=cf.to_dict(),
            report_currency="AOA",
            report_language="pt",
            exchange_rate=1.0,
        )
        pdf_bytes = InternationalReportPdf(
            bundle, verification_url="https://app.viabiliza-africa.com", qr_image_b64=None
        ).build()
        pdf_txt = " ".join(" ".join((p.extract_text() or "").split()) for p in PdfReader(io.BytesIO(pdf_bytes)).pages)
        self.assertIn("Tesouraria Mensal Ano 1", pdf_txt)
        self.assertIn("Rentabilidade do Accionista", pdf_txt)


if __name__ == "__main__":
    unittest.main()
