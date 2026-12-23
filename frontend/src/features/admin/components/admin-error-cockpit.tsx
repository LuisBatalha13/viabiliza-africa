"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  Copy,
  ExternalLink,
  FileWarning,
  RefreshCw,
  Search,
  ShieldAlert,
  Stethoscope,
  Wrench,
  XCircle,
  Zap,
} from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  adminApi,
  type ErrorTelemetryResponse,
  type SystemErrorEvent,
} from "@/lib/api/admin-api";
import { ApiError } from "@/lib/api/http-client";
import { cn } from "@/lib/utils/cn";
import { formatDateTime } from "@/lib/utils/format";

const MODULE_LABELS: Record<string, { pt: string; en: string; fr: string }> = {
  all: { pt: "Todos os módulos", en: "All modules", fr: "Tous les modules" },
  reports: { pt: "Relatórios & Dossier PDF", en: "Reports & PDF Dossier", fr: "Rapports & Dossier PDF" },
  ingestion: { pt: "Ingestão & Custos", en: "Ingestion & Costs", fr: "Ingestion & Coûts" },
  analysis: { pt: "Análise Financeira", en: "Financial Analysis", fr: "Analyse Financière" },
  ipo: { pt: "IPO & Valuation", en: "IPO & Valuation", fr: "IPO & Valorisation" },
  subscriptions: { pt: "Pagamentos & Planos", en: "Payments & Plans", fr: "Paiements & Plans" },
  connect: { pt: "ViabilizA+ Connect", en: "ViabilizA+ Connect", fr: "ViabilizA+ Connect" },
  markets: { pt: "Mercados & AEO", en: "Markets & AEO", fr: "Marchés & AEO" },
  imports: { pt: "Importações", en: "Imports", fr: "Importations" },
  frontend: { pt: "Interface / Browser", en: "Interface / Browser", fr: "Interface / Navigateur" },
  auth: { pt: "Autenticação", en: "Authentication", fr: "Authentification" },
  projects: { pt: "Projectos", en: "Projects", fr: "Projets" },
  system: { pt: "Sistema / API", en: "System / API", fr: "Système / API" },
};

const SEVERITY_BADGE: Record<string, { pt: string; en: string; fr: string; cls: string }> = {
  critical: { pt: "CRÍTICO", en: "CRITICAL", fr: "CRITIQUE", cls: "bg-red-100 text-red-800 border-red-200" },
  high: { pt: "ALTO", en: "HIGH", fr: "ÉLEVÉ", cls: "bg-orange-100 text-orange-800 border-orange-200" },
  medium: { pt: "MÉDIO", en: "MEDIUM", fr: "MOYEN", cls: "bg-amber-100 text-amber-800 border-amber-200" },
  low: { pt: "BAIXO", en: "LOW", fr: "FAIBLE", cls: "bg-slate-100 text-slate-700 border-slate-200" },
};

export function AdminErrorCockpit({ onSummaryChange }: { onSummaryChange?: (openCount: number) => void }) {
  const { locale, intlLocale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [data, setData] = useState<ErrorTelemetryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [liveMode, setLiveMode] = useState(true);

  const [status, setStatus] = useState<"open" | "resolved" | "ignored" | "all">("open");
  const [moduleFilter, setModuleFilter] = useState<string>("all");
  const [severityFilter, setSeverityFilter] = useState<string>("all");
  const [search, setSearch] = useState("");
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [notesById, setNotesById] = useState<Record<string, string>>({});
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = useCallback(
    async (silent = false) => {
      if (silent) setRefreshing(true);
      else setLoading(true);
      try {
        const res = await adminApi.errorTelemetry({
          status,
          module: moduleFilter,
          severity: severityFilter,
          search: search.trim() || undefined,
          limit: 60,
        });
        setData(res);
        onSummaryChange?.(res.summary?.open_count ?? 0);
      } catch (err) {
        if (!silent) {
          toast.error(
            err instanceof ApiError
              ? err.message
              : t3("Erro ao carregar telemetria de erros", "Failed to load error telemetry", "Erreur lors du chargement de la télémétrie"),
          );
        }
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [status, moduleFilter, severityFilter, search, onSummaryChange, t3],
  );

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (!liveMode) return;
    const id = window.setInterval(() => void load(true), 30000);
    return () => window.clearInterval(id);
  }, [liveMode, load]);

  async function handleStatusChange(item: SystemErrorEvent, nextStatus: "open" | "resolved" | "ignored") {
    setBusyId(item.id);
    try {
      await adminApi.updateErrorTelemetry(item.id, {
        status: nextStatus,
        resolution_note: notesById[item.id] ?? item.resolution_note ?? undefined,
      });
      toast.success(
        nextStatus === "resolved"
          ? t3("Incidente marcado como resolvido.", "Incident marked as resolved.", "Incident marqué comme résolu.")
          : nextStatus === "ignored"
            ? t3("Incidente arquivado/ignorado.", "Incident archived/ignored.", "Incident archivé/ignoré.")
            : t3("Incidente reaberto.", "Incident reopened.", "Incident rouvert."),
      );
      await load(true);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : t3("Falha ao actualizar estado", "Failed to update status", "Échec de la mise à jour du statut"),
      );
    } finally {
      setBusyId(null);
    }
  }

  function copyClientMessage(text: string) {
    void navigator.clipboard.writeText(text);
    toast.success(
      t3("Mensagem de apoio ao cliente copiada!", "Client support message copied!", "Message d'assistance client copié !"),
    );
  }

  if (loading && !data) {
    return (
      <PageLoader
        message={t3(
          "A carregar Computador de Bordo de Erros...",
          "Loading error telemetry cockpit...",
          "Chargement du cockpit d'erreurs...",
        )}
      />
    );
  }

  const summary = data?.summary ?? {
    open_count: 0,
    critical_high_open: 0,
    reports_open: 0,
    today_count: 0,
    open_by_module: {},
  };
  const items = data?.items ?? [];

  return (
    <div className="space-y-5">
      {/* Header do Computador de Bordo */}
      <div className="relative overflow-hidden rounded-3xl border border-rose-200/60 bg-gradient-to-br from-[#0B1F3A] via-slate-900 to-rose-950 px-6 py-6 text-white shadow-xl">
        <div className="pointer-events-none absolute -right-12 -top-12 h-44 w-44 rounded-full bg-rose-500/20 blur-3xl" />
        <div className="relative flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.2em] text-rose-200">
              <Stethoscope className="h-4 w-4" />
              {t3(
                "Computador de Bordo · Monitorização Proactiva",
                "Proactive Support Telemetry",
                "Cockpit · Surveillance Proactive",
              )}
              {liveMode ? (
                <span className="ml-2 inline-flex items-center gap-1.5 rounded-full bg-emerald-500/20 px-2 py-0.5 text-[10px] font-bold text-emerald-300">
                  <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-400" />
                  LIVE 30s
                </span>
              ) : null}
            </p>
            <h2 className="mt-1 text-2xl font-bold">
              {t3(
                "Centro de Diagnóstico & Correcção de Erros",
                "Client & Office Error Flight Deck",
                "Centre de Diagnostic & Correction d'Erreurs",
              )}
            </h2>
            <p className="mt-1 max-w-2xl text-sm text-slate-200/85">
              {t3(
                "Captura automática de falhas em relatórios, ingestão, análise, pagamentos e browser — com diagnóstico da natureza do erro, correcção devida e resposta pronta para enviar ao cliente ou escritório antes mesmo de reclamarem.",
                "Automatic capture of report generation, ingestion, analysis, payment and browser failures with root-cause and ready-to-send client guidance.",
                "Capture automatique des pannes (rapports, ingestion, analyse, paiements, navigateur) avec cause racine, correctif recommandé et réponse prête pour le client.",
              )}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              variant="outline"
              className={cn(
                "border-white/20 bg-white/10 text-white hover:bg-white/20",
                liveMode && "ring-2 ring-emerald-400/60",
              )}
              onClick={() => setLiveMode((v) => !v)}
            >
              <Zap className={cn("h-4 w-4", liveMode && "text-emerald-300")} />
              <span className="ml-1 text-xs">{liveMode ? "Live ON" : "Live OFF"}</span>
            </Button>
            <Button
              size="sm"
              variant="outline"
              className="border-white/20 bg-white/10 text-white hover:bg-white/20"
              onClick={() => void load(true)}
              disabled={refreshing}
            >
              <RefreshCw className={cn("h-4 w-4", refreshing && "animate-spin")} />
            </Button>
          </div>
        </div>

        {/* 4 KPIs */}
        <div className="relative mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: t3("Incidentes abertos", "Open incidents", "Incidents ouverts"), value: summary.open_count, icon: AlertTriangle, tone: "text-amber-300" },
            { label: t3("Críticos & Altos", "Critical / High", "Critiques / Élevés"), value: summary.critical_high_open, icon: ShieldAlert, tone: "text-rose-300" },
            { label: t3("Erros em relatórios", "Report errors", "Erreurs de rapport"), value: summary.reports_open, icon: FileWarning, tone: "text-emerald-300" },
            { label: t3("Registados hoje", "Captured today", "Capturés aujourd'hui"), value: summary.today_count, icon: CheckCircle2, tone: "text-teal-300" },
          ].map((k) => (
            <div key={k.label} className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 backdrop-blur-sm">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/10">
                <k.icon className={cn("h-5 w-5", k.tone)} />
              </div>
              <div>
                <p className="text-2xl font-bold">{k.value}</p>
                <p className="text-xs text-slate-200/75">{k.label}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Filtros */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-zinc-400" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t3(
                "Pesquisar por cliente, email, erro, endpoint...",
                "Search by client, email, error, endpoint...",
                "Rechercher par client, e-mail, erreur, endpoint...",
              )}
              className="pl-9"
            />
          </div>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value as "open" | "resolved" | "ignored" | "all")}
            className="h-9 rounded-lg border border-zinc-200 bg-white px-3 text-xs font-medium text-zinc-700"
          >
            <option value="open">{t3("Estado: Abertos", "Status: Open", "Statut : Ouverts")}</option>
            <option value="resolved">{t3("Estado: Resolvidos", "Status: Resolved", "Statut : Résolus")}</option>
            <option value="ignored">{t3("Estado: Ignorados", "Status: Ignored", "Statut : Ignorés")}</option>
            <option value="all">{t3("Estado: Todos", "Status: All", "Statut : Tous")}</option>
          </select>
          <select
            value={moduleFilter}
            onChange={(e) => setModuleFilter(e.target.value)}
            className="h-9 rounded-lg border border-zinc-200 bg-white px-3 text-xs font-medium text-zinc-700"
          >
            {Object.entries(MODULE_LABELS).map(([k, lbl]) => (
              <option key={k} value={k}>
                {t3(lbl.pt, lbl.en, lbl.fr)}
                {summary.open_by_module[k] ? ` (${summary.open_by_module[k]})` : ""}
              </option>
            ))}
          </select>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="h-9 rounded-lg border border-zinc-200 bg-white px-3 text-xs font-medium text-zinc-700"
          >
            <option value="all">{t3("Severidade: Todas", "Severity: All", "Gravité : Toutes")}</option>
            <option value="critical">{t3("Crítica", "Critical", "Critique")}</option>
            <option value="high">{t3("Alta", "High", "Élevée")}</option>
            <option value="medium">{t3("Média", "Medium", "Moyenne")}</option>
            <option value="low">{t3("Baixa", "Low", "Faible")}</option>
          </select>
        </div>
      </Card>

      {/* Lista de Incidentes */}
      {items.length === 0 ? (
        <Card className="p-8 text-center">
          <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-500" />
          <h3 className="mt-3 text-base font-semibold text-zinc-900">
            {t3("Nenhum incidente neste filtro", "No incidents match this filter", "Aucun incident dans ce filtre")}
          </h3>
          <p className="mt-1 text-sm text-zinc-500">
            {t3(
              "Sempre que um cliente ou escritório encontrar qualquer falha na geração de relatórios, custos, análises ou plataforma, ela aparecerá aqui com o diagnóstico automático.",
              "Whenever a client or office encounters any failure in report generation, costs, analysis or the platform, it will appear here with automatic diagnostics.",
              "Dès qu'un client ou un cabinet rencontre une erreur (rapports, coûts, analyses ou plateforme), elle apparaîtra ici avec le diagnostic automatique.",
            )}
          </p>
        </Card>
      ) : (
        <div className="space-y-3">
          {items.map((item) => {
            const sev = SEVERITY_BADGE[item.severity] ?? SEVERITY_BADGE.medium!;
            const modLbl = MODULE_LABELS[item.module];
            const isExpanded = expandedId === item.id;
            return (
              <Card key={item.id} className="overflow-hidden border border-zinc-200/90 p-0 shadow-sm">
                <div className="p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className={cn("rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase", sev.cls)}>
                          {t3(sev.pt, sev.en, sev.fr)}
                        </span>
                        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-800">
                          {modLbl ? t3(modLbl.pt, modLbl.en, modLbl.fr) : item.module}
                        </span>
                        {item.http_status ? (
                          <span className="rounded bg-zinc-100 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-zinc-700">
                            {item.http_method ?? "HTTP"} {item.http_status}
                          </span>
                        ) : null}
                        <span className="text-xs text-zinc-500">
                          {formatDateTime(item.created_at, intlLocale)}
                        </span>
                      </div>

                      <p className="text-sm font-semibold text-zinc-900">{item.error_message}</p>

                      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-zinc-600">
                        <span>
                          <strong>{t3("Cliente/Escritório:", "Client/Office:", "Client/Cabinet :")}</strong>{" "}
                          {item.user_name
                            ? `${item.user_name} (${item.user_email ?? "—"})`
                            : item.user_email ?? t3("Sessão anónima", "Anonymous session", "Session anonyme")}{" "}
                          {item.user_role ? `· [${item.user_role}]` : ""}
                        </span>
                        {item.endpoint ? (
                          <span className="font-mono text-[11px] text-zinc-500">{item.endpoint}</span>
                        ) : null}
                        {item.project_id ? (
                          <Link
                            href={`/projects/${item.project_id}`}
                            className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
                          >
                            {t3("Abrir Projecto", "Open Project", "Ouvrir le Projet")} <ExternalLink className="h-3 w-3" />
                          </Link>
                        ) : null}
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => copyClientMessage(item.client_message_pt)}
                        title={t3(
                          "Copiar orientação pronta para enviar ao cliente",
                          "Copy ready-to-send client guidance",
                          "Copier le message prêt à envoyer au client",
                        )}
                      >
                        <Copy className="mr-1 h-3.5 w-3.5" /> {t3("Copiar resposta", "Copy reply", "Copier la réponse")}
                      </Button>
                      {item.status === "open" ? (
                        <Button
                          size="sm"
                          onClick={() => void handleStatusChange(item, "resolved")}
                          disabled={busyId === item.id}
                        >
                          <CheckCircle2 className="mr-1 h-3.5 w-3.5" /> {t3("Resolver", "Resolve", "Résoudre")}
                        </Button>
                      ) : (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void handleStatusChange(item, "open")}
                          disabled={busyId === item.id}
                        >
                          {t3("Reabrir", "Reopen", "Rouvrir")}
                        </Button>
                      )}
                      <button
                        type="button"
                        onClick={() => setExpandedId(isExpanded ? null : item.id)}
                        className="rounded-lg border border-zinc-200 p-1.5 text-zinc-500 hover:bg-zinc-50"
                        title={t3("Detalhes técnicos e nota", "Technical details and note", "Détails techniques et note")}
                      >
                        <ChevronDown className={cn("h-4 w-4 transition-transform", isExpanded && "rotate-180")} />
                      </button>
                    </div>
                  </div>

                  {/* Diagnóstico & Correcção Devida sempre visíveis */}
                  <div className="mt-3 grid gap-2.5 md:grid-cols-3">
                    <div className="rounded-xl border border-amber-200/80 bg-amber-50/50 p-3 text-xs">
                      <p className="font-bold uppercase tracking-wider text-amber-900">
                        {t3("Natureza / Causa Raiz", "Nature / Root Cause", "Nature / Cause Racine")} ({item.error_category})
                      </p>
                      <p className="mt-1 leading-relaxed text-zinc-700">{item.root_cause_pt}</p>
                    </div>
                    <div className="rounded-xl border border-teal-200/80 bg-teal-50/50 p-3 text-xs">
                      <p className="flex items-center gap-1 font-bold uppercase tracking-wider text-teal-900">
                        <Wrench className="h-3.5 w-3.5" />{" "}
                        {t3("Correcção Devida (Admin/Suporte)", "Recommended Fix (Admin/Support)", "Correctif Recommandé (Admin/Support)")}
                      </p>
                      <p className="mt-1 leading-relaxed text-zinc-700">{item.suggested_fix_pt}</p>
                    </div>
                    <div className="rounded-xl border border-emerald-200/80 bg-emerald-50/50 p-3 text-xs">
                      <p className="font-bold uppercase tracking-wider text-emerald-900">
                        {t3("Orientação Pronta para o Cliente", "Ready-to-Send Client Guidance", "Réponse Prête pour le Client")}
                      </p>
                      <p className="mt-1 leading-relaxed text-zinc-700">{item.client_message_pt}</p>
                    </div>
                  </div>

                  {isExpanded ? (
                    <div className="mt-3 space-y-3 border-t border-zinc-100 pt-3 text-xs">
                      <div className="flex flex-wrap items-center gap-2">
                        <Input
                          value={notesById[item.id] ?? item.resolution_note ?? ""}
                          onChange={(e) => setNotesById((prev) => ({ ...prev, [item.id]: e.target.value }))}
                          placeholder={t3(
                            "Adicionar nota interna de resolução / contacto efectuado...",
                            "Add internal resolution / outreach note...",
                            "Ajouter une note interne de résolution / suivi...",
                          )}
                          className="min-w-[260px] flex-1"
                        />
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => void handleStatusChange(item, "ignored")}
                          disabled={busyId === item.id}
                        >
                          <XCircle className="mr-1 h-3.5 w-3.5" /> {t3("Ignorar ruído", "Ignore noise", "Ignorer le bruit")}
                        </Button>
                      </div>
                      {item.stack_excerpt ? (
                        <pre className="max-h-56 overflow-auto rounded-xl bg-slate-950 p-3 font-mono text-[11px] text-rose-200">
                          {item.stack_excerpt}
                        </pre>
                      ) : null}
                      {item.error_details && Object.keys(item.error_details).length > 0 ? (
                        <pre className="max-h-40 overflow-auto rounded-xl bg-zinc-900 p-3 font-mono text-[11px] text-zinc-200">
                          {JSON.stringify(item.error_details, null, 2)}
                        </pre>
                      ) : null}
                    </div>
                  ) : null}
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
