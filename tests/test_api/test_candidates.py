def test_uploaded_candidate_visible_and_decision_persisted(api, workflow, pg_db):
    job_id = workflow["job"]["id"]
    app_id = workflow["upload"]["application_id"]
    response = api.get(f"/api/v1/jobs/{job_id}/candidates")
    assert response.status_code == 200, response.text
    assert len(response.json()) == 1
    assert response.json()[0]["fit_score"] == 100
    decision = {"status": "REJECT", "reason": "Experience needs verification", "reason_category": "EXPERIENCE_GAP"}
    response = api.post(f"/api/v1/applications/{app_id}/decision", json=decision)
    assert response.status_code == 200, response.text
    assert len(api.get(f"/api/v1/jobs/{job_id}/candidates?status=REJECT&search=Applicant").json()) == 1
    with pg_db.cursor() as cur:
        cur.execute("SELECT new_status,actor_id FROM application_status_history WHERE application_id=%s", (app_id,))
        status, actor = cur.fetchone()
        assert status == "REJECT" and actor is not None


def test_unscored_application_has_null_score(api, workflow):
    job = workflow["create_job"]("Another role")
    response = api.post(f"/api/v1/jobs/{job['id']}/applications", json={"resume_id": workflow["upload"]["resume_id"]})
    assert response.status_code == 200
    item = api.get(f"/api/v1/jobs/{job['id']}/candidates").json()[0]
    assert item["fit_score"] is None and item["match_tier"] == "unscored"


def test_remove_candidate_from_library_preserves_application(api, workflow, pg_db):
    application_id = workflow["upload"]["application_id"]
    library = api.get("/api/v1/resumes/library").json()["items"]
    candidate_id = library[0]["candidate_id"]

    response = api.delete(f"/api/v1/resumes/library/{candidate_id}")
    assert response.status_code == 204, response.text
    assert all(item["candidate_id"] != candidate_id for item in api.get("/api/v1/resumes/library").json()["items"])
    with pg_db.cursor() as cur:
        cur.execute("SELECT id FROM job_applications WHERE id=%s", (application_id,))
        assert cur.fetchone() is not None


def test_detach_application_hides_it_without_deleting_cv_and_allows_reattach(api, workflow, pg_db):
    job_id = workflow["job"]["id"]
    old_id = workflow["upload"]["application_id"]
    resume_id = workflow["upload"]["resume_id"]
    assert api.delete(f"/api/v1/applications/{old_id}").status_code == 204
    assert api.get(f"/api/v1/jobs/{job_id}/candidates").json() == []
    with pg_db.cursor() as cur:
        cur.execute("SELECT recruiter_status FROM job_applications WHERE id=%s", (old_id,))
        assert cur.fetchone()[0] == "WITHDRAWN"
        cur.execute("SELECT id FROM candidate_resumes WHERE id=%s", (resume_id,))
        assert cur.fetchone() is not None
    attached = api.post(f"/api/v1/jobs/{job_id}/applications", json={"resume_id": resume_id})
    assert attached.status_code == 200, attached.text
    assert attached.json()["application_id"] != old_id
    assert len(api.get(f"/api/v1/jobs/{job_id}/candidates").json()) == 1



def test_library_removal_cannot_delete_another_recruiters_candidate(api, workflow, pg_db):
    import secrets
    from uuid import uuid4

    from src.services.account_security import token_hash

    actor = str(uuid4())
    token = "rs_" + secrets.token_urlsafe(32)
    with pg_db, pg_db.cursor() as cur:
        cur.execute("INSERT INTO users(id,auth_subject,role,account_status) VALUES (%s,%s,'RECRUITER','ACTIVE')", (actor, actor))
        cur.execute("INSERT INTO auth_sessions(token_hash,user_id,expires_at) VALUES (%s,%s,now()+interval '1 hour')", (token_hash(token), actor))
        cur.execute("SELECT candidate_id FROM job_applications WHERE id=%s", (workflow["upload"]["application_id"],))
        candidate = str(cur.fetchone()[0])
    response = api.delete(f"/api/v1/resumes/library/{candidate}", headers={"Authorization": "Bearer " + token})
    assert response.status_code == 404
    with pg_db.cursor() as cur:
        cur.execute("SELECT current_resume_id FROM candidates WHERE id=%s", (candidate,))
        assert cur.fetchone()[0] is not None
