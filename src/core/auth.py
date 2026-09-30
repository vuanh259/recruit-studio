import secrets

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core.config import settings
from src.core.database import get_db
from src.services.db_utils import one

bearer = HTTPBearer(auto_error=False)


def require_token(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if not settings.HR_API_TOKEN:
        raise HTTPException(503, "HR_API_TOKEN is not configured")
    if credentials is None or not secrets.compare_digest(credentials.credentials, settings.HR_API_TOKEN):
        raise HTTPException(401, "Invalid HR token", headers={"WWW-Authenticate": "Bearer"})


def get_hr(_=Depends(require_token), conn=Depends(get_db, scope="function")):
    user = one(
        conn,
        "SELECT id, role FROM users WHERE auth_subject = %s",
        (settings.HR_AUTH_SUBJECT,),
        message="HR account is not provisioned",
    )
    if user["role"] not in ("ADMIN", "RECRUITER"):
        raise HTTPException(403, "HR access required")
    return str(user["id"])
