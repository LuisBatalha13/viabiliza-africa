"use client";

import { useCallback, useEffect, useState } from "react";
import { CalendarDays, Landmark, TrendingUp } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardHeader } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { marketsApi } from "@/lib/api/markets-api";
import type { NelsonSiegelYieldResponse } from "@/lib/types/markets";

const CURVE_PRESETS = [
  { country: "AO", currency: "AOA", pt: "Angola (BT / OT-NR AOA)", en: "Angola (BT / OT-NR AOA)", fr: "Angola (BT / OT-NR AOA)" },
  { country: "AO", currency: "USD", pt: "Angola (OT-ME USD)", en: "Angola (OT-ME USD)", fr: "Angola (OT-ME USD)" },
  { country: "ZA", currency: "ZAR", pt: "África do Sul (SAGB ZAR)", en: "South Africa (SAGB ZAR)", fr: "Afrique du Sud (ZAR)" },
  { country: "MZ", currency: "MZN", pt: "Moçambique (OT MZN)", en: "Mozambique (OT MZN)", fr: "Mozambique (OT MZN)" },
  { country: "NA", currency: "NAD", pt: "Namíbia (GC NAD)", en: "Namibia (GC NAD)", fr: "Namibie (GC NAD)" },
];

export function NelsonSiegelPanel() {
  const { locale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [presetIdx, setPresetIdx] = useState(0);
  const [data, setData] = useState<NelsonSiegelYieldResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [hoveredInstCode, setHoveredInstCode] = useState<string | null>(null);

  const activePreset = CURVE_PRESETS[presetIdx] ?? CURVE_PRESETS[0]!;

  const loadCurve = useCallback(async (cc: string, ccy: string) => {
    setLoading(true);
    try {
      const res = await marketsApi.getNelsonSiegelCurve(cc, ccy);
      setData(res);
    } catch {
      // keep previous state gracefully
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCurve(activePreset.country, activePreset.currency);
  }, [loadCurve, activePreset.country, activePreset.currency]);

  if (loading && !data) {
    return <PageLoader layout="section" message={t3("A ajustar curva Nelson-Siegel...", "Fitting Nelson-Siegel curve...", "Ajustement Nelson-Siegel...")} />;
  }

  const ns = data?.nelson_siegel;
  const cal = data?.coupon_calendar;
  const bna = data?.bna_reference_rates;

  const curvePts = ns?.curve_points ?? [];
  const instruments = ns?.instruments ?? [];

  const allYs = [
    ...curvePts.map((c) => c.ns_yield_pct),
    ...instruments.map((i) => i.observed_yield_pct),
  ];
  const minY = allYs.length ? Math.min(...allYs) - 0.8 : 0;
  const maxY = allYs.length ? Math.max(...allYs) + 0.8 : 25;
  const spanY = Math.max(maxY - minY, 0.5);
  const maxMat = Math.max(
    curvePts.length ? curvePts[curvePts.length - 1]!.maturity_years : 12,
    instruments.length ? Math.max(...instruments.map((i) => i.maturity_years)) : 12,
    1,
  );

  const toX = (m: number) => 34 + (m / maxMat) * 586;
  const toY = (y: number) => 145 - ((y - minY) / spanY) * 116;
  const curvePath = curvePts
    .map((pt, i) => `${i === 0 ? "M" : "L"}${toX(pt.maturity_years).toFixed(1)},${toY(pt.ns_yield_pct).toFixed(1)}`)
    .join(" ");

  const maxCalEvents = Math.max(
    ...(cal?.monthly_summary ?? []).map((m) => m.total_events),
    1,
  );

  return (
    <div className="space-y-4">
      {/* BNA Monetary Policy Strip */}
      {bna ? (
        <Card variant="panel" className="p-4">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-teal-700">
              <Landmark className="h-4 w-4 text-[#0B2265]" />
              {bna.central_bank} · {t3("Taxas de Referência & Mercado Monetário", "Policy Rates & Interbank Market", "Taux Directeurs BNA & LUIBOR")}
            </p>
            <span className="text-[11px] text-slate-500">{bna.as_of_date}</span>
          </div>
          <div className="grid gap-2.5 sm:grid-cols-3 lg:grid-cols-6 text-xs">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
              <p className="text-slate-500">{t3("Taxa Básica BNA", "BNA Policy Rate", "Taux Directeur BNA")}</p>
              <p className="mt-0.5 font-mono text-base font-bold text-[#0B2265]">{bna.policy_rate_pct.toFixed(2)}%</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
              <p className="text-slate-500">{t3("Cedência / Absorção", "Lending / Deposit", "Prêt / Dépôt")}</p>
              <p className="mt-0.5 font-mono text-sm font-bold text-slate-800">
                {bna.lending_facility_pct.toFixed(2)}% / {bna.absorption_facility_pct.toFixed(2)}%
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
              <p className="text-slate-500">LUIBOR Overnight</p>
              <p className="mt-0.5 font-mono text-base font-bold text-emerald-700">{bna.luibor_overnight_pct.toFixed(2)}%</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
              <p className="text-slate-500">LUIBOR 3M / 12M</p>
              <p className="mt-0.5 font-mono text-sm font-bold text-slate-800">
                {bna.luibor_3m_pct.toFixed(2)}% / {bna.luibor_12m_pct.toFixed(2)}%
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
              <p className="text-slate-500">USD / AOA · EUR / AOA</p>
              <p className="mt-0.5 font-mono text-sm font-bold text-[#0B2265]">
                {bna.usd_aoa_official.toFixed(2)} · {bna.eur_aoa_official.toFixed(2)}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
              <p className="text-slate-500">{t3("Reservas Brutas", "Gross Reserves", "Réserves Brutes")}</p>
              <p className="mt-0.5 font-mono text-base font-bold text-slate-900">US$ {bna.gross_reserves_usd_bn.toFixed(2)}B</p>
            </div>
          </div>
        </Card>
      ) : null}

      {/* Nelson-Siegel Curve + Spreads Table */}
      <Card variant="panel" className="space-y-4">
        <CardHeader
          eyebrow={t3("Modelo Paramétrico Nelson-Siegel (β₀, β₁, β₂, τ)", "Parametric Nelson-Siegel Curve (β₀, β₁, β₂, τ)", "Modèle Paramétrique Nelson-Siegel")}
          title={t3("Curva de Rendimentos Ajustada, Spreads vs Mediana OT-NR & Dívida Corporativa", "Fitted Yield Curve, Spreads vs OT-NR Median & Corporate Debt", "Courbe des Taux Ajustée, Spreads & Dette Privée")}
        />

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-1.5">
            {CURVE_PRESETS.map((p, idx) => (
              <button
                key={`${p.country}-${p.currency}`}
                type="button"
                onClick={() => setPresetIdx(idx)}
                className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                  presetIdx === idx
                    ? "bg-[#0B2265] text-white"
                    : "border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                }`}
              >
                {t3(p.pt, p.en, p.fr)}
              </button>
            ))}
          </div>

          {ns ? (
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono">
              <Badge className="bg-slate-100 text-slate-700">β₀={ns.parameters.beta0_level.toFixed(2)}</Badge>
              <Badge className="bg-slate-100 text-slate-700">β₁={ns.parameters.beta1_slope.toFixed(2)}</Badge>
              <Badge className="bg-slate-100 text-slate-700">β₂={ns.parameters.beta2_curvature.toFixed(2)}</Badge>
              <Badge className="bg-slate-100 text-slate-700">τ={ns.parameters.tau_decay.toFixed(1)}</Badge>
              <Badge className="bg-emerald-100 text-emerald-800">
                RMSE={ns.parameters.rmse_pct.toFixed(2)}%
              </Badge>
              <Badge className="bg-amber-100 text-amber-800">
                {t3("Mediana OT:", "OT Median:", "Médiane OT:")} {ns.median_otnr_yield_pct.toFixed(2)}%
              </Badge>
            </div>
          ) : null}
        </div>

        {curvePts.length >= 2 ? (
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
            <svg viewBox="0 0 650 175" className="h-44 w-full overflow-visible">
              {/* Grid lines */}
              {[0, 0.25, 0.5, 0.75, 1].map((frac) => {
                const yVal = minY + frac * spanY;
                const yPos = toY(yVal);
                return (
                  <g key={frac}>
                    <line x1={34} y1={yPos} x2={620} y2={yPos} stroke="#cbd5e1" strokeDasharray="3 3" strokeWidth="0.7" />
                    <text x={28} y={yPos + 3} textAnchor="end" fontSize="8.5" fill="#64748b">
                      {yVal.toFixed(1)}%
                    </text>
                  </g>
                );
              })}

              {/* Fitted Nelson-Siegel Smooth Curve + Animated Draw */}
              <g key={`ns-${activePreset.country}-${activePreset.currency}-${curvePts.length}`} className="va-chart-draw">
                <path d={curvePath} fill="none" stroke="#0B2265" strokeWidth="2.4" strokeLinecap="round" />

                {/* Observed Sovereign + Corporate points */}
                {instruments.map((inst) => {
                  const cx = toX(inst.maturity_years);
                  const cy = toY(inst.observed_yield_pct);
                  const isCorp = inst.segment === "Corporativa";
                  const isHovered = hoveredInstCode === inst.instrument_code;
                  const isRef5Y = Math.abs(inst.maturity_years - 5.0) <= 0.3;
                  return (
                    <g
                      key={inst.instrument_code}
                      className="cursor-pointer"
                      onMouseEnter={() => setHoveredInstCode(inst.instrument_code)}
                      onMouseLeave={() => setHoveredInstCode(null)}
                    >
                      {isRef5Y ? (
                        <circle
                          cx={cx}
                          cy={cy}
                          r={6}
                          fill={isCorp ? "#a855f7" : "#f59e0b"}
                          opacity="0.4"
                          className="va-beacon-ring"
                        />
                      ) : null}
                      <circle
                        cx={cx}
                        cy={cy}
                        r={isHovered ? 6.5 : isCorp ? 4.8 : 4.2}
                        fill={isCorp ? "#a855f7" : "#f59e0b"}
                        stroke="#0B2265"
                        strokeWidth={isHovered ? "2" : "1.2"}
                      />
                      <text x={cx} y={cy - 8} textAnchor="middle" fontSize="8" fontWeight="bold" fill="#0B2265">
                        {inst.instrument_code.replace("AO-", "")}
                        {isHovered ? ` (${inst.observed_yield_pct.toFixed(2)}%)` : ""}
                      </text>
                    </g>
                  );
                })}
              </g>

              {/* X-axis maturities */}
              {[1, 2, 3, 5, 7, 10, 12].filter((m) => m <= maxMat + 0.5).map((m) => (
                <text key={m} x={toX(m)} y={166} textAnchor="middle" fontSize="8.5" fill="#475569">
                  {m}{t3("A", "Y", "A")}
                </text>
              ))}
            </svg>
            <div className="mt-2 flex flex-wrap items-center gap-4 text-[11px] text-slate-600">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-0.5 w-4 bg-[#0B2265]" /> {t3("Curva Teórica Nelson-Siegel", "Nelson-Siegel Fitted Curve", "Courbe Ajustée NS")}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-amber-500 border border-[#0B2265]" /> {t3("Títulos Públicos (BT / OT)", "Government Debt (TB / OT)", "Dette Souveraine")}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-purple-500 border border-[#0B2265]" /> {t3("Dívida Corporativa (MCOP)", "Corporate Bonds", "Obligations Privées")}
              </span>
            </div>
          </div>
        ) : null}

        <div className="overflow-x-auto">
          <table className="w-full min-w-[820px] border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-100 text-[11px] font-semibold uppercase text-slate-600">
                <th className="p-2.5 text-left">{t3("Título / Segmento", "Instrument / Seg.", "Titre / Seg.")}</th>
                <th className="p-2.5 text-right">{t3("Prazo", "Tenor", "Mat.")}</th>
                <th className="p-2.5 text-right">{t3("Cupão", "Coupon", "Coupon")}</th>
                <th className="p-2.5 text-right">{t3("YTM Obs.", "Obs. YTM", "YTM Obs.")}</th>
                <th className="p-2.5 text-right">{t3("YTM NS", "NS Fit", "YTM NS")}</th>
                <th className="p-2.5 text-right">{t3("Spread Curva", "vs NS Curve", "vs Courbe")}</th>
                <th className="p-2.5 text-right">{t3("Spread Mediana OT", "vs OT Median", "vs Médiane OT")}</th>
                <th className="p-2.5 text-right">{t3("Duration Mod.", "Mod. Duration", "Duration Mod.")}</th>
                <th className="p-2.5 text-right">{t3("Preço (%)", "Price (%)", "Prix (%)")}</th>
              </tr>
            </thead>
            <tbody>
              {instruments.map((inst) => (
                <tr key={inst.instrument_code} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="p-2.5">
                    <div className="flex items-center gap-1.5">
                      <span className="font-bold text-[#0B2265]">{inst.instrument_code}</span>
                      <Badge className={inst.segment === "Corporativa" ? "bg-violet-100 text-violet-800" : "bg-slate-100 text-slate-700"}>
                        {inst.segment === "Corporativa"
                          ? t3("Corporativa", "Corporate", "Corporate")
                          : t3("Soberana", "Sovereign", "Souverain")}
                      </Badge>
                    </div>
                    <p className="text-[10px] text-slate-500">{inst.issuer}</p>
                  </td>
                  <td className="p-2.5 text-right font-mono">{inst.maturity_years}{t3("A", "Y", "A")}</td>
                  <td className="p-2.5 text-right font-mono">{inst.coupon_pct.toFixed(2)}%</td>
                  <td className="p-2.5 text-right font-mono font-bold text-[#0B2265]">{inst.observed_yield_pct.toFixed(2)}%</td>
                  <td className="p-2.5 text-right font-mono text-slate-600">{inst.fitted_ns_yield_pct.toFixed(2)}%</td>
                  <td className={`p-2.5 text-right font-mono font-semibold ${inst.spread_vs_curve_bps >= 0 ? "text-emerald-700" : "text-rose-600"}`}>
                    {inst.spread_vs_curve_bps >= 0 ? "+" : ""}{inst.spread_vs_curve_bps} bps
                  </td>
                  <td className={`p-2.5 text-right font-mono font-semibold ${inst.spread_vs_median_bps >= 0 ? "text-amber-700" : "text-sky-700"}`}>
                    {inst.spread_vs_median_bps >= 0 ? "+" : ""}{inst.spread_vs_median_bps} bps
                  </td>
                  <td className="p-2.5 text-right font-mono">{inst.modified_duration.toFixed(2)}</td>
                  <td className="p-2.5 text-right font-mono">{inst.indicative_price_par100.toFixed(2)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* 12-Month Coupon & Redemption Calendar */}
      {cal ? (
        <Card variant="panel" className="space-y-4">
          <CardHeader
            eyebrow={t3("Agenda de Fluxos de Dívida (12 Meses)", "12-Month Debt Service Calendar", "Calendrier Coupons & Échéances (12 Mois)")}
            title={t3("Cronograma de Cupões Semestrais & Reembolsos", "Coupon & Principal Redemption Schedule", "Calendrier des Coupons & Remboursements")}
          />
          <div className="grid grid-cols-6 gap-2 sm:grid-cols-12">
            {cal.monthly_summary.map((m) => {
              const barH = Math.max(12, Math.round((m.total_events / maxCalEvents) * 56));
              return (
                <div key={m.month} className="flex flex-col items-center rounded-lg border border-slate-200 bg-slate-50 p-2 text-center">
                  <div className="flex h-16 items-end">
                    <div
                      className="w-5 rounded-t bg-blue-600"
                      style={{ height: `${barH}px` }}
                      title={t3(
                        `${m.coupon_events} cupões · ${m.redemption_events} venc.`,
                        `${m.coupon_events} coupons · ${m.redemption_events} mat.`,
                        `${m.coupon_events} coupons · ${m.redemption_events} éch.`,
                      )}
                    />
                  </div>
                  <p className="mt-1 font-mono text-[10px] font-bold text-slate-800">{m.month.slice(2)}</p>
                  <p className="text-[10px] text-slate-500">{m.total_events}x</p>
                </div>
              );
            })}
          </div>

          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4 text-xs">
            {cal.events.slice(0, 8).map((ev, idx) => (
              <div key={`${ev.month}-${ev.instrument_code}-${idx}`} className="flex items-center justify-between rounded-xl border border-slate-200 bg-white px-3 py-2">
                <div className="min-w-0">
                  <p className="flex items-center gap-1 font-bold text-[#0B2265]">
                    <CalendarDays className="h-3 w-3 shrink-0" />
                    {ev.month} · {ev.instrument_code}
                  </p>
                  <p className="truncate text-[10px] text-slate-500">{ev.issuer}</p>
                </div>
                <div className="text-right shrink-0 pl-2">
                  <Badge className={ev.event_type === "maturity" ? "bg-amber-100 text-amber-800" : "bg-emerald-100 text-emerald-800"}>
                    {ev.event_type === "maturity" ? t3("Venc.", "Mat.", "Éch.") : t3("Cupão", "Coupon", "Coupon")}
                  </Badge>
                  <p className="mt-0.5 font-mono text-[11px] font-semibold text-slate-800">
                    {ev.rate_pct.toFixed(2)}% {ev.currency}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </Card>
      ) : null}
    </div>
  );
}
