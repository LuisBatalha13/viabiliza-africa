"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  Award,
  BarChart3,
  CheckCircle2,
  Code2,
  Download,
  FileArchive,
  FileSpreadsheet,
  History,
  Layers,
  Play,
  ShieldCheck,
  TrendingUp,
  Upload,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { ipoApi } from "@/lib/api/ipo-api";
import { projectsApi } from "@/lib/api/projects-api";
import {
  validationApi,
  type LabScope,
  type ValidationRun,
} from "@/lib/api/validation-api";
import type { IpoMandate } from "@/lib/types/ipo";
import type { Project } from "@/lib/types/project";

interface ValidationLabPanelProps {
  language: "pt" | "en" | "fr";
  initialSourceType?: "manual" | "ipo_mandate" | "project";
  initialSourceId?: string;
}

const LAB1_MODULES = ["DCF", "MULTIPLES", "NAV", "VENTURE_CAPITAL"] as const;
const LAB2_MODULES = ["NPV", "IRR", "MIRR", "PI", "DSCR", "PAYBACK", "MONTE_CARLO"] as const;

function fmtVal(
  val: number | null | undefined,
  metric: string,
  intlLocale: string,
  locale: string,
): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  if (metric.endsWith("_pct")) return `${val.toFixed(2)}%`;
  if (metric.endsWith("_years")) return `${val.toFixed(2)} ${tri(locale, "anos", "yrs", "ans")}`;
  if (metric.includes("dscr") || metric.includes("index")) return `${val.toFixed(3)}x`;
  if (Math.abs(val) >= 1_000_000) {
    return val.toLocaleString(intlLocale, { maximumFractionDigits: 0 });
  }
  return val.toLocaleString(intlLocale, { maximumFractionDigits: 2 });
}

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function ValidationLabPanel({
  language,
  initialSourceType,
  initialSourceId,
}: ValidationLabPanelProps) {
  const { locale, intlLocale } = useI18n();
  const csvInputRef = useRef<HTMLInputElement | null>(null);

  const [labScope, setLabScope] = useState<LabScope>("CONSOLIDATED");
  const [sourceType, setSourceType] = useState<"manual" | "ipo_mandate" | "project">(
    initialSourceType || "manual",
  );
  const [sourceId, setSourceId] = useState<string>(initialSourceId || "");
  const [selectedTests, setSelectedTests] = useState<string[]>([...LAB1_MODULES, ...LAB2_MODULES]);
  const [tableFilter, setTableFilter] = useState<"ALL" | "VALUATION" | "FEASIBILITY">("ALL");

  const [companyName, setCompanyName] = useState("ABC Fintech Angola SA");
  const [currency, setCurrency] = useState("AOA");
  const [revenue, setRevenue] = useState("150000000");
  const [ebitda, setEbitda] = useState("40000000");
  const [assets, setAssets] = useState("250000000");
  const [debt, setDebt] = useState("70000000");
  const [initialInvestment, setInitialInvestment] = useState("125000000");
  const [discountRatePct, setDiscountRatePct] = useState("14");
  const [debtRatioPct, setDebtRatioPct] = useState("40");
  const [vcTargetIrrPct, setVcTargetIrrPct] = useState("35");
  const [projectionYears, setProjectionYears] = useState("5");
  const [revGrowthPct, setRevGrowthPct] = useState("18");

  const [mandates, setMandates] = useState<IpoMandate[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [runs, setRuns] = useState<ValidationRun[]>([]);
  const [activeRun, setActiveRun] = useState<ValidationRun | null>(null);

  const [running, setRunning] = useState(false);
  const [loadingRuns, setLoadingRuns] = useState(true);
  const [exportingKey, setExportingKey] = useState<string | null>(null);
  const [reconciling, setReconciling] = useState(false);
  const [extSourceLabel, setExtSourceLabel] = useState("stata_csv");

  const loadWorkspaceData = useCallback(async () => {
    setLoadingRuns(true);
    try {
      const [runsRes, ipoRes, projRes] = await Promise.allSettled([
        validationApi.listRuns(20),
        ipoApi.listMandates(),
        projectsApi.list({ limit: 50 }),
      ]);
      if (runsRes.status === "fulfilled") {
        const list = runsRes.value.runs || [];
        setRuns(list);
        if (list.length > 0 && !activeRun) {
          const full = await validationApi.getRun(list[0].validation_id);
          setActiveRun(full);
        }
      }
      if (ipoRes.status === "fulfilled") {
        setMandates(ipoRes.value.items || []);
      }
      if (projRes.status === "fulfilled") {
        setProjects(projRes.value.items || []);
      }
    } finally {
      setLoadingRuns(false);
    }
  }, [activeRun]);

  useEffect(() => {
    void loadWorkspaceData();
  }, [loadWorkspaceData]);

  const handleScopeChange = (nextScope: LabScope) => {
    setLabScope(nextScope);
    if (nextScope === "LAB1_VALUATION") {
      setSelectedTests([...LAB1_MODULES]);
    } else if (nextScope === "LAB2_FEASIBILITY") {
      setSelectedTests([...LAB2_MODULES]);
    } else {
      setSelectedTests([...LAB1_MODULES, ...LAB2_MODULES]);
    }
  };

  const toggleTest = (mod: string) => {
    setSelectedTests((prev) => {
      if (prev.includes(mod)) {
        return prev.length > 1 ? prev.filter((x) => x !== mod) : prev;
      }
      return [...prev, mod];
    });
  };

  const handleRunValidation = async () => {
    if (sourceType !== "manual" && !sourceId) {
      toast.error(
        tri(
          locale,
          "Selecione um mandato IPO ou projeto antes de executar.",
          "Please select a record before running validation.",
          "Veuillez sélectionner un mandat IPO ou un projet avant de lancer.",
        ),
      );
      return;
    }

    setRunning(true);
    try {
      const payload =
        sourceType === "manual"
          ? {
              source_type: "manual" as const,
              lab_scope: labScope,
              tests: selectedTests,
              company_name: companyName.trim() || "Empresa Modelo SA",
              currency,
              revenue: Number(revenue) || 150000000,
              ebitda: Number(ebitda) || 40000000,
              assets: Number(assets) || 250000000,
              debt: Number(debt) || 70000000,
              initial_investment: Number(initialInvestment) || 125000000,
              discount_rate_pct: Number(discountRatePct) || 14,
              debt_ratio_pct: Number(debtRatioPct) || 40,
              vc_target_irr_pct: Number(vcTargetIrrPct) || 35,
              projection_years: Number(projectionYears) || 5,
              revenue_growth_pct: Number(revGrowthPct) || 18,
            }
          : {
              source_type: sourceType,
              source_id: sourceId,
              lab_scope: labScope,
              tests: selectedTests,
            };

      const res = await validationApi.run(payload);
      setActiveRun(res);
      setTableFilter("ALL");
      setRuns((prev) => [res, ...prev.filter((r) => r.validation_id !== res.validation_id)]);
      toast.success(
        tri(
          locale,
          `Relatório Consolidado concluído: ${res.overall_accuracy.toFixed(2)}% (${res.certification_status})`,
          `Validation complete: ${res.overall_accuracy.toFixed(2)}% (${res.certification_status})`,
          `Validation consolidée terminée : ${res.overall_accuracy.toFixed(2)}% (${res.certification_status})`,
        ),
      );
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Erro ao executar o Validation Lab.",
              "Failed to run Validation Lab.",
              "Échec de l'exécution du Validation Lab.",
            ),
      );
    } finally {
      setRunning(false);
    }
  };

  const handleSelectHistoryRun = async (validationId: string) => {
    try {
      const full = await validationApi.getRun(validationId);
      setActiveRun(full);
      setTableFilter("ALL");
    } catch {
      toast.error(
        tri(
          locale,
          "Falha ao carregar registo de auditoria.",
          "Could not load validation run.",
          "Impossible de charger l'enregistrement d'audit.",
        ),
      );
    }
  };

  const handleDownloadBundle = async () => {
    if (!activeRun) return;
    setExportingKey("bundle");
    try {
      const { blob, filename } = await validationApi.downloadBundle(activeRun.validation_id);
      const slug = (activeRun.company_name || "empresa").replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 30);
      downloadBlob(blob, filename || `${slug}_validation_lab_scripts.zip`);
      toast.success(
        tri(
          locale,
          "Pacote .zip consolidado (Lab I + Lab II: Stata, R, EViews, Gretl) descarregado.",
          "Consolidated Stata (.do), R (.R), EViews (.prg) & Gretl (.inp) bundle downloaded.",
          "Pack .zip consolidé (Lab I + Lab II : Stata, R, EViews, Gretl) téléchargé.",
        ),
      );
    } catch {
      toast.error(
        tri(
          locale,
          "Erro ao exportar pacote de scripts.",
          "Failed to export scripts bundle.",
          "Erreur lors de l'exportation des scripts.",
        ),
      );
    } finally {
      setExportingKey(null);
    }
  };

  const handleDownloadPdf = async () => {
    if (!activeRun) return;
    setExportingKey("pdf");
    try {
      const { blob, filename } = await validationApi.downloadPdf(activeRun.validation_id, language);
      const slug = (activeRun.company_name || "empresa").replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 30);
      downloadBlob(blob, filename || `Viabiliza_Validation_Report_${slug}.pdf`);
      toast.success(
        tri(
          locale,
          "Relatório Consolidado PDF exportado.",
          "Validation PDF exported.",
          "Rapport de validation PDF exporté.",
        ),
      );
    } catch {
      toast.error(
        tri(
          locale,
          "Erro ao gerar relatório PDF.",
          "Failed to export validation PDF.",
          "Échec de la génération du PDF de validation.",
        ),
      );
    } finally {
      setExportingKey(null);
    }
  };

  const handleDownloadExcel = async () => {
    if (!activeRun) return;
    setExportingKey("excel");
    try {
      const { blob, filename } = await validationApi.downloadExcel(activeRun.validation_id);
      const slug = (activeRun.company_name || "empresa").replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 30);
      downloadBlob(blob, filename || `Viabiliza_Audit_Workbook_${slug}.xlsx`);
      toast.success(
        tri(
          locale,
          "Livro de Auditoria Excel (.xlsx) com fórmulas nativas NPV/IRR/MIRR/DCF descarregado.",
          "Excel Audit Workbook (.xlsx) with live NPV/IRR/MIRR/DCF formulas downloaded.",
          "Classeur d'audit Excel (.xlsx) avec formules natives VAN/TRI/TRIM/DCF téléchargé.",
        ),
      );
    } catch {
      toast.error(
        tri(
          locale,
          "Erro ao exportar Livro Excel.",
          "Failed to export Excel Audit Workbook.",
          "Erreur lors de l'exportation du classeur Excel.",
        ),
      );
    } finally {
      setExportingKey(null);
    }
  };

  const handleExternalCsvUpload = async (file: File | null) => {
    if (!file || !activeRun) return;
    setReconciling(true);
    try {
      const updated = await validationApi.reconcileCsv(
        activeRun.validation_id,
        file,
        extSourceLabel,
      );
      setActiveRun(updated);
      setRuns((prev) => prev.map((r) => (r.validation_id === updated.validation_id ? updated : r)));
      toast.success(
        tri(
          locale,
          `Validação Tripla reconciliada (${updated.overall_accuracy.toFixed(2)}%).`,
          `Triple validation reconciled (${updated.overall_accuracy.toFixed(2)}%).`,
          `Triple validation réconciliée (${updated.overall_accuracy.toFixed(2)}%).`,
        ),
      );
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Formato CSV inválido. Esperado cabeçalho: metric,value.",
              "Invalid external CSV format. Expected columns: metric,value.",
              "Format CSV externe invalide. Colonnes attendues : metric,value.",
            ),
      );
    } finally {
      setReconciling(false);
      if (csvInputRef.current) csvInputRef.current.value = "";
    }
  };

  const filteredDetails = useMemo(() => {
    const all = activeRun?.details || [];
    if (tableFilter === "ALL") return all;
    return all.filter((d) => (d.section || "VALUATION") === tableFilter);
  }, [activeRun, tableFilter]);

  const secA = activeRun?.section_scores?.VALUATION;
  const secB = activeRun?.section_scores?.FEASIBILITY;

  const statusColors =
    activeRun?.certification_status === "CERTIFIED"
      ? "border-emerald-300 bg-emerald-50 text-emerald-950"
      : activeRun?.certification_status === "PASSED"
        ? "border-amber-300 bg-amber-50 text-amber-950"
        : "border-rose-300 bg-rose-50 text-rose-950";

  return (
    <div className="space-y-5">
      {/* Architecture Intro Banner */}
      <Card variant="panel" className="border-emerald-900/20 bg-gradient-to-r from-[#0B1410] via-[#0F1F18] to-[#0B2265] p-5 text-white">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-amber-400" />
              <span className="text-xs font-bold uppercase tracking-wider text-amber-300">
                ViabilizA+ Dual Model Validation Lab
              </span>
              <Badge variant="warning">
                {tri(locale, "Lab I: Valuation · Lab II: Viabilidade · Stata / R / EViews", "Lab I: Valuation · Lab II: Feasibility · Stata / R / EViews", "Lab I : Valorisation · Lab II : Faisabilité · Stata / R / EViews")}
              </Badge>
            </div>
            <h2 className="text-lg font-bold">
              {tri(
                locale,
                "Auditoria Econométrica Consolidada: Lab I (Valuation) & Lab II (Viabilidade)",
                "Viabiliza Financial Model Validation Report (Section A & Section B)",
                "Audit Économétrique Consolidé : Lab I (Valorisation) & Lab II (Faisabilité)",
              )}
            </h2>
            <p className="max-w-3xl text-xs text-slate-200">
              {tri(
                locale,
                "Comprova perante universidades, bancos, BODIVA e auditoras Big Four que tanto a avaliação corporativa (Lab I) como a viabilidade de projectos (Lab II) são reprodutíveis e consistentes com modelos independentes em Stata, R e EViews.",
                "Audit Valuation models (DCF, Multiples, NAV, Venture Capital) and Investment Feasibility indicators (NPV, IRR, MIRR, PI, DSCR, Payback, Monte Carlo) side-by-side against Clean-Room & Stata/R/EViews reference models.",
                "Auditez les modèles de valorisation (DCF, Multiples, ANR, Venture Capital) et les indicateurs de faisabilité (VAN, TRI, TRIM, IP, DSCR, Payback, Monte Carlo) face aux modèles de référence Clean-Room et Stata/R/EViews.",
              )}
            </p>
          </div>
          <div className="rounded-xl border border-white/15 bg-white/10 px-4 py-2.5 text-right">
            <div className="text-[10px] font-semibold uppercase tracking-wider text-amber-200">
              {tri(locale, "Estrutura Consolidada", "Dual Audit Benchmark", "Structure Consolidée")}
            </div>
            <div className="text-xs font-bold text-white">
              {tri(
                locale,
                "Secção A (Valuation) + Secção B (Viabilidade) → Plataforma Global",
                "Section A (Valuation) + Section B (Feasibility) → Overall Platform",
                "Section A (Valorisation) + Section B (Faisabilité) → Plateforme Globale",
              )}
            </div>
          </div>
        </div>
      </Card>

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Left: Dual Lab Configurator & History */}
        <div className="space-y-4 lg:col-span-4">
          <Card variant="panel" className="p-4 space-y-4">
            <CardHeader
              title={tri(locale, "1. Âmbito & Origem dos Dados", "1. Validation Scope & Source", "1. Périmètre & Source des Données")}
              description={tri(
                locale,
                "Execute o Relatório Consolidado ou isole um dos laboratórios.",
                "Run Consolidated Report or focus on Lab I / Lab II individually.",
                "Exécutez le rapport consolidé ou isolez un des laboratoires.",
              )}
            />

            {/* Lab Scope Toggle */}
            <div className="grid grid-cols-3 gap-1 rounded-lg bg-slate-100 p-1 text-[10px] font-bold">
              {(
                [
                  ["CONSOLIDATED", tri(locale, "Consolidado", "Consolidated", "Consolidé")],
                  ["LAB1_VALUATION", tri(locale, "Lab I · Valuation", "Lab I · Valuation", "Lab I · Valorisation")],
                  ["LAB2_FEASIBILITY", tri(locale, "Lab II · Viabilidade", "Lab II · Feasibility", "Lab II · Faisabilité")],
                ] as const
              ).map(([scopeKey, label]) => (
                <button
                  key={scopeKey}
                  type="button"
                  onClick={() => handleScopeChange(scopeKey)}
                  className={`rounded-md px-1.5 py-1.5 transition ${
                    labScope === scopeKey
                      ? "bg-amber-400 text-slate-950 shadow-xs"
                      : "text-slate-600 hover:bg-white"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {/* Source Selector */}
            <div className="grid grid-cols-3 gap-1.5 rounded-lg bg-slate-100 p-1 text-[11px] font-semibold">
              {(
                [
                  ["manual", tri(locale, "Manual", "Manual", "Manuel")],
                  ["ipo_mandate", tri(locale, "Mandato IPO", "IPO Mandate", "Mandat IPO")],
                  ["project", tri(locale, "Projeto", "Project", "Projet")],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => {
                    setSourceType(key);
                    setSourceId("");
                  }}
                  className={`rounded-md px-2 py-1.5 transition ${
                    sourceType === key
                      ? "bg-[#0B2265] text-white shadow-xs"
                      : "text-slate-600 hover:bg-white"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {sourceType === "ipo_mandate" ? (
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">
                  {tri(locale, "Selecionar Mandato IPO", "Select IPO Mandate", "Sélectionner un Mandat IPO")}
                </label>
                <select
                  value={sourceId}
                  onChange={(e) => setSourceId(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-xs text-slate-800"
                >
                  <option value="">{tri(locale, "-- Escolher Mandato --", "-- Choose Mandate --", "-- Choisir un Mandat --")}</option>
                  {mandates.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.company_name} ({m.exchange_code} · {m.currency})
                    </option>
                  ))}
                </select>
              </div>
            ) : null}

            {sourceType === "project" ? (
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-700">
                  {tri(locale, "Selecionar Projeto de Viabilidade", "Select Viability Project", "Sélectionner un Projet de Faisabilité")}
                </label>
                <select
                  value={sourceId}
                  onChange={(e) => setSourceId(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-xs text-slate-800"
                >
                  <option value="">{tri(locale, "-- Escolher Projeto --", "-- Choose Project --", "-- Choisir un Projet --")}</option>
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.company_name || p.name} ({p.currency})
                    </option>
                  ))}
                </select>
              </div>
            ) : null}

            {sourceType === "manual" ? (
              <div className="grid grid-cols-2 gap-2">
                <div className="col-span-2">
                  <label className="text-[11px] font-semibold text-slate-600">
                    {tri(locale, "Empresa / Projeto", "Company / Project", "Entreprise / Projet")}
                  </label>
                  <Input value={companyName} onChange={(e) => setCompanyName(e.target.value)} />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {tri(locale, "Moeda", "Currency", "Devise")}
                  </label>
                  <select
                    value={currency}
                    onChange={(e) => setCurrency(e.target.value)}
                    className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2 text-xs"
                  >
                    <option value="AOA">AOA</option>
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                    <option value="ZAR">ZAR</option>
                  </select>
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {tri(locale, "Horizonte (Anos)", "Horizon (Yrs)", "Horizon (Ans)")}
                  </label>
                  <Input
                    type="number"
                    min={5}
                    max={10}
                    value={projectionYears}
                    onChange={(e) => setProjectionYears(e.target.value)}
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {tri(locale, "Receita Base", "Revenue (Y1)", "Revenu de Base")}
                  </label>
                  <Input type="number" value={revenue} onChange={(e) => setRevenue(e.target.value)} />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">EBITDA</label>
                  <Input type="number" value={ebitda} onChange={(e) => setEbitda(e.target.value)} />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {tri(locale, "Investimento (I0)", "Initial CAPEX (I0)", "CAPEX Initial (I0)")}
                  </label>
                  <Input
                    type="number"
                    value={initialInvestment}
                    onChange={(e) => setInitialInvestment(e.target.value)}
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {tri(locale, "Taxa Desconto (%)", "Discount Rate (%)", "Taux d'Actualisation (%)")}
                  </label>
                  <Input
                    type="number"
                    value={discountRatePct}
                    onChange={(e) => setDiscountRatePct(e.target.value)}
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {tri(locale, "Ativo Total", "Total Assets", "Actif Total")}
                  </label>
                  <Input type="number" value={assets} onChange={(e) => setAssets(e.target.value)} />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {tri(locale, "Dívida Bruta", "Total Debt", "Dette Brute")}
                  </label>
                  <Input type="number" value={debt} onChange={(e) => setDebt(e.target.value)} />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {tri(locale, "Cresc. (%)", "Growth (%)", "Croiss. (%)")}
                  </label>
                  <Input type="number" value={revGrowthPct} onChange={(e) => setRevGrowthPct(e.target.value)} />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {tri(locale, "VC IRR Alvo (%)", "VC Target IRR (%)", "TRI Cible VC (%)")}
                  </label>
                  <Input type="number" value={vcTargetIrrPct} onChange={(e) => setVcTargetIrrPct(e.target.value)} />
                </div>
              </div>
            ) : null}

            {/* Module Toggles grouped by Lab I and Lab II */}
            <div className="space-y-2.5 border-t border-slate-100 pt-3">
              <div>
                <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-emerald-800">
                  {tri(locale, "Validation Lab I · Valuation", "Validation Lab I · Valuation", "Validation Lab I · Valorisation")}
                </div>
                <div className="flex flex-wrap gap-1">
                  {LAB1_MODULES.map((m) => {
                    const active = selectedTests.includes(m);
                    return (
                      <button
                        key={m}
                        type="button"
                        onClick={() => toggleTest(m)}
                        className={`rounded-md border px-2 py-1 text-[10px] font-semibold transition ${
                          active
                            ? "border-[#0B2265] bg-[#0B2265] text-white"
                            : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                        }`}
                      >
                        {m.replace("_", " ")}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <div className="mb-1 text-[10px] font-bold uppercase tracking-wider text-emerald-800">
                  {tri(locale, "Validation Lab II · Viabilidade de Investimento", "Validation Lab II · Investment Feasibility", "Validation Lab II · Faisabilité d'Investissement")}
                </div>
                <div className="flex flex-wrap gap-1">
                  {LAB2_MODULES.map((m) => {
                    const active = selectedTests.includes(m);
                    return (
                      <button
                        key={m}
                        type="button"
                        onClick={() => toggleTest(m)}
                        className={`rounded-md border px-2 py-1 text-[10px] font-semibold transition ${
                          active
                            ? "border-emerald-700 bg-emerald-700 text-white"
                            : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                        }`}
                      >
                        {m.replace("_", " ")}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>

            <Button className="w-full" loading={running} onClick={() => void handleRunValidation()}>
              <Play className="h-4 w-4" />
              {tri(locale, "Executar Auditoria (Lab I + Lab II)", "Generate Consolidated Validation", "Lancer l'Audit Consolidé (Lab I + Lab II)")}
            </Button>
          </Card>

          {/* Audit Run History */}
          <Card variant="panel" className="p-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5 text-xs font-bold text-[#0B2265]">
                <History className="h-4 w-4 text-amber-500" />
                {tri(locale, "Histórico de Auditorias", "Audit Trail History", "Historique des Audits")}
              </div>
              <Badge variant="default">{runs.length}</Badge>
            </div>
            {loadingRuns ? (
              <p className="text-xs text-slate-500">{tri(locale, "A carregar...", "Loading...", "Chargement...")}</p>
            ) : runs.length === 0 ? (
              <p className="text-xs text-slate-500">
                {tri(
                  locale,
                  "Ainda sem auditorias gravadas. Execute a primeira acima.",
                  "No validation runs yet. Run your first audit benchmark above.",
                  "Aucun audit enregistré pour le moment. Lancez le premier ci-dessus.",
                )}
              </p>
            ) : (
              <div className="max-h-[260px] space-y-1.5 overflow-y-auto pr-1">
                {runs.map((r) => {
                  const selected = activeRun?.validation_id === r.validation_id;
                  return (
                    <button
                      key={r.validation_id}
                      type="button"
                      onClick={() => void handleSelectHistoryRun(r.validation_id)}
                      className={`w-full rounded-lg border px-3 py-2 text-left transition ${
                        selected
                          ? "border-[#0B2265] bg-emerald-50/70"
                          : "border-slate-200 bg-white hover:bg-slate-50"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="truncate text-xs font-bold text-slate-800">{r.company_name}</span>
                        <span
                          className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                            r.certification_status === "CERTIFIED"
                              ? "bg-emerald-100 text-emerald-800"
                              : r.certification_status === "PASSED"
                                ? "bg-amber-100 text-amber-800"
                                : "bg-rose-100 text-rose-800"
                          }`}
                        >
                          {Number(r.overall_accuracy).toFixed(1)}%
                        </span>
                      </div>
                      <div className="mt-0.5 flex items-center justify-between text-[10px] text-slate-500">
                        <span>{r.reference_engine}</span>
                        <span>{r.validation_date ? r.validation_date.slice(0, 10) : ""}</span>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </Card>
        </div>

        {/* Right: Consolidated Report (Section A + Section B + Overall + Exports) */}
        <div className="space-y-4 lg:col-span-8">
          {!activeRun ? (
            <Card variant="panel" className="flex min-h-[420px] flex-col items-center justify-center p-8 text-center">
              <Award className="h-12 w-12 text-[#0B2265]/30" />
              <h3 className="mt-3 text-base font-bold text-[#0B2265]">
                {tri(locale, "Lab I (Valuation) & Lab II (Viabilidade) Prontos", "Dual Validation Labs Ready", "Lab I (Valorisation) & Lab II (Faisabilité) Prêts")}
              </h3>
              <p className="mt-1 max-w-md text-xs text-slate-500">
                {tri(
                  locale,
                  "Clique no botão ao lado para validar DCF, Múltiplos, NAV, Venture Capital, VPL, TIR, TIRM, PI, DSCR, Payback e Monte Carlo no relatório consolidado.",
                  "Click 'Generate Consolidated Validation' to verify DCF, Multiples, NAV, Venture Capital, NPV, IRR, MIRR, PI, DSCR, Payback & Monte Carlo.",
                  "Cliquez sur le bouton ci-contre pour valider DCF, Multiples, ANR, Venture Capital, VAN, TRI, TRIM, IP, DSCR, Payback et Monte Carlo dans le rapport consolidé.",
                )}
              </p>
            </Card>
          ) : (
            <>
              {/* Consolidated 3-Column Headline Scorecard: Section A, Section B, Overall Platform */}
              <div className="grid gap-3 md:grid-cols-3">
                <Card variant="panel" className="border-emerald-200 bg-emerald-50/40 p-4">
                  <div className="flex items-center justify-between text-[11px] font-bold uppercase text-emerald-900">
                    <span>{tri(locale, "Secção A · Valuation", "Section A · Valuation", "Section A · Valorisation")}</span>
                    <TrendingUp className="h-4 w-4 text-emerald-700" />
                  </div>
                  <div className="mt-1.5 text-2xl font-extrabold text-[#0B2265]">
                    {secA ? `${secA.accuracy_pct.toFixed(2)}%` : "—"}
                  </div>
                  <div className="mt-0.5 text-[10px] text-slate-600">
                    {tri(locale, "Validation Lab I · DCF, Múltiplos, NAV, VC", "Validation Lab I · DCF, Multiples, NAV, VC", "Validation Lab I · DCF, Multiples, ANR, VC")}
                  </div>
                </Card>

                <Card variant="panel" className="border-emerald-200 bg-emerald-50/40 p-4">
                  <div className="flex items-center justify-between text-[11px] font-bold uppercase text-emerald-900">
                    <span>{tri(locale, "Secção B · Viabilidade", "Section B · Feasibility", "Section B · Faisabilité")}</span>
                    <BarChart3 className="h-4 w-4 text-emerald-700" />
                  </div>
                  <div className="mt-1.5 text-2xl font-extrabold text-emerald-800">
                    {secB ? `${secB.accuracy_pct.toFixed(2)}%` : "—"}
                  </div>
                  <div className="mt-0.5 text-[10px] text-slate-600">
                    {tri(locale, "Validation Lab II · VPL, TIR, TIRM, PI, DSCR, PB, MC", "Validation Lab II · NPV, IRR, MIRR, PI, DSCR, PB, MC", "Validation Lab II · VAN, TRI, TRIM, IP, DSCR, PB, MC")}
                  </div>
                </Card>

                <Card variant="panel" className={`border p-4 ${statusColors}`}>
                  <div className="flex items-center justify-between text-[11px] font-bold uppercase">
                    <span>{tri(locale, "Precisão Global da Plataforma", "Overall Platform Accuracy", "Précision Globale de la Plateforme")}</span>
                    {activeRun.certification_status === "REVIEW_MODEL" ? (
                      <AlertTriangle className="h-4 w-4" />
                    ) : (
                      <CheckCircle2 className="h-4 w-4" />
                    )}
                  </div>
                  <div className="mt-1.5 text-2xl font-extrabold">
                    {Number(activeRun.overall_accuracy).toFixed(2)}%
                  </div>
                  <div className="mt-0.5 flex items-center justify-between text-[10px] font-bold">
                    <span>
                      {activeRun.certification_status === "CERTIFIED"
                        ? `${tri(locale, "NÍVEL", "TIER", "NIVEAU")} ${activeRun.certification_tier || "BRONZE"} · ${tri(locale, "CERTIFICADO", "CERTIFIED", "CERTIFIÉ")}`
                        : `${activeRun.certification_tier || "BRONZE"} · ${activeRun.certification_status}`}
                    </span>
                    <span>{activeRun.grade_label}</span>
                  </div>
                </Card>
              </div>

              {/* Multi-Validator Bar: Validated Against (Bronze / Silver / Gold / Platinum) */}
              {activeRun.validated_against && activeRun.validated_against.length > 0 ? (
                <Card variant="panel" className="border-amber-200 bg-amber-50/40 p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="text-[11px] font-extrabold uppercase tracking-wider text-[#0B2265]">
                      {tri(
                        locale,
                        `Verificação do Modelo · Validado Contra (Nível ${activeRun.certification_tier || "BRONZE"})`,
                        `Model Verification · Validated Against (Tier ${activeRun.certification_tier || "BRONZE"})`,
                        `Vérification du Modèle · Validé Contre (Niveau ${activeRun.certification_tier || "BRONZE"})`,
                      )}
                    </div>
                    <div className="text-[10px] font-medium text-slate-600">
                      Bronze (Excel+Python) &rarr; Silver (+STATA) &rarr; Gold (+R/EViews) &rarr; Platinum (+@RISK)
                    </div>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {activeRun.validated_against.map((v) => (
                      <span
                        key={v.key}
                        className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[10px] font-bold ${
                          v.verified
                            ? "border-emerald-300 bg-emerald-100 text-emerald-900"
                            : "border-slate-200 bg-white text-slate-500"
                        }`}
                      >
                        {v.verified ? "✓" : "○"} {v.label}
                      </span>
                    ))}
                  </div>
                </Card>
              ) : null}

              {/* Action Header Bar */}
              <Card variant="panel" className="p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="text-sm font-extrabold text-[#0B2265]">
                      {tri(
                        locale,
                        `Relatório de Validação Financeira ViabilizA+ — ${activeRun.company_name}`,
                        `Viabiliza Financial Model Validation Report — ${activeRun.company_name}`,
                        `Rapport de Validation Financière ViabilizA+ — ${activeRun.company_name}`,
                      )}
                    </h3>
                    <p className="text-[11px] text-slate-500">
                      {tri(locale, "Ref:", "Ref:", "Réf :")} <span className="font-semibold">{activeRun.reference_engine}</span> · ID:{" "}
                      <span className="font-mono">{activeRun.validation_id.slice(0, 8)}</span>
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      loading={exportingKey === "excel"}
                      onClick={() => void handleDownloadExcel()}
                    >
                      <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-700" />
                      {tri(locale, "Auditoria Excel (.xlsx)", "Audit Excel (.xlsx)", "Audit Excel (.xlsx)")}
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      loading={exportingKey === "bundle"}
                      onClick={() => void handleDownloadBundle()}
                    >
                      <FileArchive className="h-3.5 w-3.5" />
                      Stata / R / EViews (.zip)
                    </Button>
                    <Button
                      size="sm"
                      loading={exportingKey === "pdf"}
                      onClick={() => void handleDownloadPdf()}
                    >
                      <Download className="h-3.5 w-3.5" />
                      {tri(locale, "Relatório Consolidado (PDF)", "Consolidated PDF", "Rapport Consolidé (PDF)")}
                    </Button>
                  </div>
                </div>
              </Card>

              {/* Module Breakdown Pills grouped by Lab */}
              {activeRun.module_scores ? (
                <div className="grid gap-2.5 sm:grid-cols-2 md:grid-cols-4">
                  {Object.entries(activeRun.module_scores).map(([mod, info]) => {
                    const isFeas = (info.section || "VALUATION") === "FEASIBILITY";
                    return (
                      <Card
                        key={mod}
                        variant="panel"
                        className={`p-3 border-l-4 ${
                          isFeas ? "border-l-emerald-600" : "border-l-[#0B2265]"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-1">
                          <span className="text-[10px] font-bold uppercase text-slate-500">
                            {isFeas ? "Lab II · " : "Lab I · "}
                            {mod.replace("_", " ")}
                          </span>
                          <span
                            className={`text-[10px] font-bold ${
                              info.passed ? "text-emerald-700" : "text-rose-700"
                            }`}
                          >
                            {info.passed ? "PASS" : tri(locale, "REVER", "REVIEW", "À REVOIR")}
                          </span>
                        </div>
                        <div className="mt-0.5 text-lg font-extrabold text-[#0B2265]">
                          {info.accuracy_pct.toFixed(1)}%
                        </div>
                      </Card>
                    );
                  })}
                </div>
              ) : null}

              {/* Detailed Metric Comparison Table */}
              <Card variant="panel" className="p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardHeader
                    title={tri(
                      locale,
                      "Reconciliação Econométrica (Métrica a Métrica)",
                      "Metric-by-Metric Econometric Reconciliation",
                      "Réconciliation Économétrique (Indicateur par Indicateur)",
                    )}
                    description={tri(
                      locale,
                      "Comparação transparente entre ViabilizA+, Clean-Room e CSV externo (Stata / R).",
                      "Side-by-side comparison across Lab I (Valuation) and Lab II (Feasibility).",
                      "Comparaison transparente entre ViabilizA+, Clean-Room et CSV externe (Stata / R).",
                    )}
                  />
                  <div className="inline-flex rounded-lg bg-slate-100 p-0.5 text-[11px] font-semibold">
                    {(
                      [
                        ["ALL", tri(locale, "Todos", "All", "Tous")],
                        ["VALUATION", tri(locale, "Lab I · Valuation", "Lab I · Valuation", "Lab I · Valorisation")],
                        ["FEASIBILITY", tri(locale, "Lab II · Viabilidade", "Lab II · Feasibility", "Lab II · Faisabilité")],
                      ] as const
                    ).map(([fk, fl]) => (
                      <button
                        key={fk}
                        type="button"
                        onClick={() => setTableFilter(fk)}
                        className={`rounded-md px-2.5 py-1 transition ${
                          tableFilter === fk
                            ? "bg-[#0B2265] text-white"
                            : "text-slate-600 hover:bg-white"
                        }`}
                      >
                        {fl}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full border-collapse text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                        <th className="p-2 text-left">Lab</th>
                        <th className="p-2 text-left">{tri(locale, "Módulo", "Module", "Module")}</th>
                        <th className="p-2 text-left">{tri(locale, "Métrica", "Metric", "Indicateur")}</th>
                        <th className="p-2 text-right">ViabilizA+</th>
                        <th className="p-2 text-right">{tri(locale, "Ref. Independente", "Clean-Room Ref", "Réf. Indépendante")}</th>
                        <th className="p-2 text-right">{tri(locale, "CSV Externo", "External CSV", "CSV Externe")}</th>
                        <th className="p-2 text-right">{tri(locale, "Desvio (%)", "Var (%)", "Écart (%)")}</th>
                        <th className="p-2 text-center">{tri(locale, "Estado", "Status", "Statut")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredDetails.map((row, idx) => {
                        const isFeas = (row.section || "VALUATION") === "FEASIBILITY";
                        return (
                          <tr
                            key={`${row.model_type}-${row.metric_name}-${idx}`}
                            className="border-b border-slate-100 hover:bg-slate-50"
                          >
                            <td className="p-2">
                              <span
                                className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-bold ${
                                  isFeas
                                    ? "bg-emerald-100 text-emerald-800"
                                    : "bg-slate-100 text-slate-800"
                                }`}
                              >
                                <Layers className="h-2.5 w-2.5" />
                                {isFeas ? "Lab II" : "Lab I"}
                              </span>
                            </td>
                            <td className="p-2 font-bold text-[#0B2265]">{row.model_type.replace("_", " ")}</td>
                            <td className="p-2 font-mono text-[11px] text-slate-700">{row.metric_name}</td>
                            <td className="p-2 text-right font-semibold text-slate-900">
                              {fmtVal(row.viabiliza_value, row.metric_name, intlLocale, locale)}
                            </td>
                            <td className="p-2 text-right text-slate-700">
                              {fmtVal(row.reference_value, row.metric_name, intlLocale, locale)}
                            </td>
                            <td className="p-2 text-right font-semibold tabular-nums text-emerald-700">
                              {fmtVal(row.external_value, row.metric_name, intlLocale, locale)}
                            </td>
                            <td className="p-2 text-right text-slate-600">{row.variance_pct.toFixed(2)}%</td>
                            <td className="p-2 text-center">
                              <span
                                className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] font-bold ${
                                  row.passed
                                    ? "bg-emerald-100 text-emerald-800"
                                    : "bg-rose-100 text-rose-800"
                                }`}
                              >
                                {row.passed ? "PASS" : tri(locale, "REVER", "REVIEW", "À REVOIR")}
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </Card>

              {/* Triple Validation CSV Upload Card */}
              <Card variant="panel" className="border-dashed border-emerald-300 bg-emerald-50/40 p-4">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-1.5 text-xs font-bold text-[#0B2265]">
                      <Code2 className="h-4 w-4 text-emerald-700" />
                      {tri(
                        locale,
                        "Validação Tripla: Reconciliar com CSV Gerado no Stata / R / EViews / Gretl",
                        "Triple Validation: Import External Stata / R / EViews CSV Output",
                        "Triple Validation : Importer un CSV externe Stata / R / EViews / Gretl",
                      )}
                    </div>
                    <p className="text-[11px] text-slate-600">
                      {tri(
                        locale,
                        "Execute o pacote .zip no Stata (do dcf_validation.do) ou R (inclui Lab I e Lab II via input_cashflows.csv) e carregue o CSV resultante (metric,value).",
                        "Execute the exported .do or .R script on input_financials.csv & input_cashflows.csv, then upload results_stata.csv / results_r.csv (columns: metric,value).",
                        "Exécutez le script .do ou .R exporté sur input_financials.csv & input_cashflows.csv, puis importez results_stata.csv / results_r.csv (colonnes : metric,value).",
                      )}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <select
                      value={extSourceLabel}
                      onChange={(e) => setExtSourceLabel(e.target.value)}
                      className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs font-medium text-slate-700"
                    >
                      <option value="stata_csv">Stata (.do CSV → Silver)</option>
                      <option value="excel_csv">{tri(locale, "Excel Externo CSV (→ Silver)", "External Excel CSV (→ Silver)", "Excel Externe CSV (→ Silver)")}</option>
                      <option value="r_csv">R Project CSV (→ Gold)</option>
                      <option value="eviews_csv">EViews CSV (→ Gold)</option>
                      <option value="atrisk_csv">@RISK / Crystal Ball CSV (→ Platinum)</option>
                    </select>

                    <input
                      ref={csvInputRef}
                      type="file"
                      accept=".csv,text/csv"
                      className="hidden"
                      onChange={(e) => void handleExternalCsvUpload(e.target.files?.[0] || null)}
                    />
                    <Button
                      size="sm"
                      variant="outline"
                      loading={reconciling}
                      onClick={() => csvInputRef.current?.click()}
                    >
                      <Upload className="h-3.5 w-3.5" />
                      {tri(locale, "Importar CSV Externo", "Upload Results CSV", "Importer CSV Externe")}
                    </Button>
                  </div>
                </div>
              </Card>

              {/* Software Reference Matrix */}
              {activeRun.software_matrix && activeRun.software_matrix.length > 0 ? (
                <Card variant="panel" className="p-4 space-y-2.5">
                  <CardHeader
                    title={tri(
                      locale,
                      "Matriz Oficial de Referência Multi-Software por Indicador",
                      "Multi-Software Authority Matrix by Indicator",
                      "Matrice Officielle de Référence Multi-Logiciels par Indicateur",
                    )}
                    description={tri(
                      locale,
                      "Padrão internacional de validação cruzada entre Excel, Stata, R, EViews, Python e @RISK.",
                      "Benchmark hierarchy used by auditors, banks, universities, and Big Four.",
                      "Standard international de validation croisée entre Excel, Stata, R, EViews, Python et @RISK.",
                    )}
                  />
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-[11px]">
                      <thead>
                        <tr className="border-b border-slate-200 bg-slate-100 text-[10px] font-semibold uppercase text-slate-600">
                          <th className="p-2 text-left">{tri(locale, "Domínio", "Domain", "Domaine")}</th>
                          <th className="p-2 text-left">{tri(locale, "Indicadores", "Indicators", "Indicateurs")}</th>
                          <th className="p-2 text-left">Gold Standard</th>
                          <th className="p-2 text-left">{tri(locale, "Validadores", "Validators", "Validateurs")}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {activeRun.software_matrix.map((row) => (
                          <tr key={row.domain} className="border-b border-slate-100">
                            <td className="p-2 font-bold text-[#0B2265]">{row.domain}</td>
                            <td className="p-2 text-slate-700">{row.indicators.join(", ")}</td>
                            <td className="p-2 font-semibold text-amber-700">{row.gold_standard}</td>
                            <td className="p-2 text-slate-600">{row.validators.join(" · ")}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              ) : null}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
