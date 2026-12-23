import { apiBlob, apiBlobPost, apiRequest, apiUpload, buildQuery } from "@/lib/api/http-client";
import type {
  BankBranchesResponse,
  BankDiscountRate,
  CompanyNifLookup,
  CreateProjectPayload,
  ExtractedCompanyFields,
  GeocodeResult,
  AngolaValidationResult,
  MunicipalitiesResponse,
  PaginatedProjects,
  Project,
  ProjectMetadata,
  ProjectShare,
  UpdateProjectPayload,
} from "@/lib/types/project";

interface ProjectDetailResponse {
  project: Project;
  shares: ProjectShare[];
}

const metadataRequests = new Map<string, Promise<ProjectMetadata>>();
const inflightListRequests = new Map<string, Promise<PaginatedProjects>>();

export function resetProjectsApiCaches() {
  inflightListRequests.clear();
  metadataRequests.clear();
}

export interface BulkShareResult {
  total_requested: number;
  shared_count: number;
  pending_invites_count: number;
  skipped_count: number;
  error_count: number;
  shared: ProjectShare[];
  pending_invites: Array<{ email: string; message?: string; expires_at?: string }>;
  skipped: Array<{ email: string; reason: string }>;
  errors: Array<{ email: string; error: string }>;
}

export const projectsApi = {
  metadata(lang?: string) {
    const code = (lang || "pt").trim().toLowerCase();
    const existing = metadataRequests.get(code);
    if (existing) return existing;
    const req = apiRequest<ProjectMetadata>(
      `/projects/metadata${buildQuery({ lang: code })}`,
      "GET",
    ).catch((err) => {
      metadataRequests.delete(code);
      throw err;
    });
    metadataRequests.set(code, req);
    return req;
  },

  municipalities(province: string) {
    return apiRequest<MunicipalitiesResponse>(
      `/projects/metadata/municipalities${buildQuery({ province })}`,
      "GET",
    );
  },

  geocode(payload: {
    country?: string;
    province?: string;
    municipality?: string;
    address?: string;
    include_telemetry?: boolean;
  }) {
    return apiRequest<GeocodeResult>("/projects/geocode", "POST", payload);
  },

  validateBi(bi: string) {
    return apiRequest<AngolaValidationResult>(
      `/validate/bi/${encodeURIComponent(bi)}`,
      "GET",
    );
  },

  validatePhone(phone: string, optional = false) {
    return apiRequest<AngolaValidationResult>(
      `/validate/phone/${encodeURIComponent(phone)}${optional ? "?optional=true" : ""}`,
      "GET",
    );
  },

  list(params?: {
    status?: string;
    country?: string;
    sector?: string;
    search?: string;
    limit?: number;
    offset?: number;
  }) {
    const query = buildQuery(params ?? {});
    const cacheKey = query || "default";
    const existing = inflightListRequests.get(cacheKey);
    if (existing) return existing;

    const request = apiRequest<PaginatedProjects>(`/projects${query}`, "GET").finally(() => {
      inflightListRequests.delete(cacheKey);
    });
    inflightListRequests.set(cacheKey, request);
    return request;
  },

  get(id: string) {
    return apiRequest<ProjectDetailResponse>(`/projects/${id}`, "GET").then((data) => data.project);
  },

  create(payload: CreateProjectPayload) {
    return apiRequest<Project>("/projects", "POST", payload);
  },

  update(id: string, payload: UpdateProjectPayload) {
    return apiRequest<Project>(`/projects/${id}`, "PATCH", payload);
  },

  delete(id: string) {
    return apiRequest<{ message: string }>(`/projects/${id}`, "DELETE");
  },

  listShares(id: string) {
    return apiRequest<{ items: ProjectShare[]; total: number }>(`/projects/${id}/shares`, "GET");
  },

  share(id: string, userEmail: string, permission = "view") {
    return apiRequest<
      ProjectShare | {
        pending_invite: boolean;
        invite_email?: string;
        message?: string;
        expires_at?: string;
      }
    >(`/projects/${id}/shares`, "POST", {
      user_email: userEmail,
      permission,
    });
  },

  bulkShare(id: string, emails: string[], permission = "view", jobTitle?: string) {
    return apiRequest<BulkShareResult>(`/projects/${id}/shares/bulk`, "POST", {
      emails,
      permission,
      ...(jobTitle ? { job_title: jobTitle } : {}),
    });
  },

  removeShare(projectId: string, userId: string) {
    return apiRequest<{ message: string }>(`/projects/${projectId}/shares/${userId}`, "DELETE");
  },

  lookupNif(nif: string) {
    return apiRequest<CompanyNifLookup>(`/companies/nif/${encodeURIComponent(nif)}`, "GET");
  },

  extractCompanyDocument(file: File) {
    const formData = new FormData();
    formData.append("file", file);
    return apiUpload<{ extracted: ExtractedCompanyFields; filename: string }>(
      "/companies/extract-document",
      formData,
    );
  },

  generateProforma(params: {
    sector?: string;
    target_budget?: number;
    client_name?: string;
    client_tax_id?: string;
    client_address?: string;
    supplier_name?: string;
    supplier_nif?: string;
    custom_items?: Array<{
      description: string;
      quantity: number;
      unit_price: number;
      unit?: string;
    }>;
    tax_exempt?: boolean;
  }) {
    return apiRequest<{
      invoice_number: string;
      issue_date: string;
      due_date: string;
      validity_days: number;
      supplier: {
        name: string;
        nif: string;
        address: string;
        phone: string;
        email: string;
        bank_name: string;
        iban: string;
        swift: string;
      };
      client: {
        name: string;
        tax_id: string;
        address: string;
      };
      items: Array<{
        ref: string;
        description: string;
        quantity: number;
        unit: string;
        unit_price: number;
        total_price: number;
      }>;
      subtotal: number;
      tax_rate: number;
      tax_amount: number;
      total_amount: number;
      tax_note: string;
      commercial_terms: string[];
      raw_text: string;
      html: string;
      extracted: ExtractedCompanyFields;
    }>("/companies/generate-proforma", "POST", params);
  },

  downloadProformaPdf(payload: { proforma_data?: Record<string, unknown>; invoice_number?: string } | Record<string, unknown>) {
    return apiBlobPost("/companies/proforma/download-pdf", payload);
  },

  generateStrategicInsights(projectId: string) {
    return apiRequest<{
      project_id: string;
      generated_at: string;
      mission: string;
      vision: string;
      core_values: string[];
      swot_analysis: Record<string, string[]>;
      risk_register: Array<Record<string, string>>;
      aipex_incentives: Array<Record<string, string>>;
    }>(`/projects/${projectId}/strategic-insights`, "POST", {});
  },

  getSectorProfile(projectId: string, lang: string = "pt") {
    return apiRequest<import("@/lib/types/sector-profile").SectorProfile>(
      `/projects/${projectId}/sector-profile${buildQuery({ lang })}`,
      "GET",
    );
  },

  getSectorTemplate(sector: string, opts?: { currency?: string; lang?: string; country?: string }) {
    return apiRequest<import("@/lib/types/sector-profile").OperationalTemplateSpec>(
      `/projects/sector-templates/${encodeURIComponent(sector)}${buildQuery({
        currency: opts?.currency,
        lang: opts?.lang,
        country: opts?.country,
      })}`,
      "GET",
    );
  },

  getBankableDossier(projectId: string) {
    return apiRequest<import("@/lib/types/project").BankableDossierResponse>(
      `/projects/${projectId}/bankable-dossier`,
      "GET",
    );
  },

  updateBankableDossier(
    projectId: string,
    dossier: Partial<import("@/lib/types/project").BankableDossierData>,
  ) {
    return apiRequest<import("@/lib/types/project").BankableDossierResponse>(
      `/projects/${projectId}/bankable-dossier`,
      "PUT",
      { dossier },
    );
  },

  getBankDiscountRate(bankCode: string, sector?: string) {
    return apiRequest<BankDiscountRate>(
      `/banks/${bankCode}/discount-rate${buildQuery({ sector })}`,
      "GET",
    );
  },

  getBankBranches(bankCode: string, province?: string) {
    return apiRequest<BankBranchesResponse>(
      `/banks/${bankCode}/branches${buildQuery({ province })}`,
      "GET",
    );
  },

  getBillingIntegration(projectId: string) {
    return apiRequest<{
      integration: {
        erp_label: string | null;
        connection_status: string;
        last_sync_at: string | null;
        last_hash: string | null;
        api_key_hint: string | null;
        has_api_key: boolean;
        sync_endpoint: string;
        sync_header: string;
      } | null;
      sync_endpoint: string;
      sync_header: string;
      steps: { step: number; code: string; label_pt: string; done: boolean }[];
    }>(`/projects/${projectId}/billing-integration`, "GET");
  },

  configureBillingIntegration(projectId: string, erp_label: string) {
    return apiRequest<{
      api_key?: string;
      api_key_show_once?: boolean;
      integration: Record<string, unknown>;
    }>(`/projects/${projectId}/billing-integration`, "POST", { erp_label });
  },

  regenerateBillingApiKey(projectId: string) {
    return apiRequest<{ api_key: string; api_key_show_once?: boolean }>(
      `/projects/${projectId}/billing-integration/regenerate-key`,
      "POST",
      {},
    );
  },

  syncBillingIntegration(projectId: string, payload: Record<string, unknown>) {
    return apiRequest(`/projects/${projectId}/billing-integration/sync`, "POST", { payload });
  },

  getVimMetadata(lang = "pt") {
    return apiRequest<import("@/lib/types/project").VimMetadata>(
      `/projects/vim/metadata${buildQuery({ lang })}`,
      "GET",
    );
  },

  getVimAssessment(projectId: string, lang = "pt") {
    return apiRequest<import("@/lib/types/project").VimAssessmentResponse>(
      `/projects/${projectId}/vim/assessment${buildQuery({ lang })}`,
      "GET",
    );
  },

  generateOpportunityProfile(
    projectId: string,
    payload?: { lang?: string; set_opportunity_tier?: boolean; advance_stage?: boolean },
  ) {
    return apiRequest<{
      project_id: string;
      vim_stage: string;
      study_tier: string;
      project_mode: string;
      opportunity_profile: import("@/lib/types/project").VimOpportunityProfile;
    }>(`/projects/${projectId}/vim/opportunity-profile`, "POST", payload ?? {});
  },

  downloadHistoricalTemplate(projectId: string) {
    return apiBlob(`/projects/${projectId}/historical-financials/template.xlsx`);
  },

  importHistoricalFinancials(projectId: string, file: File) {
    const formData = new FormData();
    formData.append("file", file);
    return apiUpload<{
      historical_years: Array<{
        year: string | number;
        revenue?: number;
        opex?: number;
        ebitda?: number;
        net_income?: number;
        total_assets?: number;
        debt_total?: number;
        equity?: number;
        cash?: number;
      }>;
      years_count: number;
      latest_summary: {
        year?: string | number;
        historical_revenue: number;
        historical_opex: number;
        historical_ebitda: number;
        historical_assets: number;
        existing_debt: number;
        existing_equity: number;
        existing_cash: number;
      };
    }>(`/projects/${projectId}/historical-financials/import`, formData);
  },
};

export { apiBlob };
