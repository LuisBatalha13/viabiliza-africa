-- Migration 060: V-MICO Sprint 3 — Dynamic Budget Templates, Parametric Lines & InvestControl Risk Bridge

-- 1. Templates Dinâmicos de Orçamento (Sector / Tipologia / Capacidade)
CREATE TABLE IF NOT EXISTS public.budget_templates (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_code       VARCHAR(64) NOT NULL UNIQUE,
    name_pt             VARCHAR(180) NOT NULL,
    name_en             VARCHAR(180) NOT NULL,
    sector              VARCHAR(64) NOT NULL,
    project_type        VARCHAR(64) NOT NULL,
    project_size        VARCHAR(32) NOT NULL DEFAULT 'medium',
    default_capacity    NUMERIC(18, 2) NOT NULL DEFAULT 10000,
    capacity_unit       VARCHAR(40) NOT NULL DEFAULT 'un/ano',
    default_area_m2     NUMERIC(18, 2) NOT NULL DEFAULT 2500,
    default_employees   INTEGER NOT NULL DEFAULT 60,
    is_active           BOOLEAN NOT NULL DEFAULT true,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Linhas Paramétricas com Fórmulas Seguras & Ponte para Cost DB (product_code)
CREATE TABLE IF NOT EXISTS public.budget_lines (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    template_id         UUID NOT NULL REFERENCES public.budget_templates(id) ON DELETE CASCADE,
    item_type           VARCHAR(16) NOT NULL CHECK (item_type IN ('capex', 'opex')),
    wbs_code            VARCHAR(24),
    category            VARCHAR(120) NOT NULL,
    description         VARCHAR(240) NOT NULL,
    product_code        VARCHAR(64),
    quantity_formula    VARCHAR(240) NOT NULL,
    unit_cost_formula   VARCHAR(240) NOT NULL,
    unit                VARCHAR(40) NOT NULL DEFAULT 'un',
    cost_center         VARCHAR(24) NOT NULL DEFAULT 'CC-01',
    asset_class         VARCHAR(64) NOT NULL DEFAULT 'machinery_industrial',
    sort_order          INTEGER NOT NULL DEFAULT 0,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_budget_lines_template
    ON public.budget_lines (template_id, sort_order);

-- 3. RLS & Segurança (service_role)
ALTER TABLE public.budget_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.budget_lines ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.budget_templates FROM anon, authenticated;
REVOKE ALL ON TABLE public.budget_lines FROM anon, authenticated;

DROP POLICY IF EXISTS "service_role_budget_templates" ON public.budget_templates;
CREATE POLICY "service_role_budget_templates" ON public.budget_templates
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_budget_lines" ON public.budget_lines;
CREATE POLICY "service_role_budget_lines" ON public.budget_lines
    FOR ALL TO service_role USING (true) WITH CHECK (true);
