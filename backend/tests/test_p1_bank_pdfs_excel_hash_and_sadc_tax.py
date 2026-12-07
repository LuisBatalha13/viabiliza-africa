"""Sprint P1 regression tests:
1. Verification QR hash binding + resolved_currency + BDA/FADA calculation prerequisites.
2. BFA, BDA, FADA alignment to operational taxonomy & removal of hardcoded agronomy in non-agro sectors.
3. Excel 3-statement live linking: Premissas ($D$) -> DRE -> Cash Flow -> Viabilidade.
4. SADC accelerated tax depreciation (ZA Sec. 12B/12C, NA Sec. 17, MZ Dec. 72/2013 vs AO DP 207/15),
   country-parameterized SectorItemCatalog, and IPO data provenance flags.
"""

from __future__ import annotations

import hashlib
import io
import json
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
import unittest
from uuid import uuid4

import openpyxl
from pypdf import PdfReader

from app.application.dto.report_data import ReportDataBundle, ReportProjectData
from app.application.services.report_prerequisites_validator import ReportPrerequisitesValidator
from app.application.use_cases.reports.generate_report import GenerateReportUseCase
from app.domain.catalog.depreciation_schedule import compute_legal_depreciation_schedule
from app.domain.catalog.sector_item_catalog import SectorItemCatalog
from app.domain.enums.budget_status import BudgetStatus
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.report_type import ReportType
from app.domain.exceptions.domain_exceptions import ValidationError
from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter
from app.infrastructure.financial.ipo_valuation_engine import compute_ipo_valuation
from app.infrastructure.pdf.report_generator import ReportPdfGenerator
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class _FakeSha256:
    def hash_string(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(pdf_bytes)).pages)


def _build_fintech_bundle() -> tuple[ReportDataBundle, object, object, object]:
    bundle, assump, cf, res = _build_bundle(currency="AOA", verification_hash="a" * 64)
    bundle.project.sector = "fintech"
    bundle.project.country = "AO"
    bundle.project.company_province = "Luanda"
    bundle.project.company_municipality = "Talatona"
    bundle.project.name = "AngoPay Pagamentos Digitais"
    bundle.project.company_name = "AngoPay, S.A."
    bundle.project.rep_full_name = "Carlos Mendes"
    bundle.project.rep_role = "PCA / CEO"
    bundle.assumptions = {
        **(bundle.assumptions or {}),
        "sector": "fintech",
        "revenue_streams": [
            {
                "name": "Serviços de aceitação de pagamentos",
                "category": "Pagamentos",
                "billing_model": "% MDR",
                "annual_amount": 45000000,
                "enabled": True,
            },
            {
                "name": "APIs & Integração Empresarial",
                "category": "Plataforma",
                "billing_model": "Subscrição SaaS",
                "annual_amount": 15000000,
                "enabled": True,
            },
            {
                "name": "Comissão de manutenção de conta de moeda electrónica",
                "category": "Vedado",
                "billing_model": "Fee conta",
                "annual_amount": 5000000,
                "enabled": False,
                "regulatory_status": "excluded_regulation",
                "regulatory_note": "Vedado pelo Aviso n.º 4/25 do BNA.",
            },
        ],
        "opex_breakdown": [
            {"group": "Custos tecnológicos", "name": "Cloud, Segurança & APIs", "annual_amount": 6000000, "cost_center": "CC-07"},
            {"group": "Custos regulatórios", "name": "Compliance & Auditoria BNA", "annual_amount": 2500000, "cost_center": "CC-04"},
            {"group": "Custos comerciais", "name": "Rede de Agentes & Marketing", "annual_amount": 3500000, "cost_center": "CC-03"},
            {"group": "Custos operacionais", "name": "Tesouraria & Reconciliação", "annual_amount": 2000000, "cost_center": "CC-01"},
        ],
    }
    bundle.cost_items = [
        {"type": "capex", "category": "Tecnologia", "description": "Plataforma Core Pagamentos", "quantity": 1, "unit": "un", "unit_price": 20000000, "total": 20000000},
        {"type": "opex", "category": "Custos tecnológicos", "description": "Infraestrutura & Segurança SOC", "quantity": 12, "unit": "mês", "unit_price": 500000, "total": 6000000},
        {"type": "opex", "category": "Custos regulatórios", "description": "Compliance & Certificação PCI-DSS", "quantity": 12, "unit": "mês", "unit_price": 200000, "total": 2400000},
    ]
    return bundle, assump, cf, res


class TestSprintP1AuditFixes(unittest.TestCase):
    def test_prerequisites_require_analysis_for_bda_and_fada(self):
        pid = uuid4()
        project = SimpleNamespace(
            id=pid,
            investment_amount=Decimal("50000000"),
            project_horizon_years=5,
            company_name="AngoAgro Lda",
            currency=SimpleNamespace(value="AOA"),
        )
        items = [SimpleNamespace(id=uuid4())]
        val_no_analysis = ReportPrerequisitesValidator(
            SimpleNamespace(find_by_id=lambda _id: project),
            SimpleNamespace(find_by_project=lambda _id: items),
            SimpleNamespace(find_by_project=lambda _id: []),
            SimpleNamespace(find_by_project=lambda _id, limit=1: []),
            SimpleNamespace(find_by_project=lambda _id, limit=1: []),
        )
        pending_bda = val_no_analysis.collect_pending(pid, ReportType.BDA, currency="AOA")
        pending_fada = val_no_analysis.collect_pending(pid, ReportType.FADA, currency="AOA")
        self.assertTrue(any("indicadores" in p.lower() for p in pending_bda))
        self.assertTrue(any("indicadores" in p.lower() for p in pending_fada))

        val_with_analysis = ReportPrerequisitesValidator(
            SimpleNamespace(find_by_id=lambda _id: project),
            SimpleNamespace(find_by_project=lambda _id: items),
            SimpleNamespace(find_by_project=lambda _id: []),
            SimpleNamespace(find_by_project=lambda _id, limit=1: [SimpleNamespace(id=uuid4())]),
            SimpleNamespace(find_by_project=lambda _id, limit=1: []),
        )
        self.assertEqual(val_with_analysis.collect_pending(pid, ReportType.BDA, currency="AOA"), [])
        self.assertEqual(val_with_analysis.collect_pending(pid, ReportType.FADA, currency="AOA"), [])

    def test_generate_report_requires_indicators_for_bda_fada_and_hashes_all_inputs(self):
        pid = uuid4()
        actor_id = uuid4()
        proj = SimpleNamespace(
            id=pid,
            owner_id=actor_id,
            name="Projecto Teste Hash",
            currency=SimpleNamespace(value="AOA"),
        )
        bundle, _, _, _ = _build_fintech_bundle()
        created_records = []

        def _create_report(**kwargs):
            created_records.append(kwargs)
            return SimpleNamespace(
                id=uuid4(),
                project_id=pid,
                report_type=kwargs["report_type"],
                language=kwargs["language"],
                currency=kwargs["currency"],
                title=kwargs["title"],
                verification_hash=kwargs["verification_hash"],
                file_size_bytes=kwargs["file_size_bytes"],
                qr_code_data=kwargs["qr_code_data"],
                qr_code_image=kwargs["qr_code_image"],
                metadata=kwargs["metadata"],
                generated_by=kwargs["generated_by"],
                created_at=datetime.now(timezone.utc),
            )

        uc = GenerateReportUseCase(
            SimpleNamespace(resolve=lambda _a, _p: SimpleNamespace(actor=SimpleNamespace(id=actor_id), project=proj, is_shared=False)),
            SimpleNamespace(can_generate=lambda _a, _p, is_shared=False: True),
            SimpleNamespace(aggregate=lambda _pid, report_currency="AOA", report_language="pt": bundle),
            SimpleNamespace(validate=lambda *_args, **_kwargs: None),
            SimpleNamespace(store_pdf=lambda _pid, _b: "/tmp/test.pdf", create=_create_report),
            SimpleNamespace(generate=lambda *_args, **_kwargs: b"%PDF-1.4 mock"),
            _FakeSha256(),
            SimpleNamespace(generate=lambda url: SimpleNamespace(data=url, image_base64="")),
            SimpleNamespace(create=lambda **_kw: None),
            SimpleNamespace(FRONTEND_BASE_URL="https://app.viabiliza-africa.com"),
        )

        # Verify BDA & FADA now enforce calculated indicators inside GenerateReportUseCase too
        empty_inds = list(bundle.indicators)
        bundle.indicators = []
        for rtype_str in ("bda", "fada"):
            with self.assertRaises(ValidationError):
                uc.execute(actor_id=actor_id, project_id=pid, report_type=rtype_str)

        bundle.indicators = empty_inds
        res1 = uc.execute(actor_id=actor_id, project_id=pid, report_type="international", currency=None)
        self.assertEqual(created_records[-1]["currency"], "AOA")
        h1 = res1["verification_hash"]

        # Changing assumptions or cost_items or cash_flows MUST change verification_hash even if summary stays unchanged
        bundle.assumptions["tax_rate"] = 30.0
        res2 = uc.execute(actor_id=actor_id, project_id=pid, report_type="international", currency=None)
        h2 = res2["verification_hash"]
        self.assertNotEqual(h1, h2)

        bundle.cost_items[0]["total"] = 21000000
        res3 = uc.execute(actor_id=actor_id, project_id=pid, report_type="international", currency=None)
        self.assertNotEqual(h2, res3["verification_hash"])

    def test_bfa_bda_fada_fintech_operational_taxonomy_no_agro_hardcodes(self):
        bundle, _, _, _ = _build_fintech_bundle()
        gen = ReportPdfGenerator()
        vurl = f"https://app.viabiliza-africa.com/verify/report/{bundle.verification_hash}"

        bfa_txt = _extract_pdf_text(gen.generate(ReportType.BFA, bundle, verification_url=vurl, qr_image_b64=None))
        self.assertNotIn("Agronomia", bfa_txt)
        self.assertNotIn("Engenheiro Agrónomo", bfa_txt)
        self.assertNotIn("solos agrícolas", bfa_txt)
        self.assertNotIn("cesta básica", bfa_txt)
        self.assertNotIn("Huambo", bfa_txt)
        self.assertIn("4/25", bfa_txt)
        self.assertIn("Serviços de aceitação de pagamentos", bfa_txt)
        self.assertIn("CUSTOS TECNOLÓGICOS", bfa_txt)

        bda_txt = _extract_pdf_text(gen.generate(ReportType.BDA, bundle, verification_url=vurl, qr_image_b64=None))
        self.assertIn("6.1.B", bda_txt)
        self.assertIn("6.1.C", bda_txt)
        self.assertIn("Serviços de aceitação de pagamentos", bda_txt)
        self.assertIn("CUSTOS TECNOLÓGICOS", bda_txt)
        self.assertIn("MODELO 501", bda_txt)

        fada_txt = _extract_pdf_text(gen.generate(ReportType.FADA, bundle, verification_url=vurl, qr_image_b64=None))
        self.assertNotIn("Adubos / Fertilizantes NPK", fada_txt)
        self.assertNotIn("Milho Grão Comercial", fada_txt)
        self.assertNotIn("Desmatação, lavoura", fada_txt)
        self.assertIn("Serviços de aceitação de pagamentos", fada_txt)
        self.assertIn("CUSTOS TECNOLÓGICOS", fada_txt)

    def test_excel_3_statement_live_links_premissas_to_dre_cf_viability(self):
        bundle, assump, cf, res = _build_bundle(currency="AOA")
        analysis_obj = SimpleNamespace(assumptions=assump, cash_flows=cf, indicators=res.indicators, summary=res.summary)
        xlsx = IndicatorsExcelExporter().export(
            analysis_obj,
            project_name=bundle.project.name,
            company_name=bundle.project.company_name,
            sector=bundle.project.sector,
            country=bundle.project.country,
            currency=bundle.report_currency,
            assumptions=assump.to_dict(),
            cost_items=bundle.cost_items,
            investment_amount=float(bundle.project.investment_amount),
            horizon_years=bundle.project.horizon_years,
            language="pt",
        )
        wb = openpyxl.load_workbook(io.BytesIO(xlsx), data_only=False)

        self.assertEqual(wb.sheetnames[0], "Índice")
        self.assertIn("Premissas", wb.sheetnames)
        ws_prem = wb["Premissas"]
        ws_dre = wb["DRE"]
        ws_cf = wb["Cash Flow"]
        ws_viab = wb["Viabilidade"]

        # No broken Excel tokens anywhere
        for ws in wb.worksheets:
            for r in range(1, ws.max_row + 1):
                for c in range(1, ws.max_column + 1):
                    v = ws.cell(r, c).value
                    if isinstance(v, str):
                        self.assertNotIn("#REF!", v)
                        self.assertNotIn("#NAME?", v)
                        self.assertNotIn("#VALUE!", v)

        # Premissas Column D holds numeric growth/tax/WACC cells
        prem_d_vals = [ws_prem.cell(r, 4).value for r in range(1, ws_prem.max_row + 1) if isinstance(ws_prem.cell(r, 4).value, float)]
        self.assertGreaterEqual(len(prem_d_vals), 6)

        # DRE links Revenue Yr2+, Taxes, EBITDA, EBIT, Net Income to Premissas / OPEX
        dre_formulas = [str(ws_dre.cell(r, c).value) for r in range(1, 25) for c in range(3, 8) if isinstance(ws_dre.cell(r, c).value, str) and str(ws_dre.cell(r, c).value).startswith("=")]
        self.assertTrue(any("'Premissas'!$D$" in f for f in dre_formulas), f"Expected Premissas link in DRE: {dre_formulas}")
        self.assertTrue(any("'OPEX'!" in f for f in dre_formulas))

        # Cash Flow links EBITDA and Taxes to DRE, and FCFF to CFADS / CAPEX0+NFM0
        cf_formulas = [str(ws_cf.cell(r, c).value) for r in range(1, 30) for c in range(3, 9) if isinstance(ws_cf.cell(r, c).value, str) and str(ws_cf.cell(r, c).value).startswith("=")]
        self.assertTrue(any("'DRE'!" in f for f in cf_formulas), f"Expected DRE link in Cash Flow: {cf_formulas}")

        # Viabilidade links WACC to Premissas and CAPEX/NFM to Cash Flow and VPL to NPV(...)
        viab_formulas = [str(ws_viab.cell(r, 3).value) for r in range(1, 25) if isinstance(ws_viab.cell(r, 3).value, str) and str(ws_viab.cell(r, 3).value).startswith("=")]
        self.assertTrue(any("'Premissas'!$D$" in f for f in viab_formulas))
        self.assertTrue(any("'Cash Flow'!" in f for f in viab_formulas))
        self.assertTrue(any("NPV(" in f for f in viab_formulas))

    def test_sadc_accelerated_depreciation_vs_ao_straight_line(self):
        mach_items = [
            {"type": "capex", "category": "Maquinaria", "description": "CNC Production Line", "total": 10_000_000.0, "asset_class": "machinery_industrial"},
        ]
        solar_items = [
            {"type": "capex", "category": "Energia", "description": "Sistema Solar Fotovoltaico 200kW", "total": 10_000_000.0},
        ]
        ao_dep = compute_legal_depreciation_schedule(mach_items, horizon_years=5, salvage_value_pct=0.0, country="AO")
        za_dep = compute_legal_depreciation_schedule(mach_items, horizon_years=5, salvage_value_pct=0.0, country="ZA")
        za_solar = compute_legal_depreciation_schedule(solar_items, horizon_years=5, salvage_value_pct=0.0, country="ZA")
        na_dep = compute_legal_depreciation_schedule(mach_items, horizon_years=5, salvage_value_pct=0.0, country="NA")
        mz_dep = compute_legal_depreciation_schedule(mach_items, horizon_years=5, salvage_value_pct=0.0, country="MZ")

        # AO DP 207/15 straight-line: 12.5% per year = 1,250,000
        self.assertEqual(ao_dep["annual_series_base"][1:4], [1_250_000.0, 1_250_000.0, 1_250_000.0])
        # ZA SARS Sec. 12C: 40% Yr1 / 20% Yr2-4 / 0% Yr5
        self.assertEqual(za_dep["annual_series_base"][1:6], [4_000_000.0, 2_000_000.0, 2_000_000.0, 2_000_000.0, 0.0])
        # ZA SARS Sec. 12B solar: 100% Year 1
        self.assertEqual(za_solar["annual_series_base"][1:4], [10_000_000.0, 0.0, 0.0])
        # NA NamRA Sec. 17: 33.33% x 3 years
        self.assertAlmostEqual(na_dep["annual_series_base"][1], 3_333_333.33, delta=1.0)
        self.assertEqual(na_dep["annual_series_base"][4], 0.0)
        # MZ Dec. 72/2013: 20% x 5 years
        self.assertEqual(mz_dep["annual_series_base"][1:6], [2_000_000.0] * 5)

    def test_sector_catalog_country_parameterized_and_ipo_provenance(self):
        cat = SectorItemCatalog()
        za_items = cat.list_for_sector("fintech", country="ZA")
        ao_items = cat.list_for_sector("fintech", country="AO")
        self.assertTrue(any("GUE/AGT" in i.description for i in ao_items))
        self.assertFalse(any("GUE/AGT" in i.description for i in za_items))
        self.assertTrue(any("SARS" in i.description for i in za_items))

        ipo_synth = compute_ipo_valuation(
            company_name="FinTech Demo",
            exchange_code="BODIVA",
            country="AO",
            currency="AOA",
            sector="fintech",
            is_fintech=True,
            historical_financials=None,
            valuation_inputs={},
            readiness_checklist=None,
        )
        prov = ipo_synth["data_provenance"]
        self.assertTrue(prov["historical_is_synthetic"])
        self.assertTrue(prov["peers_are_synthetic"])
        self.assertTrue(prov["fintech_is_synthetic"])
        self.assertTrue(prov["any_synthetic"])


if __name__ == "__main__":
    unittest.main()
