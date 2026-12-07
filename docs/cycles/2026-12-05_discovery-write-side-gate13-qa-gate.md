# QA gate 13 — §4.52 discovery write-side (tri-state)

**Date:** 2026-12-07
**Range:** `origin/main..HEAD` — `716b445` (fix) + `3e76223` (twelve gate reports)
**Reader:** external gate, fresh context, read-only git. No working-tree mutation; no stash/checkout/restore/reset/clean/worktree. Pre-fix copies built with `git archive | tar -x` outside the repo.

---

## Verdict

```
REJECTED — code APPROVED (unchanged for the thirteenth reading), one blocking prose finding.

Range: origin/main..HEAD = 716b445 (fix) + 3e76223 (docs/cycles, 12 reports).
Backend 6971 passed / 3 skipped / 2 deselected (250.42s) — matches the published figure.
Frontend 437 passed / 56 files — matches the published figure.
git diff dd533a6 HEAD -- api/ : empty.  git diff backup-gate38 HEAD -- api/ : empty.
git diff backup-gate38 HEAD -- tests/ : one docstring line (gate 4's O1). Static scan: clean.

B1. Commit 716b445's LEARNINGS paragraph: "'exactly these forms' naming two where the
    docstring has always named three." The docstring did not always name three. The file
    was created at 3edbbcf with no scope sentence naming any of the forms; the three
    ("N cases", "N red", line ranges) first appear at 833ca05, in the sentence "It does
    not extend to the document's other integers". LEARNINGS.md:336 already carries the
    correct scoped clause — "has named three since `833ca05`" — and gate 4 measured it
    ("3edbbcf has no scope sentence"). The true narrower claim is "no revision named two",
    which is what LEARNINGS says; "always named three" is false for one of the four
    revisions of that docstring. This is the same sentence gate 4 rejected in LEARNINGS,
    with the wide form surviving in the message.

Non-blocking, named: (O1) 3e76223's "any count is wrong by one as soon as it is written" —
the count is 12 and right at this commit, wrong only once gate 13 lands. (O2) "in every
round of this batch, a sentence written about the previous round's findings was rejected by
the next gate" is true only while the next gate rejects; an approving gate 13 would falsify
it. (O3) the merged flake entry counts "three mocked HEAD requests" where the fixture
registers four (three FAST + SLOW); pre-existing text, and the three are the asserted sizes.

Everything else in both messages reproduces: 27 collected (14+4+6+2+1); pre-fix 21 failed /
6 passed with exactly the five guards plus the membership pin; the 24-case pre-fix run is
19/5 as LEARNINGS says; seam B 26/10/23/3 with old 959-1127 byte-identical to new 991-1159;
TODO adjacent heading 48 = 48 bullets; all four published line numbers for the integers
entry were false at the revisions that carried them; gates 7-10 each did say the flake is
out of this batch's reach.

Do not take up docs/pending/2026-12-07_image-head-healthy-run-budget.md — unapproved,
unimplemented, not part of this batch.
```

---

## Evidence

| # | Command | Output |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD` | 2 commits: `3e76223`, `716b445` |
| 2 | `git status --porcelain` | one untracked file, `docs/pending/2026-12-07_image-head-healthy-run-budget.md` |
| 3 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | `6971 passed, 3 skipped, 2 deselected, 22 warnings in 250.42s` — flake did not fire in this run |
| 4 | `cd frontend && npx vitest run` | `Tests 437 passed (437)`, `Test Files 56 passed (56)` |
| 5 | `pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | 27 collected |
| 6 | `pytest tests/test_spec_test_counts_are_real.py --collect-only -q` (HEAD / `origin/main`) | 20 / 19 — "one more claim than before" holds |
| 7 | pre-fix probe: `git archive origin/main` + `_ABSENT_STATUSES` declared, HEAD's test file | `21 failed, 6 passed`; the 6 are parsed-200, 404, 410, parsed sitemap, reached-and-absent, membership pin — exactly as published |
| 8 | same probe with `dd533a6`'s (24-case) test file | `19 failed, 5 passed` — LEARNINGS' "re-measured at 19 failed / 5 passed" holds for the 24-case version |
| 9 | `./venv/bin/python tests/tools/measure_seams.py` | seam A 14/8/4/10, seam B 26/10/23/3 — identical to the published rows |
| 10 | `git show origin/main:api/crawler/engine.py \| sed -n '959,1127p'` vs `sed -n '991,1159p'` (HEAD) | `diff -q` clean; 169 lines each; UTF-8 unchanged |
| 11 | `git diff dd533a6 HEAD -- api/ \| wc -l` / `git diff backup-gate38 HEAD -- api/ \| wc -l` | 0 / 0 |
| 12 | `git diff backup-gate38 HEAD -- tests/` | one line: "One case per row" → "At least one case per row" (gate 4's O1) |
| 13 | `grep` in all 12 gate files for a verdict line | 12/12 read "code APPROVED" |
| 14 | ancestry of the 13 revision SHAs the reports cite (`dd533a6`, `44b906e`, `c7ab62b`, `e664f84`, `5a8e29d`, `91176e1`, `c177cfb`, `c89e57c`, `bb642ed`, `805fc9a`, `9c212d9`, `a01c471`, `b5b22d3`) | none is an ancestor of HEAD — every gate did read a rewritten revision; `backup-gate38` = `1eef608`, gate 2's tip |
| 15 | `grep -n "Preflight(" --include=*.py` | one construction site, `engine.py:831`, and it assigns both fields |
| 16 | `grep -rn "RobotsData("` api/ · tests/ | 4 · 11 — matches the AST test's comment |
| 17 | `parser.py:328`, `crawl.py:937`, `crawl.py:2581`, `sqlite_store.py:197/199`, `:2250-2255`, `registry.py:242` | `page_url = result.final_url or result.url`; `sitemap_found=result.sitemap_found`; `robots_found = None` on /scan-page; both columns `INTEGER`, no default; read path preserves three states; `SITEMAP_MISSING (2, 2)` |
| 18 | `git grep`-style count of the TODO adjacent section | heading `(48)`, 48 checkbox bullets |
| 19 | `git show 6afa470:TODO.md \| sed -n '580p'`, same at `c89e57c`, `bb642ed` | line 580 is the flake adjacent at all three; the integers entry sits at 599 / 602 / 605 — "all four line numbers were false" holds |
| 20 | `git show origin/main:tests/test_image_head_pass_keeps_its_partials.py` vs HEAD | byte-identical; `_IMAGE_HEAD_BUDGET_S = 0.1` set by the `autouse` fixture at :89-93; test at :186; new test file never references the constant |
| 21 | gates 7, 8, 9, 10 | each states the batch cannot reach the flake (7 "This batch cannot cause it", 8/9/10 "PASS — byte-identical to origin/main") |
| 22 | `git diff origin/main..HEAD -- api/ tests/ \| grep '^+'` for `os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, secrets | no hits |
| 23 | eslint | no JS/JSX file is in the range; nothing to lint (the frontend figure is a re-run of an untouched tree) |

---

## B1 — the message's universal about the guard's docstring is false at one revision

Commit `716b445`, LEARNINGS paragraph:

> An enumeration short the day it was written: "one case per row" when the SSRF row had
> never had one, and "exactly these forms" naming two where **the docstring has always
> named three**.

The docstring is the module docstring of `tests/test_spec_test_counts_are_real.py`. Its
revisions:

| Revision | What it says about the other integer forms |
|---|---|
| `3edbbcf` (creates the file) | nothing — "a published integer is either measured by a test or it is not published". `grep "N red"` → 0 hits |
| `833ca05` | first adds "It does not extend to the document's other integers -- \"N cases\", \"N red\", line ranges" |
| `e5f8195`, HEAD | same sentence |

So the docstring has named three **since `833ca05`**, and named none before it. "Always"
counts the file's first revision and fails.

Why this is the finding and not a nit:

- The batch already measured it. Gate 4's evidence: "docstring names **three** forms — 'N
  cases', 'N red', line ranges — first appearing at `833ca05`; `3edbbcf` has no scope
  sentence. **No revision named two.**" The true narrow claim is "no revision named two",
  not "always named three".
- The sibling copy is right. `LEARNINGS.md:336` says "has named three **since `833ca05`**".
  The message and LEARNINGS state one claim in two scopes, and only the message is wrong —
  the fourth round of the shape this batch keeps producing (gate 12's B1: "the spec and
  LEARNINGS already carried the correct clause; this was the third copy of that sentence
  shape and the only one still wrong").
- It is the same sentence gate 4 rejected. Gate 4's B1 blocked because "'exactly these
  forms' was false on arrival"; the remedy narrowed it in LEARNINGS and left the message
  wide.

Checked for other copies: the spec does not carry the claim (`grep "named three"` in
`docs/functional-specification.md` → no hits); TODO.md does not; PLAN-V4.0.md does not. The
message is the only remaining false copy, which is why the fix is one clause.

Suggested fix (one clause, no restructuring): "…naming two where the docstring has named
three since `833ca05` and never named two."

---

## The four questions

**Is every claim in both messages true at this commit?** No — one is false (B1). The rest of
the load-bearing set reproduces: the 27/14+4+6+2+1 breakdown, the 21/6 pre-fix split with
exactly the five guards plus the membership pin, the 19/5 re-measurement of the 24-case
version, the seam figures and the byte-identical region, both empty `api/` diffs, the single
`tests/` docstring line, the twelve "code APPROVED" verdicts, the 48 bullets, the four false
line numbers, the four `RobotsData` sites and eleven in tests, and both suite figures (6971
and 437/56) which I reproduced.

**Is the folded flake entry right?** Yes, on both halves, with one carried-forward mismatch.
The 2026-11-30 text is untouched by the diff (the hunk is pure addition after "The suite is
otherwise green at 6,506 passed across three consecutive runs"; the heading moves 44 → 48
for the four new bullets). The 2026-12-07 sample adds no contradiction: "seventh, ninth and
tenth full-suite runs" / "3 of 10" is the figure gate 9 pinned; `[None, None, None]` is what
`_sizes()` returns for the three FAST urls on budget expiry; the 15 isolated / 20 contention
/ 8 ordered runs appear nowhere else, so "the run-by-run figures live there" holds; "gates 7
to 10 … said so independently" is true of all four. The mismatch: the 11-30 half says "if
three mocked HEAD requests take longer than 100 ms", the fixture registers **four** HEADs
(three FAST plus SLOW) and gate 7 counts four. The three are the asserted sizes, so the
sentence is defensible as written but now sits beside a correctly-counted "four" in the
report. Pre-existing, not introduced by the merge; worth a word ("the three whose sizes the
run asserts") next time the entry is edited.

**Is any remaining figure or enumeration one that a suite run, another neighbouring record,
or this report would falsify?** Two, both named above and both in `3e76223`:

- *"in every round of this batch, a sentence written about the previous round's findings was
  rejected by the next gate"* — a self-supplying universal. It is true at HEAD only because
  gate 13 rejects; an approving gate 13 makes the last round a counterexample. Gate 12's O5
  said this and suggested anchoring it to gate names; the sentence still stands unchanged.
  My rejection keeps it true for one more round, which is exactly the structure O5 named.
- *"… so any count is wrong by one as soon as it is written"* — the count is 12 and correct
  at this commit; it is wrong by one after gate 13 writes, not "as soon as it is written".
  The decision (publish no count) is right; the reason is a gate early.

The suite figures are not falsified by this run: 6971 / 3 / 2 and 437 / 56 both reproduce
exactly, and the image-HEAD flake did not fire.

**Did either fix introduce a new wrong claim while correcting the old one, and is a sibling
copy still standing?** Yes, and it is B1: the B1-fix from gate 12 (the health-score
condition) is correct in all three copies — the message now states "only where the start URL
is itself among the crawled pages", the spec's Limits section and `LEARNINGS.md:330` carry
the same clause, and the PLAN-V4 row carries no health-score claim at all, so there is no
fourth copy. The new false claim is in the *same paragraph*, one sentence later, about a
different subject: the "always" that LEARNINGS scopes to `833ca05`.

---

## Workflow compliance

- Micro-spec: folded into `docs/functional-specification.md` §4.52 and deleted; `ls docs/pending/` shows only the untracked, unapproved image-HEAD spec.
- Thresholds: one row added for `_ABSENT_STATUSES` with the "no env override" rationale — a new numeric bound was introduced, so this is required, not optional.
- Issue codes: no registry change; `SITEMAP_MISSING` keeps `(2, 2)`; parity tests are in the green suite.
- LEARNINGS and TODO updated in the same commit; no `api/` mutation after the first reading.
- WP safety, GUI structure, SSRF guard: untouched by the range.
- CI guards (`test_declared_environment`, `test_spec_test_counts_are_real`, endpoint coverage) are inside the 6971.

## State

Code: approved, unchanged through thirteen readings. Prose: one clause in `716b445`'s
message. Because that commit's message is the batch's permanent record and the sibling copy
in LEARNINGS is already correct, this is a one-line amend, not a re-gate of the code. Nothing
was mutated in the tree; this file is the only write.
