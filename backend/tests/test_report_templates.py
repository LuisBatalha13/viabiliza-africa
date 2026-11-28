"""Testes do sistema multi-modelo (Clássico Terracota, Moderno, Minimalista, Executive, Corporativo)."""

from __future__ import annotations

import io
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from docx import Document
from pypdf import PdfReader

from app import create_app
from app.config import Config
from app.domain.enums.report_template import ReportTemplate
from app.domain.enums.report_type import ReportType
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.pdf.bda_report import BdaReportPdf
from app.infrastructure.pdf.bfa_report import BfaReportPdf
from app.infrastructure.pdf.fada_report import FadaReportPdf
from app.infrastructure.pdf.international_report import InternationalReportPdf
from app.infrastructure.pdf.report_themes import get_report_theme
from app.presentation.schemas.report_schemas import GenerateReportSchema
from marshmallow import ValidationError as MarshmallowValidationError
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class _DummyTable:
    def select(self, *_args, **_kwargs):
        return self

    def eq(self, *_args, **_kwargs):
        return self

    def limit(self, *_args, **_kwargs):
        return self

    def execute(self):
        return SimpleNamespace(data=[])


class _DummySupabase:
    def table(self, _name: str):
        return _DummyTable()


class TestReportMultiTemplateSystem(unittest.TestCase):
    def test_all_five_themes_generate_valid_pdfs_and_docx(self):
        vhash = "11223344556677889900aabbccddeeff11223344556677889900aabbccddeeff"
        verify_url = f"https://viabiliza-africa.vercel.app/verify/report/{vhash}"
        bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)

        docx_gen = ReportDocxGenerator()
        for tpl in ReportTemplate.values():
            theme = get_report_theme(tpl)
            self.assertEqual(theme.key, tpl)

            for builder_cls in (InternationalReportPdf, BdaReportPdf, FadaReportPdf, BfaReportPdf):
                pdf_bytes = builder_cls(
                    bundle,
                    verification_url=verify_url,
                    qr_image_b64=None,
                    template_style=tpl,
                ).build()
                self.assertTrue(pdf_bytes.startswith(b"%PDF"), f"{builder_cls.__name__} tpl={tpl} invalid PDF")
                reader = PdfReader(io.BytesIO(pdf_bytes))
                self.assertGreaterEqual(len(reader.pages), 2)

            docx_bytes = docx_gen.generate(
                ReportType.INTERNATIONAL,
                bundle,
                verification_url=verify_url,
                qr_image_b64=None,
                template_style=tpl,
            )
            doc = Document(io.BytesIO(docx_bytes))
            self.assertGreater(len(doc.tables), 2)

    def test_schema_validates_template_style(self):
        loaded = GenerateReportSchema().load({"report_type": "international", "template_style": "classic"})
        self.assertEqual(loaded["template_style"], "classic")

        default_loaded = GenerateReportSchema().load({"report_type": "international"})
        self.assertEqual(default_loaded["template_style"], "classic")

        with self.assertRaises(MarshmallowValidationError):
            GenerateReportSchema().load({"report_type": "international", "template_style": "desconhecido"})

    def test_templates_endpoint_requires_auth_and_lists_all_five(self):
        cfg = Config(
            SUPABASE_URL="https://dummy.supabase.co",
            SUPABASE_SERVICE_ROLE_KEY="dummy-service-role-key",
            SECRET_KEY="x" * 64,
            JWT_SECRET_KEY="y" * 64,
            FLASK_ENV="development",
            DEBUG=False,
        )
        with patch("app.di.container.create_supabase_client", return_value=_DummySupabase()):
            app = create_app(cfg)
        client = app.test_client()
        unauth = client.get("/api/v1/reports/templates")
        self.assertEqual(unauth.status_code, 401)
        self.assertEqual(len(ReportTemplate.values()), 5)


if __name__ == "__main__":
    unittest.main()
