import pytest


def matching_payload(skills):
    return {
        "cv": {
            "personal_info": {"full_name": "Nguyen Van A"},
            "total_experience_years": 3,
            "skills": [{"name": skill} for skill in skills],
        },
        "jd": {
            "job_title": "Backend Engineer",
            "required_skills": [{"name": "Python"}, {"name": "PostgreSQL"}],
            "preferred_skills": [{"name": "Docker"}],
            "experience_requirements": [{"minimum_years_total": 2}],
        },
    }


@pytest.mark.asyncio
async def test_matching_analyze_endpoint(client):
    response = await client.post(
        "/api/v1/matching/analyze",
        json=matching_payload(["Python", "Postgres", "Docker"]),
    )

    assert response.status_code == 200
    data = response.json()
    assert data["fit_score"] >= 95
    assert data["recommendation"] == "STRONG_MATCH"
    assert len(data["interview_questions"]) == 3


@pytest.mark.asyncio
async def test_matching_endpoint_rejects_empty_jd(client):
    payload = matching_payload(["Python"])
    payload["jd"] = {}

    response = await client.post("/api/v1/matching/analyze", json=payload)

    assert response.status_code == 422
    assert "scoreable" in response.json()["detail"]


@pytest.mark.asyncio
async def test_ranking_endpoint_orders_candidates(client):
    base = matching_payload([])
    response = await client.post(
        "/api/v1/matching/rank",
        json={
            "jd": base["jd"],
            "candidates": [
                {"candidate_id": "partial", "cv": matching_payload(["Python"])["cv"]},
                {"candidate_id": "strong", "cv": matching_payload(["Python", "Postgres", "Docker"])["cv"]},
            ],
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert [item["candidate_id"] for item in data] == ["strong", "partial"]
    assert data[0]["rank"] == 1
