"""One-time setup: migrate this workspace and create its first manager interactively."""
import psycopg2

from scripts.create_manager import main as create_manager
from scripts.migrate import migrate
from src.core.config import settings
from src.core.database import select_workspace


def main():
    migrate(settings.DATABASE_URL)
    with psycopg2.connect(settings.DATABASE_URL) as conn, conn.cursor() as cur:
        select_workspace(conn)
        cur.execute("SELECT 1 FROM users WHERE role IN ('ADMIN','HR_MANAGER') AND account_status='ACTIVE' "
                    "AND password_hash IS NOT NULL LIMIT 1")
        has_manager = cur.fetchone() is not None
    if not has_manager:
        print("Create your first HR Manager. Password input is hidden.")
        create_manager()
    print("Workspace ready. Start the server, then open http://127.0.0.1:8000/login")


if __name__ == "__main__":
    main()
