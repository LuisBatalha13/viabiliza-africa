-- Migration 067: ViabilizA+ Markets Módulo Independente (Mensalidades + Passes 24h/48h/72h/7d)
-- & Actualização Completa BODIVA (7 Acções + Curva Soberana BT / OT-NR / OT-ME).

-- 1. Alargar coluna billing_cycle e CHECK em subscription_payments para suportar mensalidades e passes curtos
ALTER TABLE public.subscription_payments
    ALTER COLUMN billing_cycle TYPE VARCHAR(16);

ALTER TABLE public.subscription_payments
    DROP CONSTRAINT IF EXISTS subscription_payments_billing_cycle_check;

ALTER TABLE public.subscription_payments
    ADD CONSTRAINT subscription_payments_billing_cycle_check
    CHECK (
        billing_cycle IN (
            'monthly',
            'yearly',
            'quarterly',
            'semiannual',
            'pass_24h',
            'pass_48h',
            'pass_72h',
            'pass_7d'
        )
    );

-- 2. Inserir / Actualizar os 2 planos independentes do Terminal ViabilizA+ Markets
INSERT INTO public.subscription_plans (
    code,
    name,
    description,
    price_monthly,
    price_yearly,
    currency,
    max_projects,
    max_users,
    max_monte_carlo_iterations,
    display_order,
    is_active,
    features
)
VALUES
(
    'markets_investor',
    'ViabilizA+ Markets Investidor',
    'Acesso independente ao terminal BODIVA (7 acções), dívida pública OT-NR e 10 bolsas africanas com passes 24h–7d ou mensalidade.',
    35.00,
    320.00,
    'AOA',
    1,
    1,
    1000,
    7,
    true,
    '{
      "plan_tier": "markets",
      "emoji": "📊",
      "popular": false,
      "hidden_from_pricing": true,
      "contact_only": false,
      "markets_terminal": true,
      "markets_full_access": true,
      "markets_institutional": false,
      "aeo_simulator_and_export": false,
      "ipo_valuation_module": false,
      "billing_periods": ["pass_24h","pass_48h","pass_72h","pass_7d","monthly","semiannual","yearly"],
      "price_pass_24h_aoa": 5000,
      "reference_pass_24h_aoa": 6250,
      "price_pass_48h_aoa": 8000,
      "reference_pass_48h_aoa": 10000,
      "price_pass_72h_aoa": 11000,
      "reference_pass_72h_aoa": 13750,
      "price_pass_7d_aoa": 18000,
      "reference_pass_7d_aoa": 22500,
      "price_monthly_aoa": 35000,
      "reference_monthly_aoa": 43750,
      "price_semiannual_aoa": 180000,
      "reference_semiannual_aoa": 225000,
      "price_yearly_aoa": 320000,
      "reference_yearly_aoa": 400000,
      "support_sla": "Email (24h)"
    }'::jsonb
),
(
    'markets_institutional',
    'ViabilizA+ Markets Institucional',
    'Terminal profissional multi-utilizador (10 lugares) com Observatório AEO, simulador macro, importação BODIVA e exportações PDF.',
    350.00,
    3300.00,
    'AOA',
    3,
    10,
    10000,
    8,
    true,
    '{
      "plan_tier": "markets",
      "emoji": "🏦",
      "popular": true,
      "hidden_from_pricing": true,
      "contact_only": false,
      "markets_terminal": true,
      "markets_full_access": true,
      "markets_institutional": true,
      "aeo_simulator_and_export": true,
      "bank_api": true,
      "public_ppp_cba": true,
      "ipo_valuation_module": false,
      "billing_periods": ["pass_24h","pass_48h","pass_72h","pass_7d","monthly","semiannual","yearly"],
      "price_pass_24h_aoa": 65000,
      "reference_pass_24h_aoa": 81250,
      "price_pass_48h_aoa": 105000,
      "reference_pass_48h_aoa": 131250,
      "price_pass_72h_aoa": 140000,
      "reference_pass_72h_aoa": 175000,
      "price_pass_7d_aoa": 220000,
      "reference_pass_7d_aoa": 275000,
      "price_monthly_aoa": 350000,
      "reference_monthly_aoa": 437500,
      "price_semiannual_aoa": 1850000,
      "reference_semiannual_aoa": 2312500,
      "price_yearly_aoa": 3300000,
      "reference_yearly_aoa": 4125000,
      "support_sla": "Dedicado (4h)"
    }'::jsonb
)
ON CONFLICT (code) DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description,
    price_monthly = EXCLUDED.price_monthly,
    price_yearly = EXCLUDED.price_yearly,
    max_projects = EXCLUDED.max_projects,
    max_users = EXCLUDED.max_users,
    display_order = EXCLUDED.display_order,
    is_active = true,
    features = public.subscription_plans.features || EXCLUDED.features,
    updated_at = NOW();

-- 3. Actualizar cotações BODIVA baseline nas tabelas existentes (o repositório preenche as novas cotadas automaticamente)
UPDATE public.market_companies SET latest_price = 91000.0, prev_close = 91000.0, change_pct = 0.0, market_cap = 1769950000000.0, quote_updated_at = NOW() WHERE ticker = 'BAIAAAAA';
UPDATE public.market_companies SET latest_price = 100000.0, prev_close = 100000.0, change_pct = 0.0, market_cap = 1500000000000.0, quote_updated_at = NOW() WHERE ticker = 'BFAAAAAA';
UPDATE public.market_companies SET latest_price = 25990.0, prev_close = 23000.0, change_pct = 13.0, market_cap = 259900000000.0, quote_updated_at = NOW() WHERE ticker = 'ENSAAAAA';
UPDATE public.market_companies SET latest_price = 100050.0, prev_close = 101900.0, change_pct = -1.82, market_cap = 300150000000.0, quote_updated_at = NOW() WHERE ticker = 'BDVAAAAA';
