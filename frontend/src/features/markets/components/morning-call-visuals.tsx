"use client";

import { safeFixed } from "@/lib/utils/number-format";
import {
  computeWindowDelta,
  sliceHistoryWindow,
  type HistoryWindow,
} from "@/features/markets/lib/morning-call-helpers";

export function DeltaPill({ value }: { value: number | null | undefined }) {
  if (value === null || value === undefined || !Number.isFinite(value)) return null;
  const pos = value > 0;
  const neg = value < 0;
  const cls = pos
    ? "bg-emerald-950/60 text-emerald-400 border-emerald-500/35"
    : neg
      ? "bg-red-950/60 text-red-400 border-red-500/35"
      : "bg-white/[0.06] text-[#B4BEB9] border-white/[0.10]";
  const sign = pos ? "+" : "";
  return (
    <span className={`inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums ${cls}`}>
      {pos ? <span aria-hidden className="text-[8px] leading-none">▲</span> : null}
      {neg ? <span aria-hidden className="text-[8px] leading-none">▼</span> : null}
      {sign}{safeFixed(value, 2)}%
    </span>
  );
}

/**
 * Mini gráfico de tendência vivo estilo Yahoo Finance (3D / 7D / 1M).
 * Desenha progressivamente o histórico real até ao estado actual do indicador.
 */
export function MiniTrendSparkline({
  series,
  windowKey,
  delta,
  seed = 1,
  replayTick = 0,
}: {
  series?: Array<{ label: string; value: number }>;
  windowKey: HistoryWindow;
  delta?: number | null;
  seed?: number;
  replayTick?: number;
}) {
  const sliced = sliceHistoryWindow(series, windowKey);
  const effDelta = computeWindowDelta(sliced, delta);
  const val = effDelta ?? 0;
  const isUp = val > 0.005;
  const isDown = val < -0.005;
  const stroke = isUp ? "#34D399" : isDown ? "#F87171" : "#6EE7B7";
  const fillTop = isUp
    ? "rgba(16, 185, 129, 0.34)"
    : isDown
      ? "rgba(239, 68, 68, 0.32)"
      : "rgba(110, 231, 183, 0.20)";
  const gradId = `mcSpark-${seed}-${windowKey}-${isUp ? "u" : isDown ? "d" : "n"}`;

  let ys: number[];
  if (sliced.length >= 2) {
    const vals = sliced.map((p) => p.value);
    const minV = Math.min(...vals);
    const maxV = Math.max(...vals);
    const span = maxV - minV;
    ys =
      span > 1e-9
        ? vals.map((v) => 25 - ((v - minV) / span) * 20)
        : vals.map(() => 15.5);
  } else {
    ys = isUp
      ? [24, 21, 18, 15, 11, 7]
      : isDown
        ? [7, 10, 14, 17, 21, 24]
        : [15.5, 15.5, 15.5, 15.5, 15.5, 15.5];
  }

  const stepX = 76 / Math.max(1, ys.length - 1);
  const coords = ys.map((y, i) => ({ x: 2 + i * stepX, y }));
  const linePts = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
  const areaPts = `2,28 ${linePts} 78,28`;
  const last = coords[coords.length - 1];

  return (
    <div className="flex shrink-0 flex-col items-end gap-0.5">
      <svg
        key={`${seed}-${windowKey}-${sliced.length}-${replayTick}`}
        viewBox="0 0 82 30"
        className="h-8 w-[84px] shrink-0"
        aria-hidden
      >
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={fillTop} />
            <stop offset="100%" stopColor="rgba(0,0,0,0)" />
          </linearGradient>
        </defs>
        <line
          x1="2"
          y1="26"
          x2="78"
          y2="26"
          stroke="rgba(255,255,255,0.12)"
          strokeDasharray="2 2"
          strokeWidth="0.8"
        />
        <polygon points={areaPts} fill={`url(#${gradId})`} className="va-spark-area-live" />
        <polyline
          fill="none"
          stroke={stroke}
          strokeWidth="1.7"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={linePts}
          className="va-spark-path-live"
        />
        <circle cx={last.x} cy={last.y} r="2.4" fill={stroke} />
      </svg>
      <span className="font-mono text-[8px] font-semibold uppercase tracking-[0.12em] text-[#7D968C]">
        {windowKey}
        {sliced.length >= 2 && sliced[0].label ? ` · ${sliced[0].label}→${sliced[sliced.length - 1].label}` : ""}
      </span>
    </div>
  );
}

/**
 * Fundo dinâmico Preto-Esmeralda com elementos financeiros desfocados em rotação infinita
 * e linhas de mercado contínuas para sensação real de profundidade sob os cards Liquid Glass 2.0.
 */
export function MorningCallAmbientDepth() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-gradient-to-br from-[#030806] via-[#06130E] to-[#030907]">
      {/* Infinite Rotating Blurred Emerald Depth Layers */}
      <div className="va-mc-orbit-slow absolute left-1/2 top-1/2 -ml-[460px] -mt-[460px] h-[920px] w-[920px] opacity-65">
        <div className="absolute left-[10%] top-[14%] h-[360px] w-[360px] rounded-full bg-[#047857]/28 blur-[80px]" />
        <div className="absolute bottom-[12%] right-[14%] h-[320px] w-[320px] rounded-full bg-[#065F46]/32 blur-[90px]" />
        <div className="absolute right-[24%] top-[22%] h-[180px] w-[180px] rounded-full bg-[#059669]/20 blur-[64px]" />
      </div>

      <div className="va-mc-orbit-reverse absolute left-1/2 top-1/2 -ml-[340px] -mt-[340px] h-[680px] w-[680px] opacity-55">
        <div className="absolute left-[18%] bottom-[16%] h-[240px] w-[240px] rounded-full bg-[#047857]/25 blur-[70px]" />
        <div className="absolute right-[10%] top-[36%] h-[220px] w-[220px] rounded-full bg-[#0D9488]/16 blur-[75px]" />
      </div>

      {/* Subtle Financial Grid + Animated Flowing Market Lines */}
      <svg viewBox="0 0 1440 900" preserveAspectRatio="none" className="absolute inset-0 h-full w-full opacity-55">
        {/* Hairline institutional grid */}
        <g stroke="rgba(110, 231, 183, 0.045)" strokeWidth="1">
          <line x1="0" y1="180" x2="1440" y2="180" />
          <line x1="0" y1="360" x2="1440" y2="360" />
          <line x1="0" y1="540" x2="1440" y2="540" />
          <line x1="0" y1="720" x2="1440" y2="720" />
          <line x1="288" y1="0" x2="288" y2="900" />
          <line x1="576" y1="0" x2="576" y2="900" />
          <line x1="864" y1="0" x2="864" y2="900" />
          <line x1="1152" y1="0" x2="1152" y2="900" />
        </g>

        {/* Static faint market curves */}
        <path
          d="M-40 610 C 160 560, 240 490, 420 515 C 600 540, 720 420, 920 445 C 1120 470, 1260 350, 1480 320"
          fill="none"
          stroke="rgba(4, 120, 87, 0.22)"
          strokeWidth="1.4"
        />
        <path
          d="M-40 730 C 180 700, 320 620, 520 640 C 720 660, 860 540, 1080 560 C 1240 575, 1340 490, 1480 460"
          fill="none"
          stroke="rgba(5, 150, 105, 0.16)"
          strokeWidth="1.2"
        />
        <path
          d="M-40 310 C 200 280, 360 340, 560 270 C 760 200, 960 260, 1180 210 C 1300 180, 1380 150, 1480 140"
          fill="none"
          stroke="rgba(110, 231, 183, 0.10)"
          strokeWidth="1"
        />

        {/* Luminous Moving Signal Streams */}
        <path
          d="M-40 610 C 160 560, 240 490, 420 515 C 600 540, 720 420, 920 445 C 1120 470, 1260 350, 1480 320"
          fill="none"
          stroke="rgba(110, 231, 183, 0.55)"
          strokeWidth="2"
          strokeLinecap="round"
          className="va-mc-line-stream"
        />
        <path
          d="M-40 310 C 200 280, 360 340, 560 270 C 760 200, 960 260, 1180 210 C 1300 180, 1380 150, 1480 140"
          fill="none"
          stroke="rgba(5, 150, 105, 0.45)"
          strokeWidth="1.6"
          strokeLinecap="round"
          className="va-mc-line-stream-slow"
        />
      </svg>
    </div>
  );
}
