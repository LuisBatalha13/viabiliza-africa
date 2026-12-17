"use client";

import { useCallback, useEffect, useState } from "react";
import { Activity, BookOpen, Download, Layers, RefreshCw } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { marketsApi } from "@/lib/api/markets-api";
import type {
  MarketCompany,
  MarketSessionSummaryResponse,
  OrderBookDepthResponse,
} from "@/lib/types/markets";

function fmtCompact(val: number, ccy: string, intlLocale: string): string {
  const abs = Math.abs(val);
  if (abs >= 1_000_000_000_000) return `${(val / 1_000_000_000_000).toFixed(2)}T ${ccy}`;
  if (abs >= 1_000_000_000) return `${(val / 1_000_000_000).toFixed(2)}B ${ccy}`;
  if (abs >= 1_000_000) return `${(val / 1_000_000).toFixed(1)}M ${ccy}`;
  return `${val.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} ${ccy}`;
}

export function MarketSessionAndTreemap({
  exchangeCode,
  displayCurrency,
  companies,
  onSelectTicker,
}: {
  exchangeCode: string;
  displayCurrency: string;
  companies: MarketCompany[];
  onSelectTicker: (ticker: string) => void;
}) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [session, setSession] = useState<MarketSessionSummaryResponse | null>(null);
  const [selectedTicker, setSelectedTicker] = useState<string>(companies[0]?.ticker ?? "BAIAAAAA");
  const [book, setBook] = useState<OrderBookDepthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [exportingCsv, setExportingCsv] = useState(false);

  const loadSession = useCallback(async () => {
    setLoading(true);
    try {
      const res = await marketsApi.getSessionSummary(exchangeCode, displayCurrency);
      setSession(res);
    } catch {
      // keep silent fallback
    } finally {
      setLoading(false);
    }
  }, [exchangeCode, displayCurrency]);

  const loadBook = useCallback(async (tk: string) => {
    if (!tk) return;
    try {
      const res = await marketsApi.getOrderBook(tk, displayCurrency);
      setBook(res);
    } catch {
      // ignore
    }
  }, [displayCurrency]);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  useEffect(() => {
    void loadBook(selectedTicker);
  }, [loadBook, selectedTicker]);

  async function handleExportSessionCsv() {
    setExportingCsv(true);
    try {
      const { blob, filename } = await marketsApi.exportSessionCsv(exchangeCode, displayCurrency);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename || `viabiliza_session_${exchangeCode}_${displayCurrency}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success(t3("CSV da sessão exportado!", "Session CSV exported!", "CSV de session exporté !"));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Acesso ao export CSV requer Passe/Subscrição Markets.", "CSV export requires Markets Terminal access.", "Export CSV réservé au Terminal Markets."));
    } finally {
      setExportingCsv(false);
    }
  }

  if (loading && !session) {
    return <PageLoader layout="section" message={t3("A carregar Resumo da Sessão & Livro EOD...", "Loading Session Summary & EOD Order Book...", "Chargement de la session...")} />;
  }

  const treemap = session?.treemap_1m ?? [];
  const maxBookCum = Math.max(book?.total_bid_qty ?? 1, book?.total_ask_qty ?? 1, 1);

  return (
    <div className="space-y-4">
      {/* 1. Resumo da Sessão Diária */}
      <Card variant="panel" className="space-y-4">
        <CardHeader
          eyebrow={t3(`Resumo da Sessão · ${session?.session_date ?? ""}`, `Daily Session Summary · ${session?.session_date ?? ""}`, `Résumé de Session · ${session?.session_date ?? ""}`)}
          title={t3("Volume Negociado, Segmentos (MBA / OT-NR / OT-ME / Privadas) & Concentração HHI", "Session Turnover, Segments & HHI Liquidity Concentration", "Volume Négocié, Segments & Concentration HHI")}
          action={
            <div className="flex flex-wrap gap-2">
              <Button size="sm" variant="outline" onClick={() => void loadSession()}>
                <RefreshCw className="h-3.5 w-3.5" />
                {t3("Actualizar", "Refresh", "Actualiser")}
              </Button>
              <Button size="sm" loading={exportingCsv} onClick={() => void handleExportSessionCsv()}>
                <Download className="h-3.5 w-3.5" />
                {t3("Exportar Sessão (CSV)", "Export Session CSV", "Exporter CSV")}
              </Button>
            </div>
          }
        />

        {session ? (
          <>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-slate-500">{t3("Montante Global Estimado", "Estimated Total Turnover", "Volume Total Estimé")}</p>
                <p className="mt-1 font-mono text-lg font-bold text-[#0B2265]">
                  {fmtCompact(session.total_turnover_display, session.display_currency, intlLocale)}
                </p>
                <p className="text-[11px] text-slate-500">
                  {session.total_instruments} {t3("instrumentos", "instruments", "instruments")} · {session.total_trades_estimated} {t3("negócios", "trades", "transactions")}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-slate-500">{t3("Liquidez Acções (MBA)", "Equities Turnover", "Volume Actions")}</p>
                <p className="mt-1 font-mono text-lg font-bold text-slate-900">
                  {fmtCompact(session.equities_turnover_display, session.display_currency, intlLocale)}
                </p>
                <p className="text-[11px] text-slate-500">
                  HHI: <strong className="text-[#0B2265]">{session.turnover_hhi.toLocaleString(intlLocale)}</strong>
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-slate-500">{t3("Amplitude (Altas / Baixas)", "Market Breadth (Adv / Dec)", "Amplitude (Hausse / Baisse)")}</p>
                <p className="mt-1 font-mono text-lg font-bold">
                  <span className="text-emerald-700">+{session.breadth.advancers}</span>
                  {" / "}
                  <span className="text-rose-600">-{session.breadth.decliners}</span>
                  {" / "}
                  <span className="text-slate-500">{session.breadth.unchanged}</span>
                </p>
                <p className="text-[11px] text-slate-500">{t3("Subidas / Quedas / Estáveis", "Gainers / Losers / Flat", "Hausses / Baisses / Neutre")}</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-slate-500">{t3("Repartição por Segmento", "Segment Breakdown", "Répartition par Segment")}</p>
                <div className="mt-1 space-y-0.5 text-[11px]">
                  {session.segments.map((seg) => (
                    <div key={seg.code} className="flex justify-between">
                      <span className="text-slate-600">{t3(seg.label_pt, seg.label_en, seg.label_fr)} ({seg.instruments_count})</span>
                      <span className="font-mono font-semibold text-slate-900">{fmtCompact(seg.turnover_display, session.display_currency, intlLocale)}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Treemap 1M por Peso no Índice */}
            <div className="space-y-2 pt-2">
              <div className="flex items-center justify-between">
                <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-600">
                  <Layers className="h-4 w-4 text-[#0B2265]" />
                  {t3("Mapa a 1 Mês (Treemap por Peso de Capitalização & Retorno 1M)", "1-Month Market Treemap (Weight by Cap & 1M Return)", "Carte Thermique 1 Mois (Poids & Rendement 1M)")}
                </p>
                <span className="text-[11px] text-slate-400">
                  {t3("Clique num bloco para abrir o Tearsheet", "Click any block to open Tearsheet", "Cliquez pour ouvrir la fiche")}
                </span>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {treemap.map((tile) => {
                  const pos = tile.change_1m_pct >= 0;
                  const basisPct = Math.max(14, Math.min(42, tile.weight_pct * 1.4));
                  return (
                    <button
                      key={tile.ticker}
                      type="button"
                      onClick={() => onSelectTicker(tile.ticker)}
                      style={{ flexBasis: `${basisPct}%`, flexGrow: Math.max(1, Math.round(tile.weight_pct)) }}
                      className={`min-w-[130px] rounded-xl border p-3 text-left transition hover:opacity-95 ${
                        pos
                          ? "border-emerald-300 bg-emerald-50 text-emerald-950"
                          : "border-rose-300 bg-rose-50 text-rose-950"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-1">
                        <span className="font-bold text-xs">{tile.ticker}</span>
                        <Badge className={pos ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800"}>
                          {pos ? "+" : ""}{tile.change_1m_pct.toFixed(2)}%
                        </Badge>
                      </div>
                      <p className="mt-1 truncate text-[11px] opacity-80">{tile.company_name}</p>
                      <p className="mt-1 font-mono text-[10px] opacity-75">
                        {t3("Peso:", "Weight:", "Poids :")} {tile.weight_pct.toFixed(1)}% · {tile.exchange_code}
                      </p>
                    </button>
                  );
                })}
              </div>
            </div>
          </>
        ) : null}
      </Card>

      {/* 2. Livro de Ordens EOD (Profundidade Bid/Ask) */}
      <Card variant="panel" className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-teal-700">
              <BookOpen className="h-4 w-4 text-[#0B2265]" />
              {t3("Livro de Ordens EOD (Profundidade de Mercado)", "EOD Order Book Depth (Bid / Ask Ladder)", "Carnet d'Ordres EOD (Profondeur)")}
            </p>
            <h3 className="mt-0.5 text-base font-bold text-slate-900">
              {book?.company_name || selectedTicker} ({selectedTicker})
            </h3>
          </div>
          <select
            value={selectedTicker}
            onChange={(e) => setSelectedTicker(e.target.value)}
            className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-xs font-bold text-[#0B2265]"
          >
            {companies.map((c) => (
              <option key={c.ticker} value={c.ticker}>
                {c.ticker} · {c.company_name} ({c.exchange_code})
              </option>
            ))}
          </select>
        </div>

        {book ? (
          <>
            <div className="grid gap-3 sm:grid-cols-4 text-xs">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
                <p className="text-slate-500">{t3("Melhor Compra (Best Bid)", "Best Bid", "Meilleure Offre Achat")}</p>
                <p className="mt-0.5 font-mono text-base font-bold text-emerald-700">
                  {book.best_bid.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {book.display_currency}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
                <p className="text-slate-500">{t3("Melhor Venda (Best Ask)", "Best Ask", "Meilleur Prix Vente")}</p>
                <p className="mt-0.5 font-mono text-base font-bold text-rose-600">
                  {book.best_ask.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {book.display_currency}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
                <p className="text-slate-500">{t3("Spread Bid-Ask", "Bid-Ask Spread", "Écart Bid-Ask")}</p>
                <p className="mt-0.5 font-mono text-base font-bold text-[#0B2265]">{book.spread_bps} bps</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
                <p className="text-slate-500">{t3("Desequilíbrio (Imbalance)", "Book Imbalance", "Déséquilibre")}</p>
                <p className={`mt-0.5 font-mono text-base font-bold ${book.imbalance_pct >= 0 ? "text-emerald-700" : "text-rose-600"}`}>
                  {book.imbalance_pct >= 0 ? "+" : ""}{book.imbalance_pct.toFixed(1)}%
                </p>
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2 text-xs">
              {/* Compra (Bids) */}
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/30 p-3">
                <p className="mb-2 flex items-center justify-between font-bold text-emerald-800">
                  <span>{t3("Compra Acumulada (Bids)", "Cumulative Bids", "Achats Cumulés")}</span>
                  <Activity className="h-3.5 w-3.5" />
                </p>
                <div className="space-y-1.5">
                  {book.bids.map((lvl) => {
                    const pct = Math.min(100, (lvl.cumulative_quantity / maxBookCum) * 100);
                    return (
                      <div key={lvl.level} className="relative overflow-hidden rounded border border-emerald-200 bg-white px-2.5 py-1.5">
                        <div className="absolute inset-y-0 left-0 bg-emerald-100/70" style={{ width: `${pct}%` }} />
                        <div className="relative flex justify-between font-mono">
                          <span className="font-bold text-emerald-800">
                            {lvl.price.toLocaleString(intlLocale, { maximumFractionDigits: 2 })}
                          </span>
                          <span className="text-slate-700">
                            {lvl.quantity.toLocaleString(intlLocale)} ({t3("Acum:", "Cum:", "Cum :")} {lvl.cumulative_quantity.toLocaleString(intlLocale)})
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Venda (Asks) */}
              <div className="rounded-xl border border-rose-200 bg-rose-50/30 p-3">
                <p className="mb-2 flex items-center justify-between font-bold text-rose-800">
                  <span>{t3("Venda Acumulada (Asks)", "Cumulative Asks", "Ventes Cumulées")}</span>
                  <Activity className="h-3.5 w-3.5" />
                </p>
                <div className="space-y-1.5">
                  {book.asks.map((lvl) => {
                    const pct = Math.min(100, (lvl.cumulative_quantity / maxBookCum) * 100);
                    return (
                      <div key={lvl.level} className="relative overflow-hidden rounded border border-rose-200 bg-white px-2.5 py-1.5">
                        <div className="absolute inset-y-0 left-0 bg-rose-100/70" style={{ width: `${pct}%` }} />
                        <div className="relative flex justify-between font-mono">
                          <span className="font-bold text-rose-700">
                            {lvl.price.toLocaleString(intlLocale, { maximumFractionDigits: 2 })}
                          </span>
                          <span className="text-slate-700">
                            {lvl.quantity.toLocaleString(intlLocale)} ({t3("Acum:", "Cum:", "Cum :")} {lvl.cumulative_quantity.toLocaleString(intlLocale)})
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          </>
        ) : null}
      </Card>
    </div>
  );
}
