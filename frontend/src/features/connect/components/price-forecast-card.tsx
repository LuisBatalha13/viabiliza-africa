"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { BookmarkCheck, LineChart, RefreshCw, ShieldCheck } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  institutionalFrontsApi,
  type PriceForecastResponse,
} from "@/lib/api/institutional-fronts-api";
import { ApiError } from "@/lib/api/http-client";

interface ChartPoint {
  year: number;
  actual?: number;
  predicted?: number;
  p10?: number;
  p90?: number;
  errorPct?: number;
  withinBand?: boolean;
  isForecastOnly: boolean;
}

export function PriceForecastCard({ country = "AO" }: { country?: string }) {
  const { locale, intlLocale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [selectedCountry, setSelectedCountry] = useState(country);
  const [loading, setLoading] = useState(false);
  const [freezing, setFreezing] = useState(false);
  const [data, setData] = useState<PriceForecastResponse | null>(null);
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  const load = useCallback(async (cc: string) => {
    setLoading(true);
    try {
      const res = await institutionalFrontsApi.getPriceForecast({ country: cc, horizon_years: 5 });
      setData(res);
      setHoveredIdx(null);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao carregar previsão de preços.", "Forecast error.", "Erreur."));
    } finally {
      setLoading(false);
    }
  }, [t3]);

  useEffect(() => {
    void load(selectedCountry);
  }, [selectedCountry, load]);

  async function handleFreezeVintage() {
    setFreezing(true);
    try {
      await institutionalFrontsApi.freezeForecastVintage({
        country: selectedCountry,
        normalized_key: data?.normalized_key,
        horizon_years: 5,
      });
      toast.success(
        t3(
          "Previsão congelada (Forecast Vintage) na base de dados para auditoria Previsto vs. Real!",
          "Forecast Vintage frozen in database for Planned vs. Actual auditing!",
          "Prévision figée pour audit Prévu vs Réel !",
        ),
      );
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao congelar vintage.");
    } finally {
      setFreezing(false);
    }
  }

  const fmt = (v: number) => new Intl.NumberFormat(intlLocale, { maximumFractionDigits: 2 }).format(v);

  // Construir série unificada para o gráfico SVG interactivo (Histórico + Backtest Previsto vs Real + Futuro 2026–2030)
  const chartPoints = useMemo<ChartPoint[]>(() => {
    if (!data || data.status !== "ok") return [];
    const vintageByYear = new Map((data.vintage_comparison ?? []).map((v) => [v.year, v]));
    const pts: ChartPoint[] = [];

    for (const h of data.historical_series) {
      const v = vintageByYear.get(h.year);
      pts.push({
        year: h.year,
        actual: h.price,
        predicted: v?.predicted_p50,
        p10: v?.predicted_p10,
        p90: v?.predicted_p90,
        errorPct: v?.error_pct,
        withinBand: v?.within_band,
        isForecastOnly: false,
      });
    }
    for (const f of data.forecast_series) {
      pts.push({
        year: f.year,
        predicted: f.p50,
        p10: f.p10,
        p90: f.p90,
        isForecastOnly: true,
      });
    }
    return pts;
  }, [data]);

  const svgGeom = useMemo(() => {
    if (chartPoints.length < 2) return null;
    const W = 760;
    const H = 240;
    const padL = 56;
    const padR = 24;
    const padT = 18;
    const padB = 34;

    const allVals: number[] = [];
    for (const p of chartPoints) {
      if (p.actual != null) allVals.push(p.actual);
      if (p.predicted != null) allVals.push(p.predicted);
      if (p.p10 != null) allVals.push(p.p10);
      if (p.p90 != null) allVals.push(p.p90);
    }
    const minV = Math.min(...allVals) * 0.92;
    const maxV = Math.max(...allVals) * 1.06;
    const spanV = Math.max(0.01, maxV - minV);

    const xOf = (i: number) => padL + (i / (chartPoints.length - 1)) * (W - padL - padR);
    const yOf = (v: number) => padT + (1 - (v - minV) / spanV) * (H - padT - padB);

    const actualCoords = chartPoints
      .map((p, i) => (p.actual != null ? `${xOf(i).toFixed(1)},${yOf(p.actual).toFixed(1)}` : null))
      .filter(Boolean)
      .join(" ");

    const predCoords = chartPoints
      .map((p, i) => (p.predicted != null ? `${xOf(i).toFixed(1)},${yOf(p.predicted).toFixed(1)}` : null))
      .filter(Boolean)
      .join(" ");

    // Polígono da banda P10–P90
    const bandPts = chartPoints
      .map((p, i) => (p.p10 != null && p.p90 != null ? { i, p10: p.p10, p90: p.p90 } : null))
      .filter((x): x is { i: number; p10: number; p90: number } => x !== null);

    let bandPolygon = "";
    if (bandPts.length >= 2) {
      const upper = bandPts.map((b) => `${xOf(b.i).toFixed(1)},${yOf(b.p90).toFixed(1)}`).join(" ");
      const lower = [...bandPts].reverse().map((b) => `${xOf(b.i).toFixed(1)},${yOf(b.p10).toFixed(1)}`).join(" ");
      bandPolygon = `${upper} ${lower}`;
    }

    const yTicks = [minV, minV + spanV * 0.5, maxV];
    return { W, H, padL, padR, padT, padB, xOf, yOf, actualCoords, predCoords, bandPolygon, yTicks };
  }, [chartPoints]);

  const activePoint = hoveredIdx !== null ? chartPoints[hoveredIdx] : chartPoints[chartPoints.length - 1] ?? null;

  const calBadge =
    data?.calibration_status === "WELL_CALIBRATED"
      ? { label: "Bem Calibrado", cls: "bg-emerald-100 text-emerald-800" }
      : data?.calibration_status === "UNDER_DISPERSED"
        ? { label: "Subdisperso (alargar σ)", cls: "bg-amber-100 text-amber-800" }
        : data?.calibration_status === "CONSERVATIVE_WIDE"
          ? { label: "Banda Conservadora", cls: "bg-sky-100 text-sky-800" }
          : { label: "Em calibração", cls: "bg-zinc-100 text-zinc-700" };

  return (
    <Card className="space-y-4 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-emerald-700">
            <LineChart className="h-4 w-4" />
            {t3(
              "Previsto vs. Realizado · Backtest Out-of-Sample & Previsão 2026–2030",
              "Forecast vs. Actual · Out-of-Sample Backtest & 2026–2030 Projection",
              "Prévu vs. Réel · Backtest & Prévision 2026–2030",
            )}
          </p>
          <h3 className="mt-0.5 text-base font-bold text-zinc-900">
            {t3(
              "Monitor de Robustez Estatística (MAPE · Viés · Cobertura P10–P90)",
              "Statistical Robustness Monitor (MAPE · Bias · P10–P90 Coverage)",
              "Moniteur de Robustesse Statistique (MAPE · Biais · Couverture)",
            )}
          </h3>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={selectedCountry}
            onChange={(e) => setSelectedCountry(e.target.value)}
            className="rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs font-semibold"
          >
            <option value="AO">Angola (AO)</option>
            <option value="ZA">África do Sul (ZA)</option>
            <option value="MZ">Moçambique (MZ)</option>
            <option value="NA">Namíbia (NA)</option>
            <option value="BW">Botswana (BW)</option>
            <option value="NG">Nigéria (NG)</option>
            <option value="KE">Quénia (KE)</option>
          </select>
          <Button size="sm" variant="outline" loading={freezing} onClick={() => void handleFreezeVintage()}>
            <BookmarkCheck className="mr-1.5 h-3.5 w-3.5 text-emerald-700" />
            {t3("Congelar Vintage", "Freeze Vintage", "Figer Vintage")}
          </Button>
          <Button size="sm" variant="outline" loading={loading} onClick={() => void load(selectedCountry)}>
            <RefreshCw className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>

      {data && data.status === "ok" ? (
        <div className="space-y-4">
          {/* 4 KPIs Científicos: Spot, MAPE, Viés, Cobertura P10-P90 */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3">
              <p className="text-[10px] font-bold uppercase text-emerald-800">Preço Corrente (Spot)</p>
              <p className="mt-1 font-mono text-lg font-extrabold text-zinc-900">
                {data.current_spot ? fmt(data.current_spot.price) : "—"}{" "}
                <span className="text-xs font-normal text-zinc-500">USD/{data.base_unit}</span>
              </p>
              <p className="text-[10px] text-zinc-600">Período: {data.current_spot?.period_month}</p>
            </div>

            <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-3">
              <p className="flex items-center gap-1 text-[10px] font-bold uppercase text-zinc-500">
                <ShieldCheck className="h-3.5 w-3.5 text-emerald-700" />
                MAPE Realizado (Erro Médio)
              </p>
              <p className="mt-1 font-mono text-lg font-extrabold text-zinc-900">
                {data.backtest_mape_pct !== null ? `${data.backtest_mape_pct.toFixed(2)}%` : "N/D"}
              </p>
              <p className="text-[10px] text-zinc-600">Walk-Forward sem look-ahead</p>
            </div>

            <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">Viés Direccional (Bias)</p>
              <p className="mt-1 font-mono text-lg font-extrabold text-zinc-900">
                {data.bias_pct != null ? `${data.bias_pct > 0 ? "+" : ""}${data.bias_pct.toFixed(2)}%` : "N/D"}
              </p>
              <p className="text-[10px] text-zinc-600">
                {data.bias_pct == null
                  ? "—"
                  : Math.abs(data.bias_pct) <= 3
                    ? "Equilibrado (sem viés relevante)"
                    : data.bias_pct > 0
                      ? "Real acima do previsto (subestimou)"
                      : "Real abaixo do previsto (sobrestimou)"}
              </p>
            </div>

            <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">Cobertura Banda P10–P90</p>
              <div className="mt-1 flex items-center gap-2">
                <p className="font-mono text-lg font-extrabold text-zinc-900">
                  {data.coverage_p10_p90_pct != null ? `${data.coverage_p10_p90_pct.toFixed(0)}%` : "N/D"}
                </p>
                <span className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${calBadge.cls}`}>
                  {calBadge.label}
                </span>
              </div>
              <p className="text-[10px] text-zinc-600">Alvo estatístico: ~80% dentro da banda</p>
            </div>
          </div>

          {/* Gráfico SVG Interactivo Previsto vs. Realizado */}
          {svgGeom ? (
            <div className="rounded-xl border border-zinc-200 bg-white p-4">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                <div className="flex flex-wrap items-center gap-4">
                  <span className="inline-flex items-center gap-1.5 font-semibold text-zinc-800">
                    <span className="h-0.5 w-4 bg-[#047857]" />
                    Preço Real Observado
                  </span>
                  <span className="inline-flex items-center gap-1.5 font-semibold text-amber-800">
                    <span className="h-0.5 w-4 border-b-2 border-dashed border-amber-600" />
                    Previsão P50 (Vintage / Modelo)
                  </span>
                  <span className="inline-flex items-center gap-1.5 font-semibold text-emerald-700">
                    <span className="h-3 w-4 rounded-xs bg-emerald-500/20 border border-emerald-500/40" />
                    Banda de Confiança P10–P90
                  </span>
                </div>
                {activePoint ? (
                  <div className="rounded-lg bg-zinc-50 px-2.5 py-1 font-mono text-[11px] text-zinc-800 border border-zinc-200">
                    <strong>{activePoint.year}</strong>
                    {activePoint.actual != null ? ` · Real: ${fmt(activePoint.actual)}` : ""}
                    {activePoint.predicted != null ? ` · Prev: ${fmt(activePoint.predicted)}` : ""}
                    {activePoint.p10 != null && activePoint.p90 != null
                      ? ` · [P10 ${fmt(activePoint.p10)} – P90 ${fmt(activePoint.p90)}]`
                      : ""}
                    {activePoint.errorPct != null
                      ? ` · Desvio: ${activePoint.errorPct > 0 ? "+" : ""}${activePoint.errorPct}%`
                      : ""}
                  </div>
                ) : null}
              </div>

              <svg
                viewBox={`0 0 ${svgGeom.W} ${svgGeom.H}`}
                className="h-56 w-full select-none"
                role="img"
                aria-label="Gráfico Previsto vs Realizado"
              >
                {/* Grelha horizontal */}
                {svgGeom.yTicks.map((tv, idx) => {
                  const y = svgGeom.yOf(tv);
                  return (
                    <g key={idx}>
                      <line x1={svgGeom.padL} x2={svgGeom.W - svgGeom.padR} y1={y} y2={y} stroke="#e4e4e7" strokeDasharray="3 3" />
                      <text x={svgGeom.padL - 8} y={y + 3} textAnchor="end" fontSize="10" fill="#71717a" fontFamily="monospace">
                        {fmt(tv)}
                      </text>
                    </g>
                  );
                })}

                {/* Banda P10-P90 */}
                {svgGeom.bandPolygon ? (
                  <polygon points={svgGeom.bandPolygon} fill="#10b981" fillOpacity="0.16" />
                ) : null}

                {/* Linha Realizada (Sólida) */}
                {svgGeom.actualCoords ? (
                  <polyline
                    fill="none"
                    stroke="#047857"
                    strokeWidth="2.6"
                    strokeLinejoin="round"
                    points={svgGeom.actualCoords}
                  />
                ) : null}

                {/* Linha Prevista P50 (Tracejada) */}
                {svgGeom.predCoords ? (
                  <polyline
                    fill="none"
                    stroke="#d97706"
                    strokeWidth="2.2"
                    strokeDasharray="5 4"
                    strokeLinejoin="round"
                    points={svgGeom.predCoords}
                  />
                ) : null}

                {/* Pontos interactivos + eixo X */}
                {chartPoints.map((pt, i) => {
                  const x = svgGeom.xOf(i);
                  const isHov = hoveredIdx === i;
                  return (
                    <g
                      key={pt.year}
                      onMouseEnter={() => setHoveredIdx(i)}
                      onClick={() => setHoveredIdx(i)}
                      className="cursor-pointer"
                    >
                      <rect x={x - 16} y={svgGeom.padT} width={32} height={svgGeom.H - svgGeom.padT - svgGeom.padB} fill="transparent" />
                      {isHov ? (
                        <line x1={x} x2={x} y1={svgGeom.padT} y2={svgGeom.H - svgGeom.padB} stroke="#047857" strokeOpacity="0.3" strokeDasharray="2 2" />
                      ) : null}
                      {pt.actual != null ? (
                        <circle
                          cx={x}
                          cy={svgGeom.yOf(pt.actual)}
                          r={isHov ? 5.5 : 3.8}
                          fill="#047857"
                          stroke="#ffffff"
                          strokeWidth="1.5"
                        />
                      ) : null}
                      {pt.predicted != null ? (
                        <circle
                          cx={x}
                          cy={svgGeom.yOf(pt.predicted)}
                          r={isHov ? 5 : 3.2}
                          fill="#d97706"
                          stroke="#ffffff"
                          strokeWidth="1.2"
                        />
                      ) : null}
                      <text
                        x={x}
                        y={svgGeom.H - 10}
                        textAnchor="middle"
                        fontSize="10"
                        fontWeight={isHov ? "700" : "500"}
                        fill={pt.isForecastOnly ? "#047857" : "#52525b"}
                        fontFamily="monospace"
                      >
                        {pt.year}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>
          ) : null}

          {/* Tabela de Auditoria Previsto vs. Realizado */}
          {(data.vintage_comparison?.length ?? 0) > 0 ? (
            <div className="overflow-x-auto rounded-xl border border-zinc-200">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-zinc-200 bg-zinc-50 text-[10px] uppercase text-zinc-500">
                  <tr>
                    <th className="px-3 py-2">Ano (Backtest)</th>
                    <th className="px-3 py-2 text-right">Previsto P50</th>
                    <th className="px-3 py-2 text-right">Real Captado</th>
                    <th className="px-3 py-2 text-right">Desvio Real (%)</th>
                    <th className="px-3 py-2 text-center">Dentro de P10–P90</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-100">
                  {data.vintage_comparison!.map((v) => (
                    <tr key={v.year} className="hover:bg-zinc-50">
                      <td className="px-3 py-1.5 font-mono font-semibold">{v.year}</td>
                      <td className="px-3 py-1.5 text-right font-mono text-amber-800">{fmt(v.predicted_p50)}</td>
                      <td className="px-3 py-1.5 text-right font-mono font-bold text-emerald-800">{fmt(v.actual_price)}</td>
                      <td className="px-3 py-1.5 text-right font-mono">
                        {v.error_pct > 0 ? "+" : ""}{v.error_pct.toFixed(2)}%
                      </td>
                      <td className="px-3 py-1.5 text-center">
                        <span
                          className={`rounded px-2 py-0.5 text-[10px] font-bold ${
                            v.within_band ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800"
                          }`}
                        >
                          {v.within_band ? "SIM" : "FORA"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}

          <p className="text-[11px] text-zinc-500">{data.disclaimer}</p>
        </div>
      ) : (
        <p className="text-xs text-zinc-500">
          {loading ? "A calcular série histórica, backtest e previsão…" : "Sem dados históricos suficientes para este país."}
        </p>
      )}
    </Card>
  );
}
