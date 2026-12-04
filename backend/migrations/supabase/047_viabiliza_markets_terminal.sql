-- Migration 047: ViabilizA+ Markets — Terminal de Bolsas Angola (BODIVA) + SADC & África
-- Tabelas SSoT para empresas cotadas, cotações EOD/Delayed, múltiplos comparáveis e rendimentos soberanos (CAPM Rf)

CREATE TABLE IF NOT EXISTS public.market_companies (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ticker              VARCHAR(32) NOT NULL UNIQUE,
    isin                VARCHAR(32),
    company_name        VARCHAR(220) NOT NULL,
    exchange_code       VARCHAR(20) NOT NULL,
    country             VARCHAR(8) NOT NULL,
    currency            VARCHAR(8) NOT NULL,
    sector              VARCHAR(64) NOT NULL,
    yahoo_symbol        VARCHAR(40),
    latest_price        NUMERIC(20, 4) NOT NULL DEFAULT 0,
    prev_close          NUMERIC(20, 4) NOT NULL DEFAULT 0,
    change_pct          NUMERIC(10, 4) NOT NULL DEFAULT 0,
    day_high            NUMERIC(20, 4),
    day_low             NUMERIC(20, 4),
    volume              NUMERIC(20, 2) NOT NULL DEFAULT 0,
    market_cap          NUMERIC(24, 2) NOT NULL DEFAULT 0,
    enterprise_value    NUMERIC(24, 2) NOT NULL DEFAULT 0,
    revenue_ttm         NUMERIC(24, 2) NOT NULL DEFAULT 0,
    ebitda_ttm          NUMERIC(24, 2) NOT NULL DEFAULT 0,
    net_income_ttm      NUMERIC(24, 2) NOT NULL DEFAULT 0,
    net_debt            NUMERIC(24, 2) NOT NULL DEFAULT 0,
    total_equity        NUMERIC(24, 2) NOT NULL DEFAULT 0,
    ev_ebitda           NUMERIC(12, 4),
    ev_revenue          NUMERIC(12, 4),
    pe_ratio            NUMERIC(12, 4),
    pbv_ratio           NUMERIC(12, 4),
    peg_ratio           NUMERIC(12, 4),
    psales_ratio        NUMERIC(12, 4),
    roe_pct             NUMERIC(10, 2),
    ebitda_margin_pct   NUMERIC(10, 2),
    dividend_yield_pct  NUMERIC(10, 2),
    beta                NUMERIC(8, 3) NOT NULL DEFAULT 1.0,
    data_freshness      VARCHAR(24) NOT NULL DEFAULT 'eod'
                        CHECK (data_freshness IN ('eod', 'delayed_15m', 'bulletin_official', 'realtime')),
    source_provider     VARCHAR(120) NOT NULL DEFAULT 'ViabilizA Curated SSoT',
    price_history       JSONB NOT NULL DEFAULT '[]'::jsonb,
    annual_financials   JSONB NOT NULL DEFAULT '[]'::jsonb,
    description         TEXT,
    quote_updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_market_companies_exchange
    ON public.market_companies (exchange_code, sector);

CREATE INDEX IF NOT EXISTS idx_market_companies_country
    ON public.market_companies (country, currency);

DROP TRIGGER IF EXISTS trg_market_companies_updated_at ON public.market_companies;
CREATE TRIGGER trg_market_companies_updated_at
    BEFORE UPDATE ON public.market_companies
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.market_companies ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_market_companies" ON public.market_companies;
CREATE POLICY "service_role_market_companies" ON public.market_companies
    FOR ALL USING (true) WITH CHECK (true);

CREATE TABLE IF NOT EXISTS public.market_sovereign_yields (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    instrument_code     VARCHAR(48) NOT NULL UNIQUE,
    country             VARCHAR(8) NOT NULL,
    exchange_code       VARCHAR(20) NOT NULL,
    currency            VARCHAR(8) NOT NULL,
    issuer              VARCHAR(140) NOT NULL,
    maturity_years      NUMERIC(6, 2) NOT NULL,
    yield_pct           NUMERIC(8, 3) NOT NULL,
    coupon_pct          NUMERIC(8, 3),
    source_provider     VARCHAR(120) NOT NULL DEFAULT 'BNA / BODIVA / Central Banks',
    as_of_date          DATE NOT NULL DEFAULT CURRENT_DATE,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_market_sovereign_yields_country
    ON public.market_sovereign_yields (country, maturity_years);

DROP TRIGGER IF EXISTS trg_market_sovereign_yields_updated_at ON public.market_sovereign_yields;
CREATE TRIGGER trg_market_sovereign_yields_updated_at
    BEFORE UPDATE ON public.market_sovereign_yields
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.market_sovereign_yields ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_market_sovereign_yields" ON public.market_sovereign_yields;
CREATE POLICY "service_role_market_sovereign_yields" ON public.market_sovereign_yields
    FOR ALL USING (true) WITH CHECK (true);

UPDATE public.subscription_plans
SET features = features || '{"markets_terminal": true}'::jsonb,
    updated_at = NOW()
WHERE code IN ('ipo_advisory', 'enterprise');
