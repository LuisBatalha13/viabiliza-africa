"""Testes integrais P0/P1/P2: Expansão Pan-Africana, PPP/Infraestrutura, CBA e Pacote Académico EN/Excel."""

from __future__ import annotations

import io
from decimal import Decimal
from types import SimpleNamespace
import unittest
from uuid import uuid4

from docx import Document
from marshmallow import ValidationError as MarshmallowValidationError
import openpyxl
from pptx import Presentation
from pypdf import PdfReader

from app.application.services.fx_service import convert_amount, fx_rate
from app.application.use_cases.reports.report_actions import DownloadReportUseCase
from app.config import Config
from app.domain.catalog.sector_drivers import compute_operational_projections
from app.domain.catalog.sector_item_catalog import SectorItemCatalog
from app.domain.catalog.sector_kpis import compute_sector_specific_kpis
from app.domain.catalog.sector_modules import SectorModuleRegistry
from app.domain.catalog.sector_templates import SectorTemplateRegistry
from app.domain.enums.currency import Currency
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.promoter_type import PromoterType
from app.domain.enums.report_type import ReportType
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.excel.academic_excel_exporter import AcademicExcelExporter
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.pdf.academic_report import AcademicReportPdf
from app.infrastructure.pptx.pitch_deck_generator import PitchDeckPptxGenerator
from app.presentation.schemas.project_schemas import CreateProjectSchema
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class TestPanAfricanPppAndAcademicSuite(unittest.TestCase):
    def test_20_african_currencies_fx_and_country_aware_project_schema(self):
        self.assertEqual(len(Currency.values()), 29)
        for ccy in ("ZAR", "NGN", "KES", "GHS", "EGP", "MAD", "AOA", "MZN", "MUR", "ZWG", "CVE"):
            self.assertGreater(fx_rate("USD", ccy), 0.0)
            self.assertGreater(convert_amount(1000, ccy, "USD"), 0.0)

        # África do Sul (ZA) com passaporte/ID e telefone +27 deve passar sem exigir BI angolano
        za_payload = {
            "name": "UCT Campus Microgrid",
            "company_name": "University of Cape Town Energy Lab",
            "sector": "energy",
            "country": "ZA",
            "currency": "ZAR",
            "promoter_type": PromoterType.UNIVERSITY_ACADEMIC.value,
            "investment_amount": "45000000.00",
            "project_horizon_years": 10,
            "rep_full_name": "Prof. Thabo Mbeki",
            "rep_email": "finance@uct.ac.za",
            "rep_id_number": "ZA8901015009087",
            "rep_phone": "+27216509111",
            "company_province": "Western Cape",
            "company_municipality": "Cape Town",
        }
        loaded_za = CreateProjectSchema().load(za_payload)
        CreateProjectSchema.validate_location(loaded_za)
        self.assertEqual(loaded_za["currency"], "ZAR")
        self.assertEqual(loaded_za["promoter_type"], "university_academic")

        # Nigéria (NG) Governo/PPP rodoviário
        ng_payload = {
            **za_payload,
            "name": "Lagos-Ibadan Expressway PPP",
            "company_name": "Federal Ministry of Works PPP",
            "sector": "roads_bridges",
            "country": "NG",
            "currency": "NGN",
            "promoter_type": PromoterType.PPP_CONCESSION.value,
            "rep_id_number": "NIN1234567890",
            "rep_phone": "+2348031234567",
            "company_province": "Lagos State",
            "company_municipality": "Ikeja",
        }
        loaded_ng = CreateProjectSchema().load(ng_payload)
        CreateProjectSchema.validate_location(loaded_ng)
        self.assertEqual(loaded_ng["sector"], "roads_bridges")

        # Angola (AO) continua a exigir BI válido (14 caracteres 9+2+3) e telefone 9XXXXXXXX
        ao_bad_bi = {
            **za_payload,
            "country": "AO",
            "currency": "AOA",
            "rep_id_number": "INVALID_BI",
            "rep_phone": "923111222",
            "company_province": "luanda",
            "company_municipality": "belas",
        }
        with self.assertRaises(MarshmallowValidationError):
            CreateProjectSchema().load(ao_bad_bi)

    def test_all_21_sectors_templates_drivers_kpis_modules_and_boq(self):
        sectors = ProjectSector.values()
        self.assertEqual(len(sectors), 21)
        for sec in ("roads_bridges", "ports_maritime", "airports", "water_sanitation", "health", "education", "construction", "retail", "real_estate"):
            self.assertIn(sec, sectors)
            spec = SectorTemplateRegistry.resolve(sec)
            drivers = {f.key: f.default for f in spec.operational_fields}
            proj = compute_operational_projections(sec, drivers)
            self.assertIsNotNone(proj)
            self.assertGreater(proj.annual_revenue_year1, Decimal("0"))
            kpis = compute_sector_specific_kpis(sec, drivers)
            self.assertGreaterEqual(len(kpis), 4)
            items = SectorItemCatalog().list_for_sector(sec)
            self.assertGreater(len(items), 0)

        self.assertEqual(SectorModuleRegistry.primary_module_code("health"), "healthcare")
        self.assertEqual(SectorModuleRegistry.primary_module_code("education"), "education")
        self.assertEqual(SectorModuleRegistry.primary_module_code("roads_bridges"), "infrastructure")
        self.assertEqual(SectorModuleRegistry.primary_module_code("ports_maritime"), "infrastructure")

    def test_ppp_multiyr_construction_cba_reconciles_20_controls_and_balances_sheet(self):
        calc = ViabilityCalculator()
        assump = FinancialAssumptions(
            annual_revenue_year1=Decimal("1800000000"),
            revenue_growth_rate=Decimal("6"),
            opex_annual=Decimal("420000000"),
            opex_growth_rate=Decimal("4"),
            tax_rate=Decimal("25"),
            discount_rate=Decimal("11"),
            debt_ratio=Decimal("70"),
            interest_rate=Decimal("9"),
            depreciation_years=15,
            loan_term_years=15,
            construction_years=3,
            sustaining_capex_pct=Decimal("1.5"),
            is_public_ppp=True,
            vgf_grant_pct=Decimal("25"),
            availability_payment_annual=Decimal("350000000"),
            economic_benefit_multiplier=Decimal("1.45"),
            sector="roads_bridges",
        )
        capex = 8_000_000_000.0
        horizon = 20
        cf = calc.build_cash_flows(assump, horizon, capex)
        self.assertEqual(cf.construction_years, 3)
        self.assertEqual(cf.revenue[1], 0.0)
        self.assertEqual(cf.revenue[2], 0.0)
        self.assertEqual(cf.revenue[3], 0.0)
        self.assertGreater(cf.revenue[4], 1_800_000_000.0)  # Inclui availability payment
        self.assertGreater(cf.vgf_grant_amount, 0.0)
        self.assertGreater(cf.sustaining_capex[4], 0.0)

        for bs in cf.balance_sheet:
            self.assertEqual(bs["balance_diff"], 0.0)

        analysis = calc.calculate_indicators(assump, cf, capex, horizon)
        self.assertIsNotNone(analysis.summary["enpv"])
        self.assertGreater(analysis.summary["bcr"], 1.0)
        self.assertTrue(analysis.summary["is_public_ppp"])

        rec = FinancialReconciliationEngine().validate(
            assumptions=assump,
            cash_flows=cf,
            summary=analysis.summary,
            horizon_years=horizon,
        )
        self.assertTrue(rec.is_reconciled, msg=f"Reconciliation errors: {rec.errors}")

    def test_english_academic_pdf_docx_pptx_and_live_excel_workbook(self):
        vhash = "1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
        verify_url = f"https://app.viabiliza-africa.com/verify/report/{vhash}"
        bundle, _, _, _ = _build_bundle(currency="ZAR", verification_hash=vhash)
        bundle.report_language = "en"
        bundle.report_currency = "ZAR"
        bundle.project.country = "ZA"
        bundle.include_teacher_guide = True

        # 1. PDF EN
        pdf_bytes = AcademicReportPdf(
            bundle, verification_url=verify_url, qr_image_b64=None, template_style="classic"
        ).build()
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        pdf_text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf_bytes)).pages)
        self.assertIn("INSTRUCTOR GUIDE", pdf_text)
        self.assertIn("CAPM", pdf_text)

        # 2. DOCX EN
        docx_bytes = ReportDocxGenerator().generate(
            ReportType.ACADEMIC, bundle, verification_url=verify_url, template_style="classic"
        )
        doc = Document(io.BytesIO(docx_bytes))
        docx_text = "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
        self.assertIn("STEP-BY-STEP CALCULATION PROOF", docx_text)
        self.assertIn("INSTRUCTOR GUIDE", docx_text)

        # 3. PPTX EN
        pptx_bytes = PitchDeckPptxGenerator().generate(
            bundle, verification_url=verify_url, template_style="modern", lecture_mode=True
        )
        prs = Presentation(io.BytesIO(pptx_bytes))
        self.assertEqual(len(prs.slides), 12)
        pptx_text = "\n".join(
            shape.text_frame.text for sl in prs.slides for shape in sl.shapes if shape.has_text_frame
        )
        self.assertIn("INSTRUCTOR EDITION", pptx_text)

        # 4. Teaching Excel (.xlsx) via AcademicExcelExporter & DownloadReportUseCase
        pid = bundle.project.id
        rid = uuid4()
        uid = uuid4()
        report_obj = SimpleNamespace(
            id=rid,
            project_id=pid,
            report_type=ReportType.ACADEMIC,
            language=SimpleNamespace(value="en"),
            currency="ZAR",
            verification_hash=vhash,
            qr_code_image=None,
            metadata={"template_style": "classic", "include_teacher_guide": True},
        )
        uc = DownloadReportUseCase(
            context_resolver=SimpleNamespace(resolve=lambda _a, _p: SimpleNamespace(actor=SimpleNamespace(id=uid), project=SimpleNamespace(id=pid), is_shared=False)),
            report_policy=SimpleNamespace(can_download=lambda *_a, **_k: True),
            report_repository=SimpleNamespace(find_by_id=lambda _id: report_obj),
            aggregator=SimpleNamespace(aggregate=lambda *_a, **_k: bundle),
            docx_generator=ReportDocxGenerator(),
            config=Config(FRONTEND_BASE_URL="https://app.viabiliza-africa.com"),
        )
        xlsx_bytes, xlsx_name, _ = uc.execute(actor_id=uid, project_id=pid, report_id=rid, file_format="xlsx")
        self.assertEqual(xlsx_name, f"Academia_Caso_Estudo_{rid}.xlsx")
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
        self.assertEqual(len(wb.sheetnames), 6)
        self.assertEqual(wb["1_Case_Inputs"]["B10"].value, "=B8+B9")
        self.assertIn("=IRR(", str(wb["3_FCFF_Discounting"].cell(row=wb["3_FCFF_Discounting"].max_row, column=2).value))
        self.assertEqual(wb["6_Case_Questions"].max_column, 4)  # Inclui gabarito

        # Student Edition XLSX omits column 4
        bundle.include_teacher_guide = False
        wb_stu = openpyxl.load_workbook(io.BytesIO(AcademicExcelExporter().export(bundle)), data_only=False)
        self.assertEqual(wb_stu["6_Case_Questions"].max_column, 3)


if __name__ == "__main__":
    unittest.main()
