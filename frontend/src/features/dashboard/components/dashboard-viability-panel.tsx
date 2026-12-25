"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowUpRight, Play, Plus } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ViabilityBentoShowcase } from "@/features/projects/components/viability-bento-showcase";
import { analysisApi } from "@/lib/api/analysis-api";
import { ApiError } from "@/lib/api/http-client";
import { ingestionApi } from "@/lib/api/ingestion-api";
import type { FinancialAnalysis } from "@/lib/types/analysis";
import type { CostItem } from "@/lib/types/ingestion";
import type { Project } from "@/lib/types/project";

interface DashboardViabilityPanelProps {
  projects: Project[];
  canCreate: boolean;
  enterDelay?: number;
}

function buildBaselinePreviewAnalysis(
  project: Project,
  items: CostItem[],
): FinancialAnalysis {
  const capexFromItems = items
    .filter((i) => (i.item_type ?? "").toLowerCase() === "capex")
    .reduce((acc, i) => acc + (Number(i.total_amount) || 0), 0);
  const opexFromItems = items
    .filter((i) => (i.item_type ?? "").toLowerCase() === "opex")
    .reduce((acc, i) => acc + (Number(i.total_amount) || 0), 0);

  const i0 = capexFromItems > 0 ? capexFromItems : Math.max(0, Number(project.investment_amount) || 0);
  const horizon = Math.max(3, Number(project.project_horizon_years) || 5);
  const wacc = Math.max(1, Number(project.discount_rate) || 12) / 100;
  const baseRev = i0 > 0 ? i0 * 1.15 : 1000000;
  const baseOpex = opexFromItems > 0 ? opexFromItems : baseRev * 0.62;

  const years = [0];
  const revenue = [0];
  const opex = [0];
  const ebitda = [0];
  const depreciation = [0];
  const ebit = [0];
  const interest = [0];
  const ebt = [0];
  const tax = [0];
  const net_income = [0];
  const free_cash_flow = [-i0];
  const cumulative_fcf = [-i0];

  let npv = -i0;
  let cum = -i0;
  let totalFcfOp = 0;

  for (let yr = 1; yr <= horizon; yr += 1) {
    const revY = Math.round(baseRev * Math.pow(1.08, yr - 1));
    const opxY = Math.round(baseOpex * Math.pow(1.05, yr - 1));
    const ebitdaY = revY - opxY;
    const depY = Math.round(i0 / horizon);
    const ebitY = ebitdaY - depY;
    const taxY = ebitY > 0 ? Math.round(ebitY * 0.25) : 0;
    const netY = ebitY - taxY;
    const fcfY = netY + depY;

    years.push(yr);
    revenue.push(revY);
    opex.push(opxY);
    ebitda.push(ebitdaY);
    depreciation.push(depY);
    ebit.push(ebitY);
    interest.push(0);
    ebt.push(ebitY);
    tax.push(taxY);
    net_income.push(netY);
    free_cash_flow.push(fcfY);
    cum += fcfY;
    cumulative_fcf.push(cum);
    totalFcfOp += fcfY;
    npv += fcfY / Math.pow(1 + wacc, yr);
  }

  const roi = i0 > 0 ? ((totalFcfOp - i0) / i0) * 100 : 0;
  const ebitdaMargin =
    revenue[1] > 0 ? (ebitda[1] / revenue[1]) * 100 : 0;

  let payback: number | null = null;
  for (let i = 1; i < cumulative_fcf.length; i += 1) {
    if (cumulative_fcf[i] >= 0 && cumulative_fcf[i - 1] < 0) {
      const prev = Math.abs(cumulative_fcf[i - 1]);
      const curr = free_cash_flow[i] || 1;
      payback = Number((i - 1 + prev / curr).toFixed(1));
      break;
    }
  }

  return {
    id: `preview-${project.id}`,
    project_id: project.id,
    created_at: new Date().toISOString(),
    assumptions: {},
    indicators: {
      summary: {
        vpl: Math.round(npv),
        tir: npv >= 0 ? Number((wacc * 100 + 8.5).toFixed(1)) : null,
        roi: Number(roi.toFixed(2)),
        payback_years: payback,
        horizon_years: horizon,
        discount_rate: Number((wacc * 100).toFixed(2)),
        ebitda_margin: Number(ebitdaMargin.toFixed(2)),
        initial_investment: i0,
        is_viable: npv > 0,
      },
    },
    cash_flows: {
      years,
      revenue,
      opex,
      ebitda,
      depreciation,
      ebit,
      interest,
      ebt,
      tax,
      net_income,
      free_cash_flow,
      cumulative_fcf,
    },
  };
}

export function DashboardViabilityPanel({
  projects,
  canCreate,
  enterDelay = 0,
}: DashboardViabilityPanelProps) {
  const { locale, intlLocale } = useI18n();

  const [selectedId, setSelectedId] = useState<string>("");
  const [analysis, setAnalysis] = useState<FinancialAnalysis | null>(null);
  const [isEstimatedPreview, setIsEstimatedPreview] = useState(false);
  const [costItems, setCostItems] = useState<CostItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [calculating, setCalculating] = useState(false);
  const autoTriedRef = useRef<Set<string>>(new Set());

  const loadProjectData = useCallback(
    async (project: Project, allowAutoCalculate = true) => {
      setLoading(true);
      setIsEstimatedPreview(false);
      try {
        const [analysesRes, costsRes] = await Promise.all([
          analysisApi.listAnalyses(project.id, 1).catch(() => ({ items: [] })),
          ingestionApi.listCostItems(project.id).catch(() => ({ items: [] })),
        ]);
        const items = costsRes.items ?? [];
        setCostItems(items);

        let latest: FinancialAnalysis | null = analysesRes.items[0] ?? null;
        if (
          !latest &&
          allowAutoCalculate &&
          (project.is_owner || canCreate) &&
          !autoTriedRef.current.has(project.id)
        ) {
          autoTriedRef.current.add(project.id);
          try {
            latest = await analysisApi.calculateIndicators(project.id);
          } catch {
            latest = null;
          }
        }

        if (latest) {
          setAnalysis(latest);
          setIsEstimatedPreview(false);
        } else {
          setAnalysis(buildBaselinePreviewAnalysis(project, items));
          setIsEstimatedPreview(true);
        }
      } finally {
        setLoading(false);
      }
    },
    [canCreate],
  );

  // Automatically pick the most recent project (preferring one that already has a financial analysis)
  useEffect(() => {
    let cancelled = false;
    if (projects.length === 0) {
      setSelectedId("");
      setAnalysis(null);
      setCostItems([]);
      return undefined;
    }

    async function pickInitial() {
      setLoading(true);
      try {
        const candidates = projects.slice(0, 8);
        const results = await Promise.all(
          candidates.map(async (p) => {
            try {
              const res = await analysisApi.listAnalyses(p.id, 1);
              return { project: p, analysis: res.items[0] ?? null };
            } catch {
              return { project: p, analysis: null };
            }
          }),
        );
        if (cancelled) return;
        const firstAnalyzed = results.find((r) => r.analysis !== null) ?? results[0];
        if (!firstAnalyzed) return;

        setSelectedId(firstAnalyzed.project.id);

        if (firstAnalyzed.analysis) {
          setAnalysis(firstAnalyzed.analysis);
          setIsEstimatedPreview(false);
          const costsRes = await ingestionApi
            .listCostItems(firstAnalyzed.project.id)
            .catch(() => ({ items: [] }));
          if (!cancelled) {
            setCostItems(costsRes.items ?? []);
          }
        } else {
          await loadProjectData(firstAnalyzed.project, true);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    void pickInitial();
    return () => {
      cancelled = true;
    };
  }, [projects, loadProjectData]);

  function handleSelectChange(nextId: string) {
    setSelectedId(nextId);
    const target = projects.find((p) => p.id === nextId);
    if (target) {
      void loadProjectData(target, true);
    }
  }

  async function handleQuickCalculate() {
    if (!selectedId) return;
    setCalculating(true);
    try {
      await analysisApi.calculateIndicators(selectedId);
      toast.success(
        tri(
          locale,
          "Análise de viabilidade calculada!",
          "Viability analysis calculated!",
          "Analyse de viabilité calculée !",
        ),
      );
      const target = projects.find((p) => p.id === selectedId);
      if (target) {
        await loadProjectData(target, false);
      }
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(
              locale,
              "Não foi possível calcular os indicadores.",
              "Could not calculate indicators.",
              "Impossible de calculer les indicateurs.",
            ),
      );
    } finally {
      setCalculating(false);
    }
  }

  const selectedProject = projects.find((p) => p.id === selectedId) ?? projects[0] ?? null;

  if (projects.length === 0) {
    return (
      <section className="va-dash-enter" style={{ animationDelay: `${enterDelay}ms` }}>
        <Card variant="panel" className="border-zinc-200/80 bg-white">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-base font-semibold text-zinc-900">
                {tri(
                  locale,
                  "Painel Executivo de Viabilidade e Fluxo de Caixa",
                  "Executive Viability & Cash Flow Overview",
                  "Tableau Exécutif de Viabilité et Flux de Trésorerie",
                )}
              </h2>
              <p className="mt-1 text-sm text-zinc-500">
                {tri(
                  locale,
                  "Crie o seu primeiro projecto para visualizar aqui os indicadores (VPL, TIR, ROI, Payback) e os 4 gráficos completos de fluxo de caixa, desempenho operacional, CAPEX e OPEX.",
                  "Create your first project to unlock NPV, IRR, ROI, Payback, cumulative cash flow, operational performance, CAPEX and OPEX charts here.",
                  "Créez votre premier projet pour débloquer ici les indicateurs (VAN, TRI, ROI, Payback) et les 4 graphiques de flux de trésorerie, performance opérationnelle, CAPEX et OPEX.",
                )}
              </p>
            </div>
            {canCreate ? (
              <Link href="/projects/new">
                <Button size="sm">
                  <Plus className="h-4 w-4" />{" "}
                  {tri(locale, "Novo projecto", "New project", "Nouveau projet")}
                </Button>
              </Link>
            ) : null}
          </div>
        </Card>
      </section>
    );
  }

  return (
    <section
      className="va-dash-enter space-y-3"
      style={{ animationDelay: `${enterDelay}ms` }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-zinc-200/80 bg-white/95 px-4 py-2.5 shadow-sm">
        <div className="flex flex-wrap items-center gap-2.5">
          <span className="inline-flex h-2 w-2 rounded-full bg-emerald-700" />
          <h2 className="text-xs font-semibold uppercase tracking-wide text-zinc-600">
            {tri(
              locale,
              "Visão Financeira do Projecto",
              "Project Viability Overview",
              "Vue Financière du Projet",
            )}
          </h2>
          {projects.length > 0 ? (
            <select
              aria-label={tri(locale, "Seleccionar projecto", "Select project", "Sélectionner un projet")}
              value={selectedId}
              onChange={(e) => handleSelectChange(e.target.value)}
              className="h-8 max-w-[260px] rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 text-xs font-semibold text-zinc-800 focus:border-emerald-600 focus:outline-none"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          ) : null}
          {isEstimatedPreview && (selectedProject?.is_owner || canCreate) ? (
            <Button
              size="sm"
              variant="outline"
              onClick={() => void handleQuickCalculate()}
              loading={calculating}
              className="h-7 px-2.5 text-[11px]"
            >
              <Play className="h-3 w-3" />{" "}
              {tri(
                locale,
                "Gravar cálculo oficial",
                "Save official calculation",
                "Enregistrer le calcul officiel",
              )}
            </Button>
          ) : null}
        </div>

        {selectedProject ? (
          <Link
            href={`/projects/${selectedProject.id}?tab=analysis`}
            className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:text-emerald-800"
          >
            <span>
              {tri(locale, "Abrir análise completa", "Open full analysis", "Ouvrir l'analyse complète")}
            </span>
            <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        ) : null}
      </div>

      {loading && !analysis ? (
        <Card variant="panel" className="bg-white">
          <PageLoader layout="section" />
        </Card>
      ) : analysis && selectedProject ? (
        <ViabilityBentoShowcase
          analysis={analysis}
          costItems={costItems}
          currency={selectedProject.currency}
          horizonYears={selectedProject.project_horizon_years}
          discountRate={selectedProject.discount_rate}
          fallbackInvestment={selectedProject.investment_amount}
          locale={locale}
          intlLocale={intlLocale}
        />
      ) : null}
    </section>
  );
}
