"""Item 4.2 — a check that crashed must not render as a check that passed.

Spec:  the Phase 8 confirmed-leads spec (folded 2026-11-30) §6.2
       docs/functional-specification.md §4.40

Fourteen ``except Exception`` handlers across ``issue_checker.py``,
``checkers/ai_readiness.py`` and ``checkers/cross_page.py`` keep one broken
checker from taking down a crawl — which is right. Six of them only logged, two
did not even do that, and in every case the dashboard afterwards was
indistinguishable from one where the check had run and found nothing:

    schema typing raises   ->  no schema findings  ->  "schema is fine"
    _entity_cfg() raises   ->  no E5.1-E5.4 rows   ->  "contact details are fine"

The failures now travel to the reader as ``CHECKS_INCOMPLETE`` (per page) and
``SITE_CHECKS_INCOMPLETE`` (per site), both impact 0, and the API separates the
two reasons a check might be missing: ``checks_not_run`` for a check this SCOPE
cannot perform (a single-page scan has no site graph) and
``checks_failed_this_run`` for a check that was attempted and raised. Collapsing
those into one list was the defect rejected in item 2.

Every failure below is induced at the real call site — the helper the checker
imports is made to raise — not by calling ``incomplete.record`` directly. A test
that calls the recorder proves the recorder works and nothing about whether any
checker is wired to it.
"""
from __future__ import annotations

import logging

import pytest

from api.crawler.checkers import incomplete
from api.crawler.checkers.cross_page import check_cross_page
from api.crawler.issue_checker import check_page
from api.crawler.parser import ParsedPage

# The repo's page builder, shared by six other test modules. A second copy here
# would be one more thing to update the next time ParsedPage gains a required
# field — and the first draft of this file was exactly that copy, which did not
# construct.
from tests.test_issue_checker import _page as _base_page

BASE = "https://example.com/"


def _page(url: str = BASE, **kw) -> ParsedPage:
    return _base_page(url, **kw)


def _a_site() -> list[ParsedPage]:
    """Enough pages for the site-scoped checks to run at all.

    `_check_entity_consistency` returns early below TT_MIN_PAGES_SITE_CHECKS
    (3), and `_check_entity_values` is called after that return — so a
    two-page fixture exercises the gate, not the check. The first draft of
    this file used two pages and reported "a broken entity config said
    nothing", which was true and had nothing to do with the config.
    """
    return [_page(BASE),
            _page(BASE + "about/", title="About This Place Of Ours Here"),
            _page(BASE + "contact/", title="Contact Us At This Address Here")]


def _codes(issues) -> list[str]:
    return [i.code for i in issues]


def _note(issues, code: str):
    found = [i for i in issues if i.code == code]
    assert len(found) <= 1, f"{code} emitted {len(found)} times, expected at most one"
    return found[0] if found else None


# ---------------------------------------------------------------------------
# Controls first. If a healthy page or site starts carrying one of these
# notes, the fix has turned every clean result into a reported failure and
# nothing below means anything.
# ---------------------------------------------------------------------------


class TestAHealthyRunSaysNothing:
    def test_a_normal_page_carries_no_incomplete_note(self):
        assert "CHECKS_INCOMPLETE" not in _codes(check_page(_page()))

    def test_a_normal_site_carries_no_incomplete_note(self):
        issues = check_cross_page(_a_site(), start_url=BASE)
        assert "SITE_CHECKS_INCOMPLETE" not in _codes(issues)

    def test_the_real_findings_still_arrive(self):
        """The wrapper must return the checks' own output unchanged."""
        issues = check_page(_page(title=None))
        assert "TITLE_MISSING" in _codes(issues)


# ---------------------------------------------------------------------------
# The page scope.
# ---------------------------------------------------------------------------


class TestAFailedPageCheckIsReported:
    def test_a_raising_extractability_check_is_named(self, monkeypatch):
        def boom(*_a, **_k):
            raise RuntimeError("extractability exploded")

        monkeypatch.setattr("api.services.extractability.diagnose_extractability",
                            boom)
        note = _note(check_page(_page()), "CHECKS_INCOMPLETE")
        assert note is not None, "a raising extractability check said nothing"
        assert "content_extractability" in note.extra["checks"]

    def test_a_raising_answerability_check_is_named(self, monkeypatch):
        def boom(*_a, **_k):
            raise RuntimeError("answerability exploded")

        monkeypatch.setattr("api.services.extractability.audit_answerability", boom)
        note = _note(check_page(_page()), "CHECKS_INCOMPLETE")
        assert note is not None
        assert "GEO_SUMMARY_BURIED" in note.extra["checks"]

    def test_two_failures_are_one_note_naming_both(self, monkeypatch):
        """One row per page, however many checks broke. The count is what a
        reader needs; forty rows saying "a check failed" is noise."""
        def boom(*_a, **_k):
            raise RuntimeError("exploded")

        monkeypatch.setattr("api.services.extractability.diagnose_extractability", boom)
        monkeypatch.setattr("api.services.extractability.audit_answerability", boom)
        note = _note(check_page(_page()), "CHECKS_INCOMPLETE")
        assert note is not None
        assert set(note.extra["checks"]) >= {"content_extractability",
                                             "GEO_SUMMARY_BURIED"}
        assert note.extra["count"] == len(note.extra["checks"])

    def test_the_crawl_still_finishes(self, monkeypatch):
        """The handlers exist so one broken checker cannot kill a crawl. The
        disclosure must not undo that."""
        def boom(*_a, **_k):
            raise RuntimeError("exploded")

        monkeypatch.setattr("api.services.extractability.diagnose_extractability", boom)
        issues = check_page(_page(title=None))
        assert "TITLE_MISSING" in _codes(issues)

    def test_the_note_hangs_on_the_page_that_failed(self, monkeypatch):
        def boom(*_a, **_k):
            raise RuntimeError("exploded")

        monkeypatch.setattr("api.services.extractability.diagnose_extractability", boom)
        url = BASE + "deep/page/"
        note = _note(check_page(_page(url)), "CHECKS_INCOMPLETE")
        assert note.page_url == url

    def test_the_note_costs_the_site_nothing(self):
        from api.crawler.checkers.registry import _ISSUE_SCORING
        for code in ("CHECKS_INCOMPLETE", "SITE_CHECKS_INCOMPLETE"):
            assert _ISSUE_SCORING[code][0] == 0, code


class TestOnePagesFailureIsNotAnothers:
    def test_the_scope_does_not_leak_between_pages(self, monkeypatch):
        """A ContextVar list that outlived its scope would mark every later
        page as broken — a false positive on every row of the dashboard, which
        is worse than the silence this item is fixing."""
        calls = {"n": 0}

        def boom_once(*_a, **_k):
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("exploded on the first page only")
            return None

        monkeypatch.setattr("api.services.extractability.diagnose_extractability",
                            boom_once)
        first = check_page(_page(BASE + "one/"))
        second = check_page(_page(BASE + "two/"))
        assert "CHECKS_INCOMPLETE" in _codes(first)
        assert "CHECKS_INCOMPLETE" not in _codes(second)


# ---------------------------------------------------------------------------
# The site scope.
# ---------------------------------------------------------------------------


class TestAFailedSiteCheckIsReported:
    def test_a_broken_entity_config_is_named(self, monkeypatch):
        """The worst of the fourteen: `_entity_cfg()` raising removes
        E5.1-E5.4 from the whole site, and the entity panel then showed no
        findings — which reads as contact details that are all correct."""
        import api.crawler.checkers.cross_page as cp

        def boom():
            raise RuntimeError("entity config unreadable")

        monkeypatch.setattr(cp, "_entity_cfg", boom)
        note = _note(check_cross_page(_a_site(), start_url=BASE),
                     "SITE_CHECKS_INCOMPLETE")
        assert note is not None, "a broken entity config said nothing"
        assert "entity_value_checks" in note.extra["checks"]

    def test_the_site_note_hangs_on_the_start_url(self, monkeypatch):
        import api.crawler.checkers.cross_page as cp
        monkeypatch.setattr(cp, "_entity_cfg",
                            lambda: (_ for _ in ()).throw(RuntimeError("x")))
        note = _note(check_cross_page(_a_site(), start_url=BASE),
                     "SITE_CHECKS_INCOMPLETE")
        assert note.page_url == BASE

    def test_with_no_start_url_it_falls_back_to_a_real_page(self, monkeypatch):
        """A site finding still has to hang somewhere a reader can click."""
        import api.crawler.checkers.cross_page as cp
        monkeypatch.setattr(cp, "_entity_cfg",
                            lambda: (_ for _ in ()).throw(RuntimeError("x")))
        note = _note(check_cross_page(_a_site()), "SITE_CHECKS_INCOMPLETE")
        assert note.page_url == BASE

    def test_the_site_note_is_site_scoped(self):
        """A cross-page check fails once for the site, not once per page.
        Page scope would charge the same failure N times over."""
        from api.crawler.checkers.registry import _CATALOGUE
        assert _CATALOGUE["SITE_CHECKS_INCOMPLETE"].scope == "site"
        assert _CATALOGUE["CHECKS_INCOMPLETE"].scope == "page"

    def test_an_empty_site_is_not_a_failed_site(self, monkeypatch):
        import api.crawler.checkers.cross_page as cp
        monkeypatch.setattr(cp, "_entity_cfg",
                            lambda: (_ for _ in ()).throw(RuntimeError("x")))
        assert check_cross_page([], start_url=BASE) == []


# ---------------------------------------------------------------------------
# The collector itself.
# ---------------------------------------------------------------------------


class TestTheCollector:
    def test_nothing_recorded_drains_empty(self):
        with incomplete.collecting():
            assert incomplete.drain() == []

    def test_a_name_is_recorded_once_however_often_it_fails(self):
        """orphan_detection has three handlers and can fire per page and per
        link. The reader wants the check named, not a tally."""
        with incomplete.collecting():
            for _ in range(5):
                incomplete.record("orphan_detection", RuntimeError("x"))
            assert incomplete.drain() == ["orphan_detection"]

    def test_order_is_the_order_they_first_failed(self):
        with incomplete.collecting():
            incomplete.record("b")
            incomplete.record("a")
            incomplete.record("b")
            assert incomplete.drain() == ["b", "a"]

    def test_outside_a_scope_recording_is_harmless(self):
        """Several tests and tools call checkers directly rather than through
        an entry point. Those calls must behave exactly as they did."""
        incomplete.record("something", RuntimeError("x"))
        assert incomplete.drain() == []

    def test_an_empty_drain_is_not_proof_a_scope_was_open(self):
        """The adversarial reading: `drain() == []` means "nothing failed OR
        nobody was listening". A caller that treats it as "the scope ran
        clean" would publish a guarantee it does not have."""
        assert incomplete.drain() == []
        with incomplete.collecting():
            assert incomplete.drain() == []

    def test_the_scope_closes_even_when_the_body_raises(self, monkeypatch):
        with pytest.raises(RuntimeError):
            with incomplete.collecting():
                incomplete.record("x")
                raise RuntimeError("boom")
        assert incomplete.drain() == []

    def test_a_failure_is_always_logged_even_with_no_scope(self, caplog):
        with caplog.at_level(logging.WARNING,
                             logger="api.crawler.checkers.incomplete"):
            incomplete.record("a_check", RuntimeError("the reason"))
        record = next(r for r in caplog.records
                      if r.message == "check_did_not_complete")
        assert record.check == "a_check"
        assert "the reason" in record.error


# ---------------------------------------------------------------------------
# The two reasons a check can be missing stay apart.
# ---------------------------------------------------------------------------


class TestScopeAndFailureAreDifferentReasons:
    def test_a_runtime_failure_joins_checks_not_run(self, monkeypatch):
        """The acceptance wording: "a swallowed check appears in
        checks_not_run"."""
        from api.routers.crawl import _checks_not_run
        from api.crawler.checkers.registry import make_issue

        note = make_issue("CHECKS_INCOMPLETE", BASE)
        note.extra = {"checks": ["content_extractability"], "count": 1}
        assert "content_extractability" in _checks_not_run([note])

    def test_the_scope_list_is_still_there_on_its_own(self):
        from api.routers.crawl import (_checks_a_single_page_scan_cannot_run,
                                       _checks_not_run)
        assert set(_checks_a_single_page_scan_cannot_run()) <= set(_checks_not_run())
        assert _checks_not_run() == _checks_not_run(None)

    def test_the_two_reasons_are_separately_readable(self):
        """One list of "missing" would make a crashed checker and a scope that
        cannot run the check look identical — the shape rejected in item 2.
        The failures have their own key."""
        from api.routers.crawl import (_checks_that_failed_this_run,
                                       _checks_not_run)
        from api.crawler.checkers.registry import make_issue

        note = make_issue("SITE_CHECKS_INCOMPLETE", BASE)
        note.extra = {"checks": ["entity_value_checks"], "count": 1}
        assert _checks_that_failed_this_run([note]) == ["entity_value_checks"]
        assert "entity_value_checks" not in _checks_a_single_page_scope()
        assert "entity_value_checks" in _checks_not_run([note])

    def test_the_combined_list_has_no_duplicates(self):
        from api.routers.crawl import (_checks_a_single_page_scan_cannot_run,
                                       _checks_not_run)
        from api.crawler.checkers.registry import make_issue

        scope_names = _checks_a_single_page_scan_cannot_run()
        if not scope_names:
            pytest.skip("no scope-limited checks declared")
        note = make_issue("CHECKS_INCOMPLETE", BASE)
        note.extra = {"checks": [scope_names[0]], "count": 1}
        combined = _checks_not_run([note])
        assert len(combined) == len(set(combined))


def _checks_a_single_page_scope():
    from api.routers.crawl import _checks_a_single_page_scan_cannot_run
    return _checks_a_single_page_scan_cannot_run()
