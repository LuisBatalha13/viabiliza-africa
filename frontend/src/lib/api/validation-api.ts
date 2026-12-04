import { apiBlob, apiRequest, apiUpload } from "@/lib/api/http-client";

export interface ValidationModuleScore {
  accuracy_pct: number;
  tolerance_pct: number;
  passed: boolean;
}

export interface ValidationDetailItem {
  id?: string;
  validation_id?: string;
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

export interface ValidationRun {
  validation_id: string;
  owner_id: string;
  company_name: string;
  source_type: string;
  source_id?: string | null;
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
  module_scores?: Record<string, ValidationModuleScore>;
  details?: ValidationDetailItem[];
}

export interface RunValidationPayload {
  source_type?: "manual" | "ipo_mandate" | "project";
  source_id?: string;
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
  downloadPdf(validationId: string, language: "pt" | "en" = "pt") {
    return apiBlob(`/validation/runs/${validationId}/report.pdf?language=${language}`);
  },
};
