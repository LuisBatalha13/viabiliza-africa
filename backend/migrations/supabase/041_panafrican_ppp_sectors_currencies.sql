-- Migration 041: Expansão Pan-Africana, Infraestruturas Públicas / PPP e Moedas Africanas

-- 1. Expandir sectores de projecto (Estradas/Pontes, Portos, Aeroportos, Água/Saneamento)
ALTER TABLE public.projects DROP CONSTRAINT IF EXISTS projects_sector_check;
ALTER TABLE public.projects
    ADD CONSTRAINT projects_sector_check
    CHECK (sector IN (
        'agriculture', 'livestock', 'fisheries', 'mining',
        'agroindustry', 'manufacturing', 'energy', 'construction',
        'roads_bridges', 'ports_maritime', 'airports', 'water_sanitation',
        'retail', 'transport', 'tourism', 'health',
        'education', 'services', 'technology', 'real_estate', 'other'
    ));

-- 2. Expandir moedas suportadas em projectos e relatórios para os 20 mercados africanos
ALTER TABLE public.projects DROP CONSTRAINT IF EXISTS projects_currency_check;
ALTER TABLE public.projects
    ADD CONSTRAINT projects_currency_check
    CHECK (currency IN (
        'USD', 'EUR', 'AOA', 'ZAR', 'NGN', 'KES',
        'GHS', 'MZN', 'TZS', 'XOF', 'XAF',
        'EGP', 'MAD', 'ETB', 'BWP', 'NAD', 'RWF', 'UGX', 'ZMW', 'CDF'
    ));

ALTER TABLE public.reports DROP CONSTRAINT IF EXISTS reports_currency_check;
ALTER TABLE public.reports
    ADD CONSTRAINT reports_currency_check
    CHECK (currency IN (
        'USD', 'EUR', 'AOA', 'ZAR', 'NGN', 'KES',
        'GHS', 'MZN', 'TZS', 'XOF', 'XAF',
        'EGP', 'MAD', 'ETB', 'BWP', 'NAD', 'RWF', 'UGX', 'ZMW', 'CDF'
    ));

-- 3. Classificação institucional do promotor (Privado, Governo/Público, PPP, Universidade, ONG/DFI)
ALTER TABLE public.projects
    ADD COLUMN IF NOT EXISTS promoter_type VARCHAR(30) NOT NULL DEFAULT 'private_corporate'
    CHECK (promoter_type IN (
        'private_corporate', 'government_public', 'ppp_concession', 'university_academic', 'ngo_dfi'
    ));

COMMENT ON COLUMN public.projects.promoter_type IS 'Perfil institucional do promotor: empresa privada, Governo/Ministério, Concessão PPP, Universidade ou ONG/DFI';

-- 4. Benchmarks para os novos sectores de infraestrutura pública / logística
INSERT INTO public.sector_benchmarks (sector, country, metric_key, metric_label, average_value, unit) VALUES
    ('roads_bridges', NULL, 'irr', 'TIR Financeira Média', 12.5, '%'),
    ('roads_bridges', NULL, 'eirr', 'TIR Económica (CBA) Referência', 16.5, '%'),
    ('roads_bridges', NULL, 'npv_margin', 'Margem VPL/Investimento', 18.0, '%'),
    ('roads_bridges', NULL, 'payback_years', 'Payback Médio Concessão', 12.0, 'anos'),
    ('roads_bridges', NULL, 'ebitda_margin', 'Margem EBITDA Operação', 58.0, '%'),
    ('ports_maritime', NULL, 'irr', 'TIR Média Terminal Portuário', 15.0, '%'),
    ('ports_maritime', NULL, 'eirr', 'TIR Económica Corredor', 20.0, '%'),
    ('ports_maritime', NULL, 'npv_margin', 'Margem VPL/Investimento', 28.0, '%'),
    ('ports_maritime', NULL, 'payback_years', 'Payback Médio', 9.5, 'anos'),
    ('ports_maritime', NULL, 'ebitda_margin', 'Margem EBITDA', 52.0, '%'),
    ('airports', NULL, 'irr', 'TIR Média Aeroportuária', 14.0, '%'),
    ('airports', NULL, 'eirr', 'TIR Económica', 18.5, '%'),
    ('airports', NULL, 'npv_margin', 'Margem VPL/Investimento', 24.0, '%'),
    ('airports', NULL, 'payback_years', 'Payback Médio', 10.5, 'anos'),
    ('airports', NULL, 'ebitda_margin', 'Margem EBITDA', 46.0, '%'),
    ('water_sanitation', NULL, 'irr', 'TIR Financeira Utilities', 10.5, '%'),
    ('water_sanitation', NULL, 'eirr', 'TIR Económica Social', 17.5, '%'),
    ('water_sanitation', NULL, 'npv_margin', 'Margem VPL/Investimento', 15.0, '%'),
    ('water_sanitation', NULL, 'payback_years', 'Payback Médio', 11.0, 'anos'),
    ('water_sanitation', NULL, 'ebitda_margin', 'Margem EBITDA', 42.0, '%')
ON CONFLICT (sector, country, metric_key) DO NOTHING;
