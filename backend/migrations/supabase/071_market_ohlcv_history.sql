-- Migration 071: ViabilizA+ Markets — Séries Históricas Multi-Anuais OHLCV (IPOs BODIVA 2022–2026 & Feeds 5Y)
-- Armazena histórico normalizado diário por ticker e sessão para suportar horizontes 6M, 1A, YTD e Desde IPO (2022+).

ALTER TABLE public.market_companies
    ADD COLUMN IF NOT EXISTS ipo_date DATE,
    ADD COLUMN IF NOT EXISTS ipo_price NUMERIC(20, 4);

CREATE TABLE IF NOT EXISTS public.market_ohlcv_history (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ticker          VARCHAR(32) NOT NULL,
    session_date    DATE NOT NULL,
    open            NUMERIC(20, 4) NOT NULL,
    high            NUMERIC(20, 4) NOT NULL,
    low             NUMERIC(20, 4) NOT NULL,
    close           NUMERIC(20, 4) NOT NULL,
    volume          NUMERIC(20, 2) NOT NULL DEFAULT 0,
    adj_close       NUMERIC(20, 4),
    provenance      VARCHAR(32) NOT NULL DEFAULT 'official_history'
                    CHECK (provenance IN ('official_history', 'bulletin_official', 'yahoo_5y', 'ipo_milestone', 'synthetic_eod')),
    source_provider VARCHAR(140) NOT NULL DEFAULT 'ViabilizA+ Markets SSoT',
    event_tag       VARCHAR(64),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (ticker, session_date)
);

CREATE INDEX IF NOT EXISTS idx_market_ohlcv_history_ticker_date
    ON public.market_ohlcv_history (ticker, session_date DESC);

DROP TRIGGER IF EXISTS trg_market_ohlcv_history_updated_at ON public.market_ohlcv_history;
CREATE TRIGGER trg_market_ohlcv_history_updated_at
    BEFORE UPDATE ON public.market_ohlcv_history
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.market_ohlcv_history ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.market_ohlcv_history FROM anon, authenticated;
DROP POLICY IF EXISTS "service_role_market_ohlcv_history" ON public.market_ohlcv_history;
CREATE POLICY "service_role_market_ohlcv_history" ON public.market_ohlcv_history
    FOR ALL TO service_role USING (true) WITH CHECK (true);
