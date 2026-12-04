"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  Award,
  CheckCircle2,
  Code2,
  Download,
  FileArchive,
  History,
  Play,
  ShieldCheck,
  Upload,
  AlertTriangle,
} from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { ApiError } from "@/lib/api/http-client";
import { ipoApi } from "@/lib/api/ipo-api";
import { projectsApi } from "@/lib/api/projects-api";
import { validationApi, type ValidationRun } from "@/lib/api/validation-api";
import type { IpoMandate } from "@/lib/types/ipo";
import type { Project } from "@/lib/types/project";

interface ValidationLabPanelProps {
  language: "pt" | "en";
  initialSourceType?: "manual" | "ipo_mandate" | "project";
  initialSourceId?: string;
}

const ALL_MODULES = ["DCF", "MULTIPLES", "FORECAST", "IPO", "ESG"] as const;

function fmtVal(val: number | null | undefined, metric: string): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "—";
  if (metric.endsWith("_pct")) return `${val.toFixed(2)}%`;
  if (Math.abs(val) >= 1_000_000) {
    return val.toLocaleString("pt-PT", { maximumFractionDigits: 0 });
  }
  return val.toLocaleString("pt-PT", { maximumFractionDigits: 2 });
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
  const isEn = language === "en";
  const csvInputRef = useRef<HTMLInputElement | null>(null);

  const [sourceType, setSourceType] = useState<"manual" | "ipo_mandate" | "project">(
    initialSourceType || "manual",
  );
  const [sourceId, setSourceId] = useState<string>(initialSourceId || "");
  const [selectedTests, setSelectedTests] = useState<string[]>([...ALL_MODULES]);

  const [companyName, setCompanyName] = useState("ABC Fintech Angola SA");
  const [currency, setCurrency] = useState("AOA");
  const [revenue, setRevenue] = useState("150000000");
  const [ebitda, setEbitda] = useState("40000000");
  const [assets, setAssets] = useState("250000000");
  const [debt, setDebt] = useState("70000000");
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
        isEn
          ? "Please select a record before running validation."
          : "Selecione um mandato IPO ou projeto antes de executar.",
      );
      return;
    }

    setRunning(true);
    try {
      const payload =
        sourceType === "manual"
          ? {
              source_type: "manual" as const,
              tests: selectedTests,
              company_name: companyName.trim() || "Empresa Modelo SA",
              currency,
              revenue: Number(revenue) || 150000000,
              ebitda: Number(ebitda) || 40000000,
              assets: Number(assets) || 250000000,
              debt: Number(debt) || 70000000,
              projection_years: Number(projectionYears) || 5,
              revenue_growth_pct: Number(revGrowthPct) || 18,
            }
          : {
              source_type: sourceType,
              source_id: sourceId,
              tests: selectedTests,
            };

      const res = await validationApi.run(payload);
      setActiveRun(res);
      setRuns((prev) => [res, ...prev.filter((r) => r.validation_id !== res.validation_id)]);
      toast.success(
        isEn
          ? `Validation complete: ${res.overall_accuracy.toFixed(2)}% (${res.certification_status})`
          : `Validação concluída: ${res.overall_accuracy.toFixed(2)}% (${res.certification_status})`,
      );
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : isEn
            ? "Failed to run Validation Lab."
            : "Erro ao executar o Validation Lab.",
      );
    } finally {
      setRunning(false);
    }
  };

  const handleSelectHistoryRun = async (validationId: string) => {
    try {
      const full = await validationApi.getRun(validationId);
      setActiveRun(full);
    } catch {
      toast.error(isEn ? "Could not load validation run." : "Falha ao carregar registo de auditoria.");
    }
  };

  const handleDownloadBundle = async () => {
    if (!activeRun) return;
    setExportingKey("bundle");
    try {
      const { blob, filename } = await validationApi.downloadBundle(activeRun.validation_id);
      const slug = (activeRun.company_name || "empresa").replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 30);
      downloadBlob(blob, filename || `${slug}_validation_scripts.zip`);
      toast.success(
        isEn
          ? "Reproducible Stata (.do), R (.R), EViews (.prg) & Gretl (.inp) bundle downloaded."
          : "Pacote .zip (Stata .do, R, EViews e Gretl) descarregado com sucesso.",
      );
    } catch {
      toast.error(isEn ? "Failed to export scripts bundle." : "Erro ao exportar pacote de scripts.");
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
      toast.success(isEn ? "Validation PDF exported." : "Relatório de Validação PDF exportado.");
    } catch {
      toast.error(isEn ? "Failed to export validation PDF." : "Erro ao gerar relatório PDF.");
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
        isEn
          ? `Triple validation reconciled against external CSV (${updated.overall_accuracy.toFixed(2)}%).`
          : `Validação Tripla reconciliada com CSV externo (${updated.overall_accuracy.toFixed(2)}%).`,
      );
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : isEn
            ? "Invalid external CSV format. Expected columns: metric,value."
            : "Formato CSV inválido. Esperado cabeçalho: metric,value.",
      );
    } finally {
      setReconciling(false);
      if (csvInputRef.current) csvInputRef.current.value = "";
    }
  };

  const statusColors =
    activeRun?.certification_status === "CERTIFIED"
      ? "border-emerald-300 bg-emerald-50 text-emerald-900"
      : activeRun?.certification_status === "PASSED"
        ? "border-amber-300 bg-amber-50 text-amber-900"
        : "border-rose-300 bg-rose-50 text-rose-900";

  return (
    <div className="space-y-5">
      {/* Architecture Intro Banner */}
      <Card variant="panel" className="border-indigo-200 bg-gradient-to-r from-slate-900 via-[#0B2265] to-indigo-950 p-5 text-white">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-amber-400" />
              <span className="text-xs font-bold uppercase tracking-wider text-amber-300">
                ViabilizA+ Model Validation Lab
              </span>
              <Badge variant="warning">Stata .do · R · EViews · Gretl</Badge>
            </div>
            <h2 className="text-lg font-bold">
              {isEn
                ? "Reproducible & Independent Econometric Audit Engine"
                : "Auditoria Econométrica Independente e Validação Tripla"}
            </h2>
            <p className="max-w-3xl text-xs text-slate-200">
              {isEn
                ? "Prove to universities, banks, BODIVA, and Big Four auditors that ViabilizA+ DCF, Multiples, Forecast, IPO, and ESG models converge >=95% with independent clean-room equations and exportable Stata/R/EViews/Gretl scripts."
                : "Demonstre perante universidades, bancos, BODIVA e Big Four que os resultados de DCF, Múltiplos, Projeções, IPO Score e ESG convergem >=95% com modelos independentes e scripts reprodutíveis em Stata, R, EViews e Gretl."}
            </p>
          </div>
          <div className="rounded-xl border border-white/15 bg-white/10 px-4 py-2.5 text-right">
            <div className="text-[10px] font-semibold uppercase tracking-wider text-amber-200">
              {isEn ? "Certification Threshold" : "Critério Viabiliza Certified"}
            </div>
            <div className="text-sm font-bold text-white">DCF &ge; 95% · Forecast &ge; 95% · IPO/ESG &ge; 90%</div>
          </div>
        </div>
      </Card>

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Left: Input Configurator & History */}
        <div className="space-y-4 lg:col-span-4">
          <Card variant="panel" className="p-4 space-y-4">
            <CardHeader
              title={isEn ? "1. Validation Input Source" : "1. Origem dos Dados"}
              description={
                isEn
                  ? "Select an existing project, IPO mandate, or enter manual financials."
                  : "Valide demonstrações manuais, um Mandato IPO ou um Projeto."
              }
            />

            <div className="grid grid-cols-3 gap-1.5 rounded-lg bg-slate-100 p-1 text-[11px] font-semibold">
              {(
                [
                  ["manual", isEn ? "Manual" : "Manual"],
                  ["ipo_mandate", isEn ? "IPO Mandate" : "Mandato IPO"],
                  ["project", isEn ? "Project" : "Projeto"],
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
                  {isEn ? "Select IPO Mandate" : "Selecionar Mandato IPO"}
                </label>
                <select
                  value={sourceId}
                  onChange={(e) => setSourceId(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-xs text-slate-800"
                >
                  <option value="">{isEn ? "-- Choose Mandate --" : "-- Escolher Mandato --"}</option>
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
                  {isEn ? "Select Viability Project" : "Selecionar Projeto de Viabilidade"}
                </label>
                <select
                  value={sourceId}
                  onChange={(e) => setSourceId(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-xs text-slate-800"
                >
                  <option value="">{isEn ? "-- Choose Project --" : "-- Escolher Projeto --"}</option>
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.company_name || p.name} ({p.currency})
                    </option>
                  ))}
                </select>
              </div>
            ) : null}

            {sourceType === "manual" ? (
              <div className="grid grid-cols-2 gap-2.5">
                <div className="col-span-2">
                  <label className="text-[11px] font-semibold text-slate-600">
                    {isEn ? "Company Name" : "Empresa / Entidade"}
                  </label>
                  <Input value={companyName} onChange={(e) => setCompanyName(e.target.value)} />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {isEn ? "Currency" : "Moeda"}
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
                    {isEn ? "Horizon (Yrs)" : "Horizonte (Anos)"}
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
                    {isEn ? "Revenue" : "Receita (Base)"}
                  </label>
                  <Input type="number" value={revenue} onChange={(e) => setRevenue(e.target.value)} />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">EBITDA</label>
                  <Input type="number" value={ebitda} onChange={(e) => setEbitda(e.target.value)} />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {isEn ? "Total Assets" : "Ativo Total"}
                  </label>
                  <Input type="number" value={assets} onChange={(e) => setAssets(e.target.value)} />
                </div>
                <div>
                  <label className="text-[11px] font-semibold text-slate-600">
                    {isEn ? "Total Debt" : "Dívida Bruta"}
                  </label>
                  <Input type="number" value={debt} onChange={(e) => setDebt(e.target.value)} />
                </div>
                <div className="col-span-2">
                  <label className="text-[11px] font-semibold text-slate-600">
                    {isEn ? "Annual Growth (%)" : "Crescimento Anual Esperado (%)"}
                  </label>
                  <Input type="number" value={revGrowthPct} onChange={(e) => setRevGrowthPct(e.target.value)} />
                </div>
              </div>
            ) : null}

            <div className="space-y-1.5 border-t border-slate-100 pt-3">
              <label className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                {isEn ? "2. Models to Benchmark" : "2. Módulos a Validar"}
              </label>
              <div className="flex flex-wrap gap-1.5">
                {ALL_MODULES.map((m) => {
                  const active = selectedTests.includes(m);
                  return (
                    <button
                      key={m}
                      type="button"
                      onClick={() => toggleTest(m)}
                      className={`rounded-md border px-2.5 py-1 text-[11px] font-semibold transition ${
                        active
                          ? "border-[#0B2265] bg-[#0B2265] text-white"
                          : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                      }`}
                    >
                      {m}
                    </button>
                  );
                })}
              </div>
            </div>

            <Button className="w-full" loading={running} onClick={() => void handleRunValidation()}>
              <Play className="h-4 w-4" />
              {isEn ? "Run Econometric Validation" : "Executar Validação Econométrica"}
            </Button>
          </Card>

          {/* Audit Run History */}
          <Card variant="panel" className="p-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5 text-xs font-bold text-[#0B2265]">
                <History className="h-4 w-4 text-amber-500" />
                {isEn ? "Audit Trail History" : "Histórico de Auditorias"}
              </div>
              <Badge variant="default">{runs.length}</Badge>
            </div>
            {loadingRuns ? (
              <p className="text-xs text-slate-500">{isEn ? "Loading..." : "A carregar..."}</p>
            ) : runs.length === 0 ? (
              <p className="text-xs text-slate-500">
                {isEn
                  ? "No validation runs yet. Run your first audit benchmark above."
                  : "Ainda sem auditorias gravadas. Execute a primeira acima."}
              </p>
            ) : (
              <div className="max-h-[280px] space-y-1.5 overflow-y-auto pr-1">
                {runs.map((r) => {
                  const selected = activeRun?.validation_id === r.validation_id;
                  return (
                    <button
                      key={r.validation_id}
                      type="button"
                      onClick={() => void handleSelectHistoryRun(r.validation_id)}
                      className={`w-full rounded-lg border px-3 py-2 text-left transition ${
                        selected
                          ? "border-[#0B2265] bg-indigo-50/70"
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

        {/* Right: Certification Scorecard, Table & Triple CSV Reconciliation */}
        <div className="space-y-4 lg:col-span-8">
          {!activeRun ? (
            <Card variant="panel" className="flex min-h-[380px] flex-col items-center justify-center p-8 text-center">
              <Award className="h-12 w-12 text-[#0B2265]/30" />
              <h3 className="mt-3 text-base font-bold text-[#0B2265]">
                {isEn ? "Ready to Certify Your Models" : "Laboratório Pronto para Auditoria"}
              </h3>
              <p className="mt-1 max-w-md text-xs text-slate-500">
                {isEn
                  ? "Click 'Run Econometric Validation' to benchmark ViabilizA+ against independent equations and download Stata, R, EViews & Gretl scripts."
                  : "Clique em 'Executar Validação Econométrica' para comparar os resultados do ViabilizA+ e descarregar os scripts reprodutíveis para Stata, R, EViews e Gretl."}
              </p>
            </Card>
          ) : (
            <>
              {/* Certification Banner + Exports */}
              <Card variant="panel" className={`border p-5 ${statusColors}`}>
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      {activeRun.certification_status === "REVIEW_MODEL" ? (
                        <AlertTriangle className="h-5 w-5" />
                      ) : (
                        <CheckCircle2 className="h-5 w-5" />
                      )}
                      <span className="text-xs font-extrabold uppercase tracking-wider">
                        {activeRun.certification_status === "CERTIFIED"
                          ? "VIABILIZA CERTIFIED"
                          : activeRun.certification_status}
                      </span>
                      <Badge variant="default">{activeRun.grade_label}</Badge>
                    </div>
                    <h3 className="text-xl font-extrabold text-slate-900">
                      {activeRun.company_name} · {Number(activeRun.overall_accuracy).toFixed(2)}%{" "}
                      {isEn ? "Convergence" : "de Convergência"}
                    </h3>
                    <p className="text-xs opacity-80">
                      {isEn ? "Reference:" : "Motor de Referência:"}{" "}
                      <span className="font-semibold">{activeRun.reference_engine}</span> · ID:{" "}
                      <span className="font-mono">{activeRun.validation_id.slice(0, 8)}</span>
                    </p>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      variant="secondary"
                      loading={exportingKey === "bundle"}
                      onClick={() => void handleDownloadBundle()}
                    >
                      <FileArchive className="h-3.5 w-3.5" />
                      Stata / R / EViews / Gretl (.zip)
                    </Button>
                    <Button
                      size="sm"
                      loading={exportingKey === "pdf"}
                      onClick={() => void handleDownloadPdf()}
                    >
                      <Download className="h-3.5 w-3.5" />
                      {isEn ? "Validation Report (PDF)" : "Relatório Oficial (PDF)"}
                    </Button>
                  </div>
                </div>
              </Card>

              {/* Module Score Cards */}
              {activeRun.module_scores ? (
                <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-5">
                  {Object.entries(activeRun.module_scores).map(([mod, info]) => (
                    <Card key={mod} variant="panel" className="p-3.5">
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] font-bold uppercase text-slate-500">{mod}</span>
                        <span
                          className={`text-[10px] font-bold ${
                            info.passed ? "text-emerald-700" : "text-rose-700"
                          }`}
                        >
                          {info.passed ? "PASS" : "REVIEW"}
                        </span>
                      </div>
                      <div className="mt-1 text-xl font-extrabold text-[#0B2265]">
                        {info.accuracy_pct.toFixed(1)}%
                      </div>
                      <div className="text-[10px] text-slate-500">
                        {isEn ? "Tolerance" : "Tolerância"} &lt; {info.tolerance_pct}%
                      </div>
                    </Card>
                  ))}
                </div>
              ) : null}

              {/* Detailed Metric Comparison Table */}
              <Card variant="panel" className="p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardHeader
                    title={
                      isEn
                        ? "Metric-by-Metric Econometric Reconciliation"
                        : "Tabela de Reconciliação Econométrica (Métrica a Métrica)"
                    }
                    description={
                      isEn
                        ? "Side-by-side comparison of ViabilizA+ Engine vs Clean-Room Reference and External CSV outputs."
                        : "Comparação transparente entre o Motor ViabilizA+, Clean-Room Reference e CSV externo (Stata/R)."
                    }
                  />
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full border-collapse text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                        <th className="p-2 text-left">{isEn ? "Module" : "Módulo"}</th>
                        <th className="p-2 text-left">{isEn ? "Metric" : "Métrica"}</th>
                        <th className="p-2 text-right">ViabilizA+</th>
                        <th className="p-2 text-right">{isEn ? "Clean-Room Ref" : "Ref. Independente"}</th>
                        <th className="p-2 text-right">{isEn ? "External CSV" : "CSV Externo"}</th>
                        <th className="p-2 text-right">{isEn ? "Var (%)" : "Desvio"}</th>
                        <th className="p-2 text-center">{isEn ? "Status" : "Estado"}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(activeRun.details || []).map((row, idx) => (
                        <tr key={`${row.model_type}-${row.metric_name}-${idx}`} className="border-b border-slate-100 hover:bg-slate-50">
                          <td className="p-2 font-bold text-[#0B2265]">{row.model_type}</td>
                          <td className="p-2 font-mono text-[11px] text-slate-700">{row.metric_name}</td>
                          <td className="p-2 text-right font-semibold text-slate-900">
                            {fmtVal(row.viabiliza_value, row.metric_name)}
                          </td>
                          <td className="p-2 text-right text-slate-700">
                            {fmtVal(row.reference_value, row.metric_name)}
                          </td>
                          <td className="p-2 text-right font-semibold text-indigo-700">
                            {fmtVal(row.external_value, row.metric_name)}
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
                              {row.passed ? "PASS" : "REVIEW"}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>

              {/* Triple Validation CSV Upload Card */}
              <Card variant="panel" className="border-dashed border-indigo-300 bg-indigo-50/40 p-4">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-1.5 text-xs font-bold text-[#0B2265]">
                      <Code2 className="h-4 w-4 text-indigo-600" />
                      {isEn
                        ? "Triple Validation: Import External Stata / R / EViews CSV Output"
                        : "Validação Tripla: Reconciliar com CSV Gerado no Stata / R / EViews / Gretl"}
                    </div>
                    <p className="text-[11px] text-slate-600">
                      {isEn
                        ? "Download the scripts bundle above, execute it locally in Stata (.do) or R (.R), and upload the generated results CSV (columns: metric,value) to verify triple convergence."
                        : "Descarregue o pacote .zip acima, execute o script no seu Stata (do dcf_validation.do) ou R, e carregue o CSV resultante (colunas metric,value) para certificação tripla."}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <select
                      value={extSourceLabel}
                      onChange={(e) => setExtSourceLabel(e.target.value)}
                      className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs font-medium text-slate-700"
                    >
                      <option value="stata_csv">Stata (.do CSV)</option>
                      <option value="r_csv">R Project CSV</option>
                      <option value="eviews_csv">EViews CSV</option>
                      <option value="gretl_csv">Gretl CSV</option>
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
                      {isEn ? "Upload Results CSV" : "Importar CSV Externo"}
                    </Button>
                  </div>
                </div>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
