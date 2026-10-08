import pytest

from src.core.auth import get_hr
from src.main import app


@pytest.fixture
def auth_client(api):
    original = app.dependency_overrides.pop(get_hr, None)
    try:
        yield api
    finally:
        if original is not None:
            app.dependency_overrides[get_hr] = original


def register_and_login(client, email, role="RECRUITER"):
    password = "SecurePassword123!"
    registered = client.post("/api/v1/auth/register", json={
        "email": email, "password": password, "full_name": "Test Member", "role": role})
    assert registered.status_code == 201, registered.text
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    return login.json()


def test_registration_login_me_and_logout(auth_client):
    email = "new.recruiter@example.com"
    account = register_and_login(auth_client, email)
    headers = {"Authorization": "Bearer " + account["token"]}
    assert account["token"].startswith("rs_")
    assert account["user"]["account_status"] == "ACTIVE"
    assert auth_client.post("/api/v1/auth/login", json={"email": email, "password": "WrongPassword!"}).status_code == 401
    assert auth_client.get("/api/v1/auth/me", headers=headers).json()["email"] == email
    # The fixture has its own bearer token; explicitly omit it for anonymous checks.
    saved = auth_client.headers.pop("Authorization")
    try:
        assert auth_client.get("/api/v1/auth/me").status_code == 401
    finally:
        auth_client.headers["Authorization"] = saved
    assert auth_client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert auth_client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_retired_signup_and_google_dev_routes_cannot_authenticate(auth_client):
    assert auth_client.post("/api/v1/auth/signup", json={"email": "old@example.com"}).status_code == 404
    assert auth_client.post("/api/v1/auth/google", json={"is_dev_mode": True, "email": "dev@example.com"}).status_code == 404


def test_registration_cannot_grant_administrative_role(auth_client):
    response = auth_client.post("/api/v1/auth/register", json={
        "email": "escalate@example.com", "password": "SecurePassword123!", "full_name": "Test Member", "role": "ADMIN"})
    assert response.status_code == 422
    account = register_and_login(auth_client, "manager.member@example.com", "HIRING_MANAGER")
    headers = {"Authorization": "Bearer " + account["token"]}
    assert auth_client.get("/api/v1/admin/users", headers=headers).status_code == 403
    assert auth_client.patch("/api/v1/auth/role", headers=headers, json={"role": "ADMIN"}).status_code == 404


def test_hiring_manager_cannot_create_or_read_undelivered_jobs(auth_client):
    recruiter = register_and_login(auth_client, "owner@example.com")
    manager = register_and_login(auth_client, "recipient@example.com", "HIRING_MANAGER")
    hr_headers = {"Authorization": "Bearer " + recruiter["token"]}
    hm_headers = {"Authorization": "Bearer " + manager["token"]}
    body = {"title": "Backend role", "body": "Python backend experience", "hiring_manager_id": manager["user"]["id"]}
    assert auth_client.post("/api/v1/jobs", headers=hm_headers, json=body).status_code == 403
    created = auth_client.post("/api/v1/jobs", headers=hr_headers, json=body)
    assert created.status_code == 201, created.text
    assert auth_client.get("/api/v1/jobs/" + created.json()["id"], headers=hm_headers).status_code == 404
    assert auth_client.get("/api/v1/jobs", headers=hm_headers).json() == []
