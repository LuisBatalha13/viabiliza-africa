-- Migration 042: Completar todos os 16 Estados-Membros da SADC e respectivas moedas oficiais
-- (Adiciona ZWG, MGA, MWK, MUR, SZL, LSL, SCR, KMF às restrições de projectos e relatórios)

ALTER TABLE public.projects DROP CONSTRAINT IF EXISTS projects_currency_check;
ALTER TABLE public.projects
    ADD CONSTRAINT projects_currency_check
    CHECK (currency IN (
        'USD', 'EUR', 'AOA', 'ZAR', 'NGN', 'KES',
        'GHS', 'MZN', 'TZS', 'XOF', 'XAF',
        'EGP', 'MAD', 'ETB', 'BWP', 'NAD', 'RWF', 'UGX', 'ZMW', 'CDF',
        'ZWG', 'MGA', 'MWK', 'MUR', 'SZL', 'LSL', 'SCR', 'KMF'
    ));

ALTER TABLE public.reports DROP CONSTRAINT IF EXISTS reports_currency_check;
ALTER TABLE public.reports
    ADD CONSTRAINT reports_currency_check
    CHECK (currency IN (
        'USD', 'EUR', 'AOA', 'ZAR', 'NGN', 'KES',
        'GHS', 'MZN', 'TZS', 'XOF', 'XAF',
        'EGP', 'MAD', 'ETB', 'BWP', 'NAD', 'RWF', 'UGX', 'ZMW', 'CDF',
        'ZWG', 'MGA', 'MWK', 'MUR', 'SZL', 'LSL', 'SCR', 'KMF'
    ));
