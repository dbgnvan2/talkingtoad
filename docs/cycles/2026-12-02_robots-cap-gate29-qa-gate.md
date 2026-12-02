# QA Gate 29 — robots-rule cap / report discovery lines (2026-12-02)

**Verdict: REJECTED.** Code approved and unchanged. Gate 28's B1 is closed: row 13
now measures 12 of 223 from the body that contradicts the block, and all 25 published
figures reproduce exactly, one pass, control green. Gate 28's B2 is closed at the level
it was raised — E1-E4 now redden 36 / 66 / 36 / 36. But the coverage description that
replaced it is still not closed: six single-condition states render no cell in the new
72-cell grid, each carries a false discovery claim into a real job's PDF, and each is
green across all 223. The sentence that would exclude them — "Each branch is on in
'rich' and off in 'plain'" — is false, and the limits paragraph that claims
completeness does not name them.

Range: `origin/main..HEAD`, 18 commits, `7571b20..3642ab7`. Tree clean, 18 unpushed.
No working tree was mutated: every mutant ran in `git archive HEAD` copies
(`g29copy`) under `/Users/davemini/.hermes/cache/scratch/`.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — do not take up the next item.

Range: origin/main..HEAD, 18 commits, 7571b20..3642ab7 (HEAD 3642ab7).
Code: APPROVED. report_generator.py is unchanged since 93c62f2; crawl.py since
ee758ef. Gate 28's B1 is closed: "a claim after the omissions block
contradicting the block above it" measures 12 of 223, and the 12 red tests are
the six r-notfound cells in each job shape. All 25 figures in the table (and the
two identical rosters in the file docstring and LEARNINGS) reproduce exactly at
223 in one pass; control 223 passed. Gate 28's B2 is closed at the level it
was raised: the four escape probes now redden 36 / 66 / 36 / 36. Suite 6942
passed / 3 skipped / 2 deselected, exit 0; frontend 427/427; 223 tests
collected (72 + 72 + 72 + 6 + 1).

B1 — the limits paragraph is not complete, and the sentence that justifies it
  is false. The paragraph's unit is the optional block: "plain, with every
  optional branch of the caveats chapter off, rich with every one of them on",
  then the blocks are named. On that vocabulary, six conditions each nested one
  level inside one of those blocks render in neither shape. Each was applied to
  the HEAD copy, each is 0 of 223, and each prints "- XML sitemap: present" into
  a PDF whose sitemap wrapper is {"found": None} -- the reader is told the
  sitemap exists when nothing looked:

    X1  if _orphan_note:            inside Limits          truncated crawl    0
    X2  if _sitemap_note:           inside Limits          declared, missed   0
    X3  if _analysis_note:          inside Limits          partial scan       0
    X4  if performance_failed:      inside omissions       perf read failure  0
    X5  if not is_stale            inside Data sources    FRESH data         0 *
    X6  else: of scoring model     inside covered block   legacy job         0 *

  X1-X4 are claims inside branches the shipped code already has. X5 and X6 are
  the same shape on a negated condition and the bullet's false arm; the probe
  adds the arm, so treat them as a forecast rather than a live branch.

  Bullet 2 ("a combination of caveats branches that neither job shape
  realises") does not admit these. Each is conditional on ONE block, not a mix
  like `if performance and not offsite:` -- which I measured too, and it is 0 as
  the paragraph says. What makes them unrendered is that the rich job leaves the
  block's entries empty, which is not a combination of branches.
  §4.50:4872 "Each branch is on in 'rich' and off in 'plain', so a claim
  conditional on any single branch is rendered in one of the two" is therefore
  false, and :4864 "the list is meant to be complete" with it. The omissions
  block also makes the polarity backwards: it is rendered in plain, never in
  rich, which is the opposite of the sentence.
  The rich shape renders 2 of the Limits block's 5 entries (image cap, filter
  note), 1 of the omissions block's 2 wordings, and only the stale rendering of
  Data sources.
  Fix: add job shapes for these states, each with its own pinned string -- one
  "full-limits" shape (orphan_detection truncated + sitemap_coverage +
  analysis_coverage partial) closes X1-X3, plus "fresh" (is_stale False),
  "perf-failed", "legacy" (scoring_model_version None) -- or state each as a
  limit, and replace the "each branch is on in rich" sentence with the
  enumeration it actually means.

B2 — §4.50:4813 and the test docstring: "an empty dict and the key missing --
  are not produced by get_summary". get_summary returns {} when the job row is
  missing (api/services/sqlite_store.py:817-818), which makes both wrappers
  key-missing. Coverage is unaffected (both shapes are in the grid); the
  sentence is false and should name the path.

Non-blocking:
  N1  test docstring:79 says "five optional blocks" and then names six: Limits,
      the omissions block, the three measured caveats, Data sources. The
      omissions block was PRESENT in the old plain-only grid, not absent.
  N2  §4.50:4920 "one per optional block": the chapter has six conditional
      text branches; wp_audit has no row. It is covered -- a claim under
      `if _wp and _wp.get("plugins_total"):` measures 36 of 223 -- so this is
      a wording error, not a hole.
  N3  "the job axis roughly doubles every row" holds for the 21 carried rows
      (ratios 1.93-2.00). The four round-8 rows went 0 -> 36/66, not doubled:
      their branch was previously unrendered.
  N4  The spec's limits list has four entries; the class docstring's "in full"
      list has three. The " - " separator limit is in the spec only.
```

---

## 1. Range, tree, scope

| Item | Value |
|---|---|
| Commits | 18 (`7571b20..3642ab7`) |
| Files changed | 17: `report_generator.py` (+20/−6 at 93c62f2), `crawl.py` (+9/−1 at ee758ef), 2 test files, spec (+345/−12), LEARNINGS, TODO, PLAN-V4.0, CLAUDE.md (P1–P33), 8 gate files |
| Working tree | clean before; only this untracked gate file after |
| Frontend files in range | 0 |
| Code changed since the fix commits | none (`git log origin/main..HEAD -- api/services/report_generator.py` → 93c62f2 only) |

## 2. Evidence — commands run in this gate

| Check | Command | Result |
|---|---|---|
| Full suite | `./venv/bin/python -m pytest tests/ -q -p no:cacheprovider` | **6942 passed, 3 skipped, 2 deselected**, 356.28s, exit 0 |
| Target file | `pytest tests/test_report_discovery_lines_are_true.py --collect-only -q` | **223 tests collected** |
| Class split | same, grouped by `::<class>` | 72 / 72 / 73 / 3 / 3 → three oracles × 72, + 6 named, + 1 guard |
| Mutants | `g29_mut.py` in `g29copy` (`git archive HEAD`) | 25/25 figures exact; control 223 passed; mutation applied asserted count==1 and src≠orig each run |
| Reader-visibility | `g29_reach.py` in `g29copy`, `importlib.reload` per case | all six escape claims rendered into the PDF text |
| Frontend | `cd frontend && npx vitest run` | **427 passed / 55 files**, exit 0 |
| Lint | — | no `.js/.jsx` in range; eslint not applicable |
| Static scan | added lines, `*.py` of the range | no `os.system`, `shell=True`, `eval`, `exec`, `pickle`, no secret literal |
| Workflow | `git diff origin/main..HEAD -- CLAUDE.md docs/thresholds.md registry.py issueHelp.js`; `git log --diff-filter=D -- docs/pending/` | thresholds unchanged; no issue-code change; pending spec deleted in 93c62f2 |

Every mutant was rebuilt in the copy and asserted to differ from the source before it
ran; the control run of the unmutated copy passed 223/223 immediately before the set.

## 3. All 25 published figures, re-measured at 223

Every row of §4.50's table (and the identical rosters in the file docstring, line 112,
and LEARNINGS.md:334) rebuilt as its own body, one pass, `g29copy` at HEAD.

| # | Mutation (abbreviated) | Published | Measured |
|---|---|---|---|
| 1 | pre-fix code restored verbatim | 112 | **112** ✓ |
| 2 | field read, wrapper guarded | 82 | **82** ✓ |
| 3 | loop collapsed, both labels report the robots fact | 73 | **73** ✓ |
| 4 | third line `llms.txt: found`, unconditional | 72 | **72** ✓ |
| 5 | every discovery line emitted twice | 40 | **40** ✓ |
| 6 | third label carrying punctuation | 72 | **72** ✓ |
| 7 | third line `llms.txt: present` | 72 | **72** ✓ |
| 8 | third line only when robots.txt unmeasured | 48 | **48** ✓ |
| 9 | either fact measured emits both lines | 64 | **64** ✓ |
| 10 | extra claim INSIDE the covered block, exactly-one cells | 56 | **56** ✓ |
| 11 | same claim AFTER the omissions block, same cells | 56 | **56** ✓ |
| 12 | "XML sitemap: present", any unmeasured sitemap wrapper | 36 | **36** ✓ |
| 13 | claim after the omissions block contradicting the block above it | 12 | **12** ✓ |
| 14 | `None` wrapper, present or absent, read as "not found" | 81 | **81** ✓ |
| 15 | guard dropped altogether | 131 | **131** ✓ |
| 16 | only a present literal-`None` wrapper read as "not found" | 44 | **44** ✓ |
| 17 | `summary.get(key, {})` → AttributeError into a 500 | 66 | **66** ✓ |
| 18 | false claim between the chapter title and the covered heading | 36 | **36** ✓ |
| 19 | same, below the scores list | 36 | **36** ✓ |
| 20 | duplicate of a TRUE claim below that list | 12 | **12** ✓ |
| 21 | third label below that list | 72 | **72** ✓ |
| 22 | false claim inside Data sources (`if performance:`) | 36 | **36** ✓ |
| 23 | false claim on the measured-`web_vitals` branch | 66 | **66** ✓ |
| 24 | false claim on the `offsite` branch | 36 | **36** ✓ |
| 25 | false claim inside the Limits block (`if limits:`) | 36 | **36** ✓ |

**25 of 25 reproduce exactly.** Gate 28's B1 is closed.

### Red sets, where counts alone could hide a misattribution

| Rows | Counts | Red sets |
|---|---|---|
| R10 / R11 | 56 / 56 | 56 each, **overlap 24** — different cells (inside the block vs after it) |
| R18 / R19 | 36 / 36 | identical 36 (same pinned-string oracle, both plain cells): different sites, same red set — expected, not a duplicate row |
| R22 / R24 | 36 / 36 | identical 36 rich cells; different claim text |
| R23 / R25+X7 | 66 / 36 | R23 = 36 pinned + 30 whole-document (its wording matches `_LINE`), the extra 30 inside the same 36 cells; X7 36 |

R13's 12 are exactly the six `r-notfound` cells in each job shape:

```
test_the_rest_of_the_chapter_is_unchanged[plain-r-notfound+s-{found,notfound,null,nowrapper,nokey,emptydict}]
test_the_rest_of_the_chapter_is_unchanged[rich-r-notfound+s-{...}]
```

That is the round-6 `robots.txt (checked): found` body contradicting `robots.txt: not
found` in the block above, at both job shapes. The figure and the name agree.

## 4. Gate 28's four escape probes, and six that remain

| Probe | Site | Red at 223 | Published | |
|---|---|---|---|---|
| E1 | `- XML sitemap: present` inside Data sources | **36** | 36 | ✓ |
| E2 | `- robots.txt: found` on the measured-`web_vitals` branch | **66** | 66 | ✓ |
| E3 | `- llms.txt: present` on the `offsite` branch | **36** | 36 | ✓ |
| E4 | `- llms.txt: present` inside `if limits:` | **36** | 36 | ✓ |
| X7 | `- XML sitemap: present` on the present-`wp_audit` branch | **36** | (no row) | covered |
| X8 | `if performance and not offsite:` (the stated limit) | **0** | 0, as stated | ✓ |

The new axis closed the six top-level branches. It did not close their inner
conditions. Each probe below inserts the same claim — a sitemap reported present when
the summary carries `{"found": None, ...}`, i.e. nothing measured — and each is green
across all 223:

| Probe | Condition (report_generator.py) | Job state that renders it | Red |
|---|---|---|---|
| X1 | `if _orphan_note:` :988 | any crawl that hit its page limit (`orphan_detection.status = skipped_truncated`) | **0** |
| X2 | `if _sitemap_note:` :993 | sitemap declared 10 URLs, 4 not fetched | **0** |
| X3 | `if _analysis_note:` :996 | partial scan (`analysis_coverage.mode = partial`) | **0** |
| X4 | `if performance_failed:` :1014 | performance data present but unreadable | **0** |
| X5 | `if performance.get("is_stale")` :1105, negated | **fresh** performance data — the ordinary case | **0** |
| X6 | `else:` of scoring_model_version :950 | a job written before the column existed | **0** |

X1-X4 insert the claim inside a branch the shipped file already contains
(`if _orphan_note:`, `if _sitemap_note:`, `if _analysis_note:`, `if
performance_failed:`). X5 and X6 add an arm that is not there today (a negated
`is_stale`, an `else` on the scoring-model bullet); they are the same shape but a
forecast, and the finding does not depend on them.

End to end, with X1 applied and a truncated-crawl job rendered, the extracted PDF
text reads:

```
What this audit covered - Pages crawled: 4 - Findings recorded: 0 - Crawl date:
December 02, 2026 - Scoring model: 2026-08-30-r6 - robots.txt: found - XML
sitemap: present Limits reached during this crawl - Orphaned pages: NOT CHECKED
- the crawl stopped at its page limit, so the rest of the site was never fetched
```

X2-X6 produce the same inserted line in their own states (orphan/sitemap/analysis
notes, perf-failed, fresh data, legacy job). The summary in every case has
`sitemap = {"found": None}`: the false claim replaces silence, which is the defect
§4.50 exists to prevent.

## 5. Why this falsifies the published sentences

| Sentence | Location | Status |
|---|---|---|
| "the list is meant to be complete" | §4.50:4864 | **false** — X1-X6 are not in it; bullet 2 admits only a *mix* of blocks, and each escape needs one |
| "Each branch is on in 'rich' and off in 'plain', so a claim conditional on any single branch is rendered in one of the two" | §4.50:4872, test docstring:634 | **false** — the omissions block is rendered in plain and never in rich (polarity reversed), and a claim conditional on the Limits block, the omissions block or Data sources alone measures 0 |
| "'plain', with every optional branch of the caveats chapter off, and 'rich', with every one of them on" | §4.50:4816 | **false as written** — plain renders the whole omissions block; rich renders 2 of the 5 Limits entries |
| "What is still outside every oracle in this file, in full" | test docstring:625 | **false** — six measured escapes are absent from the three-item list |
| "an empty dict and the key missing ... are not produced by `get_summary`" | §4.50:4813 | **false** — `get_summary` returns `{}` for a missing job row (`sqlite_store.py:817-818`) |

### Why bullet 2 does not already admit them

Bullet 2 covers "a claim emitted only on a **combination** of caveats branches that
neither job shape realises", exemplified by `if performance and not offsite:` — two
blocks at once. X1-X6 are each conditional on **one** block or one bullet:

- X1-X3 need only the Limits block to be rendered, which it is in `rich`; what the
  rich job does not do is populate the entries. An empty entry in a rendered block is
  not a second branch.
- X4 needs only the omissions block, which `plain` renders.
- X5 negates the Data sources health line: one block, one condition.
- X6 is the false arm of a bullet in the covered block.

X1-X4 sit in branches that exist in the shipped code. X5 and X6 are the same shape
on a negated condition and on an arm the probe adds; they are forecasts, not branches
a reader can hit today, and the finding does not need them.

The one escape that *is* a mix — `if performance and not offsite:` — is the one the
paragraph names, and it measures 0, as the paragraph says. The mechanism is right;
the enumeration is what is missing.

The rest of the coverage description checks out against the code as written: 223 =
72 × 3 + 6 + 1; every oracle runs over all 72 cells; the chapter window runs from
`rindex` of the title before the covered heading to end of document with the bullets
marked and `_FOOTER` stripped; the six wrapper shapes cover the four `get_summary`
paths, the empty dict no caller produces today, and the key-missing shape (reachable
via `get_summary`'s `{}` early return); and every shape's expected bullets are
literals, not a second copy of the rule.

## 6. Workflow compliance

| Rule | State |
|---|---|
| Micro-spec then fold | §4.49 and §4.50 are in `docs/functional-specification.md` |
| Pending file deleted | `docs/pending/2026-12-01_report-discovery-truthiness.md` deleted in 93c62f2 |
| `thresholds.md` | unchanged (not in the diff); no numeric bound added |
| Issue codes / `issueHelp.js` | unchanged; parity unaffected |
| LEARNINGS / TODO / PLAN-V4.0 / CLAUDE.md | P33 added; entries added; V4 rows added; P1–P33 in CLAUDE.md |
| Tests for new behaviour | 223-test file and 8-test cap file, both in the suite |
| Unpushed | 18 commits, all this batch |
| Working tree | clean before; this gate adds only its own untracked gate file; no stash/checkout/reset/clean/worktree run |

## 7. Non-blocking observations

1. **N1 — "five optional blocks" names six.** test docstring:79 lists Limits, the
   omissions block, the three measured caveats and Data sources as "five"; and the
   omissions block was the one block that was *present* in the old plain-only grid,
   not absent. The count is defensible only if the omissions block is excluded.
2. **N2 — "one per optional block".** There are six conditional text branches in the
   chapter (Limits, omissions, Data sources, CWV wording, CMS wording, offsite
   wording). Four probe rows exist; the `wp_audit` branch has none. It is covered by
   the rich shape (X7 = 36), so this is wording, not a hole.
3. **N3 — "roughly doubles every row".** True of the 21 carried rows. The four
   round-8 rows were 0 at 115 and 36/66 at 223 because their branch was previously
   unrendered; a 0 → 36 movement is not a doubling.
4. **N4 — the two limits lists differ.** The spec lists four limits (the last is the
   `" - "` separator in a covered bullet); the class docstring's "in full" list has
   three. The `" - "` case is a false-positive risk rather than an escape, so leaving
   it out of that class is defensible — but then §4.50's "stated as limits in the
   class docstrings" overstates what the class docstrings say.
5. **N5 — E6 (duplicate of a true claim before the chapter) remains 0**, as stated.
   Nothing emits before the chapter; the limit is honest and harmless today.

## 8. State

- Code: **approved**, no change requested.
- Tests: **approved** — 25/25 figures exact, gate 28's B1 closed, gate 28's B2 closed
  at the level raised.
- Claims: **rejected** — the limits paragraph and the two sentences about branches
  are false of the oracles as written; six measured escapes, each reader-visible.
- Next action: extend the job-shape axis (or state the six limits), remove the "each
  branch is on in rich" sentence, correct the `get_summary` provenance sentence, then
  re-gate. No pending spec is to be implemented from this batch until it is approved.
