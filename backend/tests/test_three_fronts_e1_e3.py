"""Testes unitários das 3 Frentes Institucionais (E1 Impacto Gov · E2 Previsão 2026-2030 · E3 Privacidade 30 Países)."""

from __future__ import annotations

import os
import unittest

from app.domain.catalog.data_protection_catalog import DATA_PROTECTION_30_COUNTRIES, get_country_data_protection
from app.domain.services.gov_impact_aggregator import compute_government_impact_summary
from app.domain.services.price_forecast_engine import compute_price_series_forecast
from app.infrastructure.pdf.gov_impact_report import build_gov_impact_excel, build_gov_impact_pdf


class TestThreeInstitutionalFronts(unittest.TestCase):
    # ── Frente E1: Impacto Económico & Empregos para Governos (k ≥ 5) ──
    def test_gov_impact_enforces_k5_suppression_and_exports_pdf_xlsx(self):
        projects = []
        # 6 projectos em Luanda (acima de k=5 -> publicado)
        for i in range(6):
            projects.append(
                {
                    "id": f"p-lad-{i}",
                    "country": "AO",
                    "sector": "agroindustry",
                    "status": "approved" if i < 2 else "draft",
                    "currency": "USD",
                    "investment_amount": 1_000_000,
                    "company_province": "Luanda",
                    "bankable_dossier": {"esg": {"jobs_created": 50}},
                }
            )
        # 2 projectos em Cabinda (abaixo de k=5 -> obrigatoriamente suprimido!)
        for i in range(2):
            projects.append(
                {
                    "id": f"p-cab-{i}",
                    "country": "AO",
                    "sector": "tourism",
                    "status": "draft",
                    "currency": "USD",
                    "investment_amount": 500_000,
                    "company_province": "Cabinda",
                    "bankable_dossier": {"esg": {"jobs_created": 20}},
                }
            )

        summary = compute_government_impact_summary(projects, country_filter="AO", k_min=5)
        hl = summary["headline"]
        self.assertEqual(hl["total_projects"], 8)
        self.assertEqual(hl["executing_projects"], 2)
        self.assertEqual(hl["direct_jobs_planned"], 6 * 50 + 2 * 20)
        self.assertEqual(hl["direct_jobs_realized"], 2 * 50)
        self.assertGreater(hl["indirect_jobs_planned"], hl["direct_jobs_planned"])

        prov_names = [r["group"] for r in summary["by_province"]]
        self.assertIn("Luanda", prov_names)
        self.assertNotIn("Cabinda", prov_names)
        self.assertTrue(any(r["k_suppressed"] for r in summary["by_province"]))

        pdf_bytes = build_gov_impact_pdf(summary)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        xlsx_bytes = build_gov_impact_excel(summary)
        self.assertGreater(len(xlsx_bytes), 2000)

    # ── Frente E2: Motor de Previsão de Preços 2026-2030 sem look-ahead ──
    def test_price_forecast_separates_spot_and_generates_p10_p50_p90_with_mape(self):
        historical = [
            {"period_month": f"{yr}-12", "median_price_usd": 100.0 * (1.06 ** (yr - 2018))}
            for yr in range(2018, 2026)
        ]
        res = compute_price_series_forecast(historical, horizon_years=5)
        self.assertEqual(res["status"], "ok")
        self.assertIsNotNone(res["current_spot"])
        self.assertEqual(res["current_spot"]["period_month"], "2025-12")
        self.assertEqual(len(res["historical_series"]), 8)
        self.assertEqual(len(res["forecast_series"]), 5)
        self.assertEqual(res["forecast_series"][0]["year"], 2026)
        self.assertEqual(res["forecast_series"][-1]["year"], 2030)
        self.assertIsNotNone(res["backtest_mape_pct"])
        self.assertLess(res["backtest_mape_pct"], 10.0)
        self.assertIsNotNone(res["bias_pct"])
        self.assertIsNotNone(res["coverage_p10_p90_pct"])
        self.assertGreaterEqual(len(res["vintage_comparison"]), 3)
        for pt in res["forecast_series"]:
            self.assertLessEqual(pt["p10"], pt["p50"])
            self.assertLessEqual(pt["p50"], pt["p90"])
            self.assertEqual(pt["kind"], "STATISTICAL_FORECAST")

    # ── Frente E3: Catálogo 30 Países & SQL 083 RLS ──
    def test_data_protection_catalog_covers_30_countries_and_sql_083_rls(self):
        self.assertEqual(len(DATA_PROTECTION_30_COUNTRIES), 30)
        codes = {c["code"] for c in DATA_PROTECTION_30_COUNTRIES}
        self.assertTrue({"AO", "ZA", "MZ", "NA", "BW", "NG", "KE", "GH", "MA", "EG", "CV"}.issubset(codes))
        ao = get_country_data_protection("AO")
        self.assertIn("22/11", ao["law"])
        self.assertIn("APD", ao["authority"])

        mig_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "migrations",
            "supabase",
            "083_forecasts_privacy_gov_impact.sql",
        )
        with open(mig_path, encoding="utf-8") as fh:
            sql = fh.read()
        self.assertIn("price_forecasts_cache", sql)
        self.assertIn("user_privacy_consents", sql)
        self.assertIn("privacy_dsar_requests", sql)
        self.assertEqual(sql.count("ENABLE ROW LEVEL SECURITY"), 3)
        self.assertEqual(sql.count("REVOKE ALL ON TABLE"), 3)


if __name__ == "__main__":
    unittest.main()
