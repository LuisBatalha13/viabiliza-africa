-- Migration 052: Computador de Bordo de Erros & Suporte Proactivo (Telemetria + Diagnóstico + Remediação)

CREATE TABLE IF NOT EXISTS public.system_error_events (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    user_id           UUID NULL,
    user_email        TEXT NULL,
    user_name         TEXT NULL,
    user_role         VARCHAR(30) NULL,
    project_id        UUID NULL,
    module            VARCHAR(50) NOT NULL DEFAULT 'system',
    error_category    VARCHAR(60) NOT NULL DEFAULT 'validation_input',
    severity          VARCHAR(20) NOT NULL DEFAULT 'medium',
    http_status       INTEGER NULL,
    http_method       VARCHAR(12) NULL,
    endpoint          TEXT NULL,
    error_code        VARCHAR(80) NULL,
    error_message     TEXT NOT NULL,
    error_details     JSONB NOT NULL DEFAULT '{}'::jsonb,
    stack_excerpt     TEXT NULL,
    root_cause_pt     TEXT NOT NULL,
    suggested_fix_pt  TEXT NOT NULL,
    client_message_pt TEXT NOT NULL,
    status            VARCHAR(20) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'resolved', 'ignored')),
    resolved_at       TIMESTAMPTZ NULL,
    resolved_by       UUID NULL,
    resolution_note   TEXT NULL
);

CREATE INDEX IF NOT EXISTS idx_system_error_events_status_created
    ON public.system_error_events (status, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_system_error_events_module_created
    ON public.system_error_events (module, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_system_error_events_severity_created
    ON public.system_error_events (severity, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_system_error_events_user_created
    ON public.system_error_events (user_id, created_at DESC);

ALTER TABLE public.system_error_events ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.system_error_events FROM anon, authenticated;
DROP POLICY IF EXISTS service_role_system_error_events ON public.system_error_events;
CREATE POLICY service_role_system_error_events ON public.system_error_events
    FOR ALL TO service_role USING (true) WITH CHECK (true);
