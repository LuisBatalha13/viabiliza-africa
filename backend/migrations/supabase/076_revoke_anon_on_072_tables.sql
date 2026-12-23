-- Migration 076: Endurecimento de permissões nas 6 tabelas da migração 072 (VFTA-DQ-001)
-- Append-only após 075. Executar manualmente no Supabase SQL Editor.

REVOKE ALL ON TABLE public.data_sources FROM anon, authenticated;
REVOKE ALL ON TABLE public.data_observations_raw FROM anon, authenticated;
REVOKE ALL ON TABLE public.fx_rates_history FROM anon, authenticated;
REVOKE ALL ON TABLE public.corporate_actions FROM anon, authenticated;
REVOKE ALL ON TABLE public.exchange_calendars FROM anon, authenticated;
REVOKE ALL ON TABLE public.ivab_index_snapshots FROM anon, authenticated;
