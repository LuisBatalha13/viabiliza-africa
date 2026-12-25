"use client";

import { useState } from "react";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { CashFlowProjection } from "@/lib/types/analysis";
import { cn } from "@/lib/utils/cn";
import { formatNumber } from "@/lib/utils/format";
import { formatAxisTick, formatCompactMoney } from "./chart-formatters";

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
    <div className="flex h-full flex-col justify-between rounded-2xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl p-5 shadow-sm">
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
            <stop offset="0%" stopColor="#059669" stopOpacity="0.48" />
            <stop offset={`${zeroPct}%`} stopColor="#059669" stopOpacity="0.22" />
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
    <div className="rounded-2xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl p-4 shadow-sm">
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
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-600" />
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

const DONUT_COLORS = ["#1e293b", "#475569", "#6ee7b7", "#cbd5e1", "#0d9488", "#D97706"];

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
    <div className="rounded-2xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl p-4 shadow-sm">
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

