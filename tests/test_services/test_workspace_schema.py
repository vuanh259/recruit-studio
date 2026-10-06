import os
from uuid import uuid4

import psycopg2
import pytest
from psycopg2 import sql

from scripts.migrate import migrate
from src.core.database import WorkspaceNotReadyError, select_workspace


def test_workspace_migrates_twice_without_touching_other_schema(pg_db):
    """A legacy account table must not collide with, or be visible in, the new workspace."""
    schema = "test_isolated_" + uuid4().hex
    with pg_db, pg_db.cursor() as cur:
        cur.execute("SELECT current_schema()")
        source = cur.fetchone()[0]
        cur.execute("ALTER TABLE users DROP CONSTRAINT users_role_check")
        cur.execute("INSERT INTO users(auth_subject,role) VALUES ('legacy-manager','HIRING_MANAGER')")
        cur.execute("CREATE TABLE legacy_only (id integer)")
    dsn = os.environ["TEST_DATABASE_URL"]
    try:
        migrate(dsn, schema=schema)
        migrate(dsn, schema=schema)
        with psycopg2.connect(dsn) as conn, conn.cursor() as cur:
            select_workspace(conn, schema)
            cur.execute("SELECT current_schemas(false)")
            assert cur.fetchone()[0] == [schema, "pg_catalog"]
            cur.execute("SELECT count(*) FROM users")
            assert cur.fetchone()[0] == 0
            cur.execute("SELECT to_regclass('legacy_only')")
            assert cur.fetchone()[0] is None
            cur.execute("SELECT 1 - ('[1,0]'::public.vector OPERATOR(public.<=>) '[1,0]'::public.vector)")
            assert cur.fetchone()[0] == 1
            cur.execute(sql.SQL("SELECT role FROM {}.users WHERE auth_subject='legacy-manager'").format(sql.Identifier(source)))
            assert cur.fetchone()[0] == "HIRING_MANAGER"
    finally:
        with psycopg2.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute(sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(schema)))


def test_missing_schema_fails_closed(pg_db):
    with pytest.raises(WorkspaceNotReadyError):
        select_workspace(pg_db, "test_missing_" + uuid4().hex)


@pytest.mark.parametrize('ledger_state', ['missing', 'incomplete'])
def test_unmigrated_schema_fails_closed(pg_db, ledger_state):
    with pg_db.cursor() as cur:
        cur.execute("SELECT current_schema()")
        schema = cur.fetchone()[0]
        # Explicitly simulate an unready workspace; pg_db uses the real runner.
        if ledger_state == 'missing':
            cur.execute('DROP TABLE schema_migrations')
        else:
            cur.execute("DELETE FROM schema_migrations WHERE name='009_account_auth.sql'")
    with pytest.raises(WorkspaceNotReadyError):
        select_workspace(pg_db, schema)
