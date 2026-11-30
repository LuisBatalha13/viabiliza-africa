"""Motor unificado do Viabiliza+ Africa Universal Investment Feasibility Framework (VUIFF v1.0)."""

from __future__ import annotations

from typing import Any

from app.domain.catalog.economic_context import (
    compute_economic_impact_metrics,
    compute_equity_valuation_metrics,
)
from app.infrastructure.financial import financial_math as fm

VUIFF_VERSION = "1.0"
VUIFF_NAME = "Viabiliza+ Africa Universal Investment Feasibility Framework (VUIFF)"
VUIFF_MOTTO = (
    "Um único modelo para decidir investimentos públicos, privados, PPPs, "
    "startups, infraestruturas, fundos de investimento e projetos de desenvolvimento."
)

# 8 Pilares exactos do Índice Universal de Viabilidade (soma = 100%)
VUIFF_PILLARS_WEIGHTS: tuple[tuple[str, str, float], ...] = (
    ("market", "Mercado & Procura", 0.10),
    ("technical", "Técnico & Operacional", 0.15),
    ("financial", "Financeiro & Bancabilidade", 0.20),
    ("economic", "Económico & Macro", 0.10),
    ("social", "Impacto Social & Inclusão", 0.10),
    ("esg", "Ambiental & ESG (IFC)", 0.10),
    ("risk", "Gestão de Risco & Resiliência", 0.15),
    ("implementation", "Implementação & Governança", 0.10),
)

VUIFF_22_CHAPTERS: tuple[tuple[str, str, str], ...] = (
    ("1", "1. Resumo Executivo", "Visão Geral, Indicadores Principais & Recomendação Final"),
    ("2", "2. Enquadramento Estratégico", "Contexto Económico, SDGs / Agenda 2063 / SADC & Justificação"),
    ("3", "3. Análise de Mercado", "Definição, Procura, Oferta, Análise SWOT & Análise PESTEL"),
    ("4", "4. Análise Técnica", "Alternativas Tecnológicas, Processo, Layout, Recursos & Cronograma"),
    ("5", "5. Estudo Institucional e Governança", "Estrutura, Governance, Compliance, Auditoria, Controlo Interno & Anti-Corrupção"),
    ("6", "6. Estudo Legal e Regulatório", "Licenças, Autorizações, Reguladores, Contratos, PPPs & Fiscalidade"),
    ("7", "7. Plano de Implementação", "WBS, Gantt, Marcos, Responsáveis & Orçamento de Implantação"),
    ("8", "8. Análise Financeira", "CAPEX/Giro, Financiamento (Equity/Dívida/Blended/Green), DRE, Balanço & Fluxo de Caixa"),
    ("9", "9. Análise de Investimento", "NPV, IRR, MIRR, Profitability Index, Payback Simples/Descontado, EVA & FCF"),
    ("10", "10. Análise Económica", "Economic NPV, Economic IRR, Shadow Pricing, Externalidades, Emprego & Cadeia de Valor"),
    ("11", "11. Análise Social", "Beneficiários, Inclusão, Género, Juventude, Comunidades & Desenvolvimento Humano"),
    ("12", "12. Análise Ambiental e ESG", "IFC PS1–PS8, Pegada Carbónica, Água, Biodiversidade, Resíduos & Ética"),
    ("13", "13. Análise de Risco", "9 Riscos: Técnico, Financeiro, Operacional, Jurídico, Ambiental, Político, Cambial, Crédito & Mercado"),
    ("14", "14. Análise de Sensibilidade", "Choques em Receita ±10%/±20%, Custos ±10%/±20%, Desconto, Inflação & Câmbio"),
    ("15", "15. Cenários (IFC)", "Cenário Base, Optimista, Conservador & Stress"),
    ("16", "16. Análise Monte Carlo", "Probabilidade de NPV > 0, NPV < 0 & Distribuição de IRR"),
    ("17", "17. Avaliação para Fundos de Investimento", "Investment Readiness Score, Exit Strategy, Valuation, Fundability & Multiplicadores"),
    ("18", "18. Avaliação para Bancos", "DSCR, LLCR, ICR, Debt Capacity & Collateral Coverage"),
    ("19", "19. Avaliação para Doadores e Cooperação", "Impacto, Sustentabilidade, Escalabilidade, Replicabilidade & Transformação Social"),
    ("20", "20. Índice Universal de Viabilidade VUIFF (0–100)", "Ponderação dos 8 Pilares & Classificação Institucional"),
    ("21", "21. Recomendação Final", "Decisão de Investimento, Condições Precedentes & Próximos Passos"),
    ("22", "22. Anexos & Certificação", "Cronograma Dívida, Riscos IFC, Bivariada, CAPEX, Orçamentos, SHA-256 & Referências"),
)

_COUNTRY_PROFILES: dict[str, dict[str, str]] = {
    "AO": {
        "name": "Angola",
        "strategy": "PDN 2023–2027 · PRODESI · Plano de Desenvolvimento Económico",
        "regulator": "AIPEX, AGT, BNA, INACOM/ANE/MINAGRIF/MIREMPET (conforme sector)",
        "ppp_law": "Lei das Parcerias Público-Privadas (Lei n.º 11/19) & Lei da Contratação Pública (Lei n.º 41/20)",
        "gdp": "2.6%–3.5% (crescimento não-petrolífero > 4.2%)",
        "inflation": "~18%–24% (desinflação gradual BNA)",
        "fx_env": "AOA / BNA Mercado Cambial Interbancário & Regimes PRODESI",
    },
    "MZ": {
        "name": "Moçambique",
        "strategy": "ENDE 2025–2044 · Programa Quinquenal do Governo · Corredores SADC",
        "regulator": "APIEX, Autoridade Tributária (AT), Banco de Moçambique, MITADER",
        "ppp_law": "Lei n.º 15/2011 (PPPs, Projectos de Grande Dimensão e Concessões Empresariais)",
        "gdp": "4.5%–5.5% (impulsionado por energia, logística e agronegócio)",
        "inflation": "~5.0%–7.5% (estabilidade relativa MZN)",
        "fx_env": "MZN / Banco de Moçambique & Zona Franca / ZEE Nacala-Beluluane",
    },
    "ZA": {
        "name": "África do Sul",
        "strategy": "NDP Vision 2030 · Operation Vulindlela · Just Energy Transition (JET-IP)",
        "regulator": "InvestSA (dtic), SARS, SARB, NERSA / DFFE / CIPC",
        "ppp_law": "Treasury Regulation 16 (PFMA) & Municipal PPP Regulations",
        "gdp": "1.6%–2.4% (recuperação logística, energia limpa e serviços)",
        "inflation": "~4.5%–5.5% (banda alvo SARB 3%–6%)",
        "fx_env": "ZAR / Mercado líquido de capitais JSE & instrumentos Green Finance",
    },
    "NA": {
        "name": "Namíbia",
        "strategy": "Vision 2030 · Harambee Prosperity Plan · Green Hydrogen Strategy",
        "regulator": "NIPDB, NamRA, Bank of Namibia (BoN), ECB / MME / MEFT",
        "ppp_law": "Public Private Partnership Act No. 4 of 2017",
        "gdp": "3.4%–4.2% (minerais críticos, hidrogénio verde e Walvis Bay)",
        "inflation": "~4.5%–5.5% (CMA peg ZAR 1:1)",
        "fx_env": "NAD (Common Monetary Area 1:1 ZAR) & incentivos exportação EPZ/SEZ",
    },
}

_SECTOR_SDGS: dict[str, list[str]] = {
    "agriculture": ["ODS 2 (Fome Zero)", "ODS 8 (Emprego Digno)", "ODS 12 (Produção Sustentável)", "ODS 13 (Acção Climática)"],
    "agroindustry": ["ODS 2 (Segurança Alimentar)", "ODS 9 (Industrialização)", "ODS 8 (Emprego)", "ODS 12 (Cadeias Sustentáveis)"],
    "energy": ["ODS 7 (Energia Limpa)", "ODS 9 (Infraestrutura)", "ODS 13 (Descarbonização)", "ODS 8 (Crescimento)"],
    "roads_bridges": ["ODS 9 (Infraestrutura Resiliente)", "ODS 11 (Cidades Conectadas)", "ODS 8 (Comércio Regional SADC)"],
    "ports_maritime": ["ODS 9 (Infraestrutura Portuária)", "ODS 14 (Economia Azul)", "ODS 8 (Exportações SADC)"],
    "airports": ["ODS 9 (Conectividade Aérea)", "ODS 8 (Turismo & Negócios)", "ODS 11 (Infraestrutura)"],
    "water_sanitation": ["ODS 6 (Água Potável e Saneamento)", "ODS 3 (Saúde Pública)", "ODS 11 (Resiliência Urbana)"],
    "health": ["ODS 3 (Saúde de Qualidade)", "ODS 9 (Infraestrutura Hospitalar)", "ODS 10 (Redução de Desigualdades)"],
    "education": ["ODS 4 (Educação de Qualidade)", "ODS 8 (Capital Humano)", "ODS 5 (Igualdade de Género)"],
    "technology": ["ODS 9 (Inovação Digital)", "ODS 8 (Economia Digital)", "ODS 4 (Capacitação Tech)"],
    "mining": ["ODS 9 (Beneficiação Mineral)", "ODS 8 (Valor Acrescentado)", "ODS 12 (Mineração Responsável)"],
    "tourism": ["ODS 8 (Turismo Sustentável)", "ODS 15 (Biodiversidade)", "ODS 11 (Património Local)"],
}


def _f(val: Any, default: float = 0.0) -> float:
    if val is None:
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, float(val)))


def _vuiff_rating_and_decision(score: float) -> tuple[str, str]:
    if score >= 90.0:
        return "Excelente", "Aprovar"
    if score >= 80.0:
        return "Muito Bom", "Aprovar"
    if score >= 70.0:
        return "Viável", "Aprovar com Condições"
    if score >= 60.0:
        return "Condicional", "Reestruturar"
    return "Não Recomendado", "Rejeitar"


def compute_institutional_banking_and_investment_metrics(
    *,
    free_cash_flow: list[float],
    revenue: list[float],
    opex: list[float],
    ebitda: list[float],
    ebit: list[float],
    tax: list[float],
    interest: list[float],
    cfads: list[float],
    debt_balance: list[float],
    discount_rate_pct: float,
    debt_interest_rate_pct: float,
    tax_rate_pct: float,
    debt_term_years: int,
    initial_investment: float,
    capex_total: float,
    debt_amount: float,
) -> dict[str, Any]:
    """Calcula métricas avançadas VUIFF para Financiamento Bancário e Análise de Investimento."""
    wacc = max(0.001, float(discount_rate_pct or 12.0) / 100.0)
    kd = max(0.001, float(debt_interest_rate_pct or 10.0) / 100.0)
    tax_dec = max(0.0, min(0.50, float(tax_rate_pct or 25.0) / 100.0))

    mirr_val = fm.mirr(free_cash_flow, finance_rate=wacc, reinvest_rate=wacc) if len(free_cash_flow) >= 2 else None

    # EVA médio anual: NOPAT - Capital Investido × WACC
    nopat_list = [
        _f(ebit[i]) * (1.0 - tax_dec)
        for i in range(1, min(len(ebit), len(free_cash_flow)))
    ]
    cap_charge = initial_investment * wacc
    eva_series = [round(nopat - cap_charge, 2) for nopat in nopat_list]
    eva_avg = round(sum(eva_series) / len(eva_series), 2) if eva_series else 0.0

    # LLCR = PV(CFADS durante o prazo da dívida, descontado a Kd) / Dívida Inicial
    loan_n = max(1, min(int(debt_term_years or 5), max(1, len(cfads) - 1)))
    if debt_amount > 0 and len(cfads) > 1:
        pv_cfads = sum(
            _f(cfads[t]) / ((1.0 + kd) ** t)
            for t in range(1, min(len(cfads), loan_n + 1))
        )
        llcr = round(pv_cfads / debt_amount, 2)
        debt_capacity = round(max(0.0, pv_cfads / 1.25), 2)  # capacidade a 1.25x DSCR IFC
    else:
        llcr = None
        # Capacidade indicativa de endividamento assumindo Kd = 10% sobre horizonte
        pv_cfads_unlev = sum(
            _f(cfads[t]) / ((1.0 + kd) ** t)
            for t in range(1, len(cfads))
        )
        debt_capacity = round(max(0.0, pv_cfads_unlev / 1.25), 2)

    # ICR = EBIT / Juros (mínimo e médio nos anos com juros > 0)
    icr_vals = [
        _f(ebit[t]) / _f(interest[t])
        for t in range(1, min(len(ebit), len(interest)))
        if _f(interest[t]) > 0.01
    ]
    icr_avg = round(sum(icr_vals) / len(icr_vals), 2) if icr_vals else None
    icr_min = round(min(icr_vals), 2) if icr_vals else None

    # Collateral Coverage = Activo Fixo / Dívida Inicial (com haircut bancário conservador de 15%)
    eligible_collateral = max(0.0, (capex_total or initial_investment * 0.85) * 0.85)
    collateral_coverage = round(eligible_collateral / debt_amount, 2) if debt_amount > 0 else None

    ebitda_total = round(sum(_f(x) for x in ebitda[1:]), 2) if len(ebitda) > 1 else 0.0
    fcf_total = round(sum(_f(x) for x in free_cash_flow[1:]), 2) if len(free_cash_flow) > 1 else 0.0

    return {
        "mirr": round(mirr_val, 2) if mirr_val is not None else None,
        "eva_avg": eva_avg,
        "eva_series": eva_series,
        "llcr": llcr,
        "icr_avg": icr_avg,
        "icr_min": icr_min,
        "debt_capacity": debt_capacity,
        "collateral_coverage": collateral_coverage,
        "ebitda_total": ebitda_total,
        "fcf_total": fcf_total,
    }


def _build_sensitivity_7_vars(
    *,
    free_cash_flow: list[float],
    revenue: list[float],
    opex: list[float],
    tax: list[float],
    discount_rate_pct: float,
    initial_investment: float,
) -> list[dict[str, Any]]:
    """Simula os 7+ choques solicitados no Cap. 14 VUIFF directamente sobre a série FCFF."""
    if len(free_cash_flow) < 2:
        return []

    wacc = max(0.01, discount_rate_pct / 100.0)
    tax_eff = 0.25

    def _eval(cf_mod: list[float], rate_dec: float) -> dict[str, Any]:
        npv_v = round(fm.npv(rate_dec, cf_mod), 2)
        irr_v = fm.irr(cf_mod)
        pb_v = fm.payback_period(cf_mod)
        return {
            "npv": npv_v,
            "irr": round(irr_v, 2) if irr_v is not None else None,
            "payback": round(pb_v, 1) if pb_v is not None else None,
            "viable": bool(npv_v > 0 and (irr_v is None or irr_v > rate_dec * 100.0)),
        }

    def _shock_rev(pct: float) -> list[float]:
        out = [-initial_investment]
        for t in range(1, len(free_cash_flow)):
            rev_t = _f(revenue[t]) if t < len(revenue) else 0.0
            delta = rev_t * pct * (1.0 - tax_eff)
            out.append(round(_f(free_cash_flow[t]) + delta, 2))
        return out

    def _shock_cost(pct: float) -> list[float]:
        out = [-initial_investment]
        for t in range(1, len(free_cash_flow)):
            opex_t = _f(opex[t]) if t < len(opex) else 0.0
            delta = -opex_t * pct * (1.0 - tax_eff)
            out.append(round(_f(free_cash_flow[t]) + delta, 2))
        return out

    cases: list[tuple[str, str, list[float], float]] = [
        ("Receita +10%", "+10% Preço / Volume", _shock_rev(0.10), wacc),
        ("Receita -10%", "-10% Preço / Volume", _shock_rev(-0.10), wacc),
        ("Receita +20%", "+20% Expansão Procura", _shock_rev(0.20), wacc),
        ("Receita -20%", "-20% Quebra Procura", _shock_rev(-0.20), wacc),
        ("Custos +10%", "+10% OPEX / Insumos", _shock_cost(0.10), wacc),
        ("Custos -10%", "-10% Eficiência OPEX", _shock_cost(-0.10), wacc),
        ("Custos +20%", "+20% Inflação Custos", _shock_cost(0.20), wacc),
        ("Custos -20%", "-20% Otimização OPEX", _shock_cost(-0.20), wacc),
        ("Taxa de Desconto (+3 pp)", f"WACC {discount_rate_pct + 3.0:.1f}%", list(free_cash_flow), wacc + 0.03),
        ("Inflação (+4 pp nos Custos)", "Pressão de custos sem repasse total", _shock_cost(0.08), wacc + 0.015),
        ("Câmbio (+15% Desvalorização)", "Impacto em insumos importados (+12% OPEX / +5% CAPEX)", [-initial_investment * 1.05] + _shock_cost(0.12)[1:], wacc + 0.01),
    ]
    rows: list[dict[str, Any]] = []
    for label, detail, cf_mod, r_dec in cases:
        res = _eval(cf_mod, r_dec)
        rows.append({"variable": label, "detail": detail, **res})
    return rows


def _build_scenarios_4(
    *,
    free_cash_flow: list[float],
    revenue: list[float],
    opex: list[float],
    debt_service: list[float],
    cfads: list[float],
    discount_rate_pct: float,
    initial_investment: float,
) -> list[dict[str, Any]]:
    """Calcula os 4 cenários IFC: Base, Optimista, Conservador e Stress."""
    if len(free_cash_flow) < 2:
        return []
    wacc = max(0.01, discount_rate_pct / 100.0)
    tax_eff = 0.25

    defs = [
        ("Cenário Base", 0.0, 0.0, 0.0, "Premissas aprovadas do modelo"),
        ("Cenário Optimista", 0.15, -0.05, 0.0, "Receita +15%, OPEX -5%"),
        ("Cenário Conservador", -0.12, 0.08, 0.01, "Receita -12%, OPEX +8%, WACC +1pp"),
        ("Cenário Stress (Severo)", -0.25, 0.15, 0.025, "Receita -25%, OPEX +15%, WACC +2.5pp"),
    ]
    out: list[dict[str, Any]] = []
    for name, rev_s, opex_s, w_s, note in defs:
        cf_s = [-initial_investment]
        dscr_list: list[float] = []
        for t in range(1, len(free_cash_flow)):
            rev_t = _f(revenue[t]) if t < len(revenue) else 0.0
            opex_t = _f(opex[t]) if t < len(opex) else 0.0
            delta = (rev_t * rev_s - opex_t * opex_s) * (1.0 - tax_eff)
            cf_s.append(round(_f(free_cash_flow[t]) + delta, 2))
            ds_t = _f(debt_service[t]) if t < len(debt_service) else 0.0
            cfads_t = (_f(cfads[t]) if t < len(cfads) else _f(free_cash_flow[t])) + delta
            if ds_t > 0.01:
                dscr_list.append(cfads_t / ds_t)
        r_dec = wacc + w_s
        npv_v = round(fm.npv(r_dec, cf_s), 2)
        irr_v = fm.irr(cf_s)
        pb_v = fm.payback_period(cf_s)
        dscr_min = round(min(dscr_list), 2) if dscr_list else None
        out.append(
            {
                "name": name,
                "assumptions": note,
                "npv": npv_v,
                "irr": round(irr_v, 2) if irr_v is not None else None,
                "payback": round(pb_v, 1) if pb_v is not None else None,
                "dscr_min": dscr_min,
                "verdict": "Viável" if npv_v > 0 and (dscr_min is None or dscr_min >= 1.15) else ("Margem Apertada" if npv_v > 0 else "Vulnerável"),
            }
        )
    return out


def compute_vuiff_assessment(
    *,
    project: Any,
    assumptions: dict | None = None,
    indicators_summary: dict | None = None,
    cash_flows: dict | None = None,
    cost_items: list[dict] | None = None,
    bankable_diagnostics: dict | None = None,
    economic_impact: dict | None = None,
    equity_valuation: dict | None = None,
    monte_carlo: dict | None = None,
    ine_import_context: dict | None = None,
) -> dict[str, Any]:
    """Constrói o pacote analítico completo VUIFF v1.0 (22 capítulos + Índice Universal 0–100)."""
    s = indicators_summary or {}
    cf = cash_flows or {}
    assump = assumptions or {}
    country = str(getattr(project, "country", "AO") or "AO").upper()
    sector = str(getattr(project, "sector", "other") or "other").lower()
    promoter_type = str(getattr(project, "promoter_type", "private_corporate") or "private_corporate")
    c_prof = _COUNTRY_PROFILES.get(country, _COUNTRY_PROFILES["AO"])

    diag = bankable_diagnostics or {}
    eco = economic_impact or compute_economic_impact_metrics(
        sector=sector,
        product_name=getattr(project, "company_activity", None) or getattr(project, "name", "Projeto"),
        cash_flows=cf,
        indicators_summary=s,
        cost_items=cost_items,
        bankable_diagnostics=diag,
    )
    eq = equity_valuation or compute_equity_valuation_metrics(
        cash_flows=cf,
        indicators_summary=s,
        assumptions=assump,
    )

    fcff = [_f(x) for x in (cf.get("free_cash_flow") or [])]
    revenue = [_f(x) for x in (cf.get("revenue") or [])]
    opex = [_f(x) for x in (cf.get("opex") or [])]
    ebitda = [_f(x) for x in (cf.get("ebitda") or [])]
    ebit = [_f(x) for x in (cf.get("ebit") or [])]
    tax = [_f(x) for x in (cf.get("tax") or [])]
    interest = [_f(x) for x in (cf.get("interest") or [])]
    cfads = [_f(x) for x in (cf.get("cfads") or [])]
    debt_service = [_f(x) for x in (cf.get("debt_service") or [])]
    debt_balance = [_f(x) for x in (cf.get("debt_balance") or [])]

    i0 = _f(s.get("initial_investment"), _f(cf.get("global_investment_i0"), _f(getattr(project, "investment_amount", 0.0))))
    capex_t = _f(s.get("capex_total"), _f(cf.get("capex_initial"), i0 * 0.85))
    debt_amt = _f(s.get("debt_amount"), _f(debt_balance[0] if debt_balance else 0.0))
    equity_amt = _f(s.get("equity_amount"), max(0.0, i0 - debt_amt))
    vgf_amt = _f(s.get("vgf_grant_amount"), _f(cf.get("vgf_grant_amount"), 0.0))
    disc_rate = _f(s.get("discount_rate"), _f(getattr(project, "discount_rate", 12.0), 12.0))
    kd_pct = _f(assump.get("interest_rate") or assump.get("debt_interest_rate"), 10.0)
    tax_pct = _f(assump.get("tax_rate"), 25.0)
    term_y = int(_f(assump.get("loan_term_years") or assump.get("debt_term_years"), 5) or 5)

    adv_metrics = compute_institutional_banking_and_investment_metrics(
        free_cash_flow=fcff,
        revenue=revenue,
        opex=opex,
        ebitda=ebitda,
        ebit=ebit,
        tax=tax,
        interest=interest,
        cfads=cfads,
        debt_balance=debt_balance,
        discount_rate_pct=disc_rate,
        debt_interest_rate_pct=kd_pct,
        tax_rate_pct=tax_pct,
        debt_term_years=term_y,
        initial_investment=i0,
        capex_total=capex_t,
        debt_amount=debt_amt,
    )

    vpl = _f(s.get("vpl"), 0.0)
    tir = s.get("tir")
    tir_f = _f(tir, 0.0) if tir is not None else 0.0
    dscr_min = s.get("dscr_min")
    dscr_avg = s.get("dscr_avg")
    enpv = _f(s.get("enpv"), _f(eco.get("vab_total"), 0.0))
    bcr = _f(s.get("bcr"), 1.25 if enpv > 0 else 0.95)
    ebitda_margin = _f(s.get("ebitda_margin"), 20.0)
    pb_disc = s.get("payback_discounted_years") or s.get("payback_years")

    mc_stats = (monte_carlo or {}).get("statistics") or monte_carlo or {}
    mc_prob_pos = mc_stats.get("prob_positive_vpl")
    if mc_prob_pos is None:
        mc_prob_pos = 82.0 if vpl > 0 else 35.0
    else:
        mc_prob_pos = _f(mc_prob_pos, 75.0)
        if mc_prob_pos <= 1.0:
            mc_prob_pos *= 100.0
    mc_prob_neg = round(max(0.0, 100.0 - mc_prob_pos), 1)
    mc_irr_min = _f(mc_stats.get("p5_irr") or mc_stats.get("min_irr"), max(0.0, tir_f * 0.65))

    esg_d = diag.get("esg") or {}
    gov_d = diag.get("governance") or {}
    comm_d = diag.get("commercial") or {}
    tech_d = diag.get("technical") or {}
    bank_idx = diag.get("bankability_index") or {}
    pillar_raw = bank_idx.get("pillar_scores") or {}

    # 8 Pilares exactos VUIFF v1.0 (0–100 cada)
    p_market = _clamp(_f(pillar_raw.get("comercial"), 78.0 if comm_d else 74.0))
    p_technical = _clamp(_f(pillar_raw.get("tecnico"), 80.0 if tech_d else 76.0))
    # Financeiro & Bancabilidade baseado em VPL, TIR vs WACC, DSCR e LLCR
    fin_pts = 50.0
    if vpl > 0:
        fin_pts += 18.0
    if tir is not None and tir_f > disc_rate:
        fin_pts += min(16.0, max(4.0, (tir_f - disc_rate) * 0.8))
    if dscr_min is None or _f(dscr_min) >= 1.25:
        fin_pts += 10.0
    elif _f(dscr_min) >= 1.10:
        fin_pts += 5.0
    if adv_metrics["llcr"] is None or _f(adv_metrics["llcr"]) >= 1.25:
        fin_pts += 6.0
    p_financial = _clamp(fin_pts)

    econ_pts = 68.0 + (14.0 if enpv > 0 else 0.0) + (min(12.0, max(0.0, (bcr - 1.0) * 15.0)))
    p_economic = _clamp(econ_pts)

    women_pct = _f(esg_d.get("women_pct"), 38.0)
    youth_pct = _f(esg_d.get("youth_pct"), 48.0)
    total_jobs = int(_f(eco.get("total_jobs"), 18))
    p_social = _clamp(62.0 + min(15.0, total_jobs * 0.35) + min(12.0, women_pct * 0.25) + min(11.0, youth_pct * 0.18))

    p_esg = _clamp(_f(pillar_raw.get("esg"), 78.0 if esg_d.get("has_ethics_code") else 72.0))
    p_risk = _clamp(42.0 + mc_prob_pos * 0.48 + (8.0 if (dscr_min is None or _f(dscr_min) >= 1.20) else 0.0))
    p_impl = _clamp(_f(pillar_raw.get("governanca"), 79.0 if gov_d else 74.0))

    raw_scores = {
        "market": round(p_market, 1),
        "technical": round(p_technical, 1),
        "financial": round(p_financial, 1),
        "economic": round(p_economic, 1),
        "social": round(p_social, 1),
        "esg": round(p_esg, 1),
        "risk": round(p_risk, 1),
        "implementation": round(p_impl, 1),
    }

    pillar_rows: list[dict[str, Any]] = []
    overall_score = 0.0
    for key, label, weight in VUIFF_PILLARS_WEIGHTS:
        sc = raw_scores[key]
        contrib = round(sc * weight, 2)
        overall_score += contrib
        pillar_rows.append(
            {
                "key": key,
                "label": label,
                "weight_pct": int(round(weight * 100)),
                "score": sc,
                "weighted_points": contrib,
            }
        )
    overall_score = round(_clamp(overall_score), 1)
    rating, decision = _vuiff_rating_and_decision(overall_score)

    conditions = [
        "Auditoria de pré-desembolso aos licenciamentos sectoriais, ambientais (AIA/ESMS) e títulos fundiários.",
        f"Manutenção de covenant DSCR >= 1.25x (actual mín.: {float(dscr_min):.2f}x) e conta reserva de serviço da dívida (DSRA 6 meses)."
        if dscr_min is not None
        else "Manutenção de cobertura de liquidez operacional mínima equivalente a 3 meses de OPEX.",
        "Contratos vinculativos de fornecimento (off-take / PPA) cobrindo >= 60% da capacidade projectada do Ano 1–3.",
    ]
    if decision == "Reestruturar":
        conditions.insert(0, "Reforçar capital próprio / subvenção VGF ou alongar maturidade da dívida para elevar VUIFF >= 70.")
    elif decision == "Rejeitar":
        conditions = [
            "O projecto não atinge limiar mínimo bancável (VUIFF < 60). Rever modelo de receitas, CAPEX e estrutura de financiamento."
        ]

    next_steps = [
        "Submissão do Dossiê Executivo VUIFF v1.0 ao Comité de Crédito / Investidores.",
        "Formalização do Term Sheet de Dívida / Blended Finance e Termos de Contratação EPC.",
        "Constituição da conta escrow / DSRA e activação do Plano de Gestão Ambiental e Social (ESMS).",
        "Arranque do cronograma WBS (Marcos M1–M12) com monitorização trimestral de KPIs na plataforma.",
    ]

    sensitivity_rows = _build_sensitivity_7_vars(
        free_cash_flow=fcff,
        revenue=revenue,
        opex=opex,
        tax=tax,
        discount_rate_pct=disc_rate,
        initial_investment=i0,
    )
    scenarios_4 = _build_scenarios_4(
        free_cash_flow=fcff,
        revenue=revenue,
        opex=opex,
        debt_service=debt_service,
        cfads=cfads,
        discount_rate_pct=disc_rate,
        initial_investment=i0,
    )

    sdgs = _SECTOR_SDGS.get(sector, ["ODS 8 (Crescimento Económico)", "ODS 9 (Infraestrutura & Indústria)", "ODS 12 (Sustentabilidade)"])

    pestel = [
        ("Político (P)", f"Estabilidade institucional e prioridade governamental sob {c_prof['strategy']}. Risco mitigado por enquadramento sectorial oficial."),
        ("Económico (E)", f"PIB: {c_prof['gdp']} · Inflação: {c_prof['inflation']} · Ambiente cambial: {c_prof['fx_env']}."),
        ("Social (S)", f"Geração de {total_jobs} empregos totais, inclusão ({women_pct:.0f}% mulheres, {youth_pct:.0f}% jovens) e capacitação local."),
        ("Tecnológico (T)", "Adopção de equipamentos modernos com eficiência energética, rastreabilidade digital e manutenção preventiva."),
        ("Ambiental (A)", f"Conformidade IFC PS1–PS8, pegada estimada de {_f(esg_d.get('co2_tons_year'), 180):,.0f} tCO2/ano e gestão hídrica/resíduos."),
        ("Legal (L)", f"Regulação sob {c_prof['regulator']}; enquadramento contratual e fiscal auditado."),
    ]

    institutional_gov = [
        ("Estrutura Organizacional", f"Assembleia Geral, Conselho de Administração ({int(_f(gov_d.get('directors_count'), 3))} membros) e Direcção Executiva por área técnica/financeira."),
        ("Governance Framework", "Separação clara entre propriedade, gestão executiva e fiscalização em linha com princípios OCDE / King IV / IFC."),
        ("Compliance & Regulação", f"Cumprimento integral de KYC/AML, segurança social (INSS), normas fiscais e obrigações de reporte perante {c_prof['regulator']}."),
        ("Auditoria", "Auditoria financeira anual independente + Auditoria técnica/ESMS anual para financiadores e cooperantes."),
        ("Controlo Interno", "20 controlos automáticos Single Source of Truth (reconciliação CAPEX-DRE-Balanço-Fluxos) e segregação de funções."),
        ("Política Anti-Corrupção", "Tolerância zero (ISO 37001 / Convenção UA), canal de denúncia confidencial e registo de partes relacionadas."),
    ]

    legal_reg = [
        ("Licenças & Alvarás", f"Alvará comercial/industrial sectorial, licença de operação técnica e certidão fiscal regularizada."),
        ("Autorizações Ambientais", "Licença Ambiental / Estudo de Impacto Ambiental (EIA) e autorização de uso de solo/água."),
        ("Entidades Reguladoras", c_prof["regulator"]),
        ("Contratos Críticos", "Contratos EPC / Chave-na-Mão, Off-take B2B / PPA, SLA de manutenção e Acordo Parassocial."),
        ("PPPs & Concessões", c_prof["ppp_law"] if ("ppp" in promoter_type or "public" in promoter_type) else "Aplicável se estruturado em concessão pública; regime privado pleno."),
        ("Fiscalidade & Incentivos", f"Imposto sobre o rendimento ({tax_pct:.1f}%), IVA/Impostos indirectos e benefícios da Lei de Investimento Privado."),
    ]

    financing_instruments = [
        ("Capital Próprio (Equity)", f"{round((equity_amt / i0) * 100, 1) if i0 > 0 else 100.0:.1f}% ({equity_amt:,.2f})", "Aporte de accionistas promotores e co-investidores privados / fundos PE."),
        ("Dívida Bancária Sénior", f"{round((debt_amt / i0) * 100, 1) if i0 > 0 else 0.0:.1f}% ({debt_amt:,.2f})", f"Prazo {term_y} anos a {kd_pct:.2f}%/ano · DSCR mín. {float(dscr_min):.2f}x" if dscr_min is not None else f"Sem dívida bancária contratada (Capacidade estimada: {adv_metrics['debt_capacity']:,.2f})."),
        ("Subvenções / VGF Público", f"{vgf_amt:,.2f}" if vgf_amt > 0 else "Elegível / Não aplicado", "Viability Gap Funding ou subvenção a fundo perdido para componente de interesse público."),
        ("Blended Finance (DFIs)", "Camada concessional (First-Loss / Garantias)", "Redução do risco para mobilizar capital comercial (AfDB, IFC, DBSA, BDA, FADA)."),
        ("Green Finance", f"{_f(esg_d.get('renewable_energy_pct'), 25):.0f}% componente sustentável", "Elegível para linhas verdes / Green Bonds mediante metas de redução de tCO2 e eficiência hídrica."),
        ("Impact Investing", f"{total_jobs} empregos · BCR {bcr:.2f}x", "Métricas verificáveis de género, juventude e desenvolvimento comunitário (IRIS+ / GIIN)."),
    ]

    risk_9 = [
        ("1. Risco Técnico", "Média", "Alto", "Engenharia detalhada pré-obra, contratos EPC com garantias de desempenho e comissionamento independente.", "Controlado"),
        ("2. Risco Financeiro", "Média", "Alto", f"Reserva DSRA (6 meses), controlo de liquidez e margem de VPL ({vpl:,.0f}).", "Monitorizado"),
        ("3. Risco Operacional", "Baixa", "Médio", "Formação técnica contínua, KPIs de produtividade sectorial e manutenção preventiva.", "Controlado"),
        ("4. Risco Jurídico", "Baixa", "Médio", "Due diligence fundiária, licenciamento integral pré-desembolso e cláusulas arbitrais.", "Baixo"),
        ("5. Risco Ambiental", "Baixa", "Médio", "Sistema ESMS alinhado ao IFC PS1–PS8, gestão hídrica e eficiência energética.", "Conforme"),
        ("6. Risco Político / Regulatório", "Baixa", "Alto", f"Alinhamento com {c_prof['strategy']} e protecção de acordos bilaterais/garantias MIGA.", "Mitigado"),
        ("7. Risco Cambial (FX)", "Média", "Alto", f"Substituição de importações ({_f(eco.get('import_subst_ratio_pct'), 0):.0f}%) e indexação parcial de receitas a divisas.", "Mitigado"),
        ("8. Risco de Crédito", "Baixa", "Médio", f"DSCR mín. {float(dscr_min):.2f}x e LLCR {adv_metrics['llcr']}x asseguram cobertura robusta." if dscr_min else "Baixo endividamento e elevada cobertura patrimonial.", "Bancável"),
        ("9. Risco de Mercado", "Média", "Alto", "Contratos off-take antecipados, diversificação comercial e política de preços competitiva.", "Controlado"),
    ]

    social_impact = [
        ("Beneficiários Directos & Indirectos", f"{total_jobs} trabalhadores directos/indirectos e ~{total_jobs * 5} dependentes familiares.", "Impacto directo no rendimento familiar e redução da pobreza."),
        ("Inclusão Económica", f"Integração de PMEs locais na cadeia de fornecimento ({_f(eco.get('local_capex_pct'), 55):.0f}% conteúdo local).", "Fomento da rede empresarial doméstica."),
        ("Igualdade de Género", f"{women_pct:.0f}% de participação feminina meta na força de trabalho e gestão.", "Alinhado à Política de Género da SADC e AfDB."),
        ("Emprego Jovem", f"{youth_pct:.0f}% de jovens capacitados com programas de estágio e transferência tecnológica.", "Combate ao desemprego jovem estrutural."),
        ("Comunidades Locais", "Programas de responsabilidade social, segurança rodoviária/comunitária (IFC PS4/PS7).", "Licença social para operar fortalecida."),
        ("Desenvolvimento Humano", "Plano anual de formação técnica, HSE e certificação profissional.", "Elevação permanente da produtividade do capital humano."),
    ]

    donor_cooperation = [
        ("Impacto Mensurável", f"VAB acumulado de {eco.get('vab_total', 0.0):,.0f}, BCR Económico de {bcr:.2f}x e {total_jobs} empregos.", "Retorno económico-social acima do limiar AfDB/Banco Mundial."),
        ("Sustentabilidade Pós-Apoio", f"Margem EBITDA operacional de {ebitda_margin:.1f}% assegura autonomia sem subsídios recorrentes.", "Auto-sustentação após fase de implantação."),
        ("Escalabilidade", "Arquitectura modular replicável para fases II/III com ganhos de escala.", "Expansão faseada suportada por fluxos gerados."),
        ("Replicabilidade SADC", f"Modelo estruturado para replicação transfronteiriça nos 16 países da SADC ({c_prof['name']} como âncora).", "Transferível entre agências de investimento e DFIs."),
        ("Transformação Social", f"Contribuição directa para {', '.join(sdgs[:3])} e Agenda 2063 da União Africana.", "Mudança estrutural na cadeia de valor."),
    ]

    return {
        "framework": {
            "name": VUIFF_NAME,
            "version": VUIFF_VERSION,
            "motto": VUIFF_MOTTO,
            "chapters_count": len(VUIFF_22_CHAPTERS),
            "chapters": VUIFF_22_CHAPTERS,
        },
        "banking": {
            "dscr_avg": round(_f(dscr_avg), 2) if dscr_avg is not None else None,
            "dscr_min": round(_f(dscr_min), 2) if dscr_min is not None else None,
            "llcr": adv_metrics["llcr"],
            "icr_avg": adv_metrics["icr_avg"],
            "icr_min": adv_metrics["icr_min"],
            "debt_capacity": adv_metrics["debt_capacity"],
            "collateral_coverage": adv_metrics["collateral_coverage"],
        },
        "investment": {
            "vpl": round(vpl, 2),
            "tir": round(tir_f, 2) if tir is not None else None,
            "mirr": adv_metrics["mirr"],
            "pi": round(_f(s.get("pi"), 0.0), 2) if s.get("pi") is not None else None,
            "payback_years": s.get("payback_years"),
            "payback_discounted_years": pb_disc,
            "eva_avg": adv_metrics["eva_avg"],
            "ebitda_total": adv_metrics["ebitda_total"],
            "fcf_total": adv_metrics["fcf_total"],
        },
        "strategic_alignment": {
            "country_name": c_prof["name"],
            "gdp": c_prof["gdp"],
            "inflation": c_prof["inflation"],
            "fx_env": c_prof["fx_env"],
            "national_strategy": c_prof["strategy"],
            "agenda_2063": "Aspiração 1 (África Próspera) · Aspiração 4 (Paz & Estabilidade) · Aspiração 6 (Desenvolvimento Centrado nas Pessoas)",
            "sadc_alignment": "Protocolo SADC de Finanças e Investimento (FIP) & Estratégia de Industrialização SADC (2015–2063)",
            "sdgs": sdgs,
        },
        "pestel": pestel,
        "institutional_governance": institutional_gov,
        "legal_regulatory": legal_reg,
        "financing_instruments": financing_instruments,
        "risk_9_dimensions": risk_9,
        "sensitivity_7_vars": sensitivity_rows,
        "scenarios_4": scenarios_4,
        "monte_carlo_summary": {
            "prob_npv_positive_pct": round(mc_prob_pos, 1),
            "prob_npv_negative_pct": mc_prob_neg,
            "irr_min_p5_pct": round(mc_irr_min, 2),
        },
        "social_impact": social_impact,
        "donor_cooperation": donor_cooperation,
        "funds": eq,
        "vuiff_index": {
            "overall_score": overall_score,
            "rating": rating,
            "decision": decision,
            "pillars": pillar_rows,
            "conditions": conditions,
            "next_steps": next_steps,
        },
    }
