from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path
from uuid import uuid4

import httpx
import psycopg2
import pytest
from psycopg2 import sql

from scripts.migrate import MIGRATIONS
from src.config import Settings, get_settings

_TRUE_VALUES = {"1", "true", "yes", "on"}
_PLACEHOLDER_KEY_PARTS = ("your-key", "replace-me", "changeme", "example")


def _enabled(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in _TRUE_VALUES


def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        pytest.skip(f"{name} is not configured")
    return value


@pytest.fixture(scope="session")
def live_enabled() -> None:
    if not _enabled("RUN_LIVE_TESTS"):
        pytest.skip("set RUN_LIVE_TESTS=1 to run opt-in live tests")


@pytest.fixture(scope="session")
def live_ai_settings(live_enabled: None) -> Settings:
    if not _enabled("RUN_LIVE_AI_TESTS"):
        pytest.skip("set RUN_LIVE_AI_TESTS=1 to allow external AI-provider calls")

    settings = get_settings()
    api_key = settings.google_api_key.strip()
    if not api_key or any(part in api_key.lower() for part in _PLACEHOLDER_KEY_PARTS):
        pytest.skip("GOOGLE_API_KEY is missing or still a placeholder")
    return settings


@pytest.fixture(scope="session")
def staging_client(live_enabled: None) -> Generator[httpx.Client, None, None]:
    base_url = _required_env("STAGING_API_URL").rstrip("/")
    token = os.getenv("STAGING_API_TOKEN", "").strip()
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    try:
        timeout_seconds = float(os.getenv("LIVE_HTTP_TIMEOUT", "30"))
    except ValueError:
        pytest.fail("LIVE_HTTP_TIMEOUT must be a number")

    with httpx.Client(
        base_url=base_url,
        headers=headers,
        follow_redirects=True,
        timeout=httpx.Timeout(timeout_seconds, connect=min(timeout_seconds, 10)),
    ) as client:
        yield client


@pytest.fixture
def live_db(live_enabled: None) -> Generator:
    database_url = _required_env("TEST_DATABASE_URL")
    schema = f"test_live_matching_{uuid4().hex}"

    try:
        conn = psycopg2.connect(database_url)
    except psycopg2.OperationalError as exc:
        pytest.fail(f"Cannot connect to TEST_DATABASE_URL: {exc}")

    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
            if cur.fetchone() is None:
                pytest.skip("pgvector extension is not installed in the test database")
            cur.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
            cur.execute(sql.SQL("SET search_path TO {}, public").format(sql.Identifier(schema)))

        conn.autocommit = False
        with conn.cursor() as cur:
            for migration_path in sorted(MIGRATIONS.glob("*.sql")):
                migration_sql = Path(migration_path).read_text(encoding="utf-8")
                cur.execute(migration_sql)
        conn.commit()

        yield conn
    finally:
        if not conn.closed:
            conn.rollback()
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))
            conn.close()
