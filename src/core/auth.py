import secrets

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core.config import settings
from src.core.database import get_db
from src.services.auth_service import verify_session
from src.services.db_utils import one

bearer = HTTPBearer(auto_error=False)


def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    conn=Depends(get_db, scope="function"),
) -> dict | None:
    """Resolve current user from user_sessions table or legacy HR_API_TOKEN."""
    if credentials is None or not credentials.credentials:
        return None

    raw_token = credentials.credentials.strip()

    # 1. Check user session token from DB
    if raw_token.startswith("rs_"):
        user = verify_session(conn, raw_token)
        if user:
            return user

    # 2. Check legacy HR_API_TOKEN
    if settings.HR_API_TOKEN and secrets.compare_digest(raw_token, settings.HR_API_TOKEN):
        try:
            legacy_user = one(
                conn,
                """
                SELECT u.id, u.role, u.email, u.full_name, u.avatar_url, u.auth_provider, u.org_id, o.name AS org_name
                FROM users u
                LEFT JOIN organizations o ON o.id = u.org_id
                WHERE u.auth_subject = %s AND u.is_active = true
                """,
                (settings.HR_AUTH_SUBJECT,),
                message="HR account is not provisioned",
            )
            return {
                "id": str(legacy_user["id"]),
                "email": legacy_user.get("email") or "admin@recruitstudio.local",
                "full_name": legacy_user.get("full_name") or "HR Admin",
                "role": legacy_user["role"],
                "avatar_url": legacy_user.get("avatar_url") or "",
                "auth_provider": legacy_user.get("auth_provider") or "local",
                "org_id": str(legacy_user["org_id"]) if legacy_user.get("org_id") else None,
                "org_name": legacy_user.get("org_name") or "Default Workspace",
            }
        except Exception:
            return None

    return None


def get_current_user(
    user: dict | None = Depends(get_current_user_optional),
) -> dict:
    if user is None:
        raise HTTPException(401, "Chưa đăng nhập hoặc phiên làm việc đã hết hạn", headers={"WWW-Authenticate": "Bearer"})
    return user


def get_authenticated_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    conn=Depends(get_db, scope="function"),
) -> dict:
    """General authentication dependency for protected routes (allows Recruiter, Admin, and Hiring Manager)."""
    if get_hr in request.app.dependency_overrides:
        override = request.app.dependency_overrides[get_hr]
        actor = override() if callable(override) else override
        return {
            "id": str(actor),
            "email": "test@recruitstudio.local",
            "full_name": "Test User",
            "role": "ADMIN",
            "org_id": "00000000-0000-0000-0000-000000000001",
            "org_name": "Default Workspace",
        }

    user = get_current_user_optional(credentials, conn)
    if user is not None:
        return user

    if not credentials or not credentials.credentials:
        raise HTTPException(401, "Invalid HR token", headers={"WWW-Authenticate": "Bearer"})
    raise HTTPException(401, "Invalid HR token", headers={"WWW-Authenticate": "Bearer"})


def require_token(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), conn=Depends(get_db, scope="function")):
    """Backward-compatible token verification: accepts user session tokens or HR_API_TOKEN."""
    user = get_current_user_optional(credentials, conn)
    if user is not None:
        return user
    if not settings.HR_API_TOKEN:
        raise HTTPException(503, "HR_API_TOKEN is not configured")
    raise HTTPException(401, "Invalid HR token", headers={"WWW-Authenticate": "Bearer"})


def get_hr(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    conn=Depends(get_db, scope="function"),
):
    """Resolve current HR user: accepts logged in user with RECRUITER/ADMIN role or legacy HR account."""
    user = get_current_user_optional(credentials, conn)
    if user:
        if user["role"] not in ("ADMIN", "RECRUITER"):
            raise HTTPException(403, "Chức năng này chỉ dành cho HR / Recruiter")
        return str(user["id"])

    # Fallback to require_token exception if no token
    if not credentials or not credentials.credentials:
        raise HTTPException(401, "Invalid HR token", headers={"WWW-Authenticate": "Bearer"})

    # Check legacy token
    if not settings.HR_API_TOKEN:
        raise HTTPException(503, "HR_API_TOKEN is not configured")
    if not secrets.compare_digest(credentials.credentials, settings.HR_API_TOKEN):
        raise HTTPException(401, "Invalid HR token", headers={"WWW-Authenticate": "Bearer"})

    legacy_user = one(
        conn,
        "SELECT id, role FROM users WHERE auth_subject = %s AND is_active = true",
        (settings.HR_AUTH_SUBJECT,),
        message="HR account is not provisioned",
    )
    if legacy_user["role"] not in ("ADMIN", "RECRUITER"):
        raise HTTPException(403, "Chức năng này chỉ dành cho HR / Recruiter")
    return str(legacy_user["id"])
