from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from src.services import screening_service


def test_manager_decision_creates_notifications_only_for_final_feedback(monkeypatch):
    app_id, job_id, actor_id = (str(uuid4()) for _ in range(3))
    statements = []

    def fake_one(_conn, statement, _args=(), _message=None):
        if "FROM job_applications" in statement:
            return {"job_id": job_id, "forwarded_to_manager": True,
                    "forwarded_to_user_id": actor_id, "recruiter_status": "REVIEW"}
        if "FROM users" in statement:
            return {"role": "HIRING_MANAGER"}
        return {"created_at": datetime.now(UTC)}

    monkeypatch.setattr(screening_service, "one", fake_one)
    monkeypatch.setattr(screening_service, "execute", lambda _conn, statement, args: statements.append((statement, args)))

    screening_service.submit_manager_decision(app_id, SimpleNamespace(decision="ACCEPTED", notes="Phù hợp"), object(), actor_id)
    notification_sql, notification_args = statements[-1]
    assert "INSERT INTO manager_feedback_notifications" in notification_sql
    assert "u.role IN ('ADMIN','HR_MANAGER') OR u.id=j.recruiter_id" in notification_sql
    assert notification_args[0] == app_id and notification_args[2] == actor_id

    statements.clear()
    screening_service.submit_manager_decision(app_id, SimpleNamespace(decision="PENDING", notes="Chờ thêm"), object(), actor_id)
    assert not any("INSERT INTO manager_feedback_notifications" in sql for sql, _ in statements)


def test_feedback_read_is_scoped_to_recipient_and_idempotent(monkeypatch):
    app_id, notification_id, user_id = (str(uuid4()) for _ in range(3))
    reviewed_at = datetime.now(UTC)
    read_at = reviewed_at + timedelta(seconds=1)
    calls = []

    def fake_one(_conn, statement, args=(), _message=None):
        calls.append((statement, args))
        if statement.startswith("UPDATE"):
            return {"read_at": read_at}
        return {"read_at": None, "reviewed_at": reviewed_at,
                "manager_reviewed_at": reviewed_at, "manager_decision": "ACCEPTED"}

    monkeypatch.setattr(screening_service, "one", fake_one)
    result = screening_service.mark_manager_feedback_read(app_id, notification_id, object(), user_id)
    assert calls[0][1] == (notification_id, app_id, user_id)
    assert result["read_at"] == read_at
    assert len(calls) == 2

    calls.clear()
    monkeypatch.setattr(screening_service, "one", lambda _conn, statement, args=(), _message=None:
                        {"read_at": read_at, "reviewed_at": reviewed_at,
                         "manager_reviewed_at": reviewed_at, "manager_decision": "ACCEPTED"})
    assert screening_service.mark_manager_feedback_read(app_id, notification_id, object(), user_id)["read_at"] == read_at


def test_old_feedback_cannot_mark_a_new_decision_as_read(monkeypatch):
    reviewed_at = datetime.now(UTC)
    monkeypatch.setattr(screening_service, "one", lambda *_args, **_kwargs:
                        {"read_at": None, "reviewed_at": reviewed_at,
                         "manager_reviewed_at": reviewed_at + timedelta(seconds=1),
                         "manager_decision": "REJECTED"})
    with pytest.raises(HTTPException) as error:
        screening_service.mark_manager_feedback_read(uuid4(), uuid4(), object(), uuid4())
    assert error.value.status_code == 409
