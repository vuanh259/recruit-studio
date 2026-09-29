from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from src.models.schemas import JobCreate
from src.services.job_service import create_job


def _payload() -> JobCreate:
    return JobCreate(
        title="Backend Engineer",
        department="Engineering",
        body="JOB DESCRIPTION and requirements for a Python backend engineering position.",
        status="OPEN",
    )


def test_create_job_persists_jd_using_migration_column_names() -> None:
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value

    created = create_job(_payload(), conn=conn)

    statements = [" ".join(call.args[0].split()) for call in cur.execute.call_args_list]
    assert any("INSERT INTO jobs" in statement for statement in statements)
    assert any(
        "INSERT INTO jds (id, job_id, version, content, created_at)" in statement
        for statement in statements
    )
    assert all("raw_text" not in statement for statement in statements)
    assert created.title == "Backend Engineer"
    conn.commit.assert_called_once()


def test_create_job_rolls_back_instead_of_hiding_database_error() -> None:
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value
    cur.execute.side_effect = RuntimeError("database unavailable")

    with pytest.raises(HTTPException) as error:
        create_job(_payload(), conn=conn)

    assert error.value.status_code == 503
    conn.rollback.assert_called_once()
