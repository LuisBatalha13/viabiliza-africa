"use client";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type {
  CostCenterAnalytics,
  LegalDepreciationSchedule,
  MonteCarloResult,
  ScenarioAnalysisResult,
} from "@/lib/types/analysis";
import { cn } from "@/lib/utils/cn";
import { formatNumber } from "@/lib/utils/format";
import { formatCompactMoney } from "./chart-formatters";

export function MonteCarloChart({ runs }: { runs: MonteCarloResult[] }) {
  const { locale, intlLocale } = useI18n();
  const latest = runs[0];
  if (!latest?.results?.percentiles) return null;

  const p = latest.results.percentiles;
  const bars = [
    { label: "P5", value: p.p5 },
    { label: "P25", value: p.p25 },
    { label: "P50", value: p.p50 },
    { label: "P75", value: p.p75 },
    { label: "P95", value: p.p95 },
  ];
  const max = Math.max(...bars.map((b) => Math.abs(b.value)), 1);

  return (
    <div className="rounded-xl border border-zinc-100 bg-zinc-50/50 p-4">
      <p className="mb-3 text-xs font-bold uppercase tracking-wide text-zinc-500">
        Monte Carlo — {tri(locale, "percentis VPL", "NPV percentiles", "percentiles VAN")} ({latest.iterations.toLocaleString(intlLocale)} {tri(locale, "iter.", "iter.", "itér.")})
      </p>
      <div className="flex h-36 items-end gap-2">
        {bars.map((b, i) => (
          <div key={b.label} className="flex flex-1 flex-col items-center gap-1">
            <span className="text-[9px] font-semibold text-zinc-500">{formatNumber(b.value, undefined, intlLocale)}</span>
            <div
              className="va-bar-grow w-full origin-bottom rounded-t bg-gradient-to-t from-[#047857] to-emerald-600"
              style={{ height: `${Math.max(8, (Math.abs(b.value) / max) * 100)}%`, animationDelay: `${i * 40}ms` }}
            />
            <span className="text-[10px] text-zinc-400">{b.label}</span>
          </div>
        ))}
      </div>
      <p className="mt-2 text-center text-xs text-teal-700">
        {tri(locale, "Prob. VPL > 0:", "Prob. NPV > 0:", "Prob. VAN > 0:")} {formatNumber(latest.results.probability_npv_positive ?? 0, undefined, intlLocale)}%
      </p>
    </div>
  );
}

export function ScenarioCompareChart({
  data,
  locale,
}: {
  data: ScenarioAnalysisResult;
  locale?: string;
}) {
  const { locale: ctxLocale, intlLocale } = useI18n();
  const effLocale = locale ?? ctxLocale;
  const scenarios = data.scenarios ?? [];
  if (!scenarios.length) return null;

  const maxAbs = Math.max(...scenarios.map((s) => Math.abs(s.npv)), 1);
  const colors = ["bg-emerald-500", "bg-teal-500", "bg-amber-500", "bg-rose-500"];

  return (
    <div className="rounded-xl border border-zinc-100 bg-white p-4 shadow-sm">
      <p className="mb-3 text-xs font-bold uppercase tracking-wide text-zinc-500">
        {tri(
          effLocale,
          "Cenários Macroeconómicos SADC — VPL & DSCR comparáveis",
          "SADC Macro Scenarios — Comparative NPV & DSCR",
          "Scénarios Macroéconomiques SADC — VAN & DSCR comparatifs",
        )}
      </p>
      <div className="space-y-3">
        {scenarios.map((row, i) => {
          const extra = row as unknown as {
            revenue_growth_rate?: string;
            inflation_rate?: string;
            dscr_min?: number | null;
          };
          return (
            <div key={row.code}>
              <div className="mb-1 flex flex-wrap justify-between gap-2 text-xs">
                <span className="font-semibold text-zinc-700">
                  {row.label}
                  {extra.revenue_growth_rate ? (
                    <span className="ml-1.5 text-[11px] font-normal text-zinc-500">
                      ({tri(effLocale, "Cresc.", "Growth", "Croiss.")} {extra.revenue_growth_rate}% · {tri(effLocale, "Infl.", "Infl.", "Infl.")} {extra.inflation_rate ?? "—"}%)
                    </span>
                  ) : null}
                </span>
                <span className="text-zinc-500">
                  {tri(effLocale, "VPL", "NPV", "VAN")} {formatNumber(row.npv, undefined, intlLocale)} · {tri(effLocale, "TIR", "IRR", "TRI")} {row.irr != null ? `${formatNumber(row.irr, undefined, intlLocale)}%` : "—"}
                  {extra.dscr_min != null ? ` · DSCR ${formatNumber(extra.dscr_min, "x", intlLocale)}` : ""}
                </span>
              </div>
              <div className="h-2.5 overflow-hidden rounded-full bg-zinc-100">
                <div
                  className={cn("h-full rounded-full transition-[width,background-color,opacity] duration-700", colors[i % colors.length])}
                  style={{ width: `${Math.min(100, (Math.abs(row.npv) / maxAbs) * 100)}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function CashFlowSparkline({ values, color = "#14b8a6" }: { values: number[]; color?: string }) {
  if (values.length < 2) return null;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const w = 140;
  const h = 40;
  const pts = values
    .map((v, i) => {
      const x = (i / (values.length - 1)) * w;
      const y = h - ((v - min) / range) * h;
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <svg width={w} height={h} className="overflow-visible">
      <polyline fill="none" stroke={color} strokeWidth="2" points={pts} className="va-chart-line-in" />
    </svg>
  );
}

export function LegalDepreciationChart({
  schedule,
  currency,
  locale,
}: {
  schedule: LegalDepreciationSchedule;
  currency: string;
  locale?: string;
}) {
  const { locale: ctxLocale } = useI18n();
  const effLocale = locale ?? ctxLocale;
  const classes = (schedule.classes ?? []).filter((c) => c.gross_value_base > 0);
  if (!classes.length) return null;
  const maxGross = Math.max(...classes.map((c) => c.gross_value_base), 1);

  return (
    <div className="mb-3 rounded-lg border border-emerald-100 bg-white p-3">
      <div className="mb-2 flex items-center justify-between text-[11px] font-semibold uppercase tracking-wide text-emerald-900">
        <span>
          {tri(
            effLocale,
            "Imobilizado Bruto vs Quota Anual por Classe",
            "Asset Class Capex vs Annual Depreciation",
            "Immobilisations Brutes vs Dotation Annuelle par Classe",
          )}
        </span>
        <span className="font-mono text-[10px] text-zinc-500">
          {tri(effLocale, "Vida Média:", "Weighted Life:", "Durée Moyenne :")}{" "}
          {schedule.weighted_useful_life_years.toFixed(1)}{" "}
          {tri(effLocale, "anos", "yrs", "ans")}
        </span>
      </div>
      <div className="space-y-2">
        {classes.map((c) => {
          const lbl = tri(effLocale, c.label_pt || c.label, c.label_en || c.label, c.label_en || c.label);
          const grossW = Math.max(4, Math.min(100, (c.gross_value_base / maxGross) * 100));
          const depW = Math.max(c.annual_depreciation_base > 0 ? 3 : 0, Math.min(100, (c.annual_depreciation_base / maxGross) * 100));
          return (
            <div key={c.code} className="text-[11px]">
              <div className="mb-0.5 flex items-center justify-between gap-2">
                <span className="truncate font-medium text-zinc-700">{lbl}</span>
                <span className="shrink-0 tabular-nums text-zinc-600">
                  {formatCompactMoney(c.gross_value_base, currency)} · {c.rate_pct.toFixed(1)}% ({formatCompactMoney(c.annual_depreciation_base, currency)}/{tri(effLocale, "ano", "yr", "an")})
                </span>
              </div>
              <div className="relative h-2 overflow-hidden rounded-full bg-zinc-100">
                <div className="h-full rounded-full bg-emerald-200" style={{ width: `${grossW}%` }} />
                {depW > 0 ? (
                  <div className="absolute left-0 top-0 h-full rounded-full bg-emerald-700" style={{ width: `${depW}%` }} />
                ) : null}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function CostCenterBreakdownChart({
  analytics,
  currency,
  locale,
}: {
  analytics: CostCenterAnalytics;
  currency: string;
  locale?: string;
}) {
  const { locale: ctxLocale } = useI18n();
  const effLocale = locale ?? ctxLocale;
  const centers = analytics.centers ?? [];
  if (!centers.length) return null;
  const maxVal = Math.max(...centers.map((c) => Math.max(c.capex_base, c.opex_base)), 1);

  return (
    <div className="mb-3 rounded-lg border border-slate-200 bg-white p-3">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-[11px] font-semibold uppercase tracking-wide text-slate-800">
        <span>
          {tri(
            effLocale,
            "Distribuição CAPEX vs OPEX Anual por Centro de Custos",
            "CAPEX vs Annual OPEX by Cost Center",
            "Répartition CAPEX vs OPEX Annuel par Centre de Coûts",
          )}
        </span>
        <div className="flex items-center gap-3 text-[10px] font-medium normal-case text-zinc-500">
          <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-teal-600" /> CAPEX</span>
          <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-amber-500" /> OPEX</span>
        </div>
      </div>
      <div className="space-y-2">
        {centers.map((cc) => {
          const lbl = tri(effLocale, cc.label_pt || cc.label, cc.label_en || cc.label, cc.label_en || cc.label);
          const cW = cc.capex_base > 0 ? Math.max(3, Math.min(100, (cc.capex_base / maxVal) * 100)) : 0;
          const oW = cc.opex_base > 0 ? Math.max(3, Math.min(100, (cc.opex_base / maxVal) * 100)) : 0;
          return (
            <div key={cc.code} className="text-[11px]">
              <div className="mb-0.5 flex items-center justify-between gap-2">
                <span className="truncate font-medium text-zinc-700">{lbl}</span>
                <span className="shrink-0 tabular-nums text-zinc-600">
                  CAPEX {formatCompactMoney(cc.capex_base, currency)} · OPEX {formatCompactMoney(cc.opex_base, currency)}
                </span>
              </div>
              <div className="grid grid-cols-1 gap-1">
                <div className="h-1.5 overflow-hidden rounded-full bg-zinc-100">
                  <div className="h-full rounded-full bg-teal-600" style={{ width: `${cW}%` }} />
                </div>
                <div className="h-1.5 overflow-hidden rounded-full bg-zinc-100">
                  <div className="h-full rounded-full bg-amber-500" style={{ width: `${oW}%` }} />
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

