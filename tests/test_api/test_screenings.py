import pytest

from src.services.mock_store import mock_store


@pytest.mark.asyncio
async def test_get_screening_detail(client):
    app_id = list(mock_store.applications.keys())[0]
    response = await client.get(f"/api/v1/applications/{app_id}/screening")
    assert response.status_code == 200
    data = response.json()
    assert "criteria" in data
    assert len(data["criteria"]) > 0
    assert "gaps" in data
    assert "cv_text" in data
    assert "jd_body" in data

    first_crit = data["criteria"][0]
    assert "key" in first_crit
    assert "state" in first_crit
    assert first_crit["state"] in ("match", "warn", "err")


@pytest.mark.asyncio
async def test_human_in_the_loop_criteria_review(client):
    app_id = list(mock_store.applications.keys())[0]
    # Lấy tiêu chí đầu tiên
    scr_res = await client.get(f"/api/v1/applications/{app_id}/screening")
    first_key = scr_res.json()["criteria"][0]["key"]

    # 1. Accept criterion
    accept_payload = {"review": "accepted", "note": "Recruiter xác nhận ứng viên có bằng chứng thực tế"}
    accept_res = await client.post(
        f"/api/v1/applications/{app_id}/criteria/{first_key}/review",
        json=accept_payload,
    )
    assert accept_res.status_code == 200
    acc_data = accept_res.json()
    assert acc_data["review"] == "accepted"

    # 2. Reject criterion (suy giảm điểm)
    reject_payload = {"review": "rejected", "note": "Recruiter đánh dấu chưa đạt tiêu chuẩn"}
    reject_res = await client.post(
        f"/api/v1/applications/{app_id}/criteria/{first_key}/review",
        json=reject_payload,
    )
    assert reject_res.status_code == 200
    rej_data = reject_res.json()
    assert rej_data["review"] == "rejected"
    assert rej_data["adjusted_score"] < rej_data["original_score"]
