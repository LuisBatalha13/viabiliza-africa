"""Testes unitários e de integração para Auditoria por Clique (Click-to-Source) e Cofre Documental."""

from __future__ import annotations

import os
import unittest

from app.domain.decision.audit_trail_engine import STATEMENT_LINE_CATALOG, build_cell_audit_trail


class TestAuditTrailAndSourceDocuments(unittest.TestCase):
    def test_audit_trail_links_balance_sheet_fixed_assets_to_capex_and_proforma_docs(self):
        cost_items = [
            {
                "id": "ci-1",
                "description": "Linha de Moagem Industrial 50t/dia",
                "category": "equipment",
                "item_type": "capex",
                "quantity": 1,
                "unit": "un",
                "unit_price": 900000,
                "total_amount": 900000,
                "currency": "USD",
                "source": "manual",
                "supplier_name": "Buhler AG",
                "supplier_nif": "CHE-116.281.710",
                "data_hash": "hash_ci_1",
            },
            {
                "id": "ci-2",
                "description": "Energia Eléctrica e Combustível",
                "category": "utilities",
                "item_type": "opex",
                "quantity": 12,
                "unit": "mes",
                "unit_price": 15000,
                "total_amount": 180000,
                "currency": "USD",
                "source": "manual",
                "supplier_name": "ENDE",
                "supplier_nif": "5401000001",
                "data_hash": "hash_ci_2",
            },
        ]
        source_docs = [
            {
                "id": "doc-1",
                "cost_item_id": "ci-1",
                "statement_line_key": "cashflow.capex",
                "doc_type": "proforma",
                "title": "Factura Pro-Forma Buhler #2026-088",
                "evidence_level": "E2",
                "filename": "proforma_buhler.pdf",
                "file_sha256": "abc123sha256",
            }
        ]

        res = build_cell_audit_trail(
            project_id="proj-1",
            project_name="Moagem Huambo",
            currency="USD",
            line_key="balance_sheet.fixed_assets",
            year=0,
            cell_value=900000.0,
            cost_items=cost_items,
            source_documents=source_docs,
            assumptions={"discount_rate": 14.0, "debt_ratio": 40.0},
        )

        self.assertEqual(res["statement"], "balance_sheet")
        self.assertEqual(res["cost_items_count"], 1)  # Apenas CAPEX
        self.assertEqual(res["cost_items"][0]["id"], "ci-1")
        self.assertEqual(res["cost_items"][0]["documents_count"], 1)
        self.assertEqual(res["cost_items"][0]["evidence_level"], "E2")
        self.assertEqual(res["source_documents_count"], 1)
        self.assertEqual(res["evidence_level"], "E2")
        self.assertEqual(res["document_coverage_pct"], 100.0)
        self.assertEqual(len(res["audit_sha256"]), 64)

    def test_audit_trail_flags_undocumented_rubric_as_e0(self):
        res = build_cell_audit_trail(
            project_id="proj-1",
            project_name="Moagem Huambo",
            currency="USD",
            line_key="dre.opex",
            year=1,
            cell_value=180000.0,
            cost_items=[
                {
                    "id": "ci-2",
                    "description": "Salários Operacionais",
                    "category": "payroll",
                    "item_type": "opex",
                    "quantity": 1,
                    "unit": "ano",
                    "unit_price": 180000,
                    "total_amount": 180000,
                    "currency": "USD",
                    "source": "manual",
                }
            ],
            source_documents=[],
        )
        self.assertEqual(res["evidence_level"], "E0")
        self.assertEqual(res["document_coverage_pct"], 0.0)
        self.assertEqual(res["source_documents_count"], 0)
        self.assertIn("balance_sheet.fixed_assets", STATEMENT_LINE_CATALOG)
        self.assertIn("dre.revenue", STATEMENT_LINE_CATALOG)
        self.assertIn("cashflow.fcf", STATEMENT_LINE_CATALOG)

    def test_sql_082_has_strict_rls_and_revoke_all(self):
        mig_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "migrations",
            "supabase",
            "082_source_documents_audit_trail.sql",
        )
        with open(mig_path, encoding="utf-8") as fh:
            sql = fh.read()
        self.assertIn("ENABLE ROW LEVEL SECURITY", sql)
        self.assertIn("REVOKE ALL ON TABLE public.project_source_documents FROM anon, authenticated", sql)
        self.assertIn("10485760", sql)


if __name__ == "__main__":
    unittest.main()
