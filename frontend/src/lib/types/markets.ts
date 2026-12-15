export interface MarketPricePoint {
  label: string;
  price: number;
}

export interface MarketAnnualFinancial {
  year: string;
  currency: string;
  revenue: number;
  ebitda: number;
  net_income: number;
}

export interface MarketCompany {
  id?: string;
  ticker: string;
  isin?: string | null;
  company_name: string;
  exchange_code: string;
  country: string;
  currency: string;
  sector: string;
  yahoo_symbol?: string | null;
  latest_price: number;
  prev_close: number;
  change_pct: number;
  day_high?: number | null;
  day_low?: number | null;
  volume: number;
  market_cap: number;
  enterprise_value: number;
  revenue_ttm: number;
  ebitda_ttm: number;
  net_income_ttm: number;
  net_debt: number;
  total_equity: number;
  ev_ebitda: number | null;
  ev_revenue: number | null;
  pe_ratio: number | null;
  pbv_ratio: number | null;
  peg_ratio: number | null;
  psales_ratio: number | null;
  roe_pct: number | null;
  ebitda_margin_pct: number | null;
  dividend_yield_pct: number | null;
  beta: number;
  data_freshness: "eod" | "delayed_15m" | "bulletin_official" | "realtime";
  source_provider: string;
  price_history: MarketPricePoint[];
  annual_financials: MarketAnnualFinancial[];
  ohlc_series?: CompanyOhlcSeries;
  analytics_360?: IssuerAnalytics360;
  description?: string | null;
  quote_updated_at?: string;
  // Campos enriquecidos pelo backend na moeda seleccionada
  display_currency: string;
  price_display: number;
  market_cap_display: number;
  enterprise_value_display: number;
}

export interface SovereignYieldItem {
  instrument_code: string;
  country: string;
  exchange_code: string;
  currency: string;
  issuer: string;
  maturity_years: number;
  yield_pct: number;
  coupon_pct?: number | null;
  source_provider: string;
  as_of_date: string;
}

export interface OhlcBar {
  date: string;
  label: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  mm20: number;
  mm50: number;
}

export interface CompanyOhlcSeries {
  currency: string;
  bars: OhlcBar[];
  stats: {
    high_52w: number;
    low_52w: number;
    avg_daily_volume_3m: number;
    avg_daily_amount_3m: number;
    sessions_with_trades_3m: number;
    latest_mm20: number;
    latest_mm50: number;
  };
}

export interface IssuerAnalytics360 {
  liquidity: {
    daily_turnover_native: number;
    daily_turnover_usd: number;
    days_to_exit_500k_usd: number;
    annualized_turnover_pct: number;
    liquidity_tier: "high" | "moderate" | "low";
  };
  state_exposure: {
    sovereign_debt_share_pct: number;
    public_sector_contracts_or_credit_pct: number;
    state_ownership_pct: number;
    overall_score: number;
    sensitivity: "high" | "moderate" | "low";
  };
  financial_soundness: {
    estimated_solvency_pct: number;
    regulatory_minimum_pct: number;
    net_debt_to_ebitda: number;
    capm_rf_pct: number;
    capm_ke_pct: number;
    roe_pct: number;
    roe_spread_over_ke_pp: number;
    peer_median_pe: number;
    peer_median_roe_pct: number;
    peer_median_ebitda_margin_pct: number;
    grade: string;
  };
  analytical_read: {
    strengths: string[];
    risks: string[];
    opportunities: string[];
  };
}

export interface ProprietaryMarketIndex {
  code: string;
  name_pt: string;
  name_en: string;
  name_fr: string;
  currency: string;
  cap_pct?: number | null;
  base_value: number;
  latest_value: number;
  change_1d_pct: number;
  change_30d_pct: number;
  change_period_pct: number;
  high_period: number;
  low_period: number;
  constituents_count: number;
  avg_yield_pct?: number;
  weights: Array<{
    ticker: string;
    company_name: string;
    exchange_code: string;
    raw_weight_pct: number;
    effective_weight_pct: number;
  }>;
  series: Array<{ date: string; label: string; value: number }>;
}

export interface MarketExchangeStat {
  code: string;
  name: string;
  country: string;
  currency: string;
  tier: string;
  listed_count: number;
  total_market_cap_display: number;
  median_ev_ebitda: number;
  median_pe: number;
  hhi?: number;
  hhi_status?: "highly_concentrated" | "moderately_concentrated" | "diversified";
  top1_ticker?: string;
  top1_weight_pct?: number;
  daily_turnover_display?: number;
}

export interface MarketsOverviewResponse {
  has_full_access: boolean;
  has_ipo_access: boolean;
  display_currency: string;
  fx_snapshot: {
    base: string;
    source: string;
    updated_at: string;
    rates: Record<string, number>;
  };
  exchanges: MarketExchangeStat[];
  indices?: ProprietaryMarketIndex[];
  summary: {
    total_companies: number;
    universe_total: number;
    display_currency: string;
    total_market_cap_display: number;
    median_ev_ebitda: number;
    median_pe: number;
    median_pbv: number;
    median_dividend_yield_pct: number;
    angola_otnr_5y_pct: number;
    angola_otme_usd_pct: number;
  };
  companies: MarketCompany[];
  sovereign_yields: SovereignYieldItem[];
  disclaimer: string;
}

export interface MarketCompanyDetailResponse {
  company: MarketCompany;
  sector_peers: MarketCompany[];
  country_sovereign_yields: SovereignYieldItem[];
}

export interface SectorBenchmarksResponse {
  bodiva_count: number;
  sadc_count: number;
  bodiva_median_pe: number;
  bodiva_median_div_yield_pct: number;
  sadc_median_ev_ebitda: number;
  sadc_median_ebitda_margin_pct: number;
  sadc_median_roe_pct: number;
  angola_bt_364d_pct: number;
  angola_otnr_5y_pct: number;
  angola_otme_usd_5y_pct: number;
  top_movers: MarketCompany[];
}

export interface AeoPolicyScores {
  overall_aeo_index: number;
  risk_band_pt: string;
  macroeconomic_risk_score: number;
  fiscal_sustainability_index: number;
  monetary_stability_score: number;
  debt_risk_index: number;
  investment_attractiveness_score: number;
  sector_opportunity_index: number;
  national_competitiveness_index: number;
  trade_performance_index: number;
  national_esg_index: number;
}

export interface AeoScenarioItem {
  label_pt: string;
  label_en: string;
  gdp_growth_pct: number;
  inflation_pct: number;
  policy_rate_pct: number;
  public_debt_gdp_pct: number;
  fiscal_balance_gdp_pct: number;
  fx_pressure: string;
}

export interface AeoReformItem {
  rank: number;
  title_pt: string;
  gdp_impact_pp: number;
  fiscal_cost: string;
  horizon: string;
  priority_score: number;
}

export interface AeoCountryProfile {
  country_code: string;
  iso3_code: string;
  country_name_pt: string;
  country_name_en: string;
  region_group: string;
  currency: string;
  central_bank: string;
  gdp_usd_billions: number;
  gdp_growth_pct: number;
  inflation_pct: number;
  policy_rate_pct: number;
  fiscal_balance_gdp_pct: number;
  tax_revenue_gdp_pct: number;
  public_debt_gdp_pct: number;
  external_debt_gdp_pct: number;
  reserves_months_imports: number;
  fdi_gdp_pct: number;
  exports_gdp_pct: number;
  imports_gdp_pct: number;
  electricity_access_pct: number;
  internet_users_pct: number;
  vat_rate_pct: number;
  cit_rate_pct: number;
  country_risk_premium_pct: number;
  esg_score: number;
  governance_score: number;
  policy_scores: AeoPolicyScores;
  scenarios: Record<"base" | "optimistic" | "pessimistic", AeoScenarioItem>;
  top_reforms: AeoReformItem[];
  source_provider: string;
  last_synced_at?: string;
}

export interface AeoRegulatoryAlert {
  id?: string;
  country_code: string;
  category: string;
  impact_level: "high" | "medium" | "low";
  title_pt: string;
  title_en: string;
  summary_pt: string;
  summary_en: string;
  source_name: string;
  source_url?: string | null;
  published_date: string;
}

export interface AeoOverviewResponse {
  summary: {
    countries_covered: number;
    combined_gdp_usd_billions: number;
    regional_avg_aeo_index: number;
    active_alerts_count: number;
  };
  countries: AeoCountryProfile[];
  selected_country: AeoCountryProfile | null;
  sector_opportunities: Array<{
    sector: string;
    tags: string[];
    niches: string[];
    note: string;
    opportunity_score: number;
  }>;
  regulatory_alerts: AeoRegulatoryAlert[];
  selected_country_alerts: AeoRegulatoryAlert[];
}

export interface AeoPolicySimulationResponse {
  country_code: string;
  country_name_pt: string;
  inputs: {
    base_vat_rate_pct: number;
    simulated_vat_rate_pct: number;
    base_cit_rate_pct: number;
    simulated_cit_rate_pct: number;
    policy_rate_delta_bps: number;
    fx_depreciation_pct: number;
    import_tariff_delta_pct: number;
  };
  impacts: {
    gdp_growth_before_pct: number;
    gdp_growth_after_pct: number;
    gdp_delta_pp: number;
    gdp_usd_delta_billions: number;
    tax_revenue_change_pct: number;
    tax_revenue_gdp_delta_pp: number;
    fiscal_balance_after_gdp_pct: number;
    household_consumption_delta_pct: number;
    inflation_before_pct: number;
    inflation_after_pct: number;
    inflation_delta_pp: number;
    policy_rate_after_pct: number;
  };
  methodology: {
    model_name: string;
    open_fiscal_multiplier: number;
    marginal_propensity_to_consume: number;
    import_leakage_share: number;
    vat_formalization_offset: number;
    equation_summary: string;
  };
}

export interface PublicMarketCompanySnapshot {
  ticker: string;
  isin?: string | null;
  company_name: string;
  exchange_code: string;
  country: string;
  currency: string;
  sector: string;
  latest_price: number;
  prev_close: number;
  change_pct: number;
  volume: number;
  display_currency: string;
  price_display: number;
  market_cap_display: number;
  ev_ebitda: number | null;
  pe_ratio: number | null;
  pbv_ratio: number | null;
  dividend_yield_pct: number | null;
  data_freshness: string;
  source_provider: string;
}

export interface PublicMarketsSnapshotResponse {
  display_currency: string;
  fx_snapshot: {
    base: string;
    source: string;
    updated_at: string;
    rates: Record<string, number>;
  };
  exchanges: Array<{
    code: string;
    name: string;
    country: string;
    currency: string;
    tier: string;
    listed_count: number;
    total_market_cap_display: number;
    hhi?: number;
    hhi_status?: string;
    top1_ticker?: string;
    top1_weight_pct?: number;
    daily_turnover_display?: number;
  }>;
  indices?: ProprietaryMarketIndex[];
  bodiva_companies: PublicMarketCompanySnapshot[];
  companies: PublicMarketCompanySnapshot[];
  sovereign_yields: SovereignYieldItem[];
  standalone_plans: import("@/lib/types/subscription").SubscriptionPlan[];
  disclaimer: string;
}

export interface PublicMarketCompanyProfileResponse {
  display_currency: string;
  company: MarketCompany & { price_usd: number };
  peers: Array<{
    ticker: string;
    company_name: string;
    exchange_code: string;
    latest_price: number;
    currency: string;
    change_pct: number;
  }>;
  fx_snapshot: {
    base: string;
    source: string;
    updated_at: string;
    rates: Record<string, number>;
  };
}

export interface MarketWatchlistItem {
  id?: string;
  ticker: string;
  notes?: string | null;
  created_at?: string;
}

export type MarketAlertType =
  | "price_above"
  | "price_below"
  | "change_pct_abs_gte"
  | "yield_above"
  | "fx_usd_aoa_above";

export interface MarketPriceAlert {
  id: string;
  target_code: string;
  alert_type: MarketAlertType;
  threshold_value: number;
  is_active: boolean;
  trigger_count: number;
  last_triggered_at?: string | null;
  created_at?: string;
}

export interface SovereignCompareItem {
  instrument_code: string;
  issuer: string;
  country: string;
  exchange_code: string;
  currency: string;
  maturity_years: number;
  coupon_pct: number;
  yield_pct: number;
  real_yield_pct: number;
  modified_duration: number;
  indicative_price_par100: number;
  spread_vs_base_bps: number;
  source_provider?: string;
  as_of_date?: string;
}

export interface SovereignCompareResponse {
  benchmark_code: string | null;
  benchmark_yield_pct: number;
  aoa_inflation_assumption_pct: number;
  usd_inflation_assumption_pct: number;
  items: SovereignCompareItem[];
  summary: {
    count?: number;
    avg_yield_pct?: number;
    avg_duration_years?: number;
    max_yield_instrument?: string;
  };
}

export interface BodivaTradingCostResult {
  instrument_type: "equities" | "bonds" | "treasury_bills";
  gross_amount_aoa: number;
  rates_pct: {
    brokerage_pct: number;
    bodiva_pct: number;
    cevama_pct: number;
    iva_on_fees_pct: number;
    indicative_iac_pct: number;
  };
  breakdown_aoa: {
    brokerage_fee: number;
    bodiva_fee: number;
    cevama_fee: number;
    fees_subtotal: number;
    iva_on_fees: number;
    total_one_way_cost: number;
    total_buy_outlay: number;
    net_sell_proceeds: number;
    round_trip_cost: number;
  };
  one_way_cost_pct: number;
  breakeven_gain_pct: number;
}
