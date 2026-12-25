"use client";

import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { toast } from "sonner";
import {
  AlertTriangle,
  Briefcase,
  Globe2,
  Mail,
  Pencil,
  Phone,
  Plus,
  RefreshCw,
  Trash2,
  UserPlus,
  UsersRound,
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
import {
  commandCenterApi,
  type CommandCenterOverview,
  type InternalHrStaff,
} from "@/lib/api/command-center-api";
import { ApiError } from "@/lib/api/http-client";
import type { AdminDepartmentId } from "@/lib/types/auth";

const DEPTS: Array<{ id: AdminDepartmentId; pt: string; en: string; fr: string }> = [
  { id: "executive", pt: "Direcção Geral & Executiva", en: "Executive Management", fr: "Direction Générale" },
  { id: "partnerships", pt: "Relações Institucionais & Agenda", en: "Institutional Relations", fr: "Relations Institutionnelles" },
  { id: "finance", pt: "Finanças & Contabilidade Interna", en: "Internal Finance", fr: "Finances Internes" },
  { id: "hr", pt: "Recursos Humanos (RH)", en: "Human Resources", fr: "Ressources Humaines" },
  { id: "commercial", pt: "Comercial & Subscrições", en: "Commercial & SaaS", fr: "Commercial" },
  { id: "marketing", pt: "Marketing & Summit 2028", en: "Marketing & Summit", fr: "Marketing & Sommet" },
  { id: "tech_ai", pt: "Tecnologia, AI & Scraping", en: "Technology & AI", fr: "Technologie & IA" },
  { id: "academia", pt: "Academia & Certificações", en: "Academy & Certifications", fr: "Académie" },
];

const CONTRACTS: Array<{ id: InternalHrStaff["contract_type"]; pt: string; en: string; fr: string }> = [
  { id: "full_time", pt: "Tempo Inteiro", en: "Full-time", fr: "Temps plein" },
  { id: "part_time", pt: "Tempo Parcial", en: "Part-time", fr: "Temps partiel" },
  { id: "consultant", pt: "Consultor / Especialista", en: "Consultant", fr: "Consultant" },
  { id: "internship", pt: "Estágio / Academia", en: "Internship", fr: "Stage" },
  { id: "summit_committee", pt: "Comité Executivo Summit 2028", en: "Summit 2028 Committee", fr: "Comité Sommet 2028" },
];

const STATUS_BADGE: Record<InternalHrStaff["status"], { pt: string; en: string; fr: string; cls: string }> = {
  active: { pt: "Activo", en: "Active", fr: "Actif", cls: "bg-emerald-100 text-emerald-800" },
  on_leave: { pt: "Licença / Férias", en: "On Leave", fr: "En congé", cls: "bg-amber-100 text-amber-800" },
  terminated: { pt: "Desvinculado", en: "Terminated", fr: "Terminé", cls: "bg-slate-100 text-slate-500" },
};

const COUNTRY_CURRENCIES = [
  { code: "AO", currency: "AOA", label: "AO · Angola (AOA)" },
  { code: "NA", currency: "NAD", label: "NA · Namíbia (NAD)" },
  { code: "ZA", currency: "ZAR", label: "ZA · África do Sul (ZAR)" },
  { code: "MZ", currency: "MZN", label: "MZ · Moçambique (MZN)" },
  { code: "BW", currency: "BWP", label: "BW · Botsuana (BWP)" },
  { code: "CV", currency: "CVE", label: "CV · Cabo Verde (CVE)" },
  { code: "NG", currency: "NGN", label: "NG · Nigéria (NGN)" },
  { code: "KE", currency: "KES", label: "KE · Quénia (KES)" },
  { code: "RW", currency: "RWF", label: "RW · Ruanda (RWF)" },
  { code: "EG", currency: "EGP", label: "EG · Egipto (EGP)" },
  { code: "SN", currency: "XOF", label: "SN · Senegal (XOF)" },
  { code: "ZM", currency: "ZMW", label: "ZM · Zâmbia (ZMW)" },
  { code: "TZ", currency: "TZS", label: "TZ · Tanzânia (TZS)" },
];

interface AdminHrPanelProps {
  countryScope?: string;
  canEdit?: boolean;
  canDelete?: boolean;
  onChanged?: () => void;
}

export function AdminHrPanel({
  countryScope = "ALL",
  canEdit = true,
  canDelete = true,
  onChanged,
}: AdminHrPanelProps) {
  const { locale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [loading, setLoading] = useState(true);
  const [migrationRequired, setMigrationRequired] = useState(false);
  const [items, setItems] = useState<InternalHrStaff[]>([]);
  const [summary, setSummary] = useState<CommandCenterOverview["hr"]>({
    active_headcount: 0,
    total_records: 0,
    monthly_payroll_usd: 0,
    by_country: {},
  });

  const [deptFilter, setDeptFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [search, setSearch] = useState("");

  // Modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<InternalHrStaff | null>(null);
  const [saving, setSaving] = useState(false);

  const [fCountry, setFCountry] = useState("AO");
  const [fName, setFName] = useState("");
  const [fEmail, setFEmail] = useState("");
  const [fPhone, setFPhone] = useState("");
  const [fDept, setFDept] = useState<string>("executive");
  const [fRoleTitle, setFRoleTitle] = useState("");
  const [fContract, setFContract] = useState<InternalHrStaff["contract_type"]>("full_time");
  const [fSalary, setFSalary] = useState("");
  const [fCurrency, setFCurrency] = useState("AOA");
  const [fStartDate, setFStartDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [fStatus, setFStatus] = useState<InternalHrStaff["status"]>("active");
  const [fNotes, setFNotes] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await commandCenterApi.listHrStaff({
        country: countryScope && countryScope !== "ALL" ? countryScope : undefined,
        department: deptFilter !== "ALL" ? deptFilter : undefined,
        status: statusFilter !== "ALL" ? statusFilter : undefined,
      });
      setMigrationRequired(Boolean(res.migration_required));
      setItems(res.items ?? []);
      setSummary(res.summary ?? { active_headcount: 0, total_records: 0, monthly_payroll_usd: 0, by_country: {} });
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao carregar equipa RH", "Failed to load HR staff", "Erreur chargement RH"));
    } finally {
      setLoading(false);
    }
  }, [countryScope, deptFilter, statusFilter, t3]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (s) =>
        s.full_name.toLowerCase().includes(q) ||
        s.email.toLowerCase().includes(q) ||
        s.role_title.toLowerCase().includes(q),
    );
  }, [items, search]);

  function openCreate() {
    const cc = countryScope && countryScope !== "ALL" ? countryScope : "AO";
    const ccy = COUNTRY_CURRENCIES.find((x) => x.code === cc)?.currency ?? "USD";
    setEditing(null);
    setFCountry(cc);
    setFName("");
    setFEmail("");
    setFPhone("");
    setFDept("partnerships");
    setFRoleTitle("");
    setFContract("full_time");
    setFSalary("");
    setFCurrency(ccy);
    setFStartDate(new Date().toISOString().slice(0, 10));
    setFStatus("active");
    setFNotes("");
    setModalOpen(true);
  }

  function openEdit(staff: InternalHrStaff) {
    setEditing(staff);
    setFCountry(staff.country || "AO");
    setFName(staff.full_name);
    setFEmail(staff.email);
    setFPhone(staff.phone || "");
    setFDept(staff.department || "executive");
    setFRoleTitle(staff.role_title);
    setFContract(staff.contract_type || "full_time");
    setFSalary(String(staff.monthly_salary ?? ""));
    setFCurrency(staff.currency || "USD");
    setFStartDate((staff.start_date || "").slice(0, 10));
    setFStatus(staff.status || "active");
    setFNotes(staff.notes || "");
    setModalOpen(true);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!fName.trim() || !fEmail.trim() || !fRoleTitle.trim()) {
      toast.error(t3("Preencha nome, e-mail e cargo.", "Fill full name, email and role title.", "Nom, e-mail et poste requis."));
      return;
    }
    setSaving(true);
    try {
      const payload = {
        country: fCountry,
        full_name: fName.trim(),
        email: fEmail.trim().toLowerCase(),
        phone: fPhone.trim() || undefined,
        department: fDept,
        role_title: fRoleTitle.trim(),
        contract_type: fContract,
        monthly_salary: Number(fSalary) || 0,
        currency: fCurrency.trim().toUpperCase() || "USD",
        start_date: fStartDate,
        status: fStatus,
        notes: fNotes.trim() || undefined,
      };
      if (editing) {
        await commandCenterApi.updateHrStaff(editing.id, payload);
        toast.success(t3("Ficha de colaborador actualizada.", "Staff record updated.", "Collaborateur mis à jour."));
      } else {
        await commandCenterApi.createHrStaff(payload);
        toast.success(t3("Colaborador adicionado à equipa.", "Staff member added.", "Collaborateur ajouté."));
      }
      setModalOpen(false);
      await loadData();
      onChanged?.();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao guardar colaborador", "Failed to save staff", "Erreur d'enregistrement"));
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(staff: InternalHrStaff) {
    try {
      await commandCenterApi.deleteHrStaff(staff.id);
      toast.success(t3("Registo removido.", "Staff removed.", "Supprimé."));
      await loadData();
      onChanged?.();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao remover", "Delete failed", "Erreur"));
    }
  }

  if (loading) {
    return <PageLoader message={t3("A carregar Recursos Humanos Multi-País...", "Loading Multi-Country HR...", "Chargement RH...")} />;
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
                  "Execute 069_admin_command_center_departments_agenda_finance_hr.sql no SQL Editor do Supabase.",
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
            {t3("Direcção de Recursos Humanos (Equipas por País)", "Human Resources (Country Teams)", "Ressources Humaines Multi-Pays")}
          </h2>
          <p className="text-xs text-slate-500">
            {t3(
              "Gestão de colaboradores, consultores e comité Summit 2028 separados por filial nacional (Angola, Namíbia, África do Sul, etc.).",
              "Manage employees, consultants and Summit 2028 committee segmented by country office.",
              "Gestion des collaborateurs, consultants et comité Sommet 2028 par pays.",
            )}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="outline" size="sm" onClick={() => void loadData()}>
            <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
            {t3("Actualizar", "Refresh", "Actualiser")}
          </Button>
          {canEdit ? (
            <Button type="button" size="sm" onClick={openCreate}>
              <UserPlus className="mr-1.5 h-3.5 w-3.5" />
              {t3("Novo Colaborador", "Add Staff Member", "Nouveau Collaborateur")}
            </Button>
          ) : null}
        </div>
      </div>

      {/* KPIs + Country Distribution */}
      <div className="grid gap-3 sm:grid-cols-3">
        <Card className="border-teal-200 bg-teal-50/40 p-4">
          <p className="text-xs font-medium text-teal-800">{t3("Equipa Activa", "Active Headcount", "Effectif Actif")}</p>
          <p className="mt-1 text-2xl font-bold text-teal-950">{summary.active_headcount}</p>
          <p className="mt-0.5 text-[11px] text-teal-700">
            {summary.total_records} {t3("registos totais", "total records", "dossiers")}
          </p>
        </Card>
        <Card className="border-[#0B2265]/20 bg-slate-50 p-4">
          <p className="text-xs font-medium text-slate-600">{t3("Massa Salarial Mensal (USD Eq.)", "Monthly Payroll (USD Eq.)", "Masse Salariale (USD)")}</p>
          <p className="mt-1 text-2xl font-bold text-[#0B2265]">${summary.monthly_payroll_usd.toLocaleString()}</p>
          <p className="mt-0.5 text-[11px] text-slate-500">{t3("Colaboradores activos no filtro", "Active staff in filter", "Collaborateurs actifs")}</p>
        </Card>
        <Card className="p-4">
          <p className="text-xs font-medium text-slate-600">{t3("Distribuição por País", "Country Footprint", "Répartition par Pays")}</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {Object.entries(summary.by_country || {}).length === 0 ? (
              <span className="text-xs text-slate-400">—</span>
            ) : (
              Object.entries(summary.by_country).map(([cc, cnt]) => (
                <Badge key={cc} className="bg-[#0B2265]/10 text-[#0B2265]">
                  <Globe2 className="mr-1 h-3 w-3" />
                  {cc}: {cnt}
                </Badge>
              ))
            )}
          </div>
        </Card>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="min-w-[220px] flex-1">
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t3("Pesquisar por nome, e-mail ou função...", "Search by name, email or role...", "Rechercher nom, e-mail, poste...")}
          />
        </div>
        <select
          value={deptFilter}
          onChange={(e) => setDeptFilter(e.target.value)}
          className="h-10 rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold text-slate-700"
        >
          <option value="ALL">{t3("Todas as Direcções", "All Departments", "Toutes Directions")}</option>
          {DEPTS.map((d) => (
            <option key={d.id} value={d.id}>{t3(d.pt, d.en, d.fr)}</option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="h-10 rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold text-slate-700"
        >
          <option value="ALL">{t3("Todos os Estados", "All Statuses", "Tous Statuts")}</option>
          <option value="active">{t3("Activo", "Active", "Actif")}</option>
          <option value="on_leave">{t3("Licença / Férias", "On Leave", "En congé")}</option>
          <option value="terminated">{t3("Desvinculado", "Terminated", "Terminé")}</option>
        </select>
      </div>

      {/* Staff Cards / List */}
      {filtered.length === 0 ? (
        <Card className="p-8 text-center text-sm text-slate-500">
          <UsersRound className="mx-auto mb-2 h-8 w-8 text-slate-300" />
          {t3("Nenhum colaborador registado para este país/filtro.", "No staff recorded for this country/filter.", "Aucun collaborateur enregistré.")}
        </Card>
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {filtered.map((s) => {
            const deptInfo = DEPTS.find((d) => d.id === s.department);
            const contractInfo = CONTRACTS.find((c) => c.id === s.contract_type);
            const stInfo = STATUS_BADGE[s.status] ?? STATUS_BADGE.active;
            return (
              <Card key={s.id} className="p-4">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge className="bg-[#0B2265] text-white">{s.country}</Badge>
                      <Badge className={stInfo.cls}>{t3(stInfo.pt, stInfo.en, stInfo.fr)}</Badge>
                      {contractInfo ? (
                        <Badge className="bg-slate-100 text-slate-700">{t3(contractInfo.pt, contractInfo.en, contractInfo.fr)}</Badge>
                      ) : null}
                    </div>
                    <h3 className="mt-2 text-sm font-bold text-slate-900">{s.full_name}</h3>
                    <p className="flex items-center gap-1 text-xs font-semibold text-teal-800">
                      <Briefcase className="h-3.5 w-3.5" />
                      {s.role_title}
                    </p>
                    {deptInfo ? (
                      <p className="mt-0.5 text-[11px] text-slate-500">{t3(deptInfo.pt, deptInfo.en, deptInfo.fr)}</p>
                    ) : null}
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-bold text-slate-900">${Number(s.salary_usd).toLocaleString()}</p>
                    <p className="text-[11px] text-slate-500">
                      {Number(s.monthly_salary).toLocaleString()} {s.currency}/{t3("mês", "mo", "mois")}
                    </p>
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5 text-xs text-slate-600">
                  <div className="flex flex-wrap items-center gap-3">
                    <a href={`mailto:${s.email}`} className="inline-flex items-center gap-1 text-[#0B2265] hover:underline">
                      <Mail className="h-3 w-3" />
                      {s.email}
                    </a>
                    {s.phone ? (
                      <span className="inline-flex items-center gap-1 text-slate-500">
                        <Phone className="h-3 w-3" />
                        {s.phone}
                      </span>
                    ) : null}
                  </div>
                  <div className="flex items-center gap-1">
                    {canEdit ? (
                      <Button type="button" size="sm" variant="ghost" onClick={() => openEdit(s)}>
                        <Pencil className="h-3.5 w-3.5" />
                      </Button>
                    ) : null}
                    {canDelete ? (
                      <Button type="button" size="sm" variant="ghost" onClick={() => void handleDelete(s)}>
                        <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                      </Button>
                    ) : null}
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {/* Create / Edit Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={
          editing
            ? t3("Editar Ficha de Colaborador", "Edit Staff Member", "Modifier Collaborateur")
            : t3("Adicionar Colaborador à Equipa", "Add Staff Member", "Nouveau Collaborateur")
        }
        size="lg"
      >
        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("País da Filial *", "Country *", "Pays *")}</label>
              <select
                value={fCountry}
                onChange={(e) => {
                  const cc = e.target.value;
                  setFCountry(cc);
                  const found = COUNTRY_CURRENCIES.find((x) => x.code === cc);
                  if (found && !editing) setFCurrency(found.currency);
                }}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                {COUNTRY_CURRENCIES.map((c) => (
                  <option key={c.code} value={c.code}>{c.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Direcção", "Department", "Direction")}</label>
              <select
                value={fDept}
                onChange={(e) => setFDept(e.target.value)}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                {DEPTS.map((d) => (
                  <option key={d.id} value={d.id}>{t3(d.pt, d.en, d.fr)}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Tipo de Vínculo", "Contract Type", "Contrat")}</label>
              <select
                value={fContract}
                onChange={(e) => setFContract(e.target.value as InternalHrStaff["contract_type"])}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                {CONTRACTS.map((c) => (
                  <option key={c.id} value={c.id}>{t3(c.pt, c.en, c.fr)}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Nome Completo *", "Full Name *", "Nom complet *")}</label>
              <Input value={fName} onChange={(e) => setFName(e.target.value)} required />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Cargo / Função *", "Role Title *", "Poste *")}</label>
              <Input value={fRoleTitle} onChange={(e) => setFRoleTitle(e.target.value)} placeholder={t3("Ex: Gestor Financeiro Angola / Coordenador Namíbia", "e.g. Finance Manager AO / Country Lead NA", "Ex : Directeur Financier")} required />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("E-mail Institucional *", "Email *", "E-mail *")}</label>
              <Input type="email" value={fEmail} onChange={(e) => setFEmail(e.target.value)} required />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Telemóvel / WhatsApp", "Phone", "Téléphone")}</label>
              <Input value={fPhone} onChange={(e) => setFPhone(e.target.value)} placeholder="+244 ..." />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-4">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Salário Mensal", "Monthly Salary", "Salaire Mensuel")}</label>
              <Input type="number" min="0" step="0.01" value={fSalary} onChange={(e) => setFSalary(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Moeda", "Currency", "Devise")}</label>
              <select
                value={fCurrency}
                onChange={(e) => setFCurrency(e.target.value)}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                {["AOA", "USD", "NAD", "ZAR", "MZN", "EUR", "BWP", "NGN", "KES", "RWF", "EGP", "XOF"].map((ccy) => (
                  <option key={ccy} value={ccy}>{ccy}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Data Início", "Start Date", "Date d'entrée")}</label>
              <Input type="date" value={fStartDate} onChange={(e) => setFStartDate(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Estado", "Status", "Statut")}</label>
              <select
                value={fStatus}
                onChange={(e) => setFStatus(e.target.value as InternalHrStaff["status"])}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                <option value="active">{t3("Activo", "Active", "Actif")}</option>
                <option value="on_leave">{t3("Licença / Férias", "On Leave", "En congé")}</option>
                <option value="terminated">{t3("Desvinculado", "Terminated", "Terminé")}</option>
              </select>
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Notas contratuais", "Notes", "Notes")}</label>
            <Textarea rows={2} value={fNotes} onChange={(e) => setFNotes(e.target.value)} />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>
              {t3("Cancelar", "Cancel", "Annuler")}
            </Button>
            <Button type="submit" loading={saving}>
              <Plus className="mr-1.5 h-3.5 w-3.5" />
              {editing ? t3("Guardar Alterações", "Save Changes", "Enregistrer") : t3("Adicionar Colaborador", "Add Staff", "Ajouter")}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
