"use client";

import { useMemo, useState } from "react";
import { ArrowRight, Download, GitCompare } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import type { FinancialAnalysis } from "@/lib/types/analysis";
import { formatDateTime, formatIndicatorValue, formatNumber } from "@/lib/utils/format";
import { computeAnalysisDiff, type AnalysisDiffMetric } from "./analysis-diff";

interface AnalysisComparisonPanelProps {
  analyses: FinancialAnalysis[];
  currency: string;
  locale: string;
  intlLocale: string;
  onExportRun?: (analysisId: string) => void;
}

function formatMetricCell(
  value: number | null,
  kind: AnalysisDiffMetric["kind"],
  currency: string,
  locale: string,
  intlLocale: string,
): string {
  if (value === null) return "—";
  if (kind === "currency") return formatIndicatorValue(value, currency, intlLocale);
  if (kind === "pct") return formatIndicatorValue(value, "%", intlLocale);
  if (kind === "years") return formatIndicatorValue(value, locale === "en" ? "years" : "anos", intlLocale);
  if (kind === "ratio") return formatNumber(value, "x", intlLocale);
  return `${value.toFixed(1)}/100`;
}

export function AnalysisComparisonPanel({
  analyses,
  currency,
  locale,
  intlLocale,
  onExportRun,
}: AnalysisComparisonPanelProps) {
  const isEn = locale === "en";
  const [baseId, setBaseId] = useState<string>(analyses[1]?.id ?? analyses[0]?.id ?? "");
  const [currId, setCurrId] = useState<string>(analyses[0]?.id ?? "");

  const baselineRun = useMemo(
    () => analyses.find((a) => a.id === baseId) ?? analyses[1] ?? analyses[0],
    [analyses, baseId],
  );
  const currentRun = useMemo(
    () => analyses.find((a) => a.id === currId) ?? analyses[0],
    [analyses, currId],
  );

  const diff = useMemo(() => {
    if (!baselineRun || !currentRun) return null;
    return computeAnalysisDiff(baselineRun, currentRun);
  }, [baselineRun, currentRun]);

  if (analyses.length < 2 || !diff || !baselineRun || !currentRun) {
    return (
      <Card variant="panel">
        <CardHeader
          title={isEn ? "Version Comparator" : "Comparador de Versões & Simulações"}
          description={
            isEn
              ? "Run at least two financial calculations with different assumptions to compare NPV, IRR, DSCR and VUIFF side-by-side."
              : "Execute pelo menos duas simulações com premissas distintas para comparar VPL, TIR, DSCR e VUIFF lado a lado."
          }
        />
      </Card>
    );
  }

  return (
    <Card variant="panel">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
            <GitCompare className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-zinc-900">
              {isEn ? "Side-by-Side Run Comparator" : "Comparador Lado-a-Lado de Versões"}
            </h3>
            <p className="text-xs text-zinc-500">
              {isEn
                ? `${analyses.length} historical runs saved · ${diff.changedAssumptionsCount} assumption(s) changed between selected versions.`
                : `${analyses.length} execuções históricas guardadas · ${diff.changedAssumptionsCount} premissa(s) alterada(s) entre as versões.`}
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label={isEn ? "Baseline version" : "Versão base"}
            value={baselineRun.id}
            onChange={(e) => setBaseId(e.target.value)}
            className="h-8 rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-800"
          >
            {analyses.map((a, idx) => (
              <option key={a.id} value={a.id}>
                v{analyses.length - idx} · {formatDateTime(a.created_at, intlLocale)}
              </option>
            ))}
          </select>
          <ArrowRight className="h-3.5 w-3.5 text-zinc-400" />
          <select
            aria-label={isEn ? "Current version" : "Versão comparada"}
            value={currentRun.id}
            onChange={(e) => setCurrId(e.target.value)}
            className="h-8 rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-800"
          >
            {analyses.map((a, idx) => (
              <option key={a.id} value={a.id}>
                v{analyses.length - idx} · {formatDateTime(a.created_at, intlLocale)}
              </option>
            ))}
          </select>
          {onExportRun ? (
            <Button variant="outline" size="sm" onClick={() => onExportRun(currentRun.id)}>
              <Download className="h-3.5 w-3.5" />
              {isEn ? "Export Excel" : "Excel v2"}
            </Button>
          ) : null}
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border border-zinc-200">
        <table className="w-full text-xs">
          <thead className="bg-zinc-50 text-left text-[10px] uppercase tracking-wide text-zinc-500">
            <tr>
              <th className="p-2.5">{isEn ? "Indicator" : "Indicador"}</th>
              <th className="p-2.5 text-right">{isEn ? "Version A (Base)" : "Versão A (Base)"}</th>
              <th className="p-2.5 text-right">{isEn ? "Version B (Target)" : "Versão B (Alvo)"}</th>
              <th className="p-2.5 text-right">{isEn ? "Variation (B − A)" : "Variação (B − A)"}</th>
            </tr>
          </thead>
          <tbody>
            {diff.metrics.map((m) => (
              <tr key={m.key} className="border-t border-zinc-100">
                <td className="p-2.5 font-medium text-zinc-800">
                  {isEn ? m.label_en : m.label_pt}
                </td>
                <td className="p-2.5 text-right tabular-nums text-zinc-600">
                  {formatMetricCell(m.baseline, m.kind, currency, locale, intlLocale)}
                </td>
                <td className="p-2.5 text-right font-semibold tabular-nums text-zinc-900">
                  {formatMetricCell(m.current, m.kind, currency, locale, intlLocale)}
                </td>
                <td className="p-2.5 text-right tabular-nums">
                  {m.delta === null ? (
                    <span className="text-zinc-400">—</span>
                  ) : (
                    <Badge
                      variant={
                        m.improved === null ? "default" : m.improved ? "success" : "warning"
                      }
                    >
                      {m.delta > 0 ? "+" : ""}
                      {formatMetricCell(m.delta, m.kind, currency, locale, intlLocale)}
                      {m.deltaPct !== null ? ` (${m.deltaPct > 0 ? "+" : ""}${m.deltaPct}%)` : ""}
                    </Badge>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {diff.assumptions.some((a) => a.changed) ? (
        <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50/70 p-3">
          <p className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-700">
            {isEn ? "Changed Assumptions Between Runs" : "Premissas Alteradas Entre Versões"}
          </p>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {diff.assumptions
              .filter((a) => a.changed)
              .map((a) => (
                <div key={a.key} className="rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-xs">
                  <p className="text-[10px] font-semibold uppercase text-slate-500">
                    {isEn ? a.label_en : a.label_pt}
                  </p>
                  <p className="mt-0.5 font-medium text-slate-900">
                    <span className="text-slate-400 line-through">{a.baseline}</span>{" "}
                    <span className="text-teal-700">→ {a.current}</span>
                  </p>
                </div>
              ))}
          </div>
        </div>
      ) : null}
    </Card>
  );
}
