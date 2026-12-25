import { apiBlobPost, apiRequest } from "@/lib/api/http-client";

export interface CustomsCountryProfile {
  country: string;
  name: string;
  customs_union: string;
  authority: string;
  currency: string;
  vat_base_default: string[];
  ports: string[];
}

export interface CustomsEstimatePayload {
  destination_country: string;
  export_country: string;
  origin_country: string;
  incoterm: "EXW" | "FOB" | "CFR" | "CIF" | "DDP";
  currency: string;
  quantity: number;
  purchase_price_per_unit: number;
  freight: number;
  insurance: number;
  local_logistics: number;
  other_expenses: number;
  vat_recoverable: boolean;
  product_description?: string;
  hs_code?: string;
  importer_name?: string;
  tariff_rule?: {
    import_duty_pct: number;
    iec_excise_pct: number;
    vat_pct: number;
    other_fees_pct: number;
    validation_status: string;
    legal_reference?: string;
  };
  benefits?: Array<{
    effect_target: "taxable_base" | "import_duty" | "iec" | "vat";
    reduction_pct: number;
    eligible_confirmed: boolean;
  }>;
}

export interface CustomsEstimateResult {
  disclaimer: string;
  destination_country: string;
  export_country: string;
  origin_country: string;
  customs_union: string;
  authority: string;
  incoterm: string;
  currency: string;
  quantity: number;
  rule_status: string;
  is_rule_confirmed: boolean;
  intra_sacu_movement: boolean;
  values: {
    fob_value: number;
    freight_added: number;
    insurance_added: number;
    cif_value: number;
    customs_value: number;
    import_duty: number;
    iec: number;
    vat_base: number;
    vat: number;
    vat_recoverable: boolean;
    other_fees: number;
    local_logistics: number;
    other_expenses: number;
    potential_unconfirmed_benefit_savings: number;
    cash_outlay_total: number;
    cash_outlay_per_unit: number;
    economic_cost_total: number;
    economic_cost_per_unit: number;
  };
  traceability: Array<{
    line: string;
    base: number;
    rate_pct: number;
    amount: number;
    status: string;
    source?: string | null;
  }>;
  warnings: string[];
}

export interface CustomsVarianceResult {
  country: string;
  currency: string;
  hs_code?: string | null;
  evidence_level: string;
  estimated_total: number;
  actual_total: number;
  abs_delta: number;
  pct_delta: number | null;
  mape_pct: number | null;
  line_variances: Array<{
    component: string;
    estimated: number;
    actual: number;
    abs_delta: number;
    pct_delta: number | null;
  }>;
}

export const customsApi = {
  listProfiles() {
    return apiRequest<{ count: number; profiles: CustomsCountryProfile[] }>("/customs/profiles", "GET");
  },

  estimate(payload: CustomsEstimatePayload) {
    return apiRequest<CustomsEstimateResult>("/customs/estimate", "POST", payload);
  },

  variance(payload: {
    country: string;
    currency: string;
    hs_code?: string;
    evidence_level: string;
    quantity: number;
    estimated_lines: Record<string, number>;
    actual_lines: Record<string, number>;
  }) {
    return apiRequest<CustomsVarianceResult>("/customs/variance", "POST", payload);
  },

  async downloadPdf(payload: CustomsEstimatePayload): Promise<{ blob: Blob; filename: string }> {
    return apiBlobPost("/customs/report.pdf", payload);
  },
};
