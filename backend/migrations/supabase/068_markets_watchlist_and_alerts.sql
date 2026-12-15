-- Migration 068: ViabilizA+ Markets Sprint 3 — Watchlist Pessoal & Alertas Pós-Fecho (16h30 WAT)

CREATE TABLE IF NOT EXISTS public.market_watchlists (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    ticker      VARCHAR(32) NOT NULL,
    notes       VARCHAR(240),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, ticker)
);

CREATE INDEX IF NOT EXISTS idx_market_watchlists_user
    ON public.market_watchlists (user_id, created_at DESC);

ALTER TABLE public.market_watchlists ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.market_watchlists FROM anon, authenticated;
DROP POLICY IF EXISTS "service_role_market_watchlists" ON public.market_watchlists;
CREATE POLICY "service_role_market_watchlists" ON public.market_watchlists
    FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE TABLE IF NOT EXISTS public.market_price_alerts (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    target_code         VARCHAR(48) NOT NULL,
    alert_type          VARCHAR(32) NOT NULL
                        CHECK (
                            alert_type IN (
                                'price_above',
                                'price_below',
                                'change_pct_abs_gte',
                                'yield_above',
                                'fx_usd_aoa_above'
                            )
                        ),
    threshold_value     NUMERIC(18, 4) NOT NULL,
    is_active           BOOLEAN NOT NULL DEFAULT true,
    trigger_count       INTEGER NOT NULL DEFAULT 0,
    last_triggered_at   TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_market_price_alerts_user
    ON public.market_price_alerts (user_id, is_active, created_at DESC);

DROP TRIGGER IF EXISTS trg_market_price_alerts_updated_at ON public.market_price_alerts;
CREATE TRIGGER trg_market_price_alerts_updated_at
    BEFORE UPDATE ON public.market_price_alerts
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.market_price_alerts ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.market_price_alerts FROM anon, authenticated;
DROP POLICY IF EXISTS "service_role_market_price_alerts" ON public.market_price_alerts;
CREATE POLICY "service_role_market_price_alerts" ON public.market_price_alerts
    FOR ALL TO service_role USING (true) WITH CHECK (true);
