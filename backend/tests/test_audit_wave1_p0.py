"""Testes de regressão da Onda 1 (P0 Matemática Financeira + Segurança HIGH — Auditoria 2026-12-23)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.application.use_cases.markets.market_use_cases import GetMarketsOverviewUseCase
from app.domain.catalog.pip_cpm_engine import compute_pip_cpm_schedule
from app.domain.catalog.vuiff_framework import compute_institutional_banking_and_investment_metrics
from app.domain.entities.user import UserRole
from app.domain.financial import project_finance_math as pfm
from app.domain.financial.market_analytics import (
    _build_sovereign_otnr_index,
    build_proprietary_indices,
    fit_nelson_siegel_curve,
    is_sovereign_bond,
)
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.viability_calculator import (
    ViabilityCalculator,
    _compute_dual_currency_summary,
)
from app.domain.catalog.sadc_markets_seed import get_seed_market_companies, get_seed_sovereign_yields


class TestAuditWave1FinancialP0(unittest.TestCase):
    def test_dual_currency_preserves_eur_fx_and_zero_shares(self) -> None:
        calc = ViabilityCalculator()
        assumptions = FinancialAssumptions(
            annual_revenue_year1=Decimal("1000000"),
            opex_annual=Decimal("400000"),
            revenue_growth_rate=Decimal("5"),
            opex_growth_rate=Decimal("2"),
            tax_rate=Decimal("25"),
            inflation_rate=Decimal("3"),
            discount_rate=Decimal("10"),
            debt_ratio=Decimal("40"),
            interest_rate=Decimal("5"),
            depreciation_years=5,
            exchange_rate_local_per_usd=Decimal("0.92"),
            fx_revenue_share_pct=Decimal("0"),
            fx_capex_share_pct=Decimal("0"),
            fx_opex_share_pct=Decimal("0"),
            fx_debt_share_pct=Decimal("0"),
        )
        cf = calc.build_cash_flows(assumptions, 5, 500_000.0)
        summary = _compute_dual_currency_summary(assumptions, cf, "EUR", 200_000.0)
        self.assertAlmostEqual(summary["exchange_rate_local_per_usd"], 0.92, places=2)
        self.assertEqual(summary["fx_capex_share_pct"], 0.0)
        self.assertEqual(summary["fx_opex_share_pct"], 0.0)
        self.assertEqual(summary["fx_debt_share_pct"], 0.0)

    def test_opex_by_group_variable_costs_drive_breakeven(self) -> None:
        calc = ViabilityCalculator()
        assumptions_var = FinancialAssumptions(
            annual_revenue_year1=Decimal("1000"),
            opex_annual=Decimal("600"),
            revenue_growth_rate=Decimal("0"),
            opex_growth_rate=Decimal("0"),
            tax_rate=Decimal("0"),
            inflation_rate=Decimal("0"),
            discount_rate=Decimal("10"),
            debt_ratio=Decimal("0"),
            interest_rate=Decimal("0"),
            depreciation_years=5,
            salvage_value_pct=Decimal("0"),
            opex_breakdown=[
                {"label": "Matéria-prima", "annual_amount": 400, "cost_behavior": "variable"},
                {"label": "Admin", "annual_amount": 200, "cost_behavior": "fixed"},
            ],
        )
        cf_var = calc.build_cash_flows(assumptions_var, 5, 500.0)
        res_var = calc.calculate_indicators(assumptions_var, cf_var, 500.0, 5, currency="USD")
        ind_var = {i.key: i.value for i in res_var.indicators}

        # Fixed + Dep = 200 + 100 = 300; CM ratio = (1000 - 400) / 1000 = 0.6 -> BE = 500 (not 700!)
        self.assertAlmostEqual(float(ind_var["break_even_revenue"]), 500.0, delta=5.0)
        # Tax rate 0% and interest rate 0% respected (no bogus 25% tax)
        self.assertAlmostEqual(sum(cf_var.tax[1:]), 0.0, places=2)

    def test_vuiff_delegates_to_project_finance_math_ssot_and_allows_zero_kd(self) -> None:
        cfads = [0.0, 120.0, 120.0, 120.0, 120.0]
        res_lev = compute_institutional_banking_and_investment_metrics(
            free_cash_flow=[-200.0, 100.0, 100.0, 100.0, 100.0],
            revenue=[0.0, 200.0, 200.0, 200.0, 200.0],
            opex=[0.0, 60.0, 60.0, 60.0, 60.0],
            ebitda=[0.0, 140.0, 140.0, 140.0, 140.0],
            ebit=[0.0, 120.0, 120.0, 120.0, 120.0],
            tax=[0.0, 0.0, 0.0, 0.0, 0.0],
            interest=[0.0, 0.0, 0.0, 0.0, 0.0],
            cfads=cfads,
            debt_balance=[200.0, 150.0, 100.0, 50.0, 0.0],
            discount_rate_pct=10.0,
            debt_interest_rate_pct=0.0,
            tax_rate_pct=0.0,
            debt_term_years=4,
            initial_investment=200.0,
            capex_total=200.0,
            debt_amount=200.0,
        )
        expected_llcr = pfm.llcr(cfads[1:], 200.0, 0.0, maturity_years=4)
        self.assertAlmostEqual(res_lev["llcr"], round(expected_llcr, 2), places=2)
        expected_cap = pfm.debt_capacity(cfads[1:], 0.0, 4, target_dscr=1.25)["max_debt"]
        self.assertAlmostEqual(res_lev["debt_capacity"], expected_cap, places=2)

        res_unlev = compute_institutional_banking_and_investment_metrics(
            free_cash_flow=[-200.0, 100.0, 100.0],
            revenue=[0.0, 200.0, 200.0],
            opex=[0.0, 60.0, 60.0],
            ebitda=[0.0, 140.0, 140.0],
            ebit=[0.0, 120.0, 120.0],
            tax=[0.0, 0.0, 0.0],
            interest=[0.0, 0.0, 0.0],
            cfads=[0.0, 120.0, 120.0],
            debt_balance=[0.0, 0.0, 0.0],
            discount_rate_pct=10.0,
            debt_interest_rate_pct=8.0,
            tax_rate_pct=0.0,
            debt_term_years=2,
            initial_investment=200.0,
            capex_total=200.0,
            debt_amount=0.0,
        )
        self.assertIsNone(res_unlev["llcr"])

    def test_sovereign_bond_predicate_blocks_corporate_leak_in_ivab_ot_and_ns(self) -> None:
        yields = [
            {
                "country": "AO",
                "currency": "AOA",
                "instrument_code": "AO-BT-91D",
                "issuer": "Tesouro Nacional",
                "instrument_type": "tbill",
                "source_provider": "BNA",
                "maturity_years": 0.25,
                "yield_pct": 14.0,
            },
            {
                "country": "AO",
                "currency": "AOA",
                "instrument_code": "AO-OTNR-5Y",
                "issuer": "Tesouro Nacional",
                "instrument_type": "sovereign",
                "source_provider": "BODIVA",
                "maturity_years": 5.0,
                "yield_pct": 19.0,
            },
            {
                "country": "AO",
                "currency": "AOA",
                "instrument_code": "AO-OTNR-7Y",
                "issuer": "Tesouro Nacional",
                "instrument_type": "sovereign",
                "source_provider": "BODIVA",
                "maturity_years": 7.0,
                "yield_pct": 20.0,
            },
            {
                "country": "AO",
                "currency": "AOA",
                "instrument_code": "AO-OTNR-10Y",
                "issuer": "Tesouro Nacional",
                "instrument_type": "sovereign",
                "source_provider": "BODIVA",
                "maturity_years": 10.0,
                "yield_pct": 21.0,
            },
            {
                "country": "AO",
                "currency": "AOA",
                "instrument_code": "BAIODOFA",
                "issuer": "MCOP / Banco BAI",
                "instrument_type": "bond",
                "source_provider": "Obrigações Privadas BODIVA",
                "maturity_years": 5.0,
                "yield_pct": 28.0,
            },
        ]
        self.assertFalse(is_sovereign_bond(yields[-1], exclude_tbills=True))
        self.assertFalse(is_sovereign_bond(yields[-1], exclude_tbills=False))
        self.assertTrue(is_sovereign_bond(yields[0], exclude_tbills=False))
        self.assertFalse(is_sovereign_bond(yields[0], exclude_tbills=True))

        ot_idx = _build_sovereign_otnr_index(yields, horizon="MAX_IPO")
        self.assertEqual(ot_idx["constituents_count"], 3)
        self.assertAlmostEqual(ot_idx["avg_yield_pct"], 20.0, places=2)
        # Daily carry on 20% annual is ~0.0724% (NOT a ~1.5% monthly jump!)
        self.assertLess(abs(ot_idx["change_1d_pct"]), 0.25)

        ns = fit_nelson_siegel_curve(yields, country="AO", currency="AOA")
        corp_row = next(r for r in ns["instruments"] if r["instrument_code"] == "BAIODOFA")
        self.assertEqual(corp_row["segment"], "Corporativa")

    def test_build_proprietary_indices_canonical_mode_and_eligible_count(self) -> None:
        companies = get_seed_market_companies()
        yields = get_seed_sovereign_yields()
        legacy = build_proprietary_indices(companies, yields, horizon="60S")
        ao20_leg = next(i for i in legacy if i["code"] == "iVAB-AO20")
        self.assertEqual(ao20_leg["constituents_count"], 7)
        self.assertEqual(ao20_leg["eligible_v2_count"], 6)

        canon = build_proprietary_indices(companies, yields, horizon="60S", canonical_only=True)
        ao20_can = next(i for i in canon if i["code"] == "iVAB-AO20")
        self.assertEqual(ao20_can["methodology_version"], "VFTA-iVAB-2.0.0")
        self.assertNotIn("UNTLAAAA", [w["ticker"] for w in ao20_can["weights"]])

    def test_pip_cpm_engine_uses_ssot_and_handles_cycle_fallback(self) -> None:
        t1 = SimpleNamespace(id="a", title="A", status="todo", duration_days=5)
        t2 = SimpleNamespace(id="b", title="B", status="todo", duration_days=3)
        d1 = SimpleNamespace(predecessor_task_id="a", successor_task_id="b")
        res = compute_pip_cpm_schedule([t1, t2], [d1])
        self.assertEqual(res["project_duration_days"], 8.0)
        self.assertEqual(res["critical_path_task_ids"], ["a", "b"])

        d_cyc = SimpleNamespace(predecessor_task_id="b", successor_task_id="a")
        res_cyc = compute_pip_cpm_schedule([t1, t2], [d1, d_cyc])
        self.assertEqual(res_cyc["total_tasks"], 2)

    def test_market_overview_loads_ohlcv_bulk_on_short_horizons(self) -> None:
        calls: list[list[str]] = []

        class _FakeMarketRepo:
            def list_companies(self, **_kw):
                return get_seed_market_companies()[:2]

            def list_sovereign_yields(self, **_kw):
                return get_seed_sovereign_yields()[:3]

            def list_ohlcv_history_bulk(self, tickers):
                calls.append(list(tickers))
                return {}

        class _FakeFxRepo:
            def list_rates(self):
                return []

            def get_latest_rates(self):
                return []

        class _FakeSubs:
            def get_active_subscription(self, _uid):
                return None

        class _FakeIpoEnt:
            def has_ipo_access(self, _user):
                return False

        uc = GetMarketsOverviewUseCase(_FakeMarketRepo(), _FakeFxRepo(), _FakeSubs(), _FakeIpoEnt())
        user = SimpleNamespace(id=uuid4(), role=UserRole.ADMIN)
        with patch("app.application.use_cases.markets.market_use_cases.fx_service.ensure_db_fx_loaded"):
            uc.execute(user=user, index_horizon="5S")
        self.assertEqual(len(calls), 1)

    def test_validation_lab_uses_beta_unlevered_key(self) -> None:
        p = Path(__file__).resolve().parents[1] / "app" / "domain" / "services" / "validation_lab_engine.py"
        text = p.read_text(encoding="utf-8")
        self.assertIn('v_inputs["macro"]["beta_unlevered"]', text)
        self.assertNotIn('v_inputs["macro"]["beta"]', text)


class TestAuditWave1SecurityHigh(unittest.TestCase):
    def test_migration_076_revokes_anon_on_072_tables(self) -> None:
        sql_path = (
            Path(__file__).resolve().parents[1]
            / "migrations"
            / "supabase"
            / "076_revoke_anon_on_072_tables.sql"
        )
        self.assertTrue(sql_path.exists())
        sql = sql_path.read_text(encoding="utf-8")
        for tbl in (
            "data_sources",
            "data_observations_raw",
            "fx_rates_history",
            "corporate_actions",
            "exchange_calendars",
            "ivab_index_snapshots",
        ):
            self.assertIn(tbl, sql)
        self.assertIn("REVOKE ALL", sql.upper())

    def test_bank_rate_scraper_no_verify_ssl_false(self) -> None:
        p = Path(__file__).resolve().parents[1] / "app" / "infrastructure" / "scraping" / "angolan_bank_rate_scraper.py"
        text = p.read_text(encoding="utf-8")
        self.assertNotIn('"verify_ssl": False', text)
        self.assertNotIn("verify=False", text)
        self.assertIn("allow_redirects=False", text)
        self.assertIn("validate_public_http_url", text)

    def test_erp_billing_adapters_blocks_redirects_and_caps_body(self) -> None:
        p = Path(__file__).resolve().parents[1] / "app" / "infrastructure" / "erp" / "erp_billing_adapters.py"
        text = p.read_text(encoding="utf-8")
        self.assertIn("_SAFE_OPENER", text)
        self.assertIn("MAX_RESPONSE_BYTES", text)

    def test_academia_overview_projects_public_cohort_fields_only(self) -> None:
        p = Path(__file__).resolve().parents[1] / "app" / "presentation" / "api" / "v1" / "ecosystem_routes.py"
        text = p.read_text(encoding="utf-8")
        self.assertIn("_PUBLIC_COHORT_FIELDS", text)
        self.assertNotIn('"lecturer_email"', text.split("_PUBLIC_COHORT_FIELDS")[1].split(")")[0])


if __name__ == "__main__":
    unittest.main()
