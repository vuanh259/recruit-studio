from contextlib import contextmanager
from unittest.mock import MagicMock

import pytest

from src import main


@pytest.mark.asyncio
async def test_database_health_queries_database(client, monkeypatch):
    conn = MagicMock()
    cursor = conn.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (1,)

    @contextmanager
    def connection():
        yield conn

    monkeypatch.setattr(main, "workspace_connection", connection)
    response = await client.get("/health/db")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["cache-control"] == "no-store"
    cursor.execute.assert_any_call("SELECT 1")


@pytest.mark.asyncio
async def test_database_health_hides_connection_errors(client, monkeypatch):
    def unavailable():
        raise RuntimeError("postgres://secret@private-host/database")

    monkeypatch.setattr(main, "workspace_connection", unavailable)
    response = await client.get("/health/db")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
    assert "secret" not in response.text
