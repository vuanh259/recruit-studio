from uuid import uuid4

import pytest
from fastapi import HTTPException

from src.api.routes import jobs as jobs_route
from src.services.jd_parser import JDParsingError


@pytest.mark.asyncio
async def test_jd_timeout_returns_actionable_api_error(monkeypatch):
    async def timeout(**kwargs):
        raise JDParsingError("JD_PARSE_TIMEOUT", "Quét JD quá thời gian chờ dịch vụ AI.")

    monkeypatch.setattr(jobs_route.job_service, "analyze_jd", timeout)
    with pytest.raises(HTTPException) as error:
        await jobs_route.analyze_saved_job(uuid4(), None)
    assert error.value.status_code == 503
    assert error.value.detail["code"] == "JD_PARSE_TIMEOUT"


@pytest.mark.asyncio
async def test_confirm_criteria_prepares_jd_and_preserves_confirmation_on_embedding_failure(monkeypatch):
    class Connection:
        def __init__(self):
            self.commits = 0
            self.rollbacks = 0

        def commit(self):
            self.commits += 1

        def rollback(self):
            self.rollbacks += 1

    conn = Connection()
    job_id = uuid4()
    calls = []

    def confirm(_job_id, _payload, _conn):
        calls.append("confirm")
        return {"jd_id": str(uuid4()), "structured_jd_id": str(uuid4()), "revision": 2}

    async def embed(_conn, _jd_id):
        assert conn.commits == 1
        calls.append("embed")
        return True

    monkeypatch.setattr(jobs_route.job_service, "confirm_criteria", confirm)
    monkeypatch.setattr(jobs_route, "embed_confirmed_jd_document", embed)
    ready = await jobs_route.confirm_job_criteria(job_id, object(), conn)
    assert ready["embedding_status"] == "ready"
    assert calls == ["confirm", "embed"]

    async def fail(_conn, _jd_id):
        raise RuntimeError("embedding provider unavailable")

    monkeypatch.setattr(jobs_route, "embed_confirmed_jd_document", fail)
    pending = await jobs_route.confirm_job_criteria(job_id, object(), conn)
    assert pending["embedding_status"] == "pending"
    assert conn.commits == 2
    assert conn.rollbacks == 1


def test_empty_database_does_not_return_mock_jobs(api):
    assert api.get("/api/v1/jobs").json() == []


def test_create_update_and_read_job(api, pg_db):
    payload = {"title": "Accountant", "body": "Knowledge of accounting and financial reporting"}
    created = api.post("/api/v1/jobs", json=payload)
    assert created.status_code == 201, created.text
    job = created.json()
    assert job["jd_version"] == 1
    assert job["weights"] == {"required_skills": .4, "relevant_experience": .25,
                              "education": .1, "preferred_projects": .1, "certifications": .15}
    with pg_db.cursor() as cur:
        cur.execute("SELECT content FROM jds WHERE id=%s", (job["jd_id"],))
        assert cur.fetchone()[0] == payload["body"]
    payload["body"] = "Updated accounting requirements and reporting"
    updated = api.put(f"/api/v1/jobs/{job['id']}", json=payload)
    assert updated.status_code == 200, updated.text
    assert updated.json()["jd_version"] == 2
    assert api.get(f"/api/v1/jobs/{job['id']}").json()["body"] == payload["body"]
    assert api.patch(f"/api/v1/jobs/{job['id']}/status", json={"status": "PAUSED"}).status_code == 200


def test_weights_persist_and_validate(api, workflow):
    url = f"/api/v1/jobs/{workflow['job']['id']}"
    weights = {"required_skills": 0.4, "relevant_experience": 0.3, "education": 0.15, "preferred_projects": 0.15}
    assert api.put(url + "/weights", json=weights).status_code == 200
    assert api.get(url).json()["weights"] == {**weights, "certifications": 0}
    weights["education"] = 0.8
    assert api.put(url + "/weights", json=weights).status_code == 422


def test_analysis_does_not_invent_technical_requirements(api, monkeypatch):
    from unittest.mock import AsyncMock

    from src.models.jd import SkillRequirement, StructuredJD
    from src.services import job_service
    parsed = StructuredJD(required_skills=[SkillRequirement(name="Accounting and financial reporting")])
    monkeypatch.setattr(job_service.JDParser, "parse", AsyncMock(return_value=parsed))
    response = api.post("/api/v1/jobs/analyze-draft", json={"body": "Accounting and financial reporting experience required for this position."})
    assert response.status_code == 200
    data = response.json()
    assert data["required_skills"] == ["Accounting and financial reporting"]
    assert data["preferred_skills"] == []
    assert data["experience_years"] == ""


def test_missing_job_is_404(api):
    assert api.get(f"/api/v1/jobs/{uuid4()}").status_code == 404


def test_delete_job_hides_it_but_preserves_screening_history(api, workflow, pg_db):
    job_id = workflow['job']['id']
    response = api.delete(f'/api/v1/jobs/{job_id}')
    assert response.status_code == 200, response.text
    assert api.get(f'/api/v1/jobs/{job_id}').status_code == 404
    assert all(job['id'] != job_id for job in api.get('/api/v1/jobs').json())
    with pg_db.cursor() as cur:
        cur.execute('SELECT status, deleted_at FROM jobs WHERE id=%s', (job_id,))
        status, deleted_at = cur.fetchone()
        assert status == 'CLOSED'
        assert deleted_at is not None
    assert api.delete(f'/api/v1/jobs/{job_id}').status_code == 404
