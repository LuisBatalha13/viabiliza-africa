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
  categories: Array<{ code: string; label_pt: string; label_en: string }>;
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
  icp: number;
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
