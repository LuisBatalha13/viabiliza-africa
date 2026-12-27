-- ============================================================================
-- Migration 086: Sprint G3 (Bolsa de Talento Nacional 80-95% & Ponte Prática
-- Opt-In Lei 22/11) + Sprint G4 (Ponte Industrial OEM China->Angola/SADC &
-- Leasing Tripartido com VCI Landed Cost)
-- Conformidade RLS estrita: service_role apenas; REVOKE ALL anon/authenticated.
-- ============================================================================

-- 1. Bolsa de Talento Certificado (100% Opt-In com consentimento explícito)
CREATE TABLE IF NOT EXISTS public.talent_pool_profiles (
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                     UUID NULL REFERENCES public.users(id) ON DELETE SET NULL,
    full_name                   TEXT NOT NULL,
    email                       TEXT NOT NULL,
    phone                       TEXT NULL,
    country_code                TEXT NOT NULL DEFAULT 'AO',
    nationality_code            TEXT NOT NULL DEFAULT 'AO',
    education_origin            TEXT NOT NULL DEFAULT 'national_university'
                                CHECK (education_origin IN (
                                    'national_university',
                                    'technical_center',
                                    'foreign_university',
                                    'professional_order'
                                )),
    institution_name            TEXT NOT NULL,
    professional_order          TEXT NOT NULL DEFAULT 'NONE'
                                CHECK (professional_order IN ('OEAng', 'OEA', 'OCPCA', 'OTHER', 'NONE')),
    order_license_number        TEXT NULL,
    specialty_sector            TEXT NOT NULL DEFAULT 'manufacturing',
    readiness_level             TEXT NOT NULL DEFAULT 'L1_junior_residency'
                                CHECK (readiness_level IN (
                                    'L1_junior_residency',
                                    'L2_certified_operational',
                                    'L3_senior_director'
                                )),
    years_practical_experience  NUMERIC(4, 1) NOT NULL DEFAULT 0 CHECK (years_practical_experience >= 0),
    practical_residency_completed BOOLEAN NOT NULL DEFAULT false,
    opt_in_consent_granted      BOOLEAN NOT NULL DEFAULT false CHECK (opt_in_consent_granted = true),
    opt_in_consent_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    verification_status         TEXT NOT NULL DEFAULT 'pending_institution'
                                CHECK (verification_status IN (
                                    'pending_institution',
                                    'verified_by_order',
                                    'verified_by_university',
                                    'suspended'
                                )),
    verified_by_institution     TEXT NULL,
    availability_status         TEXT NOT NULL DEFAULT 'available'
                                CHECK (availability_status IN ('available', 'in_residency', 'allocated_to_project')),
    bio_summary                 TEXT NULL,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (email)
);

CREATE INDEX IF NOT EXISTS idx_talent_pool_filter
    ON public.talent_pool_profiles(country_code, specialty_sector, readiness_level, availability_status);

ALTER TABLE public.talent_pool_profiles ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS talent_pool_profiles_service_role_all ON public.talent_pool_profiles;
CREATE POLICY talent_pool_profiles_service_role_all
    ON public.talent_pool_profiles FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.talent_pool_profiles FROM anon, authenticated;
GRANT ALL ON TABLE public.talent_pool_profiles TO service_role;

-- 2. Alocações de Talento & Residência Prática (Ponte Prática) em Projectos Financiados
CREATE TABLE IF NOT EXISTS public.project_talent_allocations (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id          UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    talent_profile_id   UUID NOT NULL REFERENCES public.talent_pool_profiles(id) ON DELETE CASCADE,
    role_title          TEXT NOT NULL,
    allocation_type     TEXT NOT NULL DEFAULT 'operational_staff'
                        CHECK (allocation_type IN ('practical_residency_3_6m', 'operational_staff', 'senior_commissioning')),
    is_national_talent  BOOLEAN NOT NULL DEFAULT true,
    status              TEXT NOT NULL DEFAULT 'proposed'
                        CHECK (status IN ('proposed', 'in_residency', 'active', 'completed')),
    allocated_by        UUID NULL REFERENCES public.users(id) ON DELETE SET NULL,
    notes               TEXT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (project_id, talent_profile_id)
);

CREATE INDEX IF NOT EXISTS idx_project_talent_allocations_proj
    ON public.project_talent_allocations(project_id, status);

ALTER TABLE public.project_talent_allocations ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS project_talent_allocations_service_role_all ON public.project_talent_allocations;
CREATE POLICY project_talent_allocations_service_role_all
    ON public.project_talent_allocations FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.project_talent_allocations FROM anon, authenticated;
GRANT ALL ON TABLE public.project_talent_allocations TO service_role;

-- 3. Catálogo OEM Industrial (China -> Angola/SADC · 4 Sectores Produtivos)
CREATE TABLE IF NOT EXISTS public.industrial_oem_catalog (
    id                              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    oem_code                        TEXT NOT NULL UNIQUE,
    manufacturer_name               TEXT NOT NULL,
    origin_country                  TEXT NOT NULL DEFAULT 'CN',
    sector_code                     TEXT NOT NULL
                                    CHECK (sector_code IN (
                                        'primary_agro_mining',
                                        'secondary_manufacturing',
                                        'tertiary_energy_logistics',
                                        'quaternary_tech_telecom'
                                    )),
    equipment_name                  TEXT NOT NULL,
    hs_code_suggested               TEXT NOT NULL,
    fob_price_usd                   NUMERIC(18, 2) NOT NULL CHECK (fob_price_usd > 0),
    estimated_freight_sadc_usd      NUMERIC(18, 2) NOT NULL DEFAULT 0,
    lead_time_days                  INT NOT NULL DEFAULT 60,
    sgs_bv_inspection_included      BOOLEAN NOT NULL DEFAULT true,
    spare_parts_24m_included        BOOLEAN NOT NULL DEFAULT true,
    local_engineer_training_included BOOLEAN NOT NULL DEFAULT true,
    warranty_months                 INT NOT NULL DEFAULT 24,
    leasing_eligible                BOOLEAN NOT NULL DEFAULT true,
    specs_summary                   TEXT NULL,
    is_active                       BOOLEAN NOT NULL DEFAULT true,
    created_at                      TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE public.industrial_oem_catalog ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS industrial_oem_catalog_service_role_all ON public.industrial_oem_catalog;
CREATE POLICY industrial_oem_catalog_service_role_all
    ON public.industrial_oem_catalog FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.industrial_oem_catalog FROM anon, authenticated;
GRANT ALL ON TABLE public.industrial_oem_catalog TO service_role;

-- 4. Pedidos de Estruturação de Leasing Industrial Tripartido (OEM + Banco/DFI/Sinosure + Viabiliza VCI/360)
CREATE TABLE IF NOT EXISTS public.tripartite_leasing_requests (
    id                              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id                      UUID NULL REFERENCES public.projects(id) ON DELETE SET NULL,
    requester_user_id               UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    oem_code                        TEXT NOT NULL,
    equipment_name                  TEXT NOT NULL,
    destination_country             TEXT NOT NULL DEFAULT 'AO',
    quantity                        INT NOT NULL DEFAULT 1 CHECK (quantity > 0),
    fob_total_usd                   NUMERIC(18, 2) NOT NULL,
    estimated_cif_usd               NUMERIC(18, 2) NOT NULL,
    estimated_customs_duties_usd    NUMERIC(18, 2) NOT NULL,
    estimated_vci_landed_cost_usd   NUMERIC(18, 2) NOT NULL,
    financing_partner_type          TEXT NOT NULL DEFAULT 'local_bank'
                                    CHECK (financing_partner_type IN ('local_bank', 'dfi_bda_afrexim', 'sinosure_vendor_credit')),
    lease_term_months               INT NOT NULL DEFAULT 60 CHECK (lease_term_months BETWEEN 12 AND 120),
    down_payment_pct                NUMERIC(5, 2) NOT NULL DEFAULT 15.0,
    estimated_monthly_lease_usd     NUMERIC(18, 2) NOT NULL,
    local_engineers_assigned        BOOLEAN NOT NULL DEFAULT true,
    status                          TEXT NOT NULL DEFAULT 'vci_simulated'
                                    CHECK (status IN (
                                        'draft',
                                        'vci_simulated',
                                        'sent_to_bank_partner',
                                        'approved_tripartite',
                                        'shipped',
                                        'commissioned'
                                    )),
    notes                           TEXT NULL,
    created_at                      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_tripartite_leasing_requester
    ON public.tripartite_leasing_requests(requester_user_id, created_at DESC);

ALTER TABLE public.tripartite_leasing_requests ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tripartite_leasing_requests_service_role_all ON public.tripartite_leasing_requests;
CREATE POLICY tripartite_leasing_requests_service_role_all
    ON public.tripartite_leasing_requests FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE public.tripartite_leasing_requests FROM anon, authenticated;
GRANT ALL ON TABLE public.tripartite_leasing_requests TO service_role;
