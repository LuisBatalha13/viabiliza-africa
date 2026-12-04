"""Testes do Manual Didático ViabilizA+ Academia (PT/EN, PDF, DOCX & Rotas REST)."""

from __future__ import annotations

import io
import unittest
import zipfile

from app.domain.catalog.academia_manual import get_academia_manual
from app.infrastructure.docx.academia_manual_docx import generate_academia_manual_docx
from app.infrastructure.pdf.academia_manual_pdf import generate_academia_manual_pdf


class AcademiaManualTests(unittest.TestCase):
    def test_pt_and_en_catalog_cover_6_chapters_and_syllabus(self) -> None:
        for lang in ("pt", "en"):
            m = get_academia_manual(lang)
            self.assertEqual(m["language"], lang)
            self.assertEqual(len(m["chapters"]), 6)
            self.assertGreaterEqual(len(m["syllabus_weeks"]), 8)
            self.assertGreaterEqual(len(m["bibliography"]), 5)
            for ch in m["chapters"]:
                self.assertGreaterEqual(len(ch["topics"]), 1)
                for tp in ch["topics"]:
                    self.assertTrue(tp["formula"])
                    self.assertGreaterEqual(len(tp["variables"]), 2)
                    self.assertTrue(tp["worked_example"]["result"])
                    self.assertTrue(tp["exam_trap"])

    def test_pdf_export_full_and_single_chapter(self) -> None:
        pdf_pt = generate_academia_manual_pdf(language="pt")
        self.assertTrue(pdf_pt.startswith(b"%PDF"))
        self.assertGreater(len(pdf_pt), 10_000)

        pdf_en_cap3 = generate_academia_manual_pdf(language="en", chapter_id="cap3_risk_real_options")
        self.assertTrue(pdf_en_cap3.startswith(b"%PDF"))
        self.assertLess(len(pdf_en_cap3), len(pdf_pt))

    def test_docx_export_valid_package(self) -> None:
        docx_bytes = generate_academia_manual_docx(language="pt")
        self.assertTrue(docx_bytes.startswith(b"PK"))
        with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
            names = zf.namelist()
            self.assertIn("word/document.xml", names)
            xml_text = zf.read("word/document.xml").decode("utf-8", errors="ignore")
            self.assertIn("Black-Scholes-Merton", xml_text)
            self.assertIn("WACC", xml_text)


if __name__ == "__main__":
    unittest.main()
