"use client";

import { Card, CardHeader } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { tri } from "@/i18n/tri";
import { MonteCarloChart, ScenarioCompareChart } from "@/features/projects/components/analysis-charts";
import type { MonteCarloResult, ScenarioAnalysisResult, SensitivityResult } from "@/lib/types/analysis";
import type { Project } from "@/lib/types/project";
import { formatIndicatorValue, formatNumber } from "@/lib/utils/format";
import { cn } from "@/lib/utils/cn";

interface AnalysisRiskSectionProps {
  project: Project;
  scenarios: ScenarioAnalysisResult | null;
  monteCarlo: MonteCarloResult[];
  sensitivity: SensitivityResult[];
  locale: string;
  intlLocale: string;
  t: (key: string) => string;
}

export function AnalysisRiskSection({
  project,
  scenarios,
  monteCarlo,
  sensitivity,
  locale,
  intlLocale,
  t,
}: AnalysisRiskSectionProps) {
  return (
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
                  <p className="text-xs text-zinc-500">{tri(locale, "VPL (VAL)", "NPV", "VAN")}</p>
                  <p className="mt-2 text-sm">
                    {tri(locale, "TIR:", "IRR:", "TRI :")}{" "}
                    {scenario.irr !== null
                      ? formatIndicatorValue(scenario.irr, "%", intlLocale)
                      : "—"}
                  </p>
                  <p className="text-sm">
                    Payback:{" "}
                    {scenario.payback_years !== null
                      ? formatIndicatorValue(
                          scenario.payback_years,
                          tri(locale, "anos", "years", "ans"),
                          intlLocale,
                        )
                      : "—"}
                  </p>
                  {scenario.dscr_min != null ? (
                    <p className="mt-1 text-xs font-medium text-zinc-600">
                      {tri(locale, "DSCR mín.:", "Min DSCR:", "DSCR min. :")}{" "}
                      <span
                        className={
                          scenario.dscr_min > 1.25
                            ? "font-semibold text-emerald-700"
                            : "font-semibold text-amber-700"
                        }
                      >
                        {formatNumber(scenario.dscr_min, "x", intlLocale)}
                      </span>{" "}
                      <span className="text-[10px] text-zinc-400">
                        ({tri(locale, "meta > 1,25x", "target > 1.25x", "cible > 1,25x")})
                      </span>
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
              title={tri(locale, "Sem cenários ainda", "No scenarios yet", "Aucun scénario pour l'instant")}
              description={tri(
                locale,
                "Execute a análise de cenários na barra superior.",
                "Run scenario analysis from the toolbar above.",
                "Lancez l'analyse de scénarios depuis la barre supérieure.",
              )}
            />
          </Card>
        )}

        {monteCarlo.length > 0 ? (
          <Card variant="panel">
            <CardHeader title={t("analysis.monteCarloTitle")} />
            {monteCarlo.map((mc) => {
              const stats = mc.results.statistics;
              const pct = mc.results.percentiles;
              const rawDist = String(mc.parameters?.distribution || "normal");
              const distLabel =
                rawDist === "triangular"
                  ? tri(locale, "Triangular", "Triangular", "Triangulaire")
                  : rawDist === "correlated_normal"
                    ? tri(locale, "Normal Correlacionada", "Correlated Normal", "Normale Corrélée")
                    : tri(locale, "Normal Independente", "Independent Normal", "Normale Indépendante");
              return (
                <div key={mc.id} className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="rounded-xl border border-blue-100 bg-blue-50/40 p-4">
                    <p className="text-xs font-semibold uppercase text-blue-900">
                      {tri(locale, "VPL — Média", "NPV — Mean", "VAN — Moyenne")}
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
                      {tri(locale, "Mediana (P50)", "Median (P50)", "Médiane (P50)")}
                    </p>
                    <p className="mt-1 text-xl font-semibold">
                      {formatIndicatorValue(pct.p50, project.currency, intlLocale)}
                    </p>
                    <p className="mt-2 text-xs text-zinc-500">
                      {tri(locale, "Desvio:", "Std Dev:", "Écart-type :")}{" "}
                      {formatIndicatorValue(stats.std, project.currency, intlLocale)}
                    </p>
                  </div>
                  <div className="rounded-xl border p-4">
                    <p className="text-xs font-semibold uppercase text-zinc-600">
                      {tri(locale, "Prob. VPL positivo", "Prob. NPV > 0", "Prob. VAN > 0")}
                    </p>
                    <p className="mt-1 text-xl font-semibold text-emerald-700">
                      {formatNumber(mc.results.probability_npv_positive, undefined, intlLocale)}%
                    </p>
                    <p className="mt-2 text-xs text-zinc-500">
                      {mc.iterations.toLocaleString(intlLocale)}{" "}
                      {tri(locale, "iterações", "iterations", "itérations")} · {distLabel}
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
                      {tri(locale, "CVaR (Tail Risk):", "Expected Shortfall:", "CVaR (Risque extrême) :")}{" "}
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
                  {tri(locale, "VPL base:", "Base NPV:", "VAN de base :")}{" "}
                  {formatIndicatorValue(s.results.base_npv, project.currency, intlLocale)}
                  {s.results.base_irr !== null
                    ? ` · ${tri(locale, "TIR:", "IRR:", "TRI :")} ${formatIndicatorValue(s.results.base_irr, "%", intlLocale)}`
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
                            className="h-full rounded-full bg-teal-500/75 transition-[width,background-color,opacity]"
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
              title={tri(locale, "Sem análises de risco", "No risk analyses yet", "Aucune analyse de risque")}
              description={tri(
                locale,
                "Use Monte Carlo, sensibilidade ou cenários na barra superior.",
                "Use Monte Carlo, sensitivity or scenarios from the toolbar.",
                "Utilisez Monte Carlo, la sensibilité ou les scénarios dans la barre supérieure.",
              )}
            />
          </Card>
        ) : null}
      </div>
    </div>
  );
}
