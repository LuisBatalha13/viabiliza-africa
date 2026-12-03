-- Migration 046: Melhorias P0 — Data Room Físico IPO (ipo_dataroom_files) & Câmbio Dinâmico (fx_rates)

CREATE TABLE IF NOT EXISTS public.ipo_dataroom_files (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    mandate_id          UUID NOT NULL REFERENCES public.ipo_mandates(id) ON DELETE CASCADE,
    owner_id            UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    checklist_code      VARCHAR(80),
    folder              VARCHAR(100) NOT NULL DEFAULT '05_Geral',
    filename            VARCHAR(260) NOT NULL,
    content_type        VARCHAR(120) NOT NULL DEFAULT 'application/pdf',
    size_bytes          BIGINT NOT NULL DEFAULT 0,
    sha256_hash         VARCHAR(64) NOT NULL,
    storage_path        TEXT,
    file_base64         TEXT,
    uploaded_by_email   VARCHAR(255),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ipo_dataroom_mandate
    ON public.ipo_dataroom_files (mandate_id, checklist_code, created_at DESC);

ALTER TABLE public.ipo_dataroom_files ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_ipo_dataroom_files" ON public.ipo_dataroom_files;
CREATE POLICY "service_role_ipo_dataroom_files" ON public.ipo_dataroom_files
    FOR ALL USING (true) WITH CHECK (true);

CREATE TABLE IF NOT EXISTS public.fx_rates (
    currency_code       VARCHAR(8) PRIMARY KEY,
    units_per_usd       NUMERIC(20, 6) NOT NULL,
    source              VARCHAR(120) NOT NULL DEFAULT 'reference_catalog',
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.fx_rates ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_fx_rates" ON public.fx_rates;
CREATE POLICY "service_role_fx_rates" ON public.fx_rates
    FOR ALL USING (true) WITH CHECK (true);

INSERT INTO public.fx_rates (currency_code, units_per_usd, source) VALUES
    ('USD', 1.0, 'reference_catalog'),
    ('EUR', 0.92, 'reference_catalog'),
    ('AOA', 915.0, 'reference_catalog'),
    ('ZAR', 18.2, 'reference_catalog'),
    ('NGN', 1580.0, 'reference_catalog'),
    ('KES', 129.0, 'reference_catalog'),
    ('GHS', 15.8, 'reference_catalog'),
    ('MZN', 63.9, 'reference_catalog'),
    ('TZS', 2680.0, 'reference_catalog'),
    ('XOF', 603.5, 'reference_catalog'),
    ('XAF', 603.5, 'reference_catalog'),
    ('EGP', 49.5, 'reference_catalog'),
    ('MAD', 9.9, 'reference_catalog'),
    ('ETB', 120.0, 'reference_catalog'),
    ('BWP', 13.6, 'reference_catalog'),
    ('NAD', 18.2, 'reference_catalog'),
    ('RWF', 1360.0, 'reference_catalog'),
    ('UGX', 3690.0, 'reference_catalog'),
    ('ZMW', 26.8, 'reference_catalog'),
    ('CDF', 2840.0, 'reference_catalog'),
    ('ZWG', 25.6, 'reference_catalog'),
    ('MGA', 4560.0, 'reference_catalog'),
    ('MWK', 1735.0, 'reference_catalog'),
    ('MUR', 46.2, 'reference_catalog'),
    ('SZL', 18.2, 'reference_catalog'),
    ('LSL', 18.2, 'reference_catalog'),
    ('SCR', 13.7, 'reference_catalog'),
    ('KMF', 452.5, 'reference_catalog'),
    ('CVE', 101.4, 'reference_catalog')
ON CONFLICT (currency_code) DO NOTHING;
