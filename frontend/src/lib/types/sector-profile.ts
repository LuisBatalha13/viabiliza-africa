export type UseCaseStatus = "automated" | "partial" | "planned";

export interface SectorUseCase {
  code: string;
  title: string;
  status: UseCaseStatus;
  business_rules: string[];
  outputs: string[];
}

export interface SectorModuleSummary {
  code: string;
  name: string;
  description: string;
  priority: string;
  sectors: string[];
  kpis: string[];
  certifications: string[];
  use_cases: SectorUseCase[];
}

export interface SectorBenchmark {
  key: string;
  label: string;
  value: number;
  unit: string;
}

export interface SectorFieldSpec {
  key: string;
  label_pt: string;
  label_en: string;
  field_type: "number" | "percentage" | "integer" | "currency";
  unit: string;
  default: number;
  min_value: number;
  max_value: number | null;
  required: boolean;
  help_pt?: string;
  help_en?: string;
}

export interface RevenueStreamTemplate {
  key: string;
  name: string;
  name_pt: string;
  name_en: string;
  category: string;
  billing_model: string;
}

export interface OpexSubItemTemplate {
  key: string;
  label: string;
  label_pt: string;
  label_en: string;
}

export interface OpexGroupTemplate {
  key: string;
  label: string;
  label_pt: string;
  label_en: string;
  cost_center: string;
  sub_items: OpexSubItemTemplate[];
  keywords?: string[];
}

export interface OperationalRegulatoryRule {
  code: string;
  country: string;
  title: string;
  rule: string;
  forbidden_pattern?: string;
}

export interface OperationalTaxonomySpec {
  sector: string;
  country: string;
  currency: string;
  macro_tier: "primary" | "secondary" | "tertiary" | "quaternary";
  macro_tier_label: string;
  revenue_stream_templates: RevenueStreamTemplate[];
  opex_group_templates: OpexGroupTemplate[];
  regulatory_rules: OperationalRegulatoryRule[];
}

export interface RevenueStreamInput {
  name: string;
  category: string;
  billing_model: string;
  annual_amount: number;
  growth_rate_pct?: number;
  enabled: boolean;
  regulatory_status: "allowed" | "excluded_by_regulation";
  regulatory_note?: string;
}

export interface OperationalTemplateSpec {
  template_id: string;
  sector: string;
  sector_tier: "primary" | "secondary" | "tertiary" | "quaternary";
  label_pt: string;
  label_en: string;
  supported_sectors: string[];
  default_horizon_years: number;
  regulatory_frameworks: string[];
  operational_fields: SectorFieldSpec[];
  revenue_formula_pt?: string;
  revenue_formula_en?: string;
  opex_formula_pt?: string;
  opex_formula_en?: string;
  capex_categories?: string[];
  opex_categories?: string[];
  operational_taxonomy?: OperationalTaxonomySpec;
}

export interface SadcCountrySectorClassification {
  country: string;
  country_name_pt: string;
  sector: string;
  is_sadc: boolean;
  agency_name: string;
  agency_url: string;
  default_currency: string;
  tags: string[];
  is_promoted: boolean;
  is_structural_need: boolean;
  is_dual_priority: boolean;
  promoted_niches_pt: string[];
  deficit_niches_pt: string[];
  incentive_guidance_pt: string;
  structural_guidance_pt: string;
  advisory_summary_pt: string;
}

export interface SectorProfile {
  project_id: string;
  project_name: string;
  country?: string;
  sadc_classification?: SadcCountrySectorClassification;
  sector: string;
  primary_module: SectorModuleSummary;
  esg_module: SectorModuleSummary;
  related_modules: SectorModuleSummary[];
  catalog: {
    items_count: number;
    items: Array<{
      key: string;
      item_type: string;
      category: string;
      description: string;
      quantity: string;
      unit: string;
    }>;
    has_more: boolean;
  };
  benchmarks: SectorBenchmark[];
  coverage: {
    automated: number;
    partial: number;
    planned: number;
    total_use_cases: number;
    catalog_items: number;
    benchmarks: number;
  };
  business_rules_summary: string[];
  recommended_certifications: string[];
  operational_template?: OperationalTemplateSpec;
  sector_kpis?: import("@/lib/types/project").SectorKpiItem[];
  manual_architecture?: Record<string, unknown>;
}
