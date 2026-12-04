"""Testes do ViabilizA+ Model Validation Lab (Engine, Bundle Stata/R/EViews/Gretl, CSV Triplo, PDF e Rotas REST)."""

from __future__ import annotations

from datetime import datetime, timezone
import io
from types import SimpleNamespace
import unittest
from uuid import uuid4
import zipfile

from flask import Flask, g

from app.application.use_cases.validation.validation_use_cases import (
    ExportValidationReportPdfUseCase,
    ExportValidationScriptBundleUseCase,
    GetValidationRunUseCase,
    ListValidationRunsUseCase,
    ReconcileExternalValidationCsvUseCase,
    RunValidationLabUseCase,
)
from app.domain.enums.user_role import UserRole
from app.domain.services.validation_lab_engine import (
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
    def test_input_normalization_and_clean_room_certification(self) -> None:
        norm = normalize_validation_inputs({"company_name": "ABC Fintech AO", "revenue": 150_000_000, "ebitda": 40_000_000})
        self.assertEqual(norm["company_name"], "ABC Fintech AO")
        self.assertEqual(norm["currency"], "AOA")

        res = execute_validation_comparison(
            {"company_name": "ABC Fintech AO", "revenue": 150_000_000, "ebitda": 40_000_000},
            tests=["DCF", "MULTIPLES", "FORECAST", "IPO", "ESG"],
        )
        self.assertEqual(res["certification_status"], "CERTIFIED")
        self.assertGreaterEqual(res["overall_accuracy"], 98.0)
        self.assertIn("DCF", res["module_scores"])
        self.assertIn("ESG", res["module_scores"])
        self.assertGreaterEqual(len(res["details"]), 10)

    def test_reproducible_script_bundle_and_external_csv_parsing(self) -> None:
        res = execute_validation_comparison({"company_name": "Sonangol Refinaria", "revenue": 500_000_000})
        zip_bytes, filename = build_reproducible_validation_bundle(res)
        self.assertTrue(filename.endswith(".zip"))

        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            names = set(zf.namelist())
            self.assertEqual(
                names,
                {
                    "input_financials.csv",
                    "dcf_validation.do",
                    "validation_reference.R",
                    "validation_eviews.prg",
                    "validation_gretl.inp",
                    "README_REPRODUCIBILITY.txt",
                },
            )
            stata_src = zf.read("dcf_validation.do").decode("utf-8")
            self.assertIn("results_stata.csv", stata_src)

        ev = res["viabiliza_result"]["DCF"]["enterprise_value"]
        csv_raw = f"metric,value\nenterprise_value,{ev * 0.99}\nequity_value,{res['viabiliza_result']['DCF']['equity_value'] * 1.01}\n".encode("utf-8")
        parsed = parse_external_results_csv(csv_raw)
        self.assertIn("enterprise_value", parsed)
        triple = execute_validation_comparison(res["input_snapshot"], external_metrics=parsed)
        self.assertEqual(triple["reference_engine"], "external_csv")
        self.assertEqual(triple["certification_status"], "CERTIFIED")

    def test_pdf_generation_pt_and_en(self) -> None:
        res = execute_validation_comparison({"company_name": "BFA Corporate", "revenue": 250_000_000})
        res["validation_id"] = str(uuid4())
        for lang in ("pt", "en"):
            pdf_bytes = generate_validation_report_pdf(res, language=lang)
            self.assertTrue(pdf_bytes.startswith(b"%PDF"))
            self.assertGreater(len(pdf_bytes), 2000)

    def test_flask_rest_routes_end_to_end_and_authz(self) -> None:
        db = _MemSupabase()
        repo = SupabaseValidationLabRepository(db)  # type: ignore[arg-type]

        container = SimpleNamespace(
            run_validation_lab_use_case=RunValidationLabUseCase(repo),
            list_validation_runs_use_case=ListValidationRunsUseCase(repo),
            get_validation_run_use_case=GetValidationRunUseCase(repo),
            reconcile_external_validation_csv_use_case=ReconcileExternalValidationCsvUseCase(repo),
            export_validation_script_bundle_use_case=ExportValidationScriptBundleUseCase(repo),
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

        # 1. Run validation
        resp = client.post(
            "/api/v1/validation/run",
            json={"company_name": "Kwanza Tech SA", "revenue": 180_000_000, "ebitda": 45_000_000},
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.get_json()
        vid = data["validation_id"]
        self.assertEqual(data["certification_status"], "CERTIFIED")

        # 2. List runs
        list_resp = client.get("/api/v1/validation/runs")
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.get_json()["runs"]), 1)

        # 3. Get single run
        get_resp = client.get(f"/api/v1/validation/runs/{vid}")
        self.assertEqual(get_resp.status_code, 200)
        self.assertIn("DCF", get_resp.get_json()["module_scores"])

        # 4. Download bundle .zip
        zip_resp = client.get(f"/api/v1/validation/runs/{vid}/bundle.zip")
        self.assertEqual(zip_resp.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(zip_resp.data), "r") as zf:
            self.assertIn("dcf_validation.do", zf.namelist())

        # 5. Reconcile external Stata CSV
        ev = data["viabiliza_result"]["DCF"]["enterprise_value"]
        csv_buf = io.BytesIO(f"metric,value\nenterprise_value,{ev * 0.995}\n".encode("utf-8"))
        rec_resp = client.post(
            f"/api/v1/validation/runs/{vid}/reconcile-csv",
            data={"file": (csv_buf, "results_stata.csv"), "external_source": "stata_csv"},
            content_type="multipart/form-data",
        )
        self.assertEqual(rec_resp.status_code, 200)
        self.assertEqual(rec_resp.get_json()["reference_engine"], "external_csv")

        # 6. Export PDF
        pdf_resp = client.get(f"/api/v1/validation/runs/{vid}/report.pdf?language=pt")
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertTrue(pdf_resp.data.startswith(b"%PDF"))

        # 7. Another non-admin user gets 403
        active_user["user"] = SimpleNamespace(id=other_id, email="other@viabiliza-africa.com", role=UserRole.USER)
        forb_resp = client.get(f"/api/v1/validation/runs/{vid}")
        self.assertEqual(forb_resp.status_code, 403)


if __name__ == "__main__":
    unittest.main()
