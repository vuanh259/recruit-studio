from collections.abc import Generator

from src.core.config import settings


def get_db() -> Generator:
    import psycopg2

    conn = psycopg2.connect(settings.DATABASE_URL)
    try:
        yield conn
    finally:
        conn.close()
