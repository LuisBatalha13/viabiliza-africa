export interface CostProduct {
  product_code: string;
  name_pt: string;
  name_en: string;
  category: string;
  unit: string;
  base_price_aoa: number;
  specs?: string | null;
}

export interface CostPriceSummaryItem {
  product_code: string;
  product: string;
  category?: string;
  country: string;
  province: string;
  unit: string;
  currency: string;
  averagePrice: number;
  minimumPrice: number;
  maximumPrice: number;
  sources: number;
  suppliers: string[];
  lastUpdate: string;
}

export interface PricesQueryResponse {
  categories: Array<{ code: string; label_pt: string; label_en: string; label_fr?: string }>;
  categoryCounts?: Record<string, number>;
  products: CostProduct[];
  provinces: Array<{ country: string; province: string; factor: number; wage_factor: number }>;
  items: CostPriceSummaryItem[];
  total: number;
}

export interface PriceHistoryResponse {
  product: string;
  country: string;
  province: string;
  currency: string;
  periodChangePct: number;
  history: Array<{
    date: string;
    price: number;
    minPrice: number;
    maxPrice: number;
  }>;
}

export interface CostingLineItem {
  item_type: "capex" | "opex";
  category: string;
  description: string;
  quantity: number;
  unit: string;
  unit_price: number;
  amount: number;
  cost_center?: string;
  asset_class?: string;
}

export interface ProjectCostingResponse {
  projectType: string;
  projectTypeLabel: string;
  sectorCode: string;
  country: string;
  province: string;
  area_m2: number;
  employees: number;
  estimatedPowerKw: number;
  currency: string;
  regionalLogisticsFactor: number;
  constructionCost: number;
  equipmentCost: number;
  laborCost: number;
  utilitiesCost: number;
  contingencyCost: number;
  energyOpexCost?: number;
  materialsOpexCost?: number;
  maintenanceOpexCost?: number;
  capexTotal?: number;
  opexTotalAnnual?: number;
  totalCost: number;
  costPerM2: number;
  referenceUnitPrices: {
    cement50kg: number;
    steelStructureM2: number;
    solarPanel550W: number;
    monthlyWorkerWage: number;
    dieselLiter?: number;
  };
  capexItems?: CostingLineItem[];
  opexItems?: CostingLineItem[];
  suggestedProjectItems: Array<{ category: string; amount: number; unit: string }>;
  archetypes: Array<{ code: string; label_pt: string; label_en: string; sector_code: string }>;
}

export interface CanonicalErpPayload {
  company: string;
  period: string;
  currency: string;
  source_system: string;
  revenue: number;
  expenses: number;
  cogs: number;
  opex: number;
  ebitda: number;
  ebit: number;
  netIncome: number;
  assets: number;
  liabilities: number;
  equity: number;
  operatingCashflow: number;
  mapping_confidence_pct: number;
  mapped_columns: string[];
}

export interface CanonicalBankingPayload {
  bank: string;
  account: string;
  currency: string;
  balance: number;
  inflows: number;
  outflows: number;
  netCashflow: number;
  transactionsCount: number;
}

export interface ConnectFeedRecord {
  id: string;
  feed_kind: "erp" | "banking";
  source_system: string;
  company_name: string;
  period_label: string;
  currency: string;
  canonical_payload: CanonicalErpPayload | CanonicalBankingPayload;
  created_at: string;
}

export interface ConnectCompanyFinancialsResponse {
  supported_erp_systems: string[];
  supported_banks: string[];
  latest_financials: CanonicalErpPayload | null;
  latest_banking: CanonicalBankingPayload | null;
  feeds: ConnectFeedRecord[];
}

export interface ConnectApiKeyItem {
  id: string;
  key_name: string;
  key_prefix: string;
  scopes: string[];
  requests_count: number;
  last_used_at: string | null;
  is_active: boolean;
  created_at: string;
}

export interface VmicoPriceBenchmark {
  product_code: string;
  product_name: string;
  category: string;
  unit: string;
  country: string;
  city: string;
  currency: string;
  erp_average: number | null;
  erp_min: number | null;
  erp_max: number | null;
  numbeo: number;
  numbeo_source?: string;
  icp: number;
  icp_source?: string;
  icp_year?: string | null;
  icp_price_level_ratio?: number | null;
  market_average: number;
  market_median: number;
  market_std_dev: number;
  deviation_numbeo: number | null;
  deviation_icp: number | null;
  valid_count: number;
  suspect_count: number;
  outlier_count: number;
  confidence_score: number;
  mapping?: {
    product_code: string;
    confidence: number;
    method: string;
  } | null;
  observations?: Array<{
    supplier: string;
    price: number;
    currency: string;
    province: string;
    source_type: string;
    quality_status: "VALID" | "SUSPECT" | "OUTLIER";
    z_score: number;
    collected_at: string;
  }>;
  anomalies?: Array<{
    supplier: string;
    price: number;
    currency: string;
    province: string;
    quality_status: "VALID" | "SUSPECT" | "OUTLIER";
    z_score: number;
    collected_at: string;
  }>;
}

export interface VmicoBenchmarkListResponse {
  country: string;
  city: string;
  currency: string;
  items: VmicoPriceBenchmark[];
  total: number;
}

export interface VmicoErpImportLine {
  product_code: string | null;
  product_name?: string | null;
  raw_sku?: string | null;
  description: string;
  quantity: number;
  unit: string;
  unit_price: number;
  net_amount: number;
  mapping_confidence: number;
  mapping_method?: string;
  quality_status: "VALID" | "SUSPECT" | "OUTLIER";
  quality_reason?: string;
  z_score: number;
}

export interface VmicoErpImportResponse {
  invoice_id?: string;
  invoice_number: string;
  country: string;
  province: string;
  currency: string;
  total_amount: number;
  total_lines: number;
  mapped_lines: number;
  observations_published: number;
  outliers_flagged: number;
  suspects_flagged: number;
  lines: VmicoErpImportLine[];
  benchmarks_updated: VmicoPriceBenchmark[];
}

export interface VmicoErpInvoiceRecord {
  id: string;
  company_name: string;
  source_system: string;
  invoice_number: string;
  supplier: string;
  country_code: string;
  province: string;
  invoice_date: string;
  currency: string;
  total_amount: number;
  mapped_lines_count: number;
  published_observations_count: number;
  lines: VmicoErpImportLine[];
}

export interface VmicoSectorIndexMeta {
  index_type: "construction" | "industrial" | "agriculture";
  label_pt: string;
  label_en: string;
  label_fr?: string;
  country: string;
  currency: string;
  current_index: number;
  cumulative_change_pct: number;
  series: Array<{
    month_ym: string;
    index_value: number;
    mom_change_pct: number;
  }>;
}

export interface VmicoSectorIndicesResponse {
  country: string;
  currency: string;
  base_month: string | null;
  latest_month: string | null;
  indices: Record<string, VmicoSectorIndexMeta>;
}

export interface VmicoPriceForecastPoint {
  date: string;
  predicted_price: number;
  lower_bound: number;
  upper_bound: number;
  confidence: number;
}

export interface VmicoPriceForecastResponse {
  product_code: string;
  product_name: string;
  unit: string;
  country: string;
  province: string;
  currency: string;
  model_name: string;
  last_actual_price?: number;
  expected_change_pct: number;
  residual_volatility_pct: number;
  history: Array<{ date: string; price: number }>;
  forecast: VmicoPriceForecastPoint[];
}

export interface VmicoSalesForecastResponse {
  product_code: string;
  product_name: string;
  country: string;
  province: string;
  currency: string;
  model_name: string;
  gdp_growth_driver_pct: number;
  total_predicted_volume: number;
  total_predicted_revenue: number;
  forecast: Array<{
    forecast_ym: string;
    predicted_volume: number;
    unit_price: number;
    predicted_revenue: number;
    lower_revenue: number;
    upper_revenue: number;
    seasonal_factor: number;
    confidence: number;
  }>;
}

export interface VmicoBudgetTemplateItem {
  template_code: string;
  name_pt: string;
  name_en: string;
  name_fr?: string;
  sector: string;
  project_type: string;
  project_size: string;
  default_capacity: number;
  capacity_unit: string;
  default_area_m2: number;
  default_employees: number;
  lines_count: number;
}

export interface VmicoDynamicBudgetLine {
  item_type: "capex" | "opex";
  wbs_code: string;
  category: string;
  description: string;
  product_code?: string | null;
  quantity: number;
  unit: string;
  unit_price: number;
  amount: number;
  cost_center: string;
  asset_class: string;
  price_source: string;
}

export interface VmicoDynamicBudgetResponse {
  template_code: string;
  template_name: string;
  sector: string;
  country: string;
  province: string;
  currency: string;
  capacity: number;
  capacity_unit: string;
  area_m2: number;
  employees: number;
  regional_logistics_factor: number;
  capex_total: number;
  opex_annual_total: number;
  total_first_year_budget: number;
  capex_items: VmicoDynamicBudgetLine[];
  opex_items: VmicoDynamicBudgetLine[];
  injected_to_project?: {
    created: number;
    skipped_duplicates: number;
  } | null;
}

export interface ContabilizaManifestResponse {
  provider: string;
  base_url: string;
  manifest: {
    ecosystem?: string;
    version?: string;
    compliance?: string;
    webhookEvents?: string[];
    connectedPartners?: Array<{
      code?: string;
      name?: string;
      role?: string;
      recommendedScopes?: string[];
      endpoints?: string[];
    }>;
    [key: string]: unknown;
  };
}

export interface ContabilizaCompanyItem {
  companyId?: string;
  id?: string;
  _id?: string;
  name?: string;
  companyName?: string;
  legalName?: string;
  nome?: string;
  taxId?: string;
  nif?: string;
  countryCode?: string;
  currency?: string;
  viabilizaEnabled?: boolean;
}

export interface ContabilizaSyncPackMeta {
  source_id: string;
  pack_type: string;
  quality_class: string;
  validation_status: string;
  transformation_version?: string;
  payload_sha256?: string;
}

export interface ContabilizaSyncResponse {
  provider: string;
  company_id: string;
  year: number;
  sync_runs_saved?: number;
  packs: Record<
    string,
    {
      canonical?: Record<string, unknown>;
      summary?: Record<string, unknown>;
      dcf_summary?: Record<string, unknown>;
      historical_series?: Array<Record<string, unknown>>;
      k_anonymity_passed?: boolean;
      suppressed_for_k_anonymity?: boolean;
      pii_stripped?: boolean;
      vfta_meta?: ContabilizaSyncPackMeta;
    }
  >;
  errors: Record<string, string>;
}

export interface ErpSyncRunItem {
  id: string;
  provider_code: string;
  external_company_id: string | null;
  pack_type: string;
  event_name: string | null;
  status: string;
  records_ingested: number;
  records_quarantined: number;
  quality_class: string;
  dataset_version: string;
  payload_sha256: string | null;
  error_summary: string | null;
  created_at: string;
}

export interface ErpPayrollBenchmarkItem {
  id: string;
  source_id: string;
  country_code: string;
  province: string;
  sector: string;
  period_ym: string;
  currency: string;
  active_employees_count: number;
  k_anonymity_passed: boolean;
  avg_gross_salary: number | null;
  avg_inss_employer_pct: number | null;
  avg_inss_employee_pct: number | null;
  avg_total_personnel_cost: number | null;
  quality_class: string;
  validation_status: string;
  created_at: string;
}

export interface ContabilizaWebhookStatusResponse {
  provider: string;
  configured: boolean;
  webhook_url: string;
  signature_header: string;
  algorithm: string;
  allowed_events: string[];
  recent_webhook_count: number;
}

export interface ContabilizaSendToIpoResponse {
  mandate_id: string;
  company_name: string;
  exchange_code: string;
  country: string;
  currency: string;
  historical_years: number;
}

export interface ErpQuarantinedPriceItem {
  id: string;
  product_code: string;
  product_name: string;
  country_code: string;
  province: string;
  supplier_name: string;
  price: number;
  currency: string;
  unit: string;
  source_type: string;
  verified: boolean;
  collected_at: string;
}

export interface ErpQuarantineResponse {
  prices: ErpQuarantinedPriceItem[];
  sync_runs: ErpSyncRunItem[];
  totals: { prices: number; sync_runs: number };
}

export interface ContabilizaSectorBenchmarkItem {
  country_code: string;
  sector: string;
  currency: string;
  sample_entries: number;
  total_employees_covered: number;
  weighted_avg_gross_salary: number | null;
  weighted_avg_inss_employer_pct: number | null;
  weighted_avg_inss_employee_pct: number | null;
  weighted_avg_total_personnel_cost: number | null;
  quality_class: "D3" | "D4" | string;
}

export interface ContabilizaSectorBenchmarksResponse {
  provider: string;
  min_k_anonymity: number;
  zero_pii_guarantee: boolean;
  legal_basis: string;
  total_sectors: number;
  items: ContabilizaSectorBenchmarkItem[];
}
