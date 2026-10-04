from pathlib import Path
from unittest.mock import MagicMock

import pytest

from scripts.migrate import check_account_schema, migration_sql, verified_legacy_jd_migration


def test_account_migration_accepts_baseline_schema():
    cur = MagicMock()
    cur.fetchall.side_effect = [[], []]
    check_account_schema(cur)


def test_new_migration_keeps_both_manager_roles_without_changing_applied_migration():
    content = Path("migrations/012_hr_manager_role.sql").read_text(encoding="utf-8")
    assert "'HR_MANAGER'" in content
    assert "'HIRING_MANAGER'" in content
    baseline = Path("migrations/009_multi_tenant_organizations.sql").read_text(encoding="utf-8")
    assert "'ADMIN', 'RECRUITER', 'HIRING_MANAGER', 'CANDIDATE'" in baseline


@pytest.mark.parametrize("columns,roles", [
    ([("email",), ("org_id",)], [("HIRING_MANAGER",)]),
    ([], [("HIRING_MANAGER",)]),
    ([("password_hash",)], []),
])
def test_account_migration_rejects_other_account_schemas_without_mutation(columns, roles):
    cur = MagicMock()
    cur.fetchall.side_effect = [columns, roles]
    with pytest.raises(ValueError, match="integrate the existing"):
        migration_sql(Path("009_account_auth.sql"), "ALTER TABLE users DROP CONSTRAINT users_role_check", cur)
    assert all(call.args[0].startswith("SELECT") for call in cur.execute.call_args_list)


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
