"""The robots.txt rules the dashboard shows are directives, not commentary.

Phase 9 QA gate finding Q4, docs/cycles/2026-11-30_phase9-qa-gate.md

`_preflight` reads robots.txt and keeps a list of its rules, which is persisted
as `robots_txt_rules` and shown to the reader as "here is what your robots.txt
says". The filter that decides what counts as a rule -- drop blank lines, drop
comment lines -- had no test. The gate demonstrated the gap by letting comment
lines through the filter and finding that nothing in 6,500 tests objected: the
probe returned `['# a comment line', 'User-agent: *', ...]` and the suite
stayed green. A comment presented as a directive is a statement about the
user's site that is not true.

These tests call `_preflight` directly rather than running a crawl. That is
possible because item 9.4 made it a module-level function; before the
extraction this filter could only be reached through all 1,715 lines of
`run_crawl`.
"""
from __future__ import annotations

import logging

import httpx
import pytest
import respx

from api.crawler.engine import CrawlSettings, _preflight

BASE = "https://example.com"

# A long directive, so a silent truncation of the kept line cannot pass.
LONG_PATH = "/" + "deep-path-segment/" * 14          # 253 characters
LONG_RULE = f"Disallow: {LONG_PATH}"

ROBOTS_TXT = (
    "# This is a comment and must not be shown as a rule\n"
    "\n"
    "User-agent: *   \n"                 # trailing whitespace: must be trimmed
    "Disallow: /wp-admin/\n"
    "   \n"
    "   # an indented comment is still a comment\n"
    "\tAllow: /wp-admin/admin-ajax.php\n"   # leading tab: must be trimmed
    "#\n"
    "Sitemap: https://example.com/sitemap.xml\n"
    f"{LONG_RULE}\n"
    "Disallow: /private/ # a trailing comment is part of the line\n"
)

EXPECTED = [
    "User-agent: *",
    "Disallow: /wp-admin/",
    "Allow: /wp-admin/admin-ajax.php",
    "Sitemap: https://example.com/sitemap.xml",
    LONG_RULE,
    # Documented, not endorsed: the filter drops lines that BEGIN with '#',
    # so a trailing comment stays attached to its directive. Changing that
    # would mean parsing robots.txt comment syntax, which is a decision about
    # what to show the reader rather than a bug in this filter.
    "Disallow: /private/ # a trailing comment is part of the line",
]


def _mock_site(robots_text: str):
    respx.get(f"{BASE}/robots.txt").mock(
        return_value=httpx.Response(200, text=robots_text))
    respx.get(url__regex=rf"{BASE}/sitemap.*").mock(
        return_value=httpx.Response(404))
    respx.route().mock(return_value=httpx.Response(
        404, text="not found", headers={"content-type": "text/html"}))


async def _run(robots_text: str):
    with respx.mock:
        _mock_site(robots_text)
        async with httpx.AsyncClient() as client:
            return await _preflight(
                BASE, CrawlSettings(crawl_delay_ms=0), client, 0.0,
                logging.getLogger("test"))


class TestOnlyDirectivesAreKept:
    @pytest.mark.asyncio
    async def test_comments_and_blank_lines_are_not_rules(self):
        preflight = await _run(ROBOTS_TXT)
        assert preflight.robots_rules == EXPECTED

    @pytest.mark.asyncio
    async def test_no_kept_line_begins_with_a_comment_marker(self):
        """The general rule, so a filter rewritten later still has to obey it."""
        preflight = await _run(ROBOTS_TXT)
        # An empty list satisfies "no comments" vacuously, which is how the
        # second QA gate passed this test with the filter deleted entirely.
        assert len(preflight.robots_rules) == len(EXPECTED), \
            f"expected {len(EXPECTED)} rules, got {preflight.robots_rules}"
        offenders = [r for r in preflight.robots_rules if r.lstrip().startswith("#")]
        assert not offenders, f"comments presented as directives: {offenders}"

    @pytest.mark.asyncio
    async def test_no_kept_line_is_blank_or_untrimmed(self):
        preflight = await _run(ROBOTS_TXT)
        assert len(preflight.robots_rules) == len(EXPECTED), \
            f"expected {len(EXPECTED)} rules, got {preflight.robots_rules}"
        assert all(r == r.strip() and r for r in preflight.robots_rules), \
            preflight.robots_rules
        # The fixture carries a directive with trailing whitespace and one with
        # a leading tab, so this is not satisfied by luck: `lstrip()` in place
        # of `strip()` fails here.
        assert "User-agent: *" in preflight.robots_rules
        assert "Allow: /wp-admin/admin-ajax.php" in preflight.robots_rules

    @pytest.mark.asyncio
    async def test_a_long_directive_is_kept_whole(self):
        """A silently truncated rule is a rule the site does not have."""
        preflight = await _run(ROBOTS_TXT)
        kept = [r for r in preflight.robots_rules if r.startswith("Disallow: /deep")]
        assert kept == [LONG_RULE], f"the long directive was altered: {kept}"
        assert len(LONG_RULE) > 200, "fixture no longer tests truncation"

    @pytest.mark.asyncio
    async def test_a_robots_txt_of_nothing_but_comments_yields_no_rules(self):
        """Adversarial: the empty answer must be empty, not a list of comments."""
        preflight = await _run("# all comment\n#\n   # indented\n\n")
        assert preflight.robots_rules == []
        # ...and the file was still found. "No rules" and "no robots.txt" are
        # different answers and must not collapse into one.
        assert preflight.robots_found is True

    @pytest.mark.asyncio
    async def test_a_missing_robots_txt_is_not_an_empty_rule_list(self):
        with respx.mock:
            respx.get(f"{BASE}/robots.txt").mock(return_value=httpx.Response(404))
            respx.route().mock(return_value=httpx.Response(404, text="x"))
            async with httpx.AsyncClient() as client:
                preflight = await _preflight(
                    BASE, CrawlSettings(crawl_delay_ms=0), client, 0.0,
                    logging.getLogger("test"))
        assert preflight.robots_found is False
        assert preflight.robots_rules == []
