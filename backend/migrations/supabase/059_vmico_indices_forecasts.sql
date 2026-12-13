-- Migration 059: V-MICO Sprint 2 — Composite Sector Indices, Price Forecasts & Sales Forecasts

-- 1. Índices Sectoriais Compostos Base 100 (Construção, Industrial, Agricultura)
CREATE TABLE IF NOT EXISTS public.cost_sector_indices (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    index_type          VARCHAR(24) NOT NULL CHECK (index_type IN ('construction', 'industrial', 'agriculture')),
    country_code        VARCHAR(8) NOT NULL,
    month_ym            VARCHAR(7) NOT NULL,
    index_value         NUMERIC(10, 4) NOT NULL DEFAULT 100.0,
    mom_change_pct      NUMERIC(8, 2) NOT NULL DEFAULT 0.0,
    basket_items_count  INTEGER NOT NULL DEFAULT 0,
    currency            VARCHAR(8) NOT NULL DEFAULT 'AOA',
    computed_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (index_type, country_code, month_ym)
);

CREATE INDEX IF NOT EXISTS idx_cost_sector_indices_lookup
    ON public.cost_sector_indices (country_code, index_type, month_ym);

-- 2. PriceForecast (Holt-Winters Damped Trend em NumPy + Intervalos de Confiança)
CREATE TABLE IF NOT EXISTS public.price_forecasts (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_code        VARCHAR(64) NOT NULL,
    country_code        VARCHAR(8) NOT NULL,
    province            VARCHAR(80) NOT NULL DEFAULT 'Todas',
    currency            VARCHAR(8) NOT NULL DEFAULT 'AOA',
    forecast_ym         VARCHAR(7) NOT NULL,
    predicted_price     NUMERIC(18, 2) NOT NULL,
    lower_bound         NUMERIC(18, 2) NOT NULL,
    upper_bound         NUMERIC(18, 2) NOT NULL,
    confidence          NUMERIC(5, 2) NOT NULL DEFAULT 0.85,
    model_name          VARCHAR(64) NOT NULL DEFAULT 'holt_damped_numpy',
    computed_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (product_code, country_code, province, forecast_ym)
);

CREATE INDEX IF NOT EXISTS idx_price_forecasts_lookup
    ON public.price_forecasts (product_code, country_code, province, forecast_ym);

-- 3. SalesForecast (Volume & Receita previstos com sazonalidade SADC e drivers macro AEO)
CREATE TABLE IF NOT EXISTS public.sales_forecasts (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_code        VARCHAR(64) NOT NULL,
    country_code        VARCHAR(8) NOT NULL,
    province            VARCHAR(80) NOT NULL DEFAULT 'Todas',
    currency            VARCHAR(8) NOT NULL DEFAULT 'AOA',
    forecast_ym         VARCHAR(7) NOT NULL,
    predicted_volume    NUMERIC(18, 2) NOT NULL,
    predicted_revenue   NUMERIC(18, 2) NOT NULL,
    lower_revenue       NUMERIC(18, 2) NOT NULL,
    upper_revenue       NUMERIC(18, 2) NOT NULL,
    confidence          NUMERIC(5, 2) NOT NULL DEFAULT 0.82,
    model_name          VARCHAR(64) NOT NULL DEFAULT 'macro_seasonal_ramp',
    computed_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (product_code, country_code, province, forecast_ym)
);

CREATE INDEX IF NOT EXISTS idx_sales_forecasts_lookup
    ON public.sales_forecasts (product_code, country_code, province, forecast_ym);

-- 4. RLS & Segurança (service_role)
ALTER TABLE public.cost_sector_indices ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.price_forecasts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.sales_forecasts ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.cost_sector_indices FROM anon, authenticated;
REVOKE ALL ON TABLE public.price_forecasts FROM anon, authenticated;
REVOKE ALL ON TABLE public.sales_forecasts FROM anon, authenticated;

DROP POLICY IF EXISTS "service_role_cost_sector_indices" ON public.cost_sector_indices;
CREATE POLICY "service_role_cost_sector_indices" ON public.cost_sector_indices
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_price_forecasts" ON public.price_forecasts;
CREATE POLICY "service_role_price_forecasts" ON public.price_forecasts
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_sales_forecasts" ON public.sales_forecasts;
CREATE POLICY "service_role_sales_forecasts" ON public.sales_forecasts
    FOR ALL TO service_role USING (true) WITH CHECK (true);
