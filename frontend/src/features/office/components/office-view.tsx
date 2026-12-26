"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowUpRight, Pencil, Plus, RefreshCw, Search, Share2, SlidersHorizontal, Trash2 } from "lucide-react";
import { Briefcase, Buildings, CheckCircle, UserPlus, UsersThree } from "@phosphor-icons/react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { GlassIcon } from "@/components/ui/glass-icon";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { useInView } from "@/hooks/use-in-view";
import { ClientCompanyFormModal } from "@/features/office/components/office-client-modal";
import { SadcBenchmarksStrip } from "@/features/markets/components/sadc-benchmarks-strip";
import {
  OfficeAssignWizard,
  type ProjectAssignmentPayload,
} from "@/features/office/components/office-assign-wizard";
import { ApiError } from "@/lib/api/http-client";
import { officeApi, type OfficeClientPayload } from "@/lib/api/office-api";
import type {
  OfficeClientCompany,
  OfficeDashboard,
  OfficeMember,
  OfficeProjectRow,
} from "@/lib/types/office";
import { cn } from "@/lib/utils/cn";
import { formatNumber } from "@/lib/utils/format";

type Tab = "clients" | "projects" | "team";

function initials(name: string) {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() ?? "")
    .join("");
}

const PROMOTER_BADGE: Record<string, { pt: string; en: string; fr: string }> = {
  private_corporate: { pt: "Privada", en: "Private", fr: "Privée" },
  government_public: { pt: "Pública", en: "Public", fr: "Publique" },
  ppp_concession: { pt: "PPP / SPV", en: "PPP / SPV", fr: "PPP / SPV" },
  university_academic: { pt: "Ensino / I&D", en: "Academic", fr: "Académique" },
  ngo_dfi: { pt: "ONG / DFI", en: "NGO / DFI", fr: "ONG / IFD" },
};

export function OfficeView({
  ownerId,
  initialTab,
}: {
  ownerId?: string;
  initialTab?: Tab;
}) {
  const { user } = useAuth();
  const { t, locale, intlLocale } = useI18n();
  const { ref: shellRef, inView } = useInView(0.06);
  const defaultJobTitle = tri(locale, "Colaborador", "Team Member", "Collaborateur");

  const [dashboard, setDashboard] = useState<OfficeDashboard | null>(null);
  const [members, setMembers] = useState<OfficeMember[]>([]);
  const [clients, setClients] = useState<OfficeClientCompany[]>([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<Tab>(initialTab ?? "clients");

  const [clientQuery, setClientQuery] = useState("");
  const [clientModalOpen, setClientModalOpen] = useState(false);
  const [editingClient, setEditingClient] = useState<OfficeClientCompany | null>(null);
  const [clientSubmitting, setClientSubmitting] = useState(false);
  const [syncingClients, setSyncingClients] = useState(false);

  const [projectQuery, setProjectQuery] = useState("");
  const [projectClientFilter, setProjectClientFilter] = useState<string>("all");

  const [memberModal, setMemberModal] = useState(false);
  const [editMember, setEditMember] = useState<OfficeMember | null>(null);
  const [assignModal, setAssignModal] = useState<OfficeMember | null>(null);
  const [assignInitialProjects, setAssignInitialProjects] = useState<string[] | undefined>();
  const [assignSubmitting, setAssignSubmitting] = useState(false);
  const [form, setForm] = useState({
    email: "",
    full_name: "",
    job_title: defaultJobTitle,
    notes: "",
  });

  const canManage = user?.role === "admin" || user?.role === "financial";

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [dash, mem, cli] = await Promise.all([
        officeApi.dashboard(ownerId),
        officeApi.members(ownerId),
        officeApi.listClients(ownerId),
      ]);
      setDashboard(dash);
      setMembers(mem.items);
      setClients(cli.items);
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : t("common.error"));
    } finally {
      setLoading(false);
    }
  }, [ownerId, t]);

  useEffect(() => {
    void load();
  }, [load]);

  const catalog = useMemo(() => dashboard?.capability_catalog ?? [], [dashboard]);

  const filteredClients = useMemo(() => {
    const q = clientQuery.trim().toLowerCase();
    if (!q) return clients;
    return clients.filter(
      (c) =>
        c.company_name.toLowerCase().includes(q) ||
        (c.company_tax_id ?? "").toLowerCase().includes(q) ||
        (c.company_province ?? "").toLowerCase().includes(q) ||
        (c.rep_full_name ?? "").toLowerCase().includes(q) ||
        (c.sector ?? "").toLowerCase().includes(q),
    );
  }, [clients, clientQuery]);

  const filteredProjects = useMemo(() => {
    if (!dashboard) return [];
    let rows = dashboard.projects;
    if (projectClientFilter === "unlinked") {
      rows = rows.filter((p) => !p.client_company_id);
    } else if (projectClientFilter !== "all") {
      const targetClient = clients.find((c) => c.id === projectClientFilter);
      rows = rows.filter(
        (p) =>
          p.client_company_id === projectClientFilter ||
          (targetClient &&
            !p.client_company_id &&
            p.company_name.trim().toLowerCase() ===
              targetClient.company_name.trim().toLowerCase()),
      );
    }
    const q = projectQuery.trim().toLowerCase();
    if (!q) return rows;
    return rows.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        p.company_name.toLowerCase().includes(q) ||
        (p.client_company_name ?? "").toLowerCase().includes(q) ||
        p.status.toLowerCase().includes(q),
    );
  }, [clients, dashboard, projectClientFilter, projectQuery]);

  function openAssign(member: OfficeMember, initialProjects?: string[]) {
    setAssignInitialProjects(initialProjects ?? member.project_ids);
    setAssignModal(member);
  }

  async function saveClientCompany(payload: OfficeClientPayload) {
    setClientSubmitting(true);
    try {
      if (editingClient) {
        await officeApi.updateClient(editingClient.id, payload);
        toast.success(t("office.clientUpdated"));
      } else {
        await officeApi.createClient(payload, ownerId);
        toast.success(t("office.clientCreated"));
      }
      setClientModalOpen(false);
      setEditingClient(null);
      await load();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : t("common.error"));
    } finally {
      setClientSubmitting(false);
    }
  }

  async function archiveClientCompany(client: OfficeClientCompany) {
    try {
      await officeApi.archiveClient(client.id);
      toast.success(t("office.clientArchived"));
      await load();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : t("common.error"));
    }
  }

  async function syncFromExistingProjects() {
    setSyncingClients(true);
    try {
      const res = await officeApi.syncClientsFromProjects(ownerId);
      toast.success(
        t("office.syncClientsDone", {
          created: res.created,
          linked: res.linked_projects,
        }),
      );
      await load();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : t("common.error"));
    } finally {
      setSyncingClients(false);
    }
  }

  async function createMember() {
    try {
      const created = await officeApi.createMember(form, ownerId);
      toast.success(t("office.memberCreated"));
      setMemberModal(false);
      setForm({ email: "", full_name: "", job_title: defaultJobTitle, notes: "" });
      await load();
      openAssign(created, []);
      toast.message(t("office.wizardAfterCreate"));
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : t("common.error"));
    }
  }

  async function saveMemberEdit() {
    if (!editMember) return;
    try {
      await officeApi.updateMember(editMember.id, {
        full_name: form.full_name,
        job_title: form.job_title,
        notes: form.notes || null,
      });
      toast.success(t("office.memberUpdated"));
      setEditMember(null);
      await load();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : t("common.error"));
    }
  }

  async function submitAssignments(assignments: ProjectAssignmentPayload[]) {
    if (!assignModal) return;
    setAssignSubmitting(true);
    try {
      await officeApi.assignProjects(assignModal.id, { assignments });
      toast.success(t("office.assignSuccess"));
      setAssignModal(null);
      await load();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : t("common.error"));
    } finally {
      setAssignSubmitting(false);
    }
  }

  async function archiveMember(member: OfficeMember) {
    try {
      await officeApi.archiveMember(member.id);
      toast.success(t("office.memberArchived"));
      await load();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : t("common.error"));
    }
  }

  if (loading && !dashboard) {
    return <PageLoader layout="section" message={t("common.loading")} />;
  }

  const stats = dashboard?.stats;
  const clientsCount = stats?.clients_count ?? clients.length;
  const unlinkedCompanies = stats?.unlinked_companies_count ?? 0;

  return (
    <div ref={shellRef} className={cn("office-shell space-y-4", inView && "office-shell--ready")}>
      {/* Torre de Controlo Header */}
      <header className="office-hero office-hero--compact office-rise" style={{ animationDelay: "40ms" }}>
        <div className="office-hero-inner">
          <div className="min-w-0">
            <p className="text-[10px] font-bold uppercase tracking-widest text-[#C6973F]">
              {tri(
                locale,
                "ESCRITÓRIO VIABILIZA+ · TORRE DE CONTROLO & CLIENTES",
                "VIABILIZA+ OFFICE · CONTROL TOWER & CLIENTS",
                "CABINET VIABILIZA+ · TOUR DE CONTRÔLE & CLIENTS",
              )}
            </p>
            <h1 className="font-display tracking-[-0.02em] text-lg font-bold tracking-tight text-white sm:text-xl">
              {t("office.title")}
              {dashboard?.owner?.full_name ? ` — ${dashboard.owner.full_name}` : ""}
            </h1>
            {stats ? (
              <p className="mt-0.5 text-xs text-white/75">
                {clientsCount} {tri(locale, "empresas promotoras", "promoter companies", "entreprises promotrices")} ·{" "}
                {t("office.statsBrief", {
                  projects: stats.projects_count,
                  members: stats.members_count,
                  shares: stats.shared_slots,
                })}
              </p>
            ) : null}
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-1.5 sm:gap-2">
            <Button
              variant="outline"
              size="sm"
              className="h-8 border-white/25 bg-white/10 px-2.5 text-white hover:bg-white/20 sm:px-3"
              onClick={() => void load()}
              aria-label={t("office.refresh")}
            >
              <RefreshCw className="h-4 w-4 sm:mr-1.5" />
              <span className="hidden sm:inline">{t("office.refresh")}</span>
            </Button>
            {canManage ? (
              <Button
                size="sm"
                className="h-8 border border-white/15 bg-white/10 px-3 text-white font-semibold backdrop-blur-md hover:bg-white/18"
                onClick={() => {
                  setEditingClient(null);
                  setClientModalOpen(true);
                }}
              >
                <Buildings weight="duotone" className="h-4 w-4 sm:mr-1.5" />
                <span>{t("office.addClient")}</span>
              </Button>
            ) : null}
            <Link
              href={
                projectClientFilter !== "all" && projectClientFilter !== "unlinked"
                  ? `/projects/new?client_id=${projectClientFilter}`
                  : "/projects/new"
              }
              className="inline-flex h-8 items-center gap-1.5 rounded-xl bg-white px-3 text-xs font-semibold text-[#111312] shadow-xs transition-colors duration-150 hover:bg-zinc-100"
            >
              <Plus className="h-4 w-4" />
              <span>{t("office.newProject")}</span>
            </Link>
          </div>
        </div>
      </header>

      {/* Torre de Controlo KPI Bento Strip — Editorial Bento Glass */}
      {stats ? (
        <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <button
            type="button"
            onClick={() => setTab("clients")}
            className="va-bento-card group p-4 text-left transition-[transform,border-color] duration-150 hover:-translate-y-0.5 hover:border-[#047857]/40"
          >
            <div className="flex items-start justify-between gap-2">
              <p className="text-[10px] font-semibold uppercase tracking-[0.09em] text-[#6B7570]">
                {tri(locale, "Empresas Promotoras", "Promoter Companies", "Entreprises Promotrices")}
              </p>
              <GlassIcon icon={Buildings} tone="slate" size="sm" />
            </div>
            <p className="mt-1.5 font-mono text-2xl font-bold tracking-[-0.02em] tabular-nums text-[#111312]">{clientsCount}</p>
            <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-black/[0.07]">
              <div className="h-full rounded-full bg-[#0F1312]" style={{ width: `${Math.min(100, Math.max(12, clientsCount * 8))}%` }} />
            </div>
            <p className="mt-1.5 text-[11px] text-[#525B56]">
              {tri(locale, "Clientes cadastrados no escritório", "Registered office clients", "Clients enregistrés au cabinet")}
            </p>
          </button>
          <button
            type="button"
            onClick={() => setTab("projects")}
            className="va-bento-card group p-4 text-left transition-[transform,border-color] duration-150 hover:-translate-y-0.5 hover:border-[#047857]/40"
          >
            <div className="flex items-start justify-between gap-2">
              <p className="text-[10px] font-semibold uppercase tracking-[0.09em] text-[#6B7570]">
                {tri(locale, "Projectos na Carteira", "Portfolio Studies", "Études en Portefeuille")}
              </p>
              <GlassIcon icon={Briefcase} tone="slate" size="sm" />
            </div>
            <p className="mt-1.5 font-mono text-2xl font-bold tracking-[-0.02em] tabular-nums text-[#111312]">
              {stats.projects_count}
            </p>
            <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-black/[0.07]">
              <div className="h-full rounded-full bg-[#047857]" style={{ width: `${Math.min(100, Math.max(12, stats.projects_count * 7))}%` }} />
            </div>
            <p className="mt-1.5 text-[11px] text-[#525B56]">
              {tri(locale, "Estudos geridos no escritório", "Managed under this office", "Études gérées par ce cabinet")}
            </p>
          </button>
          <button
            type="button"
            onClick={() => setTab("projects")}
            className="va-bento-card group p-4 text-left transition-[transform,border-color] duration-150 hover:-translate-y-0.5 hover:border-[#047857]/40"
          >
            <div className="flex items-start justify-between gap-2">
              <p className="text-[10px] font-semibold uppercase tracking-[0.09em] text-[#6B7570]">
                {tri(locale, "Activos / Analisados", "Active / Analyzed", "Actifs / Analysés")}
              </p>
              <GlassIcon icon={CheckCircle} tone="emerald" size="sm" />
            </div>
            <p className="mt-1.5 font-mono text-2xl font-bold tracking-[-0.02em] tabular-nums text-[#047857]">
              {stats.active_projects_count ?? 0}
            </p>
            <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-black/[0.07]">
              <div className="h-full rounded-full bg-[#047857]" style={{ width: `${Math.min(100, Math.max(10, Math.round(((stats.active_projects_count ?? 0) / Math.max(1, stats.projects_count)) * 100)))}%` }} />
            </div>
            <p className="mt-1.5 text-[11px] text-[#525B56]">
              {tri(locale, "Em análise ou aprovação bancária", "Ready or in bank review", "En analyse ou validation bancaire")}
            </p>
          </button>
          <button
            type="button"
            onClick={() => setTab("team")}
            className="va-bento-card group p-4 text-left transition-[transform,border-color] duration-150 hover:-translate-y-0.5 hover:border-[#047857]/40"
          >
            <div className="flex items-start justify-between gap-2">
              <p className="text-[10px] font-semibold uppercase tracking-[0.09em] text-[#6B7570]">
                {tri(locale, "Equipa & Partilhas", "Team & Shares", "Équipe & Partages")}
              </p>
              <GlassIcon icon={UsersThree} tone="slate" size="sm" />
            </div>
            <p className="mt-2 font-mono text-2xl font-semibold tracking-[-0.02em] tabular-nums text-[#111312]">
              {stats.members_count} <span className="text-sm font-medium text-zinc-400">/ {stats.shared_slots}</span>
            </p>
            <p className="mt-1 text-[11px] text-zinc-500">
              {tri(locale, "Analistas e acessos activos", "Consultants & shared slots", "Analystes et accès actifs")}
            </p>
          </button>
        </section>
      ) : null}

      <SadcBenchmarksStrip />

      <div className="office-workspace">
        <nav
          className="office-rail office-rise"
          style={{ animationDelay: "100ms" }}
          aria-label={t("office.navLabel")}
        >
          <button
            type="button"
            className={cn("office-rail-link mb-1", tab === "clients" && "office-rail-link--active")}
            onClick={() => setTab("clients")}
          >
            <Buildings weight="duotone" className="h-[18px] w-[18px] shrink-0" />
            <span>{t("office.tabClients")}</span>
          </button>
          <button
            type="button"
            className={cn("office-rail-link mb-1", tab === "projects" && "office-rail-link--active")}
            onClick={() => setTab("projects")}
          >
            <Briefcase weight="duotone" className="h-[18px] w-[18px] shrink-0" />
            <span>{t("office.tabProjects")}</span>
          </button>
          <button
            type="button"
            className={cn("office-rail-link", tab === "team" && "office-rail-link--active")}
            onClick={() => setTab("team")}
          >
            <UsersThree weight="duotone" className="h-[18px] w-[18px] shrink-0" />
            <span>{t("office.tabTeam")}</span>
          </button>
          {canManage ? (
            <div className="mt-4 space-y-2 border-t border-[var(--border)] pt-3">
              <button
                type="button"
                onClick={() => {
                  setEditingClient(null);
                  setClientModalOpen(true);
                }}
                className="flex w-full items-center gap-2 rounded-xl border border-black/[0.08] bg-white/85 px-3 py-2 text-xs font-semibold text-zinc-800 backdrop-blur-sm transition-colors duration-150 hover:bg-zinc-50"
              >
                <Buildings weight="duotone" className="h-4 w-4 shrink-0 text-emerald-700" />
                <span>{t("office.addClient")}</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  setTab("team");
                  setForm({ email: "", full_name: "", job_title: defaultJobTitle, notes: "" });
                  setMemberModal(true);
                }}
                className="flex w-full items-center gap-2 rounded-xl bg-[#111715] px-3 py-2 text-xs font-semibold text-white transition-colors duration-150 hover:bg-zinc-800"
              >
                <UserPlus weight="duotone" className="h-4 w-4 shrink-0 text-[#6EE7B7]" />
                <span>{t("office.addProfessional")}</span>
              </button>
            </div>
          ) : null}
        </nav>

        <div className="office-panel office-rise min-w-0" style={{ animationDelay: "160ms" }}>
          {tab === "clients" ? (
            <>
              <div className="office-panel-head flex-wrap gap-3">
                <div>
                  <h2 className="font-display tracking-[-0.02em] text-base font-bold text-[var(--brand-navy)] dark:text-zinc-100">
                    {t("office.tabClients")}
                  </h2>
                  <p className="text-xs text-[var(--muted)]">{t("office.clientsHint")}</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <div className="office-search-wrap">
                    <Search />
                    <input
                      type="search"
                      className="office-search !w-64"
                      placeholder={t("office.searchClients")}
                      value={clientQuery}
                      onChange={(e) => setClientQuery(e.target.value)}
                    />
                  </div>
                  {canManage && unlinkedCompanies > 0 ? (
                    <Button
                      variant="outline"
                      size="sm"
                      loading={syncingClients}
                      onClick={() => void syncFromExistingProjects()}
                      className="gap-1.5 border-black/[0.08] bg-white/90 text-[#111312] hover:bg-white"
                    >
                      <SlidersHorizontal className="h-3.5 w-3.5" />
                      <span>
                        {t("office.syncClients")} ({unlinkedCompanies})
                      </span>
                    </Button>
                  ) : null}
                  {canManage ? (
                    <Button
                      size="sm"
                      onClick={() => {
                        setEditingClient(null);
                        setClientModalOpen(true);
                      }}
                    >
                      <Plus className="mr-1.5 h-3.5 w-3.5" />
                      {t("office.addClient")}
                    </Button>
                  ) : null}
                </div>
              </div>

              {filteredClients.length === 0 ? (
                <OfficeEmpty
                  icon={Buildings}
                  title={t("office.emptyClientsTitle")}
                  hint={t("office.emptyClientsHint")}
                  action={
                    canManage ? (
                      <div className="flex flex-wrap justify-center gap-2">
                        <Button
                          onClick={() => {
                            setEditingClient(null);
                            setClientModalOpen(true);
                          }}
                          className="gap-2"
                        >
                          <Plus className="h-4 w-4" />
                          {t("office.addClient")}
                        </Button>
                        {unlinkedCompanies > 0 ? (
                          <Button
                            variant="outline"
                            loading={syncingClients}
                            onClick={() => void syncFromExistingProjects()}
                            className="gap-2"
                          >
                            <SlidersHorizontal className="h-4 w-4" />
                            {t("office.syncClients")} ({unlinkedCompanies})
                          </Button>
                        ) : null}
                      </div>
                    ) : null
                  }
                />
              ) : (
                <div className="grid gap-4 md:grid-cols-2">
                  {filteredClients.map((client) => {
                    const ptMeta = PROMOTER_BADGE[client.promoter_type] ?? PROMOTER_BADGE.private_corporate!;
                    const promoterLbl = tri(locale, ptMeta.pt, ptMeta.en, ptMeta.fr);
                    return (
                      <article
                        key={client.id}
                        className="flex flex-col justify-between rounded-xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-4 shadow-sm transition hover:border-emerald-600 hover:shadow-md"
                      >
                        <div>
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="rounded bg-[#0B1F3A] px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white">
                                {promoterLbl}
                              </span>
                              {client.sector ? (
                                <span className="rounded bg-amber-50 px-2 py-0.5 text-[10px] font-semibold uppercase text-[#9A6F20]">
                                  {client.sector.replace(/_/g, " ")}
                                </span>
                              ) : null}
                              {client.company_tax_id ? (
                                <span className="rounded border border-zinc-200 bg-zinc-50 px-2 py-0.5 text-[10px] font-semibold tabular-nums text-zinc-600">
                                  NIF {client.company_tax_id}
                                </span>
                              ) : null}
                            </div>
                            {canManage ? (
                              <div className="flex items-center gap-1">
                                <button
                                  type="button"
                                  onClick={() => {
                                    setEditingClient(client);
                                    setClientModalOpen(true);
                                  }}
                                  className="rounded p-1 text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700"
                                  title={t("office.editClient")}
                                >
                                  <Pencil className="h-3.5 w-3.5" />
                                </button>
                                <button
                                  type="button"
                                  onClick={() => void archiveClientCompany(client)}
                                  className="rounded p-1 text-zinc-400 hover:bg-rose-50 hover:text-rose-600"
                                  title={t("office.archive")}
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                </button>
                              </div>
                            ) : null}
                          </div>

                          <h3 className="mt-2.5 text-sm font-bold text-[#0B1F3A]">
                            {client.company_name}
                          </h3>
                          <p className="mt-0.5 text-xs text-zinc-500">
                            {[client.company_municipality, client.company_province, client.country]
                              .filter(Boolean)
                              .join(" · ") || client.country}
                            {client.rep_full_name
                              ? ` · ${tri(locale, "Resp.:", "Rep.:", "Réf. :")} ${client.rep_full_name}`
                              : ""}
                          </p>

                          <div className="mt-3 grid grid-cols-2 gap-2 rounded-lg border border-zinc-100 bg-slate-50/80 p-2.5">
                            <div>
                              <p className="text-[10px] font-semibold uppercase text-zinc-500">
                                {tri(locale, "Estudos", "Studies", "Études")}
                              </p>
                              <p className="text-sm font-bold tabular-nums text-[#0B1F3A] dark:text-zinc-100">
                                {client.projects_count}
                              </p>
                            </div>
                            <div>
                              <p className="text-[10px] font-semibold uppercase text-zinc-500">
                                {tri(locale, "Investimento Total", "Total Investment", "Investissement Total")}
                              </p>
                              <p className="text-sm font-bold tabular-nums text-teal-800 dark:text-emerald-400">
                                {formatNumber(client.total_investment, undefined, intlLocale)}{" "}
                                {client.investment_currency}
                              </p>
                            </div>
                          </div>

                          {client.projects.length > 0 ? (
                            <div className="mt-2.5 flex flex-wrap gap-1.5">
                              {client.projects.slice(0, 3).map((proj) => (
                                <Link
                                  key={proj.id}
                                  href={`/projects/${proj.id}`}
                                  className="inline-flex items-center gap-1 rounded-md border border-zinc-200 bg-white px-2 py-0.5 text-[11px] font-medium text-zinc-700 hover:border-teal-500 hover:text-teal-800"
                                >
                                  <span className="max-w-[140px] truncate">{proj.name}</span>
                                  <ArrowUpRight className="h-3 w-3 shrink-0" />
                                </Link>
                              ))}
                            </div>
                          ) : null}
                        </div>

                        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-zinc-100 pt-3">
                          <button
                            type="button"
                            onClick={() => {
                              setProjectClientFilter(client.id);
                              setTab("projects");
                            }}
                            className="text-xs font-semibold text-teal-800 hover:underline"
                          >
                            {tri(
                              locale,
                              `Ver Projectos (${client.projects_count})`,
                              `View Projects (${client.projects_count})`,
                              `Voir les Projets (${client.projects_count})`,
                            )}
                          </button>
                          <Link
                            href={`/projects/new?client_id=${client.id}`}
                            className="inline-flex items-center gap-1 rounded-lg bg-[#0B1F3A] px-2.5 py-1.5 text-[11px] font-semibold text-white transition hover:bg-teal-800"
                          >
                            <Plus className="h-3 w-3 text-[#C6973F]" />
                            <span>
                              {tri(locale, "Novo Projecto desta Empresa", "New Project", "Nouveau Projet")}
                            </span>
                          </Link>
                        </div>
                      </article>
                    );
                  })}
                </div>
              )}
            </>
          ) : tab === "projects" ? (
            <>
              <div className="office-panel-head flex-wrap gap-3">
                <div>
                  <h2 className="font-display tracking-[-0.02em] text-base font-bold text-[var(--brand-navy)]">
                    {t("office.myProjects")}
                  </h2>
                  <p className="text-xs text-[var(--muted)]">{t("office.projectsHint")}</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={projectClientFilter}
                    onChange={(e) => setProjectClientFilter(e.target.value)}
                    className="h-9 rounded-lg border border-zinc-200 bg-white px-2.5 text-xs font-medium text-zinc-800"
                  >
                    <option value="all">
                      {tri(locale, "Todas as empresas promotoras", "All promoter companies", "Toutes les entreprises promotrices")}
                    </option>
                    {clients.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.company_name} ({c.projects_count})
                      </option>
                    ))}
                    <option value="unlinked">
                      {tri(locale, "Sem empresa cadastrada", "Unlinked projects", "Projets non liés")}
                    </option>
                  </select>
                  <div className="office-search-wrap">
                    <Search />
                    <input
                      type="search"
                      className="office-search !w-60"
                      placeholder={t("office.searchProjects")}
                      value={projectQuery}
                      onChange={(e) => setProjectQuery(e.target.value)}
                    />
                  </div>
                  <Link
                    href={
                      projectClientFilter !== "all" && projectClientFilter !== "unlinked"
                        ? `/projects/new?client_id=${projectClientFilter}`
                        : "/projects/new"
                    }
                    className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-[#0B1F3A] px-3 text-xs font-semibold text-white hover:bg-teal-800"
                  >
                    <Plus className="h-3.5 w-3.5 text-[#C6973F]" />
                    <span>{t("office.newProject")}</span>
                  </Link>
                </div>
              </div>
              {filteredProjects.length === 0 ? (
                <OfficeEmpty
                  icon={Briefcase}
                  title={t("office.emptyProjectsTitle")}
                  hint={t("office.emptyProjects")}
                  action={
                    <Link
                      href={
                        projectClientFilter !== "all" && projectClientFilter !== "unlinked"
                          ? `/projects/new?client_id=${projectClientFilter}`
                          : "/projects/new"
                      }
                    >
                      <Button className="gap-2">
                        <Plus className="h-4 w-4" />
                        {t("office.newProject")}
                      </Button>
                    </Link>
                  }
                />
              ) : (
                <div className="office-table-wrap">
                  <table className="office-table">
                    <thead>
                      <tr>
                        <th>{t("office.colProject")}</th>
                        <th>{t("office.colCompany")}</th>
                        <th>{tri(locale, "Sector / Investimento", "Sector / Investment", "Secteur / Investissement")}</th>
                        <th>{t("office.colStatus")}</th>
                        <th>{t("office.collaborators")}</th>
                        <th className="text-right">{t("office.colActions")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredProjects.map((p) => (
                        <ProjectRow
                          key={p.id}
                          project={p}
                          t={t}
                          intlLocale={intlLocale}
                          canManage={canManage}
                          onAssignTeam={() => setTab("team")}
                        />
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          ) : (
            <>
              <div className="office-panel-head">
                <div>
                  <h2 className="font-display tracking-[-0.02em] text-base font-bold text-[var(--brand-navy)]">
                    {t("office.teamTitle")}
                  </h2>
                  <p className="text-xs text-[var(--muted)]">{t("office.teamHint")}</p>
                </div>
                {canManage ? (
                  <Button
                    size="sm"
                    onClick={() => {
                      setForm({ email: "", full_name: "", job_title: defaultJobTitle, notes: "" });
                      setMemberModal(true);
                    }}
                  >
                    <UserPlus className="mr-1.5 h-3.5 w-3.5" />
                    {t("office.addProfessional")}
                  </Button>
                ) : null}
              </div>
              {members.length === 0 ? (
                <OfficeEmpty
                  icon={UsersThree}
                  title={t("office.emptyTeamTitle")}
                  hint={t("office.emptyTeam")}
                  action={
                    canManage ? (
                      <Button onClick={() => setMemberModal(true)} className="gap-2">
                        <Plus className="h-4 w-4" />
                        {t("office.addProfessional")}
                      </Button>
                    ) : null
                  }
                />
              ) : (
                <div className="office-table-wrap">
                  <table className="office-table">
                    <thead>
                      <tr>
                        <th>{t("office.colProfessional")}</th>
                        <th>{t("office.fieldRole")}</th>
                        <th>{t("office.projectsLinked")}</th>
                        <th>{t("office.colStatus")}</th>
                        <th className="text-right">{t("office.colActions")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {members.map((m) => (
                        <tr key={m.id}>
                          <td>
                            <div className="flex items-center gap-3">
                              <span className="office-avatar">{initials(m.full_name)}</span>
                              <div className="min-w-0">
                                <p className="font-semibold text-[var(--foreground)]">{m.full_name}</p>
                                <p className="truncate text-xs text-[var(--muted)]">{m.email}</p>
                              </div>
                            </div>
                          </td>
                          <td className="text-[var(--foreground)]">{m.job_title}</td>
                          <td>
                            <span className="font-semibold tabular-nums text-[var(--brand-teal)]">
                              {m.project_ids.length}
                            </span>
                          </td>
                          <td>
                            {m.user_id ? (
                              <span className="office-badge office-badge--active">{t("office.statusActive")}</span>
                            ) : (
                              <span className="office-badge office-badge--pending">{t("office.pendingAccount")}</span>
                            )}
                          </td>
                          <td>
                            <div className="flex flex-wrap justify-end gap-1.5">
                              <Button variant="outline" size="sm" onClick={() => openAssign(m)}>
                                <Share2 className="mr-1 h-3.5 w-3.5" />
                                {t("office.manageAccess")}
                              </Button>
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => {
                                  setEditMember(m);
                                  setForm({
                                    email: m.email,
                                    full_name: m.full_name,
                                    job_title: m.job_title,
                                    notes: m.notes ?? "",
                                  });
                                }}
                              >
                                <Pencil className="h-3.5 w-3.5" />
                              </Button>
                              <Button variant="outline" size="sm" onClick={() => void archiveMember(m)}>
                                {t("office.archive")}
                              </Button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      <ClientCompanyFormModal
        open={clientModalOpen}
        onClose={() => {
          setClientModalOpen(false);
          setEditingClient(null);
        }}
        editing={editingClient}
        onSubmit={saveClientCompany}
        submitting={clientSubmitting}
      />

      <MemberFormModal
        open={memberModal}
        onClose={() => setMemberModal(false)}
        title={t("office.addProfessional")}
        form={form}
        setForm={setForm}
        onSubmit={() => void createMember()}
        t={t}
        showEmail
      />

      <MemberFormModal
        open={editMember !== null}
        onClose={() => setEditMember(null)}
        title={t("office.editProfessional")}
        form={form}
        setForm={setForm}
        onSubmit={() => void saveMemberEdit()}
        t={t}
        showEmail={false}
        emailReadOnly={editMember?.email}
      />

      <OfficeAssignWizard
        open={assignModal !== null}
        member={assignModal}
        projects={dashboard?.projects ?? []}
        catalog={catalog}
        initialProjectIds={assignInitialProjects}
        onClose={() => setAssignModal(null)}
        onSubmit={submitAssignments}
        submitting={assignSubmitting}
      />
    </div>
  );
}

function ProjectRow({
  project: p,
  t,
  intlLocale,
  canManage,
  onAssignTeam,
}: {
  project: OfficeProjectRow;
  t: (key: string) => string;
  intlLocale: string;
  canManage: boolean;
  onAssignTeam: () => void;
}) {
  return (
    <tr>
      <td className="font-semibold text-[var(--foreground)]">{p.name}</td>
      <td className="text-[var(--muted)]">
        <div className="flex flex-col">
          <span>{p.client_company_name || p.company_name || "—"}</span>
          {p.company_tax_id ? (
            <span className="text-[10px] text-zinc-400">NIF {p.company_tax_id}</span>
          ) : null}
        </div>
      </td>
      <td>
        <div className="flex flex-col text-xs">
          <span className="text-zinc-700">{p.sector_label || p.sector || "—"}</span>
          {p.investment_amount ? (
            <span className="font-semibold tabular-nums text-[#0B1F3A]">
              {formatNumber(Number(p.investment_amount), undefined, intlLocale)} {p.currency || "AOA"}
            </span>
          ) : null}
        </div>
      </td>
      <td>
        <span className="office-badge office-badge--active">{p.status_label || p.status}</span>
      </td>
      <td className="tabular-nums">{p.shares_count}</td>
      <td className="text-right">
        <div className="inline-flex items-center justify-end gap-2">
          {canManage ? (
            <button
              type="button"
              onClick={onAssignTeam}
              className="rounded-md border border-zinc-200 bg-white px-2 py-1 text-xs font-semibold text-zinc-700 transition hover:bg-zinc-50"
            >
              {t("office.manageAccess")}
            </button>
          ) : null}
          <Link
            href={`/projects/${p.id}`}
            className="inline-flex items-center gap-1 text-sm font-semibold text-[var(--brand-teal)] hover:underline"
          >
            {t("office.openProject")}
            <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </td>
    </tr>
  );
}

function OfficeEmpty({
  icon: Icon,
  title,
  hint,
  action,
}: {
  icon: typeof UsersThree;
  title: string;
  hint: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="office-empty">
      <div className="office-empty-icon">
        <Icon className="h-6 w-6" />
      </div>
      <p className="font-semibold text-[var(--foreground)]">{title}</p>
      <p className="mx-auto mt-1 max-w-md text-sm text-[var(--muted)]">{hint}</p>
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}

function MemberFormModal({
  open,
  onClose,
  title,
  form,
  setForm,
  onSubmit,
  t,
  showEmail,
  emailReadOnly,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  form: { email: string; full_name: string; job_title: string; notes: string };
  setForm: React.Dispatch<
    React.SetStateAction<{ email: string; full_name: string; job_title: string; notes: string }>
  >;
  onSubmit: () => void;
  t: (key: string) => string;
  showEmail: boolean;
  emailReadOnly?: string;
}) {
  return (
    <Modal
      open={open}
      onClose={onClose}
      title={title}
      footer={
        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={onClose}>
            {t("common.cancel")}
          </Button>
          <Button onClick={onSubmit}>{t("common.confirm")}</Button>
        </div>
      }
    >
      <div className="space-y-3">
        <Input
          label={t("office.fieldName")}
          value={form.full_name}
          onChange={(e) => setForm({ ...form, full_name: e.target.value })}
        />
        {showEmail ? (
          <Input
            label={t("office.fieldEmail")}
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />
        ) : emailReadOnly ? (
          <Input label={t("office.fieldEmail")} value={emailReadOnly} readOnly disabled />
        ) : null}
        <Input
          label={t("office.fieldRole")}
          value={form.job_title}
          onChange={(e) => setForm({ ...form, job_title: e.target.value })}
        />
        <Input
          label={t("office.fieldNotes")}
          value={form.notes}
          onChange={(e) => setForm({ ...form, notes: e.target.value })}
        />
      </div>
    </Modal>
  );
}
