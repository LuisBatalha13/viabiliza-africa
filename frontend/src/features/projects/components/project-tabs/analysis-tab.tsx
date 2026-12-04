"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { BarChart3, ChevronDown, ChevronRight, Download, HelpCircle, Play, TrendingUp } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { PageLoader } from "@/components/ui/spinner";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { ProjectCallout } from "@/features/projects/components/project-callout";
import {
  CostCenterBreakdownChart,
  ExecutiveKpiDashboard,
  KpiDimensionShowcase,
  LegalDepreciationChart,
  MonteCarloChart,
  ScenarioCompareChart,
} from "@/features/projects/components/analysis-charts";
import { ProjectScrollPanel } from "@/features/projects/components/project-scroll-panel";
import { SectorDriversPanel } from "@/features/projects/components/sector-drivers-panel";
import { VimDepthSummary } from "@/features/projects/components/vim-depth-summary";
import {
  ProjectSectionNav,
  type ProjectSection,
} from "@/features/projects/components/project-section-nav";
import { ApiError } from "@/lib/api/http-client";
import { analysisApi } from "@/lib/api/analysis-api";
import type {
  BenchmarkComparison,
  FinancialAnalysis,
  MonteCarloResult,
  ScenarioAnalysisResult,
  SensitivityResult,
} from "@/lib/types/analysis";
import type { Project } from "@/lib/types/project";
import {
  getIndicatorItems,
  getSummaryEntries,
  groupIndicatorsByCategory,
} from "@/lib/utils/analysis-helpers";
import { formatIndicatorValue, formatNumber } from "@/lib/utils/format";
import { cn } from "@/lib/utils/cn";
import { useMySubscription } from "@/hooks/use-my-subscription";

const SUMMARY_ACCENTS = ["#2dd4bf", "#34d399", "#4ade80", "#14b8a6", "#22d3ee", "#a3e635"];

const INDICATOR_HELP_PT: Record<string, string> = {
  vpl: "Valor Presente Líquido: riqueza líquida criada acima da taxa mínima exigida. Se positivo (> 0), o projecto cria valor.",
  tir: "Taxa Interna de Retorno: rentabilidade anual efectiva. Deve superar o custo do capital / juro bancário.",
  roi: "Retorno sobre Investimento acumulado ao longo do horizonte do projecto.",
  roe: "Rentabilidade sobre o Capital Próprio dos sócios/accionistas.",
  ebitda_margin: "Margem operacional antes de impostos, juros e amortizações.",
  payback_years: "Tempo necessário (em anos) para recuperar o capital inicial investido.",
  is_viable: "Veredicto matemático global cruzando VPL positivo e TIR acima do custo de capital.",
};

const INDICATOR_HELP_EN: Record<string, string> = {
  vpl: "Net Present Value: net wealth created above the hurdle discount rate. Positive (> 0) creates value.",
  tir: "Internal Rate of Return: effective annualized return. Should beat cost of capital.",
  roi: "Return on Investment over the project horizon.",
  roe: "Return on Shareholders' Equity.",
  ebitda_margin: "Operating margin before interest, taxes, depreciation and amortization.",
  payback_years: "Time required (in years) to recover the initial capital invested.",
  is_viable: "Overall viability verdict combining positive NPV and IRR above hurdle rate.",
};

export function AnalysisTab({
  project,
  uiMode = "institutional",
}: {
  project: Project;
  uiMode?: "essential" | "institutional";
}) {
  const { user } = useAuth();
  const { t, locale, intlLocale } = useI18n();
  const isAdmin = user?.role === "admin";
  const { capabilities } = useMySubscription(!isAdmin);
  const monteCarloAllowed = isAdmin || capabilities?.monte_carlo_enabled === true;
  const sensitivityAllowed = isAdmin || capabilities?.sensitivity_enabled === true;
  const mcIterationsMax = capabilities?.monte_carlo_iterations_limit ?? 10000;
  const [analyses, setAnalyses] = useState<FinancialAnalysis[]>([]);
  const [monteCarlo, setMonteCarlo] = useState<MonteCarloResult[]>([]);
  const [sensitivity, setSensitivity] = useState<SensitivityResult[]>([]);
  const [benchmarks, setBenchmarks] = useState<BenchmarkComparison[]>([]);
  const [loading, setLoading] = useState(true);
  const [calculating, setCalculating] = useState(false);
  const [showAdvancedControls, setShowAdvancedControls] = useState(uiMode === "institutional");
  const [mcIterations, setMcIterations] = useState("10000");

  useEffect(() => {
    setShowAdvancedControls(uiMode === "institutional");
  }, [uiMode]);
  const [mcDistribution, setMcDistribution] = useState<"normal" | "triangular" | "correlated_normal">("normal");
  const [terminalMethod, setTerminalMethod] = useState<"salvage" | "gordon_growth" | "exit_multiple">("salvage");
  const [perpetuityG, setPerpetuityG] = useState("2.5");
  const [exitMult, setExitMult] = useState("5.0");
  const [fxRevPct, setFxRevPct] = useState("0");
  const [fxCapexPct, setFxCapexPct] = useState("50");
  const [fxOpexPct, setFxOpexPct] = useState("25");
  const [fxDebtPct, setFxDebtPct] = useState("40");
  const [fxRateUsd, setFxRateUsd] = useState("915");
  const [baselineRev, setBaselineRev] = useState("0");
  const [baselineOpex, setBaselineOpex] = useState("0");
  const [existingAssets, setExistingAssets] = useState("0");
  const [existingDebt, setExistingDebt] = useState("0");
  const [ecbaScf, setEcbaScf] = useState("");
  const [ecbaSwr, setEcbaSwr] = useState("");
  const [ecbaSerPct, setEcbaSerPct] = useState("");
  const [ecbaExtAnnual, setEcbaExtAnnual] = useState("0");
  const [runningSensitivity, setRunningSensitivity] = useState(false);
  const [scenarios, setScenarios] = useState<ScenarioAnalysisResult | null>(null);
  const [runningScenarios, setRunningScenarios] = useState(false);
  const [section, setSection] = useState("summary");

  const canRun = user?.role === "admin" || (user?.role === "financial" && project.is_owner);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [aRes, mcRes, sensRes, benchRes] = await Promise.all([
        analysisApi.listAnalyses(project.id),
        analysisApi.listMonteCarlo(project.id),
        analysisApi.listSensitivity(project.id),
        analysisApi.getBenchmarks(project.id).catch(() => null),
      ]);
      setAnalyses(aRes.items);
      const a0 = aRes.items[0]?.assumptions as Record<string, unknown> | undefined;
      if (a0) {
        if (a0.fx_revenue_share_pct !== undefined) setFxRevPct(String(a0.fx_revenue_share_pct));
        if (a0.fx_capex_share_pct !== undefined) setFxCapexPct(String(a0.fx_capex_share_pct));
        if (a0.fx_opex_share_pct !== undefined) setFxOpexPct(String(a0.fx_opex_share_pct));
        if (a0.fx_debt_share_pct !== undefined) setFxDebtPct(String(a0.fx_debt_share_pct));
        if (a0.exchange_rate_local_per_usd !== undefined) setFxRateUsd(String(a0.exchange_rate_local_per_usd));
        if (a0.baseline_revenue_without_project !== undefined) setBaselineRev(String(a0.baseline_revenue_without_project));
        if (a0.baseline_opex_without_project !== undefined) setBaselineOpex(String(a0.baseline_opex_without_project));
        if (a0.existing_assets_value !== undefined) setExistingAssets(String(a0.existing_assets_value));
        if (a0.existing_debt_balance !== undefined) setExistingDebt(String(a0.existing_debt_balance));
        if (a0.ecba_scf !== undefined && a0.ecba_scf !== null) setEcbaScf(String(a0.ecba_scf));
        if (a0.ecba_swr !== undefined && a0.ecba_swr !== null) setEcbaSwr(String(a0.ecba_swr));
        if (a0.ecba_ser_premium_pct !== undefined && a0.ecba_ser_premium_pct !== null) setEcbaSerPct(String(a0.ecba_ser_premium_pct));
        if (a0.ecba_externalities_annual !== undefined) setEcbaExtAnnual(String(a0.ecba_externalities_annual));
      }
      setMonteCarlo(mcRes.items ?? []);
      setSensitivity(sensRes.items ?? []);
      setBenchmarks(benchRes?.comparisons ?? []);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("analysis.loadError"));
    } finally {
      setLoading(false);
    }
  }, [project.id, t]);

  useEffect(() => {
    void load();
  }, [load]);

  async function handleCalculate(overrides?: Record<string, unknown>) {
    setCalculating(true);
    try {
      const payload: Record<string, unknown> = {
        terminal_value_method: terminalMethod,
        perpetuity_growth_rate: parseFloat(perpetuityG) || 2.5,
        exit_ebitda_multiple: parseFloat(exitMult) || 5.0,
        project_mode: project.project_mode || "greenfield",
        fx_revenue_share_pct: parseFloat(fxRevPct) || 0,
        fx_capex_share_pct: parseFloat(fxCapexPct) || 50,
        fx_opex_share_pct: parseFloat(fxOpexPct) || 25,
        fx_debt_share_pct: parseFloat(fxDebtPct) || 40,
        exchange_rate_local_per_usd: parseFloat(fxRateUsd) || 915,
        baseline_revenue_without_project: parseFloat(baselineRev) || 0,
        baseline_opex_without_project: parseFloat(baselineOpex) || 0,
        existing_assets_value: parseFloat(existingAssets) || 0,
        existing_debt_balance: parseFloat(existingDebt) || 0,
        ecba_externalities_annual: parseFloat(ecbaExtAnnual) || 0,
        ...(ecbaScf.trim() ? { ecba_scf: parseFloat(ecbaScf) } : {}),
        ...(ecbaSwr.trim() ? { ecba_swr: parseFloat(ecbaSwr) } : {}),
        ...(ecbaSerPct.trim() ? { ecba_ser_premium_pct: parseFloat(ecbaSerPct) } : {}),
        ...(overrides ?? {}),
      };
      await analysisApi.calculateIndicators(project.id, payload);
      toast.success(t("analysis.calculateSuccess"));
      void load();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("analysis.calculateError"));
    } finally {
      setCalculating(false);
    }
  }

  async function handleMonteCarlo() {
    setCalculating(true);
    try {
      const cap = isAdmin ? 50000 : mcIterationsMax;
      const iterations = Math.max(1000, Math.min(cap, parseInt(mcIterations, 10) || 10000));
      await analysisApi.runMonteCarlo(project.id, { iterations, distribution: mcDistribution });
      toast.success(t("analysis.monteCarloSuccess"));
      void load();
      setSection("risk");
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("analysis.monteCarloError"));
    } finally {
      setCalculating(false);
    }
  }

  async function handleSensitivity() {
    setRunningSensitivity(true);
    try {
      await analysisApi.runSensitivity(project.id);
      toast.success(t("analysis.sensitivitySuccess"));
      void load();
      setSection("risk");
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("analysis.sensitivityError"));
    } finally {
      setRunningSensitivity(false);
    }
  }

  async function handleScenarios() {
    setRunningScenarios(true);
    try {
      const result = await analysisApi.runScenarios(project.id);
      setScenarios(result);
      toast.success(t("analysis.scenariosSuccess"));
      setSection("risk");
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("analysis.scenariosError"));
    } finally {
      setRunningScenarios(false);
    }
  }

  async function handleExport(analysisId?: string) {
    try {
      const { blob, filename } = await analysisApi.exportIndicators(project.id, analysisId, locale);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("analysis.exportError"));
    }
  }

  const latest = analyses[0];
  const summaryEntries = useMemo(
    () => (latest ? getSummaryEntries(latest.indicators) : []),
    [latest],
  );
  const groupedIndicators = useMemo(
    () => (latest ? groupIndicatorsByCategory(latest.indicators) : {}),
    [latest],
  );
  const indicatorCount = latest
    ? (latest.indicators_count ?? getIndicatorItems(latest.indicators).length)
    : 0;

  const vuiffSummary = useMemo(() => {
    const s = latest?.indicators?.summary ?? {};
    const score = typeof s.vuiff_score === "number" ? s.vuiff_score : null;
    if (score === null && typeof s.mirr !== "number" && typeof s.llcr !== "number") {
      return null;
    }
    return {
      score,
      rating: typeof s.vuiff_rating === "string" ? s.vuiff_rating : null,
      decision: typeof s.vuiff_recommendation === "string" ? s.vuiff_recommendation : null,
      viriClass: typeof s.viri_class === "string" ? s.viri_class : null,
      viriGate: typeof s.viri_gate === "string" ? s.viri_gate : null,
      mirr: typeof s.mirr === "number" ? s.mirr : null,
      llcr: typeof s.llcr === "number" ? s.llcr : null,
      icrMin: typeof s.icr_min === "number" ? s.icr_min : null,
      debtCapacity: typeof s.debt_capacity === "number" ? s.debt_capacity : null,
      collateralCoverage:
        typeof s.collateral_coverage === "number" ? s.collateral_coverage : null,
    };
  }, [latest]);

  const pppCbaSummary = useMemo(() => {
    const s = latest?.indicators?.summary ?? {};
    const isPpp = Boolean(
      s.is_public_ppp ||
        project.promoter_type === "government_public" ||
        project.promoter_type === "ppp_concession",
    );
    const constrYrs = Number(s.construction_years ?? 0);
    const vgf = Number(s.vgf_grant_amount ?? 0);
    const hasVfm = s.vfm_savings_pct !== undefined && s.vfm_savings_pct !== null;
    if (!isPpp && constrYrs <= 0 && vgf <= 0 && !hasVfm) return null;
    return {
      enpv: typeof s.enpv === "number" ? s.enpv : null,
      eirr: typeof s.eirr === "number" ? s.eirr : null,
      bcr: typeof s.bcr === "number" ? s.bcr : null,
      vfm: typeof s.vfm_savings_pct === "number" ? s.vfm_savings_pct : null,
      vgf,
      netPrivate:
        typeof s.net_private_investment === "number"
          ? s.net_private_investment
          : Math.max(0, Number(s.initial_investment ?? 0) - vgf),
      constructionYears: constrYrs,
    };
  }, [latest, project.promoter_type]);

  const sections: ProjectSection[] = useMemo(
    () => [
      { id: "summary", label: t("projectTabs.overview"), count: indicatorCount || undefined },
      {
        id: "risk",
        label: locale === "en" ? "Risk & scenarios" : "Risco & cenários",
        count:
          monteCarlo.length + sensitivity.length + (scenarios ? 1 : 0) || undefined,
      },
      {
        id: "detail",
        label: locale === "en" ? "Tables" : "Tabelas",
        count:
          (latest?.cash_flows?.years?.length ? 1 : 0) + (benchmarks.length ? 1 : 0) || undefined,
      },
    ],
    [t, locale, indicatorCount, monteCarlo.length, sensitivity.length, scenarios, latest, benchmarks.length],
  );

  if (loading) return <PageLoader />;

  return (
    <div className="space-y-4">
      {canRun ? (
        <Card variant="panel" className="!p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <Button onClick={() => void handleCalculate()} loading={calculating} size="sm">
                <Play className="h-4 w-4" /> {t("analysis.calculate")}
              </Button>
              {latest ? (
                <Button variant="outline" size="sm" onClick={() => void handleExport(latest.id)}>
                  <Download className="h-4 w-4" /> {t("analysis.exportExcel")}
                </Button>
              ) : null}
            </div>
            <button
              type="button"
              onClick={() => setShowAdvancedControls((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-200 bg-white px-3 py-1.5 text-xs font-medium text-zinc-700 hover:bg-zinc-50 transition"
            >
              {showAdvancedControls ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
              <span>
                {locale === "en"
                  ? "Advanced Tools (Monte Carlo, Sensitivity, Scenarios)"
                  : "Ferramentas Avançadas (Monte Carlo, Sensibilidade, Cenários)"}
              </span>
            </button>
          </div>

          {showAdvancedControls ? (
            <div className="mt-3 space-y-3 border-t border-zinc-100 pt-3">
              <div className="flex flex-wrap items-end gap-2">
                <div className="flex flex-col gap-1">
                  <label className="text-[11px] font-medium text-zinc-600">
                    {locale === "en" ? "Terminal Value" : "Valor Terminal (DCF)"}
                  </label>
                  <select
                    value={terminalMethod}
                    onChange={(e) => setTerminalMethod(e.target.value as "salvage" | "gordon_growth" | "exit_multiple")}
                    className="h-9 rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-800 focus:border-zinc-400 focus:outline-none"
                  >
                    <option value="salvage">
                      {locale === "en" ? "Salvage Value (Legal/PGC)" : "Valor Residual (Contab.)"}
                    </option>
                    <option value="gordon_growth">Gordon Growth (g%)</option>
                    <option value="exit_multiple">
                      {locale === "en" ? "Exit Multiple (EV/EBITDA)" : "Múltiplo Saída (EV/EBITDA)"}
                    </option>
                  </select>
                </div>
                {terminalMethod === "gordon_growth" ? (
                  <Input
                    label={locale === "en" ? "Perpetuity g (%)" : "Cresc. Perpétuo g (%)"}
                    type="number"
                    step="0.5"
                    min={0}
                    max={8}
                    value={perpetuityG}
                    onChange={(e) => setPerpetuityG(e.target.value)}
                    className="w-28"
                  />
                ) : null}
                {terminalMethod === "exit_multiple" ? (
                  <Input
                    label="EV/EBITDA (x)"
                    type="number"
                    step="0.5"
                    min={1}
                    max={20}
                    value={exitMult}
                    onChange={(e) => setExitMult(e.target.value)}
                    className="w-28"
                  />
                ) : null}
                {monteCarloAllowed ? (
                  <>
                    <Input
                      label={t("analysis.mcIterations")}
                      type="number"
                      min={1000}
                      max={isAdmin ? 50000 : mcIterationsMax}
                      value={mcIterations}
                      onChange={(e) => setMcIterations(e.target.value)}
                      className="w-28"
                    />
                    <div className="flex flex-col gap-1">
                      <label className="text-[11px] font-medium text-zinc-600">
                        {locale === "en" ? "Distribution" : "Distribuição"}
                      </label>
                      <select
                        value={mcDistribution}
                        onChange={(e) => setMcDistribution(e.target.value as "normal" | "triangular" | "correlated_normal")}
                        className="h-9 rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-800 focus:border-zinc-400 focus:outline-none"
                      >
                        <option value="normal">{locale === "en" ? "Independent Normal" : "Normal Independente"}</option>
                        <option value="triangular">Triangular (PERT)</option>
                        <option value="correlated_normal">
                          {locale === "en" ? "Correlated (Cholesky 3×3)" : "Correlacionada (Cholesky)"}
                        </option>
                      </select>
                    </div>
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => void handleMonteCarlo()}
                      loading={calculating}
                    >
                      <BarChart3 className="h-4 w-4" /> Monte Carlo
                    </Button>
                  </>
                ) : null}
                {sensitivityAllowed ? (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => void handleSensitivity()}
                    loading={runningSensitivity}
                  >
                    <TrendingUp className="h-4 w-4" /> Sensibilidade
                  </Button>
                ) : null}
                {sensitivityAllowed ? (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => void handleScenarios()}
                    loading={runningScenarios}
                  >
                    Cenários ±
                  </Button>
                ) : null}
              </div>
              {!monteCarloAllowed || !sensitivityAllowed ? (
                <p className="text-xs text-amber-700">
                  {locale === "en"
                    ? "Some risk tools require a higher plan."
                    : "Algumas ferramentas de risco exigem um plano superior."}{" "}
                  <a href="/planos" className="underline">
                    /planos
                  </a>
                </p>
              ) : null}
              <div className="border border-[var(--border-subtle)] bg-[var(--surface-muted)]/35 p-3">
                <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-zinc-600 dark:text-zinc-400">
                  {locale === "en"
                    ? "VIM-2 Parameters: COMFAR FX Split, ECBA Shadow Prices & Brownfield Expansion"
                    : "Parâmetros VIM-2: Split Cambial COMFAR, Preços-Sombra ECBA & Expansão Brownfield"}
                </p>
                <div className="grid gap-2.5 sm:grid-cols-3 lg:grid-cols-5">
                  <Input
                    label="Receita FX (%)"
                    type="number"
                    min={0}
                    max={100}
                    value={fxRevPct}
                    onChange={(e) => setFxRevPct(e.target.value)}
                  />
                  <Input
                    label="CAPEX FX (%)"
                    type="number"
                    min={0}
                    max={100}
                    value={fxCapexPct}
                    onChange={(e) => setFxCapexPct(e.target.value)}
                  />
                  <Input
                    label="OPEX FX (%)"
                    type="number"
                    min={0}
                    max={100}
                    value={fxOpexPct}
                    onChange={(e) => setFxOpexPct(e.target.value)}
                  />
                  <Input
                    label="Dívida FX (%)"
                    type="number"
                    min={0}
                    max={100}
                    value={fxDebtPct}
                    onChange={(e) => setFxDebtPct(e.target.value)}
                  />
                  <Input
                    label="Câmbio (/USD)"
                    type="number"
                    min={1}
                    value={fxRateUsd}
                    onChange={(e) => setFxRateUsd(e.target.value)}
                  />
                  <Input
                    label="ECBA SCF (0.5-1.2)"
                    type="number"
                    step="0.01"
                    placeholder="Auto"
                    value={ecbaScf}
                    onChange={(e) => setEcbaScf(e.target.value)}
                  />
                  <Input
                    label="ECBA SWR (0.3-1.2)"
                    type="number"
                    step="0.01"
                    placeholder="Auto"
                    value={ecbaSwr}
                    onChange={(e) => setEcbaSwr(e.target.value)}
                  />
                  <Input
                    label="Prémio SER (%)"
                    type="number"
                    step="0.5"
                    placeholder="Auto"
                    value={ecbaSerPct}
                    onChange={(e) => setEcbaSerPct(e.target.value)}
                  />
                  <Input
                    label="Externalidades/Ano"
                    type="number"
                    value={ecbaExtAnnual}
                    onChange={(e) => setEcbaExtAnnual(e.target.value)}
                  />
                  {project.project_mode === "expansion_modernization" ? (
                    <>
                      <Input
                        label="Receita Sem Proj."
                        type="number"
                        min={0}
                        value={baselineRev}
                        onChange={(e) => setBaselineRev(e.target.value)}
                      />
                      <Input
                        label="OPEX Sem Proj."
                        type="number"
                        min={0}
                        value={baselineOpex}
                        onChange={(e) => setBaselineOpex(e.target.value)}
                      />
                      <Input
                        label="Activos Existentes"
                        type="number"
                        min={0}
                        value={existingAssets}
                        onChange={(e) => setExistingAssets(e.target.value)}
                      />
                      <Input
                        label="Dívida Existente"
                        type="number"
                        min={0}
                        value={existingDebt}
                        onChange={(e) => setExistingDebt(e.target.value)}
                      />
                    </>
                  ) : null}
                </div>
              </div>
              <SectorDriversPanel
                projectId={project.id}
                sector={project.sector}
                country={project.country}
                currency={project.currency}
                locale={locale}
                calculating={calculating}
                initialAssumptions={latest?.assumptions ?? null}
                onApply={handleCalculate}
              />
            </div>
          ) : null}
        </Card>
      ) : (
        <ProjectCallout variant="info">
          {locale === "en"
            ? "You have view-only access. Financial analysis runs are performed by the project owner."
            : "Tem acesso de visualização. As análises financeiras são executadas pelo proprietário do projecto."}
        </ProjectCallout>
      )}

      <ProjectSectionNav sections={sections} active={section} onChange={setSection} />

      {section === "summary" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow={t("projectTabs.analysis")}
            title={t("analysis.summaryTitle")}
            description={
              latest
                ? t("analysis.summaryDesc", { count: indicatorCount })
                : t("analysis.summaryDescEmpty")
            }
          />
          {!latest ? (
            <EmptyState
              compact
              title={t("analysis.empty")}
              description={t("analysis.emptyDescription")}
              action={
                canRun ? (
                  <Button size="sm" onClick={() => void handleCalculate()} loading={calculating}>
                    <Play className="h-4 w-4" /> {t("analysis.calculate")}
                  </Button>
                ) : undefined
              }
            />
          ) : (
            <>
              {(() => {
                const s = latest.indicators?.summary ?? {};
                const viable = Boolean(s.is_viable);
                const vplVal = typeof s.vpl === "number" ? s.vpl : null;
                const tirVal = typeof s.tir === "number" ? s.tir : null;
                const paybackVal = typeof s.payback_years === "number" ? s.payback_years : null;
                return (
                  <div
                    className={cn(
                      "mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border px-4 py-3",
                      viable
                        ? "border-emerald-200 bg-emerald-50/70 text-emerald-950"
                        : "border-amber-200 bg-amber-50/70 text-amber-950",
                    )}
                  >
                    <div className="space-y-0.5">
                      <p className="text-xs font-bold uppercase tracking-wider">
                        {viable
                          ? locale === "en"
                            ? "Executive Verdict: Financially Viable ✓"
                            : "Semáforo Executivo: Projecto Financeiramente Viável ✓"
                          : locale === "en"
                            ? "Executive Verdict: Requires Cost / Revenue Calibration"
                            : "Semáforo Executivo: Requer Calibração de Custos ou Receitas"}
                      </p>
                      <p className="text-sm">
                        {locale === "en"
                          ? `Net Value (NPV): ${vplVal != null ? formatIndicatorValue(vplVal, project.currency, intlLocale) : "—"} · IRR: ${tirVal != null ? `${tirVal.toFixed(1)}%` : "—"} · Payback: ${paybackVal != null ? `${paybackVal.toFixed(1)} yrs` : "—"}.`
                          : `Cria ${vplVal != null ? formatIndicatorValue(vplVal, project.currency, intlLocale) : "—"} de valor líquido (VPL), gera TIR de ${tirVal != null ? `${tirVal.toFixed(1)}%` : "—"} ao ano e recupera o capital em ${paybackVal != null ? `${paybackVal.toFixed(1)} anos` : "—"}.`}
                      </p>
                    </div>
                    <Badge variant={viable ? "success" : "default"}>
                      {viable ? (locale === "en" ? "Bank-Ready" : "Pronto para Dossier") : locale === "en" ? "Review Drivers" : "Ajustar Premissas"}
                    </Badge>
                  </div>
                );
              })()}

              <ExecutiveKpiDashboard
                projectName={project.name}
                sector={project.sector}
                currency={project.currency}
                analysis={latest}
                locale={locale}
                intlLocale={intlLocale}
              />

              <div className="mb-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
                {summaryEntries.map(({ key, label, value }, index) => {
                  const helpText = (locale === "en" ? INDICATOR_HELP_EN : INDICATOR_HELP_PT)[key];
                  return (
                    <article
                      key={key}
                      className="va-project-stat va-project-stat--0 rounded-xl p-3.5"
                      style={{
                        borderLeftColor: SUMMARY_ACCENTS[index % SUMMARY_ACCENTS.length],
                        animationDelay: `${index * 100}ms`,
                      }}
                    >
                      <div className="flex items-center justify-between gap-1">
                        <p className="text-[10px] font-semibold uppercase tracking-wide text-zinc-500">
                          {label}
                        </p>
                        {helpText ? (
                          <span title={helpText} className="cursor-help text-zinc-400 hover:text-zinc-700">
                            <HelpCircle className="h-3.5 w-3.5" />
                          </span>
                        ) : null}
                      </div>
                    <p className="mt-1 text-xl font-bold tabular-nums text-zinc-900">
                      {key === "is_viable" ? (
                        <Badge variant={value ? "success" : "default"}>
                          {value ? t("common.yes") : t("common.no")}
                        </Badge>
                      ) : key === "vpl" || key === "initial_investment" ? (
                        formatIndicatorValue(value as number, project.currency, intlLocale)
                      ) : key === "tir" ||
                          key === "roi" ||
                          key === "roe" ||
                          key === "ebitda_margin" ||
                          key === "discount_rate" ? (
                        formatIndicatorValue(value as number | null, "%", intlLocale)
                      ) : key === "payback_years" || key === "horizon_years" ? (
                        formatIndicatorValue(
                          value as number | null,
                          locale === "en" ? "years" : "anos",
                          intlLocale,
                        )
                      ) : (
                        formatNumber(value as number | string | null, undefined, intlLocale)
                      )}
                    </p>
                  </article>
                  );
                })}
              </div>

              {vuiffSummary ? (
                <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50/40 p-4">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-[10px] font-bold uppercase tracking-wider text-amber-900">
                        {locale === "en"
                          ? "Viabiliza+ Africa Universal Feasibility Index (VUIFF v1.0)"
                          : "Índice Universal de Viabilidade VUIFF v1.0 (0–100)"}
                      </p>
                      <p className="text-xs text-zinc-600">
                        {locale === "en"
                          ? "8-pillar institutional appraisal (IFC / World Bank / AfDB / UNIDO) with MIRR, LLCR, ICR & Debt Capacity"
                          : "Avaliação institucional em 8 pilares (IFC / Banco Mundial / AfDB / UNIDO) com MIRR, LLCR, ICR & Capacidade de Dívida"}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      {vuiffSummary.score !== null ? (
                        <Badge variant={vuiffSummary.score >= 70 ? "success" : "default"}>
                          {vuiffSummary.viriClass ? `VIRI® ${vuiffSummary.viriClass} · ` : ""}
                          Score {vuiffSummary.score.toFixed(1)}/100 · {vuiffSummary.rating ?? "—"}
                        </Badge>
                      ) : null}
                      {vuiffSummary.decision ? (
                        <Badge variant="default">{vuiffSummary.decision}</Badge>
                      ) : null}
                    </div>
                  </div>
                  <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
                    <article className="rounded-lg border border-amber-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        MIRR (TIR Modificada)
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {formatIndicatorValue(vuiffSummary.mirr, "%", intlLocale)}
                      </p>
                    </article>
                    <article className="rounded-lg border border-amber-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        LLCR (Loan Life)
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {vuiffSummary.llcr !== null
                          ? `${formatNumber(vuiffSummary.llcr, "x", intlLocale)}`
                          : "—"}
                      </p>
                    </article>
                    <article className="rounded-lg border border-amber-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        ICR Mín. (EBIT/Juros)
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {vuiffSummary.icrMin !== null
                          ? `${formatNumber(vuiffSummary.icrMin, "x", intlLocale)}`
                          : "—"}
                      </p>
                    </article>
                    <article className="rounded-lg border border-amber-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        {locale === "en" ? "Debt Capacity (1.25x)" : "Capacidade Máx. Dívida"}
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {formatIndicatorValue(
                          vuiffSummary.debtCapacity,
                          project.currency,
                          intlLocale,
                        )}
                      </p>
                    </article>
                    <article className="rounded-lg border border-amber-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        {locale === "en" ? "Collateral Coverage" : "Cobertura Garantias"}
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {vuiffSummary.collateralCoverage !== null
                          ? `${formatNumber(vuiffSummary.collateralCoverage, "x", intlLocale)}`
                          : "—"}
                      </p>
                    </article>
                  </div>
                </div>
              ) : null}

              {pppCbaSummary ? (
                <div className="mb-4 rounded-xl border border-teal-200 bg-teal-50/50 p-4">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-[10px] font-bold uppercase tracking-wider text-teal-800">
                        {locale === "en"
                          ? "Public Infrastructure · PPP & Social CBA"
                          : "Infraestruturas Públicas · PPP & Análise Custo-Benefício (CBA)"}
                      </p>
                      <p className="text-xs text-zinc-600">
                        {locale === "en"
                          ? "AfDB / World Bank economic appraisal (10% social rate), Value for Money vs PSC, and VGF phasing"
                          : "Avaliação económica AfDB / Banco Mundial (taxa social 10%), VfM vs PSC, subvenção VGF e faseamento EPC"}
                      </p>
                    </div>
                    <Badge variant="success">
                      {pppCbaSummary.constructionYears > 0
                        ? `${pppCbaSummary.constructionYears} ${locale === "en" ? "yr EPC" : "ano(s) EPC"}`
                        : "CBA Social 10%"}
                    </Badge>
                  </div>
                  <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
                    <article className="rounded-lg border border-teal-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        ENPV (VAL Social)
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {formatIndicatorValue(pppCbaSummary.enpv, project.currency, intlLocale)}
                      </p>
                    </article>
                    <article className="rounded-lg border border-teal-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        EIRR (TIR Económica)
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {formatIndicatorValue(pppCbaSummary.eirr, "%", intlLocale)}
                      </p>
                    </article>
                    <article className="rounded-lg border border-teal-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        {locale === "en" ? "BCR Ratio" : "Rácio BCR"}
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {formatNumber(pppCbaSummary.bcr, "x", intlLocale)}
                      </p>
                    </article>
                    <article className="rounded-lg border border-teal-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        Value for Money (VfM)
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {pppCbaSummary.vfm !== null
                          ? `${formatNumber(pppCbaSummary.vfm, "%", intlLocale)} vs PSC`
                          : "—"}
                      </p>
                    </article>
                    <article className="rounded-lg border border-teal-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        {locale === "en" ? "VGF Grant / Net Private" : "Subvenção VGF / Cap. Líquido"}
                      </p>
                      <p className="mt-1 text-sm font-bold tabular-nums text-zinc-900">
                        {formatIndicatorValue(pppCbaSummary.vgf, project.currency, intlLocale)}
                      </p>
                      <p className="text-[10px] text-zinc-500">
                        {locale === "en" ? "Private:" : "Privado:"}{" "}
                        {formatIndicatorValue(pppCbaSummary.netPrivate, project.currency, intlLocale)}
                      </p>
                    </article>
                  </div>
                </div>
              ) : null}

              {latest?.cash_flows ? (
                <div className="mb-4">
                  <VimDepthSummary
                    currency={project.currency}
                    expansion={latest.cash_flows.expansion_summary}
                    dualCurrency={latest.cash_flows.dual_currency_summary}
                    ecba={latest.cash_flows.ecba_summary}
                  />
                </div>
              ) : null}

              {latest?.indicators?.summary &&
              (latest.indicators.summary.dcf_enterprise_value !== undefined ||
                latest.indicators.summary.expanded_npv !== undefined) ? (
                <div className="mb-4 rounded-xl border border-amber-200/80 bg-gradient-to-br from-slate-50 to-amber-50/30 p-4">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-wide text-slate-900">
                        {locale === "en"
                          ? "DCF Valuation & Black-Scholes Real Options"
                          : "Valuation DCF & Opções Reais (Black-Scholes)"}
                      </p>
                      <p className="text-[11px] text-slate-600">
                        {locale === "en"
                          ? "Enterprise Value, Equity Value and strategic option flexibility (Expand, Defer, Abandon)"
                          : "Enterprise Value, Equity Value e valor estratégico de flexibilidade (Expandir, Diferir, Abandonar)"}
                      </p>
                    </div>
                    <Badge variant="info">
                      {String(latest.indicators.summary.terminal_value_method || "salvage").toUpperCase()}
                    </Badge>
                  </div>
                  <div className="grid gap-3 sm:grid-cols-4">
                    <div className="rounded-lg border border-slate-200 bg-white p-3">
                      <p className="text-[11px] font-medium uppercase text-slate-500">Enterprise Value (DCF)</p>
                      <p className="mt-1 text-base font-bold text-slate-900 tabular-nums">
                        {formatIndicatorValue(
                          Number(latest.indicators.summary.dcf_enterprise_value ?? 0),
                          project.currency,
                          intlLocale,
                        )}
                      </p>
                      <p className="mt-1 text-[11px] text-slate-500">
                        TV:{" "}
                        {formatIndicatorValue(
                          Number(latest.indicators.summary.terminal_value ?? 0),
                          project.currency,
                          intlLocale,
                        )}
                      </p>
                    </div>
                    <div className="rounded-lg border border-slate-200 bg-white p-3">
                      <p className="text-[11px] font-medium uppercase text-slate-500">Equity Value (DCF)</p>
                      <p className="mt-1 text-base font-bold text-slate-900 tabular-nums">
                        {formatIndicatorValue(
                          Number(latest.indicators.summary.equity_value_dcf ?? 0),
                          project.currency,
                          intlLocale,
                        )}
                      </p>
                      <p className="mt-1 text-[11px] text-slate-500">
                        {locale === "en" ? "Net of initial debt" : "Líquido da dívida inicial"}
                      </p>
                    </div>
                    <div className="rounded-lg border border-amber-200 bg-amber-50/40 p-3">
                      <p className="text-[11px] font-medium uppercase text-amber-900">
                        {locale === "en" ? "Expanded NPV (ROV)" : "VPL Expandido (ROV)"}
                      </p>
                      <p className="mt-1 text-base font-bold text-amber-950 tabular-nums">
                        {formatIndicatorValue(
                          Number(latest.indicators.summary.expanded_npv ?? 0),
                          project.currency,
                          intlLocale,
                        )}
                      </p>
                      <p className="mt-1 text-[11px] text-amber-800">
                        {locale === "en" ? "NPV + Strategic Options" : "VPL Base + Opções Reais"}
                      </p>
                    </div>
                    <div className="rounded-lg border border-slate-200 bg-white p-3">
                      <p className="text-[11px] font-medium uppercase text-slate-500">
                        {locale === "en" ? "Real Options Breakdown" : "Prémios Black-Scholes"}
                      </p>
                      <div className="mt-1 space-y-0.5 text-[11px] text-slate-700 tabular-nums">
                        <div className="flex justify-between">
                          <span>{locale === "en" ? "Expand Call:" : "Expansão (Call):"}</span>
                          <span className="font-semibold">
                            {formatIndicatorValue(
                              Number(latest.indicators.summary.real_options_expand ?? 0),
                              project.currency,
                              intlLocale,
                            )}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span>{locale === "en" ? "Defer Option:" : "Diferimento:"}</span>
                          <span className="font-semibold">
                            {formatIndicatorValue(
                              Number(latest.indicators.summary.real_options_defer ?? 0),
                              project.currency,
                              intlLocale,
                            )}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span>{locale === "en" ? "Abandon Put:" : "Abandono (Put):"}</span>
                          <span className="font-semibold">
                            {formatIndicatorValue(
                              Number(latest.indicators.summary.real_options_abandon ?? 0),
                              project.currency,
                              intlLocale,
                            )}
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              ) : null}

              {latest?.indicators?.legal_depreciation_schedule?.classes?.length ? (
                <div className="mb-4 rounded-xl border border-emerald-200/80 bg-emerald-50/30 p-4">
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-wide text-emerald-900">
                        {(project.country || "AO").toUpperCase() === "AO"
                          ? locale === "en"
                            ? "Statutory Depreciation & Amortization Schedule (DP 207/15 Angola)"
                            : "Mapa Legal de Reintegrações & Amortizações (DP 207/15 Angola)"
                          : locale === "en"
                            ? `Statutory Depreciation & Amortization Schedule (${project.country || "SADC"} / IAS 16)`
                            : `Mapa Legal de Reintegrações & Amortizações (${project.country || "SADC"} / IAS 16)`}
                      </p>
                      <p className="text-[11px] text-emerald-800">
                        {locale === "en"
                          ? (latest.indicators.legal_depreciation_schedule.statute_en || latest.indicators.legal_depreciation_schedule.statute)
                          : (latest.indicators.legal_depreciation_schedule.statute_pt || latest.indicators.legal_depreciation_schedule.statute)}
                      </p>
                    </div>
                    <Badge variant="success">
                      {latest.indicators.legal_depreciation_schedule.effective_annual_rate_pct.toFixed(2)}%{" "}
                      {locale === "en" ? "/ yr" : "/ ano"} ·{" "}
                      {latest.indicators.legal_depreciation_schedule.weighted_useful_life_years.toFixed(1)}{" "}
                      {locale === "en" ? "yrs" : "anos"}
                    </Badge>
                  </div>
                  <LegalDepreciationChart
                    schedule={latest.indicators.legal_depreciation_schedule}
                    currency={project.currency}
                    locale={locale}
                  />
                  <div className="overflow-x-auto rounded-lg border border-emerald-100 bg-white">
                    <table className="w-full text-xs">
                      <thead className="bg-zinc-50 text-left text-[10px] uppercase text-zinc-500">
                        <tr>
                          <th className="p-2">{locale === "en" ? "Asset Class" : "Classe Legal"}</th>
                          <th className="p-2 text-right">{locale === "en" ? "Rate" : "Taxa"}</th>
                          <th className="p-2 text-right">{locale === "en" ? "Life" : "Vida Útil"}</th>
                          <th className="p-2 text-right">{locale === "en" ? "Gross CAPEX" : "Valor Bruto"}</th>
                          <th className="p-2 text-right">{locale === "en" ? "Annual Quota" : "Quota Anual"}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {latest.indicators.legal_depreciation_schedule.classes.map((cls) => (
                          <tr key={cls.code} className="border-t border-zinc-100">
                            <td className="p-2 font-medium text-zinc-800">
                              <span className="mr-1.5 font-mono text-[10px] text-zinc-400">{cls.pgc_account}</span>
                              {locale === "en" ? (cls.label_en || cls.label) : (cls.label_pt || cls.label)}
                            </td>
                            <td className="p-2 text-right tabular-nums">{cls.rate_pct.toFixed(2)}%</td>
                            <td className="p-2 text-right tabular-nums">
                              {cls.depreciable ? `${cls.useful_life_years} ${locale === "en" ? "yrs" : "a"}` : "—"}
                            </td>
                            <td className="p-2 text-right tabular-nums">
                              {formatIndicatorValue(cls.gross_value_base, project.currency, intlLocale)}
                            </td>
                            <td className="p-2 text-right font-semibold tabular-nums text-emerald-800">
                              {formatIndicatorValue(cls.annual_depreciation_base, project.currency, intlLocale)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : null}

              {latest?.indicators?.cost_center_analytics?.centers?.length ? (
                <div className="mb-4 rounded-xl border border-slate-200 bg-slate-50/60 p-4">
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-900">
                      {locale === "en"
                        ? "Analytical Accounting — Cost Centers & Contribution Margin"
                        : "Contabilidade Analítica — Centros de Custos & Margem de Contribuição"}
                    </p>
                    <div className="flex flex-wrap gap-2 text-[11px] font-semibold">
                      <Badge variant="info">
                        {locale === "en" ? "Direct OPEX:" : "Custos Directos:"}{" "}
                        {latest.indicators.cost_center_analytics.direct_share_pct.toFixed(1)}%
                      </Badge>
                      <Badge variant="default">
                        {locale === "en" ? "Contribution Margin:" : "Margem Contribuição:"}{" "}
                        {latest.indicators.cost_center_analytics.contribution_margin_pct.toFixed(1)}%
                      </Badge>
                    </div>
                  </div>
                  <CostCenterBreakdownChart
                    analytics={latest.indicators.cost_center_analytics}
                    currency={project.currency}
                    locale={locale}
                  />
                  <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
                    <table className="w-full text-xs">
                      <thead className="bg-zinc-50 text-left text-[10px] uppercase text-zinc-500">
                        <tr>
                          <th className="p-2">{locale === "en" ? "Cost Center" : "Centro de Custos"}</th>
                          <th className="p-2">{locale === "en" ? "Nature" : "Natureza"}</th>
                          <th className="p-2 text-right">CAPEX</th>
                          <th className="p-2 text-right">CAPEX %</th>
                          <th className="p-2 text-right">{locale === "en" ? "Annual OPEX" : "OPEX Anual"}</th>
                          <th className="p-2 text-right">OPEX %</th>
                        </tr>
                      </thead>
                      <tbody>
                        {latest.indicators.cost_center_analytics.centers.map((cc) => (
                          <tr key={cc.code} className="border-t border-zinc-100">
                            <td className="p-2 font-medium text-zinc-800">
                              {locale === "en" ? (cc.label_en || cc.label) : (cc.label_pt || cc.label)}
                            </td>
                            <td className="p-2 text-zinc-500">
                              {locale === "en" ? (cc.nature_label_en || cc.nature_label) : (cc.nature_label_pt || cc.nature_label)}
                            </td>
                            <td className="p-2 text-right tabular-nums">
                              {formatIndicatorValue(cc.capex_base, project.currency, intlLocale)}
                            </td>
                            <td className="p-2 text-right tabular-nums text-zinc-500">{cc.capex_share_pct.toFixed(1)}%</td>
                            <td className="p-2 text-right tabular-nums">
                              {formatIndicatorValue(cc.opex_base, project.currency, intlLocale)}
                            </td>
                            <td className="p-2 text-right font-semibold tabular-nums text-slate-800">
                              {cc.opex_share_pct.toFixed(1)}%
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : null}

              <KpiDimensionShowcase
                groupedIndicators={groupedIndicators}
                totalCount={indicatorCount}
                currency={project.currency}
                locale={locale}
                intlLocale={intlLocale}
              />
            </>
          )}
        </Card>
      ) : null}

      {section === "risk" ? (
        <div className="space-y-4">
          <div className="grid gap-4 xl:grid-cols-2">
            {scenarios ? <ScenarioCompareChart data={scenarios} locale={locale} /> : null}
            {monteCarlo.length > 0 ? <MonteCarloChart runs={monteCarlo} /> : null}
          </div>
        <div className="grid gap-4 xl:grid-cols-2">
          {scenarios ? (
            <Card variant="panel">
              <CardHeader
                title={t("analysis.scenariosTitle")}
                description={t("analysis.scenariosDesc")}
              />
              <div className="grid gap-3 sm:grid-cols-3 xl:grid-cols-1 2xl:grid-cols-3">
                {scenarios.scenarios.map((scenario) => (
                  <div
                    key={scenario.code}
                    className={cn(
                      "rounded-xl border p-4",
                      scenario.code === "optimistic"
                        ? "border-emerald-200 bg-emerald-50/60"
                        : scenario.code === "pessimistic" || scenario.code === "conservative"
                          ? "border-amber-200 bg-amber-50/60"
                          : "border-zinc-200 bg-white",
                    )}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-semibold">{scenario.label}</p>
                      {scenario.revenue_growth_rate ? (
                        <span className="rounded-full bg-zinc-100 px-2 py-0.5 text-[10px] font-medium text-zinc-600">
                          +{scenario.revenue_growth_rate}% / Infl. {scenario.inflation_rate ?? "—"}%
                        </span>
                      ) : null}
                    </div>
                    <p className="mt-2 text-xl font-bold">
                      {formatIndicatorValue(scenario.npv, project.currency, intlLocale)}
                    </p>
                    <p className="text-xs text-zinc-500">VPL (VAL)</p>
                    <p className="mt-2 text-sm">
                      TIR:{" "}
                      {scenario.irr !== null
                        ? formatIndicatorValue(scenario.irr, "%", intlLocale)
                        : "—"}
                    </p>
                    <p className="text-sm">
                      Payback:{" "}
                      {scenario.payback_years !== null
                        ? formatIndicatorValue(
                            scenario.payback_years,
                            locale === "en" ? "years" : "anos",
                            intlLocale,
                          )
                        : "—"}
                    </p>
                    {scenario.dscr_min != null ? (
                      <p className="mt-1 text-xs font-medium text-zinc-600">
                        DSCR mín.:{" "}
                        <span
                          className={
                            scenario.dscr_min > 1.25
                              ? "font-semibold text-emerald-700"
                              : "font-semibold text-amber-700"
                          }
                        >
                          {formatNumber(scenario.dscr_min, "x", intlLocale)}
                        </span>{" "}
                        <span className="text-[10px] text-zinc-400">(meta &gt; 1,25x)</span>
                      </p>
                    ) : null}
                  </div>
                ))}
              </div>
            </Card>
          ) : (
            <Card variant="panel">
              <EmptyState
                compact
                title={locale === "en" ? "No scenarios yet" : "Sem cenários ainda"}
                description={
                  locale === "en"
                    ? "Run scenario analysis from the toolbar above."
                    : "Execute a análise de cenários na barra superior."
                }
              />
            </Card>
          )}

          {monteCarlo.length > 0 ? (
            <Card variant="panel">
              <CardHeader title={t("analysis.monteCarloTitle")} />
              {monteCarlo.map((mc) => {
                const stats = mc.results.statistics;
                const pct = mc.results.percentiles;
                const distLabel = String(mc.parameters?.distribution || "normal");
                return (
                  <div key={mc.id} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    <div className="rounded-xl border border-blue-100 bg-blue-50/40 p-4">
                      <p className="text-xs font-semibold uppercase text-blue-900">
                        {locale === "en" ? "NPV — Mean" : "VPL — Média"}
                      </p>
                      <p className="mt-1 text-2xl font-bold text-zinc-900">
                        {formatIndicatorValue(stats.mean, project.currency, intlLocale)}
                      </p>
                      <p className="mt-2 text-xs text-zinc-500">
                        P5–P95: {formatIndicatorValue(pct.p5, project.currency, intlLocale)} —{" "}
                        {formatIndicatorValue(pct.p95, project.currency, intlLocale)}
                      </p>
                    </div>
                    <div className="rounded-xl border p-4">
                      <p className="text-xs font-semibold uppercase text-zinc-600">
                        {locale === "en" ? "Median (P50)" : "Mediana (P50)"}
                      </p>
                      <p className="mt-1 text-xl font-semibold">
                        {formatIndicatorValue(pct.p50, project.currency, intlLocale)}
                      </p>
                      <p className="mt-2 text-xs text-zinc-500">
                        {locale === "en" ? "Std Dev:" : "Desvio:"}{" "}
                        {formatIndicatorValue(stats.std, project.currency, intlLocale)}
                      </p>
                    </div>
                    <div className="rounded-xl border p-4">
                      <p className="text-xs font-semibold uppercase text-zinc-600">
                        {locale === "en" ? "Prob. NPV > 0" : "Prob. VPL positivo"}
                      </p>
                      <p className="mt-1 text-xl font-semibold text-emerald-700">
                        {formatNumber(mc.results.probability_npv_positive)}%
                      </p>
                      <p className="mt-2 text-xs text-zinc-500">
                        {mc.iterations.toLocaleString(intlLocale)}{" "}
                        {locale === "en" ? "iterations" : "iterações"} · {distLabel}
                      </p>
                    </div>
                    <div className="rounded-xl border border-rose-200/80 bg-rose-50/40 p-4">
                      <p className="text-xs font-semibold uppercase text-rose-900">VaR 95% / CVaR 95%</p>
                      <p className="mt-1 text-xl font-semibold text-rose-950 tabular-nums">
                        {stats.var_95 !== undefined
                          ? formatIndicatorValue(stats.var_95, project.currency, intlLocale)
                          : formatIndicatorValue(pct.p5, project.currency, intlLocale)}
                      </p>
                      <p className="mt-2 text-xs text-rose-800 tabular-nums">
                        {locale === "en" ? "Expected Shortfall:" : "CVaR (Tail Risk):"}{" "}
                        {stats.cvar_95 !== undefined
                          ? formatIndicatorValue(stats.cvar_95, project.currency, intlLocale)
                          : "—"}
                      </p>
                    </div>
                  </div>
                );
              })}
            </Card>
          ) : null}

          {sensitivity.length > 0 ? (
            <Card variant="panel" className={scenarios && monteCarlo.length === 0 ? "" : "xl:col-span-2"}>
              <CardHeader
                title={t("analysis.sensitivityTitle")}
                description={t("analysis.sensitivityDesc")}
              />
              {sensitivity.map((s) => (
                <div key={s.id} className="space-y-2">
                  <p className="text-sm text-zinc-500">
                    VPL base: {formatIndicatorValue(s.results.base_npv, project.currency, intlLocale)}
                    {s.results.base_irr !== null
                      ? ` · TIR: ${formatIndicatorValue(s.results.base_irr, "%", intlLocale)}`
                      : ""}
                  </p>
                  <div className="space-y-2">
                    {s.results.tornado_npv.slice(0, 8).map((item) => {
                      const maxImpact = s.results.tornado_npv[0]?.impact ?? 1;
                      const width = Math.max(8, (item.impact / maxImpact) * 100);
                      return (
                        <div key={item.key} className="flex items-center gap-3 text-sm">
                          <span className="w-32 shrink-0 truncate text-zinc-600">{item.label}</span>
                          <div className="h-5 flex-1 rounded-full bg-zinc-100">
                            <div
                              className="h-full rounded-full bg-teal-500/75 transition-all"
                              style={{ width: `${width}%` }}
                            />
                          </div>
                          <span className="w-24 shrink-0 text-right text-xs font-semibold text-zinc-700">
                            {formatIndicatorValue(item.impact, project.currency, intlLocale)}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </Card>
          ) : null}

          {!scenarios && monteCarlo.length === 0 && sensitivity.length === 0 ? (
            <Card variant="panel" className="xl:col-span-2">
              <EmptyState
                compact
                title={locale === "en" ? "No risk analyses yet" : "Sem análises de risco"}
                description={
                  locale === "en"
                    ? "Use Monte Carlo, sensitivity or scenarios from the toolbar."
                    : "Use Monte Carlo, sensibilidade ou cenários na barra superior."
                }
              />
            </Card>
          ) : null}
        </div>
        </div>
      ) : null}

      {section === "detail" ? (
        <div className="grid gap-4 xl:grid-cols-2">
          {latest?.cash_flows?.years?.length ? (
            <Card variant="panel">
              <CardHeader
                title={t("analysis.cashFlowTitle")}
                description={
                  latest.cash_flows.global_investment_i0 != null
                    ? `${t("analysis.cashFlowDesc")} • I₀ = ${formatIndicatorValue(
                        latest.cash_flows.global_investment_i0,
                        project.currency,
                        intlLocale,
                      )} (CAPEX ${formatIndicatorValue(
                        latest.cash_flows.capex_initial ?? 0,
                        project.currency,
                        intlLocale,
                      )} + NFM₀ ${formatIndicatorValue(
                        latest.cash_flows.nfm_initial ?? 0,
                        project.currency,
                        intlLocale,
                      )})`
                    : t("analysis.cashFlowDesc")
                }
              />
              <ProjectScrollPanel maxHeight="max-h-[min(48vh,440px)]">
                <table className="min-w-full text-xs">
                  <thead className="sticky top-0 bg-zinc-50 text-left">
                    <tr>
                      <th className="p-2">Ano</th>
                      <th className="p-2">Receita</th>
                      <th className="p-2">OPEX</th>
                      <th className="p-2">EBITDA</th>
                      <th className="p-2">CFADS</th>
                      <th className="p-2">FCFF</th>
                      <th className="p-2">DSCR</th>
                    </tr>
                  </thead>
                  <tbody>
                    {latest.cash_flows.years.map((year, index) => {
                      const dscr = latest.cash_flows!.dscr_annual?.[index];
                      const cfads = latest.cash_flows!.cfads?.[index];
                      return (
                        <tr key={year} className="border-t border-zinc-100">
                          <td className="p-2 font-medium">
                            {year === 0 ? t("analysis.investment") : year}
                          </td>
                          <td className="p-2">
                            {formatIndicatorValue(
                              latest.cash_flows!.revenue[index],
                              project.currency,
                              intlLocale,
                            )}
                          </td>
                          <td className="p-2">
                            {formatIndicatorValue(
                              latest.cash_flows!.opex[index],
                              project.currency,
                              intlLocale,
                            )}
                          </td>
                          <td className="p-2">
                            {formatIndicatorValue(
                              latest.cash_flows!.ebitda[index],
                              project.currency,
                              intlLocale,
                            )}
                          </td>
                          <td className="p-2">
                            {cfads != null
                              ? formatIndicatorValue(cfads, project.currency, intlLocale)
                              : "—"}
                          </td>
                          <td className="p-2 font-semibold">
                            {formatIndicatorValue(
                              latest.cash_flows!.free_cash_flow[index],
                              project.currency,
                              intlLocale,
                            )}
                          </td>
                          <td className="p-2 font-medium">
                            {dscr != null ? formatNumber(dscr, "x", intlLocale) : "—"}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </ProjectScrollPanel>
            </Card>
          ) : null}

          {latest?.cash_flows?.balance_sheet?.length ? (
            <Card variant="panel" className="xl:col-span-2">
              <CardHeader
                title={
                  (project.country || "AO").toUpperCase() === "AO"
                    ? locale === "en"
                      ? "Projected Balance Sheet (Angolan PGC)"
                      : "Balanço Previsional Consolidado (PGC Angolano)"
                    : locale === "en"
                      ? `Projected Balance Sheet (IFRS / ${project.country || "SADC"})`
                      : `Balanço Previsional Consolidado (IFRS / ${project.country || "SADC"})`
                }
                description={
                  locale === "en"
                    ? "Accounting identity check across the full projection horizon (Assets = Equity + Liabilities)."
                    : "Equilíbrio contabilístico integral ao longo do horizonte temporal (Activo = Capital Próprio + Passivo)."
                }
              />
              <ProjectScrollPanel maxHeight="max-h-[min(48vh,440px)]">
                <table className="min-w-full text-xs">
                  <thead className="sticky top-0 bg-zinc-50 text-left">
                    <tr>
                      <th className="p-2">
                        {(project.country || "AO").toUpperCase() === "AO"
                          ? locale === "en" ? "PGC Line Item" : "Rubrica PGC"
                          : locale === "en" ? "Balance Sheet Line Item" : "Rubrica Balanço (IFRS)"}
                      </th>
                      {latest.cash_flows.balance_sheet.map((row) => (
                        <th key={row.year} className="p-2 text-right">
                          {locale === "en" ? `Year ${row.year}` : `Ano ${row.year}`}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {[
                      {
                        label:
                          locale === "en"
                            ? "Non-Current Assets (Net)"
                            : "Activo Não Corrente Líquido",
                        key: "non_current_net" as const,
                        bold: false,
                      },
                      {
                        label:
                          locale === "en"
                            ? "Current Assets (Inv. + AR + Cash)"
                            : "Activo Corrente (Exist. + Cli. + Caixa)",
                        key: "current_assets" as const,
                        bold: false,
                      },
                      {
                        label: locale === "en" ? "TOTAL ASSETS" : "TOTAL DO ACTIVO",
                        key: "total_assets" as const,
                        bold: true,
                      },
                      {
                        label: locale === "en" ? "Total Equity" : "Capital Próprio",
                        key: "total_equity" as const,
                        bold: false,
                      },
                      {
                        label: locale === "en" ? "Long-Term Debt" : "Passivo Não Corrente (Dívida L/P)",
                        key: "debt_long_term" as const,
                        bold: false,
                      },
                      {
                        label: locale === "en" ? "Current Liabilities" : "Passivo Corrente",
                        key: "current_liabilities" as const,
                        bold: false,
                      },
                      {
                        label:
                          locale === "en"
                            ? "TOTAL EQUITY + LIABILITIES"
                            : "TOTAL CAPITAL PRÓPRIO + PASSIVO",
                        key: "total_equity_and_liabilities" as const,
                        bold: true,
                      },
                      {
                        label:
                          locale === "en"
                            ? "Balance Check Diff"
                            : "Diferença Contabilística (Ativo - CP+Passivo)",
                        key: "balance_diff" as const,
                        bold: false,
                      },
                    ].map((item) => (
                      <tr
                        key={item.key}
                        className={cn(
                          "border-t border-zinc-100",
                          item.bold && "bg-emerald-50/50 font-semibold text-zinc-900",
                        )}
                      >
                        <td className="p-2">{item.label}</td>
                        {latest.cash_flows!.balance_sheet!.map((row) => (
                          <td key={row.year} className="p-2 text-right tabular-nums">
                            {formatIndicatorValue(row[item.key], project.currency, intlLocale)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </ProjectScrollPanel>
            </Card>
          ) : null}

          {benchmarks.length > 0 ? (
            <Card variant="panel">
              <CardHeader
                title={t("analysis.benchmarksTitle")}
                description={t("analysis.benchmarksDesc")}
              />
              <ProjectScrollPanel maxHeight="max-h-[min(48vh,440px)]">
                <table className="w-full text-sm">
                  <thead className="sticky top-0 bg-white">
                    <tr className="border-b text-left text-xs uppercase text-zinc-500">
                      <th className="pb-2 pr-3 font-semibold">Métrica</th>
                      <th className="pb-2 pr-3 font-semibold">Projeto</th>
                      <th className="pb-2 pr-3 font-semibold">Benchmark</th>
                      <th className="pb-2 font-semibold">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {benchmarks.map((b) => (
                      <tr key={b.metric_key} className="border-b border-zinc-50 last:border-0">
                        <td className="py-2.5 pr-3 text-sm">{b.metric_label}</td>
                        <td className="py-2.5 pr-3 font-semibold">
                          {b.project_value !== null
                            ? formatIndicatorValue(b.project_value, b.unit, intlLocale)
                            : "—"}
                        </td>
                        <td className="py-2.5 pr-3">
                          {formatIndicatorValue(b.benchmark_value, b.unit, intlLocale)}
                        </td>
                        <td className="py-2.5">
                          <BenchmarkStatus status={b.status} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </ProjectScrollPanel>
            </Card>
          ) : null}

          {!latest?.cash_flows?.years?.length && benchmarks.length === 0 ? (
            <Card variant="panel" className="xl:col-span-2">
              <EmptyState
                compact
                title={locale === "en" ? "No detail tables" : "Sem tabelas detalhadas"}
                description={
                  locale === "en"
                    ? "Calculate indicators first to unlock cash flow and benchmarks."
                    : "Calcule os indicadores primeiro para desbloquear fluxo de caixa e benchmarks."
                }
              />
            </Card>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

function BenchmarkStatus({ status }: { status: BenchmarkComparison["status"] }) {
  const map = {
    above: { label: "Acima", variant: "success" as const },
    below: { label: "Abaixo", variant: "default" as const },
    equal: { label: "Igual", variant: "default" as const },
    no_data: { label: "Sem dados", variant: "default" as const },
  };
  const { label, variant } = map[status];
  return <Badge variant={variant}>{label}</Badge>;
}
