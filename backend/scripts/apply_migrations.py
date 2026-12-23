"""
Aplica migrations SQL ao Supabase via conexão PostgreSQL directa.

Requer DATABASE_URL no .env (Supabase → Settings → Database → Connection string).

Uso:
    python -m scripts.apply_migrations
    python -m scripts.apply_migrations --file migrations/supabase/002_module2_projects.sql
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

load_dotenv(override=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Aplicar migrations SQL")
    parser.add_argument(
        "--file",
        default=None,
        help="Ficheiro SQL específico (por defeito aplica todos em migrations/supabase/)",
    )
    args = parser.parse_args()

    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        print(
            "Erro: DATABASE_URL não definido no .env\n"
            "Obtenha em Supabase → Settings → Database → Connection string (URI)\n"
            "Alternativa: execute o SQL manualmente no SQL Editor do Supabase.",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        import psycopg2
        from psycopg2 import errors

        conn = psycopg2.connect(database_url)
        conn.autocommit = True
    except ImportError:
        try:
            import psycopg
            from psycopg import errors

            conn = psycopg.connect(database_url, autocommit=True)
        except ImportError:
            print("Instale psycopg[binary] ou psycopg2-binary", file=sys.stderr)
            sys.exit(1)

    migrations_dir = Path(__file__).resolve().parent.parent / "migrations" / "supabase"
    if args.file:
        files = [Path(args.file)]
    else:
        files = sorted(migrations_dir.glob("*.sql"))

    if not files:
        print("Nenhuma migration encontrada.", file=sys.stderr)
        sys.exit(1)

    sys.stdout.reconfigure(encoding="utf-8")
    try:
        with conn.cursor() as cur:
            # Tabela de controle de migrations (com RLS activo para conformidade com segurança Supabase)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS public._schema_migrations (
                    name VARCHAR(255) PRIMARY KEY,
                    applied_at TIMESTAMPTZ DEFAULT NOW()
                );
                ALTER TABLE public._schema_migrations ENABLE ROW LEVEL SECURITY;
                REVOKE ALL ON public._schema_migrations FROM anon, authenticated;
                GRANT ALL ON public._schema_migrations TO postgres, service_role;
            """)

            # Verificar se a tabela users já existia para marcar a 001
            cur.execute("""
                SELECT 1 FROM information_schema.tables WHERE table_schema='public' AND table_name='users';
            """)
            if cur.fetchone():
                cur.execute("""
                    INSERT INTO public._schema_migrations (name)
                    VALUES ('001_module1_auth.sql')
                    ON CONFLICT (name) DO NOTHING;
                """)

            cur.execute("SELECT name FROM public._schema_migrations;")
            applied = {row[0] for row in cur.fetchall()}

            for sql_file in files:
                if not args.file and sql_file.name in applied:
                    print(f"  [JÁ APLICADO] {sql_file.name}")
                    continue

                print(f"A aplicar: {sql_file.name} ...")
                sql = sql_file.read_text(encoding="utf-8")
                try:
                    cur.execute(sql)
                    cur.execute(
                        "INSERT INTO public._schema_migrations (name) VALUES (%s) ON CONFLICT (name) DO NOTHING;",
                        (sql_file.name,),
                    )
                    print(f"  [OK] {sql_file.name}")
                except (errors.DuplicateObject, errors.DuplicateTable, errors.DuplicateColumn) as exc:
                    print(f"  [AVISO - Já existia objeto]: {exc}")
                    cur.execute(
                        "INSERT INTO public._schema_migrations (name) VALUES (%s) ON CONFLICT (name) DO NOTHING;",
                        (sql_file.name,),
                    )
                    print(f"  [OK - Marcado como aplicado] {sql_file.name}")

            # Recarregar schema do PostgREST
            try:
                cur.execute("NOTIFY pgrst, 'reload schema';")
            except Exception:
                pass
    finally:
        conn.close()

    print("\nTodas as migrations foram aplicadas com sucesso!")


if __name__ == "__main__":
    main()
