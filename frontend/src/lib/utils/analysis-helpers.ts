import type { AppLocale } from "@/i18n";
import { tri } from "@/i18n/tri";
import type { FinancialIndicators, IndicatorItem } from "@/lib/types/analysis";

const SUMMARY_LABELS: Record<string, { pt: string; en: string; fr: string }> = {
  vpl: { pt: "VPL", en: "NPV", fr: "VAN" },
  tir: { pt: "TIR", en: "IRR", fr: "TRI" },
  roi: { pt: "ROI", en: "ROI", fr: "ROI" },
  roe: { pt: "ROE", en: "ROE", fr: "ROE" },
  ebitda_margin: { pt: "Margem EBITDA", en: "EBITDA Margin", fr: "Marge EBITDA" },
  payback_years: { pt: "Payback", en: "Payback", fr: "Délai de récupération" },
  is_viable: { pt: "Viável", en: "Viable", fr: "Viable" },
  indicators_count: { pt: "Indicadores", en: "Indicators", fr: "Indicateurs" },
  horizon_years: { pt: "Horizonte", en: "Horizon", fr: "Horizon" },
  initial_investment: { pt: "Investimento", en: "Investment", fr: "Investissement" },
  discount_rate: { pt: "Taxa de desconto", en: "Discount rate", fr: "Taux d'actualisation" },
};

export function getIndicatorItems(indicators: FinancialIndicators): IndicatorItem[] {
  if (Array.isArray(indicators.items)) return indicators.items;
  return [];
}

export function getSummaryEntries(
  indicators: FinancialIndicators,
  locale: AppLocale = "pt",
): Array<{ key: string; label: string; value: string | number | boolean | null }> {
  const summary = indicators.summary ?? {};
  const priority = ["vpl", "tir", "roi", "roe", "ebitda_margin", "payback_years", "is_viable"];

  return priority
    .filter((key) => key in summary)
    .map((key) => {
      const entry = SUMMARY_LABELS[key];
      return {
        key,
        label: entry ? tri(locale, entry.pt, entry.en, entry.fr) : key.replace(/_/g, " "),
        value: summary[key] as string | number | boolean | null,
      };
    });
}

export function groupIndicatorsByCategory(
  indicators: FinancialIndicators,
): Record<string, IndicatorItem[]> {
  if (indicators.by_category && Object.keys(indicators.by_category).length > 0) {
    return indicators.by_category;
  }

  const grouped: Record<string, IndicatorItem[]> = {};
  for (const item of getIndicatorItems(indicators)) {
    const category = item.category ?? "outros";
    grouped[category] ??= [];
    grouped[category].push(item);
  }
  return grouped;
}
