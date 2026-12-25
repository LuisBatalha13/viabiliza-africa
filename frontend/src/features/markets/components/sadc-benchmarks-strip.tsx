"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowUpRight, Bank, ChartLineUp, TrendUp } from "@phosphor-icons/react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { marketsApi } from "@/lib/api/markets-api";
import type { SectorBenchmarksResponse } from "@/lib/types/markets";

export function SadcBenchmarksStrip({ sector }: { sector?: string }) {
  const { locale } = useI18n();
  const [data, setData] = useState<SectorBenchmarksResponse | null>(null);

  useEffect(() => {
    let active = true;
    marketsApi
      .getSectorBenchmarks(sector)
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {
        // Complementar; falha silenciosa não bloqueia o fluxo principal
      });
    return () => {
      active = false;
    };
  }, [sector]);

  if (!data) return null;

  return (
    <section className="rounded-2xl border border-white/[0.10] bg-[#111715]/95 p-4 text-[#F3F6F4] shadow-[inset_0_1px_0_rgba(255,255,255,0.08),0_8px_24px_-14px_rgba(15,23,42,0.45)] backdrop-blur-xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-white/[0.12] bg-white/[0.07] text-emerald-300 backdrop-blur-md shadow-[inset_0_1px_0_rgba(255,255,255,0.12)]">
            <ChartLineUp weight="duotone" className="h-5 w-5" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-semibold uppercase tracking-[0.12em] text-emerald-300">
                ViabilizA+ Markets
              </span>
              <span className="rounded-full border border-white/[0.10] bg-white/[0.06] px-2 py-0.5 text-[10px] font-medium text-zinc-300">
                BODIVA + SADC Benchmarks
              </span>
            </div>
            <p className="mt-0.5 text-xs text-zinc-400">
              {tri(
                locale,
                "Múltiplos reais de cotadas Angola/SADC e curva soberana para estudos de viabilidade e crédito.",
                "Live listed comparables and sovereign yield curves for feasibility studies and credit analysis.",
                "Multiples réels de sociétés cotées Angola/SADC et courbe souveraine pour études de faisabilité et crédit.",
              )}
            </p>
          </div>
        </div>

        <Link
          href="/mercados"
          className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white px-3.5 py-2 text-xs font-semibold text-[#111312] shadow-xs transition-colors duration-150 hover:bg-zinc-100"
        >
          {tri(locale, "Abrir Terminal Markets", "Open Markets Terminal", "Ouvrir le Terminal Markets")}
          <ArrowUpRight weight="bold" className="h-3.5 w-3.5" />
        </Link>
      </div>

      <div className="mt-3.5 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-white/[0.08] bg-white/[0.05] px-3.5 py-2.5 backdrop-blur-md">
          <p className="text-[10px] font-semibold uppercase tracking-wide text-zinc-400">
            BODIVA MBA ({data.bodiva_count} {tri(locale, "cotadas", "listed", "cotées")})
          </p>
          <p className="mt-1 font-mono text-sm font-semibold tabular-nums text-white">
            P/E {data.bodiva_median_pe.toFixed(1)}x · Div {data.bodiva_median_div_yield_pct.toFixed(1)}%
          </p>
        </div>
        <div className="rounded-xl border border-white/[0.08] bg-white/[0.05] px-3.5 py-2.5 backdrop-blur-md">
          <p className="text-[10px] font-semibold uppercase tracking-wide text-zinc-400">
            SADC ({data.sadc_count} {tri(locale, "pares", "peers", "pairs")})
          </p>
          <p className="mt-1 font-mono text-sm font-semibold tabular-nums text-white">
            EV/EBITDA {data.sadc_median_ev_ebitda.toFixed(1)}x · ROE {data.sadc_median_roe_pct.toFixed(1)}%
          </p>
        </div>
        <div className="rounded-xl border border-white/[0.08] bg-white/[0.05] px-3.5 py-2.5 backdrop-blur-md">
          <p className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wide text-zinc-400">
            <Bank weight="duotone" className="h-3.5 w-3.5 text-zinc-300" />
            {tri(locale, "Taxa Soberana Angola Rf (CAPM)", "Angola Sovereign Rf (CAPM)", "Taux Souverain Angola Rf (MEDAF)")}
          </p>
          <p className="mt-1 font-mono text-sm font-semibold tabular-nums text-white">
            {tri(locale, "OTNR 5A", "OTNR 5Y", "OTNR 5A")} {data.angola_otnr_5y_pct.toFixed(2)}% · OT-ME USD {data.angola_otme_usd_5y_pct.toFixed(2)}%
          </p>
        </div>
        <div className="rounded-xl border border-white/[0.08] bg-white/[0.05] px-3.5 py-2.5 backdrop-blur-md">
          <p className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wide text-zinc-400">
            <TrendUp weight="duotone" className="h-3.5 w-3.5 text-emerald-300" />
            {tri(locale, "Margem EBITDA Mediana SADC", "SADC Median EBITDA Margin", "Marge EBITDA Médiane SADC")}
          </p>
          <p className="mt-1 font-mono text-sm font-semibold tabular-nums text-white">
            {data.sadc_median_ebitda_margin_pct.toFixed(1)}% · BT 364D {data.angola_bt_364d_pct.toFixed(2)}%
          </p>
        </div>
      </div>
    </section>
  );
}
