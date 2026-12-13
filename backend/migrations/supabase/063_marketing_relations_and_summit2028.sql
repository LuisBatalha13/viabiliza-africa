-- Migration 063: ViabilizA+ África — Marketing e Relações (CRM, Campanhas de E-mail,
-- Métricas de Desempenho & Registo de Interessados Viabiliza+Africa Summit 2028).

CREATE TABLE IF NOT EXISTS public.marketing_contacts (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email               VARCHAR(200) NOT NULL,
    full_name           VARCHAR(200) NOT NULL,
    organization        VARCHAR(200),
    role_title          VARCHAR(160),
    country             VARCHAR(10) NOT NULL DEFAULT 'AO',
    phone               VARCHAR(40),
    category            VARCHAR(40) NOT NULL DEFAULT 'enterprise'
                        CHECK (category IN (
                            'government', 'university', 'investor', 'bank',
                            'dfi', 'enterprise', 'promoter', 'media', 'other'
                        )),
    summit_track        VARCHAR(20)
                        CHECK (summit_track IS NULL OR summit_track IN (
                            'track_1', 'track_2', 'track_3', 'track_4', 'all'
                        )),
    summit_interest     BOOLEAN NOT NULL DEFAULT FALSE,
    preferred_language  VARCHAR(8) NOT NULL DEFAULT 'pt'
                        CHECK (preferred_language IN ('pt', 'en', 'fr')),
    source              VARCHAR(40) NOT NULL DEFAULT 'admin_manual',
    status              VARCHAR(24) NOT NULL DEFAULT 'active'
                        CHECK (status IN ('active', 'unsubscribed', 'bounced')),
    tags                JSONB NOT NULL DEFAULT '[]'::jsonb,
    notes               TEXT,
    last_contacted_at   TIMESTAMPTZ,
    created_by          UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (email)
);

CREATE INDEX IF NOT EXISTS idx_marketing_contacts_category_country
    ON public.marketing_contacts (category, country, status);

CREATE INDEX IF NOT EXISTS idx_marketing_contacts_summit
    ON public.marketing_contacts (summit_interest, summit_track)
    WHERE summit_interest = TRUE;

CREATE TABLE IF NOT EXISTS public.marketing_campaigns (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title               VARCHAR(200) NOT NULL,
    subject             VARCHAR(220) NOT NULL,
    language            VARCHAR(8) NOT NULL DEFAULT 'pt'
                        CHECK (language IN ('pt', 'en', 'fr')),
    segment_category    VARCHAR(40) NOT NULL DEFAULT 'all',
    segment_country     VARCHAR(16) NOT NULL DEFAULT 'all',
    summit_only         BOOLEAN NOT NULL DEFAULT FALSE,
    body_markdown       TEXT NOT NULL,
    cta_label           VARCHAR(120),
    cta_url             VARCHAR(500),
    recipients_total    INTEGER NOT NULL DEFAULT 0,
    sent_count          INTEGER NOT NULL DEFAULT 0,
    failed_count        INTEGER NOT NULL DEFAULT 0,
    status              VARCHAR(24) NOT NULL DEFAULT 'draft'
                        CHECK (status IN ('draft', 'sending', 'sent', 'partial', 'failed')),
    sent_by             UUID REFERENCES public.users(id) ON DELETE SET NULL,
    sent_at             TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_marketing_campaigns_created
    ON public.marketing_campaigns (created_at DESC);

CREATE TABLE IF NOT EXISTS public.marketing_email_logs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_id         UUID REFERENCES public.marketing_campaigns(id) ON DELETE CASCADE,
    contact_id          UUID REFERENCES public.marketing_contacts(id) ON DELETE SET NULL,
    to_email            VARCHAR(200) NOT NULL,
    subject             VARCHAR(220) NOT NULL,
    status              VARCHAR(24) NOT NULL DEFAULT 'sent'
                        CHECK (status IN ('sent', 'failed', 'simulated')),
    error_message       TEXT,
    sent_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_marketing_email_logs_campaign
    ON public.marketing_email_logs (campaign_id, sent_at DESC);

DROP TRIGGER IF EXISTS trg_marketing_contacts_updated_at ON public.marketing_contacts;
CREATE TRIGGER trg_marketing_contacts_updated_at
    BEFORE UPDATE ON public.marketing_contacts
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_marketing_campaigns_updated_at ON public.marketing_campaigns;
CREATE TRIGGER trg_marketing_campaigns_updated_at
    BEFORE UPDATE ON public.marketing_campaigns
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.marketing_contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.marketing_campaigns ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.marketing_email_logs ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.marketing_contacts FROM anon, authenticated;
REVOKE ALL ON TABLE public.marketing_campaigns FROM anon, authenticated;
REVOKE ALL ON TABLE public.marketing_email_logs FROM anon, authenticated;

CREATE POLICY "service_role_marketing_contacts" ON public.marketing_contacts
    FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "service_role_marketing_campaigns" ON public.marketing_campaigns
    FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE POLICY "service_role_marketing_email_logs" ON public.marketing_email_logs
    FOR ALL TO service_role USING (true) WITH CHECK (true);
