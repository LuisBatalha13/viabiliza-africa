"""Rotas REST do Observatório de Impacto Económico & Emprego para Governos / Estado (k ≥ 5)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from flask import Blueprint, Response, g, jsonify, request

from app.domain.enums.user_role import UserRole
from app.domain.services.gov_impact_aggregator import compute_government_impact_summary
from app.infrastructure.pdf.gov_impact_report import build_gov_impact_excel, build_gov_impact_pdf
from app.infrastructure.supabase.response_helpers import get_rows
from app.presentation.decorators.rbac import require_roles

if TYPE_CHECKING:
    from app.di.container import Container

gov_impact_bp = Blueprint("gov_impact", __name__, url_prefix="/api/v1/admin/government-impact")

_PROJECT_IMPACT_COLS = (
    "id,country,sector,status,currency,investment_amount,company_province,bankable_dossier,deleted_at"
)


def _fetch_all_projects_for_impact(container: Container) -> list[dict]:
    sb = getattr(container, "supabase_client", None)
    if sb is None:
        return []
    try:
        res = sb.table("projects").select(_PROJECT_IMPACT_COLS).is_("deleted_at", "null").limit(5000).execute()
        return get_rows(res)
    except Exception:
        return []


@gov_impact_bp.get("/summary")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def get_government_impact_summary():
    """Resumo agregado de empregos (a gerar vs. gerados), CAPEX e impostos com supressão k ≥ 5."""
    container: Container = gov_impact_bp.container  # type: ignore[attr-defined]
    country = (request.args.get("country") or "ALL").strip().upper()
    sector = (request.args.get("sector") or "all").strip().lower()
    projects = _fetch_all_projects_for_impact(container)
    summary = compute_government_impact_summary(
        projects,
        country_filter=country,
        sector_filter=sector,
    )
    return jsonify(summary), 200


@gov_impact_bp.get("/export")
@require_roles(UserRole.ADMIN, UserRole.FINANCIAL)
def export_government_impact():
    """Exporta Boletim Estatístico de Impacto Económico em PDF ou Excel (.xlsx) com selo SHA-256."""
    container: Container = gov_impact_bp.container  # type: ignore[attr-defined]
    fmt = (request.args.get("format") or "pdf").strip().lower()
    country = (request.args.get("country") or "ALL").strip().upper()
    sector = (request.args.get("sector") or "all").strip().lower()

    projects = _fetch_all_projects_for_impact(container)
    summary = compute_government_impact_summary(
        projects,
        country_filter=country,
        sector_filter=sector,
    )

    if fmt == "xlsx":
        payload = build_gov_impact_excel(summary)
        return Response(
            payload,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="Viabiliza_Impacto_Governamental_{country}.xlsx"',
                "X-Audit-SHA256": summary["audit_sha256"],
            },
        )

    payload = build_gov_impact_pdf(summary)
    return Response(
        payload,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="Viabiliza_Boletim_Impacto_{country}.pdf"',
            "X-Audit-SHA256": summary["audit_sha256"],
        },
    )
