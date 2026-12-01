"""Testes dos 6 modelos institucionais separados (World Bank, IFC, AfDB, ADB, UNIDO, MIT)."""

from __future__ import annotations

import io
from types import SimpleNamespace
import unittest
from uuid import uuid4

from docx import Document
from pptx import Presentation
from pypdf import PdfReader

from app.application.services.report_prerequisites_validator import ReportPrerequisitesValidator
from app.domain.catalog.institutional_models import (
    INSTITUTIONAL_CODES,
    INSTITUTIONAL_SPECS,
    compute_institutional_dossier,
)
from app.domain.enums.report_type import ReportType
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.pdf.report_generator import ReportPdfGenerator
from app.infrastructure.pptx.pitch_deck_generator import PitchDeckPptxGenerator
from app.presentation.schemas.report_schemas import GenerateReportSchema
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class TestInstitutionalModelsSuite(unittest.TestCase):
    def test_six_institutional_models_enum_schema_and_weights(self):
        self.assertEqual(len(INSTITUTIONAL_CODES), 6)
        for code in ("world_bank", "ifc", "afdb", "adb", "unido", "mit"):
            self.assertIn(code, ReportType.values())
            rt = ReportType(code)
            self.assertTrue(rt.is_institutional_model())
            loaded = GenerateReportSchema().load({"report_type": code})
            self.assertEqual(loaded["report_type"], code)
            weights_sum = sum(INSTITUTIONAL_SPECS[code]["weights"].values())
            self.assertAlmostEqual(weights_sum, 1.0, places=6, msg=f"Weights sum invalid for {code}")

        self.assertFalse(ReportType.INTERNATIONAL.is_institutional_model())
        self.assertFalse(ReportType.BDA.is_institutional_model())

    def test_institutional_prerequisites_require_items_and_analysis_only(self):
        pid = uuid4()
        validator = ReportPrerequisitesValidator(
            project_repository=SimpleNamespace(find_by_id=lambda _id: SimpleNamespace(id=pid)),
            cost_item_repository=SimpleNamespace(find_by_project=lambda _id: [SimpleNamespace(id=uuid4())]),
            budget_repository=SimpleNamespace(find_by_project=lambda _id: []),
            analysis_repository=SimpleNamespace(find_by_project=lambda _id, limit=1: [SimpleNamespace(id=uuid4())]),
            monte_carlo_repository=SimpleNamespace(find_by_project=lambda _id, limit=1: []),
        )
        for code in INSTITUTIONAL_CODES:
            pending = validator.collect_pending(pid, ReportType(code), currency="USD")
            self.assertEqual(pending, [], f"Model {code} had unexpected pending prerequisites: {pending}")

        # Sem Monte Carlo nem Orçamento QR, INTERNATIONAL continua a exigir esses 2 itens
        intl_pending = validator.collect_pending(pid, ReportType.INTERNATIONAL, currency="USD")
        self.assertEqual(len(intl_pending), 2)

    def test_all_six_models_generate_distinct_pdf_docx_and_pptx(self):
        vhash = "1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
        verify_url = f"https://app.viabiliza-africa.com/verify/report/{vhash}"
        expected_markers = {
            "world_bank": "MÓDULO BANCO MUNDIAL (WORLD BANK)",
            "ifc": "MÓDULO IFC: PROJECT FINANCE RING-FENCED",
            "afdb": "MÓDULO AfDB (BANCO AFRICANO DE DESENVOLVIMENTO)",
            "adb": "MÓDULO ADB: ANÁLISE ECONÓMICA CBA",
            "unido": "MÓDULO UNIDO (COMFAR III & IPPA)",
            "mit": "MÓDULO MIT: MODELAGEM QUANTITATIVA",
        }
        sectors = {
            "world_bank": "roads_bridges",
            "ifc": "energy",
            "afdb": "ports_maritime",
            "adb": "water_sanitation",
            "unido": "agroindustry",
            "mit": "education",
        }

        pdf_gen = ReportPdfGenerator()
        docx_gen = ReportDocxGenerator()
        pptx_gen = PitchDeckPptxGenerator()

        for code, marker in expected_markers.items():
            bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
            bundle.project.sector = sectors[code]
            rtype = ReportType(code)

            pdf_bytes = pdf_gen.generate(rtype, bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern")
            reader = PdfReader(io.BytesIO(pdf_bytes))
            self.assertGreaterEqual(len(reader.pages), 22)
            pdf_txt = "\n".join((p.extract_text() or "") for p in reader.pages)
            self.assertIn(marker.lower(), pdf_txt.lower(), f"Marker missing in PDF for {code}")
            self.assertIn("O Que os Números Dizem", pdf_txt)

            docx_bytes = docx_gen.generate(rtype, bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern")
            doc = Document(io.BytesIO(docx_bytes))
            doc_txt = "\n".join(p.text for p in doc.paragraphs)
            for tbl in doc.tables:
                for row in tbl.rows:
                    doc_txt += "\n" + " ".join(c.text for c in row.cells)
            self.assertIn(marker.lower(), doc_txt.lower(), f"Marker missing in DOCX for {code}")
            self.assertGreaterEqual(len(doc.inline_shapes), 3)

            pptx_bytes = pptx_gen.generate(bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern", institutional_model=code)
            prs = Presentation(io.BytesIO(pptx_bytes))
            self.assertEqual(len(prs.slides), 12)
            slide_txt = "\n".join(sh.text for sl in prs.slides for sh in sl.shapes if getattr(sh, "has_text_frame", False))
            self.assertIn(INSTITUTIONAL_SPECS[code]["short_name"].upper(), slide_txt)

    def test_unido_ippa_comfar_all_modules_greenfield_and_expansion(self):
        vhash = "fedcba0987654321fedcba0987654321fedcba0987654321fedcba0987654321"
        verify_url = f"https://app.viabiliza-africa.com/verify/report/{vhash}"
        pdf_gen = ReportPdfGenerator()
        docx_gen = ReportDocxGenerator()

        # Expansão / Modernização (UNIDO Módulo 6)
        bundle, _, _, _ = _build_bundle(currency="USD", verification_hash=vhash)
        bundle.project.sector = "manufacturing"
        bundle.project.name = "Expansão e Modernização Linha Industrial Sul"

        pdf_bytes = pdf_gen.generate(ReportType.UNIDO, bundle, verification_url=verify_url, qr_image_b64=None, template_style="classic")
        reader = PdfReader(io.BytesIO(pdf_bytes))
        self.assertGreaterEqual(len(reader.pages), 26)
        pdf_txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        for token in (
            "COMFAR",
            "OEE",
            "MÓDULO 6",
            "5 PARTICIPANTES",
            "12 ALERTAS DO AVALIADOR",
            "205 dias",
            "Expansão / Modernização",
        ):
            self.assertIn(token.lower(), pdf_txt.lower(), f"Missing UNIDO token: {token}")

        docx_bytes = docx_gen.generate(ReportType.UNIDO, bundle, verification_url=verify_url, qr_image_b64=None, template_style="classic")
        doc = Document(io.BytesIO(docx_bytes))
        doc_txt = "\n".join(p.text for p in doc.paragraphs)
        for tbl in doc.tables:
            for row in tbl.rows:
                doc_txt += "\n" + " ".join(c.text for c in row.cells)
        self.assertIn("12 Alertas".lower(), doc_txt.lower())
        self.assertIn("Expansão / Modernização".lower(), doc_txt.lower())

    def test_dynamic_pagination_scales_with_project_horizon_and_cost_items(self):
        vhash = "abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890"
        verify_url = f"https://app.viabiliza-africa.com/verify/report/{vhash}"
        pdf_gen = ReportPdfGenerator()
        docx_gen = ReportDocxGenerator()

        small_bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        small_pdf = pdf_gen.generate(ReportType.INTERNATIONAL, small_bundle, verification_url=verify_url, qr_image_b64=None)
        small_pages = len(PdfReader(io.BytesIO(small_pdf)).pages)

        large_bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        large_bundle.project.horizon_years = 15
        large_bundle.project.project_horizon_years = 15
        yrs = list(range(16))
        large_bundle.cash_flows["years"] = yrs
        for key in ("revenue", "opex", "ebitda", "depreciation", "ebit", "interest", "ebt", "tax", "net_income", "cfads", "free_cash_flow", "fcfe", "cumulative_fcf", "debt_principal", "debt_service", "delta_working_capital"):
            base_arr = list(large_bundle.cash_flows.get(key) or [0.0] * 6)
            last_v = float(base_arr[-1]) if base_arr else 0.0
            while len(base_arr) < 16:
                base_arr.append(round(last_v * 1.03, 2))
            large_bundle.cash_flows[key] = base_arr[:16]
        bs_base = list(large_bundle.cash_flows.get("balance_sheet") or [])
        if bs_base:
            tmpl = dict(bs_base[-1])
            while len(bs_base) < 16:
                nxt = dict(tmpl)
                nxt["year"] = len(bs_base)
                bs_base.append(nxt)
            large_bundle.cash_flows["balance_sheet"] = bs_base[:16]
        dscr_base = list(large_bundle.cash_flows.get("dscr_annual") or [None] + [1.8] * 5)
        while len(dscr_base) < 16:
            dscr_base.append(2.1)
        large_bundle.cash_flows["dscr_annual"] = dscr_base[:16]

        # 45 itens de custo (muito acima do antigo limite de 24)
        large_bundle.cost_items = [
            {
                "type": "capex" if i < 25 else "opex",
                "category": "Equipamentos" if i < 25 else "Matéria-Prima",
                "description": f"Item Industrial #{i + 1}",
                "origin": "Importado" if i % 3 == 0 else "Local",
                "quantity": 2,
                "unit_cost": 1_500_000.0,
                "total": 3_000_000.0,
                "supplier": f"Fornecedor {i + 1}",
            }
            for i in range(45)
        ]

        large_pdf = pdf_gen.generate(ReportType.UNIDO, large_bundle, verification_url=verify_url, qr_image_b64=None)
        large_reader = PdfReader(io.BytesIO(large_pdf))
        large_txt = "\n".join((p.extract_text() or "") for p in large_reader.pages)
        self.assertGreater(len(large_reader.pages), small_pages + 4)
        self.assertIn("Item Industrial #45", large_txt)
        self.assertIn("ANO 15", large_txt)

        large_docx = docx_gen.generate(ReportType.UNIDO, large_bundle, verification_url=verify_url, qr_image_b64=None)
        self.assertGreater(len(large_docx), 20_000)

    def test_english_translation_and_sadc_country_parametrization(self):
        vhash = "9999888877776666555544443333222211110000aaaabbbbccccddddeeeeffff"
        verify_url = f"https://app.viabiliza-africa.com/verify/report/{vhash}"
        pdf_gen = ReportPdfGenerator()
        docx_gen = ReportDocxGenerator()
        pptx_gen = PitchDeckPptxGenerator()

        en_markers = {
            "ifc": "IFC MODULE",
            "unido": "UNIDO MODULE (COMFAR III & IPPA)",
            "world_bank": "WORLD BANK MODULE",
        }

        for code, marker in en_markers.items():
            bundle, _, _, _ = _build_bundle(currency="USD", verification_hash=vhash)
            bundle.report_language = "en"
            bundle.project.country = "ZA"
            bundle.project.company_province = "Gauteng"
            bundle.project.company_municipality = "Johannesburg"
            bundle.project.sector = "energy" if code != "unido" else "manufacturing"
            rtype = ReportType(code)

            pdf_bytes = pdf_gen.generate(rtype, bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern")
            reader = PdfReader(io.BytesIO(pdf_bytes))
            pdf_txt = "\n".join((p.extract_text() or "") for p in reader.pages)
            self.assertIn(marker.lower(), pdf_txt.lower(), f"EN marker missing in PDF for {code}")
            self.assertIn("What the Numbers Say", pdf_txt)
            self.assertIn("South Africa", pdf_txt)
            self.assertIn("SARB", pdf_txt)
            self.assertNotIn("O Que os Números Dizem", pdf_txt)
            self.assertNotIn("PGC Angolano", pdf_txt)
            self.assertNotIn("BNA 10/2020", pdf_txt)
            self.assertNotIn("LENTE ", pdf_txt)

            docx_bytes = docx_gen.generate(rtype, bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern")
            doc = Document(io.BytesIO(docx_bytes))
            doc_txt = "\n".join(p.text for p in doc.paragraphs)
            for tbl in doc.tables:
                for row in tbl.rows:
                    doc_txt += "\n" + " ".join(c.text for c in row.cells)
            self.assertIn(marker.lower(), doc_txt.lower(), f"EN marker missing in DOCX for {code}")
            self.assertIn("executive summary", doc_txt.lower())
            self.assertIn("South Africa", doc_txt)
            self.assertNotIn("Sumário Executivo", doc_txt)
            self.assertNotIn("PGC Angolano", doc_txt)
            self.assertNotIn("LENTE ", doc_txt)

            pptx_bytes = pptx_gen.generate(bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern", institutional_model=code)
            prs = Presentation(io.BytesIO(pptx_bytes))
            slide_txt = "\n".join(sh.text for sl in prs.slides for sh in sl.shapes if getattr(sh, "has_text_frame", False))
            self.assertIn("EXECUTIVE SUMMARY", slide_txt.upper())
            self.assertIn("South Africa", slide_txt)
            self.assertNotIn("SUMÁRIO EXECUTIVO", slide_txt.upper())
            self.assertNotIn("LENTE ", slide_txt.upper())

        # Mozambique parametrization check
        mz_bundle, _, _, _ = _build_bundle(currency="USD", verification_hash=vhash)
        mz_bundle.report_language = "en"
        mz_bundle.project.country = "MZ"
        mz_bundle.project.company_province = "Maputo"
        mz_bundle.project.company_municipality = "Matola"
        mz_pdf = pdf_gen.generate(ReportType.INTERNATIONAL, mz_bundle, verification_url=verify_url, qr_image_b64=None)
        mz_txt = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(mz_pdf)).pages)
        self.assertIn("Mozambique", mz_txt)
        self.assertIn("Banco de Moçambique", mz_txt)
        self.assertNotIn("PGC Angolano", mz_txt)


if __name__ == "__main__":
    unittest.main()
