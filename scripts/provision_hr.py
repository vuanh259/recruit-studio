"""Provision the single-organization development HR account; token comes from .env."""

import psycopg2

from src.core.config import settings


def main():
    if not settings.HR_API_TOKEN or len(settings.HR_API_TOKEN) < 32:
        raise ValueError("Configure HR_API_TOKEN with at least 32 random characters first")
    conn = psycopg2.connect(settings.DATABASE_URL)
    try:
        with conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users(auth_subject,role) VALUES (%s,'RECRUITER') ON CONFLICT(auth_subject) DO NOTHING",
                (settings.HR_AUTH_SUBJECT,),
            )
        print("HR account provisioned. Use the configured Bearer token; it is never printed here.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
