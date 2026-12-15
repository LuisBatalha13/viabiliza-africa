"""Regressão Onda 2 — Localização HTTP PT/EN/FR, Erros de API, Sovereign PDF e Academia FR."""

from __future__ import annotations

import html
import io
import os
import unittest
import zipfile

from flask import Flask
from marshmallow import ValidationError as MarshmallowValidationError

os.environ.setdefault("ALLOW_DEV_MOCKS", "true")
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-at-least-32-chars")

from app.domain.catalog.academia_manual import get_academia_manual  # noqa: E402
from app.domain.exceptions.domain_exceptions import (  # noqa: E402
    AuthenticationError,
    EntityNotFoundError,
)
from app.infrastructure.docx.academia_manual_docx import generate_academia_manual_docx  # noqa: E402
from app.infrastructure.pdf.academia_manual_pdf import generate_academia_manual_pdf  # noqa: E402
from app.infrastructure.pdf.sovereign_compare_pdf import generate_sovereign_compare_pdf  # noqa: E402
from app.presentation.api.error_handlers import register_error_handlers  # noqa: E402
from app.presentation.api.i18n_http import (  # noqa: E402
    get_request_lang,
    http_msg,
    localize_api_error_message,
)


class Wave2I18nHardeningTests(unittest.TestCase):
    def setUp(self) -> None:
        self.app = Flask(__name__)
        register_error_handlers(self.app)

        @self.app.get("/test/auth-err")
        def _auth_err():
            raise AuthenticationError("Credenciais inválidas")

        @self.app.get("/test/not-found")
        def _nf_err():
            raise EntityNotFoundError("Projeto", "p-123")

        @self.app.get("/test/marshmallow")
        def _mv_err():
            raise MarshmallowValidationError({"email": ["Invalid"]})

        self.client = self.app.test_client()

    def test_accept_language_and_query_resolution(self) -> None:
        with self.app.test_request_context("/api/v1/projects", headers={"Accept-Language": "en-US,en;q=0.9"}):
            self.assertEqual(get_request_lang(), "en")
        with self.app.test_request_context("/api/v1/projects", headers={"Accept-Language": "fr-FR,fr;q=0.9"}):
            self.assertEqual(get_request_lang(), "fr")
        with self.app.test_request_context("/api/v1/projects?lang=fr", headers={"Accept-Language": "en"}):
            self.assertEqual(get_request_lang(), "fr")
        with self.app.test_request_context("/api/v1/projects"):
            self.assertEqual(get_request_lang(), "pt")

    def test_http_msg_and_error_handlers_trilingual(self) -> None:
        self.assertEqual(http_msg("not_found", "en"), "Resource not found")
        self.assertEqual(http_msg("not_found", "fr"), "Ressource introuvable")
        self.assertEqual(localize_api_error_message("Credenciais inválidas", "en"), "Invalid credentials")
        self.assertEqual(localize_api_error_message("Projeto não encontrado", "fr"), "Projeto introuvable")

        r_en = self.client.get("/test/auth-err", headers={"Accept-Language": "en"})
        self.assertEqual(r_en.status_code, 401)
        self.assertEqual(r_en.get_json()["error"]["message"], "Invalid credentials")

        r_fr = self.client.get("/test/auth-err", headers={"Accept-Language": "fr"})
        self.assertEqual(r_fr.status_code, 401)
        self.assertEqual(r_fr.get_json()["error"]["message"], "Identifiants invalides")

        r_nf_en = self.client.get("/test/not-found", headers={"Accept-Language": "en"})
        self.assertEqual(r_nf_en.status_code, 404)
        self.assertEqual(r_nf_en.get_json()["error"]["message"], "Projeto not found: p-123")

        r_nf_fr = self.client.get("/test/not-found", headers={"Accept-Language": "fr"})
        self.assertEqual(r_nf_fr.status_code, 404)
        self.assertEqual(r_nf_fr.get_json()["error"]["message"], "Projeto introuvable : p-123")

        r_val_fr = self.client.get("/test/marshmallow", headers={"Accept-Language": "fr"})
        self.assertEqual(r_val_fr.status_code, 400)
        self.assertEqual(r_val_fr.get_json()["error"]["message"], "Données invalides")

        r_404_en = self.client.get("/does-not-exist", headers={"Accept-Language": "en"})
        self.assertEqual(r_404_en.status_code, 404)
        self.assertEqual(r_404_en.get_json()["error"]["message"], "Resource not found")

    def test_sovereign_compare_pdf_localized_filenames_and_bytes(self) -> None:
        sample = {
            "benchmark_code": "AO-OTNR-5Y",
            "benchmark_yield_pct": 18.25,
            "aoa_inflation_assumption_pct": 18.5,
            "summary": {"count": 1, "avg_yield_pct": 18.25, "avg_duration_years": 3.4},
            "items": [
                {
                    "instrument_code": "AO-OTNR-5Y",
                    "currency": "AOA",
                    "maturity_years": 5.0,
                    "coupon_pct": 17.5,
                    "yield_pct": 18.25,
                    "real_yield_pct": -0.21,
                    "modified_duration": 3.4,
                    "indicative_price_par100": 98.4,
                    "spread_vs_base_bps": 0,
                }
            ],
        }
        pdf_pt, fname_pt = generate_sovereign_compare_pdf(sample, language="pt")
        pdf_en, fname_en = generate_sovereign_compare_pdf(sample, language="en")
        pdf_fr, fname_fr = generate_sovereign_compare_pdf(sample, language="fr")
        self.assertTrue(pdf_pt.startswith(b"%PDF"))
        self.assertTrue(pdf_en.startswith(b"%PDF"))
        self.assertTrue(pdf_fr.startswith(b"%PDF"))
        self.assertIn("Comparacao_Soberana", fname_pt)
        self.assertIn("Sovereign_Comparison", fname_en)
        self.assertIn("Comparaison_Souveraine", fname_fr)

    def test_academia_manual_native_fr_pdf_and_docx(self) -> None:
        fr_manual = get_academia_manual("fr")
        self.assertEqual(fr_manual["language"], "fr")
        fr_title = fr_manual["chapters"][0]["title"]

        pdf_fr = generate_academia_manual_pdf(language="fr")
        self.assertTrue(pdf_fr.startswith(b"%PDF"))
        self.assertGreater(len(pdf_fr), 10_000)

        docx_fr = generate_academia_manual_docx(language="fr")
        self.assertTrue(docx_fr.startswith(b"PK"))
        with zipfile.ZipFile(io.BytesIO(docx_fr), "r") as zf:
            xml_text = html.unescape(zf.read("word/document.xml").decode("utf-8", errors="ignore"))
            self.assertIn(fr_title, xml_text)


if __name__ == "__main__":
    unittest.main()
