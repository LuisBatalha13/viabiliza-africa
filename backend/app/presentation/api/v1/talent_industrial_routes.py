"""Rotas REST dos Sprints G3 & G4:
- Sprint G3 (/api/v1/talent/*): Bolsa de Talento Nacional (80-95%), Ponte Prática & Opt-In (Lei 22/11)
- Sprint G4 (/api/v1/industrial/*): Ponte Industrial OEM (China -> Angola/SADC) & Leasing Tripartido + VCI
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from uuid import UUID

from flask import Blueprint, g, jsonify, request

from app.domain.catalog.industrial_oem_catalog import (
    FINANCING_PARTNER_RATES_USD,
    INDUSTRIAL_SECTORS,
    OEM_REFERENCE_CATALOG,
    SADC_CAPITAL_GOODS_TAX_PROFILE,
    simulate_tripartite_leasing,
)
from app.domain.enums.user_role import UserRole
from app.presentation.decorators.rbac import require_auth

logger = logging.getLogger(__name__)

talent_bp = Blueprint("talent_pool", __name__, url_prefix="/api/v1/talent")
industrial_bp = Blueprint("industrial_bridge", __name__, url_prefix="/api/v1/industrial")

READINESS_LEVELS: tuple[dict[str, str], ...] = (
    {
        "id": "L1_junior_residency",
        "label_pt": "Nível 1 · Júnior em Residência Prática (Ponte Prática 3–6 meses)",
        "desc_pt": "Recém-formado universitário ou técnico em estágio supervisionado por sénior da Ordem antes da alocação definitiva.",
    },
    {
        "id": "L2_certified_operational",
        "label_pt": "Nível 2 · Técnico / Engenheiro Operacional Certificado",
        "desc_pt": "Profissional com experiência prática verificada e formação técnica pronta para operar unidades financiadas.",
    },
    {
        "id": "L3_senior_director",
        "label_pt": "Nível 3 · Sénior / Director de Obra / Perito da Ordem",
        "desc_pt": "Membro sénior OEAng/OEA/OCPCA responsável por arranque (commissioning), auditoria e mentoria de júniors.",
    },
)

PARTNER_ORDERS = ("OEAng", "OEA", "OCPCA", "OTHER", "NONE")
EDUCATION_ORIGINS = ("national_university", "technical_center", "foreign_university", "professional_order")


def _sb():
    container = getattr(talent_bp, "container", None) or getattr(industrial_bp, "container", None)
    sb = getattr(container, "supabase_client", None) if container is not None else None
    if sb is None:
        raise RuntimeError("Supabase client indisponível")
    return sb


# ============================================================================
# SPRINT G3: BOLSA DE TALENTO NACIONAL (80-95%) & PONTE PRÁTICA OPT-IN
# ============================================================================

@talent_bp.get("/catalog")
@require_auth
def get_talent_catalog():
    return (
        jsonify(
            {
                "policy": {
                    "code": "POL-03",
                    "national_talent_target_min_pct": 80,
                    "national_talent_target_max_pct": 95,
                    "legal_basis": "Opt-In Explícito + DPA Institucional (Lei 22/11 AO & 30 Países Africanos)",
                    "ponte_pratica_months": "3 a 6 meses de residência prática supervisionada",
                },
                "readiness_levels": list(READINESS_LEVELS),
                "professional_orders": list(PARTNER_ORDERS),
                "education_origins": list(EDUCATION_ORIGINS),
                "partner_institutions_sample": [
                    "OEAng · Ordem dos Engenheiros de Angola",
                    "OEA · Ordem dos Economistas de Angola",
                    "OCPCA · Ordem dos Contabilistas e Peritos Contabilistas",
                    "ISPTEC · Instituto Superior Politécnico",
                    "UAN · Universidade Agostinho Neto",
                    "UCAN · Universidade Católica de Angola",
                    "INEFOP · Formação Técnico-Profissional",
                    "CINFOTEC · Formação Tecnológica Industrial",
                ],
            }
        ),
        200,
    )


@talent_bp.post("/opt-in")
@require_auth
def register_talent_opt_in():
    """Registo voluntário (Opt-In) na Bolsa de Talento Certificado com gravação de consentimento legal."""
    body = request.get_json(silent=True) or {}
    if not bool(body.get("opt_in_consent_granted")):
        return (
            jsonify(
                {
                    "error": {
                        "code": "consent_required",
                        "message": (
                            "Conformidade Lei 22/11: é obrigatório o consentimento explícito Opt-In do titular "
                            "para integrar a Bolsa de Talento e partilhar contactos com projectos financiados."
                        ),
                    }
                }
            ),
            400,
        )

    full_name = str(body.get("full_name") or g.current_user.full_name or "").strip()
    email = str(body.get("email") or g.current_user.email or "").strip().lower()
    institution_name = str(body.get("institution_name") or "").strip()
    if len(full_name) < 3 or "@" not in email or len(institution_name) < 2:
        return jsonify({"error": {"code": "validation_error", "message": "Preencha nome completo, email válido e instituição/ordem."}}), 400

    edu = str(body.get("education_origin") or "national_university").strip()
    if edu not in EDUCATION_ORIGINS:
        edu = "national_university"
    order = str(body.get("professional_order") or "NONE").strip()
    if order not in PARTNER_ORDERS:
        order = "NONE"
    level = str(body.get("readiness_level") or "L1_junior_residency").strip()
    if level not in {r["id"] for r in READINESS_LEVELS}:
        level = "L1_junior_residency"

    years_exp = max(0.0, float(body.get("years_practical_experience") or 0))
    now_iso = datetime.now(timezone.utc).isoformat()
    payload = {
        "user_id": str(g.current_user.id),
        "full_name": full_name[:160],
        "email": email[:160],
        "phone": str(body.get("phone") or "").strip()[:40] or None,
        "country_code": str(body.get("country_code") or "AO").strip().upper()[:2],
        "nationality_code": str(body.get("nationality_code") or "AO").strip().upper()[:2],
        "education_origin": edu,
        "institution_name": institution_name[:160],
        "professional_order": order,
        "order_license_number": str(body.get("order_license_number") or "").strip()[:80] or None,
        "specialty_sector": str(body.get("specialty_sector") or "manufacturing").strip().lower()[:60],
        "readiness_level": level,
        "years_practical_experience": years_exp,
        "practical_residency_completed": bool(body.get("practical_residency_completed", years_exp >= 1.0)),
        "opt_in_consent_granted": True,
        "opt_in_consent_at": now_iso,
        "verification_status": "verified_by_order" if (order != "NONE" and body.get("order_license_number")) else "pending_institution",
        "availability_status": "available",
        "bio_summary": str(body.get("bio_summary") or "").strip()[:400] or None,
        "updated_at": now_iso,
    }
    try:
        sb = _sb()
        res = sb.table("talent_pool_profiles").upsert(payload, on_conflict="email").execute()
        # Regista também o consentimento granular na tabela oficial da SQL 083 (best-effort)
        try:
            sb.table("user_privacy_consents").upsert(
                {
                    "user_id": str(g.current_user.id),
                    "consent_type": "talent_pool_order_university_opt_in",
                    "country_code": payload["country_code"],
                    "granted": True,
                    "updated_at": now_iso,
                },
                on_conflict="user_id,consent_type",
            ).execute()
        except Exception:
            pass
        return jsonify({"profile": res.data[0] if res.data else payload, "opt_in_recorded": True}), 201
    except Exception as exc:
        logger.warning("Erro ao registar talento Opt-In: %s", exc)
        return jsonify({"error": {"code": "talent_error", "message": "Verifique se a migração SQL 086 foi executada."}}), 500


@talent_bp.get("/pool")
@require_auth
def list_talent_pool():
    """Pesquisa profissionais consentidos (Opt-In) por país, sector, Ordem e nível de prontidão."""
    country = (request.args.get("country") or "").strip().upper()
    sector = (request.args.get("sector") or "").strip().lower()
    order = (request.args.get("order") or "").strip()
    level = (request.args.get("level") or "").strip()
    try:
        sb = _sb()
        q = sb.table("talent_pool_profiles").select("*").eq("opt_in_consent_granted", True)
        if country and country != "ALL":
            q = q.eq("country_code", country)
        if sector and sector != "all":
            q = q.eq("specialty_sector", sector)
        if order and order != "ALL":
            q = q.eq("professional_order", order)
        if level and level != "ALL":
            q = q.eq("readiness_level", level)
        rows = (q.order("updated_at", desc=True).limit(120).execute()).data or []
        return jsonify({"items": rows, "total": len(rows), "migration_required": False}), 200
    except Exception as exc:
        if "talent_pool_profiles" in str(exc):
            return jsonify({"items": [], "total": 0, "migration_required": True}), 200
        logger.warning("Erro ao listar bolsa de talento: %s", exc)
        return jsonify({"error": {"code": "talent_error", "message": "Erro ao carregar bolsa de talento"}}), 500


@talent_bp.post("/projects/<uuid:project_id>/allocate")
@require_auth
def allocate_talent_to_project(project_id: UUID):
    """Aloca talento nacional (ou residência prática) a um projecto financiado."""
    body = request.get_json(silent=True) or {}
    talent_id = str(body.get("talent_profile_id") or "").strip()
    role_title = str(body.get("role_title") or "Engenheiro / Técnico Operacional").strip()
    alloc_type = str(body.get("allocation_type") or "operational_staff").strip()
    if not talent_id:
        return jsonify({"error": {"code": "validation_error", "message": "Informe talent_profile_id"}}), 400
    if alloc_type not in ("practical_residency_3_6m", "operational_staff", "senior_commissioning"):
        alloc_type = "operational_staff"

    payload = {
        "project_id": str(project_id),
        "talent_profile_id": talent_id,
        "role_title": role_title[:140],
        "allocation_type": alloc_type,
        "is_national_talent": bool(body.get("is_national_talent", True)),
        "status": "in_residency" if alloc_type == "practical_residency_3_6m" else "active",
        "allocated_by": str(g.current_user.id),
        "notes": str(body.get("notes") or "").strip()[:300] or None,
    }
    try:
        sb = _sb()
        res = sb.table("project_talent_allocations").upsert(payload, on_conflict="project_id,talent_profile_id").execute()
        return jsonify({"allocation": res.data[0] if res.data else payload}), 201
    except Exception as exc:
        logger.warning("Erro ao alocar talento: %s", exc)
        return jsonify({"error": {"code": "talent_error", "message": "Erro ao alocar profissional ao projecto"}}), 500


@talent_bp.get("/projects/<uuid:project_id>/readiness")
@require_auth
def get_project_talent_readiness(project_id: UUID):
    """Calcula a taxa real de Conteúdo Local / Talento Nacional do projecto face à meta 80-95%."""
    try:
        sb = _sb()
        res = (
            sb.table("project_talent_allocations")
            .select("*, talent_pool_profiles(full_name, professional_order, institution_name, readiness_level, nationality_code)")
            .eq("project_id", str(project_id))
            .execute()
        )
        rows = res.data or []
        total = len(rows)
        national = sum(1 for r in rows if r.get("is_national_talent"))
        pct = round((national / total) * 100.0, 1) if total > 0 else 0.0
        residency_cnt = sum(1 for r in rows if r.get("allocation_type") == "practical_residency_3_6m")
        return (
            jsonify(
                {
                    "project_id": str(project_id),
                    "total_allocated": total,
                    "national_allocated": national,
                    "national_talent_pct": pct,
                    "target_range_pct": [80, 95],
                    "meets_80_95_policy": pct >= 80.0 if total > 0 else False,
                    "in_practical_residency_count": residency_cnt,
                    "allocations": rows,
                }
            ),
            200,
        )
    except Exception as exc:
        if "project_talent_allocations" in str(exc):
            return jsonify({"project_id": str(project_id), "total_allocated": 0, "national_talent_pct": 0.0, "migration_required": True}), 200
        return jsonify({"error": {"code": "talent_error", "message": "Erro ao calcular prontidão de talento"}}), 500


# ============================================================================
# SPRINT G4: PONTE INDUSTRIAL OEM (CHINA -> ANGOLA/SADC) & LEASING TRIPARTIDO
# ============================================================================

@industrial_bp.get("/oem-catalog")
@require_auth
def list_industrial_oem_catalog():
    """Lista equipamentos OEM verificados dos 4 sectores produtivos (DB + Catálogo SSoT de referência)."""
    sector = (request.args.get("sector") or "").strip().lower()
    items = list(OEM_REFERENCE_CATALOG)
    migration_required = False
    try:
        sb = _sb()
        db_rows = (sb.table("industrial_oem_catalog").select("*").eq("is_active", True).limit(200).execute()).data or []
        if db_rows:
            known = {r["oem_code"] for r in db_rows}
            items = db_rows + [r for r in items if r["oem_code"] not in known]
    except Exception as exc:
        if "industrial_oem_catalog" in str(exc):
            migration_required = True

    if sector and sector != "all":
        items = [it for it in items if str(it.get("sector_code")).lower() == sector]

    return (
        jsonify(
            {
                "sectors": list(INDUSTRIAL_SECTORS),
                "financing_partners": [
                    {"id": k, "label_pt": v["label_pt"], "annual_rate_usd_pct": round(v["annual_rate_usd"] * 100, 2)}
                    for k, v in FINANCING_PARTNER_RATES_USD.items()
                ],
                "supported_countries": list(SADC_CAPITAL_GOODS_TAX_PROFILE.keys()),
                "items": items,
                "total": len(items),
                "migration_required": migration_required,
            }
        ),
        200,
    )


@industrial_bp.post("/leasing/simulate")
@require_auth
def simulate_industrial_leasing():
    """Simula VCI Landed Cost + Leasing Industrial Tripartido (determinístico)."""
    body = request.get_json(silent=True) or {}
    oem_code = str(body.get("oem_code") or "").strip().upper()
    oem_item = next((x for x in OEM_REFERENCE_CATALOG if x["oem_code"] == oem_code), None)
    if oem_item is None:
        return jsonify({"error": {"code": "not_found", "message": "Código OEM não encontrado no catálogo."}}), 404

    sim = simulate_tripartite_leasing(
        oem_item=oem_item,
        destination_country=str(body.get("destination_country") or "AO"),
        quantity=int(body.get("quantity") or 1),
        financing_partner_type=str(body.get("financing_partner_type") or "local_bank"),
        lease_term_months=int(body.get("lease_term_months") or 60),
        down_payment_pct=float(body.get("down_payment_pct") or 15.0),
        apply_investment_incentive=bool(body.get("apply_investment_incentive", False)),
    )
    return jsonify(sim), 200


@industrial_bp.post("/leasing/requests")
@require_auth
def create_tripartite_leasing_request():
    """Regista pedido formal de estruturação de Leasing Industrial Tripartido (OEM + Banco/DFI + Viabiliza)."""
    body = request.get_json(silent=True) or {}
    oem_code = str(body.get("oem_code") or "").strip().upper()
    oem_item = next((x for x in OEM_REFERENCE_CATALOG if x["oem_code"] == oem_code), None)
    if oem_item is None:
        return jsonify({"error": {"code": "not_found", "message": "Código OEM não encontrado."}}), 404

    sim = simulate_tripartite_leasing(
        oem_item=oem_item,
        destination_country=str(body.get("destination_country") or "AO"),
        quantity=int(body.get("quantity") or 1),
        financing_partner_type=str(body.get("financing_partner_type") or "local_bank"),
        lease_term_months=int(body.get("lease_term_months") or 60),
        down_payment_pct=float(body.get("down_payment_pct") or 15.0),
        apply_investment_incentive=bool(body.get("apply_investment_incentive", False)),
    )
    vci = sim["vci_breakdown"]
    lease = sim["tripartite_leasing"]
    payload = {
        "project_id": str(body["project_id"]) if body.get("project_id") else None,
        "requester_user_id": str(g.current_user.id),
        "oem_code": oem_code,
        "equipment_name": oem_item["equipment_name"],
        "destination_country": sim["destination_country"],
        "quantity": sim["quantity"],
        "fob_total_usd": vci["fob_total_usd"],
        "estimated_cif_usd": vci["cif_total_usd"],
        "estimated_customs_duties_usd": vci["total_duties_and_taxes_usd"],
        "estimated_vci_landed_cost_usd": vci["vci_landed_cost_total_usd"],
        "financing_partner_type": lease["financing_partner_type"],
        "lease_term_months": lease["lease_term_months"],
        "down_payment_pct": lease["down_payment_pct"],
        "estimated_monthly_lease_usd": lease["estimated_monthly_lease_usd"],
        "local_engineers_assigned": bool(body.get("local_engineers_assigned", True)),
        "status": "vci_simulated",
        "notes": str(body.get("notes") or "").strip()[:500] or None,
    }
    try:
        sb = _sb()
        res = sb.table("tripartite_leasing_requests").insert(payload).execute()
        return jsonify({"request": res.data[0] if res.data else payload, "simulation": sim}), 201
    except Exception as exc:
        logger.warning("Erro ao gravar pedido de leasing tripartido: %s", exc)
        return jsonify({"error": {"code": "leasing_error", "message": "Verifique se a migração SQL 086 foi executada."}}), 500


@industrial_bp.get("/leasing/requests")
@require_auth
def list_tripartite_leasing_requests():
    try:
        sb = _sb()
        q = sb.table("tripartite_leasing_requests").select("*")
        if g.current_user.role != UserRole.ADMIN:
            q = q.eq("requester_user_id", str(g.current_user.id))
        rows = (q.order("created_at", desc=True).limit(100).execute()).data or []
        return jsonify({"items": rows, "total": len(rows), "migration_required": False}), 200
    except Exception as exc:
        if "tripartite_leasing_requests" in str(exc):
            return jsonify({"items": [], "total": 0, "migration_required": True}), 200
        return jsonify({"error": {"code": "leasing_error", "message": "Erro ao carregar pedidos de leasing"}}), 500
