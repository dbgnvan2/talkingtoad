# QA gate 4 — §4.54 measured figures have one home (`2d1f6ed..ec76a43`)

- **Range:** `origin/main..HEAD` = `2d1f6ed`, `cbac235`, `8c01042`, `88e632d`, `ec76a43`
- **HEAD:** `ec76a433d3626bcba046105edf48e70e10b8611a`
- **Reviewed by:** independent gate, fourth pass (gates 1–3 are committed in this directory; all three REJECTED)
- **Machine:** Mac Mini1, darwin 27.0.0, `./venv` (CPython 3.14)
- **Working tree:** untouched (`git status --porcelain` empty before and after; every mutation ran on a copy under `~/.hermes/cache/scratch/`)

## Verdict: REJECTED

The code reproduces: suite green, 32/32 guard tests, all four new
mutations red, the `.git`-bearing control green, and §4.53's 11/33/55/3
duplication figures re-measured exactly. The three new copy regions work
for the mutation they were added for (a removed marker reddens; a quoted
figure in the check's own file reddens).

Four blocking findings remain, every one a statement the artefacts do not
support. One of them is not merely prose: the mechanism's central promise —
that the check guards agreement between copies — is not implemented. A copy
can state `12 s` or `ten seconds` beside the correct marker and the suite is
green, so the thresholds marker added by this commit ties nothing.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED (fourth pass). Range origin/main..HEAD = 2d1f6ed, cbac235,
8c01042, 88e632d, ec76a43. HEAD ec76a43. Working tree untouched.

Suite at HEAD: 7010 passed, 3 skipped, 2 deselected in 264.25 s.
Guard: 32 passed / 32 collected. Control on a .git-bearing copy: 32 passed.
New mutations: thresholds marker removed = 1 failed; §4.37 marker removed = 1 failed;
"10 s" quoted in the check's own file = 1 failed. Registered-at-zero = 2 failed.
§4.53 duplication at 7b5568c: 11 figures, 33 pairs, 55 occurrences, 3 on all four,
minimum 2 surfaces per figure — exactly the declaration.

BLOCKING

B1  §4.54:5496-5498 and LEARNINGS.md:334 are still false, and contradict the same
    section. "Both gates' findings were in the mechanism and its prose, not in the
    figures: each gate independently re-measured the duplication counts, the code
    constants and the mutation red counts, and every one of those held."
    Gate 2's B1 was a mutation red count: §4.54 published FIVE tests failing in a
    git-archive copy, gate 2 measured SEVEN (docs/cycles/...gate2-qa-gate.md:43-50).
    That count did not hold, and the paragraph immediately above (5491-5494) records
    it ("this paragraph's own account of the `.git` requirement had carried a red
    count across the change that invalidated it"). "Not in the figures" and "every
    one of those held" are both false on the section's own account. LEARNINGS'
    "found none wrong" repeats it. The universal was replaced with a narrower
    universal that the artefacts also refute. The same paragraph says the first
    version claimed "all three gates"; at 8c01042 it said "Both gates ... each
    gate", and gate 3 did not exist then.
    Fix: name the declared figures and their checks ("the 11/33/55/3 duplication
    counts and the three code constants held; gate 2 found the undeclared git-archive
    count wrong and it was removed"), or drop "not in the figures"/"every one", and
    say "both gates", not "all three".

B2  tests/test_measured_figures_have_one_home.py:16-28 still says the opposite of
    what this commit did. "No figure and no stale spelling is quoted anywhere in this
    file, and that is a rule held by hand, not by a test... The other half is not
    enforced at all: no declaration names this file as a copy region... Hence the
    rule is stated as 'no figures', which is checkable by reading."
    ec76a43 names the file as a copy region in BOTH declarations (4.53 yml:58,
    4.54 yml:33) and §4.54:5535-5537 says declaring it "is the fix, and it is what is
    in place." The docstring is now false in a governed file, and the suite cannot
    see it. N8 is half-done: the declaration was added, the docstring was not updated.
    Fix: rewrite lines 16-28 to say the file is a declared copy region of both
    declarations, that a declared spelling quoted here now reddens, and that the test
    covers declared spellings rather than "no figures" in general.

B3  §4.54:5478 "The last seven are the gate's, not mine, and two gates were needed."
    The table now has 17 rows. The last seven are rows 11-17: rows 11-13 came from
    gate 2 and rows 14-17 from gate 3, which the paragraph immediately above says
    ("The last four came out of gate 3"). LEARNINGS:334 correctly says ELEVEN are the
    gates'. The sentence is a stale referent of exactly N6's class, introduced by
    appending four rows without updating the paragraph below them; the narration that
    follows covers gates 1 and 2 only.
    Fix: "The seven before those four are the first two gates', ..." or "Eleven are
    the gates', not mine, and three gates were needed."

B4  §4.54:5540 "The check guards agreement between copies", and the check's own
    docstring (lines 32-39) "the test checks the value next to it, so a rephrasing
    cannot hide a copy — it can only remove one, which the presence check below
    catches." Neither is implemented. The test finds occurrences of the DECLARED
    SPELLING and requires a marker within 300 chars; it never parses or compares the
    value, and there is no per-copy presence check. Demonstrated on copies:
      §4.37 "10 s M:image-head/production-default-s" -> "12 s M:..." : 32 passed
      thresholds "10 s M:..." -> "12 s M:..."                       : 32 passed
      §4.37 "10 s" -> "ten seconds M:..."                          : 32 passed
      the same thresholds change plus test_image_head_pass_keeps_its_partials.py
      + test_image_dimensions.py                                   : 45 passed
    A copy can therefore state a wrong value, or rephrase the right one, and nothing
    reddens. This is the original §4.53 defect class (a copy that disagrees with its
    siblings) and the mechanism does not catch it unless the wrong value happens to be
    pre-registered as `superseded`.
    Fix, either: make the marker check compare the value in the window against the
    declaration (and add a per-copy presence check if "can only remove one" is meant),
    or narrow §4.54 and the docstring to what the code does: "a copy that uses the
    declared spelling must carry the marker; a rephrased or altered value is not seen."

NON-BLOCKING

N1  §4.54:5372-5374 "the first draft of this paragraph had ... the surface count all
    wrong" and 4.54 yml:59 "the first draft of §4.54 ... said five" vs the declaration's
    own header (4.54 yml:8-13), which quotes the draft as "four or five places". Four
    was the correct count; only the five was wrong. Either say "the five in four-or-five
    was wrong", or drop "all wrong"/"said five".
N2  §4.54:5503 "the fourth figure in this section to be published without a measurement
    behind it" is not reproducible from the artefacts, and the section itself records
    another figure-shaped claim (gate 2's 5-vs-7 red count). No declaration enumerates
    the four; the count is itself an undeclared count.
N3  Stale names after the N2 rename: tests/...:159 still cites
    `test_a_declared_spelling_is_specific_enough...`, and 4.54 yml:66 still calls it
    "the specificity rule" although the test's docstring now says it is a length floor,
    not a breadth test.
N4  §4.54:5479 "three demonstrated vacuities" is a loose characterisation: gate 1 listed
    three blocking findings plus prose findings and a micro-spec finding it later
    withdrew. Not a figure claim, but the word "vacuities" covers only two of them.
N5  Process: docs/thresholds.md was edited in a fix commit after the item's completion
    step. No bound changed, so the risk is low, but the protected-file rule names the
    completion step as the only write; see the item-5 note in the gate file.

Do not implement the next pending item until B1-B4 are addressed and this gate re-reads.
```

---

## What was re-run (every row is output seen in this gate)

| # | Probe | Result |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD` | exactly the five commits above |
| 2 | `git status --porcelain` | empty before and after all probes |
| 3 | `./venv/bin/python -m pytest tests/ -q -p no:cacheprovider --tb=short` | **7010 passed, 3 skipped, 2 deselected, 22 warnings in 264.25s** |
| 4 | `pytest tests/test_measured_figures_have_one_home.py -q -p no:cacheprovider` | **32 passed** |
| 5 | copy of HEAD with a fresh `.git` (`git ls-files -z` → `tar` → `git init -q . && git add -A`), unmodified control | **32 passed** |
| 6 | thresholds.md marker removed | **1 failed / 31 passed** — `test_a_copy_outside_the_canonical_section_carries_its_key` |
| 7 | §4.37 marker removed | **1 failed / 31 passed** — same test |
| 8 | `"10 s"` quoted in the check's own file | **1 failed / 31 passed** — same test |
| 9 | 4.54 declaration emptied and `_REGISTERED` set to zero figures | **2 failed / 20 passed** — `test_every_declaration_is_registered_at_its_size` (the new `>= 1` assert) + `test_every_marker_names_a_declared_figure` |
| 10 | §4.37 value changed to `12 s`, marker kept | **32 passed** — B4 |
| 11 | thresholds.md value changed to `12 s`, marker kept | **32 passed** — B4 |
| 12 | §4.37 value rephrased to `ten seconds`, marker kept | **32 passed** — B4 |
| 13 | thresholds changed to `12 s` + `test_image_head_pass_keeps_its_partials.py` + `test_image_dimensions.py` | **45 passed** — no other test reads the row's value |
| 14 | §4.53 duplication at `7b5568c`, declared method (spec bounded by §4.53 heading and `## 5. Fix capabilities`) | **11 figures, 33 pairs, 55 occurrences, 3 on all four** (`slowest-pass-ms`, `dependent-tests`, `runtime-before-s`), minimum 2 surfaces per figure |
| 15 | independent scan: 17 declared figures, canonical + copy regions masked, current spellings searched in every governed file | no distinctive current spelling outside a declared region; only the generic words `seven`/`eight` match unrelated prose |
| 16 | static scan of added lines (secret, `os.system`, `shell=True`, `eval/exec`, `pickle`, SQL f-string) | no hits; the only matches are the gate reports' own descriptions |
| 17 | changed file set | docs + two test files; no `api/` or `frontend/` change, so vitest/eslint are out of scope |

---

## Blocking findings

### B1 — the narrowed universal is still false, and the section says so itself

`docs/functional-specification.md:5496-5498`:

> Both gates' findings were in the mechanism and its prose, not in the figures:
> each gate independently re-measured the duplication counts, the code constants
> and the mutation red counts, and every one of those held.

`LEARNINGS.md:334`:

> The figures themselves held: every gate re-measured the duplication counts, the
> code constants and the mutation red counts, and found none wrong.

Gate 2's blocking finding B1 (`docs/cycles/2026-12-08_measured-figures-one-home-gate2-qa-gate.md:43-50`)
is a mutation red count that did **not** hold:

> §4.54 "Mutations" paragraph: "in a `git archive` copy FIVE of this file's own tests
> fail at the control". Measured at HEAD: SEVEN.

That is the same section, 25 lines above the claim, and it records the failure:
"this paragraph's own account of the `.git` requirement had carried a red count
across the change that invalidated it" (5491-5494). So "not in the figures" is
false on the section's own account, and "every one of those held" is false for the
one mutation red count gate 2 re-measured. The wall-clock half of gate 3's finding
was fixed; the mutation-red-count half was replaced with a narrower universal that
is also refuted.

The next sentence has the same defect in miniature: "The first version of this
sentence claimed all three gates had re-measured everything" (5501-5502). At
`8c01042` the sentence read "Both gates' findings ... each gate re-measured every
declared value" — the antecedent is two gates, and gate 3 did not exist when it was
written. It claimed two gates, not three.

**Fix:** name the declared figures that held (11/33/55/3 and the three constants)
and say the undeclared git-archive count was the one gate 2 found wrong and this
section removed, or drop "not in the figures" / "every one of those held"; and say
"both gates", not "all three".

### B2 — N8's declaration landed, but the file's own docstring was not updated

`tests/test_measured_figures_have_one_home.py:16-28` at HEAD:

> No figure and no stale spelling is quoted anywhere in this file, and that is a
> rule held by hand, not by a test. Half of it is enforced: ... The other half is
> not enforced at all: **no declaration names this file as a copy region**, so a
> figure's *current* spelling can sit here unmarked and unread ... Hence the rule is
> stated as "no figures", which is checkable by reading ...

Both declarations name it as a copy region at HEAD:

- `docs/measurements/4.53-image-head-budget.yml:58` — `- path: tests/test_measured_figures_have_one_home.py`
- `docs/measurements/4.54-measured-figures-one-home.yml:33` — same

and §4.54:5535-5537 says: "declaring the file a copy region of both declarations
is the fix, and it is what is in place. It quotes no figure today, and that is now
a test rather than a resolution."

So the governed file that implements the check contradicts the two declarations
and the canonical section in the same commit. The suite cannot see it: the
superseded scan reads the file but finds no superseded spelling, and the marker
check finds no declared spelling. This is exactly the class §4.54's "What this
does not cover" admits it cannot read, but N8's stated deliverable was to turn the
hand-held rule into a test, and the docstring still tells a reader it is hand-held.

**Fix:** update lines 16-28. The file is a declared copy region of both
declarations; a declared spelling quoted there now reddens; what the test covers is
declared spellings, not "no figures" in general.

### B3 — "The last seven are the gate's" is a stale referent

`docs/functional-specification.md:5478`:

> The last seven are the gate's, not mine, and two gates were needed. The first
> rejected this item for three demonstrated vacuities: ... The second rejected the
> repair: ...

The table now has 17 rows (5449-5465). The last seven are rows 11-17. Rows 14-17
came from gate 3, as the paragraph immediately above says ("The last four came out
of gate 3"). So the last seven span gates 2 and 3, not the two gates the paragraph
then narrates. `LEARNINGS.md:334` gets it right: "eleven of them written by the
three QA gates". The sentence is the N6 defect (wrong referent) reappearing because
four rows were appended without updating the paragraph under them.

**Fix:** "The seven before those four are the first two gates' ..." or "Eleven are
the gates', not mine, and three gates were needed."

### B4 — the check does not guard agreement between copies, and the thresholds marker ties nothing

`docs/functional-specification.md:5540`:

> The check guards agreement between copies and agreement between a declaration and
> the code it names.

`tests/test_measured_figures_have_one_home.py:32-39`:

> Here a copy declares which figure it is (``M:<key>``) and the test checks the value
> next to it, so a rephrasing cannot hide a copy — it can only remove one, which the
> presence check below catches.

The implementation (`test_a_copy_outside_the_canonical_section_carries_its_key`,
282-310) does neither. For each declared figure it searches the copy region for the
**declared spelling** and requires a marker within 300 characters. It never parses
the value beside the marker, and it has no per-copy presence check (the only
presence test, `test_a_declared_figure_appears_in_its_canonical_section`, is over
the canonical region).

Measured on copies, control 32 passed:

| Copy change (marker kept) | Result |
|---|---|
| §4.37 `10 s M:image-head/production-default-s` → `12 s M:...` | **32 passed** |
| thresholds row `10 s M:...` → `12 s M:...` | **32 passed** |
| §4.37 `10 s` → `ten seconds M:...` | **32 passed** |
| thresholds row `12 s` + the HEAD-pass and dimension test files | **45 passed** |

So a copy can state a wrong value, or rephrase the right one, and the suite is
green. The superseded scan catches only values pre-registered in `superseded:`;
a new disagreement is invisible. This is the §4.53 defect class (a copy that
disagrees with its siblings) and the mechanism does not catch it.

This is also the answer to item 5. The marker added to `docs/thresholds.md` does
**not** move ownership — the declaration is a mirror, not a second authority — but
it does not tie the row to the declaration either. If the row's number changes,
the declared spelling disappears from the region and the check silently passes; the
same `12 s` probe above is green, and the image-head/dimension tests do not read the
row. The sentence "the marker ties its row to the declaration that is compared
against the code" is therefore unsupported by the mechanism as shipped.

**Fix, either:**

1. make the marker check parse and compare the value in the window (and add a
   per-copy presence check if "can only remove one" is meant); this closes the
   disagreement hole for every copy and makes the thresholds marker real; or
2. narrow §4.54 and the docstring to what the code does — "a copy that uses the
   declared spelling must carry the marker; a rephrased or altered value is not
   seen" — and stop claiming the thresholds row is tied to the declaration.

Option 1 is the one that matches the item's purpose; option 2 is honest but leaves
the original defect class open.

---

## Non-blocking observations

**N1 — "surface count all wrong" / "said five" vs the only record.** The 4.54
declaration's header (lines 8-13) quotes the rejected draft as "9 figures in 33
copies, 7 of the 9 appearing in **four or five places**". `docs/functional-specification.md:5372-5374`
says "the surface count all wrong"; `4.54-...yml:59` says the draft "said five".
Four was the correct count; only the five was wrong. This is the B2 class (one fact,
two answers) in miniature. Not blocking because the draft itself is not in git and
"four or five" can be read as the upper count, but the record the item created says
"four or five", not "five".

**N2 — "the fourth figure" is an undeclared count.** §4.54:5503 says the first
version of the sentence was "the fourth figure in this section to be published
without a measurement behind it". No declaration enumerates the four, and the
section's own account includes gate 2's 5-vs-7 red count as another figure-shaped
claim. The count may be defensible if "figure" means "declared figure" and the
git-archive count is classed as prose, but it is not reproducible as written.

**N3 — stale names after the N2 rename.** `_occurrences`' docstring (line 159)
still cites `test_a_declared_spelling_is_specific_enough...`, and the 4.54
declaration's comment (line 66) still calls the test "the specificity rule", after
it was renamed and documented as a length floor, not a breadth test. Cosmetic, but
the rename was the fix for a gate finding.

**N4 — "three demonstrated vacuities" is loose.** Gate 1 listed three blocking
findings plus four prose mismatches and a micro-spec finding it later withdrew. The
sentence counts the wrong things as "vacuities"; it is not a figure claim and the
narration is otherwise accurate.

**N5 — the thresholds.md write is outside the letter of the completion step.** The
per-item completion workflow names `docs/thresholds.md` as a protected file written
at completion, for new numeric bounds. This edit adds a marker and changes no
number, in a fix commit after completion. The risk is low and the intent is right,
but the process sentence in the commit message ("written here under the per-item
completion step") describes a step that had already happened.

---

## What holds (so the next pass does not re-litigate it)

- Suite at HEAD: **7010 passed, 3 skipped, 2 deselected** in 264.25 s.
- Guard: **32 passed / 32 collected**; the `.git`-bearing copy control is green.
- The three new copy regions are real and correctly bounded:
  - `docs/thresholds.md` start/end bound exactly the one table row; the marker is
    inside; removing it reddens `test_a_copy_outside_the_canonical_section_carries_its_key`.
  - `docs/functional-specification.md` §4.37 start ("bounded concurrency ...") and
    end ("from an empty cache.") bound the paragraph holding the marker; removing it
    reddens the same test. The region also contains the bare `10.0` and the
    concurrency `10`; neither matches a declared spelling.
  - `tests/test_measured_figures_have_one_home.py` is declared whole in both
    declarations; quoting `10 s` in it reddens the same test, and quoting a 4.54
    spelling (`55 occurrences`) reddens it through the 4.54 entry, so both copy
    entries are effective.
- `_REGISTERED` copy counts (6 for 4.53, 2 for 4.54) match the declarations.
- N1's zero-figures fix works: emptying 4.54 and registering it at 0 reddens (2 failed).
- §4.53's duplication reproduces exactly at `7b5568c`: 11 figures, 33 pairs, 55
  occurrences, 3 on all four, minimum 2 surfaces per figure. The corrected `how`
  (bounded by the §4.53 heading and `## 5. Fix capabilities`, not 4.54's
  `canonical.end`) is re-runnable and reproduces.
- The independent scan finds no distinctive current spelling of a declared figure
  outside a declared region. The only hits are the generic words `seven`/`eight` in
  unrelated prose, which are not copies of the mutation counts.
- The seventeen mutation rows are present and the four new ones reproduce red with
  the named guards: thresholds marker (1), §4.37 marker (1), check-file quote (1),
  registered-at-zero (2). The column note ("the guard written for it, not the whole
  red set") is accurate.
- Static scan of added lines is clean; no `api/` or `frontend/` change.

## State

Gate 4 writes this file only. It made no change to the repo and ran no command
that moves files; all mutation probes were on copies under
`~/.hermes/cache/scratch/`. `git status --porcelain` is empty apart from this
untracked report.
