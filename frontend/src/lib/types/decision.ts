export type DecisionCode = "GO" | "CONDITIONAL_GO" | "REDESIGN" | "DEFER" | "NO_GO";
export type RiskProfile = "bank_conservative" | "dfi_balanced" | "private_equity";
export type AssumptionStatus = "VERIFIED" | "PLAUSIBLE" | "UNVERIFIED" | "INCONSISTENT";
export type LicenseStatus = "not_assessed" | "approved" | "pending" | "refused";

export interface VdiHardGate {
  code: string;
  severity: "blocker" | "conditional";
  consequence: DecisionCode;
  detail: string;
}

export interface VdiAssumptionRow {
  assumption_key: string;
  label: string;
  reported_value: string | number | null;
  unit: string;
  status: AssumptionStatus;
  check_summary: string;
  recommendation: string | null;
  evidence: {
    source: string | null;
    validated_at: string | null;
    validated_by: string | null;
    notes: string | null;
  } | null;
}

export interface VdiStressScenario {
  code: string;
  label: string;
  shock_description: string;
  is_adverse: boolean;
  investment_effective: number;
  val: number;
  tir_pct: number | null;
  dscr_min: number | null;
  payback_years: number | null;
  survives: boolean;
}

export interface VdiAiExplanation {
  decision_narrative: string;
  key_vulnerabilities: string[];
  actionable_roadmap: string[];
  engine: string;
  model: string;
  bound_to_decision: DecisionCode;
}

export interface VdiDecisionOpinionResponse {
  opinion_id: string | null;
  migration_required?: boolean;
  project_name: string;
  decision: DecisionCode;
  decision_label: string;
  risk_profile: RiskProfile;
  hard_gates: VdiHardGate[];
  viri: {
    score: number;
    scale_max: number;
    band: string;
    experimental: boolean;
    disclaimer: string;
    weights: Record<string, number>;
    dimensions: {
      financial_profitability: number;
      adverse_resilience: number;
      assumption_quality: number;
      financing_capacity: number;
      operational_execution: number;
    };
  };
  assumptions_validation: {
    sector_reference: string;
    matrix: VdiAssumptionRow[];
    counts: Record<AssumptionStatus, number>;
    total_checked: number;
    quality_score_0_100: number;
  };
  stress_tests: {
    scenarios: VdiStressScenario[];
    adverse_scenarios_tested: number;
    adverse_scenarios_surviving: number;
    breaking_scenarios: string[];
    resilience_score_0_100: number;
  };
  independent_opinion: {
    opinion_type: string;
    disclaimer: string;
    "1_recommended_decision": {
      code: DecisionCode;
      label: string;
      risk_profile: RiskProfile;
      hard_gate_override_applied: boolean;
    };
    "2_financial_rationale": {
      val: number;
      currency: string;
      tir_pct: number | null;
      hurdle_rate_pct: number;
      dscr_min: number | null;
      dscr_required_min: number | null;
      payback_years: number | null;
      debt_ratio_pct: number;
    };
    "3_technical_and_execution_rationale": {
      project_mode: string;
      horizon_years: number;
      mandatory_license_status: string;
      reconciliation_ok: boolean;
    };
    "5_key_risks": string[];
    "6_conditions_for_approval": string[];
    redesign_recommendations: string[];
    "8_assessment_confidence": {
      level: "ALTA" | "MODERADA" | "BAIXA";
      score_0_100: number;
      note: string;
    };
    "9_accountability": {
      analyst_name: string;
      model_version: string;
      evaluated_at: string;
    };
    "10_limitations": string[];
  };
  ai_explanation?: VdiAiExplanation | null;
  model_version: string;
  evaluated_at: string;
}

export interface VdiHistoryItem {
  id: string;
  project_id: string;
  risk_profile: RiskProfile;
  decision_code: DecisionCode;
  viri_score: number;
  viri_experimental: boolean;
  confidence_level: "ALTA" | "MODERADA" | "BAIXA";
  model_version: string;
  created_at: string;
}

export interface VdiEvidencePayload {
  assumption_key: string;
  status: AssumptionStatus;
  reported_value?: string | number | null;
  source: string;
  notes?: string;
}

export interface VdiAlternativeInput {
  code: string;
  label: string;
  description?: string;
  capex_multiplier: number;
  opex_multiplier: number;
  revenue_multiplier: number;
  implementation_months: number;
  ramp_months: number;
  risk_level?: string;
}

export interface VdiAlternativeResult {
  code: string;
  label: string;
  description: string;
  is_base: boolean;
  is_do_not_invest: boolean;
  is_user_customized: boolean;
  parameters: {
    capex_multiplier: number;
    opex_multiplier: number;
    revenue_multiplier: number;
    implementation_months: number;
    ramp_months: number;
  };
  capital_required: number;
  liquidity_preserved: number;
  val: number;
  tir_pct: number | null;
  dscr_min: number | null;
  payback_years: number | null;
  profitability_index: number;
  risk_level: string;
  economically_viable: boolean;
}

export interface VdiAlternativesComparisonResponse {
  project_name: string;
  currency: string;
  horizon_years: number;
  discount_rate_pct: number;
  min_dscr_required: number | null;
  recommended_code: string;
  recommended_label: string;
  selection_rationale: string;
  using_default_templates: boolean;
  methodology_note: string;
  alternatives: VdiAlternativeResult[];
}

export interface CalculationLineageNode {
  indicator_key: string;
  label: string;
  value: number | null;
  unit: string;
  formula_human: string;
  accounting_standard: string;
  inputs_used: Array<{
    name: string;
    value: string | number | null;
    unit: string;
    source: string;
  }>;
}

export interface CalculationLineageResponse {
  project_name: string;
  currency: string;
  horizon_years: number;
  engine: string;
  audit_sha256: string;
  indicators: CalculationLineageNode[];
}

export interface QuickScreeningResponse {
  screening_level: string;
  project_name: string;
  sector: string;
  country: string;
  currency: string;
  horizon_years: number;
  preliminary_decision: DecisionCode;
  decision_label: string;
  viri_score: number;
  viri_band: string;
  resilience_score: number;
  assumption_quality_score: number;
  key_metrics: {
    vpl: number;
    tir_pct: number | null;
    dscr_min: number | null;
    payback_years: number | null;
    ebitda_margin_pct: number;
  };
  red_flags: string[];
  next_stage_recommendation: string;
  disclaimer: string;
  prefill_project_payload: Record<string, unknown>;
}

export interface BankabilityReadinessResponse {
  project_name: string;
  country: string;
  bankability_readiness_score: number;
  readiness_tier: "PRONTO_COMITE" | "EM_PREPARACAO" | "INCOMPLETO";
  readiness_tier_label: string;
  pillars: {
    data_room_documentation_35: number;
    accounting_integrity_ssot_25: number;
    evidence_and_benchmarks_25: number;
    financial_stress_robustness_15: number;
  };
  observatory_benchmarks_matched: number;
  document_checklist: Array<{
    doc_key: string;
    label: string;
    category: string;
    mandatory: boolean;
    status: "VERIFIED" | "MISSING";
  }>;
  missing_mandatory_docs: string[];
  disclaimer: string;
}

export interface ContinuousRevaluationResponse {
  project_name: string;
  currency: string;
  completion_pct: number;
  schedule_delay_months: number;
  planned_vs_revaluated: {
    capex: { planned: number; actual_eac: number; variance_pct: number | null };
    revenue_annual: { planned: number; actual: number; variance_pct: number | null };
    opex_annual: { planned: number; actual: number; variance_pct: number | null };
    vpl: { planned: number; revaluated: number; delta: number };
    tir_pct: { planned: number | null; revaluated: number | null };
    dscr_min: { planned: number | null; revaluated: number | null };
  };
  forecast_accuracy: {
    overall_mape_pct: number;
    accuracy_band: string;
    deviation_drivers: string[];
  };
  updated_vdi: {
    decision: DecisionCode;
    decision_label: string;
    viri_score: number;
    hard_gates: VdiHardGate[];
  };
  governance_note: string;
}
