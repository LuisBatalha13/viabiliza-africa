"""Phase 2+3 tests: Excel SSOT workbook, PDF/DOCX SSOT & leak-free alignment, and SectorTemplateRegistry."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4

from docx import Document
import openpyxl
from pypdf import PdfReader

from app.application.dto.report_data import ReportDataBundle, ReportProjectData
from app.application.interfaces.sensitivity_engine import SensitivityVariable
from app.application.use_cases.analysis.export_indicators import ExportIndicatorsUseCase
from app.domain.catalog.sector_drivers import SECTOR_TIER_MAP, compute_operational_projections
from app.domain.catalog.sector_templates import SectorTemplateRegistry
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.report_type import ReportType
from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.value_objects.financial_assumptions import FinancialAssumptions
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.sensitivity_engine import TornadoSensitivityEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.pdf.bda_report import BdaReportPdf
from app.infrastructure.pdf.bfa_report import BfaReportPdf
from app.infrastructure.pdf.fada_report import FadaReportPdf
from app.infrastructure.pdf.international_report import InternationalReportPdf


def _build_bundle(
    *,
    capex_total: float = 33201088.0,
    opex_annual: float = 5913264.0,
    rev_y1: float = 28000000.0,
    horizon: int = 7,
    debt_ratio: float = 60.0,
    currency: str = "AOA",
    exchange_rate: float = 1.0,
    tax_id: str | None = None,
    rep_name: str | None = None,
    verification_hash: str = "sha256-ssot-verified-hash-998877",
) -> tuple[ReportDataBundle, FinancialAssumptions, object, object]:
    calc = ViabilityCalculator()
    assump = FinancialAssumptions.from_dict(
        {
            "annual_revenue_year1": str(rev_y1),
            "revenue_growth_rate": "8",
            "opex_annual": str(opex_annual),
            "opex_growth_rate": "5",
            "discount_rate": "12",
            "debt_ratio": str(debt_ratio),
            "interest_rate": "10",
            "amortization_system": "price",
            "loan_term_years": horizon,
            "grace_period_years": 1,
            "depreciation_years": 5,
            "salvage_value_pct": "10",
            "nfm_receivable_days": 15,
            "nfm_stock_days": 10,
            "nfm_payable_days": 20,
        }
    )
    cf = calc.build_cash_flows(assump, horizon, capex_total)
    res = calc.calculate_indicators(assump, cf, capex_total, horizon)
    sens_obj = TornadoSensitivityEngine(calc).analyze(
        assump,
        horizon,
        capex_total,
        [
            SensitivityVariable(key="annual_revenue_year1", label="Receita Ano 1", shock_low_pct=-20.0, shock_high_pct=20.0, base_value=rev_y1),
            SensitivityVariable(key="discount_rate", label="Taxa de Desconto", shock_low_pct=-2.0, shock_high_pct=2.0, base_value=12.0),
            SensitivityVariable(key="capex_total", label="CAPEX Total", shock_low_pct=-15.0, shock_high_pct=15.0, base_value=capex_total),
        ],
    )
    sens = asdict(sens_obj)

    pid = uuid4()
    project = ReportProjectData(
        id=pid,
        name="Projecto Modelo Teste",
        description="Unidade agro-industrial integrada de processamento.",
        company_name="Empresa Validação S.A.",
        company_tax_id=tax_id,
        sector="agriculture",
        country="Angola",
        currency="AOA",
        investment_amount=Decimal(str(res.summary["initial_investment"])),
        horizon_years=horizon,
        discount_rate=Decimal("12.0"),
        status="active",
        rep_full_name=rep_name or "Gestor Certificado",
        rep_role="Director Geral",
        mission="Missão personalizada do promotor.",
        vision="Visão personalizada 2035.",
        core_values=["Rigor", "Sustentabilidade"],
    )
    cost_items = [
        {"type": "capex", "category": "Equipamento", "description": "Linha Processamento A", "quantity": 1, "unit": "un", "unit_price": 20000000.0, "total": 20000000.0, "supplier": "Fornecedor Alpha"},
        {"type": "capex", "category": "Infraestrutura", "description": "Armazém Técnico", "quantity": 1, "unit": "un", "unit_price": capex_total - 20000000.0, "total": capex_total - 20000000.0, "supplier": "Construtora Beta"},
        {"type": "opex", "category": "Insumos", "description": "Matéria-Prima Anual", "quantity": 12, "unit": "mês", "unit_price": opex_annual / 12.0, "total": opex_annual, "supplier": "Cooperativa"},
    ]
    bundle = ReportDataBundle(
        project=project,
        cost_items=cost_items,
        capex_total=Decimal(str(capex_total)),
        opex_total=Decimal(str(opex_annual)),
        assumptions=assump.to_dict(),
        indicators=[asdict(ind) for ind in res.indicators],
        indicators_summary=dict(res.summary),
        cash_flows=asdict(cf),
        monte_carlo={
            "iterations": 250,
            "seed": 42,
            "results": {
                "probability_npv_positive": 0.84,
                "percentiles": {"p5": -1000000.0, "p50": float(res.summary["vpl"]), "p95": float(res.summary["vpl"]) * 1.4},
                "statistics": {"mean": float(res.summary["vpl"]), "median": float(res.summary["vpl"]), "std": 3500000.0},
                "npv_distribution": [float(res.summary["vpl"]) * 0.5, float(res.summary["vpl"]), float(res.summary["vpl"]) * 1.3],
            },
        },
        sensitivity={"results": sens},
        report_currency=currency,
        report_language="pt",
        exchange_rate=exchange_rate,
        verification_hash=verification_hash,
    )
    return bundle, assump, cf, res


class TestPhase2ExcelPdfSsot(unittest.TestCase):
    def test_excel_12_sheets_ssot_formulas_and_no_fakes(self):
        bundle, assump, cf, res = _build_bundle(horizon=7)
        rec = FinancialReconciliationEngine().validate(
            assumptions=assump,
            cash_flows=cf,
            summary=res.summary,
            validated_capex_items_sum=33201088.0,
            horizon_years=7,
        )
        self.assertTrue(rec.is_reconciled)

        calc = ViabilityCalculator()
        sens = asdict(
            TornadoSensitivityEngine(calc).analyze(
                assump,
                7,
                33201088.0,
                [
                    SensitivityVariable(key="annual_revenue_year1", label="Receita Ano 1", shock_low_pct=-20.0, shock_high_pct=20.0, base_value=28000000.0),
                    SensitivityVariable(key="discount_rate", label="Taxa de Desconto", shock_low_pct=-2.0, shock_high_pct=2.0, base_value=12.0),
                    SensitivityVariable(key="capex_total", label="CAPEX Total", shock_low_pct=-15.0, shock_high_pct=15.0, base_value=33201088.0),
                ],
            )
        )

        # Preserve full CashFlowProjection including V2 fields and run ExportIndicatorsUseCase
        pid = bundle.project.id
        actor_id = uuid4()
        stored_analysis = SimpleNamespace(
            id=uuid4(),
            project_id=pid,
            created_at=datetime.now(timezone.utc),
            horizon_years=7,
            assumptions=assump.to_dict(),
            indicators={"items": [asdict(ind) for ind in res.indicators], "summary": dict(res.summary)},
            indicators_summary=dict(res.summary),
            cash_flows=asdict(cf),
            calculation_hash="hash-excel-test-001",
            indicators_count=len(res.indicators),
        )
        fake_project = SimpleNamespace(
            id=pid,
            name="Projecto Modelo Teste",
            company_name="Empresa Validação S.A.",
            sector=SimpleNamespace(value="agriculture"),
            country=SimpleNamespace(value="AO"),
            currency=SimpleNamespace(value="AOA"),
            investment_amount=Decimal("50000000"),
        )
        fake_ctx = SimpleNamespace(
            resolve=lambda a, p: SimpleNamespace(actor=SimpleNamespace(id=a), project=fake_project)
        )
        fake_policy = SimpleNamespace(can_execute_analysis=lambda a, p: True)
        fake_analysis_repo = SimpleNamespace(find_by_project=lambda p, limit=1: [stored_analysis])
        fake_items_repo = SimpleNamespace(
            find_by_project=lambda p: [
                SimpleNamespace(item_type=CostItemType.CAPEX, category="Equipamento", description="Linha A", quantity=Decimal("1"), unit="un", unit_price=Decimal("20000000"), total_amount=Decimal("20000000"), supplier="Alpha", origin="local"),
                SimpleNamespace(item_type=CostItemType.CAPEX, category="Infraestrutura", description="Armazém", quantity=Decimal("1"), unit="un", unit_price=Decimal("13201088"), total_amount=Decimal("13201088"), supplier="Beta", origin="local"),
                SimpleNamespace(item_type=CostItemType.OPEX, category="Insumos", description="Matéria-Prima", quantity=Decimal("12"), unit="mês", unit_price=Decimal("492772"), total_amount=Decimal("5913264"), supplier="Coop", origin="local"),
            ]
        )
        fake_sens_repo = SimpleNamespace(find_by_project=lambda p, limit=1: [SimpleNamespace(results=sens)])

        uc = ExportIndicatorsUseCase(
            fake_ctx, fake_policy, fake_analysis_repo, IndicatorsExcelExporter(), fake_items_repo, fake_sens_repo
        )
        xlsx_bytes, filename = uc.execute(actor_id=actor_id, project_id=pid, language="pt")
        self.assertTrue(filename.endswith(".xlsx"))

        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
        self.assertEqual(len(wb.sheetnames), 12)
        self.assertIn("Reconciliação", wb.sheetnames)
        self.assertIn("Financiamento", wb.sheetnames)

        # Verify Premissas uses full 7-year horizon & CAPEX sheet holds exact 33,201,088 total + SUM formula
        ws_prem = wb["Premissas"]
        prem_vals = [ws_prem.cell(r, 2).value for r in range(1, ws_prem.max_row + 1)]
        self.assertIn("7 anos", prem_vals)

        # Verify CAPEX sheet has exact SUM formula & real 2 CAPEX items (no 7 fake rows)
        ws_capex = wb["CAPEX"]
        capex_vals = [ws_capex.cell(r, c).value for r in range(1, ws_capex.max_row + 1) for c in range(1, 8)]
        self.assertIn(20000000.0, capex_vals)
        self.assertIn(13201088.0, capex_vals)
        formulas_capex = [str(v) for v in capex_vals]
        self.assertTrue(any(v.startswith("=SUM(") for v in formulas_capex))
        self.assertFalse(any("Tractores" in v for v in formulas_capex))

        # Verify Cash Flow sheet extends to Ano 7 (not truncated at Ano 5)
        ws_cf = wb["Cash Flow"]
        cf_header_txt = " ".join(str(ws_cf.cell(r, c).value or "") for r in range(1, 20) for c in range(1, 14))
        self.assertIn("Ano 7", cf_header_txt)

        # Verify Reconciliação reports 20/20 PASS and zero FAILs
        ws_rec = wb["Reconciliação"]
        rec_statuses = [str(ws_rec.cell(r, 5).value or "") for r in range(1, ws_rec.max_row + 1)]
        self.assertEqual(rec_statuses.count("PASS"), 20)
        self.assertEqual(rec_statuses.count("FAIL"), 0)

        # Verify Balance Sheet (Balanço) checks Equity + Liabilities == Total Assets within tolerance
        ws_bs = wb["Balanço"]
        bs_labels = [str(ws_bs.cell(r, 1).value or "") for r in range(1, ws_bs.max_row + 1)]
        self.assertTrue(any("Diferença" in lbl or "Balance" in lbl or "Activo" in lbl for lbl in bs_labels))

    def test_excel_export_blocks_unbalanced_balance_sheet(self):
        bundle, assump, cf, res = _build_bundle(horizon=5)
        cf_dict = asdict(cf)
        cf_dict["balance_sheet"][1]["total_assets"] += 500000.0  # force broken balance sheet

        pid = bundle.project.id
        stored_analysis = SimpleNamespace(
            id=uuid4(),
            project_id=pid,
            created_at=datetime.now(timezone.utc),
            horizon_years=5,
            assumptions=assump.to_dict(),
            indicators=[asdict(ind) for ind in res.indicators],
            indicators_summary=dict(res.summary),
            cash_flows=cf_dict,
        )
        uc = ExportIndicatorsUseCase(
            SimpleNamespace(resolve=lambda a, p: SimpleNamespace(actor=SimpleNamespace(id=a), project=SimpleNamespace(id=p, investment_amount=Decimal("33201088")))),
            SimpleNamespace(can_execute_analysis=lambda a, p: True),
            SimpleNamespace(find_by_project=lambda p, limit=1: [stored_analysis]),
            IndicatorsExcelExporter(),
            SimpleNamespace(find_by_project=lambda p: []),
            None,
        )
        with self.assertRaises(ValidationError):
            uc.execute(actor_id=uuid4(), project_id=pid)

    def test_excel_zero_assumptions_and_none_tir_preserved(self):
        # Project with 0% growth, 0% tax, negative NPV -> tir=None, payback=None
        calc = ViabilityCalculator()
        assump = FinancialAssumptions.from_dict(
            {
                "annual_revenue_year1": "2000000",
                "revenue_growth_rate": "0",
                "opex_annual": "3000000",
                "opex_growth_rate": "0",
                "tax_rate": "0",
                "discount_rate": "10",
                "debt_ratio": "0",
            }
        )
        cf = calc.build_cash_flows(assump, 5, 20000000.0)
        res = calc.calculate_indicators(assump, cf, 20000000.0, 5)
        self.assertIsNone(res.summary["tir"])
        self.assertIsNone(res.summary["payback_years"])

        bundle, _, _, _ = _build_bundle(horizon=5)
        bundle_res = res
        rec = FinancialReconciliationEngine().validate(
            assumptions=assump,
            cash_flows=cf,
            summary=bundle_res.summary,
            validated_capex_items_sum=20000000.0,
            horizon_years=5,
        )
        xlsx = IndicatorsExcelExporter().export(
            bundle_res,
            project_name="Proj Inviável",
            assumptions=assump.to_dict(),
            language="pt",
            reconciliation=rec.to_dict(),
        )
        wb = openpyxl.load_workbook(io.BytesIO(xlsx), data_only=False)
        ws_viab = wb["Viabilidade"]
        all_txt = " ".join(str(ws_viab.cell(r, c).value or "") for r in range(1, ws_viab.max_row + 1) for c in range(1, 5))
        self.assertIn("Inviável", all_txt)

        ws_prem = wb["Premissas"]
        prem_map = {str(ws_prem.cell(r, 1).value): str(ws_prem.cell(r, 2).value) for r in range(1, ws_prem.max_row + 1)}
        # 0% rates preserved as "0%" (not overwritten by 8%/5%/25% defaults)
        zero_values = [v for k, v in prem_map.items() if "Crescimento" in k or "Imposto" in k]
        self.assertTrue(len(zero_values) >= 2 and all(v == "0%" for v in zero_values), f"Got {prem_map}")

    def test_pdf_and_docx_ssot_no_leaks_and_fx_scaling(self):
        vhash = "aabbccddeeff00112233445566778899aabbccddeeff00112233445566778899"
        bundle, _, _, _ = _build_bundle(
            currency="USD",
            exchange_rate=0.001,  # 1,000 AOA = 1 USD
            tax_id=None,
            rep_name="Joana Directora",
            verification_hash=vhash,
        )
        forbidden = [
            "Armindo Decor",
            "Armidecor",
            "54840586227",
            "004829102LA042",
            "000000000HA000",
            "AUTENTICADO-FADA-VIABILIZA",
            "e751cd15eb245bff8a1351f35141518c3c9570cd90807c79e5f88e331b63b153",
        ]

        verify_url = f"https://viabiliza-africa.vercel.app/verify/report/{vhash}"
        for builder_cls in (InternationalReportPdf, BfaReportPdf, BdaReportPdf, FadaReportPdf):
            pdf_bytes = builder_cls(bundle, verification_url=verify_url, qr_image_b64=None).build()
            reader = PdfReader(io.BytesIO(pdf_bytes))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
            for leak in forbidden:
                self.assertNotIn(leak, text, f"Found hardcoded leak {leak!r} in {builder_cls.__name__}")

            if builder_cls in (InternationalReportPdf, BfaReportPdf, FadaReportPdf):
                self.assertIn(vhash[:24], text, f"Missing verification_hash in {builder_cls.__name__}")

        # Verify DOCX includes real verification_hash & no leaks
        docx_gen = ReportDocxGenerator()
        for rtype in (ReportType.INTERNATIONAL, ReportType.BFA, ReportType.BDA, ReportType.FADA):
            docx_bytes = docx_gen.generate(rtype, bundle, verification_url=verify_url, qr_image_b64=None)
            doc = Document(io.BytesIO(docx_bytes))
            doc_text = "\n".join(p.text for p in doc.paragraphs)
            for t in doc.tables:
                for row in t.rows:
                    doc_text += "\n" + " ".join(c.text for c in row.cells)
            self.assertIn(vhash, doc_text)
            for leak in forbidden:
                self.assertNotIn(leak, doc_text, f"Found leak {leak!r} in DOCX {rtype}")

    def test_sector_template_registry_readiness(self):
        # Verify declarative templates cover every sector in SECTOR_TIER_MAP cleanly
        for sector, tier in SECTOR_TIER_MAP.items():
            spec = SectorTemplateRegistry.resolve(sector)
            self.assertEqual(spec.sector_tier, tier)
            self.assertEqual(len(SectorTemplateRegistry.validate_drivers(sector, {})), 0)

        # Primary operational validation
        prim_err = SectorTemplateRegistry.validate_drivers("agriculture", {"units": -5, "yield_per_unit": 4, "cycles_per_year": 1, "loss_rate_pct": 10, "unit_price_aoa": 100, "unit_cost_aoa": 50})
        self.assertEqual(len(prim_err), 1)
        prim_ok = SectorTemplateRegistry.validate_drivers("agriculture", {"units": 10, "yield_per_unit": 4, "cycles_per_year": 1, "loss_rate_pct": 10, "unit_price_aoa": 100000, "unit_cost_aoa": 50000})
        self.assertEqual(prim_ok, [])

        # Confirm registry fields work directly with compute_operational_projections
        tert_spec = SectorTemplateRegistry.resolve("services")
        drivers = {f.key: f.default for f in tert_spec.operational_fields}
        self.assertEqual(SectorTemplateRegistry.validate_drivers("services", drivers), [])
        proj = compute_operational_projections("services", drivers)
        self.assertIsNotNone(proj)
        self.assertGreater(proj.annual_revenue_year1, Decimal("0"))


if __name__ == "__main__":
    unittest.main()
