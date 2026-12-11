"""Testes completos da arquitectura do Manual Profissional de Formulação de Projetos Bancáveis."""

from __future__ import annotations

from dataclasses import asdict
from decimal import Decimal
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4

from docx import Document
from pypdf import PdfReader

from app import create_app
from app.application.use_cases.analysis.run_scenario_analysis import RunScenarioAnalysisUseCase
from app.config import Config
from app.domain.catalog.bankable_manual import (
    ANGOLA_SADC_SCENARIOS,
    DSCR_BANKABLE_TARGET,
    STANDARD_13_CHAPTERS,
    compute_bankable_diagnostic_metrics,
)
from app.domain.catalog.sector_kpis import compute_sector_specific_kpis
from app.domain.catalog.sector_templates import SectorTemplateRegistry
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.report_deliverable import ReportDeliverable
from app.domain.enums.report_type import ReportType
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.financial import financial_math as fm
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.pdf.international_report import InternationalReportPdf
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class TestBankableManualFramework(unittest.TestCase):
    def test_12_manual_sectors_and_kpis_formulas(self):
        expected_12 = {
            "agriculture": {"tons_total", "revenue_per_ha", "agri_revenue"},
            "livestock": {"heads", "mortality_rate", "reproduction_rate", "revenue_per_animal"},
            "fisheries": {"annual_catch", "aquaculture_prod", "total_tons", "revenue_per_ton"},
            "mining": {"reserves", "resources", "grade", "production", "cash_cost", "aisc"},
            "agroindustry": {"raw_material", "installed_capacity", "utilization_rate", "final_production"},
            "manufacturing": {"oee", "throughput", "capacity", "industrial_costs"},
            "tourism": {"adr", "revpar", "occupancy_rate", "revenue_per_guest"},
            "health": {"occupancy_rate", "patients_year", "revenue_per_patient", "wait_time"},
            "education": {"students", "retention_rate", "employability", "revenue_per_student"},
            "energy": {"capacity_mw", "annual_mwh", "capacity_factor", "lcoe", "dscr"},
            "transport": {"load_factor", "ask", "rpk", "yield", "cask", "rask"},
            "technology": {"mrr", "arr", "cac", "ltv", "churn", "burn_rate"},
        }
        for sec, expected_keys in expected_12.items():
            self.assertIn(sec, ProjectSector.values())
            spec = SectorTemplateRegistry.resolve(sec)
            drivers = {f.key: f.default for f in spec.operational_fields}
            kpis = compute_sector_specific_kpis(sec, drivers, indicators_summary={"dscr_min": 1.45, "initial_investment": 25000000.0})
            got_keys = {k["key"] for k in kpis}
            self.assertTrue(expected_keys.issubset(got_keys), f"Sector {sec} missing KPIs: {expected_keys - got_keys}")

        # Fórmula exacta OEE = Disponibilidade × Performance × Qualidade
        mfg_kpis = {k["key"]: k["value"] for k in compute_sector_specific_kpis("manufacturing", {"availability_pct": 80.0, "performance_pct": 90.0, "quality_pct": 95.0})}
        self.assertAlmostEqual(mfg_kpis["oee"], 68.4, places=1)

        # Fórmula exacta Load Factor = RPK / ASK
        trp_kpis = {k["key"]: k["value"] for k in compute_sector_specific_kpis("transport", {"ask_km": 1000000.0, "rpk_km": 820000.0})}
        self.assertAlmostEqual(trp_kpis["load_factor"], 82.0, places=1)

        # Fórmula exacta LTV & CAC
        tech_kpis = {
            k["key"]: k["value"]
            for k in compute_sector_specific_kpis(
                "technology",
                {"avg_ticket_aoa": 50000.0, "customer_lifetime_months": 24.0, "marketing_spend_aoa": 2000000.0, "acquired_customers": 100.0},
            )
        }
        self.assertAlmostEqual(tech_kpis["ltv"], 1200000.0, places=1)
        self.assertAlmostEqual(tech_kpis["cac"], 20000.0, places=1)

    def test_diagnostic_formulas_cagr_breakeven_dscr_and_13_chapters(self):
        self.assertEqual(len(STANDARD_13_CHAPTERS), 13)
        cagr_val = fm.cagr(100.0, 146.41, 4.0)
        self.assertAlmostEqual(cagr_val, 10.0, places=2)
        be_units = fm.break_even_units(1200000.0, 1500.0, 750.0)
        self.assertAlmostEqual(be_units, 1600.0, places=2)

        diag = compute_bankable_diagnostic_metrics(
            sector="agroindustry",
            dossier={
                "commercial": {
                    "tam_aoa": 1000000000.0,
                    "sam_aoa": 400000000.0,
                    "som_aoa": 80000000.0,
                    "market_total_sales_aoa": 400000000.0,
                    "market_initial_value_aoa": 100000000.0,
                    "market_final_value_aoa": 146410000.0,
                    "market_growth_years": 4,
                    "buyers_count": 500,
                    "purchase_frequency_annual": 12.0,
                    "avg_ticket_aoa": 10000.0,
                    "customer_lifetime_years": 2.0,
                },
                "technical": {"installed_capacity": 1000.0, "utilized_capacity": 800.0},
                "operational": {"annual_output_units": 800.0, "workers_count": 20},
                "financial_structure": {"unit_price_aoa": 2000.0, "variable_unit_cost_aoa": 800.0, "fixed_costs_annual_aoa": 600000.0},
                "governance": {"has_board": True, "has_audit": True, "has_internal_policies": True, "has_segregation_of_duties": True, "compliance_incidents": 0},
                "esg": {"co2_tons_year": 120.0, "water_consumption_m3_year": 3000.0, "renewable_energy_pct": 50.0, "jobs_created": 20, "women_count": 10, "youth_count": 12, "has_ethics_code": True},
            },
            cash_flows={"revenue": [0.0, 60000000.0]},
            indicators_summary={"dscr_min": 1.32, "capex_total": 30000000.0, "nfm_initial": 2000000.0},
        )
        self.assertAlmostEqual(diag["commercial"]["cagr_pct"], 10.0, places=2)
        self.assertAlmostEqual(diag["commercial"]["market_share_pct"], 15.0, places=2)
        self.assertAlmostEqual(diag["commercial"]["client_ltv_aoa"], 240000.0, places=1)
        self.assertAlmostEqual(diag["technical"]["utilization_pct"], 80.0, places=1)
        self.assertAlmostEqual(diag["operational"]["productivity_per_worker"], 40.0, places=1)
        self.assertAlmostEqual(diag["financial"]["break_even_units"], 500.0, places=1)
        self.assertTrue(diag["financial"]["dscr_bankable_compliant"])
        self.assertEqual(diag["financial"]["dscr_bankable_target"], DSCR_BANKABLE_TARGET)
        self.assertEqual(diag["governance"]["governance_score_pct"], 100.0)
        self.assertEqual(diag["esg"]["women_pct"], 50.0)
        self.assertGreaterEqual(diag["bankability_index"]["overall_score_pct"], 85.0)
        self.assertEqual(diag["bankability_index"]["pending_actions"], [])

    def test_angola_sadc_scenarios_match_manual(self):
        self.assertEqual(ANGOLA_SADC_SCENARIOS["conservative"]["revenue_growth_rate"], 5.0)
        self.assertEqual(ANGOLA_SADC_SCENARIOS["conservative"]["inflation_rate"], 12.0)
        self.assertEqual(ANGOLA_SADC_SCENARIOS["base"]["revenue_growth_rate"], 10.0)
        self.assertEqual(ANGOLA_SADC_SCENARIOS["base"]["inflation_rate"], 10.0)
        self.assertEqual(ANGOLA_SADC_SCENARIOS["optimistic"]["revenue_growth_rate"], 15.0)
        self.assertEqual(ANGOLA_SADC_SCENARIOS["optimistic"]["inflation_rate"], 8.0)

        project = SimpleNamespace(id=uuid4(), sector=ProjectSector.AGROINDUSTRY, investment_amount=Decimal("25000000"), project_horizon_years=5, discount_rate=Decimal("14"))
        ctx_resolver = SimpleNamespace(resolve=lambda _a, _p: SimpleNamespace(actor=SimpleNamespace(), project=project))
        policy = SimpleNamespace(can_execute_analysis=lambda _a, _p: True)
        builder = SimpleNamespace(
            build_assumptions=lambda _p, _items, saved=None: FinancialAssumptions(annual_revenue_year1=Decimal("32000000"), opex_annual=Decimal("10000000"), discount_rate=Decimal("14")),
            resolve_investment=lambda _p, _items, _d: 25000000.0,
        )
        uc = RunScenarioAnalysisUseCase(
            context_resolver=ctx_resolver,
            analysis_policy=policy,
            context_builder=builder,
            project_repository=SimpleNamespace(),
            cost_item_repository=SimpleNamespace(find_by_project=lambda _pid: []),
            calculator=ViabilityCalculator(),
        )
        out = uc.execute(actor_id=uuid4(), project_id=project.id)
        by_code = {sc["code"]: sc for sc in out["scenarios"]}
        self.assertEqual(set(by_code.keys()), {"conservative", "base", "optimistic"})
        self.assertEqual(by_code["conservative"]["revenue_growth_rate"], "5")
        self.assertEqual(by_code["conservative"]["inflation_rate"], "12")
        self.assertEqual(by_code["base"]["revenue_growth_rate"], "10")
        self.assertEqual(by_code["base"]["inflation_rate"], "10")
        self.assertEqual(by_code["optimistic"]["revenue_growth_rate"], "15")
        self.assertEqual(by_code["optimistic"]["inflation_rate"], "8")
        self.assertGreater(by_code["optimistic"]["npv"], by_code["conservative"]["npv"])

    def test_deliverable_formats_render_in_pdf_docx_and_endpoint(self):
        vhash = "aa11bb22cc33dd44ee55ff66aa11bb22cc33dd44ee55ff66aa11bb22cc33dd44"
        bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bundle.deliverable_format = ReportDeliverable.IFC_AFDB_BDA_DOSSIER.value
        verify_url = f"https://viabiliza-africa.vercel.app/verify/report/{vhash}"

        pdf_bytes = InternationalReportPdf(bundle, verification_url=verify_url, qr_image_b64=None, template_style="classic").build()
        pdf_text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(pdf_bytes)).pages)
        self.assertIn("IFC / AfDB / WORLD BANK / UNIDO", pdf_text)
        self.assertIn("Viabilidade Comercial", pdf_text)
        self.assertIn("Governa", pdf_text)
        self.assertIn("DSCR", pdf_text)

        docx_bytes = ReportDocxGenerator().generate(ReportType.INTERNATIONAL, bundle, verification_url=verify_url, qr_image_b64=None)
        doc = Document(io.BytesIO(docx_bytes))
        doc_text = "\n".join(p.text for p in doc.paragraphs)
        for tbl in doc.tables:
            for r in tbl.rows:
                doc_text += "\n" + " ".join(c.text for c in r.cells)
        self.assertIn("DIAGNÓSTICO BANCÁVEL", doc_text)
        self.assertIn("KPIs Específicos do Sector", doc_text)

    def test_serverless_pdf_regeneration_and_storage_fallback(self):
        from datetime import datetime, timezone
        from types import SimpleNamespace
        from app.application.use_cases.reports.report_actions import DownloadReportUseCase
        from app.config import Config
        from app.domain.entities.report import Report
        from app.domain.enums.report_language import ReportLanguage
        from app.infrastructure.pdf.report_generator import ReportPdfGenerator

        vhash = "bb22cc33dd44ee55ff66aa11bb22cc33dd44ee55ff66aa11bb22cc33dd44ee55"
        bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bundle.deliverable_format = ReportDeliverable.BANK_FINANCING.value
        report_id = uuid4()
        owner_id = uuid4()
        stored: dict[str, bytes] = {}
        report_obj = Report(
            id=report_id,
            project_id=bundle.project.id,
            report_type=ReportType.INTERNATIONAL,
            language=ReportLanguage.PT,
            currency="AOA",
            title="Relatório Bancável",
            verification_hash=vhash,
            pdf_storage_path=f"{bundle.project.id}/missing.pdf",
            file_size_bytes=100,
            qr_code_data=f"https://viabiliza-africa-rose.vercel.app/verify/report/{vhash}",
            qr_code_image=None,
            metadata={"template_style": "classic", "deliverable_format": ReportDeliverable.BANK_FINANCING.value},
            generated_by=owner_id,
            created_at=datetime.now(timezone.utc),
        )

        class _ColdStartRepo:
            def find_by_id(self, rid):
                return report_obj if rid == report_id else None

            def read_pdf_bytes(self, path):
                if path not in stored:
                    raise FileNotFoundError(path)
                return stored[path]

            def write_pdf_bytes(self, path, content):
                stored[path] = content

        uc = DownloadReportUseCase(
            context_resolver=SimpleNamespace(
                resolve=lambda _actor, _pid: SimpleNamespace(actor=SimpleNamespace(), project=bundle.project, is_shared=False)
            ),
            report_policy=SimpleNamespace(can_download=lambda *_a, **_kw: True),
            report_repository=_ColdStartRepo(),
            aggregator=SimpleNamespace(aggregate=lambda *_a, **_kw: bundle),
            docx_generator=None,
            config=Config(),
            pdf_generator=ReportPdfGenerator(),
        )
        pdf_bytes, filename, _ = uc.execute(
            actor_id=owner_id,
            project_id=bundle.project.id,
            report_id=report_id,
            file_format="pdf",
        )
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertTrue(filename.endswith(".pdf"))
        self.assertIn(report_obj.pdf_storage_path, stored)

    def test_official_bda_evtef_pdf_docx_and_excel_export(self):
        from datetime import datetime, timezone
        from types import SimpleNamespace
        import openpyxl
        from pypdf import PdfReader

        from app.application.use_cases.reports.report_actions import DownloadReportUseCase
        from app.config import Config
        from app.domain.entities.report import Report
        from app.domain.enums.report_language import ReportLanguage
        from app.domain.exceptions.domain_exceptions import ValidationError
        from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
        from app.infrastructure.excel.bda_excel_exporter import BdaExcelExporter
        from app.infrastructure.pdf.bda_report import BdaReportPdf

        vhash = "cc33dd44ee55ff66aa11bb22cc33dd44ee55ff66aa11bb22cc33dd44ee55ff66"
        verify_url = f"https://viabiliza-africa-rose.vercel.app/verify/report/{vhash}"
        bundle, _, _, _ = _build_bundle(currency="USD", exchange_rate=0.001, verification_hash=vhash)

        # 1. Official BDA EVTEF PDF
        pdf_bytes = BdaReportPdf(bundle, verification_url=verify_url, qr_image_b64=None).build()
        reader = PdfReader(io.BytesIO(pdf_bytes))
        self.assertGreaterEqual(len(reader.pages), 6)
        full_text = " ".join((" ".join((p.extract_text() or "") for p in reader.pages)).split())
        for required_marker in (
            "FSC",
            "CUMPRE >= 10%",
            "Mapas - EP",
            "Mapas - CF",
            "Cash flow Positivo?",
            "Cumpre Serviço da Dívida?",
            "Mapas - BP",
            "Net Debt / EBITDA",
            "MODELO 501",
            vhash,
        ):
            self.assertIn(required_marker, full_text)
        # Ensure real positive VAL & CAPEX/BP numbers appear (no silent 0.00 fallback)
        self.assertIn("20,000.00 USD", full_text)
        self.assertIn("viabilidade técnica e económico-financeira positiva", full_text)

        # 2. Official BDA DOCX
        docx_bytes = ReportDocxGenerator().generate(
            ReportType.BDA,
            bundle,
            verification_url=verify_url,
            qr_image_b64=None,
        )
        doc = Document(io.BytesIO(docx_bytes))
        doc_text = "\n".join(p.text for p in doc.paragraphs)
        for tbl in doc.tables:
            for r in tbl.rows:
                doc_text += "\n" + " ".join(c.text for c in r.cells)
        self.assertIn("MODELO 501", doc_text)
        self.assertIn("Net Debt / EBITDA", doc_text)

        # 3. Official BDA Excel (.xlsx) workbook + formulas
        xlsx_bytes = BdaExcelExporter().export(bundle)
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
        for sheet_name in (
            "Inicial",
            "Instruções",
            "Checklist 501",
            "Empresa",
            "Projecto",
            "Garantias",
            "Pl. Financiamento",
            "Pressupostos",
            "Analise SWOT",
            "Mapas - EP",
            "Mapas - CF",
            "Mapas - BP",
            "Indicadores",
        ):
            self.assertIn(sheet_name, wb.sheetnames)

        ws_cf = wb["Mapas - CF"]
        cf_formulas = [str(ws_cf.cell(r, 2).value or "") for r in range(1, ws_cf.max_row + 1)]
        self.assertTrue(any('"Sim","Não"' in f for f in cf_formulas))
        ws_fin = wb["Pl. Financiamento"]
        self.assertIn(">=0.1", str(ws_fin.cell(7, 5).value or ""))

        # 4. DownloadReportUseCase ?format=xlsx on ReportType.BDA vs non-BDA
        report_id = uuid4()
        owner_id = uuid4()
        bda_report = Report(
            id=report_id,
            project_id=bundle.project.id,
            report_type=ReportType.BDA,
            language=ReportLanguage.PT,
            currency="USD",
            title="Relatório BDA",
            verification_hash=vhash,
            pdf_storage_path=f"{bundle.project.id}/bda.pdf",
            file_size_bytes=100,
            qr_code_data=verify_url,
            qr_code_image=None,
            metadata={"template_style": "classic"},
            generated_by=owner_id,
            created_at=datetime.now(timezone.utc),
        )
        uc = DownloadReportUseCase(
            context_resolver=SimpleNamespace(
                resolve=lambda _actor, _pid: SimpleNamespace(actor=SimpleNamespace(), project=bundle.project, is_shared=False)
            ),
            report_policy=SimpleNamespace(can_download=lambda *_a, **_kw: True),
            report_repository=SimpleNamespace(find_by_id=lambda rid: bda_report if rid == report_id else None),
            aggregator=SimpleNamespace(aggregate=lambda *_a, **_kw: bundle),
            docx_generator=ReportDocxGenerator(),
            config=Config(),
        )
        dl_bytes, dl_name, _ = uc.execute(
            actor_id=owner_id,
            project_id=bundle.project.id,
            report_id=report_id,
            file_format="xlsx",
        )
        self.assertTrue(dl_name.startswith("BDA_Formulario_"))
        self.assertTrue(dl_name.endswith(".xlsx"))
        self.assertGreater(len(dl_bytes), 3000)

        intl_report = Report(
            id=report_id,
            project_id=bundle.project.id,
            report_type=ReportType.INTERNATIONAL,
            language=ReportLanguage.PT,
            currency="AOA",
            title="Internacional",
            verification_hash=vhash,
            pdf_storage_path=f"{bundle.project.id}/intl.pdf",
            file_size_bytes=100,
            qr_code_data=verify_url,
            qr_code_image=None,
            metadata={"template_style": "classic"},
            generated_by=owner_id,
            created_at=datetime.now(timezone.utc),
        )
        uc._reports = SimpleNamespace(find_by_id=lambda rid: intl_report if rid == report_id else None)
        uc._aggregator = SimpleNamespace(aggregate=lambda _pid, report_currency="AOA", report_language="pt": bundle)
        xlsx_bytes, xlsx_fname, xlsx_inline = uc.execute(
            actor_id=owner_id, project_id=bundle.project.id, report_id=report_id, file_format="xlsx"
        )
        self.assertFalse(xlsx_inline)
        self.assertTrue(xlsx_fname.endswith(".xlsx"))
        self.assertGreater(len(xlsx_bytes), 5000)

    def test_ifc_economic_environment_vab_and_5_visual_blocks(self):
        from app.domain.catalog.economic_context import compute_economic_impact_metrics

        vhash = "cc33dd44ee55ff66aa11bb22cc33dd44ee55ff66aa11bb22cc33dd44ee55ff66"
        bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bundle.project.company_latitude = "-8.8383"
        bundle.project.company_longitude = "13.2344"

        eco = compute_economic_impact_metrics(
            sector=bundle.project.sector,
            product_name=bundle.project.company_activity or bundle.project.name,
            cash_flows=bundle.cash_flows,
            indicators_summary=bundle.indicators_summary,
            cost_items=bundle.cost_items,
            bankable_diagnostics=bundle.bankable_diagnostics,
        )
        self.assertGreater(eco["vab_year1"], 0)
        self.assertGreater(eco["vab_total"], eco["vab_year1"])
        self.assertGreater(eco["indirect_jobs"], 0)
        self.assertEqual(eco["total_jobs"], eco["direct_jobs"] + eco["indirect_jobs"])
        self.assertGreater(eco["fiscal_contribution_total"], 0)
        self.assertGreater(eco["gross_import_substitution"], 0)
        self.assertGreater(eco["net_fx_savings"], 0)
        self.assertIn("Angola", eco["national_economy_pt"])

        verify_url = f"https://app.viabiliza-africa.com/verify/report/{vhash}"
        for style in ("classic", "modern"):
            pdf_bytes = InternationalReportPdf(
                bundle, verification_url=verify_url, qr_image_b64=None, template_style=style
            ).build()
            reader = PdfReader(io.BytesIO(pdf_bytes))
            self.assertGreaterEqual(len(reader.pages), 20)
            self.assertLessEqual(len(reader.pages), 45)
            pdf_text = "\n".join((p.extract_text() or "") for p in reader.pages)
            for marker in (
                "Ponte de Criação de VAB",
                "AMBIENTE ECONÓMICO",
                "ECONOMIA INTERNACIONAL",
                "PRODUTO MUNDIAL",
                "ECONOMIA NACIONAL",
                "Valor Acrescentado Bruto (VAB)",
                "Substituição de Importações",
                "Poupança Líquida de Divisas (FX)",
                "Mapa de Localização",
                "Cronograma Visual",
                "Arquitectura Técnica",
                "Painel Visual ESG",
            ):
                self.assertIn(marker, pdf_text, f"Marker '{marker}' ausente no tema {style}")

    def test_20plus_pages_equity_valuation_2page_teaser_and_pptx_pitch_deck(self):
        from datetime import datetime, timezone
        from types import SimpleNamespace
        from pptx import Presentation
        from app.application.use_cases.reports.report_actions import DownloadReportUseCase
        from app.config import Config
        from app.domain.catalog.economic_context import compute_equity_valuation_metrics
        from app.domain.entities.report import Report
        from app.domain.enums.report_language import ReportLanguage
        from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
        from app.infrastructure.pptx.pitch_deck_generator import PitchDeckPptxGenerator

        vhash = "dd44ee55ff66aa11bb22cc33dd44ee55ff66aa11bb22cc33dd44ee55ff66aa11"
        bundle, _, _, _ = _build_bundle(currency="AOA", verification_hash=vhash)
        bundle.deliverable_format = ReportDeliverable.INVESTMENT_MEMO.value
        verify_url = f"https://app.viabiliza-africa.com/verify/report/{vhash}"

        # 1. Equity Valuation / MOIC / Cap Table / Exit SSoT
        eq = compute_equity_valuation_metrics(
            cash_flows=bundle.cash_flows,
            indicators_summary=bundle.indicators_summary,
            assumptions=bundle.assumptions,
        )
        self.assertGreater(eq["dcf_enterprise_value"], 0)
        self.assertGreater(eq["base_moic_5x"], 1.0)
        self.assertEqual(len(eq["multiples_table"]), 4)
        self.assertEqual(len(eq["cap_table"]), 2)
        self.assertEqual(len(eq["exit_options"]), 3)

        # 2. PDF completo 20+ páginas com anexos e secção de Fundos
        full_pdf = InternationalReportPdf(
            bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern"
        ).build()
        full_reader = PdfReader(io.BytesIO(full_pdf))
        self.assertGreaterEqual(len(full_reader.pages), 20)
        full_txt = "\n".join((pg.extract_text() or "") for pg in full_reader.pages)
        for marker in (
            "EQUITY VALUATION, MOIC, CAP TABLE",
            "ANEXO A: CRONOGRAMA DETALHADO DE AMORTIZAÇÃO",
            "ANEXO B: MATRIZ DETALHADA DE RISCOS",
            "IFC PS1",
            "ANEXO C: SENSIBILIDADE BIVARIADA",
            "ANEXO D: INVENTÁRIO ANALÍTICO DE CAPEX",
        ):
            self.assertIn(marker, full_txt)

        # 3. Resumo Executivo de 2 Páginas autónomo
        teaser_pdf = InternationalReportPdf(
            bundle, verification_url=verify_url, qr_image_b64=None, template_style="classic", summary_2p=True
        ).build()
        teaser_reader = PdfReader(io.BytesIO(teaser_pdf))
        self.assertEqual(len(teaser_reader.pages), 2)
        teaser_txt = "\n".join((pg.extract_text() or "") for pg in teaser_reader.pages)
        self.assertIn("RESUMO EXECUTIVO (2 PÁGINAS)", teaser_txt)
        self.assertIn("MOIC Base", teaser_txt)

        # 4. Pitch Deck PowerPoint (.pptx) com 12 slides
        pptx_bytes = PitchDeckPptxGenerator().generate(
            bundle, verification_url=verify_url, qr_image_b64=None, template_style="modern"
        )
        prs = Presentation(io.BytesIO(pptx_bytes))
        self.assertEqual(len(prs.slides), 12)
        slide_texts = "\n".join(
            shape.text
            for slide in prs.slides
            for shape in slide.shapes
            if getattr(shape, "has_text_frame", False)
        )
        self.assertIn("PITCH DECK INVESTIDORES", slide_texts)
        self.assertIn("EQUITY VALUATION", slide_texts)

        # 5. DownloadReportUseCase ?format=pptx e ?format=teaser_pdf
        rid = uuid4()
        uid = uuid4()
        rep = Report(
            id=rid,
            project_id=bundle.project.id,
            report_type=ReportType.INTERNATIONAL,
            language=ReportLanguage.PT,
            currency="AOA",
            title="Investment Memo",
            verification_hash=vhash,
            pdf_storage_path=f"{bundle.project.id}/memo.pdf",
            file_size_bytes=100,
            qr_code_data=verify_url,
            qr_code_image=None,
            metadata={"template_style": "modern", "deliverable_format": ReportDeliverable.INVESTMENT_MEMO.value},
            generated_by=uid,
            created_at=datetime.now(timezone.utc),
        )
        uc = DownloadReportUseCase(
            context_resolver=SimpleNamespace(resolve=lambda _a, _p: SimpleNamespace(actor=SimpleNamespace(), project=bundle.project, is_shared=False)),
            report_policy=SimpleNamespace(can_download=lambda *_a, **_kw: True),
            report_repository=SimpleNamespace(find_by_id=lambda r: rep if r == rid else None),
            aggregator=SimpleNamespace(aggregate=lambda *_a, **_kw: bundle),
            docx_generator=ReportDocxGenerator(),
            config=Config(),
        )
        pptx_dl, pptx_name, _ = uc.execute(actor_id=uid, project_id=bundle.project.id, report_id=rid, file_format="pptx")
        self.assertTrue(pptx_name.endswith(".pptx"))
        self.assertEqual(len(Presentation(io.BytesIO(pptx_dl)).slides), 12)

        t_dl, t_name, _ = uc.execute(actor_id=uid, project_id=bundle.project.id, report_id=rid, file_format="teaser_pdf")
        self.assertTrue(t_name.endswith(".pdf"))
        self.assertEqual(len(PdfReader(io.BytesIO(t_dl)).pages), 2)


if __name__ == "__main__":
    unittest.main()
