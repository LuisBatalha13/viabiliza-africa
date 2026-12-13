-- Migration 064: Viabiliza+Africa Summit 2028 — Portal Independente, Equipas com Senhas & RBAC,
-- Inscrições de Delegados, Submissão e Scoring (7 Critérios = 100%, Cat A/B/C), Data Rooms & Patrocínios.

CREATE TABLE IF NOT EXISTS public.summit_team_members (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email               VARCHAR(200) NOT NULL UNIQUE,
    full_name           VARCHAR(200) NOT NULL,
    password_hash       VARCHAR(255) NOT NULL,
    summit_role         VARCHAR(40) NOT NULL
                        CHECK (summit_role IN (
                            'executive_director',
                            'partnerships_sponsors',
                            'investment_committee',
                            'delegate_operations',
                            'academic_observatory'
                        )),
    permissions         JSONB NOT NULL DEFAULT '[]'::jsonb,
    department          VARCHAR(120),
    assigned_tracks     JSONB NOT NULL DEFAULT '["all"]'::jsonb,
    country             VARCHAR(10) NOT NULL DEFAULT 'AO',
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at       TIMESTAMPTZ,
    created_by          UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_summit_team_role_active
    ON public.summit_team_members (summit_role, is_active);

CREATE TABLE IF NOT EXISTS public.summit_registrations (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    badge_code              VARCHAR(24) NOT NULL UNIQUE,
    full_name               VARCHAR(200) NOT NULL,
    email                   VARCHAR(200) NOT NULL,
    organization            VARCHAR(200),
    role_title              VARCHAR(160),
    country                 VARCHAR(10) NOT NULL DEFAULT 'AO',
    phone                   VARCHAR(40),
    stakeholder_category    VARCHAR(40) NOT NULL DEFAULT 'enterprise'
                            CHECK (stakeholder_category IN (
                                'government', 'university', 'investor',
                                'bank', 'dfi', 'enterprise', 'media', 'other'
                            )),
    pass_type               VARCHAR(32) NOT NULL DEFAULT 'delegate_paid'
                            CHECK (pass_type IN (
                                'delegate_paid', 'institutional_complimentary',
                                'speaker_vip', 'sponsor_rep', 'exhibitor'
                            )),
    summit_track            VARCHAR(20) NOT NULL DEFAULT 'track_1'
                            CHECK (summit_track IN ('track_1', 'track_2', 'track_3', 'track_4', 'all')),
    preferred_language      VARCHAR(8) NOT NULL DEFAULT 'pt'
                            CHECK (preferred_language IN ('pt', 'en', 'fr')),
    fee_usd                 NUMERIC(10, 2) NOT NULL DEFAULT 150.00,
    fee_waived              BOOLEAN NOT NULL DEFAULT FALSE,
    payment_status          VARCHAR(24) NOT NULL DEFAULT 'pending'
                            CHECK (payment_status IN ('pending', 'paid', 'waived', 'cancelled')),
    registration_status     VARCHAR(24) NOT NULL DEFAULT 'pending'
                            CHECK (registration_status IN ('pending', 'approved', 'checked_in', 'rejected')),
    assigned_manager_id     UUID REFERENCES public.summit_team_members(id) ON DELETE SET NULL,
    notes                   TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_summit_reg_status_country
    ON public.summit_registrations (registration_status, country, stakeholder_category);

CREATE TABLE IF NOT EXISTS public.summit_project_submissions (
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    submission_code             VARCHAR(24) NOT NULL UNIQUE,
    project_title               VARCHAR(220) NOT NULL,
    promoter_name               VARCHAR(200) NOT NULL,
    promoter_email              VARCHAR(200) NOT NULL,
    organization                VARCHAR(200),
    country                     VARCHAR(10) NOT NULL DEFAULT 'AO',
    sector                      VARCHAR(64) NOT NULL DEFAULT 'manufacturing',
    summit_track                VARCHAR(20) NOT NULL DEFAULT 'track_1'
                                CHECK (summit_track IN ('track_1', 'track_2', 'track_3', 'track_4')),
    linked_viabiliza_project_id UUID REFERENCES public.projects(id) ON DELETE SET NULL,
    capex_usd                   NUMERIC(18, 2) NOT NULL DEFAULT 0,
    funding_sought_usd          NUMERIC(18, 2) NOT NULL DEFAULT 0,
    jobs_estimated              INTEGER NOT NULL DEFAULT 0,
    pipeline_phase              VARCHAR(40) NOT NULL DEFAULT '1_identification'
                                CHECK (pipeline_phase IN (
                                    '1_identification', '2_screening', '3_technical_eval',
                                    '4_financial_structuring', '5_investor_prep',
                                    '6_investor_pitch', '7_monitoring'
                                )),
    score_financial_25          NUMERIC(5, 2) NOT NULL DEFAULT 0,
    score_technical_15          NUMERIC(5, 2) NOT NULL DEFAULT 0,
    score_market_15             NUMERIC(5, 2) NOT NULL DEFAULT 0,
    score_employment_15         NUMERIC(5, 2) NOT NULL DEFAULT 0,
    score_regional_10           NUMERIC(5, 2) NOT NULL DEFAULT 0,
    score_esg_10                NUMERIC(5, 2) NOT NULL DEFAULT 0,
    score_governance_10         NUMERIC(5, 2) NOT NULL DEFAULT 0,
    weighted_score              NUMERIC(6, 2) NOT NULL DEFAULT 0,
    maturity_category           VARCHAR(4) NOT NULL DEFAULT 'C'
                                CHECK (maturity_category IN ('A', 'B', 'C')),
    dataroom_url                VARCHAR(500),
    pitch_slot                  VARCHAR(100),
    mou_committed_usd           NUMERIC(18, 2) NOT NULL DEFAULT 0,
    fee_waived                  BOOLEAN NOT NULL DEFAULT TRUE,
    committee_notes             TEXT,
    evaluated_by                UUID REFERENCES public.summit_team_members(id) ON DELETE SET NULL,
    evaluated_at                TIMESTAMPTZ,
    summary_description         TEXT,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_summit_projects_cat_phase
    ON public.summit_project_submissions (maturity_category, pipeline_phase, summit_track);

CREATE TABLE IF NOT EXISTS public.summit_sponsors_partners (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_name       VARCHAR(200) NOT NULL,
    contact_name            VARCHAR(200),
    contact_email           VARCHAR(200) NOT NULL,
    country                 VARCHAR(10) NOT NULL DEFAULT 'AO',
    tier                    VARCHAR(40) NOT NULL DEFAULT 'silver'
                            CHECK (tier IN (
                                'platinum', 'gold', 'silver', 'exhibitor_stand',
                                'institutional_partner', 'knowledge_partner',
                                'technology_partner', 'media_partner'
                            )),
    pledged_usd             NUMERIC(14, 2) NOT NULL DEFAULT 0,
    paid_usd                NUMERIC(14, 2) NOT NULL DEFAULT 0,
    stand_code              VARCHAR(32),
    status                  VARCHAR(24) NOT NULL DEFAULT 'prospect'
                            CHECK (status IN ('prospect', 'negotiation', 'confirmed', 'paid', 'cancelled')),
    assigned_manager_id     UUID REFERENCES public.summit_team_members(id) ON DELETE SET NULL,
    notes                   TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_summit_sponsors_tier_status
    ON public.summit_sponsors_partners (tier, status);

DROP TRIGGER IF EXISTS trg_summit_team_updated_at ON public.summit_team_members;
CREATE TRIGGER trg_summit_team_updated_at
    BEFORE UPDATE ON public.summit_team_members
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_summit_reg_updated_at ON public.summit_registrations;
CREATE TRIGGER trg_summit_reg_updated_at
    BEFORE UPDATE ON public.summit_registrations
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_summit_projects_updated_at ON public.summit_project_submissions;
CREATE TRIGGER trg_summit_projects_updated_at
    BEFORE UPDATE ON public.summit_project_submissions
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_summit_sponsors_updated_at ON public.summit_sponsors_partners;
CREATE TRIGGER trg_summit_sponsors_updated_at
    BEFORE UPDATE ON public.summit_sponsors_partners
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.summit_team_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.summit_registrations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.summit_project_submissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.summit_sponsors_partners ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.summit_team_members FROM anon, authenticated;
REVOKE ALL ON TABLE public.summit_registrations FROM anon, authenticated;
REVOKE ALL ON TABLE public.summit_project_submissions FROM anon, authenticated;
REVOKE ALL ON TABLE public.summit_sponsors_partners FROM anon, authenticated;

CREATE POLICY "service_role_summit_team_members" ON public.summit_team_members
    FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "service_role_summit_registrations" ON public.summit_registrations
    FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "service_role_summit_project_submissions" ON public.summit_project_submissions
    FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "service_role_summit_sponsors_partners" ON public.summit_sponsors_partners
    FOR ALL TO service_role USING (true) WITH CHECK (true);
