"""Helper partilhado para extrair métricas CBA/PPP para relatórios PDF, DOCX e PPTX."""

from __future__ import annotations

from typing import Any

from app.domain.enums.promoter_type import PromoterType

PPP_SECTORS = frozenset({"roads_bridges", "ports_maritime", "airports", "water_sanitation"})
PPP_PROMOTER_TYPES = frozenset({"government_public", "ppp_concession"})


def _num(val: Any, default: float = 0.0) -> float:
    try:
        return float(val) if val is not None else default
    except (TypeError, ValueError):
        return default


def _opt_num(val: Any) -> float | None:
    try:
        return float(val) if val is not None else None
    except (TypeError, ValueError):
        return None


def extract_ppp_cba_context(
    *,
    indicators_summary: dict | None,
    cash_flows: dict | None,
    assumptions: dict | None,
    sector: str | None,
    promoter_type: str | None,
) -> dict | None:
    """Devolve contexto estruturado CBA/PPP se o projecto usar análise económica pública/construção."""
    s = indicators_summary if isinstance(indicators_summary, dict) else {}
    cf = cash_flows if isinstance(cash_flows, dict) else {}
    a = assumptions if isinstance(assumptions, dict) else {}

    sec = (sector or "other").strip().lower()
    prom = (promoter_type or a.get("promoter_type") or PromoterType.PRIVATE_CORPORATE.value).strip().lower()

    is_public_ppp = bool(s.get("is_public_ppp") or a.get("is_public_ppp") or sec in PPP_SECTORS or prom in PPP_PROMOTER_TYPES)
    construction_years = int(_num(s.get("construction_years") or cf.get("construction_years") or a.get("construction_years"), 0))
    vgf_grant_amount = _num(s.get("vgf_grant_amount") or cf.get("vgf_grant_amount") or a.get("vgf_grant_amount"), 0.0)
    vfm_savings_pct = _opt_num(s.get("vfm_savings_pct"))

    if not (is_public_ppp or construction_years > 0 or vgf_grant_amount > 0 or vfm_savings_pct is not None):
        return None

    enpv = _opt_num(s.get("enpv"))
    eirr = _opt_num(s.get("eirr"))
    bcr = _opt_num(s.get("bcr"))
    inv_total = _num(s.get("initial_investment") or cf.get("global_investment_i0"), 0.0)
    net_private = _opt_num(s.get("net_private_investment"))
    if net_private is None:
        net_private = max(0.0, inv_total - vgf_grant_amount)

    prom_enum = PromoterType(prom) if PromoterType.is_valid(prom) else PromoterType.PRIVATE_CORPORATE

    return {
        "promoter_type": prom_enum.value,
        "promoter_label_pt": prom_enum.label_pt,
        "promoter_label_en": prom_enum.label_en,
        "is_public_ppp": is_public_ppp,
        "enpv": enpv,
        "eirr": eirr,
        "bcr": bcr,
        "vfm_savings_pct": vfm_savings_pct,
        "vgf_grant_amount": vgf_grant_amount,
        "net_private_investment": net_private,
        "construction_years": construction_years,
    }
