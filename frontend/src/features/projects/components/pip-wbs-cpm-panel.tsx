"use client";

import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { CalendarClock, GitBranch, Network, SlidersHorizontal, Users2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { collaborationApi } from "@/lib/api/collaboration-api";
import { ApiError } from "@/lib/api/http-client";
import type { PipScheduleResponse } from "@/lib/types/collaboration";
import type { Project } from "@/lib/types/project";

interface PipWbsCpmPanelProps {
  project: Project;
  refreshTrigger: number;
  onSeeded: () => Promise<void> | void;
}

export function PipWbsCpmPanel({
  project,
  refreshTrigger,
  onSeeded,
}: PipWbsCpmPanelProps) {
  const { locale, formatMoney } = useI18n();
  const [schedule, setSchedule] = useState<PipScheduleResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [seeding, setSeeding] = useState(false);
  const [viewMode, setViewMode] = useState<"cpm" | "raci">("cpm");

  const loadSchedule = useCallback(async () => {
    setLoading(true);
    try {
      const res = await collaborationApi.getPipSchedule(project.id, locale);
      setSchedule(res);
    } catch {
      setSchedule(null);
    } finally {
      setLoading(false);
    }
  }, [project.id, locale]);

  useEffect(() => {
    void loadSchedule();
  }, [loadSchedule, refreshTrigger]);

  async function handleSeedDefaultWbs() {
    setSeeding(true);
    try {
      const res = await collaborationApi.seedDefaultPipWbs(project.id, locale);
      setSchedule(res);
      toast.success(
        tri(
          locale,
          "Plano WBS UNIDO (8 Marcos · CPM/PERT · RACI) gerado com sucesso",
          "UNIDO IPPA 8-package WBS + CPM/PERT + RACI generated",
          "Plan WBS ONUDI (8 Lots · CPM/PERT · RACI) généré avec succès",
        ),
      );
      await onSeeded();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Erro ao gerar WBS padrão",
              "Could not generate WBS template",
              "Impossible de générer le modèle WBS",
            ),
      );
    } finally {
      setSeeding(false);
    }
  }

  return (
    <Card variant="panel" className="rounded-none border-[var(--border-subtle)]">
      <CardHeader
        eyebrow={tri(
          locale,
          "VIM® ESTÁGIO 6 · IMPLEMENTAR (UNIDO IPPA MÓD. 3)",
          "VIM® STAGE 6 · IMPLEMENT (UNIDO IPPA MOD. 3)",
          "VIM® PHASE 6 · METTRE EN ŒUVRE (ONUDI IPPA MOD. 3)",
        )}
        title={tri(
          locale,
          "Plano de Implementação (PIP): WBS, Caminho Crítico CPM/PERT & Matriz RACI",
          "Project Implementation Plan (PIP): WBS, CPM/PERT & RACI Matrix",
          "Plan de Mise en Œuvre (PIP) : WBS, Chemin Critique CPM/PERT & Matrice RACI",
        )}
        description={
          schedule
            ? `${schedule.pip_maturity_label} · ${tri(
                locale,
                "Duração total",
                "Total duration",
                "Durée totale",
              )}: ${schedule.project_duration_days}d (${schedule.project_duration_months} ${tri(
                locale,
                "meses",
                "mo",
                "mois",
              )}) · P90 PERT: ${schedule.p90_duration_days}d`
            : tri(
                locale,
                "Cálculo Forward/Backward Pass, folgas (Float), incerteza PERT e matriz RACI",
                "Forward/Backward pass CPM critical path, PERT variance and RACI governance",
                "Calcul Forward/Backward Pass, marges (Float), incertitude PERT et matrice RACI",
              )
        }
        action={
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex border border-[var(--border-subtle)]">
              <button
                type="button"
                onClick={() => setViewMode("cpm")}
                className={`px-2.5 py-1 text-xs font-semibold transition ${
                  viewMode === "cpm"
                    ? "bg-[var(--accent)] text-white"
                    : "bg-[var(--surface-card)] text-zinc-600 dark:text-zinc-300"
                }`}
              >
                <GitBranch className="mr-1 inline h-3.5 w-3.5" />
                CPM / PERT
              </button>
              <button
                type="button"
                onClick={() => setViewMode("raci")}
                className={`px-2.5 py-1 text-xs font-semibold transition ${
                  viewMode === "raci"
                    ? "bg-[var(--accent)] text-white"
                    : "bg-[var(--surface-card)] text-zinc-600 dark:text-zinc-300"
                }`}
              >
                <Users2 className="mr-1 inline h-3.5 w-3.5" />
                {tri(locale, "Matriz RACI", "RACI Matrix", "Matrice RACI")}
              </button>
            </div>
            <Button
              size="sm"
              variant="outline"
              onClick={() => void handleSeedDefaultWbs()}
              loading={seeding}
            >
              <SlidersHorizontal className="h-4 w-4" />
              {tri(
                locale,
                "Gerar WBS UNIDO (8 Marcos)",
                "Seed UNIDO WBS (8 Milestones)",
                "Générer WBS ONUDI (8 Jalons)",
              )}
            </Button>
          </div>
        }
      />

      {schedule && schedule.total_tasks > 0 ? (
        <>
          <div className="mb-4 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
            <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">
                {tri(locale, "Duração Caminho Crítico", "Critical Path Duration", "Durée Chemin Critique")}
              </p>
              <p className="mt-1 text-base font-bold tabular-nums text-zinc-900 dark:text-zinc-100">
                {schedule.project_duration_days} {tri(locale, "d", "d", "j")}{" "}
                <span className="text-xs font-normal text-zinc-500">
                  ({schedule.project_duration_months}{tri(locale, "m", "m", "m")})
                </span>
              </p>
            </div>
            <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">
                PERT P90 (±σ)
              </p>
              <p className="mt-1 text-base font-bold tabular-nums text-zinc-900 dark:text-zinc-100">
                {schedule.p90_duration_days} {tri(locale, "d", "d", "j")}{" "}
                <span className="text-xs font-normal text-zinc-500">
                  (±{schedule.critical_path_std_dev_days}{tri(locale, "d", "d", "j")})
                </span>
              </p>
            </div>
            <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">
                {tri(locale, "Críticas / Pico Paralelo", "Critical Tasks / Peak", "Critiques / Pic Parallèle")}
              </p>
              <p className="mt-1 text-base font-bold tabular-nums text-zinc-900 dark:text-zinc-100">
                {schedule.critical_path_task_ids.length} / {schedule.total_tasks}{" "}
                <span className="text-xs font-normal text-zinc-500">
                  ({tri(locale, "pico", "peak", "pic")} {schedule.peak_parallel_tasks}x)
                </span>
              </p>
            </div>
            <div className="border border-[var(--border-subtle)] bg-[var(--surface-card)] p-3">
              <p className="text-[10px] font-bold uppercase text-zinc-500">
                {tri(locale, "Orçamento PIP / Avanço", "PIP Budget / Progress", "Budget PIP / Avancement")}
              </p>
              <p className="mt-1 text-base font-bold tabular-nums text-zinc-900 dark:text-zinc-100">
                {schedule.total_pip_budget > 0
                  ? formatMoney(schedule.total_pip_budget, project.currency)
                  : `${schedule.progress_pct}%`}
              </p>
            </div>
          </div>

          {viewMode === "cpm" ? (
            <div className="overflow-x-auto border border-[var(--border-subtle)]">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[var(--border-subtle)] bg-[var(--surface-muted)]/60 text-[10px] font-bold uppercase text-zinc-500">
                  <tr>
                    <th className="px-3 py-2">WBS</th>
                    <th className="px-3 py-2">{tri(locale, "Pacote / Marco", "Activity / Milestone", "Lot / Jalon")}</th>
                    <th className="px-3 py-2">Te (PERT)</th>
                    <th className="px-3 py-2">ES → EF</th>
                    <th className="px-3 py-2">{tri(locale, "Folga", "Float", "Marge")}</th>
                    <th className="px-3 py-2">{tri(locale, "Caminho", "Path", "Chemin")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-subtle)]">
                  {schedule.items.map((item) => (
                    <tr
                      key={item.id}
                      className={
                        item.is_critical
                          ? "bg-rose-500/5"
                          : "bg-[var(--surface-card)]"
                      }
                    >
                      <td className="px-3 py-2 font-mono font-semibold text-zinc-800 dark:text-zinc-200">
                        {item.wbs_code}
                      </td>
                      <td className="px-3 py-2 font-medium text-zinc-900 dark:text-zinc-100">
                        {item.title}
                      </td>
                      <td className="px-3 py-2 font-mono text-zinc-700 dark:text-zinc-300">
                        {item.expected_days}{tri(locale, "d", "d", "j")}
                        {item.is_pert ? ` (±${item.std_dev_days})` : ""}
                      </td>
                      <td className="px-3 py-2 font-mono text-zinc-600 dark:text-zinc-400">
                        {item.early_start} → {item.early_finish}
                      </td>
                      <td className="px-3 py-2 font-mono text-zinc-600 dark:text-zinc-400">
                        {item.slack_days}{tri(locale, "d", "d", "j")}
                      </td>
                      <td className="px-3 py-2">
                        {item.is_critical ? (
                          <Badge variant="danger">{tri(locale, "CRÍTICA", "CRITICAL", "CRITIQUE")}</Badge>
                        ) : (
                          <Badge variant="default">{tri(locale, "Com Folga", "Slack", "Avec Marge")}</Badge>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="overflow-x-auto border border-[var(--border-subtle)]">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[var(--border-subtle)] bg-[var(--surface-muted)]/60 text-[10px] font-bold uppercase text-zinc-500">
                  <tr>
                    <th className="px-3 py-2">WBS</th>
                    <th className="px-3 py-2">{tri(locale, "Entregável", "Deliverable", "Livrable")}</th>
                    <th className="px-3 py-2">R ({tri(locale, "Responsável", "Responsible", "Responsable")})</th>
                    <th className="px-3 py-2">A ({tri(locale, "Aprovador", "Accountable", "Approbateur")})</th>
                    <th className="px-3 py-2">C ({tri(locale, "Consultado", "Consulted", "Consulté")})</th>
                    <th className="px-3 py-2">I ({tri(locale, "Informado", "Informed", "Informé")})</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border-subtle)]">
                  {schedule.raci_matrix.map((row) => (
                    <tr key={row.task_id} className="bg-[var(--surface-card)]">
                      <td className="px-3 py-2 font-mono font-semibold">{row.wbs_code}</td>
                      <td className="px-3 py-2 font-medium text-zinc-900 dark:text-zinc-100">
                        {row.title}
                      </td>
                      <td className="px-3 py-2 text-zinc-700 dark:text-zinc-300">{row.responsible}</td>
                      <td className="px-3 py-2 text-zinc-700 dark:text-zinc-300">{row.accountable}</td>
                      <td className="px-3 py-2 text-zinc-600 dark:text-zinc-400">{row.consulted}</td>
                      <td className="px-3 py-2 text-zinc-600 dark:text-zinc-400">{row.informed}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      ) : loading ? (
        <p className="text-xs text-zinc-500">
          {tri(
            locale,
            "A calcular cronograma PIP (CPM/PERT)…",
            "Calculating PIP CPM/PERT schedule…",
            "Calcul du calendrier PIP (CPM/PERT)…",
          )}
        </p>
      ) : (
        <div className="flex flex-col items-center justify-center border border-dashed border-[var(--border-subtle)] px-6 py-8 text-center">
          <Network className="mb-2 h-8 w-8 text-zinc-400" />
          <p className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
            {tri(
              locale,
              "Ainda não existem pacotes WBS nem dependências estruturadas.",
              "No WBS packages or milestones structured yet.",
              "Aucun lot WBS ni jalon structuré pour le moment.",
            )}
          </p>
          <p className="mt-1 flex items-center gap-1 text-xs text-zinc-500">
            <CalendarClock className="h-3.5 w-3.5" />
            {tri(
              locale,
              "Clique em 'Gerar WBS UNIDO (8 Marcos)' para inicializar o caminho crítico e a Matriz RACI.",
              "Click 'Seed UNIDO WBS' above to generate the 8-milestone critical path & RACI matrix.",
              "Cliquez sur « Générer WBS ONUDI » ci-dessus pour générer le chemin critique et la matrice RACI.",
            )}
          </p>
        </div>
      )}
    </Card>
  );
}
