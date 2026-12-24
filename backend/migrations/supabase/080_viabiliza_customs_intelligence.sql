-- Migration 080: Viabiliza Customs Intelligence (VCI) — Multi-País Angola, SADC & África
-- Append-only após 079_panafrican_price_observatory.sql. Executar manualmente no Supabase SQL Editor.
-- Regras de governação (VFTA-DQ-001):
--   * Nenhuma taxa aduaneira não validada pode ser marcada como 'active'.
--   * Todas as tabelas fiscais guardam país (ISO-2), união aduaneira, moeda, data de vigência, fonte e versão.
--   * Liga directamente ao SQL 079 (price_observations_raw) com price_type + evidence_level (E0..E4) + hs_code + macro_sector.

-- 1. Evolução retrocompatível do SQL 079 para suportar VCI + escala > 10.000 itens (Primário–Quaternário)
ALTER TABLE public.price_observations_raw
    ADD COLUMN IF NOT EXISTS price_type VARCHAR(32) NOT NULL DEFAULT 'market_observed'
        CHECK (price_type IN (
            'market_observed', 'fob', 'cif', 'customs_value',
            'estimated_landed_cost', 'actual_landed_cost', 'wholesale', 'retail', 'erp_invoice'
        )),
    ADD COLUMN IF NOT EXISTS evidence_level CHAR(2) NOT NULL DEFAULT 'E0'
        CHECK (evidence_level IN ('E0', 'E1', 'E2', 'E3', 'E4')),
    ADD COLUMN IF NOT EXISTS hs_code VARCHAR(16),
    ADD COLUMN IF NOT EXISTS macro_sector VARCHAR(16)
        CHECK (macro_sector IS NULL OR macro_sector IN ('primary', 'secondary', 'tertiary', 'quaternary'));

CREATE INDEX IF NOT EXISTS idx_price_obs_hs_sector
    ON public.price_observations_raw (country, hs_code, macro_sector, price_type);

-- 2. Regras Pautais & Tributárias Versionadas (Multi-País / SACU / SADC / África)
CREATE TABLE IF NOT EXISTS public.hs_tariff_rules (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    country                 CHAR(2) NOT NULL,
    customs_union           VARCHAR(16) NOT NULL DEFAULT 'NONE'
                            CHECK (customs_union IN ('SACU', 'SADC', 'ECOWAS', 'CEMAC', 'EAC', 'COMESA', 'NONE')),
    hs_code                 VARCHAR(16) NOT NULL,
    description_pt          TEXT NOT NULL,
    description_en          TEXT,
    origin_preference_group VARCHAR(32) NOT NULL DEFAULT 'MFN',
    import_duty_pct         NUMERIC(7, 4) NOT NULL DEFAULT 0 CHECK (import_duty_pct >= 0 AND import_duty_pct <= 200),
    iec_excise_pct          NUMERIC(7, 4) NOT NULL DEFAULT 0 CHECK (iec_excise_pct >= 0 AND iec_excise_pct <= 200),
    vat_pct                 NUMERIC(7, 4) NOT NULL DEFAULT 0 CHECK (vat_pct >= 0 AND vat_pct <= 50),
    other_fees_pct          NUMERIC(7, 4) NOT NULL DEFAULT 0 CHECK (other_fees_pct >= 0 AND other_fees_pct <= 50),
    vat_base_components     JSONB NOT NULL DEFAULT '["customs_value","import_duty","iec"]'::jsonb,
    legal_source_id         VARCHAR(64) REFERENCES public.data_sources(source_id),
    legal_reference         TEXT,
    effective_from          DATE NOT NULL,
    effective_to            DATE,
    rule_version            INTEGER NOT NULL DEFAULT 1,
    validation_status       VARCHAR(20) NOT NULL DEFAULT 'draft'
                            CHECK (validation_status IN ('draft', 'under_review', 'approved', 'active', 'superseded', 'revoked')),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (country, hs_code, origin_preference_group, effective_from, rule_version)
);

CREATE INDEX IF NOT EXISTS idx_hs_tariff_lookup
    ON public.hs_tariff_rules (country, hs_code, validation_status, effective_from DESC);

-- 3. Restrições & Inteligência Regulatória (VCI-04)
CREATE TABLE IF NOT EXISTS public.customs_restrictions (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    country                 CHAR(2) NOT NULL,
    hs_code_prefix          VARCHAR(16) NOT NULL,
    product_category        VARCHAR(64) NOT NULL,
    restriction_type        VARCHAR(32) NOT NULL
                            CHECK (restriction_type IN (
                                'prohibited', 'conditional', 'licensing', 'certification',
                                'sanitary', 'phytosanitary', 'environmental', 'homologation', 'age_limit'
                            )),
    rule_payload            JSONB NOT NULL DEFAULT '{}'::jsonb,
    competent_authority     VARCHAR(160),
    legal_source_id         VARCHAR(64) REFERENCES public.data_sources(source_id),
    legal_reference         TEXT,
    effective_from          DATE,
    effective_to            DATE,
    validation_status       VARCHAR(20) NOT NULL DEFAULT 'draft'
                            CHECK (validation_status IN ('draft', 'under_review', 'approved', 'active', 'superseded', 'revoked')),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Benefícios & Isenções Fiscais (VCI-05)
CREATE TABLE IF NOT EXISTS public.customs_benefits (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    country                 CHAR(2) NOT NULL,
    code                    VARCHAR(48) NOT NULL,
    label_pt                VARCHAR(200) NOT NULL,
    benefit_category        VARCHAR(32) NOT NULL
                            CHECK (benefit_category IN (
                                'duty_exemption', 'rate_reduction', 'investment_incentive',
                                'special_regime', 'origin_preference', 'temporary_import', 'sectoral'
                            )),
    effect_target           VARCHAR(24) NOT NULL CHECK (effect_target IN ('taxable_base', 'import_duty', 'iec', 'vat')),
    reduction_pct           NUMERIC(7, 4) NOT NULL DEFAULT 0 CHECK (reduction_pct >= 0 AND reduction_pct <= 100),
    conditions_json         JSONB NOT NULL DEFAULT '{}'::jsonb,
    legal_source_id         VARCHAR(64) REFERENCES public.data_sources(source_id),
    effective_from          DATE,
    effective_to            DATE,
    validation_status       VARCHAR(20) NOT NULL DEFAULT 'draft'
                            CHECK (validation_status IN ('draft', 'under_review', 'approved', 'active', 'superseded', 'revoked')),
    UNIQUE (country, code)
);

-- 5. Simulações Estimadas (VCI-03 / VCI-12) — imutáveis para auditabilidade dos estudos de viabilidade
CREATE TABLE IF NOT EXISTS public.customs_estimations (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id                UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    project_id              UUID REFERENCES public.projects(id) ON DELETE SET NULL,
    destination_country     CHAR(2) NOT NULL,
    export_country          CHAR(2) NOT NULL,
    origin_country          CHAR(2) NOT NULL,
    destination_port        VARCHAR(16),
    hs_code                 VARCHAR(16),
    product_description     TEXT NOT NULL,
    condition               VARCHAR(16) NOT NULL DEFAULT 'new' CHECK (condition IN ('new', 'used', 'refurbished')),
    incoterm                VARCHAR(8) NOT NULL DEFAULT 'FOB' CHECK (incoterm IN ('EXW', 'FOB', 'CFR', 'CIF', 'DDP')),
    currency                CHAR(3) NOT NULL DEFAULT 'USD',
    quantity                NUMERIC(18, 4) NOT NULL CHECK (quantity > 0),
    import_date             DATE NOT NULL DEFAULT CURRENT_DATE,
    inputs_json             JSONB NOT NULL DEFAULT '{}'::jsonb,
    breakdown_json          JSONB NOT NULL DEFAULT '{}'::jsonb,
    cash_outlay_total       NUMERIC(22, 4) NOT NULL DEFAULT 0,
    economic_cost_total     NUMERIC(22, 4) NOT NULL DEFAULT 0,
    rule_snapshot_version   VARCHAR(32) NOT NULL DEFAULT 'pending_official',
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_customs_est_owner_country
    ON public.customs_estimations (owner_id, destination_country, created_at DESC);

-- 6. Liquidações Reais & Desvios (VCI-09 — Prever -> Verificar -> Aprender)
CREATE TABLE IF NOT EXISTS public.customs_actual_costs (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    estimation_id           UUID NOT NULL REFERENCES public.customs_estimations(id) ON DELETE CASCADE,
    owner_id                UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    evidence_level          CHAR(2) NOT NULL DEFAULT 'E0' CHECK (evidence_level IN ('E0', 'E1', 'E2', 'E3', 'E4')),
    currency                CHAR(3) NOT NULL DEFAULT 'USD',
    actual_breakdown_json   JSONB NOT NULL DEFAULT '{}'::jsonb,
    actual_total            NUMERIC(22, 4) NOT NULL CHECK (actual_total >= 0),
    document_ref            VARCHAR(120),
    verified_at             TIMESTAMPTZ,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.customs_variances (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    estimation_id           UUID NOT NULL REFERENCES public.customs_estimations(id) ON DELETE CASCADE,
    actual_cost_id          UUID NOT NULL REFERENCES public.customs_actual_costs(id) ON DELETE CASCADE,
    country                 CHAR(2) NOT NULL,
    hs_code                 VARCHAR(16),
    estimated_total         NUMERIC(22, 4) NOT NULL,
    actual_total            NUMERIC(22, 4) NOT NULL,
    abs_delta               NUMERIC(22, 4) NOT NULL,
    pct_delta               NUMERIC(12, 4),
    line_variances_json     JSONB NOT NULL DEFAULT '[]'::jsonb,
    primary_cause           VARCHAR(64),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- RLS & REVOKE estrito em todas as novas tabelas VCI
DO $$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'hs_tariff_rules', 'customs_restrictions', 'customs_benefits',
        'customs_estimations', 'customs_actual_costs', 'customs_variances'
    ]
    LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY;', t);
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM anon, authenticated;', t);
        EXECUTE format('DROP POLICY IF EXISTS "service_role_%s" ON public.%I;', t, t);
        EXECUTE format(
            'CREATE POLICY "service_role_%s" ON public.%I FOR ALL TO service_role USING (true) WITH CHECK (true);',
            t, t
        );
    END LOOP;
END;
$$;
