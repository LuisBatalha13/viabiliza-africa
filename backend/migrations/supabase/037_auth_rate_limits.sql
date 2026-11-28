-- Rate limiting persistente para endpoints de autenticação (compatível com serverless / Vercel)
CREATE TABLE IF NOT EXISTS public.auth_rate_limits (
    rate_key    TEXT PRIMARY KEY,
    attempts    JSONB NOT NULL DEFAULT '[]'::jsonb,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_auth_rate_limits_updated_at
    ON public.auth_rate_limits (updated_at);

ALTER TABLE public.auth_rate_limits ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.auth_rate_limits FROM anon, authenticated;
GRANT ALL ON public.auth_rate_limits TO postgres, service_role;
