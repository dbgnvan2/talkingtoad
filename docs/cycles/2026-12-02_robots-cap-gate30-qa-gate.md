# QA Gate 30 — robots-rule cap / report discovery lines (2026-12-02)

**Verdict: REJECTED.** The shipped code is approved and unchanged since gate 23.
Round 9's new work is real and reproduces exactly: X1–X3 redden 36 of 223 apiece,
the three coverage notes render in all 36 rich cells, `_OUTSIDE_RICH` matches the
enriched job, 223/223 and 6942/6942 green. What is not closed is the limits
paragraph round 9 introduced. Its justification — "none is reachable from a
correct implementation" — is false for each of the four items it names; all four
were rendered end-to-end here from job states the product produces. And one of
the four (`if performance and not offsite:`) is not a branch of
`_render_caveats_section` at all: it is the mix the paragraph's own preceding
sentence declares out of scope. The hole those arms leave is real; the paragraph
now describes it as safe.

Range: `origin/main..HEAD`, 20 commits, `7571b206..ab0c07f3`. Tree clean, 20
unpushed. No working-tree mutation: every mutant and probe ran in a
`git archive HEAD` copy at `/Users/davemini/.hermes/cache/scratch/gate30`.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — do not take up the next item.

Range: origin/main..HEAD, 20 commits, 7571b206..ab0c07f3 (HEAD ab0c07f3).
Code: APPROVED. report_generator.py is unchanged since 93c62f2, crawl.py since
ee758ef. Suite 6942 passed / 3 skipped / 2 deselected, exit 0; frontend 427/427
in 55 files; tests/test_report_discovery_lines_are_true.py 223 passed;
tests/test_rescan_shows_every_robots_directive.py 8 passed; collection 223 =
72 + 72 + 72 + 6 + 1.

Reproduced here, each in the gate30 copy at 223 tests:
  §4.49's six figures, exactly: 5 / 4 / 2 / 6 / 5 / 5 of 8.
  §4.50: pre-fix verbatim 112; guard dropped 131; summary.get(key, {}) 66;
  X1 under if _orphan_note: 36; X2 under if _sitemap_note: 36; X3 under
  if _analysis_note: 36. (A body that raises on BOTH the present-None wrapper
  and the missing key reddens 121, not 66 — the 66 belongs to the
  `summary.get(key, {})` body the row names, which is what the row says.)
  Line probe over the 72 cells: the only branch body never executed is
  `if performance_failed:` (1017-1022). The other two named limits have no
  body of their own, so a line probe cannot see them; they were tested by
  render instead (below).

B1 — the limits paragraph's justification is false, in both places that state
  it. tests/test_report_discovery_lines_are_true.py:695-700 and
  docs/functional-specification.md:4878-4883 say of four arms: "measured at 0
  of 223 and none is reachable from a correct implementation". None of the
  four is unreachable. Each was rendered through the real generator from a
  state the product writes:

    1. if performance_failed: — crawl.py:3464-3468 sets the flag True when
       build_page_priority/build_performance_summary raises; crawl.py:3543
       passes it, report_generator.py:1814 forwards it. Rendered: "the
       performance data could not be read while building this report".
    2. the not-stale arm of Data sources — page_priority.py:366 is
       `bool(age_days is not None and age_days > PERF_STALE_DAYS)`, so FRESH
       data is False, the ordinary case. Rendered: "Data sources" present,
       no "days old" line.
    3. the absent-scoring_model_version arm — models/job.py:118-120 says
       "Legacy audits saved before this field existed read back as None", and
       sqlite_store.py:206 adds the column with no default. Rendered with
       scoring_model_version=None: no "Scoring model:" bullet, block otherwise
       present.
    4. performance present and offsite absent — offsite is set only when
       job.offsite_links is truthy (crawl.py:3477ff), independent of
       performance. Rendered: the "Search Console link data was not supplied"
       caveat beside a rendered Data sources block.

  The arms really are unrendered by the 72 cells — that part is true. The
  sentence that follows is what is wrong, and it is the only thing dismissing
  the hole: a claim added under (1) would reach every reader of a report whose
  performance read failed, and under (2) every reader with fresh data, with
  223 tests green. That is the most reachable set in the chapter described as
  the least.

B2 — the same paragraph counts a joint state as an arm and contradicts itself.
  `if performance and not offsite:` occurs nowhere in api/ (`git log -S` over
  api/ is empty; the function has `if offsite:` at 1074 and `if performance:`
  at 1100, separate branches). The phrase entered at 3642ab7 as the example
  of "a claim conditional on a MIX". Two sentences before, the paragraph says
  it does "not [cover] a combination across conditions". So "Four such arms"
  is three arms plus the one combination it excluded, and the reader told the
  enumeration is of arms will look for a branch that does not exist.

Fix for B1+B2 (one edit, two files): either
  (a) delete "and none is reachable from a correct implementation" and say
      what is true — neither shape renders these arms, and three of them are
      ordinary product states, so an edit that emits a claim there reaches
      readers uncaught; and move `if performance and not offsite:` out of the
      arm list into a separate "joint states" clause, or delete it; or
  (b) close them: one more pinned job shape each (fresh, perf-failed, legacy,
      perf-without-offsite), which is the trade the file has already made
      twice.
Do not take up the next item until one of these is done and re-gated.

W1-W3 (wording, not blocking): see §4 of the gate file.
```

---

## 1. What this gate verified

| Check | Command / artefact | Result |
|---|---|---|
| Tree state | `git status --short` | empty; no stash/checkout/restore/reset/clean/worktree run |
| Range | `git rev-list --count origin/main..HEAD` | 20, `7571b206..ab0c07f3` |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6942 passed, 3 skipped, 2 deselected in 307.23s** |
| Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed** |
| Discovery tests | same file, `-q` | **223 passed in 19.27s** |
| Rescan tests | same file, `-q` | **8 passed** |
| Collection | `--collect-only -q` | 223 = 72 + 72 + 72 + 6 + 1 |
| §4.50 code | `api/services/report_generator.py:967-971` | reads `(_info or {}).get("found")`; `None` emits no line |
| §4.49 code | `api/routers/crawl.py:2555-2585` | slice deleted; `_preflight` (`engine.py:625-630`) still uncapped |
| Static scan | added lines of the cycle diff | no secrets, `os.system`, `shell=True`, `eval`/`exec`, `pickle`, SQL f-string |
| thresholds / issue codes / help | `git diff --stat origin/main..HEAD -- docs/thresholds.md docs/issue-codes.md frontend/src/data/issueHelp.js api/crawler/checkers/registry.py` | empty (unchanged) |

Mutation figures, each rebuilt in the `gate30` copy and run against the file's
present 223 tests:

| Mutant | Published | Measured |
|---|---|---|
| §4.49 cap restored on the rescan path | 5 of 8 | **5** |
| §4.49 both implementations capped (parity green) | 4 of 8 | **4** (parity test passed) |
| §4.49 `_preflight` capped alone | 2 of 8 | **2** (parity + "neither") |
| §4.49 rescan filter keeping every line | 6 of 8 | **6** |
| §4.49 both filters keeping every line | 5 of 8 | **5** |
| §4.49 cap moved into `get_summary` | 5 of 8 | **5** |
| §4.50 pre-fix code verbatim | 112 | **112** |
| §4.50 guard dropped altogether | 131 | **131** |
| §4.50 `summary.get(key, {})` → AttributeError | 66 | **66** (33 per job shape) |
| X1 claim under `if _orphan_note:` | 36 | **36** |
| X2 claim under `if _sitemap_note:` | 36 | **36** |
| X3 claim under `if _analysis_note:` | 36 | **36** |

A first attempt at the AttributeError row used `_info.get("found")` — a body that
also raises when the key is *missing*, not only when the wrapper is a present
`None`. It measured 121 (40 raster cells × 3 oracles, + 1). That is a different
mutant from the one the row names; with the named body (`summary.get(key, {})`,
which defaults the missing key) the figure is 66. The docstring's own warning —
"publish a figure at the scope it was measured at, for the body the row names" —
is what caught it in this gate, and it holds.

The line probe rendered all 72 cells under a `sys.settrace` line tracer over
`_render_caveats_section`'s code object. Only lines 1017-1022 (the
`performance_failed` body) never execute. The not-stale and absent-scoring-model
arms have no body today, so no line probe can see them; both were tested by
rendering instead (§2).

## 2. The blocking finding

### B1 — "none is reachable from a correct implementation" is false four times

Both statements:

- `tests/test_report_discovery_lines_are_true.py:695-700` — "Gate 29 measured
  four such arms at 0 of 223 and none is reachable from a correct
  implementation: `if performance_failed:` (the tooling-failure wording of the
  first omission, which needs performance absent AND the flag set), the
  not-stale arm of Data sources, the absent-`scoring_model_version` arm of the
  covered block, and `if performance and not offsite:`."
- `docs/functional-specification.md:4878-4883` — the same four, with
  "Four such arms are measured at 0 of 223 and none is reachable from a
  correct implementation".

The parenthetical in item 1 states the condition that makes it reachable:
`performance_failed` is set exactly when `performance` is `None`, at
`api/routers/crawl.py:3464-3468`, and is threaded through `crawl.py:3543` and
`report_generator.py:1814`. It is not a hypothetical state; it is the state the
export produces when `build_page_priority` raises, which is why the wording
exists at all.

The renders, from `_reachable_probe.py` / `_reachable_probe2.py` in the gate30
copy, using the real `generate_pdf_report`:

```
performance_failed arm rendered: True
  (and the 'no data supplied' wording absent): True
Data sources block rendered: True
staleness line rendered: False          <- is_stale False, the fresh-data arm
off-site 'not supplied' caveat: True    <- performance present, offsite absent
absent-scoring_model arm rendered: True <- legacy job, scoring_model_version None
  covered block still present: True
```

Each of those jobs is a shape the product writes: a report after a ledger read
failure, a report over fresh Search Console data, a report over a legacy row,
and a report with performance data but no Links report. None requires a fault in
the test or an impossible field combination.

The consequence is not cosmetic. The 72 cells render none of these arms — that
is the honest half of the paragraph and it is true. But the sentence explains
the absence by saying no reader can be there, and a reader can. A future edit
that emits a discovery claim under `if performance_failed:` (or on the
not-stale else-arm) would ship to those readers with all 223 tests green. In a
document whose nine rounds have been about exactly this — a sentence wider than
the oracle below it — the closing sentence is the one that removes the
pressure to fix the hole.

### B2 — one of the four "arms" is not a branch, and the count contradicts the sentence above it

`if performance and not offsite:` does not appear anywhere under `api/`:

```
$ git log --oneline -S "and not offsite" -- api/
(no output)
$ grep -rn "not offsite" api/ --include=*.py
api/services/report_generator.py:393:    if not offsite:      # _render_offsite_section, a different chapter
```

Inside `_render_caveats_section` the two facts are separate, independent
conditions: `if offsite:` (1074) and `if performance:` (1100). The conjunction
originated in 3642ab7's docstring as the example of "a claim conditional on a
MIX", and that is what it still is: a joint state, not an arm. The paragraph
says two sentences earlier that it does not cover "a combination across
conditions", then lists a combination in the enumeration of arms. So the count
is three arms and one joint state, and the spec's "Four such arms" is wrong on
its own vocabulary.

Moving it does not weaken the disclosure — the joint state is genuinely not
rendered by either shape — but it belongs under the combination clause, with the
same reachability note as B1, not among the arms.

## 3. Answers to the four questions asked

1. **Does the shipped code still do what §4.49 and §4.50 say?** Yes. The slice is
   gone from the rescan path (`crawl.py:2555-2585`), `_preflight` is uncapped
   (`engine.py:625-630`), and the same 40-directive fixture returns all 40
   through `get_summary` on both paths (8/8). The PDF emits "not found" for
   `found: False`, "found" for `True`, and nothing for `None`/absent/`{}`
   (223/223). Neither code file has changed since gate 23.

2. **Is every claim in the docstrings, §4.49/§4.50 and the P33 entry true?**
   Not every claim. True and reproduced: the 223 count and its 72+72+72+6+1
   split, the six wrapper shapes and where each comes from (including
   `get_summary`'s bare `{}` for an unknown id at `sqlite_store.py:814-818`),
   the polarity reversal of the omissions block, the three new probe figures,
   the pre-fix/guard/AttributeError figures, and the `test_pdf_section_builders`
   figure (55 collected, and none of the other PDF test files sets either key).
   False: the reachability sentence (B1) and, on the same paragraph, the phantom
   arm (B2). Three further wording failures are in §4.

3. **Is the limits list complete and honest?** It names every branch of
   `_render_caveats_section` that no cell renders — the three real ones are all
   there (perf-failed body, not-stale, absent scoring model) — so on the
   narrow question of coverage it is complete. It is not honest, for the two
   reasons above: one named item is not a branch, and the reason given for
   dismissing the other three is false.

4. **Anything that would make the dashboard or the PDF disagree with the real
   state of a site?** Nothing introduced by this batch. The batch removes the
   PDF/dashboard disagreement it was written for: for `found` `True`/`False` the
   PDF and `CategoryPanel.jsx` now agree, and for `None` the PDF is silent. The
   remaining asymmetry is on the panel side and predates the batch:
   `CategoryPanel.jsx:366,383-387` renders "No robots.txt found" for
   `found: None` (a legacy row), where the PDF now says nothing. See N3.

## 4. Non-blocking observations (wording; the decision is the user's)

1. **W1 — the docstring's "in full" list is shorter than the spec's.** The class
   docstring (684-704) says "What is still outside every oracle in this file, in
   full" and gives three limits; §4.50:4888-4889 gives a fourth — a bullet value
   in the covered block containing the `" - "` separator. That fourth is a
   false-red risk rather than a false-green one, which is presumably why it was
   left out, but the sentence says "in full".
2. **W2 — §4.50 still says "every conditional branch that data can switch"**
   (4817-4818) while the next sentence says the rich shape "removes the omissions
   block" (4824). Round 9 fixed this construction in the test file's comment
   (190-203) but not in the spec.
3. **W3 — the module docstring's history summary contradicts its own list.**
   Line 147: "none of the nine holes was in how an oracle compared." Rounds 1, 2
   and 6 as enumerated four lines above are comparison limits: a set that
   deduplicates, a label pattern's character class and claim words, and "a
   pattern over two labels and two claim words". The operational lesson is
   unaffected, and the list above the sentence is correct.
4. **N1 — a figure's body-specificity, for the record.** A mutant that raises on
   both the present-`None` wrapper and the missing key reddens 121, not 66. The
   published 66 is correct for `summary.get(key, {})`; the distinction is worth
   keeping because it is the same shape as the misattributed figures of gates
   26-28.
5. **N2 — `_OUTSIDE_RICH` is one rendering and now pins more surface than
   before.** Enriching the rich job (three coverage notes, filter note) put five
   Limits entries and four changed caveats into a single pinned string. That is
   the design, and the three new probes prove the string is sensitive. It also
   means the next body-side change to the chapter will move 36 cells at once;
   not a defect, a cost.
6. **N3 — panel/PDF asymmetry for `found: None`,** as in §3 question 4. Worth a
   `TODO.md` entry rather than a fix inside this batch: the panel's `found` test
   is the same truthiness family P33 is about, one layer out, and it is out of
   §4.49/§4.50's scope.
7. **N4 — settled, not re-raised.** The rescan test's `Spec:
   docs/pending/2026-12-01_rescan-robots-rule-cap.md` pointer is dangling
   because the file was folded and deleted; the file was never committed, so no
   history exists. Gate 21 (155) and gate 25 (235) already adjudicated this
   class of pointer as provenance under §4.46's note; this gate relies on that
   finding rather than reopening it.

## 5. Workflow compliance

| Rule | State |
|---|---|
| Micro-spec then fold | §4.49 and §4.50 present in `docs/functional-specification.md` (4635, 4738) |
| Pending file deleted | `docs/pending/2026-12-01_report-discovery-truthiness.md` deleted in 93c62f2 |
| `thresholds.md` | unchanged; no numeric bound added (the ten was never in it) |
| Issue codes / `issueHelp.js` | unchanged; parity tests green in the full suite |
| LEARNINGS / TODO / PLAN-V4.0 / CLAUDE.md | P33 added; TODO and V4 rows added; CLAUDE.md P1-P33 |
| Tests for new behaviour | 223-test file, 8-test cap file, both in the suite |
| Unpushed | 20 commits, all this batch |
| Working tree | clean before; this gate adds only its own untracked file; no stash/checkout/restore/reset/clean/worktree |

## 6. State after this gate

- Verdict REJECTED on B1+B2, a claim about the fix. The code, the suite, the
  §4.49 behaviour, the §4.50 behaviour and the workflow are approved.
- B1 is not a code defect and not a hole the batch created: the arms were
  untested before round 9 too. It is the sentence that decides whether anyone
  will close them, and it says the opposite of the truth.
- W1-W3 are prose. If the user judges B1 acceptable as written, this gate's
  objection is spent on a sentence, not on behaviour — but the sentence would
  then still be false, and five of the nine prior rejections were on exactly
  that ground.
- The gate file is `docs/cycles/2026-12-02_robots-cap-gate30-qa-gate.md`,
  untracked and unpushed.
