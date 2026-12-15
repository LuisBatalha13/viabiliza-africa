import { tokenStore } from "@/lib/auth/token-store";
import { ApiError } from "@/lib/api/http-client";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL?.trim() || "/api/v1";
const SUMMIT_TOKEN_KEY = "va_summit_token";

export type SummitRole =
  | "executive_director"
  | "delegate_operations"
  | "investment_committee"
  | "partnerships_sponsors"
  | "academic_observatory";

export type SummitPermission =
  | "manage_team"
  | "manage_delegates"
  | "evaluate_projects"
  | "manage_sponsors"
  | "manage_budget"
  | "manage_datarooms"
  | "view_analytics";

export interface SummitActor {
  actor_type: "summit_member" | "platform_admin";
  id: string;
  email: string;
  full_name: string;
  summit_role: SummitRole;
  permissions: SummitPermission[];
  assigned_tracks: string[];
}

export interface SummitTeamMember {
  id: string;
  email: string;
  full_name: string;
  summit_role: SummitRole;
  permissions: SummitPermission[];
  department?: string | null;
  assigned_tracks: string[];
  country: string;
  is_active: boolean;
  last_login_at?: string | null;
  created_at: string;
}

export interface SummitRegistration {
  id: string;
  badge_code: string;
  full_name: string;
  email: string;
  organization?: string | null;
  role_title?: string | null;
  country: string;
  phone?: string | null;
  stakeholder_category: string;
  pass_type: string;
  summit_track: string;
  preferred_language: "pt" | "en" | "fr";
  fee_usd: number;
  fee_waived: boolean;
  payment_status: "pending" | "paid" | "waived" | "cancelled";
  registration_status: "pending" | "approved" | "checked_in" | "rejected";
  notes?: string | null;
  created_at: string;
}

export interface SummitProjectSubmission {
  id: string;
  submission_code: string;
  project_title: string;
  promoter_name: string;
  promoter_email: string;
  organization?: string | null;
  country: string;
  sector: string;
  summit_track: string;
  capex_usd: number;
  funding_sought_usd: number;
  jobs_estimated: number;
  pipeline_phase: string;
  score_financial_25: number;
  score_technical_15: number;
  score_market_15: number;
  score_employment_15: number;
  score_regional_10: number;
  score_esg_10: number;
  score_governance_10: number;
  weighted_score: number;
  maturity_category: "A" | "B" | "C";
  dataroom_url?: string | null;
  pitch_slot?: string | null;
  mou_committed_usd: number;
  committee_notes?: string | null;
  summary_description?: string | null;
  created_at: string;
}

export interface SummitSponsor {
  id: string;
  organization_name: string;
  contact_name?: string | null;
  contact_email: string;
  country: string;
  tier: string;
  pledged_usd: number;
  paid_usd: number;
  stand_code?: string | null;
  status: "prospect" | "negotiation" | "confirmed" | "paid" | "cancelled";
  notes?: string | null;
  created_at: string;
}

export interface SummitDashboardResponse {
  migration_required?: boolean;
  actor: SummitActor;
  kpis: {
    delegates_total: number;
    delegates_approved: number;
    delegates_checked_in: number;
    countries_represented: number;
    projects_total: number;
    projects_cat_a: number;
    projects_cat_b: number;
    projects_cat_c: number;
    pipeline_capex_usd: number;
    mou_committed_usd: number;
    sponsors_count: number;
    sponsors_pledged_usd: number;
    sponsors_paid_usd: number;
    tickets_collected_usd: number;
    total_revenue_realized_usd: number;
    team_members_count: number;
  };
  pilot_budget: {
    base_expenses_usd: number;
    projected_revenue_usd: number;
    projected_surplus_usd: number;
    projected_margin_pct: number;
    expense_blocks: Array<{ key: string; label_pt: string; usd: number }>;
    revenue_targets: Array<{ key: string; label_pt: string; usd: number }>;
    multi_year_goals: Array<{
      year: string;
      participants: number;
      projects: number;
      pipeline_usd_m: number;
      mobilized_usd_m: string;
    }>;
  };
  role_definitions: Record<
    string,
    { label_pt: string; label_en: string; label_fr: string; permissions: SummitPermission[] }
  >;
}

export function getStoredSummitToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(SUMMIT_TOKEN_KEY);
}

export function storeSummitToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (!token) {
    window.localStorage.removeItem(SUMMIT_TOKEN_KEY);
  } else {
    window.localStorage.setItem(SUMMIT_TOKEN_KEY, token);
  }
}

async function summitRequest<T>(
  path: string,
  method: "GET" | "POST" | "PATCH" = "GET",
  body?: unknown,
  withAuth = true,
): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (withAuth) {
    const summitToken = getStoredSummitToken();
    if (summitToken) {
      headers["X-Summit-Token"] = summitToken;
    }
    const saasToken = tokenStore.getAccessToken();
    if (saasToken) {
      headers["Authorization"] = `Bearer ${saasToken}`;
    }
  }
  const resp = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const msg =
      (data as { error?: { message?: string } })?.error?.message ||
      `Erro HTTP ${resp.status}`;
    throw new ApiError(msg, resp.status);
  }
  return data as T;
}

export const summitApi = {
  charter() {
    return summitRequest<{
      event_name: string;
      slogan: string;
      candidate_hosts: string[];
      role_definitions: SummitDashboardResponse["role_definitions"];
      pilot_budget: SummitDashboardResponse["pilot_budget"];
      partnership_programs?: Array<{
        id: string;
        partner_type: string;
        acronym: string;
        title_pt: string;
        title_en: string;
        title_fr: string;
        summary_pt: string;
        summary_en: string;
        summary_fr: string;
        revenue_split: string;
      }>;
      public_kpis: {
        delegates_total: number;
        countries_represented: number;
        projects_total: number;
        pipeline_capex_usd: number;
        sponsors_count: number;
        partners_count?: number;
      };
    }>("/summit/charter", "GET", undefined, false);
  },

  login(payload: { email: string; password: string }) {
    return summitRequest<{ summit_token: string; member: SummitTeamMember }>(
      "/summit/auth/login",
      "POST",
      payload,
      false,
    );
  },

  publicRegister(payload: Partial<SummitRegistration> & { full_name: string; email: string }) {
    return summitRequest<{ item: SummitRegistration }>("/summit/public/register", "POST", payload, false);
  },

  publicSubmitProject(
    payload: Partial<SummitProjectSubmission> & {
      project_title: string;
      promoter_name: string;
      promoter_email: string;
    },
  ) {
    return summitRequest<{ item: SummitProjectSubmission }>(
      "/summit/public/submit-project",
      "POST",
      payload,
      false,
    );
  },

  publicApplySponsor(
    payload: Partial<SummitSponsor> & { organization_name: string; contact_email: string },
  ) {
    return summitRequest<{ item: SummitSponsor }>("/summit/public/apply-sponsor", "POST", payload, false);
  },

  dashboard() {
    return summitRequest<SummitDashboardResponse>("/summit/dashboard", "GET", undefined, true);
  },

  listRegistrations(params?: { status?: string; category?: string; search?: string }) {
    const sp = new URLSearchParams();
    if (params?.status) sp.set("status", params.status);
    if (params?.category) sp.set("category", params.category);
    if (params?.search) sp.set("search", params.search);
    const qs = sp.toString();
    return summitRequest<{ items: SummitRegistration[]; total: number }>(
      `/summit/registrations${qs ? `?${qs}` : ""}`,
      "GET",
      undefined,
      true,
    );
  },

  updateRegistration(id: string, payload: Partial<SummitRegistration>) {
    return summitRequest<{ item: SummitRegistration }>(`/summit/registrations/${id}`, "PATCH", payload, true);
  },

  listProjects(params?: { category?: string; phase?: string; track?: string }) {
    const sp = new URLSearchParams();
    if (params?.category) sp.set("category", params.category);
    if (params?.phase) sp.set("phase", params.phase);
    if (params?.track) sp.set("track", params.track);
    const qs = sp.toString();
    return summitRequest<{ items: SummitProjectSubmission[]; total: number }>(
      `/summit/projects${qs ? `?${qs}` : ""}`,
      "GET",
      undefined,
      true,
    );
  },

  evaluateProject(id: string, payload: Partial<SummitProjectSubmission>) {
    return summitRequest<{ item: SummitProjectSubmission }>(
      `/summit/projects/${id}/evaluate`,
      "PATCH",
      payload,
      true,
    );
  },

  listSponsors() {
    return summitRequest<{ items: SummitSponsor[]; total: number }>("/summit/sponsors", "GET", undefined, true);
  },

  updateSponsor(id: string, payload: Partial<SummitSponsor>) {
    return summitRequest<{ item: SummitSponsor }>(`/summit/sponsors/${id}`, "PATCH", payload, true);
  },

  listTeam() {
    return summitRequest<{ items: SummitTeamMember[]; total: number; migration_required?: boolean }>(
      "/summit/team",
      "GET",
      undefined,
      true,
    );
  },

  createTeamMember(payload: {
    email: string;
    full_name: string;
    password: string;
    summit_role: SummitRole;
    permissions?: SummitPermission[];
    department?: string;
    country?: string;
    assigned_tracks?: string[];
  }) {
    return summitRequest<{ item: SummitTeamMember }>("/summit/team", "POST", payload, true);
  },

  updateTeamMember(
    id: string,
    payload: Partial<SummitTeamMember> & { password?: string },
  ) {
    return summitRequest<{ item: SummitTeamMember }>(`/summit/team/${id}`, "PATCH", payload, true);
  },
};
