from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from src.core import access


@pytest.mark.parametrize("suffix", ["", "/profile/approve"])
def test_manager_profile_writes_require_delivered_job(monkeypatch, suffix):
    check = Mock()
    monkeypatch.setattr(access, "require_job", check)
    user = {"id": "manager", "role": "HIRING_MANAGER"}
    request = Request({"type": "http", "method": "POST", "headers": [],
                       "path": f"/api/v1/jobs/job/target-profiles{suffix}",
                       "path_params": {"job_id": "job", "profile_id": "profile"}})
    assert access.authorize_resource(request, user, None) == user
    check.assert_called_once_with(None, "job", user, False)
    check.side_effect = HTTPException(404, "Not delivered")
    with pytest.raises(HTTPException):
        access.authorize_resource(request, user, None)


def test_manager_cannot_change_regular_job_criteria():
    request = Request({"type": "http", "method": "POST", "headers": [],
                       "path": "/api/v1/jobs/job/criteria", "path_params": {"job_id": "job"}})
    with pytest.raises(HTTPException) as error:
        access.authorize_resource(request, {"id": "manager", "role": "HIRING_MANAGER"}, None)
    assert error.value.status_code == 403
