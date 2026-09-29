import pytest

from src.services.mock_store import DEFAULT_AI_JOB_ID


@pytest.mark.asyncio
async def test_get_campaign_analytics(client):
    res = await client.get(f"/api/v1/analytics/campaign/{DEFAULT_AI_JOB_ID}")
    assert res.status_code == 200
    data = res.json()
    assert "funnel" in data
    assert "rejection_reasons" in data

    funnel = data["funnel"]
    assert funnel["total_applications"] >= 4
    assert funnel["screened_count"] >= 1
    assert "offer_ready_count" in funnel

    rejections = data["rejection_reasons"]
    assert isinstance(rejections, list)
    if rejections:
        assert "category" in rejections[0]
        assert "percentage" in rejections[0]
