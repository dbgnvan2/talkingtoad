# Robots-rule cap + report discovery lines — QA gate 22, `origin/main..HEAD` (4 commits)

**Range:** `7571b20..HEAD` — `ee758ef` (delete the cap, 8 tests), `bd40e02` (fold
the cap decision; spec the PDF truthiness defect), `ec0c45f` (gate-21 report and
the B1/B2/N1 corrections), `93c62f2` (implement §4.50, 6 tests, P33, the count
updates).
**HEAD:** `93c62f2`. **Base:** `origin/main` = `7571b20`.
**Reviewer:** external QA gate. Read-only on the live tree: no
`stash`/`reset`/`checkout`/`restore`/`clean`/`worktree`, no tracked file
written. Mutants were built in `git archive HEAD | tar -x` copies under
`~/.hermes/cache/scratch/` (`ttoad-g22`, `g22-mut`, `g22-mut2`, `g22-mut3`,
`g22-mut4`). The tree was clean before the review; afterwards the only change is
this untracked report.

**Verdict: REJECTED — code, tests and every count approved; two false statements
in §4.50 block.**

This is the re-gate of the batch gate 21 rejected, plus the newly approved
§4.50. Everything gate 21 was rejected for is fixed and verified: B1's sibling
paragraph is rewritten, B2's sentence now carries the measured 4-of-8 and 2-of-8
figures, and N1's table has six rows each naming its mutation site. The nine
mutants in the two sections all reproduce exactly at the stated scope — all
nine, no exceptions, including the two the user reproduced independently. The
suite is green at the predicted figure. The rejection is narrower than last
time and is on two sentences in §4.50 that publish things about the new tests
which the new tests do not do: one says four mutations are recorded where three
are, and one says any unexpected extra line fails, which two six-line mutants
disprove.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED — code, tests and counts approved; two sentences in §4.50 block.

Range:    7571b20..HEAD (4 commits: ee758ef, bd40e02, ec0c45f, 93c62f2)
Suite:    6725 passed, 3 skipped, 2 deselected, 22 warnings in 1531.55s, EXIT 0
          (matches this commit's own claim exactly; collection 6728/6730 with 2
          deselected reconciles: 6725 + 3 skipped)
Frontend: 55 files / 427 tests passed, EXIT 0. The first run reported 12
          timeouts in 11 files (259.83s) under load average 29, with 8 of 12
          unrelated EPModel processes pinned at ~90% CPU each; the same 10
          files pass 70/70 with --no-file-parallelism, and the full suite is
          427/427 the same way, in 54.54s. No frontend file is in the range.
Tests:    new robots file 8 passed; new report file 6 passed; spec-count test
          19 passed (19 collected) — the self-referential 18 -> 19 is right.
          Field-by-field: 8 of 8, 6 of 6, 19 of 19.
Mutants:  all nine re-derived in git-archive copies, exact single-site anchors
          asserted, the other implementation asserted unchanged as a control:
          M1 rescan cap restored            5/8
          M2 both implementations capped    4/8  (parity GREEN)
          M2b _preflight capped alone       2/8  (parity + "neither")
          M3 rescan filter keeps every line 6/8  (vacuity guard among them)
          M3b both filters keep every line  5/8  (parity GREEN)
          M4 cap moved into get_summary     5/8
          R1 original truthiness bug        4/6
          R2 field read, wrapper guarded    2/6
          R3 loop collapsed to robots fact  1/6  (exactly one_of_each)
Counts:   TODO 38 -> 40 -> 41, header matches a re-derived item count at all
          four commits (38/38, 40/40, 40/40, 41/41). P33 in the index after P32;
          CLAUDE.md P1–P33. Both pending specs deleted; thresholds.md,
          issue-codes.md, issueHelp.js/json untouched; static scan clean.

BLOCKING (documentation only — no production code or test change needed)

B1  docs/functional-specification.md:4794
    "Four mutations are recorded as caught, measured at this file's scope:"
    The table under it has THREE mutation rows (4 of 6, 2 of 6, 1 of 6) and a
    fourth row that is commentary with an empty Red cell:
      | — the collapsed-loop mutant is caught by exactly one test, which is the
        one that exists for it | |
    LEARNINGS.md's own entry and 93c62f2's message both say three; the three
    are the three I measured. Replace "Four" with "Three" and move that
    commentary line out of the table (it has no Red figure and is not a
    mutation), e.g. as the paragraph it already reads as. This is gate 21's B2
    shape exactly — a published count that disagrees with the table below it —
    in the section that publishes measured mutation coverage.

B2  docs/functional-specification.md:4783-4785 (and the same claim at
    tests/test_report_discovery_lines_are_true.py:84-86, and in 93c62f2's
    message, which is immutable)
    "Each test compares the whole set of (label, claim) pairs the document
    contains, so an unexpected extra line fails as loudly as a missing one."
    False in two measured ways, at this file's scope:
      (a) a duplicated line. Mutant appending the robots line twice:
          6 passed, 0 failed. A set deduplicates, so two identical lines are
          one pair.
      (b) an extra line whose label _LINE does not name. Mutant adding
          `covered.append("llms.txt: found")` unconditionally: 6 passed, 0
          failed. _LINE is a closed alternation over exactly the two labels,
          so the third discovery fact the fix's own P5 rationale anticipates
          ("the next discovery fact added here") is invisible to all six tests.
    Replace with what the comparison actually does, e.g.: "so a wrong claim
    for either of these two labels fails as loudly as a missing one. The
    comparison is closed over those two labels and is a set, so a duplicated
    line and a line under any other label are both invisible — measured:
    appending 'llms.txt: found' unconditionally passes all six."
    Optional but cheap, and it would let the stronger sentence stand: one more
    test asserting that no `- <label>: (found|not found)` line carries a label
    outside the two. Not required to close this finding; correcting the
    sentence is sufficient.

NOT BLOCKING

N1  TODO.md:453-454 — "and sixteen further sites in the spec, the router and
    the report generator". Measured: at HEAD those three files contain 24 P31
    occurrences (spec 14, router 6, report 4); excluding §4.44's own, 23. At
    7571b20 it is 11 + 5 + 3 = 19, i.e. 18 besides §4.44. Sixteen reproduces
    under no counting rule I could construct. The claim it supports — that the
    index line is narrower than the usage, so the index should be widened
    rather than the citations renumbered — is correct and I agree with it.
    State the counting rule or drop the number.

N2  The class is closed on the export surface and OPEN on the dashboard. The
    other consumer of the same wrapper, CategoryPanel.jsx:336-361 (sitemap) and
    363-390 (robots), tests `found ? ... : 'No ... found'` with no None branch,
    so an audit older than the column — the exact case §4.50 was written to
    protect — renders "No robots.txt found" and "No sitemap found" in the
    panel while the PDF now says nothing. Two surfaces describing one fact
    disagree in the case the fix is about, in the opposite direction from
    before. No frontend test covers either branch. Pre-existing and outside the
    approved §4.50 scope, so not a blocker; but TODO carries no item for it,
    and the repo's convention for found-while-fixing adjacents is an item. Add
    one.

N3  Historical rows. Any job written by a rescan before ee758ef still stores a
    list capped at ten, and the panel prints `rules.length` of the stored list,
    so those jobs still state "10 rules" as a count. The fix is forward-only,
    there is no backfill, and nothing on the row marks the list as capped. The
    spec's "true by construction" is true of rows written after this commit.
    Worth one sentence in §4.49 so the next reader does not audit old jobs
    against the new claim.

N4  ee758ef's commit message still carries B2 — "that second test is the only
    one that fails if `_preflight` is capped too". Immutable, so the spec
    correction is the only fixable place; noted so a reader of `git log` does
    not take it as current.

N5  4 commits unpushed at review time, including code and both folds; the
    standing rule is a push after each item. State only — the gate does not
    push.

Do not take up the next item until the two sentences are corrected and this
gate re-run; nothing else needs to change.
```

---

## What was attacked

### 1. Do all nine mutant figures reproduce, at the stated scope?

Yes — nine of nine, each rebuilt in a fresh `git archive HEAD` copy with the
anchor asserted single-occurrence and the *other* implementation asserted
untouched as a control, so a no-op cannot read as a caught mutation.

| Mutant | Site | Spec figure | Measured | Red set |
|---|---|---|---|---|
| M1 | `robots_rules[:10]` re-added at the rescan filter, `crawl.py:2564` | 5 of 8 | **5 of 8** | all-forty, count, last, parity, neither |
| M2 | M1 plus `_robots_rules[:10]` at `engine.py:631` | 4 of 8, parity green | **4 of 8**, parity green | all-forty, count, last, neither |
| M2b | `_preflight` capped alone | 2 of 8 | **2 of 8** | parity, neither |
| M3 | rescan filter replaced by `raw_text.splitlines()` | 6 of 8, incl. vacuity guard | **6 of 8** | all-forty, count, last, comments-only, parity, neither |
| M3b | M3 plus the same in `_preflight` | 5 of 8, parity green | **5 of 8**, parity green | all-forty, count, last, comments-only, neither |
| M4 | `[:10]` in `get_summary`'s `"rules"` (`sqlite_store.py:902`) | 5 of 8 | **5 of 8** | all-forty, count, last, parity, neither |
| R1 | the original truthiness expression restored, `report_generator.py:967` | 4 of 6 | **4 of 6** | neither, one-of-each, None-audit, empty-wrapper |
| R2 | field read, wrapper guarded (`if _info is not None`) | 2 of 6 | **2 of 6** | None-audit, empty-wrapper |
| R3 | both labels report the robots.txt fact | 1 of 6 | **1 of 6** | one-of-each only |

Two independent checks beyond the counts, per the "equal counts are not equal
mutations" rule: M1 and M4 redden the same five test names at different sites,
and the spec distinguishes them by site, which is the right way to publish them;
and each "parity green" row was confirmed green by name, not inferred from the
number — M2's and M3b's red sets both exclude
`test_a_rescan_and_a_crawl_keep_the_same_list`.

The user's independently reproduced M2b and M3b match, and both are now in the
table, so every row is re-derivable from the published site.

### 2. Do the §4.50 tests constrain what they claim?

For the defect and for the field, yes. For the two sentences describing them,
no. Three findings, in descending order of consequence:

**(a) The comparison is closed over two labels, so the P5 scenario is untested.**
The fix's rationale says one expression means "the next discovery fact added
here cannot acquire the same bug independently". The *code* shape delivers that.
The *tests* do not see it: `_LINE` is
`(robots\.txt|XML sitemap): (not found|found)`, so a third discovery line is not
in the compared set. Measured — a mutant appending `"llms.txt: found"` to
`covered` unconditionally passes 6/6.

**(b) A set cannot see a duplicate.** Appending the robots line twice passes
6/6.

Both falsify "an unexpected extra line fails as loudly as a missing one". The
sentence is true only of an extra line that carries one of the two known labels
with a different claim — which is what R1 exercises, and is a real and useful
property, just not the one claimed.

**(c) "Not measured emits no line" — defensible, and better than the
alternative, but the sibling surface contradicts it.** For a chapter titled
"What this audit covered", silence on a fact the audit did not record is
truthful: the list is a claim about coverage, and an unmeasured fact is not
covered. An explicit "not recorded" line would be more informative and I would
not have rejected a spec that chose it, but silence is the safer of the two
because it cannot be mistaken for a negative finding about the site. The
argument that decides it is consistency, and there the fix is half done: the
panel renders `found: None` as "No robots.txt found" (N2), so for exactly the
audits §4.50 names, the two surfaces now disagree in the opposite direction.

The three negative tests (`== set()`) are also weak on their own — an extraction
that returned nothing would pass all three for the wrong reason. They are not
weak in this file, because the three positive tests in
`TestTheLineMatchesTheFact` prove the extraction can see a line. Worth keeping
that ordering in mind if the file is ever trimmed.

### 3. Every count and status claim in the batch

| Claim | Where | Verdict |
|---|---|---|
| new robots file, 8 tests | §4.49:4684 | ✅ 8 passed |
| "Six mutations are recorded", six rows each naming a site | §4.49:4702-4713 | ✅ 6 rows, 6 measured |
| "Four of the eight tests fail … two fail when only `_preflight` is capped" | §4.49:4696-4698 | ✅ 4 and 2 measured |
| new report file, 6 tests | §4.50:4781 | ✅ 6 passed |
| "Four mutations are recorded as caught" | §4.50:4794 | ❌ **three** — B1 |
| "an unexpected extra line fails as loudly as a missing one" | §4.50:4783-4785, test:84-86 | ❌ falsified twice — B2 |
| `_summary()` sets neither key; 55 cases there | §4.50:4758-4762 | ✅ neither key; 55 collected; the file calls `generate_pdf_report` in those cases, so the section renders and the branches are indeed unreached |
| "caveats prose says … robots.txt; category table has a Sitemap row" | §4.50:4787-4792 | ✅ both present in rendered text (probe below) |
| spec-count test 18 → 19 | §4.47 region:4253 | ✅ 19 passed, 19 collected |
| P33, appended after P32 | LEARNINGS index:185 | ✅ present, correctly placed |
| P1–P33 | CLAUDE.md:274 | ✅ |
| TODO 40 → 41 | TODO.md:361 | ✅ 41 items, header 41; 38/38, 40/40, 40/40, 41/41 across the four commits |
| "sixteen further sites" citing P31 | TODO.md:453-454 | ❌ measured 18 (base) / 23 (HEAD) — N1 |
| Excel carries no discovery lines | §4.50:4807, TODO item | ✅ no `robots` in `excel_generator.py` |
| "no test reads a prose status claim" | TODO:462-471 | ✅ the tests that name the spec do so in docstring provenance markers only |
| §4.47's remaining "Not resolved here" | spec:4330 | ✅ still true — `ai_readiness.py` still parses robots.txt itself (:111, :138) |

The two status claims B1 and B2 replaced are correct at HEAD: §4.46's rewritten
paragraph no longer says the cap is live, and §4.49's pointer names both 4.45
and 4.46.

### 4. Are there other consumers with the same defect?

Exactly two surfaces read the wrappers, and the class is closed on one:

| Consumer | Reads | Verdict |
|---|---|---|
| `report_generator.py:967-972` | `(_info or {}).get("found")` | fixed, both labels, one expression |
| `CategoryPanel.jsx:336-361`, `363-390` | `data.summary.X` truthy as a render guard, then `X.found ? … : "No X found"` | **open** for `found: None` — N2 |
| `excel_generator.py` | nothing | no discovery lines at all; cannot misstate |

A sweep for the P33 shape (`if <dict_from_a_store>`) over `api/` found no
further instance: the other truthiness tests in `report_generator.py` (`1029`,
`1459`, `1319`) and `excel_generator.py` (`249`, `323`, `364`) test leaf fields
or deliberate fallbacks (`summary.get("by_category_scored") or …`), not
containers standing in for a value. So: the class is closed across the *export*
surface and on both labels, and open on exactly one surface, in the one state
the fix was written about.

### 5. Was declining to renumber the P31 citations right?

Yes. The index line ("an absence-proof computed over a deliberately narrowed
population") is narrower than the usage ("absence presented as measurement",
used that way in §4.44 and ~18 further places), so the two disagree — but the
index is explicitly subordinate: its own header says "Each is defined by the
entries that cite it; this index is the one-line meaning". Renumbering would
rewrite ~18 citations, break every cross-reference in the cycle records, and
change nothing about the drift; widening the index line is the fix, and it
changes how every entry citing the pattern reads, which is a review of its own.
Deferring with a TODO is the right call, and the TODO states the reason rather
than just the finding.

The only cost is that the drift compounds: this is now the second consecutive
batch citing P31 beyond its index line, so the next batch has more of it to
reconcile. That is an argument for taking the widening soon, not for doing it
inside a prose-correction commit.

### 6. Any remaining route by which the list is capped or the count misstated?

None live. Checked end to end: the rescan filter (fixed), `_preflight` (never
capped — `git log -S "_robots_rules[:10]"` is empty), the store write, the
`json.loads` read in `get_summary`, the panel's `rules.length`, and the PDF,
which prints no rule list at all — only the found / not-found line — so it
cannot truncate or count one. No slice on `robots`/`rules` remains anywhere in
`api/`.

Two residual routes, neither a regression:

- **Rows written before ee758ef** still store a capped list and the panel still
  prints that number (N3).
- **A failed robots fetch on a rescan** sets `found=None`, `rules=[]`, and the
  panel renders "No robots.txt found" — a fetch failure reported as an absence
  (P2/P31, pre-existing, and the same panel branch as N2).

The Excel export is the one export surface that cannot misstate this fact,
because it carries no discovery line at all; §4.50 says so and TODO carries the
question of whether it should.

---

## Evidence

| # | Command / check | Result |
|---|---|---|
| 1 | `git status --short`; `git log --oneline origin/main..HEAD` | clean; 4 commits, `7571b20` base |
| 2 | `git diff --stat origin/main..HEAD` | 10 files, +937/−36 |
| 3 | `./venv/bin/python -m pytest tests/ -q -p no:cacheprovider` | **6725 passed, 3 skipped, 2 deselected, 22 warnings in 1531.55s, EXIT 0** |
| 4 | `pytest tests/ --collect-only -q` (HEAD) | 6728/6730 collected, 2 deselected — reconciles with 6725 + 3 skipped |
| 5 | archive baseline, both new files | 8 passed + 6 passed = 14 passed |
| 6 | mutation harness (9 mutants, fresh `git archive HEAD` copy each, anchors asserted, control asserted) | M1 5/8 · M2 4/8 parity green · M2b 2/8 · M3 6/8 · M3b 5/8 parity green · M4 5/8 · R1 4/6 · R2 2/6 · R3 1/6 |
| 7 | duplicate-line mutant (robots line appended twice) | **6 passed, 0 failed** — B2(a) |
| 8 | extra-label mutant (`covered.append("llms.txt: found")`) | **6 passed, 0 failed** — B2(b) |
| 9 | `pytest tests/test_spec_test_counts_are_real.py` | 19 passed in 26.10s; 19 collected |
| 10 | `pytest tests/test_pdf_section_builders.py --collect-only` | 55 collected; `_summary()` sets neither key |
| 11 | PDF probe, `found: False` both | renders "robots.txt: not found" and "XML sitemap: not found" |
| 12 | PDF probe, text search | "Sitemap: 1" (category table) and "any page excluded by robots.txt" both present |
| 13 | TODO header vs item count at `7571b20`/`bd40e02`/`ec0c45f`/`93c62f2` | 38/38 · 40/40 · 40/40 · 41/41 |
| 14 | P31 occurrences (spec/router/report) at base and HEAD | 11+5+3 = 19 → 14+6+4 = 24 |
| 15 | `git log -S "_robots_rules[:10]" -- api/crawler/engine.py` | empty — `_preflight` was never capped |
| 16 | `npx vitest run --no-file-parallelism` | **55 files / 427 tests passed, 54.54s, EXIT 0** |
| 17 | `npx vitest run` (first, under load 29: 8 of 12 EPModel procs pinned at ~90% CPU) | 11 files / 12 tests timed out at 5000ms in 259.83s; the 10 affected files then pass 70/70 with file parallelism off |
| 18 | `git diff origin/main..HEAD -- docs/thresholds.md docs/issue-codes.md frontend/src/data/issueHelp.js frontend/src/data/issueHelp.json` | empty |
| 19 | `ls docs/pending/*2026-12-01*` | both specs deleted |
| 20 | static scan over 373 added Python lines (`os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, subprocess, secrets, f-string SQL) | no matches |
| 21 | `grep` for slices on `robots`/`rules` in `api/` | none |
| 22 | `grep` for consumers of `summary["robots_txt"]` / `summary["sitemap"]` | router stores, store summary, PDF (fixed), panel (open for None), Excel (none) |

Warnings in the green run are the pre-existing deprecations (`slowapi`
`asyncio.iscoroutinefunction`, `Query(regex=...)`, fpdf2 `ln=True`); none
originates in this range.

---

## Findings

**Blocking**

- **B1** — `docs/functional-specification.md:4794`. "Four mutations are recorded
  as caught, measured at this file's scope:" over a table of three mutations
  plus a commentary row with an empty Red cell. LEARNINGS' entry and 93c62f2's
  message both say three, and three is what I measured. Say three; move the
  commentary row out of the table.
- **B2** — `docs/functional-specification.md:4783-4785`, same claim at
  `tests/test_report_discovery_lines_are_true.py:84-86`. "An unexpected extra
  line fails as loudly as a missing one" is false for a duplicated line
  (6/6 pass) and for a line under any label `_LINE` does not name (6/6 pass),
  which is precisely the "next discovery fact" the fix's own P5 sentence
  anticipates. Correct the sentence; an extra label-closure test is optional.

**NOT BLOCKING**

- **N1** — `TODO.md:453-454`, "sixteen further sites" — measured 18 besides
  §4.44 at base and 23 at HEAD. The recommendation it supports is right; the
  number does not reproduce.
- **N2** — `CategoryPanel.jsx:336-361, 363-390` renders `found: None` as "No
  sitemap found" / "No robots.txt found", so the dashboard still reports an
  unmeasured fact as an absence, and now disagrees with the PDF in that case.
  Class open on one surface; no TODO item.
- **N3** — pre-`ee758ef` rescan rows keep a ten-item list and the panel prints
  its length as the count. Forward-only fix, no backfill, unmarked.
- **N4** — `ee758ef`'s message still carries the B2 sentence; immutable, noted
  so `git log` readers do not take it as current.
- **N5** — 4 commits unpushed; standing rule is a push after each item. State
  only.

---

## State

- Live tree: clean before the review; only this untracked report added. No
  `git stash`, `checkout`, `restore`, `reset`, `clean`, or `worktree` was
  issued; no tracked file was written. Every mutation was applied to a copy
  under `~/.hermes/cache/scratch/`.
- Scratch: `ttoad-g22` (HEAD archive), `g22-mut`…`g22-mut4` (mutant copies),
  `g22_mutate.py` (the harness), `g22_pytest.log`, `g22_spec_counts.log`.
- Code verdict: **approved** — the slice is gone, nothing else changed, and the
  nine mutants show the two new files constrain both sections at the scope they
  claim.
- Test verdict: **approved** — 8 and 6 tests, all figures reproduce; the one
  overstatement is about the tests, not in them.
- Counts verdict: **approved** — TODO 41, spec-count 19, P33, CLAUDE.md P1–P33
  all re-derived.
- Fold verdict: **rejected on B1/B2**; a two-sentence correction and a re-gate
  closes it. No production code, no test and no count needs to change.
- `docs/pending/` holds no spec from this batch; both are implemented or folded
  and deleted.
