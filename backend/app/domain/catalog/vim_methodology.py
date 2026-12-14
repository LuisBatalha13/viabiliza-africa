"""Motor metodológico unificado VIM® (Viabiliza Investment Methodology®) & VIRI®.

Unifica sem duplicação:
- O ciclo de 7 Estágios VIM® (IDEAR → ANALISAR → VALIDAR → ESTRUTURAR → FINANCIAR → IMPLEMENTAR → MONITORIZAR)
- Os Stage-Gates de precisão UNIDO IPPA Módulo 1 (±30% / ±20% / ±10% / ±5%) e o modo Expansão (Módulo 6)
- O motor quantitativo VUIFF v1.0 (vuiff_framework.py) para emitir o Índice Oficial VIRI® (Classes A+ a D)
- O gerador de Opportunity Profile (VIM-OPP ±30%) alimentado directamente pelo catálogo ACIP de 700 itens.
"""

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from typing import Any

from app.domain.catalog.cost_products_700 import build_700_cost_products
from app.domain.catalog.economic_context import SECTOR_ECONOMIC_PROFILES
from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue
from app.domain.catalog.vuiff_framework import (
    compute_vuiff_assessment,
    get_country_institutional_profile,
)
from app.domain.enums.vim_enums import ProjectMode, StudyTier, VIMStage

VIM_NAME = "VIM® — Viabiliza Investment Methodology"
VIM_VERSION = "1.0"
VIRI_NAME = "VIRI® — Viabiliza Investment Readiness Index"

# Factores de conversão económica ECBA por país (UNIDO IPPA Mód. 5 / Little & Mirrlees)
ECBA_COUNTRY_DEFAULTS: dict[str, dict[str, float]] = {
    "AO": {"scf": 0.90, "swr": 0.72, "ser_premium_pct": 12.0, "social_discount_rate_pct": 10.0},
    "MZ": {"scf": 0.91, "swr": 0.75, "ser_premium_pct": 10.0, "social_discount_rate_pct": 10.0},
    "ZA": {"scf": 0.95, "swr": 0.85, "ser_premium_pct": 5.0, "social_discount_rate_pct": 8.0},
    "NA": {"scf": 0.94, "swr": 0.82, "ser_premium_pct": 6.0, "social_discount_rate_pct": 9.0},
    "BW": {"scf": 0.95, "swr": 0.84, "ser_premium_pct": 5.0, "social_discount_rate_pct": 8.0},
    "ZM": {"scf": 0.89, "swr": 0.70, "ser_premium_pct": 14.0, "social_discount_rate_pct": 10.5},
}
_DEFAULT_ECBA_FACTORS: dict[str, float] = {
    "scf": 0.92,
    "swr": 0.78,
    "ser_premium_pct": 10.0,
    "social_discount_rate_pct": 10.0,
}


def get_ecba_conversion_factors(country_code: str | None) -> dict[str, float]:
    """Devolve SCF, SWR, prémio SER (%) e taxa social de desconto para análise ECBA."""
    code = (country_code or "AO").strip().upper()
    return dict(ECBA_COUNTRY_DEFAULTS.get(code, _DEFAULT_ECBA_FACTORS))

# Mapeamento directo entre os 20 sectores do ProjectSector e as 7 famílias ACIP
SECTOR_TO_ACIP_CATEGORIES: dict[str, tuple[str, ...]] = {
    "agriculture": ("agriculture", "equipment", "labor"),
    "agroindustry": ("agriculture", "equipment", "energy"),
    "livestock": ("agriculture", "equipment", "logistics"),
    "fisheries": ("equipment", "logistics", "energy"),
    "manufacturing": ("equipment", "energy", "construction"),
    "energy": ("energy", "equipment", "construction"),
    "construction": ("construction", "equipment", "labor"),
    "transport": ("logistics", "equipment", "technology"),
    "mining": ("equipment", "energy", "logistics"),
    "services": ("technology", "labor", "logistics"),
    "health": ("equipment", "technology", "construction"),
    "education": ("technology", "construction", "labor"),
    "roads_bridges": ("construction", "equipment", "logistics"),
    "ports_maritime": ("construction", "logistics", "equipment"),
    "airports": ("construction", "technology", "logistics"),
    "water_sanitation": ("construction", "equipment", "energy"),
    "tourism": ("construction", "energy", "labor"),
    "technology": ("technology", "labor", "energy"),
    "retail": ("logistics", "technology", "construction"),
    "real_estate": ("construction", "energy", "labor"),
    "other": ("construction", "equipment", "technology"),
}

_SUPPORT_STUDIES_BY_TIER: dict[str, list[dict[str, str]]] = {
    StudyTier.OPPORTUNITY.value: [
        {
            "code": "SUP-MKT-LITE",
            "title_pt": "Estudo Preliminar de Procura & Preços Regionais",
            "title_en": "Preliminary Demand & Regional Pricing Scan",
            "title_fr": "Étude Préliminaire de la Demande & Prix Régionaux",
        },
        {
            "code": "SUP-LOC-SITE",
            "title_pt": "Triagem Geográfica, Energia, Água & Acessos",
            "title_en": "Site Screening, Utilities & Logistics Access",
            "title_fr": "Repérage Géographique, Énergie, Eau & Accès Logistiques",
        },
    ],
    StudyTier.PRE_FEASIBILITY.value: [
        {
            "code": "SUP-INPUTS",
            "title_pt": "Insumos, Matérias-Primas & Substituição de Importações",
            "title_en": "Inputs, Raw Materials & Import Substitution",
            "title_fr": "Intrants, Matières Premières & Substitution aux Importations",
        },
        {
            "code": "SUP-TECH-OPT",
            "title_pt": "Selecção Tecnológica & Capacidade Instalada",
            "title_en": "Technology Alternatives & Plant Capacity Sizing",
            "title_fr": "Choix Technologiques & Dimensionnement de Capacité",
        },
    ],
    StudyTier.FULL_FEASIBILITY.value: [
        {
            "code": "SUP-EIA-ESMS",
            "title_pt": "Avaliação de Impacto Ambiental & Social (IFC PS1–PS8)",
            "title_en": "Environmental & Social Impact Assessment (IFC PS1–PS8)",
            "title_fr": "Étude d'Impact Environnemental & Social (SFI PS1–PS8)",
        },
        {
            "code": "SUP-ENG-PIP",
            "title_pt": "Engenharia Base & Plano de Implementação (WBS / CPM)",
            "title_en": "Basic Engineering & Project Implementation Plan (WBS / CPM)",
            "title_fr": "Ingénierie de Base & Plan de Mise en Œuvre (WBS / CPM)",
        },
    ],
    StudyTier.BANKABLE_APPRAISAL.value: [
        {
            "code": "SUP-DFI-ECBA",
            "title_pt": "Análise Económica de Preços-Sombra (ECBA) & Covenants",
            "title_en": "Economic Cost-Benefit Shadow Pricing (ECBA) & Covenants",
            "title_fr": "Analyse Économique Coûts-Avantages (ECBA) & Covenants",
        },
        {
            "code": "SUP-VAL-LAB",
            "title_pt": "Reconciliação Econométrica Independente (Validation Lab)",
            "title_en": "Independent Econometric Reconciliation (Validation Lab)",
            "title_fr": "Réconciliation Économétrique Indépendante (Validation Lab)",
        },
    ],
}

_VIM_STAGE_FR_MAP: dict[str, str] = {
    VIMStage.IDEAR.value: "1. Idéation (Identification)",
    VIMStage.ANALISAR.value: "2. Analyser (Marché & Technique)",
    VIMStage.VALIDAR.value: "3. Valider (Faisabilité & Lab)",
    VIMStage.ESTRUTURAR.value: "4. Structurer (Capital & Risques)",
    VIMStage.FINANCIAR.value: "5. Financer (Funding & IPO)",
    VIMStage.IMPLEMENTAR.value: "6. Mettre en Œuvre (WBS & PIP)",
    VIMStage.MONITORIZAR.value: "7. Suivre (KPI & Covenants)",
}

_STUDY_TIER_FR_MAP: dict[str, str] = {
    StudyTier.OPPORTUNITY.value: "Étude d'Opportunité (±30%)",
    StudyTier.PRE_FEASIBILITY.value: "Étude de Préfaisabilité (±20%)",
    StudyTier.FULL_FEASIBILITY.value: "Faisabilité Complète (±10%)",
    StudyTier.BANKABLE_APPRAISAL.value: "Évaluation Bancable / IFD (±5%)",
}

_PROJECT_MODE_FR_MAP: dict[str, str] = {
    ProjectMode.GREENFIELD.value: "Nouveau Projet (Greenfield)",
    ProjectMode.EXPANSION_MODERNIZATION.value: "Expansion / Modernisation (Brownfield · IPPA Mod. 6)",
}

_VIM_MODULES_META: tuple[tuple[str, str, str, str, str], ...] = (
    ("VIM-OPP", "Ideação & Perfil de Oportunidade (±30%)", "Opportunity Identification (±30%)", "Idéation & Profil d'Opportunité (±30%)", "idear"),
    ("VIM-MKT", "Mercado, Procura & TAM/SAM/SOM", "Market & Demand Appraisal", "Marché, Demande & TAM/SAM/SOM", "analisar"),
    ("VIM-TEC", "Engenharia, Tecnologia & Operações", "Technical & Operational Feasibility", "Ingénierie, Technologie & Opérations", "analisar"),
    ("VIM-FIN", "Modelagem Financeira, Fluxos & Bancabilidade", "Financial Modeling & Bankability", "Modélisation Financière, Flux & Bancabilité", "validar"),
    ("VIM-ECO", "Impacto Económico, VAB & ECBA", "Economic Impact, GVA & ECBA", "Impact Économique, VAB & ECBA", "validar"),
    ("VIM-RISK", "Riscos, Sensibilidade & Monte Carlo", "Risk, Sensitivity & Monte Carlo", "Risques, Sensibilité & Monte-Carlo", "estruturar"),
    ("VIM-ESG", "Sustentabilidade, IFC PS1–PS8 & Governança", "ESG, IFC PS1–PS8 & Governance", "Durabilité, SFI PS1–PS8 & Gouvernance", "estruturar"),
    ("VIM-EXP", "Expansão & Modernização (Fluxo Incremental)", "Expansion & Modernization (Incremental)", "Expansion & Modernisation (Flux Incrémental)", "estruturar"),
    ("VIM-FUND", "Funding Match (Banca, DFIs & Garantias)", "Funding Match (Banks, DFIs & Guarantees)", "Appariement Financier (Banques, IFD & Garanties)", "financiar"),
    ("VIM-IPO", "Prontidão IPO / Mercado de Capitais", "IPO & Capital Markets Readiness", "Préparation IPO / Marchés de Capitaux", "financiar"),
)


def _localize_support_studies(tier_val: str, lang: str) -> list[dict[str, str]]:
    return [
        {
            **item,
            "title": trilingue(lang, item["title_pt"], item["title_en"], item["title_fr"]),
        }
        for item in _SUPPORT_STUDIES_BY_TIER[tier_val]
    ]


@lru_cache(maxsize=1)
def _acip_catalog_cached() -> list[dict[str, Any]]:
    return build_700_cost_products()


def _f(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _clamp(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, float(value)))


def classify_viri_score(
    score: float,
    *,
    dscr_min: float | None = None,
    vpl: float | None = None,
    language: str = "pt",
) -> dict[str, Any]:
    """Mapeia o score universal (0–100) para Classe VIRI® (A+ a D) e Gate Go/Recycle/Drop."""
    lang = normalize_report_lang(language)
    s = round(_clamp(score), 1)
    dscr_ok = dscr_min is None or dscr_min >= 1.20
    vpl_ok = vpl is None or vpl >= 0

    if s >= 85.0 and dscr_ok and vpl_ok:
        viri_class = "A+"
        gate = "GO"
        tier_label = trilingue(
            lang,
            "Elite Institucional / Bancável & Pronto para DFI/IPO",
            "Elite Institutional / Bankable & IPO Ready",
            "Élite Institutionnelle / Bancable & Prêt pour IFD/IPO",
        )
    elif s >= 75.0 and dscr_ok:
        viri_class = "A"
        gate = "GO"
        tier_label = trilingue(
            lang,
            "Investimento Bancável Forte",
            "Strong Bankable Investment",
            "Investissement Bancable Solide",
        )
    elif s >= 65.0:
        viri_class = "B"
        gate = "GO_WITH_CONDITIONS"
        tier_label = trilingue(
            lang,
            "Investível Condicionado (Com Condições Precedentes)",
            "Conditional / Investable with Covenants",
            "Investissable sous Conditions Préalables (Covenants)",
        )
    elif s >= 50.0:
        viri_class = "C"
        gate = "RECYCLE"
        tier_label = trilingue(
            lang,
            "Pré-Bancável / Reestruturar CAPEX, Dívida ou VGF",
            "Pre-Bankable / Needs Capital or CAPEX Restructuring",
            "Pré-Bancable / Restructurer le CAPEX, la Dette ou le VGF",
        )
    else:
        viri_class = "D"
        gate = "DROP"
        tier_label = trilingue(
            lang,
            "Inviável no Formato Actual (Redesenhar ou Descartar)",
            "Not Feasible in Current Structure",
            "Non Viable en l'État (Repenser ou Abandonner)",
        )

    return {
        "viri_score": s,
        "viri_class": viri_class,
        "viri_gate": gate,
        "viri_label": tier_label,
    }


def get_vim_metadata(language: str = "pt") -> dict[str, Any]:
    """Devolve metadados canónicos da metodologia VIM® (estágios, graus UNIDO, modos, classes VIRI)."""
    lang = normalize_report_lang(language)
    return {
        "methodology": VIM_NAME,
        "version": VIM_VERSION,
        "index_name": VIRI_NAME,
        "stages": [
            {
                "value": st.value,
                "order": st.order,
                "label": trilingue(lang, st.label_pt, st.label_en, _VIM_STAGE_FR_MAP.get(st.value, st.label_en)),
                "label_pt": st.label_pt,
                "label_en": st.label_en,
                "label_fr": _VIM_STAGE_FR_MAP.get(st.value, st.label_en),
            }
            for st in VIMStage
        ],
        "study_tiers": [
            {
                "value": tier.value,
                "label": trilingue(lang, tier.label_pt, tier.label_en, _STUDY_TIER_FR_MAP.get(tier.value, tier.label_en)),
                "label_pt": tier.label_pt,
                "label_en": tier.label_en,
                "label_fr": _STUDY_TIER_FR_MAP.get(tier.value, tier.label_en),
                "error_margin_pct": tier.error_margin_pct,
                "study_cost_range_pct": tier.study_cost_range_pct,
                "support_studies": _localize_support_studies(tier.value, lang),
            }
            for tier in StudyTier
        ],
        "project_modes": [
            {
                "value": mode.value,
                "label": trilingue(lang, mode.label_pt, mode.label_en, _PROJECT_MODE_FR_MAP.get(mode.value, mode.label_en)),
                "label_pt": mode.label_pt,
                "label_en": mode.label_en,
                "label_fr": _PROJECT_MODE_FR_MAP.get(mode.value, mode.label_en),
            }
            for mode in ProjectMode
        ],
        "viri_classes": [
            {
                "code": "A+",
                "min_score": 85,
                "gate": "GO",
                "desc": trilingue(lang, "Institucional / IFC / AfDB / IPO Ready", "Institutional / IFC / AfDB / IPO Ready", "Institutionnel / SFI / BAD / Prêt pour IPO"),
            },
            {
                "code": "A",
                "min_score": 75,
                "gate": "GO",
                "desc": trilingue(lang, "Bancável Forte / Banca Comercial & DFIs", "Strong Bankable / Commercial Banks & DFIs", "Bancable Solide / Banques Commerciales & IFD"),
            },
            {
                "code": "B",
                "min_score": 65,
                "gate": "GO_WITH_CONDITIONS",
                "desc": trilingue(lang, "Investível com Condições Precedentes", "Investable with Conditions Precedent", "Investissable sous Conditions Préalables"),
            },
            {
                "code": "C",
                "min_score": 50,
                "gate": "RECYCLE",
                "desc": trilingue(lang, "Reestruturar CAPEX / Financiamento / VGF", "Restructure CAPEX / Financing / VGF", "Restructurer CAPEX / Financement / VGF"),
            },
            {
                "code": "D",
                "min_score": 0,
                "gate": "DROP",
                "desc": trilingue(lang, "Inviável no Formato Actual", "Not Feasible in Current Format", "Non Viable en l'État"),
            },
        ],
    }


def _select_acip_benchmarks(sector: str, limit: int = 6) -> list[dict[str, Any]]:
    categories = SECTOR_TO_ACIP_CATEGORIES.get(
        (sector or "other").strip().lower(),
        ("construction", "equipment", "technology"),
    )
    catalog = _acip_catalog_cached()
    picked: list[dict[str, Any]] = []
    per_cat = max(2, limit // len(categories))
    for cat in categories:
        cat_rows = [r for r in catalog if r["category"] == cat]
        for row in cat_rows[:per_cat]:
            picked.append(
                {
                    "product_code": row["product_code"],
                    "name_pt": row["name_pt"],
                    "name_en": row["name_en"],
                    "category": row["category"],
                    "unit": row["unit"],
                    "base_price_aoa": row["base_price_aoa"],
                }
            )
            if len(picked) >= limit:
                return picked
    return picked[:limit]


def build_opportunity_profile(
    *,
    project: Any,
    cost_items_count: int = 0,
    language: str = "pt",
) -> dict[str, Any]:
    """Gera o Project Concept Note & Investment Opportunity Profile (VIM-OPP · UNIDO ±30%)."""
    lang = normalize_report_lang(language)
    sector = str(getattr(project, "sector", "other").value if hasattr(getattr(project, "sector", None), "value") else getattr(project, "sector", "other") or "other").lower()
    country = str(getattr(project, "country", "AO").value if hasattr(getattr(project, "country", None), "value") else getattr(project, "country", "AO") or "AO").upper()
    currency = str(getattr(project, "currency", "AOA").value if hasattr(getattr(project, "currency", None), "value") else getattr(project, "currency", "AOA") or "AOA").upper()
    mode = str(getattr(project, "project_mode", None) or ProjectMode.GREENFIELD.value)

    inv_amt = _f(getattr(project, "investment_amount", 0.0), 0.0)
    horizon = int(getattr(project, "project_horizon_years", 5) or 5)
    sec_prof = SECTOR_ECONOMIC_PROFILES.get(sector, SECTOR_ECONOMIC_PROFILES["services"])
    c_prof = get_country_institutional_profile(country)
    acip_refs = _select_acip_benchmarks(sector, limit=6)

    import_subst = float(sec_prof.get("import_subst_ratio", 0.70))
    jobs_mult = float(sec_prof.get("indirect_jobs_mult", 2.0))
    has_tax_id = bool(getattr(project, "company_tax_id", None))
    has_geo = bool(getattr(project, "geocode_verified", False) or getattr(project, "company_province", None))
    has_bank = bool(getattr(project, "bank_code", None))

    sector_attractiveness = round(_clamp(64.0 + import_subst * 24.0 + min(8.0, jobs_mult * 2.5)), 1)
    market_potential = round(_clamp(62.0 + import_subst * 26.0 + (5.0 if horizon >= 5 else 2.0)), 1)
    prep_bonus = (4.0 if has_tax_id else 0.0) + (4.0 if has_geo else 0.0) + (4.0 if has_bank else 0.0) + (4.0 if cost_items_count > 0 else 0.0)
    opportunity_score = round(_clamp(sector_attractiveness * 0.45 + market_potential * 0.40 + prep_bonus), 1)

    if opportunity_score >= 70.0 and inv_amt > 0:
        gate = "PROCEED_TO_PRE_FEASIBILITY"
        gate_label = trilingue(
            lang,
            "Avançar para Pré-Viabilidade (±20%)",
            "Proceed to Pre-Feasibility (±20%)",
            "Passer à Préfaisabilité (±20%)",
        )
    elif opportunity_score >= 55.0:
        gate = "REFINE_CONCEPT"
        gate_label = trilingue(
            lang,
            "Refinar Conceito & Âmbito",
            "Refine Concept & Scope",
            "Affiner le Concept & le Périmètre",
        )
    else:
        gate = "DROP_OR_PIVOT"
        gate_label = trilingue(
            lang,
            "Rever Tese / Descartar",
            "Pivot or Drop Concept",
            "Réorienter ou Abandonner le Concept",
        )

    from app.domain.enums.project_sector import ProjectSector
    try:
        sector_lbl = ProjectSector(sector).label(lang)
    except ValueError:
        sector_lbl = sec_prof.get("product_name_pt", sector)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "methodology": f"{VIM_NAME} · VIM-OPP",
        "study_tier": StudyTier.OPPORTUNITY.value,
        "error_margin_pct": StudyTier.OPPORTUNITY.error_margin_pct,
        "project_mode": mode,
        "gate_decision": gate,
        "gate_label": gate_label,
        "scores": {
            "opportunity_score": opportunity_score,
            "sector_attractiveness_score": sector_attractiveness,
            "market_potential_score": market_potential,
        },
        "concept_note": {
            "project_name": getattr(project, "name", ""),
            "company_name": getattr(project, "company_name", ""),
            "sector_label": sector_lbl,
            "country_name": trilingue(lang, c_prof["name"], c_prof["name_en"], c_prof.get("name_fr", c_prof["name_en"])),
            "currency": currency,
            "indicative_investment": round(inv_amt, 2),
            "capex_low_minus_30": round(inv_amt * 0.70, 2),
            "capex_high_plus_30": round(inv_amt * 1.30, 2),
            "estimated_study_budget_range": StudyTier.OPPORTUNITY.study_cost_range_pct,
            "macro_thesis": trilingue(
                lang,
                sec_prof.get("national_economy_pt", ""),
                f"{sector_lbl} supports domestic supply resilience, import substitution and formal skilled job creation.",
                f"Le secteur « {sector_lbl} » renforce la résilience de l'offre locale, la substitution aux importations et la création d'emplois formels qualifiés.",
            ),
            "global_context": trilingue(
                lang,
                sec_prof.get("world_product_pt", ""),
                f"Global demand in {sector_lbl} grows steadily driven by regional value chains, efficiency and DFI climate financing.",
                f"La demande mondiale dans le secteur « {sector_lbl} » progresse durablement, portée par les chaînes de valeur régionales et les financements IFD.",
            ),
            "national_strategy": trilingue(lang, c_prof["strategy"], c_prof["strategy_en"], c_prof.get("strategy_fr", c_prof["strategy_en"])),
            "regulator": c_prof.get("regulator", ""),
            "import_substitution_potential_pct": round(import_subst * 100.0, 1),
            "indirect_jobs_multiplier": jobs_mult,
        },
        "acip_reference_items": acip_refs,
        "recommended_support_studies": _localize_support_studies(StudyTier.OPPORTUNITY.value, lang),
    }


def compute_vim_assessment(
    *,
    project: Any,
    assumptions: dict | None = None,
    indicators_summary: dict | None = None,
    cash_flows: dict | None = None,
    cost_items: list[dict] | None = None,
    bankable_diagnostics: dict | None = None,
    monte_carlo: dict | None = None,
    validation_runs: list[dict] | None = None,
    financings: list[dict] | None = None,
    language: str = "pt",
) -> dict[str, Any]:
    """Constrói o diagnóstico unificado VIM® (7 Estágios, 10 Módulos, Stage-Gate UNIDO e VIRI®)."""
    lang = normalize_report_lang(language)
    s = indicators_summary or {}
    c_items = cost_items or []
    val_runs = validation_runs or []
    fin_list = financings or []

    # Reutiliza exactamente o motor VUIFF v1.0 como coração quantitativo (zero código duplicado)
    vuiff = compute_vuiff_assessment(
        project=project,
        assumptions=assumptions,
        indicators_summary=s,
        cash_flows=cash_flows,
        cost_items=c_items,
        bankable_diagnostics=bankable_diagnostics,
        monte_carlo=monte_carlo,
        language=language,
    )
    v_idx = vuiff["vuiff_index"]
    raw_score = _f(s.get("vuiff_score"), _f(v_idx.get("overall_score"), 0.0))
    dscr_min = s.get("dscr_min")
    vpl = s.get("vpl")

    viri = classify_viri_score(
        raw_score,
        dscr_min=_f(dscr_min) if dscr_min is not None else None,
        vpl=_f(vpl) if vpl is not None else None,
        language=language,
    )

    stage_raw = str(getattr(project, "vim_stage", None) or VIMStage.ANALISAR.value)
    tier_raw = str(getattr(project, "study_tier", None) or StudyTier.FULL_FEASIBILITY.value)
    mode_raw = str(getattr(project, "project_mode", None) or ProjectMode.GREENFIELD.value)

    try:
        stage_enum = VIMStage(stage_raw)
    except ValueError:
        stage_enum = VIMStage.ANALISAR
    try:
        tier_enum = StudyTier(tier_raw)
    except ValueError:
        tier_enum = StudyTier.FULL_FEASIBILITY
    try:
        mode_enum = ProjectMode(mode_raw)
    except ValueError:
        mode_enum = ProjectMode.GREENFIELD

    opp_profile = getattr(project, "opportunity_profile", None) or {}
    has_opp = isinstance(opp_profile, dict) and bool(opp_profile.get("scores"))
    has_analysis = bool(s)
    has_mc = bool(monte_carlo)
    has_val = len(val_runs) > 0
    has_dossier = bool(getattr(project, "bankable_dossier", None))
    has_funding = len(fin_list) > 0 or bool(getattr(project, "bank_code", None))
    is_expansion = mode_enum == ProjectMode.EXPANSION_MODERNIZATION

    latest_val = val_runs[0] if val_runs else None
    val_accuracy = _f(latest_val.get("overall_accuracy")) if isinstance(latest_val, dict) else None

    stage_items = []
    for st in VIMStage:
        if st.order < stage_enum.order:
            st_status = "completed"
        elif st.order == stage_enum.order:
            st_status = "in_progress"
        else:
            st_status = "pending"
        stage_items.append(
            {
                "code": st.value,
                "order": st.order,
                "label": trilingue(lang, st.label_pt, st.label_en, _VIM_STAGE_FR_MAP.get(st.value, st.label_en)),
                "status": st_status,
            }
        )

    cf = cash_flows or {}
    exp_sum = cf.get("expansion_summary") if isinstance(cf.get("expansion_summary"), dict) else None
    fx_sum = cf.get("dual_currency_summary") if isinstance(cf.get("dual_currency_summary"), dict) else None
    ecba_sum = cf.get("ecba_summary") if isinstance(cf.get("ecba_summary"), dict) else None
    exp_ready = bool(is_expansion and exp_sum and exp_sum.get("is_expansion"))

    module_status_map = {
        "VIM-OPP": "ready" if has_opp else "pending",
        "VIM-MKT": "ready" if (has_analysis or bool(getattr(project, "swot_analysis", None))) else "pending",
        "VIM-TEC": "ready" if len(c_items) > 0 else ("in_progress" if has_analysis else "pending"),
        "VIM-FIN": "ready" if has_analysis else "pending",
        "VIM-ECO": "ready" if (has_analysis and (ecba_sum is not None or s.get("enpv") is not None)) else ("in_progress" if has_analysis else "pending"),
        "VIM-RISK": "ready" if (has_analysis and has_mc) else ("in_progress" if has_analysis else "pending"),
        "VIM-ESG": "ready" if has_dossier else ("in_progress" if has_analysis else "pending"),
        "VIM-EXP": "ready" if exp_ready else ("in_progress" if is_expansion else "not_applicable"),
        "VIM-FUND": "ready" if len(fin_list) > 0 else ("in_progress" if has_funding else "pending"),
        "VIM-IPO": "in_progress" if viri["viri_class"] in ("A+", "A") else "pending",
    }

    modules = [
        {
            "code": code,
            "name": trilingue(lang, name_pt, name_en, name_fr),
            "vim_stage": st_code,
            "status": module_status_map[code],
        }
        for code, name_pt, name_en, name_fr, st_code in _VIM_MODULES_META
    ]

    return {
        "methodology": {
            "name": VIM_NAME,
            "version": VIM_VERSION,
            "index_name": VIRI_NAME,
            "current_stage": stage_enum.value,
            "current_stage_label": trilingue(lang, stage_enum.label_pt, stage_enum.label_en, _VIM_STAGE_FR_MAP.get(stage_enum.value, stage_enum.label_en)),
            "study_tier": tier_enum.value,
            "study_tier_label": trilingue(lang, tier_enum.label_pt, tier_enum.label_en, _STUDY_TIER_FR_MAP.get(tier_enum.value, tier_enum.label_en)),
            "error_margin_pct": tier_enum.error_margin_pct,
            "study_cost_range_pct": tier_enum.study_cost_range_pct,
            "project_mode": mode_enum.value,
            "project_mode_label": trilingue(lang, mode_enum.label_pt, mode_enum.label_en, _PROJECT_MODE_FR_MAP.get(mode_enum.value, mode_enum.label_en)),
            "support_studies": _localize_support_studies(tier_enum.value, lang),
        },
        "viri": {
            **viri,
            "vuiff_score": v_idx["overall_score"],
            "vuiff_rating": v_idx["rating"],
            "vuiff_decision": v_idx["decision"],
            "pillars": v_idx["pillars"],
            "conditions": v_idx["conditions"],
            "next_steps": v_idx["next_steps"],
        },
        "stages": stage_items,
        "modules": modules,
        "validation_lab": {
            "has_runs": has_val,
            "runs_count": len(val_runs),
            "latest_accuracy_pct": val_accuracy,
            "latest_status": latest_val.get("certification_status") if isinstance(latest_val, dict) else None,
            "latest_grade": latest_val.get("grade_label") if isinstance(latest_val, dict) else None,
        },
        "opportunity_profile": opp_profile if has_opp else None,
        "expansion_summary": exp_sum,
        "dual_currency_summary": fx_sum,
        "ecba_summary": ecba_sum,
        "banking": vuiff["banking"],
        "investment": vuiff["investment"],
    }
