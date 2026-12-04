"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import {
  Download,
  FileSpreadsheet,
  FileText,
  Landmark,
  Lock,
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
import { ApiError } from "@/lib/api/http-client";
import { ingestionApi } from "@/lib/api/ingestion-api";
import { ipoApi } from "@/lib/api/ipo-api";
import { reportsApi } from "@/lib/api/reports-api";
import { formatDateTime } from "@/lib/utils/format";
import type { AuditTrailEntry } from "@/lib/types/ingestion";
import type {
  Report,
  ReportTemplateOption,
  ReportTemplateStyle,
  ReportType,
} from "@/lib/types/reports";
import type { Project } from "@/lib/types/project";
import { SendReportEmailModal } from "./send-report-email-modal";
import { ProjectScrollPanel } from "@/features/projects/components/project-scroll-panel";
import { useMySubscription } from "@/hooks/use-my-subscription";
import type { PlanCapabilities } from "@/lib/types/subscription";

type ActionModal = "whatsapp" | "bank" | null;

const DEFAULT_TEMPLATE_OPTIONS: ReportTemplateOption[] = [
  {
    id: "classic",
    label_pt: "Clássico Editorial (Chevron Foto)",
    label_en: "Editorial Classic (Chevron Photo)",
    description_pt: "Recorte lateral chevron em ângulo com foto do sector tonalizada e emblema hexagonal.",
    description_en: "Angled chevron right split with sector-tinted photography & hexagonal crest.",
    colors: { primary: "#4D2011", secondary: "#9A3412", accent: "#2F6B3B", surface: "#FAF7F2", cover_layout: "split_right" },
  },
  {
    id: "modern",
    label_pt: "Moderno Executivo (Diagonal)",
    label_en: "Modern Executive (Diagonal)",
    description_pt: "Canto geométrico superior, triângulos de destaque e foto sectorial diagonal na base.",
    description_en: "Upper geometric corner, accent triangles & diagonal bottom-right sector photo.",
    colors: { primary: "#0A2540", secondary: "#0F2942", accent: "#0D9488", surface: "#F8FAFC", cover_layout: "hero_banner" },
  },
  {
    id: "minimal",
    label_pt: "Minimalista & Campus / Clínicas",
    label_en: "Swiss Minimalist & Campus",
    description_pt: "Papel puro suíço com quadro fotográfico arquitectónico no topo direito (ideal Academia/Saúde).",
    description_en: "Pure Swiss layout with top-right framed sector photo inset (ideal Academy/Health).",
    colors: { primary: "#18181B", secondary: "#3F3F46", accent: "#0F766E", surface: "#FFFFFF", cover_layout: "swiss_minimal" },
  },
  {
    id: "executive",
    label_pt: "Executive Banking & Editorial BDC",
    label_en: "Executive Banking & BDC Editorial",
    description_pt: "Estética institucional BDC: azul-marinho real, ouro âmbar, índice em pílulas romanas e demonstrações IFRS limpas.",
    description_en: "BDC institutional style: Royal Navy, warm gold, Roman pill index & crisp IFRS/PGC financial tables.",
    colors: { primary: "#0B2265", secondary: "#1E3A8A", accent: "#F5A623", surface: "#EFE6DC", cover_layout: "split_left" },
  },
  {
    id: "corporate",
    label_pt: "Corporativo Agro, Energia & ESG",
    label_en: "Corporate Agro, Energy & ESG",
    description_pt: "Chevron verde floresta & âmbar com fotografia sectorial de agronegócio, energia ou ESG.",
    description_en: "Forest green & amber chevron cut featuring agribusiness, energy or ESG photography.",
    colors: { primary: "#064E3B", secondary: "#047857", accent: "#D97706", surface: "#F4FBF7", cover_layout: "split_right" },
  },
];

function TemplateMiniCover({ colors }: { colors: ReportTemplateOption["colors"] }) {
  return (
    <div
      className="relative h-14 w-11 shrink-0 overflow-hidden rounded border border-zinc-200 shadow-xs"
      style={{ backgroundColor: colors.surface }}
    >
      {colors.cover_layout === "split_right" ? (
        <>
          <div
            className="absolute inset-y-0 right-0 w-4.5"
            style={{
              backgroundColor: colors.primary,
              clipPath: "polygon(28% 0%, 100% 0%, 100% 100%, 28% 100%, 0% 50%)",
            }}
          >
            <div
              className="mx-auto mt-5 h-2 w-2 rounded-full border"
              style={{ backgroundColor: colors.surface, borderColor: colors.accent }}
            />
          </div>
          <div className="p-1.5 pr-4">
            <div className="h-1 w-4 rounded-xs" style={{ backgroundColor: colors.accent }} />
            <div className="mt-2 h-1.5 w-5 rounded-xs" style={{ backgroundColor: colors.primary }} />
            <div className="mt-1 h-1 w-4 rounded-xs" style={{ backgroundColor: colors.secondary }} />
          </div>
        </>
      ) : colors.cover_layout === "split_left" ? (
        <>
          <div className="absolute inset-y-0 left-0 w-2" style={{ backgroundColor: colors.primary }} />
          <div className="absolute inset-y-0 left-2 w-0.5" style={{ backgroundColor: colors.accent }} />
          <div
            className="absolute inset-x-0 bottom-0 left-2 h-3.5 opacity-90"
            style={{
              backgroundColor: colors.secondary,
              clipPath: "polygon(0 28%, 100% 0, 100% 100%, 0% 100%)",
            }}
          />
          <div className="p-1.5 pl-3">
            <div className="mt-1 h-1.5 w-5 rounded-xs" style={{ backgroundColor: colors.primary }} />
            <div className="mt-1 h-1 w-4 rounded-xs opacity-60" style={{ backgroundColor: colors.secondary }} />
          </div>
        </>
      ) : colors.cover_layout === "hero_banner" ? (
        <>
          <div
            className="absolute left-0 top-0 h-5 w-5 bg-zinc-300"
            style={{ clipPath: "polygon(0 0, 100% 0, 0 100%)" }}
          />
          <div
            className="absolute left-3 top-1 h-1.5 w-1.5"
            style={{ backgroundColor: colors.accent, clipPath: "polygon(0 0, 100% 0, 0 100%)" }}
          />
          <div
            className="absolute bottom-0 right-0 h-5 w-6"
            style={{ backgroundColor: colors.primary, clipPath: "polygon(100% 0, 0 100%, 100% 100%)" }}
          />
          <div className="p-1.5 pt-4">
            <div className="h-1.5 w-5 rounded-xs" style={{ backgroundColor: colors.primary }} />
            <div className="mt-1 h-1 w-4 rounded-xs" style={{ backgroundColor: colors.accent }} />
          </div>
        </>
      ) : (
        <div className="relative h-full w-full p-1.5">
          <div className="h-0.5 w-3" style={{ backgroundColor: colors.primary }} />
          <div
            className="absolute right-1 top-1 h-4 w-3.5 border"
            style={{ backgroundColor: colors.secondary, borderColor: colors.accent }}
          />
          <div className="mt-2 h-1.5 w-4 rounded-xs" style={{ backgroundColor: colors.primary }} />
          <div className="mt-3 h-0.5 w-full bg-zinc-200" />
          <div className="mt-1 h-0.5 w-6" style={{ backgroundColor: colors.accent }} />
        </div>
      )}
    </div>
  );
}

const INSTITUTIONAL_META: Partial<
  Record<
    ReportType,
    {
      focus_pt: string;
      focus_en: string;
      risk: string;
      risk_en: string;
      esg: string;
      esg_en: string;
      stakeholder: string;
      stakeholder_en: string;
      use_pt: string;
      use_en: string;
    }
  >
> = {
  world_bank: {
    focus_pt: "PPP e infraestruturas (VfM, VGF, Riscos PPP & ESF)",
    focus_en: "PPP & infrastructure (VfM, VGF, PPP Risk & ESF)",
    risk: "Alto",
    risk_en: "High",
    esg: "Alto",
    esg_en: "High",
    stakeholder: "Alto",
    stakeholder_en: "High",
    use_pt: "Projectos públicos e concessões",
    use_en: "Public projects & concessions",
  },
  ifc: {
    focus_pt: "Private Equity / Project Finance (PS1–PS8, DSCR/LLCR & MOIC)",
    focus_en: "Private Equity / Project Finance (PS1–PS8, DSCR/LLCR & MOIC)",
    risk: "Alto",
    risk_en: "High",
    esg: "Muito Alto",
    esg_en: "Very High",
    stakeholder: "Médio",
    stakeholder_en: "Medium",
    use_pt: "Projectos privados e banca DFI",
    use_en: "Private projects & DFI debt",
  },
  afdb: {
    focus_pt: "Desenvolvimento África (High 5s, ADOA, Agenda 2063 & SADC)",
    focus_en: "Africa Development (High 5s, ADOA, Agenda 2063 & SADC)",
    risk: "Alto",
    risk_en: "High",
    esg: "Médio",
    esg_en: "Medium",
    stakeholder: "Alto",
    stakeholder_en: "High",
    use_pt: "Projectos públicos África & corredores",
    use_en: "African public projects & corridors",
  },
  adb: {
    focus_pt: "Análise Económica (Shadow Pricing SCF/SWRF, ENPV/EIRR & O&M)",
    focus_en: "Economic Analysis (Shadow Pricing SCF/SWRF, ENPV/EIRR & O&M)",
    risk: "Alto",
    risk_en: "High",
    esg: "Médio",
    esg_en: "Medium",
    stakeholder: "Médio",
    stakeholder_en: "Medium",
    use_pt: "Infraestruturas económicas",
    use_en: "Economic infrastructure",
  },
  unido: {
    focus_pt: "Projectos industriais (COMFAR, Ramp-up, OEE & Break-Even)",
    focus_en: "Industrial projects (COMFAR, Ramp-up, OEE & Break-Even)",
    risk: "Médio",
    risk_en: "Medium",
    esg: "Médio",
    esg_en: "Medium",
    stakeholder: "Baixo",
    stakeholder_en: "Low",
    use_pt: "Indústria e PMEs",
    use_en: "Industry & SMEs",
  },
  mit: {
    focus_pt: "Avaliação académica (Opções Reais, CAPM, MIRR & Monte Carlo)",
    focus_en: "Academic appraisal (Real Options, CAPM, MIRR & Monte Carlo)",
    risk: "Alto",
    risk_en: "High",
    esg: "Médio",
    esg_en: "Medium",
    stakeholder: "Médio",
    stakeholder_en: "Medium",
    use_pt: "Ensino, MBA e modelagem avançada",
    use_en: "University teaching & modelling",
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
  const [templateStyle, setTemplateStyle] = useState<ReportTemplateStyle>("classic");
  const [templateOptions, setTemplateOptions] =
    useState<ReportTemplateOption[]>(DEFAULT_TEMPLATE_OPTIONS);
  const [language, setLanguage] = useState(locale);
  const [reportCurrency, setReportCurrency] = useState<string>(project.currency || displayCurrency);
  const [includeTeacherGuide, setIncludeTeacherGuide] = useState(true);
  const [whatsappPhone, setWhatsappPhone] = useState("");
  const [bankCode, setBankCode] = useState<"bfa" | "bda">("bfa");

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
      setReportCurrency("USD");
    } else {
      setReportCurrency(project.currency || displayCurrency);
    }
  }, [reportType, project.currency, displayCurrency]);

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
      })
      .catch(() => {
        /* fallback para DEFAULT_TEMPLATE_OPTIONS */
      });
  }, []);

  async function handleGenerate() {
    setGenerating(true);
    setGenerateError(null);
    try {
      await reportsApi.generate(project.id, {
        report_type: reportType,
        language,
        currency: reportCurrency,
        template_style: templateStyle,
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
    }
  }

  async function handlePrint(reportId: string) {
    try {
      const { blob } = await reportsApi.print(project.id, reportId);
      const url = URL.createObjectURL(blob);
      const win = window.open(url, "_blank");
      if (win) {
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
      toast.success(`${filename} transferido`);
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
            {activeSection === "viability" ? (
              <Button onClick={() => openViabilityModal()} className="shrink-0 shadow-sm">
                <Plus className="h-4 w-4" />{" "}
                {locale === "en" ? "Generate Viability Report" : "Gerar Relatório de Viabilidade"}
              </Button>
            ) : (
              <Button
                onClick={() => openValuationModal("international", "equity_valuation")}
                className="shrink-0 bg-[#0B2265] text-white shadow-sm hover:bg-[#132F7A]"
              >
                <TrendingUp className="h-4 w-4" />{" "}
                {locale === "en" ? "Generate Valuation Report" : "Gerar Relatório de Valuation"}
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
              {locale === "en" ? "Feasibility Studies (Banks & DFIs)" : "Relatórios de Viabilidade (Banca & DFIs)"}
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
              {locale === "en"
                ? "Valuation & Stock Exchanges (IPO)"
                : "Relatórios de Valuation & Bolsas (IPO)"}
            </span>
            <Badge variant={activeSection === "valuation" ? "warning" : "default"}>
              {valuationReports.length}
            </Badge>
          </button>
        </div>

        {activeSection === "viability" ? (
          <div className="mt-3 flex flex-wrap items-center gap-1.5">
            <span className="mr-1 text-[11px] font-semibold uppercase tracking-wide text-zinc-500">
              {locale === "en" ? "Versions:" : "Versões:"}
            </span>
            {(
              [
                ["international", "ViabilizA+ VUIFF (Geral)"],
                ["bda", "BDA (EVTEF)"],
                ["bfa", "BFA (BNA 10/2020)"],
                ["fada", "FADA (Agrário)"],
                ["ifc", "IFC (DFI)"],
                ["afdb", "AfDB / BAD"],
                ["world_bank", "World Bank (PPP)"],
                ["unido", "UNIDO"],
                ["academic", "Académico"],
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
              {locale === "en" ? "Standard Versions:" : "Versões Gerais:"}
            </span>
            <button
              type="button"
              onClick={() => openValuationModal("international", "equity_valuation")}
              className="rounded-lg border border-blue-200 bg-white px-2.5 py-1 text-[11px] font-medium text-[#0B2265] transition hover:border-[#0B2265] hover:bg-blue-50"
            >
              + Valuation Geral / Internacional (DCF & Múltiplos)
            </button>
            <button
              type="button"
              onClick={() => openValuationModal("ifc", "investment_memo")}
              className="rounded-lg border border-blue-200 bg-white px-2.5 py-1 text-[11px] font-medium text-[#0B2265] transition hover:border-[#0B2265] hover:bg-blue-50"
            >
              + Investment Memorandum (Private Equity / IFC)
            </button>
            {reportTypes.some((rt) => rt.value === "mit") ? (
              <button
                type="button"
                onClick={() => openValuationModal("mit", "equity_valuation")}
                className="rounded-lg border border-blue-200 bg-white px-2.5 py-1 text-[11px] font-medium text-[#0B2265] transition hover:border-[#0B2265] hover:bg-blue-50"
              >
                + Valuation MIT (Opções Reais Black-Scholes)
              </button>
            ) : null}
          </div>
        )}

        {!isAdmin && reportTypes.length < 3 ? (
          <p className="mt-3 text-xs text-amber-700">
            {locale === "en"
              ? "BFA and BDA reports require Starter or higher."
              : "Relatórios BFA e BDA exigem plano Starter ou superior."}{" "}
            <a href="/planos" className="underline">
              /planos
            </a>
          </p>
        ) : null}
      </div>

      {activeSection === "valuation" ? (
        <Card variant="panel" className="border-[#0B2265]/20 bg-gradient-to-br from-slate-50 via-white to-amber-50/30">
          <CardHeader
            eyebrow="Mercado de Capitais & Admissão em Bolsa (Big Four Suite)"
            title={
              locale === "en"
                ? "Exchange-Specific IPO & Corporate Valuation Pack"
                : "Valuation Corporativo & Documentação por Bolsa Africana"
            }
            description={
              locale === "en"
                ? "Auto-synced directly from this project's indicators & financials for BODIVA, JSE, NGX, BVM, BVC, EGX or Casablanca."
                : "Sincronizado automaticamente com os indicadores e fluxos deste projecto para BODIVA, JSE, NGX, BVM, BVC, EGX ou Casablanca."
            }
          />
          {!ipoAccess ? (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-300/70 bg-amber-50/60 p-4">
              <div className="flex items-start gap-2.5">
                <Lock className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                <div className="text-xs text-amber-950">
                  <p className="font-semibold">
                    {locale === "en"
                      ? "Stock Exchange Packs (BODIVA, JSE, NGX, BVM, BVC) belong to the standalone IPO Advisory module."
                      : "Os pacotes para Bolsas de Valores (BODIVA, JSE, NGX, BVM, BVC, EGX, CSE) pertencem ao módulo autónomo IPO Advisory."}
                  </p>
                  <p className="mt-0.5 text-amber-800">
                    {locale === "en"
                      ? "You can still generate International Equity Valuation Reports above with your active plan."
                      : "Pode continuar a gerar acima os Relatórios de Valuation Geral / Internacional incluídos no seu plano."}
                  </p>
                </div>
              </div>
              <Link href="/planos">
                <Button size="sm" variant="secondary">
                  {locale === "en" ? "Unlock IPO Advisory" : "Activar em /planos"}
                </Button>
              </Link>
            </div>
          ) : (
            <div className="space-y-3">
              <div className="flex flex-wrap items-end justify-between gap-3">
                <div className="flex flex-col gap-1">
                  <label className="text-[11px] font-semibold uppercase tracking-wide text-slate-600">
                    {locale === "en" ? "Target Stock Exchange" : "Bolsa de Valores Alvo"}
                  </label>
                  <select
                    value={selectedExchange}
                    onChange={(e) => setSelectedExchange(e.target.value)}
                    className="h-9 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-[#0B2265]"
                  >
                    <option value="BODIVA">BODIVA — Angola (AOA · CMC)</option>
                    <option value="JSE">JSE — África do Sul (ZAR · King IV)</option>
                    <option value="NGX">NGX — Nigéria (NGN · SEC Nigeria)</option>
                    <option value="BVM">BVM — Moçambique (MZN · CMVM/BM)</option>
                    <option value="BVC">BVC — Cabo Verde (CVE · AGMVM)</option>
                    <option value="EGX">EGX — Egipto (EGP · FRA)</option>
                    <option value="CSE">Casablanca CSE — Marrocos (MAD · AMMC)</option>
                  </select>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    onClick={() => void handleDownloadProjectIpo("ipo_excel_model", "xlsx")}
                    loading={ipoDownloading === "ipo_excel_model:xlsx"}
                  >
                    <FileSpreadsheet className="h-4 w-4" /> Excel 9 Abas IPO
                  </Button>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => void handleDownloadProjectIpo("investor_deck", "pptx")}
                    loading={ipoDownloading === "investor_deck:pptx"}
                  >
                    <Presentation className="h-4 w-4" /> Roadshow Deck (.pptx)
                  </Button>
                  <Link href="/ipo">
                    <Button size="sm" variant="outline">
                      <Landmark className="h-4 w-4" /> Abrir Workspace /ipo
                    </Button>
                  </Link>
                </div>
              </div>

              <div className="grid gap-2 md:grid-cols-2 lg:grid-cols-3">
                {(
                  [
                    ["valuation_10ch", `Valuation ${selectedExchange} (10 Capítulos)`],
                    ["ipo_prospectus", `Prospecto Preliminar ${selectedExchange} (14 Capítulos)`],
                    ["due_diligence_pack", `Due Diligence 5 Frentes (${selectedExchange})`],
                    ["governance_esg_pack", `ESG & Governação (${selectedExchange})`],
                    ["legal_audit_growth_pack", "Pareceres, Auditor & Pós-IPO"],
                  ] as const
                ).map(([docType, label]) => (
                  <div
                    key={docType}
                    className="flex items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2.5"
                  >
                    <span className="truncate text-xs font-semibold text-slate-800">{label}</span>
                    <div className="flex shrink-0 gap-1">
                      <Button
                        size="sm"
                        variant="outline"
                        loading={ipoDownloading === `${docType}:pdf`}
                        onClick={() => void handleDownloadProjectIpo(docType, "pdf")}
                      >
                        PDF
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        loading={ipoDownloading === `${docType}:docx`}
                        onClick={() => void handleDownloadProjectIpo(docType, "docx")}
                      >
                        Word
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </Card>
      ) : null}

      <div className="grid gap-4 xl:grid-cols-12">
        <Card variant="panel" className="xl:col-span-7">
          <CardHeader
            eyebrow={
              activeSection === "valuation"
                ? locale === "en"
                  ? "Valuation & Investment Memos"
                  : "Valuation & Memorandos"
                : t("projectTabs.reports")
            }
            title={
              activeSection === "valuation"
                ? locale === "en"
                  ? "Generated Valuation Reports"
                  : "Relatórios de Valuation Gerados"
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
                    ? locale === "en"
                      ? "Generate Valuation Report"
                      : "Gerar Relatório de Valuation"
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
                            ? ` · ${(
                                templateOptions.find((o) => o.id === report.metadata?.template_style)
                                  ?.[locale === "en" ? "label_en" : "label_pt"] ??
                                report.metadata.template_label ??
                                report.metadata.template_style
                              )}`
                            : ""}{" "}
                          · {formatDateTime(report.created_at, intlLocale)}
                        </p>
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant={report.status === "ready" ? "success" : "default"}>
                        {report.status}
                      </Badge>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => void handleDownload(report.id, "pdf")}
                        title={`${t("common.download")} PDF`}
                      >
                        <Download className="h-4 w-4" />
                        <span className="ml-1 text-[11px] font-semibold">PDF</span>
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => void handleDownload(report.id, "teaser_pdf")}
                        title={locale === "en" ? "2-Page Executive Summary PDF" : "Resumo Executivo (2 Páginas PDF)"}
                      >
                        <FileText className="h-4 w-4 text-emerald-700" />
                        <span className="ml-1 text-[11px] font-semibold text-emerald-800">
                          {locale === "en" ? "2 Pages" : "2 Págs"}
                        </span>
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => void handleDownload(report.id, "docx")}
                        title={`${t("common.download")} Word (.docx)`}
                      >
                        <FileText className="h-4 w-4 text-sky-700" />
                        <span className="ml-1 text-[11px] font-semibold text-sky-800">Word</span>
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => void handleDownload(report.id, "pptx")}
                        title={
                          report.report_type === "academic"
                            ? locale === "en"
                              ? "University Lecture Slides (.pptx)"
                              : "Slides Didácticos de Aula (.pptx)"
                            : locale === "en"
                              ? "Investor Pitch Deck (.pptx)"
                              : "PowerPoint Investidores (.pptx)"
                        }
                      >
                        <Presentation className="h-4 w-4 text-orange-600" />
                        <span className="ml-1 text-[11px] font-semibold text-orange-700">
                          {report.report_type === "academic"
                            ? locale === "en"
                              ? "Lecture"
                              : "Slides Aula"
                            : "PPTX"}
                        </span>
                      </Button>
                      {(report.report_type === "bda" || report.report_type === "academic") && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => void handleDownload(report.id, "xlsx")}
                          title={
                            report.report_type === "academic"
                              ? locale === "en"
                                ? "Download Teaching Spreadsheet (.xlsx with live Excel formulas)"
                                : "Descarregar Caderno Excel Didáctico (.xlsx com fórmulas vivas)"
                              : locale === "en"
                                ? "Download Official BDA Excel (.xlsx)"
                                : "Descarregar Formulário Excel BDA (.xlsx)"
                          }
                        >
                          <FileSpreadsheet className="h-4 w-4 text-amber-600" />
                          <span className="ml-1 text-[11px] font-semibold text-amber-700">
                            {report.report_type === "academic"
                              ? locale === "en"
                                ? "Teaching .xlsx"
                                : "Excel Aula"
                              : "Excel BDA"}
                          </span>
                        </Button>
                      )}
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
                {locale === "en" ? "Missing prerequisites:" : "Pré-requisitos em falta:"}
              </p>
              {generateError}
            </div>
          )}

          <div className="space-y-2 sm:col-span-2">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold text-zinc-700">
                {locale === "en" ? "Visual Template Style" : "Modelo Visual do Relatório"}
              </label>
              <span className="text-[11px] text-zinc-500">
                {locale === "en"
                  ? "Applies to PDF cover, layout, charts & Word export"
                  : "Aplica-se à capa, arranjo, tabelas, gráficos e Word (.docx)"}
              </span>
            </div>
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {templateOptions.map((tpl) => {
                const active = templateStyle === tpl.id;
                const label = locale === "en" ? tpl.label_en : tpl.label_pt;
                const desc = locale === "en" ? tpl.description_en : tpl.description_pt;
                return (
                  <button
                    key={tpl.id}
                    type="button"
                    onClick={() => setTemplateStyle(tpl.id)}
                    className={`flex items-start gap-2.5 rounded-xl border p-2.5 text-left transition ${
                      active
                        ? "border-teal-700 bg-teal-50/70 ring-1 ring-teal-700"
                        : "border-zinc-200 bg-white hover:border-zinc-300 hover:bg-zinc-50"
                    }`}
                  >
                    <TemplateMiniCover colors={tpl.colors} />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-1.5">
                        <span className="truncate text-xs font-semibold text-zinc-900">
                          {label}
                        </span>
                      </div>
                      <p className="mt-0.5 line-clamp-2 text-[10px] leading-snug text-zinc-500">
                        {desc}
                      </p>
                      <div className="mt-1.5 flex items-center gap-1">
                        <span
                          className="h-2 w-2 rounded-full border border-black/10"
                          style={{ backgroundColor: tpl.colors.primary }}
                        />
                        <span
                          className="h-2 w-2 rounded-full border border-black/10"
                          style={{ backgroundColor: tpl.colors.secondary }}
                        />
                        <span
                          className="h-2 w-2 rounded-full border border-black/10"
                          style={{ backgroundColor: tpl.colors.accent }}
                        />
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="rounded-lg border border-teal-100 bg-teal-50/70 p-3 text-xs text-teal-900 sm:col-span-2">
            <p className="font-semibold text-teal-950 mb-1">
              {locale === "en" ? "Requirements for this format:" : "Requisitos para este relatório:"}
            </p>
            {reportType === "international" && (
              <p className="leading-relaxed">
                {locale === "en"
                  ? "Viabiliza+Africa Universal Investment Feasibility Framework (VUIFF v1.0 — 22 Chapters, Score 0–100, IFC/BM/AfDB/UNIDO/ADB). Requires: Cost items (Ingestion), Indicators & Monte Carlo (Analysis), and Traceable Budget."
                  : "Modelo Universal Viabiliza+Africa (VUIFF v1.0 — 22 Capítulos, Score 0–100, IFC/BM/AfDB/UNIDO/ADB). Requer: Itens de custo (tab Ingestão), Indicadores & Monte Carlo (tab Análise) e Orçamento rastreável com QR Code."}
              </p>
            )}
            {reportType === "academic" && (
              <p className="leading-relaxed">
                {locale === "en"
                  ? "Requires: Cost items (Ingestion tab) and Financial indicators calculated (Analysis tab). Generates Didactic PDF, editable Word (.docx) with worked formulas, and 12-slide Lecture Deck (.pptx)."
                  : "Requer: Itens de custo (tab Ingestão) e Indicadores financeiros calculados (tab Análise). Gera PDF Didáctico, Word (.docx) com memória de cálculo passo-a-passo e Slides de Aula (.pptx)."}
              </p>
            )}
            {reportType === "bfa" && (
              <p className="leading-relaxed">
                {locale === "en"
                  ? "Requires: Company NIF and legal representative ID (Project settings), Currency in AOA, Financial indicators calculated, and an Approved Budget."
                  : "Requer: NIF e Nome da empresa, BI do representante legal (Definições do projecto), Moeda em Kwanza (AOA), Indicadores calculados e Orçamento aprovado."}
              </p>
            )}
            {reportType === "bda" && (
              <p className="leading-relaxed">
                {locale === "en"
                  ? "Requires: Currency in USD (Business Plan) or AOA (BDA Loan), Investment amount, Project horizon (min. 1 year), and Cost items (includes official EVTEF PDF, Word & BDA Excel Form)."
                  : "Requer: Moeda em USD (Plano de Negócios) ou AOA (Financiamento BDA), Montante de investimento, Horizonte (mín. 1 ano) e Itens de custo (inclui EVTEF PDF oficial, Word e Formulário Excel BDA)."}
              </p>
            )}
            {INSTITUTIONAL_META[reportType] ? (
              <div className="space-y-1 leading-relaxed">
                <p>
                  <strong>{locale === "en" ? "Focus:" : "Foco Institucional:"}</strong>{" "}
                  {locale === "en"
                    ? INSTITUTIONAL_META[reportType]!.focus_en
                    : INSTITUTIONAL_META[reportType]!.focus_pt}
                </p>
                <p>
                  <strong>{locale === "en" ? "Profile:" : "Perfil:"}</strong>{" "}
                  {locale === "en" ? "Risk" : "Risco"}:{" "}
                  <b>
                    {locale === "en"
                      ? INSTITUTIONAL_META[reportType]!.risk_en
                      : INSTITUTIONAL_META[reportType]!.risk}
                  </b>{" "}
                  · ESG:{" "}
                  <b>
                    {locale === "en"
                      ? INSTITUTIONAL_META[reportType]!.esg_en
                      : INSTITUTIONAL_META[reportType]!.esg}
                  </b>{" "}
                  · Stakeholder:{" "}
                  <b>
                    {locale === "en"
                      ? INSTITUTIONAL_META[reportType]!.stakeholder_en
                      : INSTITUTIONAL_META[reportType]!.stakeholder}
                  </b>{" "}
                  ·{" "}
                  {locale === "en" ? "Best for:" : "Melhor Uso:"}{" "}
                  <b>
                    {locale === "en"
                      ? INSTITUTIONAL_META[reportType]!.use_en
                      : INSTITUTIONAL_META[reportType]!.use_pt}
                  </b>
                </p>
                <p className="text-[11px] text-teal-800">
                  {locale === "en"
                    ? "Requires: Cost items (Ingestion) and Financial indicators (Analysis). Exports PDF, editable Word (.docx) & 12-slide Deck (.pptx)."
                    : "Requer: Itens de custo (tab Ingestão) e Indicadores financeiros calculados (tab Análise). Gera PDF especializado, Word (.docx) e Slides (.pptx)."}
                </p>
              </div>
            ) : null}
            {reportType === "fada" && (
              <p className="leading-relaxed">
                {locale === "en"
                  ? "Requires: Promoter identification, Currency in AOA, Investment budget, and Agricultural operational data (11 official pages)."
                  : "Requer: Identificação da entidade promotora, Moeda em Kwanza (AOA), Montante de investimento e Dados do processo produtivo agrário (11 páginas oficiais)."}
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
            label={locale === "en" ? "Bankable Deliverable Format" : "Finalidade Bancável (Manual)"}
            value={deliverableFormat}
            onChange={(e) =>
              setDeliverableFormat(
                e.target.value as import("@/lib/types/project").DeliverableFormatOption["id"],
              )
            }
          >
            {deliverableOptions.map((item) => (
              <option key={item.id} value={item.id}>
                {locale === "en" ? item.label_en : item.label_pt} —{" "}
                {locale === "en" ? (item.audience_en ?? item.audience_pt) : item.audience_pt}
              </option>
            ))}
          </Select>
          <Select
            label={t("common.language")}
            value={language}
            onChange={(e) => setLanguage(e.target.value as "pt" | "en")}
          >
            <option value="pt">{t("reports.languages.pt")}</option>
            <option value="en">{t("reports.languages.en")}</option>
          </Select>
          <Select
            label={t("common.currency")}
            value={reportCurrency}
            onChange={(e) => setReportCurrency(e.target.value)}
          >
            <option value="USD">USD</option>
            <option value="EUR">EUR</option>
            <option value="AOA">AOA</option>
            <option value="ZAR">ZAR (South Africa)</option>
            <option value="NGN">NGN (Nigeria)</option>
            <option value="KES">KES (Kenya)</option>
            <option value="GHS">GHS (Ghana)</option>
            <option value="MZN">MZN (Mozambique)</option>
            <option value="XOF">XOF (BCEAO)</option>
            <option value="XAF">XAF (BEAC)</option>
            {project.currency &&
            !["USD", "EUR", "AOA", "ZAR", "NGN", "KES", "GHS", "MZN", "XOF", "XAF"].includes(
              project.currency,
            ) ? (
              <option value={project.currency}>{project.currency}</option>
            ) : null}
          </Select>
          {reportType === "academic" && (
            <label className="flex items-start gap-2.5 rounded-lg border border-indigo-200 bg-indigo-50/70 p-3 text-xs text-indigo-950 sm:col-span-2 cursor-pointer">
              <input
                type="checkbox"
                checked={includeTeacherGuide}
                onChange={(e) => setIncludeTeacherGuide(e.target.checked)}
                className="mt-0.5 h-4 w-4 rounded border-indigo-400 text-indigo-700 focus:ring-indigo-600"
              />
              <span>
                <span className="block font-semibold">
                  {locale === "en"
                    ? "Include Teacher Solution Key & Pedagogical Notes"
                    : "Incluir Gabarito & Guia Pedagógico do Docente (Módulo Docente)"}
                </span>
                <span className="mt-0.5 block text-[11px] text-indigo-800">
                  {locale === "en"
                    ? "When unchecked, generates the Student Case Study Edition (PDF, Word & Lecture Slides) without revealing exam solutions."
                    : "Desmarque para distribuir a Edição do Estudante (PDF, Word e Slides de Aula) sem revelar as respostas comentadas das 6 questões."}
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
    </div>
  );
}
