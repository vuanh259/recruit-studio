import pytest

from src.services.mock_store import DEFAULT_AI_JOB_ID


@pytest.mark.asyncio
async def test_get_jobs_list(client):
    response = await client.get("/api/v1/jobs")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 2
    job_titles = [j["title"] for j in data]
    assert "AI / LLM Engineer" in job_titles


@pytest.mark.asyncio
async def test_create_and_get_job(client):
    create_payload = {
        "title": "Machine Learning Platform Engineer",
        "department": "AI Core",
        "hiring_manager": "Hoàng",
        "body": "- Thành thạo Python, MLOps, Triton Inference Server\n- Tối thiểu 3 năm kinh nghiệm thực chiến",
        "status": "OPEN",
    }
    create_res = await client.post("/api/v1/jobs", json=create_payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["title"] == create_payload["title"]
    assert created["department"] == "AI Core"
    job_id = created["id"]

    # Get job detail
    get_res = await client.get(f"/api/v1/jobs/{job_id}")
    assert get_res.status_code == 200
    detail = get_res.json()
    assert detail["id"] == job_id
    assert detail["title"] == create_payload["title"]


@pytest.mark.asyncio
async def test_update_job_status(client):
    patch_res = await client.patch(
        f"/api/v1/jobs/{DEFAULT_AI_JOB_ID}/status",
        json={"status": "PAUSED"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "PAUSED"

    # Revert to OPEN
    revert_res = await client.patch(
        f"/api/v1/jobs/{DEFAULT_AI_JOB_ID}/status",
        json={"status": "OPEN"},
    )
    assert revert_res.status_code == 200
    assert revert_res.json()["status"] == "OPEN"


@pytest.mark.asyncio
async def test_update_job_weights(client):
    weights_payload = {
        "required_skills": 0.50,
        "relevant_experience": 0.25,
        "education": 0.10,
        "preferred_projects": 0.15,
    }
    put_res = await client.put(
        f"/api/v1/jobs/{DEFAULT_AI_JOB_ID}/weights",
        json=weights_payload,
    )
    assert put_res.status_code == 200
    assert put_res.json()["status"] == "success"

    # Test invalid weight sum != 1.0
    invalid_res = await client.put(
        f"/api/v1/jobs/{DEFAULT_AI_JOB_ID}/weights",
        json={"required_skills": 0.8, "relevant_experience": 0.5, "education": 0.1, "preferred_projects": 0.1},
    )
    assert invalid_res.status_code == 422


@pytest.mark.asyncio
async def test_analyze_jd(client):
    # Analyze draft JD
    draft_res = await client.post(
        "/api/v1/jobs/analyze-draft",
        json={"body": "Tuyển dụng kỹ sư AI chuyên sâu về Python, PyTorch, RAG và Qdrant vector database. Yêu cầu 3 năm kinh nghiệm."},
    )
    assert draft_res.status_code == 200
    data = draft_res.json()
    assert "Python" in data["required_skills"] or "Python" in data["preferred_skills"]
    assert "3 năm" in data["experience_years"]

    # Analyze saved job
    saved_res = await client.post(f"/api/v1/jobs/{DEFAULT_AI_JOB_ID}/analyze")
    assert saved_res.status_code == 200
    saved_data = saved_res.json()
    assert saved_data["title"] == "AI / LLM Engineer"
