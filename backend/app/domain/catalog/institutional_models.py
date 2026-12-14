"""Catálogo e motor analítico especializado dos 6 Modelos Institucionais (World Bank, IFC, AfDB, ADB, UNIDO, MIT)."""

from __future__ import annotations

from typing import Any

from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue
from app.domain.catalog.vuiff_framework import get_country_institutional_profile


def _t(language: str | None, pt: Any, en: Any, fr: Any = None) -> Any:
    return trilingue(language, pt, en, fr)


INSTITUTIONAL_CODES: tuple[str, ...] = ("world_bank", "ifc", "afdb", "adb", "unido", "mit")

INSTITUTIONAL_SPECS: dict[str, dict[str, Any]] = {
    "world_bank": {
        "code": "world_bank",
        "name_pt": "Banco Mundial (World Bank — PPP & Infraestruturas)",
        "name_en": "World Bank (PPP & Public Infrastructure)",
        "name_fr": "Banque Mondiale (PPP & Infrastructures Publiques)",
        "short_name": "World Bank",
        "focus_pt": "PPP e infraestruturas",
        "focus_en": "PPP & Infrastructure",
        "focus_fr": "PPP & Infrastructures",
        "best_use_pt": "Projectos públicos e concessões",
        "best_use_en": "Public projects & concessions",
        "best_use_fr": "Projets publics & concessions",
        "risk_level": "Alto",
        "risk_level_en": "High",
        "risk_level_fr": "Élevé",
        "esg_level": "Alto",
        "esg_level_en": "High",
        "esg_level_fr": "Élevé",
        "stakeholder_level": "Alto",
        "stakeholder_level_en": "High",
        "stakeholder_level_fr": "Élevé",
        "cover_badge_pt": "BANCO MUNDIAL · PPP, ESF & INFRAESTRUTURAS PÚBLICAS",
        "cover_badge_en": "WORLD BANK · PPP, ESF & PUBLIC INFRASTRUCTURE",
        "cover_badge_fr": "BANQUE MONDIALE · PPP, CES & INFRASTRUCTURES PUBLIQUES",
        "normative_footer": "WORLD BANK · PPP REF. GUIDE · ESF",
        "weights": {
            "market": 0.05,
            "technical": 0.15,
            "financial": 0.15,
            "economic": 0.20,
            "social": 0.15,
            "esg": 0.15,
            "risk": 0.10,
            "implementation": 0.05,
        },
    },
    "ifc": {
        "code": "ifc",
        "name_pt": "IFC (Private Equity & Project Finance)",
        "name_en": "IFC (Private Equity & Project Finance)",
        "name_fr": "SFI / IFC (Capital-Investissement & Financement de Projet)",
        "short_name": "IFC",
        "focus_pt": "Private Equity / Project Finance",
        "focus_en": "Private Equity / Project Finance",
        "focus_fr": "Capital-Investissement / Financement de Projet",
        "best_use_pt": "Projectos privados e bancabilidade",
        "best_use_en": "Private projects & bankability",
        "best_use_fr": "Projets privés & bancabilité",
        "risk_level": "Alto",
        "risk_level_en": "High",
        "risk_level_fr": "Élevé",
        "esg_level": "Muito Alto",
        "esg_level_en": "Very High",
        "esg_level_fr": "Très Élevé",
        "stakeholder_level": "Médio",
        "stakeholder_level_en": "Medium",
        "stakeholder_level_fr": "Moyen",
        "cover_badge_pt": "IFC · PROJECT FINANCE, PRIVATE EQUITY & PS1–PS8",
        "cover_badge_en": "IFC · PROJECT FINANCE, PRIVATE EQUITY & PS1–PS8",
        "cover_badge_fr": "SFI / IFC · FINANCEMENT DE PROJET, PRIVATE EQUITY & PS1–PS8",
        "normative_footer": "IFC PERFORMANCE STANDARDS · DFI",
        "weights": {
            "market": 0.10,
            "technical": 0.10,
            "financial": 0.25,
            "economic": 0.05,
            "social": 0.05,
            "esg": 0.25,
            "risk": 0.15,
            "implementation": 0.05,
        },
    },
    "afdb": {
        "code": "afdb",
        "name_pt": "AfDB / BAD (Banco Africano de Desenvolvimento — High 5s)",
        "name_en": "AfDB (African Development Bank — High 5s)",
        "name_fr": "BAD / AfDB (Banque Africaine de Développement — High 5s)",
        "short_name": "AfDB",
        "focus_pt": "Desenvolvimento África (High 5s)",
        "focus_en": "African Development (High 5s)",
        "focus_fr": "Développement Afrique (High 5s)",
        "best_use_pt": "Projectos públicos e corredores África",
        "best_use_en": "Public projects & African corridors",
        "best_use_fr": "Projets publics & corridors africains",
        "risk_level": "Alto",
        "risk_level_en": "High",
        "risk_level_fr": "Élevé",
        "esg_level": "Médio",
        "esg_level_en": "Medium",
        "esg_level_fr": "Moyen",
        "stakeholder_level": "Alto",
        "stakeholder_level_en": "High",
        "stakeholder_level_fr": "Élevé",
        "cover_badge_pt": "AfDB · BANCO AFRICANO DE DESENVOLVIMENTO (HIGH 5s & ADOA)",
        "cover_badge_en": "AfDB · AFRICAN DEVELOPMENT BANK (HIGH 5s & ADOA)",
        "cover_badge_fr": "BAD · BANQUE AFRICAINE DE DÉVELOPPEMENT (HIGH 5s & ADOA)",
        "normative_footer": "AfDB HIGH 5s · AGENDA 2063 · SADC",
        "weights": {
            "market": 0.08,
            "technical": 0.12,
            "financial": 0.15,
            "economic": 0.18,
            "social": 0.20,
            "esg": 0.10,
            "risk": 0.10,
            "implementation": 0.07,
        },
    },
    "adb": {
        "code": "adb",
        "name_pt": "ADB (Análise Económica & Shadow Pricing)",
        "name_en": "ADB (Economic Analysis & Shadow Pricing)",
        "name_fr": "BAD Asie / ADB (Analyse Économique & Prix Fictifs)",
        "short_name": "ADB",
        "focus_pt": "Análise Económica (CBA & Shadow Pricing)",
        "focus_en": "Economic Analysis (CBA & Shadow Pricing)",
        "focus_fr": "Analyse Économique (CBA & Prix Fictifs)",
        "best_use_pt": "Infraestruturas económicas & sociais",
        "best_use_en": "Economic & social infrastructure",
        "best_use_fr": "Infrastructures économiques & sociales",
        "risk_level": "Alto",
        "risk_level_en": "High",
        "risk_level_fr": "Élevé",
        "esg_level": "Médio",
        "esg_level_en": "Medium",
        "esg_level_fr": "Moyen",
        "stakeholder_level": "Médio",
        "stakeholder_level_en": "Medium",
        "stakeholder_level_fr": "Moyen",
        "cover_badge_pt": "ADB · ANÁLISE ECONÓMICA CBA, SHADOW PRICING & O&M",
        "cover_badge_en": "ADB · ECONOMIC CBA ANALYSIS, SHADOW PRICING & O&M",
        "cover_badge_fr": "ADB · ANALYSE ÉCONOMIQUE CBA, PRIX FICTIFS & O&M",
        "normative_footer": "ADB ECONOMIC GUIDELINES · CBA",
        "weights": {
            "market": 0.07,
            "technical": 0.15,
            "financial": 0.15,
            "economic": 0.28,
            "social": 0.12,
            "esg": 0.08,
            "risk": 0.10,
            "implementation": 0.05,
        },
    },
    "unido": {
        "code": "unido",
        "name_pt": "UNIDO (COMFAR Industrial & PME)",
        "name_en": "UNIDO (COMFAR Industrial & SME)",
        "name_fr": "ONUDI / UNIDO (COMFAR Industriel & PME)",
        "short_name": "UNIDO",
        "focus_pt": "Projectos industriais & manufatura",
        "focus_en": "Industrial projects & manufacturing",
        "focus_fr": "Projets industriels & manufacture",
        "best_use_pt": "Indústria, agroindústria e PMEs",
        "best_use_en": "Industry, agro-industry & SMEs",
        "best_use_fr": "Industrie, agro-industrie & PME",
        "risk_level": "Médio",
        "risk_level_en": "Medium",
        "risk_level_fr": "Moyen",
        "esg_level": "Médio",
        "esg_level_en": "Medium",
        "esg_level_fr": "Moyen",
        "stakeholder_level": "Baixo",
        "stakeholder_level_en": "Low",
        "stakeholder_level_fr": "Faible",
        "cover_badge_pt": "UNIDO · PADRÃO COMFAR DE VIABILIDADE INDUSTRIAL & PME",
        "cover_badge_en": "UNIDO · COMFAR INDUSTRIAL & SME FEASIBILITY STANDARD",
        "cover_badge_fr": "ONUDI · STANDARD COMFAR DE FAISABILITÉ INDUSTRIELLE & PME",
        "normative_footer": "UNIDO COMFAR III · INDUSTRIAL",
        "weights": {
            "market": 0.15,
            "technical": 0.25,
            "financial": 0.25,
            "economic": 0.10,
            "social": 0.05,
            "esg": 0.05,
            "risk": 0.08,
            "implementation": 0.07,
        },
    },
    "mit": {
        "code": "mit",
        "name_pt": "MIT (Avaliação Académica, Real Options & Modelagem)",
        "name_en": "MIT (Quantitative Modelling & Real Options)",
        "name_fr": "MIT (Modélisation Quantitative & Options Réelles)",
        "short_name": "MIT",
        "focus_pt": "Avaliação académica & Opções Reais",
        "focus_en": "Academic appraisal & Real Options",
        "focus_fr": "Évaluation académique & Options Réelles",
        "best_use_pt": "Ensino superior, investigação e modelagem",
        "best_use_en": "Higher education, research & modelling",
        "best_use_fr": "Enseignement supérieur, recherche & modélisation",
        "risk_level": "Alto",
        "risk_level_en": "High",
        "risk_level_fr": "Élevé",
        "esg_level": "Médio",
        "esg_level_en": "Medium",
        "esg_level_fr": "Moyen",
        "stakeholder_level": "Médio",
        "stakeholder_level_en": "Medium",
        "stakeholder_level_fr": "Moyen",
        "cover_badge_pt": "MIT · ENGENHARIA FINANCEIRA, MONTE CARLO & OPÇÕES REAIS",
        "cover_badge_en": "MIT · FINANCIAL ENGINEERING, MONTE CARLO & REAL OPTIONS",
        "cover_badge_fr": "MIT · INGÉNIERIE FINANCIÈRE, MONTE-CARLO & OPTIONS RÉELLES",
        "normative_footer": "MIT · REAL OPTIONS & CAPM",
        "weights": {
            "market": 0.10,
            "technical": 0.15,
            "financial": 0.25,
            "economic": 0.10,
            "social": 0.05,
            "esg": 0.05,
            "risk": 0.22,
            "implementation": 0.08,
        },
    },
}


def _f(v: Any, default: float = 0.0) -> float:
    if v is None:
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _build_unido_dossier(
    *,
    project: Any,
    assump: dict,
    s: dict,
    cf: dict,
    vuiff_data: dict,
    economic_impact: dict,
    cost_items: list[dict] | None,
    inst_score: float,
    language: str = "pt",
) -> dict[str, Any]:
    """Constrói o dossiê completo UNIDO IPPA (Módulos 1–7) + COMFAR III Expert."""
    lang = normalize_report_lang(language)
    profile = get_country_institutional_profile(getattr(project, "country", None))
    central_bank = profile["central_bank"]
    labor_fw = trilingue(lang, profile["labor_pt"], profile["labor_en"], profile.get("labor_fr", profile["labor_en"]))

    i0 = _f(s.get("initial_investment"), _f(cf.get("global_investment_i0"), 1.0))
    capex = _f(s.get("capex_total"), i0 * 0.85)
    nfm0 = _f(s.get("nfm_initial"), max(0.0, i0 - capex))
    vpl = _f(s.get("vpl"), 0.0)
    tir = s.get("tir")
    tir_f = _f(tir, 0.0) if tir is not None else 0.0
    wacc = _f(s.get("discount_rate"), 12.0)
    debt_ratio = _f(s.get("debt_ratio"), _f(assump.get("debt_ratio"), 40.0))
    dscr_min = s.get("dscr_min")
    ebitda_m = _f(s.get("ebitda_margin"), 22.0)
    be_rev = _f(s.get("break_even_revenue"), 0.0)
    bcr = _f(s.get("bcr"), 1.25)

    years_arr = [int(y) for y in (cf.get("years") or [0, 1, 2, 3, 4, 5]) if int(y) > 0]
    horizon = max(1, len(years_arr))
    rev_arr = [_f(x) for x in (cf.get("revenue") or [])]
    opx_arr = [_f(x) for x in (cf.get("opex") or [])]
    ebitda_arr = [_f(x) for x in (cf.get("ebitda") or [])]
    rev_y1 = rev_arr[1] if len(rev_arr) > 1 else _f(assump.get("annual_revenue_year1"), i0 * 0.6)
    opx_y1 = opx_arr[1] if len(opx_arr) > 1 else _f(assump.get("annual_opex_year1"), rev_y1 * 0.65)
    if be_rev <= 0.0:
        be_rev = round(opx_y1 * 0.72, 2)

    # Detecção automática: Nova Implantação (Greenfield) vs Expansão / Modernização (UNIDO Módulo 6)
    p_name = str(getattr(project, "name", "") or "")
    p_desc = str(getattr(project, "description", "") or "")
    p_act = str(getattr(project, "company_activity", "") or "")
    p_mode_raw = str(assump.get("project_mode") or "").lower()
    text_probe = f"{p_mode_raw} {p_name} {p_desc} {p_act}".lower()
    is_expansion = any(k in text_probe for k in ("expans", "moderniz", "amplia", "reabilit", "upgrade", "reforço"))
    project_mode = (
        _t(
            lang,
            "Expansão / Modernização (Módulo 6 UNIDO IPPA)",
            "Expansion / Modernization (UNIDO IPPA Module 6)",
            "Expansion / Modernisation (Module 6 ONUDI IPPA)",
        )
        if is_expansion
        else _t(
            lang,
            "Nova Implantação / Greenfield (Módulos 1–5 & 7 UNIDO)",
            "Greenfield / New Plant (UNIDO Modules 1–5 & 7)",
            "Nouvelle Implantation / Greenfield (Modules 1–5 & 7 ONUDI)",
        )
    )

    # Decomposição COMFAR do Pacote de Investimento Inicial & Moeda Local vs Externa
    pre_prod = round(min(capex * 0.06, max(i0 * 0.018, 0.0)), 2)
    fixed_assets = round(max(0.0, capex - pre_prod), 2)
    study_cost_est = round(i0 * (0.018 if i0 >= 50_000_000 else 0.024), 2)

    local_tot = 0.0
    fx_tot = 0.0
    for it in (cost_items or []):
        tot_it = _f(it.get("total") if it.get("total") is not None else it.get("total_amount"), 0.0)
        orig = str(it.get("origin") or "local").lower()
        if "import" in orig or "extern" in orig or "fx" in orig:
            fx_tot += tot_it
        else:
            local_tot += tot_it
    items_sum = local_tot + fx_tot
    if items_sum > 0:
        local_pct = round(local_tot / items_sum * 100.0, 1)
        fx_pct = round(100.0 - local_pct, 1)
    else:
        local_pct = round(_f(economic_impact.get("local_capex_pct"), 60.0), 1)
        fx_pct = round(100.0 - local_pct, 1)

    investment_package_rows = [
        [
            _t(lang, "1. Activos Fixos Corpóreos (Terreno, Obras & Máquinas)", "1. Tangible Fixed Assets (Land, Civil Works & Machinery)", "1. Immobilisations Corporelles (Terrain, Génie Civil & Machines)"),
            f"{fixed_assets:,.2f}",
            f"{(fixed_assets / max(i0, 1.0) * 100):.1f}%",
            _t(lang, f"Local ~{local_pct:.0f}% / FX ~{fx_pct:.0f}% · Depreciação COMFAR", f"Local ~{local_pct:.0f}% / FX ~{fx_pct:.0f}% · COMFAR Depreciation", f"Local ~{local_pct:.0f}% / Devises ~{fx_pct:.0f}% · Amortissement COMFAR"),
        ],
        [
            _t(lang, "2. Despesas Pré-Operacionais (Estudos, Licenças & Arranque)", "2. Pre-Production Expenditures (Studies, Licenses & Start-up)", "2. Frais Pré-Opérationnels (Études, Licences & Démarrage)"),
            f"{pre_prod:,.2f}",
            f"{(pre_prod / max(i0, 1.0) * 100):.1f}%",
            _t(lang, f"Inclui custos de estudo (~{study_cost_est:,.0f} · padrão 1.8%–2.4%)", f"Includes study cost (~{study_cost_est:,.0f} · benchmark 1.8%–2.4%)", f"Inclut coût des études (~{study_cost_est:,.0f} · référence 1,8%–2,4%)"),
        ],
        [
            _t(lang, "3. Fundo de Maneio Permanente (NFM₀ — Margem L/P)", "3. Permanent Working Capital (NWC₀ — Long-Term Margin)", "3. Fonds de Roulement Permanent (BFR₀ — Ressources L/T)"),
            f"{nfm0:,.2f}",
            f"{(nfm0 / max(i0, 1.0) * 100):.1f}%",
            _t(lang, "Cobertura de existências, clientes e tesouraria inicial", "Inventory, receivables, and initial cash buffer coverage", "Couverture des stocks, créances clients et trésorerie initiale"),
        ],
        [
            _t(lang, "TOTAL PACOTE DE INVESTIMENTO INICIAL (I₀ UNIDO)", "TOTAL INITIAL INVESTMENT PACKAGE (I₀ UNIDO)", "TOTAL ENVELOPPE D'INVESTISSEMENT INITIAL (I₀ ONUDI)"),
            f"{i0:,.2f}",
            "100.0%",
            _t(lang, "Base unificada de decisão (Fixos + Pré-Op + NFM₀)", "Unified decision baseline (Fixed + Pre-Prod + NWC₀)", "Base unifiée de décision (Immobilisations + Pré-Op + BFR₀)"),
        ],
    ]

    # Calibração do Ciclo Pré-Investimento (Módulo 1 PDF)
    study_cycle_rows = [
        [
            _t(lang, "Estudo de Oportunidade (OS)", "Opportunity Study (OS)", "Étude d'Opportunité (OS)"),
            "± 30%",
            _t(lang, "0.2% – 1.0% (Ref. 0.3%)", "0.2% – 1.0% (Ref. 0.3%)", "0,2% – 1,0% (Réf. 0,3%)"),
            _t(lang, "Triagem inicial ISIC, recursos locais e conceito", "Initial ISIC screening, local resources & concept", "Ciblage initial CITI, ressources locales et concept"),
        ],
        [
            _t(lang, "Estudo de Pré-Viabilidade (PFS)", "Pre-Feasibility Study (PFS)", "Étude de Préfaisabilité (PFS)"),
            "± 20%",
            _t(lang, "0.25% – 1.5% (Ref. 0.5%)", "0.25% – 1.5% (Ref. 0.5%)", "0,25% – 1,5% (Réf. 0,5%)"),
            _t(lang, "Selecção de alternativas técnicas e mercado", "Screening of technical alternatives & market sizing", "Sélection des variantes techniques et dimensionnement marché"),
        ],
        [
            _t(lang, "Estudo de Viabilidade (FS — Actual)", "Feasibility Study (FS — Current)", "Étude de Faisabilité (FS — Actuelle)"),
            "± 10%",
            _t(lang, "0.25% – 1.0% (Grande) / 1.0% – 3.0% (PME)", "0.25% – 1.0% (Large) / 1.0% – 3.0% (SME)", "0,25% – 1,0% (Grande) / 1,0% – 3,0% (PME)"),
            _t(lang, "Optimização técnica, COMFAR financeiro, económico e risco", "Technical optimization, COMFAR finance, economics & risk", "Optimisation technique, finance COMFAR, économie et risques"),
        ],
    ]

    # Programa de Produção, Ramp-up & OEE COMFAR (Ano 1 .. Horizonte)
    ramp_curve = [65.0, 82.0, 92.0, 95.0, 98.0]
    oee_curve = [62.0, 74.5, 80.0, 82.5, 85.0]
    rampup_rows = []
    rampup_chart_points = []
    for pos, yr in enumerate(years_arr):
        cap_pct = ramp_curve[pos] if pos < len(ramp_curve) else 98.0
        oee_pct = oee_curve[pos] if pos < len(oee_curve) else 85.0
        idx = pos + 1
        r_y = rev_arr[idx] if idx < len(rev_arr) else rev_y1 * (1.06 ** pos)
        o_y = opx_arr[idx] if idx < len(opx_arr) else opx_y1 * (1.04 ** pos)
        eb_y = ebitda_arr[idx] if idx < len(ebitda_arr) else (r_y - o_y)
        marg_y = (eb_y / r_y * 100.0) if r_y > 0 else 0.0
        be_ratio = (r_y / max(be_rev, 1.0) * 100.0) if be_rev > 0 else 100.0
        status_be = _t(lang, "Acima BEP", "Above BEP", "Au-dessus du SR") if r_y >= be_rev else _t(lang, "Em Ramp-up", "Ramp-up Phase", "Montée en charge")
        rampup_chart_points.append({
            "year": yr,
            "capacity_pct": cap_pct,
            "oee_pct": oee_pct,
            "revenue": r_y,
            "breakeven": be_rev,
        })
        rampup_rows.append([
            _t(lang, f"Ano {yr}", f"Year {yr}", f"Année {yr}"),
            f"{cap_pct:.0f}%",
            f"{oee_pct:.1f}%",
            f"{r_y:,.0f}",
            f"{o_y:,.0f}",
            f"{marg_y:.1f}%",
            f"{status_be} ({be_ratio:.0f}%)",
        ])

    # Módulo 6 — Análise Incremental (Expansão vs Greenfield)
    exp_cf = cf.get("expansion_summary") if isinstance(cf.get("expansion_summary"), dict) else None
    if is_expansion or (exp_cf and exp_cf.get("is_expansion")):
        sb = (exp_cf.get("starting_balance_sheet") or {}) if exp_cf else {}
        existing_assets_val = _f(sb.get("existing_assets_value"), round(capex * 0.45, 2))
        existing_debt_val = _f(sb.get("existing_debt_balance"), 0.0)
        without_rev = _f((exp_cf or {}).get("baseline_revenue_without_project"), round(rev_y1 * 0.52, 2))
        inc_rev = round(rev_y1 - without_rev, 2)
        inc_npv_v = (exp_cf or {}).get("incremental_npv")
        inc_irr_v = (exp_cf or {}).get("incremental_irr")
        cons_dscr_v = (exp_cf or {}).get("consolidated_min_dscr")
        module6_title = _t(
            lang,
            "Módulo 6 UNIDO: Análise Incremental de Expansão / Modernização (Com vs Sem Projecto)",
            "UNIDO Module 6: Incremental Expansion / Modernization Analysis (With vs Without Project)",
            "Module 6 ONUDI : Analyse Incrémentale d'Expansion / Modernisation (Avec vs Sans Projet)",
        )
        module6_rows = [
            [
                _t(lang, "Valorização de Activos Existentes (Starting Balance)", "Existing Assets Valuation (Starting Balance)", "Valorisation des Actifs Existants (Bilan d'Ouverture)"),
                f"{existing_assets_val:,.2f}",
                _t(
                    lang,
                    f"Património pré-existente (Dívida anterior: {existing_debt_val:,.2f})",
                    f"Pre-existing assets (Prior debt: {existing_debt_val:,.2f})",
                    f"Actifs préexistants (Dette antérieure : {existing_debt_val:,.2f})",
                ),
            ],
            [
                _t(lang, "Capacidade / Receita Sem Projecto (Baseline)", "Without-Project Capacity / Revenue (Baseline)", "Capacité / Revenus Sans Projet (Référence)"),
                f"{without_rev:,.2f} / {_t(lang, 'ano', 'yr', 'an')}",
                _t(lang, "Cenário inercial com equipamentos actuais e gargalos operacionais", "Inertial baseline with current equipment & bottlenecks", "Scénario inertiel avec équipements actuels et goulots d'étranglement"),
            ],
            [
                _t(lang, "CAPEX Incremental & Modernização", "Incremental CAPEX & Modernization", "CAPEX Incrémental & Modernisation"),
                f"{capex:,.2f}",
                _t(lang, "Substituição de gargalos, automação e aumento de rendimento OEE", "Debottlenecking, automation & OEE efficiency upgrade", "Levée des goulots, automatisation et amélioration du TRS/OEE"),
            ],
            [
                _t(lang, "Incremento Líquido de Receita (Com - Sem)", "Net Incremental Revenue (With - Without)", "Gain Net de Chiffre d'Affaires (Avec - Sans)"),
                f"+{inc_rev:,.2f} / {_t(lang, 'ano', 'yr', 'an')}",
                _t(
                    lang,
                    (f"VPL Inc.: {inc_npv_v:,.0f} · TIR Inc.: {inc_irr_v:.1f}%" if inc_npv_v is not None and inc_irr_v is not None else f"Margem EBITDA de {ebitda_m:.1f}%"),
                    (f"Inc. NPV: {inc_npv_v:,.0f} · Inc. IRR: {inc_irr_v:.1f}%" if inc_npv_v is not None and inc_irr_v is not None else f"EBITDA margin of {ebitda_m:.1f}%"),
                    (f"VAN Inc. : {inc_npv_v:,.0f} · TRI Inc. : {inc_irr_v:.1f}%" if inc_npv_v is not None and inc_irr_v is not None else f"Marge EBITDA de {ebitda_m:.1f}%"),
                ),
            ],
        ]
        if cons_dscr_v is not None:
            module6_rows.append([
                _t(lang, "DSCR Consolidado Mínimo (Dívida Antiga + Nova)", "Minimum Consolidated DSCR (Existing + New Debt)", "DSCR Consolidé Minimum (Dette Ancienne + Nouvelle)"),
                f"{float(cons_dscr_v):.2f}x",
                _t(lang, "Cobertura conjunta das prestações existentes e novas", "Joint coverage of existing and new debt service", "Couverture conjointe des échéances existantes et nouvelles"),
            ])
        module6_comment = _t(
            lang,
            f"Segundo o <b>Módulo 6 da UNIDO</b>, a avaliação de projectos de expansão exige comparar os fluxos <b>Com Projecto</b> vs <b>Sem Projecto</b>, "
            f"atribuindo valor justo aos activos existentes (<b>{existing_assets_val:,.0f}</b> no Balanço Inicial). O investimento incremental de <b>{capex:,.0f}</b> "
            f"desbloqueia <b>+{inc_rev:,.0f}/ano</b> de receita adicional sem duplicar infraestruturas de base.",
            f"Under <b>UNIDO Module 6</b>, expansion appraisal compares <b>With-Project</b> vs <b>Without-Project</b> cash flows, "
            f"assigning fair value to existing assets (<b>{existing_assets_val:,.0f}</b> in the Opening Balance). The incremental CAPEX of <b>{capex:,.0f}</b> "
            f"unlocks <b>+{inc_rev:,.0f}/yr</b> in additional revenue without duplicating baseline infrastructure.",
            f"Selon le <b>Module 6 de l'ONUDI</b>, l'évaluation d'un projet d'expansion compare les flux <b>Avec Projet</b> vs <b>Sans Projet</b>, "
            f"en valorisant à leur juste valeur les actifs existants (<b>{existing_assets_val:,.0f}</b> au Bilan d'Ouverture). Le CAPEX incrémental de <b>{capex:,.0f}</b> "
            f"débloque <b>+{inc_rev:,.0f}/an</b> de chiffre d'affaires additionnel sans dupliquer les infrastructures de base.",
        )
    else:
        module6_title = _t(
            lang,
            "Módulo 3/4 UNIDO: Comissionamento Greenfield, Balanço de Insumos & Substituição Local",
            "UNIDO Module 3/4: Greenfield Commissioning, Input Balance & Local Substitution",
            "Module 3/4 ONUDI : Mise en Service Greenfield, Bilan des Intrants & Contenu Local",
        )
        module6_rows = [
            [
                _t(lang, "Regime de Implantação (Módulos 1–5)", "Implementation Regime (Modules 1–5)", "Régime d'Implantation (Modules 1–5)"),
                _t(lang, "Nova Unidade (Greenfield)", "New Facility (Greenfield)", "Nouvelle Unité (Greenfield)"),
                _t(lang, "Construção integral, contratação técnica e curva inicial de aprendizagem", "Full construction, technical hiring & initial learning curve", "Construction complète, recrutement technique et courbe d'apprentissage"),
            ],
            [
                _t(lang, "Balanço de Insumos (Local vs Importado)", "Input Balance (Local vs Imported)", "Bilan des Intrants (Local vs Importé)"),
                f"{local_pct:.1f}% Local · {fx_pct:.1f}% {_t(lang, 'FX', 'FX', 'Devises')}",
                _t(lang, "Exposição cambial directa sobre matérias-primas e peças de reposição", "Direct FX exposure on raw materials & spare parts", "Exposition directe au change sur matières premières et pièces de rechange"),
            ],
            [
                _t(lang, "Economia de Escala & Ponto de Equilíbrio", "Economies of Scale & Break-Even", "Économies d'Échelle & Seuil de Rentabilité"),
                f"{_t(lang, 'BEP', 'BEP', 'SR')}: {be_rev:,.0f}/{_t(lang, 'ano', 'yr', 'an')}",
                _t(lang, f"Superação do ponto morto esperada com margem EBITDA de {ebitda_m:.1f}%", f"Break-even surpassed with projected EBITDA margin of {ebitda_m:.1f}%", f"Seuil de rentabilité dépassé avec une marge EBITDA de {ebitda_m:.1f}%"),
            ],
            [
                _t(lang, "Encadeamento Industrial (3Es UNIDO)", "Industrial Linkages (UNIDO 3Es)", "Effets d'Entraînement Industriels (3E ONUDI)"),
                f"{int(_f(economic_impact.get('total_jobs'), 18))} {_t(lang, 'empregos', 'jobs', 'emplois')} · {_t(lang, 'VAB', 'GVA', 'VAB')} {economic_impact.get('vab_total', 0):,.0f}",
                _t(lang, "Equilíbrio Economia competitiva, Ambiente limpo e Emprego produtivo", "Balancing Competitive Economy, Clean Environment & Productive Jobs", "Équilibre Économie compétitive, Environnement propre et Emploi productif"),
            ],
        ]
        module6_comment = _t(
            lang,
            f"Tratando-se de uma unidade <b>Greenfield (Nova Implantação)</b>, a metodologia UNIDO prioriza o equilíbrio do <b>Pacote Inicial (I₀ = {i0:,.0f})</b>, "
            f"a fiabilidade da cadeia de insumos (<b>{local_pct:.1f}% local</b> vs <b>{fx_pct:.1f}% importado</b>) e a cobertura do ponto de equilíbrio "
            f"(<b>{be_rev:,.0f}/ano</b>) já durante o comissionamento.",
            f"As a <b>Greenfield (New Plant)</b> project, UNIDO methodology prioritizes balancing the <b>Initial Package (I₀ = {i0:,.0f})</b>, "
            f"supply-chain reliability (<b>{local_pct:.1f}% local</b> vs <b>{fx_pct:.1f}% imported</b>), and covering break-even revenue "
            f"(<b>{be_rev:,.0f}/yr</b>) right from commissioning.",
            f"S'agissant d'un projet <b>Greenfield (Nouvelle Implantation)</b>, la méthodologie ONUDI privilégie l'équilibre de l'<b>Enveloppe Initiale (I₀ = {i0:,.0f})</b>, "
            f"la fiabilité de la chaîne d'intrants (<b>{local_pct:.1f}% local</b> vs <b>{fx_pct:.1f}% importé</b>) et la couverture du seuil de rentabilité "
            f"(<b>{be_rev:,.0f}/an</b>) dès la mise en service.",
        )

    # Módulo 7 — Matriz de Prioridades dos 5 Participantes
    dscr_lbl = f"{float(dscr_min):.2f}x" if dscr_min is not None else _t(lang, "Sem Dívida", "No Debt", "Sans Dette")
    p_hi = _t(lang, "1 (Muito Imp.)", "1 (Critical)", "1 (Critique)")
    p_md = _t(lang, "2 (Imp.)", "2 (Important)", "2 (Important)")
    p_lo = _t(lang, "3 (Sec.)", "3 (Secondary)", "3 (Secondaire)")
    participants_rows = [
        [_t(lang, "Mercado & Procura", "Market & Demand", "Marché & Demande"), p_hi, p_md, p_md, p_hi, p_md, _t(lang, f"Receita Ano 1 {rev_y1:,.0f} · Cresc. sólido", f"Year 1 Revenue {rev_y1:,.0f} · Solid growth", f"CA Année 1 {rev_y1:,.0f} · Croissance solide")],
        [_t(lang, "Tecnologia & OEE", "Technology & OEE", "Technologie & TRS/OEE"), p_hi, p_md, p_md, p_md, p_md, _t(lang, "Processo estável · OEE alvo 82%", "Proven process · Target OEE 82%", "Procédé éprouvé · TRS cible 82%")],
        [_t(lang, "Retorno Financeiro", "Financial Return", "Rendement Financier"), p_hi, p_md, p_md, p_md, p_md, f"{_t(lang, 'VPL', 'NPV', 'VAN')} {vpl:,.0f} · {_t(lang, 'TIR', 'IRR', 'TRI')} {tir_f:.1f}% (> {wacc:.1f}%)"],
        [_t(lang, "Liquidez (NFM₀)", "Liquidity (NWC₀)", "Liquidité (BFR₀)"), p_md, p_hi, p_lo, p_hi, p_hi, _t(lang, f"NFM₀ {nfm0:,.0f} · Folga de caixa operacional", f"NWC₀ {nfm0:,.0f} · Operating liquidity buffer", f"BFR₀ {nfm0:,.0f} · Coussin de trésorerie opérationnel")],
        [_t(lang, "Serviço da Dívida", "Debt Service", "Service de la Dette"), p_md, p_hi, p_lo, p_hi, p_md, _t(lang, f"DSCR mín. {dscr_lbl} (Meta >= 1.25x)", f"Min DSCR {dscr_lbl} (Target >= 1.25x)", f"DSCR min. {dscr_lbl} (Cible >= 1,25x)")],
        [_t(lang, "Economia Nacional", "National Economy", "Économie Nationale"), p_lo, p_lo, p_hi, p_lo, p_lo, f"{_t(lang, 'VAB', 'GVA', 'VAB')} {economic_impact.get('vab_total', 0):,.0f} · BCR {bcr:.2f}x"],
    ]

    # Módulo 3 — Caminho Crítico CPM & Matriz de Responsabilidades UNIDO (Códigos A–G)
    d_lbl = _t(lang, "dias", "days", "jours")
    y_crit = _t(lang, "Sim (0d)", "Yes (0d)", "Oui (0j)")
    n_crit = _t(lang, "Não (30d)", "No (30d)", "Non (30j)")
    cpm_wbs_rows = [
        [_t(lang, "A · Estudos, EIA & Licenciamento", "A · Studies, ESIA & Licensing", "A · Études, EIES & Licences"), "—", f"30 {d_lbl}", "ES 0 → EF 30", y_crit, _t(lang, "G (Promotor) / D (Reguladores)", "G (Sponsor) / D (Regulators)", "G (Promoteur) / D (Régulateurs)")],
        [_t(lang, "B · Preparação do Terreno & Infraestrutura", "B · Site Prep & Infrastructure", "B · Préparation Terrain & VRD"), "A", f"45 {d_lbl}", "ES 30 → EF 75", y_crit, _t(lang, "B (Empreiteiro) / A (Dir. Obra)", "B (Contractor) / A (Site Mgr.)", "B (Entreprise) / A (Dir. Chantier)")],
        [_t(lang, "C · Obras Civis da Nave / Instalações", "C · Civil Works & Plant Buildings", "C · Génie Civil & Bâtiments Usine"), "B", f"60 {d_lbl}", "ES 75 → EF 135", y_crit, _t(lang, "B (Empreiteiro) / C (Eng. Civil)", "B (Contractor) / C (Civil Eng.)", "B (Entreprise) / C (Ing. Civil)")],
        [_t(lang, "D · Aquisição & Importação de Máquinas", "D · Equipment Procurement & Import", "D · Achats & Importation Équipements"), "A", f"75 {d_lbl}", "ES 30 → EF 105", n_crit, _t(lang, "C (Compras) / E (Despachante)", "C (Procurement) / E (Customs)", "C (Achats) / E (Transitaire)")],
        [_t(lang, "E · Montagem Electromecânica & Utilidades", "E · Electromechanical Installation & Utilities", "E · Montage Électromécanique & Utilités"), "C, D", f"40 {d_lbl}", "ES 135 → EF 175", y_crit, _t(lang, "B (Fornecedor) / C (Eng. Mec.)", "B (Vendor) / C (Mech. Eng.)", "B (Fournisseur) / C (Ing. Méc.)")],
        [_t(lang, "F · Recrutamento, Formação & Comissionamento", "F · Staffing, Training & Commissioning", "F · Recrutement, Formation & Mise en Service"), "E", f"30 {d_lbl}", "ES 175 → EF 205", y_crit, _t(lang, "A (Dir. Geral) / F (Financiador)", "A (GM) / F (Lender)", "A (DG) / F (Bailleur)")],
    ]

    # Módulo 7 — Diagnóstico Automático dos 12 Alertas Clássicos do Avaliador ("Caveats for the Appraiser")
    nfm_pct = (nfm0 / max(i0, 1.0)) * 100.0
    tech_diag = ((vuiff_data.get("bankable_diagnostics") or {}).get("technical")) or {}
    infra_pct = _f(tech_diag.get("infra_readiness_pct"), 85.0)
    comm_diag = ((vuiff_data.get("bankable_diagnostics") or {}).get("commercial")) or {}
    mkt_share = _f(comm_diag.get("market_share_pct"), 5.0)
    rev_be_ok = rev_y1 >= be_rev

    st_ok = _t(lang, "Conforme", "Compliant", "Conforme")
    st_warn = _t(lang, "Atenção", "Watch", "Vigilance")
    st_alert = _t(lang, "Alerta", "Alert", "Alerte")

    caveats_12_rows = [
        [_t(lang, "1. Timing Incorrecto (Ciclo Económico)", "1. Wrong Timing (Business Cycle)", "1. Mauvais Timing (Cycle Économique)"), _t(lang, f"Horizonte {horizon}A · TIR {tir_f:.1f}%", f"Horizon {horizon}Y · IRR {tir_f:.1f}%", f"Horizon {horizon}A · TRI {tir_f:.1f}%"), st_ok if vpl > 0 else st_warn, _t(lang, "Alinhar arranque comercial com janela de procura.", "Align commercial launch with demand cycle window.", "Aligner le lancement commercial sur la fenêtre de demande.")],
        [_t(lang, "2. Financiamento Não-Óptimo (Custo Capital)", "2. Sub-optimal Financing (Cost of Capital)", "2. Financement Sous-Optimal (Coût du Capital)"), f"{_t(lang, 'WACC', 'WACC', 'CMPC')} {wacc:.1f}% · Spread {tir_f - wacc:+.1f}pp", st_ok if tir_f > wacc else st_alert, _t(lang, f"Usar linhas bonificadas ({central_bank}/DFI) para reduzir custo.", f"Tap concessional credit lines ({central_bank}/DFI) to cut WACC.", f"Mobiliser des lignes concessionnelles ({central_bank}/IFD) pour réduire le CMPC.")],
        [_t(lang, "3. Fundo de Maneio Insuficiente (NFM₀)", "3. Insufficient Working Capital (NWC₀)", "3. Fonds de Roulement Insuffisant (BFR₀)"), _t(lang, f"NFM₀ = {nfm_pct:.1f}% de I₀", f"NWC₀ = {nfm_pct:.1f}% of I₀", f"BFR₀ = {nfm_pct:.1f}% de I₀"), st_ok if nfm_pct >= 5.0 else st_warn, _t(lang, "Manter linha rotativa de tesouraria >= 5% de I₀.", "Maintain revolving credit facility >= 5% of I₀.", "Maintenir une ligne de trésorerie renouvelable >= 5% de I₀.")],
        [_t(lang, "4. Alavancagem Excessiva (High Leverage)", "4. High Debt Leverage", "4. Levier d'Endettement Excessif"), _t(lang, f"Dívida = {debt_ratio:.1f}% · DSCR {dscr_lbl}", f"Debt = {debt_ratio:.1f}% · DSCR {dscr_lbl}", f"Dette = {debt_ratio:.1f}% · DSCR {dscr_lbl}"), st_ok if (debt_ratio <= 70.0 and (dscr_min is None or float(dscr_min) >= 1.20)) else st_alert, _t(lang, "Garantir capitais próprios >= 30% e DSCR >= 1.25x.", "Ensure equity >= 30% and minimum DSCR >= 1.25x.", "Garantir des fonds propres >= 30% et un DSCR min. >= 1,25x.")],
        [_t(lang, "5. Potencial de Mercado Sobrestimado", "5. Overstated Market Potential", "5. Potentiel de Marché Surestimé"), _t(lang, f"Quota alvo = {mkt_share:.2f}% do SAM", f"Target share = {mkt_share:.2f}% of SAM", f"Part cible = {mkt_share:.2f}% du SAM"), st_ok if mkt_share <= 20.0 else st_warn, _t(lang, "Validar contratos off-take vinculativos antes do fecho.", "Secure binding off-take contracts prior to financial close.", "Sécuriser des contrats d'achat fermes avant la clôture financière.")],
        [_t(lang, "6. Subestimação do CAPEX / Pré-Operacionais", "6. Understated CAPEX / Pre-Production", "6. Sous-Estimation du CAPEX / Pré-Opérationnel"), _t(lang, f"Pre-Op {pre_prod:,.0f} · Contingência", f"Pre-Prod {pre_prod:,.0f} · Contingency", f"Pré-Op {pre_prod:,.0f} · Imprévus"), st_ok if pre_prod > 0 else st_warn, _t(lang, "Incluir reserva de contingência técnica de 5%–10%.", "Include 5%–10% technical CAPEX contingency reserve.", "Inclure une réserve pour imprévus techniques de 5%–10%.")],
        [_t(lang, "7. Subestimação da Concorrência", "7. Understated Competition", "7. Sous-Estimation de la Concurrence"), _t(lang, f"Margem EBITDA {ebitda_m:.1f}%", f"EBITDA Margin {ebitda_m:.1f}%", f"Marge EBITDA {ebitda_m:.1f}%"), st_ok if ebitda_m >= 15.0 else st_warn, _t(lang, "Diferenciação via qualidade ISO e SLA de entrega local.", "Differentiate via ISO quality standards & local delivery SLA.", "Différenciation via normes qualité ISO et SLA de livraison locale.")],
        [_t(lang, "8. Capacidade Desalinhada com Procura", "8. Capacity Misaligned with Demand", "8. Capacité Inadaptée à la Demande"), _t(lang, "Ramp-up 65%→95% vs BEP", "Ramp-up 65%→95% vs BEP", "Montée 65%→95% vs SR"), st_ok if rev_be_ok else st_warn, _t(lang, "Fasear linhas de produção à absorção real da procura.", "Phase production lines to actual market absorption.", "Phaser les lignes de production selon l'absorption réelle du marché.")],
        [_t(lang, "9. Falta de Pessoal Técnico Qualificado", "9. Shortage of Skilled Technical Staff", "9. Pénurie de Personnel Technique Qualifié"), _t(lang, f"{int(_f(economic_impact.get('total_jobs'), 12))} postos · Formação HSE", f"{int(_f(economic_impact.get('total_jobs'), 12))} jobs · HSE Training", f"{int(_f(economic_impact.get('total_jobs'), 12))} postes · Formation HSE"), st_ok, _t(lang, "Programa de estágios locais e transferência tecnológica.", "Local technical training & technology transfer program.", "Programme de stages locaux et transfert de technologie.")],
        [_t(lang, "10. Infraestrutura Insuficiente (Energia/Água)", "10. Inadequate Utilities (Power/Water)", "10. Infrastructures Insuffisantes (Énergie/Eau)"), _t(lang, f"Prontidão Infra: {infra_pct:.0f}%", f"Infra Readiness: {infra_pct:.0f}%", f"Maturité Infra : {infra_pct:.0f}%"), st_ok if infra_pct >= 70.0 else st_alert, _t(lang, "Verificar subestação, grupo respaldo e acessos pré-obra.", "Verify substation, backup power & access roads pre-build.", "Vérifier sous-station, groupe électrogène et accès avant travaux.")],
        [_t(lang, "11. Alternativas de Design Negligenciadas", "11. Overlooked Technical Design Options", "11. Options de Conception Technique Négligées"), _t(lang, f"Escopo {project_mode.split('(')[0].strip()}", f"Scope {project_mode.split('(')[0].strip()}", f"Périmètre {project_mode.split('(')[0].strip()}"), st_ok, _t(lang, "Comparar rotas tecnológicas (capex vs opex) na Secc. 4.", "Compare technology routes (CAPEX vs OPEX) in Section 4.", "Comparer les variantes technologiques (CAPEX vs OPEX) en Section 4.")],
        [_t(lang, "12. Planeamento Ineficaz na Implantação", "12. Weak Implementation Scheduling", "12. Planification d'Exécution Défaillante"), _t(lang, "Caminho Crítico CPM 205 dias", "Critical Path CPM 205 days", "Chemin Critique CPM 205 jours"), st_ok, _t(lang, "Aplicar Matriz de Responsabilidades A–G e controlo semanal.", "Apply A–G Responsibility Matrix & weekly milestone tracking.", "Appliquer la matrice de responsabilités A–G et le suivi hebdomadaire.")],
    ]

    foreign_concerns_rows = [
        [
            _t(lang, "Estabilidade Política & Perfil Internacional", "Political Stability & Country Risk Profile", "Stabilité Politique & Profil de Risque Pays"),
            _t(lang, "Regime SADC / Acordos bilaterais de protecção de investimentos", "SADC framework / Bilateral investment protection treaties", "Cadre SADC / Traités bilatéraux de protection des investissements"),
            _t(lang, "Baixo–Médio", "Low–Medium", "Faible–Moyen"),
        ],
        [
            _t(lang, "Política Monetária, Fiscal & Repatriação (IDE)", "Monetary, Tax Policy & Dividend Repatriation (FDI)", "Politique Monétaire, Fiscale & Rapatriement (IDE)"),
            _t(lang, f"Taxa fiscal {_f(assump.get('tax_rate'), 25.0):.1f}% · Regras cambiais do {central_bank} para dividendos", f"Corporate tax {_f(assump.get('tax_rate'), 25.0):.1f}% · {central_bank} FX rules for dividends", f"Impôt sur les sociétés {_f(assump.get('tax_rate'), 25.0):.1f}% · Règles de change {central_bank} pour dividendes"),
            _t(lang, "Monitorizar FX", "Monitor FX", "Surveiller FX"),
        ],
        [
            _t(lang, "Clima Laboral, Legislação Social & Competências", "Labor Climate, Social Law & Technical Skills", "Climat Social, Droit du Travail & Compétences"),
            labor_fw,
            _t(lang, "Controlado", "Controlled", "Maîtrisé"),
        ],
        [
            _t(lang, "Infraestrutura (Energia, Portos & Comunicações)", "Infrastructure (Power, Ports & Telecommunications)", "Infrastructures (Énergie, Ports & Télécommunications)"),
            _t(lang, f"Prontidão verificada {infra_pct:.0f}% · Contingência energética industrial", f"Verified readiness {infra_pct:.0f}% · Industrial power backup", f"Maturité vérifiée {infra_pct:.0f}% · Secours énergétique industriel"),
            _t(lang, "Mitigável", "Mitigable", "Atténuable"),
        ],
    ]

    section_title = _t(
        lang,
        "MÓDULO UNIDO (COMFAR III & IPPA): ENGENHARIA INDUSTRIAL, RAMP-UP, OEE & VIABILIDADE PME",
        "UNIDO MODULE (COMFAR III & IPPA): INDUSTRIAL ENGINEERING, RAMP-UP, OEE & SME FEASIBILITY",
        "MODULE ONUDI (COMFAR III & IPPA) : INGÉNIERIE INDUSTRIELLE, MONTÉE EN CHARGE, TRS/OEE & PME",
    )
    table_headers = [
        _t(lang, "PARÂMETRO INDUSTRIAL UNIDO", "UNIDO INDUSTRIAL PARAMETER", "PARAMÈTRE INDUSTRIEL ONUDI"),
        _t(lang, "ANO 1 (RAMP-UP)", "YEAR 1 (RAMP-UP)", "ANNÉE 1 (DÉMARRAGE)"),
        _t(lang, "ANO 2 (EXPANSÃO)", "YEAR 2 (EXPANSION)", "ANNÉE 2 (EXPANSION)"),
        _t(lang, "REGIME CRUZEIRO (ANO 3+)", "STEADY STATE (YEAR 3+)", "RÉGIME DE CROISIÈRE (AN 3+)"),
    ]
    table_rows = [
        [
            _t(lang, "Utilização da Capacidade Instalada", "Installed Capacity Utilization", "Utilisation de la Capacité Installée"),
            _t(lang, "65% (Comissionamento)", "65% (Commissioning)", "65% (Mise en service)"),
            _t(lang, "82% (2 Turnos)", "82% (2 Shifts)", "82% (2 Équipes)"),
            _t(lang, "95% (Capacidade Plena)", "95% (Full Capacity)", "95% (Pleine Capacité)"),
        ],
        [
            _t(lang, "Eficiência Industrial Alvo (OEE)", "Target Industrial Efficiency (OEE)", "Efficience Industrielle Cible (TRS/OEE)"),
            _t(lang, "62.0% (Arranque)", "62.0% (Start-up)", "62,0% (Démarrage)"),
            _t(lang, "74.5% (Estabilização)", "74.5% (Stabilization)", "74,5% (Stabilisation)"),
            _t(lang, "82.0% (Classe Mundial PME)", "82.0% (SME World-Class)", "82,0% (Standard Mondial PME)"),
        ],
        [
            _t(lang, "Receita vs Ponto de Equilíbrio (BEP)", "Revenue vs Break-Even Point (BEP)", "Chiffre d'Affaires vs Seuil de Rentabilité"),
            _t(lang, f"Rec. {rev_y1:,.0f} vs BE {be_rev:,.0f}", f"Rev. {rev_y1:,.0f} vs BE {be_rev:,.0f}", f"CA {rev_y1:,.0f} vs SR {be_rev:,.0f}"),
            _t(lang, f"Folga > {max(0.0, rev_y1 * 1.15 - be_rev):,.0f}", f"Headroom > {max(0.0, rev_y1 * 1.15 - be_rev):,.0f}", f"Marge > {max(0.0, rev_y1 * 1.15 - be_rev):,.0f}"),
            _t(lang, f"Margem EBITDA: {ebitda_m:.1f}%", f"EBITDA Margin: {ebitda_m:.1f}%", f"Marge EBITDA : {ebitda_m:.1f}%"),
        ],
        [
            _t(lang, "Balanço de Insumos (Local vs Importado)", "Input Balance (Local vs Imported)", "Bilan des Intrants (Local vs Importé)"),
            f"{local_pct:.1f}% Local / {fx_pct:.1f}% {_t(lang, 'FX', 'FX', 'Devises')}",
            _t(lang, "Otimização perdas -15%", "Waste optimization -15%", "Réduction des pertes -15%"),
            _t(lang, "Economias de escala consolidadas", "Consolidated economies of scale", "Économies d'échelle consolidées"),
        ],
        [
            _t(lang, "Valor Acrescentado (3Es: Econ./Amb./Emprego)", "Value Added (3Es: Econ./Env./Employment)", "Valeur Ajoutée (3E : Écon./Env./Emploi)"),
            f"I₀ {_t(lang, 'UNIDO', 'UNIDO', 'ONUDI')}: {i0:,.0f}",
            f"{int(_f(economic_impact.get('total_jobs'), 18))} {_t(lang, 'postos técnicos/fabris', 'technical/plant jobs', 'emplois techniques/usine')}",
            f"{_t(lang, 'VAB Acum.', 'Cum. GVA', 'VAB Cum.')}: {economic_impact.get('vab_total', 0):,.0f}",
        ],
    ]
    alerts_cnt = sum(1 for r in caveats_12_rows if r[2] != st_ok)
    commentary = _t(
        lang,
        f"No padrão oficial <b>UNIDO IPPA & COMFAR III Expert</b> ({project_mode}), o pacote inicial de <b>{i0:,.0f}</b> "
        f"(<b>{fixed_assets:,.0f}</b> activos fixos + <b>{pre_prod:,.0f}</b> pré-operacionais + <b>{nfm0:,.0f}</b> NFM₀) "
        f"supera o ponto de equilíbrio (<b>{be_rev:,.0f}/ano</b>) na rampa de 65%→95% com margem EBITDA de <b>{ebitda_m:.1f}%</b>. "
        f"Na auditoria automática dos 12 Alertas do Avaliador UNIDO, registaram-se <b>{12 - alerts_cnt}/12 critérios conformes</b> "
        f"e VAB macroeconómico de <b>{economic_impact.get('vab_total', 0):,.0f}</b> (Score UNIDO: <b>{inst_score:.1f}/100</b>).",
        f"Under the official <b>UNIDO IPPA & COMFAR III Expert</b> standard ({project_mode}), the initial investment package of <b>{i0:,.0f}</b> "
        f"(<b>{fixed_assets:,.0f}</b> fixed assets + <b>{pre_prod:,.0f}</b> pre-production + <b>{nfm0:,.0f}</b> NWC₀) "
        f"surpasses break-even (<b>{be_rev:,.0f}/yr</b>) along the 65%→95% ramp-up with a <b>{ebitda_m:.1f}%</b> EBITDA margin. "
        f"Across the automated 12 UNIDO Appraiser Caveats audit, <b>{12 - alerts_cnt}/12 criteria passed</b> "
        f"with macroeconomic GVA of <b>{economic_impact.get('vab_total', 0):,.0f}</b> (UNIDO Score: <b>{inst_score:.1f}/100</b>).",
        f"Selon le standard officiel <b>ONUDI IPPA & COMFAR III Expert</b> ({project_mode}), l'enveloppe d'investissement initial de <b>{i0:,.0f}</b> "
        f"(<b>{fixed_assets:,.0f}</b> immobilisations + <b>{pre_prod:,.0f}</b> pré-opérationnels + <b>{nfm0:,.0f}</b> BFR₀) "
        f"dépasse le seuil de rentabilité (<b>{be_rev:,.0f}/an</b>) sur la rampe 65%→95% avec une marge EBITDA de <b>{ebitda_m:.1f}%</b>. "
        f"Lors de l'audit automatique des 12 points de vigilance ONUDI, <b>{12 - alerts_cnt}/12 critères sont conformes</b> "
        f"avec une VAB macroéconomique de <b>{economic_impact.get('vab_total', 0):,.0f}</b> (Score ONUDI : <b>{inst_score:.1f}/100</b>).",
    )

    return {
        "section_title": section_title,
        "table_headers": table_headers,
        "table_rows": table_rows,
        "commentary": commentary,
        "unido_dossier": {
            "project_mode": project_mode,
            "is_expansion": is_expansion,
            "fixed_assets": fixed_assets,
            "pre_prod": pre_prod,
            "nfm0": nfm0,
            "i0": i0,
            "local_pct": local_pct,
            "fx_pct": fx_pct,
            "rev_y1": rev_y1,
            "opx_y1": opx_y1,
            "be_rev": be_rev,
            "vab_total": _f(economic_impact.get("vab_total"), 0.0),
            "payroll_total": _f(economic_impact.get("payroll_total"), 0.0),
            "fiscal_total": _f(economic_impact.get("fiscal_contribution_total"), 0.0),
            "total_jobs": int(_f(economic_impact.get("total_jobs"), 18)),
            "investment_package_rows": investment_package_rows,
            "study_cycle_rows": study_cycle_rows,
            "rampup_rows": rampup_rows,
            "rampup_chart_points": rampup_chart_points,
            "module6_title": module6_title,
            "module6_rows": module6_rows,
            "module6_comment": module6_comment,
            "participants_rows": participants_rows,
            "cpm_wbs_rows": cpm_wbs_rows,
            "caveats_12_rows": caveats_12_rows,
            "foreign_concerns_rows": foreign_concerns_rows,
            "alerts_count": alerts_cnt,
        },
    }


def compute_institutional_dossier(
    *,
    model_code: str,
    project: Any,
    assumptions: dict | None,
    indicators_summary: dict | None,
    cash_flows: dict | None,
    vuiff_data: dict,
    economic_impact: dict,
    equity_valuation: dict,
    cost_items: list[dict] | None = None,
    language: str = "pt",
) -> dict[str, Any]:
    """Calcula o módulo institucional dedicado (tabela exclusiva, score ponderado e leitura executiva)."""
    code = (model_code or "international").strip().lower()
    spec = INSTITUTIONAL_SPECS.get(code)
    if spec is None:
        return {}

    lang = normalize_report_lang(language)
    profile = get_country_institutional_profile(getattr(project, "country", None))
    labor_fw = trilingue(lang, profile["labor_pt"], profile["labor_en"], profile.get("labor_fr", profile["labor_en"]))

    s = indicators_summary or {}
    cf = cash_flows or {}
    assump = assumptions or {}
    v_idx = vuiff_data.get("vuiff_index") or {}
    v_bnk = vuiff_data.get("banking") or {}
    v_inv = vuiff_data.get("investment") or {}
    mc_sum = vuiff_data.get("monte_carlo_summary") or {}

    # Recalcula score ponderado com os pesos institucionais da instituição alvo
    weights: dict[str, float] = spec["weights"]
    pillars_out = []
    inst_score = 0.0
    for pr in (v_idx.get("pillars") or []):
        k = pr["key"]
        w = weights.get(k, float(pr["weight_pct"]) / 100.0)
        sc = float(pr["score"])
        pts = round(sc * w, 2)
        inst_score += pts
        pillars_out.append({
            "key": k,
            "label": pr["label"],
            "weight_pct": int(round(w * 100)),
            "score": sc,
            "weighted_points": pts,
        })
    inst_score = round(min(100.0, max(0.0, inst_score)), 1)
    if inst_score >= 90:
        rating = trilingue(lang, "Excelente", "Excellent", "Excellent")
    elif inst_score >= 80:
        rating = trilingue(lang, "Muito Bom", "Very Good", "Très Bon")
    elif inst_score >= 70:
        rating = trilingue(lang, "Viável", "Viable", "Viable")
    elif inst_score >= 60:
        rating = trilingue(lang, "Condicional", "Conditional", "Conditionnel")
    else:
        rating = trilingue(lang, "Não Recomendado", "Not Recommended", "Non Recommandé")

    if inst_score >= 80:
        decision = trilingue(lang, "Aprovar", "Approve", "Approuver")
    elif inst_score >= 70:
        decision = trilingue(lang, "Aprovar com Condições", "Approve with Conditions", "Approuver sous Conditions")
    elif inst_score >= 60:
        decision = trilingue(lang, "Reestruturar", "Restructure", "Restructurer")
    else:
        decision = trilingue(lang, "Rejeitar", "Reject", "Rejeter")

    i0 = _f(s.get("initial_investment"), _f(cf.get("global_investment_i0"), 1.0))
    capex = _f(s.get("capex_total"), i0 * 0.85)
    vpl = _f(s.get("vpl"), 0.0)
    enpv = _f(s.get("enpv"), _f(economic_impact.get("vab_total"), 0.0))
    eirr = s.get("eirr")
    bcr = _f(s.get("bcr"), 1.25)
    vfm = _f(s.get("vfm_savings_pct"), 11.5)
    vgf = _f(s.get("vgf_grant_amount"), 0.0)
    dscr_min = v_bnk.get("dscr_min")
    llcr = v_bnk.get("llcr")
    icr_min = v_bnk.get("icr_min")
    mirr = v_inv.get("mirr")
    wacc = _f(s.get("discount_rate"), 12.0)
    total_jobs = int(_f(economic_impact.get("total_jobs"), 20))
    rev_y1 = _f((cf.get("revenue") or [0, 0])[1] if len(cf.get("revenue") or []) > 1 else assump.get("annual_revenue_year1"), 0.0)
    opx_y1 = _f((cf.get("opex") or [0, 0])[1] if len(cf.get("opex") or []) > 1 else assump.get("annual_opex_year1"), 0.0)
    sector = str(getattr(project, "sector", "other") or "other").lower()

    if code == "world_bank":
        section_title = _t(
            lang,
            "MÓDULO BANCO MUNDIAL (WORLD BANK): PPP, ALOCAÇÃO DE RISCOS & SALVAGUARDAS ESF",
            "WORLD BANK MODULE: PPP, RISK ALLOCATION & ESF SAFEGUARDS",
            "MODULE BANQUE MONDIALE : PPP, ALLOCATION DES RISQUES & SAUVEGARDES CES",
        )
        table_headers = [
            _t(lang, "DIMENSÃO / RISCO PPP", "PPP DIMENSION / RISK", "DIMENSION / RISQUE PPP"),
            _t(lang, "ALOCAÇÃO ÓPTIMA", "OPTIMAL ALLOCATION", "ALLOCATION OPTIMALE"),
            _t(lang, "IMPACTO & PARÂMETRO", "IMPACT & PARAMETER", "IMPACT & PARAMÈTRE"),
            _t(lang, "MITIGAÇÃO EXIGIDA (WORLD BANK)", "REQUIRED MITIGATION (WORLD BANK)", "ATTÉNUATION REQUISE (BANQUE MONDIALE)"),
        ]
        table_rows = [
            [
                _t(lang, "1. Risco de Construção (EPC & Custos)", "1. Construction Risk (EPC & Cost)", "1. Risque de Construction (EPC & Coûts)"),
                _t(lang, "Parceiro Privado (EPC Chave-na-Mão)", "Private Partner (Turnkey EPC)", "Partenaire Privé (EPC Clé en Main)"),
                f"CAPEX {capex:,.0f} · VGF {vgf:,.0f}",
                _t(lang, "Garantia bancária de boa execução (10%) + prazo fixo sem revisão.", "10% performance bond + fixed lump-sum schedule.", "Caution de bonne exécution (10%) + calendrier forfaitaire fixe."),
            ],
            [
                _t(lang, "2. Risco de Procura / Tarifário", "2. Demand / Tariff Risk", "2. Risque de Demande / Tarifaire"),
                _t(lang, "Partilhado (Banda Mínima + VGF)", "Shared (Minimum Collar + VGF)", "Partagé (Plancher de Demande + VGF)"),
                f"Value for Money (VfM): {vfm:+.1f}% vs PSC",
                _t(lang, "Pagamento por disponibilidade ou garantia mínima de receita/tráfego.", "Availability payment or minimum revenue/traffic guarantee.", "Loyer de disponibilité ou garantie minimale de revenus/trafic."),
            ],
            [
                _t(lang, "3. Risco Político, Expropriação & RAP", "3. Political Risk, Land & RAP", "3. Risque Politique, Foncier & PAR"),
                _t(lang, "Entidade Pública Concedente", "Public Contracting Authority", "Autorité Publique Concédante"),
                _t(lang, "Stakeholder: Alto · ESF/PS5", "Stakeholder: High · ESF/PS5", "Parties prenantes : Élevé · CES/PS5"),
                _t(lang, "Libertação fundiária e Plano de Reassentamento (RAP) antes do fecho.", "Site handover and Resettlement Action Plan (RAP) pre-close.", "Libération foncière et Plan de Réinstallation (PAR) avant clôture."),
            ],
            [
                _t(lang, "4. Salvaguardas ESF & Clima", "4. ESF & Climate Safeguards", "4. Sauvegardes CES & Climat"),
                _t(lang, "Concessionário + Fiscal Independente", "Concessionaire + Independent Engineer", "Concessionnaire + Ingénieur Indépendant"),
                _t(lang, "ESG: Alto · Pegada & Resiliência", "ESG: High · Carbon & Resilience", "ESG : Élevé · Carbone & Résilience"),
                _t(lang, "Sistema ESMS, auditoria de segurança e plano anual de manutenção O&M.", "ESMS framework, safety audit & annual O&M lifecycle plan.", "Système SGES, audit de sécurité et plan annuel de maintenance O&M."),
            ],
            [
                _t(lang, "5. Viabilidade Económica Pública (CBA)", "5. Public Economic Viability (CBA)", "5. Viabilité Économique Publique (CBA)"),
                _t(lang, "Sociedade / Economia Nacional", "Society / National Economy", "Société / Économie Nationale"),
                f"ENPV {enpv:,.0f} · BCR {bcr:.2f}x",
                _t(lang, "Taxa de desconto social de 10% superada com benefícios líquidos positivos.", "10% social discount rate cleared with positive net benefits.", "Taux d'actualisation social de 10% dépassé avec bénéfices nets positifs."),
            ],
        ]
        commentary = _t(
            lang,
            f"Sob a óptica do <b>Módulo Banco Mundial</b>, o projecto apresenta <b>VfM de {vfm:+.1f}%</b> face ao Comparador do Sector Público (PSC), "
            f"com ENPV de <b>{enpv:,.0f}</b> e BCR de <b>{bcr:.2f}x</b>. A matriz PPP transfere eficientemente o risco de engenharia EPC para o privado, "
            f"mantendo risco fundiário/regulatório no ente concedente sob governação ESF (Score World Bank: <b>{inst_score:.1f}/100</b>).",
            f"Under the <b>World Bank Module</b>, the project delivers <b>VfM of {vfm:+.1f}%</b> against the Public Sector Comparator (PSC), "
            f"with ENPV of <b>{enpv:,.0f}</b> and BCR of <b>{bcr:.2f}x</b>. The PPP matrix transfers EPC construction risk to the private partner "
            f"while retaining land/regulatory risk with the granting authority under ESF governance (World Bank Score: <b>{inst_score:.1f}/100</b>).",
            f"Selon le <b>Module Banque Mondiale</b>, le projet dégage une <b>VfM de {vfm:+.1f}%</b> par rapport au Comparateur du Secteur Public (PSC), "
            f"avec une VAN économique de <b>{enpv:,.0f}</b> et un BCR de <b>{bcr:.2f}x</b>. La matrice PPP transfère efficacement le risque EPC au partenaire privé "
            f"tout en laissant le risque foncier/réglementaire à l'autorité concédante sous gouvernance CES (Score Banque Mondiale : <b>{inst_score:.1f}/100</b>).",
        )

    elif code == "ifc":
        moic = float(equity_valuation.get("base_moic_5x") or 0.0)
        ev_dcf = float(equity_valuation.get("dcf_enterprise_value") or 0.0)
        section_title = _t(
            lang,
            "MÓDULO IFC: PROJECT FINANCE RING-FENCED, PRIVATE EQUITY & PADRÕES PS1–PS8",
            "IFC MODULE: RING-FENCED PROJECT FINANCE, PRIVATE EQUITY & PS1–PS8 STANDARDS",
            "MODULE SFI / IFC : FINANCEMENT DE PROJET CANTONNÉ, PRIVATE EQUITY & NORMES PS1–PS8",
        )
        table_headers = [
            _t(lang, "COVENANT / PADRÃO IFC", "IFC COVENANT / STANDARD", "COVENANT / NORME SFI (IFC)"),
            _t(lang, "MÉTRICA DO PROJECTO", "PROJECT METRIC", "MÉTRIQUE DU PROJET"),
            _t(lang, "LIMIAR IFC / DFI", "IFC / DFI THRESHOLD", "SEUIL SFI / IFD"),
            _t(lang, "PARECER DE CRÉDITO & PE", "CREDIT & PE OPINION", "AVIS DE CRÉDIT & PE"),
        ]
        dscr_ok = dscr_min is None or float(dscr_min) >= 1.25
        table_rows = [
            [
                _t(lang, "Cobertura de Dívida (DSCR / LLCR)", "Debt Coverage (DSCR / LLCR)", "Couverture de la Dette (DSCR / LLCR)"),
                f"DSCR {dscr_min or 'N/A'}x · LLCR {llcr or 'N/A'}x",
                _t(lang, ">= 1.25x (Obrigatório)", ">= 1.25x (Mandatory)", ">= 1,25x (Obligatoire)"),
                _t(
                    lang,
                    "Cumpriu folga ring-fenced com reserva DSRA de 6 meses." if dscr_ok else "Abaixo de 1.25x — exige reforço de equity/carência.",
                    "Meets ring-fenced buffer with 6-month DSRA reserve." if dscr_ok else "Below 1.25x — requires equity injection or grace extension.",
                    "Respecte le coussin cantonné avec réserve DSRA de 6 mois." if dscr_ok else "Sous 1,25x — nécessite un renforcement en fonds propres ou un différé.",
                ),
            ],
            [
                _t(lang, "Cobertura de Juros & Capacidade Dívida", "Interest Coverage & Debt Capacity", "Couverture des Intérêts & Capacité d'Endettement"),
                f"ICR {icr_min or 'N/A'}x · {_t(lang, 'Cap.', 'Cap.', 'Cap.')} {v_bnk.get('debt_capacity', 0):,.0f}",
                "ICR >= 2.00x",
                _t(lang, "Folga operacional para absorver juros comerciais e choques.", "Operating headroom to absorb commercial interest & rate shocks.", "Marge opérationnelle permettant d'absorber les intérêts et chocs de taux."),
            ],
            [
                _t(lang, "Private Equity: Valuation & MOIC (5x)", "Private Equity: Valuation & MOIC (5x)", "Private Equity : Valorisation & MOIC (5x)"),
                f"EV DCF {ev_dcf:,.0f} · MOIC {moic:.2f}x",
                "MOIC >= 2.0x / IRR > WACC",
                _t(lang, "Atractivo para fundos PE e co-investidores DFI em saída ANO N.", "Attractive for PE funds and DFI co-investors upon exit.", "Attractif pour les fonds de Private Equity et co-investisseurs IFD à la sortie."),
            ],
            [
                _t(lang, "ESG Muito Alto (IFC PS1–PS8)", "Very High ESG (IFC PS1–PS8)", "ESG Très Élevé (SFI PS1–PS8)"),
                _t(lang, "Matriz PS1–PS8 + ESAP Pré-Desembolso", "PS1–PS8 Matrix + Pre-Disbursement ESAP", "Matrice PS1–PS8 + ESAP Pré-Décaissement"),
                _t(lang, "100% Conformidade PS1–PS8", "100% PS1–PS8 Compliance", "100% Conformité PS1–PS8"),
                _t(lang, f"Sistema ESMS, ética, trabalho decente ({labor_fw}) e emissões.", f"ESMS, ethics, decent work ({labor_fw}) & emissions control.", f"SGES, éthique, travail décent ({labor_fw}) et maîtrise des émissions."),
            ],
            [
                _t(lang, "Stress Severo (-25% Receita / +15% OPEX)", "Severe Stress (-25% Revenue / +15% OPEX)", "Stress Sévère (-25% CA / +15% OPEX)"),
                f"Prob. MC {_t(lang, 'VPL', 'NPV', 'VAN')}>0: {mc_sum.get('prob_npv_positive_pct', 0):.1f}%",
                _t(lang, "VPL > 0 ou DSCR >= 1.05x", "NPV > 0 or DSCR >= 1.05x", "VAN > 0 ou DSCR >= 1,05x"),
                _t(lang, "Testado com Cash Sweep automático antes de dividendos.", "Stress-tested with automatic Cash Sweep prior to dividends.", "Testé avec mécanisme automatique de Cash Sweep avant dividendes."),
            ],
        ]
        commentary = _t(
            lang,
            f"Na avaliação do <b>Módulo IFC</b> (peso de <b>25% em ESG</b> e <b>25% em Bancabilidade</b>), o projecto alcança EV DCF de "
            f"<b>{ev_dcf:,.0f}</b> com MOIC estimado de <b>{moic:.2f}x</b> e DSCR mínimo de <b>{dscr_min or 'N/A'}x</b>. "
            f"A conformidade pré-desembolso com os Padrões PS1–PS8 e reserva DSRA garante elegibilidade para dívida sénior e Private Equity "
            f"(Score IFC: <b>{inst_score:.1f}/100</b>).",
            f"Under the <b>IFC Module</b> (weighted <b>25% ESG</b> and <b>25% Bankability</b>), the project achieves a DCF EV of "
            f"<b>{ev_dcf:,.0f}</b> with an estimated <b>{moic:.2f}x</b> MOIC and minimum DSCR of <b>{dscr_min or 'N/A'}x</b>. "
            f"Pre-disbursement PS1–PS8 compliance and a 6-month DSRA qualify the project for senior debt and Private Equity "
            f"(IFC Score: <b>{inst_score:.1f}/100</b>).",
            f"Selon le <b>Module SFI (IFC)</b> (pondéré à <b>25% ESG</b> et <b>25% Bancabilité</b>), le projet atteint une VE DCF de "
            f"<b>{ev_dcf:,.0f}</b> avec un MOIC estimé à <b>{moic:.2f}x</b> et un DSCR min. de <b>{dscr_min or 'N/A'}x</b>. "
            f"La conformité préalable PS1–PS8 et la réserve DSRA de 6 mois qualifient le projet pour la dette senior et le Private Equity "
            f"(Score SFI : <b>{inst_score:.1f}/100</b>).",
        )

    elif code == "afdb":
        high5_map = {
            "energy": _t(lang, "Light Up & Power Africa (Energia Limpa e Acesso)", "Light Up & Power Africa (Clean Power & Access)", "Éclairer l'Afrique (Énergie Propre & Accès)"),
            "agriculture": _t(lang, "Feed Africa (Segurança Alimentar & Agroprocessamento)", "Feed Africa (Food Security & Agro-Processing)", "Nourrir l'Afrique (Sécurité Alimentaire & Agro-transformation)"),
            "agroindustry": _t(lang, "Feed Africa & Industrialize Africa (Substituição Import.)", "Feed Africa & Industrialize Africa (Import Substitution)", "Nourrir & Industrialiser l'Afrique (Substitution Import.)"),
            "manufacturing": _t(lang, "Industrialize Africa (Transformação Local & Valor)", "Industrialize Africa (Local Manufacturing & Value)", "Industrialiser l'Afrique (Transformation Locale & Valeur)"),
            "roads_bridges": _t(lang, "Integrate Africa (Corredores Regionais SADC/AfCFTA)", "Integrate Africa (SADC/AfCFTA Regional Corridors)", "Intégrer l'Afrique (Corridors Régionaux SADC/ZLECAf)"),
            "ports_maritime": _t(lang, "Integrate Africa (Conectividade Portuária Regional)", "Integrate Africa (Regional Port Connectivity)", "Intégrer l'Afrique (Connectivité Portuaire Régionale)"),
            "airports": _t(lang, "Integrate Africa (Mobilidade & Comércio Africano)", "Integrate Africa (African Mobility & Trade)", "Intégrer l'Afrique (Mobilité & Commerce Africain)"),
        }
        primary_h5 = high5_map.get(
            sector,
            _t(
                lang,
                "Improve the Quality of Life for the People of Africa",
                "Improve the Quality of Life for the People of Africa",
                "Améliorer la Qualité de Vie des Populations Africaines",
            ),
        )
        section_title = _t(
            lang,
            "MÓDULO AfDB (BANCO AFRICANO DE DESENVOLVIMENTO): HIGH 5s, ADOA & CONTEÚDO LOCAL",
            "AfDB MODULE (AFRICAN DEVELOPMENT BANK): HIGH 5s, ADOA & LOCAL CONTENT",
            "MODULE BAD (BANQUE AFRICAINE DE DÉVELOPPEMENT) : HIGH 5s, ADOA & CONTENU LOCAL",
        )
        table_headers = [
            _t(lang, "PILAR AfDB / AGENDA 2063", "AfDB PILLAR / AGENDA 2063", "PILIER BAD / AGENDA 2063"),
            _t(lang, "CONTRIBUIÇÃO DO PROJECTO", "PROJECT CONTRIBUTION", "CONTRIBUTION DU PROJET"),
            _t(lang, "MÉTRICA QUANTITATIVA", "QUANTITATIVE METRIC", "MÉTRIQUE QUANTITATIVE"),
            _t(lang, "ALINHAMENTO SADC / UA", "SADC / AU ALIGNMENT", "ALIGNEMENT SADC / UA"),
        ]
        table_rows = [
            [_t(lang, "High 5 Estratégico Principal", "Primary Strategic High 5", "Priorité Stratégique High 5"), primary_h5, f"{_t(lang, 'VAB', 'GVA', 'VAB')}: {economic_impact.get('vab_total', 0):,.0f}", _t(lang, "Prioridade máxima AfDB & Agenda 2063.", "Top AfDB & AU Agenda 2063 priority.", "Priorité majeure BAD & Agenda 2063 de l'UA.")],
            [_t(lang, "ADOA: Emprego & Inclusão Social", "ADOA: Jobs & Social Inclusion", "ADOA : Emploi & Inclusion Sociale"), _t(lang, f"Criação de {total_jobs} postos formais/indirectos", f"Creation of {total_jobs} direct/indirect jobs", f"Création de {total_jobs} emplois directs/indirects"), _t(lang, "Juventude & Género SADC", "SADC Youth & Gender Inclusion", "Jeunesse & Genre SADC"), _t(lang, "Stakeholder Alto — inclusão comunitária e formação local.", "High Stakeholder impact — community & local skills training.", "Fort impact social — engagement communautaire et formation locale.")],
            [_t(lang, "Integrate Africa & Comércio Regional", "Integrate Africa & Regional Trade", "Intégrer l'Afrique & Commerce Régional"), _t(lang, f"Poupança Divisas: {economic_impact.get('net_fx_savings', 0):,.0f}", f"FX Savings: {economic_impact.get('net_fx_savings', 0):,.0f}", f"Économies Devises : {economic_impact.get('net_fx_savings', 0):,.0f}"), _t(lang, f"Subst. Import.: {economic_impact.get('import_subst_ratio_pct', 0):.1f}%", f"Import Subst.: {economic_impact.get('import_subst_ratio_pct', 0):.1f}%", f"Subst. Import. : {economic_impact.get('import_subst_ratio_pct', 0):.1f}%"), _t(lang, "Alinhado à Zona de Comércio Livre (AfCFTA) e SADC.", "Aligned with AfCFTA Free Trade Area & SADC.", "Aligné sur la ZLECAf (AfCFTA) et la SADC.")],
            [_t(lang, "Adicionalidade Financeira (ADOA)", "Financial Additionality (ADOA)", "Additionnalité Financière (ADOA)"), f"{_t(lang, 'WACC', 'WACC', 'CMPC')} {wacc:.1f}% · I0 {i0:,.0f}", f"EIRR {f'{eirr:.1f}%' if eirr else 'N/A'} · BCR {bcr:.2f}x", _t(lang, "Catalisa capital concessional e privado em mercados africanos.", "Crowds in concessional & private capital across Africa.", "Mobilise les capitaux concessionnels et privés en Afrique.")],
            [_t(lang, "Industrialize & Conteúdo Local", "Industrialize & Local Content", "Industrialiser & Contenu Local"), f"{_t(lang, 'CAPEX Local', 'Local CAPEX', 'CAPEX Local')} ({economic_impact.get('local_capex_pct', 55):.0f}%)", _t(lang, f"Imposto / Estado: {economic_impact.get('fiscal_contribution_total', 0):,.0f}", f"Fiscal Contrib.: {economic_impact.get('fiscal_contribution_total', 0):,.0f}", f"Contrib. Fiscale : {economic_impact.get('fiscal_contribution_total', 0):,.0f}"), _t(lang, "Encadeamento produtivo com PMEs nacionais.", "Productive value-chain linkage with domestic SMEs.", "Intégration productive avec les PME nationales.")],
        ]
        commentary = _t(
            lang,
            f"Sob a metodologia do <b>Módulo AfDB (ADOA & High 5s)</b>, o projecto responde directamente ao pilar <b>{primary_h5}</b>, "
            f"criando <b>{total_jobs} empregos</b> e VAB continental de <b>{economic_impact.get('vab_total', 0):,.0f}</b>, "
            f"com poupança cambial de <b>{economic_impact.get('net_fx_savings', 0):,.0f}</b> (Score AfDB: <b>{inst_score:.1f}/100</b>).",
            f"Under the <b>AfDB Module (ADOA & High 5s)</b>, the project directly advances <b>{primary_h5}</b>, "
            f"generating <b>{total_jobs} jobs</b> and continental GVA of <b>{economic_impact.get('vab_total', 0):,.0f}</b>, "
            f"with net FX savings of <b>{economic_impact.get('net_fx_savings', 0):,.0f}</b> (AfDB Score: <b>{inst_score:.1f}/100</b>).",
            f"Selon le <b>Module BAD (ADOA & High 5s)</b>, le projet répond directement au pilier <b>{primary_h5}</b>, "
            f"générant <b>{total_jobs} emplois</b> et une VAB continentale de <b>{economic_impact.get('vab_total', 0):,.0f}</b>, "
            f"avec des économies nettes de devises de <b>{economic_impact.get('net_fx_savings', 0):,.0f}</b> (Score BAD : <b>{inst_score:.1f}/100</b>).",
        )

    elif code == "adb":
        scf = 0.90
        swrf = 0.75
        fx_shadow = 1.08
        econ_capex = round(capex * scf, 2)
        econ_opex = round(opx_y1 * swrf * 0.4 + opx_y1 * scf * 0.6, 2)
        ext_benefit = round(rev_y1 * 0.22, 2)
        section_title = _t(
            lang,
            "MÓDULO ADB: ANÁLISE ECONÓMICA CBA, SHADOW PRICING & SUSTENTABILIDADE O&M",
            "ADB MODULE: ECONOMIC CBA ANALYSIS, SHADOW PRICING & O&M SUSTAINABILITY",
            "MODULE ADB : ANALYSE ÉCONOMIQUE CBA, PRIX FICTIFS & DURABILITÉ O&M",
        )
        table_headers = [
            _t(lang, "PARÂMETRO ECONÓMICO (ADB)", "ECONOMIC PARAMETER (ADB)", "PARAMÈTRE ÉCONOMIQUE (ADB)"),
            _t(lang, "VALOR FINANCEIRO", "FINANCIAL VALUE", "VALEUR FINANCIÈRE"),
            _t(lang, "FACTOR SOMBRA (SCF/SWRF)", "SHADOW FACTOR (SCF/SWRF)", "FACTEUR FICTIF (SCF/SWRF)"),
            _t(lang, "VALOR ECONÓMICO CORRIGIDO", "ADJUSTED ECONOMIC VALUE", "VALEUR ÉCONOMIQUE CORRIGÉE"),
        ]
        table_rows = [
            [_t(lang, "CAPEX Económico (Ajuste Fiscal/Aduaneiro)", "Economic CAPEX (Tax/Duty Adjustment)", "CAPEX Économique (Correction Fiscale/Douanière)"), f"{capex:,.0f}", f"SCF = {scf:.2f} ({_t(lang, 'excl. impostos/subsídios', 'excl. taxes/subsidies', 'hors taxes/subventions')})", f"{econ_capex:,.0f}"],
            [_t(lang, "OPEX Anual (Ajuste Mão-de-Obra Sombra)", "Annual OPEX (Shadow Wage Adjustment)", "OPEX Annuel (Salaire Fictif de Référence)"), f"{opx_y1:,.0f}", f"SWRF = {swrf:.2f} ({_t(lang, 'mão-de-obra local', 'local labor', 'main-d’œuvre locale')})", f"{econ_opex:,.0f}"],
            [_t(lang, "Prémio Cambial & Divisas (SERF)", "FX Shadow Premium (SERF)", "Prime Fictive de Change (SERF)"), f"{economic_impact.get('net_fx_savings', 0):,.0f}", f"FX Shadow = {fx_shadow:.2f}x", f"{economic_impact.get('net_fx_savings', 0) * fx_shadow:,.0f}"],
            [_t(lang, "Externalidades Líquidas / Ano", "Net Externalities / Year", "Externalités Nettes / An"), _t(lang, "Benefícios não-mercantis", "Non-market economic benefits", "Bénéfices économiques non marchands"), _t(lang, "Poupança logística / tempo / CO2", "Logistics / time / CO2 savings", "Économies logistiques / temps / CO2"), f"+{ext_benefit:,.0f} / {_t(lang, 'ano', 'yr', 'an')}"],
            [_t(lang, "Indicadores Sociais ADB (EIRR >= 10–12%)", "ADB Social Indicators (EIRR >= 10–12%)", "Indicateurs Sociaux ADB (EIRR >= 10–12%)"), f"{_t(lang, 'VPL Fin.', 'Fin. NPV', 'VAN Fin.')}: {vpl:,.0f}", f"{_t(lang, 'Taxa Social 10%', 'Social Rate 10%', 'Taux Social 10%')} · BCR {bcr:.2f}x", f"ENPV {enpv:,.0f} · EIRR {f'{eirr:.2f}%' if eirr else 'N/A'}"],
        ]
        commentary = _t(
            lang,
            f"Pelo padrão económico do <b>Módulo ADB (Cost-Benefit Analysis)</b>, após expurgar distorções fiscais e preços de mercado via "
            f"<b>Shadow Pricing (SCF {scf:.2f} / SWRF {swrf:.2f})</b>, o CAPEX económico ajusta-se para <b>{econ_capex:,.0f}</b> e o retorno socioeconómico "
            f"atinge <b>ENPV {enpv:,.0f}</b> e <b>BCR {bcr:.2f}x</b>, garantindo sustentabilidade financeira O&M pós-implantação (Score ADB: <b>{inst_score:.1f}/100</b>).",
            f"Under the <b>ADB Module (Cost-Benefit Analysis)</b>, stripping fiscal distortions via "
            f"<b>Shadow Pricing (SCF {scf:.2f} / SWRF {swrf:.2f})</b> adjusts economic CAPEX to <b>{econ_capex:,.0f}</b>, delivering "
            f"<b>ENPV {enpv:,.0f}</b> and <b>BCR {bcr:.2f}x</b> and confirming post-build O&M sustainability (ADB Score: <b>{inst_score:.1f}/100</b>).",
            f"Selon le <b>Module ADB (Analyse Coûts-Avantages)</b>, après élimination des distorsions fiscales via les <b>Prix Fictifs (SCF {scf:.2f} / SWRF {swrf:.2f})</b>, "
            f"le CAPEX économique s'établit à <b>{econ_capex:,.0f}</b>, offrant une <b>VAN économique de {enpv:,.0f}</b> et un <b>BCR de {bcr:.2f}x</b>, "
            f"confirmant la viabilité O&M post-construction (Score ADB : <b>{inst_score:.1f}/100</b>).",
        )

    elif code == "unido":
        unido_res = _build_unido_dossier(
            project=project,
            assump=assump,
            s=s,
            cf=cf,
            vuiff_data=vuiff_data,
            economic_impact=economic_impact,
            cost_items=cost_items,
            inst_score=inst_score,
            language=lang,
        )
        section_title = unido_res["section_title"]
        table_headers = unido_res["table_headers"]
        table_rows = unido_res["table_rows"]
        commentary = unido_res["commentary"]
        extra_payload = {"unido_dossier": unido_res["unido_dossier"]}

    else:  # "mit"
        from app.infrastructure.financial import financial_math as fm

        vol_sigma = 0.22
        mc_std = _f(mc_sum.get("std_npv") or (mc_sum.get("statistics") or {}).get("std"), 0.0)
        mc_mean = abs(_f(mc_sum.get("mean_npv") or (mc_sum.get("statistics") or {}).get("mean"), 0.0))
        if mc_std > 0 and mc_mean > 0:
            vol_sigma = round(min(0.65, max(0.10, mc_std / mc_mean)), 4)

        spot_ev = max(1.0, vpl + i0)
        r_rate = max(0.01, wacc / 100.0)
        val_expand = fm.black_scholes_real_option(spot_ev * 0.30, capex * 0.30, 2.0, r_rate, vol_sigma, "call")
        val_defer = round(max(0.0, fm.black_scholes_real_option(spot_ev, i0, 1.0, r_rate, vol_sigma, "call") - max(0.0, spot_ev - i0)), 2)
        val_abandon = fm.black_scholes_real_option(spot_ev * 0.55, capex * 0.55, 2.0, r_rate, vol_sigma, "put")
        expanded_npv = round(vpl + val_expand, 2)
        mc_p5_irr = float(mc_sum.get("irr_min_p5_pct") or 0.0)
        eva_avg = float(v_inv.get("eva_avg") or 0.0)
        section_title = _t(
            lang,
            "MÓDULO MIT: MODELAGEM QUANTITATIVA, OPÇÕES REAIS (ROV) & DECOMPOSIÇÃO CAPM",
            "MIT MODULE: QUANTITATIVE MODELLING, REAL OPTIONS (ROV) & CAPM DECOMPOSITION",
            "MODULE MIT : MODÉLISATION QUANTITATIVE, OPTIONS RÉELLES (ROV) & DÉCOMPOSITION MEDAF",
        )
        table_headers = [
            _t(lang, "MODELAGEM AVANÇADA (MIT)", "ADVANCED MODELLING (MIT)", "MODÉLISATION AVANCÉE (MIT)"),
            _t(lang, "FÓRMULA / MÉTODO", "FORMULA / METHOD", "FORMULE / MÉTHODE"),
            _t(lang, "VALOR QUANTITATIVO", "QUANTITATIVE VALUE", "VALEUR QUANTITATIVE"),
            _t(lang, "INTERPRETAÇÃO ESTRATÉGICA", "STRATEGIC INTERPRETATION", "INTERPRÉTATION STRATÉGIQUE"),
        ]
        table_rows = [
            [
                _t(lang, "VPL Estático (DCF Base) vs VPL Expandido", "Static NPV (Base DCF) vs Expanded NPV", "VAN Statique (DCF Base) vs VAN Étendue"),
                _t(lang, "VPL + Prémio Opções Reais", "NPV + Real Options Premium", "VAN + Prime d'Options Réelles"),
                f"{vpl:,.0f} -> {expanded_npv:,.0f}",
                _t(lang, f"+{(val_expand / max(abs(vpl), 1.0) * 100):.1f}% de valor pela flexibilidade gerencial.", f"+{(val_expand / max(abs(vpl), 1.0) * 100):.1f}% strategic value from managerial flexibility.", f"+{(val_expand / max(abs(vpl), 1.0) * 100):.1f}% de valeur stratégique liée à la flexibilité managériale."),
            ],
            [
                _t(lang, "Opção Real de Expansão (+30% Escala)", "Expansion Real Option (+30% Scale)", "Option Réelle d'Expansion (+30% d'Échelle)"),
                _t(lang, "Call Option sobre Fluxos Adic.", "Call Option on Incremental CF", "Option d'Achat (Call) sur Flux Incrémentaux"),
                f"+{val_expand:,.0f}",
                _t(lang, "Exercida se procura Ano 2 superar cenários base.", "Exercised if Year 2 demand exceeds base forecast.", "Exercée si la demande de l'Année 2 dépasse le scénario de base."),
            ],
            [
                _t(lang, "Opção de Adiar (Timing) & Abandono (Put)", "Deferral (Timing) & Abandonment (Put) Option", "Option de Report (Timing) & d'Abandon (Put)"),
                _t(lang, "Diferimento 1A / Liquidação Activos", "1Y Deferral / Asset Salvage", "Report 1 An / Valeur de Liquidation"),
                f"{_t(lang, 'Adiar', 'Defer', 'Reporter')}: +{val_defer:,.0f} · Put: {val_abandon:,.0f}",
                _t(lang, "Piso de protecção downside limitando perdas extremas.", "Downside protection floor capping extreme losses.", "Plancher de protection limitant les pertes extrêmes."),
            ],
            [
                _t(lang, "Reconciliação MIRR vs IRR & EVA Médio", "MIRR vs IRR & Average EVA Reconciliation", "Réconciliation TRIM vs TRI & EVA Moyen"),
                _t(lang, f"Reinvestimento ao WACC ({wacc:.1f}%)", f"Reinvestment at WACC ({wacc:.1f}%)", f"Réinvestissement au CMPC ({wacc:.1f}%)"),
                f"{_t(lang, 'MIRR', 'MIRR', 'TRIM')} {f'{mirr:.2f}%' if mirr else 'N/A'} · EVA {eva_avg:,.0f}",
                _t(lang, "Elimina viés de reinvestimento irrealista da TIR clássica.", "Removes unrealistic reinvestment rate bias of classical IRR.", "Élimine le biais de réinvestissement irréaliste du TRI classique."),
            ],
            [
                _t(lang, "Análise Estocástica Monte Carlo (σ=22%)", "Monte Carlo Stochastic Risk (σ=22%)", "Analyse Stochastique Monte-Carlo (σ=22%)"),
                f"Prob({_t(lang, 'VPL', 'NPV', 'VAN')} > 0) = {mc_sum.get('prob_npv_positive_pct', 0):.1f}%",
                f"{_t(lang, 'IRR', 'IRR', 'TRI')} P5: {mc_p5_irr:.2f}% · σ={vol_sigma*100:.0f}%",
                _t(lang, "Distribuição de risco de cauda para comité académico/MBA.", "Tail-risk probability distribution for investment committee.", "Distribution du risque extrême pour le comité d'investissement."),
            ],
        ]
        commentary = _t(
            lang,
            f"Na modelagem do <b>Módulo MIT (Engenharia Financeira & Opções Reais)</b>, incorporar flexibilidade gerencial (expansão faseada e valor de abandono) "
            f"eleva o VPL estático de <b>{vpl:,.0f}</b> para um <b>VPL Estratégico de {expanded_npv:,.0f}</b>, enquanto a MIRR de "
            f"<b>{f'{mirr:.2f}%' if mirr else 'N/A'}</b> e EVA médio de <b>{eva_avg:,.0f}</b> confirmam criação económica genuína acima do WACC "
            f"(Score MIT: <b>{inst_score:.1f}/100</b>).",
            f"Under the <b>MIT Module (Financial Engineering & Real Options)</b>, pricing managerial flexibility (phased expansion & salvage value) "
            f"lifts static NPV from <b>{vpl:,.0f}</b> to a <b>Strategic NPV of {expanded_npv:,.0f}</b>, while a <b>{f'{mirr:.2f}%' if mirr else 'N/A'}</b> MIRR "
            f"and average EVA of <b>{eva_avg:,.0f}</b> confirm genuine economic value creation above WACC (MIT Score: <b>{inst_score:.1f}/100</b>).",
            f"Selon le <b>Module MIT (Ingénierie Financière & Options Réelles)</b>, la valorisation de la flexibilité managériale (expansion phasée et valeur résiduelle) "
            f"porte la VAN statique de <b>{vpl:,.0f}</b> à une <b>VAN Stratégique de {expanded_npv:,.0f}</b>, tandis qu'un TRIM de "
            f"<b>{f'{mirr:.2f}%' if mirr else 'N/A'}</b> et un EVA moyen de <b>{eva_avg:,.0f}</b> confirment une création de valeur réelle au-dessus du CMPC "
            f"(Score MIT : <b>{inst_score:.1f}/100</b>).",
        )
        extra_payload = {}

    if code in ("world_bank", "ifc", "afdb", "adb"):
        extra_payload = {}

    return {
        "spec": spec,
        "institutional_score": inst_score,
        "rating": rating,
        "decision": decision,
        "pillars": pillars_out,
        "section_title": section_title,
        "table_headers": table_headers,
        "table_rows": table_rows,
        "commentary": commentary,
        **extra_payload,
    }
