-- ============================================================================
-- Migration 083: Previsão de Preços (2026-2030) & Conformidade DSAR (30 Países)
-- RLS estrito + REVOKE ALL FROM anon, authenticated (VFTA-SEC-001)
-- ============================================================================

CREATE TABLE IF NOT EXISTS public.price_forecasts_cache (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    country           TEXT NOT NULL,
    category          TEXT NOT NULL DEFAULT 'general',
    normalized_key    TEXT NOT NULL,
    base_unit         TEXT NOT NULL DEFAULT 'un',
    horizon_start     INT NOT NULL,
    horizon_end       INT NOT NULL,
    model_name        TEXT NOT NULL DEFAULT 'damped_holt_winters',
    backtest_mape_pct NUMERIC(8, 2) NULL,
    series_json       JSONB NOT NULL DEFAULT '[]'::jsonb,
    data_cutoff_date  DATE NOT NULL,
    computed_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (country, normalized_key, base_unit, horizon_start, horizon_end)
);

CREATE INDEX IF NOT EXISTS idx_price_forecasts_lookup
    ON public.price_forecasts_cache(country, normalized_key, computed_at DESC);

ALTER TABLE public.price_forecasts_cache ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS price_forecasts_cache_service_role_all ON public.price_forecasts_cache;
CREATE POLICY price_forecasts_cache_service_role_all
    ON public.price_forecasts_cache FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.price_forecasts_cache FROM anon, authenticated;
GRANT ALL ON TABLE public.price_forecasts_cache TO service_role;

-- ── Consentimentos Auditáveis (30 Países · APD / POPIA / NDPA / DPA) ──
CREATE TABLE IF NOT EXISTS public.user_privacy_consents (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    country_code    TEXT NOT NULL DEFAULT 'AO',
    policy_version  TEXT NOT NULL DEFAULT '2027.1',
    consent_type    TEXT NOT NULL
                    CHECK (consent_type IN ('terms', 'privacy', 'marketing', 'erp_sync', 'statistical_k5')),
    granted         BOOLEAN NOT NULL DEFAULT false,
    ip_hash         TEXT NULL,
    granted_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at      TIMESTAMPTZ NULL,
    UNIQUE (user_id, consent_type, policy_version)
);

CREATE INDEX IF NOT EXISTS idx_user_privacy_consents_user
    ON public.user_privacy_consents(user_id, granted_at DESC);

ALTER TABLE public.user_privacy_consents ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS user_privacy_consents_service_role_all ON public.user_privacy_consents;
CREATE POLICY user_privacy_consents_service_role_all
    ON public.user_privacy_consents FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.user_privacy_consents FROM anon, authenticated;
GRANT ALL ON TABLE public.user_privacy_consents TO service_role;

-- ── Pedidos DSAR (Portabilidade, Rectificação & Direito ao Esquecimento) ──
CREATE TABLE IF NOT EXISTS public.privacy_dsar_requests (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    country_code    TEXT NOT NULL DEFAULT 'AO',
    request_type    TEXT NOT NULL CHECK (request_type IN ('export', 'erasure', 'rectification')),
    status          TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'processing', 'completed', 'cancelled')),
    reason          TEXT NULL,
    audit_sha256    TEXT NOT NULL,
    requested_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at    TIMESTAMPTZ NULL
);

CREATE INDEX IF NOT EXISTS idx_privacy_dsar_requests_user
    ON public.privacy_dsar_requests(user_id, requested_at DESC);

ALTER TABLE public.privacy_dsar_requests ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS privacy_dsar_requests_service_role_all ON public.privacy_dsar_requests;
CREATE POLICY privacy_dsar_requests_service_role_all
    ON public.privacy_dsar_requests FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.privacy_dsar_requests FROM anon, authenticated;
GRANT ALL ON TABLE public.privacy_dsar_requests TO service_role;
