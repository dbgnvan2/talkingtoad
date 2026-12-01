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
# Length is deliberate: at 253 characters the earlier fixture caught a `[:200]`
# cut but not a `[:300]` one, which the second QA gate had named as a surviving
# mutation. Found by the third Phase 9 QA gate (R4).
LONG_PATH = "/" + "deep-path-segment/" * 18          # 325 characters
LONG_RULE = f"Disallow: {LONG_PATH}"                 # 335 characters

ROBOTS_TXT = (
    "# This is a comment and must not be shown as a rule\n"
    "\n"
    "User-agent: *   \n"                 # trailing whitespace: must be trimmed
    "Disallow: /wp-admin/\n"
    "Crawl-delay: 10\n"
    "   \n"
    "   # an indented comment is still a comment\n"
    "\tAllow: /wp-admin/admin-ajax.php\n"   # leading tab: must be trimmed
    "#\n"
    "Sitemap: https://example.com/sitemap.xml\n"
    f"{LONG_RULE}\n"
    "Disallow /no-colon-typo/\n"         # malformed: still what the file says
    "Disallow: /wp-admin/\n"             # a repeat: must not be deduplicated
    "Disallow: /private/ # a trailing comment is part of the line\n"
)

EXPECTED = [
    "User-agent: *",
    "Disallow: /wp-admin/",
    "Crawl-delay: 10",
    "Allow: /wp-admin/admin-ajax.php",
    "Sitemap: https://example.com/sitemap.xml",
    LONG_RULE,
    # A line with no colon is malformed robots.txt, and is kept anyway: the
    # filter's job is to show the reader what the file says, and a line we
    # cannot parse is still a line the site published.
    "Disallow /no-colon-typo/",
    # The same directive twice. robots.txt has no rule against it, and
    # collapsing it would understate what the file contains.
    "Disallow: /wp-admin/",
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
        assert len(LONG_RULE) > 300, (
            "fixture no longer tests truncation past a 300-character cut; "
            "lengthen LONG_PATH rather than lowering this bound"
        )

    @pytest.mark.asyncio
    async def test_a_repeated_directive_is_shown_as_often_as_it_appears(self):
        """Collapsing duplicates would understate what the file contains.

        robots.txt does not forbid repeating a directive, and a reader
        comparing the dashboard against their own file must see the same
        number of lines. Closes the dedupe mutation the second QA gate left
        surviving.
        """
        preflight = await _run(ROBOTS_TXT)
        wp = [r for r in preflight.robots_rules if r == "Disallow: /wp-admin/"]
        assert len(wp) == 2, (
            f"the repeated directive was collapsed: {wp}. The fixture holds it "
            f"twice; the reader's file does too."
        )

    @pytest.mark.asyncio
    async def test_a_directive_with_no_colon_is_still_shown(self):
        """A line we cannot parse is still a line the site published.

        Filtering on `":" in line` would be a plausible way to drop noise, and
        would silently hide a missing-colon typo -- exactly the mistake the
        reader most needs to see, because their crawler-facing rule is not
        taking effect. Closes the colon-filter mutation.
        """
        preflight = await _run(ROBOTS_TXT)
        assert "Disallow /no-colon-typo/" in preflight.robots_rules, (
            "a malformed, colon-less directive was dropped; the reader cannot "
            "see the typo that stops their rule working"
        )

    @pytest.mark.asyncio
    async def test_the_crawl_delay_the_crawler_obeys_is_shown_to_the_reader(self):
        """The one directive the reader can check against our own behaviour.

        `_preflight` parses `Crawl-delay` into the spacing the crawl actually
        uses, a few lines above this filter. If the filter dropped or altered
        that line, the dashboard would show a different politeness contract
        from the one we honoured — and the reader has no way to tell which is
        real. Named by the second QA gate as the most realistic of four
        surviving mutations. This test closes one of the four -- dropping every
        `Crawl-delay:` line. The other three are closed by the fixture and the
        tests beside it: dedupe by the repeated `Disallow: /wp-admin/`, a colon
        filter by `Disallow /no-colon-typo/`, and a `[:300]` truncation by
        `LONG_RULE` at 335 characters. An earlier version of this docstring
        claimed all four were closed here; three of them were not closed
        anywhere. Found by the third Phase 9 QA gate (R4).

        The directive sits high in the group, above the fixture's first
        comment and above its first whitespace-only line, because
        `_parse_robots` used to drop any `Crawl-delay` that followed either --
        a separate defect, found while writing this test and half-fixed on
        2026-11-30 (functional-specification 4.46, "A second defect in the same
        function"). Measured after that fix: a delay below a comment, indented
        or not, is now read (10.0), and a delay below a whitespace-only line is
        still dropped (None), because the blank-line reset is deliberately
        unchanged. So only the second half of the placement still matters, and
        the line stays where it is -- this test is here to assert the display
        filter's contract, and it should not fail for a reason that belongs to
        the parser.
        """
        preflight = await _run(ROBOTS_TXT)
        assert "Crawl-delay: 10" in preflight.robots_rules, (
            f"the crawl-delay directive was not reported: "
            f"{preflight.robots_rules}"
        )
        # And the crawl really did read it, so the two cannot drift apart
        # silently: 10s, not the default spacing.
        assert preflight.crawl_delay_s == 10.0, (
            f"the reported rule and the honoured delay disagree: "
            f"rule says 10, crawl used {preflight.crawl_delay_s}"
        )

    @pytest.mark.asyncio
    async def test_a_byte_order_mark_does_not_turn_a_comment_into_a_rule(self):
        """A BOM'd first line is the original defect, by a side door.

        `"\ufeff".strip()` does not remove U+FEFF -- it is a format character,
        not whitespace -- so `"\ufeff# comment".strip().startswith("#")` is
        False and the comment is kept as a directive. Legal robots.txt, and
        what some generators emit. Found by the second Phase 9 QA gate (D4);
        the llms.txt check in the same function already stripped it.
        """
        preflight = await _run("\ufeff" + ROBOTS_TXT)
        assert preflight.robots_found is True
        offenders = [r for r in preflight.robots_rules if "#" in r[:1]]
        assert not offenders, f"a BOM'd comment was kept as a rule: {offenders}"
        assert preflight.robots_rules == EXPECTED, (
            "a BOM must change nothing about the rules reported: "
            f"{preflight.robots_rules}"
        )

    @pytest.mark.asyncio
    async def test_a_byte_order_mark_does_not_corrupt_a_kept_directive(self):
        """The other half: a BOM before a real directive must not survive.

        Stripping only the comment case would leave `\ufeffUser-agent: *` in
        the list, which renders as a stray glyph in front of the rule.
        """
        preflight = await _run("\ufeffUser-agent: *\nDisallow: /x/\n")
        assert preflight.robots_rules == ["User-agent: *", "Disallow: /x/"], (
            f"BOM leaked into a kept directive: {preflight.robots_rules!r}"
        )
        assert not any("\ufeff" in r for r in preflight.robots_rules)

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
