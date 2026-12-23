"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  CandlestickChart,
  Download,
  Eraser,
  LineChart as LineIcon,
  Loader2,
  Minus,
  Pause,
  Play,
  RotateCcw,
  Slash,
  TrendingUp,
} from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { marketsApi } from "@/lib/api/markets-api";
import type { CompanyOhlcSeries, MarketChartHorizon, OhlcBar } from "@/lib/types/markets";

type ChartMode = "candles" | "line" | "area";
type DrawTool = "none" | "hline" | "trendline";

interface HorizontalLevel {
  id: string;
  price: number;
}

interface TrendLineSegment {
  id: string;
  date1: string;
  p1: number;
  date2: string;
  p2: number;
}

const HORIZONS: Array<{ id: MarketChartHorizon; pt: string; en: string; fr: string }> = [
  { id: "5S", pt: "5S", en: "5D", fr: "5J" },
  { id: "1M", pt: "1M", en: "1M", fr: "1M" },
  { id: "60S", pt: "3M", en: "3M", fr: "3M" },
  { id: "6M", pt: "6M", en: "6M", fr: "6M" },
  { id: "1A", pt: "1A", en: "1Y", fr: "1A" },
  { id: "YTD", pt: "YTD", en: "YTD", fr: "YTD" },
  { id: "MAX_IPO", pt: "Desde IPO", en: "Since IPO", fr: "Depuis IPO" },
];

export function PriceChartPro({
  ticker,
  isPublic = false,
  ohlc,
  fallbackPoints,
  currency,
  onExportCsv,
  enableLivePoll = true,
}: {
  ticker?: string;
  isPublic?: boolean;
  ohlc?: CompanyOhlcSeries;
  fallbackPoints?: Array<{ label: string; price: number }>;
  currency: string;
  onExportCsv?: (horizon: MarketChartHorizon) => void;
  enableLivePoll?: boolean;
}) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [mode, setMode] = useState<ChartMode>("candles");
  const [horizon, setHorizon] = useState<MarketChartHorizon>("1M");
  const [showMm20, setShowMm20] = useState(true);
  const [showMm50, setShowMm50] = useState(true);
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const [drawTool, setDrawTool] = useState<DrawTool>("none");
  const [hLines, setHLines] = useState<HorizontalLevel[]>([]);
  const [trendLines, setTrendLines] = useState<TrendLineSegment[]>([]);
  const [pendingPoint, setPendingPoint] = useState<{ date: string; price: number } | null>(null);

  // Cache de séries multi-horizonte (6M, 1A, YTD, MAX_IPO)
  const [remoteCache, setRemoteCache] = useState<Record<string, CompanyOhlcSeries>>({});
  const [loadingHorizon, setLoadingHorizon] = useState(false);

  // Modo Replay Histórico ("Filme IPO") + Animação de Entrada + Flash Real
  const [isReplaying, setIsReplaying] = useState(false);
  const [replayCursor, setReplayCursor] = useState<number | null>(null);
  const [replaySpeed, setReplaySpeed] = useState<1 | 3>(1);
  const [drawBurst, setDrawBurst] = useState(0);
  const [quoteFlash, setQuoteFlash] = useState<"up" | "down" | null>(null);
  const lastCloseRef = useRef<number | null>(null);

  const cacheKey = `${ticker ?? "LOCAL"}:${currency}:${horizon}`;
  const isRemoteHorizon = horizon === "6M" || horizon === "1A" || horizon === "YTD" || horizon === "MAX_IPO";

  useEffect(() => {
    setIsReplaying(false);
    setReplayCursor(null);
    setHoveredIdx(null);
    setDrawBurst((n) => n + 1);
  }, [ticker, horizon, mode]);

  // Busca sob demanda para horizontes multi-anuais (6M, 1A, YTD, MAX_IPO)
  useEffect(() => {
    if (!ticker || !isRemoteHorizon) return;
    if (remoteCache[cacheKey]) return;

    let active = true;
    setLoadingHorizon(true);
    const fetcher = isPublic
      ? marketsApi.getPublicCompanyOhlcv(ticker, horizon, currency)
      : marketsApi.getCompanyOhlcv(ticker, horizon, currency);

    fetcher
      .then((res) => {
        if (!active || !res?.ohlc_series) return;
        setRemoteCache((prev) => ({ ...prev, [cacheKey]: res.ohlc_series }));
        setDrawBurst((n) => n + 1);
      })
      .catch(() => {
        // Fallback silencioso para o dataset local se indisponível
      })
      .finally(() => {
        if (active) setLoadingHorizon(false);
      });

    return () => {
      active = false;
    };
  }, [ticker, isPublic, isRemoteHorizon, horizon, currency, cacheKey, remoteCache]);

  // Polling silencioso (60s) para actualização real sem ruído sintético
  useEffect(() => {
    if (!enableLivePoll || !ticker || isReplaying || isRemoteHorizon) return;
    const timer = setInterval(() => {
      const fetcher = isPublic
        ? marketsApi.getPublicCompanyOhlcv(ticker, horizon, currency)
        : marketsApi.getCompanyOhlcv(ticker, horizon, currency);
      fetcher
        .then((res) => {
          if (!res?.ohlc_series) return;
          setRemoteCache((prev) => ({ ...prev, [cacheKey]: res.ohlc_series }));
        })
        .catch(() => {
          /* silêncio */
        });
    }, 60_000);
    return () => clearInterval(timer);
  }, [enableLivePoll, ticker, isPublic, horizon, currency, cacheKey, isReplaying, isRemoteHorizon]);

  const activeOhlc = remoteCache[cacheKey] ?? ohlc;

  const allBars: OhlcBar[] = useMemo(() => {
    if (activeOhlc?.bars && activeOhlc.bars.length >= 2) return activeOhlc.bars;
    return (fallbackPoints ?? []).map((p, idx, arr) => ({
      date: p.label,
      label: p.label,
      open: idx > 0 ? arr[idx - 1]!.price : p.price,
      high: p.price * 1.01,
      low: p.price * 0.99,
      close: p.price,
      volume: 1000,
      mm20: p.price,
      mm50: p.price,
    }));
  }, [activeOhlc, fallbackPoints]);

  const fullHorizonBars = useMemo(() => {
    if (remoteCache[cacheKey]?.bars?.length) return remoteCache[cacheKey]!.bars;
    if (horizon === "5S") return allBars.slice(-5);
    if (horizon === "1M") return allBars.slice(-22);
    return allBars;
  }, [allBars, horizon, remoteCache, cacheKey]);

  // Avança cursor no Modo Replay
  useEffect(() => {
    if (!isReplaying) return;
    const total = fullHorizonBars.length;
    if (total < 2) {
      setIsReplaying(false);
      return;
    }
    const stepMs = replaySpeed === 3 ? 65 : 170;
    const id = setInterval(() => {
      setReplayCursor((prev) => {
        const next = (prev ?? 2) + 1;
        if (next >= total) {
          setIsReplaying(false);
          return null;
        }
        return next;
      });
    }, stepMs);
    return () => clearInterval(id);
  }, [isReplaying, replaySpeed, fullHorizonBars.length]);

  const bars = useMemo(() => {
    if (replayCursor != null && replayCursor >= 2 && replayCursor < fullHorizonBars.length) {
      return fullHorizonBars.slice(0, replayCursor);
    }
    return fullHorizonBars;
  }, [fullHorizonBars, replayCursor]);

  // Flash verde/vermelho APENAS quando o fecho real muda
  const currentLastClose = bars.length > 0 ? bars[bars.length - 1]!.close : null;
  useEffect(() => {
    if (currentLastClose == null || isReplaying) {
      lastCloseRef.current = currentLastClose;
      return;
    }
    if (lastCloseRef.current != null && lastCloseRef.current !== currentLastClose) {
      setQuoteFlash(currentLastClose > lastCloseRef.current ? "up" : "down");
      const t = setTimeout(() => setQuoteFlash(null), 1500);
      lastCloseRef.current = currentLastClose;
      return () => clearTimeout(t);
    }
    lastCloseRef.current = currentLastClose;
  }, [currentLastClose, isReplaying]);

  if (bars.length < 2) {
    return (
      <div className="flex h-44 items-center justify-center rounded-xl border border-slate-200 bg-slate-50 text-xs text-slate-500">
        {t3("Série OHLC insuficiente", "Insufficient OHLC series", "Série OHLC insuffisante")}
      </div>
    );
  }

  const w = 720;
  const h = 232;
  const padX = 18;
  const padTop = 20;
  const padBottom = 34;
  const plotH = h - padTop - padBottom;

  const lows = bars.map((b) => Math.min(b.low, showMm20 ? b.mm20 : b.low, showMm50 ? b.mm50 : b.low));
  const highs = bars.map((b) => Math.max(b.high, showMm20 ? b.mm20 : b.high, showMm50 ? b.mm50 : b.high));
  const minP = Math.min(...lows);
  const maxP = Math.max(...highs);
  const spanP = Math.max(maxP - minP, 0.01);
  const maxVol = Math.max(...bars.map((b) => b.volume), 1);

  const toX = (i: number) => padX + (i / Math.max(bars.length - 1, 1)) * (w - padX * 2);
  const toY = (p: number) => padTop + plotH - ((p - minP) / spanP) * plotH;
  const fromY = (sy: number) => maxP - ((sy - padTop) / Math.max(plotH, 1)) * spanP;
  const fromXIdx = (sx: number) => {
    const raw = ((sx - padX) / Math.max(w - padX * 2, 1)) * Math.max(bars.length - 1, 1);
    return Math.max(0, Math.min(bars.length - 1, Math.round(raw)));
  };

  function clientToSvg(svg: SVGSVGElement, clientX: number, clientY: number): { sx: number; sy: number } {
    const ctm = svg.getScreenCTM();
    if (ctm) {
      const pt = svg.createSVGPoint();
      pt.x = clientX;
      pt.y = clientY;
      const mapped = pt.matrixTransform(ctm.inverse());
      return { sx: mapped.x, sy: mapped.y };
    }
    const rect = svg.getBoundingClientRect();
    return {
      sx: ((clientX - rect.left) / Math.max(rect.width, 1)) * w,
      sy: ((clientY - rect.top) / Math.max(rect.height, 1)) * h,
    };
  }

  function handleSvgClick(e: React.MouseEvent<SVGSVGElement>) {
    if (drawTool === "none") return;
    const { sx, sy } = clientToSvg(e.currentTarget, e.clientX, e.clientY);
    const clampedY = Math.max(padTop, Math.min(padTop + plotH, sy));
    const clickedPrice = fromY(clampedY);
    const clickedIdx = fromXIdx(sx);
    const clickedDate = bars[clickedIdx]?.date ?? bars[bars.length - 1]!.date;

    if (drawTool === "hline") {
      setHLines((prev) => [...prev, { id: `hl-${Date.now()}`, price: clickedPrice }]);
      setDrawTool("none");
      return;
    }

    if (drawTool === "trendline") {
      if (!pendingPoint) {
        setPendingPoint({ date: clickedDate, price: clickedPrice });
      } else {
        setTrendLines((prev) => [
          ...prev,
          {
            id: `tl-${Date.now()}`,
            date1: pendingPoint.date,
            p1: pendingPoint.price,
            date2: clickedDate,
            p2: clickedPrice,
          },
        ]);
        setPendingPoint(null);
        setDrawTool("none");
      }
    }
  }

  function handleTouchScrub(e: React.TouchEvent<SVGSVGElement>) {
    const touch = e.touches[0];
    if (!touch) return;
    const { sx } = clientToSvg(e.currentTarget, touch.clientX, touch.clientY);
    setHoveredIdx(fromXIdx(sx));
  }

  const linePath = bars
    .map((b, i) => `${i === 0 ? "M" : "L"}${toX(i).toFixed(1)},${toY(b.close).toFixed(1)}`)
    .join(" ");
  const areaPath = `${linePath} L${toX(bars.length - 1).toFixed(1)},${padTop + plotH} L${toX(0).toFixed(1)},${padTop + plotH} Z`;
  const mm20Path = bars
    .map((b, i) => `${i === 0 ? "M" : "L"}${toX(i).toFixed(1)},${toY(b.mm20).toFixed(1)}`)
    .join(" ");
  const mm50Path = bars
    .map((b, i) => `${i === 0 ? "M" : "L"}${toX(i).toFixed(1)},${toY(b.mm50).toFixed(1)}`)
    .join(" ");

  const candleWidth = Math.max(3.5, Math.min(16, (w - padX * 2) / bars.length - 2.5));
  const activeBar = hoveredIdx != null && bars[hoveredIdx] ? bars[hoveredIdx]! : bars[bars.length - 1]!;
  const lastBar = bars[bars.length - 1]!;
  const lastBarX = toX(bars.length - 1);
  const lastBarY = toY(lastBar.close);
  const isUpLast = lastBar.close >= bars[0]!.close;
  const beaconColor = isUpLast ? "#059669" : "#e11d48";
  const periodReturnPct =
    bars[0]!.close > 0 ? ((lastBar.close / bars[0]!.close - 1) * 100) : 0;

  const fmt = (n: number) => n.toLocaleString(intlLocale, { maximumFractionDigits: 2 });
  const granLabel =
    activeOhlc?.granularity === "monthly"
      ? t3("Mensal", "Monthly", "Mensuel")
      : activeOhlc?.granularity === "weekly"
      ? t3("Semanal", "Weekly", "Hebdomadaire")
      : t3("Diário", "Daily", "Quotidien");

  function toggleReplay() {
    if (isReplaying) {
      setIsReplaying(false);
      return;
    }
    if (replayCursor == null || replayCursor >= fullHorizonBars.length) {
      setReplayCursor(2);
    }
    setIsReplaying(true);
  }

  return (
    <div className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          {[
            { id: "candles", icon: CandlestickChart, label: t3("Velas", "Candles", "Bougies") },
            { id: "line", icon: LineIcon, label: t3("Linha", "Line", "Ligne") },
            { id: "area", icon: TrendingUp, label: t3("Área", "Area", "Aire") },
          ].map((m) => {
            const Icon = m.icon;
            return (
              <button
                key={m.id}
                type="button"
                onClick={() => setMode(m.id as ChartMode)}
                className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-semibold transition ${
                  mode === m.id ? "bg-[#0B2265] text-white" : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-100"
                }`}
              >
                <Icon className="h-3 w-3" />
                {m.label}
              </button>
            );
          })}

          <span className="mx-1 h-4 w-px bg-slate-300" />

          <button
            type="button"
            onClick={() => setShowMm20((v) => !v)}
            className={`rounded-lg px-2 py-1 text-[11px] font-bold transition ${
              showMm20 ? "bg-amber-100 text-amber-900 border border-amber-300" : "bg-white text-slate-400 border border-slate-200"
            }`}
          >
            MM20
          </button>
          <button
            type="button"
            onClick={() => setShowMm50((v) => !v)}
            className={`rounded-lg px-2 py-1 text-[11px] font-bold transition ${
              showMm50 ? "bg-teal-100 text-teal-900 border border-teal-300" : "bg-white text-slate-400 border border-slate-200"
            }`}
          >
            MM50
          </button>

          <span className="mx-1 h-4 w-px bg-slate-300" />

          <button
            type="button"
            onClick={() => {
              setPendingPoint(null);
              setDrawTool((prev) => (prev === "hline" ? "none" : "hline"));
            }}
            className={`inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] font-semibold transition-colors duration-150 ease-out ${
              drawTool === "hline"
                ? "bg-[#0B2265] text-white"
                : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-100"
            }`}
            title={t3("Clique no gráfico para fixar nível horizontal de suporte/resistência", "Click chart to place horizontal S/R line", "Cliquez pour fixer un support/résistance")}
          >
            <Minus className="h-3 w-3" />
            {t3("Suporte/Res.", "S/R Line", "Support/Rés.")}
          </button>
          <button
            type="button"
            onClick={() => {
              setPendingPoint(null);
              setDrawTool((prev) => (prev === "trendline" ? "none" : "trendline"));
            }}
            className={`inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] font-semibold transition-colors duration-150 ease-out ${
              drawTool === "trendline"
                ? "bg-[#047857] text-white"
                : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-100"
            }`}
            title={t3("Clique 2 pontos no gráfico para traçar linha de tendência", "Click 2 chart points to draw trendline", "Cliquez 2 points pour tracer une tendance")}
          >
            <Slash className="h-3 w-3" />
            {pendingPoint
              ? t3("2.º ponto...", "2nd point...", "2e point...")
              : t3("Tendência", "Trendline", "Tendance")}
          </button>
          {hLines.length > 0 || trendLines.length > 0 ? (
            <button
              type="button"
              onClick={() => {
                setHLines([]);
                setTrendLines([]);
                setPendingPoint(null);
                setDrawTool("none");
              }}
              className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2 py-1 text-[11px] font-semibold text-rose-700 hover:bg-rose-100"
            >
              <Eraser className="h-3 w-3" />
              {t3("Limpar", "Clear", "Effacer")}
            </button>
          ) : null}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Replay Histórico ("Filme IPO") */}
          <div className="inline-flex items-center rounded-lg border border-emerald-200 bg-emerald-50/70 p-0.5">
            <button
              type="button"
              onClick={toggleReplay}
              className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-bold transition ${
                isReplaying ? "bg-emerald-700 text-white" : "text-emerald-800 hover:bg-emerald-100"
              }`}
              title={t3("Reproduzir evolução vela a vela no ecrã", "Replay historical bars step by step", "Rejouer l'évolution historique")}
            >
              {isReplaying ? <Pause className="h-3 w-3" /> : <Play className="h-3 w-3" />}
              {isReplaying ? t3("Pausar", "Pause", "Pause") : "Replay"}
            </button>
            <button
              type="button"
              onClick={() => setReplaySpeed((s) => (s === 1 ? 3 : 1))}
              className="px-1.5 text-[10px] font-mono font-bold text-emerald-800 hover:underline"
              title={t3("Alternar velocidade 1x / 3x", "Toggle 1x / 3x speed", "Vitesse 1x / 3x")}
            >
              {replaySpeed}x
            </button>
            {replayCursor != null ? (
              <button
                type="button"
                onClick={() => {
                  setIsReplaying(false);
                  setReplayCursor(null);
                }}
                className="px-1 text-emerald-700 hover:text-emerald-950"
                title={t3("Repor gráfico completo", "Reset full chart", "Réinitialiser")}
              >
                <RotateCcw className="h-3 w-3" />
              </button>
            ) : null}
          </div>

          <div className="inline-flex flex-wrap rounded-lg border border-slate-200 bg-white p-0.5">
            {HORIZONS.map((hz) => (
              <button
                key={hz.id}
                type="button"
                onClick={() => setHorizon(hz.id)}
                className={`rounded-md px-2 py-0.5 text-[11px] font-bold transition ${
                  horizon === hz.id ? "bg-[#0B2265] text-white" : "text-slate-600 hover:bg-slate-100"
                }`}
              >
                {t3(hz.pt, hz.en, hz.fr)}
              </button>
            ))}
          </div>
          {onExportCsv ? (
            <button
              type="button"
              onClick={() => onExportCsv(horizon)}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
            >
              <Download className="h-3 w-3" />
              CSV
            </button>
          ) : null}
        </div>
      </div>

      {/* Live OHLC Bar Readout + Retorno Período / IPO */}
      <div
        className={`flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200/80 bg-white px-3 py-1.5 text-[11px] text-slate-600 transition-colors ${
          quoteFlash === "up"
            ? "va-quote-flash-up"
            : quoteFlash === "down"
            ? "va-quote-flash-down"
            : ""
        }`}
      >
        <div className="flex flex-wrap items-center gap-2.5 font-mono">
          <span className="inline-flex items-center gap-1.5 font-sans font-bold text-[#0B2265]">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500" />
            </span>
            {activeBar.date}
          </span>
          <span>O: <strong>{fmt(activeBar.open)}</strong></span>
          <span>H: <strong className="text-emerald-700">{fmt(activeBar.high)}</strong></span>
          <span>L: <strong className="text-rose-600">{fmt(activeBar.low)}</strong></span>
          <span>C: <strong className="text-[#0B2265]">{fmt(activeBar.close)} {currency}</strong></span>
          <span>Vol: <strong>{activeBar.volume.toLocaleString(intlLocale, { maximumFractionDigits: 0 })}</strong></span>
          <span
            className={`rounded-full px-2 py-0.5 font-sans text-[10px] font-bold ${
              periodReturnPct >= 0 ? "bg-emerald-50 text-emerald-700" : "bg-rose-50 text-rose-700"
            }`}
          >
            {periodReturnPct >= 0 ? "+" : ""}
            {periodReturnPct.toFixed(1)}% {t3("no horizonte", "period", "période")}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-[10px] text-slate-500">
          {loadingHorizon ? (
            <span className="inline-flex items-center gap-1 font-semibold text-[#0B2265]">
              <Loader2 className="h-3 w-3 animate-spin" />
              {t3("A carregar histórico...", "Loading history...", "Chargement...")}
            </span>
          ) : null}
          <span className="rounded bg-slate-100 px-1.5 py-0.5 font-semibold text-slate-600">
            {granLabel}
          </span>
          {activeOhlc?.ipo_date ? (
            <span className="rounded bg-amber-50 px-1.5 py-0.5 font-semibold text-amber-800">
              IPO {activeOhlc.ipo_date}
              {typeof activeOhlc.return_since_ipo_pct === "number"
                ? ` (${activeOhlc.return_since_ipo_pct >= 0 ? "+" : ""}${activeOhlc.return_since_ipo_pct.toFixed(1)}%)`
                : ""}
            </span>
          ) : null}
          {activeOhlc?.stats ? (
            <span>
              {tri(locale, "52S:", "52W:", "52S :")} <strong>{fmt(activeOhlc.stats.low_52w)}</strong> –{" "}
              <strong>{fmt(activeOhlc.stats.high_52w)}</strong>
            </span>
          ) : null}
        </div>
      </div>

      {/* SVG Canvas */}
      <svg
        viewBox={`0 0 ${w} ${h}`}
        className={`h-56 w-full select-none overflow-visible ${drawTool !== "none" ? "cursor-crosshair" : ""}`}
        onClick={handleSvgClick}
        onTouchStart={handleTouchScrub}
        onTouchMove={handleTouchScrub}
        onMouseLeave={() => setHoveredIdx(null)}
      >
        <defs>
          <linearGradient id="proAreaGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#0B2265" stopOpacity="0.28" />
            <stop offset="100%" stopColor="#0B2265" stopOpacity="0.02" />
          </linearGradient>
        </defs>

        {/* Horizontal Grid */}
        {[0, 0.25, 0.5, 0.75, 1].map((t) => {
          const gy = padTop + plotH * t;
          const val = maxP - spanP * t;
          return (
            <g key={t}>
              <line x1={padX} y1={gy} x2={w - padX} y2={gy} stroke="#e2e8f0" strokeDasharray="3 3" />
              <text x={w - padX} y={gy - 3} textAnchor="end" fontSize="9" fill="#94a3b8">
                {fmt(val)}
              </text>
            </g>
          );
        })}

        {/* Animated Chart Series Layer */}
        <g key={`anim-${drawBurst}-${horizon}-${mode}`} className={isReplaying ? "" : "va-chart-draw"}>
          {/* Marcadores de Eventos IPO / Dividendos */}
          {bars.map((b, i) => {
            if (!b.event_tag) return null;
            const ex = toX(i);
            const isIpo = b.event_tag === "IPO_OPV" || b.event_tag === "BASE_2022";
            const tagColor = isIpo ? "#d97706" : "#059669";
            return (
              <g key={`ev-${b.date}-${i}`}>
                <line
                  x1={ex}
                  y1={padTop}
                  x2={ex}
                  y2={padTop + plotH}
                  stroke={tagColor}
                  strokeOpacity="0.45"
                  strokeDasharray="3 2"
                />
                <rect x={Math.min(w - 58, Math.max(padX, ex - 18))} y={2} width={38} height={13} rx={3} fill={tagColor} />
                <text
                  x={Math.min(w - 39, Math.max(padX + 19, ex + 1))}
                  y={11}
                  textAnchor="middle"
                  fontSize="7.5"
                  fontWeight="bold"
                  fill="#ffffff"
                >
                  {isIpo ? "IPO" : "DIV"}
                </text>
              </g>
            );
          })}

          {/* Volume Sub-bars */}
          {bars.map((b, i) => {
            const vh = (b.volume / maxVol) * 20;
            const bx = toX(i) - candleWidth / 2;
            return (
              <rect
                key={`v-${b.date}-${i}`}
                x={bx}
                y={h - padBottom + 4 + (20 - vh)}
                width={candleWidth}
                height={vh}
                fill={b.close >= b.open ? "#10b981" : "#f43f5e"}
                fillOpacity="0.34"
                rx="1"
              />
            );
          })}

          {mode === "area" ? <path d={areaPath} fill="url(#proAreaGrad)" /> : null}
          {mode !== "candles" ? (
            <path d={linePath} fill="none" stroke="#0B2265" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" />
          ) : null}

          {mode === "candles"
            ? bars.map((b, i) => {
                const x = toX(i);
                const isUp = b.close >= b.open;
                const color = isUp ? "#059669" : "#e11d48";
                const yOpen = toY(b.open);
                const yClose = toY(b.close);
                const yHigh = toY(b.high);
                const yLow = toY(b.low);
                const bodyTop = Math.min(yOpen, yClose);
                const bodyH = Math.max(Math.abs(yClose - yOpen), 2);
                return (
                  <g key={`c-${b.date}-${i}`}>
                    <line x1={x} y1={yHigh} x2={x} y2={yLow} stroke={color} strokeWidth="1.35" />
                    <rect
                      x={x - candleWidth / 2}
                      y={bodyTop}
                      width={candleWidth}
                      height={bodyH}
                      fill={color}
                      rx="1.2"
                    />
                  </g>
                );
              })
            : null}

          {showMm50 ? (
            <path d={mm50Path} fill="none" stroke="#0d9488" strokeWidth="1.6" strokeDasharray="4 2" />
          ) : null}
          {showMm20 ? (
            <path d={mm20Path} fill="none" stroke="#d97706" strokeWidth="1.7" />
          ) : null}
        </g>

        {/* Linha horizontal do fecho actual + Farol Pulsante ao vivo */}
        <line
          x1={padX}
          y1={lastBarY}
          x2={lastBarX}
          y2={lastBarY}
          stroke={beaconColor}
          strokeOpacity="0.45"
          strokeDasharray="2 3"
        />
        <g>
          <circle cx={lastBarX} cy={lastBarY} r={5} fill={beaconColor} opacity="0.45" className="va-beacon-ring" />
          <circle cx={lastBarX} cy={lastBarY} r={3.6} fill={beaconColor} stroke="#ffffff" strokeWidth="1.5" />
        </g>

        {/* Invisible Hover Hit Targets */}
        {bars.map((b, i) => {
          const x = toX(i);
          const colW = (w - padX * 2) / Math.max(bars.length - 1, 1);
          return (
            <rect
              key={`hit-${b.date}-${i}`}
              x={x - colW / 2}
              y={padTop}
              width={colW}
              height={plotH}
              fill="transparent"
              onMouseEnter={() => setHoveredIdx(i)}
            />
          );
        })}

        {hoveredIdx != null && bars[hoveredIdx] ? (
          <g>
            <line
              x1={toX(hoveredIdx)}
              y1={padTop}
              x2={toX(hoveredIdx)}
              y2={padTop + plotH}
              stroke="#0B2265"
              strokeOpacity="0.35"
              strokeDasharray="2 2"
            />
            <line
              x1={padX}
              y1={toY(bars[hoveredIdx]!.close)}
              x2={w - padX}
              y2={toY(bars[hoveredIdx]!.close)}
              stroke="#0B2265"
              strokeOpacity="0.22"
              strokeDasharray="2 2"
            />
            <circle
              cx={toX(hoveredIdx)}
              cy={toY(bars[hoveredIdx]!.close)}
              r={4}
              fill="#0B2265"
              stroke="#ffffff"
              strokeWidth="1.5"
            />
          </g>
        ) : null}

        {/* Suportes/Resistências & Linhas de Tendência */}
        {hLines.map((hl) => {
          const ly = Math.max(padTop, Math.min(padTop + plotH, toY(hl.price)));
          return (
            <g key={hl.id}>
              <line x1={padX} y1={ly} x2={w - padX} y2={ly} stroke="#7c3aed" strokeWidth="1.5" strokeDasharray="5 3" />
              <rect x={padX + 4} y={ly - 13} width={68} height={12} rx={3} fill="#7c3aed" />
              <text x={padX + 8} y={ly - 4} fontSize="8.5" fill="#ffffff" fontWeight="bold">
                {fmt(hl.price)}
              </text>
            </g>
          );
        })}
        {trendLines.map((tl) => {
          const sliceOffset = fullHorizonBars.length - bars.length;
          const fullIdx1 = fullHorizonBars.findIndex((b) => b.date === tl.date1);
          const fullIdx2 = fullHorizonBars.findIndex((b) => b.date === tl.date2);
          if (fullIdx1 < 0 || fullIdx2 < 0) return null;
          const local1 = fullIdx1 - sliceOffset;
          const local2 = fullIdx2 - sliceOffset;
          if (local1 < 0 && local2 < 0) return null;
          const x1 = toX(Math.max(0, Math.min(bars.length - 1, local1)));
          const x2 = toX(Math.max(0, Math.min(bars.length - 1, local2)));
          const y1 = Math.max(padTop, Math.min(padTop + plotH, toY(tl.p1)));
          const y2 = Math.max(padTop, Math.min(padTop + plotH, toY(tl.p2)));
          return (
            <g key={tl.id}>
              <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#4f46e5" strokeWidth="2" />
              {local1 >= 0 ? <circle cx={x1} cy={y1} r={3} fill="#4f46e5" /> : null}
              {local2 >= 0 ? <circle cx={x2} cy={y2} r={3} fill="#4f46e5" /> : null}
            </g>
          );
        })}
        {pendingPoint ? (() => {
          const pIdx = bars.findIndex((b) => b.date === pendingPoint.date);
          if (pIdx < 0) return null;
          return (
            <circle
              cx={toX(pIdx)}
              cy={Math.max(padTop, Math.min(padTop + plotH, toY(pendingPoint.price)))}
              r={4}
              fill="#4f46e5"
              stroke="#ffffff"
              strokeWidth="1.5"
            />
          );
        })() : null}
      </svg>

      <div className="flex flex-wrap items-center justify-between gap-2 text-[10px] text-slate-400">
        <span>{bars[0]?.date}</span>
        <span>{bars[Math.floor(bars.length / 2)]?.date}</span>
        <span>{bars[bars.length - 1]?.date}</span>
      </div>
    </div>
  );
}
