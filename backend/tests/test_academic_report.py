"""Testes unitários do Relatório Académico & Universitário (PDF, DOCX, Slides PPTX, Schema, Validadores e Download)."""

from __future__ import annotations

import io
from types import SimpleNamespace
import unittest
from uuid import uuid4

from docx import Document
from marshmallow import ValidationError as MarshmallowValidationError
from pptx import Presentation
from pypdf import PdfReader

from app.application.services.report_prerequisites_validator import ReportPrerequisitesValidator
from app.application.services.subscription_service import SubscriptionService
from app.application.use_cases.reports.report_actions import DownloadReportUseCase
from app.config import Config
from app.domain.enums.budget_status import BudgetStatus
from app.domain.enums.report_type import ReportType
from app.domain.enums.user_role import UserRole
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.pdf.academic_report import AcademicReportPdf
from app.infrastructure.pdf.report_generator import ReportPdfGenerator
from app.infrastructure.pptx.pitch_deck_generator import PitchDeckPptxGenerator
from app.presentation.schemas.report_schemas import GenerateReportSchema
from tests.test_phase2_excel_pdf_ssot import _build_bundle


def _extract_docx_text(doc: Document) -> str:
    parts = [p.text for p in doc.paragraphs]
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)


def _extract_pptx_text(prs: Presentation) -> str:
    parts: list[str] = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                parts.append(shape.text_frame.text)
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        parts.append(cell.text)
    return "\n".join(parts)


class _DummyRepo:
    def __init__(self, items=None):
        self._items = items

    def find_by_id(self, _pid):
        return self._items

    def find_by_project(self, _pid, limit=None):
        return self._items or []

    def list_by_project(self, _pid):
        return self._items or []


class TestAcademicReportSuite(unittest.TestCase):
    def test_academic_pdf_teacher_and_student_editions(self):
        vhash = "aabbccdd11223344556677889900aabbccdd11223344556677889900aabbccdd"
        verify_url = f"https://viabiliza-africa.vercel.app/verify/report/{vhash}"

        # Edição do Docente (include_teacher_guide=True)
        bundle_teacher, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bundle_teacher.include_teacher_guide = True
        pdf_teacher = ReportPdfGenerator().generate(
            ReportType.ACADEMIC,
            bundle_teacher,
            verification_url=verify_url,
            qr_image_b64=None,
            template_style="classic",
        )
        self.assertTrue(pdf_teacher.startswith(b"%PDF"))
        reader_teacher = PdfReader(io.BytesIO(pdf_teacher))
        self.assertGreaterEqual(len(reader_teacher.pages), 6)
        text_teacher = "\n".join(page.extract_text() or "" for page in reader_teacher.pages)
        self.assertIn("MÓDULO DO DOCENTE", text_teacher)

        # Edição do Estudante (include_teacher_guide=False)
        bundle_student, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bundle_student.include_teacher_guide = False
        pdf_student = AcademicReportPdf(
            bundle_student,
            verification_url=verify_url,
            qr_image_b64=None,
            template_style="classic",
        ).build()
        self.assertTrue(pdf_student.startswith(b"%PDF"))
        reader_student = PdfReader(io.BytesIO(pdf_student))
        text_student = "\n".join(page.extract_text() or "" for page in reader_student.pages)
        self.assertNotIn("MÓDULO DO DOCENTE", text_student)
        self.assertIn("Caso de Estudo", text_student)

    def test_academic_docx_generator_with_and_without_teacher_guide(self):
        vhash = "11223344556677889900aabbccddeeff11223344556677889900aabbccddeeff"
        verify_url = f"https://viabiliza-africa.vercel.app/verify/report/{vhash}"
        gen = ReportDocxGenerator()

        bundle_doc, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bundle_doc.include_teacher_guide = True
        docx_teacher = gen.generate(
            ReportType.ACADEMIC,
            bundle_doc,
            verification_url=verify_url,
            template_style="classic",
        )
        doc_t = Document(io.BytesIO(docx_teacher))
        txt_t = _extract_docx_text(doc_t)
        self.assertIn("PED-I", txt_t)
        self.assertIn("MÓDULO DO DOCENTE", txt_t)
        self.assertIn("Brealey", txt_t)

        bundle_stu, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bundle_stu.include_teacher_guide = False
        docx_student = gen.generate(
            ReportType.ACADEMIC,
            bundle_stu,
            verification_url=verify_url,
            template_style="classic",
        )
        doc_s = Document(io.BytesIO(docx_student))
        txt_s = _extract_docx_text(doc_s)
        self.assertIn("PED-I", txt_s)
        self.assertNotIn("MÓDULO DO DOCENTE", txt_s)

    def test_academic_lecture_pptx_slides_teacher_and_student(self):
        vhash = "99887766554433221100ffeeddccbbaa99887766554433221100ffeeddccbbaa"
        verify_url = f"https://viabiliza-africa.vercel.app/verify/report/{vhash}"
        pptx_gen = PitchDeckPptxGenerator()

        bundle_t, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bundle_t.include_teacher_guide = True
        pptx_bytes_t = pptx_gen.generate(
            bundle_t,
            verification_url=verify_url,
            template_style="modern",
            lecture_mode=True,
        )
        prs_t = Presentation(io.BytesIO(pptx_bytes_t))
        self.assertEqual(len(prs_t.slides), 12)
        txt_t = _extract_pptx_text(prs_t)
        self.assertIn("EDIÇÃO DOCENTE", txt_t)
        self.assertIn("MÓDULO DO DOCENTE", txt_t)

        bundle_s, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bundle_s.include_teacher_guide = False
        pptx_bytes_s = pptx_gen.generate(
            bundle_s,
            verification_url=verify_url,
            template_style="modern",
            lecture_mode=True,
        )
        prs_s = Presentation(io.BytesIO(pptx_bytes_s))
        self.assertEqual(len(prs_s.slides), 12)
        txt_s = _extract_pptx_text(prs_s)
        self.assertIn("CADERNO DO ESTUDANTE", txt_s)
        self.assertNotIn("MÓDULO DO DOCENTE", txt_s)

    def test_schema_prerequisites_subscription_and_download_use_case(self):
        loaded = GenerateReportSchema().load({"report_type": "academic", "include_teacher_guide": False})
        self.assertEqual(loaded["report_type"], "academic")
        self.assertFalse(loaded["include_teacher_guide"])

        default_loaded = GenerateReportSchema().load({"report_type": "academic"})
        self.assertTrue(default_loaded["include_teacher_guide"])

        with self.assertRaises(MarshmallowValidationError):
            GenerateReportSchema().load({"report_type": "invalid_type"})

        pid = uuid4()
        validator_ok = ReportPrerequisitesValidator(
            project_repository=_DummyRepo(SimpleNamespace(id=pid, investment_amount=1000, horizon_years=5, company_name="U", company_tax_id="500", rep_id_number="123")),
            cost_item_repository=_DummyRepo([SimpleNamespace(id=uuid4())]),
            budget_repository=_DummyRepo([SimpleNamespace(status=BudgetStatus.APPROVED, verification_hash=None)]),
            analysis_repository=_DummyRepo([SimpleNamespace(id=uuid4())]),
            monte_carlo_repository=_DummyRepo([]),  # Sem Monte Carlo: académico deve permitir
        )
        self.assertEqual(validator_ok.collect_pending(pid, ReportType.ACADEMIC, currency="AOA"), [])

        validator_missing = ReportPrerequisitesValidator(
            project_repository=_DummyRepo(SimpleNamespace(id=pid, investment_amount=1000, horizon_years=5, company_name="U")),
            cost_item_repository=_DummyRepo([]),
            budget_repository=_DummyRepo([]),
            analysis_repository=_DummyRepo([]),
            monte_carlo_repository=_DummyRepo([]),
        )
        pending = validator_missing.collect_pending(pid, ReportType.ACADEMIC, currency="AOA")
        self.assertEqual(len(pending), 2)

        # Admin subscription pass
        admin_user = SimpleNamespace(role=UserRole.ADMIN)
        SubscriptionService(subscription_repository=None).ensure_report_type(admin_user, ReportType.ACADEMIC)

        # DownloadUseCase DOCX & PPTX lecture_mode filename
        bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash="abc123")
        rid = uuid4()
        uid = uuid4()
        report_obj = SimpleNamespace(
            id=rid,
            project_id=pid,
            report_type=ReportType.ACADEMIC,
            language=SimpleNamespace(value="pt"),
            currency="AOA",
            verification_hash="abc123",
            qr_code_image=None,
            metadata={"template_style": "classic", "deliverable_format": "feasibility_study", "include_teacher_guide": False},
        )

        class _Ctx:
            def resolve(self, _a, _p):
                return SimpleNamespace(actor=SimpleNamespace(id=uid), project=SimpleNamespace(id=pid), is_shared=False)

        class _Policy:
            def can_download(self, *_a, **_k):
                return True

        class _Agg:
            def aggregate(self, *_a, **_k):
                return bundle

        use_case = DownloadReportUseCase(
            context_resolver=_Ctx(),
            report_policy=_Policy(),
            report_repository=_DummyRepo(report_obj),
            aggregator=_Agg(),
            docx_generator=ReportDocxGenerator(),
            config=Config(FRONTEND_BASE_URL="https://app.viabiliza-africa.com"),
        )
        docx_bytes, docx_name, _ = use_case.execute(actor_id=uid, project_id=pid, report_id=rid, file_format="docx")
        self.assertEqual(docx_name, f"relatorio_academic_{rid}.docx")
        self.assertGreater(len(docx_bytes), 5000)

        pptx_bytes, pptx_name, _ = use_case.execute(actor_id=uid, project_id=pid, report_id=rid, file_format="pptx")
        self.assertEqual(pptx_name, f"aula_didactica_{pid}_{rid}.pptx")
        prs_dl = Presentation(io.BytesIO(pptx_bytes))
        self.assertEqual(len(prs_dl.slides), 12)
        self.assertNotIn("MÓDULO DO DOCENTE", _extract_pptx_text(prs_dl))


if __name__ == "__main__":
    unittest.main()
