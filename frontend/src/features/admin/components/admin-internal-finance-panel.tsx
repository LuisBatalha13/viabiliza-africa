"use client";

import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { AlertTriangle, Building, CheckCircle2, Cpu, CreditCard, DollarSign, Globe2, Pencil, Plus, RefreshCw, Server, ShieldCheck, Trash2, Wallet, Wifi, Activity } from "lucide-react";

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
  type InternalFinanceEntry,
} from "@/lib/api/command-center-api";
import { ApiError } from "@/lib/api/http-client";
import { cn } from "@/lib/utils/cn";

type FinanceCat = InternalFinanceEntry["category"];
type FinanceStatus = InternalFinanceEntry["status"];

const CATEGORY_META: Array<{
  id: FinanceCat;
  pt: string;
  en: string;
  fr: string;
  icon: typeof Server;
  color: string;
}> = [
  { id: "hosting", pt: "Hospedagem & Cloud", en: "Hosting & Cloud", fr: "Hébergement & Cloud", icon: Server, color: "bg-slate-100 text-slate-800 border-slate-200" },
  { id: "ai_licenses", pt: "Licenças de IA & APIs", en: "AI & API Licenses", fr: "Licences IA & API", icon: Cpu, color: "bg-emerald-100 text-emerald-800 border-emerald-200" },
  { id: "internet", pt: "Internet & Telecom", en: "Internet & Telecom", fr: "Internet & Télécoms", icon: Wifi, color: "bg-sky-100 text-sky-800 border-sky-200" },
  { id: "water_energy", pt: "Água, Energia & Utilitários", en: "Water & Energy", fr: "Eau & Énergie", icon: Activity, color: "bg-amber-100 text-amber-800 border-amber-200" },
  { id: "rent", pt: "Renda & Escritório", en: "Office Rent", fr: "Loyer & Bureaux", icon: Building, color: "bg-teal-100 text-teal-800 border-teal-200" },
  { id: "payroll", pt: "Folha Salarial RH", en: "HR Payroll", fr: "Masse Salariale", icon: Wallet, color: "bg-emerald-100 text-emerald-800 border-emerald-200" },
  { id: "travel_events", pt: "Deslocações & Eventos", en: "Travel & Events", fr: "Déplacements & Événements", icon: Globe2, color: "bg-cyan-100 text-cyan-800 border-cyan-200" },
  { id: "taxes", pt: "Impostos & INSS", en: "Taxes & INSS", fr: "Impôts & Charges", icon: ShieldCheck, color: "bg-rose-100 text-rose-800 border-rose-200" },
  { id: "software", pt: "Softwares & SaaS", en: "Software & SaaS", fr: "Logiciels & SaaS", icon: CreditCard, color: "bg-blue-100 text-blue-800 border-blue-200" },
  { id: "misc", pt: "Pagamentos Diversos", en: "Miscellaneous", fr: "Paiements Divers", icon: DollarSign, color: "bg-slate-100 text-slate-700 border-slate-200" },
];

const STATUS_META: Record<FinanceStatus, { pt: string; en: string; fr: string; badge: string }> = {
  pending: { pt: "Pendente", en: "Pending", fr: "En attente", badge: "bg-amber-100 text-amber-800" },
  approved: { pt: "Aprovado", en: "Approved", fr: "Approuvé", badge: "bg-sky-100 text-sky-800" },
  paid: { pt: "Pago", en: "Paid", fr: "Payé", badge: "bg-emerald-100 text-emerald-800" },
  cancelled: { pt: "Cancelado", en: "Cancelled", fr: "Annulé", badge: "bg-slate-100 text-slate-500" },
};

const COUNTRY_CURRENCIES: Array<{ code: string; currency: string; label: string }> = [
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
  { code: "ZW", currency: "USD", label: "ZW · Zimbabué (USD)" },
  { code: "TZ", currency: "TZS", label: "TZ · Tanzânia (TZS)" },
  { code: "CD", currency: "CDF", label: "CD · RD Congo (CDF)" },
];

interface AdminInternalFinancePanelProps {
  countryScope?: string;
  canEdit?: boolean;
  canApprove?: boolean;
  onChanged?: () => void;
}

export function AdminInternalFinancePanel({
  countryScope = "ALL",
  canEdit = true,
  canApprove = true,
  onChanged,
}: AdminInternalFinancePanelProps) {
  const { locale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [loading, setLoading] = useState(true);
  const [migrationRequired, setMigrationRequired] = useState(false);
  const [items, setItems] = useState<InternalFinanceEntry[]>([]);
  const [summary, setSummary] = useState<CommandCenterOverview["internal_finance"]>({
    paid_expenses_usd: 0,
    approved_expenses_usd: 0,
    pending_expenses_usd: 0,
    revenue_adjustments_usd: 0,
    by_category_usd: {},
    count: 0,
  });

  const [catFilter, setCatFilter] = useState<string>("ALL");
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [search, setSearch] = useState("");

  // Create / Edit modal state
  const [formOpen, setFormOpen] = useState(false);
  const [editingEntry, setEditingEntry] = useState<InternalFinanceEntry | null>(null);
  const [saving, setSaving] = useState(false);

  const defaultCountry = countryScope && countryScope !== "ALL" ? countryScope : "AO";
  const defaultCurrency = COUNTRY_CURRENCIES.find((c) => c.code === defaultCountry)?.currency ?? "AOA";

  const [fCountry, setFCountry] = useState(defaultCountry);
  const [fEntryType, setFEntryType] = useState<"expense" | "revenue_adjustment">("expense");
  const [fCategory, setFCategory] = useState<FinanceCat>("hosting");
  const [fVendor, setFVendor] = useState("");
  const [fDesc, setFDesc] = useState("");
  const [fCostCenter, setFCostCenter] = useState("ops");
  const [fAmount, setFAmount] = useState("");
  const [fCurrency, setFCurrency] = useState(defaultCurrency);
  const [fDueDate, setFDueDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [fStatus, setFStatus] = useState<FinanceStatus>("pending");
  const [fRef, setFRef] = useState("");
  const [fNotes, setFNotes] = useState("");

  // Mark-paid modal
  const [payTarget, setPayTarget] = useState<InternalFinanceEntry | null>(null);
  const [payDate, setPayDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [payRef, setPayRef] = useState("");
  const [paying, setPaying] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const res = await commandCenterApi.listFinance({
        country: countryScope && countryScope !== "ALL" ? countryScope : undefined,
        category: catFilter !== "ALL" ? catFilter : undefined,
        status: statusFilter !== "ALL" ? statusFilter : undefined,
      });
      setMigrationRequired(Boolean(res.migration_required));
      setItems(res.items ?? []);
      setSummary(
        res.summary ?? {
          paid_expenses_usd: 0,
          approved_expenses_usd: 0,
          pending_expenses_usd: 0,
          revenue_adjustments_usd: 0,
          by_category_usd: {},
          count: 0,
        },
      );
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao carregar finanças internas", "Failed to load internal finance", "Erreur de chargement"));
    } finally {
      setLoading(false);
    }
  }, [countryScope, catFilter, statusFilter, t3]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const filteredItems = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (it) =>
        it.vendor_name.toLowerCase().includes(q) ||
        it.description.toLowerCase().includes(q) ||
        (it.payment_reference || "").toLowerCase().includes(q) ||
        (it.cost_center || "").toLowerCase().includes(q),
    );
  }, [items, search]);

  function openCreateModal() {
    setEditingEntry(null);
    const cc = countryScope && countryScope !== "ALL" ? countryScope : "AO";
    const ccy = COUNTRY_CURRENCIES.find((c) => c.code === cc)?.currency ?? "USD";
    setFCountry(cc);
    setFEntryType("expense");
    setFCategory("hosting");
    setFVendor("");
    setFDesc("");
    setFCostCenter("ops");
    setFAmount("");
    setFCurrency(ccy);
    setFDueDate(new Date().toISOString().slice(0, 10));
    setFStatus("pending");
    setFRef("");
    setFNotes("");
    setFormOpen(true);
  }

  function openEditModal(entry: InternalFinanceEntry) {
    setEditingEntry(entry);
    setFCountry(entry.country || "AO");
    setFEntryType(entry.entry_type || "expense");
    setFCategory(entry.category || "misc");
    setFVendor(entry.vendor_name);
    setFDesc(entry.description);
    setFCostCenter(entry.cost_center || "ops");
    setFAmount(String(entry.amount ?? ""));
    setFCurrency(entry.currency || "USD");
    setFDueDate((entry.due_date || "").slice(0, 10));
    setFStatus(entry.status || "pending");
    setFRef(entry.payment_reference || "");
    setFNotes(entry.notes || "");
    setFormOpen(true);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const numericAmount = Number(fAmount);
    if (!fVendor.trim() || !fDesc.trim() || Number.isNaN(numericAmount) || numericAmount < 0) {
      toast.error(t3("Preencha fornecedor, descrição e valor válido.", "Fill vendor, description and valid amount.", "Remplissez fournisseur, description et montant."));
      return;
    }
    setSaving(true);
    try {
      const payload = {
        country: fCountry,
        entry_type: fEntryType,
        category: fCategory,
        vendor_name: fVendor.trim(),
        description: fDesc.trim(),
        cost_center: fCostCenter.trim() || "ops",
        amount: numericAmount,
        currency: fCurrency.trim().toUpperCase() || "USD",
        due_date: fDueDate,
        status: fStatus,
        payment_reference: fRef.trim() || undefined,
        notes: fNotes.trim() || undefined,
      };
      if (editingEntry) {
        await commandCenterApi.updateFinance(editingEntry.id, payload);
        toast.success(t3("Lançamento actualizado.", "Entry updated.", "Écriture mise à jour."));
      } else {
        await commandCenterApi.createFinance(payload);
        toast.success(t3("Lançamento registado com sucesso.", "Entry created.", "Écriture enregistrée."));
      }
      setFormOpen(false);
      await loadData();
      onChanged?.();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao guardar lançamento", "Failed to save entry", "Erreur d'enregistrement"));
    } finally {
      setSaving(false);
    }
  }

  async function handleApprove(entry: InternalFinanceEntry) {
    try {
      await commandCenterApi.approveFinance(entry.id);
      toast.success(t3("Despesa aprovada pela Direcção Financeira.", "Approved by Finance Directorate.", "Approuvé par la Direction Financière."));
      await loadData();
      onChanged?.();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Sem permissão para aprovar", "Cannot approve", "Approbation refusée"));
    }
  }

  async function handleConfirmPaid(e: FormEvent) {
    e.preventDefault();
    if (!payTarget) return;
    setPaying(true);
    try {
      await commandCenterApi.markFinancePaid(payTarget.id, {
        paid_date: payDate,
        payment_reference: payRef.trim() || undefined,
      });
      toast.success(t3("Pagamento liquidado e registado.", "Payment marked as paid.", "Paiement réglé."));
      setPayTarget(null);
      await loadData();
      onChanged?.();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao registar pagamento", "Failed to mark paid", "Erreur"));
    } finally {
      setPaying(false);
    }
  }

  async function handleDelete(entry: InternalFinanceEntry) {
    try {
      await commandCenterApi.deleteFinance(entry.id);
      toast.success(t3("Lançamento removido.", "Entry deleted.", "Écriture supprimée."));
      await loadData();
      onChanged?.();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : t3("Erro ao eliminar lançamento", "Failed to delete entry", "Erreur de suppression"));
    }
  }

  if (loading) {
    return <PageLoader message={t3("A carregar Finanças & Contabilidade Interna...", "Loading Internal Finance...", "Chargement des Finances Internes...")} />;
  }

  return (
    <div className="space-y-5">
      {migrationRequired ? (
        <Card className="border-amber-300 bg-amber-50 p-4 text-sm text-amber-950">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
            <div>
              <p className="font-bold">
                {t3("Migração SQL 069 necessária no Supabase", "SQL Migration 069 required in Supabase", "Migration SQL 069 requise dans Supabase")}
              </p>
              <p className="mt-0.5 text-xs">
                {t3(
                  "Execute backend/migrations/supabase/069_admin_command_center_departments_agenda_finance_hr.sql no SQL Editor para activar Finanças Internas.",
                  "Run backend/migrations/supabase/069_admin_command_center_departments_agenda_finance_hr.sql in Supabase SQL Editor.",
                  "Exécutez 069_admin_command_center_departments_agenda_finance_hr.sql dans Supabase.",
                )}
              </p>
            </div>
          </div>
        </Card>
      ) : null}

      {/* Header & CTA */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">
            {t3("Finanças & Contabilidade Interna (OPEX da Operação)", "Internal Finance & Accounting (Operational OPEX)", "Finances & Comptabilité Interne")}
          </h2>
          <p className="text-xs text-slate-500">
            {t3(
              "Hospedagem (Vercel/Render/Supabase), Licenças AI & APIs, Internet, Água/Energia, Folha Salarial e Pagamentos Diversos em equivalente USD.",
              "Cloud hosting, AI & API licenses, Internet, Water/Power, Payroll & misc payments normalized to USD.",
              "Hébergement, Licences IA & API, Internet, Eau/Énergie, Salaires et paiements divers en USD.",
            )}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" variant="outline" size="sm" onClick={() => void loadData()}>
            <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
            {t3("Actualizar", "Refresh", "Actualiser")}
          </Button>
          {canEdit ? (
            <Button type="button" size="sm" onClick={openCreateModal}>
              <Plus className="mr-1.5 h-3.5 w-3.5" />
              {t3("Novo Pagamento / Custo", "New Payment / Expense", "Nouveau Paiement")}
            </Button>
          ) : null}
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="border-emerald-200 bg-emerald-50/40 p-4">
          <p className="text-xs font-medium text-emerald-800">{t3("Despesas Pagas (USD)", "Paid Expenses (USD)", "Dépenses Payées (USD)")}</p>
          <p className="mt-1 text-2xl font-bold text-emerald-950">${summary.paid_expenses_usd.toLocaleString()}</p>
          <p className="mt-0.5 text-[11px] text-emerald-700">{summary.count} {t3("registos no filtro", "records in view", "écritures")}</p>
        </Card>
        <Card className="border-sky-200 bg-sky-50/40 p-4">
          <p className="text-xs font-medium text-sky-800">{t3("Aprovados p/ Liquidar (USD)", "Approved Awaiting Payment", "Approuvé à Payer")}</p>
          <p className="mt-1 text-2xl font-bold text-sky-950">${summary.approved_expenses_usd.toLocaleString()}</p>
          <p className="mt-0.5 text-[11px] text-sky-700">{t3("Pronto para pagamento", "Ready to settle", "Prêt au règlement")}</p>
        </Card>
        <Card className="border-amber-200 bg-amber-50/40 p-4">
          <p className="text-xs font-medium text-amber-800">{t3("Pendentes de Aprovação (USD)", "Pending Approval (USD)", "En attente (USD)")}</p>
          <p className="mt-1 text-2xl font-bold text-amber-950">${summary.pending_expenses_usd.toLocaleString()}</p>
          <p className="mt-0.5 text-[11px] text-amber-700">{t3("Requer visto do Director", "Needs Director sign-off", "Validation Direction requise")}</p>
        </Card>
        <Card className="border-slate-200 bg-white p-4">
          <p className="text-xs font-medium text-slate-600">{t3("Ajustes / Entradas Receita (USD)", "Revenue Adjustments (USD)", "Ajustements Revenus (USD)")}</p>
          <p className="mt-1 text-2xl font-bold text-slate-900">${summary.revenue_adjustments_usd.toLocaleString()}</p>
          <p className="mt-0.5 text-[11px] text-slate-500">{t3("Receitas extra / reembolsos", "Credits / refunds", "Crédits / remboursements")}</p>
        </Card>
      </div>

      {/* Category Pills Breakdown */}
      <Card className="p-4">
        <p className="mb-2.5 text-xs font-bold uppercase tracking-wider text-slate-500">
          {t3("Distribuição por Rubrica (Equivalente USD)", "Spend by Category (USD Eq.)", "Répartition par Catégorie (USD)")}
        </p>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setCatFilter("ALL")}
            className={cn(
              "rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition",
              catFilter === "ALL" ? "border-[#0B2265] bg-[#0B2265] text-white" : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100",
            )}
          >
            {t3("Todas as Rubricas", "All Categories", "Toutes")}
          </button>
          {CATEGORY_META.map((cat) => {
            const Icon = cat.icon;
            const usd = summary.by_category_usd?.[cat.id] ?? 0;
            const active = catFilter === cat.id;
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => setCatFilter(active ? "ALL" : cat.id)}
                className={cn(
                  "inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition",
                  active ? "border-[#0B2265] bg-[#0B2265] text-white" : cn(cat.color, "hover:opacity-90"),
                )}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{t3(cat.pt, cat.en, cat.fr)}</span>
                <span className="rounded bg-white/75 px-1 text-[10px] font-bold text-slate-900">${usd.toLocaleString()}</span>
              </button>
            );
          })}
        </div>
      </Card>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="min-w-[220px] flex-1">
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t3("Pesquisar fornecedor, descrição, centro de custo ou ref...", "Search vendor, description, cost center or ref...", "Rechercher fournisseur, description...")}
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="h-10 rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold text-slate-700"
        >
          <option value="ALL">{t3("Todos os Estados", "All Statuses", "Tous Statuts")}</option>
          <option value="pending">{t3("Pendente", "Pending", "En attente")}</option>
          <option value="approved">{t3("Aprovado", "Approved", "Approuvé")}</option>
          <option value="paid">{t3("Pago", "Paid", "Payé")}</option>
          <option value="cancelled">{t3("Cancelado", "Cancelled", "Annulé")}</option>
        </select>
      </div>

      {/* Ledger Table */}
      <Card className="overflow-hidden p-0">
        {filteredItems.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            {t3(
              "Nenhum lançamento financeiro encontrado para este filtro.",
              "No finance entries found for this filter.",
              "Aucune écriture trouvée pour ce filtre.",
            )}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-4 py-3">{t3("País", "Country", "Pays")}</th>
                  <th className="px-4 py-3">{t3("Rubrica", "Category", "Catégorie")}</th>
                  <th className="px-4 py-3">{t3("Fornecedor / Descrição", "Vendor / Description", "Fournisseur / Description")}</th>
                  <th className="px-4 py-3 text-right">{t3("Valor Original", "Original Amount", "Montant")}</th>
                  <th className="px-4 py-3 text-right">{t3("Equiv. USD", "USD Eq.", "Éq. USD")}</th>
                  <th className="px-4 py-3">{t3("Vencimento / Pago", "Due / Paid", "Échéance")}</th>
                  <th className="px-4 py-3">{t3("Estado", "Status", "Statut")}</th>
                  <th className="px-4 py-3 text-right">{t3("Acções", "Actions", "Actions")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredItems.map((entry) => {
                  const catInfo = CATEGORY_META.find((c) => c.id === entry.category) ?? CATEGORY_META[CATEGORY_META.length - 1];
                  const stInfo = STATUS_META[entry.status] ?? STATUS_META.pending;
                  return (
                    <tr key={entry.id} className="hover:bg-slate-50/70">
                      <td className="px-4 py-3 font-bold text-[#0B2265]">{entry.country}</td>
                      <td className="px-4 py-3">
                        <Badge className={cn("border", catInfo.color)}>{t3(catInfo.pt, catInfo.en, catInfo.fr)}</Badge>
                      </td>
                      <td className="px-4 py-3">
                        <p className="font-semibold text-slate-900">{entry.vendor_name}</p>
                        <p className="text-[11px] text-slate-500">{entry.description}</p>
                        <p className="text-[10px] text-slate-400">
                          CC: {entry.cost_center || "ops"}
                          {entry.payment_reference ? ` · Ref: ${entry.payment_reference}` : ""}
                        </p>
                      </td>
                      <td className="px-4 py-3 text-right font-mono font-semibold text-slate-800">
                        {Number(entry.amount).toLocaleString()} {entry.currency}
                      </td>
                      <td className="px-4 py-3 text-right font-mono font-bold text-slate-900">
                        ${Number(entry.amount_usd).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 text-slate-600">
                        <p>{entry.due_date}</p>
                        {entry.paid_date ? (
                          <p className="text-[10px] text-emerald-700">{t3("Pago:", "Paid:", "Payé:")} {entry.paid_date}</p>
                        ) : null}
                      </td>
                      <td className="px-4 py-3">
                        <Badge className={stInfo.badge}>{t3(stInfo.pt, stInfo.en, stInfo.fr)}</Badge>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center justify-end gap-1">
                          {canApprove && entry.status === "pending" ? (
                            <Button type="button" size="sm" variant="outline" onClick={() => void handleApprove(entry)} title={t3("Aprovar (Director)", "Approve", "Approuver")}>
                              <CheckCircle2 className="h-3.5 w-3.5 text-sky-600" />
                            </Button>
                          ) : null}
                          {canEdit && (entry.status === "pending" || entry.status === "approved") ? (
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              onClick={() => {
                                setPayTarget(entry);
                                setPayDate(new Date().toISOString().slice(0, 10));
                                setPayRef(entry.payment_reference || "");
                              }}
                              title={t3("Marcar como Pago", "Mark Paid", "Marquer Payé")}
                            >
                              <DollarSign className="h-3.5 w-3.5 text-emerald-600" />
                            </Button>
                          ) : null}
                          {canEdit ? (
                            <Button type="button" size="sm" variant="ghost" onClick={() => openEditModal(entry)} title={t3("Editar", "Edit", "Modifier")}>
                              <Pencil className="h-3.5 w-3.5" />
                            </Button>
                          ) : null}
                          {canApprove ? (
                            <Button type="button" size="sm" variant="ghost" onClick={() => void handleDelete(entry)} title={t3("Eliminar", "Delete", "Supprimer")}>
                              <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                            </Button>
                          ) : null}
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

      {/* Modal Criar / Editar Lançamento */}
      <Modal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title={
          editingEntry
            ? t3("Editar Lançamento Financeiro", "Edit Finance Entry", "Modifier l'écriture")
            : t3("Registar Pagamento / Custo Interno", "Record Internal Cost / Payment", "Nouvelle écriture interne")
        }
        size="lg"
      >
        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("País Operação", "Country", "Pays")}</label>
              <select
                value={fCountry}
                onChange={(e) => {
                  const cc = e.target.value;
                  setFCountry(cc);
                  const found = COUNTRY_CURRENCIES.find((x) => x.code === cc);
                  if (found && !editingEntry) setFCurrency(found.currency);
                }}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                {COUNTRY_CURRENCIES.map((c) => (
                  <option key={c.code} value={c.code}>{c.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Rubrica", "Category", "Catégorie")}</label>
              <select
                value={fCategory}
                onChange={(e) => setFCategory(e.target.value as FinanceCat)}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                {CATEGORY_META.map((c) => (
                  <option key={c.id} value={c.id}>{t3(c.pt, c.en, c.fr)}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Tipo", "Type", "Type")}</label>
              <select
                value={fEntryType}
                onChange={(e) => setFEntryType(e.target.value as "expense" | "revenue_adjustment")}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                <option value="expense">{t3("Despesa / Custo OPEX", "Expense / OPEX", "Dépense OPEX")}</option>
                <option value="revenue_adjustment">{t3("Ajuste / Entrada Receita", "Revenue / Refund", "Ajustement Revenu")}</option>
              </select>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Fornecedor / Entidade *", "Vendor / Entity *", "Fournisseur *")}</label>
              <Input value={fVendor} onChange={(e) => setFVendor(e.target.value)} placeholder="Vercel, OpenAI, ENDE, Unitel..." required />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Centro de Custo", "Cost Center", "Centre de Coût")}</label>
              <Input value={fCostCenter} onChange={(e) => setFCostCenter(e.target.value)} placeholder="infra, ai_ops, luanda_office, summit" />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Descrição *", "Description *", "Description *")}</label>
            <Input value={fDesc} onChange={(e) => setFDesc(e.target.value)} placeholder={t3("Ex: Subscrição mensal API LLM / Energia escritório Luanda", "e.g. Monthly LLM API / Luanda office power", "Ex : Abonnement API / Électricité")} required />
          </div>

          <div className="grid gap-3 sm:grid-cols-4">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Valor *", "Amount *", "Montant *")}</label>
              <Input type="number" min="0" step="0.01" value={fAmount} onChange={(e) => setFAmount(e.target.value)} required />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Moeda", "Currency", "Devise")}</label>
              <select
                value={fCurrency}
                onChange={(e) => setFCurrency(e.target.value)}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                {["USD", "AOA", "NAD", "ZAR", "MZN", "EUR", "BWP", "NGN", "KES", "RWF", "EGP", "XOF"].map((ccy) => (
                  <option key={ccy} value={ccy}>{ccy}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Data Vencimento", "Due Date", "Échéance")}</label>
              <Input type="date" value={fDueDate} onChange={(e) => setFDueDate(e.target.value)} required />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Estado", "Status", "Statut")}</label>
              <select
                value={fStatus}
                onChange={(e) => setFStatus(e.target.value as FinanceStatus)}
                className="h-10 w-full rounded-xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 text-xs font-semibold"
              >
                <option value="pending">{t3("Pendente", "Pending", "En attente")}</option>
                <option value="approved">{t3("Aprovado", "Approved", "Approuvé")}</option>
                <option value="paid">{t3("Pago", "Paid", "Payé")}</option>
              </select>
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Referência Bancária / Fatura", "Invoice / Payment Ref", "Référence Facture")}</label>
            <Input value={fRef} onChange={(e) => setFRef(e.target.value)} placeholder="INV-2026-001" />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Notas", "Notes", "Notes")}</label>
            <Textarea rows={2} value={fNotes} onChange={(e) => setFNotes(e.target.value)} />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setFormOpen(false)}>
              {t3("Cancelar", "Cancel", "Annuler")}
            </Button>
            <Button type="submit" loading={saving}>
              {editingEntry ? t3("Guardar Alterações", "Save Changes", "Enregistrer") : t3("Registar Lançamento", "Save Entry", "Créer")}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Modal Marcar como Pago */}
      <Modal
        open={Boolean(payTarget)}
        onClose={() => setPayTarget(null)}
        title={t3("Liquidar Pagamento", "Mark Expense as Paid", "Régler la dépense")}
        size="sm"
      >
        <form onSubmit={(e) => void handleConfirmPaid(e)} className="space-y-3">
          {payTarget ? (
            <p className="text-xs text-slate-600">
              <strong>{payTarget.vendor_name}</strong> — {Number(payTarget.amount).toLocaleString()} {payTarget.currency} (${Number(payTarget.amount_usd).toLocaleString()} USD)
            </p>
          ) : null}
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Data do Pagamento", "Paid Date", "Date de paiement")}</label>
            <Input type="date" value={payDate} onChange={(e) => setPayDate(e.target.value)} required />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">{t3("Comprovativo / Referência", "Payment Reference", "Référence")}</label>
            <Input value={payRef} onChange={(e) => setPayRef(e.target.value)} placeholder="TRF-BAI-..." />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setPayTarget(null)}>
              {t3("Cancelar", "Cancel", "Annuler")}
            </Button>
            <Button type="submit" loading={paying}>
              <CheckCircle2 className="mr-1.5 h-3.5 w-3.5" />
              {t3("Confirmar Pagamento", "Confirm Paid", "Confirmer Paiement")}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
