"""Manual Profissional de Formulação de Projetos Bancáveis (IFC, AfDB/BAD, BADEA, BDA, Banca Comercial).

Centraliza:
1. A estrutura padrão de 13 capítulos aplicável a todos os sectores;
2. O modelo completo de diagnóstico A–F (Comercial, Técnica, Operacional, Financeira, Governação, ESG);
3. As premissas financeiras padrão Angola/SADC (cenários Conservador/Base/Optimista, WACC 12%–18%, horizontes 5/10/15 anos, meta DSCR > 1.25x);
4. O motor de cálculo determinístico dos KPIs diagnósticos e de prontidão bancável.
"""

from __future__ import annotations

from typing import Any


DSCR_BANKABLE_TARGET = 1.25
DSCR_BNA_MINIMUM = 1.20
PRIVATE_DISCOUNT_RATE_RANGE = (12.0, 18.0)
STANDARD_HORIZONS = (5, 10, 15)

ANGOLA_SADC_SCENARIOS: dict[str, dict[str, Any]] = {
    "conservative": {
        "code": "conservative",
        "label_pt": "Conservador",
        "label_en": "Conservative",
        "revenue_growth_rate": 5.0,
        "inflation_rate": 12.0,
        "revenue_adjustment_pct": -10.0,
        "opex_adjustment_pct": 8.0,
        "description_pt": "Crescimento da Receita 5%/ano · Inflação 12%/ano · Choque cautelar -10% vendas / +8% OPEX",
    },
    "base": {
        "code": "base",
        "label_pt": "Base",
        "label_en": "Base",
        "revenue_growth_rate": 10.0,
        "inflation_rate": 10.0,
        "revenue_adjustment_pct": 0.0,
        "opex_adjustment_pct": 0.0,
        "description_pt": "Crescimento da Receita 10%/ano · Inflação 10%/ano · Cenário de referência Angola/SADC",
    },
    "optimistic": {
        "code": "optimistic",
        "label_pt": "Optimista",
        "label_en": "Optimistic",
        "revenue_growth_rate": 15.0,
        "inflation_rate": 8.0,
        "revenue_adjustment_pct": 15.0,
        "opex_adjustment_pct": -5.0,
        "description_pt": "Crescimento da Receita 15%/ano · Inflação 8%/ano · Eficiência operacional +15% receita / -5% OPEX",
    },
}

STANDARD_13_CHAPTERS: tuple[dict[str, Any], ...] = (
    {"number": 1, "key": "executive_summary", "title_pt": "1. Resumo Executivo", "title_en": "1. Executive Summary", "desc_pt": "Síntese executiva, KPIs FCFF, parecer bancável (DSCR > 1.25x) e tese de investimento", "desc_en": "Executive synthesis, FCFF KPIs, bankable credit opinion (DSCR > 1.25x) & investment thesis"},
    {"number": 2, "key": "project_profile", "title_pt": "2. Perfil do Projeto", "title_en": "2. Project Profile", "desc_pt": "Identificação da sociedade, promotor, localização geográfica, sector e objecto", "desc_en": "Legal entity profile, sponsor, geographic coordinates, business sector & project scope"},
    {"number": 3, "key": "commercial_feasibility", "title_pt": "3. Viabilidade Comercial", "title_en": "3. Commercial Feasibility", "desc_pt": "TAM/SAM/SOM, Quota de Mercado, CAGR, análise de clientes (Ticket, LTV, Frequência)", "desc_en": "TAM/SAM/SOM sizing, market share, CAGR & unit economics (ticket, LTV, frequency)"},
    {"number": 4, "key": "technical_feasibility", "title_pt": "4. Viabilidade Técnica", "title_en": "4. Technical Feasibility", "desc_pt": "Localização, energia, água, acessos, logística, capacidade instalada e taxa de utilização", "desc_en": "Site engineering, power/water utilities, access, logistics, installed capacity & utilization"},
    {"number": 5, "key": "operational_feasibility", "title_pt": "5. Viabilidade Operacional", "title_en": "5. Operational Feasibility", "desc_pt": "Equipa executora, RH qualificados (INSS 8%/3%), processos, produtividade e lead time", "desc_en": "Execution team, staffing, SOP workflows, unit labor productivity & operational lead times"},
    {"number": 6, "key": "financial_feasibility", "title_pt": "6. Viabilidade Financeira", "title_en": "6. Financial Feasibility", "desc_pt": "CAPEX 6 categorias, DRE, Cash Flow, Payback, VAL, TIR, Break-Even e análise SWOT", "desc_en": "6-category CAPEX, Income Statement, FCFF, Payback, NPV, IRR, Break-Even & SWOT"},
    {"number": 7, "key": "governance_management", "title_pt": "7. Governação e Gestão", "title_en": "7. Governance & Management", "desc_pt": "Conselho de Administração, auditoria, políticas internas, segregação e compliance", "desc_en": "Board structure, external audit, internal controls, segregation of duties & compliance"},
    {"number": 8, "key": "esg", "title_pt": "8. ESG", "title_en": "8. ESG", "desc_pt": "Pegada CO2, água, renováveis, inclusão social (mulheres/jovens), formação e ética IFC", "desc_en": "CO2 footprint, water intensity, renewables, social inclusion (women/youth) & IFC PS1–PS8"},
    {"number": 9, "key": "risks", "title_pt": "9. Riscos", "title_en": "9. Risks", "desc_pt": "Cenários Angola/SADC, Tornado de sensibilidade, Monte Carlo e matriz de mitigação", "desc_en": "Regional SADC scenarios, Tornado sensitivity, Monte Carlo trials & mitigation matrix"},
    {"number": 10, "key": "financing_structure", "title_pt": "10. Estrutura de Financiamento", "title_en": "10. Financing Structure", "desc_pt": "Capital próprio vs Dívida (Price/SAC), serviço da dívida e rácio DSCR bancável", "desc_en": "Equity vs Senior Debt (Price/SAC), amortization schedule & bankable DSCR covenants"},
    {"number": 11, "key": "economic_evaluation", "title_pt": "11. Avaliação Económica", "title_en": "11. Economic Evaluation", "desc_pt": "Benchmarking Angola/SADC, alinhamento PRODESI/AIPEX e Balanço Previsional PGC", "desc_en": "Regional SADC benchmarking, macro GVA/FX impact & IFRS / statutory Balance Sheet"},
    {"number": 12, "key": "final_recommendation", "title_pt": "12. Recomendação Final", "title_en": "12. Final Recommendation", "desc_pt": "Deliberação conclusiva para IFC, AfDB/BAD, BADEA, BDA e banca comercial", "desc_en": "Formal credit & investment deliberation for IFC, AfDB, UNIDO, DFIs & commercial banks"},
    {"number": 13, "key": "annexes", "title_pt": "13. Anexos", "title_en": "13. Annexes", "desc_pt": "KPIs específicos do sector, orçamentos rastreáveis, auditoria V2.0, termo e QR SHA-256", "desc_en": "Sector KPIs, statutory depreciation, analytical cost centers, V2.0 audit & SHA-256 QR"},
)

DIAGNOSTIC_QUESTIONS: dict[str, dict[str, Any]] = {
    "A_commercial": {
        "code": "A",
        "title_pt": "Viabilidade Comercial (Mercado & Clientes)",
        "market_questions": [
            "Quem compra?",
            "Quantos compram?",
            "Onde compram?",
            "Qual a frequência de compra?",
            "O mercado está a crescer?",
            "Existem substitutos?",
        ],
        "client_questions": [
            "Quem é o cliente-alvo?",
            "Qual o rendimento médio?",
            "Qual o comportamento de compra?",
            "Quanto está disposto a pagar?",
        ],
        "formulas": {
            "CAGR": "((Valor Final / Valor Inicial)^(1/n)) - 1",
            "Quota de Mercado": "Vendas da Empresa / Vendas Totais do Mercado",
            "Receita": "Clientes × Ticket Médio × Frequência Anual",
            "Lifetime Value (LTV)": "Receita Média × Vida do Cliente",
        },
    },
    "B_technical": {
        "code": "B",
        "title_pt": "Viabilidade Técnica (Localização & Capacidade)",
        "location_questions": [
            "A localização é adequada?",
            "Existe energia?",
            "Existe água?",
            "Existem acessos?",
        ],
        "capacity_questions": [
            "Qual a capacidade instalada?",
            "Qual a capacidade utilizada?",
            "Existe escalabilidade?",
        ],
        "formulas": {
            "Taxa de Utilização": "Capacidade Utilizada / Capacidade Instalada",
        },
    },
    "C_operational": {
        "code": "C",
        "title_pt": "Viabilidade Operacional",
        "questions": [
            "Quem executa?",
            "Existem RH qualificados?",
            "Os processos estão documentados?",
        ],
        "formulas": {
            "Produtividade": "Output / Número de Trabalhadores",
        },
    },
    "D_financial": {
        "code": "D",
        "title_pt": "Viabilidade Financeira",
        "investment_template": [
            "Terreno",
            "Infraestrutura",
            "Equipamentos",
            "Software",
            "Licenças",
            "Capital Circulante",
        ],
        "revenue_questions": [
            "Quantos clientes?",
            "Qual o preço médio?",
            "Qual o crescimento esperado?",
        ],
        "fixed_cost_items": ["Salários", "Rendas", "Seguros", "Licenças"],
        "variable_cost_items": ["Combustível", "Matérias-primas", "Comissões", "Energia"],
        "formulas": {
            "EBITDA": "Receita - Custos Operacionais",
            "Margem EBITDA": "EBITDA / Receita",
            "Fluxo de Caixa": "Entradas - Saídas",
            "Payback": "Investimento Inicial ÷ Fluxo de Caixa Anual",
            "VAL (NPV)": "Σ FCt/(1+r)^t - Investimento Inicial",
            "TIR (IRR)": "Taxa que faz NPV = 0",
            "Break-Even": "Custos Fixos / (Preço - Custo Variável)",
            "DSCR": "Fluxo de Caixa Operacional (CFADS) / Serviço da Dívida (Meta > 1.25x)",
        },
    },
    "E_governance": {
        "code": "E",
        "title_pt": "Governação e Gestão",
        "questions": [
            "Existe Conselho de Administração?",
            "Existe Auditoria?",
            "Existem políticas internas?",
            "Existe segregação de funções?",
        ],
        "indicators": [
            "Número de Administradores",
            "Número de Reuniões",
            "Incidentes de Compliance",
        ],
    },
    "F_esg": {
        "code": "F",
        "title_pt": "ESG (Ambiental, Social & Governação)",
        "environmental_questions": [
            "Qual o impacto ambiental?",
            "Existem emissões?",
        ],
        "social_questions": [
            "Quantos empregos?",
            "Quantas mulheres?",
            "Quantos jovens?",
        ],
        "indicators": {
            "Environmental": ["CO2", "Consumo Água", "Energia Renovável"],
            "Social": ["Empregos", "Inclusão", "Treinamentos"],
            "Governance": ["Auditorias", "Compliance", "Ética"],
        },
    },
}


def default_bankable_dossier(sector: str = "other", province: str | None = None) -> dict[str, Any]:
    """Estrutura inicial padronizada do Dossiê Bancável (Secções A–F + Premissas SADC)."""
    sec = (sector or "other").lower().strip()
    prov = province or "Luanda"
    env_co2 = 420.0 if sec in ("mining", "energy", "transport", "manufacturing") else (180.0 if sec in ("agroindustry", "construction") else 65.0)
    env_water = 14000.0 if sec in ("agriculture", "livestock", "agroindustry", "fisheries") else 2400.0

    return {
        "commercial": {
            "target_buyers": "Empresas, distribuidores regionais e consumidores finais em Angola/SADC",
            "buyers_count": 1200,
            "geography": f"{prov} e corredores económicos nacionais",
            "purchase_frequency_annual": 12.0,
            "market_growing": True,
            "has_substitutes": True,
            "substitutes_note": "Produtos importados sujeitos a risco cambial e tempos logísticos",
            "tam_aoa": 2500000000.0,
            "sam_aoa": 750000000.0,
            "som_aoa": 120000000.0,
            "market_total_sales_aoa": 750000000.0,
            "market_initial_value_aoa": 500000000.0,
            "market_final_value_aoa": 732050000.0,
            "market_growth_years": 4,
            "target_client_profile": "Clientes institucionais B2B e famílias urbanas de rendimento médio",
            "avg_client_income_aoa": 450000.0,
            "buying_behavior": "Compras recorrentes programadas com preferência por fornecimento fiável",
            "willingness_to_pay_aoa": 45000.0,
            "avg_ticket_aoa": 45000.0,
            "customer_lifetime_years": 3.0,
        },
        "technical": {
            "location_adequate": True,
            "location_rationale": f"Localização em {prov} com proximidade aos eixos rodoviários e mercados de escoamento",
            "has_power": True,
            "has_water": True,
            "has_road_access": True,
            "distance_to_market_km": 28.0,
            "logistics_cost_annual_aoa": 4500000.0,
            "avg_transport_time_hours": 1.5,
            "installed_capacity": 100000.0,
            "utilized_capacity": 70000.0,
            "capacity_unit": "unidades/ano",
            "is_scalable": True,
            "scalability_note": "Expansão modular prevista por turnos adicionais ou ampliação de linha no Ano 3",
        },
        "operational": {
            "executing_entity": "Equipa executiva residente com gestão financeira e técnica dedicada",
            "has_qualified_hr": True,
            "processes_documented": True,
            "annual_output_units": 70000.0,
            "workers_count": 12,
            "operational_efficiency_pct": 85.0,
            "lead_time_days": 5.0,
        },
        "financial_structure": {
            "capex_breakdown": {
                "land_aoa": 0.0,
                "infrastructure_aoa": 0.0,
                "equipment_aoa": 0.0,
                "software_aoa": 0.0,
                "licenses_aoa": 0.0,
                "working_capital_aoa": 0.0,
            },
            "unit_price_aoa": 1500.0,
            "variable_unit_cost_aoa": 750.0,
            "fixed_costs_annual_aoa": 12000000.0,
            "dscr_target": DSCR_BANKABLE_TARGET,
        },
        "governance": {
            "has_board": True,
            "has_audit": True,
            "has_internal_policies": True,
            "has_segregation_of_duties": True,
            "directors_count": 3,
            "annual_board_meetings": 4,
            "compliance_incidents": 0,
        },
        "esg": {
            "environmental_impact_note": "Impacto mitigado com plano de gestão ambiental e eficiência energética (IFC PS1)",
            "has_emissions": True,
            "co2_tons_year": env_co2,
            "water_consumption_m3_year": env_water,
            "renewable_energy_pct": 35.0,
            "jobs_created": 12,
            "women_count": 5,
            "youth_count": 7,
            "annual_trainings": 4,
            "audits_per_year": 2,
            "compliance_score_pct": 92.0,
            "has_ethics_code": True,
        },
        "angola_sadc": {
            "scenario_profile": "base",
            "horizon_preset": 5,
            "discount_rate_pct": 12.0,
        },
    }


def merge_bankable_dossier(
    sector: str,
    raw: dict[str, Any] | None,
    *,
    province: str | None = None,
) -> dict[str, Any]:
    """Mescla dados salvos no projecto com os defaults completos A–F sem perder chaves."""
    base = default_bankable_dossier(sector=sector, province=province)
    if not isinstance(raw, dict) or not raw:
        return base
    for sec_key, sec_val in raw.items():
        if sec_key in base and isinstance(base[sec_key], dict) and isinstance(sec_val, dict):
            for k, v in sec_val.items():
                if isinstance(base[sec_key].get(k), dict) and isinstance(v, dict):
                    base[sec_key][k] = {**base[sec_key][k], **v}
                elif v is not None:
                    base[sec_key][k] = v
        elif sec_val is not None:
            base[sec_key] = sec_val
    return base


def _f(val: Any, default: float = 0.0) -> float:
    try:
        return float(val) if val not in (None, "") else default
    except (TypeError, ValueError):
        return default


def compute_bankable_diagnostic_metrics(
    *,
    sector: str,
    dossier: dict[str, Any] | None,
    cash_flows: dict[str, Any] | None = None,
    indicators_summary: dict[str, Any] | None = None,
    assumptions: dict[str, Any] | None = None,
    cost_items: list[dict[str, Any]] | None = None,
    province: str | None = None,
) -> dict[str, Any]:
    """Calcula todos os indicadores determinísticos A–F do Manual Profissional."""
    merged = merge_bankable_dossier(sector, dossier, province=province)
    comm = merged["commercial"]
    tech = merged["technical"]
    oper = merged["operational"]
    fstruct = merged["financial_structure"]
    gov = merged["governance"]
    esg = merged["esg"]

    cf = cash_flows or {}
    summary = indicators_summary or {}
    assump = assumptions or {}

    # A. Comercial
    revs = cf.get("revenue") or []
    yr1_rev = _f(revs[1] if len(revs) > 1 else assump.get("annual_revenue_year1"), 0.0)
    buyers_count = max(0.0, _f(comm.get("buyers_count"), 0.0))
    freq = max(0.0, _f(comm.get("purchase_frequency_annual"), 1.0))
    ticket = max(0.0, _f(comm.get("avg_ticket_aoa"), 0.0))
    life_yrs = max(0.0, _f(comm.get("customer_lifetime_years"), 1.0))

    company_sales = yr1_rev if yr1_rev > 0 else round(buyers_count * ticket * freq, 2)
    tam = max(0.0, _f(comm.get("tam_aoa"), 0.0))
    sam = max(0.0, _f(comm.get("sam_aoa"), 0.0))
    som = max(0.0, _f(comm.get("som_aoa"), 0.0))
    mkt_sales = max(0.0, _f(comm.get("market_total_sales_aoa"), sam or tam))
    raw_market_share = (company_sales / mkt_sales) * 100.0 if mkt_sales > 0 else 0.0
    raw_penetration_som = (company_sales / som) * 100.0 if som > 0 else 0.0
    market_share_pct = round(min(100.0, raw_market_share), 2)
    penetration_som_pct = round(min(100.0, raw_penetration_som), 2)

    init_v = max(0.0, _f(comm.get("market_initial_value_aoa"), 0.0))
    final_v = max(0.0, _f(comm.get("market_final_value_aoa"), 0.0))
    n_cagr = max(1.0, _f(comm.get("market_growth_years"), 1.0))
    cagr_pct = round((((final_v / init_v) ** (1.0 / n_cagr)) - 1.0) * 100.0, 2) if init_v > 0 and final_v > 0 else 0.0
    client_ltv = round(ticket * freq * life_yrs, 2)

    # B. Técnica
    cap_inst = max(0.0, _f(tech.get("installed_capacity"), 0.0))
    cap_used = max(0.0, _f(tech.get("utilized_capacity"), 0.0))
    utilization_pct = round(min(100.0, (cap_used / cap_inst) * 100.0), 2) if cap_inst > 0 else 0.0
    infra_checks = [bool(tech.get("location_adequate")), bool(tech.get("has_power")), bool(tech.get("has_water")), bool(tech.get("has_road_access"))]
    infra_readiness_pct = round((sum(1 for x in infra_checks if x) / 4.0) * 100.0, 1)

    # C. Operacional
    workers = max(1.0, _f(oper.get("workers_count"), 1.0))
    output_units = max(0.0, _f(oper.get("annual_output_units"), cap_used))
    productivity_per_worker = round(output_units / workers, 2)
    revenue_per_worker = round(company_sales / workers, 2)
    op_checks = [bool(oper.get("has_qualified_hr")), bool(oper.get("processes_documented"))]

    # D. Financeira — Investimento 6 categorias + Break-Even + DSCR > 1.25x
    capex_breakdown = dict(fstruct.get("capex_breakdown") or {})
    # Se todos zero, derivar automaticamente de cost_items + nfm0 quando disponíveis
    if sum(_f(v) for v in capex_breakdown.values()) <= 0:
        capex_total = _f(cf.get("capex_initial") or summary.get("capex_total"), 0.0)
        nfm0_total = _f(cf.get("nfm_initial") or summary.get("nfm_initial"), 0.0)
        land = infra = equip = soft = lic = 0.0
        for item in cost_items or []:
            if str(item.get("type", "")).lower() != "capex":
                continue
            cat = str(item.get("category") or "").lower()
            desc = str(item.get("description") or "").lower()
            val = _f(item.get("total") or item.get("total_amount"), 0.0)
            txt = f"{cat} {desc}"
            if any(k in txt for k in ("terreno", "land", "imóvel", "lote")):
                land += val
            elif any(k in txt for k in ("infra", "armaz", "obra", "nave", "edif")):
                infra += val
            elif any(k in txt for k in ("solar", "energia", "equip", "máquina", "maquina")):
                equip += val
            elif any(k in txt for k in ("software", "erp", "ti ", "cloud")):
                soft += val
            elif any(k in txt for k in ("licen", "alvar", "registo", "legal")):
                lic += val
            else:
                equip += val
        if capex_total > 0 and (land + infra + equip + soft + lic) == 0:
            infra = round(capex_total * 0.30, 2)
            equip = round(capex_total * 0.55, 2)
            soft = round(capex_total * 0.05, 2)
            lic = round(capex_total - infra - equip - soft, 2)
        capex_breakdown = {
            "land_aoa": round(land, 2),
            "infrastructure_aoa": round(infra, 2),
            "equipment_aoa": round(equip, 2),
            "software_aoa": round(soft, 2),
            "licenses_aoa": round(lic, 2),
            "working_capital_aoa": round(nfm0_total, 2),
        }

    unit_price = max(0.0, _f(fstruct.get("unit_price_aoa"), 0.0))
    var_cost = max(0.0, _f(fstruct.get("variable_unit_cost_aoa"), 0.0))
    fixed_costs = max(0.0, _f(fstruct.get("fixed_costs_annual_aoa"), 0.0))
    contrib_margin = unit_price - var_cost
    be_units = round(fixed_costs / contrib_margin, 2) if contrib_margin > 0 and fixed_costs > 0 else None

    dscr_min = summary.get("dscr_min")
    dscr_bankable_ok = dscr_min is None or float(dscr_min) > DSCR_BANKABLE_TARGET
    dscr_bna_ok = dscr_min is None or float(dscr_min) >= DSCR_BNA_MINIMUM

    # E. Governação (0-100)
    gov_flags = [
        bool(gov.get("has_board")),
        bool(gov.get("has_audit")),
        bool(gov.get("has_internal_policies")),
        bool(gov.get("has_segregation_of_duties")),
    ]
    incidents = int(_f(gov.get("compliance_incidents"), 0))
    gov_score = max(0.0, round((sum(1 for g in gov_flags if g) / 4.0) * 100.0 - incidents * 10.0, 1))

    # F. ESG (0-100)
    jobs = max(0.0, _f(esg.get("jobs_created"), workers))
    women = max(0.0, _f(esg.get("women_count"), 0.0))
    youth = max(0.0, _f(esg.get("youth_count"), 0.0))
    women_pct = round(min(100.0, (women / jobs) * 100.0), 1) if jobs > 0 else 0.0
    youth_pct = round(min(100.0, (youth / jobs) * 100.0), 1) if jobs > 0 else 0.0
    renew_pct = max(0.0, min(100.0, _f(esg.get("renewable_energy_pct"), 0.0)))
    comp_pct = max(0.0, min(100.0, _f(esg.get("compliance_score_pct"), 80.0)))
    ethics_pts = 100.0 if esg.get("has_ethics_code") else 40.0
    esg_score = round((comp_pct * 0.4 + min(100.0, renew_pct + 30.0) * 0.3 + ethics_pts * 0.3), 1)

    # Índice Global de Prontidão Bancável (0-100%) across 6 pillars (A-F)
    op_score = round((sum(1 for x in op_checks if x) / 2.0) * 100.0, 1)
    comm_checks = [
        tam > 0 and sam > 0 and som > 0,
        buyers_count > 0 and ticket > 0,
        cagr_pct > 0,
    ]
    comm_score = round((sum(1 for x in comm_checks if x) / 3.0) * 100.0, 1)
    tech_score = round((infra_readiness_pct * 0.6) + (min(100.0, utilization_pct) * 0.4), 1)
    has_calc = bool(summary)
    fin_score = round(
        (35.0 if has_calc else 0.0)
        + (25.0 if sum(_f(v) for v in capex_breakdown.values()) > 0 else 0.0)
        + (40.0 if (has_calc and dscr_bankable_ok) else (20.0 if has_calc and dscr_bna_ok else 0.0)),
        1,
    )
    overall_score = round(
        comm_score * 0.15
        + tech_score * 0.15
        + op_score * 0.15
        + fin_score * 0.25
        + gov_score * 0.15
        + esg_score * 0.15,
        1,
    )
    pending_actions: list[str] = []
    if not has_calc:
        pending_actions.append("Executar cálculo financeiro (aba Análise) para apurar VAL, TIR e DSCR")
    elif not dscr_bankable_ok:
        pending_actions.append(f"Ajustar dívida/prazo para atingir DSCR > {DSCR_BANKABLE_TARGET:.2f}x")
    if infra_readiness_pct < 100.0:
        pending_actions.append("Confirmar energia, água e acessos logísticos na Secção B")
    if op_score < 100.0:
        pending_actions.append("Confirmar RH qualificados e processos documentados na Secção C")
    if gov_score < 75.0:
        pending_actions.append("Reforçar governação (Conselho, Auditoria, Segregação de Funções)")
    if not esg.get("has_ethics_code"):
        pending_actions.append("Activar Código de Ética e conformidade IFC PS1 na Secção F")

    tier_pt = "Pronto / Bancável (IFC · AfDB · BDA)" if overall_score >= 80.0 else (
        "Condicionado (Ajustes Menores)" if overall_score >= 60.0 else "Em Estruturação"
    )
    tier_en = "Bankable Ready (IFC · AfDB · BDA)" if overall_score >= 80.0 else (
        "Conditional (Minor Adjustments)" if overall_score >= 60.0 else "Structuring"
    )

    return {
        "commercial": {
            **comm,
            "company_sales_aoa": round(company_sales, 2),
            "cagr_pct": cagr_pct,
            "market_share_pct": market_share_pct,
            "penetration_som_pct": penetration_som_pct,
            "client_ltv_aoa": client_ltv,
        },
        "technical": {
            **tech,
            "utilization_pct": utilization_pct,
            "infra_readiness_pct": infra_readiness_pct,
        },
        "operational": {
            **oper,
            "productivity_per_worker": productivity_per_worker,
            "revenue_per_worker_aoa": revenue_per_worker,
            "operational_readiness_pct": op_score,
        },
        "financial": {
            "capex_breakdown": capex_breakdown,
            "break_even_units": be_units,
            "dscr_bankable_target": DSCR_BANKABLE_TARGET,
            "dscr_bna_minimum": DSCR_BNA_MINIMUM,
            "dscr_bankable_compliant": dscr_bankable_ok,
            "dscr_bna_compliant": dscr_bna_ok,
        },
        "governance": {
            **gov,
            "governance_score_pct": gov_score,
        },
        "esg": {
            **esg,
            "women_pct": women_pct,
            "youth_pct": youth_pct,
            "esg_score_pct": esg_score,
        },
        "bankability_index": {
            "overall_score_pct": overall_score,
            "tier_pt": tier_pt,
            "tier_en": tier_en,
            "pending_actions": pending_actions,
            "pillar_scores": {
                "commercial": comm_score,
                "technical": tech_score,
                "operational": op_score,
                "financial": fin_score,
                "governance": gov_score,
                "esg": esg_score,
            },
        },
        "chapters": list(STANDARD_13_CHAPTERS),
    }
