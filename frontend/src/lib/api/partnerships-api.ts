import { apiRequest, ApiError } from "@/lib/api/http-client";
import { getStoredSummitToken } from "@/lib/api/summit-api";
import { tokenStore } from "@/lib/auth/token-store";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL?.trim() || "/api/v1";

export type PartnerType =
  | "professional_order"
  | "university"
  | "bank"
  | "dfi"
  | "government"
  | "association"
  | "enterprise"
  | "media"
  | "other";

export type PartnershipStatus =
  | "prospect"
  | "contacted"
  | "proposal_sent"
  | "negotiation"
  | "pilot_90d"
  | "active_partner"
  | "suspended";

export type PartnershipDocType =
  | "outreach_letter"
  | "signed_protocol"
  | "proposal"
  | "logo_brand"
  | "minutes"
  | "other";

export type PartnerPriorityTier = "very_high" | "high" | "medium_high" | "medium";

export interface InstitutionalPartnership {
  id: string;
  institution_name: string;
  acronym?: string | null;
  partner_type: PartnerType;
  priority_tier?: PartnerPriorityTier;
  ecosystem_role?: string | null;
  strategic_benefit?: string | null;
  owner_department?: string | null;
  program_focus?: string | null;
  country: string;
  contact_name?: string | null;
  contact_email: string;
  contact_phone?: string | null;
  website_url?: string | null;
  address?: string | null;
  logo_data_uri?: string | null;
  tagline?: string | null;
  status: PartnershipStatus;
  show_in_public_feed: boolean;
  protocol_years: number;
  protocol_signed_at?: string | null;
  protocol_expires_at?: string | null;
  source: string;
  notes?: string | null;
  attachments_count?: number;
  created_at: string;
}

export interface PartnershipAttachment {
  id: string;
  partnership_id?: string | null;
  marketing_contact_id?: string | null;
  document_type: PartnershipDocType;
  title: string;
  file_name: string;
  mime_type: string;
  file_size_bytes: number;
  uploaded_by_label?: string | null;
  notes?: string | null;
  created_at: string;
}

export interface PublicPartnerItem {
  id: string;
  institution_name: string;
  acronym?: string;
  partner_type: string;
  program_focus?: string;
  country: string;
  website_url?: string;
  logo_data_uri?: string;
  tagline?: string;
  status: string;
  kind: "institutional_partnership" | "summit_sponsor";
}

export function readFileAsDataUri(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(new Error("Erro ao ler o ficheiro selecionado."));
    reader.readAsDataURL(file);
  });
}

async function summitPartnerRequest<T>(
  path: string,
  method: "GET" | "POST" | "PATCH" | "DELETE" = "GET",
  body?: unknown,
  withAuth = true,
): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (withAuth) {
    const summitToken = getStoredSummitToken();
    if (summitToken) headers["X-Summit-Token"] = summitToken;
    const saasToken = tokenStore.getAccessToken();
    if (saasToken) headers["Authorization"] = `Bearer ${saasToken}`;
  }
  const resp = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const msg =
      (data as { error?: { message?: string } })?.error?.message || `Erro HTTP ${resp.status}`;
    throw new ApiError(msg, resp.status);
  }
  return data as T;
}

async function downloadProtectedAttachment(path: string, fallbackName: string, useSummitToken: boolean): Promise<void> {
  const headers: Record<string, string> = {};
  if (useSummitToken) {
    const st = getStoredSummitToken();
    if (st) headers["X-Summit-Token"] = st;
  }
  const saas = tokenStore.getAccessToken();
  if (saas) headers["Authorization"] = `Bearer ${saas}`;

  const resp = await fetch(`${API_BASE_URL}${path}`, { method: "GET", headers });
  if (!resp.ok) {
    throw new ApiError(`Falha ao descarregar anexo (${resp.status})`, resp.status);
  }
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fallbackName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export const partnershipsApi = {
  listPublicFeed() {
    return apiRequest<{ items: PublicPartnerItem[]; total: number; migration_required?: boolean }>(
      "/public/partners",
      "GET",
    );
  },

  summitPublicApply(
    payload: Partial<InstitutionalPartnership> & {
      institution_name: string;
      contact_email: string;
      attachment?: {
        document_type?: PartnershipDocType;
        title?: string;
        file_name: string;
        mime_type?: string;
        file_data_b64: string;
      };
    },
  ) {
    return summitPartnerRequest<{ item: InstitutionalPartnership; attachment?: PartnershipAttachment | null }>(
      "/summit/public/apply-partnership",
      "POST",
      payload,
      false,
    );
  },

  summitListPartnerships(params?: { status?: string; partner_type?: string; search?: string }) {
    const sp = new URLSearchParams();
    if (params?.status) sp.set("status", params.status);
    if (params?.partner_type) sp.set("partner_type", params.partner_type);
    if (params?.search) sp.set("search", params.search);
    const qs = sp.toString();
    return summitPartnerRequest<{ items: InstitutionalPartnership[]; total: number; migration_required?: boolean }>(
      `/summit/partnerships${qs ? `?${qs}` : ""}`,
      "GET",
      undefined,
      true,
    );
  },

  summitCreatePartnership(payload: Partial<InstitutionalPartnership> & { institution_name: string; contact_email: string }) {
    return summitPartnerRequest<{ item: InstitutionalPartnership }>(
      "/summit/partnerships",
      "POST",
      payload,
      true,
    );
  },

  summitUpdatePartnership(id: string, payload: Partial<InstitutionalPartnership>) {
    return summitPartnerRequest<{ item: InstitutionalPartnership }>(
      `/summit/partnerships/${id}`,
      "PATCH",
      payload,
      true,
    );
  },

  summitListAttachments(partnershipId: string) {
    return summitPartnerRequest<{ items: PartnershipAttachment[]; total: number }>(
      `/summit/partnerships/${partnershipId}/attachments`,
      "GET",
      undefined,
      true,
    );
  },

  summitAddAttachment(
    partnershipId: string,
    payload: {
      document_type: PartnershipDocType;
      title: string;
      file_name: string;
      mime_type?: string;
      file_data_b64: string;
      notes?: string;
    },
  ) {
    return summitPartnerRequest<{ item: PartnershipAttachment }>(
      `/summit/partnerships/${partnershipId}/attachments`,
      "POST",
      payload,
      true,
    );
  },

  summitDeleteAttachment(attId: string) {
    return summitPartnerRequest<{ deleted: boolean }>(
      `/summit/partnerships/attachments/${attId}`,
      "DELETE",
      undefined,
      true,
    );
  },

  summitDownloadAttachment(attId: string, fileName: string) {
    return downloadProtectedAttachment(`/summit/partnerships/attachments/${attId}/download`, fileName, true);
  },

  adminListPartnerships(params?: {
    status?: string;
    partner_type?: string;
    country?: string;
    priority_tier?: string;
    search?: string;
  }) {
    const sp = new URLSearchParams();
    if (params?.status) sp.set("status", params.status);
    if (params?.partner_type) sp.set("partner_type", params.partner_type);
    if (params?.country) sp.set("country", params.country);
    if (params?.priority_tier) sp.set("priority_tier", params.priority_tier);
    if (params?.search) sp.set("search", params.search);
    const qs = sp.toString();
    return apiRequest<{ items: InstitutionalPartnership[]; total: number; migration_required?: boolean }>(
      `/admin/marketing/partnerships${qs ? `?${qs}` : ""}`,
      "GET",
    );
  },

  adminCreatePartnership(payload: Partial<InstitutionalPartnership> & { institution_name: string; contact_email: string }) {
    return apiRequest<{ item: InstitutionalPartnership }>("/admin/marketing/partnerships", "POST", payload);
  },

  adminUpdatePartnership(id: string, payload: Partial<InstitutionalPartnership>) {
    return apiRequest<{ item: InstitutionalPartnership }>(`/admin/marketing/partnerships/${id}`, "PATCH", payload);
  },

  adminDeletePartnership(id: string) {
    return apiRequest<{ deleted: boolean }>(`/admin/marketing/partnerships/${id}`, "DELETE");
  },

  adminListAttachments(params: { partnership_id?: string; marketing_contact_id?: string }) {
    const sp = new URLSearchParams();
    if (params.partnership_id) sp.set("partnership_id", params.partnership_id);
    if (params.marketing_contact_id) sp.set("marketing_contact_id", params.marketing_contact_id);
    return apiRequest<{ items: PartnershipAttachment[]; total: number; migration_required?: boolean }>(
      `/admin/marketing/attachments?${sp.toString()}`,
      "GET",
    );
  },

  adminAddAttachment(payload: {
    partnership_id?: string;
    marketing_contact_id?: string;
    document_type: PartnershipDocType;
    title: string;
    file_name: string;
    mime_type?: string;
    file_data_b64: string;
    notes?: string;
  }) {
    return apiRequest<{ item: PartnershipAttachment }>("/admin/marketing/attachments", "POST", payload);
  },

  adminDeleteAttachment(attId: string) {
    return apiRequest<{ deleted: boolean }>(`/admin/marketing/attachments/${attId}`, "DELETE");
  },

  adminDownloadAttachment(attId: string, fileName: string) {
    return downloadProtectedAttachment(`/admin/marketing/attachments/${attId}/download`, fileName, false);
  },
};
