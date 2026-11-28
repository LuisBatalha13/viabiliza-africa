"""Phase 4 tests: Dynamic Sector Templates (all 14 ProjectSector domains), validation, SSOT persistence & reporting."""

from __future__ import annotations

from dataclasses import asdict
from decimal import Decimal
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4

from docx import Document
import openpyxl
from pypdf import PdfReader

from app.application.dto.report_data import ReportDataBundle, ReportProjectData
from app.application.services.analysis_context_builder import AnalysisContextBuilder
from app.application.services.sector_profile_service import SectorProfileService
from app.domain.catalog.sector_drivers import SECTOR_TIER_MAP, compute_operational_projections
from app.domain.catalog.sector_item_catalog import SectorItemCatalog
from app.domain.catalog.sector_templates import SectorTemplateRegistry
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.report_type import ReportType
from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.pdf.international_report import InternationalReportPdf


class TestPhase4DynamicSectorTemplates(unittest.TestCase):
    def test_all_14_project_sectors_have_dedicated_validated_templates(self):
        sectors = ProjectSector.values()
        self.assertGreaterEqual(len(sectors), 17)

        for sector in sectors:
            spec = SectorTemplateRegistry.resolve(sector)
            self.assertEqual(spec.sector, sector)
            self.assertEqual(spec.template_id, f"{sector}_v1")
            self.assertEqual(spec.sector_tier, SECTOR_TIER_MAP[sector])
            self.assertGreaterEqual(len(spec.operational_fields), 6)

            drivers = {f.key: f.default for f in spec.operational_fields}
            self.assertEqual(SectorTemplateRegistry.validate_drivers(sector, drivers), [])

            proj = compute_operational_projections(sector, drivers)
            self.assertIsNotNone(proj)
            self.assertEqual(proj.sector_tier, spec.sector_tier)
            self.assertGreater(proj.annual_revenue_year1, Decimal("0"))
            self.assertGreater(proj.opex_annual, Decimal("0"))

        listed = SectorTemplateRegistry.list_templates()
        self.assertEqual(len(listed), len(sectors))

    def test_context_builder_validates_bounds_and_persists_operational_drivers_ssot(self):
        builder = AnalysisContextBuilder()
        project = SimpleNamespace(
            sector="tourism",
            investment_amount=Decimal("40000000"),
            discount_rate=Decimal("12.0"),
        )
        cost_items = [
            SimpleNamespace(item_type=CostItemType.CAPEX, total_amount=Decimal("25000000")),
        ]

        # 1. Invalid utilization_pct / direct_cost_pct raises ValidationError
        with self.assertRaises(ValidationError):
            builder.build_assumptions(
                project,
                cost_items,
                overrides={
                    "operational_drivers": {
                        "volume_units": 20,
                        "occupancy_or_freq": 180,
                        "avg_ticket_aoa": 45000,
                        "direct_cost_pct": 120,  # > 95 max!
                        "fixed_opex_annual": 5000000,
                    }
                },
            )

        # 2. Valid drivers compute Revenue/OPEX and survive FinancialAssumptions round-trip
        valid_drivers = {
            "volume_units": 30,
            "occupancy_or_freq": 200,
            "avg_ticket_aoa": 50000,
            "direct_cost_pct": 25,
            "fixed_opex_annual": 12000000,
            "withholding_tax_pct": 0,
        }
        assump = builder.build_assumptions(
            project,
            cost_items,
            overrides={"operational_drivers": valid_drivers},
        )
        # 30 * 200 * 50,000 = 300,000,000 AOA revenue; OPEX = 300M * 0.25 + 12M = 87,000,000
        self.assertEqual(assump.annual_revenue_year1, Decimal("300000000.0"))
        self.assertEqual(assump.opex_annual, Decimal("87000000.0"))
        self.assertEqual(assump.operational_drivers, valid_drivers)
        self.assertEqual(assump.sector, "tourism")

        round_trip = FinancialAssumptions.from_dict(assump.to_dict())
        self.assertEqual(round_trip.operational_drivers, valid_drivers)
        self.assertEqual(round_trip.sector, "tourism")

    def test_sector_profile_service_includes_operational_template(self):
        fake_bench_repo = SimpleNamespace(find_by_sector=lambda s: [])
        service = SectorProfileService(SectorItemCatalog(), fake_bench_repo)
        profile = service.build(sector="energy", language="en")
        self.assertIn("operational_template", profile)
        tpl = profile["operational_template"]
        self.assertEqual(tpl["template_id"], "energy_v1")
        self.assertEqual(tpl["sector_tier"], "secondary")
        self.assertTrue(any(f["key"] == "capacity_units" for f in tpl["operational_fields"]))

    def test_reports_and_excel_surface_sector_operational_model(self):
        builder = AnalysisContextBuilder()
        project_obj = SimpleNamespace(
            sector="health",
            investment_amount=Decimal("30000000"),
            discount_rate=Decimal("12.0"),
        )
        cost_items_objs = [
            SimpleNamespace(item_type=CostItemType.CAPEX, total_amount=Decimal("30000000")),
        ]
        drivers = {
            "volume_units": 400,
            "occupancy_or_freq": 12,
            "avg_ticket_aoa": 25000,
            "direct_cost_pct": 30,
            "fixed_opex_annual": 20000000,
            "withholding_tax_pct": 0,
        }
        assump = builder.build_assumptions(
            project_obj,
            cost_items_objs,
            overrides={"operational_drivers": drivers},
        )
        calc = ViabilityCalculator()
        cf = calc.build_cash_flows(assump, 5, 30000000.0)
        res = calc.calculate_indicators(assump, cf, 30000000.0, 5)
        rec = FinancialReconciliationEngine().validate(
            assumptions=assump,
            cash_flows=cf,
            summary=res.summary,
            validated_capex_items_sum=30000000.0,
            horizon_years=5,
        )
        self.assertTrue(rec.is_reconciled, f"Reconciliation failed: {rec.errors}")

        # Excel Premissas sheet includes health_v1 template
        xlsx = IndicatorsExcelExporter().export(
            res,
            project_name="Clínica Modelo",
            sector="health",
            assumptions=assump.to_dict(),
            language="pt",
            reconciliation=rec.to_dict(),
        )
        wb = openpyxl.load_workbook(io.BytesIO(xlsx), data_only=False)
        ws_prem = wb["Premissas"]
        prem_text = " ".join(str(ws_prem.cell(r, c).value or "") for r in range(1, ws_prem.max_row + 1) for c in range(1, 4))
        self.assertIn("health_v1", prem_text)
        self.assertIn("pacientes/mês", prem_text)

        # International PDF & DOCX surface Modelo Operacional Sectorial
        bundle = ReportDataBundle(
            project=ReportProjectData(
                id=uuid4(),
                name="Clínica Modelo",
                description="Centro clínico de diagnóstico.",
                company_name="Clínica Vida Lda",
                company_tax_id="5000999888",
                sector="health",
                country="Angola",
                currency="AOA",
                investment_amount=Decimal(str(res.summary["initial_investment"])),
                horizon_years=5,
                discount_rate=Decimal("12.0"),
                status="active",
            ),
            cost_items=[
                {"type": "capex", "category": "Equipamento", "description": "Equipamento Médico", "quantity": 1, "unit": "lote", "unit_price": 30000000.0, "total": 30000000.0},
            ],
            capex_total=Decimal("30000000"),
            opex_total=assump.opex_annual,
            assumptions=assump.to_dict(),
            indicators=[asdict(ind) for ind in res.indicators],
            indicators_summary=dict(res.summary),
            cash_flows=asdict(cf),
            verification_hash="hash-phase4-health-001",
        )
        verify_url = "https://viabiliza-africa.vercel.app/verify/report/hash-phase4-health-001"

        pdf_bytes = InternationalReportPdf(bundle, verification_url=verify_url, qr_image_b64=None).build()
        pdf_text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(pdf_bytes)).pages)
        self.assertIn("Modelo Operacional Sectorial", pdf_text)
        self.assertIn("Saúde, Clínicas", pdf_text)

        docx_bytes = ReportDocxGenerator().generate(
            ReportType.INTERNATIONAL, bundle, verification_url=verify_url, qr_image_b64=None
        )
        doc = Document(io.BytesIO(docx_bytes))
        doc_text = "\n".join(p.text for p in doc.paragraphs)
        for t in doc.tables:
            for row in t.rows:
                doc_text += "\n" + " ".join(c.text for c in row.cells)
        self.assertIn("Modelo Operacional Sectorial", doc_text)
        self.assertIn("Saúde, Clínicas", doc_text)


if __name__ == "__main__":
    unittest.main()
