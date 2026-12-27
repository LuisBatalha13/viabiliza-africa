import { apiBlob, apiRequest, buildQuery } from "@/lib/api/http-client";

export interface GovImpactGroupRow {
  group: string;
  projects_count: number;
  direct_jobs_planned: number;
  indirect_jobs_planned: number;
  direct_jobs_realized: number;
  indirect_jobs_realized: number;
  capex_usd: number;
  estimated_annual_tax_usd: number;
  k_suppressed: boolean;
}

export interface GovImpactSummaryResponse {
  generated_at: string;
  filters: { country: string; sector: string };
  privacy_governance: {
    k_anonymity_threshold: number;
    standard: string;
    individual_company_data_exposed: boolean;
  };
  headline: {
    total_projects: number;
    executing_projects: number;
    pipeline_projects: number;
    direct_jobs_planned: number;
    indirect_jobs_planned: number;
    total_jobs_planned: number;
    direct_jobs_realized: number;
    indirect_jobs_realized: number;
    total_jobs_realized: number;
    capex_mobilized_usd: number;
    estimated_annual_tax_usd: number;
  };
  by_country: GovImpactGroupRow[];
  by_province: GovImpactGroupRow[];
  by_sector: GovImpactGroupRow[];
  audit_sha256: string;
}

export interface ForecastVintagePoint {
  year: number;
  predicted_p10: number;
  predicted_p50: number;
  predicted_p90: number;
  actual_price: number;
  error_pct: number;
  within_band: boolean;
}

export interface PriceForecastResponse {
  country: string;
  normalized_key: string;
  base_unit: string;
  category: string;
  status: string;
  model_name: string;
  current_spot: { period_month: string; price: number; usage: string } | null;
  historical_years_count?: number;
  historical_series: Array<{ year: number; price: number; kind: string }>;
  forecast_horizon?: string;
  forecast_series: Array<{ year: number; p10: number; p50: number; p90: number; kind: string }>;
  vintage_comparison?: ForecastVintagePoint[];
  backtest_mape_pct: number | null;
  bias_pct?: number | null;
  coverage_p10_p90_pct?: number | null;
  calibration_status?: string;
  disclaimer: string;
}

export interface CountryDataProtectionLaw {
  code: string;
  country: string;
  law: string;
  authority: string;
  dsar_days: number;
  cross_border: string;
}

export interface MyPrivacyOverviewResponse {
  user_id: string;
  email: string;
  country_law: CountryDataProtectionLaw;
  policy_version: string;
  dpo_email: string;
  consents: Array<{
    consent_type: string;
    granted: boolean;
    granted_at?: string;
    revoked_at?: string | null;
  }>;
  dsar_requests: Array<{
    id?: string;
    request_type: string;
    status: string;
    requested_at?: string;
    completed_at?: string | null;
    audit_sha256: string;
  }>;
}

export const institutionalFrontsApi = {
  getGovImpactSummary(params?: { country?: string; sector?: string }) {
    return apiRequest<GovImpactSummaryResponse>(
      `/admin/government-impact/summary${buildQuery(params ?? {})}`,
      "GET",
    );
  },

  async downloadGovImpact(format: "pdf" | "xlsx", params?: { country?: string; sector?: string }) {
    const { blob, filename } = await apiBlob(
      `/admin/government-impact/export${buildQuery({ format, ...(params ?? {}) })}`,
    );
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename || `Viabiliza_Impacto_Governamental.${format}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  getPriceForecast(params: { country: string; normalized_key?: string; horizon_years?: number }) {
    return apiRequest<PriceForecastResponse>(
      `/prices/observatory/forecast${buildQuery(params)}`,
      "GET",
    );
  },

  freezeForecastVintage(payload: { country: string; normalized_key?: string; horizon_years?: number }) {
    return apiRequest<PriceForecastResponse & { frozen: boolean }>(
      "/prices/observatory/forecast/freeze",
      "POST",
      payload,
    );
  },

  list30CountryLaws() {
    return apiRequest<{
      count: number;
      policy_version: string;
      dpo_email: string;
      k_anonymity_threshold: number;
      countries: CountryDataProtectionLaw[];
    }>("/public/privacy/countries", "GET");
  },

  getMyPrivacyOverview(country = "AO") {
    return apiRequest<MyPrivacyOverviewResponse>(
      `/me/privacy/overview${buildQuery({ country })}`,
      "GET",
    );
  },

  updateConsent(payload: { consent_type: string; granted: boolean; country_code?: string }) {
    return apiRequest<{ consent: Record<string, unknown> }>("/me/privacy/consents", "POST", payload);
  },

  async downloadMyDsarExport() {
    const { blob, filename } = await apiBlob("/me/privacy/export");
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename || "viabiliza_meus_dados_dsar.json";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  requestAccountErasure(payload: { country_code?: string; reason?: string }) {
    return apiRequest<{ message: string; legal_sla_days: number; applicable_law: string }>(
      "/me/privacy/delete-request",
      "POST",
      payload,
    );
  },
};
