-- Migration 074: Correcção de schema dos RPCs atómicos 073 (V-SEC-12 & V-SEC-18)
-- Corrige:
--   1. connect_api_keys usa coluna `requests_count` (BIGINT, migração 049), não `usage_count`.
--   2. Tabela real de OTP é `public.email_otp_codes` com `id` e `consumed_at` (migração 013),
--      não `public.signup_otp_codes` (`email`, `used_at`).
-- NOTA: Append-only após 073. Executar manualmente no Supabase SQL Editor.

-- 1. Recriar quota mensal atómica de chaves Connect API com colunas reais
DROP FUNCTION IF EXISTS public.record_connect_api_key_usage_atomic(TEXT, VARCHAR);

CREATE OR REPLACE FUNCTION public.record_connect_api_key_usage_atomic(
    p_key_hash TEXT,
    p_period_ym VARCHAR(7)
)
RETURNS TABLE (
    id UUID,
    owner_id UUID,
    key_name VARCHAR(120),
    key_prefix VARCHAR(24),
    scopes JSONB,
    monthly_quota INTEGER,
    requests_count BIGINT,
    quota_period_ym VARCHAR(7),
    quota_exceeded BOOLEAN
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_row public.connect_api_keys%ROWTYPE;
BEGIN
    SELECT * INTO v_row
    FROM public.connect_api_keys
    WHERE key_hash = p_key_hash
      AND is_active = TRUE
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN;
    END IF;

    IF COALESCE(v_row.quota_period_ym, '') <> p_period_ym THEN
        UPDATE public.connect_api_keys
        SET quota_period_ym = p_period_ym,
            requests_count = 1,
            last_used_at = NOW()
        WHERE connect_api_keys.id = v_row.id
        RETURNING * INTO v_row;

        RETURN QUERY SELECT
            v_row.id,
            v_row.owner_id,
            v_row.key_name,
            v_row.key_prefix,
            to_jsonb(v_row.scopes),
            v_row.monthly_quota,
            v_row.requests_count,
            v_row.quota_period_ym,
            FALSE;
        RETURN;
    END IF;

    IF COALESCE(v_row.requests_count, 0) >= COALESCE(v_row.monthly_quota, 100) THEN
        RETURN QUERY SELECT
            v_row.id,
            v_row.owner_id,
            v_row.key_name,
            v_row.key_prefix,
            to_jsonb(v_row.scopes),
            v_row.monthly_quota,
            v_row.requests_count,
            v_row.quota_period_ym,
            TRUE;
        RETURN;
    END IF;

    UPDATE public.connect_api_keys
    SET requests_count = COALESCE(requests_count, 0) + 1,
        last_used_at = NOW()
    WHERE connect_api_keys.id = v_row.id
    RETURNING * INTO v_row;

    RETURN QUERY SELECT
        v_row.id,
        v_row.owner_id,
        v_row.key_name,
        v_row.key_prefix,
        to_jsonb(v_row.scopes),
        v_row.monthly_quota,
        v_row.requests_count,
        v_row.quota_period_ym,
        FALSE;
END;
$$;

REVOKE ALL ON FUNCTION public.record_connect_api_key_usage_atomic(TEXT, VARCHAR) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.record_connect_api_key_usage_atomic(TEXT, VARCHAR) TO service_role;

-- 2. Substituir incremento atómico OTP para tabela/colunas reais (email_otp_codes, id, consumed_at)
DROP FUNCTION IF EXISTS public.increment_signup_otp_attempts_atomic(TEXT);
DROP FUNCTION IF EXISTS public.increment_signup_otp_attempts_atomic(UUID);

CREATE OR REPLACE FUNCTION public.increment_signup_otp_attempts_atomic(
    p_otp_id UUID
)
RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_attempts INTEGER;
BEGIN
    UPDATE public.email_otp_codes
    SET attempts = COALESCE(attempts, 0) + 1
    WHERE id = p_otp_id
      AND consumed_at IS NULL
    RETURNING attempts INTO v_attempts;

    RETURN COALESCE(v_attempts, 0);
END;
$$;

REVOKE ALL ON FUNCTION public.increment_signup_otp_attempts_atomic(UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.increment_signup_otp_attempts_atomic(UUID) TO service_role;
