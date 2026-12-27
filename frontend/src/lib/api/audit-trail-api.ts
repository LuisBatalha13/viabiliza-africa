import { apiBlob, apiRequest, apiUpload, buildQuery } from "@/lib/api/http-client";
import type {
  CellAuditTrailResponse,
  EvidenceLevel,
  ProjectSourceDocument,
  SourceDocType,
  SourceDocumentListResponse,
} from "@/lib/types/audit-trail";

export const auditTrailApi = {
  getCellAuditTrail(
    projectId: string,
    params: { line_key: string; year?: number | null; value?: number | null },
  ) {
    return apiRequest<CellAuditTrailResponse>(
      `/projects/${projectId}/cell-audit-trail${buildQuery({
        line_key: params.line_key,
        year: params.year ?? undefined,
        value: params.value ?? undefined,
      })}`,
      "GET",
    );
  },

  listSourceDocuments(
    projectId: string,
    params?: { cost_item_id?: string; statement_line_key?: string },
  ) {
    return apiRequest<SourceDocumentListResponse>(
      `/projects/${projectId}/source-documents${buildQuery(params ?? {})}`,
      "GET",
    );
  },

  uploadSourceDocument(
    projectId: string,
    payload: {
      file: File;
      title?: string;
      doc_type?: SourceDocType;
      statement_line_key?: string;
      cost_item_id?: string | null;
      supplier_name?: string;
      document_date?: string;
      amount?: number | null;
      currency?: string;
      evidence_level?: EvidenceLevel;
      notes?: string;
    },
  ) {
    const fd = new FormData();
    fd.append("file", payload.file);
    if (payload.title) fd.append("title", payload.title);
    if (payload.doc_type) fd.append("doc_type", payload.doc_type);
    if (payload.statement_line_key) fd.append("statement_line_key", payload.statement_line_key);
    if (payload.cost_item_id) fd.append("cost_item_id", payload.cost_item_id);
    if (payload.supplier_name) fd.append("supplier_name", payload.supplier_name);
    if (payload.document_date) fd.append("document_date", payload.document_date);
    if (payload.amount !== undefined && payload.amount !== null) fd.append("amount", String(payload.amount));
    if (payload.currency) fd.append("currency", payload.currency);
    if (payload.evidence_level) fd.append("evidence_level", payload.evidence_level);
    if (payload.notes) fd.append("notes", payload.notes);

    return apiUpload<{ document: ProjectSourceDocument }>(
      `/projects/${projectId}/source-documents`,
      fd,
      "POST",
    );
  },

  async fetchDocumentBlob(projectId: string, docId: string, inline = false) {
    return apiBlob(
      `/projects/${projectId}/source-documents/${docId}/download${buildQuery({ inline: inline ? "1" : undefined })}`,
    );
  },

  deleteSourceDocument(projectId: string, docId: string) {
    return apiRequest<{ deleted: boolean; id: string }>(
      `/projects/${projectId}/source-documents/${docId}`,
      "DELETE",
    );
  },
};
