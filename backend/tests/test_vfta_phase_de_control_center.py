"""Testes da Fase D/E — V-SEC-23 (WBS Excel), V-SEC-25 (streaming upload) & VFTA Control Center."""

import io
import unittest

from openpyxl import load_workbook

from app.application.use_cases.ingestion.wbs_inventory import build_wbs_erp_export_xlsx
from app.infrastructure.security.input_sanitizers import read_upload_bounded
from scripts.vfta_control_center_report import collect_vfta_report


class TestVftaPhaseDEControlCenter(unittest.TestCase):
    def test_vsec25_read_upload_bounded_blocks_oversized(self):
        small = io.BytesIO(b"hello world")
        self.assertEqual(read_upload_bounded(small, max_bytes=1024), b"hello world")

        big = io.BytesIO(b"x" * (1024 + 5))
        with self.assertRaises(ValueError):
            read_upload_bounded(big, max_bytes=1024)

    def test_vsec23_wbs_xlsx_sanitizes_formula_injection_cells(self):
        items = [
            {
                "selected": True,
                "item_kind": "capex",
                "code": "CAP-01",
                "section_code": "S1",
                "section_title": "Sec",
                "description": "=CMD|' /C calc'!A0",
                "unit": "un",
                "quantity": 1,
                "unit_price": 100.0,
                "total_price": 100.0,
                "price_source_label": "+1+1",
                "cost_center": "@evil",
                "asset_class": "-dash",
            }
        ]
        raw = build_wbs_erp_export_xlsx(items=items, project_name="Test Project", currency="AOA")
        wb = load_workbook(io.BytesIO(raw))
        cap_sheet = next(name for name in wb.sheetnames if "CAP" in name.upper())
        ws = wb[cap_sheet]
        self.assertEqual(ws.cell(row=2, column=4).value, "'=CMD|' /C calc'!A0")
        self.assertEqual(ws.cell(row=2, column=9).value, "'+1+1")
        self.assertEqual(ws.cell(row=2, column=10).value, "'@evil")
        self.assertEqual(ws.cell(row=2, column=11).value, "'-dash")

    def test_vfta_control_center_report_collects_8_pillars(self):
        report = collect_vfta_report()
        self.assertEqual(report["schema"], "vfta-control-center/v1")
        pillars = report["pillars"]
        self.assertEqual(
            set(pillars.keys()),
            {
                "data_quality",
                "financial_validation",
                "security",
                "code_quality",
                "database",
                "markets",
                "operations",
                "releases",
            },
        )
        self.assertTrue(pillars["data_quality"]["migration_072_present"])
        self.assertTrue(pillars["financial_validation"]["all_validated_or_approved"])
        self.assertEqual(pillars["security"]["unpinned_dependencies_count"], 0)
        self.assertEqual(pillars["markets"]["ivab_document_code"], "VAB-MKT-METH-iVAB-2026.2")


if __name__ == "__main__":
    unittest.main()
