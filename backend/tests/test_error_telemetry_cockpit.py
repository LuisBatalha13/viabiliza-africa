"""Testes do Computador de Bordo de Erros, Motor de Diagnóstico, Telemetria Cliente & Admin API."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
import unittest
from uuid import UUID, uuid4

from flask import Flask, g

from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError
from app.domain.services.error_remediation_engine import (
    diagnose_error,
    infer_module_from_path,
    infer_project_id_from_path,
)
from app.infrastructure.supabase.error_telemetry_repository import SupabaseErrorTelemetryRepository
from app.presentation.api.error_handlers import register_error_handlers
from app.presentation.api.v1.admin_routes import admin_bp
from app.presentation.api.v1.telemetry_routes import telemetry_bp


class _MemErrorTable:
    def __init__(self, rows: list[dict]) -> None:
        self._rows = rows
        self._op = "select"
        self._filters: list[tuple[str, object]] = []
        self._payload: dict | None = None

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

    def eq(self, k, v):
        self._filters.append((k, v))
        return self

    def order(self, *_a, **_kw):
        return self

    def range(self, *_a, **_kw):
        return self

    def limit(self, *_a):
        return self

    def execute(self):
        matched = [r for r in self._rows if all(str(r.get(k)) == str(v) for k, v in self._filters)]
        if self._op == "insert" and self._payload is not None:
            row = {"id": str(uuid4()), "created_at": datetime.now(timezone.utc).isoformat(), **self._payload}
            self._rows.insert(0, row)
            return SimpleNamespace(data=[dict(row)], count=len(self._rows))
        if self._op == "update" and self._payload is not None:
            for r in matched:
                r.update(self._payload)
            return SimpleNamespace(data=[dict(r) for r in matched], count=len(matched))
        return SimpleNamespace(data=[dict(r) for r in matched], count=len(matched))


class _FakeSupa:
    def __init__(self) -> None:
        self.rows: list[dict] = []

    def table(self, _name: str):
        return _MemErrorTable(self.rows)


class ErrorTelemetryCockpitTests(unittest.TestCase):
    def test_diagnosis_engine_rules_and_path_inference(self) -> None:
        pid = str(uuid4())
        path = f"/api/v1/projects/{pid}/reports/generate"
        self.assertEqual(infer_module_from_path(path), "reports")
        self.assertEqual(infer_project_id_from_path(path), pid)

        diag_analysis = diagnose_error(
            module="reports",
            http_status=400,
            error_code="validation_error",
            error_message="Calcule primeiro a Análise Financeira antes de gerar o relatório BFA.",
            endpoint=path,
        )
        self.assertEqual(diag_analysis["error_category"], "missing_prerequisites")
        self.assertIn("Análise Financeira", diag_analysis["client_message_pt"])

        diag_pdf_500 = diagnose_error(
            module="reports",
            http_status=500,
            error_code="internal_error",
            error_message="OSError: wkhtml/pdf layout failed",
            endpoint=path,
            exc_type="OSError",
        )
        self.assertEqual(diag_pdf_500["error_category"], "pdf_render_failure")
        self.assertEqual(diag_pdf_500["severity"], "critical")

    def test_error_handler_telemetry_client_endpoint_and_admin_endpoints(self) -> None:
        repo = SupabaseErrorTelemetryRepository(_FakeSupa())  # type: ignore[arg-type]
        app = Flask(__name__)
        container = SimpleNamespace(error_telemetry_repository=repo)
        app.extensions["container"] = container
        telemetry_bp.container = container  # type: ignore[attr-defined]
        admin_bp.container = container  # type: ignore[attr-defined]
        app.register_blueprint(telemetry_bp)
        app.register_blueprint(admin_bp)
        register_error_handlers(app)

        pid = str(uuid4())
        user = SimpleNamespace(id=uuid4(), email="escritorio@ao.test", full_name="Consultora AO", role=UserRole.FINANCIAL)
        admin = SimpleNamespace(id=uuid4(), email="admin@ao.test", full_name="Admin", role=UserRole.ADMIN)

        @app.before_request
        def _inject():
            if getattr(app, "_test_role", "user") == "admin":
                g.current_user = admin
            else:
                g.current_user = user

        @app.post(f"/api/v1/projects/{pid}/reports/generate")
        def _fail_report():
            raise ValidationError("Calcule primeiro a Análise Financeira antes de gerar o relatório BFA.")

        client = app.test_client()
        app._test_role = "user"  # type: ignore[attr-defined]
        r_rep = client.post(f"/api/v1/projects/{pid}/reports/generate")
        self.assertEqual(r_rep.status_code, 400)

        r_cli = client.post(
            "/api/v1/telemetry/client-error",
            json={"message": "TypeError: Cannot read properties of undefined", "page_path": f"/projects/{pid}"},
        )
        self.assertEqual(r_cli.status_code, 201)

        # Admin views cockpit summary & events
        app._test_role = "admin"  # type: ignore[attr-defined]
        r_list = client.get("/api/v1/admin/error-telemetry?status=open")
        self.assertEqual(r_list.status_code, 200)
        body = r_list.get_json()
        self.assertEqual(body["summary"]["open_count"], 2)
        self.assertEqual(body["summary"]["reports_open"], 1)
        self.assertEqual(len(body["items"]), 2)

        # Resolve first event
        err_id = body["items"][0]["id"]
        r_patch = client.patch(
            f"/api/v1/admin/error-telemetry/{err_id}",
            json={"status": "resolved", "resolution_note": "Orientação enviada ao escritório"},
        )
        self.assertEqual(r_patch.status_code, 200)
        self.assertEqual(r_patch.get_json()["item"]["status"], "resolved")


if __name__ == "__main__":
    unittest.main()
