import pytest

from src.services.mock_store import mock_store


@pytest.mark.asyncio
async def test_get_and_generate_interview_questions(client):
    app_id = list(mock_store.applications.keys())[0]

    # Get questions
    get_res = await client.get(f"/api/v1/applications/{app_id}/interviews")
    assert get_res.status_code == 200
    questions = get_res.json()
    assert isinstance(questions, list)
    assert len(questions) >= 3

    # Check 3 levels: 1, 2, 3
    levels = {q["level"] for q in questions}
    assert {1, 2, 3}.issubset(levels)

    # Regenerate all questions
    gen_res = await client.post(f"/api/v1/applications/{app_id}/interviews/generate")
    assert gen_res.status_code == 200
    new_questions = gen_res.json()
    assert len(new_questions) == 3


@pytest.mark.asyncio
async def test_regenerate_variant_and_submit_score(client):
    app_id = list(mock_store.applications.keys())[0]
    get_res = await client.get(f"/api/v1/applications/{app_id}/interviews")
    target_q = get_res.json()[0]
    q_id = target_q["id"]

    # Regenerate variant
    var_res = await client.post(f"/api/v1/interviews/{q_id}/variant")
    assert var_res.status_code == 200
    updated_q = var_res.json()
    assert updated_q["variant_version"] == target_q["variant_version"] + 1
    assert "Biến thể" in updated_q["question"]

    # Submit score 1-5
    score_payload = {"score": 5, "notes": "Ứng viên trả lời rất lưu loát và chuẩn xác"}
    score_res = await client.put(f"/api/v1/interviews/{q_id}/score", json=score_payload)
    assert score_res.status_code == 200
    assert score_res.json()["score"] == 5
    assert score_res.json()["notes"] == score_payload["notes"]


@pytest.mark.asyncio
async def test_get_scorecard_summary(client):
    app_id = list(mock_store.applications.keys())[0]
    res = await client.get(f"/api/v1/applications/{app_id}/scorecard")
    assert res.status_code == 200
    scorecard = res.json()
    assert "average_score" in scorecard
    assert "level1_average" in scorecard
    assert "level2_average" in scorecard
    assert "level3_average" in scorecard
    assert scorecard["total_questions"] >= 3
