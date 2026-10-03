"""Retry abandoned uploads: python -m scripts.cleanup_uploads (schedule hourly)."""

import logging

import psycopg2

from src.core.config import settings
from src.core.database import select_workspace
from src.services.upload_cleanup import cleanup_upload


def main():
    conn = psycopg2.connect(settings.DATABASE_URL)
    try:
        with conn:
            select_workspace(conn)
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT drive_file_id FROM drive_uploads WHERE state = 'PENDING' "
                    "AND created_at < now() - interval '1 hour' ORDER BY created_at LIMIT 100"
                )
                ids = [row[0] for row in cur.fetchall()]
        for file_id in ids:
            try:
                cleanup_upload(conn, file_id)
            except Exception:
                logging.exception("Cleanup failed; will retry on next run")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
