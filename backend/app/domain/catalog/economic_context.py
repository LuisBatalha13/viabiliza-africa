"""Contextualização Macroeconómica (Internacional, Produto Mundial, Nacional), VAB, Impacto Económico-Social e Substituição de Importações."""

from __future__ import annotations

from typing import Any

from app.domain.catalog.country_packs import get_country_pack
from app.domain.catalog.report_i18n_fr import normalize_report_lang, translate_en_to_fr_report_text, trilingue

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
        "product_name_pt": "Serviços Corporativos e Consultoria Especializada",
        "indirect_jobs_mult": 1.7,
        "import_subst_ratio": 0.60,
        "payroll_opex_share": 0.38,
        "world_product_pt": "Os serviços especializados e digitais representam mais de 65% do PIB mundial, crescendo pela externalização B2B e qualificação do capital humano.",
        "national_economy_pt": "O tecido empresarial africano expande a contratação local de serviços técnicos, engenharia e auditoria, retendo divisas que antes saíam para o exterior.",
    },
    "health": {
        "product_name_pt": "Saúde, Clínicas, Consultórios e Diagnóstico Médico",
        "indirect_jobs_mult": 2.0,
        "import_subst_ratio": 0.74,
        "payroll_opex_share": 0.44,
        "world_product_pt": "A prestação privada e PPP de saúde cresce sustentada pelo envelhecimento demográfico, medicina diagnóstica preventiva e seguros corporativos de saúde.",
        "national_economy_pt": "Clínicas e centros diagnósticos locais reduzem fortemente as evacuações médicas ao exterior (poupança directa de divisas) e ampliam o acesso clínico.",
    },
    "education": {
        "product_name_pt": "Educação, Universidades e Formação Técnico-Profissional",
        "indirect_jobs_mult": 2.1,
        "import_subst_ratio": 0.72,
        "payroll_opex_share": 0.52,
        "world_product_pt": "O ensino superior e técnico em África responde à explosão demográfica juvenil, exigindo laboratórios STEM, ensino híbrido e parcerias universidade-empresa.",
        "national_economy_pt": "Instituições de ensino qualificado retêm estudantes e divisas no continente e elevam a produtividade da força de trabalho industrial e financeira.",
    },
    "roads_bridges": {
        "product_name_pt": "Infraestrutura Rodoviária, Pontes e Corredores de Transporte",
        "indirect_jobs_mult": 3.1,
        "import_subst_ratio": 0.70,
        "payroll_opex_share": 0.28,
        "world_product_pt": "Corredores viários e pontes estruturantes geram elevados retornos económicos sociais (EIRR > 15%) pela redução de custos logísticos e integração de mercados regionais.",
        "national_economy_pt": "Ligações rodoviárias pavimentadas interligam zonas agrícolas aos portos e centros de consumo na SADC/AfCFTA, comprimindo fretes e perdas pós-colheita.",
    },
    "ports_maritime": {
        "product_name_pt": "Portos, Terminais de Contentores e Corredores Marítimos",
        "indirect_jobs_mult": 3.0,
        "import_subst_ratio": 0.75,
        "payroll_opex_share": 0.24,
        "world_product_pt": "Concessões portuárias modernizadas reduzem tempos de estadia de navios, capturam transbordo regional e integram cadeias globais sob normas IMO/ISPS.",
        "national_economy_pt": "Terminais eficientes (ex.: Lobito, Luanda, Durban, Lagos, Mombasa) reduzem sobre-taxas de frete marítimo e desbloqueiam exportações continentais.",
    },
    "airports": {
        "product_name_pt": "Aeroportos, Aviação Civil e Plataformas de Carga Aérea",
        "indirect_jobs_mult": 2.9,
        "import_subst_ratio": 0.68,
        "payroll_opex_share": 0.30,
        "world_product_pt": "Hubs aeroportuários sustentam turismo, investimento estrangeiro e carga perecível de alto valor com receitas aeronáuticas e comerciais combinadas.",
        "national_economy_pt": "A conectividade aérea intra-africana (SAATM) acelera negócios regionais, comércio electrónico e turismo internacional nos mercados emergentes.",
    },
    "water_sanitation": {
        "product_name_pt": "Abastecimento de Água Potável, Saneamento e Utilities",
        "indirect_jobs_mult": 2.4,
        "import_subst_ratio": 0.78,
        "payroll_opex_share": 0.32,
        "world_product_pt": "Projectos de água e saneamento são prioritários para DFIs (AfDB, IFC, Banco Mundial) pelo impacto directo na saúde pública, produtividade urbana e clima.",
        "national_economy_pt": "Redes eficientes de tratamento e redução de perdas (NRW) garantem abastecimento industrial e urbano sustentável.",
    },
    "tourism": {
        "product_name_pt": "Turismo, Hotelaria e Eco-Resorts",
        "indirect_jobs_mult": 2.3,
        "import_subst_ratio": 0.70,
        "payroll_opex_share": 0.36,
        "world_product_pt": "O turismo internacional e corporativo africano cresce acima da média global em segmentos de negócios, natureza e conferências MICE.",
        "national_economy_pt": "Unidades hoteleiras captam divisas de visitantes internacionais e geram forte efeito multiplicador sobre agricultura, transportes e serviços locais.",
    },
    "technology": {
        "product_name_pt": "Tecnologia, Fintech, Cloud e Software Corporativo",
        "indirect_jobs_mult": 2.2,
        "import_subst_ratio": 0.80,
        "payroll_opex_share": 0.48,
        "world_product_pt": "Plataformas SaaS e pagamentos digitais lideram a inclusão financeira e automação empresarial em mercados africanos de rápido crescimento.",
        "national_economy_pt": "Soluções digitais desenvolvidas em África substituem licenciamento de software importado em USD e exportam serviços tecnológicos regionais.",
    },
    "retail": {
        "product_name_pt": "Retalho Moderno, Grossistas e Cadeias de Distribuição",
        "indirect_jobs_mult": 1.9,
        "import_subst_ratio": 0.66,
        "payroll_opex_share": 0.25,
        "world_product_pt": "A formalização do retalho moderno amplia rastreabilidade fiscal, cadeia de frio alimentar e escala para produtores locais.",
        "national_economy_pt": "Centros de distribuição e supermercados integram produtores agrícolas e indústrias nacionais nas prateleiras urbanas.",
    },
    "real_estate": {
        "product_name_pt": "Imobiliário Comercial, Habitacional e Parques Logísticos",
        "indirect_jobs_mult": 2.2,
        "import_subst_ratio": 0.68,
        "payroll_opex_share": 0.22,
        "world_product_pt": "Activos imobiliários institucionais geram rendimentos previsíveis indexados à inflação com procura estrutural em metrópoles africanas.",
        "national_economy_pt": "O crescimento urbano em África impulsiona procura por habitação, escritórios classe A e armazéns logísticos modernos.",
    },
}


def _sector_profile(sector: str) -> dict[str, Any]:
    raw = (sector or "services").lower().strip()
    if raw in SECTOR_ECONOMIC_PROFILES:
        return SECTOR_ECONOMIC_PROFILES[raw]
    return SECTOR_ECONOMIC_PROFILES["services"]


def _f(v: Any, default: float = 0.0) -> float:
    try:
        return float(v) if v is not None else default
    except (TypeError, ValueError):
        return default


def compute_economic_impact_metrics(
    *,
    sector: str,
    product_name: str,
    cash_flows: dict[str, Any] | None,
    indicators_summary: dict[str, Any] | None,
    cost_items: list[dict[str, Any]] | None,
    bankable_diagnostics: dict[str, Any] | None,
    exchange_rate: float = 1.0,
    language: str = "pt",
    country: str = "AO",
) -> dict[str, Any]:
    """Calcula VAB, Impacto Económico-Social, Contribuição Fiscal e Substituição de Importações (SSoT)."""
    cf = cash_flows or {}
    s = indicators_summary or {}
    diag = bankable_diagnostics or {}
    oper = diag.get("operational") or {}
    esg = diag.get("esg") or {}
    prof = _sector_profile(sector)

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

    # Massa salarial & Segurança Social parametrizada pelo Country Pack
    c_pack = get_country_pack(country)
    emp_pct = float(c_pack["payroll_employer_pct"]) / 100.0
    wrk_pct = float(c_pack["payroll_employee_pct"]) / 100.0
    payroll_share = float(prof["payroll_opex_share"])
    payroll_series = [round(ox * payroll_share, 2) for ox in opex]
    total_payroll = sum(payroll_series)
    inss_patronal_total = round(total_payroll * emp_pct, 2)
    inss_trabalhador_total = round(total_payroll * wrk_pct, 2)

    # VAB = EBITDA + Remunerações Brutas + Encargos Patronais (Abordagem Rendimento)
    vab_series = [
        round(ebitda[i] + payroll_series[i] * (1.0 + emp_pct), 2)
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
    # Se há cost_items com origem declarada 100% local, não imputar 25% fictício de importação
    has_opex_items = any(
        str(it.get("type") or it.get("item_type") or "").lower() == "opex"
        for it in items
    )
    annual_imp_inputs = (
        opex_imp_items
        if (opex_imp_items > 0 or has_opex_items)
        else (total_opex / max(1, horizon)) * 0.25
    )
    total_imported_outflows = round(capex_imp_items + annual_imp_inputs * horizon, 2)
    net_fx_savings = round(gross_import_substitution - total_imported_outflows, 2)
    fx_savings_pct = (net_fx_savings / gross_import_substitution * 100.0) if gross_import_substitution > 0 else 0.0
    fiscal_contribution_total = round(total_corp_tax + inss_patronal_total + inss_trabalhador_total, 2)

    lang = normalize_report_lang(language)
    sector_en_map = {
        "agriculture": "Agriculture & Food Crops",
        "agroindustry": "Agro-industry & Food Processing",
        "livestock": "Livestock & Animal Protein",
        "fisheries": "Fisheries, Aquaculture & Cold Chain",
        "manufacturing": "Manufacturing & Industrial Goods",
        "energy": "Power Generation & Renewable Energy",
        "construction": "Civil Construction & Infrastructure",
        "transport": "Transport, Logistics & Cold Chains",
        "mining": "Mining & Mineral Processing",
        "services": "Corporate & Technical Services",
        "health": "Healthcare & Medical Diagnostics",
        "education": "Education & Technical Training",
        "roads_bridges": "Roads, Bridges & Transport Corridors",
        "ports_maritime": "Ports & Maritime Terminals",
        "airports": "Airports, Aviation & Air Cargo",
        "water_sanitation": "Water Supply, Sanitation & Utilities",
        "tourism": "Tourism, Hospitality & Eco-Resorts",
        "technology": "Technology, Fintech & SaaS",
        "retail": "Modern Retail & Distribution",
        "real_estate": "Commercial & Logistics Real Estate",
    }
    sector_fr_map = {
        "agriculture": "Agriculture & Cultures Alimentaires",
        "agroindustry": "Agro-industrie & Transformation Alimentaire",
        "livestock": "Élevage & Protéines Animales",
        "fisheries": "Pêche, Aquaculture & Chaîne du Froid",
        "manufacturing": "Industrie Manufacturière & Biens Industriels",
        "energy": "Production d'Énergie & Énergies Renouvelables",
        "construction": "BTP, Matériaux & Infrastructures",
        "transport": "Transports, Logistique & Chaînes du Froid",
        "mining": "Mines & Traitement des Ressources Minérales",
        "services": "Services aux Entreprises & Conseil Spécialisé",
        "health": "Santé, Cliniques & Diagnostic Médical",
        "education": "Éducation & Formation Technique et Professionnelle",
        "roads_bridges": "Routes, Ponts & Corridors de Transport",
        "ports_maritime": "Ports & Terminaux Maritimes",
        "airports": "Aéroports, Aviation & Fret Aérien",
        "water_sanitation": "Eau Potable, Assainissement & Services Publics",
        "tourism": "Tourisme, Hôtellerie & Éco-Resorts",
        "technology": "Technologie, Fintech & SaaS",
        "retail": "Commerce de Détail Moderne & Distribution",
        "real_estate": "Immobilier Commercial & Parcs Logistiques",
    }
    sec_key = (sector or "services").lower().strip()
    sector_label = trilingue(
        lang,
        prof["product_name_pt"],
        sector_en_map.get(sec_key, prof["product_name_pt"]),
        sector_fr_map.get(sec_key, prof["product_name_pt"]),
    )

    return {
        "sector_label_pt": prof["product_name_pt"],
        "sector_label_fr": sector_fr_map.get(sec_key, sector_label),
        "sector_label": sector_label,
        "product_focus": product_name or sector_label,
        "international_economy_pt": trilingue(
            lang,
            "A economia mundial atravessa um ciclo de reconfiguração das cadeias produtivas e forte "
            "selectividade no acesso a capital internacional (taxas de juro globais elevadas e foco "
            "em projectos resilientes ao clima). Instituições como a IFC, o Banco Mundial e o AfDB "
            "priorizam investimentos reais que geram emprego formal, cadeias de valor locais e impacto ESG mensurável.",
            "The global economy is undergoing supply-chain reconfiguration with strong capital selectivity "
            "(elevated interest rates and strict climate/ESG underwriting). DFIs such as IFC, World Bank, AfDB and UNIDO "
            "prioritize real-economy investments delivering formal jobs, local value chains and measurable ESG impact.",
            "L'économie mondiale traverse un cycle de reconfiguration des chaînes d'approvisionnement marqué par une forte "
            "sélectivité du capital (taux d'intérêt élevés et exigences strictes climat/ESG). Les IFD telles que la SFI (IFC), "
            "la Banque mondiale, la BAD (AfDB) et l'ONUDI privilégient les investissements réels générateurs d'emplois formels, "
            "de chaînes de valeur locales et d'un impact ESG mesurable.",
        ),
        "world_product_pt": trilingue(
            lang,
            prof["world_product_pt"],
            f"Global demand in {sector_label} shows resilient long-term growth driven by regional value-chain integration, "
            "efficiency gains, decarbonization and multilateral development financing.",
            f"La demande mondiale dans le secteur « {sector_label} » affiche une croissance résiliente à long terme, "
            "portée par l'intégration des chaînes de valeur régionales, les gains d'efficacité, la décarbonation et les financements multilatéraux.",
        ),
        "national_economy_pt": trilingue(
            lang,
            (
                prof["national_economy_pt"]
                if (country or "AO").strip().upper() == "AO"
                else (
                    f"Em {c_pack.get('name_pt') or c_pack.get('name') or country}, o sector de {sector_label} integra as prioridades nacionais de "
                    "diversificação económica, substituição de importações, preservação de divisas e "
                    "criação de emprego formal qualificado no espaço africano e SADC."
                )
            ),
            f"Across African and SADC markets, {sector_label} is prioritized to strengthen domestic supply resilience, "
            "replace costly imports, preserve foreign exchange reserves and expand formal skilled employment.",
            f"Sur les marchés africains et de la SADC, le secteur « {sector_label} » est prioritaire pour renforcer la résilience "
            "de l'offre nationale, substituer les importations coûteuses, préserver les réserves de change et développer l'emploi formel qualifié.",
        ),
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


def _compute_irr_bisection(cfs: list[float]) -> float | None:
    """Calcula TIR (%) determinística por bissecção segura quando há mudança de sinal."""
    if not cfs or len(cfs) < 2:
        return None
    has_pos = any(x > 0 for x in cfs)
    has_neg = any(x < 0 for x in cfs)
    if not (has_pos and has_neg):
        return None

    def _npv(r: float) -> float:
        return sum(val / ((1.0 + r) ** t) for t, val in enumerate(cfs))

    low, high = -0.95, 5.0
    f_low, f_high = _npv(low), _npv(high)
    if f_low * f_high > 0:
        return None
    for _ in range(80):
        mid = 0.5 * (low + high)
        f_mid = _npv(mid)
        if abs(f_mid) < 1e-6:
            return round(mid * 100.0, 2)
        if f_low * f_mid <= 0:
            high, f_high = mid, f_mid
        else:
            low, f_low = mid, f_mid
    return round(0.5 * (low + high) * 100.0, 2)


def compute_equity_valuation_metrics(
    *,
    cash_flows: dict[str, Any] | None,
    indicators_summary: dict[str, Any] | None,
    assumptions: dict[str, Any] | None = None,
    exchange_rate: float = 1.0,
    language: str = "pt",
) -> dict[str, Any]:
    """Avaliação Equity / Private Equity (EV DCF, múltiplos EV/EBITDA, MOIC, Cap Table e Exit)."""
    cf = cash_flows or {}
    s = indicators_summary or {}
    assump = assumptions or {}

    years = cf.get("years") or []
    op_idx = [i for i, y in enumerate(years) if int(y) > 0]
    horizon = len(op_idx) or int(_f(assump.get("horizon_years"), 5))

    ebitda_arr = [_f(cf.get("ebitda")[i]) for i in op_idx] if cf.get("ebitda") else []
    ebitda_avg = sum(ebitda_arr) / len(ebitda_arr) if ebitda_arr else 0.0
    ebitda_final = ebitda_arr[-1] if ebitda_arr else ebitda_avg

    fcff_arr = cf.get("free_cash_flow") or cf.get("fcff") or cf.get("fcf") or []
    fcfe_arr = cf.get("fcfe") or []
    salvage_eq_in_cf = _f(
        s.get("terminal_value_equity")
        if s.get("terminal_value_equity") is not None
        else cf.get("salvage_terminal_equity")
        if cf.get("salvage_terminal_equity") is not None
        else cf.get("salvage_terminal"),
        0.0,
    )
    fcfe_op = [_f(fcfe_arr[i]) for i in op_idx] if len(fcfe_arr) > max(op_idx or [0]) else []
    if fcfe_op and salvage_eq_in_cf > 0:
        # Remove o residual/terminal embutido no último ano para obter FCFE estritamente operacional (sem dupla contagem na saída)
        fcfe_op[-1] = round(fcfe_op[-1] - salvage_eq_in_cf, 2)
    fcfe_total_op = sum(fcfe_op)

    i0 = _f(cf.get("global_investment_i0") or s.get("initial_investment"), 0.0)
    debt_pct = _f(s.get("debt_ratio") or assump.get("debt_ratio"), 0.0)
    equity_ratio_pct = max(0.0, min(100.0, 100.0 - debt_pct))
    equity_invested = _f(
        cf.get("equity_amount") or s.get("equity_investment"),
        i0 * (equity_ratio_pct / 100.0),
    )
    if equity_invested <= 0 and i0 > 0:
        equity_invested = i0 * max(0.1, equity_ratio_pct / 100.0)
    debt_initial = max(0.0, i0 - equity_invested)

    vpl = _f(s.get("vpl"), 0.0)
    dcf_ev = max(0.0, vpl + i0)

    bs = cf.get("balance_sheet") or []
    last_bs = bs[-1] if isinstance(bs, list) and bs else {}
    debt_end = _f(last_bs.get("debt_long_term"), 0.0)
    cash_end = _f(last_bs.get("cash"), 0.0)
    net_debt_end = debt_end - cash_end

    # Tabela de múltiplos EV/EBITDA estabilizados na saída (Ano N) — sem dupla contagem de caixa distribuído em FCFE operacional
    multiples = []
    for mult in (4.0, 5.0, 6.0, 7.0):
        ev_mult = round(ebitda_final * mult, 2)
        eq_exit_net = round(max(0.0, ev_mult - debt_end), 2)
        total_cash_return = fcfe_total_op + eq_exit_net
        moic = round(total_cash_return / equity_invested, 2) if equity_invested > 0 else 0.0
        cash_on_cash_pct = round(((moic - 1.0) / max(1, horizon)) * 100.0, 1) if moic > 0 else 0.0
        multiples.append(
            {
                "multiple": mult,
                "enterprise_value": ev_mult,
                "equity_value_exit": eq_exit_net,
                "equity_value_with_cash": round(max(0.0, ev_mult - debt_end + cash_end), 2),
                "total_cash_to_equity": round(total_cash_return, 2),
                "moic": moic,
                "avg_annual_return_pct": cash_on_cash_pct,
            }
        )

    base_case = multiples[1]  # 5.0x EV/EBITDA padrão mercados emergentes / SADC
    # IRR do accionista considerando fluxos operacionais distribuídos + venda líquida no horizonte a 5.0x EV/EBITDA
    eq0_flow = _f(fcfe_arr[0], -equity_invested) if fcfe_arr else -equity_invested
    fcfe_exit_stream = [eq0_flow] + list(fcfe_op)
    if len(fcfe_exit_stream) >= 2:
        fcfe_exit_stream[-1] = round(fcfe_exit_stream[-1] + base_case["equity_value_exit"], 2)
    irr_equity_with_exit = _compute_irr_bisection(fcfe_exit_stream)
    irr_equity_pure = _compute_irr_bisection([_f(v) for v in fcfe_arr[: (horizon + 1)]]) if fcfe_arr else None

    # Cap Table configurável (ou Pro-Forma 70%/30% quando não fornecida)
    lang = normalize_report_lang(language)
    yr_lbl = trilingue(lang, "Ano", "Year", "Année")
    raw_cap_table = assump.get("cap_table") if isinstance(assump.get("cap_table"), list) else []
    if raw_cap_table:
        cap_table = []
        for row in raw_cap_table:
            if not isinstance(row, dict):
                continue
            spct = _f(row.get("share_pct"), 0.0)
            cap_table.append(
                {
                    "stakeholder": str(row.get("stakeholder") or trilingue(lang, "Accionista", "Shareholder", "Actionnaire")),
                    "instrument": str(row.get("instrument") or trilingue(lang, "Acções Ordinárias", "Common Shares", "Actions Ordinaires")),
                    "share_pct": round(spct, 2),
                    "capital_amount": round(_f(row.get("capital_amount"), equity_invested * (spct / 100.0)), 2),
                    "exit_proceeds_5x": round(base_case["total_cash_to_equity"] * (spct / 100.0), 2),
                }
            )
    else:
        promoter_eq_pct = 70.0
        fund_eq_pct = 30.0
        cap_table = [
            {
                "stakeholder": trilingue(
                    lang,
                    "Promotor Principal / Sócios Fundadores",
                    "Lead Sponsor / Founding Shareholders",
                    "Promoteur Principal / Actionnaires Fondateurs",
                ),
                "instrument": trilingue(
                    lang,
                    "Acções Ordinárias (Classe A)",
                    "Common Shares (Class A)",
                    "Actions Ordinaires (Catégorie A)",
                ),
                "share_pct": promoter_eq_pct,
                "capital_amount": round(equity_invested * (promoter_eq_pct / 100.0), 2),
                "exit_proceeds_5x": round(base_case["total_cash_to_equity"] * (promoter_eq_pct / 100.0), 2),
            },
            {
                "stakeholder": trilingue(
                    lang,
                    "Fundo de Investimento / Parceiro Estratégico (Pro-Forma)",
                    "Private Equity Fund / Strategic Co-Investor (Pro-Forma)",
                    "Fonds d'Investissement / Co-Investisseur Stratégique (Pro-Forma)",
                ),
                "instrument": trilingue(
                    lang,
                    "Capital Preferencial / Participação Minoritária",
                    "Preferred Equity / Minority Stake",
                    "Actions Privilégiées / Participation Minoritaire",
                ),
                "share_pct": fund_eq_pct,
                "capital_amount": round(equity_invested * (fund_eq_pct / 100.0), 2),
                "exit_proceeds_5x": round(base_case["total_cash_to_equity"] * (fund_eq_pct / 100.0), 2),
            },
        ]

    exit_options = [
        {
            "strategy": trilingue(
                lang,
                "Venda Estratégica (Fusão e Aquisição / Regional SADC)",
                "Strategic Trade Sale (M&A / Regional SADC)",
                "Cession Stratégique (Fusions-Acquisitions / Régional SADC)",
            ),
            "target_year": f"{yr_lbl} {horizon}",
            "valuation_basis": trilingue(
                lang,
                f"5.0x–6.0x EV/EBITDA ({horizon}º exercício)",
                f"5.0x–6.0x EV/EBITDA ({yr_lbl} {horizon})",
                f"5,0x–6,0x EV/EBITDA ({yr_lbl} {horizon})",
            ),
            "estimated_moic": f"{base_case['moic']:.2f}x – {multiples[2]['moic']:.2f}x",
        },
        {
            "strategy": trilingue(
                lang,
                "Recompra pelos Promotores (Management Buyout — MBO)",
                "Sponsor Buyback (Management Buyout — MBO)",
                "Rachat par les Promoteurs (Management Buyout — MBO)",
            ),
            "target_year": f"{yr_lbl} {max(3, horizon - 1)}",
            "valuation_basis": trilingue(
                lang,
                "4.0x–5.0x EV/EBITDA via caixa acumulado",
                "4.0x–5.0x EV/EBITDA funded via retained cash",
                "4,0x–5,0x EV/EBITDA financé par la trésorerie accumulée",
            ),
            "estimated_moic": f"{multiples[0]['moic']:.2f}x – {base_case['moic']:.2f}x",
        },
        {
            "strategy": trilingue(
                lang,
                "Recapitalização & Distribuição Contínua de Dividendos",
                "Recapitalization & Recurring Dividend Yield",
                "Recapitalisation & Distribution Récurrente de Dividendes",
            ),
            "target_year": f"{yr_lbl} {max(3, horizon - 2)}–{horizon}",
            "valuation_basis": trilingue(
                lang,
                "Cash Yield FCFE recorrente após amortização parcial",
                "Recurring FCFE Cash Yield post debt amortization",
                "Rendement FCFE récurrent après amortissement partiel de la dette",
            ),
            "estimated_moic": f"{(fcfe_total_op / equity_invested if equity_invested > 0 else 0.0):.2f}x ({trilingue(lang, 'Dividendos puros', 'Pure Dividends', 'Dividendes purs')})",
        },
    ]

    return {
        "horizon_years": horizon,
        "i0": round(i0, 2),
        "equity_invested": round(equity_invested, 2),
        "debt_initial": round(debt_initial, 2),
        "equity_ratio_pct": round(equity_ratio_pct, 1),
        "dcf_enterprise_value": round(dcf_ev, 2),
        "dcf_equity_value": round(max(0.0, dcf_ev - debt_initial), 2),
        "ebitda_avg": round(ebitda_avg, 2),
        "ebitda_final": round(ebitda_final, 2),
        "net_debt_end": round(net_debt_end, 2),
        "fcfe_total_operational": round(fcfe_total_op, 2),
        "base_multiple": 5.0,
        "base_ev_5x": base_case["enterprise_value"],
        "base_equity_exit_5x": base_case["equity_value_exit"],
        "base_moic_5x": base_case["moic"],
        "irr_equity_pure_pct": irr_equity_pure,
        "irr_equity_with_exit_pct": irr_equity_with_exit,
        "multiples_table": multiples,
        "cap_table": cap_table,
        "exit_options": exit_options,
        "exchange_rate_applied": exchange_rate,
    }
