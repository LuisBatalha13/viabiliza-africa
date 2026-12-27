-- ============================================================================
-- Migration 084: Portal Comercial de Dados via API (Viabiliza DaaS)
-- Chaves API guardadas apenas em hash SHA-256 (nunca em texto claro),
-- controlo de quotas mensais e registo de consumo/auditoria.
-- ============================================================================

CREATE TABLE IF NOT EXISTS public.daas_api_keys (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id            UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    organization_name   TEXT NOT NULL,
    label               TEXT NOT NULL DEFAULT 'Chave Principal',
    key_prefix          TEXT NOT NULL,
    key_hash            TEXT NOT NULL UNIQUE,
    tier                TEXT NOT NULL DEFAULT 'sandbox'
                        CHECK (tier IN ('sandbox', 'pro', 'institutional', 'government')),
    monthly_quota       INT NOT NULL DEFAULT 500 CHECK (monthly_quota > 0),
    requests_this_month INT NOT NULL DEFAULT 0 CHECK (requests_this_month >= 0),
    quota_month         TEXT NOT NULL DEFAULT to_char(now() AT TIME ZONE 'UTC', 'YYYY-MM'),
    allowed_scopes      TEXT[] NOT NULL DEFAULT ARRAY['prices', 'forecasts', 'indices']::text[],
    is_active           BOOLEAN NOT NULL DEFAULT true,
    last_used_at        TIMESTAMPTZ NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at          TIMESTAMPTZ NULL
);

CREATE INDEX IF NOT EXISTS idx_daas_api_keys_owner
    ON public.daas_api_keys(owner_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_daas_api_keys_hash
    ON public.daas_api_keys(key_hash)
    WHERE is_active = true;

ALTER TABLE public.daas_api_keys ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS daas_api_keys_service_role_all ON public.daas_api_keys;
CREATE POLICY daas_api_keys_service_role_all
    ON public.daas_api_keys FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.daas_api_keys FROM anon, authenticated;
GRANT ALL ON TABLE public.daas_api_keys TO service_role;

CREATE TABLE IF NOT EXISTS public.daas_usage_logs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    api_key_id      UUID NOT NULL REFERENCES public.daas_api_keys(id) ON DELETE CASCADE,
    endpoint        TEXT NOT NULL,
    country_filter  TEXT NULL,
    status_code     INT NOT NULL DEFAULT 200,
    latency_ms      INT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_daas_usage_logs_key
    ON public.daas_usage_logs(api_key_id, created_at DESC);

ALTER TABLE public.daas_usage_logs ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS daas_usage_logs_service_role_all ON public.daas_usage_logs;
CREATE POLICY daas_usage_logs_service_role_all
    ON public.daas_usage_logs FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.daas_usage_logs FROM anon, authenticated;
GRANT ALL ON TABLE public.daas_usage_logs TO service_role;
