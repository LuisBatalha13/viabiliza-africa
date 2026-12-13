"""Testes abrangentes da Fase A: Expansão Pan-Africana (16 SADC + NG/RW/EG/KE/SN = 29 países) e Idioma Francês (FR)."""

from __future__ import annotations

import io
import unittest

from pypdf import PdfReader

from app.application.services.report_data_aggregator import ReportDataAggregator
from app.domain.catalog.aeo_countries_seed import get_seed_aeo_countries
from app.domain.catalog.country_packs import (
    COUNTRY_PACKS,
    get_country_official_language,
    get_country_pack,
)
from app.domain.catalog.report_cover_catalog import COVER_MODELS, DIVIDER_PRESETS
from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue
from app.domain.catalog.sadc_sector_intelligence import (
    SADC_COUNTRY_SECTOR_CATALOG,
    build_sadc_metadata_payload,
    classify_country_sector,
)
from app.domain.enums.country import Country
from app.domain.enums.financing_bank import FinancingBank
from app.domain.enums.financing_type import FinancingType
from app.domain.enums.project_sector import ProjectSector
from app.domain.enums.project_status import ProjectStatus
from app.domain.enums.promoter_type import PromoterType
from app.domain.enums.report_language import ReportLanguage
from app.domain.enums.report_template import ReportTemplate
from app.domain.enums.report_type import ReportType
from app.infrastructure.email.templates import (
    render_password_reset_email,
    render_signup_otp_email,
)
from app.infrastructure.pdf.academic_report import AcademicReportPdf
from app.infrastructure.pdf.aeo_outlook_pdf import generate_aeo_outlook_pdf
from app.infrastructure.pdf.international_report import InternationalReportPdf
from app.infrastructure.scraping.angolan_bank_rate_scraper import AngolanBankRateScraper
from app.presentation.schemas.auth_schemas import UpdateUserPreferencesSchema
from app.presentation.schemas.report_schemas import GenerateReportSchema
from tests.test_phase2_excel_pdf_ssot import _build_bundle

SADC_PLUS_5 = (
    "AO", "ZA", "NA", "BW", "ZM", "MZ", "CD", "TZ",
    "ZW", "MG", "MW", "MU", "SZ", "LS", "SC", "KM",
    "NG", "RW", "EG", "KE", "SN",
)


class TestPhaseAPanAfricanI18n(unittest.TestCase):
    def test_29_country_packs_and_aeo_seed_and_sadc_plus_5_matrix(self):
        codes = Country.values()
        self.assertEqual(len(codes), 29)
        aeo_codes = {item["country_code"] for item in get_seed_aeo_countries()}

        for cc in codes:
            self.assertIn(cc, COUNTRY_PACKS, f"Country pack em falta: {cc}")
            self.assertIn(cc, aeo_codes, f"AEO seed em falta: {cc}")
            pack = get_country_pack(cc)
            self.assertTrue(pack.get("name_pt"))
            self.assertTrue(pack.get("name_en"))
            self.assertTrue(pack.get("name_fr"))
            self.assertTrue(pack.get("central_bank"))
            self.assertGreater(float(pack.get("corporate_tax_rate_pct", 0)), 0.0)

        for cc in SADC_PLUS_5:
            self.assertIn(cc, SADC_COUNTRY_SECTOR_CATALOG, f"Matriz sectorial em falta: {cc}")

        meta = build_sadc_metadata_payload()
        sn_cls = classify_country_sector("SN", "agriculture")
        self.assertTrue(sn_cls.get("advisory_summary_fr"))
        self.assertTrue(meta["classification_tags"][0].get("label_fr"))

    def test_official_language_autodetect_pt_en_fr(self):
        for cc in ("AO", "MZ", "CV"):
            self.assertEqual(get_country_official_language(cc), "pt")
        for cc in ("SN", "CD", "CM", "CI", "GA", "MG", "KM", "MA"):
            self.assertEqual(get_country_official_language(cc), "fr")
        for cc in ("ZA", "NG", "KE", "RW", "EG", "BW", "NA", "ZM", "TZ"):
            self.assertEqual(get_country_official_language(cc), "en")

    def test_trilingual_enums_and_regional_bank_rates(self):
        for c in Country:
            self.assertTrue(c.label("pt"))
            self.assertTrue(c.label("en"))
            self.assertTrue(c.label("fr"))
        for s in ProjectSector:
            self.assertTrue(s.label("pt"))
            self.assertTrue(s.label("en"))
            self.assertTrue(s.label("fr"))
        for st in ProjectStatus:
            self.assertTrue(st.label("fr"))
        for ft in FinancingType:
            self.assertTrue(ft.label("fr"))
        for pt_enum in PromoterType:
            self.assertTrue(pt_enum.label("fr"))
        for rt in ReportTemplate:
            self.assertTrue(rt.label("fr"))
        for rtype in ReportType:
            self.assertTrue(rtype.label("fr"))

        self.assertTrue(len(COVER_MODELS) >= 1)
        self.assertTrue(COVER_MODELS[0].get("label_fr"))
        self.assertTrue(len(DIVIDER_PRESETS) >= 1)
        self.assertTrue(DIVIDER_PRESETS[0].get("label_fr"))

        scraper = AngolanBankRateScraper()
        for bank_code in ("fnb_za", "boi_ng", "kcb", "brd_rw", "nbe_eg", "boad", "cbao_sn"):
            self.assertTrue(FinancingBank.is_valid(bank_code), f"Banco inválido: {bank_code}")
            res = scraper.get_discount_rate(bank_code=bank_code)
            self.assertIsNotNone(res.rate_percent)
            self.assertGreater(float(res.rate_percent), 0.0)

    def test_french_report_schema_pdf_academic_aeo_and_emails(self):
        self.assertEqual(normalize_report_lang("fr-FR"), "fr")
        self.assertEqual(trilingue("fr", "PT", "EN", "FR"), "FR")
        self.assertIn("1 000,00 USD", ReportDataAggregator.format_money(1000.0, "USD", "fr"))

        schema = GenerateReportSchema().load({"report_type": ReportType.values()[0], "language": ReportLanguage.FR.value})
        self.assertEqual(schema["language"], "fr")

        for pref_ccy in ("AOA", "USD", "EUR", "ZAR", "XOF", "NGN", "KES", "RWF", "EGP"):
            loaded_pref = UpdateUserPreferencesSchema().load({"preferred_currency": pref_ccy})
            self.assertEqual(loaded_pref["preferred_currency"], pref_ccy)

        bundle, _, _, _ = _build_bundle(currency="XOF")
        bundle.project.country = "SN"
        bundle.report_language = "fr"
        bundle.report_currency = "XOF"

        intl_pdf = InternationalReportPdf(
            bundle,
            verification_url="https://viabiliza-africa.com/verify/fr-test",
            qr_image_b64=None,
            template_style="pareto_editorial",
        ).build()
        intl_reader = PdfReader(io.BytesIO(intl_pdf))
        self.assertGreaterEqual(len(intl_reader.pages), 2)
        intl_text = " ".join((p.extract_text() or "") for p in intl_reader.pages)
        self.assertIn("Sénégal", intl_text)

        acad_pdf = AcademicReportPdf(
            bundle,
            verification_url="https://viabiliza-africa.com/verify/fr-acad",
            qr_image_b64=None,
            template_style="classic",
            include_teacher_guide=True,
        ).build()
        acad_reader = PdfReader(io.BytesIO(acad_pdf))
        self.assertGreaterEqual(len(acad_reader.pages), 2)

        sn_country = next(c for c in get_seed_aeo_countries() if c["country_code"] == "SN")
        aeo_pdf = generate_aeo_outlook_pdf(
            country=sn_country,
            alerts=[],
            sector_opportunities=[],
            language="fr",
        )
        aeo_text = " ".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(aeo_pdf)).pages)
        self.assertIn("Perspectives", aeo_text)

        otp_txt, otp_html = render_signup_otp_email(
            full_name="Amina Diallo",
            otp_code="123456",
            expires_minutes=15,
            lang="fr",
        )
        self.assertIn("Bonjour", otp_txt)
        self.assertIn("Code", otp_html)

        rst_txt, rst_html = render_password_reset_email(
            full_name="Amina Diallo",
            reset_url="https://viabiliza-africa.com/reset?t=abc",
            expires_hours=24,
            lang="fr",
        )
        self.assertIn("Bonjour", rst_txt)
        self.assertIn("Récupération", rst_html)


if __name__ == "__main__":
    unittest.main()
