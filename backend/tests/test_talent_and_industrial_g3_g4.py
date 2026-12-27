"""Testes unitários dos Sprints G3 & G4:
- SQL 086 RLS estrita + CHECK(opt_in_consent_granted = true) para Lei 22/11
- Catálogo OEM 4 sectores produtivos (China -> Angola/SADC)
- Motor determinístico VCI Landed Cost + Leasing Industrial Tripartido (PMT, incentivo fiscal, salvaguardas SGS/peças/formação)
"""

from pathlib import Path
import unittest

from app.domain.catalog.industrial_oem_catalog import (
    INDUSTRIAL_SECTORS,
    OEM_REFERENCE_CATALOG,
    simulate_tripartite_leasing,
)


class TestTalentAndIndustrialG3G4(unittest.TestCase):
    def test_sql_086_strict_rls_and_mandatory_opt_in_consent(self):
        sql_path = (
            Path(__file__).resolve().parents[1]
            / "migrations"
            / "supabase"
            / "086_talent_pool_and_industrial_bridge.sql"
        )
        self.assertTrue(sql_path.exists())
        sql = sql_path.read_text(encoding="utf-8")
        self.assertIn("CHECK (opt_in_consent_granted = true)", sql)
        for tbl in (
            "public.talent_pool_profiles",
            "public.project_talent_allocations",
            "public.industrial_oem_catalog",
            "public.tripartite_leasing_requests",
        ):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {tbl}", sql)
            self.assertIn(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY", sql)
            self.assertIn(f"REVOKE ALL ON TABLE {tbl} FROM anon, authenticated", sql)

    def test_oem_catalog_covers_all_4_productive_sectors_with_safeguards(self):
        self.assertEqual(len(INDUSTRIAL_SECTORS), 4)
        covered_sectors = {item["sector_code"] for item in OEM_REFERENCE_CATALOG}
        expected_sectors = {s["id"] for s in INDUSTRIAL_SECTORS}
        self.assertEqual(covered_sectors, expected_sectors)
        for item in OEM_REFERENCE_CATALOG:
            self.assertTrue(item["sgs_bv_inspection_included"])
            self.assertTrue(item["spare_parts_24m_included"])
            self.assertTrue(item["local_engineer_training_included"])
            self.assertGreater(item["fob_price_usd"], 0)

    def test_tripartite_leasing_vci_simulation_deterministic_and_incentive_effect(self):
        oem = OEM_REFERENCE_CATALOG[0]
        sim_regular = simulate_tripartite_leasing(
            oem_item=oem,
            destination_country="AO",
            quantity=1,
            financing_partner_type="dfi_bda_afrexim",
            lease_term_months=60,
            down_payment_pct=15.0,
            apply_investment_incentive=False,
        )
        sim_incentive = simulate_tripartite_leasing(
            oem_item=oem,
            destination_country="AO",
            quantity=1,
            financing_partner_type="dfi_bda_afrexim",
            lease_term_months=60,
            down_payment_pct=15.0,
            apply_investment_incentive=True,
        )
        self.assertGreater(
            sim_regular["vci_breakdown"]["vci_landed_cost_total_usd"],
            sim_regular["vci_breakdown"]["cif_total_usd"],
        )
        # Incentivo industrial reduz direitos para 0 e baixa o Landed Cost e a prestação mensal
        self.assertEqual(sim_incentive["vci_breakdown"]["customs_duty_usd"], 0.0)
        self.assertLess(
            sim_incentive["vci_breakdown"]["vci_landed_cost_total_usd"],
            sim_regular["vci_breakdown"]["vci_landed_cost_total_usd"],
        )
        self.assertLess(
            sim_incentive["tripartite_leasing"]["estimated_monthly_lease_usd"],
            sim_regular["tripartite_leasing"]["estimated_monthly_lease_usd"],
        )
        self.assertGreater(sim_incentive["tripartite_leasing"]["estimated_monthly_lease_usd"], 0)


if __name__ == "__main__":
    unittest.main()
