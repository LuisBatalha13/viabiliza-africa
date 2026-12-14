"""Catálogo SSoT Bilingue (PT/EN) do Manual Didático ViabilizA+ Academia.

Manual de Referência Metodológica & Econométrica estilo EViews / Stata Reference Manual,
alinhado ao currículo do MIT Sloan (15.401 / 15.415), Universidades Líderes da SADC & África
(UCT, Wits, Lagos Business School, UAN/UCAN Angola, UEM Moçambique) e normativos BNA, BODIVA,
JSE King IV, IFRS, PGC Angola, IFC e AfDB.
"""

from __future__ import annotations

from typing import Any

from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue


def get_academia_manual(language: str = "pt") -> dict[str, Any]:
    """Devolve o manual completo no idioma pedido ('pt', 'en' ou 'fr')."""
    lang = normalize_report_lang(language)
    if lang == "en":
        return _build_en_manual()
    if lang == "fr":
        return _build_fr_manual()
    return _build_pt_manual()


def _build_pt_manual() -> dict[str, Any]:
    return {
        "edition": "Edição Universitária & Docente 2026 · v2.0",
        "language": "pt",
        "title": "Manual Didático ViabilizA+ Academia",
        "subtitle": "Guia de Referência Matemática, Financeira e Econométrica para Universidades Africanas & MIT",
        "audience": "Docentes Universitários, Investigadores, Estudantes de Licenciatura/Mestrado/MBA, Analistas de Banca e Consultores.",
        "alignment_badges": [
            "MIT Sloan 15.401 / 15.415",
            "UCT · Wits · Lagos Business School",
            "UAN / UCAN (Angola) · UEM (Moçambique)",
            "BNA · BODIVA · JSE King IV · IFC · AfDB",
        ],
        "chapters": [
            {
                "id": "cap1_viability",
                "code": "Cap. 1",
                "title": "Fundamentos de Viabilidade & Project Finance",
                "subtitle": "Investimento Global, Ciclo de Caixa, FCFF vs. FCFE, VAL, TIR, MIRR, Payback & DSCR",
                "curriculum_alignment": "MIT 15.401 (Finance Theory I) · Brealey, Myers & Allen (Cap. 5–6) · UCT / UAN",
                "summary": (
                    "Estabelece a base algébrica da avaliação de projectos de investimento e estruturação bancária em África, "
                    "separando rigorosamente o lucro contabilístico (PGC/IFRS) da geração efectiva de caixa operacional e bancário."
                ),
                "topics": [
                    {
                        "id": "i0_nfm",
                        "title": "1.1 Investimento Global (I₀) & Fundo de Maneio Inicial (NFM₀)",
                        "formula": "I₀ = CAPEX + NFM₀   |   NFM₀ = (Clientes + Existências − Fornecedores)",
                        "variables": [
                            {"symbol": "I₀", "meaning": "Saída total de caixa exigida no Ano 0 para colocar o activo em operação."},
                            {"symbol": "CAPEX", "meaning": "Despesas de capital em activos fixos tangíveis e intangíveis."},
                            {"symbol": "NFM₀", "meaning": "Necessidade de Fundo de Maneio inicial para financiar o ciclo operacional (DSO + DIO − DPO)."},
                        ],
                        "worked_example": {
                            "title": "Caso Prático (Agro-Indústria em Angola — Huambo)",
                            "inputs": "CAPEX fábrica e equipamentos = 420 M AOA; Stock inicial + crédito a clientes = 95 M AOA; Crédito de fornecedores = 35 M AOA.",
                            "steps": [
                                "1) NFM₀ = 95 − 35 = 60 M AOA",
                                "2) I₀ = 420 + 60 = 480 M AOA",
                            ],
                            "result": "I₀ = 480 M AOA",
                            "interpretation": "Se o promotor pedir financiamento apenas de 420 M AOA, sofrerá rotura de tesouraria nos primeiros 90 dias de operação.",
                        },
                        "software_module": "Projectos → Orçamento & Pressupostos Financeiros (NFM/CAPEX)",
                        "exam_trap": "Erro clássico em exame: esquecer o NFM₀ no Ano 0 ou esquecer de recuperar ΔNFM no final do horizonte do projecto.",
                    },
                    {
                        "id": "fcff_vs_fcfe",
                        "title": "1.2 Lucro Contabilístico vs. CFADS, FCFF e FCFE",
                        "formula": "FCFF = EBIT·(1 − T) + D&A − CAPEX − ΔNFM   |   CFADS = EBITDA − Imposto_Caixa − ΔNFM",
                        "variables": [
                            {"symbol": "FCFF", "meaning": "Free Cash Flow to the Firm (fluxo operacional desalavancado disponível para todos os provedores de capital)."},
                            {"symbol": "CFADS", "meaning": "Cash Flow Available for Debt Service (fluxo disponível antes de pagar juros e amortização bancária)."},
                            {"symbol": "D&A", "meaning": "Depreciações e Amortizações (custo não-monetário somado de volta ao fluxo de caixa)."},
                            {"symbol": "FCFE", "meaning": "Free Cash Flow to Equity = FCFF − Juros·(1 − T) + Dívida_Nova − Amortizações."},
                        ],
                        "worked_example": {
                            "title": "Caso Prático (Logística Portuária — Lobito)",
                            "inputs": "EBITDA = 200 M AOA; D&A = 40 M; T = 25%; CAPEX manutenção = 30 M; ΔNFM = 15 M.",
                            "steps": [
                                "1) EBIT = 200 − 40 = 160 M AOA",
                                "2) NOPAT = EBIT·(1 − 0,25) = 120 M AOA",
                                "3) FCFF = 120 + 40 − 30 − 15 = 115 M AOA",
                            ],
                            "result": "FCFF = 115 M AOA",
                            "interpretation": "Os juros bancários NÃO entram no FCFF porque o custo da dívida após impostos já está incorporado no denominador (WACC).",
                        },
                        "software_module": "Projectos → Análise Financeira (Mapa de Fluxos de Caixa)",
                        "exam_trap": "Dupla contagem: subtrair juros nos fluxos de caixa e descontar novamente pelo WACC subavalia o projecto.",
                    },
                    {
                        "id": "npv_irr_mirr",
                        "title": "1.3 VAL (NPV), TIR (IRR), TIRM (MIRR) & Índice de Lucratividade (IL)",
                        "formula": "VAL = −I₀ + Σ [ FCFF_t / (1 + WACC)^t ]   |   IL = (VAL + I₀) / I₀",
                        "variables": [
                            {"symbol": "VAL / NPV", "meaning": "Valor Actual Líquido em moeda corrente (criação de riqueza acima do custo de oportunidade)."},
                            {"symbol": "TIR / IRR", "meaning": "Taxa de desconto r que torna VAL(r) = 0 (resolvida numericamente por bissecção)."},
                            {"symbol": "TIRM / MIRR", "meaning": "TIR Modificada assume reinvestimento dos fluxos positivos ao WACC (elimina múltiplas TIRs)."},
                            {"symbol": "IL / PI", "meaning": "Valor presente gerado por cada unidade monetária investida (viável se IL > 1,0x)."},
                        ],
                        "worked_example": {
                            "title": "Decisão sob Restrição Orçamental (SADC)",
                            "inputs": "I₀ = 100 M ZAR; WACC = 14%; Valor Presente dos FCFF futuros = 132 M ZAR.",
                            "steps": [
                                "1) VAL = −100 + 132 = +32 M ZAR",
                                "2) IL = 132 / 100 = 1,32x",
                            ],
                            "result": "VAL = +32 M ZAR · IL = 1,32x",
                            "interpretation": "Em carteiras com limite de capital, ordenar projectos pelo IL maximiza o VAL total agregado.",
                        },
                        "software_module": "backend/app/infrastructure/financial/financial_math.py (npv, irr, mirr, profitability_index)",
                        "exam_trap": "Projectos com fluxos que mudam de sinal duas vezes (ex.: desmantelamento mineiro no último ano) geram 2 TIRs — usar sempre VAL e MIRR.",
                    },
                    {
                        "id": "dscr_debt_schedules",
                        "title": "1.4 Cobertura Bancária (DSCR, LLCR) & Sistemas SAC vs. Price",
                        "formula": "DSCR_t = CFADS_t / (Amortização_t + Juros_t)   |   LLCR = PV(CFADS_t) / Dívida_Inicial",
                        "variables": [
                            {"symbol": "DSCR", "meaning": "Debt Service Coverage Ratio. Bancos angolanos/SADC (BNA/BDA/IFC) exigem DSCR mínimo ≥ 1,20x–1,30x."},
                            {"symbol": "SAC", "meaning": "Sistema de Amortização Constante: amortização fixa por período e juros decrescentes."},
                            {"symbol": "Price", "meaning": "Prestação total constante (annuity), com maior peso de juros no início e maior amortização no fim."},
                        ],
                        "worked_example": {
                            "title": "Teste de Bancabilidade (FADA / BDA Angola)",
                            "inputs": "CFADS Ano 1 = 96 M AOA; Amortização SAC = 50 M AOA; Juros = 30 M AOA.",
                            "steps": [
                                "1) Serviço da Dívida = 50 + 30 = 80 M AOA",
                                "2) DSCR Ano 1 = 96 / 80 = 1,20x",
                            ],
                            "result": "DSCR = 1,20x (Limiar Mínimo Bancável)",
                            "interpretation": "Um projecto pode ter VAL > 0 a 10 anos e falir no Ano 1 por DSCR < 1,0x se não tiver período de carência.",
                        },
                        "software_module": "Projectos → Financiamento (SAC/Price) & Portal Financiador",
                        "exam_trap": "Confundir EBITDA com CFADS: impostos sobre o lucro devem ser pagos ao Estado antes de servir a dívida bancária.",
                    },
                ],
            },
            {
                "id": "cap2_capm",
                "code": "Cap. 2",
                "title": "Custo de Capital, CAPM Soberano & Macroeconomia Africana",
                "subtitle": "CAPM com Risco País (Damodaran), Equação de Hamada, Paridade de Fisher & WACC",
                "curriculum_alignment": "Damodaran Investment Valuation · MIT 15.401 · BNA / SARB / BVM / CSE",
                "summary": (
                    "Modela o custo de oportunidade do capital em mercados emergentes africanos, integrando o Risco Soberano (CRP), "
                    "alavancagem fiscal (Hamada), inflação diferencial (Fisher) e taxas de dívida pública reais de Angola e SADC."
                ),
                "topics": [
                    {
                        "id": "capm_crp",
                        "title": "2.1 CAPM Ajustado ao Risco Soberano (CRP) & Hamada Beta",
                        "formula": "K_e(USD) = R_f + β_L · ERP + CRP   |   β_L = β_U · [ 1 + (1 − T)·(D / E) ]",
                        "variables": [
                            {"symbol": "R_f", "meaning": "Taxa livre de risco de referência (US Treasury 10Y em USD, ou OT-NR/OT-ME via ViabilizA+ Markets)."},
                            {"symbol": "β_U / β_L", "meaning": "Beta desalavancado do sector (risco operacional) e realavancado à estrutura D/E da empresa."},
                            {"symbol": "ERP", "meaning": "Equity Risk Premium de mercado maduro (~5,0% histórico)."},
                            {"symbol": "CRP", "meaning": "Country Risk Premium = Spread Soberano × (σ_Acções / σ_Obrigações)."},
                        ],
                        "worked_example": {
                            "title": "Cálculo de K_e para Empresa Angolana em USD",
                            "inputs": "R_f(USD) = 4,25%; β_U = 0,95; D/E = 0,50; T = 25%; ERP = 5,0%; CRP Angola = 6,80%.",
                            "steps": [
                                "1) β_L = 0,95 × [1 + (1 − 0,25) × 0,50] = 1,306",
                                "2) K_e(USD) = 4,25% + 1,306 × 5,00% + 6,80% = 17,58%",
                            ],
                            "result": "K_e(USD) = 17,58%",
                            "interpretation": "Representa o retorno mínimo exigido em dólares para compensar o risco operacional, financeiro e soberano.",
                        },
                        "software_module": "ViabilizA+ Markets (Renda Fixa Soberana) & /ipo (Aba CAPM)",
                        "exam_trap": "Usar Beta de uma empresa listada na JSE altamente endividada sem o desalavancar primeiro pela fórmula de Hamada.",
                    },
                    {
                        "id": "fisher_wacc",
                        "title": "2.2 Paridade de Fisher (AOA vs. USD) & WACC",
                        "formula": "(1 + K_AOA) = (1 + K_USD) · (1 + π_AOA) / (1 + π_USD)   |   WACC = K_e·(E/V) + K_d·(1 − T)·(D/V)",
                        "variables": [
                            {"symbol": "π_AOA / π_USD", "meaning": "Inflação esperada de longo prazo em Kwanzas vs. Dólares americanos."},
                            {"symbol": "K_d·(1 − T)", "meaning": "Custo da dívida bancária líquido da poupança fiscal dos juros (Tax Shield)."},
                            {"symbol": "E/V, D/V", "meaning": "Pesos a valor de mercado do Capital Próprio (E) e Dívida Onerosa (D), onde V = E + D."},
                        ],
                        "worked_example": {
                            "title": "Conversão de K_e(USD) para Moeda Local (AOA) & WACC",
                            "inputs": "K_e(USD) = 17,58%; π_AOA = 14,0%; π_USD = 2,5%; K_d(AOA) = 21%; T = 25%; E/V = 65%; D/V = 35%.",
                            "steps": [
                                "1) K_e(AOA) = [(1,1758 × 1,14) / 1,025] − 1 = 30,77%",
                                "2) K_d pós-imposto = 21% × (1 − 0,25) = 15,75%",
                                "3) WACC(AOA) = (30,77% × 0,65) + (15,75% × 0,35) = 25,51%",
                            ],
                            "result": "WACC Nominal em AOA = 25,51%",
                            "interpretation": "Regra de Ouro: fluxos nominais em AOA devem ser descontados pelo WACC nominal em AOA; nunca descontar Kwanzas nominais com taxa em USD.",
                        },
                        "software_module": "ipo_valuation_engine.py (_compute_wacc_capm) & academic_didactic.py",
                        "exam_trap": "Inconsistência de moeda: misturar receitas inflacionadas em moeda local com taxa de desconto em USD produz VAL artificialmente inflacionado.",
                    },
                ],
            },
            {
                "id": "cap3_risk_real_options",
                "code": "Cap. 3",
                "title": "Econometria de Risco, Simulação & Opções Reais",
                "subtitle": "Tornado, Monte Carlo (Cholesky), VaR/CVaR & Modelo de Black-Scholes-Merton",
                "curriculum_alignment": "MIT 15.415 (Finance Theory II) · Black-Scholes-Merton · Hull / Copeland-Antikarov",
                "summary": (
                    "Vai além do cenário estático único: quantifica incerteza conjunta via simulação estocástica e avalia o valor da "
                    "flexibilidade estratégica de gestão (adiar, expandir ou abandonar investimentos) através de Opções Reais."
                ),
                "topics": [
                    {
                        "id": "sensitivity_monte_carlo",
                        "title": "3.1 Sensibilidade Determinística vs. Monte Carlo & VaR / CVaR",
                        "formula": "P(VAL > 0) = (1/N) · Σ I(VAL_i > 0)   |   CVaR_α = E[ VAL | VAL ≤ VaR_α ]",
                        "variables": [
                            {"symbol": "N", "meaning": "Número de simulações estocásticas (ex.: 10.000 a 50.000 iterações independentes ou correlacionadas)."},
                            {"symbol": "VaR_5%", "meaning": "Percentil 5% da distribuição simulada do VAL (pior perda esperada com 95% de confiança)."},
                            {"symbol": "CVaR_5%", "meaning": "Expected Shortfall: média dos 5% piores cenários (medida coerente de risco extremo)."},
                        ],
                        "worked_example": {
                            "title": "Stress Test em Porto / Mineração (SADC)",
                            "inputs": "N = 10.000 iterações; Receita ~ Triangular(-20%, Base, +15%); OPEX ~ Normal(μ, σ=8%); ρ = -0,30.",
                            "steps": [
                                "1) VAL médio simulado = +41,2 M USD; Mediana = +39,8 M USD",
                                "2) 8.420 iterações resultaram em VAL > 0 → P(VAL > 0) = 84,2%",
                                "3) Percentil 5% (VaR 95%) = −12,4 M USD; Média abaixo de VaR (CVaR) = −19,8 M USD",
                            ],
                            "result": "P(VAL > 0) = 84,2% | CVaR = −19,8 M USD",
                            "interpretation": "Permite ao Comité de Crédito avaliar não só se o projecto é viável na média, mas quão severa é a cauda de perdas.",
                        },
                        "software_module": "monte_carlo_engine.py & sensitivity_engine.py",
                        "exam_trap": "Simular variáveis altamente ligadas (ex.: preço do minério e custos energéticos) como independentes subestima ou distorce a variância do VAL.",
                    },
                    {
                        "id": "real_options_bsm",
                        "title": "3.2 Opções Reais (Black-Scholes-Merton) em Projectos Africanos",
                        "formula": "C = S₀·N(d₁) − K·e^(−rT)·N(d₂)   |   d₁ = [ln(S₀/K) + (r + σ²/2)T] / (σ√T)   |   d₂ = d₁ − σ√T",
                        "variables": [
                            {"symbol": "S₀", "meaning": "Valor Presente dos fluxos operacionais esperados da fase de expansão/projecto subjacente."},
                            {"symbol": "K", "meaning": "CAPEX de exercício (custo para expandir ou investir na Fase 2)."},
                            {"symbol": "σ", "meaning": "Volatilidade anualizada dos fluxos do sector/commodity (25%–55%)."},
                            {"symbol": "T, r", "meaning": "Prazo da opção em anos (T) e taxa livre de risco contínua (r)."},
                        ],
                        "worked_example": {
                            "title": "Opção de Expansão Modular em Energia Solar (Namíbia / Angola)",
                            "inputs": "S₀ = 48 M USD; K = 50 M USD; T = 3 anos; r = 4,5%; σ = 35% ao ano.",
                            "steps": [
                                "1) VAL estático imediato da Fase 2 = 48 − 50 = −2,0 M USD (pareceria inviável pelo DCF estático!)",
                                "2) σ√T = 0,35 × √3 = 0,6062; d₁ = [ln(48/50) + (0,045 + 0,1225/2)×3] / 0,6062 = +0,460",
                                "3) d₂ = 0,460 − 0,6062 = −0,146 → N(d₁)=0,677; N(d₂)=0,442",
                                "4) C = 48×0,677 − 50×e^(−0,135)×0,442 = +13,18 M USD",
                            ],
                            "result": "Valor Estratégico Expandido = VAL_Estático + Opção Real = +13,18 M USD",
                            "interpretation": "A volatilidade reduz o valor num DCF simples, mas AUMENTA o valor de uma opção real porque a empresa só exerce a expansão se o mercado subir.",
                        },
                        "software_module": "Projectos → Risco & Opções Reais (MIT Black-Scholes)",
                        "exam_trap": "Usar DCF estático para rejeitar projectos em fases (concessões mineiras, petróleo, telecom) destruindo valor opcional de esperar.",
                    },
                ],
            },
            {
                "id": "cap4_valuation_ipo",
                "code": "Cap. 4",
                "title": "Corporate Valuation, M&A & Mercado de Capitais (IPO)",
                "subtitle": "DCF Valor Terminal, Múltiplos Comparáveis, NAV, SOTP, Football Field & Fintech Metrics",
                "curriculum_alignment": "MIT 15.401 / Wall Street Prep / Big Four Advisory · BODIVA · JSE · NGX · CSE",
                "summary": (
                    "Metodologia institucional de bancos de investimento para avaliar empresas maduras e startups em processos de M&A ou "
                    "abertura de capital (IPO) em bolsas africanas."
                ),
                "topics": [
                    {
                        "id": "dcf_terminal_value",
                        "title": "4.1 DCF Multi-Estágios & Valor Terminal (Gordon vs. Exit Multiple)",
                        "formula": "EV = Σ [FCFF_t / (1+WACC)^t] + TV / (1+WACC)^n   |   TV_Gordon = FCFF_n·(1+g) / (WACC − g)   |   TV_Exit = EBITDA_n · M",
                        "variables": [
                            {"symbol": "EV", "meaning": "Enterprise Value (Valor da Firma antes de deduzir a Dívida Líquida)."},
                            {"symbol": "Equity Value", "meaning": "Valor dos Accionistas = EV − Dívida Total + Caixa e Equivalentes."},
                            {"symbol": "g", "meaning": "Taxa de crescimento perpétuo (nunca deve superar o crescimento nominal de longo prazo da economia, g < WACC)."},
                        ],
                        "worked_example": {
                            "title": "Avaliação IPO na BODIVA (MBA)",
                            "inputs": "Σ PV(FCFF₁..₅) = 180 B AOA; FCFF₅ = 55 B; EBITDA₅ = 82 B; WACC = 19%; g = 4%; M = 5,5x; Dívida Líq. = −20 B (caixa líquido).",
                            "steps": [
                                "1) TV_Gordon = 55×1,04 / (0,19 − 0,04) = 381,3 B AOA → PV = 381,3 / 1,19⁵ = 159,8 B",
                                "2) TV_Exit = 82 × 5,5 = 451,0 B → PV = 189,0 B → Média TV PV = 174,4 B",
                                "3) EV = 180 + 174,4 = 354,4 B AOA → Equity Value = 354,4 − (−20) = 374,4 B AOA",
                            ],
                            "result": "Equity Value = 374,4 Mil Milhões AOA",
                            "interpretation": "Combinar Gordon Growth e Múltiplo de Saída (Exit Multiple) evita distorções extremas e ancora o intervalo do Football Field.",
                        },
                        "software_module": "ViabilizA+ IPO & Corporate Valuation (/ipo → Aba DCF & Múltiplos)",
                        "exam_trap": "Definir g >= WACC faz o denominador explodir ou ficar negativo — erro fatal em avaliações DCF.",
                    },
                    {
                        "id": "multiples_sotp",
                        "title": "4.2 Múltiplos Comparáveis, NAV & Sum-of-the-Parts (SOTP)",
                        "formula": "EV_Implícito = Mediana(EV/EBITDA)_Pares × EBITDA   |   P/E = Preço / Lucro Líq.   |   PEG = (P/E) / g%",
                        "variables": [
                            {"symbol": "EV/EBITDA", "meaning": "Múltiplo soberano neutro a estrutura de capital e políticas fiscais entre países da SADC."},
                            {"symbol": "P/BV", "meaning": "Price-to-Book Value: múltiplo essencial para bancos e seguradoras (ex.: BAI, BFA, ENSA, Standard Bank)."},
                            {"symbol": "NAV / SOTP", "meaning": "NAV avalia activos imobiliários/holdings; SOTP avalia conglomerados somando unidades com múltiplos distintos."},
                        ],
                        "worked_example": {
                            "title": "Comparáveis Reais via ViabilizA+ Markets",
                            "inputs": "Pares bancários (BAIAAAAA, BFAAAAAA, SBK.JO) apresentam mediana P/BV = 1,65x e P/E = 6,31x; Banco alvo tem Capital Próprio = 120 B AOA e Lucro = 28 B AOA.",
                            "steps": [
                                "1) Equity via P/BV = 120 × 1,65 = 198,0 B AOA",
                                "2) Equity via P/E = 28 × 6,31 = 176,7 B AOA",
                            ],
                            "result": "Faixa Comparável: 176,7 B – 198,0 B AOA",
                            "interpretation": "Em bancos/seguradoras NÃO se usa EV/EBITDA porque dívida (depósitos) faz parte da matéria-prima operacional; usa-se P/E e P/BV.",
                        },
                        "software_module": "ViabilizA+ Markets (/mercados) → Botão Enviar Pares para /ipo",
                        "exam_trap": "Aplicar EV/EBITDA a um banco comercial ou seguradora — erro clássico corrigido em bancas de Investment Banking.",
                    },
                    {
                        "id": "fintech_unit_economics",
                        "title": "4.3 Métricas Fintech & Economia Digital (LTV, CAC, Churn & Stickiness)",
                        "formula": "LTV = (ARPU · Margem_Bruta%) / Churn_Mensal   |   Payback_CAC = CAC / (ARPU · Margem_Bruta%)",
                        "variables": [
                            {"symbol": "DAU / MAU", "meaning": "Stickiness: percentagem de utilizadores mensais que usam a carteira/app todos os dias."},
                            {"symbol": "ARPU", "meaning": "Average Revenue Per User (receita média mensal por cliente activo)."},
                            {"symbol": "LTV / CAC", "meaning": "Rácio de criação de valor por cliente: investidores institucionais exigem LTV/CAC ≥ 3,0x."},
                        ],
                        "worked_example": {
                            "title": "Fintech de Pagamentos Móveis (Angola / Nigéria)",
                            "inputs": "ARPU = 1.500 AOA/mês; Margem Bruta = 70%; Churn mensal = 2,5%; CAC = 4.800 AOA.",
                            "steps": [
                                "1) Margem mensal por cliente = 1.500 × 0,70 = 1.050 AOA",
                                "2) LTV = 1.050 / 0,025 = 42.000 AOA",
                                "3) LTV/CAC = 42.000 / 4.800 = 8,75x | Payback = 4,800 / 1.050 = 4,6 meses",
                            ],
                            "result": "LTV/CAC = 8,75x · Payback = 4,6 meses",
                            "interpretation": "Unit economics extremamente saudáveis para captar capital em Venture Capital ou Growth Board.",
                        },
                        "software_module": "/ipo → Aba Histórico 3–5A & Fintech Unit Economics",
                        "exam_trap": "Calcular LTV usando a receita bruta (ARPU) sem multiplicar pela margem bruta inflaciona artificialmente o LTV.",
                    },
                ],
            },
            {
                "id": "cap5_development_esg",
                "code": "Cap. 5",
                "title": "Economia do Desenvolvimento, CBA Social & ESG Africano",
                "subtitle": "VAB, Substituição de Importações (IMI/SCR), ENPV/EIRR, SROI & Padrões IFC/King IV",
                "curriculum_alignment": "AfDB Appraisal Guidelines · IFC Performance Standards PS1–PS8 · PRODESI Angola · King IV",
                "summary": (
                    "Integra a avaliação privada com o impacto macroeconómico e de sustentabilidade exigido por Bancos de Desenvolvimento "
                    "(AfDB, IFC, BDA, DBSA), governos e investidores institucionais ESG."
                ),
                "topics": [
                    {
                        "id": "vab_imi_fx",
                        "title": "5.1 Valor Acrescentado Bruto (VAB) & Índice de Substituição de Importações (IMI)",
                        "formula": "VAB = Salários_Brutos + Impostos_Líquidos + EBITDA   |   Poupança_Líq_FX = Substituição_Importações − Insumos_Importados",
                        "variables": [
                            {"symbol": "VAB / GVA", "meaning": "Contribuição directa do projecto para o PIB nacional do país anfitrião."},
                            {"symbol": "IMI / SCR", "meaning": "Índices calculados no Radar de Importações para priorizar cadeias produtivas deficitárias."},
                        ],
                        "worked_example": {
                            "title": "Projecto Industrial Substituidor de Importações (ZEE Luanda)",
                            "inputs": "Substituição anual de importações = 18 M USD; Matéria-prima importada = 5 M USD; Massa salarial = 3 M USD; Impostos = 2 M USD; EBITDA = 6 M USD.",
                            "steps": [
                                "1) VAB anual = 3 + 2 + 6 = 11 M USD",
                                "2) Poupança Líquida de Divisas = 18 − 5 = 13 M USD/ano",
                            ],
                            "result": "VAB = 11 M USD/ano · Alívio Cambial = 13 M USD/ano",
                            "interpretation": "Argumento decisivo para acesso a crédito bonificado (Aviso 10/BNA, BDA) e incentivos fiscais AIPEX.",
                        },
                        "software_module": "/importacoes (Radar IMI) & Relatórios → Impacto Macroeconómico (VAB)",
                        "exam_trap": "Ignorar o conteúdo importado das matérias-primas sobrestima a poupança líquida de divisas para o Banco Central.",
                    },
                    {
                        "id": "cba_sroi_esg",
                        "title": "5.2 Análise Custo-Benefício Económica (ENPV/EIRR), SROI & ESG",
                        "formula": "ENPV = Σ [ (Benefícios_Sociais_t − Custos_Sombra_t) / (1 + SDR)^t ]   |   SROI = VP(Impacto_Social) / Investimento_Total",
                        "variables": [
                            {"symbol": "SDR", "meaning": "Social Discount Rate (taxa social de desconto típica em África: 8%–12% real, padrão AfDB)."},
                            {"symbol": "Preços-Sombra", "meaning": "Correcção de preços de mercado por distorções cambiais, subsídios ou desemprego estrutural."},
                            {"symbol": "ESG (IFC/King IV)", "meaning": "Avaliação ambiental (Scope 1/2), social (emprego/segurança) e governança (conselho independente/auditoria)."},
                        ],
                        "worked_example": {
                            "title": "Projecto PPP Rodoviário / Energia Rural (SADC)",
                            "inputs": "Investimento Público-Privado = 50 M USD; Benefício social actualizado (poupança logística + saúde + CO₂) = 88 M USD.",
                            "steps": [
                                "1) ENPV = 88 − 50 = +38 M USD (a SDR = 10%)",
                                "2) Rácio SROI = 88 / 50 = 1,76x",
                            ],
                            "result": "ENPV = +38 M USD · SROI = 1,76:1",
                            "interpretation": "Justifica financiamento concessional DFI mesmo quando a TIR financeira privada isolada precisa de co-financiamento público.",
                        },
                        "software_module": "Projectos → CBA Público/PPP, SROI & Matriz ESG (IFC PS1–PS8)",
                        "exam_trap": "Usar o WACC financeiro privado elevado em vez da Taxa Social de Desconto (SDR) numa avaliação CBA pública.",
                    },
                ],
            },
            {
                "id": "cap6_instructor_syllabus",
                "code": "Cap. 6",
                "title": "Guião do Docente & Planos de Aula (Syllabus 12 Semanas)",
                "subtitle": "Programa Curricular Completo com Laboratórios Práticos no ViabilizA+ África",
                "curriculum_alignment": "Modelo MIT Sloan / Pós-Graduação Finanças SADC & PALOP",
                "summary": (
                    "Plano pronto para Professores Universitários adoptarem o ViabilizA+ África em disciplinas semestrais "
                    "(12 semanas), combinando exposição teórica, demonstração algébrica e laboratório no software."
                ),
                "topics": [
                    {
                        "id": "lab_protocol",
                        "title": "6.1 Protocolo de Laboratório Académico em 4 Passos",
                        "formula": "Dados Reais (/mercados) → Modelagem (/projects ou /ipo) → Stress Test (Monte Carlo) → Relatório Académico (Estudante vs. Docente)",
                        "variables": [
                            {"symbol": "Edição Estudante", "meaning": "Exporta o caso de estudo com enunciado e fórmulas, ocultando o gabarito de solução."},
                            {"symbol": "Edição Docente", "meaning": "Inclui soluções numéricas completas, grelha de correcção e armadilhas de exame."},
                        ],
                        "worked_example": {
                            "title": "Dinâmica Recomendada para Avaliação Contínua",
                            "inputs": "Turma dividida em grupos de 3 alunos; cada grupo escolhe 1 empresa cotada em /mercados e 1 estudo em /projects.",
                            "steps": [
                                "1) Extrair WACC soberano (OTNR/SAGB) e comparáveis reais no terminal ViabilizA+ Markets",
                                "2) Executar análise determinística + Monte Carlo (10.000 simulações) e Opções Reais",
                                "3) Submeter o Relatório Académico (Edição Estudante) + Excel auditável",
                            ],
                            "result": "Avaliação 100% reproduzível com hash SHA-256 e QR Code de verificação.",
                            "interpretation": "Elimina erros mecânicos de folha de cálculo e foca os estudantes na interpretação económica, risco e decisão estratégica.",
                        },
                        "software_module": "Botão Manual Academia + Relatórios → Edição Académica (Docente/Estudante)",
                        "exam_trap": "Permitir que o aluno aceite os parâmetros default sem os recalibrar criticamente face ao sector e ao país.",
                    },
                ],
            },
        ],
        "syllabus_weeks": [
            {"week": "Sem. 1–2", "theme": "Valor Temporal do Dinheiro, CAPEX, NFM₀ & Ciclo de Caixa", "lab": "Criar projecto industrial em /projects e apurar I₀ + NFM₀"},
            {"week": "Sem. 3–4", "theme": "Demonstrações Financeiras (PGC/IFRS), EBITDA, CFADS & FCFF vs. FCFE", "lab": "Importar DRE/Balanço e reconciliar FCFF no Relatório Académico"},
            {"week": "Sem. 5", "theme": "Critérios de Decisão: VAL, TIR, MIRR, Payback Descontado & IL", "lab": "Comparar projectos concorrentes sob racionamento de capital"},
            {"week": "Sem. 6", "theme": "Estrutura Bancária (SAC vs. Price), DSCR & Rácio de Cobertura LLCR", "lab": "Simular período de carência e validar DSCR ≥ 1,25x no Portal Financiador"},
            {"week": "Sem. 7–8", "theme": "CAPM Soberano, Beta de Hamada, Damodaran CRP, Fisher & WACC", "lab": "Extrair yields OTNR/SAGB em /mercados e converter taxas USD ↔ AOA"},
            {"week": "Sem. 9", "theme": "Sensibilidade Tornado, Simulação de Monte Carlo, VaR & CVaR", "lab": "Executar 10.000 simulações e interpretar P(VAL > 0)"},
            {"week": "Sem. 10", "theme": "Opções Reais (Black-Scholes-Merton): Expansão, Espera e Abandono", "lab": "Avaliar fase modular em energia/mineração além do DCF estático"},
            {"week": "Sem. 11", "theme": "Corporate Valuation & IPO: DCF 2 Estágios, Múltiplos, SOTP & Fintech", "lab": "Injectar pares BODIVA/JSE em /ipo e construir o Football Field"},
            {"week": "Sem. 12", "theme": "Economia do Desenvolvimento, VAB, CBA Social (ENPV), SROI & ESG", "lab": "Apresentação final com Relatório Académico PDF & Pitch Deck"},
        ],
        "bibliography": [
            "Brealey, R. A., Myers, S. C., & Allen, F. — Principles of Corporate Finance (McGraw-Hill / Referência MIT 15.401).",
            "Damodaran, A. — Investment Valuation & Country Risk Premiums in Emerging Markets (Wiley / NYU Stern).",
            "MIT OpenCourseWare — 15.401 Finance Theory I & 15.415 Finance Theory II (Corporate Finance, CAPM & Real Options).",
            "African Development Bank (AfDB) & IFC — Economic Analysis of Projects & Performance Standards (PS1–PS8).",
            "BODIVA / CMC / BNA — Regulamentos do Mercado de Acções, Dívida Pública e PGC Angola (Decreto 82/01).",
            "JSE & Institute of Directors South Africa — King IV Report on Corporate Governance & IFRS Practice.",
        ],
    }


def _build_en_manual() -> dict[str, Any]:
    return {
        "edition": "University & Instructor Edition 2026 · v2.0",
        "language": "en",
        "title": "ViabilizA+ Academia Didactic Reference Manual",
        "subtitle": "Mathematical, Corporate Finance & Econometric Reference Guide aligned with MIT & Top African Universities",
        "audience": "University Faculty, Researchers, Undergraduate/MSc/MBA Students, Banking Analysts & Financial Advisors.",
        "alignment_badges": [
            "MIT Sloan 15.401 / 15.415",
            "UCT · Wits · Lagos Business School",
            "UAN / UCAN (Angola) · UEM (Mozambique)",
            "BNA · BODIVA · JSE King IV · IFC · AfDB",
        ],
        "chapters": [
            {
                "id": "cap1_viability",
                "code": "Ch. 1",
                "title": "Feasibility Foundations & Project Finance",
                "subtitle": "Total Outlay (I₀), Working Capital, FCFF vs. FCFE, NPV, IRR, MIRR, Payback & DSCR",
                "curriculum_alignment": "MIT 15.401 (Finance Theory I) · Brealey, Myers & Allen (Ch. 5–6) · UCT / Wits",
                "summary": (
                    "Establishes the rigorous algebraic foundation for capital budgeting and bankable project finance across Africa, "
                    "distinguishing accrual accounting profit (IFRS/PGC) from cash flow available for investors and lenders."
                ),
                "topics": [
                    {
                        "id": "i0_nfm",
                        "title": "1.1 Total Initial Outlay (I₀) & Initial Working Capital (NWC₀)",
                        "formula": "I₀ = CAPEX + NWC₀   |   NWC₀ = (Receivables + Inventory − Payables)",
                        "variables": [
                            {"symbol": "I₀", "meaning": "Total Day-0 cash investment required to launch commercial operations."},
                            {"symbol": "CAPEX", "meaning": "Capital expenditure on property, plant, equipment, and intangibles."},
                            {"symbol": "NWC₀", "meaning": "Initial Net Working Capital needed to fund the operating cash cycle (DSO + DIO − DPO)."},
                        ],
                        "worked_example": {
                            "title": "Worked Example (Agro-Processing Plant — SADC)",
                            "inputs": "Plant CAPEX = 4.2 M USD; Initial Inventory + Receivables = 0.95 M USD; Trade Payables = 0.35 M USD.",
                            "steps": [
                                "1) NWC₀ = 0.95 − 0.35 = 0.60 M USD",
                                "2) I₀ = 4.20 + 0.60 = 4.80 M USD",
                            ],
                            "result": "I₀ = 4.80 M USD",
                            "interpretation": "Raising only 4.20 M USD leaves the venture illiquid within the first 90 days of commercial operations.",
                        },
                        "software_module": "Projects → Budget & Financial Assumptions (NWC/CAPEX)",
                        "exam_trap": "Classic exam trap: omitting NWC₀ at t=0 or forgetting NWC release at project termination.",
                    },
                    {
                        "id": "fcff_vs_fcfe",
                        "title": "1.2 Accounting Net Income vs. CFADS, FCFF & FCFE",
                        "formula": "FCFF = EBIT·(1 − T) + D&A − CAPEX − ΔNWC   |   CFADS = EBITDA − Cash_Taxes − ΔNWC",
                        "variables": [
                            {"symbol": "FCFF", "meaning": "Unlevered Free Cash Flow to the Firm belonging to all capital providers."},
                            {"symbol": "CFADS", "meaning": "Cash Flow Available for Debt Service prior to principal and interest payments."},
                            {"symbol": "D&A", "meaning": "Depreciation & Amortization added back as a non-cash expense."},
                            {"symbol": "FCFE", "meaning": "Free Cash Flow to Equity = FCFF − Interest·(1 − T) + Net_Borrowing."},
                        ],
                        "worked_example": {
                            "title": "Worked Example (Port Logistics Terminal — Walvis Bay / Lobito)",
                            "inputs": "EBITDA = 20 M USD; D&A = 4 M; Tax Rate = 25%; Maintenance CAPEX = 3 M; ΔNWC = 1.5 M.",
                            "steps": [
                                "1) EBIT = 20 − 4 = 16 M USD",
                                "2) NOPAT = 16 × (1 − 0.25) = 12 M USD",
                                "3) FCFF = 12 + 4 − 3 − 1.5 = 11.5 M USD",
                            ],
                            "result": "FCFF = 11.5 M USD",
                            "interpretation": "Interest expense is excluded from FCFF because after-tax debt cost is already captured inside WACC.",
                        },
                        "software_module": "Projects → Financial Analysis (Cash Flow Schedule)",
                        "exam_trap": "Double counting: subtracting interest in cash flows while also discounting at WACC understates value.",
                    },
                    {
                        "id": "npv_irr_mirr",
                        "title": "1.3 NPV, IRR, MIRR & Profitability Index (PI)",
                        "formula": "NPV = −I₀ + Σ [ FCFF_t / (1 + WACC)^t ]   |   PI = (NPV + I₀) / I₀",
                        "variables": [
                            {"symbol": "NPV", "meaning": "Net Present Value in currency units above the risk-adjusted hurdle rate."},
                            {"symbol": "IRR", "meaning": "Internal Rate of Return where NPV(IRR) = 0 (solved via bounded bisection)."},
                            {"symbol": "MIRR", "meaning": "Modified IRR assuming positive cash flows reinvest at WACC (solves multiple-IRR cases)."},
                            {"symbol": "PI", "meaning": "Present Value created per unit invested (accept when PI > 1.0x)."},
                        ],
                        "worked_example": {
                            "title": "Capital Rationing Decision (JSE / SADC)",
                            "inputs": "I₀ = 100 M ZAR; WACC = 14%; Present Value of future FCFFs = 132 M ZAR.",
                            "steps": [
                                "1) NPV = −100 + 132 = +32 M ZAR",
                                "2) PI = 132 / 100 = 1.32x",
                            ],
                            "result": "NPV = +32 M ZAR · PI = 1.32x",
                            "interpretation": "Under hard capital rationing, ranking mutually compatible projects by PI maximizes aggregate NPV.",
                        },
                        "software_module": "financial_math.py (npv, irr, mirr, profitability_index)",
                        "exam_trap": "Non-normal cash flows with multiple sign changes (e.g., mine closure cost) create multiple IRRs; rely on NPV and MIRR.",
                    },
                    {
                        "id": "dscr_debt_schedules",
                        "title": "1.4 Debt Service Coverage (DSCR, LLCR) & Amortization Schedules",
                        "formula": "DSCR_t = CFADS_t / (Principal_t + Interest_t)   |   LLCR = PV(CFADS_t) / Initial_Debt",
                        "variables": [
                            {"symbol": "DSCR", "meaning": "Bankability coverage ratio; African DFIs and commercial banks typically covenant DSCR >= 1.20x–1.30x."},
                            {"symbol": "SAC", "meaning": "Constant Principal Amortization with declining interest outlays."},
                            {"symbol": "Annuity (Price)", "meaning": "Level debt service combining higher initial interest and rising principal repayment."},
                        ],
                        "worked_example": {
                            "title": "Bankability Covenant Test (AfDB / Commercial Lender)",
                            "inputs": "Year 1 CFADS = 9.6 M USD; Principal = 5.0 M USD; Interest = 3.0 M USD.",
                            "steps": [
                                "1) Total Debt Service = 5.0 + 3.0 = 8.0 M USD",
                                "2) Year 1 DSCR = 9.6 / 8.0 = 1.20x",
                            ],
                            "result": "DSCR = 1.20x",
                            "interpretation": "A project may show positive 10-year NPV yet default in Year 1 if DSCR < 1.0x without a grace period.",
                        },
                        "software_module": "Projects → Debt Financing & Lender Portal",
                        "exam_trap": "Using EBITDA instead of CFADS overstates debt capacity by ignoring mandatory corporate income taxes.",
                    },
                ],
            },
            {
                "id": "cap2_capm",
                "code": "Ch. 2",
                "title": "Cost of Capital, Sovereign CAPM & African Macro Parity",
                "subtitle": "Country Risk Premium (Damodaran), Hamada Beta, Fisher Inflation Parity & WACC",
                "curriculum_alignment": "Damodaran Investment Valuation · MIT 15.401 · SARB / BNA / SEC Nigeria",
                "summary": (
                    "Models the opportunity cost of capital in emerging African capital markets, integrating Country Risk Premium (CRP), "
                    "leverage adjustment (Hamada), Fisher inflation parity, and live sovereign bond yields."
                ),
                "topics": [
                    {
                        "id": "capm_crp",
                        "title": "2.1 Sovereign-Adjusted CAPM (CRP) & Hamada Levered Beta",
                        "formula": "K_e(USD) = R_f + β_L · ERP + CRP   |   β_L = β_U · [ 1 + (1 − T)·(D / E) ]",
                        "variables": [
                            {"symbol": "R_f", "meaning": "Risk-free benchmark yield (US 10Y Treasury in USD or local sovereign bonds in ViabilizA+ Markets)."},
                            {"symbol": "β_U / β_L", "meaning": "Asset (unlevered) beta and equity (levered) beta adjusted for tax-shielded D/E."},
                            {"symbol": "ERP / CRP", "meaning": "Mature market Equity Risk Premium (~5.0%) plus Sovereign Country Risk Premium."},
                        ],
                        "worked_example": {
                            "title": "USD Cost of Equity for an Angolan / SADC Corporate",
                            "inputs": "R_f(USD) = 4.25%; β_U = 0.95; D/E = 0.50; Tax = 25%; ERP = 5.0%; CRP = 6.80%.",
                            "steps": [
                                "1) β_L = 0.95 × [1 + 0.75 × 0.50] = 1.306",
                                "2) K_e(USD) = 4.25% + 1.306 × 5.00% + 6.80% = 17.58%",
                            ],
                            "result": "K_e(USD) = 17.58%",
                            "interpretation": "Minimum USD return required by equity holders for operating, financial, and sovereign risk.",
                        },
                        "software_module": "ViabilizA+ Markets (Sovereign Yields) & /ipo (CAPM Tab)",
                        "exam_trap": "Applying an observed JSE peer beta directly without unlevering and re-levering to target capital structure.",
                    },
                    {
                        "id": "fisher_wacc",
                        "title": "2.2 Fisher Parity (Local Currency vs. USD) & WACC",
                        "formula": "(1 + K_LCY) = (1 + K_USD) · (1 + π_LCY) / (1 + π_USD)   |   WACC = K_e·(E/V) + K_d·(1 − T)·(D/V)",
                        "variables": [
                            {"symbol": "π_LCY / π_USD", "meaning": "Expected long-run inflation in local currency (AOA/ZAR/MZN/NGN) vs. USD."},
                            {"symbol": "K_d·(1 − T)", "meaning": "After-tax cost of debt incorporating interest tax shields."},
                            {"symbol": "E/V, D/V", "meaning": "Market-value target capital structure weights summing to 100%."},
                        ],
                        "worked_example": {
                            "title": "Nominal Local-Currency Cost of Equity & WACC",
                            "inputs": "K_e(USD) = 17.58%; π_LCY = 14.0%; π_USD = 2.5%; K_d = 21%; T = 25%; E/V = 65%; D/V = 35%.",
                            "steps": [
                                "1) K_e(LCY) = [(1.1758 × 1.14) / 1.025] − 1 = 30.77%",
                                "2) After-tax K_d = 21% × 0.75 = 15.75%",
                                "3) WACC = (30.77% × 0.65) + (15.75% × 0.35) = 25.51%",
                            ],
                            "result": "Nominal Local WACC = 25.51%",
                            "interpretation": "Golden rule: always match nominal local-currency cash flows with nominal local-currency discount rates.",
                        },
                        "software_module": "ipo_valuation_engine.py (_compute_wacc_capm) & academic_didactic.py",
                        "exam_trap": "Currency mismatch: discounting high-inflation local-currency cash flows at a low USD rate severely overstates NPV.",
                    },
                ],
            },
            {
                "id": "cap3_risk_real_options",
                "code": "Ch. 3",
                "title": "Quantitative Risk, Econometrics & Real Options",
                "subtitle": "Tornado Sensitivity, Monte Carlo (Cholesky), VaR/CVaR & Black-Scholes-Merton",
                "curriculum_alignment": "MIT 15.415 (Finance Theory II) · Black-Scholes-Merton · Hull / Copeland-Antikarov",
                "summary": (
                    "Moves beyond deterministic base cases: models joint stochastic risk via Monte Carlo simulation and prices "
                    "managerial flexibility (deferral, expansion, abandonment) using Real Options Valuation."
                ),
                "topics": [
                    {
                        "id": "sensitivity_monte_carlo",
                        "title": "3.1 Deterministic Sensitivity vs. Monte Carlo & VaR / CVaR",
                        "formula": "P(NPV > 0) = (1/N) · Σ I(NPV_i > 0)   |   CVaR_α = E[ NPV | NPV ≤ VaR_α ]",
                        "variables": [
                            {"symbol": "N", "meaning": "Number of stochastic trials (10,000–50,000 correlated or independent draws)."},
                            {"symbol": "VaR_5%", "meaning": "5th percentile of simulated NPV (worst loss at 95% confidence)."},
                            {"symbol": "CVaR_5%", "meaning": "Expected Shortfall: conditional mean of the worst 5% tail outcomes."},
                        ],
                        "worked_example": {
                            "title": "Stochastic Risk Analysis (SADC Infrastructure / Mining)",
                            "inputs": "N = 10,000 trials; Revenue ~ Triangular(-20%, Base, +15%); OPEX ~ Normal(μ, σ=8%); ρ = -0.30.",
                            "steps": [
                                "1) Mean NPV = +41.2 M USD; Median = +39.8 M USD",
                                "2) 8,420 positive draws → P(NPV > 0) = 84.2%",
                                "3) 5% VaR = −12.4 M USD; 5% CVaR = −19.8 M USD",
                            ],
                            "result": "P(NPV > 0) = 84.2% | CVaR = −19.8 M USD",
                            "interpretation": "Shows credit committees not just expected return, but tail-loss severity under adverse shocks.",
                        },
                        "software_module": "monte_carlo_engine.py & sensitivity_engine.py",
                        "exam_trap": "Assuming zero correlation between linked drivers (commodity prices vs. energy costs) understates tail risk.",
                    },
                    {
                        "id": "real_options_bsm",
                        "title": "3.2 Real Options (Black-Scholes-Merton) in Staged Investments",
                        "formula": "C = S₀·N(d₁) − K·e^(−rT)·N(d₂)   |   d₁ = [ln(S₀/K) + (r + σ²/2)T] / (σ√T)   |   d₂ = d₁ − σ√T",
                        "variables": [
                            {"symbol": "S₀", "meaning": "Present value of expected operating cash flows of the underlying expansion phase."},
                            {"symbol": "K", "meaning": "Exercise CAPEX required to trigger Phase 2 expansion."},
                            {"symbol": "σ", "meaning": "Annualized volatility of underlying asset cash flows (25%–55%)."},
                            {"symbol": "T, r", "meaning": "Time to expiration (years) and continuous risk-free rate."},
                        ],
                        "worked_example": {
                            "title": "Modular Solar Expansion Option (Namibia / Angola)",
                            "inputs": "S₀ = 48 M USD; K = 50 M USD; T = 3 years; r = 4.5%; σ = 35% p.a.",
                            "steps": [
                                "1) Static NPV = 48 − 50 = −2.0 M USD (naively rejected by static DCF)",
                                "2) σ√T = 0.6062; d₁ = +0.460; d₂ = −0.146 → N(d₁)=0.677, N(d₂)=0.442",
                                "3) Call Value C = 48×0.677 − 50×e^(−0.135)×0.442 = +13.18 M USD",
                            ],
                            "result": "Strategic Option Value = +13.18 M USD",
                            "interpretation": "Higher uncertainty lowers static DCF but INCREASES option value because management expands only in upside states.",
                        },
                        "software_module": "Projects → Risk & Real Options (MIT Black-Scholes)",
                        "exam_trap": "Using rigid now-or-never DCF to discard staged concessions or phased industrial plants.",
                    },
                ],
            },
            {
                "id": "cap4_valuation_ipo",
                "code": "Ch. 4",
                "title": "Corporate Valuation, M&A & IPO Capital Markets",
                "subtitle": "2-Stage DCF, Comparable Multiples, NAV, SOTP, Football Field & Fintech Unit Economics",
                "curriculum_alignment": "MIT 15.401 / Investment Banking / Big Four Standards · BODIVA · JSE · NGX · CSE",
                "summary": (
                    "Full institutional equity valuation methodology used by investment banks and advisory firms for M&A and African IPOs."
                ),
                "topics": [
                    {
                        "id": "dcf_terminal_value",
                        "title": "4.1 Multi-Stage DCF & Terminal Value (Gordon vs. Exit Multiple)",
                        "formula": "EV = Σ [FCFF_t / (1+WACC)^t] + TV / (1+WACC)^n   |   TV_Gordon = FCFF_n·(1+g) / (WACC − g)",
                        "variables": [
                            {"symbol": "EV", "meaning": "Enterprise Value prior to deducting Net Debt."},
                            {"symbol": "Equity Value", "meaning": "EV − Total Debt + Cash & Marketable Securities."},
                            {"symbol": "g", "meaning": "Perpetual growth rate (strictly bounded by g < WACC and long-run nominal GDP growth)."},
                        ],
                        "worked_example": {
                            "title": "African Exchange IPO Valuation",
                            "inputs": "Σ PV(FCFF₁..₅) = 180 M USD; FCFF₅ = 55 M; EBITDA₅ = 82 M; WACC = 19%; g = 4%; Exit M = 5.5x; Net Debt = −20 M.",
                            "steps": [
                                "1) PV(TV_Gordon) = [55×1.04 / 0.15] / 1.19⁵ = 159.8 M USD",
                                "2) PV(TV_Exit) = (82 × 5.5) / 1.19⁵ = 189.0 M USD → Blend PV(TV) = 174.4 M",
                                "3) EV = 354.4 M USD → Equity Value = 354.4 − (−20) = 374.4 M USD",
                            ],
                            "result": "Equity Value = 374.4 M USD",
                            "interpretation": "Blending Gordon Growth and Exit Multiples anchors the valuation Football Field against terminal sensitivity.",
                        },
                        "software_module": "/ipo → DCF, Multiples, NAV & SOTP Tab",
                        "exam_trap": "Setting g >= WACC causes infinite or negative terminal values.",
                    },
                    {
                        "id": "multiples_sotp",
                        "title": "4.2 Comparable Multiples, NAV & Sum-of-the-Parts (SOTP)",
                        "formula": "Implied_EV = Median(EV/EBITDA)_Peers × EBITDA   |   P/E = Price / Net_Income   |   PEG = (P/E) / g%",
                        "variables": [
                            {"symbol": "EV/EBITDA", "meaning": "Capital-structure-neutral valuation multiple for industrial, telecom, and retail peers."},
                            {"symbol": "P/BV", "meaning": "Price-to-Book multiple essential for banks and insurers (BAI, BFA, ENSA, Standard Bank)."},
                            {"symbol": "NAV / SOTP", "meaning": "Net Asset Value for asset-heavy holdings; Sum-of-the-Parts for multi-sector conglomerates."},
                        ],
                        "worked_example": {
                            "title": "Live Peer Comps from ViabilizA+ Markets",
                            "inputs": "Listed banking peers (BAIAAAAA, BFAAAAAA, SBK.JO) trade at median P/BV = 1.65x and P/E = 6.31x; Target Bank Equity = 120 M USD, Net Income = 28 M USD.",
                            "steps": [
                                "1) P/BV Implied Equity = 120 × 1.65 = 198.0 M USD",
                                "2) P/E Implied Equity = 28 × 6.31 = 176.7 M USD",
                            ],
                            "result": "Comparable Valuation Range: 176.7 M – 198.0 M USD",
                            "interpretation": "Financial institutions should be valued using P/E, P/BV, and Dividend Discount / Excess Return models rather than EV/EBITDA.",
                        },
                        "software_module": "ViabilizA+ Markets (/mercados) → Send Peers to /ipo",
                        "exam_trap": "Applying EV/EBITDA to commercial banks where customer deposits act as operating liabilities rather than financial debt.",
                    },
                    {
                        "id": "fintech_unit_economics",
                        "title": "4.3 Fintech & Digital Unit Economics (LTV, CAC, Churn & Stickiness)",
                        "formula": "LTV = (ARPU · Gross_Margin%) / Monthly_Churn   |   CAC_Payback = CAC / (ARPU · Gross_Margin%)",
                        "variables": [
                            {"symbol": "DAU / MAU", "meaning": "Stickiness ratio measuring daily engagement among monthly active users."},
                            {"symbol": "ARPU", "meaning": "Average Monthly Revenue Per Active User."},
                            {"symbol": "LTV / CAC", "meaning": "Institutional benchmark target >= 3.0x."},
                        ],
                        "worked_example": {
                            "title": "Mobile Money Fintech (Angola / Nigeria)",
                            "inputs": "ARPU = 15 USD/mo; Gross Margin = 70%; Monthly Churn = 2.5%; CAC = 48 USD.",
                            "steps": [
                                "1) Gross Contribution/mo = 15 × 0.70 = 10.50 USD",
                                "2) LTV = 10.50 / 0.025 = 420 USD",
                                "3) LTV/CAC = 420 / 48 = 8.75x | Payback = 4.6 months",
                            ],
                            "result": "LTV/CAC = 8.75x · Payback = 4.6 months",
                            "interpretation": "Demonstrates scalable customer acquisition economics suitable for institutional equity offerings.",
                        },
                        "software_module": "/ipo → 3–5Y Historical & Fintech Unit Economics Tab",
                        "exam_trap": "Computing LTV using top-line ARPU instead of gross-margin contribution overstates customer lifetime value.",
                    },
                ],
            },
            {
                "id": "cap5_development_esg",
                "code": "Ch. 5",
                "title": "Development Economics, Social CBA & African ESG",
                "subtitle": "GVA (VAB), Import Substitution (IMI/SCR), ENPV/EIRR, SROI & IFC/King IV Standards",
                "curriculum_alignment": "AfDB Appraisal Guidelines · IFC Performance Standards PS1–PS8 · King IV Code",
                "summary": (
                    "Bridges private corporate appraisal with macroeconomic impact and sustainability metrics required by DFIs "
                    "(AfDB, IFC, DBSA, BDA), sovereign ministries, and ESG institutional investors."
                ),
                "topics": [
                    {
                        "id": "vab_imi_fx",
                        "title": "5.1 Gross Value Added (GVA) & Net Foreign Exchange Savings",
                        "formula": "GVA = Gross_Payroll + Net_Taxes + EBITDA   |   Net_FX_Savings = Gross_Import_Substitution − Imported_Inputs",
                        "variables": [
                            {"symbol": "GVA", "meaning": "Direct annual GDP contribution retained inside the host economy."},
                            {"symbol": "IMI / SCR", "meaning": "Import Dependency & Self-Sufficiency ratios tracked in Import Intelligence."},
                        ],
                        "worked_example": {
                            "title": "Import-Substituting Industrial Facility",
                            "inputs": "Gross Import Substitution = 18 M USD; Imported Inputs = 5 M USD; Payroll = 3 M; Taxes = 2 M; EBITDA = 6 M.",
                            "steps": [
                                "1) GVA = 3 + 2 + 6 = 11 M USD/yr",
                                "2) Net FX Savings = 18 − 5 = 13 M USD/yr",
                            ],
                            "result": "GVA = 11 M USD/yr · Net FX Relief = 13 M USD/yr",
                            "interpretation": "Key evidence for central bank priority FX allocation and concessional industrial credit lines.",
                        },
                        "software_module": "/importacoes (IMI Radar) & Reports → Economic Impact (GVA)",
                        "exam_trap": "Counting gross import displacement without deducting imported raw materials overstates balance-of-payments relief.",
                    },
                    {
                        "id": "cba_sroi_esg",
                        "title": "5.2 Economic Cost-Benefit Analysis (ENPV/EIRR), SROI & ESG",
                        "formula": "ENPV = Σ [ (Social_Benefits_t − Shadow_Costs_t) / (1 + SDR)^t ]   |   SROI = PV(Social_Impact) / Total_Investment",
                        "variables": [
                            {"symbol": "SDR", "meaning": "Social Discount Rate (typically 8%–12% real under AfDB/World Bank methodology)."},
                            {"symbol": "Shadow Prices", "meaning": "Adjustments for market distortions, FX scarcity, or structural unemployment."},
                        ],
                        "worked_example": {
                            "title": "Regional PPP Corridor / Rural Electrification",
                            "inputs": "Capital Outlay = 50 M USD; Discounted Social Benefits = 88 M USD at SDR = 10%.",
                            "steps": [
                                "1) ENPV = 88 − 50 = +38 M USD",
                                "2) SROI Ratio = 88 / 50 = 1.76x",
                            ],
                            "result": "ENPV = +38 M USD · SROI = 1.76:1",
                            "interpretation": "Justifies blended-finance viability gap funding (VGF) by DFIs when private standalone IRR is marginal.",
                        },
                        "software_module": "Projects → Public CBA / PPP, SROI & ESG Matrix",
                        "exam_trap": "Discounting public economic externalities at a private commercial nominal WACC rather than real SDR.",
                    },
                ],
            },
            {
                "id": "cap6_instructor_syllabus",
                "code": "Ch. 6",
                "title": "Instructor Guide & 12-Week University Syllabus",
                "subtitle": "Ready-to-Teach Course Schedule with Hands-On ViabilizA+ Computer Labs",
                "curriculum_alignment": "MIT Sloan / SADC & African Finance Curriculum Standard",
                "summary": (
                    "Complete semester syllabus enabling professors to adopt ViabilizA+ África as a standard teaching laboratory "
                    "alongside textbook theory."
                ),
                "topics": [
                    {
                        "id": "lab_protocol",
                        "title": "6.1 4-Step Academic Lab Workflow",
                        "formula": "Live Market Data (/mercados) → Financial Modeling (/projects or /ipo) → Stochastic Risk → Academic Report (Student vs. Instructor)",
                        "variables": [
                            {"symbol": "Student Edition", "meaning": "Exports full worked case workbook while hiding solution keys."},
                            {"symbol": "Instructor Edition", "meaning": "Includes full numerical solutions, grading rubric, and exam traps."},
                        ],
                        "worked_example": {
                            "title": "Recommended Term Capstone Structure",
                            "inputs": "Teams of 3 students pick 1 listed peer group in /mercados and model 1 investment or IPO mandate.",
                            "steps": [
                                "1) Pull sovereign Rf and equity peer multiples from ViabilizA+ Markets",
                                "2) Build base DCF + 10,000 Monte Carlo trials + Real Options overlay",
                                "3) Submit Student Academic PDF + auditable Excel workbook",
                            ],
                            "result": "100% reproducible SHA-256 verified grading pack.",
                            "interpretation": "Shifts classroom time from spreadsheet syntax debugging to strategic financial reasoning.",
                        },
                        "software_module": "Manual Academia Header Button + Reports → Academic Edition",
                        "exam_trap": "Accepting default template assumptions without country/sector calibration.",
                    },
                ],
            },
        ],
        "syllabus_weeks": [
            {"week": "Wk 1–2", "theme": "Time Value of Money, CAPEX, Initial NWC & Cash Conversion Cycle", "lab": "Set up a venture in /projects and verify I₀ + NWC₀"},
            {"week": "Wk 3–4", "theme": "IFRS/PGC Statements, EBITDA, CFADS & FCFF vs. FCFE", "lab": "Import historical financials and reconcile FCFF"},
            {"week": "Wk 5", "theme": "Capital Budgeting Rules: NPV, IRR, MIRR, Discounted Payback & PI", "lab": "Rank competing projects under capital rationing"},
            {"week": "Wk 6", "theme": "Debt Sizing, SAC vs. Annuity Schedules, DSCR & LLCR", "lab": "Test grace periods and DSCR >= 1.25x covenants"},
            {"week": "Wk 7–8", "theme": "Sovereign CAPM, Hamada Beta, Damodaran CRP, Fisher & WACC", "lab": "Pull sovereign yields in /mercados & reconcile USD vs. LCY"},
            {"week": "Wk 9", "theme": "Tornado Sensitivity, Monte Carlo Simulation, VaR & CVaR", "lab": "Run 10,000 correlated trials & measure P(NPV > 0)"},
            {"week": "Wk 10", "theme": "Real Options (Black-Scholes-Merton) for Staged Infrastructure", "lab": "Price Phase-2 expansion flexibility beyond static DCF"},
            {"week": "Wk 11", "theme": "Corporate Valuation & IPOs: DCF, Multiples, SOTP & Fintech Metrics", "lab": "Inject BODIVA/JSE peers into /ipo & build Football Field"},
            {"week": "Wk 12", "theme": "Development Economics: GVA, Social CBA (ENPV), SROI & ESG", "lab": "Present capstone Academic PDF & Investor Pitch Deck"},
        ],
        "bibliography": [
            "Brealey, R. A., Myers, S. C., & Allen, F. — Principles of Corporate Finance (McGraw-Hill / MIT 15.401 Reference).",
            "Damodaran, A. — Investment Valuation & Country Risk Premiums in Emerging Markets (Wiley / NYU Stern).",
            "MIT OpenCourseWare — 15.401 Finance Theory I & 15.415 Finance Theory II (Corporate Finance, CAPM & Real Options).",
            "African Development Bank (AfDB) & IFC — Economic Analysis of Projects & Performance Standards (PS1–PS8).",
            "BODIVA / CMC / BNA — Angola Equity & Debt Market Regulations and PGC Decree 82/01.",
            "JSE & IoDSA — King IV Report on Corporate Governance for South Africa & Full IFRS Standards.",
        ],
    }


def _build_fr_manual() -> dict[str, Any]:
    return {
        "edition": "Édition Universitaire & Enseignants 2026 · v2.0",
        "language": "fr",
        "title": "Manuel Didactique ViabilizA+ Academia",
        "subtitle": "Guide de Référence Mathématique, Financier et Économétrique aligné sur le MIT et les Grandes Universités Africaines",
        "audience": "Enseignants-Chercheurs, Chercheurs, Étudiants Licence/Master/MBA, Analystes Bancaires & Conseillers Financiers.",
        "alignment_badges": [
            "MIT Sloan 15.401 / 15.415",
            "UCT · Wits · Lagos Business School",
            "UAN / UCAN (Angola) · UEM (Mozambique)",
            "BNA · BODIVA · JSE King IV · SFI · BAD",
        ],
        "chapters": [
            {
                "id": "cap1_viability",
                "code": "Ch. 1",
                "title": "Fondements de Faisabilité & Financement de Projet",
                "subtitle": "Investissement Global (I₀), BFR, FCFF vs. FCFE, VAN, TRI, TRIM, Payback & DSCR",
                "curriculum_alignment": "MIT 15.401 (Finance Theory I) · Brealey, Myers & Allen (Ch. 5–6) · UCT / Wits",
                "summary": (
                    "Établit les fondations algébriques rigoureuses du choix d'investissement et du financement de projet bancable en Afrique, "
                    "en distinguant le résultat comptable d'engagement (IFRS/PGC/SYSCOHADA) de la trésorerie disponible pour investisseurs et prêteurs."
                ),
                "topics": [
                    {
                        "id": "i0_nfm",
                        "title": "1.1 Investissement Initial Global (I₀) & Besoin en Fonds de Roulement Initial (BFR₀)",
                        "formula": "I₀ = CAPEX + BFR₀   |   BFR₀ = (Créances Clients + Stocks − Dettes Fournisseurs)",
                        "variables": [
                            {"symbol": "I₀", "meaning": "Décaissement total au Jour 0 requis pour lancer l'exploitation commerciale."},
                            {"symbol": "CAPEX", "meaning": "Dépenses d'investissement en immobilisations corporelles et incorporelles."},
                            {"symbol": "BFR₀", "meaning": "Besoin en Fonds de Roulement initial nécessaire pour financer le cycle d'exploitation (DSO + DIO − DPO)."},
                        ],
                        "worked_example": {
                            "title": "Cas Pratique (Unité Agro-Industrielle — SADC)",
                            "inputs": "CAPEX usine = 4,2 M USD ; Stocks initiaux + Créances = 0,95 M USD ; Dettes fournisseurs = 0,35 M USD.",
                            "steps": [
                                "1) BFR₀ = 0,95 − 0,35 = 0,60 M USD",
                                "2) I₀ = 4,20 + 0,60 = 4,80 M USD",
                            ],
                            "result": "I₀ = 4,80 M USD",
                            "interpretation": "Ne lever que 4,20 M USD expose le projet à une rupture de liquidité dès les 90 premiers jours d'activité.",
                        },
                        "software_module": "Projets → Budget & Hypothèses Financières (BFR/CAPEX)",
                        "exam_trap": "Piège classique d'examen : omettre BFR₀ à t=0 ou oublier la récupération du BFR en fin d'horizon.",
                    },
                    {
                        "id": "fcff_vs_fcfe",
                        "title": "1.2 Résultat Net Comptable vs. CFADS, FCFF & FCFE",
                        "formula": "FCFF = EBIT·(1 − T) + D&A − CAPEX − ΔBFR   |   CFADS = EBITDA − Impôts_Cash − ΔBFR",
                        "variables": [
                            {"symbol": "FCFF", "meaning": "Flux de trésorerie disponible pour l'entreprise (désendetté) revenant à tous les apporteurs de capitaux."},
                            {"symbol": "CFADS", "meaning": "Flux de trésorerie disponible pour le service de la dette avant remboursement du principal et des intérêts."},
                            {"symbol": "D&A", "meaning": "Dotations aux amortissements et provisions réintégrées car sans sortie de trésorerie."},
                            {"symbol": "FCFE", "meaning": "Flux de trésorerie disponible pour les actionnaires = FCFF − Intérêts·(1 − T) + Emprunt_Net."},
                        ],
                        "worked_example": {
                            "title": "Cas Pratique (Terminal Logistique Portuaire — Walvis Bay / Lobito)",
                            "inputs": "EBITDA = 20 M USD ; D&A = 4 M ; Taux IS = 25% ; CAPEX de maintien = 3 M ; ΔBFR = 1,5 M.",
                            "steps": [
                                "1) EBIT = 20 − 4 = 16 M USD",
                                "2) NOPAT = 16 × (1 − 0,25) = 12 M USD",
                                "3) FCFF = 12 + 4 − 3 − 1,5 = 11,5 M USD",
                            ],
                            "result": "FCFF = 11,5 M USD",
                            "interpretation": "Les frais financiers sont exclus du FCFF car le coût de la dette après impôt est déjà intégré dans le CMPC (WACC).",
                        },
                        "software_module": "Projets → Analyse Financière (Tableau des Flux de Trésorerie)",
                        "exam_trap": "Double comptage : déduire les intérêts dans les flux tout en actualisant au CMPC (WACC) sous-évalue le projet.",
                    },
                    {
                        "id": "npv_irr_mirr",
                        "title": "1.3 VAN (NPV), TRI (IRR), TRIM (MIRR) & Indice de Profitabilité (IP)",
                        "formula": "VAN = −I₀ + Σ [ FCFF_t / (1 + CMPC)^t ]   |   IP = (VAN + I₀) / I₀",
                        "variables": [
                            {"symbol": "VAN", "meaning": "Valeur Actuelle Nette en unités monétaires au-delà du taux d'actualisation ajusté du risque."},
                            {"symbol": "TRI", "meaning": "Taux de Rentabilité Interne tel que VAN(TRI) = 0 (résolu par dichotomie bornée)."},
                            {"symbol": "TRIM", "meaning": "TRI Modifié supposant le réinvestissement des flux positifs au CMPC (résout les cas à TRI multiples)."},
                            {"symbol": "IP", "meaning": "Valeur actuelle créée par unité monétaire investie (accepter si IP > 1,0x)."},
                        ],
                        "worked_example": {
                            "title": "Rationnement du Capital (JSE / SADC)",
                            "inputs": "I₀ = 100 M ZAR ; CMPC = 14% ; Valeur Actuelle des FCFF futurs = 132 M ZAR.",
                            "steps": [
                                "1) VAN = −100 + 132 = +32 M ZAR",
                                "2) IP = 132 / 100 = 1,32x",
                            ],
                            "result": "VAN = +32 M ZAR · IP = 1,32x",
                            "interpretation": "Sous contrainte budgétaire stricte, classer les projets compatibles selon l'IP maximise la VAN totale.",
                        },
                        "software_module": "financial_math.py (npv, irr, mirr, profitability_index)",
                        "exam_trap": "Les flux non conventionnels avec plusieurs changements de signe (ex. : remise en état minière) génèrent plusieurs TRI ; privilégier VAN et TRIM.",
                    },
                    {
                        "id": "dscr_debt_schedules",
                        "title": "1.4 Couverture du Service de la Dette (DSCR, LLCR) & Tableaux d'Amortissement",
                        "formula": "DSCR_t = CFADS_t / (Principal_t + Intérêts_t)   |   LLCR = VA(CFADS_t) / Dette_Initiale",
                        "variables": [
                            {"symbol": "DSCR", "meaning": "Ratio de couverture bancaire ; les IFD africaines et banques commerciales exigent un DSCR >= 1,20x–1,30x."},
                            {"symbol": "SAC", "meaning": "Amortissement constant du capital avec charge d'intérêts décroissante."},
                            {"symbol": "Annuité (Price)", "meaning": "Échéance totale constante combinant intérêts élevés au début et amortissement croissant."},
                        ],
                        "worked_example": {
                            "title": "Test de Covenant Bancaire (BAD / Prêteur Commercial)",
                            "inputs": "CFADS Année 1 = 9,6 M USD ; Principal = 5,0 M USD ; Intérêts = 3,0 M USD.",
                            "steps": [
                                "1) Service Total de la Dette = 5,0 + 3,0 = 8,0 M USD",
                                "2) DSCR Année 1 = 9,6 / 8,0 = 1,20x",
                            ],
                            "result": "DSCR = 1,20x",
                            "interpretation": "Un projet peut afficher une VAN positive sur 10 ans tout en faisant défaut à l'Année 1 si DSCR < 1,0x sans différé d'amortissement.",
                        },
                        "software_module": "Projets → Financement par Dette & Portail Prêteur",
                        "exam_trap": "Utiliser l'EBITDA au lieu du CFADS surestime la capacité d'endettement en ignorant l'impôt sur les sociétés.",
                    },
                ],
            },
            {
                "id": "cap2_capm",
                "code": "Ch. 2",
                "title": "Coût du Capital, MEDAF Souverain & Parité Macroéconomique Africaine",
                "subtitle": "Prime de Risque Pays (Damodaran), Bêta de Hamada, Parité de Fisher & CMPC",
                "curriculum_alignment": "Damodaran Investment Valuation · MIT 15.401 · SARB / BNA / SEC Nigeria",
                "summary": (
                    "Modélise le coût d'opportunité du capital sur les marchés émergents africains en intégrant la prime de risque pays (CRP), "
                    "l'ajustement de levier (Hamada), la parité d'inflation de Fisher et les rendements obligataires souverains."
                ),
                "topics": [
                    {
                        "id": "capm_crp",
                        "title": "2.1 MEDAF Ajusté au Risque Souverain (CRP) & Bêta Endetté de Hamada",
                        "formula": "K_e(USD) = R_f + β_L · ERP + CRP   |   β_L = β_U · [ 1 + (1 − T)·(D / E) ]",
                        "variables": [
                            {"symbol": "R_f", "meaning": "Taux sans risque de référence (Bon du Trésor US 10 ans en USD ou obligations souveraines locales dans ViabilizA+ Markets)."},
                            {"symbol": "β_U / β_L", "meaning": "Bêta des actifs (désendetté) et bêta des fonds propres (endetté) ajusté du bouclier fiscal D/E."},
                            {"symbol": "ERP / CRP", "meaning": "Prime de risque actions d'un marché mature (~5,0%) plus prime de risque souverain pays."},
                        ],
                        "worked_example": {
                            "title": "Coût des Fonds Propres en USD pour une Entreprise Angolaise / SADC",
                            "inputs": "R_f(USD) = 4,25% ; β_U = 0,95 ; D/E = 0,50 ; IS = 25% ; ERP = 5,0% ; CRP = 6,80%.",
                            "steps": [
                                "1) β_L = 0,95 × [1 + 0,75 × 0,50] = 1,306",
                                "2) K_e(USD) = 4,25% + 1,306 × 5,00% + 6,80% = 17,58%",
                            ],
                            "result": "K_e(USD) = 17,58%",
                            "interpretation": "Rendement minimal en USD exigé par les actionnaires pour couvrir les risques opérationnel, financier et souverain.",
                        },
                        "software_module": "ViabilizA+ Markets (Rendements Souverains) & /ipo (Onglet MEDAF)",
                        "exam_trap": "Appliquer directement le bêta observé d'un pair coté sur la JSE sans le désendetter puis ré-endetter à la structure cible.",
                    },
                    {
                        "id": "fisher_wacc",
                        "title": "2.2 Parité de Fisher (Devise Locale vs. USD) & CMPC (WACC)",
                        "formula": "(1 + K_LCY) = (1 + K_USD) · (1 + π_LCY) / (1 + π_USD)   |   CMPC = K_e·(E/V) + K_d·(1 − T)·(D/V)",
                        "variables": [
                            {"symbol": "π_LCY / π_USD", "meaning": "Inflation attendue à long terme en devise locale (AOA/ZAR/MZN/XOF) vs. USD."},
                            {"symbol": "K_d·(1 − T)", "meaning": "Coût de la dette après impôt intégrant l'économie fiscale liée aux intérêts."},
                            {"symbol": "E/V, D/V", "meaning": "Pondérations cibles en valeur de marché totalisant 100%."},
                        ],
                        "worked_example": {
                            "title": "Coût des Fonds Propres Nominal en Devise Locale & CMPC",
                            "inputs": "K_e(USD) = 17,58% ; π_LCY = 14,0% ; π_USD = 2,5% ; K_d = 21% ; T = 25% ; E/V = 65% ; D/V = 35%.",
                            "steps": [
                                "1) K_e(LCY) = [(1,1758 × 1,14) / 1,025] − 1 = 30,77%",
                                "2) K_d après impôt = 21% × 0,75 = 15,75%",
                                "3) CMPC = (30,77% × 0,65) + (15,75% × 0,35) = 25,51%",
                            ],
                            "result": "CMPC Nominal Local = 25,51%",
                            "interpretation": "Règle d'or : toujours apparier des flux nominaux en devise locale avec un taux d'actualisation nominal dans la même devise.",
                        },
                        "software_module": "ipo_valuation_engine.py (_compute_wacc_capm) & academic_didactic.py",
                        "exam_trap": "Incohérence de devise : actualiser des flux en devise locale à forte inflation avec un taux USD bas gonfle artificiellement la VAN.",
                    },
                ],
            },
            {
                "id": "cap3_risk_real_options",
                "code": "Ch. 3",
                "title": "Risque Quantitatif, Économétrie & Options Réelles",
                "subtitle": "Sensibilité Tornado, Monte-Carlo (Cholesky), VaR/CVaR & Black-Scholes-Merton",
                "curriculum_alignment": "MIT 15.415 (Finance Theory II) · Black-Scholes-Merton · Hull / Copeland-Antikarov",
                "summary": (
                    "Dépasse le scénario central déterministe : modélise le risque stochastique conjoint par simulation Monte-Carlo et valorise "
                    "la flexibilité managériale (report, expansion, abandon) via les Options Réelles."
                ),
                "topics": [
                    {
                        "id": "sensitivity_monte_carlo",
                        "title": "3.1 Sensibilité Déterministe vs. Monte-Carlo & VaR / CVaR",
                        "formula": "P(VAN > 0) = (1/N) · Σ I(VAN_i > 0)   |   CVaR_α = E[ VAN | VAN ≤ VaR_α ]",
                        "variables": [
                            {"symbol": "N", "meaning": "Nombre de tirages stochastiques (10 000–50 000 itérations corrélées ou indépendantes)."},
                            {"symbol": "VaR_5%", "meaning": "5e percentile de la VAN simulée (pire perte attendue à 95% de confiance)."},
                            {"symbol": "CVaR_5%", "meaning": "Expected Shortfall : moyenne conditionnelle des 5% pires scénarios."},
                        ],
                        "worked_example": {
                            "title": "Analyse Stochastique des Risques (Infrastructure / Mines SADC)",
                            "inputs": "N = 10 000 tirages ; Revenus ~ Triangulaire(-20%, Base, +15%) ; OPEX ~ Normale(μ, σ=8%) ; ρ = -0,30.",
                            "steps": [
                                "1) VAN moyenne = +41,2 M USD ; Médiane = +39,8 M USD",
                                "2) 8 420 tirages positifs → P(VAN > 0) = 84,2%",
                                "3) VaR 5% = −12,4 M USD ; CVaR 5% = −19,8 M USD",
                            ],
                            "result": "P(VAN > 0) = 84,2% | CVaR = −19,8 M USD",
                            "interpretation": "Indique aux comités de crédit non seulement le rendement espéré, mais aussi la sévérité des pertes extrêmes.",
                        },
                        "software_module": "monte_carlo_engine.py & sensitivity_engine.py",
                        "exam_trap": "Supposer une corrélation nulle entre variables liées (prix des matières premières vs coût de l'énergie) sous-estime le risque de queue.",
                    },
                    {
                        "id": "real_options_bsm",
                        "title": "3.2 Options Réelles (Black-Scholes-Merton) dans les Projets Phasés",
                        "formula": "C = S₀·N(d₁) − K·e^(−rT)·N(d₂)   |   d₁ = [ln(S₀/K) + (r + σ²/2)T] / (σ√T)   |   d₂ = d₁ − σ√T",
                        "variables": [
                            {"symbol": "S₀", "meaning": "Valeur actuelle des flux opérationnels attendus de la phase d'expansion sous-jacente."},
                            {"symbol": "K", "meaning": "CAPEX d'exercice requis pour déclencher l'expansion Phase 2."},
                            {"symbol": "σ", "meaning": "Volatilité annualisée des flux de l'actif sous-jacent (25%–55%)."},
                            {"symbol": "T, r", "meaning": "Durée jusqu'à l'échéance (années) et taux sans risque continu."},
                        ],
                        "worked_example": {
                            "title": "Option d'Expansion Solaire Modulaire (Namibie / Angola)",
                            "inputs": "S₀ = 48 M USD ; K = 50 M USD ; T = 3 ans ; r = 4,5% ; σ = 35% par an.",
                            "steps": [
                                "1) VAN statique = 48 − 50 = −2,0 M USD (rejetée naïvement par un DCF statique)",
                                "2) σ√T = 0,6062 ; d₁ = +0,460 ; d₂ = −0,146 → N(d₁)=0,677, N(d₂)=0,442",
                                "3) Valeur du Call C = 48×0,677 − 50×e^(−0,135)×0,442 = +13,18 M USD",
                            ],
                            "result": "Valeur Stratégique de l'Option = +13,18 M USD",
                            "interpretation": "Une incertitude plus élevée abaisse le DCF statique mais AUGMENTE la valeur d'option car la direction n'étend que dans les scénarios favorables.",
                        },
                        "software_module": "Projets → Risques & Options Réelles (MIT Black-Scholes)",
                        "exam_trap": "Utiliser un DCF rigide « maintenant ou jamais » pour écarter des concessions phasées ou des usines modulaires.",
                    },
                ],
            },
            {
                "id": "cap4_valuation_ipo",
                "code": "Ch. 4",
                "title": "Évaluation d'Entreprise, M&A & Marchés de Capitaux (IPO)",
                "subtitle": "DCF à 2 Phases, Multiples Comparables, ANR (NAV), SOTP, Football Field & Unit Economics Fintech",
                "curriculum_alignment": "MIT 15.401 / Banque d'Affaires / Standards Big Four · BODIVA · JSE · NGX · CSE",
                "summary": (
                    "Méthodologie institutionnelle complète de valorisation en fonds propres utilisée par les banques d'affaires pour les opérations de M&A et les introductions en bourse africaines."
                ),
                "topics": [
                    {
                        "id": "dcf_terminal_value",
                        "title": "4.1 DCF Multi-Phases & Valeur Terminale (Gordon vs. Multiple de Sortie)",
                        "formula": "VE = Σ [FCFF_t / (1+CMPC)^t] + VT / (1+CMPC)^n   |   VT_Gordon = FCFF_n·(1+g) / (CMPC − g)",
                        "variables": [
                            {"symbol": "VE", "meaning": "Valeur d'Entreprise avant déduction de la Dette Nette."},
                            {"symbol": "Equity Value", "meaning": "VE − Dette Totale + Trésorerie & Équivalents."},
                            {"symbol": "g", "meaning": "Taux de croissance perpétuelle (strictement borné par g < CMPC et croissance du PIB nominal à long terme)."},
                        ],
                        "worked_example": {
                            "title": "Valorisation IPO sur une Bourse Africaine",
                            "inputs": "Σ VA(FCFF₁..₅) = 180 M USD ; FCFF₅ = 55 M ; EBITDA₅ = 82 M ; CMPC = 19% ; g = 4% ; Multiple Sortie = 5,5x ; Dette Nette = −20 M.",
                            "steps": [
                                "1) VA(VT_Gordon) = [55×1,04 / 0,15] / 1,19⁵ = 159,8 M USD",
                                "2) VA(VT_Sortie) = (82 × 5,5) / 1,19⁵ = 189,0 M USD → Moyenne VA(VT) = 174,4 M",
                                "3) VE = 354,4 M USD → Equity Value = 354,4 − (−20) = 374,4 M USD",
                            ],
                            "result": "Valeur des Fonds Propres = 374,4 M USD",
                            "interpretation": "Combiner croissance de Gordon et multiple de sortie ancre le Football Field face à la sensibilité terminale.",
                        },
                        "software_module": "/ipo → Onglet DCF, Multiples, ANR & SOTP",
                        "exam_trap": "Fixer g >= CMPC produit des valeurs terminales infinies ou négatives.",
                    },
                    {
                        "id": "multiples_sotp",
                        "title": "4.2 Multiples Comparables, ANR (NAV) & Somme des Parties (SOTP)",
                        "formula": "VE_Implicite = Médiane(VE/EBITDA)_Pairs × EBITDA   |   PER = Cours / Bénéfice_Net   |   PEG = PER / g%",
                        "variables": [
                            {"symbol": "VE/EBITDA", "meaning": "Multiple neutre à la structure du capital pour pairs industriels, télécoms et distribution."},
                            {"symbol": "P/BV", "meaning": "Multiple Cours/Actif Net Comptable indispensable pour les banques et assureurs (BAI, BFA, ENSA, Standard Bank)."},
                            {"symbol": "ANR / SOTP", "meaning": "Actif Net Réévalué pour holdings immobilières ; Somme des Parties pour conglomérats multi-sectoriels."},
                        ],
                        "worked_example": {
                            "title": "Comparables Boursiers en Direct via ViabilizA+ Markets",
                            "inputs": "Pairs bancaires cotés (BAIAAAAA, BFAAAAAA, SBK.JO) : médiane P/BV = 1,65x et PER = 6,31x ; Banque cible : Fonds Propres = 120 M USD, Résultat Net = 28 M USD.",
                            "steps": [
                                "1) Valeur implicite P/BV = 120 × 1,65 = 198,0 M USD",
                                "2) Valeur implicite PER = 28 × 6,31 = 176,7 M USD",
                            ],
                            "result": "Fourchette de Valorisation Comparable : 176,7 M – 198,0 M USD",
                            "interpretation": "Les institutions financières doivent être valorisées par PER, P/BV et modèles de dividendes plutôt que par VE/EBITDA.",
                        },
                        "software_module": "ViabilizA+ Markets (/mercados) → Envoyer Pairs vers /ipo",
                        "exam_trap": "Appliquer VE/EBITDA à des banques commerciales dont les dépôts clients sont des passifs d'exploitation et non de la dette financière.",
                    },
                    {
                        "id": "fintech_unit_economics",
                        "title": "4.3 Économie Unitaire Fintech & Numérique (LTV, CAC, Attrition & Stickiness)",
                        "formula": "LTV = (ARPU · Marge_Brute%) / Churn_Mensuel   |   Payback_CAC = CAC / (ARPU · Marge_Brute%)",
                        "variables": [
                            {"symbol": "DAU / MAU", "meaning": "Ratio d'engagement mesurant l'usage quotidien parmi les utilisateurs actifs mensuels."},
                            {"symbol": "ARPU", "meaning": "Revenu moyen mensuel par utilisateur actif."},
                            {"symbol": "LTV / CAC", "meaning": "Référentiel institutionnel cible >= 3,0x."},
                        ],
                        "worked_example": {
                            "title": "Fintech de Paiement Mobile (Angola / Nigeria)",
                            "inputs": "ARPU = 15 USD/mois ; Marge Brute = 70% ; Churn mensuel = 2,5% ; CAC = 48 USD.",
                            "steps": [
                                "1) Contribution brute/mois = 15 × 0,70 = 10,50 USD",
                                "2) LTV = 10,50 / 0,025 = 420 USD",
                                "3) LTV/CAC = 420 / 48 = 8,75x | Payback = 4,6 mois",
                            ],
                            "result": "LTV/CAC = 8,75x · Payback = 4,6 mois",
                            "interpretation": "Démontre une économie d'acquisition client évolutive adaptée aux investisseurs institutionnels.",
                        },
                        "software_module": "/ipo → Onglet Historique 3–5 Ans & Économie Unitaire Fintech",
                        "exam_trap": "Calculer la LTV à partir du chiffre d'affaires brut (ARPU) au lieu de la marge brute surestime la valeur vie client.",
                    },
                ],
            },
            {
                "id": "cap5_development_esg",
                "code": "Ch. 5",
                "title": "Économie du Développement, CBA Sociale & ESG Africain",
                "subtitle": "VAB (GVA), Substitution aux Importations (IMI/SCR), ENPV/EIRR, SROI & Normes SFI/King IV",
                "curriculum_alignment": "Lignes Directrices BAD · Normes de Performance SFI PS1–PS8 · Code King IV",
                "summary": (
                    "Relie l'évaluation privée d'entreprise aux impacts macroéconomiques et de durabilité exigés par les IFD "
                    "(BAD, SFI, DBSA, BDA), les ministères et les investisseurs institutionnels ESG."
                ),
                "topics": [
                    {
                        "id": "vab_imi_fx",
                        "title": "5.1 Valeur Ajoutée Brute (VAB) & Économies Nettes de Devises",
                        "formula": "VAB = Masse_Salariale_Brute + Impôts_Nets + EBITDA   |   Économies_Nettes_FX = Subst_Importations − Intrants_Importés",
                        "variables": [
                            {"symbol": "VAB", "meaning": "Contribution annuelle directe au PIB retenue dans l'économie hôte."},
                            {"symbol": "IMI / SCR", "meaning": "Ratios de dépendance aux importations et d'autosuffisance suivis dans le Radar Importations."},
                        ],
                        "worked_example": {
                            "title": "Unité Industrielle de Substitution aux Importations",
                            "inputs": "Substitution brute d'importations = 18 M USD ; Intrants importés = 5 M USD ; Salaires = 3 M ; Impôts = 2 M ; EBITDA = 6 M.",
                            "steps": [
                                "1) VAB = 3 + 2 + 6 = 11 M USD/an",
                                "2) Économies Nettes de Devises = 18 − 5 = 13 M USD/an",
                            ],
                            "result": "VAB = 11 M USD/an · Allègement Devises = 13 M USD/an",
                            "interpretation": "Preuve déterminante pour l'allocation prioritaire de devises par la banque centrale et les lignes de crédit concessionnelles.",
                        },
                        "software_module": "/importacoes (Radar IMI) & Rapports → Impact Économique (VAB)",
                        "exam_trap": "Compter le remplacement brut d'importations sans déduire les matières premières importées surestime le gain net en devises.",
                    },
                    {
                        "id": "cba_sroi_esg",
                        "title": "5.2 Analyse Coûts-Avantages Économique (ENPV/EIRR), SROI & ESG",
                        "formula": "ENPV = Σ [ (Bénéfices_Sociaux_t − Coûts_Fictifs_t) / (1 + SDR)^t ]   |   SROI = VA(Impact_Social) / Investissement_Total",
                        "variables": [
                            {"symbol": "SDR", "meaning": "Taux d'actualisation social (généralement 8%–12% réel selon BAD/Banque Mondiale)."},
                            {"symbol": "Prix Fictifs", "meaning": "Ajustements pour distorsions de marché, rareté des devises ou chômage structurel."},
                        ],
                        "worked_example": {
                            "title": "Corridor PPP Régional / Électrification Rurale",
                            "inputs": "Investissement = 50 M USD ; Bénéfices sociaux actualisés = 88 M USD à SDR = 10%.",
                            "steps": [
                                "1) ENPV = 88 − 50 = +38 M USD",
                                "2) Ratio SROI = 88 / 50 = 1,76x",
                            ],
                            "result": "ENPV = +38 M USD · SROI = 1,76:1",
                            "interpretation": "Justifie les subventions d'équilibre (VGF) des IFD lorsque le TRI financier privé seul reste limite.",
                        },
                        "software_module": "Projets → CBA Public / PPP, SROI & Matrice ESG",
                        "exam_trap": "Actualiser des externalités économiques publiques à un CMPC nominal commercial privé plutôt qu'au SDR réel.",
                    },
                ],
            },
            {
                "id": "cap6_instructor_syllabus",
                "code": "Ch. 6",
                "title": "Guide de l'Enseignant & Syllabus Universitaire sur 12 Semaines",
                "subtitle": "Programme Prêt à Enseigner avec Travaux Pratiques sur ViabilizA+",
                "curriculum_alignment": "MIT Sloan / Standard Universitaire Finance SADC & Afrique",
                "summary": (
                    "Programme semestriel complet permettant aux professeurs d'adopter ViabilizA+ África comme laboratoire d'enseignement "
                    "en complément de la théorie académique."
                ),
                "topics": [
                    {
                        "id": "lab_protocol",
                        "title": "6.1 Protocole de Laboratoire Académique en 4 Étapes",
                        "formula": "Données de Marché (/mercados) → Modélisation (/projects ou /ipo) → Risque Stochastique → Rapport Académique (Étudiant vs. Enseignant)",
                        "variables": [
                            {"symbol": "Édition Étudiant", "meaning": "Exporte le cas complet et les formules tout en masquant le corrigé."},
                            {"symbol": "Édition Enseignant", "meaning": "Inclut les solutions numériques complètes, la grille de notation et les pièges d'examen."},
                        ],
                        "worked_example": {
                            "title": "Structure Recommandée pour le Projet de Fin de Semestre",
                            "inputs": "Des équipes de 3 étudiants sélectionnent 1 groupe de pairs cotés dans /mercados et modélisent 1 mandat d'investissement ou d'IPO.",
                            "steps": [
                                "1) Extraire le taux souverain Rf et les multiples comparables depuis ViabilizA+ Markets",
                                "2) Construire le DCF de base + 10 000 tirages Monte-Carlo + Options Réelles",
                                "3) Remettre le PDF Académique Étudiant + classeur Excel auditable",
                            ],
                            "result": "Dossier de notation 100% reproductible vérifié par empreinte SHA-256.",
                            "interpretation": "Déplace le temps de cours du débogage de formules vers le raisonnement financier stratégique.",
                        },
                        "software_module": "Bouton Manuel Academia + Rapports → Édition Académique",
                        "exam_trap": "Accepter les hypothèses par défaut du modèle sans recalibrage selon le pays et le secteur.",
                    },
                ],
            },
        ],
        "syllabus_weeks": [
            {"week": "Sem. 1–2", "theme": "Valeur Temps de l'Argent, CAPEX, BFR Initial & Cycle de Trésorerie", "lab": "Créer un projet dans /projects et vérifier I₀ + BFR₀"},
            {"week": "Sem. 3–4", "theme": "États Financiers IFRS/PGC, EBITDA, CFADS & FCFF vs. FCFE", "lab": "Importer les historiques et réconcilier le FCFF"},
            {"week": "Sem. 5", "theme": "Critères de Décision : VAN, TRI, TRIM, Payback Actualisé & IP", "lab": "Classer des projets concurrents sous rationnement du capital"},
            {"week": "Sem. 6", "theme": "Structuration de la Dette, Tableaux SAC vs. Annuités, DSCR & LLCR", "lab": "Tester les différés et les covenants DSCR >= 1,25x"},
            {"week": "Sem. 7–8", "theme": "MEDAF Souverain, Bêta de Hamada, CRP de Damodaran, Fisher & CMPC", "lab": "Extraire les taux souverains dans /mercados & réconcilier USD vs. devise locale"},
            {"week": "Sem. 9", "theme": "Sensibilité Tornado, Simulation Monte-Carlo, VaR & CVaR", "lab": "Lancer 10 000 tirages corrélés & mesurer P(VAN > 0)"},
            {"week": "Sem. 10", "theme": "Options Réelles (Black-Scholes-Merton) pour Infrastructures Phasées", "lab": "Valoriser la flexibilité d'expansion Phase 2 au-delà du DCF statique"},
            {"week": "Sem. 11", "theme": "Évaluation d'Entreprise & IPO : DCF, Multiples, SOTP & Métriques Fintech", "lab": "Injecter des pairs BODIVA/JSE dans /ipo & construire le Football Field"},
            {"week": "Sem. 12", "theme": "Économie du Développement : VAB, CBA Sociale (ENPV), SROI & ESG", "lab": "Présenter le PDF Académique final & le Pitch Deck Investisseur"},
        ],
        "bibliography": [
            "Brealey, R. A., Myers, S. C., & Allen, F. — Principles of Corporate Finance (McGraw-Hill / Référence MIT 15.401).",
            "Damodaran, A. — Investment Valuation & Country Risk Premiums in Emerging Markets (Wiley / NYU Stern).",
            "MIT OpenCourseWare — 15.401 Finance Theory I & 15.415 Finance Theory II (Finance d'Entreprise, MEDAF & Options Réelles).",
            "Banque Africaine de Développement (BAD) & SFI (IFC) — Analyse Économique des Projets & Normes de Performance (PS1–PS8).",
            "BODIVA / CMC / BNA — Réglementation des Marchés Actions et Dette Publique & PGC Angola (Décret 82/01).",
            "JSE & IoDSA — Rapport King IV sur la Gouvernance d'Entreprise en Afrique du Sud & Normes IFRS Complètes.",
        ],
    }
