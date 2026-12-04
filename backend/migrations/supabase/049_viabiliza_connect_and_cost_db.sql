-- Migration 049: ViabilizA+ Connect Layer & Africa Cost Intelligence Platform (ACIP)

CREATE TABLE IF NOT EXISTS public.cost_products (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_code    VARCHAR(64) NOT NULL UNIQUE,
    name_pt         VARCHAR(220) NOT NULL,
    name_en         VARCHAR(220) NOT NULL,
    category        VARCHAR(40) NOT NULL,
    unit            VARCHAR(40) NOT NULL,
    base_price_aoa  NUMERIC(18, 2) NOT NULL DEFAULT 0,
    specs           TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_cost_products_category
    ON public.cost_products (category, product_code);

CREATE TABLE IF NOT EXISTS public.cost_market_prices (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_code    VARCHAR(64) NOT NULL,
    product_name    VARCHAR(220) NOT NULL,
    country_code    VARCHAR(8) NOT NULL,
    province        VARCHAR(80) NOT NULL,
    supplier_name   VARCHAR(180) NOT NULL,
    price           NUMERIC(18, 2) NOT NULL,
    currency        VARCHAR(8) NOT NULL DEFAULT 'AOA',
    unit            VARCHAR(40) NOT NULL,
    source_type     VARCHAR(40) NOT NULL DEFAULT 'retail_board',
    verified        BOOLEAN NOT NULL DEFAULT true,
    collected_at    DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_cost_market_prices_lookup
    ON public.cost_market_prices (country_code, product_code, province, collected_at DESC);

CREATE TABLE IF NOT EXISTS public.cost_price_history (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_code    VARCHAR(64) NOT NULL,
    country_code    VARCHAR(8) NOT NULL,
    province        VARCHAR(80) NOT NULL,
    period_ym       VARCHAR(7) NOT NULL,
    average_price   NUMERIC(18, 2) NOT NULL,
    minimum_price   NUMERIC(18, 2) NOT NULL,
    maximum_price   NUMERIC(18, 2) NOT NULL,
    currency        VARCHAR(8) NOT NULL DEFAULT 'AOA',
    sample_count    INTEGER NOT NULL DEFAULT 1,
    UNIQUE (product_code, country_code, province, period_ym)
);

CREATE TABLE IF NOT EXISTS public.connect_normalized_feeds (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id            UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    feed_kind           VARCHAR(16) NOT NULL CHECK (feed_kind IN ('erp', 'banking')),
    source_system       VARCHAR(40) NOT NULL,
    company_name        VARCHAR(220) NOT NULL,
    period_label        VARCHAR(40) NOT NULL,
    currency            VARCHAR(8) NOT NULL DEFAULT 'AOA',
    canonical_payload   JSONB NOT NULL DEFAULT '{}'::jsonb,
    raw_mapping_stats   JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_connect_feeds_owner
    ON public.connect_normalized_feeds (owner_id, feed_kind, created_at DESC);

CREATE TABLE IF NOT EXISTS public.connect_api_keys (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id        UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    key_name        VARCHAR(120) NOT NULL,
    key_prefix      VARCHAR(24) NOT NULL,
    key_hash        VARCHAR(128) NOT NULL UNIQUE,
    scopes          JSONB NOT NULL DEFAULT '["prices:read","costing:write","connect:read"]'::jsonb,
    requests_count  BIGINT NOT NULL DEFAULT 0,
    last_used_at    TIMESTAMPTZ,
    is_active       BOOLEAN NOT NULL DEFAULT true,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_connect_api_keys_owner
    ON public.connect_api_keys (owner_id, is_active);

ALTER TABLE public.cost_products ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.cost_market_prices ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.cost_price_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.connect_normalized_feeds ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.connect_api_keys ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "service_role_cost_products" ON public.cost_products;
CREATE POLICY "service_role_cost_products" ON public.cost_products FOR ALL USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_cost_market_prices" ON public.cost_market_prices;
CREATE POLICY "service_role_cost_market_prices" ON public.cost_market_prices FOR ALL USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_cost_price_history" ON public.cost_price_history;
CREATE POLICY "service_role_cost_price_history" ON public.cost_price_history FOR ALL USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_connect_feeds" ON public.connect_normalized_feeds;
CREATE POLICY "service_role_connect_feeds" ON public.connect_normalized_feeds FOR ALL USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_connect_api_keys" ON public.connect_api_keys;
CREATE POLICY "service_role_connect_api_keys" ON public.connect_api_keys FOR ALL USING (true) WITH CHECK (true);
