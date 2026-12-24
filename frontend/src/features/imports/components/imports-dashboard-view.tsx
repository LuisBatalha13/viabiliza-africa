"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import {
  AlertTriangle,
  ArrowUpRight,
  Bell,
  BellPlus,
  BellRing,
  CheckCircle2,
  Database,
  Download,
  Factory,
  Globe2,
  Layers,
  Plus,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Trash2,
  TrendingUp,
} from "lucide-react";

import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { localizeCountry, localizeIneCategory } from "@/lib/i18n/project-labels";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { PageLoader } from "@/components/ui/spinner";
import { ApiError } from "@/lib/api/http-client";
import { importsApi } from "@/lib/api/imports-api";
import {
  alertTypeLabel,
  fmtCompactMoney,
  scrBadge,
  severityVariant,
} from "@/features/imports/components/imports-dashboard-helpers";
import { ImportsDataTab } from "@/features/imports/components/imports-data-tab";
import { ImportsRuleModal } from "@/features/imports/components/imports-rule-modal";
import type {
  ImportAlertItem,
  ImportCategoryMetric,
  ImportDashboardResponse,
  ImportStatisticRecord,
} from "@/lib/types/imports";

type TabId = "radar" | "industrialization" | "alerts" | "data";

export function ImportsDashboardView() {
  const { locale, intlLocale } = useI18n();
  const searchParams = useSearchParams();
  const initialTab = (searchParams.get("tab") as TabId | null) || "radar";
  const [tab, setTab] = useState<TabId>(
    ["radar", "industrialization", "alerts", "data"].includes(initialTab) ? initialTab : "radar",
  );
  const [displayCcy, setDisplayCcy] = useState<"AOA" | "USD">("USD");
  const [search, setSearch] = useState("");
  const [alertFilter, setAlertFilter] = useState<"all" | "active" | "acknowledged" | "resolved">("all");

  const [dashboard, setDashboard] = useState<ImportDashboardResponse | null>(null);
  const [statistics, setStatistics] = useState<ImportStatisticRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [evaluating, setEvaluating] = useState(false);

  // Modal de nova regra de alerta
  const [ruleModalOpen, setRuleModalOpen] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [dashRes, statsRes] = await Promise.all([
        importsApi.dashboard(),
        importsApi.listStatistics().catch(() => ({ items: [], total: 0 })),
      ]);
      setDashboard(dashRes);
      setStatistics(statsRes.items ?? []);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Erro ao carregar Radar de Importações",
              "Error loading Import Radar",
              "Erreur lors du chargement du Radar des Importations",
            ),
      );
    } finally {
      setLoading(false);
    }
  }, [locale]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const catName = (c: { category_code?: string; code?: string; name_pt: string; name_en?: string }) =>
    localizeIneCategory(c.category_code || c.code, c.name_pt, c.name_en, locale);

  const filteredCategories = useMemo(() => {
    const items = dashboard?.categories ?? [];
    const q = search.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (c) =>
        c.name_pt.toLowerCase().includes(q) ||
        c.name_en.toLowerCase().includes(q) ||
        c.category_code.toLowerCase().includes(q) ||
        c.origin_country_top5.some((o) => o.country.toLowerCase().includes(q)),
    );
  }, [dashboard?.categories, search]);

  const filteredAlerts = useMemo(() => {
    const items = dashboard?.alerts ?? [];
    if (alertFilter === "all") return items;
    return items.filter((a) => a.status === alertFilter);
  }, [dashboard?.alerts, alertFilter]);

  async function handleEvaluateAlerts() {
    setEvaluating(true);
    try {
      const res = await importsApi.evaluateAlerts(true);
      toast.success(
        tri(
          locale,
          `Avaliação concluída: ${res.evaluated} alertas analisados (${res.created} novos · ${res.notified_users} notificado(s)).`,
          `Evaluation complete: ${res.evaluated} alerts analyzed (${res.created} new · ${res.notified_users} notified).`,
          `Évaluation terminée : ${res.evaluated} alertes analysées (${res.created} nouvelles · ${res.notified_users} notifié(s)).`,
        ),
      );
      await loadAll();
      setTab("alerts");
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(locale, "Erro ao avaliar alertas", "Error evaluating alerts", "Erreur lors de l'évaluation des alertes"),
      );
    } finally {
      setEvaluating(false);
    }
  }

  async function handleAlertStatus(alert: ImportAlertItem, status: "active" | "acknowledged" | "resolved") {
    try {
      await importsApi.updateAlertStatus(alert.id, status);
      const statusLabel =
        status === "acknowledged"
          ? tri(locale, "reconhecido", "acknowledged", "acquittée")
          : status === "resolved"
            ? tri(locale, "resolvido", "resolved", "résolue")
            : tri(locale, "activo", "active", "active");
      toast.success(
        tri(
          locale,
          `Alerta marcado como ${statusLabel}.`,
          `Alert marked as ${statusLabel}.`,
          `Alerte marquée comme ${statusLabel}.`,
        ),
      );
      await loadAll();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Sem permissão ou erro ao atualizar alerta",
              "Missing permission or error updating alert",
              "Permission manquante ou erreur de mise à jour de l'alerte",
            ),
      );
    }
  }

  async function handleDownloadBlob(fn: () => Promise<{ blob: Blob; filename: string }>, fallbackName: string) {
    try {
      const { blob, filename } = await fn();
      const objUrl = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = objUrl;
      a.download = filename || fallbackName;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(objUrl);
    } catch {
      toast.error(
        tri(
          locale,
          "Não foi possível descarregar o ficheiro CSV.",
          "Could not download CSV file.",
          "Impossible de télécharger le fichier CSV.",
        ),
      );
    }
  }

  if (loading && !dashboard) {
    return (
      <PageLoader
        layout="section"
        message={tri(
          locale,
          "A carregar Radar de Importações INE/AGT...",
          "Loading INE/AGT Import Radar...",
          "Chargement du Radar des Importations INE/AGT...",
        )}
      />
    );
  }

  const s = dashboard?.summary;
  const activeAlertsCount = dashboard?.active_alerts_count ?? 0;

  return (
    <div className="mx-auto max-w-[1440px] space-y-6 pb-12">
      {/* Cabeçalho Independente + Botões de Alerta e Acção */}
      <div className="relative overflow-hidden rounded-2xl border border-teal-900/15 bg-gradient-to-br from-[#0A2540] via-[#0F3D56] to-[#0D5C54] p-5 text-white shadow-lg sm:p-7">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-teal-200">
                <Globe2 className="h-3.5 w-3.5" />{" "}
                {tri(
                  locale,
                  "Módulo Independente · Inteligência Macro",
                  "Independent Module · Macro Intelligence",
                  "Module Indépendant · Intelligence Macro",
                )}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-400/20 px-2.5 py-1 text-[11px] font-semibold text-emerald-200">
                INE · {dashboard?.latest_period ?? tri(locale, "Actual", "Current", "Actuel")}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-sky-400/20 px-2.5 py-1 text-[11px] font-semibold text-sky-100">
                {tri(locale, "Compatível AGT (SH/HS)", "AGT Compatible (HS)", "Compatible AGT (SH/HS)")}
              </span>
            </div>
            <h1 className="font-[family-name:var(--font-poppins)] text-2xl font-bold tracking-tight sm:text-3xl">
              {tri(
                locale,
                "Radar de Importações & Oportunidades Industriais",
                "Import Radar & Industrial Opportunities",
                "Radar des Importations & Opportunités Industrielles",
              )}
            </h1>
            <p className="max-w-3xl text-sm text-slate-200/90">
              {tri(
                locale,
                "Cruza dados de importação do INE com a carteira real de projectos ViabilizA+ para medir lacunas de substituição (SCR/IMI), detectar pontos cegos entre agricultura e agroindústria e disparar alertas estratégicos.",
                "Cross-references INE import flows with the live ViabilizA+ project portfolio to measure substitution gaps (SCR/IMI), detect agriculture-to-agro-industry blind spots, and trigger strategic alerts.",
                "Croise les données d'importation de l'INE avec le portefeuille réel de projets ViabilizA+ pour mesurer les déficits de substitution (SCR/IMI), détecter les angles morts agro-industriels et déclencher des alertes stratégiques.",
              )}
            </p>
          </div>

          {/* Botões de Alerta e Acção Rápida */}
          <div className="flex flex-wrap items-center gap-2.5">
            <Button
              onClick={() => void handleEvaluateAlerts()}
              loading={evaluating}
              className="bg-amber-400 text-slate-950 hover:bg-amber-300 font-semibold shadow-md"
            >
              <BellRing className="h-4 w-4" />
              {tri(locale, "Avaliar & Disparar Alertas", "Evaluate & Trigger Alerts", "Évaluer & Déclencher Alertes")}
              {activeAlertsCount > 0 ? (
                <span className="ml-1 rounded-full bg-slate-950/15 px-1.5 py-0.5 text-[11px] font-bold">
                  {activeAlertsCount}
                </span>
              ) : null}
            </Button>

            <Button
              variant="outline"
              onClick={() => setRuleModalOpen(true)}
              className="border-white/25 bg-white/10 text-white hover:bg-white/20"
            >
              <BellPlus className="h-4 w-4" />
              {tri(locale, "Subscrever Alerta", "Subscribe Alert", "S'abonner à une Alerte")}
            </Button>

            <Button
              variant="outline"
              onClick={() => void handleDownloadBlob(() => importsApi.downloadExportCsv(), "radar_importacoes_viabiliza.csv")}
              className="border-white/25 bg-white/10 text-white hover:bg-white/20"
            >
              <Download className="h-4 w-4" />
              {tri(locale, "Exportar CSV", "Export CSV", "Exporter CSV")}
            </Button>

            <Button
              variant="outline"
              onClick={() => setDisplayCcy((c) => (c === "USD" ? "AOA" : "USD"))}
              className="border-white/25 bg-white/10 text-white hover:bg-white/20"
            >
              {tri(locale, "Moeda:", "Currency:", "Devise :")} {displayCcy}
            </Button>
          </div>
        </div>
      </div>

      {/* KPIs Executivos */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Card className="p-4 border-slate-200/90">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            {tri(locale, "Importação Anualizada (TTM)", "Annualized Imports (TTM)", "Importations Annualisées (TTM)")}
          </p>
          <p className="mt-1.5 text-xl font-bold text-slate-900">
            {fmtCompactMoney(
              displayCcy === "USD" ? s?.total_annualized_import_usd : s?.total_annualized_import_aoa,
              displayCcy,
              intlLocale,
            )}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {s?.categories_count ?? 0}{" "}
            {tri(locale, "categorias INE monitorizadas", "INE categories tracked", "catégories INE suivies")}
          </p>
        </Card>

        <Card className="p-4 border-slate-200/90">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            {tri(locale, "Tendência Média (ITI 3M)", "Average Trend (ITI 3M)", "Tendance Moyenne (ITI 3M)")}
          </p>
          <p className="mt-1.5 text-xl font-bold text-amber-700">
            {s ? `${s.avg_iti_pct >= 0 ? "+" : ""}${s.avg_iti_pct.toFixed(1)}%` : "—"}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {tri(locale, "Pressão topo:", "Top pressure:", "Pression max :")}{" "}
            {s?.top_pressure_category
              ? localizeIneCategory(undefined, s.top_pressure_category, s.top_pressure_category, locale).slice(0, 26)
              : "—"}
          </p>
        </Card>

        <Card className="p-4 border-slate-200/90">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            {tri(locale, "Cobertura Líquida (SCR)", "Net Coverage (SCR)", "Couverture Nette (SCR)")}
          </p>
          <p className="mt-1.5 text-xl font-bold text-teal-700">
            {s ? `${s.overall_scr_net_pct.toFixed(2)}%` : "—"}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {tri(locale, "Poupança líq.:", "Net FX savings:", "Économie nette :")} {fmtCompactMoney(s?.total_net_fx_substitution_aoa, "AOA", intlLocale)}
          </p>
        </Card>

        <Card className="p-4 border-slate-200/90">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            {tri(locale, "Lacuna Nacional (IMI)", "National Gap (IMI)", "Déficit National (IMI)")}
          </p>
          <p className="mt-1.5 text-xl font-bold text-rose-700">
            {s ? `${s.overall_imi_pct.toFixed(2)}%` : "—"}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {tri(
              locale,
              "Espaço aberto a novos projectos locais",
              "Headroom for new local projects",
              "Marge ouverte aux nouveaux projets locaux",
            )}
          </p>
        </Card>

        <Card className="p-4 border-slate-200/90">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            {tri(locale, "Pontos Cegos & Alertas", "Blind Spots & Alerts", "Angles Morts & Alertes")}
          </p>
          <div className="mt-1.5 flex items-baseline gap-2">
            <span className="text-xl font-bold text-slate-900">{s?.blind_spots_count ?? 0}</span>
            <span className="text-xs font-medium text-slate-500">
              {tri(locale, "clusters agro-indústria", "agro-industrial clusters", "pôles agro-industriels")}
            </span>
          </div>
          <p className="mt-1 text-xs text-amber-700 font-medium">
            {activeAlertsCount} {tri(locale, "alertas activos", "active alerts", "alertes actives")} ·{" "}
            {s?.origin_concentration_count ?? 0}{" "}
            {tri(locale, "riscos de origem", "origin risks", "risques d'origine")}
          </p>
        </Card>
      </div>

      {/* Navegação por Tabs do Módulo Independente */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
        <div className="flex flex-wrap gap-2">
          {[
            {
              id: "radar" as TabId,
              label: tri(locale, "Radar & Pressão INE", "INE Radar & Pressure", "Radar & Pression INE"),
              icon: Layers,
            },
            {
              id: "industrialization" as TabId,
              label: `${tri(
                locale,
                "Oportunidades Agro-Indústria",
                "Agro-Industry Opportunities",
                "Opportunités Agro-Industrielles",
              )} (${dashboard?.industrialization_opportunities.length ?? 0})`,
              icon: Factory,
            },
            {
              id: "alerts" as TabId,
              label: `${tri(locale, "Central de Alertas", "Alert Center", "Centre d'Alertes")} (${activeAlertsCount})`,
              icon: Bell,
            },
            {
              id: "data" as TabId,
              label: tri(locale, "Base INE / AGT & Importação", "INE / AGT Database & Import", "Base INE / AGT & Import"),
              icon: Database,
            },
          ].map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setTab(item.id)}
                className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold transition ${
                  active
                    ? "bg-teal-800 text-white shadow-sm"
                    : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-50"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </div>

        <Button variant="outline" size="sm" onClick={() => void loadAll()} loading={loading}>
          <RefreshCw className="h-3.5 w-3.5" />
          {tri(locale, "Atualizar", "Refresh", "Actualiser")}
        </Button>
      </div>

      {/* TAB 1: RADAR & RANKING DE PRESSÃO INE */}
      {tab === "radar" && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Input
              placeholder={tri(
                locale,
                "Pesquisar categoria INE, código ou país...",
                "Search INE category, code or origin...",
                "Rechercher catégorie INE ou pays...",
              )}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="max-w-md"
            />
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <span>{tri(locale, "Ranking composto:", "Composite ranking:", "Classement composite :")}</span>
              <Badge variant="default">
                {tri(
                  locale,
                  "40% Peso ICS + 30% Lacuna IMI + 20% Tendência ITI + 10% Prontidão",
                  "40% ICS Weight + 30% IMI Gap + 20% ITI Trend + 10% Readiness",
                  "40% Poids ICS + 30% Déficit IMI + 20% Tendance ITI + 10% Préparation",
                )}
              </Badge>
            </div>
          </div>

          {/* Gráfico Visual Comparativo de Pressão & Lacuna (IMI vs SCR) */}
          <Card className="p-5">
            <CardHeader
              title={tri(
                locale,
                "Matriz Visual de Pressão Cambial e Lacuna de Substituição (IMI)",
                "Visual Matrix of FX Pressure & Substitution Gap (IMI)",
                "Matrice Visuelle de Pression de Change et Déficit de Substitution (IMI)",
              )}
              description={tri(
                locale,
                "Quanto maior a barra vermelha/âmbar (IMI), maior a dependência de importação ainda sem cobertura produtiva na carteira.",
                "The longer the red/amber bar (IMI), the greater the import dependency still uncovered by local portfolio production.",
                "Plus la barre rouge/ambre (IMI) est longue, plus la dépendance aux importations reste non couverte par la production locale.",
              )}
            />
            <div className="mt-4 space-y-3">
              {filteredCategories.slice(0, 8).map((row) => {
                const maxImp = Math.max(
                  ...filteredCategories.map((r) =>
                    displayCcy === "USD" ? r.annualized_import_usd : r.annualized_import_aoa,
                  ),
                  1,
                );
                const val = displayCcy === "USD" ? row.annualized_import_usd : row.annualized_import_aoa;
                const widthPct = Math.max(4, (val / maxImp) * 100);
                return (
                  <div key={row.category_code} className="space-y-1">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div className="flex items-center gap-2">
                        <span className="inline-flex h-5 w-5 items-center justify-center rounded-md bg-slate-900 text-[10px] font-bold text-white">
                          #{row.pressure_rank}
                        </span>
                        <span className="font-semibold text-slate-800">{catName(row)}</span>
                        {row.concentration_risk ? (
                          <Badge variant="danger">
                            {tri(locale, "Concentração", "Concentration", "Concentration")}{" "}
                            {localizeCountry(undefined, row.origin_country_top5[0]?.country, locale)} (
                            {row.origin_country_top5[0]?.share_pct.toFixed(0)}%)
                          </Badge>
                        ) : null}
                      </div>
                      <div className="flex items-center gap-3 font-medium">
                        <span className="text-slate-600">
                          {fmtCompactMoney(val, displayCcy, intlLocale)}
                          {tri(locale, "/ano", "/yr", "/an")}
                        </span>
                        <span className="text-amber-700">YoY {row.yoy_growth_pct >= 0 ? "+" : ""}{row.yoy_growth_pct.toFixed(1)}%</span>
                        <span className="font-bold text-slate-900">
                          {tri(locale, "Pressão", "Pressure", "Pression")} {row.pressure_score.toFixed(1)}
                        </span>
                      </div>
                    </div>
                    <div className="relative h-3.5 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-rose-500 via-amber-500 to-orange-400"
                        style={{ width: `${widthPct}%` }}
                      />
                      {row.scr_net_pct > 0 ? (
                        <div
                          className="absolute inset-y-0 left-0 rounded-full bg-emerald-600"
                          style={{ width: `${Math.min(widthPct, (widthPct * row.scr_net_pct) / 100)}%` }}
                          title={`${tri(locale, "SCR Líquido:", "Net SCR:", "SCR Net :")} ${row.scr_net_pct.toFixed(1)}%`}
                        />
                      ) : null}
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>

          {/* Tabela Completa por Categoria */}
          <Card className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-3">#</th>
                    <th className="px-4 py-3">{tri(locale, "Categoria INE", "INE Category", "Catégorie INE")}</th>
                    <th className="px-4 py-3">{tri(locale, "Import. Anual", "Annual Imports", "Import. Annuelle")} ({displayCcy})</th>
                    <th className="px-4 py-3">{tri(locale, "Peso (ICS)", "Weight (ICS)", "Poids (ICS)")}</th>
                    <th className="px-4 py-3">{tri(locale, "Cresc. / ITI 3M", "Growth / ITI 3M", "Croiss. / ITI 3M")}</th>
                    <th className="px-4 py-3">{tri(locale, "Cobertura (SCR Líq.)", "Coverage (Net SCR)", "Couverture (SCR Net)")}</th>
                    <th className="px-4 py-3">{tri(locale, "Lacuna (IMI)", "Gap (IMI)", "Déficit (IMI)")}</th>
                    <th className="px-4 py-3">{tri(locale, "Origem Top 1", "Top 1 Origin", "Origine Top 1")}</th>
                    <th className="px-4 py-3 text-right">{tri(locale, "Acção", "Action", "Action")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filteredCategories.map((row) => {
                    const top1 = row.origin_country_top5[0];
                    const targetSector =
                      dashboard?.category_catalog.find((c) => c.code === row.category_code)
                        ?.mapped_sectors[0] || "manufacturing";
                    return (
                      <tr key={row.category_code} className="hover:bg-slate-50/80">
                        <td className="px-4 py-3 font-bold text-slate-700">{row.pressure_rank}</td>
                        <td className="px-4 py-3">
                          <p className="font-semibold text-slate-900">{catName(row)}</p>
                          <p className="text-xs text-slate-500">
                            {row.projects_count}{" "}
                            {tri(locale, "projecto(s) activos", "active project(s)", "projet(s) actif(s)")} ·{" "}
                            {row.latest_period} (
                            {row.data_status === "preliminary"
                              ? tri(locale, "Preliminar", "Preliminary", "Préliminaire")
                              : tri(locale, "Definitivo", "Definitive", "Définitif")}
                            )
                          </p>
                        </td>
                        <td className="px-4 py-3 font-semibold text-slate-800">
                          {fmtCompactMoney(
                            displayCcy === "USD" ? row.annualized_import_usd : row.annualized_import_aoa,
                            displayCcy,
                            intlLocale,
                          )}
                        </td>
                        <td className="px-4 py-3 font-medium text-slate-700">{row.ics_pct.toFixed(1)}%</td>
                        <td className="px-4 py-3">
                          <span className="inline-flex items-center gap-1 font-semibold text-amber-700">
                            <TrendingUp className="h-3.5 w-3.5" />
                            {row.yoy_growth_pct >= 0 ? "+" : ""}
                            {row.yoy_growth_pct.toFixed(1)}%
                          </span>
                          <p className="text-[11px] text-slate-500">ITI 3M: {row.iti_pct.toFixed(1)}%</p>
                        </td>
                        <td className="px-4 py-3">{scrBadge(row, locale)}</td>
                        <td className="px-4 py-3 font-bold text-rose-700">{row.imi_pct.toFixed(1)}%</td>
                        <td className="px-4 py-3">
                          {top1 ? (
                            <span className={row.concentration_risk ? "font-semibold text-rose-700" : "text-slate-700"}>
                              {localizeCountry(undefined, top1.country, locale)} ({top1.share_pct.toFixed(1)}%)
                            </span>
                          ) : (
                            "—"
                          )}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <Link
                            href={`/projects/new?sector=${encodeURIComponent(targetSector)}&import_category=${encodeURIComponent(row.category_code)}`}
                            className="inline-flex items-center gap-1 rounded-lg bg-teal-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-800 transition"
                          >
                            <Plus className="h-3.5 w-3.5" />
                            {tri(locale, "Criar Projecto", "Create Project", "Créer un Projet")}
                          </Link>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}

      {/* TAB 2: RADAR PREDITIVO AGRICULTURA -> AGROINDÚSTRIA */}
      {tab === "industrialization" && (
        <div className="space-y-5">
          <Card className="p-5 bg-gradient-to-r from-emerald-50 to-teal-50 border-emerald-200">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="space-y-1">
                <h2 className="text-base font-bold text-emerald-950 flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-emerald-700" />
                  {tri(
                    locale,
                    "Motor Preditivo: Descompasso Agricultura → Indústria Transformadora",
                    "Predictive Engine: Agriculture → Processing Industry Gap",
                    "Moteur Prédictif : Décalage Agriculture → Industrie de Transformation",
                  )}
                </h2>
                <p className="text-xs text-emerald-900/80">
                  {tri(
                    locale,
                    "Identifica províncias com projectos agrícolas activos onde falta capacidade industrial de transformação (descasque, moagem, refinação, frio ou embalagem) e valida a procura pelas importações do INE. Deduplicado por NIF e protegido por regra de k-anonimato multi-tenant.",
                    "Identifies provinces with active farming projects lacking local processing capacity (milling, refining, cold chain or packaging) and validates demand against INE imports. Deduplicated by Tax ID with multi-tenant k-anonymity.",
                    "Identifie les provinces ayant des projets agricoles actifs sans capacité de transformation industrielle (mouture, raffinage, chaîne du froid, emballage) et valide la demande via les importations INE. Dédupliqué par NIF avec k-anonymat multi-tenant.",
                  )}
                </p>
              </div>
              <Button size="sm" onClick={() => void handleEvaluateAlerts()} loading={evaluating}>
                <BellRing className="h-3.5 w-3.5" />
                {tri(
                  locale,
                  "Gerar Alertas para Estes Pontos Cegos",
                  "Generate Alerts for These Blind Spots",
                  "Générer des Alertes pour ces Angles Morts",
                )}
              </Button>
            </div>
          </Card>

          {(dashboard?.industrialization_opportunities.length ?? 0) === 0 ? (
            <Card className="p-8 text-center space-y-3">
              <Factory className="mx-auto h-10 w-10 text-slate-400" />
              <h3 className="text-base font-semibold text-slate-900">
                {tri(
                  locale,
                  "Nenhum ponto cego agroindustrial detectado nos projectos activos",
                  "No agro-industrial blind spots detected in active projects",
                  "Aucun angle mort agro-industriel détecté dans les projets actifs",
                )}
              </h3>
              <p className="mx-auto max-w-xl text-sm text-slate-500">
                {tri(
                  locale,
                  "Assim que existirem projectos primários aprovados ou em curso (ex.: Arroz no Moxico, Milho no Huambo ou Óleo de Palma no Uíge) sem unidade industrial correspondente na província, o radar destaca automaticamente a oportunidade aqui.",
                  "As soon as approved or active primary projects exist (e.g. rice in Moxico, maize in Huambo, or palm oil in Uíge) without a matching processing plant in the province, the radar highlights the opportunity here.",
                  "Dès que des projets primaires approuvés ou actifs existent (ex. riz à Moxico, maïs à Huambo ou huile de palme à Uíge) sans unité industrielle correspondante dans la province, le radar met automatiquement l'opportunité en évidence.",
                )}
              </p>
              <div className="pt-2">
                <Link
                  href="/projects/new?sector=agroindustry&import_category=alimentares"
                  className="inline-flex items-center gap-2 rounded-xl bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800"
                >
                  <Plus className="h-4 w-4" />
                  {tri(locale, "Criar Projecto Agroindustrial", "Create Agro-Industrial Project", "Créer un Projet Agro-Industriel")}
                </Link>
              </div>
            </Card>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {dashboard?.industrialization_opportunities.map((opp) => (
                <Card key={opp.opportunity_id} className="p-5 flex flex-col justify-between border-amber-200/80 shadow-sm">
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <Badge variant="warning">{opp.province_label}</Badge>
                        <Badge variant="info">
                          {opp.commodity_label_fr || opp.commodity_label_en || opp.commodity_label_pt
                            ? tri(
                                locale,
                                opp.commodity_label_pt,
                                opp.commodity_label_en,
                                opp.commodity_label_fr ?? opp.commodity_label_en,
                              )
                            : "—"}
                        </Badge>
                        {opp.hs_prefix ? <Badge variant="default">SH {opp.hs_prefix}</Badge> : null}
                      </div>
                      <span className="rounded-lg bg-rose-50 px-2.5 py-1 text-xs font-bold text-rose-700">
                        {tri(locale, "Urgência", "Urgency", "Urgence")} {opp.opportunity_score.toFixed(0)}/100
                      </span>
                    </div>

                    <div>
                      <h3 className="text-base font-bold text-slate-900">
                        {tri(locale, opp.recommended_plant_pt, opp.recommended_plant_en, opp.recommended_plant_fr ?? opp.recommended_plant_en)}
                      </h3>
                      <p className="mt-1 text-xs text-slate-600">
                        {tri(locale, "Categoria INE vinculada:", "Linked INE category:", "Catégorie INE liée :")}{" "}
                        <strong>{localizeIneCategory(opp.ine_category_name, opp.ine_category_name, null, locale)}</strong> ·{" "}
                        {tri(locale, "Lacuna IMI", "IMI Gap", "Déficit IMI")}{" "}
                        <strong>{opp.ine_imi_pct.toFixed(1)}%</strong> ·{" "}
                        {tri(locale, "Crescimento", "Growth", "Croissance")}{" "}
                        <strong>{opp.ine_yoy_growth_pct >= 0 ? "+" : ""}{opp.ine_yoy_growth_pct.toFixed(1)}%</strong>
                      </p>
                    </div>

                    <div className="grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-center text-xs">
                      <div>
                        <p className="text-slate-500">{tri(locale, "Agro Primário", "Primary Agro", "Agro Primaire")}</p>
                        <p className="text-base font-bold text-emerald-700">{opp.upstream_projects_count}</p>
                      </div>
                      <div>
                        <p className="text-slate-500">{tri(locale, "Indústria Local", "Local Industry", "Industrie Locale")}</p>
                        <p className="text-base font-bold text-rose-700">{opp.downstream_projects_count}</p>
                      </div>
                      <div>
                        <p className="text-slate-500">{tri(locale, "Cobertura", "Coverage", "Couverture")}</p>
                        <p className="text-base font-bold text-slate-900">{opp.processing_coverage_pct.toFixed(0)}%</p>
                      </div>
                    </div>

                    {opp.privacy_masked ? (
                      <p className="text-[11px] text-slate-500 italic">
                        {tri(
                          locale,
                          "Volume exacto agregado protegido (sigilo multi-tenant até ≥2 entidades distintas na província).",
                          "Exact aggregated volume masked (multi-tenant privacy until ≥2 distinct entities in province).",
                          "Volume agrégé exact masqué (confidentialité multi-tenant jusqu'à ≥2 entités distinctes dans la province).",
                        )}
                      </p>
                    ) : opp.upstream_annual_value_aoa ? (
                      <p className="text-xs text-slate-700">
                        {tri(
                          locale,
                          "Oferta agrícola estimada na província:",
                          "Estimated provincial agricultural supply:",
                          "Offre agricole provinciale estimée :",
                        )}{" "}
                        <strong>
                          {fmtCompactMoney(opp.upstream_annual_value_aoa, "AOA", intlLocale)}
                          {tri(locale, "/ano", "/yr", "/an")}
                        </strong>
                      </p>
                    ) : null}
                  </div>

                  <div className="mt-4 flex flex-wrap items-center gap-2 pt-3 border-t border-slate-100">
                    <Link
                      href={`/projects/new?${opp.prefill_query}`}
                      className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-teal-700 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-800 transition"
                    >
                      <Plus className="h-3.5 w-3.5" />
                      {tri(
                        locale,
                        "Criar Projecto para esta Lacuna",
                        "Create Project for This Gap",
                        "Créer un Projet pour ce Déficit",
                      )}
                      <ArrowUpRight className="h-3.5 w-3.5" />
                    </Link>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 3: CENTRAL DE ALERTAS & REGRAS SUBSCRITAS */}
      {tab === "alerts" && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="lg:col-span-2 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap gap-1.5">
                {(["all", "active", "acknowledged", "resolved"] as const).map((st) => (
                  <button
                    key={st}
                    type="button"
                    onClick={() => setAlertFilter(st)}
                    className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                      alertFilter === st
                        ? "bg-slate-900 text-white"
                        : "bg-white border border-slate-200 text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {st === "all"
                      ? tri(locale, "Todos", "All", "Toutes")
                      : st === "active"
                        ? tri(locale, "Activos", "Active", "Actives")
                        : st === "acknowledged"
                          ? tri(locale, "Reconhecidos", "Acknowledged", "Acquittées")
                          : tri(locale, "Resolvidos", "Resolved", "Résolues")}
                  </button>
                ))}
              </div>
              <Button size="sm" onClick={() => void handleEvaluateAlerts()} loading={evaluating}>
                <BellRing className="h-3.5 w-3.5" />
                {tri(locale, "Avaliar Alertas Agora", "Evaluate Alerts Now", "Évaluer les Alertes")}
              </Button>
            </div>

            {filteredAlerts.length === 0 ? (
              <Card className="p-8 text-center space-y-3">
                <Bell className="mx-auto h-9 w-9 text-slate-400" />
                <p className="text-sm font-medium text-slate-700">
                  {tri(locale, "Nenhum alerta nesta fila ainda.", "No alerts in this queue yet.", "Aucune alerte dans cette file.")}
                </p>
                <p className="text-xs text-slate-500">
                  {tri(
                    locale,
                    "Clique em \"Avaliar & Disparar Alertas\" para analisar os dados INE mais recentes e gerar os alertas estratégicos.",
                    "Click \"Evaluate & Trigger Alerts\" to analyze the latest INE data and generate strategic alerts.",
                    "Cliquez sur « Évaluer & Déclencher Alertes » pour analyser les dernières données INE et générer des alertes stratégiques.",
                  )}
                </p>
              </Card>
            ) : (
              <div className="space-y-3">
                {filteredAlerts.map((al) => {
                  const prefill = typeof al.metrics?.prefill_query === "string"
                    ? al.metrics.prefill_query
                    : al.category_code
                    ? `import_category=${encodeURIComponent(al.category_code)}`
                    : "";
                  return (
                    <Card key={al.id} className="p-4 space-y-2.5 border-slate-200">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge variant={severityVariant(al.severity)}>
                            {al.severity === "critical"
                              ? tri(locale, "CRÍTICO", "CRITICAL", "CRITIQUE")
                              : al.severity === "high"
                                ? tri(locale, "ALTO", "HIGH", "ÉLEVÉ")
                                : tri(locale, "MÉDIO", "MEDIUM", "MOYEN")}
                          </Badge>
                          <Badge variant="default">{alertTypeLabel(al.alert_type, locale)}</Badge>
                          <Badge variant={al.status === "resolved" ? "success" : al.status === "acknowledged" ? "info" : "warning"}>
                            {al.status === "active"
                              ? tri(locale, "Activo", "Active", "Active")
                              : al.status === "acknowledged"
                                ? tri(locale, "Reconhecido", "Acknowledged", "Acquittée")
                                : tri(locale, "Resolvido", "Resolved", "Résolue")}
                          </Badge>
                        </div>
                        <span className="text-[11px] text-slate-400">
                          {al.created_at ? new Date(al.created_at).toLocaleDateString(intlLocale) : ""}
                        </span>
                      </div>

                      <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                        <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0" />
                        {al.title}
                      </h3>
                      <p className="text-xs text-slate-600">{al.summary}</p>
                      {al.recommendation ? (
                        <p className="rounded-lg bg-teal-50 px-3 py-2 text-xs text-teal-900">
                          <strong>{tri(locale, "Acção recomendada:", "Recommended action:", "Action recommandée :")}</strong>{" "}
                          {al.recommendation}
                        </p>
                      ) : null}

                      <div className="flex flex-wrap items-center gap-2 pt-1">
                        {prefill ? (
                          <Link
                            href={`/projects/new?${prefill}`}
                            className="inline-flex items-center gap-1 rounded-lg bg-teal-700 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-teal-800"
                          >
                            <Plus className="h-3.5 w-3.5" />
                            {tri(locale, "Criar Projecto", "Create Project", "Créer un Projet")}
                          </Link>
                        ) : null}
                        {dashboard?.permissions.can_resolve_alerts ? (
                          <>
                            {al.status === "active" && (
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => void handleAlertStatus(al, "acknowledged")}
                              >
                                {tri(locale, "Reconhecer", "Acknowledge", "Acquitter")}
                              </Button>
                            )}
                            {al.status !== "resolved" && (
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => void handleAlertStatus(al, "resolved")}
                              >
                                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                                {tri(locale, "Resolver", "Resolve", "Résoudre")}
                              </Button>
                            )}
                          </>
                        ) : null}
                      </div>
                    </Card>
                  );
                })}
              </div>
            )}
          </div>

          {/* Minhas Regras de Alerta Subscritas */}
          <div className="space-y-4">
            <Card className="p-4 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-slate-900">
                  {tri(locale, "Minhas Regras de Alerta", "My Alert Rules", "Mes Règles d'Alerte")}
                </h3>
                <Button size="sm" variant="outline" onClick={() => setRuleModalOpen(true)}>
                  <BellPlus className="h-3.5 w-3.5" />
                  {tri(locale, "Nova", "New", "Nouvelle")}
                </Button>
              </div>
              <p className="text-xs text-slate-500">
                {tri(
                  locale,
                  "Receba notificações automáticas no sino do sistema sempre que um limiar for ultrapassado.",
                  "Receive automatic in-app bell notifications whenever a threshold is exceeded.",
                  "Recevez des notifications automatiques dans l'application dès qu'un seuil est dépassé.",
                )}
              </p>

              {(dashboard?.alert_rules.length ?? 0) === 0 ? (
                <div className="rounded-xl border border-dashed border-slate-200 p-4 text-center text-xs text-slate-500">
                  {tri(
                    locale,
                    "Ainda não subscreveu regras personalizadas.",
                    "You have not subscribed to any custom rules yet.",
                    "Vous n'avez encore souscrit aucune règle personnalisée.",
                  )}
                </div>
              ) : (
                <div className="space-y-2.5">
                  {dashboard?.alert_rules.map((r) => (
                    <div key={r.id} className="rounded-xl border border-slate-200 p-3 text-xs space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-slate-800">{alertTypeLabel(r.rule_type, locale)}</span>
                        <Badge variant={r.is_active ? "success" : "default"}>
                          {r.is_active
                            ? tri(locale, "Activa", "Active", "Active")
                            : tri(locale, "Pausada", "Paused", "En pause")}
                        </Badge>
                      </div>
                      <p className="text-slate-600">
                        {tri(locale, "Limiar:", "Threshold:", "Seuil :")} <strong>≥ {r.threshold_value}%</strong>
                        {r.category_code
                          ? ` · Cat: ${r.category_code}`
                          : ` · ${tri(locale, "Todas as categorias", "All categories", "Toutes les catégories")}`}
                        {r.province ? ` · Prov: ${r.province}` : ""}
                      </p>
                      <div className="flex items-center gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() =>
                            void importsApi.toggleAlertRule(r.id, !r.is_active).then(() => loadAll())
                          }
                        >
                          {r.is_active
                            ? tri(locale, "Pausar", "Pause", "Mettre en pause")
                            : tri(locale, "Activar", "Activate", "Activer")}
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() =>
                            void importsApi.deleteAlertRule(r.id).then(() => {
                              toast.success(tri(locale, "Regra removida", "Rule removed", "Règle supprimée"));
                              return loadAll();
                            })
                          }
                        >
                          <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </div>
      )}

      {/* TAB 4: BASE DE DADOS INE / AGT & IMPORTADOR CSV/XLSX */}
      {tab === "data" && (
        <ImportsDataTab
          locale={locale}
          intlLocale={intlLocale}
          dashboard={dashboard}
          statistics={statistics}
          catName={catName}
          onRefresh={loadAll}
          onDownloadBlob={handleDownloadBlob}
        />
      )}

      {/* Modal: Subscrever Regra de Alerta */}
      <ImportsRuleModal
        open={ruleModalOpen}
        onClose={() => setRuleModalOpen(false)}
        locale={locale}
        dashboard={dashboard}
        catName={catName}
        onCreated={loadAll}
      />
    </div>
  );
}
