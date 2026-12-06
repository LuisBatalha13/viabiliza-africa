"""End-to-end tests for Quaternary/Fintech (AngoPay + Aviso BNA 4/25) & Multi-Tier Operational Taxonomy."""

from __future__ import annotations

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
from app.application.services.analysis_context_builder import AnalysisContextBuilder
from app.domain.catalog.cost_centers import compute_cost_center_analytics, infer_cost_center
from app.domain.catalog.operational_taxonomy import (
    build_operational_model_summary,
    get_operational_taxonomy,
    validate_revenue_streams_compliance,
)
from app.domain.catalog.sector_templates import SectorTemplateRegistry
from app.domain.enums.cost_item_type import CostItemType
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.report_type import ReportType
from app.infrastructure.docx.report_docx_generator import ReportDocxGenerator
from app.infrastructure.excel.indicators_exporter import IndicatorsExcelExporter
from app.infrastructure.financial.reconciliation_engine import FinancialReconciliationEngine
from app.infrastructure.financial.viability_calculator import ViabilityCalculator
from app.infrastructure.pdf.international_report import InternationalReportPdf


class TestFintechAndMultiTierOperationalModel(unittest.TestCase):
    def test_all_four_macro_tiers_and_quaternary_fintech_taxonomy(self):
        from app.domain.catalog.operational_taxonomy import _TAXONOMY_BY_TIER_OR_SECTOR
        from app.domain.catalog.sector_drivers import SECTOR_TIER_MAP

        all_sectors = ProjectSector.values()
        self.assertEqual(len(all_sectors), 21)
        seen_tiers: set[str] = set()
        for sec in all_sectors:
            self.assertIn(sec, _TAXONOMY_BY_TIER_OR_SECTOR, f"Sector missing dedicated operational taxonomy: {sec}")
            tpl = SectorTemplateRegistry.serialize(sec, currency="AOA", language="pt", country="AO")
            exp_tier = SECTOR_TIER_MAP[sec]
            self.assertEqual(tpl["sector_tier"], exp_tier)
            tax = tpl["operational_taxonomy"]
            self.assertEqual(tax["macro_tier"], exp_tier)
            seen_tiers.add(exp_tier)
            self.assertGreaterEqual(len(tax["revenue_stream_templates"]), 2)
            self.assertGreaterEqual(len(tax["opex_group_templates"]), 3)
            for grp in tax["opex_group_templates"]:
                self.assertGreaterEqual(len(grp["sub_items"]), 2)

        self.assertEqual(seen_tiers, {"primary", "secondary", "tertiary", "quaternary"})

        fintech_tax = get_operational_taxonomy("technology", country="AO", language="pt")
        self.assertEqual(len(fintech_tax["revenue_stream_templates"]), 8)
        self.assertEqual(
            [g["label"] for g in fintech_tax["opex_group_templates"]],
            ["Custos tecnológicos", "Custos regulatórios", "Custos comerciais", "Custos operacionais"],
        )
        self.assertTrue(
            any("4/25" in r["rule"] for r in fintech_tax["regulatory_rules"])
        )

    def test_angopay_fintech_e2e_multi_revenue_bna_4_25_and_grouped_opex_across_pdf_excel_docx(self):
        # 1. Verify BNA Aviso 4/25 validator catches prohibited e-money account maintenance fee if allowed
        bad_alerts = validate_revenue_streams_compliance(
            "technology",
            "AO",
            [
                {
                    "name": "Comissão de gestão e manutenção de contas de moeda electrónica",
                    "annual_amount": 5000000,
                    "enabled": True,
                    "regulatory_status": "allowed",
                }
            ],
        )
        self.assertEqual(len(bad_alerts), 1)
        self.assertEqual(bad_alerts[0]["rule_code"], "BNA_AVISO_4_25")

        # 2. Construct all 8 AngoPay allowed streams + 1 explicitly excluded Aviso 4/25 stream
        revenue_streams = [
            {"name": "Serviços de aceitação de pagamentos", "category": "Adquirência", "billing_model": "MDR % volume", "annual_amount": 180000000, "enabled": True, "regulatory_status": "allowed"},
            {"name": "Serviços comerciais", "category": "Comerciantes", "billing_model": "Fee mensal POS/QR", "annual_amount": 65000000, "enabled": True, "regulatory_status": "allowed"},
            {"name": "Pagamentos de facturas", "category": "Utilities", "billing_model": "Comissão fixa/factura", "annual_amount": 55000000, "enabled": True, "regulatory_status": "allowed"},
            {"name": "Serviços empresariais", "category": "B2B", "billing_model": "Subscrição empresarial", "annual_amount": 72000000, "enabled": True, "regulatory_status": "allowed"},
            {"name": "APIs", "category": "Plataforma", "billing_model": "Taxa por chamada API", "annual_amount": 48000000, "enabled": True, "regulatory_status": "allowed"},
            {"name": "Serviços de integração", "category": "Setup", "billing_model": "Fee integração", "annual_amount": 35000000, "enabled": True, "regulatory_status": "allowed"},
            {"name": "Contratos institucionais", "category": "Institucional", "billing_model": "SLA anual", "annual_amount": 90000000, "enabled": True, "regulatory_status": "allowed"},
            {"name": "Serviços de valor acrescentado legalmente permitidos", "category": "VAS", "billing_model": "Comissão VAS", "annual_amount": 45000000, "enabled": True, "regulatory_status": "allowed"},
            {"name": "Comissão de gestão/manutenção de contas de moeda electrónica", "category": "Moeda Electrónica", "billing_model": "Vedado (Aviso 4/25)", "annual_amount": 99999999, "enabled": False, "regulatory_status": "excluded_by_regulation", "regulatory_note": "Excluída nos termos do Aviso n.º 4/25."},
        ]
        expected_rev_y1 = Decimal("590000000")

        # 3. Construct all 22 OPEX sub-items across the 4 requested blocks + 2 CAPEX items
        opex_specs = [
            ("Custos tecnológicos", "tech_costs", [("Desenvolvimento", 42000000), ("Infraestrutura", 28000000), ("Segurança", 18000000), ("Licenciamento", 14000000), ("Telecomunicações", 12000000), ("Monitorização", 9000000)]),
            ("Custos regulatórios", "regulatory_costs", [("Constituição", 6000000), ("Licenciamento", 15000000), ("Auditoria", 11000000), ("Compliance", 16000000), ("Assessoria jurídica", 9500000), ("Certificação", 12500000)]),
            ("Custos comerciais", "commercial_costs", [("Agentes", 32000000), ("Comerciantes", 21000000), ("Marketing", 25000000), ("Distribuição", 11000000), ("Formação", 8000000)]),
            ("Custos operacionais", "operational_costs", [("Atendimento", 19000000), ("Tesouraria", 14000000), ("Reconciliação", 13000000), ("Operações", 22000000), ("Gestão de incidentes", 10000000)]),
        ]
        cost_item_objs = [
            SimpleNamespace(item_type=CostItemType.CAPEX, category="Plataforma Core", description="Core Bancário & Switch Pagamentos", quantity=Decimal("1"), unit="un", unit_price=Decimal("220000000"), total_amount=Decimal("220000000"), supplier_name="TechPay", metadata={"asset_class": "it_software", "cost_center": "CC-07"}),
        ]
        report_cost_items = [
            {"type": "capex", "item_type": "capex", "category": "Plataforma Core", "description": "Core Bancário & Switch Pagamentos", "quantity": 1, "unit": "un", "unit_price": 220000000.0, "total": 220000000.0, "total_amount": 220000000.0, "asset_class": "it_software", "cost_center": "CC-07"},
        ]
        expected_opex_y1 = Decimal("0")
        for grp_lbl, grp_key, subs in opex_specs:
            for sub_desc, amt in subs:
                expected_opex_y1 += Decimal(str(amt))
                cc = infer_cost_center("opex", grp_lbl, sub_desc)
                cost_item_objs.append(
                    SimpleNamespace(
                        item_type=CostItemType.OPEX,
                        category=grp_lbl,
                        description=sub_desc,
                        quantity=Decimal("1"),
                        unit="ano",
                        unit_price=Decimal(str(amt)),
                        total_amount=Decimal(str(amt)),
                        supplier_name="Fornecedor",
                        metadata={"cost_group": grp_key, "cost_center": cc},
                    )
                )
                report_cost_items.append(
                    {
                        "type": "opex",
                        "item_type": "opex",
                        "category": grp_lbl,
                        "cost_group": grp_key,
                        "cost_center": cc,
                        "description": sub_desc,
                        "quantity": 1,
                        "unit": "ano",
                        "unit_price": float(amt),
                        "total": float(amt),
                        "total_amount": float(amt),
                    }
                )

        # Verify CC-07 & CC-08 inference works for Tech and Regulatory items
        self.assertEqual(infer_cost_center("opex", "Custos tecnológicos", "Infraestrutura"), "CC-07")
        self.assertEqual(infer_cost_center("opex", "Custos regulatórios", "Compliance"), "CC-08")

        proj = SimpleNamespace(
            sector=ProjectSector.TECHNOLOGY,
            country=Country.ANGOLA,
            currency=Currency.AOA,
            project_horizon_years=5,
            investment_amount=Decimal("220000000"),
            discount_rate=Decimal("16.0"),
        )
        builder = AnalysisContextBuilder()
        assump = builder.build_assumptions(
            proj,
            cost_item_objs,
            overrides={
                "revenue_streams": revenue_streams,
                "operational_notes": [
                    "Não deverá ser prevista receita de comissão pela gestão ou manutenção de contas de moeda electrónica, dado o enquadramento do Aviso n.º 4/25."
                ],
                "discount_rate": "16",
                "debt_ratio": "30",
            },
        )
        self.assertEqual(assump.annual_revenue_year1, expected_rev_y1)
        self.assertEqual(assump.opex_annual, expected_opex_y1)

        calc = ViabilityCalculator()
        cf = calc.build_cash_flows(assump, 5, 220000000.0)
        res = calc.calculate_indicators(assump, cf, 220000000.0, 5, currency="AOA")
        rec = FinancialReconciliationEngine().validate(
            assumptions=assump,
            cash_flows=cf,
            summary=res.summary,
            validated_capex_items_sum=220000000.0,
            validated_opex_items_sum=float(expected_opex_y1),
            horizon_years=5,
            currency="AOA",
        )
        self.assertTrue(rec.is_reconciled, f"Reconciliation failed: {rec.errors}")

        cc_summary = compute_cost_center_analytics(report_cost_items, annual_revenue_y1=float(expected_rev_y1), language="pt")
        cc_codes = {c["code"] for c in cc_summary["centers"]}
        self.assertIn("CC-07", cc_codes)
        self.assertIn("CC-08", cc_codes)

        # Build bundle and inspect PDF, Excel, DOCX
        bundle = ReportDataBundle(
            project=ReportProjectData(
                id=uuid4(),
                name="AngoPay Pagamentos S.A.",
                description="Plataforma Fintech de Pagamentos em Angola",
                company_name="AngoPay S.A.",
                company_tax_id="5410098765",
                sector="technology",
                country="AO",
                currency="AOA",
                investment_amount=Decimal("220000000"),
                horizon_years=5,
                discount_rate=Decimal("16.0"),
                status="analyzed",
            ),
            cost_items=report_cost_items,
            capex_total=Decimal("220000000"),
            opex_total=expected_opex_y1,
            assumptions=assump.to_dict(),
            indicators_summary=res.summary,
            cash_flows=cf.to_dict(),
            report_currency="AOA",
            report_language="pt",
            exchange_rate=1.0,
        )

        # Verify PDF renders all 8 revenue streams, Aviso 4/25 exclusion, 4 OPEX blocks & sub-items
        pdf_bytes = InternationalReportPdf(
            bundle, verification_url="https://app.viabiliza-africa.com", qr_image_b64=None
        ).build()
        pdf_raw = "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(pdf_bytes)).pages)
        pdf_text = " ".join(pdf_raw.split())
        for token in (
            "5.0. Modelo Financeiro Operacional",
            "Serviços de aceitação de pagamentos",
            "Pagamentos de facturas",
            "Contratos institucionais",
            "Serviços de valor acrescentado legalmente permitidos",
            "Aviso n.º 4/25",
            "CUSTOS TECNOLÓGICOS",
            "CUSTOS REGULATÓRIOS",
            "CUSTOS COMERCIAIS",
            "CUSTOS OPERACIONAIS",
            "Telecomunicações",
            "Assessoria jurídica",
            "Gestão de incidentes",
            "Reconciliação",
        ):
            self.assertIn(token, pdf_text, f"Missing token in PDF: {token}")

        # Verify Excel renders DRE structured model without corrupting live formulas
        xlsx_bytes = IndicatorsExcelExporter().export(
            res,
            project_name="AngoPay Pagamentos S.A.",
            company_name="AngoPay S.A.",
            sector="technology",
            country="AO",
            currency="AOA",
            assumptions=assump.to_dict(),
            cost_items=report_cost_items,
            horizon_years=5,
            language="pt",
        )
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
        dre_ws = wb["DRE"]
        dre_vals = " ".join(str(c.value) for row in dre_ws.iter_rows(values_only=False) for c in row if c.value is not None)
        self.assertIn("MODELO FINANCEIRO OPERACIONAL", dre_vals)
        self.assertIn("Serviços de aceitação de pagamentos", dre_vals)
        self.assertIn("Custos tecnológicos", dre_vals)
        self.assertIn("Custos regulatórios", dre_vals)
        self.assertIn("Aviso n.º 4/25", dre_vals)

        # Verify DOCX renders the same SSoT Operational Financial Model
        docx_bytes = ReportDocxGenerator().generate(
            ReportType.INTERNATIONAL,
            bundle,
            verification_url="https://app.viabiliza-africa.com",
            qr_image_b64=None,
        )
        doc = Document(io.BytesIO(docx_bytes))
        doc_txt = "\n".join(p.text for p in doc.paragraphs)
        for tbl in doc.tables:
            for r in tbl.rows:
                doc_txt += "\n" + " ".join(c.text for c in r.cells)
        self.assertIn("Serviços de aceitação de pagamentos", doc_txt)
        self.assertIn("Aviso n.º 4/25", doc_txt)
        self.assertIn("CUSTOS REGULATÓRIOS", doc_txt)
        self.assertIn("Gestão de incidentes", doc_txt)


if __name__ == "__main__":
    unittest.main()
