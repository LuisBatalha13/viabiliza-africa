"use client";

import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { toast } from "sonner";
import {
  AlertTriangle,
  Building2,
  Check,
  Globe2,
  KeyRound,
  Plus,
  RefreshCw,
  ShieldCheck,
  Trash2,
  UserCheck,
  Users,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { PageLoader } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { commandCenterApi } from "@/lib/api/command-center-api";
import { ApiError } from "@/lib/api/http-client";
import { usersApi } from "@/lib/api/users-api";
import type { AdminDepartmentId, AdminStaffAssignment, User } from "@/lib/types/auth";
import { cn } from "@/lib/utils/cn";

const DEPARTMENTS: Array<{
  id: AdminDepartmentId;
  pt: string;
  en: string;
  fr: string;
  descPt: string;
  descEn: string;
  descFr: string;
}> = [
  {
    id: "executive",
    pt: "Direcção Geral & Executiva",
    en: "Executive Management",
    fr: "Direction Générale & Exécutive",
    descPt: "Acesso transversal a todas as direcções e auditoria.",
    descEn: "Cross-department oversight and audit access.",
    descFr: "Supervision transversale et accès audit.",
  },
  {
    id: "partnerships",
    pt: "Relações Institucionais & Agenda",
    en: "Institutional Relations & Agenda",
    fr: "Relations Institutionnelles & Agenda",
    descPt: "Parceiros (OCPCA, OEA, CCIA, AIPEX), Gantt e reuniões.",
    descEn: "Partnerships, institutional calendar, Excel & Gantt.",
    descFr: "Partenariats, calendrier institutionnel & Gantt.",
  },
  {
    id: "finance",
    pt: "Finanças & Contabilidade Interna",
    en: "Internal Finance & Accounting",
    fr: "Finances & Comptabilité Interne",
    descPt: "Pagamentos OPEX (cloud, AI, internet, energia) e aprovações.",
    descEn: "Internal OPEX payments, cloud/AI bills and approvals.",
    descFr: "Paiements OPEX internes, licences IA et validations.",
  },
  {
    id: "hr",
    pt: "Recursos Humanos (RH)",
    en: "Human Resources (HR)",
    fr: "Ressources Humaines (RH)",
    descPt: "Equipas, contratos e folha salarial por filial nacional.",
    descEn: "Country teams, contracts and monthly payroll.",
    descFr: "Équipes, contrats et masse salariale par pays.",
  },
  {
    id: "commercial",
    pt: "Comercial, Planos & Subscrições",
    en: "Commercial, Plans & Subscriptions",
    fr: "Commercial, Plans & Abonnements",
    descPt: "Clientes, planos SaaS, escritórios e subscrições.",
    descEn: "SaaS plans, corporate offices and subscriptions.",
    descFr: "Plans SaaS, cabinets clients et abonnements.",
  },
  {
    id: "marketing",
    pt: "Marketing, CRM & Summit 2028",
    en: "Marketing, CRM & Summit 2028",
    fr: "Marketing, CRM & Sommet 2028",
    descPt: "Campanhas de e-mail, promoções e pipeline Summit 2028.",
    descEn: "Email campaigns, promotions & Summit 2028 pipeline.",
    descFr: "Campagnes email, promotions & pipeline Sommet 2028.",
  },
  {
    id: "tech_ai",
    pt: "Tecnologia, AI & Scraping",
    en: "Technology, AI & Scraping",
    fr: "Technologie, IA & Scraping",
    descPt: "Integrações ERP/V-MICO, scraping de preços e templates.",
    descEn: "ERP/V-MICO integrations, price scraping & templates.",
    descFr: "Intégrations ERP/V-MICO, scraping & modèles.",
  },
  {
    id: "academia",
    pt: "Academia & Certificações",
    en: "Academy & Certifications",
    fr: "Académie & Certifications",
    descPt: "Programas académicos, ordens profissionais e partilhas.",
    descEn: "Academic programs, professional bodies and certs.",
    descFr: "Programmes académiques et certifications.",
  },
];

const COUNTRY_CHOICES = [
  { code: "ALL", labelPt: "ALL · Continental (Todos os Países)", labelEn: "ALL · Continental (All Countries)", labelFr: "ALL · Continental" },
  { code: "AO", labelPt: "AO · Angola", labelEn: "AO · Angola", labelFr: "AO · Angola" },
  { code: "NA", labelPt: "NA · Namíbia", labelEn: "NA · Namibia", labelFr: "NA · Namibie" },
  { code: "ZA", labelPt: "ZA · África do Sul", labelEn: "ZA · South Africa", labelFr: "ZA · Afrique du Sud" },
  { code: "MZ", labelPt: "MZ · Moçambique", labelEn: "MZ · Mozambique", labelFr: "MZ · Mozambique" },
  { code: "BW", labelPt: "BW · Botsuana", labelEn: "BW · Botswana", labelFr: "BW · Botswana" },
  { code: "CV", labelPt: "CV · Cabo Verde", labelEn: "CV · Cabo Verde", labelFr: "CV · Cap-Vert" },
  { code: "ZM", labelPt: "ZM · Zâmbia", labelEn: "ZM · Zambia", labelFr: "ZM · Zambie" },
  { code: "ZW", labelPt: "ZW · Zimbabué", labelEn: "ZW · Zimbabwe", labelFr: "ZW · Zimbabwe" },
  { code: "TZ", labelPt: "TZ · Tanzânia", labelEn: "TZ · Tanzania", labelFr: "TZ · Tanzanie" },
  { code: "CD", labelPt: "CD · RD Congo", labelEn: "CD · DR Congo", labelFr: "CD · RD Congo" },
  { code: "NG", labelPt: "NG · Nigéria", labelEn: "NG · Nigeria", labelFr: "NG · Nigéria" },
  { code: "KE", labelPt: "KE · Quénia", labelEn: "KE · Kenya", labelFr: "KE · Kenya" },
  { code: "RW", labelPt: "RW · Ruanda", labelEn: "RW · Rwanda", labelFr: "RW · Rwanda" },
  { code: "EG", labelPt: "EG · Egipto", labelEn: "EG · Egypt", labelFr: "EG · Égypte" },
  { code: "SN", labelPt: "SN · Senegal", labelEn: "SN · Senegal", labelFr: "SN · Sénégal" },
];

const ACCESS_META: Record<
  AdminStaffAssignment["access_level"],
  { pt: string; en: string; fr: string; badge: string }
> = {
  viewer: { pt: "Leitura (Viewer)", en: "Viewer (Read-only)", fr: "Lecture seule", badge: "bg-slate-100 text-slate-700" },
  operator: { pt: "Operador (Registo)", en: "Operator (Write)", fr: "Opérateur (Édition)", badge: "bg-sky-100 text-sky-800" },
  director: { pt: "Director (Aprovação)", en: "Director (Full/Approve)", fr: "Directeur (Validation)", badge: "bg-emerald-100 text-emerald-800" },
};

interface AdminDelegationsPanelProps {
  users?: User[];
  countryScope?: string;
  onChanged?: () => void;
}

export function AdminDelegationsPanel({
  users: propUsers,
  countryScope = "ALL",
  onChanged,
}: AdminDelegationsPanelProps) {
  const { locale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [loading, setLoading] = useState(true);
  const [migrationRequired, setMigrationRequired] = useState(false);
  const [assignments, setAssignments] = useState<AdminStaffAssignment[]>([]);
  const [users, setUsers] = useState<User[]>(propUsers ?? []);
  const [deptFilter, setDeptFilter] = useState<string>("ALL");

  // Modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [fUserId, setFUserId] = useState("");
  const [fDept, setFDept] = useState<AdminDepartmentId>("finance");
  const [fLevel, setFLevel] = useState<AdminStaffAssignment["access_level"]>("operator");
  const [fCountries, setFCountries] = useState<string[]>(["AO"]);
  const [fJobTitle, setFJobTitle] = useState("");
  const [fActive, setFActive] = useState(true);
  const [fNotes, setFNotes] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [delRes, usersRes] = await Promise.all([
        commandCenterApi.listDelegations(),
        propUsers && propUsers.length > 0
          ? Promise.resolve({ items: propUsers })
          : usersApi.list({ limit: 300 }).catch(() => ({ items: [] as User[] })),
      ]);
      setMigrationRequired(Boolean(delRes.migration_required));
      setAssignments(delRes.items ?? []);
      setUsers(usersRes.items ?? []);
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : t3("Acesso restrito ao Super Admin ou erro ao carregar delegações.", "Super Admin access required or load error.", "Accès Super Admin requis."),
      );
    } finally {
      setLoading(false);
    }
  }, [propUsers, t3]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const visibleAssignments = useMemo(() => {
    return assignments.filter((a) => {
      if (deptFilter !== "ALL" && a.department !== deptFilter) return false;
      if (countryScope && countryScope !== "ALL") {
        const scopes = a.country_scope ?? [];
        if (!scopes.includes("ALL") && !scopes.includes(countryScope)) return false;
      }
      return true;
    });
  }, [assignments, deptFilter, countryScope]);

  function openAssignModal(presetDept?: AdminDepartmentId, existing?: AdminStaffAssignment) {
    if (existing) {
      setFUserId(existing.user_id || "");
      setFDept(existing.department);
      setFLevel(existing.access_level);
      setFCountries(existing.country_scope?.length ? existing.country_scope : ["AO"]);
      setFJobTitle(existing.job_title || "");
      setFActive(existing.is_active !== false);
      setFNotes(existing.notes || "");
    } else {
      setFUserId(users[0]?.id || "");
      setFDept(presetDept ?? "finance");
      setFLevel("operator");
      setFCountries(countryScope && countryScope !== "ALL" ? [countryScope] : ["AO"]);
      setFJobTitle("");
      setFActive(true);
      setFNotes("");
    }
    setModalOpen(true);
  }

  function toggleCountryChoice(code: string) {
    if (code === "ALL") {
      setFCountries(["ALL"]);
      return;
    }
    setFCountries((prev) => {
      const withoutAll = prev.filter((c) => c !== "ALL");
      if (withoutAll.includes(code)) {
        const next = withoutAll.filter((c) => c !== code);
        return next.length > 0 ? next : ["AO"];
      }
      return [...withoutAll, code];
    });
  }

  async function handleSaveDelegation(e: FormEvent) {
    e.preventDefault();
    if (!fUserId) {
      toast.error(t3("Seleccione um utilizador da plataforma.", "Select a platform user.", "Sélectionnez un utilisateur."));
      return;
    }
    setSaving(true);
    try {
      await commandCenterApi.upsertDelegation({
        user_id: fUserId,
        department: fDept,
        country_scope: fCountries,
        access_level: fLevel,
        job_title: fJobTitle.trim() || undefined,
        is_active: fActive,
        notes: fNotes.trim() || undefined,
      });
      toast.success(
        t3(
          "Delegação de Direcção & País guardada com sucesso.",
          "Department & Country delegation saved.",
          "Délégation enregistrée avec succès.",
        ),
      );
      setModalOpen(false);
      await loadData();
      onChanged?.();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao guardar delegação", "Failed to save delegation", "Erreur d'enregistrement"));
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(assignment: AdminStaffAssignment) {
    if (!assignment.id) return;
    try {
      await commandCenterApi.deleteDelegation(assignment.id);
      toast.success(t3("Delegação revogada.", "Delegation revoked.", "Délégation révoquée."));
      await loadData();
      onChanged?.();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao revogar", "Failed to revoke", "Erreur"));
    }
  }

  if (loading) {
    return <PageLoader message={t3("A carregar Matriz de Direcções & Delegações...", "Loading Delegation Matrix...", "Chargement des délégations...")} />;
  }

  return (
    <div className="space-y-5">
      {migrationRequired ? (
        <Card className="border-amber-300 bg-amber-50 p-4 text-sm text-amber-950">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
            <div>
              <p className="font-bold">
                {t3("Migração SQL 069 necessária no Supabase", "SQL Migration 069 required", "Migration SQL 069 requise")}
              </p>
              <p className="mt-0.5 text-xs">
                {t3(
                  "Execute backend/migrations/supabase/069_admin_command_center_departments_agenda_finance_hr.sql para activar Delegações por Direcção & País.",
                  "Run 069_admin_command_center_departments_agenda_finance_hr.sql in Supabase SQL Editor.",
                  "Exécutez 069_admin_command_center_departments_agenda_finance_hr.sql dans Supabase.",
                )}
              </p>
            </div>
          </div>
        </Card>
      ) : null}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">
            {t3("Direcções & Delegação por País (RBAC Multi-Nível)", "Directorates & Country Delegations (RBAC)", "Directions & Délégations par Pays")}
          </h2>
          <p className="text-xs text-slate-500">
            {t3(
              "Atribua funções específicas (Financeiro, RH, Relações Institucionais, Summit/Marketing, etc.) com senhas próprias e âmbito geográfico por país (AO, NA, ZA, MZ ou ALL).",
              "Delegate specific Directorates (Finance, HR, Partnerships, Marketing/Summit) scoped by country (AO, NA, ZA, MZ or ALL).",
              "Déléguez chaque Direction avec un périmètre géographique par pays (AO, NA, ZA, MZ ou ALL).",
            )}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="outline" size="sm" onClick={() => void loadData()}>
            <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
            {t3("Actualizar", "Refresh", "Actualiser")}
          </Button>
          <Button type="button" size="sm" onClick={() => openAssignModal("finance")}>
            <Plus className="mr-1.5 h-3.5 w-3.5" />
            {t3("Atribuir Direcção / Função", "Assign Department Role", "Déléguer une Direction")}
          </Button>
        </div>
      </div>

      {/* 8 Directorate Cards Grid */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {DEPARTMENTS.map((dept) => {
          const deptItems = assignments.filter((a) => a.department === dept.id && a.is_active !== false);
          const selected = deptFilter === dept.id;
          return (
            <Card
              key={dept.id}
              className={cn(
                "flex flex-col justify-between p-4 transition",
                selected ? "border-[#0B2265] ring-2 ring-[#0B2265]/15" : "hover:border-slate-300",
              )}
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <button
                    type="button"
                    onClick={() => setDeptFilter(selected ? "ALL" : dept.id)}
                    className="text-left"
                  >
                    <p className="flex items-center gap-1.5 text-xs font-bold text-[#0B2265]">
                      <Building2 className="h-3.5 w-3.5 shrink-0" />
                      {t3(dept.pt, dept.en, dept.fr)}
                    </p>
                  </button>
                  <Badge className="bg-slate-100 text-slate-800">{deptItems.length}</Badge>
                </div>
                <p className="mt-1.5 text-[11px] text-slate-500">{t3(dept.descPt, dept.descEn, dept.descFr)}</p>
              </div>
              <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2">
                <button
                  type="button"
                  onClick={() => setDeptFilter(selected ? "ALL" : dept.id)}
                  className="text-[11px] font-semibold text-teal-700 hover:underline"
                >
                  {selected ? t3("Mostrar todas", "Show all", "Tout voir") : t3("Filtrar", "Filter", "Filtrer")}
                </button>
                <button
                  type="button"
                  onClick={() => openAssignModal(dept.id)}
                  className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-[#0B2265] hover:text-white"
                >
                  <Plus className="h-3 w-3" />
                  {t3("Delegar", "Assign", "Déléguer")}
                </button>
              </div>
            </Card>
          );
        })}
      </div>

      {/* Active Delegations Table */}
      <Card className="overflow-hidden p-0">
        <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-4 py-3">
          <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-600">
            <ShieldCheck className="h-4 w-4 text-[#0B2265]" />
            {t3("Delegações Configuradas", "Configured Delegations", "Délégations Configurées")} ({visibleAssignments.length})
          </p>
          {deptFilter !== "ALL" ? (
            <button type="button" onClick={() => setDeptFilter("ALL")} className="text-xs font-semibold text-[#0B2265] hover:underline">
              {t3("Limpar filtro", "Clear filter", "Effacer filtre")}
            </button>
          ) : null}
        </div>
        {visibleAssignments.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            <Users className="mx-auto mb-2 h-8 w-8 text-slate-300" />
            {t3(
              "Ainda sem gestores delegados neste filtro. O Super Admin tem acesso total a todas as direcções e países.",
              "No delegated staff in this filter yet. Super Admin has full access across all departments & countries.",
              "Aucun gestionnaire délégué dans ce filtre.",
            )}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-white text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-4 py-3">{t3("Utilizador / Gestor", "User / Manager", "Utilisateur")}</th>
                  <th className="px-4 py-3">{t3("Direcção", "Department", "Direction")}</th>
                  <th className="px-4 py-3">{t3("Cargo", "Title", "Poste")}</th>
                  <th className="px-4 py-3">{t3("Nível", "Access Level", "Niveau")}</th>
                  <th className="px-4 py-3">{t3("Países Autorizados", "Country Scope", "Périmètre Pays")}</th>
                  <th className="px-4 py-3">{t3("Estado", "Status", "Statut")}</th>
                  <th className="px-4 py-3 text-right">{t3("Acções", "Actions", "Actions")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {visibleAssignments.map((a) => {
                  const deptInfo = DEPARTMENTS.find((d) => d.id === a.department);
                  const lvlInfo = ACCESS_META[a.access_level] ?? ACCESS_META.viewer;
                  return (
                    <tr key={a.id || `${a.user_id}-${a.department}`} className="hover:bg-slate-50/70">
                      <td className="px-4 py-3">
                        <p className="font-semibold text-slate-900">{a.user?.full_name || a.user_id}</p>
                        <p className="text-[11px] text-slate-500">{a.user?.email || "—"}</p>
                      </td>
                      <td className="px-4 py-3 font-semibold text-[#0B2265]">
                        {deptInfo ? t3(deptInfo.pt, deptInfo.en, deptInfo.fr) : a.department}
                      </td>
                      <td className="px-4 py-3 text-slate-600">{a.job_title || "—"}</td>
                      <td className="px-4 py-3">
                        <Badge className={lvlInfo.badge}>{t3(lvlInfo.pt, lvlInfo.en, lvlInfo.fr)}</Badge>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1">
                          {(a.country_scope ?? []).map((cc) => (
                            <Badge key={cc} className="bg-[#0B2265]/10 text-[#0B2265]">
                              <Globe2 className="mr-0.5 h-2.5 w-2.5" />
                              {cc}
                            </Badge>
                          ))}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <Badge className={a.is_active !== false ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-500"}>
                          {a.is_active !== false ? t3("Activo", "Active", "Actif") : t3("Inactivo", "Inactive", "Inactif")}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <Button type="button" size="sm" variant="outline" onClick={() => openAssignModal(a.department, a)}>
                            <KeyRound className="h-3.5 w-3.5" />
                          </Button>
                          <Button type="button" size="sm" variant="ghost" onClick={() => void handleDelete(a)}>
                            <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Modal Delegar / Editar */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={t3("Atribuir Direcção & Âmbito de País", "Assign Department & Country Scope", "Attribuer Direction & Pays")}
        size="lg"
      >
        <form onSubmit={(e) => void handleSaveDelegation(e)} className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Utilizador / Conta *", "Platform User *", "Utilisateur *")}</label>
              <select
                value={fUserId}
                onChange={(e) => setFUserId(e.target.value)}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
                required
              >
                <option value="">{t3("Seleccionar utilizador...", "Select user...", "Sélectionner...")}</option>
                {users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name} ({u.email}) — {u.role}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Direcção *", "Department *", "Direction *")}</label>
              <select
                value={fDept}
                onChange={(e) => setFDept(e.target.value as AdminDepartmentId)}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                {DEPARTMENTS.map((d) => (
                  <option key={d.id} value={d.id}>{t3(d.pt, d.en, d.fr)}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Nível de Permissão", "Permission Level", "Niveau")}</label>
              <select
                value={fLevel}
                onChange={(e) => setFLevel(e.target.value as AdminStaffAssignment["access_level"])}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                <option value="viewer">{t3("Viewer — Apenas consulta / relatórios", "Viewer — Read-only", "Lecteur")}</option>
                <option value="operator">{t3("Operator — Regista despesas, RH, reuniões e edita", "Operator — Create & update", "Opérateur")}</option>
                <option value="director">{t3("Director — Aprova despesas, elimina registos e aprova tudo", "Director — Approve & delete", "Directeur")}</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Título / Cargo na Direcção", "Department Title", "Intitulé du poste")}</label>
              <Input
                value={fJobTitle}
                onChange={(e) => setFJobTitle(e.target.value)}
                placeholder={t3("Ex: Gestor Financeiro Angola / Coordenador RH Namíbia", "e.g. Finance Manager AO / HR Lead NA", "Ex : Responsable Finance AO")}
              />
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">
              {t3("Países Autorizados (clique para seleccionar)", "Authorized Countries (click to toggle)", "Pays Autorisés")}
            </label>
            <div className="flex flex-wrap gap-1.5 rounded-xl border border-slate-200 bg-slate-50 p-3">
              {COUNTRY_CHOICES.map((cc) => {
                const selected = fCountries.includes(cc.code);
                return (
                  <button
                    key={cc.code}
                    type="button"
                    onClick={() => toggleCountryChoice(cc.code)}
                    className={cn(
                      "inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-xs font-semibold transition",
                      selected
                        ? "border-[#0B2265] bg-[#0B2265] text-white"
                        : "border-slate-200 bg-white text-slate-700 hover:border-slate-300",
                    )}
                  >
                    {selected ? <Check className="h-3 w-3" /> : null}
                    {t3(cc.labelPt, cc.labelEn, cc.labelFr)}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <input
              id="delegation-active"
              type="checkbox"
              checked={fActive}
              onChange={(e) => setFActive(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-[#0B2265]"
            />
            <label htmlFor="delegation-active" className="text-xs font-semibold text-slate-700">
              {t3("Delegação activa (acesso imediato com a conta do utilizador)", "Delegation active (immediate access)", "Délégation active")}
            </label>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Notas de mandato", "Mandate notes", "Notes")}</label>
            <Textarea rows={2} value={fNotes} onChange={(e) => setFNotes(e.target.value)} />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>
              {t3("Cancelar", "Cancel", "Annuler")}
            </Button>
            <Button type="submit" loading={saving}>
              <UserCheck className="mr-1.5 h-3.5 w-3.5" />
              {t3("Guardar Delegação", "Save Delegation", "Enregistrer")}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
