"""Testes da fase final institucional: Partilha em Lote (Turmas/Comités), Capacidades Planos e CBA/PPP nos relatórios PDF, DOCX e PPTX."""

from __future__ import annotations

from datetime import datetime, timezone
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4

from docx import Document
from marshmallow import ValidationError as MarshmallowValidationError
from pptx import Presentation
from pypdf import PdfReader

from app.application.dto.project_dto import BulkShareProjectInput, ShareProjectResult
from app.application.services.plan_capabilities import build_plan_capabilities
from app.application.use_cases.projects.share_project import BulkShareProjectUseCase
from app.domain.catalog.ppp_cba_summary import extract_ppp_cba_context
from app.domain.catalog.subscription_plan_catalog import SUBSCRIPTION_PLAN_CATALOG
from app.domain.entities.admin_config import SubscriptionPlan
from app.domain.enums.report_type import ReportType
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthorizationError, ConflictError, ValidationError
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.pdf.academic_report import AcademicReportPdf
from app.infrastructure.pdf.international_report import InternationalReportPdf
from app.infrastructure.pptx.pitch_deck_generator import PitchDeckPptxGenerator
from app.presentation.schemas.project_schemas import BulkShareProjectSchema
from tests.test_phase2_excel_pdf_ssot import _build_bundle


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _extract_docx_text(docx_bytes: bytes) -> str:
    doc = Document(io.BytesIO(docx_bytes))
    parts = [p.text for p in doc.paragraphs]
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)


def _extract_pptx_text(pptx_bytes: bytes) -> str:
    prs = Presentation(io.BytesIO(pptx_bytes))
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


class _DummyUserRepo:
    def __init__(self, users_by_id: dict):
        self._users = users_by_id

    def find_by_id(self, uid):
        return self._users.get(uid)


class _DummyProjectRepo:
    def __init__(self, projects_by_id: dict):
        self._projects = projects_by_id

    def find_by_id(self, pid):
        return self._projects.get(pid)


class _DummyPolicy:
    def __init__(self, allow: bool = True):
        self._allow = allow

    def can_share(self, _actor, _project) -> bool:
        return self._allow


class _DummySingleShareUC:
    def __init__(self):
        self.calls: list[str] = []

    def execute(self, input_data):
        email = input_data.user_email
        self.calls.append(email)
        if email == "dup@uan.ao":
            raise ConflictError("Projeto já partilhado com este utilizador")
        if email == "admin@uan.ao":
            raise ValidationError("Não é possível partilhar projeto com administradores")
        if email.startswith("invite"):
            return ShareProjectResult(
                pending_invite=True,
                invite_email=email,
                message="Convite enviado",
            )
        return SimpleNamespace(
            id=uuid4(),
            project_id=input_data.project_id,
            user_id=uuid4(),
            user_email=email,
            permission=input_data.permission,
        )


def _build_ppp_bundle(*, lang: str = "pt"):
    bundle, _, _, _ = _build_bundle()
    bundle.project.sector = "roads_bridges"
    bundle.project.promoter_type = "ppp_concession"
    bundle.report_language = lang
    bundle.indicators_summary.update(
        {
            "enpv": 148_500_000.0,
            "eirr": 18.4,
            "bcr": 1.62,
            "vfm_savings_pct": 14.25,
            "is_public_ppp": True,
            "vgf_grant_amount": 15_000_000.0,
            "net_private_investment": 85_000_000.0,
            "construction_years": 2,
        }
    )
    bundle.cash_flows.update(
        {
            "vgf_grant_amount": 15_000_000.0,
            "construction_years": 2,
        }
    )
    bundle.assumptions = {
        **(bundle.assumptions or {}),
        "promoter_type": "ppp_concession",
        "is_public_ppp": True,
        "vgf_grant_amount": 15_000_000.0,
        "construction_years": 2,
    }
    return bundle


class TestInstitutionalEcosystemAndCbaReports(unittest.TestCase):
    def test_academia_and_government_catalog_limits_and_capabilities(self):
        by_code = {p["code"]: p for p in SUBSCRIPTION_PLAN_CATALOG}
        acad = by_code["academia_institutional"]
        gov = by_code["government"]
        starter = by_code["starter"]

        self.assertEqual(acad["max_users"], 250)
        self.assertIsNone(gov["max_users"])
        self.assertTrue(acad["features"]["academic_cohort_sharing"])
        self.assertTrue(gov["features"]["academic_cohort_sharing"])
        self.assertTrue(gov["features"]["public_ppp_cba"])
        self.assertFalse(starter["features"]["academic_cohort_sharing"])

        now = datetime.now(timezone.utc)
        acad_entity = SubscriptionPlan(
            id=uuid4(),
            code=acad["code"],
            name=acad["name"],
            description=acad["description"],
            price_monthly=acad["price_monthly"],
            price_yearly=acad["price_yearly"],
            currency=acad["currency"],
            max_projects=acad["max_projects"],
            max_users=acad["max_users"],
            max_monte_carlo_iterations=acad["max_monte_carlo_iterations"],
            features=acad["features"],
            is_active=True,
            display_order=acad["display_order"],
            created_at=now,
            updated_at=now,
        )
        caps = build_plan_capabilities(acad_entity)
        self.assertEqual(caps["team_members_limit"], 250)
        self.assertTrue(caps["academic_cohort_sharing"])
        self.assertTrue(caps["public_ppp_cba"])

    def test_bulk_share_schema_and_use_case(self):
        schema = BulkShareProjectSchema()
        with self.assertRaises(MarshmallowValidationError):
            schema.load({"emails": []})
        with self.assertRaises(MarshmallowValidationError):
            schema.load({"emails": [f"s{i}@uan.ao" for i in range(251)]})

        actor_id = uuid4()
        project_id = uuid4()
        actor = SimpleNamespace(id=actor_id, role=UserRole.FINANCIAL, full_name="Prof. Silva")
        project = SimpleNamespace(id=project_id, name="Corredor Lobito", owner_id=actor_id)

        single_uc = _DummySingleShareUC()
        bulk_uc = BulkShareProjectUseCase(
            user_repository=_DummyUserRepo({actor_id: actor}),
            project_repository=_DummyProjectRepo({project_id: project}),
            access_policy=_DummyPolicy(allow=True),
            single_share_use_case=single_uc,  # type: ignore[arg-type]
        )

        res = bulk_uc.execute(
            BulkShareProjectInput(
                actor_id=actor_id,
                project_id=project_id,
                emails=[
                    "Aluno1@uan.ao",
                    "aluno1@uan.ao",
                    "invite1@up.ac.za",
                    "dup@uan.ao",
                    "admin@uan.ao",
                ],
                permission="view",
                job_title="Turma MSc Finanças",
            )
        )
        self.assertEqual(res["total_requested"], 4)
        self.assertEqual(res["shared_count"], 1)
        self.assertEqual(res["pending_invites_count"], 1)
        self.assertEqual(res["skipped_count"], 1)
        self.assertEqual(res["error_count"], 1)
        self.assertEqual(single_uc.calls[0], "aluno1@uan.ao")

        denied_uc = BulkShareProjectUseCase(
            user_repository=_DummyUserRepo({actor_id: actor}),
            project_repository=_DummyProjectRepo({project_id: project}),
            access_policy=_DummyPolicy(allow=False),
            single_share_use_case=single_uc,  # type: ignore[arg-type]
        )
        with self.assertRaises(AuthorizationError):
            denied_uc.execute(
                BulkShareProjectInput(
                    actor_id=actor_id,
                    project_id=project_id,
                    emails=["aluno2@uan.ao"],
                )
            )

    def test_ppp_cba_surfaced_in_pdf_docx_and_pptx_reports(self):
        bundle_pt = _build_ppp_bundle(lang="pt")
        ctx = extract_ppp_cba_context(
            indicators_summary=bundle_pt.indicators_summary,
            cash_flows=bundle_pt.cash_flows,
            assumptions=bundle_pt.assumptions,
            sector=bundle_pt.project.sector,
            promoter_type=bundle_pt.project.promoter_type,
        )
        self.assertIsNotNone(ctx)
        self.assertTrue(ctx["is_public_ppp"])
        self.assertEqual(ctx["construction_years"], 2)

        vurl = "https://app.viabiliza-africa.com/verify/report/test123"
        intl_pdf_text = _extract_pdf_text(
            InternationalReportPdf(
                bundle_pt, verification_url=vurl, qr_image_b64=None, template_style="classic"
            ).build()
        )
        self.assertIn("2B.3. Avaliação Económico-Social (CBA)", intl_pdf_text)
        self.assertIn("14.25%", intl_pdf_text)
        self.assertIn("Estrutura EPC & Mitigação VGF", intl_pdf_text)

        acad_pdf_text = _extract_pdf_text(
            AcademicReportPdf(
                bundle_pt, verification_url=vurl, qr_image_b64=None, template_style="classic"
            ).build()
        )
        self.assertIn("ENPV", acad_pdf_text)
        self.assertIn("18.40%", acad_pdf_text)

        docx_text = _extract_docx_text(
            ReportDocxGenerator().generate(
                ReportType.INTERNATIONAL,
                bundle_pt,
                verification_url=vurl,
                template_style="classic",
            )
        )
        self.assertIn("Análise Custo-Benefício Económico-Social (CBA)", docx_text)
        self.assertIn("+14.25% vs PSC", docx_text)
        self.assertIn("2 Ano(s)", docx_text)

        pptx_inst_text = _extract_pptx_text(
            PitchDeckPptxGenerator().generate(
                bundle_pt, verification_url=vurl, lecture_mode=False
            )
        )
        self.assertIn("VfM vs PSC", pptx_inst_text)
        self.assertIn("+14.2% vs PSC", pptx_inst_text)

        bundle_en = _build_ppp_bundle(lang="en")
        pptx_acad_en_text = _extract_pptx_text(
            PitchDeckPptxGenerator().generate(
                bundle_en, verification_url=vurl, lecture_mode=True
            )
        )
        self.assertIn("Economic CBA & PPP (AfDB)", pptx_acad_en_text)
        self.assertIn("BCR 1.62x", pptx_acad_en_text)


if __name__ == "__main__":
    unittest.main()
