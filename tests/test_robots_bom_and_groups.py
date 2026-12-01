"""A BOM'd robots.txt is obeyed, and a comment does not end a group.

Spec: docs/pending/2026-11-30_robots-bom-parser.md

Two defects in `api/crawler/robots.py:_parse_robots`, both outward-facing and
both about what the crawler *does* rather than what the dashboard shows:

1. A leading UTF-8 BOM survives `.strip()` -- `U+FEFF` is a format character,
   not whitespace -- so the first line's field name parses as
   `\\ufeffuser-agent` and matches nothing. `RobotFileParser` sees no
   `User-agent` line, builds no group, and `can_fetch()` returns True for every
   path: the crawl ignores the site's Disallow rules and its Crawl-delay while
   reporting that robots.txt was checked.

2. The manual second pass cleared its group state on any blank *or comment*
   line, and `Crawl-delay` is only read while that state is set. So an ordinary
   file -- `User-agent`, `Disallow`, `# Please crawl gently`, `Crawl-delay: 10`
   -- lost the delay, and the crawl used its own default spacing against a site
   that had asked for ten seconds.

Measured before the fix (2026-11-30): a clean file blocked `/wp-admin/` with
`crawl_delay=2.0`; the byte-identical file with a leading BOM blocked nothing
and parsed no delay. `Sitemap:` kept working in both, because it is read
regardless of group.

The blank-line case is deliberately NOT changed: the 1994 convention separated
records with blank lines, and treating one as a separator is the conservative
reading. `test_a_blank_line_still_ends_the_group` pins that as a decision, so a
later reader can see it was chosen rather than missed.
"""
from __future__ import annotations

import httpx
import pytest
import respx

from api.crawler.robots import CRAWLER_AGENT, _parse_robots
from api.routers.crawl import scan_single_page
from api.services.sqlite_store import SQLiteJobStore

ROBOTS_URL = "https://e.test/robots.txt"

# One fixture, used with and without a BOM, so the two cases cannot drift.
CLEAN = (
    "User-agent: *\n"
    "Disallow: /wp-admin/\n"
    "Disallow: /private/\n"
    "Crawl-delay: 2\n"
    "Sitemap: https://e.test/sitemap.xml\n"
)
BOM = "\ufeff"   # the escape, never the character itself:
# a literal U+FEFF here renders as `BOM = ""` to every reader, which is
# the readability defect this repo already carries against engine.py.

PROBE_PATHS = [
    "https://e.test/wp-admin/",
    "https://e.test/private/x",
    "https://e.test/public/",
    "https://e.test/",
]


def _parse(text: str):
    return _parse_robots(ROBOTS_URL, text)


def _blocked(parser) -> list[str]:
    return [p for p in PROBE_PATHS if not parser.can_fetch(CRAWLER_AGENT, p)]


class TestABomDoesNotDisarmRobotsTxt:
    """Criteria 1-3: the BOM'd file must behave as the clean one does."""

    def test_the_clean_fixture_actually_blocks_something(self):
        """Anti-vacuity. If the fixture blocked nothing, criterion 1 would be
        'no paths blocked == no paths blocked' and would pass with the parser
        removed entirely."""
        parser, delay, sitemaps = _parse(CLEAN)
        assert _blocked(parser) == ["https://e.test/wp-admin/",
                                    "https://e.test/private/x"]
        assert delay == 2.0
        assert len(sitemaps) == 1

    def test_bom_robots_blocks_the_same_paths(self):
        """Criterion 1."""
        clean, _, _ = _parse(CLEAN)
        bommed, _, _ = _parse(BOM + CLEAN)
        assert _blocked(bommed) == _blocked(clean), (
            f"a leading BOM changed which paths the crawler may fetch: "
            f"clean blocks {_blocked(clean)}, BOM'd blocks {_blocked(bommed)}. "
            f"An empty list means the crawl would fetch everything the site "
            f"disallowed."
        )

    def test_bom_robots_keeps_crawl_delay(self):
        """Criterion 2."""
        _, clean_delay, _ = _parse(CLEAN)
        _, bom_delay, _ = _parse(BOM + CLEAN)
        assert bom_delay == clean_delay == 2.0, (
            f"a leading BOM changed the crawl delay from {clean_delay} to "
            f"{bom_delay}; None means we crawl at our own default spacing "
            f"against a site that asked us not to"
        )

    def test_bom_robots_keeps_sitemaps(self):
        """Criterion 3. This one passed before the fix; it is here so a
        regression in the strip cannot hide behind the other two."""
        _, _, clean_maps = _parse(CLEAN)
        _, _, bom_maps = _parse(BOM + CLEAN)
        assert bom_maps == clean_maps == ["https://e.test/sitemap.xml"]

    def test_a_non_leading_feff_is_not_stripped(self):
        """Criterion 5 -- the adversarial case.

        A fix written as `text.replace("\\ufeff", "")` would pass criteria 1-3
        and silently corrupt a path containing a deliberate zero-width
        no-break space. A BOM is only a BOM as the first bytes of a file.
        """
        text = "User-agent: *\nDisallow: /a" + BOM + "b/\nCrawl-delay: 2\n"
        parser, delay, _ = _parse(text)
        assert delay == 2.0, "the fixture itself must parse"
        assert not parser.can_fetch(CRAWLER_AGENT, "https://e.test/a" + BOM + "b/"), (
            "the inner U+FEFF was stripped out of the rule, so the rule no "
            "longer matches the path the site actually wrote"
        )

    def test_only_one_leading_bom_worth_of_text_is_removed(self):
        """A second adversarial shape: the strip must not eat real content.

        `lstrip` takes a character set, so `lstrip("\\ufeffU")` would also eat
        the `U` of `User-agent`. Pinning it against a fixture whose first
        character after the BOM is one that appears in no sensible strip set.
        """
        parser, delay, _ = _parse(BOM + CLEAN)
        assert delay == 2.0
        assert _blocked(parser), "the first directive was consumed by the strip"


class TestACommentDoesNotEndAGroup:
    """Criteria 7-8."""

    GROUP = "User-agent: *\nDisallow: /x/\n"

    def test_the_delay_parses_with_no_comment_at_all(self):
        """Anti-vacuity for the two tests below."""
        _, delay, _ = _parse(self.GROUP + "Crawl-delay: 10\n")
        assert delay == 10.0

    def test_a_comment_does_not_end_the_group(self):
        """Criterion 7 -- the live defect."""
        _, delay, _ = _parse(self.GROUP + "# Please crawl gently\nCrawl-delay: 10\n")
        assert delay == 10.0, (
            "a comment between the User-agent line and Crawl-delay dropped the "
            "delay; only a User-agent line starts a new group, in both the "
            "original convention and Google's current specification"
        )

    def test_an_indented_comment_also_does_not_end_the_group(self):
        """The same rule through the `.strip()`, which is a separate path."""
        _, delay, _ = _parse(self.GROUP + "   # indented\nCrawl-delay: 10\n")
        assert delay == 10.0

    def test_a_user_agent_line_starts_a_new_group(self):
        """Criterion 8 -- the fix must not merge groups.

        If comments no longer reset the state, the risk is the opposite error:
        never resetting, so another agent's directives leak into ours. The
        first group here is for an agent that is not us, and its delay of 99
        must not win.
        """
        text = ("User-agent: SomeOtherBot\n"
                "Crawl-delay: 99\n"
                "User-agent: *\n"
                "Crawl-delay: 10\n")
        _, delay, _ = _parse(text)
        assert delay == 10.0, (
            f"got {delay}: a group belonging to another agent was applied to "
            f"us, or the group boundary was lost"
        )

    def test_another_agents_delay_alone_is_not_adopted(self):
        """The same leak, with no group of our own to fall back on."""
        _, delay, _ = _parse("User-agent: SomeOtherBot\n# c\nCrawl-delay: 99\n")
        assert delay is None, f"adopted another agent's delay of {delay}"

    def test_a_blank_line_still_ends_the_group(self):
        """A decision, pinned so it reads as chosen rather than overlooked.

        The 1994 convention separated records with blank lines; Google's
        current specification ignores them. This repo keeps the conservative
        reading, and the spec says so. Changing it is a behaviour choice that
        needs its own micro-spec, and this test is what will fail when
        somebody makes it -- which is the point.
        """
        _, delay, _ = _parse(self.GROUP + "\nCrawl-delay: 10\n")
        assert delay is None, (
            "blank-line handling changed. That is a behaviour choice, not a "
            "bug fix: see docs/functional-specification.md section 4.46, "
            "\"The blank-line case is deliberately unchanged\", and write a "
            "micro-spec before changing this test."
        )


@pytest.fixture
async def store(tmp_path):
    s = SQLiteJobStore(db_path=str(tmp_path / "t.db"))
    await s.init()
    try:
        yield s
    finally:
        await s.close()


PAGE = "https://e.test/a-page/"
HTML = (
    "<html><head><title>A page with a reasonable title here</title>"
    '<meta name="description" content="'
    + "A description of the page that is long enough to be plausible. " * 2
    + '"></head><body><h1>A heading</h1><p>Body text.</p></body></html>'
)


async def _scan_with_robots(store, robots_text: str) -> list[str]:
    """Drive the real rescan path and return the rules it would show."""
    with respx.mock(assert_all_mocked=False, assert_all_called=False) as rx:
        rx.get(ROBOTS_URL).mock(return_value=httpx.Response(
            200, text=robots_text, headers={"content-type": "text/plain"}))
        rx.get(PAGE).mock(return_value=httpx.Response(
            200, text=HTML, headers={"content-type": "text/html"}))
        rx.route().mock(return_value=httpx.Response(404, text="nope"))
        result = await scan_single_page(url=PAGE, authenticated=False, store=store)
    job_id = result["job_id"] if isinstance(result, dict) else result.job_id
    job = await store.get_job(job_id)
    return list(job.robots_txt_rules or [])


class TestTheRescanPathShowsDirectivesOnly:
    """Criterion 6 -- the second implementation of the same display filter.

    `api/routers/crawl.py` filters robots.txt again with its own copy of the
    rule. It already calls `.strip()`, so an indented comment is handled; it
    had no BOM strip, so a BOM'd comment was shown to the reader as one of the
    site's own directives. An earlier revision of the spec claimed the
    `.strip()` was missing too; measurement showed it is not, and the spec
    records that correction.

    This drives the real endpoint rather than re-implementing the loop, because
    a test that copies the filter asserts only that the copy agrees with
    itself.
    """

    async def test_the_scan_reports_the_rules_at_all(self, store):
        """Anti-vacuity: an empty list satisfies every 'no comment is shown'
        assertion below."""
        rules = await _scan_with_robots(store, CLEAN)
        assert "User-agent: *" in rules and "Disallow: /wp-admin/" in rules, rules

    async def test_rescan_does_not_show_a_bom_comment_as_a_rule(self, store):
        """Criterion 6 -- the live defect at this site."""
        rules = await _scan_with_robots(
            store, BOM + "# Added by a plugin\n" + CLEAN)
        offenders = [r for r in rules if "#" in r or BOM in r]
        assert not offenders, (
            f"the rescan showed {offenders} among the site's directives. A "
            f"comment presented as a rule is a statement about the reader's "
            f"site that is not true."
        )
        assert "User-agent: *" in rules, (
            f"the BOM strip removed real directives too: {rules}"
        )

    async def test_rescan_still_skips_an_indented_comment(self, store):
        """The behaviour that was already correct, pinned so the BOM fix
        cannot regress it."""
        rules = await _scan_with_robots(store, "   # indented\n" + CLEAN)
        assert not [r for r in rules if r.lstrip().startswith("#")], rules
