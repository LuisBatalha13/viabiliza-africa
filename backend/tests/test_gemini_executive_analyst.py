"""Testes unitários da camada 'Python Calcula + Gemini Interpreta' e limpeza VFTA-DQ-001."""

from __future__ import annotations

import json
import os
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from app.application.services.project_narrative_synthesis_service import ProjectNarrativeSynthesisService
from app.infrastructure.ai.gemini_executive_analyst import (
    _INSIGHT_CACHE,
    generate_executive_interpretation,
)


class TestGeminiExecutiveAnalyst(unittest.TestCase):
    def setUp(self) -> None:
        _INSIGHT_CACHE.clear()

    def test_returns_none_cleanly_when_api_key_missing(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            res = generate_executive_interpretation({"project_name": "Fábrica Huambo", "vpl": 150000000})
            self.assertIsNone(res)

    @patch("app.infrastructure.ai.gemini_executive_analyst.requests.post")
    def test_parses_structured_json_and_caches_by_sha256(self, mock_post: MagicMock) -> None:
        ai_payload = {
            "executive_opinion": "A TIR de 26,4% supera o WACC de 14,5%, porém o DSCR mínimo de 1,18x no Ano 2 exige carência de 18 meses.",
            "market_thesis": "A unidade de sumos naturais no Huambo substitui importações em divisas no corredor Centro-Sul.",
            "bankability_recommendations": [
                "Estruturar 18 meses de carência junto do BDA.",
                "Reforçar capital próprio em 10% para elevar o DSCR acima de 1,35x.",
            ],
            "swot": {
                "strengths": ["Proximidade à matéria-prima agrícola no Huambo"],
                "weaknesses": ["Dependência de embalagens importadas"],
                "opportunities": ["Incentivos PRODESI / AIPEX"],
                "threats": ["Volatilidade cambial AOA/USD"],
            },
            "risks": [
                {
                    "code": "fx_packaging",
                    "title": "Risco cambial nas embalagens",
                    "severity": "alta",
                    "mitigation": "Contratos semestrais com fornecedor regional SADC.",
                }
            ],
        }
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": json.dumps(ai_payload)}]}}]
        }
        mock_post.return_value = mock_resp

        facts = {"project_name": "Sumos do Planalto", "tir_pct": 26.4, "wacc_pct": 14.5, "dscr_min": 1.18}
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True):
            first = generate_executive_interpretation(facts, locale="pt")
            self.assertIsNotNone(first)
            assert first is not None
            self.assertEqual(first["engine"], "python_deterministic+gemini")
            self.assertIn("26,4%", first["executive_opinion"])
            self.assertEqual(len(first["bankability_recommendations"]), 2)

            second = generate_executive_interpretation(facts, locale="pt")
            self.assertEqual(second, first)
            self.assertEqual(mock_post.call_count, 1)

    def test_narrative_synthesis_has_zero_fabricated_static_fallbacks(self) -> None:
        """VFTA-DQ-001: campos ausentes nunca podem ser preenchidos com 24.5%, 2.8 anos, 32.0% ou 14.50%."""
        svc = ProjectNarrativeSynthesisService()
        proj = SimpleNamespace(
            name="Unidade Teste",
            company_name="Empresa Teste Lda",
            sector="industria_transformadora",
            company_province="Huambo",
            company_municipality="Huambo",
            project_horizon_years=5,
            currency="AOA",
            investment_amount=0,
            discount_rate=None,
        )
        with patch.dict(os.environ, {}, clear=True):
            tokens = svc.synthesize_narrative_bundle(proj, indicators_summary={})
        self.assertEqual(tokens["[TIR]"], "N/D")
        self.assertEqual(tokens["[Payback]"], "N/D")
        self.assertEqual(tokens["[ROI]"], "N/D")
        self.assertEqual(tokens["[WACC]"], "N/D")
        self.assertEqual(tokens["[EBITDA]"], "N/D")
        self.assertEqual(tokens["[CAC]"], "N/D")


if __name__ == "__main__":
    unittest.main()
