"use client";

import { useCallback, useEffect, useMemo, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { toast } from "sonner";
import { AlertTriangle, BarChart2, Building2, Calendar, CalendarCheck2, CalendarX2, CheckCircle2, Download, ExternalLink, FileSpreadsheet, Globe2, List, Mail, MapPin, Paperclip, Phone, Plus, RefreshCw, SlidersHorizontal, Star, Trash2, Upload } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  commandCenterApi,
  type AgendaConfirmationStatus,
  type InstitutionalAgendaEvent,
} from "@/lib/api/command-center-api";
import { ApiError } from "@/lib/api/http-client";
import {
  partnershipsApi,
  type InstitutionalPartnership,
  type PartnerPriorityTier,
  type PartnershipStatus,
} from "@/lib/api/partnerships-api";
import { PartnershipAttachmentsModal } from "@/features/partnerships/components/partnership-attachments-modal";
import { cn } from "@/lib/utils/cn";

type ViewMode = "gantt" | "calendar_list" | "institutions";

const CONFIRM_META: Record<
  AgendaConfirmationStatus,
  { pt: string; en: string; fr: string; badgeClass: string; barClass: string }
> = {
  planned: {
    pt: "Planeado",
    en: "Planned",
    fr: "Planifié",
    badgeClass: "bg-slate-100 text-slate-700 border-slate-200",
    barClass: "bg-[#0B2265]",
  },
  awaiting_confirmation: {
    pt: "Aguarda Confirmação",
    en: "Awaiting Confirmation",
    fr: "En attente",
    badgeClass: "bg-amber-100 text-amber-800 border-amber-200",
    barClass: "bg-amber-700",
  },
  confirmed: {
    pt: "Confirmado",
    en: "Confirmed",
    fr: "Confirmé",
    badgeClass: "bg-emerald-100 text-emerald-800 border-emerald-200",
    barClass: "bg-emerald-600",
  },
  unconfirmed: {
    pt: "Desconfirmado",
    en: "Unconfirmed",
    fr: "Déconfirmé",
    badgeClass: "bg-rose-100 text-rose-800 border-rose-200",
    barClass: "bg-rose-600",
  },
  completed: {
    pt: "Realizado",
    en: "Completed",
    fr: "Réalisé",
    badgeClass: "bg-teal-100 text-teal-800 border-teal-200",
    barClass: "bg-teal-700",
  },
  cancelled: {
    pt: "Cancelado",
    en: "Cancelled",
    fr: "Annulé",
    badgeClass: "bg-zinc-200 text-zinc-700 border-zinc-300",
    barClass: "bg-zinc-400",
  },
};

const PRIORITY_META: Record<
  PartnerPriorityTier,
  { pt: string; en: string; fr: string; cls: string; rank: number }
> = {
  very_high: { pt: "Muito Alta", en: "Very High", fr: "Très Haute", cls: "bg-rose-100 text-rose-800", rank: 1 },
  high: { pt: "Alta", en: "High", fr: "Haute", cls: "bg-amber-100 text-amber-800", rank: 2 },
  medium_high: { pt: "Média-Alta", en: "Medium-High", fr: "Moyenne-Haute", cls: "bg-sky-100 text-sky-800", rank: 3 },
  medium: { pt: "Média", en: "Medium", fr: "Moyenne", cls: "bg-slate-100 text-slate-700", rank: 4 },
};

const PARTNER_STATUS_OPTIONS: Array<{ id: PartnershipStatus; pt: string; en: string; fr: string }> = [
  { id: "prospect", pt: "Prospecção", en: "Prospect", fr: "Prospection" },
  { id: "contacted", pt: "Em Contacto", en: "Contacted", fr: "Contacté" },
  { id: "proposal_sent", pt: "Ofício Enviado", en: "Proposal Sent", fr: "Courrier Envoyé" },
  { id: "negotiation", pt: "Em Negociação", en: "Negotiation", fr: "Négociation" },
  { id: "pilot_90d", pt: "Piloto 90 Dias", en: "90-Day Pilot", fr: "Pilote 90 Jours" },
  { id: "active_partner", pt: "Parceiro Activo", en: "Active Partner", fr: "Partenaire Actif" },
  { id: "suspended", pt: "Suspenso", en: "Suspended", fr: "Suspendu" },
];

export function AdminPartnershipsAgendaPanel({
  countryScope = "ALL",
  canEdit = true,
  canDelete = true,
}: {
  countryScope?: string;
  canEdit?: boolean;
  canDelete?: boolean;
}) {
  const { locale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [loading, setLoading] = useState(true);
  const [migrationRequired, setMigrationRequired] = useState(false);
  const [events, setEvents] = useState<InstitutionalAgendaEvent[]>([]);
  const [partnerships, setPartnerships] = useState<InstitutionalPartnership[]>([]);
  const [alerts, setAlerts] = useState<InstitutionalAgendaEvent[]>([]);

  const [view, setView] = useState<ViewMode>("gantt");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [importingXlsx, setImportingXlsx] = useState(false);
  const [seeding2027, setSeeding2027] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  // Modais de Confirmação / Desconfirmação / Criação
  const [confirmTarget, setConfirmTarget] = useState<InstitutionalAgendaEvent | null>(null);
  const [confirmMode, setConfirmMode] = useState<"confirm" | "unconfirm">("confirm");
  const [confirmNote, setConfirmNote] = useState("");
  const [confirmDateTime, setConfirmDateTime] = useState("");
  const [confirmLocation, setConfirmLocation] = useState("");
  const [savingConfirm, setSavingConfirm] = useState(false);

  const [createOpen, setCreateOpen] = useState(false);
  const [savingCreate, setSavingCreate] = useState(false);
  const [evCountry, setEvCountry] = useState(countryScope === "ALL" ? "AO" : countryScope);
  const [evAcronym, setEvAcronym] = useState("");
  const [evInstName, setEvInstName] = useState("");
  const [evTitle, setEvTitle] = useState("");
  const [evObjective, setEvObjective] = useState("");
  const [evStart, setEvStart] = useState("2027-01-11");
  const [evEnd, setEvEnd] = useState("2027-01-15");
  const [evLocation, setEvLocation] = useState("");
  const [evPriority, setEvPriority] = useState<PartnerPriorityTier>("very_high");
  const [evAlertDays, setEvAlertDays] = useState("5");
  const [evPartnerId, setEvPartnerId] = useState<string>("");

  const [attTarget, setAttTarget] = useState<InstitutionalPartnership | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await commandCenterApi.listAgenda({
        country: countryScope,
        confirmation_status: statusFilter !== "all" ? statusFilter : undefined,
        search: search.trim() || undefined,
      });
      setEvents(res.events ?? []);
      setPartnerships(res.partnerships ?? []);
      setAlerts(res.alerts ?? []);
      setMigrationRequired(Boolean(res.migration_required));
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : t3("Erro ao carregar agenda institucional.", "Failed to load agenda.", "Erreur de chargement."),
      );
    } finally {
      setLoading(false);
    }
  }, [countryScope, statusFilter, search, t3]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  useEffect(() => {
    setEvCountry(countryScope === "ALL" ? "AO" : countryScope);
  }, [countryScope]);

  const filteredEvents = useMemo(() => {
    const q = search.trim().toLowerCase();
    return events.filter((e) => {
      if (statusFilter !== "all" && e.confirmation_status !== statusFilter) return false;
      if (!q) return true;
      return `${e.institution_acronym ?? ""} ${e.institution_name} ${e.title} ${e.objective ?? ""}`
        .toLowerCase()
        .includes(q);
    });
  }, [events, search, statusFilter]);

  const sortedPartnerships = useMemo(() => {
    const q = search.trim().toLowerCase();
    return [...partnerships]
      .filter((p) => {
        if (!q) return true;
        return `${p.acronym ?? ""} ${p.institution_name} ${p.ecosystem_role ?? ""} ${p.program_focus ?? ""} ${p.contact_email}`
          .toLowerCase()
          .includes(q);
      })
      .sort((a, b) => {
        const ra = PRIORITY_META[(a.priority_tier as PartnerPriorityTier) || "high"]?.rank ?? 9;
        const rb = PRIORITY_META[(b.priority_tier as PartnerPriorityTier) || "high"]?.rank ?? 9;
        return ra - rb;
      });
  }, [partnerships, search]);

  // Janela dinâmica do Gantt (cobre todos os meses do intervalo dos eventos)
  const ganttWindow = useMemo(() => {
    const dates = filteredEvents.flatMap((e) => [e.start_date, e.end_date]).filter(Boolean).sort();
    const minD = dates[0] ? new Date(`${dates[0].slice(0, 10)}T00:00:00Z`) : new Date("2027-01-01T00:00:00Z");
    const maxD = dates[dates.length - 1]
      ? new Date(`${dates[dates.length - 1].slice(0, 10)}T00:00:00Z`)
      : new Date("2027-03-31T00:00:00Z");

    const startMonth = new Date(Date.UTC(minD.getUTCFullYear(), minD.getUTCMonth(), 1));
    const endMonth = new Date(Date.UTC(maxD.getUTCFullYear(), maxD.getUTCMonth() + 1, 0));
    const minSpanEnd = new Date(Date.UTC(startMonth.getUTCFullYear(), startMonth.getUTCMonth() + 3, 0));
    const windowEnd = endMonth > minSpanEnd ? endMonth : minSpanEnd;

    const months: Array<{ key: string; label: string }> = [];
    const cur = new Date(startMonth);
    const monthNamesPt = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"];
    const monthNamesEn = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const monthNamesFr = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"];
    const names = locale === "fr" ? monthNamesFr : locale === "en" ? monthNamesEn : monthNamesPt;

    while (cur <= windowEnd && months.length < 18) {
      months.push({
        key: `${cur.getUTCFullYear()}-${cur.getUTCMonth() + 1}`,
        label: `${names[cur.getUTCMonth()]} ${String(cur.getUTCFullYear()).slice(-2)}`,
      });
      cur.setUTCMonth(cur.getUTCMonth() + 1);
    }
    return {
      startMs: startMonth.getTime(),
      endMs: windowEnd.getTime(),
      totalMs: Math.max(86_400_000, windowEnd.getTime() - startMonth.getTime()),
      months,
    };
  }, [filteredEvents, locale]);

  function openConfirmModal(ev: InstitutionalAgendaEvent, mode: "confirm" | "unconfirm") {
    setConfirmTarget(ev);
    setConfirmMode(mode);
    setConfirmNote(ev.confirmation_note ?? "");
    setConfirmDateTime(ev.meeting_datetime ? ev.meeting_datetime.slice(0, 16) : `${ev.start_date.slice(0, 10)}T10:00`);
    setConfirmLocation(ev.location_or_link ?? "");
  }

  async function handleConfirmSubmit(e: FormEvent) {
    e.preventDefault();
    if (!confirmTarget) return;
    setSavingConfirm(true);
    try {
      if (confirmMode === "confirm") {
        await commandCenterApi.confirmEvent(confirmTarget.id, {
          note: confirmNote || undefined,
          meeting_datetime: confirmDateTime || undefined,
          location_or_link: confirmLocation || undefined,
        });
        toast.success(t3("Encontro confirmado!", "Meeting confirmed!", "Réunion confirmée !"));
      } else {
        await commandCenterApi.unconfirmEvent(confirmTarget.id, {
          note: confirmNote || t3("Desconfirmado para reagendamento.", "Unconfirmed for rescheduling.", "Déconfirmée pour reprogrammation."),
        });
        toast.success(t3("Encontro desconfirmado / marcado para reagendamento.", "Meeting unconfirmed.", "Réunion déconfirmée."));
      }
      setConfirmTarget(null);
      await loadData();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Falha ao actualizar confirmação.", "Update failed.", "Échec de mise à jour."));
    } finally {
      setSavingConfirm(false);
    }
  }

  async function handleCreateEvent(e: FormEvent) {
    e.preventDefault();
    if (!evInstName.trim() || !evTitle.trim() || !evStart) return;
    setSavingCreate(true);
    try {
      await commandCenterApi.createEvent({
        country: evCountry,
        partnership_id: evPartnerId || null,
        institution_acronym: evAcronym.trim() || undefined,
        institution_name: evInstName.trim(),
        title: evTitle.trim(),
        objective: evObjective.trim() || undefined,
        start_date: evStart,
        end_date: evEnd || evStart,
        location_or_link: evLocation.trim() || undefined,
        priority_tier: evPriority,
        is_opening_priority: evPriority === "very_high",
        alert_days_before: Math.max(0, parseInt(evAlertDays, 10) || 3),
        confirmation_status: "planned",
      });
      toast.success(t3("Actividade adicionada à agenda Gantt!", "Activity added to Gantt schedule!", "Activité ajoutée au calendrier !"));
      setCreateOpen(false);
      setEvTitle("");
      setEvObjective("");
      await loadData();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao criar evento.", "Create failed.", "Échec de création."));
    } finally {
      setSavingCreate(false);
    }
  }

  async function handleImportExcel(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setImportingXlsx(true);
    try {
      const cc = countryScope === "ALL" ? "AO" : countryScope;
      const res = await commandCenterApi.importAgendaXlsx(file, cc);
      toast.success(
        t3(
          `${res.imported_count} actividades importadas via Excel (${res.import_batch_id}).`,
          `${res.imported_count} activities imported from Excel.`,
          `${res.imported_count} activités importées depuis Excel.`,
        ),
      );
      await loadData();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Falha ao importar Excel.", "Excel import failed.", "Échec d'import Excel."));
    } finally {
      setImportingXlsx(false);
    }
  }

  async function handleSeed2027() {
    setSeeding2027(true);
    try {
      const res = await commandCenterApi.seedAngola2027();
      toast.success(
        t3(
          `Sincronizado: +${res.institutions_added} instituições e +${res.events_added} marcos Agenda 2027.`,
          `Synced: +${res.institutions_added} institutions & +${res.events_added} 2027 milestones.`,
          `Synchronisé : +${res.institutions_added} institutions & +${res.events_added} jalons 2027.`,
        ),
      );
      await loadData();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Erro ao sincronizar.", "Sync failed.", "Échec de synchronisation."));
    } finally {
      setSeeding2027(false);
    }
  }

  async function handlePartnerStatusChange(p: InstitutionalPartnership, nextStatus: PartnershipStatus) {
    try {
      await partnershipsApi.adminUpdatePartnership(p.id, { status: nextStatus });
      toast.success(t3("Estado da parceria actualizado!", "Partnership status updated!", "Statut mis à jour !"));
      await loadData();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t3("Falha ao actualizar estado.", "Status update failed.", "Échec."));
    }
  }

  async function handleTogglePublicFeed(p: InstitutionalPartnership) {
    try {
      await partnershipsApi.adminUpdatePartnership(p.id, { show_in_public_feed: !p.show_in_public_feed });
      await loadData();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : "Erro");
    }
  }

  function prefillEventFromPartner(p: InstitutionalPartnership) {
    setEvCountry(p.country || "AO");
    setEvAcronym(p.acronym || "");
    setEvInstName(p.institution_name);
    setEvPartnerId(p.id);
    setEvLocation(p.address || "");
    setEvPriority((p.priority_tier as PartnerPriorityTier) || "high");
    setCreateOpen(true);
  }

  if (loading) {
    return (
      <PageLoader
        message={t3(
          "A carregar Relações Institucionais & Gantt 2027...",
          "Loading Institutional Relations & Gantt...",
          "Chargement des Relations Institutionnelles & Gantt...",
        )}
      />
    );
  }

  return (
    <div className="space-y-5">
      {migrationRequired ? (
        <Card className="break-words [overflow-wrap:anywhere] border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
          <strong>{t3("Migração SQL pendente:", "SQL migration pending:", "Migration SQL requise :")}</strong>{" "}
          {t3(
            "Execute o ficheiro `069_admin_command_center_departments_agenda_finance_hr.sql` no SQL Editor do Supabase para persistir a Agenda Gantt, Delegações, Finanças Internas e RH.",
            "Run `069_admin_command_center_departments_agenda_finance_hr.sql` in Supabase SQL Editor.",
            "Exécutez `069_admin_command_center_departments_agenda_finance_hr.sql` dans Supabase SQL Editor.",
          )}
        </Card>
      ) : null}

      {/* Faixa de Alertas Proactivos de Próximos Eventos */}
      {alerts.length > 0 ? (
        <Card className="border-amber-200 bg-amber-50/70 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-amber-900">
              <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
              <span className="text-sm font-bold">
                {t3(
                  `Alertas de Próximos Encontros (${alerts.length})`,
                  `Upcoming Meeting Alerts (${alerts.length})`,
                  `Alertes Réunions Prochaines (${alerts.length})`,
                )}
              </span>
            </div>
            <span className="text-xs text-amber-800">
              {t3("Janela de alerta automático +7/21 dias", "Automated 7/21-day reminder window", "Fenêtre d'alerte automatique")}
            </span>
          </div>
          <div className="mt-3 grid gap-2 md:grid-cols-2 lg:grid-cols-3">
            {alerts.slice(0, 6).map((al) => (
              <div
                key={al.id}
                className="flex flex-col justify-between gap-2 rounded-xl border border-amber-200 bg-white p-3 text-xs shadow-sm"
              >
                <div>
                  <div className="flex items-center justify-between gap-1">
                    <span className="font-bold text-[#0B2265]">
                      {al.institution_acronym || al.institution_name} · {al.country}
                    </span>
                    <Badge
                      className={
                        al.urgency === "urgent_48h" || al.urgency === "overdue_unconfirmed"
                          ? "bg-rose-100 text-rose-800"
                          : "bg-amber-100 text-amber-800"
                      }
                    >
                      {al.days_until !== undefined
                        ? al.days_until < 0
                          ? t3(`${Math.abs(al.days_until)}d atraso`, `${Math.abs(al.days_until)}d overdue`, `${Math.abs(al.days_until)}j retard`)
                          : t3(`Em ${al.days_until}d`, `In ${al.days_until}d`, `Dans ${al.days_until}j`)
                        : al.start_date}
                    </Badge>
                  </div>
                  <p className="mt-1 font-medium text-slate-800">{al.title}</p>
                  <p className="mt-0.5 text-[11px] text-slate-500">
                    {al.start_date} {al.location_or_link ? `· ${al.location_or_link}` : ""}
                  </p>
                </div>
                {canEdit ? (
                  <div className="flex gap-1.5 pt-1">
                    {al.confirmation_status !== "confirmed" ? (
                      <Button size="sm" className="h-7 px-2 text-[11px]" onClick={() => openConfirmModal(al, "confirm")}>
                        <CalendarCheck2 className="mr-1 h-3 w-3" />
                        {t3("Confirmar", "Confirm", "Confirmer")}
                      </Button>
                    ) : null}
                    {al.confirmation_status !== "unconfirmed" ? (
                      <Button
                        size="sm"
                        variant="outline"
                        className="h-7 px-2 text-[11px]"
                        onClick={() => openConfirmModal(al, "unconfirm")}
                      >
                        <CalendarX2 className="mr-1 h-3 w-3" />
                        {t3("Desconfirmar", "Unconfirm", "Déconfirmer")}
                      </Button>
                    ) : null}
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        </Card>
      ) : null}

      {/* Barra de Controlo & Importação Excel */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setView("gantt")}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition",
                view === "gantt" ? "bg-[#047857] text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200",
              )}
            >
              <BarChart2 className="h-3.5 w-3.5" />
              {t3("Gráfico Gantt", "Gantt Chart", "Diagramme Gantt")}
            </button>
            <button
              type="button"
              onClick={() => setView("calendar_list")}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition",
                view === "calendar_list" ? "bg-[#047857] text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200",
              )}
            >
              <List className="h-3.5 w-3.5" />
              {t3("Agenda & Encontros", "Schedule & Meetings", "Agenda & Réunions")} ({filteredEvents.length})
            </button>
            <button
              type="button"
              onClick={() => setView("institutions")}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition",
                view === "institutions" ? "bg-[#047857] text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200",
              )}
            >
              <Building2 className="h-3.5 w-3.5" />
              {t3("Instituições Parceiras", "Partner Institutions", "Institutions Partenaires")} ({sortedPartnerships.length})
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t3("Filtrar OCPCA, OEA, AIPEX...", "Filter institution...", "Filtrer...")}
              className="h-8 w-48 text-xs"
            />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="h-8 rounded-lg border border-slate-200 bg-white px-2 text-xs text-slate-700"
            >
              <option value="all">{t3("Todos estados", "All statuses", "Tous statuts")}</option>
              {(Object.keys(CONFIRM_META) as AgendaConfirmationStatus[]).map((st) => (
                <option key={st} value={st}>
                  {t3(CONFIRM_META[st].pt, CONFIRM_META[st].en, CONFIRM_META[st].fr)}
                </option>
              ))}
            </select>

            <Button
              size="sm"
              variant="outline"
              onClick={() => void commandCenterApi.downloadAgendaTemplate(countryScope === "ALL" ? "AO" : countryScope)}
            >
              <Download className="mr-1 h-3.5 w-3.5" />
              {t3("Modelo .xlsx", ".xlsx Template", "Modèle .xlsx")}
            </Button>

            {canEdit ? (
              <>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".xlsx,.xlsm"
                  className="hidden"
                  onChange={(e) => void handleImportExcel(e)}
                />
                <Button
                  size="sm"
                  variant="outline"
                  loading={importingXlsx}
                  onClick={() => fileInputRef.current?.click()}
                >
                  <Upload className="mr-1 h-3.5 w-3.5" />
                  {t3("Carregar Excel", "Upload Excel", "Importer Excel")}
                </Button>
                <Button size="sm" variant="outline" loading={seeding2027} onClick={() => void handleSeed2027()}>
                  <SlidersHorizontal className="mr-1 h-3.5 w-3.5 text-amber-600" />
                  {t3("Sincronizar 25 Alvos + Plano 90d", "Sync 25 Targets + 90d Plan", "Sync 25 Cibles + Plan 90j")}
                </Button>
                <Button size="sm" onClick={() => setCreateOpen(true)}>
                  <Plus className="mr-1 h-3.5 w-3.5" />
                  {t3("Novo Encontro", "New Meeting", "Nouvelle Réunion")}
                </Button>
              </>
            ) : null}
            <Button size="sm" variant="outline" onClick={() => void loadData()} title={t3("Actualizar", "Refresh", "Actualiser")}>
              <RefreshCw className="h-3.5 w-3.5" />
            </Button>
          </div>
        </div>
      </Card>

      {/* VISTA 1: GRÁFICO GANTT INTERACTIVO */}
      {view === "gantt" ? (
        <Card className="overflow-x-auto p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                {t3(
                  "Cronograma Gantt de Relações Institucionais & Encontros",
                  "Institutional Relations & Meetings Gantt Chart",
                  "Diagramme Gantt des Relations Institutionnelles",
                )}
              </h3>
              <p className="text-xs text-slate-500">
                {t3(
                  "Clique em Confirmar ou Desconfirmar em qualquer marco para actualizar o estado em tempo real.",
                  "Click Confirm or Unconfirm on any milestone to update live meeting status.",
                  "Cliquez sur Confirmer ou Déconfirmer sur chaque jalon.",
                )}
              </p>
            </div>
            <div className="flex flex-wrap gap-2 text-[11px]">
              {(["confirmed", "awaiting_confirmation", "planned", "unconfirmed"] as AgendaConfirmationStatus[]).map((st) => (
                <span key={st} className="inline-flex items-center gap-1">
                  <span className={cn("h-2.5 w-2.5 rounded-sm", CONFIRM_META[st].barClass)} />
                  {t3(CONFIRM_META[st].pt, CONFIRM_META[st].en, CONFIRM_META[st].fr)}
                </span>
              ))}
            </div>
          </div>

          {filteredEvents.length === 0 ? (
            <div className="py-10 text-center text-sm text-slate-500">
              {t3(
                "Sem actividades registadas neste país. Clique em 'Sincronizar Lista 2027' ou '+ Novo Encontro' ou carregue um Excel.",
                "No activities found for this country. Click 'Sync 2027 List', '+ New Meeting', or upload Excel.",
                "Aucune activité pour ce pays. Cliquez sur Sync Liste 2027 ou importez un fichier Excel.",
              )}
            </div>
          ) : (
            <div className="min-w-[820px] space-y-2">
              {/* Cabeçalho dos Meses */}
              <div className="grid grid-cols-[270px_1fr_165px] items-center gap-3 border-b border-slate-200 pb-2 text-[11px] font-bold uppercase tracking-wide text-slate-500">
                <div>{t3("Instituição / Actividade", "Institution / Milestone", "Institution / Jalon")}</div>
                <div
                  className="grid gap-1 text-center"
                  style={{ gridTemplateColumns: `repeat(${ganttWindow.months.length}, minmax(0, 1fr))` }}
                >
                  {ganttWindow.months.map((m) => (
                    <div key={m.key} className="rounded bg-slate-100 py-1 text-[10px] text-slate-700">
                      {m.label}
                    </div>
                  ))}
                </div>
                <div className="text-right">{t3("Confirmação", "Confirmation", "Confirmation")}</div>
              </div>

              {/* Linhas do Gantt */}
              {filteredEvents.map((ev) => {
                const sMs = new Date(`${ev.start_date.slice(0, 10)}T00:00:00Z`).getTime();
                const eMs = Math.max(sMs + 86_400_000, new Date(`${ev.end_date.slice(0, 10)}T23:59:59Z`).getTime());
                const leftPct = Math.max(
                  0,
                  Math.min(96, ((sMs - ganttWindow.startMs) / ganttWindow.totalMs) * 100),
                );
                const rawWidthPct = ((eMs - sMs) / ganttWindow.totalMs) * 100;
                const widthPct = Math.max(4, Math.min(100 - leftPct, rawWidthPct));
                const meta = CONFIRM_META[ev.confirmation_status] ?? CONFIRM_META.planned;

                return (
                  <div
                    key={ev.id}
                    className="grid grid-cols-[270px_1fr_165px] items-center gap-3 rounded-xl border border-slate-100 bg-slate-50/50 px-2.5 py-2 hover:bg-slate-50"
                  >
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1">
                        <Badge className="bg-[#0B2265]/10 text-[#0B2265]">
                          {ev.institution_acronym || ev.country}
                        </Badge>
                        {ev.is_opening_priority ? (
                          <Badge className="bg-amber-100 text-amber-800">
                            <Star className="mr-0.5 h-2.5 w-2.5" />
                            Top 3
                          </Badge>
                        ) : null}
                      </div>
                      <p className="mt-1 truncate text-xs font-semibold text-slate-900" title={ev.title}>
                        {ev.title}
                      </p>
                      <p className="truncate text-[11px] text-slate-500">
                        {ev.period_label || `${ev.start_date} → ${ev.end_date}`}
                      </p>
                    </div>

                    <div className="relative h-8 rounded-lg border border-slate-200/80 bg-white">
                      <div
                        className={cn(
                          "absolute top-1.5 flex h-5 items-center overflow-hidden rounded-md px-2 text-[10px] font-bold text-white shadow-sm transition-[opacity,transform,background-color,border-color]",
                          meta.barClass,
                        )}
                        style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                        title={`${ev.institution_name}: ${ev.start_date} → ${ev.end_date} (${t3(meta.pt, meta.en, meta.fr)})`}
                      >
                        <span className="truncate">{ev.institution_acronym || ev.title}</span>
                      </div>
                    </div>

                    <div className="flex flex-col items-end gap-1">
                      <Badge className={cn("border text-[10px]", meta.badgeClass)}>
                        {t3(meta.pt, meta.en, meta.fr)}
                      </Badge>
                      {canEdit ? (
                        <div className="flex gap-1">
                          <button
                            type="button"
                            onClick={() => openConfirmModal(ev, "confirm")}
                            className="rounded border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-700 hover:bg-emerald-100"
                            title={t3("Confirmar encontro", "Confirm meeting", "Confirmer")}
                          >
                            {t3("Confirmar", "Confirm", "Confirmer")}
                          </button>
                          <button
                            type="button"
                            onClick={() => openConfirmModal(ev, "unconfirm")}
                            className="rounded border border-rose-200 bg-rose-50 px-1.5 py-0.5 text-[10px] font-semibold text-rose-700 hover:bg-rose-100"
                            title={t3("Desconfirmar encontro", "Unconfirm meeting", "Déconfirmer")}
                          >
                            {t3("Desconf.", "Unconf.", "Déconf.")}
                          </button>
                        </div>
                      ) : null}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </Card>
      ) : null}

      {/* VISTA 2: LISTA DE CALENDÁRIO & ENCONTROS */}
      {view === "calendar_list" ? (
        filteredEvents.length === 0 ? (
          <Card className="p-8 text-center text-sm text-slate-500">
            <Calendar className="mx-auto mb-2 h-8 w-8 text-slate-300" />
            {t3(
              "Nenhum encontro ou actividade encontrada nesta agenda. Use 'Sincronizar Lista 2027', carregue um ficheiro Excel ou crie um novo encontro.",
              "No meetings or activities found in this schedule. Click 'Sync 2027 List', import an Excel file, or create a new meeting.",
              "Aucune réunion trouvée dans cet agenda. Cliquez sur 'Sync Liste 2027', importez un Excel ou créez une réunion.",
            )}
          </Card>
        ) : (
        <div className="space-y-3">
          {filteredEvents.map((ev) => {
            const meta = CONFIRM_META[ev.confirmation_status] ?? CONFIRM_META.planned;
            return (
              <Card key={ev.id} className="p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge className="bg-[#047857] text-white">{ev.country}</Badge>
                      {ev.institution_acronym ? <Badge>{ev.institution_acronym}</Badge> : null}
                      <Badge className={cn("border", meta.badgeClass)}>
                        {t3(meta.pt, meta.en, meta.fr)}
                      </Badge>
                      {ev.is_opening_priority ? (
                        <Badge className="bg-amber-100 text-amber-800">Top 3 Abertura 2027</Badge>
                      ) : null}
                    </div>
                    <h4 className="text-sm font-bold text-slate-900">{ev.title}</h4>
                    <p className="text-xs font-medium text-slate-700">{ev.institution_name}</p>
                    {ev.objective ? <p className="text-xs text-slate-500">{ev.objective}</p> : null}
                    <div className="flex flex-wrap items-center gap-3 pt-1 text-[11px] text-slate-500">
                      <span className="inline-flex items-center gap-1">
                        <Calendar className="h-3.5 w-3.5" />
                        {ev.start_date} → {ev.end_date}
                      </span>
                      {ev.location_or_link ? (
                        <span className="inline-flex items-center gap-1">
                          <MapPin className="h-3.5 w-3.5" />
                          {ev.location_or_link}
                        </span>
                      ) : null}
                      {ev.confirmed_by_name ? (
                        <span className="inline-flex items-center gap-1 text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          {ev.confirmed_by_name}
                        </span>
                      ) : null}
                    </div>
                  </div>
                  {canEdit ? (
                    <div className="flex flex-wrap gap-2">
                      <Button size="sm" onClick={() => openConfirmModal(ev, "confirm")}>
                        <CalendarCheck2 className="mr-1 h-3.5 w-3.5" />
                        {t3("Confirmar", "Confirm", "Confirmer")}
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => openConfirmModal(ev, "unconfirm")}>
                        <CalendarX2 className="mr-1 h-3.5 w-3.5" />
                        {t3("Desconfirmar", "Unconfirm", "Déconfirmer")}
                      </Button>
                      {canDelete ? (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={async () => {
                            await commandCenterApi.deleteEvent(ev.id);
                            toast.success(t3("Evento removido.", "Event removed.", "Événement supprimé."));
                            await loadData();
                          }}
                        >
                          <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                        </Button>
                      ) : null}
                    </div>
                  ) : null}
                </div>
              </Card>
            );
          })}
        </div>
        )
      ) : null}

      {/* VISTA 3: PIPELINE ESTRATÉGICO DE INSTITUIÇÕES PARCEIRAS */}
      {view === "institutions" ? (
        sortedPartnerships.length === 0 ? (
          <Card className="p-8 text-center text-sm text-slate-500">
            <Building2 className="mx-auto mb-2 h-8 w-8 text-slate-300" />
            {t3(
              "Nenhuma instituição parceira encontrada para este país/filtro. Use 'Sincronizar Lista 2027' para carregar OCPCA, OEA, CCIA, AIPEX e parceiros prioritários.",
              "No partner institutions found for this country/filter. Click 'Sync 2027 List' to populate priority partners.",
              "Aucune institution partenaire trouvée pour ce filtre. Cliquez sur 'Sync Liste 2027' pour charger les partenaires.",
            )}
          </Card>
        ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {sortedPartnerships.map((p) => {
            const pTier = (p.priority_tier as PartnerPriorityTier) || "high";
            const pMeta = PRIORITY_META[pTier] ?? PRIORITY_META.high;
            return (
              <Card key={p.id} className="flex flex-col justify-between gap-3 p-4">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge className="bg-[#047857] text-white">{p.country}</Badge>
                      {p.acronym ? <Badge className="font-bold">{p.acronym}</Badge> : null}
                      <Badge className={pMeta.cls}>{t3(pMeta.pt, pMeta.en, pMeta.fr)}</Badge>
                    </div>
                    <select
                      disabled={!canEdit}
                      value={p.status}
                      onChange={(e) => void handlePartnerStatusChange(p, e.target.value as PartnershipStatus)}
                      className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs font-semibold text-slate-700"
                    >
                      {PARTNER_STATUS_OPTIONS.map((opt) => (
                        <option key={opt.id} value={opt.id}>
                          {t3(opt.pt, opt.en, opt.fr)}
                        </option>
                      ))}
                    </select>
                  </div>
                  <h4 className="text-sm font-bold text-slate-900">{p.institution_name}</h4>
                  {p.ecosystem_role || p.program_focus ? (
                    <p className="text-xs font-medium text-teal-700">
                      {p.ecosystem_role ? `${p.ecosystem_role} · ` : ""}
                      {p.program_focus}
                    </p>
                  ) : null}
                  {p.strategic_benefit ? <p className="text-xs text-slate-600">{p.strategic_benefit}</p> : null}
                  <div className="space-y-0.5 pt-1 text-[11px] text-slate-500">
                    <div className="flex flex-wrap items-center gap-3">
                      <a href={`mailto:${p.contact_email}`} className="inline-flex items-center gap-1 text-blue-700 hover:underline">
                        <Mail className="h-3 w-3" />
                        {p.contact_email}
                      </a>
                      {p.contact_phone ? (
                        <span className="inline-flex items-center gap-1">
                          <Phone className="h-3 w-3" />
                          {p.contact_phone}
                        </span>
                      ) : null}
                      {p.website_url ? (
                        <a
                          href={p.website_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-teal-700 hover:underline"
                        >
                          <Globe2 className="h-3 w-3" />
                          Site <ExternalLink className="h-2.5 w-2.5" />
                        </a>
                      ) : null}
                    </div>
                    {p.address ? (
                      <p className="inline-flex items-center gap-1">
                        <MapPin className="h-3 w-3 shrink-0" />
                        {p.address}
                      </p>
                    ) : null}
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5">
                  <div className="flex flex-wrap gap-1.5">
                    <Button size="sm" variant="outline" onClick={() => setAttTarget(p)}>
                      <Paperclip className="mr-1 h-3.5 w-3.5" />
                      {t3("Anexos", "Attachments", "Pièces")} ({p.attachments_count ?? 0})
                    </Button>
                    {canEdit ? (
                      <Button size="sm" variant="outline" onClick={() => prefillEventFromPartner(p)}>
                        <Calendar className="mr-1 h-3.5 w-3.5" />
                        {t3("Agendar", "Schedule", "Planifier")}
                      </Button>
                    ) : null}
                  </div>
                  {canEdit ? (
                    <button
                      type="button"
                      onClick={() => void handleTogglePublicFeed(p)}
                      className={cn(
                        "rounded-md px-2 py-1 text-[11px] font-semibold",
                        p.show_in_public_feed ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-600",
                      )}
                    >
                      {p.show_in_public_feed
                        ? t3("Visível no Feed", "Public Feed On", "Feed Public Actif")
                        : t3("Privado", "Internal Only", "Interne")}
                    </button>
                  ) : null}
                </div>
              </Card>
            );
          })}
        </div>
        )
      ) : null}

      {/* Modal Confirmar / Desconfirmar Encontro */}
      <Modal
        open={Boolean(confirmTarget)}
        onClose={() => setConfirmTarget(null)}
        title={
          confirmMode === "confirm"
            ? t3("Confirmar Encontro Institucional", "Confirm Institutional Meeting", "Confirmer la Réunion")
            : t3("Desconfirmar / Reagendar Encontro", "Unconfirm / Reschedule Meeting", "Déconfirmer la Réunion")
        }
      >
        <form onSubmit={(e) => void handleConfirmSubmit(e)} className="space-y-3">
          <p className="text-xs font-semibold text-slate-700">
            {confirmTarget?.institution_name} — {confirmTarget?.title}
          </p>
          {confirmMode === "confirm" ? (
            <>
              <Input
                label={t3("Data & Hora da Reunião", "Meeting Date & Time", "Date & Heure")}
                type="datetime-local"
                value={confirmDateTime}
                onChange={(e) => setConfirmDateTime(e.target.value)}
              />
              <Input
                label={t3("Local / Link Vídeo", "Location / Video Link", "Lieu / Lien")}
                value={confirmLocation}
                onChange={(e) => setConfirmLocation(e.target.value)}
                placeholder="Ex.: Edifício Goya, Maculusso / Teams"
              />
            </>
          ) : null}
          <Textarea
            label={t3("Nota / Observação de Confirmação", "Confirmation / Reschedule Note", "Note")}
            value={confirmNote}
            onChange={(e) => setConfirmNote(e.target.value)}
            rows={3}
            placeholder={
              confirmMode === "confirm"
                ? t3("Protocolo pronto, interlocutor confirmado.", "Interlocutor confirmed.", "Interlocuteur confirmé.")
                : t3("Indique o motivo da desconfirmação ou nova data sugerida.", "Reason for rescheduling.", "Motif du report.")
            }
          />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setConfirmTarget(null)}>
              {t3("Cancelar", "Cancel", "Annuler")}
            </Button>
            <Button type="submit" loading={savingConfirm}>
              {confirmMode === "confirm"
                ? t3("Confirmar Encontro", "Confirm", "Confirmer")
                : t3("Desconfirmar", "Unconfirm", "Déconfirmer")}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Modal Criar Novo Encontro */}
      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title={t3("Novo Marco / Encontro Institucional", "New Meeting / Milestone", "Nouveau Jalon Institutionnel")}
      >
        <form onSubmit={(e) => void handleCreateEvent(e)} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <Input
              label={t3("País (ISO)", "Country (ISO)", "Pays (ISO)")}
              value={evCountry}
              onChange={(e) => setEvCountry(e.target.value.toUpperCase())}
              required
            />
            <Input
              label={t3("Sigla", "Acronym", "Sigle")}
              value={evAcronym}
              onChange={(e) => setEvAcronym(e.target.value.toUpperCase())}
              placeholder="OCPCA, OEA, NIPDB..."
            />
          </div>
          <Input
            label={t3("Instituição", "Institution", "Institution")}
            value={evInstName}
            onChange={(e) => setEvInstName(e.target.value)}
            required
          />
          <Input
            label={t3("Título do Encontro / Actividade", "Meeting / Activity Title", "Titre")}
            value={evTitle}
            onChange={(e) => setEvTitle(e.target.value)}
            required
          />
          <Textarea
            label={t3("Objectivo Estratégico", "Strategic Objective", "Objectif")}
            value={evObjective}
            onChange={(e) => setEvObjective(e.target.value)}
            rows={2}
          />
          <div className="grid grid-cols-2 gap-3">
            <Input
              label={t3("Data Início", "Start Date", "Date début")}
              type="date"
              value={evStart}
              onChange={(e) => setEvStart(e.target.value)}
              required
            />
            <Input
              label={t3("Data Fim", "End Date", "Date fin")}
              type="date"
              value={evEnd}
              onChange={(e) => setEvEnd(e.target.value)}
              required
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                {t3("Prioridade", "Priority", "Priorité")}
              </label>
              <select
                value={evPriority}
                onChange={(e) => setEvPriority(e.target.value as PartnerPriorityTier)}
                className="h-9 w-full rounded-lg border border-slate-200 bg-white px-2 text-xs"
              >
                {(Object.keys(PRIORITY_META) as PartnerPriorityTier[]).map((k) => (
                  <option key={k} value={k}>
                    {t3(PRIORITY_META[k].pt, PRIORITY_META[k].en, PRIORITY_META[k].fr)}
                  </option>
                ))}
              </select>
            </div>
            <Input
              label={t3("Alertar antes (dias)", "Alert Lead (days)", "Alerte (jours)")}
              type="number"
              min={0}
              max={30}
              value={evAlertDays}
              onChange={(e) => setEvAlertDays(e.target.value)}
            />
          </div>
          <Input
            label={t3("Local / Morada / Link", "Location / Link", "Lieu / Lien")}
            value={evLocation}
            onChange={(e) => setEvLocation(e.target.value)}
          />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setCreateOpen(false)}>
              {t3("Cancelar", "Cancel", "Annuler")}
            </Button>
            <Button type="submit" loading={savingCreate}>
              <FileSpreadsheet className="mr-1 h-3.5 w-3.5" />
              {t3("Guardar na Agenda", "Save to Schedule", "Enregistrer")}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Modal Anexos de Instituição */}
      <PartnershipAttachmentsModal
        open={Boolean(attTarget)}
        onClose={() => setAttTarget(null)}
        mode="admin"
        entityLabel={attTarget?.institution_name || ""}
        partnershipId={attTarget?.id}
        onChanged={loadData}
      />
    </div>
  );
}
