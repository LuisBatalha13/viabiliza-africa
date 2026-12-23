"""API V1 de Marketing, Relações Institucionais, Métricas de Desempenho & Viabiliza+Africa Summit 2028."""

from __future__ import annotations

import re
from uuid import UUID

from flask import Blueprint, g, jsonify, request

from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.presentation.api.v1.partnership_http_helpers import (
    handle_add_attachment,
    handle_create_partnership,
    handle_download_attachment,
)
from app.presentation.decorators.rbac import require_admin_scope, require_roles

marketing_bp = Blueprint("marketing", __name__, url_prefix="/api/v1")

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _parse_pagination() -> tuple[int, int]:
    try:
        limit = min(max(int(request.args.get("limit", 80)), 1), 200)
    except (TypeError, ValueError):
        limit = 80
    try:
        offset = max(int(request.args.get("offset", 0)), 0)
    except (TypeError, ValueError):
        offset = 0
    return limit, offset


@marketing_bp.get("/marketing/summit-2028/public-info")
def get_summit_public_info():
    """Resumo institucional público do Viabiliza+Africa Summit 2028 (Carta Estratégica Permanente)."""
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    repo = container.marketing_repository
    contacts = repo.list_contacts(summit_only=True, limit=1)
    return (
        jsonify(
            {
                "event_name": "Viabiliza+Africa Summit 2028",
                "tagline": "From Ideas to Bankable Projects · Turning African Opportunities into Real Investments",
                "edition_type": "Piloto Inaugural Pan-Africano (2 dias · 365 dias de infraestrutura permanente)",
                "candidate_hosts": ["Gaborone — Botswana", "Windhoek — Namíbia", "Luanda — Angola"],
                "year": 2028,
                "delegates_registered": contacts.get("total", 0),
                "targets": {
                    "participants": 500,
                    "countries": 15,
                    "investors": 50,
                    "banks": 20,
                    "dfis": 10,
                    "universities": 30,
                    "enterprises": 200,
                    "projects": 100,
                },
                "tracks": [
                    {
                        "id": "track_1",
                        "code": "TRACK 1",
                        "title_pt": "Africa Investment & Project Preparation Summit",
                        "title_en": "Africa Investment & Project Preparation Summit",
                        "title_fr": "Sommet Investissement Africain & Préparation de Projets",
                    },
                    {
                        "id": "track_2",
                        "code": "TRACK 2",
                        "title_pt": "Infrastructure & Regional Corridors Summit",
                        "title_en": "Infrastructure & Regional Corridors Summit",
                        "title_fr": "Sommet Infrastructures & Corridors Régionaux",
                    },
                    {
                        "id": "track_3",
                        "code": "TRACK 3",
                        "title_pt": "Value Chains & Industrialisation Summit",
                        "title_en": "Value Chains & Industrialisation Summit",
                        "title_fr": "Sommet Chaînes de Valeur & Industrialisation",
                    },
                    {
                        "id": "track_4",
                        "code": "TRACK 4",
                        "title_pt": "African Innovation & Commercialisation Summit",
                        "title_en": "African Innovation & Commercialisation Summit",
                        "title_fr": "Sommet Innovation Africaine & Commercialisation",
                    },
                ],
            }
        ),
        200,
    )


@marketing_bp.post("/marketing/summit-interest")
def submit_summit_interest():
    """Portal público de manifestação de interesse & pré-registo no Viabiliza+Africa Summit 2028."""
    body = request.get_json(silent=True) or {}
    email = str(body.get("email") or "").strip().lower()
    full_name = str(body.get("full_name") or "").strip()
    if not _EMAIL_RE.match(email):
        return jsonify({"error": {"code": "validation_error", "message": "E-mail inválido."}}), 400
    if len(full_name) < 2:
        return jsonify({"error": {"code": "validation_error", "message": "Indique o nome completo."}}), 400

    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    repo = container.marketing_repository
    saved = repo.upsert_contact(
        {
            "email": email,
            "full_name": full_name,
            "organization": body.get("organization"),
            "role_title": body.get("role_title"),
            "country": str(body.get("country") or "AO").upper()[:10],
            "phone": body.get("phone"),
            "category": str(body.get("category") or "enterprise").lower(),
            "summit_track": body.get("summit_track") or "all",
            "summit_interest": True,
            "preferred_language": str(body.get("preferred_language") or "pt").lower()[:2],
            "source": "summit_2028_public",
            "tags": ["summit_2028", "public_lead"],
            "notes": body.get("notes"),
        }
    )
    return jsonify({"item": saved, "registered_for_summit_2028": True}), 201


@marketing_bp.get("/admin/marketing/overview")
@require_roles(UserRole.ADMIN)
def admin_marketing_overview():
    """Painel de Controlo de Marketing, Relações e Métricas Gerais de Desempenho."""
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    metrics = container.marketing_repository.get_overview_metrics()
    return jsonify(metrics), 200


@marketing_bp.get("/admin/marketing/contacts")
@require_roles(UserRole.ADMIN)
def admin_list_marketing_contacts():
    limit, offset = _parse_pagination()
    category = request.args.get("category")
    country = request.args.get("country")
    status = request.args.get("status")
    summit_only = (request.args.get("summit_only") or "").lower() in ("true", "1", "yes")
    search = request.args.get("search")
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    res = container.marketing_repository.list_contacts(
        category=category,
        country=country,
        status=status,
        summit_only=summit_only,
        search=search,
        limit=limit,
        offset=offset,
    )
    return jsonify(res), 200


@marketing_bp.post("/admin/marketing/contacts")
@require_roles(UserRole.ADMIN)
def admin_create_marketing_contact():
    body = request.get_json(silent=True) or {}
    email = str(body.get("email") or "").strip().lower()
    full_name = str(body.get("full_name") or "").strip()
    if not _EMAIL_RE.match(email):
        return jsonify({"error": {"code": "validation_error", "message": "E-mail inválido."}}), 400
    if len(full_name) < 2:
        return jsonify({"error": {"code": "validation_error", "message": "Indique o nome completo do contacto."}}), 400

    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    saved = container.marketing_repository.upsert_contact(
        body,
        created_by=g.current_user.id,
    )
    return jsonify({"item": saved}), 201


@marketing_bp.patch("/admin/marketing/contacts/<uuid:contact_id>")
@require_roles(UserRole.ADMIN)
def admin_update_marketing_contact(contact_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    updated = container.marketing_repository.update_contact(contact_id, body)
    if updated is None:
        return jsonify({"error": {"code": "not_found", "message": "Contacto não encontrado."}}), 404
    return jsonify({"item": updated}), 200


@marketing_bp.delete("/admin/marketing/contacts/<uuid:contact_id>")
@require_roles(UserRole.ADMIN)
def admin_delete_marketing_contact(contact_id: UUID):
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    deleted = container.marketing_repository.delete_contact(contact_id)
    if not deleted:
        return jsonify({"error": {"code": "not_found", "message": "Contacto não encontrado."}}), 404
    return jsonify({"deleted": True}), 200


@marketing_bp.post("/admin/marketing/contacts/sync-users")
@require_roles(UserRole.ADMIN)
def admin_sync_platform_users():
    """Importa utilizadores registados activos para o CRM de Marketing e Relações."""
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    res = container.marketing_repository.sync_platform_users(actor_id=g.current_user.id)
    return jsonify(res), 200


@marketing_bp.get("/admin/marketing/campaigns")
@require_roles(UserRole.ADMIN)
def admin_list_marketing_campaigns():
    limit, offset = _parse_pagination()
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    res = container.marketing_repository.list_campaigns(limit=limit, offset=offset)
    return jsonify(res), 200


@marketing_bp.post("/admin/marketing/campaigns/send")
@require_roles(UserRole.ADMIN)
def admin_send_marketing_campaign():
    """Envia email directo ou campanha segmentada (PT/EN/FR) e regista telemetria de envio."""
    body = request.get_json(silent=True) or {}
    subject = str(body.get("subject") or "").strip()
    body_text = str(body.get("body_markdown") or body.get("body_text") or "").strip()
    if len(subject) < 3 or len(body_text) < 10:
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Indique assunto (>= 3 caracteres) e corpo do e-mail (>= 10 caracteres).",
                    }
                }
            ),
            400,
        )

    lang = str(body.get("language") or "pt").strip().lower()[:2]
    if lang not in {"pt", "en", "fr"}:
        lang = "pt"

    segment_category = str(body.get("segment_category") or "all").strip().lower()
    segment_country = str(body.get("segment_country") or "all").strip().upper()
    summit_only = bool(body.get("summit_only", False))
    cta_label = str(body.get("cta_label") or "").strip() or None
    cta_url = str(body.get("cta_url") or "").strip() or None

    raw_custom = body.get("custom_emails") or []
    if isinstance(raw_custom, str):
        raw_custom = [e.strip() for e in re.split(r"[,;\s]+", raw_custom) if e.strip()]

    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    repo = container.marketing_repository

    recipients: list[dict] = []
    seen_emails: set[str] = set()

    for raw_email in raw_custom:
        em = str(raw_email).strip().lower()
        if _EMAIL_RE.match(em) and em not in seen_emails:
            seen_emails.add(em)
            existing = repo.find_contact_by_email(em)
            recipients.append(
                {
                    "id": existing["id"] if existing else None,
                    "email": em,
                    "full_name": (existing.get("full_name") if existing else em.split("@")[0]),
                    "preferred_language": lang,
                }
            )

    if not raw_custom:
        contacts_page = repo.list_contacts(
            category=None if segment_category == "all" else segment_category,
            country=None if segment_country == "ALL" else segment_country,
            status="active",
            summit_only=summit_only,
            limit=200,
            offset=0,
        )
        for c in contacts_page["items"]:
            em = str(c.get("email") or "").strip().lower()
            if _EMAIL_RE.match(em) and em not in seen_emails:
                seen_emails.add(em)
                recipients.append(c)

    if not recipients:
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Nenhum destinatário activo encontrado para este segmento ou lista de e-mails.",
                    }
                }
            ),
            400,
        )

    sent_count = 0
    simulated_count = 0
    failed_count = 0
    delivery_results: list[dict] = []

    for rec in recipients:
        to_email = rec["email"]
        rec_name = rec.get("full_name") or to_email.split("@")[0]
        rec_lang = lang or rec.get("preferred_language") or "pt"
        try:
            outcome = container.email_service.send_marketing_email(
                to_email,
                full_name=rec_name,
                subject=subject,
                body_text=body_text,
                cta_label=cta_label,
                cta_url=cta_url,
                lang=rec_lang,
            )
            if outcome == "sent":
                sent_count += 1
            else:
                simulated_count += 1
            if rec.get("id"):
                repo.mark_contact_contacted(str(rec["id"]))
            delivery_results.append({"contact_id": rec.get("id"), "email": to_email, "status": outcome, "error": None})
        except Exception as exc:
            from flask import current_app

            current_app.logger.warning("Marketing campaign send failed for %s: %s", to_email, exc)
            failed_count += 1
            delivery_results.append(
                {"contact_id": rec.get("id"), "email": to_email, "status": "failed", "error": "delivery_failed"}
            )

    total_ok = sent_count + simulated_count
    status = "sent" if failed_count == 0 else ("partial" if total_ok > 0 else "failed")

    campaign = repo.create_campaign(
        {
            "title": str(body.get("title") or subject)[:200],
            "subject": subject,
            "language": lang,
            "segment_category": "custom_list" if raw_custom else segment_category,
            "segment_country": "custom" if raw_custom else segment_country.lower(),
            "summit_only": summit_only,
            "body_markdown": body_text,
            "cta_label": cta_label,
            "cta_url": cta_url,
            "recipients_total": len(recipients),
            "sent_count": total_ok,
            "failed_count": failed_count,
            "status": status,
        },
        sent_by=g.current_user.id,
    )

    for dr in delivery_results:
        repo.record_email_log(
            {
                "campaign_id": campaign.get("id"),
                "contact_id": dr["contact_id"],
                "to_email": dr["email"],
                "subject": subject,
                "status": dr["status"],
                "error_message": dr["error"],
            }
        )

    return (
        jsonify(
            {
                "campaign": campaign,
                "summary": {
                    "recipients_total": len(recipients),
                    "sent_count": sent_count,
                    "simulated_count": simulated_count,
                    "failed_count": failed_count,
                    "status": status,
                },
            }
        ),
        201,
    )


# ── Feed Público de Parceiros & Gestão CRM de Parcerias + Anexos ────────────
@marketing_bp.get("/public/partners")
def get_public_partners_feed():
    """Feed público de publicidade contendo todas as instituições com parceria activa/publicada."""
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    sponsors_res = container.summit_repository.list_sponsors()
    feed = container.partnerships_repository.list_public_partners_feed(
        summit_sponsors=sponsors_res.get("items") or []
    )
    return jsonify(feed), 200


@marketing_bp.get("/admin/marketing/partnerships")
@require_admin_scope("partnerships", "viewer")
def admin_list_partnerships():
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    req_country = (request.args.get("country") or "").strip().upper() or None
    allowed = container.admin_scope_service.allowed_countries_for(g.current_user, "partnerships")
    if req_country and req_country != "ALL" and "ALL" not in allowed and req_country not in allowed:
        return jsonify({"error": {"code": "forbidden", "message": f"Sem acesso ao país {req_country}."}}), 403
    res = container.partnerships_repository.list_partnerships(
        status=(request.args.get("status") or "").strip() or None,
        partner_type=(request.args.get("partner_type") or "").strip() or None,
        country=req_country,
        priority_tier=(request.args.get("priority_tier") or "").strip() or None,
        search=(request.args.get("search") or "").strip() or None,
    )
    if "ALL" not in allowed:
        allowed_set = {c.upper() for c in allowed}
        items = [r for r in (res.get("items") or []) if str(r.get("country") or "AO").upper() in allowed_set]
        res = {**res, "items": items, "total": len(items)}
    return jsonify(res), 200


@marketing_bp.post("/admin/marketing/partnerships")
@require_admin_scope("partnerships", "operator")
def admin_create_partnership():
    body = request.get_json(silent=True) or {}
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    allowed = container.admin_scope_service.allowed_countries_for(g.current_user, "partnerships")
    raw_cc = str(body.get("country") or "").strip().upper()
    if not raw_cc:
        raw_cc = "AO" if ("ALL" in allowed or "AO" in allowed) else (allowed[0] if allowed else "AO")
    container.admin_scope_service.ensure_access(
        g.current_user, "partnerships", min_level="operator", country=raw_cc
    )
    scoped_body = {**body, "country": raw_cc}
    return handle_create_partnership(
        container.partnerships_repository,
        scoped_body,
        created_by=g.current_user.id,
        default_source="admin_marketing",
        allow_public_status=True,
    )


@marketing_bp.patch("/admin/marketing/partnerships/<uuid:partnership_id>")
@require_admin_scope("partnerships", "operator")
def admin_update_partnership(partnership_id: UUID):
    body = request.get_json(silent=True) or {}
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    cur = container.partnerships_repository.get_partnership(partnership_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Parceria institucional não encontrada."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "partnerships", min_level="operator", country=cur.get("country")
    )
    try:
        updated = container.partnerships_repository.update_partnership(partnership_id, body)
    except ValueError as exc:
        return jsonify({"error": {"code": "validation_error", "message": str(exc)}}), 400
    if updated is None:
        return jsonify({"error": {"code": "not_found", "message": "Parceria institucional não encontrada."}}), 404
    return jsonify({"item": updated}), 200


@marketing_bp.delete("/admin/marketing/partnerships/<uuid:partnership_id>")
@require_admin_scope("partnerships", "director")
def admin_delete_partnership(partnership_id: UUID):
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    cur = container.partnerships_repository.get_partnership(partnership_id)
    if cur is None:
        return jsonify({"error": {"code": "not_found", "message": "Parceria institucional não encontrada."}}), 404
    container.admin_scope_service.ensure_access(
        g.current_user, "partnerships", min_level="director", country=cur.get("country")
    )
    if not container.partnerships_repository.delete_partnership(partnership_id):
        return jsonify({"error": {"code": "not_found", "message": "Parceria institucional não encontrada."}}), 404
    return jsonify({"deleted": True}), 200


@marketing_bp.get("/admin/marketing/attachments")
@require_roles(UserRole.ADMIN)
def admin_list_partnership_attachments():
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    pid = (request.args.get("partnership_id") or "").strip() or None
    cid = (request.args.get("marketing_contact_id") or "").strip() or None
    res = container.partnerships_repository.list_attachments(
        partnership_id=pid,
        marketing_contact_id=cid,
    )
    return jsonify(res), 200


@marketing_bp.post("/admin/marketing/attachments")
@require_roles(UserRole.ADMIN)
def admin_add_partnership_attachment():
    body = dict(request.get_json(silent=True) or {})
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    return handle_add_attachment(
        container.partnerships_repository,
        body,
        uploaded_by_label=str(getattr(g.current_user, "full_name", None) or getattr(g.current_user, "email", "Admin")),
    )


@marketing_bp.get("/admin/marketing/attachments/<uuid:att_id>/download")
@require_roles(UserRole.ADMIN)
def admin_download_partnership_attachment(att_id: UUID):
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    return handle_download_attachment(container.partnerships_repository, att_id)


@marketing_bp.delete("/admin/marketing/attachments/<uuid:att_id>")
@require_roles(UserRole.ADMIN)
def admin_delete_partnership_attachment(att_id: UUID):
    container: Container = marketing_bp.container  # type: ignore[attr-defined]
    if not container.partnerships_repository.delete_attachment(att_id):
        return jsonify({"error": {"code": "not_found", "message": "Anexo não encontrado."}}), 404
    return jsonify({"deleted": True}), 200
