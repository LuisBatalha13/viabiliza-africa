import { apiRequest } from "@/lib/api/http-client";
import type {
  AdminOfficeSummary,
  OfficeClientCompany,
  OfficeDashboard,
  OfficeMember,
} from "@/lib/types/office";

function ownerQuery(ownerId?: string) {
  return ownerId ? `?owner_id=${encodeURIComponent(ownerId)}` : "";
}

export interface OfficeClientPayload {
  company_name: string;
  company_tax_id?: string | null;
  promoter_type?: string;
  sector?: string | null;
  country?: string;
  currency?: string;
  company_province?: string | null;
  company_municipality?: string | null;
  company_address?: string | null;
  company_activity?: string | null;
  company_phone?: string | null;
  company_email?: string | null;
  company_website?: string | null;
  rep_full_name?: string | null;
  rep_email?: string | null;
  rep_id_number?: string | null;
  rep_phone?: string | null;
  rep_role?: string | null;
  notes?: string | null;
}

export const officeApi = {
  dashboard(ownerId?: string) {
    return apiRequest<OfficeDashboard>(`/office/dashboard${ownerQuery(ownerId)}`, "GET");
  },

  members(ownerId?: string) {
    return apiRequest<{ items: OfficeMember[]; total: number }>(
      `/office/members${ownerQuery(ownerId)}`,
      "GET",
    );
  },

  createMember(
    payload: {
      email: string;
      full_name: string;
      job_title: string;
      notes?: string;
    },
    ownerId?: string,
  ) {
    const q = ownerQuery(ownerId);
    return apiRequest<OfficeMember>(`/office/members${q}`, "POST", payload);
  },

  updateMember(
    memberId: string,
    payload: { full_name?: string; job_title?: string; notes?: string | null },
  ) {
    return apiRequest<OfficeMember>(`/office/members/${memberId}`, "PATCH", payload);
  },

  archiveMember(memberId: string) {
    return apiRequest<OfficeMember>(`/office/members/${memberId}`, "DELETE");
  },

  assignProjects(
    memberId: string,
    payload: {
      assignments: {
        project_id: string;
        permission?: "view" | "collaborate";
        capabilities?: Record<string, boolean>;
      }[];
    },
  ) {
    return apiRequest<{ results: unknown[]; member_id: string }>(
      `/office/members/${memberId}/assign-projects`,
      "POST",
      payload,
    );
  },

  memberAccess(memberId: string) {
    return apiRequest<{
      member_id: string;
      items: {
        project_id: string;
        project_name: string;
        permission: string;
        effective_capabilities: Record<string, boolean>;
      }[];
      total: number;
    }>(`/office/members/${memberId}/access`, "GET");
  },

  listClients(ownerId?: string) {
    return apiRequest<{ items: OfficeClientCompany[]; total: number }>(
      `/office/clients${ownerQuery(ownerId)}`,
      "GET",
    );
  },

  getClient(clientId: string) {
    return apiRequest<OfficeClientCompany>(`/office/clients/${clientId}`, "GET");
  },

  createClient(payload: OfficeClientPayload, ownerId?: string) {
    return apiRequest<OfficeClientCompany>(`/office/clients${ownerQuery(ownerId)}`, "POST", payload);
  },

  updateClient(clientId: string, payload: Partial<OfficeClientPayload>) {
    return apiRequest<OfficeClientCompany>(`/office/clients/${clientId}`, "PATCH", payload);
  },

  archiveClient(clientId: string) {
    return apiRequest<OfficeClientCompany>(`/office/clients/${clientId}`, "DELETE");
  },

  syncClientsFromProjects(ownerId?: string) {
    return apiRequest<{ created: number; linked_projects: number }>(
      `/office/clients/sync-from-projects${ownerQuery(ownerId)}`,
      "POST",
    );
  },

  adminListOffices() {
    return apiRequest<{ items: AdminOfficeSummary[]; total: number }>("/admin/offices", "GET");
  },
};
