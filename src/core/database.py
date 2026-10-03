from collections.abc import Generator

from fastapi import HTTPException
from psycopg2 import Error, OperationalError

from src.core.config import settings


def get_db() -> Generator:
    import psycopg2

    if not settings.DATABASE_URL:
        raise HTTPException(503, "DATABASE_URL is not configured")
    try:
        conn = psycopg2.connect(settings.DATABASE_URL, connect_timeout=15)
    except OperationalError as exc:
        raise HTTPException(503, "Database is unavailable") from exc
    try:
        with conn:
            yield conn
    except Error as exc:
        raise HTTPException(503, "Database operation failed; check migrations and server logs") from exc
    finally:
        conn.close()
