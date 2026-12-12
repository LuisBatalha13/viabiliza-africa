-- Migration 057: ViabilizA+ InvestControl 360 (PIPM / Viabiliza+ Execute)
-- Pós-Aprovação do Estudo: Snapshot de Linha de Base, EVM (PV/EV/AC/CPI/SPI),
-- Controlo Analítico CAPEX/OPEX/PRD, Change Orders & Covenants de Desembolso.

CREATE TABLE IF NOT EXISTS public.project_execution_baseline (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id              UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    version                 INTEGER NOT NULL DEFAULT 1,
    is_active               BOOLEAN NOT NULL DEFAULT TRUE,
    approval_source         VARCHAR(32) NOT NULL DEFAULT 'project_approval'
                            CHECK (approval_source IN ('project_approval', 'financier_approval', 'manual_freeze')),
    approved_by             UUID REFERENCES public.users(id) ON DELETE SET NULL,
    approved_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    currency                VARCHAR(10) NOT NULL DEFAULT 'AOA',
    baseline_capex_total    NUMERIC(18, 2) NOT NULL DEFAULT 0,
    baseline_opex_annual    NUMERIC(18, 2) NOT NULL DEFAULT 0,
    baseline_revenue_y1     NUMERIC(18, 2) NOT NULL DEFAULT 0,
    target_npv              NUMERIC(18, 2) NOT NULL DEFAULT 0,
    target_irr_pct          NUMERIC(10, 4) NOT NULL DEFAULT 0,
    target_payback_years    NUMERIC(8, 2) NOT NULL DEFAULT 0,
    target_dscr             NUMERIC(8, 3) NOT NULL DEFAULT 0,
    capex_items_json        JSONB NOT NULL DEFAULT '[]'::jsonb,
    opex_items_json         JSONB NOT NULL DEFAULT '[]'::jsonb,
    revenue_items_json      JSONB NOT NULL DEFAULT '[]'::jsonb,
    wbs_tasks_json          JSONB NOT NULL DEFAULT '[]'::jsonb,
    cashflow_forecast_json  JSONB NOT NULL DEFAULT '{}'::jsonb,
    baseline_hash           VARCHAR(64) NOT NULL,
    notes                   TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_exec_baseline_project_active
    ON public.project_execution_baseline (project_id, is_active, version DESC);

CREATE TABLE IF NOT EXISTS public.execution_progress_log (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id          UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    baseline_id         UUID NOT NULL REFERENCES public.project_execution_baseline(id) ON DELETE CASCADE,
    task_id             UUID REFERENCES public.kanban_tasks(id) ON DELETE SET NULL,
    wbs_code            VARCHAR(32) NOT NULL,
    cost_code           VARCHAR(32),
    cost_group          VARCHAR(16) NOT NULL DEFAULT 'CAPEX'
                        CHECK (cost_group IN ('CAPEX', 'OPEX', 'REVENUE', 'SCHEDULE')),
    period_label        VARCHAR(16) NOT NULL,
    physical_pct        NUMERIC(6, 2) NOT NULL DEFAULT 0,
    planned_value       NUMERIC(18, 2) NOT NULL DEFAULT 0,
    earned_value        NUMERIC(18, 2) NOT NULL DEFAULT 0,
    committed_amount    NUMERIC(18, 2) NOT NULL DEFAULT 0,
    actual_cost         NUMERIC(18, 2) NOT NULL DEFAULT 0,
    revenue_actual      NUMERIC(18, 2) NOT NULL DEFAULT 0,
    evidence_ref        TEXT,
    notes               TEXT,
    logged_by           UUID REFERENCES public.users(id) ON DELETE SET NULL,
    logged_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_exec_progress_project_period
    ON public.execution_progress_log (project_id, period_label, logged_at DESC);

CREATE TABLE IF NOT EXISTS public.execution_change_request (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id              UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    baseline_id             UUID NOT NULL REFERENCES public.project_execution_baseline(id) ON DELETE CASCADE,
    request_type            VARCHAR(32) NOT NULL
                            CHECK (request_type IN ('capex_adjustment', 'opex_adjustment', 'schedule_extension', 'scope_change')),
    title                   VARCHAR(180) NOT NULL,
    justification           TEXT,
    wbs_code                VARCHAR(32),
    cost_code               VARCHAR(32),
    delta_capex             NUMERIC(18, 2) NOT NULL DEFAULT 0,
    delta_opex_annual       NUMERIC(18, 2) NOT NULL DEFAULT 0,
    delta_days              INTEGER NOT NULL DEFAULT 0,
    simulated_npv           NUMERIC(18, 2),
    simulated_irr_pct       NUMERIC(10, 4),
    simulated_dscr          NUMERIC(8, 3),
    status                  VARCHAR(24) NOT NULL DEFAULT 'pending'
                            CHECK (status IN ('pending', 'approved', 'rejected')),
    requested_by            UUID REFERENCES public.users(id) ON DELETE SET NULL,
    decided_by              UUID REFERENCES public.users(id) ON DELETE SET NULL,
    decided_at              TIMESTAMPTZ,
    decision_notes          TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_exec_change_req_project
    ON public.execution_change_request (project_id, status, created_at DESC);

CREATE TABLE IF NOT EXISTS public.execution_covenant_rule (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id              UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    code                    VARCHAR(40) NOT NULL,
    title                   VARCHAR(140) NOT NULL,
    metric_key              VARCHAR(40) NOT NULL,
    operator                VARCHAR(8) NOT NULL DEFAULT 'gte' CHECK (operator IN ('gte', 'lte')),
    threshold_value         NUMERIC(14, 4) NOT NULL,
    blocks_disbursement     BOOLEAN NOT NULL DEFAULT TRUE,
    status                  VARCHAR(20) NOT NULL DEFAULT 'compliant'
                            CHECK (status IN ('compliant', 'warning', 'breached')),
    last_evaluated_value    NUMERIC(14, 4),
    last_evaluated_at       TIMESTAMPTZ,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (project_id, code)
);

CREATE INDEX IF NOT EXISTS idx_exec_covenant_project
    ON public.execution_covenant_rule (project_id, status);

DROP TRIGGER IF EXISTS trg_exec_baseline_updated_at ON public.project_execution_baseline;
CREATE TRIGGER trg_exec_baseline_updated_at
    BEFORE UPDATE ON public.project_execution_baseline
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_exec_progress_updated_at ON public.execution_progress_log;
CREATE TRIGGER trg_exec_progress_updated_at
    BEFORE UPDATE ON public.execution_progress_log
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_exec_change_req_updated_at ON public.execution_change_request;
CREATE TRIGGER trg_exec_change_req_updated_at
    BEFORE UPDATE ON public.execution_change_request
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_exec_covenant_updated_at ON public.execution_covenant_rule;
CREATE TRIGGER trg_exec_covenant_updated_at
    BEFORE UPDATE ON public.execution_covenant_rule
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.project_execution_baseline ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.execution_progress_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.execution_change_request ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.execution_covenant_rule ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.project_execution_baseline FROM anon, authenticated;
REVOKE ALL ON TABLE public.execution_progress_log FROM anon, authenticated;
REVOKE ALL ON TABLE public.execution_change_request FROM anon, authenticated;
REVOKE ALL ON TABLE public.execution_covenant_rule FROM anon, authenticated;

CREATE POLICY "service_role_project_execution_baseline" ON public.project_execution_baseline
    FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "service_role_execution_progress_log" ON public.execution_progress_log
    FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "service_role_execution_change_request" ON public.execution_change_request
    FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "service_role_execution_covenant_rule" ON public.execution_covenant_rule
    FOR ALL TO service_role USING (true) WITH CHECK (true);
