-- Migration 073: VFTA Atomic PostgreSQL RPCs (V-SEC-12 & V-SEC-18)
-- Elimina race conditions multi-worker em rate limiting, OTP e quotas Connect API.
-- NOTA: Append-only após 072. Executar manualmente no Supabase SQL Editor.

-- 1. Rate limiting atómico (INSERT/LOCK por rate_key)
CREATE OR REPLACE FUNCTION public.check_and_increment_rate_limit(
    p_rate_key TEXT,
    p_max_attempts INTEGER,
    p_window_seconds INTEGER
)
RETURNS TABLE (allowed BOOLEAN, current_count INTEGER)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_now_ts DOUBLE PRECISION := EXTRACT(EPOCH FROM NOW());
    v_window_start DOUBLE PRECISION := v_now_ts - GREATEST(1, p_window_seconds);
    v_attempts JSONB := '[]'::jsonb;
    v_filtered JSONB := '[]'::jsonb;
    v_count INTEGER := 0;
BEGIN
    -- Garante linha para serializar concorrência com row-level lock (FOR UPDATE)
    INSERT INTO public.auth_rate_limits (rate_key, attempts, updated_at)
    VALUES (p_rate_key, '[]'::jsonb, NOW())
    ON CONFLICT (rate_key) DO NOTHING;

    SELECT attempts INTO v_attempts
    FROM public.auth_rate_limits
    WHERE rate_key = p_rate_key
    FOR UPDATE;

    SELECT COALESCE(jsonb_agg(elem), '[]'::jsonb), COUNT(*)::INTEGER
    INTO v_filtered, v_count
    FROM jsonb_array_elements(COALESCE(v_attempts, '[]'::jsonb)) AS elem
    WHERE jsonb_typeof(elem) = 'number'
      AND (elem::text)::double precision >= v_window_start;

    IF v_count >= p_max_attempts THEN
        RETURN QUERY SELECT FALSE, v_count;
        RETURN;
    END IF;

    v_filtered := v_filtered || to_jsonb(v_now_ts);
    UPDATE public.auth_rate_limits
    SET attempts = v_filtered,
        updated_at = NOW()
    WHERE rate_key = p_rate_key;

    RETURN QUERY SELECT TRUE, (v_count + 1);
END;
$$;

REVOKE ALL ON FUNCTION public.check_and_increment_rate_limit(TEXT, INTEGER, INTEGER) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.check_and_increment_rate_limit(TEXT, INTEGER, INTEGER) TO service_role;

-- 2. Quota mensal atómica de chaves Connect API (V-SEC-18)
CREATE OR REPLACE FUNCTION public.record_connect_api_key_usage_atomic(
    p_key_hash TEXT,
    p_period_ym VARCHAR(7)
)
RETURNS TABLE (
    id UUID,
    owner_id UUID,
    scopes JSONB,
    monthly_quota INTEGER,
    usage_count INTEGER,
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
            usage_count = 1,
            last_used_at = NOW()
        WHERE connect_api_keys.id = v_row.id
        RETURNING * INTO v_row;
        RETURN QUERY SELECT v_row.id, v_row.owner_id, to_jsonb(v_row.scopes), v_row.monthly_quota, v_row.usage_count, FALSE;
        RETURN;
    END IF;

    IF COALESCE(v_row.usage_count, 0) >= COALESCE(v_row.monthly_quota, 100) THEN
        RETURN QUERY SELECT v_row.id, v_row.owner_id, to_jsonb(v_row.scopes), v_row.monthly_quota, v_row.usage_count, TRUE;
        RETURN;
    END IF;

    UPDATE public.connect_api_keys
    SET usage_count = COALESCE(usage_count, 0) + 1,
        last_used_at = NOW()
    WHERE connect_api_keys.id = v_row.id
    RETURNING * INTO v_row;

    RETURN QUERY SELECT v_row.id, v_row.owner_id, to_jsonb(v_row.scopes), v_row.monthly_quota, v_row.usage_count, FALSE;
END;
$$;

REVOKE ALL ON FUNCTION public.record_connect_api_key_usage_atomic(TEXT, VARCHAR) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.record_connect_api_key_usage_atomic(TEXT, VARCHAR) TO service_role;

-- 3. Incremento atómico de tentativas de OTP de registo (V-SEC-12)
CREATE OR REPLACE FUNCTION public.increment_signup_otp_attempts_atomic(
    p_email TEXT
)
RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_attempts INTEGER;
BEGIN
    UPDATE public.signup_otp_codes
    SET attempts = COALESCE(attempts, 0) + 1
    WHERE email = LOWER(TRIM(p_email))
      AND used_at IS NULL
    RETURNING attempts INTO v_attempts;

    RETURN COALESCE(v_attempts, 0);
END;
$$;

REVOKE ALL ON FUNCTION public.increment_signup_otp_attempts_atomic(TEXT) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.increment_signup_otp_attempts_atomic(TEXT) TO service_role;
