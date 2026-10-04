import os
from pathlib import Path
from uuid import uuid4

import psycopg2
import pytest
from psycopg2 import sql


def test_withdrawn_cv_can_be_reattached_without_losing_history():
    dsn = os.environ.get("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("TEST_DATABASE_URL required for isolated PostgreSQL regression")
    conn = psycopg2.connect(dsn)
    try:
        with conn.cursor() as cur:
            # Isolate the reproduction; roll back schema and rows even on failure.
            schema = "test_reattach_" + uuid4().hex
            cur.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
            cur.execute(sql.SQL("SET LOCAL search_path TO {}, pg_catalog").format(sql.Identifier(schema)))
            cur.execute("""CREATE TABLE job_applications (
                id uuid PRIMARY KEY, candidate_id uuid NOT NULL, job_id uuid NOT NULL,
                resume_id uuid NOT NULL, recruiter_status text NOT NULL,
                CONSTRAINT application_candidate_job_resume_key UNIQUE(candidate_id,job_id,resume_id)
            )""")
            cur.execute("""CREATE UNIQUE INDEX job_applications_active_candidate_job_idx
                ON job_applications(candidate_id,job_id) WHERE recruiter_status <> 'WITHDRAWN'""")
            candidate, job, resume = uuid4(), uuid4(), uuid4()
            params = (str(candidate), str(job), str(resume))
            insert = "INSERT INTO job_applications VALUES (%s,%s,%s,%s,%s)"
            cur.execute(insert, (str(uuid4()), *params, "WITHDRAWN"))
            cur.execute("SAVEPOINT before_repro")
            with pytest.raises(psycopg2.errors.UniqueViolation):
                cur.execute(insert, (str(uuid4()), *params, "REVIEW"))
            cur.execute("ROLLBACK TO SAVEPOINT before_repro")
            migration = Path("migrations/011_resume_reapplication.sql").read_text(encoding="utf-8")
            cur.execute(migration)
            cur.execute(insert, (str(uuid4()), *params, "REVIEW"))
            cur.execute("SAVEPOINT active_duplicate")
            with pytest.raises(psycopg2.errors.UniqueViolation):
                cur.execute(insert, (str(uuid4()), *params, "REVIEW"))
            cur.execute("ROLLBACK TO SAVEPOINT active_duplicate")
            cur.execute("UPDATE job_applications SET recruiter_status='WITHDRAWN' WHERE recruiter_status='REVIEW'")
            cur.execute(insert, (str(uuid4()), *params, "REVIEW"))
            cur.execute("SELECT recruiter_status,count(*) FROM job_applications GROUP BY recruiter_status")
            assert dict(cur.fetchall()) == {"WITHDRAWN": 2, "REVIEW": 1}
    finally:
        conn.rollback()
        conn.close()
