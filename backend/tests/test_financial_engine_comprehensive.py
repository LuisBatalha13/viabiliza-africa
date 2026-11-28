"""Testes abrangentes do motor de cálculo financeiro (fórmulas, casos extremos, cenários e reconciliação)."""

from decimal import Decimal
from types import SimpleNamespace
import unittest
from uuid import uuid4

from app.application.interfaces.sensitivity_engine import SensitivityVariable
from app.application.services.analysis_context_builder import AnalysisContextBuilder
from app.application.use_cases.analysis.run_scenario_analysis import RunScenarioAnalysisUseCase
from app.domain.enums.cost_item_type import CostItemType
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial import financial_math as fm
from app.infrastructure.financial.monte_carlo_engine import NumpyMonteCarloEngine
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.sensitivity_engine import TornadoSensitivityEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator


class _StubCtxResolver:
    def __init__(self, project):
        self._project = project

    def resolve(self, actor_id, project_id):
        return SimpleNamespace(actor=SimpleNamespace(id=actor_id, role="user"), project=self._project)


class _AllowPolicy:
    def can_execute_analysis(self, _actor, _project):
        return True


class TestFinancialEngineComprehensive(unittest.TestCase):
    def setUp(self):
        self.calc = ViabilityCalculator()
        self.rec = FinancialReconciliationEngine()

    def test_pure_financial_math_analytical_accuracy(self):
        cfs = [-1000.0, 400.0, 400.0, 400.0, 400.0]
        rate = 0.10
        expected_npv = -1000.0 + sum(400.0 / ((1 + rate) ** t) for t in range(1, 5))
        self.assertAlmostEqual(fm.npv(rate, cfs), expected_npv, places=6)

        tir = fm.irr(cfs)
        self.assertIsNotNone(tir)
        self.assertAlmostEqual(fm.npv(tir / 100.0, cfs), 0.0, places=3)

        # Payback simples: 2 anos = 800, faltam 200 de 400 no ano 3 -> 2.5 anos
        self.assertAlmostEqual(fm.payback_period(cfs), 2.5, places=6)
        dpb = fm.discounted_payback(rate, cfs)
        self.assertIsNotNone(dpb)
        self.assertGreater(dpb, 2.5)

        pi = fm.profitability_index(rate, cfs)
        self.assertAlmostEqual(pi, 1.0 + expected_npv / 1000.0, places=6)

        mirr_val = fm.mirr(cfs, rate, rate)
        self.assertIsNotNone(mirr_val)
        self.assertGreater(mirr_val, 10.0)

    def test_amortization_price_sac_and_grace_period(self):
        for system in ("price", "sac"):
            sched = fm.build_amortization_schedule(12_000_000.0, 0.12, 6, system=system, grace_years=2)
            self.assertEqual(len(sched), 6)
            self.assertEqual(sched[0]["principal"], 0.0)
            self.assertEqual(sched[1]["principal"], 0.0)
            self.assertAlmostEqual(sched[0]["interest"], 1_440_000.0, places=2)
            self.assertAlmostEqual(sum(r["principal"] for r in sched), 12_000_000.0, places=1)
            self.assertEqual(sched[-1]["closing_balance"], 0.0)

    def test_zero_debt_and_full_debt_with_20_controls(self):
        for debt_ratio in ("0", "100"):
            assump = FinancialAssumptions.from_dict(
                {
                    "annual_revenue_year1": "40000000",
                    "opex_annual": "18000000",
                    "discount_rate": "13",
                    "debt_ratio": debt_ratio,
                    "interest_rate": "14",
                    "tax_rate": "25",
                    "depreciation_years": 5,
                }
            )
            cf = self.calc.build_cash_flows(assump, 5, 25_000_000.0)
            res = self.calc.calculate_indicators(assump, cf, 25_000_000.0, 5)
            rep = self.rec.validate(
                assumptions=assump,
                cash_flows=cf,
                summary=res.summary,
                validated_capex_items_sum=25_000_000.0,
                horizon_years=5,
            )
            self.assertTrue(rep.is_reconciled, f"debt={debt_ratio}: {rep.errors}")
            self.assertGreaterEqual(len(res.indicators), 60)
            if debt_ratio == "0":
                ic = next(i.value for i in res.indicators if i.key == "interest_coverage")
                self.assertIsNone(ic)
                self.assertIsNone(res.summary["dscr_min"])

    def test_explicit_equity_aligns_indicator_debt_and_equity_ratios(self):
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "45000000",
                "opex_annual": "18000000",
                "discount_rate": "12",
                "debt_ratio": "40",  # deve ser suplantado pela proporção efectiva do equity_amount
                "equity_amount": "15000000",
                "amortization_system": "sac",
                "loan_term_years": 5,
            }
        )
        cf = self.calc.build_cash_flows(assump, 5, 25_000_000.0)
        res = self.calc.calculate_indicators(assump, cf, 25_000_000.0, 5)
        ind_debt_ratio = next(i.value for i in res.indicators if i.key == "debt_ratio")
        ind_eq_ratio = next(i.value for i in res.indicators if i.key == "equity_ratio")
        self.assertAlmostEqual(ind_debt_ratio, res.summary["debt_ratio"], places=3)
        self.assertAlmostEqual(ind_debt_ratio + ind_eq_ratio, 100.0, places=3)

    def test_negative_cash_flow_triggers_overdraft_while_balancing_sheet(self):
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "3000000",
                "opex_annual": "9000000",
                "discount_rate": "14",
                "debt_ratio": "50",
                "interest_rate": "15",
                "depreciation_years": 5,
            }
        )
        cf = self.calc.build_cash_flows(assump, 5, 20_000_000.0)
        res = self.calc.calculate_indicators(assump, cf, 20_000_000.0, 5)
        rep = self.rec.validate(assumptions=assump, cash_flows=cf, summary=res.summary, horizon_years=5)
        self.assertTrue(rep.is_reconciled, rep.errors)
        self.assertFalse(res.summary["is_viable"])
        self.assertTrue(any(row["bank_overdraft"] > 0 for row in cf.balance_sheet[1:]))

    def test_scenarios_tornado_and_monte_carlo_engines(self):
        project = SimpleNamespace(
            sector="comercio",
            investment_amount=Decimal("20000000"),
            discount_rate=Decimal("14"),
            project_horizon_years=5,
        )
        cost_items = [
            SimpleNamespace(item_type=CostItemType.CAPEX, total_amount=Decimal("20000000")),
            SimpleNamespace(item_type=CostItemType.OPEX, total_amount=Decimal("10000000")),
        ]
        saved = {"annual_revenue_year1": "35000000", "opex_annual": "10000000", "discount_rate": "14"}
        uc = RunScenarioAnalysisUseCase(
            context_resolver=_StubCtxResolver(project),
            analysis_policy=_AllowPolicy(),
            context_builder=AnalysisContextBuilder(),
            project_repository=SimpleNamespace(),
            cost_item_repository=SimpleNamespace(find_by_project=lambda _pid: cost_items),
            calculator=self.calc,
            assumptions_repository=SimpleNamespace(find_by_project=lambda _pid: saved),
        )
        scen_out = uc.execute(actor_id=uuid4(), project_id=uuid4())
        by_code = {s["code"]: s for s in scen_out["scenarios"]}
        self.assertGreaterEqual(by_code["optimistic"]["npv"], by_code["base"]["npv"])
        self.assertGreaterEqual(by_code["base"]["npv"], by_code["conservative"]["npv"])

        assump = FinancialAssumptions.from_dict(saved)
        sens = TornadoSensitivityEngine(self.calc).analyze(
            assump,
            5,
            20_000_000.0,
            [
                SensitivityVariable("annual_revenue_year1", "Receita", 35_000_000.0, -15, 15),
                SensitivityVariable("opex_annual", "OPEX", 10_000_000.0, -15, 15),
                SensitivityVariable("discount_rate", "Taxa Desconto", 14.0, -2, 2),
            ],
        )
        impacts = [item["impact"] for item in sens.tornado_npv]
        self.assertEqual(impacts, sorted(impacts, reverse=True))

        mc1 = NumpyMonteCarloEngine(self.calc).simulate(assump, 5, 20_000_000.0, 1000, seed=123)
        mc2 = NumpyMonteCarloEngine(self.calc).simulate(assump, 5, 20_000_000.0, 1000, seed=123)
        self.assertEqual(mc1.statistics, mc2.statistics)
        self.assertEqual(mc1.probability_npv_positive, mc2.probability_npv_positive)


if __name__ == "__main__":
    unittest.main()
