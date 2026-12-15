-- Migration 065: Parcerias Institucionais (OEA, OCPCA, OEAng, Universidades, Bancos, DFIs),
-- Repositório de Anexos de Contacto (Ofícios, Minutas, Protocolos, Logótipos) & Feed Público.

CREATE TABLE IF NOT EXISTS public.institutional_partnerships (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_name        VARCHAR(220) NOT NULL,
    acronym                 VARCHAR(40),
    partner_type            VARCHAR(40) NOT NULL DEFAULT 'professional_order'
                            CHECK (partner_type IN (
                                'professional_order',
                                'university',
                                'bank',
                                'dfi',
                                'government',
                                'association',
                                'enterprise',
                                'media',
                                'other'
                            )),
    program_focus           VARCHAR(160),
    country                 VARCHAR(10) NOT NULL DEFAULT 'AO',
    contact_name            VARCHAR(200),
    contact_email           VARCHAR(200) NOT NULL,
    contact_phone           VARCHAR(40),
    website_url             VARCHAR(300),
    logo_data_uri           TEXT,
    tagline                 VARCHAR(240),
    status                  VARCHAR(32) NOT NULL DEFAULT 'prospect'
                            CHECK (status IN (
                                'prospect',
                                'contacted',
                                'proposal_sent',
                                'negotiation',
                                'pilot_90d',
                                'active_partner',
                                'suspended'
                            )),
    show_in_public_feed     BOOLEAN NOT NULL DEFAULT FALSE,
    protocol_years          INTEGER NOT NULL DEFAULT 3,
    protocol_signed_at      DATE,
    protocol_expires_at     DATE,
    source                  VARCHAR(32) NOT NULL DEFAULT 'summit_portal'
                            CHECK (source IN ('summit_portal', 'admin_marketing', 'direct_outreach')),
    notes                   TEXT,
    created_by              UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_inst_partnerships_feed
    ON public.institutional_partnerships (show_in_public_feed, status, partner_type, country);

CREATE TABLE IF NOT EXISTS public.partnership_attachments (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    partnership_id          UUID REFERENCES public.institutional_partnerships(id) ON DELETE CASCADE,
    marketing_contact_id    UUID REFERENCES public.marketing_contacts(id) ON DELETE CASCADE,
    document_type           VARCHAR(40) NOT NULL DEFAULT 'outreach_letter'
                            CHECK (document_type IN (
                                'outreach_letter',
                                'signed_protocol',
                                'proposal',
                                'logo_brand',
                                'minutes',
                                'other'
                            )),
    title                   VARCHAR(200) NOT NULL,
    file_name               VARCHAR(220) NOT NULL,
    mime_type               VARCHAR(120) NOT NULL,
    file_size_bytes         INTEGER NOT NULL DEFAULT 0,
    file_data_b64           TEXT NOT NULL,
    uploaded_by_label       VARCHAR(160),
    notes                   TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_attachment_parent CHECK (
        partnership_id IS NOT NULL OR marketing_contact_id IS NOT NULL
    )
);

CREATE INDEX IF NOT EXISTS idx_partnership_attachments_parent
    ON public.partnership_attachments (partnership_id, marketing_contact_id, created_at DESC);

DROP TRIGGER IF EXISTS trg_inst_partnerships_updated_at ON public.institutional_partnerships;
CREATE TRIGGER trg_inst_partnerships_updated_at
    BEFORE UPDATE ON public.institutional_partnerships
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

ALTER TABLE public.institutional_partnerships ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.partnership_attachments ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.institutional_partnerships FROM anon, authenticated;
REVOKE ALL ON TABLE public.partnership_attachments FROM anon, authenticated;

CREATE POLICY "service_role_institutional_partnerships" ON public.institutional_partnerships
    FOR ALL TO service_role USING (true) WITH CHECK (true);

CREATE POLICY "service_role_partnership_attachments" ON public.partnership_attachments
    FOR ALL TO service_role USING (true) WITH CHECK (true);
