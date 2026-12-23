from decimal import Decimal
from types import SimpleNamespace
import unittest
from uuid import uuid4

from app.application.dto.report_data import ReportDataBundle, ReportProjectData
from app.application.interfaces.sensitivity_engine import SensitivityVariable
from app.application.services.analysis_context_builder import AnalysisContextBuilder
from app.application.services.study_integrity_validator import StudyIntegrityValidator
from app.domain.enums.cost_item_type import CostItemType
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.monte_carlo_engine import NumpyMonteCarloEngine
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.sensitivity_engine import TornadoSensitivityEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator


class TestPhase2FinancialIntegrity(unittest.TestCase):
    def setUp(self):
        self.calc = ViabilityCalculator()
        self.rec = FinancialReconciliationEngine()

    def _assert_all_20_controls(self, assumptions, horizon, capex_inv):
        cf = self.calc.build_cash_flows(assumptions, horizon, capex_inv)
        res = self.calc.calculate_indicators(assumptions, cf, capex_inv, horizon)
        rep = self.rec.validate(
            assumptions=assumptions,
            cash_flows=cf,
            summary=res.summary,
            validated_capex_items_sum=capex_inv,
            horizon_years=horizon,
        )
        self.assertTrue(rep.is_reconciled, f"Reconciliation errors: {rep.errors}")
        self.assertEqual(len(rep.checks), 20)
        return cf, res, rep

    def test_price_viable_7yr_project_reconciles_20_controls(self):
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "35000000",
                "revenue_growth_rate": "10",
                "opex_annual": "14000000",
                "opex_growth_rate": "5",
                "discount_rate": "14",
                "debt_ratio": "60",
                "interest_rate": "10",
                "amortization_system": "price",
                "loan_term_years": 7,
                "grace_period_years": 1,
                "depreciation_years": 5,
                "salvage_value_pct": "10",
            }
        )
        cf, res, _ = self._assert_all_20_controls(assump, 7, 40000000.0)
        self.assertTrue(res.summary["is_viable"])
        self.assertGreater(res.summary["vpl"], 0)
        self.assertIsNotNone(res.summary["tir"])
        self.assertGreater(res.summary["tir"], 14.0)
        self.assertNotEqual(
            next(i.value for i in res.indicators if i.key == "roa"),
            next(i.value for i in res.indicators if i.key == "roi"),
        )
        # Year 7 non_current_net == 10% salvage target == 4,000,000
        self.assertAlmostEqual(cf.balance_sheet[-1]["non_current_net"], 4000000.0, places=2)
        self.assertAlmostEqual(cf.salvage_terminal, 4000000.0, places=2)

    def test_sac_with_loan_term_exceeding_horizon_and_explicit_equity(self):
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "50000000",
                "opex_annual": "20000000",
                "discount_rate": "12",
                "equity_amount": "18000000",
                "amortization_system": "sac",
                "loan_term_years": 10,
                "grace_period_years": 1,
                "depreciation_years": 5,
            }
        )
        cf, res, _ = self._assert_all_20_controls(assump, 5, 30000000.0)
        # Explicit equity respected symmetrically across CF, BS, and summary
        self.assertAlmostEqual(res.summary["equity_amount"], 18000000.0, places=2)
        self.assertAlmostEqual(cf.balance_sheet[0]["share_capital"], 18000000.0, places=2)
        # Debt remains open at Year 5 because loan_term = 10 > horizon = 5
        self.assertGreater(cf.debt_balance[-1], 0.0)

    def test_gm_inovation_regression_ssot_reconciliation(self):
        """Caso real GM INOVATION: 33.201.088 CAPEX + 5.913.264 OPEX, 7 anos, WACC 7%."""
        builder = AnalysisContextBuilder()
        project = SimpleNamespace(
            sector="agriculture",
            investment_amount=Decimal("50000000"),
            discount_rate=Decimal("7.0"),
        )
        cost_items = [
            SimpleNamespace(item_type=CostItemType.CAPEX, total_amount=Decimal("30000000")),
            SimpleNamespace(item_type=CostItemType.CAPEX, total_amount=Decimal("3201088")),
            SimpleNamespace(item_type=CostItemType.OPEX, total_amount=Decimal("5913264")),
        ]
        stale_saved = {
            "capex_total": "3261088.0",
            "opex_annual": "6135264.0",
            "annual_revenue_year1": "4891632.00",
            "discount_rate": "7.0",
            "debt_ratio": "40",
            "interest_rate": "15",
            "nfm_stock_days": 30,
            "nfm_receivable_days": 15,
            "nfm_payable_days": 30,
            "treasury_reserve_months": 1.5,
        }
        assump = builder.build_assumptions(project, cost_items, saved=stale_saved)
        capex_inv = builder.resolve_investment(project, cost_items, assump.to_dict())
        self.assertAlmostEqual(capex_inv, 33201088.0, places=2)
        cf, res, _ = self._assert_all_20_controls(assump, 7, capex_inv)
        from app.infrastructure.financial import financial_math as fm

        self.assertFalse(res.summary["is_viable"])
        self.assertLess(res.summary["vpl"], 0)
        # VFTA-FIN-001 (V-FIN-01): TIR negativa matematicamente válida (-33.0415%) é reportada em vez de None
        raw_irr = fm.irr(cf.free_cash_flow)
        self.assertIsNotNone(raw_irr)
        self.assertLess(raw_irr, 0.0)
        self.assertAlmostEqual(fm.npv(raw_irr / 100.0, cf.free_cash_flow), 0.0, delta=1e-4)
        self.assertAlmostEqual(res.summary["tir"], round(raw_irr, 4), places=4)

    def test_no_fake_liquidity_ratios_when_current_liabilities_zero(self):
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "20000000",
                "opex_annual": "8000000",
                "nfm_payable_days": 0,
            }
        )
        cf = self.calc.build_cash_flows(assump, 5, 10000000.0)
        res = self.calc.calculate_indicators(assump, cf, 10000000.0, 5)
        liq = {i.key: i.value for i in res.indicators if i.category == "liquidez"}
        self.assertIsNone(liq["current_ratio"])
        self.assertIsNone(liq["quick_ratio"])
        self.assertIsNone(liq["cash_ratio"])

    def test_tornado_shocks_discount_rate_and_capex_non_zero(self):
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "35000000",
                "opex_annual": "14000000",
                "discount_rate": "12",
                "capex_total": "25000000",
            }
        )
        engine = TornadoSensitivityEngine(self.calc)
        vars_in = [
            SensitivityVariable("annual_revenue_year1", "Receita Ano 1", -10, 10, 35000000),
            SensitivityVariable("discount_rate", "Taxa de Desconto", -2, 2, 12),
            SensitivityVariable("capex_total", "CAPEX Total", -15, 15, 25000000),
        ]
        res = engine.analyze(assump, 5, 25000000.0, vars_in)
        by_key = {x["key"]: x for x in res.tornado_npv}
        self.assertGreater(by_key["discount_rate"]["impact"], 0.0)
        self.assertGreater(by_key["discount_rate"]["low_npv"], by_key["discount_rate"]["high_npv"])
        self.assertGreater(by_key["capex_total"]["impact"], 0.0)
        self.assertGreater(by_key["capex_total"]["low_npv"], by_key["capex_total"]["high_npv"])

    def test_monte_carlo_reproducible_seed_and_discount_rate_sensitivity(self):
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "35000000",
                "opex_annual": "14000000",
                "discount_rate": "12",
                "capex_total": "25000000",
            }
        )
        mc = NumpyMonteCarloEngine(self.calc)
        r1 = mc.simulate(assump, 5, 25000000.0, 1000, seed=42)
        r2 = mc.simulate(assump, 5, 25000000.0, 1000, seed=42)
        self.assertEqual(r1.seed, 42)
        self.assertEqual(r1.statistics, r2.statistics)
        self.assertEqual(r1.percentiles, r2.percentiles)

        # Isolate discount_rate only: must produce std > 0
        r_disc = mc.simulate(
            assump,
            5,
            25000000.0,
            1000,
            variable_std_devs={
                "revenue_growth_rate": 0.0,
                "opex_growth_rate": 0.0,
                "annual_revenue_year1": 0.0,
                "discount_rate": 3.0,
            },
            seed=99,
        )
        self.assertGreater(r_disc.statistics["std"], 1000.0)

    def test_integrity_validator_catches_spoofed_balance_diff(self):
        bundle = ReportDataBundle(
            project=ReportProjectData(
                id=uuid4(),
                name="Teste",
                description="Descrição",
                company_name="Empresa",
                company_tax_id="5000123456",
                sector="agriculture",
                country="AO",
                currency="AOA",
                investment_amount=Decimal("10000000"),
                horizon_years=5,
                discount_rate=Decimal("12"),
                status="draft",
            ),
            cash_flows={
                "years": [0, 1, 2, 3, 4, 5],
                "balance_sheet": [
                    {
                        "year": 0,
                        "total_assets": 10000000.0,
                        "total_equity_and_liabilities": 9500000.0,
                        "balance_diff": 0.0,  # spoofed!
                    }
                ],
            },
        )
        res = StudyIntegrityValidator().validate_study_integrity(bundle)
        self.assertFalse(res.is_valid)
        self.assertTrue(any("desequilibrado" in e for e in res.errors))


if __name__ == "__main__":
    unittest.main()
