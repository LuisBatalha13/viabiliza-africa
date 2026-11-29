import { apiBlob, apiRequest, apiUpload } from "@/lib/api/http-client";
import type {
  ImportAlertItem,
  ImportAlertRuleItem,
  ImportDashboardResponse,
  ImportStatisticRecord,
} from "@/lib/types/imports";

export const importsApi = {
  dashboard(params?: { source?: string; category_code?: string; province?: string }) {
    const q = new URLSearchParams();
    if (params?.source) q.set("source", params.source);
    if (params?.category_code) q.set("category_code", params.category_code);
    if (params?.province) q.set("province", params.province);
    const suffix = q.toString() ? `?${q.toString()}` : "";
    return apiRequest<ImportDashboardResponse>(`/imports/dashboard${suffix}`, "GET");
  },

  listStatistics(params?: { category_code?: string; period?: string; source?: string }) {
    const q = new URLSearchParams();
    if (params?.category_code) q.set("category_code", params.category_code);
    if (params?.period) q.set("period", params.period);
    if (params?.source) q.set("source", params.source);
    const suffix = q.toString() ? `?${q.toString()}` : "";
    return apiRequest<{ items: ImportStatisticRecord[]; total: number }>(
      `/imports/statistics${suffix}`,
      "GET",
    );
  },

  upsertStatistic(payload: {
    category_code: string;
    hs_code?: string | null;
    product_label?: string | null;
    period: string;
    period_type?: "monthly" | "quarterly" | "annual";
    period_date: string;
    import_value_aoa: string;
    import_value_usd?: string | null;
    exchange_rate_bna?: string | null;
    structure_pct: string;
    yoy_growth: string;
    origin_country_top5?: { country: string; share_pct: number }[];
    continent_share?: Record<string, number>;
    source?: "INE" | "AGT" | "BNA" | "MANUAL";
    source_document?: string | null;
    data_status?: "preliminary" | "definitive";
  }) {
    return apiRequest<ImportStatisticRecord>("/imports/statistics", "POST", payload);
  },

  uploadStatisticsFile(file: File, dryRun = false) {
    const formData = new FormData();
    formData.append("file", file);
    return apiUpload<{
      dry_run: boolean;
      rows_count?: number;
      imported_count?: number;
      preview?: Record<string, unknown>[];
    }>(`/imports/statistics/upload?dry_run=${dryRun ? "true" : "false"}`, formData);
  },

  evaluateAlerts(notifySubscribers = true) {
    return apiRequest<{
      evaluated: number;
      created: number;
      updated: number;
      notified_users: number;
      alerts: ImportAlertItem[];
    }>("/imports/alerts/evaluate", "POST", { notify_subscribers: notifySubscribers });
  },

  updateAlertStatus(alertId: string, status: "active" | "acknowledged" | "resolved") {
    return apiRequest<ImportAlertItem>(`/imports/alerts/${alertId}/status`, "PATCH", { status });
  },

  createAlertRule(payload: {
    rule_type: "high_imi" | "yoy_surge" | "origin_concentration" | "agro_industrial_gap";
    category_code?: string | null;
    province?: string | null;
    threshold_value: string;
    notify_in_app?: boolean;
  }) {
    return apiRequest<ImportAlertRuleItem>("/imports/alert-rules", "POST", payload);
  },

  toggleAlertRule(ruleId: string, isActive: boolean) {
    return apiRequest<ImportAlertRuleItem>(`/imports/alert-rules/${ruleId}/toggle`, "PATCH", {
      is_active: isActive,
    });
  },

  deleteAlertRule(ruleId: string) {
    return apiRequest<{ deleted: boolean }>(`/imports/alert-rules/${ruleId}`, "DELETE");
  },

  downloadExportCsv() {
    return apiBlob("/imports/export.csv");
  },

  downloadTemplateCsv() {
    return apiBlob("/imports/statistics/template.csv");
  },
};
