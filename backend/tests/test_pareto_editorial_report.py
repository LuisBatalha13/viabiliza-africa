"""Testes de regressão para o padrão editorial Pareto Consulting (Capa, Guarda, Ficha Técnica, TOC Dinâmico, Gráficos & Contracapa)."""

from __future__ import annotations

import io
import unittest

from pypdf import PdfReader

from app.infrastructure.pdf.academic_report import AcademicReportPdf
from app.infrastructure.pdf.international_report import InternationalReportPdf
from tests.test_p1_bank_pdfs_excel_hash_and_sadc_tax import _build_fintech_bundle


class TestParetoEditorialReport(unittest.TestCase):
    def test_full_editorial_structure_dynamic_indices_and_covers(self):
        bundle, _, _, _ = _build_fintech_bundle()
        vhash = "a" * 64
        pdf_bytes = InternationalReportPdf(
            bundle,
            verification_url=f"https://app.viabiliza-africa.com/verify/report/{vhash}",
            qr_image_b64=None,
            template_style="modern",
        ).build()

        reader = PdfReader(io.BytesIO(pdf_bytes))
        total_pages = len(reader.pages)
        self.assertGreaterEqual(total_pages, 38)

        # Nenhuma página em branco
        for idx, page in enumerate(reader.pages, start=1):
            txt = (page.extract_text() or "").strip()
            self.assertGreater(len(txt), 15, f"Page {idx} unexpectedly blank")

        # Página 1: Capa arquitectónica com VIABILIZA+ ÁFRICA e KPI strip
        p1 = reader.pages[0].extract_text() or ""
        self.assertIn("VIABILIZA+ ÁFRICA", p1)
        self.assertIn("AngoPay Pagamentos Digitais", p1)
        self.assertIn("INVESTIMENTO GLOBAL", p1)
        self.assertGreaterEqual(len(getattr(reader.pages[0], "images", [])), 1)

        # Página 2: Folha de guarda institucional
        p2 = reader.pages[1].extract_text() or ""
        self.assertIn("AngoPay Pagamentos Digitais", p2)

        # Página 3: Ficha Técnica + Advertência + Citação Sugerida
        p3 = reader.pages[2].extract_text() or ""
        self.assertIn("FICHA TÉCNICA", p3)
        self.assertIn("A D V E R T Ê N C I A", p3)
        self.assertIn("C I T A Ç Ã O", p3)

        # Página 4: Conteúdo dinâmico com números de página reais (sem placeholders "—")
        p4 = reader.pages[3].extract_text() or ""
        self.assertIn("Conteúdo", p4)
        self.assertIn("R E F E R Ê N C I A", p4)
        self.assertIn("Glossário e siglas técnicas", p4)
        self.assertIn("Índice de figuras e gráficos", p4)
        self.assertIn("Índice de quadros e tabelas", p4)

        # Última página: Contracapa institucional com contactos oficiais ViabilizA+
        p_last = reader.pages[-1].extract_text() or ""
        self.assertIn("MÓDULOS & METODOLOGIA", p_last)
        self.assertIn("SOLUÇÕES & ENTREGÁVEIS", p_last)
        self.assertIn("+244 923 605 853", p_last)
        self.assertIn("comercial@viabiliza.africa", p_last)
        self.assertIn("www.viabiliza-africa.com", p_last)

        # End-matter: Glossário e Índice de figuras/quadros
        full_text = "\n".join((pg.extract_text() or "") for pg in reader.pages)
        for marker in (
            "QUADRO 1 — Trajectória Operacional & Sparklines",
            "CAIXA 1",
            "CAIXA 2",
            "MENSAGENS-CHAVE",
            "Glossário e siglas",
            "Índice de figuras",
            "Índice de quadros",
            "FIGURA 1",
            "FIGURA 2",
            "FIGURA 3",
            "FIGURA 4",
        ):
            self.assertIn(marker, full_text, f"Missing editorial marker {marker!r}")

    def test_english_report_and_academic_back_cover(self):
        bundle, _, _, _ = _build_fintech_bundle()
        bundle.report_language = "en"
        pdf_en = InternationalReportPdf(
            bundle,
            verification_url="https://app.viabiliza-africa.com/verify/report/test",
            qr_image_b64=None,
            template_style="classic",
        ).build()
        r_en = PdfReader(io.BytesIO(pdf_en))
        p4_en = r_en.pages[3].extract_text() or ""
        self.assertIn("Contents", p4_en)
        self.assertIn("R E F E R E N C E", p4_en)
        back_en = r_en.pages[-1].extract_text() or ""
        self.assertIn("MODULES & METHODOLOGY", back_en)
        self.assertIn("SOLUTIONS & DELIVERABLES", back_en)

        acad_pdf = AcademicReportPdf(
            bundle,
            verification_url="https://app.viabiliza-africa.com/verify/report/test",
            qr_image_b64=None,
            template_style="minimal",
        ).build()
        r_ac = PdfReader(io.BytesIO(acad_pdf))
        self.assertIn("www.viabiliza-africa.com", r_ac.pages[-1].extract_text() or "")


if __name__ == "__main__":
    unittest.main()
