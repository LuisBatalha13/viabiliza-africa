-- Migration 070: ViabilizA+ Markets Sprint 5 — Multi-Carteiras Markowitz & Preferências de Pesquisa

CREATE TABLE IF NOT EXISTS public.market_portfolios (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    name                VARCHAR(120) NOT NULL,
    objective           VARCHAR(32) NOT NULL DEFAULT 'max_sharpe'
                        CHECK (objective IN ('max_sharpe', 'min_variance', 'target_return')),
    base_currency       VARCHAR(8) NOT NULL DEFAULT 'USD'
                        CHECK (base_currency IN ('USD', 'AOA', 'EUR', 'ZAR')),
    target_value_usd    NUMERIC(18, 2) NOT NULL DEFAULT 1000000.00,
    holdings            JSONB NOT NULL DEFAULT '[]'::jsonb,
    constraints         JSONB NOT NULL DEFAULT '{}'::jsonb,
    last_snapshot       JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_market_portfolios_user
    ON public.market_portfolios (user_id, updated_at DESC);

DROP TRIGGER IF EXISTS trg_market_portfolios_updated_at ON public.market_portfolios;
CREATE TRIGGER trg_market_portfolios_updated_at
    BEFORE UPDATE ON public.market_portfolios
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.market_portfolios ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.market_portfolios FROM anon, authenticated;
DROP POLICY IF EXISTS "service_role_market_portfolios" ON public.market_portfolios;
CREATE POLICY "service_role_market_portfolios" ON public.market_portfolios
    FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE TABLE IF NOT EXISTS public.market_research_notes (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    ticker          VARCHAR(32) NOT NULL,
    stance          VARCHAR(24) NOT NULL DEFAULT 'neutral'
                    CHECK (stance IN ('bullish', 'neutral', 'bearish')),
    target_price    NUMERIC(18, 4),
    title           VARCHAR(180) NOT NULL,
    thesis_body     TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_market_research_notes_user
    ON public.market_research_notes (user_id, updated_at DESC);

DROP TRIGGER IF EXISTS trg_market_research_notes_updated_at ON public.market_research_notes;
CREATE TRIGGER trg_market_research_notes_updated_at
    BEFORE UPDATE ON public.market_research_notes
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.market_research_notes ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.market_research_notes FROM anon, authenticated;
DROP POLICY IF EXISTS "service_role_market_research_notes" ON public.market_research_notes;
CREATE POLICY "service_role_market_research_notes" ON public.market_research_notes
    FOR ALL TO service_role USING (true) WITH CHECK (true);
