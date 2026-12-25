"use client";

import { useState } from "react";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { FinancialAnalysis } from "@/lib/types/analysis";
import { cn } from "@/lib/utils/cn";
import { formatIndicatorValue, formatNumber } from "@/lib/utils/format";
import { formatAxisTick, formatCompactMoney } from "./chart-formatters";

export const EXEC_PALETTE = [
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
    <div className="rounded-xl border border-zinc-200/90 bg-white/90 backdrop-blur-xl p-4 shadow-sm">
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
                className="cursor-pointer transition-[opacity,transform,background-color,border-color]"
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
          <div className="rounded-xl border border-zinc-200/90 bg-white/90 backdrop-blur-xl p-4 shadow-sm">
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
        <div className="rounded-xl border border-zinc-200/90 bg-white/90 backdrop-blur-xl p-4 shadow-sm">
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
        <div className="mt-4 rounded-xl border border-zinc-200/90 bg-white/90 backdrop-blur-xl p-4 shadow-sm">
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

