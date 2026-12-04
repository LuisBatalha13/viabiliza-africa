-- Migration 054: Blindagem completa de RLS e privilégios nas tabelas legacy do schema public
-- Substitui todas as políticas criadas sem "TO service_role" (que o PostgreSQL aplicava a "public"/anon)
-- e revoga permissões de acesso direto a anon e authenticated em todas as tabelas de aplicação.

DO $$
DECLARE
    tbl RECORD;
    pol RECORD;
BEGIN
    -- 1. Garantir RLS activo e revogar acesso directo de anon/authenticated em TODAS as tabelas public
    FOR tbl IN
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'public'
    LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY;', tbl.tablename);
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM anon, authenticated;', tbl.tablename);
    END LOOP;

    -- 2. Converter todas as políticas legacy com role = {public} para TO service_role
    FOR pol IN
        SELECT tablename, policyname
        FROM pg_policies
        WHERE schemaname = 'public'
          AND 'public' = ANY(roles)
    LOOP
        EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I;', pol.policyname, pol.tablename);
        EXECUTE format(
            'CREATE POLICY %I ON public.%I FOR ALL TO service_role USING (true) WITH CHECK (true);',
            pol.policyname,
            pol.tablename
        );
    END LOOP;

    -- 3. Garantir política explícita TO service_role nas tabelas que estavam sem política
    FOR tbl IN
        SELECT c.relname AS tablename
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public'
          AND c.relkind = 'r'
          AND NOT EXISTS (
              SELECT 1 FROM pg_policies p
              WHERE p.schemaname = 'public' AND p.tablename = c.relname
          )
    LOOP
        EXECUTE format(
            'CREATE POLICY %I ON public.%I FOR ALL TO service_role USING (true) WITH CHECK (true);',
            'service_role_' || tbl.tablename,
            tbl.tablename
        );
    END LOOP;
END $$;
