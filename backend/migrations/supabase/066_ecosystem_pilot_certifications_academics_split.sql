-- Migration 066: Plano Piloto de 90 Dias, Certificações Profissionais (EAC / CCI / OEAng / Academia),
-- Turmas Académicas Universitárias & Ledger Estrito de Receita Partilhada (EXCLUSIVO Formação & Certificação).

CREATE TABLE IF NOT EXISTS public.partnership_pilot_milestones (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    partnership_id      UUID NOT NULL REFERENCES public.institutional_partnerships(id) ON DELETE CASCADE,
    month_phase         VARCHAR(32) NOT NULL
                        CHECK (month_phase IN ('month_1_formalization', 'month_2_training', 'month_3_real_projects')),
    title               VARCHAR(220) NOT NULL,
    metric_key          VARCHAR(64),
    target_value        NUMERIC(12, 2) NOT NULL DEFAULT 1,
    actual_value        NUMERIC(12, 2) NOT NULL DEFAULT 0,
    status              VARCHAR(24) NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending', 'in_progress', 'completed')),
    due_date            DATE,
    completed_at        TIMESTAMPTZ,
    notes               TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_pilot_milestones_partnership
    ON public.partnership_pilot_milestones (partnership_id, month_phase, status);

CREATE TABLE IF NOT EXISTS public.professional_certifications (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    certificate_code    VARCHAR(40) NOT NULL UNIQUE,
    partnership_id      UUID REFERENCES public.institutional_partnerships(id) ON DELETE SET NULL,
    program_code        VARCHAR(32) NOT NULL
                        CHECK (program_code IN ('eac_oea', 'cci_ocpca', 'eng_oeang', 'academia_cert')),
    holder_name         VARCHAR(200) NOT NULL,
    holder_email        VARCHAR(200) NOT NULL,
    order_license       VARCHAR(120),
    country             VARCHAR(10) NOT NULL DEFAULT 'AO',
    linked_project_id   UUID REFERENCES public.projects(id) ON DELETE SET NULL,
    final_score         NUMERIC(5, 2) NOT NULL DEFAULT 0,
    status              VARCHAR(24) NOT NULL DEFAULT 'issued'
                        CHECK (status IN ('pending', 'issued', 'revoked')),
    verification_hash   VARCHAR(64) NOT NULL UNIQUE,
    issued_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at          DATE,
    notes               TEXT,
    created_by          UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_prof_certifications_program
    ON public.professional_certifications (program_code, status, country);

CREATE TABLE IF NOT EXISTS public.academic_cohorts (
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    partnership_id              UUID REFERENCES public.institutional_partnerships(id) ON DELETE SET NULL,
    university_name             VARCHAR(220) NOT NULL,
    cohort_code                 VARCHAR(40) NOT NULL,
    course_name                 VARCHAR(200) NOT NULL,
    lecturer_name               VARCHAR(200) NOT NULL,
    lecturer_email              VARCHAR(200) NOT NULL,
    country                     VARCHAR(10) NOT NULL DEFAULT 'AO',
    student_seats_total         INTEGER NOT NULL DEFAULT 30,
    student_seats_used          INTEGER NOT NULL DEFAULT 0,
    research_outputs_count      INTEGER NOT NULL DEFAULT 0,
    internships_placed_count    INTEGER NOT NULL DEFAULT 0,
    status                      VARCHAR(24) NOT NULL DEFAULT 'active'
                                CHECK (status IN ('active', 'completed', 'archived')),
    notes                       TEXT,
    created_by                  UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_academic_cohorts_status
    ON public.academic_cohorts (status, country, partnership_id);

-- Regra de Negócio Estrita: Receita partilhada aplica-se EXCLUSIVAMENTE a Formação (60/30/10)
-- e Certificação Conjunta (50/40/10). Outras receitas da plataforma não entram neste ledger.
CREATE TABLE IF NOT EXISTS public.joint_training_revenue_ledger (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    partnership_id          UUID REFERENCES public.institutional_partnerships(id) ON DELETE SET NULL,
    revenue_stream          VARCHAR(24) NOT NULL
                            CHECK (revenue_stream IN ('training', 'certification')),
    description             VARCHAR(240) NOT NULL,
    currency                VARCHAR(10) NOT NULL DEFAULT 'AOA',
    gross_amount            NUMERIC(18, 2) NOT NULL CHECK (gross_amount > 0),
    viabiliza_share_pct     NUMERIC(5, 2) NOT NULL,
    viabiliza_amount        NUMERIC(18, 2) NOT NULL,
    partner_share_pct       NUMERIC(5, 2) NOT NULL,
    partner_amount          NUMERIC(18, 2) NOT NULL,
    fund_share_pct          NUMERIC(5, 2) NOT NULL DEFAULT 10.00,
    fund_amount             NUMERIC(18, 2) NOT NULL,
    fund_allocation_note    VARCHAR(240),
    recorded_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by              UUID REFERENCES public.users(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_joint_rev_ledger_stream
    ON public.joint_training_revenue_ledger (revenue_stream, partnership_id, recorded_at DESC);

DROP TRIGGER IF EXISTS trg_pilot_milestones_updated_at ON public.partnership_pilot_milestones;
CREATE TRIGGER trg_pilot_milestones_updated_at
    BEFORE UPDATE ON public.partnership_pilot_milestones
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_prof_certifications_updated_at ON public.professional_certifications;
CREATE TRIGGER trg_prof_certifications_updated_at
    BEFORE UPDATE ON public.professional_certifications
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_academic_cohorts_updated_at ON public.academic_cohorts;
CREATE TRIGGER trg_academic_cohorts_updated_at
    BEFORE UPDATE ON public.academic_cohorts
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.partnership_pilot_milestones ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.professional_certifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.academic_cohorts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.joint_training_revenue_ledger ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.partnership_pilot_milestones FROM anon, authenticated;
REVOKE ALL ON TABLE public.professional_certifications FROM anon, authenticated;
REVOKE ALL ON TABLE public.academic_cohorts FROM anon, authenticated;
REVOKE ALL ON TABLE public.joint_training_revenue_ledger FROM anon, authenticated;

CREATE POLICY "service_role_pilot_milestones" ON public.partnership_pilot_milestones
    FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE POLICY "service_role_prof_certifications" ON public.professional_certifications
    FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE POLICY "service_role_academic_cohorts" ON public.academic_cohorts
    FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE POLICY "service_role_joint_training_revenue_ledger" ON public.joint_training_revenue_ledger
    FOR ALL TO service_role USING (true) WITH CHECK (true);
