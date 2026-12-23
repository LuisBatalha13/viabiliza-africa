"""API V1 Autónoma do Portal Viabiliza+Africa Summit 2028 (Auth própria, Equipas c/ Senhas, Scoring & Operações)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import wraps
import re
from uuid import UUID

from flask import Blueprint, g, jsonify, request
import jwt

from app.di.container import Container
from app.domain.catalog.partnerships_catalog import PARTNERSHIP_PROGRAM_TEMPLATES
from app.domain.catalog.summit_2028_framework import (
    SUMMIT_ALL_PERMISSIONS,
    SUMMIT_CHARTER_PILOT_BUDGET,
    SUMMIT_ROLE_DEFINITIONS,
)
from app.domain.enums.user_role import UserRole
from app.presentation.api.v1.partnership_http_helpers import (
    handle_add_attachment,
    handle_create_partnership,
    handle_download_attachment,
)

summit_bp = Blueprint("summit", __name__, url_prefix="/api/v1/summit")

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _issue_summit_token(container: Container, member: dict) -> str:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=12)
    claims = {
        "type": "summit_access",
        "sub": str(member["id"]),
        "email": member["email"],
        "full_name": member.get("full_name") or member["email"],
        "summit_role": member["summit_role"],
        "permissions": member.get("permissions") or [],
        "assigned_tracks": member.get("assigned_tracks") or ["all"],
        "iat": now,
        "exp": expires,
    }
    return jwt.encode(
        claims,
        container.config.JWT_SECRET_KEY,
        algorithm=container.config.JWT_ALGORITHM,
    )


def _resolve_summit_actor() -> dict | None:
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    token = (request.headers.get("X-Summit-Token") or "").strip()
    if token:
        try:
            claims = jwt.decode(
                token,
                container.config.JWT_SECRET_KEY,
                algorithms=[container.config.JWT_ALGORITHM],
            )
            if claims.get("type") != "summit_access":
                return None
            member = container.summit_repository.find_team_member_by_id(claims["sub"])
            if member is None or not member.get("is_active", True):
                return None
            return {
                "actor_type": "summit_member",
                "id": str(member["id"]),
                "email": member["email"],
                "full_name": member["full_name"],
                "summit_role": member["summit_role"],
                "permissions": member.get("permissions") or [],
                "assigned_tracks": member.get("assigned_tracks") or ["all"],
            }
        except jwt.PyJWTError:
            return None

    # Supervisão SaaS Admin: Administradores da plataforma têm acesso ao ambiente Summit
    current_user = getattr(g, "current_user", None)
    if current_user is not None and getattr(current_user, "role", None) == UserRole.ADMIN:
        return {
            "actor_type": "platform_admin",
            "id": str(current_user.id),
            "email": current_user.email,
            "full_name": current_user.full_name,
            "summit_role": "executive_director",
            "permissions": list(SUMMIT_ALL_PERMISSIONS),
            "assigned_tracks": ["all"],
        }
    return None


def _require_summit_permission(*required_any: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            actor = _resolve_summit_actor()
            if actor is None:
                return (
                    jsonify(
                        {
                            "error": {
                                "code": "summit_unauthorized",
                                "message": "Autenticação Summit necessária. Inicie sessão com a sua credencial de gestor do Summit 2028.",
                            }
                        }
                    ),
                    401,
                )
            if required_any:
                actor_perms = set(actor.get("permissions") or [])
                if not any(p in actor_perms for p in required_any):
                    return (
                        jsonify(
                            {
                                "error": {
                                    "code": "summit_forbidden",
                                    "message": "O seu perfil no Summit 2028 não tem permissão para esta operação.",
                                }
                            }
                        ),
                        403,
                    )
            g.summit_actor = actor
            return fn(*args, **kwargs)

        return wrapper

    return decorator


# ── Rotas Públicas do Portal Independente ────────────────────────────────────
@summit_bp.get("/charter")
def get_summit_charter():
    """Carta Estratégica pública, funções, orçamento piloto e métricas do Summit 2028."""
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    summary = container.summit_repository.get_summit_dashboard_summary()
    sponsors_res = container.summit_repository.list_sponsors()
    partners_repo = getattr(container, "partnerships_repository", None)
    pub_partners = (
        partners_repo.list_public_partners_feed(summit_sponsors=sponsors_res.get("items") or [])
        if partners_repo is not None
        else {"items": [], "total": 0}
    )
    return (
        jsonify(
            {
                "event_name": "Viabiliza+Africa Summit 2028",
                "slogan": "From Ideas to Bankable Projects · Turning African Opportunities into Real Investments",
                "candidate_hosts": ["Gaborone — Botswana", "Windhoek — Namíbia", "Luanda — Angola"],
                "role_definitions": SUMMIT_ROLE_DEFINITIONS,
                "pilot_budget": SUMMIT_CHARTER_PILOT_BUDGET,
                "partnership_programs": PARTNERSHIP_PROGRAM_TEMPLATES,
                "public_partners": pub_partners.get("items") or [],
                "public_kpis": {
                    "delegates_total": summary["kpis"]["delegates_total"],
                    "countries_represented": summary["kpis"]["countries_represented"],
                    "projects_total": summary["kpis"]["projects_total"],
                    "pipeline_capex_usd": summary["kpis"]["pipeline_capex_usd"],
                    "sponsors_count": summary["kpis"]["sponsors_count"],
                    "partners_count": pub_partners.get("total", 0),
                },
            }
        ),
        200,
    )


@summit_bp.post("/auth/login")
def summit_staff_login():
    """Login independente para equipas e gestores do Viabiliza+Africa Summit 2028."""
    body = request.get_json(silent=True) or {}
    email = str(body.get("email") or "").strip().lower()
    password = str(body.get("password") or "")
    if not _EMAIL_RE.match(email) or not password:
        return jsonify({"error": {"code": "validation_error", "message": "Credenciais inválidas."}}), 400

    container: Container = summit_bp.container  # type: ignore[attr-defined]
    limiter = getattr(container, "auth_rate_limiter", None)
    if limiter is not None:
        limiter.check("summit_login", email)
        if request.remote_addr:
            limiter.check("summit_login_ip", request.remote_addr)
    member = container.summit_repository.find_team_member_by_email(email)
    if member is None or not member.get("is_active", True):
        return jsonify({"error": {"code": "invalid_credentials", "message": "Credenciais de acesso Summit inválidas ou conta desactivada."}}), 401

    if not container.password_hasher.verify(password, str(member.get("password_hash") or "")):
        return jsonify({"error": {"code": "invalid_credentials", "message": "Credenciais de acesso Summit inválidas."}}), 401

    container.summit_repository.mark_team_login(str(member["id"]))
    token = _issue_summit_token(container, member)
    safe_member = {k: v for k, v in member.items() if k != "password_hash"}
    return jsonify({"summit_token": token, "member": safe_member}), 200


@summit_bp.post("/public/register")
def summit_public_delegate_register():
    """Inscrição pública de delegado / entidade no Portal Summit 2028."""
    body = request.get_json(silent=True) or {}
    email = str(body.get("email") or "").strip().lower()
    full_name = str(body.get("full_name") or "").strip()
    if not _EMAIL_RE.match(email) or len(full_name) < 2:
        return jsonify({"error": {"code": "validation_error", "message": "Nome completo e e-mail válido obrigatórios."}}), 400

    container: Container = summit_bp.container  # type: ignore[attr-defined]
    limiter = getattr(container, "auth_rate_limiter", None)
    if limiter is not None:
        limiter.check("summit_public_register", email)
        if request.remote_addr:
            limiter.check("summit_public_register_ip", request.remote_addr)
    try:
        reg = container.summit_repository.create_registration(body)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    return jsonify({"item": reg}), 201


@summit_bp.post("/public/submit-project")
def summit_public_project_submit():
    """Submissão pública de projecto para avaliação do Comité Técnico e de Investimento."""
    body = request.get_json(silent=True) or {}
    title = str(body.get("project_title") or "").strip()
    promoter_name = str(body.get("promoter_name") or "").strip()
    promoter_email = str(body.get("promoter_email") or "").strip().lower()
    if len(title) < 3 or len(promoter_name) < 2 or not _EMAIL_RE.match(promoter_email):
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Indique título do projecto, nome do promotor e e-mail válido.",
                    }
                }
            ),
            400,
        )
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    limiter = getattr(container, "auth_rate_limiter", None)
    if limiter is not None:
        limiter.check("summit_submit_project", promoter_email)
        if request.remote_addr:
            limiter.check("summit_submit_project_ip", request.remote_addr)
    sub = container.summit_repository.create_project_submission(body)
    return jsonify({"item": sub}), 201


@summit_bp.post("/public/apply-sponsor")
def summit_public_sponsor_apply():
    """Candidatura pública a Patrocinador (Platinum/Gold/Silver) ou Stand de Exposição."""
    body = request.get_json(silent=True) or {}
    org = str(body.get("organization_name") or "").strip()
    email = str(body.get("contact_email") or "").strip().lower()
    if len(org) < 2 or not _EMAIL_RE.match(email):
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Indique nome da organização e e-mail de contacto válido.",
                    }
                }
            ),
            400,
        )
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    limiter = getattr(container, "auth_rate_limiter", None)
    if limiter is not None:
        limiter.check("summit_apply_sponsor", email)
        if request.remote_addr:
            limiter.check("summit_apply_sponsor_ip", request.remote_addr)
    sp = container.summit_repository.create_sponsor(body)
    return jsonify({"item": sp}), 201


# ── Ambiente Autenticado do Gestor / Equipa Summit 2028 ─────────────────────
@summit_bp.get("/me")
@_require_summit_permission()
def summit_me():
    actor = g.summit_actor
    role_meta = SUMMIT_ROLE_DEFINITIONS.get(actor["summit_role"], {})
    return jsonify({"actor": actor, "role_meta": role_meta}), 200


@summit_bp.get("/dashboard")
@_require_summit_permission()
def summit_dashboard():
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    summary = container.summit_repository.get_summit_dashboard_summary()
    return (
        jsonify(
            {
                **summary,
                "actor": g.summit_actor,
                "pilot_budget": SUMMIT_CHARTER_PILOT_BUDGET,
                "role_definitions": SUMMIT_ROLE_DEFINITIONS,
            }
        ),
        200,
    )


@summit_bp.get("/registrations")
@_require_summit_permission("manage_delegates", "view_analytics")
def summit_list_registrations():
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    res = container.summit_repository.list_registrations(
        status=request.args.get("status"),
        category=request.args.get("category"),
        country=request.args.get("country"),
        search=request.args.get("search"),
    )
    return jsonify(res), 200


@summit_bp.patch("/registrations/<uuid:reg_id>")
@_require_summit_permission("manage_delegates")
def summit_update_registration(reg_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    updated = container.summit_repository.update_registration(reg_id, body)
    if updated is None:
        return jsonify({"error": {"code": "not_found", "message": "Inscrição não encontrada."}}), 404
    return jsonify({"item": updated}), 200


@summit_bp.get("/projects")
@_require_summit_permission("evaluate_projects", "manage_datarooms", "view_analytics")
def summit_list_projects():
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    res = container.summit_repository.list_projects(
        category=request.args.get("category"),
        phase=request.args.get("phase"),
        track=request.args.get("track"),
    )
    return jsonify(res), 200


@summit_bp.patch("/projects/<uuid:sub_id>/evaluate")
@_require_summit_permission("evaluate_projects", "manage_datarooms")
def summit_evaluate_project(sub_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    actor = g.summit_actor
    evaluator_id = actor["id"] if actor.get("actor_type") == "summit_member" else None
    updated = container.summit_repository.evaluate_project_submission(
        sub_id,
        body,
        evaluator_id=evaluator_id,
    )
    if updated is None:
        return jsonify({"error": {"code": "not_found", "message": "Submissão de projecto não encontrada."}}), 404
    return jsonify({"item": updated}), 200


@summit_bp.get("/sponsors")
@_require_summit_permission("manage_sponsors", "manage_budget", "view_analytics")
def summit_list_sponsors():
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    res = container.summit_repository.list_sponsors(
        tier=request.args.get("tier"),
        status=request.args.get("status"),
    )
    return jsonify(res), 200


@summit_bp.patch("/sponsors/<uuid:sponsor_id>")
@_require_summit_permission("manage_sponsors", "manage_budget")
def summit_update_sponsor(sponsor_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    updated = container.summit_repository.update_sponsor(sponsor_id, body)
    if updated is None:
        return jsonify({"error": {"code": "not_found", "message": "Patrocinador/parceiro não encontrado."}}), 404
    return jsonify({"item": updated}), 200


# ── Gestão da Equipa e Senhas do Summit (Director Executivo ou SaaS Admin) ───
@summit_bp.get("/team")
@_require_summit_permission("manage_team")
def summit_list_team():
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    res = container.summit_repository.list_team_members()
    return jsonify(res), 200


@summit_bp.post("/team")
@_require_summit_permission("manage_team")
def summit_create_team_member():
    body = request.get_json(silent=True) or {}
    email = str(body.get("email") or "").strip().lower()
    full_name = str(body.get("full_name") or "").strip()
    password = str(body.get("password") or "")
    if not _EMAIL_RE.match(email) or len(full_name) < 2 or len(password) < 12:
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "E-mail válido, nome completo e senha (>= 12 caracteres) são obrigatórios.",
                    }
                }
            ),
            400,
        )
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    existing = container.summit_repository.find_team_member_by_email(email)
    if existing is not None:
        return jsonify({"error": {"code": "conflict", "message": "Já existe um membro Summit com este e-mail."}}), 409

    pw_hash = container.password_hasher.hash(password)
    actor = g.summit_actor
    created_by = None
    if actor.get("actor_type") == "platform_admin":
        try:
            created_by = UUID(actor["id"])
        except (ValueError, TypeError):
            created_by = None

    saved = container.summit_repository.create_team_member(
        {**body, "email": email, "full_name": full_name, "password_hash": pw_hash},
        created_by=created_by,
    )
    return jsonify({"item": saved}), 201


@summit_bp.patch("/team/<uuid:member_id>")
@_require_summit_permission("manage_team")
def summit_update_team_member(member_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    patch = dict(body)
    if "password" in patch and patch["password"]:
        raw_pw = str(patch.pop("password"))
        if len(raw_pw) < 12:
            return jsonify({"error": {"code": "validation_error", "message": "A nova senha deve ter pelo menos 12 caracteres."}}), 400
        patch["password_hash"] = container.password_hasher.hash(raw_pw)
    else:
        patch.pop("password", None)

    updated = container.summit_repository.update_team_member(member_id, patch)
    if updated is None:
        return jsonify({"error": {"code": "not_found", "message": "Membro da equipa Summit não encontrado."}}), 404
    return jsonify({"item": updated}), 200


# ── Parcerias Institucionais & Anexos (Portal Summit) ────────────────────────
@summit_bp.post("/public/apply-partnership")
def summit_public_partnership_apply():
    """Submissão pública de Proposta de Parceria Institucional (Ordens, Universidades, Bancos, Governos)."""
    body = request.get_json(silent=True) or {}
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    return handle_create_partnership(
        container.partnerships_repository,
        body,
        default_source="summit_portal",
        allow_public_status=False,
    )


@summit_bp.get("/partnerships")
@_require_summit_permission("manage_sponsors", "manage_budget", "view_analytics")
def summit_list_partnerships():
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    res = container.partnerships_repository.list_partnerships(
        status=(request.args.get("status") or "").strip() or None,
        partner_type=(request.args.get("partner_type") or "").strip() or None,
        search=(request.args.get("search") or "").strip() or None,
    )
    return jsonify(res), 200


@summit_bp.post("/partnerships")
@_require_summit_permission("manage_sponsors", "manage_budget")
def summit_create_partnership():
    body = request.get_json(silent=True) or {}
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    return handle_create_partnership(
        container.partnerships_repository,
        body,
        default_source="summit_portal",
        allow_public_status=True,
    )


@summit_bp.patch("/partnerships/<uuid:partnership_id>")
@_require_summit_permission("manage_sponsors", "manage_budget")
def summit_update_partnership(partnership_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    try:
        updated = container.partnerships_repository.update_partnership(partnership_id, body)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    if updated is None:
        return jsonify({"error": {"code": "not_found", "message": "Parceria institucional não encontrada."}}), 404
    return jsonify({"item": updated}), 200


@summit_bp.get("/partnerships/<uuid:partnership_id>/attachments")
@_require_summit_permission("manage_sponsors", "manage_budget", "view_analytics")
def summit_list_partnership_attachments(partnership_id: UUID):
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    return jsonify(container.partnerships_repository.list_attachments(partnership_id=partnership_id)), 200


@summit_bp.post("/partnerships/<uuid:partnership_id>/attachments")
@_require_summit_permission("manage_sponsors", "manage_budget")
def summit_add_partnership_attachment(partnership_id: UUID):
    body = dict(request.get_json(silent=True) or {})
    body["partnership_id"] = str(partnership_id)
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    actor = g.summit_actor
    return handle_add_attachment(
        container.partnerships_repository,
        body,
        uploaded_by_label=str(actor.get("full_name") or actor.get("email") or "Summit Staff"),
    )


@summit_bp.get("/partnerships/attachments/<uuid:att_id>/download")
@_require_summit_permission("manage_sponsors", "manage_budget", "view_analytics")
def summit_download_partnership_attachment(att_id: UUID):
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    att = container.partnerships_repository.get_attachment(att_id, include_data=False)
    if att is None or not att.get("partnership_id"):
        return jsonify({"error": {"code": "not_found", "message": "Anexo não encontrado."}}), 404
    return handle_download_attachment(container.partnerships_repository, att_id)


@summit_bp.delete("/partnerships/attachments/<uuid:att_id>")
@_require_summit_permission("manage_sponsors", "manage_budget")
def summit_delete_partnership_attachment(att_id: UUID):
    container: Container = summit_bp.container  # type: ignore[attr-defined]
    att = container.partnerships_repository.get_attachment(att_id, include_data=False)
    if att is None or not att.get("partnership_id"):
        return jsonify({"error": {"code": "not_found", "message": "Anexo não encontrado."}}), 404
    deleted = container.partnerships_repository.delete_attachment(att_id)
    if not deleted:
        return jsonify({"error": {"code": "not_found", "message": "Anexo não encontrado."}}), 404
    return jsonify({"deleted": True}), 200
