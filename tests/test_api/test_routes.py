import pytest


@pytest.mark.asyncio
async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "dev_token" not in data


@pytest.mark.asyncio
async def test_frontend_is_served(client):
    response = await client.get("/")
    assert response.status_code == 200
    assert "Recruit Studio" in response.text
    assert '<script src="/static/api.js"></script>' in response.text

    script = await client.get("/static/api.js")
    assert script.status_code == 200
    assert 'const API_ROOT = "/api/v1"' in script.text


@pytest.mark.asyncio
@pytest.mark.parametrize('page', ['dashboard', 'workflow', 'jds', 'candidates', 'approved', 'results', 'analytics', 'pool'])
async def test_frontend_direct_page_reload(client, page):
    response = await client.get(f'/{page}?step=3')
    assert response.status_code == 200
    assert '<script src="/static/api.js"></script>' in response.text


@pytest.mark.asyncio
async def test_chat_empty_message(client):
    response = await client.post("/api/v1/chat", json={"message": ""})
    assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
async def test_agent_status(client):
    response = await client.get("/api/v1/status")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_document_processing_and_rag_routes_are_registered(client):
    response = await client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]

    assert "/api/v1/documents/resumes/{resume_id}/process" in paths
    assert "/api/v1/documents/jobs/{job_id}/jd/process" in paths
    assert "/api/v1/documents/knowledge" in paths
    assert "/api/v1/documents/search" in paths
    assert "/api/v1/documents/answer" in paths
