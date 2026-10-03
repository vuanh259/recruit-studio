"""Create an HR Manager from a trusted server terminal."""
from getpass import getpass
from uuid import uuid4

import psycopg2

from src.api.routes.accounts import Registration
from src.core.config import settings
from src.core.database import select_workspace
from src.services.account_security import hash_password


def main():
    email = input("Manager email: ")
    name = input("Full name: ")
    password = getpass("Password (6-128 characters): ")
    if password != getpass("Confirm password: "):
        raise SystemExit("Passwords do not match.")
    try:
        account = Registration(email=email, full_name=name, password=password)
    except ValueError:
        raise SystemExit("Invalid email, name or password length.") from None
    with psycopg2.connect(settings.DATABASE_URL) as conn, conn.cursor() as cur:
        select_workspace(conn)
        cur.execute("INSERT INTO users(auth_subject,email,full_name,password_hash,role,account_status) "
                    "VALUES (%s,%s,%s,%s,'HR_MANAGER','ACTIVE') ON CONFLICT(email) DO NOTHING RETURNING id",
                    (str(uuid4()), account.email, account.full_name, hash_password(password)))
        if not cur.fetchone():
            raise SystemExit("Email already exists. Use an existing manager to approve or change its role.")
    print("HR Manager created. Sign in through /login.")


if __name__ == "__main__":
    main()
