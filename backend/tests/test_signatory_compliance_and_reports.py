"""Testes de Responsabilidade Técnica, Cédula Profissional e Enquadramento Legal (PT / EN / FR)."""

from __future__ import annotations

import io
import unittest
from zipfile import ZipFile

from openpyxl import load_workbook
from pypdf import PdfReader

from app.domain.catalog.signatory_compliance import (
    build_signatory_audit_digest,
    build_statement_signatory_rows,
    extract_signatory_profile,
    suggest_professional_order,
)
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.excel.bda_excel_exporter import BdaExcelExporter
from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter
from app.infrastructure.pdf.bda_report import BdaReportPdf
from app.infrastructure.pdf.bfa_report import BfaReportPdf
from app.infrastructure.pdf.fada_report import FadaReportPdf
from app.infrastructure.pdf.general_report_html import GeneralReportHtmlBuilder
from app.infrastructure.pdf.international_report import InternationalReportPdf
from app.presentation.schemas.report_schemas import ReportBrandingSchema
from app.application.use_cases.reports.report_actions import _build_indicators_result_from_bundle
from app.domain.enums.report_type import ReportType
from tests.test_p1_bank_pdfs_excel_hash_and_sadc_tax import _build_fintech_bundle


class TestSignatoryComplianceAndReports(unittest.TestCase):
    def _sample_branding(self, category: str = "economist") -> dict:
        return {
            "consultancy_name": "Kwanza Advisory, Lda",
            "consultancy_license": "LIC-042/MINFIN/2026",
            "consultancy_phone": "+244 923 605 853",
            "consultancy_email": "tecnico@kwanza-advisory.ao",
            "signatory_name": "Dr. António Kalunga",
            "signatory_category": category,
            "signatory_order": "OEA — Ordem dos Economistas de Angola" if category == "economist" else "OCPCA",
            "signatory_license": "Cédula N.º 1482/OEA-AO" if category == "economist" else "OCPCA-0891",
            "historical_accountant_name": "Dra. Ana Paula Costa",
            "historical_accountant_order": "OCPCA",
            "historical_accountant_license": "OCPCA-0552",
        }

    def test_schema_accepts_signatory_and_rejects_invalid_category(self):
        schema = ReportBrandingSchema()
        ok = schema.load(self._sample_branding("economist"))
        self.assertEqual(ok["signatory_license"], "Cédula N.º 1482/OEA-AO")
        self.assertEqual(ok["historical_accountant_license"], "OCPCA-0552")

        with self.assertRaises(Exception):
            schema.load({"signatory_category": "invalid_role"})

    def test_trilingual_legal_scope_economist_vs_chartered_accountant(self):
        self.assertIn("OEA", suggest_professional_order("AO", "economist"))
        self.assertIn("SAICA", suggest_professional_order("ZA", "chartered_accountant"))

        for lang in ("pt", "en", "fr"):
            eco = extract_signatory_profile(
                self._sample_branding("economist"),
                country_code="AO",
                project_mode="expansion",
                lang=lang,
            )
            self.assertFalse(eco["statutory_historical_audit"])
            self.assertTrue(eco["has_historical_accountant"])
            digest = build_signatory_audit_digest(eco)
            self.assertEqual(digest["license"], "Cédula N.º 1482/OEA-AO")

            acc = extract_signatory_profile(
                self._sample_branding("chartered_accountant"),
                country_code="AO",
                project_mode="greenfield",
                lang=lang,
            )
            self.assertTrue(acc["statutory_historical_audit"])
            rows_dre = build_statement_signatory_rows(eco, lang=lang, statement_kind="dre")
            self.assertIn("1482/OEA-AO", rows_dre["reg_line"])
            self.assertIn("OCPCA-0552", rows_dre["hist_line"])

    def test_international_pdf_surfaces_cedula_on_backcover_dre_balanco_and_termo(self):
        bundle, _, _, _ = _build_fintech_bundle()
        bundle.project.bankable_dossier = {
            **(bundle.project.bankable_dossier or {}),
            "branding": self._sample_branding("economist"),
        }
        vhash = "b" * 64
        pdf_bytes = InternationalReportPdf(
            bundle,
            verification_url=f"https://www.viabiliza-africa.com/verify/report/{vhash}",
            qr_image_b64=None,
            template_style="modern",
        ).build()

        reader = PdfReader(io.BytesIO(pdf_bytes))
        all_pages_text = [p.extract_text() or "" for p in reader.pages]
        full_txt = "\n".join(all_pages_text)

        # Cédula e Subscritor aparecem múltiplas vezes (DRE, Balanço, Termo, Contracapa)
        self.assertGreaterEqual(full_txt.count("1482/OEA-AO"), 4)
        self.assertIn("Dr. António Kalunga", full_txt)
        self.assertIn("OCPCA-0552", full_txt)

        # Contracapa deve estar numa única página final limpa com QR + Cédula + Enquadramento Legal
        last_page = all_pages_text[-1]
        self.assertIn("1482/OEA-AO", last_page)
        self.assertIn("CERTIFICAÇÃO CRIPTOGRÁFICA SHA-256", last_page)
        self.assertIn("CERTIFICA", last_page)

    def test_bda_bfa_fada_pdfs_contain_signatory_and_cedula(self):
        bundle, _, _, _ = _build_fintech_bundle()
        bundle.project.bankable_dossier = {
            **(bundle.project.bankable_dossier or {}),
            "branding": self._sample_branding("economist"),
        }
        url = "https://www.viabiliza-africa.com/verify/report/" + ("c" * 64)
        for cls in (BdaReportPdf, BfaReportPdf, FadaReportPdf):
            raw = cls(bundle, verification_url=url, qr_image_b64=None, template_style="classic").build()
            txt = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(raw)).pages)
            self.assertIn("1482/OEA-AO", txt, f"{cls.__name__} missing signatory license")
            self.assertIn("Dr. António Kalunga", txt, f"{cls.__name__} missing signatory name")

    def test_docx_html_and_excel_include_signatory_and_cedula(self):
        bundle, _, _, _ = _build_fintech_bundle()
        branding = self._sample_branding("economist")
        bundle.project.bankable_dossier = {
            **(bundle.project.bankable_dossier or {}),
            "branding": branding,
        }
        url = "https://www.viabiliza-africa.com/verify/report/" + ("d" * 64)

        # HTML
        html_str = GeneralReportHtmlBuilder(bundle, verification_url=url, qr_image_b64=None).build_html()
        self.assertGreaterEqual(html_str.count("1482/OEA-AO"), 3)
        self.assertIn("OCPCA-0552", html_str)

        # DOCX
        docx_bytes = ReportDocxGenerator().generate(
            ReportType.INTERNATIONAL,
            bundle,
            verification_url=url,
            qr_image_b64=None,
            template_style="modern",
        )
        with ZipFile(io.BytesIO(docx_bytes)) as zf:
            xml_text = zf.read("word/document.xml").decode("utf-8", errors="ignore")
        self.assertGreaterEqual(xml_text.count("1482/OEA-AO"), 3)
        self.assertIn("Dr. António Kalunga", xml_text)

        # Indicators Excel
        analysis_res = _build_indicators_result_from_bundle(bundle)
        xlsx_bytes = IndicatorsExcelExporter().export(
            analysis_res,
            project_name=bundle.project.name,
            company_name=bundle.project.company_name,
            sector=bundle.project.sector,
            country=bundle.project.country,
            currency=bundle.report_currency,
            exchange_rate=float(getattr(bundle, "exchange_rate", 1.0) or 1.0),
            assumptions=bundle.assumptions,
            calculation_hash="d" * 64,
            language="pt",
            cost_items=bundle.cost_items,
            sensitivity=bundle.sensitivity,
            investment_amount=float(bundle.project.investment_amount or 0.0),
            horizon_years=bundle.project.horizon_years,
            branding=branding,
            project_mode="expansion",
        )
        wb = load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
        for sheet_name in ("Índice", "DRE", "Balanço"):
            ws = wb[sheet_name]
            joined = " ".join(str(cell.value or "") for row in ws.iter_rows() for cell in row)
            self.assertIn("1482/OEA-AO", joined, f"Missing cédula on {sheet_name}")

        # BDA Excel
        bda_bytes = BdaExcelExporter().export(bundle)
        wb_bda = load_workbook(io.BytesIO(bda_bytes), data_only=False)
        for sheet_name in ("Mapas - EP", "Mapas - BP", "Indicadores"):
            ws = wb_bda[sheet_name]
            joined = " ".join(str(cell.value or "") for row in ws.iter_rows() for cell in row)
            self.assertIn("1482/OEA-AO", joined, f"Missing cédula on BDA {sheet_name}")

    def test_oeang_engineer_co_signature_and_certified_joint_seal(self):
        schema = ReportBrandingSchema()
        # Economista + Co-Assinatura OEAng com Selo Conjunto activo
        branding = {
            **self._sample_branding("economist"),
            "engineering_reviewer_name": "Eng.º Mateus Quiosa",
            "engineering_reviewer_order": "OEAng — Ordem dos Engenheiros de Angola",
            "engineering_reviewer_license": "OEAng-3104/M",
            "engineering_specialty": "Engenharia Industrial",
            "certified_joint_seal": True,
        }
        loaded = schema.load(branding)
        self.assertTrue(loaded["certified_joint_seal"])
        self.assertEqual(loaded["engineering_reviewer_license"], "OEAng-3104/M")

        # Também aceita categoria principal 'engineer'
        loaded_eng = schema.load({"signatory_category": "engineer", "signatory_license": "OEAng-901"})
        self.assertEqual(loaded_eng["signatory_category"], "engineer")
        self.assertIn("OEAng", suggest_professional_order("AO", "engineer"))

        # Guardrail: sem credencial de engenharia, selo conjunto NÃO é activado
        no_eng = extract_signatory_profile(
            {**self._sample_branding("economist"), "certified_joint_seal": True},
            country_code="AO",
            lang="pt",
        )
        self.assertFalse(no_eng["joint_seal_active"])

        # Com co-assinatura OEAng, activa o selo nos 3 idiomas
        for lang, expected_seal in (
            ("pt", "ESTUDO TÉCNICO-ECONÓMICO CERTIFICADO"),
            ("en", "CERTIFIED TECHNICAL-ECONOMIC STUDY"),
            ("fr", "ÉTUDE TECHNICO-ÉCONOMIQUE CERTIFIÉE"),
        ):
            prof = extract_signatory_profile(branding, country_code="AO", lang=lang)
            self.assertTrue(prof["joint_seal_active"])
            self.assertIn(expected_seal, prof["joint_seal_label"])
            self.assertIn("OEAng-3104/M", prof["engineering_credential_line"])
            digest = build_signatory_audit_digest(prof)
            self.assertTrue(digest["joint_seal_active"])

        # Verifica presença em PDF, DOCX, HTML e Excel
        bundle, _, _, _ = _build_fintech_bundle()
        bundle.project.bankable_dossier = {**(bundle.project.bankable_dossier or {}), "branding": branding}
        url = "https://www.viabiliza-africa.com/verify/report/" + ("e" * 64)

        pdf_raw = InternationalReportPdf(bundle, verification_url=url, qr_image_b64=None, template_style="modern").build()
        pdf_txt = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf_raw)).pages)
        self.assertIn("OEAng-3104/M", pdf_txt)
        self.assertIn("ESTUDO TÉCNICO-ECONÓMICO CERTIFICADO", pdf_txt)

        html_out = GeneralReportHtmlBuilder(bundle, verification_url=url, qr_image_b64=None).build_html()
        self.assertIn("OEAng-3104/M", html_out)
        self.assertIn("ESTUDO TÉCNICO-ECONÓMICO CERTIFICADO", html_out)

        docx_raw = ReportDocxGenerator().generate(ReportType.INTERNATIONAL, bundle, verification_url=url, qr_image_b64=None, template_style="modern")
        with ZipFile(io.BytesIO(docx_raw)) as zf:
            doc_xml = zf.read("word/document.xml").decode("utf-8", errors="ignore")
        self.assertIn("OEAng-3104/M", doc_xml)
        self.assertIn("ESTUDO TÉCNICO-ECONÓMICO CERTIFICADO", doc_xml)
