from __future__ import annotations

from uuid import uuid4

import psycopg2
import pymupdf
import pytest
from psycopg2.extras import Json

from src.models.cv import CVSkill, PersonalInfo, StructuredCV
from src.models.jd import ExperienceRequirement, SkillRequirement, StructuredJD
from src.models.processing import RAGSearchRequest
from src.services.document_processing_pipeline import (
    process_jd_document,
    process_resume_document,
    search_document_knowledge,
)
from src.services.matching_persistence import (
    ParsedDocumentNotReadyError,
    ScreeningRunConflictError,
    _claim_run,
    _release_run,
    run_and_persist_application_match,
)

pytestmark = [pytest.mark.live, pytest.mark.live_db]


def test_repeated_matching_reuses_immutable_criterion_identities(live_db):
    application_id = _seed_application(live_db)
    first = run_and_persist_application_match(live_db, application_id)
    second = run_and_persist_application_match(live_db, application_id)
    with live_db.cursor() as cur:
        cur.execute("SELECT count(*),count(DISTINCT criterion_id) FROM criterion_results "
                    "WHERE screening_result_id=ANY(%s::uuid[])",
                    ([first.screening_result_id, second.screening_result_id],))
        rows, identities = cur.fetchone()
    assert rows == 2 * len(first.result.criteria)
    assert identities == len(first.result.criteria)


def test_run_lease_blocks_second_connection_and_is_released(live_db):
    application_id = _seed_application(live_db)
    run_key = uuid4()
    owner = _claim_run(live_db, application_id, run_key)
    other = psycopg2.connect(live_db.dsn)
    try:
        with pytest.raises(ScreeningRunConflictError):
            _claim_run(other, application_id, run_key)
        _release_run(live_db, run_key, owner)
        second_owner = _claim_run(other, application_id, run_key)
        assert second_owner != owner
        _release_run(other, run_key, second_owner)
    finally:
        _release_run(live_db, run_key, owner)
        other.close()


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


def _seed_application(
    conn,
    *,
    include_structured_cv: bool = True,
    include_structured_jd: bool = True,
) -> str:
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
            (
                jd_id,
                job_id,
                "JOB DESCRIPTION Backend role. JOB RESPONSIBILITIES Build reliable APIs. "
                "JOB REQUIREMENTS Required skills: Python and PostgreSQL. Three years experience.",
                f"drive-{jd_id}",
            ),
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
        if include_structured_jd:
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


class FakeCVParser:
    async def parse(self, text: str) -> StructuredCV:
        return StructuredCV(
            personal_info=PersonalInfo(full_name="Persistence Candidate"),
            total_experience_years=4,
            skills=[CVSkill(name="Python"), CVSkill(name="PostgreSQL")],
        )


class FakeJDParser:
    async def parse(self, text: str) -> StructuredJD:
        return StructuredJD(
            job_title="Python Backend Engineer",
            required_skills=[
                SkillRequirement(name="Python"),
                SkillRequirement(name="PostgreSQL"),
            ],
            preferred_skills=[SkillRequirement(name="Docker")],
            experience_requirements=[ExperienceRequirement(minimum_years_total=3)],
        )


class FakeEmbeddings:
    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0, 0.0] for _ in texts]

    async def aembed_query(self, text: str) -> list[float]:
        return [1.0, 0.0, 0.0]


def _cv_pdf() -> bytes:
    text = (
        "PERSISTENCE CANDIDATE\nTECHNICAL SKILLS\nPython, PostgreSQL and Docker.\n"
        "WORK EXPERIENCE\nBackend Engineer from 2021 to present building production APIs.\n"
        "EDUCATION\nBachelor of Computer Science."
    )
    document = pymupdf.open()
    page = document.new_page()
    page.insert_textbox(pymupdf.Rect(40, 40, 550, 800), text, fontsize=10)
    content = document.tobytes()
    document.close()
    return content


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


@pytest.mark.asyncio
async def test_real_postgres_runs_file_to_rag_to_matching_pipeline(
    live_db: psycopg2.extensions.connection,
) -> None:
    application_id = _seed_application(
        live_db,
        include_structured_cv=False,
        include_structured_jd=False,
    )
    with live_db.cursor() as cur:
        cur.execute(
            """
            SELECT a.resume_id::text, jd.id::text
            FROM job_applications a
            JOIN LATERAL (
                SELECT id FROM jds WHERE job_id = a.job_id
                ORDER BY version DESC LIMIT 1
            ) jd ON TRUE
            WHERE a.id = %s
            """,
            (application_id,),
        )
        resume_id, jd_id = cur.fetchone()

    cv_result = await process_resume_document(
        live_db,
        resume_id,
        _cv_pdf(),
        parser=FakeCVParser(),
        embed=True,
        embedding_client=FakeEmbeddings(),
    )
    jd_result = await process_jd_document(
        live_db,
        jd_id,
        parser=FakeJDParser(),
        embed=True,
        embedding_client=FakeEmbeddings(),
    )
    retrieval = await search_document_knowledge(
        live_db,
        RAGSearchRequest(query="Python PostgreSQL backend"),
        embedding_client=FakeEmbeddings(),
    )
    screening = run_and_persist_application_match(live_db, application_id)

    assert cv_result.status == "READY"
    assert jd_result.status == "READY"
    assert cv_result.embedded_chunk_count == cv_result.chunk_count
    assert jd_result.embedded_chunk_count == jd_result.chunk_count
    assert {item.source_type.value for item in retrieval.results} == {"cv", "jd"}
    assert screening.result.fit_score > 0
