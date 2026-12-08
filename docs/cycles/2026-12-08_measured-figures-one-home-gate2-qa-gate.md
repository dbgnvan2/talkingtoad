# QA gate 2 — one home per measured figure (`2d1f6ed` + `cbac235`)

**Verdict: REJECTED.** Range `origin/main..HEAD` = `2d1f6ed`, `cbac235`. Suite green
(7010 passed / 3 skipped / 2 deselected, 255.98 s), and all three demonstrations gate 1
blocked on now redden: a wrapped superseded phrase, a deleted declaration, a removed copy
region. Two of the four prose findings are right too. Four blocking findings remain, and
three of them are the same class the item exists to close, written by the commit that closes
it: a measured red count in a governed file that is seven and says five; a docstring rule
("no figure is quoted anywhere in this file") that the file violates three times and the
guard cannot enforce; a repo-wide scan that a capital letter walks through; and a record of
the B5 disagreement that asserts a mechanism this repo's own history contradicts 75 times.

---

## Paste-ready block for Claude Code

```
QA GATE 2 on 2d1f6ed + cbac235 (docs(measurements): one home per measured figure,
and the gate's five findings) — REJECTED.

What reproduces (do not re-litigate):
- ./venv/bin/python -m pytest tests/ -p no:cacheprovider -q: 7010 passed, 3 skipped,
  2 deselected, 255.98 s.
- tests/test_measured_figures_have_one_home.py: 32 collected / 32 passed. Split:
  17 (one per declared figure) + 7 (superseded) + 3 (code) + 5 unparametrized.
- §4.53 duplication re-measured independently at 7b5568c over the four declared
  surfaces: 11 figures, 33 figure-surface pairs, 55 raw occurrences, 3 on all four
  (slowest-pass-ms, dependent-tests, runtime-before-s), and 11 of 11 restated outside
  the canonical section. Every one of §4.54's numbers is right.
- Constants: _HEAD_BUDGET_S 2.0, _HANG_S 30, _PRODUCTION_DEFAULT_S 10.0.
- Gate 1's B1-B4 fixed where they were pointed at: a wrapped "22.7\ns" and
  "reddened six\ntests" in LEARNINGS.md now red the superseded scan (2 failed);
  deleting docs/measurements/4.54-…yml reddens 2; removing the PLAN-V4.0 copy region
  from the 4.53 declaration reddens 1. No "nine figures" / "five surfaces" /
  "all five side by side" survives in a non-exempt file.
- 1.9x: 42.73 / 22.7 = 1.88, and PLAN-V4.0's "roughly half its real value"
  (22.7 / 42.73 = 0.53) is consistent. Gate 3's report names five sites, so the
  corrected row's 5 is right. Three parametrized checks: right (count of functions).
- Nine of the ten mutation rows reproduce exactly, including "13 of this file's tests"
  for a broken anchor (13 FAILED, measured at 32 tests, not 28).

Blocking:
B1. §4.54 "Mutations" paragraph: "in a `git archive` copy FIVE of this file's own tests
    fail at the control". Measured at HEAD: SEVEN (7 failed / 25 passed), the 7
    parametrized cases of test_no_governed_file_states_a_superseded_value. Five was the
    count at 2d1f6ed; cbac235 added `superseded` to one-home/surfaces and
    one-home/duplicated-figures, which is +2 cases. A measured red count carried across
    the change that invalidated it, in a governed file, declared nowhere — and §4.54's own
    class table says a mutation red count is "declared, not re-measured".
B2. tests/test_measured_figures_have_one_home.py:16 (new text): "No figure and no stale
    spelling is quoted anywhere in this file … so writing one into this docstring would
    make the check fail on its own documentation." The file quotes three: line 41
    "``10 s``" (image-head/production-default-s) and line 253 both "seven"
    (reddened-at-120ms, reddened-at-2500ms). Nothing reddens, and cannot: the repo-wide
    scan looks only for superseded spellings, and this file is not in any declaration's
    `copies`, so the marker check does not reach it either. The claim is true of
    superseded values only — the narrower sentence gate 1 rejected has been widened back
    and past what the mechanism does.
B3. The superseded scan is case-sensitive. Appending "Nine figures in 33 copies appeared
    across the item, a stale claim." to LEARNINGS.md leaves 32 passed. Same class as the
    line wrap gate 1 called blocking; §4.54's "which is how an *unmarked* stale copy is
    caught" does not hold for a sentence-initial capital. Case-folding is not a free fix:
    "five surfaces" false-reds today on TODO.md:93 "Five surfaces, not two" (P5.2,
    unrelated item), so the spelling has to be narrowed at the same time.
B4. The record of B5 is wrong about why there is no pending file. §4.54's Provenance says
    "the workflow's own completion step destroys the evidence that a proposal was written
    and approved"; the new TODO.md bullet says "The pending file is never committed, so
    after a completed item the repo holds the spec section and nothing else". History
    contradicts both: 102 docs/pending/*.md have been added, 75 deleted, and the eight most
    recent deletions each have an add-commit different from the delete-commit
    (2026-12-01_report-discovery-truthiness.md bd40e02 → 93c62f2;
    2026-11-30_phase9-decomposition.md 8ae3c7f → 5941f9e; …). The completion step removes
    the file from the tree and the commit that folds the spec removes it from the branch;
    it has never removed it from history, because for 75 items the proposal was committed
    first. The fix the TODO proposes ("commit the pending file in the fold commit and delete
    it in a later one") is what this repo already does. What is anomalous is this item.

B5 (gate 1's) — withdrawn as "no micro-spec". I cannot disprove that a proposal was
written and approved, and the two artefacts read as evidence — an empty docs/pending/ and
§4.54 first appearing in the same commit — are produced by the correct workflow as well as
by a skipped one. The disagreement is recorded above and in this file; see B4 for what the
replacement record has to change.

Do not take up a further item on the strength of §4.54. Fix B1-B4 and re-gate.
```

---

## Evidence (every row a command run in this gate)

| # | Command | Result |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD` | two commits: `2d1f6ed`, `cbac235` |
| 2 | `git diff --stat origin/main..HEAD` | 11 files, +1077/−34 |
| 3 | `git diff --stat origin/main..HEAD -- api/ frontend/` | empty |
| 4 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **7010 passed, 3 skipped, 2 deselected, 255.98 s** (7006 at `2d1f6ed`) |
| 5 | `pytest tests/test_measured_figures_have_one_home.py -q` | **32 passed**; `--collect-only` 32 |
| 6 | `--collect-only` grouped by test name | 17 + 7 + 3 + 5 unparametrized = 32 |
| 7 | independent re-measure of §4.53's duplication at `7b5568c`, declared method, four surfaces | **33 pairs / 55 occurrences / 3 on all four** = exactly `slowest-pass-ms`, `dependent-tests`, `runtime-before-s`; 11 of 11 figures appear outside the canonical section |
| 8 | import the three constants | `_HEAD_BUDGET_S 2.0`, `_HANG_S 30`, `_PRODUCTION_DEFAULT_S 10.0` |
| 9 | 42.73 / 22.7 and 22.7 / 42.73 | 1.882 and 0.531 — "1.9×" and "roughly half" both right |
| 10 | `grep` gate 3's report for its sites | `test:127`, `test:343`, `test:97`, `§4.53:5282`, `LEARNINGS:337` = **five** sites, so §4.54's corrected row reads right |
| 11 | gate 1's W1: `reddened six\ntests` + `22.7\ns` into LEARNINGS.md (copy) | **2 failed** — both wrapped values caught |
| 12 | gate 1's D1: delete `docs/measurements/4.54-…yml` (copy) | **2 failed, 20 passed** — `test_the_declaration_parses` + `test_every_declaration_is_registered_at_its_size` |
| 13 | gate 1's D2: remove the PLAN-V4.0 copy region from the 4.53 declaration (copy) | **1 failed** (`assert 2 >= 3`) |
| 14 | plain reinstated `22.7 s` in LEARNINGS.md (copy) | **1 failed** — `runtime-at-production-s` |
| 15 | one `M:image-head/dependent-tests` marker removed from the PLAN-V4.0 row (copy) | **1 failed** — `test_a_copy_outside_the_canonical_section_carries_its_key` |
| 16 | `_HEAD_BUDGET_S = 2.5` (copy) | **1 failed** — `[budget-s]` |
| 17 | `42.8 s` removed from §4.53's canonical section (copy) | **1 failed** — `[runtime-at-production-s]` |
| 18 | §4.53 canonical `start` anchor broken (copy) | **13 FAILED** — matches the declared 13, re-measured at 32 tests |
| 19 | 4.54 declaration emptied (copy) | **3 failed, 19 passed** — includes `test_the_declaration_parses` |
| 20 | word-form figure written back into the test docstring (copy) | **1 failed** — `[one-home/duplicated-figures]` |
| 21 | unregistered declaration file added (copy of 4.54 as `9.99-probe.yml`) | **1 failed** — the set-equality assertion |
| 22 | `_REGISTERED` 4.54 raised to 7 while the file holds 6 (copy) | **2 failed** |
| 23 | one figure deleted from 4.54 (copy) | **3 failed** |
| 24 | **B1:** `git archive HEAD \| tar -xf -` into a copy without `.git` | **7 failed, 25 passed** — not five |
| 25 | **B2:** declared spellings grepped out of the test file with its own `_squash` | 3 hits: `10 s`, `seven` ×2 |
| 26 | **B3:** `Nine figures in 33 copies appeared across the item…` appended to LEARNINGS.md (copy) | **32 passed** |
| 27 | **B4:** pending-file history | 102 added, 75 deleted, 8 most recent all add-commit ≠ delete-commit |
| 28 | TODO Adjacent section | header "(48)", 48 bullets, new bullet present |
| 29 | static scan of added lines | one hit — the gate-1 report quoting its own scan row; benign |
| 30 | `git status --porcelain` before and after | empty |

Every row is from a run in this gate. All mutation and deletion probes ran on copies under
`/Users/davemini/.hermes/cache/scratch/gate_re2/` built with `git ls-files | tar` plus a copy
of `.git`; the working tree was never touched.

---

## What cbac235 fixed, verified

- **B1 (gate 1).** `nine figures`, `five surfaces` and `all five side by side` are registered
  as superseded; the 4.53 header now points at the 4.54 declaration instead of restating it;
  the test docstring points at the same measurement. Greps for all six retired spellings over
  non-exempt tracked files return nothing relevant (one capitalised, unrelated hit — see B3).
- **B2 (gate 1).** `_squash` on both sides of every superseded comparison, and on region text
  and spellings for the marker checks. Rows 11 and 14 show both a wrapped and a plain
  reinstatement reddening.
- **B3 (gate 1).** Both directions of `_REGISTERED` work: an unregistered declaration reddens
  (row 21), a declared size above the file reddens (row 22), a single deleted figure reddens
  (row 23), a deleted declaration reddens (row 12), a removed copy region reddens (row 13).
  The total floor in `test_the_declaration_parses` is now derived (`sum`), not a second
  hand-written bound.
- **B4 (gate 1).** All five prose corrections land: 33/55 now read as totals across all four
  surfaces including the canonical one and match my own re-measurement (row 7); "three of its
  checks are parametrized" is right; TODO says "§4.53 and §4.54"; PLAN-V4.0 says "roughly
  half"; the gate-3 row says 5 and gate 3's report names five sites.

---

## Blocking findings

### B1 — the `.git` control reddens seven tests, and §4.54 says five

`docs/functional-specification.md` §4.54, "Mutations":

> The copy must keep it: the repo-wide scan reads `git ls-files`, so in a `git archive` copy
> **five of this file's own tests** fail at the control with "not a git repository"

Measured on a `git archive HEAD` copy (row 24): **7 failed, 25 passed**. The failing set is
the seven parametrized cases of `test_no_governed_file_states_a_superseded_value` — three for
the 4.53 declaration, four for 4.54's.

Five was correct at `2d1f6ed`: gate 1 measured `5 failed, 23 passed` there, over 28 tests.
`cbac235` added `superseded:` to `one-home/surfaces` and `one-home/duplicated-figures`, which
adds exactly the two cases that make it seven. So the new paragraph carries a figure across
the change that invalidated it — the defect pattern this item was written to stop, in the
paragraph that explains the item's own mutation protocol.

It is also undeclared. §4.54's class table says "A mutation's red count | Declared, not
re-measured", and this red count is in no declaration, so no check reads it. It is the one
figure in the section that the section's own mechanism does not cover, and it is wrong.

### B2 — "No figure and no stale spelling is quoted anywhere in this file" is false three times

`tests/test_measured_figures_have_one_home.py:16-19` (text added by this commit):

> No figure and no stale spelling is quoted anywhere in this file. It is itself governed by
> the check below, as every tracked `.py` and `.md` outside the declared exemptions is, so
> writing one into this docstring would make the check fail on its own documentation.

Running the file's own `_squash`/occurrence logic over its own source (row 25) finds three
quoted spellings of declared figures:

| Line | Text | Declared figure |
|---|---|---|
| 41 | "Scanning a 6,000-line specification for a bare ``10 s``" | `image-head/production-default-s` |
| 253 | "§4.53 has two red counts that are both \"seven\"" | `image-head/reddened-at-120ms`, `image-head/reddened-at-2500ms` |

Nothing reddens, and structurally nothing can:

- the repo-wide scan compares against `superseded` spellings only, and `10 s` and `seven` are
  *current* spellings;
- the marker check runs inside declared copy regions, and this file is in no declaration's
  `copies:` — the 4.53 declaration's test-file region is the *image-head* test file, not this
  one.

So the operative half of the claim — "writing one into this docstring would make the check
fail on its own documentation" — is true only of a superseded value. This is gate 1's B1 in a
stronger form: that finding rejected "Those stale spellings are deliberately not quoted
anywhere in this file", the author replaced it with a wider claim, and the wider claim is
false in the file that implements the rule. It is also the shape §4.54's own "what this does
not cover" list should have caught and does not: a *current* spelling outside a declared
region is read by nothing.

Two honest repairs. Declare `tests/test_measured_figures_have_one_home.py` as a copy region
(and then put a marker beside `seven` and `10 s`, or drop the quotations — the sentence reads
fine without them), or restore the narrower true claim and add the current-spelling gap to
"what this does not cover".

### B3 — the repo-wide scan is case-sensitive, so a sentence-initial capital escapes it

Row 26: appending to `LEARNINGS.md` (governed, not exempt)

```
Nine figures in 33 copies appeared across the item, a stale claim.
```

leaves **32 passed**. `cbac235` registered the word forms and squashed whitespace, but the
comparison is still `needle in text` against a lower-case spelling, so the same retracted
figure goes through when it starts a sentence. This is the same escape class as the line wrap
gate 1 called blocking, and the same argument applies: §4.54 says the repo-wide scan is "how
an *unmarked* stale copy is caught", and a capitalised spelling is the one a writer produces
most often at the start of a sentence.

It is worth stating plainly that case-folding is not a one-line fix here, because the
specificity claim then fails on a string already in the tree:

- `TODO.md:93` — "**Five** surfaces, not two" (P5.2, 2026-09-04, a different item entirely).
  Case-folded, `five surfaces` reds on it immediately.
- the 4.54 declaration already records the same problem for the alternative spelling it tried
  and dropped ("five documents" matching a sentence in `docs/review/OLD/`).

So "specific enough to mean one thing" is a property the current spellings hold only under a
case-sensitive comparison, and the escape they permit is a real one. The repair is per
spelling — narrow it ("across five surfaces", "five surfaces that describe") until it is safe
case-folded, then fold — not a flag.

### B4 — the record of the B5 disagreement asserts a mechanism this repo's history contradicts

§4.54's Provenance paragraph (added here):

> … the pending file deleted — step 1 of the per-item completion workflow in `CLAUDE.md`.
> Recorded because the gate on this commit read the empty `docs/pending/` … which is the only
> conclusion those two artefacts support: the workflow's own completion step destroys the
> evidence that a proposal was written and approved.

and the new `TODO.md` Adjacent bullet:

> The pending file is never committed, so after a completed item the repo holds the spec
> section and nothing else: no record that a proposal was written, when it was approved, or
> what it said before the fold.

Both are false as statements about this repo (row 27):

- **102** `docs/pending/*.md` have been added over the repo's history; **75** were later
  deleted; 19 remain at HEAD.
- The eight most recent deletions each have a different add-commit and delete-commit —
  `2026-12-01_report-discovery-truthiness.md` added `bd40e02`, deleted `93c62f2`;
  `2026-11-30_phase9-decomposition.md` added `8ae3c7f`, deleted `5941f9e`;
  `2026-11-30_robots-bom-parser.md` added `e236ec4`, deleted `1784070`; and so on.
- `93c62f2` is exactly the fold shape the TODO describes: fix + fold into
  `docs/functional-specification.md` + delete the pending file, in one commit — and the
  proposal is still readable at `bd40e02` today.

So the completion step deletes the file from the tree, and the fold commit deletes it from
the branch; it has never destroyed it, because for 75 items the proposal was committed before
the implementation. The evidence was absent for §4.54 because the proposal commit was not
made — not because the workflow removes it. The proposed fix ("commit the pending file in the
fold commit and delete it in a later one") is already the practice; the actual defect is a
missing commit on this item, and `CLAUDE.md` does not say to make one.

That matters beyond bookkeeping: the paragraph asks for a workflow change on a premise the
repository refutes, and it is the second time in two gates that a reading of absent artefacts
has become a written claim about the process. The useful record is one sentence — an approved
proposal existed, it was folded, and unlike the eight preceding items it was never committed,
which `CLAUDE.md` should require.

---

## B5 (gate 1) — withdrawn as stated, and what remains

Gate 1 blocked on "no micro-spec". I do not re-assert that. A proposal may well have been
written and approved; nothing in the repo can settle it either way, and the two artefacts
offered as evidence — an empty `docs/pending/` and §4.54 first appearing in the commit that
implements and folds it — are produced by a correctly followed workflow *and* by a skipped
one. The author's account is consistent and the artefact set is genuinely ambiguous. That is
the gate's error of inference and it is recorded here.

What is not adequate is the replacement record: see B4. Recording the disagreement was the
right move; recording it with a mechanism the history refutes is a new defect, and this one
is checkable.

---

## Non-blocking observations

- **`_REGISTERED` pins floors, so it drifts upward.** `figures >= floors` means a figure may
  be added without touching the pin (measured: two figures added to 4.54, 34 passed, no
  prompt), and from then on a deletion inside the slack is silent. Demonstrated: after adding
  two figures, deleting `one-home/anchor-break-red` — the only declared figure with neither a
  superseded spelling nor a marker anywhere — left **33 passed**, while §4.54 still states
  "13 of this file's tests" with nothing behind it. `==` would close it and force the bump the
  failure message already asks for.
- **"one case per superseded value" is not what the parametrization does.** There are 7 cases
  for 15 superseded strings across 7 figures: one case per *figure carrying* superseded
  values. The arithmetic is 17 + 7 + 3 + 5 = 32. The operative claim in that sentence ("a
  further item's figures add cases rather than needing new ones") is true.
- **"Every scan now runs over whitespace-collapsed text"** is true of the marker checks and
  the superseded scan; region anchors still resolve against raw text. `_region`'s docstring
  says so and an unresolvable anchor is an assertion rather than a skip, so the residual fails
  loudly. The universal is not literal; the residual is safe.
- **`_WINDOW` is now counted in squashed characters**, i.e. a slightly wider window in raw
  text than before, and nothing asserts the marker is in the same paragraph. Cosmetic, in the
  direction of fewer false reds.
- **The superseded needles are matched without word boundaries** (`needle in text`), unlike
  `_occurrences`, which adds them. `22.7 s` therefore also matches `22.7 survives`. Only ever
  extra reds, but the two comparisons in one file should agree.
- **The docstring under-describes the governed set**: "every tracked `.py` and `.md`", while
  `_governed_files` also covers `.yml`/`.yaml`. Harmless in this direction.
- **One declared spelling is quoted in a declaration header** — the 4.53 header's "where a
  bare `10 s` belongs to something else entirely". The file is exempt and the line is an
  explanation, not a claim about §4.53; noted only because headers were the site of gate 1's
  B1.
- **Nothing in `api/` or `frontend/` changed**, so `npx vitest` and `eslint` were not run;
  there is no changed JS/JSX file for either to cover.

---

## State

- Working tree unchanged (`git status --porcelain` empty before and after, row 30). All
  probes ran on copies under `/Users/davemini/.hermes/cache/scratch/gate_re2/` that keep
  `.git`, built with `git ls-files | tar` + `.git`.
- Unpushed: `2d1f6ed` and `cbac235`, plus this gate file.
- The mechanism is close. Gate 1's three demonstrated vacuities are closed where it pointed,
  and every figure the commit says it re-measured is right except the one it did not declare
  (B1). The four findings that remain are all in the same half the item is about: a count that
  was not declared, a rule the guard cannot enforce, a spelling the scan cannot see, and a
  process claim the history refutes.
