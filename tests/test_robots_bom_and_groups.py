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

from pathlib import Path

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
def _reads_raw_text(source: str) -> bool:
    """Does this source read `.raw_text` by ordinary attribute access?

    The single definition of the consumer walk's predicate. The eleventh QA
    gate rejected a version of `test_the_walk_cannot_see_indirect_reads` that
    re-implemented this inline: widening the production walk left the test
    green, so it pinned its own copy and not the walk -- which is P13 and is
    already recorded in LEARNINGS.md as a failure of this exact shape. Both
    the walk over `api/` and the test for its blind spot now call this.
    """
    import ast

    tree = ast.parse(source)
    return any(
        isinstance(node, ast.Attribute) and node.attr == "raw_text"
        for node in ast.walk(tree)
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

    def test_the_strip_does_not_eat_the_character_after_the_bom(self):
        """A second adversarial shape: the strip must not eat real content.

        The fourth Phase 9 gate corrected this test's own reasoning (F5). It
        used to be called `test_only_one_leading_bom_worth_of_text_is_removed`
        -- which is not what it checks, since `CLEAN` has one BOM -- and its
        docstring claimed the first character after the BOM "appears in no
        sensible strip set" while naming `lstrip("\\ufeffU")` as the hazard.
        That character is `U`, the exact one named. The fixture was therefore
        the right one and the stated reason was the opposite of the truth.

        It is kept, under its real name, because it still pins the thing that
        matters: `User-agent` survives. The one-BOM question it used to claim
        is asserted properly in
        `TestTheBomRuleLivesInOnePlace.test_only_one_bom_is_taken_at_the_front`,
        and the strip is now `removeprefix`, which takes a string rather than a
        character set -- so neither eating a run nor eating the `U` is
        expressible any more.
        """
        parser, delay, _ = _parse(BOM + CLEAN)
        assert delay == 2.0
        assert _blocked(parser), "the first directive was consumed by the strip"
        assert CLEAN.startswith("U"), (
            "the fixture no longer starts with the character this test exists "
            "to protect; pick one that a careless strip set would eat"
        )

    def test_a_second_leading_u_feff_is_kept_as_content(self):
        """`_parse_robots`, at its own entry point, takes exactly one.

        The same rule the constructor holds, asserted here because
        `_parse_robots` is reachable directly with arbitrary text and so cannot
        inherit it.
        """
        parser, delay, _ = _parse(BOM + BOM + CLEAN)
        assert delay is None and not _blocked(parser), (
            "a second U+FEFF was stripped as if it were part of the BOM; it is "
            "a zero-width no-break space, and the file it leads really is "
            "malformed -- reporting it as parsed would be the wrong answer"
        )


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


class TestTheBomRuleLivesInOnePlace:
    """The invariant is held by `RobotsData`, not by each of its readers.

    The first version of this fix stripped the BOM in `_parse_robots` and in
    two of the places that read `RobotsData.raw_text`, and the spec said that
    was "all three places this rule is applied". It was not: a fourth reader,
    `api/services/ai_readiness.py`, kept parsing the unstripped text, and the
    fourth Phase 9 QA gate found it. A clean `User-agent: * / Disallow: /`
    yielded AI_BOT_BLANKET_DISALLOW; the same file with a BOM yielded
    AI_BOT_NO_AI_DIRECTIVES instead -- the dashboard told the reader the site
    published no AI directives when it had in fact disallowed every bot.

    Enumerating consumers correctly is not something to be trusted to care,
    which is the whole lesson: the rule now lives at the single construction
    point, and the tests below are about keeping it there.
    """

    def test_the_constructor_strips_a_leading_bom(self):
        from api.crawler.robots import RobotsData

        data = RobotsData(parser=None, crawl_delay=None, sitemap_urls=[],
                          raw_text=BOM + "User-agent: *\n")
        assert data.raw_text == "User-agent: *\n", (
            "RobotsData.raw_text still carries a BOM, so every consumer has to "
            "remember to strip one"
        )

    def test_the_constructor_leaves_an_interior_u_feff_alone(self):
        """Only the leading bytes of a file are a BOM.

        A `U+FEFF` anywhere else is a zero-width no-break space the site author
        put there on purpose. This is the same adversarial case criterion 5
        covers for `_parse_robots`, asserted again at the new location, because
        a `replace` here would pass every other test in this class.
        """
        from api.crawler.robots import RobotsData

        text = "User-agent: *\nDisallow: /a" + BOM + "b/\n"
        data = RobotsData(parser=None, crawl_delay=None, sitemap_urls=[],
                          raw_text=BOM + text)
        assert data.raw_text == text, (
            "an interior U+FEFF was removed; it is a real character in a real "
            "rule, not a byte-order mark"
        )

    def test_only_one_bom_is_taken_at_the_front(self):
        from api.crawler.robots import RobotsData

        data = RobotsData(parser=None, crawl_delay=None, sitemap_urls=[],
                          raw_text=BOM + BOM + "User-agent: *\n")
        assert data.raw_text == BOM + "User-agent: *\n", (
            "lstrip() with a one-character set removes a run, not one "
            "character; a second U+FEFF is content"
        )

    def test_a_missing_robots_txt_is_still_none(self):
        """The strip must not turn "no robots.txt" into "an empty one"."""
        from api.crawler.robots import RobotsData

        data = RobotsData(parser=None, crawl_delay=None, sitemap_urls=[],
                          raw_text=None)
        assert data.raw_text is None, (
            "raw_text is None exactly when robots.txt was unreachable, and "
            "several checks branch on that -- it must not become \"\""
        )

    @pytest.mark.asyncio
    async def test_a_fetched_bom_d_robots_txt_arrives_clean(self):
        """End to end through the real fetch, not just the constructor."""
        from api.crawler.robots import fetch_robots

        url = "https://example.com/robots.txt"
        with respx.mock(assert_all_called=False) as mock:
            mock.get(url).mock(
                return_value=httpx.Response(
                    200, text=BOM + "User-agent: *\nDisallow: /wp-admin/\n"
                )
            )
            async with httpx.AsyncClient() as client:
                data = await fetch_robots("https://example.com/", client)

        assert data.raw_text is not None
        assert not data.raw_text.startswith(BOM), (
            f"fetch_robots stored the response body unstripped: "
            f"{data.raw_text[:20]!r}"
        )
        assert not data.is_allowed("https://example.com/wp-admin/"), (
            "the fetched BOM'd file did not block what it disallows"
        )

    # Every module under api/ that reads `RobotsData.raw_text` through ordinary
    # attribute access. The point of recording this is that the fourth consumer
    # was missed twice by reading the code, so a fifth written the ordinary way
    # cannot appear without a test saying so.
    #
    # The walk is deliberately not the thing that makes a reader safe, and it
    # could not be: it matches `ast.Attribute`, so a reader going through
    # `getattr(data, "raw_text")` or `data.__dict__["raw_text"]` is invisible
    # to it -- pinned by test_the_walk_cannot_see_indirect_reads below. Those
    # readers still get a BOM-free string, because `RobotsData.__init__` holds
    # the invariant. This list is a notification that a new reader exists, not
    # the guarantee that it is correct. The tenth QA gate found this comment
    # still claiming otherwise after the same claim had been corrected in two
    # other files.
    _KNOWN_CONSUMERS = {
        "api/crawler/engine.py",
        "api/crawler/robots.py",
        "api/routers/crawl.py",
        "api/routers/utility.py",
        "api/services/ai_readiness.py",
    }

    def test_the_walk_cannot_see_indirect_reads(self):
        """The walk's blind spot, as a fact rather than a caveat.

        Four files described this walk as catching any new reader. It catches
        attribute reads. A module reaching the field another way is invisible,
        and the reason that is acceptable -- the constructor holds the
        invariant -- is only an argument if the limit itself is written down
        and checked.

        This calls `_reads_raw_text`, the same predicate
        `_modules_reading_raw_text` uses. The first version of this test
        re-implemented it inline, so widening the production walk left the
        test green: it pinned its own copy. The gate that caught that is the
        eleventh; the pattern was already in LEARNINGS.md before it was
        written.
        """
        assert _reads_raw_text("value = data.raw_text\n"), (
            "the predicate no longer sees an ordinary attribute read, so the "
            "consumer list has stopped working altogether"
        )
        for indirect in (
            'value = getattr(data, "raw_text")\n',
            'value = data.__dict__["raw_text"]\n',
            'value = vars(data)["raw_text"]\n',
            'import operator\nvalue = operator.attrgetter("raw_text")(data)\n',
        ):
            assert not _reads_raw_text(indirect), (
                f"the predicate now sees {indirect.strip()!r}. That is an "
                f"improvement, but four documents describe the walk as "
                f"attribute-only and this test pins that description -- "
                f"update them in the same change."
            )

    @staticmethod
    def _modules_reading_raw_text() -> set[str]:
        root = Path(__file__).resolve().parents[1]
        return {
            path.relative_to(root).as_posix()
            for path in sorted((root / "api").rglob("*.py"))
            if _reads_raw_text(path.read_text(encoding="utf-8"))
        }

    def test_the_consumer_list_is_complete(self):
        found = self._modules_reading_raw_text()
        assert found == self._KNOWN_CONSUMERS, (
            f"the set of modules reading RobotsData.raw_text changed.\n"
            f"  appeared: {sorted(found - self._KNOWN_CONSUMERS)}\n"
            f"  gone:     {sorted(self._KNOWN_CONSUMERS - found)}\n"
            f"A new consumer inherits the BOM invariant from "
            f"RobotsData.__init__ and needs no strip of its own -- confirm "
            f"that, then add it to _KNOWN_CONSUMERS."
        )

    def test_the_consumer_walk_is_not_vacuous(self):
        """An empty or tiny result would satisfy the test above by accident."""
        found = self._modules_reading_raw_text()
        assert len(found) >= 5, (
            f"the AST walk found only {len(found)} modules reading raw_text; "
            f"it has stopped seeing attribute reads"
        )

    def test_no_consumer_re_implements_the_strip(self):
        """One rule, one place (P13).

        A strip in a consumer could not fire, and leaving one would say the
        opposite -- that stripping is each reader's job. That belief is what
        let the fourth consumer survive two rounds of "that is the last site".
        `robots.py` is excluded because it owns the rule.
        """
        root = Path(__file__).resolve().parents[1]
        offenders = []
        for rel in sorted(self._KNOWN_CONSUMERS - {"api/crawler/robots.py"}):
            for n, line in enumerate((root / rel).read_text(
                    encoding="utf-8").splitlines(), 1):
                if "raw_text" in line and "ufeff" in line:
                    offenders.append(f"{rel}:{n}")
        assert not offenders, (
            f"a consumer strips the BOM itself: {offenders}. The invariant is "
            f"held by RobotsData.__init__; if that stopped being true, fix it "
            f"there."
        )


class TestTheAiReadinessChecksSeeThroughABom:
    """The fourth consumer, asserted on what the dashboard reports.

    `check_ai_bot_access` reads `raw_text` through two of its own line walkers
    (`_extract_all_agents` and `_extract_disallowed_paths`), both of which test
    `line.lower().startswith("user-agent:")`. A BOM on the first line defeats
    both, so the first group in the file is lost.

    Each case asserts the clean file produces the specific code it should
    (otherwise "the BOM'd set equals the clean set" is satisfied by two sets
    that are equally wrong) and then that the BOM'd file produces the same set.
    """

    BASE = "https://example.com"

    @staticmethod
    def _codes(text: str) -> set[str]:
        from api.crawler.robots import RobotsData
        from api.services.ai_readiness import check_ai_bot_access

        parser, delay, sitemaps = _parse_robots(
            "https://example.com/robots.txt", text
        )
        data = RobotsData(parser=parser, crawl_delay=delay,
                          sitemap_urls=sitemaps, raw_text=text)
        return {i.code for i in check_ai_bot_access(
            data, TestTheAiReadinessChecksSeeThroughABom.BASE)}

    @pytest.mark.parametrize(
        "robots,expected",
        [
            ("User-agent: *\nDisallow: /\n", "AI_BOT_BLANKET_DISALLOW"),
            ("User-agent: GPTBot\nDisallow: /\n",
             "AI_BOT_TRAINING_DISALLOWED"),
        ],
        ids=["blanket-disallow", "gptbot-training-block"],
    )
    def test_a_bom_does_not_change_what_the_dashboard_reports(
        self, robots, expected
    ):
        clean = self._codes(robots)
        assert expected in clean, (
            f"the clean fixture does not produce {expected}, so comparing it "
            f"with the BOM'd one proves nothing. Got {sorted(clean)}"
        )
        bommed = self._codes(BOM + robots)
        assert bommed == clean, (
            f"a BOM changed the reported AI-bot state.\n"
            f"  clean:  {sorted(clean)}\n"
            f"  BOM'd:  {sorted(bommed)}"
        )

    def test_the_directives_are_seen_at_all(self):
        """The narrow fact underneath both cases above.

        Before the fix this returned an empty set for the BOM'd file, which is
        why AI_BOT_NO_AI_DIRECTIVES appeared: the agent was never extracted.
        """
        from api.crawler.robots import RobotsData
        from api.services.ai_readiness import _extract_all_agents

        text = BOM + "User-agent: GPTBot\nDisallow: /\n"
        data = RobotsData(parser=None, crawl_delay=None, sitemap_urls=[],
                          raw_text=text)
        assert _extract_all_agents(data) == {"gptbot"}, (
            "the first User-agent line was not recognised behind a BOM"
        )


class TestTheThreeParsersDisagreeAboutBlankLines:
    """A pinned inconsistency, not a passing grade.

    `functional-specification` 4.46 defended ending a group on a blank line as
    "the conservative reading" of the 1994 convention. 4.47's measurement
    showed it is also inconsistent with the `RobotFileParser` built two lines
    away in the same function, and with the third robots.txt parser in
    `api/services/ai_readiness.py`. One file's `Disallow` is honoured across a
    blank line while its `Crawl-delay` is discarded because of one.

    This test exists so both documents' claim is checked rather than asserted,
    and so that aligning the parsers -- which is a behaviour decision carried
    in `TODO.md`, not a bug fix -- turns a test red and gets made on purpose.
    """

    FIXTURE = (
        "User-agent: GPTBot\n"
        "Disallow: /a\n"
        "\n"
        "Disallow: /b\n"
        "Crawl-delay: 7\n"
    )

    def test_robotfileparser_honours_the_rule_after_the_blank_line(self):
        parser, _, _ = _parse(self.FIXTURE)
        assert not parser.can_fetch("GPTBot", "https://example.com/b"), (
            "RobotFileParser no longer continues the group across a blank "
            "line; 4.46 and 4.47 describe the old behaviour"
        )

    def test_the_manual_pass_discards_the_delay_after_the_blank_line(self):
        _, delay, _ = _parse(self.FIXTURE)
        assert delay is None, (
            f"the manual Crawl-delay pass now reads {delay} across a blank "
            f"line. If the parsers were deliberately aligned, update 4.46, "
            f"4.47 and the TODO item -- this test is the reminder."
        )

    def test_the_ai_readiness_walker_also_honours_it(self):
        from api.crawler.robots import RobotsData
        from api.services.ai_readiness import _extract_disallowed_paths

        data = RobotsData(parser=None, crawl_delay=None, sitemap_urls=[],
                          raw_text=self.FIXTURE)
        assert _extract_disallowed_paths(data) == {"gptbot": ["/a", "/b"]}, (
            "the third parser's blank-line handling changed; it is the second "
            "of the two that disagree with the manual pass"
        )

    def test_the_disagreement_is_what_is_being_pinned(self):
        """Stated as one assertion, so the point cannot be read off by halves."""
        from api.crawler.robots import RobotsData
        from api.services.ai_readiness import _extract_disallowed_paths

        parser, delay, _ = _parse(self.FIXTURE)
        data = RobotsData(parser=None, crawl_delay=None, sitemap_urls=[],
                          raw_text=self.FIXTURE)
        rule_survives = not parser.can_fetch("GPTBot", "https://example.com/b")
        walker_agrees = "/b" in _extract_disallowed_paths(data)["gptbot"]
        delay_dropped = delay is None
        assert rule_survives and walker_agrees and delay_dropped, (
            f"the three-way divergence 4.47 records has changed: "
            f"rule_survives={rule_survives}, walker_agrees={walker_agrees}, "
            f"delay_dropped={delay_dropped}"
        )
