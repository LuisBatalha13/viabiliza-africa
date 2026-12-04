-- Migration 050: Blindagem RLS (TO service_role exclusivo) nas tabelas 044–049 + Quotas mensais API Gateway

-- 1. Restringir todas as políticas das tabelas 044–049 estritamente a `service_role` e revogar acesso anon/authenticated directo via PostgREST
DO $$
DECLARE
    tbl TEXT;
    pol TEXT;
    existing_pol RECORD;
    pairs CONSTANT TEXT[][] := ARRAY[
        ARRAY['office_client_companies', 'service_role_office_client_companies'],
        ARRAY['ipo_mandates', 'service_role_ipo_mandates'],
        ARRAY['ipo_dataroom_files', 'service_role_ipo_dataroom_files'],
        ARRAY['fx_rates', 'service_role_fx_rates'],
        ARRAY['market_companies', 'service_role_market_companies'],
        ARRAY['market_sovereign_yields', 'service_role_market_sovereign_yields'],
        ARRAY['aeo_country_profiles', 'service_role_aeo_country_profiles'],
        ARRAY['aeo_regulatory_alerts', 'service_role_aeo_regulatory_alerts'],
        ARRAY['cost_products', 'service_role_cost_products'],
        ARRAY['cost_market_prices', 'service_role_cost_market_prices'],
        ARRAY['cost_price_history', 'service_role_cost_price_history'],
        ARRAY['connect_normalized_feeds', 'service_role_connect_feeds'],
        ARRAY['connect_api_keys', 'service_role_connect_api_keys']
    ];
    i INT;
BEGIN
    FOR i IN 1 .. array_length(pairs, 1) LOOP
        tbl := pairs[i][1];
        pol := pairs[i][2];
        IF to_regclass('public.' || tbl) IS NOT NULL THEN
            EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', tbl);
            EXECUTE format('REVOKE ALL ON TABLE public.%I FROM anon, authenticated', tbl);
            FOR existing_pol IN
                SELECT policyname FROM pg_policies WHERE schemaname = 'public' AND tablename = tbl
            LOOP
                EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', existing_pol.policyname, tbl);
            END LOOP;
            EXECUTE format(
                'CREATE POLICY %I ON public.%I FOR ALL TO service_role USING (true) WITH CHECK (true)',
                pol, tbl
            );
        END IF;
    END LOOP;
END $$;

-- 2. Quotas mensais por chave na tabela connect_api_keys (Pay-per-call / Plan Enforcement)
ALTER TABLE public.connect_api_keys
    ADD COLUMN IF NOT EXISTS monthly_quota INTEGER NOT NULL DEFAULT 100;

ALTER TABLE public.connect_api_keys
    ADD COLUMN IF NOT EXISTS quota_period_ym VARCHAR(7) NOT NULL DEFAULT TO_CHAR(NOW() AT TIME ZONE 'UTC', 'YYYY-MM');

UPDATE public.connect_api_keys
SET quota_period_ym = TO_CHAR(NOW() AT TIME ZONE 'UTC', 'YYYY-MM')
WHERE quota_period_ym IS NULL OR quota_period_ym = '';
