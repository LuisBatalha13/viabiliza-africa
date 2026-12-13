-- Migration 058: V-MICO Sprint 1 — ERP Invoice Lines, Mapping Aliases, Outlier Quality & Price Benchmarks

-- 1. Estender catálogo mestre cost_products (Produtos, Serviços, RH e Ativos)
ALTER TABLE public.cost_products
    ADD COLUMN IF NOT EXISTS subcategory VARCHAR(80),
    ADD COLUMN IF NOT EXISTS item_type VARCHAR(24) NOT NULL DEFAULT 'product',
    ADD COLUMN IF NOT EXISTS brand VARCHAR(120),
    ADD COLUMN IF NOT EXISTS country_origin VARCHAR(8),
    ADD COLUMN IF NOT EXISTS active BOOLEAN NOT NULL DEFAULT true;

-- 2. Estender cost_market_prices -> PriceObservation completo (FX/USD, qualidade estatística e rastreabilidade)
ALTER TABLE public.cost_market_prices
    ADD COLUMN IF NOT EXISTS city VARCHAR(80),
    ADD COLUMN IF NOT EXISTS item_type VARCHAR(24) NOT NULL DEFAULT 'product',
    ADD COLUMN IF NOT EXISTS quantity NUMERIC(18, 4) NOT NULL DEFAULT 1,
    ADD COLUMN IF NOT EXISTS exchange_rate NUMERIC(18, 6),
    ADD COLUMN IF NOT EXISTS price_usd NUMERIC(18, 4),
    ADD COLUMN IF NOT EXISTS buyer VARCHAR(180),
    ADD COLUMN IF NOT EXISTS project_id UUID,
    ADD COLUMN IF NOT EXISTS invoice_reference VARCHAR(120),
    ADD COLUMN IF NOT EXISTS confidence_level NUMERIC(5, 2) NOT NULL DEFAULT 0.85,
    ADD COLUMN IF NOT EXISTS quality_status VARCHAR(16) NOT NULL DEFAULT 'VALID',
    ADD COLUMN IF NOT EXISTS z_score NUMERIC(10, 4) NOT NULL DEFAULT 0;

CREATE INDEX IF NOT EXISTS idx_cost_market_prices_quality
    ON public.cost_market_prices (country_code, product_code, quality_status, collected_at DESC);

-- 3. Dicionário de normalização de produtos (Mapping Engine: ERP/Fatura -> Master product_code)
CREATE TABLE IF NOT EXISTS public.cost_product_aliases (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alias_normalized    VARCHAR(240) NOT NULL UNIQUE,
    raw_example         VARCHAR(240) NOT NULL,
    product_code        VARCHAR(64) NOT NULL REFERENCES public.cost_products(product_code) ON DELETE CASCADE,
    source_system       VARCHAR(40) NOT NULL DEFAULT 'manual',
    confidence          NUMERIC(5, 2) NOT NULL DEFAULT 1.00,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_cost_product_aliases_product
    ON public.cost_product_aliases (product_code);

-- 4. Cabeçalho e Linhas de Faturas ERP (Dados privados do tenant; apenas cotações anonimizadas vão ao Observatório)
CREATE TABLE IF NOT EXISTS public.erp_invoice_headers (
    id                              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id                        UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    company_id                      VARCHAR(64),
    company_name                    VARCHAR(220) NOT NULL DEFAULT 'Empresa Cliente',
    source_system                   VARCHAR(40) NOT NULL DEFAULT 'erp',
    invoice_number                  VARCHAR(120) NOT NULL,
    supplier                        VARCHAR(220),
    country_code                    VARCHAR(8) NOT NULL DEFAULT 'AO',
    province                        VARCHAR(80) NOT NULL DEFAULT 'Luanda',
    city                            VARCHAR(80),
    invoice_date                    DATE NOT NULL DEFAULT CURRENT_DATE,
    currency                        VARCHAR(8) NOT NULL DEFAULT 'AOA',
    total_amount                    NUMERIC(18, 2) NOT NULL DEFAULT 0,
    mapped_lines_count              INTEGER NOT NULL DEFAULT 0,
    published_observations_count    INTEGER NOT NULL DEFAULT 0,
    created_at                      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_erp_invoice_headers_owner
    ON public.erp_invoice_headers (owner_id, invoice_date DESC, created_at DESC);

CREATE TABLE IF NOT EXISTS public.erp_invoice_lines (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    invoice_id          UUID NOT NULL REFERENCES public.erp_invoice_headers(id) ON DELETE CASCADE,
    product_code        VARCHAR(64),
    raw_sku             VARCHAR(80),
    description         VARCHAR(300) NOT NULL,
    quantity            NUMERIC(18, 4) NOT NULL DEFAULT 1,
    unit                VARCHAR(40) NOT NULL DEFAULT 'un',
    unit_price          NUMERIC(18, 4) NOT NULL,
    net_amount          NUMERIC(18, 2) NOT NULL,
    mapping_confidence  NUMERIC(5, 2) NOT NULL DEFAULT 0,
    quality_status      VARCHAR(16) NOT NULL DEFAULT 'VALID',
    z_score             NUMERIC(10, 4) NOT NULL DEFAULT 0,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_erp_invoice_lines_invoice
    ON public.erp_invoice_lines (invoice_id);

-- 5. Price Benchmark Engine Cache (ERP vs Numbeo vs ICP + Métricas de Dispersão)
CREATE TABLE IF NOT EXISTS public.price_benchmarks (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_code        VARCHAR(64) NOT NULL,
    country_code        VARCHAR(8) NOT NULL,
    city                VARCHAR(80) NOT NULL DEFAULT 'Todas',
    currency            VARCHAR(8) NOT NULL DEFAULT 'AOA',
    erp_avg             NUMERIC(18, 2),
    erp_min             NUMERIC(18, 2),
    erp_max             NUMERIC(18, 2),
    numbeo_avg          NUMERIC(18, 2),
    icp_equivalent      NUMERIC(18, 2),
    market_avg          NUMERIC(18, 2) NOT NULL,
    market_median       NUMERIC(18, 2) NOT NULL,
    market_std_dev      NUMERIC(18, 2) NOT NULL DEFAULT 0,
    deviation_numbeo    NUMERIC(8, 2),
    deviation_icp       NUMERIC(8, 2),
    valid_count         INTEGER NOT NULL DEFAULT 0,
    outlier_count       INTEGER NOT NULL DEFAULT 0,
    confidence_score    NUMERIC(5, 2) NOT NULL DEFAULT 0.70,
    last_update         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (product_code, country_code, city)
);

CREATE INDEX IF NOT EXISTS idx_price_benchmarks_lookup
    ON public.price_benchmarks (country_code, product_code, city);

-- 6. RLS & Segurança (acesso via backend service_role)
ALTER TABLE public.cost_product_aliases ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.erp_invoice_headers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.erp_invoice_lines ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.price_benchmarks ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.cost_product_aliases FROM anon, authenticated;
REVOKE ALL ON TABLE public.erp_invoice_headers FROM anon, authenticated;
REVOKE ALL ON TABLE public.erp_invoice_lines FROM anon, authenticated;
REVOKE ALL ON TABLE public.price_benchmarks FROM anon, authenticated;

DROP POLICY IF EXISTS "service_role_cost_product_aliases" ON public.cost_product_aliases;
CREATE POLICY "service_role_cost_product_aliases" ON public.cost_product_aliases
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_erp_invoice_headers" ON public.erp_invoice_headers;
CREATE POLICY "service_role_erp_invoice_headers" ON public.erp_invoice_headers
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_erp_invoice_lines" ON public.erp_invoice_lines;
CREATE POLICY "service_role_erp_invoice_lines" ON public.erp_invoice_lines
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_price_benchmarks" ON public.price_benchmarks;
CREATE POLICY "service_role_price_benchmarks" ON public.price_benchmarks
    FOR ALL TO service_role USING (true) WITH CHECK (true);
