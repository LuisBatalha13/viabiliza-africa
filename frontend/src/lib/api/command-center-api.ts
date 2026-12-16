import { apiBlob, apiRequest, apiUpload, buildQuery } from "@/lib/api/http-client";
import type {
  AdminDepartmentId,
  AdminScopeSummary,
  AdminStaffAssignment,
} from "@/lib/types/auth";
import type { InstitutionalPartnership, PartnerPriorityTier } from "@/lib/api/partnerships-api";

export type AgendaConfirmationStatus =
  | "planned"
  | "awaiting_confirmation"
  | "confirmed"
  | "unconfirmed"
  | "completed"
  | "cancelled";

export interface InstitutionalAgendaEvent {
  id: string;
  partnership_id?: string | null;
  country: string;
  department: AdminDepartmentId | string;
  institution_acronym?: string | null;
  institution_name: string;
  title: string;
  objective?: string | null;
  period_label?: string | null;
  start_date: string;
  end_date: string;
  meeting_datetime?: string | null;
  location_or_link?: string | null;
  confirmation_status: AgendaConfirmationStatus;
  confirmed_by_name?: string | null;
  confirmed_at?: string | null;
  confirmation_note?: string | null;
  is_opening_priority: boolean;
  priority_tier: PartnerPriorityTier;
  alert_days_before: number;
  import_batch_id?: string | null;
  days_until?: number;
  urgency?: "overdue_unconfirmed" | "urgent_48h" | "upcoming_lead" | "window";
}

export interface InternalFinanceEntry {
  id: string;
  country: string;
  entry_type: "expense" | "revenue_adjustment";
  category:
    | "hosting"
    | "ai_licenses"
    | "internet"
    | "water_energy"
    | "rent"
    | "payroll"
    | "travel_events"
    | "taxes"
    | "software"
    | "misc";
  vendor_name: string;
  description: string;
  cost_center: string;
  amount: number;
  currency: string;
  amount_usd: number;
  due_date: string;
  paid_date?: string | null;
  status: "pending" | "approved" | "paid" | "cancelled";
  payment_reference?: string | null;
  has_receipt?: boolean;
  notes?: string | null;
  created_at?: string;
}

export interface InternalHrStaff {
  id: string;
  country: string;
  full_name: string;
  email: string;
  phone?: string | null;
  department: AdminDepartmentId | string;
  role_title: string;
  contract_type: "full_time" | "part_time" | "consultant" | "internship" | "summit_committee";
  monthly_salary: number;
  currency: string;
  salary_usd: number;
  start_date: string;
  status: "active" | "on_leave" | "terminated";
  user_id?: string | null;
  notes?: string | null;
}

export interface CommandCenterCatalog {
  departments: Array<{ id: AdminDepartmentId; label_pt: string; label_en: string; label_fr: string }>;
  finance_categories: Array<{ id: string; label_pt: string; label_en: string; label_fr: string }>;
  agenda_statuses: AgendaConfirmationStatus[];
  priority_tiers: PartnerPriorityTier[];
  countries: Array<{
    code: string;
    name_pt: string;
    name_en: string;
    name_fr: string;
    currency: string;
  }>;
}

export interface CommandCenterOverview {
  migration_required?: boolean;
  country: string;
  allowed_countries: string[];
  partnerships: {
    total: number;
    by_status: Record<string, number>;
    active_feed_count: number;
  };
  agenda: {
    total: number;
    by_confirmation: Record<string, number>;
    confirmed_count: number;
    unconfirmed_count: number;
    upcoming_alerts: InstitutionalAgendaEvent[];
  };
  internal_finance: {
    paid_expenses_usd: number;
    approved_expenses_usd: number;
    pending_expenses_usd: number;
    revenue_adjustments_usd: number;
    by_category_usd: Record<string, number>;
    count: number;
  };
  hr: {
    active_headcount: number;
    total_records: number;
    monthly_payroll_usd: number;
    by_country: Record<string, number>;
  };
}

export const commandCenterApi = {
  getMyScope() {
    return apiRequest<AdminScopeSummary & { catalog: CommandCenterCatalog }>(
      "/admin/command/my-scope",
      "GET",
    );
  },

  getOverview(country?: string) {
    return apiRequest<CommandCenterOverview>(
      `/admin/command/overview${buildQuery({ country })}`,
      "GET",
    );
  },

  // ── Agenda & Gantt Institucional ──
  listAgenda(params?: {
    country?: string;
    department?: string;
    confirmation_status?: string;
    partner_status?: string;
    search?: string;
  }) {
    return apiRequest<{
      migration_required?: boolean;
      events: InstitutionalAgendaEvent[];
      partnerships: InstitutionalPartnership[];
      alerts: InstitutionalAgendaEvent[];
      total: number;
    }>(`/admin/command/agenda${buildQuery(params ?? {})}`, "GET");
  },

  createEvent(payload: Partial<InstitutionalAgendaEvent> & {
    institution_name: string;
    title: string;
    start_date: string;
  }) {
    return apiRequest<{ event: InstitutionalAgendaEvent }>("/admin/command/agenda", "POST", payload);
  },

  updateEvent(eventId: string, patch: Partial<InstitutionalAgendaEvent>) {
    return apiRequest<{ event: InstitutionalAgendaEvent }>(
      `/admin/command/agenda/${eventId}`,
      "PATCH",
      patch,
    );
  },

  confirmEvent(
    eventId: string,
    payload?: { note?: string; meeting_datetime?: string; location_or_link?: string },
  ) {
    return apiRequest<{ event: InstitutionalAgendaEvent }>(
      `/admin/command/agenda/${eventId}/confirm`,
      "POST",
      payload ?? {},
    );
  },

  unconfirmEvent(eventId: string, payload?: { note?: string }) {
    return apiRequest<{ event: InstitutionalAgendaEvent }>(
      `/admin/command/agenda/${eventId}/unconfirm`,
      "POST",
      payload ?? {},
    );
  },

  deleteEvent(eventId: string) {
    return apiRequest<{ deleted: boolean }>(`/admin/command/agenda/${eventId}`, "DELETE");
  },

  listAlerts(country?: string, days = 14) {
    return apiRequest<{ items: InstitutionalAgendaEvent[]; total: number }>(
      `/admin/command/agenda/alerts${buildQuery({ country, days })}`,
      "GET",
    );
  },

  async downloadAgendaTemplate(country = "AO") {
    const { blob, filename } = await apiBlob(
      `/admin/command/agenda/template-xlsx${buildQuery({ country })}`,
    );
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename || `viabiliza_agenda_${country}.xlsx`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  importAgendaXlsx(file: File, country = "AO") {
    const fd = new FormData();
    fd.append("file", file);
    return apiUpload<{
      imported_count: number;
      import_batch_id: string;
      items: InstitutionalAgendaEvent[];
    }>(`/admin/command/agenda/import-xlsx${buildQuery({ country })}`, fd, "POST");
  },

  seedAngola2027() {
    return apiRequest<{ migration_required?: boolean; institutions_added: number; events_added: number }>(
      "/admin/command/agenda/seed-2027",
      "POST",
      {},
    );
  },

  // ── Delegações por Direcção & País ──
  listDelegations() {
    return apiRequest<{ items: AdminStaffAssignment[]; total: number; migration_required?: boolean }>(
      "/admin/command/delegations",
      "GET",
    );
  },

  upsertDelegation(payload: {
    user_id: string;
    department: AdminDepartmentId;
    country_scope: string[];
    access_level: "viewer" | "operator" | "director";
    job_title?: string;
    is_active?: boolean;
    notes?: string;
  }) {
    return apiRequest<{ assignment: AdminStaffAssignment }>(
      "/admin/command/delegations",
      "POST",
      payload,
    );
  },

  deleteDelegation(assignmentId: string) {
    return apiRequest<{ deleted: boolean }>(`/admin/command/delegations/${assignmentId}`, "DELETE");
  },

  // ── Finanças & Contabilidade Interna ──
  listFinance(params?: { country?: string; category?: string; status?: string }) {
    return apiRequest<{
      migration_required?: boolean;
      items: InternalFinanceEntry[];
      summary: CommandCenterOverview["internal_finance"];
    }>(`/admin/command/finance${buildQuery(params ?? {})}`, "GET");
  },

  createFinance(payload: Partial<InternalFinanceEntry> & {
    vendor_name: string;
    description: string;
    amount: number;
  }) {
    return apiRequest<{ entry: InternalFinanceEntry }>("/admin/command/finance", "POST", payload);
  },

  updateFinance(entryId: string, patch: Partial<InternalFinanceEntry>) {
    return apiRequest<{ entry: InternalFinanceEntry }>(
      `/admin/command/finance/${entryId}`,
      "PATCH",
      patch,
    );
  },

  approveFinance(entryId: string) {
    return apiRequest<{ entry: InternalFinanceEntry }>(
      `/admin/command/finance/${entryId}/approve`,
      "POST",
      {},
    );
  },

  markFinancePaid(entryId: string, payload?: { paid_date?: string; payment_reference?: string }) {
    return apiRequest<{ entry: InternalFinanceEntry }>(
      `/admin/command/finance/${entryId}/mark-paid`,
      "POST",
      payload ?? {},
    );
  },

  deleteFinance(entryId: string) {
    return apiRequest<{ deleted: boolean }>(`/admin/command/finance/${entryId}`, "DELETE");
  },

  // ── Recursos Humanos Multi-País ──
  listHrStaff(params?: { country?: string; department?: string; status?: string }) {
    return apiRequest<{
      migration_required?: boolean;
      items: InternalHrStaff[];
      summary: CommandCenterOverview["hr"];
    }>(`/admin/command/hr${buildQuery(params ?? {})}`, "GET");
  },

  createHrStaff(payload: Partial<InternalHrStaff> & {
    full_name: string;
    email: string;
    role_title: string;
  }) {
    return apiRequest<{ staff: InternalHrStaff }>("/admin/command/hr", "POST", payload);
  },

  updateHrStaff(staffId: string, patch: Partial<InternalHrStaff>) {
    return apiRequest<{ staff: InternalHrStaff }>(
      `/admin/command/hr/${staffId}`,
      "PATCH",
      patch,
    );
  },

  deleteHrStaff(staffId: string) {
    return apiRequest<{ deleted: boolean }>(`/admin/command/hr/${staffId}`, "DELETE");
  },
};
