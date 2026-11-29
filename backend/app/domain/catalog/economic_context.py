"""Contextualização Macroeconómica (Internacional, Produto Mundial, Nacional), VAB, Impacto Económico-Social e Substituição de Importações."""

from __future__ import annotations

from typing import Any

# Multiplicadores de emprego indirecto, taxa de substituição de importações sectorial e narrativas de Produto Mundial
SECTOR_ECONOMIC_PROFILES: dict[str, dict[str, Any]] = {
    "agriculture": {
        "product_name_pt": "Produção Agrícola e Culturas Alimentares",
        "indirect_jobs_mult": 2.8,
        "import_subst_ratio": 0.82,
        "payroll_opex_share": 0.30,
        "world_product_pt": "A procura mundial por produtos agroalimentares cresce de forma sustentada (~3,5%–4,5%/ano), pressionada pela segurança alimentar global, cadeias regionais africanas e valorização de culturas de rendimento.",
        "national_economy_pt": "Em Angola, o sector agroalimentar é prioridade máxima do PDN e do PRODESI para reduzir importações de bens da cesta básica (estimadas em > USD 1,8 mil milhões/ano) e diversificar o PIB não-petrolífero.",
    },
    "agroindustry": {
        "product_name_pt": "Agroindústria e Transformação Alimentar",
        "indirect_jobs_mult": 2.6,
        "import_subst_ratio": 0.85,
        "payroll_opex_share": 0.25,
        "world_product_pt": "O mercado mundial de alimentos processados e embalados expande-se com foco em rastreabilidade, redução de perdas pós-colheita e adição de valor industrial próximo às zonas de produção.",
        "national_economy_pt": "Angola acelera a instalação de unidades agro-industriais para transformar matéria-prima agrícola nacional em farinhas, óleos, conservas e bebidas, poupando divisas escassas e estabilizando preços internos.",
    },
    "livestock": {
        "product_name_pt": "Pecuária, Avicultura e Proteína Animal",
        "indirect_jobs_mult": 2.4,
        "import_subst_ratio": 0.80,
        "payroll_opex_share": 0.24,
        "world_product_pt": "O consumo mundial de proteína animal (carne bovina, suína, frango e ovos) mantém expansão contínua nos mercados emergentes, exigindo eficiência alimentar e biossegurança.",
        "national_economy_pt": "A produção nacional de proteína animal e derivados reduz fortemente a dependência angolana de carne e frango congelados importados, beneficiando de crédito bonificado (Aviso BNA 10/2020 e FADA).",
    },
    "fisheries": {
        "product_name_pt": "Pescas, Aquacultura e Frio Marítimo",
        "indirect_jobs_mult": 2.5,
        "import_subst_ratio": 0.78,
        "payroll_opex_share": 0.32,
        "world_product_pt": "A aquacultura e pesca sustentável representam hoje mais de metade da oferta global de pescado, impulsionadas por cadeias de frio e exportação de alto valor acrescentado.",
        "national_economy_pt": "Com 1.650 km de costa atlântica, Angola promove frotas costeiras, processamento e cadeia de frio para reforçar a segurança alimentar e abrir exportações regionais na SADC.",
    },
    "manufacturing": {
        "product_name_pt": "Indústria Transformadora e Bens Industriais",
        "indirect_jobs_mult": 2.4,
        "import_subst_ratio": 0.76,
        "payroll_opex_share": 0.28,
        "world_product_pt": "As cadeias industriais globais atravessam um ciclo de regionalização (nearshoring), premiando unidades com energia fiável, automação modular e custos logísticos competitivos.",
        "national_economy_pt": "No quadro do PRODESI e ZEE Luanda-Bengo, a indústria transformadora angolana captura incentivos aduaneiros sobre matérias-primas e substitui importações de bens intermédios e de consumo.",
    },
    "energy": {
        "product_name_pt": "Energia Eléctrica e Soluções Renováveis",
        "indirect_jobs_mult": 1.9,
        "import_subst_ratio": 0.70,
        "payroll_opex_share": 0.22,
        "world_product_pt": "O produto mundial de energia solar fotovoltaica e armazenamento atingiu competitividade histórica de LCOE, atraindo capital concessional climático da IFC, AfDB e fundos verdes.",
        "national_economy_pt": "Em Angola, projectos solares e híbridos reduzem o consumo de gasóleo em geradores industriais/rurais e viabilizam zonas económicas com energia previsível e menor pegada de carbono.",
    },
    "construction": {
        "product_name_pt": "Construção Civil, Materiais e Infraestrutura",
        "indirect_jobs_mult": 2.5,
        "import_subst_ratio": 0.72,
        "payroll_opex_share": 0.34,
        "world_product_pt": "O sector global de construção incorpora pré-fabricação, materiais locais de menor carbono e modelos PPP apoiados por bancos multilaterais de desenvolvimento.",
        "national_economy_pt": "O défice infraestrutural e habitacional em Angola sustenta procura contínua por engenharia, pavimentação e materiais nacionais, com forte absorção de mão-de-obra jovem.",
    },
    "transport": {
        "product_name_pt": "Transportes, Logística e Cadeias de Frio",
        "indirect_jobs_mult": 2.1,
        "import_subst_ratio": 0.68,
        "payroll_opex_share": 0.30,
        "world_product_pt": "A logística mundial e o transporte intermodal valorizam rastreabilidade digital, redução de tempos mortos portuários e corredores de exportação integrados.",
        "national_economy_pt": "O Corredor do Lobito e os eixos Luanda–Malange–Lubango reposicionam Angola como plataforma logística da África Austral/Central, elevando a procura por frotas e armazéns.",
    },
    "mining": {
        "product_name_pt": "Recursos Minerais e Extracção Sustentável",
        "indirect_jobs_mult": 2.3,
        "import_subst_ratio": 0.65,
        "payroll_opex_share": 0.28,
        "world_product_pt": "A transição energética global e as infraestruturas impulsionam a procura mundial por minerais críticos, rochas ornamentais e agregados industriais certificados (ESG).",
        "national_economy_pt": "Angola promove a diversificação mineira além dos diamantes (ferro, fosfatos, cobre, rochas ornamentais e inertes), exigindo processamento local e conformidade ambiental IFC.",
    },
    "services": {
        "product_name_pt": "Serviços Corporativos, Saúde, Educação e Turismo",
        "indirect_jobs_mult": 1.7,
        "import_subst_ratio": 0.60,
        "payroll_opex_share": 0.38,
        "world_product_pt": "Os serviços especializados e digitais representam mais de 65% do PIB mundial, crescendo pela externalização B2B, produtividade tecnológica e qualificação do capital humano.",
        "national_economy_pt": "O tecido empresarial angolano expande a contratação local de serviços técnicos, consultoria, manutenção, turismo e formação, retendo divisas que antes saíam para o exterior.",
    },
}


def _sector_profile(sector: str) -> dict[str, Any]:
    raw = (sector or "services").lower().strip()
    if raw in SECTOR_ECONOMIC_PROFILES:
        return SECTOR_ECONOMIC_PROFILES[raw]
    if raw in ("tourism", "technology", "health", "education", "retail", "real_estate"):
        return SECTOR_ECONOMIC_PROFILES["services"]
    return SECTOR_ECONOMIC_PROFILES["services"]


def compute_economic_impact_metrics(
    *,
    sector: str,
    product_name: str,
    cash_flows: dict[str, Any] | None,
    indicators_summary: dict[str, Any] | None,
    cost_items: list[dict[str, Any]] | None,
    bankable_diagnostics: dict[str, Any] | None,
    exchange_rate: float = 1.0,
) -> dict[str, Any]:
    """Calcula VAB, Impacto Económico-Social, Contribuição Fiscal e Substituição de Importações (SSoT)."""
    cf = cash_flows or {}
    s = indicators_summary or {}
    diag = bankable_diagnostics or {}
    oper = diag.get("operational") or {}
    esg = diag.get("esg") or {}
    prof = _sector_profile(sector)

    def _f(v: Any, default: float = 0.0) -> float:
        try:
            return float(v) if v is not None else default
        except (TypeError, ValueError):
            return default

    yrs = cf.get("years") or []
    horizon = max([int(y) for y in yrs if isinstance(y, (int, float)) and int(y) >= 1] or [5])

    def _op_series(key: str) -> list[float]:
        arr = cf.get(key) or []
        if not isinstance(arr, list):
            return [0.0] * horizon
        trimmed = arr[1:] if len(arr) == horizon + 1 else arr[:horizon]
        return [_f(x) for x in trimmed]

    revs = _op_series("revenue")
    opex = _op_series("opex")
    ebitda = _op_series("ebitda")
    taxes = _op_series("tax")

    total_rev = sum(revs)
    total_opex = sum(opex)
    total_ebitda = sum(ebitda)
    total_corp_tax = sum(taxes)

    # Massa salarial estimada a partir do OPEX (parcela mão-de-obra sectorial SSoT)
    payroll_share = float(prof["payroll_opex_share"])
    payroll_series = [round(ox * payroll_share, 2) for ox in opex]
    total_payroll = sum(payroll_series)
    inss_patronal_total = round(total_payroll * 0.08, 2)
    inss_trabalhador_total = round(total_payroll * 0.03, 2)

    # VAB = EBITDA + Remunerações Brutas + Encargos Patronais INSS (Abordagem Rendimento PGC/INE)
    vab_series = [
        round(ebitda[i] + payroll_series[i] * 1.08, 2)
        for i in range(min(len(ebitda), len(payroll_series)))
    ]
    vab_y1 = vab_series[0] if vab_series else 0.0
    vab_total = sum(vab_series)
    vab_avg_year = vab_total / max(1, len(vab_series))
    vab_over_rev_pct = (vab_total / total_rev * 100.0) if total_rev > 0 else 0.0
    i0 = _f(cf.get("global_investment_i0") or s.get("initial_investment"), 0.0)
    vab_over_i0 = (vab_total / i0) if i0 > 0 else 0.0

    # Empregos Directos & Indirectos
    direct_jobs = int(_f(oper.get("workers_count") or esg.get("jobs_created"), 12))
    mult = float(prof["indirect_jobs_mult"])
    indirect_jobs = max(1, round(direct_jobs * mult))
    total_jobs = direct_jobs + indirect_jobs

    # Substituição de Importações e Poupança Líquida de Divisas
    items = cost_items or []
    capex_total_items = 0.0
    capex_local_items = 0.0
    capex_imp_items = 0.0
    opex_imp_items = 0.0
    for it in items:
        itype = str(it.get("type") or it.get("item_type") or "capex").lower()
        amt = _f(it.get("total") if it.get("total") is not None else it.get("total_amount"), 0.0)
        origin = str(it.get("origin") or "local").lower()
        if itype == "capex":
            capex_total_items += amt
            if "import" in origin or "extern" in origin:
                capex_imp_items += amt
            else:
                capex_local_items += amt
        elif "import" in origin or "extern" in origin:
            opex_imp_items += amt

    if capex_total_items > 0:
        local_capex_pct = round(capex_local_items / capex_total_items * 100.0, 1)
    else:
        local_capex_pct = 55.0
        capex_imp_items = _f(cf.get("capex_initial"), i0) * 0.45

    subst_ratio = float(prof["import_subst_ratio"])
    gross_import_substitution = round(total_rev * subst_ratio, 2)
    # Insumos importados anuais estimados se não detalhados em cost_items
    annual_imp_inputs = opex_imp_items if opex_imp_items > 0 else (total_opex / max(1, horizon)) * 0.25
    total_imported_outflows = round(capex_imp_items + annual_imp_inputs * horizon, 2)
    net_fx_savings = round(gross_import_substitution - total_imported_outflows, 2)
    fx_savings_pct = (net_fx_savings / gross_import_substitution * 100.0) if gross_import_substitution > 0 else 0.0
    fiscal_contribution_total = round(total_corp_tax + inss_patronal_total + inss_trabalhador_total, 2)

    return {
        "sector_label_pt": prof["product_name_pt"],
        "product_focus": product_name or prof["product_name_pt"],
        "international_economy_pt": (
            "A economia mundial atravessa um ciclo de reconfiguração das cadeias produtivas e forte "
            "selectividade no acesso a capital internacional (taxas de juro globais elevadas e foco "
            "em projectos resilientes ao clima). Instituições como a IFC, o Banco Mundial e o AfDB "
            "priorizam investimentos reais que geram emprego formal, cadeias de valor locais e impacto ESG mensurável."
        ),
        "world_product_pt": prof["world_product_pt"],
        "national_economy_pt": prof["national_economy_pt"],
        "horizon_years": horizon,
        "direct_jobs": direct_jobs,
        "indirect_jobs": indirect_jobs,
        "total_jobs": total_jobs,
        "jobs_multiplier": mult,
        "women_pct": _f(esg.get("women_pct"), 35.0),
        "youth_pct": _f(esg.get("youth_pct"), 45.0),
        "vab_year1": vab_y1,
        "vab_avg_year": round(vab_avg_year, 2),
        "vab_total": round(vab_total, 2),
        "vab_over_rev_pct": round(vab_over_rev_pct, 1),
        "vab_over_i0": round(vab_over_i0, 2),
        "payroll_total": round(total_payroll, 2),
        "inss_patronal_total": inss_patronal_total,
        "inss_trabalhador_total": inss_trabalhador_total,
        "corp_tax_total": round(total_corp_tax, 2),
        "fiscal_contribution_total": fiscal_contribution_total,
        "import_subst_ratio_pct": round(subst_ratio * 100.0, 1),
        "local_capex_pct": local_capex_pct,
        "gross_import_substitution": gross_import_substitution,
        "total_imported_outflows": total_imported_outflows,
        "net_fx_savings": net_fx_savings,
        "fx_savings_pct": round(fx_savings_pct, 1),
        "exchange_rate_applied": exchange_rate,
    }
