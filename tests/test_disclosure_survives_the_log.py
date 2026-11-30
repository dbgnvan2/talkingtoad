"""A disclosure written to the log must survive the LoggerAdapter.

Spec:  the Phase 8 confirmed-leads spec (folded 2026-11-30) §6
       docs/functional-specification.md §4.37

``logging.LoggerAdapter.process`` does ``kwargs["extra"] = self.extra`` — it
REPLACES the call site's payload with the adapter's own. The engine logs through
``_MergingLogAdapter(logger, {"job_id": job_id})``, so every structured
disclosure in the crawl reached the log with the message and ``job_id`` and
nothing else:

    log.info("image_cap_reached", extra={"seen": 812, "collected": 500})
      -> record has job_id, no seen, no collected

Those lines are the last place a dropped count could be recovered once the UI
has rendered a total, so a discarded ``extra`` is the "computed and never
rendered" defect (P25) applied to logs. Item 4 adds the counts this depends on,
which is why the adapter is fixed in the same change rather than noted.

The stdlib's own fix is ``merge_extra=True``. It is **Python 3.13+**, and the
`Dockerfile` pins **3.11**, so using it would raise TypeError in the image that
ships while passing on the 3.14 interpreter development runs. CI runs both for
exactly this reason.
"""
from __future__ import annotations

import logging
import sys

import pytest

from api.crawler.engine import _MergingLogAdapter

LOGGER_NAME = "tests.disclosure"


@pytest.fixture
def adapter():
    return _MergingLogAdapter(logging.getLogger(LOGGER_NAME), {"job_id": "job-1"})


def _record(caplog, message: str) -> logging.LogRecord:
    found = [r for r in caplog.records if r.message == message]
    assert len(found) == 1, f"expected one {message!r} record, got {len(found)}"
    return found[0]


class TestTheCallSitesPayloadArrives:
    def test_a_disclosure_payload_reaches_the_record(self, adapter, caplog):
        with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
            adapter.info("image_cap_reached", extra={"seen": 812, "collected": 500})
        record = _record(caplog, "image_cap_reached")
        assert record.seen == 812
        assert record.collected == 500

    def test_the_adapters_own_context_still_arrives(self, adapter, caplog):
        """Merging, not swapping: losing job_id would make every line in a
        multi-job log unattributable."""
        with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
            adapter.info("image_cap_reached", extra={"seen": 812})
        record = _record(caplog, "image_cap_reached")
        assert record.job_id == "job-1"
        assert record.seen == 812

    def test_no_extra_at_all_still_carries_the_context(self, adapter, caplog):
        with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
            adapter.warning("something_happened")
        assert _record(caplog, "something_happened").job_id == "job-1"

    def test_the_call_site_wins_a_collision(self, adapter, caplog):
        """The specific context beats the general one. A sub-job logging its
        own job_id means that job_id, not the parent's."""
        with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
            adapter.info("nested", extra={"job_id": "job-2"})
        assert _record(caplog, "nested").job_id == "job-2"

    def test_the_adapters_context_is_not_mutated_by_a_call(self, adapter, caplog):
        """A merge that wrote into self.extra would leak one line's payload
        into every later line on the same adapter."""
        with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
            adapter.info("first", extra={"seen": 1})
            adapter.info("second")
        assert adapter.extra == {"job_id": "job-1"}
        assert not hasattr(_record(caplog, "second"), "seen")

    def test_every_level_merges(self, adapter, caplog):
        with caplog.at_level(logging.DEBUG, logger=LOGGER_NAME):
            for level in ("debug", "info", "warning", "error"):
                getattr(adapter, level)(f"at_{level}", extra={"n": level})
        for level in ("debug", "info", "warning", "error"):
            assert _record(caplog, f"at_{level}").n == level


class TestTheFixDoesNotDependOnAnInterpreter:
    def test_the_stdlib_adapter_really_does_discard_extra(self, caplog):
        """The control. If a future stdlib release starts merging by default,
        this test turns red and the subclass can go — rather than sitting in
        the tree as a fix for a bug that no longer exists."""
        plain = logging.LoggerAdapter(logging.getLogger(LOGGER_NAME),
                                      {"job_id": "job-1"})
        with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
            plain.info("plain_adapter", extra={"seen": 812})
        record = _record(caplog, "plain_adapter")
        assert not hasattr(record, "seen"), (
            "the stdlib adapter now merges extra; _MergingLogAdapter may be "
            "removable — check the minimum interpreter in the Dockerfile first"
        )

    def test_the_fix_does_not_use_merge_extra(self):
        """`merge_extra=True` is 3.13+. The Dockerfile pins 3.11, so a fix
        built on it would raise TypeError in the image that ships while
        passing on the 3.14 interpreter this suite usually runs under — a
        green local suite and a broken production container."""
        import inspect
        source = inspect.getsource(_MergingLogAdapter)
        assert "merge_extra" not in source.replace("``merge_extra=True``", "")

    @pytest.mark.skipif(sys.version_info >= (3, 13),
                        reason="merge_extra exists from 3.13")
    def test_merge_extra_would_have_raised_here(self):
        with pytest.raises(TypeError):
            logging.LoggerAdapter(logging.getLogger(LOGGER_NAME), {},
                                  merge_extra=True)

    def test_the_subclass_works_on_this_interpreter(self, adapter, caplog):
        """Whichever interpreter this is. Both 3.11 and 3.14 run in CI."""
        with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
            adapter.info("portable", extra={"k": "v"})
        assert _record(caplog, "portable").k == "v"


class TestTheEngineUsesIt:
    def test_the_crawl_logs_through_the_merging_adapter(self):
        """A fixed adapter nobody uses fixes nothing (P25). Binds the fix to
        the call site rather than to the class in isolation."""
        import inspect

        import api.crawler.engine as engine
        source = inspect.getsource(engine.run_crawl)
        assert "_MergingLogAdapter(logger" in source, (
            "run_crawl no longer builds its log adapter through "
            "_MergingLogAdapter — every extra={} payload in the crawl is "
            "being discarded again"
        )
