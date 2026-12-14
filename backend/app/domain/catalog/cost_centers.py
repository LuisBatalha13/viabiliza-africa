"""Centros de Custos & Contabilidade Analítica (Directos, Semi-Directos & Overheads).

Estrutura os custos CAPEX e OPEX por unidade orgânica/centro de responsabilidade,
permitindo apurar Margem de Contribuição Directa, Peso de Overheads e DRE Analítica.
"""

from __future__ import annotations

from typing import Any

from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue

STANDARD_COST_CENTERS: list[dict[str, Any]] = [
    {
        "code": "CC-01",
        "label_pt": "CC-01 · Produção & Operações Directas",
        "label_en": "CC-01 · Production & Direct Operations",
        "label_fr": "CC-01 · Production & Opérations Directes",
        "nature": "direct",
        "nature_pt": "Custo Directo Produtivo",
        "nature_en": "Direct Operating Cost",
        "nature_fr": "Coût Direct de Production",
    },
    {
        "code": "CC-02",
        "label_pt": "CC-02 · Logística, Frota & Abastecimento",
        "label_en": "CC-02 · Logistics, Fleet & Supply Chain",
        "label_fr": "CC-02 · Logistique, Flotte & Approvisionnement",
        "nature": "direct",
        "nature_pt": "Custo Directo Logístico",
        "nature_en": "Direct Logistics Cost",
        "nature_fr": "Coût Direct Logistique",
    },
    {
        "code": "CC-03",
        "label_pt": "CC-03 · Comercial, Vendas & Marketing",
        "label_en": "CC-03 · Commercial, Sales & Marketing",
        "label_fr": "CC-03 · Commercial, Ventes & Marketing",
        "nature": "semi_direct",
        "nature_pt": "Estrutura Comercial",
        "nature_en": "Commercial Overhead",
        "nature_fr": "Structure Commerciale",
    },
    {
        "code": "CC-04",
        "label_pt": "CC-04 · Administração, Finanças & Estrutura Geral",
        "label_en": "CC-04 · Administration, Finance & General Overhead",
        "label_fr": "CC-04 · Administration, Finance & Frais Généraux",
        "nature": "overhead",
        "nature_pt": "Custo Fixo de Estrutura (G & A)",
        "nature_en": "General & Admin Overhead (G & A)",
        "nature_fr": "Frais Généraux & Administratifs (G & A)",
    },
    {
        "code": "CC-05",
        "label_pt": "CC-05 · Manutenção, Engenharia, Qualidade & HSE",
        "label_en": "CC-05 · Maintenance, Engineering, QA & HSE",
        "label_fr": "CC-05 · Maintenance, Ingénierie, Qualité & HSE",
        "nature": "semi_direct",
        "nature_pt": "Suporte Técnico & HSE",
        "nature_en": "Technical Support & HSE",
        "nature_fr": "Support Technique & HSE",
    },
    {
        "code": "CC-06",
        "label_pt": "CC-06 · Infraestrutura, Obras Civis & Expansão",
        "label_en": "CC-06 · Infrastructure, Civil Works & Expansion",
        "label_fr": "CC-06 · Infrastructure, Génie Civil & Expansion",
        "nature": "capex_infra",
        "nature_pt": "Implantação & Infraestrutura",
        "nature_en": "Infrastructure & Civil Capex",
        "nature_fr": "Implantation & Infrastructure",
    },
    {
        "code": "CC-07",
        "label_pt": "CC-07 · Tecnologia, Cloud, Segurança & Telecom",
        "label_en": "CC-07 · Technology, Cloud, Cybersecurity & Telecom",
        "label_fr": "CC-07 · Technologie, Cloud, Cybersécurité & Télécoms",
        "nature": "direct",
        "nature_pt": "Tecnologia & Plataformas",
        "nature_en": "Technology & Digital Platforms",
        "nature_fr": "Technologie & Plateformes Numériques",
    },
    {
        "code": "CC-08",
        "label_pt": "CC-08 · Regulatório, Licenciamento, Auditoria & Compliance",
        "label_en": "CC-08 · Regulatory, Licensing, Audit & Compliance",
        "label_fr": "CC-08 · Réglementaire, Licences, Audit & Conformité",
        "nature": "overhead",
        "nature_pt": "Conformidade & Regulatório",
        "nature_en": "Regulatory & Compliance Overhead",
        "nature_fr": "Conformité & Réglementation",
    },
]

_CC_MAP: dict[str, dict[str, Any]] = {c["code"]: c for c in STANDARD_COST_CENTERS}


def list_cost_centers(language: str = "pt") -> list[dict[str, Any]]:
    lang = normalize_report_lang(language)
    return [
        {
            "code": c["code"],
            "label_pt": c["label_pt"],
            "label_en": c["label_en"],
            "label_fr": c["label_fr"],
            "label": trilingue(lang, c["label_pt"], c["label_en"], c["label_fr"]),
            "nature": c["nature"],
            "nature_label": trilingue(lang, c["nature_pt"], c["nature_en"], c["nature_fr"]),
        }
        for c in STANDARD_COST_CENTERS
    ]


def infer_cost_center(item_type: str | None, category: str | None, description: str | None) -> str:
    """Infere o centro de custos analítico caso não tenha sido atribuído manualmente."""
    itype = (item_type or "").lower().strip()
    text = f"{category or ''} {description or ''}".lower()

    if any(k in text for k in ("regulat", "compliance", "kyc", "aml", "constitui", "certific", "auditoria", "juríd", "jurid", "aviso")):
        return "CC-08"
    if "licen" in text and not any(k in text for k in ("tecnol", "software", "saas", "cloud")):
        return "CC-08"
    if any(k in text for k in ("tecnol", "desenvolv", "cloud", "telecom", "monitoriz", "ciber", "segurança inform", "software", "erp", "api", "servidor", "hosting")):
        return "CC-07"
    if any(k in text for k in ("marketing", "comercial", "vendas", "publicidade", "distribui", "agente", "comerciant", "formaç", "formac", "sales", "commercial")):
        return "CC-03"
    if any(k in text for k in ("logístic", "logistic", "transporte", "frete", "frota", "combustível", "combustivel", "armazen", "viatura", "fleet")):
        return "CC-02"
    if any(k in text for k in ("manuten", "qualidade", "hse", "ambiente", "segurança", "laborat", "assistência", "maint", "engineering")):
        return "CC-05"
    if any(k in text for k in ("admin", "gestão", "gestao", "contabil", "escritório", "escritorio", "mobili", "renda", "overhead")):
        return "CC-04"
    if itype == "capex" and any(k in text for k in ("terreno", "obra", "infraestrutura", "armazém", "armazem", "edifício", "edificio", "constru", "civil", "furo", "subestação")):
        return "CC-06"
    return "CC-01"


def compute_cost_center_analytics(
    cost_items: list[dict[str, Any]] | list[Any] | None,
    *,
    annual_revenue_y1: float = 0.0,
    fallback_capex: float = 0.0,
    fallback_opex: float = 0.0,
    exchange_rate: float = 1.0,
    language: str = "pt",
) -> dict[str, Any]:
    """Calcula a matriz de Contabilidade Analítica por Centros de Custos e DRE Analítica."""
    lang = normalize_report_lang(language)
    fx = float(exchange_rate or 1.0)

    buckets: dict[str, dict[str, Any]] = {}

    def _ensure_bucket(code_or_name: str) -> dict[str, Any]:
        key = code_or_name.strip() or "CC-01"
        if key in buckets:
            return buckets[key]
        std = _CC_MAP.get(key)
        if std:
            buckets[key] = {
                "code": std["code"],
                "label": trilingue(lang, std["label_pt"], std["label_en"], std["label_fr"]),
                "label_pt": std["label_pt"],
                "label_en": std["label_en"],
                "label_fr": std["label_fr"],
                "nature": std["nature"],
                "nature_label": trilingue(lang, std["nature_pt"], std["nature_en"], std["nature_fr"]),
                "nature_label_pt": std["nature_pt"],
                "nature_label_en": std["nature_en"],
                "nature_label_fr": std["nature_fr"],
                "capex_base": 0.0,
                "opex_base": 0.0,
                "items_count": 0,
            }
        else:
            buckets[key] = {
                "code": key,
                "label": key,
                "label_pt": key,
                "label_en": key,
                "label_fr": key,
                "nature": "direct" if "prod" in key.lower() or "oper" in key.lower() else "overhead",
                "nature_label": trilingue(lang, "Centro Personalizado", "Custom Cost Center", "Centre Personnalisé"),
                "nature_label_pt": "Centro Personalizado",
                "nature_label_en": "Custom Cost Center",
                "nature_label_fr": "Centre Personnalisé",
                "capex_base": 0.0,
                "opex_base": 0.0,
                "items_count": 0,
            }
        return buckets[key]

    has_items = False
    for raw in (cost_items or []):
        if isinstance(raw, dict):
            itype = str(raw.get("type") or raw.get("item_type") or "").lower()
            cat = str(raw.get("category") or "")
            desc = str(raw.get("description") or "")
            tot = float(raw.get("total") or raw.get("total_amount") or 0.0)
            meta = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
            explicit_cc = raw.get("cost_center") or meta.get("cost_center")
        else:
            itype = str(getattr(getattr(raw, "item_type", None), "value", getattr(raw, "item_type", ""))).lower()
            cat = str(getattr(raw, "category", "") or "")
            desc = str(getattr(raw, "description", "") or "")
            tot = float(getattr(raw, "total_amount", 0.0) or 0.0)
            meta = getattr(raw, "metadata", None) or {}
            explicit_cc = meta.get("cost_center") if isinstance(meta, dict) else None

        if tot <= 0 or itype not in ("capex", "opex"):
            continue
        has_items = True
        cc_code = str(explicit_cc).strip() if (explicit_cc and str(explicit_cc).strip()) else infer_cost_center(itype, cat, desc)
        b = _ensure_bucket(cc_code)
        b["items_count"] += 1
        if itype == "capex":
            b["capex_base"] += tot
        else:
            b["opex_base"] += tot

    if not has_items:
        if fallback_capex > 0:
            _ensure_bucket("CC-01")["capex_base"] = round(fallback_capex * 0.65, 2)
            _ensure_bucket("CC-06")["capex_base"] = round(fallback_capex * 0.35, 2)
        if fallback_opex > 0:
            _ensure_bucket("CC-01")["opex_base"] = round(fallback_opex * 0.60, 2)
            _ensure_bucket("CC-02")["opex_base"] = round(fallback_opex * 0.15, 2)
            _ensure_bucket("CC-04")["opex_base"] = round(fallback_opex * 0.25, 2)

    tot_capex = round(sum(b["capex_base"] for b in buckets.values()), 2)
    tot_opex = round(sum(b["opex_base"] for b in buckets.values()), 2)

    centers_out: list[dict[str, Any]] = []
    direct_opex = 0.0
    semi_direct_opex = 0.0
    overhead_opex = 0.0

    for b in sorted(buckets.values(), key=lambda x: (-(x["opex_base"] + x["capex_base"]), x["code"])):
        c_val = round(b["capex_base"], 2)
        o_val = round(b["opex_base"], 2)
        if b["nature"] == "direct":
            direct_opex += o_val
        elif b["nature"] == "semi_direct":
            semi_direct_opex += o_val
        else:
            overhead_opex += o_val

        centers_out.append({
            "code": b["code"],
            "label": b["label"],
            "label_pt": b["label_pt"],
            "label_en": b["label_en"],
            "label_fr": b["label_fr"],
            "nature": b["nature"],
            "nature_label": b["nature_label"],
            "nature_label_pt": b["nature_label_pt"],
            "nature_label_en": b["nature_label_en"],
            "nature_label_fr": b["nature_label_fr"],
            "items_count": b["items_count"],
            "capex_base": c_val,
            "capex": round(c_val * fx, 2),
            "capex_share_pct": round((c_val / tot_capex * 100.0), 1) if tot_capex > 0 else 0.0,
            "opex_base": o_val,
            "opex": round(o_val * fx, 2),
            "opex_share_pct": round((o_val / tot_opex * 100.0), 1) if tot_opex > 0 else 0.0,
            "cost_to_revenue_pct": round((o_val / annual_revenue_y1 * 100.0), 1) if annual_revenue_y1 > 0 else 0.0,
        })

    rev_base = float(annual_revenue_y1 or 0.0)
    contrib_margin_base = round(rev_base - direct_opex, 2) if rev_base > 0 else 0.0
    contrib_margin_pct = round((contrib_margin_base / rev_base * 100.0), 1) if rev_base > 0 else 0.0
    analytical_ebitda_base = round(rev_base - tot_opex, 2) if rev_base > 0 else 0.0

    return {
        "total_capex_base": tot_capex,
        "total_capex": round(tot_capex * fx, 2),
        "total_opex_base": tot_opex,
        "total_opex": round(tot_opex * fx, 2),
        "direct_opex_base": round(direct_opex, 2),
        "direct_opex": round(direct_opex * fx, 2),
        "semi_direct_opex_base": round(semi_direct_opex, 2),
        "semi_direct_opex": round(semi_direct_opex * fx, 2),
        "overhead_opex_base": round(overhead_opex, 2),
        "overhead_opex": round(overhead_opex * fx, 2),
        "direct_share_pct": round((direct_opex / tot_opex * 100.0), 1) if tot_opex > 0 else 0.0,
        "overhead_share_pct": round(((semi_direct_opex + overhead_opex) / tot_opex * 100.0), 1) if tot_opex > 0 else 0.0,
        "revenue_y1_base": round(rev_base, 2),
        "revenue_y1": round(rev_base * fx, 2),
        "contribution_margin_base": contrib_margin_base,
        "contribution_margin": round(contrib_margin_base * fx, 2),
        "contribution_margin_pct": contrib_margin_pct,
        "analytical_ebitda_base": analytical_ebitda_base,
        "analytical_ebitda": round(analytical_ebitda_base * fx, 2),
        "centers": centers_out,
    }
