"use client";

import { Building2, Coins, Globe2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type {
  DualCurrencySummary,
  EcbaSummary,
  ExpansionSummary,
} from "@/lib/types/analysis";

interface VimDepthSummaryProps {
  currency: string;
  expansion?: ExpansionSummary | null;
  dualCurrency?: DualCurrencySummary | null;
  ecba?: EcbaSummary | null;
}

export function VimDepthSummary({
  currency,
  expansion,
  dualCurrency,
  ecba,
}: VimDepthSummaryProps) {
  const { locale, intlLocale, formatMoney } = useI18n();

  if (!expansion && !dualCurrency && !ecba) return null;

  return (
    <div className="mt-4 grid gap-3 md:grid-cols-3">
      {expansion?.is_expansion ? (
        <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3.5">
          <div className="mb-2 flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-zinc-500">
              <Building2 className="h-3.5 w-3.5" />
              VIM-EXP · {tri(locale, "Expansão Incremental", "Incremental (IPPA Mod. 6)", "Expansion Incrémentale (IPPA Mod. 6)")}
            </span>
            <Badge variant={expansion.incremental_npv >= 0 ? "success" : "danger"}>
              {tri(locale, "Expansão", "Brownfield", "Brownfield")}
            </Badge>
          </div>
          <dl className="space-y-1.5 text-xs">
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{tri(locale, "VPL Incremental", "Incremental NPV", "VAN Incrémentale")}</dt>
              <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                {formatMoney(expansion.incremental_npv, currency)}
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{tri(locale, "TIR Incremental", "Incremental IRR", "TRI Incrémental")}</dt>
              <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                {expansion.incremental_irr !== null ? `${expansion.incremental_irr.toFixed(1)}%` : "—"}
              </dd>
            </div>
            {expansion.incremental_payback_years !== undefined && expansion.incremental_payback_years !== null ? (
              <div className="flex justify-between gap-2">
                <dt className="text-zinc-500">{tri(locale, "Payback Incremental", "Incremental Payback", "Payback Incrémental")}</dt>
                <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                  {expansion.incremental_payback_years.toFixed(1)} {tri(locale, "anos", "yrs", "ans")}
                </dd>
              </div>
            ) : null}
            {expansion.consolidated_min_dscr !== undefined && expansion.consolidated_min_dscr !== null ? (
              <div className="flex justify-between gap-2">
                <dt className="text-zinc-500">{tri(locale, "DSCR Consolidado (Mín.)", "Consolidated DSCR (Min)", "DSCR Consolidé (Min)")}</dt>
                <dd className="font-mono font-semibold text-teal-700">
                  {expansion.consolidated_min_dscr.toFixed(2)}x
                </dd>
              </div>
            ) : null}
            {expansion.historical_summary ? (
              <div className="flex justify-between gap-2">
                <dt className="text-zinc-500">
                  {tri(
                    locale,
                    `CAGR Hist. (${expansion.historical_summary.years_count}a)`,
                    `Hist. CAGR (${expansion.historical_summary.years_count}y)`,
                    `TCAC Hist. (${expansion.historical_summary.years_count}a)`,
                  )}
                </dt>
                <dd className="font-mono text-zinc-700 dark:text-zinc-300">
                  {expansion.historical_summary.historical_revenue_cagr_pct.toFixed(1)}%
                </dd>
              </div>
            ) : null}
            {expansion.starting_balance_sheet ? (
              <>
                <div className="flex justify-between gap-2">
                  <dt className="text-zinc-500">{tri(locale, "Activos Existentes", "Existing Assets", "Actifs Existants")}</dt>
                  <dd className="font-mono text-zinc-700 dark:text-zinc-300">
                    {formatMoney(expansion.starting_balance_sheet.existing_assets_value, currency)}
                  </dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-zinc-500">{tri(locale, "Activos Pós-Expansão", "Post-Expansion Assets", "Actifs Post-Expansion")}</dt>
                  <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                    {formatMoney(expansion.starting_balance_sheet.total_post_expansion_assets, currency)}
                  </dd>
                </div>
                {expansion.starting_balance_sheet.post_expansion_debt_to_equity !== undefined &&
                expansion.starting_balance_sheet.post_expansion_debt_to_equity !== null ? (
                  <div className="flex justify-between gap-2">
                    <dt className="text-zinc-500">{tri(locale, "Dívida/CP Pós-Expansão", "Post-Exp. Debt/Equity", "Dette/FP Post-Expansion")}</dt>
                    <dd className="font-mono text-zinc-700 dark:text-zinc-300">
                      {expansion.starting_balance_sheet.post_expansion_debt_to_equity.toFixed(2)}x
                    </dd>
                  </div>
                ) : null}
              </>
            ) : null}
          </dl>
        </div>
      ) : null}

      {dualCurrency ? (
        <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3.5">
          <div className="mb-2 flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-zinc-500">
              <Coins className="h-3.5 w-3.5" />
              COMFAR FX · {tri(locale, "Split Cambial", "Local vs USD Split", "Répartition Devises")}
            </span>
            <Badge variant={dualCurrency.fx_coverage_ratio >= 1 ? "success" : "warning"}>
              FX {dualCurrency.fx_coverage_ratio.toFixed(2)}x
            </Badge>
          </div>
          <dl className="space-y-1.5 text-xs">
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{tri(locale, "CAPEX Importado (USD)", "Imported CAPEX (USD)", "CAPEX Importé (USD)")}</dt>
              <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                ${dualCurrency.capex_fx_usd.toLocaleString(intlLocale)}
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{tri(locale, "Saldo FX / Ano (USD)", "Net FX / Year (USD)", "Solde FX / An (USD)")}</dt>
              <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                ${dualCurrency.net_fx_position_annual_usd.toLocaleString(intlLocale)}
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{tri(locale, "Câmbio Base", "FX Rate Used", "Taux de Change")}</dt>
              <dd className="font-mono text-zinc-700 dark:text-zinc-300">
                {dualCurrency.exchange_rate_local_per_usd} {dualCurrency.local_currency}/USD
              </dd>
            </div>
          </dl>
        </div>
      ) : null}

      {ecba ? (
        <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3.5">
          <div className="mb-2 flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-zinc-500">
              <Globe2 className="h-3.5 w-3.5" />
              VIM-ECO · {tri(locale, "Preços-Sombra ECBA", "ECBA Shadow Prices", "Prix de Référence ECBA")}
            </span>
            <Badge variant={ecba.bcr >= 1 ? "success" : "default"}>
              BCR {ecba.bcr.toFixed(2)}x
            </Badge>
          </div>
          <dl className="space-y-1.5 text-xs">
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">SCF / SWR / SER</dt>
              <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                {ecba.scf.toFixed(2)} / {ecba.swr.toFixed(2)} / +{ecba.ser_premium_pct}%
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{tri(locale, "VAL Económico (ENPV)", "Economic NPV (ENPV)", "VAN Économique (VANE)")}</dt>
              <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                {formatMoney(ecba.enpv, currency)}
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{tri(locale, "VAB Médio / Ano", "Avg Value Added (GVA)", "Valeur Ajoutée Moy. / An")}</dt>
              <dd className="font-mono text-zinc-700 dark:text-zinc-300">
                {formatMoney(ecba.value_added_annual_avg, currency)}
              </dd>
            </div>
          </dl>
        </div>
      ) : null}
    </div>
  );
}
