"""Testes de regressão do Sprint E6 (PLCR, Escudo Fiscal Dinâmico, COUNTRY_PACKS & iVAB-OT)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import unittest

from app.domain.catalog.country_packs import COUNTRY_PACKS, DEFAULT_RF_EUR_PCT
from app.domain.catalog.vuiff_framework import compute_institutional_banking_and_investment_metrics
from app.domain.financial import project_finance_math as pfm
from app.domain.financial.market_analytics import _FX_PEGGED_PROXY, _build_sovereign_otnr_index
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.viability_calculator import ViabilityCalculator


class TestSprintE6FinAndSadcCatalogs(unittest.TestCase):
    def test_plcr_wired_into_vuiff_and_viability_calculator(self) -> None:
        cfads = [0.0, 120.0, 120.0, 120.0, 120.0, 120.0]
        res = compute_institutional_banking_and_investment_metrics(
            free_cash_flow=[-200.0, 100.0, 100.0, 100.0, 100.0, 100.0],
            revenue=[0.0, 200.0, 200.0, 200.0, 200.0, 200.0],
            opex=[0.0, 60.0, 60.0, 60.0, 60.0, 60.0],
            ebitda=[0.0, 140.0, 140.0, 140.0, 140.0, 140.0],
            ebit=[0.0, 120.0, 120.0, 120.0, 120.0, 120.0],
            tax=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            interest=[0.0, 10.0, 8.0, 5.0, 0.0, 0.0],
            cfads=cfads,
            debt_balance=[200.0, 130.0, 65.0, 0.0, 0.0, 0.0],
            discount_rate_pct=12.0,
            debt_interest_rate_pct=10.0,
            tax_rate_pct=25.0,
            debt_term_years=3,
            initial_investment=200.0,
            capex_total=200.0,
            debt_amount=200.0,
        )
        expected_plcr = round(pfm.plcr(cfads[1:], 200.0, 0.10), 2)
        self.assertEqual(res["plcr"], expected_plcr)
        self.assertGreater(res["plcr"], res["llcr"])

        calc = ViabilityCalculator()
        assumptions = FinancialAssumptions(
            annual_revenue_year1=Decimal("1000"),
            opex_annual=Decimal("400"),
            revenue_growth_rate=Decimal("5"),
            opex_growth_rate=Decimal("2"),
            tax_rate=Decimal("25"),
            inflation_rate=Decimal("3"),
            discount_rate=Decimal("12"),
            debt_ratio=Decimal("50"),
            interest_rate=Decimal("10"),
            depreciation_years=5,
            loan_term_years=3,
        )
        cf = calc.build_cash_flows(assumptions, 5, 500.0)
        analysis = calc.calculate_indicators(assumptions, cf, 500.0, 5, currency="USD")
        keys = {i.key: i.value for i in analysis.indicators}
        self.assertIn("plcr", keys)
        self.assertIsNotNone(keys["plcr"])

    def test_country_packs_rf_eur_bw_prime_and_kmf_proxy(self) -> None:
        self.assertEqual(len(COUNTRY_PACKS), 29)
        for code, pack in COUNTRY_PACKS.items():
            self.assertIn("rf_eur_pct", pack, code)
            self.assertAlmostEqual(float(pack["rf_eur_pct"]), DEFAULT_RF_EUR_PCT, places=2)
        bw = COUNTRY_PACKS["BW"]
        self.assertGreaterEqual(float(bw["prime_rate_pct"]), float(bw["rf_local_pct"]))
        self.assertEqual(_FX_PEGGED_PROXY.get("KMF"), "EUR")

    def test_ivab_ot_exposes_transparent_carry_methodology_and_duration(self) -> None:
        yields = [
            {
                "country": "AO",
                "currency": "AOA",
                "instrument_code": "AO-OTNR-5Y",
                "issuer": "Tesouro Nacional",
                "instrument_type": "sovereign",
                "source_provider": "BODIVA",
                "maturity_years": 5.0,
                "coupon_pct": 18.0,
                "yield_pct": 19.5,
            },
            {
                "country": "AO",
                "currency": "AOA",
                "instrument_code": "AO-OTNR-7Y",
                "issuer": "Tesouro Nacional",
                "instrument_type": "sovereign",
                "source_provider": "BODIVA",
                "maturity_years": 7.0,
                "coupon_pct": 19.0,
                "yield_pct": 20.5,
            },
        ]
        ot = _build_sovereign_otnr_index(yields, horizon="60S")
        self.assertIsNone(ot["cap_pct"])
        self.assertEqual(ot["weighting_methodology"], "equal_weight_carry_no_mtm")
        self.assertIsNotNone(ot["avg_modified_duration"])
        self.assertGreater(float(ot["avg_modified_duration"]), 2.0)

    def test_international_report_and_validation_lab_no_hardcoded_tax_shield(self) -> None:
        base = Path(__file__).resolve().parents[1] / "app"
        rep_txt = (base / "infrastructure" / "pdf" / "international_report.py").read_text(encoding="utf-8")
        self.assertNotIn("delta_ebitda * 0.75", rep_txt)
        self.assertIn("delta_ebitda * (1.0 - tax_rate_dec)", rep_txt)

        vl_txt = (base / "domain" / "services" / "validation_lab_engine.py").read_text(encoding="utf-8")
        self.assertNotIn('"taxes": 0.0,', vl_txt)


if __name__ == "__main__":
    unittest.main()
