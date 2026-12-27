"use client";

import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { LineChart, RefreshCw, ShieldCheck } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  institutionalFrontsApi,
  type PriceForecastResponse,
} from "@/lib/api/institutional-fronts-api";
import { ApiError } from "@/lib/api/http-client";

export function PriceForecastCard({ country = "AO" }: { country?: string }) {
  const { locale, intlLocale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [selectedCountry, setSelectedCountry] = useState(country);
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<PriceForecastResponse | null>(null);

  const load = useCallback(async (cc: string) => {
    setLoading(true);
    try {
      const res = await institutionalFrontsApi.getPriceForecast({ country: cc, horizon_years: 5 });
      setData(res);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao carregar previsão de preços.", "Forecast error.", "Erreur."));
    } finally {
      setLoading(false);
    }
  }, [t3]);

  useEffect(() => {
    void load(selectedCountry);
  }, [selectedCountry, load]);

  const fmt = (v: number) => new Intl.NumberFormat(intlLocale, { maximumFractionDigits: 2 }).format(v);

  return (
    <Card className="space-y-4 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-emerald-700">
            <LineChart className="h-4 w-4" />
            {t3("Série Histórica Imutável + Previsão 2026–2030 (Holt-Winters)", "Immutable Historical Series + 2026–2030 Forecast", "Série Historique + Prévision 2026–2030")}
          </p>
          <h3 className="mt-0.5 text-base font-bold text-zinc-900">
            {t3("Preço Corrente (Aquisições) vs. Curva Prevista 2026–2030 (P10 / P50 / P90)", "Current Spot Price vs. 2026–2030 Forecast (P10 / P50 / P90)", "Prix Courant vs. Prévision 2026–2030")}
          </h3>
        </div>
        <div className="flex items-center gap-2">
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
          <Button size="sm" variant="outline" loading={loading} onClick={() => void load(selectedCountry)}>
            <RefreshCw className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>

      {data && data.status === "ok" ? (
        <div className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3">
              <p className="text-[10px] font-bold uppercase text-emerald-800">Preço Corrente (Spot · Aquisições)</p>
              <p className="mt-1 font-mono text-lg font-extrabold text-zinc-900">
                {data.current_spot ? fmt(data.current_spot.price) : "—"} <span className="text-xs font-normal text-zinc-500">USD / {data.base_unit}</span>
              </p>
              <p className="text-[10px] text-zinc-600">Período: {data.current_spot?.period_month}</p>
            </div>
            <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">Indicador & Série Histórica</p>
              <p className="mt-1 truncate text-xs font-bold text-zinc-900">{data.normalized_key}</p>
              <p className="text-[10px] text-zinc-600">{data.historical_years_count} anos reais · Horizonte {data.forecast_horizon}</p>
            </div>
            <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-3">
              <p className="flex items-center gap-1 text-[10px] font-bold uppercase text-zinc-500">
                <ShieldCheck className="h-3.5 w-3.5 text-emerald-700" />
                Backtest Walk-Forward (Sem Look-Ahead)
              </p>
              <p className="mt-1 font-mono text-lg font-extrabold text-zinc-900">
                {data.backtest_mape_pct !== null ? `${data.backtest_mape_pct.toFixed(2)}% MAPE` : "N/D"}
              </p>
              <p className="text-[10px] text-zinc-600">Modelo: {data.model_name}</p>
            </div>
          </div>

          <div className="overflow-x-auto rounded-xl border border-zinc-200">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-zinc-200 bg-zinc-50 text-[10px] uppercase text-zinc-500">
                <tr>
                  <th className="px-3 py-2">Ano</th>
                  <th className="px-3 py-2">Tipo</th>
                  <th className="px-3 py-2 text-right">P10 (Conservador)</th>
                  <th className="px-3 py-2 text-right">P50 (Central / Real)</th>
                  <th className="px-3 py-2 text-right">P90 (Adverso)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100">
                {data.historical_series.slice(-4).map((h) => (
                  <tr key={`h-${h.year}`} className="bg-white">
                    <td className="px-3 py-1.5 font-mono font-semibold">{h.year}</td>
                    <td className="px-3 py-1.5">
                      <span className="rounded bg-zinc-100 px-2 py-0.5 text-[10px] font-bold text-zinc-700">HISTÓRICO REAL</span>
                    </td>
                    <td className="px-3 py-1.5 text-right font-mono text-zinc-400">—</td>
                    <td className="px-3 py-1.5 text-right font-mono font-bold text-zinc-900">{fmt(h.price)}</td>
                    <td className="px-3 py-1.5 text-right font-mono text-zinc-400">—</td>
                  </tr>
                ))}
                {data.forecast_series.map((f) => (
                  <tr key={`f-${f.year}`} className="bg-emerald-50/35">
                    <td className="px-3 py-1.5 font-mono font-semibold text-emerald-900">{f.year}</td>
                    <td className="px-3 py-1.5">
                      <span className="rounded bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">PREVISÃO P10–P90</span>
                    </td>
                    <td className="px-3 py-1.5 text-right font-mono text-zinc-600">{fmt(f.p10)}</td>
                    <td className="px-3 py-1.5 text-right font-mono font-bold text-emerald-800">{fmt(f.p50)}</td>
                    <td className="px-3 py-1.5 text-right font-mono text-amber-800">{fmt(f.p90)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-[11px] text-zinc-500">{data.disclaimer}</p>
        </div>
      ) : (
        <p className="text-xs text-zinc-500">
          {loading ? "A calcular série histórica e previsão…" : "Sem dados históricos suficientes para este país."}
        </p>
      )}
    </Card>
  );
}
