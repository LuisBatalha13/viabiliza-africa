"""Testes analíticos e estatísticos da Fase B — Sprints 07 & 08 (VFTA-FIN-001).

Cobre:
- V-FIN-18: NAV sem dupla contagem de caixa nem passivo circulante (BV=650 -> 650.00; Ajustado -> 795.00).
- V-FIN-20: Volatilidade do backtest de carteiras com pesos ortogonais sqrt(1 - a^2) (~20%).
- V-FIN-21..24: EVM sem dupla contagem, PV=0 sem cronograma/logs, CPI=None/SPI=None quando denom=0,
  e Change Order com escudo fiscal no FCFF e CFADS no DSCR.
- V-FIN-25: Backfill retrospectivo V-MICO contínuo (elimina salto 100 -> 10.5M).
"""

import math
from types import SimpleNamespace
import unittest

import numpy as np

from app.domain.catalog.investcontrol_evm_engine import (
    compute_evm_and_wbs_variance,
    simulate_change_order_impact,
)
from app.domain.financial.formula_registry import get_formula_spec
from app.domain.financial.portfolio_optimizer import compute_portfolio_backtest
from app.domain.services.vmico_forecast_engine import compute_composite_sector_indices
from app.infrastructure.financial.ipo_valuation_engine import compute_ipo_valuation


class TestVftaPhaseBSprints0708(unittest.TestCase):
    def test_vfin18_nav_book_value_and_adjusted_no_double_count(self):
        # NAV-REF-01: fixed=500, intang=50, cash=150, AR+Inv=250 (CA=400), CL=200, LT_debt=100, TL=300, E=650
        hist = [
            {
                "year": 2026,
                "revenue": 1000.0,
                "cogs": 500.0,
                "opex": 200.0,
                "ebitda": 300.0,
                "depreciation": 50.0,
                "ebit": 250.0,
                "interest": 10.0,
                "net_income": 180.0,
                "cash": 150.0,
                "current_assets": 400.0,
                "fixed_assets": 500.0,
                "total_assets": 950.0,
                "current_liabilities": 200.0,
                "debt_total": 100.0,
                "total_liabilities": 300.0,
                "equity": 650.0,
            }
        ]
        res_bv = compute_ipo_valuation(
            company_name="NAV Test",
            exchange_code="BODIVA",
            country="AO",
            currency="AOA",
            sector="industry",
            is_fintech=False,
            historical_financials=hist,
            valuation_inputs={
                "nav": {
                    "fair_value_tangible_assets": 500.0,
                    "intangible_assets_value": 50.0,
                }
            },
            readiness_checklist={},
        )
        self.assertAlmostEqual(res_bv["nav"]["net_asset_value"], 650.00, places=2)

        res_adj = compute_ipo_valuation(
            company_name="NAV Test",
            exchange_code="BODIVA",
            country="AO",
            currency="AOA",
            sector="industry",
            is_fintech=False,
            historical_financials=hist,
            valuation_inputs={
                "nav": {
                    "fair_value_tangible_assets": 575.0,
                    "intangible_assets_value": 120.0,
                }
            },
            readiness_checklist={},
        )
        self.assertAlmostEqual(res_adj["nav"]["net_asset_value"], 795.00, places=2)

        res_nwc = compute_ipo_valuation(
            company_name="NAV Test",
            exchange_code="BODIVA",
            country="AO",
            currency="AOA",
            sector="industry",
            is_fintech=False,
            historical_financials=hist,
            valuation_inputs={
                "nav": {
                    "fair_value_tangible_assets": 500.0,
                    "intangible_assets_value": 50.0,
                    "net_working_capital": 50.0,  # AR+Inv(250) - CL(200)
                }
            },
            readiness_checklist={},
        )
        self.assertAlmostEqual(res_nwc["nav"]["net_asset_value"], 650.00, places=2)

    def test_vfin20_backtest_benchmark_volatility_matches_target(self):
        assets = [
            {"code": "A", "name": "A", "expected_return_pct": 12.0, "volatility_pct": 18.0, "current_weight_pct": 50.0},
            {"code": "B", "name": "B", "expected_return_pct": 16.0, "volatility_pct": 22.0, "current_weight_pct": 50.0},
        ]
        # Com m_cnt grande (1200 meses) a volatilidade amostral converge para ~20.0%
        bt = compute_portfolio_backtest(
            assets,
            [50.0, 50.0],
            [50.0, 50.0],
            months=1200,
            benchmark_annual_ret_pct=10.0,
            benchmark_annual_vol_pct=20.0,
        )
        rets = [pt["benchmark_monthly_pct"] / 100.0 for pt in bt["series"][1:]]
        ann_vol = float(np.std(rets, ddof=1) * math.sqrt(12.0) * 100.0)
        self.assertGreaterEqual(ann_vol, 18.5, f"Volatilidade anualizada muito baixa: {ann_vol:.2f}%")
        self.assertLessEqual(ann_vol, 21.5, f"Volatilidade anualizada muito alta: {ann_vol:.2f}%")

    def test_vfin21_22_23_evm_no_double_count_no_fake_pv_or_cpi(self):
        baseline = SimpleNamespace(
            baseline_capex_total=100.0,
            baseline_opex_annual=0.0,
            baseline_revenue_y1=0.0,
            baseline_discount_rate_pct=12.0,
            target_npv=0.0,
            target_irr_pct=0.0,
            target_dscr=1.35,
            currency="AOA",
            wbs_tasks_json=[
                {"wbs_code": "WBS.1", "title": "T1", "phase_gate": "execution", "budget_allocation": 100.0, "initial_status": "todo"},
            ],
            capex_budget_json=[],
            opex_budget_json=[],
            revenue_budget_json=[],
            baseline_fcf_series=[],
            baseline_ebitda_series=[],
            baseline_debt_service_series=[],
        )
        # Sem logs: PV=0, EV=0, AC=0, CPI=None, SPI=None (nunca PV=50 nem SPI=1.0)
        c0 = compute_evm_and_wbs_variance(baseline=baseline, progress_logs=[], tasks=[], change_requests=[])
        self.assertEqual(c0["evm"]["pv"], 0.0)
        self.assertEqual(c0["evm"]["ev"], 0.0)
        self.assertIsNone(c0["evm"]["cpi"])
        self.assertIsNone(c0["evm"]["spi"])

        # 2 logs cumulativos (30% e 50%) com AC=0 -> EV=50 (não 80), CPI=None (não 1.2)
        logs = [
            SimpleNamespace(wbs_code="WBS.1", cost_item_code="WBS.1", cost_group="CAPEX", period_label="2026-01", physical_pct=30.0, planned_value=0.0, earned_value=30.0, committed_amount=0.0, actual_cost=0.0, revenue_actual=0.0),
            SimpleNamespace(wbs_code="WBS.1", cost_item_code="WBS.1", cost_group="CAPEX", period_label="2026-02", physical_pct=50.0, planned_value=0.0, earned_value=50.0, committed_amount=0.0, actual_cost=0.0, revenue_actual=0.0),
        ]
        c1 = compute_evm_and_wbs_variance(baseline=baseline, progress_logs=logs, tasks=[], change_requests=[])
        self.assertEqual(c1["evm"]["ev"], 50.0)
        self.assertIsNone(c1["evm"]["cpi"])

    def test_vfin24_change_order_applies_tax_shield_and_cfads(self):
        baseline = SimpleNamespace(
            baseline_capex_total=1000.0,
            baseline_opex_annual=200.0,
            baseline_revenue_y1=600.0,
            tax_rate_pct=25.0,
            target_npv=500.0,
            target_irr_pct=20.0,
            target_dscr=1.5,
            cashflow_forecast_json={
                "discount_rate_pct": 10.0,
                "free_cash_flow": [-1000.0, 400.0, 400.0, 400.0, 400.0, 400.0],
                "ebitda": [500.0, 500.0, 500.0, 500.0, 500.0],
                "cfads": [300.0, 300.0, 300.0, 300.0, 300.0],
                "debt_service": [200.0, 200.0, 200.0, 200.0, 200.0],
            },
        )
        base_sim = simulate_change_order_impact(baseline=baseline, delta_capex=0.0, delta_opex_annual=0.0, delta_days=0)
        shock_sim = simulate_change_order_impact(baseline=baseline, delta_capex=0.0, delta_opex_annual=100.0, delta_days=0)
        # Delta OPEX pós-imposto = 100 * (1 - 0.25) = 75/ano
        pv_factor = sum(1.0 / (1.10 ** t) for t in range(1, 6))
        expected_delta_npv = -75.0 * pv_factor
        self.assertAlmostEqual(shock_sim["simulated_npv"] - base_sim["simulated_npv"], expected_delta_npv, delta=0.5)
        # DSCR usa CFADS (300 - 75) / 200 = 1.125 -> round 1.12 / 1.13
        self.assertAlmostEqual(shock_sim["simulated_dscr"], (300.0 - 75.0) / 200.0, delta=0.01)

    def test_vfin25_vmico_backfill_continuous_no_10m_spike(self):
        history = {
            "cimento_50kg": [
                {"period_ym": "2026-01", "average_price": 5800.0, "currency": "AOA"},
                {"period_ym": "2026-02", "average_price": 5900.0, "currency": "AOA"},
            ],
            "tractor_4x4": [
                {"period_ym": "2026-02", "average_price": 42_000_000.0, "currency": "AOA"},
            ],
        }
        res = compute_composite_sector_indices(
            history_by_product=history,
            country_code="AO",
            display_currency="AOA",
            annual_inflation_pct=14.0,
        )
        agri_pts = res["indices"]["agriculture"]["series"]
        self.assertTrue(len(agri_pts) >= 2)
        for pt in agri_pts:
            self.assertLess(abs(pt["mom_change_pct"]), 20.0, f"Salto espúrio detectado: {pt}")

    def test_registry_updated_validated(self):
        for fid in ("VFTA-FIN-NAV-001", "VFTA-FIN-BT-001", "VFTA-FIN-EVM-001", "VFTA-FIN-VMICO-001"):
            spec = get_formula_spec(fid)
            self.assertIsNotNone(spec)
            self.assertEqual(spec.validation_status, "Validated", fid)


if __name__ == "__main__":
    unittest.main()
