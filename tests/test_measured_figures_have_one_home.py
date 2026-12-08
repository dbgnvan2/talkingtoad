"""Every measured figure has one home, and a copy of one carries its key.

Spec: docs/functional-specification.md §4.54
Data: docs/measurements/*.yml

A figure that was *measured* -- a timing, a mutation's red count, the size of a
dependency set -- used to be written out in prose in every document that
described the change it belonged to. For item §4.53 that was nine figures in 33
copies across five surfaces, and nothing read any of them, so a copy that
disagreed with its siblings was found only by a human reading all five side by
side. Three QA gates in a row rejected that batch on exactly that, and none of
them found a defect in its code: one copy carried a runtime figure from an
earlier draft's budget into a claim about the production one, and four copies
carried a test count that belonged to a superseded draft.

Those stale spellings are deliberately not quoted anywhere in this file. It is
itself governed by the check below, as every tracked `.py` and `.md` outside the
declared exemptions is, so writing one into this docstring would make the check
fail on its own documentation. A mutation run found exactly that: the unmutated
control went red until the quotes came out. Where a stale value does have to be
written down -- the declaration's `superseded:` list, a QA gate report -- the
path is exempt and says why.

Why the check is built this way:

* **The marker carries the identity, not the spelling.** The first design
  hunted figure-shaped strings in prose and compared the numbers it captured.
  That is the shape of `_CLAIM` in `test_spec_test_counts_are_real.py`, whose
  docstring records what it cost: *"A parity check that reads one of two
  spellings reports a clean class it never looked at."* Here a copy declares
  which figure it is (``M:<key>``) and the test checks the value next to it, so
  a rephrasing cannot hide a copy -- it can only remove one, which the presence
  check below catches.

* **The regions are bounded, and that is not a loophole.** The documents that
  describe an item in this repo are a known, small set: the spec section, the
  test file, the fix-log entry, the V4 explainer row. Scanning a 6,000-line
  specification for a bare ``10 s`` would report the figure belonging to some
  other item's timeout. So the marker checks run inside declared regions, and
  the one check that *does* run repo-wide is the superseded-value scan, whose
  strings are specific enough to mean only one thing.

* **Timings are not re-measured.** Wall-clock figures are declared, not
  asserted: re-measuring one means asserting on the clock, which is the flake
  generator §4.53 exists to remove. Where a figure IS a constant in code, the
  declaration says so in ``code:`` and this file compares the two. The
  distinction is the whole reason `TODO.md`'s gap entry said extending the
  older check "needs a decision per claim form".

What this does NOT cover, stated so nobody reads more into a green run: a false
*description*. The gate that found the stale runtime also found "four bounds on
the number" where one of the four was a wiring pin. Nothing here reads prose for
meaning, and a declaration cannot make a sentence true.
"""
from __future__ import annotations

import importlib
import re
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
DECL_DIR = ROOT / "docs" / "measurements"

#: How far from a figure its marker may sit. One paragraph, roughly: far enough
#: that a marker need not interrupt the sentence holding the number, close
#: enough that it cannot be parked at the top of the file and cover everything.
_WINDOW = 300

_MARKER = re.compile(r"M:(?P<key>[a-z0-9][a-z0-9/_-]*)")


def _declarations() -> list[tuple[Path, dict]]:
    out = []
    for path in sorted(DECL_DIR.glob("*.yml")):
        out.append((path, yaml.safe_load(path.read_text(encoding="utf-8"))))
    return out


def _figures() -> list[tuple[str, str, dict]]:
    """(declaration name, figure key, figure body) for every declared figure."""
    return [
        (path.name, key, body)
        for path, data in _declarations()
        for key, body in (data.get("figures") or {}).items()
    ]


def _region(spec: dict, label: str) -> str:
    """The text a region covers, with both anchors required to resolve."""
    text = (ROOT / spec["path"]).read_text(encoding="utf-8")
    if "start" not in spec:
        return text
    i = text.find(spec["start"])
    assert i >= 0, (
        f"{label}: the start anchor is not in {spec['path']}:\n  {spec['start']!r}\n"
        f"An anchor that no longer resolves makes every check over this region "
        f"vacuous, which is why this is an assertion and not a skip."
    )
    j = text.find(spec["end"], i + 1)
    assert j > i, (
        f"{label}: the end anchor is not in {spec['path']} after the start:\n"
        f"  {spec['end']!r}"
    )
    return text[i:j]


def _occurrences(text: str, spelling: str) -> list[int]:
    pattern = re.escape(spelling)
    if spelling[:1].isalnum():
        pattern = r"\b" + pattern
    if spelling[-1:].isalnum():
        pattern = pattern + r"\b"
    return [m.start() for m in re.finditer(pattern, text)]


def _governed_files(exempt: list[str]) -> list[Path]:
    """Tracked text files, minus the paths a declaration exempts."""
    out = subprocess.run(["git", "ls-files"], cwd=ROOT,
                         capture_output=True, text=True, check=True)
    keep = []
    for line in out.stdout.splitlines():
        if not line.endswith((".md", ".py", ".yml", ".yaml")):
            continue
        if any(line.startswith(e) for e in exempt):
            continue
        keep.append(ROOT / line)
    return keep


# ---------------------------------------------------------------------------
# Anti-vacuity first. Every check below is over a declaration, and "no figure
# disagrees" is also true of no figures.
# ---------------------------------------------------------------------------


def test_the_declaration_parses():
    decls = _declarations()
    assert decls, (
        f"no declaration files in {DECL_DIR.relative_to(ROOT)}; every check in "
        f"this file is vacuous without one"
    )
    figures = _figures()
    assert len(figures) >= 10, (
        f"parsed only {len(figures)} declared figures. The floor is the §4.53 "
        f"set this file was written against -- if it drops, a declaration has "
        f"stopped parsing rather than a figure having been retired."
    )
    for name, key, body in figures:
        for field in ("value", "spelling", "how", "measured"):
            assert field in body, f"{name}: {key} has no `{field}`"
        assert str(body["value"]), f"{name}: {key} has an empty value"
        assert str(body["spelling"]).strip(), f"{name}: {key} has an empty spelling"
    for path, data in decls:
        assert data.get("canonical"), f"{path.name}: no canonical region"
        _region(data["canonical"], f"{path.name} canonical")
        for copy in data.get("copies") or []:
            _region(copy, f"{path.name} copy {copy['path']}")


def test_a_declared_spelling_is_specific_enough_to_mean_one_thing():
    """A one-character spelling would make the repo-wide scans nonsense."""
    for name, key, body in _figures():
        spelling = str(body["spelling"])
        assert len(spelling) >= 2, f"{name}: {key}'s spelling is too short"
        for sup in body.get("superseded") or []:
            assert len(sup) >= 6, (
                f"{name}: {key}'s superseded spelling {sup!r} is short enough to "
                f"match something unrelated in a repo-wide scan"
            )


@pytest.mark.parametrize("name,key,body", _figures(),
                         ids=lambda v: v if isinstance(v, str) else "")
def test_a_declared_figure_appears_in_its_canonical_section(name, key, body):
    data = next(d for p, d in _declarations() if p.name == name)
    text = _region(data["canonical"], f"{name} canonical")
    assert _occurrences(text, str(body["spelling"])), (
        f"{key} is declared but its spelling {body['spelling']!r} does not "
        f"appear in its canonical section ({data['canonical']['start']!r}). A "
        f"figure declared and never published is a measurement nobody can "
        f"read; state it there or retire the declaration."
    )


def test_a_copy_outside_the_canonical_section_carries_its_key():
    """Two figures may share a spelling -- §4.53 has two red counts that are
    both "seven" -- so an occurrence is satisfied by a marker for ANY figure
    spelled that way, not by all of them. Which one it is, is the marker's job
    to say; that it is one of them is what this asserts."""
    problems = []
    for path, data in _declarations():
        by_spelling: dict[str, list[str]] = {}
        for key, body in (data.get("figures") or {}).items():
            by_spelling.setdefault(str(body["spelling"]), []).append(key)
        for copy in data.get("copies") or []:
            text = _region(copy, f"{path.name} copy {copy['path']}")
            for spelling, keys in by_spelling.items():
                for at in _occurrences(text, spelling):
                    window = text[max(0, at - _WINDOW): at + _WINDOW]
                    if not any(f"M:{k}" in window for k in keys):
                        line = text.count("\n", 0, at) + 1
                        problems.append(
                            f"{copy['path']} (line {line} of the region): "
                            f"{spelling!r} with none of "
                            f"{', '.join('M:' + k for k in keys)} within "
                            f"{_WINDOW} characters"
                        )
    assert not problems, (
        "a measured figure is restated outside its canonical section without "
        "its key, so nothing ties the copy to the measurement:\n  "
        + "\n  ".join(problems)
        + "\nEither carry the key next to it, or point at the canonical "
          "section instead of restating the number."
    )


def test_every_marker_names_a_declared_figure():
    declared = {key for _, key, _ in _figures()}
    stray = []
    for path, data in _declarations():
        regions = [(data["canonical"]["path"], _region(data["canonical"], "c"))]
        regions += [(c["path"], _region(c, "x")) for c in data.get("copies") or []]
        for where, text in regions:
            for m in _MARKER.finditer(text):
                if m.group("key") not in declared:
                    stray.append(f"{where}: M:{m.group('key')}")
    assert not stray, (
        f"markers naming figures no declaration holds, so nothing checks the "
        f"numbers beside them:\n  " + "\n  ".join(sorted(set(stray)))
    )


@pytest.mark.parametrize(
    "name,key,body",
    [f for f in _figures() if f[2].get("superseded")],
    ids=lambda v: v if isinstance(v, str) else "",
)
def test_no_governed_file_states_a_superseded_value(name, key, body):
    superseded = body["superseded"]
    data = next(d for p, d in _declarations() if p.name == name)
    hits = []
    for path in _governed_files(data.get("exempt") or []):
        text = path.read_text(encoding="utf-8", errors="replace")
        for sup in superseded:
            if sup in text:
                hits.append(f"{path.relative_to(ROOT)}: {sup!r}")
    assert not hits, (
        f"{key} was re-measured to {body['value']} {body.get('unit', '')}, and "
        f"a superseded value is still published:\n  " + "\n  ".join(hits)
        + f"\nThis is the failure three gates on §4.53 found: a figure "
          f"corrected in one document and left standing in another."
    )


@pytest.mark.parametrize(
    "name,key,body",
    [f for f in _figures() if f[2].get("code")],
    ids=lambda v: v if isinstance(v, str) else "",
)
def test_a_declared_code_figure_matches_the_code(name, key, body):
    """Where the figure IS a constant, the declaration is checked against it
    rather than trusted -- the one class here that can be re-measured."""
    module_path, _, attr = str(body["code"]).rpartition(".")
    module = importlib.import_module(module_path)
    actual = getattr(module, attr)
    assert float(actual) == float(body["value"]), (
        f"{key} is declared as {body['value']} but {body['code']} is {actual}. "
        f"A declaration that disagrees with the code it describes is worse "
        f"than no declaration."
    )
