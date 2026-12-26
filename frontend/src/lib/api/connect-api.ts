import { apiBlob, apiRequest, apiUpload } from "@/lib/api/http-client";
import type { IpoMandate } from "@/lib/types/ipo";
import type {
  CanonicalBankingPayload,
  CanonicalErpPayload,
  ConnectApiKeyItem,
  ConnectCompanyFinancialsResponse,
  ConnectFeedRecord,
  ContabilizaCompanyItem,
  ContabilizaManifestResponse,
  ContabilizaSectorBenchmarksResponse,
  ContabilizaSendToIpoResponse,
  ContabilizaSyncResponse,
  ContabilizaWebhookStatusResponse,
  ErpPayrollBenchmarkItem,
  ErpQuarantineResponse,
  ErpSyncRunItem,
  PriceHistoryResponse,
  PricesQueryResponse,
  ProjectCostingResponse,
  VmicoBenchmarkListResponse,
  VmicoBudgetTemplateItem,
  VmicoDynamicBudgetResponse,
  VmicoErpImportResponse,
  VmicoErpInvoiceRecord,
  VmicoPriceBenchmark,
  VmicoPriceForecastResponse,
  VmicoSalesForecastResponse,
  VmicoSectorIndicesResponse,
} from "@/lib/types/connect";

export const connectApi = {
  getPrices(params?: {
    country?: string;
    product?: string;
    province?: string;
    category?: string;
    currency?: string;
  }) {
    const qs = new URLSearchParams();
    if (params?.country) qs.set("country", params.country);
    if (params?.product) qs.set("product", params.product);
    if (params?.province && params.province !== "ALL") qs.set("province", params.province);
    if (params?.category && params.category !== "all") qs.set("category", params.category);
    if (params?.currency) qs.set("currency", params.currency);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<PricesQueryResponse>(`/prices${suffix}`, "GET");
  },

  getPriceHistory(params: {
    product: string;
    country?: string;
    province?: string;
    currency?: string;
  }) {
    const qs = new URLSearchParams({ product: params.product });
    if (params.country) qs.set("country", params.country);
    if (params.province && params.province !== "ALL") qs.set("province", params.province);
    if (params.currency) qs.set("currency", params.currency);
    return apiRequest<PriceHistoryResponse>(`/prices/history?${qs.toString()}`, "GET");
  },

  contributePrice(payload: {
    product_code: string;
    country_code: string;
    province: string;
    supplier_name: string;
    price: number;
    currency: string;
  }) {
    return apiRequest<Record<string, unknown>>("/prices/contribute", "POST", payload);
  },

  estimateCosting(payload: {
    projectType: string;
    country: string;
    province: string;
    area: number;
    employees: number;
    currency: string;
  }) {
    return apiRequest<ProjectCostingResponse>("/project/costing", "POST", payload);
  },

  getCompanyFinancials() {
    return apiRequest<ConnectCompanyFinancialsResponse>("/connect/company/financials", "GET");
  },

  standardizeErpFile(payload: {
    file: File;
    source_system: string;
    company_name: string;
    period_label: string;
    currency: string;
  }) {
    const fd = new FormData();
    fd.append("file", payload.file);
    fd.append("source_system", payload.source_system);
    fd.append("company_name", payload.company_name);
    fd.append("period_label", payload.period_label);
    fd.append("currency", payload.currency);
    return apiUpload<{ feed: ConnectFeedRecord; canonical: CanonicalErpPayload }>(
      "/connect/erp/standardize",
      fd,
    );
  },

  standardizeErpJson(payload: {
    source_system: string;
    company_name: string;
    period_label: string;
    currency: string;
    payload: Record<string, unknown>;
  }) {
    return apiRequest<{ feed: ConnectFeedRecord; canonical: CanonicalErpPayload }>(
      "/connect/erp/standardize",
      "POST",
      payload,
    );
  },

  standardizeBankingFile(payload: {
    file: File;
    bank_code: string;
    account_number: string;
    currency: string;
  }) {
    const fd = new FormData();
    fd.append("file", payload.file);
    fd.append("bank_code", payload.bank_code);
    fd.append("account_number", payload.account_number);
    fd.append("currency", payload.currency);
    return apiUpload<{ feed: ConnectFeedRecord; canonical: CanonicalBankingPayload }>(
      "/connect/banking/standardize",
      fd,
    );
  },

  applyFeedToIpo(mandateId: string, feedId?: string) {
    return apiRequest<{ mandate: IpoMandate; imported_period: string; source_system: string }>(
      `/connect/apply-to-ipo/${mandateId}`,
      "POST",
      feedId ? { feed_id: feedId } : {},
    );
  },

  listApiKeys() {
    return apiRequest<{ items: ConnectApiKeyItem[] }>("/connect/api-keys", "GET");
  },

  createApiKey(keyName: string) {
    return apiRequest<{ api_key: ConnectApiKeyItem; plain_secret_once: string }>(
      "/connect/api-keys",
      "POST",
      { key_name: keyName },
    );
  },

  revokeApiKey(keyId: string) {
    return apiRequest<{ revoked: boolean }>(`/connect/api-keys/${keyId}`, "DELETE");
  },

  getPriceBenchmark(params: {
    item?: string;
    country?: string;
    city?: string;
    currency?: string;
  }) {
    const qs = new URLSearchParams();
    if (params.item) qs.set("item", params.item);
    if (params.country) qs.set("country", params.country);
    if (params.city && params.city !== "ALL") qs.set("city", params.city);
    if (params.currency) qs.set("currency", params.currency);
    return apiRequest<VmicoPriceBenchmark | VmicoBenchmarkListResponse>(
      `/prices/benchmark?${qs.toString()}`,
      "GET",
    );
  },

  importErpInvoice(payload: {
    company_name?: string;
    source_system: string;
    invoice_number: string;
    supplier?: string;
    country: string;
    province: string;
    currency: string;
    items: Array<{
      description: string;
      sku?: string;
      quantity: number;
      unit?: string;
      unit_price: number;
    }>;
  }) {
    return apiRequest<VmicoErpImportResponse>("/erp/import", "POST", payload);
  },

  listErpInvoices() {
    return apiRequest<{ items: VmicoErpInvoiceRecord[]; total: number }>("/erp/invoices", "GET");
  },

  learnProductAlias(payload: { raw_description: string; product_code: string; source_system?: string }) {
    return apiRequest<Record<string, unknown>>("/prices/aliases", "POST", payload);
  },

  getSectorIndices(params: { country?: string; currency?: string }) {
    const qs = new URLSearchParams();
    if (params.country) qs.set("country", params.country);
    if (params.currency) qs.set("currency", params.currency);
    return apiRequest<VmicoSectorIndicesResponse>(`/indices?${qs.toString()}`, "GET");
  },

  getPriceForecast(params: {
    item: string;
    country?: string;
    city?: string;
    months?: number;
    currency?: string;
  }) {
    const qs = new URLSearchParams({ item: params.item });
    if (params.country) qs.set("country", params.country);
    if (params.city && params.city !== "ALL") qs.set("city", params.city);
    if (params.months) qs.set("months", String(params.months));
    if (params.currency) qs.set("currency", params.currency);
    return apiRequest<VmicoPriceForecastResponse>(`/forecast/price?${qs.toString()}`, "GET");
  },

  getSalesForecast(payload: {
    product: string;
    country?: string;
    province?: string;
    base_monthly_volume: number;
    months?: number;
    currency?: string;
  }) {
    return apiRequest<VmicoSalesForecastResponse>("/forecast/sales", "POST", payload);
  },

  exportVmicoPdf(params: {
    item?: string;
    country?: string;
    city?: string;
    currency?: string;
    months?: number;
  }) {
    const qs = new URLSearchParams();
    if (params.item) qs.set("item", params.item);
    if (params.country) qs.set("country", params.country);
    if (params.city && params.city !== "ALL") qs.set("city", params.city);
    if (params.currency) qs.set("currency", params.currency);
    if (params.months) qs.set("months", String(params.months));
    return apiBlob(`/prices/report.pdf?${qs.toString()}`);
  },

  listBudgetTemplates() {
    return apiRequest<{ items: VmicoBudgetTemplateItem[]; total: number }>("/budget/templates", "GET");
  },

  generateDynamicBudget(payload: {
    project_type: string;
    country: string;
    province?: string;
    capacity?: number;
    area?: number;
    employees?: number;
    currency?: string;
    project_id?: string;
  }) {
    return apiRequest<VmicoDynamicBudgetResponse>("/budget/generate", "POST", payload);
  },

  syncExternalBenchmarks(payload?: { country?: string; city?: string }) {
    return apiRequest<{
      icp: { provider: string; synced_countries: number; errors?: string[]; synced_at?: string };
      numbeo: { configured: boolean; synced_items: number; reason?: string };
    }>("/prices/external/sync", "POST", payload ?? { country: "AO", city: "Luanda" });
  },

  getContabilizaManifest() {
    return apiRequest<ContabilizaManifestResponse>("/connect/erp/contabiliza/manifest", "GET");
  },

  listContabilizaCompanies() {
    return apiRequest<{ provider: string; items: ContabilizaCompanyItem[]; total: number }>(
      "/connect/erp/contabiliza/companies",
      "GET",
    );
  },

  syncContabilizaPacks(payload: {
    company_id: string;
    year: number;
    packs?: string[];
    persist?: boolean;
    province?: string;
    sector?: string;
  }) {
    return apiRequest<ContabilizaSyncResponse>("/connect/erp/contabiliza/sync", "POST", payload);
  },

  listErpSyncRuns(params?: { provider?: string; company_id?: string; limit?: number }) {
    const qs = new URLSearchParams();
    if (params?.provider) qs.set("provider", params.provider);
    if (params?.company_id) qs.set("company_id", params.company_id);
    if (params?.limit) qs.set("limit", String(params.limit));
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<{ items: ErpSyncRunItem[]; total: number }>(`/connect/erp/sync-runs${suffix}`, "GET");
  },

  listErpPayrollBenchmarks(country?: string) {
    const qs = country && country !== "ALL" ? `?country=${encodeURIComponent(country)}` : "";
    return apiRequest<{ items: ErpPayrollBenchmarkItem[]; total: number; k_anonymity_min: number }>(
      `/connect/erp/payroll-benchmarks${qs}`,
      "GET",
    );
  },

  getContabilizaWebhookStatus() {
    return apiRequest<ContabilizaWebhookStatusResponse>("/connect/erp/contabiliza/webhook-status", "GET");
  },

  sendContabilizaToIpo(payload: { company_id: string; year: number; exchange_code?: string; sector?: string }) {
    return apiRequest<ContabilizaSendToIpoResponse>("/connect/erp/contabiliza/send-to-ipo", "POST", payload);
  },

  listErpQuarantine() {
    return apiRequest<ErpQuarantineResponse>("/connect/erp/quarantine", "GET");
  },

  reviewErpQuarantinedPrice(priceId: string, decision: "approve" | "reject") {
    return apiRequest<{ id: string; decision: string }>(`/connect/erp/quarantine/prices/${priceId}/review`, "POST", { decision });
  },

  getContabilizaSectorBenchmarks(country?: string) {
    const qs = country && country !== "ALL" ? `?country=${encodeURIComponent(country)}` : "";
    return apiRequest<ContabilizaSectorBenchmarksResponse>(
      `/connect/erp/contabiliza/sector-benchmarks${qs}`,
      "GET",
    );
  },

  getPanAfricanObservatoryPrices(params?: {
    country?: string;
    macro_sector?: string;
    search?: string;
    limit?: number;
  }) {
    const qs = new URLSearchParams();
    if (params?.country) qs.set("country", params.country);
    if (params?.macro_sector) qs.set("macro_sector", params.macro_sector);
    if (params?.search) qs.set("search", params.search);
    if (params?.limit) qs.set("limit", String(params.limit));
    return apiRequest<{
      count: number;
      items: Array<{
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
        updated_at: string;
      }>;
      coverage: {
        total_observations: number;
        target_goal: number;
        progress_pct: number;
        countries_covered: number;
        by_macro_sector: {
          primary: number;
          secondary: number;
          tertiary: number;
          quaternary: number;
        };
      };
    }>(`/prices/observatory?${qs.toString()}`, "GET");
  },

  injectObservatoryPriceToProject(payload: {
    project_id: string;
    normalized_key: string;
    description: string;
    unit_price: number;
    currency: string;
    base_unit: string;
    quantity: number;
    item_type: "capex" | "opex";
    country: string;
    quality_class: string;
    category?: string;
  }) {
    return apiRequest<{
      injected: boolean;
      project_id: string;
      cost_item: {
        id: string;
        description: string;
        quantity: number;
        unit_price: number;
        total_amount: number;
        currency: string;
      };
    }>("/prices/observatory/inject-project", "POST", payload);
  },
};
