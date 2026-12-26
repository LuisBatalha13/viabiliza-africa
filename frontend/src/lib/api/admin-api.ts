import { apiBlob, apiRequest, apiUpload, buildQuery } from "@/lib/api/http-client";
import type {
  AdminBillingOverview,
  AdminCustomer,
  AdminPayment,
  AdminPlan,
  AdminPromotionOverview,
  AdminUserSubscription,
  AuditTrailEntry,
  BudgetTemplate,
  IntegrationSetting,
  Paginated,
  ScrapingSource,
  SettingsOverview,
} from "@/lib/types/admin";

export type { SettingsOverview, AdminPlan as SubscriptionPlan } from "@/lib/types/admin";

export interface AccessLog {
  id: string;
  user_id: string;
  user_email: string;
  user_name: string;
  action: string;
  ip_address: string | null;
  user_agent: string | null;
  created_at: string;
}

export const adminApi = {
  billingOverview() {
    return apiRequest<AdminBillingOverview>("/admin/billing/overview", "GET");
  },

  settingsOverview() {
    return apiRequest<SettingsOverview>("/admin/settings/overview", "GET");
  },

  accessLogs(params?: {
    user_id?: string;
    action?: string;
    from_date?: string;
    to_date?: string;
    limit?: number;
    offset?: number;
  }) {
    return apiRequest<Paginated<AccessLog>>(`/admin/access-logs${buildQuery(params ?? {})}`, "GET");
  },

  listPlans(activeOnly = false) {
    return apiRequest<{ items: AdminPlan[]; total: number }>(
      `/admin/plans${buildQuery({ active_only: activeOnly ? "true" : undefined })}`,
      "GET",
    );
  },

  createPlan(payload: Partial<AdminPlan> & { code: string; name: string }) {
    return apiRequest<AdminPlan>("/admin/plans", "POST", payload);
  },

  updatePlan(planId: string, payload: Partial<AdminPlan>) {
    return apiRequest<AdminPlan>(`/admin/plans/${planId}`, "PATCH", payload);
  },

  deletePlan(planId: string) {
    return apiRequest<{ message: string }>(`/admin/plans/${planId}`, "DELETE");
  },

  listSubscriptions(params?: {
    user_id?: string;
    status?: string;
    limit?: number;
    offset?: number;
  }) {
    return apiRequest<Paginated<AdminUserSubscription>>(
      `/admin/subscriptions${buildQuery(params ?? {})}`,
      "GET",
    );
  },

  assignSubscription(payload: {
    user_id: string;
    plan_id: string;
    status?: string;
    ends_at?: string;
  }) {
    return apiRequest<AdminUserSubscription>("/admin/subscriptions", "POST", payload);
  },

  updateSubscription(subscriptionId: string, payload: { status: string }) {
    return apiRequest<AdminUserSubscription>(`/admin/subscriptions/${subscriptionId}`, "PATCH", payload);
  },

  listPayments(params?: { status?: string; user_id?: string; limit?: number; offset?: number }) {
    return apiRequest<Paginated<AdminPayment>>(`/admin/payments${buildQuery(params ?? {})}`, "GET");
  },

  listCustomers(params?: { limit?: number; offset?: number }) {
    return apiRequest<Paginated<AdminCustomer>>(
      `/admin/customers${buildQuery(params ?? {})}`,
      "GET",
    );
  },

  syncPlansCatalog() {
    return apiRequest<{ created: number; updated: number; items: AdminPlan[]; total: number }>(
      "/admin/plans/sync-catalog",
      "POST",
    );
  },

  getPricingPromotion() {
    return apiRequest<{ active: boolean; discount_pct?: number; ends_at?: string | null }>(
      "/admin/commercial/promotion",
      "GET",
    );
  },

  getPricingPromotionOverview() {
    return apiRequest<AdminPromotionOverview>("/admin/commercial/promotion/overview", "GET");
  },

  activatePricingPromotion(durationMonths: 3 | 4 | 5 | 6) {
    return apiRequest<AdminPromotionOverview>("/admin/commercial/promotion/activate", "POST", {
      duration_months: durationMonths,
    });
  },

  deactivatePricingPromotion() {
    return apiRequest<AdminPromotionOverview>("/admin/commercial/promotion/deactivate", "POST");
  },

  listScrapingSources() {
    return apiRequest<{ items: ScrapingSource[]; total: number }>("/admin/scraping-sources", "GET");
  },

  createScrapingSource(payload: {
    code: string;
    name: string;
    base_url: string;
    description?: string;
    country?: string;
    is_active?: boolean;
  }) {
    return apiRequest<ScrapingSource>("/admin/scraping-sources", "POST", payload);
  },

  updateScrapingSource(id: string, payload: Partial<ScrapingSource>) {
    return apiRequest<ScrapingSource>(`/admin/scraping-sources/${id}`, "PATCH", payload);
  },

  deleteScrapingSource(id: string) {
    return apiRequest<{ message: string }>(`/admin/scraping-sources/${id}`, "DELETE");
  },

  listIntegrations() {
    return apiRequest<{ items: IntegrationSetting[]; total: number }>("/admin/integrations", "GET");
  },

  updateIntegration(key: string, payload: { settings: Record<string, unknown>; is_active?: boolean }) {
    return apiRequest<IntegrationSetting>(`/admin/integrations/${key}`, "PATCH", payload);
  },

  testIntegration(key: string) {
    return apiRequest<{ success: boolean; message: string }>(`/admin/integrations/${key}/test`, "POST");
  },

  listBudgetTemplates() {
    return apiRequest<{ items: BudgetTemplate[]; total: number }>("/admin/budget-templates", "GET");
  },

  setDefaultTemplate(id: string) {
    return apiRequest<BudgetTemplate>(`/admin/budget-templates/${id}/set-default`, "POST");
  },

  deleteBudgetTemplate(id: string) {
    return apiRequest<{ message: string }>(`/admin/budget-templates/${id}`, "DELETE");
  },

  auditTrail(params?: {
    limit?: number;
    offset?: number;
    project_id?: string;
    entity_type?: string;
    action?: string;
  }) {
    return apiRequest<Paginated<AuditTrailEntry>>(`/admin/audit-trail${buildQuery(params ?? {})}`, "GET");
  },

  errorTelemetry(params?: {
    status?: string;
    module?: string;
    severity?: string;
    search?: string;
    limit?: number;
    offset?: number;
  }) {
    return apiRequest<ErrorTelemetryResponse>(`/admin/error-telemetry${buildQuery(params ?? {})}`, "GET");
  },

  updateErrorTelemetry(errorId: string, payload: { status: "open" | "resolved" | "ignored"; resolution_note?: string }) {
    return apiRequest<{ item: SystemErrorEvent }>(`/admin/error-telemetry/${errorId}`, "PATCH", payload);
  },

  priceObservatoryOverview(params?: { country?: string; status?: string; source_id?: string; limit?: number }) {
    return apiRequest<{
      available: boolean;
      summary: {
        raw_total: number;
        validated_total: number;
        quarantined_total: number;
        canonical_aggregates_total: number;
      };
      raw_observations: Array<{
        observation_hash: string;
        source_id: string;
        country: string;
        category: string;
        raw_name: string;
        observation_date: string;
        currency: string;
        raw_price: number;
        base_unit: string;
        unit_price_local: number;
        unit_price_usd: number;
        quality_class: string;
        validation_status: string;
        quarantine_reason?: string | null;
      }>;
      canonical_aggregates: Array<{
        country: string;
        category: string;
        normalized_key: string;
        base_unit: string;
        period_month: string;
        n_obs: number;
        median_price_usd: number;
        p25_price_usd: number;
        p75_price_usd: number;
        median_price_local: number;
        currency: string;
        quality_class: string;
        suppressed_k5: boolean;
      }>;
      integrations: Record<string, boolean>;
      supported_apify_countries: string[];
    }>(`/admin/price-observatory/overview${buildQuery(params ?? {})}`, "GET");
  },

  collectPriceObservatory(payload: {
    provider: "apify_jumia" | "reef_api";
    engine?: "jumia" | "takealot" | "shoprite" | "checkers" | "jiji" | "alibaba";
    country: string;
    query: string;
    max_items?: number;
    endpoint_path?: string;
  }) {
    return apiRequest<{
      ok: boolean;
      provider?: string;
      country?: string;
      query?: string;
      stats?: Record<string, number>;
      inserted_raw?: number;
      canonical_upserted?: number;
      error?: string;
      detail?: string;
    }>("/admin/price-observatory/collect", "POST", payload);
  },

  runPriceObservatoryBasket(payload: {
    macro_sector?: string;
    engine?: string;
    country?: string;
    max_queries?: number;
    offset?: number;
    max_items_per_query?: number;
  }) {
    return apiRequest<{
      ok: boolean;
      pool_total?: number;
      offset?: number;
      queries_run?: number;
      next_offset?: number | null;
      credits_est_used?: number;
      totals?: {
        raw_total: number;
        inserted_raw: number;
        quarantined_total: number;
        canonical_upserted: number;
      };
      per_query?: Array<{
        macro_sector: string;
        engine: string;
        country: string;
        query: string;
        hs_code: string;
        ok: boolean;
        inserted_raw?: number;
        error?: string;
      }>;
      error?: string;
    }>("/admin/price-observatory/run-basket", "POST", payload);
  },

  priceObservatoryCoverage() {
    return apiRequest<{
      total_observations: number;
      canonical_total: number;
      quarantined_total: number;
      target_goal: number;
      progress_pct: number;
      by_macro_sector: {
        primary: number;
        secondary: number;
        tertiary: number;
        quaternary: number;
        unclassified: number;
      };
      countries_covered: number;
      by_country: Array<{ country: string; count: number }>;
    }>("/admin/price-observatory/coverage", "GET");
  },

  downloadPriceObservatoryTemplate() {
    return apiBlob("/admin/price-observatory/template.csv");
  },

  importPriceObservatoryBulk(
    file: File,
    opts: { country?: string; currency?: string; macro_sector?: string; quality_class?: string; evidence_level?: string },
  ) {
    const fd = new FormData();
    fd.append("file", file);
    if (opts.country) fd.append("country", opts.country);
    if (opts.currency) fd.append("currency", opts.currency);
    if (opts.macro_sector) fd.append("macro_sector", opts.macro_sector);
    if (opts.quality_class) fd.append("quality_class", opts.quality_class);
    if (opts.evidence_level) fd.append("evidence_level", opts.evidence_level);
    return apiUpload<{
      ok: boolean;
      filename: string;
      rows_read: number;
      skipped_invalid: number;
      deduped_count: number;
      canonical_count: number;
      quarantined_count: number;
      inserted_raw: number;
      canonical_upserted: number;
    }>("/admin/price-observatory/import-bulk", fd);
  },

  syncWorldBankIcpD1() {
    return apiRequest<{
      ok: boolean;
      provider?: string;
      quality_class?: string;
      evidence_level?: string;
      countries_covered?: number;
      inserted_raw?: number;
      canonical_upserted?: number;
    }>("/admin/price-observatory/sync-wb-icp", "POST");
  },

  marketingOverview() {
    return apiRequest<MarketingOverview>("/admin/marketing/overview", "GET");
  },

  listMarketingContacts(params?: {
    category?: string;
    country?: string;
    status?: string;
    summit_only?: boolean;
    search?: string;
    limit?: number;
    offset?: number;
  }) {
    return apiRequest<{ items: MarketingContact[]; total: number; migration_required?: boolean }>(
      `/admin/marketing/contacts${buildQuery({
        ...params,
        summit_only: params?.summit_only ? "true" : undefined,
      })}`,
      "GET",
    );
  },

  createMarketingContact(payload: Partial<MarketingContact> & { email: string; full_name: string }) {
    return apiRequest<{ item: MarketingContact }>("/admin/marketing/contacts", "POST", payload);
  },

  updateMarketingContact(contactId: string, payload: Partial<MarketingContact>) {
    return apiRequest<{ item: MarketingContact }>(`/admin/marketing/contacts/${contactId}`, "PATCH", payload);
  },

  deleteMarketingContact(contactId: string) {
    return apiRequest<{ deleted: boolean }>(`/admin/marketing/contacts/${contactId}`, "DELETE");
  },

  syncPlatformUsersToMarketing() {
    return apiRequest<{ synced: number; total_users_scanned: number }>(
      "/admin/marketing/contacts/sync-users",
      "POST",
    );
  },

  listMarketingCampaigns(params?: { limit?: number; offset?: number }) {
    return apiRequest<{ items: MarketingCampaign[]; total: number; migration_required?: boolean }>(
      `/admin/marketing/campaigns${buildQuery(params ?? {})}`,
      "GET",
    );
  },

  sendMarketingCampaign(payload: {
    title?: string;
    subject: string;
    body_markdown: string;
    language: "pt" | "en" | "fr";
    segment_category?: string;
    segment_country?: string;
    summit_only?: boolean;
    custom_emails?: string[];
    cta_label?: string;
    cta_url?: string;
  }) {
    return apiRequest<{
      campaign: MarketingCampaign;
      summary: {
        recipients_total: number;
        sent_count: number;
        simulated_count: number;
        failed_count: number;
        status: string;
      };
    }>("/admin/marketing/campaigns/send", "POST", payload);
  },
};

export interface MarketingContact {
  id: string;
  email: string;
  full_name: string;
  organization?: string | null;
  role_title?: string | null;
  country: string;
  phone?: string | null;
  category:
    | "government"
    | "university"
    | "investor"
    | "bank"
    | "dfi"
    | "enterprise"
    | "promoter"
    | "media"
    | "other";
  summit_track?: string | null;
  summit_interest: boolean;
  preferred_language: "pt" | "en" | "fr";
  source: string;
  status: "active" | "unsubscribed" | "bounced";
  tags: string[];
  notes?: string | null;
  last_contacted_at?: string | null;
  created_at: string;
}

export interface MarketingCampaign {
  id: string;
  title: string;
  subject: string;
  language: "pt" | "en" | "fr";
  segment_category: string;
  segment_country: string;
  summit_only: boolean;
  body_markdown: string;
  cta_label?: string | null;
  cta_url?: string | null;
  recipients_total: number;
  sent_count: number;
  failed_count: number;
  status: string;
  sent_at?: string | null;
  created_at: string;
}

export interface MarketingOverview {
  migration_required?: boolean;
  platform_kpis: {
    users_total: number;
    active_users: number;
    projects_total: number;
    geo_mapped_projects: number;
    reports_generated: number;
    active_subscriptions: number;
    countries_with_projects: number;
    projects_by_country: Array<{ country: string; count: number }>;
  };
  crm_kpis: {
    contacts_total: number;
    active_contacts: number;
    summit_leads_total: number;
    summit_countries_represented: number;
    campaigns_total: number;
    emails_sent_total: number;
    emails_failed_total: number;
    contacts_by_category: Record<string, number>;
  };
  summit_2028_targets: {
    participants_target: number;
    participants_registered: number;
    countries_target: number;
    countries_reached: number;
    universities_target: number;
    universities_reached: number;
    investors_target: number;
    investors_reached: number;
    banks_target: number;
    banks_reached: number;
    dfis_target: number;
    dfis_reached: number;
    enterprises_target: number;
    enterprises_reached: number;
    projects_target: number;
    projects_prepared: number;
  };
}

export interface SystemErrorEvent {
  id: string;
  created_at: string;
  user_id?: string | null;
  user_email?: string | null;
  user_name?: string | null;
  user_role?: string | null;
  project_id?: string | null;
  module: string;
  error_category: string;
  severity: "critical" | "high" | "medium" | "low" | string;
  http_status?: number | null;
  http_method?: string | null;
  endpoint?: string | null;
  error_code?: string | null;
  error_message: string;
  error_details?: Record<string, unknown>;
  stack_excerpt?: string | null;
  root_cause_pt: string;
  suggested_fix_pt: string;
  client_message_pt: string;
  status: "open" | "resolved" | "ignored";
  resolved_at?: string | null;
  resolved_by?: string | null;
  resolution_note?: string | null;
}

export interface ErrorTelemetryResponse {
  items: SystemErrorEvent[];
  total: number;
  summary: {
    open_count: number;
    critical_high_open: number;
    reports_open: number;
    today_count: number;
    open_by_module: Record<string, number>;
  };
}
