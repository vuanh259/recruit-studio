"""Apply checksummed SQL migrations: python -m scripts.migrate."""

import hashlib
from pathlib import Path

import psycopg2

from src.core.config import settings

MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"


def migration_sql(path, content, cur):
    """Handle the known duplicate declaration without editing historical SQL."""
    if path.name == "005_document_processing_pipeline.sql":
        cur.execute("SELECT data_type, is_nullable FROM information_schema.columns "
                    "WHERE table_schema=current_schema() AND table_name='jobs' AND column_name='updated_at'")
        column = cur.fetchone()
        if column is not None:
            if column != ("timestamp with time zone", "NO"):
                raise ValueError("jobs.updated_at has an incompatible definition")
            content = content.replace(
                "ALTER TABLE jobs ADD COLUMN updated_at timestamptz NOT NULL DEFAULT now();", "", 1)
    return content


def verified_legacy_jd_migration(path, content, cur):
    """Accept only the known 006 text if its exact effect is already installed.

    Preserve the original checksum. Any changed function, trigger or migration
    still fails closed, rather than blindly rewriting migration history.
    """
    if path.name != "006_jd_processing_state.sql" or hashlib.sha256(content.encode()).hexdigest() != "69bfa82a773edab6613a23a1cf59953544724875ec491577287697b934fd6f6d":
        return False
    cur.execute(
        "SELECT p.prosrc, t.tgtype, t.tgenabled, t.tgnargs, t.tgqual, t.tgattr::text, "
        "p.prosecdef, p.proconfig, l.lanname, pg_get_function_result(p.oid) "
        "FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid "
        "JOIN pg_namespace n ON n.oid=c.relnamespace JOIN pg_proc p ON p.oid=t.tgfoid "
        "JOIN pg_language l ON l.oid=p.prolang "
        "WHERE n.nspname=current_schema() AND c.relname='jds' AND t.tgname='immutable_jds' "
        "AND p.proname='protect_jd_snapshot' AND NOT t.tgisinternal")
    row = cur.fetchone()
    return bool(row and row[0].strip() == content.split("$$")[1].strip()
                and row[1:] == (27, "O", 0, None, "", False, None, "plpgsql", "trigger"))


def migrate(dsn: str) -> None:
    if not dsn:
        raise ValueError("DATABASE_URL is required")
    conn = psycopg2.connect(dsn)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_xact_lock(104, 1)")
                cur.execute(
                    "CREATE TABLE IF NOT EXISTS schema_migrations "
                    "(name text PRIMARY KEY, checksum text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())"
                )
                for path in sorted(MIGRATIONS.glob("*.sql")):
                    content = path.read_text(encoding="utf-8")
                    checksum = hashlib.sha256(content.encode("utf-8")).hexdigest()
                    cur.execute("SELECT checksum FROM schema_migrations WHERE name = %s", (path.name,))
                    row = cur.fetchone()
                    if row:
                        if row[0] != checksum and not verified_legacy_jd_migration(path, content, cur):
                            raise ValueError(f"Applied migration changed: {path.name}")
                        continue
                    # Deliberately no IF NOT EXISTS on business tables: never silently
                    # accept a pre-existing, incompatible schema as migrated.
                    cur.execute(migration_sql(path, content, cur))
                    cur.execute(
                        "INSERT INTO schema_migrations (name, checksum) VALUES (%s, %s)",
                        (path.name, checksum),
                    )
        print("Database migrations are up to date.")
    finally:
        conn.close()


if __name__ == "__main__":
    migrate(settings.DATABASE_URL)
