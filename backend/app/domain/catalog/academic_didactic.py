"""Motor Pedagógico SSoT para o Relatório Académico & Universitário (PDF, DOCX e Slides PPTX)."""

from __future__ import annotations

from typing import Any

from app.application.dto.report_data import ReportDataBundle
from app.domain.catalog.bankable_manual import compute_bankable_diagnostic_metrics
from app.domain.catalog.economic_context import compute_economic_impact_metrics


def _num(val: Any, default: float = 0.0) -> float:
    if val is None:
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _fmt_num(val: float, dec: int = 2) -> str:
    return f"{val:,.{dec}f}"


def build_academic_pedagogical_pack(
    data: ReportDataBundle,
    *,
    include_teacher_guide: bool = True,
) -> dict[str, Any]:
    """Constrói memória de cálculo passo-a-passo, glossário, caso de estudo e gabarito."""
    p = data.project
    cf = data.cash_flows or {}
    s = data.indicators_summary or {}
    assump = data.assumptions or {}
    fx = float(data.exchange_rate or 1.0)
    ccy = data.report_currency or p.currency or "AOA"
    horizon = max(1, int(p.horizon_years or 5))

    def _m(base_val: Any) -> str:
        return f"{_num(base_val) * fx:,.2f} {ccy}"

    def _mc(base_val: Any) -> str:
        v = _num(base_val) * fx
        av = abs(v)
        sign = "-" if v < 0 else ""
        if av >= 1_000_000_000:
            return f"{sign}{av / 1_000_000_000:.2f}B {ccy}"
        if av >= 1_000_000:
            return f"{sign}{av / 1_000_000:.2f}M {ccy}"
        return f"{sign}{av:,.0f} {ccy}"

    capex = _num(cf.get("capex_initial"), _num(data.capex_total, _num(p.investment_amount)))
    nfm0 = _num(cf.get("nfm_initial") if cf.get("nfm_initial") is not None else s.get("nfm_initial"), 0.0)
    i0 = _num(cf.get("global_investment_i0") if cf.get("global_investment_i0") is not None else s.get("initial_investment"), capex + nfm0)
    wacc_pct = _num(s.get("discount_rate") or p.discount_rate or assump.get("discount_rate"), 12.0)
    wacc = max(0.001, wacc_pct / 100.0)
    vpl = _num(s.get("vpl"), 0.0)
    tir = s.get("tir")
    tir_str = f"{float(tir):.2f}%" if tir is not None else "N/A"
    dscr_min = s.get("dscr_min")
    dscr_str = f"{float(dscr_min):.2f}x" if dscr_min is not None else "N/A (0% dívida)"
    payback = (
        s.get("payback_discounted_years")
        if s.get("payback_discounted_years") is not None
        else (s.get("payback_discounted") or s.get("payback_years"))
    )
    pb_str = f"{float(payback):.1f} anos" if payback is not None else f"> {horizon} anos"
    il_val = _num(s.get("pi") or s.get("profitability_index"), (vpl + i0) / i0 if i0 > 0 else 0.0)

    years = cf.get("years") or list(range(horizon + 1))
    fcff_arr = cf.get("free_cash_flow") or cf.get("fcff") or cf.get("fcf") or []
    ebitda_arr = cf.get("ebitda") or []
    rev_arr = cf.get("revenue") or []
    cfads_arr = cf.get("cfads") or []
    ds_arr = cf.get("debt_service") or []
    dscr_arr = cf.get("dscr_annual") or []

    # Tabela didáctica de actualização passo-a-passo do VAL / Payback Descontado
    discounting_schedule: list[dict[str, Any]] = []
    cum_pv = -i0
    discounting_schedule.append(
        {
            "year": 0,
            "fcff": -i0,
            "discount_factor": 1.0,
            "pv": -i0,
            "cum_pv": cum_pv,
            "formula_note": "Investimento Inicial (-I0)",
        }
    )
    for idx, y in enumerate(years):
        yr = int(y)
        if yr <= 0:
            continue
        fcff_t = _num(fcff_arr[idx] if idx < len(fcff_arr) else 0.0)
        df = 1.0 / ((1.0 + wacc) ** yr)
        pv = fcff_t * df
        cum_pv += pv
        discounting_schedule.append(
            {
                "year": yr,
                "fcff": fcff_t,
                "discount_factor": df,
                "pv": pv,
                "cum_pv": cum_pv,
                "formula_note": f"1 / (1 + {wacc:.2f})^{yr} = {df:.4f}",
            }
        )

    recomputed_vpl = cum_pv
    rev_y1 = _num(rev_arr[1] if len(rev_arr) > 1 else assump.get("annual_revenue_year1"), 0.0)
    ebitda_y1 = _num(ebitda_arr[1] if len(ebitda_arr) > 1 else 0.0)
    cfads_y1 = _num(cfads_arr[1] if len(cfads_arr) > 1 else ebitda_y1)
    ds_y1 = _num(ds_arr[1] if len(ds_arr) > 1 else 0.0)

    diag = data.bankable_diagnostics or compute_bankable_diagnostic_metrics(
        sector=p.sector,
        dossier=getattr(p, "bankable_dossier", None),
        cash_flows=cf,
        indicators_summary=s,
        assumptions=assump,
        cost_items=data.cost_items,
        province=getattr(p, "company_province", None),
    )
    eco = compute_economic_impact_metrics(
        sector=p.sector,
        product_name=getattr(p, "company_activity", None) or p.name,
        cash_flows=cf,
        indicators_summary=s,
        cost_items=data.cost_items,
        bankable_diagnostics=diag,
        exchange_rate=fx,
    )

    formulas_walkthrough = [
        {
            "topic": "1. Investimento Global (I0)",
            "formula": "I0 = CAPEX + NFM0",
            "variables": "CAPEX = Imobilizado inicial; NFM0 = Necessidade de Fundo de Maneio inicial (ciclo de caixa).",
            "substitution": f"I0 = {_m(capex)} + {_m(nfm0)} = {_m(i0)}",
            "pedagogical_note": "Erro comum em aula: esquecer o Fundo de Maneio (NFM0) na saída inicial do Ano 0 e subestimar o financiamento necessário.",
        },
        {
            "topic": "2. Valor Actual Líquido (VAL / VPL)",
            "formula": "VAL = -I0 + Σ [ FCFF_t / (1 + WACC)^t ]",
            "variables": f"FCFF_t = Fluxo de Caixa Livre da Empresa no ano t; WACC = {wacc_pct:.2f}% (custo médio ponderado do capital).",
            "substitution": f"VAL = -{_mc(i0)} + Σ(VA_t) = {_m(vpl)} (Verificação passo-a-passo: {_m(recomputed_vpl)})",
            "pedagogical_note": "Se VAL > 0, o projecto cria riqueza económica acima da taxa de oportunidade exigida pelos financiadores e accionistas.",
        },
        {
            "topic": "3. Taxa Interna de Retorno (TIR) & Índice de Lucratividade (IL)",
            "formula": "0 = -I0 + Σ [ FCFF_t / (1 + TIR)^t ]  |  IL = (VAL + I0) / I0",
            "variables": "TIR = Taxa de desconto que anula o VAL; IL = Riqueza actualizada gerada por unidade investida.",
            "substitution": f"TIR apurada = {tir_str} (vs WACC {wacc_pct:.2f}%)  |  IL = ({_mc(vpl)} + {_mc(i0)}) / {_mc(i0)} = {il_val:.2f}x",
            "pedagogical_note": "A TIR deve sempre ser comparada ao WACC: TIR > WACC confirma criação líquida de valor.",
        },
        {
            "topic": "4. Fluxo Operacional & Cobertura Bancária (DSCR)",
            "formula": "DSCR_t = CFADS_t / Serviço_Dívida_t = CFADS_t / (Amortização_t + Juros_t)",
            "variables": "CFADS = EBITDA - Imposto - ΔNFM (fluxo disponível antes do serviço da dívida).",
            "substitution": (
                f"Ano 1: {_mc(cfads_y1)} / {_mc(ds_y1)} = {(cfads_y1 / ds_y1):.2f}x | Mínimo horizonte: {dscr_str}"
                if ds_y1 > 0
                else f"Ano 1 CFADS = {_mc(cfads_y1)} | Sem dívida bancária contratada (0% alavancagem)."
            ),
            "pedagogical_note": "Um projecto pode ter VAL > 0 no longo prazo mas DSCR < 1.20x nos primeiros anos, causando incumprimento bancário sem período de carência.",
        },
        {
            "topic": "5. Valor Acrescentado Bruto (VAB) & Substituição de Importações",
            "formula": "VAB = Massa Salarial (c/ INSS) + Impostos/Contribuições + EBITDA  |  Poupança Líquida FX = Substituição Bruta - Insumos Importados",
            "variables": "Mede a riqueza macroeconómica retida em Angola e a poupança líquida de divisas (PRODESI).",
            "substitution": f"VAB ({horizon}A) = {_m(eco['vab_total'])} ({eco['vab_over_rev_pct']:.1f}% receita) | Poupança FX = {_m(eco['net_fx_savings'])}",
            "pedagogical_note": "Diferença crítica: a contabilidade privada olha ao Lucro Líquido; a economia do desenvolvimento e DFIs olham ao VAB e à geração líquida de divisas.",
        },
    ]

    didactic_callouts = [
        {
            "title": "Conceito-Chave 1: Lucro Contabilístico ≠ Fluxo de Caixa Livre (FCFF)",
            "body": (
                "Na DRE, as amortizações e depreciações reduzem o Lucro Líquido mas não representam saída real de dinheiro. "
                "Por isso, partimos do EBITDA (antes de depreciações), deduzimos o Imposto Industrial efectivo e a variação do Fundo de Maneio (ΔNFM) para obter o CFADS e o FCFF."
            ),
        },
        {
            "title": "Conceito-Chave 2: Porque o Financiamento Não Entra no FCFF",
            "body": (
                "Nos fluxos FCFF (Unlevered), avaliamos o mérito económico intrínseco do projecto independentemente de quem financia — o custo do capital (dívida + capital próprio) "
                "já está reflectido na taxa de desconto WACC. Os juros e amortizações aparecem apenas no FCFE (fluxo do accionista) e no cálculo do DSCR."
            ),
        },
        {
            "title": "Conceito-Chave 3: Risco Determinístico vs. Simulação Estocástica (Monte Carlo)",
            "body": (
                "A sensibilidade Tornado testa uma variável de cada vez (ceteris paribus), enquanto a simulação de Monte Carlo varia receita, OPEX e taxa simultaneamente "
                "em milhares de cenários para estimar a probabilidade empírica P(VAL > 0)."
            ),
        },
        {
            "title": "Conceito-Chave 4: Microeconomia vs. Macroeconomia (VAB & Radar INE)",
            "body": (
                "Ao cruzar o output do projecto com as importações nacionais do INE (ICS, SCR Líquido e Índice de Descompasso IMI), "
                "os estudantes verificam se o investimento fecha uma lacuna produtiva real do país ou se apenas desloca concorrentes locais."
            ),
        },
    ]

    glossary = [
        ("CAPEX", "Capital Expenditure", "Investimento em activos fixos de longo prazo (terrenos, obras, máquinas, licenças)."),
        ("OPEX", "Operational Expenditure", "Despesas operacionais recorrentes necessárias para produzir e vender (salários, energia, insumos)."),
        ("NFM0 / ΔNFM", "Working Capital", "Capital imobilizado em existências e crédito a clientes líquido do crédito de fornecedores."),
        ("EBITDA", "Earnings Before Interest, Taxes, Depr. & Amort.", "Geração operacional bruta de caixa antes do efeito fiscal, financiamento e depreciações."),
        ("CFADS", "Cash Flow Available for Debt Service", "Fluxo de caixa efectivamente disponível para pagar capital e juros aos bancos credores."),
        ("FCFF", "Free Cash Flow to the Firm", "Fluxo livre gerado pelos activos operacionais para remunerar todos os provedores de capital."),
        ("WACC", "Weighted Average Cost of Capital", "Taxa mínima de rendibilidade exigida pelos credores e accionistas ponderada pela estrutura de capital."),
        ("VAL / NPV", "Net Present Value", "Soma actualizada de todos os fluxos futuros deduzida do investimento inicial I0."),
        ("TIR / IRR", "Internal Rate of Return", "Taxa de desconto intrínseca que iguala o VAL a zero."),
        ("DSCR", "Debt Service Coverage Ratio", "Rácio CFADS / Serviço da Dívida; meta prudencial BNA >= 1.20x e IFC > 1.25x."),
        ("VAB", "Gross Value Added", "Riqueza económica nova gerada na economia nacional (Salários + Impostos + Excedente Bruto)."),
        ("SCR / IMI", "Substitution Coverage / Investment Mismatch Index", "Parcela das importações substituída por projectos locais (SCR) e lacuna ainda aberta (IMI = 1 - SCR)."),
        ("MOIC", "Multiple on Invested Capital", "Múltiplo de retorno total sobre o capital próprio investido em cenários de saída (Exit)."),
        ("ESG (IFC PS1–PS8)", "Environmental, Social & Governance", "Critérios internacionais de sustentabilidade ambiental, condições laborais e governação corporativa."),
    ]

    # Stress simples para o gabarito da questão de WACC +4 p.p.
    r_stress = wacc + 0.04
    vpl_stress_4pp = -i0 + sum(
        row["fcff"] / ((1.0 + r_stress) ** row["year"])
        for row in discounting_schedule
        if row["year"] > 0
    )

    debt_ratio_pct = _num(s.get("debt_ratio") or assump.get("debt_ratio"), 0.0)
    case_study_questions = [
        {
            "num": 1,
            "question": f"Com base na tabela de decomposição do Investimento Global (I0 = {_m(i0)}), explique o papel da Necessidade de Fundo de Maneio Inicial (NFM0 = {_m(nfm0)}) no Ano 0 e o impacto na tesouraria caso o Prazo Médio de Recebimento duplique.",
            "objective": "Compreender o ciclo operacional de caixa e evitar o erro clássico de ignorar o capital circulante inicial.",
            "teacher_answer": f"O NFM0 representa {_m(nfm0)} ({(nfm0 / i0 * 100.0) if i0 > 0 else 0.0:.1f}% de I0) retidos em inventário e clientes no arranque. Se o PMR duplicar, aumenta a necessidade de NFM (ΔNFM positivo), reduzindo o CFADS e o FCFF nos primeiros anos e exigindo maior reserva de tesouraria.",
        },
        {
            "num": 2,
            "question": f"Usando a tabela de factores de actualização ao WACC de {wacc_pct:.2f}%, verifique em que exercício o Saldo Actualizado Acumulado se torna positivo e interprete a decisão económica face ao VAL ({_m(vpl)}) e à TIR ({tir_str}).",
            "objective": "Dominar o cálculo manual de descontos (1+r)^-t, VAL e Payback Descontado.",
            "teacher_answer": f"O VAL apurado é {_m(vpl)} e o Payback Descontado ocorre em {pb_str} (quando o VA acumulado cruza zero). Como TIR ({tir_str}) {'>' if (tir or 0) > wacc_pct else '<='} WACC ({wacc_pct:.2f}%), o projecto {'cria valor líquido acima do custo do capital e é economicamente viável' if vpl > 0 else 'não remunera o custo de oportunidade do capital, exigindo revisão de escala/preços'}.",
        },
        {
            "num": 3,
            "question": f"Calcule e avalie o efeito na viabilidade caso a taxa de juro de mercado e o WACC subam +4,0 pontos percentuais (de {wacc_pct:.2f}% para {(wacc_pct + 4.0):.2f}%). O projecto mantém-se resiliente?",
            "objective": "Relacionar política monetária / risco país com a sensibilidade da taxa de actualização.",
            "teacher_answer": f"Ao elevar o WACC para {(wacc_pct + 4.0):.2f}%, o factor de desconto (1+r)^-t cai em todos os anos, reduzindo o VAL de {_m(vpl)} para {_m(vpl_stress_4pp)}. O projecto {'mantém viabilidade (VAL > 0), demonstrando margem de segurança financeira' if vpl_stress_4pp > 0 else 'torna-se inviável (VAL <= 0), revelando elevada sensibilidade ao custo do capital'}.",
        },
        {
            "num": 4,
            "question": f"Analise a bancabilidade do projecto sob a óptica de um comité de crédito (Aviso BNA 10/2020 e padrão IFC): considere a alavancagem ({debt_ratio_pct:.0f}% dívida) e o DSCR mínimo de {dscr_str}. Que cláusulas (covenants) ou carência recomendaria?",
            "objective": "Distinguir rentabilidade económica (VAL) de solvabilidade financeira anual (DSCR).",
            "teacher_answer": f"O rácio mínimo exigido pelo BNA é 1.20x e pelos DFIs é > 1.25x. Com DSCR mínimo de {dscr_str}, {'o projecto apresenta folga robusta de tesouraria para honrar o serviço da dívida mesmo sob pressão' if (dscr_min is None or float(dscr_min) >= 1.25) else 'recomenda-se alargar a maturidade, introduzir 1–2 anos de carência de capital ou reforçar o capital próprio para elevar o DSCR acima de 1.25x'}.",
        },
        {
            "num": 5,
            "question": f"Relacione os resultados microeconómicos da empresa (EBITDA Ano 1 = {_mc(ebitda_y1)}) com o impacto macroeconómico em Angola: VAB acumulado de {_m(eco['vab_total'])} e poupança líquida de divisas de {_m(eco['net_fx_savings'])}. Porque este perfil é elegível ao PRODESI?",
            "objective": "Integrar avaliação de projectos privados com política industrial, VAB e balança de pagamentos.",
            "teacher_answer": f"Além da remuneração do capital privado, o projecto retém {eco['vab_over_rev_pct']:.1f}% das receitas na economia angolana sob forma de salários, impostos/INSS e lucro (VAB), sustenta {eco['total_jobs']} empregos e gera poupança líquida de divisas (já descontados insumos importados) alinhada à substituição de importações (PRODESI).",
        },
        {
            "num": 6,
            "question": f"Observe os 6 domínios bancáveis (A–F) e os Padrões IFC PS1–PS8: qual é o pilar mais vulnerável do projecto e que acção concreta mitigaria esse risco antes da aprovação financeira?",
            "objective": "Desenvolver visão holística ESG e de governação corporativa além dos números da folha de cálculo.",
            "teacher_answer": (
                f"Índice Global A–F: {float((diag.get('bankability_index') or {}).get('overall_score_pct', 0.0)):.1f}%. "
                f"Os alunos devem identificar o pilar com menor pontuação entre Comercial ({float((diag.get('bankability_index') or {}).get('pillar_scores', {}).get('commercial', 0)):.0f}%), "
                f"Técnico, Operacional, Financeiro, Governação e ESG, propondo contratos de off-take, sistema ESMS (PS1) ou auditoria externa anual."
            ),
        },
    ]

    bibliography = [
        ("1", "Brealey, R. A., Myers, S. C., & Allen, F.", "Principles of Corporate Finance (McGraw-Hill Education)", "Fundamentos de VAL (NPV), TIR, WACC, risco e estrutura de capital."),
        ("2", "Damodaran, A.", "Investment Valuation: Tools and Techniques for Determining the Value of Any Asset (Wiley)", "Fluxos de caixa livres (FCFF/FCFE), múltiplos EV/EBITDA e avaliação em mercados emergentes."),
        ("3", "Ross, S. A., Westerfield, R. W., & Jaffe, J.", "Corporate Finance (McGraw-Hill)", "Análise Break-Even, alavancagem financeira, Fundo de Maneio (NFM) e simulação de Monte Carlo."),
        ("4", "International Finance Corporation (IFC)", "Performance Standards on Environmental & Social Sustainability (PS1–PS8)", "Padrões bancáveis internacionais de gestão ambiental, laboral, comunitária e ESG."),
        ("5", "Banco Nacional de Angola (BNA)", "Aviso N.º 10/2020 — Concessão de Crédito ao Sector Real", "Condições prudenciais de financiamento produtivo e cobertura mínima DSCR >= 1.20x."),
        ("6", "República de Angola — Ministério das Finanças", "Plano Geral de Contabilidade (Decreto N.º 82/01) & Código do Imposto Industrial", "Estrutura da DRE, Balanço Previsional PGC, depreciações fiscais e retenções."),
        ("7", "INE Angola & PRODESI", "Contas Nacionais, Comércio Externo (ICS/ITI) & Decreto Presidencial N.º 169/18", "Análise de VAB, substituição de importações (SCR/IMI) e prioridades industriais nacionais."),
    ]

    return {
        "include_teacher_guide": include_teacher_guide,
        "currency": ccy,
        "horizon": horizon,
        "capex": capex,
        "nfm0": nfm0,
        "i0": i0,
        "wacc_pct": wacc_pct,
        "vpl": vpl,
        "vpl_stress_4pp": vpl_stress_4pp,
        "tir_str": tir_str,
        "dscr_str": dscr_str,
        "payback_str": pb_str,
        "il_val": il_val,
        "rev_y1": rev_y1,
        "ebitda_y1": ebitda_y1,
        "eco": eco,
        "diag": diag,
        "discounting_schedule": discounting_schedule,
        "formulas_walkthrough": formulas_walkthrough,
        "didactic_callouts": didactic_callouts,
        "glossary": glossary,
        "case_study_questions": case_study_questions,
        "bibliography": bibliography,
    }
