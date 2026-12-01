"use client";

import { useState } from "react";
import type {
  CashFlowProjection,
  CostCenterAnalytics,
  LegalDepreciationSchedule,
  MonteCarloResult,
  ScenarioAnalysisResult,
} from "@/lib/types/analysis";
import { cn } from "@/lib/utils/cn";
import { formatNumber } from "@/lib/utils/format";

function formatCompactMoney(value: number, currency: string): string {
  const abs = Math.abs(value);
  const sign = value < 0 ? "-" : "";
  if (abs >= 1_000_000_000) return `${sign}${(abs / 1_000_000_000).toFixed(1)}B ${currency}`;
  if (abs >= 1_000_000) return `${sign}${(abs / 1_000_000).toFixed(1)}M ${currency}`;
  if (abs >= 1_000) return `${sign}${(abs / 1_000).toFixed(0)}k ${currency}`;
  return `${sign}${abs.toFixed(0)} ${currency}`;
}

function formatAxisTick(value: number): string {
  if (value === 0) return "0";
  const abs = Math.abs(value);
  const sign = value < 0 ? "-" : "";
  if (abs >= 1_000_000_000) return `${sign}${(abs / 1_000_000_000).toFixed(1)}B`;
  if (abs >= 1_000_000) return `${sign}${Number((abs / 1_000_000).toFixed(1))}M`;
  if (abs >= 1_000) return `${sign}${Math.round(abs / 1_000)}k`;
  return `${sign}${Math.round(abs)}`;
}

export function CumulativeCashFlowAreaChart({
  cashFlows,
  currency,
  intlLocale = "pt-AO",
}: {
  cashFlows: CashFlowProjection;
  currency: string;
  intlLocale?: string;
}) {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const years = cashFlows.years ?? [];
  const values = cashFlows.cumulative_fcf ?? [];
  if (years.length < 2 || values.length < 2) return null;

  const w = 520;
  const h = 330;
  const padL = 56;
  const padR = 20;
  const padT = 22;
  const padB = 46;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const rawMin = Math.min(0, ...values);
  const rawMax = Math.max(0, ...values);
  const span = rawMax - rawMin || 1;
  const minV = rawMin - span * 0.08;
  const maxV = rawMax + span * 0.1;
  const vRange = maxV - minV || 1;

  const xAt = (i: number) => padL + (i / (values.length - 1)) * plotW;
  const yAt = (v: number) => padT + ((maxV - v) / vRange) * plotH;
  const yZero = Math.min(padT + plotH, Math.max(padT, yAt(0)));
  const zeroPct = Math.max(0, Math.min(100, ((yZero - padT) / plotH) * 100));

  const points = values.map((v, i) => ({ x: xAt(i), y: yAt(v), year: years[i]!, val: v }));
  const linePath = points.map((pt, i) => `${i === 0 ? "M" : "L"}${pt.x.toFixed(1)},${pt.y.toFixed(1)}`).join(" ");
  const areaPath = `${linePath} L${points[points.length - 1]!.x.toFixed(1)},${yZero.toFixed(1)} L${points[0]!.x.toFixed(1)},${yZero.toFixed(1)} Z`;

  const ticks = [maxV, (maxV + 0) / 2, 0, minV < -0.01 ? minV : null].filter(
    (t): t is number => t !== null,
  );
  const uniqueTicks = Array.from(new Set(ticks.map((t) => Number(t.toFixed(2)))));

  const activePoint = hoveredIdx !== null ? points[hoveredIdx] : null;
  const horizonOp = years.filter((y) => y > 0).length || years.length - 1;

  return (
    <div className="flex h-full flex-col justify-between rounded-2xl border border-zinc-200/80 bg-white p-5 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-zinc-900">
            Tendência do Fluxo de Caixa Acumulado ({horizonOp} Anos)
          </h3>
          <p className="text-xs text-zinc-500">
            Evolução acumulada a partir do Ano 0 ({formatCompactMoney(values[0] ?? 0, currency)})
          </p>
        </div>
        {activePoint ? (
          <div className="rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 py-1 text-xs">
            <span className="font-semibold text-zinc-700">
              {activePoint.year === 0 ? "Ano 0" : `Ano ${activePoint.year}`}:
            </span>{" "}
            <span
              className={cn(
                "font-bold tabular-nums",
                activePoint.val >= 0 ? "text-emerald-700" : "text-rose-600",
              )}
            >
              {formatNumber(activePoint.val, currency, intlLocale)}
            </span>
          </div>
        ) : null}
      </div>

      <svg viewBox={`0 0 ${w} ${h}`} className="w-full overflow-visible select-none">
        <defs>
          <linearGradient id="cfSplitFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#10b981" stopOpacity="0.48" />
            <stop offset={`${zeroPct}%`} stopColor="#34d399" stopOpacity="0.22" />
            <stop offset={`${zeroPct}%`} stopColor="#fb7185" stopOpacity="0.22" />
            <stop offset="100%" stopColor="#e11d48" stopOpacity="0.38" />
          </linearGradient>
          <linearGradient id="cfSplitStroke" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#059669" />
            <stop offset={`${zeroPct}%`} stopColor="#0d9488" />
            <stop offset={`${zeroPct}%`} stopColor="#e11d48" />
            <stop offset="100%" stopColor="#be123c" />
          </linearGradient>
        </defs>

        {uniqueTicks.map((tick, idx) => {
          const y = yAt(tick);
          const isZero = Math.abs(tick) < 1e-6;
          return (
            <g key={idx}>
              <line
                x1={padL}
                y1={y}
                x2={w - padR}
                y2={y}
                stroke={isZero ? "#94a3b8" : "#f1f5f9"}
                strokeWidth={isZero ? 1.25 : 1}
                strokeDasharray={isZero ? "4 3" : undefined}
              />
              <text
                x={padL - 8}
                y={y + 3.5}
                textAnchor="end"
                className="fill-zinc-400 text-[10px] tabular-nums"
              >
                {formatAxisTick(tick)}
              </text>
            </g>
          );
        })}

        <path d={areaPath} fill="url(#cfSplitFill)" />
        <path
          d={linePath}
          fill="none"
          stroke="url(#cfSplitStroke)"
          strokeWidth={2.5}
          strokeLinejoin="round"
          strokeLinecap="round"
        />

        {points.map((pt, i) => {
          const hovered = hoveredIdx === i;
          const positive = pt.val >= 0;
          return (
            <g
              key={pt.year}
              className="cursor-pointer"
              onMouseEnter={() => setHoveredIdx(i)}
              onMouseLeave={() => setHoveredIdx(null)}
            >
              <rect
                x={pt.x - plotW / (points.length * 2)}
                y={padT}
                width={plotW / points.length}
                height={plotH}
                fill="transparent"
              />
              <circle
                cx={pt.x}
                cy={pt.y}
                r={hovered ? 5 : 3.2}
                fill={positive ? "#059669" : "#e11d48"}
                stroke="#ffffff"
                strokeWidth={1.8}
              />
              <text
                x={pt.x}
                y={h - 22}
                textAnchor="middle"
                className={cn(
                  "text-[10.5px]",
                  hovered ? "fill-zinc-900 font-semibold" : "fill-zinc-500",
                )}
              >
                {pt.year === 0 ? "0" : pt.year}
              </text>
            </g>
          );
        })}

        <text
          x={padL + plotW / 2}
          y={h - 5}
          textAnchor="middle"
          className="fill-zinc-500 text-[10.5px] font-medium"
        >
          {intlLocale.startsWith("en") ? "Year" : "Ano"}
        </text>
      </svg>
    </div>
  );
}

export function OperationalPerformanceBarChart({
  cashFlows,
  currency,
  intlLocale = "pt-AO",
}: {
  cashFlows: CashFlowProjection;
  currency: string;
  intlLocale?: string;
}) {
  const [hoveredYearIdx, setHoveredYearIdx] = useState<number | null>(null);
  const years = cashFlows.years ?? [];
  const opIndices = years
    .map((y, idx) => ({ y, idx }))
    .filter((entry) => entry.y > 0)
    .slice(0, 7);

  if (opIndices.length === 0) return null;

  const seriesData = opIndices.map(({ y, idx }) => ({
    label: `Ano ${y}`,
    revenue: cashFlows.revenue[idx] ?? 0,
    ebitda: cashFlows.ebitda[idx] ?? 0,
    fcf: cashFlows.free_cash_flow[idx] ?? 0,
  }));

  const allVals = seriesData.flatMap((d) => [d.revenue, d.ebitda, d.fcf]);
  const maxPos = Math.max(0, ...allVals);
  const minNeg = Math.min(0, ...allVals);
  const span = maxPos - minNeg || 1;

  const w = 520;
  const h = 195;
  const padL = 52;
  const padR = 14;
  const padT = 16;
  const padB = 26;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;
  const yZero = padT + (maxPos / span) * plotH;

  const groupW = plotW / seriesData.length;
  const barW = Math.min(18, Math.max(8, (groupW - 16) / 3));

  const ticks = [maxPos, maxPos * 0.5, 0, minNeg < -0.01 ? minNeg : null].filter(
    (t): t is number => t !== null,
  );

  const active = hoveredYearIdx !== null ? seriesData[hoveredYearIdx] : null;

  return (
    <div className="rounded-2xl border border-zinc-200/80 bg-white p-4 shadow-sm">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-zinc-900">
          Desempenho Operacional por Ano (Anos 1 a {opIndices.length})
        </h3>
        <div className="flex flex-wrap items-center gap-3 text-[11px] text-zinc-600">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
            Receita Total
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-slate-800" />
            EBITDA
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
            Fluxo de Caixa Livre
          </span>
        </div>
      </div>

      {active ? (
        <div className="mb-2 flex flex-wrap gap-3 rounded-lg bg-zinc-50 px-3 py-1.5 text-[11px]">
          <span className="font-semibold text-zinc-800">{active.label}:</span>
          <span className="text-emerald-700">
            Receita {formatNumber(active.revenue, currency, intlLocale)}
          </span>
          <span className="text-slate-800">
            EBITDA {formatNumber(active.ebitda, currency, intlLocale)}
          </span>
          <span className={active.fcf >= 0 ? "text-teal-700" : "text-rose-600"}>
            FCF {formatNumber(active.fcf, currency, intlLocale)}
          </span>
        </div>
      ) : null}

      <svg viewBox={`0 0 ${w} ${h}`} className="w-full overflow-visible select-none">
        {ticks.map((tick, idx) => {
          const y = padT + ((maxPos - tick) / span) * plotH;
          const isZero = Math.abs(tick) < 1e-6;
          return (
            <g key={idx}>
              <line
                x1={padL}
                y1={y}
                x2={w - padR}
                y2={y}
                stroke={isZero ? "#94a3b8" : "#f1f5f9"}
                strokeWidth={isZero ? 1.2 : 1}
              />
              <text
                x={padL - 6}
                y={y + 3.5}
                textAnchor="end"
                className="fill-zinc-400 text-[10px] tabular-nums"
              >
                {formatAxisTick(tick)}
              </text>
            </g>
          );
        })}

        {seriesData.map((d, gIdx) => {
          const cx = padL + groupW * gIdx + groupW / 2;
          const bars = [
            { val: d.revenue, color: "#6ee7b7" },
            { val: d.ebitda, color: d.ebitda >= 0 ? "#1e293b" : "#be123c" },
            { val: d.fcf, color: d.fcf >= 0 ? "#cbd5e1" : "#fb7185" },
          ];
          const startX = cx - (bars.length * barW + (bars.length - 1) * 3) / 2;

          return (
            <g
              key={d.label}
              className="cursor-pointer"
              onMouseEnter={() => setHoveredYearIdx(gIdx)}
              onMouseLeave={() => setHoveredYearIdx(null)}
            >
              <rect
                x={padL + groupW * gIdx}
                y={padT}
                width={groupW}
                height={plotH}
                fill={hoveredYearIdx === gIdx ? "#f8fafc" : "transparent"}
                rx={4}
              />
              {bars.map((b, bIdx) => {
                const bh = Math.max(2, (Math.abs(b.val) / span) * plotH);
                const by = b.val >= 0 ? yZero - bh : yZero;
                const bx = startX + bIdx * (barW + 3);
                return (
                  <rect
                    key={bIdx}
                    x={bx}
                    y={by}
                    width={barW}
                    height={bh}
                    rx={3}
                    fill={b.color}
                  />
                );
              })}
              <text
                x={cx}
                y={h - 6}
                textAnchor="middle"
                className="fill-zinc-500 text-[10.5px]"
              >
                {d.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

const DONUT_COLORS = ["#1e293b", "#475569", "#6ee7b7", "#cbd5e1", "#0d9488", "#f59e0b"];

export interface DonutSlice {
  label: string;
  value: number;
}

export function CostBreakdownDonutChart({
  title,
  slices,
  total,
  currency,
}: {
  title: string;
  slices: DonutSlice[];
  total: number;
  currency: string;
}) {
  const positiveSlices = slices.filter((s) => s.value > 0);
  const sumSlices = positiveSlices.reduce((acc, s) => acc + s.value, 0) || total || 1;
  const r = 38;
  const cx = 48;
  const cy = 48;
  const circ = 2 * Math.PI * r;

  const computedSlices = positiveSlices.reduce<
    Array<{ label: string; segLen: number; dashOffset: number }>
  >((acc, s) => {
    const frac = s.value / sumSlices;
    const segLen = Math.max(0, frac * circ - 1.5);
    const prevArc = acc.reduce((sum, item) => sum + item.segLen + 1.5, 0);
    acc.push({ label: s.label, segLen, dashOffset: -prevArc });
    return acc;
  }, []);

  return (
    <div className="rounded-2xl border border-zinc-200/80 bg-white p-4 shadow-sm">
      <h4 className="mb-3 text-sm font-semibold text-zinc-900">{title}</h4>
      <div className="flex items-center gap-4">
        <div className="relative h-24 w-24 shrink-0">
          <svg viewBox="0 0 96 96" className="h-24 w-24 -rotate-90">
            <circle cx={cx} cy={cy} r={r} fill="none" stroke="#f1f5f9" strokeWidth={14} />
            {computedSlices.map((s, idx) => (
              <circle
                key={s.label}
                cx={cx}
                cy={cy}
                r={r}
                fill="none"
                stroke={DONUT_COLORS[idx % DONUT_COLORS.length]}
                strokeWidth={14}
                strokeDasharray={`${s.segLen} ${circ}`}
                strokeDashoffset={s.dashOffset}
              />
            ))}
          </svg>
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center leading-tight">
            <span className="text-[9px] font-medium text-zinc-400">Total:</span>
            <span className="text-[10.5px] font-bold text-zinc-900 tabular-nums">
              {formatCompactMoney(total || sumSlices, currency)}
            </span>
          </div>
        </div>

        <ul className="min-w-0 flex-1 space-y-1.5 text-xs">
          {positiveSlices.slice(0, 5).map((s, idx) => {
            const pct = ((s.value / sumSlices) * 100).toFixed(0);
            return (
              <li key={s.label} className="flex items-center justify-between gap-2">
                <span className="flex min-w-0 items-center gap-1.5 text-zinc-600">
                  <span
                    className="h-2 w-2 shrink-0 rounded-full"
                    style={{ backgroundColor: DONUT_COLORS[idx % DONUT_COLORS.length] }}
                  />
                  <span className="truncate">{s.label}</span>
                </span>
                <span className="shrink-0 font-medium tabular-nums text-zinc-500">{pct}%</span>
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}

export function MonteCarloChart({ runs }: { runs: MonteCarloResult[] }) {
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
        Monte Carlo — percentis VPL ({latest.iterations.toLocaleString()} iter.)
      </p>
      <div className="flex h-36 items-end gap-2">
        {bars.map((b, i) => (
          <div key={b.label} className="flex flex-1 flex-col items-center gap-1">
            <span className="text-[9px] font-semibold text-zinc-500">{formatNumber(b.value)}</span>
            <div
              className="va-bar-grow w-full origin-bottom rounded-t bg-gradient-to-t from-violet-600 to-teal-400"
              style={{ height: `${Math.max(8, (Math.abs(b.value) / max) * 100)}%`, animationDelay: `${i * 40}ms` }}
            />
            <span className="text-[10px] text-zinc-400">{b.label}</span>
          </div>
        ))}
      </div>
      <p className="mt-2 text-center text-xs text-teal-700">
        Prob. VPL &gt; 0: {formatNumber(latest.results.probability_npv_positive ?? 0)}%
      </p>
    </div>
  );
}

export function ScenarioCompareChart({
  data,
  locale = "pt",
}: {
  data: ScenarioAnalysisResult;
  locale?: string;
}) {
  const isEn = locale === "en";
  const scenarios = data.scenarios ?? [];
  if (!scenarios.length) return null;

  const maxAbs = Math.max(...scenarios.map((s) => Math.abs(s.npv)), 1);
  const colors = ["bg-emerald-500", "bg-teal-500", "bg-amber-500", "bg-rose-500"];

  return (
    <div className="rounded-xl border border-zinc-100 bg-white p-4 shadow-sm">
      <p className="mb-3 text-xs font-bold uppercase tracking-wide text-zinc-500">
        {isEn ? "SADC Macro Scenarios — Comparative NPV & DSCR" : "Cenários Macroeconómicos SADC — VPL & DSCR comparáveis"}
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
                      ({isEn ? "Growth" : "Cresc."} {extra.revenue_growth_rate}% · {isEn ? "Infl." : "Infl."} {extra.inflation_rate ?? "—"}%)
                    </span>
                  ) : null}
                </span>
                <span className="text-zinc-500">
                  {isEn ? "NPV" : "VPL"} {formatNumber(row.npv)} · {isEn ? "IRR" : "TIR"} {row.irr != null ? `${formatNumber(row.irr)}%` : "—"}
                  {extra.dscr_min != null ? ` · DSCR ${formatNumber(extra.dscr_min, "x")}` : ""}
                </span>
              </div>
              <div className="h-2.5 overflow-hidden rounded-full bg-zinc-100">
                <div
                  className={cn("h-full rounded-full transition-all duration-700", colors[i % colors.length])}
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
  locale = "pt",
}: {
  schedule: LegalDepreciationSchedule;
  currency: string;
  locale?: string;
}) {
  const isEn = locale === "en";
  const classes = (schedule.classes ?? []).filter((c) => c.gross_value_base > 0);
  if (!classes.length) return null;
  const maxGross = Math.max(...classes.map((c) => c.gross_value_base), 1);

  return (
    <div className="mb-3 rounded-lg border border-emerald-100 bg-white p-3">
      <div className="mb-2 flex items-center justify-between text-[11px] font-semibold uppercase tracking-wide text-emerald-900">
        <span>{isEn ? "Asset Class Capex vs Annual Depreciation" : "Imobilizado Bruto vs Quota Anual por Classe"}</span>
        <span className="font-mono text-[10px] text-zinc-500">
          {isEn ? "Weighted Life:" : "Vida Média:"} {schedule.weighted_useful_life_years.toFixed(1)} {isEn ? "yrs" : "anos"}
        </span>
      </div>
      <div className="space-y-2">
        {classes.map((c) => {
          const lbl = isEn ? (c.label_en || c.label) : (c.label_pt || c.label);
          const grossW = Math.max(4, Math.min(100, (c.gross_value_base / maxGross) * 100));
          const depW = Math.max(c.annual_depreciation_base > 0 ? 3 : 0, Math.min(100, (c.annual_depreciation_base / maxGross) * 100));
          return (
            <div key={c.code} className="text-[11px]">
              <div className="mb-0.5 flex items-center justify-between gap-2">
                <span className="truncate font-medium text-zinc-700">{lbl}</span>
                <span className="shrink-0 tabular-nums text-zinc-600">
                  {formatCompactMoney(c.gross_value_base, currency)} · {c.rate_pct.toFixed(1)}% ({formatCompactMoney(c.annual_depreciation_base, currency)}/{isEn ? "yr" : "ano"})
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
  locale = "pt",
}: {
  analytics: CostCenterAnalytics;
  currency: string;
  locale?: string;
}) {
  const isEn = locale === "en";
  const centers = analytics.centers ?? [];
  if (!centers.length) return null;
  const maxVal = Math.max(...centers.map((c) => Math.max(c.capex_base, c.opex_base)), 1);

  return (
    <div className="mb-3 rounded-lg border border-slate-200 bg-white p-3">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-[11px] font-semibold uppercase tracking-wide text-slate-800">
        <span>{isEn ? "CAPEX vs Annual OPEX by Cost Center" : "Distribuição CAPEX vs OPEX Anual por Centro de Custos"}</span>
        <div className="flex items-center gap-3 text-[10px] font-medium normal-case text-zinc-500">
          <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-teal-600" /> CAPEX</span>
          <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-amber-500" /> OPEX</span>
        </div>
      </div>
      <div className="space-y-2">
        {centers.map((cc) => {
          const lbl = isEn ? (cc.label_en || cc.label) : (cc.label_pt || cc.label);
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
