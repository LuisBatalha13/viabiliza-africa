"""Testes completos do modelo Viabiliza+Africa VUIFF v1.0 (22 Capítulos + Índice Universal 0–100)."""

from __future__ import annotations

import io
import unittest

from docx import Document
from pptx import Presentation
from pypdf import PdfReader

from app.domain.catalog.vuiff_framework import (
    VUIFF_22_CHAPTERS,
    VUIFF_PILLARS_WEIGHTS,
    _vuiff_rating_and_decision,
    compute_vuiff_assessment,
)
from app.domain.enums.report_type import ReportType
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.pdf.international_report import InternationalReportPdf
from app.infrastructure.pptx.pitch_deck_generator import PitchDeckPptxGenerator
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class TestVuiffV1Framework(unittest.TestCase):
    def test_vuiff_weights_sum_to_100_and_22_chapters(self):
        self.assertEqual(len(VUIFF_22_CHAPTERS), 22)
        self.assertEqual(len(VUIFF_PILLARS_WEIGHTS), 8)
        total_w = sum(w for _, _, w in VUIFF_PILLARS_WEIGHTS)
        self.assertAlmostEqual(total_w, 1.0, places=6)

        self.assertEqual(_vuiff_rating_and_decision(92.0), ("Excelente", "Aprovar"))
        self.assertEqual(_vuiff_rating_and_decision(83.5), ("Muito Bom", "Aprovar"))
        self.assertEqual(_vuiff_rating_and_decision(74.0), ("Viável", "Aprovar com Condições"))
        self.assertEqual(_vuiff_rating_and_decision(63.0), ("Condicional", "Reestruturar"))
        self.assertEqual(_vuiff_rating_and_decision(48.0), ("Não Recomendado", "Rejeitar"))
        self.assertEqual(ReportType.INTERNATIONAL.label(), "Relatório Viabiliza+Africa (VUIFF v1.0)")

    def test_calculator_exposes_vuiff_banking_and_investment_kpis(self):
        from decimal import Decimal

        calc = ViabilityCalculator()
        assumptions = FinancialAssumptions(
            discount_rate=Decimal("12"),
            inflation_rate=Decimal("10"),
            debt_ratio=Decimal("50"),
            interest_rate=Decimal("11"),
            loan_term_years=5,
            annual_revenue_year1=Decimal("18000000"),
            opex_annual=Decimal("8500000"),
            revenue_growth_rate=Decimal("8"),
            opex_growth_rate=Decimal("5"),
            tax_rate=Decimal("25"),
            sector="agroindustry",
        )
        cf = calc.build_cash_flows(assumptions=assumptions, horizon_years=7, initial_investment=22_000_000.0)
        res = calc.calculate_indicators(assumptions=assumptions, cash_flows=cf, initial_investment=22_000_000.0, horizon_years=7)
        s = res.summary
        self.assertIn("mirr", s)
        self.assertIn("llcr", s)
        self.assertIn("icr_min", s)
        self.assertIn("debt_capacity", s)
        self.assertIn("collateral_coverage", s)
        self.assertIn("vuiff_score", s)
        self.assertIn("vuiff_rating", s)
        self.assertIn("vuiff_recommendation", s)
        self.assertIsNotNone(s["mirr"])
        self.assertIsNotNone(s["llcr"])
        self.assertGreater(s["llcr"], 0.0)
        self.assertGreater(s["vuiff_score"], 0.0)
        self.assertLessEqual(s["vuiff_score"], 100.0)

    def test_vuiff_assessment_engine_and_all_exports_pdf_docx_pptx(self):
        vhash = "f0e1d2c3b4a5968778695a4b3c2d1e0f102132435465768798a9bacbdcedfe0f"
        bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        verify_url = f"https://app.viabiliza-africa.com/verify/report/{vhash}"

        vu = compute_vuiff_assessment(
            project=bundle.project,
            assumptions=bundle.assumptions,
            indicators_summary=bundle.indicators_summary,
            cash_flows=bundle.cash_flows,
            cost_items=bundle.cost_items,
            bankable_diagnostics=bundle.bankable_diagnostics,
            monte_carlo=bundle.monte_carlo,
            ine_import_context=bundle.ine_import_context,
        )
        self.assertEqual(vu["framework"]["chapters_count"], 22)
        self.assertEqual(len(vu["risk_9_dimensions"]), 9)
        self.assertGreaterEqual(len(vu["sensitivity_7_vars"]), 7)
        self.assertEqual(len(vu["scenarios_4"]), 4)
        self.assertIn("Cenário Stress (Severo)", [x["name"] for x in vu["scenarios_4"]])
        self.assertGreaterEqual(vu["vuiff_index"]["overall_score"], 0.0)
        self.assertLessEqual(vu["vuiff_index"]["overall_score"], 100.0)

        # PDF VUIFF v1.0 completo
        pdf_bytes = InternationalReportPdf(
            bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern"
        ).build()
        reader = PdfReader(io.BytesIO(pdf_bytes))
        self.assertGreaterEqual(len(reader.pages), 22)
        pdf_txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        for marker in (
            "VUIFF v1.0",
            "Análise PESTEL",
            "Estudo Institucional e Governança",
            "Estudo Legal, Regulatório, PPPs e Fiscalidade",
            "Plano de Implementação (WBS",
            "Matriz Integrada dos 9 Riscos VUIFF",
            "Cenários IFC",
            "Cenário Stress",
            "Avaliação para Doadores e Cooperação",
            "Índice Universal de Viabilidade VUIFF v1.0",
            "LLCR",
            "MIRR",
            "ICR",
            "O Que os Números Dizem",
            "Leitura de Mercado & Benchmarking",
            "Leitura Patrimonial do Balanço",
            "Leitura de Sensibilidade & Resiliência",
        ):
            self.assertIn(marker, pdf_txt, f"Marker '{marker}' not found in VUIFF PDF")

        # DOCX VUIFF v1.0 com interpretações numéricas e gráficos PNG embutidos
        docx_bytes = ReportDocxGenerator().generate(
            ReportType.INTERNATIONAL, bundle, verification_url=verify_url, qr_image_b64=None
        )
        doc = Document(io.BytesIO(docx_bytes))
        doc_txt = "\n".join(p.text for p in doc.paragraphs)
        for tbl in doc.tables:
            for row in tbl.rows:
                doc_txt += "\n" + " ".join(c.text for c in row.cells)
        self.assertIn("VUIFF v1.0", doc_txt)
        self.assertIn("LLCR", doc_txt)
        self.assertIn("Cenário Stress", doc_txt)
        self.assertIn("Leitura Analítica da DRE Previsional", doc_txt)
        self.assertGreaterEqual(len(doc.inline_shapes), 3)

        # PPTX VUIFF v1.0 (12 slides)
        pptx_bytes = PitchDeckPptxGenerator().generate(
            bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern"
        )
        prs = Presentation(io.BytesIO(pptx_bytes))
        self.assertEqual(len(prs.slides), 12)
        slide_txt = "\n".join(
            sh.text for sl in prs.slides for sh in sl.shapes if getattr(sh, "has_text_frame", False)
        )
        self.assertIn("VUIFF", slide_txt)


if __name__ == "__main__":
    unittest.main()
