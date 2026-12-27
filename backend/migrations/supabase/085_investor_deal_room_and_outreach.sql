-- ============================================================================
-- Migration 085: Viabiliza+ Investor (Banco de Projectos, KYC, NDA, Funding ->
-- InvestControl 360) & Automação de Ofícios / Outreach Institucional (Gantt)
-- Conformidade RLS estrita: service_role apenas; REVOKE ALL anon/authenticated.
-- ============================================================================

-- 1. Perfis de Investidores (Institucionais & Individuais, Nacionais & Internacionais)
CREATE TABLE IF NOT EXISTS public.investor_profiles (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL UNIQUE REFERENCES public.users(id) ON DELETE CASCADE,
    investor_category   TEXT NOT NULL DEFAULT 'individual_accredited_national'
                        CHECK (investor_category IN (
                            'institutional_bank',
                            'institutional_fund_dfi',
                            'institutional_corporate',
                            'individual_accredited_national',
                            'individual_international_diaspora'
                        )),
    entity_name         TEXT NOT NULL,
    country_code        TEXT NOT NULL DEFAULT 'AO',
    is_international    BOOLEAN NOT NULL DEFAULT false,
    kyc_status          TEXT NOT NULL DEFAULT 'pending'
                        CHECK (kyc_status IN ('pending', 'verified', 'rejected')),
    tax_or_reg_id       TEXT NULL,
    min_ticket_usd      NUMERIC(18, 2) NOT NULL DEFAULT 25000,
    max_ticket_usd      NUMERIC(18, 2) NOT NULL DEFAULT 5000000,
    preferred_sectors   TEXT[] NOT NULL DEFAULT ARRAY['agroindustry', 'manufacturing', 'energy', 'logistics']::text[],
    preferred_instruments TEXT[] NOT NULL DEFAULT ARRAY['debt', 'equity', 'leasing']::text[],
    accredited_declared BOOLEAN NOT NULL DEFAULT false,
    verified_at         TIMESTAMPTZ NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_investor_profiles_category
    ON public.investor_profiles(investor_category, country_code);

ALTER TABLE public.investor_profiles ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS investor_profiles_service_role_all ON public.investor_profiles;
CREATE POLICY investor_profiles_service_role_all
    ON public.investor_profiles FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.investor_profiles FROM anon, authenticated;
GRANT ALL ON TABLE public.investor_profiles TO service_role;

-- 2. Vitrine Curada — Banco de Projectos (Teasers Anonimizados de Estudo VDI GO / CONDITIONAL GO)
CREATE TABLE IF NOT EXISTS public.project_deal_room_listings (
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id                  UUID NOT NULL UNIQUE REFERENCES public.projects(id) ON DELETE CASCADE,
    published_by                UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    anonymized_title            TEXT NOT NULL,
    sector                      TEXT NOT NULL,
    country_code                TEXT NOT NULL DEFAULT 'AO',
    currency                    TEXT NOT NULL DEFAULT 'USD',
    target_funding_amount       NUMERIC(18, 2) NOT NULL CHECK (target_funding_amount > 0),
    min_investor_ticket         NUMERIC(18, 2) NOT NULL DEFAULT 25000,
    instrument_types            TEXT[] NOT NULL DEFAULT ARRAY['debt', 'equity']::text[],
    vdi_decision                TEXT NOT NULL DEFAULT 'GO',
    viri_score                  NUMERIC(5, 2) NULL,
    bankability_score           NUMERIC(5, 2) NULL,
    expected_irr_pct            NUMERIC(8, 2) NULL,
    national_talent_target_pct  NUMERIC(5, 2) NOT NULL DEFAULT 85.0
                                CHECK (national_talent_target_pct >= 0 AND national_talent_target_pct <= 100),
    teaser_summary              TEXT NULL,
    is_published                BOOLEAN NOT NULL DEFAULT true,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_deal_room_listings_published
    ON public.project_deal_room_listings(is_published, country_code, sector);

ALTER TABLE public.project_deal_room_listings ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS deal_room_listings_service_role_all ON public.project_deal_room_listings;
CREATE POLICY deal_room_listings_service_role_all
    ON public.project_deal_room_listings FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.project_deal_room_listings FROM anon, authenticated;
GRANT ALL ON TABLE public.project_deal_room_listings TO service_role;

-- 3. Interesses, NDAs e Compromissos de Financiamento (Desbloqueia InvestControl 360 automaticamente)
CREATE TABLE IF NOT EXISTS public.deal_room_interests (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    listing_id              UUID NOT NULL REFERENCES public.project_deal_room_listings(id) ON DELETE CASCADE,
    project_id              UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    investor_user_id        UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    investor_category       TEXT NOT NULL DEFAULT 'individual_accredited_national',
    instrument_type         TEXT NOT NULL DEFAULT 'equity'
                            CHECK (instrument_type IN ('debt', 'equity', 'mezzanine', 'leasing', 'co_investment')),
    commitment_amount       NUMERIC(18, 2) NOT NULL DEFAULT 0 CHECK (commitment_amount >= 0),
    currency                TEXT NOT NULL DEFAULT 'USD',
    status                  TEXT NOT NULL DEFAULT 'nda_signed'
                            CHECK (status IN ('interested', 'nda_signed', 'due_diligence', 'committed', 'funded', 'withdrawn')),
    nda_accepted_at         TIMESTAMPTZ NULL,
    nda_ip                  TEXT NULL,
    investcontrol_granted   BOOLEAN NOT NULL DEFAULT false,
    investcontrol_granted_at TIMESTAMPTZ NULL,
    notes                   TEXT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (listing_id, investor_user_id)
);

CREATE INDEX IF NOT EXISTS idx_deal_room_interests_investor
    ON public.deal_room_interests(investor_user_id, status);

CREATE INDEX IF NOT EXISTS idx_deal_room_interests_project
    ON public.deal_room_interests(project_id, investcontrol_granted);

ALTER TABLE public.deal_room_interests ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS deal_room_interests_service_role_all ON public.deal_room_interests;
CREATE POLICY deal_room_interests_service_role_all
    ON public.deal_room_interests FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.deal_room_interests FROM anon, authenticated;
GRANT ALL ON TABLE public.deal_room_interests TO service_role;

-- 4. Registo Auditável de Ofícios PDF & Emails Institucionais (Command Center / Gantt)
CREATE TABLE IF NOT EXISTS public.partnership_outreach_logs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    partnership_id      UUID NULL,
    institution_acronym TEXT NOT NULL,
    institution_name    TEXT NOT NULL,
    template_id         TEXT NOT NULL,
    channel             TEXT NOT NULL DEFAULT 'email_with_pdf'
                        CHECK (channel IN ('pdf_oficio', 'email_with_pdf', 'email_only')),
    recipient_email     TEXT NULL,
    subject             TEXT NOT NULL,
    document_ref_code   TEXT NOT NULL,
    status              TEXT NOT NULL DEFAULT 'generated'
                        CHECK (status IN ('generated', 'sent', 'simulated', 'failed')),
    sent_by             UUID NULL REFERENCES public.users(id) ON DELETE SET NULL,
    metadata            JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_partnership_outreach_logs_partner
    ON public.partnership_outreach_logs(partnership_id, created_at DESC);

ALTER TABLE public.partnership_outreach_logs ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS partnership_outreach_logs_service_role_all ON public.partnership_outreach_logs;
CREATE POLICY partnership_outreach_logs_service_role_all
    ON public.partnership_outreach_logs FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.partnership_outreach_logs FROM anon, authenticated;
GRANT ALL ON TABLE public.partnership_outreach_logs TO service_role;
