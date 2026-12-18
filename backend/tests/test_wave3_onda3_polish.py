"""Testes de regressão da Onda 3 (i18n FR IPO, Cédula BFA/FADA no Balanço e Contracapa, query safety)."""

from __future__ import annotations

import io
import os
import sys
import unittest
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from flask import Flask, g
from pypdf import PdfReader

os.environ.setdefault("ALLOW_DEV_MOCKS", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars")

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.domain.catalog.ipo_checklists import (
    AFRICAN_EXCHANGES,
    BIG_FOUR_DELIVERABLES,
    get_exchange_checklist_items,
)
from app.domain.enums.user_role import UserRole
from app.infrastructure.financial.ipo_valuation_engine import compute_ipo_valuation
from app.infrastructure.pdf.bfa_report import BfaReportPdf
from app.infrastructure.pdf.fada_report import FadaReportPdf
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.report_routes import reports_bp
from tests.test_signatory_compliance_and_reports import _build_fintech_bundle


class Wave3Onda3PolishTests(unittest.TestCase):
    def test_ipo_checklists_have_complete_french_translations(self) -> None:
        for code, ex in AFRICAN_EXCHANGES.items():
            self.assertTrue(ex.get("name_fr"), f"{code} missing name_fr")
            self.assertTrue(ex.get("segments_fr"), f"{code} missing segments_fr")
        for deliv in BIG_FOUR_DELIVERABLES:
            self.assertTrue(deliv.get("label_fr"), f"{deliv['code']} missing label_fr")
        for ex_code in ("BODIVA", "JSE", "NGX", "EGX", "CSE", "BVM", "BVC"):
            items = get_exchange_checklist_items(ex_code)
            self.assertGreater(len(items), 15)
            for it in items:
                self.assertTrue(it.get("label_fr"), f"{ex_code}/{it['code']} missing label_fr")
                self.assertTrue(it.get("group_fr"), f"{ex_code}/{it['code']} missing group_fr")

    def test_ipo_valuation_engine_exposes_fr_and_en_labels(self) -> None:
        res = compute_ipo_valuation(
            company_name="AtlasPay Africa",
            exchange_code="BODIVA",
            country="AO",
            currency="USD",
            sector="fintech",
            is_fintech=True,
            historical_financials=None,
            valuation_inputs=None,
            readiness_checklist={},
        )
        self.assertIn("label_fr", res["dcf"]["scenarios"]["pessimistic"])
        self.assertIn("label_en", res["dcf"]["scenarios"]["optimistic"])
        self.assertTrue(res["readiness"]["recommendation_fr"])

    def test_bfa_and_fada_pdfs_include_balance_sheet_and_back_cover_cedula(self) -> None:
        bundle, _, _, _ = _build_fintech_bundle()
        bundle.project.bankable_dossier = {
            **(bundle.project.bankable_dossier or {}),
            "branding": {
                "signatory_category": "economist",
                "signatory_name": "Dra. Esperança Mateus",
                "signatory_order": "OEA — Ordem dos Economistas de Angola",
                "signatory_license": "2210/OEA-AO",
                "consultancy_name": "ViabilizA+ Advisory",
            },
        }
        bundle.cash_flows = {
            **(bundle.cash_flows or {}),
            "balance_sheet": [
                {
                    "year": 1,
                    "total_assets": 1200000.0,
                    "share_capital": 450000.0,
                    "retained_earnings": 120000.0,
                    "net_income_yr": 130000.0,
                    "debt_long_term": 400000.0,
                    "current_liabilities": 100000.0,
                },
                {
                    "year": 2,
                    "total_assets": 1450000.0,
                    "share_capital": 450000.0,
                    "retained_earnings": 250000.0,
                    "net_income_yr": 200000.0,
                    "debt_long_term": 380000.0,
                    "current_liabilities": 170000.0,
                },
                {
                    "year": 3,
                    "total_assets": 1720000.0,
                    "share_capital": 450000.0,
                    "retained_earnings": 450000.0,
                    "net_income_yr": 260000.0,
                    "debt_long_term": 360000.0,
                    "current_liabilities": 200000.0,
                },
            ],
        }
        url = "https://www.viabiliza-africa.com/verify/report/" + ("e" * 64)
        for cls in (BfaReportPdf, FadaReportPdf):
            raw = cls(bundle, verification_url=url, qr_image_b64=None, template_style="classic").build()
            pages = [p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages]
            full_txt = "\n".join(pages)
            self.assertGreaterEqual(full_txt.count("2210/OEA-AO"), 4, f"{cls.__name__} missing Balanço/Contracapa Cédula")
            self.assertIn("2210/OEA-AO", pages[-1], f"{cls.__name__} back cover missing Cédula")

    def test_list_reports_rejects_non_numeric_limit_with_400(self) -> None:
        app = Flask(__name__)
        register_error_handlers(app)
        reports_bp.container = SimpleNamespace()  # type: ignore[attr-defined]
        app.register_blueprint(reports_bp)

        @app.before_request
        def _inject_user() -> None:
            g.current_user = SimpleNamespace(id=uuid4(), role=UserRole.USER, email="u@viabiliza.ao")

        client = app.test_client()
        r = client.get(f"/api/v1/projects/{uuid4()}/reports?limit=abc")
        self.assertEqual(r.status_code, 400)


if __name__ == "__main__":
    unittest.main()
