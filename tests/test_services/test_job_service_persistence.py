from datetime import UTC, datetime
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from src.models.schemas import JobCreate
from src.services import job_service


def _payload() -> JobCreate:
    return JobCreate(
        title="Backend Engineer",
        department="Engineering",
        body="JOB DESCRIPTION and requirements for a Python backend engineering position.",
        status="OPEN",
    )


def test_create_job_persists_jd_using_migration_column_names(monkeypatch) -> None:
    conn = MagicMock()
    job_id = uuid4()
    jd_id = uuid4()
    actor_id = str(uuid4())
    statements: list[str] = []

    def fake_one(_conn, statement, args=(), message="Record not found"):
        statements.append(" ".join(statement.split()))
        if statement.lstrip().startswith("INSERT INTO jobs"):
            assert args[-1] == actor_id
            return {"id": job_id}
        return {
            "id": job_id,
            "title": "Backend Engineer",
            "department": "Engineering",
            "hiring_manager": None,
            "body": _payload().body,
            "status": "OPEN",
            "created_at": datetime.now(UTC),
            "updated_at": datetime.now(UTC),
            "total_applications": 0,
            "pending_count": 0,
            "approved_count": 0,
            "rejected_count": 0,
            "jd_id": jd_id,
            "jd_version": 1,
        }

    def fake_execute(_conn, statement, args=()):
        statements.append(" ".join(statement.split()))
        assert args[0] == job_id

    monkeypatch.setattr(job_service, "one", fake_one)
    monkeypatch.setattr(job_service, "execute", fake_execute)

    created = job_service.create_job(_payload(), conn=conn, actor_id=actor_id)

    assert any("INSERT INTO jobs" in statement for statement in statements)
    assert any("INSERT INTO jds(job_id,version,content,drive_file_id)" in statement for statement in statements)
    assert all("raw_text" not in statement for statement in statements)
    assert created.title == "Backend Engineer"


def test_create_job_does_not_hide_database_error(monkeypatch) -> None:
    def fail(*_args, **_kwargs):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(job_service, "one", fail)

    with pytest.raises(RuntimeError, match="database unavailable"):
        job_service.create_job(_payload(), conn=MagicMock(), actor_id=str(uuid4()))
