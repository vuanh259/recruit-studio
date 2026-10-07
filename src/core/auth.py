import re

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core.database import get_db
from src.services.account_security import token_hash
from src.services.db_utils import rows
from src.services.security_controls import bind_ai_user

bearer = HTTPBearer(auto_error=False)


def require_token(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    token = credentials.credentials if credentials else ""
    if not re.fullmatch(r"rs_[A-Za-z0-9_-]{43}", token):
        raise HTTPException(401, "Vui lòng đăng nhập.", headers={"WWW-Authenticate": "Bearer"})
    return token


def get_current_user(token=Depends(require_token), conn=Depends(get_db, scope="function")):
    found = rows(conn, "SELECT u.id,u.role,u.email,u.full_name,u.account_status FROM users u "
                 "JOIN auth_sessions s ON s.user_id=u.id WHERE s.token_hash=%s AND s.expires_at>now()", (token_hash(token),))
    if not found:
        raise HTTPException(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn.")
    user = found[0]
    if user["account_status"] != "ACTIVE":
        raise HTTPException(403, "Tài khoản chưa được duyệt hoặc đã bị khóa.")
    user["id"] = str(user["id"])
    bind_ai_user(user["id"])
    return user


def get_hr(user=Depends(get_current_user)):
    if user["role"] not in ("ADMIN", "HR_MANAGER", "RECRUITER"):
        raise HTTPException(403, "HR access required")
    return user["id"]


def get_manager(user=Depends(get_current_user)):
    if user["role"] not in ("ADMIN", "HR_MANAGER"):
        raise HTTPException(403, "Chỉ HR Manager được quản lý tài khoản.")
    return user


get_authenticated_user = get_current_user

