export interface AfricanExchangeSpec {
  code: string;
  name_pt: string;
  name_en: string;
  name_fr?: string;
  country: string;
  currency: string;
  regulator: string;
  min_audit_years: number;
  accounting_standard: string;
  segments_pt: string[];
  segments_en: string[];
  benchmark_pe: number;
  benchmark_ev_ebitda: number;
  benchmark_pbv: number;
  free_float_min_pct: number;
}

export interface IpoChecklistItem {
  code: string;
  pillar: string;
  group: string;
  label_pt: string;
  label_en: string;
  label_fr?: string;
}

export interface IpoDeliverableSpec {
  code: string;
  doc_type: string;
  label_pt: string;
  label_en: string;
  label_fr?: string;
}

export interface IpoCatalogResponse {
  has_access: boolean;
  plan_required: string;
  exchanges: AfricanExchangeSpec[];
  selected_exchange: AfricanExchangeSpec;
  checklist_template: IpoChecklistItem[];
  deliverables: IpoDeliverableSpec[];
}

export interface IpoHistoricalYear {
  year: string;
  audited: boolean;
  revenue: number;
  cogs?: number;
  gross_profit?: number;
  opex?: number;
  ebitda: number;
  depreciation?: number;
  ebit?: number;
  interest?: number;
  ebt?: number;
  taxes?: number;
  net_income: number;
  cash?: number;
  receivables?: number;
  inventory?: number;
  current_assets?: number;
  fixed_assets?: number;
  total_assets: number;
  current_liabilities?: number;
  debt_total?: number;
  total_liabilities?: number;
  equity: number;
  cfo?: number;
  cfi?: number;
  cff?: number;
  fcf: number;
  ratios?: {
    current_ratio: number;
    quick_ratio: number;
    debt_ratio_pct: number;
    debt_to_equity: number;
    roa_pct: number;
    roe_pct: number;
    roi_pct: number;
    ebitda_margin_pct: number;
    net_margin_pct: number;
  };
}

export interface IpoFootballFieldItem {
  method: string;
  low: number;
  mid: number;
  high: number;
}

export interface IpoValuationResult {
  company_name: string;
  exchange: AfricanExchangeSpec;
  country: string;
  currency: string;
  sector: string;
  historical: {
    years: IpoHistoricalYear[];
    years_count: number;
    latest: IpoHistoricalYear;
    historical_revenue_cagr_pct: number;
    historical_ebitda_cagr_pct: number;
  };
  macro_wacc_capm: {
    wacc_pct: number;
    cost_of_equity_ke_pct: number;
    beta_levered: number;
    risk_free_rate_pct: number;
    equity_risk_premium_pct: number;
    country_risk_premium_pct: number;
    tax_rate_pct: number;
    inflation_pct: number;
    gdp_growth_pct: number;
  };
  projections: {
    horizon_years: number;
    revenue_growth_pct: number;
    ebitda_margin_pct: number;
    years: Array<{
      year: string;
      revenue: number;
      ebitda: number;
      ebit: number;
      net_income: number;
      fcff: number;
      pv_fcff: number;
    }>;
  };
  dcf: {
    enterprise_value_dcf: number;
    equity_value_dcf: number;
    equity_value_gordon: number;
    equity_value_exit: number;
    net_debt: number;
    scenarios: Record<string, { label: string; ev: number; equity_value: number }>;
    sensitivity_wacc_g: Array<Record<string, number>>;
  };
  multiples: {
    peers: Array<{
      name: string;
      exchange: string;
      ev_ebitda: number;
      ev_revenue: number;
      pe: number;
      peg: number;
      pbv: number;
      psales: number;
    }>;
    median_ev_ebitda: number;
    median_ev_revenue: number;
    median_pe: number;
    median_peg: number;
    median_pbv: number;
    median_psales: number;
    implied_equity_ev_ebitda: number;
    implied_equity_pe: number;
    implied_equity_pbv: number;
    implied_equity_median: number;
  };
  nav: {
    net_asset_value: number;
    fair_value_tangible_assets: number;
    intangible_assets_value: number;
    total_liabilities_adjusted: number;
  };
  sotp: {
    segments: Array<{ name: string; ebitda: number; multiple: number; implied_ev: number }>;
    total_segment_ev: number;
    sotp_equity_value: number;
  };
  football_field: IpoFootballFieldItem[];
  ipo_offer: {
    valuation_pre_money: number;
    capital_to_raise: number;
    valuation_post_money: number;
    enterprise_value_implied: number;
    existing_shares: number;
    new_shares_issued: number;
    post_money_shares: number;
    share_price_low: number;
    share_price_mid: number;
    share_price_high: number;
    actual_free_float_pct: number;
    dilution_pct: number;
    eps_latest: number;
    use_of_proceeds: Record<string, number>;
  };
  market: {
    tam: number;
    sam: number;
    som: number;
    market_share_pct: number;
    market_cagr_pct: number;
  };
  fintech: {
    enabled: boolean;
    registered_users: number;
    active_users: number;
    mau: number;
    dau: number;
    stickiness_dau_mau_pct: number;
    churn_rate_monthly_pct: number;
    arpu_monthly: number;
    cac: number;
    ltv: number;
    ltv_cac_ratio: number;
    cac_payback_months: number;
  };
  esg: {
    emissions_tco2e: number;
    renewable_energy_pct: number;
    female_leadership_pct: number;
    training_hours_per_employee: number;
    esg_compliance_score: number;
  };
  readiness: {
    score_pct: number;
    completed_items: number;
    in_progress_items: number;
    total_items: number;
    min_audit_years_required: number;
    audit_years_met: boolean;
    recommendation_pt: string;
    recommendation_en: string;
  };
}

export interface IpoDataroomFileItem {
  id: string;
  mandate_id: string;
  checklist_code?: string | null;
  folder: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  sha256_hash: string;
  uploaded_by_email?: string | null;
  created_at?: string | null;
}

export interface FxRatesSnapshot {
  base: string;
  source: string;
  updated_at: string;
  total: number;
  rates: Record<string, number>;
  items: Array<{
    currency_code: string;
    units_per_usd: number;
    aoa_equivalent: number;
  }>;
}

export interface IpoMandate {
  id: string;
  owner_id: string;
  company_name: string;
  exchange_code: string;
  listing_segment?: string | null;
  country: string;
  currency: string;
  sector: string;
  is_fintech: boolean;
  auditor_name?: string | null;
  legal_advisor?: string | null;
  lead_coordinator?: string | null;
  historical_financials: IpoHistoricalYear[];
  valuation_inputs: Record<string, unknown>;
  readiness_checklist: Record<string, string>;
  last_valuation_result: IpoValuationResult;
  status: string;
  last_calculated_at?: string | null;
  updated_at?: string | null;
}
