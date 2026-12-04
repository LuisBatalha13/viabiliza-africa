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

export default function IpoModulePage() {
  const { locale, intlLocale } = useI18n();
  const isEn = locale === "en";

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
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar módulo IPO");
    } finally {
      setLoading(false);
    }
  }, []);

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
      toast.error(isEn ? "Enter the company name" : "Indique o nome da empresa");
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
      toast.success(isEn ? "IPO mandate created" : "Mandato IPO criado e calculado");
      setShowCreate(false);
      setNewCompany("");
      setMandates((prev) => [created, ...prev]);
      setSelectedId(created.id);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao criar mandato");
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
      toast.success(isEn ? "Valuation recalculated" : "Valuation IPO recalculado com sucesso");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao recalcular");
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
      toast.success(isEn ? "Historical financials updated" : "Exercício histórico actualizado");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao actualizar histórico");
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
      toast.error(err instanceof ApiError ? err.message : "Erro ao actualizar checklist");
    }
  }

  async function handleOpenMarketsModal() {
    setShowMarketsImport(true);
    try {
      const ov = await marketsApi.getOverview({ currency: ccy });
      setMarketCompanies(ov.companies ?? []);
      setMarketYields(ov.sovereign_yields ?? []);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar ViabilizA+ Markets");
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
        `${res.imported_peers_count} pares reais de ViabilizA+ Markets aplicados ao Valuation`,
      );
      setShowMarketsImport(false);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao importar pares de mercado");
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
      toast.success(`${filename} transferido`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro no download");
    } finally {
      setDownloadingKey(null);
    }
  }

  async function handleRefreshFx() {
    setSyncingFx(true);
    try {
      const snap = await ipoApi.refreshFxRates();
      setFxSnapshot(snap);
      toast.success(`Câmbio ao vivo sincronizado (${snap.source})`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Falha ao sincronizar câmbio");
    } finally {
      setSyncingFx(false);
    }
  }

  async function handleDownloadHistoricalTemplate() {
    try {
      const { blob, filename } = await ipoApi.downloadHistoricalTemplate(activeMandate?.currency || "AOA");
      triggerBlobDownload(blob, filename);
      toast.success("Template Excel 3–5 anos transferido");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro no download do template");
    }
  }

  async function handleImportHistoricalFile(file: File | undefined) {
    if (!file || !activeMandate) return;
    setImportingHist(true);
    try {
      const res = await ipoApi.importHistoricalFinancials(activeMandate.id, file);
      setMandates((prev) => prev.map((m) => (m.id === res.mandate.id ? res.mandate : m)));
      toast.success(`${res.years_count} exercícios importados (${res.imported_years.join(", ")}) e Valuation recalculado!`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao importar histórico");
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
      toast.success(`"${res.file.filename}" carregado no Data Room (SHA-256)`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro no upload para o Data Room");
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
      toast.error(err instanceof ApiError ? err.message : "Erro ao descarregar ficheiro");
    }
  }

  async function handleDeleteDrFile(fileId: string) {
    if (!activeMandate) return;
    try {
      await ipoApi.deleteDataroomFile(activeMandate.id, fileId);
      setDataroomFiles((prev) => prev.filter((f) => f.id !== fileId));
      toast.success("Ficheiro removido do Data Room");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao remover ficheiro");
    }
  }

  async function handleExportDataroomZip() {
    if (!activeMandate) return;
    setDownloadingKey("dataroom:zip");
    try {
      const { blob, filename } = await ipoApi.exportDataroomZip(activeMandate.id, locale);
      triggerBlobDownload(blob, filename);
      toast.success(`Pacote completo ${filename} transferido`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao gerar ZIP");
    } finally {
      setDownloadingKey(null);
    }
  }

  if (loading) return <PageLoader />;

  if (catalog && !catalog.has_access) {
    return (
      <div className="space-y-6">
        <Card variant="panel" className="border-amber-300/70 bg-gradient-to-br from-[#0B2265] to-[#132F7A] text-white">
          <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
            <div className="space-y-2">
              <div className="inline-flex items-center gap-2 rounded-full bg-amber-400/20 px-3 py-1 text-xs font-semibold text-amber-300">
                <Lock className="h-3.5 w-3.5" />
                {isEn ? "Standalone Premium Module" : "Módulo Comercial Autónomo · ECM & Investment Banking"}
              </div>
              <h1 className="text-2xl font-bold tracking-tight">
                ViabilizA+ IPO & Corporate Valuation
              </h1>
              <p className="max-w-2xl text-sm text-slate-200">
                {isEn
                  ? "Prepare large corporates and high-growth fintechs for African Stock Exchange listings (BODIVA, JSE, NGX, EGX, CSE, BVM, BVC) with Big Four deliverables."
                  : "Prepare médias e grandes empresas para admissão em bolsas de valores africanas (BODIVA, JSE, NGX, EGX, Casablanca, BVM, BVC) com avaliação multimetodologia e dossiê completo de IPO."}
              </p>
            </div>
            <Link href="/planos">
              <Button variant="secondary" size="lg" className="bg-amber-400 font-semibold text-slate-950 hover:bg-amber-300">
                {isEn ? "Unlock IPO Advisory Module" : "Activar Módulo IPO Advisory"}
              </Button>
            </Link>
          </div>
        </Card>

        <div className="grid gap-4 md:grid-cols-2">
          <Card variant="panel">
            <CardHeader title={isEn ? "Supported African Exchanges" : "Bolsas Africanas Integradas"} />
            <div className="space-y-2 text-xs text-slate-700">
              {catalog.exchanges.map((ex) => (
                <div key={ex.code} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5">
                  <div>
                    <p className="font-semibold text-slate-900">{ex.name_pt}</p>
                    <p className="text-[11px] text-slate-500">{ex.regulator} · {ex.accounting_standard}</p>
                  </div>
                  <Badge variant="info">{ex.currency}</Badge>
                </div>
              ))}
            </div>
          </Card>
          <Card variant="panel">
            <CardHeader title={isEn ? "Big Four Deliverable Suite" : "Pacote Completo de Entregáveis IPO"} />
            <div className="space-y-2 text-xs text-slate-700">
              {catalog.deliverables.map((d) => (
                <div key={d.code} className="flex items-center gap-2 rounded-lg border border-slate-200 p-2.5">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-amber-600" />
                  <span className="font-medium text-slate-900">{isEn ? d.label_en : d.label_pt}</span>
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
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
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
                {fxSnapshot.source.includes("live") || fxSnapshot.source.includes("open") ? "Live FX" : "Ref."}
              </span>
            </div>
          ) : null}
          <Button size="sm" variant="outline" loading={syncingFx} onClick={() => void handleRefreshFx()} title="Sincronizar taxas de câmbio ao vivo">
            <RefreshCw className="h-3.5 w-3.5" /> {isEn ? "Sync FX" : "Câmbio"}
          </Button>
          <Link href="/academia?chapter=cap4_valuation_ipo">
            <Button size="sm" variant="outline" title="Abrir capítulo de Valuation & IPO no Manual Academia">
              <GraduationCap className="h-3.5 w-3.5 text-amber-600" /> {isEn ? "Manual" : "Manual"}
            </Button>
          </Link>
          <Link
            href={
              activeMandate
                ? `/academia?tab=validation-lab&source_type=ipo_mandate&source_id=${activeMandate.id}`
                : "/academia?tab=validation-lab"
            }
          >
            <Button size="sm" variant="outline" title="Auditar este mandato IPO no ViabilizA+ Validation Lab">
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
            <Plus className="h-4 w-4" /> {isEn ? "New IPO Mandate" : "Novo Mandato IPO"}
          </Button>
        </div>
      </div>

      {/* Create Form */}
      {showCreate ? (
        <Card variant="panel" className="border-[#F5A623]/60 bg-amber-50/20">
          <CardHeader title={isEn ? "Create IPO Valuation Mandate" : "Estruturar Novo Mandato de IPO / Bolsa"} />
          <div className="grid gap-3 md:grid-cols-3">
            <Input
              label={isEn ? "Issuer Company Name" : "Empresa Emissora"}
              value={newCompany}
              onChange={(e) => setNewCompany(e.target.value)}
              placeholder="Ex.: Banco Atlântico / PayFast África SA"
            />
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-700">
                {isEn ? "Target African Exchange" : "Bolsa de Valores Alvo"}
              </label>
              <select
                value={newExchange}
                onChange={(e) => setNewExchange(e.target.value)}
                className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-xs"
              >
                {catalog?.exchanges.map((ex) => (
                  <option key={ex.code} value={ex.code}>
                    {ex.name_pt} ({ex.currency})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex flex-col gap-1">
              <label className="text-xs font-medium text-slate-700">{isEn ? "Sector" : "Sector"}</label>
              <select
                value={newSector}
                onChange={(e) => setNewSector(e.target.value)}
                className="h-10 rounded-lg border border-slate-300 bg-white px-3 text-xs"
              >
                <option value="services">Serviços / Corporativo</option>
                <option value="technology">Tecnologia / Fintech</option>
                <option value="manufacturing">Indústria Transformadora</option>
                <option value="energy">Energia & Utilities</option>
                <option value="mining">Mineração</option>
                <option value="agroindustry">Agroindústria</option>
                <option value="transport">Logística & Transportes</option>
                <option value="retail">Retalho & Distribuição</option>
              </select>
            </div>
            <Input label="Auditor Externo" value={newAuditor} onChange={(e) => setNewAuditor(e.target.value)} placeholder="PwC / Deloitte / EY / KPMG" />
            <Input label="Consultor Jurídico" value={newLegal} onChange={(e) => setNewLegal(e.target.value)} placeholder="Sociedade de Advogados" />
            <Input label="Coordenador da Oferta" value={newCoordinator} onChange={(e) => setNewCoordinator(e.target.value)} placeholder="Banco de Investimento / Corretora" />
          </div>
          <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
            <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-800">
              <input
                type="checkbox"
                checked={newIsFintech}
                onChange={(e) => setNewIsFintech(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300"
              />
              {isEn ? "Enable Fintech Unit Economics (MAU, DAU, ARPU, LTV/CAC, Churn)" : "Activar Métricas Fintech / Digital (MAU, DAU, ARPU, LTV/CAC, Churn)"}
            </label>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" onClick={() => setShowCreate(false)}>Cancelar</Button>
              <Button size="sm" loading={saving} onClick={() => void handleCreateMandate()}>
                Criar & Calcular Valuation IPO
              </Button>
            </div>
          </div>
        </Card>
      ) : null}

      {!activeMandate ? (
        <Card variant="panel" className="py-10 text-center">
          <Landmark className="mx-auto h-10 w-10 text-[#0B2265]/40" />
          <p className="mt-3 text-sm font-semibold text-slate-800">
            Nenhum mandato de IPO criado ainda
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Clique em &ldquo;Novo Mandato IPO&rdquo; acima para iniciar a avaliação e o pacote de listagem em bolsa.
          </p>
        </Card>
      ) : (
        <>
          {/* Sub-tabs */}
          <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
            {(
              [
                ["overview", "Resumo & Oferta IPO"],
                ["financials", "Histórico 3–5A & Fintech"],
                ["valuation", "DCF, Múltiplos, NAV & SOTP"],
                ["checklist", "Checklist Bolsa & Data Room"],
                ["deliverables", "Pacote Documental Big Four"],
              ] as const
            ).map(([k, label]) => (
              <button
                key={k}
                type="button"
                onClick={() => setTab(k)}
                className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                  tab === k
                    ? "bg-[#0B2265] text-white shadow-sm"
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
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">Valuation Pré-Money</p>
                  <p className="mt-1 text-lg font-bold text-[#0B2265] tabular-nums">
                    {fmtMoney(ipo?.valuation_pre_money, ccy, intlLocale)}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-500">EV: {fmtMoney(ipo?.enterprise_value_implied, ccy, intlLocale)}</p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">Captação Alvo & Pós-Money</p>
                  <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">
                    {fmtMoney(ipo?.capital_to_raise, ccy, intlLocale)}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-500">Pós: {fmtMoney(ipo?.valuation_post_money, ccy, intlLocale)}</p>
                </div>
                <div className="rounded-xl border border-amber-300/70 bg-amber-50/40 p-4">
                  <p className="text-[11px] font-semibold uppercase text-amber-900">Preço Indicativo / Acção</p>
                  <p className="mt-1 text-lg font-bold text-amber-950 tabular-nums">
                    {Number(ipo?.share_price_mid ?? 0).toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {ccy}
                  </p>
                  <p className="mt-1 text-[11px] text-amber-800">
                    Faixa: {ipo?.share_price_low?.toFixed(2)} – {ipo?.share_price_high?.toFixed(2)}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">Free Float & WACC</p>
                  <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">
                    {ipo?.actual_free_float_pct?.toFixed(1)}% · {wacc?.wacc_pct?.toFixed(2)}%
                  </p>
                  <p className="mt-1 text-[11px] text-slate-500">CAPM Ke: {wacc?.cost_of_equity_ke_pct?.toFixed(2)}%</p>
                </div>
                <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4">
                  <p className="text-[11px] font-semibold uppercase text-emerald-900">Prontidão {activeMandate.exchange_code}</p>
                  <p className="mt-1 text-lg font-bold text-emerald-900 tabular-nums">
                    {readiness?.score_pct?.toFixed(1)}%
                  </p>
                  <p className="mt-1 text-[11px] text-emerald-800">
                    {readiness?.completed_items}/{readiness?.total_items} itens validados
                  </p>
                </div>
              </div>

              {/* Football Field Visual */}
              <Card variant="panel">
                <CardHeader
                  title="Football Field Valuation (Consolidação de Metodologias)"
                  description={`${val.exchange.name_pt} · ${val.exchange.regulator}`}
                />
                <div className="space-y-3">
                  {val.football_field.map((ff) => {
                    const leftPct = Math.max(0, Math.min(95, (ff.low / maxFf) * 100));
                    const widthPct = Math.max(4, Math.min(100 - leftPct, ((ff.high - ff.low) / maxFf) * 100));
                    return (
                      <div key={ff.method} className="grid items-center gap-3 md:grid-cols-12">
                        <div className="text-xs font-medium text-slate-800 md:col-span-4">{ff.method}</div>
                        <div className="relative h-6 rounded-full bg-slate-100 md:col-span-5">
                          <div
                            className="absolute top-1 h-4 rounded-full bg-gradient-to-r from-[#0B2265] to-[#F5A623]"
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
                <CardHeader title="Calibrar Estrutura da Oferta IPO & Drivers Principais" />
                <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-5">
                  <Input label={`Receita Base (${ccy})`} type="number" value={baseRevenueHint} onChange={(e) => setBaseRevenueHint(e.target.value)} />
                  <Input label="Cresc. Receita (%/ano)" type="number" value={revGrowthPct} onChange={(e) => setRevGrowthPct(e.target.value)} />
                  <Input label="Margem EBITDA (%)" type="number" value={ebitdaMarginPct} onChange={(e) => setEbitdaMarginPct(e.target.value)} />
                  <Input label="Nº Acções Existentes" type="number" value={existingShares} onChange={(e) => setExistingShares(e.target.value)} />
                  <Input label="Free Float Alvo (%)" type="number" value={freeFloatPct} onChange={(e) => setFreeFloatPct(e.target.value)} />
                </div>
                <div className="mt-3 flex justify-end">
                  <Button size="sm" loading={saving} onClick={() => void handleSaveAndRecalculate()}>
                    <Calculator className="h-4 w-4" /> Guardar & Recalcular Valuation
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
                    title="Demonstrações Financeiras Históricas Auditadas (3–5 Anos)"
                    description={`CAGR Receita: ${val.historical.historical_revenue_cagr_pct}% · CAGR EBITDA: ${val.historical.historical_ebitda_cagr_pct}%`}
                  />
                  <div className="flex flex-wrap items-center gap-2">
                    <Button size="sm" variant="outline" onClick={() => void handleDownloadHistoricalTemplate()}>
                      <Download className="h-3.5 w-3.5" /> Template Excel (3–5A)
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
                      <Upload className="h-3.5 w-3.5" /> Importar Balanço / DRE (.xlsx / .csv)
                    </Button>
                  </div>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs">
                    <thead className="bg-[#0B2265] text-white">
                      <tr>
                        <th className="p-2 text-left">Ano</th>
                        <th className="p-2 text-right">Receita</th>
                        <th className="p-2 text-right">EBITDA</th>
                        <th className="p-2 text-right">Lucro Líquido</th>
                        <th className="p-2 text-right">Activos Totais</th>
                        <th className="p-2 text-right">Capital Próprio</th>
                        <th className="p-2 text-right">Liquidez Corr.</th>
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
                <CardHeader title="Unit Economics Fintech & Economia Digital (MAU / DAU / LTV / CAC)" />
                <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-5">
                  <Input label="MAU (Mensais)" type="number" value={mau} onChange={(e) => setMau(e.target.value)} />
                  <Input label="DAU (Diários)" type="number" value={dau} onChange={(e) => setDau(e.target.value)} />
                  <Input label={`ARPU Mensal (${ccy})`} type="number" value={arpu} onChange={(e) => setArpu(e.target.value)} />
                  <Input label={`CAC (${ccy})`} type="number" value={cac} onChange={(e) => setCac(e.target.value)} />
                  <Input label="Churn Mensal (%)" type="number" step="0.1" value={churnPct} onChange={(e) => setChurnPct(e.target.value)} />
                </div>
                <div className="mt-4 grid gap-3 sm:grid-cols-4">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <p className="text-slate-500">Stickiness (DAU/MAU)</p>
                    <p className="text-base font-bold text-[#0B2265]">{val.fintech.stickiness_dau_mau_pct}%</p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <p className="text-slate-500">LTV Calculado</p>
                    <p className="text-base font-bold text-slate-900">{fmtMoney(val.fintech.ltv, ccy, intlLocale)}</p>
                  </div>
                  <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs">
                    <p className="text-emerald-800">Rácio LTV / CAC</p>
                    <p className="text-base font-bold text-emerald-900">{val.fintech.ltv_cac_ratio}x</p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <p className="text-slate-500">CAC Payback</p>
                    <p className="text-base font-bold text-slate-900">{val.fintech.cac_payback_months} meses</p>
                  </div>
                </div>
                <div className="mt-3 flex justify-end">
                  <Button size="sm" loading={saving} onClick={() => void handleSaveAndRecalculate()}>
                    <RefreshCw className="h-4 w-4" /> Actualizar Unit Economics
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
                    Alimentar Múltiplos Comparáveis & CAPM (Rf / β) com Dados Reais
                  </p>
                  <p className="text-slate-600">
                    Seleccione empresas cotadas da BODIVA, JSE e SADC em ViabilizA+ Markets para substituir múltiplos padrão por pares reais de bolsa.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button size="sm" onClick={() => void handleOpenMarketsModal()}>
                    <CandlestickChart className="h-4 w-4" /> Importar Pares & Rf de Markets
                  </Button>
                  <Link href="/mercados">
                    <Button size="sm" variant="outline">Abrir Terminal /mercados</Button>
                  </Link>
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <Card variant="panel">
                  <CardHeader title="A. DCF & Sensibilidade" />
                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between"><span>DCF Gordon Growth Equity:</span><strong>{fmtMoney(val.dcf.equity_value_gordon, ccy, intlLocale)}</strong></div>
                    <div className="flex justify-between"><span>DCF Exit Multiple Equity:</span><strong>{fmtMoney(val.dcf.equity_value_exit, ccy, intlLocale)}</strong></div>
                    <div className="flex justify-between border-t pt-2"><span>Equity DCF Ponderado:</span><strong className="text-[#0B2265]">{fmtMoney(val.dcf.equity_value_dcf, ccy, intlLocale)}</strong></div>
                  </div>
                </Card>
                <Card variant="panel">
                  <CardHeader title="B. Múltiplos Comparáveis, NAV & SOTP" />
                  <div className="space-y-2 text-xs">
                    <div className="flex justify-between"><span>Mediana EV/EBITDA ({val.multiples.median_ev_ebitda}x):</span><strong>{fmtMoney(val.multiples.implied_equity_ev_ebitda, ccy, intlLocale)}</strong></div>
                    <div className="flex justify-between"><span>Mediana P/E ({val.multiples.median_pe}x) · PEG ({val.multiples.median_peg}x):</span><strong>{fmtMoney(val.multiples.implied_equity_pe, ccy, intlLocale)}</strong></div>
                    <div className="flex justify-between"><span>Mediana P/BV ({val.multiples.median_pbv}x) · P/Sales ({val.multiples.median_psales}x):</span><strong>{fmtMoney(val.multiples.implied_equity_pbv, ccy, intlLocale)}</strong></div>
                    <div className="flex justify-between"><span>Valor Patrimonial Líquido (NAV):</span><strong>{fmtMoney(val.nav.net_asset_value, ccy, intlLocale)}</strong></div>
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
                    eyebrow="Cofre Documental Virtual Data Room (VDR)"
                    title="Upload de Documentos Auditados & Exportação Completa (.zip)"
                    description="Anexe certidões, estatutos, pareceres ou demonstrações auditadas (até 8 MB). Cada ficheiro recebe hash SHA-256 e valida automaticamente o requisito ligado."
                  />
                  <Button
                    size="sm"
                    className="bg-[#0B2265] text-white hover:bg-[#132F7A]"
                    loading={downloadingKey === "dataroom:zip"}
                    onClick={() => void handleExportDataroomZip()}
                  >
                    <Archive className="h-4 w-4" /> Exportar Data Room (.zip)
                  </Button>
                </div>

                <div className="flex flex-wrap items-end gap-2 rounded-xl border border-slate-200 bg-white p-3">
                  <div className="flex min-w-[220px] flex-1 flex-col gap-1">
                    <label className="text-[11px] font-semibold uppercase text-slate-600">
                      Requisito da Checklist Associado
                    </label>
                    <select
                      value={selectedChecklistForUpload}
                      onChange={(e) => setSelectedChecklistForUpload(e.target.value)}
                      className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
                    >
                      <option value="">Pasta Geral (05_Geral — Documento Avulso)</option>
                      {checklistItems.map((it) => (
                        <option key={it.code} value={it.code}>
                          {it.group} · {isEn ? it.label_en : it.label_pt}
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
                    <Upload className="h-4 w-4" /> Anexar Ficheiro no Data Room
                  </Button>
                </div>

                {dataroomFiles.length > 0 ? (
                  <div className="mt-3 overflow-x-auto rounded-xl border border-slate-200 bg-white">
                    <table className="w-full text-xs">
                      <thead className="bg-[#0B2265] text-white">
                        <tr>
                          <th className="p-2 text-left">Pasta VDR</th>
                          <th className="p-2 text-left">Ficheiro</th>
                          <th className="p-2 text-left">SHA-256 (Audit)</th>
                          <th className="p-2 text-right">Tamanho</th>
                          <th className="p-2 text-right">Acções</th>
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
                    Nenhum ficheiro anexado ainda neste mandato. Os ficheiros carregados são incluídos automaticamente no pacote `.zip` para auditores e investidores.
                  </p>
                )}
              </Card>

              <Card variant="panel">
                <CardHeader
                  title={`Checklist Oficial ${activeMandate.exchange_code} + Checklist Universal & Due Diligence`}
                  description="Clique em cada requisito para alternar entre Pendente, Em Revisão e Validado (ou carregue um ficheiro acima ligado ao requisito)."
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
                            {isEn ? item.label_en : item.label_pt}
                          </p>
                          <p className="text-[11px] text-slate-500">{item.group} · {item.pillar}</p>
                        </div>
                        <Badge variant={st === "done" ? "success" : st === "in_progress" ? "warning" : "default"}>
                          {st === "done" ? "Validado" : st === "in_progress" ? "Em Revisão" : "Pendente"}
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
                  title="Modelo Excel 9 Abas & Investor Roadshow Deck"
                  description="Fórmulas Excel inter-abas + Gráficos & Slides 16:9"
                />
                <div className="space-y-3">
                  <Button
                    className="w-full justify-between"
                    loading={downloadingKey === "ipo_excel_model:xlsx"}
                    onClick={() => void handleDownload("ipo_excel_model", "xlsx")}
                  >
                    <span className="flex items-center gap-2"><FileSpreadsheet className="h-4 w-4" /> Modelo Financeiro IPO (9 Abas Excel .xlsx)</span>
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
                  title="Documentos Formais (PDF & Word Editável)"
                  description="Padrão Big Four / Bancos de Investimento"
                />
                <div className="space-y-2">
                  {[
                    ["valuation_10ch", "Relatório Final de Valuation (10 Capítulos)"],
                    ["ipo_prospectus", "Prospecto Preliminar de IPO (Capa + 14 Capítulos)"],
                    ["due_diligence_pack", "Due Diligence Completa (5 Frentes)"],
                    ["governance_esg_pack", "Relatório ESG & Governação Corporativa"],
                    ["legal_audit_growth_pack", "Parecer Jurídico, Auditor, Riscos & Pós-IPO"],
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
        title="Importar Comparáveis Reais & CAPM Rf (ViabilizA+ Markets)"
      >
        <div className="space-y-3 text-xs">
          <p className="text-slate-600">
            Marque as empresas cotadas (BODIVA / JSE / SADC) para injectar os seus múltiplos reais (`EV/EBITDA`, `P/E`, `P/BV`, `Beta`) no cálculo deste mandato.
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
            <label className="mb-1 block font-semibold text-slate-700">Taxa Soberana CAPM (Risk-Free Rate)</label>
            <select
              value={pickedSovereign}
              onChange={(e) => setPickedSovereign(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
            >
              <option value="">Manter Rf actual</option>
              {marketYields.map((y) => (
                <option key={y.instrument_code} value={y.instrument_code}>
                  {y.instrument_code} — {y.issuer} ({y.yield_pct.toFixed(2)}% {y.currency})
                </option>
              ))}
            </select>
          </div>
          <div className="flex justify-end gap-2 border-t pt-3">
            <Button size="sm" variant="outline" onClick={() => setShowMarketsImport(false)}>
              Cancelar
            </Button>
            <Button size="sm" loading={applyingMarketPeers} onClick={() => void handleApplyMarketPeers()}>
              Aplicar Pares ({pickedTickers.length}) & Recalcular
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
