"""Catálogo SSoT de Responsabilidade Técnica, Cédula Profissional e Enquadramento Legal (PT / EN / FR).

Permite que Economistas, Contabilistas, Auditores/Revisor Oficial de Contas, Analistas
Financeiros e Gestores Certificados subscrevam e assinem Estudos de Viabilidade,
Demonstrações de Resultados (Previsionais), Balanços (Previsionais) e Contracapas em
conformidade com a legislação profissional aplicável em Angola, SADC e África.
"""

from __future__ import annotations

from typing import Any

from app.domain.catalog.report_i18n_fr import normalize_report_lang, trilingue

SIGNATORY_CATEGORIES: dict[str, dict[str, Any]] = {
    "economist": {
        "pt": "Economista Certificado",
        "en": "Certified Economist",
        "fr": "Économiste Certifié",
        "short_pt": "Economista",
        "short_en": "Economist",
        "short_fr": "Économiste",
        "statutory_historical_audit": False,
    },
    "accountant": {
        "pt": "Contabilista Certificado",
        "en": "Certified Accountant",
        "fr": "Comptable Certifié",
        "short_pt": "Contabilista",
        "short_en": "Accountant",
        "short_fr": "Comptable",
        "statutory_historical_audit": True,
    },
    "chartered_accountant": {
        "pt": "Perito Contabilista / Revisor Oficial de Contas",
        "en": "Chartered Accountant / Statutory Auditor",
        "fr": "Expert-Comptable / Commissaire aux Comptes",
        "short_pt": "Perito Contabilista",
        "short_en": "Chartered Accountant",
        "short_fr": "Expert-Comptable",
        "statutory_historical_audit": True,
    },
    "financial_analyst": {
        "pt": "Analista Financeiro & Avaliação Certificado",
        "en": "Certified Financial & Valuation Analyst",
        "fr": "Analyste Financier & Évaluateur Certifié",
        "short_pt": "Analista Financeiro",
        "short_en": "Financial Analyst",
        "short_fr": "Analyste Financier",
        "statutory_historical_audit": False,
    },
    "manager": {
        "pt": "Gestor / Director Técnico de Projectos Certificado",
        "en": "Certified Project & Finance Manager",
        "fr": "Gestionnaire / Directeur Technique Certifié",
        "short_pt": "Gestor Certificado",
        "short_en": "Certified Manager",
        "short_fr": "Gestionnaire Certifié",
        "statutory_historical_audit": False,
    },
    "engineer": {
        "pt": "Engenheiro Especialista Certificado",
        "en": "Certified Specialist Engineer",
        "fr": "Ingénieur Spécialiste Certifié",
        "short_pt": "Engenheiro",
        "short_en": "Engineer",
        "short_fr": "Ingénieur",
        "statutory_historical_audit": False,
    },
    "other": {
        "pt": "Especialista Técnico / Consultor Responsável",
        "en": "Technical Specialist / Lead Advisor",
        "fr": "Spécialiste Technique / Conseiller Principal",
        "short_pt": "Especialista Técnico",
        "short_en": "Technical Specialist",
        "short_fr": "Spécialiste Technique",
        "statutory_historical_audit": False,
    },
}

DEFAULT_ORDER_BY_CATEGORY_AND_COUNTRY: dict[str, dict[str, str]] = {
    "AO": {
        "economist": "OEA — Ordem dos Economistas de Angola",
        "accountant": "OCPCA — Ordem dos Contabilistas e Peritos Contabilistas de Angola",
        "chartered_accountant": "OCPCA — Perito Contabilista Certificado",
        "financial_analyst": "CMC / CFA / OEA — Mercado de Capitais",
        "manager": "Ordem / Associação Profissional de Gestão",
        "engineer": "OEAng — Ordem dos Engenheiros de Angola",
    },
    "MZ": {
        "economist": "AMECON / Ordem Económica de Moçambique",
        "accountant": "OCAM — Ordem dos Contabilistas e Auditores de Moçambique",
        "chartered_accountant": "OCAM — Auditor Certificado",
        "financial_analyst": "CFA / BVM Financial Advisory",
        "manager": "Câmara de Consultores / Gestão",
        "engineer": "OrdEng — Ordem dos Engenheiros de Moçambique",
    },
    "ZA": {
        "economist": "ESSA — Economic Society of South Africa",
        "accountant": "SAIPA — South African Institute of Professional Accountants",
        "chartered_accountant": "SAICA — CA(SA)",
        "financial_analyst": "CFA Institute / JSE Sponsor",
        "manager": "IoDSA / Certified Management Advisor",
        "engineer": "ECSA — Engineering Council of South Africa",
    },
    "NG": {
        "economist": "NES — Nigerian Economic Society",
        "accountant": "ANAN — Association of National Accountants of Nigeria",
        "chartered_accountant": "ICAN — Institute of Chartered Accountants of Nigeria",
        "financial_analyst": "CFA Society Nigeria / CIS",
        "manager": "NIM — Nigerian Institute of Management",
        "engineer": "COREN / NSE — Nigerian Society of Engineers",
    },
    "KE": {
        "economist": "ESK — Economists Society of Kenya",
        "accountant": "ICPAK — Certified Public Accountant (CPA-K)",
        "chartered_accountant": "ICPAK — Practising Auditor",
        "financial_analyst": "ICIFA / CFA Society East Africa",
        "manager": "KIM — Kenya Institute of Management",
        "engineer": "EBK / IEK — Institution of Engineers of Kenya",
    },
    "SN": {
        "economist": "Ordre / Association des Économistes",
        "accountant": "ONECCA Sénégal — Comptable Agréé",
        "chartered_accountant": "ONECCA Sénégal — Expert-Comptable",
        "financial_analyst": "CREPMF / CFA West Africa",
        "manager": "Conseil Agréé en Gestion",
        "engineer": "Ordre National des Ingénieurs Conseils",
    },
    "CD": {
        "economist": "Corps des Économistes",
        "accountant": "ONEC-RDC — Comptable Agréé",
        "chartered_accountant": "ONEC-RDC — Expert-Comptable",
        "financial_analyst": "Analyste Financier Agréé",
        "manager": "Conseil en Gestion",
        "engineer": "Ordre National des Ingénieurs Civils",
    },
    "DEFAULT": {
        "economist": "Ordem / Associação Nacional de Economistas",
        "accountant": "Ordem Nacional de Contabilistas (PAO / IFAC)",
        "chartered_accountant": "Chartered Accountant / IFAC Member Body",
        "financial_analyst": "CFA Institute / Capital Markets Regulator",
        "manager": "Certified Management & Advisory Body",
        "engineer": "Ordem / Conselho Nacional de Engenharia",
    },
}


def _clean_text(val: Any) -> str:
    if val is None:
        return ""
    return str(val).strip()


def suggest_professional_order(country_code: str | None, category: str | None) -> str:
    cc = (_clean_text(country_code) or "AO").upper()[:2]
    cat = (_clean_text(category) or "economist").lower()
    country_map = DEFAULT_ORDER_BY_CATEGORY_AND_COUNTRY.get(cc) or DEFAULT_ORDER_BY_CATEGORY_AND_COUNTRY["DEFAULT"]
    return country_map.get(cat) or DEFAULT_ORDER_BY_CATEGORY_AND_COUNTRY["DEFAULT"].get(cat, "")


def extract_signatory_profile(
    branding: dict[str, Any] | None,
    *,
    country_code: str | None = "AO",
    project_mode: str | None = "greenfield",
    fallback_rep_name: str = "",
    fallback_rep_role: str = "",
    lang: str = "pt",
) -> dict[str, Any]:
    """Extrai e normaliza os dados de responsabilidade técnica e Cédula Profissional."""
    lang_norm = normalize_report_lang(lang)
    b = dict(branding or {})

    raw_cat = _clean_text(b.get("signatory_category")).lower()
    cat = raw_cat if raw_cat in SIGNATORY_CATEGORIES else "economist"
    cat_meta = SIGNATORY_CATEGORIES[cat]

    name = _clean_text(b.get("signatory_name")) or _clean_text(fallback_rep_name)
    order = _clean_text(b.get("signatory_order"))
    license_no = _clean_text(b.get("signatory_license"))
    consultancy_name = _clean_text(b.get("consultancy_name"))
    consultancy_license = _clean_text(b.get("consultancy_license"))

    hist_name = _clean_text(b.get("historical_accountant_name"))
    hist_order = _clean_text(b.get("historical_accountant_order"))
    hist_license = _clean_text(b.get("historical_accountant_license"))

    eng_name = _clean_text(b.get("engineering_reviewer_name"))
    eng_order = _clean_text(b.get("engineering_reviewer_order"))
    eng_license = _clean_text(b.get("engineering_reviewer_license"))
    eng_spec = _clean_text(b.get("engineering_specialty"))
    has_engineering_reviewer = bool(eng_name or eng_license or eng_order)
    joint_seal_requested = bool(b.get("certified_joint_seal", False))
    joint_seal_active = bool(
        joint_seal_requested
        and ((cat == "engineer" and bool(license_no)) or (has_engineering_reviewer and bool(eng_license or eng_order)))
    )

    has_explicit_signatory = bool(
        _clean_text(b.get("signatory_name"))
        or raw_cat in SIGNATORY_CATEGORIES
        or order
        or license_no
    )
    has_license = bool(license_no)
    has_historical_accountant = bool(hist_name or hist_license or hist_order)

    category_label = cat_meta[lang_norm]
    category_short = cat_meta[f"short_{lang_norm}"]

    if not name:
        name = _clean_text(fallback_rep_role) or category_label

    if license_no and order:
        credential_line = f"{order} · {trilingue(lang_norm, 'Cédula N.º', 'License No.', 'N° de Licence')}: {license_no}"
    elif license_no:
        default_order = suggest_professional_order(country_code, cat)
        credential_line = (
            f"{default_order} · {trilingue(lang_norm, 'Cédula N.º', 'License No.', 'N° de Licence')}: {license_no}"
            if raw_cat in SIGNATORY_CATEGORIES and default_order
            else f"{trilingue(lang_norm, 'Cédula Profissional N.º', 'Professional License No.', 'Licence Professionnelle N°')}: {license_no}"
        )
    elif order:
        credential_line = f"{order} ({trilingue(lang_norm, 'Cédula pendente de registo', 'License pending entry', 'Licence à renseigner')})"
    else:
        credential_line = trilingue(
            lang_norm,
            "Cédula Profissional: Não informada na configuração do estudo",
            "Professional License: Not provided in study branding",
            "Licence Professionnelle : Non renseignée dans la configuration",
        )

    hist_credential_line = ""
    if has_historical_accountant:
        parts = []
        if hist_name:
            parts.append(hist_name)
        if hist_order:
            parts.append(hist_order)
        if hist_license:
            parts.append(f"{trilingue(lang_norm, 'Cédula N.º', 'License No.', 'N° Licence')}: {hist_license}")
        hist_credential_line = " · ".join(parts)

    eng_credential_line = ""
    if has_engineering_reviewer:
        eparts = []
        if eng_name:
            eparts.append(eng_name)
        if eng_spec:
            eparts.append(eng_spec)
        if eng_order:
            eparts.append(eng_order)
        elif country_code:
            eparts.append(suggest_professional_order(country_code, "engineer"))
        if eng_license:
            eparts.append(f"{trilingue(lang_norm, 'Cédula N.º', 'License No.', 'N° Licence')}: {eng_license}")
        eng_credential_line = " · ".join(eparts)

    eng_body_short = (
        (eng_order or order or suggest_professional_order(country_code, "engineer")).split("—")[0].strip()
    )
    joint_seal_label = (
        trilingue(
            lang_norm,
            f"SELO: ESTUDO TÉCNICO-ECONÓMICO CERTIFICADO (ViabilizA+ África × {eng_body_short})",
            f"SEAL: CERTIFIED TECHNICAL-ECONOMIC STUDY (ViabilizA+ Africa × {eng_body_short})",
            f"LABEL : ÉTUDE TECHNICO-ÉCONOMIQUE CERTIFIÉE (ViabilizA+ Afrique × {eng_body_short})",
        )
        if joint_seal_active
        else ""
    )

    is_expansion_like = (_clean_text(project_mode).lower() in ("expansion", "ipo", "existing_business"))
    legal_scope = build_legal_safe_harbor_note(
        category=cat,
        lang=lang_norm,
        is_expansion_like=is_expansion_like,
        has_historical_accountant=has_historical_accountant,
        has_engineering_reviewer=has_engineering_reviewer,
        license_no=license_no,
        order=order,
    )

    return {
        "has_explicit_signatory": has_explicit_signatory,
        "has_license": has_license,
        "name": name,
        "category": cat,
        "category_label": category_label,
        "category_short": category_short,
        "order": order,
        "license": license_no,
        "credential_line": credential_line,
        "consultancy_name": consultancy_name,
        "consultancy_license": consultancy_license,
        "statutory_historical_audit": bool(cat_meta["statutory_historical_audit"]),
        "has_historical_accountant": has_historical_accountant,
        "historical_accountant_name": hist_name,
        "historical_accountant_order": hist_order,
        "historical_accountant_license": hist_license,
        "historical_credential_line": hist_credential_line,
        "has_engineering_reviewer": has_engineering_reviewer,
        "engineering_reviewer_name": eng_name,
        "engineering_reviewer_order": eng_order,
        "engineering_reviewer_license": eng_license,
        "engineering_specialty": eng_spec,
        "engineering_credential_line": eng_credential_line,
        "joint_seal_active": joint_seal_active,
        "joint_seal_label": joint_seal_label,
        "legal_note": legal_scope,
    }


def build_legal_safe_harbor_note(
    *,
    category: str,
    lang: str = "pt",
    is_expansion_like: bool = False,
    has_historical_accountant: bool = False,
    has_engineering_reviewer: bool = False,
    license_no: str = "",
    order: str = "",
) -> str:
    """Devolve a nota legal exacta cumprindo o enquadramento estatutário de Economistas, Engenheiros, Contabilistas e Gestores."""
    lang_norm = normalize_report_lang(lang)
    cat = (category or "economist").lower()
    cat_meta = SIGNATORY_CATEGORIES.get(cat, SIGNATORY_CATEGORIES["economist"])

    if cat == "engineer":
        return trilingue(
            lang_norm,
            "Enquadramento Legal (Engenharia & Investimento): Subscrição técnica relativa à engenharia do projecto, dimensionamento produtivo, orçamento de CAPEX/equipamentos e viabilidade técnico-económica no âmbito das atribuições da Ordem dos Engenheiros. Não substitui a escrituração oficial nem a certificação legal de contas.",
            "Legal Compliance Notice (Engineering & Investment): Technical sign-off covers project engineering, productive sizing, CAPEX/equipment budgeting, and technical-economic feasibility within Engineering Order authority. It does not replace statutory accounting or historical audit.",
            "Conformité Légale (Ingénierie & Investissement) : Signature technique portant sur l'ingénierie, le dimensionnement, le budget CAPEX/équipements et la faisabilité technico-économique dans le cadre des attributions de l'Ordre des Ingénieurs. Ne remplace pas la comptabilité officielle ni l'audit légal.",
        )

    if cat_meta["statutory_historical_audit"]:
        base = trilingue(
            lang_norm,
            "Enquadramento Legal: Demonstrações Financeiras Previsionais (DRE e Balanço Previsional) subscritas por Contabilista/Perito Contabilista habilitado, elaboradas a partir dos pressupostos operacionais do estudo. A certificação legal de contas históricas, quando aplicável, depende de peça própria de revisão ou auditoria estatutária.",
            "Legal Compliance Notice: Projected Financial Statements (Income Statement & Balance Sheet) subscribed by an accredited Accountant/Chartered Accountant based on operational study assumptions. Statutory audit of historical accounts, where required by law, requires a separate audit engagement report.",
            "Conformité Légale : États financiers prévisionnels (Compte de Résultat et Bilan) signés par un Comptable/Expert-Comptable agréé sur la base des hypothèses d'étude. L'audit légal des comptes historiques requiert, le cas échéant, un rapport de commissariat aux comptes distinct.",
        )
        if has_engineering_reviewer:
            base += " " + trilingue(
                lang_norm,
                "A componente de engenharia técnica e dimensionamento de CAPEX conta com revisão multidisciplinar de Engenheiro inscrito na respectiva Ordem.",
                "Engineering specifications and CAPEX sizing include multidisciplinary technical review by a registered Engineer.",
                "Le volet ingénierie et dimensionnement CAPEX bénéficie d'une revue technique par un Ingénieur inscrit à l'Ordre compétent.",
            )
        return base

    if is_expansion_like or has_historical_accountant:
        return trilingue(
            lang_norm,
            "Enquadramento Legal (Economista / Analista / Gestor): Subscrição técnica referente ao Estudo de Viabilidade Económica e Financeira e às Projecções Previsionais de Resultados e Balanço. As demonstrações contabilísticas históricas de empresas em operação são da responsabilidade exclusiva do Contabilista/Auditor legalmente inscrito na respectiva Ordem.",
            "Legal Compliance Notice (Economist / Financial Analyst / Manager): Technical sign-off covers the Economic & Financial Feasibility Study and Forward-Looking Projected Statements. Historical statutory financial statements remain the exclusive legal responsibility of the registered Chartered Accountant / Statutory Auditor.",
            "Conformité Légale (Économiste / Analyste / Gestionnaire) : La signature technique couvre l'Étude de Faisabilité Économique et Financière et les états prévisionnels. Les états financiers historiques relèvent exclusivement du Comptable / Expert-Comptable inscrit à l'Ordre compétent.",
        )

    out = trilingue(
        lang_norm,
        "Enquadramento Legal: Subscrição técnica de Estudo de Viabilidade Económica, Modelação Financeira e Mapas Previsionais (DRE e Balanço Previsional) no âmbito das competências profissionais de Economia, Finanças e Gestão. Não substitui a escrituração oficial nem a certificação legal de contas históricas atribuída por lei aos Contabilistas/Peritos Contabilistas.",
        "Legal Compliance Notice: Technical sign-off covers the Economic Feasibility Study, Financial Modelling, and Projected Statements (Pro-forma P&L and Balance Sheet) within Economist, Finance, and Management professional authority. It does not replace statutory bookkeeping or historical audit reserved by law for Chartered Accountants.",
        "Conformité Légale : Signature technique portant sur l'Étude de Faisabilité, la modélisation financière et les états prévisionnels (Compte de Résultat et Bilan) dans le cadre des attributions d'Économie, Finance et Gestion. Ne remplace pas la tenue comptable officielle ni la certification légale des comptes historiques.",
    )
    if has_engineering_reviewer:
        out += " " + trilingue(
            lang_norm,
            "Validação técnica multidisciplinar co-assinada por Engenheiro Especialista certificado pela Ordem de Engenharia.",
            "Multidisciplinary technical validation co-signed by an Engineering Order certified Engineer.",
            "Validation technique multidisciplinaire cosignée par un Ingénieur certifié par l'Ordre des Ingénieurs.",
        )
    return out


def build_statement_signatory_rows(
    profile: dict[str, Any],
    *,
    lang: str = "pt",
    statement_kind: str = "dre",
) -> dict[str, str]:
    """Constrói textos unificados para CAPEX/Engenharia, DRE, Balanço, Termo e Contracapa."""
    lang_norm = normalize_report_lang(lang)
    if statement_kind == "capex":
        scope_label = trilingue(
            lang_norm,
            "Responsabilidade Técnica Multidisciplinar — Engenharia, CAPEX & Especificações",
            "Multidisciplinary Technical Sign-Off — Engineering, CAPEX & Specifications",
            "Responsabilité Technique Multidisciplinaire — Ingénierie, CAPEX & Spécifications",
        )
    elif statement_kind == "balanco":
        scope_label = trilingue(
            lang_norm,
            "Responsabilidade Técnica — Balanço Previsional & Estrutura Patrimonial",
            "Technical Sign-Off — Projected Balance Sheet & Capital Structure",
            "Responsabilité Technique — Bilan Prévisionnel & Structure Patrimoniale",
        )
    elif statement_kind == "dre":
        scope_label = trilingue(
            lang_norm,
            "Responsabilidade Técnica — Demonstração de Resultados Previsional (DRE)",
            "Technical Sign-Off — Projected Income Statement (P&L)",
            "Responsabilité Technique — Compte de Résultat Prévisionnel",
        )
    else:
        scope_label = trilingue(
            lang_norm,
            "Responsabilidade Técnica & Subscrição Profissional",
            "Technical Responsibility & Professional Sign-Off",
            "Responsabilité Technique & Signature Professionnelle",
        )

    ced_label = trilingue(lang_norm, "Cédula N.º", "License No.", "Licence N°")
    reg_label = trilingue(lang_norm, "Ordem / Entidade", "Professional Body", "Ordre / Organisme")
    tech_title = (
        f"{profile['name']} · {profile['category_label']}"
        if profile.get("name")
        else profile["category_label"]
    )
    if profile.get("license") and profile.get("order"):
        reg_line = f"{reg_label}: {profile['order']} | {ced_label}: {profile['license']}"
    elif profile.get("license"):
        reg_line = f"{ced_label}: {profile['license']}"
    elif profile.get("order"):
        reg_line = f"{reg_label}: {profile['order']} ({trilingue(lang_norm, 'Cédula não informada', 'License not provided', 'Licence non fournie')})"
    else:
        reg_line = profile["credential_line"]

    hist_line = ""
    if profile.get("has_historical_accountant"):
        hist_prefix = trilingue(
            lang_norm,
            "Contabilista / Auditor de Contas Históricas",
            "Historical Accounts Accountant / Auditor",
            "Comptable / Auditeur des Comptes Historiques",
        )
        hist_line = f"{hist_prefix}: {profile['historical_credential_line']}"

    eng_line = ""
    if profile.get("has_engineering_reviewer"):
        eng_prefix = trilingue(
            lang_norm,
            "Co-Assinatura Técnica de Engenharia",
            "Engineering Co-Signatory Review",
            "Co-Signature Technique d'Ingénierie",
        )
        eng_line = f"{eng_prefix}: {profile['engineering_credential_line']}"

    return {
        "scope_label": scope_label,
        "tech_title": tech_title,
        "reg_line": reg_line,
        "hist_line": hist_line,
        "eng_line": eng_line,
        "joint_seal_badge": profile.get("joint_seal_label") or "",
        "legal_note": profile["legal_note"],
    }


def build_signatory_audit_digest(profile: dict[str, Any]) -> dict[str, Any]:
    """Resumo serializável para hash SHA-256 e metadados de verificação pública."""
    return {
        "name": profile.get("name") or "",
        "category": profile.get("category") or "economist",
        "category_label": profile.get("category_label") or "",
        "order": profile.get("order") or "",
        "license": profile.get("license") or "",
        "statutory_historical_audit": bool(profile.get("statutory_historical_audit", False)),
        "historical_accountant_name": profile.get("historical_accountant_name") or "",
        "historical_accountant_order": profile.get("historical_accountant_order") or "",
        "historical_accountant_license": profile.get("historical_accountant_license") or "",
        "engineering_reviewer_name": profile.get("engineering_reviewer_name") or "",
        "engineering_reviewer_order": profile.get("engineering_reviewer_order") or "",
        "engineering_reviewer_license": profile.get("engineering_reviewer_license") or "",
        "engineering_specialty": profile.get("engineering_specialty") or "",
        "joint_seal_active": bool(profile.get("joint_seal_active", False)),
        "joint_seal_label": profile.get("joint_seal_label") or "",
    }
