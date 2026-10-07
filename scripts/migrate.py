"""Apply checksummed SQL migrations: python -m scripts.migrate."""

import hashlib
from pathlib import Path

import psycopg2
from psycopg2 import sql

from src.core.config import settings
from src.core.database import select_workspace

MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"


def check_account_schema(cur):
    """Reject a different account/tenant schema before changing its constraints."""
    cur.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema=current_schema() AND table_name='users' "
        "AND column_name IN ('email','full_name','password_hash','account_status','org_id')"
    )
    existing = sorted(row[0] for row in cur.fetchall())
    cur.execute("SELECT DISTINCT role FROM users WHERE role NOT IN ('ADMIN','HR_MANAGER','RECRUITER','CANDIDATE')")
    other_roles = sorted(row[0] for row in cur.fetchall())
    compatible_accounts = False
    if existing == ['email', 'full_name', 'password_hash'] and not other_roles:
        # Only reuse columns introduced by our checksummed 008 migration.
        # An unrelated account schema must still fail closed.
        cur.execute("SELECT to_regclass('schema_migrations')")
        if cur.fetchone()[0] is not None:
            cur.execute("SELECT checksum FROM schema_migrations WHERE name='008_user_accounts.sql'")
            recorded = cur.fetchone()
            expected = hashlib.sha256((MIGRATIONS / '008_user_accounts.sql').read_text(encoding='utf-8').encode()).hexdigest()
            if recorded and recorded[0] == expected:
                cur.execute(
                    "SELECT column_name, data_type, is_nullable FROM information_schema.columns "
                    "WHERE table_schema=current_schema() AND table_name='users' "
                    "AND column_name IN ('email','full_name','password_hash') ORDER BY column_name"
                )
                compatible_accounts = cur.fetchall() == [
                    ('email', 'text', 'YES'), ('full_name', 'text', 'YES'), ('password_hash', 'text', 'YES')
                ]
    if (existing and not compatible_accounts) or other_roles:
        raise ValueError(
            "009_account_auth.sql cannot be applied to this existing account schema. "
            f"Existing account columns: {', '.join(existing) or 'none'}; "
            f"other roles: {', '.join(other_roles) or 'none'}. "
            "Set DATABASE_SCHEMA to a new workspace schema (for example recruit_studio), or integrate the existing "
            "authentication and organization model first. No changes from this migration run were committed."
        )
    return compatible_accounts


def migration_sql(path, content, cur):
    """Handle the known duplicate declaration without editing historical SQL."""
    if path.name == "001_recruitment.sql":
        # pgvector lives in public; application tables never resolve through public.
        content = content.replace("CREATE EXTENSION IF NOT EXISTS vector;", "CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;")
        content = content.replace("embedding vector NOT NULL", "embedding public.vector NOT NULL")
        content = content.replace("CHECK (vector_dims(embedding)", "CHECK (public.vector_dims(embedding)")
    if path.name == "009_account_auth.sql":
        if check_account_schema(cur):
            # Keep historical files/checksums intact; 008 already created these
            # columns and a stronger case-insensitive unique email index.
            for declaration in (
                "ALTER TABLE users ADD COLUMN email text UNIQUE;",
                "ALTER TABLE users ADD COLUMN full_name text;",
                "ALTER TABLE users ADD COLUMN password_hash text;",
            ):
                content = content.replace(declaration, "", 1)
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


def migrate(dsn: str, schema: str | None = None) -> None:
    if not dsn:
        raise ValueError("DATABASE_URL is required")
    conn = psycopg2.connect(dsn)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_xact_lock(104, 1)")
                workspace_schema = schema or settings.DATABASE_SCHEMA
                cur.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(workspace_schema)))
                select_workspace(conn, workspace_schema, require_ready=False)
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
        print(f"Workspace '{workspace_schema}': database migrations are up to date.")
    finally:
        conn.close()


if __name__ == "__main__":
    migrate(settings.DATABASE_URL)
