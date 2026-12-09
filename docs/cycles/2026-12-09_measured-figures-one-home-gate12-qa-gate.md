# QA gate 12 — one home per measured figure (`d7db370`)

Independent verification of the twelfth pass. Scope, per instruction: **the last
commit of `origin/main..HEAD` only** — `d7db37074451c489a73364688ed82d690b099f3e`,
5 files, +564/−68. Earlier commits were read only where a claim in this one
depends on them. The working tree was not mutated; every mutation ran in a copy
built with `git ls-files -z | xargs -0 tar` into
`~/.hermes/cache/scratch/gate12-copy`, `git init`-ed there.

---

## Verdict (paste into Claude Code)

```
VERDICT: REJECTED — d7db370, twelfth pass. The code change is real; it has no test.

B1 BLOCKING (this commit). `_bounded_left` is unexercised by the suite. Its only
   caller is test_a_marker_sits_beside_the_value_it_names, which reads live copies
   that all satisfy it, so no test ever takes its negative branch. Replacing its
   body with `return True`, deleting its closed-dash rule, or restoring the exact
   digit-initial exemption this commit removed each leave the guard file at
   70 passed and the full suite at its baseline (7047 passed / 4 skipped in the
   copy; the 4th skip is the copy's missing commit 0136348^, not the mutant).
   So "a range beside a point figure's marker now fails" is true of the code and
   held by nothing. Rows 31-33 of §4.54's table name that test as the guard for
   the left boundary; delete the rule and all three become false with a green
   suite. The new range entry was added to the hole list without a table row and
   without a case. Add three cases: prefix with a leading digit, prefix with a
   closed range, prefix with a closed clause dash (the last must return True, or
   the deliberate false red is itself unpinned).

B2 BLOCKING (this commit, prose). "a check over that set parametrized from the set
   itself, so removing a character removed its own case" (§4.54:5508-5510) and
   "the only test over the set was parametrized from the set itself"
   (tests:601-602) are false. The previous test took a hand-written list of
   twelve gaps; nothing was ever generated from _SEPARATORS —
   `git log -S"for c in _SEPARATORS"` over the file's whole history is empty. The
   four mutants were green because the list omitted four characters the function
   strips, not because removing them removed their own case. The true diagnosis
   is the more useful lesson: a hand-written list of forms is not a rule.

B3 BLOCKING (this commit, prose). The table row "a figure added to a declaration
   without registering it" changed from `gate 2` to `gate 3`. The row first
   appears in 8c01042, gate 2's fix commit. The column is defined two lines below
   as "which round of review prompted each mutation", and gate 5's N4 says
   exactly the opposite of this edit: "The round is right, the measuring gate is
   gate 3." The commit message gives the reason as "a mutation credited to the
   gate that prompted the row above it" — the row above is gate 2 by its own
   evidence, and matching it was not the reason. Revert the cell to `gate 2`; if
   the column is meant to record the measuring gate, change the header and the
   definition, and then re-audit all 29 rows for the same distinction.

B4 BLOCKING (this commit, coverage). The separator pin is exact for the 18
   characters in _SEPARATOR_PIN and approximate for dashes. _DASH_FORMS is a
   hand-written list of six forms covering five code points; _is_dash accepts 28
   (27 in category Pd plus U+2212). Replacing _is_dash's body with
   `ch in "-\u2013\u2014\u2011\u2212"` leaves 70 passed, and the closed-range hole
   this commit closed reopens for 23 characters, including U+2012 FIGURE DASH,
   which _is_dash's own docstring names as the form that killed the previous
   list. The docstring says "The answer is a category, not a longer list"; the
   test does not hold that. Generate the dash cases from the category (iterate
   the Pd code points, or assert the category arm directly), or say plainly that
   five forms are pinned and the rest are not.

B5 BLOCKING FOR PUSH (commit message). "§4.54 is 242 lines, five fewer than
   before." 242 is right; five is not. Heading to next heading: 250 at 53726cf,
   242 at HEAD — eight fewer. Five is the delta against c5f424a, two commits
   earlier. Amend before pushing: a pushed message cannot be corrected.

In every case the finding is in d7db370, not earlier. I would block the push on
B1 and B3. B2 and B5 are one-line corrections; B4 is one case. Nothing here needs
a new micro-spec: all five are gate findings and fall inside the standing waiver.
The fourteen commits are otherwise clean — suite, frontend, guard, static scan and
every gate-11 finding I re-checked all hold. Do not implement the next pending
item until these five are answered.
```

---

## What was gated

| Item | Value |
|---|---|
| Range | `origin/main..HEAD`, 14 commits; **gated: `d7db370` only** |
| Subject | `fix(measurements): a range is not the value at the top of it, and the history prose goes` |
| Files | `LEARNINGS.md` (+/−2 sentences), `PLAN-V4.0.md` (1 row), `docs/cycles/…gate11-qa-gate.md` (+478), `docs/functional-specification.md` (3 hunks), `tests/test_measured_figures_have_one_home.py` |
| Working tree | clean before; unchanged during; this file is the only addition |

## Evidence

Every row is from a command run in this gate.

| # | Check | Command | Result |
|---|---|---|---|
| 1 | tree clean | `git status --short` | empty |
| 2 | range size | `git log --oneline origin/main..HEAD \| wc -l` | 14 |
| 3 | repo suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider -q` | **7048 passed, 3 skipped, 2 deselected, 22 warnings in 262.90s** |
| 4 | frontend | `cd frontend && npx vitest run` | **437 passed, 56 files, 7.78s** |
| 5 | guard collection | `pytest --collect-only tests/test_measured_figures_have_one_home.py` | **70 tests** |
| 6 | guard at HEAD | same file, `-q` | **70 passed** (control in the copy: 2.04s) |
| 7 | copy baseline | full suite in `gate12-copy`, unmutated | **7047 passed, 4 skipped, 2 deselected, 293.77s**; the extra skip is `test_seam_figures_match_the_spec.py:146` (`0136348^ is not in this clone`) |
| 8 | M3–M6 (drop tab / backtick / asterisk / underscore) | mutant each, guard only | **2 failed each** — own gap case + `test_the_separator_set_is_pinned` |
| 9 | M10 (drop `_is_dash`'s U+2212 arm) | mutant | **2 failed** — `…[−]`, `…[\u2212]` |
| 10 | M11x (`_is_dash` = the five listed code points) | mutant | **70 passed** — survives |
| 11 | M12x (`_SEPARATORS` + `~`) | mutant | **1 failed** — the pin |
| 12 | M13x (reorder `_SEPARATORS`) | mutant | **1 failed** — the pin |
| 13 | M14 (restore the digit-initial exemption verbatim) | mutant | **70 passed** — survives |
| 14 | M15 (delete the closed-dash branch) | mutant | **70 passed** — survives |
| 15 | M16 (`_bounded_left` body → `return True`) | mutant | **70 passed**; full suite **7047 passed, 4 skipped** = baseline |
| 16 | declared spellings containing a dash | parse both `docs/measurements/*.yml` | **none** |
| 17 | behaviour, closed range | probe `_bounded_left`/`_strip_separators` | `2.5–3.5 ms` → False, `2.5-3.5 ms` → False |
| 18 | behaviour, spaced range | probe | `2.5 – 3.5 ms`, `2.5 − 3.5 ms` → **True** |
| 19 | behaviour, closed clause dash | probe | `the cost—3.5 ms` → **False** (now reddens a digit-initial figure) |
| 20 | behaviour, interval spelling | probe | `costs 1.1-4.2 fs` matches whole → True |
| 21 | markers in canonical regions | scan §4.53 and §4.54 bodies | **none** |
| 22 | "parametrized from the set" ever true | `git log -S"for c in _SEPARATORS" -- <guard>` | **empty** |
| 23 | parent's gap list | `git show 53726cf:tests/… \| sed -n '585,600p'` | literal list of 12 gaps: `"", " ", "  ", "\n", " ", " <!-- ", " [", " #: [", " \| ", " -- ", " — ", "‑"` |
| 24 | row 12 first appears | `git log -S"a figure added to a declaration…"` | **8c01042** (gate 2's fix) |
| 25 | §4.54 length, parent → HEAD | heading to next heading, 14 revisions | 250 → **242**; 247 at c5f424a, 242 = five fewer *there* |
| 26 | "eleven reports" | `ls docs/cycles/*qa-gate*.md` | 88 total; **11** for this item |
| 27 | `_SEPARATORS` vs `_is_dash` sizes | python | 18 pinned characters; **28** dash characters accepted |
| 28 | static scan | `git show d7db370 -U0 \| grep '^+'` for secrets/`os.system`/`shell=True`/`eval`/`exec`/`pickle` | no hits; the only match is gate 11's report quoting the scan |

## Blocking findings

### B1 — the left-boundary rule, and this commit's fix to it, are held by nothing

`_bounded_left` (tests:102-149) has one call site, tests:518, inside
`test_a_marker_sits_beside_the_value_it_names`. That test iterates the declared
copy regions of both declarations and asserts `not problems`. Every live copy
satisfies the rule, so the negative branch — the branch the whole rule exists
for — is never taken.

Three mutants, all green:

| Mutant | Guard | Full suite |
|---|---|---|
| restore `if spelling[:1].isalpha() and …` (the exact exemption this commit removed) | 70 passed | not run (no other file imports the module — checked) |
| delete the `while stem and _is_dash(stem[-1])` closure check | 70 passed | not run, same reason |
| `_bounded_left` → `return True`, unconditionally | 70 passed | **7047 passed / 4 skipped**, identical to the copy baseline |

The last row is the decisive one: a function that answers `True` to every
question is invisible to 7,047 tests.

What this costs, concretely. §4.54's table carries three rows whose "guard that
catches it on its own" is `test_a_marker_sits_beside_the_value_it_names`:

- :5487 `a copy's value given a leading digit, so the declared spelling is its suffix`
- :5488 `a copy's number word prefixed, so the declared word is its suffix`
- :5489 `the same prefix written with any dash character, doubled, or non-breaking`

Each is true of today's code, because the code works. None is true *of the
suite*: delete the rule and all three silently become false. And the commit adds
a fourth claim with the same defect — §4.54:5507 lists "a range accepted as the
point value at the top of it" among holes "each closed by changing the code",
with no table row and no case, and the commit message asserts "a range beside a
point figure's marker now fails" on the strength of a manual run.

This is the item's own subject turned on the item: a claim of closure with no
guard behind it. It is also the exact hole gate 11 recorded as open
(§5 item 4: "not exercised by any commit in this range"), now closed in code and
still unexercised.

Suggested cases — the file is a declared copy region, so use invented figures:

```
_bounded_left("2.5–", "3.5 ms")      is False   # closed range
_bounded_left("1",   "33 ms")        is False   # leading digit
_bounded_left("cost—", "3.5 ms")     is False   # closed clause dash: the documented false red
_bounded_left("cost -- ", "3.5 ms")  is True    # spaced clause dash: must stay green
```

### B2 — "parametrized from the set itself" is false

§4.54:5508-5510 and tests:601-602 both say the old separator test drew its cases
from `_SEPARATORS`, "so removing a character removed its own case". The previous
version was:

```python
["", " ", "  ", "\n", " ", " <!-- ", " [", " #: [", " | ", " -- ", " — ", "‑"]
```

Twelve hand-written gaps. `git log -S"for c in _SEPARATORS"` over the file's
entire history returns nothing, and never has the list been derived from the set.
The four mutants were green because `\t`, `` ` ``, `*` and `_` were never in that
list — the removal changed no case because no case existed.

The distinction matters beyond pedantry, because the sentence is the diagnosis
the section now publishes for why a green suite hid the hole, and the two
diagnoses prescribe different lessons. "Parametrized from the thing it checks" is
forbidden because a test can outsource its expectation to the code. "A
hand-written list of forms is not a rule" is the lesson that *also* explains B4 —
and B4 is the same defect surviving in the same commit, one definition further
out.

### B3 — the attribution was changed in the direction gate 5 said not to change it

§4.54:5473, row 12, now ends `| gate 3 |`. It read `gate 2` at 8c01042, ec76a43,
483e834 and 53726cf. The row first appears in **8c01042**, which is the commit
answering gate 2.

Gate 5's N4, verbatim: "Gate 5 established that gate 2 measured the
declaration-file variant and a raised `_REGISTERED`; the figure-add was measured
in gate 3 (M12, 3 failed). **The round is right, the measuring gate is not.**"

So gate 5 says the round is gate 2 and the measuring gate is gate 3. §4.54:5492
defines the column as "which round of review prompted each mutation". The cell
now holds the measuring gate in a column that records the prompting round, and
the commit message describes the change as removing a credit that came from "the
gate that prompted the row above it" — a cause the git history does not support
(row 11 is gate 2 because it entered in gate 2's round too, not because row 12
copied it).

Either revert the cell, or redefine the column as "measured by". The second is a
29-row audit, not a one-cell edit, and the current half-way state is the one
thing that cannot stand: cell and definition now disagree.

### B4 — the dash half of the pin covers five of twenty-eight dashes

`_DASH_FORMS = ["-", "--", "—", "‑", "−", "–"]` is six strings, five code points:
U+002D, U+2014, U+2011, U+2212, U+2013. `_is_dash` accepts 27 characters in
category `Pd` plus U+2212 — 28. The parametrization at tests:613-615 draws from
the list, so the list is the coverage.

Mutant M11x replaces `_is_dash`'s body with `ch in "-—‑−–"` and the guard stays
at 70 passed. In that state, a closed range written with any of 23 characters
reads as the value at its top again:

```
U+2010 HYPHEN            range reads as top value: True
U+2012 FIGURE DASH       range reads as top value: True
U+2015 HORIZONTAL BAR    range reads as top value: True
FE58 SMALL EM DASH, 2E3A TWO-EM DASH, …  same
```

U+2012 is the character `_is_dash`'s own docstring cites as the one a
three-character list let through. A test that pins the category by enumerating
five of its members recreates that list one layer out, and the docstring's "The
answer is a category, not a longer list" is the claim the test should enforce.

This is the answer to "can you still break the set with a green suite": not by
removing, adding or reordering — those all redden — but by narrowing the *other*
definition the set is built from.

### B5 — a figure in the commit message that is not the figure

`§4.54 is 242 lines, five fewer than before.` The 242 is right (heading at 5334,
next heading at 5576, trailing blank included). "Before" is `53726cf`, where the
same measurement gives 250 — eight fewer, 214 non-blank against 223. Five is the
delta against `c5f424a` (247), two commits earlier: a figure taken at one
revision and published at another, which is the defect this item exists to stop.
Amend before push.

---

## Closed since gate 11 — checked, not assumed

| Gate 11 finding | Check | Result |
|---|---|---|
| M10: `_is_dash` without U+2212 stayed green | mutant | **closed** — 2 red (`…[−]`, `…[\u2212]`) |
| M3–M6: dropping tab/backtick/asterisk/underscore stayed green | four mutants | **closed** — 2 red each |
| M3–M6: the set could also grow or bend | + `~`, reorder | **closed** — 1 red each |
| K1: the test comment omitted dashes / "exactly that set" | read tests:151-157, 618 | **closed as worded** — the comment now names dashes as `_is_dash`'s half; see B4 for what it still does not hold |
| K2: "four / repeatedly" garble | §4.54:5512-5521 | **closed** — narrative replaced |
| K3: §4.53 described as approved on its first pass | LEARNINGS:331, PLAN:167 | **closed** — "rejected … more than once"; gate 1 found the tests defect, gates 2 and 3 were prose |
| K4: "re-measured once" | LEARNINGS:334 | **closed** — "by more than one gate" |
| K5: "the only place in this section that names a round" | §4.54:5492 | **closed** — claim removed |
| K6: "no round count is left in four files" | four files | **closed** — claim removed |
| The review-history narrative | §4.54:5496-5499 | **deleted**, replaced by the two-kinds paragraph |
| `_occurrences` docstring test name | tests:50, 257, 312 | **closed** — names `test_a_declared_spelling_is_long_enough_to_be_worth_scanning_for`, which exists |

---

## The five questions

**1. The exemption removal.** The claim "nothing live reddened" holds — the
control is green with the exemption gone. The claim "a range beside a point
figure's marker now fails" holds for the code on every dash the `_is_dash`
category reads, when the dash is written closed: `2.5–3.5 ms` and `2.5-3.5 ms`
both return False. It does **not** hold for a spaced range: `2.5 – 3.5 ms`,
`2.5 - 3.5 ms`, `2.5 — 3.5 ms` and `2.5 − 3.5 ms` all return True and still read
as the point value at the top. The docstring explains why (spacing is how a
clause dash is told from a joined one) and the deletion of the narrative removed
the only sentence in §4.54 that disclosed it; the house style here is the closed
en dash (`0–10`, `400–599`, `5–15`), so the residual is small, but the claim
needs "written closed" to be true.

A correct copy it now reddens: a clause dash written closed before a digit-initial
figure — `the cost—3.5 ms` is False where it was True before this commit. The
docstring documents that trade at :127-128 but illustrates it only with a word
spelling (`reddens—three`); no live copy does it, so nothing reddened.

"A declared interval is matched whole": **no declared spelling contains a dash**
— checked across both declarations. The sentence is vacuous here and no test
declares an interval, so nothing exercises the reason given for removing the
exemption. A synthetic interval spelling does match whole (`costs 1.1-4.2 fs` →
True), so the statement is true where it cannot be tested.

**2. The separator pin.** Removing a character reddens (2 cases each: the pin and
the character's own gap case). Adding a character to `_SEPARATORS` alone reddens
(the pin). Reordering reddens the pin although behaviour is identical — a false
red on a cosmetic edit, acceptable for a set with no meaningful order, worth a
comment. Adding to both `_SEPARATORS` and `_SEPARATOR_PIN` is green by
construction: the pin is a copy, not a rule, so the "grow the set" direction is
still unreviewed rather than unheld. **And yes, the set can still be broken with
a green suite** — not at the pin but at its dash source: B4.

**3. Every sentence this commit wrote.** Read all five files. False: B2 (two
places) and B5 (message). Overstated rather than false: §4.54:5517-5519, "Each
correction was written the way the thing it corrected had been written, and the
next round found it false" — a universal claim, and gate 3's verdict says "None
is a defect in the guard's logic", i.e. the corrections answering gate 2 held
into the next round. It sits in the paragraph that ends "makes no claim about its
own history that a reader cannot check from what is in front of them", and
"outnumbered the code holes and outlasted them" is a count of the review that a
reader cannot check from the section. True and checked: the LEARNINGS and
PLAN-V4.0 replacement sentences (all three §4.53 gates rejected; gate 1's defect
was in the tests; gates 2 and 3 were prose); "70 tests"; the §4.54:5501-5511 hole
list except the parametrization sentence; the markers added to the PLAN row; the
`_SEPARATORS` comment. The "one per form that may stand between a value and its
marker" clause at :5574 counts 35 cases over 28 forms — the dash forms get two
cases each — so "one per form" is a loose description of an accurate total
(non-blocking).

**4. Earlier-round items.** Gate 5 N4: **not fixed; made worse** — see B3.
Gate 6 N4 (a marker inside a canonical region is not checked for the value it
follows): still true of the code — `test_a_marker_sits_beside_the_value_it_names`
iterates `copies` only — but **not live**: neither §4.53's nor §4.54's canonical
region carries a marker (scanned both bodies). My call: it does not block. State
it in the file's "what this does not cover" docstring and move on; adding the
check costs a loop and buys nothing until a canonical region carries a key.
N7 (`docs/thresholds.md` written inside a fix commit, ec76a43): still open, fifth
pass. Process-only, doesn't block, and it is the one item that has now survived
longer than any other.

**5. Internal consistency after the deletion.** Nothing dangles: `tally`, "names
a round", "account of the review rounds", "three of its four numbers" and
"where they are counted" return no hits outside the replacement text, and LEARNINGS
"no tally of them is published here or there" is still true of §4.54. But two
things went with the narrative. First, the deleted sentence "a finding and the
mutation answering it sometimes landed a round apart, which is why the column
says prompted" was the only explanation in the repo of why the column is
"Prompted by" rather than "measured by" — and the same commit changes a cell from
the prompting round to the measuring one (B3). The deletion and the cell edit
compound: the semantic that justified the old cell is gone, and the new cell uses
the other reading. Second, "spaced, it is a clause dash" was §4.54's only
statement of the spacing trade-off, and the hole list now lists the range as
closed without it.

---

## Non-blocking

- **N1** §4.54:5414-5418 still summarises the separator set as "whitespace, the
  comment or markup syntax … and dash punctuation", narrower than the 18
  characters stripped. Unchanged by this commit (gate 11's non-blocking item);
  the code comment a few lines away is broader, so the two now read as a summary
  and its detail rather than as two definitions.
- **N2** §4.54:5382 "Gate after gate rejected the §4.53 batch over its copies" —
  gate 1 rejected it over code (gate 11 finding a, unchanged).
- **N3** LEARNINGS:330 "a run of QA gates spent on the copies" — same, unchanged.
- **N4** §4.54:5512-5519 — the two universal claims in the replacement paragraph
  (above, question 3). If the paragraph is meant to be the section's guarantee
  that it makes no unverifiable historical claim, delete "outnumbered … and
  outlasted them" and soften "Each correction".
- **N5** The spaced range (question 1). One word — "written closed" — makes the
  hole-list entry true.
- **N6** §4.54:5574 "one per form that may stand between a value and its
  marker": 35 cases, 28 forms.
- **N7** N7 above: thresholds.md written in a fix commit.
- **N8** Reordering `_SEPARATORS` reddens a pin over an unordered set. Fine, but
  the pin's purpose would be clearer with a one-line comment saying the order is
  incidental.

## Static scan

Added lines across `d7db370`, matching secrets / `os.system` / `shell=True` /
`eval(` / `exec(` / `pickle` / `subprocess`: one hit, and it is gate 11's own
report quoting the scan (`docs/cycles/…gate11-qa-gate.md:149`). No production
code is touched by this commit — no `api/` or `frontend/` file changes anywhere in
the fourteen-commit range (`git diff --name-only origin/main..HEAD | grep -E
'^(frontend|api)/'` → empty).

## State

- `origin/main..HEAD` = 14 commits, **unpushed**; HEAD `d7db370`.
- Working tree clean apart from this file.
- Repo suite 7048/3/2 at HEAD; frontend 437/56; guard 70/70.
- Copy at `~/.hermes/cache/scratch/gate12-copy` holds a baseline commit and has
  been left with the guard file restored (`70 passed` re-verified after restore).
- Verdict: **REJECTED**. Fourteen commits do not push until B1, B2, B3, B4 and
  B5 are answered. B1 is a test that should have existed before the code changed;
  B3 is a cell that was correct before this commit.
