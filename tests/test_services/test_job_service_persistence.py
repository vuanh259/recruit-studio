from datetime import UTC, datetime
from types import SimpleNamespace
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
            assert "weights" in statement
            assert args[-2].adapted == {"required_skills": .4, "relevant_experience": .25,
                                        "education": .1, "preferred_projects": .1, "certifications": .15}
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


@pytest.mark.parametrize(
    "manager_value,explicit,expected",
    [
        (None, True, None),
        (None, False, "existing-manager-id"),
    ],
)
def test_update_job_distinguishes_clearing_manager_from_omitting_field(monkeypatch, manager_value, explicit, expected):
    current = SimpleNamespace(
        hiring_manager_id="existing-manager-id",
        body=_payload().body,
        jd_version=1,
    )
    payload_data = {
        "title": "Backend Engineer",
        "department": "Engineering",
        "body": _payload().body,
        "status": "OPEN",
    }
    if explicit:
        payload_data["hiring_manager_id"] = manager_value
    payload = JobCreate(**payload_data)
    connection = MagicMock()
    monkeypatch.setattr(job_service, "one", lambda *_args, **_kwargs: {"id": "job-id"})
    monkeypatch.setattr(job_service, "get_job", lambda *_args, **_kwargs: current)
    monkeypatch.setattr(job_service, "execute", MagicMock())

    job_service.update_job("job-id", payload, connection)

    update_params = job_service.execute.call_args.args[2]
    assert update_params[3] == expected
