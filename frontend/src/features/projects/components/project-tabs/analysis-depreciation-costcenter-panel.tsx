"use client";

import { Badge } from "@/components/ui/badge";
import { tri } from "@/i18n/tri";
import {
  CostCenterBreakdownChart,
  LegalDepreciationChart,
} from "@/features/projects/components/analysis-charts";
import type { FinancialAnalysis } from "@/lib/types/analysis";
import { formatIndicatorValue } from "@/lib/utils/format";

interface AnalysisSpecialBlocksProps {
  latest: FinancialAnalysis;
  country?: string | null;
  currency: string;
  locale: string;
  intlLocale: string;
}

export function AnalysisSpecialBlocks({
  latest,
  country,
  currency,
  locale,
  intlLocale,
}: AnalysisSpecialBlocksProps) {
  const summary = latest.indicators?.summary;
  const depSchedule = latest.indicators?.legal_depreciation_schedule;
  const costCenters = latest.indicators?.cost_center_analytics;

  return (
    <>
      {summary &&
      (summary.dcf_enterprise_value !== undefined || summary.expanded_npv !== undefined) ? (
        <div className="mb-4 rounded-xl border border-amber-200/80 bg-gradient-to-br from-slate-50 to-amber-50/30 p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-900">
                {tri(
                  locale,
                  "Valuation DCF & Opções Reais (Black-Scholes)",
                  "DCF Valuation & Black-Scholes Real Options",
                  "Valorisation DCF & Options Réelles (Black-Scholes)",
                )}
              </p>
              <p className="text-[11px] text-slate-600">
                {tri(
                  locale,
                  "Enterprise Value, Equity Value e valor estratégico de flexibilidade (Expandir, Diferir, Abandonar)",
                  "Enterprise Value, Equity Value and strategic option flexibility (Expand, Defer, Abandon)",
                  "Valeur d'Entreprise, Valeur des Capitaux Propres et flexibilité stratégique (Étendre, Différer, Abandonner)",
                )}
              </p>
            </div>
            <Badge variant="info">
              {String(summary.terminal_value_method || "salvage").toUpperCase()}
            </Badge>
          </div>
          <div className="grid gap-3 sm:grid-cols-4">
            <div className="rounded-lg border border-slate-200 bg-white p-3">
              <p className="text-[11px] font-medium uppercase text-slate-500">
                {tri(locale, "Enterprise Value (DCF)", "Enterprise Value (DCF)", "Valeur d'Entreprise (DCF)")}
              </p>
              <p className="mt-1 text-base font-bold text-slate-900 tabular-nums">
                {formatIndicatorValue(Number(summary.dcf_enterprise_value ?? 0), currency, intlLocale)}
              </p>
              <p className="mt-1 text-[11px] text-slate-500">
                {tri(locale, "VT:", "TV:", "VT :")} {formatIndicatorValue(Number(summary.terminal_value ?? 0), currency, intlLocale)}
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-3">
              <p className="text-[11px] font-medium uppercase text-slate-500">
                {tri(locale, "Equity Value (DCF)", "Equity Value (DCF)", "Valeur des Capitaux (DCF)")}
              </p>
              <p className="mt-1 text-base font-bold text-slate-900 tabular-nums">
                {formatIndicatorValue(Number(summary.equity_value_dcf ?? 0), currency, intlLocale)}
              </p>
              <p className="mt-1 text-[11px] text-slate-500">
                {tri(locale, "Líquido da dívida inicial", "Net of initial debt", "Net de la dette initiale")}
              </p>
            </div>
            <div className="rounded-lg border border-amber-200 bg-amber-50/40 p-3">
              <p className="text-[11px] font-medium uppercase text-amber-900">
                {tri(locale, "VPL Expandido (ROV)", "Expanded NPV (ROV)", "VAN Élargie (ROV)")}
              </p>
              <p className="mt-1 text-base font-bold text-amber-950 tabular-nums">
                {formatIndicatorValue(Number(summary.expanded_npv ?? 0), currency, intlLocale)}
              </p>
              <p className="mt-1 text-[11px] text-amber-800">
                {tri(locale, "VPL Base + Opções Reais", "NPV + Strategic Options", "VAN de base + Options Réelles")}
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 bg-white p-3">
              <p className="text-[11px] font-medium uppercase text-slate-500">
                {tri(locale, "Prémios Black-Scholes", "Real Options Breakdown", "Détail des Options Réelles")}
              </p>
              <div className="mt-1 space-y-0.5 text-[11px] text-slate-700 tabular-nums">
                <div className="flex justify-between">
                  <span>{tri(locale, "Expansão (Call):", "Expand Call:", "Option d'Extension (Call) :")}</span>
                  <span className="font-semibold">
                    {formatIndicatorValue(Number(summary.real_options_expand ?? 0), currency, intlLocale)}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span>{tri(locale, "Diferimento:", "Defer Option:", "Option de Report :")}</span>
                  <span className="font-semibold">
                    {formatIndicatorValue(Number(summary.real_options_defer ?? 0), currency, intlLocale)}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span>{tri(locale, "Abandono (Put):", "Abandon Put:", "Option d'Abandon (Put) :")}</span>
                  <span className="font-semibold">
                    {formatIndicatorValue(Number(summary.real_options_abandon ?? 0), currency, intlLocale)}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      {depSchedule?.classes?.length ? (
        <div className="mb-4 rounded-xl border border-emerald-200/80 bg-emerald-50/30 p-4">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-emerald-900">
                {(country || "AO").toUpperCase() === "AO"
                  ? tri(
                      locale,
                      "Mapa Legal de Reintegrações & Amortizações (DP 207/15 Angola)",
                      "Statutory Depreciation & Amortization Schedule (DP 207/15 Angola)",
                      "Tableau Légal des Amortissements (DP 207/15 Angola)",
                    )
                  : tri(
                      locale,
                      `Mapa Legal de Reintegrações & Amortizações (${country || "SADC"} / IAS 16)`,
                      `Statutory Depreciation & Amortization Schedule (${country || "SADC"} / IAS 16)`,
                      `Tableau Légal des Amortissements (${country || "SADC"} / IAS 16)`,
                    )}
              </p>
              <p className="text-[11px] text-emerald-800">
                {tri(
                  locale,
                  depSchedule.statute_pt || depSchedule.statute,
                  depSchedule.statute_en || depSchedule.statute,
                  depSchedule.statute_en || depSchedule.statute,
                )}
              </p>
            </div>
            <Badge variant="success">
              {depSchedule.effective_annual_rate_pct.toFixed(2)}% {tri(locale, "/ ano", "/ yr", "/ an")} ·{" "}
              {depSchedule.weighted_useful_life_years.toFixed(1)} {tri(locale, "anos", "yrs", "ans")}
            </Badge>
          </div>
          <LegalDepreciationChart schedule={depSchedule} currency={currency} locale={locale} />
          <div className="overflow-x-auto rounded-lg border border-emerald-100 bg-white">
            <table className="w-full text-xs">
              <thead className="bg-zinc-50 text-left text-[10px] uppercase text-zinc-500">
                <tr>
                  <th className="p-2">{tri(locale, "Classe Legal", "Asset Class", "Classe d'Actif")}</th>
                  <th className="p-2 text-right">{tri(locale, "Taxa", "Rate", "Taux")}</th>
                  <th className="p-2 text-right">{tri(locale, "Vida Útil", "Life", "Durée de Vie")}</th>
                  <th className="p-2 text-right">{tri(locale, "Valor Bruto", "Gross CAPEX", "Valeur Brute")}</th>
                  <th className="p-2 text-right">{tri(locale, "Quota Anual", "Annual Quota", "Dotation Annuelle")}</th>
                </tr>
              </thead>
              <tbody>
                {depSchedule.classes.map((cls) => (
                  <tr key={cls.code} className="border-t border-zinc-100">
                    <td className="p-2 font-medium text-zinc-800">
                      <span className="mr-1.5 font-mono text-[10px] text-zinc-400">{cls.pgc_account}</span>
                      {tri(locale, cls.label_pt || cls.label, cls.label_en || cls.label, cls.label_en || cls.label)}
                    </td>
                    <td className="p-2 text-right tabular-nums">{cls.rate_pct.toFixed(2)}%</td>
                    <td className="p-2 text-right tabular-nums">
                      {cls.depreciable ? `${cls.useful_life_years} ${tri(locale, "a", "yrs", "ans")}` : "—"}
                    </td>
                    <td className="p-2 text-right tabular-nums">
                      {formatIndicatorValue(cls.gross_value_base, currency, intlLocale)}
                    </td>
                    <td className="p-2 text-right font-semibold tabular-nums text-emerald-800">
                      {formatIndicatorValue(cls.annual_depreciation_base, currency, intlLocale)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}

      {costCenters?.centers?.length ? (
        <div className="mb-4 rounded-xl border border-slate-200 bg-slate-50/60 p-4">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-900">
              {tri(
                locale,
                "Contabilidade Analítica — Centros de Custos & Margem de Contribuição",
                "Analytical Accounting — Cost Centers & Contribution Margin",
                "Comptabilité Analytique — Centres de Coûts & Marge de Contribution",
              )}
            </p>
            <div className="flex flex-wrap gap-2 text-[11px] font-semibold">
              <Badge variant="info">
                {tri(locale, "Custos Directos:", "Direct OPEX:", "Coûts Directs :")} {costCenters.direct_share_pct.toFixed(1)}%
              </Badge>
              <Badge variant="default">
                {tri(locale, "Margem Contribuição:", "Contribution Margin:", "Marge de Contribution :")}{" "}
                {costCenters.contribution_margin_pct.toFixed(1)}%
              </Badge>
            </div>
          </div>
          <CostCenterBreakdownChart analytics={costCenters} currency={currency} locale={locale} />
          <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
            <table className="w-full text-xs">
              <thead className="bg-zinc-50 text-left text-[10px] uppercase text-zinc-500">
                <tr>
                  <th className="p-2">{tri(locale, "Centro de Custos", "Cost Center", "Centre de Coûts")}</th>
                  <th className="p-2">{tri(locale, "Natureza", "Nature", "Nature")}</th>
                  <th className="p-2 text-right">CAPEX</th>
                  <th className="p-2 text-right">CAPEX %</th>
                  <th className="p-2 text-right">{tri(locale, "OPEX Anual", "Annual OPEX", "OPEX Annuel")}</th>
                  <th className="p-2 text-right">OPEX %</th>
                </tr>
              </thead>
              <tbody>
                {costCenters.centers.map((cc) => (
                  <tr key={cc.code} className="border-t border-zinc-100">
                    <td className="p-2 font-medium text-zinc-800">
                      {tri(locale, cc.label_pt || cc.label, cc.label_en || cc.label, cc.label_en || cc.label)}
                    </td>
                    <td className="p-2 text-zinc-500">
                      {tri(locale, cc.nature_label_pt || cc.nature_label, cc.nature_label_en || cc.nature_label, cc.nature_label_en || cc.nature_label)}
                    </td>
                    <td className="p-2 text-right tabular-nums">
                      {formatIndicatorValue(cc.capex_base, currency, intlLocale)}
                    </td>
                    <td className="p-2 text-right tabular-nums text-zinc-500">
                      {cc.capex_share_pct.toFixed(1)}%
                    </td>
                    <td className="p-2 text-right tabular-nums">
                      {formatIndicatorValue(cc.opex_base, currency, intlLocale)}
                    </td>
                    <td className="p-2 text-right font-semibold tabular-nums text-slate-800">
                      {cc.opex_share_pct.toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </>
  );
}
