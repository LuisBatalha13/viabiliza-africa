"""Formatos institucionais / finalidades de entrega para dossiers bancáveis."""

from __future__ import annotations

from enum import Enum


class ReportDeliverable(str, Enum):
    FEASIBILITY_STUDY = "feasibility_study"
    INVESTMENT_MEMO = "investment_memo"
    EQUITY_VALUATION = "equity_valuation"
    BUSINESS_CASE = "business_case"
    BANK_FINANCING = "bank_financing"
    PPP_PROJECT = "ppp_project"
    PROJECT_FINANCE = "project_finance"
    IFC_AFDB_BDA_DOSSIER = "ifc_afdb_bda_dossier"
    EXECUTIVE_SUMMARY_2P = "executive_summary_2p"

    @classmethod
    def values(cls) -> list[str]:
        return [item.value for item in cls]

    @classmethod
    def is_valid(cls, value: str) -> bool:
        return value in cls.values()

    @classmethod
    def resolve(cls, value: str | None) -> "ReportDeliverable":
        key = (value or "").strip().lower()
        for item in cls:
            if item.value == key:
                return item
        return cls.FEASIBILITY_STUDY

    def meta(self, lang: str = "pt") -> dict[str, str]:
        m = dict(_META[self])
        lcode = (lang or "pt").strip().lower()
        if lcode.startswith("fr") and "label_fr" not in m:
            from app.domain.catalog.report_i18n_fr import translate_en_to_fr_report_text

            m["label_fr"] = translate_en_to_fr_report_text(m["label_en"])
            m["badge_fr"] = translate_en_to_fr_report_text(m["badge_en"])
            m["audience_fr"] = translate_en_to_fr_report_text(m["audience_en"])
        return m


_META: dict[ReportDeliverable, dict[str, str]] = {
    ReportDeliverable.FEASIBILITY_STUDY: {
        "id": "feasibility_study",
        "label_pt": "Feasibility Study (Estudo de Viabilidade Completo)",
        "label_en": "Full Feasibility Study",
        "badge_pt": "ESTUDO DE VIABILIDADE ECONÓMICO-FINANCEIRA (22 CAPÍTULOS)",
        "badge_en": "ECONOMIC & FINANCIAL FEASIBILITY STUDY (22 CHAPTERS)",
        "audience_pt": "Conselhos de Administração, Promotores, Auditorias & Reguladores",
        "audience_en": "Boards of Directors, Sponsors, Auditors & Regulators",
    },
    ReportDeliverable.INVESTMENT_MEMO: {
        "id": "investment_memo",
        "label_pt": "Investment Memorandum (Comité de Investimento)",
        "label_en": "Investment Memorandum (IC)",
        "badge_pt": "INVESTMENT MEMORANDUM · COMITÉ DE INVESTIMENTO & PRIVATE EQUITY",
        "badge_en": "INVESTMENT MEMORANDUM · INVESTMENT COMMITTEE",
        "audience_pt": "Fundos Soberanos, Fundos de Capital de Risco & Investidores Institucionais",
        "audience_en": "Sovereign Wealth Funds, Private Equity & Institutional Investors",
    },
    ReportDeliverable.EQUITY_VALUATION: {
        "id": "equity_valuation",
        "label_pt": "Relatório de Valuation Geral / Internacional (DCF, Múltiplos & Opções Reais)",
        "label_en": "International Equity Valuation Report (DCF, Multiples & Real Options)",
        "badge_pt": "RELATÓRIO DE VALUATION · DCF, MÚLTIPLOS EV/EBITDA & OPÇÕES REAIS BLACK-SCHOLES",
        "badge_en": "EQUITY VALUATION REPORT · DCF, EV/EBITDA MULTIPLES & BLACK-SCHOLES REAL OPTIONS",
        "audience_pt": "Accionistas, Fundos de Private Equity, Bancos de Investimento & Parceiros M&A",
        "audience_en": "Shareholders, Private Equity, Investment Banks & M&A Partners",
    },
    ReportDeliverable.BUSINESS_CASE: {
        "id": "business_case",
        "label_pt": "Business Case Corporativo",
        "label_en": "Corporate Business Case",
        "badge_pt": "BUSINESS CASE ESTRATÉGICO & RETORNO SOBRE CAPITAL (ROIC / VPL)",
        "badge_en": "STRATEGIC BUSINESS CASE & CAPITAL ALLOCATION",
        "audience_pt": "Direcção Executiva & Sócios Estratégicos",
        "audience_en": "Executive Board & Strategic Partners",
    },
    ReportDeliverable.BANK_FINANCING: {
        "id": "bank_financing",
        "label_pt": "Pedido de Financiamento Bancário",
        "label_en": "Commercial Bank Credit Application",
        "badge_pt": "DOSSIÊ DE PEDIDO DE FINANCIAMENTO BANCÁRIO · SADC / BNA",
        "badge_en": "COMMERCIAL BANK FINANCING REQUEST · CREDIT COMMITTEE",
        "audience_pt": "Banca Comercial & Bancos de Desenvolvimento Regionais",
        "audience_en": "Commercial Banks & Regional Development Lenders",
    },
    ReportDeliverable.PPP_PROJECT: {
        "id": "ppp_project",
        "label_pt": "Projecto de Parceria Público-Privada (PPP)",
        "label_en": "Public-Private Partnership (PPP) Dossier",
        "badge_pt": "ESTUDO DE VIABILIDADE PPP · VALUE FOR MONEY & PARTILHA DE RISCO",
        "badge_en": "PPP FEASIBILITY DOSSIER · VALUE FOR MONEY",
        "audience_pt": "Entidades Concedentes, Ministérios & Financiadores de Infraestruturas",
        "audience_en": "Contracting Authorities, Ministries & Infrastructure Financiers",
    },
    ReportDeliverable.PROJECT_FINANCE: {
        "id": "project_finance",
        "label_pt": "Project Finance (CFADS & Cobertura DSCR)",
        "label_en": "Project Finance Information Memorandum",
        "badge_pt": "PROJECT FINANCE DOSSIER · FLUXOS RING-FENCED & COBERTURA DSCR > 1.25x",
        "badge_en": "PROJECT FINANCE · RING-FENCED CFADS & DSCR > 1.25x",
        "audience_pt": "Sindicação Bancária, Engenheiros Independentes & Credores Sem Recurso",
        "audience_en": "Banking Syndicates, Independent Engineers & Non-Recourse Lenders",
    },
    ReportDeliverable.IFC_AFDB_BDA_DOSSIER: {
        "id": "ifc_afdb_bda_dossier",
        "label_pt": "Dossiê Multilateral / DFI (IFC · AfDB · BAD · UNIDO · BDA)",
        "label_en": "DFI Appraisal Dossier (IFC / AfDB / World Bank / UNIDO)",
        "badge_pt": "DOSSIÊ BANCÁVEL PADRÃO DFI · IFC / AfDB / WORLD BANK / UNIDO",
        "badge_en": "DFI BANKABLE DOSSIER · IFC / AfDB / WORLD BANK / UNIDO",
        "audience_pt": "IFC, Banco Mundial, AfDB / BAD, UNIDO, BADEA, FADA & BDA",
        "audience_en": "IFC, World Bank, AfDB, UNIDO, ADB & Development Finance Institutions",
    },
    ReportDeliverable.EXECUTIVE_SUMMARY_2P: {
        "id": "executive_summary_2p",
        "label_pt": "Resumo Executivo (2 Páginas · Teaser)",
        "label_en": "Executive Summary (2-Page Teaser)",
        "badge_pt": "RESUMO EXECUTIVO · TEASER DE DECISÃO BANCÁRIA & INVESTIDORES (2 PÁGINAS)",
        "badge_en": "EXECUTIVE SUMMARY · BANK & INVESTOR DECISION TEASER (2 PAGES)",
        "audience_pt": "Comités Executivos, Banqueiros & Investidores em Triagem Rápida",
        "audience_en": "Executive Committees, Bankers & Investors (Rapid Screening)",
    },
}
