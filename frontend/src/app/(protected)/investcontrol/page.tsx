"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Activity, AlertTriangle, ArrowRight, CheckCircle2, ArrowUpRight } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { investControlApi } from "@/lib/api/investcontrol-api";
import { projectsApi } from "@/lib/api/projects-api";
import type { InvestControlPortfolioItem } from "@/lib/types/investcontrol";
import type { Project } from "@/lib/types/project";

export default function InvestControlTerminalPage() {
  const { formatMoney, locale } = useI18n();
  const [items, setItems] = useState<InvestControlPortfolioItem[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [activatingId, setActivatingId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [portRes, projRes] = await Promise.all([
        investControlApi.portfolio(),
        projectsApi.list({ limit: 50 }),
      ]);
      setItems(portRes.items ?? []);
      setProjects(projRes.items ?? []);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Erro ao carregar Terminal InvestControl 360",
              "Error loading InvestControl 360 Terminal",
              "Erreur lors du chargement du Terminal InvestControl 360",
            ),
      );
    } finally {
      setLoading(false);
    }
  }, [locale]);

  useEffect(() => {
    void load();
  }, [load]);

  async function quickActivate(projectId: string) {
    setActivatingId(projectId);
    try {
      await investControlApi.activate(projectId, { approval_source: "project_approval", seed_wbs_if_empty: true }, locale);
      toast.success(
        tri(
          locale,
          "Estudo aprovado e projecto activado no Terminal InvestControl 360!",
          "Study approved and project activated in InvestControl 360 Terminal!",
          "Étude approuvée et projet activé dans le Terminal InvestControl 360 !",
        ),
      );
      await load();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : tri(locale, "Erro ao activar", "Error activating", "Erreur lors de l'activation"));
    } finally {
      setActivatingId(null);
    }
  }

  const activeIds = new Set(items.map((i) => i.project_id));
  const pendingActivation = projects.filter((p) => !activeIds.has(p.id));

  return (
    <div className="mx-auto max-w-6xl space-y-6 pb-10">
      <section className="rounded-2xl border border-[#0B2265]/20 bg-gradient-to-r from-[#07163B] via-[#0B2265] to-[#0f3d4c] p-6 text-white shadow-md">
        <p className="text-[11px] font-bold uppercase tracking-[0.22em] text-teal-300">
          TERMINAL VIABILIZA+ INVESTCONTROL 360 · PIPM / EXECUTE
        </p>
        <div className="mt-2 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold sm:text-3xl">
              {tri(
                locale,
                "Terminal de Execução & Performance Pós-Aprovação",
                "Post-Approval Investment Control Terminal",
                "Terminal de Pilotage & Performance Post-Approbation",
              )}
            </h1>
            <p className="mt-1.5 max-w-2xl text-sm text-slate-200">
              {tri(
                locale,
                "Monitorização executiva activada imediatamente após aprovação do estudo: Linha de Base congelada, Curva S EVM (CPI/SPI), controlo analítico CAP-*/OPE-*, Change Orders e Covenants bancários.",
                "Unified SADC execution cockpit triggered immediately upon study approval: Immutable Baseline, S-Curve EVM (CPI/SPI), CAP-*/OPE-* ledger, Change Orders & Covenant gates.",
                "Cockpit unifié d'exécution activé dès l'approbation de l'étude : Référentiel figé, Courbe en S EVM (CPI/SPI), suivi analytique CAP-*/OPE-*, avenants et covenants bancaires.",
              )}
            </p>
          </div>
          <Badge variant="info" className="bg-white/15 text-white border-white/25">
            {items.length} {tri(locale, "projectos em execução", "active executions", "projets en exécution")}
          </Badge>
        </div>
      </section>

      {loading ? (
        <PageLoader
          layout="embedded"
          message={tri(
            locale,
            "A carregar carteira InvestControl 360...",
            "Loading InvestControl 360 portfolio...",
            "Chargement du portefeuille InvestControl 360...",
          )}
        />
      ) : (
        <>
          {items.length === 0 ? (
            <EmptyState
              title={tri(
                locale,
                "Nenhum projecto activado no InvestControl 360",
                "No projects activated in InvestControl 360 yet",
                "Aucun projet activé dans InvestControl 360",
              )}
              description={tri(
                locale,
                "Aprove um estudo de viabilidade abaixo (ou dentro do projecto) para congelar a linha de base e iniciar a gestão pós-aprovação.",
                "Approve a feasibility study below or inside any project to freeze its baseline and launch EVM & Covenant monitoring.",
                "Approuvez une étude de faisabilité ci-dessous ou dans un projet pour figer le référentiel et lancer le suivi EVM & Covenants.",
              )}
            />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {items.map((item) => (
                <Card key={item.project_id} variant="panel" className="space-y-3 border-slate-200 p-5">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="text-xs font-semibold uppercase text-teal-700">
                        {item.company_name} · {item.country} · {tri(locale, "Linha de Base", "Baseline", "Référentiel")} v{item.baseline_version}
                      </p>
                      <h2 className="text-lg font-bold text-[#0B2265]">{item.project_name}</h2>
                    </div>
                    {item.covenant_breaches > 0 ? (
                      <Badge variant="danger">
                        <AlertTriangle className="mr-1 h-3 w-3" /> {item.covenant_breaches} {tri(locale, "Covenant(s)", "Covenant(s)", "Covenant(s)")}
                      </Badge>
                    ) : (
                      <Badge variant="success">
                        <CheckCircle2 className="mr-1 h-3 w-3" /> {tri(locale, "Em Conformidade", "Compliant", "Conforme")}
                      </Badge>
                    )}
                  </div>

                  <div className="grid grid-cols-4 gap-2 rounded-xl bg-slate-50 p-3 text-xs">
                    <div>
                      <p className="text-slate-500">BAC</p>
                      <p className="font-bold tabular-nums text-slate-900">{formatMoney(item.bac, item.currency)}</p>
                    </div>
                    <div>
                      <p className="text-slate-500">{tri(locale, "Realizado", "Actual", "Réalisé")}</p>
                      <p className="font-bold tabular-nums text-amber-700">{formatMoney(item.ac, item.currency)}</p>
                    </div>
                    <div>
                      <p className="text-slate-500">CPI / SPI</p>
                      <p className="font-bold tabular-nums text-[#0B2265]">
                        {item.cpi != null ? item.cpi.toFixed(2) : "—"} / {item.spi != null ? item.spi.toFixed(2) : "—"}
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-500">{tri(locale, "Físico", "Physical", "Physique")}</p>
                      <p className="font-bold tabular-nums text-emerald-700">
                        {(item.weighted_physical_pct ?? 0).toFixed(0)}%
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center justify-between pt-1 text-xs">
                    <span className="flex items-center gap-1.5 text-slate-500">
                      <Activity className="h-3.5 w-3.5" />
                      {item.billing_connected
                        ? tri(locale, "ERP Conectado", "ERP Connected", "ERP Connecté")
                        : tri(locale, "Medição Manual / Sem ERP", "Manual Log / No ERP", "Saisie manuelle / Sans ERP")}
                    </span>
                    <Link
                      href={`/projects/${item.project_id}?tab=investcontrol`}
                      className="inline-flex items-center gap-1 font-bold text-[#0B2265] hover:underline"
                    >
                      {tri(locale, "Abrir Cockpit 360", "Open Cockpit 360", "Ouvrir le Cockpit 360")} <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </div>
                </Card>
              ))}
            </div>
          )}

          {pendingActivation.length > 0 ? (
            <section className="space-y-3 pt-2">
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-700">
                {tri(
                  locale,
                  "Estudos Prontos para Aprovação & Transição Imediata",
                  "Studies Ready for Approval & Immediate Transition",
                  "Études prêtes pour approbation & transition immédiate",
                )}
              </h2>
              <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
                {pendingActivation.slice(0, 6).map((p) => (
                  <Card key={p.id} variant="panel" className="flex flex-col justify-between gap-3 p-4">
                    <div>
                      <p className="text-[11px] font-semibold uppercase text-slate-500">{p.company_name} · {p.country}</p>
                      <h3 className="font-bold text-slate-900">{p.name}</h3>
                      <p className="mt-1 text-xs text-slate-600">
                        {tri(locale, "CAPEX Base", "Base CAPEX", "CAPEX de base")}: {formatMoney(parseFloat(p.investment_amount || "0"), p.currency)}
                      </p>
                    </div>
                    <Button
                      size="sm"
                      loading={activatingId === p.id}
                      onClick={() => void quickActivate(p.id)}
                      className="w-full"
                    >
                      <ArrowUpRight className="h-3.5 w-3.5" />
                      {tri(
                        locale,
                        "Aprovar & Activar InvestControl 360",
                        "Approve & Activate InvestControl 360",
                        "Approuver & Activer InvestControl 360",
                      )}
                    </Button>
                  </Card>
                ))}
              </div>
            </section>
          ) : null}
        </>
      )}
    </div>
  );
}
