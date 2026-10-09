from unittest.mock import MagicMock

import pytest
from psycopg2 import OperationalError
from psycopg2.pool import PoolError

from src.core import database


@pytest.fixture
def lease(monkeypatch):
    pool = MagicMock()
    conn = pool.getconn.return_value
    conn.closed = False
    conn.__enter__.return_value = conn
    monkeypatch.setattr(database, "get_connection_pool", lambda: pool)
    monkeypatch.setattr(database, "select_workspace", MagicMock())
    return pool, conn


def test_reused_connection_checks_workspace_and_finishes_transaction(lease):
    pool, conn = lease
    for _ in range(2):
        with database.workspace_connection() as borrowed:
            assert borrowed is conn
    assert database.select_workspace.call_count == 2
    assert conn.__exit__.call_count == 2
    pool.putconn.assert_called_with(conn, close=False)
    conn.close.assert_not_called()


def test_failed_operation_rolls_back_before_connection_is_returned(lease):
    pool, conn = lease
    with pytest.raises(ValueError):
        with database.workspace_connection():
            raise ValueError("operation failed")
    assert conn.__exit__.call_args.args[0] is ValueError
    pool.putconn.assert_called_once_with(conn, close=False)


def test_broken_connection_is_discarded(lease):
    pool, conn = lease
    database.select_workspace.side_effect = OperationalError("connection lost")
    with pytest.raises(OperationalError):
        with database.workspace_connection():
            pytest.fail("Must not yield an unvalidated connection")
    pool.putconn.assert_called_once_with(conn, close=True)


def test_unready_workspace_cannot_reach_handler(lease):
    pool, conn = lease
    database.select_workspace.side_effect = database.WorkspaceNotReadyError("not migrated")
    with pytest.raises(database.WorkspaceNotReadyError):
        with database.workspace_connection():
            pytest.fail("Must fail closed")
    pool.putconn.assert_called_once_with(conn, close=False)


def test_exhausted_pool_returns_database_error(lease):
    pool, _ = lease
    pool.getconn.side_effect = PoolError("exhausted")
    with pytest.raises(OperationalError):
        with database.workspace_connection():
            pytest.fail("No connection available")
    pool.putconn.assert_not_called()


def test_shutdown_closes_and_clears_pool(monkeypatch):
    pool = MagicMock()
    monkeypatch.setattr(database, "_pool", pool)
    database.close_connection_pool()
    database.close_connection_pool()
    pool.closeall.assert_called_once()
    assert database._pool is None


def test_pool_is_created_once_and_reused(monkeypatch):
    factory = MagicMock()
    monkeypatch.setattr(database, "_pool", None)
    monkeypatch.setattr(database, "ThreadedConnectionPool", factory)
    try:
        first = database.get_connection_pool()
        assert database.get_connection_pool() is first
        factory.assert_called_once_with(
            1, database.settings.DATABASE_POOL_MAX_CONNECTIONS,
            dsn=database.settings.DATABASE_URL, connect_timeout=15,
        )
    finally:
        database.close_connection_pool()


@pytest.mark.parametrize("namespace,ledger,migration", [(None, None, None), (1, None, None), (1, 2, None)])
def test_combined_workspace_checks_fail_closed(namespace, ledger, migration):
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value
    cur.fetchone.side_effect = [(namespace, ledger, 'workspace, pg_catalog'), migration]
    with pytest.raises(database.WorkspaceNotReadyError):
        database.select_workspace(conn, 'workspace')
    assert cur.execute.call_count == (2 if ledger and namespace else 1)


def test_ready_workspace_checks_migration_on_every_lease():
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value
    cur.fetchone.side_effect = [(1, 2, 'workspace, pg_catalog'), (1,)]
    database.select_workspace(conn, 'workspace')
    assert cur.execute.call_count == 2
