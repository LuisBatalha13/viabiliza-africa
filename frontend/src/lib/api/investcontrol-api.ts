import { apiBlob, apiRequest } from "@/lib/api/http-client";
import type {
  InvestControlChangeSimulation,
  InvestControlDashboardResponse,
  InvestControlPortfolioItem,
} from "@/lib/types/investcontrol";

export const investControlApi = {
  portfolio() {
    return apiRequest<{ items: InvestControlPortfolioItem[]; total: number }>(
      "/investcontrol/portfolio",
      "GET",
    );
  },

  getDashboard(projectId: string, lang = "pt") {
    return apiRequest<InvestControlDashboardResponse>(
      `/projects/${projectId}/investcontrol?lang=${encodeURIComponent(lang)}`,
      "GET",
    );
  },

  activate(
    projectId: string,
    payload: { approval_source?: string; notes?: string; seed_wbs_if_empty?: boolean } = {},
    lang = "pt",
  ) {
    return apiRequest<{
      activated: boolean;
      project_status: string;
      vim_stage: string;
    }>(
      `/projects/${projectId}/investcontrol/activate?lang=${encodeURIComponent(lang)}`,
      "POST",
      payload,
    );
  },

  logMeasurement(
    projectId: string,
    payload: {
      wbs_code: string;
      cost_code?: string;
      cost_group: "CAPEX" | "OPEX" | "REVENUE" | "SCHEDULE";
      period_label: string;
      physical_pct?: number;
      planned_value?: number;
      earned_value?: number;
      committed_amount?: number;
      actual_cost?: number;
      revenue_actual?: number;
      evidence_ref?: string;
      notes?: string;
    },
  ) {
    return apiRequest<{ measurement: Record<string, unknown> }>(
      `/projects/${projectId}/investcontrol/measurements`,
      "POST",
      payload,
    );
  },

  simulateChangeRequest(
    projectId: string,
    payload: { delta_capex: number; delta_opex_annual: number; delta_days: number },
  ) {
    return apiRequest<InvestControlChangeSimulation>(
      `/projects/${projectId}/investcontrol/change-requests/simulate`,
      "POST",
      payload,
    );
  },

  createChangeRequest(
    projectId: string,
    payload: {
      request_type: "capex_adjustment" | "opex_adjustment" | "schedule_extension" | "scope_change";
      title: string;
      justification?: string;
      wbs_code?: string;
      cost_code?: string;
      delta_capex: number;
      delta_opex_annual: number;
      delta_days: number;
    },
  ) {
    return apiRequest<{ change_request: Record<string, unknown>; simulation: InvestControlChangeSimulation }>(
      `/projects/${projectId}/investcontrol/change-requests`,
      "POST",
      payload,
    );
  },

  decideChangeRequest(
    projectId: string,
    changeId: string,
    payload: { status: "approved" | "rejected"; decision_notes?: string },
  ) {
    return apiRequest<{ change_request: Record<string, unknown> }>(
      `/projects/${projectId}/investcontrol/change-requests/${changeId}`,
      "PATCH",
      payload,
    );
  },

  downloadReportPdf(projectId: string, lang = "pt") {
    return apiBlob(
      `/projects/${projectId}/investcontrol/report.pdf?lang=${encodeURIComponent(lang)}`,
    );
  },
};
