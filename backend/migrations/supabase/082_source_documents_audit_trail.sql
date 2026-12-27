-- ============================================================================
-- Migration 082: Cofre Documental & Auditoria por Clique (Click-to-Source)
-- Liga células do Balanço, DRE, Fluxo de Caixa, KPIs e Itens de Custo aos
-- documentos originais na nuvem (facturas pro-forma, orçamentos, contratos,
-- guias aduaneiras) com integridade SHA-256 e RLS estrito.
-- ============================================================================

CREATE TABLE IF NOT EXISTS public.project_source_documents (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id         UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    cost_item_id       UUID NULL REFERENCES public.cost_items(id) ON DELETE SET NULL,
    statement_line_key TEXT NOT NULL DEFAULT 'general.supporting',
    doc_type           TEXT NOT NULL DEFAULT 'proforma'
                       CHECK (doc_type IN (
                           'proforma', 'budget', 'invoice', 'quote',
                           'contract', 'customs', 'license', 'bank_statement', 'other'
                       )),
    title              TEXT NOT NULL,
    supplier_name      TEXT NULL,
    document_date      DATE NULL,
    amount             NUMERIC(18, 2) NULL,
    currency           TEXT NOT NULL DEFAULT 'AOA',
    evidence_level     TEXT NOT NULL DEFAULT 'E1'
                       CHECK (evidence_level IN ('E0', 'E1', 'E2', 'E3', 'E4')),
    filename           TEXT NOT NULL,
    content_type       TEXT NOT NULL,
    size_bytes         BIGINT NOT NULL CHECK (size_bytes > 0 AND size_bytes <= 10485760),
    file_sha256        TEXT NOT NULL,
    storage_path       TEXT NULL,
    file_base64        TEXT NULL,
    uploaded_by        UUID NULL,
    uploaded_by_email  TEXT NULL,
    notes              TEXT NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_project_source_docs_project
    ON public.project_source_documents(project_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_project_source_docs_cost_item
    ON public.project_source_documents(cost_item_id)
    WHERE cost_item_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_project_source_docs_line_key
    ON public.project_source_documents(project_id, statement_line_key);

ALTER TABLE public.project_source_documents ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS project_source_documents_service_role_all ON public.project_source_documents;
CREATE POLICY project_source_documents_service_role_all
    ON public.project_source_documents
    FOR ALL
    TO service_role
    USING (true)
    WITH CHECK (true);

REVOKE ALL ON TABLE public.project_source_documents FROM anon, authenticated;
GRANT ALL ON TABLE public.project_source_documents TO service_role;
