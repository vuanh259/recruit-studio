import pytest


@pytest.mark.asyncio
async def test_get_talent_pool_list(client):
    res = await client.get("/api/v1/talent-pool")
    assert res.status_code == 200
    pool = res.json()
    assert isinstance(pool, list)
    assert len(pool) >= 3

    names = [c["name"] for c in pool]
    assert "Nguyễn Hải Yến" in names
    assert "Hoàng Minh Tuấn" in names


@pytest.mark.asyncio
async def test_search_talent_pool(client):
    res = await client.get("/api/v1/talent-pool?search=Yến")
    assert res.status_code == 200
    data = res.json()
    assert len(data) >= 1
    assert "Nguyễn Hải Yến" in data[0]["name"]


@pytest.mark.asyncio
async def test_get_reapplication_insight(client):
    res = await client.get("/api/v1/talent-pool/p2/insight")
    assert res.status_code == 200
    insight = res.json()
    assert insight["name"] == "Nguyễn Hải Yến"
    assert "improvements" in insight
    assert len(insight["improvements"]) > 0
    assert insight["improvements"][0]["title"]
