import { apiRequest, buildQuery } from "@/lib/api/http-client";

export type ReadinessLevel = "L1_junior_residency" | "L2_certified_operational" | "L3_senior_director";
export type ProfessionalOrder = "OEAng" | "OEA" | "OCPCA" | "OTHER" | "NONE";
export type EducationOrigin = "national_university" | "technical_center" | "foreign_university" | "professional_order";

export interface TalentProfile {
  id: string;
  full_name: string;
  email: string;
  phone?: string | null;
  country_code: string;
  nationality_code: string;
  education_origin: EducationOrigin;
  institution_name: string;
  professional_order: ProfessionalOrder;
  order_license_number?: string | null;
  specialty_sector: string;
  readiness_level: ReadinessLevel;
  years_practical_experience: number;
  practical_residency_completed: boolean;
  opt_in_consent_granted: boolean;
  verification_status: string;
  availability_status: string;
  bio_summary?: string | null;
}

export interface IndustrialOemItem {
  oem_code: string;
  manufacturer_name: string;
  origin_country: string;
  sector_code: string;
  equipment_name: string;
  hs_code_suggested: string;
  fob_price_usd: number;
  estimated_freight_sadc_usd: number;
  lead_time_days: number;
  sgs_bv_inspection_included: boolean;
  spare_parts_24m_included: boolean;
  local_engineer_training_included: boolean;
  warranty_months: number;
  leasing_eligible: boolean;
  specs_summary?: string | null;
}

export interface LeasingSimulationResult {
  oem_code: string;
  equipment_name: string;
  manufacturer_name: string;
  hs_code_suggested: string;
  destination_country: string;
  destination_port: string;
  quantity: number;
  vci_breakdown: {
    fob_total_usd: number;
    freight_total_usd: number;
    insurance_total_usd: number;
    cif_total_usd: number;
    customs_duty_usd: number;
    vat_usd: number;
    total_duties_and_taxes_usd: number;
    port_and_clearance_usd: number;
    sgs_bv_inspection_usd: number;
    vci_landed_cost_total_usd: number;
    investment_incentive_applied: boolean;
  };
  tripartite_leasing: {
    financing_partner_type: string;
    financing_partner_label: string;
    annual_rate_usd_pct: number;
    lease_term_months: number;
    down_payment_pct: number;
    down_payment_usd: number;
    financed_principal_usd: number;
    estimated_monthly_lease_usd: number;
    total_cost_over_lease_usd: number;
    regulatory_model: string;
  };
  quality_and_talent_safeguards: {
    sgs_bv_inspection_mandatory: boolean;
    spare_parts_24m_mandatory: boolean;
    local_engineer_training_mandatory: boolean;
    warranty_months: number;
  };
}

export interface TripartiteLeasingRequestItem {
  id: string;
  oem_code: string;
  equipment_name: string;
  destination_country: string;
  quantity: number;
  estimated_vci_landed_cost_usd: number;
  financing_partner_type: string;
  lease_term_months: number;
  estimated_monthly_lease_usd: number;
  status: string;
  created_at: string;
}

export const talentApi = {
  listPool: (params?: { country?: string; sector?: string; order?: string; level?: string }) =>
    apiRequest<{ items: TalentProfile[]; total: number; migration_required?: boolean }>(
      `/talent/pool${buildQuery(params || {})}`,
      "GET",
    ),

  registerOptIn: (payload: {
    full_name: string;
    email: string;
    phone?: string;
    country_code: string;
    nationality_code: string;
    education_origin: EducationOrigin;
    institution_name: string;
    professional_order: ProfessionalOrder;
    order_license_number?: string;
    specialty_sector: string;
    readiness_level: ReadinessLevel;
    years_practical_experience: number;
    opt_in_consent_granted: boolean;
    bio_summary?: string;
  }) => apiRequest<{ profile: TalentProfile; opt_in_recorded: boolean }>("/talent/opt-in", "POST", payload),
};

export const industrialBridgeApi = {
  listOemCatalog: (sector?: string) =>
    apiRequest<{
      sectors: Array<{ id: string; label_pt: string }>;
      financing_partners: Array<{ id: string; label_pt: string; annual_rate_usd_pct: number }>;
      supported_countries: string[];
      items: IndustrialOemItem[];
      total: number;
      migration_required?: boolean;
    }>(`/industrial/oem-catalog${buildQuery({ sector })}`, "GET"),

  simulateLeasing: (payload: {
    oem_code: string;
    destination_country: string;
    quantity: number;
    financing_partner_type: string;
    lease_term_months: number;
    down_payment_pct: number;
    apply_investment_incentive: boolean;
  }) => apiRequest<LeasingSimulationResult>("/industrial/leasing/simulate", "POST", payload),

  createLeasingRequest: (payload: {
    oem_code: string;
    destination_country: string;
    quantity: number;
    financing_partner_type: string;
    lease_term_months: number;
    down_payment_pct: number;
    apply_investment_incentive: boolean;
    local_engineers_assigned: boolean;
    notes?: string;
  }) =>
    apiRequest<{ request: TripartiteLeasingRequestItem; simulation: LeasingSimulationResult }>(
      "/industrial/leasing/requests",
      "POST",
      payload,
    ),

  listLeasingRequests: () =>
    apiRequest<{ items: TripartiteLeasingRequestItem[]; total: number; migration_required?: boolean }>(
      "/industrial/leasing/requests",
      "GET",
    ),
};
