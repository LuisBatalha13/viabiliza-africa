"""Catálogo SSoT de Parcerias Institucionais, Ofícios-Tipo, Tipos de Anexos e Validações."""

from __future__ import annotations

from typing import Any

PARTNER_TYPES: tuple[str, ...] = (
    "professional_order",
    "university",
    "bank",
    "dfi",
    "government",
    "association",
    "enterprise",
    "media",
    "other",
)

PARTNERSHIP_STATUSES: tuple[str, ...] = (
    "prospect",
    "contacted",
    "proposal_sent",
    "negotiation",
    "pilot_90d",
    "active_partner",
    "suspended",
)

PUBLIC_FEED_ACTIVE_STATUSES: frozenset[str] = frozenset({"pilot_90d", "active_partner"})

PARTNERSHIP_DOCUMENT_TYPES: tuple[str, ...] = (
    "outreach_letter",
    "signed_protocol",
    "proposal",
    "logo_brand",
    "minutes",
    "other",
)

ALLOWED_ATTACHMENT_MIMES: frozenset[str] = frozenset(
    {
        "application/pdf",
        "image/png",
        "image/jpeg",
        "image/webp",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    }
)

MAX_ATTACHMENT_BYTES = 2 * 1024 * 1024  # 2 MB por anexo inline seguro no serverless

PARTNERSHIP_PROGRAM_TEMPLATES: list[dict[str, Any]] = [
    {
        "id": "oea_eac",
        "partner_type": "professional_order",
        "acronym": "OEA",
        "title_pt": "Ordem dos Economistas (EAC · Economista Avaliador Certificado)",
        "title_en": "Economists Association (Certified Valuation Economist)",
        "title_fr": "Ordre des Économistes (Économiste Évaluateur Certifié)",
        "summary_pt": "Certificação EAC, estudos sectoriais, observatórios económicos, mentoria e estágios · Protocolo 3 anos.",
        "summary_en": "EAC certification, sector studies, economic observatories, mentorship & internships · 3-year protocol.",
        "summary_fr": "Certification EAC, études sectorielles, observatoires, mentorat & stages · Protocole de 3 ans.",
        "revenue_split": "80% ViabilizA+ / 10% Ordem / 10% Fundo (Formação & Certificação Conjunta)",
    },
    {
        "id": "ocpca_cci",
        "partner_type": "professional_order",
        "acronym": "OCPCA",
        "title_pt": "Contabilistas & Peritos (CCI · Contabilista Consultor de Investimentos)",
        "title_en": "Certified Accountants Body (Investment Advisory Accountant)",
        "title_fr": "Ordre des Comptables (Comptable Conseiller en Investissements)",
        "summary_pt": "Capacitação em projecções financeiras, acesso PME ao crédito, Biblioteca Nacional de Modelos e Centro de Apoio · 3 anos.",
        "summary_en": "Financial forecasting training, SME credit readiness, National Model Library & Technical Helpdesk · 3 years.",
        "summary_fr": "Formation en prévisions financières, crédit PME, Bibliothèque de Modèles & Centre d'Appui · 3 ans.",
        "revenue_split": "80% ViabilizA+ / 10% Ordem / 10% Fundo (Formação & Certificação Conjunta)",
    },
    {
        "id": "oeang_selo",
        "partner_type": "professional_order",
        "acronym": "OEAng",
        "title_pt": "Ordem dos Engenheiros (Selo Estudo Técnico-Económico Certificado)",
        "title_en": "Engineers Order (Certified Technical-Economic Study Seal)",
        "title_fr": "Ordre des Ingénieurs (Label Étude Technico-Économique Certifiée)",
        "summary_pt": "Integração viabilidade técnica e financeira em Construção, Energia, Águas, Agro, Minas e Indústria + revisão técnica.",
        "summary_en": "Technical & economic integration across Construction, Energy, Water, Agro, Mining & Industry + peer review.",
        "summary_fr": "Intégration technique et financière dans Construction, Énergie, Eau, Agro, Mines & Industrie.",
        "revenue_split": "80% ViabilizA+ / 10% Ordem / 10% Fundo (Apenas Formação & Certificação Conjunta)",
    },
    {
        "id": "academia_univ",
        "partner_type": "university",
        "acronym": "UNI",
        "title_pt": "Universidades & Centros I&D (Academia Viabiliza)",
        "title_en": "Universities & R&D Centers (Viabiliza Academy)",
        "title_fr": "Universités & Centres R&D (Académie Viabiliza)",
        "summary_pt": "Licenças académicas, casos angolanos/africanos, TFC/dissertações, formação de docentes, estágios e Piloto 90 Dias.",
        "summary_en": "Academic licenses, African case studies, thesis research, faculty training, internships & 90-day pilot.",
        "summary_fr": "Licences académiques, cas africains, thèses/mémoires, formation d'enseignants, stages & Pilote 90 Jours.",
        "revenue_split": "80% ViabilizA+ / 10% Universidade / 10% Fundo (Formação & Certificação Conjunta · Outras receitas excluídas)",
    },
]
