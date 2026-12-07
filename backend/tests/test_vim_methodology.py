"""Testes unitários para Sprint VIM-1: VIM®, Stage-Gates UNIDO, VIRI® e Opportunity Profile."""

from __future__ import annotations

import unittest
from decimal import Decimal
from types import SimpleNamespace

from app.domain.catalog.pip_cpm_engine import (
    build_default_pip_wbs_template,
    compute_pert_metrics,
    compute_pip_cpm_schedule,
)
from app.domain.catalog.vim_methodology import (
    build_opportunity_profile,
    classify_viri_score,
    compute_vim_assessment,
    get_ecba_conversion_factors,
    get_vim_metadata,
)
from app.domain.enums.vim_enums import ProjectMode, StudyTier, VIMStage
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.presentation.schemas.analysis_schemas import FinancialAssumptionsSchema
from app.presentation.schemas.collaboration_schemas import CreateTaskSchema
from app.presentation.schemas.project_schemas import CreateProjectSchema, UpdateProjectSchema


class TestVimMethodology(unittest.TestCase):
    def test_enums_and_unido_error_margins(self) -> None:
        self.assertEqual(len(VIMStage.values()), 7)
        self.assertEqual(StudyTier.OPPORTUNITY.error_margin_pct, 30)
        self.assertEqual(StudyTier.PRE_FEASIBILITY.error_margin_pct, 20)
        self.assertEqual(StudyTier.FULL_FEASIBILITY.error_margin_pct, 10)
        self.assertEqual(StudyTier.BANKABLE_APPRAISAL.error_margin_pct, 5)
        self.assertEqual(
            set(ProjectMode.values()),
            {"greenfield", "expansion_modernization"},
        )

    def test_classify_viri_score_respects_thresholds_and_dscr(self) -> None:
        self.assertEqual(classify_viri_score(88.0, dscr_min=1.45, vpl=50000)["viri_class"], "A+")
        self.assertEqual(classify_viri_score(78.0, dscr_min=1.25, vpl=10000)["viri_class"], "A")
        # DSCR abaixo de 1.20 bloqueia classe A+ mesmo com score elevado
        self.assertEqual(classify_viri_score(88.0, dscr_min=1.05, vpl=10000)["viri_class"], "B")
        self.assertEqual(classify_viri_score(55.0)["viri_class"], "C")
        self.assertEqual(classify_viri_score(42.0)["viri_class"], "D")

    def test_opportunity_profile_uses_acip_benchmarks(self) -> None:
        project = SimpleNamespace(
            name="Moagem Industrial do Huambo",
            company_name="AgroHuambo Lda",
            sector="agroindustry",
            country="AO",
            currency="AOA",
            investment_amount=100_000_000,
            project_horizon_years=10,
            company_tax_id="5401234567",
            company_province="huambo",
            geocode_verified=True,
            bank_code="bda",
            project_mode="greenfield",
        )
        profile = build_opportunity_profile(project=project, cost_items_count=3)
        self.assertEqual(profile["error_margin_pct"], 30)
        self.assertEqual(profile["concept_note"]["capex_low_minus_30"], 70_000_000.0)
        self.assertEqual(profile["concept_note"]["capex_high_plus_30"], 130_000_000.0)
        self.assertGreaterEqual(profile["scores"]["opportunity_score"], 70.0)
        self.assertEqual(len(profile["acip_reference_items"]), 6)

    def test_compute_vim_assessment_reuses_vuiff_and_tracks_expansion(self) -> None:
        project = SimpleNamespace(
            id="11111111-1111-1111-1111-111111111111",
            name="Ampliação Linha Solar",
            company_name="Energia Sul SA",
            sector="energy",
            country="AO",
            currency="USD",
            investment_amount=5_000_000,
            discount_rate=12.0,
            promoter_type="private_corporate",
            vim_stage="validar",
            study_tier="pre_feasibility",
            project_mode="expansion_modernization",
            opportunity_profile={"scores": {"opportunity_score": 81.2}},
            swot_analysis={"strengths": ["Grid access"]},
            bankable_dossier={"esg": {"has_ethics_code": True}},
            bank_code="bfa",
        )
        summary = {
            "vpl": 1_250_000,
            "tir": 21.5,
            "dscr_min": 1.38,
            "dscr_avg": 1.52,
            "vuiff_score": 82.4,
            "enpv": 1_800_000,
            "bcr": 1.32,
        }
        res = compute_vim_assessment(
            project=project,
            indicators_summary=summary,
            cash_flows={"free_cash_flow": [-5_000_000, 1_500_000, 1_800_000, 2_000_000, 2_200_000, 2_400_000]},
            cost_items=[{"name": "Inversores", "total_amount": 1_000_000}],
            validation_runs=[{"overall_accuracy": 99.6, "certification_status": "PASSED", "grade_label": "Platinum"}],
        )
        self.assertEqual(res["methodology"]["error_margin_pct"], 20)
        self.assertEqual(res["viri"]["viri_class"], "A")
        exp_mod = next(m for m in res["modules"] if m["code"] == "VIM-EXP")
        self.assertEqual(exp_mod["status"], "in_progress")
        self.assertEqual(res["validation_lab"]["latest_accuracy_pct"], 99.6)

    def test_calculator_emits_viri_summary_fields(self) -> None:
        calc = ViabilityCalculator()
        assump = FinancialAssumptions(
            annual_revenue_year1=Decimal("120000"),
            opex_annual=Decimal("45000"),
            revenue_growth_rate=Decimal("8.0"),
            opex_growth_rate=Decimal("4.0"),
            discount_rate=Decimal("12.0"),
            tax_rate=Decimal("25.0"),
            debt_ratio=Decimal("40.0"),
            interest_rate=Decimal("10.0"),
            depreciation_years=5,
        )
        cf = calc.build_cash_flows(assump, horizon_years=5, initial_investment=180_000.0)
        result = calc.calculate_indicators(
            assump,
            cf,
            initial_investment=180_000.0,
            horizon_years=5,
            currency="AOA",
        )
        self.assertIn("viri_score", result.summary)
        self.assertIn(result.summary["viri_class"], {"A+", "A", "B", "C", "D"})
        self.assertIn("viri_gate", result.summary)

    def test_project_schemas_accept_vim_fields(self) -> None:
        meta = get_vim_metadata("pt")
        self.assertEqual(len(meta["stages"]), 7)
        upd = UpdateProjectSchema().load(
            {
                "vim_stage": "estruturar",
                "study_tier": "pre_feasibility",
                "project_mode": "expansion_modernization",
            }
        )
        self.assertEqual(upd["vim_stage"], "estruturar")
        self.assertEqual(upd["study_tier"], "pre_feasibility")
        self.assertEqual(upd["project_mode"], "expansion_modernization")
        # CreateProjectSchema rejects invalid study_tier
        with self.assertRaises(Exception):
            CreateProjectSchema().load(
                {
                    "name": "Teste",
                    "company_name": "Empresa Teste",
                    "sector": "energy",
                    "country": "AO",
                    "currency": "AOA",
                    "investment_amount": "100000",
                    "rep_full_name": "Joao Silva",
                    "rep_email": "joao@teste.ao",
                    "rep_id_number": "006151112LA041",
                    "rep_phone": "923456789",
                    "company_province": "luanda",
                    "company_municipality": "luanda",
                    "study_tier": "invalid_tier",
                }
            )

    def test_vim_exp_incremental_and_starting_balance_sheet(self) -> None:
        calc = ViabilityCalculator()
        assump = FinancialAssumptions(
            annual_revenue_year1=Decimal("250000000"),
            opex_annual=Decimal("90000000"),
            discount_rate=Decimal("12"),
            tax_rate=Decimal("25"),
            debt_ratio=Decimal("40"),
            interest_rate=Decimal("12"),
            depreciation_years=5,
            project_mode="expansion_modernization",
            baseline_revenue_without_project=Decimal("80000000"),
            baseline_opex_without_project=Decimal("35000000"),
            existing_assets_value=Decimal("150000000"),
            existing_debt_balance=Decimal("40000000"),
        )
        cf = calc.build_cash_flows(assump, horizon_years=5, initial_investment=180_000_000.0)
        res = calc.calculate_indicators(
            assump, cf, initial_investment=180_000_000.0, horizon_years=5, currency="AOA"
        )
        exp = cf.expansion_summary
        self.assertIsNotNone(exp)
        self.assertTrue(exp["is_expansion"])
        self.assertEqual(exp["without_project_fcf_annual"], 33_750_000.0)
        self.assertLess(exp["incremental_npv"], res.summary["vpl"])
        bs = exp["starting_balance_sheet"]
        self.assertEqual(bs["existing_equity_balance"], 110_000_000.0)
        self.assertEqual(bs["balance_diff"], 0.0)
        self.assertTrue(res.summary["is_expansion_project"])

        project = SimpleNamespace(
            id="22222222-2222-2222-2222-222222222222",
            name="Ampliação Fábrica",
            company_name="Indústria Norte",
            sector="manufacturing",
            country="AO",
            currency="AOA",
            investment_amount=180_000_000,
            discount_rate=12.0,
            promoter_type="private_corporate",
            vim_stage="estruturar",
            study_tier="full_feasibility",
            project_mode="expansion_modernization",
        )
        vim = compute_vim_assessment(
            project=project,
            indicators_summary=res.summary,
            cash_flows=cf.to_dict(),
        )
        exp_mod = next(m for m in vim["modules"] if m["code"] == "VIM-EXP")
        self.assertEqual(exp_mod["status"], "ready")

    def test_comfar_dual_currency_and_ecba_shadow_pricing(self) -> None:
        factors_ao = get_ecba_conversion_factors("AO")
        self.assertEqual(factors_ao["scf"], 0.90)
        self.assertEqual(factors_ao["swr"], 0.72)

        calc = ViabilityCalculator()
        assump = FinancialAssumptions(
            annual_revenue_year1=Decimal("100000000"),
            opex_annual=Decimal("40000000"),
            discount_rate=Decimal("12"),
            tax_rate=Decimal("25"),
            debt_ratio=Decimal("50"),
            interest_rate=Decimal("10"),
            country="AO",
            fx_revenue_share_pct=Decimal("60"),
            fx_capex_share_pct=Decimal("70"),
            fx_opex_share_pct=Decimal("30"),
            fx_debt_share_pct=Decimal("50"),
            exchange_rate_local_per_usd=Decimal("900"),
            ecba_scf=Decimal("0.88"),
            ecba_swr=Decimal("0.70"),
            ecba_ser_premium_pct=Decimal("15"),
            ecba_externalities_annual=Decimal("5000000"),
        )
        cf = calc.build_cash_flows(assump, horizon_years=5, initial_investment=100_000_000.0)
        res = calc.calculate_indicators(
            assump, cf, initial_investment=100_000_000.0, horizon_years=5, currency="AOA"
        )
        fx = cf.dual_currency_summary
        ecba = cf.ecba_summary
        self.assertAlmostEqual(fx["capex_fx_usd"], 77_777.78, places=1)
        self.assertGreater(fx["fx_coverage_ratio"], 1.5)
        self.assertEqual(ecba["scf"], 0.88)
        self.assertEqual(ecba["swr"], 0.70)
        self.assertEqual(ecba["ser_premium_pct"], 15.0)
        self.assertEqual(ecba["externalities_annual"], 5_000_000.0)

        parsed = FinancialAssumptionsSchema().load(
            {
                "project_mode": "expansion_modernization",
                "fx_revenue_share_pct": 45,
                "exchange_rate_local_per_usd": 915,
                "ecba_scf": 0.91,
                "ecba_swr": 0.74,
            }
        )
        self.assertEqual(parsed["project_mode"], "expansion_modernization")

    def test_pip_cpm_pert_wbs_and_raci_schedule(self) -> None:
        te, sigma, _, is_pert = compute_pert_metrics(
            optimistic_days=10.0,
            most_likely_days=16.0,
            pessimistic_days=28.0,
        )
        self.assertTrue(is_pert)
        self.assertEqual(te, 17.0)
        self.assertEqual(sigma, 3.0)

        packages, edges = build_default_pip_wbs_template(total_investment=10_000_000.0)
        self.assertEqual(len(packages), 8)
        tasks = [
            SimpleNamespace(
                id=f"00000000-0000-0000-0000-00000000000{i}",
                status="todo",
                **pkg,
            )
            for i, pkg in enumerate(packages, start=1)
        ]
        deps = [
            SimpleNamespace(
                predecessor_task_id=tasks[u].id,
                successor_task_id=tasks[v].id,
            )
            for u, v in edges
        ]
        sched = compute_pip_cpm_schedule(tasks, deps)
        self.assertEqual(sched["total_tasks"], 8)
        self.assertEqual(sched["pip_maturity"], "detailed_pip")
        self.assertGreater(sched["project_duration_days"], 180.0)
        self.assertGreaterEqual(sched["peak_parallel_tasks"], 2)
        self.assertEqual(len(sched["raci_matrix"]), 8)

        # Tarefa 3.1 (Formação, ~30.8d) em paralelo com 2.4+... deve ter folga positiva
        task_31 = next(item for item in sched["items"] if item["wbs_code"] == "3.1")
        self.assertFalse(task_31["is_critical"])
        self.assertGreater(task_31["slack_days"], 0.0)

        # Schema aceita campos PIP/WBS/RACI
        validated_task = CreateTaskSchema().load(
            {
                "title": "Montagem Subestação",
                "wbs_code": "2.5",
                "optimistic_days": 12,
                "most_likely_days": 18,
                "pessimistic_days": 30,
                "raci_responsible": "Eng. Energia",
                "phase_gate": "execution",
                "budget_allocation": 250000,
            }
        )
        self.assertEqual(validated_task["wbs_code"], "2.5")

    def test_expansion_historical_consolidated_dscr_and_extractor(self) -> None:
        from app.application.services.company_document_extractor import CompanyDocumentExtractor

        sample_balanco = (
            "BALANÇO E DEMONSTRAÇÃO DE RESULTADOS 2025\n"
            "NIF: 5401234567\n"
            "Volume de Negócios: Kz 120.000.000,00\n"
            "Custos Operacionais: Kz 78.000.000,00\n"
            "EBITDA: Kz 42.000.000,00\n"
            "Resultado Líquido do Exercício: Kz 24.500.000,00\n"
            "Total do Activo: Kz 210.000.000,00\n"
            "Empréstimos Obtidos: Kz 50.000.000,00\n"
            "Total do Capital Próprio: Kz 140.000.000,00\n"
            "Caixa e Equivalentes: Kz 18.000.000,00\n"
        )
        extracted = CompanyDocumentExtractor().extract(sample_balanco.encode("utf-8"), filename="balanco_2025.txt")
        num = extracted["financial_metrics"]["numeric"]
        self.assertEqual(num["revenue"], 120_000_000.0)
        self.assertEqual(num["opex"], 78_000_000.0)
        self.assertEqual(num["total_assets"], 210_000_000.0)
        self.assertEqual(num["total_debt"], 50_000_000.0)
        self.assertEqual(num["equity"], 140_000_000.0)
        self.assertEqual(num["cash"], 18_000_000.0)

        calc = ViabilityCalculator()
        assump = FinancialAssumptions(
            annual_revenue_year1=Decimal("260000000"),
            opex_annual=Decimal("130000000"),
            discount_rate=Decimal("14"),
            tax_rate=Decimal("25"),
            debt_ratio=Decimal("40"),
            interest_rate=Decimal("15"),
            depreciation_years=5,
            project_mode="expansion_modernization",
            baseline_revenue_growth_pct=Decimal("4"),
            existing_debt_annual_service=Decimal("15000000"),
            existing_debt_remaining_years=3,
            existing_cash_balance=Decimal("18000000"),
            current_capacity_utilization_pct=Decimal("82"),
            expansion_downtime_months=2,
            asset_disposal_proceeds=Decimal("10000000"),
            retained_earnings_contribution=Decimal("20000000"),
            historical_financials=[
                {"year": 2023, "revenue": 90_000_000, "opex": 62_000_000, "total_assets": 180_000_000, "total_debt": 65_000_000, "equity": 100_000_000},
                {"year": 2024, "revenue": 105_000_000, "opex": 70_000_000, "total_assets": 195_000_000, "total_debt": 58_000_000, "equity": 120_000_000},
                {"year": 2025, "revenue": 120_000_000, "opex": 78_000_000, "total_assets": 210_000_000, "total_debt": 50_000_000, "equity": 140_000_000, "cash": 18_000_000},
            ],
        )
        cf = calc.build_cash_flows(assump, horizon_years=5, initial_investment=160_000_000.0)
        res = calc.calculate_indicators(assump, cf, initial_investment=160_000_000.0, horizon_years=5, currency="AOA")
        exp = cf.expansion_summary
        self.assertIsNotNone(exp)
        self.assertEqual(exp["baseline_revenue_without_project"], 120_000_000.0)
        self.assertEqual(exp["starting_balance_sheet"]["existing_assets_value"], 210_000_000.0)
        self.assertEqual(exp["starting_balance_sheet"]["existing_debt_balance"], 50_000_000.0)
        self.assertEqual(exp["starting_balance_sheet"]["balance_diff"], 0.0)
        self.assertGreater(exp["downtime_y1_impact"], 0.0)
        self.assertIsNotNone(exp["consolidated_min_dscr"])
        self.assertIsNotNone(res.summary["consolidated_min_dscr"])
        hist = exp["historical_summary"]
        self.assertEqual(hist["years_count"], 3)
        self.assertEqual(hist["latest_year"], 2025)
        self.assertGreater(hist["historical_revenue_cagr_pct"], 10.0)


if __name__ == "__main__":
    unittest.main()
