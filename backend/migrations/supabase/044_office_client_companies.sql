-- ViabilizA+ África — Cadastro de Empresas Promotoras / Clientes dentro do Escritório
-- Executar após 043_add_institutional_models.sql

CREATE TABLE IF NOT EXISTS public.office_client_companies (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id                UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    company_name            VARCHAR(200) NOT NULL,
    company_tax_id          VARCHAR(50),
    promoter_type           VARCHAR(40) NOT NULL DEFAULT 'private_corporate',
    sector                  VARCHAR(64),
    country                 VARCHAR(8) NOT NULL DEFAULT 'AO',
    currency                VARCHAR(8) NOT NULL DEFAULT 'AOA',
    company_province        VARCHAR(80),
    company_municipality    VARCHAR(100),
    company_address         TEXT,
    company_activity        VARCHAR(300),
    company_phone           VARCHAR(30),
    company_email           VARCHAR(255),
    company_website         VARCHAR(300),
    rep_full_name           VARCHAR(200),
    rep_email               VARCHAR(255),
    rep_id_number           VARCHAR(40),
    rep_phone               VARCHAR(30),
    rep_role                VARCHAR(100),
    notes                   TEXT,
    status                  VARCHAR(20) NOT NULL DEFAULT 'active'
                            CHECK (status IN ('active', 'archived')),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_office_client_companies_owner
    ON public.office_client_companies (owner_id, status, company_name);

CREATE UNIQUE INDEX IF NOT EXISTS idx_office_client_owner_nif
    ON public.office_client_companies (owner_id, lower(company_tax_id))
    WHERE status = 'active' AND company_tax_id IS NOT NULL AND length(trim(company_tax_id)) > 0;

DROP TRIGGER IF EXISTS trg_office_client_companies_updated_at ON public.office_client_companies;
CREATE TRIGGER trg_office_client_companies_updated_at
    BEFORE UPDATE ON public.office_client_companies
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.office_client_companies ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_office_client_companies" ON public.office_client_companies;
CREATE POLICY "service_role_office_client_companies" ON public.office_client_companies
    FOR ALL USING (true) WITH CHECK (true);

ALTER TABLE public.projects
    ADD COLUMN IF NOT EXISTS client_company_id UUID
        REFERENCES public.office_client_companies(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_projects_client_company
    ON public.projects (client_company_id)
    WHERE client_company_id IS NOT NULL;
