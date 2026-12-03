"""Catalogo institucional do Modulo IPO & Corporate Valuation (PARTE I).

Bolsas africanas suportadas: BODIVA (AO), JSE (ZA), NGX (NG), EGX (EG),
Casablanca Stock Exchange (MA), BVM (MZ), Bolsa de Valores de Cabo Verde (CV).
Inclui checklist especifica por bolsa, Checklist Universal Africana, Documentos
Corporativos obrigatorios e frentes de Due Diligence.
"""

from __future__ import annotations

from typing import Any


AFRICAN_EXCHANGES: dict[str, dict[str, Any]] = {
    "BODIVA": {
        "code": "BODIVA",
        "name_pt": "BODIVA — Bolsa de Dívida e Valores de Angola",
        "name_en": "BODIVA — Angola Debt and Securities Exchange",
        "country": "AO",
        "currency": "AOA",
        "regulator": "CMC (Comissão do Mercado de Capitais) & BNA",
        "min_audit_years": 3,
        "accounting_standard": "PGC Angola / IFRS",
        "segments_pt": ["Mercado de Acções (MBA)", "Mercado de PME / Dívida Corporativa"],
        "segments_en": ["Main Equity Board (MBA)", "SME / Corporate Debt Market"],
        "benchmark_pe": 9.5,
        "benchmark_ev_ebitda": 5.5,
        "benchmark_pbv": 1.4,
        "free_float_min_pct": 15.0,
    },
    "JSE": {
        "code": "JSE",
        "name_pt": "JSE — Johannesburg Stock Exchange (África do Sul)",
        "name_en": "JSE — Johannesburg Stock Exchange (South Africa)",
        "country": "ZA",
        "currency": "ZAR",
        "regulator": "FSCA, JSE Listings Requirements & King IV Code",
        "min_audit_years": 3,
        "accounting_standard": "Full IFRS & JSE Listing Rules",
        "segments_pt": ["Main Board", "AltX (Growth / SME)"],
        "segments_en": ["Main Board", "AltX (High-Growth SME)"],
        "benchmark_pe": 13.5,
        "benchmark_ev_ebitda": 7.5,
        "benchmark_pbv": 2.1,
        "free_float_min_pct": 20.0,
    },
    "NGX": {
        "code": "NGX",
        "name_pt": "NGX — Nigerian Exchange (Nigéria)",
        "name_en": "NGX — Nigerian Exchange (Nigeria)",
        "country": "NG",
        "currency": "NGN",
        "regulator": "SEC Nigeria & NGX Regulation (CAMA 2020)",
        "min_audit_years": 5,
        "accounting_standard": "IFRS (FRCN Nigeria)",
        "segments_pt": ["Premium Board", "Main Board", "Growth Board"],
        "segments_en": ["Premium Board", "Main Board", "Growth Board"],
        "benchmark_pe": 10.5,
        "benchmark_ev_ebitda": 6.0,
        "benchmark_pbv": 1.6,
        "free_float_min_pct": 20.0,
    },
    "EGX": {
        "code": "EGX",
        "name_pt": "EGX — Egyptian Exchange (Egipto)",
        "name_en": "EGX — The Egyptian Exchange (Egypt)",
        "country": "EG",
        "currency": "EGP",
        "regulator": "FRA (Financial Regulatory Authority) & EGX",
        "min_audit_years": 3,
        "accounting_standard": "EAS / IFRS",
        "segments_pt": ["Main Market", "NILEX (PME / Crescimento)"],
        "segments_en": ["Main Market", "NILEX (SME Growth)"],
        "benchmark_pe": 11.0,
        "benchmark_ev_ebitda": 6.2,
        "benchmark_pbv": 1.7,
        "free_float_min_pct": 25.0,
    },
    "CSE": {
        "code": "CSE",
        "name_pt": "Casablanca Stock Exchange (Marrocos)",
        "name_en": "Casablanca Stock Exchange (Morocco)",
        "country": "MA",
        "currency": "MAD",
        "regulator": "AMMC (Autorité Marocaine du Marché des Capitaux)",
        "min_audit_years": 3,
        "accounting_standard": "IFRS / CGNC Marocain",
        "segments_pt": ["Marché Principal", "Marché Alternatif"],
        "segments_en": ["Main Market", "Alternative Growth Market"],
        "benchmark_pe": 15.0,
        "benchmark_ev_ebitda": 8.0,
        "benchmark_pbv": 2.2,
        "free_float_min_pct": 20.0,
    },
    "BVM": {
        "code": "BVM",
        "name_pt": "BVM — Bolsa de Valores de Moçambique",
        "name_en": "BVM — Mozambique Stock Exchange",
        "country": "MZ",
        "currency": "MZN",
        "regulator": "Banco de Moçambique & IGEPE / CMVM",
        "min_audit_years": 3,
        "accounting_standard": "PGC-NIRF Moçambique (IFRS)",
        "segments_pt": ["Primeiro Mercado (Oficial)", "Segundo Mercado (PME)"],
        "segments_en": ["Official Main Market", "Second Tier (SME)"],
        "benchmark_pe": 9.0,
        "benchmark_ev_ebitda": 5.2,
        "benchmark_pbv": 1.3,
        "free_float_min_pct": 15.0,
    },
    "BVC": {
        "code": "BVC",
        "name_pt": "BVC — Bolsa de Valores de Cabo Verde",
        "name_en": "BVC — Cabo Verde Stock Exchange",
        "country": "CV",
        "currency": "CVE",
        "regulator": "AGMVM / Banco de Cabo Verde (BCV)",
        "min_audit_years": 3,
        "accounting_standard": "SNCRF Cabo Verde / IFRS",
        "segments_pt": ["Mercado Oficial de Cotações", "Segundo Mercado / ESG Bonds"],
        "segments_en": ["Official Listing Market", "Second Tier / ESG Bonds"],
        "benchmark_pe": 10.0,
        "benchmark_ev_ebitda": 5.8,
        "benchmark_pbv": 1.4,
        "free_float_min_pct": 15.0,
    },
}


CORPORATE_DOCUMENTS_CHECKLIST: tuple[dict[str, str], ...] = (
    {"code": "corp_legal", "category": "corporate", "label_pt": "Constituição Legal da Sociedade", "label_en": "Certificate of Incorporation"},
    {"code": "corp_cert", "category": "corporate", "label_pt": "Certidão Comercial Actualizada", "label_en": "Commercial Registry Extract"},
    {"code": "corp_bylaws", "category": "corporate", "label_pt": "Estatutos da Empresa Actualizados", "label_en": "Updated Articles of Association / Bylaws"},
    {"code": "corp_licenses", "category": "corporate", "label_pt": "Licenças Operacionais e Alvarás Sectoriais", "label_en": "Operating & Regulatory Licenses"},
    {"code": "corp_tax", "category": "corporate", "label_pt": "Registos e Certidões Fiscais", "label_en": "Tax Registration & Clearance Certificates"},
    {"code": "corp_ubo", "category": "corporate", "label_pt": "Registo de Beneficiário Efectivo (UBO)", "label_en": "Ultimate Beneficial Owner (UBO) Register"},
    {"code": "corp_sha", "category": "corporate", "label_pt": "Pactos Sociais / Acordos Parassociais", "label_en": "Shareholders Agreement"},
    {"code": "corp_cap", "category": "corporate", "label_pt": "Estrutura Accionista Auditada", "label_en": "Audited Shareholding Structure"},
)

GOVERNANCE_DOCUMENTS_CHECKLIST: tuple[dict[str, str], ...] = (
    {"code": "gov_orgchart", "category": "governance", "label_pt": "Organograma e Segregação de Funções", "label_en": "Org Chart & Segregation of Duties"},
    {"code": "gov_board", "category": "governance", "label_pt": "Conselho de Administração (c/ Independentes)", "label_en": "Board of Directors (incl. Non-Executive)"},
    {"code": "gov_fiscal", "category": "governance", "label_pt": "Conselho Fiscal em Funções", "label_en": "Supervisory / Fiscal Board"},
    {"code": "gov_audit_comm", "category": "governance", "label_pt": "Comité de Auditoria e Risco", "label_en": "Audit & Risk Committee"},
    {"code": "gov_ethics", "category": "governance", "label_pt": "Código de Ética e Conduta", "label_en": "Code of Ethics & Conduct"},
    {"code": "gov_compliance", "category": "governance", "label_pt": "Política de Compliance & Compliance Officer", "label_en": "Compliance Policy & Officer"},
    {"code": "gov_anticorr", "category": "governance", "label_pt": "Política Anticorrupção e PLD/CFT", "label_en": "Anti-Bribery, Corruption & AML/CFT Policy"},
    {"code": "gov_esg", "category": "governance", "label_pt": "Política ESG e ESG Officer", "label_en": "ESG Policy & Designated ESG Officer"},
)

DUE_DILIGENCE_STREAMS: tuple[dict[str, str], ...] = (
    {"code": "dd_legal", "category": "due_diligence", "label_pt": "Due Diligence Jurídica (Contratos, Litígios, PI)", "label_en": "Legal Due Diligence (Contracts, Litigation, IP)"},
    {"code": "dd_financial", "category": "due_diligence", "label_pt": "Due Diligence Financeira (3–5 Anos Auditados & QofE)", "label_en": "Financial Due Diligence (3–5 Yrs Audited & Quality of Earnings)"},
    {"code": "dd_tax", "category": "due_diligence", "label_pt": "Due Diligence Fiscal (Certidão, Histórico, Parecer)", "label_en": "Tax Due Diligence (Clearance, Tax History, Opinion)"},
    {"code": "dd_operational", "category": "due_diligence", "label_pt": "Due Diligence Operacional & RH", "label_en": "Operational & Human Capital Due Diligence"},
    {"code": "dd_tech", "category": "due_diligence", "label_pt": "Due Diligence Tecnológica & Cibersegurança", "label_en": "Technology & Cybersecurity Due Diligence"},
)

EXCHANGE_CHECKLISTS: dict[str, list[dict[str, str]]] = {
    "BODIVA": [
        {"code": "bodiva_bylaws", "pillar": "Requisitos Societários", "label_pt": "Estatutos actualizados (Sociedade Aberta)", "label_en": "Updated Articles of Association (Public Co.)"},
        {"code": "bodiva_board", "pillar": "Requisitos Societários", "label_pt": "Conselho de Administração & Conselho Fiscal nomeados", "label_en": "Board of Directors & Supervisory Board appointed"},
        {"code": "bodiva_auditor", "pillar": "Requisitos Societários", "label_pt": "Auditor Externo registado na CMC", "label_en": "External Auditor registered with CMC"},
        {"code": "bodiva_gov_rep", "pillar": "Requisitos Societários", "label_pt": "Relatório de Governação Corporativa", "label_en": "Corporate Governance Report"},
        {"code": "bodiva_fs3", "pillar": "Financeiro", "label_pt": "3 anos de Demonstrações Financeiras Auditadas (PGC/IFRS)", "label_en": "3 Years Audited Financial Statements (PGC/IFRS)"},
        {"code": "bodiva_mgmt", "pillar": "Financeiro", "label_pt": "Relatório de Gestão & Plano de Negócios 5 Anos", "label_en": "Management Report & 5-Year Business Plan"},
        {"code": "bodiva_val", "pillar": "Financeiro", "label_pt": "Relatório de Valuation Independente", "label_en": "Independent Valuation Report"},
        {"code": "bodiva_dd_legal", "pillar": "Jurídico", "label_pt": "Due Diligence Legal + Certidões (Comercial, Fiscal, INSS)", "label_en": "Legal DD + Commercial, Tax & INSS Clearances"},
        {"code": "bodiva_prospectus", "pillar": "Mercado", "label_pt": "Prospecto de Oferta Pública + Roadshow + Market Sounding", "label_en": "Public Offer Prospectus + Investor Presentation + Sounding"},
    ],
    "JSE": [
        {"code": "jse_king4", "pillar": "Corporate Governance", "label_pt": "Conformidade Código King IV & Directores Independentes", "label_en": "King IV Compliance & Independent Directors"},
        {"code": "jse_esg", "pillar": "Corporate Governance", "label_pt": "ESG Disclosure Framework & Relatório Integrado", "label_en": "ESG Disclosure Framework & Integrated Report"},
        {"code": "jse_committees", "pillar": "Corporate Governance", "label_pt": "Audit Committee & Risk Committee constituídos", "label_en": "Audit Committee & Risk Committee constituted"},
        {"code": "jse_ifrs", "pillar": "Finance", "label_pt": "IFRS Completo (3 Anos Auditados)", "label_en": "Full IFRS (3 Years Audited)"},
        {"code": "jse_sponsor", "pillar": "Finance", "label_pt": "Financial Advisor & Sponsor Aprovado pela JSE", "label_en": "Financial Advisor & JSE-Approved Sponsor"},
    ],
    "NGX": [
        {"code": "ngx_sec", "pillar": "Regulatory", "label_pt": "Aprovação SEC Nigeria & NGX Listing Approval", "label_en": "SEC Nigeria & NGX Listing Approval"},
        {"code": "ngx_code", "pillar": "Regulatory", "label_pt": "Corporate Governance Code (CAMA 2020 / FRCN)", "label_en": "NGX / FRCN Corporate Governance Code"},
        {"code": "ngx_fs5", "pillar": "Financial", "label_pt": "3–5 Anos Demonstrações Financeiras Auditadas (IFRS)", "label_en": "3–5 Years Audited IFRS Financial Statements"},
        {"code": "ngx_val_fairness", "pillar": "Financial", "label_pt": "Valuation Report & Fairness Opinion Independente", "label_en": "Independent Valuation & Fairness Opinion"},
    ],
    "EGX": [
        {"code": "egx_prospectus", "pillar": "Market", "label_pt": "Prospecto aprovado pela FRA / EGX", "label_en": "FRA / EGX Approved Prospectus"},
        {"code": "egx_dd", "pillar": "Governance", "label_pt": "Due Diligence Completa & Legal Opinion", "label_en": "Full Due Diligence & Legal Opinion"},
        {"code": "egx_fs", "pillar": "Financial", "label_pt": "Financial Statements Auditados & Market Valuation", "label_en": "Audited Financial Statements & Market Valuation"},
    ],
    "CSE": [
        {"code": "cse_ammc", "pillar": "Regulatory", "label_pt": "Visto AMMC & Prospecto Oficial", "label_en": "AMMC Approval & Official Prospectus"},
        {"code": "cse_ifrs", "pillar": "Financial", "label_pt": "Demonstrações Financeiras IFRS & Estrutura Accionista", "label_en": "IFRS Financials & Verified Shareholder Structure"},
        {"code": "cse_esg", "pillar": "ESG", "label_pt": "ESG Reporting & Governação Corporativa", "label_en": "ESG Reporting & Corporate Governance Compliance"},
    ],
    "BVM": [
        {"code": "bvm_fs", "pillar": "Financeiro", "label_pt": "Demonstrações Financeiras Auditadas & Auditor Externo", "label_en": "Audited Financial Statements & External Auditor"},
        {"code": "bvm_prospectus", "pillar": "Mercado", "label_pt": "Prospecto de Admissão à Cotação na BVM", "label_en": "BVM Listing Prospectus"},
        {"code": "bvm_val", "pillar": "Financeiro", "label_pt": "Valuation Independente & Estrutura de Governação", "label_en": "Independent Valuation & Corporate Governance"},
    ],
    "BVC": [
        {"code": "bvc_ifrs", "pillar": "Financeiro", "label_pt": "Demonstrações Financeiras IFRS & Auditor Independente", "label_en": "IFRS Financial Statements & Independent Auditor"},
        {"code": "bvc_prospectus", "pillar": "Mercado", "label_pt": "Prospecto AGMVM/BVC & Business Plan", "label_en": "AGMVM/BVC Prospectus & Business Plan"},
        {"code": "bvc_val", "pillar": "Financeiro", "label_pt": "Avaliação Independente (Valuation Report)", "label_en": "Independent Valuation Report"},
    ],
}

BIG_FOUR_DELIVERABLES: tuple[dict[str, str], ...] = (
    {"code": "business_plan", "doc_type": "report_deliverable", "label_pt": "Business Plan (5–10 Anos / 100+ págs)", "label_en": "Institutional Business Plan (5–10 Yrs)"},
    {"code": "feasibility_study", "doc_type": "report_deliverable", "label_pt": "Estudo de Viabilidade Económica e Financeira", "label_en": "Bankable Feasibility Study"},
    {"code": "ipo_excel_model", "doc_type": "xlsx", "label_pt": "Modelo Financeiro Integrado de IPO (9 Abas Excel)", "label_en": "Integrated 9-Tab IPO Excel Financial Model"},
    {"code": "valuation_10ch", "doc_type": "pdf_docx", "label_pt": "Relatório Final de Valuation (10 Capítulos)", "label_en": "Investment Bank Valuation Report (10 Chapters)"},
    {"code": "due_diligence_pack", "doc_type": "pdf_docx", "label_pt": "Due Diligence Completa (Financeira, Fiscal, Jurídica, Ops, Tech)", "label_en": "5-Stream Due Diligence Report"},
    {"code": "governance_esg_pack", "doc_type": "pdf_docx", "label_pt": "Relatório ESG & Governação Corporativa", "label_en": "Integrated ESG & Corporate Governance Report"},
    {"code": "ipo_prospectus", "doc_type": "pdf_docx", "label_pt": "Prospecto Preliminar de IPO (Capa + 14 Capítulos)", "label_en": "Preliminary IPO Prospectus (14 Chapters)"},
    {"code": "legal_audit_growth_pack", "doc_type": "pdf_docx", "label_pt": "Parecer Jurídico, Carta do Auditor, Gestão de Riscos & Pós-IPO", "label_en": "Legal Opinion, Auditor Comfort Draft, Risk & Post-IPO Plan"},
    {"code": "investor_deck", "doc_type": "pptx", "label_pt": "Apresentação para Investidores / Roadshow Pitch Deck", "label_en": "IPO Investor Roadshow Pitch Deck (.pptx)"},
    {"code": "data_room", "doc_type": "workspace", "label_pt": "Data Room Virtual & Checklist de Prontidão para Bolsa", "label_en": "Virtual Data Room & Exchange Readiness Checklist"},
)


def get_exchange_spec(exchange_code: str | None) -> dict[str, Any]:
    key = (exchange_code or "BODIVA").strip().upper()
    return AFRICAN_EXCHANGES.get(key, AFRICAN_EXCHANGES["BODIVA"])


def build_default_checklist_state(exchange_code: str | None) -> dict[str, str]:
    """Inicializa todos os itens do checklist (Bolsa + Universal + Corp + DD) como pending."""
    key = (exchange_code or "BODIVA").strip().upper()
    state: dict[str, str] = {}
    for item in CORPORATE_DOCUMENTS_CHECKLIST + GOVERNANCE_DOCUMENTS_CHECKLIST + DUE_DILIGENCE_STREAMS:
        state[item["code"]] = "pending"
    for item in EXCHANGE_CHECKLISTS.get(key, EXCHANGE_CHECKLISTS["BODIVA"]):
        state[item["code"]] = "pending"
    return state


def get_exchange_checklist_items(exchange_code: str | None) -> list[dict[str, str]]:
    key = (exchange_code or "BODIVA").strip().upper()
    items: list[dict[str, str]] = []
    for item in EXCHANGE_CHECKLISTS.get(key, EXCHANGE_CHECKLISTS["BODIVA"]):
        items.append({**item, "group": f"Bolsa ({key})"})
    for item in CORPORATE_DOCUMENTS_CHECKLIST:
        items.append({**item, "pillar": "Documentos Corporativos", "group": "Documentos Corporativos"})
    for item in GOVERNANCE_DOCUMENTS_CHECKLIST:
        items.append({**item, "pillar": "Governação Corporativa", "group": "Checklist Universal Africana"})
    for item in DUE_DILIGENCE_STREAMS:
        items.append({**item, "pillar": "Due Diligence & Auditoria", "group": "Due Diligence (5 Frentes)"})
    return items
