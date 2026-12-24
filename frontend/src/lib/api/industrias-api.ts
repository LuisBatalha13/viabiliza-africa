import { apiBlob, apiBlobPost, apiRequest, apiUpload } from "@/lib/api/http-client";

export type IndustriasVintage = "provisorio" | "semanal_definitivo" | "mensal_fechado";
export type IndustriasEnv = "sandbox" | "production";
export type IndustriasQualityClass = "D1" | "D2" | "D3" | "D4" | "D5" | "D6";

export interface IndustriasSeriesRow {
  data: string;
  vintage: IndustriasVintage;
  base_label: string;
  methodology_version: string;
  dataset_env?: IndustriasEnv;
  quality_class: IndustriasQualityClass;
  indice_geral: number | null;
  indice_primario: number | null;
  indice_secundario: number | null;
  indice_terciario: number | null;
  var_diaria_pct: number | null;
  var_primario_pct?: number | null;
  var_secundario_pct?: number | null;
  var_terciario_pct?: number | null;
  var_semanal_pct: number | null;
  var_mensal_pct: number | null;
  var_homologa_pct: number | null;
  capacidade_media: number | null;
  n_empresas_respondentes: number;
  n_empresas_activas: number;
  n_empresas_incluidas?: number;
  taxa_resposta: number | null;
  suprimido_k5: boolean;
  data_publicacao?: string;
}

export interface IndustriasPublicResponse {
  index_code: string;
  name: string;
  specification: string;
  methodology_version: string;
  base_label: string;
  base_level: number;
  sector_weights: Record<string, number>;
  min_cell_count: number;
  vintage: IndustriasVintage;
  simulated_included: boolean;
  status: "published" | "awaiting_base_2027";
  migration_required: boolean;
  series: IndustriasSeriesRow[];
}

export interface IndustriasValidationRow {
  data_referencia: string;
  codigo_externo: string;
  sector: "primario" | "secundario" | "terciario";
  peso_intra_sector: number;
  responded: boolean;
  var_validada_pct: number | null;
  var_source: string;
  capacidade_validada: number | null;
  delta_capacidade_pp: number | null;
  paragem_sim_nao: boolean;
  motivo_paragem: string | null;
  incluida_indice: boolean;
  semaforo: "verde" | "amarelo" | "vermelho";
  flags: string[];
  motivo_exclusao: string | null;
}

export interface IndustriasAggregationBucket {
  periodo: string;
  n_dias: number;
  indice_geral_medio: number;
  min: number;
  max: number;
}

export interface IndustriasChainDrift {
  available: boolean;
  reason?: string;
  base_date?: string;
  end_date?: string;
  balanced_count?: number;
  chained_index?: number;
  fixed_base_laspeyres?: number;
  chain_drift_points?: number;
  chain_drift_pct?: number | null;
  alert?: boolean;
}

export interface IndustriasWeightsCheck {
  valid: boolean;
  sums: Record<string, number>;
  active_counts: Record<string, number>;
  issues: string[];
}

export interface IndustriasChainResult {
  methodology_version: string;
  base_label: string;
  base_level: number;
  dataset_env: IndustriasEnv;
  quality_class: IndustriasQualityClass;
  vintage: IndustriasVintage;
  sector_weights: Record<string, number>;
  auto_restart_rule: boolean;
  weights_check: IndustriasWeightsCheck;
  series: IndustriasSeriesRow[];
  validation_panels: Record<string, IndustriasValidationRow[]>;
  aggregations: {
    semanal: IndustriasAggregationBucket[];
    mensal: IndustriasAggregationBucket[];
    trimestral: IndustriasAggregationBucket[];
    anual: IndustriasAggregationBucket[];
  };
  chain_drift_diagnostic: IndustriasChainDrift;
}

export interface IndustriasSandboxResponse extends IndustriasChainResult {
  sandbox_mode: boolean;
  simulated_data: boolean;
  warning_banner: string;
  social_brief_text?: string;
  persisted_to_production: boolean;
  alert_summary: {
    verde: number;
    amarelo: number;
    vermelho: number;
    outliers: number;
    divergencias: number;
    retomas_pos_paragem: number;
  };
  upload_meta?: {
    file_name: string;
    sha256_hash: string;
    warnings: Array<{ sheet: string; row: number; message: string }>;
  };
}

export interface IndustriasDryRunResponse {
  ok: boolean;
  file_name?: string;
  sha256_hash?: string;
  companies_count?: number;
  observations_count?: number;
  holidays_count?: number;
  ine_rows_count?: number;
  weights_check?: IndustriasWeightsCheck;
  errors: Array<{ sheet: string; row: number; message: string }>;
  warnings?: Array<{ sheet: string; row: number; message: string }>;
  preview?: IndustriasChainResult;
  persisted?: boolean;
}

export interface IndustriasCommitResponse {
  ok: boolean;
  batch_id: string;
  dataset_env: IndustriasEnv;
  quality_class: IndustriasQualityClass;
  sha256_hash: string;
  companies_upserted: number;
  raw_rows_inserted: number;
  warnings: Array<{ sheet: string; row: number; message: string }>;
  committed_at: string;
}

export const industriasApi = {
  getPublic(vintage: IndustriasVintage = "provisorio") {
    return apiRequest<IndustriasPublicResponse>(
      `/public/markets/industrias?vintage=${encodeURIComponent(vintage)}`,
      "GET",
      undefined,
      false,
    );
  },

  downloadTemplate() {
    return apiBlob("/markets/industrias/template.xlsx");
  },

  excelDryRun(file: File) {
    const fd = new FormData();
    fd.append("file", file);
    return apiUpload<IndustriasDryRunResponse>("/markets/industrias/excel/dry-run", fd, "POST");
  },

  sandboxAnalyze(params: {
    file?: File | null;
    n_days?: number;
    auto_restart_rule?: boolean;
    rebase_to_base_month_mean?: boolean;
  }) {
    if (params.file) {
      const fd = new FormData();
      fd.append("file", params.file);
      fd.append("auto_restart_rule", String(params.auto_restart_rule ?? true));
      fd.append("rebase_to_base_month_mean", String(params.rebase_to_base_month_mean ?? false));
      return apiUpload<IndustriasSandboxResponse>("/markets/industrias/sandbox/analyze", fd, "POST");
    }
    return apiRequest<IndustriasSandboxResponse>(
      "/markets/industrias/sandbox/analyze",
      "POST",
      {
        n_days: params.n_days ?? 12,
        auto_restart_rule: params.auto_restart_rule ?? true,
        rebase_to_base_month_mean: params.rebase_to_base_month_mean ?? false,
      },
      true,
    );
  },

  sandboxReportPdf(params: { n_days?: number; auto_restart_rule?: boolean; rebase_to_base_month_mean?: boolean }) {
    return apiBlobPost("/markets/industrias/sandbox/report.pdf", {
      n_days: params.n_days ?? 12,
      auto_restart_rule: params.auto_restart_rule ?? true,
      rebase_to_base_month_mean: params.rebase_to_base_month_mean ?? false,
    });
  },

  excelCommit(file: File, datasetEnv: IndustriasEnv, qualityClass: IndustriasQualityClass) {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("dataset_env", datasetEnv);
    fd.append("quality_class", qualityClass);
    return apiUpload<IndustriasCommitResponse>("/markets/industrias/excel/commit", fd, "POST");
  },
};
