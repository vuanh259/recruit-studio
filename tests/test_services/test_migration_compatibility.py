from pathlib import Path
from unittest.mock import MagicMock

import pytest

from scripts.migrate import check_account_schema, migrate, migration_sql, verified_legacy_jd_migration


def test_account_migration_accepts_baseline_schema():
    cur = MagicMock()
    cur.fetchall.side_effect = [[], []]
    check_account_schema(cur)


def test_fresh_workspace_migrates_and_rerun_preserves_accounts(pg_db):
    import os

    with pg_db, pg_db.cursor() as cur:
        cur.execute("SELECT current_schema()")
        schema = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO users(auth_subject,role,email,full_name,password_hash) "
            "VALUES ('migration-test','ADMIN','migration@example.com','Migration Test','saved-hash') "
            "RETURNING id"
        )
        user_id = cur.fetchone()[0]
        cur.execute("SELECT name,checksum FROM schema_migrations ORDER BY name")
        history = cur.fetchall()
    migrate(os.environ['TEST_DATABASE_URL'], schema)
    with pg_db, pg_db.cursor() as cur:
        cur.execute("SELECT email,full_name,password_hash,role FROM users WHERE id=%s", (user_id,))
        assert cur.fetchone() == ('migration@example.com', 'Migration Test', 'saved-hash', 'ADMIN')
        cur.execute("SELECT name,checksum FROM schema_migrations ORDER BY name")
        assert cur.fetchall() == history


def test_legacy_hr_manager_migrates_to_admin_and_preserves_session(pg_db):
    import os

    from src.core.auth import get_current_user
    from src.services.account_security import token_hash

    token = "rs_" + "a" * 43
    with pg_db, pg_db.cursor() as cur:
        cur.execute("SELECT current_schema()")
        schema = cur.fetchone()[0]
        cur.execute("ALTER TABLE users DROP CONSTRAINT users_role_check")
        cur.execute(Path("migrations/012_hr_manager_role.sql").read_text(encoding="utf-8"))
        cur.execute("DELETE FROM schema_migrations WHERE name='016_merge_hr_manager_to_admin.sql'")
        cur.execute(
            "INSERT INTO users(auth_subject,role,email,full_name,password_hash,account_status) "
            "VALUES ('legacy-admin','HR_MANAGER','legacy@example.com','Legacy Admin','saved-hash','ACTIVE') RETURNING id"
        )
        user_id = cur.fetchone()[0]
        cur.execute("INSERT INTO auth_sessions(token_hash,user_id,expires_at) VALUES (%s,%s,now()+interval '1 hour')",
                    (token_hash(token), user_id))

    migrate(os.environ["TEST_DATABASE_URL"], schema)
    user = get_current_user(token, pg_db)
    assert user["id"] == str(user_id)
    assert user["role"] == "ADMIN"
    with pg_db, pg_db.cursor() as cur:
        cur.execute("SELECT password_hash FROM users WHERE id=%s", (user_id,))
        assert cur.fetchone() == ("saved-hash",)
        cur.execute("SELECT pg_get_constraintdef(oid) FROM pg_constraint "
                    "WHERE conrelid='users'::regclass AND conname='users_role_check'")
        assert "HR_MANAGER" not in cur.fetchone()[0]


@pytest.mark.parametrize('recorded,definition', [
    (None, None),
    (('wrong-checksum',), None),
    ('valid', [('email', 'text', 'NO'), ('full_name', 'text', 'YES'), ('password_hash', 'text', 'YES')]),
])
def test_shared_account_columns_require_verified_history_and_definition(recorded, definition):
    import hashlib

    if recorded == 'valid':
        recorded = (hashlib.sha256(Path('migrations/008_user_accounts.sql').read_text(encoding='utf-8').encode()).hexdigest(),)
    cur = MagicMock()
    cur.fetchall.side_effect = [[('email',), ('full_name',), ('password_hash',)], [], definition]
    cur.fetchone.side_effect = [('schema_migrations',), recorded]
    with pytest.raises(ValueError, match='integrate the existing'):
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
