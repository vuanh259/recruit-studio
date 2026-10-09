import logging
from collections.abc import Generator
from contextlib import contextmanager
from threading import Lock

from fastapi import HTTPException
from psycopg2 import Error, InterfaceError, OperationalError
from psycopg2.pool import PoolError, ThreadedConnectionPool

from src.core.config import settings

logger = logging.getLogger(__name__)
_pool = None
_pool_lock = Lock()


def get_connection_pool():
    global _pool
    with _pool_lock:
        if _pool is None:
            _pool = ThreadedConnectionPool(
                1, settings.DATABASE_POOL_MAX_CONNECTIONS,
                dsn=settings.DATABASE_URL, connect_timeout=15,
            )
        return _pool


def close_connection_pool():
    global _pool
    with _pool_lock:
        if _pool is not None:
            _pool.closeall()
            _pool = None


class WorkspaceNotReadyError(RuntimeError):
    pass


def select_workspace(conn, schema=None, *, require_ready=True):
    """Never fall back to public tables belonging to a different application."""
    schema = schema or settings.DATABASE_SCHEMA
    with conn.cursor() as cur:
        quoted_schema = '"' + schema.replace('"', '""') + '"'
        cur.execute(
            "SELECT to_regnamespace(%s), to_regclass(%s), set_config('search_path', %s, false)",
            (schema, f'{quoted_schema}.schema_migrations', f'{quoted_schema}, pg_catalog'),
        )
        namespace, ledger, _path = cur.fetchone()
        if namespace is None:
            raise WorkspaceNotReadyError("Workspace chưa được khởi tạo. Chạy python -m scripts.migrate trước.")
        if require_ready:
            if ledger is None:
                raise WorkspaceNotReadyError("Workspace chưa được khởi tạo. Chạy python -m scripts.migrate trước.")
            cur.execute("SELECT 1 FROM schema_migrations WHERE name='009_account_auth.sql'")
            if cur.fetchone() is None:
                raise WorkspaceNotReadyError("Workspace chưa cập nhật tài khoản. Chạy python -m scripts.migrate trước.")


@contextmanager
def workspace_connection():
    """Lease an exclusive connection; commit/rollback before returning it."""
    pool = get_connection_pool()
    try:
        conn = pool.getconn()
    except PoolError as exc:
        raise OperationalError("Database connection pool is busy") from exc
    discard = False
    try:
        with conn:
            select_workspace(conn)
            yield conn
    except (OperationalError, InterfaceError):
        discard = True
        raise
    finally:
        pool.putconn(conn, close=discard or bool(conn.closed))


def get_db() -> Generator:
    if not settings.DATABASE_URL:
        raise HTTPException(503, "DATABASE_URL is not configured")
    try:
        with workspace_connection() as conn:
            yield conn
    except (OperationalError, InterfaceError) as exc:
        logger.exception("Database unavailable (sqlstate=%s)", exc.pgcode)
        raise HTTPException(503, "Database is unavailable") from exc
    except WorkspaceNotReadyError as exc:
        raise HTTPException(503, str(exc)) from exc
    except Error as exc:
        logger.exception("Database operation failed (sqlstate=%s)", exc.pgcode)
        raise HTTPException(503, "Database operation failed; check server logs") from exc
