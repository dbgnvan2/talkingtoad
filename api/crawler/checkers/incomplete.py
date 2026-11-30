"""Which checks did not finish, recorded instead of swallowed (Phase 8 item 4.2).

A checker that raises must not take the whole crawl down with it, so fourteen
call sites across ``issue_checker.py``, ``checkers/ai_readiness.py`` and
``checkers/cross_page.py`` wrap a check in ``except Exception``. Six of those
only logged, two did not even do that — and in every case the dashboard
afterwards was indistinguishable from one where the check had run and found
nothing. A check that could not run is not a clean result (P31), and a log line
nobody reads is not a disclosure (P2/P9).

This module is the one place a failed check is recorded, so the two scopes have
one implementation rather than two (P13):

* ``collecting()`` opens a scope — ``check_page`` for one page,
  ``check_cross_page`` for the site.
* ``record(check, exc)`` names the check that did not finish. It logs
  unconditionally, and adds the name to the open scope if there is one.
* ``drain()`` returns the names, deduplicated and ordered, for the note the
  entry point emits: ``CHECKS_INCOMPLETE`` per page, ``SITE_CHECKS_INCOMPLETE``
  for the site. Both are impact 0 — a note about our own failure must not move
  the site's score in either direction, the rule the item 2 UNVERIFIED codes
  established.

A ``ContextVar`` rather than a parameter: the recording sites sit up to three
calls deep inside functions whose signatures are part of the checker API, and
threading a collector through them would be a wider change than the fix. It is
also correct under asyncio — a context is per task, and the checkers themselves
never await, so two pages cannot interleave inside one scope.

Spec:  docs/functional-specification.md §4.40
Tests: tests/test_a_failed_check_is_not_a_clean_result.py
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from contextvars import ContextVar

logger = logging.getLogger(__name__)

# None means "nothing is collecting" — `record` then only logs, which is what
# happens when a checker is called directly (several tests do) rather than
# through an entry point.
_failed: ContextVar[list[str] | None] = ContextVar("failed_checks", default=None)


@contextmanager
def collecting():
    """Open a recording scope for the duration of one entry point's work."""
    token = _failed.set([])
    try:
        yield
    finally:
        _failed.reset(token)


def record(check: str, exc: BaseException | None = None, **context) -> None:
    """Note that *check* did not finish, and why.

    Always logs. Adds to the open scope when there is one, so a checker called
    outside an entry point behaves exactly as it did before.
    """
    logger.warning(
        "check_did_not_complete",
        extra={"check": check, "error": str(exc) if exc is not None else None,
               **context},
    )
    current = _failed.get()
    if current is not None and check not in current:
        current.append(check)


def drain() -> list[str]:
    """The checks recorded in the open scope, in the order they first failed.

    Returns an empty list when nothing failed, or when no scope is open — the
    caller must not read an empty list as proof that a scope was open.
    """
    current = _failed.get()
    return list(current) if current else []
