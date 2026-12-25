"use client";

import { useEffect, useMemo, useState } from "react";
import { ArrowDownRight, ArrowUpRight, BookOpen, Download, Layers, Loader2, Pause, Play, RotateCcw, X } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { marketsApi } from "@/lib/api/markets-api";
import type { IvabMethodologySpec, MarketChartHorizon, ProprietaryMarketIndex } from "@/lib/types/markets";

const INDEX_HORIZONS: Array<{ id: MarketChartHorizon; pt: string; en: string; fr: string }> = [
  { id: "5S", pt: "5S", en: "5D", fr: "5J" },
  { id: "1M", pt: "1M", en: "1M", fr: "1M" },
  { id: "60S", pt: "3M", en: "3M", fr: "3M" },
  { id: "6M", pt: "6M", en: "6M", fr: "6M" },
  { id: "1A", pt: "1A", en: "1Y", fr: "1A" },
  { id: "YTD", pt: "YTD", en: "YTD", fr: "YTD" },
  { id: "MAX_IPO", pt: "Desde 2022", en: "Since 2022", fr: "Depuis 2022" },
];

export function ProprietaryIndicesExplorer({
  indices,
  isPublic = false,
}: {
  indices: ProprietaryMarketIndex[];
  isPublic?: boolean;
}) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [selectedCode, setSelectedCode] = useState<string>(indices[0]?.code ?? "iVAB-AO");
  const [horizon, setHorizon] = useState<MarketChartHorizon>("60S");
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const [remoteByHorizon, setRemoteByHorizon] = useState<Record<string, ProprietaryMarketIndex[]>>({});
  const [loadingHz, setLoadingHz] = useState(false);

  // Replay vivo & animação draw-in
  const [isReplaying, setIsReplaying] = useState(false);
  const [replayCursor, setReplayCursor] = useState<number | null>(null);
  const [drawBurst, setDrawBurst] = useState(0);
  const [showMethodology, setShowMethodology] = useState(false);
  const [methodology, setMethodology] = useState<IvabMethodologySpec | null>(null);

  function openMethodology() {
    setShowMethodology(true);
    if (!methodology) {
      marketsApi.getPublicMethodology().then(setMethodology).catch(() => {});
    }
  }

  const isRemoteHorizon = horizon === "6M" || horizon === "1A" || horizon === "YTD" || horizon === "MAX_IPO";

  useEffect(() => {
    setIsReplaying(false);
    setReplayCursor(null);
    setHoveredIdx(null);
    setDrawBurst((n) => n + 1);
  }, [selectedCode, horizon]);

  useEffect(() => {
    if (!isRemoteHorizon) return;
    if (remoteByHorizon[horizon]) return;

    let active = true;
    setLoadingHz(true);
    const fetcher = isPublic ? marketsApi.getPublicIndices(horizon) : marketsApi.getIndices(horizon);
    fetcher
      .then((res) => {
        if (!active || !res?.indices?.length) return;
        setRemoteByHorizon((prev) => ({ ...prev, [horizon]: res.indices }));
        setDrawBurst((n) => n + 1);
      })
      .catch(() => {
        /* fallback gracioso para dataset base */
      })
      .finally(() => {
        if (active) setLoadingHz(false);
      });

    return () => {
      active = false;
    };
  }, [isRemoteHorizon, horizon, isPublic, remoteByHorizon]);

  const activeIndices = remoteByHorizon[horizon] ?? indices;

  const active = useMemo(
    () => activeIndices.find((ix) => ix.code === selectedCode) ?? activeIndices[0],
    [activeIndices, selectedCode],
  );

  const fullSliced = useMemo(() => {
    if (remoteByHorizon[horizon]) {
      return active?.series ?? [];
    }
    const s = active?.series ?? [];
    if (horizon === "5S") return s.slice(-5);
    if (horizon === "1M") return s.slice(-22);
    return s;
  }, [active, horizon, remoteByHorizon]);

  useEffect(() => {
    if (!isReplaying) return;
    const total = fullSliced.length;
    if (total < 2) {
      setIsReplaying(false);
      return;
    }
    const id = setInterval(() => {
      setReplayCursor((prev) => {
        const next = (prev ?? 2) + 1;
        if (next >= total) {
          setIsReplaying(false);
          return null;
        }
        return next;
      });
    }, 110);
    return () => clearInterval(id);
  }, [isReplaying, fullSliced.length]);

  const sliced = useMemo(() => {
    if (replayCursor != null && replayCursor >= 2 && replayCursor < fullSliced.length) {
      return fullSliced.slice(0, replayCursor);
    }
    return fullSliced;
  }, [fullSliced, replayCursor]);

  if (!active || sliced.length < 2) return null;

  const vals = sliced.map((p) => p.value);
  const firstV = sliced[0]!.value;
  const lastV = sliced[sliced.length - 1]!.value;
  const minV = Math.min(...vals);
  const maxV = Math.max(...vals);
  const span = Math.max(maxV - minV, 0.01);
  const periodChangePct = firstV > 0 ? ((lastV / firstV) - 1) * 100 : 0;

  const w = 680;
  const h = 180;
  const padX = 16;
  const padY = 18;
  const coords = sliced.map((p, idx) => ({
    x: padX + (idx / Math.max(sliced.length - 1, 1)) * (w - padX * 2),
    y: h - padY - ((p.value - minV) / span) * (h - padY * 2),
    ...p,
  }));
  const pathD = coords.map((c, i) => `${i === 0 ? "M" : "L"}${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
  const areaD = `${pathD} L${coords[coords.length - 1]!.x.toFixed(1)},${h - padY} L${coords[0]!.x.toFixed(1)},${h - padY} Z`;

  const activePoint = hoveredIdx != null && coords[hoveredIdx] ? coords[hoveredIdx]! : coords[coords.length - 1]!;
  const lastCoord = coords[coords.length - 1]!;
  const activeTitle =
    locale === "en" ? active.name_en : locale === "fr" ? active.name_fr : active.name_pt;

  function toggleReplay() {
    if (isReplaying) {
      setIsReplaying(false);
      return;
    }
    if (replayCursor == null || replayCursor >= fullSliced.length) {
      setReplayCursor(2);
    }
    setIsReplaying(true);
  }

  return (
    <Card variant="panel" className="p-5 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Layers className="h-4 w-4 text-[#0B2265]" />
            <span className="text-xs font-bold uppercase tracking-wider text-[#047857]">
              {t3("Família de Índices Proprietários iViabilizA+ (Base 1.000)", "Proprietary iViabilizA+ Index Suite (Base 1,000)", "Famille d'Indices Propriétaires iViabilizA+ (Base 1 000)")}
            </span>
            {loadingHz ? <Loader2 className="h-3.5 w-3.5 animate-spin text-[#0B2265]" /> : null}
            <button
              type="button"
              onClick={openMethodology}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-0.5 text-[11px] font-bold text-[#0B2265] transition hover:border-[#0B2265] hover:bg-slate-50"
            >
              <BookOpen className="h-3 w-3" />
              {t3("Metodologia Oficial iVAB", "Official iVAB Methodology", "Méthodologie Officielle iVAB")}
            </button>
          </div>
          <h3 className="mt-1 text-lg font-bold text-[#0a1a2e]">{activeTitle}</h3>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex items-center rounded-xl border border-emerald-200 bg-emerald-50/70 p-0.5">
            <button
              type="button"
              onClick={toggleReplay}
              className={`inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] font-bold transition ${
                isReplaying ? "bg-emerald-700 text-white" : "text-emerald-800 hover:bg-emerald-100"
              }`}
            >
              {isReplaying ? <Pause className="h-3 w-3" /> : <Play className="h-3 w-3" />}
              Replay
            </button>
            {replayCursor != null ? (
              <button
                type="button"
                onClick={() => {
                  setIsReplaying(false);
                  setReplayCursor(null);
                }}
                className="px-1.5 text-emerald-700 hover:text-emerald-950"
                title={t3("Repor série completa", "Reset full index", "Réinitialiser")}
              >
                <RotateCcw className="h-3 w-3" />
              </button>
            ) : null}
          </div>

          <div className="inline-flex flex-wrap rounded-xl border border-slate-200 bg-slate-100 p-0.5">
            {INDEX_HORIZONS.map((hz) => (
              <button
                key={hz.id}
                type="button"
                onClick={() => setHorizon(hz.id)}
                className={`rounded-lg px-2 py-1 text-[11px] font-bold transition ${
                  horizon === hz.id ? "bg-[#0B2265] text-white" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {t3(hz.pt, hz.en, hz.fr)}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Index Selector Cards */}
      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
        {activeIndices.map((ix) => {
          const isSel = ix.code === active.code;
          const pos = ix.change_1d_pct >= 0;
          return (
            <button
              key={ix.code}
              type="button"
              onClick={() => setSelectedCode(ix.code)}
              className={`rounded-xl border p-3 text-left transition ${
                isSel
                  ? "border-[#0B2265] bg-[#0B2265] text-white shadow-sm"
                  : "border-slate-200 bg-slate-50/70 text-slate-900 hover:border-slate-300"
              }`}
            >
              <div className="flex items-center justify-between gap-1">
                <span className="text-xs font-extrabold">{ix.code}</span>
                <span className={`text-[10px] font-semibold ${isSel ? "text-amber-300" : "text-slate-500"}`}>
                  {ix.currency}
                </span>
              </div>
              <p className="mt-1 font-mono text-base font-bold tabular-nums">
                {ix.latest_value.toLocaleString(intlLocale, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              </p>
              <p className={`text-[11px] font-semibold ${isSel ? "text-[#6EE7B7]" : pos ? "text-emerald-700" : "text-rose-600"}`}>
                {pos ? "+" : ""}
                {ix.change_1d_pct.toFixed(2)}% {t3("sessão", "1D", "1J")}
              </p>
            </button>
          );
        })}
      </div>

      {/* KPI Summary */}
      <div className="grid gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
          <p className="text-slate-500">{t3("Variação no Período", "Period Return", "Variation Période")}</p>
          <p className={`mt-0.5 text-base font-bold tabular-nums ${periodChangePct >= 0 ? "text-emerald-700" : "text-rose-600"}`}>
            {periodChangePct >= 0 ? <ArrowUpRight className="mr-0.5 inline h-4 w-4" /> : <ArrowDownRight className="mr-0.5 inline h-4 w-4" />}
            {periodChangePct >= 0 ? "+" : ""}
            {periodChangePct.toFixed(2)}%
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
          <p className="text-slate-500">
            {hoveredIdx != null ? activePoint.date : t3("Último Nível", "Last Level", "Dernier Niveau")}
          </p>
          <p className="mt-0.5 font-mono text-base font-bold text-[#0B2265]">
            {activePoint.value.toLocaleString(intlLocale, { minimumFractionDigits: 2 })} pts
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
          <p className="text-slate-500">{t3("Máximo do Período", "Period High", "Plus Haut")}</p>
          <p className="mt-0.5 font-mono text-base font-bold text-slate-900">
            {maxV.toLocaleString(intlLocale, { minimumFractionDigits: 2 })}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
          <p className="text-slate-500">{t3("Mínimo do Período", "Period Low", "Plus Bas")}</p>
          <p className="mt-0.5 font-mono text-base font-bold text-slate-900">
            {minV.toLocaleString(intlLocale, { minimumFractionDigits: 2 })}
          </p>
        </div>
      </div>

      {/* Interactive Chart + Constituents Breakdown */}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 lg:col-span-2">
          <svg
            viewBox={`0 0 ${w} ${h}`}
            className="h-44 w-full select-none overflow-visible"
            onMouseLeave={() => setHoveredIdx(null)}
            onTouchMove={(e) => {
              const t = e.touches[0];
              if (!t) return;
              const rect = e.currentTarget.getBoundingClientRect();
              const sx = ((t.clientX - rect.left) / Math.max(rect.width, 1)) * w;
              const raw = ((sx - padX) / Math.max(w - padX * 2, 1)) * Math.max(coords.length - 1, 1);
              setHoveredIdx(Math.max(0, Math.min(coords.length - 1, Math.round(raw))));
            }}
          >
            <defs>
              <linearGradient id="idxAreaGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#047857" stopOpacity="0.28" />
                <stop offset="100%" stopColor="#047857" stopOpacity="0.02" />
              </linearGradient>
            </defs>

            <g key={`idx-${drawBurst}-${active.code}-${horizon}`} className={isReplaying ? "" : "va-chart-draw"}>
              <path d={areaD} fill="url(#idxAreaGrad)" />
              <path d={pathD} fill="none" stroke="#047857" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
            </g>

            {/* Beacon Pulsar Vivo no último ponto */}
            <circle cx={lastCoord.x} cy={lastCoord.y} r="5.5" fill="#047857" opacity="0.45" className="va-beacon-ring" />
            <circle
              cx={lastCoord.x}
              cy={lastCoord.y}
              r="4"
              fill="#F5A623"
              stroke="#047857"
              strokeWidth="1.5"
            />

            {/* Hover Crosshair & Tooltip */}
            {coords.map((c, idx) => {
              const colW = (w - padX * 2) / Math.max(coords.length - 1, 1);
              return (
                <rect
                  key={`ih-${c.date}-${idx}`}
                  x={c.x - colW / 2}
                  y={0}
                  width={colW}
                  height={h}
                  fill="transparent"
                  onMouseEnter={() => setHoveredIdx(idx)}
                />
              );
            })}
            {hoveredIdx != null && coords[hoveredIdx] ? (
              <g>
                <line
                  x1={coords[hoveredIdx]!.x}
                  y1={padY}
                  x2={coords[hoveredIdx]!.x}
                  y2={h - padY}
                  stroke="#0B2265"
                  strokeOpacity="0.35"
                  strokeDasharray="2 2"
                />
                <circle
                  cx={coords[hoveredIdx]!.x}
                  cy={coords[hoveredIdx]!.y}
                  r="4.2"
                  fill="#0B2265"
                  stroke="#ffffff"
                  strokeWidth="1.5"
                />
              </g>
            ) : null}
          </svg>
          <div className="mt-1 flex justify-between text-[10px] text-slate-400">
            <span>{sliced[0]?.date}</span>
            <span>{sliced[Math.floor(sliced.length / 2)]?.date}</span>
            <span>{sliced[sliced.length - 1]?.date}</span>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="font-bold text-[#0a1a2e]">
              {active.code === "iVAB-OT"
                ? t3("Cesta Dívida Soberana", "Sovereign Debt Basket", "Panier Dette Souveraine")
                : t3("Pesos dos Constituintes", "Constituent Weights", "Pondérations")}
            </span>
            <Badge variant="info">{active.cap_pct ? `Cap ${active.cap_pct}%` : "Total Cap"}</Badge>
          </div>

          {active.weights && active.weights.length > 0 ? (
            <div className="space-y-2 max-h-40 overflow-y-auto pr-1">
              {active.weights.slice(0, 8).map((wt) => (
                <div key={wt.ticker} className="space-y-0.5">
                  <div className="flex justify-between text-[11px]">
                    <span className="font-bold text-[#0B2265]">{wt.ticker}</span>
                    <span className="font-mono text-slate-700">
                      {wt.effective_weight_pct.toFixed(1)}%
                      {wt.raw_weight_pct !== wt.effective_weight_pct ? ` (${wt.raw_weight_pct.toFixed(0)}%)` : ""}
                    </span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200/40">
                    <div
                      className="h-full rounded-full bg-blue-600"
                      style={{ width: `${Math.min(wt.effective_weight_pct, 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-[11px] text-slate-600 leading-relaxed">
              {t3(
                `${active.constituents_count} títulos soberanos BODIVA (BT & OT-NR AOA) com yield médio ponderado de ${active.avg_yield_pct?.toFixed(2) ?? "18.8"}%.`,
                `${active.constituents_count} BODIVA sovereign securities (BT & OT-NR AOA) with ${active.avg_yield_pct?.toFixed(2) ?? "18.8"}% average yield.`,
                `${active.constituents_count} titres souverains BODIVA avec taux moyen de ${active.avg_yield_pct?.toFixed(2) ?? "18.8"}%.`,
              )}
            </p>
          )}
        </div>
      </div>

      {showMethodology ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm">
          <div className="va-modal-surface max-h-[88vh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-slate-200 bg-white/90 backdrop-blur-xl p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-4 border-b border-slate-200 pb-3">
              <div>
                <p className="text-[11px] font-bold uppercase tracking-wider text-emerald-700">
                  {methodology?.document_id ?? "VAB-MKT-METH-iVAB-2026.1"} · Base 1.000 ({methodology?.base_date ?? "2022-01-03"})
                </p>
                <h4 className="mt-0.5 text-lg font-bold text-[#0a1a2e]">
                  {methodology
                    ? t3(methodology.title_pt, methodology.title_en, methodology.title_fr)
                    : t3("Metodologia Oficial dos Índices iVAB", "Official iVAB Index Methodology", "Méthodologie Officielle iVAB")}
                </h4>
              </div>
              <button
                type="button"
                onClick={() => setShowMethodology(false)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
                aria-label="Close"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {methodology ? (
              <div className="mt-4 space-y-4 text-xs text-slate-700">
                <p className="leading-relaxed">
                  {t3(methodology.summary_pt, methodology.summary_en, methodology.summary_fr)}
                </p>

                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <p className="font-bold text-[#0B2265]">{methodology.calculation_principles.formula_name}</p>
                    <p className="mt-1 font-mono text-[11px] text-slate-800">{methodology.calculation_principles.formula_expr}</p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <p className="font-bold text-[#0B2265]">{t3("Política Cambial (USD vs AOA)", "FX Policy (USD vs AOA)", "Politique de Change")}</p>
                    <p className="mt-1 leading-relaxed">
                      {t3(
                        methodology.calculation_principles.fx_policy_pt,
                        methodology.calculation_principles.fx_policy_en,
                        methodology.calculation_principles.fx_policy_fr,
                      )}
                    </p>
                  </div>
                </div>

                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-xl border border-slate-200 p-3">
                    <p className="font-bold text-slate-900">{t3("Dividendos & Eventos Corporativos", "Dividends & Corporate Actions", "Dividendes & Événements")}</p>
                    <p className="mt-1">{t3(methodology.calculation_principles.dividend_treatment_pt, methodology.calculation_principles.dividend_treatment_en, methodology.calculation_principles.dividend_treatment_en)}</p>
                  </div>
                  <div className="rounded-xl border border-slate-200 p-3">
                    <p className="font-bold text-slate-900">{t3("Rebalanceamento & Governança", "Rebalancing & Governance", "Rééquilibrage & Gouvernance")}</p>
                    <p className="mt-1">{t3(methodology.calculation_principles.rebalance_schedule_pt, methodology.calculation_principles.rebalance_schedule_en, methodology.calculation_principles.rebalance_schedule_en)}</p>
                  </div>
                </div>

                <div className="overflow-x-auto rounded-xl border border-slate-200">
                  <table className="w-full border-collapse text-left text-[11px]">
                    <thead>
                      <tr className="border-b border-slate-200 bg-slate-100 font-bold text-slate-700">
                        <th className="p-2">{t3("Índice", "Index", "Indice")}</th>
                        <th className="p-2">{t3("Moeda", "CCY", "Devise")}</th>
                        <th className="p-2">{t3("Universo & Ponderação", "Universe & Weighting", "Univers & Pondération")}</th>
                        <th className="p-2">{t3("Retorno", "Return", "Rendement")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {methodology.indices.map((row) => (
                        <tr key={row.code} className="border-b border-slate-100 last:border-0">
                          <td className="p-2 font-bold text-[#0B2265]">{row.code}</td>
                          <td className="p-2 font-mono">{row.currency}</td>
                          <td className="p-2">{t3(row.universe_pt, row.universe_en, row.universe_en)} · {row.weighting}</td>
                          <td className="p-2">{row.return_type}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="flex items-center justify-between pt-1">
                  <span className="text-[11px] text-slate-500">
                    {t3(methodology.calculation_principles.data_governance_pt, methodology.calculation_principles.data_governance_en, methodology.calculation_principles.data_governance_en)}
                  </span>
                  <button
                    type="button"
                    onClick={() => {
                      const blob = new Blob([JSON.stringify(methodology, null, 2)], { type: "application/json" });
                      const u = URL.createObjectURL(blob);
                      const a = document.createElement("a");
                      a.href = u;
                      a.download = `${methodology.document_id}.json`;
                      a.click();
                      URL.revokeObjectURL(u);
                    }}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-[#0B2265] px-3 py-1.5 text-[11px] font-bold text-white hover:opacity-90"
                  >
                    <Download className="h-3.5 w-3.5" />
                    {t3("Descarregar Spec JSON", "Download Spec JSON", "Télécharger Spec")}
                  </button>
                </div>
              </div>
            ) : (
              <div className="py-8 text-center text-xs text-slate-500">
                <Loader2 className="mx-auto mb-2 h-5 w-5 animate-spin text-[#0B2265]" />
                {t3("A carregar especificação metodológica...", "Loading methodology specification...", "Chargement de la méthodologie...")}
              </div>
            )}
          </div>
        </div>
      ) : null}
    </Card>
  );
}
