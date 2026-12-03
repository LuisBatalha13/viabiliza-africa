export interface IndicatorItem {
  key: string;
  label: string;
  value: number | string | null;
  unit: string;
  category?: string;
}

export interface LegalDepreciationClassRow {
  code: string;
  pgc_account: string;
  label: string;
  label_pt?: string;
  label_en?: string;
  items_count: number;
  gross_value_base: number;
  share_pct: number;
  depreciable: boolean;
  rate_pct: number;
  useful_life_years: number;
  residual_value_base: number;
  depreciable_base_aoa: number;
  annual_depreciation_base: number;
  legal_note: string;
}

export interface LegalDepreciationSchedule {
  country: string;
  statute: string;
  statute_pt?: string;
  statute_en?: string;
  total_capex_base: number;
  total_annual_depreciation_base: number;
  effective_annual_rate_pct: number;
  weighted_useful_life_years: number;
  annual_series_base?: number[];
  classes: LegalDepreciationClassRow[];
}

export interface CostCenterRow {
  code: string;
  label: string;
  label_pt?: string;
  label_en?: string;
  nature: string;
  nature_label: string;
  nature_label_pt?: string;
  nature_label_en?: string;
  items_count: number;
  capex_base: number;
  capex_share_pct: number;
  opex_base: number;
  opex_share_pct: number;
  cost_to_revenue_pct: number;
}

export interface CostCenterAnalytics {
  total_capex_base: number;
  total_opex_base: number;
  direct_opex_base: number;
  overhead_opex_base: number;
  direct_share_pct: number;
  overhead_share_pct: number;
  contribution_margin_base: number;
  contribution_margin_pct: number;
  centers: CostCenterRow[];
}

export interface FinancialIndicators {
  items?: IndicatorItem[];
  by_category?: Record<string, IndicatorItem[]>;
  summary?: Record<string, number | string | boolean | null>;
  legal_depreciation_schedule?: LegalDepreciationSchedule;
  cost_center_analytics?: CostCenterAnalytics;
}

export interface FinancialAnalysis {
  id: string;
  project_id: string;
  status?: string;
  indicators: FinancialIndicators;
  assumptions: Record<string, unknown>;
  cash_flows?: CashFlowProjection;
  indicators_count?: number;
  calculation_hash?: string;
  created_at: string;
}

export interface BalanceSheetYear {
  year: number;
  non_current_gross: number;
  accumulated_depreciation: number;
  non_current_net: number;
  inventory: number;
  receivables: number;
  cash: number;
  current_assets: number;
  total_assets: number;
  share_capital: number;
  retained_earnings: number;
  net_income_yr: number;
  total_equity: number;
  debt_long_term: number;
  payables: number;
  bank_overdraft: number;
  current_liabilities: number;
  total_equity_and_liabilities: number;
  balance_diff: number;
}

export interface CashFlowProjection {
  years: number[];
  revenue: number[];
  opex: number[];
  ebitda: number[];
  depreciation: number[];
  ebit: number[];
  interest: number[];
  ebt: number[];
  tax: number[];
  net_income: number[];
  working_capital?: number[];
  delta_working_capital?: number[];
  free_cash_flow: number[];
  fcfe?: number[];
  cfads?: number[];
  debt_principal?: number[];
  debt_service?: number[];
  debt_balance?: number[];
  dscr_annual?: Array<number | null>;
  cumulative_fcf: number[];
  balance_sheet?: BalanceSheetYear[];
  capex_initial?: number;
  nfm_initial?: number;
  global_investment_i0?: number;
}

export interface ScenarioResult {
  code: string;
  label: string;
  revenue_adjustment_pct: string;
  opex_adjustment_pct: string;
  revenue_growth_rate?: string;
  inflation_rate?: string;
  dscr_min?: number | null;
  ebitda_margin?: number;
  npv: number;
  irr: number | null;
  payback_years: number | null;
  total_revenue: number;
  total_fcf: number;
}

export interface ScenarioAnalysisResult {
  project_id: string;
  investment: string;
  horizon_years: number;
  scenarios: ScenarioResult[];
}

export interface AnalysesListResponse {
  items: FinancialAnalysis[];
  total: number;
}

export interface MonteCarloStatistics {
  mean: number;
  std: number;
  min: number;
  max: number;
  median: number;
  var_95?: number;
  cvar_95?: number;
  var_99?: number;
}

export interface MonteCarloPercentiles {
  p5: number;
  p25: number;
  p50: number;
  p75: number;
  p95: number;
}

export interface MonteCarloResults {
  statistics: MonteCarloStatistics;
  probability_npv_positive: number;
  percentiles: MonteCarloPercentiles;
}

export interface MonteCarloResult {
  id: string;
  project_id: string;
  iterations: number;
  parameters?: Record<string, unknown>;
  results: MonteCarloResults;
  created_at: string;
}

export interface SensitivityTornadoItem {
  key: string;
  label: string;
  low_npv?: number;
  high_npv?: number;
  base_npv?: number;
  impact: number;
  low_irr?: number | null;
  high_irr?: number | null;
  base_irr?: number | null;
}

export interface SensitivityResults {
  base_npv: number;
  base_irr: number | null;
  tornado_npv: SensitivityTornadoItem[];
  tornado_irr: SensitivityTornadoItem[];
}

export interface SensitivityResult {
  id: string;
  project_id: string;
  variables: { items?: Array<Record<string, unknown>> };
  results: SensitivityResults;
  created_at: string;
}

export interface BenchmarkComparison {
  metric_key: string;
  metric_label: string;
  indicator_key: string;
  benchmark_value: number;
  project_value: number | null;
  difference: number | null;
  unit: string;
  status: "above" | "below" | "equal" | "no_data";
  source: string;
}

export interface BenchmarksResponse {
  sector: string;
  country: string;
  has_analysis: boolean;
  comparisons: BenchmarkComparison[];
  total: number;
}
