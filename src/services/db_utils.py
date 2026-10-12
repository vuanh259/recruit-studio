from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from fastapi import HTTPException
from psycopg2.extras import RealDictCursor

from src.core.config import settings


def set_transaction_workspace(cur):
    # Poolers may assign a different backend after commit. Set the schema in
    # every new transaction and never fall back to another application's public.
    schema = settings.DATABASE_SCHEMA.replace('"', '""')
    cur.execute(f'SET LOCAL search_path TO "{schema}", pg_catalog')


@contextmanager
def transaction(conn: Any) -> Iterator[Any]:
    """Run one short transaction without taking ownership of the connection."""
    try:
        with conn.cursor() as cur:
            set_transaction_workspace(cur)
            yield cur
        conn.commit()
    except BaseException:
        rollback_quietly(conn)
        raise


def rollback_quietly(conn: Any) -> None:
    """Release an aborted transaction while preserving the original error."""
    try:
        conn.rollback()
    except Exception:
        pass


def rows(conn, statement, args=()):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(statement, args)
        return [dict(row) for row in cur.fetchall()]


def one(conn, statement, args=(), message="Record not found"):
    result = rows(conn, statement, args)
    if not result:
        raise HTTPException(404, message)
    return result[0]


def execute(conn, statement, args=()):
    with conn.cursor() as cur:
        cur.execute(statement, args)
