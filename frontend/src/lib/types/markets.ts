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

export type MarketChartHorizon = "5S" | "1M" | "60S" | "6M" | "1A" | "YTD" | "MAX_IPO";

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
  provenance?: string;
  event_tag?: string;
}

export interface CompanyOhlcSeries {
  currency: string;
  provenance_mode?: string;
  horizon?: MarketChartHorizon | string;
  granularity?: "daily" | "weekly" | "monthly" | string;
  raw_sessions_count?: number;
  ipo_date?: string;
  ipo_price?: number;
  ipo_label?: string;
  return_since_ipo_pct?: number;
  period_return_pct?: number;
  events?: Array<{ date: string; tag: string; price: number; label: string }>;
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

export interface MultipleAuditBreakdownItem {
  value: number | null;
  formula_pt: string;
  formula_en: string;
  numerator_label: string;
  numerator_value: number;
  denominator_label: string;
  denominator_value: number;
  currency: string;
  period: string;
}

export interface IvabMethodologySpec {
  document_id: string;
  version: string;
  effective_date: string;
  base_date: string;
  base_value: number;
  administrator: string;
  title_pt: string;
  title_en: string;
  title_fr: string;
  summary_pt: string;
  summary_en: string;
  summary_fr: string;
  calculation_principles: {
    formula_name: string;
    formula_expr: string;
    fx_policy_pt: string;
    fx_policy_en: string;
    fx_policy_fr: string;
    dividend_treatment_pt: string;
    dividend_treatment_en: string;
    rebalance_schedule_pt: string;
    rebalance_schedule_en: string;
    data_governance_pt: string;
    data_governance_en: string;
  };
  indices: Array<{
    code: string;
    currency: string;
    universe_pt: string;
    universe_en: string;
    weighting: string;
    cap_pct?: number | null;
    return_type: string;
  }>;
}

export interface IssuerAnalytics360 {
  provenance_audit?: {
    data_mode: "official_synced_bulletin" | "reference_baseline" | string;
    badge_pt: string;
    badge_en: string;
    badge_fr: string;
    source_provider: string;
    reporting_period: string;
    as_of_date: string;
    reconciliation_note_pt: string;
    reconciliation_note_en: string;
  };
  multiples_breakdown?: Record<string, MultipleAuditBreakdownItem>;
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
    layers?: Array<{ layer: string; share_pct: number }>;
  };
  shareholders?: Array<{
    name: string;
    stake_pct: number;
    investor_type: string;
    provenance: string;
  }>;
  subsidiaries?: Array<{
    name: string;
    ownership_pct: number;
    jurisdiction: string;
    sector: string;
  }>;
  quarterly_estimates?: Array<{
    quarter: string;
    revenue_native: number;
    ebitda_native: number;
    net_income_native: number;
    consensus_status: string;
  }>;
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
  horizon?: string;
  granularity?: "daily" | "weekly" | "monthly" | string;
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

export interface NelsonSiegelInstrument {
  instrument_code: string;
  issuer: string;
  country: string;
  currency: string;
  segment: string;
  maturity_years: number;
  coupon_pct: number;
  observed_yield_pct: number;
  fitted_ns_yield_pct: number;
  spread_vs_curve_bps: number;
  spread_vs_median_bps: number;
  modified_duration: number;
  indicative_price_par100: number;
  source_provider?: string;
  as_of_date?: string;
}

export interface NelsonSiegelYieldResponse {
  nelson_siegel: {
    country: string;
    currency: string;
    median_otnr_yield_pct: number;
    parameters: {
      beta0_level: number;
      beta1_slope: number;
      beta2_curvature: number;
      tau_decay: number;
      rmse_pct: number;
    };
    curve_points: Array<{ maturity_years: number; ns_yield_pct: number }>;
    instruments: NelsonSiegelInstrument[];
  };
  coupon_calendar: {
    country: string;
    horizon_months: number;
    monthly_summary: Array<{
      month: string;
      coupon_events: number;
      redemption_events: number;
      total_events: number;
    }>;
    events: Array<{
      month: string;
      instrument_code: string;
      issuer: string;
      currency: string;
      event_type: "coupon" | "maturity";
      rate_pct: number;
    }>;
  };
  bna_reference_rates: {
    central_bank: string;
    policy_rate_pct: number;
    lending_facility_pct: number;
    absorption_facility_pct: number;
    luibor_overnight_pct: number;
    luibor_3m_pct: number;
    luibor_12m_pct: number;
    gross_reserves_usd_bn: number;
    usd_aoa_official: number;
    eur_aoa_official: number;
    as_of_date: string;
  } | null;
}

export interface MarketSessionSummaryResponse {
  exchange_code: string;
  display_currency: string;
  session_date: string;
  total_instruments: number;
  total_trades_estimated: number;
  total_turnover_display: number;
  equities_turnover_display: number;
  turnover_hhi: number;
  breadth: { advancers: number; decliners: number; unchanged: number };
  segments: Array<{
    code: string;
    label_pt: string;
    label_en: string;
    label_fr: string;
    instruments_count: number;
    turnover_display: number;
  }>;
  treemap_1m: Array<{
    ticker: string;
    company_name: string;
    exchange_code: string;
    weight_pct: number;
    change_1m_pct: number;
    turnover_display: number;
    market_cap_display: number;
  }>;
  session_rows: Array<{
    ticker: string;
    company_name: string;
    exchange_code: string;
    sector: string;
    currency: string;
    latest_price: number;
    price_display: number;
    change_pct: number;
    volume: number;
    turnover_display: number;
    market_cap_display: number;
    estimated_trades: number;
    data_freshness: string;
  }>;
}

export interface OrderBookDepthResponse {
  ticker: string;
  company_name: string;
  display_currency: string;
  reference_price: number;
  best_bid: number;
  best_ask: number;
  spread_bps: number;
  imbalance_pct: number;
  total_bid_qty: number;
  total_ask_qty: number;
  bids: Array<{ level: number; price: number; quantity: number; cumulative_quantity: number }>;
  asks: Array<{ level: number; price: number; quantity: number; cumulative_quantity: number }>;
}

export interface PortfolioHoldingInput {
  code: string;
  name: string;
  asset_class: "equity" | "bond" | "fx_cash";
  currency: string;
  exchange_code: string;
  current_weight_pct: number;
  expected_return_pct: number;
  volatility_pct: number;
  daily_volume_usd: number;
  state_exposure_pct: number;
  usd_linked_pct: number;
  iac_exempt_eligible: boolean;
}

export interface PortfolioTemplateResponse {
  fx_usd_aoa: number;
  recommended_rf_pct?: number;
  rf_benchmarks?: {
    bna_policy_rate_pct: number;
    ns_ao_5y_aoa_pct: number;
    ns_ao_5y_usd_pct: number;
  };
  default_holdings: PortfolioHoldingInput[];
  universe: Omit<PortfolioHoldingInput, "current_weight_pct">[];
}

export interface PortfolioMetricsBundle {
  gross_return_pct: number;
  volatility_pct: number;
  sharpe_ratio: number;
  iac_lei_14_25: {
    effective_rate_pct: number;
    tax_drag_pp: number;
    net_return_pct: number;
    legal_basis: string;
  };
  risk_metrics: {
    var_99_1d_pct: number;
    var_99_10d_pct: number;
    var_99_10d_usd: number;
    cvar_99_10d_pct: number;
  };
  liquidity: {
    weighted_exit_days: number;
    bottleneck_exit_days: number;
    bottleneck_asset_code: string;
    max_exit_days_limit: number;
    within_liquidity_limit: boolean;
    breakdown: Array<{
      code: string;
      weight_pct: number;
      allocated_usd: number;
      daily_volume_usd: number;
      days_to_exit: number;
    }>;
  };
  constraints_check: {
    state_exposure_pct: number;
    max_state_exposure_pct: number;
    within_state_limit: boolean;
    usd_linked_hedge_pct: number;
    aoa_unhedged_pct: number;
  };
  fx_stress_bank: Array<{
    shock_label: string;
    shock_pct: number;
    projected_usd_aoa: number;
    portfolio_usd_change_pct: number;
    portfolio_aoa_change_pct: number;
    portfolio_value_usd: number;
  }>;
}

export interface PortfolioOptimizationResult {
  objective: "max_sharpe" | "min_variance" | "target_return";
  portfolio_value_usd: number;
  rf_pct: number;
  fx_usd_aoa: number;
  bootstrap_runs: number;
  allocations: Array<{
    code: string;
    name: string;
    current_weight_pct: number;
    optimal_weight_pct: number;
    delta_weight_pp: number;
    bootstrap_mean_pct: number;
    bootstrap_p10_pct: number;
    bootstrap_p90_pct: number;
    inclusion_freq_pct: number;
  }>;
  current_portfolio: PortfolioMetricsBundle;
  optimal_portfolio: PortfolioMetricsBundle;
  efficient_frontier: Array<{
    point_index: number;
    return_pct: number;
    volatility_pct: number;
    sharpe: number;
    weights: Array<{ code: string; weight_pct: number }>;
  }>;
}

export interface SavedMarketPortfolio {
  id: string;
  name: string;
  objective: "max_sharpe" | "min_variance" | "target_return";
  base_currency: string;
  target_value_usd: number;
  holdings: PortfolioHoldingInput[];
  constraints?: Record<string, unknown>;
  last_snapshot?: Partial<PortfolioOptimizationResult>;
  updated_at?: string;
}

export interface PortfolioBacktestResult {
  months: number;
  benchmark_label: string;
  series: Array<{
    month_index: number;
    label: string;
    optimal_nav: number;
    current_nav: number;
    benchmark_nav: number;
    optimal_monthly_pct: number;
    benchmark_monthly_pct: number;
  }>;
  summary: {
    optimal_total_return_pct: number;
    current_total_return_pct: number;
    benchmark_total_return_pct: number;
    alpha_vs_benchmark_pp: number;
    optimal_max_drawdown_pct: number;
    current_max_drawdown_pct: number;
    monthly_win_rate_pct: number;
  };
}

export interface MarketResearchBrief {
  id: string;
  category: string;
  exchange_code: string;
  ticker: string;
  country: string;
  published_date: string;
  rating: string;
  target_price_native: number;
  currency: string;
  source: string;
  title_pt: string;
  title_en: string;
  title_fr: string;
  summary_pt: string;
  summary_en: string;
  summary_fr: string;
  catalysts: string[];
}

export interface MarketResearchNote {
  id: string;
  ticker: string;
  stance: "bullish" | "neutral" | "bearish";
  target_price?: number | null;
  title: string;
  thesis_body: string;
  updated_at?: string;
}

export interface MarketResearchHubResponse {
  total: number;
  categories: Array<{ id: string; label_pt: string; label_en: string; label_fr: string }>;
  items: MarketResearchBrief[];
  user_notes: MarketResearchNote[];
  notes_migration_required: boolean;
}

export interface MorningCallIndexCard {
  code: string;
  value: number | null;
  change_1d_pct: number | null;
  currency: string;
}

export interface MorningCallCommodityQuote {
  key: string;
  category?: "energy" | "commodities" | "minerals";
  symbol: string;
  label: string;
  label_pt: string;
  label_en: string;
  unit: string;
  currency: string;
  price: number | null;
  prev_close: number | null;
  change_pct: number | null;
  freshness: string;
  quality_class: string;
  source_provider: string;
}

export interface MorningCallBrentQuote {
  symbol: string;
  label: string;
  price: number;
  prev_close: number | null;
  change_pct: number | null;
  currency: string;
  freshness: string;
  source_provider: string;
}

export interface MorningCallEpisode {
  id: string;
  episode_number: number;
  title: string;
  summary?: string | null;
  air_date: string;
  duration_minutes?: number | null;
  youtube_video_id?: string | null;
  youtube_url?: string | null;
  linkedin_post_url?: string | null;
  facebook_post_url?: string | null;
  chapters?: string[];
  status: "draft" | "scheduled" | "live" | "published" | "archived";
  created_at?: string;
  updated_at?: string;
}

export interface MorningCallEpisodeInput {
  episode_number: number;
  title: string;
  summary?: string | null;
  air_date: string;
  duration_minutes?: number | null;
  youtube_url?: string | null;
  linkedin_post_url?: string | null;
  facebook_post_url?: string | null;
  status: MorningCallEpisode["status"];
}

export interface MorningCallEpisodesResponse {
  items: MorningCallEpisode[];
  migration_required: boolean;
}

export interface MorningCallNewsItem {
  id: string;
  region: "ANGOLA" | "SADC" | "AFRICA" | "MUNDO";
  region_label: string;
  topic: "ECONOMIA" | "FINANÇAS" | "POLÍTICA";
  title: string;
  source: string;
  url: string | null;
  published_at: string | null;
  time_label: string;
  quality_class: string;
}

export interface MorningCallSnapshot {
  program_name: string;
  tagline_pt: string;
  tagline_en: string;
  tagline_fr: string;
  session: {
    state: "pre_market" | "live" | "post_market" | "weekend";
    timezone: string;
    tz_label: string;
    schedule_label: string;
    wat_iso: string;
    wat_time_label: string;
    air_date: string;
    next_start_iso: string;
    countdown_seconds: number;
  };
  chapters: string[];
  contact: {
    website: string;
    whatsapp: string;
    whatsapp_display: string;
  };
  social: {
    youtube_url: string | null;
    linkedin_url: string | null;
    facebook_url: string | null;
    live_youtube_url: string | null;
  };
  episodes?: MorningCallEpisode[];
  featured_episode?: MorningCallEpisode | null;
  episodes_migration_required?: boolean;
  news?: MorningCallNewsItem[];
  indicators: {
    brent: MorningCallBrentQuote | null;
    commodities?: MorningCallCommodityQuote[];
    usd_aoa: number | null;
    eur_aoa: number | null;
    fx_updated_at: string | null;
    ivab_ao: MorningCallIndexCard | null;
    ivab_sadc: MorningCallIndexCard | null;
    sadc_sentiment: string;
    bna_policy_rate_pct: number | null;
    ao_inflation_pct: number | null;
    ao_bt_91d_pct: number | null;
    ao_otnr_5y_pct: number | null;
    histories?: {
      brent?: Array<{ label: string; value: number }>;
      usd_aoa?: Array<{ label: string; value: number }>;
      eur_aoa?: Array<{ label: string; value: number }>;
      ivab_ao?: Array<{ label: string; value: number }>;
      bna_policy_rate?: Array<{ label: string; value: number }>;
      ivab_sadc?: Array<{ label: string; value: number }>;
    };
  };
  data_governance: {
    policy: string;
    note: string;
  };
}
