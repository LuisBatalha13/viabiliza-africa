"use client";

import { ArrowRight, Check, Layers, SlidersHorizontal } from "lucide-react";

import { tri } from "@/i18n/tri";
import type { Project } from "@/lib/types/project";
import { cn } from "@/lib/utils/cn";

export type ProjectUiMode = "essential" | "institutional";

interface StepDef {
  id: "overview" | "ingestion" | "analysis" | "reports" | "investcontrol";
  num: number;
  labelPt: string;
  labelEn: string;
  labelFr: string;
  done: boolean;
}

export function ProjectGuidedStepper({
  project,
  activeTab,
  onSelectTab,
  uiMode,
  onToggleMode,
  locale,
}: {
  project: Project;
  activeTab: string;
  onSelectTab: (tabId: string) => void;
  uiMode: ProjectUiMode;
  onToggleMode: (mode: ProjectUiMode) => void;
  locale: string;
}) {
  const opening = parseFloat(project.investment_amount || "0") || 0;
  const spent = parseFloat(project.spent_total || "0") || 0;
  const step1Done = Boolean(project.name && project.sector && opening > 0);
  const step2Done = spent > 0 || Boolean(project.has_approved_budget);
  const step3Done =
    project.status === "analyzed" ||
    project.status === "submitted" ||
    project.status === "approved" ||
    project.status === "completed";
  const step4Done = project.status === "submitted" || project.status === "approved" || project.status === "completed";

  const step5Done = project.status === "approved";

  const steps: StepDef[] = [
    { id: "overview", num: 1, labelPt: "Perfil & Sector", labelEn: "Profile & Sector", labelFr: "Profil & Secteur", done: step1Done },
    { id: "ingestion", num: 2, labelPt: "Custos & Orçamento", labelEn: "Costs & Budget", labelFr: "Coûts & Budget", done: step2Done },
    { id: "analysis", num: 3, labelPt: "Análise & Retorno", labelEn: "Viability & ROI", labelFr: "Viabilité & ROI", done: step3Done },
    { id: "reports", num: 4, labelPt: "Dossier & PDF Banco", labelEn: "Bankable Dossier", labelFr: "Dossier Bancable", done: step4Done },
    { id: "investcontrol", num: 5, labelPt: "InvestControl 360", labelEn: "InvestControl 360", labelFr: "InvestControl 360", done: step5Done },
  ];

  const nextStep =
    steps.find((s) => !s.done && s.id !== activeTab) ??
    steps.find((s) => s.id === "reports" && activeTab !== "reports") ??
    steps[3]!;

  return (
    <div className="flex flex-col gap-2.5 rounded-xl border border-teal-200/70 bg-gradient-to-r from-teal-50/60 via-white to-slate-50/70 px-3.5 py-2.5 shadow-sm sm:flex-row sm:items-center sm:justify-between">
      <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
        {steps.map((step, idx) => {
          const isCurrent = activeTab === step.id;
          return (
            <div key={step.id} className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => onSelectTab(step.id)}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium transition",
                  isCurrent
                    ? "bg-[#011636] text-white shadow-sm"
                    : step.done
                      ? "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200 hover:bg-emerald-100"
                      : "bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-50",
                )}
              >
                <span
                  className={cn(
                    "inline-flex h-4 w-4 items-center justify-center rounded-full text-[10px] font-bold",
                    isCurrent
                      ? "bg-emerald-600 text-[#011636]"
                      : step.done
                        ? "bg-emerald-600 text-white"
                        : "bg-slate-200 text-slate-700",
                  )}
                >
                  {step.done && !isCurrent ? <Check className="h-2.5 w-2.5" /> : step.num}
                </span>
                <span>{tri(locale, step.labelPt, step.labelEn, step.labelFr)}</span>
              </button>
              {idx < steps.length - 1 ? <span className="hidden text-slate-300 sm:inline">→</span> : null}
            </div>
          );
        })}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {activeTab !== nextStep.id ? (
          <button
            type="button"
            onClick={() => onSelectTab(nextStep.id)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-teal-800"
          >
            <span>
              {tri(
                locale,
                `Próximo passo: ${nextStep.labelPt}`,
                `Next: ${nextStep.labelEn}`,
                `Suivant : ${nextStep.labelFr}`,
              )}
            </span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        ) : null}

        <div
          className="inline-flex rounded-lg border border-slate-200 bg-white p-0.5 shadow-xs"
          role="group"
          aria-label={tri(locale, "Modo de visualização", "Interface mode", "Mode d'affichage")}
        >
          <button
            type="button"
            onClick={() => onToggleMode("essential")}
            className={cn(
              "inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-[11px] font-semibold transition",
              uiMode === "essential"
                ? "bg-teal-700 text-white shadow-xs"
                : "text-slate-600 hover:text-slate-900",
            )}
            title={tri(
              locale,
              "Vista simplificada focada nos 4 passos principais",
              "Simplified view with essential steps only",
              "Vue simplifiée centrée sur les 4 étapes essentielles",
            )}
          >
            <SlidersHorizontal className="h-3 w-3" />
            <span>{tri(locale, "Essencial", "Essential", "Essentiel")}</span>
          </button>
          <button
            type="button"
            onClick={() => onToggleMode("institutional")}
            className={cn(
              "inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-[11px] font-semibold transition",
              uiMode === "institutional"
                ? "bg-[#011636] text-white shadow-xs"
                : "text-slate-600 hover:text-slate-900",
            )}
            title={tri(
              locale,
              "Vista completa com Dossier, Colaboração, Monte Carlo e Financiamento",
              "Full view with Dossier, Collaboration, Monte Carlo and Financing",
              "Vue complète avec Dossier, Collaboration, Monte Carlo et Financement",
            )}
          >
            <Layers className="h-3 w-3" />
            <span>{tri(locale, "Institucional", "Institutional", "Institutionnel")}</span>
          </button>
        </div>
      </div>
    </div>
  );
}
