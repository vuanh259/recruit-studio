import sys
import os
sys.path.insert(0, os.path.abspath('.'))
sys.stdout.reconfigure(encoding='utf-8')

from uuid import uuid4
from src.core.database import get_db
from src.services.db_utils import execute, one, rows
from src.services.job_service import create_job, list_jobs, get_job, update_job
from src.services.screening_service import (
    forward_application_to_manager,
    submit_manager_decision,
    list_applications_for_job,
)
from src.models.schemas import JobCreate, ForwardToManagerRequest, ManagerDecisionRequest

for conn in get_db():
    print("Testing HR -> Hiring Manager collaboration flow on real DB...")
    
    # 1. Create unique test users
    hr_uid = str(uuid4())
    hm_uid = str(uuid4())
    org_id = str(uuid4())
    
    execute(conn, "INSERT INTO organizations(id, name, slug) VALUES (%s, %s, %s)",
            (org_id, "Test Org", f"test-org-{hr_uid[:8]}"))
    execute(conn, "INSERT INTO users(id, auth_subject, email, full_name, role, org_id) VALUES (%s, %s, %s, %s, %s, %s)",
            (hr_uid, hr_uid, f"hr_{hr_uid[:6]}@test.local", "Test HR Leader", "RECRUITER", org_id))
    execute(conn, "INSERT INTO users(id, auth_subject, email, full_name, role, org_id) VALUES (%s, %s, %s, %s, %s, %s)",
            (hm_uid, hm_uid, f"hm_{hm_uid[:6]}@test.local", "Test Hiring Manager", "HIRING_MANAGER", org_id))
    
    hr_user = {"id": hr_uid, "role": "RECRUITER", "org_id": org_id}
    hm_user = {"id": hm_uid, "role": "HIRING_MANAGER", "org_id": org_id}
    
    # 2. HR creates JD assigning hiring manager by email
    job_payload = JobCreate(
        title="Test Senior AI Engineer",
        department="Engineering",
        body="Experience in Python, LLM and FastAPI",
        hiring_manager_id=f"hm_{hm_uid[:6]}@test.local",
    )
    job = create_job(job_payload, conn, hr_uid, org_id)
    print(f"Created Job: {job.id}, HM ID: {job.hiring_manager_id}")
    assert str(job.hiring_manager_id) == hm_uid, f"Expected {hm_uid}, got {job.hiring_manager_id}"
    
    # 3. Create candidate, resume, and application
    cand_id = str(uuid4())
    resume_id = str(uuid4())
    app_id = str(uuid4())
    
    execute(conn, "INSERT INTO candidates(id, full_name, email) VALUES (%s, %s, %s)",
            (cand_id, "Test Candidate", f"cand_{cand_id[:6]}@test.local"))
    execute(conn, "INSERT INTO candidate_resumes(id, candidate_id, drive_file_id, file_name, mime_type, size_bytes, content_sha256, cv_version) "
                  "VALUES (%s, %s, %s, %s, %s, %s, %s, 1)",
            (resume_id, cand_id, str(uuid4()), "cv.pdf", "application/pdf", 1000, "a" * 64))
    execute(conn, "INSERT INTO job_applications(id, candidate_id, resume_id, job_id, org_id, recruiter_status) "
                  "VALUES (%s, %s, %s, %s, %s, 'SHORTLIST')",
            (app_id, cand_id, resume_id, str(job.id), org_id))
    
    # Verify HM does not see the job yet (no forwarded applications)
    hm_jobs_before = list_jobs(conn, current_user=hm_user)
    assert len(hm_jobs_before) == 0, f"HM should have 0 jobs before forward, got {len(hm_jobs_before)}"
    print("HM has 0 jobs before forwarding: PASS")
    
    # 4. HR forwards application to Hiring Manager
    fwd_payload = ForwardToManagerRequest(notes="Please evaluate this profile for our AI team.")
    fwd_res = forward_application_to_manager(app_id, fwd_payload, conn, hr_uid)
    print(f"Forward Result: {fwd_res}")
    assert fwd_res["forwarded_to_manager"] is True
    assert fwd_res["forwarded_to_user_id"] == hm_uid
    assert fwd_res["recipient_name"] == "Test Hiring Manager"
    print("Forward application: PASS")
    
    # 5. HM now lists jobs
    hm_jobs = list_jobs(conn, current_user=hm_user)
    assert len(hm_jobs) == 1, f"HM should have 1 job now, got {len(hm_jobs)}"
    assert str(hm_jobs[0].id) == str(job.id)
    assert hm_jobs[0].total_applications == 1
    assert hm_jobs[0].recruiter_name == "Test HR Leader"
    print(f"HM lists forwarded jobs: PASS (Found job: '{hm_jobs[0].title}', total apps: {hm_jobs[0].total_applications})")
    
    # 6. HM lists applications for this job
    hm_apps = list_applications_for_job(job.id, conn=conn, current_user=hm_user)
    assert len(hm_apps) == 1, f"HM should see 1 application, got {len(hm_apps)}"
    app_data = hm_apps[0]
    assert app_data["candidate_name"] == "Test Candidate"
    assert app_data["forwarded_to_manager"] is True
    assert app_data["forwarding_notes"] == "Please evaluate this profile for our AI team."
    assert app_data["sender_name"] == "Test HR Leader"
    assert app_data["manager_decision"] == "PENDING"
    print(f"HM views candidate: PASS (Candidate: '{app_data['candidate_name']}', Notes: '{app_data['forwarding_notes']}')")
    
    # 7. HM submits decision: ACCEPTED
    dec_payload = ManagerDecisionRequest(decision="ACCEPTED", notes="Strong candidate, schedule technical interview.")
    dec_res = submit_manager_decision(app_id, dec_payload, conn, hm_uid)
    print(f"Manager Decision Result: {dec_res}")
    assert dec_res["manager_decision"] == "ACCEPTED"
    assert dec_res["recruiter_status"] == "SHORTLIST"
    
    # 8. HR views applications again and sees manager decision
    hr_apps = list_applications_for_job(job.id, conn=conn, current_user=hr_user)
    assert len(hr_apps) == 1
    assert hr_apps[0]["manager_decision"] == "ACCEPTED"
    assert hr_apps[0]["manager_notes"] == "Strong candidate, schedule technical interview."
    print("HR views candidate and confirms manager decision: PASS")
    
    print("\nALL BACKEND COLLABORATION TESTS PASSED SUCCESSFULLY!")
    break
