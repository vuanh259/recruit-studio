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
    assert 'id="root"' in response.text
    assert '/static/dist/assets/' in response.text

    import re

    asset = re.search(r'src="([^"]+/assets/index-[^"]+\.js)"', response.text)
    assert asset is not None
    script = await client.get(asset.group(1))
    assert script.status_code == 200
    assert "recruit" in script.text.lower()


@pytest.mark.asyncio
@pytest.mark.parametrize('page', ['dashboard', 'workflow', 'jds', 'candidates', 'approved', 'results', 'analytics', 'pool'])
async def test_frontend_direct_page_reload(client, page):
    response = await client.get(f'/{page}?step=3')
    assert response.status_code == 200
    assert 'id="root"' in response.text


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
    assert "/api/v1/applications/{application_id}/pipeline" in paths


@pytest.mark.asyncio
async def test_candidate_list_keeps_screening_id_for_evidence_popup(client, monkeypatch):
    from datetime import UTC, datetime
    from uuid import uuid4

    from src.core.database import get_db
    from src.main import app
    from src.services import screening_service

    job_id, application_id, candidate_id, screening_id = (uuid4() for _ in range(4))
    row = {
        "application_id": application_id,
        "candidate_id": candidate_id,
        "job_id": job_id,
        "job_title": "AI Engineer",
        "candidate_name": "Nguyễn Minh An",
        "candidate_email": "an@example.com",
        "cv_version": 1,
        "fit_score": 65.8,
        "adjusted_score": 65.8,
        "match_tier": "tier-low",
        "recruiter_status": "REVIEW",
        "applied_at": datetime.now(UTC),
        "screening_result_id": screening_id,
    }
    app.dependency_overrides[get_db] = lambda: object()
    monkeypatch.setattr(screening_service, "list_applications_for_job", lambda *args, **kwargs: [row])
    try:
        response = await client.get(f"/api/v1/jobs/{job_id}/candidates")
        assert response.status_code == 200
        assert response.json()[0]["screening_result_id"] == str(screening_id)
    finally:
        app.dependency_overrides.pop(get_db, None)
