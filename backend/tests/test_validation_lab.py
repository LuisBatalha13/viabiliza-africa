"""Testes do ViabilizA+ Dual Validation Lab (Lab I Valuation + Lab II Investment Feasibility + Relatório Consolidado)."""

from __future__ import annotations

from datetime import datetime, timezone
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4
import zipfile

from flask import Flask, g

from app.application.use_cases.validation.validation_use_cases import (
    ExportValidationExcelWorkbookUseCase,
    ExportValidationReportPdfUseCase,
    ExportValidationScriptBundleUseCase,
    GetValidationRunUseCase,
    ListValidationRunsUseCase,
    ReconcileExternalValidationCsvUseCase,
    RunValidationLabUseCase,
)
import openpyxl
from app.domain.enums.user_role import UserRole
from app.domain.services.validation_lab_engine import (
    LAB1_MODULES,
    LAB2_MODULES,
    build_reproducible_validation_bundle,
    execute_validation_comparison,
    normalize_validation_inputs,
    parse_external_results_csv,
)
from app.infrastructure.pdf.validation_report_pdf import generate_validation_report_pdf
from app.infrastructure.supabase.validation_lab_repository import SupabaseValidationLabRepository
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.validation_routes import validation_bp


class _MemTable:
    def __init__(self, rows: list[dict], pk_field: str = "id") -> None:
        self._rows = rows
        self._pk = pk_field
        self._op = "select"
        self._filters: list[tuple[str, object]] = []
        self._payload = None

    def select(self, *_a, **_kw):
        self._op = "select"
        return self

    def insert(self, payload):
        self._op = "insert"
        self._payload = payload
        return self

    def update(self, payload):
        self._op = "update"
        self._payload = payload
        return self

    def delete(self):
        self._op = "delete"
        return self

    def eq(self, k, v):
        self._filters.append((k, v))
        return self

    def order(self, *_a, **_kw):
        return self

    def limit(self, *_a):
        return self

    def execute(self):
        matched = [r for r in self._rows if all(str(r.get(k)) == str(v) for k, v in self._filters)]
        if self._op == "insert" and self._payload is not None:
            items = self._payload if isinstance(self._payload, list) else [self._payload]
            inserted = []
            for item in items:
                row = {
                    self._pk: str(uuid4()),
                    "validation_date": datetime.now(timezone.utc).isoformat(),
                    **item,
                }
                self._rows.insert(0, row)
                inserted.append(dict(row))
            return SimpleNamespace(data=inserted, count=len(inserted))

        if self._op == "update" and self._payload is not None:
            updated = []
            for r in matched:
                r.update(self._payload)
                updated.append(dict(r))
            return SimpleNamespace(data=updated, count=len(updated))

        if self._op == "delete":
            for r in matched:
                self._rows.remove(r)
            return SimpleNamespace(data=matched, count=len(matched))

        return SimpleNamespace(data=[dict(r) for r in matched], count=len(matched))


class _MemSupabase:
    def __init__(self) -> None:
        self.runs: list[dict] = []
        self.details: list[dict] = []

    def table(self, name: str):
        if name == SupabaseValidationLabRepository.RUNS_TABLE:
            return _MemTable(self.runs, pk_field="validation_id")
        return _MemTable(self.details, pk_field="id")


class TestValidationLab(unittest.TestCase):
    def test_consolidated_dual_lab_valuation_and_feasibility_certification(self) -> None:
        norm = normalize_validation_inputs(
            {"company_name": "ABC Fintech AO", "revenue": 150_000_000, "ebitda": 40_000_000}
        )
        self.assertEqual(norm["company_name"], "ABC Fintech AO")

        res = execute_validation_comparison(
            {
                "company_name": "ABC Fintech AO",
                "revenue": 150_000_000,
                "ebitda": 40_000_000,
                "initial_investment": 120_000_000,
                "discount_rate_pct": 14.0,
            },
            lab_scope="CONSOLIDATED",
        )
        self.assertEqual(res["lab_scope"], "CONSOLIDATED")
        self.assertIn("VALUATION", res["section_scores"])
        self.assertIn("FEASIBILITY", res["section_scores"])

        for m in LAB1_MODULES:
            self.assertIn(m, res["module_scores"])
        for m in LAB2_MODULES:
            self.assertIn(m, res["module_scores"])

        sec_a = res["section_scores"]["VALUATION"]["accuracy_pct"]
        sec_b = res["section_scores"]["FEASIBILITY"]["accuracy_pct"]
        self.assertEqual(res["overall_accuracy"], round((sec_a + sec_b) / 2.0, 2))
        self.assertGreaterEqual(sec_a, 95.0)
        self.assertGreaterEqual(sec_b, 95.0)
        self.assertEqual(res["certification_status"], "CERTIFIED")

    def test_individual_lab1_and_lab2_scopes(self) -> None:
        r1 = execute_validation_comparison({"company_name": "Lab I Co", "revenue": 200_000_000}, lab_scope="LAB1_VALUATION")
        self.assertEqual(r1["lab_scope"], "LAB1_VALUATION")
        self.assertIn("VALUATION", r1["section_scores"])
        self.assertNotIn("FEASIBILITY", r1["section_scores"])
        self.assertIn("VENTURE_CAPITAL", r1["module_scores"])
        self.assertIn("NAV", r1["module_scores"])

        r2 = execute_validation_comparison(
            {"company_name": "Lab II Co", "revenue": 180_000_000, "initial_investment": 110_000_000},
            lab_scope="LAB2_FEASIBILITY",
        )
        self.assertEqual(r2["lab_scope"], "LAB2_FEASIBILITY")
        self.assertIn("FEASIBILITY", r2["section_scores"])
        self.assertNotIn("VALUATION", r2["section_scores"])
        for m in ("NPV", "IRR", "MIRR", "PI", "DSCR", "PAYBACK", "MONTE_CARLO"):
            self.assertIn(m, r2["module_scores"])

    def test_consolidated_script_bundle_and_triple_csv_reconciliation(self) -> None:
        res = execute_validation_comparison(
            {"company_name": "Sonangol Refinaria", "revenue": 500_000_000, "initial_investment": 350_000_000},
            lab_scope="CONSOLIDATED",
        )
        zip_bytes, filename = build_reproducible_validation_bundle(res)
        self.assertTrue(filename.endswith(".zip"))

        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            names = set(zf.namelist())
            self.assertEqual(
                names,
                {
                    "Viabiliza_Audit_Workbook.xlsx",
                    "input_financials.csv",
                    "input_cashflows.csv",
                    "dcf_validation.do",
                    "validation_reference.R",
                    "validation_eviews.prg",
                    "validation_gretl.inp",
                    "README_REPRODUCIBILITY.txt",
                },
            )
            wb = openpyxl.load_workbook(io.BytesIO(zf.read("Viabiliza_Audit_Workbook.xlsx")), data_only=False)
            self.assertIn("03_Lab2_Feasibility_Audit", wb.sheetnames)
            ws3 = wb["03_Lab2_Feasibility_Audit"]
            self.assertTrue(str(ws3["C20"].value).startswith("=NPV("))
            self.assertIn("IRR(", str(ws3["C21"].value))
            self.assertIn("MIRR(", str(ws3["C22"].value))
            r_src = zf.read("validation_reference.R").decode("utf-8")
            self.assertIn("npv_vpl", r_src)
            self.assertIn("vc_post_money_value", r_src)

        ev = res["viabiliza_result"]["DCF"]["enterprise_value"]
        vpl = res["viabiliza_result"]["NPV"]["npv_vpl"]
        csv_raw = f"metric,value\nenterprise_value,{ev * 0.992}\nnpv_vpl,{vpl * 1.005}\n".encode("utf-8")
        parsed = parse_external_results_csv(csv_raw)
        self.assertIn("npv_vpl", parsed)
        triple = execute_validation_comparison(
            res["input_snapshot"],
            lab_scope="CONSOLIDATED",
            external_metrics=parsed,
            reference_engine_name="stata_csv",
        )
        self.assertEqual(triple["reference_engine"], "external_csv")
        self.assertEqual(triple["certification_tier"], "SILVER")
        self.assertEqual(triple["certification_status"], "CERTIFIED")

    def test_consolidated_pdf_generation_pt_and_en(self) -> None:
        res = execute_validation_comparison(
            {"company_name": "BFA Corporate", "revenue": 250_000_000, "initial_investment": 180_000_000},
            lab_scope="CONSOLIDATED",
        )
        res["validation_id"] = str(uuid4())
        for lang in ("pt", "en"):
            pdf_bytes = generate_validation_report_pdf(res, language=lang)
            self.assertTrue(pdf_bytes.startswith(b"%PDF"))
            self.assertGreater(len(pdf_bytes), 2500)

    def test_flask_rest_routes_consolidated_and_authz(self) -> None:
        db = _MemSupabase()
        repo = SupabaseValidationLabRepository(db)  # type: ignore[arg-type]

        container = SimpleNamespace(
            run_validation_lab_use_case=RunValidationLabUseCase(repo),
            list_validation_runs_use_case=ListValidationRunsUseCase(repo),
            get_validation_run_use_case=GetValidationRunUseCase(repo),
            reconcile_external_validation_csv_use_case=ReconcileExternalValidationCsvUseCase(repo),
            export_validation_script_bundle_use_case=ExportValidationScriptBundleUseCase(repo),
            export_validation_excel_workbook_use_case=ExportValidationExcelWorkbookUseCase(repo),
            export_validation_report_pdf_use_case=ExportValidationReportPdfUseCase(repo),
        )
        validation_bp.container = container  # type: ignore[attr-defined]

        app = Flask(__name__)
        owner_id = uuid4()
        other_id = uuid4()
        active_user = {"user": SimpleNamespace(id=owner_id, email="auditor@viabiliza-africa.com", role=UserRole.FINANCIAL)}

        @app.before_request
        def _inject_user():
            g.current_user = active_user["user"]

        app.register_blueprint(validation_bp)
        register_error_handlers(app)
        client = app.test_client()

        resp = client.post(
            "/api/v1/validation/run",
            json={
                "company_name": "Kwanza Tech SA",
                "lab_scope": "CONSOLIDATED",
                "revenue": 180_000_000,
                "ebitda": 45_000_000,
                "initial_investment": 120_000_000,
            },
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.get_json()
        vid = data["validation_id"]
        self.assertIn("VALUATION", data["section_scores"])
        self.assertIn("FEASIBILITY", data["section_scores"])
        self.assertEqual(data["certification_tier"], "BRONZE")
        self.assertEqual(data["certification_status"], "CERTIFIED")

        get_resp = client.get(f"/api/v1/validation/runs/{vid}")
        self.assertEqual(get_resp.status_code, 200)
        self.assertIn("FEASIBILITY", get_resp.get_json()["section_scores"])

        # Promote Bronze -> Silver (STATA) -> Gold (R) -> Platinum (@RISK)
        ev = data["viabiliza_result"]["DCF"]["enterprise_value"]
        for src, expected_tier in (("stata_csv", "SILVER"), ("r_csv", "GOLD"), ("atrisk_csv", "PLATINUM")):
            csv_buf = io.BytesIO(f"metric,value\nenterprise_value,{ev * 0.995}\n".encode("utf-8"))
            rec_resp = client.post(
                f"/api/v1/validation/runs/{vid}/reconcile-csv",
                data={"file": (csv_buf, f"{src}.csv"), "external_source": src},
                content_type="multipart/form-data",
            )
            self.assertEqual(rec_resp.status_code, 200)
            self.assertEqual(rec_resp.get_json()["certification_tier"], expected_tier)

        xlsx_resp = client.get(f"/api/v1/validation/runs/{vid}/audit-workbook.xlsx")
        self.assertEqual(xlsx_resp.status_code, 200)
        self.assertTrue(xlsx_resp.data[:2] == b"PK")

        zip_resp = client.get(f"/api/v1/validation/runs/{vid}/bundle.zip")
        self.assertEqual(zip_resp.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(zip_resp.data), "r") as zf:
            self.assertIn("input_cashflows.csv", zf.namelist())

        pdf_resp = client.get(f"/api/v1/validation/runs/{vid}/report.pdf?language=en")
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertTrue(pdf_resp.data.startswith(b"%PDF"))

        active_user["user"] = SimpleNamespace(id=other_id, email="other@viabiliza-africa.com", role=UserRole.USER)
        forb_resp = client.get(f"/api/v1/validation/runs/{vid}")
        self.assertEqual(forb_resp.status_code, 403)


if __name__ == "__main__":
    unittest.main()
