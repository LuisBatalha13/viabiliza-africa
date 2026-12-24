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
import { tri } from "@/i18n/tri";
import { ProjectCallout } from "@/features/projects/components/project-callout";
import {
  ExecutiveKpiDashboard,
  KpiDimensionShowcase,
} from "@/features/projects/components/analysis-charts";
import { AnalysisComparisonPanel } from "./analysis-comparison-panel";
import { AnalysisSpecialBlocks } from "./analysis-depreciation-costcenter-panel";
import { AnalysisRiskSection } from "./analysis-risk-section";
import { AnalysisDetailSection } from "./analysis-detail-section";
import {
  ExpansionEnterprisePanel,
  type ExpansionEnterpriseValues,
} from "@/features/projects/components/expansion-enterprise-panel";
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

const INDICATOR_HELP_FR: Record<string, string> = {
  vpl: "Valeur Actuelle Nette : richesse nette créée au-dessus du taux d'actualisation cible. Positive (> 0), le projet crée de la valeur.",
  tir: "Taux de Rentabilité Interne : rendement annuel effectif. Doit dépasser le coût du capital.",
  roi: "Retour sur Investissement cumulé sur l'horizon du projet.",
  roe: "Rentabilité des Capitaux Propres des actionnaires.",
  ebitda_margin: "Marge opérationnelle avant intérêts, impôts et amortissements.",
  payback_years: "Temps nécessaire (en années) pour récupérer le capital initial investi.",
  is_viable: "Verdict global de viabilité combinant une VAN positive et un TRI supérieur au taux cible.",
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
  const [expansionValues, setExpansionValues] = useState<ExpansionEnterpriseValues>({
    baseline_revenue_without_project: "0",
    baseline_opex_without_project: "0",
    baseline_revenue_growth_pct: "0",
    existing_assets_value: "0",
    existing_cash_balance: "0",
    existing_working_capital: "0",
    existing_debt_balance: "0",
    existing_debt_annual_service: "0",
    existing_debt_remaining_years: "0",
    current_capacity_utilization_pct: "0",
    expansion_downtime_months: "0",
    asset_disposal_proceeds: "0",
    retained_earnings_contribution: "0",
    historical_financials: [],
  });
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
        setExpansionValues({
          baseline_revenue_without_project: String(a0.baseline_revenue_without_project ?? "0"),
          baseline_opex_without_project: String(a0.baseline_opex_without_project ?? "0"),
          baseline_revenue_growth_pct: String(a0.baseline_revenue_growth_pct ?? "0"),
          existing_assets_value: String(a0.existing_assets_value ?? "0"),
          existing_cash_balance: String(a0.existing_cash_balance ?? "0"),
          existing_working_capital: String(a0.existing_working_capital ?? "0"),
          existing_debt_balance: String(a0.existing_debt_balance ?? "0"),
          existing_debt_annual_service: String(a0.existing_debt_annual_service ?? "0"),
          existing_debt_remaining_years: String(a0.existing_debt_remaining_years ?? "0"),
          current_capacity_utilization_pct: String(a0.current_capacity_utilization_pct ?? "0"),
          expansion_downtime_months: String(a0.expansion_downtime_months ?? "0"),
          asset_disposal_proceeds: String(a0.asset_disposal_proceeds ?? "0"),
          retained_earnings_contribution: String(a0.retained_earnings_contribution ?? "0"),
          historical_financials: Array.isArray(a0.historical_financials)
            ? (a0.historical_financials as ExpansionEnterpriseValues["historical_financials"])
            : [],
        });
        if (a0.ecba_scf !== undefined && a0.ecba_scf !== null) setEcbaScf(String(a0.ecba_scf));
        if (a0.ecba_swr !== undefined && a0.ecba_swr !== null) setEcbaSwr(String(a0.ecba_swr));
        if (a0.ecba_ser_premium_pct !== undefined && a0.ecba_ser_premium_pct !== null) setEcbaSerPct(String(a0.ecba_ser_premium_pct));
        if (a0.ecba_externalities_annual !== undefined) setEcbaExtAnnual(String(a0.ecba_externalities_annual));
      }
      if (!a0 && typeof window !== "undefined") {
        try {
          const rawPrefill = sessionStorage.getItem(`va-expansion-prefill-${project.id}`);
          if (rawPrefill) {
            const num = JSON.parse(rawPrefill) as Record<string, number>;
            const prevYr = new Date().getFullYear() - 1;
            const rev = num.revenue ?? 0;
            const opex = num.opex ?? (num.ebitda ? Math.max(0, rev - num.ebitda) : 0);
            const assets = num.total_assets ?? 0;
            const debt = num.total_debt ?? 0;
            const cash = num.cash ?? 0;
            setExpansionValues((prev) => ({
              ...prev,
              baseline_revenue_without_project: String(rev || 0),
              baseline_opex_without_project: String(opex || 0),
              existing_assets_value: String(assets || 0),
              existing_debt_balance: String(debt || 0),
              existing_cash_balance: String(cash || 0),
              historical_financials: [
                {
                  year: prevYr,
                  revenue: rev,
                  opex,
                  ebitda: num.ebitda ?? Math.max(0, rev - opex),
                  net_income: num.net_income ?? 0,
                  total_assets: assets,
                  total_debt: debt,
                  equity: num.equity ?? Math.max(0, assets - debt),
                  cash,
                },
              ],
            }));
          }
        } catch {
          /* ignore invalid prefill */
        }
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
        baseline_revenue_without_project: parseFloat(expansionValues.baseline_revenue_without_project) || 0,
        baseline_opex_without_project: parseFloat(expansionValues.baseline_opex_without_project) || 0,
        baseline_revenue_growth_pct: parseFloat(expansionValues.baseline_revenue_growth_pct) || 0,
        existing_assets_value: parseFloat(expansionValues.existing_assets_value) || 0,
        existing_cash_balance: parseFloat(expansionValues.existing_cash_balance) || 0,
        existing_working_capital: parseFloat(expansionValues.existing_working_capital) || 0,
        existing_debt_balance: parseFloat(expansionValues.existing_debt_balance) || 0,
        existing_debt_annual_service: parseFloat(expansionValues.existing_debt_annual_service) || 0,
        existing_debt_remaining_years: parseInt(expansionValues.existing_debt_remaining_years, 10) || 0,
        current_capacity_utilization_pct: parseFloat(expansionValues.current_capacity_utilization_pct) || 0,
        expansion_downtime_months: parseInt(expansionValues.expansion_downtime_months, 10) || 0,
        asset_disposal_proceeds: parseFloat(expansionValues.asset_disposal_proceeds) || 0,
        retained_earnings_contribution: parseFloat(expansionValues.retained_earnings_contribution) || 0,
        historical_financials: expansionValues.historical_financials,
        ecba_externalities_annual: parseFloat(ecbaExtAnnual) || 0,
        ...(ecbaScf.trim() ? { ecba_scf: parseFloat(ecbaScf) } : {}),
        ...(ecbaSwr.trim() ? { ecba_swr: parseFloat(ecbaSwr) } : {}),
        ...(ecbaSerPct.trim() ? { ecba_ser_premium_pct: parseFloat(ecbaSerPct) } : {}),
        ...(overrides ?? {}),
      };
      await analysisApi.calculateIndicators(project.id, payload, locale);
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
    () => (latest ? getSummaryEntries(latest.indicators, locale) : []),
    [latest, locale],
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
      kePct: typeof s.cost_of_equity_ke_pct === "number" ? s.cost_of_equity_ke_pct : null,
      vplEquity: typeof s.vpl_equity === "number" ? s.vpl_equity : null,
      year1CashTrough: typeof s.year1_cash_trough === "number" ? s.year1_cash_trough : null,
      year1TroughMonth: typeof s.year1_trough_month === "string" ? s.year1_trough_month : null,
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
        label: tri(locale, "Risco & cenários", "Risk & scenarios", "Risques & scénarios"),
        count:
          monteCarlo.length + sensitivity.length + (scenarios ? 1 : 0) || undefined,
      },
      {
        id: "detail",
        label: tri(locale, "Tabelas", "Tables", "Tableaux"),
        count:
          (latest?.cash_flows?.years?.length ? 1 : 0) + (benchmarks.length ? 1 : 0) || undefined,
      },
      {
        id: "compare",
        label: tri(locale, "Comparar Versões", "Compare Runs", "Comparer Versions"),
        count: analyses.length >= 2 ? analyses.length : undefined,
      },
    ],
    [t, locale, indicatorCount, monteCarlo.length, sensitivity.length, scenarios, latest, benchmarks.length, analyses.length],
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
                {tri(
                  locale,
                  "Ferramentas Avançadas (Monte Carlo, Sensibilidade, Cenários)",
                  "Advanced Tools (Monte Carlo, Sensitivity, Scenarios)",
                  "Outils Avancés (Monte Carlo, Sensibilité, Scénarios)",
                )}
              </span>
            </button>
          </div>

          {project.project_mode === "expansion_modernization" ? (
            <div className="mt-3">
              <ExpansionEnterprisePanel
                projectId={project.id}
                currency={project.currency}
                locale={locale}
                canRun={canRun}
                calculating={calculating}
                values={expansionValues}
                onChange={setExpansionValues}
                onCalculate={() => handleCalculate()}
              />
            </div>
          ) : null}

          {showAdvancedControls ? (
            <div className="mt-3 space-y-3 border-t border-zinc-100 pt-3">
              <div className="flex flex-wrap items-end gap-2">
                <div className="flex flex-col gap-1">
                  <label className="text-[11px] font-medium text-zinc-600">
                    {tri(locale, "Valor Terminal (DCF)", "Terminal Value", "Valeur Terminale (DCF)")}
                  </label>
                  <select
                    value={terminalMethod}
                    onChange={(e) => setTerminalMethod(e.target.value as "salvage" | "gordon_growth" | "exit_multiple")}
                    className="h-9 rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-800 focus:border-zinc-400 focus:outline-none"
                  >
                    <option value="salvage">
                      {tri(locale, "Valor Residual (Contab.)", "Salvage Value (Legal/PGC)", "Valeur Résiduelle (Comptable)")}
                    </option>
                    <option value="gordon_growth">Gordon Growth (g%)</option>
                    <option value="exit_multiple">
                      {tri(locale, "Múltiplo Saída (EV/EBITDA)", "Exit Multiple (EV/EBITDA)", "Multiple de Sortie (EV/EBITDA)")}
                    </option>
                  </select>
                </div>
                {terminalMethod === "gordon_growth" ? (
                  <Input
                    label={tri(locale, "Cresc. Perpétuo g (%)", "Perpetuity g (%)", "Croiss. Perpétuelle g (%)")}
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
                        {tri(locale, "Distribuição", "Distribution", "Distribution")}
                      </label>
                      <select
                        value={mcDistribution}
                        onChange={(e) => setMcDistribution(e.target.value as "normal" | "triangular" | "correlated_normal")}
                        className="h-9 rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-800 focus:border-zinc-400 focus:outline-none"
                      >
                        <option value="normal">{tri(locale, "Normal Independente", "Independent Normal", "Normale Indépendante")}</option>
                        <option value="triangular">{tri(locale, "Triangular (PERT)", "Triangular (PERT)", "Triangulaire (PERT)")}</option>
                        <option value="correlated_normal">
                          {tri(locale, "Correlacionada (Cholesky)", "Correlated (Cholesky 3×3)", "Corrélée (Cholesky 3×3)")}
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
                    <TrendingUp className="h-4 w-4" /> {tri(locale, "Sensibilidade", "Sensitivity", "Sensibilité")}
                  </Button>
                ) : null}
                {sensitivityAllowed ? (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => void handleScenarios()}
                    loading={runningScenarios}
                  >
                    {tri(locale, "Cenários ±", "Scenarios ±", "Scénarios ±")}
                  </Button>
                ) : null}
              </div>
              {!monteCarloAllowed || !sensitivityAllowed ? (
                <p className="text-xs text-amber-700">
                  {tri(
                    locale,
                    "Algumas ferramentas de risco exigem um plano superior.",
                    "Some risk tools require a higher plan.",
                    "Certains outils de risque nécessitent un forfait supérieur.",
                  )}{" "}
                  <a href="/planos" className="underline">
                    /planos
                  </a>
                </p>
              ) : null}
              <div className="border border-[var(--border-subtle)] bg-[var(--surface-muted)]/35 p-3">
                <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-zinc-600 dark:text-zinc-400">
                  {tri(
                    locale,
                    "Parâmetros VIM-2: Split Cambial COMFAR, Preços-Sombra ECBA & Expansão Brownfield",
                    "VIM-2 Parameters: COMFAR FX Split, ECBA Shadow Prices & Brownfield Expansion",
                    "Paramètres VIM-2 : Répartition Devises COMFAR, Prix de Référence ECBA & Expansion Brownfield",
                  )}
                </p>
                <div className="grid gap-2.5 sm:grid-cols-3 lg:grid-cols-5">
                  <Input
                    label={tri(locale, "Receita FX (%)", "FX Revenue (%)", "Revenu FX (%)")}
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
                    label={tri(locale, "Dívida FX (%)", "FX Debt (%)", "Dette FX (%)")}
                    type="number"
                    min={0}
                    max={100}
                    value={fxDebtPct}
                    onChange={(e) => setFxDebtPct(e.target.value)}
                  />
                  <Input
                    label={tri(locale, "Câmbio (/USD)", "FX Rate (/USD)", "Taux de change (/USD)")}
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
                    label={tri(locale, "Prémio SER (%)", "SER Premium (%)", "Prime SER (%)")}
                    type="number"
                    step="0.5"
                    placeholder="Auto"
                    value={ecbaSerPct}
                    onChange={(e) => setEcbaSerPct(e.target.value)}
                  />
                  <Input
                    label={tri(locale, "Externalidades/Ano", "Externalities/Yr", "Externalités/An")}
                    type="number"
                    value={ecbaExtAnnual}
                    onChange={(e) => setEcbaExtAnnual(e.target.value)}
                  />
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
          {tri(
            locale,
            "Tem acesso de visualização. As análises financeiras são executadas pelo proprietário do projecto.",
            "You have view-only access. Financial analysis runs are performed by the project owner.",
            "Vous disposez d'un accès en lecture seule. Les analyses financières sont exécutées par le propriétaire du projet.",
          )}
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
                          ? tri(
                              locale,
                              "Semáforo Executivo: Projecto Financeiramente Viável ✓",
                              "Executive Verdict: Financially Viable ✓",
                              "Verdict Exécutif : Projet Financièrement Viable ✓",
                            )
                          : tri(
                              locale,
                              "Semáforo Executivo: Requer Calibração de Custos ou Receitas",
                              "Executive Verdict: Requires Cost / Revenue Calibration",
                              "Verdict Exécutif : Nécessite un Ajustement des Coûts ou Revenus",
                            )}
                      </p>
                      <p className="text-sm">
                        {tri(
                          locale,
                          `Cria ${vplVal != null ? formatIndicatorValue(vplVal, project.currency, intlLocale) : "—"} de valor líquido (VPL), gera TIR de ${tirVal != null ? `${tirVal.toFixed(1)}%` : "—"} ao ano e recupera o capital em ${paybackVal != null ? `${paybackVal.toFixed(1)} anos` : "—"}.`,
                          `Net Value (NPV): ${vplVal != null ? formatIndicatorValue(vplVal, project.currency, intlLocale) : "—"} · IRR: ${tirVal != null ? `${tirVal.toFixed(1)}%` : "—"} · Payback: ${paybackVal != null ? `${paybackVal.toFixed(1)} yrs` : "—"}.`,
                          `Valeur nette (VAN) : ${vplVal != null ? formatIndicatorValue(vplVal, project.currency, intlLocale) : "—"} · TRI : ${tirVal != null ? `${tirVal.toFixed(1)}%` : "—"} · Délai de récupération : ${paybackVal != null ? `${paybackVal.toFixed(1)} ans` : "—"}.`,
                        )}
                      </p>
                    </div>
                    <Badge variant={viable ? "success" : "default"}>
                      {viable
                        ? tri(locale, "Pronto para Dossier", "Bank-Ready", "Prêt pour Dossier")
                        : tri(locale, "Ajustar Premissas", "Review Drivers", "Ajuster les Hypothèses")}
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
                  const helpByLocale: Record<string, Record<string, string>> = {
                    pt: INDICATOR_HELP_PT,
                    en: INDICATOR_HELP_EN,
                    fr: INDICATOR_HELP_FR,
                  };
                  const helpText = (helpByLocale[locale] ?? INDICATOR_HELP_PT)[key];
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
                          tri(locale, "anos", "years", "ans"),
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
                        {tri(
                          locale,
                          "Índice Universal de Viabilidade VUIFF v1.0 (0–100)",
                          "Viabiliza+ Africa Universal Feasibility Index (VUIFF v1.0)",
                          "Indice Universel de Faisabilité VUIFF v1.0 (0–100)",
                        )}
                      </p>
                      <p className="text-xs text-zinc-600">
                        {tri(
                          locale,
                          "Avaliação institucional em 8 pilares (IFC / Banco Mundial / AfDB / UNIDO) com MIRR, LLCR, ICR & Capacidade de Dívida",
                          "8-pillar institutional appraisal (IFC / World Bank / AfDB / UNIDO) with MIRR, LLCR, ICR & Debt Capacity",
                          "Évaluation institutionnelle en 8 piliers (IFC / Banque Mondiale / BAD / ONUDI) avec TRIM, LLCR, ICR & Capacité d'Endettement",
                        )}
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
                        {tri(locale, "MIRR (TIR Modificada)", "MIRR (Modified IRR)", "TRIM (TRI Modifié)")}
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
                        {tri(locale, "ICR Mín. (EBIT/Juros)", "Min ICR (EBIT/Interest)", "ICR Min. (EBIT/Intérêts)")}
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {vuiffSummary.icrMin !== null
                          ? `${formatNumber(vuiffSummary.icrMin, "x", intlLocale)}`
                          : "—"}
                      </p>
                    </article>
                    <article className="rounded-lg border border-amber-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        {tri(locale, "Capacidade Máx. Dívida", "Debt Capacity (1.25x)", "Capacité Max. Dette (1,25x)")}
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
                        {tri(locale, "Cobertura Garantias", "Collateral Coverage", "Couverture Garanties")}
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {vuiffSummary.collateralCoverage !== null
                          ? `${formatNumber(vuiffSummary.collateralCoverage, "x", intlLocale)}`
                          : "—"}
                      </p>
                    </article>
                    {vuiffSummary.vplEquity !== null ? (
                      <article className="rounded-lg border border-amber-100 bg-white p-3 shadow-sm">
                        <p className="text-[10px] font-semibold uppercase text-zinc-500">
                          {tri(
                            locale,
                            `VPL Accionista (Ke ${vuiffSummary.kePct !== null ? `${vuiffSummary.kePct.toFixed(1)}%` : "CAPM"})`,
                            `Equity NPV (Ke ${vuiffSummary.kePct !== null ? `${vuiffSummary.kePct.toFixed(1)}%` : "CAPM"})`,
                            `VAN Actionnaire (Ke ${vuiffSummary.kePct !== null ? `${vuiffSummary.kePct.toFixed(1)}%` : "MEDAF"})`,
                          )}
                        </p>
                        <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                          {formatIndicatorValue(vuiffSummary.vplEquity, project.currency, intlLocale)}
                        </p>
                      </article>
                    ) : null}
                    {vuiffSummary.year1CashTrough !== null ? (
                      <article className="rounded-lg border border-amber-100 bg-white p-3 shadow-sm">
                        <p className="text-[10px] font-semibold uppercase text-zinc-500">
                          {tri(
                            locale,
                            `Vale Caixa Ano 1 (${vuiffSummary.year1TroughMonth ?? "M1"})`,
                            `Yr-1 Cash Trough (${vuiffSummary.year1TroughMonth ?? "M1"})`,
                            `Creux Trésorerie An 1 (${vuiffSummary.year1TroughMonth ?? "M1"})`,
                          )}
                        </p>
                        <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                          {formatIndicatorValue(vuiffSummary.year1CashTrough, project.currency, intlLocale)}
                        </p>
                      </article>
                    ) : null}
                  </div>
                </div>
              ) : null}

              {pppCbaSummary ? (
                <div className="mb-4 rounded-xl border border-teal-200 bg-teal-50/50 p-4">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-[10px] font-bold uppercase tracking-wider text-teal-800">
                        {tri(
                          locale,
                          "Infraestruturas Públicas · PPP & Análise Custo-Benefício (CBA)",
                          "Public Infrastructure · PPP & Social CBA",
                          "Infrastructures Publiques · PPP & Analyse Coûts-Avantages (ACA)",
                        )}
                      </p>
                      <p className="text-xs text-zinc-600">
                        {tri(
                          locale,
                          "Avaliação económica AfDB / Banco Mundial (taxa social 10%), VfM vs PSC, subvenção VGF e faseamento EPC",
                          "AfDB / World Bank economic appraisal (10% social rate), Value for Money vs PSC, and VGF phasing",
                          "Évaluation économique BAD / Banque Mondiale (taux social 10 %), VfM vs PSC, subvention VGF et phasage EPC",
                        )}
                      </p>
                    </div>
                    <Badge variant="success">
                      {pppCbaSummary.constructionYears > 0
                        ? `${pppCbaSummary.constructionYears} ${tri(locale, "ano(s) EPC", "yr EPC", "an(s) EPC")}`
                        : tri(locale, "CBA Social 10%", "Social CBA 10%", "ACA Sociale 10 %")}
                    </Badge>
                  </div>
                  <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
                    <article className="rounded-lg border border-teal-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        {tri(locale, "ENPV (VAL Social)", "ENPV (Social NPV)", "VANE (VAN Sociale)")}
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {formatIndicatorValue(pppCbaSummary.enpv, project.currency, intlLocale)}
                      </p>
                    </article>
                    <article className="rounded-lg border border-teal-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        {tri(locale, "EIRR (TIR Económica)", "EIRR (Economic IRR)", "TRIE (TRI Économique)")}
                      </p>
                      <p className="mt-1 text-base font-bold tabular-nums text-zinc-900">
                        {formatIndicatorValue(pppCbaSummary.eirr, "%", intlLocale)}
                      </p>
                    </article>
                    <article className="rounded-lg border border-teal-100 bg-white p-3 shadow-sm">
                      <p className="text-[10px] font-semibold uppercase text-zinc-500">
                        {tri(locale, "Rácio BCR", "BCR Ratio", "Ratio BCR")}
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
                        {tri(locale, "Subvenção VGF / Cap. Líquido", "VGF Grant / Net Private", "Subvention VGF / Cap. Privé Net")}
                      </p>
                      <p className="mt-1 text-sm font-bold tabular-nums text-zinc-900">
                        {formatIndicatorValue(pppCbaSummary.vgf, project.currency, intlLocale)}
                      </p>
                      <p className="text-[10px] text-zinc-500">
                        {tri(locale, "Privado:", "Private:", "Privé :")}{" "}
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

              {latest ? (
                <AnalysisSpecialBlocks
                  latest={latest}
                  country={project.country}
                  currency={project.currency}
                  locale={locale}
                  intlLocale={intlLocale}
                />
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
        <AnalysisRiskSection
          project={project}
          scenarios={scenarios}
          monteCarlo={monteCarlo}
          sensitivity={sensitivity}
          locale={locale}
          intlLocale={intlLocale}
          t={t}
        />
      ) : null}

      {section === "detail" ? (
        <AnalysisDetailSection
          project={project}
          latest={latest}
          benchmarks={benchmarks}
          locale={locale}
          intlLocale={intlLocale}
          t={t}
        />
      ) : null}

      {section === "compare" ? (
        <AnalysisComparisonPanel
          analyses={analyses}
          currency={project.currency}
          locale={locale}
          intlLocale={intlLocale}
          onExportRun={(id) => void handleExport(id)}
        />
      ) : null}
    </div>
  );
}

