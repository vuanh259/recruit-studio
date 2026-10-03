import re
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials

from src.core.auth import bearer, get_current_user
from src.core.config import settings
from src.core.database import get_db
from src.models.schemas import (
    AuthResponse,
    GoogleAuthRequest,
    LoginRequest,
    OrgMemberResponse,
    RoleSwitchRequest,
    SignUpRequest,
    UserProfile,
)
from src.services.auth_service import (
    create_session,
    delete_session,
    hash_password,
    verify_google_id_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def get_or_create_organization(conn, company_name: str | None, default_user_name: str = "") -> tuple[str, str]:
    """Get or create an organization.
    If company_name is provided, match by slug/name or create new.
    Otherwise fallback to Default Workspace.
    """
    clean_name = (company_name or "").strip()
    with conn.cursor() as cur:
        if not clean_name:
            cur.execute("SELECT id, name FROM organizations WHERE slug = 'default'")
            row = cur.fetchone()
            if row:
                return str(row[0]), row[1]
            clean_name = f"Workspace của {default_user_name}" if default_user_name else "Default Workspace"

        slug_raw = re.sub(r"[^a-zA-Z0-9]+", "-", clean_name).strip("-").lower()
        slug = slug_raw if slug_raw else f"org-{uuid4().hex[:8]}"

        # Look for existing org by slug or name
        cur.execute(
            "SELECT id, name FROM organizations WHERE slug = %s OR lower(name) = %s", (slug, clean_name.lower())
        )
        row = cur.fetchone()
        if row:
            return str(row[0]), row[1]

        org_id = str(uuid4())
        cur.execute(
            "INSERT INTO organizations (id, name, slug) VALUES (%s, %s, %s) RETURNING id, name",
            (org_id, clean_name, slug),
        )
        created = cur.fetchone()
        return str(created[0]), created[1]


@router.post("/signup", response_model=AuthResponse)
def signup(payload: SignUpRequest, conn=Depends(get_db, scope="function")):
    email = payload.email.strip().lower()
    full_name = payload.full_name.strip()
    if not email or "@" not in email:
        raise HTTPException(422, "Email không hợp lệ")
    if len(payload.password) < 6:
        raise HTTPException(422, "Mật khẩu tối thiểu 6 ký tự")
    if not full_name:
        raise HTTPException(422, "Họ tên không được để trống")

    role = payload.role if payload.role in ("RECRUITER", "HIRING_MANAGER") else "RECRUITER"
    org_id, org_name = get_or_create_organization(conn, payload.company_name, full_name)

    with conn.cursor() as cur:
        cur.execute("SELECT id FROM users WHERE lower(email) = %s", (email,))
        if cur.fetchone():
            raise HTTPException(409, "Email này đã được sử dụng")

        user_id = str(uuid4())
        auth_subject = f"local:{user_id}"
        pwd_hash = hash_password(payload.password)

        cur.execute(
            """
            INSERT INTO users (id, auth_subject, email, full_name, password_hash, role, auth_provider, is_active, org_id)
            VALUES (%s, %s, %s, %s, %s, %s, 'local', true, %s)
            RETURNING id, email, full_name, role, avatar_url, auth_provider
            """,
            (user_id, auth_subject, email, full_name, pwd_hash, role, org_id),
        )
        row = cur.fetchone()
    conn.commit()

    token = create_session(conn, user_id)
    return AuthResponse(
        status="ok",
        token=token,
        user=UserProfile(
            id=str(row[0]),
            email=row[1] or "",
            full_name=row[2] or "",
            role=row[3],
            avatar_url=row[4],
            auth_provider=row[5],
            org_id=org_id,
            org_name=org_name,
        ),
    )


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, conn=Depends(get_db, scope="function")):
    email = payload.email.strip().lower()
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT u.id, u.email, u.full_name, u.password_hash, u.role, u.avatar_url, u.auth_provider, u.is_active,
                   u.org_id, o.name AS org_name
            FROM users u
            LEFT JOIN organizations o ON o.id = u.org_id
            WHERE lower(u.email) = %s
            """,
            (email,),
        )
        row = cur.fetchone()

    if not row or not row[3]:
        raise HTTPException(401, "Email hoặc mật khẩu không chính xác")
    if not row[7]:
        raise HTTPException(403, "Tài khoản đã bị tạm khóa")

    if not verify_password(payload.password, row[3]):
        raise HTTPException(401, "Email hoặc mật khẩu không chính xác")

    user_id = str(row[0])
    token = create_session(conn, user_id)
    return AuthResponse(
        status="ok",
        token=token,
        user=UserProfile(
            id=user_id,
            email=row[1] or "",
            full_name=row[2] or "Recruiter",
            role=row[4],
            avatar_url=row[5],
            auth_provider=row[6],
            org_id=str(row[8]) if row[8] else None,
            org_name=row[9] or "Default Workspace",
        ),
    )


@router.post("/google", response_model=AuthResponse)
def google_auth(payload: GoogleAuthRequest, conn=Depends(get_db, scope="function")):
    """Sign in or sign up using a verified Google ID token."""
    sub = None
    email = None
    name = None
    picture = None

    if payload.is_dev_mode:
        raise HTTPException(403, "Đăng nhập giả lập đã tắt; hãy dùng tài khoản và mật khẩu.")
    elif payload.credential:
        if not settings.GOOGLE_CLIENT_ID.strip():
            raise HTTPException(503, "Google sign-in is not configured")
        verified = verify_google_id_token(payload.credential)
        if not verified:
            raise HTTPException(401, "Mã Google Token không hợp lệ hoặc đã hết hạn")
        sub = verified.get("sub")
        email = (verified.get("email") or "").strip().lower()
        name = verified.get("name") or "Google User"
        picture = verified.get("picture")
    else:
        raise HTTPException(400, "Vui lòng cung cấp Google credential hợp lệ")

    if not email:
        raise HTTPException(400, "Không lấy được thông tin email từ Google")

    auth_subject = f"google:{sub}"
    role = payload.role if payload.role in ("RECRUITER", "HIRING_MANAGER") else "RECRUITER"

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT u.id, u.email, u.full_name, u.role, u.avatar_url, u.auth_provider, u.is_active,
                   u.org_id, o.name AS org_name
            FROM users u
            LEFT JOIN organizations o ON o.id = u.org_id
            WHERE u.auth_subject = %s OR lower(u.email) = %s
            """,
            (auth_subject, email),
        )
        row = cur.fetchone()

        if row:
            user_id = str(row[0])
            if not row[6]:
                raise HTTPException(403, "Tài khoản đã bị tạm khóa")
            cur.execute(
                "UPDATE users SET full_name = COALESCE(%s, full_name), avatar_url = COALESCE(%s, avatar_url) WHERE id = %s",
                (name, picture, user_id),
            )
            role = row[3]
            auth_provider = row[5]
            org_id = str(row[7]) if row[7] else None
            org_name = row[8] or "Default Workspace"
        else:
            org_id, org_name = get_or_create_organization(conn, payload.company_name, name or "Google User")
            user_id = str(uuid4())
            cur.execute(
                """
                INSERT INTO users (id, auth_subject, email, full_name, avatar_url, role, auth_provider, is_active, org_id)
                VALUES (%s, %s, %s, %s, %s, %s, 'google', true, %s)
                """,
                (user_id, auth_subject, email, name, picture, role, org_id),
            )
            auth_provider = "google"
    conn.commit()

    token = create_session(conn, user_id)
    return AuthResponse(
        status="ok",
        token=token,
        user=UserProfile(
            id=user_id,
            email=email,
            full_name=name or "Recruiter",
            role=role,
            avatar_url=picture,
            auth_provider=auth_provider,
            org_id=org_id,
            org_name=org_name,
        ),
    )


@router.get("/me", response_model=UserProfile)
def get_me(current_user: dict = Depends(get_current_user)):
    return UserProfile(
        id=current_user["id"],
        email=current_user["email"],
        full_name=current_user["full_name"],
        role=current_user["role"],
        avatar_url=current_user.get("avatar_url"),
        auth_provider=current_user.get("auth_provider", "local"),
        org_id=current_user.get("org_id"),
        org_name=current_user.get("org_name"),
    )


@router.get("/members", response_model=list[OrgMemberResponse])
def get_org_members(current_user: dict = Depends(get_current_user), conn=Depends(get_db, scope="function")):
    """List the current account and explicit collaborators, never a company directory."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT u.id, u.full_name, u.email, u.role FROM users u "
            "WHERE u.is_active = true AND (u.id = %s OR EXISTS ("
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


@router.post("/logout")
def logout(credentials: HTTPAuthorizationCredentials = Depends(bearer), conn=Depends(get_db, scope="function")):
    if credentials and credentials.credentials:
        delete_session(conn, credentials.credentials.strip())
    return {"status": "ok", "message": "Đã đăng xuất"}


@router.patch("/role", response_model=UserProfile)
def switch_role(
    payload: RoleSwitchRequest, current_user=Depends(get_current_user), conn=Depends(get_db, scope="function")
):
    if current_user["role"] not in ("RECRUITER", "HIRING_MANAGER"):
        raise HTTPException(403, "Tài khoản này không hỗ trợ tự đổi vai trò")
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE users SET role=%s WHERE id=%s AND is_active=true RETURNING id", (payload.role, current_user["id"])
        )
        if not cur.fetchone():
            raise HTTPException(401, "Tài khoản không còn hoạt động")
    return UserProfile(**{**current_user, "role": payload.role})


@router.get("/users/search", response_model=list[OrgMemberResponse])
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
                "SELECT id, full_name, email, role FROM users WHERE id=%s AND is_active=true AND role IN ('RECRUITER','HIRING_MANAGER')",
                (user_id,),
            )
        else:
            cur.execute(
                "SELECT id, full_name, email, role FROM users "
                "WHERE lower(email)=lower(%s) AND is_active=true AND role IN ('RECRUITER','HIRING_MANAGER')",
                (clean_q,),
            )
        rows_data = cur.fetchall()
    return [OrgMemberResponse(id=r[0], full_name=r[1] or "Thành viên", email=r[2] or "", role=r[3]) for r in rows_data]
