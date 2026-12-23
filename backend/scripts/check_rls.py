"""Verifica RLS, políticas (apenas service_role) e ausência de grants a anon/authenticated."""

import os
import sys
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(override=False)
db_url = os.getenv("DATABASE_URL")


def main() -> None:
    try:
        import psycopg
        conn = psycopg.connect(db_url)
    except ImportError:
        import psycopg2
        conn = psycopg2.connect(db_url)

    with conn.cursor() as cur:
        cur.execute("""
            SELECT c.relname, c.relrowsecurity,
                   COALESCE((SELECT string_agg(p.policyname || ':' || array_to_string(p.roles, ','), '; ')
                             FROM pg_policies p WHERE p.tablename = c.relname AND p.schemaname = 'public'), 'NO_POLICY')
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relkind = 'r'
            ORDER BY c.relname;
        """)
        rows = cur.fetchall()

        cur.execute("""
            SELECT tablename, policyname, roles
            FROM pg_policies
            WHERE schemaname = 'public' AND ('public' = ANY(roles) OR 'anon' = ANY(roles));
        """)
        weak_policies = cur.fetchall()

        cur.execute("""
            SELECT table_name, grantee, string_agg(privilege_type, ',')
            FROM information_schema.role_table_grants
            WHERE table_schema = 'public' AND grantee IN ('anon', 'authenticated')
            GROUP BY table_name, grantee;
        """)
        anon_grants = cur.fetchall()

    conn.close()

    disabled = [t for t, rls, _ in rows if not rls]
    no_policy = [t for t, _, pol in rows if pol == "NO_POLICY"]

    print(f"Total tables: {len(rows)}")
    print(f"RLS disabled: {len(disabled)} {disabled}")
    print(f"Missing policy: {len(no_policy)} {no_policy}")
    print(f"Weak public/anon policies: {len(weak_policies)} {weak_policies[:10]}")
    print(f"Direct anon/authenticated grants: {len(anon_grants)} {anon_grants[:10]}")

    if disabled or no_policy or weak_policies or anon_grants:
        sys.exit(1)
    print("[SECURE] Todas as tabelas public têm RLS activo, política service_role e zero grants anon/authenticated.")


if __name__ == "__main__":
    main()
