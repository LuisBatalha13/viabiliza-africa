"use client";

import { useState } from "react";
import { ArrowsClockwise, WarningCircle } from "@phosphor-icons/react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { decisionApi } from "@/lib/api/decision-api";
import { ApiError } from "@/lib/api/http-client";
import type { ContinuousRevaluationResponse } from "@/lib/types/decision";
import { cn } from "@/lib/utils/cn";

export function ContinuousRevaluationPanel({
  projectId,
  currency,
  defaultEacCapex,
  defaultCompletionPct,
}: {
  projectId: string;
  currency: string;
  defaultEacCapex?: number | null;
  defaultCompletionPct?: number | null;
}) {
  const { locale, intlLocale } = useI18n();
  const [actualCapex, setActualCapex] = useState(defaultEacCapex ? String(Math.round(defaultEacCapex)) : "");
  const [actualRev, setActualRev] = useState("");
  const [actualOpex, setActualOpex] = useState("");
  const [delayMonths, setDelayMonths] = useState("0");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ContinuousRevaluationResponse | null>(null);

  const fmt = (v: number, ccy?: string) =>
    `${new Intl.NumberFormat(intlLocale, { maximumFractionDigits: 0 }).format(v)} ${ccy || currency}`;

  async function handleRun() {
    setLoading(true);
    try {
      const res = await decisionApi.continuousRevaluation(projectId, {
        actual_capex_eac: actualCapex ? Number(actualCapex) : undefined,
        actual_revenue_annualized: actualRev ? Number(actualRev) : undefined,
        actual_opex_annualized: actualOpex ? Number(actualOpex) : undefined,
        schedule_delay_months: Number(delayMonths) || 0,
        completion_pct: defaultCompletionPct ?? 0,
      });
      setResult(res);
      toast.success(
        tri(
          locale,
          `Reavaliação concluída: ${res.updated_vdi.decision} (MAPE ${res.forecast_accuracy.overall_mape_pct}%)`,
          `Revaluation complete: ${res.updated_vdi.decision} (MAPE ${res.forecast_accuracy.overall_mape_pct}%)`,
          `Réévaluation terminée : ${res.updated_vdi.decision}`,
        ),
      );
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao recalcular viabilidade com o realizado.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="space-y-4 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-0.5">
          <h3 className="text-sm font-bold text-zinc-900 dark:text-zinc-100">
            {tri(
              locale,
              "Reavaliação Financeira Contínua & Forecast Accuracy (Previsto vs. Realizado)",
              "Continuous Financial Revaluation & Forecast Accuracy (Planned vs. Actual)",
              "Réévaluation Financière Continue & Précision Prévisionnelle",
            )}
          </h3>
          <p className="text-xs text-zinc-600 dark:text-zinc-400">
            {tri(
              locale,
              "Recalcula VAL, TIR, DSCR e Parecer VDI a partir do CAPEX EAC, receitas/OPEX realizados (InvestControl / Contabiliza+) e atrasos de obra, preservando o estudo original intacto.",
              "Recomputes NPV, IRR, DSCR, and VDI Opinion from actual execution data without altering the approved baseline study.",
              "Recalcule VAN, TRI, DSCR et avis VDI à partir des données réelles sans altérer l'étude initiale.",
            )}
          </p>
        </div>
        <Button size="sm" loading={loading} onClick={() => void handleRun()} className="bg-emerald-700 text-white hover:bg-emerald-800">
          <ArrowsClockwise className="h-3.5 w-3.5" />
          {tri(locale, "Recalcular Viabilidade com Realizado", "Revaluate with Actuals", "Réévaluer avec Réel")}
        </Button>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <label className="space-y-1 text-xs">
          <span className="font-semibold text-zinc-700 dark:text-zinc-300">CAPEX Real / EAC ({currency})</span>
          <input
            type="number"
            value={actualCapex}
            onChange={(e) => setActualCapex(e.target.value)}
            placeholder="Deixe vazio = previsto"
            className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 font-mono text-xs dark:border-zinc-700 dark:bg-zinc-900"
          />
        </label>
        <label className="space-y-1 text-xs">
          <span className="font-semibold text-zinc-700 dark:text-zinc-300">Receita Anualizada Real ({currency})</span>
          <input
            type="number"
            value={actualRev}
            onChange={(e) => setActualRev(e.target.value)}
            placeholder="Deixe vazio = prevista"
            className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 font-mono text-xs dark:border-zinc-700 dark:bg-zinc-900"
          />
        </label>
        <label className="space-y-1 text-xs">
          <span className="font-semibold text-zinc-700 dark:text-zinc-300">OPEX Anualizado Real ({currency})</span>
          <input
            type="number"
            value={actualOpex}
            onChange={(e) => setActualOpex(e.target.value)}
            placeholder="Deixe vazio = previsto"
            className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 font-mono text-xs dark:border-zinc-700 dark:bg-zinc-900"
          />
        </label>
        <label className="space-y-1 text-xs">
          <span className="font-semibold text-zinc-700 dark:text-zinc-300">Atraso de Cronograma (meses)</span>
          <input
            type="number"
            min="0"
            max="36"
            value={delayMonths}
            onChange={(e) => setDelayMonths(e.target.value)}
            className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-1.5 font-mono text-xs dark:border-zinc-700 dark:bg-zinc-900"
          />
        </label>
      </div>

      {result ? (
        <div className="space-y-3 border-t border-zinc-200/80 pt-3 dark:border-zinc-800">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-zinc-800">
              <p className="text-[10px] font-bold uppercase text-zinc-500">Parecer VDI Actualizado</p>
              <p className="mt-0.5 font-mono text-base font-bold text-zinc-900 dark:text-zinc-100">
                {result.updated_vdi.decision} · VIRI {result.updated_vdi.viri_score.toFixed(1)}
              </p>
              <p className="text-[11px] text-zinc-500">{result.updated_vdi.decision_label}</p>
            </div>
            <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-zinc-800">
              <p className="text-[10px] font-bold uppercase text-zinc-500">Impacto no VAL / VPL</p>
              <p className={cn("mt-0.5 font-mono text-base font-bold", result.planned_vs_revaluated.vpl.delta < 0 ? "text-red-600 dark:text-red-400" : "text-emerald-700 dark:text-emerald-400")}>
                {result.planned_vs_revaluated.vpl.delta >= 0 ? "+" : ""}
                {fmt(result.planned_vs_revaluated.vpl.delta, result.currency)}
              </p>
              <p className="text-[11px] text-zinc-500">
                Actual: {fmt(result.planned_vs_revaluated.vpl.revaluated, result.currency)}
              </p>
            </div>
            <div className="rounded-lg border border-zinc-200/80 p-3 dark:border-zinc-800">
              <p className="text-[10px] font-bold uppercase text-zinc-500">Forecast Accuracy (MAPE)</p>
              <p className="mt-0.5 font-mono text-base font-bold text-zinc-900 dark:text-zinc-100">
                {result.forecast_accuracy.overall_mape_pct.toFixed(1)}% · {result.forecast_accuracy.accuracy_band}
              </p>
              <p className="text-[11px] text-zinc-500">
                DSCR Mín.: {result.planned_vs_revaluated.dscr_min.revaluated !== null ? `${result.planned_vs_revaluated.dscr_min.revaluated.toFixed(2)}x` : "—"}
              </p>
            </div>
          </div>

          {result.forecast_accuracy.deviation_drivers.length > 0 ? (
            <div className="rounded-lg border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-950 dark:border-amber-800/60 dark:bg-amber-950/30 dark:text-amber-200">
              <p className="flex items-center gap-1.5 font-bold">
                <WarningCircle className="h-4 w-4" weight="fill" />
                Causas Principais de Desvio
              </p>
              <ul className="mt-1 list-disc space-y-0.5 pl-5">
                {result.forecast_accuracy.deviation_drivers.map((d, i) => (
                  <li key={i}>{d}</li>
                ))}
              </ul>
            </div>
          ) : null}

          <p className="text-[10px] text-zinc-500">{result.governance_note}</p>
        </div>
      ) : null}
    </Card>
  );
}
