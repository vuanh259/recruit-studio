import pytest

from src.services.mock_store import DEFAULT_AI_JOB_ID, mock_store


@pytest.mark.asyncio
async def test_get_job_candidates_list(client):
    response = await client.get(f"/api/v1/jobs/{DEFAULT_AI_JOB_ID}/candidates")
    assert response.status_code == 200
    candidates = response.json()
    assert isinstance(candidates, list)
    assert len(candidates) >= 4

    names = [c["candidate_name"] for c in candidates]
    assert "Trần Quốc Hùng" in names

    # Highest score first
    assert candidates[0]["fit_score"] >= candidates[-1]["fit_score"]


@pytest.mark.asyncio
async def test_filter_and_search_candidates(client):
    # Filter by status
    filter_res = await client.get(f"/api/v1/jobs/{DEFAULT_AI_JOB_ID}/candidates?status=SHORTLIST")
    assert filter_res.status_code == 200
    for cand in filter_res.json():
        assert cand["recruiter_status"] == "SHORTLIST"

    # Search by name
    search_res = await client.get(f"/api/v1/jobs/{DEFAULT_AI_JOB_ID}/candidates?search=Hùng")
    assert search_res.status_code == 200
    search_data = search_res.json()
    assert len(search_data) >= 1
    assert "Hùng" in search_data[0]["candidate_name"]


@pytest.mark.asyncio
async def test_recruiter_decision(client):
    app_id = list(mock_store.applications.keys())[0]
    payload = {
        "status": "SHORTLIST",
        "reason": "Ứng viên có năng lực RAG và AWS vượt trội",
        "reason_category": "PRODUCTION_CLOUD",
    }
    decision_res = await client.post(f"/api/v1/applications/{app_id}/decision", json=payload)
    assert decision_res.status_code == 200
    data = decision_res.json()
    assert data["new_status"] == "SHORTLIST"
    assert data["reason_category"] == "PRODUCTION_CLOUD"

    # Verify updated in candidates list
    cand_res = await client.get(f"/api/v1/jobs/{DEFAULT_AI_JOB_ID}/candidates")
    target = next(c for c in cand_res.json() if c["application_id"] == str(app_id))
    assert target["recruiter_status"] == "SHORTLIST"
