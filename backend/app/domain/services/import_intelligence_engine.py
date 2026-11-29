"""Motor determinístico do Módulo de Inteligência de Importações (ICS, ITI, SCR Bruto/Líquido, IMI, Descompasso Agro-Indústria e Alertas)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.domain.catalog.angola_admin_divisions import list_provinces
from app.domain.catalog.economic_context import SECTOR_ECONOMIC_PROFILES
from app.domain.catalog.import_taxonomy import (
    COMMODITY_TAXONOMY,
    classify_project_import_alignment,
    get_commodity_spec,
)
from app.domain.entities.import_intelligence import ImportStatistic, IneImportCategory
from app.domain.entities.project import Project


_PROVINCES_CACHE = {p["value"].lower(): p["label"] for p in list_provinces()}


def _resolve_province_code_label(raw: str | None) -> tuple[str | None, str | None]:
    if not raw:
        return None, None
    key = raw.strip().lower()
    if key in _PROVINCES_CACHE:
        return key, _PROVINCES_CACHE[key]
    for code, label in _PROVINCES_CACHE.items():
        if label.lower() == key:
            return code, label
    return key, raw.strip()


def _f(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


@dataclass(frozen=True)
class ProjectCapacitySnapshot:
    project_id: str
    owner_id: str
    dedup_entity_key: str
    sector: str
    chain_stage: str  # primary | secondary | tertiary
    status: str
    status_weight: float
    province_code: str | None
    province_label: str | None
    matched_categories: tuple[str, ...]
    commodity_tags: tuple[str, ...]
    annual_revenue_aoa: float
    gross_substitution_aoa: float
    net_fx_substitution_aoa: float
    physical_output_qty: float
    physical_output_unit: str


def _project_status_weight(status: str) -> float:
    st = (status or "").strip().lower()
    if st in {"approved", "in_progress"}:
        return 1.0
    if st == "under_review":
        return 0.5
    return 0.0  # draft e archived não entram no SCR confirmado para evitar distorção


def extract_project_capacity_snapshot(
    project: Project,
    *,
    assumptions: dict | None = None,
    cost_items: list[dict] | None = None,
    categories_by_code: dict[str, IneImportCategory] | None = None,
) -> ProjectCapacitySnapshot:
    """Extrai capacidade anual, substituição bruta/líquida e tags de cadeia sem dupla contagem."""
    sector = project.sector.value
    aligned = classify_project_import_alignment(
        sector=sector,
        name=project.name,
        description=project.description,
        company_activity=project.company_activity,
        explicit_categories=getattr(project, "matched_import_categories", None) or None,
        explicit_commodities=getattr(project, "commodity_tags", None) or None,
    )
    matched = tuple(aligned["matched_import_categories"])
    commodities = tuple(aligned["commodity_tags"])
    stage = str(aligned["chain_stage"])

    op_drivers = (assumptions or {}).get("operational_drivers") if isinstance(assumptions, dict) else None
    annual_rev_aoa = 0.0
    physical_qty = 0.0
    physical_unit = "unid/ano"

    if isinstance(op_drivers, dict) and op_drivers:
        if stage == "primary":
            units = _f(op_drivers.get("units"), 0.0)
            yld = _f(op_drivers.get("yield_per_unit"), 0.0)
            cycles = max(1.0, _f(op_drivers.get("cycles_per_year"), 1.0))
            loss_pct = _clamp(_f(op_drivers.get("loss_rate_pct"), 0.0), 0.0, 95.0)
            price = _f(op_drivers.get("unit_price_aoa"), 0.0)
            net_qty = units * yld * cycles * (1.0 - loss_pct / 100.0)
            physical_qty = max(0.0, net_qty)
            physical_unit = "unid/ano"
            annual_rev_aoa = max(0.0, physical_qty * price)
        elif stage == "secondary":
            cap = _f(op_drivers.get("capacity_units"), 0.0)
            util = _clamp(_f(op_drivers.get("utilization_pct"), 70.0), 0.0, 100.0) / 100.0
            waste = _clamp(_f(op_drivers.get("waste_rate_pct"), 0.0), 0.0, 90.0) / 100.0
            price = _f(op_drivers.get("unit_price_aoa"), 0.0)
            physical_qty = max(0.0, cap * util * (1.0 - waste))
            annual_rev_aoa = max(0.0, physical_qty * price)

    if annual_rev_aoa <= 0.0 and isinstance(assumptions, dict):
        annual_rev_aoa = _f(assumptions.get("annual_revenue_year1"), 0.0)

    if annual_rev_aoa <= 0.0:
        # Conservador quando ainda não há premissas detalhadas: rotação anual de capital 0.85x
        annual_rev_aoa = max(0.0, float(project.investment_amount or 0) * 0.85)

    # Conversão para substituição de importação (prioriza rácio da categoria ou perfil económico)
    conv_rate = float(SECTOR_ECONOMIC_PROFILES.get(sector, {}).get("import_subst_ratio", 0.72))
    if categories_by_code and matched and matched[0] in categories_by_code:
        conv_rate = float(categories_by_code[matched[0]].default_conversion_rate)

    gross_sub = annual_rev_aoa * conv_rate

    # Estimar componente importado no OPEX/CAPEX para substituição LÍQUIDA de divisas
    imported_ratio = 0.25 if stage == "primary" else 0.35
    if cost_items:
        total_ci = sum(_f(ci.get("total_amount") or ci.get("total"), 0.0) for ci in cost_items)
        if total_ci > 0:
            imp_ci = 0.0
            for ci in cost_items:
                meta = ci.get("metadata") if isinstance(ci.get("metadata"), dict) else {}
                origin = str(meta.get("origin") or ci.get("origin") or "local").lower()
                if origin in {"imported", "importado", "import", "fx"}:
                    imp_ci += _f(ci.get("total_amount") or ci.get("total"), 0.0)
            imported_ratio = _clamp(imp_ci / total_ci, 0.05, 0.85)

    net_fx_sub = max(0.0, gross_sub * (1.0 - imported_ratio))

    prov_code, prov_label = _resolve_province_code_label(project.company_province)

    tax_id = (project.company_tax_id or "").strip().upper()
    dedup_key = f"nif:{tax_id}" if tax_id else f"proj:{project.id}"

    return ProjectCapacitySnapshot(
        project_id=str(project.id),
        owner_id=str(project.owner_id),
        dedup_entity_key=dedup_key,
        sector=sector,
        chain_stage=stage,
        status=project.status.value,
        status_weight=_project_status_weight(project.status.value),
        province_code=prov_code,
        province_label=prov_label,
        matched_categories=matched,
        commodity_tags=commodities,
        annual_revenue_aoa=annual_rev_aoa,
        gross_substitution_aoa=gross_sub,
        net_fx_substitution_aoa=net_fx_sub,
        physical_output_qty=physical_qty,
        physical_output_unit=physical_unit,
    )


def _annualize_series_aoa_usd(rows: list[ImportStatistic]) -> tuple[float, float, ImportStatistic]:
    """Normaliza séries mensais/trimestrais/anuais para base TTM anualizada (AOA e USD)."""
    ordered = sorted(rows, key=lambda r: (r.period_date, r.period), reverse=True)
    latest = ordered[0]
    ptype = latest.period_type

    if ptype == "monthly":
        window = ordered[:12]
        factor = 12.0 / len(window)
    elif ptype == "quarterly":
        window = ordered[:4]
        factor = 4.0 / len(window)
    else:
        window = ordered[:1]
        factor = 1.0

    sum_aoa = sum(float(r.import_value_aoa) for r in window) * factor
    sum_usd = 0.0
    for r in window:
        if r.import_value_usd is not None:
            sum_usd += float(r.import_value_usd)
        elif r.exchange_rate_bna and float(r.exchange_rate_bna) > 0:
            sum_usd += float(r.import_value_aoa) / float(r.exchange_rate_bna)
        else:
            sum_usd += float(r.import_value_aoa) / 915.0
    sum_usd *= factor
    return sum_aoa, sum_usd, latest


def compute_import_intelligence(
    *,
    categories: list[IneImportCategory],
    statistics: list[ImportStatistic],
    project_snapshots: list[ProjectCapacitySnapshot],
    reveal_entity_details: bool = False,
    min_k_anonymity: int = 2,
) -> dict:
    """Executa toda a lógica Etapa 1–5 com as 7 melhorias de precisão e segurança multi-tenant."""
    cats_by_code = {c.code: c for c in categories}
    stats_by_cat: dict[str, list[ImportStatistic]] = {}
    for row in statistics:
        stats_by_cat.setdefault(row.category_code, []).append(row)

    latest_periods = sorted({r.period for r in statistics}, reverse=True)
    latest_period = latest_periods[0] if latest_periods else None

    # Deduplicar projetos por NIF + categoria + estágio para não somar simulações repetidas da mesma empresa
    dedup_proj_cat: dict[tuple[str, str, str], ProjectCapacitySnapshot] = {}
    for snap in project_snapshots:
        if snap.status_weight <= 0:
            continue
        for cat_code in snap.matched_categories:
            if cat_code == "not_applicable":
                continue
            key = (snap.dedup_entity_key, cat_code, snap.chain_stage)
            existing = dedup_proj_cat.get(key)
            if existing is None or snap.gross_substitution_aoa * snap.status_weight > existing.gross_substitution_aoa * existing.status_weight:
                dedup_proj_cat[key] = snap

    # Total anualizado nacional para ICS (Taxa de Contribuição de Importação)
    annualized_cat_map: dict[str, tuple[float, float, ImportStatistic]] = {}
    total_annual_import_aoa = 0.0
    total_annual_import_usd = 0.0
    for code in cats_by_code:
        rows = stats_by_cat.get(code, [])
        if not rows:
            continue
        ann_aoa, ann_usd, latest_row = _annualize_series_aoa_usd(rows)
        annualized_cat_map[code] = (ann_aoa, ann_usd, latest_row)
        total_annual_import_aoa += ann_aoa
        total_annual_import_usd += ann_usd

    category_rows: list[dict] = []
    origin_alerts_candidates: list[dict] = []

    for code, cat in sorted(cats_by_code.items(), key=lambda kv: kv[1].sort_order):
        if code not in annualized_cat_map:
            continue
        ann_aoa, ann_usd, latest_row = annualized_cat_map[code]
        series = sorted(stats_by_cat[code], key=lambda r: (r.period_date, r.period))

        # Etapa 1: ICS e ITI (média móvel de 3 períodos)
        ics_pct = (ann_aoa / total_annual_import_aoa * 100.0) if total_annual_import_aoa > 0 else float(latest_row.structure_pct)
        recent_3 = [float(r.yoy_growth) for r in series[-3:]]
        iti_pct = sum(recent_3) / len(recent_3) if recent_3 else float(latest_row.yoy_growth)

        # Etapa 3: SCR Bruto e SCR Líquido sem dupla contagem entre Primário vs Secundário
        # Regra: se há projetos Secundários (transformação final) na categoria, eles lideram;
        # se não há secundários, conta 35% da produção primária (consumo in natura sem industrialização).
        cat_snaps = [v for (__, c_code, _), v in dedup_proj_cat.items() if c_code == code]
        sec_snaps = [s for s in cat_snaps if s.chain_stage == "secondary"]
        pri_snaps = [s for s in cat_snaps if s.chain_stage == "primary"]
        other_snaps = [s for s in cat_snaps if s.chain_stage not in {"primary", "secondary"}]

        sec_gross = sum(s.gross_substitution_aoa * s.status_weight for s in sec_snaps)
        sec_net = sum(s.net_fx_substitution_aoa * s.status_weight for s in sec_snaps)
        pri_gross = sum(s.gross_substitution_aoa * s.status_weight for s in pri_snaps)
        pri_net = sum(s.net_fx_substitution_aoa * s.status_weight for s in pri_snaps)
        other_gross = sum(s.gross_substitution_aoa * s.status_weight for s in other_snaps)
        other_net = sum(s.net_fx_substitution_aoa * s.status_weight for s in other_snaps)

        effective_gross_aoa = sec_gross + other_gross + (pri_gross * (0.35 if sec_gross > 0 else 0.70))
        effective_net_aoa = sec_net + other_net + (pri_net * (0.35 if sec_net > 0 else 0.70))

        scr_gross_pct = _clamp((effective_gross_aoa / ann_aoa * 100.0) if ann_aoa > 0 else 0.0, 0.0, 100.0)
        scr_net_pct = _clamp((effective_net_aoa / ann_aoa * 100.0) if ann_aoa > 0 else 0.0, 0.0, 100.0)
        imi_pct = _clamp(100.0 - scr_net_pct, 0.0, 100.0)

        if scr_net_pct < 10.0:
            scr_band = "insufficient"
        elif scr_net_pct <= 30.0:
            scr_band = "in_progress"
        else:
            scr_band = "sufficient"

        # Ranking de pressão normalizado (corrigido contra spikes de baixa escala):
        # 40% ICS normalizado (teto 30%) + 30% IMI + 20% ITI limitado [0..100] + 10% Prontidão Agro/Matéria-Prima
        ics_norm = _clamp((ics_pct / 30.0) * 100.0, 0.0, 100.0)
        iti_norm = _clamp(iti_pct, 0.0, 100.0)
        readiness_bonus = 90.0 if (pri_snaps and not sec_snaps) else (70.0 if cat.primary_upstream_sectors else 45.0)
        scale_factor = 1.0 if ics_pct >= 2.0 else 0.65
        pressure_score = round(
            (0.40 * ics_norm + 0.30 * imi_pct + 0.20 * iti_norm + 0.10 * readiness_bonus) * scale_factor,
            2,
        )

        # Concentração de origem (>40% num único país)
        top5 = latest_row.origin_country_top5 or []
        top_country = top5[0] if top5 else None
        top_share = _f(top_country.get("share_pct") if isinstance(top_country, dict) else 0.0, 0.0)
        concentration_risk = top_share > 40.0
        if concentration_risk and isinstance(top_country, dict):
            origin_alerts_candidates.append(
                {
                    "category_code": code,
                    "category_name": cat.name_pt,
                    "country": str(top_country.get("country", "Origem Única")),
                    "share_pct": round(top_share, 2),
                }
            )

        category_rows.append(
            {
                "category_code": code,
                "name_pt": cat.name_pt,
                "name_en": cat.name_en,
                "latest_period": latest_row.period,
                "latest_period_type": latest_row.period_type,
                "latest_import_aoa": float(latest_row.import_value_aoa),
                "latest_import_usd": float(latest_row.import_value_usd or 0),
                "annualized_import_aoa": round(ann_aoa, 2),
                "annualized_import_usd": round(ann_usd, 2),
                "structure_pct": round(float(latest_row.structure_pct), 2),
                "ics_pct": round(ics_pct, 2),
                "yoy_growth_pct": round(float(latest_row.yoy_growth), 2),
                "iti_pct": round(iti_pct, 2),
                "projects_count": len(cat_snaps),
                "upstream_projects_count": len(pri_snaps),
                "downstream_projects_count": len(sec_snaps),
                "gross_substitution_aoa": round(effective_gross_aoa, 2),
                "net_fx_substitution_aoa": round(effective_net_aoa, 2),
                "import_gap_aoa": round(max(0.0, ann_aoa - effective_net_aoa), 2),
                "scr_gross_pct": round(scr_gross_pct, 2),
                "scr_net_pct": round(scr_net_pct, 2),
                "scr_band": scr_band,
                "imi_pct": round(imi_pct, 2),
                "pressure_score": pressure_score,
                "origin_country_top5": top5,
                "continent_share": latest_row.continent_share or {},
                "concentration_risk": concentration_risk,
                "source": latest_row.source,
                "data_status": latest_row.data_status,
                "history": [
                    {
                        "period": r.period,
                        "import_value_aoa": float(r.import_value_aoa),
                        "import_value_usd": float(r.import_value_usd or 0),
                        "yoy_growth": float(r.yoy_growth),
                        "structure_pct": float(r.structure_pct),
                    }
                    for r in series[-12:]
                ],
            }
        )

    category_rows.sort(key=lambda r: r["pressure_score"], reverse=True)
    for idx, row in enumerate(category_rows, 1):
        row["pressure_rank"] = idx

    # Etapa 4: Motor Preditivo — Descompasso Agricultura -> Agroindústria (com k-anonimato e deduplicação NIF)
    cat_lookup = {r["category_code"]: r for r in category_rows}
    upstream_clusters: dict[tuple[str, str], dict] = {}
    downstream_clusters: dict[tuple[str, str], dict] = {}

    for snap in project_snapshots:
        if snap.status_weight <= 0:
            continue
        if not snap.province_code or not snap.commodity_tags:
            continue
        for ctag in snap.commodity_tags:
            spec = get_commodity_spec(ctag)
            if spec is None:
                continue
            key = (snap.province_code, ctag)
            if snap.chain_stage == "primary":
                bucket = upstream_clusters.setdefault(
                    key,
                    {
                        "province_code": snap.province_code,
                        "province_label": snap.province_label or snap.province_code,
                        "commodity_tag": ctag,
                        "entities": {},
                        "total_annual_rev_aoa": 0.0,
                        "total_physical_qty": 0.0,
                    },
                )
                ent = bucket["entities"].setdefault(
                    snap.dedup_entity_key,
                    {
                        "project_id": snap.project_id,
                        "annual_rev_aoa": snap.annual_revenue_aoa * snap.status_weight,
                        "physical_qty": snap.physical_output_qty * snap.status_weight,
                    },
                )
                # Evita duplicar simulações repetidas do mesmo NIF no mesmo produto/província
                if snap.annual_revenue_aoa * snap.status_weight > ent["annual_rev_aoa"]:
                    ent["annual_rev_aoa"] = snap.annual_revenue_aoa * snap.status_weight
                    ent["physical_qty"] = snap.physical_output_qty * snap.status_weight
            elif snap.chain_stage == "secondary":
                dbucket = downstream_clusters.setdefault(
                    key,
                    {"entities": set(), "total_annual_rev_aoa": 0.0},
                )
                dbucket["entities"].add(snap.dedup_entity_key)
                dbucket["total_annual_rev_aoa"] += snap.annual_revenue_aoa * snap.status_weight

    industrialization_opportunities: list[dict] = []
    for key, u in upstream_clusters.items():
        prov_code, ctag = key
        spec = get_commodity_spec(ctag)
        if spec is None:
            continue
        promoter_count = len(u["entities"])
        upstream_rev = sum(e["annual_rev_aoa"] for e in u["entities"].values())
        upstream_qty = sum(e["physical_qty"] for e in u["entities"].values())

        down = downstream_clusters.get(key)
        downstream_count = len(down["entities"]) if down else 0
        downstream_rev = down["total_annual_rev_aoa"] if down else 0.0

        ine_cat = cat_lookup.get(spec.category_code, {})
        ine_imi = _f(ine_cat.get("imi_pct"), 85.0)
        ine_yoy = _f(ine_cat.get("yoy_growth_pct"), 15.0)
        ine_ics = _f(ine_cat.get("ics_pct"), 5.0)

        # Há descompasso quando há oferta primária mas capacidade industrial < 35% da oferta primária
        processing_coverage_pct = _clamp((downstream_rev / upstream_rev * 100.0) if upstream_rev > 0 else 0.0, 0.0, 100.0)
        is_blind_spot = promoter_count >= 1 and processing_coverage_pct < 35.0 and ine_imi >= 50.0
        if not is_blind_spot:
            continue

        # Score de urgência industrial (0-100)
        cluster_strength = min(100.0, promoter_count * 25.0)
        gap_severity = 100.0 - processing_coverage_pct
        demand_pull = _clamp(0.6 * ine_imi + 0.4 * _clamp(ine_yoy * 2.0, 0.0, 100.0), 0.0, 100.0)
        opportunity_score = round(0.35 * cluster_strength + 0.35 * gap_severity + 0.30 * demand_pull, 1)

        # Protecção multi-tenant (k-anonimato): utilizadores comuns só veem valores agregados exactos se >= k entidades
        can_show_exact_volume = reveal_entity_details or promoter_count >= min_k_anonymity

        industrialization_opportunities.append(
            {
                "opportunity_id": f"{prov_code}:{ctag}",
                "province_code": prov_code,
                "province_label": u["province_label"],
                "commodity_tag": ctag,
                "commodity_label_pt": spec.label_pt,
                "commodity_label_en": spec.label_en,
                "ine_category_code": spec.category_code,
                "ine_category_name": ine_cat.get("name_pt", spec.category_code),
                "downstream_target_sector": spec.downstream_sector,
                "upstream_projects_count": promoter_count,
                "downstream_projects_count": downstream_count,
                "processing_coverage_pct": round(processing_coverage_pct, 1),
                "upstream_annual_value_aoa": round(upstream_rev, 2) if can_show_exact_volume else None,
                "upstream_physical_qty": round(upstream_qty, 1) if can_show_exact_volume else None,
                "privacy_masked": not can_show_exact_volume,
                "ine_imi_pct": round(ine_imi, 1),
                "ine_yoy_growth_pct": round(ine_yoy, 1),
                "ine_ics_pct": round(ine_ics, 1),
                "opportunity_score": opportunity_score,
                "recommended_plant_pt": spec.recommended_plant_pt,
                "recommended_plant_en": spec.recommended_plant_en,
                "hs_prefix": spec.default_hs_prefix,
                "prefill_query": (
                    f"sector={spec.downstream_sector}&province={prov_code}"
                    f"&commodity={ctag}&import_category={spec.category_code}"
                ),
            }
        )

    industrialization_opportunities.sort(key=lambda x: x["opportunity_score"], reverse=True)

    # Resumo executivo nacional do módulo independente
    total_gross_sub = sum(r["gross_substitution_aoa"] for r in category_rows)
    total_net_sub = sum(r["net_fx_substitution_aoa"] for r in category_rows)
    overall_scr_net = _clamp((total_net_sub / total_annual_import_aoa * 100.0) if total_annual_import_aoa > 0 else 0.0, 0.0, 100.0)
    overall_imi = round(100.0 - overall_scr_net, 2)
    avg_iti = round(
        sum(r["iti_pct"] for r in category_rows) / len(category_rows), 2
    ) if category_rows else 0.0

    # Candidatos de alerta automáticos (para o botão "Avaliar e Disparar Alertas Agora")
    alert_candidates: list[dict] = []
    for row in category_rows:
        if row["imi_pct"] >= 85.0 and row["ics_pct"] >= 4.0:
            alert_candidates.append(
                {
                    "alert_type": "high_imi",
                    "severity": "critical" if row["imi_pct"] >= 95.0 and row["ics_pct"] >= 8.0 else "high",
                    "category_code": row["category_code"],
                    "province": None,
                    "commodity_tag": None,
                    "title": f"Lacuna Crítica de Substituição em {row['name_pt']} (IMI {row['imi_pct']:.1f}%)",
                    "summary": (
                        f"A categoria representa {row['ics_pct']:.1f}% das importações ({row['annualized_import_usd'] / 1e6:,.1f}M USD/ano), "
                        f"mas a cobertura líquida de projetos é de apenas {row['scr_net_pct']:.1f}%."
                    ),
                    "recommendation": f"Priorizar originação de crédito PRODESI/BDA no sector industrial ligado a {row['name_pt']}.",
                    "metrics": {
                        "imi_pct": row["imi_pct"],
                        "scr_net_pct": row["scr_net_pct"],
                        "ics_pct": row["ics_pct"],
                        "pressure_score": row["pressure_score"],
                    },
                    "dedup_key": f"high_imi:{row['category_code']}:{latest_period or 'current'}",
                }
            )
        if row["yoy_growth_pct"] >= 20.0:
            alert_candidates.append(
                {
                    "alert_type": "yoy_surge",
                    "severity": "critical" if row["yoy_growth_pct"] >= 28.0 else "high",
                    "category_code": row["category_code"],
                    "province": None,
                    "commodity_tag": None,
                    "title": f"Pressão Acelerada de Importações: {row['name_pt']} (+{row['yoy_growth_pct']:.1f}% homólogo)",
                    "summary": (
                        f"Crescimento homólogo de +{row['yoy_growth_pct']:.1f}% (ITI 3M: +{row['iti_pct']:.1f}%), "
                        f"indicando aumento estrutural de saída de divisas."
                    ),
                    "recommendation": "Avaliar incentivos AIPEX e capacidade produtiva local substituta imediata.",
                    "metrics": {
                        "yoy_growth_pct": row["yoy_growth_pct"],
                        "iti_pct": row["iti_pct"],
                        "ics_pct": row["ics_pct"],
                    },
                    "dedup_key": f"yoy_surge:{row['category_code']}:{latest_period or 'current'}",
                }
            )
        if row["concentration_risk"]:
            top = row["origin_country_top5"][0]
            alert_candidates.append(
                {
                    "alert_type": "origin_concentration",
                    "severity": "high" if _f(top.get("share_pct")) >= 45.0 else "medium",
                    "category_code": row["category_code"],
                    "province": None,
                    "commodity_tag": None,
                    "title": f"Risco de Concentração de Origem ({top.get('country')} — { _f(top.get('share_pct')):.1f}%)",
                    "summary": (
                        f"{top.get('country')} concentra {_f(top.get('share_pct')):.1f}% das importações em {row['name_pt']}, "
                        "acima do limiar prudencial de 40%."
                    ),
                    "recommendation": "Diversificar fornecedores ou acelerar substituição produtiva doméstica.",
                    "metrics": {"country": top.get("country"), "share_pct": _f(top.get("share_pct"))},
                    "dedup_key": f"origin_concentration:{row['category_code']}:{latest_period or 'current'}",
                }
            )

    for opp in industrialization_opportunities:
        alert_candidates.append(
            {
                "alert_type": "agro_industrial_gap",
                "severity": "critical" if opp["opportunity_score"] >= 75.0 else "high",
                "category_code": opp["ine_category_code"],
                "province": opp["province_code"],
                "commodity_tag": opp["commodity_tag"],
                "title": f"Ponto Cego Agro-Indústria: {opp['commodity_label_pt']} em {opp['province_label']}",
                "summary": (
                    f"{opp['upstream_projects_count']} projecto(s) agrícolas activos sem unidade industrial correspondente suficiente "
                    f"(cobertura {opp['processing_coverage_pct']:.0f}%), enquanto {opp['ine_category_name']} cresce {opp['ine_yoy_growth_pct']:+.1f}%."
                ),
                "recommendation": opp["recommended_plant_pt"],
                "metrics": {
                    "opportunity_score": opp["opportunity_score"],
                    "upstream_projects_count": opp["upstream_projects_count"],
                    "downstream_projects_count": opp["downstream_projects_count"],
                    "ine_imi_pct": opp["ine_imi_pct"],
                    "prefill_query": opp["prefill_query"],
                },
                "dedup_key": f"agro_industrial_gap:{opp['province_code']}:{opp['commodity_tag']}",
            }
        )

    return {
        "latest_period": latest_period,
        "summary": {
            "total_annualized_import_aoa": round(total_annual_import_aoa, 2),
            "total_annualized_import_usd": round(total_annual_import_usd, 2),
            "total_gross_substitution_aoa": round(total_gross_sub, 2),
            "total_net_fx_substitution_aoa": round(total_net_sub, 2),
            "overall_scr_net_pct": round(overall_scr_net, 2),
            "overall_imi_pct": overall_imi,
            "avg_iti_pct": avg_iti,
            "categories_count": len(category_rows),
            "blind_spots_count": len(industrialization_opportunities),
            "origin_concentration_count": len(origin_alerts_candidates),
            "top_pressure_category": category_rows[0]["name_pt"] if category_rows else None,
        },
        "categories": category_rows,
        "industrialization_opportunities": industrialization_opportunities,
        "origin_concentration_risks": origin_alerts_candidates,
        "alert_candidates": alert_candidates,
        "commodity_catalog": [
            {
                "tag": c.tag,
                "label_pt": c.label_pt,
                "label_en": c.label_en,
                "category_code": c.category_code,
                "downstream_sector": c.downstream_sector,
                "recommended_plant_pt": c.recommended_plant_pt,
                "hs_prefix": c.default_hs_prefix,
            }
            for c in COMMODITY_TAXONOMY
        ],
    }
