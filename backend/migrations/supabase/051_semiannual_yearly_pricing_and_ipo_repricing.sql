-- Migration 051: Apenas ciclos Semestral & Anual + Preço IPO & Valuation (1.500.000 Kz / semestre)

UPDATE public.subscription_plans
SET
    price_monthly = 1500.00,
    price_yearly = 2600.00,
    features = (
        (COALESCE(features, '{}'::jsonb) - 'price_quarterly_aoa' - 'reference_quarterly_aoa')
        || '{"billing_periods":["semiannual","yearly"],"price_semiannual_aoa":1500000,"price_yearly_aoa":2600000,"reference_semiannual_aoa":1875000,"reference_yearly_aoa":3250000}'::jsonb
    ),
    updated_at = NOW()
WHERE code = 'ipo_advisory';

UPDATE public.subscription_plans
SET
    features = (
        (COALESCE(features, '{}'::jsonb) - 'price_quarterly_aoa' - 'reference_quarterly_aoa')
        || '{"billing_periods":["semiannual","yearly"]}'::jsonb
    ),
    updated_at = NOW()
WHERE code IN ('free', 'starter', 'business', 'enterprise', 'academia_institutional', 'government');
