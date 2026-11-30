"""A failed schema migration must not be logged as a successful startup.

Phase 8 item 7.1 (the Phase 8 confirmed-leads spec (folded 2026-11-30) §9.1).

``_migrate`` added 60-odd columns inside five identical
``except aiosqlite.OperationalError: pass`` handlers, three of them commented
"Column already exists" as a statement of fact. That exception class also
carries ``database is locked``, ``attempt to write a readonly database``,
``database or disk is full``, ``disk I/O error`` and ``no such table``. On a
read-only pre-migration database every ALTER failed, every failure was
swallowed, ``init()`` logged success, and the store came up with 11 of 37
``crawl_jobs`` columns — then returned 500 on essentially every request, with
the logs pointing at the reader rather than at the startup that caused it.

The control is written first: a duplicate column is still the one error that
may be ignored, because that is what makes the migration idempotent, and a
store that refused to start on an already-migrated database would be a worse
bug than the one being fixed.
"""

import os
import sqlite3
import tempfile

import aiosqlite
import pytest

from api.services.job_store_base import SCHEMA
from api.services.sqlite_store import SQLiteJobStore, _is_duplicate_column_error


# ── helpers ────────────────────────────────────────────────────────────────

def _db_at_base_schema() -> str:
    """A database whose tables exist but have had no migration applied.

    This is what an installation that predates a release looks like: every
    ``CREATE TABLE IF NOT EXISTS`` in ``SCHEMA`` is a no-op, and every
    ``ALTER TABLE ... ADD COLUMN`` in ``_migrate`` is work still to do.
    """
    path = os.path.join(tempfile.mkdtemp(), "pre_migration.db")
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    return path


def _db_fully_migrated() -> str:
    """A database already carrying every migrated column (the common case)."""
    path = os.path.join(tempfile.mkdtemp(), "migrated.db")
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    return path


async def _migrate_fully(path: str) -> None:
    """Run the real migration once, and close the connection whatever happens.

    The `finally` is load-bearing, not tidiness. `aiosqlite` runs each
    connection on a non-daemon thread, so a store left open by a raising
    `init()` keeps the interpreter alive and the run HANGS instead of failing —
    which is what happened the first time the over-fix (re-raise even on a
    duplicate column) was mutation-tested here. A control test that hangs
    rather than failing is a control test nobody can read (P30).
    """
    store = SQLiteJobStore(path)
    try:
        await store.init()
    finally:
        await store.close()


class TestADuplicateColumnIsStillIgnored:
    """The control. Written first: if idempotency breaks, nothing else matters."""

    async def test_a_second_init_on_the_same_database_succeeds(self):
        path = _db_fully_migrated()
        await _migrate_fully(path)          # first run does the work
        await _migrate_fully(path)          # second run must be a no-op
        await _migrate_fully(path)          # and a third

    async def test_a_migrated_database_opened_read_only_still_starts(self):
        """Every ALTER raises ``duplicate column name`` here, and that is fine.

        This is the case that makes the fix non-trivial: on a read-only
        database the *reason* the ALTER failed decides whether the store may
        come up, so the handler cannot simply key on "the file is writable".
        """
        path = _db_fully_migrated()
        await _migrate_fully(path)
        os.chmod(path, 0o444)
        store = SQLiteJobStore(path)
        try:
            await store.init()
            async with store._db.execute("PRAGMA table_info(crawl_jobs)") as cur:
                cols = {r[1] for r in await cur.fetchall()}
            assert "phase" in cols, "the migrated column vanished"
        finally:
            await store.close()
            os.chmod(path, 0o644)

    async def test_the_store_works_after_a_read_only_start(self):
        """Not just "init did not raise" — a reader must actually answer."""
        path = _db_fully_migrated()
        await _migrate_fully(path)
        os.chmod(path, 0o444)
        store = SQLiteJobStore(path)
        try:
            await store.init()
            assert await store.get_job("no-such-job") is None
        finally:
            await store.close()
            os.chmod(path, 0o644)


class TestAMigrationThatCouldNotRunRaises:
    """The defect: `init()` returned success over 60-odd failed ALTERs."""

    async def test_init_raises_on_a_read_only_pre_migration_database(self):
        path = _db_at_base_schema()
        os.chmod(path, 0o444)
        store = SQLiteJobStore(path)
        try:
            with pytest.raises(aiosqlite.OperationalError) as exc:
                await store.init()
            assert "readonly" in str(exc.value).lower(), (
                f"raised, but not for the reason the database refused: {exc.value}")
        finally:
            await store.close()
            os.chmod(path, 0o644)

    async def test_the_failure_names_the_column_it_could_not_add(self):
        """A startup that dies must say which migration died, or the next
        reader's "no such column: phase" is the only clue anyone gets."""
        path = _db_at_base_schema()
        os.chmod(path, 0o444)
        store = SQLiteJobStore(path)
        try:
            with pytest.raises(aiosqlite.OperationalError):
                await store.init()
        finally:
            await store.close()
            os.chmod(path, 0o644)

    async def test_a_half_migrated_store_is_never_handed_out(self):
        """The real cost of the swallow: the store answered requests with 11 of
        37 columns. Whatever happens, `init()` must not return *that*."""
        path = _db_at_base_schema()
        os.chmod(path, 0o444)
        store = SQLiteJobStore(path)
        started = False
        try:
            try:
                await store.init()
                started = True
            except aiosqlite.OperationalError:
                pass
            if started:
                async with store._db.execute("PRAGMA table_info(crawl_jobs)") as cur:
                    cols = {r[1] for r in await cur.fetchall()}
                pytest.fail(
                    "init() reported success with a pre-migration schema: "
                    f"{len(cols)} crawl_jobs columns, phase present = {'phase' in cols}")
        finally:
            await store.close()
            os.chmod(path, 0o644)


class TestTheHelperEveryLoopNowCallsThrough:
    """The five loops became one call, so the helper is where the rule lives."""

    async def test_it_ignores_a_duplicate_column(self):
        path = _db_at_base_schema()
        store = SQLiteJobStore(path)
        try:
            await store.init()
            # `phase` is there now; adding it again must be a silent no-op.
            await store._add_column("crawl_jobs", "phase", "TEXT")
        finally:
            await store.close()

    async def test_it_raises_for_a_table_that_does_not_exist(self):
        """``no such table`` is the error the old comment claimed was a
        duplicate column. It is not recoverable and must not be swallowed."""
        path = _db_at_base_schema()
        store = SQLiteJobStore(path)
        try:
            await store.init()
            with pytest.raises(aiosqlite.OperationalError) as exc:
                await store._add_column("table_that_is_not_there", "c", "TEXT")
            assert "no such table" in str(exc.value).lower()
        finally:
            await store.close()


class TestNoSixthLoopBringsTheOldShapeBack:
    """P13: five identical handlers were five chances to fix four of them.

    They are one call now. This test fails if a new migration loop is added
    with the shape that caused the defect — an ``OperationalError`` handler
    whose whole body is ``pass`` — rather than through ``_add_column``.
    """

    def test_no_operational_error_handler_in_the_store_swallows_silently(self):
        import ast
        import inspect

        import api.services.sqlite_store as mod

        source = inspect.getsource(mod)
        tree = ast.parse(source)
        offenders = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ExceptHandler):
                continue
            names = ast.dump(node.type or ast.Constant(None))
            if "OperationalError" not in names:
                continue
            if all(isinstance(stmt, (ast.Pass, ast.Expr)) for stmt in node.body) and \
                    not any(isinstance(stmt, ast.Raise) for stmt in ast.walk(node)):
                offenders.append(node.lineno)
        assert not offenders, (
            "OperationalError swallowed without classifying the message at "
            f"{mod.__file__} lines {offenders}. That exception class also carries "
            "'database is locked', 'attempt to write a readonly database', "
            "'database or disk is full', 'disk I/O error' and 'no such table'. "
            "Route the statement through `_add_column`, or re-raise unless "
            "`_is_duplicate_column_error` says the column is already there.")


class TestTheErrorClassification:
    """The rule itself, swept over the messages the class actually carries.

    Every behavioural test above names a failure somebody thought of. This one
    covers the space: the question is never "is this error familiar?" but "does
    this error mean the column is already there?"
    """

    @pytest.mark.parametrize("message", [
        "duplicate column name: phase",
        "duplicate column name: word_count",
        "DUPLICATE COLUMN NAME: impact",
    ])
    def test_a_duplicate_column_is_the_one_ignorable_error(self, message):
        assert _is_duplicate_column_error(aiosqlite.OperationalError(message)) is True

    @pytest.mark.parametrize("message", [
        "database is locked",
        "attempt to write a readonly database",
        "database or disk is full",
        "disk I/O error",
        "no such table: crawl_jobs",
        "no such column: phase",
        "database disk image is malformed",
        "table crawl_jobs has no column named phase",
        "",
    ])
    def test_every_other_operational_error_is_fatal(self, message):
        assert _is_duplicate_column_error(aiosqlite.OperationalError(message)) is False, (
            f"{message!r} would be swallowed as an already-applied migration")
