"use client";

import { useMemo, useState } from "react";
import { CandlestickChart, Download, Eraser, LineChart as LineIcon, Minus, Slash, TrendingUp } from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { CompanyOhlcSeries, OhlcBar } from "@/lib/types/markets";

type ChartMode = "candles" | "line" | "area";
type Horizon = "5S" | "1M" | "MAX";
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

export function PriceChartPro({
  ohlc,
  fallbackPoints,
  currency,
  onExportCsv,
}: {
  ohlc?: CompanyOhlcSeries;
  fallbackPoints?: Array<{ label: string; price: number }>;
  currency: string;
  onExportCsv?: () => void;
}) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [mode, setMode] = useState<ChartMode>("candles");
  const [horizon, setHorizon] = useState<Horizon>("1M");
  const [showMm20, setShowMm20] = useState(true);
  const [showMm50, setShowMm50] = useState(true);
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const [drawTool, setDrawTool] = useState<DrawTool>("none");
  const [hLines, setHLines] = useState<HorizontalLevel[]>([]);
  const [trendLines, setTrendLines] = useState<TrendLineSegment[]>([]);
  const [pendingPoint, setPendingPoint] = useState<{ date: string; price: number } | null>(null);

  const allBars: OhlcBar[] = useMemo(() => {
    if (ohlc?.bars && ohlc.bars.length >= 2) return ohlc.bars;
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
  }, [ohlc, fallbackPoints]);

  const bars = useMemo(() => {
    if (horizon === "5S") return allBars.slice(-5);
    if (horizon === "1M") return allBars.slice(-22);
    return allBars;
  }, [allBars, horizon]);

  if (bars.length < 2) {
    return (
      <div className="flex h-44 items-center justify-center rounded-xl border border-slate-200 bg-slate-50 text-xs text-slate-500">
        {t3("Série OHLC insuficiente", "Insufficient OHLC series", "Série OHLC insuffisante")}
      </div>
    );
  }

  const w = 720;
  const h = 220;
  const padX = 18;
  const padTop = 18;
  const padBottom = 32;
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

  const candleWidth = Math.max(4, Math.min(16, (w - padX * 2) / bars.length - 3));
  const activeBar = hoveredIdx != null && bars[hoveredIdx] ? bars[hoveredIdx]! : bars[bars.length - 1]!;
  const fmt = (n: number) => n.toLocaleString(intlLocale, { maximumFractionDigits: 2 });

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
            className={`inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] font-semibold transition ${
              drawTool === "hline"
                ? "bg-violet-700 text-white"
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
            className={`inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] font-semibold transition ${
              drawTool === "trendline"
                ? "bg-indigo-700 text-white"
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
          <div className="inline-flex rounded-lg border border-slate-200 bg-white p-0.5">
            {(["5S", "1M", "MAX"] as Horizon[]).map((hz) => (
              <button
                key={hz}
                type="button"
                onClick={() => setHorizon(hz)}
                className={`rounded-md px-2.5 py-0.5 text-[11px] font-bold transition ${
                  horizon === hz ? "bg-[#0B2265] text-white" : "text-slate-600 hover:bg-slate-100"
                }`}
              >
                {hz === "MAX" ? t3("60S / Máx", "60S / Max", "60S / Max") : hz}
              </button>
            ))}
          </div>
          {onExportCsv ? (
            <button
              type="button"
              onClick={onExportCsv}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
            >
              <Download className="h-3 w-3" />
              CSV
            </button>
          ) : null}
        </div>
      </div>

      {/* Live OHLC Bar Readout */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-white px-3 py-1.5 text-[11px] text-slate-600 border border-slate-200/80">
        <div className="flex flex-wrap items-center gap-3 font-mono">
          <span className="font-sans font-bold text-[#0B2265]">{activeBar.date}</span>
          <span>O: <strong>{fmt(activeBar.open)}</strong></span>
          <span>H: <strong className="text-emerald-700">{fmt(activeBar.high)}</strong></span>
          <span>L: <strong className="text-rose-600">{fmt(activeBar.low)}</strong></span>
          <span>C: <strong className="text-[#0B2265]">{fmt(activeBar.close)} {currency}</strong></span>
          <span>Vol: <strong>{activeBar.volume.toLocaleString(intlLocale, { maximumFractionDigits: 0 })}</strong></span>
        </div>
        {ohlc?.stats ? (
          <div className="text-[11px] text-slate-500">
            {tri(locale, "52S:", "52W:", "52S :")} <strong>{fmt(ohlc.stats.low_52w)}</strong> – <strong>{fmt(ohlc.stats.high_52w)}</strong>
          </div>
        ) : null}
      </div>

      {/* SVG Canvas */}
      <svg
        viewBox={`0 0 ${w} ${h}`}
        className={`h-52 w-full select-none overflow-visible ${drawTool !== "none" ? "cursor-crosshair" : ""}`}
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
              fill={b.close >= b.open ? "#a7f3d0" : "#fecdd3"}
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
                  <line x1={x} y1={yHigh} x2={x} y2={yLow} stroke={color} strokeWidth="1.4" />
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
          <line
            x1={toX(hoveredIdx)}
            y1={padTop}
            x2={toX(hoveredIdx)}
            y2={padTop + plotH}
            stroke="#0B2265"
            strokeOpacity="0.35"
            strokeDasharray="2 2"
          />
        ) : null}

        {/* Ferramentas de Desenho Técnico (Sprint 5): Suportes/Resistências & Linhas de Tendência */}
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
          const sliceOffset = allBars.length - bars.length;
          const fullIdx1 = allBars.findIndex((b) => b.date === tl.date1);
          const fullIdx2 = allBars.findIndex((b) => b.date === tl.date2);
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

      <div className="flex justify-between text-[10px] text-slate-400">
        <span>{bars[0]?.date}</span>
        <span>{bars[Math.floor(bars.length / 2)]?.date}</span>
        <span>{bars[bars.length - 1]?.date}</span>
      </div>
    </div>
  );
}
