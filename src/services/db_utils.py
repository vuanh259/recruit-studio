from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from fastapi import HTTPException
from psycopg2.extras import RealDictCursor


@contextmanager
def transaction(conn) -> Iterator[Any]:
    """Run one short transaction without taking ownership of the connection."""
    try:
        with conn.cursor() as cur:
            yield cur
        conn.commit()
    except BaseException:
        rollback_quietly(conn)
        raise


def rollback_quietly(conn) -> None:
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
