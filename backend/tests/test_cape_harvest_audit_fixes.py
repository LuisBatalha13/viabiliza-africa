"""Testes de regressão para todas as 10 correcções da Auditoria CapeHarvest DEMO ZA."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4

import openpyxl

from app.application.dto.report_data import ReportDataBundle, ReportProjectData
from app.application.services.analysis_context_builder import AnalysisContextBuilder
from app.application.services.strategic_insights_service import StrategicInsightsService
from app.application.use_cases.analysis.sensitivity import RunSensitivityUseCase
from app.application.use_cases.reports.generate_report import GenerateReportUseCase
from app.domain.catalog.country_packs import compute_capm_wacc, get_country_pack
from app.domain.catalog.depreciation_schedule import infer_asset_class
from app.domain.catalog.economic_context import compute_economic_impact_metrics
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.project_sector import ProjectSector
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.sensitivity_engine import TornadoSensitivityEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.pdf.international_report import InternationalReportPdf
from app.infrastructure.pdf.report_charts import build_monte_carlo_histogram_chart
from app.presentation.schemas.report_schemas import GenerateReportSchema


class TestCapeHarvestAuditFixes(unittest.TestCase):
    def test_za_country_pack_capm_solar_asset_and_tax_default(self):
        za = get_country_pack("ZA")
        self.assertEqual(za["currency"], "ZAR")
        self.assertEqual(za["corporate_tax_rate_pct"], 27.0)
        self.assertIn("SARS", za["tax_authority"])
        self.assertIn("SARB", za["central_bank"])
        self.assertIn("CIPC", za["registry_agency"])
        self.assertAlmostEqual(za["rf_local_pct"], 8.64, places=2)

        # Asset classification: "Sistema Solar Fotovoltaico" -> machinery/energy, NOT it_software
        cls_key = infer_asset_class("equipamento", "Sistema Solar Fotovoltaico 120 kWp")
        self.assertEqual(cls_key, "machinery_industrial")

        # CAPM in ZAR uses Rf = 8.64%, CRP = 0 (no double-count) and flags 10.5% WACC incoherence
        capm = compute_capm_wacc(
            country_code="ZA",
            currency="ZAR",
            debt_ratio_pct=0.6,
            interest_rate_pct=15.0,
            tax_rate_pct=27.0,
            applied_wacc_pct=10.5,
        )
        self.assertAlmostEqual(capm["rf_pct"], 8.64, places=2)
        self.assertEqual(capm["crp_pct"], 0.0)
        self.assertFalse(capm["is_coherent"])
        self.assertIsNotNone(capm["warning_pt"])

        # AnalysisContextBuilder defaults tax_rate from Country Pack for ZA (27%)
        builder = AnalysisContextBuilder()
        za_proj = SimpleNamespace(
            sector=ProjectSector.AGROINDUSTRY,
            country=Country.SOUTH_AFRICA,
            currency=Currency.ZAR,
            project_horizon_years=10,
            investment_amount=Decimal("11102000"),
            discount_rate=Decimal("14.5"),
        )
        assump = builder.build_assumptions(
            za_proj,
            [SimpleNamespace(item_type=CostItemType.CAPEX, total_amount=Decimal("11102000"))],
        )
        self.assertEqual(assump.tax_rate, Decimal("27.0"))
        self.assertEqual(assump.country, "ZA")

    def test_economic_impact_za_payroll_and_local_opex_no_fake_imports(self):
        cf = {
            "years": [0, 1, 2, 3, 4, 5],
            "revenue": [0, 6_000_000, 6_600_000, 7_260_000, 7_986_000, 8_784_600],
            "opex": [0, 4_000_000, 4_200_000, 4_410_000, 4_630_500, 4_862_025],
            "ebitda": [0, 2_000_000, 2_400_000, 2_850_000, 3_355_500, 3_922_575],
            "tax": [0, 300_000, 400_000, 500_000, 600_000, 700_000],
            "global_investment_i0": 11_102_000,
            "capex_initial": 11_102_000,
        }
        items = [
            {"item_type": "capex", "total_amount": 11_102_000, "origin": "local"},
            {"item_type": "opex", "total_amount": 4_000_000, "origin": "local"},
        ]
        eco = compute_economic_impact_metrics(
            sector="agroindustry",
            product_name="CapeHarvest",
            cash_flows=cf,
            indicators_summary={"initial_investment": 11_102_000},
            cost_items=items,
            bankable_diagnostics=None,
            country="ZA",
        )
        self.assertEqual(eco["total_imported_outflows"], 0.0)
        self.assertAlmostEqual(
            eco["inss_patronal_total"],
            round(eco["payroll_total"] * 0.02, 2),
            places=2,
        )
        self.assertAlmostEqual(
            eco["inss_trabalhador_total"],
            round(eco["payroll_total"] * 0.01, 2),
            places=2,
        )

    def test_leverage_guard_capacity_warning_and_advisory_controls(self):
        calc = ViabilityCalculator()
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "7500000",
                "revenue_growth_rate": "10",
                "opex_annual": "4728729.60",
                "opex_growth_rate": "5",
                "tax_rate": "27",
                "inflation_rate": "4.8",
                "discount_rate": "10.5",
                "debt_ratio": "0.6",
                "interest_rate": "15",
                "country": "ZA",
                "sector": "agroindustry",
                "operational_drivers": {"capacity_units": 180000, "utilization_pct": 75.6},
            }
        )
        cf = calc.build_cash_flows(assump, 10, 11_102_000.0)
        res = calc.calculate_indicators(assump, cf, 11_102_000.0, 10, currency="ZAR")

        # Leverage guard masks artificial 161x DSCR / LLCR / ICR when debt_ratio < 5%
        self.assertTrue(res.summary["is_unlevered"])
        self.assertIsNone(res.summary["dscr_min"])
        self.assertIsNone(res.summary["dscr_avg"])
        self.assertIsNone(res.summary["llcr"])
        self.assertFalse(res.summary["dscr_bankable_compliant"])
        self.assertIsNotNone(res.summary["capm_wacc_warning"])
        self.assertTrue(res.summary["capacity_exceeded"])
        self.assertIsNotNone(res.summary["capacity_exceeded_year"])

        rep = FinancialReconciliationEngine().validate(
            assumptions=assump,
            cash_flows=cf,
            summary=res.summary,
            validated_capex_items_sum=11_102_000.0,
            validated_opex_items_sum=6_617_520.0,
            horizon_years=10,
            currency="ZAR",
        )
        self.assertTrue(rep.is_reconciled)
        self.assertEqual(len(rep.checks), 20)
        self.assertEqual(len(rep.advisory_checks), 4)
        self.assertEqual(len(rep.warnings), 4)

    def test_tornado_includes_capex_opex_and_uniform_pp_units(self):
        calc = ViabilityCalculator()
        engine = TornadoSensitivityEngine(calc)
        uc = RunSensitivityUseCase(
            context_resolver=SimpleNamespace(),
            analysis_policy=SimpleNamespace(),
            context_builder=SimpleNamespace(),
            cost_item_repository=SimpleNamespace(),
            assumptions_repository=SimpleNamespace(),
            analysis_repository=SimpleNamespace(),
            sensitivity_repository=SimpleNamespace(),
            engine=engine,
        )
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "7500000",
                "opex_annual": "4728729.60",
                "capex_total": "11102000",
                "revenue_growth_rate": "8",
                "opex_growth_rate": "5",
                "discount_rate": "14.5",
                "tax_rate": "27",
            }
        )
        sens_vars = uc._build_variables(assump.to_dict(), None, investment=11_102_000.0)
        res = engine.analyze(assump, 10, 11_102_000.0, sens_vars)
        keys = {v["key"]: v for v in res.tornado_npv}
        self.assertIn("opex_annual", keys)
        self.assertIn("capex_total", keys)
        self.assertEqual(keys["opex_annual"]["shock_unit"], "%")
        self.assertEqual(keys["discount_rate"]["shock_unit"], "pp")
        self.assertEqual(keys["revenue_growth_rate"]["shock_unit"], "pp")

    def test_excel_live_opex_link_zero_name_errors_and_za_units(self):
        calc = ViabilityCalculator()
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "7500000",
                "opex_annual": "4728729.60",
                "capex_total": "11102000",
                "discount_rate": "14.5",
                "tax_rate": "27",
                "debt_ratio": "0.6",
                "country": "ZA",
            }
        )
        cf = calc.build_cash_flows(assump, 10, 11_102_000.0)
        res = calc.calculate_indicators(assump, cf, 11_102_000.0, 10, currency="ZAR")
        rep = FinancialReconciliationEngine().validate(
            assumptions=assump,
            cash_flows=cf,
            summary=res.summary,
            validated_capex_items_sum=11_102_000.0,
            validated_opex_items_sum=6_617_520.0,
            horizon_years=10,
            currency="ZAR",
        )
        cost_items = [
            {"item_type": "capex", "category": "Equipamento", "description": "Sistema Solar 120kW", "quantity": 1, "unit_price": 11_102_000, "total_amount": 11_102_000},
            {"item_type": "opex", "category": "Matéria-Prima", "description": "Uva e insumos", "quantity": 1, "unit_price": 4_200_000, "total_amount": 4_200_000},
            {"item_type": "opex", "category": "Pessoal", "description": "Equipa fabril", "quantity": 1, "unit_price": 2_417_520, "total_amount": 2_417_520},
        ]
        xls_bytes = IndicatorsExcelExporter().export(
            res,
            project_name="CapeHarvest ZA",
            company_name="CapeHarvest Pty",
            sector="agroindustry",
            country="ZA",
            currency="ZAR",
            assumptions=assump.to_dict(),
            cost_items=cost_items,
            horizon_years=10,
            reconciliation=rep.to_dict(),
        )
        wb = openpyxl.load_workbook(io.BytesIO(xls_bytes), data_only=False)

        # 1. Zero non-Excel pseudo-formulas like "=NPV(WACC, ...)" or "=DRE!1_Receita"
        for ws in wb.worksheets:
            for row in ws.iter_rows(values_only=True):
                for val in row:
                    if isinstance(val, str) and val.startswith("="):
                        self.assertNotIn("WACC", val)
                        self.assertNotIn("_Receita", val)
                        self.assertNotIn("FCFF_1..N", val)

        # 2. DRE (-) Custos Operacionais (OPEX) references ='OPEX'!D...
        ws_dre = wb["DRE"]
        dre_opex_cells = [
            ws_dre.cell(r, 3).value
            for r in range(1, ws_dre.max_row + 1)
            if "OPEX" in str(ws_dre.cell(r, 1).value or "")
        ]
        self.assertTrue(any(isinstance(v, str) and v.startswith("='OPEX'!") for v in dre_opex_cells))

        # 3. Premissas uses SARS / ZA corporate tax (not Imposto Industrial)
        ws_prem = wb["Premissas"]
        prem_text = " ".join(str(v) for r in ws_prem.iter_rows(values_only=True) for v in r if v)
        self.assertIn("SARS", prem_text)
        self.assertNotIn("Imposto Industrial", prem_text)

        # 4. KPIs ratio "x" uses 0.00"x" format, NOT %
        ws_kpis = wb["KPIs"]
        pi_formats = [
            ws_kpis.cell(r, 4).number_format
            for r in range(1, ws_kpis.max_row + 1)
            if ws_kpis.cell(r, 1).value == "pi"
        ]
        self.assertEqual(pi_formats, ['0.00"x"'])

    def test_report_currency_inheritance_mc_chart_and_no_placeholders(self):
        # Schema defaults currency to None -> GenerateReportUseCase inherits project currency ZAR
        loaded = GenerateReportSchema().load({"report_type": "international"})
        self.assertIsNone(loaded["currency"])

        # SWOT insights contain zero [PROMOVIDO_COM_INCENTIVOS] or [NECESSIDADE_ESTRUTURAL] brackets
        svc = StrategicInsightsService()
        za_proj = SimpleNamespace(
            id=uuid4(),
            name="CapeHarvest",
            company_name="CapeHarvest Pty",
            company_sector="agroindustry",
            sector=ProjectSector.AGROINDUSTRY,
            country=Country.SOUTH_AFRICA,
            currency=Currency.ZAR,
            company_municipality="Stellenbosch",
            company_province="Western Cape",
            company_activity="Processamento hortofrutícola",
            investment_amount=Decimal("11102000"),
            discount_rate=Decimal("14.5"),
        )
        insights = svc.generate(za_proj)
        swot_blob = " ".join(insights["swot_analysis"]["opportunities"])
        self.assertNotIn("[PROMOVIDO_COM_INCENTIVOS", swot_blob)
        self.assertNotIn("[NECESSIDADE_ESTRUTURAL]", swot_blob)

        # Monte Carlo chart fallback renders percentile bars when raw distribution is absent
        mc_draw = build_monte_carlo_histogram_chart(
            [],
            99.6,
            currency="ZAR",
            percentiles={"p5": 2_000_000, "p50": 5_000_000, "p95": 8_500_000},
            statistics={"median": 5_000_000},
        )
        mc_texts = [getattr(c, "text", "") for c in mc_draw.contents if hasattr(c, "text")]
        self.assertFalse(any("Execute Monte Carlo" in t for t in mc_texts))
        self.assertIn("P50", mc_texts)

        # Full InternationalReportPdf renders cleanly in ZAR without AO Aviso BNA/8%+3% bleed
        calc = ViabilityCalculator()
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "7500000",
                "opex_annual": "4728729.60",
                "capex_total": "11102000",
                "discount_rate": "14.5",
                "tax_rate": "27",
                "debt_ratio": "0.6",
                "country": "ZA",
                "sector": "agroindustry",
            }
        )
        cf = calc.build_cash_flows(assump, 5, 11_102_000.0)
        res = calc.calculate_indicators(assump, cf, 11_102_000.0, 5, currency="ZAR")
        bundle = ReportDataBundle(
            project=ReportProjectData(
                id=uuid4(),
                name="CapeHarvest ZA",
                description="Unidade agro-industrial na África do Sul",
                company_name="CapeHarvest Pty",
                company_tax_id="CIPC-2026-01",
                sector="agroindustry",
                country="ZA",
                currency="ZAR",
                investment_amount=Decimal("11102000"),
                horizon_years=5,
                discount_rate=Decimal("14.5"),
                status="active",
            ),
            report_currency="ZAR",
            report_language="pt",
            exchange_rate=1.0,
            indicators=[{"key": i.key, "label": i.label, "value": i.value, "unit": i.unit, "category": i.category} for i in res.indicators],
            indicators_summary=res.summary,
            assumptions=assump.to_dict(),
            cash_flows=cf.to_dict(),
            cost_items=[
                {"type": "capex", "category": "Equipamento", "description": "Sistema Solar", "total": 11_102_000, "origin": "local"},
                {"type": "opex", "category": "Pessoal", "description": "Operação", "total": 4_728_729.60, "origin": "local"},
            ],
            monte_carlo={
                "iterations": 1000,
                "results": {
                    "probability_npv_positive": 99.6,
                    "percentiles": {"p5": 2_000_000, "p50": 5_000_000, "p95": 8_500_000},
                    "statistics": {"median": 5_000_000, "std": 1_200_000},
                },
            },
        )
        pdf_bytes = InternationalReportPdf(
            bundle,
            verification_url="https://viabiliza-africa.com/verify",
            qr_image_b64=None,
        ).build()
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))

        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(pdf_bytes))
        pdf_text = "\n".join((pg.extract_text() or "") for pg in reader.pages)
        self.assertIn("ZAR", pdf_text)
        self.assertIn("SARB", pdf_text)
        self.assertIn("UIF", pdf_text)
        self.assertNotIn("8% + 3%", pdf_text)
        self.assertNotIn("Execute Monte Carlo", pdf_text)
        self.assertNotIn("PROMOVIDO_COM_INCENTIVOS", pdf_text)
        self.assertNotIn("NECESSIDADE_ESTRUTURAL", pdf_text)

    def test_deep_audit_4_fixes_opex_priority_prices_ccy_templates_and_kpis(self):
        from app.application.use_cases.connect.connect_cost_use_cases import QueryPricesUseCase
        from app.domain.catalog.sector_templates import SectorTemplateRegistry
        from tests.test_connect_and_cost_db import _MemConnectCostRepo

        # 1. Validated OPEX cost_items take precedence over operational_drivers generic OPEX
        builder = AnalysisContextBuilder()
        za_proj = SimpleNamespace(
            sector=ProjectSector.AGROINDUSTRY,
            country=Country.SOUTH_AFRICA,
            currency=Currency.ZAR,
            project_horizon_years=10,
            investment_amount=Decimal("11102000"),
            discount_rate=Decimal("14.5"),
        )
        assump = builder.build_assumptions(
            za_proj,
            [
                SimpleNamespace(item_type=CostItemType.CAPEX, total_amount=Decimal("11102000")),
                SimpleNamespace(item_type=CostItemType.OPEX, total_amount=Decimal("6617520")),
            ],
            overrides={"operational_drivers": {"capacity_units": 180000, "utilization_pct": 75.6, "unit_price_aoa": 55, "bom_unit_cost_aoa": 25, "waste_rate_pct": 4, "fixed_opex_annual": 1200000}},
        )
        self.assertEqual(assump.opex_annual, Decimal("6617520"))

        # 2. QueryPricesUseCase returns uniform ZAR for ZA when currency param omitted (no mixed USD)
        repo = _MemConnectCostRepo()
        za_prices = QueryPricesUseCase(repo, None).execute(country_code="ZA")
        currencies = {it["currency"] for it in za_prices["items"]}
        self.assertEqual(currencies, {"ZAR"})

        # 3. SectorTemplateRegistry.serialize replaces AOA unit suffixes with ZAR
        tpl = SectorTemplateRegistry.serialize("agroindustry", currency="ZAR", language="en")
        units_text = " ".join(str(f["unit"]) for f in tpl["operational_fields"])
        self.assertNotIn("AOA", units_text)
        self.assertIn("ZAR", units_text)

    def test_pdf_cover_no_truncation_no_repetitive_body_photos_and_spacing(self):
        from pypdf import PdfReader
        from app.infrastructure.pdf.sector_photos import resolve_sector_photo_path
        from tests.test_phase2_excel_pdf_ssot import _build_bundle

        bundle, _, _, _ = _build_bundle(horizon=10, currency="ZAR")
        bundle.project.country = "ZA"
        bundle.project.sector = "agroindustry"

        pdf_default = InternationalReportPdf(
            bundle, verification_url="https://app.viabiliza-africa.com", qr_image_b64=None
        ).build()
        r_def = PdfReader(io.BytesIO(pdf_default))
        p1_txt = " ".join((r_def.pages[0].extract_text() or "").split())
        # Full central bank label on cover (no "South African R" cut)
        self.assertIn("South African Reserve Bank (SARB)", p1_txt)
        # Cover (page 1) + 4 Part Dividers (I..IV) carry editorial images when include_editorial_photos=False (body stock plates off)
        img_pages = [idx for idx, pg in enumerate(r_def.pages, 1) if len(pg.images) > 0]
        self.assertEqual(len(img_pages), 5)
        self.assertIn(1, img_pages)
        self.assertLess(len(pdf_default), 1_450_000)
        # Zero orphan/near-empty pages across the full 10-year report (page 2 is intentional minimalist cover guard)
        low_pages = [idx for idx, pg in enumerate(r_def.pages, 1) if idx != 2 and len(" ".join((pg.extract_text() or "").split())) < 250]
        self.assertEqual(low_pages, [])

        # Project-uploaded field photo (when supplied) renders in the matching body slot (+1 -> 6)
        sample_photo = resolve_sector_photo_path("agroindustry")
        bundle.project_photos = [
            {"path": str(sample_photo), "kind": "sector", "title": "Unidade Real CapeHarvest", "caption": "Foto própria do terreno."}
        ]
        pdf_proj_photo = InternationalReportPdf(
            bundle, verification_url="https://app.viabiliza-africa.com", qr_image_b64=None
        ).build()
        r_proj = PdfReader(io.BytesIO(pdf_proj_photo))
        img_pages_proj = [idx for idx, pg in enumerate(r_proj.pages, 1) if len(pg.images) > 0]
        self.assertEqual(len(img_pages_proj), 6)
        proj_txt = "\n".join((pg.extract_text() or "") for pg in r_proj.pages)
        self.assertIn("Registo Fotográfico do Promotor / Projecto", proj_txt)

        # Opt-in include_editorial_photos=True adds all 3 stock body plates (5 + 3 = 8)
        bundle.project_photos = []
        pdf_with_photos = InternationalReportPdf(
            bundle, verification_url="https://app.viabiliza-africa.com", qr_image_b64=None, include_editorial_photos=True
        ).build()
        r_with = PdfReader(io.BytesIO(pdf_with_photos))
        img_pages_with = [idx for idx, pg in enumerate(r_with.pages, 1) if len(pg.images) > 0]
        self.assertEqual(len(img_pages_with), 8)


if __name__ == "__main__":
    unittest.main()
