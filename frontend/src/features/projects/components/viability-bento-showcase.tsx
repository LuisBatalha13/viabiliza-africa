"use client";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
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
  locale = "pt",
): CostBreakdownSummary {
  const othersLabel = tri(locale, "Outros", "Others", "Autres");
  const groupItems = (kind: string): { slices: DonutSlice[]; total: number } => {
    const byCat = new Map<string, number>();
    let sum = 0;
    for (const item of costItems) {
      if ((item.item_type ?? "").toLowerCase() !== kind) continue;
      const val = Number(item.total_amount ?? 0);
      if (!Number.isFinite(val) || val <= 0) continue;
      const cat = (item.category || othersLabel).trim();
      byCat.set(cat, (byCat.get(cat) ?? 0) + val);
      sum += val;
    }
    const sorted = Array.from(byCat.entries())
      .map(([label, value]) => ({ label, value }))
      .sort((a, b) => b.value - a.value);
    if (sorted.length > 4) {
      const top = sorted.slice(0, 3);
      const rest = sorted.slice(3).reduce((acc, s) => acc + s.value, 0);
      return { slices: [...top, { label: othersLabel, value: rest }], total: sum };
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
          ? [{ label: tri(locale, "Equipamento & Instalação", "Equipment & Installation", "Équipement & Installation"), value: invFallback }]
          : [],
    capexTotal: cap.total || invFallback,
    opexSlices:
      opx.slices.length > 0
        ? opx.slices
        : opexFallback > 0
          ? [{ label: tri(locale, "Custos Operacionais", "Operating Costs", "Coûts Opérationnels"), value: opexFallback }]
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
  locale,
  intlLocale,
}: ViabilityBentoShowcaseProps) {
  const { locale: ctxLocale, intlLocale: ctxIntlLocale } = useI18n();
  const effLocale = locale ?? ctxLocale;
  const effIntlLocale = intlLocale ?? ctxIntlLocale;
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
    effLocale,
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
          <p className="text-xs font-medium text-zinc-600">
            {tri(effLocale, "VPL Atual:", "Current NPV:", "VAN Actuelle :")}
          </p>
          <p className="mt-1.5 text-2xl font-bold tracking-tight tabular-nums text-zinc-950">
            {formatIndicatorValue(vplNum, currency, effIntlLocale)}
          </p>
        </article>

        <article className="rounded-2xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl p-4 shadow-sm">
          <p className="text-xs font-medium text-zinc-500">
            {tri(effLocale, "TIR Projetada:", "Projected IRR:", "TRI Projeté :")}
          </p>
          <p className="mt-1.5 text-2xl font-bold tracking-tight tabular-nums text-zinc-950">
            {tirVal !== null && tirVal !== undefined
              ? formatIndicatorValue(tirVal, "%", effIntlLocale)
              : tri(effLocale, "Inviável (< 0%)", "Unviable (< 0%)", "Non viable (< 0%)")}
          </p>
          <p className="mt-0.5 text-[11px] text-zinc-400">
            {tri(effLocale, "Taxa Hurdle", "Hurdle rate", "Taux cible")}:{" "}
            {formatNumber(hurdleRate, "%", effIntlLocale)}
          </p>
        </article>

        <article className="rounded-2xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl p-4 shadow-sm">
          <p className="text-xs font-medium text-zinc-500">
            {tri(effLocale, "ROI Total:", "Total ROI:", "ROI Total :")}
          </p>
          <p className="mt-1.5 text-2xl font-bold tracking-tight tabular-nums text-zinc-950">
            {formatIndicatorValue(roiVal ?? null, "%", effIntlLocale)}
          </p>
          <p className="mt-0.5 text-[11px] text-zinc-400">
            {tri(effLocale, "Margem EBITDA:", "EBITDA Margin:", "Marge EBITDA :")} {formatNumber(ebitdaMargin, "%", effIntlLocale)}
          </p>
        </article>

        <article className="rounded-2xl border border-zinc-200/80 bg-white/90 backdrop-blur-xl p-4 shadow-sm">
          <p className="text-xs font-medium text-zinc-500">
            {tri(effLocale, "Payback:", "Payback:", "Délai de récupération :")}
          </p>
          <p className="mt-1.5 text-2xl font-bold tracking-tight tabular-nums text-zinc-950">
            {paybackVal !== null && paybackVal !== undefined
              ? formatIndicatorValue(
                  paybackVal,
                  tri(effLocale, "anos", "years", "ans"),
                  effIntlLocale,
                )
              : `> ${horizonYrs} ${tri(effLocale, "Anos", "yrs", "ans")}`}
          </p>
          <p className="mt-0.5 text-[11px] text-zinc-400">
            {tri(effLocale, "Horizonte", "Horizon", "Horizon")}: {horizonYrs}{" "}
            {tri(effLocale, "Anos", "years", "ans")}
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
              locale={effLocale}
              intlLocale={effIntlLocale}
            />
          </div>
          <div className="space-y-4 lg:col-span-6">
            <OperationalPerformanceBarChart
              cashFlows={analysis.cash_flows}
              currency={currency}
              locale={effLocale}
              intlLocale={effIntlLocale}
            />
            <div className="grid gap-4 sm:grid-cols-2">
              <CostBreakdownDonutChart
                title={tri(effLocale, "Estrutura de CAPEX", "CAPEX Structure", "Structure du CAPEX")}
                slices={capexSlices}
                total={capexTotal}
                currency={currency}
              />
              <CostBreakdownDonutChart
                title={tri(effLocale, "Decomposição do OPEX (Ano 1)", "OPEX Breakdown (Year 1)", "Ventilation OPEX (An 1)")}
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
