"use client";

import { useMemo, useState } from "react";
import { ArrowDownRight, ArrowUpRight, Layers } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { ProprietaryMarketIndex } from "@/lib/types/markets";

type IndexHorizon = "5S" | "30S" | "1M" | "MAX";

export function ProprietaryIndicesExplorer({ indices }: { indices: ProprietaryMarketIndex[] }) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [selectedCode, setSelectedCode] = useState<string>(indices[0]?.code ?? "iVAB-AO");
  const [horizon, setHorizon] = useState<IndexHorizon>("30S");

  const active = useMemo(
    () => indices.find((ix) => ix.code === selectedCode) ?? indices[0],
    [indices, selectedCode],
  );

  const sliced = useMemo(() => {
    const s = active?.series ?? [];
    if (horizon === "5S") return s.slice(-5);
    if (horizon === "1M") return s.slice(-22);
    if (horizon === "30S") return s.slice(-30);
    return s;
  }, [active, horizon]);

  if (!active || sliced.length < 2) return null;

  const vals = sliced.map((p) => p.value);
  const firstV = sliced[0]!.value;
  const lastV = sliced[sliced.length - 1]!.value;
  const minV = Math.min(...vals);
  const maxV = Math.max(...vals);
  const span = Math.max(maxV - minV, 0.01);
  const periodChangePct = firstV > 0 ? ((lastV / firstV) - 1) * 100 : 0;

  const w = 680;
  const h = 175;
  const padX = 16;
  const padY = 18;
  const coords = sliced.map((p, idx) => ({
    x: padX + (idx / Math.max(sliced.length - 1, 1)) * (w - padX * 2),
    y: h - padY - ((p.value - minV) / span) * (h - padY * 2),
    ...p,
  }));
  const pathD = coords.map((c, i) => `${i === 0 ? "M" : "L"}${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
  const areaD = `${pathD} L${coords[coords.length - 1]!.x.toFixed(1)},${h - padY} L${coords[0]!.x.toFixed(1)},${h - padY} Z`;

  const activeTitle =
    locale === "en" ? active.name_en : locale === "fr" ? active.name_fr : active.name_pt;

  return (
    <Card className="border-slate-200 bg-white p-5 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Layers className="h-4 w-4 text-[#0B2265]" />
            <span className="text-xs font-bold uppercase tracking-wider text-[#047857]">
              {t3("Família de Índices Proprietários iViabilizA+ (Base 1.000)", "Proprietary iViabilizA+ Index Suite (Base 1,000)", "Famille d'Indices Propriétaires iViabilizA+ (Base 1 000)")}
            </span>
          </div>
          <h3 className="mt-1 text-lg font-bold text-[#0a1a2e]">{activeTitle}</h3>
        </div>
        <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-0.5">
          {(["5S", "1M", "30S", "MAX"] as IndexHorizon[]).map((hz) => (
            <button
              key={hz}
              type="button"
              onClick={() => setHorizon(hz)}
              className={`rounded-lg px-2.5 py-1 text-xs font-bold transition ${
                horizon === hz ? "bg-[#0B2265] text-white" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              {hz === "MAX" ? t3("Base", "Base", "Base") : hz}
            </button>
          ))}
        </div>
      </div>

      {/* Index Selector Cards */}
      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
        {indices.map((ix) => {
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
              <p className={`text-[11px] font-semibold ${isSel ? "text-emerald-300" : pos ? "text-emerald-700" : "text-rose-600"}`}>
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
          <p className="text-slate-500">{t3("Último Nível", "Last Level", "Dernier Niveau")}</p>
          <p className="mt-0.5 font-mono text-base font-bold text-[#0B2265]">
            {lastV.toLocaleString(intlLocale, { minimumFractionDigits: 2 })} pts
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
          <svg viewBox={`0 0 ${w} ${h}`} className="h-44 w-full overflow-visible">
            <defs>
              <linearGradient id="idxAreaGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#047857" stopOpacity="0.28" />
                <stop offset="100%" stopColor="#047857" stopOpacity="0.02" />
              </linearGradient>
            </defs>
            <path d={areaD} fill="url(#idxAreaGrad)" />
            <path d={pathD} fill="none" stroke="#047857" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
            <circle
              cx={coords[coords.length - 1]!.x}
              cy={coords[coords.length - 1]!.y}
              r="4"
              fill="#F5A623"
              stroke="#047857"
              strokeWidth="1.5"
            />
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
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                    <div
                      className="h-full rounded-full bg-[#0B2265]"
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
    </Card>
  );
}
