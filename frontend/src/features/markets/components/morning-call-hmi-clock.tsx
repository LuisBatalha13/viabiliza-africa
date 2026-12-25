"use client";

import { useEffect, useState } from "react";
import { Broadcast } from "@phosphor-icons/react";

interface MorningCallHmiClockProps {
  countdownText: string;
  isLive: boolean;
  label: string;
  scheduleLabel?: string;
}

/**
 * Relógio HMI Sweep com rasto luminoso em Esmeralda Viabiliza+Africa.
 * O ponteiro dos segundos percorre continuamente o mostrador 360°,
 * iluminando os marcadores à medida que passa (zero carnaval, 100% paleta esmeralda/obsidiana).
 */
export function MorningCallHmiClock({
  countdownText,
  isLive,
  label,
  scheduleLabel = "08:00 – 09:15 WAT · LUANDA",
}: MorningCallHmiClockProps) {
  const [angleDeg, setAngleDeg] = useState(() => {
    const d = new Date();
    return (d.getSeconds() + d.getMilliseconds() / 1000) * 6;
  });

  useEffect(() => {
    let rafId = 0;
    const tick = () => {
      const d = new Date();
      const deg = (d.getSeconds() + d.getMilliseconds() / 1000) * 6;
      setAngleDeg(deg);
      rafId = window.requestAnimationFrame(tick);
    };
    rafId = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(rafId);
  }, []);

  const currentSecondIdx = Math.floor(((angleDeg % 360) + 360) % 360 / 6);

  return (
    <div className="relative mx-auto flex h-[264px] w-[264px] items-center justify-center sm:h-[296px] sm:w-[296px]">
      {/* Outer Ambient Emerald Depth Halo */}
      <div
        aria-hidden
        className="pointer-events-none absolute -inset-4 rounded-full opacity-75 blur-2xl"
        style={{
          background:
            "conic-gradient(from " +
            `${(angleDeg - 70).toFixed(1)}deg, transparent 0deg, rgba(4,120,87,0.08) 18deg, rgba(5,150,105,0.42) 55deg, rgba(110,231,183,0.58) 70deg, transparent 74deg)`,
        }}
      />

      {/* Primary HMI Volumetric Conic Sweep Ring (follows live second hand) */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 rounded-full"
        style={{
          background:
            "conic-gradient(from " +
            `${(angleDeg - 82).toFixed(1)}deg, rgba(4,120,87,0.04) 0deg, rgba(4,120,87,0.28) 38deg, rgba(5,150,105,0.72) 68deg, rgba(167,243,208,0.95) 81deg, rgba(255,255,255,0.96) 82.4deg, transparent 84deg)`,
          maskImage: "radial-gradient(circle, transparent 53%, black 55%, black 98%, transparent 100%)",
          WebkitMaskImage: "radial-gradient(circle, transparent 53%, black 55%, black 98%, transparent 100%)",
        }}
      />

      {/* Precision 60-Tick SVG Dial + Sweeping Razor Needle */}
      <svg viewBox="0 0 280 280" className="pointer-events-none absolute inset-0 h-full w-full" aria-hidden>
        {/* Outer Subtle Ring */}
        <circle
          cx="140"
          cy="140"
          r="134"
          fill="none"
          stroke="rgba(110, 231, 183, 0.16)"
          strokeWidth="1"
        />

        {/* 60 Tick Marks — illuminate dynamically as the second hand sweeps past */}
        {Array.from({ length: 60 }).map((_, i) => {
          const isMajor = i % 5 === 0;
          const diff = (currentSecondIdx - i + 60) % 60;
          const lit = diff <= 10;
          const intensity = lit ? Math.max(0.25, 1 - diff / 11) : isMajor ? 0.32 : 0.12;
          const stroke = lit ? `rgba(209, 250, 229, ${intensity.toFixed(2)})` : `rgba(148, 179, 166, ${intensity.toFixed(2)})`;
          const len = isMajor ? 10 : 5;
          return (
            <line
              key={i}
              x1="140"
              y1="10"
              x2="140"
              y2={10 + len}
              stroke={stroke}
              strokeWidth={isMajor ? (lit ? 2.2 : 1.5) : lit ? 1.4 : 0.9}
              strokeLinecap="round"
              transform={`rotate(${i * 6} 140 140)`}
            />
          );
        })}

        {/* Razor-Thin Luminous Second Hand Needle */}
        <g transform={`rotate(${angleDeg.toFixed(2)} 140 140)`}>
          <line
            x1="140"
            y1="82"
            x2="140"
            y2="12"
            stroke="url(#hmiNeedleGrad)"
            strokeWidth="2.4"
            strokeLinecap="round"
          />
          <circle cx="140" cy="14" r="2.6" fill="#ECFDF5" />
        </g>

        <defs>
          <linearGradient id="hmiNeedleGrad" x1="140" y1="82" x2="140" y2="12" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="rgba(167, 243, 208, 0.2)" />
            <stop offset="55%" stopColor="rgba(209, 250, 229, 0.92)" />
            <stop offset="100%" stopColor="#FFFFFF" />
          </linearGradient>
        </defs>
      </svg>

      {/* Inner Deep Obsidian Glass Disc */}
      <div className="relative z-10 flex h-[176px] w-[176px] flex-col items-center justify-center rounded-full border border-[#6EE7B7]/30 bg-[#050C0A]/94 px-4 text-center shadow-[inset_0_1px_0_rgba(255,255,255,0.18),0_0_32px_rgba(0,0,0,0.75)] backdrop-blur-xl sm:h-[196px] sm:w-[196px]">
        <p className="text-[9px] font-semibold uppercase tracking-[0.18em] text-[#9BB0A8]">
          {label}
        </p>

        {isLive ? (
          <div className="mt-2 flex flex-col items-center gap-1.5">
            <Broadcast className="h-9 w-9 text-[#6EE7B7]" weight="duotone" />
            <span className="font-display text-xl font-bold tracking-wider text-white">EM DIRECTO</span>
          </div>
        ) : (
          <p className="mt-1.5 font-mono text-3xl font-light tracking-[-0.03em] tabular-nums text-white sm:text-4xl">
            {countdownText}
          </p>
        )}

        <p className="mt-2.5 font-mono text-[9px] font-semibold tracking-[0.14em] text-[#6EE7B7]">
          {scheduleLabel}
        </p>
      </div>
    </div>
  );
}
