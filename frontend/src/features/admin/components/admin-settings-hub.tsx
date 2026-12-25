"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Globe2, ShieldCheck } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { PageLoader } from "@/components/ui/spinner";
import { Tabs } from "@/components/ui/tabs";
import { AdminAuditPanel } from "@/features/admin/components/admin-audit-panel";
import { AdminCustomersPanel } from "@/features/admin/components/admin-customers-panel";
import { AdminDelegationsPanel } from "@/features/admin/components/admin-delegations-panel";
import { AdminErrorCockpit } from "@/features/admin/components/admin-error-cockpit";
import { AdminHrPanel } from "@/features/admin/components/admin-hr-panel";
import { AdminIntegrationsPanel } from "@/features/admin/components/admin-integrations-panel";
import { AdminInternalFinancePanel } from "@/features/admin/components/admin-internal-finance-panel";
import { AdminMarketingPanel } from "@/features/admin/components/admin-marketing-panel";
import { AdminOverviewPanel } from "@/features/admin/components/admin-overview-panel";
import { AdminPartnershipsAgendaPanel } from "@/features/admin/components/admin-partnerships-agenda-panel";
import { AdminPaymentsPanel } from "@/features/admin/components/admin-payments-panel";
import { AdminPlansPanel } from "@/features/admin/components/admin-plans-panel";
import { AdminPromotionsPanel } from "@/features/admin/components/admin-promotions-panel";
import { AdminScrapingPanel } from "@/features/admin/components/admin-scraping-panel";
import { AdminSubscriptionsPanel } from "@/features/admin/components/admin-subscriptions-panel";
import { AdminTemplatesPanel } from "@/features/admin/components/admin-templates-panel";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { adminApi } from "@/lib/api/admin-api";
import {
  commandCenterApi,
  type CommandCenterCatalog,
  type CommandCenterOverview,
} from "@/lib/api/command-center-api";
import { ApiError } from "@/lib/api/http-client";
import type { AdminBillingOverview, AdminPlan } from "@/lib/types/admin";
import type { AdminDepartmentId, AdminScopeSummary, User } from "@/lib/types/auth";
import { usersApi } from "@/lib/api/users-api";

const TABS = [
  { id: "overview", dept: "executive" as AdminDepartmentId, superOnly: false, labelPt: "Visão geral", labelEn: "Overview", labelFr: "Vue d'ensemble" },
  { id: "partnerships_agenda", dept: "partnerships" as AdminDepartmentId, superOnly: false, labelPt: "Relações & Gantt", labelEn: "Relations & Gantt", labelFr: "Relations & Gantt" },
  { id: "internal_finance", dept: "finance" as AdminDepartmentId, superOnly: false, labelPt: "Finanças Internas", labelEn: "Internal Finance", labelFr: "Finances Internes" },
  { id: "hr", dept: "hr" as AdminDepartmentId, superOnly: false, labelPt: "Recursos Humanos", labelEn: "Human Resources", labelFr: "Ressources Humaines" },
  { id: "delegations", dept: "executive" as AdminDepartmentId, superOnly: true, labelPt: "Direcções & Delegações", labelEn: "Depts & Delegations", labelFr: "Directions & Délégations" },
  { id: "marketing", dept: "marketing" as AdminDepartmentId, superOnly: true, labelPt: "Marketing & Summit", labelEn: "Marketing & Summit", labelFr: "Marketing & Sommet" },
  { id: "clients", dept: "commercial" as AdminDepartmentId, superOnly: true, labelPt: "Clientes", labelEn: "Clients", labelFr: "Clients" },
  { id: "subscriptions", dept: "commercial" as AdminDepartmentId, superOnly: true, labelPt: "Subscrições", labelEn: "Subscriptions", labelFr: "Abonnements" },
  { id: "payments", dept: "finance" as AdminDepartmentId, superOnly: true, labelPt: "Pagamentos", labelEn: "Payments", labelFr: "Paiements" },
  { id: "plans", dept: "commercial" as AdminDepartmentId, superOnly: true, labelPt: "Planos", labelEn: "Plans", labelFr: "Plans" },
  { id: "promotions", dept: "marketing" as AdminDepartmentId, superOnly: true, labelPt: "Promoções", labelEn: "Promotions", labelFr: "Promotions" },
  { id: "integrations", dept: "tech_ai" as AdminDepartmentId, superOnly: true, labelPt: "Integrações", labelEn: "Integrations", labelFr: "Intégrations" },
  { id: "scraping", dept: "tech_ai" as AdminDepartmentId, superOnly: true, labelPt: "Scraping", labelEn: "Scraping", labelFr: "Scraping" },
  { id: "templates", dept: "tech_ai" as AdminDepartmentId, superOnly: true, labelPt: "Templates", labelEn: "Templates", labelFr: "Modèles" },
  { id: "errors", dept: "executive" as AdminDepartmentId, superOnly: true, labelPt: "Telemetria & Erros", labelEn: "Error Cockpit", labelFr: "Erreurs & Logs" },
  { id: "audit", dept: "executive" as AdminDepartmentId, superOnly: true, labelPt: "Auditoria", labelEn: "Audit", labelFr: "Audit" },
] as const;

export type AdminTabId = (typeof TABS)[number]["id"];

const TAB_IDS = new Set<string>(TABS.map((t) => t.id));

const EMPTY_BILLING: AdminBillingOverview = {
  users_total: 0,
  subscriptions: {
    total: 0,
    active: 0,
    trial: 0,
    expiring_7_days: 0,
    expiring_30_days: 0,
    expired: 0,
    cancelled: 0,
  },
  payments: {
    pending_count: 0,
    paid_count: 0,
    failed_count: 0,
    paid_total_amount: "0",
    paid_this_month_amount: "0",
    paid_this_month_count: 0,
    paid_currency: "AOA",
  },
  subscribers_by_plan: [],
  system: { subscription_plans: 0, integrations: 0, scraping_sources: 0, budget_templates: 0, audit_records: 0 },
};

export function AdminSettingsHub() {
  const { locale } = useI18n();
  const searchParams = useSearchParams();
  const initialTab = searchParams.get("tab");
  const initialCountry = (searchParams.get("country") || "ALL").toUpperCase();

  const [tab, setTab] = useState<AdminTabId>(
    initialTab && TAB_IDS.has(initialTab) ? (initialTab as AdminTabId) : "overview",
  );
  const [selectedCountry, setSelectedCountry] = useState<string>(initialCountry);
  const [loading, setLoading] = useState(true);
  const [overview, setOverview] = useState<AdminBillingOverview>(EMPTY_BILLING);
  const [commandOverview, setCommandOverview] = useState<CommandCenterOverview | null>(null);
  const [scope, setScope] = useState<(AdminScopeSummary & { catalog: CommandCenterCatalog }) | null>(null);
  const [plans, setPlans] = useState<AdminPlan[]>([]);
  const [users, setUsers] = useState<User[]>([]);

  const reload = useCallback(async () => {
    try {
      const [scopeRes, cmdOv] = await Promise.all([
        commandCenterApi.getMyScope().catch(() => null),
        commandCenterApi.getOverview(selectedCountry).catch(() => null),
      ]);
      if (scopeRes) {
        setScope(scopeRes);
        const allowed = scopeRes.countries || ["ALL"];
        if (!allowed.includes("ALL") && !allowed.includes(selectedCountry) && allowed.length > 0) {
          setSelectedCountry(allowed[0]);
        }
      }
      setCommandOverview(cmdOv);

      // Dados SaaS completos (apenas para Super Admin; gestores delegados falham graciosamente sem bloquear)
      const [billing, plansRes, usersRes] = await Promise.all([
        adminApi.billingOverview().catch(() => EMPTY_BILLING),
        adminApi.listPlans().catch(() => ({ items: [] as AdminPlan[] })),
        usersApi.list().catch(() => ({ items: [] as User[] })),
      ]);
      setOverview(billing);
      setPlans(plansRes.items ?? []);
      setUsers(usersRes.items ?? []);
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(locale, "Erro ao carregar dados admin", "Failed to load admin data", "Erreur lors du chargement des données admin"),
      );
    } finally {
      setLoading(false);
    }
  }, [locale, selectedCountry]);

  useEffect(() => {
    void reload();
  }, [reload]);

  useEffect(() => {
    const fromUrl = searchParams.get("tab");
    if (fromUrl && TAB_IDS.has(fromUrl)) {
      setTab(fromUrl as AdminTabId);
    }
  }, [searchParams]);

  const visibleTabs = useMemo(() => {
    const allowedDepts = new Set(scope?.departments ?? []);
    const isSuper = scope?.is_super_admin ?? true;
    const filtered = TABS.filter(
      (t) => isSuper || (!t.superOnly && (allowedDepts.has("executive") || allowedDepts.has(t.dept))),
    );
    return filtered.length > 0 ? filtered : [TABS[0]];
  }, [scope]);

  useEffect(() => {
    if (!visibleTabs.some((t) => t.id === tab) && visibleTabs[0]) {
      setTab(visibleTabs[0].id);
    }
  }, [visibleTabs, tab]);

  function selectTab(id: AdminTabId) {
    setTab(id);
    if (typeof window !== "undefined") {
      const url = new URL(window.location.href);
      url.searchParams.set("tab", id);
      window.history.replaceState({}, "", url.pathname + url.search);
    }
  }

  function handleCountryChange(cc: string) {
    setSelectedCountry(cc);
    if (typeof window !== "undefined") {
      const url = new URL(window.location.href);
      url.searchParams.set("country", cc);
      window.history.replaceState({}, "", url.pathname + url.search);
    }
  }

  if (loading) {
    return (
      <PageLoader
        message={tri(locale, "A carregar consola admin...", "Loading admin console...", "Chargement de la console admin...")}
      />
    );
  }

  const tabs = visibleTabs.map((t) => ({ id: t.id, label: tri(locale, t.labelPt, t.labelEn, t.labelFr) }));
  const allowedCountries = scope?.countries ?? ["ALL"];
  const canSeeAllCountries = allowedCountries.includes("ALL");
  const countryOptions = (scope?.catalog?.countries ?? []).filter(
    (c) => canSeeAllCountries || allowedCountries.includes(c.code),
  );

  function resolveDeptPermissions(dept: AdminDepartmentId) {
    if (scope?.is_super_admin) {
      return { canEdit: true, canDirector: true };
    }
    const matching = (scope?.assignments ?? []).filter(
      (a) => a.is_active !== false && (a.department === dept || a.department === "executive"),
    );
    const canDirector = matching.some((a) => a.access_level === "director");
    const canEdit = canDirector || matching.some((a) => a.access_level === "operator");
    return { canEdit, canDirector };
  }

  const partnershipPerms = resolveDeptPermissions("partnerships");
  const financePerms = resolveDeptPermissions("finance");
  const hrPerms = resolveDeptPermissions("hr");

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-teal-700">
            {tri(locale, "Command Center Pan-Africano", "Pan-African Command Center", "Centre de Commandement Pan-Africain")}
          </p>
          <h1 className="mt-1 text-2xl font-bold text-zinc-900">
            {tri(locale, "Consola de administração", "Administration console", "Console d'administration")}
          </h1>
          <p className="mt-1 max-w-3xl text-sm text-zinc-500">
            {tri(
              locale,
              "Gestão multi-país por Direcções: Relações Institucionais & Gantt, Finanças, RH, Comercial/SaaS, Marketing & Summit.",
              "Multi-country Departmental Management: Institutional Relations & Gantt, Finance, HR, Commercial/SaaS & Summit.",
              "Gestion multi-pays par Directions : Relations & Gantt, Finances, RH, Commercial & Sommet.",
            )}
          </p>
        </div>

        {/* Selector Global de País + Badge de Delegação */}
        <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-slate-200 bg-white/90 backdrop-blur-xl px-3 py-2 shadow-sm">
          <Globe2 className="h-4 w-4 text-[#0B2265]" />
          <span className="text-xs font-semibold text-slate-600">
            {tri(locale, "País / Operação:", "Country / Ops:", "Pays / Opération :")}
          </span>
          <select
            value={selectedCountry}
            onChange={(e) => handleCountryChange(e.target.value)}
            className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-bold text-[#0B2265]"
          >
            {canSeeAllCountries ? (
              <option value="ALL">
                {tri(locale, "ALL · Visão Continental (África)", "ALL · Continental View (Africa)", "ALL · Vue Continentale")}
              </option>
            ) : null}
            {countryOptions.length > 0 ? (
              countryOptions.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.code} · {locale === "fr" ? c.name_fr : locale === "en" ? c.name_en : c.name_pt} ({c.currency})
                </option>
              ))
            ) : (
              <>
                <option value="AO">AO · Angola (AOA)</option>
                <option value="NA">NA · Namíbia (NAD)</option>
                <option value="ZA">ZA · África do Sul (ZAR)</option>
                <option value="MZ">MZ · Moçambique (MZN)</option>
              </>
            )}
          </select>
          <Badge className="bg-emerald-100 text-emerald-800">
            <ShieldCheck className="mr-1 h-3 w-3" />
            {scope?.is_super_admin
              ? tri(locale, "Super Admin", "Super Admin", "Super Admin")
              : `${scope?.departments.length ?? 1} ${tri(locale, "Direcção(ões)", "Dept(s)", "Dir.")}`}
          </Badge>
        </div>
      </div>

      <div className="rounded-2xl border border-zinc-200 bg-white/90 backdrop-blur-xl p-1 shadow-sm">
        <Tabs tabs={tabs} active={tab} onChange={(id) => selectTab(id as AdminTabId)} variant="pills" />
      </div>

      {tab === "overview" ? (
        <AdminOverviewPanel
          overview={overview}
          commandOverview={commandOverview}
          selectedCountry={selectedCountry}
          onNavigate={selectTab}
        />
      ) : null}
      {tab === "partnerships_agenda" ? (
        <AdminPartnershipsAgendaPanel
          countryScope={selectedCountry}
          canEdit={partnershipPerms.canEdit}
          canDelete={partnershipPerms.canDirector}
        />
      ) : null}
      {tab === "internal_finance" ? (
        <AdminInternalFinancePanel
          countryScope={selectedCountry}
          canEdit={financePerms.canEdit}
          canApprove={financePerms.canDirector}
          onChanged={reload}
        />
      ) : null}
      {tab === "hr" ? (
        <AdminHrPanel
          countryScope={selectedCountry}
          canEdit={hrPerms.canEdit}
          canDelete={hrPerms.canDirector}
          onChanged={reload}
        />
      ) : null}
      {tab === "delegations" ? (
        <AdminDelegationsPanel users={users} countryScope={selectedCountry} onChanged={reload} />
      ) : null}
      {tab === "marketing" ? <AdminMarketingPanel /> : null}
      {tab === "clients" ? <AdminCustomersPanel plans={plans} onChanged={reload} /> : null}
      {tab === "subscriptions" ? <AdminSubscriptionsPanel plans={plans} users={users} onChanged={reload} /> : null}
      {tab === "payments" ? <AdminPaymentsPanel onChanged={reload} /> : null}
      {tab === "plans" ? (
        <AdminPlansPanel plans={plans} subscriberStats={overview.subscribers_by_plan} onChanged={reload} />
      ) : null}
      {tab === "promotions" ? <AdminPromotionsPanel /> : null}
      {tab === "integrations" ? <AdminIntegrationsPanel /> : null}
      {tab === "scraping" ? <AdminScrapingPanel /> : null}
      {tab === "templates" ? <AdminTemplatesPanel /> : null}
      {tab === "errors" ? <AdminErrorCockpit /> : null}
      {tab === "audit" ? <AdminAuditPanel /> : null}
    </div>
  );
}
