"""Rotas REST do módulo Viabiliza+ Investor (Banco de Projectos Curado, KYC, NDA & Acesso Automático InvestControl 360)."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any
from uuid import UUID

from flask import Blueprint, g, jsonify, request

from app.di.container import Container
from app.domain.enums.user_role import UserRole
from app.presentation.decorators.rbac import require_auth

logger = logging.getLogger(__name__)

investor_bp = Blueprint("investor", __name__, url_prefix="/api/v1/investor")

INVESTOR_CATEGORIES: tuple[dict[str, str], ...] = (
    {
        "id": "institutional_bank",
        "label_pt": "Banco Comercial / Fomento",
        "label_en": "Commercial / Development Bank",
        "scope": "institutional",
    },
    {
        "id": "institutional_fund_dfi",
        "label_pt": "Fundo PE/VC, DFI, Seguradora ou Fundo de Pensão",
        "label_en": "PE/VC Fund, DFI, Insurer or Pension Fund",
        "scope": "institutional",
    },
    {
        "id": "institutional_corporate",
        "label_pt": "Grupo Empresarial / Corporate Venture / OEM",
        "label_en": "Corporate Group / OEM Strategic Investor",
        "scope": "institutional",
    },
    {
        "id": "individual_accredited_national",
        "label_pt": "Investidor Individual Qualificado (Nacional)",
        "label_en": "Accredited Individual Investor (National)",
        "scope": "individual",
    },
    {
        "id": "individual_international_diaspora",
        "label_pt": "Investidor Internacional / Diáspora",
        "label_en": "International / Diaspora Investor",
        "scope": "individual",
    },
)

VALID_INVESTOR_CATEGORIES = frozenset(c["id"] for c in INVESTOR_CATEGORIES)
VALID_INSTRUMENTS = frozenset({"debt", "equity", "mezzanine", "leasing", "co_investment"})


def _sb():
    container: Container | None = getattr(investor_bp, "container", None)
    sb = getattr(container, "supabase_client", None) if container is not None else None
    if sb is None:
        raise RuntimeError("Supabase client indisponível")
    return sb


@investor_bp.get("/catalog")
@require_auth
def get_investor_catalog():
    return (
        jsonify(
            {
                "categories": list(INVESTOR_CATEGORIES),
                "instruments": ["debt", "equity", "mezzanine", "leasing", "co_investment"],
                "policies": {
                    "national_talent_target_range_pct": [80, 95],
                    "investcontrol_auto_provision": True,
                    "nda_required_for_data_room": True,
                    "non_custodial_notice": (
                        "O Viabiliza+Africa actua como plataforma de originação, due diligence "
                        "(VDI + Click-to-Source) e monitorização pós-investimento (InvestControl 360). "
                        "Não custodia fundos; a liquidação ocorre directamente entre investidor/banco e a SPV."
                    ),
                },
            }
        ),
        200,
    )


@investor_bp.get("/profile")
@require_auth
def get_investor_profile():
    try:
        sb = _sb()
        res = (
            sb.table("investor_profiles")
            .select("*")
            .eq("user_id", str(g.current_user.id))
            .limit(1)
            .execute()
        )
        profile = res.data[0] if res.data else None
        return jsonify({"profile": profile, "migration_required": False}), 200
    except Exception as exc:
        if "investor_profiles" in str(exc):
            return jsonify({"profile": None, "migration_required": True}), 200
        logger.warning("Erro ao ler investor_profile: %s", exc)
        return jsonify({"error": {"code": "investor_error", "message": "Erro ao carregar perfil de investidor"}}), 500


@investor_bp.post("/profile")
@require_auth
def upsert_investor_profile():
    body = request.get_json(silent=True) or {}
    category = str(body.get("investor_category") or "individual_accredited_national").strip()
    if category not in VALID_INVESTOR_CATEGORIES:
        return jsonify({"error": {"code": "validation_error", "message": "Categoria de investidor inválida"}}), 400
    entity_name = str(body.get("entity_name") or g.current_user.full_name or "").strip()
    if len(entity_name) < 2:
        return jsonify({"error": {"code": "validation_error", "message": "Informe o nome da entidade ou investidor"}}), 400

    country_code = str(body.get("country_code") or "AO").strip().upper()[:2]
    is_international = bool(body.get("is_international", country_code != "AO"))
    min_ticket = max(0.0, float(body.get("min_ticket_usd") or 25000))
    max_ticket = max(min_ticket, float(body.get("max_ticket_usd") or 5000000))
    sectors = body.get("preferred_sectors") or ["agroindustry", "manufacturing", "energy", "logistics"]
    instruments = [
        str(i).strip().lower()
        for i in (body.get("preferred_instruments") or ["debt", "equity", "leasing"])
        if str(i).strip().lower() in VALID_INSTRUMENTS
    ] or ["debt", "equity"]
    accredited = bool(body.get("accredited_declared", False))
    tax_id = str(body.get("tax_or_reg_id") or "").strip() or None

    now_iso = datetime.now(timezone.utc).isoformat()
    payload = {
        "user_id": str(g.current_user.id),
        "investor_category": category,
        "entity_name": entity_name[:160],
        "country_code": country_code,
        "is_international": is_international,
        "tax_or_reg_id": tax_id,
        "min_ticket_usd": min_ticket,
        "max_ticket_usd": max_ticket,
        "preferred_sectors": list(sectors)[:12],
        "preferred_instruments": instruments,
        "accredited_declared": accredited,
        "kyc_status": "verified" if (accredited and tax_id) else "pending",
        "verified_at": now_iso if (accredited and tax_id) else None,
        "updated_at": now_iso,
    }
    try:
        sb = _sb()
        res = sb.table("investor_profiles").upsert(payload, on_conflict="user_id").execute()
        row = res.data[0] if res.data else payload
        return jsonify({"profile": row}), 200
    except Exception as exc:
        logger.warning("Erro ao guardar investor_profile: %s", exc)
        return jsonify({"error": {"code": "investor_error", "message": "Verifique se a migração SQL 085 foi executada"}}), 500


@investor_bp.get("/deal-room")
@require_auth
def list_deal_room():
    """Lista projectos bancáveis (Banco de Projectos) com anonimização pré-NDA e estado do investidor."""
    country = (request.args.get("country") or "").strip().upper()
    sector = (request.args.get("sector") or "").strip().lower()
    try:
        sb = _sb()
        q = sb.table("project_deal_room_listings").select("*").eq("is_published", True)
        if country and country != "ALL":
            q = q.eq("country_code", country)
        if sector and sector != "all":
            q = q.eq("sector", sector)
        listings = (q.order("created_at", desc=True).limit(100).execute()).data or []

        my_res = (
            sb.table("deal_room_interests")
            .select("*")
            .eq("investor_user_id", str(g.current_user.id))
            .execute()
        )
        my_map = {str(r["listing_id"]): r for r in (my_res.data or [])}

        items = []
        for l in listings:
            lid = str(l["id"])
            interest = my_map.get(lid)
            nda_signed = bool(interest and interest.get("nda_accepted_at"))
            funded = bool(interest and interest.get("investcontrol_granted"))
            items.append(
                {
                    **l,
                    "my_interest": interest,
                    "nda_signed": nda_signed,
                    "investcontrol_unlocked": funded,
                    # O project_id real só é exposto após assinatura digital de NDA (ou ao publicador/admin)
                    "project_id": (
                        l["project_id"]
                        if (nda_signed or str(l.get("published_by")) == str(g.current_user.id) or g.current_user.role == UserRole.ADMIN)
                        else None
                    ),
                }
            )
        return jsonify({"items": items, "total": len(items), "migration_required": False}), 200
    except Exception as exc:
        if "project_deal_room_listings" in str(exc):
            return jsonify({"items": [], "total": 0, "migration_required": True}), 200
        logger.warning("Erro ao listar deal-room: %s", exc)
        return jsonify({"error": {"code": "deal_room_error", "message": "Erro ao carregar Banco de Projectos"}}), 500


@investor_bp.post("/deal-room/publish/<uuid:project_id>")
@require_auth
def publish_project_to_deal_room(project_id: UUID):
    """Permite ao promotor ou admin publicar um estudo bancável no Banco de Projectos (anonimizado pré-NDA)."""
    container: Container = investor_bp.container  # type: ignore[attr-defined]
    project = container.project_repository.find_by_id(project_id)
    if project is None:
        return jsonify({"error": {"code": "not_found", "message": "Projecto não encontrado"}}), 404
    if project.owner_id != g.current_user.id and g.current_user.role != UserRole.ADMIN:
        return jsonify({"error": {"code": "forbidden", "message": "Sem permissão para publicar este projecto"}}), 403

    body = request.get_json(silent=True) or {}
    analyses = container.analysis_repository.find_by_project(project_id, limit=1)
    latest = analyses[0] if analyses else None
    irr_val = float(getattr(latest, "irr", 0) or 0) * 100.0 if latest and float(getattr(latest, "irr", 0) or 0) <= 2 else float(getattr(latest, "irr", 0) or 0)

    sector_val = project.sector.value if hasattr(project.sector, "value") else str(project.sector)
    country_val = project.country.value if hasattr(project.country, "value") else str(project.country or "AO")
    anonymized_title = str(
        body.get("anonymized_title")
        or f"Projecto {sector_val.replace('_', ' ').title()} · {country_val}"
    ).strip()[:160]
    target_amount = float(body.get("target_funding_amount") or project.investment_amount or 100000)
    min_ticket = float(body.get("min_investor_ticket") or max(10000.0, round(target_amount * 0.05, 2)))
    talent_pct = max(0.0, min(100.0, float(body.get("national_talent_target_pct") or 85.0)))
    instruments = [
        str(i).strip().lower()
        for i in (body.get("instrument_types") or ["debt", "equity"])
        if str(i).strip().lower() in VALID_INSTRUMENTS
    ] or ["debt", "equity"]

    payload = {
        "project_id": str(project_id),
        "published_by": str(g.current_user.id),
        "anonymized_title": anonymized_title,
        "sector": sector_val,
        "country_code": country_val.upper()[:2],
        "currency": str(body.get("currency") or getattr(project, "currency", "USD") or "USD").upper()[:6],
        "target_funding_amount": target_amount,
        "min_investor_ticket": min_ticket,
        "instrument_types": instruments,
        "vdi_decision": str(body.get("vdi_decision") or "GO").upper(),
        "viri_score": float(body.get("viri_score") or 78.0),
        "bankability_score": float(body.get("bankability_score") or 82.0),
        "expected_irr_pct": round(irr_val, 2) if irr_val else None,
        "national_talent_target_pct": talent_pct,
        "teaser_summary": str(body.get("teaser_summary") or (project.description or "")[:400]).strip() or None,
        "is_published": True,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        sb = _sb()
        res = sb.table("project_deal_room_listings").upsert(payload, on_conflict="project_id").execute()
        return jsonify({"listing": res.data[0] if res.data else payload}), 201
    except Exception as exc:
        logger.warning("Erro ao publicar no Deal Room: %s", exc)
        return jsonify({"error": {"code": "deal_room_error", "message": "Erro ao publicar projecto no Banco de Projectos"}}), 500


@investor_bp.post("/deal-room/<uuid:listing_id>/nda")
@require_auth
def sign_deal_room_nda(listing_id: UUID):
    """Assina NDA electrónico e desbloqueia acesso ao Data Room / estudo completo do projecto."""
    try:
        sb = _sb()
        l_res = sb.table("project_deal_room_listings").select("*").eq("id", str(listing_id)).limit(1).execute()
        if not l_res.data:
            return jsonify({"error": {"code": "not_found", "message": "Oportunidade não encontrada"}}), 404
        listing = l_res.data[0]

        prof_res = sb.table("investor_profiles").select("investor_category").eq("user_id", str(g.current_user.id)).limit(1).execute()
        cat = prof_res.data[0]["investor_category"] if prof_res.data else "individual_accredited_national"

        now_iso = datetime.now(timezone.utc).isoformat()
        payload = {
            "listing_id": str(listing_id),
            "project_id": listing["project_id"],
            "investor_user_id": str(g.current_user.id),
            "investor_category": cat,
            "status": "nda_signed",
            "nda_accepted_at": now_iso,
            "nda_ip": request.headers.get("X-Forwarded-For", request.remote_addr),
            "updated_at": now_iso,
        }
        res = sb.table("deal_room_interests").upsert(payload, on_conflict="listing_id,investor_user_id").execute()
        return (
            jsonify(
                {
                    "interest": res.data[0] if res.data else payload,
                    "project_id": listing["project_id"],
                    "nda_signed": True,
                }
            ),
            200,
        )
    except Exception as exc:
        logger.warning("Erro ao assinar NDA: %s", exc)
        return jsonify({"error": {"code": "nda_error", "message": "Erro ao registar assinatura de NDA"}}), 500


@investor_bp.post("/deal-room/<uuid:listing_id>/fund")
@require_auth
def fund_deal_room_project(listing_id: UUID):
    """Regista compromisso/financiamento de investidor e activa automaticamente o InvestControl 360."""
    body = request.get_json(silent=True) or {}
    instrument = str(body.get("instrument_type") or "equity").strip().lower()
    if instrument not in VALID_INSTRUMENTS:
        return jsonify({"error": {"code": "validation_error", "message": "Instrumento de financiamento inválido"}}), 400
    try:
        amount = float(body.get("commitment_amount") or 0)
    except (ValueError, TypeError):
        return jsonify({"error": {"code": "validation_error", "message": "Montante de compromisso inválido"}}), 400
    if amount <= 0:
        return jsonify({"error": {"code": "validation_error", "message": "Montante de financiamento deve ser positivo"}}), 400

    try:
        sb = _sb()
        l_res = sb.table("project_deal_room_listings").select("*").eq("id", str(listing_id)).limit(1).execute()
        if not l_res.data:
            return jsonify({"error": {"code": "not_found", "message": "Oportunidade não encontrada"}}), 404
        listing = l_res.data[0]
        project_uuid = UUID(str(listing["project_id"]))

        prof_res = sb.table("investor_profiles").select("investor_category").eq("user_id", str(g.current_user.id)).limit(1).execute()
        cat = prof_res.data[0]["investor_category"] if prof_res.data else "individual_accredited_national"

        now_iso = datetime.now(timezone.utc).isoformat()
        payload = {
            "listing_id": str(listing_id),
            "project_id": str(project_uuid),
            "investor_user_id": str(g.current_user.id),
            "investor_category": cat,
            "instrument_type": instrument,
            "commitment_amount": amount,
            "currency": str(body.get("currency") or listing.get("currency") or "USD").upper()[:6],
            "status": "funded",
            "nda_accepted_at": now_iso,
            "nda_ip": request.headers.get("X-Forwarded-For", request.remote_addr),
            "investcontrol_granted": True,
            "investcontrol_granted_at": now_iso,
            "notes": str(body.get("notes") or "").strip()[:500] or None,
            "updated_at": now_iso,
        }
        res = sb.table("deal_room_interests").upsert(payload, on_conflict="listing_id,investor_user_id").execute()

        # Provisionamento automático do Terminal InvestControl 360 (congela baseline se ainda não activa)
        container: Container = investor_bp.container  # type: ignore[attr-defined]
        investcontrol_activated = False
        try:
            existing_bl = container.investcontrol_repository.get_active_baseline(project_uuid)
            if existing_bl is None:
                container.approve_study_and_activate_investcontrol_use_case.execute(
                    actor_id=g.current_user.id,
                    project_id=project_uuid,
                    approval_source="investor_approval",
                    notes=f"Financiamento confirmado via Viabiliza+ Investor ({instrument}, {amount} {payload['currency']})",
                )
            investcontrol_activated = True
        except Exception as ic_exc:
            logger.warning("Auto-activação InvestControl 360 após financiamento Investor falhou: %s", ic_exc)

        return (
            jsonify(
                {
                    "interest": res.data[0] if res.data else payload,
                    "project_id": str(project_uuid),
                    "investcontrol_unlocked": True,
                    "investcontrol_activated": investcontrol_activated,
                    "investcontrol_url": f"/investcontrol?project={project_uuid}",
                }
            ),
            201,
        )
    except Exception as exc:
        logger.warning("Erro ao registar financiamento no Deal Room: %s", exc)
        return jsonify({"error": {"code": "funding_error", "message": "Erro ao registar financiamento"}}), 500


@investor_bp.get("/my-investments")
@require_auth
def list_my_investments():
    """Lista compromissos/financiamentos do investidor autenticado com acesso directo ao InvestControl 360."""
    try:
        sb = _sb()
        res = (
            sb.table("deal_room_interests")
            .select("*, project_deal_room_listings(anonymized_title, sector, country_code, currency, national_talent_target_pct, vdi_decision)")
            .eq("investor_user_id", str(g.current_user.id))
            .order("updated_at", desc=True)
            .execute()
        )
        items = res.data or []
        return jsonify({"items": items, "total": len(items)}), 200
    except Exception as exc:
        if "deal_room_interests" in str(exc):
            return jsonify({"items": [], "total": 0, "migration_required": True}), 200
        logger.warning("Erro ao listar my-investments: %s", exc)
        return jsonify({"error": {"code": "investor_error", "message": "Erro ao carregar carteira do investidor"}}), 500
