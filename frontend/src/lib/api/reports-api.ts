import { apiBlob, apiRequest } from "@/lib/api/http-client";

import type { DeliverableFormatOption } from "@/lib/types/project";
import type {
  Report,
  ReportCoverModelId,
  ReportCoverModelOption,
  ReportDividerPresetOption,
  ReportLanguage,
  ReportTemplateOption,
  ReportTemplateStyle,
  ReportType,
  ReportsListResponse,
  SendReportEmailResult,
} from "@/lib/types/reports";

export type SignatoryCategory =
  | "economist"
  | "accountant"
  | "chartered_accountant"
  | "financial_analyst"
  | "manager"
  | "engineer"
  | "other"
  | "";

export interface ReportBrandingPayload {
  consultancy_name?: string | null;
  consultancy_license?: string | null;
  consultancy_phone?: string | null;
  consultancy_email?: string | null;
  signatory_name?: string | null;
  signatory_category?: SignatoryCategory | null;
  signatory_order?: string | null;
  signatory_license?: string | null;
  historical_accountant_name?: string | null;
  historical_accountant_order?: string | null;
  historical_accountant_license?: string | null;
  engineering_reviewer_name?: string | null;
  engineering_reviewer_order?: string | null;
  engineering_reviewer_license?: string | null;
  engineering_specialty?: string | null;
  certified_joint_seal?: boolean | null;
  cover_style?: ReportCoverModelId | null;
  divider_i_preset?: string | null;
  divider_ii_preset?: string | null;
  divider_iii_preset?: string | null;
  divider_iv_preset?: string | null;
  promoter_logo?: string | null;
  consultancy_logo?: string | null;
  cover_image?: string | null;
  divider_i_image?: string | null;
  divider_ii_image?: string | null;
  divider_iii_image?: string | null;
  divider_iv_image?: string | null;
}

export const reportsApi = {
  updateBranding(projectId: string, payload: ReportBrandingPayload) {
    return apiRequest<{ branding: ReportBrandingPayload }>(
      `/projects/${projectId}/reports/branding`,
      "PUT",
      payload,
    );
  },

  list(projectId: string, params?: { limit?: number; offset?: number }) {
    const search = new URLSearchParams();
    if (params?.limit) search.set("limit", String(params.limit));
    if (params?.offset !== undefined) search.set("offset", String(params.offset));
    const qs = search.toString() ? `?${search.toString()}` : "";
    return apiRequest<ReportsListResponse>(`/projects/${projectId}/reports${qs}`, "GET");
  },

  checkPrerequisites(projectId: string, reportType: ReportType, currency?: string) {
    const search = new URLSearchParams({ report_type: reportType });
    if (currency) search.set("currency", currency);
    return apiRequest<{
      ready: boolean;
      pending: string[];
      report_type: string;
      currency: string;
    }>(`/projects/${projectId}/reports/prerequisites?${search.toString()}`, "GET");
  },

  listTemplates() {
    return apiRequest<{
      items: ReportTemplateOption[];
      deliverables?: DeliverableFormatOption[];
      cover_models?: ReportCoverModelOption[];
      divider_presets?: ReportDividerPresetOption[];
    }>("/reports/templates", "GET");
  },

  generate(
    projectId: string,
    payload: {
      report_type: ReportType;
      language?: ReportLanguage;
      currency?: string;
      print_optimized?: boolean;
      template_style?: ReportTemplateStyle;
      cover_style?: ReportCoverModelId;
      divider_presets?: Partial<Record<"i" | "ii" | "iii" | "iv", string>>;
      deliverable_format?: DeliverableFormatOption["id"];
      include_teacher_guide?: boolean;
    },
  ) {
    return apiRequest<Report>(`/projects/${projectId}/reports`, "POST", payload);
  },

  get(projectId: string, reportId: string) {
    return apiRequest<Report>(`/projects/${projectId}/reports/${reportId}`, "GET");
  },

  download(
    projectId: string,
    reportId: string,
    format: "pdf" | "docx" | "xlsx" | "pptx" | "teaser_pdf" = "pdf",
  ) {
    const qs = format !== "pdf" ? `?format=${format}` : "";
    return apiBlob(`/projects/${projectId}/reports/${reportId}/download${qs}`);
  },

  print(projectId: string, reportId: string) {
    return apiBlob(`/projects/${projectId}/reports/${reportId}/print`);
  },

  sendEmail(
    projectId: string,
    reportId: string,
    payload: { to_email: string; subject?: string; message?: string },
  ) {
    return apiRequest<SendReportEmailResult>(
      `/projects/${projectId}/reports/${reportId}/send-email`,
      "POST",
      payload,
    );
  },

  shareWhatsApp(projectId: string, reportId: string, phone?: string) {
    return apiRequest<{
      message?: string;
      share_url?: string;
      whatsapp_url?: string;
      expires_at?: string;
    }>(`/projects/${projectId}/reports/${reportId}/share-whatsapp`, "POST", { phone });
  },

  submitToBank(projectId: string, reportId: string, bankCode: "bfa" | "bda") {
    return apiRequest<{ message: string; reference?: string; status?: string }>(
      `/projects/${projectId}/reports/${reportId}/submit-bank`,
      "POST",
      { bank_code: bankCode },
    );
  },
};
