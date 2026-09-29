from __future__ import annotations

from uuid import uuid4

import psycopg2
import pytest
from psycopg2.extras import Json

from src.services.matching_persistence import (
    ParsedDocumentNotReadyError,
    run_and_persist_application_match,
)

pytestmark = [pytest.mark.live, pytest.mark.live_db]


CV_DATA = {
    "personal_info": {"full_name": "Persistence Candidate"},
    "total_experience_years": 4,
    "skills": [
        {"name": "Python", "years_experience": 4},
        {"name": "PostgreSQL", "years_experience": 3},
    ],
}

JD_DATA = {
    "job_title": "Python Backend Engineer",
    "summary": "Develop reliable backend services.",
    "experience_requirements": [{"minimum_years_total": 3}],
    "required_skills": [{"name": "Python"}, {"name": "PostgreSQL"}],
    "preferred_skills": [{"name": "Docker"}],
}


def _seed_application(conn, *, include_structured_cv: bool = True) -> str:
    candidate_id = str(uuid4())
    job_id = str(uuid4())
    resume_id = str(uuid4())
    application_id = str(uuid4())
    jd_id = str(uuid4())

    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO candidates (id, full_name, email) VALUES (%s, %s, %s)",
            (candidate_id, "Persistence Candidate", f"{candidate_id}@example.test"),
        )
        cur.execute(
            """
            INSERT INTO jobs (id, title, department, status)
            VALUES (%s, %s, %s, 'OPEN')
            """,
            (job_id, "Python Backend Engineer", "Engineering"),
        )
        cur.execute(
            """
            INSERT INTO candidate_resumes (
                id, candidate_id, drive_file_id, file_name, mime_type,
                size_bytes, content_sha256, cv_version, processing_status
            )
            VALUES (%s, %s, %s, %s, %s, 1024, %s, 1, 'READY')
            """,
            (
                resume_id,
                candidate_id,
                f"drive-{resume_id}",
                "candidate.pdf",
                "application/pdf",
                uuid4().hex + uuid4().hex,
            ),
        )
        cur.execute(
            """
            INSERT INTO job_applications (
                id, job_id, candidate_id, resume_id, recruiter_status
            )
            VALUES (%s, %s, %s, %s, 'PENDING')
            """,
            (application_id, job_id, candidate_id, resume_id),
        )
        cur.execute(
            """
            INSERT INTO jds (id, job_id, version, content, drive_file_id)
            VALUES (%s, %s, 1, %s, %s)
            """,
            (jd_id, job_id, "Python, PostgreSQL, 3+ years", f"drive-{jd_id}"),
        )
        if include_structured_cv:
            cur.execute(
                """
                INSERT INTO structured_cv (
                    resume_id, revision, data, extracted_text, parser_version, model
                )
                VALUES (%s, 1, %s, 'Python PostgreSQL backend engineer',
                        'live-test', 'fixture')
                """,
                (resume_id, Json(CV_DATA)),
            )
        cur.execute(
            """
            INSERT INTO structured_jd (
                jd_id, revision, data, parser_version, model
            )
            VALUES (%s, 1, %s, 'live-test', 'fixture')
            """,
            (jd_id, Json(JD_DATA)),
        )
    conn.commit()
    return application_id


def test_real_postgres_persists_complete_and_immutable_screening_runs(
    live_db: psycopg2.extensions.connection,
) -> None:
    application_id = _seed_application(live_db)

    first = run_and_persist_application_match(live_db, application_id)
    second = run_and_persist_application_match(live_db, application_id)

    assert first.screening_result_id != second.screening_result_id
    assert first.result.fit_score == second.result.fit_score

    with pytest.raises(psycopg2.errors.RaiseException):
        with live_db.cursor() as cur:
            cur.execute(
                "UPDATE screening_results SET fit_score = 0 WHERE id = %s",
                (first.screening_result_id,),
            )
    live_db.rollback()

    with live_db.cursor() as cur:
        cur.execute(
            """
            SELECT id::text, status, fit_score, scoring_version, explanation,
                   interview_questions
            FROM screening_results
            WHERE application_id = %s
            ORDER BY created_at, id
            """,
            (application_id,),
        )
        rows = cur.fetchall()

    assert len(rows) == 2
    assert {row[0] for row in rows} == {
        first.screening_result_id,
        second.screening_result_id,
    }
    for _, status, score, version, explanation, questions in rows:
        assert status == "COMPLETED"
        assert float(score) == first.result.fit_score
        assert version == first.result.scoring_version
        assert explanation["explanation"]
        assert explanation["skill_assessments"]
        assert len(questions) == 3


def test_real_postgres_rolls_back_when_parsed_cv_is_missing(
    live_db: psycopg2.extensions.connection,
) -> None:
    application_id = _seed_application(live_db, include_structured_cv=False)

    with pytest.raises(ParsedDocumentNotReadyError):
        run_and_persist_application_match(live_db, application_id)

    live_db.rollback()
    with live_db.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) FROM screening_results WHERE application_id = %s",
            (application_id,),
        )
        count = cur.fetchone()[0]
    assert count == 0
