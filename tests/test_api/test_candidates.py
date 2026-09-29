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
