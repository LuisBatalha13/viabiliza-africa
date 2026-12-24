-- Migration 079: Base de Preços Pan-Africana Limpa & Normalizada (VFTA-DQ-001)
-- Append-only após 078_viabiliza_industrias_dst001.sql. Executar manualmente no Supabase SQL Editor.
-- Pipeline: RAW (imutável) -> STAGING -> QUALITY (IQR/dedup SHA-256) -> CANONICAL (Mediana/P25/P75, k>=5).

CREATE TABLE IF NOT EXISTS public.price_observations_raw (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    observation_hash        CHAR(64) NOT NULL UNIQUE,
    source_id               VARCHAR(64) NOT NULL REFERENCES public.data_sources(source_id),
    source_url              TEXT,
    country                 CHAR(2) NOT NULL,
    category                VARCHAR(64) NOT NULL DEFAULT 'general',
    raw_name                VARCHAR(240) NOT NULL,
    normalized_key          VARCHAR(140) NOT NULL,
    observation_date        DATE NOT NULL,
    ingestion_timestamp     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    currency                CHAR(3) NOT NULL,
    raw_price               NUMERIC(20, 4) NOT NULL CHECK (raw_price > 0),
    base_unit               VARCHAR(20) NOT NULL DEFAULT 'unit',
    pack_qty_base           NUMERIC(18, 6) NOT NULL DEFAULT 1,
    unit_price_local        NUMERIC(22, 6) NOT NULL CHECK (unit_price_local > 0),
    unit_price_usd          NUMERIC(22, 6) NOT NULL CHECK (unit_price_usd > 0),
    quality_class           CHAR(2) NOT NULL DEFAULT 'D6'
                            CHECK (quality_class IN ('D1', 'D2', 'D3', 'D4', 'D5', 'D6')),
    validation_status       VARCHAR(24) NOT NULL DEFAULT 'pending'
                            CHECK (validation_status IN ('pending', 'validated', 'quarantined', 'rejected', 'superseded')),
    quarantine_reason       VARCHAR(64)
);

CREATE INDEX IF NOT EXISTS idx_price_obs_country_cat
    ON public.price_observations_raw (country, category, base_unit, observation_date DESC);

DROP TRIGGER IF EXISTS trg_price_obs_raw_immutable ON public.price_observations_raw;
CREATE TRIGGER trg_price_obs_raw_immutable
    BEFORE UPDATE OR DELETE ON public.price_observations_raw
    FOR EACH ROW EXECUTE FUNCTION public.ind_prevent_mutation();

CREATE TABLE IF NOT EXISTS public.price_canonical_aggregates (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    country                 CHAR(2) NOT NULL,
    category                VARCHAR(64) NOT NULL,
    normalized_key          VARCHAR(140) NOT NULL,
    base_unit               VARCHAR(20) NOT NULL,
    period_month            DATE NOT NULL,
    n_obs                   INTEGER NOT NULL CHECK (n_obs >= 1),
    median_price_usd        NUMERIC(22, 6) NOT NULL,
    p25_price_usd           NUMERIC(22, 6),
    p75_price_usd           NUMERIC(22, 6),
    median_price_local      NUMERIC(22, 6),
    currency                CHAR(3) NOT NULL,
    quality_class           CHAR(2) NOT NULL DEFAULT 'D6'
                            CHECK (quality_class IN ('D1', 'D2', 'D3', 'D4', 'D5', 'D6')),
    suppressed_k5           BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (country, category, normalized_key, base_unit, period_month, quality_class)
);

DO $$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY['price_observations_raw', 'price_canonical_aggregates']
    LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY;', t);
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM anon, authenticated;', t);
        EXECUTE format('DROP POLICY IF EXISTS "service_role_%s" ON public.%I;', t, t);
        EXECUTE format(
            'CREATE POLICY "service_role_%s" ON public.%I FOR ALL TO service_role USING (true) WITH CHECK (true);',
            t, t
        );
    END LOOP;
END;
$$;

INSERT INTO public.data_sources (
    source_id, source_name, country, source_type, collection_method,
    update_frequency, licence_status, redistribution_allowed, validation_status, failure_sla_hours
)
VALUES
    ('APIFY_JUMIA_SCRAPER', 'Apify — Jumia Product Scraper (E64Zgjyc8Kg23Dhf0)', 'AFR', 'third_party_scraper', 'apify_rest_api', 'WEEKLY', 'pending_verification', false, 'pending', 192),
    ('REEF_API_AGGREGATOR', 'ReefAPI — Multi-Source Retail & Market Data', 'AFR', 'third_party', 'api_key', 'WEEKLY', 'pending_verification', false, 'pending', 192)
ON CONFLICT (source_id) DO NOTHING;
