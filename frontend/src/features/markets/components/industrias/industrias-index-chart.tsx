"use client";

import { useMemo, useState } from "react";

import type { IndustriasSeriesRow } from "@/lib/api/industrias-api";

interface IndustriasIndexChartProps {
  series: IndustriasSeriesRow[];
  baseLabel?: string;
}

const SERIES_META = [
  { key: "indice_geral", label: "Índice Geral (100%)", color: "#0f2b46", width: 2.5, dash: undefined },
  { key: "indice_primario", label: "Primário (45%)", color: "#059669", width: 1.75, dash: undefined },
  { key: "indice_secundario", label: "Secundário (30%)", color: "#d97706", width: 1.75, dash: undefined },
  { key: "indice_terciario", label: "Terciário (25%)", color: "#475569", width: 1.75, dash: "5 3" },
] as const;

type SeriesKey = (typeof SERIES_META)[number]["key"];

export function IndustriasIndexChart({ series, baseLabel = "2027-01" }: IndustriasIndexChartProps) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const [hidden, setHidden] = useState<Partial<Record<SeriesKey, boolean>>>({});

  const W = 840;
  const H = 290;
  const PAD = { top: 20, right: 20, bottom: 34, left: 52 };
  const plotW = W - PAD.left - PAD.right;
  const plotH = H - PAD.top - PAD.bottom;

  const { minY, maxY, yTicks } = useMemo(() => {
    const vals: number[] = [100];
    for (const r of series) {
      for (const m of SERIES_META) {
        if (hidden[m.key]) continue;
        const v = r[m.key];
        if (typeof v === "number" && Number.isFinite(v)) vals.push(v);
      }
    }
    const rawMin = Math.min(...vals);
    const rawMax = Math.max(...vals);
    const span = Math.max(rawMax - rawMin, 2);
    const pad = span * 0.12;
    const lo = rawMin - pad;
    const hi = rawMax + pad;
    const ticks = Array.from({ length: 5 }, (_, i) => lo + ((hi - lo) * i) / 4);
    return { minY: lo, maxY: hi, yTicks: ticks };
  }, [series, hidden]);

  if (!series.length) {
    return (
      <div className="flex h-64 items-center justify-center rounded-xl border border-dashed border-zinc-200 bg-zinc-50 text-sm text-zinc-500">
        Sem pontos diários para apresentar.
      </div>
    );
  }

  const xOf = (idx: number) =>
    series.length === 1 ? PAD.left + plotW / 2 : PAD.left + (idx / (series.length - 1)) * plotW;
  const yOf = (val: number) =>
    PAD.top + (1 - (val - minY) / Math.max(maxY - minY, 1e-6)) * plotH;

  const activeIdx = hoverIdx !== null && hoverIdx >= 0 && hoverIdx < series.length ? hoverIdx : series.length - 1;
  const activeRow = series[activeIdx];
  const baseY = yOf(100);
  const labelStep = Math.max(1, Math.ceil(series.length / 8));

  return (
    <div className="space-y-3">
      {/* Barra de leitura dinâmica & legenda interactiva */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          {SERIES_META.map((m) => {
            const isHidden = Boolean(hidden[m.key]);
            const v = activeRow?.[m.key];
            return (
              <button
                key={m.key}
                type="button"
                onClick={() => setHidden((prev) => ({ ...prev, [m.key]: !prev[m.key] }))}
                className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 font-medium transition-colors ${
                  isHidden
                    ? "border-zinc-200 bg-zinc-50 text-zinc-400 line-through"
                    : "border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-50"
                }`}
              >
                <span className="h-2 w-2 rounded-full" style={{ backgroundColor: m.color }} />
                <span>{m.label}</span>
                <span className="font-mono font-semibold tabular-nums text-zinc-900">
                  {typeof v === "number" ? v.toFixed(2) : "—"}
                </span>
              </button>
            );
          })}
        </div>
        <span className="font-mono text-[11px] font-medium text-zinc-500">
          {activeRow?.data}
        </span>
      </div>

      {/* Gráfico SVG responsivo */}
      <div className="w-full overflow-x-auto">
        <svg
          viewBox={`0 0 ${W} ${H}`}
          className="h-[290px] w-full min-w-[540px]"
          onMouseLeave={() => setHoverIdx(null)}
          role="img"
          aria-label="Série temporal Viabiliza+Indústrias"
        >
          {/* Grelha horizontal e eixo Y */}
          {yTicks.map((t, i) => {
            const y = yOf(t);
            return (
              <g key={i}>
                <line x1={PAD.left} y1={y} x2={W - PAD.right} y2={y} stroke="#e4e4e7" strokeDasharray="3 3" />
                <text x={PAD.left - 8} y={y + 4} textAnchor="end" fontSize="10" fill="#71717a" fontFamily="monospace">
                  {t.toFixed(1)}
                </text>
              </g>
            );
          })}

          {/* Linha de referência Base 2027-01 = 100 */}
          {baseY >= PAD.top && baseY <= H - PAD.bottom ? (
            <g>
              <line
                x1={PAD.left}
                y1={baseY}
                x2={W - PAD.right}
                y2={baseY}
                stroke="#64748b"
                strokeWidth="1"
                strokeDasharray="4 4"
              />
              <text
                x={W - PAD.right - 2}
                y={baseY - 5}
                textAnchor="end"
                fontSize="10"
                fill="#475569"
                fontWeight="600"
              >
                Base {baseLabel} = 100
              </text>
            </g>
          ) : null}

          {/* Eixo X */}
          {series.map((r, i) => {
            if (i % labelStep !== 0 && i !== series.length - 1) return null;
            return (
              <text
                key={r.data}
                x={xOf(i)}
                y={H - 12}
                textAnchor="middle"
                fontSize="10"
                fill="#71717a"
                fontFamily="monospace"
              >
                {r.data.slice(5)}
              </text>
            );
          })}

          {/* Crosshair de hover */}
          {hoverIdx !== null ? (
            <line
              x1={xOf(hoverIdx)}
              y1={PAD.top}
              x2={xOf(hoverIdx)}
              y2={H - PAD.bottom}
              stroke="#94a3b8"
              strokeWidth="1"
              strokeDasharray="2 2"
            />
          ) : null}

          {/* Linhas das 4 séries */}
          {SERIES_META.map((m) => {
            if (hidden[m.key]) return null;
            const pts: string[] = [];
            series.forEach((r, i) => {
              const v = r[m.key];
              if (typeof v === "number" && Number.isFinite(v)) {
                pts.push(`${pts.length === 0 ? "M" : "L"}${xOf(i).toFixed(1)},${yOf(v).toFixed(1)}`);
              }
            });
            if (!pts.length) return null;
            return (
              <path
                key={m.key}
                d={pts.join(" ")}
                fill="none"
                stroke={m.color}
                strokeWidth={m.width}
                strokeDasharray={m.dash}
                strokeLinejoin="round"
                strokeLinecap="round"
              />
            );
          })}

          {/* Pontos no dia activo */}
          {SERIES_META.map((m) => {
            if (hidden[m.key]) return null;
            const v = activeRow?.[m.key];
            if (typeof v !== "number" || !Number.isFinite(v)) return null;
            return (
              <circle
                key={`${m.key}-dot`}
                cx={xOf(activeIdx)}
                cy={yOf(v)}
                r={3.5}
                fill="#ffffff"
                stroke={m.color}
                strokeWidth={2}
              />
            );
          })}

          {/* Áreas invisíveis de hover por coluna */}
          {series.map((r, i) => {
            const colW = series.length > 1 ? plotW / (series.length - 1) : plotW;
            const x = xOf(i) - colW / 2;
            return (
              <rect
                key={`hit-${r.data}`}
                x={Math.max(PAD.left, x)}
                y={PAD.top}
                width={colW}
                height={plotH}
                fill="transparent"
                onMouseEnter={() => setHoverIdx(i)}
              />
            );
          })}
        </svg>
      </div>
    </div>
  );
}
