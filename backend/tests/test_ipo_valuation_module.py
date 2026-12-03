"""Testes abrangentes do módulo autónomo ViabilizA+ IPO & Corporate Valuation."""

from __future__ import annotations

from datetime import datetime, timezone
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4
import zipfile

from openpyxl import load_workbook
from pypdf import PdfReader

from app.application.services.fx_service import convert_amount, fx_rate
from app.application.services.ipo_entitlement import IpoEntitlementService
from app.application.services.subscription_service import SubscriptionService
from app.domain.catalog.academic_didactic import _COUNTRY_CAPM_DEFAULTS
from app.domain.catalog.ipo_checklists import (
    AFRICAN_EXCHANGES,
    build_default_checklist_state,
    get_exchange_checklist_items,
)
from app.domain.catalog.plan_commercial_pricing import ONLINE_CHECKOUT_PLAN_CODES, PLAN_AOA_PRICING
from app.domain.catalog.subscription_plan_catalog import SUBSCRIPTION_PLAN_CATALOG
from app.domain.entities.ipo_mandate import IpoMandate
from app.domain.enums.country import Country
from app.domain.enums.currency import Currency
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError
from app.infrastructure.docx.ipo_docx_generator import IpoDocxGenerator
from app.infrastructure.excel.ipo_excel_exporter import IpoExcelExporter
from app.infrastructure.financial.ipo_valuation_engine import compute_ipo_valuation
from app.infrastructure.pdf.ipo_reports import IPO_DOC_TYPES, IpoReportPdfGenerator
from app.infrastructure.pptx.ipo_pitch_deck_generator import IpoPitchDeckGenerator


class _StubSubRepo:
    def __init__(self, plan_code: str, active_sub: bool = True):
        self._plans = {
            p["code"]: SimpleNamespace(
                id=uuid4(),
                code=p["code"],
                name=p["name"],
                features=p["features"],
                is_active=True,
                max_projects=p.get("max_projects"),
                max_users=p.get("max_users"),
                max_monte_carlo_iterations=p.get("max_monte_carlo_iterations", 10000),
            )
            for p in SUBSCRIPTION_PLAN_CATALOG
        }
        self._plan_code = plan_code
        self._active_sub = active_sub

    def find_active_subscription(self, user_id):
        if not self._active_sub:
            return None
        return SimpleNamespace(plan_id=self._plans[self._plan_code].id)

    def find_plan_by_id(self, plan_id):
        for p in self._plans.values():
            if p.id == plan_id:
                return p
        return None

    def find_plan_by_code(self, code: str):
        return self._plans.get(code)


class TestIpoValuationModule(unittest.TestCase):
    def test_african_exchanges_and_cabo_verde_cve_coverage(self):
        self.assertTrue(Country.is_valid("CV"))
        self.assertTrue(Currency.is_valid("CVE"))
        self.assertGreater(fx_rate("USD", "CVE"), 0.0)
        self.assertGreater(convert_amount(1000, "CVE", "USD"), 0.0)
        for cc in ("CV", "MA", "EG", "AO", "ZA", "NG", "MZ"):
            self.assertIn(cc, _COUNTRY_CAPM_DEFAULTS)

        for ex_code in ("BODIVA", "JSE", "NGX", "EGX", "CSE", "BVM", "BVC"):
            self.assertIn(ex_code, AFRICAN_EXCHANGES)
            items = get_exchange_checklist_items(ex_code)
            self.assertGreaterEqual(len(items), 20)

    def test_ipo_standalone_entitlement_and_pricing_catalog(self):
        self.assertIn("ipo_advisory", PLAN_AOA_PRICING)
        self.assertIn("ipo_advisory", ONLINE_CHECKOUT_PLAN_CODES)

        starter_repo = _StubSubRepo("starter", active_sub=True)
        starter_ent = IpoEntitlementService(starter_repo, SubscriptionService(starter_repo))
        analyst_user = SimpleNamespace(id=uuid4(), role=UserRole.FINANCIAL)
        self.assertFalse(starter_ent.has_ipo_access(analyst_user))
        with self.assertRaises(ValidationError):
            starter_ent.ensure_can_access_ipo(analyst_user)

        ipo_repo = _StubSubRepo("ipo_advisory", active_sub=True)
        ipo_ent = IpoEntitlementService(ipo_repo, SubscriptionService(ipo_repo))
        self.assertTrue(ipo_ent.has_ipo_access(analyst_user))
        ipo_ent.ensure_can_access_ipo(analyst_user)

        admin_user = SimpleNamespace(id=uuid4(), role=UserRole.ADMIN)
        self.assertTrue(starter_ent.has_ipo_access(admin_user))

    def test_ipo_4_methods_fintech_and_exports_excel_pdf_docx_pptx(self):
        chk = build_default_checklist_state("BODIVA")
        for i, k in enumerate(chk):
            if i < 12:
                chk[k] = "done"

        val = compute_ipo_valuation(
            company_name="PayFast Angola S.A.",
            exchange_code="BODIVA",
            country="AO",
            currency="AOA",
            sector="technology",
            is_fintech=True,
            historical_financials=[],
            valuation_inputs={
                "drivers": {"base_revenue": 250_000_000, "revenue_growth_pct": 22.0},
                "fintech": {"mau": 180_000, "dau": 65_000, "arpu_monthly": 2200, "cac": 5500, "churn_rate_monthly_pct": 2.0},
            },
            readiness_checklist=chk,
        )
        self.assertEqual(val["historical"]["years_count"], 3)
        self.assertGreater(val["dcf"]["equity_value_dcf"], 0.0)
        self.assertGreater(val["multiples"]["implied_equity_pe"], 0.0)
        self.assertGreater(val["nav"]["net_asset_value"], 0.0)
        self.assertGreater(val["sotp"]["sotp_equity_value"], 0.0)
        self.assertEqual(len(val["football_field"]), 6)
        self.assertGreater(val["ipo_offer"]["share_price_mid"], 0.0)
        self.assertGreater(val["fintech"]["ltv_cac_ratio"], 3.0)
        self.assertGreater(val["readiness"]["score_pct"], 25.0)

        mandate = IpoMandate(
            id=uuid4(),
            owner_id=uuid4(),
            company_name="PayFast Angola S.A.",
            exchange_code="BODIVA",
            country="AO",
            currency="AOA",
            sector="technology",
            is_fintech=True,
            auditor_name="PwC Angola",
            legal_advisor="FBL Advogados",
            lead_coordinator="BODIVA Lead Arranger",
            historical_financials=val["historical"]["years"],
            valuation_inputs={},
            readiness_checklist=chk,
            last_valuation_result=val,
            last_calculated_at=datetime.now(timezone.utc),
        )

        # 1. Excel 9 exact tabs + dynamic formulas
        xlsx_bytes = IpoExcelExporter().export(mandate, val, language="pt")
        wb = load_workbook(io.BytesIO(xlsx_bytes), data_only=False)
        expected_tabs = [
            "1 - Premissas",
            "2 - Drivers Operacionais",
            "3 - Demonstração de Resultados",
            "4 - Balanço",
            "5 - Fluxo de Caixa",
            "6 - DCF",
            "7 - Múltiplos",
            "8 - Sensibilidade",
            "9 - IPO",
        ]
        self.assertEqual(wb.sheetnames, expected_tabs)
        self.assertTrue(str(wb["1 - Premissas"]["B18"].value).startswith("="))
        self.assertTrue(str(wb["9 - IPO"]["B6"].value) == "=SUM(B13:B17)")

        # 2. PDF + DOCX across all 5 deliverable types
        pdf_gen = IpoReportPdfGenerator()
        docx_gen = IpoDocxGenerator()
        for doc_type in IPO_DOC_TYPES:
            pdf_raw = pdf_gen.generate(mandate, val, doc_type=doc_type, language="pt")
            self.assertTrue(pdf_raw.startswith(b"%PDF"))
            reader = PdfReader(io.BytesIO(pdf_raw))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
            self.assertIn("PayFast", text)
            if doc_type == "ipo_prospectus":
                self.assertIn("Capítulo 14", text)
            if doc_type == "valuation_10ch":
                self.assertIn("Capítulo 10", text)

            docx_raw = docx_gen.generate(mandate, val, doc_type=doc_type, language="pt")
            with zipfile.ZipFile(io.BytesIO(docx_raw)) as zf:
                self.assertIn("word/document.xml", zf.namelist())

        # 3. PPTX Investor Roadshow Pitch Deck
        pptx_raw = IpoPitchDeckGenerator().generate(mandate, val, language="pt")
        with zipfile.ZipFile(io.BytesIO(pptx_raw)) as zf:
            self.assertIn("ppt/presentation.xml", zf.namelist())
