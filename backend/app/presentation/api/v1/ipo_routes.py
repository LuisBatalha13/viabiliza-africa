"""Rotas REST do módulo autónomo ViabilizA+ IPO & Corporate Valuation."""

from __future__ import annotations

import io
from uuid import UUID

from flask import Blueprint, g, jsonify, request, send_file
from marshmallow import ValidationError as MarshmallowValidationError

from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.infrastructure.excel.ipo_financial_importer import build_historical_template_xlsx
from app.presentation.decorators.rbac import require_auth, require_roles
from app.presentation.schemas.ipo_schemas import CreateIpoMandateSchema, UpdateIpoMandateSchema

ipo_bp = Blueprint("ipo", __name__, url_prefix="/api/v1/ipo")


def _val_error(exc: MarshmallowValidationError):
    return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400


@ipo_bp.get("/catalog")
@require_auth
def get_ipo_catalog():
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    exchange = request.args.get("exchange")
    result = container.get_ipo_catalog_use_case.execute(user=g.current_user, exchange_code=exchange)
    return jsonify(result), 200


@ipo_bp.get("/mandates")
@require_auth
def list_ipo_mandates():
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    result = container.list_ipo_mandates_use_case.execute(user=g.current_user)
    return jsonify(result), 200


@ipo_bp.post("/mandates")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def create_ipo_mandate():
    try:
        data = CreateIpoMandateSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _val_error(exc)
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    result = container.create_ipo_mandate_use_case.execute(user=g.current_user, payload=data)
    return jsonify(result), 201


@ipo_bp.get("/mandates/<uuid:mandate_id>")
@require_auth
def get_ipo_mandate(mandate_id: UUID):
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    result = container.get_ipo_mandate_use_case.execute(user=g.current_user, mandate_id=mandate_id)
    return jsonify(result), 200


@ipo_bp.patch("/mandates/<uuid:mandate_id>")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def update_ipo_mandate(mandate_id: UUID):
    try:
        data = UpdateIpoMandateSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _val_error(exc)
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    result = container.update_ipo_mandate_use_case.execute(user=g.current_user, mandate_id=mandate_id, payload=data)
    return jsonify(result), 200


@ipo_bp.post("/mandates/<uuid:mandate_id>/calculate")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def calculate_ipo_mandate(mandate_id: UUID):
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    result = container.calculate_ipo_valuation_use_case.execute(user=g.current_user, mandate_id=mandate_id)
    return jsonify(result), 200


@ipo_bp.get("/mandates/<uuid:mandate_id>/export")
@require_auth
def export_ipo_deliverable(mandate_id: UUID):
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    doc_type = request.args.get("doc_type", "valuation_10ch")
    fmt = request.args.get("format", "pdf")
    language = request.args.get("language", "pt")
    raw, mimetype, filename = container.export_ipo_deliverable_use_case.execute(
        user=g.current_user,
        mandate_id=mandate_id,
        doc_type=doc_type,
        fmt=fmt,
        language=language,
    )
    return send_file(io.BytesIO(raw), mimetype=mimetype, as_attachment=True, download_name=filename)


@ipo_bp.get("/projects/<uuid:project_id>/mandate")
@require_auth
def get_project_ipo_mandate(project_id: UUID):
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    result = container.get_project_ipo_mandate_use_case.execute(
        user=g.current_user,
        project_id=project_id,
    )
    return jsonify(result), 200


@ipo_bp.get("/projects/<uuid:project_id>/export")
@require_auth
def export_project_ipo_deliverable(project_id: UUID):
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    exchange_code = request.args.get("exchange", "BODIVA")
    doc_type = request.args.get("doc_type", "valuation_10ch")
    fmt = request.args.get("format", "pdf")
    language = request.args.get("language", "pt")
    raw, mimetype, filename = container.export_project_ipo_valuation_use_case.execute(
        user=g.current_user,
        project_id=project_id,
        exchange_code=exchange_code,
        doc_type=doc_type,
        fmt=fmt,
        language=language,
    )
    return send_file(io.BytesIO(raw), mimetype=mimetype, as_attachment=True, download_name=filename)


@ipo_bp.get("/historical-template")
@require_auth
def download_historical_template():
    currency = request.args.get("currency", "AOA")
    raw = build_historical_template_xlsx(currency=currency)
    return send_file(
        io.BytesIO(raw),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="template_historico_ipo_3_5_anos.xlsx",
    )


@ipo_bp.post("/mandates/<uuid:mandate_id>/import-financials")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def import_mandate_historical_financials(mandate_id: UUID):
    if "file" not in request.files:
        return jsonify({"error": {"code": "validation_error", "message": "Ficheiro Excel (.xlsx) ou CSV em falta"}}), 400
    f = request.files["file"]
    from app.infrastructure.security.input_sanitizers import read_upload_bounded

    try:
        raw_bytes = read_upload_bounded(f, max_bytes=8 * 1024 * 1024)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    result = container.import_historical_financials_use_case.execute(
        user=g.current_user,
        mandate_id=mandate_id,
        filename=f.filename or "historico.xlsx",
        raw_bytes=raw_bytes,
    )
    return jsonify(result), 200


@ipo_bp.get("/mandates/<uuid:mandate_id>/dataroom")
@require_auth
def list_mandate_dataroom(mandate_id: UUID):
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    result = container.list_ipo_dataroom_use_case.execute(user=g.current_user, mandate_id=mandate_id)
    return jsonify(result), 200


@ipo_bp.post("/mandates/<uuid:mandate_id>/dataroom/upload")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def upload_mandate_dataroom_file(mandate_id: UUID):
    if "file" not in request.files:
        return jsonify({"error": {"code": "validation_error", "message": "Ficheiro em falta no pedido"}}), 400
    f = request.files["file"]
    from app.infrastructure.security.input_sanitizers import read_upload_bounded

    try:
        raw_bytes = read_upload_bounded(f, max_bytes=12 * 1024 * 1024)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    checklist_code = request.form.get("checklist_code")
    folder = request.form.get("folder")
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    result = container.upload_ipo_dataroom_file_use_case.execute(
        user=g.current_user,
        mandate_id=mandate_id,
        filename=f.filename or "documento.pdf",
        content_type=f.mimetype or "application/pdf",
        raw_bytes=raw_bytes,
        checklist_code=checklist_code,
        folder=folder,
    )
    return jsonify(result), 201


@ipo_bp.get("/mandates/<uuid:mandate_id>/dataroom/<uuid:file_id>/download")
@require_auth
def download_mandate_dataroom_file(mandate_id: UUID, file_id: UUID):
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    raw, mimetype, filename = container.download_ipo_dataroom_file_use_case.execute(
        user=g.current_user,
        mandate_id=mandate_id,
        file_id=file_id,
    )
    return send_file(io.BytesIO(raw), mimetype=mimetype, as_attachment=True, download_name=filename)


@ipo_bp.delete("/mandates/<uuid:mandate_id>/dataroom/<uuid:file_id>")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def delete_mandate_dataroom_file(mandate_id: UUID, file_id: UUID):
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    container.delete_ipo_dataroom_file_use_case.execute(
        user=g.current_user,
        mandate_id=mandate_id,
        file_id=file_id,
    )
    return jsonify({"deleted": True}), 200


@ipo_bp.get("/mandates/<uuid:mandate_id>/dataroom/export-zip")
@require_auth
def export_mandate_dataroom_zip(mandate_id: UUID):
    container: Container = ipo_bp.container  # type: ignore[attr-defined]
    language = request.args.get("language", "pt")
    raw, mimetype, filename = container.export_ipo_dataroom_zip_use_case.execute(
        user=g.current_user,
        mandate_id=mandate_id,
        language=language,
    )
    return send_file(io.BytesIO(raw), mimetype=mimetype, as_attachment=True, download_name=filename)
