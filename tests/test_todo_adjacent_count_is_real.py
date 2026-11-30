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

Adversarial case: `test_a_wrong_count_is_caught` proves the test is not
satisfied by the parse succeeding.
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


def _items(body: str) -> list[str]:
    """Top-level checkbox items only — sub-bullets are detail, not items."""
    return re.findall(r"^- \[[ x]\] (.+)$", body, re.M)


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
