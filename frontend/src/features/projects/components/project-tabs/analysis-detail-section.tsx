"use client";

import { Badge } from "@/components/ui/badge";
import { Card, CardHeader } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { tri } from "@/i18n/tri";
import { ProjectScrollPanel } from "@/features/projects/components/project-scroll-panel";
import { AnalysisAipexWowPanel } from "./analysis-aipex-wow-panel";
import type { BenchmarkComparison, FinancialAnalysis } from "@/lib/types/analysis";
import type { Project } from "@/lib/types/project";
import { formatIndicatorValue, formatNumber } from "@/lib/utils/format";
import { cn } from "@/lib/utils/cn";

interface AnalysisDetailSectionProps {
  project: Project;
  latest: FinancialAnalysis | null;
  benchmarks: BenchmarkComparison[];
  locale: string;
  intlLocale: string;
  t: (key: string) => string;
}

function BenchmarkStatus({ status, locale }: { status: BenchmarkComparison["status"]; locale: string }) {
  const map = {
    above: { label: tri(locale, "Acima", "Above", "Au-dessus"), variant: "success" as const },
    below: { label: tri(locale, "Abaixo", "Below", "En dessous"), variant: "default" as const },
    equal: { label: tri(locale, "Igual", "Equal", "Égal"), variant: "default" as const },
    no_data: { label: tri(locale, "Sem dados", "No data", "Aucune donnée"), variant: "default" as const },
  };
  const { label, variant } = map[status];
  return <Badge variant={variant}>{label}</Badge>;
}

export function AnalysisDetailSection({
  project,
  latest,
  benchmarks,
  locale,
  intlLocale,
  t,
}: AnalysisDetailSectionProps) {
  return (
    <div className="grid gap-4 xl:grid-cols-2">
      <AnalysisAipexWowPanel
        latest={latest}
        currency={project.currency}
        locale={locale}
        intlLocale={intlLocale}
      />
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
                  <th className="p-2">{tri(locale, "Ano", "Year", "Année")}</th>
                  <th className="p-2">{tri(locale, "Receita", "Revenue", "Revenu")}</th>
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
                ? tri(
                    locale,
                    "Balanço Previsional Consolidado (PGC Angolano)",
                    "Projected Balance Sheet (Angolan PGC)",
                    "Bilan Prévisionnel Consolidé (PGC Angolais)",
                  )
                : tri(
                    locale,
                    `Balanço Previsional Consolidado (IFRS / ${project.country || "SADC"})`,
                    `Projected Balance Sheet (IFRS / ${project.country || "SADC"})`,
                    `Bilan Prévisionnel Consolidé (IFRS / ${project.country || "SADC"})`,
                  )
            }
            description={tri(
              locale,
              "Equilíbrio contabilístico integral ao longo do horizonte temporal (Activo = Capital Próprio + Passivo).",
              "Accounting identity check across the full projection horizon (Assets = Equity + Liabilities).",
              "Équilibre comptable intégral sur l'horizon de projection (Actif = Capitaux Propres + Passif).",
            )}
          />
          <ProjectScrollPanel maxHeight="max-h-[min(48vh,440px)]">
            <table className="min-w-full text-xs">
              <thead className="sticky top-0 bg-zinc-50 text-left">
                <tr>
                  <th className="p-2">
                    {(project.country || "AO").toUpperCase() === "AO"
                      ? tri(locale, "Rubrica PGC", "PGC Line Item", "Poste PGC")
                      : tri(locale, "Rubrica Balanço (IFRS)", "Balance Sheet Line Item", "Poste Bilan (IFRS)")}
                  </th>
                  {latest.cash_flows.balance_sheet.map((row) => (
                    <th key={row.year} className="p-2 text-right">
                      {tri(locale, `Ano ${row.year}`, `Year ${row.year}`, `Année ${row.year}`)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {[
                  {
                    label: tri(
                      locale,
                      "Activo Não Corrente Líquido",
                      "Non-Current Assets (Net)",
                      "Actifs Non Courants Nets",
                    ),
                    key: "non_current_net" as const,
                    bold: false,
                  },
                  {
                    label: tri(
                      locale,
                      "Activo Corrente (Exist. + Cli. + Caixa)",
                      "Current Assets (Inv. + AR + Cash)",
                      "Actifs Courants (Stocks + Clients + Trésorerie)",
                    ),
                    key: "current_assets" as const,
                    bold: false,
                  },
                  {
                    label: tri(locale, "TOTAL DO ACTIVO", "TOTAL ASSETS", "TOTAL ACTIF"),
                    key: "total_assets" as const,
                    bold: true,
                  },
                  {
                    label: tri(locale, "Capital Próprio", "Total Equity", "Capitaux Propres"),
                    key: "total_equity" as const,
                    bold: false,
                  },
                  {
                    label: tri(locale, "Passivo Não Corrente (Dívida L/P)", "Long-Term Debt", "Passif Non Courant (Dette L/T)"),
                    key: "debt_long_term" as const,
                    bold: false,
                  },
                  {
                    label: tri(locale, "Passivo Corrente", "Current Liabilities", "Passif Courant"),
                    key: "current_liabilities" as const,
                    bold: false,
                  },
                  {
                    label: tri(
                      locale,
                      "TOTAL CAPITAL PRÓPRIO + PASSIVO",
                      "TOTAL EQUITY + LIABILITIES",
                      "TOTAL CAPITAUX PROPRES + PASSIF",
                    ),
                    key: "total_equity_and_liabilities" as const,
                    bold: true,
                  },
                  {
                    label: tri(
                      locale,
                      "Diferença Contabilística (Ativo - CP+Passivo)",
                      "Balance Check Diff",
                      "Écart de Bilan (Actif - CP+Passif)",
                    ),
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
                  <th className="pb-2 pr-3 font-semibold">{tri(locale, "Métrica", "Metric", "Indicateur")}</th>
                  <th className="pb-2 pr-3 font-semibold">{tri(locale, "Projeto", "Project", "Projet")}</th>
                  <th className="pb-2 pr-3 font-semibold">{tri(locale, "Benchmark", "Benchmark", "Référence")}</th>
                  <th className="pb-2 font-semibold">{tri(locale, "Estado", "Status", "Statut")}</th>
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
                      <BenchmarkStatus status={b.status} locale={locale} />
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
            title={tri(locale, "Sem tabelas detalhadas", "No detail tables", "Aucun tableau détaillé")}
            description={tri(
              locale,
              "Calcule os indicadores primeiro para desbloquear fluxo de caixa e benchmarks.",
              "Calculate indicators first to unlock cash flow and benchmarks.",
              "Calculez d'abord les indicateurs pour débloquer les flux de trésorerie et les références.",
            )}
          />
        </Card>
      ) : null}
    </div>
  );
}
