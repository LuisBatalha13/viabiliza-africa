-- Migration 075: Hub Universal ERP/CRM & Integração Contabiliza (VFTA-DQ-001 & Lei n.º 22/11 APD)
-- Append-only após 074. Executar manualmente no Supabase SQL Editor.

-- 1. Registo de ligações ERP/CRM (escopadas por owner/tenant, segredos cifrados via SecretCipher)
CREATE TABLE IF NOT EXISTS public.erp_connections (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id            UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    provider_code       VARCHAR(40) NOT NULL CHECK (provider_code IN ('contabiliza', 'odoo', 'primavera', 'sage', 'sap', 'generic_crm')),
    display_name        VARCHAR(160) NOT NULL,
    external_office_id  VARCHAR(120),
    base_url            TEXT NOT NULL,
    api_key_enc         TEXT,
    webhook_secret_enc  TEXT,
    granted_scopes      JSONB NOT NULL DEFAULT '["financials:read","valuation:read","sales:read","hr:read"]'::jsonb,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    last_synced_at      TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_erp_connections_owner
    ON public.erp_connections (owner_id, provider_code, is_active);

-- 2. Consentimentos explícitos por empresa (opt-in obrigatório + kill switch APD)
CREATE TABLE IF NOT EXISTS public.erp_company_consents (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    connection_id           UUID NOT NULL REFERENCES public.erp_connections(id) ON DELETE CASCADE,
    external_company_id     VARCHAR(120) NOT NULL,
    company_name            VARCHAR(220) NOT NULL,
    country_code            VARCHAR(8) NOT NULL DEFAULT 'AO',
    currency                VARCHAR(8) NOT NULL DEFAULT 'AOA',
    viabiliza_enabled       BOOLEAN NOT NULL DEFAULT FALSE,
    allow_valuation_sync    BOOLEAN NOT NULL DEFAULT FALSE,
    allow_price_benchmark   BOOLEAN NOT NULL DEFAULT FALSE,
    allow_hr_benchmark      BOOLEAN NOT NULL DEFAULT FALSE,
    linked_project_id       UUID,
    consent_granted_at      TIMESTAMPTZ,
    consent_revoked_at      TIMESTAMPTZ,
    last_synced_at          TIMESTAMPTZ,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (connection_id, external_company_id)
);

CREATE INDEX IF NOT EXISTS idx_erp_company_consents_active
    ON public.erp_company_consents (connection_id, viabiliza_enabled);

-- 3. Auditoria imutável de sincronizações e webhooks (rastreabilidade VFTA-DQ-001)
CREATE TABLE IF NOT EXISTS public.erp_sync_runs (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    connection_id           UUID REFERENCES public.erp_connections(id) ON DELETE SET NULL,
    provider_code           VARCHAR(40) NOT NULL DEFAULT 'contabiliza',
    external_company_id     VARCHAR(120),
    pack_type               VARCHAR(40) NOT NULL CHECK (pack_type IN ('companies', 'financial_pack', 'valuation_inputs', 'sales_pack', 'hr_pack', 'webhook')),
    event_name              VARCHAR(64),
    status                  VARCHAR(24) NOT NULL CHECK (status IN ('ok', 'quarantined', 'rejected', 'error', 'accepted')),
    records_ingested        INTEGER NOT NULL DEFAULT 0,
    records_quarantined     INTEGER NOT NULL DEFAULT 0,
    quality_class           VARCHAR(4) NOT NULL DEFAULT 'D3',
    dataset_version         VARCHAR(40) NOT NULL DEFAULT 'v1',
    payload_sha256          VARCHAR(64),
    error_summary           TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_erp_sync_runs_lookup
    ON public.erp_sync_runs (provider_code, external_company_id, created_at DESC);

-- 4. Benchmarks agregados de RH (salários/INSS) — k-anonimato >= 5 imposto na BD (zero PII)
CREATE TABLE IF NOT EXISTS public.cost_payroll_benchmarks (
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id                   VARCHAR(64) NOT NULL DEFAULT 'CONTABILIZA_ERP',
    country_code                VARCHAR(8) NOT NULL DEFAULT 'AO',
    province                    VARCHAR(80) NOT NULL DEFAULT 'Luanda',
    sector                      VARCHAR(80) NOT NULL DEFAULT 'geral',
    period_ym                   VARCHAR(7) NOT NULL,
    currency                    VARCHAR(8) NOT NULL DEFAULT 'AOA',
    active_employees_count      INTEGER NOT NULL CHECK (active_employees_count >= 0),
    k_anonymity_passed          BOOLEAN NOT NULL DEFAULT FALSE,
    avg_gross_salary            NUMERIC(18, 2),
    avg_inss_employer_pct       NUMERIC(8, 4),
    avg_inss_employee_pct       NUMERIC(8, 4),
    avg_total_personnel_cost    NUMERIC(18, 2),
    quality_class               VARCHAR(4) NOT NULL DEFAULT 'D6',
    validation_status           VARCHAR(24) NOT NULL DEFAULT 'quarantined' CHECK (validation_status IN ('pending', 'validated', 'quarantined', 'rejected', 'superseded')),
    external_ref_hash           VARCHAR(64),
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- Garantia rígida de k-anonimato >= 5: impede persistência de salários se k < 5
    CONSTRAINT chk_payroll_k_anonymity_strict CHECK (
        (k_anonymity_passed = TRUE AND active_employees_count >= 5)
        OR (avg_gross_salary IS NULL AND avg_total_personnel_cost IS NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_cost_payroll_benchmarks_lookup
    ON public.cost_payroll_benchmarks (country_code, sector, period_ym DESC);

-- 5. Blindagem RLS estrita (TO service_role)
ALTER TABLE public.erp_connections ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.erp_company_consents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.erp_sync_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.cost_payroll_benchmarks ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.erp_connections FROM anon, authenticated;
REVOKE ALL ON TABLE public.erp_company_consents FROM anon, authenticated;
REVOKE ALL ON TABLE public.erp_sync_runs FROM anon, authenticated;
REVOKE ALL ON TABLE public.cost_payroll_benchmarks FROM anon, authenticated;

DROP POLICY IF EXISTS "service_role_erp_connections" ON public.erp_connections;
CREATE POLICY "service_role_erp_connections" ON public.erp_connections FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_erp_company_consents" ON public.erp_company_consents;
CREATE POLICY "service_role_erp_company_consents" ON public.erp_company_consents FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_erp_sync_runs" ON public.erp_sync_runs;
CREATE POLICY "service_role_erp_sync_runs" ON public.erp_sync_runs FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_cost_payroll_benchmarks" ON public.cost_payroll_benchmarks;
CREATE POLICY "service_role_cost_payroll_benchmarks" ON public.cost_payroll_benchmarks FOR ALL TO service_role USING (true) WITH CHECK (true);
