-- Migration 045: Módulo Autónomo ViabilizA+ IPO & Corporate Valuation
-- Adiciona suporte a CVE (Cabo Verde / BVC), plano separado ipo_advisory e tabela ipo_mandates

ALTER TABLE public.projects DROP CONSTRAINT IF EXISTS projects_currency_check;
ALTER TABLE public.projects
    ADD CONSTRAINT projects_currency_check
    CHECK (currency IN (
        'USD', 'EUR', 'AOA', 'ZAR', 'NGN', 'KES',
        'GHS', 'MZN', 'TZS', 'XOF', 'XAF',
        'EGP', 'MAD', 'ETB', 'BWP', 'NAD', 'RWF', 'UGX', 'ZMW', 'CDF',
        'ZWG', 'MGA', 'MWK', 'MUR', 'SZL', 'LSL', 'SCR', 'KMF', 'CVE'
    ));

ALTER TABLE public.reports DROP CONSTRAINT IF EXISTS reports_currency_check;
ALTER TABLE public.reports
    ADD CONSTRAINT reports_currency_check
    CHECK (currency IN (
        'USD', 'EUR', 'AOA', 'ZAR', 'NGN', 'KES',
        'GHS', 'MZN', 'TZS', 'XOF', 'XAF',
        'EGP', 'MAD', 'ETB', 'BWP', 'NAD', 'RWF', 'UGX', 'ZMW', 'CDF',
        'ZWG', 'MGA', 'MWK', 'MUR', 'SZL', 'LSL', 'SCR', 'KMF', 'CVE'
    ));

CREATE TABLE IF NOT EXISTS public.ipo_mandates (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id                UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    client_company_id       UUID REFERENCES public.office_client_companies(id) ON DELETE SET NULL,
    project_id              UUID REFERENCES public.projects(id) ON DELETE SET NULL,
    company_name            VARCHAR(220) NOT NULL,
    exchange_code           VARCHAR(20) NOT NULL DEFAULT 'BODIVA',
    listing_segment         VARCHAR(120),
    country                 VARCHAR(8) NOT NULL DEFAULT 'AO',
    currency                VARCHAR(8) NOT NULL DEFAULT 'AOA',
    sector                  VARCHAR(64) NOT NULL DEFAULT 'services',
    is_fintech              BOOLEAN NOT NULL DEFAULT false,
    auditor_name            VARCHAR(200),
    legal_advisor           VARCHAR(200),
    lead_coordinator        VARCHAR(200),
    historical_financials   JSONB NOT NULL DEFAULT '[]'::jsonb,
    valuation_inputs        JSONB NOT NULL DEFAULT '{}'::jsonb,
    readiness_checklist     JSONB NOT NULL DEFAULT '{}'::jsonb,
    last_valuation_result   JSONB NOT NULL DEFAULT '{}'::jsonb,
    status                  VARCHAR(30) NOT NULL DEFAULT 'structuring'
                            CHECK (status IN ('structuring', 'due_diligence', 'filing', 'listed', 'archived')),
    last_calculated_at      TIMESTAMPTZ,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ipo_mandates_owner
    ON public.ipo_mandates (owner_id, status, updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_ipo_mandates_exchange
    ON public.ipo_mandates (exchange_code, country);

DROP TRIGGER IF EXISTS trg_ipo_mandates_updated_at ON public.ipo_mandates;
CREATE TRIGGER trg_ipo_mandates_updated_at
    BEFORE UPDATE ON public.ipo_mandates
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.ipo_mandates ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_ipo_mandates" ON public.ipo_mandates;
CREATE POLICY "service_role_ipo_mandates" ON public.ipo_mandates
    FOR ALL USING (true) WITH CHECK (true);

UPDATE public.subscription_plans
SET features = features || '{"ipo_valuation_module": true}'::jsonb,
    updated_at = NOW()
WHERE code = 'enterprise';

INSERT INTO public.subscription_plans (
    code, name, description, price_monthly, price_yearly, currency,
    max_projects, max_users, max_monte_carlo_iterations, display_order, features, is_active
)
VALUES (
    'ipo_advisory',
    'IPO & Corporate Valuation (Add-On)',
    'Módulo autónomo para abertura de capital em bolsas africanas (BODIVA, JSE, NGX, BVM, BVC, CSE, EGX)',
    650.00,
    2100.00,
    'AOA',
    NULL,
    10,
    50000,
    6,
    '{"plan_tier":"special","emoji":"📈","ipo_valuation_module":true,"reports_international":true,"reports_bfa":true,"reports_bda":true,"reports_aipex":true,"bank_api":true,"monte_carlo":true,"sensitivity":true,"esg_basic":true,"esg_advanced":true,"digital_twin":true,"sroi":true,"priority_support":true,"scraping":true,"erp_billing_integration":true,"erp_auto_fiscal_invoice":true,"public_ppp_cba":true,"contact_only":false,"price_quarterly_aoa":650000,"price_semiannual_aoa":1200000,"price_yearly_aoa":2100000,"reference_quarterly_aoa":812500,"reference_semiannual_aoa":1500000,"reference_yearly_aoa":2625000,"billing_periods":["quarterly","semiannual","yearly"],"support_sla":"Dedicado (4h)"}'::jsonb,
    true
)
ON CONFLICT (code) DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description,
    features = EXCLUDED.features,
    is_active = true,
    updated_at = NOW();
