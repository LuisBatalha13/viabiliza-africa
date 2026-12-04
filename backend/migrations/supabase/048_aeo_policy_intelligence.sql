-- Migration 048: Africa Economic Observatory (AEO) & Policy Intelligence Engine inside ViabilizA+ Markets

CREATE TABLE IF NOT EXISTS public.aeo_country_profiles (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    country_code            VARCHAR(8) NOT NULL UNIQUE,
    iso3_code               VARCHAR(8) NOT NULL,
    country_name_pt         VARCHAR(120) NOT NULL,
    country_name_en         VARCHAR(120) NOT NULL,
    region_group            VARCHAR(40) NOT NULL DEFAULT 'SADC',
    currency                VARCHAR(8) NOT NULL,
    central_bank            VARCHAR(140) NOT NULL,
    gdp_usd_billions        NUMERIC(14, 3) NOT NULL DEFAULT 0,
    gdp_growth_pct          NUMERIC(8, 2) NOT NULL DEFAULT 0,
    inflation_pct           NUMERIC(8, 2) NOT NULL DEFAULT 0,
    policy_rate_pct         NUMERIC(8, 2) NOT NULL DEFAULT 0,
    fiscal_balance_gdp_pct  NUMERIC(8, 2) NOT NULL DEFAULT 0,
    tax_revenue_gdp_pct     NUMERIC(8, 2) NOT NULL DEFAULT 0,
    public_debt_gdp_pct     NUMERIC(8, 2) NOT NULL DEFAULT 0,
    external_debt_gdp_pct   NUMERIC(8, 2) NOT NULL DEFAULT 0,
    reserves_months_imports NUMERIC(8, 2) NOT NULL DEFAULT 0,
    fdi_gdp_pct             NUMERIC(8, 2) NOT NULL DEFAULT 0,
    exports_gdp_pct         NUMERIC(8, 2) NOT NULL DEFAULT 0,
    imports_gdp_pct         NUMERIC(8, 2) NOT NULL DEFAULT 0,
    electricity_access_pct  NUMERIC(8, 2) NOT NULL DEFAULT 0,
    internet_users_pct      NUMERIC(8, 2) NOT NULL DEFAULT 0,
    vat_rate_pct            NUMERIC(6, 2) NOT NULL DEFAULT 14.0,
    cit_rate_pct            NUMERIC(6, 2) NOT NULL DEFAULT 25.0,
    country_risk_premium_pct NUMERIC(6, 2) NOT NULL DEFAULT 5.0,
    esg_score               NUMERIC(6, 2) NOT NULL DEFAULT 55.0,
    governance_score        NUMERIC(6, 2) NOT NULL DEFAULT 50.0,
    policy_scores           JSONB NOT NULL DEFAULT '{}'::jsonb,
    scenarios               JSONB NOT NULL DEFAULT '{}'::jsonb,
    top_reforms             JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_provider         VARCHAR(140) NOT NULL DEFAULT 'World Bank Open Data + Central Banks / ViabilizA Curadoria',
    last_synced_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_aeo_country_region
    ON public.aeo_country_profiles (region_group, country_code);

DROP TRIGGER IF EXISTS trg_aeo_country_profiles_updated_at ON public.aeo_country_profiles;
CREATE TRIGGER trg_aeo_country_profiles_updated_at
    BEFORE UPDATE ON public.aeo_country_profiles
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.aeo_country_profiles ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_aeo_country_profiles" ON public.aeo_country_profiles;
CREATE POLICY "service_role_aeo_country_profiles" ON public.aeo_country_profiles
    FOR ALL USING (true) WITH CHECK (true);

CREATE TABLE IF NOT EXISTS public.aeo_regulatory_alerts (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    country_code    VARCHAR(8) NOT NULL,
    category        VARCHAR(40) NOT NULL DEFAULT 'fiscal_monetary',
    impact_level    VARCHAR(16) NOT NULL DEFAULT 'high'
                    CHECK (impact_level IN ('high', 'medium', 'low')),
    title_pt        VARCHAR(260) NOT NULL,
    title_en        VARCHAR(260) NOT NULL,
    summary_pt      TEXT NOT NULL,
    summary_en      TEXT NOT NULL,
    source_name     VARCHAR(160) NOT NULL,
    source_url      TEXT,
    published_date  DATE NOT NULL DEFAULT CURRENT_DATE,
    is_active       BOOLEAN NOT NULL DEFAULT true,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_aeo_alerts_country_date
    ON public.aeo_regulatory_alerts (country_code, published_date DESC);

ALTER TABLE public.aeo_regulatory_alerts ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_aeo_regulatory_alerts" ON public.aeo_regulatory_alerts;
CREATE POLICY "service_role_aeo_regulatory_alerts" ON public.aeo_regulatory_alerts
    FOR ALL USING (true) WITH CHECK (true);
