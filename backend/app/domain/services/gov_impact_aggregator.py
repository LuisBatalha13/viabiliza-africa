"""Motor Determinístico de Impacto Económico para Governos & Estado (k ≥ 5 APD/POPIA).

Agrega indicadores macroeconómicos a partir dos estudos e projectos da plataforma:
- Empregos directos e indirectos A GERAR (pipeline de estudos viáveis/aprovados)
- Empregos directos e indirectos EFECTIVAMENTE GERADOS (projectos em execução/financiados)
- CAPEX privado mobilizado, massa salarial, arrecadação fiscal e substituição de importações
- Quebra por País, Província e Sector com supressão estatística obrigatória `k >= 5`
  (células com < 5 projectos são agregadas em "Outros / Protegido (k < 5)").
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from app.domain.catalog.economic_context import SECTOR_ECONOMIC_PROFILES

MIN_K_ANONYMITY = 5

# Taxas de câmbio aproximadas de referência para consolidação multi-moeda em USD (fallback seguro)
_FX_TO_USD: dict[str, float] = {
    "USD": 1.0,
    "EUR": 1.08,
    "AOA": 1.0 / 920.0,
    "ZAR": 1.0 / 18.2,
    "MZN": 1.0 / 63.8,
    "NAD": 1.0 / 18.2,
    "BWP": 1.0 / 13.6,
    "ZMW": 1.0 / 26.5,
    "NGN": 1.0 / 1550.0,
    "KES": 1.0 / 129.0,
    "GHS": 1.0 / 15.2,
    "MAD": 1.0 / 10.0,
    "EGP": 1.0 / 49.0,
    "XOF": 1.0 / 610.0,
    "XAF": 1.0 / 610.0,
}

_EXECUTING_STATUSES = frozenset({"approved", "in_execution", "executing", "funded", "active", "completed"})


def _to_usd(amount: float, currency: str) -> float:
    rate = _FX_TO_USD.get((currency or "USD").upper(), 1.0)
    return round(float(amount or 0.0) * rate, 2)


def _extract_project_jobs(project: dict[str, Any]) -> tuple[int, int]:
    """Extrai (empregos_directos, empregos_indirectos) de um registo de projecto."""
    dossier = project.get("bankable_dossier") if isinstance(project.get("bankable_dossier"), dict) else {}
    oper = dossier.get("operational") if isinstance(dossier.get("operational"), dict) else {}
    esg = dossier.get("esg") if isinstance(dossier.get("esg"), dict) else {}

    raw_direct = esg.get("jobs_created") or oper.get("workers_count")
    if raw_direct is not None:
        try:
            direct = max(0, int(float(raw_direct)))
        except (TypeError, ValueError):
            direct = 0
    else:
        # Estimativa prudente conservadora quando não preenchido (1 emprego por 50k USD CAPEX, mín 5, máx 400)
        capex_usd = _to_usd(float(project.get("investment_amount") or 0.0), str(project.get("currency") or "AOA"))
        direct = max(5, min(400, int(round(capex_usd / 50_000.0)))) if capex_usd > 0 else 0

    sector_key = str(project.get("sector") or "general").strip().lower()
    mult = float((SECTOR_ECONOMIC_PROFILES.get(sector_key) or {}).get("indirect_jobs_mult") or 2.1)
    indirect = int(round(direct * mult))
    return direct, indirect


def _aggregate_with_k_suppression(
    rows: list[dict[str, Any]],
    *,
    group_key: str,
    k_min: int = MIN_K_ANONYMITY,
) -> list[dict[str, Any]]:
    buckets: dict[str, dict[str, Any]] = {}
    for r in rows:
        label = str(r.get(group_key) or "Não especificado").strip() or "Não especificado"
        b = buckets.setdefault(
            label,
            {
                "group": label,
                "projects_count": 0,
                "direct_jobs_planned": 0,
                "indirect_jobs_planned": 0,
                "direct_jobs_realized": 0,
                "indirect_jobs_realized": 0,
                "capex_usd": 0.0,
                "estimated_annual_tax_usd": 0.0,
                "k_suppressed": False,
            },
        )
        b["projects_count"] += 1
        b["direct_jobs_planned"] += r["direct_jobs_planned"]
        b["indirect_jobs_planned"] += r["indirect_jobs_planned"]
        b["direct_jobs_realized"] += r["direct_jobs_realized"]
        b["indirect_jobs_realized"] += r["indirect_jobs_realized"]
        b["capex_usd"] = round(b["capex_usd"] + r["capex_usd"], 2)
        b["estimated_annual_tax_usd"] = round(b["estimated_annual_tax_usd"] + r["estimated_annual_tax_usd"], 2)

    published: list[dict[str, Any]] = []
    protected = {
        "group": f"Outros / Protegido (k < {k_min} · Privacidade APD/POPIA)",
        "projects_count": 0,
        "direct_jobs_planned": 0,
        "indirect_jobs_planned": 0,
        "direct_jobs_realized": 0,
        "indirect_jobs_realized": 0,
        "capex_usd": 0.0,
        "estimated_annual_tax_usd": 0.0,
        "k_suppressed": True,
    }

    for b in sorted(buckets.values(), key=lambda x: x["projects_count"], reverse=True):
        if b["projects_count"] >= k_min:
            published.append(b)
        else:
            protected["projects_count"] += b["projects_count"]
            protected["direct_jobs_planned"] += b["direct_jobs_planned"]
            protected["indirect_jobs_planned"] += b["indirect_jobs_planned"]
            protected["direct_jobs_realized"] += b["direct_jobs_realized"]
            protected["indirect_jobs_realized"] += b["indirect_jobs_realized"]
            protected["capex_usd"] = round(protected["capex_usd"] + b["capex_usd"], 2)
            protected["estimated_annual_tax_usd"] = round(
                protected["estimated_annual_tax_usd"] + b["estimated_annual_tax_usd"], 2
            )

    if protected["projects_count"] > 0:
        published.append(protected)
    return published


def compute_government_impact_summary(
    projects: list[dict[str, Any]],
    *,
    country_filter: str | None = None,
    sector_filter: str | None = None,
    k_min: int = MIN_K_ANONYMITY,
) -> dict[str, Any]:
    """Calcula o Boletim Agregado de Impacto Económico e Emprego com anonimização k ≥ 5."""
    cc_filter = (country_filter or "").strip().upper()
    sec_filter = (sector_filter or "").strip().lower()

    enriched: list[dict[str, Any]] = []
    for p in projects or []:
        if p.get("deleted_at"):
            continue
        cc = str(p.get("country") or "AO").strip().upper()
        sec = str(p.get("sector") or "general").strip().lower()
        if cc_filter and cc_filter != "ALL" and cc != cc_filter:
            continue
        if sec_filter and sec_filter != "all" and sec != sec_filter:
            continue

        direct, indirect = _extract_project_jobs(p)
        capex_usd = _to_usd(float(p.get("investment_amount") or 0.0), str(p.get("currency") or "AOA"))
        status = str(p.get("status") or "draft").strip().lower()
        is_executing = status in _EXECUTING_STATUSES

        # Estimativa prudente de receita fiscal anual (II + IVA + IRT ~ 6.5% do CAPEX em operação plena)
        est_tax_usd = round(capex_usd * 0.065, 2)

        enriched.append(
            {
                "country": cc,
                "province": str(p.get("company_province") or "Não especificada").strip() or "Não especificada",
                "sector": sec,
                "is_executing": is_executing,
                "direct_jobs_planned": direct,
                "indirect_jobs_planned": indirect,
                "direct_jobs_realized": direct if is_executing else 0,
                "indirect_jobs_realized": indirect if is_executing else 0,
                "capex_usd": capex_usd,
                "estimated_annual_tax_usd": est_tax_usd,
            }
        )

    total_projects = len(enriched)
    executing_projects = sum(1 for r in enriched if r["is_executing"])
    direct_planned = sum(r["direct_jobs_planned"] for r in enriched)
    indirect_planned = sum(r["indirect_jobs_planned"] for r in enriched)
    direct_realized = sum(r["direct_jobs_realized"] for r in enriched)
    indirect_realized = sum(r["indirect_jobs_realized"] for r in enriched)
    total_capex_usd = round(sum(r["capex_usd"] for r in enriched), 2)
    total_tax_usd = round(sum(r["estimated_annual_tax_usd"] for r in enriched), 2)

    by_country = _aggregate_with_k_suppression(enriched, group_key="country", k_min=k_min)
    by_province = _aggregate_with_k_suppression(enriched, group_key="province", k_min=k_min)
    by_sector = _aggregate_with_k_suppression(enriched, group_key="sector", k_min=k_min)

    generated_at = datetime.now(timezone.utc).isoformat()
    canonical = {
        "country_filter": cc_filter or "ALL",
        "sector_filter": sec_filter or "ALL",
        "total_projects": total_projects,
        "direct_planned": direct_planned,
        "direct_realized": direct_realized,
        "total_capex_usd": total_capex_usd,
    }
    audit_sha256 = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode("utf-8")).hexdigest()

    return {
        "generated_at": generated_at,
        "filters": {"country": cc_filter or "ALL", "sector": sec_filter or "ALL"},
        "privacy_governance": {
            "k_anonymity_threshold": k_min,
            "standard": "Lei n.º 22/11 (APD Angola) · POPIA (ZA) · NDPA (NG) · VFTA-DQ-001",
            "individual_company_data_exposed": False,
        },
        "headline": {
            "total_projects": total_projects,
            "executing_projects": executing_projects,
            "pipeline_projects": max(0, total_projects - executing_projects),
            "direct_jobs_planned": direct_planned,
            "indirect_jobs_planned": indirect_planned,
            "total_jobs_planned": direct_planned + indirect_planned,
            "direct_jobs_realized": direct_realized,
            "indirect_jobs_realized": indirect_realized,
            "total_jobs_realized": direct_realized + indirect_realized,
            "capex_mobilized_usd": total_capex_usd,
            "estimated_annual_tax_usd": total_tax_usd,
        },
        "by_country": by_country,
        "by_province": by_province,
        "by_sector": by_sector,
        "audit_sha256": audit_sha256,
    }
