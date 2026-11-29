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
  FileSpreadsheet,
  Globe2,
  Layers,
  Plus,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Trash2,
  TrendingUp,
  Upload,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Select } from "@/components/ui/select";
import { PageLoader } from "@/components/ui/spinner";
import { ApiError } from "@/lib/api/http-client";
import { importsApi } from "@/lib/api/imports-api";
import type {
  ImportAlertItem,
  ImportCategoryMetric,
  ImportDashboardResponse,
  ImportStatisticRecord,
} from "@/lib/types/imports";

type TabId = "radar" | "industrialization" | "alerts" | "data";

function fmtCompactMoney(val: number | null | undefined, ccy: "AOA" | "USD"): string {
  if (val == null || Number.isNaN(val)) return "—";
  const abs = Math.abs(val);
  const unit = ccy === "USD" ? "USD" : "Kz";
  if (abs >= 1_000_000_000_000) return `${(val / 1_000_000_000_000).toFixed(2)}T ${unit}`;
  if (abs >= 1_000_000_000) return `${(val / 1_000_000_000).toFixed(2)}B ${unit}`;
  if (abs >= 1_000_000) return `${(val / 1_000_000).toFixed(1)}M ${unit}`;
  if (abs >= 1_000) return `${(val / 1_000).toFixed(1)}K ${unit}`;
  return `${val.toLocaleString("pt-PT", { maximumFractionDigits: 0 })} ${unit}`;
}

function alertTypeLabel(t: string): string {
  switch (t) {
    case "high_imi":
      return "Lacuna Crítica (IMI)";
    case "yoy_surge":
      return "Aceleração de Importação";
    case "origin_concentration":
      return "Concentração de Origem";
    case "agro_industrial_gap":
      return "Ponto Cego Agro-Indústria";
    default:
      return t;
  }
}

function severityVariant(sev: string): "danger" | "warning" | "info" {
  if (sev === "critical") return "danger";
  if (sev === "high") return "warning";
  return "info";
}

function scrBadge(row: ImportCategoryMetric) {
  if (row.scr_band === "sufficient") {
    return <Badge variant="success">SCR {row.scr_net_pct.toFixed(1)}% · Cobertura Boa</Badge>;
  }
  if (row.scr_band === "in_progress") {
    return <Badge variant="warning">SCR {row.scr_net_pct.toFixed(1)}% · Em Progresso</Badge>;
  }
  return <Badge variant="danger">SCR {row.scr_net_pct.toFixed(1)}% · Insuficiente</Badge>;
}

export function ImportsDashboardView() {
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
  const [ruleType, setRuleType] = useState<"high_imi" | "yoy_surge" | "origin_concentration" | "agro_industrial_gap">("high_imi");
  const [ruleCategory, setRuleCategory] = useState("");
  const [ruleProvince, setRuleProvince] = useState("");
  const [ruleThreshold, setRuleThreshold] = useState("70");
  const [savingRule, setSavingRule] = useState(false);

  // Registo manual + upload em lote INE/AGT
  const [statCat, setStatCat] = useState("alimentares");
  const [statHs, setStatHs] = useState("");
  const [statPeriod, setStatPeriod] = useState("2026-11");
  const [statPeriodDate, setStatPeriodDate] = useState("2026-11-01");
  const [statAoa, setStatAoa] = useState("");
  const [statUsd, setStatUsd] = useState("");
  const [statStruct, setStatStruct] = useState("");
  const [statYoy, setStatYoy] = useState("");
  const [statSource, setStatSource] = useState<"INE" | "AGT">("INE");
  const [statDoc, setStatDoc] = useState("");
  const [statStatus, setStatStatus] = useState<"preliminary" | "definitive">("preliminary");
  const [savingStat, setSavingStat] = useState(false);

  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadPreview, setUploadPreview] = useState<Record<string, unknown>[] | null>(null);
  const [uploading, setUploading] = useState(false);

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
      toast.error(err instanceof ApiError ? err.message : "Erro ao carregar Radar de Importações");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const filteredCategories = useMemo(() => {
    const items = dashboard?.categories ?? [];
    const q = search.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (c) =>
        c.name_pt.toLowerCase().includes(q) ||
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
        `Avaliação concluída: ${res.evaluated} alertas analisados (${res.created} novos · ${res.notified_users} notificado(s)).`,
      );
      await loadAll();
      setTab("alerts");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao avaliar alertas");
    } finally {
      setEvaluating(false);
    }
  }

  async function handleAlertStatus(alert: ImportAlertItem, status: "active" | "acknowledged" | "resolved") {
    try {
      await importsApi.updateAlertStatus(alert.id, status);
      toast.success(`Alerta marcado como ${status === "acknowledged" ? "reconhecido" : status === "resolved" ? "resolvido" : "activo"}.`);
      await loadAll();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Sem permissão ou erro ao atualizar alerta");
    }
  }

  async function handleCreateRule(e: React.FormEvent) {
    e.preventDefault();
    setSavingRule(true);
    try {
      await importsApi.createAlertRule({
        rule_type: ruleType,
        category_code: ruleCategory || null,
        province: ruleProvince || null,
        threshold_value: ruleThreshold || "70",
        notify_in_app: true,
      });
      toast.success("Regra de alerta subscrita com sucesso! Receberá notificações in-app.");
      setRuleModalOpen(false);
      await loadAll();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao criar regra");
    } finally {
      setSavingRule(false);
    }
  }

  async function handleSaveStatistic(e: React.FormEvent) {
    e.preventDefault();
    if (!statAoa || !statPeriod) {
      toast.error("Preencha o período e o valor em AOA.");
      return;
    }
    setSavingStat(true);
    try {
      await importsApi.upsertStatistic({
        category_code: statCat,
        hs_code: statHs || null,
        period: statPeriod,
        period_type: "monthly",
        period_date: statPeriodDate,
        import_value_aoa: statAoa,
        import_value_usd: statUsd || null,
        structure_pct: statStruct || "0",
        yoy_growth: statYoy || "0",
        source: statSource,
        source_document: statDoc || `Registo ${statSource} ${statPeriod}`,
        data_status: statStatus,
      });
      toast.success("Estatística INE/AGT gravada e recalculada no radar!");
      setStatAoa("");
      setStatUsd("");
      await loadAll();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao gravar série estatística");
    } finally {
      setSavingStat(false);
    }
  }

  async function handleBulkUpload(dryRun: boolean) {
    if (!uploadFile) {
      toast.error("Seleccione um ficheiro CSV ou XLSX primeiro.");
      return;
    }
    setUploading(true);
    try {
      const res = await importsApi.uploadStatisticsFile(uploadFile, dryRun);
      if (dryRun) {
        setUploadPreview(res.preview ?? []);
        toast.info(`Pré-visualização pronta: ${res.rows_count ?? 0} linhas válidas.`);
      } else {
        setUploadPreview(null);
        setUploadFile(null);
        toast.success(`${res.imported_count ?? 0} registos INE/AGT importados com sucesso!`);
        await loadAll();
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Erro na importação em lote");
    } finally {
      setUploading(false);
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
      toast.error("Não foi possível descarregar o ficheiro CSV.");
    }
  }

  if (loading && !dashboard) {
    return <PageLoader layout="section" message="A carregar Radar de Importações INE/AGT..." />;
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
                <Globe2 className="h-3.5 w-3.5" /> Módulo Independente · Inteligência Macro
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-400/20 px-2.5 py-1 text-[11px] font-semibold text-emerald-200">
                INE · {dashboard?.latest_period ?? "Actual"}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-sky-400/20 px-2.5 py-1 text-[11px] font-semibold text-sky-100">
                Compatível AGT (SH/HS)
              </span>
            </div>
            <h1 className="font-[family-name:var(--font-poppins)] text-2xl font-bold tracking-tight sm:text-3xl">
              Radar de Importações & Oportunidades Industriais
            </h1>
            <p className="max-w-3xl text-sm text-slate-200/90">
              Cruza dados de importação do INE com a carteira real de projectos ViabilizA+ para medir lacunas de substituição
              (SCR/IMI), detectar pontos cegos entre agricultura e agroindústria e disparar alertas estratégicos.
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
              Avaliar & Disparar Alertas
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
              Subscrever Alerta
            </Button>

            <Button
              variant="outline"
              onClick={() => void handleDownloadBlob(() => importsApi.downloadExportCsv(), "radar_importacoes_viabiliza.csv")}
              className="border-white/25 bg-white/10 text-white hover:bg-white/20"
            >
              <Download className="h-4 w-4" />
              Exportar CSV
            </Button>

            <Button
              variant="outline"
              onClick={() => setDisplayCcy((c) => (c === "USD" ? "AOA" : "USD"))}
              className="border-white/25 bg-white/10 text-white hover:bg-white/20"
            >
              Moeda: {displayCcy}
            </Button>
          </div>
        </div>
      </div>

      {/* KPIs Executivos */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Card className="p-4 border-slate-200/90">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Importação Anualizada (TTM)
          </p>
          <p className="mt-1.5 text-xl font-bold text-slate-900">
            {fmtCompactMoney(
              displayCcy === "USD" ? s?.total_annualized_import_usd : s?.total_annualized_import_aoa,
              displayCcy,
            )}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {s?.categories_count ?? 0} categorias INE monitorizadas
          </p>
        </Card>

        <Card className="p-4 border-slate-200/90">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Tendência Média (ITI 3M)
          </p>
          <p className="mt-1.5 text-xl font-bold text-amber-700">
            {s ? `${s.avg_iti_pct >= 0 ? "+" : ""}${s.avg_iti_pct.toFixed(1)}%` : "—"}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Pressão topo: {s?.top_pressure_category?.slice(0, 26) ?? "—"}
          </p>
        </Card>

        <Card className="p-4 border-slate-200/90">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Cobertura Líquida (SCR)
          </p>
          <p className="mt-1.5 text-xl font-bold text-teal-700">
            {s ? `${s.overall_scr_net_pct.toFixed(2)}%` : "—"}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Poupança líq.: {fmtCompactMoney(s?.total_net_fx_substitution_aoa, "AOA")}
          </p>
        </Card>

        <Card className="p-4 border-slate-200/90">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Lacuna Nacional (IMI)
          </p>
          <p className="mt-1.5 text-xl font-bold text-rose-700">
            {s ? `${s.overall_imi_pct.toFixed(2)}%` : "—"}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Espaço aberto a novos projectos locais
          </p>
        </Card>

        <Card className="p-4 border-slate-200/90">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Pontos Cegos & Alertas
          </p>
          <div className="mt-1.5 flex items-baseline gap-2">
            <span className="text-xl font-bold text-slate-900">{s?.blind_spots_count ?? 0}</span>
            <span className="text-xs font-medium text-slate-500">clusters agro-indústria</span>
          </div>
          <p className="mt-1 text-xs text-amber-700 font-medium">
            {activeAlertsCount} alertas activos · {s?.origin_concentration_count ?? 0} riscos de origem
          </p>
        </Card>
      </div>

      {/* Navegação por Tabs do Módulo Independente */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
        <div className="flex flex-wrap gap-2">
          {[
            { id: "radar" as TabId, label: "Radar & Pressão INE", icon: Layers },
            {
              id: "industrialization" as TabId,
              label: `Oportunidades Agro-Indústria (${dashboard?.industrialization_opportunities.length ?? 0})`,
              icon: Factory,
            },
            {
              id: "alerts" as TabId,
              label: `Central de Alertas (${activeAlertsCount})`,
              icon: Bell,
            },
            { id: "data" as TabId, label: "Base INE / AGT & Importação", icon: Database },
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
          Atualizar
        </Button>
      </div>

      {/* TAB 1: RADAR & RANKING DE PRESSÃO INE */}
      {tab === "radar" && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Input
              placeholder="Pesquisar categoria INE, código ou país de origem..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="max-w-md"
            />
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <span>Ranking composto:</span>
              <Badge variant="default">40% Peso ICS + 30% Lacuna IMI + 20% Tendência ITI + 10% Prontidão</Badge>
            </div>
          </div>

          {/* Gráfico Visual Comparativo de Pressão & Lacuna (IMI vs SCR) */}
          <Card className="p-5">
            <CardHeader
              title="Matriz Visual de Pressão Cambial e Lacuna de Substituição (IMI)"
              description="Quanto maior a barra vermelha/âmbar (IMI), maior a dependência de importação ainda sem cobertura produtiva na carteira."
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
                        <span className="font-semibold text-slate-800">{row.name_pt}</span>
                        {row.concentration_risk ? (
                          <Badge variant="danger">
                            Concentração {row.origin_country_top5[0]?.country} ({row.origin_country_top5[0]?.share_pct.toFixed(0)}%)
                          </Badge>
                        ) : null}
                      </div>
                      <div className="flex items-center gap-3 font-medium">
                        <span className="text-slate-600">{fmtCompactMoney(val, displayCcy)}/ano</span>
                        <span className="text-amber-700">YoY {row.yoy_growth_pct >= 0 ? "+" : ""}{row.yoy_growth_pct.toFixed(1)}%</span>
                        <span className="font-bold text-slate-900">Pressão {row.pressure_score.toFixed(1)}</span>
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
                          title={`SCR Líquido: ${row.scr_net_pct.toFixed(1)}%`}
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
                    <th className="px-4 py-3">Categoria INE</th>
                    <th className="px-4 py-3">Import. Anual ({displayCcy})</th>
                    <th className="px-4 py-3">Peso (ICS)</th>
                    <th className="px-4 py-3">Cresc. / ITI 3M</th>
                    <th className="px-4 py-3">Cobertura (SCR Líq.)</th>
                    <th className="px-4 py-3">Lacuna (IMI)</th>
                    <th className="px-4 py-3">Origem Top 1</th>
                    <th className="px-4 py-3 text-right">Acção</th>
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
                          <p className="font-semibold text-slate-900">{row.name_pt}</p>
                          <p className="text-xs text-slate-500">
                            {row.projects_count} projecto(s) activos · {row.latest_period} ({row.data_status === "preliminary" ? "Preliminar" : "Definitivo"})
                          </p>
                        </td>
                        <td className="px-4 py-3 font-semibold text-slate-800">
                          {fmtCompactMoney(
                            displayCcy === "USD" ? row.annualized_import_usd : row.annualized_import_aoa,
                            displayCcy,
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
                        <td className="px-4 py-3">{scrBadge(row)}</td>
                        <td className="px-4 py-3 font-bold text-rose-700">{row.imi_pct.toFixed(1)}%</td>
                        <td className="px-4 py-3">
                          {top1 ? (
                            <span className={row.concentration_risk ? "font-semibold text-rose-700" : "text-slate-700"}>
                              {top1.country} ({top1.share_pct.toFixed(1)}%)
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
                            Criar Projecto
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
                  Motor Preditivo: Descompasso Agricultura → Indústria Transformadora
                </h2>
                <p className="text-xs text-emerald-900/80">
                  Identifica províncias com projectos agrícolas activos onde falta capacidade industrial de transformação
                  (descasque, moagem, refinação, frio ou embalagem) e valida a procura pelas importações do INE.
                  Deduplicado por NIF e protegido por regra de k-anonimato multi-tenant.
                </p>
              </div>
              <Button size="sm" onClick={() => void handleEvaluateAlerts()} loading={evaluating}>
                <BellRing className="h-3.5 w-3.5" />
                Gerar Alertas para Estes Pontos Cegos
              </Button>
            </div>
          </Card>

          {(dashboard?.industrialization_opportunities.length ?? 0) === 0 ? (
            <Card className="p-8 text-center space-y-3">
              <Factory className="mx-auto h-10 w-10 text-slate-400" />
              <h3 className="text-base font-semibold text-slate-900">
                Nenhum ponto cego agroindustrial detectado nos projectos activos
              </h3>
              <p className="mx-auto max-w-xl text-sm text-slate-500">
                Assim que existirem projectos primários aprovados ou em curso (ex.: Arroz no Moxico, Milho no Huambo ou
                Óleo de Palma no Uíge) sem unidade industrial correspondente na província, o radar destaca automaticamente a oportunidade aqui.
              </p>
              <div className="pt-2">
                <Link
                  href="/projects/new?sector=agroindustry&import_category=alimentares"
                  className="inline-flex items-center gap-2 rounded-xl bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800"
                >
                  <Plus className="h-4 w-4" />
                  Criar Projecto Agroindustrial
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
                        <Badge variant="info">{opp.commodity_label_pt}</Badge>
                        {opp.hs_prefix ? <Badge variant="default">SH {opp.hs_prefix}</Badge> : null}
                      </div>
                      <span className="rounded-lg bg-rose-50 px-2.5 py-1 text-xs font-bold text-rose-700">
                        Urgência {opp.opportunity_score.toFixed(0)}/100
                      </span>
                    </div>

                    <div>
                      <h3 className="text-base font-bold text-slate-900">{opp.recommended_plant_pt}</h3>
                      <p className="mt-1 text-xs text-slate-600">
                        Categoria INE vinculada: <strong>{opp.ine_category_name}</strong> · Lacuna IMI{" "}
                        <strong>{opp.ine_imi_pct.toFixed(1)}%</strong> · Crescimento{" "}
                        <strong>{opp.ine_yoy_growth_pct >= 0 ? "+" : ""}{opp.ine_yoy_growth_pct.toFixed(1)}%</strong>
                      </p>
                    </div>

                    <div className="grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-center text-xs">
                      <div>
                        <p className="text-slate-500">Agro Primário</p>
                        <p className="text-base font-bold text-emerald-700">{opp.upstream_projects_count}</p>
                      </div>
                      <div>
                        <p className="text-slate-500">Indústria Local</p>
                        <p className="text-base font-bold text-rose-700">{opp.downstream_projects_count}</p>
                      </div>
                      <div>
                        <p className="text-slate-500">Cobertura</p>
                        <p className="text-base font-bold text-slate-900">{opp.processing_coverage_pct.toFixed(0)}%</p>
                      </div>
                    </div>

                    {opp.privacy_masked ? (
                      <p className="text-[11px] text-slate-500 italic">
                        Volume exacto agregado protegido (sigilo multi-tenant até ≥2 entidades distintas na província).
                      </p>
                    ) : opp.upstream_annual_value_aoa ? (
                      <p className="text-xs text-slate-700">
                        Oferta agrícola estimada na província:{" "}
                        <strong>{fmtCompactMoney(opp.upstream_annual_value_aoa, "AOA")}/ano</strong>
                      </p>
                    ) : null}
                  </div>

                  <div className="mt-4 flex flex-wrap items-center gap-2 pt-3 border-t border-slate-100">
                    <Link
                      href={`/projects/new?${opp.prefill_query}`}
                      className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-teal-700 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-800 transition"
                    >
                      <Plus className="h-3.5 w-3.5" />
                      Criar Projecto para esta Lacuna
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
                    {st === "all" ? "Todos" : st === "active" ? "Activos" : st === "acknowledged" ? "Reconhecidos" : "Resolvidos"}
                  </button>
                ))}
              </div>
              <Button size="sm" onClick={() => void handleEvaluateAlerts()} loading={evaluating}>
                <BellRing className="h-3.5 w-3.5" />
                Avaliar Alertas Agora
              </Button>
            </div>

            {filteredAlerts.length === 0 ? (
              <Card className="p-8 text-center space-y-3">
                <Bell className="mx-auto h-9 w-9 text-slate-400" />
                <p className="text-sm font-medium text-slate-700">Nenhum alerta nesta fila ainda.</p>
                <p className="text-xs text-slate-500">
                  Clique em <strong>&ldquo;Avaliar & Disparar Alertas&rdquo;</strong> para analisar os dados INE mais recentes e gerar os alertas estratégicos.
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
                          <Badge variant={severityVariant(al.severity)}>{al.severity.toUpperCase()}</Badge>
                          <Badge variant="default">{alertTypeLabel(al.alert_type)}</Badge>
                          <Badge variant={al.status === "resolved" ? "success" : al.status === "acknowledged" ? "info" : "warning"}>
                            {al.status === "active" ? "Activo" : al.status === "acknowledged" ? "Reconhecido" : "Resolvido"}
                          </Badge>
                        </div>
                        <span className="text-[11px] text-slate-400">
                          {al.created_at ? new Date(al.created_at).toLocaleDateString("pt-PT") : ""}
                        </span>
                      </div>

                      <h3 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                        <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0" />
                        {al.title}
                      </h3>
                      <p className="text-xs text-slate-600">{al.summary}</p>
                      {al.recommendation ? (
                        <p className="rounded-lg bg-teal-50 px-3 py-2 text-xs text-teal-900">
                          <strong>Acção recomendada:</strong> {al.recommendation}
                        </p>
                      ) : null}

                      <div className="flex flex-wrap items-center gap-2 pt-1">
                        {prefill ? (
                          <Link
                            href={`/projects/new?${prefill}`}
                            className="inline-flex items-center gap-1 rounded-lg bg-teal-700 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-teal-800"
                          >
                            <Plus className="h-3.5 w-3.5" />
                            Criar Projecto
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
                                Reconhecer
                              </Button>
                            )}
                            {al.status !== "resolved" && (
                              <Button
                                size="sm"
                                variant="outline"
                                onClick={() => void handleAlertStatus(al, "resolved")}
                              >
                                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                                Resolver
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
                <h3 className="text-sm font-bold text-slate-900">Minhas Regras de Alerta</h3>
                <Button size="sm" variant="outline" onClick={() => setRuleModalOpen(true)}>
                  <BellPlus className="h-3.5 w-3.5" />
                  Nova
                </Button>
              </div>
              <p className="text-xs text-slate-500">
                Receba notificações automáticas no sino do sistema sempre que um limiar for ultrapassado.
              </p>

              {(dashboard?.alert_rules.length ?? 0) === 0 ? (
                <div className="rounded-xl border border-dashed border-slate-200 p-4 text-center text-xs text-slate-500">
                  Ainda não subscreveu regras personalizadas.
                </div>
              ) : (
                <div className="space-y-2.5">
                  {dashboard?.alert_rules.map((r) => (
                    <div key={r.id} className="rounded-xl border border-slate-200 p-3 text-xs space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-slate-800">{alertTypeLabel(r.rule_type)}</span>
                        <Badge variant={r.is_active ? "success" : "default"}>
                          {r.is_active ? "Activa" : "Pausada"}
                        </Badge>
                      </div>
                      <p className="text-slate-600">
                        Limiar: <strong>≥ {r.threshold_value}%</strong>
                        {r.category_code ? ` · Cat: ${r.category_code}` : " · Todas as categorias"}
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
                          {r.is_active ? "Pausar" : "Activar"}
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() =>
                            void importsApi.deleteAlertRule(r.id).then(() => {
                              toast.success("Regra removida");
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
        <div className="space-y-6">
          {dashboard?.permissions.can_manage_statistics ? (
            <div className="grid gap-6 lg:grid-cols-2">
              <Card className="p-5 space-y-4">
                <CardHeader
                  title="Registar / Atualizar Série INE ou AGT"
                  description="Suporta séries mensais/trimestrais do INE e campo hs_code para granularidade aduaneira AGT."
                />
                <form onSubmit={(e) => void handleSaveStatistic(e)} className="grid gap-3 sm:grid-cols-2">
                  <Select
                    label="Categoria INE"
                    value={statCat}
                    onChange={(e) => setStatCat(e.target.value)}
                  >
                    {(dashboard.category_catalog ?? []).map((c) => (
                      <option key={c.code} value={c.code}>
                        {c.name_pt}
                      </option>
                    ))}
                  </Select>
                  <Input
                    label="Código SH / HS (AGT v2.0 opcional)"
                    placeholder="Ex: 100630"
                    value={statHs}
                    onChange={(e) => setStatHs(e.target.value)}
                  />
                  <Input
                    label="Período (YYYY-MM ou YYYY-Q1)"
                    value={statPeriod}
                    onChange={(e) => setStatPeriod(e.target.value)}
                    required
                  />
                  <Input
                    label="Data de Referência"
                    type="date"
                    value={statPeriodDate}
                    onChange={(e) => setStatPeriodDate(e.target.value)}
                    required
                  />
                  <Input
                    label="Valor Importado (AOA)"
                    type="number"
                    placeholder="Ex: 112400000000"
                    value={statAoa}
                    onChange={(e) => setStatAoa(e.target.value)}
                    required
                  />
                  <Input
                    label="Valor Importado (USD opcional)"
                    type="number"
                    placeholder="Ex: 122500000"
                    value={statUsd}
                    onChange={(e) => setStatUsd(e.target.value)}
                  />
                  <Input
                    label="Estrutura (%) no Total"
                    type="number"
                    step="0.01"
                    placeholder="Ex: 8.45"
                    value={statStruct}
                    onChange={(e) => setStatStruct(e.target.value)}
                  />
                  <Input
                    label="Crescimento Homólogo (%)"
                    type="number"
                    step="0.01"
                    placeholder="Ex: 29.80"
                    value={statYoy}
                    onChange={(e) => setStatYoy(e.target.value)}
                  />
                  <Select
                    label="Fonte"
                    value={statSource}
                    onChange={(e) => setStatSource(e.target.value as "INE" | "AGT")}
                  >
                    <option value="INE">INE — Estatísticas Comércio Externo</option>
                    <option value="AGT">AGT — Pauta Aduaneira</option>
                  </Select>
                  <Select
                    label="Estado do Dado"
                    value={statStatus}
                    onChange={(e) => setStatStatus(e.target.value as "preliminary" | "definitive")}
                  >
                    <option value="preliminary">Preliminar</option>
                    <option value="definitive">Definitivo</option>
                  </Select>
                  <div className="sm:col-span-2">
                    <Input
                      label="Documento de Origem / Boletim"
                      placeholder="Ex: Folha de Informação Rápida INE - Nov/2026"
                      value={statDoc}
                      onChange={(e) => setStatDoc(e.target.value)}
                    />
                  </div>
                  <div className="sm:col-span-2 flex justify-end">
                    <Button type="submit" loading={savingStat}>
                      Guardar Série no Radar
                    </Button>
                  </div>
                </form>
              </Card>

              <Card className="p-5 space-y-4">
                <CardHeader
                  title="Importação em Lote (CSV / XLSX do INE ou AGT)"
                  description="Importe dezenas de categorias ou códigos SH de uma só vez a partir dos boletins oficiais."
                />
                <div className="space-y-3">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      void handleDownloadBlob(
                        () => importsApi.downloadTemplateCsv(),
                        "modelo_ine_agt_importacoes.csv",
                      )
                    }
                  >
                    <FileSpreadsheet className="h-4 w-4" />
                    Descarregar Modelo CSV (INE / AGT)
                  </Button>

                  <input
                    type="file"
                    accept=".csv,.xlsx,.xlsm"
                    onChange={(e) => {
                      setUploadFile(e.target.files?.[0] ?? null);
                      setUploadPreview(null);
                    }}
                    className="block w-full rounded-xl border border-slate-200 p-2.5 text-xs text-slate-700"
                  />

                  <div className="flex flex-wrap gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      disabled={!uploadFile}
                      loading={uploading}
                      onClick={() => void handleBulkUpload(true)}
                    >
                      Pré-visualizar
                    </Button>
                    <Button
                      type="button"
                      disabled={!uploadFile}
                      loading={uploading}
                      onClick={() => void handleBulkUpload(false)}
                    >
                      <Upload className="h-4 w-4" />
                      Importar & Atualizar Radar
                    </Button>
                  </div>

                  {uploadPreview && uploadPreview.length > 0 ? (
                    <div className="max-h-48 overflow-auto rounded-lg border border-slate-200 bg-slate-50 p-2 text-xs">
                      <p className="font-semibold text-slate-700 mb-1">
                        Pré-visualização ({uploadPreview.length} linhas):
                      </p>
                      {uploadPreview.slice(0, 6).map((r, i) => (
                        <div key={i} className="truncate py-0.5 text-slate-600">
                          {String(r.period)} · {String(r.category_code)} · {String(r.import_value_aoa)} AOA (YoY {String(r.yoy_growth)}%)
                        </div>
                      ))}
                    </div>
                  ) : null}
                </div>
              </Card>
            </div>
          ) : (
            <Card className="p-4 bg-slate-50 border-slate-200 text-xs text-slate-600 flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-slate-500" />
              Modo de consulta: apenas administradores e analistas financeiros podem publicar novas séries do INE/AGT.
            </Card>
          )}

          <Card className="overflow-hidden">
            <div className="border-b border-slate-200 px-4 py-3 font-semibold text-sm text-slate-800">
              Registos Históricos Armazenados ({statistics.length})
            </div>
            <div className="overflow-x-auto max-h-[420px]">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-2.5">Período</th>
                    <th className="px-4 py-2.5">Categoria</th>
                    <th className="px-4 py-2.5">Código SH</th>
                    <th className="px-4 py-2.5">Valor AOA</th>
                    <th className="px-4 py-2.5">Valor USD</th>
                    <th className="px-4 py-2.5">Estrutura</th>
                    <th className="px-4 py-2.5">Homólogo</th>
                    <th className="px-4 py-2.5">Fonte / Estado</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {statistics.map((st) => (
                    <tr key={st.id} className="hover:bg-slate-50">
                      <td className="px-4 py-2.5 font-semibold">{st.period}</td>
                      <td className="px-4 py-2.5">{st.product_label || st.category_code}</td>
                      <td className="px-4 py-2.5 font-mono">{st.hs_code || "—"}</td>
                      <td className="px-4 py-2.5">{fmtCompactMoney(st.import_value_aoa, "AOA")}</td>
                      <td className="px-4 py-2.5">{fmtCompactMoney(st.import_value_usd, "USD")}</td>
                      <td className="px-4 py-2.5">{st.structure_pct.toFixed(2)}%</td>
                      <td className="px-4 py-2.5 font-semibold text-amber-700">
                        {st.yoy_growth >= 0 ? "+" : ""}{st.yoy_growth.toFixed(2)}%
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge variant={st.data_status === "definitive" ? "success" : "warning"}>
                          {st.source} · {st.data_status === "definitive" ? "Definitivo" : "Preliminar"}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}

      {/* Modal: Subscrever Regra de Alerta */}
      <Modal
        open={ruleModalOpen}
        onClose={() => setRuleModalOpen(false)}
        title="Subscrever Nova Regra de Alerta de Importação"
      >
        <form onSubmit={(e) => void handleCreateRule(e)} className="space-y-4">
          <Select
            label="Gatilho do Alerta"
            value={ruleType}
            onChange={(e) =>
              setRuleType(
                e.target.value as "high_imi" | "yoy_surge" | "origin_concentration" | "agro_industrial_gap",
              )
            }
          >
            <option value="high_imi">Lacuna de Substituição Elevada (IMI ≥ limiar %)</option>
            <option value="yoy_surge">Aceleração de Importações (YoY ≥ limiar %)</option>
            <option value="agro_industrial_gap">Ponto Cego Agro-Indústria (Score ≥ limiar)</option>
            <option value="origin_concentration">Concentração num Único País (&gt; limiar %)</option>
          </Select>
          <Select
            label="Categoria INE (opcional — todas se vazio)"
            value={ruleCategory}
            onChange={(e) => setRuleCategory(e.target.value)}
          >
            <option value="">Todas as categorias INE</option>
            {(dashboard?.category_catalog ?? []).map((c) => (
              <option key={c.code} value={c.code}>
                {c.name_pt}
              </option>
            ))}
          </Select>
          {ruleType === "agro_industrial_gap" ? (
            <Input
              label="Província alvo (opcional)"
              placeholder="Ex: moxico, huambo, benguela"
              value={ruleProvince}
              onChange={(e) => setRuleProvince(e.target.value)}
            />
          ) : null}
          <Input
            label="Limiar de Disparo (% ou Score)"
            type="number"
            value={ruleThreshold}
            onChange={(e) => setRuleThreshold(e.target.value)}
            required
          />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setRuleModalOpen(false)}>
              Cancelar
            </Button>
            <Button type="submit" loading={savingRule}>
              Guardar Regra & Subscrever
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
