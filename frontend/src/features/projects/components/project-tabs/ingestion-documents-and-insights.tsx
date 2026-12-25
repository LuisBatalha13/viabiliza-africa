"use client";

import { FileText, QrCode, SlidersHorizontal } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { ProjectScrollPanel } from "@/features/projects/components/project-scroll-panel";
import { tri } from "@/i18n/tri";
import type { Budget, ProformaInvoice } from "@/lib/types/ingestion";
import type { Project } from "@/lib/types/project";

interface IngestionDocumentsSectionProps {
  project: Project;
  budgets: Budget[];
  proformas: ProformaInvoice[];
  canEdit: boolean;
  locale: string;
  intlLocale: string;
  approvingBudgetId: string | null;
  generatingProformaId: string | null;
  t: (key: string, vars?: Record<string, string | number>) => string;
  fmtMoney: (amount: string | number | undefined, currency?: string) => string;
  budgetStatusLabel: (status: string) => string;
  onSelectQrBudget: (budget: Budget) => void;
  onSelectQrProforma: (invoice: ProformaInvoice) => void;
  onGenerateProforma: (budgetId: string) => void;
  onApproveBudget: (budgetId: string) => void;
}

export function IngestionDocumentsSection({
  project,
  budgets,
  proformas,
  canEdit,
  locale,
  intlLocale,
  approvingBudgetId,
  generatingProformaId,
  t,
  fmtMoney,
  budgetStatusLabel,
  onSelectQrBudget,
  onSelectQrProforma,
  onGenerateProforma,
  onApproveBudget,
}: IngestionDocumentsSectionProps) {
  return (
    <div className="grid gap-4 xl:grid-cols-2">
      <Card variant="panel">
        <CardHeader
          compact
          title={t("ingestion.budgets")}
          description={t("ingestion.budgetsDesc", { count: budgets.length })}
        />
        {budgets.length === 0 ? (
          <EmptyState compact title={t("ingestion.noBudgets")} description={t("ingestion.noBudgetsDesc")} />
        ) : (
          <ul className="space-y-2">
            {budgets.map((budget) => (
              <li
                key={budget.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-zinc-100 bg-zinc-50/50 px-3 py-2.5 text-sm"
              >
                <div className="min-w-0">
                  <p className="font-semibold">
                    {budget.budget_number || budget.title} —{" "}
                    {fmtMoney(budget.total_amount, budget.currency || project.currency)}
                  </p>
                  <p className="text-xs text-zinc-500">{budgetStatusLabel(budget.status)}</p>
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <Badge variant={budget.status === "approved" ? "success" : "default"}>
                    {budgetStatusLabel(budget.status)}
                  </Badge>
                  {budget.qr_code_image ? (
                    <Button size="sm" variant="outline" onClick={() => onSelectQrBudget(budget)}>
                      <QrCode className="h-4 w-4" />
                    </Button>
                  ) : null}
                  {canEdit && budget.status === "approved" ? (
                    <Button
                      size="sm"
                      variant="secondary"
                      loading={generatingProformaId === budget.id}
                      onClick={() => onGenerateProforma(budget.id)}
                    >
                      <FileText className="h-4 w-4" />
                    </Button>
                  ) : null}
                  {canEdit && budget.status !== "approved" ? (
                    <Button
                      size="sm"
                      loading={approvingBudgetId === budget.id}
                      onClick={() => onApproveBudget(budget.id)}
                    >
                      {tri(locale, "Aprovar", "Approve", "Approuver")}
                    </Button>
                  ) : null}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card variant="panel">
        <CardHeader
          compact
          title={t("ingestion.proformas")}
          description={tri(
            locale,
            `${proformas.length} fatura(s) · UC17`,
            `${proformas.length} invoice(s) · UC17`,
            `${proformas.length} facture(s) · UC17`,
          )}
        />
        {proformas.length === 0 ? (
          <EmptyState compact title={t("ingestion.noProformas")} description={t("ingestion.noProformasDesc")} />
        ) : (
          <ul className="space-y-2">
            {proformas.map((invoice) => (
              <li
                key={invoice.id}
                className="flex items-center justify-between gap-2 rounded-xl border border-zinc-100 px-3 py-2.5 text-sm"
              >
                <div className="min-w-0">
                  <p className="truncate font-semibold">
                    {invoice.invoice_number} — {invoice.client_name}
                  </p>
                  <p className="text-xs text-zinc-500">
                    {fmtMoney(invoice.total_amount, invoice.currency || project.currency)} ·{" "}
                    {new Date(invoice.issued_at).toLocaleDateString(intlLocale)}
                  </p>
                </div>
                {invoice.qr_code_image ? (
                  <Button size="sm" variant="outline" onClick={() => onSelectQrProforma(invoice)}>
                    <QrCode className="h-4 w-4" />
                  </Button>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}

interface IngestionInsightsSectionProps {
  project: Project;
  canEdit: boolean;
  locale: string;
  generatingInsights: boolean;
  t: (key: string, vars?: Record<string, string | number>) => string;
  onGenerateInsights: () => void;
}

export function IngestionInsightsSection({
  project,
  canEdit,
  locale,
  generatingInsights,
  t,
  onGenerateInsights,
}: IngestionInsightsSectionProps) {
  return (
    <Card variant="panel">
      <CardHeader compact title={t("ingestion.insights")} description={t("ingestion.insightsDesc")} />
      <div className="space-y-4">
        {canEdit ? (
          <Button loading={generatingInsights} size="sm" onClick={onGenerateInsights}>
            <SlidersHorizontal className="h-4 w-4" /> {t("common.generate")}
          </Button>
        ) : null}
        {project.mission || project.vision ? (
          <div className="grid gap-3 md:grid-cols-2">
            {project.mission ? (
              <div className="rounded-xl border border-teal-100 bg-teal-50/40 p-4">
                <p className="text-[10px] font-bold uppercase text-teal-800">
                  {tri(locale, "Missão", "Mission", "Mission")}
                </p>
                <p className="mt-2 text-sm leading-relaxed">{project.mission}</p>
              </div>
            ) : null}
            {project.vision ? (
              <div className="rounded-xl border border-teal-100 bg-teal-50/40 p-4">
                <p className="text-[10px] font-bold uppercase text-teal-800">
                  {tri(locale, "Visão", "Vision", "Vision")}
                </p>
                <p className="mt-2 text-sm leading-relaxed">{project.vision}</p>
              </div>
            ) : null}
          </div>
        ) : (
          <EmptyState
            compact
            title={tri(locale, "Sem insights ainda", "No insights yet", "Aucun aperçu pour le moment")}
            description={tri(
              locale,
              "Gere Missão, Visão, SWOT e riscos automaticamente.",
              "Generate Mission, Vision, SWOT and risks automatically.",
              "Générez automatiquement Mission, Vision, SWOT et risques.",
            )}
          />
        )}
        {(project.core_values?.length ?? 0) > 0 ? (
          <ul className="grid gap-2 sm:grid-cols-2">
            {project.core_values!.map((value) => (
              <li key={value} className="rounded-lg border bg-zinc-50/80 px-3 py-2 text-sm">
                {value}
              </li>
            ))}
          </ul>
        ) : null}
        {project.swot_analysis && Object.keys(project.swot_analysis).length > 0 ? (
          <div className="grid gap-3 sm:grid-cols-2">
            {(["strengths", "weaknesses", "opportunities", "threats"] as const).map((key) => {
              const labels = {
                strengths: tri(locale, "Forças", "Strengths", "Forces"),
                weaknesses: tri(locale, "Fraquezas", "Weaknesses", "Faiblesses"),
                opportunities: tri(locale, "Oportunidades", "Opportunities", "Opportunités"),
                threats: tri(locale, "Ameaças", "Threats", "Menaces"),
              };
              const swotItems = project.swot_analysis?.[key] ?? [];
              if (!swotItems.length) return null;
              return (
                <div key={key} className="rounded-xl border bg-white p-3 shadow-sm">
                  <p className="text-[10px] font-bold uppercase text-zinc-600">{labels[key]}</p>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-sm">
                    {swotItems.map((entry) => (
                      <li key={entry}>{entry}</li>
                    ))}
                  </ul>
                </div>
              );
            })}
          </div>
        ) : null}
        {(project.risk_register?.length ?? 0) > 0 ? (
          <ProjectScrollPanel maxHeight="max-h-[240px]">
            <ul className="space-y-2 p-2">
              {project.risk_register!.map((risk) => (
                <li key={risk.code} className="rounded-lg border bg-white p-3 text-sm">
                  <p className="font-semibold">{risk.title}</p>
                  <p className="text-xs text-zinc-500">{risk.severity}</p>
                  <p className="mt-1 text-zinc-700">{risk.mitigation}</p>
                </li>
              ))}
            </ul>
          </ProjectScrollPanel>
        ) : null}
        {(project.aipex_incentives?.length ?? 0) > 0 ? (
          <ul className="grid gap-2 sm:grid-cols-2">
            {project.aipex_incentives!.map((inc) => (
              <li
                key={inc.code}
                className="rounded-xl border border-teal-100 bg-teal-50/40 p-3 text-sm"
              >
                <p className="font-semibold">{inc.title}</p>
                <p className="mt-1 text-zinc-700">{inc.description}</p>
              </li>
            ))}
          </ul>
        ) : null}
      </div>
    </Card>
  );
}
