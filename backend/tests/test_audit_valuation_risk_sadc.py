"""Tests for Black-Scholes Real Options, Gordon/Exit Terminal Value, VaR/CVaR Monte Carlo,
SADC University CAPM/VUIFF readiness (NA/BW/ZM/MZ), and SADC DFIs/Agencies catalog.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import unittest
from uuid import uuid4

from app.domain.catalog.academic_didactic import (
    _COUNTRY_CAPM_DEFAULTS,
    build_academic_pedagogical_pack,
)
from app.domain.catalog.institutional_models import compute_institutional_dossier
from app.domain.catalog.portal_bank_codes import portal_bank_catalog
from app.domain.catalog.vuiff_framework import get_country_institutional_profile
from app.domain.enums.financing_bank import FinancingBank
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial import financial_math as fm
from app.infrastructure.financial.monte_carlo_engine import NumpyMonteCarloEngine
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class TestAuditValuationRiskSadc(unittest.TestCase):
    def setUp(self):
        self.calc = ViabilityCalculator()
        self.rec = FinancialReconciliationEngine()

    def test_black_scholes_gordon_and_var_math(self):
        call_val = fm.black_scholes_real_option(1000.0, 900.0, 3.0, 0.10, 0.25, "call")
        put_val = fm.black_scholes_real_option(1000.0, 900.0, 3.0, 0.10, 0.25, "put")
        self.assertGreater(call_val, 300.0)
        self.assertGreater(put_val, 0.0)
        self.assertEqual(fm.black_scholes_real_option(0.0, 900.0, 3.0, 0.10, 0.25, "call"), 0.0)

        tv = fm.gordon_terminal_value(100.0, 0.10, 0.02)
        self.assertAlmostEqual(tv, 1275.0, places=2)

        samples = [-120.0, -50.0, -10.0, 0.0, 15.0, 30.0, 45.0, 60.0, 80.0, 100.0] * 10
        risk = fm.compute_var_cvar(samples)
        self.assertIn("var_95", risk)
        self.assertIn("cvar_95", risk)
        self.assertIn("var_99", risk)
        self.assertLessEqual(risk["cvar_95"], risk["var_95"])
        self.assertLessEqual(risk["var_99"], risk["var_95"])
        self.assertEqual(fm.compute_var_cvar([]), {"var_95": 0.0, "cvar_95": 0.0, "var_99": 0.0})

    def test_viability_gordon_growth_and_exit_multiple_reconcile(self):
        base = {
            "annual_revenue_year1": "35000000",
            "revenue_growth_rate": "10",
            "opex_annual": "14000000",
            "opex_growth_rate": "5",
            "discount_rate": "14",
            "debt_ratio": "50",
            "interest_rate": "10",
            "amortization_system": "price",
            "loan_term_years": 7,
            "grace_period_years": 1,
            "depreciation_years": 5,
            "salvage_value_pct": "10",
        }
        for method, extra in (
            ("gordon_growth", {"terminal_value_method": "gordon_growth", "perpetuity_growth_rate": "2.5"}),
            ("exit_multiple", {"terminal_value_method": "exit_multiple", "exit_ebitda_multiple": "5.5"}),
        ):
            assump = FinancialAssumptions.from_dict({**base, **extra})
            cf = self.calc.build_cash_flows(assump, 7, 40000000.0)
            res = self.calc.calculate_indicators(assump, cf, 40000000.0, 7)
            rep = self.rec.validate(
                assumptions=assump,
                cash_flows=cf,
                summary=res.summary,
                validated_capex_items_sum=40000000.0,
                horizon_years=7,
            )
            self.assertTrue(rep.is_reconciled, f"{method} errors: {rep.errors}")
            self.assertEqual(len(rep.checks), 20)
            self.assertEqual(res.summary["terminal_value_method"], method)
            self.assertGreater(res.summary["terminal_value"], 0.0)
            self.assertGreater(res.summary["dcf_enterprise_value"], 0.0)
            self.assertIn("expanded_npv", res.summary)
            self.assertGreaterEqual(res.summary["real_options_expand"], 0.0)

    def test_monte_carlo_triangular_and_correlated_var_cvar(self):
        engine = NumpyMonteCarloEngine(self.calc)
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "25000000",
                "revenue_growth_rate": "8",
                "opex_annual": "12000000",
                "opex_growth_rate": "5",
                "discount_rate": "13",
                "debt_ratio": "40",
                "interest_rate": "10",
            }
        )
        for dist in ("normal", "triangular", "correlated_normal"):
            mc = engine.simulate(
                assump,
                horizon_years=7,
                initial_investment=30000000.0,
                iterations=1200,
                seed=42,
                distribution=dist,
            )
            self.assertEqual(mc.iterations, 1200)
            self.assertIn("var_95", mc.statistics)
            self.assertIn("cvar_95", mc.statistics)
            self.assertIn("var_99", mc.statistics)
            self.assertLessEqual(mc.statistics["cvar_95"], mc.statistics["var_95"])
            self.assertLessEqual(mc.statistics["var_99"], mc.statistics["var_95"])

    def test_mit_real_options_dossier_black_scholes(self):
        project = SimpleNamespace(
            id=uuid4(),
            name="Corredor Logístico SADC",
            country="AO",
            currency="USD",
            sector="logistics",
            capex_estimated=5000000,
            horizon_years=7,
        )
        dossier = compute_institutional_dossier(
            model_code="MIT",
            project=project,
            assumptions={"discount_rate": 12.0},
            indicators_summary={
                "vpl": 1850000.0,
                "capex_total": 5000000.0,
                "mirr": 16.4,
                "eva_avg": 240000.0,
            },
            cash_flows={"years": [1, 2, 3, 4, 5, 6, 7], "fcff": [900000] * 7, "ebitda": [1300000] * 7},
            vuiff_data={"overall_score": 82.0},
            economic_impact={},
            equity_valuation={},
            language="pt",
        )
        self.assertEqual(dossier["spec"]["code"], "mit")
        rows = dossier.get("table_rows", [])
        self.assertEqual(len(rows), 5)
        joined = " | ".join(" ".join(map(str, r)) for r in rows)
        self.assertIn("VPL Expandido", joined)
        self.assertIn("Call Option", joined)
        self.assertIn("Put:", joined)
        self.assertIn("1,850,630", joined)
        self.assertIn("Reconciliação MIRR", joined)

    def test_sadc_university_capm_and_country_profiles(self):
        for cc, expected_agency in (("NA", "NIPDB"), ("BW", "BITC"), ("ZM", "ZDA"), ("MZ", "APIEX")):
            self.assertIn(cc, _COUNTRY_CAPM_DEFAULTS)
            profile = get_country_institutional_profile(cc)
            self.assertIn(expected_agency, profile["regulator"])
            bundle = _build_bundle()[0]
            bundle.project.country = cc
            pack = build_academic_pedagogical_pack(bundle)
            self.assertTrue(len(pack.get("capm_breakdown", {})) >= 3)

    def test_sadc_dfi_and_agency_catalog_and_svgs(self):
        expected_codes = {
            "bdc", "dbsa", "idc", "dbn", "zanaco", "bim",
            "afdb", "ifc", "tdb", "aipex", "nipdb", "bitc",
            "investsa", "zda", "apiex",
        }
        banks = portal_bank_catalog()
        codes = {b["code"] for b in banks}
        self.assertTrue(expected_codes.issubset(codes))
        banks_dir = Path(__file__).resolve().parents[2] / "frontend" / "public" / "banks"
        for code in expected_codes:
            bank_enum = FinancingBank(code)
            self.assertTrue(bank_enum.website.startswith("https://"))
            self.assertEqual(bank_enum.logo_path, f"/banks/{code}.svg")
            self.assertTrue((banks_dir / f"{code}.svg").exists(), f"Missing SVG asset for {code}")
