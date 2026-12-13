-- Migration 061: V-MICO Live External Benchmarks Cache (World Bank ICP & Optional Numbeo API)

-- 1. Cache oficial World Bank ICP (PA.NUS.PPP, PA.NUS.PRVT.PP, PA.NUS.FCRF)
CREATE TABLE IF NOT EXISTS public.external_icp_country_cache (
    country_code                VARCHAR(8) PRIMARY KEY,
    iso3_code                   VARCHAR(8) NOT NULL,
    ppp_gdp                     NUMERIC(18, 6),
    ppp_private                 NUMERIC(18, 6),
    wb_exchange_rate            NUMERIC(18, 6),
    price_level_ratio           NUMERIC(10, 4),
    private_price_level_ratio   NUMERIC(10, 4),
    data_year                   VARCHAR(8),
    source_provider             VARCHAR(140) NOT NULL DEFAULT 'World Bank Open Data API (v2) — ICP PPP',
    synced_at                   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Cache opcional Numbeo (alimentado quando NUMBEO_API_KEY estiver configurada)
CREATE TABLE IF NOT EXISTS public.external_numbeo_cache (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    country_code        VARCHAR(8) NOT NULL,
    city                VARCHAR(80) NOT NULL,
    product_code        VARCHAR(64) NOT NULL,
    numbeo_item_name    VARCHAR(180),
    price_local         NUMERIC(18, 4) NOT NULL,
    currency            VARCHAR(8) NOT NULL DEFAULT 'AOA',
    contributors        INTEGER NOT NULL DEFAULT 0,
    source_provider     VARCHAR(140) NOT NULL DEFAULT 'Numbeo Official API',
    synced_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (country_code, city, product_code)
);

CREATE INDEX IF NOT EXISTS idx_external_numbeo_lookup
    ON public.external_numbeo_cache (country_code, city, product_code);

-- 3. Metadados de proveniência explícita em price_benchmarks
ALTER TABLE public.price_benchmarks
    ADD COLUMN IF NOT EXISTS icp_source VARCHAR(48) NOT NULL DEFAULT 'parametric_icp_model',
    ADD COLUMN IF NOT EXISTS icp_year VARCHAR(8),
    ADD COLUMN IF NOT EXISTS numbeo_source VARCHAR(48) NOT NULL DEFAULT 'parametric_city_model';

-- 4. RLS & Segurança (service_role)
ALTER TABLE public.external_icp_country_cache ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.external_numbeo_cache ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.external_icp_country_cache FROM anon, authenticated;
REVOKE ALL ON TABLE public.external_numbeo_cache FROM anon, authenticated;

DROP POLICY IF EXISTS "service_role_external_icp_cache" ON public.external_icp_country_cache;
CREATE POLICY "service_role_external_icp_cache" ON public.external_icp_country_cache
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_external_numbeo_cache" ON public.external_numbeo_cache;
CREATE POLICY "service_role_external_numbeo_cache" ON public.external_numbeo_cache
    FOR ALL TO service_role USING (true) WITH CHECK (true);
