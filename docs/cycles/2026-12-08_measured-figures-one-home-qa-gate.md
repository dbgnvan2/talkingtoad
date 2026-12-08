# QA gate — one home per measured figure (2d1f6ed)

**Verdict: REJECTED.** Range `origin/main..HEAD` = `2d1f6ed` (one commit). Suite
green (7006 passed), the §4.54 duplication figures re-measure exactly, and all six
mutations re-reproduce — but the commit publishes the retracted 9-figures /
5-surfaces figure twice in text it added, once inside the test file that implements
the guard, and the guard cannot see either copy. Two further vacuities are
demonstrable: a superseded phrase wrapped across a line escapes the repo-wide scan,
and deleting a declaration or a copy region leaves the check green.

---

## Paste-ready block for Claude Code

```
QA GATE on 2d1f6ed (docs(measurements): one home per measured figure) — REJECTED.

What reproduces (do not re-litigate):
- ./venv/bin/python -m pytest tests/ -q: 7006 passed, 3 skipped, 2 deselected, 254.92 s.
- tests/test_measured_figures_have_one_home.py: 28 passed; §4.53 test file: 15 collected.
- §4.54 duplication figures re-measured at 7b5568c with the declared method: 11 figures,
  33 figure-surface pairs, 55 raw occurrences, 3 on all four (slowest-pass-ms,
  dependent-tests, runtime-before-s). Every number is right.
- Code figures match: _HEAD_BUDGET_S 2.0, _HANG_S 30, _PRODUCTION_DEFAULT_S 10.0.
- Mutations M1 (2 red), M2 (1 red), M3 (1 red), M4 (13 red as §4.54 says), M5, M6 all
  reproduce on a copy that retains .git. Control green there.
- No api/ or frontend/ change; static scan of added lines clean.

Blocking:
B1. The commit's own new text carries the figure §4.54 retracted, twice, in governed
    files, and the guard cannot see either:
      tests/test_measured_figures_have_one_home.py:8  "nine figures in 33 copies across
      five surfaces"  (new file, tracked .py)
      docs/measurements/4.53-image-head-budget.yml:4  "five documents, 33 copies of nine
      figures"  (new file, exempt by declaration)
    §4.54's own measurement is 11 figures on four surfaces; its declaration records that
    the 9 and the "four or five" were not reproducible. The scan misses the test file's
    copy because (a) the superseded string is the digit form "9 figures in 33 copies"
    and the text is the word form, and (b) the phrase is wrapped by a newline anyway.
B2. The repo-wide superseded scan is a literal substring match over raw text, so an
    ordinary Markdown line wrap evades it. Demonstrated: inserting "reddened six\ntests"
    and "22.7\ns" into LEARNINGS.md leaves 28 passed.
B3. Coverage can be deleted silently. Deleting docs/measurements/4.54-...yml: 21 passed,
    0 failed. Removing the PLAN-V4.0.md copy region from the 4.53 declaration: 28 passed.
    The `len(figures) >= 10` floor only protects the total across all files.
B4. Five prose/figure mismatches of the class the last two gates rejected:
      spec:5341-5344 "restated outside their canonical section, stated 33 times ... in 55
      occurrences" — 33/55 include 21 occurrences inside the canonical section; outside it
      the figures are 22 pairs / 34 occurrences.
      spec:5436 "Two of its checks are parametrized" — three are (figure, superseded, code).
      TODO.md:585-586 "which today is §4.53 alone" — two declarations exist.
      PLAN-V4.0.md:167 "a timing published as one figure when the real one was four times
      larger" — 42.73 / 22.7 = 1.9x (LEARNINGS says "roughly half", which is right).
      spec:5359 gate-3 row "4" copies — the gate report names five sites and its own
      "Next:" line says "the five 'six' sites".
B5. No micro-spec. docs/pending/ has nothing for this item and §4.54 first appears in
    2d1f6ed, so no proposal was written or folded. The 2026-11-30 waiver covers the defect
    a QA gate named; this commit is a new declaration format + new test file + new rule,
    which the waiver's scope clause excludes.

Also: the check cannot run without .git. A `git archive HEAD` copy (the method the §4.53
gates used) fails 5 of 28 at the control with "fatal: not a git repository" from
`git ls-files`, so "six mutations, each on a copy outside the repo, control green" is only
reproducible in a copy that keeps .git.

Do not take up a further item on the strength of §4.54. Fix B1-B4, add the missing
micro-spec or state why the mechanism is inside the waiver, and re-gate.
```

---

## Evidence (commands run in this gate)

| # | Command | Result |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD` | one commit, `2d1f6ed` |
| 2 | `git diff --stat origin/main..HEAD` | 10 files, +679/−33; no `api/`, no `frontend/` |
| 3 | `git diff origin/main..HEAD -- api/ frontend/` | empty |
| 4 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **7006 passed, 3 skipped, 2 deselected, 254.92 s** |
| 5 | `pytest tests/test_measured_figures_have_one_home.py -q` | **28 passed** |
| 6 | `pytest tests/test_image_head_pass_keeps_its_partials.py --collect-only -q` | **15 tests collected** |
| 7 | import the three constants | `_HEAD_BUDGET_S 2.0`, `_HANG_S 30`, `_PRODUCTION_DEFAULT_S 10.0` — match the declaration |
| 8 | duplication re-measure at `7b5568c`, method as declared | **11 figures / 33 pairs / 55 occurrences / 3 on all four** = exactly `slowest-pass-ms`, `dependent-tests`, `runtime-before-s` |
| 9 | M1: reinstate `22.7 s` in LEARNINGS.md (copy) | **2 failed** — `test_no_governed_file_states_a_superseded_value[runtime-at-production-s]` + copy-key test |
| 10 | M2: remove one `M:image-head/runtime-s` marker (copy) | **1 failed** — `test_a_copy_outside_the_canonical_section_carries_its_key` |
| 11 | M3: `_HEAD_BUDGET_S = 2.5` (copy) | **1 failed** — `test_a_declared_code_figure_matches_the_code[budget-s]` |
| 12 | M4: break §4.53 canonical `start` anchor (copy) | **13 failed**, exactly as §4.54 states |
| 13 | M5: delete `42.8 s` from the canonical section (copy) | `test_a_declared_figure_appears_in_its_canonical_section[runtime-at-production-s]` red |
| 14 | M6: empty a declaration's figures (copy) | 4.54 emptied → `test_every_marker_names_a_declared_figure` + code test red; `test_the_declaration_parses` stays green because 11 figures ≥ the floor of 10 |
| 15 | control on `git archive HEAD` copy (no `.git`) | **5 failed, 23 passed** — `git ls-files` → `fatal: not a git repository` |
| 16 | control on the same copy after `git init` | 28 passed |
| 17 | D1: delete `docs/measurements/4.54-measured-figures-one-home.yml` (copy) | **21 passed, 0 failed** |
| 18 | D2: remove the `PLAN-V4.0.md` copy region from the 4.53 declaration (copy) | **28 passed** |
| 19 | W1: insert `reddened six\ntests` and `22.7\ns` into LEARNINGS.md (copy) | **28 passed** |
| 20 | static scan of added lines (`secret/token/key/os.system/shell=True/eval/exec/pickle/SQL f-string`) | no hits |
| 21 | `grep -rn "nine figures\|five surfaces"` across tracked text | two live copies (B1) |

All twenty-one rows are from runs in this gate. Mutations and deletions were performed only
on `git archive HEAD` copies under `/Users/davemini/.hermes/cache/scratch/`; the repo working
tree was never touched (`git status --short` empty before and after).

---

## Blocking findings

### B1 — the retracted figure is republished twice, once in the guard's own file

§4.54 corrects a draft that said "9 figures in 33 copies, 7 of the 9 appearing in four or
five places" and records in `docs/measurements/4.54-measured-figures-one-home.yml` that the
9 and the 7 "were not reproducible". The commit then writes the retracted figure into two
new files:

- `tests/test_measured_figures_have_one_home.py:8` — "For item §4.53 that was **nine figures
  in 33 copies across five surfaces**". This is new text in a tracked `.py`, i.e. a governed
  file, and it is the file that implements the rule.
- `docs/measurements/4.53-image-head-budget.yml:4` — "written out in prose in **five
  documents, 33 copies of nine figures**". New text in the file the item calls the figure's
  single home.

The check does not see either, for two independent reasons:

1. The declared `superseded` string is the digit form `"9 figures in 33 copies"`; both copies
   use the word form ("nine figures").
2. Both are wrapped, so even the digit form would not match as a substring ("33\ncopies",
   "nine\nfigures").

The result is three mutually inconsistent statements of one quantity in the commit, with the
two newest in the two files a reader is most likely to open first: spec §4.54 and
PLAN-V4.0.md say 11 figures on four surfaces; the declaration's header and the test's
docstring say nine figures across five. That is the defect class this item exists to close,
committed by the item, in the file that enforces it.

The docstring also asserts "Those stale spellings are deliberately not quoted anywhere in
this file" (line 16) and "writing one into this docstring would make the check fail on its own
documentation" (lines 17-19). Both are false as written: the file quotes a stale figure as
current fact and the check passes.

### B2 — the repo-wide scan is evaded by a line wrap

`test_no_governed_file_states_a_superseded_value` does `if sup in text` over the raw file
bytes. Markdown wraps at ~88 characters by default, so any multi-word superseded phrase can
be split by a newline and escape; so can any value whose unit is separated from its number.
Demonstrated in a copy (row 19): adding

```
- **2099-01-01 — probe entry.** The 120 ms stall reddened six
tests on the pre-change file, and 22.7
s at the production budget.
```

to `LEARNINGS.md` — a governed file — leaves all 28 tests green. This is the one check the
spec describes as impossible to evade ("its strings are specific enough to mean one thing,
and which is how an *unmarked* stale copy is caught"). It is specific enough to mean one
thing only while it is not wrapped.

### B3 — coverage can be deleted, and nothing reddens

The set of figures and copy regions is declared by the same artifact it guards, and nothing
asserts that the set stays:

- Delete `docs/measurements/4.54-measured-figures-one-home.yml` outright: **21 passed, 0
  failed**. Five declared figures, their superseded scans and the only copy region covering
  the §4.54 PLAN-V4 row disappear; the spec and that row still state the figures, and their
  now-unscanned markers remain in the document.
- Remove the `PLAN-V4.0.md` entry from the 4.53 declaration's `copies`: **28 passed**. Every
  marker in that row stops being checked the moment the region is dropped.

`test_the_declaration_parses`'s floor (`len(figures) >= 10`) is a floor on the total across
all declaration files, so it only catches the loss of the 4.53 set. There is no equivalent
assertion that a declared item keeps its declaration, or that a copy region keeps its entry —
which is the "passes because it found nothing to look at" shape, reachable by an ordinary
future edit during a retrofit.

### B4 — five prose/figure mismatches

| Where | Says | Measurement |
|---|---|---|
| `docs/functional-specification.md:5341-5344` | "11 figures were restated **outside their canonical section**, stated 33 times between them in 55 occurrences" | the declared method counts the canonical section among the four surfaces; 33 pairs and 55 occurrences include 21 canonical occurrences. Outside the canonical section: **22 pairs / 34 occurrences** |
| `docs/functional-specification.md:5436` | "**Two** of its checks are parametrized" | three are (`test_a_declared_figure_appears…`, `test_no_governed_file_states…`, `test_a_declared_code_figure_matches…`) |
| `TODO.md:585-586` | "for the items that have a `docs/measurements/*.yml` declaration, **which today is §4.53 alone**" | two declarations exist; the document is indented two lines above by the §4.54 declaration |
| `PLAN-V4.0.md:167` | "a timing published as one figure when the real one was **four times larger**" | 42.73 s against 22.7 s = **1.9×**. `LEARNINGS.md` says "roughly half its real value", which agrees with the figures; the two documents disagree with each other |
| `docs/functional-specification.md:5359` | gate 3: "a dependency-set count that belonged to a superseded draft \| **4**" copies | the gate report names **five sites** (`test:127`, `test:343`, `test:97`, `§4.53:5282`, `LEARNINGS:337`) and its own next step says "the five 'six' sites" |

The first is the same defect gate 2 caught about §4.53 — a number that is right, attached to
a description of what it counts that is wrong. The third and fourth are the "one figure, two
documents, two values" shape the whole item is about, and neither is covered by any
declaration.

### B5 — no micro-spec

`git log -- docs/pending` shows no proposal for this item; `grep -rl "measurements/" docs/pending/`
finds nothing; §4.54 first appears in `2d1f6ed`, so no pending file was created, folded and
deleted. CLAUDE.md requires a targeted micro-spec in `docs/pending/` and an explicit approval
before implementation for "any new feature, enhancement, or bug fix". The 2026-11-30 waiver
covers "a fix for a defect an external QA gate has already reported", with the scope clause
that "a change in behaviour the gate did not ask for needs a micro-spec and approval like
anything else". The three §4.53 gates named wrong values and asked for prose corrections; none
asked for a declaration format, a new test file, or a repo-wide scan. If the mechanism was
approved in conversation, that approval is not recorded anywhere in the repo, and the fold
step has nowhere to fold it.

---

## Non-blocking observations

- **The check needs a `.git` directory.** `_governed_files` shells out to `git ls-files` with
  `check=True`, so an export or a `git archive` copy fails 5 of 28 at the control. It fails
  loudly rather than silently, which is the right direction, but the commit's mutation
  protocol ("each on a copy outside the repo") is only reproducible in a copy that keeps
  `.git`. Worth a one-line note either in the `how` of the mutation rows or in the docstring's
  "how to re-run this" section.
- **`CLAUDE.md` states a stronger rule than the mechanism enforces.** The bullet says a figure
  is "declared once …, stated once in its canonical section …, and anywhere else carries its
  key". "Anywhere else" is enforced only inside the declared copy regions; B1 is a live
  counterexample in a tracked `.py` outside every region. Either the rule should say "in the
  documents that describe the item, declared in `copies:`", or the presence check should run
  over the governed set. As written, an agent following the rulebook will believe an unmarked
  copy anywhere is caught. It is not.
- **The `docs/measurements/` exemption is necessary but hides a contradiction.** The
  declaration must be able to state superseded values, so exempting it is right on its face;
  but it is also why the 4.53 header can say "nine figures / five documents" while the 4.54
  declaration says eleven / four, in the two files a reader treats as the source of truth.
  A cheap guard would be a test that every declaration's prose integers are declared figures,
  or at minimum that the header does not restate a count.
- **`docs/cycles/`, `docs/pending/`, `docs/legacy_changelog.md` exemptions are defensible.**
  They are dated records; the gate reports quote the wrong values as findings, and correcting
  them would falsify the record. No pending file currently carries a live copy (checked).
- **M6's row is imprecise.** "the declaration emptied → `test_the_declaration_parses`" holds
  only for the 4.53 declaration, whose removal drops the total under the floor of 10. Emptying
  the 4.54 declaration instead reddens `test_every_marker_names_a_declared_figure`, because
  its markers become strays. The guard family catches both; the row names one.
- **Two of the sixteen declared figures occur in no copy at all** (`image-head/hang-s`,
  `one-home/anchor-break-red`), so the copy-key check is vacuous for them. Legitimate — both
  are stated only in their canonical section — but it means "every figure's copies are
  checked" is true of 14 of 16.
- **Timings are declared, not re-measured, by design**, and §4.54 says so. I did not
  re-measure 3.5/33 ms, 10.7/3.1 s or 42.8 s; the arithmetic is consistent (4 × 10 s + overhead
  ≈ 42.8 s) and the code constants they bound do match. Gate 2 measured 42.73 s at the
  production budget, which agrees with 42.8 to the rounding.
- **Nothing in the frontend or `api/` changed**, so `npx vitest` and `eslint` were not run;
  there is no changed JS/JSX file for either to cover.

---

## State

- Repo working tree unchanged by this gate (`git status --short` empty throughout); all
  mutation and deletion probes ran on `git archive HEAD` copies in
  `/Users/davemini/.hermes/cache/scratch/gate_copy*`.
- Unpushed: `2d1f6ed` only.
- The mechanism is sound where it looks. The three defects that matter — a wrapped superseded
  phrase, a deletable declaration, and a retracted figure in the guard's own docstring — are
  all in the "cannot see it" half, which is the half §4.54 exists to close.
