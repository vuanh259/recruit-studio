from unittest.mock import MagicMock

import psycopg2
import pytest
from fastapi.testclient import TestClient

from src.core.auth import get_authenticated_user, get_hr
from src.core.config import settings
from src.main import app


def test_hr_auth_required_before_database_access(monkeypatch):
    # Retired HR tokens must not authenticate, even if left in an old .env file.
    monkeypatch.setenv("HR_API_TOKEN", "x" * 40)
    with TestClient(app) as client:
        assert client.get("/api/v1/jobs").status_code == 401
        assert client.get("/api/v1/resumes/library", headers={"Authorization": "Bearer wrong"}).status_code == 401
        assert client.get("/api/v1/jobs", headers={"Authorization": "Bearer " + "x" * 40}).status_code == 401
        assert client.get("/health").status_code == 200


def test_database_failure_never_falls_back_to_mock(monkeypatch):
    monkeypatch.setattr(settings, "DATABASE_URL", "postgresql://test.invalid/database")

    def unavailable(*args, **kwargs):
        raise psycopg2.OperationalError("private db details")

    monkeypatch.setattr(psycopg2, "connect", unavailable)
    app.dependency_overrides[get_hr] = lambda: "hr"
    app.dependency_overrides[get_authenticated_user] = lambda: {"id": "hr", "role": "ADMIN"}
    try:
        with TestClient(app) as client:
            response = client.post("/api/v1/jobs", json={"title": "New Job", "body": "Requirements for this position"})
        assert response.status_code == 503
        assert "private" not in response.text
    finally:
        app.dependency_overrides.pop(get_hr, None)
        app.dependency_overrides.pop(get_authenticated_user, None)


def test_commit_failure_is_returned_before_success(monkeypatch):
    from src.services import job_service

    monkeypatch.setattr(settings, "DATABASE_URL", "postgresql://test.invalid/database")
    conn = MagicMock()
    conn.__exit__.side_effect = psycopg2.OperationalError("failed commit")
    monkeypatch.setattr(psycopg2, "connect", lambda *args, **kwargs: conn)
    monkeypatch.setattr(job_service, "update_job_weights", lambda *args: {"status": "success"})
    app.dependency_overrides[get_hr] = lambda: "hr"
    app.dependency_overrides[get_authenticated_user] = lambda: {"id": "hr", "role": "ADMIN"}
    try:
        with TestClient(app) as client:
            response = client.put("/api/v1/jobs/00000000-0000-0000-0000-000000000001/weights", json={})
        assert response.status_code == 503
    finally:
        app.dependency_overrides.pop(get_hr, None)
        app.dependency_overrides.pop(get_authenticated_user, None)


def test_bad_criterion_rolls_back_no_audit(api, workflow, pg_db):
    app_id = workflow["upload"]["application_id"]
    assert (
        api.post(f"/api/v1/applications/{app_id}/criteria/fake/review", json={"review": "rejected"}).status_code == 404
    )
    with pg_db.cursor() as cur:
        cur.execute("SELECT count(*) FROM criterion_reviews")
        assert cur.fetchone()[0] == 0


def test_session_resolves_current_database_role(api, pg_db):
    import secrets

    from src.services.account_security import token_hash

    token = "rs_" + secrets.token_urlsafe(32)
    with pg_db, pg_db.cursor() as cur:
        cur.execute("INSERT INTO auth_sessions(token_hash,user_id,expires_at) "
                    "SELECT %s,id,now()+interval '1 hour' FROM users WHERE auth_subject='test-hr'", (token_hash(token),))
    override = app.dependency_overrides.pop(get_hr)
    identity_override = app.dependency_overrides.pop(get_authenticated_user)
    headers = {"Authorization": "Bearer " + token}
    try:
        assert api.get("/api/v1/jobs", headers=headers).status_code == 200
        with pg_db, pg_db.cursor() as cur:
            cur.execute("UPDATE users SET role='CANDIDATE' WHERE auth_subject='test-hr'")
        assert api.get("/api/v1/jobs", headers=headers).status_code == 403
    finally:
        app.dependency_overrides[get_hr] = override
        app.dependency_overrides[get_authenticated_user] = identity_override


def test_disabled_account_cannot_access_resources(api, pg_db):
    import secrets

    from src.services.account_security import token_hash

    token = "rs_" + secrets.token_urlsafe(32)
    with pg_db, pg_db.cursor() as cur:
        cur.execute("INSERT INTO auth_sessions(token_hash,user_id,expires_at) "
                    "SELECT %s,id,now()+interval '1 hour' FROM users WHERE auth_subject='test-hr'", (token_hash(token),))
    override = app.dependency_overrides.pop(get_hr)
    identity_override = app.dependency_overrides.pop(get_authenticated_user)
    headers = {"Authorization": "Bearer " + token}
    try:
        assert api.get("/api/v1/jobs", headers=headers).status_code == 200
        with pg_db, pg_db.cursor() as cur:
            cur.execute("UPDATE users SET account_status='DISABLED' WHERE auth_subject='test-hr'")
        assert api.get("/api/v1/jobs", headers=headers).status_code == 403
        assert api.get("/api/v1/auth/me", headers=headers).status_code == 403
        assert api.post("/api/v1/jobs", headers=headers,
                        json={"title": "Blocked job", "body": "Requirements"}).status_code == 403
    finally:
        app.dependency_overrides[get_hr] = override
        app.dependency_overrides[get_authenticated_user] = identity_override


@pytest.mark.parametrize("status", ["rejected", "UNKNOWN"])
def test_decision_status_is_validated(api, workflow, status):
    app_id = workflow["upload"]["application_id"]
    assert (
        api.post(f"/api/v1/applications/{app_id}/decision", json={"status": status, "reason": "test"}).status_code
        == 422
    )
