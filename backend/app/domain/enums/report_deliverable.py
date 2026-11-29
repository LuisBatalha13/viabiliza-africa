"""Formatos institucionais / finalidades de entrega para dossiers bancáveis."""

from __future__ import annotations

from enum import Enum


class ReportDeliverable(str, Enum):
    FEASIBILITY_STUDY = "feasibility_study"
    INVESTMENT_MEMO = "investment_memo"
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

    def meta(self) -> dict[str, str]:
        return _META[self]


_META: dict[ReportDeliverable, dict[str, str]] = {
    ReportDeliverable.FEASIBILITY_STUDY: {
        "id": "feasibility_study",
        "label_pt": "Feasibility Study (Estudo de Viabilidade Completo)",
        "label_en": "Full Feasibility Study",
        "badge_pt": "ESTUDO DE VIABILIDADE ECONÓMICO-FINANCEIRA (13 CAPÍTULOS)",
        "badge_en": "ECONOMIC & FINANCIAL FEASIBILITY STUDY (13 CHAPTERS)",
        "audience_pt": "Conselhos de Administração, Promotores, Auditorias & Reguladores",
    },
    ReportDeliverable.INVESTMENT_MEMO: {
        "id": "investment_memo",
        "label_pt": "Investment Memorandum (Comité de Investimento)",
        "label_en": "Investment Memorandum (IC)",
        "badge_pt": "INVESTMENT MEMORANDUM · COMITÉ DE INVESTIMENTO & PRIVATE EQUITY",
        "badge_en": "INVESTMENT MEMORANDUM · INVESTMENT COMMITTEE",
        "audience_pt": "Fundos Soberanos, Fundos de Capital de Risco & Investidores Institucionais",
    },
    ReportDeliverable.BUSINESS_CASE: {
        "id": "business_case",
        "label_pt": "Business Case Corporativo",
        "label_en": "Corporate Business Case",
        "badge_pt": "BUSINESS CASE ESTRATÉGICO & RETORNO SOBRE CAPITAL (ROIC / VPL)",
        "badge_en": "STRATEGIC BUSINESS CASE & CAPITAL ALLOCATION",
        "audience_pt": "Direcção Executiva & Sócios Estratégicos",
    },
    ReportDeliverable.BANK_FINANCING: {
        "id": "bank_financing",
        "label_pt": "Pedido de Financiamento Bancário (BAI / BFA / PAC)",
        "label_en": "Commercial Bank Credit Application",
        "badge_pt": "DOSSIÊ DE PEDIDO DE FINANCIAMENTO BANCÁRIO · AVISO BNA 10/2020",
        "badge_en": "COMMERCIAL BANK FINANCING REQUEST · BNA 10/2020",
        "audience_pt": "Banca Comercial Angolana (BAI, BFA, BIC, Millenium, Standard Bank)",
    },
    ReportDeliverable.PPP_PROJECT: {
        "id": "ppp_project",
        "label_pt": "Projecto de Parceria Público-Privada (PPP)",
        "label_en": "Public-Private Partnership (PPP) Dossier",
        "badge_pt": "ESTUDO DE VIABILIDADE PPP · VALUE FOR MONEY & PARTILHA DE RISCO",
        "badge_en": "PPP FEASIBILITY DOSSIER · VALUE FOR MONEY",
        "audience_pt": "Entidades Concedentes, Ministérios & Financiadores de Infraestruturas",
    },
    ReportDeliverable.PROJECT_FINANCE: {
        "id": "project_finance",
        "label_pt": "Project Finance (CFADS & Cobertura DSCR)",
        "label_en": "Project Finance Information Memorandum",
        "badge_pt": "PROJECT FINANCE DOSSIER · FLUXOS RING-FENCED & COBERTURA DSCR > 1.25x",
        "badge_en": "PROJECT FINANCE · RING-FENCED CFADS & DSCR > 1.25x",
        "audience_pt": "Sindicação Bancária, Engenheiros Independentes & Credores Sem Recurso",
    },
    ReportDeliverable.IFC_AFDB_BDA_DOSSIER: {
        "id": "ifc_afdb_bda_dossier",
        "label_pt": "Dossiê Multilateral / DFI (IFC · AfDB · BAD · BADEA · BDA)",
        "label_en": "DFI Appraisal Dossier (IFC / AfDB / BAD / BADEA / BDA)",
        "badge_pt": "DOSSIÊ BANCÁVEL PADRÃO DFI · IFC / AfDB / BAD / BADEA / BDA",
        "badge_en": "DFI BANKABLE DOSSIER · IFC / AfDB / BAD / BADEA / BDA",
        "audience_pt": "IFC, Banco Mundial, AfDB / BAD, BADEA, FADA, BDA & Fundos Internacionais",
    },
    ReportDeliverable.EXECUTIVE_SUMMARY_2P: {
        "id": "executive_summary_2p",
        "label_pt": "Resumo Executivo (2 Páginas · Teaser)",
        "label_en": "Executive Summary (2-Page Teaser)",
        "badge_pt": "RESUMO EXECUTIVO · TEASER DE DECISÃO BANCÁRIA & INVESTIDORES (2 PÁGINAS)",
        "badge_en": "EXECUTIVE SUMMARY · BANK & INVESTOR DECISION TEASER (2 PAGES)",
        "audience_pt": "Comités Executivos, Banqueiros & Investidores em Triagem Rápida",
    },
}
