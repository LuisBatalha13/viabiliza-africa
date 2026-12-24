"""Testes para wiring completo de Dívida Avançada, Sazonalidade M1-M12 e Regimes de Depreciação SADC/África."""

import unittest
from decimal import Decimal

from marshmallow import ValidationError

from app.domain.catalog.depreciation_schedule import (
    _accelerated_weights,
    get_country_depreciation_regime,
    list_legal_asset_classes,
)
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.presentation.schemas.analysis_schemas import FinancialAssumptionsSchema


class TestWizardDebtSeasonalityAndDepreciation(unittest.TestCase):
    def test_financial_assumptions_roundtrip_and_clamping(self):
        # Defaults omitted from to_dict() for backwards compatibility
        base = FinancialAssumptions.from_dict({"annual_revenue_year1": "1000000"})
        d_base = base.to_dict()
        self.assertNotIn("balloon_pct", d_base)
        self.assertNotIn("moratorium_type", d_base)
        self.assertNotIn("step_up_pct", d_base)
        self.assertNotIn("year1_seasonality_weights", d_base)

        # Populated round-trip
        seas = [0.5, 0.5, 0.7, 1.0, 1.5, 1.8, 1.6, 1.3, 1.0, 0.8, 0.7, 0.6]
        rich = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "5000000",
                "balloon_pct": "25",
                "moratorium_type": "full_moratorium",
                "step_up_pct": "10",
                "year1_seasonality_weights": seas,
            }
        )
        d_rich = rich.to_dict()
        self.assertEqual(d_rich["balloon_pct"], "25")
        self.assertEqual(d_rich["moratorium_type"], "full_moratorium")
        self.assertEqual(d_rich["step_up_pct"], "10")
        self.assertEqual(d_rich["year1_seasonality_weights"], seas)

        # Bounds clamped & invalid seasonality discarded
        clamped = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "1000000",
                "balloon_pct": "99",
                "step_up_pct": "40",
                "moratorium_type": "unknown",
                "year1_seasonality_weights": [1, 2, 3],
            }
        )
        self.assertEqual(clamped.balloon_pct, Decimal("80"))
        self.assertEqual(clamped.step_up_pct, Decimal("25"))
        self.assertEqual(clamped.moratorium_type, "interest_only")
        self.assertIsNone(clamped.year1_seasonality_weights)

    def test_marshmallow_schema_validation(self):
        schema = FinancialAssumptionsSchema()
        valid = schema.load(
            {
                "balloon_pct": 30,
                "moratorium_type": "full_moratorium",
                "step_up_pct": 5,
                "year1_seasonality_weights": [1.0] * 12,
            }
        )
        self.assertEqual(valid["moratorium_type"], "full_moratorium")
        self.assertEqual(len(valid["year1_seasonality_weights"]), 12)

        for bad in (
            {"balloon_pct": 85},
            {"moratorium_type": "skip_forever"},
            {"step_up_pct": 30},
            {"year1_seasonality_weights": [1.0] * 11},
            {"year1_seasonality_weights": [-1.0] + [1.0] * 11},
        ):
            with self.assertRaises(ValidationError):
                schema.load(bad)

    def test_calculator_end_to_end_from_dict(self):
        calc = ViabilityCalculator()
        # Full moratorium capitalizes interest in Year 1
        a_mor = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "4000000",
                "opex_annual": "1500000",
                "capex_total": "2000000",
                "debt_ratio": "50",
                "interest_rate": "12",
                "loan_term_years": 5,
                "grace_period_years": 1,
                "moratorium_type": "full_moratorium",
                "balloon_pct": "30",
                "year1_seasonality_weights": [0.5, 0.5, 0.5, 0.5, 2.0, 2.5, 1.5, 1.0, 1.0, 0.5, 0.5, 1.0],
            }
        )
        cf_mor = calc.build_cash_flows(a_mor, 5, 2_000_000.0)
        self.assertEqual(cf_mor.debt_service[1], 0.0)
        self.assertIsNone(cf_mor.dscr_annual[1])
        self.assertGreater(cf_mor.debt_balance[1], cf_mor.debt_balance[0])
        # Balance sheet equation must hold EXACTLY even under capitalized moratorium interest
        for row in cf_mor.balance_sheet:
            self.assertAlmostEqual(row["total_assets"], row["total_equity_and_liabilities"], places=1)
        self.assertEqual(len(cf_mor.monthly_year1), 12)
        # Peak month M6 (weight 2.5) > trough month M1 (weight 0.5) by 5x
        self.assertAlmostEqual(
            cf_mor.monthly_year1[5]["revenue"] / cf_mor.monthly_year1[0]["revenue"],
            5.0,
            places=2,
        )

        # Balloon yields higher principal payment in final year vs 0% balloon
        a_noball = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "4000000",
                "opex_annual": "1500000",
                "capex_total": "2000000",
                "debt_ratio": "50",
                "interest_rate": "12",
                "loan_term_years": 5,
                "amortization_system": "sac",
                "balloon_pct": "0",
            }
        )
        a_ball = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "4000000",
                "opex_annual": "1500000",
                "capex_total": "2000000",
                "debt_ratio": "50",
                "interest_rate": "12",
                "loan_term_years": 5,
                "amortization_system": "sac",
                "balloon_pct": "30",
            }
        )
        cf_noball = calc.build_cash_flows(a_noball, 5, 2_000_000.0)
        cf_ball = calc.build_cash_flows(a_ball, 5, 2_000_000.0)
        self.assertGreater(cf_ball.debt_principal[5], cf_noball.debt_principal[5])

    def test_ten_african_statutory_depreciation_regimes(self):
        expected_tokens = {
            "AO": "207/15",
            "MZ": "72/2013",
            "ZA": "SARS",
            "NA": "NamRA",
            "BW": "BURS",
            "ZM": "ZRA",
            "TZ": "TRA",
            "NG": "FIRS",
            "KE": "KRA",
            "GH": "GRA",
        }
        for code, token in expected_tokens.items():
            reg = get_country_depreciation_regime(code, "en")
            self.assertEqual(reg["country"], code)
            self.assertIn(token, reg["statute"])
            classes = list_legal_asset_classes("pt", country=code)
            self.assertGreaterEqual(len(classes), 10)
            if code != "AO":
                # Ensure no Angola decree leaks into other jurisdictions
                for cls_item in classes:
                    self.assertNotIn("207/15", cls_item["legal_note"])

        # Aliases resolve properly
        self.assertEqual(get_country_depreciation_regime("Zâmbia")["country"], "ZM")
        self.assertEqual(get_country_depreciation_regime("Quénia")["country"], "KE")
        self.assertEqual(get_country_depreciation_regime("Gana")["country"], "GH")

        # Exact straight-line sums for ZM and BW
        for cc, cls_code in (
            ("ZM", "buildings_commercial"),
            ("ZM", "buildings_industrial"),
            ("ZM", "machinery_industrial"),
            ("BW", "buildings_commercial"),
        ):
            w, _, _, _ = _accelerated_weights(cc, cls_code, 5)
            self.assertIsNotNone(w)
            self.assertAlmostEqual(sum(w), 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
