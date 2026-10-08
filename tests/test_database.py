"""Real PostgreSQL/pgvector checks, enabled only with TEST_DATABASE_URL.

Use a disposable local database. Each test creates/drops its own random schema.
The vector extension must already be installed in public by the test DB owner.
"""

import io
import os
from unittest.mock import MagicMock
from uuid import uuid4

import psycopg2
import pytest
from fastapi import UploadFile
from psycopg2 import sql
from starlette.datastructures import Headers

from scripts.migrate import migrate
from src.api.routes import resumes


@pytest.fixture
def db():
    dsn = os.environ.get("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Set TEST_DATABASE_URL to a disposable PostgreSQL database with pgvector")
    conn = psycopg2.connect(dsn)
    schema = "test_recruitment_" + uuid4().hex
    try:
        migrate(dsn, schema)
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
            assert cur.fetchone(), "Install vector in public on the test database first"
            cur.execute(sql.SQL("SET search_path TO {}, public").format(sql.Identifier(schema)))
        conn.commit()
        yield conn
    finally:
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))
        conn.commit()
        conn.close()


def seed(cur):
    cur.execute("INSERT INTO candidates(full_name,email) VALUES ('A','a@example.com') RETURNING id")
    candidate = cur.fetchone()[0]
    cur.execute("INSERT INTO candidates(full_name,email) VALUES ('B','b@example.com') RETURNING id")
    other = cur.fetchone()[0]
    cur.execute("INSERT INTO jobs(title,status) VALUES ('Developer','OPEN') RETURNING id")
    job = cur.fetchone()[0]
    cur.execute(
        "INSERT INTO candidate_resumes(candidate_id,drive_file_id,file_name,mime_type,size_bytes,content_sha256,cv_version) "
        "VALUES (%s,'drive-1','cv.pdf','application/pdf',10,%s,1) RETURNING id",
        (candidate, "a" * 64),
    )
    resume = cur.fetchone()[0]
    return candidate, other, job, resume


def test_application_rejects_another_candidates_cv(db):
    with db.cursor() as cur:
        _, other, job, resume = seed(cur)
        with pytest.raises(psycopg2.errors.ForeignKeyViolation):
            cur.execute(
                "INSERT INTO job_applications(candidate_id,resume_id,job_id) VALUES (%s,%s,%s)", (other, resume, job)
            )


def test_duplicate_application_rejected(db):
    with db.cursor() as cur:
        candidate, _, job, resume = seed(cur)
        statement = "INSERT INTO job_applications(candidate_id,resume_id,job_id) VALUES (%s,%s,%s)"
        cur.execute(statement, (candidate, resume, job))
        with pytest.raises(psycopg2.errors.UniqueViolation):
            cur.execute(statement, (candidate, resume, job))


@pytest.mark.parametrize(
    "age,eligible",
    [
        ("interval '10 days'", True),
        ("interval '1 month'", True),
        ("interval '1 month' + interval '1 second'", False),
        ("interval '-1 day'", False),
    ],
)
def test_rejected_cv_calendar_month_window(db, age, eligible):
    with db.cursor() as cur:
        candidate, _, job, resume = seed(cur)
        cur.execute("UPDATE candidates SET current_resume_id = %s WHERE id = %s", (resume, candidate))
        cur.execute(
            "INSERT INTO job_applications(candidate_id,resume_id,job_id,recruiter_status) VALUES (%s,%s,%s,'REJECT')",
            (candidate, resume, job),
        )
        # age is a fixed test parameter, not external input. Use the same UTC calendar basis.
        cur.execute(
            "UPDATE candidate_resumes SET last_uploaded_at = "
            "((now() AT TIME ZONE 'UTC' - (" + age + ")) AT TIME ZONE 'UTC') WHERE id = %s",
            (resume,),
        )
        cur.execute("SELECT resume_id FROM recent_rejected_cvs")
        assert bool(cur.fetchall()) is eligible
        cur.execute("SELECT 1 FROM candidate_resumes WHERE id = %s", (resume,))
        assert cur.fetchone()  # Expiry never deletes the stored CV.


def test_non_rejected_and_superseded_cvs_not_in_pool(db):
    with db.cursor() as cur:
        candidate, _, job, resume = seed(cur)
        cur.execute("UPDATE candidates SET current_resume_id = %s WHERE id = %s", (resume, candidate))
        cur.execute(
            "INSERT INTO job_applications(candidate_id,resume_id,job_id) VALUES (%s,%s,%s)", (candidate, resume, job)
        )
        cur.execute("SELECT 1 FROM recent_rejected_cvs")
        assert cur.fetchone() is None
        cur.execute("UPDATE job_applications SET recruiter_status = 'REJECT'")
        cur.execute("UPDATE candidates SET current_resume_id = NULL WHERE id = %s", (candidate,))
        cur.execute("SELECT 1 FROM recent_rejected_cvs")
        assert cur.fetchone() is None


def test_current_cv_cannot_belong_to_another_candidate(db):
    with db.cursor() as cur:
        _, other, _, resume = seed(cur)
        with pytest.raises(psycopg2.errors.ForeignKeyViolation):
            cur.execute("UPDATE candidates SET current_resume_id = %s WHERE id = %s", (resume, other))


def test_hr_new_cv_replaces_library_entry_and_retains_old_submission(db, monkeypatch):
    with db.cursor() as cur:
        cur.execute("INSERT INTO jobs(title,status) VALUES ('Developer','OPEN') RETURNING id")
        job = cur.fetchone()[0]
    drive = MagicMock()
    drive.generate_file_id.side_effect = ["first-file", "second-file", "retry-file"]
    monkeypatch.setattr(resumes, "drive_service", drive)

    def upload(content, email):
        return resumes.upload_cv(
            candidate_name="Applicant",
            candidate_email=email,
            job_id=job,
            file=UploadFile(
                file=io.BytesIO(content), filename="cv.pdf", headers=Headers({"content-type": "application/pdf"})
            ),
            conn=db,
        )

    first = upload(b"%PDF-1.7 old skills", "PERSON@example.com")
    # Replacement is an explicit withdrawal/new submission, never an implicit
    # overwrite of the existing application or its screening history.
    with db, db.cursor() as cur:
        cur.execute("UPDATE job_applications SET recruiter_status='WITHDRAWN' WHERE id=%s",
                    (first["application_id"],))
    second = upload(b"%PDF-1.7 new skills", " person@example.com ")
    retry = upload(b"%PDF-1.7 new skills", "person@example.com")
    assert first["candidate_id"] == second["candidate_id"]
    assert first["application_id"] != second["application_id"]
    assert second["application_id"] == retry["application_id"]
    assert second["cv_version"] == 2
    assert drive.upload_document.call_count == 2
    with db.cursor() as cur:
        cur.execute("SELECT resume_id FROM candidate_library")
        assert cur.fetchall() == [(second["resume_id"],)]
        cur.execute("SELECT resume_id FROM job_applications WHERE id = %s", (first["application_id"],))
        assert cur.fetchone()[0] == first["resume_id"]
        cur.execute("SELECT processing_status FROM candidate_resumes WHERE id = %s", (second["resume_id"],))
        assert cur.fetchone()[0] == "PENDING"


def test_resume_source_immutable_but_processing_status_mutable(db):
    with db.cursor() as cur:
        _, _, _, resume = seed(cur)
        cur.execute("UPDATE candidate_resumes SET processing_status = 'READY' WHERE id = %s", (resume,))
        with pytest.raises(psycopg2.errors.RaiseException):
            cur.execute("UPDATE candidate_resumes SET drive_file_id = 'replacement' WHERE id = %s", (resume,))


def test_vector_dimension_mismatch_rejected(db):
    with db.cursor() as cur:
        cur.execute("INSERT INTO domain_knowledge(source_uri,version,content) VALUES ('test',1,'text') RETURNING id")
        knowledge = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO document_chunks(knowledge_id,chunk_index,content) VALUES (%s,0,'text') RETURNING id",
            (knowledge,),
        )
        chunk = cur.fetchone()[0]
        cur.execute("INSERT INTO embedding_models(name,revision,dimensions) VALUES ('test','1',3) RETURNING id")
        model = cur.fetchone()[0]
        with pytest.raises(psycopg2.errors.CheckViolation):
            cur.execute(
                "INSERT INTO chunk_embeddings(chunk_id,model_id,dimensions,embedding) VALUES (%s,%s,3,'[1,2]')",
                (chunk, model),
            )


def seed_run(cur):
    candidate, _, job, resume = seed(cur)
    cur.execute(
        "INSERT INTO job_applications(candidate_id,resume_id,job_id) VALUES (%s,%s,%s) RETURNING id",
        (candidate, resume, job),
    )
    application = cur.fetchone()[0]
    cur.execute("INSERT INTO jds(job_id,version,content) VALUES (%s,1,'Developer') RETURNING id", (job,))
    jd = cur.fetchone()[0]
    cur.execute(
        "INSERT INTO structured_cv(resume_id,revision,data,extracted_text,parser_version,model) "
        "VALUES (%s,1,'{}','CV','v1','test') RETURNING id",
        (resume,),
    )
    cv_parse = cur.fetchone()[0]
    cur.execute(
        "INSERT INTO structured_jd(jd_id,revision,data,parser_version,model) "
        "VALUES (%s,1,'{}','v1','test') RETURNING id",
        (jd,),
    )
    jd_parse = cur.fetchone()[0]
    cur.execute(
        "INSERT INTO screening_results(application_id,resume_id,job_id,jd_id,structured_cv_id,structured_jd_id,"
        "run_key,scoring_version,scoring_config,analyzer_model,prompt_version) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,'v1','{}','test','v1') RETURNING id",
        (application, resume, job, jd, cv_parse, jd_parse, str(uuid4())),
    )
    return cur.fetchone()[0]


def test_score_range(db):
    with db.cursor() as cur:
        run = seed_run(cur)
        with pytest.raises(psycopg2.errors.CheckViolation):
            cur.execute("UPDATE screening_results SET fit_score = 101 WHERE id = %s", (run,))


def test_completed_score_cannot_be_overwritten(db):
    with db.cursor() as cur:
        run = seed_run(cur)
        cur.execute(
            "UPDATE screening_results SET fit_score = 80, status = 'COMPLETED', completed_at = now() WHERE id = %s",
            (run,),
        )
        with pytest.raises(psycopg2.errors.RaiseException):
            cur.execute("UPDATE screening_results SET fit_score = 90 WHERE id = %s", (run,))


def test_screening_cannot_reference_jd_from_other_job(db):
    with db.cursor() as cur:
        run = seed_run(cur)
        cur.execute("INSERT INTO jobs(title) VALUES ('Other job') RETURNING id")
        other_job = cur.fetchone()[0]
        cur.execute("INSERT INTO jds(job_id,version,content) VALUES (%s,1,'Other JD') RETURNING id", (other_job,))
        other_jd = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO structured_jd(jd_id,revision,data,parser_version,model) "
            "VALUES (%s,1,'{}','v1','test') RETURNING id",
            (other_jd,),
        )
        other_parse = cur.fetchone()[0]
        with pytest.raises(psycopg2.errors.ForeignKeyViolation):
            cur.execute(
                "INSERT INTO screening_results(application_id,resume_id,job_id,jd_id,structured_cv_id,structured_jd_id,"
                "run_key,scoring_version,scoring_config,analyzer_model,prompt_version) "
                "SELECT application_id,resume_id,job_id,%s,structured_cv_id,%s,%s,scoring_version,scoring_config,"
                "analyzer_model,prompt_version FROM screening_results WHERE id = %s",
                (other_jd, other_parse, str(uuid4()), run),
            )
