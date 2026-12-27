"""Testes unitários dos Sprints F1 (Temporalidade UNIDO COMFAR) & F2 (Portal Comercial DaaS)."""

from __future__ import annotations

import os
import unittest

from app.domain.financial.comfar_periodicity_engine import (
    build_comfar_periodic_excel,
    compute_comfar_periodic_schedule,
)
from app.presentation.api.v1.daas_routes import DAAS_PLANS, generate_daas_api_key, hash_daas_key


class TestComfarPeriodicityAndDaas(unittest.TestCase):
    def test_comfar_monthly_quarterly_and_hybrid_idc_equivalence(self):
        # 1. Mensal com sazonalidade agrícola (60 meses + T0 = 61 períodos)
        m = compute_comfar_periodic_schedule(
            project_name="Moagem Huambo",
            currency="USD",
            periodicity="monthly",
            horizon_years=5,
            initial_investment=1_500_000,
            annual_revenue_year1=1_800_000,
            annual_opex_year1=1_150_000,
            discount_rate_pct=14.0,
            debt_ratio_pct=40.0,
            seasonality_profile="agro_harvest",
        )
        self.assertEqual(m["periods_per_year"], 12)
        self.assertEqual(m["summary"]["total_periods"], 61)
        self.assertIsNotNone(m["summary"]["tir_annualized_pct"])
        self.assertIsNotNone(m["summary"]["dscr_min_periodic"])
        self.assertAlmostEqual(m["summary"]["wacc_periodic_equiv_pct"], ((1.14 ** (1 / 12)) - 1) * 100, places=3)

        # 2. Híbrido COMFAR com 6 meses de obra + IDC capitalizado (IAS 23)
        h = compute_comfar_periodic_schedule(
            project_name="Moagem Huambo",
            currency="USD",
            periodicity="hybrid_comfar",
            horizon_years=5,
            initial_investment=1_500_000,
            annual_revenue_year1=1_800_000,
            annual_opex_year1=1_150_000,
            construction_months=6,
            capitalize_idc=True,
        )
        self.assertEqual(h["construction_months"], 6)
        self.assertGreater(h["summary"]["total_idc_capitalized"], 0)
        self.assertEqual(h["summary"]["total_periods"], 6 + 5)

        # 3. Exportação Excel COMFAR com fórmulas vivas
        xlsx = build_comfar_periodic_excel(m)
        self.assertGreater(len(xlsx), 3000)

    def test_daas_api_key_hashing_plans_and_sql_084_rls(self):
        raw, prefix, khash = generate_daas_api_key()
        self.assertTrue(raw.startswith("va_live_"))
        self.assertEqual(prefix, raw[:14])
        self.assertEqual(khash, hash_daas_key(raw))
        self.assertEqual(len(khash), 64)
        self.assertEqual(len(DAAS_PLANS), 4)

        mig_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "migrations",
            "supabase",
            "084_daas_api_portal.sql",
        )
        with open(mig_path, encoding="utf-8") as fh:
            sql = fh.read()
        self.assertIn("daas_api_keys", sql)
        self.assertIn("daas_usage_logs", sql)
        self.assertEqual(sql.count("ENABLE ROW LEVEL SECURITY"), 2)
        self.assertEqual(sql.count("REVOKE ALL ON TABLE"), 2)


if __name__ == "__main__":
    unittest.main()
