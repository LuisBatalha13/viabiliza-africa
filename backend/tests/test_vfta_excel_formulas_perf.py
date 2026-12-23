"""Testes VFTA: V-SEC-23 (Excel/CSV Injection), FormulaRegistry (+5 fórmulas) & V-PERF-02."""

from __future__ import annotations

import io
import unittest
import zipfile

import openpyxl

from app.domain.financial.formula_registry import get_formula_spec
from app.domain.financial.project_finance_math import (
    critical_path_method,
    debt_capacity,
    llcr,
    nelson_siegel_curve,
    nelson_siegel_yield,
    plcr,
)
from app.domain.services.validation_lab_engine import build_reproducible_validation_bundle
from app.infrastructure.excel.validation_excel_exporter import generate_validation_audit_workbook
from app.infrastructure.security.input_sanitizers import sanitize_workbook_dangerous_formulas
from app.infrastructure.supabase.connect_cost_repository import SupabaseConnectCostRepository


class TestVSec23ExcelAndCsvSanitization(unittest.TestCase):
    def test_sanitize_workbook_blocks_dangerous_formulas_preserves_legit(self):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws["A1"] = "=SUM(B1:B5)"
        ws["A2"] = "=IF(C1>0,1,0)"
        ws["A3"] = "=cmd|' /C calc'!A0"
        ws["A4"] = '=HYPERLINK("https://evil.test","click")'
        ws["A5"] = '@SUM(1+1)'
        ws["A6"] = '=IMPORTXML("https://evil.test","//a")'
        count = sanitize_workbook_dangerous_formulas(wb)
        self.assertEqual(count, 4)
        self.assertEqual(ws["A1"].value, "=SUM(B1:B5)")
        self.assertEqual(ws["A2"].value, "=IF(C1>0,1,0)")
        self.assertTrue(str(ws["A3"].value).startswith("'"))
        self.assertTrue(str(ws["A4"].value).startswith("'"))
        self.assertTrue(str(ws["A5"].value).startswith("'"))
        self.assertTrue(str(ws["A6"].value).startswith("'"))

    def test_validation_excel_and_bundle_sanitize_company_name_and_newlines(self):
        evil_run = {
            "company_name": '=cmd|\' /C calc\'!A0\nmalicious_stata_cmd',
            "validation_id": "@id",
            "currency": "+USD",
            "wacc_pct": 18.0,
            "tax_rate_pct": 25.0,
            "input_snapshot": {"revenue": 1_000_000, "projection_years": 5},
        }
        xlsx_bytes = generate_validation_audit_workbook(evil_run)
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes))
        ws1 = wb["01_Resumo_Certificacao"]
        self.assertTrue(str(ws1["B3"].value).startswith("'@"))
        self.assertTrue(str(ws1["B4"].value).startswith("'+"))
        self.assertIn("— '=cmd|", str(ws1["A1"].value))
        self.assertNotIn("\n", str(ws1["A1"].value))

        zip_bytes, _ = build_reproducible_validation_bundle(evil_run)
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            csv_txt = zf.read("input_financials.csv").decode("utf-8")
            self.assertIn("company_name,'=cmd", csv_txt)
            stata_txt = zf.read("dcf_validation.do").decode("utf-8")
            # Comentário da empresa não pode partir linha para injectar comando Stata
            header_lines = stata_txt.splitlines()[:3]
            self.assertFalse(any(line.startswith("malicious_stata_cmd") for line in header_lines))


class TestProjectFinanceCpmAndNelsonSiegel(unittest.TestCase):
    def test_registry_contains_5_new_validated_formulas(self):
        for fid in (
            "VFTA-FIN-LLCR-001",
            "VFTA-FIN-PLCR-001",
            "VFTA-FIN-DEBT-001",
            "VFTA-FIN-CPM-001",
            "VFTA-FIN-NS-001",
        ):
            spec = get_formula_spec(fid)
            self.assertIsNotNone(spec, fid)
            self.assertEqual(spec.validation_status, "Validated", fid)

    def test_llcr_and_plcr_exact_and_none_when_zero_debt(self):
        cfads = [110.0, 121.0, 133.1]
        # PV(110/1.1 + 121/1.21) = 200.0; PV total = 300.0
        self.assertAlmostEqual(llcr(cfads, debt_balance=100.0, discount_rate=0.10, maturity_years=2), 2.0, delta=1e-6)
        self.assertAlmostEqual(plcr(cfads, debt_balance=100.0, discount_rate=0.10), 3.0, delta=1e-6)
        self.assertIsNone(llcr(cfads, debt_balance=0.0, discount_rate=0.10))
        self.assertIsNone(plcr(cfads, debt_balance=-5.0, discount_rate=0.10))

    def test_debt_capacity_dscr_and_llcr_binding(self):
        cfads = [120.0, 120.0, 120.0]
        res_dscr = debt_capacity(cfads, interest_rate=0.10, maturity_years=3, target_dscr=1.20)
        # 100/1.1 + 100/1.21 + 100/1.331 = 248.685199...
        self.assertAlmostEqual(res_dscr["max_debt"], 248.69, delta=0.01)
        self.assertEqual(res_dscr["binding_constraint"], "dscr")

        res_llcr = debt_capacity(cfads, interest_rate=0.10, maturity_years=3, target_dscr=1.20, target_llcr=1.50)
        self.assertEqual(res_llcr["binding_constraint"], "llcr")
        self.assertLess(res_llcr["max_debt"], res_dscr["max_debt"])

    def test_cpm_forward_backward_pass_and_cycle_detection(self):
        tasks = [
            {"id": "A", "duration": 3, "depends_on": []},
            {"id": "B", "duration": 4, "depends_on": ["A"]},
            {"id": "C", "duration": 2, "depends_on": ["A"]},
            {"id": "D", "duration": 5, "depends_on": ["B", "C"]},
        ]
        res = critical_path_method(tasks)
        self.assertEqual(res["project_duration"], 12.0)
        self.assertEqual(res["critical_path"], ["A", "B", "D"])
        self.assertEqual(res["tasks"]["C"]["total_float"], 2.0)
        self.assertFalse(res["tasks"]["C"]["is_critical"])

        with self.assertRaises(ValueError):
            critical_path_method(
                [
                    {"id": "X", "duration": 1, "depends_on": ["Y"]},
                    {"id": "Y", "duration": 2, "depends_on": ["X"]},
                ]
            )

    def test_nelson_siegel_limit_and_reference_point(self):
        # t -> 0+: y(0) = beta0 + beta1
        self.assertAlmostEqual(nelson_siegel_yield(0.0, 0.18, -0.04, 0.02, 2.0), 0.14, delta=1e-9)
        # t = tau: f1 = (1 - e^-1), f2 = 1 - 2e^-1
        import math
        expected = 0.18 + (-0.04) * (1.0 - math.exp(-1.0)) + 0.02 * (1.0 - 2.0 * math.exp(-1.0))
        self.assertAlmostEqual(nelson_siegel_yield(2.0, 0.18, -0.04, 0.02, 2.0), expected, delta=1e-9)
        curve = nelson_siegel_curve([0.5, 2.0, 10.0], 0.18, -0.04, 0.02, 2.0)
        self.assertEqual(len(curve), 3)
        with self.assertRaises(ValueError):
            nelson_siegel_yield(2.0, 0.18, -0.04, 0.02, tau=0.0)


class TestVPerf02BoundedFetch(unittest.TestCase):
    def test_connect_repo_fetch_all_caps_at_max_rows(self):
        calls = 0

        class _InfiniteQuery:
            def range(self, start, end):
                nonlocal calls
                calls += 1
                self._count = end - start + 1
                return self

            def execute(self):
                class _R:
                    data = [{"id": i} for i in range(self._count)]

                return _R()

        repo = SupabaseConnectCostRepository(client=object())
        rows = repo._fetch_all(_InfiniteQuery(), page_size=1000, max_rows=5000)
        self.assertEqual(len(rows), 5000)
        self.assertEqual(calls, 5)


if __name__ == "__main__":
    unittest.main()
