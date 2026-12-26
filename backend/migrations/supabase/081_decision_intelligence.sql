-- ============================================================================
-- Migration 081: Viabiliza+ Decision Intelligence (VDI)
-- Tabelas de evidências de pressupostos e histórico imutável de pareceres
-- independentes de decisão de investimento (GO / CONDITIONAL_GO / REDESIGN /
-- DEFER / NO_GO + VIRI Experimental v1.0).
-- ============================================================================

CREATE TABLE IF NOT EXISTS public.project_assumption_evidences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    assumption_key TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('VERIFIED', 'PLAUSIBLE', 'UNVERIFIED', 'INCONSISTENT')),
    reported_value TEXT,
    source TEXT NOT NULL DEFAULT '',
    notes TEXT,
    validated_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    validated_by_name TEXT,
    validated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (project_id, assumption_key)
);

CREATE INDEX IF NOT EXISTS idx_vdi_evidences_project
    ON public.project_assumption_evidences (project_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS public.project_decision_opinions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID REFERENCES public.users(id) ON DELETE SET NULL,
    risk_profile TEXT NOT NULL DEFAULT 'dfi_balanced'
        CHECK (risk_profile IN ('bank_conservative', 'dfi_balanced', 'private_equity')),
    decision_code TEXT NOT NULL
        CHECK (decision_code IN ('GO', 'CONDITIONAL_GO', 'REDESIGN', 'DEFER', 'NO_GO')),
    viri_score NUMERIC(5,2) NOT NULL,
    viri_experimental BOOLEAN NOT NULL DEFAULT true,
    confidence_level TEXT NOT NULL CHECK (confidence_level IN ('ALTA', 'MODERADA', 'BAIXA')),
    hard_gates_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    opinion_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    model_version TEXT NOT NULL DEFAULT 'VDI-1.0.0-deterministic',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_vdi_opinions_project_created
    ON public.project_decision_opinions (project_id, created_at DESC);

-- Segurança e Governação: RLS activo e zero acesso directo a anon/authenticated
ALTER TABLE public.project_assumption_evidences ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.project_decision_opinions ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.project_assumption_evidences FROM anon, authenticated;
REVOKE ALL ON TABLE public.project_decision_opinions FROM anon, authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.project_assumption_evidences TO service_role;
GRANT SELECT, INSERT ON TABLE public.project_decision_opinions TO service_role;
