"""Every measured figure has one home, and a copy of one carries its key.

Spec: docs/functional-specification.md §4.54
Data: docs/measurements/*.yml

A figure that was *measured* -- a timing, a mutation's red count, the size of a
dependency set -- used to be written out in prose in every document that
described the change it belonged to. The size of that duplication for item
§4.53 is measured in `docs/measurements/4.54-measured-figures-one-home.yml` and
stated in §4.54; it is not restated here, and neither is any figure this file
governs. That batch was rejected over those copies again and again: one copy
carried a runtime figure from an earlier draft's budget into a claim about the
production one, and several copies carried a test count that belonged to a
superseded draft.

No figure and no stale spelling is quoted anywhere in this file, and both
halves of that are now enforced. A *superseded* spelling written into this
docstring reddens the suite, because the file is tracked and the repo-wide scan
below reads every tracked `.md`, `.py`, `.yml` and `.yaml` outside the declared
exemptions -- a mutation run found exactly that, the control going red until a
stale timing came out of the text. A figure's *current* spelling written here
reddens it too, because both declarations now name this file as a copy region,
so an unmarked copy of a declared figure in it fails
`test_a_copy_outside_the_canonical_section_carries_its_key`. That second half
went unenforced while two figures sat here unmarked; documenting the gap was
the first answer and declaring the region was the right one. Where a stale value does have to be written down -- the
declaration's `superseded:` list, a QA gate report -- the path is exempt and
says why.

Why the check is built this way:

* **The marker carries the identity, not the spelling.** The first design
  hunted figure-shaped strings in prose and compared the numbers it captured.
  That is the shape of `_CLAIM` in `test_spec_test_counts_are_real.py`, whose
  docstring records what it cost: *"A parity check that reads one of two
  spellings reports a clean class it never looked at."* Here a copy declares
  which figure it is (``M:<key>``), and
  `test_a_marker_sits_beside_the_value_it_names` requires the declared spelling
  to be what that marker follows. So a rephrasing cannot hide a copy -- it
  reddens there. Removing the marker instead is what the presence check below
  catches.

* **The regions are bounded, and that is not a loophole.** The documents that
  describe an item in this repo are a known, small set: the spec section, the
  test file, the fix-log entry, the V4 explainer row. Scanning a 6,000-line
  specification for a bare timing would report the figure belonging to some
  other item's timeout. So the marker checks run inside declared regions, and
  the one check that *does* run repo-wide is the superseded-value scan, whose
  strings have to mean only one thing -- a property no test establishes, see
  `test_a_declared_spelling_is_long_enough_to_be_worth_scanning_for`.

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
import unicodedata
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

def _is_dash(ch: str) -> bool:
    """Any dash, not a list of the ones that came to mind.

    This took more than one attempt. The first version read the ASCII hyphen
    alone, and a gate walked an en dash through it; the next listed three
    characters, and the gate after that walked U+2011 NON-BREAKING HYPHEN, U+2012
    FIGURE DASH and several more through that. The answer is a category, not a
    longer list: `Pd` is Unicode's dash punctuation, and U+2212 MINUS SIGN is
    named beside it because it is `Sm` and is the one a document is likeliest to
    paste in. The superscript, subscript and modifier minus signs (U+207B,
    U+208B, U+02D7) and the hyphen bullet (U+2043) are outside both and are not
    read as dashes; a gate confirmed they pass, and nothing in this repo writes
    a compound number with one.
    """
    return unicodedata.category(ch) == "Pd" or ch == "\u2212"


def _bounded_left(prefix: str, spelling: str) -> bool:
    """True when `spelling` starts a word rather than ending a longer one.

    Without this, a declared `5 s` matches inside `15 s` and a declared `three`
    inside `twenty-three`, so a copy stating a multiple of the declared figure
    passes as correct.

    A decimal point or a thousands comma between two digits is inside a number,
    so a declared figure written after one is part of a longer number and not
    that figure: writing these cases found a declared `2 fs` matching inside
    `0.2 fs`, a tenth of it, the same defect as the dash forms one place
    further left. The spelling has to be point-free for that shape to arise --
    `0.42 fs` does not end with `4.2 fs`, so the comparison never reached the
    boundary -- which is why the hole survived twelve rounds of looking at the
    dash.

    A dash joins a word-initial spelling to what precedes it -- making the
    spelling a suffix, not a match -- when it is written closed, as a compound
    is: dashes directly against the spelling, and an alphanumeric directly
    against the dashes. Any number of them, of any kind `_is_dash` reads, so
    `twenty-three`, `twenty–three`, `twenty--three` and `3-three` are all
    suffixes.

    Spacing is what separates that from a clause dash, and it has to be,
    because a stricter rule fires on correct prose: the version that accepted
    any dash with a letter somewhere before it reddened a live copy in
    `tests/test_image_head_pass_keeps_its_partials.py`, whose sentence ends a
    clause with `--` and then states a declared figure; the dash joins nothing
    there, and quoting that sentence here would itself need a marker.
    The trade is deliberate, and what it leaves is this. "Closed" means an
    alphanumeric directly against the dashes, so a dash whose left neighbour is
    punctuation or a combining mark (`twenty(—three`) is not read as joining,
    and neither is a spaced compound (`twenty - three`); nobody writes a number
    either way, and the gate that tried them had to construct them. In the other
    direction a closed clause dash (`reddens—three`) reads as a compound and
    reddens: that is the false red, it fails loudly, and a space clears it.

    A declared spelling that is itself an interval is matched whole, so the rule
    needs no exception for digits: the dash inside `1.1-4.2 fs` falls within the
    spelling, not before it. An earlier version did exempt digit-initial
    spellings, and a gate showed what that bought -- a copy stating a range
    passed as the declared point value at the top of it. (Invented figures, as
    everywhere in this file: it is a declared copy region.)

    (The examples are invented for the same reason as the ones above: a real
    spelling written here would need a marker, this file being a declared copy
    region.)
    """
    if not prefix:
        return True
    if prefix[-1].isalnum():
        return False
    if spelling[:1].isdigit() and prefix[-1] in ".,":
        stem = prefix[:-1]
        if stem and stem[-1].isdigit():
            return False
    if _is_dash(prefix[-1]):
        stem = prefix
        while stem and _is_dash(stem[-1]):
            stem = stem[:-1]
        if stem and stem[-1].isalnum():
            return False
    return True


# The non-dash half of what may stand between a value and the marker that keys
# it: whitespace, and the comment and markup syntax the three file types wrap a
# marker in -- `<!--` in Markdown, `#` and this repo's `#:` block in Python, the
# brackets and backticks either uses, and the line wrap that can put a marker on
# the line after its value. Dashes are the other half and come from `_is_dash`.
# `_strip_separators` is the whole of it and the only place it is defined; a
# marker following a digit, a letter or sentence punctuation follows a different
# value than the one it names.
_SEPARATORS = " \t\n`*_|()[]{}<>!#:"


def _strip_separators(text: str) -> str:
    """Drop the whitespace and markup between a value and its marker.

    Dashes come from `_is_dash` rather than from `_SEPARATORS`, so the two
    places this file reasons about a dash read the same set. The earlier
    version listed three dash characters here while `_is_dash` read a Unicode
    category, which is two definitions of one thing -- the shape of defect
    this whole item is about.
    """
    while text and (text[-1] in _SEPARATORS or _is_dash(text[-1])):
        text = text[:-1]
    return text

#: Which declarations must exist, and the exact size of each. Pinned
#: because coverage that can be deleted silently is not coverage: a QA gate
#: deleted one of the two declaration files, and separately removed a copy
#: region from the other, and the suite stayed green both times -- the only
#: floor was a total across all files, which a second declaration had already
#: lifted above the first's size. Registering an item is a deliberate edit
#: here, and retiring one has to be deliberate too. The counts are exact, not
#: floors: a floor drifts upward, and a gate showed what that costs -- adding
#: two figures and then deleting a third left the suite green while §4.54 still
#: published a red count measured before the deletion.
_REGISTERED = {
    "4.53-image-head-budget.yml": {"figures": 11, "copies": 6},
    "4.54-measured-figures-one-home.yml": {"figures": 5, "copies": 2},
}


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


def _squash(text: str) -> str:
    """Whitespace collapsed to single spaces.

    Every scan in this file runs over squashed text. Markdown and Python both
    wrap prose at roughly 80 characters, so a phrase in a document is as likely
    to be broken by a newline as not, and a literal substring match over raw
    text misses it. A QA gate demonstrated the hole: inserting a superseded
    value into a governed file with a newline in the middle of it left the
    suite green. Markers survive the collapse, so windows and offsets are
    computed in squashed text throughout.
    """
    return re.sub(r"\s+", " ", text)


def _region(spec: dict, label: str) -> str:
    """The region's text, squashed, with both anchors required to resolve.

    The anchors are matched in the raw text, which is where they were written;
    only the returned region is squashed.
    """
    text = (ROOT / spec["path"]).read_text(encoding="utf-8")
    if "start" not in spec:
        return _squash(text)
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
    return _squash(text[i:j])


def _occurrences(text: str, spelling: str) -> list[int]:
    """Offsets of a spelling in already-squashed text, case folded.

    A copy at the start of a sentence is still a copy. A QA gate showed the
    same hole as the line wrap: capitalising the first word of a stale phrase
    walked past a scan looking for the lower-case form. Folding case narrows
    what a spelling may be -- one of the §4.54 declaration's stale phrases had
    to be lengthened, because folded it matched an unrelated P5.2 line in
    `TODO.md`. That is the cost of folding, and the declaration records it
    where the phrase is; the rule it is paid against is
    `test_a_declared_spelling_is_long_enough_to_be_worth_scanning_for`.
    """
    pattern = re.escape(_squash(spelling))
    if spelling[:1].isalnum():
        pattern = r"\b" + pattern
    if spelling[-1:].isalnum():
        pattern = pattern + r"\b"
    return [m.start() for m in re.finditer(pattern, text, re.IGNORECASE)]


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
    expected = sum(v["figures"] for v in _REGISTERED.values())
    assert len(figures) == expected, (
        f"parsed {len(figures)} declared figures against a registered "
        f"{expected}. A drop means a declaration stopped parsing rather than a "
        f"figure having been retired; either way it is an edit to _REGISTERED."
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


def test_a_declared_spelling_is_long_enough_to_be_worth_scanning_for():
    """A length floor, which is NOT a breadth test, and the name says so after
    a gate pointed out that the old one promised more than it delivers.

    A one-character spelling would make the repo-wide scans nonsense, so the
    floor is worth having. What it cannot do is tell a specific phrase from a
    common one: a six-character spelling passes here and may still match
    unrelated prose in dozens of files. Breadth is caught the other way round
    -- by the scan going red on a file nobody meant, loudly, the first time the
    spelling is declared. Two spellings in `4.54-...yml` were dropped or
    lengthened exactly that way, and the comment beside them records it.
    """
    for name, key, body in _figures():
        spelling = str(body["spelling"])
        assert len(spelling) >= 2, f"{name}: {key}'s spelling is too short"
        for sup in body.get("superseded") or []:
            assert len(sup) >= 6, (
                f"{name}: {key}'s superseded spelling {sup!r} is short enough to "
                f"match something unrelated in a repo-wide scan"
            )


def test_every_declaration_is_registered_at_its_size():
    """A declaration file, or a copy region inside one, must not be removable
    without a test going red. Deleting either is how a reader of a green run
    gets told that figures are governed when they are not."""
    found = {path.name: data for path, data in _declarations()}
    assert set(found) == set(_REGISTERED), (
        f"the declarations on disk are {sorted(found)} but _REGISTERED holds "
        f"{sorted(_REGISTERED)}. Add a new declaration to _REGISTERED with its "
        f"size, or -- if one was deliberately retired -- remove it there in "
        f"the same change."
    )
    for name, sizes in _REGISTERED.items():
        data = found[name]
        figures = len(data.get("figures") or {})
        copies = len(data.get("copies") or [])
        assert sizes["figures"] >= 1, (
            f"{name} is registered at zero figures, which every check over it "
            f"would then satisfy vacuously. A declaration with no figures "
            f"should be deleted, not registered."
        )
        assert figures == sizes["figures"], (
            f"{name} declares {figures} figures, registered at "
            f"{sizes['figures']}. Adding or retiring a figure is a deliberate "
            f"edit to _REGISTERED, in the same change."
        )
        assert copies == sizes["copies"], (
            f"{name} declares {copies} copy regions, registered at "
            f"{sizes['copies']}. A region removed here is a document whose "
            f"copies stop being checked, with nothing to show it."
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
    """Two figures may share a spelling -- §4.53 has two mutation red counts
    that are spelled identically -- so an occurrence is satisfied by a marker
    for ANY figure spelled that way, not by all of them. Which one it is, is
    the marker's job to say; that it is one of them is what this asserts."""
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
                        quote = text[max(0, at - 40): at + 40]
                        problems.append(
                            f"{copy['path']}: {spelling!r} with none of "
                            f"{', '.join('M:' + k for k in keys)} within "
                            f"{_WINDOW} characters -- ...{quote}..."
                        )
    assert not problems, (
        "a measured figure is restated outside its canonical section without "
        "its key, so nothing ties the copy to the measurement:\n  "
        + "\n  ".join(problems)
        + "\nEither carry the key next to it, or point at the canonical "
          "section instead of restating the number."
    )


class _DuplicateKey(Exception):
    """A key appearing twice in one mapping, which `yaml.safe_load` hides."""


class _RejectDuplicateKeys(yaml.SafeLoader):
    """`yaml.safe_load` resolves a repeated key to the last one silently."""


def _construct_mapping_rejecting_duplicates(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise _DuplicateKey(f"{key!r} declared twice")
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep=deep)


_RejectDuplicateKeys.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_mapping_rejecting_duplicates,
)


def test_no_key_is_declared_twice():
    """`M:<key>` is the whole identity, and the checks that resolve a key build
    one map across every declaration. A key declared in two files would
    therefore take whichever value loaded last, and both copies of it would
    pass against that one -- a gate raised this while finding nothing else
    wrong with the resolution. Keys are namespaced by item (`image-head/...`,
    `one-home/...`) so a collision is unlikely; unlikely is not checked.
    """
    seen: dict[str, str] = {}
    clashes = []
    for where, key, _ in _figures():
        if key in seen:
            clashes.append(f"{key}: in {seen[key]} and {where}")
        seen[key] = str(where)

    # Across files is the easy half. Inside one file, `yaml.safe_load` keeps the
    # last of two identical keys and reports nothing, so the loop above cannot
    # see a same-file duplicate at all -- and copy-paste inside one declaration
    # is the likelier mistake. A gate pointed that out after the first version
    # of this test shipped. Re-read each file with a loader that refuses.
    for path in sorted(DECL_DIR.glob("*.yml")):
        try:
            yaml.load(path.read_text(), Loader=_RejectDuplicateKeys)
        except _DuplicateKey as exc:
            clashes.append(f"{exc} in {path.name}")

    assert not clashes, (
        "a figure key is declared twice, so a marker naming it resolves to "
        "whichever of the two loaded last:\n  " + "\n  ".join(clashes)
    )


def test_a_marker_sits_beside_the_value_it_names():
    """The other direction, and the one that makes a marker mean anything.

    The check above starts from a declared spelling and asks for a marker. On
    its own that catches an *unmarked* copy and nothing else, because a copy
    whose number has drifted no longer matches the spelling and so is never
    looked at. A QA gate measured the hole three ways on the shipped
    version: the production image-HEAD budget beside its marker in the spec
    given a different number, the same done to its `docs/thresholds.md` row,
    and the same value rewritten in words -- all three green. §4.54 claimed the
    check "guards agreement between copies"; it did not, and this is the check
    that does. The figures are deliberately not quoted here: this file is now a
    declared copy region of both declarations, so the rule applies to it.

    So this one starts from the marker and reads backwards: the text
    immediately before a marker, once trailing whitespace and inline markup are
    stripped, must end with its figure's declared spelling. A changed value, a
    rephrased value and a deleted value all remove that spelling from that
    position and redden here.

    Adjacency rather than a window, because a window is proximity and what is
    wanted is attribution. The first version of this check allowed `_WINDOW`
    characters, and a gate showed what that buys: a wrong value beside the
    marker with a correct one in the same paragraph passed, and so did a marker
    moved to the far end of the paragraph. What separates a marker from its
    value is whatever `_strip_separators` removes, and that function is where
    the set is defined rather than described.

    The match needs a left boundary as well as a right one. A declared `5 s` is
    a suffix of `15 s`, and a declared `three` is a suffix of `twenty-three`,
    so without one a copy stating a figure ten times its declared size reads as
    correct. A gate found both forms in this check's first version. The
    character before the spelling must not be alphanumeric, and must not be a
    dash written closed against an alphanumeric, since that is how both a
    compound number word and a range around a point value are written. `_bounded_left` owns that rule and states what it
    does and does not read as closed. (The examples here are
    invented: this file is a declared copy region, so quoting a real figure to
    illustrate the bug reddens the suite -- which is how the first draft of this
    paragraph was caught.)
    """
    spellings = {key: str(body["spelling"]) for _, key, body in _figures()}
    problems = []
    for path, data in _declarations():
        for copy in data.get("copies") or []:
            label = f"{copy['path']}"
            text = _region(copy, f"{path.name} copy {label}")
            for m in _MARKER.finditer(text):
                key = m.group("key")
                if key not in spellings:
                    continue  # test_every_marker_names_a_declared_figure owns this
                spelling = _squash(spellings[key]).casefold()
                before = _strip_separators(text[: m.start()]).casefold()
                if not before.endswith(spelling) or not _bounded_left(
                    before[: len(before) - len(spelling)], spelling
                ):
                    quote = _squash(text[max(0, m.start() - 70): m.start()])
                    problems.append(
                        f"{label}: M:{key} does not follow {spellings[key]!r} "
                        f"-- ...{quote}<marker>"
                    )
    assert not problems, (
        "a marker names a figure whose declared value is not the value it "
        "follows, so the copy and the declaration disagree, or the copy has "
        "been rephrased, or the marker has drifted away from what it keys:\n  "
        + "\n  ".join(problems)
        + "\nEither correct the copy, or re-measure and update the declaration "
          "(and register the old spelling as superseded)."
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
    wanted = [(sup, _squash(sup).casefold()) for sup in superseded]
    for path in _governed_files(data.get("exempt") or []):
        text = _squash(path.read_text(encoding="utf-8", errors="replace")).casefold()
        for sup, needle in wanted:
            if needle in text:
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


_SEPARATOR_PIN = " \t\n`*_|()[]{}<>!#:"
_PD_DASHES = [chr(c) for c in range(0x110000) if unicodedata.category(chr(c)) == "Pd"]
_DASH_FORMS = _PD_DASHES + ["−", "--"]


def test_the_separator_set_is_pinned():
    """Dropping a character from `_SEPARATORS` has to redden something.

    A gate dropped the tab, the backtick, the asterisk and the underscore one
    at a time and got a green suite each time: the cases were a hand-written
    list of gap forms that happened to omit those four. This pin is a fixed
    copy of the set, and the cases below are generated from the pin, so a
    character removed from the set fails here and in its own case.
    """
    assert _SEPARATORS == _SEPARATOR_PIN


def test_every_dash_the_rule_accepts_is_covered_by_the_cases():
    """The dash cases come from Unicode, not from `_is_dash`.

    `_is_dash` reads a category, and the first list that tried to enumerate
    that category was walked through by a gate on the figure dash. A gate then
    found the same shape in the test: six forms pinned, far more accepted, and
    narrowing the function to the six was green. Generating the cases from
    `unicodedata` keeps the case source independent of the function under test
    -- narrow the function and every form it drops fails.
    """
    assert all(_is_dash(d) for d in _PD_DASHES)
    assert _is_dash("\u2212")
    for not_a_dash in ["\u207b", "\u208b", "\u02d7", "\u2043"]:
        assert not _is_dash(not_a_dash), not_a_dash


@pytest.mark.parametrize(
    "gap",
    [""]
    + [c for c in _SEPARATOR_PIN]
    + ["<!-- ", " [", " #: [", "\n#: ["]
    + [f" {d} " for d in _DASH_FORMS]
    + _DASH_FORMS,
)
def test_nothing_between_a_value_and_its_marker_is_read_as_part_of_the_value(gap):
    """`_strip_separators` is pinned, dashes included.

    The dash cases are the point. Separator stripping reads dashes from
    `_is_dash` rather than from a list of its own, because the earlier version
    listed three dash characters while `_is_dash` read a Unicode category --
    one concept with two definitions, which is the defect this whole item
    exists to stop. That widening changed no live result, so when a gate
    reverted it nothing in the suite reddened: the two definitions could drift
    apart again silently. The cases that replaced it were a hand-written list
    of gap forms, and a hand-written list of forms is not a rule: it omitted
    four characters the function strips, and a gate removed each of those
    green. The non-dash cases now come from a pinned copy of the set and the
    dash cases from Unicode's dash-punctuation category, so narrowing either
    source reddens.

    The value is invented, as every figure in this file is, because the file is
    a declared copy region of both declarations.
    """
    assert _strip_separators("4.2 fs" + gap) == "4.2 fs"


def test_stripping_stops_at_the_first_character_outside_the_set():
    """The other direction, and it is not "the first alphanumeric".

    A trailing full stop is not a separator, so it is not removed -- which is
    deliberate: a marker that follows a sentence-ending period follows prose,
    not a value. And a dash inside a declared interval falls within the
    spelling, so stripping must not eat into it.
    """
    assert _strip_separators("4.2—9.9 fs") == "4.2—9.9 fs"
    assert _strip_separators("4.2—9.9 fs <!-- ") == "4.2—9.9 fs"
    assert _strip_separators("4.2 fs.") == "4.2 fs."


# `_bounded_left` decides whether a marker's value is the declared figure or the
# tail of a longer one. Until a gate replaced its body with `return True` and
# watched the whole suite stay green, nothing here exercised it: its only caller
# reads live copies, and every live copy satisfies the rule. The mutation probes
# that found its holes all ran through edited copies in the tree, which is not a
# test. These cases are the rule itself, one per branch.
#
# Figures are invented throughout, as everywhere in this file, because the file
# is a declared copy region of both declarations.


@pytest.mark.parametrize(
    "prefix,spelling",
    [
        (prefix, spelling)
        for prefix in ["1", "11", "x", "twenty", "fs"]
        for spelling in ["4.2 fs", "three"]
    ]
    + [("0.", "4.2 fs"), ("1,", "4.2 fs"), ("10.", "4.2 fs")],
)
def test_a_value_that_ends_a_longer_token_is_not_the_declared_one(prefix, spelling):
    assert _bounded_left(prefix, spelling) is False


@pytest.mark.parametrize("prefix", ["0.", "1,", "10."])
def test_a_digit_and_a_point_bound_a_number_and_not_a_word(prefix):
    """The asymmetry is deliberate, so it is written down.

    `0.` before a figure beginning with a digit is inside a number, and the
    figure is a fragment of a longer one. The restriction to digit-initial
    spellings is narrower than it first looks, and a gate said so: a numbered
    list item reaches this function with its space still in the prefix, which
    the default branch already handles, so the only case the restriction
    changes is a word glued straight onto a digit and a point -- which no
    document writes. The rule is kept digit-only because widening it would buy nothing
    and could only cost a false red.
    """
    assert _bounded_left(prefix, "4.2 fs") is False
    assert _bounded_left(prefix + " ", "three") is True
    assert _bounded_left(prefix, "three") is True


@pytest.mark.parametrize("dash", _DASH_FORMS)
def test_a_closed_dash_makes_the_value_the_tail_of_a_range_or_a_compound(dash):
    """This is the rule a gate found unpinned, and the hole it left open.

    Before it, a copy stating a range passed as the declared figure at the top
    of the range: a measurement of something else, keyed to this figure, green.
    The word case is the compound-number form -- a declared number word is the
    suffix of every larger number word written with a dash.
    """
    assert _bounded_left("2.5" + dash, "4.2 fs") is False
    assert _bounded_left("twenty" + dash, "three") is False
    assert _bounded_left("2.5" + dash * 2, "4.2 fs") is False


@pytest.mark.parametrize(
    "prefix", ["", " ", "  ", "\n", "(", "`", "about ", "budget of ", "|"]
)
def test_a_value_that_starts_a_token_is_the_declared_one(prefix):
    assert _bounded_left(prefix, "4.2 fs") is True
    assert _bounded_left(prefix, "three") is True


@pytest.mark.parametrize("dash", _DASH_FORMS)
def test_a_spaced_dash_is_a_clause_dash_and_leaves_the_value_alone(dash):
    """Spacing is the signal, and this is the half that must stay green.

    The stricter rule -- any dash with an alphanumeric somewhere before it --
    reddened a correct live copy in
    `tests/test_image_head_pass_keeps_its_partials.py`, whose sentence ends a
    clause with a dash and then states a declared figure.
    """
    assert _bounded_left("in isolation " + dash + " ", "three") is True
    assert _bounded_left("in isolation " + dash + " ", "4.2 fs") is True


def test_the_documented_false_red_is_pinned_as_well():
    """A closed clause dash reads as a compound and reddens. That is the cost.

    It is written down where the rule is implemented, and pinned here, because
    a cost nobody can see is indistinguishable from a bug -- and because
    silently losing it would mean the rule had been loosened without anyone
    choosing to.
    """
    em_dash = chr(0x2014)
    assert _bounded_left("reddens" + em_dash, "three") is False
    assert _bounded_left("reddens" + em_dash, "4.2 fs") is False
