def test_questions_scores_persist_and_regeneration_is_safe(api, workflow, monkeypatch):
    from src.services import interview_service

    monkeypatch.setattr(interview_service, "_llm_enabled", lambda: False)
    app_id = workflow["upload"]["application_id"]
    url = f"/api/v1/applications/{app_id}"
    assert api.post(url + "/interviews/generate").status_code == 409
    assert api.post(url + "/decision", json={"status": "SHORTLIST", "reason": "Đủ điều kiện phỏng vấn"}).status_code == 200
    generated = api.post(url + "/interviews/generate")
    assert generated.status_code == 200, generated.text
    questions = generated.json()
    assert {q["level"] for q in questions} == {1, 2, 3}
    assert all("Python" in q["question"] or "SQL" in q["question"] for q in questions)
    assert all("Applicant has Python and SQL experience" in q["question"] for q in questions)
    question_id = questions[0]["id"]
    variant = api.post(f"/api/v1/interviews/{question_id}/variant")
    assert variant.status_code == 200 and variant.json()["variant_version"] == 1
    assert variant.json()["question"] != questions[0]["question"]
    score = api.put(f"/api/v1/interviews/{question_id}/score", json={"score": 5, "notes": "Verified"})
    assert score.status_code == 200 and score.json()["interviewer_id"] is not None
    assert api.post(f"/api/v1/interviews/{question_id}/variant").status_code == 409
    again = api.post(url + "/interviews/generate").json()
    assert again[0]["id"] == question_id and again[0]["score"] == 5
    summary = api.get(url + "/scorecard").json()
    assert summary["total_questions"] == 3 and summary["answered_questions"] == 1
    assert summary["average_score"] == 5
    assert api.put(f"/api/v1/interviews/{question_id}/score", json={"score": 6}).status_code == 422
