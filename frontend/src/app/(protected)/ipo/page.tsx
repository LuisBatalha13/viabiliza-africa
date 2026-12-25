"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Archive,
  Calculator,
  CandlestickChart,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  FileText,
  GraduationCap,
  Landmark,
  Lock,
  Plus,
  Presentation,
  RefreshCw,
  ShieldCheck,
  Trash2,
  TrendingUp,
  Upload,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { ipoApi } from "@/lib/api/ipo-api";
import { marketsApi } from "@/lib/api/markets-api";
import type {
  FxRatesSnapshot,
  IpoCatalogResponse,
  IpoChecklistItem,
  IpoDataroomFileItem,
  IpoHistoricalYear,
  IpoMandate,
} from "@/lib/types/ipo";
import type { MarketCompany, SovereignYieldItem } from "@/lib/types/markets";
import { toast } from "sonner";

function fmtMoney(v: number | undefined, ccy: string, intlLocale: string): string {
  const n = Number(v ?? 0);
  if (Math.abs(n) >= 1_000_000_000) {
    return `${(n / 1_000_000_000).toLocaleString(intlLocale, { maximumFractionDigits: 2 })} B ${ccy}`;
  }
  if (Math.abs(n) >= 1_000_000) {
    return `${(n / 1_000_000).toLocaleString(intlLocale, { maximumFractionDigits: 2 })} M ${ccy}`;
  }
  return `${n.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} ${ccy}`;
}

function formatFootballMethod(method: string, locale: string): string {
  if (locale === "pt") return method;
  if (method.startsWith("DCF")) {
    return locale === "fr"
      ? "DCF (Croissance Gordon & Multiple de Sortie)"
      : "DCF (Gordon Growth & Exit Multiple)";
  }
  if (method.startsWith("Múltiplo ")) {
    return method.replace("Múltiplo ", locale === "fr" ? "Multiple " : "Multiple ");
  }
  if (method.startsWith("Valor Patrimonial")) {
    return locale === "fr" ? "Actif Net Réévalué (ANR / NAV)" : "Net Asset Value (NAV)";
  }
  if (method.startsWith("Sum-of-the-Parts")) {
    return locale === "fr" ? "Somme des Parties (SOTP)" : "Sum-of-the-Parts (SOTP)";
  }
  return method;
}

export default function IpoModulePage() {
  const { locale, intlLocale } = useI18n();

  const [loading, setLoading] = useState(true);
  const [catalog, setCatalog] = useState<IpoCatalogResponse | null>(null);
  const [mandates, setMandates] = useState<IpoMandate[]>([]);
  const [selectedId, setSelectedId] = useState<string>("");
  const [checklistItems, setChecklistItems] = useState<IpoChecklistItem[]>([]);
  const [tab, setTab] = useState<"overview" | "financials" | "valuation" | "checklist" | "deliverables">("overview");
  const [showCreate, setShowCreate] = useState(false);
  const [saving, setSaving] = useState(false);
  const [downloadingKey, setDownloadingKey] = useState<string | null>(null);
  const [fxSnapshot, setFxSnapshot] = useState<FxRatesSnapshot | null>(null);
  const [syncingFx, setSyncingFx] = useState(false);
  const [dataroomFiles, setDataroomFiles] = useState<IpoDataroomFileItem[]>([]);
  const [uploadingFile, setUploadingFile] = useState(false);
  const [selectedChecklistForUpload, setSelectedChecklistForUpload] = useState("");
  const [importingHist, setImportingHist] = useState(false);
  const [showMarketsImport, setShowMarketsImport] = useState(false);
  const [marketCompanies, setMarketCompanies] = useState<MarketCompany[]>([]);
  const [marketYields, setMarketYields] = useState<SovereignYieldItem[]>([]);
  const [pickedTickers, setPickedTickers] = useState<string[]>(["BAIAAAAA", "BFAAAAAA", "SBK.JO"]);
  const [pickedSovereign, setPickedSovereign] = useState("AO-OTNR-5Y");
  const [applyingMarketPeers, setApplyingMarketPeers] = useState(false);
  const histFileRef = useRef<HTMLInputElement | null>(null);
  const drFileRef = useRef<HTMLInputElement | null>(null);

  // Create form
  const [newCompany, setNewCompany] = useState("");
  const [newExchange, setNewExchange] = useState("BODIVA");
  const [newSector, setNewSector] = useState("services");
  const [newIsFintech, setNewIsFintech] = useState(false);
  const [newAuditor, setNewAuditor] = useState("");
  const [newLegal, setNewLegal] = useState("");
  const [newCoordinator, setNewCoordinator] = useState("");

  // Quick calibration inputs on active mandate
  const [existingShares, setExistingShares] = useState("10000000");
  const [freeFloatPct, setFreeFloatPct] = useState("20");
  const [revGrowthPct, setRevGrowthPct] = useState("18");
  const [ebitdaMarginPct, setEbitdaMarginPct] = useState("22");
  const [baseRevenueHint, setBaseRevenueHint] = useState("150000000");
  const [mau, setMau] = useState("120000");
  const [dau, setDau] = useState("41000");
  const [arpu, setArpu] = useState("1500");
  const [cac, setCac] = useState("4800");
  const [churnPct, setChurnPct] = useState("2.4");

  const activeMandate = useMemo(
    () => mandates.find((m) => m.id === selectedId) ?? mandates[0] ?? null,
    [mandates, selectedId],
  );

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [catRes, listRes, fxRes] = await Promise.all([
        ipoApi.getCatalog(),
        ipoApi.listMandates(),
        ipoApi.getFxRates().catch(() => null),
      ]);
      setCatalog(catRes);
      setMandates(listRes.items ?? []);
      if (fxRes) setFxSnapshot(fxRes);
      setChecklistItems(catRes.checklist_template ?? []);
      if (listRes.items?.length) {
        const first = listRes.items[0];
        setSelectedId((prev) => (prev && listRes.items.some((x) => x.id === prev) ? prev : first.id));
      }
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao carregar módulo IPO", "Error loading IPO module", "Erreur lors du chargement du module IPO"),
      );
    } finally {
      setLoading(false);
    }
  }, [locale]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!activeMandate) return;
    const inputs = activeMandate.valuation_inputs || {};
    const offer = (inputs.ipo_offer || {}) as Record<string, unknown>;
    const drv = (inputs.drivers || {}) as Record<string, unknown>;
    const ft = (inputs.fintech || {}) as Record<string, unknown>;
    setExistingShares(String(offer.existing_shares ?? 10000000));
    setFreeFloatPct(String(offer.target_free_float_pct ?? activeMandate.last_valuation_result?.exchange?.free_float_min_pct ?? 20));
    setRevGrowthPct(String(drv.revenue_growth_pct ?? 18));
    setEbitdaMarginPct(String(drv.ebitda_margin_pct ?? 22));
    setBaseRevenueHint(String(drv.base_revenue ?? 150000000));
    setMau(String(ft.mau ?? 120000));
    setDau(String(ft.dau ?? 41000));
    setArpu(String(ft.arpu_monthly ?? 1500));
    setCac(String(ft.cac ?? 4800));
    setChurnPct(String(ft.churn_rate_monthly_pct ?? 2.4));

    if (catalog?.has_access) {
      void ipoApi
        .getMandate(activeMandate.id)
        .then((res) => setChecklistItems(res.checklist_items ?? []))
        .catch(() => {});
      void ipoApi
        .listDataroomFiles(activeMandate.id)
        .then((res) => setDataroomFiles(res.items ?? []))
        .catch(() => setDataroomFiles([]));
    }
  }, [activeMandate, catalog?.has_access]);

  async function handleCreateMandate() {
    if (!newCompany.trim()) {
      toast.error(tri(locale, "Indique o nome da empresa", "Enter the company name", "Indiquez le nom de l'entreprise"));
      return;
    }
    const ex = catalog?.exchanges.find((e) => e.code === newExchange) ?? catalog?.selected_exchange;
    setSaving(true);
    try {
      const created = await ipoApi.createMandate({
        company_name: newCompany.trim(),
        exchange_code: newExchange,
        country: ex?.country ?? "AO",
        currency: ex?.currency ?? "AOA",
        sector: newSector,
        is_fintech: newIsFintech,
        auditor_name: newAuditor.trim() || undefined,
        legal_advisor: newLegal.trim() || undefined,
        lead_coordinator: newCoordinator.trim() || undefined,
      });
      toast.success(tri(locale, "Mandato IPO criado e calculado", "IPO mandate created", "Mandat IPO créé et calculé"));
      setShowCreate(false);
      setNewCompany("");
      setMandates((prev) => [created, ...prev]);
      setSelectedId(created.id);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao criar mandato", "Error creating mandate", "Erreur lors de la création du mandat"));
    } finally {
      setSaving(false);
    }
  }

  async function handleSaveAndRecalculate() {
    if (!activeMandate) return;
    setSaving(true);
    try {
      const updated = await ipoApi.updateMandate(activeMandate.id, {
        valuation_inputs: {
          drivers: {
            base_revenue: parseFloat(baseRevenueHint) || 150000000,
            revenue_growth_pct: parseFloat(revGrowthPct) || 18,
            ebitda_margin_pct: parseFloat(ebitdaMarginPct) || 22,
          },
          ipo_offer: {
            existing_shares: parseInt(existingShares, 10) || 10000000,
            target_free_float_pct: parseFloat(freeFloatPct) || 20,
          },
          fintech: {
            mau: parseInt(mau, 10) || 120000,
            dau: parseInt(dau, 10) || 41000,
            arpu_monthly: parseFloat(arpu) || 1500,
            cac: parseFloat(cac) || 4800,
            churn_rate_monthly_pct: parseFloat(churnPct) || 2.4,
          },
        },
      });
      setMandates((prev) => prev.map((m) => (m.id === updated.id ? updated : m)));
      toast.success(tri(locale, "Valuation IPO recalculado com sucesso", "Valuation recalculated", "Valorisation IPO recalculée avec succès"));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao recalcular", "Error recalculating", "Erreur lors du recalcul"));
    } finally {
      setSaving(false);
    }
  }

  async function handleUpdateHistYear(idx: number, field: keyof IpoHistoricalYear, value: number) {
    if (!activeMandate) return;
    const nextYears = activeMandate.historical_financials.map((yr, i) =>
      i === idx ? { ...yr, [field]: value } : yr,
    );
    setSaving(true);
    try {
      const updated = await ipoApi.updateMandate(activeMandate.id, {
        historical_financials: nextYears,
      });
      setMandates((prev) => prev.map((m) => (m.id === updated.id ? updated : m)));
      toast.success(tri(locale, "Exercício histórico actualizado", "Historical financials updated", "Exercice historique mis à jour"));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao actualizar histórico", "Error updating financials", "Erreur lors de la mise à jour de l'historique"));
    } finally {
      setSaving(false);
    }
  }

  async function handleChecklistCycle(code: string) {
    if (!activeMandate) return;
    const cur = activeMandate.readiness_checklist?.[code] || "pending";
    const next = cur === "pending" ? "in_progress" : cur === "in_progress" ? "done" : "pending";
    try {
      const updated = await ipoApi.updateMandate(activeMandate.id, {
        readiness_checklist: { [code]: next },
      });
      setMandates((prev) => prev.map((m) => (m.id === updated.id ? updated : m)));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao actualizar checklist", "Error updating checklist", "Erreur lors de la mise à jour de la checklist"));
    }
  }

  async function handleOpenMarketsModal() {
    setShowMarketsImport(true);
    try {
      const ov = await marketsApi.getOverview({ currency: ccy });
      setMarketCompanies(ov.companies ?? []);
      setMarketYields(ov.sovereign_yields ?? []);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao carregar ViabilizA+ Markets", "Error loading ViabilizA+ Markets", "Erreur lors du chargement de ViabilizA+ Markets"));
    }
  }

  async function handleApplyMarketPeers() {
    if (!activeMandate || pickedTickers.length === 0) return;
    setApplyingMarketPeers(true);
    try {
      const res = await marketsApi.applyPeersToIpoMandate(activeMandate.id, {
        tickers: pickedTickers,
        sovereign_instrument_code: pickedSovereign || undefined,
        apply_sector_beta: true,
      });
      setMandates((prev) => prev.map((m) => (m.id === res.mandate.id ? res.mandate : m)));
      toast.success(
        tri(
          locale,
          `${res.imported_peers_count} pares reais de ViabilizA+ Markets aplicados ao Valuation`,
          `${res.imported_peers_count} real peers from ViabilizA+ Markets applied to Valuation`,
          `${res.imported_peers_count} pairs réels de ViabilizA+ Markets appliqués à la Valorisation`,
        ),
      );
      setShowMarketsImport(false);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao importar pares de mercado", "Error importing market peers", "Erreur lors de l'importation des pairs"));
    } finally {
      setApplyingMarketPeers(false);
    }
  }

  function triggerBlobDownload(blob: Blob, filename: string) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  async function handleDownload(docType: string, fmt: "pdf" | "docx" | "xlsx" | "pptx") {
    if (!activeMandate) return;
    const key = `${docType}:${fmt}`;
    setDownloadingKey(key);
    try {
      const { blob, filename } = await ipoApi.downloadDeliverable(
        activeMandate.id,
        docType,
        fmt,
        locale,
      );
      triggerBlobDownload(blob, filename);
      toast.success(tri(locale, `${filename} transferido`, `${filename} downloaded`, `${filename} téléchargé`));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro no download", "Download error", "Erreur lors du téléchargement"));
    } finally {
      setDownloadingKey(null);
    }
  }

  async function handleRefreshFx() {
    setSyncingFx(true);
    try {
      const snap = await ipoApi.refreshFxRates();
      setFxSnapshot(snap);
      toast.success(tri(locale, `Câmbio ao vivo sincronizado (${snap.source})`, `Live FX synced (${snap.source})`, `Taux de change synchronisés (${snap.source})`));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Falha ao sincronizar câmbio", "Failed to sync FX", "Échec de la synchronisation des taux"));
    } finally {
      setSyncingFx(false);
    }
  }

  async function handleDownloadHistoricalTemplate() {
    try {
      const { blob, filename } = await ipoApi.downloadHistoricalTemplate(activeMandate?.currency || "AOA");
      triggerBlobDownload(blob, filename);
      toast.success(tri(locale, "Template Excel 3–5 anos transferido", "3–5 year Excel template downloaded", "Modèle Excel 3–5 ans téléchargé"));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro no download do template", "Error downloading template", "Erreur lors du téléchargement du modèle"));
    }
  }

  async function handleImportHistoricalFile(file: File | undefined) {
    if (!file || !activeMandate) return;
    setImportingHist(true);
    try {
      const res = await ipoApi.importHistoricalFinancials(activeMandate.id, file);
      setMandates((prev) => prev.map((m) => (m.id === res.mandate.id ? res.mandate : m)));
      toast.success(
        tri(
          locale,
          `${res.years_count} exercícios importados (${res.imported_years.join(", ")}) e Valuation recalculado!`,
          `${res.years_count} fiscal years imported (${res.imported_years.join(", ")}) and Valuation recalculated!`,
          `${res.years_count} exercices importés (${res.imported_years.join(", ")}) et valorisation recalculée !`,
        ),
      );
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao importar histórico", "Error importing financials", "Erreur lors de l'importation de l'historique"));
    } finally {
      setImportingHist(false);
      if (histFileRef.current) histFileRef.current.value = "";
    }
  }

  async function handleUploadDataroom(file: File | undefined) {
    if (!file || !activeMandate) return;
    setUploadingFile(true);
    try {
      const res = await ipoApi.uploadDataroomFile(
        activeMandate.id,
        file,
        selectedChecklistForUpload || undefined,
      );
      setDataroomFiles((prev) => [res.file, ...prev]);
      setMandates((prev) => prev.map((m) => (m.id === res.mandate.id ? res.mandate : m)));
      toast.success(
        tri(
          locale,
          `"${res.file.filename}" carregado no Data Room (SHA-256)`,
          `"${res.file.filename}" uploaded to Data Room (SHA-256)`,
          `"${res.file.filename}" chargé dans la Data Room (SHA-256)`,
        ),
      );
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro no upload para o Data Room", "Data Room upload error", "Erreur d'envoi vers la Data Room"));
    } finally {
      setUploadingFile(false);
      if (drFileRef.current) drFileRef.current.value = "";
    }
  }

  async function handleDownloadDrFile(fileId: string) {
    if (!activeMandate) return;
    try {
      const { blob, filename } = await ipoApi.downloadDataroomFile(activeMandate.id, fileId);
      triggerBlobDownload(blob, filename);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao descarregar ficheiro", "Error downloading file", "Erreur lors du téléchargement du fichier"));
    }
  }

  async function handleDeleteDrFile(fileId: string) {
    if (!activeMandate) return;
    try {
      await ipoApi.deleteDataroomFile(activeMandate.id, fileId);
      setDataroomFiles((prev) => prev.filter((f) => f.id !== fileId));
      toast.success(tri(locale, "Ficheiro removido do Data Room", "File removed from Data Room", "Fichier retiré de la Data Room"));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao remover ficheiro", "Error removing file", "Erreur lors de la suppression du fichier"));
    }
  }

  async function handleExportDataroomZip() {
    if (!activeMandate) return;
    setDownloadingKey("dataroom:zip");
    try {
      const { blob, filename } = await ipoApi.exportDataroomZip(activeMandate.id, locale);
      triggerBlobDownload(blob, filename);
      toast.success(tri(locale, `Pacote completo ${filename} transferido`, `Full package ${filename} downloaded`, `Pack complet ${filename} téléchargé`));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao gerar ZIP", "Error generating ZIP", "Erreur lors de la génération du ZIP"));
    } finally {
      setDownloadingKey(null);
    }
  }

  if (loading) return <PageLoader />;

  if (catalog && !catalog.has_access) {
    return (
      <div className="space-y-6">
        <Card variant="panel" className="va-obsidian-hero border-white/[0.11] text-white">
          <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
            <div className="space-y-2">
              <div className="inline-flex items-center gap-2 rounded-full border border-white/[0.12] bg-white/[0.08] px-3 py-1 text-xs font-semibold text-[#D6DDD9]">
                <Lock className="h-3.5 w-3.5" />
                {tri(locale, "Módulo Comercial Autónomo · ECM & Investment Banking", "Standalone Premium Module", "Module Commercial Autonome · ECM & Banque d'Affaires")}
              </div>
              <h1 className="text-2xl font-bold tracking-tight">
                ViabilizA+ IPO & Corporate Valuation
              </h1>
              <p className="max-w-2xl text-sm text-slate-200">
                {tri(
                  locale,
                  "Prepare médias e grandes empresas para admissão em bolsas de valores africanas (BODIVA, JSE, NGX, EGX, Casablanca, BVM, BVC) com avaliação multimetodologia e dossiê completo de IPO.",
                  "Prepare large corporates and high-growth fintechs for African Stock Exchange listings (BODIVA, JSE, NGX, EGX, CSE, BVM, BVC) with Big Four deliverables.",
                  "Préparez moyennes et grandes entreprises à l'introduction sur les bourses africaines (BODIVA, JSE, NGX, EGX, CSE, BVM, BVC) avec valorisation multi-méthodes et dossier complet d'IPO.",
                )}
              </p>
            </div>
            <Link href="/planos">
              <Button variant="secondary" size="lg" className="bg-[#047857] font-semibold text-white hover:bg-[#065f46]">
                {tri(locale, "Activar Módulo IPO Advisory", "Unlock IPO Advisory Module", "Activer le Module IPO Advisory")}
              </Button>
            </Link>
          </div>
        </Card>

        <div className="grid gap-4 md:grid-cols-2">
          <Card variant="panel">
            <CardHeader title={tri(locale, "Bolsas Africanas Integradas", "Supported African Exchanges", "Bourses Africaines Intégrées")} />
            <div className="space-y-2 text-xs text-slate-700">
              {catalog.exchanges.map((ex) => (
                <div key={ex.code} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5">
                  <div>
                    <p className="font-semibold text-slate-900">{tri(locale, ex.name_pt, ex.name_en, ex.name_fr ?? ex.name_en)}</p>
                    <p className="text-[11px] text-slate-500">{ex.regulator} · {ex.accounting_standard}</p>
                  </div>
                  <Badge variant="info">{ex.currency}</Badge>
                </div>
              ))}
            </div>
          </Card>
          <Card variant="panel">
            <CardHeader title={tri(locale, "Pacote Completo de Entregáveis IPO", "Big Four Deliverable Suite", "Suite Complète de Livrables IPO")} />
            <div className="space-y-2 text-xs text-slate-700">
              {catalog.deliverables.map((d) => (
                <div key={d.code} className="flex items-center gap-2 rounded-lg border border-slate-200 p-2.5">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-amber-600" />
                  <span className="font-medium text-slate-900">{tri(locale, d.label_pt, d.label_en, d.label_fr ?? d.label_en)}</span>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    );
  }

  const val = activeMandate?.last_valuation_result;
  const ccy = activeMandate?.currency ?? "AOA";
  const ipo = val?.ipo_offer;
  const wacc = val?.macro_wacc_capm;
  const readiness = val?.readiness;
  const maxFf = Math.max(1, ...(val?.football_field?.map((f) => f.high) ?? [1]));

  return (
    <div className="space-y-5">
      {/* Header & Selector */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white/90 backdrop-blur-xl p-4 shadow-sm">
        <div>
          <div className="flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-[#0B2265]" />
            <h1 className="text-lg font-bold text-slate-900">
              ViabilizA+ IPO & Corporate Valuation
            </h1>
            <Badge variant="info">ECM · Big Four Suite</Badge>
          </div>
          <p className="text-xs text-slate-500">
            BODIVA · JSE · NGX · EGX · Casablanca (CSE) · BVM · Bolsa de Cabo Verde (BVC)
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {fxSnapshot ? (
            <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] text-slate-700">
              <span>
                1 USD = <strong>{(fxSnapshot.rates?.[ccy] ?? 1).toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {ccy}</strong>
              </span>
              <span className="text-slate-400">·</span>
              <span className="text-[10px] text-slate-500">
                {fxSnapshot.source.includes("live") || fxSnapshot.source.includes("open")
                  ? tri(locale, "Câmbio Vivo", "Live FX", "Change Live")
                  : tri(locale, "Ref.", "Ref.", "Réf.")}
              </span>
            </div>
          ) : null}
          <Button
            size="sm"
            variant="outline"
            loading={syncingFx}
            onClick={() => void handleRefreshFx()}
            title={tri(locale, "Sincronizar taxas de câmbio ao vivo", "Sync live FX rates", "Synchroniser les taux de change")}
          >
            <RefreshCw className="h-3.5 w-3.5" /> {tri(locale, "Câmbio", "Sync FX", "Change")}
          </Button>
          <Link href="/academia?chapter=cap4_valuation_ipo">
            <Button
              size="sm"
              variant="outline"
              title={tri(locale, "Abrir capítulo de Valuation & IPO no Manual Academia", "Open Valuation & IPO chapter in Academy Manual", "Ouvrir le chapitre Valorisation & IPO dans le Manuel")}
            >
              <GraduationCap className="h-3.5 w-3.5 text-amber-600" /> {tri(locale, "Manual", "Manual", "Manuel")}
            </Button>
          </Link>
          <Link
            href={
              activeMandate
                ? `/academia?tab=validation-lab&source_type=ipo_mandate&source_id=${activeMandate.id}`
                : "/academia?tab=validation-lab"
            }
          >
            <Button
              size="sm"
              variant="outline"
              title={tri(locale, "Auditar este mandato IPO no ViabilizA+ Validation Lab", "Audit this IPO mandate in ViabilizA+ Validation Lab", "Auditer ce mandat IPO dans ViabilizA+ Validation Lab")}
            >
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" /> Validation Lab
            </Button>
          </Link>
          {mandates.length > 0 ? (
            <select
              value={activeMandate?.id ?? ""}
              onChange={(e) => setSelectedId(e.target.value)}
              className="h-9 rounded-lg border border-slate-300 bg-white px-3 text-xs font-medium text-slate-800"
            >
              {mandates.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.company_name} ({m.exchange_code} · {m.currency})
                </option>
              ))}
            </select>
          ) : null}
          <Button size="sm" onClick={() => setShowCreate((v) => !v)}>
            <Plus className="h-4 w-4" /> {tri(locale, "Novo Mandato IPO", "New IPO Mandate", "Nouveau Mandat IPO")}
          </Button>
        </div>
      </div>

      {/* Create Form */}
      {showCreate ? (
        <Card variant="panel" className="border-[#F5A623]/60 bg-amber-50/20">
          <CardHeader title={tri(locale, "Estruturar Novo Mandato de IPO / Bolsa", "Create IPO Valuation Mandate", "Structurer un Nouveau Mandat IPO")} />
          <div className="grid gap-3 md:grid-cols-3">
            <Input
              label={tri(locale, "Empresa Emissora", "Issuer Company Name", "Société Émettrice")}
              value={newCompany}
              onChange={(e) => setNewCompany(e.target.value)}
              placeholder={tri(locale, "Ex.: Banco Atlântico / PayFast África SA", "E.g. Banco Atlântico / PayFast Africa SA", "Ex. : Banco Atlântico / PayFast Africa SA")}
            />
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-700">
                {tri(locale, "Bolsa de Valores Alvo", "Target African Exchange", "Bourse Cible")}
              </label>
              <select
                value={newExchange}
                onChange={(e) => setNewExchange(e.target.value)}
                className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-xs"
              >
                {catalog?.exchanges.map((ex) => (
                  <option key={ex.code} value={ex.code}>
                    {tri(locale, ex.name_pt, ex.name_en, ex.name_fr ?? ex.name_en)} ({ex.currency})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-700">{tri(locale, "Sector", "Sector", "Secteur")}</label>
              <select
                value={newSector}
                onChange={(e) => setNewSector(e.target.value)}
                className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-xs"
              >
                <option value="services">{tri(locale, "Serviços / Corporativo", "Services / Corporate", "Services / Corporate")}</option>
                <option value="technology">{tri(locale, "Tecnologia / Fintech", "Technology / Fintech", "Technologie / Fintech")}</option>
                <option value="manufacturing">{tri(locale, "Indústria Transformadora", "Manufacturing", "Industrie Manufacturière")}</option>
                <option value="energy">{tri(locale, "Energia & Utilities", "Energy & Utilities", "Énergie & Services Publics")}</option>
                <option value="mining">{tri(locale, "Mineração", "Mining", "Mines")}</option>
                <option value="agroindustry">{tri(locale, "Agroindústria", "Agro-industry", "Agro-industrie")}</option>
                <option value="transport">{tri(locale, "Logística & Transportes", "Logistics & Transport", "Logistique & Transports")}</option>
                <option value="retail">{tri(locale, "Retalho & Distribuição", "Retail & Distribution", "Commerce & Distribution")}</option>
              </select>
            </div>
            <Input
              label={tri(locale, "Auditor Externo", "External Auditor", "Auditeur Externe")}
              value={newAuditor}
              onChange={(e) => setNewAuditor(e.target.value)}
              placeholder="PwC / Deloitte / EY / KPMG"
            />
            <Input
              label={tri(locale, "Consultor Jurídico", "Legal Advisor", "Conseil Juridique")}
              value={newLegal}
              onChange={(e) => setNewLegal(e.target.value)}
              placeholder={tri(locale, "Sociedade de Advogados", "Law Firm", "Cabinet d'Avocats")}
            />
            <Input
              label={tri(locale, "Coordenador da Oferta", "Lead Coordinator", "Coordinateur Global")}
              value={newCoordinator}
              onChange={(e) => setNewCoordinator(e.target.value)}
              placeholder={tri(locale, "Banco de Investimento / Corretora", "Investment Bank / Broker", "Banque d'Affaires / Courtier")}
            />
          </div>
          <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
            <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-800">
              <input
                type="checkbox"
                checked={newIsFintech}
                onChange={(e) => setNewIsFintech(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300"
              />
              {tri(
                locale,
                "Activar Métricas Fintech / Digital (MAU, DAU, ARPU, LTV/CAC, Churn)",
                "Enable Fintech Unit Economics (MAU, DAU, ARPU, LTV/CAC, Churn)",
                "Activer les Indicateurs Fintech (MAU, DAU, ARPU, LTV/CAC, Churn)",
              )}
            </label>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" onClick={() => setShowCreate(false)}>
                {tri(locale, "Cancelar", "Cancel", "Annuler")}
              </Button>
              <Button size="sm" loading={saving} onClick={() => void handleCreateMandate()}>
                {tri(locale, "Criar & Calcular Valuation IPO", "Create & Calculate IPO Valuation", "Créer & Calculer la Valorisation IPO")}
              </Button>
            </div>
          </div>
        </Card>
      ) : null}

      {!activeMandate ? (
        <Card variant="panel" className="py-10 text-center">
          <Landmark className="mx-auto h-10 w-10 text-[#0B2265]/40" />
          <p className="mt-3 text-sm font-semibold text-slate-800">
            {tri(locale, "Nenhum mandato de IPO criado ainda", "No IPO mandate created yet", "Aucun mandat IPO créé pour le moment")}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {tri(
              locale,
              'Clique em "Novo Mandato IPO" acima para iniciar a avaliação e o pacote de listagem em bolsa.',
              'Click "New IPO Mandate" above to start valuation and exchange listing preparation.',
              'Cliquez sur « Nouveau Mandat IPO » ci-dessus pour démarrer la valorisation et le dossier d\'introduction.',
            )}
          </p>
        </Card>
      ) : (
        <>
          {/* Sub-tabs */}
          <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
            {(
              [
                ["overview", tri(locale, "Resumo & Oferta IPO", "Overview & IPO Offer", "Synthèse & Offre IPO")],
                ["financials", tri(locale, "Histórico 3–5A & Fintech", "3–5Y History & Fintech", "Historique 3–5A & Fintech")],
                ["valuation", tri(locale, "DCF, Múltiplos, NAV & SOTP", "DCF, Multiples, NAV & SOTP", "DCF, Multiples, ANR & SOTP")],
                ["checklist", tri(locale, "Checklist Bolsa & Data Room", "Exchange Checklist & Data Room", "Checklist Bourse & Data Room")],
                ["deliverables", tri(locale, "Pacote Documental Big Four", "Big Four Deliverables", "Livrables Big Four")],
              ] as const
            ).map(([k, label]) => (
              <button
                key={k}
                type="button"
                onClick={() => setTab(k)}
                className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                  tab === k
                    ? "bg-[#111312] text-white shadow-sm"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {tab === "overview" && val ? (
            <div className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
                <div className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Valuation Pré-Money", "Pre-Money Valuation", "Valorisation Pré-Money")}</p>
                  <p className="mt-1 text-lg font-bold text-[#0B2265] tabular-nums">
                    {fmtMoney(ipo?.valuation_pre_money, ccy, intlLocale)}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-500">EV: {fmtMoney(ipo?.enterprise_value_implied, ccy, intlLocale)}</p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Captação Alvo & Pós-Money", "Target Raise & Post-Money", "Levée Cible & Post-Money")}</p>
                  <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">
                    {fmtMoney(ipo?.capital_to_raise, ccy, intlLocale)}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-500">{tri(locale, "Pós", "Post", "Post")}: {fmtMoney(ipo?.valuation_post_money, ccy, intlLocale)}</p>
                </div>
                <div className="rounded-xl border border-amber-300/70 bg-amber-50/40 p-4">
                  <p className="text-[11px] font-semibold uppercase text-amber-900">{tri(locale, "Preço Indicativo / Acção", "Indicative Price / Share", "Prix Indicatif / Action")}</p>
                  <p className="mt-1 text-lg font-bold text-amber-950 tabular-nums">
                    {Number(ipo?.share_price_mid ?? 0).toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {ccy}
                  </p>
                  <p className="mt-1 text-[11px] text-amber-800">
                    {tri(locale, "Faixa", "Range", "Fourchette")}: {ipo?.share_price_low?.toFixed(2)} – {ipo?.share_price_high?.toFixed(2)}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Free Float & WACC", "Free Float & WACC", "Flottant & CMPC")}</p>
                  <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">
                    {ipo?.actual_free_float_pct?.toFixed(1)}% · {wacc?.wacc_pct?.toFixed(2)}%
                  </p>
                  <p className="mt-1 text-[11px] text-slate-500">{tri(locale, "CAPM Ke", "CAPM Ke", "MEDAF Ke")}: {wacc?.cost_of_equity_ke_pct?.toFixed(2)}%</p>
                </div>
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4">
                  <p className="text-[11px] font-semibold uppercase text-emerald-900">{tri(locale, "Prontidão", "Readiness", "Préparation")} {activeMandate.exchange_code}</p>
                  <p className="mt-1 text-lg font-bold text-emerald-900 tabular-nums">
                    {readiness?.score_pct?.toFixed(1)}%
                  </p>
                  <p className="mt-1 text-[11px] text-emerald-800">
                    {readiness?.completed_items}/{readiness?.total_items} {tri(locale, "itens validados", "items validated", "éléments validés")}
                  </p>
                </div>
              </div>

              {/* Football Field Visual */}
              <Card variant="panel">
                <CardHeader
                  title={tri(locale, "Football Field Valuation (Consolidação de Metodologias)", "Football Field Valuation (Methodology Summary)", "Football Field Valuation (Synthèse des Méthodes)")}
                  description={`${tri(locale, val.exchange.name_pt, val.exchange.name_en, val.exchange.name_fr ?? val.exchange.name_en)} · ${val.exchange.regulator}`}
                />
                <div className="space-y-3">
                  {val.football_field.map((ff) => {
                    const leftPct = Math.max(0, Math.min(95, (ff.low / maxFf) * 100));
                    const widthPct = Math.max(4, Math.min(100 - leftPct, ((ff.high - ff.low) / maxFf) * 100));
                    return (
                      <div key={ff.method} className="grid items-center gap-3 md:grid-cols-12">
                        <div className="text-xs font-medium text-slate-800 md:col-span-4">{formatFootballMethod(ff.method, locale)}</div>
                        <div className="relative h-6 rounded-full bg-slate-100 md:col-span-5">
                          <div
                            className="absolute top-1 h-4 rounded-full bg-[#111715]/95 backdrop-blur-2xl"
                            style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                          />
                        </div>
                        <div className="text-right text-[11px] text-slate-600 tabular-nums md:col-span-3">
                          {fmtMoney(ff.low, ccy, intlLocale)} – {fmtMoney(ff.high, ccy, intlLocale)}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </Card>

              {/* Quick Offer Calibration */}
              <Card variant="panel">
                <CardHeader title={tri(locale, "Calibrar Estrutura da Oferta IPO & Drivers Principais", "Calibrate IPO Offer Structure & Core Drivers", "Calibrer la Structure de l'Offre IPO & Leviers Clés")} />
                <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-5">
                  <Input label={`${tri(locale, "Receita Base", "Base Revenue", "Revenu de Base")} (${ccy})`} type="number" value={baseRevenueHint} onChange={(e) => setBaseRevenueHint(e.target.value)} />
                  <Input label={tri(locale, "Cresc. Receita (%/ano)", "Revenue Growth (%/yr)", "Croiss. Revenus (%/an)")} type="number" value={revGrowthPct} onChange={(e) => setRevGrowthPct(e.target.value)} />
                  <Input label={tri(locale, "Margem EBITDA (%)", "EBITDA Margin (%)", "Marge EBITDA (%)")} type="number" value={ebitdaMarginPct} onChange={(e) => setEbitdaMarginPct(e.target.value)} />
                  <Input label={tri(locale, "Nº Acções Existentes", "Existing Shares", "Actions Existantes")} type="number" value={existingShares} onChange={(e) => setExistingShares(e.target.value)} />
                  <Input label={tri(locale, "Free Float Alvo (%)", "Target Free Float (%)", "Flottant Cible (%)")} type="number" value={freeFloatPct} onChange={(e) => setFreeFloatPct(e.target.value)} />
                </div>
                <div className="mt-3 flex justify-end">
                  <Button size="sm" loading={saving} onClick={() => void handleSaveAndRecalculate()}>
                    <Calculator className="h-4 w-4" /> {tri(locale, "Guardar & Recalcular Valuation", "Save & Recalculate Valuation", "Enregistrer & Recalculer")}
                  </Button>
                </div>
              </Card>
            </div>
          ) : null}

          {tab === "financials" && val ? (
            <div className="space-y-4">
              <Card variant="panel">
                <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
                  <CardHeader
                    title={tri(locale, "Demonstrações Financeiras Históricas Auditadas (3–5 Anos)", "Audited Historical Financial Statements (3–5 Years)", "États Financiers Historiques Audités (3–5 Ans)")}
                    description={`${tri(locale, "CAGR Receita", "Revenue CAGR", "TCAC Revenus")}: ${val.historical.historical_revenue_cagr_pct}% · ${tri(locale, "CAGR EBITDA", "EBITDA CAGR", "TCAC EBITDA")}: ${val.historical.historical_ebitda_cagr_pct}%`}
                  />
                  <div className="flex flex-wrap items-center gap-2">
                    <Button size="sm" variant="outline" onClick={() => void handleDownloadHistoricalTemplate()}>
                      <Download className="h-3.5 w-3.5" /> {tri(locale, "Template Excel (3–5A)", "Excel Template (3–5Y)", "Modèle Excel (3–5A)")}
                    </Button>
                    <input
                      ref={histFileRef}
                      type="file"
                      accept=".xlsx,.xls,.csv"
                      className="hidden"
                      onChange={(e) => void handleImportHistoricalFile(e.target.files?.[0])}
                    />
                    <Button
                      size="sm"
                      loading={importingHist}
                      onClick={() => histFileRef.current?.click()}
                    >
                      <Upload className="h-3.5 w-3.5" /> {tri(locale, "Importar Balanço / DRE (.xlsx / .csv)", "Import Balance Sheet / P&L (.xlsx / .csv)", "Importer Bilan / CR (.xlsx / .csv)")}
                    </Button>
                  </div>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead className="bg-[#111312] text-white">
                      <tr>
                        <th className="p-2 text-left">{tri(locale, "Ano", "Year", "Année")}</th>
                        <th className="p-2 text-right">{tri(locale, "Receita", "Revenue", "Revenus")}</th>
                        <th className="p-2 text-right">EBITDA</th>
                        <th className="p-2 text-right">{tri(locale, "Lucro Líquido", "Net Income", "Résultat Net")}</th>
                        <th className="p-2 text-right">{tri(locale, "Activos Totais", "Total Assets", "Actifs Totaux")}</th>
                        <th className="p-2 text-right">{tri(locale, "Capital Próprio", "Equity", "Capitaux Propres")}</th>
                        <th className="p-2 text-right">{tri(locale, "Liquidez Corr.", "Current Ratio", "Liquidité Gén.")}</th>
                        <th className="p-2 text-right">ROE</th>
                      </tr>
                    </thead>
                    <tbody>
                      {activeMandate.historical_financials.map((yr, idx) => (
                        <tr key={yr.year} className="border-b border-slate-200">
                          <td className="p-2 font-semibold">{yr.year}</td>
                          <td className="p-2 text-right">
                            <input
                              type="number"
                              defaultValue={yr.revenue}
                              onBlur={(e) => {
                                const v = parseFloat(e.target.value);
                                if (!Number.isNaN(v) && v !== yr.revenue) void handleUpdateHistYear(idx, "revenue", v);
                              }}
                              className="w-32 rounded border border-slate-200 px-2 py-1 text-right tabular-nums"
                            />
                          </td>
                          <td className="p-2 text-right tabular-nums">{fmtMoney(yr.ebitda, ccy, intlLocale)}</td>
                          <td className="p-2 text-right tabular-nums">{fmtMoney(yr.net_income, ccy, intlLocale)}</td>
                          <td className="p-2 text-right tabular-nums">{fmtMoney(yr.total_assets, ccy, intlLocale)}</td>
                          <td className="p-2 text-right tabular-nums">{fmtMoney(yr.equity, ccy, intlLocale)}</td>
                          <td className="p-2 text-right tabular-nums">{yr.ratios?.current_ratio?.toFixed(2)}x</td>
                          <td className="p-2 text-right tabular-nums">{yr.ratios?.roe_pct?.toFixed(1)}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>

              <Card variant="panel">
                <CardHeader title={tri(locale, "Unit Economics Fintech & Economia Digital (MAU / DAU / LTV / CAC)", "Fintech & Digital Economy Unit Economics (MAU / DAU / LTV / CAC)", "Économie Unitaire Fintech & Numérique (MAU / DAU / LTV / CAC)")} />
                <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-5">
                  <Input label={tri(locale, "MAU (Mensais)", "MAU (Monthly)", "MAU (Mensuels)")} type="number" value={mau} onChange={(e) => setMau(e.target.value)} />
                  <Input label={tri(locale, "DAU (Diários)", "DAU (Daily)", "DAU (Quotidiens)")} type="number" value={dau} onChange={(e) => setDau(e.target.value)} />
                  <Input label={`${tri(locale, "ARPU Mensal", "Monthly ARPU", "ARPU Mensuel")} (${ccy})`} type="number" value={arpu} onChange={(e) => setArpu(e.target.value)} />
                  <Input label={`CAC (${ccy})`} type="number" value={cac} onChange={(e) => setCac(e.target.value)} />
                  <Input label={tri(locale, "Churn Mensal (%)", "Monthly Churn (%)", "Attrition Mensuelle (%)")} type="number" step="0.1" value={churnPct} onChange={(e) => setChurnPct(e.target.value)} />
                </div>
                <div className="mt-4 grid gap-3 sm:grid-cols-4">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <p className="text-slate-500">Stickiness (DAU/MAU)</p>
                    <p className="text-base font-bold text-[#0B2265]">{val.fintech.stickiness_dau_mau_pct}%</p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <p className="text-slate-500">{tri(locale, "LTV Calculado", "Calculated LTV", "LTV Calculée")}</p>
                    <p className="text-base font-bold text-slate-900">{fmtMoney(val.fintech.ltv, ccy, intlLocale)}</p>
                  </div>
                  <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs">
                    <p className="text-emerald-800">{tri(locale, "Rácio LTV / CAC", "LTV / CAC Ratio", "Ratio LTV / CAC")}</p>
                    <p className="text-base font-bold text-emerald-900">{val.fintech.ltv_cac_ratio}x</p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <p className="text-slate-500">CAC Payback</p>
                    <p className="text-base font-bold text-slate-900">{val.fintech.cac_payback_months} {tri(locale, "meses", "months", "mois")}</p>
                  </div>
                </div>
                <div className="mt-3 flex justify-end">
                  <Button size="sm" loading={saving} onClick={() => void handleSaveAndRecalculate()}>
                    <RefreshCw className="h-4 w-4" /> {tri(locale, "Actualizar Unit Economics", "Update Unit Economics", "Mettre à jour l'Économie Unitaire")}
                  </Button>
                </div>
              </Card>
            </div>
          ) : null}

          {tab === "valuation" && val ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#0B2265]/20 bg-gradient-to-r from-slate-50 to-amber-50/40 p-3.5">
                <div className="text-xs">
                  <p className="font-bold text-[#0B2265]">
                    {tri(locale, "Alimentar Múltiplos Comparáveis & CAPM (Rf / β) com Dados Reais", "Feed Comparable Multiples & CAPM (Rf / β) with Live Market Data", "Alimenter Multiples Comparables & MEDAF (Rf / β) avec Données Réelles")}
                  </p>
                  <p className="text-slate-600">
                    {tri(locale, "Seleccione empresas cotadas da BODIVA, JSE e SADC em ViabilizA+ Markets para substituir múltiplos padrão por pares reais de bolsa.", "Select BODIVA, JSE, and SADC listed companies in ViabilizA+ Markets to replace default multiples with live peers.", "Sélectionnez des sociétés cotées sur BODIVA, JSE et SADC dans ViabilizA+ Markets pour remplacer les multiples par défaut par des pairs réels.")}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" onClick={() => void handleOpenMarketsModal()}>
                    <CandlestickChart className="h-4 w-4" /> {tri(locale, "Importar Pares & Rf de Markets", "Import Peers & Rf from Markets", "Importer Pairs & Rf depuis Markets")}
                  </Button>
                  <Link href="/mercados">
                    <Button size="sm" variant="outline">{tri(locale, "Abrir Terminal /mercados", "Open /mercados Terminal", "Ouvrir le Terminal /mercados")}</Button>
                  </Link>
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <Card variant="panel">
                  <CardHeader title={tri(locale, "A. DCF & Sensibilidade", "A. DCF & Sensitivity", "A. DCF & Sensibilité")} />
                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between"><span>DCF Gordon Growth Equity:</span><strong>{fmtMoney(val.dcf.equity_value_gordon, ccy, intlLocale)}</strong></div>
                    <div className="flex justify-between"><span>DCF Exit Multiple Equity:</span><strong>{fmtMoney(val.dcf.equity_value_exit, ccy, intlLocale)}</strong></div>
                    <div className="flex justify-between border-t pt-2"><span>{tri(locale, "Equity DCF Ponderado:", "Weighted DCF Equity:", "Fonds Propres DCF Pondérés :")}</span><strong className="text-[#0B2265]">{fmtMoney(val.dcf.equity_value_dcf, ccy, intlLocale)}</strong></div>
                  </div>
                </Card>
                <Card variant="panel">
                  <CardHeader title={tri(locale, "B. Múltiplos Comparáveis, NAV & SOTP", "B. Comparable Multiples, NAV & SOTP", "B. Multiples Comparables, ANR & SOTP")} />
                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between"><span>{tri(locale, "Mediana", "Median", "Médiane")} EV/EBITDA ({val.multiples.median_ev_ebitda}x):</span><strong>{fmtMoney(val.multiples.implied_equity_ev_ebitda, ccy, intlLocale)}</strong></div>
                    <div className="flex justify-between"><span>{tri(locale, "Mediana", "Median", "Médiane")} P/E ({val.multiples.median_pe}x) · PEG ({val.multiples.median_peg}x):</span><strong>{fmtMoney(val.multiples.implied_equity_pe, ccy, intlLocale)}</strong></div>
                    <div className="flex justify-between"><span>{tri(locale, "Mediana", "Median", "Médiane")} P/BV ({val.multiples.median_pbv}x) · P/Sales ({val.multiples.median_psales}x):</span><strong>{fmtMoney(val.multiples.implied_equity_pbv, ccy, intlLocale)}</strong></div>
                    <div className="flex justify-between"><span>{tri(locale, "Valor Patrimonial Líquido (NAV):", "Net Asset Value (NAV):", "Actif Net Réévalué (ANR) :")}</span><strong>{fmtMoney(val.nav.net_asset_value, ccy, intlLocale)}</strong></div>
                    <div className="flex justify-between border-t pt-2"><span>Sum-of-the-Parts (SOTP):</span><strong className="text-[#0B2265]">{fmtMoney(val.sotp.sotp_equity_value, ccy, intlLocale)}</strong></div>
                  </div>
                </Card>
              </div>
            </div>
          ) : null}

          {tab === "checklist" ? (
            <div className="space-y-4">
              {/* Cofre Físico Virtual Data Room (Upload, SHA-256 & Export ZIP) */}
              <Card variant="panel" className="border-[#0B2265]/20 bg-slate-50/40">
                <div className="mb-3 flex flex-wrap items-start justify-between gap-3">
                  <CardHeader
                    eyebrow={tri(locale, "Cofre Documental Virtual Data Room (VDR)", "Virtual Data Room Vault (VDR)", "Coffre Documentaire Virtual Data Room (VDR)")}
                    title={tri(locale, "Upload de Documentos Auditados & Exportação Completa (.zip)", "Audited Document Upload & Full Export (.zip)", "Envoi de Documents Audités & Export Complet (.zip)")}
                    description={tri(locale, "Anexe certidões, estatutos, pareceres ou demonstrações auditadas (até 8 MB). Cada ficheiro recebe hash SHA-256 e valida automaticamente o requisito ligado.", "Attach certificates, bylaws, opinions, or audited financials (up to 8 MB). Each file receives a SHA-256 hash and auto-validates the linked requirement.", "Joignez attestations, statuts, avis ou états audités (jusqu'à 8 Mo). Chaque fichier reçoit une empreinte SHA-256 et valide automatiquement l'exigence liée.")}
                  />
                  <Button
                    size="sm"
                    className="bg-[#111312] text-white hover:bg-[#132F7A]"
                    loading={downloadingKey === "dataroom:zip"}
                    onClick={() => void handleExportDataroomZip()}
                  >
                    <Archive className="h-4 w-4" /> {tri(locale, "Exportar Data Room (.zip)", "Export Data Room (.zip)", "Exporter la Data Room (.zip)")}
                  </Button>
                </div>

                <div className="flex flex-wrap items-end gap-2 rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl p-3">
                  <div className="flex min-w-[220px] flex-1 flex-col gap-1">
                    <label className="text-[11px] font-semibold uppercase text-slate-600">
                      {tri(locale, "Requisito da Checklist Associado", "Linked Checklist Requirement", "Exigence de Checklist Associée")}
                    </label>
                    <select
                      value={selectedChecklistForUpload}
                      onChange={(e) => setSelectedChecklistForUpload(e.target.value)}
                      className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
                    >
                      <option value="">{tri(locale, "Pasta Geral (05_Geral — Documento Avulso)", "General Folder (05_Geral — Standalone File)", "Dossier Général (05_Geral — Document Libre)")}</option>
                      {checklistItems.map((it) => (
                        <option key={it.code} value={it.code}>
                          {tri(locale, it.group, it.group, (it as { group_fr?: string }).group_fr ?? it.group)} · {tri(locale, it.label_pt, it.label_en, it.label_fr ?? it.label_en)}
                        </option>
                      ))}
                    </select>
                  </div>
                  <input
                    ref={drFileRef}
                    type="file"
                    accept=".pdf,.docx,.doc,.xlsx,.xls,.csv,.png,.jpg,.jpeg"
                    className="hidden"
                    onChange={(e) => void handleUploadDataroom(e.target.files?.[0])}
                  />
                  <Button
                    size="sm"
                    loading={uploadingFile}
                    onClick={() => drFileRef.current?.click()}
                  >
                    <Upload className="h-4 w-4" /> {tri(locale, "Anexar Ficheiro no Data Room", "Attach File to Data Room", "Joindre un Fichier à la Data Room")}
                  </Button>
                </div>

                {dataroomFiles.length > 0 ? (
                  <div className="mt-3 overflow-x-auto rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl">
                    <table className="w-full text-xs">
                      <thead className="bg-[#111312] text-white">
                        <tr>
                          <th className="p-2 text-left">{tri(locale, "Pasta VDR", "VDR Folder", "Dossier VDR")}</th>
                          <th className="p-2 text-left">{tri(locale, "Ficheiro", "File", "Fichier")}</th>
                          <th className="p-2 text-left">SHA-256 (Audit)</th>
                          <th className="p-2 text-right">{tri(locale, "Tamanho", "Size", "Taille")}</th>
                          <th className="p-2 text-right">{tri(locale, "Acções", "Actions", "Actions")}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {dataroomFiles.map((f) => (
                          <tr key={f.id} className="border-t border-slate-100">
                            <td className="p-2 font-mono text-[11px] text-slate-600">{f.folder}</td>
                            <td className="p-2 font-medium text-slate-900">
                              {f.filename}
                              {f.checklist_code ? (
                                <span className="ml-2 rounded bg-emerald-50 px-1.5 py-0.5 text-[10px] text-emerald-800">
                                  {f.checklist_code}
                                </span>
                              ) : null}
                            </td>
                            <td className="p-2 font-mono text-[10px] text-slate-500">
                              {f.sha256_hash.slice(0, 14)}…
                            </td>
                            <td className="p-2 text-right tabular-nums text-slate-600">
                              {(f.size_bytes / 1024).toFixed(1)} KB
                            </td>
                            <td className="p-2 text-right">
                              <div className="inline-flex gap-1">
                                <Button size="sm" variant="outline" onClick={() => void handleDownloadDrFile(f.id)}>
                                  <Download className="h-3.5 w-3.5" />
                                </Button>
                                <Button size="sm" variant="outline" onClick={() => void handleDeleteDrFile(f.id)}>
                                  <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                                </Button>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="mt-3 text-xs text-slate-500">
                    {tri(
                      locale,
                      "Nenhum ficheiro anexado ainda neste mandato. Os ficheiros carregados são incluídos automaticamente no pacote `.zip` para auditores e investidores.",
                      "No files attached to this mandate yet. Uploaded files are automatically included in the `.zip` package for auditors and investors.",
                      "Aucun fichier joint à ce mandat pour l'instant. Les fichiers importés sont automatiquement inclus dans le pack `.zip` pour auditeurs et investisseurs.",
                    )}
                  </p>
                )}
              </Card>

              <Card variant="panel">
                <CardHeader
                  title={`${tri(locale, "Checklist Oficial", "Official Checklist", "Checklist Officielle")} ${activeMandate.exchange_code} + ${tri(locale, "Checklist Universal & Due Diligence", "Universal & Due Diligence Checklist", "Checklist Universelle & Due Diligence")}`}
                  description={tri(locale, "Clique em cada requisito para alternar entre Pendente, Em Revisão e Validado (ou carregue um ficheiro acima ligado ao requisito).", "Click any requirement to cycle between Pending, In Review, and Validated (or upload a linked file above).", "Cliquez sur chaque exigence pour basculer entre En attente, En revue et Validé (ou importez un fichier lié ci-dessus).")}
                />
                <div className="grid gap-2 md:grid-cols-2">
                  {checklistItems.map((item) => {
                    const st = activeMandate.readiness_checklist?.[item.code] || "pending";
                    return (
                      <button
                        key={item.code}
                        type="button"
                        onClick={() => void handleChecklistCycle(item.code)}
                        className="flex items-center justify-between rounded-xl border border-slate-200 p-3 text-left transition hover:border-[#0B2265]"
                      >
                        <div>
                          <p className="text-xs font-semibold text-slate-900">
                            {tri(locale, item.label_pt, item.label_en, item.label_fr ?? item.label_en)}
                          </p>
                          <p className="text-[11px] text-slate-500">{item.group} · {item.pillar}</p>
                        </div>
                        <Badge variant={st === "done" ? "success" : st === "in_progress" ? "warning" : "default"}>
                          {st === "done"
                            ? tri(locale, "Validado", "Validated", "Validé")
                            : st === "in_progress"
                              ? tri(locale, "Em Revisão", "In Review", "En Revue")
                              : tri(locale, "Pendente", "Pending", "En Attente")}
                        </Badge>
                      </button>
                    );
                  })}
                </div>
              </Card>
            </div>
          ) : null}

          {tab === "deliverables" ? (
            <div className="grid gap-4 md:grid-cols-2">
              <Card variant="panel">
                <CardHeader
                  title={tri(locale, "Modelo Excel 9 Abas & Investor Roadshow Deck", "9-Tab Excel Model & Investor Roadshow Deck", "Modèle Excel 9 Onglets & Pitch Deck Investisseurs")}
                  description={tri(locale, "Fórmulas Excel inter-abas + Gráficos & Slides 16:9", "Cross-sheet Excel formulas + Charts & 16:9 Slides", "Formules Excel inter-feuilles + Graphiques & Slides 16:9")}
                />
                <div className="space-y-3">
                  <Button
                    className="w-full justify-between"
                    loading={downloadingKey === "ipo_excel_model:xlsx"}
                    onClick={() => void handleDownload("ipo_excel_model", "xlsx")}
                  >
                    <span className="flex items-center gap-2"><FileSpreadsheet className="h-4 w-4" /> {tri(locale, "Modelo Financeiro IPO (9 Abas Excel .xlsx)", "IPO Financial Model (9-Tab Excel .xlsx)", "Modèle Financier IPO (9 Onglets Excel .xlsx)")}</span>
                    <Download className="h-4 w-4" />
                  </Button>
                  <Button
                    variant="secondary"
                    className="w-full justify-between"
                    loading={downloadingKey === "investor_deck:pptx"}
                    onClick={() => void handleDownload("investor_deck", "pptx")}
                  >
                    <span className="flex items-center gap-2"><Presentation className="h-4 w-4" /> Investor Roadshow Pitch Deck (.pptx)</span>
                    <Download className="h-4 w-4" />
                  </Button>
                </div>
              </Card>

              <Card variant="panel">
                <CardHeader
                  title={tri(locale, "Documentos Formais (PDF & Word Editável)", "Formal Documents (PDF & Editable Word)", "Documents Officiels (PDF & Word Modifiable)")}
                  description={tri(locale, "Padrão Big Four / Bancos de Investimento", "Big Four / Investment Banking Standard", "Standard Big Four / Banques d'Affaires")}
                />
                <div className="space-y-2">
                  {[
                    ["valuation_10ch", tri(locale, "Relatório Final de Valuation (10 Capítulos)", "Final Valuation Report (10 Chapters)", "Rapport Final de Valorisation (10 Chapitres)")],
                    ["ipo_prospectus", tri(locale, "Prospecto Preliminar de IPO (Capa + 14 Capítulos)", "Preliminary IPO Prospectus (Cover + 14 Chapters)", "Prospectus Préliminaire IPO (Couverture + 14 Chapitres)")],
                    ["due_diligence_pack", tri(locale, "Due Diligence Completa (5 Frentes)", "Full Due Diligence Pack (5 Tracks)", "Due Diligence Complète (5 Volets)")],
                    ["governance_esg_pack", tri(locale, "Relatório ESG & Governação Corporativa", "ESG & Corporate Governance Report", "Rapport ESG & Gouvernance d'Entreprise")],
                    ["legal_audit_growth_pack", tri(locale, "Parecer Jurídico, Auditor, Riscos & Pós-IPO", "Legal, Audit, Risk & Post-IPO Pack", "Avis Juridique, Audit, Risques & Post-IPO")],
                  ].map(([docType, label]) => (
                    <div key={docType} className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 p-2.5">
                      <span className="flex items-center gap-2 text-xs font-medium text-slate-800">
                        <ShieldCheck className="h-4 w-4 text-[#0B2265]" />
                        {label}
                      </span>
                      <div className="flex gap-1.5">
                        <Button
                          size="sm"
                          variant="outline"
                          loading={downloadingKey === `${docType}:pdf`}
                          onClick={() => void handleDownload(docType, "pdf")}
                        >
                          <FileText className="h-3.5 w-3.5" /> PDF
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          loading={downloadingKey === `${docType}:docx`}
                          onClick={() => void handleDownload(docType, "docx")}
                        >
                          DOCX
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          ) : null}
        </>
      )}

      <Modal
        open={showMarketsImport}
        onClose={() => setShowMarketsImport(false)}
        title={tri(locale, "Importar Comparáveis Reais & CAPM Rf (ViabilizA+ Markets)", "Import Real Comparables & CAPM Rf (ViabilizA+ Markets)", "Importer Comparables Réels & MEDAF Rf (ViabilizA+ Markets)")}
      >
        <div className="space-y-3 text-xs">
          <p className="text-slate-600">
            {tri(
              locale,
              "Marque as empresas cotadas (BODIVA / JSE / SADC) para injectar os seus múltiplos reais (`EV/EBITDA`, `P/E`, `P/BV`, `Beta`) no cálculo deste mandato.",
              "Select listed companies (BODIVA / JSE / SADC) to inject their real multiples (`EV/EBITDA`, `P/E`, `P/BV`, `Beta`) into this mandate.",
              "Cochez les sociétés cotées (BODIVA / JSE / SADC) pour injecter leurs multiples réels (`EV/EBITDA`, `P/E`, `P/BV`, `Bêta`) dans ce mandat.",
            )}
          </p>
          <div className="max-h-56 space-y-1.5 overflow-y-auto rounded-lg border border-slate-200 p-2">
            {marketCompanies.map((mc) => {
              const checked = pickedTickers.includes(mc.ticker);
              return (
                <label
                  key={mc.ticker}
                  className="flex cursor-pointer items-center justify-between rounded-md px-2 py-1.5 hover:bg-slate-50"
                >
                  <span className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() =>
                        setPickedTickers((prev) =>
                          prev.includes(mc.ticker)
                            ? prev.filter((x) => x !== mc.ticker)
                            : [...prev, mc.ticker],
                        )
                      }
                      className="h-3.5 w-3.5 rounded border-slate-300"
                    />
                    <span className="font-semibold text-[#0B2265]">{mc.ticker}</span>
                    <span className="text-slate-700">{mc.company_name}</span>
                  </span>
                  <span className="text-[11px] text-slate-500">
                    {mc.exchange_code} · EV/EB {mc.ev_ebitda?.toFixed(1) ?? "—"}x · P/E {mc.pe_ratio?.toFixed(1) ?? "—"}x
                  </span>
                </label>
              );
            })}
          </div>
          <div>
            <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Taxa Soberana CAPM (Risk-Free Rate)", "Sovereign CAPM Risk-Free Rate", "Taux Sans Risque Souverain (MEDAF)")}</label>
            <select
              value={pickedSovereign}
              onChange={(e) => setPickedSovereign(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
            >
              <option value="">{tri(locale, "Manter Rf actual", "Keep current Rf", "Conserver le Rf actuel")}</option>
              {marketYields.map((y) => (
                <option key={y.instrument_code} value={y.instrument_code}>
                  {y.instrument_code} — {y.issuer} ({y.yield_pct.toFixed(2)}% {y.currency})
                </option>
              ))}
            </select>
          </div>
          <div className="flex justify-end gap-2 border-t pt-3">
            <Button size="sm" variant="outline" onClick={() => setShowMarketsImport(false)}>
              {tri(locale, "Cancelar", "Cancel", "Annuler")}
            </Button>
            <Button size="sm" loading={applyingMarketPeers} onClick={() => void handleApplyMarketPeers()}>
              {tri(locale, `Aplicar Pares (${pickedTickers.length}) & Recalcular`, `Apply Peers (${pickedTickers.length}) & Recalculate`, `Appliquer les Pairs (${pickedTickers.length}) & Recalculer`)}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
