export interface ImportOriginCountry {
  country: string;
  share_pct: number;
}

export interface ImportHistoryPoint {
  period: string;
  import_value_aoa: number;
  import_value_usd: number;
  yoy_growth: number;
  structure_pct: number;
}

export interface ImportCategoryMetric {
  category_code: string;
  name_pt: string;
  name_en: string;
  latest_period: string;
  latest_period_type: string;
  latest_import_aoa: number;
  latest_import_usd: number;
  annualized_import_aoa: number;
  annualized_import_usd: number;
  structure_pct: number;
  ics_pct: number;
  yoy_growth_pct: number;
  iti_pct: number;
  projects_count: number;
  upstream_projects_count: number;
  downstream_projects_count: number;
  gross_substitution_aoa: number;
  net_fx_substitution_aoa: number;
  import_gap_aoa: number;
  scr_gross_pct: number;
  scr_net_pct: number;
  scr_band: "insufficient" | "in_progress" | "sufficient";
  imi_pct: number;
  pressure_score: number;
  pressure_rank: number;
  origin_country_top5: ImportOriginCountry[];
  continent_share: Record<string, number>;
  concentration_risk: boolean;
  source: string;
  data_status: string;
  history: ImportHistoryPoint[];
}

export interface IndustrializationOpportunity {
  opportunity_id: string;
  province_code: string;
  province_label: string;
  commodity_tag: string;
  commodity_label_pt: string;
  commodity_label_en: string;
  commodity_label_fr?: string;
  ine_category_code: string;
  ine_category_name: string;
  downstream_target_sector: string;
  upstream_projects_count: number;
  downstream_projects_count: number;
  processing_coverage_pct: number;
  upstream_annual_value_aoa: number | null;
  upstream_physical_qty: number | null;
  privacy_masked: boolean;
  ine_imi_pct: number;
  ine_yoy_growth_pct: number;
  ine_ics_pct: number;
  opportunity_score: number;
  recommended_plant_pt: string;
  recommended_plant_en: string;
  recommended_plant_fr?: string;
  hs_prefix: string | null;
  prefill_query: string;
}

export interface ImportAlertItem {
  id: string;
  alert_type: "high_imi" | "yoy_surge" | "origin_concentration" | "agro_industrial_gap";
  severity: "critical" | "high" | "medium";
  category_code: string | null;
  province: string | null;
  commodity_tag: string | null;
  title: string;
  summary: string;
  recommendation: string | null;
  metrics: Record<string, unknown>;
  status: "active" | "acknowledged" | "resolved";
  dedup_key: string;
  created_at: string | null;
  updated_at: string | null;
  acknowledged_at: string | null;
}

export interface ImportAlertRuleItem {
  id: string;
  user_id: string;
  rule_type: "high_imi" | "yoy_surge" | "origin_concentration" | "agro_industrial_gap";
  category_code: string | null;
  province: string | null;
  threshold_value: number;
  notify_in_app: boolean;
  is_active: boolean;
  created_at: string | null;
}

export interface ImportStatisticRecord {
  id: string;
  category_code: string;
  hs_code: string | null;
  product_label: string | null;
  period: string;
  period_type: "monthly" | "quarterly" | "annual";
  period_date: string;
  import_value_aoa: number;
  import_value_usd: number | null;
  exchange_rate_bna: number | null;
  structure_pct: number;
  yoy_growth: number;
  origin_country_top5: ImportOriginCountry[];
  continent_share: Record<string, number>;
  source: string;
  source_document: string | null;
  data_status: "preliminary" | "definitive";
  updated_at: string | null;
}

export interface ImportDashboardResponse {
  latest_period: string | null;
  summary: {
    total_annualized_import_aoa: number;
    total_annualized_import_usd: number;
    total_gross_substitution_aoa: number;
    total_net_fx_substitution_aoa: number;
    overall_scr_net_pct: number;
    overall_imi_pct: number;
    avg_iti_pct: number;
    categories_count: number;
    blind_spots_count: number;
    origin_concentration_count: number;
    top_pressure_category: string | null;
  };
  categories: ImportCategoryMetric[];
  industrialization_opportunities: IndustrializationOpportunity[];
  origin_concentration_risks: {
    category_code: string;
    category_name: string;
    country: string;
    share_pct: number;
  }[];
  alerts: ImportAlertItem[];
  active_alerts_count: number;
  alert_rules: ImportAlertRuleItem[];
  category_catalog: {
    code: string;
    name_pt: string;
    name_en: string;
    mapped_sectors: string[];
    default_conversion_rate: number;
  }[];
  commodity_catalog: {
    tag: string;
    label_pt: string;
    label_en: string;
    category_code: string;
    downstream_sector: string;
    recommended_plant_pt: string;
    hs_prefix: string | null;
  }[];
  permissions: {
    can_manage_statistics: boolean;
    can_evaluate_alerts: boolean;
    can_resolve_alerts: boolean;
    reveal_entity_details: boolean;
  };
}
