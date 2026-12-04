"""Auditoria SADC Completa (16 Estados-Membros, 28 Moedas, Tags PROMOVIDO_COM_INCENTIVOS / NECESSIDADE_ESTRUTURAL)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import io
import unittest
from uuid import uuid4

from pypdf import PdfReader

from app.application.services.fx_service import convert_amount, fx_rate
from app.application.services.strategic_insights_service import StrategicInsightsService
from app.domain.catalog.sadc_sector_intelligence import (
    SADC_COUNTRY_SECTOR_CATALOG,
    TAG_PROMOTED,
    TAG_STRUCTURAL_NEED,
    build_sadc_metadata_payload,
    classify_country_sector,
)
from app.domain.entities.project import Project
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.project_status import ProjectStatus
from app.domain.enums.promoter_type import PromoterType
from app.infrastructure.pdf.international_report import InternationalReportPdf
from app.presentation.schemas.project_schemas import CreateProjectSchema
from tests.test_phase2_excel_pdf_ssot import _build_bundle

ALL_16_SADC = (
    "AO", "ZA", "NA", "BW", "ZM", "MZ", "CD", "TZ",
    "ZW", "MG", "MW", "MU", "SZ", "LS", "SC", "KM",
)


class TestSadc16MatrixAndCurrencies(unittest.TestCase):
    def test_all_16_sadc_countries_and_28_currencies_supported(self):
        self.assertEqual(len(Country.values()), 29)
        self.assertEqual(len(Currency.values()), 29)

        for cc in ALL_16_SADC:
            self.assertTrue(Country.is_valid(cc), f"País SADC em falta: {cc}")
            self.assertIn(cc, SADC_COUNTRY_SECTOR_CATALOG)
            def_ccy = SADC_COUNTRY_SECTOR_CATALOG[cc]["default_currency"]
            self.assertTrue(Currency.is_valid(def_ccy), f"Moeda SADC inválida: {def_ccy}")
            self.assertGreater(fx_rate("USD", def_ccy), 0.0)
            self.assertGreater(convert_amount(1000, def_ccy, "USD"), 0.0)

        payload = build_sadc_metadata_payload()
        self.assertEqual(len(payload["classification_tags"]), 2)
        for cc in ALL_16_SADC:
            self.assertIn(cc, payload["agencies"])
            self.assertIn(cc, payload["country_sector_matrix"])

    def test_sadc_double_tags_promoted_and_structural_need(self):
        za_energy = classify_country_sector("ZA", "energy")
        self.assertEqual(za_energy["agency_name"], "InvestSA")
        self.assertTrue(za_energy["is_promoted"])
        self.assertTrue(za_energy["is_structural_need"])
        self.assertTrue(za_energy["is_dual_priority"])
        self.assertIn(TAG_PROMOTED, za_energy["tags"])
        self.assertIn(TAG_STRUCTURAL_NEED, za_energy["tags"])

        mu_services = classify_country_sector("MU", "services")
        self.assertEqual(mu_services["agency_name"], "EDB Mauritius")
        self.assertTrue(mu_services["is_promoted"])

        sc_agri = classify_country_sector("SC", "agriculture")
        self.assertEqual(sc_agri["agency_name"], "SIB")
        self.assertTrue(sc_agri["is_structural_need"])

        ls_mfg = classify_country_sector("LS", "manufacturing")
        self.assertEqual(ls_mfg["agency_name"], "LNDC")
        self.assertTrue(ls_mfg["is_dual_priority"])

    def test_create_project_schema_accepts_new_sadc_countries_and_currencies(self):
        cases = [
            ("ZW", "ZWG", "roads_bridges", "ZID-889911", "+263771234567", "Harare", "Harare Urban"),
            ("MU", "MUR", "fisheries", "NID12345678", "+23051234567", "Port Louis", "Port Louis"),
            ("MW", "MWK", "water_sanitation", "MW99887766", "+265991234567", "Lilongwe", "Area 3"),
            ("KM", "KMF", "ports_maritime", "KM55443322", "+2693212345", "Ngazidja", "Moroni"),
        ]
        for cc, ccy, sec, doc_id, phone, prov, mun in cases:
            loaded = CreateProjectSchema().load(
                {
                    "name": f"Projeto SADC {cc}",
                    "company_name": f"Entidade {cc}",
                    "sector": sec,
                    "country": cc,
                    "currency": ccy,
                    "promoter_type": PromoterType.PPP_CONCESSION.value,
                    "investment_amount": "12000000.00",
                    "project_horizon_years": 10,
                    "rep_full_name": "Director Projecto",
                    "rep_email": f"dir@{cc.lower()}.org",
                    "rep_id_number": doc_id,
                    "rep_phone": phone,
                    "company_province": prov,
                    "company_municipality": mun,
                }
            )
            self.assertEqual(loaded["country"], cc)
            self.assertEqual(loaded["currency"], ccy)

    def test_strategic_insights_and_pdf_adapt_to_sadc_country(self):
        now = datetime.now(timezone.utc)
        proj = Project(
            id=uuid4(),
            owner_id=uuid4(),
            name="Corredor Logístico Nacala-Beira",
            description="Infraestrutura portuária e ferroviária",
            company_name="Consórcio Corredor Moçambique",
            company_tax_id="400123456",
            sector=ProjectSector.PORTS_MARITIME,
            country=Country.MOZAMBIQUE,
            currency=Currency.MZN,
            investment_amount=Decimal("250000000.00"),
            project_horizon_years=15,
            discount_rate=Decimal("13.50"),
            status=ProjectStatus.IN_PROGRESS,
            has_approved_budget=False,
            deleted_at=None,
            created_at=now,
            updated_at=now,
            company_province="Sofala",
            company_municipality="Beira",
        )
        insights = StrategicInsightsService().generate(proj)
        self.assertIn("APIEX", " ".join(insights["swot_analysis"]["opportunities"]))
        self.assertNotIn("em Angola", insights["mission"])
        self.assertIn("Moçambique", insights["mission"])
        self.assertEqual(insights["sadc_classification"]["agency_name"], "APIEX")

        bundle, _, _, _ = _build_bundle(currency="MZN")
        bundle.project.country = "MZ"
        bundle.project.sector = "ports_maritime"
        bundle.report_currency = "MZN"
        pdf_bytes = InternationalReportPdf(
            bundle,
            verification_url="https://app.viabiliza-africa.com/verify/report/sadc",
            qr_image_b64=None,
            template_style="classic",
        ).build()
        text = " ".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(pdf_bytes)).pages)
        text = " ".join(text.split())
        self.assertIn("APIEX", text)
        self.assertIn("Promovido c/ Incentivos", text)
        self.assertNotIn("[PROMOVIDO_COM_INCENTIVOS", text)


if __name__ == "__main__":
    unittest.main()
