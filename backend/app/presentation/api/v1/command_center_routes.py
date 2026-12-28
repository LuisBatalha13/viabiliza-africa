"""API V1 do Command Center Administrativo:
Delegações por Direcção & País, Agenda/Gantt Institucional (Confirmação/Excel/Alertas), Finanças Internas & RH.
"""

from __future__ import annotations

import base64
from datetime import date
import io
from uuid import UUID, uuid4

from flask import Blueprint, g, jsonify, request, send_file

from app.di.container import Container
from app.domain.catalog.admin_command_catalog import (
    ADMIN_DEPARTMENTS,
    AGENDA_CONFIRMATION_STATUSES,
    INTERNAL_FINANCE_CATEGORIES,
    PARTNER_PRIORITY_TIERS,
)
from app.domain.catalog.country_packs import COUNTRY_PACKS
from app.domain.enums.access_action import AccessAction
from app.domain.enums.user_role import UserRole
from app.domain.exceptions.domain_exceptions import AuthorizationError, ValidationError
from app.domain.services.agenda_excel_service import (
    build_agenda_template_xlsx,
    parse_agenda_xlsx,
)
from app.presentation.decorators.rbac import require_admin_scope, require_auth, require_roles

command_center_bp = Blueprint("command_center", __name__, url_prefix="/api/v1/admin/command")


def _filter_by_country_scope(items: list[dict], allowed_countries: list[str]) -> list[dict]:
    if not allowed_countries or "ALL" in allowed_countries:
        return items
    allowed_set = {c.upper() for c in allowed_countries}
    return [it for it in items if str(it.get("country") or "AO").upper() in allowed_set]


def _resolve_requested_country(container: Container, department: str) -> tuple[str | None, list[str]]:
    allowed = container.admin_scope_service.allowed_countries_for(g.current_user, department)
    req = (request.args.get("country") or "").strip().upper() or None
    if req and req != "ALL":
        if "ALL" not in allowed and req not in allowed:
            raise AuthorizationError(f"Sem acesso administrativo ao país {req}.")
        return req, allowed
    if "ALL" in allowed:
        return None, allowed
    return (allowed[0] if len(allowed) == 1 else None), allowed


def _enforce_post_country_scope(container: Container, department: str, body: dict) -> dict:
    """Resolve e valida o país num POST delegado para impedir gravação fora do escopo permitido."""
    payload = dict(body or {})
    allowed = container.admin_scope_service.allowed_countries_for(g.current_user, department)
    raw_cc = str(payload.get("country") or "").strip().upper()
    if not raw_cc:
        if "ALL" in allowed or "AO" in allowed:
            raw_cc = "AO"
        elif allowed:
            raw_cc = allowed[0]
        else:
            raw_cc = "AO"
    container.admin_scope_service.ensure_access(
        g.current_user, department, min_level="operator", country=raw_cc
    )
    payload["country"] = raw_cc
    return payload


@command_center_bp.get("/my-scope")
@require_auth
def get_my_admin_scope():
    """Devolve permissões por Direcção & País do utilizador autenticado + catálogos SSoT."""
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    scope = container.admin_scope_service.resolve_scope(g.current_user)
    countries = [
        {"code": c["code"], "name_pt": c["name_pt"], "name_en": c["name_en"], "name_fr": c["name_fr"], "currency": c["currency"]}
        for c in COUNTRY_PACKS.values()
    ]
    return (
        jsonify(
            {
                **scope,
                "catalog": {
                    "departments": list(ADMIN_DEPARTMENTS),
                    "finance_categories": list(INTERNAL_FINANCE_CATEGORIES),
                    "agenda_statuses": list(AGENDA_CONFIRMATION_STATUSES),
                    "priority_tiers": list(PARTNER_PRIORITY_TIERS),
                    "countries": countries,
                },
            }
        ),
        200,
    )


@command_center_bp.get("/overview")
@require_admin_scope("any", "viewer")
def get_command_center_overview():
    """Resumo consolidado por País (Receitas SaaS vs OPEX Interno, RH, Parcerias & Alertas Agenda)."""
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    req_country, allowed = _resolve_requested_country(container, "any")
    cc_repo = container.command_center_repository

    # Auto-seed idempotente da Agenda 2027 & 11 instituições prioritárias AO quando vazio
    if (req_country is None or req_country == "AO"):
        existing_ev = cc_repo.list_events(country="AO", limit=2)
        if not existing_ev.get("migration_required") and not (existing_ev.get("items")):
            cc_repo.seed_priority_institutions_and_agenda(
                container.partnerships_repository, created_by=g.current_user.id
            )

    partners_res = container.partnerships_repository.list_partnerships(country=req_country, limit=250)
    partners = _filter_by_country_scope(partners_res.get("items") or [], allowed)

    events_res = cc_repo.list_events(country=req_country, limit=300)
    events = _filter_by_country_scope(events_res.get("items") or [], allowed)
    alerts = _filter_by_country_scope(cc_repo.list_upcoming_alerts(country=req_country, horizon_days=21), allowed)

    fin_sum = cc_repo.summarize_finance(country=req_country)
    hr_sum = cc_repo.summarize_hr(country=req_country)

    by_status: dict[str, int] = {}
    for p in partners:
        st = str(p.get("status") or "prospect")
        by_status[st] = by_status.get(st, 0) + 1

    ev_by_status: dict[str, int] = {}
    for e in events:
        st = str(e.get("confirmation_status") or "planned")
        ev_by_status[st] = ev_by_status.get(st, 0) + 1

    return (
        jsonify(
            {
                "migration_required": bool(partners_res.get("migration_required") or events_res.get("migration_required")),
                "country": req_country or "ALL",
                "allowed_countries": allowed,
                "partnerships": {
                    "total": len(partners),
                    "by_status": by_status,
                    "active_feed_count": sum(1 for p in partners if p.get("show_in_public_feed")),
                },
                "agenda": {
                    "total": len(events),
                    "by_confirmation": ev_by_status,
                    "confirmed_count": ev_by_status.get("confirmed", 0),
                    "unconfirmed_count": ev_by_status.get("unconfirmed", 0) + ev_by_status.get("awaiting_confirmation", 0),
                    "upcoming_alerts": alerts[:12],
                },
                "internal_finance": fin_sum,
                "hr": hr_sum,
            }
        ),
        200,
    )


# ── Delegações por Direcção & País (Apenas Super Admin) ──────────────────────
@command_center_bp.get("/delegations")
@require_roles(UserRole.ADMIN)
def list_delegations():
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    res = container.command_center_repository.list_assignments(
        user_id=request.args.get("user_id"),
        department=request.args.get("department"),
    )
    users = container.user_repository.find_all(limit=300, offset=0)
    u_map = {str(u.id): {"full_name": u.full_name, "email": u.email, "role": u.role.value, "is_active": u.is_active} for u in users}
    items = [{**r, "user": u_map.get(str(r.get("user_id")))} for r in (res.get("items") or [])]
    return jsonify({"items": items, "total": len(items), "migration_required": res.get("migration_required", False)}), 200


@command_center_bp.post("/delegations")
@require_roles(UserRole.ADMIN)
def upsert_delegation():
    body = request.get_json(silent=True) or {}
    if not body.get("user_id") or not body.get("department"):
        raise ValidationError("Informe `user_id` e `department`.")
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    target_user = container.user_repository.find_by_id(UUID(str(body["user_id"])))
    if target_user is None:
        return jsonify({"error": {"code": "not_found", "message": "Utilizador não encontrado."}}), 404
    try:
        saved = container.command_center_repository.upsert_assignment(body, assigned_by=g.current_user.id)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    container.access_log_repository.create(
        user_id=g.current_user.id,
        action=AccessAction.ROLE_CHANGED,
        ip_address=request.headers.get("X-Forwarded-For", request.remote_addr),
        user_agent=request.headers.get("User-Agent"),
        metadata={
            "target_user_id": str(target_user.id),
            "department": saved.get("department"),
            "access_level": saved.get("access_level"),
            "country_scope": saved.get("country_scope"),
        },
    )
    return jsonify({"assignment": saved}), 201


@command_center_bp.delete("/delegations/<uuid:assignment_id>")
@require_roles(UserRole.ADMIN)
def delete_delegation(assignment_id: UUID):
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    container.command_center_repository.delete_assignment(assignment_id)
    return jsonify({"deleted": True}), 200


# ── Agenda / Gantt Institucional, Confirmação, Excel & Alertas ───────────────
@command_center_bp.get("/agenda")
@require_admin_scope("partnerships", "viewer")
def list_agenda_and_partners():
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    req_country, allowed = _resolve_requested_country(container, "partnerships")
    cc_repo = container.command_center_repository

    if request.args.get("auto_seed", "1") != "0" and (req_country is None or req_country == "AO"):
        existing_ev = cc_repo.list_events(country="AO", limit=2)
        if not existing_ev.get("migration_required") and not (existing_ev.get("items")):
            cc_repo.seed_priority_institutions_and_agenda(
                container.partnerships_repository, created_by=g.current_user.id
            )

    ev_res = cc_repo.list_events(
        country=req_country,
        department=(request.args.get("department") or "").strip() or None,
        confirmation_status=(request.args.get("confirmation_status") or "").strip() or None,
    )
    p_res = container.partnerships_repository.list_partnerships(
        country=req_country,
        status=(request.args.get("partner_status") or "").strip() or None,
        search=(request.args.get("search") or "").strip() or None,
        limit=250,
    )
    items = _filter_by_country_scope(ev_res.get("items") or [], allowed)
    partners = _filter_by_country_scope(p_res.get("items") or [], allowed)
    alerts = _filter_by_country_scope(cc_repo.list_upcoming_alerts(country=req_country, horizon_days=21), allowed)
    return (
        jsonify(
            {
                "migration_required": bool(ev_res.get("migration_required") or p_res.get("migration_required")),
                "events": items,
                "partnerships": partners,
                "alerts": alerts,
                "total": len(items),
            }
        ),
        200,
    )


@command_center_bp.post("/agenda")
@require_admin_scope("partnerships", "operator")
def create_agenda_event():
    body = request.get_json(silent=True) or {}
    for req_k in ("institution_name", "title", "start_date"):
        if not body.get(req_k):
            raise ValidationError(f"Campo obrigatório: {req_k}")
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    scoped_body = _enforce_post_country_scope(container, "partnerships", body)
    ev = container.command_center_repository.create_event(scoped_body, created_by=g.current_user.id)
    return jsonify({"event": ev}), 201


@command_center_bp.patch("/agenda/<uuid:event_id>")
@require_admin_scope("partnerships", "operator")
def update_agenda_event(event_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    cur = container.command_center_repository.get_event(event_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Evento não encontrado."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "partnerships", min_level="operator", country=cur.get("country")
    )
    updated = container.command_center_repository.update_event(event_id, body)
    return jsonify({"event": updated}), 200


@command_center_bp.post("/agenda/<uuid:event_id>/confirm")
@require_admin_scope("partnerships", "operator")
def confirm_agenda_event(event_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    cur = container.command_center_repository.get_event(event_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Evento não encontrado."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "partnerships", min_level="operator", country=cur.get("country")
    )
    updated = container.command_center_repository.set_confirmation_status(
        event_id,
        status="confirmed",
        actor_id=g.current_user.id,
        actor_name=g.current_user.full_name or g.current_user.email,
        note=body.get("note"),
        meeting_datetime=body.get("meeting_datetime"),
        location_or_link=body.get("location_or_link"),
    )
    return jsonify({"event": updated}), 200


@command_center_bp.post("/agenda/<uuid:event_id>/unconfirm")
@require_admin_scope("partnerships", "operator")
def unconfirm_agenda_event(event_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    cur = container.command_center_repository.get_event(event_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Evento não encontrado."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "partnerships", min_level="operator", country=cur.get("country")
    )
    updated = container.command_center_repository.set_confirmation_status(
        event_id,
        status="unconfirmed",
        actor_id=g.current_user.id,
        actor_name=g.current_user.full_name or g.current_user.email,
        note=body.get("note") or "Desconfirmado / Reagendamento necessário",
    )
    return jsonify({"event": updated}), 200


@command_center_bp.delete("/agenda/<uuid:event_id>")
@require_admin_scope("partnerships", "director")
def delete_agenda_event(event_id: UUID):
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    cur = container.command_center_repository.get_event(event_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Evento não encontrado."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "partnerships", min_level="director", country=cur.get("country")
    )
    container.command_center_repository.delete_event(event_id)
    return jsonify({"deleted": True}), 200


@command_center_bp.get("/agenda/alerts")
@require_admin_scope("partnerships", "viewer")
def get_agenda_alerts():
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    req_country, allowed = _resolve_requested_country(container, "partnerships")
    try:
        horizon = max(1, min(int(request.args.get("days", 14)), 90))
    except (TypeError, ValueError):
        horizon = 14
    alerts = _filter_by_country_scope(
        container.command_center_repository.list_upcoming_alerts(country=req_country, horizon_days=horizon),
        allowed,
    )
    return jsonify({"items": alerts, "total": len(alerts)}), 200


@command_center_bp.get("/agenda/template-xlsx")
@require_admin_scope("partnerships", "viewer")
def download_agenda_template_xlsx():
    cc = (request.args.get("country") or "AO").strip().upper() or "AO"
    content = build_agenda_template_xlsx(country=cc)
    return send_file(
        io.BytesIO(content),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"viabiliza_agenda_institucional_{cc}.xlsx",
    )


@command_center_bp.post("/agenda/import-xlsx")
@require_admin_scope("partnerships", "operator")
def import_agenda_xlsx():
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    def_cc = (request.args.get("country") or "AO").strip().upper() or "AO"

    raw_bytes: bytes | None = None
    if "file" in request.files:
        from app.infrastructure.security.input_sanitizers import read_upload_bounded

        try:
            raw_bytes = read_upload_bounded(request.files["file"], max_bytes=8 * 1024 * 1024)
        except ValueError as exc:
            return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    else:
        body = request.get_json(silent=True) or {}
        if body.get("country"):
            def_cc = str(body["country"]).strip().upper() or def_cc
        raw_b64 = str(body.get("file_b64") or "").strip()
        if "," in raw_b64 and raw_b64.startswith("data:"):
            raw_b64 = raw_b64.split(",", 1)[1]
        if raw_b64:
            if len(raw_b64) > 12_000_000:
                raise ValidationError("Ficheiro Excel excede o limite máximo permitido (8 MB).")
            try:
                raw_bytes = base64.b64decode(raw_b64, validate=True)
            except Exception as exc:
                raise ValidationError("Conteúdo Base64 do Excel inválido.") from exc

    if not raw_bytes:
        raise ValidationError("Envie um ficheiro Excel (.xlsx) válido.")

    parsed = parse_agenda_xlsx(raw_bytes, default_country=def_cc)
    # Verifica escopo de país para todas as linhas antes de gravar
    for ev in parsed:
        container.admin_scope_service.ensure_access(
            g.current_user, "partnerships", min_level="operator", country=ev["country"]
        )

    batch_id = f"xlsx-{uuid4().hex[:10]}"
    partnerships = container.partnerships_repository.list_partnerships(limit=300).get("items") or []
    p_by_acr = {
        (str(p.get("country") or "AO").upper(), str(p.get("acronym") or "").upper()): p["id"]
        for p in partnerships
        if p.get("acronym")
    }
    created_items = []
    for ev in parsed:
        acr = (ev.get("institution_acronym") or "").upper()
        pid = p_by_acr.get((ev["country"], acr)) if acr else None
        created_items.append(
            container.command_center_repository.create_event(
                {**ev, "partnership_id": pid, "import_batch_id": batch_id},
                created_by=g.current_user.id,
            )
        )

    return jsonify({"imported_count": len(created_items), "import_batch_id": batch_id, "items": created_items}), 201


@command_center_bp.post("/agenda/seed-2027")
@require_admin_scope("partnerships", "operator")
def seed_priority_agenda_2027():
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    container.admin_scope_service.ensure_access(
        g.current_user, "partnerships", min_level="operator", country="AO"
    )
    res = container.command_center_repository.seed_priority_institutions_and_agenda(
        container.partnerships_repository, created_by=g.current_user.id
    )
    return jsonify(res), 200


# ── Finanças & Contabilidade Interna por País ─────────────────────────────────
@command_center_bp.get("/finance")
@require_admin_scope("finance", "viewer")
def list_internal_finance():
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    req_country, allowed = _resolve_requested_country(container, "finance")
    res = container.command_center_repository.list_finance_entries(
        country=req_country,
        category=(request.args.get("category") or "").strip() or None,
        status=(request.args.get("status") or "").strip() or None,
    )
    items = _filter_by_country_scope(res.get("items") or [], allowed)
    summary = container.command_center_repository.summarize_finance(country=req_country)
    return jsonify({"migration_required": res.get("migration_required", False), "items": items, "summary": summary}), 200


@command_center_bp.post("/finance")
@require_admin_scope("finance", "operator")
def create_internal_finance_entry():
    body = request.get_json(silent=True) or {}
    for req_k in ("vendor_name", "description", "amount"):
        if body.get(req_k) is None or body.get(req_k) == "":
            raise ValidationError(f"Campo obrigatório: {req_k}")
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    scoped_body = _enforce_post_country_scope(container, "finance", body)
    entry = container.command_center_repository.create_finance_entry(scoped_body, created_by=g.current_user.id)
    return jsonify({"entry": entry}), 201


@command_center_bp.patch("/finance/<uuid:entry_id>")
@require_admin_scope("finance", "operator")
def update_internal_finance_entry(entry_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    cur = container.command_center_repository.get_finance_entry(entry_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Lançamento não encontrado."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "finance", min_level="operator", country=cur.get("country")
    )
    updated = container.command_center_repository.update_finance_entry(entry_id, body)
    return jsonify({"entry": updated}), 200


@command_center_bp.post("/finance/<uuid:entry_id>/approve")
@require_admin_scope("finance", "director")
def approve_internal_finance_entry(entry_id: UUID):
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    cur = container.command_center_repository.get_finance_entry(entry_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Lançamento não encontrado."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "finance", min_level="director", country=cur.get("country")
    )
    updated = container.command_center_repository.update_finance_entry(
        entry_id, {"status": "approved", "approved_by": str(g.current_user.id)}
    )
    return jsonify({"entry": updated}), 200


@command_center_bp.post("/finance/<uuid:entry_id>/mark-paid")
@require_admin_scope("finance", "operator")
def mark_internal_finance_paid(entry_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    cur = container.command_center_repository.get_finance_entry(entry_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Lançamento não encontrado."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "finance", min_level="operator", country=cur.get("country")
    )
    updated = container.command_center_repository.update_finance_entry(
        entry_id,
        {
            "status": "paid",
            "paid_date": str(body.get("paid_date") or date.today().isoformat())[:10],
            "payment_reference": body.get("payment_reference") or cur.get("payment_reference"),
        },
    )
    return jsonify({"entry": updated}), 200


@command_center_bp.delete("/finance/<uuid:entry_id>")
@require_admin_scope("finance", "director")
def delete_internal_finance_entry(entry_id: UUID):
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    cur = container.command_center_repository.get_finance_entry(entry_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Lançamento não encontrado."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "finance", min_level="director", country=cur.get("country")
    )
    container.command_center_repository.delete_finance_entry(entry_id)
    return jsonify({"deleted": True}), 200


# ── Recursos Humanos (RH & Equipas por País) ──────────────────────────────────
@command_center_bp.get("/hr")
@require_admin_scope("hr", "viewer")
def list_hr_staff():
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    req_country, allowed = _resolve_requested_country(container, "hr")
    res = container.command_center_repository.list_hr_staff(
        country=req_country,
        department=(request.args.get("department") or "").strip() or None,
        status=(request.args.get("status") or "").strip() or None,
    )
    items = _filter_by_country_scope(res.get("items") or [], allowed)
    summary = container.command_center_repository.summarize_hr(country=req_country)
    return jsonify({"migration_required": res.get("migration_required", False), "items": items, "summary": summary}), 200


@command_center_bp.post("/hr")
@require_admin_scope("hr", "operator")
def create_hr_staff():
    body = request.get_json(silent=True) or {}
    for req_k in ("full_name", "email", "role_title"):
        if not body.get(req_k):
            raise ValidationError(f"Campo obrigatório: {req_k}")
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    scoped_body = _enforce_post_country_scope(container, "hr", body)
    staff = container.command_center_repository.create_hr_staff(scoped_body, created_by=g.current_user.id)
    return jsonify({"staff": staff}), 201


@command_center_bp.patch("/hr/<uuid:staff_id>")
@require_admin_scope("hr", "operator")
def update_hr_staff(staff_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    cur = container.command_center_repository.get_hr_staff(staff_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Colaborador não encontrado."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "hr", min_level="operator", country=cur.get("country")
    )
    if body.get("country"):
        container.admin_scope_service.ensure_access(
            g.current_user, "hr", min_level="operator", country=str(body["country"]).strip().upper()
        )
    updated = container.command_center_repository.update_hr_staff(staff_id, body)
    return jsonify({"staff": updated}), 200


@command_center_bp.delete("/hr/<uuid:staff_id>")
@require_admin_scope("hr", "director")
def delete_hr_staff(staff_id: UUID):
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    cur = container.command_center_repository.get_hr_staff(staff_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Colaborador não encontrado."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "hr", min_level="director", country=cur.get("country")
    )
    container.command_center_repository.delete_hr_staff(staff_id)
    return jsonify({"deleted": True}), 200


# ── Políticas Institucionais, Ofícios PDF Timbrados & Emails Automatizados ────
@command_center_bp.get("/policies")
@require_admin_scope("partnerships", "viewer")
def list_institutional_policies_and_templates():
    """Devolve as 4 Políticas Institucionais oficiais e os 6 modelos de Ofício/Email."""
    from app.domain.services.partnership_outreach_service import (
        OUTREACH_TEMPLATES,
        PLATFORM_INSTITUTIONAL_POLICIES,
    )

    return (
        jsonify(
            {
                "policies": list(PLATFORM_INSTITUTIONAL_POLICIES),
                "templates": [
                    {"id": tid, "label_pt": t["label_pt"], "subject_pt": t["subject_pt"]}
                    for tid, t in OUTREACH_TEMPLATES.items()
                ],
            }
        ),
        200,
    )


def _log_outreach_record(
    *,
    partnership_id: str | None,
    acronym: str,
    institution_name: str,
    template_id: str,
    channel: str,
    recipient_email: str | None,
    subject: str,
    ref_code: str,
    status: str,
    sent_by: UUID,
    metadata: dict | None = None,
) -> None:
    try:
        container: Container | None = getattr(command_center_bp, "container", None)
        sb = getattr(container, "supabase_client", None) if container is not None else None
        if sb is not None:
            sb.table("partnership_outreach_logs").insert(
                {
                    "partnership_id": partnership_id,
                    "institution_acronym": acronym,
                    "institution_name": institution_name,
                    "template_id": template_id,
                    "channel": channel,
                    "recipient_email": recipient_email,
                    "subject": subject,
                    "document_ref_code": ref_code,
                    "status": status,
                    "sent_by": str(sent_by),
                    "metadata": metadata or {},
                }
            ).execute()
    except Exception:
        pass


@command_center_bp.route("/partnerships/<uuid:partnership_id>/oficio-pdf", methods=["GET", "POST"])
@require_admin_scope("partnerships", "operator")
def generate_partnership_oficio_pdf(partnership_id: UUID):
    """Gera e devolve Ofício Institucional PDF timbrado com as Políticas da Plataforma."""
    from app.domain.services.partnership_outreach_service import (
        build_oficio_pdf_bytes,
        resolve_template_for_partner,
    )

    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    partners = container.partnerships_repository.list_partnerships(limit=300).get("items") or []
    partner = next((p for p in partners if str(p.get("id")) == str(partnership_id)), None)
    if partner is None:
        return jsonify({"error": {"code": "not_found", "message": "Parceria institucional não encontrada."}}), 404

    body = request.get_json(silent=True) or {}
    tpl_id = body.get("template_id") or request.args.get("template_id")
    custom_note = body.get("custom_note") or request.args.get("custom_note")
    tpl = resolve_template_for_partner(
        partner.get("partner_type"),
        partner.get("acronym"),
        explicit_template=tpl_id,
    )
    pdf_bytes, ref_code = build_oficio_pdf_bytes(
        institution_name=str(partner.get("institution_name") or "Instituição Parceira"),
        acronym=str(partner.get("acronym") or "INST"),
        contact_name=partner.get("contact_name"),
        country=str(partner.get("country") or "AO"),
        template=tpl,
        custom_note=custom_note,
    )
    _log_outreach_record(
        partnership_id=str(partnership_id),
        acronym=str(partner.get("acronym") or "INST"),
        institution_name=str(partner.get("institution_name") or ""),
        template_id=tpl["id"],
        channel="pdf_oficio",
        recipient_email=partner.get("contact_email"),
        subject=tpl["subject_pt"],
        ref_code=ref_code,
        status="generated",
        sent_by=g.current_user.id,
    )
    filename = f"{ref_code}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


@command_center_bp.post("/partnerships/<uuid:partnership_id>/send-outreach")
@require_admin_scope("partnerships", "operator")
def send_partnership_outreach_email(partnership_id: UUID):
    """Gera Ofício PDF timbrado, envia por email SMTP institucional e actualiza estado para proposal_sent."""
    from app.domain.services.partnership_outreach_service import (
        build_oficio_pdf_bytes,
        build_outreach_email_content,
        resolve_template_for_partner,
    )

    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    partners = container.partnerships_repository.list_partnerships(limit=300).get("items") or []
    partner = next((p for p in partners if str(p.get("id")) == str(partnership_id)), None)
    if partner is None:
        return jsonify({"error": {"code": "not_found", "message": "Parceria institucional não encontrada."}}), 404

    body = request.get_json(silent=True) or {}
    recipient = str(body.get("recipient_email") or partner.get("contact_email") or "").strip()
    if not recipient or "@" not in recipient:
        raise ValidationError("Informe um endereço de email institucional válido para o destinatário.")

    tpl = resolve_template_for_partner(
        partner.get("partner_type"),
        partner.get("acronym"),
        explicit_template=body.get("template_id"),
    )
    pdf_bytes, ref_code = build_oficio_pdf_bytes(
        institution_name=str(partner.get("institution_name") or "Instituição Parceira"),
        acronym=str(partner.get("acronym") or "INST"),
        contact_name=partner.get("contact_name"),
        country=str(partner.get("country") or "AO"),
        template=tpl,
        custom_note=body.get("custom_note"),
    )
    subject, body_text, body_html = build_outreach_email_content(
        institution_name=str(partner.get("institution_name") or "Instituição Parceira"),
        acronym=str(partner.get("acronym") or "INST"),
        contact_name=partner.get("contact_name"),
        template=tpl,
        ref_code=ref_code,
        custom_note=body.get("custom_note"),
    )
    filename = f"{ref_code}.pdf"
    delivery_status = "sent"
    try:
        container.email_service.send_report_email(
            recipient,
            subject=subject,
            body_html=body_html,
            body_text=body_text,
            pdf_bytes=pdf_bytes,
            filename=filename,
        )
    except Exception as exc:
        delivery_status = "failed"
        _log_outreach_record(
            partnership_id=str(partnership_id),
            acronym=str(partner.get("acronym") or "INST"),
            institution_name=str(partner.get("institution_name") or ""),
            template_id=tpl["id"],
            channel="email_with_pdf",
            recipient_email=recipient,
            subject=subject,
            ref_code=ref_code,
            status="failed",
            sent_by=g.current_user.id,
            metadata={"error": str(exc)[:300]},
        )
        return jsonify({"error": {"code": "email_send_failed", "message": f"Falha ao enviar email SMTP: {exc}"}}), 502

    _log_outreach_record(
        partnership_id=str(partnership_id),
        acronym=str(partner.get("acronym") or "INST"),
        institution_name=str(partner.get("institution_name") or ""),
        template_id=tpl["id"],
        channel="email_with_pdf",
        recipient_email=recipient,
        subject=subject,
        ref_code=ref_code,
        status=delivery_status,
        sent_by=g.current_user.id,
        metadata={"filename": filename},
    )
    # Avança automaticamente estado da parceria para proposal_sent quando ainda está em prospect/contacted
    if str(partner.get("status") or "") in ("prospect", "contacted"):
        try:
            container.partnerships_repository.update_partnership(partnership_id, {"status": "proposal_sent"})
        except Exception:
            pass

    return (
        jsonify(
            {
                "sent": True,
                "status": delivery_status,
                "recipient_email": recipient,
                "document_ref_code": ref_code,
                "template_id": tpl["id"],
                "filename": filename,
            }
        ),
        200,
    )


@command_center_bp.post("/partnerships/<uuid:partnership_id>/schedule-outreach")
@require_admin_scope("partnerships", "operator")
def schedule_partnership_outreach(partnership_id: UUID):
    """Agenda envio automático futuro (Cron) de Ofício PDF + Email institucional com follow-up opcional."""
    from datetime import datetime, timezone
    from app.domain.services.partnership_outreach_service import (
        generate_oficio_ref_code,
        resolve_template_for_partner,
    )

    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    if sb is None:
        return jsonify({"error": {"code": "service_unavailable", "message": "Supabase indisponível."}}), 503

    partners = container.partnerships_repository.list_partnerships(limit=300).get("items") or []
    partner = next((p for p in partners if str(p.get("id")) == str(partnership_id)), None)
    if partner is None:
        return jsonify({"error": {"code": "not_found", "message": "Parceria institucional não encontrada."}}), 404

    body = request.get_json(silent=True) or {}
    recipient = str(body.get("recipient_email") or partner.get("contact_email") or "").strip()
    if not recipient or "@" not in recipient:
        raise ValidationError("Informe um endereço de email institucional válido.")

    raw_sched = str(body.get("scheduled_for") or "").strip()
    if not raw_sched:
        raise ValidationError("Informe a data e hora do agendamento (scheduled_for).")
    try:
        sched_dt = datetime.fromisoformat(raw_sched.replace("Z", "+00:00"))
        if sched_dt.tzinfo is None:
            sched_dt = sched_dt.replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValidationError("Formato de data/hora inválido. Use ISO-8601.") from exc

    followup_days_raw = body.get("auto_followup_days")
    followup_days = int(followup_days_raw) if followup_days_raw not in (None, "", 0, "0") else None
    if followup_days is not None and (followup_days < 1 or followup_days > 60):
        raise ValidationError("O follow-up automático deve situar-se entre 1 e 60 dias.")

    tpl = resolve_template_for_partner(
        partner.get("partner_type"),
        partner.get("acronym"),
        explicit_template=body.get("template_id"),
    )
    acronym = str(partner.get("acronym") or "INST")
    ref_code = generate_oficio_ref_code(acronym)
    payload = {
        "partnership_id": str(partnership_id),
        "institution_acronym": acronym,
        "institution_name": str(partner.get("institution_name") or "Instituição Parceira"),
        "template_id": tpl["id"],
        "channel": "email_with_pdf",
        "recipient_email": recipient,
        "subject": f"[{ref_code}] {tpl['subject_pt']}",
        "document_ref_code": ref_code,
        "status": "scheduled",
        "scheduled_for": sched_dt.astimezone(timezone.utc).isoformat(),
        "custom_note": str(body.get("custom_note") or "").strip()[:500] or None,
        "auto_followup_days": followup_days,
        "sent_by": str(g.current_user.id),
        "metadata": {
            "contact_name": partner.get("contact_name"),
            "country": partner.get("country") or "AO",
        },
    }
    try:
        res = sb.table("partnership_outreach_logs").insert(payload).execute()
        row = res.data[0] if res.data else payload
        return jsonify({"scheduled": True, "item": row}), 201
    except Exception as exc:
        if "scheduled_for" in str(exc):
            return jsonify({"error": {"code": "migration_required", "message": "Execute a migração SQL 087 no Supabase para activar envios programáveis."}}), 400
        return jsonify({"error": {"code": "schedule_error", "message": f"Erro ao agendar envio: {exc}"}}), 500


@command_center_bp.get("/outreach-queue")
@require_admin_scope("partnerships", "viewer")
def list_outreach_queue():
    """Lista a fila de emails institucionais programados, enviados, falhados ou cancelados."""
    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    if sb is None:
        return jsonify({"items": [], "total": 0}), 200
    try:
        rows = (
            sb.table("partnership_outreach_logs")
            .select("*")
            .order("created_at", desc=True)
            .limit(100)
            .execute()
        ).data or []
        return jsonify({"items": rows, "total": len(rows), "migration_required": False}), 200
    except Exception as exc:
        if "partnership_outreach_logs" in str(exc):
            return jsonify({"items": [], "total": 0, "migration_required": True}), 200
        return jsonify({"error": {"code": "queue_error", "message": "Erro ao carregar fila de envios."}}), 500


@command_center_bp.delete("/outreach-queue/<uuid:log_id>")
@require_admin_scope("partnerships", "operator")
def cancel_scheduled_outreach(log_id: UUID):
    """Cancela um email institucional agendado antes da sua data de disparo."""
    from datetime import datetime, timezone

    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    sb = getattr(container, "supabase_client", None)
    if sb is None:
        return jsonify({"error": {"code": "service_unavailable", "message": "Supabase indisponível."}}), 503
    now_iso = datetime.now(timezone.utc).isoformat()
    sb.table("partnership_outreach_logs").update(
        {"status": "cancelled", "cancelled_at": now_iso}
    ).eq("id", str(log_id)).eq("status", "scheduled").execute()
    return jsonify({"cancelled": True, "id": str(log_id)}), 200


@command_center_bp.post("/outreach-queue/run-due")
@require_admin_scope("partnerships", "operator")
def run_due_outreach_now():
    """Executa manualmente agora todos os emails programados cuja data/hora já chegou."""
    from app.domain.services.partnership_outreach_service import dispatch_due_scheduled_outreach

    container: Container = command_center_bp.container  # type: ignore[attr-defined]
    result = dispatch_due_scheduled_outreach(container, limit=25)
    return jsonify(result), 200
