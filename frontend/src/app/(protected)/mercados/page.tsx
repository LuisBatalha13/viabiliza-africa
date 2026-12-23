"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowDownRight,
  ArrowUpRight,
  Building2,
  CandlestickChart,
  CheckCircle2,
  FileSpreadsheet,
  Filter,
  Globe2,
  GraduationCap,
  RefreshCw,
  Search,
  Send,
  Star,
} from "lucide-react";

import { AeoObservatoryPanel } from "@/features/markets/components/aeo-observatory-panel";
import { LiveMarketsTickerBar } from "@/features/markets/components/live-ticker-bar";
import { MarketSessionAndTreemap } from "@/features/markets/components/market-session-and-treemap";
import { NelsonSiegelPanel } from "@/features/markets/components/nelson-siegel-panel";
import { PortfolioMarkowitzPanel } from "@/features/markets/components/portfolio-markowitz-panel";
import { PriceChartPro } from "@/features/markets/components/price-chart-pro";
import { ProprietaryIndicesExplorer } from "@/features/markets/components/proprietary-indices-explorer";
import { ResearchHubPanel } from "@/features/markets/components/research-hub-panel";
import { SovereignCompareAndBodivaCalc } from "@/features/markets/components/sovereign-compare-and-bodiva-calc";
import { WatchlistAlertsPanel } from "@/features/markets/components/watchlist-alerts-panel";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { ipoApi } from "@/lib/api/ipo-api";
import { marketsApi } from "@/lib/api/markets-api";
import { localizeProjectSector } from "@/lib/i18n/project-labels";
import type { IpoMandate } from "@/lib/types/ipo";
import type {
  MarketCompany,
  MarketCompanyDetailResponse,
  MarketPriceAlert,
  MarketsOverviewResponse,
  MarketWatchlistItem,
  SovereignYieldItem,
} from "@/lib/types/markets";

type MarketsTab = "board" | "session" | "indices" | "screener" | "yields" | "portfolio" | "research" | "alerts" | "tearsheet";

const DISPLAY_CURRENCIES = ["AOA", "USD", "ZAR", "EUR", "MZN", "BWP", "ZMW", "NAD", "MUR"] as const;

const SECTORS: Array<{ id: string; pt: string; en: string; fr: string }> = [
  { id: "all", pt: "Todos os Sectores", en: "All Sectors", fr: "Tous les secteurs" },
  { id: "banking", pt: "Banca", en: "Banking", fr: "Banque" },
  { id: "insurance", pt: "Seguros", en: "Insurance", fr: "Assurance" },
  { id: "financial_services", pt: "Serviços Financeiros & Bolsa", en: "Financial Services", fr: "Services financiers & Bourse" },
  { id: "telecom", pt: "Telecomunicações & MoMo", en: "Telecom & Mobile Money", fr: "Télécoms & Mobile Money" },
  { id: "technology", pt: "Tecnologia & Digital", en: "Technology", fr: "Technologie & Numérique" },
  { id: "energy", pt: "Energia & Petroquímica", en: "Energy", fr: "Énergie & Pétrochimie" },
  { id: "mining", pt: "Mineração", en: "Mining", fr: "Mines" },
  { id: "retail", pt: "Retalho & Distribuição", en: "Retail", fr: "Commerce & Distribution" },
  { id: "manufacturing", pt: "Indústria", en: "Manufacturing", fr: "Industrie" },
];

function fmtCompact(val: number | null | undefined, ccy: string, intlLocale: string): string {
  if (val == null || Number.isNaN(val)) return "—";
  const abs = Math.abs(val);
  if (abs >= 1_000_000_000_000) return `${(val / 1_000_000_000_000).toFixed(2)}T ${ccy}`;
  if (abs >= 1_000_000_000) return `${(val / 1_000_000_000).toFixed(2)}B ${ccy}`;
  if (abs >= 1_000_000) return `${(val / 1_000_000).toFixed(1)}M ${ccy}`;
  return `${val.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} ${ccy}`;
}

function freshnessBadge(freshness: string, locale: string) {
  switch (freshness) {
    case "delayed_15m":
      return { label: tri(locale, "Live (15m)", "Live Delayed 15m", "Différé 15m"), variant: "success" as const };
    case "bulletin_official":
      return { label: tri(locale, "BODIVA Boletim Oficial", "BODIVA Official Bulletin", "BODIVA Bulletin Officiel"), variant: "info" as const };
    case "realtime":
      return { label: tri(locale, "Tempo Real", "Real-Time", "Temps Réel"), variant: "success" as const };
    default:
      return { label: tri(locale, "EOD / Curadoria", "EOD / Curated", "EOD / Consolidé"), variant: "default" as const };
  }
}

export default function MercadosPage() {
  const { locale, intlLocale } = useI18n();

  const [overview, setOverview] = useState<MarketsOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [pillar, setPillar] = useState<"capitals" | "aeo">("capitals");
  const [tab, setTab] = useState<MarketsTab>("board");
  const [exchange, setExchange] = useState("ALL");
  const [sector, setSector] = useState("all");
  const [searchQ, setSearchQ] = useState("");
  const [debouncedSearchQ, setDebouncedSearchQ] = useState("");
  const [displayCurrency, setDisplayCurrency] = useState("AOA");
  const [refreshingOverview, setRefreshingOverview] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [uploadingBulletin, setUploadingBulletin] = useState(false);
  const bulletinInputRef = useRef<HTMLInputElement | null>(null);

  // Tearsheet seleccionada
  const [selectedDetail, setSelectedDetail] = useState<MarketCompanyDetailResponse | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  // Screener + Injecção no módulo /ipo
  const [selectedTickers, setSelectedTickers] = useState<string[]>(["BAIAAAAA", "BFAAAAAA", "SBK.JO"]);
  const [showApplyModal, setShowApplyModal] = useState(false);
  const [mandates, setMandates] = useState<IpoMandate[]>([]);
  const [targetMandateId, setTargetMandateId] = useState("");
  const [targetSovereignCode, setTargetSovereignCode] = useState("AO-OTNR-5Y");
  const [applyBeta, setApplyBeta] = useState(true);
  const [applyingToIpo, setApplyingToIpo] = useState(false);

  // Sprint 3: Watchlist & Alertas Pós-Fecho
  const [watchlist, setWatchlist] = useState<MarketWatchlistItem[]>([]);
  const [alerts, setAlerts] = useState<MarketPriceAlert[]>([]);
  const [alertQuotaLimit, setAlertQuotaLimit] = useState(25);
  const [alertsMigrationReq, setAlertsMigrationReq] = useState(false);
  const [showWatchlistOnly, setShowWatchlistOnly] = useState(false);

  const loadWatchlistAndAlerts = useCallback(async () => {
    try {
      const [wRes, aRes] = await Promise.all([
        marketsApi.getWatchlist(),
        marketsApi.listAlerts(),
      ]);
      setWatchlist(wRes.items ?? []);
      setAlerts(aRes.items ?? []);
      setAlertQuotaLimit(aRes.quota_limit ?? 25);
      setAlertsMigrationReq(Boolean(wRes.migration_required || aRes.migration_required));
    } catch {
      // Silent fallback if Sprint 3 068 SQL isn't active yet
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedSearchQ(searchQ), 300);
    return () => window.clearTimeout(timer);
  }, [searchQ]);

  const loadOverview = useCallback(async () => {
    setRefreshingOverview(true);
    try {
      const res = await marketsApi.getOverview({
        exchange,
        sector,
        q: debouncedSearchQ.trim() || undefined,
        currency: displayCurrency,
      });
      setOverview(res);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao carregar ViabilizA+ Markets", "Error loading ViabilizA+ Markets", "Erreur lors du chargement de ViabilizA+ Markets"),
      );
    } finally {
      setLoading(false);
      setRefreshingOverview(false);
    }
  }, [exchange, sector, debouncedSearchQ, displayCurrency, locale]);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  useEffect(() => {
    void loadWatchlistAndAlerts();
  }, [loadWatchlistAndAlerts]);

  const activeTearsheetTicker = selectedDetail?.company?.ticker;
  useEffect(() => {
    if (!activeTearsheetTicker || tab !== "tearsheet") return;
    let active = true;
    marketsApi
      .getCompanyDetail(activeTearsheetTicker, displayCurrency)
      .then((det) => {
        if (active) setSelectedDetail(det);
      })
      .catch(() => {
        // ignore currency refresh error on detail
      });
    return () => {
      active = false;
    };
  }, [displayCurrency, activeTearsheetTicker, tab]);

  const watchedTickers = useMemo(
    () => new Set(watchlist.map((w) => w.ticker.toUpperCase())),
    [watchlist],
  );

  async function toggleWatchlistStar(tk: string) {
    const up = tk.toUpperCase();
    try {
      if (watchedTickers.has(up)) {
        await marketsApi.removeFromWatchlist(up);
      } else {
        await marketsApi.addToWatchlist(up);
      }
      await loadWatchlistAndAlerts();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao actualizar Watchlist", "Error updating Watchlist", "Erreur lors de la mise à jour de la Watchlist"),
      );
    }
  }

  async function handleOpenCompany(ticker: string) {
    setLoadingDetail(true);
    setTab("tearsheet");
    try {
      const det = await marketsApi.getCompanyDetail(ticker, displayCurrency);
      setSelectedDetail(det);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao carregar ficha da cotada", "Error loading company tearsheet", "Erreur lors du chargement de la fiche valeur"),
      );
    } finally {
      setLoadingDetail(false);
    }
  }

  async function handleSyncLive() {
    setSyncing(true);
    try {
      const res = await marketsApi.syncLiveQuotes();
      toast.success(
        res.message || tri(locale, `${res.synced_count} cotações actualizadas`, `${res.synced_count} quotes updated`, `${res.synced_count} cotations actualisées`),
      );
      await loadOverview();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao sincronizar feed ao vivo", "Error syncing live feed", "Erreur lors de la synchronisation du flux"),
      );
    } finally {
      setSyncing(false);
    }
  }

  async function handleBulletinUpload(file: File | undefined) {
    if (!file) return;
    setUploadingBulletin(true);
    try {
      const res = await marketsApi.importBodivaBulletin(file);
      toast.success(
        tri(
          locale,
          `Boletim BODIVA importado (${res.updated_count} títulos actualizados: ${res.updated_tickers.join(", ") || "nenhum"})`,
          `BODIVA bulletin imported (${res.updated_count} securities updated: ${res.updated_tickers.join(", ") || "none"})`,
          `Bulletin BODIVA importé (${res.updated_count} titres mis à jour : ${res.updated_tickers.join(", ") || "aucun"})`,
        ),
      );
      await loadOverview();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Falha ao importar boletim BODIVA", "Failed to import BODIVA bulletin", "Échec de l'importation du bulletin BODIVA"),
      );
    } finally {
      setUploadingBulletin(false);
      if (bulletinInputRef.current) bulletinInputRef.current.value = "";
    }
  }

  function toggleTicker(tk: string) {
    setSelectedTickers((prev) => {
      const safe = Array.isArray(prev) ? prev : [];
      return safe.includes(tk) ? safe.filter((x) => x !== tk) : [...safe, tk];
    });
  }

  async function openIpoApplyModal() {
    if (selectedTickers.length === 0) {
      toast.error(
        tri(
          locale,
          "Seleccione pelo menos 1 empresa cotada para exportar comparáveis.",
          "Select at least 1 listed company to export comparables.",
          "Sélectionnez au moins 1 société cotée pour exporter les comparables.",
        ),
      );
      return;
    }
    try {
      const res = await ipoApi.listMandates();
      if (!res.has_access || res.items.length === 0) {
        toast.info(
          res.has_access
            ? tri(locale, "Crie primeiro um mandato em IPO & Valuation para importar estes comparáveis.", "Create an IPO & Valuation mandate first to import these comparables.", "Créez d'abord un mandat dans IPO & Valorisation pour importer ces comparables.")
            : tri(locale, "A injecção automática em mandatos requer o módulo IPO Advisory / Enterprise.", "Automatic injection into mandates requires the IPO Advisory / Enterprise module.", "L'injection automatique dans les mandats requiert le module IPO Advisory / Enterprise."),
        );
        return;
      }
      setMandates(res.items);
      setTargetMandateId(res.items[0].id);
      setShowApplyModal(true);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao carregar mandatos IPO", "Error loading IPO mandates", "Erreur lors du chargement des mandats IPO"),
      );
    }
  }

  async function handleApplyToIpo() {
    if (!targetMandateId || selectedTickers.length === 0) return;
    setApplyingToIpo(true);
    try {
      const res = await marketsApi.applyPeersToIpoMandate(targetMandateId, {
        tickers: selectedTickers,
        sovereign_instrument_code: targetSovereignCode || undefined,
        apply_sector_beta: applyBeta,
      });
      toast.success(
        tri(
          locale,
          `${res.imported_peers_count} comparáveis reais + Rf (${res.applied_risk_free_pct ?? "—"}%) injectados no mandato ${res.mandate.company_name}`,
          `${res.imported_peers_count} real peers + Rf (${res.applied_risk_free_pct ?? "—"}%) injected into mandate ${res.mandate.company_name}`,
          `${res.imported_peers_count} pairs réels + Rf (${res.applied_risk_free_pct ?? "—"}%) injectés dans le mandat ${res.mandate.company_name}`,
        ),
      );
      setShowApplyModal(false);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao enviar pares para IPO", "Error sending peers to IPO", "Erreur lors de l'envoi des pairs vers IPO"),
      );
    } finally {
      setApplyingToIpo(false);
    }
  }

  const selectedCompanies = useMemo(() => {
    const companies = Array.isArray(overview?.companies) ? overview.companies : [];
    const map = new Map(companies.map((c) => [c.ticker, c]));
    return (Array.isArray(selectedTickers) ? selectedTickers : [])
      .map((t) => map.get(t))
      .filter((c): c is MarketCompany => Boolean(c));
  }, [overview?.companies, selectedTickers]);

  const screenerMedians = useMemo(() => {
    const cleanMed = (arr: Array<number | null | undefined>) => {
      const safeArr = Array.isArray(arr) ? arr : [];
      const valid = safeArr.filter((v): v is number => typeof v === "number" && v > 0).sort((a, b) => a - b);
      if (!valid.length) return 0;
      const mid = Math.floor(valid.length / 2);
      return valid.length % 2 !== 0 ? valid[mid] : (valid[mid - 1] + valid[mid]) / 2;
    };
    return {
      evEbitda: cleanMed(selectedCompanies.map((c) => c.ev_ebitda)),
      pe: cleanMed(selectedCompanies.map((c) => c.pe_ratio)),
      pbv: cleanMed(selectedCompanies.map((c) => c.pbv_ratio)),
      divYield: cleanMed(selectedCompanies.map((c) => c.dividend_yield_pct)),
      beta: cleanMed(selectedCompanies.map((c) => c.beta)),
    };
  }, [selectedCompanies]);

  if (loading) return <PageLoader />;

  const summary = overview?.summary;

  return (
    <div className="space-y-5">
      {/* Barra Flutuante Contínua de Cotações, Índices, Soberanos & FX */}
      <LiveMarketsTickerBar
        variant="terminal"
        companies={overview?.companies ?? []}
        indices={overview?.indices ?? []}
        yields={overview?.sovereign_yields ?? []}
        fxRates={overview?.fx_snapshot?.rates}
        displayCurrency={overview?.display_currency || displayCurrency}
        macroItems={
          summary
            ? [
                { label: tri(locale, "OT-NR 5A", "OT-NR 5Y", "OT-NR 5A"), value: `${summary.angola_otnr_5y_pct.toFixed(2)}%` },
                { label: "OT-ME USD", value: `${summary.angola_otme_usd_pct.toFixed(2)}%` },
                { label: tri(locale, "Med. EV/EBITDA", "Med. EV/EBITDA", "Méd. EV/EBITDA"), value: `${summary.median_ev_ebitda.toFixed(2)}x` },
                { label: tri(locale, "Med. Div. Yield", "Med. Div. Yield", "Méd. Dividende"), value: `${summary.median_dividend_yield_pct.toFixed(1)}%` },
              ]
            : []
        }
        onSelectTicker={(tk) => void handleOpenCompany(tk)}
      />

      {/* Terminal Header */}
      <div className="rounded-2xl border border-slate-200 bg-gradient-to-br from-[#07163E] via-[#0B2265] to-[#132F7A] p-5 text-white shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <CandlestickChart className="h-5 w-5 text-amber-400" />
              <h1 className="text-xl font-bold tracking-tight">ViabilizA+ Markets</h1>
              <Badge variant="warning">Angola BODIVA + SADC</Badge>
              <span className="rounded-full bg-emerald-400/20 px-2.5 py-0.5 text-[10px] font-semibold text-emerald-200">
                {tri(locale, "EOD · Delayed 15m · Boletins Oficiais", "EOD · Delayed 15m · Official Bulletins", "EOD · Différé 15m · Bulletins Officiels")}
              </span>
            </div>
            <p className="max-w-2xl text-xs text-slate-200">
              {tri(
                locale,
                "Terminal institucional de cotações, múltiplos comparáveis (EV/EBITDA, P/E, P/BV) e curvas de dívida soberana para BODIVA (Angola), JSE, BVM, BSE, LuSE, NSX, SEM e bolsas pan-africanas.",
                "Institutional equities, comparable valuation multiples (EV/EBITDA, P/E, P/BV), and sovereign yield curves across BODIVA, JSE, BVM, BSE, LuSE, NSX, SEM, NGX, CSE, and BVC.",
                "Terminal institutionnel de cotations, multiples comparables (EV/EBITDA, P/E, P/BV) et courbes souveraines pour BODIVA (Angola), JSE, BVM, BSE, LuSE, NSX, SEM et bourses panafricaines.",
              )}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1.5 rounded-lg bg-white/10 px-2.5 py-1.5 text-xs">
              <span className="text-slate-300">{tri(locale, "Moeda:", "Currency:", "Devise :")}</span>
              <select
                value={displayCurrency}
                onChange={(e) => setDisplayCurrency(e.target.value)}
                className="bg-transparent font-bold text-amber-300 focus:outline-none"
              >
                {DISPLAY_CURRENCIES.map((c) => (
                  <option key={c} value={c} className="text-slate-900">
                    {c}
                  </option>
                ))}
              </select>
            </div>

            <Button
              size="sm"
              variant="secondary"
              className="bg-white text-[#0B2265] hover:bg-slate-100"
              loading={syncing}
              onClick={() => void handleSyncLive()}
            >
              <RefreshCw className="h-3.5 w-3.5" /> {tri(locale, "Sincronizar Cotações", "Sync 15m Feed", "Synchro Cotations")}
            </Button>

            <input
              ref={bulletinInputRef}
              type="file"
              accept=".csv,.xlsx,.xlsm"
              className="hidden"
              onChange={(e) => void handleBulletinUpload(e.target.files?.[0])}
            />
            <Button
              size="sm"
              variant="secondary"
              className="bg-amber-400 text-slate-950 hover:bg-amber-300"
              loading={uploadingBulletin}
              onClick={() => bulletinInputRef.current?.click()}
            >
              <FileSpreadsheet className="h-3.5 w-3.5" /> {tri(locale, "Importar Boletim BODIVA", "Import BODIVA CSV/XLSX", "Importer Bulletin BODIVA")}
            </Button>
            <Link
              href="/academia?chapter=cap2_capm"
              className="inline-flex items-center gap-1.5 rounded-lg border border-white/25 bg-white/10 px-2.5 py-1.5 text-xs font-semibold text-white transition hover:bg-white/20"
            >
              <GraduationCap className="h-3.5 w-3.5 text-amber-300" />
              <span>{tri(locale, "Manual CAPM", "CAPM Manual", "Manuel MEDAF")}</span>
            </Link>
          </div>
        </div>

        {/* Summary KPI Strip */}
        {summary ? (
          <div className="mt-4 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
            <div className="rounded-xl bg-white/10 p-3">
              <p className="text-[10px] font-semibold uppercase text-slate-300">{tri(locale, "Capitalização Filtrada", "Filtered Market Cap", "Capitalisation Filtrée")}</p>
              <p className="mt-0.5 text-base font-bold tabular-nums text-white">
                {fmtCompact(summary.total_market_cap_display, overview?.display_currency || displayCurrency, intlLocale)}
              </p>
              <p className="text-[10px] text-slate-300">
                {summary.total_companies} {tri(locale, "cotadas visíveis", "listed equities", "sociétés cotées")}
                {refreshingOverview ? " · ..." : ""}
              </p>
            </div>
            <div className="rounded-xl bg-white/10 p-3">
              <p className="text-[10px] font-semibold uppercase text-slate-300">{tri(locale, "Mediana EV / EBITDA", "Median EV / EBITDA", "Médiane EV / EBITDA")}</p>
              <p className="mt-0.5 text-base font-bold tabular-nums text-amber-300">
                {summary.median_ev_ebitda.toFixed(2)}x
              </p>
              <p className="text-[10px] text-slate-300">P/E {summary.median_pe.toFixed(1)}x · P/BV {summary.median_pbv.toFixed(2)}x</p>
            </div>
            <div className="rounded-xl bg-white/10 p-3">
              <p className="text-[10px] font-semibold uppercase text-slate-300">{tri(locale, "Dividend Yield Mediano", "Median Dividend Yield", "Rendement Dividende Médian")}</p>
              <p className="mt-0.5 text-base font-bold tabular-nums text-emerald-300">
                {summary.median_dividend_yield_pct.toFixed(1)}%
              </p>
              <p className="text-[10px] text-slate-300">{tri(locale, "Retorno anual em dividendos", "Annual dividend yield", "Rendement annuel en dividendes")}</p>
            </div>
            <div className="rounded-xl bg-white/10 p-3">
              <p className="text-[10px] font-semibold uppercase text-slate-300">
                {tri(locale, "Angola OT-NR 5A (Rf AOA)", "Angola OT-NR 5Y (Rf AOA)", "Angola OT-NR 5A (Rf AOA)")}
              </p>
              <p className="mt-0.5 text-base font-bold tabular-nums text-white">
                {summary.angola_otnr_5y_pct.toFixed(2)}%
              </p>
              <p className="text-[10px] text-slate-300">
                {tri(locale, "OT-ME USD 5A:", "OT-ME USD 5Y:", "OT-ME USD 5A :")} {summary.angola_otme_usd_pct.toFixed(2)}%
              </p>
            </div>
            <div className="rounded-xl bg-white/10 p-3">
              <p className="text-[10px] font-semibold uppercase text-slate-300">{tri(locale, "Câmbio Pivot (USD)", "Pivot FX Rate (USD)", "Taux de Change Pivot (USD)")}</p>
              <p className="mt-0.5 text-base font-bold tabular-nums text-white">
                1 USD = {(overview?.fx_snapshot?.rates?.[displayCurrency] ?? 1).toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {displayCurrency}
              </p>
              <p className="text-[10px] text-slate-300">{tri(locale, "Motor dinâmico fx_rates", "Dynamic fx_rates engine", "Moteur dynamique fx_rates")}</p>
            </div>
          </div>
        ) : null}
      </div>

      {overview && !overview.has_full_access ? (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-300 bg-amber-50/90 px-4 py-3 text-xs text-amber-950 shadow-sm">
          <div>
            <p className="font-bold">
              {tri(
                locale,
                "Modo Pré-Visualização (Plano Gratuito) — Terminal Completo Requer Passe ou Subscrição Markets",
                "Preview Mode (Free Plan) — Full Terminal Requires Markets Pass or Subscription",
                "Mode Aperçu (Plan Gratuit) — Le Terminal Complet Nécessite un Pass ou Abonnement Markets",
              )}
            </p>
            <p className="mt-0.5 text-[11px] text-amber-800">
              {tri(
                locale,
                "Active o Passe 24h (5.000 Kz) ou Investidor Mensal (35.000 Kz) para desbloquear Watchlist, Alertas, Simulador AEO e Exportação Soberana PDF.",
                "Activate a 24h Pass or Monthly Investor plan to unlock Watchlist, Alerts, AEO Simulator, and Sovereign PDF Export.",
                "Activez un Pass 24h ou un abonnement Investisseur Mensuel pour débloquer la Liste de Suivi, les Alertes, le Simulateur AEO et l'Export PDF.",
              )}
            </p>
          </div>
          <Link
            href="/planos?tab=markets"
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-[#0B2265] px-3.5 py-2 text-xs font-bold text-white transition hover:bg-[#102E7A]"
          >
            {tri(locale, "Desbloquear Markets", "Unlock Markets", "Débloquer Markets")}
          </Link>
        </div>
      ) : null}

      {/* Top-level 2-Pillar Switcher */}
      <div className="grid gap-3 sm:grid-cols-2">
        <button
          type="button"
          onClick={() => setPillar("capitals")}
          className={`flex items-center justify-between rounded-2xl border p-4 text-left transition ${
            pillar === "capitals"
              ? "border-[#0B2265] bg-[#0B2265] text-white shadow-sm"
              : "border-slate-200 bg-white text-slate-800 hover:bg-slate-50"
          }`}
        >
          <div>
            <p className={`text-[10px] font-bold uppercase tracking-wider ${pillar === "capitals" ? "text-amber-300" : "text-amber-700"}`}>
              {tri(locale, "Pilar 1 · Mercados de Capitais", "Pillar 1 · Capital Markets", "Pilier 1 · Marchés de Capitaux")}
            </p>
            <p className="mt-0.5 text-sm font-bold">
              {tri(locale, "Acções BODIVA + SADC, Comps & Renda Fixa Soberana", "BODIVA + SADC Equities, Comps & Sovereign Debt", "Actions BODIVA + SADC, Comps & Dette Souveraine")}
            </p>
          </div>
          <CandlestickChart className={`h-6 w-6 shrink-0 ${pillar === "capitals" ? "text-amber-300" : "text-[#0B2265]"}`} />
        </button>

        <button
          type="button"
          onClick={() => setPillar("aeo")}
          className={`flex items-center justify-between rounded-2xl border p-4 text-left transition ${
            pillar === "aeo"
              ? "border-[#0B2265] bg-[#0B2265] text-white shadow-sm"
              : "border-slate-200 bg-white text-slate-800 hover:bg-slate-50"
          }`}
        >
          <div>
            <p className={`text-[10px] font-bold uppercase tracking-wider ${pillar === "aeo" ? "text-amber-300" : "text-amber-700"}`}>
              {tri(locale, "Pilar 2 · Observatório Económico (AEO)", "Pillar 2 · Economic Observatory (AEO)", "Pilier 2 · Observatoire Économique (AEO)")}
            </p>
            <p className="mt-0.5 text-sm font-bold">
              {tri(locale, "Policy Intelligence Engine (10 Índices), Simulador & Cenários", "Policy Intelligence Engine (10 Indices), Simulator & Scenarios", "Policy Intelligence Engine (10 Indices), Simulateur & Scénarios")}
            </p>
          </div>
          <Globe2 className={`h-6 w-6 shrink-0 ${pillar === "aeo" ? "text-amber-300" : "text-[#0B2265]"}`} />
        </button>
      </div>

      {pillar === "aeo" ? (
        <AeoObservatoryPanel />
      ) : (
        <>
          {/* Exchange Filter Bar + Search + Sector */}
      <Card variant="panel" className="p-3.5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() => setExchange("ALL")}
              className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                exchange === "ALL" ? "bg-[#0B2265] text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              {tri(locale, "Todas", "All", "Toutes")} ({overview?.summary.universe_total ?? 0})
            </button>
            {(overview?.exchanges ?? []).map((ex) => (
              <button
                key={ex.code}
                type="button"
                onClick={() => setExchange(ex.code)}
                className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                  exchange === ex.code
                    ? "bg-[#0B2265] text-white"
                    : ex.code === "BODIVA"
                      ? "border border-amber-300 bg-amber-50 text-amber-900 hover:bg-amber-100"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {ex.code} ({ex.listed_count})
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
                placeholder={tri(locale, "Pesquisar ticker, ISIN ou empresa...", "Search ticker, ISIN or company...", "Rechercher ticker, ISIN ou société...")}
                className="h-9 w-56 rounded-lg border border-slate-300 bg-white pl-8 pr-3 text-xs text-slate-800"
              />
            </div>
            <div className="flex items-center gap-1.5">
              <Filter className="h-3.5 w-3.5 text-slate-500" />
              <select
                value={sector}
                onChange={(e) => setSector(e.target.value)}
                className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
              >
                {SECTORS.map((s) => (
                  <option key={s.id} value={s.id}>
                    {tri(locale, s.pt, s.en, s.fr)}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>
      </Card>

      {/* Sub-navigation Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-2">
        <div className="flex flex-wrap gap-2">
          {(
            [
              ["board", tri(locale, "Painel Angola + SADC", "Angola + SADC Market Board", "Tableau Angola + SADC")],
              ["session", tri(locale, "Resumo Sessão, Treemap & Livro", "Session, Treemap & Order Book", "Session, Treemap & Carnet")],
              ["indices", tri(locale, "Índices iViabilizA+ & Liquidez HHI", "iViabilizA+ Indices & HHI Liquidity", "Indices iViabilizA+ & Liquidité HHI")],
              ["screener", tri(locale, "Screener de Comparáveis (Comps)", "Comparable Multiples Screener", "Screener de Comparables (Comps)")],
              ["yields", tri(locale, "Renda Fixa Soberana & Custos BODIVA", "Sovereign Debt & BODIVA Costs", "Dette Souveraine & Frais BODIVA")],
              ["portfolio", tri(locale, "Carteira & Markowitz (IAC)", "Portfolio & Markowitz (IAC)", "Portefeuille & Markowitz")],
              ["research", tri(locale, "Centro de Research & Notas", "Research Hub & Notes", "Recherche & Notes")],
              ["alerts", tri(locale, `Minha Lista (${watchlist.length}) & Alertas (${alerts.length})`, `Watchlist (${watchlist.length}) & Alerts (${alerts.length})`, `Ma Liste (${watchlist.length}) & Alertes (${alerts.length})`)],
              ["tearsheet", tri(locale, "Ficha da Cotada (Tearsheet 360°)", "Company Tearsheet 360°", "Fiche Valeur (Tearsheet 360°)")],
            ] as const
          ).map(([k, label]) => (
            <button
              key={k}
              type="button"
              onClick={() => setTab(k)}
              className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                tab === k ? "bg-[#0B2265] text-white shadow-sm" : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              {label}
            </button>
          ))}
          <Link
            href="/bolsa/morning-call"
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#C6A43F]/60 bg-[#07162c] px-3.5 py-2 text-xs font-semibold text-[#F4E3A1] transition-colors hover:bg-[#0B2265]"
          >
            <span className="h-2 w-2 rounded-full bg-rose-500" />
            Morning Call 08:00 WAT
          </Link>
        </div>

        <Button
          size="sm"
          className="bg-amber-400 font-semibold text-slate-950 hover:bg-amber-300"
          onClick={() => void openIpoApplyModal()}
        >
          <Send className="h-3.5 w-3.5" />
          {tri(
            locale,
            `Enviar ${selectedTickers.length} Pares para Mandato /ipo`,
            `Send ${selectedTickers.length} Peers to /ipo`,
            `Envoyer ${selectedTickers.length} Pairs vers /ipo`,
          )}
        </Button>
      </div>

      {/* TAB 1: MARKET BOARD */}
      {tab === "board" ? (
        <Card variant="panel">
          <CardHeader
            title={tri(locale, "Monitor de Acções Cotadas (Angola + SADC)", "Listed Equities Monitor (Angola + SADC)", "Moniteur d'Actions Cotées (Angola + SADC)")}
            description={tri(
              locale,
              `Valores convertidos em ${displayCurrency} · Clique numa linha para abrir o Tearsheet completo, na ★ para seguir na Watchlist ou na caixa para comparar múltiplos.`,
              `Values converted to ${displayCurrency} · Click a row for Tearsheet, ★ to star to Watchlist, or checkboxes to compare multiples.`,
              `Valeurs converties en ${displayCurrency} · Cliquez sur une ligne pour la fiche, ★ pour la liste de suivi ou cochez pour comparer.`,
            )}
            action={
              <button
                type="button"
                onClick={() => setShowWatchlistOnly((v) => !v)}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
                  showWatchlistOnly
                    ? "border-amber-400 bg-amber-100 text-amber-950"
                    : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                <Star className={`h-3.5 w-3.5 ${showWatchlistOnly ? "fill-amber-500 text-amber-600" : "text-amber-500"}`} />
                {tri(locale, `Minha Lista (${watchlist.length})`, `Watchlist (${watchlist.length})`, `Ma Liste (${watchlist.length})`)}
              </button>
            }
          />
          <div className="overflow-x-auto">
            <table className="w-full min-w-[940px] border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                  <th className="p-2.5 text-center">★</th>
                  <th className="p-2.5 text-center">Comp</th>
                  <th className="p-2.5 text-left">{tri(locale, "Ticker / Empresa", "Ticker / Company", "Ticker / Société")}</th>
                  <th className="p-2.5 text-left">{tri(locale, "Bolsa", "Exchange", "Bourse")}</th>
                  <th className="p-2.5 text-right">{tri(locale, "Preço", "Price", "Cours")} ({displayCurrency})</th>
                  <th className="p-2.5 text-right">{tri(locale, "Var. %", "Chg %", "Var. %")}</th>
                  <th className="p-2.5 text-right">{tri(locale, "Market Cap", "Market Cap", "Cap. Boursière")}</th>
                  <th className="p-2.5 text-right">EV/EBITDA</th>
                  <th className="p-2.5 text-right">P/E</th>
                  <th className="p-2.5 text-right">P/BV</th>
                  <th className="p-2.5 text-right">Div. Yield</th>
                  <th className="p-2.5 text-left">Feed</th>
                </tr>
              </thead>
              <tbody>
                {(overview?.companies ?? [])
                  .filter((c) => !showWatchlistOnly || watchedTickers.has(c.ticker.toUpperCase()))
                  .map((c) => {
                  const fBadge = freshnessBadge(c.data_freshness, locale);
                  const isPos = c.change_pct >= 0;
                  const checked = selectedTickers.includes(c.ticker);
                  const isStarred = watchedTickers.has(c.ticker.toUpperCase());
                  return (
                    <tr
                      key={c.ticker}
                      className="border-b border-slate-100 transition hover:bg-slate-50"
                    >
                      <td className="p-2.5 text-center">
                        <button
                          type="button"
                          onClick={() => void toggleWatchlistStar(c.ticker)}
                          className="rounded p-1 hover:bg-amber-50"
                          title={tri(locale, "Seguir na Watchlist", "Toggle Watchlist", "Ajouter/retirer de Ma Liste")}
                        >
                          <Star className={`h-4 w-4 ${isStarred ? "fill-amber-400 text-amber-500" : "text-slate-300"}`} />
                        </button>
                      </td>
                      <td className="p-2.5 text-center">
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleTicker(c.ticker)}
                          className="h-4 w-4 rounded border-slate-300"
                        />
                      </td>
                      <td className="p-2.5">
                        <button
                          type="button"
                          onClick={() => void handleOpenCompany(c.ticker)}
                          className="text-left hover:underline"
                        >
                          <p className="font-bold text-[#0B2265]">{c.ticker}</p>
                          <p className="text-[11px] text-slate-600">{c.company_name}</p>
                        </button>
                      </td>
                      <td className="p-2.5">
                        <Badge variant={c.exchange_code === "BODIVA" ? "warning" : "default"}>
                          {c.exchange_code}
                        </Badge>
                      </td>
                      <td className="p-2.5 text-right font-semibold tabular-nums text-slate-900">
                        {c.price_display.toLocaleString(intlLocale, { maximumFractionDigits: 2 })}
                        <span className="block text-[10px] font-normal text-slate-400">
                          {c.latest_price.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {c.currency}
                        </span>
                      </td>
                      <td
                        className={`p-2.5 text-right font-semibold tabular-nums ${
                          isPos ? "text-emerald-700" : "text-rose-600"
                        }`}
                      >
                        <span className="inline-flex items-center gap-0.5">
                          {isPos ? <ArrowUpRight className="h-3.5 w-3.5" /> : <ArrowDownRight className="h-3.5 w-3.5" />}
                          {c.change_pct >= 0 ? "+" : ""}
                          {c.change_pct.toFixed(2)}%
                        </span>
                      </td>
                      <td className="p-2.5 text-right tabular-nums text-slate-800">
                        {fmtCompact(c.market_cap_display, displayCurrency, intlLocale)}
                      </td>
                      <td className="p-2.5 text-right font-semibold tabular-nums text-slate-800">
                        {c.ev_ebitda ? `${c.ev_ebitda.toFixed(2)}x` : "—"}
                      </td>
                      <td className="p-2.5 text-right tabular-nums text-slate-800">
                        {c.pe_ratio ? `${c.pe_ratio.toFixed(2)}x` : "—"}
                      </td>
                      <td className="p-2.5 text-right tabular-nums text-slate-800">
                        {c.pbv_ratio ? `${c.pbv_ratio.toFixed(2)}x` : "—"}
                      </td>
                      <td className="p-2.5 text-right tabular-nums text-emerald-700">
                        {c.dividend_yield_pct ? `${c.dividend_yield_pct.toFixed(1)}%` : "—"}
                      </td>
                      <td className="p-2.5">
                        <Badge variant={fBadge.variant}>{fBadge.label}</Badge>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      ) : null}

      {/* TAB 1B: ÍNDICES PROPRIETÁRIOS & LIQUIDEZ / CONCENTRAÇÃO HHI */}
      {tab === "indices" ? (
        <div className="space-y-4">
          {overview?.indices && overview.indices.length > 0 ? (
            <ProprietaryIndicesExplorer indices={overview.indices} />
          ) : null}

          <Card variant="panel">
            <CardHeader
              eyebrow={tri(locale, "Microestrutura & Concentração por Bolsa", "Market Microstructure & Exchange Concentration", "Microstructure & Concentration Boursière")}
              title={tri(locale, "Índice de Concentração HHI & Liquidez Diária por Praça", "HHI Concentration Index & Daily Turnover by Exchange", "Indice de Concentration HHI & Liquidité Quotidienne")}
              description={tri(
                locale,
                "HHI > 2.500 indica elevada concentração no maior emitente; HHI < 1.500 indica praça diversificada.",
                "HHI > 2,500 indicates high single-issuer concentration; HHI < 1,500 signals diversification.",
                "HHI > 2 500 indique une forte concentration ; HHI < 1 500 une place diversifiée.",
              )}
            />
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                    <th className="p-2.5 text-left">{tri(locale, "Bolsa", "Exchange", "Bourse")}</th>
                    <th className="p-2.5 text-right">{tri(locale, "Cotadas", "Listed", "Cotées")}</th>
                    <th className="p-2.5 text-right">{tri(locale, "Market Cap Total", "Total MCap", "Cap. Totale")}</th>
                    <th className="p-2.5 text-right">{tri(locale, "Volume Diário", "Daily Turnover", "Volume Jour")}</th>
                    <th className="p-2.5 text-right">HHI</th>
                    <th className="p-2.5 text-left">{tri(locale, "Maior Emitente", "Top Issuer", "1er Émetteur")}</th>
                    <th className="p-2.5 text-left">{tri(locale, "Concentração", "Regime", "Concentration")}</th>
                  </tr>
                </thead>
                <tbody>
                  {(overview?.exchanges ?? []).map((ex) => (
                    <tr key={ex.code} className="border-b border-slate-100">
                      <td className="p-2.5 font-bold text-[#0B2265]">{ex.name}</td>
                      <td className="p-2.5 text-right font-mono">{ex.listed_count}</td>
                      <td className="p-2.5 text-right font-mono">{fmtCompact(ex.total_market_cap_display, displayCurrency, intlLocale)}</td>
                      <td className="p-2.5 text-right font-mono">{fmtCompact(ex.daily_turnover_display, displayCurrency, intlLocale)}</td>
                      <td className="p-2.5 text-right font-mono font-bold">{(ex.hhi ?? 0).toLocaleString(intlLocale)}</td>
                      <td className="p-2.5 font-mono">{ex.top1_ticker ?? "—"} ({ex.top1_weight_pct?.toFixed(1) ?? "0"}%)</td>
                      <td className="p-2.5">
                        <Badge
                          variant={
                            ex.hhi_status === "highly_concentrated"
                              ? "warning"
                              : ex.hhi_status === "moderately_concentrated"
                                ? "info"
                                : "success"
                          }
                        >
                          {ex.hhi_status === "highly_concentrated"
                            ? tri(locale, "Elevada", "High", "Élevée")
                            : ex.hhi_status === "moderately_concentrated"
                              ? tri(locale, "Moderada", "Moderate", "Modérée")
                              : tri(locale, "Diversificada", "Diversified", "Diversifiée")}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      ) : null}

      {/* TAB 2: SCREENER DE COMPARÁVEIS */}
      {tab === "screener" ? (
        <div className="space-y-4">
          <Card variant="panel">
            <CardHeader
              eyebrow={tri(locale, "Finanças Corporativas & Comparáveis", "Corporate Finance & Investment Banking Comps", "Finance d'Entreprise & Comparables")}
              title={tri(
                locale,
                `Grupo de Pares Comparáveis Seleccionados (${selectedCompanies.length} empresas)`,
                `Selected Comparable Peer Group (${selectedCompanies.length} companies)`,
                `Groupe de Pairs Comparables Sélectionnés (${selectedCompanies.length} sociétés)`,
              )}
              description={tri(
                locale,
                "As medianas abaixo são calculadas em tempo real a partir das cotadas seleccionadas na tabela e podem ser enviadas directamente para qualquer mandato no módulo /ipo.",
                "Medians below are computed in real time from the selected listed companies and can be exported directly into any /ipo mandate.",
                "Les médianes ci-dessous sont calculées en temps réel à partir des sociétés sélectionnées et peuvent être envoyées vers n'importe quel mandat /ipo.",
              )}
            />

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Mediana EV / EBITDA", "Median EV / EBITDA", "Médiane EV / EBITDA")}</p>
                <p className="mt-1 text-lg font-bold text-[#0B2265] tabular-nums">{screenerMedians.evEbitda.toFixed(2)}x</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Mediana P / E", "Median P / E", "Médiane P / E")}</p>
                <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">{screenerMedians.pe.toFixed(2)}x</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Mediana P / BV", "Median P / BV", "Médiane P / BV")}</p>
                <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">{screenerMedians.pbv.toFixed(2)}x</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-semibold uppercase text-slate-500">{tri(locale, "Beta Médio Sectorial", "Sector Average Beta", "Bêta Moyen Sectoriel")}</p>
                <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">{screenerMedians.beta.toFixed(2)}</p>
              </div>
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3">
                <p className="text-[11px] font-semibold uppercase text-emerald-800">{tri(locale, "Div. Yield Mediano", "Median Div. Yield", "Rend. Dividende Médian")}</p>
                <p className="mt-1 text-lg font-bold text-emerald-900 tabular-nums">{screenerMedians.divYield.toFixed(1)}%</p>
              </div>
            </div>

            <div className="mt-4 overflow-x-auto">
              <table className="w-full min-w-[780px] border-collapse text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                    <th className="p-2 text-left">Ticker</th>
                    <th className="p-2 text-left">{tri(locale, "Empresa", "Company", "Société")}</th>
                    <th className="p-2 text-left">{tri(locale, "Bolsa", "Exchange", "Bourse")}</th>
                    <th className="p-2 text-right">EV/EBITDA</th>
                    <th className="p-2 text-right">{tri(locale, "EV/Receita", "EV/Revenue", "EV/Revenus")}</th>
                    <th className="p-2 text-right">P/E</th>
                    <th className="p-2 text-right">P/BV</th>
                    <th className="p-2 text-right">ROE %</th>
                    <th className="p-2 text-right">{tri(locale, "Margem EBITDA", "EBITDA Margin", "Marge EBITDA")}</th>
                    <th className="p-2 text-right">{tri(locale, "Beta", "Beta", "Bêta")}</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedCompanies.map((c) => (
                    <tr key={c.ticker} className="border-b border-slate-100">
                      <td className="p-2 font-bold text-[#0B2265]">{c.ticker}</td>
                      <td className="p-2 text-slate-800">{c.company_name}</td>
                      <td className="p-2">{c.exchange_code}</td>
                      <td className="p-2 text-right tabular-nums">{c.ev_ebitda?.toFixed(2) ?? "—"}x</td>
                      <td className="p-2 text-right tabular-nums">{c.ev_revenue?.toFixed(2) ?? "—"}x</td>
                      <td className="p-2 text-right tabular-nums">{c.pe_ratio?.toFixed(2) ?? "—"}x</td>
                      <td className="p-2 text-right tabular-nums">{c.pbv_ratio?.toFixed(2) ?? "—"}x</td>
                      <td className="p-2 text-right tabular-nums">{c.roe_pct?.toFixed(1) ?? "—"}%</td>
                      <td className="p-2 text-right tabular-nums">{c.ebitda_margin_pct?.toFixed(1) ?? "—"}%</td>
                      <td className="p-2 text-right tabular-nums">{c.beta.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      ) : null}

      {/* TAB 1B: RESUMO SESSÃO, TREEMAP 1M & LIVRO DE ORDENS */}
      {tab === "session" ? (
        <MarketSessionAndTreemap
          exchangeCode={exchange}
          displayCurrency={displayCurrency}
          companies={overview?.companies ?? []}
          onSelectTicker={(tk) => void handleOpenCompany(tk)}
        />
      ) : null}

      {/* TAB 3: RENDA FIXA SOBERANA & CAPM */}
      {tab === "yields" ? (
        <div className="space-y-4">
        <Card variant="panel">
          <CardHeader
            eyebrow={tri(locale, "BODIVA Dívida Pública & Curvas Soberanas SADC", "BODIVA Sovereign Debt & SADC Yield Curves", "BODIVA Dette Publique & Courbes Souveraines SADC")}
            title={tri(locale, "Obrigações do Tesouro (OT-NR, OT-ME, BT) & Referência Risk-Free (CAPM)", "Treasury Bonds (OT-NR, OT-ME, BT) & Risk-Free Benchmark (CAPM)", "Obligations du Trésor (OT-NR, OT-ME, BT) & Taux Sans Risque (MEDAF)")}
            description={tri(locale, "Taxas de juro soberanas para calibrar o custo de capital próprio (Ke = Rf + β×ERP) e custo de dívida nos modelos DCF.", "Sovereign yields to calibrate cost of equity (Ke = Rf + β×ERP) and cost of debt in DCF models.", "Taux souverains pour calibrer le coût des fonds propres (Ke = Rf + β×ERP) et le coût de la dette dans les modèles DCF.")}
          />
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                  <th className="p-2.5 text-left">{tri(locale, "Código", "Code", "Code")}</th>
                  <th className="p-2.5 text-left">{tri(locale, "Emissor / Título", "Issuer / Instrument", "Émetteur / Titre")}</th>
                  <th className="p-2.5 text-left">{tri(locale, "Bolsa / País", "Exchange / Country", "Bourse / Pays")}</th>
                  <th className="p-2.5 text-center">{tri(locale, "Moeda", "Currency", "Devise")}</th>
                  <th className="p-2.5 text-right">{tri(locale, "Maturidade", "Maturity", "Maturité")}</th>
                  <th className="p-2.5 text-right">{tri(locale, "Cupão %", "Coupon %", "Coupon %")}</th>
                  <th className="p-2.5 text-right">Yield (Rf) %</th>
                  <th className="p-2.5 text-left">{tri(locale, "Fonte", "Source", "Source")}</th>
                </tr>
              </thead>
              <tbody>
                {(overview?.sovereign_yields ?? []).map((y: SovereignYieldItem) => (
                  <tr key={y.instrument_code} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="p-2.5 font-bold text-[#0B2265]">{y.instrument_code}</td>
                    <td className="p-2.5 font-medium text-slate-800">{y.issuer}</td>
                    <td className="p-2.5">
                      <Badge variant={y.country === "AO" ? "warning" : "default"}>
                        {y.exchange_code} · {y.country}
                      </Badge>
                    </td>
                    <td className="p-2.5 text-center font-semibold">{y.currency}</td>
                    <td className="p-2.5 text-right tabular-nums">{y.maturity_years}{tri(locale, "A", "Y", "A")}</td>
                    <td className="p-2.5 text-right tabular-nums">
                      {y.coupon_pct != null ? `${y.coupon_pct.toFixed(2)}%` : tri(locale, "Zero", "Zero", "Zéro")}
                    </td>
                    <td className="p-2.5 text-right font-bold tabular-nums text-emerald-700">
                      {y.yield_pct.toFixed(2)}%
                    </td>
                    <td className="p-2.5 text-[11px] text-slate-500">{y.source_provider}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <SovereignCompareAndBodivaCalc yields={overview?.sovereign_yields ?? []} />
        <NelsonSiegelPanel />
        </div>
      ) : null}

      {/* TAB 3B: GESTOR MULTI-CARTEIRA & OPTIMIZADOR DE MARKOWITZ */}
      {tab === "portfolio" ? <PortfolioMarkowitzPanel /> : null}

      {/* TAB 3B2: CENTRO DE RESEARCH & TESES ANALÍTICAS */}
      {tab === "research" ? (
        <ResearchHubPanel
          companies={overview?.companies ?? []}
          onSelectTicker={(tk) => void handleOpenCompany(tk)}
        />
      ) : null}

      {/* TAB 3C: MINHA LISTA & ALERTAS PÓS-FECHO */}
      {tab === "alerts" ? (
        <WatchlistAlertsPanel
          companies={overview?.companies ?? []}
          yields={overview?.sovereign_yields ?? []}
          watchlist={watchlist}
          alerts={alerts}
          quotaLimit={alertQuotaLimit}
          migrationRequired={alertsMigrationReq}
          onRefresh={loadWatchlistAndAlerts}
          onSelectTicker={(tk) => void handleOpenCompany(tk)}
        />
      ) : null}

      {/* TAB 4: TEARSHEET / FICHA DA COTADA */}
      {tab === "tearsheet" ? (
        loadingDetail ? (
          <PageLoader layout="section" />
        ) : !selectedDetail ? (
          <Card variant="panel" className="py-10 text-center">
            <Building2 className="mx-auto h-10 w-10 text-[#0B2265]/40" />
            <p className="mt-2 text-sm font-semibold text-slate-800">
              {tri(locale, "Seleccione uma empresa no Painel Angola + SADC", "Select a company on the Angola + SADC Market Board", "Sélectionnez une société dans le Tableau Angola + SADC")}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {tri(
                locale,
                "Clique em qualquer ticker (ex.: BAIAAAAA, BFAAAAAA, SBK.JO, MTN.JO) para ver o gráfico, demonstrações financeiras e pares.",
                "Click any ticker (e.g. BAIAAAAA, BFAAAAAA, SBK.JO, MTN.JO) to view price chart, financials and peers.",
                "Cliquez sur un ticker (ex. : BAIAAAAA, BFAAAAAA, SBK.JO, MTN.JO) pour voir le graphique, les états financiers et les pairs.",
              )}
            </p>
          </Card>
        ) : (
          <div className="space-y-4">
            <Card variant="panel">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2">
                    <Badge variant="warning">{selectedDetail.company.exchange_code}</Badge>
                    <span className="text-xs font-mono text-slate-500">
                      {selectedDetail.company.ticker} · ISIN {selectedDetail.company.isin || "—"}
                    </span>
                  </div>
                  <h2 className="mt-1 text-lg font-bold text-slate-900">{selectedDetail.company.company_name}</h2>
                  <p className="mt-1 max-w-3xl text-xs text-slate-600">{selectedDetail.company.description}</p>
                </div>
                <div className="text-right">
                  <p className="text-2xl font-bold text-[#0B2265] tabular-nums">
                    {selectedDetail.company.latest_price.toLocaleString(intlLocale, { maximumFractionDigits: 2 })}{" "}
                    {selectedDetail.company.currency}
                  </p>
                  <p
                    className={`text-xs font-semibold ${
                      selectedDetail.company.change_pct >= 0 ? "text-emerald-700" : "text-rose-600"
                    }`}
                  >
                    {selectedDetail.company.change_pct >= 0 ? "+" : ""}
                    {selectedDetail.company.change_pct.toFixed(2)}% {tri(locale, "vs. fecho anterior", "vs. prev. close", "vs clôture préc.")}
                  </p>
                  <p className="mt-0.5 text-[10px] text-slate-400">{selectedDetail.company.source_provider}</p>
                </div>
              </div>

              <div className="mt-4">
                <PriceChartPro
                  key={selectedDetail.company.ticker}
                  ticker={selectedDetail.company.ticker}
                  isPublic={false}
                  ohlc={selectedDetail.company.ohlc_series}
                  fallbackPoints={selectedDetail.company.price_history}
                  currency={selectedDetail.company.currency}
                  onExportCsv={async (hz) => {
                    try {
                      const { blob, filename } = await marketsApi.exportCompanyOhlcvCsv(
                        selectedDetail.company.ticker,
                        displayCurrency,
                        hz,
                      );
                      const url = URL.createObjectURL(blob);
                      const a = document.createElement("a");
                      a.href = url;
                      a.download = filename || `viabiliza_${selectedDetail.company.ticker}_ohlcv.csv`;
                      document.body.appendChild(a);
                      a.click();
                      a.remove();
                      URL.revokeObjectURL(url);
                      toast.success(tri(locale, "Histórico OHLCV (CSV) exportado!", "OHLCV CSV exported!", "Historique CSV exporté !"));
                    } catch (err) {
                      toast.error(err instanceof ApiError ? err.message : tri(locale, "Export CSV exclusivo do Terminal Markets.", "CSV export requires Markets access.", "Export CSV réservé."));
                    }
                  }}
                />
              </div>

              <div className="mt-4 grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
                <div className="rounded-lg border border-slate-200 p-2.5 text-xs">
                  <p className="text-slate-500">{tri(locale, "Market Cap", "Market Cap", "Cap. Boursière")}</p>
                  <p className="font-bold text-slate-900">
                    {fmtCompact(selectedDetail.company.market_cap_display, selectedDetail.company.display_currency || displayCurrency, intlLocale)}
                  </p>
                </div>
                <div className="rounded-lg border border-slate-200 p-2.5 text-xs">
                  <p className="text-slate-500">EV / EBITDA</p>
                  <p className="font-bold text-[#0B2265]">{selectedDetail.company.ev_ebitda?.toFixed(2) ?? "—"}x</p>
                </div>
                <div className="rounded-lg border border-slate-200 p-2.5 text-xs">
                  <p className="text-slate-500">P / E Ratio</p>
                  <p className="font-bold text-slate-900">{selectedDetail.company.pe_ratio?.toFixed(2) ?? "—"}x</p>
                </div>
                <div className="rounded-lg border border-slate-200 p-2.5 text-xs">
                  <p className="text-slate-500">P / BV</p>
                  <p className="font-bold text-slate-900">{selectedDetail.company.pbv_ratio?.toFixed(2) ?? "—"}x</p>
                </div>
                <div className="rounded-lg border border-slate-200 p-2.5 text-xs">
                  <p className="text-slate-500">{tri(locale, "ROE / Margem EBITDA", "ROE / EBITDA Margin", "ROE / Marge EBITDA")}</p>
                  <p className="font-bold text-slate-900">
                    {selectedDetail.company.roe_pct?.toFixed(1)}% · {selectedDetail.company.ebitda_margin_pct?.toFixed(1)}%
                  </p>
                </div>
                <div className="rounded-lg border border-slate-200 p-2.5 text-xs">
                  <p className="text-slate-500">{tri(locale, "Beta (CAPM) / Div.", "Beta (CAPM) / Div.", "Bêta (MEDAF) / Div.")}</p>
                  <p className="font-bold text-emerald-700">
                    β {selectedDetail.company.beta.toFixed(2)} · {selectedDetail.company.dividend_yield_pct?.toFixed(1)}%
                  </p>
                </div>
              </div>

              {/* 360 Analytics Grid: Liquidity, State Exposure & Financial Soundness */}
              {selectedDetail.company.analytics_360 ? (
                <div className="mt-5 grid gap-4 lg:grid-cols-3">
                  {/* Liquidez & Dias para Sair */}
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-[#0B2265]">
                        {tri(locale, "Liquidez & Microestrutura", "Liquidity & Exit", "Liquidité & Sortie")}
                      </span>
                      <Badge variant={selectedDetail.company.analytics_360.liquidity.liquidity_tier === "high" ? "success" : "warning"}>
                        {selectedDetail.company.analytics_360.liquidity.liquidity_tier === "high"
                          ? tri(locale, "ALTA", "HIGH", "ÉLEVÉE")
                          : selectedDetail.company.analytics_360.liquidity.liquidity_tier === "moderate"
                            ? tri(locale, "MODERADA", "MODERATE", "MODÉRÉE")
                            : tri(locale, "BAIXA", "LOW", "FAIBLE")}
                      </Badge>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">{tri(locale, "Giro Diário (USD):", "Daily Turnover (USD):", "Volume Jour (USD) :")}</span>
                      <strong className="font-mono">${selectedDetail.company.analytics_360.liquidity.daily_turnover_usd.toLocaleString(intlLocale, { maximumFractionDigits: 0 })}</strong>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">{tri(locale, "Dias p/ Sair (USD 500k):", "Days to Exit ($500k):", "Jours Sortie (500k$) :")}</span>
                      <strong className="font-mono">{selectedDetail.company.analytics_360.liquidity.days_to_exit_500k_usd} d</strong>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">{tri(locale, "Rotatividade Anual:", "Annualized Turnover:", "Rotation Annuelle :")}</span>
                      <strong className="font-mono">{selectedDetail.company.analytics_360.liquidity.annualized_turnover_pct}%</strong>
                    </div>
                  </div>

                  {/* Exposição ao Estado (3 Camadas) */}
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-[#0B2265]">
                        {tri(locale, "Exposição ao Estado (3 Camadas)", "State Exposure (3 Layers)", "Exposition à l'État (3 Couches)")}
                      </span>
                      <Badge variant={selectedDetail.company.analytics_360.state_exposure.sensitivity === "high" ? "danger" : "info"}>
                        {tri(locale, "Índice", "Score", "Indice")} {selectedDetail.company.analytics_360.state_exposure.overall_score}%
                      </Badge>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">{tri(locale, "Dívida Pública / Tesouro:", "Sovereign Debt Share:", "Dette Publique :")}</span>
                      <strong className="font-mono">{selectedDetail.company.analytics_360.state_exposure.sovereign_debt_share_pct}%</strong>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">{tri(locale, "Crédito / Contratos Públicos:", "Public Contracts / Credit:", "Contrats Publics :")}</span>
                      <strong className="font-mono">{selectedDetail.company.analytics_360.state_exposure.public_sector_contracts_or_credit_pct}%</strong>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">{tri(locale, "Capital Estatal Estimado:", "Est. State Ownership:", "Capital Public Est. :")}</span>
                      <strong className="font-mono">{selectedDetail.company.analytics_360.state_exposure.state_ownership_pct}%</strong>
                    </div>
                  </div>

                  {/* Solidez Financeira & CAPM Spread */}
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-[#0B2265]">
                        {tri(locale, "Solidez vs BNA / Pares", "Soundness vs Regulatory", "Solidité vs Régulateur")}
                      </span>
                      <Badge variant="success">{tri(locale, "Notação", "Grade", "Note")} {selectedDetail.company.analytics_360.financial_soundness.grade}</Badge>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">{tri(locale, "Solvabilidade Est. vs Mín.:", "Est. Solvency vs Min.:", "Solvabilité vs Min. :")}</span>
                      <strong className="font-mono">
                        {selectedDetail.company.analytics_360.financial_soundness.estimated_solvency_pct}% vs {selectedDetail.company.analytics_360.financial_soundness.regulatory_minimum_pct}%
                      </strong>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">{tri(locale, "Custo Capital Próprio (Ke):", "CAPM Cost of Equity (Ke):", "Coût Fonds Propres (Ke) :")}</span>
                      <strong className="font-mono">{selectedDetail.company.analytics_360.financial_soundness.capm_ke_pct}%</strong>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">{tri(locale, "Spread (ROE − Ke):", "Economic Spread (ROE−Ke):", "Spread (ROE − Ke) :")}</span>
                      <strong className={`font-mono ${selectedDetail.company.analytics_360.financial_soundness.roe_spread_over_ke_pp >= 0 ? "text-emerald-700" : "text-rose-600"}`}>
                        {selectedDetail.company.analytics_360.financial_soundness.roe_spread_over_ke_pp >= 0 ? "+" : ""}
                        {selectedDetail.company.analytics_360.financial_soundness.roe_spread_over_ke_pp} p.p.
                      </strong>
                    </div>
                  </div>
                </div>
              ) : null}

              {selectedDetail.company.analytics_360?.analytical_read ? (
                <div className="mt-4 grid gap-3 rounded-xl border border-slate-200 bg-white p-3.5 text-xs md:grid-cols-3">
                  <div>
                    <p className="font-bold text-emerald-800">{tri(locale, "Pontos Fortes", "Strengths", "Points Forts")}</p>
                    <ul className="mt-1 space-y-1 text-slate-600">
                      {selectedDetail.company.analytics_360.analytical_read.strengths.map((s) => (
                        <li key={s}>• {s}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <p className="font-bold text-amber-800">{tri(locale, "Riscos-Chave", "Key Risks", "Risques Clés")}</p>
                    <ul className="mt-1 space-y-1 text-slate-600">
                      {selectedDetail.company.analytics_360.analytical_read.risks.map((r) => (
                        <li key={r}>• {r}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <p className="font-bold text-[#0B2265]">{tri(locale, "Oportunidades", "Opportunities", "Opportunités")}</p>
                    <ul className="mt-1 space-y-1 text-slate-600">
                      {selectedDetail.company.analytics_360.analytical_read.opportunities.map((o) => (
                        <li key={o}>• {o}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              ) : null}

              {selectedDetail.company.analytics_360?.shareholders?.length ||
              selectedDetail.company.analytics_360?.subsidiaries?.length ||
              selectedDetail.company.analytics_360?.quarterly_estimates?.length ? (
                <div className="mt-4 grid gap-4 md:grid-cols-2">
                  {selectedDetail.company.analytics_360?.shareholders?.length ? (
                    <div className="rounded-xl border border-slate-200 bg-white p-3.5 text-xs">
                      <p className="font-bold text-[#0B2265]">
                        {tri(locale, "Estrutura Accionista (Governação)", "Shareholding Structure", "Structure Actionnariale")}
                      </p>
                      <div className="mt-2 space-y-1.5">
                        {selectedDetail.company.analytics_360.shareholders.map((sh) => (
                          <div key={sh.name} className="flex items-center justify-between gap-2 border-b border-slate-100 pb-1 last:border-0 last:pb-0">
                            <div>
                              <p className="font-semibold text-slate-800">{sh.name}</p>
                              <p className="text-[10px] text-slate-500">{sh.investor_type} · {sh.provenance}</p>
                            </div>
                            <span className="font-mono font-bold text-[#0B2265]">{sh.stake_pct.toFixed(1)}%</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null}

                  {selectedDetail.company.analytics_360?.subsidiaries?.length ? (
                    <div className="rounded-xl border border-slate-200 bg-white p-3.5 text-xs">
                      <p className="font-bold text-[#0B2265]">
                        {tri(locale, "Subsidiárias & Consolidação de Grupo", "Subsidiaries & Group Structure", "Filiales & Consolidation")}
                      </p>
                      <div className="mt-2 space-y-1.5">
                        {selectedDetail.company.analytics_360.subsidiaries.map((sub) => (
                          <div key={sub.name} className="flex items-center justify-between gap-2 border-b border-slate-100 pb-1 last:border-0 last:pb-0">
                            <div>
                              <p className="font-semibold text-slate-800">{sub.name}</p>
                              <p className="text-[10px] text-slate-500">{sub.jurisdiction} · {localizeProjectSector(sub.sector, sub.sector, locale)}</p>
                            </div>
                            <span className="font-mono font-bold text-emerald-700">{sub.ownership_pct.toFixed(1)}%</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null}

                  {selectedDetail.company.analytics_360?.quarterly_estimates?.length ? (
                    <div className="rounded-xl border border-slate-200 bg-white p-3.5 text-xs md:col-span-2">
                      <p className="font-bold text-[#0B2265]">
                        {tri(locale, "Trajectória Trimestral & Consenso Estimado", "Quarterly Trajectory & Consensus Estimates", "Trajectoire Trimestrielle & Consensus")}
                      </p>
                      <div className="mt-2 grid gap-2 sm:grid-cols-4">
                        {selectedDetail.company.analytics_360.quarterly_estimates.map((q) => (
                          <div key={q.quarter} className="rounded-lg border border-slate-100 bg-slate-50 p-2.5">
                            <div className="flex items-center justify-between">
                              <strong className="font-mono text-[#0B2265]">{q.quarter}</strong>
                              <span className="text-[10px] text-slate-500">
                                {q.consensus_status === "Realizado"
                                  ? tri(locale, "Realizado", "Actual", "Réalisé")
                                  : tri(locale, "Consenso Est.", "Est. Consensus", "Consensus Est.")}
                              </span>
                            </div>
                            <p className="mt-1 text-[11px] text-slate-600">
                              {tri(locale, "Rec.:", "Rev.:", "Rev. :")} <strong>{fmtCompact(q.revenue_native, selectedDetail.company.currency, intlLocale)}</strong>
                            </p>
                            <p className="text-[11px] text-slate-600">
                              EBITDA: <strong>{fmtCompact(q.ebitda_native, selectedDetail.company.currency, intlLocale)}</strong>
                            </p>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null}
                </div>
              ) : null}
            </Card>

            <Card variant="panel">
              <CardHeader title={`${tri(locale, "Histórico Financeiro", "Financial History", "Historique Financier")} (${selectedDetail.company.currency})`} />
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                      <th className="p-2 text-left">{tri(locale, "Ano", "Year", "Année")}</th>
                      <th className="p-2 text-right">{tri(locale, "Receita", "Revenue", "Revenus")}</th>
                      <th className="p-2 text-right">EBITDA</th>
                      <th className="p-2 text-right">{tri(locale, "Lucro Líquido", "Net Income", "Résultat Net")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selectedDetail.company.annual_financials.map((yr) => (
                      <tr key={yr.year} className="border-b border-slate-100">
                        <td className="p-2 font-semibold">{yr.year}</td>
                        <td className="p-2 text-right tabular-nums">
                          {fmtCompact(yr.revenue, yr.currency, intlLocale)}
                        </td>
                        <td className="p-2 text-right tabular-nums">
                          {fmtCompact(yr.ebitda, yr.currency, intlLocale)}
                        </td>
                        <td className="p-2 text-right tabular-nums">
                          {fmtCompact(yr.net_income, yr.currency, intlLocale)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        )
      ) : null}

      {/* Disclaimer Institucional */}
      {overview?.disclaimer ? (
        <p className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-[11px] text-slate-500">
          <CheckCircle2 className="mr-1.5 inline h-3.5 w-3.5 text-emerald-600" />
          {tri(
            locale,
            overview.disclaimer,
            "JSE & Pan-African quotes via Yahoo Finance feed (15m Delayed/EOD) and BODIVA/SADC quotes via Official Bulletins & ViabilizA+ Markets curation for Corporate Valuation & Analysis.",
            "Cotations JSE/Panafricaines via flux Yahoo Finance (différé 15m/EOD) et cotations BODIVA/SADC via Bulletins Officiels & curation ViabilizA+ Markets pour l'évaluation financière et l'analyse d'entreprise.",
          )}
        </p>
      ) : null}
        </>
      )}

      {/* Modal: Enviar Pares Seleccionados para /ipo */}
      <Modal
        open={showApplyModal}
        onClose={() => setShowApplyModal(false)}
        title={tri(locale, "Injectar Comparáveis & Taxa Soberana no Módulo /ipo", "Inject Comparables & Sovereign Rate into /ipo", "Injecter Comparables & Taux Souverain dans /ipo")}
      >
        <div className="space-y-4 text-xs">
          <p className="text-slate-600">
            {tri(
              locale,
              `Serão importadas ${selectedTickers.length} empresas cotadas (${selectedTickers.join(", ")}) como pares comparáveis reais, recalculando de imediato o DCF, Múltiplos e Football Field.`,
              `${selectedTickers.length} listed companies (${selectedTickers.join(", ")}) will be imported as real comparable peers, immediately recalculating DCF, Multiples, and the Football Field.`,
              `${selectedTickers.length} sociétés cotées (${selectedTickers.join(", ")}) seront importées comme pairs comparables réels, recalculant aussitôt DCF, Multiples et Football Field.`,
            )}
          </p>
          <div>
            <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Mandato IPO de Destino", "Target IPO Mandate", "Mandat IPO Cible")}</label>
            <select
              value={targetMandateId}
              onChange={(e) => setTargetMandateId(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-xs"
            >
              {mandates.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.company_name} ({m.exchange_code} · {m.currency})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block font-semibold text-slate-700">{tri(locale, "Taxa Livre de Risco Soberana (CAPM Rf)", "Sovereign Risk-Free Rate (CAPM Rf)", "Taux Sans Risque Souverain (MEDAF Rf)")}</label>
            <select
              value={targetSovereignCode}
              onChange={(e) => setTargetSovereignCode(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-xs"
            >
              <option value="">{tri(locale, "Manter Rf actual do mandato", "Keep current mandate Rf", "Conserver le Rf actuel du mandat")}</option>
              {(overview?.sovereign_yields ?? []).map((y) => (
                <option key={y.instrument_code} value={y.instrument_code}>
                  {y.instrument_code} — {y.issuer} ({y.yield_pct.toFixed(2)}% {y.currency})
                </option>
              ))}
            </select>
          </div>
          <label className="flex items-center gap-2 font-medium text-slate-700">
            <input
              type="checkbox"
              checked={applyBeta}
              onChange={(e) => setApplyBeta(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300"
            />
            {tri(
              locale,
              `Aplicar Beta médio dos pares seleccionados ao CAPM (${screenerMedians.beta.toFixed(2)})`,
              `Apply average peer Beta to CAPM (${screenerMedians.beta.toFixed(2)})`,
              `Appliquer le bêta moyen des pairs au MEDAF (${screenerMedians.beta.toFixed(2)})`,
            )}
          </label>
          <div className="flex justify-end gap-2 border-t pt-3">
            <Button size="sm" variant="outline" onClick={() => setShowApplyModal(false)}>
              {tri(locale, "Cancelar", "Cancel", "Annuler")}
            </Button>
            <Button size="sm" loading={applyingToIpo} onClick={() => void handleApplyToIpo()}>
              {tri(locale, "Aplicar & Recalcular Valuation", "Apply & Recalculate Valuation", "Appliquer & Recalculer la Valorisation")}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
