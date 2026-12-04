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
} from "lucide-react";

import { AeoObservatoryPanel } from "@/features/markets/components/aeo-observatory-panel";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { ApiError } from "@/lib/api/http-client";
import { ipoApi } from "@/lib/api/ipo-api";
import { marketsApi } from "@/lib/api/markets-api";
import type { IpoMandate } from "@/lib/types/ipo";
import type {
  MarketCompany,
  MarketCompanyDetailResponse,
  MarketsOverviewResponse,
  SovereignYieldItem,
} from "@/lib/types/markets";

type MarketsTab = "board" | "screener" | "yields" | "tearsheet";

const DISPLAY_CURRENCIES = ["AOA", "USD", "ZAR", "EUR", "MZN", "BWP", "ZMW", "NAD", "MUR"] as const;

const SECTORS: Array<{ id: string; pt: string; en: string }> = [
  { id: "all", pt: "Todos os Sectores", en: "All Sectors" },
  { id: "banking", pt: "Banca", en: "Banking" },
  { id: "insurance", pt: "Seguros", en: "Insurance" },
  { id: "financial_services", pt: "Serviços Financeiros & Bolsa", en: "Financial Services" },
  { id: "telecom", pt: "Telecomunicações & MoMo", en: "Telecom & Mobile Money" },
  { id: "technology", pt: "Tecnologia & Digital", en: "Technology" },
  { id: "energy", pt: "Energia & Petroquímica", en: "Energy" },
  { id: "mining", pt: "Mineração", en: "Mining" },
  { id: "retail", pt: "Retalho & Distribuição", en: "Retail" },
  { id: "manufacturing", pt: "Indústria", en: "Manufacturing" },
];

function fmtCompact(val: number | null | undefined, ccy: string, intlLocale: string): string {
  if (val == null || Number.isNaN(val)) return "—";
  const abs = Math.abs(val);
  if (abs >= 1_000_000_000_000) return `${(val / 1_000_000_000_000).toFixed(2)}T ${ccy}`;
  if (abs >= 1_000_000_000) return `${(val / 1_000_000_000).toFixed(2)}B ${ccy}`;
  if (abs >= 1_000_000) return `${(val / 1_000_000).toFixed(1)}M ${ccy}`;
  return `${val.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} ${ccy}`;
}

function freshnessBadge(freshness: string) {
  switch (freshness) {
    case "delayed_15m":
      return { label: "Live Delayed 15m", variant: "success" as const };
    case "bulletin_official":
      return { label: "BODIVA Boletim Oficial", variant: "info" as const };
    case "realtime":
      return { label: "Real-Time", variant: "success" as const };
    default:
      return { label: "EOD / Curadoria", variant: "default" as const };
  }
}

function PriceChartSvg({ points, currency }: { points: Array<{ label: string; price: number }>; currency: string }) {
  if (!points || points.length < 2) {
    return (
      <div className="flex h-36 items-center justify-center rounded-xl border border-slate-200 bg-slate-50 text-xs text-slate-500">
        Sem série histórica suficiente
      </div>
    );
  }
  const vals = points.map((p) => p.price);
  const minV = Math.min(...vals);
  const maxV = Math.max(...vals);
  const span = Math.max(maxV - minV, 0.01);
  const w = 520;
  const h = 140;
  const padX = 16;
  const padY = 18;
  const coords = points.map((p, idx) => {
    const x = padX + (idx / (points.length - 1)) * (w - padX * 2);
    const y = h - padY - ((p.price - minV) / span) * (h - padY * 2);
    return { x, y, ...p };
  });
  const pathD = coords.map((c, i) => `${i === 0 ? "M" : "L"}${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
  const areaD = `${pathD} L${coords[coords.length - 1].x.toFixed(1)},${h - padY} L${coords[0].x.toFixed(1)},${h - padY} Z`;

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
      <div className="mb-1 flex items-center justify-between text-[11px] text-slate-500">
        <span>Evolução Histórica ({currency})</span>
        <span>
          Mín: <strong>{minV.toLocaleString("pt-PT", { maximumFractionDigits: 2 })}</strong> · Máx:{" "}
          <strong>{maxV.toLocaleString("pt-PT", { maximumFractionDigits: 2 })}</strong>
        </span>
      </div>
      <svg viewBox={`0 0 ${w} ${h}`} className="h-36 w-full overflow-visible">
        <defs>
          <linearGradient id="mktAreaGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#0B2265" stopOpacity="0.25" />
            <stop offset="100%" stopColor="#0B2265" stopOpacity="0.02" />
          </linearGradient>
        </defs>
        <path d={areaD} fill="url(#mktAreaGrad)" />
        <path d={pathD} fill="none" stroke="#0B2265" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
        {coords.map((c) => (
          <circle key={`${c.label}-${c.x}`} cx={c.x} cy={c.y} r="3.2" fill="#F5A623" stroke="#0B2265" strokeWidth="1.2" />
        ))}
      </svg>
      <div className="mt-1 flex justify-between text-[10px] text-slate-400">
        <span>{points[0]?.label}</span>
        <span>{points[Math.floor(points.length / 2)]?.label}</span>
        <span>{points[points.length - 1]?.label}</span>
      </div>
    </div>
  );
}

export default function MercadosPage() {
  const { locale, intlLocale } = useI18n();
  const isEn = locale === "en";

  const [overview, setOverview] = useState<MarketsOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [pillar, setPillar] = useState<"capitals" | "aeo">("capitals");
  const [tab, setTab] = useState<MarketsTab>("board");
  const [exchange, setExchange] = useState("ALL");
  const [sector, setSector] = useState("all");
  const [searchQ, setSearchQ] = useState("");
  const [displayCurrency, setDisplayCurrency] = useState("AOA");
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

  const loadOverview = useCallback(async () => {
    try {
      const res = await marketsApi.getOverview({
        exchange,
        sector,
        q: searchQ.trim() || undefined,
        currency: displayCurrency,
      });
      setOverview(res);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar ViabilizA+ Markets");
    } finally {
      setLoading(false);
    }
  }, [exchange, sector, searchQ, displayCurrency]);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  async function handleOpenCompany(ticker: string) {
    setLoadingDetail(true);
    setTab("tearsheet");
    try {
      const det = await marketsApi.getCompanyDetail(ticker, displayCurrency);
      setSelectedDetail(det);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar ficha da cotada");
    } finally {
      setLoadingDetail(false);
    }
  }

  async function handleSyncLive() {
    setSyncing(true);
    try {
      const res = await marketsApi.syncLiveQuotes();
      toast.success(res.message || `${res.synced_count} cotações actualizadas`);
      await loadOverview();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao sincronizar feed ao vivo");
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
        `Boletim BODIVA importado (${res.updated_count} títulos actualizados: ${res.updated_tickers.join(", ") || "nenhum"})`,
      );
      await loadOverview();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Falha ao importar boletim BODIVA");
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
      toast.error("Seleccione pelo menos 1 empresa cotada para exportar comparáveis.");
      return;
    }
    try {
      const res = await ipoApi.listMandates();
      if (!res.has_access || res.items.length === 0) {
        toast.info(
          res.has_access
            ? "Crie primeiro um mandato em IPO & Valuation para importar estes comparáveis."
            : "A injecção automática em mandatos requer o módulo IPO Advisory / Enterprise.",
        );
        return;
      }
      setMandates(res.items);
      setTargetMandateId(res.items[0].id);
      setShowApplyModal(true);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar mandatos IPO");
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
        `${res.imported_peers_count} comparáveis reais + Rf (${res.applied_risk_free_pct ?? "—"}%) injectados no mandato ${res.mandate.company_name}`,
      );
      setShowApplyModal(false);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao enviar pares para IPO");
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
      {/* Terminal Header */}
      <div className="rounded-2xl border border-slate-200 bg-gradient-to-br from-[#07163E] via-[#0B2265] to-[#132F7A] p-5 text-white shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <CandlestickChart className="h-5 w-5 text-amber-400" />
              <h1 className="text-xl font-bold tracking-tight">ViabilizA+ Markets</h1>
              <Badge variant="warning">Angola BODIVA + SADC</Badge>
              <span className="rounded-full bg-emerald-400/20 px-2.5 py-0.5 text-[10px] font-semibold text-emerald-200">
                EOD · Delayed 15m · Boletins Oficiais
              </span>
            </div>
            <p className="max-w-2xl text-xs text-slate-200">
              {isEn
                ? "Institutional equities, comparable valuation multiples (EV/EBITDA, P/E, P/BV), and sovereign yield curves across BODIVA, JSE, BVM, BSE, LuSE, NSX, SEM, NGX, CSE, and BVC."
                : "Terminal institucional de cotações, múltiplos comparáveis (EV/EBITDA, P/E, P/BV) e curvas de dívida soberana para BODIVA (Angola), JSE, BVM, BSE, LuSE, NSX, SEM e bolsas pan-africanas."}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1.5 rounded-lg bg-white/10 px-2.5 py-1.5 text-xs">
              <span className="text-slate-300">{isEn ? "Currency:" : "Moeda:"}</span>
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
              <RefreshCw className="h-3.5 w-3.5" /> {isEn ? "Sync 15m Feed" : "Sincronizar Cotações"}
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
              <FileSpreadsheet className="h-3.5 w-3.5" /> {isEn ? "Import BODIVA CSV/XLSX" : "Importar Boletim BODIVA"}
            </Button>
            <Link
              href="/academia?chapter=cap2_capm"
              className="inline-flex items-center gap-1.5 rounded-lg border border-white/25 bg-white/10 px-2.5 py-1.5 text-xs font-semibold text-white transition hover:bg-white/20"
            >
              <GraduationCap className="h-3.5 w-3.5 text-amber-300" />
              <span>{isEn ? "CAPM Manual" : "Manual CAPM"}</span>
            </Link>
          </div>
        </div>

        {/* Summary KPI Strip */}
        {summary ? (
          <div className="mt-4 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
            <div className="rounded-xl bg-white/10 p-3">
              <p className="text-[10px] font-semibold uppercase text-slate-300">Capitalização Filtrada</p>
              <p className="mt-0.5 text-base font-bold tabular-nums text-white">
                {fmtCompact(summary.total_market_cap_display, displayCurrency, intlLocale)}
              </p>
              <p className="text-[10px] text-slate-300">{summary.total_companies} cotadas visíveis</p>
            </div>
            <div className="rounded-xl bg-white/10 p-3">
              <p className="text-[10px] font-semibold uppercase text-slate-300">Mediana EV / EBITDA</p>
              <p className="mt-0.5 text-base font-bold tabular-nums text-amber-300">
                {summary.median_ev_ebitda.toFixed(2)}x
              </p>
              <p className="text-[10px] text-slate-300">P/E {summary.median_pe.toFixed(1)}x · P/BV {summary.median_pbv.toFixed(2)}x</p>
            </div>
            <div className="rounded-xl bg-white/10 p-3">
              <p className="text-[10px] font-semibold uppercase text-slate-300">Dividend Yield Mediano</p>
              <p className="mt-0.5 text-base font-bold tabular-nums text-emerald-300">
                {summary.median_dividend_yield_pct.toFixed(1)}%
              </p>
              <p className="text-[10px] text-slate-300">Retorno anual em dividendos</p>
            </div>
            <div className="rounded-xl bg-white/10 p-3">
              <p className="text-[10px] font-semibold uppercase text-slate-300">Angola OT-NR 5A (Rf AOA)</p>
              <p className="mt-0.5 text-base font-bold tabular-nums text-white">
                {summary.angola_otnr_5y_pct.toFixed(2)}%
              </p>
              <p className="text-[10px] text-slate-300">OT-ME USD 5A: {summary.angola_otme_usd_pct.toFixed(2)}%</p>
            </div>
            <div className="rounded-xl bg-white/10 p-3">
              <p className="text-[10px] font-semibold uppercase text-slate-300">Câmbio Pivot (USD)</p>
              <p className="mt-0.5 text-base font-bold tabular-nums text-white">
                1 USD = {(overview?.fx_snapshot?.rates?.[displayCurrency] ?? 1).toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {displayCurrency}
              </p>
              <p className="text-[10px] text-slate-300">Motor dinâmico fx_rates</p>
            </div>
          </div>
        ) : null}
      </div>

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
              Pilar 1 · Mercados de Capitais
            </p>
            <p className="mt-0.5 text-sm font-bold">Acções BODIVA + SADC, Comps & Renda Fixa Soberana</p>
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
              Pilar 2 · Observatório Económico (AEO)
            </p>
            <p className="mt-0.5 text-sm font-bold">Policy Intelligence Engine (10 Índices), Simulador & Cenários</p>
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
              Todas ({overview?.summary.universe_total ?? 0})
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
                placeholder={isEn ? "Search ticker, ISIN or company..." : "Pesquisar ticker, ISIN ou empresa..."}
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
                    {isEn ? s.en : s.pt}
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
              ["board", isEn ? "Angola + SADC Market Board" : "Painel Angola + SADC"],
              ["screener", isEn ? "Comparable Multiples Screener" : "Screener de Comparáveis (Comps)"],
              ["yields", isEn ? "Sovereign Debt & CAPM Rf" : "Renda Fixa Soberana & CAPM Rf"],
              ["tearsheet", isEn ? "Company Tearsheet" : "Ficha da Cotada (Tearsheet)"],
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
        </div>

        <Button
          size="sm"
          className="bg-amber-400 font-semibold text-slate-950 hover:bg-amber-300"
          onClick={() => void openIpoApplyModal()}
        >
          <Send className="h-3.5 w-3.5" />
          {isEn
            ? `Send ${selectedTickers.length} Peers to /ipo`
            : `Enviar ${selectedTickers.length} Pares para Mandato /ipo`}
        </Button>
      </div>

      {/* TAB 1: MARKET BOARD */}
      {tab === "board" ? (
        <Card variant="panel">
          <CardHeader
            title={isEn ? "Listed Equities Monitor (Angola + SADC)" : "Monitor de Acções Cotadas (Angola + SADC)"}
            description={`Valores convertidos em ${displayCurrency} · Clique numa linha para abrir o Tearsheet completo ou seleccione a caixa para comparar múltiplos.`}
          />
          <div className="overflow-x-auto">
            <table className="w-full min-w-[920px] border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                  <th className="p-2.5 text-center">Comp</th>
                  <th className="p-2.5 text-left">Ticker / Empresa</th>
                  <th className="p-2.5 text-left">Bolsa</th>
                  <th className="p-2.5 text-right">Preço ({displayCurrency})</th>
                  <th className="p-2.5 text-right">Var. %</th>
                  <th className="p-2.5 text-right">Market Cap</th>
                  <th className="p-2.5 text-right">EV/EBITDA</th>
                  <th className="p-2.5 text-right">P/E</th>
                  <th className="p-2.5 text-right">P/BV</th>
                  <th className="p-2.5 text-right">Div. Yield</th>
                  <th className="p-2.5 text-left">Feed</th>
                </tr>
              </thead>
              <tbody>
                {(overview?.companies ?? []).map((c) => {
                  const fBadge = freshnessBadge(c.data_freshness);
                  const isPos = c.change_pct >= 0;
                  const checked = selectedTickers.includes(c.ticker);
                  return (
                    <tr
                      key={c.ticker}
                      className="border-b border-slate-100 transition hover:bg-slate-50"
                    >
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

      {/* TAB 2: SCREENER DE COMPARÁVEIS */}
      {tab === "screener" ? (
        <div className="space-y-4">
          <Card variant="panel">
            <CardHeader
              eyebrow="Corporate Finance & Investment Banking Comps"
              title={`Grupo de Pares Comparáveis Seleccionados (${selectedCompanies.length} empresas)`}
              description="As medianas abaixo são calculadas em tempo real a partir das cotadas seleccionadas na tabela e podem ser enviadas directamente para qualquer mandato no módulo /ipo."
            />

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-semibold uppercase text-slate-500">Mediana EV / EBITDA</p>
                <p className="mt-1 text-lg font-bold text-[#0B2265] tabular-nums">{screenerMedians.evEbitda.toFixed(2)}x</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-semibold uppercase text-slate-500">Mediana P / E</p>
                <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">{screenerMedians.pe.toFixed(2)}x</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-semibold uppercase text-slate-500">Mediana P / BV</p>
                <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">{screenerMedians.pbv.toFixed(2)}x</p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                <p className="text-[11px] font-semibold uppercase text-slate-500">Beta Médio Sectorial</p>
                <p className="mt-1 text-lg font-bold text-slate-900 tabular-nums">{screenerMedians.beta.toFixed(2)}</p>
              </div>
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3">
                <p className="text-[11px] font-semibold uppercase text-emerald-800">Div. Yield Mediano</p>
                <p className="mt-1 text-lg font-bold text-emerald-900 tabular-nums">{screenerMedians.divYield.toFixed(1)}%</p>
              </div>
            </div>

            <div className="mt-4 overflow-x-auto">
              <table className="w-full min-w-[780px] border-collapse text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                    <th className="p-2 text-left">Ticker</th>
                    <th className="p-2 text-left">Empresa</th>
                    <th className="p-2 text-left">Bolsa</th>
                    <th className="p-2 text-right">EV/EBITDA</th>
                    <th className="p-2 text-right">EV/Receita</th>
                    <th className="p-2 text-right">P/E</th>
                    <th className="p-2 text-right">P/BV</th>
                    <th className="p-2 text-right">ROE %</th>
                    <th className="p-2 text-right">Margem EBITDA</th>
                    <th className="p-2 text-right">Beta</th>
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

      {/* TAB 3: RENDA FIXA SOBERANA & CAPM */}
      {tab === "yields" ? (
        <Card variant="panel">
          <CardHeader
            eyebrow="BODIVA Dívida Pública & Curvas Soberanas SADC"
            title="Obrigações do Tesouro (OT-NR, OT-ME, BT) & Referência Risk-Free (CAPM)"
            description="Taxas de juro soberanas para calibrar o custo de capital próprio (Ke = Rf + β×ERP) e custo de dívida nos modelos DCF."
          />
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                  <th className="p-2.5 text-left">Código</th>
                  <th className="p-2.5 text-left">Emissor / Título</th>
                  <th className="p-2.5 text-left">Bolsa / País</th>
                  <th className="p-2.5 text-center">Moeda</th>
                  <th className="p-2.5 text-right">Maturidade</th>
                  <th className="p-2.5 text-right">Cupão %</th>
                  <th className="p-2.5 text-right">Yield (Rf) %</th>
                  <th className="p-2.5 text-left">Fonte</th>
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
                    <td className="p-2.5 text-right tabular-nums">{y.maturity_years}A</td>
                    <td className="p-2.5 text-right tabular-nums">
                      {y.coupon_pct != null ? `${y.coupon_pct.toFixed(2)}%` : "Zero"}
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
      ) : null}

      {/* TAB 4: TEARSHEET / FICHA DA COTADA */}
      {tab === "tearsheet" ? (
        loadingDetail ? (
          <PageLoader layout="section" />
        ) : !selectedDetail ? (
          <Card variant="panel" className="py-10 text-center">
            <Building2 className="mx-auto h-10 w-10 text-[#0B2265]/40" />
            <p className="mt-2 text-sm font-semibold text-slate-800">Seleccione uma empresa no Painel Angola + SADC</p>
            <p className="mt-1 text-xs text-slate-500">
              Clique em qualquer ticker (ex.: BAIAAAAA, BFAAAAAA, SBK.JO, MTN.JO) para ver o gráfico, demonstrações financeiras e pares.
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
                    {selectedDetail.company.change_pct.toFixed(2)}% vs. fecho anterior
                  </p>
                  <p className="mt-0.5 text-[10px] text-slate-400">{selectedDetail.company.source_provider}</p>
                </div>
              </div>

              <div className="mt-4">
                <PriceChartSvg
                  points={selectedDetail.company.price_history}
                  currency={selectedDetail.company.currency}
                />
              </div>

              <div className="mt-4 grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
                <div className="rounded-lg border border-slate-200 p-2.5 text-xs">
                  <p className="text-slate-500">Market Cap</p>
                  <p className="font-bold text-slate-900">
                    {fmtCompact(selectedDetail.company.market_cap_display, displayCurrency, intlLocale)}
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
                  <p className="text-slate-500">ROE / Margem EBITDA</p>
                  <p className="font-bold text-slate-900">
                    {selectedDetail.company.roe_pct?.toFixed(1)}% · {selectedDetail.company.ebitda_margin_pct?.toFixed(1)}%
                  </p>
                </div>
                <div className="rounded-lg border border-slate-200 p-2.5 text-xs">
                  <p className="text-slate-500">Beta (CAPM) / Div.</p>
                  <p className="font-bold text-emerald-700">
                    β {selectedDetail.company.beta.toFixed(2)} · {selectedDetail.company.dividend_yield_pct?.toFixed(1)}%
                  </p>
                </div>
              </div>
            </Card>

            <Card variant="panel">
              <CardHeader title={`Histórico Financeiro (${selectedDetail.company.currency})`} />
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                      <th className="p-2 text-left">Ano</th>
                      <th className="p-2 text-right">Receita</th>
                      <th className="p-2 text-right">EBITDA</th>
                      <th className="p-2 text-right">Lucro Líquido</th>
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
          {overview.disclaimer}
        </p>
      ) : null}
        </>
      )}

      {/* Modal: Enviar Pares Seleccionados para /ipo */}
      <Modal
        open={showApplyModal}
        onClose={() => setShowApplyModal(false)}
        title="Injectar Comparáveis & Taxa Soberana no Módulo /ipo"
      >
        <div className="space-y-4 text-xs">
          <p className="text-slate-600">
            Serão importadas <strong>{selectedTickers.length} empresas cotadas</strong> ({selectedTickers.join(", ")}) como pares comparáveis reais, recalculando de imediato o DCF, Múltiplos e Football Field.
          </p>
          <div>
            <label className="mb-1 block font-semibold text-slate-700">Mandato IPO de Destino</label>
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
            <label className="mb-1 block font-semibold text-slate-700">Taxa Livre de Risco Soberana (CAPM Rf)</label>
            <select
              value={targetSovereignCode}
              onChange={(e) => setTargetSovereignCode(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-xs"
            >
              <option value="">Manter Rf actual do mandato</option>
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
            Aplicar Beta médio dos pares seleccionados ao CAPM ({screenerMedians.beta.toFixed(2)})
          </label>
          <div className="flex justify-end gap-2 border-t pt-3">
            <Button size="sm" variant="outline" onClick={() => setShowApplyModal(false)}>
              Cancelar
            </Button>
            <Button size="sm" loading={applyingToIpo} onClick={() => void handleApplyToIpo()}>
              Aplicar & Recalcular Valuation
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
