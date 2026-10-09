import pytest
from fastapi import HTTPException
from starlette.requests import Request

from src.core.access import authorize_resource


def test_admin_has_full_recruitment_access():
    request = Request({"type": "http", "method": "POST", "path": "/api/v1/jobs", "headers": []})
    user = {"id": "admin", "role": "ADMIN"}
    assert authorize_resource(request, user, None) == user


def test_removed_hr_manager_role_is_forbidden():
    request = Request({"type": "http", "method": "POST", "path": "/api/v1/jobs", "headers": []})
    user = {"id": "legacy-hm", "role": "HR_MANAGER"}
    with pytest.raises(HTTPException) as exc:
        authorize_resource(request, user, None)
    assert exc.value.status_code == 403


@pytest.mark.parametrize("path,allowed", [
    ("/api/v1/documents/search", True),
    ("/api/v1/documents/answer", True),
    ("/api/v1/documents/knowledge", False),
    ("/api/v1/jobs", False),
    ("/api/v1/resumes/upload", False),
    ("/api/v1/applications/test-id/manager-feedback/read", False),
])
def test_manager_query_exception_does_not_allow_other_writes(path, allowed):
    request = Request({"type": "http", "method": "POST", "path": path, "headers": []})
    user = {"id": "manager", "role": "HIRING_MANAGER"}
    if allowed:
        assert authorize_resource(request, user, None) == user
    else:
        with pytest.raises(HTTPException) as exc:
            authorize_resource(request, user, None)
        assert exc.value.status_code == 403


def test_manager_can_access_jd_scoped_resource(monkeypatch):
    from unittest.mock import MagicMock
    request = Request({
        "type": "http",
        "method": "GET",
        "path": "/api/v1/jds/test-jd/recommendations",
        "headers": [],
        "path_params": {"jd_id": "test-jd"},
    })
    user = {"id": "manager", "role": "HIRING_MANAGER"}
    mock_conn = MagicMock()
    monkeypatch.setattr("src.core.access.one", lambda conn, sql, args, *_: {"job_id": "job-1"})
    monkeypatch.setattr("src.core.access.require_job", lambda conn, job_id, u, write: {"id": job_id})
    assert authorize_resource(request, user, mock_conn) == user

