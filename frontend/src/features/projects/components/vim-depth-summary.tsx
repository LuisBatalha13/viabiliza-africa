"use client";

import { Building2, Coins, Globe2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { useI18n } from "@/components/providers/locale-provider";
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
  const { locale, formatMoney } = useI18n();
  const isEn = locale === "en";

  if (!expansion && !dualCurrency && !ecba) return null;

  return (
    <div className="mt-4 grid gap-3 md:grid-cols-3">
      {expansion?.is_expansion ? (
        <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3.5">
          <div className="mb-2 flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-zinc-500">
              <Building2 className="h-3.5 w-3.5" />
              VIM-EXP · {isEn ? "Incremental (IPPA Mod. 6)" : "Expansão Incremental"}
            </span>
            <Badge variant={expansion.incremental_npv >= 0 ? "success" : "danger"}>
              {isEn ? "Brownfield" : "Expansão"}
            </Badge>
          </div>
          <dl className="space-y-1.5 text-xs">
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{isEn ? "Incremental NPV" : "VPL Incremental"}</dt>
              <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                {formatMoney(expansion.incremental_npv, currency)}
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{isEn ? "Incremental IRR" : "TIR Incremental"}</dt>
              <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                {expansion.incremental_irr !== null ? `${expansion.incremental_irr.toFixed(1)}%` : "—"}
              </dd>
            </div>
            {expansion.incremental_payback_years !== undefined && expansion.incremental_payback_years !== null ? (
              <div className="flex justify-between gap-2">
                <dt className="text-zinc-500">{isEn ? "Incremental Payback" : "Payback Incremental"}</dt>
                <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                  {expansion.incremental_payback_years.toFixed(1)} {isEn ? "yrs" : "anos"}
                </dd>
              </div>
            ) : null}
            {expansion.consolidated_min_dscr !== undefined && expansion.consolidated_min_dscr !== null ? (
              <div className="flex justify-between gap-2">
                <dt className="text-zinc-500">{isEn ? "Consolidated DSCR (Min)" : "DSCR Consolidado (Mín.)"}</dt>
                <dd className="font-mono font-semibold text-teal-700">
                  {expansion.consolidated_min_dscr.toFixed(2)}x
                </dd>
              </div>
            ) : null}
            {expansion.historical_summary ? (
              <div className="flex justify-between gap-2">
                <dt className="text-zinc-500">
                  {isEn ? `Hist. CAGR (${expansion.historical_summary.years_count}y)` : `CAGR Hist. (${expansion.historical_summary.years_count}a)`}
                </dt>
                <dd className="font-mono text-zinc-700 dark:text-zinc-300">
                  {expansion.historical_summary.historical_revenue_cagr_pct.toFixed(1)}%
                </dd>
              </div>
            ) : null}
            {expansion.starting_balance_sheet ? (
              <>
                <div className="flex justify-between gap-2">
                  <dt className="text-zinc-500">{isEn ? "Existing Assets" : "Activos Existentes"}</dt>
                  <dd className="font-mono text-zinc-700 dark:text-zinc-300">
                    {formatMoney(expansion.starting_balance_sheet.existing_assets_value, currency)}
                  </dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-zinc-500">{isEn ? "Post-Expansion Assets" : "Activos Pós-Expansão"}</dt>
                  <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                    {formatMoney(expansion.starting_balance_sheet.total_post_expansion_assets, currency)}
                  </dd>
                </div>
                {expansion.starting_balance_sheet.post_expansion_debt_to_equity !== undefined &&
                expansion.starting_balance_sheet.post_expansion_debt_to_equity !== null ? (
                  <div className="flex justify-between gap-2">
                    <dt className="text-zinc-500">{isEn ? "Post-Exp. Debt/Equity" : "Dívida/CP Pós-Expansão"}</dt>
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
              COMFAR FX · {isEn ? "Local vs USD Split" : "Split Cambial"}
            </span>
            <Badge variant={dualCurrency.fx_coverage_ratio >= 1 ? "success" : "warning"}>
              FX {dualCurrency.fx_coverage_ratio.toFixed(2)}x
            </Badge>
          </div>
          <dl className="space-y-1.5 text-xs">
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{isEn ? "Imported CAPEX (USD)" : "CAPEX Importado (USD)"}</dt>
              <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                ${dualCurrency.capex_fx_usd.toLocaleString()}
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{isEn ? "Net FX / Year (USD)" : "Saldo FX / Ano (USD)"}</dt>
              <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                ${dualCurrency.net_fx_position_annual_usd.toLocaleString()}
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{isEn ? "FX Rate Used" : "Câmbio Base"}</dt>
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
              VIM-ECO · {isEn ? "ECBA Shadow Prices" : "Preços-Sombra ECBA"}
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
              <dt className="text-zinc-500">{isEn ? "Economic NPV (ENPV)" : "VAL Económico (ENPV)"}</dt>
              <dd className="font-mono font-semibold text-zinc-900 dark:text-zinc-100">
                {formatMoney(ecba.enpv, currency)}
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-zinc-500">{isEn ? "Avg Value Added (GVA)" : "VAB Médio / Ano"}</dt>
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
