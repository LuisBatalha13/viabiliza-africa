"""Testes dos Modelos de Capa (Standard vs Premium), Páginas Intercalares I–IV e Língua Oficial do País."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4

from marshmallow import ValidationError as MarshmallowValidationError
from pypdf import PdfReader

from app.application.services.subscription_service import SubscriptionService
from app.domain.catalog.country_packs import get_country_official_language, get_country_pack
from app.domain.catalog.plan_feature_matrix import commercial_feature_overrides
from app.domain.catalog.report_cover_catalog import (
    COVER_MODELS,
    DIVIDER_PRESETS,
    get_cover_model,
    get_divider_preset,
    is_valid_cover_model,
    is_valid_divider_preset,
    list_premium_cover_ids,
    list_premium_divider_ids,
)
from app.domain.entities.admin_config import SubscriptionPlan, UserSubscription
from app.domain.entities.user import User
from app.domain.enums.subscription_status import SubscriptionStatus
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError as DomainValidationError
from app.infrastructure.pdf.bda_report import BdaReportPdf
from app.infrastructure.pdf.international_report import InternationalReportPdf
from app.infrastructure.pdf.sector_photos import (
    _load_full_bleed_cover_backdrop_bytes,
    resolve_part_divider_photo_source,
)
from app.presentation.schemas.report_schemas import GenerateReportSchema, ReportBrandingSchema
from tests.test_phase2_excel_pdf_ssot import _build_bundle


class _FakeSubRepo:
    def __init__(self, plan_code: str) -> None:
        self._plan_code = plan_code
        now = datetime.now(UTC)
        self._plan = SubscriptionPlan(
            id=uuid4(),
            code=plan_code,
            name=plan_code.title(),
            description=None,
            price_monthly=Decimal("0"),
            price_yearly=Decimal("0"),
            currency="AOA",
            max_projects=10,
            max_users=5,
            max_monte_carlo_iterations=5000,
            features=commercial_feature_overrides(plan_code),
            is_active=True,
            display_order=1,
            created_at=now,
            updated_at=now,
        )

    def find_active_subscription(self, user_id):
        now = datetime.now(UTC)
        return UserSubscription(
            id=uuid4(),
            user_id=user_id,
            plan_id=self._plan.id,
            status=SubscriptionStatus.ACTIVE,
            starts_at=now,
            ends_at=None,
            created_by=None,
            created_at=now,
            updated_at=now,
        )

    def find_plan_by_id(self, plan_id):
        return self._plan

    def find_plan_by_code(self, code):
        return self._plan


class TestCoverModelsAndDividerPresets(unittest.TestCase):
    def test_catalog_contains_standard_and_premium_tiers(self):
        self.assertEqual(len(COVER_MODELS), 6)
        standard_covers = [c["id"] for c in COVER_MODELS if c["tier"] == "standard"]
        premium_covers = list_premium_cover_ids()
        self.assertEqual(
            standard_covers,
            ["sector_flag_white", "navy_duotone_editorial", "geometric_diagonal"],
        )
        self.assertEqual(
            premium_covers,
            {"candlestick_flag_premium", "sovereign_heritage_premium", "sovereign_map_executive_premium"},
        )

        self.assertEqual(len(DIVIDER_PRESETS), 8)
        premium_divs = list_premium_divider_ids()
        self.assertEqual(
            premium_divs,
            {"njinga_dark_navy", "lobito_corridor", "sona_heritage_gold"},
        )
        self.assertTrue(is_valid_cover_model("candlestick_flag_premium"))
        self.assertFalse(is_valid_cover_model("inexistente"))
        self.assertTrue(is_valid_divider_preset("sona_heritage_gold"))
        self.assertFalse(is_valid_divider_preset("inexistente"))
        self.assertEqual(get_cover_model("unknown")["id"], "sector_flag_white")

    def test_country_official_language_resolution(self):
        for code in ("AO", "MZ", "CV", "ST", "GW"):
            self.assertEqual(get_country_official_language(code), "pt", f"Expected pt for {code}")
            self.assertEqual(get_country_pack(code)["official_language"], "pt")

        for code in ("BW", "ZA", "NA", "ZM", "ZW", "RW", "KE", "NG"):
            self.assertEqual(get_country_official_language(code), "en", f"Expected en for {code}")
            self.assertEqual(get_country_pack(code)["official_language"], "en")

    def test_all_five_cover_models_and_african_countries_render_valid_pdfs(self):
        verify_url = "https://viabiliza-africa.com/verify/cover-test"
        # Testa todos os 5 modelos de capa em Português (AO) e Inglês (BW, KE, ZA)
        matrix = [
            ("AO", "pt", "AOA", "sector_flag_white", "ESTUDOS DE VIABILIDADE · ANGOLA"),
            ("AO", "pt", "AOA", "navy_duotone_editorial", "RELATÓRIO DE VIABILIDADE — ANGOLA"),
            ("AO", "pt", "AOA", "geometric_diagonal", "ESTUDO DE VIABILIDADE DE INVESTIMENTO"),
            ("AO", "pt", "AOA", "candlestick_flag_premium", "RELATÓRIO DE VIABILIDADE — ANGOLA"),
            ("AO", "pt", "AOA", "sovereign_map_executive_premium", "RELATÓRIO DE VIABILIDADE — ANGOLA"),
            ("SN", "fr", "XOF", "sovereign_map_executive_premium", "RAPPORT DE FAISABILITÉ — SÉNÉGAL"),
            ("BW", "en", "BWP", "sovereign_heritage_premium", "FEASIBILITY REPORT — BOTSWANA"),
            ("KE", "en", "KES", "sovereign_heritage_premium", "FEASIBILITY REPORT"),
            ("ZA", "en", "ZAR", "geometric_diagonal", "INVESTMENT FEASIBILITY STUDY"),
        ]
        for country, lang, currency, cover_model, expected_token in matrix:
            bundle, _, _, _ = _build_bundle(currency=currency)
            bundle.project.country = country
            bundle.report_language = lang
            bundle.cover_model = cover_model

            pdf_bytes = InternationalReportPdf(
                bundle,
                verification_url=verify_url,
                qr_image_b64=None,
                template_style="classic",
            ).build()
            self.assertTrue(pdf_bytes.startswith(b"%PDF"), f"Invalid PDF for {country}/{cover_model}")
            reader = PdfReader(io.BytesIO(pdf_bytes))
            self.assertGreaterEqual(len(reader.pages), 2)
            page1_txt = (reader.pages[0].extract_text() or "").upper()
            self.assertIn(expected_token, page1_txt)

        # Garante também que BdaReportPdf suporta cover_model Premium com bandeira de país africano
        bundle_zm, _, _, _ = _build_bundle(currency="ZMW")
        bundle_zm.project.country = "ZM"
        bundle_zm.report_language = "en"
        bundle_zm.cover_model = "sovereign_heritage_premium"
        bda_bytes = BdaReportPdf(
            bundle_zm,
            verification_url=verify_url,
            qr_image_b64=None,
            template_style="modern",
        ).build()
        self.assertTrue(bda_bytes.startswith(b"%PDF"))

    def test_full_bleed_backdrop_generation_across_selected_countries(self):
        for country in ("AO", "BW", "ZA", "NA", "ZM", "MZ", "ZW", "RW", "KE", "NG"):
            for model in ("navy_duotone_editorial", "candlestick_flag_premium", "sovereign_heritage_premium"):
                raw = _load_full_bleed_cover_backdrop_bytes(country, model)
                self.assertGreater(len(raw), 5_000, f"Empty backdrop for {country}/{model}")

    def test_divider_presets_resolve_and_apply_dark_surface(self):
        branding = {
            "divider_i_preset": "africa_skyline",
            "divider_ii_preset": "njinga_dark_navy",
            "divider_iii_preset": "serra_da_leba",
            "divider_iv_preset": "sona_heritage_gold",
        }
        p1 = resolve_part_divider_photo_source("I", branding=branding)
        self.assertIsNotNone(p1)
        self.assertTrue(p1.exists())
        self.assertIsNone(get_divider_preset("africa_skyline")["dark_bg"])

        p2 = resolve_part_divider_photo_source("II", branding=branding)
        self.assertIsNotNone(p2)
        self.assertTrue(p2.exists())
        self.assertEqual(get_divider_preset("njinga_dark_navy")["dark_bg"], "#003E5F")

        p3 = resolve_part_divider_photo_source("III", branding=branding)
        self.assertIsNotNone(p3)
        self.assertTrue(p3.exists())
        self.assertIsNone(get_divider_preset("serra_da_leba")["dark_bg"])

        p4 = resolve_part_divider_photo_source("IV", branding=branding)
        self.assertIsNotNone(p4)
        self.assertTrue(p4.exists())
        self.assertEqual(get_divider_preset("sona_heritage_gold")["dark_bg"], "#0F172A")
        self.assertEqual(get_divider_preset("sona_heritage_gold")["tier"], "premium")

    def test_subscription_gating_for_premium_covers(self):
        now = datetime.now(UTC)
        regular_user = User(
            id=uuid4(),
            email="analista@empresa.ao",
            full_name="Analista",
            role=UserRole.USER,
            password_hash="x",
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        admin_user = User(
            id=uuid4(),
            email="admin@viabiliza.africa",
            full_name="Admin",
            role=UserRole.ADMIN,
            password_hash="x",
            is_active=True,
            created_at=now,
            updated_at=now,
        )

        for blocked_plan in ("free", "starter"):
            svc = SubscriptionService(_FakeSubRepo(blocked_plan))
            caps = svc.get_capabilities(regular_user.id)
            self.assertFalse(caps["premium_report_covers"])
            with self.assertRaises(DomainValidationError):
                svc.ensure_premium_report_covers(regular_user, item_label="capa Premium")

            # Admin sempre autorizado mesmo em workspace base
            svc.ensure_premium_report_covers(admin_user, item_label="capa Premium")

        for allowed_plan in ("business", "enterprise", "ipo_advisory", "academia_institutional", "government"):
            svc = SubscriptionService(_FakeSubRepo(allowed_plan))
            caps = svc.get_capabilities(regular_user.id)
            self.assertTrue(caps["premium_report_covers"], f"{allowed_plan} should allow premium covers")
            svc.ensure_premium_report_covers(regular_user, item_label="capa Premium")

    def test_schemas_validate_cover_style_divider_presets_and_auto_language(self):
        loaded = GenerateReportSchema().load(
            {
                "report_type": "international",
                "language": "auto",
                "cover_style": "sovereign_heritage_premium",
                "divider_presets": {
                    "I": "africa_skyline",
                    "II": "njinga_dark_navy",
                    "III": "lobito_corridor",
                    "IV": "esg_nature",
                },
            }
        )
        self.assertEqual(loaded["language"], "auto")
        self.assertEqual(loaded["cover_style"], "sovereign_heritage_premium")
        self.assertEqual(loaded["divider_presets"]["II"], "njinga_dark_navy")

        brand = ReportBrandingSchema().load(
            {
                "cover_style": "candlestick_flag_premium",
                "divider_i_preset": "thinker_angola",
                "divider_ii_preset": "njinga_dark_navy",
                "divider_iii_preset": "serra_da_leba",
                "divider_iv_preset": "sona_heritage_gold",
            }
        )
        self.assertEqual(brand["cover_style"], "candlestick_flag_premium")
        self.assertEqual(brand["divider_iv_preset"], "sona_heritage_gold")

        with self.assertRaises(MarshmallowValidationError):
            GenerateReportSchema().load({"report_type": "international", "cover_style": "capa_invalida"})

        with self.assertRaises(MarshmallowValidationError):
            ReportBrandingSchema().load({"divider_ii_preset": "preset_invalido"})
