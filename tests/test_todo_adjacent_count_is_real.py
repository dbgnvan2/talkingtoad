"""The Adjacent section's item count must match the items it counts.

`TODO.md` carries a running list of problems found while fixing something else
and deliberately not swept into that fix (global CLAUDE.md: "Old code is not
someone else's problem" — flag, do not silently fix or silently leave). The
section header states how many there are.

That number was wrong twice in one cycle: it said 16 while the section held 19,
and a careless re-count then wrote 39. It is a status claim about an artifact,
which is exactly the class `LEARNINGS.md` P6 exists for — verify the claim
against the thing it describes, now, rather than trusting that whoever added an
item also updated the header. A header nobody checks is a header that drifts,
and the cost of checking it is this file.

The third QA gate then broke the first version of this test: it matched only
`- [ ]`, so an item added as `* [ ]` was invisible and the header could be
right about the items the regex happened to see while wrong about the section.
The count now accepts any Markdown bullet marker, and a bullet in the section
that is *not* a checkbox item is flagged rather than ignored -- so a new item
in any shape is either counted or reported, and the regex cannot quietly
disagree with the file.

Adversarial cases: `test_a_wrong_count_is_caught` proves the check is not
satisfied by the parse succeeding, and `test_an_item_in_another_bullet_style_is_counted`
replays the gate's evasion.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

TODO = Path(__file__).resolve().parent.parent / "TODO.md"
HEADER = re.compile(
    r"^## Adjacent — found while fixing, deliberately not swept in \((\d+)\)$",
    re.M,
)


def _section(text: str) -> tuple[int, str]:
    """Return (stated count, the section body up to the next H2)."""
    hdr = HEADER.search(text)
    assert hdr is not None, (
        "TODO.md no longer has the Adjacent section header in the expected "
        "form. If it was renamed, rename it here too; if it was deleted, "
        "delete this test and say why in the commit."
    )
    start = hdr.end()
    nxt = re.search(r"^## ", text[start:], re.M)
    body = text[start: start + (nxt.start() if nxt else len(text) - start)]
    return int(hdr.group(1)), body


# Any Markdown list marker, so an item written as `* [ ]`, `+ [ ]`, `1. [ ]`
# or `1) [ ]` counts. Up to three leading spaces is still a top-level list item
# in Markdown. The ordered form matters: the first version of this file matched
# `[-*+]` only, so rewriting the section as a numbered list made every item
# invisible and the count test passed against a header of any number at all --
# the one thing it exists to prevent. Found by the third Phase 9 QA gate (R3).
#
# `\d+\)` was added by the fourth gate (F7). CommonMark accepts both `.` and
# `)` as the ordered-list delimiter, so the comment above claimed "any Markdown
# list marker" while matching three of the four. The same blindness as R3, one
# delimiter over -- which is why the parametrized list below now enumerates the
# forms instead of sampling them.
_MARKER = r"(?:[-*+]|\d+[.)])"
_ITEM = re.compile(rf"^\s{{0,3}}{_MARKER} \[[ x]\] (.+)$", re.M)
_BULLET = re.compile(rf"^\s{{0,3}}{_MARKER} (.+)$", re.M)


def _items(body: str) -> list[str]:
    """Top-level checkbox items. Sub-bullets would be detail, not items."""
    return _ITEM.findall(body)


def _non_item_bullets(body: str) -> list[str]:
    """Top-level bullets that are not checkbox items, so cannot be counted."""
    items = set(_items(body))
    return [b for b in _BULLET.findall(body) if b not in items
            and not re.match(r"^\[[ x]\] ", b)]


class TestTheItemWalkSeesEveryListForm:
    """The counter must not be blind to a marker the section could legally use.

    Every test below this one reads the real TODO.md, which uses `- [ ]`
    throughout. That makes the real file unable to tell a working walk from
    one that matches a single marker, so the forms are asserted directly.
    """

    @pytest.mark.parametrize(
        "marker",
        ["-", "*", "+", "1.", "17.", "1)", "17)"],
        ids=["dash", "star", "plus", "one-dot", "seventeen-dot",
             "one-paren", "seventeen-paren"],
    )
    def test_a_checkbox_item_is_counted_whatever_its_marker(self, marker):
        body = f"\n{marker} [ ] **a thing** -- deferred\n"
        assert _items(body) == ["**a thing** -- deferred"], (
            f"an item written with the {marker!r} marker was not counted, so a "
            f"section using it would check its header against zero items"
        )

    def test_an_uncheckboxed_numbered_bullet_is_flagged_not_counted(self):
        """The companion rule: a numbered bullet with no checkbox is still
        prose the count cannot verify, and must surface as such."""
        body = "\n1. a bare numbered line\n"
        assert _items(body) == []
        assert _non_item_bullets(body) == ["a bare numbered line"]


class TestTheAdjacentCountIsChecked:
    def test_the_header_count_matches_the_items(self):
        stated, body = _section(TODO.read_text())
        items = _items(body)
        assert stated == len(items), (
            f"TODO.md's Adjacent header says {stated} items; the section holds "
            f"{len(items)}. Update the header in the same change that adds or "
            f"removes an item."
        )

    def test_the_section_is_not_empty(self):
        """An empty section would satisfy the count check vacuously."""
        _stated, body = _section(TODO.read_text())
        assert len(_items(body)) >= 10, (
            "the Adjacent section has shrunk unexpectedly — if items were "
            "genuinely resolved, they should be struck through or moved, not "
            "dropped, and this floor should be lowered deliberately"
        )

    def test_every_item_says_something(self):
        _stated, body = _section(TODO.read_text())
        thin = [i for i in _items(body) if len(i.strip()) < 30]
        assert not thin, f"Adjacent items with no description: {thin}"

    def test_every_bullet_in_the_section_is_a_countable_item(self):
        """A bullet that is not a checkbox cannot be counted, so flag it.

        The alternative is a section where some entries are counted by the
        header and some are not, which is the drift this file exists to stop.
        """
        _stated, body = _section(TODO.read_text())
        stray = _non_item_bullets(body)
        assert not stray, (
            "top-level bullets in the Adjacent section that are not `- [ ] ` "
            f"items, so the header count cannot include them: {stray}. Make "
            "each one a checkbox item, or move it into the section's prose."
        )

    def test_an_item_in_another_bullet_style_is_counted(self):
        """The gate's evasion: `* [ ]` was invisible to the first version."""
        _stated, body = _section(TODO.read_text())
        before = len(_items(body))
        added = body + "\n* [ ] **A new adjacent** with a description long "\
                       "enough to clear the floor.\n"
        assert len(_items(added)) == before + 1, (
            "an item written with a '*' bullet is not counted, so the header "
            "could be wrong while this file reports it correct"
        )

    def test_a_wrong_count_is_caught(self):
        """The check must fail on a mismatch, not merely parse."""
        text = TODO.read_text()
        stated, _body = _section(text)
        broken = HEADER.sub(
            f"## Adjacent — found while fixing, deliberately not swept in "
            f"({stated + 1})",
            text,
            count=1,
        )
        wrong_stated, wrong_body = _section(broken)
        assert wrong_stated != len(_items(wrong_body)), (
            "mutating the header count did not produce a mismatch, so the "
            "test above cannot be relied on"
        )
