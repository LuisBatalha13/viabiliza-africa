-- Migration 053: ViabilizA+ Validation Lab (Auditoria Independente, Reprodutibilidade & Certificação)

CREATE TABLE IF NOT EXISTS public.validation_runs (
    validation_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id             UUID NOT NULL,
    company_name         VARCHAR(200) NOT NULL,
    source_type          VARCHAR(40) NOT NULL DEFAULT 'manual',
    source_id            UUID NULL,
    validation_date      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    model_types          JSONB NOT NULL DEFAULT '["DCF","MULTIPLES","FORECAST","IPO","ESG"]'::jsonb,
    reference_engine     VARCHAR(50) NOT NULL DEFAULT 'clean_room_python',
    input_snapshot       JSONB NOT NULL DEFAULT '{}'::jsonb,
    viabiliza_result     JSONB NOT NULL DEFAULT '{}'::jsonb,
    reference_result     JSONB NOT NULL DEFAULT '{}'::jsonb,
    external_result      JSONB NULL,
    overall_accuracy     NUMERIC(6,2) NOT NULL DEFAULT 0,
    certification_status VARCHAR(30) NOT NULL DEFAULT 'PASSED',
    grade_label          VARCHAR(40) NOT NULL DEFAULT 'Excelente',
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.validation_details (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    validation_id   UUID NOT NULL REFERENCES public.validation_runs(validation_id) ON DELETE CASCADE,
    model_type      VARCHAR(40) NOT NULL,
    metric_name     VARCHAR(100) NOT NULL,
    viabiliza_value NUMERIC NOT NULL,
    reference_value NUMERIC NOT NULL,
    external_value  NUMERIC NULL,
    variance_pct    NUMERIC(10,4) NOT NULL DEFAULT 0,
    tolerance_pct   NUMERIC(6,2) NOT NULL DEFAULT 5.0,
    accuracy_pct    NUMERIC(6,2) NOT NULL DEFAULT 100.0,
    passed          BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_validation_runs_owner_date
    ON public.validation_runs (owner_id, validation_date DESC);

CREATE INDEX IF NOT EXISTS idx_validation_details_run
    ON public.validation_details (validation_id);

ALTER TABLE public.validation_runs ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.validation_runs FROM anon, authenticated;
DROP POLICY IF EXISTS service_role_validation_runs ON public.validation_runs;
CREATE POLICY service_role_validation_runs ON public.validation_runs
    FOR ALL TO service_role USING (true) WITH CHECK (true);

ALTER TABLE public.validation_details ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.validation_details FROM anon, authenticated;
DROP POLICY IF EXISTS service_role_validation_details ON public.validation_details;
CREATE POLICY service_role_validation_details ON public.validation_details
    FOR ALL TO service_role USING (true) WITH CHECK (true);
