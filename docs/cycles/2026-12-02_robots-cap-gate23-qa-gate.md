# Robots-rule cap + report discovery lines — QA gate 23, `origin/main..HEAD` (6 commits)

**Range:** `7571b20..HEAD` — `ee758ef` (delete the cap, 8 tests), `bd40e02` (fold
the cap decision; spec the PDF truthiness defect), `ec0c45f` (gate-21 report and
its B1/B2 corrections), `93c62f2` (implement §4.50, 6 tests, P33), `72dad07`
(gate-22 report), `c79cd8c` (the seventh test, §4.50's re-measured table, N1-N3).
**HEAD:** `c79cd8c`. **Base:** `origin/main` = `7571b20`.
**Reviewer:** external QA gate. Read-only on the live tree: no
`stash`/`reset`/`checkout`/`restore`/`clean`/`worktree`, no tracked file written.
Every mutant was built in a `git archive HEAD | tar -x` copy under
`~/.hermes/cache/scratch/gate23/` (base + one copy per mutant), each anchor
asserted to occur exactly once and each mutant asserted to differ from the
source before it ran. The tree was clean before the review; afterwards the only
change is this untracked report.

**Verdict: REJECTED — the code, the suite, every §4.49 figure and every count
are verified. §4.50's table is not re-measured and its seventh test is not
closed the way two documents say it is.**

This is the re-gate after gate 22's rejection. Five of the six findings are
genuinely taken up and verified here: B1's "Four mutations" is now "Five" with
five rows and no commentary row; N1's "sixteen further sites" is replaced by a
reproducible measurement; N2 is recorded with an accurate description of the
panel's branches; N3 states the fix is forward-only; N4's commit message stands.
§4.49's six mutant figures all reproduce exactly, all eight tests, both parity
rows green as published, the vacuity guard among the six.

The rejection is on the one thing gate 22 rejected for, recurring in the same
section: **a published count that disagrees with the measurement it claims to
be.** §4.50 says its table was "re-measured at the new scope". Two of its five
rows are the old six-test numbers with `/6` changed to `/7` — measured, they are
5 of 7 and 2 of 7. The same two figures and the same "caught by exactly the test
written for it" sentence are in `LEARNINGS.md:334`. And the seventh test, whose
whole purpose is to close the class the six could not see, is closed over a
*phrase shape in one rendered state*, not over labels: three third-label mutants
pass all seven tests, while §4.50 and the test's own docstring say it "closes it
over any label".

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED — §4.50's mutant table is not re-measured (2 of 5 rows are the
         six-test figures relabelled) and the seventh test is not closed over
         "any label". Code, suite, §4.49 and every count are approved.

Range:    7571b20..HEAD (6 commits: ee758ef, bd40e02, ec0c45f, 93c62f2, 72dad07, c79cd8c)
Suite:    6726 passed, 3 skipped, 2 deselected, 22 warnings in 1444.41s, EXIT 0
          (collection 6729/6731 with 2 deselected; 6726 + 3 skipped reconciles).
          The FIRST run, made while this gate's own mutant harness was running in
          parallel, read 6725 passed / 1 failed / 3 skipped, EXIT 1 —
          test_regex_performance.py::TestEmailRegexPerformance::
          test_af12_long_unbroken_token_is_linear[400000], a wall-clock < 1.0 s
          assertion. It passes in 0.20 s in isolation (2 passed) and in the clean
          full run. Load artefact, caused by this gate, not by the cycle.
Frontend: 55 files / 427 tests passed, EXIT 0. No frontend file in the range.
Mutants:  4.49 — all six reproduce exactly, at the stated scope:
            M1 rescan cap restored             5/8
            M2 both implementations capped     4/8   (parity GREEN)
            M2b _preflight capped alone        2/8   (parity + "neither")
            M3 rescan filter keeps every line  6/8   (vacuity guard among them)
            M3b both filters keep every line   5/8   (parity GREEN)
            M4 cap moved into get_summary      5/8
          4.50 — two of five DO NOT reproduce:
            R1 original truthiness bug         4/7 published, 5/7 measured (5 red:
                                               neither, one-of-each, None-audit,
                                               empty-wrapper, seventh)
            R2 field read, wrapper guarded     2/7  verified
            R3 loop collapsed to robots fact   1/7 published, 2/7 measured (one-of-
                                               each AND the seventh)
            R4 third label (llms.txt)          1/7  verified (seventh only)
            R5 every line twice                1/7  verified (seventh only)
          At the six-test scope R1 is 4 of 6 and R3 is 1 of 6 — the published
          figures, relabelled rather than re-measured.
Oracle:   3 mutants a third discovery line can use to pass all seven:
            (a) "llms.txt (beta edition) [draft]: found" — '(' ')' '[' ']' are
                outside [A-Za-z0-9.\- ], so the line matches nothing;
            (b) a third line emitted only when the fact is ABSENT — the seventh
                test renders one state (robots found, sitemap not found), so a
                line that appears only in the "not found" state is never drawn;
            (c) "llms.txt: present" — the claim vocabulary is the alternation
                (not found|found).
Page split: NOT a hole. Measured on real PDFs with padding moved through the
          page break: at PAD=33 the robots.txt line is the last on page 3 and the
          sitemap line the first on page 4, and both pairs are still found — the
          extractor normalises whitespace per page and joins pages with a space.
          A >28-char label is caught (truncated label -> mismatch -> red). A label
          containing "- " truncates at rsplit -> false red, not a miss.
Counts:   P31 = 24 verified (spec 14 + crawl.py 6 + report_generator.py 4, literal
          substrings, 24 exactly); TODO 42 -> 42 items in the section; 7 tests in
          the file; collection 6730 at 93c62f2 + 1 = 6731 at HEAD; N2's
          CategoryPanel description verified at 336/363/370/386.

REQUIRED BEFORE RE-GATE
B1  §4.50:4814-4824 and LEARNINGS.md:334 — correct the two figures to 5 of 7 and
    2 of 7, and the sentence "The collapsed-loop mutant is caught by exactly one
    test" (it is caught by two: the one written for it and the seventh). Either
    publish a figure only with the scope it was measured at, or re-measure at the
    scope you name; "re-measured at the new scope" must mean the numbers changed
    when the scope did.
B2  §4.50:4802-4804 and tests/test_report_discovery_lines_are_true.py:35-36 —
    either narrow "closing it over any label" to what is measured ("every pair of
    the form <label>: found|not found in the state this test renders", with the
    label alphabet stated), or make the oracle actually closed: compare the
    complete list of caveat bullets in the PDF (the "- " lines) rather than a
    phrase shape, and render at least the found/not-found state of each fact.

NEXT
Do not take up a new item until this is re-gated. No pending spec is open in this
batch; nothing here is awaiting approval.
```

---

## What the six gate-22 findings became

| Gate-22 finding | State at `c79cd8c` | Verified |
|---|---|---|
| B1 — "Four mutations" over three rows + a commentary row | five rows, "Five mutations", commentary moved to prose (§4.50:4814-4830) | ✅ count and table agree; **but two figures are wrong — see B1 below** |
| B2 — "an unexpected extra line fails as loudly as a missing one" | sentence replaced; seventh test added; paragraph and module docstring rewritten to say what the six do not see | ⚠️ the replacement claim is itself unmeasured — see B2 below |
| N1 — "sixteen further sites" irreproducible | replaced by 24 = 14/6/4 and the counting rule | ✅ `git grep -o P31` per file gives 14, 6, 4 |
| N2 — panel's None-blindness | recorded as adjacent 42, not fixed, reason given | ✅ description matches the code exactly |
| N3 — cap fix presented as unconditional | §4.49 states it is forward-only, no backfill | ✅ text present and accurate |
| N4 — commit message | immutable | ✅ nothing to do |

---

## Findings

### B1 (blocking) — §4.50's table was relabelled, not re-measured

`c79cd8c` asserts, in its own message and in §4.50: "Spec 4.50's mutant table is
re-measured at the new scope". Two of the five rows carry the six-test figure
with the denominator changed:

| Table row (§4.50:4818, 4820) | Published | Measured at 7 | Measured at 6 (seventh deselected) |
|---|---|---|---|
| the original truthiness bug restored | 4 of 7 | **5 of 7** | 4 failed, 2 passed, 1 deselected |
| the loop collapsed, both labels report the robots.txt fact | 1 of 7 | **2 of 7** | 1 failed, 5 passed, 1 deselected |

Red sets, named rather than counted:

* R1, 5 of 7: `test_a_site_with_neither_is_told_so`,
  `test_one_of_each_is_reported_as_one_of_each`,
  `test_an_audit_older_than_the_column_says_nothing`,
  `test_an_empty_wrapper_is_not_measured_either`,
  `test_exactly_these_two_lines_and_each_exactly_once`.
* R3, 2 of 7: `test_one_of_each_is_reported_as_one_of_each` and
  `test_exactly_these_two_lines_and_each_exactly_once`.

Consequences beyond the two numbers:

1. §4.50:4824 — "The collapsed-loop mutant is caught by exactly one test, which
   is the one that exists for it" is false at HEAD. It is caught by two, and the
   second is the new seventh test. This is the same shape as the sentence gate 22
   rejected: a claim about what the new test does that the new test does not.
2. `LEARNINGS.md:334` repeats both figures and the same sentence ("the loop
   collapsed 1 of 7, caught by exactly the test written for it"). The fix-log is
   the document a future reader consults when auditing this class; it now carries
   the error the gate exists to remove.
3. The three rows that *are* right (R2 2/7, R4 1/7, R5 1/7) are indistinguishable
   from the two that are not. A reader has no way to tell which were measured.

Why it matters more than two integers: the §4.50 table exists because gate 22's
B1 was a published figure that disagreed with the table beneath it. The correction
then produced a table that disagrees with its own measurement, under a sentence
saying it was measured. That is the third consecutive gate finding on this
section, and the second of the identical type.

The correct figures, with the mutant sites, are: R1 replaces the loop at
`report_generator.py:966-971` with the original two statements (both lines buggy);
R3 writes `_found = (summary.get("robots_txt") or {}).get("found")` inside the
loop so both labels report the robots.txt fact. Both reproduce gate 22's 4/6 and
1/6 exactly at the six-test scope, which is what identifies them as stale rather
than differently built.

### B2 (blocking) — the seventh test is closed over a phrase, not over labels

§4.50:4802-4804: "compares the ordered list of **every** `"<label>: (not)
found"` pair in the document against the two expected, closing it over any label
and over duplicates at once." `tests/test_report_discovery_lines_are_true.py:35-36`:
"`TestNoOtherDiscoveryLineIsEmitted` closes it over any label."

The oracle is `_ANY_LINE = re.compile(r"([A-Za-z][A-Za-z0-9.\- ]{0,28}): (not
found|found)")` over one rendered state (`robots found`, `sitemap not found`).
Three third-label mutants pass all seven tests, each appending exactly the kind
of line the sentence says is caught:

| Mutant | Line appended | Result |
|---|---|---|
| X2 | `llms.txt (beta edition) [draft]: found` | **7 passed** — `(` `)` `[` `]` are outside the character class, so no suffix of the label ends at a colon |
| X3 | `llms.txt: found`, emitted only when `found is False` for robots.txt | **7 passed** — the seventh test never renders that state, and the other six compare sets over the two known labels |
| X4 | `llms.txt: present` | **7 passed** — the claim alternation is only `not found|found` |

So the class is open over the label alphabet' ordinary spellings and closed over
everything else: claim vocabulary, punctuation inside a label, and every state
but one. This is the closed-world mistake one level up from the one gate 22
measured. It matters because the stated justification for the one-expression fix
is "the next discovery fact added here cannot acquire the same bug independently"
— a next fact added to the loop is caught, a next fact added conditionally is not,
and the sentence claims both.

The page-boundary question was asked specifically and answers the other way; the
hole is not there:

* One mutant copy reading `PAD` from the env inserted padding inside the caveats
  list and swept it. At `PAD=33` the robots.txt line is the last token on page 3
  and the sitemap line the first on page 4 — a real page boundary between the two
  discovery lines — and both pairs are still found, because extraction normalises
  whitespace per page (`" ".join(text.split())`) and joins pages with a space.
* A label longer than 28 characters is caught: the regex starts at any offset, so
  it matches the last ≤29 characters of the label and the resulting truncated pair
  fails the equality (X1: 1 failed, 6 passed). Loudly wrong, not silently missed.
* A label containing `- ` is truncated by `rsplit("- ", 1)` (probe:
  `- sitemap - index: found` → `("index", "found")`) — a false red on a correct
  document, not a miss. Brittle if a future label ever contains `- `.

What a closed oracle would look like: assert on every `"- "` bullet the caveats
chapter renders (a complete expected list, as the Excel split's builders already
do), or on every `<token>: <token>` pair, and render at least two states. Nesting
a phrase-shaped regex inside a universal quantifier is what keeps failing here.

### N1 — "the rest of its 24 occurrences" is off by one

`git grep -o P31` gives `docs/functional-specification.md` 14, `api/routers/crawl.py`
6, `api/services/report_generator.py` 4 — 24 exactly, and the rule ("literal
`P31` substrings, including `P31/P24` and `P31 corollary`") reproduces them. But
the item quotes §4.44's `P31` first and then calls 24 "the rest"; that quoted
occurrence is one of the spec's 14, so the rest is 23. Wording only — the figure
and the rule are right, which is the improvement over "sixteen further sites".

### N2 — §4.49's description of the old four-row table is overstated

§4.49: "The first revision of this table published four rows without naming which
implementation each mutation was applied to, which left two of the figures
reproducible only by guessing the site." The removed text (`93c62f2^`) reads:
"restoring the cap on the rescan path (5 of 8), capping both implementations (4
of 8 ...), the filter keeping every line including comments (6 of 8 ...), and the
cap moved downstream into `get_summary` (5 of 8 ...)". Three of the four name a
site. Only "the filter" is ambiguous (rescan-only 6 vs both 5). So the figures
that were unreproducible were *missing rows*, not ambiguous ones, and one row —
not two — needed the site named. The new six-row table is correct; only its
account of its predecessor is off.

### N3 — the cap item's pending spec was never in git

`docs/pending/2026-12-01_rescan-robots-rule-cap.md` is cited by
`api/routers/crawl.py` and the new test's docstring, but
`git cat-file -e HEAD:<path>` and `origin/main:<path>` both fail and
`git log --diff-filter=A --all` finds no commit that added it. The sibling
`2026-12-01_report-discovery-truthiness.md` was added in `bd40e02` and deleted in
`93c62f2`, so the net tree is identical and the delete is invisible. 78 of the 89
`docs/pending/` paths cited in the tree are absent at HEAD, so a dangling pointer
is this repo's normal post-fold state; what is different here is that no
approval artefact exists anywhere in history for the cap fix. Gate 22's evidence
row `ls docs/pending/*2026-12-01*` → "both specs deleted" also does not
reproduce: at `93c62f2` the glob matches nothing (`git ls-tree` shows no
`docs/pending/2026-12-01_*`). The conclusion is right; the row as printed is not
its output.

### N4 — a 1-second wall-clock assertion in a 24-minute suite

`test_af12_long_unbroken_token_is_linear[400000]` asserts `_EMAIL_RE.search("x" *
400_000)` returns in < 1.0 s. Run alongside this gate's mutant harness it took
longer and reddened a full-suite run; isolated it is 0.20 s for both parameters.
Nothing to do with this cycle, but any gate that mutates in parallel with the
suite will see it, and the red is indistinguishable from a real regression in the
summary line. Worth a relative budget (ratio against the small size) or moving to
the integration marker.

---

## Evidence

| # | Check | Command | Result |
|---|---|---|---|
| 1 | Range and tree | `git status --porcelain`, `git log --oneline origin/main..HEAD`, `git diff --stat` | clean tree; six commits exactly as named; 11 files, +1425/−36 |
| 2 | Full suite (clean) | `./venv/bin/python -m pytest tests/ -q -p no:cacheprovider` | **6726 passed, 3 skipped, 2 deselected, 22 warnings in 1444.41s, EXIT 0** |
| 3 | First full suite (load) | same, run while the gate's mutants ran | 6725 passed, **1 failed** (`test_af12_long_unbroken_token_is_linear[400000]`), 3 skipped, EXIT 1 |
| 4 | The failed test in isolation | `pytest "...::test_af12_long_unbroken_token_is_linear"` | 2 passed in 0.20s |
| 5 | Collection arithmetic | `--collect-only` at HEAD and at `93c62f2` | 6731/6729 and 6730/6728; +1 test between the commits; 6726+3 reconciles |
| 6 | Frontend | `cd frontend && npx vitest run` | 55 files / 427 tests passed, EXIT 0 |
| 7 | 4.49 mutants, six | `mutate.py`, fresh archive copy each, anchors asserted, control 8/8 | M1 5/8 · M2 4/8 parity green · M2b 2/8 · M3 6/8 · M3b 5/8 parity green · M4 5/8 — **all six as published** |
| 8 | 4.50 mutants, five | same harness, control 7/7 | R1 **5/7** (published 4) · R2 2/7 · R3 **2/7** (published 1) · R4 1/7 · R5 1/7 |
| 9 | The two suspect figures at the old scope | `--deselect ...::TestNoOtherDiscoveryLineIsEmitted` per mutant | R1 4 failed/2 passed/1 deselected; R3 1 failed/5 passed/1 deselected → the published numbers are the 6-test ones |
| 10 | Seventh-test oracle | X1…X5 mutants | X1 (60-char label) 1 failed; **X2, X3, X4 all 7 passed**; X5 control 7 passed |
| 11 | Page boundary | padding sweep on real PDFs, per-page token map | PAD=33: robots on p3, sitemap on p4, both pairs found |
| 12 | P31 figure | `grep -o P31` per cited file | 14 / 6 / 4 = 24 |
| 13 | TODO count | header (42) vs `^- \[ \]` items in the section | 42 = 42 |
| 14 | Test count 6→7 | `git show c79cd8c -- tests/…`, control run | 7 passed; six tests still compare sets over the two labels |
| 15 | N2 accuracy | `grep -n` in `CategoryPanel.jsx`; grep tests for the strings | 336 sitemap guard, 363 robots guard, 370/386 branches, wrapper guard outside, no null branch; no frontend test renders them |
| 16 | Static scan | added lines of `git diff origin/main..HEAD -- '*.py' '*.jsx'` | no eval/exec/shell/system/pickle/secret/credential tokens |
| 17 | Protected files | `git diff --name-only … \| grep thresholds` | none; §4.49 records that no bound was added |
| 18 | Pending lifecycle | `git cat-file -e` at HEAD/base, `--diff-filter=A --all`, `git ls-tree` | report-discovery added then deleted in range; rescan-cap spec never in git; no `docs/pending/2026-12-01_*` at `93c62f2` |
| 19 | Plane/perf index | `grep -n "P33" LEARNINGS.md` | index row at 185, CLAUDE.md P-range 1–33 |
| 20 | 4.49 six-row text | `git show 93c62f2 -- docs/functional-specification.md` | "four-of-eight" sentence checked against the removed text; correct (it referred to the both-capped state) |

### Mutation harness notes

Every mutant ran in its own `git archive HEAD` copy. For each one the anchor was
asserted to occur exactly once (`text.count(old) == 1`) and the mutated text to
differ from the source, so a no-op cannot read as a caught mutation. The control
run of the unmutated copy passed 7/7 and 8/8 immediately before the mutants. The
4.49 harness asserts the untouched implementation is unchanged where a mutant
touches only one side (that is what makes "parity green" measurable rather than
assumed). The 4.50 mutants replace the loop with the original two statements, not
with a paraphrase of them, and the diff at `93c62f2` was read first to get the
original text verbatim.

---

## Scope checks against CLAUDE.md

* **No WP or URL code touched.** `git diff --stat` lists `api/routers/crawl.py`
  (the rescan filter), `api/services/report_generator.py`, two test files, and
  docs. No WP call, no `_validate_wp_domain_*` path.
* **No GUI change.** No `frontend/` file in the range. N2 records the panel
  defect and deliberately does not fix it — the correct call under the GUI rule.
* **Issue codes untouched**, so no `issueHelp.js` / `issue-codes.md` parity work
  was required; the suite's parity tests are green in the clean run.
* **Thresholds unchanged and correctly so** — a bound was removed, not added, and
  §4.49 says the ten was never recorded there.
* **Micro-spec:** the PDF defect has a pending spec (`bd40e02`), approved, then
  folded and deleted (`93c62f2`). The cap fix has no spec anywhere in history —
  see N3.
* **Unpushed:** all six commits are ahead of `origin/main`. Not a gate finding —
  the cycle is under review, and the standing rule pushes after the item is
  green.

---

## State

* Live tree: clean before and after; this file is the only addition.
* Scratch (not tracked, safe to delete): `~/.hermes/cache/scratch/gate23/`
  (`base`, `old93`, `mut-*`, `x-*`, `pad`, `mutate.py`, `probe_anyline.py`,
  `probe_pagebreak.py`, `mutant-results.json`) and
  `~/.hermes/cache/scratch/gate23_pytest*.log`.
* Nothing was implemented, committed, pushed or approved by this gate.
* The cap decision and §4.50's code are sound; the rejection is on the documents
  and the oracle that claim to have measured them.
