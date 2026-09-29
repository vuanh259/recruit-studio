def test_rejected_cv_rediscovery_and_attach_without_refreshing_upload(api, workflow, pg_db):
    uploaded = workflow["upload"]
    api.post(
        f"/api/v1/applications/{uploaded['application_id']}/decision",
        json={"status": "REJECT", "reason": "Consider for another job"},
    )
    pool = api.get("/api/v1/talent-pool?search=Applicant")
    assert pool.status_code == 200, pool.text
    assert len(pool.json()) == 1
    job = workflow["create_job"]("New Python job")
    response = api.get(f"/api/v1/jds/{job['jd_id']}/recommendations")
    assert response.status_code == 200, response.text
    assert response.json()["total_matches"] == 1
    with pg_db.cursor() as cur:
        cur.execute("SELECT last_uploaded_at FROM candidate_resumes WHERE id=%s", (uploaded["resume_id"],))
        original_time = cur.fetchone()[0]
    payload = {"resume_id": uploaded["resume_id"]}
    first = api.post(f"/api/v1/jobs/{job['id']}/applications", json=payload)
    second = api.post(f"/api/v1/jobs/{job['id']}/applications", json=payload)
    assert first.status_code == second.status_code == 200
    assert first.json()["application_id"] == second.json()["application_id"]
    with pg_db.cursor() as cur:
        cur.execute("SELECT last_uploaded_at FROM candidate_resumes WHERE id=%s", (uploaded["resume_id"],))
        assert cur.fetchone()[0] == original_time
    assert api.get(f"/api/v1/jds/{job['jd_id']}/recommendations").json()["total_matches"] == 0
