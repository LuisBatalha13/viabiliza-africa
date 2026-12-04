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
