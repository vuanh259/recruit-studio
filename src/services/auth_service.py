import hashlib
import os
import secrets
from datetime import UTC, datetime, timedelta

ITERATIONS = 100_000


def hash_password(password: str) -> str:
    """Hash password using standard NIST-recommended PBKDF2-HMAC-SHA256."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(password: str, hashed_password: str) -> bool:
    """Verify password against stored PBKDF2 hash using constant-time comparison."""
    try:
        parts = hashed_password.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
            return False
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected_dk = bytes.fromhex(parts[3])
        actual_dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return secrets.compare_digest(actual_dk, expected_dk)
    except Exception:
        return False


def create_session(conn, user_id: str, duration_days: int = 30) -> str:
    """Create a persistent user session in user_sessions table and return the raw token."""
    raw_token = "rs_" + secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    expires_at = datetime.now(UTC) + timedelta(days=duration_days)
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO user_sessions (user_id, token_hash, expires_at) VALUES (%s, %s, %s)",
            (user_id, token_hash, expires_at),
        )
    conn.commit()
    return raw_token


def verify_session(conn, token: str) -> dict | None:
    """Verify raw session token and return user dictionary if valid and unexpired."""
    if not token or not token.startswith("rs_"):
        return None
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT u.id, u.email, u.full_name, u.role, u.avatar_url, u.auth_provider, u.is_active,
                   u.org_id, o.name AS org_name
            FROM user_sessions s
            JOIN users u ON u.id = s.user_id
            LEFT JOIN organizations o ON o.id = u.org_id
            WHERE s.token_hash = %s AND s.expires_at > now() AND u.is_active = true
            """,
            (token_hash,),
        )
        row = cur.fetchone()
        if not row:
            return None
        return {
            "id": str(row[0]),
            "email": row[1] or "",
            "full_name": row[2] or "Recruiter",
            "role": row[3],
            "avatar_url": row[4] or "",
            "auth_provider": row[5],
            "org_id": str(row[7]) if row[7] else None,
            "org_name": row[8] or "Default Workspace",
        }


def delete_session(conn, token: str) -> bool:
    """Revoke/delete an active session."""
    if not token or not token.startswith("rs_"):
        return False
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with conn.cursor() as cur:
        cur.execute("DELETE FROM user_sessions WHERE token_hash = %s", (token_hash,))
    conn.commit()
    return True


def verify_google_id_token(credential: str, client_id: str | None = None) -> dict | None:
    """Verify Google OAuth2 ID Token using Google Auth library."""
    from src.core.config import settings

    audience = (client_id or settings.GOOGLE_CLIENT_ID).strip()
    if not audience:
        return None
    from google.auth.transport import requests
    from google.oauth2 import id_token

    try:
        id_info = id_token.verify_oauth2_token(
            credential,
            requests.Request(),
            audience,
        )
        if not id_info.get("sub") or id_info.get("email_verified") is not True:
            return None
        return {
            "sub": id_info.get("sub"),
            "email": id_info.get("email"),
            "name": id_info.get("name"),
            "picture": id_info.get("picture"),
        }
    except Exception:
        return None
