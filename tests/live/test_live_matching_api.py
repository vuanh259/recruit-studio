from __future__ import annotations

import httpx
import pytest

pytestmark = pytest.mark.live


CV = {
    "personal_info": {"full_name": "Live Test Candidate"},
    "total_experience_years": 4,
    "skills": [
        {"name": "Python", "years_experience": 4},
        {"name": "FastAPI", "years_experience": 2},
        {"name": "PostgreSQL", "years_experience": 3},
    ],
}

JD = {
    "job_title": "Backend Python Engineer",
    "summary": "Build and operate Python services.",
    "experience_requirements": [{"minimum_years_total": 3}],
    "required_skills": [
        {"name": "Python"},
        {"name": "FastAPI"},
        {"name": "PostgreSQL"},
    ],
    "preferred_skills": [{"name": "Docker"}],
    "responsibilities": ["Develop reliable APIs"],
}


def _assert_matching_result(body: dict) -> None:
    assert 0 <= body["fit_score"] <= 100
    assert body["match_tier"] in {"tier-high", "tier-potential", "tier-low"}
    assert body["scoring_version"]
    assert body["explanation"]
    assert len(body["interview_questions"]) == 3
    assert body["skill_assessments"]


def test_live_health_and_matching_contract(staging_client: httpx.Client) -> None:
    health = staging_client.get("/health")
    assert health.status_code == 200, health.text

    response = staging_client.post(
        "/api/v1/matching/analyze",
        json={"cv": CV, "jd": JD, "use_embeddings": False, "enhance_with_llm": False},
    )
    assert response.status_code == 200, response.text
    _assert_matching_result(response.json())


def test_live_ranking_is_descending(staging_client: httpx.Client) -> None:
    weaker_cv = {
        "personal_info": {"full_name": "Live Test Junior"},
        "total_experience_years": 1,
        "skills": [{"name": "Python", "years_experience": 1}],
    }
    response = staging_client.post(
        "/api/v1/matching/rank",
        json={
            "candidates": [
                {"candidate_id": "candidate-strong", "cv": CV},
                {"candidate_id": "candidate-weak", "cv": weaker_cv},
            ],
            "jd": JD,
        },
    )
    assert response.status_code == 200, response.text
    rows = response.json()
    assert [row["rank"] for row in rows] == [1, 2]
    assert rows[0]["result"]["fit_score"] >= rows[1]["result"]["fit_score"]
    assert {row["candidate_id"] for row in rows} == {
        "candidate-strong",
        "candidate-weak",
    }


def test_live_matching_rejects_invalid_document(staging_client: httpx.Client) -> None:
    response = staging_client.post(
        "/api/v1/matching/analyze",
        json={"cv": CV, "jd": {}},
    )
    assert response.status_code == 422, response.text
