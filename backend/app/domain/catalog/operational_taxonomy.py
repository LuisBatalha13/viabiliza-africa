"""Taxonomia Operacional Multissetorial (Primário, Secundário, Terciário & Quaternário).

Fornece:
  1. Catálogo declarativo de Fontes de Receita e Grupos/Sub-rubricas de OPEX para todos os 21 sectores;
  2. Regras regulatórias explícitas por sector/país (ex.: exclusão BNA Aviso n.º 4/25 em Fintech/Pagamentos);
  3. Construtor analítico SSoT (`build_operational_model_summary`) consumido por PDF, Excel, DOCX e UI.
"""

from __future__ import annotations

import re
from typing import Any


MACRO_TIER_LABELS: dict[str, tuple[str, str]] = {
    "primary": ("Primário (Extracção & Produção Biológica)", "Primary (Extraction & Biological Production)"),
    "secondary": ("Secundário (Indústria, Agroindústria, Energia & Obras)", "Secondary (Manufacturing, Agro-Industry, Energy & Civil Works)"),
    "tertiary": ("Terciário (Comércio, Saúde, Educação, Serviços & Turismo)", "Tertiary (Retail, Healthcare, Education, Services & Hospitality)"),
    "quaternary": ("Quaternário (Fintech, Tecnologia, Software, Telecom & I&D)", "Quaternary (Fintech, Technology, Software, Telecom & R&D)"),
}


def _stream(
    key: str,
    pt: str,
    en: str,
    billing_pt: str,
    billing_en: str,
    group_pt: str = "Receita Operacional",
    group_en: str = "Operating Revenue",
) -> dict[str, str]:
    return {
        "key": key,
        "name_pt": pt,
        "name_en": en,
        "billing_model_pt": billing_pt,
        "billing_model_en": billing_en,
        "category_pt": group_pt,
        "category_en": group_en,
    }


def _opex_group(
    key: str,
    pt: str,
    en: str,
    cost_center: str,
    items_pt: tuple[str, ...],
    items_en: tuple[str, ...],
    keywords: tuple[str, ...],
) -> dict[str, Any]:
    return {
        "key": key,
        "label_pt": pt,
        "label_en": en,
        "cost_center": cost_center,
        "sub_items": [
            {"key": f"{key}_{idx + 1}", "label_pt": l_pt, "label_en": l_en}
            for idx, (l_pt, l_en) in enumerate(zip(items_pt, items_en))
        ],
        "keywords": keywords,
    }


# ---------------------------------------------------------------------------
# Catálogo Sectorial de Receitas & OPEX Estruturado (Primário -> Quaternário)
# ---------------------------------------------------------------------------

_FINTECH_TECH_REVENUES: tuple[dict[str, str], ...] = (
    _stream("payment_acceptance", "Serviços de aceitação de pagamentos", "Payment acceptance services", "% sobre volume transaccionado / MDR", "% on processed volume / MDR", "Pagamentos & Adquirência", "Payments & Acquiring"),
    _stream("merchant_services", "Serviços comerciais", "Merchant services", "Fee mensal / onboarding comerciante", "Monthly / merchant onboarding fee", "Comerciantes", "Merchants"),
    _stream("bill_payments", "Pagamentos de facturas", "Bill & utility payments", "Comissão por factura liquidada", "Commission per settled bill", "Pagamentos & Utilidades", "Bills & Utilities"),
    _stream("enterprise_services", "Serviços empresariais", "Enterprise & corporate treasury services", "Mensalidade B2B / pacotes folha", "B2B subscription / payroll bundles", "Empresarial B2B", "Corporate B2B"),
    _stream("apis", "APIs", "Open APIs & payment endpoints", "Taxa por chamada API / subscrição", "Per-call API fee / tier plan", "Plataforma & APIs", "Platform & APIs"),
    _stream("integration_services", "Serviços de integração", "System integration & onboarding services", "Fee único de setup & integração", "One-time setup & integration fee", "Serviços Técnicos", "Technical Services"),
    _stream("institutional_contracts", "Contratos institucionais", "Institutional & government contracts", "Contrato anual / SLA dedicado", "Annual contract / dedicated SLA", "Institucional", "Institutional"),
    _stream("legal_vas", "Serviços de valor acrescentado legalmente permitidos", "Legally permitted value-added services (VAS)", "Recargas, micro-serviços & dados autorizados", "Top-ups, micro-services & authorized VAS", "Valor Acrescentado", "Value-Added Services"),
)

_FINTECH_TECH_OPEX_GROUPS: tuple[dict[str, Any], ...] = (
    _opex_group(
        "tech_costs",
        "Custos tecnológicos",
        "Technology costs",
        "CC-07",
        ("Desenvolvimento", "Infraestrutura", "Segurança", "Licenciamento", "Telecomunicações", "Monitorização"),
        ("Software Development", "Cloud & Server Infrastructure", "Cybersecurity & Fraud Controls", "Software Licensing", "Telecommunications & Gateways", "System Monitoring & Observability"),
        ("tecnol", "desenvolv", "infraestrut", "cloud", "seguran", "ciber", "licenciamen", "telecom", "monitoriz", "api", "software", "hosting", "servidor", "dev", "soc", "siem"),
    ),
    _opex_group(
        "regulatory_costs",
        "Custos regulatórios",
        "Regulatory costs",
        "CC-08",
        ("Constituição", "Licenciamento", "Auditoria", "Compliance", "Assessoria jurídica", "Certificação"),
        ("Incorporation & Setup", "Regulatory Licensing", "External & Statutory Audit", "Compliance, KYC & AML", "Legal Advisory", "Certifications (PCI-DSS / ISO)"),
        ("regulat", "constitui", "licen", "auditor", "compliance", "jurid", "juríd", "legal", "certific", "pci", "kyc", "aml", "bna", "normativ"),
    ),
    _opex_group(
        "commercial_costs",
        "Custos comerciais",
        "Commercial costs",
        "CC-03",
        ("Agentes", "Comerciantes", "Marketing", "Distribuição", "Formação"),
        ("Agent Network Commissions", "Merchant Acquisition & Incentives", "Marketing & Growth", "Channel Distribution", "Agent & Merchant Training"),
        ("agente", "comerciant", "marketing", "distribui", "formaç", "formac", "comercial", "vendas", "cac", "publicidade"),
    ),
    _opex_group(
        "operational_costs",
        "Custos operacionais",
        "Operating costs",
        "CC-01",
        ("Atendimento", "Tesouraria", "Reconciliação", "Operações", "Gestão de incidentes"),
        ("Customer Support & Call Center", "Treasury & Liquidity Management", "Settlement & Reconciliation", "Daily Operations & Back-Office", "Incident Management & SLA"),
        ("atendimento", "suporte", "tesouraria", "reconcilia", "liquida", "operaç", "operac", "incidente", "pessoal", "salário", "renda"),
    ),
)

_FINTECH_REGULATORY_RULES_AO: tuple[dict[str, str], ...] = (
    {
        "code": "BNA_AVISO_4_25",
        "country": "AO",
        "title_pt": "Enquadramento Aviso n.º 4/25 (Moeda Electrónica & Serviços de Pagamento)",
        "title_en": "BNA Directive (Aviso) No. 4/25 Compliance (E-Money & Payment Services)",
        "rule_pt": "Não deverá ser prevista receita de comissão pela gestão ou manutenção de contas de moeda electrónica, dado o enquadramento do Aviso n.º 4/25.",
        "rule_en": "No fee or commission revenue shall be projected for managing or maintaining electronic money accounts under BNA Directive No. 4/25.",
        "forbidden_pattern": r"(gest[aã]o|manuten[cç][aã]o|mensalidade).{0,32}(conta|moeda\s*electr[oó]nica|e-?money)|moeda\s*electr[oó]nica.{0,28}(manuten|gest[aã]o)",
    },
)

_TAXONOMY_BY_TIER_OR_SECTOR: dict[str, dict[str, Any]] = {
    "technology": {
        "macro_tier": "quaternary",
        "revenues": _FINTECH_TECH_REVENUES,
        "opex_groups": _FINTECH_TECH_OPEX_GROUPS,
        "regulatory_rules": _FINTECH_REGULATORY_RULES_AO,
    },
    "agriculture": {
        "macro_tier": "primary",
        "revenues": (
            _stream("main_crop", "Venda da cultura principal", "Primary crop sales", "Toneladas líquidas × Preço/ton", "Net tons × Price/ton"),
            _stream("secondary_crop", "Culturas de rotação / secundárias", "Rotation / secondary crops", "Área secundária × Rendimento × Preço", "Secondary area × Yield × Price"),
            _stream("byproducts", "Subprodutos agrícolas & biomassa", "Agricultural by-products & biomass", "Volume residual × Valor unitário", "Residual volume × Unit price"),
        ),
        "opex_groups": (
            _opex_group("agri_inputs", "Insumos agronómicos", "Agronomic inputs", "CC-01", ("Sementes & mudas", "Fertilizantes", "Fitossanitários"), ("Seeds & seedlings", "Fertilizers", "Crop protection"), ("semente", "fertiliz", "adubo", "insumo", "fitossan", "defensiv", "matéria", "materia")),
            _opex_group("agri_field", "Mecanização, água & energia", "Mechanization, water & power", "CC-02", ("Combustível & lubrificantes", "Energia / bombagem solar", "Manutenção de tractores"), ("Fuel & lubricants", "Power / solar pumping", "Tractor maintenance"), ("combust", "gasóleo", "energia", "irrig", "água", "agua", "manuten", "tractor", "frota")),
            _opex_group("agri_labor", "Capital humano & agronomia", "Field labor & agronomy", "CC-01", ("Mão-de-obra permanente", "Jornaleiros / colheita", "Assistência agronómica"), ("Permanent farm staff", "Seasonal harvest labor", "Agronomic advisory"), ("pessoal", "salár", "mão-de-obra", "mao-de-obra", "agron", "operador", "técnic")),
            _opex_group("agri_reg", "Pós-colheita, logística & certificação", "Post-harvest, logistics & compliance", "CC-08", ("Armazenagem & embalagens", "Escoamento / fretes", "Certificação fitossanitária & seguros"), ("Storage & packaging", "Transport & haulage", "Phytosanitary cert. & crop insurance"), ("armaz", "embalag", "frete", "logíst", "logistic", "certific", "seguro", "licen", "auditor")),
        ),
        "regulatory_rules": (),
    },
    "livestock": {
        "macro_tier": "primary",
        "revenues": (
            _stream("meat_animals", "Venda de animais vivos / abate", "Live animals / meat sales", "Cabeças × Preço médio", "Heads × Avg price"),
            _stream("milk_eggs", "Leite, ovos ou derivados", "Milk, eggs or dairy outputs", "Produção anual × Tarifa unitária", "Annual volume × Unit price"),
            _stream("manure_byprod", "Subprodutos orgânicos & composto", "Organic manure & compost", "Volume anual × Valor unitário", "Annual volume × Unit price"),
        ),
        "opex_groups": (
            _opex_group("liv_feed", "Nutrição & ração animal", "Animal feed & nutrition", "CC-01", ("Ração concentrada & forragem", "Suplementos minerais", "Água de abeberamento"), ("Concentrate feed & forage", "Mineral supplements", "Livestock water"), ("ração", "racao", "forrag", "aliment", "suplement", "milho", "soja")),
            _opex_group("liv_vet", "Sanidade veterinária & genética", "Veterinary & genetics", "CC-05", ("Vacinas & desparasitação", "Assistência veterinária", "Inseminação / reposição"), ("Vaccines & deworming", "Veterinary services", "Breeding & herd renewal"), ("vacin", "veterin", "sanidad", "genét", "medicam")),
            _opex_group("liv_ops", "Maneio, pessoal & instalações", "Herd labor & utilities", "CC-01", ("Tratadores & capatazia", "Energia / ordenha / frio", "Manutenção de currais"), ("Herdsmen & farm crew", "Milking & cold-room power", "Barn & fence maintenance"), ("tratador", "pessoal", "salár", "energia", "frio", "manuten", "curral")),
            _opex_group("liv_reg", "Logística, abate & inspecção", "Logistics, abattoir & inspection", "CC-08", ("Transporte animal", "Inspecção sanitária & guias", "Seguros & gestão"), ("Animal transport", "Sanitary inspection & permits", "Insurance & admin"), ("transp", "inspec", "licen", "segur", "admin", "jurid", "auditor")),
        ),
        "regulatory_rules": (),
    },
    "fisheries": {
        "macro_tier": "primary",
        "revenues": (
            _stream("fresh_catch", "Pescado fresco / aquacultura", "Fresh catch / aquaculture harvest", "Toneladas × Preço ex-cais", "Tons × Ex-quay price"),
            _stream("processed_fish", "Pescado congelado / filetes", "Frozen / processed fish", "Toneladas processadas × Preço", "Processed tons × Price"),
        ),
        "opex_groups": (
            _opex_group("fish_fleet", "Operação de frota & aquacultura", "Fleet & pond operations", "CC-01", ("Combustível marítimo & gelo", "Alevinos & ração aquícola", "Isco & artes de pesca"), ("Marine fuel & ice", "Fingerlings & aquafeed", "Bait & fishing gear"), ("combust", "gelo", "alevin", "ração", "racao", "pesca", "isco")),
            _opex_group("fish_crew", "Tripulação, técnicos & frio", "Crew, technicians & cold chain", "CC-02", ("Soldos / quinhão tripulação", "Energia câmaras de frio", "Manutenção embarcações/tanques"), ("Crew wages & shares", "Cold-storage power", "Vessel & pond maintenance"), ("tripul", "pessoal", "salár", "frio", "energia", "manuten")),
            _opex_group("fish_reg", "Licenças, quotas & HACCP", "Licensing, quotas & HACCP", "CC-08", ("Taxas de pesca / quotas", "Certificação sanitária HACCP", "Seguros marítimos"), ("Fishing quotas & fees", "HACCP sanitary certification", "Marine insurance"), ("quota", "haccp", "licen", "segur", "auditor", "porto")),
        ),
        "regulatory_rules": (),
    },
    "mining": {
        "macro_tier": "primary",
        "revenues": (
            _stream("primary_ore", "Venda de minério / concentrado principal", "Primary ore / concentrate sales", "Toneladas vendáveis × Preço/ton", "Payable tons × Price/ton"),
            _stream("aggregates", "Agregados / brita / subprodutos", "Aggregates / crushed stone", "Toneladas × Preço regional", "Tons × Regional price"),
        ),
        "opex_groups": (
            _opex_group("mine_ext", "Extracção & desmonte (Cash Cost C1)", "Extraction & blasting (C1)", "CC-01", ("Explosivos & perfuração", "Britagem & beneficiação", "Consumíveis de planta"), ("Explosives & drilling", "Crushing & processing", "Plant consumables"), ("explos", "perfur", "britag", "insumo", "reagent", "lavra")),
            _opex_group("mine_fleet", "Energia, frota & manutenção", "Power, heavy fleet & maint.", "CC-02", ("Diesel & grupos geradores", "Manutenção maquinaria pesada", "Transporte / escoamento"), ("Diesel & gensets", "Heavy machinery maintenance", "Haulage & logistics"), ("diesel", "combust", "gerador", "energia", "manuten", "frota", "transp")),
            _opex_group("mine_hr", "Geologia, operadores & HSE", "Geology, operators & HSE", "CC-05", ("Geólogos & engenheiros de mina", "Operadores de equipamentos", "Segurança & ambiente HSE"), ("Geologists & mining engineers", "Equipment operators", "Mine safety & HSE"), ("geol", "pessoal", "salár", "operador", "hse", "seguran")),
            _opex_group("mine_reg", "Royalties, licenciamento & reabilitação", "Royalties, licensing & closure", "CC-08", ("Royalties mineiros", "Auditoria ambiental & EIA", "Licenças & provisão fecho"), ("Mining royalties", "Environmental audit & EIA", "Permits & closure reserve"), ("royalt", "regulat", "licen", "ambient", "auditor", "eia", "jurid")),
        ),
        "regulatory_rules": (),
    },
    "agroindustry": {
        "macro_tier": "secondary",
        "revenues": (
            _stream("main_output", "Venda de produto transformado principal", "Core processed food output", "Unidades vendidas × Preço ex-fábrica", "Sold units × Ex-factory price"),
            _stream("coproducts", "Subprodutos industriais / ração", "Industrial by-products / feed", "Volume residual × Preço", "Residual volume × Price"),
            _stream("tolling", "Serviços industriais / embalamento (maquila)", "Tolling & co-packing services", "Contrato / tarifa por lote", "Contract / batch fee"),
        ),
        "opex_groups": (
            _opex_group("agro_bom", "Matéria-prima & embalagens", "Raw materials & packaging", "CC-01", ("Matéria-prima agrícola", "Embalagens & rótulos", "Aditivos & conservantes"), ("Agricultural raw material", "Packaging & labels", "Additives & ingredients"), ("matéria", "materia", "bom", "embalag", "rótulo", "rotulo", "ingred", "aditiv", "insumo")),
            _opex_group("agro_util", "Energia, vapor & cadeia de frio", "Power, steam & utilities", "CC-01", ("Electricidade / solar", "Água & tratamento efluentes", "Gás / caldeira / frio"), ("Electricity / solar", "Water & effluent treatment", "Boiler / cold storage"), ("energia", "electr", "vapor", "água", "agua", "frio", "combust")),
            _opex_group("agro_hr", "Operações fabris & manutenção", "Plant operations & maintenance", "CC-05", ("Operadores de linha", "Manutenção preventiva", "Laboratório & controlo qualidade"), ("Line operators", "Preventive maintenance", "Lab & QA control"), ("pessoal", "salár", "operador", "manuten", "qualidad", "laborat")),
            _opex_group("agro_comm", "Comercial, logística & HACCP", "Commercial, logistics & HACCP", "CC-03", ("Distribuição & frota", "Marketing & canais retalho", "Certificação ISO 22000 / HACCP"), ("Distribution & fleet", "Marketing & retail channels", "ISO 22000 / HACCP compliance"), ("comerc", "market", "distrib", "logíst", "logistic", "frete", "haccp", "iso", "licen", "auditor")),
        ),
        "regulatory_rules": (),
    },
    "manufacturing": {
        "macro_tier": "secondary",
        "revenues": (
            _stream("core_sku", "Venda de linha principal de fabrico", "Core manufactured product line", "Capacidade × OEE/Util. × Preço ex-fábrica", "Capacity × Utilization × Ex-factory price"),
            _stream("secondary_sku", "Linhas complementares & peças", "Secondary SKUs & spare parts", "Volume × Preço médio", "Volume × Avg price"),
        ),
        "opex_groups": (
            _opex_group("mfg_bom", "Matérias-primas & componentes (BOM)", "Raw materials & BOM", "CC-01", ("Matérias-primas directas", "Embalagens industriais", "Consumíveis de linha"), ("Direct raw materials", "Industrial packaging", "Line consumables"), ("matéria", "materia", "bom", "insumo", "embalag", "compon")),
            _opex_group("mfg_ops", "Energia, manutenção & OEE", "Power, maintenance & OEE", "CC-05", ("Energia industrial", "Manutenção & peças de desgaste", "Controlo de qualidade & HSE"), ("Industrial power", "Maintenance & spare parts", "QA & HSE"), ("energia", "manuten", "qualidad", "hse", "subesta", "calibr")),
            _opex_group("mfg_hr", "Pessoal fabril & engenharia", "Plant labor & engineering", "CC-01", ("Operadores & chefes de turno", "Engenharia de produção", "Logística de armazém"), ("Shift operators", "Production engineering", "Warehouse logistics"), ("pessoal", "salár", "operador", "engenh", "armaz", "logíst")),
            _opex_group("mfg_ga", "Comercial, administração & fiscalidade", "Commercial, admin & compliance", "CC-04", ("Força de vendas B2B", "Administração & auditoria", "Seguros & licenciamento industrial"), ("B2B sales & marketing", "Admin & statutory audit", "Industrial insurance & permits"), ("comerc", "vendas", "market", "admin", "auditor", "licen", "segur", "jurid")),
        ),
        "regulatory_rules": (),
    },
    "health": {
        "macro_tier": "tertiary",
        "revenues": (
            _stream("consultations", "Consultas & ambulatório", "Outpatient consultations", "Pacientes/mês × 12 × Tarifa consulta", "Monthly visits × 12 × Consult fee"),
            _stream("diagnostics", "Exames, imagiologia & laboratório", "Diagnostics, imaging & lab", "Exames/mês × 12 × Tarifa exame", "Monthly exams × 12 × Exam fee"),
            _stream("procedures", "Internamento, cirurgia & procedimentos", "Inpatient, surgery & procedures", "Actos clínicos × Valor médio", "Clinical acts × Avg ticket"),
            _stream("pharmacy", "Farmácia clínica & consumíveis facturados", "Clinical pharmacy & billed supplies", "Prescrições × Margem / ticket", "Prescriptions × Ticket"),
        ),
        "opex_groups": (
            _opex_group("hlth_med", "Consumíveis médicos & reagentes", "Clinical consumables & reagents", "CC-01", ("Medicamentos & material clínico", "Reagentes de laboratório", "Gases medicinais"), ("Drugs & medical supplies", "Lab reagents", "Medical gases"), ("consum", "reagent", "medicam", "fármac", "farmac", "laborat", "material cl")),
            _opex_group("hlth_staff", "Corpo clínico & enfermagem", "Medical staff & physicians", "CC-01", ("Honorários médicos / repasse", "Enfermagem & técnicos diagnóstico", "Recepção & atendimento"), ("Physician fees / revenue share", "Nurses & lab technicians", "Front-desk & triage"), ("médic", "medic", "enferm", "pessoal", "salár", "honor", "atendimento")),
            _opex_group("hlth_infra", "Infraestrutura, energia & biomédicos", "Utilities, maint. & bio-waste", "CC-05", ("Energia & gerador back-up", "Manutenção equipamento médico", "Recolha resíduos hospitalares"), ("Power & backup genset", "Medical equipment maint.", "Bio-hazardous waste disposal"), ("energia", "manuten", "resídu", "residu", "bioméd", "biomed", "calibr")),
            _opex_group("hlth_reg", "Regulatório MINSA, seguros & gestão", "MINSA licensing, insurance & admin", "CC-08", ("Licenciamento sanitário MINSA", "Seguro responsabilidade clínica", "Administração, TI & facturação"), ("MINSA sanitary licensing", "Malpractice & facility insurance", "Admin, HIS software & billing"), ("minsa", "sanit", "licen", "segur", "admin", "auditor", "jurid", "software")),
        ),
        "regulatory_rules": (),
    },
}


def _resolve_macro_tier(sector: str) -> str:
    sec = (sector or "").lower().strip()
    if sec in ("technology", "fintech", "saas", "software"):
        return "quaternary"
    if sec in ("agriculture", "livestock", "fisheries", "mining"):
        return "primary"
    if sec in ("agroindustry", "manufacturing", "energy", "construction", "roads_bridges", "ports_maritime", "water_sanitation"):
        return "secondary"
    return "tertiary"


def _default_tier_blueprint(macro_tier: str) -> dict[str, Any]:
    if macro_tier == "primary":
        return _TAXONOMY_BY_TIER_OR_SECTOR["agriculture"]
    if macro_tier == "secondary":
        return _TAXONOMY_BY_TIER_OR_SECTOR["manufacturing"]
    if macro_tier == "quaternary":
        return _TAXONOMY_BY_TIER_OR_SECTOR["technology"]
    return {
        "macro_tier": "tertiary",
        "revenues": (
            _stream("core_services", "Prestação de serviços / vendas principais", "Core service / sales revenue", "Volume / contratos × Tarifa / ticket médio", "Volume / contracts × Avg fee/ticket"),
            _stream("recurring_contracts", "Contratos recorrentes / assinaturas", "Recurring contracts & retainers", "Clientes activos × Mensalidade", "Active clients × Retainer"),
            _stream("ancillary_vas", "Serviços complementares & valor acrescentado", "Ancillary & value-added services", "Taxa por operação / addon", "Per-transaction / addon fee"),
        ),
        "opex_groups": (
            _opex_group("tert_direct", "Custos directos de operação / CMV", "Direct operating costs / COGS", "CC-01", ("Mercadorias / insumos directos", "Subcontratação técnica", "Atendimento operacional"), ("Direct supplies / COGS", "Technical subcontracting", "Service delivery"), ("cmv", "mercad", "direct", "subcontr", "atendim", "insumo", "operaç", "operac")),
            _opex_group("tert_hr", "Capital humano & estrutura", "Staff & facility overhead", "CC-04", ("Salários & encargos", "Arrendamento / condomínio", "Energia & telecomunicações"), ("Payroll & social charges", "Rent & utilities", "Power & telecoms"), ("pessoal", "salár", "renda", "energia", "telecom", "escrit")),
            _opex_group("tert_comm", "Custos comerciais & distribuição", "Commercial & distribution", "CC-03", ("Marketing & aquisição", "Equipa comercial / comissões", "Logística & entregas"), ("Marketing & acquisition", "Sales team & commissions", "Delivery & logistics"), ("market", "comerc", "vendas", "comiss", "logíst", "logistic", "distrib")),
            _opex_group("tert_reg", "Custos regulatórios, TI & compliance", "Regulatory, IT & compliance", "CC-08", ("Licenciamento sectorial", "Contabilidade, auditoria & jurídica", "Software & cibersegurança"), ("Sector licensing", "Accounting, audit & legal", "Software & cybersecurity"), ("regulat", "licen", "auditor", "jurid", "juríd", "contab", "software", "compliance", "certific")),
        ),
        "regulatory_rules": (),
    }


def get_operational_taxonomy(
    sector: str | None,
    *,
    country: str | None = "AO",
    currency: str = "AOA",
    language: str = "pt",
) -> dict[str, Any]:
    """Devolve a taxonomia operacional completa (Receitas, OPEX em 2 níveis e Regras Regulatórias)."""
    sec = (sector or "other").lower().strip()
    is_en = (language or "pt").lower().startswith("en")
    ctry = (country or "AO").upper().strip()
    macro_tier = _resolve_macro_tier(sec)
    bp = _TAXONOMY_BY_TIER_OR_SECTOR.get(sec) or _default_tier_blueprint(macro_tier)
    tier_pt, tier_en = MACRO_TIER_LABELS[macro_tier]

    rules_out = []
    for r in bp.get("regulatory_rules") or ():
        r_ctry = (r.get("country") or "").upper()
        if not r_ctry or r_ctry == ctry:
            rules_out.append({
                "code": r["code"],
                "country": r_ctry or ctry,
                "title": r["title_en"] if is_en else r["title_pt"],
                "rule": r["rule_en"] if is_en else r["rule_pt"],
                "forbidden_pattern": r.get("forbidden_pattern", ""),
            })

    return {
        "sector": sec,
        "country": ctry,
        "currency": currency,
        "macro_tier": macro_tier,
        "macro_tier_label": tier_en if is_en else tier_pt,
        "macro_tier_label_pt": tier_pt,
        "macro_tier_label_en": tier_en,
        "revenue_stream_templates": [
            {
                "key": s["key"],
                "name": s["name_en"] if is_en else s["name_pt"],
                "name_pt": s["name_pt"],
                "name_en": s["name_en"],
                "category": s["category_en"] if is_en else s["category_pt"],
                "billing_model": s["billing_model_en"] if is_en else s["billing_model_pt"],
            }
            for s in bp["revenues"]
        ],
        "opex_group_templates": [
            {
                "key": g["key"],
                "label": g["label_en"] if is_en else g["label_pt"],
                "label_pt": g["label_pt"],
                "label_en": g["label_en"],
                "cost_center": g["cost_center"],
                "sub_items": [
                    {
                        "key": si["key"],
                        "label": si["label_en"] if is_en else si["label_pt"],
                        "label_pt": si["label_pt"],
                        "label_en": si["label_en"],
                    }
                    for si in g["sub_items"]
                ],
                "keywords": list(g.get("keywords") or ()),
            }
            for g in bp["opex_groups"]
        ],
        "regulatory_rules": rules_out,
    }


def validate_revenue_streams_compliance(
    sector: str | None,
    country: str | None,
    revenue_streams: list[dict[str, Any]] | None,
    *,
    language: str = "pt",
) -> list[dict[str, Any]]:
    """Verifica cada fonte de receita contra regras regulatórias (ex.: BNA Aviso 4/25)."""
    if not revenue_streams:
        return []
    tax = get_operational_taxonomy(sector, country=country, language=language)
    rules = tax.get("regulatory_rules") or []
    violations: list[dict[str, Any]] = []
    for idx, st in enumerate(revenue_streams):
        if not isinstance(st, dict):
            continue
        enabled = st.get("enabled", True)
        status = str(st.get("regulatory_status") or "allowed").lower().strip()
        name = str(st.get("name") or st.get("label") or f"Fonte {idx + 1}")
        note = str(st.get("regulatory_note") or "")
        amt = float(st.get("annual_amount") or 0.0)
        if not enabled or status == "excluded_by_regulation" or amt <= 0:
            continue
        blob = f"{name} {note}".lower()
        for rule in rules:
            pat = rule.get("forbidden_pattern")
            if pat and re.search(pat, blob, flags=re.IGNORECASE):
                violations.append({
                    "stream_name": name,
                    "rule_code": rule["code"],
                    "title": rule["title"],
                    "message": rule["rule"],
                })
    return violations


def _infer_opex_group(
    category: str,
    description: str,
    explicit_group: str | None,
    opex_groups: list[dict[str, Any]],
) -> tuple[str, str]:
    """Resolve (group_key, group_label) preservando grupo explícito quando informado."""
    if explicit_group and explicit_group.strip():
        eg = explicit_group.strip()
        for g in opex_groups:
            if eg.lower() in (g["key"].lower(), g["label_pt"].lower(), g["label_en"].lower(), g["label"].lower()):
                return g["key"], g["label"]
        return f"custom_{eg.lower().replace(' ', '_')[:24]}", eg

    cat_clean = (category or "").strip()
    desc_clean = (description or "").strip()
    # Match exact group name in category first
    for g in opex_groups:
        if cat_clean.lower() in (g["label_pt"].lower(), g["label_en"].lower(), g["label"].lower()):
            return g["key"], g["label"]

    blob = f"{cat_clean} {desc_clean}".lower()
    # Check exact sub-item label match first (handles e.g. "Licenciamento" existing in both Tech & Regulatory by prioritizing category)
    for g in opex_groups:
        if any(kw in cat_clean.lower() for kw in (g.get("keywords") or ())):
            return g["key"], g["label"]
    for g in opex_groups:
        for si in g.get("sub_items") or ():
            if si["label_pt"].lower() == desc_clean.lower() or si["label_en"].lower() == desc_clean.lower():
                return g["key"], g["label"]
    for g in opex_groups:
        if any(kw in blob for kw in (g.get("keywords") or ())):
            return g["key"], g["label"]

    if opex_groups:
        last = opex_groups[-1]
        return last["key"], last["label"]
    return "operational_costs", "Custos operacionais"


def build_operational_model_summary(
    *,
    sector: str | None,
    country: str | None = "AO",
    currency: str = "AOA",
    language: str = "pt",
    assumptions: dict[str, Any] | None = None,
    cost_items: list[dict[str, Any]] | None = None,
    cash_flows: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Constrói o resumo SSoT do Modelo Financeiro Operacional (Receitas, Normas e OPEX Agrupado)."""
    is_en = (language or "pt").lower().startswith("en")
    assump = assumptions if isinstance(assumptions, dict) else {}
    tax = get_operational_taxonomy(sector, country=country, currency=currency, language=language)
    cf = cash_flows if isinstance(cash_flows, dict) else {}

    # 1. Fontes de Receita
    raw_streams = assump.get("revenue_streams")
    if not isinstance(raw_streams, list):
        raw_drivers = assump.get("operational_drivers")
        raw_streams = raw_drivers.get("revenue_streams") if isinstance(raw_drivers, dict) else []

    cf_rev = cf.get("revenue") or []
    rev_y1_cf = float(cf_rev[1]) if len(cf_rev) > 1 else float(assump.get("annual_revenue_year1") or 0.0)
    rev_growth = float(assump.get("revenue_growth_rate") or 0.0)

    streams_out: list[dict[str, Any]] = []
    exclusions: list[dict[str, str]] = []
    allowed_sum = 0.0

    if isinstance(raw_streams, list) and raw_streams:
        for idx, rs in enumerate(raw_streams, start=1):
            if not isinstance(rs, dict):
                continue
            name = str(rs.get("name") or rs.get("label") or f"Fonte {idx}").strip()
            cat = str(rs.get("category") or (tax["revenue_stream_templates"][0]["category"] if tax["revenue_stream_templates"] else "Operacional")).strip()
            billing = str(rs.get("billing_model") or ("Recorrente / Transaccional" if not is_en else "Recurring / Transactional")).strip()
            vol = float(rs.get("volume") or 0.0)
            up = float(rs.get("unit_price") or 0.0)
            amt = rs.get("annual_amount")
            annual_val = float(amt) if amt not in (None, "") else round(vol * up, 2)
            enabled = bool(rs.get("enabled", True))
            reg_status = str(rs.get("regulatory_status") or "allowed").strip().lower()
            reg_note = str(rs.get("regulatory_note") or "").strip()

            is_excluded = (not enabled) or (reg_status == "excluded_by_regulation")
            if not is_excluded and annual_val > 0:
                allowed_sum += annual_val
            if reg_status == "excluded_by_regulation":
                exclusions.append({
                    "stream": name,
                    "note": reg_note or (tax["regulatory_rules"][0]["rule"] if tax["regulatory_rules"] else ""),
                })
            streams_out.append({
                "name": name,
                "category": cat,
                "billing_model": billing,
                "volume": vol,
                "unit_price": up,
                "annual_amount_base": 0.0 if is_excluded else round(annual_val, 2),
                "enabled": not is_excluded,
                "regulatory_status": reg_status,
                "regulatory_note": reg_note,
            })

    if not streams_out:
        # Deriva estrutura compatível para projectos legados sem lista explícita
        streams_out.append({
            "name": (
                "Receita operacional principal (modelo agregado)"
                if not is_en
                else "Core operating revenue (aggregated model)"
            ),
            "category": tax["macro_tier_label"],
            "billing_model": f"+{rev_growth:.1f}%/ano" if not is_en else f"+{rev_growth:.1f}%/yr",
            "volume": 1.0,
            "unit_price": rev_y1_cf,
            "annual_amount_base": round(rev_y1_cf, 2),
            "enabled": True,
            "regulatory_status": "allowed",
            "regulatory_note": "",
        })
        allowed_sum = rev_y1_cf

    denom_rev = allowed_sum if allowed_sum > 0 else (rev_y1_cf or 1.0)
    for st in streams_out:
        st["share_pct"] = round((st["annual_amount_base"] / denom_rev * 100.0), 1) if st["enabled"] and denom_rev > 0 else 0.0

    # Notas regulatórias explícitas (ex.: Aviso 4/25) + notas personalizadas do utilizador
    custom_notes = assump.get("operational_notes")
    notes_list: list[str] = []
    if isinstance(custom_notes, list):
        notes_list.extend(str(n).strip() for n in custom_notes if str(n).strip())
    for rule in tax.get("regulatory_rules") or ():
        if rule["rule"] not in notes_list:
            notes_list.append(rule["rule"])
    for ex in exclusions:
        if ex["note"] and ex["note"] not in notes_list:
            notes_list.append(f"{ex['stream']}: {ex['note']}")

    # 2. OPEX Agrupado por Bloco Funcional e Sub-rubricas
    opex_groups_tpl = tax["opex_group_templates"]
    grouped: dict[str, dict[str, Any]] = {}

    def _add_opex_entry(group_key: str, group_label: str, sub_label: str, amt: float, cc: str = "") -> None:
        if amt <= 0:
            return
        grp = grouped.get(group_key)
        if grp is None:
            grp = {
                "key": group_key,
                "label": group_label,
                "total_base": 0.0,
                "items": [],
            }
            grouped[group_key] = grp
        grp["total_base"] = round(grp["total_base"] + amt, 2)
        grp["items"].append({
            "label": sub_label,
            "annual_amount_base": round(amt, 2),
            "cost_center": cc,
        })

    # Fonte A: cost_items OPEX reais
    opex_items_src = [
        it for it in (cost_items or [])
        if str(it.get("type") or it.get("item_type") or "").lower() == "opex"
    ]
    for it in opex_items_src:
        cat = str(it.get("category") or "")
        desc = str(it.get("description") or it.get("name") or cat or "Item OPEX").strip()
        meta = it.get("metadata") if isinstance(it.get("metadata"), dict) else {}
        explicit_grp = it.get("cost_group") or meta.get("cost_group")
        cc = str(it.get("cost_center") or meta.get("cost_center") or "")
        amt = float(it.get("total") if it.get("total") is not None else it.get("total_amount") or 0.0)
        gk, gl = _infer_opex_group(cat, desc, str(explicit_grp) if explicit_grp else None, opex_groups_tpl)
        _add_opex_entry(gk, gl, desc, amt, cc)

    # Fonte B: opex_breakdown estruturado em assumptions (se não houver cost_items OPEX)
    if not grouped and isinstance(assump.get("opex_breakdown"), list):
        for row in assump["opex_breakdown"]:
            if not isinstance(row, dict):
                continue
            grp_lbl = str(row.get("group") or row.get("category") or "")
            sub_lbl = str(row.get("name") or row.get("description") or row.get("sub_item") or "Item OPEX").strip()
            amt = float(row.get("annual_amount") or 0.0)
            gk, gl = _infer_opex_group(grp_lbl, sub_lbl, grp_lbl, opex_groups_tpl)
            _add_opex_entry(gk, gl, sub_lbl, amt, str(row.get("cost_center") or ""))

    cf_opx = cf.get("opex") or []
    opex_y1_cf = float(cf_opx[1]) if len(cf_opx) > 1 else float(assump.get("opex_annual") or 0.0)
    items_opex_sum = sum(g["total_base"] for g in grouped.values())

    if not grouped and opex_y1_cf > 0 and opex_groups_tpl:
        # Quando o projecto ainda só tem OPEX agregado por driver, mostra a estrutura de referência do sector
        weights = [0.35, 0.25, 0.20, 0.20]
        for idx, g in enumerate(opex_groups_tpl):
            w = weights[idx] if idx < len(weights) else (1.0 / max(1, len(opex_groups_tpl)))
            est_amt = round(opex_y1_cf * w, 2)
            _add_opex_entry(
                g["key"],
                g["label"],
                ", ".join(si["label"] for si in g["sub_items"]),
                est_amt,
                g["cost_center"],
            )
        items_opex_sum = sum(g["total_base"] for g in grouped.values())

    # Preserva ordem canónica da taxonomia sectorial + eventuais grupos personalizados no fim
    order_idx = {g["key"]: i for i, g in enumerate(opex_groups_tpl)}
    ordered_groups = sorted(grouped.values(), key=lambda g: (order_idx.get(g["key"], 999), -g["total_base"]))
    denom_opex = items_opex_sum if items_opex_sum > 0 else (opex_y1_cf or 1.0)
    for g in ordered_groups:
        g["share_pct"] = round((g["total_base"] / denom_opex * 100.0), 1) if denom_opex > 0 else 0.0
        for si in g["items"]:
            si["share_pct"] = round((si["annual_amount_base"] / denom_opex * 100.0), 1) if denom_opex > 0 else 0.0

    compliance_alerts = validate_revenue_streams_compliance(
        sector, country, raw_streams if isinstance(raw_streams, list) else None, language=language
    )

    return {
        "sector": tax["sector"],
        "country": tax["country"],
        "macro_tier": tax["macro_tier"],
        "macro_tier_label": tax["macro_tier_label"],
        "has_explicit_revenue_streams": bool(isinstance(raw_streams, list) and len(raw_streams) > 0),
        "has_explicit_opex_items": len(opex_items_src) > 0 or bool(assump.get("opex_breakdown")),
        "revenue_streams": streams_out,
        "total_revenue_y1_base": round(allowed_sum if allowed_sum > 0 else rev_y1_cf, 2),
        "regulatory_exclusions": exclusions,
        "regulatory_notes": notes_list,
        "compliance_alerts": compliance_alerts,
        "opex_groups": ordered_groups,
        "total_opex_y1_base": round(items_opex_sum if items_opex_sum > 0 else opex_y1_cf, 2),
        "revenue_growth_rate_pct": rev_growth,
        "opex_growth_rate_pct": float(assump.get("opex_growth_rate") or 0.0),
    }
