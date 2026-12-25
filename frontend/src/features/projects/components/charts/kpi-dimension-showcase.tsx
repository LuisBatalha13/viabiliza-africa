"use client";

import { useState } from "react";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { IndicatorItem } from "@/lib/types/analysis";
import { cn } from "@/lib/utils/cn";
import { formatIndicatorValue } from "@/lib/utils/format";
import { formatCompactMoney } from "./chart-formatters";
import { EXEC_PALETTE } from "./executive-kpi-dashboard";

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
    <div className="rounded-xl border border-zinc-200/90 bg-white/90 backdrop-blur-xl p-3.5 shadow-sm">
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
        "rounded-xl border border-zinc-200/90 bg-white/90 backdrop-blur-xl p-4 shadow-sm transition-shadow hover:shadow-md",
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
                        className="h-full rounded-full transition-[width,background-color,opacity]"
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
      <div className="rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-4 shadow-sm">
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
        <div className="overflow-x-auto rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl shadow-sm">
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
