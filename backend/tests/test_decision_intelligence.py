"""Testes determinísticos do Viabiliza+ Decision Intelligence (VDI — Onda 1A)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import unittest
from uuid import uuid4

from flask import Flask, g

from app.domain.decision import (
    AssumptionStatus,
    DecisionCode,
    compare_investment_alternatives,
    evaluate_investment_decision,
    validate_project_assumptions,
)
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.decision_routes import decision_bp


def _strong_assumptions() -> FinancialAssumptions:
    return FinancialAssumptions.from_dict(
        {
            "annual_revenue_year1": "3200000",
            "revenue_growth_rate": "10",
            "opex_annual": "1950000",
            "opex_growth_rate": "5",
            "tax_rate": "25",
            "inflation_rate": "8",
            "discount_rate": "14",
            "debt_ratio": "35",
            "interest_rate": "12",
            "year1_ramp_months": 3,
            "fx_revenue_share_pct": "25",
            "fx_capex_share_pct": "30",
            "fx_opex_share_pct": "20",
            "fx_debt_share_pct": "20",
            "exchange_rate_local_per_usd": "915",
            "sector": "industry",
            "country": "AO",
        }
    )


def _weak_assumptions() -> FinancialAssumptions:
    return FinancialAssumptions.from_dict(
        {
            "annual_revenue_year1": "1500000",
            "revenue_growth_rate": "5",
            "opex_annual": "1350000",
            "opex_growth_rate": "5",
            "tax_rate": "25",
            "inflation_rate": "8",
            "discount_rate": "14",
            "debt_ratio": "65",
            "interest_rate": "16",
            "year1_ramp_months": 3,
            "exchange_rate_local_per_usd": "915",
            "sector": "industry",
            "country": "AO",
        }
    )


class TestViabilizaDecisionIntelligence(unittest.TestCase):
    def setUp(self) -> None:
        self.calc = ViabilityCalculator()

    def _run_calc(self, assump: FinancialAssumptions, inv: float = 2_000_000.0, horizon: int = 5) -> dict:
        cf = self.calc.build_cash_flows(assump, horizon, inv)
        return self.calc.calculate_indicators(assump, cf, inv, horizon).summary

    def test_strong_project_with_verified_evidences_returns_go_and_6_stress_scenarios(self) -> None:
        assump = _strong_assumptions()
        summary = self._run_calc(assump, 2_000_000.0, 5)
        evidences = [
            {"assumption_key": "revenue_growth_rate", "status": "VERIFIED", "source": "Estudo de Mercado INE/AIA 2026"},
            {"assumption_key": "operating_margin_year1", "status": "VERIFIED", "source": "Proformas Fornecedores + Observatório"},
            {"assumption_key": "exchange_rate", "status": "VERIFIED", "source": "BNA Câmbio Oficial"},
        ]
        res = evaluate_investment_decision(
            project_name="Unidade Agroindustrial Benguela",
            sector="industry",
            country="AO",
            currency="USD",
            initial_investment=2_000_000.0,
            horizon_years=5,
            assumptions=assump,
            summary=summary,
            regulatory_flags={"mandatory_license_status": "approved", "financing_secured": True},
            assumption_evidences=evidences,
            reconciliation_ok=True,
            risk_profile="dfi_balanced",
            calculator=self.calc,
        )
        self.assertEqual(res["decision"], DecisionCode.GO.value)
        self.assertEqual(len(res["stress_tests"]["scenarios"]), 6)
        self.assertTrue(res["viri"]["experimental"])
        self.assertGreaterEqual(res["viri"]["score"], 70.0)
        self.assertIn("1_recommended_decision", res["independent_opinion"])
        self.assertIn("10_limitations", res["independent_opinion"])

    def test_unviable_project_returns_no_go_with_redesign_recommendations(self) -> None:
        assump = _weak_assumptions()
        summary = self._run_calc(assump, 5_000_000.0, 5)
        res = evaluate_investment_decision(
            project_name="Fábrica Sobre-Alavancada",
            sector="industry",
            country="AO",
            currency="USD",
            initial_investment=5_000_000.0,
            horizon_years=5,
            assumptions=assump,
            summary=summary,
            risk_profile="bank_conservative",
            calculator=self.calc,
        )
        self.assertEqual(res["decision"], DecisionCode.NO_GO.value)
        gate_codes = {g["code"] for g in res["hard_gates"]}
        self.assertIn("NEGATIVE_NPV", gate_codes)
        self.assertTrue(len(res["independent_opinion"]["redesign_recommendations"]) >= 1)

    def test_refused_license_hard_gate_forces_no_go_even_on_profitable_project(self) -> None:
        assump = _strong_assumptions()
        summary = self._run_calc(assump, 2_000_000.0, 5)
        res = evaluate_investment_decision(
            project_name="Projecto Rentável Sem Licença Ambiental",
            sector="industry",
            country="AO",
            currency="USD",
            initial_investment=2_000_000.0,
            horizon_years=5,
            assumptions=assump,
            summary=summary,
            regulatory_flags={"mandatory_license_status": "refused"},
            calculator=self.calc,
        )
        self.assertEqual(res["decision"], DecisionCode.NO_GO.value)
        self.assertTrue(any(g["code"] == "ESSENTIAL_LICENSE_REFUSED" for g in res["hard_gates"]))
        self.assertTrue(res["independent_opinion"]["1_recommended_decision"]["hard_gate_override_applied"])

    def test_pending_license_or_unsecured_financing_returns_conditional_go(self) -> None:
        assump = _strong_assumptions()
        summary = self._run_calc(assump, 2_000_000.0, 5)
        res = evaluate_investment_decision(
            project_name="Projecto Licença Pendente",
            sector="industry",
            country="AO",
            currency="USD",
            initial_investment=2_000_000.0,
            horizon_years=5,
            assumptions=assump,
            summary=summary,
            regulatory_flags={"mandatory_license_status": "pending", "financing_secured": False},
            calculator=self.calc,
        )
        self.assertEqual(res["decision"], DecisionCode.CONDITIONAL_GO.value)
        self.assertGreaterEqual(len(res["independent_opinion"]["6_conditions_for_approval"]), 2)

    def test_unrealistic_assumptions_trigger_inconsistent_and_defer(self) -> None:
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "3200000",
                "revenue_growth_rate": "45",  # > 32% limite indústria
                "opex_annual": "1200000",     # 62.5% margem > 52% limite indústria
                "inflation_rate": "15",
                "discount_rate": "12",        # TMA <= inflação!
                "debt_ratio": "30",
                "interest_rate": "12",
                "sector": "industry",
            }
        )
        audit = validate_project_assumptions(assump.to_dict(), sector="industry", country="AO")
        self.assertGreaterEqual(audit["counts"][AssumptionStatus.INCONSISTENT.value], 3)

        summary = self._run_calc(assump, 2_000_000.0, 5)
        res = evaluate_investment_decision(
            project_name="Projecto Pressupostos Irrealistas",
            sector="industry",
            country="AO",
            currency="USD",
            initial_investment=2_000_000.0,
            horizon_years=5,
            assumptions=assump,
            summary=summary,
            calculator=self.calc,
        )
        self.assertEqual(res["decision"], DecisionCode.DEFER.value)
        self.assertTrue(any(g["code"] == "INCONSISTENT_ASSUMPTIONS" for g in res["hard_gates"]))

    def test_accounting_inconsistency_blocks_with_defer(self) -> None:
        assump = _strong_assumptions()
        summary = self._run_calc(assump, 2_000_000.0, 5)
        res = evaluate_investment_decision(
            project_name="Projecto Balanço Desequilibrado",
            sector="industry",
            country="AO",
            currency="USD",
            initial_investment=2_000_000.0,
            horizon_years=5,
            assumptions=assump,
            summary=summary,
            reconciliation_ok=False,
            calculator=self.calc,
        )
        self.assertEqual(res["decision"], DecisionCode.DEFER.value)
        self.assertTrue(any(g["code"] == "SEVERE_ACCOUNTING_INCONSISTENCY" for g in res["hard_gates"]))

    def test_flask_decision_routes_require_auth_and_return_opinion(self) -> None:
        pid = uuid4()
        uid = uuid4()
        assump = _strong_assumptions()
        summary = self._run_calc(assump, 2_000_000.0, 5)

        project = SimpleNamespace(
            id=pid,
            name="Projecto VDI API",
            sector=SimpleNamespace(value="industry"),
            country=SimpleNamespace(value="AO"),
            currency=SimpleNamespace(value="USD"),
            investment_amount=2_000_000.0,
        )
        actor = SimpleNamespace(id=uid, email="economista@viabiliza-africa.com", full_name="Dr. Economista")
        stored_analysis = SimpleNamespace(
            assumptions=assump.to_dict(),
            indicators_summary=summary,
            horizon_years=5,
            cash_flows=None,
        )

        decision_bp.container = SimpleNamespace(  # type: ignore[attr-defined]
            supabase_client=None,
            project_context_resolver=SimpleNamespace(
                resolve=lambda a, p: SimpleNamespace(actor=actor, project=project, is_shared=False)
            ),
            analysis_access_policy=SimpleNamespace(
                can_view_analysis=lambda a, p, *, is_shared=False: True
            ),
            analysis_repository=SimpleNamespace(find_by_project=lambda p, limit=1: [stored_analysis]),
        )

        app = Flask(__name__)
        active_user = {"user": None}

        @app.before_request
        def _inject():
            g.current_user = active_user["user"]

        app.register_blueprint(decision_bp)
        register_error_handlers(app)
        client = app.test_client()

        # Sem auth -> 401
        r_unauth = client.post(f"/api/v1/projects/{pid}/decision-opinion", json={})
        self.assertEqual(r_unauth.status_code, 401)

        # Com auth -> 200 + decisão estruturada
        active_user["user"] = actor
        r_ok = client.post(
            f"/api/v1/projects/{pid}/decision-opinion",
            json={"risk_profile": "dfi_balanced", "regulatory_flags": {"mandatory_license_status": "approved"}},
        )
        self.assertEqual(r_ok.status_code, 200)
        body = r_ok.get_json()
        self.assertIn(body["decision"], {c.value for c in DecisionCode})
        self.assertEqual(len(body["stress_tests"]["scenarios"]), 6)

    def test_sql_081_has_strict_rls_and_revoke_all(self) -> None:
        sql_path = Path(__file__).resolve().parents[1] / "migrations" / "supabase" / "081_decision_intelligence.sql"
        self.assertTrue(sql_path.exists())
        sql = sql_path.read_text(encoding="utf-8")
        self.assertIn("ENABLE ROW LEVEL SECURITY", sql)
        self.assertIn("REVOKE ALL ON TABLE public.project_assumption_evidences FROM anon, authenticated", sql)
        self.assertIn("REVOKE ALL ON TABLE public.project_decision_opinions FROM anon, authenticated", sql)

    def test_alternatives_engine_compares_5_options_with_same_horizon_and_wacc(self) -> None:
        assump = _strong_assumptions()
        res = compare_investment_alternatives(
            project_name="Fábrica Benguela",
            currency="USD",
            assumptions=assump,
            initial_investment=2_000_000.0,
            horizon_years=5,
            calculator=self.calc,
        )
        codes = [a["code"] for a in res["alternatives"]]
        self.assertEqual(codes, ["BASE_BUILD", "LEASE_EXISTING", "ACQUIRE_OPERATING", "OUTSOURCE_PRODUCTION", "DO_NOT_INVEST"])
        self.assertEqual(res["horizon_years"], 5)
        self.assertEqual(res["discount_rate_pct"], 14.0)
        self.assertNotEqual(res["recommended_code"], "DO_NOT_INVEST")

    def test_alternatives_engine_recommends_do_not_invest_when_all_options_destroy_value(self) -> None:
        assump = _weak_assumptions()
        res = compare_investment_alternatives(
            project_name="Projecto Destruidor de Valor",
            currency="USD",
            assumptions=assump,
            initial_investment=8_000_000.0,
            horizon_years=5,
            calculator=self.calc,
        )
        self.assertEqual(res["recommended_code"], "DO_NOT_INVEST")
        dni = next(a for a in res["alternatives"] if a["code"] == "DO_NOT_INVEST")
        self.assertEqual(dni["liquidity_preserved"], 8_000_000.0)

    def test_vdi_pdf_section_renders_valid_reportlab_flowables(self) -> None:
        from app.infrastructure.pdf.vdi_decision_section import (
            build_vdi_pdf_flowables,
            compute_report_vdi_payload,
        )
        assump = _strong_assumptions()
        summary = self._run_calc(assump, 2_000_000.0, 5)
        payload = compute_report_vdi_payload(
            project_name="Fábrica Benguela PDF",
            sector="industry",
            country="AO",
            currency="USD",
            initial_investment=2_000_000.0,
            horizon_years=5,
            assumptions_dict=assump.to_dict(),
            summary=summary,
        )
        self.assertIsNotNone(payload)
        vdi_res, alts_res = payload  # type: ignore[misc]
        flowables = build_vdi_pdf_flowables(vdi_res, alts_res, lang="pt", currency="USD")
        self.assertGreaterEqual(len(flowables), 6)

    def test_sprint_c1_monte_carlo_dscr_breach_lineage_and_2min_screening(self) -> None:
        from app.domain.decision import build_calculation_lineage, run_quick_investment_screening
        from app.infrastructure.financial.monte_carlo_engine import NumpyMonteCarloEngine

        assump = _strong_assumptions()
        mc = NumpyMonteCarloEngine(self.calc).simulate(
            assump, 5, 2_000_000.0, 1000, seed=42, distribution="correlated_normal"
        )
        self.assertEqual(mc.seed, 42)
        self.assertIn("p10", mc.percentiles)
        self.assertIn("p90", mc.percentiles)
        self.assertIn("probability_npv_negative_pct", mc.statistics)
        self.assertIn("probability_dscr_breach_pct", mc.statistics)

        summary = self._run_calc(assump, 2_000_000.0, 5)
        lineage = build_calculation_lineage(
            project_name="Huambo Industrial",
            currency="USD",
            assumptions=assump,
            summary=summary,
            initial_investment=2_000_000.0,
            horizon_years=5,
        )
        self.assertEqual(len(lineage["indicators"]), 6)
        self.assertEqual(len(lineage["audit_sha256"]), 64)

        scr = run_quick_investment_screening(
            {
                "project_name": "Moagem Rápida",
                "sector": "agroindustry",
                "country": "AO",
                "currency": "USD",
                "initial_investment": 1_500_000,
                "annual_revenue_year1": 1_800_000,
                "annual_opex_year1": 1_150_000,
                "debt_ratio": 40,
                "discount_rate": 14,
            }
        )
        self.assertEqual(scr["screening_level"], "LEVEL_1_SCREENING")
        self.assertIn(scr["preliminary_decision"], {c.value for c in DecisionCode})
        self.assertGreater(scr["key_metrics"]["vpl"], 0)

    def test_sprint_c2_bankability_readiness_score_and_data_room(self) -> None:
        from app.domain.decision.bankability_readiness import compute_bankability_readiness

        res = compute_bankability_readiness(
            project_name="Fábrica Benguela",
            country="AO",
            has_tax_id=True,
            has_analysis=True,
            reconciliation_ok=True,
            cost_items_count=8,
            evidences_count=3,
            assumption_quality_score=82.0,
            stress_resilience_score=90.0,
            dscr_min=1.65,
            has_debt=True,
            verified_doc_keys={"environmental_sectoral_license", "guarantees_audited_financials"},
            observatory_benchmarks_matched=20,
        )
        self.assertEqual(res["readiness_tier"], "PRONTO_COMITE")
        self.assertGreaterEqual(res["bankability_readiness_score"], 85.0)
        self.assertEqual(res["missing_mandatory_docs"], [])
        self.assertEqual(len(res["document_checklist"]), 6)

    def test_sprint_c3_continuous_revaluation_and_forecast_accuracy_mape(self) -> None:
        from app.domain.decision.continuous_revaluation import run_continuous_revaluation

        assump = _strong_assumptions()
        reval = run_continuous_revaluation(
            project_name="Fábrica Benguela Execução",
            sector="industry",
            country="AO",
            currency="USD",
            planned_assumptions=assump,
            planned_investment=2_000_000.0,
            horizon_years=5,
            actual_capex_eac=2_500_000.0,         # +25% estouro CAPEX
            actual_revenue_annualized=2_720_000.0, # -15% receita
            actual_opex_annualized=2_145_000.0,    # +10% OPEX
            schedule_delay_months=4,
            completion_pct=45.0,
            calculator=self.calc,
        )
        self.assertLess(reval["planned_vs_revaluated"]["vpl"]["delta"], 0)
        self.assertGreater(reval["forecast_accuracy"]["overall_mape_pct"], 10.0)
        self.assertGreaterEqual(len(reval["forecast_accuracy"]["deviation_drivers"]), 2)
        self.assertIn(reval["updated_vdi"]["decision"], {c.value for c in DecisionCode})

    def test_sprint_c4_portfolio_capital_rationing_exact_knapsack(self) -> None:
        from app.domain.decision.portfolio_rationing import optimize_portfolio_capital_rationing

        # Orçamento 10M: A(6M, VAL 4M) + B(4M, VAL 3.5M) = 7.5M supera C(8M, VAL 6M)
        # e exclui D (VAL negativo) e E (NO_GO)
        projects = [
            {"id": "A", "name": "Moagem A", "capex": 6_000_000, "vpl": 4_000_000, "dscr_min": 1.4},
            {"id": "B", "name": "Frio B", "capex": 4_000_000, "vpl": 3_500_000, "dscr_min": 1.5},
            {"id": "C", "name": "Cimento C", "capex": 8_000_000, "vpl": 6_000_000, "dscr_min": 1.3},
            {"id": "D", "name": "Inviável D", "capex": 2_000_000, "vpl": -500_000, "dscr_min": 0.9},
            {"id": "E", "name": "Sem Licença E", "capex": 2_000_000, "vpl": 5_000_000, "decision": "NO_GO"},
        ]
        res = optimize_portfolio_capital_rationing(projects, budget_limit=10_000_000, min_dscr=1.15, currency="USD")
        self.assertEqual(res["method_used"], "EXACT_01_BRANCH_AND_BOUND")
        self.assertEqual({p["id"] for p in res["selected_projects"]}, {"A", "B"})
        self.assertEqual(res["total_portfolio_vpl"], 7_500_000.0)
        self.assertEqual(res["budget_utilization_pct"], 100.0)


if __name__ == "__main__":
    unittest.main()
