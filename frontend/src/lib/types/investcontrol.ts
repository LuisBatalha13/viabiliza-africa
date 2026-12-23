export interface InvestControlBaseline {
  id: string;
  project_id: string;
  version: number;
  is_active: boolean;
  approval_source: string;
  approved_by: string | null;
  approved_at: string;
  currency: string;
  baseline_capex_total: number;
  baseline_opex_annual: number;
  baseline_revenue_y1: number;
  target_npv: number;
  target_irr_pct: number;
  target_payback_years: number;
  target_dscr: number;
  baseline_hash: string;
  notes?: string | null;
}

export interface InvestControlEvm {
  bac: number;
  original_bac: number;
  approved_capex_changes: number;
  approved_opex_changes: number;
  pv: number;
  ev: number;
  ac: number;
  committed: number;
  cv: number;
  sv: number;
  cpi: number | null;
  spi: number | null;
  eac: number | null;
  etc: number | null;
  vac: number | null;
  capex_overrun_pct: number;
  capex_burn_pct: number;
  weighted_physical_pct: number;
}

export interface InvestControlSCurvePoint {
  period: string;
  pv: number;
  ev: number;
  ac: number;
}

export interface InvestControlWbsPackage {
  wbs_code: string;
  title: string;
  phase_gate: string;
  budget_allocation: number;
  physical_pct: number;
  planned_value: number;
  earned_value: number;
  status: string;
}

export interface InvestControlVarianceItem {
  cost_group: "CAPEX" | "OPEX" | "REVENUE";
  code: string;
  category: string;
  description: string;
  baseline_amount: number;
  revised_budget: number;
  committed_amount: number;
  actual_amount: number;
  variance_amount: number;
  variance_pct: number;
  status: string;
}

export interface InvestControlCovenant {
  id: string;
  code: string;
  title: string;
  metric_key: string;
  operator: "gte" | "lte";
  threshold_value: number;
  evaluated_value: number | null;
  blocks_disbursement: boolean;
  status: "compliant" | "warning" | "breached";
}

export interface InvestControlChangeRequest {
  id: string;
  request_type: "capex_adjustment" | "opex_adjustment" | "schedule_extension" | "scope_change";
  title: string;
  justification?: string | null;
  wbs_code?: string | null;
  cost_code?: string | null;
  delta_capex: number;
  delta_opex_annual: number;
  delta_days: number;
  simulated_npv: number | null;
  simulated_irr_pct: number | null;
  simulated_dscr: number | null;
  status: "pending" | "approved" | "rejected";
  decided_at?: string | null;
  decision_notes?: string | null;
  created_at: string;
}

export interface InvestControlChangeSimulation {
  simulated_npv: number;
  simulated_irr_pct: number;
  simulated_dscr: number;
  delta_npv: number;
  delta_irr_pp: number;
}

export interface InvestControlDashboardResponse {
  activated: boolean;
  can_edit?: boolean;
  project_id: string;
  project_name: string;
  company_name: string;
  country?: string;
  sector?: string;
  project_status: string;
  vim_stage: string;
  currency: string;
  baseline: InvestControlBaseline | null;
  evm?: InvestControlEvm;
  s_curve?: InvestControlSCurvePoint[];
  wbs_packages?: InvestControlWbsPackage[];
  variance_items?: InvestControlVarianceItem[];
  erp_actuals?: {
    revenue_actual: number;
    opex_actual: number;
    ebitda_actual: number;
  };
  live_impact?: InvestControlChangeSimulation & { live_dscr: number };
  covenants?: InvestControlCovenant[];
  disbursement_blocked_by_covenants?: boolean;
  change_requests?: InvestControlChangeRequest[];
  progress_logs?: Array<{
    id: string;
    wbs_code: string;
    cost_code?: string | null;
    cost_group: string;
    period_label: string;
    physical_pct: number;
    actual_cost: number;
    revenue_actual: number;
    logged_at: string;
  }>;
  has_bank_financing?: boolean;
  vmico_market_alerts?: {
    country: string;
    sector: string;
    currency: string;
    alerts_count: number;
    max_positive_drift_pct: number;
    estimated_eac_exposure_delta: number;
    projected_eac_with_market_drift: number | null;
    projected_cpi_with_market_drift: number | null;
    alerts: Array<{
      product_code: string;
      product_name: string;
      currency: string;
      baseline_unit_price: number;
      live_market_price: number;
      drift_pct: number;
      severity: "HIGH" | "MEDIUM" | "OPPORTUNITY";
      estimated_eac_impact: number;
      recommendation: string;
    }>;
  } | null;
}

export interface InvestControlPortfolioItem {
  project_id: string;
  project_name: string;
  company_name: string;
  country: string;
  currency: string;
  baseline_version: number;
  approved_at: string;
  vim_stage: string;
  bac: number;
  ac: number;
  ev: number;
  eac: number | null;
  cpi: number | null;
  spi: number | null;
  weighted_physical_pct: number;
  covenant_breaches: number;
  billing_connected: boolean;
}
