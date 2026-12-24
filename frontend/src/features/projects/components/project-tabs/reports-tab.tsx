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

import { ReportBrandingModal } from "./report-branding-modal";
import { ReportGenerateModal } from "./report-generate-modal";
import {
  INSTITUTIONAL_TYPES,
  reportTypeAllowed,
  suggestSignatoryOrder,
} from "./report-institutional-meta";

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

      <ReportGenerateModal
        open={generateModal}
        onClose={() => {
          setGenerateModal(false);
          setGenerateError(null);
        }}
        onGenerate={() => void handleGenerate()}
        generating={generating}
        generateError={generateError}
        setGenerateError={setGenerateError}
        prereqCheck={prereqCheck}
        project={project}
        branding={branding}
        setBranding={setBranding}
        coverModels={coverModels}
        coverStyle={coverStyle}
        setCoverStyle={setCoverStyle}
        hasPremiumCoverAccess={hasPremiumCoverAccess}
        templateStyle={templateStyle}
        templateOptions={templateOptions}
        setTemplateStyle={setTemplateStyle}
        onOpenBrandingModal={() => {
          setGenerateModal(false);
          setBrandingModal(true);
        }}
        reportType={reportType}
        setReportType={setReportType}
        reportTypes={reportTypes}
        deliverableFormat={deliverableFormat}
        setDeliverableFormat={setDeliverableFormat}
        deliverableOptions={deliverableOptions}
        language={language}
        setLanguage={setLanguage}
        officialCountryLang={officialCountryLang}
        reportCurrency={reportCurrency}
        setReportCurrency={setReportCurrency}
        includeTeacherGuide={includeTeacherGuide}
        setIncludeTeacherGuide={setIncludeTeacherGuide}
      />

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

      <ReportBrandingModal
        open={brandingModal}
        onClose={() => setBrandingModal(false)}
        onSave={() => void handleSaveBranding()}
        saving={savingBranding}
        project={project}
        branding={branding}
        setBranding={setBranding}
        coverModels={coverModels}
        coverStyle={coverStyle}
        setCoverStyle={setCoverStyle}
        dividerPresets={dividerPresets}
        hasPremiumCoverAccess={hasPremiumCoverAccess}
        onBrandingImagePick={(field, file, maxW, isLogo) => void handleBrandingImagePick(field, file, maxW, isLogo)}
      />
    </div>
  );
}
