"""Rotas REST do ViabilizA+ Model Validation Lab (/api/v1/validation)."""

from __future__ import annotations

import io
from uuid import UUID

from flask import Blueprint, g, jsonify, request, send_file

from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.presentation.decorators.rbac import require_auth, require_roles

validation_bp = Blueprint("validation", __name__, url_prefix="/api/v1/validation")


@validation_bp.post("/run")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def run_validation_lab():
    container: Container = validation_bp.container  # type: ignore[attr-defined]
    payload = request.get_json(silent=True) or {}
    result = container.run_validation_lab_use_case.execute(
        user=g.current_user,
        payload=payload,
    )
    return jsonify(result), 201


@validation_bp.get("/runs")
@require_auth
def list_validation_runs():
    container: Container = validation_bp.container  # type: ignore[attr-defined]
    limit_raw = request.args.get("limit", "30")
    try:
        limit = int(limit_raw)
    except ValueError:
        limit = 30
    rows = container.list_validation_runs_use_case.execute(
        user=g.current_user,
        limit=limit,
    )
    return jsonify({"runs": rows}), 200


@validation_bp.get("/runs/<uuid:validation_id>")
@require_auth
def get_validation_run(validation_id: UUID):
    container: Container = validation_bp.container  # type: ignore[attr-defined]
    run = container.get_validation_run_use_case.execute(
        user=g.current_user,
        validation_id=validation_id,
    )
    return jsonify(run), 200


@validation_bp.post("/runs/<uuid:validation_id>/reconcile-csv")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def reconcile_external_validation_csv(validation_id: UUID):
    if "file" not in request.files:
        return jsonify({"error": {"code": "validation_error", "message": "Ficheiro CSV em falta no pedido."}}), 400
    f = request.files["file"]
    ext_source = str(request.form.get("external_source") or "stata_csv").strip()
    from app.infrastructure.security.input_sanitizers import read_upload_bounded

    try:
        csv_bytes = read_upload_bounded(f, max_bytes=6 * 1024 * 1024)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    container: Container = validation_bp.container  # type: ignore[attr-defined]
    updated = container.reconcile_external_validation_csv_use_case.execute(
        user=g.current_user,
        validation_id=validation_id,
        csv_bytes=csv_bytes,
        external_source=ext_source,
    )
    return jsonify(updated), 200


@validation_bp.get("/runs/<uuid:validation_id>/bundle.zip")
@require_auth
def download_validation_bundle(validation_id: UUID):
    container: Container = validation_bp.container  # type: ignore[attr-defined]
    raw, mimetype, filename = container.export_validation_script_bundle_use_case.execute(
        user=g.current_user,
        validation_id=validation_id,
    )
    return send_file(io.BytesIO(raw), mimetype=mimetype, as_attachment=True, download_name=filename)


@validation_bp.get("/runs/<uuid:validation_id>/audit-workbook.xlsx")
@require_auth
def download_validation_audit_workbook(validation_id: UUID):
    container: Container = validation_bp.container  # type: ignore[attr-defined]
    raw, mimetype, filename = container.export_validation_excel_workbook_use_case.execute(
        user=g.current_user,
        validation_id=validation_id,
    )
    return send_file(io.BytesIO(raw), mimetype=mimetype, as_attachment=True, download_name=filename)


@validation_bp.get("/runs/<uuid:validation_id>/report.pdf")
@require_auth
def download_validation_report_pdf(validation_id: UUID):
    container: Container = validation_bp.container  # type: ignore[attr-defined]
    language = request.args.get("language", "pt")
    raw, mimetype, filename = container.export_validation_report_pdf_use_case.execute(
        user=g.current_user,
        validation_id=validation_id,
        language=language,
    )
    return send_file(io.BytesIO(raw), mimetype=mimetype, as_attachment=True, download_name=filename)
