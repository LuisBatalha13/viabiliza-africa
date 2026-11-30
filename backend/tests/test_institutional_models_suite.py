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
            "world_bank": "LENTE BANCO MUNDIAL (WORLD BANK)",
            "ifc": "LENTE IFC: PROJECT FINANCE RING-FENCED",
            "afdb": "LENTE AfDB (BANCO AFRICANO DE DESENVOLVIMENTO)",
            "adb": "LENTE ADB: ANÁLISE ECONÓMICA CBA",
            "unido": "LENTE UNIDO (COMFAR)",
            "mit": "LENTE MIT: MODELAGEM QUANTITATIVA",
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


if __name__ == "__main__":
    unittest.main()
