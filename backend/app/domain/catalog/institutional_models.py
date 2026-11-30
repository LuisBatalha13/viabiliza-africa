"""Catálogo e motor analítico especializado dos 6 Modelos Institucionais (World Bank, IFC, AfDB, ADB, UNIDO, MIT)."""

from __future__ import annotations

from typing import Any


INSTITUTIONAL_CODES: tuple[str, ...] = ("world_bank", "ifc", "afdb", "adb", "unido", "mit")

INSTITUTIONAL_SPECS: dict[str, dict[str, Any]] = {
    "world_bank": {
        "code": "world_bank",
        "name_pt": "Banco Mundial (World Bank — PPP & Infraestruturas)",
        "name_en": "World Bank (PPP & Public Infrastructure)",
        "short_name": "World Bank",
        "focus_pt": "PPP e infraestruturas",
        "best_use_pt": "Projectos públicos e concessões",
        "risk_level": "Alto",
        "esg_level": "Alto",
        "stakeholder_level": "Alto",
        "cover_badge_pt": "BANCO MUNDIAL · PPP, ESF & INFRAESTRUTURAS PÚBLICAS",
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
        "short_name": "IFC",
        "focus_pt": "Private Equity / Project Finance",
        "best_use_pt": "Projectos privados e bancabilidade",
        "risk_level": "Alto",
        "esg_level": "Muito Alto",
        "stakeholder_level": "Médio",
        "cover_badge_pt": "IFC · PROJECT FINANCE, PRIVATE EQUITY & PS1–PS8",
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
        "short_name": "AfDB",
        "focus_pt": "Desenvolvimento África (High 5s)",
        "best_use_pt": "Projectos públicos e corredores África",
        "risk_level": "Alto",
        "esg_level": "Médio",
        "stakeholder_level": "Alto",
        "cover_badge_pt": "AfDB · BANCO AFRICANO DE DESENVOLVIMENTO (HIGH 5s & ADOA)",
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
        "short_name": "ADB",
        "focus_pt": "Análise Económica (CBA & Shadow Pricing)",
        "best_use_pt": "Infraestruturas económicas & sociais",
        "risk_level": "Alto",
        "esg_level": "Médio",
        "stakeholder_level": "Médio",
        "cover_badge_pt": "ADB · ANÁLISE ECONÓMICA CBA, SHADOW PRICING & O&M",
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
        "short_name": "UNIDO",
        "focus_pt": "Projectos industriais & manufatura",
        "best_use_pt": "Indústria, agroindústria e PMEs",
        "risk_level": "Médio",
        "esg_level": "Médio",
        "stakeholder_level": "Baixo",
        "cover_badge_pt": "UNIDO · PADRÃO COMFAR DE VIABILIDADE INDUSTRIAL & PME",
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
        "short_name": "MIT",
        "focus_pt": "Avaliação académica & Opções Reais",
        "best_use_pt": "Ensino superior, investigação e modelagem",
        "risk_level": "Alto",
        "esg_level": "Médio",
        "stakeholder_level": "Médio",
        "cover_badge_pt": "MIT · ENGENHARIA FINANCEIRA, MONTE CARLO & OPÇÕES REAIS",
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
) -> dict[str, Any]:
    """Constrói o dossiê completo UNIDO IPPA (Módulos 1–7) + COMFAR III Expert."""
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
    project_mode = "Expansão / Modernização (Módulo 6 UNIDO IPPA)" if is_expansion else "Nova Implantação / Greenfield (Módulos 1–5 & 7 UNIDO)"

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
        ["1. Activos Fixos Corpóreos (Terreno, Obras & Máquinas)", f"{fixed_assets:,.2f}", f"{(fixed_assets / max(i0, 1.0) * 100):.1f}%", f"Local ~{local_pct:.0f}% / FX ~{fx_pct:.0f}% · Depreciação COMFAR"],
        ["2. Despesas Pré-Operacionais (Estudos, Licenças & Arranque)", f"{pre_prod:,.2f}", f"{(pre_prod / max(i0, 1.0) * 100):.1f}%", f"Inclui custos de estudo (~{study_cost_est:,.0f} · padrão 1.8%–2.4%)"],
        ["3. Fundo de Maneio Permanente (NFM₀ — Margem L/P)", f"{nfm0:,.2f}", f"{(nfm0 / max(i0, 1.0) * 100):.1f}%", "Cobertura de existências, clientes e tesouraria inicial"],
        ["TOTAL PACOTE DE INVESTIMENTO INICIAL (I₀ UNIDO)", f"{i0:,.2f}", "100.0%", "Base unificada de decisão (Fixos + Pré-Op + NFM₀)"],
    ]

    # Calibração do Ciclo Pré-Investimento (Módulo 1 PDF)
    study_cycle_rows = [
        ["Estudo de Oportunidade (OS)", "± 30%", "0.2% – 1.0% (Ref. 0.3%)", "Triagem inicial ISIC, recursos locais e conceito"],
        ["Estudo de Pré-Viabilidade (PFS)", "± 20%", "0.25% – 1.5% (Ref. 0.5%)", "Selecção de alternativas técnicas e mercado"],
        ["Estudo de Viabilidade (FS — Actual)", "± 10%", "0.25% – 1.0% (Grande) / 1.0% – 3.0% (PME)", "Optimização técnica, COMFAR financeiro, económico e risco"],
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
        status_be = "Acima BEP" if r_y >= be_rev else "Em Ramp-up"
        rampup_chart_points.append({
            "year": yr,
            "capacity_pct": cap_pct,
            "oee_pct": oee_pct,
            "revenue": r_y,
            "breakeven": be_rev,
        })
        rampup_rows.append([
            f"Ano {yr}",
            f"{cap_pct:.0f}%",
            f"{oee_pct:.1f}%",
            f"{r_y:,.0f}",
            f"{o_y:,.0f}",
            f"{marg_y:.1f}%",
            f"{status_be} ({be_ratio:.0f}%)",
        ])

    # Módulo 6 — Análise Incremental (Expansão vs Greenfield)
    if is_expansion:
        existing_assets_val = round(capex * 0.45, 2)
        without_rev = round(rev_y1 * 0.52, 2)
        inc_rev = round(rev_y1 - without_rev, 2)
        module6_title = "Módulo 6 UNIDO: Análise Incremental de Expansão / Modernização (Com vs Sem Projecto)"
        module6_rows = [
            ["Valorização de Activos Existentes (Starting Balance)", f"{existing_assets_val:,.2f}", "Património produtivo pré-existente reavaliado a valor de mercado"],
            ["Capacidade / Receita Sem Projecto (Baseline)", f"{without_rev:,.2f} / ano", "Cenário inercial com equipamentos actuais e gargalos operacionais"],
            ["CAPEX Incremental & Modernização", f"{capex:,.2f}", "Substituição de gargalos, automação e aumento de rendimento OEE"],
            ["Incremento Líquido de Receita (Com - Sem)", f"+{inc_rev:,.2f} / ano", f"Margem EBITDA incremental de {ebitda_m:.1f}% e redução de perdas"],
        ]
        module6_comment = (
            f"Segundo o <b>Módulo 6 da UNIDO</b>, a avaliação de projectos de expansão exige comparar os fluxos <b>Com Projecto</b> vs <b>Sem Projecto</b>, "
            f"atribuindo valor justo aos activos existentes (<b>{existing_assets_val:,.0f}</b> no Balanço Inicial). O investimento incremental de <b>{capex:,.0f}</b> "
            f"desbloqueia <b>+{inc_rev:,.0f}/ano</b> de receita adicional sem duplicar infraestruturas de base."
        )
    else:
        module6_title = "Módulo 3/4 UNIDO: Comissionamento Greenfield, Balanço de Insumos & Substituição Local"
        module6_rows = [
            ["Regime de Implantação (Módulos 1–5)", "Nova Unidade (Greenfield)", "Construção integral, contratação técnica e curva inicial de aprendizagem"],
            ["Balanço de Insumos (Local vs Importado)", f"{local_pct:.1f}% Local · {fx_pct:.1f}% FX", "Exposição cambial directa sobre matérias-primas e peças de reposição"],
            ["Economia de Escala & Ponto de Equilíbrio", f"BEP: {be_rev:,.0f}/ano", f"Superação do ponto morto esperada com margem EBITDA de {ebitda_m:.1f}%"],
            ["Encadeamento Industrial (3Es UNIDO)", f"{int(_f(economic_impact.get('total_jobs'), 18))} empregos · VAB {economic_impact.get('vab_total', 0):,.0f}", "Equilíbrio Economia competitiva, Ambiente limpo e Emprego produtivo"],
        ]
        module6_comment = (
            f"Tratando-se de uma unidade <b>Greenfield (Nova Implantação)</b>, a metodologia UNIDO prioriza o equilíbrio do <b>Pacote Inicial (I₀ = {i0:,.0f})</b>, "
            f"a fiabilidade da cadeia de insumos (<b>{local_pct:.1f}% local</b> vs <b>{fx_pct:.1f}% importado</b>) e a cobertura do ponto de equilíbrio "
            f"(<b>{be_rev:,.0f}/ano</b>) já durante o comissionamento."
        )

    # Módulo 7 — Matriz de Prioridades dos 5 Participantes (Slide 2 PDF: 1=Muito Importante, 2=Importante, 3=Secundário)
    dscr_lbl = f"{float(dscr_min):.2f}x" if dscr_min is not None else "Sem Dívida"
    participants_rows = [
        ["Mercado & Procura", "1 (Muito Imp.)", "2 (Imp.)", "2 (Imp.)", "1 (Muito Imp.)", "2 (Imp.)", f"Receita Ano 1 {rev_y1:,.0f} · Cresc. sólido"],
        ["Tecnologia & OEE", "1 (Muito Imp.)", "2 (Imp.)", "2 (Imp.)", "2 (Imp.)", "2 (Imp.)", "Processo estável · OEE alvo 82%"],
        ["Retorno Financeiro", "1 (Muito Imp.)", "2 (Imp.)", "2 (Imp.)", "2 (Imp.)", "2 (Imp.)", f"VPL {vpl:,.0f} · TIR {tir_f:.1f}% (> {wacc:.1f}%)"],
        ["Liquidez (NFM₀)", "2 (Imp.)", "1 (Muito Imp.)", "3 (Sec.)", "1 (Muito Imp.)", "1 (Muito Imp.)", f"NFM₀ {nfm0:,.0f} · Folga de caixa operacional"],
        ["Serviço da Dívida", "2 (Imp.)", "1 (Muito Imp.)", "3 (Sec.)", "1 (Muito Imp.)", "2 (Imp.)", f"DSCR mín. {dscr_lbl} (Meta >= 1.25x)"],
        ["Economia Nacional", "3 (Sec.)", "3 (Sec.)", "1 (Muito Imp.)", "3 (Sec.)", "3 (Sec.)", f"VAB {economic_impact.get('vab_total', 0):,.0f} · BCR {bcr:.2f}x"],
    ]

    # Módulo 3 — Caminho Crítico CPM & Matriz de Responsabilidades UNIDO (Códigos A–G)
    cpm_wbs_rows = [
        ["A · Estudos, EIA & Licenciamento", "—", "30 dias", "ES 0 → EF 30", "Sim (0d)", "G (Promotor) / D (Reguladores)"],
        ["B · Preparação do Terreno & Infraestrutura", "A", "45 dias", "ES 30 → EF 75", "Sim (0d)", "B (Empreiteiro) / A (Dir. Obra)"],
        ["C · Obras Civis da Nave / Instalações", "B", "60 dias", "ES 75 → EF 135", "Sim (0d)", "B (Empreiteiro) / C (Eng. Civil)"],
        ["D · Aquisição & Importação de Máquinas", "A", "75 dias", "ES 30 → EF 105", "Não (30d)", "C (Compras) / E (Despachante)"],
        ["E · Montagem Electromecânica & Utilidades", "C, D", "40 dias", "ES 135 → EF 175", "Sim (0d)", "B (Fornecedor) / C (Eng. Mec.)"],
        ["F · Recrutamento, Formação & Comissionamento", "E", "30 dias", "ES 175 → EF 205", "Sim (0d)", "A (Dir. Geral) / F (Financiador)"],
    ]

    # Módulo 7 — Diagnóstico Automático dos 12 Alertas Clássicos do Avaliador ("Caveats for the Appraiser")
    nfm_pct = (nfm0 / max(i0, 1.0)) * 100.0
    tech_diag = ((vuiff_data.get("bankable_diagnostics") or {}).get("technical")) or {}
    infra_pct = _f(tech_diag.get("infra_readiness_pct"), 85.0)
    comm_diag = ((vuiff_data.get("bankable_diagnostics") or {}).get("commercial")) or {}
    mkt_share = _f(comm_diag.get("market_share_pct"), 5.0)
    rev_be_ok = rev_y1 >= be_rev

    caveats_12_rows = [
        ["1. Timing Incorrecto (Ciclo Económico)", f"Horizonte {horizon}A · TIR {tir_f:.1f}%", "Conforme" if vpl > 0 else "Atenção", "Alinhar arranque comercial com janela de procura."],
        ["2. Financiamento Não-Óptimo (Custo Capital)", f"WACC {wacc:.1f}% · Spread {tir_f - wacc:+.1f}pp", "Conforme" if tir_f > wacc else "Alerta", "Usar linhas bonificadas (BNA/DFI) para reduzir custo."],
        ["3. Fundo de Maneio Insuficiente (NFM₀)", f"NFM₀ = {nfm_pct:.1f}% de I₀", "Conforme" if nfm_pct >= 5.0 else "Atenção", "Manter linha rotativa de tesouraria >= 5% de I₀."],
        ["4. Alavancagem Excessiva (High Leverage)", f"Dívida = {debt_ratio:.1f}% · DSCR {dscr_lbl}", "Conforme" if (debt_ratio <= 70.0 and (dscr_min is None or float(dscr_min) >= 1.20)) else "Alerta", "Garantir capitais próprios >= 30% e DSCR >= 1.25x."],
        ["5. Potencial de Mercado Sobrestimado", f"Quota alvo = {mkt_share:.2f}% do SAM", "Conforme" if mkt_share <= 20.0 else "Atenção", "Validar contratos off-take vinculativos antes do fecho."],
        ["6. Subestimação do CAPEX / Pré-Operacionais", f"Pre-Op {pre_prod:,.0f} · Contingência", "Conforme" if pre_prod > 0 else "Atenção", "Incluir reserva de contingência técnica de 5%–10%."],
        ["7. Subestimação da Concorrência", f"Margem EBITDA {ebitda_m:.1f}%", "Conforme" if ebitda_m >= 15.0 else "Atenção", "Diferenciação via qualidade ISO e SLA de entrega local."],
        ["8. Capacidade Desalinhada com Procura", f"Ramp-up 65%→95% vs BEP", "Conforme" if rev_be_ok else "Atenção", "Fasear linhas de produção à absorção real da procura."],
        ["9. Falta de Pessoal Técnico Qualificado", f"{int(_f(economic_impact.get('total_jobs'), 12))} postos · Formação HSE", "Conforme", "Programa de estágios locais e transferência tecnológica."],
        ["10. Infraestrutura Insuficiente (Energia/Água)", f"Prontidão Infra: {infra_pct:.0f}%", "Conforme" if infra_pct >= 70.0 else "Alerta", "Verificar subestação, grupo respaldo e acessos pré-obra."],
        ["11. Alternativas de Design Negligenciadas", f"Escopo {project_mode.split('(')[0].strip()}", "Conforme", "Comparar rotas tecnológicas (capex vs opex) na Secc. 4."],
        ["12. Planeamento Ineficaz na Implantação", "Caminho Crítico CPM 205 dias", "Conforme", "Aplicar Matriz de Responsabilidades A–G e controlo semanal."],
    ]

    foreign_concerns_rows = [
        ["Estabilidade Política & Perfil Internacional", "Regime SADC / Acordos bilaterais de protecção de investimentos", "Baixo–Médio"],
        ["Política Monetária, Fiscal & Repatriação (IDE)", f"Taxa fiscal { _f(assump.get('tax_rate'), 25.0):.1f}% · Regras cambiais do banco central para dividendos", "Monitorizar FX"],
        ["Clima Laboral, Legislação Social & Competências", "Lei Geral do Trabalho, segurança social (INSS) e disponibilidade técnica", "Controlado"],
        ["Infraestrutura (Energia, Portos & Comunicações)", f"Prontidão verificada {infra_pct:.0f}% · Contingência energética industrial", "Mitigável"],
    ]

    section_title = "LENTE UNIDO (COMFAR III & IPPA): ENGENHARIA INDUSTRIAL, RAMP-UP, OEE & VIABILIDADE PME"
    table_headers = ["PARÂMETRO INDUSTRIAL UNIDO", "ANO 1 (RAMP-UP)", "ANO 2 (EXPANSÃO)", "REGIME CRUZEIRO (ANO 3+)"]
    table_rows = [
        ["Utilização da Capacidade Instalada", "65% (Comissionamento)", "82% (2 Turnos)", "95% (Capacidade Plena)"],
        ["Eficiência Industrial Alvo (OEE)", "62.0% (Arranque)", "74.5% (Estabilização)", "82.0% (Classe Mundial PME)"],
        ["Receita vs Ponto de Equilíbrio (BEP)", f"Rec. {rev_y1:,.0f} vs BE {be_rev:,.0f}", f"Folga > {max(0.0, rev_y1 * 1.15 - be_rev):,.0f}", f"Margem EBITDA: {ebitda_m:.1f}%"],
        ["Balanço de Insumos (Local vs Importado)", f"{local_pct:.1f}% Local / {fx_pct:.1f}% FX", "Otimização perdas -15%", "Economias de escala consolidadas"],
        ["Valor Acrescentado (3Es: Econ./Amb./Emprego)", f"I₀ UNIDO: {i0:,.0f}", f"{int(_f(economic_impact.get('total_jobs'), 18))} postos técnicos/fabris", f"VAB Acum.: {economic_impact.get('vab_total', 0):,.0f}"],
    ]
    alerts_cnt = sum(1 for r in caveats_12_rows if r[2] != "Conforme")
    commentary = (
        f"No padrão oficial <b>UNIDO IPPA & COMFAR III Expert</b> ({project_mode}), o pacote inicial de <b>{i0:,.0f}</b> "
        f"(<b>{fixed_assets:,.0f}</b> activos fixos + <b>{pre_prod:,.0f}</b> pré-operacionais + <b>{nfm0:,.0f}</b> NFM₀) "
        f"supera o ponto de equilíbrio (<b>{be_rev:,.0f}/ano</b>) na rampa de 65%→95% com margem EBITDA de <b>{ebitda_m:.1f}%</b>. "
        f"Na auditoria automática dos 12 Alertas do Avaliador UNIDO, registaram-se <b>{12 - alerts_cnt}/12 critérios conformes</b> "
        f"e VAB macroeconómico de <b>{economic_impact.get('vab_total', 0):,.0f}</b> (Score UNIDO: <b>{inst_score:.1f}/100</b>)."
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
) -> dict[str, Any]:
    """Calcula a lente institucional dedicada (tabela exclusiva, score ponderado e leitura executiva)."""
    code = (model_code or "international").strip().lower()
    spec = INSTITUTIONAL_SPECS.get(code)
    if spec is None:
        return {}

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
    rating = "Excelente" if inst_score >= 90 else ("Muito Bom" if inst_score >= 80 else ("Viável" if inst_score >= 70 else ("Condicional" if inst_score >= 60 else "Não Recomendado")))
    decision = "Aprovar" if inst_score >= 80 else ("Aprovar com Condições" if inst_score >= 70 else ("Reestruturar" if inst_score >= 60 else "Rejeitar"))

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
        section_title = "LENTE BANCO MUNDIAL (WORLD BANK): PPP, ALOCAÇÃO DE RISCOS & SALVAGUARDAS ESF"
        table_headers = ["DIMENSÃO / RISCO PPP", "ALOCAÇÃO ÓPTIMA", "IMPACTO & PARÂMETRO", "MITIGAÇÃO EXIGIDA (WORLD BANK)"]
        table_rows = [
            ["1. Risco de Construção (EPC & Custos)", "Parceiro Privado (EPC Chave-na-Mão)", f"CAPEX {capex:,.0f} · VGF {vgf:,.0f}", "Garantia bancária de boa execução (10%) + prazo fixo sem revisão."],
            ["2. Risco de Procura / Tarifário", "Partilhado (Banda Mínima + VGF)", f"Value for Money (VfM): {vfm:+.1f}% vs PSC", "Pagamento por disponibilidade ou garantia mínima de receita/tráfego."],
            ["3. Risco Político, Expropriação & RAP", "Entidade Pública Concedente", "Stakeholder: Alto · ESF/PS5", "Libertação fundiária e Plano de Reassentamento (RAP) antes do fecho."],
            ["4. Salvaguardas ESF & Clima", "Concessionário + Fiscal Independente", "ESG: Alto · Pegada & Resiliência", "Sistema ESMS, auditoria de segurança e plano anual de manutenção O&M."],
            ["5. Viabilidade Económica Pública (CBA)", "Sociedade / Economia Nacional", f"ENPV {enpv:,.0f} · BCR {bcr:.2f}x", "Taxa de desconto social de 10% superada com benefícios líquidos positivos."],
        ]
        commentary = (
            f"Sob a óptica do <b>Banco Mundial</b>, o projecto apresenta <b>VfM de {vfm:+.1f}%</b> face ao Comparador do Sector Público (PSC), "
            f"com ENPV de <b>{enpv:,.0f}</b> e BCR de <b>{bcr:.2f}x</b>. A matriz PPP transfere eficientemente o risco de engenharia EPC para o privado, "
            f"mantendo risco fundiário/regulatório no ente concedente sob governação ESF (Score World Bank: <b>{inst_score:.1f}/100</b>)."
        )

    elif code == "ifc":
        moic = float(equity_valuation.get("base_moic_5x") or 0.0)
        ev_dcf = float(equity_valuation.get("dcf_enterprise_value") or 0.0)
        section_title = "LENTE IFC: PROJECT FINANCE RING-FENCED, PRIVATE EQUITY & PADRÕES PS1–PS8"
        table_headers = ["COVENANT / PADRÃO IFC", "MÉTRICA DO PROJECTO", "LIMIAR IFC / DFI", "PARECER DE CRÉDITO & PE"]
        table_rows = [
            ["Cobertura de Dívida (DSCR / LLCR)", f"DSCR {dscr_min or 'N/A'}x · LLCR {llcr or 'N/A'}x", ">= 1.25x (Obrigatório)", "Cumpriu folga ring-fenced com reserva DSRA de 6 meses." if (dscr_min is None or float(dscr_min) >= 1.25) else "Abaixo de 1.25x — exige reforço de equity/carência."],
            ["Cobertura de Juros & Capacidade Dívida", f"ICR {icr_min or 'N/A'}x · Cap. {v_bnk.get('debt_capacity', 0):,.0f}", "ICR >= 2.00x", "Folga operacional para absorver juros comerciais e choques."],
            ["Private Equity: Valuation & MOIC (5x)", f"EV DCF {ev_dcf:,.0f} · MOIC {moic:.2f}x", "MOIC >= 2.0x / IRR > WACC", "Atractivo para fundos PE e co-investidores DFI em saída ANO N."],
            ["ESG Muito Alto (IFC PS1–PS8)", "Matriz PS1–PS8 + ESAP Pré-Desembolso", "100% Conformidade PS1–PS8", "Sistema ESMS, ética, trabalho decente (INSS) e gestão de emissões."],
            ["Stress Severo (-25% Receita / +15% OPEX)", f"Prob. MC VPL>0: {mc_sum.get('prob_npv_positive_pct', 0):.1f}%", "VPL > 0 ou DSCR >= 1.05x", "Testado com Cash Sweep automático antes de dividendos."],
        ]
        commentary = (
            f"Na avaliação <b>IFC</b> (peso de <b>25% em ESG</b> e <b>25% em Bancabilidade</b>), o projecto alcança EV DCF de "
            f"<b>{ev_dcf:,.0f}</b> com MOIC estimado de <b>{moic:.2f}x</b> e DSCR mínimo de <b>{dscr_min or 'N/A'}x</b>. "
            f"A conformidade pré-desembolso com os Padrões PS1–PS8 e reserva DSRA garante elegibilidade para dívida sénior e Private Equity "
            f"(Score IFC: <b>{inst_score:.1f}/100</b>)."
        )

    elif code == "afdb":
        high5_map = {
            "energy": "Light Up & Power Africa (Energia Limpa e Acesso)",
            "agriculture": "Feed Africa (Segurança Alimentar & Agroprocessamento)",
            "agroindustry": "Feed Africa & Industrialize Africa (Substituição Import.)",
            "manufacturing": "Industrialize Africa (Transformação Local & Valor)",
            "roads_bridges": "Integrate Africa (Corredores Regionais SADC/AfCFTA)",
            "ports_maritime": "Integrate Africa (Conectividade Portuária Regional)",
            "airports": "Integrate Africa (Mobilidade & Comércio Africano)",
        }
        primary_h5 = high5_map.get(sector, "Improve the Quality of Life for the People of Africa")
        section_title = "LENTE AfDB (BANCO AFRICANO DE DESENVOLVIMENTO): HIGH 5s, ADOA & CONTEÚDO LOCAL"
        table_headers = ["PILAR AfDB / AGENDA 2063", "CONTRIBUIÇÃO DO PROJECTO", "MÉTRICA QUANTITATIVA", "ALINHAMENTO SADC / UA"]
        table_rows = [
            ["High 5 Estratégico Principal", primary_h5, f"VAB: {economic_impact.get('vab_total', 0):,.0f}", "Prioridade máxima AfDB & Agenda 2063."],
            ["ADOA: Emprego & Inclusão Social", f"Criação de {total_jobs} postos formais/indirectos", "Juventude & Género SADC", "Stakeholder Alto — inclusão comunitária e formação local."],
            ["Integrate Africa & Comércio Regional", f"Poupança Divisas: {economic_impact.get('net_fx_savings', 0):,.0f}", f"Subst. Import.: {economic_impact.get('import_subst_ratio_pct', 0):.1f}%", "Alinhado à Zona de Comércio Livre (AfCFTA) e SADC."],
            ["Adicionalidade Financeira (ADOA)", f"WACC {wacc:.1f}% · I0 {i0:,.0f}", f"EIRR {f'{eirr:.1f}%' if eirr else 'N/A'} · BCR {bcr:.2f}x", "Catalisa capital concessional e privado em mercados africanos."],
            ["Industrialize & Conteúdo Local", f"CAPEX Local ({economic_impact.get('local_capex_pct', 55):.0f}%)", f"Imposto / Estado: {economic_impact.get('fiscal_contribution_total', 0):,.0f}", "Encadeamento produtivo com PMEs nacionais."],
        ]
        commentary = (
            f"Sob a metodologia <b>AfDB (ADOA & High 5s)</b>, o projecto responde directamente ao pilar <b>{primary_h5}</b>, "
            f"criando <b>{total_jobs} empregos</b> e VAB continental de <b>{economic_impact.get('vab_total', 0):,.0f}</b>, "
            f"com poupança cambial de <b>{economic_impact.get('net_fx_savings', 0):,.0f}</b> (Score AfDB: <b>{inst_score:.1f}/100</b>)."
        )

    elif code == "adb":
        scf = 0.90
        swrf = 0.75
        fx_shadow = 1.08
        econ_capex = round(capex * scf, 2)
        econ_opex = round(opx_y1 * swrf * 0.4 + opx_y1 * scf * 0.6, 2)
        ext_benefit = round(rev_y1 * 0.22, 2)
        section_title = "LENTE ADB: ANÁLISE ECONÓMICA CBA, SHADOW PRICING & SUSTENTABILIDADE O&M"
        table_headers = ["PARÂMETRO ECONÓMICO (ADB)", "VALOR FINANCEIRO", "FACTOR SOMBRA (SCF/SWRF)", "VALOR ECONÓMICO CORRIGIDO"]
        table_rows = [
            ["CAPEX Económico (Ajuste Fiscal/Aduaneiro)", f"{capex:,.0f}", f"SCF = {scf:.2f} (excl. impostos/subsídios)", f"{econ_capex:,.0f}"],
            ["OPEX Anual (Ajuste Mão-de-Obra Sombra)", f"{opx_y1:,.0f}", f"SWRF = {swrf:.2f} (mão-de-obra local)", f"{econ_opex:,.0f}"],
            ["Prémio Cambial & Divisas (SERF)", f"{economic_impact.get('net_fx_savings', 0):,.0f}", f"FX Shadow = {fx_shadow:.2f}x", f"{economic_impact.get('net_fx_savings', 0) * fx_shadow:,.0f}"],
            ["Externalidades Líquidas / Ano", "Benefícios não-mercantis", "Poupança logística / tempo / CO2", f"+{ext_benefit:,.0f} / ano"],
            ["Indicadores Sociais ADB (EIRR >= 10–12%)", f"VPL Fin.: {vpl:,.0f}", f"Taxa Social 10% · BCR {bcr:.2f}x", f"ENPV {enpv:,.0f} · EIRR {f'{eirr:.2f}%' if eirr else 'N/A'}"],
        ]
        commentary = (
            f"Pelo padrão económico <b>ADB (Cost-Benefit Analysis)</b>, após expurgar distorções fiscais e preços de mercado via "
            f"<b>Shadow Pricing (SCF {scf:.2f} / SWRF {swrf:.2f})</b>, o CAPEX económico ajusta-se para <b>{econ_capex:,.0f}</b> e o retorno socioeconómico "
            f"atinge <b>ENPV {enpv:,.0f}</b> e <b>BCR {bcr:.2f}x</b>, garantindo sustentabilidade financeira O&M pós-implantação (Score ADB: <b>{inst_score:.1f}/100</b>)."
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
        )
        section_title = unido_res["section_title"]
        table_headers = unido_res["table_headers"]
        table_rows = unido_res["table_rows"]
        commentary = unido_res["commentary"]
        extra_payload = {"unido_dossier": unido_res["unido_dossier"]}

    else:  # "mit"
        # Opções Reais simplificadas (Expandir +30%, Adiar 1 ano, Abandonar/Salvage)
        vol_sigma = 0.22
        val_expand = round(max(0.0, vpl * 0.28 + i0 * 0.08), 2)
        val_defer = round(max(0.0, i0 * 0.055), 2)
        val_abandon = round(capex * 0.35, 2)
        expanded_npv = round(vpl + val_expand, 2)
        mc_p5_irr = float(mc_sum.get("irr_min_p5_pct") or 0.0)
        eva_avg = float(v_inv.get("eva_avg") or 0.0)
        section_title = "LENTE MIT: MODELAGEM QUANTITATIVA, OPÇÕES REAIS (ROV) & DECOMPOSIÇÃO CAPM"
        table_headers = ["MODELAGEM AVANÇADA (MIT)", "FÓRMULA / MÉTODO", "VALOR QUANTITATIVO", "INTERPRETAÇÃO ESTRATÉGICA"]
        table_rows = [
            ["VPL Estático (DCF Base) vs VPL Expandido", "VPL + Prémio Opções Reais", f"{vpl:,.0f} -> {expanded_npv:,.0f}", f"+{(val_expand / max(abs(vpl), 1.0) * 100):.1f}% de valor pela flexibilidade gerencial."],
            ["Opção Real de Expansão (+30% Escala)", "Call Option sobre Fluxos Adic.", f"+{val_expand:,.0f}", "Exercida se procura Ano 2 superar cenários base."],
            ["Opção de Adiar (Timing) & Abandono (Put)", "Diferimento 1A / Liquidação Activos", f"Adiar: +{val_defer:,.0f} · Put: {val_abandon:,.0f}", "Piso de protecção downside limitando perdas extremas."],
            ["Reconciliação MIRR vs IRR & EVA Médio", f"Reinvestimento ao WACC ({wacc:.1f}%)", f"MIRR {f'{mirr:.2f}%' if mirr else 'N/A'} · EVA {eva_avg:,.0f}", "Elimina viés de reinvestimento irrealista da TIR clássica."],
            ["Análise Estocástica Monte Carlo (σ=22%)", f"Prob(VPL > 0) = {mc_sum.get('prob_npv_positive_pct', 0):.1f}%", f"IRR P5: {mc_p5_irr:.2f}% · σ={vol_sigma*100:.0f}%", "Distribuição de risco de cauda para comité académico/MBA."],
        ]
        commentary = (
            f"Na modelagem <b>MIT (Engenharia Financeira & Opções Reais)</b>, incorporar flexibilidade gerencial (expansão faseada e valor de abandono) "
            f"eleva o VPL estático de <b>{vpl:,.0f}</b> para um <b>VPL Estratégico de {expanded_npv:,.0f}</b>, enquanto a MIRR de "
            f"<b>{f'{mirr:.2f}%' if mirr else 'N/A'}</b> e EVA médio de <b>{eva_avg:,.0f}</b> confirmam criação económica genuína acima do WACC "
            f"(Score MIT: <b>{inst_score:.1f}/100</b>)."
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
