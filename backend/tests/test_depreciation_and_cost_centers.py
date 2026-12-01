"""Testes da Tabela Legal de Reintegrações & Amortizações (DP 207/15 + SADC) e Centros de Custos Analíticos."""

from __future__ import annotations

import io
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
import unittest
from uuid import uuid4

import openpyxl
from docx import Document
from pypdf import PdfReader

from app.application.services.analysis_context_builder import AnalysisContextBuilder
from app.application.use_cases.analysis.export_indicators import ExportIndicatorsUseCase
from app.domain.catalog.cost_centers import compute_cost_center_analytics, list_cost_centers
from app.domain.catalog.depreciation_schedule import (
    LEGAL_ASSET_CLASSES,
    compute_legal_depreciation_schedule,
    list_legal_asset_classes,
)
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.report_type import ReportType
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.pdf.report_generator import ReportPdfGenerator
from app.presentation.schemas.ingestion_schemas import CreateCostItemSchema, UpdateCostItemSchema
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class TestLegalDepreciationAndCostCenters(unittest.TestCase):
    def test_dp207_15_catalog_classes_and_sadc_regimes(self):
        self.assertEqual(len(LEGAL_ASSET_CLASSES), 11)
        by_code = {c["code"]: c for c in list_legal_asset_classes("pt")}
        self.assertEqual(by_code["land"]["rate_pct"], 0.0)
        self.assertFalse(by_code["land"]["depreciable"])
        self.assertEqual(by_code["buildings_industrial"]["rate_pct"], 4.0)
        self.assertEqual(by_code["buildings_industrial"]["useful_life_years"], 25)
        self.assertEqual(by_code["machinery_industrial"]["rate_pct"], 12.5)
        self.assertEqual(by_code["vehicles_light"]["rate_pct"], 25.0)
        self.assertEqual(by_code["it_software"]["useful_life_years"], 3)

        self.assertEqual(len(list_cost_centers("en")), 6)

    def test_ingestion_schemas_accept_asset_class_and_cost_center(self):
        created = CreateCostItemSchema().load({
            "item_type": "capex",
            "category": "Terrenos",
            "description": "Terreno Industrial ZEE",
            "quantity": "1",
            "unit_price": "15000000",
            "asset_class": "land",
            "cost_center": "CC-06",
        })
        self.assertEqual(created["asset_class"], "land")
        self.assertEqual(created["cost_center"], "CC-06")

        updated = UpdateCostItemSchema().load({
            "asset_class": "machinery_industrial",
            "cost_center": "CC-01",
        })
        self.assertEqual(updated["asset_class"], "machinery_industrial")
        self.assertEqual(updated["cost_center"], "CC-01")

    def test_legal_depreciation_ssot_reconciles_20_controls_across_mixed_assets(self):
        items = [
            SimpleNamespace(
                item_type=CostItemType.CAPEX,
                category="Terrenos",
                description="Terreno Industrial",
                total_amount=Decimal("10000000"),
                metadata={"asset_class": "land", "cost_center": "CC-06"},
            ),
            SimpleNamespace(
                item_type=CostItemType.CAPEX,
                category="Maquinaria",
                description="Linha de Produção",
                total_amount=Decimal("20000000"),
                metadata={"asset_class": "machinery_industrial", "cost_center": "CC-01"},
            ),
            SimpleNamespace(
                item_type=CostItemType.CAPEX,
                category="Tecnologia",
                description="Sistema ERP & POS",
                total_amount=Decimal("6000000"),
                metadata={"asset_class": "it_software", "cost_center": "CC-04"},
            ),
            SimpleNamespace(
                item_type=CostItemType.OPEX,
                category="Insumos",
                description="Matéria-Prima Directa",
                total_amount=Decimal("8000000"),
                metadata={"cost_center": "CC-01"},
            ),
            SimpleNamespace(
                item_type=CostItemType.OPEX,
                category="Administração",
                description="Contabilidade & Gestão",
                total_amount=Decimal("2000000"),
                metadata={"cost_center": "CC-04"},
            ),
        ]
        project = SimpleNamespace(
            sector="manufacturing",
            country="AO",
            project_horizon_years=6,
            discount_rate=Decimal("12"),
            investment_amount=Decimal("36000000"),
        )
        builder = AnalysisContextBuilder()
        assump = builder.build_assumptions(
            project,
            items,
            overrides={"annual_revenue_year1": "25000000", "use_legal_depreciation_table": True},
        )
        self.assertTrue(assump.use_legal_depreciation_table)
        self.assertIsNotNone(assump.legal_depreciation_series)

        calc = ViabilityCalculator()
        cf = calc.build_cash_flows(assump, 6, 36000000.0)
        res = calc.calculate_indicators(assump, cf, 36000000.0, 6)

        # Year 1 has IT (3y) + Machinery (8y); Year 4 drops IT depreciation -> strictly lower than Year 1!
        self.assertGreater(cf.depreciation[1], cf.depreciation[4])
        rec = FinancialReconciliationEngine().validate(
            assumptions=assump,
            cash_flows=cf,
            summary=res.summary,
            validated_capex_items_sum=36000000.0,
            horizon_years=6,
        )
        self.assertTrue(rec.is_reconciled, f"Reconciliation errors: {rec.errors}")

        cc = compute_cost_center_analytics(items, annual_revenue_y1=25000000.0, language="pt")
        self.assertEqual(cc["direct_share_pct"], 80.0)
        self.assertEqual(cc["overhead_share_pct"], 20.0)
        self.assertEqual(cc["contribution_margin_base"], 17000000.0)

    def test_pdf_docx_and_excel_surface_legal_depreciation_and_cost_centers_and_zero_amp_leaks(self):
        vhash = "11223344556677889900aabbccddeeff11223344556677889900aabbccddeeff"
        verify_url = f"https://app.viabiliza-africa.com/verify/report/{vhash}"
        bundle, assump, cf, res = _build_bundle(currency="USD", verification_hash=vhash)
        bundle.report_language = "en"
        bundle.project.country = "ZA"
        bundle.project.company_province = "Gauteng"
        bundle.cost_items = [
            {
                "type": "capex",
                "category": "Terrenos",
                "description": "Industrial Plot Gauteng",
                "quantity": 1,
                "unit": "un",
                "unit_price": 8000000.0,
                "total": 8000000.0,
                "supplier": "LandDev ZA",
                "asset_class": "land",
                "cost_center": "CC-06",
            },
            {
                "type": "capex",
                "category": "Maquinaria",
                "description": "CNC Manufacturing Line",
                "quantity": 1,
                "unit": "un",
                "unit_price": 25201088.0,
                "total": 25201088.0,
                "supplier": "Siemens Industrial",
                "asset_class": "machinery_industrial",
                "cost_center": "CC-01",
            },
            {
                "type": "opex",
                "category": "Insumos",
                "description": "Raw Steel Inputs",
                "quantity": 12,
                "unit": "mo",
                "unit_price": 350000.0,
                "total": 4200000.0,
                "supplier": "ArcelorMittal",
                "cost_center": "CC-01",
            },
            {
                "type": "opex",
                "category": "Administração",
                "description": "HQ Audit & Governance",
                "quantity": 12,
                "unit": "mo",
                "unit_price": 142772.0,
                "total": 1713264.0,
                "supplier": "AuditCo",
                "cost_center": "CC-04",
            },
        ]

        pdf_bytes = ReportPdfGenerator().generate(ReportType.INTERNATIONAL, bundle, verification_url=verify_url, qr_image_b64=None)
        pdf_txt = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(pdf_bytes)).pages)
        self.assertIn("4.4. Statutory Depreciation", pdf_txt)
        self.assertIn("4.5. Analytical Accounting", pdf_txt)
        self.assertIn("SARS Section 11(e)", pdf_txt)
        self.assertIn("CC-01", pdf_txt)
        self.assertNotIn("P&L;", pdf_txt)
        self.assertNotIn("D&A;", pdf_txt)
        self.assertNotIn("L&E;", pdf_txt)

        docx_bytes = ReportDocxGenerator().generate(ReportType.INTERNATIONAL, bundle, verification_url=verify_url, qr_image_b64=None)
        doc = Document(io.BytesIO(docx_bytes))
        doc_txt = "\n".join(p.text for p in doc.paragraphs)
        for tbl in doc.tables:
            for r in tbl.rows:
                doc_txt += "\n" + " ".join(c.text for c in r.cells)
        self.assertIn("Statutory Depreciation & Amortization Schedule", doc_txt)
        self.assertIn("Analytical Accounting by Cost Center", doc_txt)
        self.assertIn("Year-1 Analytical Contribution Margin", doc_txt)

        pid = bundle.project.id
        actor_id = uuid4()
        rec = FinancialReconciliationEngine().validate(assumptions=assump, cash_flows=cf, summary=res.summary, horizon_years=7)
        saved_analysis = SimpleNamespace(
            id=uuid4(),
            project_id=pid,
            assumptions=assump.to_dict(),
            cash_flows=cf.to_dict(),
            indicators={
                "items": [{"key": i.key, "label": i.label, "value": i.value, "unit": i.unit, "category": i.category} for i in res.indicators],
                "by_category": res.indicators_by_category,
                "summary": res.summary,
                "reconciliation": rec.to_dict(),
            },
            calculation_hash=vhash,
            indicators_count=len(res.indicators),
            created_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
        )
        fake_proj = SimpleNamespace(
            id=pid,
            name="ZA Mfg",
            company_name="ZA Mfg Ltd",
            sector=SimpleNamespace(value="manufacturing"),
            country=SimpleNamespace(value="ZA"),
            currency=SimpleNamespace(value="USD"),
            project_horizon_years=7,
            investment_amount=Decimal("33201088"),
        )
        uc = ExportIndicatorsUseCase(
            SimpleNamespace(resolve=lambda _a, _p: SimpleNamespace(project=fake_proj, actor=SimpleNamespace(id=actor_id))),
            SimpleNamespace(can_execute_analysis=lambda _a, _p: True),
            SimpleNamespace(find_by_project=lambda _pid, limit=1: [saved_analysis]),
            IndicatorsExcelExporter(),
            SimpleNamespace(find_by_project=lambda _pid: [
                SimpleNamespace(item_type=CostItemType.CAPEX, category="Maquinaria", description="CNC Line", quantity=Decimal("1"), unit="un", unit_price=Decimal("25201088"), total_amount=Decimal("25201088"), supplier_name="Siemens", metadata={"asset_class": "machinery_industrial", "cost_center": "CC-01"}),
                SimpleNamespace(item_type=CostItemType.OPEX, category="Insumos", description="Steel", quantity=Decimal("12"), unit="mo", unit_price=Decimal("492772"), total_amount=Decimal("5913264"), supplier_name="Mittal", metadata={"cost_center": "CC-01"}),
            ]),
            SimpleNamespace(find_by_project=lambda _pid, limit=1: []),
        )
        xlsx_bytes, _ = uc.execute(actor_id=actor_id, project_id=pid, language="en")
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
        self.assertEqual(len(wb.sheetnames), 12)
        capex_sheet_txt = " ".join(str(wb["CAPEX"].cell(r, c).value or "") for r in range(1, wb["CAPEX"].max_row + 1) for c in range(1, 10))
        opex_sheet_txt = " ".join(str(wb["OPEX"].cell(r, c).value or "") for r in range(1, wb["OPEX"].max_row + 1) for c in range(1, 10))
        self.assertIn("STATUTORY DEPRECIATION SCHEDULE", capex_sheet_txt)
        self.assertIn("ANALYTICAL ACCOUNTING", opex_sheet_txt)

        # Native minimalist Excel charts across sheets + live formulas on KPIs/CF/OPEX/Feasibility
        self.assertGreaterEqual(len(wb["Index"]._charts), 2)
        self.assertGreaterEqual(len(wb["CAPEX"]._charts), 1)
        self.assertGreaterEqual(len(wb["OPEX"]._charts), 2)
        self.assertGreaterEqual(len(wb["DRE"]._charts), 1)
        self.assertGreaterEqual(len(wb["Cash Flow"]._charts), 2)
        self.assertGreaterEqual(len(wb["KPIs"]._charts), 3)
        self.assertGreaterEqual(len(wb["Feasibility"]._charts), 1)
        self.assertGreaterEqual(len(wb["Financing"]._charts), 3)

        kpi_txt = " ".join(str(wb["KPIs"].cell(r, c).value or "") for r in range(1, wb["KPIs"].max_row + 1) for c in range(1, 8))
        cf_txt = " ".join(str(wb["Cash Flow"].cell(r, c).value or "") for r in range(1, wb["Cash Flow"].max_row + 1) for c in range(1, 14))
        feas_txt = " ".join(str(wb["Feasibility"].cell(r, c).value or "") for r in range(1, wb["Feasibility"].max_row + 1) for c in range(1, 7))
        self.assertIn("COUNTIF(", kpi_txt)
        self.assertIn("AVERAGE(", kpi_txt)
        self.assertIn("'DRE'!", kpi_txt)
        self.assertIn("=SUM(", opex_sheet_txt)
        self.assertIn("=NPV(", feas_txt)
        self.assertIn("=SUM(", cf_txt)

    def test_audit_fixes_assumptions_dict_xml_escape_chrome_ssrf_and_mz_en_clean(self):
        import re
        from app.infrastructure.pdf.chrome_pdf import _sanitize_html_for_pdf
        from app.presentation.api.v1.analysis_routes import _assumptions_dict

        preserved = _assumptions_dict({
            "assumptions": {
                "use_legal_depreciation_table": True,
                "operational_drivers": {"units": 40, "yield_per_unit": 5},
                "discount_rate": 14.5,
            }
        })
        self.assertIsInstance(preserved["operational_drivers"], dict)
        self.assertIs(preserved["use_legal_depreciation_table"], True)

        builder = AnalysisContextBuilder()
        project = SimpleNamespace(
            sector="agriculture",
            country="MZ",
            project_horizon_years=5,
            discount_rate=Decimal("12"),
            investment_amount=Decimal("10000000"),
        )
        toggled_off = builder.build_assumptions(
            project,
            [],
            overrides={"use_legal_depreciation_table": False, "annual_revenue_year1": "8000000"},
            saved={"use_legal_depreciation_table": True, "depreciation_years": "12", "legal_depreciation_series": [0.0, 1.0]},
        )
        self.assertFalse(toggled_off.use_legal_depreciation_table)
        self.assertIsNone(toggled_off.legal_depreciation_series)
        self.assertEqual(int(toggled_off.depreciation_years), 5)

        raw_html = (
            '<html><body onload="fetch(1)"><script>alert(1)</script>'
            '<img src="http://169.254.169.254/latest/meta-data/"/>'
            '<img src="data:image/png;base64,AAA="/></body></html>'
        )
        clean_html = _sanitize_html_for_pdf(raw_html)
        self.assertNotIn("<script", clean_html.lower())
        self.assertNotIn("onload=", clean_html.lower())
        self.assertNotIn("169.254.169.254", clean_html)
        self.assertIn("data:image/png;base64,AAA=", clean_html)

        vhash = "aabbccddeeff00112233445566778899aabbccddeeff00112233445566778899"
        verify_url = f"https://app.viabiliza-africa.com/verify/report/{vhash}"
        for rt in (ReportType.INTERNATIONAL, ReportType.ACADEMIC, ReportType.ADB, ReportType.BFA):
            b, _, _, _ = _build_bundle(currency="USD", verification_hash=vhash)
            b.report_language = "en"
            b.project.country = "MZ"
            b.project.company_province = "Maputo"
            pdf = ReportPdfGenerator().generate(rt, b, verification_url=verify_url, qr_image_b64=None)
            txt = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(pdf)).pages)
            self.assertEqual(re.findall(r"[A-Za-z]+&[A-Za-z]+;", txt), [], f"XML leak in {rt.value}")
            if rt == ReportType.ACADEMIC:
                self.assertEqual(re.findall(r"\b(Angola|BNA)\b", txt), [])
            if rt == ReportType.BFA:
                self.assertIn("INVESTMENT PLAN", txt)
                self.assertIn("PROJECTED INCOME STATEMENT", txt)


if __name__ == "__main__":
    unittest.main()
