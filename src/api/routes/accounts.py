import secrets
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.core.auth import get_current_user, get_manager, require_token
from src.core.database import get_db
from src.models.schemas import OrgMemberResponse
from src.services.account_security import hash_password, token_hash, verify_password
from src.services.db_utils import rows

router = APIRouter()
DUMMY_HASH = hash_password(secrets.token_urlsafe(32))


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def email_valid(cls, value):
        import re
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Email không hợp lệ")
        return value


class Registration(Credentials):
    full_name: str = Field(min_length=2, max_length=100)
    role: Literal["RECRUITER", "HIRING_MANAGER"] = "HIRING_MANAGER"

    @field_validator("full_name")
    @classmethod
    def name_valid(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Họ tên cần ít nhất 2 ký tự")
        return value


class AccountCreate(Credentials):
    full_name: str = Field(min_length=2, max_length=100)
    role: Literal["RECRUITER", "ADMIN", "HR_MANAGER", "HIRING_MANAGER"] = "HIRING_MANAGER"
    account_status: Literal["PENDING", "ACTIVE", "DISABLED"] = "ACTIVE"

    @field_validator("full_name")
    @classmethod
    def name_valid(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Họ tên cần ít nhất 2 ký tự")
        return value


class AccountUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["RECRUITER", "ADMIN", "HR_MANAGER", "HIRING_MANAGER"]
    account_status: Literal["PENDING", "ACTIVE", "DISABLED"]


@router.post("/auth/register", status_code=201)
def register(body: Registration, conn=Depends(get_db, scope="function")):
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM users WHERE email=%s", (body.email,))
        if cur.fetchone():
            raise HTTPException(409, "Email này đã tồn tại trong hệ thống.")
        cur.execute("INSERT INTO users(auth_subject,email,full_name,password_hash,role,account_status,is_active) "
                    "VALUES (%s,%s,%s,%s,%s,'ACTIVE',true)",
                    (str(uuid4()), body.email, body.full_name, hash_password(body.password), body.role))
    role_name = "Hiring Manager" if body.role == "HIRING_MANAGER" else "Recruiter"
    return {"message": f"Tài khoản {role_name} đã được tạo thành công! Bạn có thể đăng nhập ngay bằng email và mật khẩu vừa tạo."}


@router.post("/auth/login")
def login(body: Credentials, conn=Depends(get_db, scope="function")):
    with conn.cursor() as cur:
        # Serialize attempts across workers. Error responses must commit the limit.
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 104))", (body.email,))
        cur.execute("INSERT INTO auth_login_limits(email,attempts) VALUES (%s,1) ON CONFLICT(email) DO UPDATE "
                    "SET attempts=CASE WHEN auth_login_limits.window_start < now()-interval '15 minutes' THEN 1 ELSE auth_login_limits.attempts+1 END, "
                    "window_start=CASE WHEN auth_login_limits.window_start < now()-interval '15 minutes' THEN now() ELSE auth_login_limits.window_start END "
                    "RETURNING attempts", (body.email,))
        if cur.fetchone()[0] > 10:
            return JSONResponse({"detail": "Quá nhiều lần thử. Vui lòng thử lại sau 15 phút."}, status_code=429, headers={"Retry-After": "900"})
    found = rows(conn, "SELECT id,email,full_name,role,account_status,password_hash FROM users WHERE email=%s", (body.email,))
    user = found[0] if found else None
    valid = verify_password(body.password, (user or {}).get("password_hash") or DUMMY_HASH)
    if not valid or not user:
        return JSONResponse({"detail": "Email hoặc mật khẩu không đúng."}, status_code=401)
    if user["account_status"] != "ACTIVE" or user["role"] not in ("ADMIN", "HR_MANAGER", "RECRUITER", "HIRING_MANAGER"):
        return JSONResponse({"detail": "Tài khoản đang chờ duyệt hoặc đã bị khóa."}, status_code=403)
    token = "rs_" + secrets.token_urlsafe(32)
    with conn.cursor() as cur:
        cur.execute("DELETE FROM auth_login_limits WHERE email=%s", (body.email,))
        cur.execute("DELETE FROM auth_sessions WHERE expires_at <= now()")
        cur.execute("INSERT INTO auth_sessions(token_hash,user_id,expires_at) VALUES (%s,%s,now()+interval '12 hours')", (token_hash(token), user["id"]))
    del user["password_hash"]
    user["id"] = str(user["id"])
    return JSONResponse({"token": token, "user": user}, headers={"Cache-Control": "no-store"})


@router.get("/auth/me")
def me(user=Depends(get_current_user)):
    return user


@router.post("/auth/logout", status_code=204)
def logout(token=Depends(require_token), conn=Depends(get_db, scope="function")):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM auth_sessions WHERE token_hash=%s", (token_hash(token),))


@router.get("/admin/users")
def list_users(manager=Depends(get_manager), conn=Depends(get_db, scope="function")):
    return rows(conn, "SELECT id,email,full_name,role,account_status,created_at FROM users WHERE email IS NOT NULL ORDER BY created_at DESC")


@router.post("/admin/users", status_code=201)
def create_user_by_admin(body: AccountCreate, manager=Depends(get_manager), conn=Depends(get_db, scope="function")):
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM users WHERE email=%s", (body.email,))
        if cur.fetchone():
            raise HTTPException(409, "Email này đã tồn tại trong hệ thống.")
        new_id = str(uuid4())
        db_role = "ADMIN" if body.role in ("ADMIN", "HR_MANAGER") else body.role
        cur.execute(
            "INSERT INTO users(id,auth_subject,email,full_name,password_hash,role,account_status,is_active) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,true) RETURNING id",
            (new_id, str(uuid4()), body.email, body.full_name, hash_password(body.password), db_role, body.account_status),
        )
        cur.execute("INSERT INTO account_audit(actor_id,target_id,action) VALUES (%s,%s,%s)",
                    (manager["id"], new_id, f"create;role={body.role};status={body.account_status}"))
    return {"message": f"Đã tạo tài khoản {body.full_name} ({body.role}) thành công.", "id": new_id}


@router.patch("/admin/users/{user_id}")
def update_user(user_id: UUID, body: AccountUpdate, manager=Depends(get_manager), conn=Depends(get_db, scope="function")):
    with conn.cursor() as cur:
        # Serialize every role mutation, including rechecking the actor's current role.
        cur.execute("SELECT pg_advisory_xact_lock(104, 9009)")
        current = rows(conn, "SELECT role,account_status FROM users WHERE id=%s", (manager["id"],))
        if not current or current[0]["account_status"] != "ACTIVE" or current[0]["role"] not in ("ADMIN", "HR_MANAGER"):
            raise HTTPException(403, "Quyền quản lý đã thay đổi. Vui lòng đăng nhập lại.")
        if str(user_id) == manager["id"]:
            raise HTTPException(409, "Không thể tự đổi quyền hoặc khóa tài khoản của mình.")
        target = rows(conn, "SELECT id FROM users WHERE id=%s AND email IS NOT NULL", (str(user_id),))
        if not target:
            raise HTTPException(404, "Không tìm thấy tài khoản.")
        db_role = "ADMIN" if body.role in ("ADMIN", "HR_MANAGER") else body.role
        cur.execute("UPDATE users SET role=%s,account_status=%s WHERE id=%s", (db_role, body.account_status, str(user_id)))
        cur.execute("DELETE FROM auth_sessions WHERE user_id=%s", (str(user_id),))
        cur.execute("INSERT INTO account_audit(actor_id,target_id,action) VALUES (%s,%s,%s)",
                    (manager["id"], str(user_id), f"role={body.role};status={body.account_status}"))
    return {"message": "Đã cập nhật tài khoản và thu hồi các phiên đăng nhập cũ."}


@router.get("/auth/members", response_model=list[OrgMemberResponse])
def get_org_members(current_user: dict = Depends(get_current_user), conn=Depends(get_db, scope="function")):
    """List the current account and explicit collaborators, never a company directory."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT u.id, u.full_name, u.email, u.role FROM users u "
            "WHERE u.account_status = 'ACTIVE' AND (u.id = %s OR EXISTS ("
            "SELECT 1 FROM jobs j WHERE j.deleted_at IS NULL AND "
            "((j.recruiter_id = %s AND j.hiring_manager_id = u.id) OR "
            "(j.hiring_manager_id = %s AND j.recruiter_id = u.id))) OR EXISTS ("
            "SELECT 1 FROM job_applications a JOIN jobs j ON j.id = a.job_id "
            "WHERE j.deleted_at IS NULL AND a.forwarded_to_manager = true AND "
            "((a.forwarded_by_user_id = %s AND a.forwarded_to_user_id = u.id) OR "
            "(a.forwarded_to_user_id = %s AND a.forwarded_by_user_id = u.id)))) "
            "ORDER BY u.role, u.full_name, u.id",
            (current_user["id"],) * 5,
        )
        rows_data = cur.fetchall()
    return [OrgMemberResponse(id=r[0], full_name=r[1] or "Thành viên", email=r[2] or "", role=r[3]) for r in rows_data]



@router.get("/auth/users/search", response_model=list[OrgMemberResponse])
def search_users(
    q: str = Query(..., min_length=1),
    current_user: dict = Depends(get_current_user),
    conn=Depends(get_db, scope="function"),
):
    """Resolve an active hiring manager by exact email address or account UUID."""
    clean_q = q.strip()
    if not clean_q:
        return []
    try:
        user_id = str(UUID(clean_q))
    except ValueError:
        user_id = None
    with conn.cursor() as cur:
        if user_id:
            cur.execute(
                "SELECT id, full_name, email, role FROM users WHERE id=%s AND account_status='ACTIVE' AND role IN ('RECRUITER','HIRING_MANAGER')",
                (user_id,),
            )
        else:
            cur.execute(
                "SELECT id, full_name, email, role FROM users "
                "WHERE lower(email)=lower(%s) AND account_status='ACTIVE' AND role IN ('RECRUITER','HIRING_MANAGER')",
                (clean_q,),
            )
        rows_data = cur.fetchall()
    return [OrgMemberResponse(id=r[0], full_name=r[1] or "Thành viên", email=r[2] or "", role=r[3]) for r in rows_data]
