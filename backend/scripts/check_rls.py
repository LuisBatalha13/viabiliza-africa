import os
import sys
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding='utf-8')
load_dotenv()
db_url = os.getenv("DATABASE_URL")

try:
    import psycopg2
    conn = psycopg2.connect(db_url)
    cur = conn.cursor()
    
    cur.execute("""
        SELECT 
            schemaname, 
            tablename, 
            rowsecurity 
        FROM pg_tables 
        WHERE schemaname = 'public'
        ORDER BY tablename;
    """)
    rows = cur.fetchall()
    
    print("\n--- TABLES IN PUBLIC SCHEMA AND RLS STATUS ---")
    disabled_tables = []
    enabled_tables = []
    for schema, table, rls in rows:
        if not rls:
            disabled_tables.append(table)
            print(f"[VULNERABLE] {table}: RLS DISABLED")
        else:
            enabled_tables.append(table)
            print(f"[SECURE]     {table}: RLS ENABLED")
            
    print(f"\nTotal tables: {len(rows)}")
    print(f"Tables with RLS enabled: {len(enabled_tables)}")
    print(f"Tables with RLS DISABLED: {len(disabled_tables)}")
    
    cur.close()
    conn.close()
except Exception as e:
    print("Error:", e)
