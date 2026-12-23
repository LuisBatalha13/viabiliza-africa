"""Testes analíticos independentes da Fase B — Sprints 04 & 05 (VFTA-FIN-001)."""

import unittest

from app.domain.catalog.country_packs import compute_capm_wacc
from app.domain.financial.formula_registry import FINANCIAL_FORMULA_REGISTRY, get_formula_spec
from app.infrastructure.financial import financial_math as fm
from app.infrastructure.financial.ipo_valuation_engine import _compute_wacc_capm


class TestVftaFormulaRegistry(unittest.TestCase):
    def test_core_formulas_registered_and_validated(self):
        for fid in (
            "VFTA-FIN-NPV-001",
            "VFTA-FIN-IRR-001",
            "VFTA-FIN-MIRR-001",
            "VFTA-FIN-PB-001",
            "VFTA-FIN-WACC-001",
            "VFTA-FIN-WACC-002",
        ):
            spec = get_formula_spec(fid)
            self.assertIsNotNone(spec, fid)
            self.assertEqual(spec.validation_status, "Validated", fid)
        self.assertGreaterEqual(len(FINANCIAL_FORMULA_REGISTRY), 10)


class TestVftaFinancialMathSprint05(unittest.TestCase):
    def test_vfta_npv_001_002_003(self):
        # VFTA-NPV-001: [-1000, 600, 600] @ 10% = 41.322314
        got1 = fm.npv(0.10, [-1000.0, 600.0, 600.0])
        self.assertAlmostEqual(got1, 41.322314, delta=1e-4)

        # VFTA-NPV-002: [-100, 50, 60, 40] @ 10% = 25.093914
        got2 = fm.npv(0.10, [-100.0, 50.0, 60.0, 40.0])
        self.assertAlmostEqual(got2, 25.093914, delta=1e-4)

        # VFTA-NPV-003: r <= -1.0 levanta ValueError (nunca 0.0)
        with self.assertRaises(ValueError):
            fm.npv(-1.0, [-100.0, 120.0])

    def test_vfta_irr_001_negative_irr_exact(self):
        # VFTA-IRR-001: [-100, 40, 40] -> -13.667504% (corrige -13.94% da auditoria antiga)
        got = fm.irr([-100.0, 40.0, 40.0])
        self.assertIsNotNone(got)
        self.assertAlmostEqual(got / 100.0, -0.13667504, delta=1e-6)

    def test_vfta_irr_002_multiple_roots_detected(self):
        # VFTA-IRR-002: [-100, 240, -142] -> 5.857864% e 34.142136%
        roots = fm.irr_roots([-100.0, 240.0, -142.0])
        self.assertEqual(len(roots), 2, f"Esperadas 2 raízes, obtidas: {roots}")
        self.assertAlmostEqual(roots[0] / 100.0, 0.05857864, delta=1e-6)
        self.assertAlmostEqual(roots[1] / 100.0, 0.34142136, delta=1e-6)
        self.assertAlmostEqual(fm.irr([-100.0, 240.0, -142.0], guess=0.05) / 100.0, 0.05857864, delta=1e-6)
        self.assertAlmostEqual(fm.irr([-100.0, 240.0, -142.0], guess=0.35) / 100.0, 0.34142136, delta=1e-6)

    def test_vfta_irr_003_micro_scale(self):
        got = fm.irr([-1e-7, 2e-7])
        self.assertIsNotNone(got)
        self.assertAlmostEqual(got / 100.0, 1.0, delta=1e-6)

    def test_vfta_irr_004_no_real_root(self):
        self.assertIsNone(fm.irr([-100.0, 200.0, -120.0]))
        self.assertEqual(fm.irr_roots([-100.0, 200.0, -120.0]), [])

    def test_vfta_mirr_001(self):
        got = fm.mirr([-100.0, 50.0, 80.0], 0.10, 0.12)
        self.assertIsNotNone(got)
        self.assertAlmostEqual(got / 100.0, 0.16619038, delta=1e-6)

    def test_vfta_payback_001_002_and_dpb(self):
        self.assertEqual(fm.payback_period([100.0, 50.0]), 0.0)
        self.assertEqual(fm.discounted_payback(0.10, [100.0, 50.0]), 0.0)
        self.assertAlmostEqual(fm.payback_period([-100.0, 40.0, 40.0, 40.0]), 2.5, delta=1e-6)
        with self.assertRaises(ValueError):
            fm.discounted_payback(-1.0, [-100.0, 120.0])

    def test_vfta_wacc_001_002_003_ipo_delegation(self):
        # AO / AOA usa Rf_local=16.5% e CRP=0% (sem dupla contagem)
        w_aoa = _compute_wacc_capm("AO", {}, debt_total=13.3, eq_approx=86.7, currency="AOA")
        ref_aoa = compute_capm_wacc(
            country_code="AO",
            currency="AOA",
            debt_ratio_pct=13.3,
            interest_rate_pct=19.5,
            tax_rate_pct=25.0,
        )
        self.assertEqual(w_aoa["risk_free_rate_pct"], 16.5)
        self.assertEqual(w_aoa["country_risk_premium_pct"], 0.0)
        self.assertAlmostEqual(w_aoa["wacc_pct"], ref_aoa["wacc_capm_pct"], delta=0.05)

        # AO / USD usa Rf_USD=4.25% + CRP=6.8%
        w_usd = _compute_wacc_capm("AO", {}, debt_total=13.3, eq_approx=86.7, currency="USD")
        self.assertEqual(w_usd["risk_free_rate_pct"], 4.25)
        self.assertEqual(w_usd["country_risk_premium_pct"], 6.8)

        # D/V = 0% -> WACC == Ke
        w_unlev = _compute_wacc_capm("AO", {}, debt_total=0.0, eq_approx=100.0, currency="AOA")
        self.assertAlmostEqual(w_unlev["wacc_pct"], w_unlev["cost_of_equity_ke_pct"], delta=0.01)


if __name__ == "__main__":
    unittest.main()
