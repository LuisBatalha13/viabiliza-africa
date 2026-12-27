import { apiRequest } from "@/lib/api/http-client";
import type {
  BankabilityReadinessResponse,
  CalculationLineageResponse,
  ContinuousRevaluationResponse,
  LicenseStatus,
  QuickScreeningResponse,
  RiskProfile,
  VdiAlternativeInput,
  VdiAlternativesComparisonResponse,
  VdiDecisionOpinionResponse,
  VdiEvidencePayload,
  VdiHistoryItem,
} from "@/lib/types/decision";

export const decisionApi = {
  evaluate: (
    projectId: string,
    payload: {
      risk_profile?: RiskProfile;
      regulatory_flags?: {
        activity_prohibited?: boolean;
        mandatory_license_status?: LicenseStatus;
        financing_secured?: boolean;
      };
      persist?: boolean;
      include_ai_explanation?: boolean;
      locale?: string;
    },
  ) => apiRequest<VdiDecisionOpinionResponse>(`/projects/${projectId}/decision-opinion`, "POST", payload),

  history: (projectId: string, limit = 15) =>
    apiRequest<{ items: VdiHistoryItem[]; migration_required?: boolean }>(
      `/projects/${projectId}/decision-opinion/history?limit=${limit}`,
      "GET",
    ),

  upsertEvidence: (projectId: string, payload: VdiEvidencePayload) =>
    apiRequest<{ item: Record<string, unknown>; persisted: boolean; migration_required?: boolean }>(
      `/projects/${projectId}/assumption-evidences`,
      "PUT",
      payload,
    ),

  compareAlternatives: (
    projectId: string,
    payload: { risk_profile?: RiskProfile; alternatives?: VdiAlternativeInput[] },
  ) =>
    apiRequest<VdiAlternativesComparisonResponse>(
      `/projects/${projectId}/decision-alternatives`,
      "POST",
      payload,
    ),

  calculationLineage: (projectId: string) =>
    apiRequest<CalculationLineageResponse>(`/projects/${projectId}/calculation-lineage`, "GET"),

  runScreening: (payload: Record<string, unknown>) =>
    apiRequest<QuickScreeningResponse>("/projects/screening", "POST", payload),

  bankabilityReadiness: (projectId: string) =>
    apiRequest<BankabilityReadinessResponse>(`/projects/${projectId}/bankability-readiness`, "GET"),

  continuousRevaluation: (projectId: string, payload: Record<string, unknown>) =>
    apiRequest<ContinuousRevaluationResponse>(
      `/projects/${projectId}/continuous-revaluation`,
      "POST",
      payload,
    ),
};
