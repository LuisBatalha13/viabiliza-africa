"use client";

import { useState } from "react";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type {
  CashFlowProjection,
  CostCenterAnalytics,
  FinancialAnalysis,
  IndicatorItem,
  LegalDepreciationSchedule,
  MonteCarloResult,
  ScenarioAnalysisResult,
} from "@/lib/types/analysis";
import { cn } from "@/lib/utils/cn";
import { formatIndicatorValue, formatNumber } from "@/lib/utils/format";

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
  locale,
  intlLocale,
}: {
  cashFlows: CashFlowProjection;
  currency: string;
  locale?: string;
  intlLocale?: string;
}) {
  const { locale: ctxLocale, intlLocale: ctxIntlLocale } = useI18n();
  const effLocale = locale ?? ctxLocale;
  const effIntlLocale = intlLocale ?? ctxIntlLocale;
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
            {tri(
              effLocale,
              `Tendência do Fluxo de Caixa Acumulado (${horizonOp} Anos)`,
              `Cumulative Cash Flow Trend (${horizonOp} Years)`,
              `Tendance des Flux de Trésorerie Cumulés (${horizonOp} ans)`,
            )}
          </h3>
          <p className="text-xs text-zinc-500">
            {tri(
              effLocale,
              `Evolução acumulada a partir do Ano 0 (${formatCompactMoney(values[0] ?? 0, currency)})`,
              `Cumulative evolution from Year 0 (${formatCompactMoney(values[0] ?? 0, currency)})`,
              `Évolution cumulée à partir de l'Année 0 (${formatCompactMoney(values[0] ?? 0, currency)})`,
            )}
          </p>
        </div>
        {activePoint ? (
          <div className="rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 py-1 text-xs">
            <span className="font-semibold text-zinc-700">
              {activePoint.year === 0
                ? tri(effLocale, "Ano 0", "Year 0", "Année 0")
                : tri(effLocale, `Ano ${activePoint.year}`, `Year ${activePoint.year}`, `Année ${activePoint.year}`)}
              :
            </span>{" "}
            <span
              className={cn(
                "font-bold tabular-nums",
                activePoint.val >= 0 ? "text-emerald-700" : "text-rose-600",
              )}
            >
              {formatNumber(activePoint.val, currency, effIntlLocale)}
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
          {tri(effLocale, "Ano", "Year", "Année")}
        </text>
      </svg>
    </div>
  );
}

export function OperationalPerformanceBarChart({
  cashFlows,
  currency,
  locale,
  intlLocale,
}: {
  cashFlows: CashFlowProjection;
  currency: string;
  locale?: string;
  intlLocale?: string;
}) {
  const { locale: ctxLocale, intlLocale: ctxIntlLocale } = useI18n();
  const effLocale = locale ?? ctxLocale;
  const effIntlLocale = intlLocale ?? ctxIntlLocale;
  const [hoveredYearIdx, setHoveredYearIdx] = useState<number | null>(null);
  const years = cashFlows.years ?? [];
  const opIndices = years
    .map((y, idx) => ({ y, idx }))
    .filter((entry) => entry.y > 0)
    .slice(0, 7);

  if (opIndices.length === 0) return null;

  const seriesData = opIndices.map(({ y, idx }) => ({
    label: tri(effLocale, `Ano ${y}`, `Yr ${y}`, `An ${y}`),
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
          {tri(
            effLocale,
            `Desempenho Operacional por Ano (Anos 1 a ${opIndices.length})`,
            `Annual Operating Performance (Years 1–${opIndices.length})`,
            `Performance Opérationnelle Annuelle (Ans 1 à ${opIndices.length})`,
          )}
        </h3>
        <div className="flex flex-wrap items-center gap-3 text-[11px] text-zinc-600">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
            {tri(effLocale, "Receita Total", "Total Revenue", "Revenu Total")}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-slate-800" />
            EBITDA
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
            {tri(effLocale, "Fluxo de Caixa Livre", "Free Cash Flow", "Flux de Trésorerie Libre")}
          </span>
        </div>
      </div>

      {active ? (
        <div className="mb-2 flex flex-wrap gap-3 rounded-lg bg-zinc-50 px-3 py-1.5 text-[11px]">
          <span className="font-semibold text-zinc-800">{active.label}:</span>
          <span className="text-emerald-700">
            {tri(effLocale, "Receita", "Revenue", "Revenu")} {formatNumber(active.revenue, currency, effIntlLocale)}
          </span>
          <span className="text-slate-800">
            EBITDA {formatNumber(active.ebitda, currency, effIntlLocale)}
          </span>
          <span className={active.fcf >= 0 ? "text-teal-700" : "text-rose-600"}>
            FCF {formatNumber(active.fcf, currency, effIntlLocale)}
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
              className="va-bar-grow w-full origin-bottom rounded-t bg-gradient-to-t from-violet-600 to-teal-400"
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

const EXEC_PALETTE = [
  "#0B1F3A",
  "#163258",
  "#2E75D3",
  "#1D5AB0",
  "#C6973F",
  "#D4B062",
  "#475569",
  "#94A3B8",
];

interface ExecDonutSlice {
  label: string;
  value: number;
  detail?: string;
}

function MinimalDonutChart({
  title,
  slices,
  centerTop,
  centerMain,
  centerSub,
  colorOffset = 0,
}: {
  title: string;
  slices: ExecDonutSlice[];
  centerTop?: string;
  centerMain: string;
  centerSub?: string;
  colorOffset?: number;
}) {
  const [hovered, setHovered] = useState<number | null>(null);
  const total = slices.reduce((acc, s) => acc + Math.max(0, s.value), 0) || 1;
  const radius = 58;
  const strokeW = 24;
  const circumference = 2 * Math.PI * radius;

  const segments = slices.reduce<
    Array<ExecDonutSlice & { color: string; pct: number; dash: number; offset: number }>
  >((acc, slice, idx) => {
    const val = Math.max(0, slice.value);
    const pct = (val / total) * 100;
    const prevSum = acc.reduce((s, item) => s + item.pct, 0);
    const dash = (pct / 100) * circumference;
    const offset = -((prevSum / 100) * circumference);
    acc.push({
      ...slice,
      color: EXEC_PALETTE[(idx + colorOffset) % EXEC_PALETTE.length]!,
      pct,
      dash,
      offset,
    });
    return acc;
  }, []);

  return (
    <div className="rounded-xl border border-zinc-200/90 bg-white p-4 shadow-sm">
      <h4 className="mb-3 text-center text-xs font-semibold text-slate-900">{title}</h4>
      <div className="flex flex-col items-center gap-4 sm:flex-row sm:justify-center">
        <div className="relative h-44 w-44 shrink-0">
          <svg viewBox="0 0 160 160" className="h-full w-full -rotate-90">
            <circle
              cx="80"
              cy="80"
              r={radius}
              fill="none"
              stroke="#f1f5f9"
              strokeWidth={strokeW}
            />
            {segments.map((seg, i) => (
              <circle
                key={seg.label}
                cx="80"
                cy="80"
                r={radius}
                fill="none"
                stroke={seg.color}
                strokeWidth={hovered === i ? strokeW + 3 : strokeW}
                strokeDasharray={`${seg.dash.toFixed(2)} ${circumference.toFixed(2)}`}
                strokeDashoffset={seg.offset.toFixed(2)}
                className="cursor-pointer transition-all"
                opacity={hovered !== null && hovered !== i ? 0.55 : 1}
                onMouseEnter={() => setHovered(i)}
                onMouseLeave={() => setHovered(null)}
              />
            ))}
          </svg>
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center px-4 text-center">
            {centerTop ? (
              <span className="text-[9px] font-semibold uppercase tracking-wide text-zinc-500">
                {centerTop}
              </span>
            ) : null}
            <span className="text-sm font-bold leading-tight text-slate-900">{centerMain}</span>
            {centerSub ? (
              <span className="mt-0.5 text-[9px] font-medium text-zinc-500">{centerSub}</span>
            ) : null}
          </div>
        </div>

        <div className="w-full max-w-[230px] space-y-1.5">
          {segments.map((seg, i) => (
            <div
              key={seg.label}
              onMouseEnter={() => setHovered(i)}
              onMouseLeave={() => setHovered(null)}
              className={cn(
                "flex cursor-default items-center justify-between gap-2 rounded px-1.5 py-0.5 text-[11px] transition-colors",
                hovered === i ? "bg-slate-100" : "",
              )}
            >
              <span className="flex min-w-0 items-center gap-1.5 text-zinc-700">
                <span
                  className="h-2.5 w-2.5 shrink-0 rounded-sm"
                  style={{ backgroundColor: seg.color }}
                />
                <span className="truncate">{seg.label}</span>
              </span>
              <span className="shrink-0 font-semibold tabular-nums text-slate-900">
                {seg.detail ?? `${seg.pct.toFixed(1)}%`}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function ExecutiveKpiDashboard({
  projectName,
  sector,
  currency,
  analysis,
  locale,
  intlLocale,
}: {
  projectName: string;
  sector: string;
  currency: string;
  analysis: FinancialAnalysis;
  locale?: string;
  intlLocale?: string;
}) {
  const { locale: ctxLocale, intlLocale: ctxIntlLocale } = useI18n();
  const effLocale = locale ?? ctxLocale;
  const effIntlLocale = intlLocale ?? ctxIntlLocale;
  const [hoveredYear, setHoveredYear] = useState<number | null>(null);
  const [hoveredTrendIdx, setHoveredTrendIdx] = useState<number | null>(null);
  const cf = analysis.cash_flows;
  const summary = analysis.indicators?.summary ?? {};
  const items = analysis.indicators?.items ?? [];
  const byCategory = analysis.indicators?.by_category ?? {};

  const yearsAll = cf?.years ?? [];
  const opIndices = yearsAll
    .map((y, idx) => ({ y, idx }))
    .filter((pair) => pair.y > 0);
  if (!opIndices.length && yearsAll.length > 0) {
    opIndices.push(...yearsAll.map((y, idx) => ({ y, idx })));
  }

  const horizon = opIndices.length;
  const rev = opIndices.map((p) => Number(cf?.revenue?.[p.idx] ?? 0));
  const opx = opIndices.map((p) => Number(cf?.opex?.[p.idx] ?? 0));
  const ebt = opIndices.map((p) => Number(cf?.ebitda?.[p.idx] ?? 0));
  const net = opIndices.map((p) => Number(cf?.net_income?.[p.idx] ?? 0));
  const fcff = opIndices.map((p) => Number(cf?.free_cash_flow?.[p.idx] ?? 0));
  const dscr = opIndices.map((p) =>
    cf?.dscr_annual?.[p.idx] !== null && cf?.dscr_annual?.[p.idx] !== undefined
      ? Number(cf.dscr_annual[p.idx])
      : null,
  );

  const numOr = (v: unknown, fallback = 0): number =>
    typeof v === "number" && Number.isFinite(v) ? v : fallback;
  const optNum = (v: unknown): number | null =>
    typeof v === "number" && Number.isFinite(v) ? v : null;

  const vpl = numOr(summary.vpl);
  const tir = optNum(summary.tir);
  const wacc = numOr(summary.discount_rate ?? analysis.assumptions?.discount_rate, 12);
  const i0 = numOr(cf?.global_investment_i0 ?? summary.initial_investment, 1);
  const pi = optNum(summary.pi) ?? (i0 > 0 ? 1 + vpl / i0 : 0);
  const avgRev = rev.length ? rev.reduce((a, b) => a + b, 0) / rev.length : 0;
  const safetyItem = items.find((i) => i.key.toLowerCase().includes("safety"));
  const breakEvenItem = items.find((i) => i.key.toLowerCase().includes("break_even"));
  const breakEvenRev = optNum(breakEvenItem?.value) ?? avgRev;
  const safetyPct = optNum(safetyItem?.value);
  const vuiffScore = optNum(summary.vuiff_score);

  const grossMargins = rev.map((r, i) => (r > 0 ? ((r - (opx[i] ?? 0)) / r) * 100 : 0));
  const ebitdaMargins = rev.map((r, i) => (r > 0 ? ((ebt[i] ?? 0) / r) * 100 : 0));
  const netMargins = rev.map((r, i) => (r > 0 ? ((net[i] ?? 0) / r) * 100 : 0));
  const rois = net.map((n) => (i0 > 0 ? (n / i0) * 100 : 0));
  const avgGross = grossMargins.length
    ? grossMargins.reduce((a, b) => a + b, 0) / grossMargins.length
    : numOr(summary.ebitda_margin, 0);

  // Chart 1: Annual Revenue, EBITDA & FCFF vertical bars
  const barSeriesVals = [...rev, ...ebt, ...fcff, 0];
  const barMin = Math.min(0, ...barSeriesVals);
  const barMax = Math.max(0, ...barSeriesVals);
  const barSpan = barMax - barMin || 1;
  const c1W = 540;
  const c1H = 230;
  const c1PadL = 52;
  const c1PadR = 16;
  const c1PadT = 22;
  const c1PadB = 34;
  const c1PlotW = c1W - c1PadL - c1PadR;
  const c1PlotH = c1H - c1PadT - c1PadB;
  const c1ZeroY = c1PadT + (barMax / barSpan) * c1PlotH;
  const yToC1 = (v: number) => c1PadT + ((barMax - v) / barSpan) * c1PlotH;
  const c1Ticks = Array.from(new Set([barMax, barMax / 2, 0, barMin < -1 ? barMin : 0]));

  // Chart 2: Horizontal Margins & ROI (Year 1 vs Year N vs Benchmark)
  const benchRows = [
    {
      label: tri(effLocale, "ROI Anual", "Annual ROI", "ROI Annuel"),
      y1: rois[0] ?? 0,
      yn: rois[rois.length - 1] ?? 0,
      bench: 20,
    },
    {
      label: tri(effLocale, "Margem Líquida", "Net Margin", "Marge Nette"),
      y1: netMargins[0] ?? 0,
      yn: netMargins[netMargins.length - 1] ?? 0,
      bench: 10,
    },
    {
      label: tri(effLocale, "Margem EBITDA", "EBITDA Margin", "Marge EBITDA"),
      y1: ebitdaMargins[0] ?? 0,
      yn: ebitdaMargins[ebitdaMargins.length - 1] ?? 0,
      bench: 25,
    },
    {
      label: tri(effLocale, "Margem Bruta", "Gross Margin", "Marge Brute"),
      y1: grossMargins[0] ?? 0,
      yn: grossMargins[grossMargins.length - 1] ?? 0,
      bench: 40,
    },
  ];
  const mMin = Math.min(-10, ...benchRows.flatMap((r) => [r.y1, r.yn, r.bench]));
  const mMax = Math.max(45, ...benchRows.flatMap((r) => [r.y1, r.yn, r.bench]));
  const mSpan = mMax - mMin || 1;
  const c2W = 540;
  const c2H = 230;
  const c2PadL = 104;
  const c2PadR = 18;
  const c2PadT = 20;
  const c2PadB = 34;
  const c2PlotW = c2W - c2PadL - c2PadR;
  const c2PlotH = c2H - c2PadT - c2PadB;
  const xToC2 = (v: number) => c2PadL + ((v - mMin) / mSpan) * c2PlotW;
  const c2ZeroX = xToC2(0);

  // Chart 3: Sectoral KPI Architecture Donut
  const dimNameMap: Record<string, string> = {
    anual: tri(effLocale, "Séries Anuais", "Annual Series", "Séries Annuelles"),
    series: tri(effLocale, "Séries Anuais", "Annual Series", "Séries Annuelles"),
    viabilidade: tri(effLocale, "Viabilidade", "Viability", "Faisabilité"),
    rentabilidade: tri(effLocale, "Rentabilidade", "Profitability", "Rentabilité"),
    eficiencia: tri(effLocale, "Eficiência", "Efficiency", "Efficience"),
    liquidez: tri(effLocale, "Liquidez", "Liquidity", "Liquidité"),
    endividamento: tri(effLocale, "Endividamento", "Leverage / Debt", "Endettement"),
    fluxo_caixa: tri(effLocale, "Fluxo de Caixa", "Cash Flow", "Flux de Trésorerie"),
    risco: tri(effLocale, "Risco", "Risk", "Risque"),
    valor: tri(effLocale, "Valor / EVA", "Value / EVA", "Valeur / EVA"),
    operacional: tri(effLocale, "Operacional", "Operational", "Opérationnel"),
    esg: "ESG",
    outros: tri(effLocale, "Outros", "Others", "Autres"),
  };
  const dimEntries = Object.entries(byCategory).filter(([, list]) => list.length > 0);
  const kpiDonutSlices: ExecDonutSlice[] = dimEntries.map(([k, list]) => ({
    label: dimNameMap[k] ?? k,
    value: list.length,
    detail: `${list.length}`,
  }));
  const totalKpiCount = items.length || dimEntries.reduce((s, [, l]) => s + l.length, 0);

  // Chart 4: CAPEX Structure Donut (Legal classes -> Cost centers fallback)
  const capexClasses = analysis.indicators?.legal_depreciation_schedule?.classes ?? [];
  const capexCenters = analysis.indicators?.cost_center_analytics?.centers ?? [];
  const capexTotal =
    analysis.indicators?.legal_depreciation_schedule?.total_capex_base ??
    numOr(cf?.capex_initial, i0);
  const debtRatioPct = numOr(summary.debt_ratio ?? analysis.assumptions?.debt_ratio, 40);
  const equityRatioPct = Math.max(0, 100 - debtRatioPct);
  const rawCapexSlices: ExecDonutSlice[] =
    capexClasses.length > 0
      ? capexClasses.map((c) => ({
          label: tri(effLocale, c.label_pt || c.label, c.label_en || c.label, c.label_en || c.label),
          value: c.gross_value_base,
          detail: `${formatCompactMoney(c.gross_value_base, currency)} · ${c.share_pct.toFixed(1)}%`,
        }))
      : capexCenters
          .filter((cc) => cc.capex_base > 0)
          .map((cc) => ({
            label: tri(effLocale, cc.label_pt || cc.label, cc.label_en || cc.label, cc.label_en || cc.label),
            value: cc.capex_base,
            detail: `${formatCompactMoney(cc.capex_base, currency)} · ${cc.capex_share_pct.toFixed(1)}%`,
          }));
  const equityVal = Math.max(0, (i0 * equityRatioPct) / 100);
  const debtVal = Math.max(0, (i0 * debtRatioPct) / 100);
  const capexSlices: ExecDonutSlice[] =
    rawCapexSlices.length > 0
      ? rawCapexSlices
      : [
          {
            label: tri(effLocale, "Capital Próprio", "Equity Capital", "Fonds Propres"),
            value: equityVal,
            detail: `${formatCompactMoney(equityVal, currency)} · ${equityRatioPct.toFixed(0)}%`,
          },
          ...(debtVal > 0
            ? [
                {
                  label: tri(effLocale, "Dívida Bancária", "Bank Debt", "Dette Bancaire"),
                  value: debtVal,
                  detail: `${formatCompactMoney(debtVal, currency)} · ${debtRatioPct.toFixed(0)}%`,
                },
              ]
            : []),
        ];

  // Chart 5: Efficiency, Profitability & DSCR Multi-Year Trend
  const tVals = [...grossMargins, ...ebitdaMargins, ...rois, 0];
  const tMin = Math.min(0, ...tVals);
  const tMax = Math.max(40, ...tVals);
  const tSpan = tMax - tMin || 1;
  const c5W = 760;
  const c5H = 195;
  const c5PadL = 44;
  const c5PadR = 20;
  const c5PadT = 18;
  const c5PadB = 30;
  const c5PlotW = c5W - c5PadL - c5PadR;
  const c5PlotH = c5H - c5PadT - c5PadB;
  const xToC5 = (i: number) =>
    horizon <= 1 ? c5PadL + c5PlotW / 2 : c5PadL + (i / (horizon - 1)) * c5PlotW;
  const yToC5 = (v: number) => c5PadT + ((tMax - v) / tSpan) * c5PlotH;
  const makePath = (arr: number[]) =>
    arr.map((v, i) => `${i === 0 ? "M" : "L"}${xToC5(i).toFixed(1)},${yToC5(v).toFixed(1)}`).join(" ");

  const spreadPp = tir !== null ? tir - wacc : null;
  const xStride = horizon > 12 ? Math.ceil(horizon / 8) : 1;
  const showXLabel = (idx: number) =>
    idx === horizon - 1 || (idx % xStride === 0 && horizon - 1 - idx >= 2);

  return (
    <div className="mb-5 rounded-xl border border-zinc-200 bg-gradient-to-b from-slate-50/80 to-white p-4 shadow-sm">
      <div className="border-b-2 border-[#C6973F] pb-2.5">
        <p className="text-xs font-extrabold uppercase tracking-wider text-[#0B1F3A]">
          {tri(
            effLocale,
            "VIABILIZA+ ÁFRICA — DASHBOARD EXECUTIVO DE KPIs",
            "VIABILIZA+ ÁFRICA — EXECUTIVE KPI DASHBOARD",
            "VIABILIZA+ ÁFRICA — TABLEAU DE BORD EXÉCUTIF DES KPI",
          )}
        </p>
        <p className="mt-0.5 text-[11px] text-zinc-500">
          {tri(effLocale, "Projecto:", "Project:", "Projet :")} <strong className="text-zinc-700">{projectName}</strong>
          {" · "}
          {tri(effLocale, "Sector:", "Sector:", "Secteur :")} <strong className="capitalize text-zinc-700">{sector.replace(/_/g, " ")}</strong>
          {" · "}
          {tri(effLocale, "Moeda:", "Currency:", "Devise :")} <strong className="text-zinc-700">{currency}</strong>
        </p>
      </div>

      {/* 5-Card Executive Strip */}
      <div className="mt-3.5 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
        <div
          className={cn(
            "rounded-lg border border-t-2 p-3",
            vpl > 0
              ? "border-emerald-200 border-t-[#C6973F] bg-emerald-50/50"
              : "border-rose-200 border-t-[#C6973F] bg-rose-50/60",
          )}
        >
          <p className="text-[10px] font-bold uppercase tracking-wide text-zinc-500">
            {tri(effLocale, "VPL (VALOR PRESENTE LÍQUIDO)", "NPV (NET PRESENT VALUE)", "VAN (VALEUR ACTUELLE NETTE)")}
          </p>
          <p className={cn("mt-1 text-base font-bold tabular-nums", vpl > 0 ? "text-emerald-800" : "text-rose-700")}>
            {formatCompactMoney(vpl, currency)}
          </p>
          <p className="mt-0.5 text-[10px] text-zinc-500">
            {tri(
              effLocale,
              `Critério: > 0 (${vpl > 0 ? "Viável" : "Não Viável"})`,
              `Criterion: > 0 (${vpl > 0 ? "Viable" : "Review"})`,
              `Critère : > 0 (${vpl > 0 ? "Viable" : "À revoir"})`,
            )}
          </p>
        </div>

        <div
          className={cn(
            "rounded-lg border border-t-2 p-3",
            spreadPp !== null && spreadPp > 0
              ? "border-emerald-200 border-t-[#C6973F] bg-emerald-50/50"
              : "border-rose-200 border-t-[#C6973F] bg-rose-50/60",
          )}
        >
          <p className="text-[10px] font-bold uppercase tracking-wide text-zinc-500">
            {tri(effLocale, "TIR vs WACC", "IRR vs WACC", "TRI vs WACC")}
          </p>
          <p
            className={cn(
              "mt-1 text-base font-bold tabular-nums",
              spreadPp !== null && spreadPp > 0 ? "text-emerald-800" : "text-rose-700",
            )}
          >
            {tir !== null ? `${tir.toFixed(2)}%` : tri(effLocale, "n.c.", "n/c", "n/c")} vs {wacc.toFixed(2)}%
          </p>
          <p className="mt-0.5 text-[10px] text-zinc-500">
            {spreadPp !== null
              ? `Spread: ${spreadPp >= 0 ? "+" : ""}${spreadPp.toFixed(2)} p.p.`
              : tri(effLocale, "TIR não convergente vs WACC", "Unconverged IRR vs WACC", "TRI non convergent vs WACC")}
          </p>
        </div>

        <div
          className={cn(
            "rounded-lg border border-t-2 p-3",
            pi > 1
              ? "border-emerald-200 border-t-[#C6973F] bg-emerald-50/50"
              : "border-rose-200 border-t-[#C6973F] bg-rose-50/60",
          )}
        >
          <p className="text-[10px] font-bold uppercase tracking-wide text-zinc-500">
            {tri(effLocale, "ÍNDICE RENTABILIDADE (IL)", "PROFITABILITY INDEX (PI)", "INDICE DE RENTABILITÉ (IR)")}
          </p>
          <p className={cn("mt-1 text-base font-bold tabular-nums", pi > 1 ? "text-emerald-800" : "text-rose-700")}>
            {pi.toFixed(2)}x
          </p>
          <p className="mt-0.5 text-[10px] text-zinc-500">
            {tri(effLocale, "Critério: > 1,00x por unidade investida", "Criterion: > 1.00x per unit invested", "Critère : > 1,00x par unité investie")}
          </p>
        </div>

        <div className="rounded-lg border border-zinc-200 border-t-2 border-t-[#C6973F] bg-white p-3">
          <p className="text-[10px] font-bold uppercase tracking-wide text-zinc-500">
            {tri(effLocale, "RECEITA BREAK-EVEN", "BREAK-EVEN REVENUE", "CHIFFRE D'AFFAIRES SEUIL")}
          </p>
          <p className="mt-1 text-base font-bold tabular-nums text-[#0B1F3A]">
            {formatCompactMoney(breakEvenRev, currency)}/{tri(effLocale, "ano", "yr", "an")}
          </p>
          <p className="mt-0.5 text-[10px] text-zinc-500">
            {safetyPct !== null
              ? `${tri(effLocale, "Margem Segurança:", "Safety Margin:", "Marge de Sécurité :")} ${safetyPct.toFixed(1)}%`
              : `${tri(effLocale, "Receita Média:", "Avg Revenue:", "Revenu Moyen :")} ${formatCompactMoney(avgRev, currency)}`}
          </p>
        </div>

        <div className="rounded-lg border border-amber-200 border-t-2 border-t-[#C6973F] bg-amber-50/60 p-3">
          <p className="text-[10px] font-bold uppercase tracking-wide text-zinc-500">
            {tri(effLocale, "MARGEM BRUTA / SCORE", "GROSS MARGIN / VUIFF", "MARGE BRUTE / SCORE")}
          </p>
          <p className="mt-1 text-base font-bold tabular-nums text-[#9A6F20]">
            {avgGross.toFixed(1)}%
            {vuiffScore !== null ? ` | ${vuiffScore.toFixed(0)}/100` : ""}
          </p>
          <p className="mt-0.5 text-[10px] text-zinc-500">
            {tri(effLocale, "Meta Sectorial: 40,0%", "Sector Target: 40.0%", "Objectif Sectoriel : 40,0%")}
          </p>
        </div>
      </div>

      {/* 2x2 Minimalist Dashboard Charts */}
      <div className="mt-4 grid gap-4 xl:grid-cols-2">
        {/* 1. Annual Financial Evolution */}
        {horizon > 0 ? (
          <div className="rounded-xl border border-zinc-200/90 bg-white p-4 shadow-sm">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <h4 className="text-xs font-semibold text-slate-900">
                {tri(
                  effLocale,
                  `1. Evolução Financeira Anual: Receita, EBITDA e FCFF (${currency})`,
                  `1. Annual Financial Evolution: Revenue, EBITDA & FCFF (${currency})`,
                  `1. Évolution Financière Annuelle : Revenu, EBITDA & FCFF (${currency})`,
                )}
              </h4>
              <div className="flex items-center gap-3 text-[10px] text-zinc-600">
                <span className="inline-flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-sm bg-[#0B1F3A]" /> {tri(effLocale, "Receita", "Revenue", "Revenu")}
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-sm bg-[#C6973F]" /> EBITDA
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded-sm bg-[#2E75D3]" /> FCFF
                </span>
              </div>
            </div>
            <svg viewBox={`0 0 ${c1W} ${c1H}`} className="w-full overflow-visible">
              {c1Ticks.map((tv) => {
                const y = yToC1(tv);
                return (
                  <g key={tv}>
                    <line
                      x1={c1PadL}
                      y1={y}
                      x2={c1W - c1PadR}
                      y2={y}
                      stroke={Math.abs(tv) < 0.01 ? "#64748b" : "#e2e8f0"}
                      strokeDasharray={Math.abs(tv) < 0.01 ? undefined : "3 3"}
                    />
                    <text x={c1PadL - 6} y={y + 3} textAnchor="end" fontSize="9.5" fill="#64748b">
                      {formatAxisTick(tv)}
                    </text>
                  </g>
                );
              })}
              {opIndices.map((p, idx) => {
                const slotW = c1PlotW / horizon;
                const barW = Math.min(14, Math.max(5, slotW * 0.22));
                const center = c1PadL + idx * slotW + slotW / 2;
                const bars = [
                  { val: rev[idx] ?? 0, x: center - barW * 1.55, color: "#0B1F3A" },
                  { val: ebt[idx] ?? 0, x: center - barW * 0.45, color: "#C6973F" },
                  { val: fcff[idx] ?? 0, x: center + barW * 0.65, color: "#2E75D3" },
                ];
                return (
                  <g
                    key={p.y}
                    onMouseEnter={() => setHoveredYear(idx)}
                    onMouseLeave={() => setHoveredYear(null)}
                    className="cursor-pointer"
                  >
                    {bars.map((b, bi) => {
                      const yV = yToC1(b.val);
                      const topY = Math.min(yV, c1ZeroY);
                      const height = Math.max(1.5, Math.abs(c1ZeroY - yV));
                      return (
                        <rect
                          key={bi}
                          x={b.x}
                          y={topY}
                          width={barW}
                          height={height}
                          rx={1.5}
                          fill={b.color}
                          opacity={hoveredYear !== null && hoveredYear !== idx ? 0.5 : 1}
                        />
                      );
                    })}
                    {showXLabel(idx) ? (
                      <text
                        x={center}
                        y={c1H - 12}
                        textAnchor="middle"
                        fontSize="10"
                        fill="#475569"
                      >
                        {tri(effLocale, `Ano ${p.y}`, `Yr ${p.y}`, `An ${p.y}`)}
                      </text>
                    ) : null}
                  </g>
                );
              })}
            </svg>
            {hoveredYear !== null ? (
              <p className="mt-1 text-center text-[11px] text-zinc-600">
                <strong>
                  {tri(effLocale, `Ano ${opIndices[hoveredYear]!.y}`, `Year ${opIndices[hoveredYear]!.y}`, `Année ${opIndices[hoveredYear]!.y}`)}
                </strong>
                {": "}
                {tri(effLocale, "Rec", "Rev", "Rev")} {formatNumber(rev[hoveredYear] ?? 0, undefined, effIntlLocale)} · EBITDA{" "}
                {formatNumber(ebt[hoveredYear] ?? 0, undefined, effIntlLocale)} · FCFF{" "}
                {formatNumber(fcff[hoveredYear] ?? 0, undefined, effIntlLocale)} {currency}
              </p>
            ) : null}
          </div>
        ) : null}

        {/* 2. Margins & Return (%): Year 1 vs Year N vs Benchmark */}
        <div className="rounded-xl border border-zinc-200/90 bg-white p-4 shadow-sm">
          <h4 className="mb-2 text-center text-xs font-semibold text-slate-900">
            {tri(
              effLocale,
              `2. Margens e Retorno (%): Ano 1 vs. Ano ${horizon || "N"} vs. Benchmark`,
              `2. Margins & Return (%): Year 1 vs. Year ${horizon || "N"} vs. Benchmark`,
              `2. Marges et Rendement (%) : An 1 vs An ${horizon || "N"} vs Référence`,
            )}
          </h4>
          <svg viewBox={`0 0 ${c2W} ${c2H}`} className="w-full overflow-visible">
            <line x1={c2ZeroX} y1={c2PadT} x2={c2ZeroX} y2={c2H - c2PadB} stroke="#64748b" />
            {[mMin, 0, mMax / 2, mMax].map((tv) => {
              const x = xToC2(tv);
              return (
                <g key={tv}>
                  <line
                    x1={x}
                    y1={c2PadT}
                    x2={x}
                    y2={c2H - c2PadB}
                    stroke="#e2e8f0"
                    strokeDasharray="3 3"
                  />
                  <text x={x} y={c2H - 12} textAnchor="middle" fontSize="9.5" fill="#64748b">
                    {tv.toFixed(0)}%
                  </text>
                </g>
              );
            })}
            {benchRows.map((row, idx) => {
              const rowH = c2PlotH / benchRows.length;
              const yTop = c2PadT + idx * rowH + 6;
              const barH = Math.max(7, (rowH - 16) / 3);
              const itemsRow = [
                { val: row.y1, color: "#94A3B8" },
                { val: row.yn, color: "#0B1F3A" },
                { val: row.bench, color: "#C6973F" },
              ];
              return (
                <g key={row.label}>
                  <text
                    x={c2PadL - 8}
                    y={yTop + barH * 1.8}
                    textAnchor="end"
                    fontSize="10"
                    fontWeight="600"
                    fill="#334155"
                  >
                    {row.label}
                  </text>
                  {itemsRow.map((it, ii) => {
                    const xVal = xToC2(it.val);
                    const startX = Math.min(xVal, c2ZeroX);
                    const wRect = Math.max(2, Math.abs(xVal - c2ZeroX));
                    return (
                      <rect
                        key={ii}
                        x={startX}
                        y={yTop + ii * (barH + 1.5)}
                        width={wRect}
                        height={barH}
                        rx={1.5}
                        fill={it.color}
                      />
                    );
                  })}
                </g>
              );
            })}
          </svg>
          <div className="mt-1 flex flex-wrap justify-center gap-4 text-[10px] text-zinc-600">
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-sm bg-[#94A3B8]" /> {tri(effLocale, "Ano 1 (%)", "Year 1 (%)", "An 1 (%)")}
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-sm bg-[#0B1F3A]" /> {tri(effLocale, `Ano ${horizon || "N"} (%)`, `Year ${horizon || "N"} (%)`, `An ${horizon || "N"} (%)`)}
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-sm bg-[#C6973F]" /> Benchmark (%)
            </span>
          </div>
        </div>

        {/* 3. Sectoral KPI Architecture Donut */}
        {kpiDonutSlices.length > 0 ? (
          <MinimalDonutChart
            title={tri(
              effLocale,
              `3. Arquitectura Sectorial dos ${totalKpiCount} KPIs por Dimensão`,
              `3. Sectoral Architecture of ${totalKpiCount} KPIs by Dimension`,
              `3. Architecture Sectorielle des ${totalKpiCount} KPIs par Dimension`,
            )}
            slices={kpiDonutSlices}
            centerMain={`${totalKpiCount} KPIs`}
            centerSub={`${kpiDonutSlices.length} ${tri(effLocale, "Dimensões", "Dimensions", "Dimensions")}`}
          />
        ) : null}

        {/* 4. Sectoral Investment (CAPEX) & Capital Donut */}
        {capexSlices.length > 0 ? (
          <MinimalDonutChart
            title={tri(
              effLocale,
              "4. Estrutura Sectorial do Investimento (CAPEX) e Capital",
              "4. Sectoral Investment Structure (CAPEX) & Capital",
              "4. Structure Sectorielle de l'Investissement (CAPEX) & Capital",
            )}
            slices={capexSlices}
            centerTop={tri(effLocale, "CAPEX Total", "Total CAPEX", "CAPEX Total")}
            centerMain={formatCompactMoney(capexTotal, currency)}
            centerSub={`${equityRatioPct.toFixed(0)}% ${tri(effLocale, "CP", "Eq", "FP")} / ${debtRatioPct.toFixed(0)}% ${tri(effLocale, "Dívida", "Debt", "Dette")}`}
            colorOffset={2}
          />
        ) : null}
      </div>

      {/* 5. Multi-Year Efficiency & Coverage Trend */}
      {horizon >= 2 ? (
        <div className="mt-4 rounded-xl border border-zinc-200/90 bg-white p-4 shadow-sm">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <h4 className="text-xs font-semibold text-slate-900">
              {tri(
                effLocale,
                "5. Tendência Anual de Eficiência, Margens e Retorno (%)",
                "5. Efficiency, Margin & Profitability Trajectory (%)",
                "5. Trajectoire Annuelle d'Efficience, Marges et Rentabilité (%)",
              )}
            </h4>
            <div className="flex flex-wrap items-center gap-3 text-[10px] text-zinc-600">
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-4 rounded bg-[#0B1F3A]" /> {tri(effLocale, "Margem Bruta", "Gross Margin", "Marge Brute")}
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-4 rounded bg-[#C6973F]" /> {tri(effLocale, "Margem EBITDA", "EBITDA Margin", "Marge EBITDA")}
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-4 rounded bg-[#2E75D3]" /> ROI s/ I₀
              </span>
            </div>
          </div>
          <svg viewBox={`0 0 ${c5W} ${c5H}`} className="w-full overflow-visible">
            {[tMax, (tMax + tMin) / 2, tMin].map((tv) => {
              const y = yToC5(tv);
              return (
                <g key={tv}>
                  <line x1={c5PadL} y1={y} x2={c5W - c5PadR} y2={y} stroke="#e2e8f0" strokeDasharray="3 3" />
                  <text x={c5PadL - 6} y={y + 3} textAnchor="end" fontSize="9.5" fill="#64748b">
                    {tv.toFixed(0)}%
                  </text>
                </g>
              );
            })}
            <path d={makePath(grossMargins)} fill="none" stroke="#0B1F3A" strokeWidth="2.2" />
            <path d={makePath(ebitdaMargins)} fill="none" stroke="#C6973F" strokeWidth="2.2" />
            <path d={makePath(rois)} fill="none" stroke="#2E75D3" strokeWidth="2" strokeDasharray="4 2" />
            {opIndices.map((p, idx) => (
              <g
                key={p.y}
                onMouseEnter={() => setHoveredTrendIdx(idx)}
                onMouseLeave={() => setHoveredTrendIdx(null)}
                className="cursor-pointer"
              >
                <circle cx={xToC5(idx)} cy={yToC5(grossMargins[idx] ?? 0)} r={hoveredTrendIdx === idx ? 4.5 : 3} fill="#0B1F3A" />
                <circle cx={xToC5(idx)} cy={yToC5(ebitdaMargins[idx] ?? 0)} r={hoveredTrendIdx === idx ? 4.5 : 3} fill="#C6973F" />
                <circle cx={xToC5(idx)} cy={yToC5(rois[idx] ?? 0)} r={hoveredTrendIdx === idx ? 4.5 : 3} fill="#2E75D3" />
                {showXLabel(idx) ? (
                  <text x={xToC5(idx)} y={c5H - 8} textAnchor="middle" fontSize="10" fill="#475569">
                    {tri(effLocale, `Ano ${p.y}`, `Yr ${p.y}`, `An ${p.y}`)}
                  </text>
                ) : null}
              </g>
            ))}
          </svg>
          {hoveredTrendIdx !== null ? (
            <p className="mt-1 text-center text-[11px] text-zinc-600">
              <strong>
                {tri(effLocale, `Ano ${opIndices[hoveredTrendIdx]!.y}`, `Year ${opIndices[hoveredTrendIdx]!.y}`, `Année ${opIndices[hoveredTrendIdx]!.y}`)}
              </strong>
              {" · "}
              {tri(effLocale, "Bruta:", "Gross:", "Brute :")} {(grossMargins[hoveredTrendIdx] ?? 0).toFixed(1)}% · EBITDA:{" "}
              {(ebitdaMargins[hoveredTrendIdx] ?? 0).toFixed(1)}% · ROI:{" "}
              {(rois[hoveredTrendIdx] ?? 0).toFixed(1)}%
              {dscr[hoveredTrendIdx] !== null
                ? ` · DSCR: ${dscr[hoveredTrendIdx]!.toFixed(2)}x`
                : ""}
            </p>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

const DIM_META: Record<
  string,
  { pt: string; en: string; fr: string; color: string; descPt: string; descEn: string; descFr: string }
> = {
  viabilidade: {
    pt: "Viabilidade",
    en: "Viability",
    fr: "Faisabilité",
    color: "#0B1F3A",
    descPt: "Decisão de investimento, VPL, TIR, Payback e margem de segurança",
    descEn: "Investment decision metrics, NPV, IRR, Payback, and safety margin",
    descFr: "Décision d'investissement, VAN, TRI, Payback et marge de sécurité",
  },
  rentabilidade: {
    pt: "Rentabilidade",
    en: "Profitability",
    fr: "Rentabilité",
    color: "#C6973F",
    descPt: "Margens operacionais, ROI, ROE, ROA, ROIC e retorno sobre capital",
    descEn: "Operating margins, ROI, ROE, ROA, ROIC, and return on capital",
    descFr: "Marges opérationnelles, ROI, ROE, ROA, ROIC et rendement du capital",
  },
  eficiencia: {
    pt: "Eficiência",
    en: "Efficiency",
    fr: "Efficience",
    color: "#2E75D3",
    descPt: "Rotação de activos, produtividade OPEX, CAGR e carga fiscal",
    descEn: "Asset turnover, OPEX efficiency, revenue CAGR, and effective tax load",
    descFr: "Rotation des actifs, efficience OPEX, TCAC des revenus et charge fiscale",
  },
  liquidez: {
    pt: "Liquidez & Dívida",
    en: "Liquidity & Debt",
    fr: "Liquidité & Dette",
    color: "#0F766E",
    descPt: "Cobertura DSCR, LLCR, ICR, capacidade de dívida e tesouraria",
    descEn: "DSCR, LLCR, ICR coverage, debt capacity, and liquidity ratios",
    descFr: "Couverture DSCR, LLCR, ICR, capacité d'endettement et trésorerie",
  },
  fluxo_caixa: {
    pt: "Fluxo de Caixa",
    en: "Cash Flow",
    fr: "Flux de Trésorerie",
    color: "#1E40AF",
    descPt: "Geração de FCFF, FCFE, CFADS, EBITDA acumulado e tesouraria livre",
    descEn: "FCFF, FCFE, CFADS generation, cumulative EBITDA, and free cash flow",
    descFr: "Génération de FCFF, FCFE, CFADS, EBITDA cumulé et trésorerie libre",
  },
  risco: {
    pt: "Risco & Sensibilidade",
    en: "Risk & Sensitivity",
    fr: "Risque & Sensibilité",
    color: "#B45309",
    descPt: "Volatilidade, ponto de equilíbrio, alavancagem e cobertura",
    descEn: "Volatility, break-even thresholds, leverage, and coverage cushion",
    descFr: "Volatilité, seuil de rentabilité, levier financier et coussin de couverture",
  },
  valor: {
    pt: "Valor / EVA",
    en: "Value / EVA",
    fr: "Valeur / EVA",
    color: "#4338CA",
    descPt: "Criação de valor económico (EVA), MVA, múltiplos e terminal value",
    descEn: "Economic Value Added (EVA), MVA, valuation multiples, and terminal value",
    descFr: "Création de valeur économique (EVA), MVA, multiples et valeur terminale",
  },
  anual: {
    pt: "Séries Anuais",
    en: "Annual Series",
    fr: "Séries Annuelles",
    color: "#334155",
    descPt: "Trajectória anual consolidada de Receita, EBITDA e FCFF ao longo do horizonte",
    descEn: "Consolidated annual Revenue, EBITDA, and FCFF trajectory over horizon",
    descFr: "Trajectoire annuelle consolidée des Revenus, EBITDA et FCFF sur l'horizon",
  },
  series: {
    pt: "Séries Anuais",
    en: "Annual Series",
    fr: "Séries Annuelles",
    color: "#334155",
    descPt: "Trajectória anual consolidada de Receita, EBITDA e FCFF ao longo do horizonte",
    descEn: "Consolidated annual Revenue, EBITDA, and FCFF trajectory over horizon",
    descFr: "Trajectoire annuelle consolidée des Revenus, EBITDA et FCFF sur l'horizon",
  },
  endividamento: {
    pt: "Endividamento",
    en: "Leverage",
    fr: "Endettement",
    color: "#0F766E",
    descPt: "Alavancagem financeira, dívida/EBITDA e perfil de amortização",
    descEn: "Financial leverage, debt/EBITDA, and amortization profile",
    descFr: "Levier financier, dette/EBITDA et profil d'amortissement",
  },
  operacional: {
    pt: "Operacional",
    en: "Operational",
    fr: "Opérationnel",
    color: "#0369A1",
    descPt: "Drivers unitários, capacidade utilizada e eficiência produtiva",
    descEn: "Unit drivers, capacity utilization, and operational productivity",
    descFr: "Facteurs unitaires, taux d'utilisation et productivité opérationnelle",
  },
  esg: {
    pt: "ESG & Impacto",
    en: "ESG & Impact",
    fr: "ESG & Impact",
    color: "#15803D",
    descPt: "Empregos, valor acrescentado local e sustentabilidade ambiental",
    descEn: "Employment creation, local value added, and environmental impact",
    descFr: "Création d'emplois, valeur ajoutée locale et durabilité environnementale",
  },
  outros: {
    pt: "Outros",
    en: "Others",
    fr: "Autres",
    color: "#64748B",
    descPt: "Indicadores complementares da análise financeira",
    descEn: "Supplementary financial analysis indicators",
    descFr: "Indicateurs complémentaires de l'analyse financière",
  },
};

function getDimLabel(key: string, locale: string): string {
  const m = DIM_META[key];
  if (m) return tri(locale, m.pt, m.en, m.fr);
  return key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function getDimColor(key: string, idx: number): string {
  return DIM_META[key]?.color ?? EXEC_PALETTE[idx % EXEC_PALETTE.length]!;
}

function isPercentLike(unit: string, key: string): boolean {
  const u = (unit || "").trim().toLowerCase();
  const k = (key || "").toLowerCase();
  return u === "%" || u.includes("%") || k.includes("pct") || k.includes("margin") || k.includes("roi") || k.includes("roe") || k.includes("tir") || k.includes("cagr");
}

function isRatioLike(unit: string): boolean {
  const u = (unit || "").trim().toLowerCase();
  return u === "x" || u.includes("anos") || u.includes("years") || u.includes("pts") || u.includes("/100");
}

function AnnualSeriesMiniCard({
  seriesTitle,
  points,
  color,
  unit,
  currency,
  intlLocale,
  locale,
}: {
  seriesTitle: string;
  points: Array<{ year: number; value: number; item: IndicatorItem }>;
  color: string;
  unit: string;
  currency: string;
  intlLocale: string;
  locale: string;
}) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const sorted = [...points].sort((a, b) => a.year - b.year);
  const vals = sorted.map((p) => p.value);
  const minV = Math.min(0, ...vals);
  const maxV = Math.max(0, ...vals);
  const span = maxV - minV || 1;
  const w = 360;
  const h = 112;
  const padL = 8;
  const padR = 8;
  const padT = 12;
  const padB = 18;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;
  const zeroY = padT + (maxV / span) * plotH;
  const yAt = (v: number) => padT + ((maxV - v) / span) * plotH;
  const firstVal = sorted[0]?.value ?? 0;
  const lastVal = sorted[sorted.length - 1]?.value ?? 0;
  const avgVal = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : 0;
  const effUnit = unit || currency;
  const stride = sorted.length > 10 ? Math.ceil(sorted.length / 6) : 1;

  return (
    <div className="rounded-xl border border-zinc-200/90 bg-white p-3.5 shadow-sm">
      <div className="mb-1.5 flex items-start justify-between gap-2">
        <div>
          <p className="text-xs font-bold text-[#0B1F3A]">{seriesTitle}</p>
          <p className="text-[10px] text-zinc-500">
            {sorted.length} {tri(locale, "anos", "years", "ans")} · {tri(locale, "Média", "Avg", "Moy.")}:{" "}
            <strong className="text-zinc-700">{formatCompactMoney(avgVal, effUnit)}</strong>
          </p>
        </div>
        <span
          className={cn(
            "rounded-full px-2 py-0.5 text-[10px] font-bold tabular-nums",
            lastVal >= 0 ? "bg-emerald-50 text-emerald-700" : "bg-rose-50 text-rose-700",
          )}
        >
          {tri(locale, `Ano ${sorted[sorted.length - 1]?.year}`, `Yr ${sorted[sorted.length - 1]?.year}`, `An ${sorted[sorted.length - 1]?.year}`)}:{" "}
          {formatCompactMoney(lastVal, effUnit)}
        </span>
      </div>

      <svg viewBox={`0 0 ${w} ${h}`} className="w-full overflow-visible">
        <line x1={padL} y1={zeroY} x2={w - padR} y2={zeroY} stroke="#cbd5e1" strokeWidth="1" />
        {sorted.map((pt, idx) => {
          const slotW = plotW / sorted.length;
          const barW = Math.max(4, Math.min(18, slotW * 0.68));
          const x = padL + idx * slotW + (slotW - barW) / 2;
          const yV = yAt(pt.value);
          const topY = Math.min(yV, zeroY);
          const barH = Math.max(2, Math.abs(zeroY - yV));
          const fill = pt.value < 0 ? "#E11D48" : color;
          const showLbl =
            idx === 0 ||
            idx === sorted.length - 1 ||
            (idx % stride === 0 && sorted.length - 1 - idx >= 2);
          return (
            <g
              key={pt.year}
              onMouseEnter={() => setHoverIdx(idx)}
              onMouseLeave={() => setHoverIdx(null)}
              className="cursor-pointer"
            >
              <rect
                x={x}
                y={topY}
                width={barW}
                height={barH}
                rx={1.5}
                fill={fill}
                opacity={hoverIdx !== null && hoverIdx !== idx ? 0.45 : 0.92}
              />
              {showLbl ? (
                <text
                  x={x + barW / 2}
                  y={h - 4}
                  textAnchor="middle"
                  fontSize="8.5"
                  fill="#64748b"
                >
                  A{pt.year}
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>

      <div className="mt-1 flex items-center justify-between border-t border-zinc-100 pt-1.5 text-[10px] text-zinc-500">
        {hoverIdx !== null ? (
          <span className="font-semibold text-[#0B1F3A]">
            {tri(locale, `Ano ${sorted[hoverIdx]!.year}`, `Year ${sorted[hoverIdx]!.year}`, `Année ${sorted[hoverIdx]!.year}`)}:{" "}
            {formatIndicatorValue(sorted[hoverIdx]!.value, effUnit, intlLocale)}
          </span>
        ) : (
          <span>
            {tri(locale, `Ano ${sorted[0]?.year}`, `Yr ${sorted[0]?.year}`, `An ${sorted[0]?.year}`)}:{" "}
            {formatCompactMoney(firstVal, effUnit)}
          </span>
        )}
        <span className="tabular-nums text-zinc-400">
          {tri(locale, "Máx", "Max", "Max")} {formatCompactMoney(maxV, effUnit)}
        </span>
      </div>
    </div>
  );
}

function DimensionVisualCard({
  category,
  items,
  dimColor,
  currency,
  locale,
  intlLocale,
  expanded,
  onSelect,
}: {
  category: string;
  items: IndicatorItem[];
  dimColor: string;
  currency: string;
  locale: string;
  intlLocale: string;
  expanded: boolean;
  onSelect: () => void;
}) {
  const label = getDimLabel(category, locale);
  const meta = DIM_META[category];
  const desc = meta ? tri(locale, meta.descPt, meta.descEn, meta.descFr) : undefined;

  // Detect annual series items inside this category (e.g. "Receita Ano 1" or "EBITDA Year 2")
  const seriesGroups: Record<
    string,
    Array<{ year: number; value: number; item: IndicatorItem; unit: string }>
  > = {};
  const standaloneItems: IndicatorItem[] = [];

  for (const it of items) {
    const match = it.label.match(/^(.*?)\s+(?:Ano|Year|Ann[eé]e)\s+(\d+)$/i);
    if (match && typeof it.value === "number") {
      const baseName = match[1]!.trim();
      const yr = Number(match[2]);
      seriesGroups[baseName] ??= [];
      seriesGroups[baseName]!.push({
        year: yr,
        value: it.value,
        item: it,
        unit: it.unit || currency,
      });
    } else {
      standaloneItems.push(it);
    }
  }

  const seriesEntries = Object.entries(seriesGroups).filter(([, list]) => list.length >= 2);
  // Put back non-grouped items if < 2 points
  for (const [, list] of Object.entries(seriesGroups)) {
    if (list.length < 2) {
      for (const entry of list) standaloneItems.push(entry.item);
    }
  }

  // Compute independent scaling for percentage/ratio vs monetary gauges
  const pctValues = standaloneItems
    .filter((i) => typeof i.value === "number" && (isPercentLike(i.unit, i.key) || isRatioLike(i.unit)))
    .map((i) => Math.abs(Number(i.value)));
  const maxPctScale = Math.max(100, ...pctValues, 1);

  const moneyValues = standaloneItems
    .filter((i) => typeof i.value === "number" && !isPercentLike(i.unit, i.key) && !isRatioLike(i.unit))
    .map((i) => Math.abs(Number(i.value)));
  const maxMoneyScale = Math.max(1, ...moneyValues);

  const positiveNumeric = standaloneItems.filter(
    (i) => typeof i.value === "number" && Number(i.value) > 0,
  ).length;
  const totalNumeric = standaloneItems.filter((i) => typeof i.value === "number").length;
  const healthPct = totalNumeric > 0 ? Math.round((positiveNumeric / totalNumeric) * 100) : 100;

  return (
    <div
      className={cn(
        "rounded-xl border border-zinc-200/90 bg-white p-4 shadow-sm transition-shadow hover:shadow-md",
        expanded || seriesEntries.length > 0 ? "lg:col-span-2" : "",
      )}
    >
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2 border-b border-zinc-100 pb-2.5">
        <div className="flex items-start gap-2.5">
          <span
            className="mt-0.5 h-3 w-3 shrink-0 rounded-sm"
            style={{ backgroundColor: dimColor }}
          />
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-xs font-extrabold uppercase tracking-wider text-[#0B1F3A]">
                {label}
              </h3>
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-bold text-slate-700">
                {items.length} KPIs
              </span>
            </div>
            {desc ? <p className="mt-0.5 text-[11px] text-zinc-500">{desc}</p> : null}
          </div>
        </div>
        <div className="flex items-center gap-2">
          {totalNumeric > 0 ? (
            <span className="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-[10px] font-semibold text-[#9A6F20]">
              {healthPct}% {tri(locale, "positivos", "positive", "positifs")}
            </span>
          ) : null}
          {!expanded ? (
            <button
              type="button"
              onClick={onSelect}
              className="rounded-md border border-zinc-200 bg-zinc-50 px-2 py-0.5 text-[10px] font-medium text-zinc-600 hover:bg-zinc-100"
            >
              {tri(locale, "Expandir", "Expand", "Développer")}
            </button>
          ) : null}
        </div>
      </div>

      {seriesEntries.length > 0 ? (
        <div className="mb-3 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {seriesEntries.map(([title, pts], sIdx) => (
            <AnnualSeriesMiniCard
              key={title}
              seriesTitle={title}
              points={pts}
              color={EXEC_PALETTE[(sIdx * 2) % EXEC_PALETTE.length]!}
              unit={pts[0]?.unit || currency}
              currency={currency}
              intlLocale={intlLocale}
              locale={locale}
            />
          ))}
        </div>
      ) : null}

      {standaloneItems.length > 0 ? (
        <div className={cn("grid gap-2.5", expanded ? "md:grid-cols-2" : "grid-cols-1")}>
          {standaloneItems.map((item) => {
            const numVal = typeof item.value === "number" ? item.value : null;
            const isPct = isPercentLike(item.unit, item.key);
            const isRatio = isRatioLike(item.unit);
            const scaleMax = isPct || isRatio ? (isRatio ? Math.max(5, ...pctValues) : maxPctScale) : maxMoneyScale;
            const rawWidth =
              numVal !== null && scaleMax > 0
                ? Math.min(100, Math.max(6, (Math.abs(numVal) / scaleMax) * 100))
                : 0;
            const isNeg = numVal !== null && numVal < 0;
            const barColor = isNeg ? "#E11D48" : dimColor;

            return (
              <div
                key={item.key}
                className="rounded-lg border border-zinc-100 bg-slate-50/50 px-3 py-2 transition-colors hover:bg-slate-50"
              >
                <div className="flex items-baseline justify-between gap-2">
                  <span className="truncate text-[11px] font-medium text-zinc-700" title={item.label}>
                    {item.label}
                  </span>
                  <span
                    className={cn(
                      "shrink-0 text-xs font-bold tabular-nums",
                      isNeg ? "text-rose-700" : "text-[#0B1F3A]",
                    )}
                  >
                    {formatIndicatorValue(item.value, item.unit, intlLocale)}
                  </span>
                </div>
                {numVal !== null ? (
                  <div className="mt-1.5 flex items-center gap-2">
                    <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-zinc-200/80">
                      <div
                        className="h-full rounded-full transition-all"
                        style={{ width: `${rawWidth.toFixed(1)}%`, backgroundColor: barColor }}
                      />
                    </div>
                    <span className="w-12 text-right text-[9px] font-semibold uppercase text-zinc-400">
                      {item.unit || "val"}
                    </span>
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}

export function KpiDimensionShowcase({
  groupedIndicators,
  totalCount,
  currency,
  locale,
  intlLocale,
}: {
  groupedIndicators: Record<string, IndicatorItem[]>;
  totalCount: number;
  currency: string;
  locale?: string;
  intlLocale?: string;
}) {
  const { locale: ctxLocale, intlLocale: ctxIntlLocale } = useI18n();
  const effLocale = locale ?? ctxLocale;
  const effIntlLocale = intlLocale ?? ctxIntlLocale;
  const [selectedCategory, setSelectedCategory] = useState<string>("all");
  const [viewMode, setViewMode] = useState<"visual" | "table">("visual");
  const [query, setQuery] = useState("");

  const orderedEntries = Object.entries(groupedIndicators).sort((a, b) => {
    const order = [
      "viabilidade",
      "rentabilidade",
      "eficiencia",
      "liquidez",
      "fluxo_caixa",
      "valor",
      "risco",
      "endividamento",
      "anual",
      "series",
    ];
    const ia = order.indexOf(a[0]);
    const ib = order.indexOf(b[0]);
    if (ia === -1 && ib === -1) return b[1].length - a[1].length;
    if (ia === -1) return 1;
    if (ib === -1) return -1;
    return ia - ib;
  });

  const qLower = query.trim().toLowerCase();
  const visibleEntries = orderedEntries
    .filter(([cat]) => selectedCategory === "all" || selectedCategory === cat)
    .map(([cat, list]) => {
      if (!qLower) return [cat, list] as const;
      return [
        cat,
        list.filter(
          (i) =>
            i.label.toLowerCase().includes(qLower) ||
            i.key.toLowerCase().includes(qLower),
        ),
      ] as const;
    })
    .filter(([, list]) => list.length > 0);

  const flatRows = visibleEntries.flatMap(([cat, list], catIdx) =>
    list.map((item) => ({ cat, catIdx, item })),
  );

  return (
    <div className="space-y-4">
      {/* Top Institutional Header + Segmented Distribution Bar */}
      <div className="rounded-xl border border-zinc-200 bg-white p-4 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-extrabold uppercase tracking-wider text-[#0B1F3A]">
              {tri(
                effLocale,
                `Mapa Visual & Sectorial dos ${totalCount} KPIs por Dimensão`,
                `Sectoral KPI Explorer (${totalCount} Indicators across ${orderedEntries.length} Dimensions)`,
                `Explorateur Sectoriel de ${totalCount} KPIs sur ${orderedEntries.length} Dimensions`,
              )}
            </p>
            <p className="mt-0.5 text-[11px] text-zinc-500">
              {tri(
                effLocale,
                "Clique em qualquer dimensão na barra proporcional, compare os rácios em barras visuais ou alterne para a tabela analítica.",
                "Click any dimension segment, compare proportional performance bars, or switch to the analytical table.",
                "Cliquez sur une dimension, comparez les barres proportionnelles ou passez au tableau analytique.",
              )}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={tri(effLocale, "Filtrar KPI...", "Filter KPI...", "Filtrer KPI...")}
              className="h-8 w-40 rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 text-xs text-zinc-800 placeholder:text-zinc-400 focus:border-[#0B1F3A] focus:bg-white focus:outline-none"
            />
            <div className="inline-flex rounded-lg border border-zinc-200 bg-zinc-50 p-0.5 text-[11px] font-semibold">
              <button
                type="button"
                onClick={() => setViewMode("visual")}
                className={cn(
                  "rounded-md px-2.5 py-1 transition-colors",
                  viewMode === "visual"
                    ? "bg-[#0B1F3A] text-white"
                    : "text-zinc-600 hover:text-zinc-900",
                )}
              >
                {tri(effLocale, "Gráficos & Barras", "Visual Dashboard", "Tableau Visuel")}
              </button>
              <button
                type="button"
                onClick={() => setViewMode("table")}
                className={cn(
                  "rounded-md px-2.5 py-1 transition-colors",
                  viewMode === "table"
                    ? "bg-[#0B1F3A] text-white"
                    : "text-zinc-600 hover:text-zinc-900",
                )}
              >
                {tri(effLocale, "Tabela Executiva", "Analytical Table", "Tableau Analytique")}
              </button>
            </div>
          </div>
        </div>

        {/* Interactive Proportion Strip */}
        <div className="mt-3 flex h-3 w-full overflow-hidden rounded-full bg-zinc-100">
          {orderedEntries.map(([cat, list], idx) => {
            const pct = totalCount > 0 ? (list.length / totalCount) * 100 : 0;
            const clr = getDimColor(cat, idx);
            const active = selectedCategory === "all" || selectedCategory === cat;
            return (
              <button
                key={cat}
                type="button"
                title={`${getDimLabel(cat, effLocale)}: ${list.length} KPIs (${pct.toFixed(1)}%)`}
                onClick={() =>
                  setSelectedCategory((prev) => (prev === cat ? "all" : cat))
                }
                style={{ width: `${pct}%`, backgroundColor: clr }}
                className={cn(
                  "h-full border-r border-white/60 transition-opacity last:border-r-0",
                  active ? "opacity-100" : "opacity-30 hover:opacity-70",
                )}
              />
            );
          })}
        </div>

        {/* Filter Pills */}
        <div className="mt-3 flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => setSelectedCategory("all")}
            className={cn(
              "rounded-full border px-2.5 py-1 text-[11px] font-semibold transition-colors",
              selectedCategory === "all"
                ? "border-[#0B1F3A] bg-[#0B1F3A] text-white"
                : "border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50",
            )}
          >
            {tri(effLocale, "Todos", "All", "Tous")} ({totalCount})
          </button>
          {orderedEntries.map(([cat, list], idx) => {
            const active = selectedCategory === cat;
            const clr = getDimColor(cat, idx);
            return (
              <button
                key={cat}
                type="button"
                onClick={() => setSelectedCategory(active ? "all" : cat)}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium transition-colors",
                  active
                    ? "border-[#0B1F3A] bg-[#0B1F3A] text-white"
                    : "border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-50",
                )}
              >
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: active ? "#C6973F" : clr }}
                />
                {getDimLabel(cat, effLocale)} ({list.length})
              </button>
            );
          })}
        </div>
      </div>

      {/* Body: Visual Dashboard vs Analytical Table */}
      {viewMode === "visual" ? (
        <div className="grid gap-4 lg:grid-cols-2">
          {visibleEntries.map(([cat, list], idx) => (
            <DimensionVisualCard
              key={cat}
              category={cat}
              items={list}
              dimColor={getDimColor(cat, idx)}
              currency={currency}
              locale={effLocale}
              intlLocale={effIntlLocale}
              expanded={selectedCategory !== "all"}
              onSelect={() => setSelectedCategory(cat)}
            />
          ))}
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-zinc-200 bg-white shadow-sm">
          <table className="w-full text-xs">
            <thead className="border-b border-zinc-200 bg-[#0B1F3A] text-left text-[10px] uppercase tracking-wide text-white">
              <tr>
                <th className="p-2.5">{tri(effLocale, "Dimensão", "Dimension", "Dimension")}</th>
                <th className="p-2.5">{tri(effLocale, "Indicador (KPI)", "KPI / Metric", "Indicateur (KPI)")}</th>
                <th className="p-2.5 text-right">{tri(effLocale, "Valor", "Value", "Valeur")}</th>
                <th className="p-2.5">{tri(effLocale, "Unidade", "Unit", "Unité")}</th>
                <th className="w-36 p-2.5">{tri(effLocale, "Escala Visual", "Visual Scale", "Échelle Visuelle")}</th>
              </tr>
            </thead>
            <tbody>
              {flatRows.map(({ cat, catIdx, item }) => {
                const clr = getDimColor(cat, catIdx);
                const numVal = typeof item.value === "number" ? item.value : null;
                const barW =
                  numVal !== null
                    ? isPercentLike(item.unit, item.key)
                      ? Math.min(100, Math.max(6, Math.abs(numVal)))
                      : isRatioLike(item.unit)
                        ? Math.min(100, Math.max(8, Math.abs(numVal) * 20))
                        : 55
                    : 0;
                return (
                  <tr key={`${cat}-${item.key}`} className="border-t border-zinc-100 hover:bg-slate-50/70">
                    <td className="p-2.5">
                      <span className="inline-flex items-center gap-1.5 font-medium text-zinc-700">
                        <span className="h-2 w-2 rounded-full" style={{ backgroundColor: clr }} />
                        {getDimLabel(cat, effLocale)}
                      </span>
                    </td>
                    <td className="p-2.5 font-medium text-zinc-900">{item.label}</td>
                    <td
                      className={cn(
                        "p-2.5 text-right font-bold tabular-nums",
                        numVal !== null && numVal < 0 ? "text-rose-700" : "text-[#0B1F3A]",
                      )}
                    >
                      {formatIndicatorValue(item.value, item.unit, effIntlLocale)}
                    </td>
                    <td className="p-2.5 text-zinc-500">{item.unit || "—"}</td>
                    <td className="p-2.5">
                      {numVal !== null ? (
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-zinc-100">
                          <div
                            className="h-full rounded-full"
                            style={{
                              width: `${barW.toFixed(0)}%`,
                              backgroundColor: numVal < 0 ? "#E11D48" : clr,
                            }}
                          />
                        </div>
                      ) : (
                        <span className="text-[10px] text-zinc-400">—</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
