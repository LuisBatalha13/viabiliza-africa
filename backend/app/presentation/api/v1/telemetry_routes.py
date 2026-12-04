"""Rotas de telemetria proactiva para erros capturados no frontend."""

from __future__ import annotations

from flask import Blueprint, g, jsonify, request

from app.di.container import Container
from app.domain.services.error_remediation_engine import (
    diagnose_error,
    infer_module_from_path,
    infer_project_id_from_path,
)

telemetry_bp = Blueprint("telemetry", __name__, url_prefix="/api/v1/telemetry")


@telemetry_bp.post("/client-error")
def report_client_error():
    """Recebe excepções de UI / navegador para visibilidade imediata no Computador de Bordo."""
    body = request.get_json(silent=True) or {}
    msg = str(body.get("message") or "").strip()
    if not msg:
        return jsonify({"recorded": False}), 200

    page_path = str(body.get("page_path") or "/")[:300]
    module = infer_module_from_path(page_path, explicit_module=body.get("module") or "frontend")
    project_id = body.get("project_id") or infer_project_id_from_path(page_path)
    stack = str(body.get("stack") or "")[:2500] or None

    diagnosis = diagnose_error(
        module="frontend" if module == "system" else module,
        http_status=int(body.get("http_status") or 500),
        error_code=str(body.get("code") or "client_runtime_error")[:60],
        error_message=msg,
        endpoint=page_path,
        exc_type=str(body.get("error_name") or "ClientError"),
    )

    container: Container = telemetry_bp.container  # type: ignore[attr-defined]
    current_user = getattr(g, "current_user", None)
    try:
        container.error_telemetry_repository.record_event(
            {
                "user_id": current_user.id if current_user else None,
                "user_email": current_user.email if current_user else None,
                "user_name": current_user.full_name if current_user else None,
                "user_role": current_user.role.value if current_user else None,
                "project_id": project_id,
                "module": module,
                "error_category": diagnosis["error_category"],
                "severity": diagnosis["severity"],
                "http_status": body.get("http_status") or 500,
                "http_method": "CLIENT",
                "endpoint": page_path,
                "error_code": str(body.get("code") or "client_runtime_error")[:60],
                "error_message": msg[:1500],
                "error_details": body.get("details") if isinstance(body.get("details"), dict) else {},
                "stack_excerpt": stack,
                "root_cause_pt": diagnosis["root_cause_pt"],
                "suggested_fix_pt": diagnosis["suggested_fix_pt"],
                "client_message_pt": diagnosis["client_message_pt"],
            }
        )
    except Exception:
        return jsonify({"recorded": False}), 200

    return jsonify({"recorded": True}), 201
