"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowDownRight,
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  BarChart3,
  Building2,
  ShieldCheck,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { MarketingShell } from "@/features/marketing/components/marketing-shell";
import { LiveMarketsTickerBar } from "@/features/markets/components/live-ticker-bar";
import { PriceChartPro } from "@/features/markets/components/price-chart-pro";
import { tri } from "@/i18n/tri";
import { marketsApi } from "@/lib/api/markets-api";
import { localizeProjectSector } from "@/lib/i18n/project-labels";
import type { PublicMarketCompanyProfileResponse, PublicMarketsSnapshotResponse } from "@/lib/types/markets";

export function PublicIssuerProfile({ ticker }: { ticker: string }) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [data, setData] = useState<PublicMarketCompanyProfileResponse | null>(null);
  const [snapshot, setSnapshot] = useState<PublicMarketsSnapshotResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setNotFound(false);
    Promise.all([
      marketsApi.getPublicCompany(ticker, "AOA"),
      marketsApi.getPublicSnapshot("AOA", "ALL").catch(() => null),
    ])
      .then(([res, snap]) => {
        if (active) {
          setData(res);
          if (snap) setSnapshot(snap);
        }
      })
      .catch(() => {
        if (active) setNotFound(true);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [ticker]);

  const c = data?.company;

  return (
    <MarketingShell
      topTicker={
        <LiveMarketsTickerBar
          variant="public"
          companies={snapshot?.companies ?? (c ? [c, ...(data?.peers ?? [])] : [])}
          indices={snapshot?.indices ?? []}
          yields={snapshot?.sovereign_yields ?? []}
          fxRates={snapshot?.fx_snapshot?.rates ?? data?.fx_snapshot?.rates}
          displayCurrency={snapshot?.display_currency || "AOA"}
        />
      }
    >
      <div className="mx-auto max-w-6xl space-y-6 px-4 py-10 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link href="/bolsa" className="inline-flex items-center gap-2 text-xs font-semibold text-zinc-600 hover:text-[#0B2265]">
            <ArrowLeft className="h-4 w-4" />
            {t3("Voltar às Cotações BODIVA & SADC", "Back to BODIVA & SADC Quotes", "Retour aux Cotations")}
          </Link>
          <Link href="/markets#precos" className="text-xs font-bold text-[#047857] hover:underline">
            {t3("Ver Mensalidades & Passes 24h–7d →", "View Monthly Plans & Passes →", "Voir Abonnements & Pass →")}
          </Link>
        </div>

        {loading ? (
          <PageLoader layout="section" />
        ) : notFound || !c ? (
          <Card className="py-14 text-center">
            <Building2 className="mx-auto h-10 w-10 text-zinc-400" />
            <h1 className="mt-3 text-xl font-bold text-zinc-900">
              {t3("Emitente não encontrado", "Issuer not found", "Émetteur introuvable")}
            </h1>
            <p className="mt-1 text-sm text-zinc-500">Ticker: {ticker.toUpperCase()}</p>
          </Card>
        ) : (
          <>
            <Card className="border-zinc-200 bg-white p-6">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="warning">{c.exchange_code}</Badge>
                    <Badge variant="info">{localizeProjectSector(c.sector, c.sector, locale)}</Badge>
                    <span className="font-mono text-xs text-zinc-500">
                      {c.ticker} · ISIN {c.isin || "—"}
                    </span>
                  </div>
                  <h1 className="mt-2 font-[family-name:var(--font-poppins)] text-2xl font-extrabold text-[#0a1a2e] sm:text-3xl">
                    {c.company_name}
                  </h1>
                  <p className="mt-2 max-w-3xl text-sm text-zinc-600">{c.description}</p>
                </div>

                <div className="rounded-2xl border border-zinc-200 bg-zinc-50 px-5 py-3 text-right">
                  <p className="text-[11px] font-semibold uppercase text-zinc-500">
                    {t3("Último Fecho", "Last Close", "Dernière Clôture")}
                  </p>
                  <p className="font-[family-name:var(--font-poppins)] text-2xl font-extrabold text-[#0B2265] tabular-nums">
                    {c.latest_price.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {c.currency}
                  </p>
                  <p className="font-mono text-xs text-zinc-500">
                    ≈ {c.price_usd.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} USD
                  </p>
                  <p className={`mt-1 text-xs font-bold ${c.change_pct >= 0 ? "text-emerald-700" : "text-rose-600"}`}>
                    {c.change_pct >= 0 ? <ArrowUpRight className="mr-0.5 inline h-3.5 w-3.5" /> : <ArrowDownRight className="mr-0.5 inline h-3.5 w-3.5" />}
                    {c.change_pct >= 0 ? "+" : ""}
                    {c.change_pct.toFixed(2)}%
                  </p>
                </div>
              </div>

              <div className="mt-6">
                <PriceChartPro
                  key={c.ticker}
                  ticker={c.ticker}
                  isPublic
                  ohlc={c.ohlc_series}
                  fallbackPoints={c.price_history}
                  currency={c.currency}
                  onExportCsv={
                    c.ohlc_series?.bars?.length
                      ? async (hz) => {
                          try {
                            const latest = await marketsApi.getPublicCompanyOhlcv(c.ticker, hz, c.currency);
                            const exportBars = latest.ohlc_series?.bars?.length ? latest.ohlc_series.bars : c.ohlc_series!.bars;
                            const header = "Date,Open,High,Low,Close,Volume,Currency\n";
                            const rows = exportBars
                              .map((b) => `${b.date},${b.open},${b.high},${b.low},${b.close},${b.volume},${c.currency}`)
                              .join("\n");
                            const blob = new Blob([header + rows], { type: "text/csv;charset=utf-8;" });
                            const url = URL.createObjectURL(blob);
                            const link = document.createElement("a");
                            link.href = url;
                            link.download = `${c.ticker}_ohlcv_${hz}_${c.currency}.csv`;
                            link.click();
                            URL.revokeObjectURL(url);
                          } catch {
                            /* fallback noop */
                          }
                        }
                      : undefined
                  }
                />
              </div>

              <div className="mt-5 grid gap-3 sm:grid-cols-4">
                <div className="rounded-xl border border-zinc-200 p-3 text-xs">
                  <p className="text-zinc-500">EV / EBITDA</p>
                  <p className="mt-0.5 font-mono text-base font-bold text-[#0B2265]">{c.ev_ebitda?.toFixed(2) ?? "—"}x</p>
                </div>
                <div className="rounded-xl border border-zinc-200 p-3 text-xs">
                  <p className="text-zinc-500">{t3("Rácio P / L (P/E)", "P / E Ratio", "Ratio P / E")}</p>
                  <p className="mt-0.5 font-mono text-base font-bold text-zinc-900">{c.pe_ratio?.toFixed(2) ?? "—"}x</p>
                </div>
                <div className="rounded-xl border border-zinc-200 p-3 text-xs">
                  <p className="text-zinc-500">{t3("Rent. Dividendo", "Dividend Yield", "Rendement Dividende")}</p>
                  <p className="mt-0.5 font-mono text-base font-bold text-emerald-700">{c.dividend_yield_pct?.toFixed(1) ?? "—"}%</p>
                </div>
                <div className="rounded-xl border border-zinc-200 p-3 text-xs">
                  <p className="text-zinc-500">{t3("Beta (CAPM)", "Beta (CAPM)", "Bêta (MEDAF)")}</p>
                  <p className="mt-0.5 font-mono text-base font-bold text-zinc-900">{c.beta.toFixed(2)}</p>
                </div>
              </div>

              {c.analytics_360?.shareholders?.length || c.analytics_360?.subsidiaries?.length ? (
                <div className="mt-5 grid gap-4 border-t border-zinc-200 pt-5 md:grid-cols-2">
                  {c.analytics_360?.shareholders?.length ? (
                    <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-4 text-xs">
                      <h3 className="font-bold text-[#0B2265]">
                        {t3("Estrutura Accionista (Governação)", "Shareholding Structure", "Structure Actionnariale")}
                      </h3>
                      <div className="mt-2.5 space-y-2">
                        {c.analytics_360.shareholders.map((sh) => (
                          <div key={sh.name} className="flex items-center justify-between gap-2 border-b border-zinc-200/70 pb-1.5 last:border-0 last:pb-0">
                            <div>
                              <p className="font-semibold text-zinc-800">{sh.name}</p>
                              <p className="text-[10px] text-zinc-500">{sh.investor_type} · {sh.provenance}</p>
                            </div>
                            <span className="font-mono font-bold text-[#0B2265]">{sh.stake_pct.toFixed(1)}%</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null}

                  {c.analytics_360?.subsidiaries?.length ? (
                    <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-4 text-xs">
                      <h3 className="font-bold text-[#0B2265]">
                        {t3("Subsidiárias & Consolidação de Grupo", "Subsidiaries & Group Entities", "Filiales & Consolidation")}
                      </h3>
                      <div className="mt-2.5 space-y-2">
                        {c.analytics_360.subsidiaries.map((sub) => (
                          <div key={sub.name} className="flex items-center justify-between gap-2 border-b border-zinc-200/70 pb-1.5 last:border-0 last:pb-0">
                            <div>
                              <p className="font-semibold text-zinc-800">{sub.name}</p>
                              <p className="text-[10px] text-zinc-500">{sub.jurisdiction} · {sub.sector}</p>
                            </div>
                            <span className="font-mono font-bold text-emerald-700">{sub.ownership_pct.toFixed(1)}%</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null}
                </div>
              ) : null}
            </Card>

            <Card className="border-[#0B2265]/20 bg-gradient-to-r from-[#07162c] to-[#0B2265] p-6 text-white">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div className="max-w-2xl">
                  <h2 className="font-[family-name:var(--font-poppins)] text-xl font-bold">
                    {t3(
                      "Desbloqueie Demonstrações Financeiras 3 Anos, Screener de Pares & Injecção DCF",
                      "Unlock 3-Year Financials, Peer Screener & DCF Injection",
                      "Débloquez États Financiers 3 Ans, Screener & Injection DCF",
                    )}
                  </h2>
                  <p className="mt-1 text-xs text-white/75">
                    {t3(
                      "Acesso desde 5.000 Kz (Passe 24h) ou 35.000 Kz/mês (Investidor) via Multicaixa Express.",
                      "Access starting at 5,000 AOA (24h Pass) or 35,000 AOA/month via AppyPay.",
                      "Accès dès 5 000 Kz (Pass 24h) ou 35 000 Kz/mois.",
                    )}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Link href="/planos/checkout?plan=markets_investor&cycle=pass_24h&currency=AOA">
                    <Button variant="secondary" size="sm">
                      {t3("Passe 24h (5.000 Kz)", "24h Pass (5,000 AOA)", "Pass 24h (5 000 Kz)")}
                      <ArrowRight className="ml-1.5 h-3.5 w-3.5" />
                    </Button>
                  </Link>
                  <Link href="/mercados">
                    <Button variant="outline" size="sm" className="border-white/30 bg-white/10 text-white hover:bg-white/20">
                      <BarChart3 className="mr-1.5 h-3.5 w-3.5" />
                      {t3("Abrir no Terminal", "Open in Terminal", "Ouvrir au Terminal")}
                    </Button>
                  </Link>
                </div>
              </div>
            </Card>

            {data?.peers && data.peers.length > 0 ? (
              <Card className="border-zinc-200 bg-white p-5">
                <h3 className="text-sm font-bold text-[#0a1a2e]">
                  {t3(`Outras Cotadas em ${c.exchange_code}`, `Other Listed Equities on ${c.exchange_code}`, `Autres Valeurs sur ${c.exchange_code}`)}
                </h3>
                <div className="mt-3 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
                  {data.peers.map((p) => (
                    <Link
                      key={p.ticker}
                      href={`/bolsa/${p.ticker}`}
                      className="rounded-xl border border-zinc-200 p-3 text-xs transition hover:border-[#0B2265]"
                    >
                      <p className="font-bold text-[#0B2265]">{p.ticker}</p>
                      <p className="truncate text-[11px] text-zinc-500">{p.company_name}</p>
                      <p className="mt-1.5 font-mono font-semibold text-zinc-900">
                        {p.latest_price.toLocaleString(intlLocale)} {p.currency}{" "}
                        <span className={p.change_pct >= 0 ? "text-emerald-700" : "text-rose-600"}>
                          ({p.change_pct >= 0 ? "+" : ""}
                          {p.change_pct.toFixed(2)}%)
                        </span>
                      </p>
                    </Link>
                  ))}
                </div>
              </Card>
            ) : null}

            <p className="flex items-center gap-2 text-[11px] text-zinc-500">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
              {c.source_provider} · {t3("Informação consolidada pós-fecho para análise quantitativa.", "Consolidated post-close data for quantitative analysis.", "Données consolidées post-clôture.")}
            </p>
          </>
        )}
      </div>
    </MarketingShell>
  );
}
