import { apiBlob, apiRequest } from "@/lib/api/http-client";
import type { IpoCatalogResponse, IpoChecklistItem, IpoMandate } from "@/lib/types/ipo";

export const ipoApi = {
  getCatalog(exchange?: string) {
    const q = exchange ? `?exchange=${encodeURIComponent(exchange)}` : "";
    return apiRequest<IpoCatalogResponse>(`/ipo/catalog${q}`, "GET");
  },
  listMandates() {
    return apiRequest<{ has_access: boolean; items: IpoMandate[] }>("/ipo/mandates", "GET");
  },
  createMandate(payload: {
    company_name: string;
    exchange_code: string;
    country: string;
    currency: string;
    sector: string;
    is_fintech?: boolean;
    auditor_name?: string;
    legal_advisor?: string;
    lead_coordinator?: string;
    valuation_inputs?: Record<string, unknown>;
  }) {
    return apiRequest<IpoMandate>("/ipo/mandates", "POST", payload);
  },
  getMandate(id: string) {
    return apiRequest<{ mandate: IpoMandate; checklist_items: IpoChecklistItem[] }>(`/ipo/mandates/${id}`, "GET");
  },
  updateMandate(id: string, payload: Record<string, unknown>) {
    return apiRequest<IpoMandate>(`/ipo/mandates/${id}`, "PATCH", payload);
  },
  calculateMandate(id: string) {
    return apiRequest<IpoMandate>(`/ipo/mandates/${id}/calculate`, "POST");
  },
  downloadDeliverable(
    id: string,
    docType: string,
    format: "pdf" | "docx" | "xlsx" | "pptx",
    language = "pt",
  ) {
    return apiBlob(
      `/ipo/mandates/${id}/export?doc_type=${encodeURIComponent(docType)}&format=${format}&language=${language}`,
    );
  },
  getProjectMandate(projectId: string) {
    return apiRequest<{ has_access: boolean; mandate: IpoMandate | null }>(
      `/ipo/projects/${projectId}/mandate`,
      "GET",
    );
  },
  downloadProjectDeliverable(
    projectId: string,
    exchangeCode: string,
    docType: string,
    format: "pdf" | "docx" | "xlsx" | "pptx",
    language = "pt",
  ) {
    return apiBlob(
      `/ipo/projects/${projectId}/export?exchange=${encodeURIComponent(exchangeCode)}&doc_type=${encodeURIComponent(docType)}&format=${format}&language=${language}`,
    );
  },
};
