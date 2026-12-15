import type { GeoSiteTelemetry } from "@/lib/types/geo";

export interface OwnerSummary {

  id: string;

  email: string;

  full_name: string;

}



export interface Project {

  id: string;

  owner_id: string;

  owner: OwnerSummary | null;

  name: string;

  description: string | null;

  company_name: string;

  company_tax_id: string | null;

  sector: string;

  sector_label: string;

  country: string;

  country_label: string;

  currency: string;

  promoter_type?: string;

  client_company_id?: string | null;

  vim_stage?: string;

  study_tier?: string;

  project_mode?: string;

  opportunity_profile?: VimOpportunityProfile | null;

  viri_assessment?: Record<string, unknown> | null;

  bankable_dossier?: Record<string, unknown> | null;

  investment_amount: string;

  project_horizon_years: number;

  discount_rate: string | null;

  status: string;

  status_label: string;

  has_approved_budget: boolean;

  is_owner: boolean;

  is_shared: boolean;

  my_access?: {
    permission: string;
    job_title?: string | null;
    effective_capabilities: Record<string, boolean>;
  } | null;

  shares_count: number;

  created_at: string;

  updated_at: string;

  bank_code?: string | null;

  bank_rate_label?: string | null;

  bank_rate_source_url?: string | null;

  rep_full_name?: string | null;

  rep_email?: string | null;

  rep_id_number?: string | null;

  rep_phone?: string | null;

  rep_role?: string | null;

  company_province?: string | null;

  company_province_label?: string | null;

  company_municipality?: string | null;

  company_municipality_label?: string | null;

  company_address?: string | null;

  company_activity?: string | null;

  company_phone?: string | null;

  company_email?: string | null;

  company_website?: string | null;

  company_latitude?: string | null;

  company_longitude?: string | null;

  geocode_verified?: boolean;

  geocode_source?: string | null;

  financing_type?: string | null;

  financing_type_label?: string | null;

  loan_term_months?: number | null;

  bank_branch?: string | null;

  /** Soma automática de todas as saídas (cost items) */

  spent_total?: string;

  matched_import_categories?: string[];

  commodity_tags?: string[];

  hs_code?: string | null;

  /** Saldo disponível = investimento − saídas */

  remaining_balance?: string;

  capex_spent?: string;

  opex_spent?: string;

  mission?: string | null;
  vision?: string | null;
  core_values?: string[];
  swot_analysis?: SwotAnalysis;
  risk_register?: RiskItem[];
  aipex_incentives?: AipexIncentive[];
  strategic_generated_at?: string | null;
}

export interface SwotAnalysis {
  strengths?: string[];
  weaknesses?: string[];
  opportunities?: string[];
  threats?: string[];
}

export interface RiskItem {
  code: string;
  title: string;
  severity: string;
  mitigation: string;
}

export interface AipexIncentive {
  code: string;
  title: string;
  description: string;
  benefit_type: string;
}

export interface ExtractedCompanyFields {
  nif: string | null;
  company_name: string | null;
  email: string | null;
  phone: string | null;
  address: string | null;
  activity: string | null;
  province?: string | null;
  municipality?: string | null;
  share_capital?: string | null;
  partners?: string[];
  capex_items?: Array<{ name?: string; description?: string; quantity: number; unit_price: number; total: number; category?: string }>;
  total_budget?: number | null;
  supplier_name?: string | null;
  supplier_nif?: string | null;
  currency?: string | null;
  document_type?: string;
  financial_metrics?: {
    revenue?: string;
    opex?: string;
    ebitda?: string;
    net_income?: string;
    total_assets?: string;
    total_debt?: string;
    equity?: string;
    cash?: string;
    numeric?: {
      revenue?: number;
      opex?: number;
      ebitda?: number;
      net_income?: number;
      total_assets?: number;
      total_debt?: number;
      equity?: number;
      cash?: number;
    };
  };
  text_preview?: string;
  fields_found?: number;
}



export interface ProjectShare {

  id: string;

  project_id: string;

  user_id: string;

  user_email: string;

  user_full_name: string;

  user_role: string;

  shared_by: string;

  shared_by_name: string;

  permission: string;

  created_at: string;

}



export interface PaginatedProjects {

  items: Project[];

  total: number;

  limit: number;

  offset: number;

}



export interface MetadataOption {

  value: string;

  label: string;

  website?: string;

  logo?: string;

  latitude?: number;

  longitude?: number;

}



export interface DeliverableFormatOption {
  id:
    | "feasibility_study"
    | "investment_memo"
    | "equity_valuation"
    | "business_case"
    | "bank_financing"
    | "ppp_project"
    | "project_finance"
    | "ifc_afdb_bda_dossier"
    | "executive_summary_2p";
  label_pt: string;
  label_en: string;
  badge_pt: string;
  badge_en: string;
  audience_pt: string;
  audience_en?: string;
}

export interface AngolaSadcScenarioSpec {
  code: "conservative" | "base" | "optimistic";
  label_pt: string;
  label_en: string;
  revenue_growth_rate: number;
  inflation_rate: number;
  revenue_adjustment_pct: number;
  opex_adjustment_pct: number;
  description_pt: string;
}

export interface ProjectMetadata {

  sectors: MetadataOption[];

  countries: MetadataOption[];

  currencies: MetadataOption[];

  statuses: MetadataOption[];

  promoter_types?: Array<{ value: string; label: string; label_en?: string; label_fr?: string }>;

  share_permissions: MetadataOption[];

  banks: MetadataOption[];

  provinces: MetadataOption[];

  financing_types: MetadataOption[];

  deliverable_formats?: DeliverableFormatOption[];

  angola_sadc_scenarios?: AngolaSadcScenarioSpec[];

  standard_horizons?: number[];

  discount_rate_range?: number[];

  legal_asset_classes?: Array<{
    code: string;
    label_pt: string;
    label_en: string;
    rate_pct: number;
    useful_life_years: number;
    depreciable: boolean;
    pgc_account: string;
    legal_note: string;
  }>;

  cost_centers?: Array<{
    code: string;
    label_pt: string;
    label_en: string;
    nature: string;
    nature_label: string;
  }>;

  vim?: VimMetadata;

  sadc_intelligence?: {
    agencies: Record<
      string,
      {
        country: string;
        country_name_pt: string;
        agency_name: string;
        agency_url: string;
        default_currency: string;
        is_sadc: boolean;
      }
    >;
    country_sector_matrix: Record<
      string,
      Record<
        string,
        {
          tags: string[];
          promoted_niches_pt: string[];
          deficit_niches_pt: string[];
          promoted_note_pt: string;
          promoted_note_en?: string;
          promoted_note_fr?: string;
          deficit_note_pt: string;
          deficit_note_en?: string;
          deficit_note_fr?: string;
        }
      >
    >;
    classification_tags?: Array<{
      code: string;
      label_pt: string;
      label_en: string;
      description_pt: string;
    }>;
  };

}



export interface CreateProjectPayload {

  name: string;

  description?: string;

  quick_mode?: boolean;

  company_name?: string;

  company_tax_id?: string;

  sector: string;

  country: string;

  currency: string;

  promoter_type?: string;

  client_company_id?: string | null;

  vim_stage?: string;

  study_tier?: string;

  project_mode?: string;

  investment_amount: string;

  project_horizon_years?: number;

  discount_rate?: string;

  bank_code?: string;

  bank_rate_label?: string;

  bank_rate_source_url?: string;

  rep_full_name?: string;

  rep_email?: string;

  rep_id_number?: string;

  rep_phone?: string;

  rep_role?: string;

  company_province?: string;

  company_municipality?: string;

  company_address?: string;

  company_activity?: string;

  company_phone?: string;

  company_email?: string;

  company_website?: string;

  company_latitude?: string;

  company_longitude?: string;

  geocode_verified?: boolean;

  geocode_source?: string;

  financing_type?: string;

  loan_term_months?: number;

  bank_branch?: string;

}



export type UpdateProjectPayload = Partial<CreateProjectPayload>;



export interface CompanyNifLookup {
  nif: string;
  company_name: string;
  address: string | null;
  activity: string | null;
  status: string | null;
  source_url: string;
  fields: Record<string, string>;
  province?: string | null;
  municipality?: string | null;
  phone?: string | null;
  email?: string | null;
}



export interface BankDiscountRate {

  bank_code: string;

  bank_name: string;

  discount_rate: string;

  product_label: string;

  source_url: string;

  currency: string;

}



export interface BankBranchOption {

  value: string;

  label: string;

  province: string;

  municipality: string;

  address: string;

  description: string;

}



export interface BankBranchesResponse {

  bank_code: string;

  items: BankBranchOption[];

  total: number;

}



export interface GeocodeResult {

  latitude: string;

  longitude: string;

  formatted_address: string;

  source: string;

  verified: boolean;

  telemetry?: GeoSiteTelemetry | null;

}



export interface AngolaValidationResult {

  valid: boolean;

  message: string;

  source: string;

  operator?: string | null;

  normalized_value?: string | null;

}



export interface MunicipalitiesResponse {

  municipalities: MetadataOption[];

}

export interface BankableChapterItem {
  number: number;
  key: string;
  title_pt: string;
  title_en: string;
  desc_pt: string;
  desc_en?: string;
}

export interface SectorKpiItem {
  key: string;
  label_pt: string;
  label_en: string;
  value: number | string;
  unit: string;
  formula: string;
}

export interface BankableDossierData {
  commercial: {
    target_buyers: string;
    buyers_count: number;
    geography: string;
    purchase_frequency_annual: number;
    market_growing: boolean;
    has_substitutes: boolean;
    substitutes_note: string;
    tam_aoa: number;
    sam_aoa: number;
    som_aoa: number;
    market_total_sales_aoa: number;
    market_initial_value_aoa: number;
    market_final_value_aoa: number;
    market_growth_years: number;
    target_client_profile: string;
    avg_client_income_aoa: number;
    buying_behavior: string;
    willingness_to_pay_aoa: number;
    avg_ticket_aoa: number;
    customer_lifetime_years: number;
  };
  technical: {
    location_adequate: boolean;
    location_rationale: string;
    has_power: boolean;
    has_water: boolean;
    has_road_access: boolean;
    distance_to_market_km: number;
    logistics_cost_annual_aoa: number;
    avg_transport_time_hours: number;
    installed_capacity: number;
    utilized_capacity: number;
    capacity_unit: string;
    is_scalable: boolean;
    scalability_note: string;
  };
  operational: {
    executing_entity: string;
    has_qualified_hr: boolean;
    processes_documented: boolean;
    annual_output_units: number;
    workers_count: number;
    operational_efficiency_pct: number;
    lead_time_days: number;
  };
  financial_structure: {
    capex_breakdown: {
      land_aoa: number;
      infrastructure_aoa: number;
      equipment_aoa: number;
      software_aoa: number;
      licenses_aoa: number;
      working_capital_aoa: number;
    };
    unit_price_aoa: number;
    variable_unit_cost_aoa: number;
    fixed_costs_annual_aoa: number;
    dscr_target: number;
  };
  governance: {
    has_board: boolean;
    has_audit: boolean;
    has_internal_policies: boolean;
    has_segregation_of_duties: boolean;
    directors_count: number;
    annual_board_meetings: number;
    compliance_incidents: number;
  };
  esg: {
    environmental_impact_note: string;
    has_emissions: boolean;
    co2_tons_year: number;
    water_consumption_m3_year: number;
    renewable_energy_pct: number;
    jobs_created: number;
    women_count: number;
    youth_count: number;
    annual_trainings: number;
    audits_per_year: number;
    compliance_score_pct: number;
    has_ethics_code: boolean;
  };
  angola_sadc: {
    scenario_profile: string;
    horizon_preset: number;
    discount_rate_pct: number;
  };
}

export interface BankableDiagnosticsSummary {
  commercial: BankableDossierData["commercial"] & {
    company_sales_aoa: number;
    cagr_pct: number;
    market_share_pct: number;
    penetration_som_pct: number;
    client_ltv_aoa: number;
  };
  technical: BankableDossierData["technical"] & {
    utilization_pct: number;
    infra_readiness_pct: number;
  };
  operational: BankableDossierData["operational"] & {
    productivity_per_worker: number;
    revenue_per_worker_aoa: number;
    operational_readiness_pct: number;
  };
  financial: {
    capex_breakdown: BankableDossierData["financial_structure"]["capex_breakdown"];
    break_even_units: number | null;
    dscr_bankable_target: number;
    dscr_bna_minimum: number;
    dscr_bankable_compliant: boolean;
    dscr_bna_compliant: boolean;
  };
  governance: BankableDossierData["governance"] & {
    governance_score_pct: number;
  };
  esg: BankableDossierData["esg"] & {
    women_pct: number;
    youth_pct: number;
    esg_score_pct: number;
  };
  bankability_index?: {
    overall_score_pct: number;
    tier_pt: string;
    tier_en: string;
    pending_actions: string[];
    pillar_scores: Record<string, number>;
  };
  chapters: BankableChapterItem[];
}

export interface VimSupportStudy {
  code: string;
  title_pt: string;
  title_en: string;
}

export interface VimMetadata {
  methodology: string;
  version: string;
  index_name: string;
  stages: Array<{ value: string; order: number; label: string; label_pt: string; label_en: string }>;
  study_tiers: Array<{
    value: string;
    label: string;
    label_pt: string;
    label_en: string;
    error_margin_pct: number;
    study_cost_range_pct: string;
    support_studies: VimSupportStudy[];
  }>;
  project_modes: Array<{ value: string; label: string; label_pt: string; label_en: string }>;
  viri_classes: Array<{ code: string; min_score: number; gate: string; desc: string }>;
}

export interface VimOpportunityProfile {
  generated_at?: string;
  methodology?: string;
  study_tier?: string;
  error_margin_pct?: number;
  project_mode?: string;
  gate_decision?: string;
  gate_label?: string;
  scores?: {
    opportunity_score: number;
    sector_attractiveness_score: number;
    market_potential_score: number;
  };
  concept_note?: {
    project_name: string;
    company_name: string;
    sector_label: string;
    country_name: string;
    currency: string;
    indicative_investment: number;
    capex_low_minus_30: number;
    capex_high_plus_30: number;
    estimated_study_budget_range: string;
    macro_thesis: string;
    global_context: string;
    national_strategy: string;
    regulator: string;
    import_substitution_potential_pct: number;
    indirect_jobs_multiplier: number;
  };
  acip_reference_items?: Array<{
    product_code: string;
    name_pt: string;
    name_en: string;
    category: string;
    unit: string;
    base_price_aoa: number;
  }>;
  recommended_support_studies?: VimSupportStudy[];
}

export interface VimAssessmentResponse {
  methodology: {
    name: string;
    version: string;
    index_name: string;
    current_stage: string;
    current_stage_label: string;
    study_tier: string;
    study_tier_label: string;
    error_margin_pct: number;
    study_cost_range_pct: string;
    project_mode: string;
    project_mode_label: string;
    support_studies: VimSupportStudy[];
  };
  viri: {
    viri_score: number;
    viri_class: "A+" | "A" | "B" | "C" | "D";
    viri_gate: string;
    viri_label: string;
    vuiff_score: number;
    vuiff_rating: string;
    vuiff_decision: string;
    pillars: Array<{ key: string; label: string; weight_pct: number; score: number; weighted_points: number }>;
    conditions: string[];
    next_steps: string[];
  };
  stages: Array<{ code: string; order: number; label: string; status: "completed" | "in_progress" | "pending" }>;
  modules: Array<{ code: string; name: string; vim_stage: string; status: string }>;
  validation_lab: {
    has_runs: boolean;
    runs_count: number;
    latest_accuracy_pct: number | null;
    latest_status: string | null;
    latest_grade: string | null;
  };
  opportunity_profile: VimOpportunityProfile | null;
  expansion_summary?: import("@/lib/types/analysis").ExpansionSummary | null;
  dual_currency_summary?: import("@/lib/types/analysis").DualCurrencySummary | null;
  ecba_summary?: import("@/lib/types/analysis").EcbaSummary | null;
}

export interface BankableDossierResponse {
  project_id: string;
  sector: string;
  dossier: BankableDossierData;
  diagnostics: BankableDiagnosticsSummary;
  sector_kpis: SectorKpiItem[];
}


