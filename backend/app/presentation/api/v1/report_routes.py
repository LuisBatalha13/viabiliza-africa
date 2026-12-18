from io import BytesIO
from uuid import UUID

from flask import Blueprint, g, jsonify, request, send_file
from marshmallow import ValidationError as MarshmallowValidationError

from app.di.container import Container
from app.domain.catalog.report_cover_catalog import COVER_MODELS, DIVIDER_PRESETS
from app.domain.enums.report_deliverable import ReportDeliverable
from app.domain.enums.report_template import ReportTemplate
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import ValidationError
from app.presentation.decorators.rbac import require_auth, require_roles
from app.presentation.schemas.report_schemas import (
    GenerateReportSchema,
    ReportBrandingSchema,
    SendReportEmailSchema,
    ShareReportWhatsAppSchema,
    SubmitBankReportSchema,
)
from app.presentation.serializers import to_dict


reports_bp = Blueprint("reports", __name__)


def _validation_error(exc: MarshmallowValidationError):
    return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400


@reports_bp.get("/api/v1/projects/<uuid:project_id>/reports/prerequisites")
@require_auth
def check_report_prerequisites(project_id: UUID):
    """Lista pré-requisitos em falta antes de gerar relatório."""
    container: Container = reports_bp.container  # type: ignore[attr-defined]
    report_type = request.args.get("report_type", "international")
    currency = request.args.get("currency")
    result = container.check_report_prerequisites_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        report_type=report_type,
        currency=currency,
    )
    return jsonify(result), 200


@reports_bp.put("/api/v1/projects/<uuid:project_id>/reports/branding")
@require_auth
def update_report_branding(project_id: UUID):
    """Guarda identidade da consultoria, licença, logótipos e imagens personalizadas do relatório."""
    try:
        data = ReportBrandingSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = reports_bp.container  # type: ignore[attr-defined]
    result = container.update_report_branding_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        branding=data,
    )
    return jsonify(result), 200


@reports_bp.get("/api/v1/projects/<uuid:project_id>/reports")
@require_auth
def list_reports(project_id: UUID):
    try:
        limit = min(max(int(request.args.get("limit", 20)), 1), 100)
        offset = max(int(request.args.get("offset", 0)), 0)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Parâmetros limit/offset devem ser inteiros válidos.") from exc
    container: Container = reports_bp.container  # type: ignore[attr-defined]
    result = container.list_reports_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        limit=limit,
        offset=offset,
    )
    return jsonify(result), 200


@reports_bp.post("/api/v1/projects/<uuid:project_id>/reports")
@require_auth
def generate_report(project_id: UUID):
    """UC28/UC29/UC30 — Gerar relatório PDF."""
    try:
        data = GenerateReportSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = reports_bp.container  # type: ignore[attr-defined]
    result = container.generate_report_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        report_type=data["report_type"],
        language=data["language"],
        currency=data.get("currency"),
        print_optimized=data.get("print_optimized", False),
        template_style=data.get("template_style", "classic"),
        cover_style=data.get("cover_style"),
        divider_presets=data.get("divider_presets"),
        deliverable_format=data.get("deliverable_format", "feasibility_study"),
        include_teacher_guide=data.get("include_teacher_guide", True),
    )
    return jsonify(to_dict(result)), 201


@reports_bp.get("/api/v1/reports/templates")
@require_auth
def list_report_templates():
    """Lista os modelos visuais, capas (Standard/Premium), divisores e finalidades disponíveis."""
    return jsonify({
        "items": [t.preview_meta() for t in ReportTemplate],
        "deliverables": [d.meta() for d in ReportDeliverable],
        "cover_models": COVER_MODELS,
        "divider_presets": DIVIDER_PRESETS,
    }), 200


@reports_bp.get("/api/v1/projects/<uuid:project_id>/reports/<uuid:report_id>")
@require_auth
def get_report(project_id: UUID, report_id: UUID):
    container: Container = reports_bp.container  # type: ignore[attr-defined]
    result = container.get_report_use_case.execute(
        actor_id=g.current_user.id, project_id=project_id, report_id=report_id
    )
    return jsonify(to_dict(result)), 200


@reports_bp.get("/api/v1/projects/<uuid:project_id>/reports/<uuid:report_id>/download")
@require_auth
def download_report(project_id: UUID, report_id: UUID):
    fmt = (request.args.get("format") or "pdf").lower().strip()
    if fmt not in ("pdf", "docx", "xlsx", "pptx", "teaser_pdf"):
        return jsonify({"error": {"code": "validation_error", "message": "Formato inválido. Use 'pdf', 'teaser_pdf', 'docx', 'pptx' ou 'xlsx'."}}), 400
    container: Container = reports_bp.container  # type: ignore[attr-defined]
    content, filename, _ = container.download_report_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        report_id=report_id,
        inline=False,
        file_format=fmt,
    )
    if fmt == "docx":
        mimetype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif fmt == "pptx":
        mimetype = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    elif fmt == "xlsx":
        mimetype = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        mimetype = "application/pdf"
    return send_file(
        BytesIO(content),
        mimetype=mimetype,
        as_attachment=True,
        download_name=filename,
    )


@reports_bp.get("/api/v1/projects/<uuid:project_id>/reports/<uuid:report_id>/print")
@require_auth
def print_report(project_id: UUID, report_id: UUID):
    """UC06 — Impressão com registo em auditoria (inline PDF)."""
    container: Container = reports_bp.container  # type: ignore[attr-defined]
    content, filename = container.print_report_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        report_id=report_id,
    )
    return send_file(
        BytesIO(content),
        mimetype="application/pdf",
        as_attachment=False,
        download_name=filename,
    )


@reports_bp.post("/api/v1/projects/<uuid:project_id>/reports/<uuid:report_id>/send-email")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def send_report_email(project_id: UUID, report_id: UUID):
    """UC31 — Enviar relatório por email."""
    try:
        data = SendReportEmailSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = reports_bp.container  # type: ignore[attr-defined]
    result = container.send_report_email_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        report_id=report_id,
        to_email=data["to_email"],
        subject=data.get("subject"),
        message=data.get("message"),
    )
    return jsonify(result), 200


@reports_bp.post("/api/v1/projects/<uuid:project_id>/reports/<uuid:report_id>/share-whatsapp")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def share_whatsapp(project_id: UUID, report_id: UUID):
    """UC32 — Partilhar por WhatsApp (link 7 dias)."""
    try:
        data = ShareReportWhatsAppSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = reports_bp.container  # type: ignore[attr-defined]
    result = container.share_report_whatsapp_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        report_id=report_id,
        phone=data.get("phone"),
    )
    return jsonify(result), 200


@reports_bp.post("/api/v1/projects/<uuid:project_id>/reports/<uuid:report_id>/submit-bank")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def submit_to_bank(project_id: UUID, report_id: UUID):
    """UC34 — Enviar para banco via API."""
    try:
        data = SubmitBankReportSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = reports_bp.container  # type: ignore[attr-defined]
    result = container.submit_report_to_bank_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        report_id=report_id,
        bank_code=data["bank_code"],
    )
    return jsonify(to_dict(result)), 200


@reports_bp.get("/api/v1/reports/share/<token>")
def download_shared_report(token: str):
    """Download público via link temporário (UC32)."""
    container: Container = reports_bp.container  # type: ignore[attr-defined]
    content, filename = container.get_shared_report_use_case.execute(token=token)
    return send_file(
        BytesIO(content),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )
