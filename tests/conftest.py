from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from src.core.auth import get_current_user, get_hr
from src.core.database import get_db
from src.main import app
from src.services import document_cache


@pytest.fixture(autouse=True)
def isolate_security_state(tmp_path, monkeypatch, request):
    # Unit tests must not consume real quotas or invoke a real scanner.
    from src.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "security_state_path", str(tmp_path / "security.sqlite3"))
    if "live" not in request.path.parts:
        monkeypatch.setattr(settings, "parser_isolation_enabled", False)
        monkeypatch.setattr(settings, "malware_scan_enabled", False)
    document_cache.clear()
    yield
    document_cache.clear()


@pytest.fixture(autouse=True)
def isolate_manager_export(monkeypatch):
    # API tests must not open the configured production DB in a background task.
    from src.services import manager_decision_insights_service
    monkeypatch.setattr(manager_decision_insights_service, "refresh_summary_after_commit", lambda: None)
    from src.services import hm_reason_queue
    monkeypatch.setattr(hm_reason_queue, "start_worker", lambda: None)
    monkeypatch.setattr(hm_reason_queue, "stop_worker", lambda: None)


@pytest_asyncio.fixture
async def client():
    """Async HTTP client for testing API endpoints."""
    transport = ASGITransport(app=app)
    app.dependency_overrides[get_hr] = lambda: "00000000-0000-0000-0000-000000000001"
    app.dependency_overrides[get_current_user] = lambda: {
        "id": "00000000-0000-0000-0000-000000000001", "role": "ADMIN", "account_status": "ACTIVE"}
    def unit_connection():
        yield None
    app.dependency_overrides[get_db] = unit_connection
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
    finally:
        app.dependency_overrides.pop(get_hr, None)
        app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def pg_db():
    import os
    from uuid import uuid4

    import psycopg2
    from psycopg2 import sql

    from scripts.migrate import migrate

    dsn = os.environ.get("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("TEST_DATABASE_URL must point to a disposable PostgreSQL/pgvector database")
    conn = psycopg2.connect(dsn)
    schema = "test_workflow_" + uuid4().hex
    try:
        migrate(dsn, schema)
        with conn.cursor() as cur:
            cur.execute(sql.SQL("SET search_path TO {}, public").format(sql.Identifier(schema)))
        conn.commit()
        yield conn
    finally:
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))
        conn.commit()
        conn.close()


@pytest.fixture
def api(pg_db, monkeypatch):
    import io
    from uuid import uuid4

    from fastapi.testclient import TestClient

    from src.api.routes import jobs as jobs_route
    from src.core.database import get_db
    from src.services.account_security import hash_password
    from src.services.storage_service import storage_service as drive_service

    actor = str(uuid4())
    with pg_db, pg_db.cursor() as cur:
        cur.execute("INSERT INTO users(id,auth_subject,role,email,password_hash,account_status) "
                    "VALUES (%s,'test-hr','RECRUITER','fixture@example.com',%s,'ACTIVE')",
                    (actor, hash_password('fixture-password-long-123')))
    files = {}
    monkeypatch.setattr(drive_service, "generate_file_id", lambda: str(uuid4()))
    async def prepared_jd(_conn, _jd_id):
        return True
    monkeypatch.setattr(jobs_route, "embed_confirmed_jd_document", prepared_jd)

    def upload(content, name, mime, file_id):
        files[file_id] = content
        return file_id

    monkeypatch.setattr(drive_service, "upload_document", upload)
    monkeypatch.setattr(drive_service, "download_bytes_stream", lambda file_id: io.BytesIO(files[file_id]))
    monkeypatch.setattr(drive_service, "delete_file", lambda file_id: files.pop(file_id, None))

    def connection():
        with pg_db:
            yield pg_db

    app.dependency_overrides[get_db] = connection
    app.dependency_overrides[get_hr] = lambda: actor
    try:
        with TestClient(app) as session:
            login = session.post('/api/v1/auth/login', json={
                'email': 'fixture@example.com', 'password': 'fixture-password-long-123'})
            assert login.status_code == 200, login.text
            session.headers['Authorization'] = 'Bearer ' + login.json()['token']
            yield session
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_hr, None)


@pytest.fixture
def workflow(api):
    import io

    from docx import Document

    def create(title):
        response = api.post("/api/v1/jobs", json={"title": title, "body": "Python SQL required for this role"})
        assert response.status_code == 201, response.text
        job = response.json()
        response = api.post(f"/api/v1/jobs/{job['id']}/criteria", json={"required_skills": ["Python", "SQL"]})
        assert response.status_code == 200, response.text
        return job

    job = create("Backend Engineer")
    document = Document()
    document.add_paragraph("Applicant has Python and SQL experience in business projects.")
    content = io.BytesIO()
    document.save(content)
    response = api.post(
        "/api/v1/resumes/upload",
        data={"candidate_name": "Applicant", "candidate_email": "test@example.com", "job_id": job["id"]},
        files={
            "file": (
                "cv.docx",
                content.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert response.status_code == 200, response.text
    uploaded = response.json()
    response = api.post(f"/api/v1/resumes/{uploaded['resume_id']}/process")
    assert response.status_code == 200 and response.json()["status"] == "READY", response.text
    response = api.post(f"/api/v1/applications/{uploaded['application_id']}/screening")
    assert response.status_code == 200, response.text
    return {"job": job, "upload": uploaded, "create_job": create}


@pytest.fixture
def mock_llm():
    """Mock LLM to avoid calling OpenAI during tests.

    Usage in test:
        def test_something(mock_llm):
            # LLM calls will return mock response instead of hitting OpenAI
            ...
    """
    mock = AsyncMock()
    mock.ainvoke.return_value = AsyncMock(content="Mocked LLM response")
    return mock


@pytest.fixture(autouse=True)
def _isolate_document_cache():
    """Uploads cache bytes in-process; keep tests independent of run order."""
    document_cache.clear()
    yield
    document_cache.clear()
