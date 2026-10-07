"""Run against TEST_DATABASE_URL (a disposable PostgreSQL database)."""
from uuid import uuid4

from fastapi.testclient import TestClient
from psycopg2.extras import Json

from src.core.auth import get_authenticated_user
from src.core.database import get_db
from src.main import app


def test_summary_and_same_job_feedback_obey_resource_access(pg_db):
    hr_a, hr_b, hm_a, hm_b = [str(uuid4()) for _ in range(4)]
    job_a, job_b = str(uuid4()), str(uuid4())
    with pg_db, pg_db.cursor() as cur:
        for uid, role in [(hr_a, "RECRUITER"), (hr_b, "RECRUITER"), (hm_a, "HIRING_MANAGER"), (hm_b, "HIRING_MANAGER")]:
            cur.execute("INSERT INTO users(id,auth_subject,role) VALUES (%s,%s,%s)", (uid, uid, role))
        for jid, hr in [(job_a, hr_a), (job_b, hr_b)]:
            cur.execute("INSERT INTO jobs(id,title,recruiter_id) VALUES (%s,'Same title',%s)", (jid, hr))
        for jid, hm, label, decision in [
            (job_a, hm_a, "visible-a", "REJECTED"),
            (job_a, hm_b, "private-other-manager", "REJECTED"),
            (job_b, hm_b, "private-other-recruiter", "REJECTED"),
            (job_a, hm_a, "recruiter-only-reject", "PENDING"),
        ]:
            cid, rid = str(uuid4()), str(uuid4())
            cur.execute("INSERT INTO candidates(id,full_name,email) VALUES (%s,%s,%s)", (cid, label, cid + "@example.com"))
            cur.execute("INSERT INTO candidate_resumes(id,candidate_id,drive_file_id,file_name,mime_type,size_bytes,content_sha256,cv_version) "
                        "VALUES (%s,%s,%s,'cv.pdf','application/pdf',100,%s,1)", (rid, cid, str(uuid4()), "a" * 64))
            cur.execute("INSERT INTO job_applications(candidate_id,resume_id,job_id,recruiter_status,forwarded_to_manager,"
                        "forwarded_to_user_id,manager_decision,manager_notes,manager_reviewed_at,manager_rejection_reasons) "
                        "VALUES (%s,%s,%s,'REJECT',true,%s,%s,%s,now(),%s)",
                        (cid, rid, jid, hm, decision, label,
                         Json([{"category": "SKILL_GAP", "subject": label, "evidence": label}])))

    def connection():
        with pg_db:
            yield pg_db

    user = {"id": hr_a, "role": "RECRUITER"}
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_authenticated_user] = lambda: user
    app.dependency_overrides[get_db] = connection
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/manager-insights/summary")
            assert response.status_code == 200
            assert response.json()["meta"]["total_decisions"] == 2
            assert "private-other-recruiter" not in response.text
            assert "recruiter-only-reject" not in response.text
            assert client.get(f"/api/v1/manager-insights/jobs/{job_b}").status_code == 404

            user.update(id=hm_a, role="HIRING_MANAGER")
            response = client.get("/api/v1/manager-insights/summary")
            assert response.status_code == 200
            assert response.json()["meta"]["total_decisions"] == 1
            assert "private-other-manager" not in response.text
            assert "private-other-recruiter" not in response.text
            response = client.get(f"/api/v1/manager-insights/jobs/{job_a}")
            assert response.status_code == 200
            assert response.json()["guidelines"]["rejected_count"] == 1
            assert "private-other-manager" not in response.text
    finally:
        app.dependency_overrides = previous
