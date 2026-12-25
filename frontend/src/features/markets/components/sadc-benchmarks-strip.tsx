"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowUpRight, CandlestickChart, Landmark, TrendingUp } from "lucide-react";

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
        // O widget é complementar; falha silenciosa não bloqueia o fluxo principal
      });
    return () => {
      active = false;
    };
  }, [sector]);

  if (!data) return null;

  return (
    <section className="rounded-2xl border border-slate-200 bg-gradient-to-r from-[#0B2265] via-[#102A7A] to-[#0F3460] p-4 text-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-600/20 text-amber-300">
            <CandlestickChart className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wider text-amber-300">
                ViabilizA+ Markets
              </span>
              <span className="rounded-full bg-white/10 px-2 py-0.5 text-[10px] font-medium text-slate-200">
                BODIVA + SADC Benchmarks
              </span>
            </div>
            <p className="text-xs text-slate-200">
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
          className="inline-flex items-center gap-1.5 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-amber-300"
        >
          {tri(locale, "Abrir Terminal Markets", "Open Markets Terminal", "Ouvrir le Terminal Markets")}
          <ArrowUpRight className="h-3.5 w-3.5" />
        </Link>
      </div>

      <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl bg-white/10 px-3 py-2">
          <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-300">
            BODIVA MBA ({data.bodiva_count} {tri(locale, "cotadas", "listed", "cotées")})
          </p>
          <p className="mt-0.5 text-sm font-bold tabular-nums">
            P/E {data.bodiva_median_pe.toFixed(1)}x · Div {data.bodiva_median_div_yield_pct.toFixed(1)}%
          </p>
        </div>
        <div className="rounded-xl bg-white/10 px-3 py-2">
          <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-300">
            SADC ({data.sadc_count} {tri(locale, "pares", "peers", "pairs")})
          </p>
          <p className="mt-0.5 text-sm font-bold tabular-nums">
            EV/EBITDA {data.sadc_median_ev_ebitda.toFixed(1)}x · ROE {data.sadc_median_roe_pct.toFixed(1)}%
          </p>
        </div>
        <div className="rounded-xl bg-white/10 px-3 py-2">
          <p className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wide text-slate-300">
            <Landmark className="h-3 w-3 text-amber-300" />
            {tri(locale, "Taxa Soberana Angola Rf (CAPM)", "Angola Sovereign Rf (CAPM)", "Taux Souverain Angola Rf (MEDAF)")}
          </p>
          <p className="mt-0.5 text-sm font-bold tabular-nums">
            {tri(locale, "OTNR 5A", "OTNR 5Y", "OTNR 5A")} {data.angola_otnr_5y_pct.toFixed(2)}% · OT-ME USD {data.angola_otme_usd_5y_pct.toFixed(2)}%
          </p>
        </div>
        <div className="rounded-xl bg-white/10 px-3 py-2">
          <p className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wide text-slate-300">
            <TrendingUp className="h-3 w-3 text-emerald-300" />
            {tri(locale, "Margem EBITDA Mediana SADC", "SADC Median EBITDA Margin", "Marge EBITDA Médiane SADC")}
          </p>
          <p className="mt-0.5 text-sm font-bold tabular-nums">
            {data.sadc_median_ebitda_margin_pct.toFixed(1)}% · BT 364D {data.angola_bt_364d_pct.toFixed(2)}%
          </p>
        </div>
      </div>
    </section>
  );
}
