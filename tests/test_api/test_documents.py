from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from src.api.routes import documents
from src.core.database import get_db
from src.main import app
from src.models.processing import DocumentProcessingResponse, ProcessingSourceType
from src.services.document_processing_pipeline import DocumentProcessingError


@pytest.mark.asyncio
async def test_process_jd_endpoint_returns_persisted_revision(client, monkeypatch) -> None:
    conn = MagicMock()
    jd_id = uuid4()
    expected = DocumentProcessingResponse(
        source_id=str(jd_id),
        source_type=ProcessingSourceType.JD,
        structured_id=str(uuid4()),
        revision=2,
        chunk_count=3,
        embedded_chunk_count=3,
    )
    process = AsyncMock(return_value=expected)
    monkeypatch.setattr(documents, "process_jd_document", process)
    app.dependency_overrides[get_db] = lambda: conn
    try:
        response = await client.post(
            f"/api/v1/documents/jds/{jd_id}/process",
            json={"embed": True},
        )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    assert response.json()["structured_id"] == expected.structured_id
    assert response.json()["embedded_chunk_count"] == 3
    process.assert_awaited_once_with(conn, jd_id, embed=True, force=False)


@pytest.mark.asyncio
async def test_process_jd_endpoint_exposes_stable_processing_error(client, monkeypatch) -> None:
    conn = MagicMock()
    process = AsyncMock(
        side_effect=DocumentProcessingError(
            "DOCUMENT_TYPE_MISMATCH",
            "Tài liệu không phải JD.",
        )
    )
    monkeypatch.setattr(documents, "process_jd_document", process)
    app.dependency_overrides[get_db] = lambda: conn
    try:
        response = await client.post(
            f"/api/v1/documents/jds/{uuid4()}/process",
            json={"embed": False},
        )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "DOCUMENT_TYPE_MISMATCH"


@pytest.mark.asyncio
async def test_rag_search_rejects_too_short_query(client) -> None:
    get_connection = MagicMock(return_value=MagicMock())
    app.dependency_overrides[get_db] = get_connection
    try:
        response = await client.post(
            "/api/v1/documents/search",
            json={"query": "x"},
        )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 422
