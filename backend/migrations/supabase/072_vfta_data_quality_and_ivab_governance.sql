-- Migration 072: VFTA-DQ-001 Data Quality Governance & iVAB v2 Schema
-- NOTA: Append-only após 071_market_ohlcv_history.sql. Não destrutiva.
-- Executar manualmente no Supabase SQL Editor após revisão.

-- 1. Registo formal de fontes e licenças (VFTA-DQ-001 §5)
CREATE TABLE IF NOT EXISTS public.data_sources (
    source_id               VARCHAR(64) PRIMARY KEY,
    source_name             VARCHAR(200) NOT NULL,
    country                 VARCHAR(8) NOT NULL DEFAULT 'AO',
    source_type             VARCHAR(40) NOT NULL,
    collection_method       VARCHAR(64) NOT NULL,
    update_frequency        VARCHAR(40) NOT NULL DEFAULT 'EOD',
    licence_status          VARCHAR(40) NOT NULL DEFAULT 'pending_verification'
                            CHECK (licence_status IN ('pending_verification', 'verified', 'internal', 'restricted', 'expired')),
    redistribution_allowed  BOOLEAN NOT NULL DEFAULT FALSE,
    validation_status       VARCHAR(24) NOT NULL DEFAULT 'pending'
                            CHECK (validation_status IN ('pending', 'validated', 'quarantined', 'rejected', 'superseded')),
    failure_sla_hours       INTEGER NOT NULL DEFAULT 24,
    internal_owner          VARCHAR(160),
    reconciliation_notes    TEXT,
    last_successful_sync    TIMESTAMPTZ,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Camada RAW imutável (append-only) com proveniência completa
CREATE TABLE IF NOT EXISTS public.data_observations_raw (
    observation_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id               VARCHAR(64) NOT NULL REFERENCES public.data_sources(source_id),
    source_reference        TEXT,
    instrument_id           VARCHAR(64) NOT NULL,
    observation_date        DATE NOT NULL,
    publication_timestamp   TIMESTAMPTZ,
    ingestion_timestamp     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    currency                CHAR(3) NOT NULL DEFAULT 'AOA',
    unit                    VARCHAR(40) NOT NULL DEFAULT 'unit',
    raw_value               TEXT NOT NULL,
    normalized_value        NUMERIC(24, 8),
    sha256_hash             CHAR(64) NOT NULL,
    quality_class           CHAR(2) NOT NULL DEFAULT 'D6'
                            CHECK (quality_class IN ('D1', 'D2', 'D3', 'D4', 'D5', 'D6')),
    validation_status       VARCHAR(24) NOT NULL DEFAULT 'pending'
                            CHECK (validation_status IN ('pending', 'validated', 'quarantined', 'rejected', 'superseded')),
    transformation_version  VARCHAR(32) NOT NULL DEFAULT '1.0.0',
    dataset_version         VARCHAR(40) NOT NULL,
    licence_id              VARCHAR(64),
    superseded_by           UUID REFERENCES public.data_observations_raw(observation_id)
);

CREATE INDEX IF NOT EXISTS idx_data_obs_raw_lookup
    ON public.data_observations_raw (instrument_id, observation_date, validation_status);

-- 3. Séries cambiais históricas oficiais (sem ripple/drift sintético)
CREATE TABLE IF NOT EXISTS public.fx_rates_history (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    base_currency       CHAR(3) NOT NULL,
    quote_currency      CHAR(3) NOT NULL,
    rate_date           DATE NOT NULL,
    rate_value          NUMERIC(24, 8) NOT NULL CHECK (rate_value > 0),
    source_id           VARCHAR(64) NOT NULL REFERENCES public.data_sources(source_id),
    quality_class       CHAR(2) NOT NULL DEFAULT 'D4' CHECK (quality_class IN ('D1', 'D2', 'D3', 'D4', 'D5', 'D6')),
    validation_status   VARCHAR(24) NOT NULL DEFAULT 'pending'
                        CHECK (validation_status IN ('pending', 'validated', 'quarantined', 'rejected', 'superseded')),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (base_currency, quote_currency, rate_date, source_id)
);

-- 4. Eventos societários (desdobramentos, dividendos, direitos, fusões)
CREATE TABLE IF NOT EXISTS public.corporate_actions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ticker              VARCHAR(32) NOT NULL,
    ex_date             DATE NOT NULL,
    action_type         VARCHAR(32) NOT NULL
                        CHECK (action_type IN ('split', 'reverse_split', 'cash_dividend', 'stock_dividend', 'rights_issue', 'merger', 'delisting')),
    factor              NUMERIC(20, 8),
    cash_amount         NUMERIC(20, 4),
    currency            CHAR(3),
    source_id           VARCHAR(64) REFERENCES public.data_sources(source_id),
    quality_class       CHAR(2) NOT NULL DEFAULT 'D6' CHECK (quality_class IN ('D1', 'D2', 'D3', 'D4', 'D5', 'D6')),
    validation_status   VARCHAR(24) NOT NULL DEFAULT 'pending',
    notes               TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Calendários de negociação por bolsa
CREATE TABLE IF NOT EXISTS public.exchange_calendars (
    exchange_code       VARCHAR(20) NOT NULL,
    holiday_date        DATE NOT NULL,
    description         VARCHAR(160),
    PRIMARY KEY (exchange_code, holiday_date)
);

-- 6. Snapshots canónicos versionados dos índices iVAB (v1 legacy vs v2 canonical)
CREATE TABLE IF NOT EXISTS public.ivab_index_snapshots (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    index_code              VARCHAR(32) NOT NULL,
    methodology_version     VARCHAR(32) NOT NULL,
    dataset_version         VARCHAR(40) NOT NULL,
    snapshot_date           DATE NOT NULL,
    index_level             NUMERIC(20, 6) NOT NULL,
    divisor                 NUMERIC(28, 8),
    constituents_count      INTEGER NOT NULL DEFAULT 0,
    weights_json            JSONB NOT NULL DEFAULT '[]'::jsonb,
    quality_class           CHAR(2) NOT NULL DEFAULT 'D4' CHECK (quality_class IN ('D1', 'D2', 'D3', 'D4', 'D5', 'D6')),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (index_code, methodology_version, snapshot_date)
);

-- 7. Evolução segura de market_companies (alarga CHECK e adiciona governança free-float / listing)
ALTER TABLE public.market_companies
    ADD COLUMN IF NOT EXISTS listing_status VARCHAR(24) NOT NULL DEFAULT 'listed';
ALTER TABLE public.market_companies
    ADD COLUMN IF NOT EXISTS shares_outstanding NUMERIC(24, 4);
ALTER TABLE public.market_companies
    ADD COLUMN IF NOT EXISTS free_float_pct NUMERIC(8, 4);
ALTER TABLE public.market_companies
    ADD COLUMN IF NOT EXISTS quality_class CHAR(2) NOT NULL DEFAULT 'D6';
ALTER TABLE public.market_companies
    ADD COLUMN IF NOT EXISTS validation_status VARCHAR(24) NOT NULL DEFAULT 'pending';

ALTER TABLE public.market_companies DROP CONSTRAINT IF EXISTS market_companies_data_freshness_check;
ALTER TABLE public.market_companies
    ADD CONSTRAINT market_companies_data_freshness_check
    CHECK (data_freshness IN ('eod', 'delayed_15m', 'bulletin_official', 'realtime', 'reference_baseline'));

-- 8. RLS obrigatório em todas as novas tabelas
ALTER TABLE public.data_sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.data_observations_raw ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.fx_rates_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.corporate_actions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.exchange_calendars ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ivab_index_snapshots ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "service_role_data_sources" ON public.data_sources;
CREATE POLICY "service_role_data_sources" ON public.data_sources FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_data_obs_raw" ON public.data_observations_raw;
CREATE POLICY "service_role_data_obs_raw" ON public.data_observations_raw FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_fx_history" ON public.fx_rates_history;
CREATE POLICY "service_role_fx_history" ON public.fx_rates_history FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_corp_actions" ON public.corporate_actions;
CREATE POLICY "service_role_corp_actions" ON public.corporate_actions FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_ex_calendars" ON public.exchange_calendars;
CREATE POLICY "service_role_ex_calendars" ON public.exchange_calendars FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_ivab_snapshots" ON public.ivab_index_snapshots;
CREATE POLICY "service_role_ivab_snapshots" ON public.ivab_index_snapshots FOR ALL TO service_role USING (true) WITH CHECK (true);

-- 9. Seed inicial do registo de fontes (DATA_SOURCE_REGISTRY.md — todas pendentes de verificação legal)
INSERT INTO public.data_sources (source_id, source_name, country, source_type, collection_method, update_frequency, licence_status, redistribution_allowed, validation_status)
VALUES
    ('BODIVA_BULLETIN', 'BODIVA — Boletim Diário Oficial', 'AO', 'official', 'authorized_import', 'EOD', 'pending_verification', false, 'pending'),
    ('BNA_FX_POLICY', 'Banco Nacional de Angola — Câmbio & Taxa Directora', 'AO', 'official', 'manual_curated', 'EOD', 'pending_verification', false, 'quarantined'),
    ('YAHOO_FINANCE_FEED', 'Yahoo Finance (Delayed/EOD)', 'ZA', 'third_party_delayed', 'unofficial_api', 'EOD', 'pending_verification', false, 'pending'),
    ('WORLD_BANK_OPEN_DATA', 'World Bank Open Data API', 'AFR', 'multilateral', 'public_api', 'ANNUAL', 'pending_verification', true, 'pending'),
    ('NUMBEO_ADAPTER', 'Numbeo Cost of Living API', 'GLB', 'third_party', 'api_or_scrape', 'MONTHLY', 'pending_verification', false, 'pending'),
    ('IPO_HISTORICAL_CATALOG', 'Âncoras Históricas IPO (D4)', 'AO', 'reference_anchors', 'static_catalog', 'STATIC', 'internal', true, 'validated')
ON CONFLICT (source_id) DO NOTHING;
