"use client";

import { useState } from "react";
import { Bank, CheckCircle, FolderOpen, WarningCircle } from "@phosphor-icons/react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { DataRoomPanel } from "./data-room-panel";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { decisionApi } from "@/lib/api/decision-api";
import { ApiError } from "@/lib/api/http-client";
import type { BankabilityReadinessResponse } from "@/lib/types/decision";
import { cn } from "@/lib/utils/cn";

export function BankabilityReadinessPanel({ projectId }: { projectId: string }) {
  const { locale } = useI18n();
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<BankabilityReadinessResponse | null>(null);

  async function handleCheck() {
    setLoading(true);
    try {
      const res = await decisionApi.bankabilityReadiness(projectId);
      setData(res);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao avaliar prontidão bancária.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card className="space-y-4 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="space-y-0.5">
          <div className="flex items-center gap-2">
            <Bank className="h-4 w-4 text-emerald-700 dark:text-emerald-400" weight="duotone" />
            <h3 className="text-sm font-bold text-zinc-900 dark:text-zinc-100">
              {tri(
                locale,
                "Bankability Readiness Score & Data Room Checklist (DealRoom-style)",
                "Bankability Readiness Score & Data Room Checklist",
                "Score de Bancabilité & Checklist Data Room",
              )}
            </h3>
          </div>
          <p className="text-xs text-zinc-600 dark:text-zinc-400">
            {tri(
              locale,
              "Avalia a prontidão documental, contabilística e de evidências para bancos e DFIs (independente de aprovação de crédito).",
              "Scores document, accounting, and evidence readiness for banks & DFIs (distinct from credit approval).",
              "Évalue la préparation documentaire et technique pour les banques et DFIs.",
            )}
          </p>
        </div>
        <Button size="sm" variant="outline" loading={loading} onClick={() => void handleCheck()}>
          <FolderOpen className="h-3.5 w-3.5" />
          {data
            ? tri(locale, "Reavaliar Data Room", "Re-evaluate Data Room", "Réévaluer")
            : tri(locale, "Avaliar Prontidão Bancária", "Check Bankability Readiness", "Évaluer Bancabilité")}
        </Button>
      </div>

      {data ? (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-zinc-200/80 bg-zinc-50/70 p-3.5 dark:border-zinc-800 dark:bg-zinc-900/50">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-wider text-zinc-500">
                {data.readiness_tier} · {data.observatory_benchmarks_matched} benchmarks D1/E4 cruzados ({data.country})
              </p>
              <p className="text-sm font-bold text-zinc-900 dark:text-zinc-100">{data.readiness_tier_label}</p>
            </div>
            <div className="text-right">
              <p className="font-mono text-2xl font-bold tabular-nums text-emerald-700 dark:text-emerald-400">
                {data.bankability_readiness_score.toFixed(1)}
                <span className="text-xs font-normal text-zinc-500">/100</span>
              </p>
            </div>
          </div>

          <div className="grid gap-2 sm:grid-cols-4">
            {(
              [
                ["Data Room (35%)", data.pillars.data_room_documentation_35],
                ["Contabilidade SSoT (25%)", data.pillars.accounting_integrity_ssot_25],
                ["Evidências & Obs. (25%)", data.pillars.evidence_and_benchmarks_25],
                ["Robustez Stress (15%)", data.pillars.financial_stress_robustness_15],
              ] as const
            ).map(([lbl, val]) => (
              <div key={lbl} className="rounded-lg border border-zinc-200/80 p-2.5 text-xs dark:border-zinc-800">
                <div className="flex items-center justify-between text-[10px] text-zinc-500">
                  <span>{lbl}</span>
                  <span className="font-mono font-bold text-zinc-900 dark:text-zinc-100">{val.toFixed(0)}</span>
                </div>
                <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-800">
                  <div
                    className="h-full rounded-full bg-emerald-600 transition-[width] duration-300"
                    style={{ width: `${Math.max(2, Math.min(100, val))}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          <div className="grid gap-2 sm:grid-cols-2">
            {data.document_checklist.map((doc) => (
              <div
                key={doc.doc_key}
                className={cn(
                  "flex items-center justify-between gap-2 rounded-lg border px-3 py-2 text-xs",
                  doc.status === "VERIFIED"
                    ? "border-emerald-200 bg-emerald-50/50 text-emerald-950 dark:border-emerald-900/60 dark:bg-emerald-950/20 dark:text-emerald-200"
                    : "border-zinc-200 bg-white text-zinc-800 dark:border-zinc-800 dark:bg-zinc-950 dark:text-zinc-200",
                )}
              >
                <div className="flex items-center gap-2">
                  {doc.status === "VERIFIED" ? (
                    <CheckCircle className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" weight="fill" />
                  ) : (
                    <WarningCircle className="h-4 w-4 shrink-0 text-amber-500" weight="fill" />
                  )}
                  <span>{doc.label}</span>
                </div>
                <span className="rounded bg-black/5 px-1.5 py-0.5 font-mono text-[9px] font-bold dark:bg-white/10">
                  {doc.status}
                </span>
              </div>
            ))}
          </div>

          <p className="text-[10px] text-zinc-500">{data.disclaimer}</p>
        </div>
      ) : null}
      <div className="pt-2">
        <DataRoomPanel projectId={projectId} />
      </div>
    </Card>
  );
}
