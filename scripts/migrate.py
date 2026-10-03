"""Apply checksummed SQL migrations: python -m scripts.migrate."""

import hashlib
from pathlib import Path

import psycopg2

from src.core.config import settings

MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"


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
                        if row[0] != checksum:
                            raise ValueError(f"Applied migration changed: {path.name}")
                        continue
                    # Deliberately no IF NOT EXISTS on business tables: never silently
                    # accept a pre-existing, incompatible schema as migrated.
                    cur.execute(content)
                    cur.execute(
                        "INSERT INTO schema_migrations (name, checksum) VALUES (%s, %s)",
                        (path.name, checksum),
                    )
        print("Database migrations are up to date.")
    finally:
        conn.close()


if __name__ == "__main__":
    migrate(settings.DATABASE_URL)
