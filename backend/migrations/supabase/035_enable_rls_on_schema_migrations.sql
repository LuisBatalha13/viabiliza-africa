-- Segurança Supabase: Habilitar RLS e revogar acesso público à tabela de controle de migrations
-- Corrige a vulnerabilidade crítica reportada pelo Supabase Security Advisor (rls_disabled_in_public)

ALTER TABLE IF EXISTS public._schema_migrations ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public._schema_migrations FROM anon, authenticated;
GRANT ALL ON public._schema_migrations TO postgres, service_role;
