-- Migration 039: Módulo Independente de Inteligência de Importações (INE/AGT) & Radar de Industrialização

-- 1. Catálogo Canónico de Categorias de Importação INE (compatível com ProjectSector & AGT v2.0)
CREATE TABLE IF NOT EXISTS public.ine_import_categories (
    code VARCHAR(64) PRIMARY KEY,
    name_pt VARCHAR(200) NOT NULL,
    name_en VARCHAR(200) NOT NULL,
    mapped_sectors JSONB NOT NULL DEFAULT '[]'::jsonb,
    primary_upstream_sectors JSONB NOT NULL DEFAULT '[]'::jsonb,
    secondary_downstream_sectors JSONB NOT NULL DEFAULT '[]'::jsonb,
    default_conversion_rate NUMERIC(5, 2) NOT NULL DEFAULT 0.80,
    is_applicable BOOLEAN NOT NULL DEFAULT TRUE,
    sort_order INTEGER NOT NULL DEFAULT 100,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Séries Estatísticas de Importação (INE v1.0 + hs_code reservado para AGT v2.0)
CREATE TABLE IF NOT EXISTS public.import_statistics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    category_code VARCHAR(64) NOT NULL REFERENCES public.ine_import_categories(code) ON DELETE RESTRICT,
    hs_code VARCHAR(16) NULL,
    product_label VARCHAR(200) NULL,
    period VARCHAR(16) NOT NULL,
    period_type VARCHAR(16) NOT NULL DEFAULT 'monthly' CHECK (period_type IN ('monthly', 'quarterly', 'annual')),
    period_date DATE NOT NULL,
    import_value_aoa NUMERIC(20, 2) NOT NULL CHECK (import_value_aoa >= 0),
    import_value_usd NUMERIC(20, 2) NULL CHECK (import_value_usd IS NULL OR import_value_usd >= 0),
    exchange_rate_bna NUMERIC(12, 4) NULL,
    structure_pct NUMERIC(6, 2) NOT NULL DEFAULT 0,
    yoy_growth NUMERIC(8, 2) NOT NULL DEFAULT 0,
    origin_country_top5 JSONB NOT NULL DEFAULT '[]'::jsonb,
    continent_share JSONB NOT NULL DEFAULT '{}'::jsonb,
    source VARCHAR(24) NOT NULL DEFAULT 'INE' CHECK (source IN ('INE', 'AGT', 'BNA', 'MANUAL')),
    source_document TEXT NULL,
    data_status VARCHAR(24) NOT NULL DEFAULT 'definitive' CHECK (data_status IN ('preliminary', 'definitive')),
    created_by UUID NULL REFERENCES public.users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_import_statistics_unique_period
    ON public.import_statistics (category_code, COALESCE(hs_code, ''), period, source);

CREATE INDEX IF NOT EXISTS idx_import_statistics_period_date
    ON public.import_statistics (period_date DESC, category_code);

-- 3. Regras de Alerta Subscritas por Utilizadores / Analistas / Bancos
CREATE TABLE IF NOT EXISTS public.import_alert_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    rule_type VARCHAR(32) NOT NULL CHECK (
        rule_type IN ('high_imi', 'yoy_surge', 'origin_concentration', 'agro_industrial_gap')
    ),
    category_code VARCHAR(64) NULL REFERENCES public.ine_import_categories(code) ON DELETE CASCADE,
    province VARCHAR(80) NULL,
    threshold_value NUMERIC(8, 2) NOT NULL DEFAULT 70.00,
    notify_in_app BOOLEAN NOT NULL DEFAULT TRUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_import_alert_rules_user
    ON public.import_alert_rules (user_id, is_active);

-- 4. Central Persistente de Alertas de Importação & Pontos Cegos Industriais
CREATE TABLE IF NOT EXISTS public.import_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_type VARCHAR(32) NOT NULL CHECK (
        alert_type IN ('high_imi', 'yoy_surge', 'origin_concentration', 'agro_industrial_gap')
    ),
    severity VARCHAR(16) NOT NULL DEFAULT 'high' CHECK (severity IN ('critical', 'high', 'medium')),
    category_code VARCHAR(64) NULL REFERENCES public.ine_import_categories(code) ON DELETE SET NULL,
    province VARCHAR(80) NULL,
    commodity_tag VARCHAR(64) NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    recommendation TEXT NULL,
    metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'acknowledged', 'resolved')),
    dedup_key VARCHAR(180) NOT NULL UNIQUE,
    triggered_by UUID NULL REFERENCES public.users(id) ON DELETE SET NULL,
    acknowledged_by UUID NULL REFERENCES public.users(id) ON DELETE SET NULL,
    acknowledged_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_import_alerts_status
    ON public.import_alerts (status, severity, created_at DESC);

-- 5. Campos de Mapeamento de Importação nos Projetos Existentes (auto-classificados)
ALTER TABLE public.projects
    ADD COLUMN IF NOT EXISTS matched_import_categories JSONB NOT NULL DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS commodity_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS hs_code VARCHAR(16) NULL;

-- 6. RLS (conformidade Supabase)
ALTER TABLE public.ine_import_categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.import_statistics ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.import_alert_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.import_alerts ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "service_role_all_ine_import_categories" ON public.ine_import_categories;
CREATE POLICY "service_role_all_ine_import_categories" ON public.ine_import_categories
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_all_import_statistics" ON public.import_statistics;
CREATE POLICY "service_role_all_import_statistics" ON public.import_statistics
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_all_import_alert_rules" ON public.import_alert_rules;
CREATE POLICY "service_role_all_import_alert_rules" ON public.import_alert_rules
    FOR ALL TO service_role USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS "service_role_all_import_alerts" ON public.import_alerts;
CREATE POLICY "service_role_all_import_alerts" ON public.import_alerts
    FOR ALL TO service_role USING (true) WITH CHECK (true);

-- 7. Seed Inicial: Categorias Oficiais INE Angola
INSERT INTO public.ine_import_categories (
    code, name_pt, name_en, mapped_sectors, primary_upstream_sectors, secondary_downstream_sectors,
    default_conversion_rate, is_applicable, sort_order
) VALUES
    ('maquinas', 'Máquinas, Aparelhos e Equipamentos Mecânicos', 'Machinery, Appliances & Mechanical Equipment',
     '["manufacturing", "energy"]'::jsonb, '[]'::jsonb, '["manufacturing", "energy"]'::jsonb, 0.70, TRUE, 10),
    ('alimentares', 'Produtos Alimentares, Bebidas e Agroindústria', 'Food Products, Beverages & Agro-industry',
     '["agriculture", "livestock", "fisheries", "agroindustry"]'::jsonb, '["agriculture", "livestock", "fisheries"]'::jsonb, '["agroindustry"]'::jsonb, 0.85, TRUE, 20),
    ('combustiveis', 'Combustíveis Minerais e Energia', 'Mineral Fuels & Energy',
     '["energy", "mining"]'::jsonb, '["mining"]'::jsonb, '["energy"]'::jsonb, 0.70, TRUE, 30),
    ('quimicos_farmaceuticos', 'Produtos Químicos e Farmacêuticos', 'Chemical & Pharmaceutical Products',
     '["manufacturing", "agroindustry"]'::jsonb, '[]'::jsonb, '["manufacturing"]'::jsonb, 0.75, TRUE, 40),
    ('metais_comuns', 'Metais Comuns e Obras Metalúrgicas', 'Base Metals & Metal Products',
     '["mining", "manufacturing", "construction"]'::jsonb, '["mining"]'::jsonb, '["manufacturing", "construction"]'::jsonb, 0.72, TRUE, 50),
    ('veiculos_transporte', 'Material de Transporte e Logística', 'Transport Equipment & Logistics',
     '["transport", "manufacturing"]'::jsonb, '[]'::jsonb, '["manufacturing"]'::jsonb, 0.65, TRUE, 60),
    ('materiais_construcao', 'Minerais Não Metálicos e Materiais de Construção', 'Construction Materials & Non-Metallic Minerals',
     '["construction", "mining", "manufacturing"]'::jsonb, '["mining"]'::jsonb, '["construction", "manufacturing"]'::jsonb, 0.78, TRUE, 70),
    ('texteis_vestuario', 'Têxteis, Vestuário e Calçado', 'Textiles, Apparel & Footwear',
     '["manufacturing", "retail"]'::jsonb, '["agriculture"]'::jsonb, '["manufacturing"]'::jsonb, 0.80, TRUE, 80),
    ('madeira_papel', 'Madeira, Celulose, Papel e Embalagens', 'Wood, Pulp, Paper & Packaging',
     '["manufacturing", "agroindustry", "agriculture"]'::jsonb, '["agriculture"]'::jsonb, '["manufacturing", "agroindustry"]'::jsonb, 0.78, TRUE, 90),
    ('outros_consumo', 'Outros Bens de Consumo e Manufaturas Diversas', 'Other Consumer & Manufactured Goods',
     '["retail", "manufacturing", "other"]'::jsonb, '[]'::jsonb, '["manufacturing"]'::jsonb, 0.70, TRUE, 100)
ON CONFLICT (code) DO NOTHING;

-- 8. Seed Inicial: 4 Períodos Mensais Consecutivos (Folha de Informação Rápida INE Angola - Referência Inicial Editável)
-- Permite cálculo imediato de ICS + média móvel ITI (3 períodos) + concentração de origem (>40%)
INSERT INTO public.import_statistics (
    category_code, hs_code, product_label, period, period_type, period_date,
    import_value_aoa, import_value_usd, exchange_rate_bna, structure_pct, yoy_growth,
    origin_country_top5, continent_share, source, source_document, data_status
) VALUES
    -- Máquinas (4 períodos)
    ('maquinas', NULL, 'Máquinas e Aparelhos', '2026-07', 'monthly', '2026-07-01', 308500000000, 338000000, 912.72, 24.80, 18.40,
     '[{"country":"China","share_pct":42.5},{"country":"Portugal","share_pct":14.2},{"country":"EUA","share_pct":11.8},{"country":"Alemanha","share_pct":7.9},{"country":"África do Sul","share_pct":6.4}]'::jsonb,
     '{"Ásia":51.0,"Europa":29.5,"América":12.1,"África":7.4}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Jul/2026', 'definitive'),
    ('maquinas', NULL, 'Máquinas e Aparelhos', '2026-08', 'monthly', '2026-08-01', 319200000000, 349000000, 914.61, 25.30, 21.10,
     '[{"country":"China","share_pct":43.1},{"country":"Portugal","share_pct":13.9},{"country":"EUA","share_pct":11.5},{"country":"Alemanha","share_pct":8.2},{"country":"África do Sul","share_pct":6.2}]'::jsonb,
     '{"Ásia":52.2,"Europa":28.8,"América":11.9,"África":7.1}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Ago/2026', 'definitive'),
    ('maquinas', NULL, 'Máquinas e Aparelhos', '2026-09', 'monthly', '2026-09-01', 331400000000, 362000000, 915.47, 25.95, 24.30,
     '[{"country":"China","share_pct":44.0},{"country":"Portugal","share_pct":13.5},{"country":"EUA","share_pct":11.2},{"country":"Alemanha","share_pct":8.1},{"country":"África do Sul","share_pct":6.0}]'::jsonb,
     '{"Ásia":53.0,"Europa":28.1,"América":11.8,"África":7.1}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Set/2026', 'definitive'),
    ('maquinas', NULL, 'Máquinas e Aparelhos', '2026-10', 'monthly', '2026-10-01', 344800000000, 376000000, 917.02, 26.59, 26.80,
     '[{"country":"China","share_pct":44.6},{"country":"Portugal","share_pct":13.1},{"country":"EUA","share_pct":11.0},{"country":"Alemanha","share_pct":8.4},{"country":"África do Sul","share_pct":5.9}]'::jsonb,
     '{"Ásia":53.8,"Europa":27.7,"América":11.6,"África":6.9}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Out/2026', 'preliminary'),

    -- Produtos Alimentares (4 períodos - forte crescimento +31.14% em Out/2026)
    ('alimentares', NULL, 'Produtos Alimentares', '2026-07', 'monthly', '2026-07-01', 96400000000, 105600000, 912.72, 7.75, 22.10,
     '[{"country":"Brasil","share_pct":24.2},{"country":"Portugal","share_pct":17.5},{"country":"Índia","share_pct":15.8},{"country":"África do Sul","share_pct":12.4},{"country":"Tailândia","share_pct":9.6}]'::jsonb,
     '{"América":29.4,"Ásia":31.2,"Europa":22.8,"África":16.6}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Jul/2026', 'definitive'),
    ('alimentares', NULL, 'Produtos Alimentares', '2026-08', 'monthly', '2026-08-01', 100100000000, 109400000, 914.61, 7.93, 25.40,
     '[{"country":"Brasil","share_pct":24.8},{"country":"Portugal","share_pct":17.1},{"country":"Índia","share_pct":16.1},{"country":"África do Sul","share_pct":12.2},{"country":"Tailândia","share_pct":9.4}]'::jsonb,
     '{"América":30.0,"Ásia":31.5,"Europa":22.1,"África":16.4}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Ago/2026', 'definitive'),
    ('alimentares', NULL, 'Produtos Alimentares', '2026-09', 'monthly', '2026-09-01', 104200000000, 113800000, 915.47, 8.16, 28.60,
     '[{"country":"Brasil","share_pct":25.1},{"country":"Portugal","share_pct":16.9},{"country":"Índia","share_pct":16.4},{"country":"África do Sul","share_pct":12.0},{"country":"Tailândia","share_pct":9.2}]'::jsonb,
     '{"América":30.4,"Ásia":31.8,"Europa":21.7,"África":16.1}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Set/2026', 'definitive'),
    ('alimentares', NULL, 'Produtos Alimentares', '2026-10', 'monthly', '2026-10-01', 108500000000, 118300000, 917.02, 8.37, 31.14,
     '[{"country":"Brasil","share_pct":25.6},{"country":"Portugal","share_pct":16.8},{"country":"Índia","share_pct":16.9},{"country":"África do Sul","share_pct":11.8},{"country":"Tailândia","share_pct":9.1}]'::jsonb,
     '{"América":30.9,"Ásia":32.1,"Europa":21.2,"África":15.8}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Out/2026', 'preliminary'),

    -- Combustíveis (4 períodos)
    ('combustiveis', NULL, 'Combustíveis Minerais', '2026-07', 'monthly', '2026-07-01', 218000000000, 238800000, 912.72, 17.52, 9.40,
     '[{"country":"Países Baixos","share_pct":28.4},{"country":"EAU","share_pct":21.2},{"country":"Singapura","share_pct":15.5},{"country":"Índia","share_pct":12.1},{"country":"Togo","share_pct":7.8}]'::jsonb,
     '{"Europa":33.0,"Ásia":48.8,"África":11.2,"América":7.0}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Jul/2026', 'definitive'),
    ('combustiveis', NULL, 'Combustíveis Minerais', '2026-08', 'monthly', '2026-08-01', 214500000000, 234500000, 914.61, 17.00, 8.20,
     '[{"country":"Países Baixos","share_pct":27.9},{"country":"EAU","share_pct":21.5},{"country":"Singapura","share_pct":15.8},{"country":"Índia","share_pct":12.4},{"country":"Togo","share_pct":7.6}]'::jsonb,
     '{"Europa":32.4,"Ásia":49.5,"África":11.1,"América":7.0}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Ago/2026', 'definitive'),
    ('combustiveis', NULL, 'Combustíveis Minerais', '2026-09', 'monthly', '2026-09-01', 210800000000, 230200000, 915.47, 16.51, 7.10,
     '[{"country":"Países Baixos","share_pct":27.2},{"country":"EAU","share_pct":21.9},{"country":"Singapura","share_pct":16.1},{"country":"Índia","share_pct":12.5},{"country":"Togo","share_pct":7.5}]'::jsonb,
     '{"Europa":31.8,"Ásia":50.2,"África":11.0,"América":7.0}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Set/2026', 'definitive'),
    ('combustiveis', NULL, 'Combustíveis Minerais', '2026-10', 'monthly', '2026-10-01', 207600000000, 226300000, 917.02, 16.01, 6.45,
     '[{"country":"Países Baixos","share_pct":26.8},{"country":"EAU","share_pct":22.4},{"country":"Singapura","share_pct":16.4},{"country":"Índia","share_pct":12.8},{"country":"Togo","share_pct":7.4}]'::jsonb,
     '{"Europa":31.2,"Ásia":51.0,"África":10.9,"América":6.9}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Out/2026', 'preliminary'),

    -- Produtos Químicos e Farmacêuticos (4 períodos)
    ('quimicos_farmaceuticos', NULL, 'Produtos Químicos e Farmacêuticos', '2026-07', 'monthly', '2026-07-01', 124500000000, 136400000, 912.72, 10.01, 16.20,
     '[{"country":"Índia","share_pct":29.4},{"country":"China","share_pct":24.6},{"country":"Portugal","share_pct":14.2},{"country":"África do Sul","share_pct":11.5},{"country":"França","share_pct":7.8}]'::jsonb,
     '{"Ásia":56.8,"Europa":26.4,"África":12.9,"América":3.9}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Jul/2026', 'definitive'),
    ('quimicos_farmaceuticos', NULL, 'Produtos Químicos e Farmacêuticos', '2026-08', 'monthly', '2026-08-01', 126800000000, 138600000, 914.61, 10.05, 17.50,
     '[{"country":"Índia","share_pct":29.8},{"country":"China","share_pct":24.9},{"country":"Portugal","share_pct":13.9},{"country":"África do Sul","share_pct":11.4},{"country":"França","share_pct":7.6}]'::jsonb,
     '{"Ásia":57.2,"Europa":26.1,"África":12.8,"América":3.9}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Ago/2026', 'definitive'),
    ('quimicos_farmaceuticos', NULL, 'Produtos Químicos e Farmacêuticos', '2026-09', 'monthly', '2026-09-01', 129400000000, 141300000, 915.47, 10.13, 18.90,
     '[{"country":"Índia","share_pct":30.2},{"country":"China","share_pct":25.1},{"country":"Portugal","share_pct":13.6},{"country":"África do Sul","share_pct":11.2},{"country":"França","share_pct":7.5}]'::jsonb,
     '{"Ásia":57.7,"Europa":25.8,"África":12.6,"América":3.9}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Set/2026', 'definitive'),
    ('quimicos_farmaceuticos', NULL, 'Produtos Químicos e Farmacêuticos', '2026-10', 'monthly', '2026-10-01', 132600000000, 144600000, 917.02, 10.23, 20.40,
     '[{"country":"Índia","share_pct":30.8},{"country":"China","share_pct":25.4},{"country":"Portugal","share_pct":13.4},{"country":"África do Sul","share_pct":11.0},{"country":"França","share_pct":7.3}]'::jsonb,
     '{"Ásia":58.4,"Europa":25.3,"África":12.5,"América":3.8}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Out/2026', 'preliminary'),

    -- Metais Comuns (4 períodos)
    ('metais_comuns', NULL, 'Metais Comuns', '2026-07', 'monthly', '2026-07-01', 102400000000, 112100000, 912.72, 8.23, 14.10,
     '[{"country":"China","share_pct":38.5},{"country":"Turquia","share_pct":18.4},{"country":"Portugal","share_pct":15.2},{"country":"África do Sul","share_pct":11.9},{"country":"Brasil","share_pct":6.1}]'::jsonb,
     '{"Ásia":58.2,"Europa":21.5,"África":13.1,"América":7.2}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Jul/2026', 'definitive'),
    ('metais_comuns', NULL, 'Metais Comuns', '2026-08', 'monthly', '2026-08-01', 103900000000, 113600000, 914.61, 8.24, 15.20,
     '[{"country":"China","share_pct":39.0},{"country":"Turquia","share_pct":18.2},{"country":"Portugal","share_pct":15.0},{"country":"África do Sul","share_pct":11.7},{"country":"Brasil","share_pct":6.0}]'::jsonb,
     '{"Ásia":58.8,"Europa":21.2,"África":12.9,"América":7.1}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Ago/2026', 'definitive'),
    ('metais_comuns', NULL, 'Metais Comuns', '2026-09', 'monthly', '2026-09-01', 105200000000, 114900000, 915.47, 8.24, 16.00,
     '[{"country":"China","share_pct":39.6},{"country":"Turquia","share_pct":18.0},{"country":"Portugal","share_pct":14.7},{"country":"África do Sul","share_pct":11.5},{"country":"Brasil","share_pct":5.9}]'::jsonb,
     '{"Ásia":59.2,"Europa":20.9,"África":12.8,"América":7.1}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Set/2026', 'definitive'),
    ('metais_comuns', NULL, 'Metais Comuns', '2026-10', 'monthly', '2026-10-01', 107100000000, 116790000, 917.02, 8.26, 17.30,
     '[{"country":"China","share_pct":40.4},{"country":"Turquia","share_pct":17.9},{"country":"Portugal","share_pct":14.5},{"country":"África do Sul","share_pct":11.3},{"country":"Brasil","share_pct":5.8}]'::jsonb,
     '{"Ásia":59.8,"Europa":20.5,"África":12.7,"América":7.0}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Out/2026', 'preliminary'),

    -- Material de Transporte (4 períodos)
    ('veiculos_transporte', NULL, 'Material de Transporte', '2026-07', 'monthly', '2026-07-01', 132000000000, 144600000, 912.72, 10.61, 11.20,
     '[{"country":"China","share_pct":31.4},{"country":"Japão","share_pct":19.2},{"country":"África do Sul","share_pct":14.5},{"country":"EAU","share_pct":12.0},{"country":"Portugal","share_pct":7.9}]'::jsonb,
     '{"Ásia":63.8,"África":16.2,"Europa":13.4,"América":6.6}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Jul/2026', 'definitive'),
    ('veiculos_transporte', NULL, 'Material de Transporte', '2026-08', 'monthly', '2026-08-01', 133500000000, 145900000, 914.61, 10.58, 12.10,
     '[{"country":"China","share_pct":32.0},{"country":"Japão","share_pct":18.9},{"country":"África do Sul","share_pct":14.3},{"country":"EAU","share_pct":12.1},{"country":"Portugal","share_pct":7.8}]'::jsonb,
     '{"Ásia":64.2,"África":16.0,"Europa":13.2,"América":6.6}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Ago/2026', 'definitive'),
    ('veiculos_transporte', NULL, 'Material de Transporte', '2026-09', 'monthly', '2026-09-01', 134900000000, 147300000, 915.47, 10.56, 12.90,
     '[{"country":"China","share_pct":32.6},{"country":"Japão","share_pct":18.6},{"country":"África do Sul","share_pct":14.1},{"country":"EAU","share_pct":12.2},{"country":"Portugal","share_pct":7.7}]'::jsonb,
     '{"Ásia":64.6,"África":15.8,"Europa":13.0,"América":6.6}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Set/2026', 'definitive'),
    ('veiculos_transporte', NULL, 'Material de Transporte', '2026-10', 'monthly', '2026-10-01', 136400000000, 148700000, 917.02, 10.52, 13.75,
     '[{"country":"China","share_pct":33.1},{"country":"Japão","share_pct":18.4},{"country":"África do Sul","share_pct":13.9},{"country":"EAU","share_pct":12.4},{"country":"Portugal","share_pct":7.5}]'::jsonb,
     '{"Ásia":65.0,"África":15.6,"Europa":12.9,"América":6.5}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Out/2026', 'preliminary'),

    -- Materiais de Construção (4 períodos)
    ('materiais_construcao', NULL, 'Materiais de Construção', '2026-07', 'monthly', '2026-07-01', 76500000000, 83800000, 912.72, 6.15, 10.50,
     '[{"country":"China","share_pct":34.0},{"country":"Portugal","share_pct":24.1},{"country":"Espanha","share_pct":12.4},{"country":"Turquia","share_pct":10.8},{"country":"África do Sul","share_pct":8.2}]'::jsonb,
     '{"Ásia":46.2,"Europa":39.5,"África":9.8,"América":4.5}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Jul/2026', 'definitive'),
    ('materiais_construcao', NULL, 'Materiais de Construção', '2026-08', 'monthly', '2026-08-01', 77800000000, 85000000, 914.61, 6.17, 11.40,
     '[{"country":"China","share_pct":34.4},{"country":"Portugal","share_pct":23.8},{"country":"Espanha","share_pct":12.3},{"country":"Turquia","share_pct":10.9},{"country":"África do Sul","share_pct":8.1}]'::jsonb,
     '{"Ásia":46.8,"Europa":39.0,"África":9.7,"América":4.5}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Ago/2026', 'definitive'),
    ('materiais_construcao', NULL, 'Materiais de Construção', '2026-09', 'monthly', '2026-09-01', 78900000000, 86100000, 915.47, 6.18, 12.10,
     '[{"country":"China","share_pct":34.9},{"country":"Portugal","share_pct":23.4},{"country":"Espanha","share_pct":12.1},{"country":"Turquia","share_pct":11.0},{"country":"África do Sul","share_pct":8.0}]'::jsonb,
     '{"Ásia":47.3,"Europa":38.6,"África":9.6,"América":4.5}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Set/2026', 'definitive'),
    ('materiais_construcao', NULL, 'Materiais de Construção', '2026-10', 'monthly', '2026-10-01', 80400000000, 87670000, 917.02, 6.20, 13.05,
     '[{"country":"China","share_pct":35.2},{"country":"Portugal","share_pct":23.1},{"country":"Espanha","share_pct":12.0},{"country":"Turquia","share_pct":11.2},{"country":"África do Sul","share_pct":7.9}]'::jsonb,
     '{"Ásia":47.8,"Europa":38.2,"África":9.5,"América":4.5}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Out/2026', 'preliminary'),

    -- Têxteis e Vestuário (4 períodos - concentração China > 50%)
    ('texteis_vestuario', NULL, 'Têxteis e Vestuário', '2026-07', 'monthly', '2026-07-01', 59200000000, 64800000, 912.72, 4.76, 15.80,
     '[{"country":"China","share_pct":51.2},{"country":"Índia","share_pct":14.5},{"country":"EAU","share_pct":10.4},{"country":"Turquia","share_pct":8.2},{"country":"Portugal","share_pct":5.4}]'::jsonb,
     '{"Ásia":78.4,"Europa":11.6,"África":6.2,"América":3.8}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Jul/2026', 'definitive'),
    ('texteis_vestuario', NULL, 'Têxteis e Vestuário', '2026-08', 'monthly', '2026-08-01', 60300000000, 65900000, 914.61, 4.78, 16.90,
     '[{"country":"China","share_pct":51.8},{"country":"Índia","share_pct":14.3},{"country":"EAU","share_pct":10.2},{"country":"Turquia","share_pct":8.1},{"country":"Portugal","share_pct":5.3}]'::jsonb,
     '{"Ásia":78.8,"Europa":11.4,"África":6.1,"América":3.7}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Ago/2026', 'definitive'),
    ('texteis_vestuario', NULL, 'Têxteis e Vestuário', '2026-09', 'monthly', '2026-09-01', 61400000000, 67000000, 915.47, 4.81, 18.20,
     '[{"country":"China","share_pct":52.4},{"country":"Índia","share_pct":14.1},{"country":"EAU","share_pct":10.1},{"country":"Turquia","share_pct":8.0},{"country":"Portugal","share_pct":5.2}]'::jsonb,
     '{"Ásia":79.2,"Europa":11.1,"África":6.0,"América":3.7}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Set/2026', 'definitive'),
    ('texteis_vestuario', NULL, 'Têxteis e Vestuário', '2026-10', 'monthly', '2026-10-01', 62800000000, 68480000, 917.02, 4.84, 19.60,
     '[{"country":"China","share_pct":53.0},{"country":"Índia","share_pct":13.9},{"country":"EAU","share_pct":10.0},{"country":"Turquia","share_pct":7.9},{"country":"Portugal","share_pct":5.0}]'::jsonb,
     '{"Ásia":79.6,"Europa":10.8,"África":5.9,"América":3.7}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Out/2026', 'preliminary'),

    -- Madeira, Papel e Embalagens (4 períodos - gargalo agroindustrial)
    ('madeira_papel', NULL, 'Madeira, Papel e Embalagens', '2026-07', 'monthly', '2026-07-01', 49800000000, 54500000, 912.72, 4.00, 17.50,
     '[{"country":"África do Sul","share_pct":26.4},{"country":"China","share_pct":24.2},{"country":"Portugal","share_pct":18.6},{"country":"Brasil","share_pct":12.1},{"country":"Finlândia","share_pct":6.8}]'::jsonb,
     '{"Europa":29.2,"Ásia":28.4,"África":27.8,"América":14.6}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Jul/2026', 'definitive'),
    ('madeira_papel', NULL, 'Madeira, Papel e Embalagens', '2026-08', 'monthly', '2026-08-01', 51100000000, 55800000, 914.61, 4.05, 19.10,
     '[{"country":"África do Sul","share_pct":26.1},{"country":"China","share_pct":24.6},{"country":"Portugal","share_pct":18.4},{"country":"Brasil","share_pct":12.2},{"country":"Finlândia","share_pct":6.7}]'::jsonb,
     '{"Europa":29.0,"Ásia":28.9,"África":27.5,"América":14.6}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Ago/2026', 'definitive'),
    ('madeira_papel', NULL, 'Madeira, Papel e Embalagens', '2026-09', 'monthly', '2026-09-01', 52600000000, 57400000, 915.47, 4.12, 21.00,
     '[{"country":"África do Sul","share_pct":25.8},{"country":"China","share_pct":25.0},{"country":"Portugal","share_pct":18.1},{"country":"Brasil","share_pct":12.4},{"country":"Finlândia","share_pct":6.6}]'::jsonb,
     '{"Europa":28.7,"Ásia":29.4,"África":27.2,"América":14.7}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Set/2026', 'definitive'),
    ('madeira_papel', NULL, 'Madeira, Papel e Embalagens', '2026-10', 'monthly', '2026-10-01', 54100000000, 58990000, 917.02, 4.17, 22.80,
     '[{"country":"África do Sul","share_pct":25.5},{"country":"China","share_pct":25.4},{"country":"Portugal","share_pct":17.9},{"country":"Brasil","share_pct":12.6},{"country":"Finlândia","share_pct":6.5}]'::jsonb,
     '{"Ásia":29.8,"Europa":28.4,"África":27.0,"América":14.8}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Out/2026', 'preliminary'),

    -- Outros Bens de Consumo (4 períodos)
    ('outros_consumo', NULL, 'Outros Bens de Consumo', '2026-07', 'monthly', '2026-07-01', 77100000000, 84400000, 912.72, 6.20, 8.90,
     '[{"country":"China","share_pct":36.2},{"country":"Portugal","share_pct":18.4},{"country":"EAU","share_pct":12.5},{"country":"Brasil","share_pct":8.9},{"country":"África do Sul","share_pct":7.6}]'::jsonb,
     '{"Ásia":52.4,"Europa":25.6,"América":11.8,"África":10.2}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Jul/2026', 'definitive'),
    ('outros_consumo', NULL, 'Outros Bens de Consumo', '2026-08', 'monthly', '2026-08-01', 78200000000, 85500000, 914.61, 6.20, 9.60,
     '[{"country":"China","share_pct":36.6},{"country":"Portugal","share_pct":18.1},{"country":"EAU","share_pct":12.6},{"country":"Brasil","share_pct":8.8},{"country":"África do Sul","share_pct":7.5}]'::jsonb,
     '{"Ásia":52.9,"Europa":25.3,"América":11.7,"África":10.1}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Ago/2026', 'definitive'),
    ('outros_consumo', NULL, 'Outros Bens de Consumo', '2026-09', 'monthly', '2026-09-01', 79400000000, 86700000, 915.47, 6.22, 10.20,
     '[{"country":"China","share_pct":37.0},{"country":"Portugal","share_pct":17.9},{"country":"EAU","share_pct":12.7},{"country":"Brasil","share_pct":8.7},{"country":"África do Sul","share_pct":7.4}]'::jsonb,
     '{"Ásia":53.3,"Europa":25.0,"América":11.6,"África":10.1}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Set/2026', 'definitive'),
    ('outros_consumo', NULL, 'Outros Bens de Consumo', '2026-10', 'monthly', '2026-10-01', 80800000000, 88110000, 917.02, 6.23, 10.95,
     '[{"country":"China","share_pct":37.4},{"country":"Portugal","share_pct":17.6},{"country":"EAU","share_pct":12.8},{"country":"Brasil","share_pct":8.6},{"country":"África do Sul","share_pct":7.3}]'::jsonb,
     '{"Ásia":53.7,"Europa":24.7,"América":11.6,"África":10.0}'::jsonb, 'INE', 'Folha de Informação Rápida INE - Out/2026', 'preliminary')
ON CONFLICT DO NOTHING;
