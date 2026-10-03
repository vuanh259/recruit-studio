from pathlib import Path
from unittest.mock import MagicMock

import pytest

from scripts.migrate import migration_sql, verified_legacy_jd_migration


def test_known_duplicate_column_is_skipped_only_for_compatible_schema():
    path = Path("migrations/005_document_processing_pipeline.sql")
    cur = MagicMock()
    cur.fetchone.return_value = ("timestamp with time zone", "NO")
    sql = migration_sql(path, path.read_text(encoding="utf-8"), cur)
    assert "ADD COLUMN updated_at" not in sql
    assert "ADD COLUMN processing_status" in sql


def test_incompatible_existing_column_fails():
    cur = MagicMock()
    cur.fetchone.return_value = ("text", "YES")
    with pytest.raises(ValueError):
        migration_sql(Path("005_document_processing_pipeline.sql"), "sql", cur)


def test_legacy_checksum_exception_requires_exact_installed_function_and_trigger():
    path = Path("migrations/006_jd_processing_state.sql")
    content = path.read_text(encoding="utf-8")
    cur = MagicMock()
    body = content.split("$$")[1]
    cur.fetchone.return_value = (body, 27, "O", 0, None, "", False, None, "plpgsql", "trigger")
    assert verified_legacy_jd_migration(path, content, cur)
    cur.fetchone.return_value = (body, 27, "D", 0, None, "", False, None, "plpgsql", "trigger")
    assert not verified_legacy_jd_migration(path, content, cur)
    assert not verified_legacy_jd_migration(path, content + "-- changed", cur)
