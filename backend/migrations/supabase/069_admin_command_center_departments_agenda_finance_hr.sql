-- Migration 069: Consola Administrativa Pan-Africana — Direcções & Delegação RBAC Multi-País,
-- Agenda/Gantt Institucional com Confirmação & Alertas, Finanças Internas (OPEX/Contabilidade) e RH.

-- 1. Enriquecimento da tabela institutional_partnerships com prioridade, papel e morada
ALTER TABLE public.institutional_partnerships
    ADD COLUMN IF NOT EXISTS priority_tier VARCHAR(24) NOT NULL DEFAULT 'high',
    ADD COLUMN IF NOT EXISTS ecosystem_role VARCHAR(240),
    ADD COLUMN IF NOT EXISTS strategic_benefit VARCHAR(240),
    ADD COLUMN IF NOT EXISTS owner_department VARCHAR(40) NOT NULL DEFAULT 'partnerships',
    ADD COLUMN IF NOT EXISTS address TEXT;

CREATE INDEX IF NOT EXISTS idx_inst_partnerships_country_prio
    ON public.institutional_partnerships (country, priority_tier, status);

-- 2. Agenda & Gantt Institucional (Encontros, Confirmação/Desconfirmação, Excel & Alertas)
CREATE TABLE IF NOT EXISTS public.institutional_agenda_events (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    partnership_id          UUID REFERENCES public.institutional_partnerships(id) ON DELETE SET NULL,
    country                 VARCHAR(10) NOT NULL DEFAULT 'AO',
    department              VARCHAR(40) NOT NULL DEFAULT 'partnerships',
    institution_acronym     VARCHAR(40),
    institution_name        VARCHAR(220) NOT NULL,
    title                   VARCHAR(220) NOT NULL,
    objective               TEXT,
    period_label            VARCHAR(80),
    start_date              DATE NOT NULL,
    end_date                DATE NOT NULL,
    meeting_datetime        TIMESTAMPTZ,
    location_or_link        VARCHAR(300),
    confirmation_status     VARCHAR(32) NOT NULL DEFAULT 'planned'
                            CHECK (confirmation_status IN (
                                'planned',
                                'awaiting_confirmation',
                                'confirmed',
                                'unconfirmed',
                                'completed',
                                'cancelled'
                            )),
    confirmed_by            UUID REFERENCES public.users(id) ON DELETE SET NULL,
    confirmed_by_name       VARCHAR(180),
    confirmed_at            TIMESTAMPTZ,
    confirmation_note       TEXT,
    is_opening_priority     BOOLEAN NOT NULL DEFAULT FALSE,
    priority_tier           VARCHAR(24) NOT NULL DEFAULT 'high',
    alert_days_before       INTEGER NOT NULL DEFAULT 3,
    last_alert_sent_at      TIMESTAMPTZ,
    import_batch_id         VARCHAR(80),
    created_by              UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_agenda_events_country_dates
    ON public.institutional_agenda_events (country, start_date, end_date, confirmation_status);

-- 3. Matriz de Delegação Administrativa por Direcção & País (RBAC Granular)
CREATE TABLE IF NOT EXISTS public.admin_staff_assignments (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                 UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    department              VARCHAR(40) NOT NULL
                            CHECK (department IN (
                                'executive',
                                'finance',
                                'hr',
                                'partnerships',
                                'commercial',
                                'marketing',
                                'tech_ai',
                                'academia'
                            )),
    country_scope           JSONB NOT NULL DEFAULT '["ALL"]'::jsonb,
    access_level            VARCHAR(24) NOT NULL DEFAULT 'operator'
                            CHECK (access_level IN ('viewer', 'operator', 'director')),
    job_title               VARCHAR(160),
    is_active               BOOLEAN NOT NULL DEFAULT TRUE,
    notes                   TEXT,
    assigned_by             UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, department)
);

CREATE INDEX IF NOT EXISTS idx_admin_staff_user
    ON public.admin_staff_assignments (user_id, is_active);

-- 4. Direcção Financeira & Contabilidade Básica Interna (Custos Operacionais por País)
CREATE TABLE IF NOT EXISTS public.internal_finance_entries (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    country                 VARCHAR(10) NOT NULL DEFAULT 'AO',
    entry_type              VARCHAR(24) NOT NULL DEFAULT 'expense'
                            CHECK (entry_type IN ('expense', 'revenue_adjustment')),
    category                VARCHAR(40) NOT NULL DEFAULT 'misc'
                            CHECK (category IN (
                                'hosting',
                                'ai_licenses',
                                'internet',
                                'water_energy',
                                'rent',
                                'payroll',
                                'travel_events',
                                'taxes',
                                'software',
                                'misc'
                            )),
    vendor_name             VARCHAR(200) NOT NULL,
    description             VARCHAR(300) NOT NULL,
    cost_center             VARCHAR(64) NOT NULL DEFAULT 'ops',
    amount                  NUMERIC(18, 2) NOT NULL DEFAULT 0 CHECK (amount >= 0),
    currency                VARCHAR(10) NOT NULL DEFAULT 'AOA',
    amount_usd              NUMERIC(18, 2) NOT NULL DEFAULT 0 CHECK (amount_usd >= 0),
    due_date                DATE NOT NULL DEFAULT CURRENT_DATE,
    paid_date               DATE,
    status                  VARCHAR(24) NOT NULL DEFAULT 'pending'
                            CHECK (status IN ('pending', 'approved', 'paid', 'cancelled')),
    payment_reference       VARCHAR(120),
    receipt_b64             TEXT,
    receipt_mime            VARCHAR(80),
    approved_by             UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_by              UUID REFERENCES public.users(id) ON DELETE SET NULL,
    notes                   TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_internal_finance_country_status
    ON public.internal_finance_entries (country, status, due_date DESC);

-- 5. Direcção de Recursos Humanos (RH & Equipas Locais por País)
CREATE TABLE IF NOT EXISTS public.internal_hr_staff (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    country                 VARCHAR(10) NOT NULL DEFAULT 'AO',
    full_name               VARCHAR(200) NOT NULL,
    email                   VARCHAR(200) NOT NULL,
    phone                   VARCHAR(40),
    department              VARCHAR(40) NOT NULL DEFAULT 'executive',
    role_title              VARCHAR(160) NOT NULL,
    contract_type           VARCHAR(32) NOT NULL DEFAULT 'full_time'
                            CHECK (contract_type IN ('full_time', 'part_time', 'consultant', 'internship', 'summit_committee')),
    monthly_salary          NUMERIC(18, 2) NOT NULL DEFAULT 0 CHECK (monthly_salary >= 0),
    currency                VARCHAR(10) NOT NULL DEFAULT 'AOA',
    salary_usd              NUMERIC(18, 2) NOT NULL DEFAULT 0 CHECK (salary_usd >= 0),
    start_date              DATE NOT NULL DEFAULT CURRENT_DATE,
    status                  VARCHAR(24) NOT NULL DEFAULT 'active'
                            CHECK (status IN ('active', 'on_leave', 'terminated')),
    user_id                 UUID REFERENCES public.users(id) ON DELETE SET NULL,
    notes                   TEXT,
    created_by              UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_internal_hr_country_dept
    ON public.internal_hr_staff (country, department, status);

-- Triggers updated_at
DROP TRIGGER IF EXISTS trg_agenda_events_updated_at ON public.institutional_agenda_events;
CREATE TRIGGER trg_agenda_events_updated_at
    BEFORE UPDATE ON public.institutional_agenda_events
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_admin_staff_assignments_updated_at ON public.admin_staff_assignments;
CREATE TRIGGER trg_admin_staff_assignments_updated_at
    BEFORE UPDATE ON public.admin_staff_assignments
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_internal_finance_entries_updated_at ON public.internal_finance_entries;
CREATE TRIGGER trg_internal_finance_entries_updated_at
    BEFORE UPDATE ON public.internal_finance_entries
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_internal_hr_staff_updated_at ON public.internal_hr_staff;
CREATE TRIGGER trg_internal_hr_staff_updated_at
    BEFORE UPDATE ON public.internal_hr_staff
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- RLS Estrito (service_role apenas)
ALTER TABLE public.institutional_agenda_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.admin_staff_assignments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.internal_finance_entries ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.internal_hr_staff ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.institutional_agenda_events FROM anon, authenticated;
REVOKE ALL ON TABLE public.admin_staff_assignments FROM anon, authenticated;
REVOKE ALL ON TABLE public.internal_finance_entries FROM anon, authenticated;
REVOKE ALL ON TABLE public.internal_hr_staff FROM anon, authenticated;

DROP POLICY IF EXISTS "service_role_agenda_events" ON public.institutional_agenda_events;
CREATE POLICY "service_role_agenda_events" ON public.institutional_agenda_events
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_admin_staff_assignments" ON public.admin_staff_assignments;
CREATE POLICY "service_role_admin_staff_assignments" ON public.admin_staff_assignments
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_internal_finance_entries" ON public.internal_finance_entries;
CREATE POLICY "service_role_internal_finance_entries" ON public.internal_finance_entries
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_internal_hr_staff" ON public.internal_hr_staff;
CREATE POLICY "service_role_internal_hr_staff" ON public.internal_hr_staff
    FOR ALL TO service_role USING (true) WITH CHECK (true);
