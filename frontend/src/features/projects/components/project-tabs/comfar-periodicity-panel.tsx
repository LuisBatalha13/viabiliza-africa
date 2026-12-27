"use client";

import { useCallback, useState } from "react";
import { toast } from "sonner";
import { CalendarRange, FileSpreadsheet, Play } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { apiBlob, apiRequest } from "@/lib/api/http-client";
import { ApiError } from "@/lib/api/http-client";

interface ComfarPeriodRow {
  index: number;
  label: string;
  phase: string;
  year: number;
  revenue: number;
  opex: number;
  ebitda: number;
  taxes: number;
  capex: number;
  idc: number;
  debt_service: number;
  fcf: number;
  cumulative_cash: number;
  dscr: number | null;
}

interface ComfarScheduleResponse {
  project_name: string;
  currency: string;
  periodicity: string;
  periods_per_year: number;
  construction_months: number;
  capitalize_idc: boolean;
  seasonality_profile: string;
  summary: {
    vpl: number;
    tir_annualized_pct: number | null;
    wacc_annual_pct: number;
    wacc_periodic_equiv_pct: number;
    dscr_min_periodic: number | null;
    worst_dscr_period: string | null;
    min_cash_balance: number;
    min_cash_period: string;
    total_idc_capitalized: number;
    total_periods: number;
  };
  periods: ComfarPeriodRow[];
}

export function ComfarPeriodicityPanel({
  projectId,
  currency,
}: {
  projectId: string;
  currency: string;
}) {
  const { locale, intlLocale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [periodicity, setPeriodicity] = useState<"monthly" | "quarterly" | "annual" | "hybrid_comfar">("quarterly");
  const [constructionMonths, setConstructionMonths] = useState("0");
  const [capitalizeIdc, setCapitalizeIdc] = useState(true);
  const [seasonality, setSeasonality] = useState("uniform");
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [data, setData] = useState<ComfarScheduleResponse | null>(null);

  const payload = {
    periodicity,
    construction_months: Number(constructionMonths) || 0,
    capitalize_idc: capitalizeIdc,
    seasonality_profile: seasonality,
  };

  async function handleRun() {
    setLoading(true);
    try {
      const res = await apiRequest<ComfarScheduleResponse>(
        `/projects/${projectId}/comfar-schedule`,
        "POST",
        payload,
      );
      setData(res);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao gerar modelo periódico COMFAR.");
    } finally {
      setLoading(false);
    }
  }

  async function handleExportExcel() {
    setExporting(true);
    try {
      const res = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || "https://api.viabiliza-africa.com"}/api/v1/projects/${projectId}/comfar-schedule?format=xlsx`,
        {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
      );
      if (!res.ok) throw new Error("Falha ao exportar Excel COMFAR.");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `Viabiliza_COMFAR_${periodicity}.xlsx`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast.success(t3("Excel COMFAR com fórmulas vivas descarregado!", "Live-formula COMFAR Excel downloaded!", "Excel COMFAR téléchargé !"));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro ao exportar Excel.");
    } finally {
      setExporting(false);
    }
  }

  const fmt = (v: number | null | undefined) =>
    v == null ? "—" : new Intl.NumberFormat(intlLocale, { maximumFractionDigits: 0 }).format(v);

  return (
    <Card variant="panel" className="space-y-4 p-5 xl:col-span-2">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-emerald-700">
            <CalendarRange className="h-4 w-4" />
            {t3("Temporalidade UNIDO COMFAR (Mensal · Trimestral · Anual · Híbrido)", "UNIDO COMFAR Periodicity (Monthly · Quarterly · Annual · Hybrid)", "Périodicité UNIDO COMFAR")}
          </p>
          <h3 className="mt-0.5 text-sm font-bold text-zinc-900">
            {t3(
              "Modelação Periódica, Fase de Construção Mensal (IDC IAS 23) & Sazonalidade",
              "Periodic Modelling, Monthly Construction Phase (IAS 23 IDC) & Seasonality",
              "Modélisation Périodique, Construction Mensuelle (IDC) & Saisonnalité",
            )}
          </h3>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" loading={loading} onClick={() => void handleRun()} className="bg-emerald-700 text-white hover:bg-emerald-800">
            <Play className="mr-1.5 h-3.5 w-3.5" />
            {t3("Calcular Matriz COMFAR", "Run COMFAR Schedule", "Calculer COMFAR")}
          </Button>
          {data ? (
            <Button size="sm" variant="outline" loading={exporting} onClick={() => void handleExportExcel()}>
              <FileSpreadsheet className="mr-1.5 h-3.5 w-3.5 text-emerald-700" />
              Excel COMFAR
            </Button>
          ) : null}
        </div>
      </div>

      <div className="grid gap-3 rounded-xl border border-zinc-200 bg-zinc-50/70 p-3.5 text-xs sm:grid-cols-2 lg:grid-cols-4">
        <label className="space-y-1">
          <span className="font-semibold text-zinc-700">Temporalidade</span>
          <select
            value={periodicity}
            onChange={(e) => setPeriodicity(e.target.value as typeof periodicity)}
            className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs font-semibold"
          >
            <option value="monthly">Mensal (M1..M60)</option>
            <option value="quarterly">Trimestral (Q1..Q40 · Project Finance)</option>
            <option value="annual">Anual (Ano 1..N)</option>
            <option value="hybrid_comfar">Híbrido COMFAR (Obra Mensal + Operação Anual)</option>
          </select>
        </label>
        <label className="space-y-1">
          <span className="font-semibold text-zinc-700">Meses de Construção (0–24)</span>
          <input
            type="number"
            min="0"
            max="24"
            value={constructionMonths}
            onChange={(e) => setConstructionMonths(e.target.value)}
            className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 font-mono text-xs"
          />
        </label>
        <label className="space-y-1">
          <span className="font-semibold text-zinc-700">Perfil de Sazonalidade</span>
          <select
            value={seasonality}
            onChange={(e) => setSeasonality(e.target.value)}
            className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value="uniform">Uniforme (1/12 por mês)</option>
            <option value="agro_harvest">Agrícola / Safra (Pico Abr–Jul)</option>
            <option value="tourism_peak">Turismo / Hotelaria (Época Alta)</option>
            <option value="retail_q4">Comércio / Retalho (Pico Q4)</option>
          </select>
        </label>
        <label className="flex items-center gap-2 pt-5">
          <input
            type="checkbox"
            checked={capitalizeIdc}
            onChange={(e) => setCapitalizeIdc(e.target.checked)}
            className="h-4 w-4 accent-emerald-700"
          />
          <span className="font-semibold text-zinc-700">Capitalizar Juros Obra (IDC · IAS 23)</span>
        </label>
      </div>

      {data ? (
        <div className="space-y-3">
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
            <div className="rounded-lg border border-zinc-200 p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">VAL Periódico</p>
              <p className="mt-0.5 font-mono text-sm font-bold text-emerald-700">
                {fmt(data.summary.vpl)} {currency}
              </p>
            </div>
            <div className="rounded-lg border border-zinc-200 p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">TIR Anualizada</p>
              <p className="mt-0.5 font-mono text-sm font-bold text-zinc-900">
                {data.summary.tir_annualized_pct !== null ? `${data.summary.tir_annualized_pct.toFixed(2)}%` : "N/D"}
              </p>
            </div>
            <div className="rounded-lg border border-zinc-200 p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">DSCR Mín. Periódico</p>
              <p className="mt-0.5 font-mono text-sm font-bold text-zinc-900">
                {data.summary.dscr_min_periodic !== null ? `${data.summary.dscr_min_periodic.toFixed(2)}x` : "—"}
              </p>
              <p className="text-[10px] text-zinc-500">Crítico: {data.summary.worst_dscr_period ?? "—"}</p>
            </div>
            <div className="rounded-lg border border-zinc-200 p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">Caixa Mín. (Pico WC)</p>
              <p className="mt-0.5 font-mono text-sm font-bold text-rose-700">
                {fmt(data.summary.min_cash_balance)} {currency}
              </p>
              <p className="text-[10px] text-zinc-500">Período: {data.summary.min_cash_period}</p>
            </div>
            <div className="rounded-lg border border-zinc-200 p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">IDC Capitalizado / Taxa Eq.</p>
              <p className="mt-0.5 font-mono text-sm font-bold text-zinc-900">
                {fmt(data.summary.total_idc_capitalized)} {currency}
              </p>
              <p className="text-[10px] text-zinc-500">r_p: {data.summary.wacc_periodic_equiv_pct.toFixed(3)}%</p>
            </div>
          </div>

          <div className="max-h-72 overflow-auto rounded-xl border border-zinc-200">
            <table className="min-w-full text-left text-xs">
              <thead className="sticky top-0 border-b border-zinc-200 bg-zinc-50 text-[10px] uppercase text-zinc-500">
                <tr>
                  <th className="px-3 py-2">Período</th>
                  <th className="px-3 py-2 text-right">Receita</th>
                  <th className="px-3 py-2 text-right">OPEX</th>
                  <th className="px-3 py-2 text-right">EBITDA</th>
                  <th className="px-3 py-2 text-right">CAPEX / IDC</th>
                  <th className="px-3 py-2 text-right">FCF</th>
                  <th className="px-3 py-2 text-right">Caixa Acum.</th>
                  <th className="px-3 py-2 text-right">DSCR</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100">
                {data.periods.map((p) => (
                  <tr key={p.index} className={p.phase === "construction" ? "bg-amber-50/40" : "hover:bg-zinc-50"}>
                    <td className="px-3 py-1.5 font-mono font-semibold text-zinc-900">{p.label}</td>
                    <td className="px-3 py-1.5 text-right font-mono">{fmt(p.revenue)}</td>
                    <td className="px-3 py-1.5 text-right font-mono">{fmt(p.opex)}</td>
                    <td className="px-3 py-1.5 text-right font-mono font-semibold">{fmt(p.ebitda)}</td>
                    <td className="px-3 py-1.5 text-right font-mono text-amber-800">{fmt(p.capex)}</td>
                    <td className="px-3 py-1.5 text-right font-mono font-bold">{fmt(p.fcf)}</td>
                    <td className="px-3 py-1.5 text-right font-mono">{fmt(p.cumulative_cash)}</td>
                    <td className="px-3 py-1.5 text-right font-mono font-semibold">
                      {p.dscr !== null ? `${p.dscr.toFixed(2)}x` : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </Card>
  );
}
