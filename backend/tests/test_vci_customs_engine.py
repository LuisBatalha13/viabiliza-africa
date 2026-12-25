"""Testes do motor determinístico multi-país Viabiliza Customs Intelligence (VCI-03 / VCI-09 / SQL 080)."""

import os
import unittest

from flask import Flask

from app.domain.customs.customs_engine import (
    calculate_customs_estimate,
    compute_customs_variance,
    get_country_customs_profile,
    list_country_customs_profiles,
)
from app.presentation.api.v1.customs_routes import customs_bp


class TestViabilizaCustomsIntelligence(unittest.TestCase):
    def test_29_country_profiles_and_sacu_union(self):
        profiles = list_country_customs_profiles()
        self.assertGreaterEqual(len(profiles), 29)
        for sacu_cc in ("ZA", "BW", "NA", "SZ", "LS"):
            self.assertEqual(get_country_customs_profile(sacu_cc)["customs_union"], "SACU")
        self.assertEqual(get_country_customs_profile("AO")["authority"], "AGT (Administração Geral Tributária)")

    def test_incoterm_prevents_double_counting_freight_and_insurance(self):
        fob_res = calculate_customs_estimate(
            {
                "destination_country": "AO",
                "export_country": "AE",
                "origin_country": "JP",
                "incoterm": "FOB",
                "quantity": 1,
                "purchase_price_per_unit": 5000,
                "freight": 800,
                "insurance": 100,
                "tariff_rule": {
                    "import_duty_pct": 14,
                    "iec_excise_pct": 5,
                    "vat_pct": 14,
                    "validation_status": "active",
                },
            }
        )
        cif_res = calculate_customs_estimate(
            {
                "destination_country": "AO",
                "export_country": "AE",
                "origin_country": "JP",
                "incoterm": "CIF",
                "quantity": 1,
                "purchase_price_per_unit": 5900,
                "freight": 800,
                "insurance": 100,
                "tariff_rule": {
                    "import_duty_pct": 14,
                    "iec_excise_pct": 5,
                    "vat_pct": 14,
                    "validation_status": "active",
                },
            }
        )
        self.assertAlmostEqual(fob_res["values"]["customs_value"], 5900.0, places=2)
        self.assertAlmostEqual(cif_res["values"]["customs_value"], 5900.0, places=2)
        self.assertAlmostEqual(fob_res["values"]["cash_outlay_total"], cif_res["values"]["cash_outlay_total"], places=2)
        self.assertFalse(fob_res["origin_matches_export"])

    def test_pending_rule_warning_and_vat_cash_vs_economic_separation(self):
        res = calculate_customs_estimate(
            {
                "destination_country": "AO",
                "quantity": 2,
                "purchase_price_per_unit": 1000,
                "freight": 200,
                "insurance": 50,
                "vat_recoverable": True,
                "tariff_rule": {"import_duty_pct": 10, "vat_pct": 14},  # no validation_status -> pending!
                "benefits": [{"effect_target": "import_duty", "reduction_pct": 50, "eligible_confirmed": False}],
            }
        )
        self.assertFalse(res["is_rule_confirmed"])
        self.assertTrue(any("VFTA-DQ-001" in w for w in res["warnings"]))
        # Unconfirmed benefit must NOT reduce main tax — shown as potential savings only
        self.assertAlmostEqual(res["values"]["import_duty"], 225.0, places=2)
        self.assertAlmostEqual(res["values"]["potential_unconfirmed_benefit_savings"], 112.5, places=2)
        # Cash outlay includes VAT; economic cost excludes recoverable VAT
        self.assertAlmostEqual(
            res["values"]["cash_outlay_total"] - res["values"]["economic_cost_total"],
            res["values"]["vat"],
            places=2,
        )

    def test_sacu_intra_movement_warning(self):
        res = calculate_customs_estimate(
            {
                "destination_country": "BW",
                "export_country": "ZA",
                "origin_country": "ZA",
                "quantity": 1,
                "purchase_price_per_unit": 1000,
            }
        )
        self.assertTrue(res["intra_sacu_movement"])
        self.assertTrue(any("SACU" in w for w in res["warnings"]))

    def test_variance_and_price_observatory_record(self):
        v = compute_customs_variance(
            estimated_lines={"customs_value": 5900, "import_duty": 826, "vat": 999.46},
            actual_lines={"customs_value": 6000, "import_duty": 840, "vat": 1020},
            evidence_level="E3",
            country="AO",
            currency="USD",
            quantity=1,
            hs_code="8704.21",
        )
        self.assertAlmostEqual(v["abs_delta"], 134.54, places=2)
        self.assertEqual(v["evidence_level"], "E3")
        self.assertEqual(v["price_observatory_record"]["price_type"], "actual_landed_cost")

    def test_sql_080_has_rls_and_revoke(self):
        sql_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "migrations",
            "supabase",
            "080_viabiliza_customs_intelligence.sql",
        )
        with open(sql_path, encoding="utf-8") as fh:
            sql = fh.read()
        self.assertIn("ENABLE ROW LEVEL SECURITY", sql)
        self.assertIn("REVOKE ALL ON TABLE", sql)
        self.assertIn("price_observations_raw", sql)
        self.assertIn("SACU", sql)

    def test_flask_customs_routes(self):
        app = Flask(__name__)
        app.register_blueprint(customs_bp)
        client = app.test_client()
        self.assertEqual(client.get("/api/v1/customs/profiles").status_code, 200)
        self.assertEqual(
            client.post("/api/v1/customs/estimate", json={"destination_country": "AO", "purchase_price_per_unit": 1000}).status_code,
            200,
        )
        self.assertEqual(
            client.post("/api/v1/customs/estimate", json={"incoterm": "INVALID"}).status_code,
            400,
        )
        self.assertEqual(
            client.post("/api/v1/customs/variance", json={"estimated_lines": {"a": 100}, "actual_lines": {"a": 110}}).status_code,
            200,
        )
        pdf_res = client.post(
            "/api/v1/customs/report.pdf",
            json={
                "destination_country": "AO",
                "product_description": "Toyota Hilux & Peças <2023>",
                "hs_code": "8704.21",
                "purchase_price_per_unit": 5000,
                "freight": 800,
                "insurance": 100,
            },
        )
        self.assertEqual(pdf_res.status_code, 200)
        self.assertEqual(pdf_res.headers["Content-Type"], "application/pdf")
        self.assertTrue(pdf_res.data.startswith(b"%PDF"))
        self.assertEqual(len(pdf_res.headers["X-Report-SHA256"]), 64)


if __name__ == "__main__":
    unittest.main()
