-- Migration 038: Manual Profissional de Formulação de Projetos Bancáveis (12+ Sectores, Diagnóstico A-F, ESG & Governação)

-- 1. Expandir sectores de projecto (incluindo Pecuária, Pescas & Agroindústria)
ALTER TABLE public.projects DROP CONSTRAINT IF EXISTS projects_sector_check;
ALTER TABLE public.projects
    ADD CONSTRAINT projects_sector_check
    CHECK (sector IN (
        'agriculture', 'livestock', 'fisheries', 'mining',
        'agroindustry', 'manufacturing', 'energy', 'construction',
        'retail', 'transport', 'tourism', 'health',
        'education', 'services', 'technology', 'real_estate', 'other'
    ));

-- 2. Coluna estruturada para o Dossiê Bancável (Comercial, Técnico, Operacional, Governação, ESG & Riscos)
ALTER TABLE public.projects
    ADD COLUMN IF NOT EXISTS bankable_dossier JSONB NOT NULL DEFAULT '{}'::jsonb;

COMMENT ON COLUMN public.projects.bankable_dossier IS 'Diagnóstico bancável estruturado (A-F: Comercial, Técnico, Operacional, Governação, ESG) segundo padrão IFC/AfDB/BDA';

-- 3. Benchmarks setoriais África / SADC para os novos sectores
INSERT INTO public.sector_benchmarks (sector, country, metric_key, metric_label, average_value, unit) VALUES
    ('livestock', NULL, 'irr', 'TIR Média', 19.0, '%'),
    ('livestock', NULL, 'roi', 'ROI Média', 23.0, '%'),
    ('livestock', NULL, 'npv_margin', 'Margem VPL/Investimento', 34.0, '%'),
    ('livestock', NULL, 'payback_years', 'Payback Médio', 4.2, 'anos'),
    ('livestock', NULL, 'ebitda_margin', 'Margem EBITDA', 26.0, '%'),
    ('fisheries', NULL, 'irr', 'TIR Média', 21.0, '%'),
    ('fisheries', NULL, 'roi', 'ROI Média', 25.0, '%'),
    ('fisheries', NULL, 'npv_margin', 'Margem VPL/Investimento', 36.0, '%'),
    ('fisheries', NULL, 'payback_years', 'Payback Médio', 3.8, 'anos'),
    ('fisheries', NULL, 'ebitda_margin', 'Margem EBITDA', 29.0, '%'),
    ('agroindustry', NULL, 'irr', 'TIR Média', 18.0, '%'),
    ('agroindustry', NULL, 'roi', 'ROI Média', 22.5, '%'),
    ('agroindustry', NULL, 'npv_margin', 'Margem VPL/Investimento', 32.0, '%'),
    ('agroindustry', NULL, 'payback_years', 'Payback Médio', 4.6, 'anos'),
    ('agroindustry', NULL, 'ebitda_margin', 'Margem EBITDA', 24.0, '%'),
    ('education', NULL, 'irr', 'TIR Média', 18.5, '%'),
    ('education', NULL, 'roi', 'ROI Média', 22.0, '%'),
    ('education', NULL, 'npv_margin', 'Margem VPL/Investimento', 30.0, '%'),
    ('education', NULL, 'payback_years', 'Payback Médio', 4.5, 'anos'),
    ('education', NULL, 'ebitda_margin', 'Margem EBITDA', 27.0, '%'),
    ('transport', NULL, 'irr', 'TIR Média', 17.5, '%'),
    ('transport', NULL, 'roi', 'ROI Média', 21.0, '%'),
    ('transport', NULL, 'npv_margin', 'Margem VPL/Investimento', 29.0, '%'),
    ('transport', NULL, 'payback_years', 'Payback Médio', 4.4, 'anos'),
    ('transport', NULL, 'ebitda_margin', 'Margem EBITDA', 24.0, '%')
ON CONFLICT (sector, country, metric_key) DO NOTHING;
