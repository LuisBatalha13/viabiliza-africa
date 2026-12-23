"""Rotas HTTP independentes do Módulo de Inteligência de Importações (INE/AGT)."""

from __future__ import annotations

import csv
from decimal import Decimal
import io
from uuid import UUID

from flask import Blueprint, Response, g, jsonify, request
from marshmallow import ValidationError as MarshmallowValidationError

from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.presentation.api.input_parsers import parse_int_param
from app.presentation.decorators.rbac import require_auth, require_roles
from app.presentation.schemas.import_schemas import (
    CreateImportAlertRuleSchema,
    UpdateImportAlertStatusSchema,
    UpsertImportStatisticSchema,
)

imports_bp = Blueprint("imports", __name__, url_prefix="/api/v1/imports")


def _val_err(exc: MarshmallowValidationError):
    return jsonify({"error": {"code": "validation_error", "details": exc.messages}}), 400


@imports_bp.get("/dashboard")
@require_auth
def get_import_dashboard():
    """Dashboard independente: KPIs macro INE, SCR/IMI, ranking pressão e radar Agro-Indústria."""
    container: Container = imports_bp.container  # type: ignore[attr-defined]
    result = container.get_import_dashboard_use_case.execute(
        actor_id=g.current_user.id,
        source=request.args.get("source") or None,
        category_code=request.args.get("category_code") or None,
        province=request.args.get("province") or None,
    )
    return jsonify(result), 200


@imports_bp.get("/statistics")
@require_auth
def list_import_statistics():
    container: Container = imports_bp.container  # type: ignore[attr-defined]
    result = container.list_import_statistics_use_case.execute(
        category_code=request.args.get("category_code") or None,
        period=request.args.get("period") or None,
        source=request.args.get("source") or None,
        limit=parse_int_param(request.args.get("limit"), "limit", default=120, min_val=1, max_val=300) or 120,
    )
    return jsonify(result), 200


@imports_bp.post("/statistics")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def upsert_import_statistic():
    try:
        data = UpsertImportStatisticSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _val_err(exc)

    container: Container = imports_bp.container  # type: ignore[attr-defined]
    saved = container.upsert_import_statistic_use_case.execute(
        actor_id=g.current_user.id,
        data=data,
    )
    return jsonify(saved), 201


@imports_bp.post("/statistics/upload")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def bulk_upload_import_statistics():
    if "file" not in request.files:
        return jsonify({"error": {"code": "validation_error", "message": "Ficheiro CSV/XLSX em falta"}}), 400
    f = request.files["file"]
    dry_run = request.args.get("dry_run", "false").lower() == "true"
    from app.infrastructure.security.input_sanitizers import read_upload_bounded

    try:
        raw_bytes = read_upload_bounded(f, max_bytes=10 * 1024 * 1024)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    container: Container = imports_bp.container  # type: ignore[attr-defined]
    result = container.bulk_import_statistics_file_use_case.execute(
        actor_id=g.current_user.id,
        filename=f.filename or "ine_import.csv",
        raw_bytes=raw_bytes,
        dry_run=dry_run,
    )
    return jsonify(result), 200


@imports_bp.get("/statistics/template.csv")
@require_auth
def download_import_template_csv():
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(
        [
            "category_code",
            "hs_code",
            "product_label",
            "period",
            "period_type",
            "period_date",
            "import_value_aoa",
            "import_value_usd",
            "structure_pct",
            "yoy_growth",
            "source",
            "source_document",
            "data_status",
        ]
    )
    writer.writerow(
        [
            "alimentares",
            "100630",
            "Arroz semibranqueado",
            "2026-11",
            "monthly",
            "2026-11-01",
            "112400000000",
            "122500000",
            "8.45",
            "29.80",
            "INE",
            "Folha de Informação Rápida INE - Nov/2026",
            "preliminary",
        ]
    )
    return Response(
        buf.getvalue().encode("utf-8-sig"),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="modelo_ine_agt_importacoes.csv"'},
    )


@imports_bp.get("/export.csv")
@require_auth
def export_import_radar_csv():
    container: Container = imports_bp.container  # type: ignore[attr-defined]
    dash = container.get_import_dashboard_use_case.execute(actor_id=g.current_user.id)
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(
        [
            "Ranking",
            "Codigo",
            "Categoria INE",
            "Periodo",
            "Importacao Anualizada AOA",
            "Importacao Anualizada USD",
            "ICS (%)",
            "Crescimento Homologo (%)",
            "ITI 3M (%)",
            "SCR Liquido (%)",
            "IMI Lacuna (%)",
            "Score Pressao",
            "Projectos Activos",
        ]
    )
    for row in dash.get("categories", []):
        writer.writerow(
            [
                row["pressure_rank"],
                row["category_code"],
                row["name_pt"],
                row["latest_period"],
                row["annualized_import_aoa"],
                row["annualized_import_usd"],
                row["ics_pct"],
                row["yoy_growth_pct"],
                row["iti_pct"],
                row["scr_net_pct"],
                row["imi_pct"],
                row["pressure_score"],
                row["projects_count"],
            ]
        )
    return Response(
        buf.getvalue().encode("utf-8-sig"),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="radar_importacoes_viabiliza.csv"'},
    )


@imports_bp.post("/alerts/evaluate")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.BANK)
def evaluate_import_alerts():
    """Botão de acção: avalia lacunas, pontos cegos e concentrações e envia alertas."""
    body = request.get_json(silent=True) or {}
    notify = bool(body.get("notify_subscribers", True))
    container: Container = imports_bp.container  # type: ignore[attr-defined]
    result = container.evaluate_import_alerts_use_case.execute(
        actor_id=g.current_user.id,
        notify_subscribers=notify,
    )
    return jsonify(result), 200


@imports_bp.patch("/alerts/<uuid:alert_id>/status")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL, UserRole.BANK)
def update_import_alert_status(alert_id: UUID):
    try:
        data = UpdateImportAlertStatusSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _val_err(exc)

    container: Container = imports_bp.container  # type: ignore[attr-defined]
    updated = container.update_import_alert_status_use_case.execute(
        actor_id=g.current_user.id,
        alert_id=alert_id,
        status=data["status"],
    )
    return jsonify(updated), 200


@imports_bp.post("/alert-rules")
@require_auth
def create_import_alert_rule():
    try:
        data = CreateImportAlertRuleSchema().load(request.get_json() or {})
    except MarshmallowValidationError as exc:
        return _val_err(exc)

    container: Container = imports_bp.container  # type: ignore[attr-defined]
    rule = container.manage_import_alert_rule_use_case.create(
        actor_id=g.current_user.id,
        rule_type=data["rule_type"],
        category_code=data.get("category_code"),
        province=data.get("province"),
        threshold_value=Decimal(str(data["threshold_value"])),
        notify_in_app=bool(data.get("notify_in_app", True)),
    )
    return jsonify(rule), 201


@imports_bp.patch("/alert-rules/<uuid:rule_id>/toggle")
@require_auth
def toggle_import_alert_rule(rule_id: UUID):
    body = request.get_json(silent=True) or {}
    is_active = bool(body.get("is_active", True))
    container: Container = imports_bp.container  # type: ignore[attr-defined]
    rule = container.manage_import_alert_rule_use_case.toggle(
        actor_id=g.current_user.id,
        rule_id=rule_id,
        is_active=is_active,
    )
    return jsonify(rule), 200


@imports_bp.delete("/alert-rules/<uuid:rule_id>")
@require_auth
def delete_import_alert_rule(rule_id: UUID):
    container: Container = imports_bp.container  # type: ignore[attr-defined]
    container.manage_import_alert_rule_use_case.delete(
        actor_id=g.current_user.id,
        rule_id=rule_id,
    )
    return jsonify({"deleted": True}), 200
