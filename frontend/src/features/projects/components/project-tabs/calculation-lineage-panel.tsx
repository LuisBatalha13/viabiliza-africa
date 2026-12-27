"use client";

import { useState } from "react";
import { Function as FunctionIcon, Fingerprint } from "@phosphor-icons/react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { decisionApi } from "@/lib/api/decision-api";
import { ApiError } from "@/lib/api/http-client";
import type { CalculationLineageResponse } from "@/lib/types/decision";

export function CalculationLineagePanel({ projectId }: { projectId: string }) {
  const { locale } = useI18n();
  const [loading, setLoading] = useState(false);
  const [lineage, setLineage] = useState<CalculationLineageResponse | null>(null);

  async function handleLoad() {
    setLoading(true);
    try {
      const res = await decisionApi.calculationLineage(projectId);
      setLineage(res);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Execute primeiro a análise financeira.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="space-y-3 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="space-y-0.5">
          <div className="flex items-center gap-2">
            <FunctionIcon className="h-4 w-4 text-emerald-700 dark:text-emerald-400" weight="bold" />
            <h3 className="text-sm font-bold text-zinc-900 dark:text-zinc-100">
              {tri(
                locale,
                "Rastreabilidade de Fórmulas & Origem (Calculation Lineage)",
                "Financial Calculation Lineage & Audit Trail",
                "Traçabilité des Formules Financières",
              )}
            </h3>
          </div>
          <p className="text-xs text-zinc-600 dark:text-zinc-400">
            {tri(
              locale,
              "Inspeccione a fórmula exacta, os inputs utilizados, a norma contabilística e o selo SHA-256 de cada indicador.",
              "Inspect the exact formula, inputs used, accounting standard, and SHA-256 seal behind every KPI.",
              "Inspectez la formule exacte, les entrées et le sceau SHA-256 de chaque indicateur.",
            )}
          </p>
        </div>
        <Button size="sm" variant="outline" loading={loading} onClick={() => void handleLoad()}>
          <Fingerprint className="h-3.5 w-3.5" />
          {lineage
            ? tri(locale, "Actualizar Lineage", "Refresh Lineage", "Actualiser")
            : tri(locale, "Ver Fórmulas & Origem", "Inspect Formulas & Lineage", "Voir les Formules")}
        </Button>
      </div>

      {lineage ? (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-zinc-200/80 bg-zinc-50/70 px-3 py-2 font-mono text-[10px] text-zinc-600 dark:border-zinc-800 dark:bg-zinc-900/50 dark:text-zinc-400">
            <span>{lineage.engine}</span>
            <span>SHA-256: {lineage.audit_sha256.slice(0, 20)}…</span>
          </div>
          <div className="grid gap-2.5 md:grid-cols-2">
            {lineage.indicators.map((node) => (
              <div
                key={node.indicator_key}
                className="rounded-lg border border-zinc-200/80 p-3 text-xs dark:border-zinc-800"
              >
                <div className="flex items-baseline justify-between gap-2">
                  <span className="font-bold text-zinc-900 dark:text-zinc-100">{node.label}</span>
                  <span className="font-mono font-bold text-emerald-700 dark:text-emerald-400">
                    {node.value !== null ? `${node.value.toLocaleString()} ${node.unit}` : "N/D"}
                  </span>
                </div>
                <p className="mt-1 rounded bg-zinc-100 px-2 py-1 font-mono text-[10px] text-zinc-700 dark:bg-zinc-900 dark:text-zinc-300">
                  {node.formula_human}
                </p>
                <p className="mt-1 text-[10px] text-zinc-500">{node.accounting_standard}</p>
                <ul className="mt-2 space-y-0.5 border-t border-zinc-100 pt-1.5 text-[11px] dark:border-zinc-800">
                  {node.inputs_used.map((inp, i) => (
                    <li key={i} className="flex items-center justify-between gap-2 text-zinc-600 dark:text-zinc-400">
                      <span>
                        {inp.name} <span className="text-[10px] text-zinc-400">({inp.source})</span>
                      </span>
                      <span className="font-mono font-semibold text-zinc-800 dark:text-zinc-200">
                        {inp.value !== null ? `${inp.value} ${inp.unit}` : "N/D"}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </Card>
  );
}
