def test_funnel_does_not_multiply_by_questions_and_reasons_are_scoped(api, workflow):
    app_id = workflow["upload"]["application_id"]
    job_id = workflow["job"]["id"]
    other = workflow["create_job"]("Other campaign")
    api.post(f"/api/v1/applications/{app_id}/decision", json={"status": "SHORTLIST", "reason": "Đủ điều kiện phỏng vấn"})
    questions = api.post(f"/api/v1/applications/{app_id}/interviews/generate").json()
    api.put(f"/api/v1/interviews/{questions[0]['id']}/score", json={"score": 5})
    response = api.get(f"/api/v1/analytics/campaign/{job_id}")
    assert response.status_code == 200, response.text
    funnel = response.json()["funnel"]
    assert funnel["total_applications"] == 1
    assert funnel["screened_count"] == 1
    assert funnel["interviewed_count"] == 1
    assert funnel["offer_ready_count"] == 0
    for question in questions:
        api.put(f"/api/v1/interviews/{question['id']}/score", json={"score": 5})
    assert api.get(f"/api/v1/analytics/campaign/{job_id}").json()["funnel"]["offer_ready_count"] == 1
    api.post(
        f"/api/v1/applications/{app_id}/decision",
        json={"status": "REJECT", "reason": "Gap", "reason_category": "SKILL_GAP"},
    )
    assert api.get(f"/api/v1/analytics/campaign/{job_id}").json()["rejection_reasons"][0]["count"] == 1
    assert api.get(f"/api/v1/analytics/campaign/{job_id}").json()["funnel"]["offer_ready_count"] == 0
    assert api.get(f"/api/v1/analytics/campaign/{other['id']}").json()["rejection_reasons"] == []
