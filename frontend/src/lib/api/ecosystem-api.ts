import { apiRequest } from "@/lib/api/http-client";
import type { InstitutionalPartnership } from "@/lib/api/partnerships-api";

export type JointRevenueStream = "training" | "certification";
export type CertificationProgramCode = "eac_oea" | "cci_ocpca" | "eng_oeang" | "academia_cert";
export type PilotMonthPhase = "month_1_formalization" | "month_2_training" | "month_3_real_projects";

export interface PilotMilestone {
  id: string;
  partnership_id: string;
  month_phase: PilotMonthPhase;
  title: string;
  metric_key?: string | null;
  target_value: number;
  actual_value: number;
  status: "pending" | "in_progress" | "completed";
  due_date?: string | null;
  completed_at?: string | null;
  notes?: string | null;
}

export interface ProfessionalCertification {
  id: string;
  certificate_code: string;
  partnership_id?: string | null;
  program_code: CertificationProgramCode;
  holder_name: string;
  holder_email: string;
  order_license?: string | null;
  country: string;
  final_score: number;
  status: "pending" | "issued" | "revoked";
  verification_hash: string;
  issued_at: string;
  notes?: string | null;
  program_meta?: {
    title_pt?: string;
    title_en?: string;
    title_fr?: string;
    short?: string;
    order_default?: string;
  };
}

export interface AcademicCohort {
  id: string;
  partnership_id?: string | null;
  university_name: string;
  cohort_code: string;
  course_name: string;
  lecturer_name: string;
  lecturer_email: string;
  country: string;
  student_seats_total: number;
  student_seats_used: number;
  research_outputs_count: number;
  internships_placed_count: number;
  status: "active" | "completed" | "archived";
  notes?: string | null;
  created_at: string;
}

export interface JointRevenueSplitEntry {
  id: string;
  partnership_id?: string | null;
  revenue_stream: JointRevenueStream;
  description: string;
  currency: string;
  gross_amount: number;
  viabiliza_share_pct: number;
  viabiliza_amount: number;
  partner_share_pct: number;
  partner_amount: number;
  fund_share_pct: number;
  fund_amount: number;
  fund_allocation_note?: string | null;
  recorded_at: string;
}

export interface EcosystemOverviewResponse {
  migration_required: boolean;
  partnerships: InstitutionalPartnership[];
  pilot_milestones: PilotMilestone[];
  certifications: ProfessionalCertification[];
  cohorts: AcademicCohort[];
  revenue_splits: JointRevenueSplitEntry[];
  revenue_totals_by_currency: Record<
    string,
    { gross: number; viabiliza: number; partner: number; fund: number }
  >;
}

export const ecosystemApi = {
  adminOverview(partnershipId?: string) {
    const qs = partnershipId ? `?partnership_id=${encodeURIComponent(partnershipId)}` : "";
    return apiRequest<EcosystemOverviewResponse>(`/admin/ecosystem/overview${qs}`, "GET");
  },

  seedPilot90d(partnershipId: string) {
    return apiRequest<{ items: PilotMilestone[]; total: number; migration_required?: boolean }>(
      `/admin/ecosystem/pilot/seed/${partnershipId}`,
      "POST",
    );
  },

  updatePilotMilestone(
    milestoneId: string,
    payload: { actual_value?: number; status?: PilotMilestone["status"]; notes?: string },
  ) {
    return apiRequest<{ item: PilotMilestone }>(`/admin/ecosystem/pilot/${milestoneId}`, "PATCH", payload);
  },

  issueCertification(payload: {
    partnership_id?: string;
    program_code: CertificationProgramCode;
    holder_name: string;
    holder_email: string;
    order_license?: string;
    country?: string;
    final_score: number;
    force_issue?: boolean;
    notes?: string;
  }) {
    return apiRequest<{ item: ProfessionalCertification }>("/admin/ecosystem/certifications", "POST", payload);
  },

  updateCertification(certId: string, payload: { status?: ProfessionalCertification["status"] }) {
    return apiRequest<{ item: ProfessionalCertification }>(
      `/admin/ecosystem/certifications/${certId}`,
      "PATCH",
      payload,
    );
  },

  verifyPublicCertificate(codeOrHash: string) {
    return apiRequest<{ valid: boolean; certificate?: ProfessionalCertification }>(
      `/public/certificates/${encodeURIComponent(codeOrHash)}`,
      "GET",
    );
  },

  createCohort(payload: {
    partnership_id?: string;
    university_name: string;
    cohort_code?: string;
    course_name: string;
    lecturer_name: string;
    lecturer_email: string;
    country?: string;
    student_seats_total: number;
    research_outputs_count?: number;
    internships_placed_count?: number;
  }) {
    return apiRequest<{ item: AcademicCohort }>("/admin/ecosystem/cohorts", "POST", payload);
  },

  updateCohort(
    cohortId: string,
    payload: Partial<Pick<AcademicCohort, "student_seats_used" | "research_outputs_count" | "internships_placed_count" | "status">>,
  ) {
    return apiRequest<{ item: AcademicCohort }>(`/admin/ecosystem/cohorts/${cohortId}`, "PATCH", payload);
  },

  recordJointRevenueSplit(payload: {
    partnership_id?: string;
    revenue_stream: JointRevenueStream;
    description: string;
    currency: string;
    gross_amount: number;
    fund_allocation_note?: string;
  }) {
    return apiRequest<{ item: JointRevenueSplitEntry }>(
      "/admin/ecosystem/revenue-splits",
      "POST",
      payload,
    );
  },

  academiaOverview() {
    return apiRequest<{
      migration_required: boolean;
      cohorts: AcademicCohort[];
      certifications_count: number;
    }>("/ecosystem/academia/overview", "GET");
  },
};
