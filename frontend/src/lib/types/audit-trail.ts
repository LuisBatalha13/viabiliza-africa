export type SourceDocType =
  | "proforma"
  | "budget"
  | "invoice"
  | "quote"
  | "contract"
  | "customs"
  | "license"
  | "bank_statement"
  | "other";

export type EvidenceLevel = "E0" | "E1" | "E2" | "E3" | "E4";

export interface ProjectSourceDocument {
  id: string;
  project_id: string;
  cost_item_id?: string | null;
  statement_line_key: string;
  doc_type: SourceDocType;
  title: string;
  supplier_name?: string | null;
  document_date?: string | null;
  amount?: number | null;
  currency: string;
  evidence_level: EvidenceLevel;
  filename: string;
  content_type: string;
  size_bytes: number;
  file_sha256: string;
  storage_path?: string | null;
  signed_url?: string | null;
  uploaded_by_email?: string | null;
  notes?: string | null;
  created_at?: string;
}

export interface AuditTrailCostItem {
  id: string;
  description: string;
  category: string;
  item_type: string;
  quantity: number;
  unit: string;
  unit_price: number;
  total_amount: number;
  currency: string;
  source: string;
  supplier_name?: string | null;
  supplier_nif?: string | null;
  data_hash?: string | null;
  documents_count: number;
  document_ids: string[];
  evidence_level: EvidenceLevel;
}

export interface CellAuditTrailResponse {
  project_id: string;
  project_name: string;
  statement: string;
  line_key: string;
  label_pt: string;
  label_en: string;
  year: number | null;
  cell_value: number | null;
  currency: string;
  formula: string;
  evidence_level: EvidenceLevel;
  document_coverage_pct: number;
  cost_items_count: number;
  cost_items_total: number;
  cost_items: AuditTrailCostItem[];
  source_documents_count: number;
  source_documents: ProjectSourceDocument[];
  assumptions_excerpt: {
    discount_rate?: number | null;
    debt_ratio?: number | null;
    revenue_growth_rate?: number | null;
    opex_growth_rate?: number | null;
    tax_rate?: number | null;
  };
  audit_sha256: string;
}

export interface SourceDocumentListResponse {
  project_id: string;
  count: number;
  documents: ProjectSourceDocument[];
  line_catalog: Array<{
    key: string;
    statement: string;
    label_pt: string;
    label_en: string;
  }>;
}
