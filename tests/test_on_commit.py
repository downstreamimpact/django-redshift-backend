"""Commit hooks follow Django 5.2's signature: transaction.on_commit() passes robust, and each hook is
a (sids, func, robust) triple. None of these tests needs a database."""
from unittest import mock

import pytest
from django.db import connections, transaction


@pytest.fixture
def conn():
    connection = connections["default"]
    saved = (connection.in_atomic_block, connection.savepoint_ids, connection.run_on_commit)
    yield connection
    connection.in_atomic_block, connection.savepoint_ids, connection.run_on_commit = saved


def test_on_commit_in_a_transaction_keeps_robust(conn):
    conn.in_atomic_block, conn.savepoint_ids, conn.run_on_commit = True, ["s1"], []
    hook = mock.Mock()

    transaction.on_commit(hook, using="default", robust=True)

    assert conn.run_on_commit == [({"s1"}, hook, True)]
    hook.assert_not_called()


def test_robust_hooks_log_errors_and_the_rest_still_run(conn):
    def fails():
        raise ValueError("boom")

    conn.in_atomic_block = False
    after = mock.Mock()
    conn.run_on_commit = [(set(), fails, True), (set(), after, False)]

    with mock.patch("django_redshift_backend._vendor.django40.db.backends.base.base.logger") as logger:
        conn.run_and_clear_commit_hooks()

    logger.error.assert_called_once()
    after.assert_called_once_with()
    assert conn.run_on_commit == []


def test_hooks_that_are_not_robust_still_raise(conn):
    conn.in_atomic_block = False
    conn.run_on_commit = [(set(), mock.Mock(side_effect=ValueError("boom")), False)]

    with pytest.raises(ValueError):
        conn.run_and_clear_commit_hooks()


def test_savepoint_rollback_drops_its_hooks(conn):
    kept, dropped = mock.Mock(), mock.Mock()
    conn.run_on_commit = [({"s1"}, kept, False), ({"s1", "s2"}, dropped, True)]

    with mock.patch.object(conn, "_savepoint_allowed", return_value=True), mock.patch.object(
        conn, "_savepoint_rollback"
    ), mock.patch.object(conn, "validate_thread_sharing"):
        conn.savepoint_rollback("s2")

    assert conn.run_on_commit == [({"s1"}, kept, False)]
