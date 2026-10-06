from uuid import uuid4

import pytest
from fastapi import HTTPException

from src.api.routes.candidates import get_all_candidate_results
from src.services.screening_service import list_applications_for_job


def test_results_ignore_deleted_jobs_and_keep_their_applications(pg_db):
    user_id, candidate_id, resume_id, active_job, deleted_job = (
        str(uuid4()) for _ in range(5)
    )
    with pg_db.cursor() as cur:
        cur.execute(
            "INSERT INTO users(id,auth_subject,role) VALUES (%s,%s,'HR_MANAGER')",
            (user_id, user_id),
        )
        cur.execute(
            "INSERT INTO candidates(id,full_name,email) VALUES (%s,'Applicant','results@example.com')",
            (candidate_id,),
        )
        cur.execute(
            "INSERT INTO candidate_resumes(id,candidate_id,drive_file_id,file_name,mime_type,"
            "size_bytes,content_sha256,cv_version) VALUES (%s,%s,%s,'cv.pdf','application/pdf',1,%s,1)",
            (resume_id, candidate_id, resume_id, 'a' * 64),
        )
        for job_id in (active_job, deleted_job):
            cur.execute(
                "INSERT INTO jobs(id,title,recruiter_id,status) VALUES (%s,'Engineer',%s,'OPEN')",
                (job_id, user_id),
            )
            cur.execute(
                "INSERT INTO job_applications(candidate_id,resume_id,job_id) VALUES (%s,%s,%s)",
                (candidate_id, resume_id, job_id),
            )
        cur.execute("UPDATE jobs SET deleted_at=now(),status='CLOSED' WHERE id=%s", (deleted_job,))

    user = {'id': user_id, 'role': 'HR_MANAGER'}
    results = get_all_candidate_results(conn=pg_db, current_user=user)
    assert [str(item['job_id']) for item in results] == [active_job]

    with pytest.raises(HTTPException) as error:
        list_applications_for_job(deleted_job, conn=pg_db, current_user=user)
    assert error.value.status_code == 404

    with pg_db.cursor() as cur:
        cur.execute("SELECT count(*) FROM job_applications WHERE job_id=%s", (deleted_job,))
        assert cur.fetchone()[0] == 1
