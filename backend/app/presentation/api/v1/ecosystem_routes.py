"""API V1 do Ecossistema de Parcerias: Piloto 90 Dias, Certificações EAC/CCI/OEAng, Turmas & Split Formação/Certificação."""

from __future__ import annotations

import re
from uuid import UUID

from flask import Blueprint, g, jsonify, request

from app.di.container import Container
from app.domain.catalog.ecosystem_programs import (
    CERTIFICATION_PROGRAMS,
    DEFAULT_PILOT_90D_MILESTONES,
    ELIGIBLE_JOINT_REVENUE_STREAMS,
)
from app.domain.enums.user_role import UserRole
from app.presentation.decorators.rbac import require_auth, require_roles

ecosystem_bp = Blueprint("ecosystem", __name__, url_prefix="/api/v1")

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@ecosystem_bp.get("/ecosystem/programs")
def list_ecosystem_programs():
    """Catálogo público de programas de certificação e regras estritas de receita conjunta."""
    return (
        jsonify(
            {
                "certification_programs": CERTIFICATION_PROGRAMS,
                "eligible_joint_revenue_streams": ELIGIBLE_JOINT_REVENUE_STREAMS,
                "pilot_90d_template": DEFAULT_PILOT_90D_MILESTONES,
            }
        ),
        200,
    )


@ecosystem_bp.get("/public/certificates/<string:code_or_hash>")
def verify_public_certificate(code_or_hash: str):
    """Verificação pública por código ou hash SHA-256 de Certificados EAC, CCI, OEAng e Academia."""
    container: Container = ecosystem_bp.container  # type: ignore[attr-defined]
    cert = container.ecosystem_repository.find_certification_public(code_or_hash)
    if cert is None:
        return (
            jsonify(
                {
                    "valid": False,
                    "error": {"code": "not_found", "message": "Certificado não encontrado na base oficial."},
                }
            ),
            404,
        )
    return jsonify({"valid": cert.get("status") == "issued", "certificate": cert}), 200


_PUBLIC_COHORT_FIELDS = (
    "id",
    "university_name",
    "cohort_code",
    "course_name",
    "country",
    "student_seats_total",
    "status",
    "start_date",
    "end_date",
)


@ecosystem_bp.get("/ecosystem/academia/overview")
@require_auth
def get_academia_ecosystem_overview():
    """Resumo para docentes e estudantes na página Academia (sem PII de docentes/notas internas)."""
    container: Container = ecosystem_bp.container  # type: ignore[attr-defined]
    cohorts = container.ecosystem_repository.list_cohorts()
    certs = container.ecosystem_repository.list_certifications()
    safe_cohorts = [
        {k: c.get(k) for k in _PUBLIC_COHORT_FIELDS if k in c}
        for c in (cohorts.get("items") or [])
        if isinstance(c, dict)
    ]
    return (
        jsonify(
            {
                "migration_required": bool(cohorts.get("migration_required") or certs.get("migration_required")),
                "cohorts": safe_cohorts,
                "certifications_count": certs.get("total", 0),
                "programs": CERTIFICATION_PROGRAMS,
            }
        ),
        200,
    )


@ecosystem_bp.get("/admin/ecosystem/overview")
@require_roles(UserRole.ADMIN)
def admin_ecosystem_overview():
    container: Container = ecosystem_bp.container  # type: ignore[attr-defined]
    eco = container.ecosystem_repository
    partnership_id = (request.args.get("partnership_id") or "").strip() or None

    pilot = eco.list_pilot_milestones(partnership_id=partnership_id)
    certs = eco.list_certifications()
    cohorts = eco.list_cohorts()
    splits = eco.list_revenue_splits(partnership_id=partnership_id)
    partners = container.partnerships_repository.list_partnerships(limit=120)

    return (
        jsonify(
            {
                "migration_required": bool(
                    pilot.get("migration_required")
                    or certs.get("migration_required")
                    or cohorts.get("migration_required")
                    or splits.get("migration_required")
                ),
                "partnerships": partners.get("items") or [],
                "pilot_milestones": pilot.get("items") or [],
                "certifications": certs.get("items") or [],
                "cohorts": cohorts.get("items") or [],
                "revenue_splits": splits.get("items") or [],
                "revenue_totals_by_currency": splits.get("totals_by_currency") or {},
                "programs": CERTIFICATION_PROGRAMS,
                "eligible_streams": ELIGIBLE_JOINT_REVENUE_STREAMS,
            }
        ),
        200,
    )


@ecosystem_bp.post("/admin/ecosystem/pilot/seed/<uuid:partnership_id>")
@require_roles(UserRole.ADMIN)
def admin_seed_pilot_90d(partnership_id: UUID):
    container: Container = ecosystem_bp.container  # type: ignore[attr-defined]
    res = container.ecosystem_repository.seed_pilot_90d(partnership_id)
    return jsonify(res), 201


@ecosystem_bp.patch("/admin/ecosystem/pilot/<uuid:milestone_id>")
@require_roles(UserRole.ADMIN)
def admin_update_pilot_milestone(milestone_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = ecosystem_bp.container  # type: ignore[attr-defined]
    updated = container.ecosystem_repository.update_pilot_milestone(milestone_id, body)
    if updated is None:
        return jsonify({"error": {"code": "not_found", "message": "Marco do piloto não encontrado."}}), 404
    return jsonify({"item": updated}), 200


@ecosystem_bp.post("/admin/ecosystem/certifications")
@require_roles(UserRole.ADMIN)
def admin_issue_certification():
    body = request.get_json(silent=True) or {}
    name = str(body.get("holder_name") or "").strip()
    email = str(body.get("holder_email") or "").strip().lower()
    if len(name) < 2 or not _EMAIL_RE.match(email):
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Indique nome completo e e-mail válido do candidato.",
                    }
                }
            ),
            400,
        )
    container: Container = ecosystem_bp.container  # type: ignore[attr-defined]
    try:
        item = container.ecosystem_repository.issue_certification(body, created_by=g.current_user.id)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    return jsonify({"item": item}), 201


@ecosystem_bp.patch("/admin/ecosystem/certifications/<uuid:cert_id>")
@require_roles(UserRole.ADMIN)
def admin_update_certification(cert_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = ecosystem_bp.container  # type: ignore[attr-defined]
    updated = container.ecosystem_repository.update_certification(cert_id, body)
    if updated is None:
        return jsonify({"error": {"code": "not_found", "message": "Certificado não encontrado."}}), 404
    return jsonify({"item": updated}), 200


@ecosystem_bp.post("/admin/ecosystem/cohorts")
@require_roles(UserRole.ADMIN)
def admin_create_cohort():
    body = request.get_json(silent=True) or {}
    univ = str(body.get("university_name") or "").strip()
    course = str(body.get("course_name") or "").strip()
    lecturer = str(body.get("lecturer_name") or "").strip()
    email = str(body.get("lecturer_email") or "").strip().lower()
    if len(univ) < 2 or len(course) < 2 or len(lecturer) < 2 or not _EMAIL_RE.match(email):
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Universidade, disciplina, nome e e-mail do docente são obrigatórios.",
                    }
                }
            ),
            400,
        )
    container: Container = ecosystem_bp.container  # type: ignore[attr-defined]
    item = container.ecosystem_repository.create_cohort(body, created_by=g.current_user.id)
    return jsonify({"item": item}), 201


@ecosystem_bp.patch("/admin/ecosystem/cohorts/<uuid:cohort_id>")
@require_roles(UserRole.ADMIN)
def admin_update_cohort(cohort_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = ecosystem_bp.container  # type: ignore[attr-defined]
    updated = container.ecosystem_repository.update_cohort(cohort_id, body)
    if updated is None:
        return jsonify({"error": {"code": "not_found", "message": "Turma académica não encontrada."}}), 404
    return jsonify({"item": updated}), 200


@ecosystem_bp.post("/admin/ecosystem/revenue-splits")
@require_roles(UserRole.ADMIN)
def admin_record_revenue_split():
    """Regista partilha EXCLUSIVA de Formação ou Certificação Conjunta (80/10/10)."""
    body = request.get_json(silent=True) or {}
    desc = str(body.get("description") or "").strip()
    if len(desc) < 3:
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Indique a descrição da acção de formação ou certificação.",
                    }
                }
            ),
            400,
        )
    container: Container = ecosystem_bp.container  # type: ignore[attr-defined]
    try:
        item = container.ecosystem_repository.record_joint_revenue_split(
            body, created_by=g.current_user.id
        )
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    return jsonify({"item": item}), 201
