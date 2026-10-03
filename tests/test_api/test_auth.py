import uuid

import pytest

from src.core.auth import get_hr
from src.main import app


@pytest.fixture
def auth_client(api):
    original = app.dependency_overrides.pop(get_hr, None)
    try:
        yield api
    finally:
        if original is not None:
            app.dependency_overrides[get_hr] = original


def test_signup_login_and_me_flow(auth_client):
    client = auth_client
    email = "test.recruiter@example.com"
    pwd = "SecurePassword123!"

    # 1. Sign up
    res = client.post("/api/v1/auth/signup", json={
        "email": email,
        "password": pwd,
        "full_name": "Nguyễn Văn Tuyển Dụng"
    })
    # If user already existed from a previous run, cleanup or handle
    if res.status_code == 409:
        # User already exists, try logging in
        pass
    else:
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert data["token"].startswith("rs_")
        assert data["user"]["email"] == email
        assert data["user"]["full_name"] == "Nguyễn Văn Tuyển Dụng"

    # 2. Login with correct password
    login_res = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": pwd
    })
    assert login_res.status_code == 200
    token = login_res.json()["token"]
    assert token.startswith("rs_")

    # 3. Login with wrong password
    bad_login = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "WrongPassword!"
    })
    assert bad_login.status_code == 401

    # 4. Check /auth/me with valid token
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["email"] == email

    # 5. Check /auth/me without token
    anon_res = client.get("/api/v1/auth/me")
    assert anon_res.status_code == 401

    # 6. Logout
    logout_res = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert logout_res.status_code == 200

    # 7. Check /auth/me after logout -> should be 401
    me_after = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_after.status_code == 401


def test_google_dev_auth(auth_client):
    client = auth_client
    dev_email = "dev.google@example.com"
    res = client.post("/api/v1/auth/google", json={
        "is_dev_mode": True,
        "email": dev_email,
        "name": "Google Dev User",
        "avatar": "https://example.com/avatar.png"
    })
    assert res.status_code == 403


def test_multi_tenant_signup_and_roles(auth_client):
    client = auth_client
    uniq = str(uuid.uuid4())[:8]
    hr_email = f"hr.{uniq}@acme.com"
    mgr_email = f"mgr.{uniq}@acme.com"
    pwd = "CompanyPassword123!"

    # 1. HR signs up with Acme Corp
    res_hr = client.post("/api/v1/auth/signup", json={
        "email": hr_email,
        "password": pwd,
        "full_name": "Acme HR Lead",
        "company_name": f"Acme Corp {uniq}",
        "role": "RECRUITER"
    })
    assert res_hr.status_code == 200
    hr_data = res_hr.json()
    assert hr_data["user"]["role"] == "RECRUITER"
    assert f"Acme Corp {uniq}" in hr_data["user"]["org_name"]
    acme_org_id = hr_data["user"]["org_id"]
    assert acme_org_id is not None
    hr_token = hr_data["token"]

    # 2. Hiring Manager signs up with the SAME company
    res_mgr = client.post("/api/v1/auth/signup", json={
        "email": mgr_email,
        "password": pwd,
        "full_name": "Acme Engineering Manager",
        "company_name": f"Acme Corp {uniq}",
        "role": "HIRING_MANAGER"
    })
    assert res_mgr.status_code == 200
    mgr_data = res_mgr.json()
    assert mgr_data["user"]["role"] == "HIRING_MANAGER"
    assert mgr_data["user"]["org_id"] == acme_org_id
    mgr_token = mgr_data["token"]

    # 3. Check /auth/members
    members_res = client.get("/api/v1/auth/members", headers={"Authorization": f"Bearer {hr_token}"})
    assert members_res.status_code == 200
    members = members_res.json()
    member_emails = [m["email"] for m in members]
    assert hr_email in member_emails
    assert mgr_email not in member_emails  # A shared company name does not grant access.

    # 4. Check that Hiring Manager cannot create a Job (only HR can create jobs)
    bad_create = client.post("/api/v1/jobs", headers={"Authorization": f"Bearer {mgr_token}"}, json={
        "title": "Engineer",
        "body": "Need 5 years experience in Python"
    })
    assert bad_create.status_code == 403


def test_multi_tenant_recruiter_and_hiring_manager_workflow(auth_client):
    client = auth_client
    import io

    from docx import Document

    uniq = str(uuid.uuid4())[:8]
    hr_email = f"hr.{uniq}@acme.com"
    mgr_email = f"mgr.{uniq}@acme.com"
    pwd = "CompanyPassword123!"

    # 1. Acme HR signs up
    res_hr = client.post("/api/v1/auth/signup", json={
        "email": hr_email,
        "password": pwd,
        "full_name": "Acme HR Lead",
        "company_name": f"Acme Workspace {uniq}",
        "role": "RECRUITER"
    })
    assert res_hr.status_code == 200
    hr_token = res_hr.json()["token"]

    # 2. Acme Hiring Manager signs up for the same company
    res_mgr = client.post("/api/v1/auth/signup", json={
        "email": mgr_email,
        "password": pwd,
        "full_name": "Acme Manager",
        "company_name": f"Acme Workspace {uniq}",
        "role": "HIRING_MANAGER"
    })
    assert res_mgr.status_code == 200
    mgr_token = res_mgr.json()["token"]

    # 3. Acme HR creates a job
    res_job = client.post("/api/v1/jobs", headers={"Authorization": f"Bearer {hr_token}"}, json={
        "title": f"Senior AI Engineer {uniq}",
        "hiring_manager_id": res_mgr.json()["user"]["id"],
        "body": "Yêu cầu Python, FastAPI, Docker, RAG"
    })
    assert res_job.status_code == 201
    job_id = res_job.json()["id"]

    # 4. Upload a CV for this job using HR token
    doc = Document()
    doc.add_paragraph("Kỹ sư AI có kinh nghiệm Python, FastAPI, Docker và kiến trúc RAG.")
    content = io.BytesIO()
    doc.save(content)
    content.seek(0)

    upload_res = client.post(
        "/api/v1/resumes/upload",
        headers={"Authorization": f"Bearer {hr_token}"},
        data={"candidate_name": f"Ứng viên {uniq}", "candidate_email": f"cand.{uniq}@test.com", "job_id": job_id},
        files={"file": ("cv.docx", content.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    )
    assert upload_res.status_code in (200, 201)
    app_id = upload_res.json()["application_id"]

    # 5. Acme Hiring Manager views candidates for this job
    # Because forwarded_to_manager is False, manager gets an empty list
    mgr_cand_res = client.get(f"/api/v1/jobs/{job_id}/candidates", headers={"Authorization": f"Bearer {mgr_token}"})
    assert mgr_cand_res.status_code == 404

    # 6. Acme HR forwards candidate to Manager
    fwd_res = client.post(
        f"/api/v1/applications/{app_id}/forward",
        headers={"Authorization": f"Bearer {hr_token}"},
        json={"notes": "Ứng viên rất mạnh về RAG, nhờ Manager review giúp"}
    )
    assert fwd_res.status_code == 200
    fwd_data = fwd_res.json()
    assert fwd_data["forwarded_to_manager"] is True
    assert "nhờ Manager review giúp" in fwd_data["forwarding_notes"]

    # 7. Acme Hiring Manager views candidates again -> now the candidate is visible!
    mgr_cand_res2 = client.get(f"/api/v1/jobs/{job_id}/candidates", headers={"Authorization": f"Bearer {mgr_token}"})
    assert mgr_cand_res2.status_code == 200
    mgr_cands = mgr_cand_res2.json()
    assert len(mgr_cands) == 1
    assert mgr_cands[0]["application_id"] == app_id
    assert mgr_cands[0]["forwarded_to_manager"] is True

    # 8. Acme Hiring Manager evaluates the candidate
    decision_res = client.post(
        f"/api/v1/applications/{app_id}/manager-decision",
        headers={"Authorization": f"Bearer {mgr_token}"},
        json={"decision": "ACCEPTED", "notes": "Đã xem kỹ CV và evidence, duyệt phỏng vấn vòng 1"}
    )
    assert decision_res.status_code == 200
    decision_data = decision_res.json()
    assert decision_data["manager_decision"] == "ACCEPTED"
    assert decision_data["recruiter_status"] == "SHORTLIST"
    assert decision_data["manager_notes"] == "Đã xem kỹ CV và evidence, duyệt phỏng vấn vòng 1"

    # 9. Acme HR verifies candidate list reflects manager decision
    hr_cand_res = client.get(f"/api/v1/jobs/{job_id}/candidates", headers={"Authorization": f"Bearer {hr_token}"})
    assert hr_cand_res.status_code == 200
    hr_cands = hr_cand_res.json()
    assert len(hr_cands) == 1
    assert hr_cands[0]["manager_decision"] == "ACCEPTED"
    assert hr_cands[0]["manager_notes"] == "Đã xem kỹ CV và evidence, duyệt phỏng vấn vòng 1"
    assert hr_cands[0]["recruiter_status"] == "SHORTLIST"

    # 10. Beta Corp HR signs up
    beta_uniq = str(uuid.uuid4())[:8]
    res_beta = client.post("/api/v1/auth/signup", json={
        "email": f"hr.{beta_uniq}@beta.com",
        "password": pwd,
        "full_name": "Beta HR",
        "company_name": f"Beta Workspace {beta_uniq}",
        "role": "RECRUITER"
    })
    assert res_beta.status_code == 200
    beta_token = res_beta.json()["token"]

    # Beta HR cannot see Acme's job in their job list
    beta_jobs_res = client.get("/api/v1/jobs", headers={"Authorization": f"Bearer {beta_token}"})
    assert beta_jobs_res.status_code == 200
    beta_job_ids = [j["id"] for j in beta_jobs_res.json()]
    assert job_id not in beta_job_ids

