"use client";

import {
  CostBreakdownDonutChart,
  CumulativeCashFlowAreaChart,
  OperationalPerformanceBarChart,
  type DonutSlice,
} from "@/features/projects/components/analysis-charts";
import type { FinancialAnalysis } from "@/lib/types/analysis";
import type { CostItem } from "@/lib/types/ingestion";
import { cn } from "@/lib/utils/cn";
import { formatIndicatorValue, formatNumber } from "@/lib/utils/format";

export interface CostBreakdownSummary {
  capexSlices: DonutSlice[];
  capexTotal: number;
  opexSlices: DonutSlice[];
  opexTotal: number;
}

export function buildCostBreakdownSlices(
  costItems: CostItem[],
  latest?: FinancialAnalysis | null,
  fallbackInvestment = 0,
): CostBreakdownSummary {
  const groupItems = (kind: string): { slices: DonutSlice[]; total: number } => {
    const byCat = new Map<string, number>();
    let sum = 0;
    for (const item of costItems) {
      if ((item.item_type ?? "").toLowerCase() !== kind) continue;
      const val = Number(item.total_amount ?? 0);
      if (!Number.isFinite(val) || val <= 0) continue;
      const cat = (item.category || "Outros").trim();
      byCat.set(cat, (byCat.get(cat) ?? 0) + val);
      sum += val;
    }
    const sorted = Array.from(byCat.entries())
      .map(([label, value]) => ({ label, value }))
      .sort((a, b) => b.value - a.value);
    if (sorted.length > 4) {
      const top = sorted.slice(0, 3);
      const rest = sorted.slice(3).reduce((acc, s) => acc + s.value, 0);
      return { slices: [...top, { label: "Outros", value: rest }], total: sum };
    }
    return { slices: sorted, total: sum };
  };

  const cap = groupItems("capex");
  const opx = groupItems("opex");
  const invFallback = Number(
    latest?.indicators?.summary?.initial_investment ?? fallbackInvestment ?? 0,
  );
  const opexFallback = Number(latest?.cash_flows?.opex?.[1] ?? 0);

  return {
    capexSlices:
      cap.slices.length > 0
        ? cap.slices
        : invFallback > 0
          ? [{ label: "Equipamento & Instalação", value: invFallback }]
          : [],
    capexTotal: cap.total || invFallback,
    opexSlices:
      opx.slices.length > 0
        ? opx.slices
        : opexFallback > 0
          ? [{ label: "Custos Operacionais", value: opexFallback }]
          : [],
    opexTotal: opx.total || opexFallback,
  };
}

interface ViabilityBentoShowcaseProps {
  analysis: FinancialAnalysis;
  costItems: CostItem[];
  currency: string;
  horizonYears?: number;
  discountRate?: number | string | null;
  fallbackInvestment?: number | string | null;
  locale?: string;
  intlLocale?: string;
}

export function ViabilityBentoShowcase({
  analysis,
  costItems,
  currency,
  horizonYears = 5,
  discountRate = 12,
  fallbackInvestment = 0,
  locale = "pt",
  intlLocale = "pt-AO",
}: ViabilityBentoShowcaseProps) {
  const summary = analysis.indicators?.summary ?? {};
  const vplNum = Number(summary.vpl ?? 0);
  const tirVal = summary.tir as number | null | undefined;
  const roiVal = summary.roi as number | null | undefined;
  const paybackVal = summary.payback_years as number | null | undefined;
  const horizonYrs = Number(summary.horizon_years ?? horizonYears ?? 5);
  const hurdleRate = Number(summary.discount_rate ?? discountRate ?? 12);
  const ebitdaMargin = Number(summary.ebitda_margin ?? 0);
  const vplPositive = Number.isFinite(vplNum) && vplNum >= 0;

  const { capexSlices, capexTotal, opexSlices, opexTotal } = buildCostBreakdownSlices(
    costItems,
    analysis,
    Number(fallbackInvestment ?? 0),
  );

  return (
    <div className="space-y-4">
      {/* 4 KPI Cards de Destaque */}
      <div className="grid gap-3.5 sm:grid-cols-2 xl:grid-cols-4">
        <article
          className={cn(
            "rounded-2xl border p-4 shadow-sm transition-colors",
            vplPositive
              ? "border-emerald-200 bg-gradient-to-br from-emerald-50/95 via-emerald-50/50 to-white"
              : "border-rose-200 bg-gradient-to-br from-rose-100/85 via-rose-50/65 to-white",
          )}
        >
          <p className="text-xs font-medium text-zinc-600">VPL Atual:</p>
          <p className="mt-1.5 text-2xl font-bold tracking-tight tabular-nums text-zinc-950">
            {formatIndicatorValue(vplNum, currency, intlLocale)}
          </p>
        </article>

        <article className="rounded-2xl border border-zinc-200/80 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium text-zinc-500">TIR Projetada:</p>
          <p className="mt-1.5 text-2xl font-bold tracking-tight tabular-nums text-zinc-950">
            {tirVal !== null && tirVal !== undefined
              ? formatIndicatorValue(tirVal, "%", intlLocale)
              : locale === "en"
                ? "Unviable (< 0%)"
                : "Inviável (< 0%)"}
          </p>
          <p className="mt-0.5 text-[11px] text-zinc-400">
            {locale === "en" ? "Hurdle rate" : "Taxa Hurdle"}:{" "}
            {formatNumber(hurdleRate, "%", intlLocale)}
          </p>
        </article>

        <article className="rounded-2xl border border-zinc-200/80 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium text-zinc-500">ROI Total:</p>
          <p className="mt-1.5 text-2xl font-bold tracking-tight tabular-nums text-zinc-950">
            {formatIndicatorValue(roiVal ?? null, "%", intlLocale)}
          </p>
          <p className="mt-0.5 text-[11px] text-zinc-400">
            Margem EBITDA: {formatNumber(ebitdaMargin, "%", intlLocale)}
          </p>
        </article>

        <article className="rounded-2xl border border-zinc-200/80 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium text-zinc-500">Payback:</p>
          <p className="mt-1.5 text-2xl font-bold tracking-tight tabular-nums text-zinc-950">
            {paybackVal !== null && paybackVal !== undefined
              ? formatIndicatorValue(
                  paybackVal,
                  locale === "en" ? "years" : "anos",
                  intlLocale,
                )
              : `> ${horizonYrs} ${locale === "en" ? "yrs" : "Anos"}`}
          </p>
          <p className="mt-0.5 text-[11px] text-zinc-400">
            {locale === "en" ? "Horizon" : "Horizonte"}: {horizonYrs}{" "}
            {locale === "en" ? "years" : "Anos"}
          </p>
        </article>
      </div>

      {/* Painel Bento: Tendência Acumulada à Esquerda + Desempenho Anual & 2 Donuts à Direita */}
      {analysis.cash_flows?.years?.length ? (
        <div className="grid gap-4 lg:grid-cols-12">
          <div className="lg:col-span-6">
            <CumulativeCashFlowAreaChart
              cashFlows={analysis.cash_flows}
              currency={currency}
              intlLocale={intlLocale}
            />
          </div>
          <div className="space-y-4 lg:col-span-6">
            <OperationalPerformanceBarChart
              cashFlows={analysis.cash_flows}
              currency={currency}
              intlLocale={intlLocale}
            />
            <div className="grid gap-4 sm:grid-cols-2">
              <CostBreakdownDonutChart
                title="Estrutura de CAPEX"
                slices={capexSlices}
                total={capexTotal}
                currency={currency}
              />
              <CostBreakdownDonutChart
                title="Decomposição do OPEX (Ano 1)"
                slices={opexSlices}
                total={opexTotal}
                currency={currency}
              />
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
