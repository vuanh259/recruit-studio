import logging
from collections.abc import Generator
from contextlib import contextmanager

from fastapi import HTTPException
from psycopg2 import Error, OperationalError, sql

from src.core.config import settings

logger = logging.getLogger(__name__)


class WorkspaceNotReadyError(RuntimeError):
    pass


def select_workspace(conn, schema=None, *, require_ready=True):
    """Never fall back to public tables belonging to a different application."""
    schema = schema or settings.DATABASE_SCHEMA
    with conn.cursor() as cur:
        cur.execute("SELECT to_regnamespace(%s)", (schema,))
        if cur.fetchone()[0] is None:
            raise WorkspaceNotReadyError("Workspace chưa được khởi tạo. Chạy python -m scripts.migrate trước.")
        cur.execute(sql.SQL("SET search_path TO {}, pg_catalog").format(sql.Identifier(schema)))
        if require_ready:
            cur.execute("SELECT to_regclass(%s)", (f"{schema}.schema_migrations",))
            if cur.fetchone()[0] is None:
                raise WorkspaceNotReadyError("Workspace chưa được khởi tạo. Chạy python -m scripts.migrate trước.")
            cur.execute("SELECT 1 FROM schema_migrations WHERE name='009_account_auth.sql'")
            if cur.fetchone() is None:
                raise WorkspaceNotReadyError("Workspace chưa cập nhật tài khoản. Chạy python -m scripts.migrate trước.")


@contextmanager
def workspace_connection():
    """Open an isolated workspace connection for background or batch work."""
    import psycopg2

    conn = psycopg2.connect(settings.DATABASE_URL, connect_timeout=15)
    try:
        with conn:
            select_workspace(conn)
            yield conn
    finally:
        conn.close()


def get_db() -> Generator:
    if not settings.DATABASE_URL:
        raise HTTPException(503, "DATABASE_URL is not configured")
    try:
        with workspace_connection() as conn:
            yield conn
    except OperationalError as exc:
        logger.exception("Database unavailable (sqlstate=%s)", exc.pgcode)
        raise HTTPException(503, "Database is unavailable") from exc
    except WorkspaceNotReadyError as exc:
        raise HTTPException(503, str(exc)) from exc
    except Error as exc:
        logger.exception("Database operation failed (sqlstate=%s)", exc.pgcode)
        raise HTTPException(503, "Database operation failed; check server logs") from exc
