import type { SignatoryCategory } from "@/lib/api/reports-api";
import type { ReportType } from "@/lib/types/reports";
import type { PlanCapabilities } from "@/lib/types/subscription";

export const INSTITUTIONAL_META: Partial<
  Record<
    ReportType,
    {
      focus_pt: string;
      focus_en: string;
      focus_fr: string;
      risk: string;
      risk_en: string;
      risk_fr: string;
      esg: string;
      esg_en: string;
      esg_fr: string;
      stakeholder: string;
      stakeholder_en: string;
      stakeholder_fr: string;
      use_pt: string;
      use_en: string;
      use_fr: string;
    }
  >
> = {
  world_bank: {
    focus_pt: "PPP e infraestruturas (VfM, VGF, Riscos PPP & ESF)",
    focus_en: "PPP & infrastructure (VfM, VGF, PPP Risk & ESF)",
    focus_fr: "PPP et infrastructures (VfM, VGF, Risques PPP & ESF)",
    risk: "Alto",
    risk_en: "High",
    risk_fr: "Élevé",
    esg: "Alto",
    esg_en: "High",
    esg_fr: "Élevé",
    stakeholder: "Alto",
    stakeholder_en: "High",
    stakeholder_fr: "Élevé",
    use_pt: "Projectos públicos e concessões",
    use_en: "Public projects & concessions",
    use_fr: "Projets publics et concessions",
  },
  ifc: {
    focus_pt: "Private Equity / Project Finance (PS1–PS8, DSCR/LLCR & MOIC)",
    focus_en: "Private Equity / Project Finance (PS1–PS8, DSCR/LLCR & MOIC)",
    focus_fr: "Private Equity / Financement de Projet (PS1–PS8, DSCR/LLCR & MOIC)",
    risk: "Alto",
    risk_en: "High",
    risk_fr: "Élevé",
    esg: "Muito Alto",
    esg_en: "Very High",
    esg_fr: "Très élevé",
    stakeholder: "Médio",
    stakeholder_en: "Medium",
    stakeholder_fr: "Moyen",
    use_pt: "Projectos privados e banca DFI",
    use_en: "Private projects & DFI debt",
    use_fr: "Projets privés et dette DFI",
  },
  afdb: {
    focus_pt: "Desenvolvimento África (High 5s, ADOA, Agenda 2063 & SADC)",
    focus_en: "Africa Development (High 5s, ADOA, Agenda 2063 & SADC)",
    focus_fr: "Développement Afrique (High 5s, ADOA, Agenda 2063 & SADC)",
    risk: "Alto",
    risk_en: "High",
    risk_fr: "Élevé",
    esg: "Médio",
    esg_en: "Medium",
    esg_fr: "Moyen",
    stakeholder: "Alto",
    stakeholder_en: "High",
    stakeholder_fr: "Élevé",
    use_pt: "Projectos públicos África & corredores",
    use_en: "African public projects & corridors",
    use_fr: "Projets publics africains et corridors",
  },
  adb: {
    focus_pt: "Análise Económica (Shadow Pricing SCF/SWRF, ENPV/EIRR & O&M)",
    focus_en: "Economic Analysis (Shadow Pricing SCF/SWRF, ENPV/EIRR & O&M)",
    focus_fr: "Analyse Économique (Prix fictifs SCF/SWRF, VANE/TRIE & O&M)",
    risk: "Alto",
    risk_en: "High",
    risk_fr: "Élevé",
    esg: "Médio",
    esg_en: "Medium",
    esg_fr: "Moyen",
    stakeholder: "Médio",
    stakeholder_en: "Medium",
    stakeholder_fr: "Moyen",
    use_pt: "Infraestruturas económicas",
    use_en: "Economic infrastructure",
    use_fr: "Infrastructures économiques",
  },
  unido: {
    focus_pt: "Projectos industriais (COMFAR, Ramp-up, OEE & Break-Even)",
    focus_en: "Industrial projects (COMFAR, Ramp-up, OEE & Break-Even)",
    focus_fr: "Projets industriels (COMFAR, Montée en charge, TRS & Seuil)",
    risk: "Médio",
    risk_en: "Medium",
    risk_fr: "Moyen",
    esg: "Médio",
    esg_en: "Medium",
    esg_fr: "Moyen",
    stakeholder: "Baixo",
    stakeholder_en: "Low",
    stakeholder_fr: "Faible",
    use_pt: "Indústria e PMEs",
    use_en: "Industry & SMEs",
    use_fr: "Industrie et PME",
  },
  mit: {
    focus_pt: "Avaliação académica (Opções Reais, CAPM, MIRR & Monte Carlo)",
    focus_en: "Academic appraisal (Real Options, CAPM, MIRR & Monte Carlo)",
    focus_fr: "Évaluation académique (Options Réelles, MEDAF, TRIM & Monte Carlo)",
    risk: "Alto",
    risk_en: "High",
    risk_fr: "Élevé",
    esg: "Médio",
    esg_en: "Medium",
    esg_fr: "Moyen",
    stakeholder: "Médio",
    stakeholder_en: "Medium",
    stakeholder_fr: "Moyen",
    use_pt: "Ensino, MBA e modelagem avançada",
    use_en: "University teaching & modelling",
    use_fr: "Enseignement, MBA et modélisation avancée",
  },
};

export const DELIVERABLE_FR_MAP: Record<string, { label: string; audience: string }> = {
  feasibility_study: {
    label: "Étude de Faisabilité",
    audience: "Analyse VUIFF complète en 22 chapitres",
  },
  investment_memo: {
    label: "Mémorandum d'Investissement",
    audience: "Fonds de capital-investissement et investisseurs institutionnels",
  },
  equity_valuation: {
    label: "Rapport de Valorisation Internationale",
    audience: "Actionnaires, Private Equity & M&A",
  },
  business_case: {
    label: "Business Case Exécutif",
    audience: "Comités de direction et associés",
  },
  bank_financing: {
    label: "Demande de Financement Bancaire",
    audience: "Banques commerciales et comités de crédit",
  },
  ppp_project: {
    label: "Dossier Projet PPP",
    audience: "Concessions publiques et autorités d'infrastructure",
  },
  project_finance: {
    label: "Dossier Project Finance",
    audience: "SPV dédiés et prêteurs sans recours",
  },
  ifc_afdb_bda_dossier: {
    label: "Dossier IFC / BAD / BDA",
    audience: "Banques multilatérales et régionales de développement",
  },
  executive_summary_2p: {
    label: "Résumé Exécutif (Teaser 2 Pages)",
    audience: "Présélection rapide pour banques et investisseurs",
  },
};

export const INSTITUTIONAL_TYPES: ReportType[] = [
  "world_bank",
  "ifc",
  "afdb",
  "adb",
  "unido",
  "mit",
];

export function reportTypeAllowed(type: ReportType, cap: PlanCapabilities | null, isAdmin: boolean): boolean {
  if (isAdmin) return true;
  const isIntlFamily =
    type === "international" ||
    type === "academic" ||
    INSTITUTIONAL_TYPES.includes(type);
  if (!cap) return isIntlFamily || type === "fada";
  if (isIntlFamily) return cap.reports_international;
  if (type === "bfa") return cap.reports_bfa;
  if (type === "bda") return cap.reports_bda;
  if (type === "fada") return cap.reports_bfa || cap.reports_bda || cap.reports_international;
  return false;
}

export function suggestSignatoryOrder(
  countryCode: string | null | undefined,
  category: SignatoryCategory | string | null | undefined,
): string {
  const cc = (countryCode || "AO").trim().toUpperCase().slice(0, 2);
  const cat = (category || "economist").trim().toLowerCase();
  const byCountry: Record<string, Record<string, string>> = {
    AO: {
      economist: "OEA — Ordem dos Economistas de Angola",
      accountant: "OCPCA — Ordem dos Contabilistas e Peritos Contabilistas de Angola",
      chartered_accountant: "OCPCA — Perito Contabilista Certificado",
      financial_analyst: "CMC / CFA / OEA — Mercado de Capitais",
      manager: "Ordem / Associação Profissional de Gestão",
      engineer: "OEAng — Ordem dos Engenheiros de Angola",
    },
    MZ: {
      economist: "AMECON / Ordem Económica de Moçambique",
      accountant: "OCAM — Ordem dos Contabilistas e Auditores de Moçambique",
      chartered_accountant: "OCAM — Auditor Certificado",
      financial_analyst: "CFA / BVM Financial Advisory",
      manager: "Câmara de Consultores / Gestão",
      engineer: "OrdEng — Ordem dos Engenheiros de Moçambique",
    },
    ZA: {
      economist: "ESSA — Economic Society of South Africa",
      accountant: "SAIPA — South African Institute of Professional Accountants",
      chartered_accountant: "SAICA — CA(SA)",
      financial_analyst: "CFA Institute / JSE Sponsor",
      manager: "IoDSA / Certified Management Advisor",
      engineer: "ECSA — Engineering Council of South Africa",
    },
    NG: {
      economist: "NES — Nigerian Economic Society",
      accountant: "ANAN — Association of National Accountants of Nigeria",
      chartered_accountant: "ICAN — Institute of Chartered Accountants of Nigeria",
      financial_analyst: "CFA Society Nigeria / CIS",
      manager: "NIM — Nigerian Institute of Management",
      engineer: "COREN / NSE — Nigerian Society of Engineers",
    },
    KE: {
      economist: "ESK — Economists Society of Kenya",
      accountant: "ICPAK — Certified Public Accountant (CPA-K)",
      chartered_accountant: "ICPAK — Practising Auditor",
      financial_analyst: "ICIFA / CFA Society East Africa",
      manager: "KIM — Kenya Institute of Management",
      engineer: "EBK / IEK — Institution of Engineers of Kenya",
    },
    SN: {
      economist: "Ordre / Association des Économistes",
      accountant: "ONECCA Sénégal — Comptable Agréé",
      chartered_accountant: "ONECCA Sénégal — Expert-Comptable",
      financial_analyst: "CREPMF / CFA West Africa",
      manager: "Conseil Agréé en Gestion",
      engineer: "Ordre National des Ingénieurs Conseils",
    },
  };
  return (
    byCountry[cc]?.[cat] ??
    (cat === "economist"
      ? "Ordem / Associação Nacional de Economistas"
      : cat === "engineer"
        ? "Ordem / Conselho Nacional de Engenharia"
        : cat === "accountant" || cat === "chartered_accountant"
          ? "Ordem Nacional de Contabilistas / Peritos (IFAC)"
          : cat === "financial_analyst"
            ? "CFA Institute / Capital Markets Regulator"
            : "Entidade Profissional Certificadora")
  );
}
