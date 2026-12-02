# Robots-rule cap — QA gate, `origin/main..HEAD` (2 commits)

**Range:** `7571b20..HEAD` — `ee758ef` (delete the cap, add 8 tests),
`bd40e02` (fold into the spec, spec the PDF truthiness defect).
**HEAD:** `bd40e02`. **Base:** `origin/main` = `7571b20`.
**Reviewer:** external QA gate. Read-only on the live tree: no
`stash`/`reset`/`checkout`/`restore`/`clean`/`worktree`, no tracked file written.
Mutants were built in `git archive HEAD | tar -x` copies under
`~/.hermes/cache/scratch/` (`ttoad-gate21`, `ttoad-base`). The tree was clean
before the review; afterwards the only change is this untracked report.

**Verdict: REJECTED.** The code change and the eight tests are correct and
constrained; six mutants were caught, and the end-to-end path no longer caps the
list. The rejection is on two false statements in the fold — one of them the
exact stale-status shape the commit set out to remove — plus one precision note
that does not block.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED — code and tests approved; two documentation claims block.

Range:    7571b20..HEAD (2 commits: ee758ef, bd40e02)
Suite:    6717 passed, 3 skipped, 2 deselected, 22 warnings in 2394.55s, EXIT 0
          (a first run under load average 40 flaked one wall-clock assertion:
          tests/test_regex_performance.py::TestEmailRegexPerformance::
          test_af12_long_unbroken_token_is_linear[400000], 3.06s > 1.0s.
          It passed 3/3 in isolation immediately after — 4 passed, 0.42s each —
          and api/crawler/parser.py is byte-identical to origin/main. The second
          run above is the clean reproduction of the commit's claim.)
Frontend: 55 files / 427 tests passed, EXIT 0 (6.78s). An earlier run under the
          same load timed out 14 tests in 176s; no frontend file is in the range.
Tests:    new file 8 passed (live and archive copy); spec-count test 18 passed
          (17 at base); collection 6712 -> 6722 (+10: 8 tests, 1 declared-
          dependencies param, 1 spec-count param; the self-count 17 -> 18).
Mutants:  rebuilt in a git-archive copy, exact single-site anchors asserted:
          M1 rescan cap restored          5/8 red
          M2 both implementations capped  4/8 red (parity test GREEN)
          M2b _preflight capped only      2/8 red (parity + "neither")
          M3 rescan filter keeps comments 6/8 red (vacuity guard among them)
          M3b both filters keep comments  5/8 red (parity test GREEN)
          M4 cap moved into get_summary   5/8 red
Tree:     thresholds.md, issue-codes.md, issueHelp.js untouched; TODO 38 -> 40
          re-derived (40 top-level items at HEAD); the pending PDF spec exists
          and is unimplemented; static scan clean; no WP, auth, SSRF or GUI
          surface in the range.

BLOCKING

B1  docs/functional-specification.md:4142-4146 (section 4.46) still says:
    "**Not resolved here.** The rescan path still truncates the rule list to
    ten ... the resolution is a product decision — show all, or say '10 of 40'
    — carried in TODO.md."
    The slice was deleted in ee758ef and section 4.49 says so. The fold
    rewrote the identical paragraph in section 4.45 and missed this copy, so
    the canonical master now states both that the cap is gone and that it is
    live. Replace the paragraph with:

    **Closed on 2026-12-01.** The rescan path truncated the rule list to ten,
    with nothing saying how many were dropped, so a site with forty directives
    showed forty after a crawl and ten after a rescan (P13 plus P2/P9). The
    product decision was taken on 2026-12-01 — show all — and
    `robots_rules[:10]` is deleted. Section 4.49 records the change, including
    the count label this paragraph did not mention; the remaining P13 item is
    the extraction of the shared filter, carried in `TODO.md`.

    (Section 4.49's "Section 4.45 carried this ..." sentence should then read
    "Sections 4.45 and 4.46 carried this ...".)

B2  docs/functional-specification.md:4686-4687 says the second parity test
    "is the only test that fails if a cap is added to `_preflight` too".
    Measured: capping both implementations reddens four of the eight tests
    (the three rescan-content tests plus "neither"); capping `_preflight`
    alone reddens two ("parity" and "neither"). The sentence is true only of
    the two parity tests, and it contradicts the 4-of-8 figure eight lines
    below it (4689-4691). Replace with:

    "... answer — that one fails when a cap is added to `_preflight` as well,
    even though the parity test above stays green (four of the eight tests
    fail in that state), which was measured rather than assumed."

NOT BLOCKING

N1  docs/functional-specification.md:4692-4693: "the filter keeping every line
    including comments (6 of 8 ...)" reproduces only when the mutation is
    applied to the rescan filter. Applied to both filters it reddens 5 of 8
    (parity stays green). Name the site, e.g. "the rescan filter keeping every
    line ... (6 of 8; applied to both filters this is 5 of 8)".

Do not implement docs/pending/2026-12-01_report-discovery-truthiness.md until
approved. B1/B2 need only a documentation commit and a re-gate; no production
code or test change.
```

---

## What was attacked

### 1. Do the new tests constrain what they claim?

Yes for the cap, and the file-measurement test is load-bearing, not
decorative. The parity test alone is insufficient: with both implementations
capped it stays **green** (M2) because both lists are ten. It is
`test_neither_implementation_caps_the_list`, which measures each side against
the forty-directive file, that reddens. Restoring the cap to the rescan path
only reddens five (M1); moving the cap downstream into `get_summary` also
reddens five (M4), which is the claim that reading through the summary — the
panel's actual path — catches a cap the response does not show.

The tests also cannot pass vacuously: the fixture-size test pins forty
directives, the comment-count test pins the file's two comments, and the
comments-only test fails if the filter is changed to keep comment lines (M3,
where it is one of the six red). The read-back is through
`store.get_summary(...)["robots_txt"]["rules"]`, the same object the
`/results` and `/category` endpoints return and `CategoryPanel` renders.

The one claim the tests do **not** support is the spec's "only test" sentence:
with `_preflight` capped as well, four tests fail, not one (B2).

### 2. Are the four mutant red-set figures correct at the stated scope?

At the stated scope — this test file alone, in an archive copy — yes:

| Mutant | Site | Red | Red set |
|---|---|---|---|
| M1 | rescan cap restored | 5/8 | all-forty, count, last, parity, neither |
| M2 | both implementations capped | 4/8 | all-forty, count, last, neither — **parity green** |
| M2b | `_preflight` capped only | 2/8 | parity, neither |
| M3 | rescan filter keeps comments | 6/8 | M1's five + comments-only vacuity guard |
| M3b | both filters keep comments | 5/8 | all-forty, count, last, comments-only, neither — parity green |
| M4 | cap in `get_summary` | 5/8 | all-forty, count, last, parity, neither |

M1 and M4 produce the same five red test names at different sites; the count
alone does not distinguish them, and the spec distinguishes them by site, so
that is sound. The only figure whose *description* is under-specified is M3
(N1). There is no "equal count, wrong measurement" here: each mutation was
rebuilt with its anchor asserted single-occurrence, and the archive was
restored between runs.

### 3. Every count and status claim in the touched documents

- `(8 tests)` — 8 collected; 8 pass. ✅
- "Fixture is forty directives" — 38 `Disallow` + `User-agent` + `Sitemap` = 40; test 6 pins it. ✅
- `TODO.md` 38 → 40 — 38 top-level items at base, 40 at HEAD; header 40. ✅
- Self-count 17 → 18 — `test_spec_test_counts_are_real.py` collects 18 at HEAD, 17 at base; 18 pass. ✅
- "Suite 6717 passed, 3 skipped, 2 deselected" — clean run reproduces exactly; collection 6722 = 6717 + 3 + 2. ✅
- `PLAN-V4.0.md` Item 9.3 "deliberately has no row" — no prior row; `5941f9e` is
  dated 2026-12-01, is titled "both generators are a list of sections, and
  nothing moved", touched both generators, and added builder tests. The note is
  a status explanation, not a count, and it is accurate. ✅
- `LEARNINGS.md` fix-log entry — the ten was never in `thresholds.md`; the panel never truncated; `_preflight` has never sliced (`git log -S "_robots_rules[:10]"` empty). ✅
- `thresholds.md` unchanged — no robots/directive entry exists to change. ✅
- The dangling `docs/pending/2026-12-01_rescan-robots-rule-cap.md` citation is **not** a finding: section 4.46's own note (4148-4154) documents that `docs/pending/` markers are provenance and that 75 of 87 targets have been folded and removed. ❌ not a defect
- Section 4.46's "still truncates" paragraph — **false at HEAD** (B1). ❌
- Section 4.49's "only test" sentence — **false** (B2). ❌

### 4. Any route by which a cap or truncation still exists?

None for the rule list, end to end:

- `api/crawler/engine.py:627-630` — `_preflight` appends every non-blank,
  non-comment line; no slice (history confirms it never had one).
- `api/routers/crawl.py:2566-2569` — the rescan now does the same; the slice
  is gone.
- `api/routers/crawl.py:936`, `2706-2707`, `2727-2728` — the full list is
  persisted; `api/services/sqlite_store.py:899-902` rebuilds it and
  `get_summary` returns it whole.
- `api/routers/crawl.py:1647` / `1714` — `/results` and `/category` pass the
  same `summary` through.
- `frontend/src/components/CategoryPanel.jsx:372-379` — the disclosure prints
  `{rules.length} rules` and the `<pre>` scrolls (`max-h-48 overflow-y-auto`);
  the height bound is visual, not a slice, and predates the change.
- PDF (`api/services/report_generator.py`) and Excel
  (`api/services/excel_generator.py`) both receive the whole `summary` from
  `get_summary`; neither renders the rule list, so neither can truncate it.
- `api/routers/utility.py` `/robots` returns `raw_text` uncapped — a different
  surface, not the rules list.
- Failure path: `engine.py:879` sets `robots_txt_found=False, rules=[]` when
  the crawl aborts early. That is a "not measured" state rendered as "no
  robots.txt found", not a truncation; it predates this range and is outside
  the cap decision.

The remaining false statement about discovery in the exports is the PDF's
truthiness bug, not a cap, and it is specced (below).

### 5. Was "spec it, do not fix it" right for the PDF defect?

Yes. It is a different defect in a different file, found while measuring, not
caused or worsened by deleting the slice; the PDF never printed the rule list,
so section 4.49's claim is unaffected by it. CLAUDE.md's gate waiver covers the
gate's own finding and explicitly excludes adjacent work found while fixing it,
so a pending spec plus a stop is the sanctioned path. I reproduced the defect
against the real `_render_caveats_section`: with
`robots_txt={"found": False, "rules": []}` and `sitemap={"found": False, ...}`
the document prints `- robots.txt: found` and `- XML sitemap: found`; the same
with `found=None`. It is real, and it stays in
`docs/pending/2026-12-01_report-discovery-truthiness.md` (status: pending
approval) until the user approves it.

Shipping the cap fix did not require blocking on it. The only interaction is
rhetorical: section 4.49 says the dashboard now tells the truth about the
robots list, while the PDF still tells a different untruth about a different
fact. That is a backlog item, not a regression in this range.

---

## Evidence

| # | Command / check | Result |
|---|---|---|
| 1 | `git status --short`; `git log --oneline origin/main..HEAD` | clean; `ee758ef`, `bd40e02` |
| 2 | `git show --stat ee758ef bd40e02` | crawl.py −1/+8 + test +188; 5 docs files |
| 3 | `./venv/bin/python -m pytest tests/ -q -p no:cacheprovider` (run 1) | 1 failed, 6716 passed, 3 skipped, 2 deselected, 1761.08s, EXIT 1 |
| 4 | failing test in isolation ×3 | 4 passed in 0.42s each; direct `_EMAIL_RE.search("x"*400000)` 0.061-0.080s CPU |
| 5 | `git diff origin/main..HEAD -- api/crawler/parser.py` | 0 lines |
| 6 | full suite (run 2) | **6717 passed, 3 skipped, 2 deselected, 2394.55s, EXIT 0** |
| 7 | `npx vitest run` (clean) | 55 files / 427 tests passed, 6.78s, EXIT 0 |
| 8 | `pytest tests/test_rescan_shows_every_robots_directive.py` | 8 passed (live); 8 passed (archive) |
| 9 | `pytest tests/test_spec_test_counts_are_real.py` | 18 passed |
| 10 | `--collect-only` base vs HEAD | 6712 (6710 selected) → 6722 (6720 selected); +10 |
| 11 | mutation harness, archive copy | M1 5/8; M2 4/8 (parity green); M2b 2/8; M3 6/8; M3b 5/8; M4 5/8 |
| 12 | TODO top-level item count, base vs HEAD | 38 → 40, header matches |
| 13 | `git diff origin/main..HEAD -- docs/thresholds.md docs/issue-codes.md frontend/src/data/issueHelp.js` | empty |
| 14 | static scan over added lines (`os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, secrets) | no matches |
| 15 | `_render_caveats_section` probe with `found=False` and `None` | both print "found" — pending spec's defect confirmed |
| 16 | grep for remaining slices/caps on the rules list | none between filter, store, summary, panel, exports |
| 17 | `git log -S "_robots_rules[:10]" -- api/crawler/engine.py` | empty (never capped) |
| 18 | `docs/functional-specification.md:4142-4146` | stale "still truncates" paragraph (B1) |
| 19 | `docs/functional-specification.md:4686-4693` | "only test" contradicts 4-of-8 (B2); 6-of-8 site unspecified (N1) |

Warnings in the green run are pre-existing deprecations (`slowapi`
`asyncio.iscoroutinefunction`, `Query(regex=...)`, fpdf2 `ln=True`); none
originates in this range.

---

## Findings

**Blocking**

- **B1** — `docs/functional-specification.md:4142-4146` (§4.46): stale
  "Not resolved here. The rescan path still truncates the rule list to ten …
  the resolution is a product decision … carried in TODO.md." The cap is
  deleted and §4.49 says so. The fold corrected the same paragraph in §4.45
  and missed this copy; the canonical master now contradicts itself. Replace
  with the text in the paste block (and update §4.49's "Section 4.45 carried
  this" to "Sections 4.45 and 4.46 carried this").
- **B2** — `docs/functional-specification.md:4686-4687` (§4.49): "that one is
  the only test that fails if a cap is added to `_preflight` too." Measured:
  both capped = 4 red; `_preflight` alone = 2 red (parity + neither). True
  only of the two parity tests, and contradicted by the 4-of-8 figure eight
  lines below. Replace as in the paste block.

**NOT BLOCKING**

- **N1** — §4.49:4692-4693: the 6-of-8 figure for "the filter keeping every
  line including comments" reproduces at the rescan site only; mutating both
  filters gives 5 of 8 (parity green). The number is real; the site is not
  named. Add "(applied to both filters this is 5 of 8)" or name the rescan
  filter.
- The suite's first-run failure is a wall-clock flake under a load average of
  40 from unrelated `EPModel` processes, not a regression: the module is
  byte-identical to base, the isolated test passes 3/3, and run 2 is green at
  the commit's exact figure. No action.
- The frontend's first-run 14 timeouts were the same resource contention
  (176s vs 6.78s for the clean run); no frontend file is in the range. No
  action.

---

## State

- Live tree: clean before the review; only this untracked report added. No
  `git stash`, `checkout`, `restore`, `reset`, `clean`, or `worktree` was
  issued; no tracked file was written.
- Scratch: `~/.hermes/cache/scratch/ttoad-gate21` (HEAD archive),
  `ttoad-base` (origin/main archive), `run_mutants.py`, `tt-gate-suite2.log`.
- Code verdict: **approved**. Test verdict: **approved, and the cap is
  constrained end to end**. Fold verdict: **rejected on B1/B2**; a
  documentation-only correction and re-gate closes it.
- `docs/pending/2026-12-01_report-discovery-truthiness.md` remains
  **pending approval**; do not implement it in the correction commit.
