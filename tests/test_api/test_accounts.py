from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from src.core.database import get_db
from src.main import app
from src.services.account_security import hash_password, token_hash, verify_password

PASSWORD = "a-long-test-password-123"


def test_password_hash_is_salted_and_verified():
    first = hash_password(PASSWORD)
    assert first != hash_password(PASSWORD)
    assert PASSWORD not in first
    assert verify_password(PASSWORD, first)
    assert not verify_password("wrong", first)
    assert not verify_password(PASSWORD, "malformed")


@pytest.fixture
def accounts(pg_db):
    def connection():
        with pg_db:
            yield pg_db
    app.dependency_overrides[get_db] = connection
    try:
        with TestClient(app) as client:
            yield client, pg_db
    finally:
        app.dependency_overrides.pop(get_db, None)


def seed(conn, email, role="ADMIN"):
    with conn, conn.cursor() as cur:
        cur.execute("INSERT INTO users(auth_subject,email,full_name,password_hash,role) VALUES (%s,%s,'Test User',%s,%s) RETURNING id",
                    (str(uuid4()), email, hash_password(PASSWORD), role))
        return str(cur.fetchone()[0])


def login(client, email):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return response.json()["token"]


def headers(token):
    return {"Authorization": "Bearer " + token}


def test_immediate_registration_roles_and_revocation(accounts):
    client, conn = accounts
    manager_id = seed(conn, "manager@example.com")
    manager = headers(login(client, "manager@example.com"))
    body = {"email": " Recruiter@Example.com ", "password": PASSWORD, "full_name": "New Recruiter", "role": "RECRUITER"}
    assert client.post("/api/v1/auth/register", json={**body, "role": "ADMIN"}).status_code == 422
    assert client.post("/api/v1/auth/register", json={**body, "role": "HR_MANAGER"}).status_code == 422
    assert client.post("/api/v1/auth/register", json=body).status_code == 201
    assert client.post("/api/v1/auth/register", json=body).status_code == 409
    assert client.post("/api/v1/auth/login", json={"email": "recruiter@example.com", "password": PASSWORD}).status_code == 200
    listing = client.get("/api/v1/admin/users", headers=manager)
    assert listing.status_code == 200
    assert "password_hash" not in listing.text
    recruiter = next(u for u in listing.json() if u["email"] == "recruiter@example.com")
    assert recruiter["role"] == "RECRUITER" and recruiter["account_status"] == "ACTIVE"
    target = f"/api/v1/admin/users/{recruiter['id']}"
    change = {"role": "RECRUITER", "account_status": "ACTIVE"}
    assert client.patch(target, headers=manager, json=change).status_code == 200
    token = login(client, "recruiter@example.com")
    auth = headers(token)
    assert client.get("/api/v1/jobs", headers=auth).status_code == 200
    assert client.get("/api/v1/jobs", headers=manager).status_code == 200
    assert client.get("/api/v1/auth/me", headers=auth).json()["id"] == recruiter["id"]
    assert client.get("/api/v1/admin/users", headers=auth).status_code == 403
    assert client.patch(target, headers=auth, json={**change, "role": "ADMIN"}).status_code == 403
    assert client.patch(f"/api/v1/admin/users/{manager_id}", headers=manager, json=change).status_code == 409
    assert client.patch(target, headers=manager, json={**change, "role": "HR_MANAGER"}).status_code == 422
    assert client.patch(target, headers=manager, json={**change, "role": "ADMIN"}).status_code == 200
    assert client.get("/api/v1/jobs", headers=auth).status_code == 401
    auth = headers(login(client, "recruiter@example.com"))
    assert client.get("/api/v1/admin/users", headers=auth).status_code == 200
    assert client.patch(target, headers=manager, json={**change, "account_status": "DISABLED"}).status_code == 200
    assert client.get("/api/v1/jobs", headers=auth).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "recruiter@example.com", "password": PASSWORD}).status_code == 403
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM account_audit")
        assert cur.fetchone()[0] == 3


def test_logout_expiry_and_tampered_tokens(accounts):
    client, conn = accounts
    seed(conn, "user@example.com", "RECRUITER")
    token = login(client, "user@example.com")
    with conn.cursor() as cur:
        cur.execute("SELECT token_hash FROM auth_sessions")
        assert cur.fetchone()[0] == token_hash(token)
    assert client.get("/api/v1/auth/me", headers=headers(token[:-1] + ("A" if token[-1] != "A" else "B"))).status_code == 401
    assert client.post("/api/v1/auth/logout", headers=headers(token)).status_code == 204
    assert client.get("/api/v1/jobs", headers=headers(token)).status_code == 401
    token = login(client, "user@example.com")
    with conn, conn.cursor() as cur:
        cur.execute("UPDATE auth_sessions SET expires_at=now()-interval '1 second'")
    assert client.get("/api/v1/auth/me", headers=headers(token)).status_code == 401


def test_login_rate_limit_commits_failed_attempts(accounts):
    client, conn = accounts
    seed(conn, "user@example.com")
    body = {"email": "user@example.com", "password": "wrong-password-long"}
    for _ in range(10):
        assert client.post("/api/v1/auth/login", json=body).status_code == 401
    assert client.post("/api/v1/auth/login", json={**body, "password": PASSWORD}).status_code == 429
    with conn, conn.cursor() as cur:
        cur.execute("UPDATE auth_login_limits SET window_start=now()-interval '16 minutes'")
    assert client.post("/api/v1/auth/login", json={**body, "password": PASSWORD}).status_code == 200


def test_disabled_status_is_checked_on_every_request(accounts):
    client, conn = accounts
    user_id = seed(conn, "user@example.com")
    token = login(client, "user@example.com")
    with conn, conn.cursor() as cur:
        cur.execute("UPDATE users SET account_status='DISABLED' WHERE id=%s", (user_id,))
    assert client.get("/api/v1/jobs", headers=headers(token)).status_code == 403
