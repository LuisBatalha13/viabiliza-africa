"""Testes unitários para Sprint VIM-1: VIM®, Stage-Gates UNIDO, VIRI® e Opportunity Profile."""

from __future__ import annotations

import unittest
from decimal import Decimal
from types import SimpleNamespace

from app.domain.catalog.vim_methodology import (
    build_opportunity_profile,
    classify_viri_score,
    compute_vim_assessment,
    get_vim_metadata,
)
from app.domain.enums.vim_enums import ProjectMode, StudyTier, VIMStage
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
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


if __name__ == "__main__":
    unittest.main()
