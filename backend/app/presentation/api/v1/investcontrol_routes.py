"""Rotas REST do Terminal ViabilizA+InvestControl 360 (PIPM / Pós-Aprovação)."""

from __future__ import annotations

from decimal import Decimal
from io import BytesIO
from uuid import UUID

from flask import Blueprint, g, jsonify, request, send_file
from marshmallow import ValidationError as MarshmallowValidationError

from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.presentation.decorators.rbac import require_auth, require_roles
from app.presentation.schemas.investcontrol_schemas import (
    ActivateInvestControlSchema,
    CreateChangeRequestSchema,
    DecideChangeRequestSchema,
    LogMeasurementSchema,
    SimulateChangeRequestSchema,
)

investcontrol_bp = Blueprint("investcontrol", __name__)


def _validation_error(exc: MarshmallowValidationError):
    return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400


@investcontrol_bp.get("/api/v1/investcontrol/portfolio")
@require_auth
def list_investcontrol_portfolio():
    """Portefólio consolidado para o Terminal ViabilizA+InvestControl 360."""
    container: Container = investcontrol_bp.container  # type: ignore[attr-defined]
    res = container.list_investcontrol_portfolio_use_case.execute(actor_id=g.current_user.id)
    return jsonify(res), 200


@investcontrol_bp.get("/api/v1/projects/<uuid:project_id>/investcontrol")
@require_auth
def get_project_investcontrol(project_id: UUID):
    """Cockpit completo InvestControl 360 do projecto."""
    lang = request.args.get("lang", "pt")
    container: Container = investcontrol_bp.container  # type: ignore[attr-defined]
    res = container.get_investcontrol_dashboard_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        language=lang,
    )
    return jsonify(res), 200


@investcontrol_bp.post("/api/v1/projects/<uuid:project_id>/investcontrol/activate")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def activate_investcontrol(project_id: UUID):
    """Aprova o estudo, congela a linha de base e activa o Terminal ViabilizA+InvestControl 360."""
    try:
        data = ActivateInvestControlSchema().load(request.get_json(silent=True) or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = investcontrol_bp.container  # type: ignore[attr-defined]
    res = container.approve_study_and_activate_investcontrol_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        approval_source=data["approval_source"],
        notes=data.get("notes"),
        seed_wbs_if_empty=bool(data.get("seed_wbs_if_empty", True)),
        language=request.args.get("lang", "pt"),
    )
    return jsonify(res), 201


@investcontrol_bp.post("/api/v1/projects/<uuid:project_id>/investcontrol/measurements")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def log_investcontrol_measurement(project_id: UUID):
    """Regista auto de medição físico/financeiro (EVM + WBS CAP/OPE/PRD)."""
    try:
        data = LogMeasurementSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = investcontrol_bp.container  # type: ignore[attr-defined]
    res = container.log_execution_measurement_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        wbs_code=data["wbs_code"],
        cost_code=data.get("cost_code"),
        cost_group=data["cost_group"],
        period_label=data["period_label"],
        physical_pct=Decimal(str(data["physical_pct"])),
        planned_value=Decimal(str(data["planned_value"])),
        earned_value=Decimal(str(data["earned_value"])),
        committed_amount=Decimal(str(data["committed_amount"])),
        actual_cost=Decimal(str(data["actual_cost"])),
        revenue_actual=Decimal(str(data["revenue_actual"])),
        evidence_ref=data.get("evidence_ref"),
        notes=data.get("notes"),
        task_id=data.get("task_id"),
    )
    return jsonify(res), 201


@investcontrol_bp.post("/api/v1/projects/<uuid:project_id>/investcontrol/change-requests/simulate")
@require_auth
def simulate_investcontrol_change(project_id: UUID):
    """Pré-simula impacto de um Change Order sobre VAL, TIR e DSCR."""
    try:
        data = SimulateChangeRequestSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = investcontrol_bp.container  # type: ignore[attr-defined]
    res = container.simulate_change_request_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        delta_capex=float(Decimal(str(data["delta_capex"]))),
        delta_opex_annual=float(Decimal(str(data["delta_opex_annual"]))),
        delta_days=int(data["delta_days"]),
    )
    return jsonify(res), 200


@investcontrol_bp.post("/api/v1/projects/<uuid:project_id>/investcontrol/change-requests")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER)
def create_investcontrol_change(project_id: UUID):
    """Cria pedido de alteração (Change Order) com simulação anexada."""
    try:
        data = CreateChangeRequestSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = investcontrol_bp.container  # type: ignore[attr-defined]
    res = container.create_change_request_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        request_type=data["request_type"],
        title=data["title"],
        justification=data.get("justification"),
        wbs_code=data.get("wbs_code"),
        cost_code=data.get("cost_code"),
        delta_capex=Decimal(str(data["delta_capex"])),
        delta_opex_annual=Decimal(str(data["delta_opex_annual"])),
        delta_days=int(data["delta_days"]),
    )
    return jsonify(res), 201


@investcontrol_bp.patch("/api/v1/projects/<uuid:project_id>/investcontrol/change-requests/<uuid:change_id>")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.USER, UserRole.BANK, UserRole.INVESTOR)
def decide_investcontrol_change(project_id: UUID, change_id: UUID):
    """Aprova ou rejeita pedido de alteração (Change Order)."""
    try:
        data = DecideChangeRequestSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _validation_error(exc)

    container: Container = investcontrol_bp.container  # type: ignore[attr-defined]
    res = container.decide_change_request_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        change_id=change_id,
        status=data["status"],
        decision_notes=data.get("decision_notes"),
    )
    return jsonify(res), 200


@investcontrol_bp.get("/api/v1/projects/<uuid:project_id>/investcontrol/report.pdf")
@require_auth
def download_investcontrol_pdf(project_id: UUID):
    """Exporta Relatório Executivo PDF de Performance & Execução InvestControl 360."""
    lang = request.args.get("lang", "pt")
    container: Container = investcontrol_bp.container  # type: ignore[attr-defined]
    raw, filename = container.export_investcontrol_pdf_use_case.execute(
        actor_id=g.current_user.id,
        project_id=project_id,
        language=lang,
    )
    return send_file(BytesIO(raw), mimetype="application/pdf", as_attachment=True, download_name=filename)
