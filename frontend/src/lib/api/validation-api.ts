import { apiBlob, apiRequest, apiUpload } from "@/lib/api/http-client";

export interface ValidationModuleScore {
  section?: "VALUATION" | "FEASIBILITY" | string;
  accuracy_pct: number;
  tolerance_pct: number;
  passed: boolean;
}

export interface ValidationSectionScore {
  label: string;
  accuracy_pct: number;
  passed: boolean;
  modules: string[];
}

export interface ValidationDetailItem {
  id?: string;
  validation_id?: string;
  section?: "VALUATION" | "FEASIBILITY" | string;
  model_type: string;
  metric_name: string;
  viabiliza_value: number;
  reference_value: number;
  external_value?: number | null;
  variance_pct: number;
  tolerance_pct: number;
  accuracy_pct: number;
  passed: boolean;
}

export interface ValidatorVerificationItem {
  key: string;
  label: string;
  status: string;
  verified: boolean;
}

export interface SoftwareMatrixRow {
  domain: string;
  indicators: string[];
  gold_standard: string;
  validators: string[];
  level: string;
}

export interface ValidationRun {
  validation_id: string;
  owner_id: string;
  company_name: string;
  source_type: string;
  source_id?: string | null;
  lab_scope?: "CONSOLIDATED" | "LAB1_VALUATION" | "LAB2_FEASIBILITY" | string;
  certification_tier?: "BRONZE" | "SILVER" | "GOLD" | "PLATINUM" | string;
  validated_against?: ValidatorVerificationItem[];
  software_matrix?: SoftwareMatrixRow[];
  model_types: string[];
  reference_engine: string;
  input_snapshot: Record<string, unknown>;
  viabiliza_result: Record<string, Record<string, number>>;
  reference_result: Record<string, Record<string, number>>;
  external_result?: Record<string, number> | null;
  overall_accuracy: number;
  certification_status: "CERTIFIED" | "PASSED" | "REVIEW_MODEL" | string;
  grade_label: string;
  validation_date?: string;
  wacc_pct?: number;
  tax_rate_pct?: number;
  section_scores?: Record<string, ValidationSectionScore>;
  module_scores?: Record<string, ValidationModuleScore>;
  details?: ValidationDetailItem[];
}

export type LabScope = "CONSOLIDATED" | "LAB1_VALUATION" | "LAB2_FEASIBILITY";

export interface RunValidationPayload {
  source_type?: "manual" | "ipo_mandate" | "project";
  source_id?: string;
  lab_scope?: LabScope;
  tests?: string[];
  reference_engine?: string;
  company_name?: string;
  country?: string;
  currency?: string;
  sector?: string;
  revenue?: number;
  ebitda?: number;
  assets?: number;
  debt?: number;
  initial_investment?: number;
  discount_rate_pct?: number;
  debt_ratio_pct?: number;
  interest_rate_pct?: number;
  vc_target_irr_pct?: number;
  projection_years?: number;
  revenue_growth_pct?: number;
  ebitda_margin_pct?: number;
}

export const validationApi = {
  run(payload: RunValidationPayload) {
    return apiRequest<ValidationRun>("/validation/run", "POST", payload);
  },
  listRuns(limit = 30) {
    return apiRequest<{ runs: ValidationRun[] }>(`/validation/runs?limit=${limit}`, "GET");
  },
  getRun(validationId: string) {
    return apiRequest<ValidationRun>(`/validation/runs/${validationId}`, "GET");
  },
  reconcileCsv(validationId: string, file: File, externalSource = "stata_csv") {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("external_source", externalSource);
    return apiUpload<ValidationRun>(`/validation/runs/${validationId}/reconcile-csv`, fd);
  },
  downloadBundle(validationId: string) {
    return apiBlob(`/validation/runs/${validationId}/bundle.zip`);
  },
  downloadExcel(validationId: string) {
    return apiBlob(`/validation/runs/${validationId}/audit-workbook.xlsx`);
  },
  downloadPdf(validationId: string, language: "pt" | "en" | "fr" = "pt") {
    const apiLang = language === "pt" ? "pt" : "en";
    return apiBlob(`/validation/runs/${validationId}/report.pdf?language=${apiLang}`);
  },
};
