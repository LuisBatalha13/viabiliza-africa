"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import {
  Download,
  FileSpreadsheet,
  FileText,
  Image as ImageIcon,
  Landmark,
  Mail,
  MessageCircle,
  Plus,
  Presentation,
  Printer,
  Send,
  TrendingUp,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { Select } from "@/components/ui/select";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { ingestionApi } from "@/lib/api/ingestion-api";
import { ipoApi } from "@/lib/api/ipo-api";
import { reportsApi, type ReportBrandingPayload, type SignatoryCategory } from "@/lib/api/reports-api";
import { formatDateTime } from "@/lib/utils/format";
import type { AuditTrailEntry } from "@/lib/types/ingestion";
import type {
  Report,
  ReportCoverModelId,
  ReportCoverModelOption,
  ReportDividerPresetOption,
  ReportTemplateOption,
  ReportTemplateStyle,
  ReportType,
} from "@/lib/types/reports";
import type { Project } from "@/lib/types/project";
import { SendReportEmailModal } from "./send-report-email-modal";
import { ProjectScrollPanel } from "@/features/projects/components/project-scroll-panel";
import { useMySubscription } from "@/hooks/use-my-subscription";
import type { PlanCapabilities } from "@/lib/types/subscription";
import { IpoValuationExportBar } from "./ipo-valuation-export-bar";
import { ReportOutlinePreview } from "./report-outline-preview";
import {
  CoverModelSelector,
  DEFAULT_COVER_MODELS,
  DEFAULT_DIVIDER_PRESETS,
  DividerPresetsSelector,
  resolveOfficialCountryLanguage,
} from "./report-cover-studio";
import {
  DEFAULT_TEMPLATE_OPTIONS,
  ReportTemplateSelector,
  TEMPLATE_FR_MAP,
} from "./report-template-selector";

type ActionModal = "whatsapp" | "bank" | null;

const INSTITUTIONAL_META: Partial<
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

const DELIVERABLE_FR_MAP: Record<string, { label: string; audience: string }> = {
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

const INSTITUTIONAL_TYPES: ReportType[] = [
  "world_bank",
  "ifc",
  "afdb",
  "adb",
  "unido",
  "mit",
];

function reportTypeAllowed(type: ReportType, cap: PlanCapabilities | null, isAdmin: boolean): boolean {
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

function suggestSignatoryOrder(countryCode: string | null | undefined, category: SignatoryCategory | string | null | undefined): string {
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

export function ReportsTab({ project }: { project: Project }) {
  const { user } = useAuth();
  const { t, locale, intlLocale, currency: displayCurrency } = useI18n();
  const { capabilities } = useMySubscription(user?.role !== "admin");
  const isAdmin = user?.role === "admin";
  const bankApiAllowed = isAdmin || capabilities?.bank_api_enabled === true;
  const canSendEmail =
    user?.role === "admin" || (user?.role === "financial" && project.is_owner);

  const reportTypes = useMemo((): { value: ReportType; label: string }[] => {
    const all: { value: ReportType; label: string }[] = [
      { value: "international", label: t("reports.types.international") },
      { value: "world_bank", label: t("reports.types.world_bank") },
      { value: "ifc", label: t("reports.types.ifc") },
      { value: "afdb", label: t("reports.types.afdb") },
      { value: "adb", label: t("reports.types.adb") },
      { value: "unido", label: t("reports.types.unido") },
      { value: "mit", label: t("reports.types.mit") },
      { value: "academic", label: t("reports.types.academic") },
      { value: "bfa", label: t("reports.types.bfa") },
      { value: "bda", label: t("reports.types.bda") },
      { value: "fada", label: t("reports.types.fada") },
    ];
    return all.filter((item) => reportTypeAllowed(item.value, capabilities, isAdmin));
  }, [t, capabilities, isAdmin]);

  const [reports, setReports] = useState<Report[]>([]);
  const [emailHistory, setEmailHistory] = useState<AuditTrailEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeSection, setActiveSection] = useState<"viability" | "valuation">("viability");
  const [selectedExchange, setSelectedExchange] = useState<string>(() => {
    const c = (project.country || "AO").toUpperCase();
    const map: Record<string, string> = {
      AO: "BODIVA",
      ZA: "JSE",
      NG: "NGX",
      MZ: "BVM",
      CV: "BVC",
      EG: "EGX",
      MA: "CSE",
    };
    return map[c] ?? "BODIVA";
  });
  const [ipoAccess, setIpoAccess] = useState<boolean>(isAdmin);
  const [ipoDownloading, setIpoDownloading] = useState<string | null>(null);
  const [generateModal, setGenerateModal] = useState(false);
  const [emailModalOpen, setEmailModalOpen] = useState(false);
  const [actionModal, setActionModal] = useState<ActionModal>(null);
  const [selectedReport, setSelectedReport] = useState<Report | null>(null);
  const [generating, setGenerating] = useState(false);
  const [downloadingKey, setDownloadingKey] = useState<string | null>(null);
  const [prereqCheck, setPrereqCheck] = useState<{ ready: boolean; pending: string[] } | null>(null);
  const [generateError, setGenerateError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [reportType, setReportType] = useState<ReportType>("international");
  const [deliverableFormat, setDeliverableFormat] =
    useState<import("@/lib/types/project").DeliverableFormatOption["id"]>("feasibility_study");
  const [deliverableOptions, setDeliverableOptions] = useState<
    import("@/lib/types/project").DeliverableFormatOption[]
  >([
    {
      id: "feasibility_study",
      label_pt: "Estudo de Viabilidade",
      label_en: "Feasibility Study",
      badge_pt: "ESTUDO DE VIABILIDADE",
      badge_en: "FEASIBILITY STUDY",
      audience_pt: "Análise integral VUIFF em 22 capítulos",
      audience_en: "Full 22-chapter VUIFF feasibility analysis",
    },
    {
      id: "investment_memo",
      label_pt: "Investment Memorandum",
      label_en: "Investment Memorandum",
      badge_pt: "INVESTMENT MEMORANDUM",
      badge_en: "INVESTMENT MEMORANDUM",
      audience_pt: "Fundos privados e investidores",
      audience_en: "Private equity funds and institutional investors",
    },
    {
      id: "equity_valuation",
      label_pt: "Relatório de Valuation Geral / Internacional",
      label_en: "International Equity Valuation Report",
      badge_pt: "RELATÓRIO DE VALUATION · DCF, MÚLTIPLOS & OPÇÕES REAIS",
      badge_en: "EQUITY VALUATION · DCF, MULTIPLES & REAL OPTIONS",
      audience_pt: "Accionistas, Private Equity & M&A",
      audience_en: "Shareholders, Private Equity & M&A",
    },
    {
      id: "business_case",
      label_pt: "Business Case",
      label_en: "Business Case",
      badge_pt: "BUSINESS CASE EXECUTIVO",
      badge_en: "EXECUTIVE BUSINESS CASE",
      audience_pt: "Comités executivos e sócios",
      audience_en: "Executive boards and shareholders",
    },
    {
      id: "bank_financing",
      label_pt: "Pedido de Financiamento Bancário",
      label_en: "Bank Financing Request",
      badge_pt: "PEDIDO DE FINANCIAMENTO BANCÁRIO",
      badge_en: "BANK FINANCING REQUEST",
      audience_pt: "Banca comercial e crédito de investimento",
      audience_en: "Commercial banks and credit committees",
    },
    {
      id: "ppp_project",
      label_pt: "PPP Project",
      label_en: "PPP Project Dossier",
      badge_pt: "PARCERIA PÚBLICO-PRIVADA (PPP)",
      badge_en: "PPP PROJECT DOSSIER",
      audience_pt: "Concessões públicas e infraestruturas",
      audience_en: "Public concessions and infrastructure authorities",
    },
    {
      id: "project_finance",
      label_pt: "Project Finance",
      label_en: "Project Finance Dossier",
      badge_pt: "ESTRUTURAÇÃO PROJECT FINANCE",
      badge_en: "PROJECT FINANCE DOSSIER",
      audience_pt: "SPVs com garantia em fluxo de caixa",
      audience_en: "Ring-fenced SPVs and non-recourse lenders",
    },
    {
      id: "ifc_afdb_bda_dossier",
      label_pt: "Dossier IFC / AfDB / BDA",
      label_en: "IFC / AfDB / BDA Dossier",
      badge_pt: "DOSSIÊ IFC / AfDB / BDA / BADEA",
      badge_en: "IFC / AfDB / BDA / BADEA DOSSIER",
      audience_pt: "Bancos de desenvolvimento multilateral",
      audience_en: "Multilateral and regional development banks",
    },
    {
      id: "executive_summary_2p",
      label_pt: "Resumo Executivo (2 Páginas · Teaser)",
      label_en: "Executive Summary (2-Page Teaser)",
      badge_pt: "RESUMO EXECUTIVO · TEASER (2 PÁGINAS)",
      badge_en: "EXECUTIVE SUMMARY · 2-PAGE TEASER",
      audience_pt: "Triagem rápida para bancos e investidores",
      audience_en: "Rapid screening for banks and investors",
    },
  ]);
  const [templateStyle, setTemplateStyle] = useState<ReportTemplateStyle>("modern");
  const [templateOptions, setTemplateOptions] =
    useState<ReportTemplateOption[]>(DEFAULT_TEMPLATE_OPTIONS);
  const [coverModels, setCoverModels] =
    useState<ReportCoverModelOption[]>(DEFAULT_COVER_MODELS);
  const [dividerPresets, setDividerPresets] =
    useState<ReportDividerPresetOption[]>(DEFAULT_DIVIDER_PRESETS);
  const officialCountryLang = useMemo(
    () => resolveOfficialCountryLanguage(project.country),
    [project.country],
  );
  const [language, setLanguage] = useState<"pt" | "en" | "fr">(officialCountryLang);
  const [reportCurrency, setReportCurrency] = useState<string>(project.currency || displayCurrency);
  const [includeTeacherGuide, setIncludeTeacherGuide] = useState(true);
  const [whatsappPhone, setWhatsappPhone] = useState("");
  const [bankCode, setBankCode] = useState<"bfa" | "bda">("bfa");
  const initialBranding = useMemo<ReportBrandingPayload>(() => {
    const dossier = project.bankable_dossier as Record<string, unknown> | null | undefined;
    const raw = dossier && typeof dossier === "object" ? (dossier.branding as ReportBrandingPayload | undefined) : undefined;
    return {
      consultancy_name: raw?.consultancy_name ?? "",
      consultancy_license: raw?.consultancy_license ?? "",
      consultancy_phone: raw?.consultancy_phone ?? project.company_phone ?? "",
      consultancy_email: raw?.consultancy_email ?? project.company_email ?? "",
      signatory_name: raw?.signatory_name ?? project.rep_full_name ?? "",
      signatory_category: (raw?.signatory_category as SignatoryCategory | undefined) ?? "economist",
      signatory_order: raw?.signatory_order ?? suggestSignatoryOrder(project.country, raw?.signatory_category ?? "economist"),
      signatory_license: raw?.signatory_license ?? "",
      historical_accountant_name: raw?.historical_accountant_name ?? "",
      historical_accountant_order: raw?.historical_accountant_order ?? "",
      historical_accountant_license: raw?.historical_accountant_license ?? "",
      engineering_reviewer_name: raw?.engineering_reviewer_name ?? "",
      engineering_reviewer_order: raw?.engineering_reviewer_order ?? suggestSignatoryOrder(project.country, "engineer"),
      engineering_reviewer_license: raw?.engineering_reviewer_license ?? "",
      engineering_specialty: raw?.engineering_specialty ?? "",
      certified_joint_seal: Boolean(raw?.certified_joint_seal ?? false),
      cover_style: raw?.cover_style ?? "sector_flag_white",
      divider_i_preset: raw?.divider_i_preset ?? "thinker_angola",
      divider_ii_preset: raw?.divider_ii_preset ?? "africa_skyline",
      divider_iii_preset: raw?.divider_iii_preset ?? "serra_da_leba",
      divider_iv_preset: raw?.divider_iv_preset ?? "esg_nature",
      promoter_logo: raw?.promoter_logo ?? null,
      consultancy_logo: raw?.consultancy_logo ?? null,
      cover_image: raw?.cover_image ?? null,
      divider_i_image: raw?.divider_i_image ?? null,
      divider_ii_image: raw?.divider_ii_image ?? null,
      divider_iii_image: raw?.divider_iii_image ?? null,
      divider_iv_image: raw?.divider_iv_image ?? null,
    };
  }, [project.bankable_dossier, project.company_email, project.company_phone]);
  const [brandingModal, setBrandingModal] = useState(false);
  const [branding, setBranding] = useState<ReportBrandingPayload>(initialBranding);
  const [coverStyle, setCoverStyle] = useState<ReportCoverModelId>(
    initialBranding.cover_style ?? "sector_flag_white",
  );
  const [savingBranding, setSavingBranding] = useState(false);
  const hasPremiumCoverAccess = isAdmin || Boolean(capabilities?.premium_report_covers);

  useEffect(() => {
    setBranding(initialBranding);
    if (initialBranding.cover_style) {
      setCoverStyle(initialBranding.cover_style);
    }
  }, [initialBranding]);

  useEffect(() => {
    setLanguage(officialCountryLang);
  }, [officialCountryLang]);

  async function compressImageFile(file: File, maxWidth: number, preservePng: boolean): Promise<string> {
    const dataUrl = await new Promise<string>((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ""));
      reader.onerror = () => reject(new Error("Erro ao ler imagem"));
      reader.readAsDataURL(file);
    });
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const el = new Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error("Imagem inválida"));
      el.src = dataUrl;
    });
    const scale = img.width > maxWidth ? maxWidth / img.width : 1;
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(img.width * scale));
    canvas.height = Math.max(1, Math.round(img.height * scale));
    const ctx = canvas.getContext("2d");
    if (!ctx) return dataUrl;
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    if (preservePng && file.type === "image/png") {
      return canvas.toDataURL("image/png");
    }
    return canvas.toDataURL("image/jpeg", 0.84);
  }

  async function handleBrandingImagePick(field: keyof ReportBrandingPayload, file: File | null, maxWidth = 1100, isLogo = false) {
    if (!file) return;
    try {
      const encoded = await compressImageFile(file, maxWidth, isLogo);
      setBranding((prev) => ({ ...prev, [field]: encoded }));
    } catch {
      toast.error(
        tri(
          locale,
          "Não foi possível processar a imagem seleccionada.",
          "Could not read selected image.",
          "Impossible de lire l'image sélectionnée.",
        ),
      );
    }
  }

  async function handleSaveBranding() {
    setSavingBranding(true);
    try {
      const res = await reportsApi.updateBranding(project.id, branding);
      setBranding((prev) => ({ ...prev, ...(res.branding ?? {}) }));
      toast.success(
        tri(
          locale,
          "Identidade de capa, consultoria e imagens guardada com sucesso!",
          "Cover & consultancy branding saved for next reports!",
          "Identité de couverture, cabinet et illustrations enregistrée !",
        ),
      );
      setBrandingModal(false);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("common.error"));
    } finally {
      setSavingBranding(false);
    }
  }

  useEffect(() => {
    setLanguage(locale);
  }, [locale]);

  useEffect(() => {
    if (reportTypes.length === 0) return;
    if (!reportTypes.some((item) => item.value === reportType)) {
      setReportType(reportTypes[0]!.value);
    }
  }, [reportTypes, reportType]);

  useEffect(() => {
    if (reportType === "bfa" || reportType === "fada") {
      setReportCurrency("AOA");
    } else if (reportType === "bda") {
      setReportCurrency(project.currency === "AOA" ? "AOA" : "USD");
    } else {
      setReportCurrency(project.currency || displayCurrency);
    }
  }, [reportType, project.currency, displayCurrency]);

  useEffect(() => {
    if (!generateModal) return;
    let cancelled = false;
    reportsApi
      .checkPrerequisites(project.id, reportType, reportCurrency)
      .then((res) => {
        if (!cancelled) setPrereqCheck({ ready: res.ready, pending: res.pending });
      })
      .catch(() => {
        if (!cancelled) setPrereqCheck(null);
      });
    return () => {
      cancelled = true;
    };
  }, [generateModal, project.id, reportType, reportCurrency]);

  const loadEmailHistory = useCallback(async () => {
    if (!canSendEmail) {
      setEmailHistory([]);
      return;
    }
    try {
      const res = await ingestionApi.getAuditTrail(project.id);
      const items = (res.items ?? []).filter(
        (entry) => entry.action === "report_sent_email",
      );
      setEmailHistory(items.slice(0, 8));
    } catch {
      setEmailHistory([]);
    }
  }, [canSendEmail, project.id]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await reportsApi.list(project.id);
      setReports(res.items);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("reports.loadError"));
    } finally {
      setLoading(false);
    }
  }, [project.id, t]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    void loadEmailHistory();
  }, [loadEmailHistory]);

  useEffect(() => {
    reportsApi
      .listTemplates()
      .then((res) => {
        if (res.items && res.items.length > 0) {
          setTemplateOptions(res.items);
        }
        if (res.deliverables && res.deliverables.length > 0) {
          setDeliverableOptions(res.deliverables);
        }
        if (res.cover_models && res.cover_models.length > 0) {
          setCoverModels(res.cover_models);
        }
        if (res.divider_presets && res.divider_presets.length > 0) {
          setDividerPresets(res.divider_presets);
        }
      })
      .catch(() => {
        /* fallback para DEFAULT_TEMPLATE_OPTIONS */
      });
  }, []);

  async function handleGenerate() {
    setGenerating(true);
    setGenerateError(null);
    try {
      const divPayload: Partial<Record<"i" | "ii" | "iii" | "iv", string>> = {};
      if (branding.divider_i_preset) divPayload.i = branding.divider_i_preset;
      if (branding.divider_ii_preset) divPayload.ii = branding.divider_ii_preset;
      if (branding.divider_iii_preset) divPayload.iii = branding.divider_iii_preset;
      if (branding.divider_iv_preset) divPayload.iv = branding.divider_iv_preset;

      await reportsApi.generate(project.id, {
        report_type: reportType,
        language,
        currency: reportCurrency,
        template_style: templateStyle,
        cover_style: coverStyle,
        divider_presets: Object.keys(divPayload).length ? divPayload : undefined,
        deliverable_format: deliverableFormat,
        include_teacher_guide: includeTeacherGuide,
      });
      toast.success(t("reports.generateSuccess"));
      setGenerateModal(false);
      void load();
    } catch (error) {
      const msg = error instanceof ApiError ? error.message : t("reports.generateError");
      setGenerateError(msg);
      toast.error(msg);
    } finally {
      setGenerating(false);
    }
  }

  async function handleDownload(
    reportId: string,
    format: "pdf" | "docx" | "xlsx" | "pptx" | "teaser_pdf" = "pdf",
  ) {
    const key = `${reportId}:${format}`;
    setDownloadingKey(key);
    try {
      const { blob, filename } = await reportsApi.download(project.id, reportId, format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("reports.downloadError"));
    } finally {
      setDownloadingKey(null);
    }
  }

  async function handlePrint(reportId: string) {
    try {
      const { blob } = await reportsApi.print(project.id, reportId);
      const url = URL.createObjectURL(blob);
      const win = window.open(url, "_blank");
      if (win) {
        win.opener = null;
        win.onload = () => {
          win.focus();
          win.print();
        };
      }
      toast.success(t("reports.printSuccess"));
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("reports.printError"));
    }
  }

  function openEmail(report: Report) {
    if (!canSendEmail) {
      toast.error(t("reports.noPermissionEmail"));
      return;
    }
    setSelectedReport(report);
    setEmailModalOpen(true);
  }

  function openAction(report: Report, action: ActionModal) {
    setSelectedReport(report);
    setActionModal(action);
    setWhatsappPhone("");
  }

  async function handleShareWhatsApp() {
    if (!selectedReport) return;
    setSubmitting(true);
    try {
      const result = await reportsApi.shareWhatsApp(
        project.id,
        selectedReport.id,
        whatsappPhone || undefined,
      );
      const targetUrl = result.whatsapp_url ?? result.share_url;
      if (targetUrl) {
        window.open(targetUrl, "_blank", "noopener,noreferrer");
      }
      toast.success(t("reports.shareSuccess"));
      setActionModal(null);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("reports.shareError"));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSubmitBank() {
    if (!selectedReport) return;
    setSubmitting(true);
    try {
      const result = await reportsApi.submitToBank(project.id, selectedReport.id, bankCode);
      toast.success(result.message ?? t("reports.submitSuccess", { bank: bankCode.toUpperCase() }));
      setActionModal(null);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("reports.submitError"));
    } finally {
      setSubmitting(false);
    }
  }

  useEffect(() => {
    if (isAdmin || capabilities?.ipo_valuation_module) {
      setIpoAccess(true);
      return;
    }
    ipoApi
      .getProjectMandate(project.id)
      .then((res) => setIpoAccess(Boolean(res.has_access)))
      .catch(() => setIpoAccess(false));
  }, [isAdmin, capabilities?.ipo_valuation_module, project.id]);

  function openViabilityModal(presetType?: ReportType) {
    if (presetType && reportTypes.some((item) => item.value === presetType)) {
      setReportType(presetType);
    } else if (reportTypes.some((item) => item.value === "international")) {
      setReportType("international");
    }
    setDeliverableFormat("feasibility_study");
    setGenerateError(null);
    setGenerateModal(true);
  }

  function openValuationModal(
    presetType: ReportType = "international",
    presetDeliverable: import("@/lib/types/project").DeliverableFormatOption["id"] = "equity_valuation",
  ) {
    if (reportTypes.some((item) => item.value === presetType)) {
      setReportType(presetType);
    }
    setDeliverableFormat(presetDeliverable);
    setGenerateError(null);
    setGenerateModal(true);
  }

  async function handleDownloadProjectIpo(
    docType: string,
    format: "pdf" | "docx" | "xlsx" | "pptx",
  ) {
    const key = `${docType}:${format}`;
    setIpoDownloading(key);
    try {
      const { blob, filename } = await ipoApi.downloadProjectDeliverable(
        project.id,
        selectedExchange,
        docType,
        format,
        language,
      );
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success(
        tri(
          locale,
          `${filename} transferido`,
          `${filename} downloaded`,
          `${filename} téléchargé`,
        ),
      );
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("reports.downloadError"));
    } finally {
      setIpoDownloading(null);
    }
  }

  const valuationReports = useMemo(
    () =>
      reports.filter(
        (r) =>
          r.metadata?.deliverable_format === "equity_valuation" ||
          r.metadata?.deliverable_format === "investment_memo" ||
          r.report_type === "mit",
      ),
    [reports],
  );

  const viabilityReports = useMemo(
    () => reports.filter((r) => !valuationReports.some((v) => v.id === r.id)),
    [reports, valuationReports],
  );

  const displayedReports = activeSection === "valuation" ? valuationReports : viabilityReports;

  if (loading) return <PageLoader />;

  return (
    <div className="space-y-4">
      <div className="va-project-hero overflow-hidden rounded-2xl border border-teal-900/10 px-5 py-5 sm:px-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-teal-700">
              {t("reports.module")}
            </p>
            <h2 className="mt-1 text-xl font-bold tracking-tight text-zinc-900 sm:text-2xl">
              {t("reports.title")}
            </h2>
            <p className="mt-2 max-w-xl text-sm leading-relaxed text-zinc-600">
              {t("reports.description")}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              variant="outline"
              onClick={() => setBrandingModal(true)}
              className="shrink-0 border-teal-300 bg-white/95 text-teal-900 hover:bg-teal-50"
            >
              <ImageIcon className="h-4 w-4 text-teal-700" />{" "}
              {tri(
                locale,
                "Escolher Capas & Páginas Intercalares",
                "Choose Covers & Chapter Dividers",
                "Choisir Couvertures & Intercalaires",
              )}
            </Button>
            {activeSection === "viability" ? (
              <Button onClick={() => openViabilityModal()} className="shrink-0 shadow-sm">
                <Plus className="h-4 w-4" />{" "}
                {tri(
                  locale,
                  "Gerar Relatório de Viabilidade",
                  "Generate Viability Report",
                  "Générer Rapport de Faisabilité",
                )}
              </Button>
            ) : (
              <Button
                onClick={() => openValuationModal("international", "equity_valuation")}
                className="shrink-0 bg-[#0B2265] text-white shadow-sm hover:bg-[#132F7A]"
              >
                <TrendingUp className="h-4 w-4" />{" "}
                {tri(
                  locale,
                  "Gerar Relatório de Valuation",
                  "Generate Valuation Report",
                  "Générer Rapport de Valorisation",
                )}
              </Button>
            )}
          </div>
        </div>

        {/* Separação clara entre Relatórios de Viabilidade e Relatórios de Valuation & Bolsa */}
        <div className="mt-4 flex flex-wrap gap-2 border-t border-teal-900/10 pt-3">
          <button
            type="button"
            onClick={() => setActiveSection("viability")}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              activeSection === "viability"
                ? "bg-teal-700 text-white shadow-sm"
                : "bg-white/80 text-zinc-700 hover:bg-white"
            }`}
          >
            <FileText className="h-4 w-4" />
            <span>
              {tri(
                locale,
                "Relatórios de Viabilidade (Banca & DFIs)",
                "Feasibility Studies (Banks & DFIs)",
                "Études de Faisabilité (Banques & DFI)",
              )}
            </span>
            <Badge variant={activeSection === "viability" ? "info" : "default"}>
              {viabilityReports.length}
            </Badge>
          </button>
          <button
            type="button"
            onClick={() => setActiveSection("valuation")}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              activeSection === "valuation"
                ? "bg-[#0B2265] text-white shadow-sm"
                : "bg-white/80 text-zinc-700 hover:bg-white"
            }`}
          >
            <TrendingUp className="h-4 w-4" />
            <span>
              {tri(
                locale,
                "Relatórios de Valuation & Bolsas (IPO)",
                "Valuation & Stock Exchanges (IPO)",
                "Valorisation & Bourses (IPO)",
              )}
            </span>
            <Badge variant={activeSection === "valuation" ? "warning" : "default"}>
              {valuationReports.length}
            </Badge>
          </button>
        </div>

        {activeSection === "viability" ? (
          <div className="mt-3 flex flex-wrap items-center gap-1.5">
            <span className="mr-1 text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
              {tri(locale, "Versões:", "Versions:", "Versions :")}
            </span>
            {(
              [
                ["international", tri(locale, "ViabilizA+ VUIFF (Geral)", "ViabilizA+ VUIFF (General)", "ViabilizA+ VUIFF (Général)")],
                ["bda", "BDA (EVTEF)"],
                ["bfa", "BFA (BNA 10/2020)"],
                ["fada", tri(locale, "FADA (Agrário)", "FADA (Agri)", "FADA (Agricole)")],
                ["ifc", "IFC (DFI)"],
                ["afdb", "AfDB / BAD"],
                ["world_bank", "World Bank (PPP)"],
                ["unido", tri(locale, "UNIDO", "UNIDO", "ONUDI")],
                ["academic", tri(locale, "Académico", "Academic", "Académique")],
              ] as const
            )
              .filter(([code]) => reportTypes.some((rt) => rt.value === code))
              .map(([code, lbl]) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => openViabilityModal(code as ReportType)}
                  className="rounded-lg border border-teal-200 bg-white px-2.5 py-1 text-[11px] font-medium text-teal-900 transition hover:border-teal-600 hover:bg-teal-50"
                >
                  + {lbl}
                </button>
              ))}
          </div>
        ) : (
          <div className="mt-3 flex flex-wrap items-center gap-1.5">
            <span className="mr-1 text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
              {tri(locale, "Versões Gerais:", "Standard Versions:", "Versions Standard :")}
            </span>
            <button
              type="button"
              onClick={() => openValuationModal("international", "equity_valuation")}
              className="rounded-lg border border-blue-200 bg-white px-2.5 py-1 text-[11px] font-medium text-[#0B2265] transition hover:border-[#0B2265] hover:bg-blue-50"
            >
              +{" "}
              {tri(
                locale,
                "Valuation Geral / Internacional (DCF & Múltiplos)",
                "International Equity Valuation (DCF & Multiples)",
                "Valorisation Internationale (DCF & Multiples)",
              )}
            </button>
            <button
              type="button"
              onClick={() => openValuationModal("ifc", "investment_memo")}
              className="rounded-lg border border-blue-200 bg-white px-2.5 py-1 text-[11px] font-medium text-[#0B2265] transition hover:border-[#0B2265] hover:bg-blue-50"
            >
              +{" "}
              {tri(
                locale,
                "Investment Memorandum (Private Equity / IFC)",
                "Investment Memorandum (Private Equity / IFC)",
                "Mémorandum d'Investissement (Private Equity / IFC)",
              )}
            </button>
            {reportTypes.some((rt) => rt.value === "mit") ? (
              <button
                type="button"
                onClick={() => openValuationModal("mit", "equity_valuation")}
                className="rounded-lg border border-blue-200 bg-white px-2.5 py-1 text-[11px] font-medium text-[#0B2265] transition hover:border-[#0B2265] hover:bg-blue-50"
              >
                +{" "}
                {tri(
                  locale,
                  "Valuation MIT (Opções Reais Black-Scholes)",
                  "MIT Valuation (Black-Scholes Real Options)",
                  "Valorisation MIT (Options Réelles Black-Scholes)",
                )}
              </button>
            ) : null}
          </div>
        )}

        {!isAdmin && reportTypes.length < 3 ? (
          <p className="mt-3 text-xs text-amber-700">
            {tri(
              locale,
              "Relatórios BFA e BDA exigem plano Starter ou superior.",
              "BFA and BDA reports require Starter or higher.",
              "Les rapports BFA et BDA nécessitent le forfait Starter ou supérieur.",
            )}{" "}
            <a href="/planos" className="underline">
              /planos
            </a>
          </p>
        ) : null}

        <div className="mt-3">
          <ReportOutlinePreview
            reportType={reportType}
            deliverableFormat={deliverableFormat}
            locale={locale}
            sector={project.sector}
          />
        </div>
      </div>

      {activeSection === "valuation" ? (
        <IpoValuationExportBar
          locale={locale}
          ipoAccess={ipoAccess}
          selectedExchange={selectedExchange}
          ipoDownloading={ipoDownloading}
          onExchangeChange={setSelectedExchange}
          onDownload={(docType, fmt) => void handleDownloadProjectIpo(docType, fmt)}
        />
      ) : null}

      <div className="grid gap-4 xl:grid-cols-12">
        <Card variant="panel" className="xl:col-span-7">
          <CardHeader
            eyebrow={
              activeSection === "valuation"
                ? tri(locale, "Valuation & Memorandos", "Valuation & Investment Memos", "Valorisation & Mémorandums")
                : t("projectTabs.reports")
            }
            title={
              activeSection === "valuation"
                ? tri(locale, "Relatórios de Valuation Gerados", "Generated Valuation Reports", "Rapports de Valorisation Générés")
                : t("reports.generated")
            }
            description={t("reports.documentsAvailable", { count: displayedReports.length })}
          />
          {displayedReports.length === 0 ? (
            <EmptyState
              compact
              title={t("reports.empty")}
              description={t("reports.emptyDescription")}
              action={
                <Button
                  size="sm"
                  onClick={() =>
                    activeSection === "valuation"
                      ? openValuationModal("international", "equity_valuation")
                      : openViabilityModal()
                  }
                >
                  <Plus className="h-4 w-4" />{" "}
                  {activeSection === "valuation"
                    ? tri(locale, "Gerar Relatório de Valuation", "Generate Valuation Report", "Générer Rapport de Valorisation")
                    : t("reports.generate")}
                </Button>
              }
            />
          ) : (
            <ProjectScrollPanel maxHeight="max-h-[min(52vh,500px)]">
              <ul className="divide-y divide-zinc-100">
                {displayedReports.map((report) => (
                  <li
                    key={report.id}
                    className="flex flex-wrap items-center justify-between gap-3 px-3 py-3 text-sm transition hover:bg-zinc-50/80"
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <div className="rounded-xl border border-teal-100 bg-teal-50 p-2.5">
                        <FileText className="h-5 w-5 text-teal-700" />
                      </div>
                      <div className="min-w-0">
                        <p className="truncate font-semibold text-zinc-900">
                          {report.title || report.report_type_label}
                        </p>
                        <p className="text-xs text-zinc-500">
                          {report.report_type_label} · {report.language.toUpperCase()} ·{" "}
                          {report.currency}
                          {report.metadata?.template_style
                            ? ` · ${(() => {
                                const tpl = templateOptions.find(
                                  (o) => o.id === report.metadata?.template_style,
                                );
                                if (tpl) {
                                  return tri(
                                    locale,
                                    tpl.label_pt,
                                    tpl.label_en,
                                    TEMPLATE_FR_MAP[tpl.id]?.label ?? tpl.label_en,
                                  );
                                }
                                return (
                                  report.metadata?.template_label ?? report.metadata?.template_style
                                );
                              })()}`
                            : ""}{" "}
                          · {formatDateTime(report.created_at, intlLocale)}
                        </p>
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant={report.status === "ready" ? "success" : "default"}>
                        {report.status === "ready"
                          ? tri(locale, "Pronto", "Ready", "Prêt")
                          : report.status === "pending"
                            ? tri(locale, "Pendente", "Pending", "En attente")
                            : report.status === "failed"
                              ? tri(locale, "Falhou", "Failed", "Échoué")
                              : report.status}
                      </Badge>
                      <Button
                        variant="outline"
                        size="sm"
                        loading={downloadingKey === `${report.id}:pdf`}
                        onClick={() => void handleDownload(report.id, "pdf")}
                        title={`${t("common.download")} PDF`}
                      >
                        <Download className="h-4 w-4" />
                        <span className="ml-1 text-[11px] font-semibold">PDF</span>
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        loading={downloadingKey === `${report.id}:teaser_pdf`}
                        onClick={() => void handleDownload(report.id, "teaser_pdf")}
                        title={tri(
                          locale,
                          "Resumo Executivo (2 Páginas PDF)",
                          "2-Page Executive Summary PDF",
                          "Résumé Exécutif (PDF 2 Pages)",
                        )}
                      >
                        <FileText className="h-4 w-4 text-emerald-700" />
                        <span className="ml-1 text-[11px] font-semibold text-emerald-800">
                          {tri(locale, "2 Págs", "2 Pages", "2 Pages")}
                        </span>
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        loading={downloadingKey === `${report.id}:docx`}
                        onClick={() => void handleDownload(report.id, "docx")}
                        title={`${t("common.download")} Word (.docx)`}
                      >
                        <FileText className="h-4 w-4 text-sky-700" />
                        <span className="ml-1 text-[11px] font-semibold text-sky-800">Word</span>
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        loading={downloadingKey === `${report.id}:pptx`}
                        onClick={() => void handleDownload(report.id, "pptx")}
                        title={
                          report.report_type === "academic"
                            ? tri(
                                locale,
                                "Slides Didácticos de Aula (.pptx)",
                                "University Lecture Slides (.pptx)",
                                "Diapositives de Cours Universitaire (.pptx)",
                              )
                            : tri(
                                locale,
                                "PowerPoint Investidores (.pptx)",
                                "Investor Pitch Deck (.pptx)",
                                "Présentation Investisseurs (.pptx)",
                              )
                        }
                      >
                        <Presentation className="h-4 w-4 text-orange-600" />
                        <span className="ml-1 text-[11px] font-semibold text-orange-700">
                          {report.report_type === "academic"
                            ? tri(locale, "Slides Aula", "Lecture", "Cours")
                            : "PPTX"}
                        </span>
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        loading={downloadingKey === `${report.id}:xlsx`}
                        onClick={() => void handleDownload(report.id, "xlsx")}
                        title={
                          report.report_type === "academic"
                            ? tri(
                                locale,
                                "Descarregar Caderno Excel Didáctico (.xlsx com fórmulas vivas)",
                                "Download Teaching Spreadsheet (.xlsx with live Excel formulas)",
                                "Télécharger le Classeur Pédagogique (.xlsx avec formules actives)",
                              )
                            : report.report_type === "bda"
                              ? tri(
                                  locale,
                                  "Descarregar Formulário Excel BDA (.xlsx)",
                                  "Download Official BDA Excel (.xlsx)",
                                  "Télécharger le Formulaire Excel BDA (.xlsx)",
                                )
                              : tri(
                                  locale,
                                  "Descarregar Modelo Financeiro Excel (12 Folhas SSoT)",
                                  "Download 12-Sheet Financial Model (.xlsx SSoT)",
                                  "Télécharger le Modèle Financier Excel (12 Onglets SSoT)",
                                )
                        }
                      >
                        <FileSpreadsheet className="h-4 w-4 text-amber-600" />
                        <span className="ml-1 text-[11px] font-semibold text-amber-700">
                          {report.report_type === "academic"
                            ? tri(locale, "Excel Aula", "Teaching .xlsx", "Excel Cours")
                            : report.report_type === "bda"
                              ? "Excel BDA"
                              : "Excel SSoT"}
                        </span>
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => void handlePrint(report.id)}
                        title={t("common.print")}
                      >
                        <Printer className="h-4 w-4" />
                      </Button>
                      {report.status === "ready" && canSendEmail ? (
                        <>
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => openEmail(report)}
                            title={t("reports.sendEmail")}
                          >
                            <Mail className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => openAction(report, "whatsapp")}
                            title="WhatsApp"
                          >
                            <MessageCircle className="h-4 w-4" />
                          </Button>
                          {bankApiAllowed &&
                          (report.report_type === "bfa" || report.report_type === "bda") ? (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => openAction(report, "bank")}
                              title={t("reports.submitBank")}
                            >
                              <Send className="h-4 w-4" />
                            </Button>
                          ) : null}
                        </>
                      ) : null}
                    </div>
                  </li>
                ))}
              </ul>
            </ProjectScrollPanel>
          )}
        </Card>

        {canSendEmail ? (
          <Card variant="panel" className="xl:col-span-5">
            <CardHeader
              eyebrow={t("reports.emailHistory")}
              title={t("reports.emailHistory")}
              description={t("reports.emailHistoryDesc")}
            />
            {emailHistory.length === 0 ? (
              <EmptyState compact title={t("reports.noEmails")} />
            ) : (
              <ProjectScrollPanel maxHeight="max-h-[min(52vh,500px)]">
                <ul className="divide-y divide-zinc-100">
                  {emailHistory.map((entry) => {
                    const meta = (entry.metadata ?? {}) as Record<string, unknown>;
                    const to =
                      (typeof meta.recipient === "string" && meta.recipient) ||
                      (typeof meta.to === "string" && meta.to) ||
                      "—";
                    const subject =
                      typeof meta.subject === "string" ? meta.subject : t("common.report");
                    return (
                      <li
                        key={entry.id}
                        className="flex flex-wrap items-start justify-between gap-3 px-3 py-3 text-sm"
                      >
                        <div className="flex min-w-0 items-start gap-2.5">
                          <div className="rounded-lg bg-teal-50 p-2 text-teal-700">
                            <Mail className="h-4 w-4" />
                          </div>
                          <div className="min-w-0">
                            <p className="truncate font-semibold text-zinc-900">{to}</p>
                            <p className="truncate text-xs text-zinc-500">{subject}</p>
                          </div>
                        </div>
                        <p className="shrink-0 text-[10px] text-zinc-400">
                          {formatDateTime(entry.created_at, intlLocale)}
                        </p>
                      </li>
                    );
                  })}
                </ul>
              </ProjectScrollPanel>
            )}
          </Card>
        ) : null}
      </div>

      <Modal
        open={generateModal}
        onClose={() => {
          setGenerateModal(false);
          setGenerateError(null);
        }}
        title={t("reports.generateModal")}
        description={t("reports.description")}
        size="lg"
        footer={
          <div className="flex justify-end gap-2">
            <Button
              variant="outline"
              onClick={() => {
                setGenerateModal(false);
                setGenerateError(null);
              }}
            >
              {t("common.cancel")}
            </Button>
            <Button onClick={() => void handleGenerate()} loading={generating}>
              {t("reports.generatePdf")}
            </Button>
          </div>
        }
      >
        <div className="grid gap-4 sm:grid-cols-2">
          {generateError && (
            <div className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 whitespace-pre-line sm:col-span-2">
              <p className="font-semibold text-amber-800 mb-1">
                {tri(
                  locale,
                  "Pré-requisitos em falta:",
                  "Missing prerequisites:",
                  "Prérequis manquants :",
                )}
              </p>
              {generateError}
            </div>
          )}

          {prereqCheck && !prereqCheck.ready && prereqCheck.pending.length > 0 && (
            <div className="rounded-lg border border-rose-200 bg-rose-50/70 p-3 text-xs text-rose-900 sm:col-span-2">
              <p className="font-semibold text-rose-950 mb-1">
                {tri(
                  locale,
                  "Itens pendentes para este formato:",
                  "Action required before generating:",
                  "Éléments requis avant la génération :",
                )}
              </p>
              <ul className="list-disc pl-4 space-y-0.5">
                {prereqCheck.pending.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          )}

          <CoverModelSelector
            locale={locale}
            coverModels={coverModels}
            selectedCoverId={coverStyle}
            hasPremiumAccess={hasPremiumCoverAccess}
            onSelect={(id) => {
              setCoverStyle(id);
              setBranding((prev) => ({ ...prev, cover_style: id }));
            }}
          />

          <ReportTemplateSelector
            locale={locale}
            templateStyle={templateStyle}
            templateOptions={templateOptions}
            onSelect={setTemplateStyle}
          />

          <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs sm:col-span-2">
            <span className="text-zinc-600">
              {tri(
                locale,
                "Páginas Intercalares (Parte I–IV) configuradas:",
                "Part I–IV Section Dividers configured:",
                "Pages intercalaires (Parties I–IV) configurées :",
              )}{" "}
              <b className="text-zinc-900">
                {branding.divider_i_preset || "thinker_angola"} /{" "}
                {branding.divider_ii_preset || "africa_skyline"} /{" "}
                {branding.divider_iii_preset || "serra_da_leba"} /{" "}
                {branding.divider_iv_preset || "esg_nature"}
              </b>
            </span>
            <button
              type="button"
              onClick={() => {
                setGenerateModal(false);
                setBrandingModal(true);
              }}
              className="font-semibold text-teal-700 underline hover:text-teal-900"
            >
              {tri(
                locale,
                "Alterar Páginas Intercalares",
                "Customize Part Dividers",
                "Modifier les Pages Intercalaires",
              )}
            </button>
          </div>

          <div className="sm:col-span-2">
            <ReportOutlinePreview
              reportType={reportType}
              deliverableFormat={deliverableFormat}
              locale={locale}
              sector={project.sector}
              defaultOpen
            />
          </div>

          <div className="rounded-lg border border-teal-100 bg-teal-50/70 p-3 text-xs text-teal-900 sm:col-span-2">
            <p className="font-semibold text-teal-950 mb-1">
              {tri(
                locale,
                "Requisitos para este relatório:",
                "Requirements for this format:",
                "Exigences pour ce format :",
              )}
            </p>
            {reportType === "international" && (
              <p className="leading-relaxed">
                {tri(
                  locale,
                  "Modelo Universal Viabiliza+Africa (VUIFF v1.0 — 22 Capítulos, Score 0–100, IFC/BM/AfDB/UNIDO/ADB). Requer: Itens de custo (tab Ingestão), Indicadores & Monte Carlo (tab Análise) e Orçamento rastreável com QR Code.",
                  "Viabiliza+Africa Universal Investment Feasibility Framework (VUIFF v1.0 — 22 Chapters, Score 0–100, IFC/BM/AfDB/UNIDO/ADB). Requires: Cost items (Ingestion), Indicators & Monte Carlo (Analysis), and Traceable Budget.",
                  "Modèle Universel Viabiliza+Africa (VUIFF v1.0 — 22 Chapitres, Score 0–100, IFC/BM/BAD/ONUDI/ADB). Requis : Postes de coûts (Ingérer), Indicateurs & Monte Carlo (Analyse) et Budget traçable avec QR Code.",
                )}
              </p>
            )}
            {reportType === "academic" && (
              <p className="leading-relaxed">
                {tri(
                  locale,
                  "Requer: Itens de custo (tab Ingestão) e Indicadores financeiros calculados (tab Análise). Gera PDF Didáctico, Word (.docx) com memória de cálculo passo-a-passo e Slides de Aula (.pptx).",
                  "Requires: Cost items (Ingestion tab) and Financial indicators calculated (Analysis tab). Generates Didactic PDF, editable Word (.docx) with worked formulas, and 12-slide Lecture Deck (.pptx).",
                  "Requis : Postes de coûts (Ingérer) et Indicateurs financiers calculés (Analyse). Génère un PDF Pédagogique, un Word (.docx) avec notes de calcul et des Diapositives de Cours (.pptx).",
                )}
              </p>
            )}
            {reportType === "bfa" && (
              <p className="leading-relaxed">
                {tri(
                  locale,
                  "Requer: NIF e Nome da empresa, BI do representante legal (Definições do projecto), Moeda em Kwanza (AOA), Indicadores calculados e Orçamento aprovado.",
                  "Requires: Company NIF and legal representative ID (Project settings), Currency in AOA, Financial indicators calculated, and an Approved Budget.",
                  "Requis : NIF et Raison sociale, pièce d'identité du représentant légal (Paramètres du projet), Devise en Kwanza (AOA), Indicateurs calculés et Budget approuvé.",
                )}
              </p>
            )}
            {reportType === "bda" && (
              <p className="leading-relaxed">
                {tri(
                  locale,
                  "Requer: Moeda em USD (Plano de Negócios) ou AOA (Financiamento BDA), Montante de investimento, Horizonte (mín. 1 ano), Itens de custo e Indicadores calculados (inclui EVTEF PDF oficial, Word e Formulário Excel BDA).",
                  "Requires: Currency in USD (Business Plan) or AOA (BDA Loan), Investment amount, Project horizon (min. 1 year), Cost items, and Calculated financial indicators (includes official EVTEF PDF, Word & BDA Excel Form).",
                  "Requis : Devise en USD (Business Plan) ou AOA (Crédit BDA), Montant d'investissement, Horizon (min. 1 an), Postes de coûts et Indicateurs calculés (inclut EVTEF PDF officiel, Word et Formulaire Excel BDA).",
                )}
              </p>
            )}
            {INSTITUTIONAL_META[reportType] ? (
              <div className="space-y-1 leading-relaxed">
                <p>
                  <strong>{tri(locale, "Foco Institucional:", "Focus:", "Axe Institutionnel :")}</strong>{" "}
                  {tri(
                    locale,
                    INSTITUTIONAL_META[reportType]!.focus_pt,
                    INSTITUTIONAL_META[reportType]!.focus_en,
                    INSTITUTIONAL_META[reportType]!.focus_fr,
                  )}
                </p>
                <p>
                  <strong>{tri(locale, "Perfil:", "Profile:", "Profil :")}</strong>{" "}
                  {tri(locale, "Risco", "Risk", "Risque")}:{" "}
                  <b>
                    {tri(
                      locale,
                      INSTITUTIONAL_META[reportType]!.risk,
                      INSTITUTIONAL_META[reportType]!.risk_en,
                      INSTITUTIONAL_META[reportType]!.risk_fr,
                    )}
                  </b>{" "}
                  · ESG:{" "}
                  <b>
                    {tri(
                      locale,
                      INSTITUTIONAL_META[reportType]!.esg,
                      INSTITUTIONAL_META[reportType]!.esg_en,
                      INSTITUTIONAL_META[reportType]!.esg_fr,
                    )}
                  </b>{" "}
                  · Stakeholder:{" "}
                  <b>
                    {tri(
                      locale,
                      INSTITUTIONAL_META[reportType]!.stakeholder,
                      INSTITUTIONAL_META[reportType]!.stakeholder_en,
                      INSTITUTIONAL_META[reportType]!.stakeholder_fr,
                    )}
                  </b>{" "}
                  · {tri(locale, "Melhor Uso:", "Best for:", "Usage Optimal :")}{" "}
                  <b>
                    {tri(
                      locale,
                      INSTITUTIONAL_META[reportType]!.use_pt,
                      INSTITUTIONAL_META[reportType]!.use_en,
                      INSTITUTIONAL_META[reportType]!.use_fr,
                    )}
                  </b>
                </p>
                <p className="text-[11px] text-teal-800">
                  {tri(
                    locale,
                    "Requer: Itens de custo (tab Ingestão) e Indicadores financeiros calculados (tab Análise). Gera PDF especializado, Word (.docx) e Slides (.pptx).",
                    "Requires: Cost items (Ingestion) and Financial indicators (Analysis). Exports PDF, editable Word (.docx) & 12-slide Deck (.pptx).",
                    "Requis : Postes de coûts (Ingérer) et Indicateurs financiers (Analyse). Exporte PDF spécialisé, Word (.docx) et Slides (.pptx).",
                  )}
                </p>
              </div>
            ) : null}
            {reportType === "fada" && (
              <p className="leading-relaxed">
                {tri(
                  locale,
                  "Requer: Identificação da entidade promotora, Moeda em Kwanza (AOA), Montante de investimento, Itens de custo e Indicadores financeiros calculados (11 páginas oficiais).",
                  "Requires: Promoter identification, Currency in AOA, Investment budget, Cost items, and Calculated financial indicators (11 official pages).",
                  "Requis : Identification du promoteur, Devise en Kwanza (AOA), Budget d'investissement, Postes de coûts et Indicateurs financiers calculés (11 pages officielles).",
                )}
              </p>
            )}
          </div>

          <Select
            label={t("common.format")}
            value={reportType}
            onChange={(e) => {
              setReportType(e.target.value as ReportType);
              setGenerateError(null);
            }}
          >
            {reportTypes.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </Select>
          <Select
            label={tri(
              locale,
              "Finalidade Bancável (Manual)",
              "Bankable Deliverable Format",
              "Format Livrable Bancable",
            )}
            value={deliverableFormat}
            onChange={(e) =>
              setDeliverableFormat(
                e.target.value as import("@/lib/types/project").DeliverableFormatOption["id"],
              )
            }
          >
            {deliverableOptions.map((item) => {
              const frDeliv = DELIVERABLE_FR_MAP[item.id];
              return (
                <option key={item.id} value={item.id}>
                  {tri(locale, item.label_pt, item.label_en, frDeliv?.label ?? item.label_en)} —{" "}
                  {tri(
                    locale,
                    item.audience_pt,
                    item.audience_en ?? item.audience_pt,
                    frDeliv?.audience ?? item.audience_en ?? item.audience_pt,
                  )}
                </option>
              );
            })}
          </Select>
          <Select
            label={`${t("common.language")} (${tri(
              locale,
              `Língua Oficial do País: ${officialCountryLang.toUpperCase()}`,
              `Official Country Language: ${officialCountryLang.toUpperCase()}`,
              `Langue Officielle du Pays : ${officialCountryLang.toUpperCase()}`,
            )})`}
            value={language}
            onChange={(e) => setLanguage(e.target.value as "pt" | "en" | "fr")}
          >
            <option value="pt">{t("reports.languages.pt")}</option>
            <option value="en">{t("reports.languages.en")}</option>
            <option value="fr">{t("reports.languages.fr")}</option>
          </Select>
          <Select
            label={t("common.currency")}
            value={reportCurrency}
            onChange={(e) => setReportCurrency(e.target.value)}
          >
            <option value="USD">USD</option>
            <option value="EUR">EUR</option>
            <option value="AOA">AOA</option>
            <option value="ZAR">ZAR ({tri(locale, "África do Sul", "South Africa", "Afrique du Sud")})</option>
            <option value="NGN">NGN ({tri(locale, "Nigéria", "Nigeria", "Nigéria")})</option>
            <option value="KES">KES ({tri(locale, "Quénia", "Kenya", "Kenya")})</option>
            <option value="RWF">RWF ({tri(locale, "Ruanda", "Rwanda", "Rwanda")})</option>
            <option value="EGP">EGP ({tri(locale, "Egipto", "Egypt", "Égypte")})</option>
            <option value="XOF">XOF (UEMOA / Sénégal)</option>
            <option value="XAF">XAF (CEMAC)</option>
            <option value="MZN">MZN ({tri(locale, "Moçambique", "Mozambique", "Mozambique")})</option>
            <option value="BWP">BWP (Botswana)</option>
            <option value="NAD">NAD ({tri(locale, "Namíbia", "Namibia", "Namibie")})</option>
            <option value="ZMW">ZMW ({tri(locale, "Zâmbia", "Zambia", "Zambie")})</option>
            <option value="TZS">TZS ({tri(locale, "Tanzânia", "Tanzania", "Tanzanie")})</option>
            <option value="CDF">CDF (RD Congo)</option>
            <option value="GHS">GHS (Ghana)</option>
            <option value="MAD">MAD ({tri(locale, "Marrocos", "Morocco", "Maroc")})</option>
            {project.currency &&
            ![
              "USD", "EUR", "AOA", "ZAR", "NGN", "KES", "RWF", "EGP",
              "XOF", "XAF", "MZN", "BWP", "NAD", "ZMW", "TZS", "CDF", "GHS", "MAD",
            ].includes(project.currency) ? (
              <option value={project.currency}>{project.currency}</option>
            ) : null}
          </Select>
          {reportType === "academic" && (
            <label className="flex items-start gap-2.5 rounded-lg border border-emerald-200 bg-emerald-50/60 p-3 text-xs text-emerald-950 sm:col-span-2 cursor-pointer">
              <input
                type="checkbox"
                checked={includeTeacherGuide}
                onChange={(e) => setIncludeTeacherGuide(e.target.checked)}
                className="mt-0.5 h-4 w-4 rounded border-emerald-400 text-emerald-700 focus:ring-emerald-600"
              />
              <span>
                <span className="block font-semibold">
                  {tri(
                    locale,
                    "Incluir Gabarito & Guia Pedagógico do Docente (Módulo Docente)",
                    "Include Teacher Solution Key & Pedagogical Notes",
                    "Inclure le Corrigé & Guide Pédagogique Enseignant",
                  )}
                </span>
                <span className="mt-0.5 block text-[11px] text-emerald-800">
                  {tri(
                    locale,
                    "Desmarque para distribuir a Edição do Estudante (PDF, Word e Slides de Aula) sem revelar as respostas comentadas das 6 questões.",
                    "When unchecked, generates the Student Case Study Edition (PDF, Word & Lecture Slides) without revealing exam solutions.",
                    "Décochez pour générer l'Édition Étudiant (PDF, Word et Diapositives de Cours) sans révéler les corrigés.",
                  )}
                </span>
              </span>
            </label>
          )}
        </div>
      </Modal>

      <SendReportEmailModal
        open={emailModalOpen}
        onClose={() => {
          setEmailModalOpen(false);
          setSelectedReport(null);
        }}
        project={project}
        report={selectedReport}
        onSent={() => void loadEmailHistory()}
      />

      <Modal
        open={actionModal === "whatsapp"}
        onClose={() => setActionModal(null)}
        title={t("reports.shareWhatsApp")}
        description={t("reports.shareLinkHint")}
        size="sm"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setActionModal(null)}>
              {t("common.cancel")}
            </Button>
            <Button onClick={() => void handleShareWhatsApp()} loading={submitting}>
              {t("reports.generateLink")}
            </Button>
          </div>
        }
      >
        <Input
          label={t("reports.phoneOptional")}
          value={whatsappPhone}
          onChange={(e) => setWhatsappPhone(e.target.value)}
          placeholder="+244 9XX XXX XXX"
        />
      </Modal>

      <Modal
        open={actionModal === "bank"}
        onClose={() => setActionModal(null)}
        title={t("reports.submitBankTitle")}
        description={t("reports.bankHint")}
        size="sm"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setActionModal(null)}>
              {t("common.cancel")}
            </Button>
            <Button onClick={() => void handleSubmitBank()} loading={submitting}>
              {t("reports.submit")}
            </Button>
          </div>
        }
      >
        <Select
          label={t("reports.bank")}
          value={bankCode}
          onChange={(e) => setBankCode(e.target.value as "bfa" | "bda")}
        >
          <option value="bfa">BFA</option>
          <option value="bda">BDA</option>
        </Select>
      </Modal>

      <Modal
        open={brandingModal}
        onClose={() => setBrandingModal(false)}
        title={tri(
          locale,
          "Identidade da Capa, Consultoria & Imagens",
          "Report Cover, Consultancy & Chapter Art",
          "Identité de Couverture, Cabinet & Illustrations",
        )}
        description={tri(
          locale,
          "Personalize a licença da consultoria no rodapé, o logótipo prioritário (Promotora > Consultoria) e imagens de capa/capítulos.",
          "Customize consultancy license footer, promoter/consultancy logo priority and cover/chapter illustrations.",
          "Personnalisez la licence du cabinet en pied de page, le logo prioritaire (Promoteur > Cabinet) et les visuels de couverture/chapitres.",
        )}
        size="lg"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setBrandingModal(false)}>
              {t("common.cancel")}
            </Button>
            <Button onClick={() => void handleSaveBranding()} loading={savingBranding}>
              {tri(locale, "Guardar Identidade", "Save Branding", "Enregistrer l'Identité")}
            </Button>
          </div>
        }
      >
        <div className="space-y-4">
          <CoverModelSelector
            locale={locale}
            coverModels={coverModels}
            selectedCoverId={branding.cover_style ?? coverStyle}
            hasPremiumAccess={hasPremiumCoverAccess}
            onSelect={(id) => {
              setCoverStyle(id);
              setBranding((prev) => ({ ...prev, cover_style: id }));
            }}
          />

          <DividerPresetsSelector
            locale={locale}
            presets={dividerPresets}
            hasPremiumAccess={hasPremiumCoverAccess}
            values={{
              divider_i_preset: branding.divider_i_preset,
              divider_ii_preset: branding.divider_ii_preset,
              divider_iii_preset: branding.divider_iii_preset,
              divider_iv_preset: branding.divider_iv_preset,
            }}
            onChange={(field, presetId) =>
              setBranding((prev) => ({ ...prev, [field]: presetId }))
            }
          />

          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              label={tri(locale, "Nome da Consultoria", "Consultancy Firm Name", "Nom du Cabinet de Conseil")}
              value={branding.consultancy_name ?? ""}
              onChange={(e) => setBranding((prev) => ({ ...prev, consultancy_name: e.target.value }))}
              placeholder={tri(locale, "Ex.: Horizonte Consultores, Lda", "e.g. Horizon Advisory Ltd.", "Ex. : Horizon Conseil SARL")}
            />
            <Input
              label={tri(locale, "Licença da Consultoria", "Consultancy License Number", "Numéro d'Agrément du Cabinet")}
              value={branding.consultancy_license ?? ""}
              onChange={(e) => setBranding((prev) => ({ ...prev, consultancy_license: e.target.value }))}
              placeholder="Ex.: Lic. N.º 042/MINFIN/2026"
            />
            <Input
              label={tri(locale, "Telefone (Consultoria / Promotora)", "Contact Phone (Consultancy / Promoter)", "Téléphone (Cabinet / Promoteur)")}
              value={branding.consultancy_phone ?? ""}
              onChange={(e) => setBranding((prev) => ({ ...prev, consultancy_phone: e.target.value }))}
              placeholder="+244 923 000 000"
            />
            <Input
              label={tri(locale, "E-mail (Consultoria / Promotora)", "Contact Email (Consultancy / Promoter)", "E-mail (Cabinet / Promoteur)")}
              value={branding.consultancy_email ?? ""}
              onChange={(e) => setBranding((prev) => ({ ...prev, consultancy_email: e.target.value }))}
              placeholder="contacto@consultoria.co.ao"
            />
          </div>

          <div className="space-y-3 rounded-xl border border-teal-200 bg-teal-50/50 p-3.5">
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wide text-teal-900">
                {tri(
                  locale,
                  "Responsável Técnico & Cédula Profissional (Contracapa, DRE e Balanço)",
                  "Technical Signatory & Professional License (Back Cover, P&L & Balance Sheet)",
                  "Responsable Technique & Licence Professionnelle (4e de couverture, Compte de Résultat & Bilan)",
                )}
              </h4>
              <p className="mt-1 text-[11px] leading-relaxed text-teal-800">
                {tri(
                  locale,
                  "Economistas (OEA), Analistas Financeiros e Gestores Certificados assinam legalmente Estudos de Viabilidade e Demonstrações Previsionais. Contas históricas de empresas em operação são subscritas por Contabilista/Auditor (ex.: OCPCA).",
                  "Certified Economists, Financial Analysts, and Managers legally subscribe Feasibility Studies and Projected Statements. Historical statutory accounts remain under a registered Accountant/Auditor.",
                  "Les Économistes, Analystes et Gestionnaires certifiés signent les Études de Faisabilité et États Prévisionnels. Les comptes historiques restent sous la responsabilité d'un Comptable/Expert-Comptable inscrit.",
                )}
              </p>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <Input
                label={tri(locale, "Nome do Profissional Assinante", "Technical Signatory Full Name", "Nom du Signataire Technique")}
                value={branding.signatory_name ?? ""}
                onChange={(e) => setBranding((prev) => ({ ...prev, signatory_name: e.target.value }))}
                placeholder={tri(locale, "Ex.: Dr. Luís Batalha", "e.g. Dr. Thabo Mokoena", "Ex. : Dr. Amadou Diallo")}
              />
              <Select
                label={tri(locale, "Categoria Profissional", "Professional Category", "Catégorie Professionnelle")}
                value={branding.signatory_category ?? "economist"}
                onChange={(e) => {
                  const nextCat = e.target.value as SignatoryCategory;
                  setBranding((prev) => ({
                    ...prev,
                    signatory_category: nextCat,
                    signatory_order: suggestSignatoryOrder(project.country, nextCat),
                  }));
                }}
              >
                <option value="economist">
                  {tri(locale, "Economista Certificado", "Certified Economist", "Économiste Certifié")}
                </option>
                <option value="accountant">
                  {tri(locale, "Contabilista Certificado", "Certified Accountant", "Comptable Certifié")}
                </option>
                <option value="chartered_accountant">
                  {tri(locale, "Perito Contabilista / Revisor de Contas", "Chartered Accountant / Auditor", "Expert-Comptable / Commissaire aux Comptes")}
                </option>
                <option value="financial_analyst">
                  {tri(locale, "Analista Financeiro Certificado", "Certified Financial Analyst", "Analyste Financier Certifié")}
                </option>
                <option value="manager">
                  {tri(locale, "Gestor de Projectos Certificado", "Certified Project Manager", "Gestionnaire de Projet Certifié")}
                </option>
                <option value="engineer">
                  {tri(locale, "Engenheiro Especialista Certificado (OEAng)", "Certified Specialist Engineer", "Ingénieur Spécialiste Certifié")}
                </option>
                <option value="other">
                  {tri(locale, "Outro Especialista Técnico", "Other Technical Specialist", "Autre Spécialiste Technique")}
                </option>
              </Select>
              <Input
                label={tri(locale, "Ordem / Entidade Registo", "Professional Order / Body", "Ordre / Organisme Régulateur")}
                value={branding.signatory_order ?? ""}
                onChange={(e) => setBranding((prev) => ({ ...prev, signatory_order: e.target.value }))}
                placeholder="Ex.: OEA / OCPCA / SAICA / ONECCA"
              />
              <Input
                label={tri(locale, "N.º da Cédula Profissional", "Professional License / Cédula No.", "Numéro de Licence / Carte Pro.")}
                value={branding.signatory_license ?? ""}
                onChange={(e) => setBranding((prev) => ({ ...prev, signatory_license: e.target.value }))}
                placeholder="Ex.: Cédula N.º 1482/OEA-AO"
              />
            </div>

            {(project.project_mode === "expansion" ||
              Boolean(branding.historical_accountant_name) ||
              Boolean(branding.historical_accountant_license)) && (
              <div className="mt-2 rounded-lg border border-teal-200/80 bg-white/80 p-3">
                <p className="mb-2 text-[11px] font-semibold text-zinc-700">
                  {tri(
                    locale,
                    "Contabilista / Perito de Contas Históricas (Expansão / IPO — Opcional)",
                    "Historical Accounts Accountant / Auditor (Expansion / IPO — Optional)",
                    "Comptable / Auditeur des Comptes Historiques (Extension / IPO — Optionnel)",
                  )}
                </p>
                <div className="grid gap-2.5 sm:grid-cols-3">
                  <Input
                    label={tri(locale, "Nome do Contabilista", "Accountant Name", "Nom du Comptable")}
                    value={branding.historical_accountant_name ?? ""}
                    onChange={(e) => setBranding((prev) => ({ ...prev, historical_accountant_name: e.target.value }))}
                    placeholder={tri(locale, "Ex.: Ana Paula Costa", "e.g. Jane Doe", "Ex. : Fatou Ndiaye")}
                  />
                  <Input
                    label={tri(locale, "Ordem Contabilística", "Accounting Body", "Ordre Comptable")}
                    value={branding.historical_accountant_order ?? ""}
                    onChange={(e) => setBranding((prev) => ({ ...prev, historical_accountant_order: e.target.value }))}
                    placeholder="OCPCA / SAICA / ONECCA"
                  />
                  <Input
                    label={tri(locale, "Cédula Contabilista", "Accountant License", "Licence Comptable")}
                    value={branding.historical_accountant_license ?? ""}
                    onChange={(e) => setBranding((prev) => ({ ...prev, historical_accountant_license: e.target.value }))}
                    placeholder="Ex.: OCPCA-0891"
                  />
                </div>
              </div>
            )}

            <div className="mt-2 rounded-lg border border-amber-200/80 bg-amber-50/40 p-3">
              <p className="mb-2 text-[11px] font-semibold text-amber-950">
                {tri(
                  locale,
                  "Co-Assinatura Técnica de Engenharia (OEAng — Selo Estudo Técnico-Económico Certificado)",
                  "Engineering Technical Co-Signatory (Engineering Order — Certified Study Seal)",
                  "Co-Signature Technique d'Ingénierie (Ordre des Ingénieurs — Label Étude Certifiée)",
                )}
              </p>
              <div className="grid gap-2.5 sm:grid-cols-2">
                <Input
                  label={tri(locale, "Engenheiro Especialista", "Lead Engineer Name", "Nom de l'Ingénieur")}
                  value={branding.engineering_reviewer_name ?? ""}
                  onChange={(e) => setBranding((prev) => ({ ...prev, engineering_reviewer_name: e.target.value }))}
                  placeholder={tri(locale, "Ex.: Eng.º Mateus Quiosa", "e.g. Eng. David Banda", "Ex. : Ing. Moussa Diop")}
                />
                <Input
                  label={tri(locale, "Especialidade (Construção / Energia / Agro / Indústria)", "Engineering Specialty", "Spécialité d'Ingénierie")}
                  value={branding.engineering_specialty ?? ""}
                  onChange={(e) => setBranding((prev) => ({ ...prev, engineering_specialty: e.target.value }))}
                  placeholder={tri(locale, "Ex.: Engenharia Industrial / Energia", "e.g. Industrial / Energy Engineering", "Ex. : Génie Industriel")}
                />
                <Input
                  label={tri(locale, "Ordem de Engenharia", "Engineering Order / Council", "Ordre des Ingénieurs")}
                  value={branding.engineering_reviewer_order ?? ""}
                  onChange={(e) => setBranding((prev) => ({ ...prev, engineering_reviewer_order: e.target.value }))}
                  placeholder="Ex.: OEAng — Ordem dos Engenheiros de Angola"
                />
                <Input
                  label={tri(locale, "Cédula / Carteira Engenheiro", "Engineer License No.", "Licence Ingénieur N°")}
                  value={branding.engineering_reviewer_license ?? ""}
                  onChange={(e) => setBranding((prev) => ({ ...prev, engineering_reviewer_license: e.target.value }))}
                  placeholder="Ex.: OEAng-3104/M"
                />
              </div>
              <label className="mt-2.5 inline-flex items-center gap-2 text-xs font-medium text-amber-950">
                <input
                  type="checkbox"
                  checked={Boolean(branding.certified_joint_seal)}
                  onChange={(e) => setBranding((prev) => ({ ...prev, certified_joint_seal: e.target.checked }))}
                  className="rounded border-amber-400"
                />
                {tri(
                  locale,
                  "Emitir Selo Conjunto: «Estudo Técnico-Económico Certificado» (requer Cédula/Ordem de Engenharia acima ou no assinante principal)",
                  "Issue Joint Seal: «Certified Technical-Economic Study» (requires Engineering License/Order)",
                  "Émettre le Label Conjoint : «Étude Technico-Économique Certifiée» (requiert Licence d'Ingénieur)",
                )}
              </label>
            </div>
          </div>

          <div className="grid gap-3 rounded-xl border border-zinc-200 bg-zinc-50/70 p-3 sm:grid-cols-3">
            {(
              [
                ["promoter_logo", tri(locale, "1. Logótipo Promotora", "1. Promoter Logo", "1. Logo Promoteur"), 420, true],
                ["consultancy_logo", tri(locale, "2. Logótipo Consultoria", "2. Consultancy Logo (Fallback)", "2. Logo Cabinet (Secours)"), 420, true],
                ["cover_image", tri(locale, "Imagem HD de Capa (Opcional)", "HD Cover Image (Optional)", "Image HD de Couverture (Optionnel)"), 1100, false],
              ] as Array<[keyof ReportBrandingPayload, string, number, boolean]>
            ).map(([field, lbl, maxW, isLogo]) => (
              <div key={field} className="space-y-1.5">
                <label className="block text-xs font-semibold text-zinc-700">{lbl}</label>
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={(e) => void handleBrandingImagePick(field, e.target.files?.[0] ?? null, maxW, isLogo)}
                  className="block w-full text-[11px] text-zinc-600 file:mr-2 file:rounded-md file:border-0 file:bg-teal-50 file:px-2.5 file:py-1 file:text-xs file:font-medium file:text-teal-800 hover:file:bg-teal-100"
                />
                {branding[field] ? (
                  <div className="flex items-center justify-between gap-2 rounded border border-zinc-200 bg-white px-2 py-1 text-[11px] text-emerald-700">
                    <span>{tri(locale, "Carregada", "Image loaded", "Image chargée")}</span>
                    <button
                      type="button"
                      onClick={() => setBranding((prev) => ({ ...prev, [field]: null }))}
                      className="text-red-600 hover:underline"
                    >
                      {tri(locale, "Limpar", "Clear", "Effacer")}
                    </button>
                  </div>
                ) : (
                  <p className="text-[10px] text-zinc-500">
                    {field === "cover_image"
                      ? tri(
                          locale,
                          "Automática pelo Sector/Cidade",
                          "Auto-uses Sector/City HD photo",
                          "Photo HD automatique Secteur/Ville",
                        )
                      : tri(locale, "Opcional (PNG/JPG)", "Optional PNG/JPG", "Optionnel (PNG/JPG)")}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      </Modal>
    </div>
  );
}
