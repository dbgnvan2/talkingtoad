# Robots-rule cap + report discovery lines — QA gate 24, `origin/main..HEAD` (8 commits)

**Range:** `origin/main` (`7571b20`) .. `HEAD` (`bd11eeb`) — `ee758ef`, `bd40e02`,
`ec0c45f`, `93c62f2`, `72dad07`, `c79cd8c`, `17c234b`, `bd11eeb`.
**HEAD:** `bd11eeb`. **Base:** `origin/main` = `7571b20`.
**Reviewer:** external QA gate. Read-only on the live tree: no
`stash`/`reset`/`checkout`/`restore`/`clean`/`worktree`, no tracked file written.
Every mutant was built in a `git archive HEAD | tar -x` copy under
`~/.hermes/cache/scratch/gate24/`, each anchor asserted to occur exactly once and
each mutant asserted to differ from the source before it ran. The tree was clean
before the review; afterwards the only change is this untracked report.

**Verdict: REJECTED — one blocking finding, and it is a claim, not code. The
shipped code, the suite, all eight §4.50 mutant figures and every count in the
range are verified. Gate 23's B1 is properly applied. Gate 23's B2 is closed over
five of the six states these two facts can be in, and the sixth — one fact
measured, the other not — is produced by `/scan-page`; a plausible mutation that
turns it into "XML sitemap: not found" passes all 12 tests.**

This is the fourth round on the same batch, and the fourth rejection on a
published claim. The pattern is unchanged: the code is right, the numbers are
right, and the sentence describing the oracle's coverage is wider than what the
oracle measures. This round's sentence is *"across the states these two facts can
take"* — repeated in six places across three files — and a state the store
produces is not among the five rendered.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED — one finding, on a claim. Code, suite, all eight §4.50
         figures and every count are APPROVED. Gate 23 B1 is fixed and verified.
         Gate 23 B2 is closed over five of the six states the summary can be in;
         the sixth is produced by /scan-page and a passing mutant exploits it.

Range:    origin/main 7571b20..HEAD bd11eeb (8 commits)
Suite:    6731 passed, 3 skipped, 2 deselected, 22 warnings, EXIT 0 — run twice
          (377.83s and 454.42s), both green; no regex-performance flake.
Frontend: 55 files / 427 tests passed, EXIT 0 (no frontend file in the range)
Figures:  all eight §4.50 rows reproduce exactly at the 12-test scope:
          M1 truthiness 7, M2 wrapper-guarded 3, M3 collapsed 2, M4 third line 5,
          M5 duplicated 3, M6 punctuated 5, M7 "present" 5, M8 state-conditional 2
          — and each red set is the one the spec describes.
B1 (gate 23) APPLIED: the sentence "caught by exactly one test" is gone, and the
          collapsed-loop row is now two tests, as measured.
B2 (gate 23) PARTIAL: the bullet-list oracle defeats all three of gate 23's
          escapes and duplication. It is not closed over "the states these two
          facts can take".

B1 (THIS GATE) — the sixth state.
  Measured: a /scan-page job has robots_txt_found set and sitemap_found NULL.
  Real store, no crawl: robots_txt {'found': True, 'rules': [...]},
  sitemap {'found': None, 'url': None, 'url_count': 0}.
  The test's five states are (True,True), (False,False), (True,False),
  (None,None), (absent,absent). (True,None) and (None,True) are missing.
  Mutant: when either fact is measured, emit both lines from one loop, treating
  the unmeasured one as "not found" (code below). It passes 12/12 and the PDF
  then states "XML sitemap: not found" about a single-page scan that never
  looked — the P31 false negative §4.50 exists to prevent.

REQUIRED BEFORE RE-GATE
  Either (a) add the missing states to _STATES —
      ("robots-only",  {"found": True,  "rules": []},
       {"found": None, "url": None, "url_count": 0}, ["robots.txt: found"]),
      ("sitemap-only", {"found": None, "rules": []},
       {"found": True, "url": "https://e.test/s.xml", "url_count": 3},
       ["XML sitemap: found"]),
    measured here: base green at 14, the mutant red in both new cases — and
    re-measure every figure at the new scope. Adding those two states moves the
    eight rows to 9, 5, 4, 7, 5, 7, 7, 3 of 14 (measured here; re-verify if you
    shape the state set differently, e.g. one state only = 13), or
  (b) narrow every closure sentence to the five rendered states and record the
      /scan-page state in TODO.md as a coverage gap. Do not leave
      "every state the store can produce" standing.

NEXT: do not take up a new item until this is re-gated. No pending spec is open
in this batch; nothing here is awaiting approval. Code is approved and need not
be touched.
```

---

## Evidence (every row from this gate's own runs)

| # | Check | Command | Result |
|---|---|---|---|
| 1 | Tree clean, scope | `git status --porcelain`, `git log origin/main..HEAD --oneline` | 0 modified; 8 commits `ee758ef..bd11eeb`, base `7571b20` |
| 2 | Diff shape | `git diff --stat ee758ef..HEAD` | 10 files, +1672/−35; code change is the 26-line caveats hunk plus docs and one test file |
| 3 | Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6731 passed, 3 skipped, 2 deselected, 22 warnings, EXIT 0**, run twice (377.83s, 454.42s) — matches the claim exactly; both green, no flake |
| 4 | Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed** |
| 5 | Lint | — | no `.jsx`/`.js` file in the range; nothing to lint |
| 6 | Static scan, added lines | `git diff ee758ef..HEAD \| grep '+'` over 1672 added lines: `os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, `subprocess`, `AKIA`/`sk-`, private keys, f-string SQL | no matches in code (the two hits are gate-report prose quoting the pattern) |
| 7 | Registry / catalogue parity | `git diff --stat ee758ef..HEAD -- docs/issue-codes.md api/crawler/checkers/registry.py frontend/src/data/issueHelp.js` | empty — no issue code added, no parity surface touched |
| 8 | P31 count (24) | `grep -o P31` per file | spec 14 + `crawl.py` 6 + `report_generator.py` 4 = **24**, as published |
| 9 | TODO adjacent count (42) | `awk` over the "Adjacent" section | **42** items under the heading that says 42 |
| 10 | Test count claim | base copy, `pytest tests/test_report_discovery_lines_are_true.py` | **12 passed**, matching §4.50 and `LEARNINGS.md` |
| 11 | Micro-spec lifecycle | `git log --name-status ee758ef..HEAD -- docs/pending/` | `bd40e02` added `2026-12-01_report-discovery-truthiness.md`, `93c62f2` deleted it; §4.50 folded into the functional spec; `thresholds.md` unchanged (no numeric bound) |
| 12 | Completion-workflow docs | `git diff ee758ef..HEAD -- PLAN-V4.0.md CLAUDE.md TODO.md LEARNINGS.md` | V4 rows for §4.49 and §4.50 added; pattern range widened P1–P33; P33 fix-log entry present; four adjacent TODO items added |

### §4.50's eight mutant figures — every row reproduced

Built in `git archive HEAD` copies; each ran only
`tests/test_report_discovery_lines_are_true.py` at the 12-test scope.

| Mutation | Published | Measured | Red set |
|---|---|---|---|
| M1 original truthiness bug restored | 7 of 12 | **7** | neither, one-of-each, None-audit, empty-wrapper + the bullet cases for those three states |
| M2 field read, wrapper guarded | 3 of 12 | **3** | None-audit, empty-wrapper, bullet[not-measured] |
| M3 loop collapsed to the robots fact | 2 of 12 | **2** | one-of-each, bullet[one-of-each] |
| M4 third line `llms.txt: found` | 5 of 12 | **5** | all five bullet cases |
| M5 every discovery line twice | 3 of 12 | **3** | bullet[both-found], [neither-found], [one-of-each] |
| M6 punctuated third label | 5 of 12 | **5** | all five bullet cases |
| M7 third line `llms.txt: present` | 5 of 12 | **5** | all five bullet cases |
| M8 third line only when not measured | 2 of 12 | **2** | bullet[not-measured], [keys-absent] |

Every descriptive sentence attached to that table also holds: the two thinnest
rows are 2 each; the collapsed loop is caught by the per-state test written for
it *and* the bullet comparison in the same state; duplication and all three
third-label rows are red **only** in the bullet comparison; M8's red set is
exactly the two unmeasured states. Gate 23's B1 is closed, not relabelled.

---

## The blocking finding: the oracle is closed over five of the six states

### The state that is missing, measured through the real store

`_run_single_page_scan` (`api/routers/crawl.py:2725-2731`) writes
`robots_txt_found` and `robots_txt_rules` and **never touches the sitemap
columns**; `create_job` inserts neither. `get_summary` then maps the NULL column
to `None` (`api/services/sqlite_store.py:946-951`). Measured against a real
`SQLiteJobStore`, create + the scan-page update, no crawl:

```
robots_txt: {'found': True,  'rules': ['User-agent: *']}
sitemap   : {'found': None,  'url': None, 'url_count': 0}
```

`export_pdf_report` (`crawl.py:3384`) accepts any job and passes that summary
straight to `_render_caveats_section`. So (measured, not measured) is a state the
product produces and exports. The test's `_STATES` renders (True,True),
(False,False), (True,False), (None,None) and (absent,absent); (True,None) and
(None,True) are absent.

### The mutation that exploits it — 12 of 12 green

```python
_facts = [(_l, (_i or {}).get("found")) for _l, _i in
          (("robots.txt", summary.get("robots_txt")),
           ("XML sitemap", summary.get("sitemap")))]
if any(_f is not None for _l, _f in _facts):
    for _label, _found in _facts:
        covered.append(f"{_label}: {'found' if _found else 'not found'}")
```

It is not a contrived edit: it is the obvious refactor of "two labels, one
expression" into a list, and it reads exactly the field the fix reads. It renders
identically to HEAD in all five tested states — and in the state the store
produces for a single-page scan it is wrong:

```
HEAD,  (robots found, sitemap not measured):
  BLOCK: ... - robots.txt: found
  "XML sitemap:" occurrences in document: 0
MUTANT, same summary:
  BLOCK: ... - robots.txt: found - XML sitemap: not found
  "XML sitemap:" occurrences in document: 1
```

That is the P31 shape §4.50 was written against, one level out: a fact nobody
measured, reported to the reader as a negative finding about their own site, in
the chapter whose stated job is to say what was covered.

### The sentences it falsifies

Six copies, all wider than the measurement:

| File | Line | Sentence |
|---|---|---|
| `tests/test_report_discovery_lines_are_true.py` | 22 | "these tests set the keys explicitly in **every state the store can produce**" — false: the store produces (found, None) |
| same | 44-46 | "parametrised across **the states these two facts can take**" |
| same | 253-258 | "The oracle that is actually closed … in **any of the states these two facts can take**" |
| `docs/functional-specification.md` | 4816-4819 | "across the states these two facts can take (both found, neither, one of each, neither measured, both keys absent)" — presented as an exhaustive enumeration; it is five of six |
| `LEARNINGS.md` | 334 | "parametrised over **the five states these two facts can take**" |
| `LEARNINGS.md` | 335 | "across **every state the facts can take**" |

This is the same overclaim shape for the third round running, and the repo has
already written the lesson down twice: an oracle that enumerates is only as
closed as its enumeration. The enumeration here is of *joint* states; the product
writes the two columns on different paths, so the joint grid has holes.

### The fix, verified rather than proposed

Adding the two missing states — `robots-only` and `sitemap-only`, expected
bullets `_FIXED + ["robots.txt: found"]` and `_FIXED + ["XML sitemap: found"]` —
was applied in a copy:

- base (HEAD) at the 14-test scope: **14 passed**;
- the mutant above: **2 failed** — `bullet[robots-only]`, `bullet[sitemap-only]`.

The same copy re-measured the eight published rows at the new 14-test scope:
**9, 5, 4, 7, 5, 7, 7, 3** (M1 now also red in both new states; M2 and M3 red in
both; M8 red in `robots-only`). Those figures are *this gate's* measurement of
*this* patch. If the state set is shaped differently — one state instead of two,
or different expected tails — the denominators change again and the rows must be
re-measured at that scope, not relabelled. That is the exact error gate 22
rejected.

Alternative (b) — narrowing the six sentences to the five rendered states and
recording the `/scan-page` state in TODO.md — is acceptable to this gate, and is
smaller. What is not acceptable is leaving "every state the store can produce"
standing while the store produces another one.

---

## Non-blocking observations

- **N1. The set-based tests still do real work and should not be mistaken for
  redundant.** The six per-state tests kept from earlier revisions are
  whole-document; they are what caught two of this gate's own probes (an extra
  claim printed above the block heading, 5 red; and a claim laundered onto a
  `Crawl date` bullet, 10 red) that the new bullet oracle cannot see, because its
  window starts at the heading and its `_VOLATILE` mapping reduces a
  `Crawl date` bullet to its label. Deleting them when the bullet oracle lands
  would widen the hole.
- **N2. `_VOLATILE` is a narrow waiver worth stating in the test.** A bullet
  labelled `Crawl date` or `Scoring model` passes on its label alone, so any text
  after that label is invisible to the oracle. Fine for a date; it means those
  two bullets are the block's only unverified values, and the docstring does not
  say so.
- **N3. The " - " assumption is load-bearing and documented.** A bullet value
  containing " - " splits into two elements. A mutant merging both discovery
  lines into one bullet passes (same claims, same set) — harmless today, but it
  means one bullet can count as two. Stating the assumption is the right
  treatment; no change needed.
- **N4. The range commits three gate reports** — gate 21
  (`2026-12-01_robots-cap-qa-gate.md`), gate 22 (`…-gate22-qa-gate.md`) and gate
  23 (`2026-12-02_robots-cap-gate23-qa-gate.md`). Each was committed by the
  *next* cycle commit, which is how a rejected gate's report reaches the tree at
  all. Consistent with the workflow; noted only so the file-count in
  `git diff --stat` is not read as report inflation.
- **N5. Eight commits remain unpushed on `main`**, including code and both folds.
  The standing rule is a push after each item. State only — the gate does not
  push.
- **N6. Commit identity is the placeholder `Your Name <you@example.com>`** on all
  8 commits. It is shared by 300 of the repo's 562 commits — pre-existing and
  outside this cycle, but it means the batch cannot be attributed from `git log`.
- **N7. `tests/test_regex_performance.py`'s 400000-token wall-clock case did not
  flake here.** Clean run, 377.83s, exit 0; mutant work was started only after
  the suite finished. `api/crawler/parser.py` is unchanged in the range
  (`git diff --stat ee758ef..HEAD` lists no such file), so the load explanation in
  gates 22/23 is consistent with the evidence.

---

## What the two re-gate commits were asked to fix

| Finding | State at `bd11eeb` | Verified |
|---|---|---|
| Gate 23 B1 — §4.50's figures were relabelled, not re-measured | table re-measured at the 12-test scope; "caught by exactly one test" removed | ✅ all eight rows reproduce exactly (table above), including the 2-test collapsed-loop row |
| Gate 23 B2 — the seventh test claimed closure over "any label" | replaced by the bullet-list oracle, parametrised over five states | ⚠️ defeats all three gate-23 escapes and duplication; not closed over the sixth state — **B1 of this gate** |
| Gate 23 N1-N4 | P31 count 24, TODO 42, test count 12, spec wording | ✅ all reproduce |
| Gate 22 N5 | — | still 8 unpushed (N5 above) |

## State

- Live tree: clean before and after; this file is the only addition.
- Scratch (not tracked, safe to delete): `~/.hermes/cache/scratch/gate24/`
  (`base`, `mut_*`, `fix_*`, `r14_*`, `harness.py`, `probe.py`,
  `probe_store.py`, `remeasure14.py`, logs).
- Nothing was implemented, committed, pushed or approved by this gate.
- The code is approved and unchanged by this finding. What is rejected is the
  sentence that says the oracle cannot miss a state, and the state it misses.
