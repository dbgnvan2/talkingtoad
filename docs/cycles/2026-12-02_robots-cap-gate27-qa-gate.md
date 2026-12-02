# QA Gate 27 — robots-rule cap / report discovery lines (2026-12-02)

**Verdict: REJECTED.** Code approved and unchanged. One published figure does not
reproduce for the mutation it names, and one coverage sentence is still wider than
what the tests measure.

Range: `origin/main..HEAD`, 14 commits, `ee758ef..e1732de`. Tree clean, 14 unpushed.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — do not take up the next item.

Range: origin/main..HEAD, 14 commits, ee758ef..e1732de (HEAD e1732de).
Code: APPROVED. report_generator.py is unchanged since 93c62f2 and correct;
the one-expression fix and the chapter-wide test mechanism are right and no
code change is asked for. Suite 6834 passed / 3 skipped / 2 deselected;
frontend 427/427.

B1 — the row "the same, worded XML sitemap: present | 12 of 115" is not the
  mutant the text names. Measured at HEAD in a `git archive HEAD` copy:
    * gate 26's B2 mutant, reproduced body-for-body ("sitemap" in summary and
      (summary["sitemap"] or {}).get("found") is None, line after the
      omissions block): 18 of 115, red in s-null, s-nowrapper AND s-emptydict
      for all six robots shapes. The commit message says this mutant was
      reproduced; it reddens 18, not 12.
    * "the same [placement] reworded" (mixed state, "- XML sitemap: present"):
      16 of 115.
    * 12 is reproducible only by a third mutant that fires on a present dict
      whose found is None but NOT on the literal-None wrapper — i.e. it is
      green on the /scan-page shape this whole section exists for.
  Fix: republish 18 for the mutant the row describes (and update §4.50 table,
  the file docstring roster and LEARNINGS, all three carry 12), or name the
  narrower mutant and say which shape it excludes.

B2 — "an injected bullet anywhere else in the caveats chapter is an extra
  element whatever it says" (§4.50:4802-4805) is false, as is the test comment
  at :291-296 ("ANYWHERE in the chapter outside the covered block") and
  §4.50:4846 ("the window widened from the block to the whole chapter").
  The chapter has two unpinned ends: between the chapter title and "What this
  audit covered", and the "What the scores mean" list after the last heading
  `_chapter_blocks` uses as its bound. Measured mutants, each 115/115 green,
  each rendering a false claim on the /scan-page summary:
    P2b  "- XML sitemap: present" immediately after "Scope, Method and
         Caveats", before "What this audit covered" — 0 red. Rendered:
         "Scope, Method and Caveats - XML sitemap: present What this audit
          covered - Pages crawled: 1 ..."
    P1   the same line after the "What the scores mean" bullets — 0 red.
         Rendered: "... enquiries or revenue. - XML sitemap: present".
    P3/P4 duplicates and a third label in the same region — 0 red.
  Fix: either pin the chapter outside the covered block as one text (or extend
  the heading bounds to the chapter's real end and pin what is below), or
  narrow the three sentences to "the two blocks the class pins" and state the
  two unpinned ends as limits.

Non-blocking, same file/batch:
  N1  test :430 "These cases run the whole-document oracle over all 25 cells" —
      the grid is 36. (Gate 26's N1 was the 3x3; the 25 survives elsewhere.)
  N2  test :92 "the last two of the four outside-the-block rows" — there are
      three outside-the-block rows in that group of four.
  N3  test :36 "Five rounds ... five descriptions" and a five-item list; §4.50
      and LEARNINGS say six. The file's own history is a round short and
      contradicts the spec in the same batch.
  N4  (iv) the six-row table's per-row claims reproduce: 6 / 17 / 57 tests at
      93c62f2 / 2c610fa / 2fa9b20, and the round-5 and round-6 mutants are
      green at 17 and 57 respectively. But "Six rounds of review rejected six
      descriptions" maps six rows onto five gates (rows 4 and 5 are both gate
      25) and none onto gate 21, whose rejection was about the §4.49 fold.
  N5  test :66-67 "both oracles over the same generated grid" — the file has
      three.

Verified and not in question: 15 of the 16 figures reproduce exactly and each
is the mutation the prose names; the six-shape grid is 36 cells and all three
oracles run over it; the 115 test count; the get_summary shape claims; the
micro-spec waiver; thresholds/issue-codes untouched; no WP or GUI code.

Evidence: 6834 passed / 3 skipped / 2 deselected (294.79s, run alone); vitest
55 files / 427 tests; 115/115 on the file in a git-archive copy; static scan
clean; tree clean apart from this untracked report.
Gate file: docs/cycles/2026-12-02_robots-cap-gate27-qa-gate.md
Do not implement any pending spec until this batch is re-gated.
```

---

## Evidence (every row from this gate's own runs)

| # | Command | Output |
|---|---|---|
| 1 | `git status --porcelain`, `git branch -vv` | empty; `main` ahead 14, `origin/main` at `e1732de` |
| 2 | `git log --oneline origin/main..HEAD \| wc -l` | `14` |
| 3 | `git diff --stat ee758ef..e1732de` | 14 files, +2791/−36; code is `report_generator.py` 26 changed lines and `crawl.py` 3 (`+2/−1`, a comment cite) |
| 4 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6834 passed, 3 skipped, 2 deselected, 22 warnings in 294.79s**, EXIT 0 — matches the claim |
| 5 | `./venv/bin/python -m pytest tests/test_report_discovery_lines_are_true.py -q` | **115 passed in 8.30s** |
| 6 | same file, `git archive HEAD` copy (`gate27/base`) | **115 passed in 8.00s** — the mutants' base is green |
| 7 | `cd frontend && npx vitest run` | **55 files / 427 tests passed**, 44.03s (no frontend file in the range) |
| 8 | added-line static scan over `*.py` in the range | no `os.system` / `shell=True` / `subprocess` / `eval(` / `exec(` / `pickle` / `AKIA` / private-key header |
| 9 | `git diff --stat ee758ef..HEAD -- docs/thresholds.md api/crawler/checkers/registry.py frontend/src/data/issueHelp.js docs/issue-codes.md` | empty — no numeric bound, no issue code, no parity surface |
| 10 | `ls docs/pending/` | no `2026-12-01_report-discovery-truthiness.md`; the §4.50 snippet is folded and deleted |
| 11 | `grep -n "Adjacent" TODO.md` | header `(43)` at :361 (gate 26's N3 already verified the count) |

The full suite was started first and ran alone (no vitest or mutants concurrent);
the two wall-clock tests passed.

## Mutation re-derivation — the sixteen published rows at 115

Base: `git archive HEAD | tar -x -C ~/.hermes/cache/scratch/gate27/base` (HEAD
`e1732de`). Harness: `~/.hermes/cache/scratch/gate27/run27.py`. The mutation
bodies are gate 26's own (`run26.py` M1–M12, `probe26.py` M15, `probe26b.py`
M18, and gate 26's M13/M14), unchanged, so each figure is checked against the
mutation the prose names rather than against a re-description of it. Every
anchor asserted to occur once; every mutant asserted to differ from the source
and to contain its added line. No live file was edited; `git status` was clean
before and is clean apart from this report after.

| # | Row (as published) | Published | Measured | Match |
|---|---|---|---|---|
| 1 | original truthiness bug restored | 58 | **58** | yes |
| 2 | the field read but the wrapper guarded | 42 | **42** | yes |
| 3 | the loop collapsed, both labels reporting the robots.txt fact | 37 | **37** | yes |
| 4 | a third discovery line (`llms.txt: found`) unconditional | 36 | **36** | yes |
| 5 | every discovery line emitted twice | 20 | **20** | yes |
| 6 | a third line whose label carries punctuation | 36 | **36** | yes |
| 7 | a third line claiming in other words (`llms.txt: present`) | 36 | **36** | yes |
| 8 | a third line only when robots.txt is unmeasured | 24 | **24** | yes |
| 9 | either fact measured emits both lines | 32 | **32** | yes |
| 10 | an extra claim inside the covered block in a mixed state | 24 | **24** | yes |
| 11 | the same claim after the omissions block, same wording | 24 | **24** | yes |
| 12 | the same, worded "XML sitemap: present" | 12 | **18** | **no** |
| 13 | a claim after the omissions block contradicting the block | 6 | **6** | yes |
| 14 | any `None` wrapper, present or absent, read as "not found" | 41 | **41** | yes |
| 15 | only a present literal-`None` wrapper read as "not found" | 22 | **22** | yes |
| 16 | `summary.get(key, {})`, AttributeError into a 500 | 33 | **33** | yes |

Fifteen of sixteen reproduce exactly, including the four rows gate 26 rejected
and the two rows the chapter comparison bought (24 and 24 outside the block;
41 and 22 for the two `None` encodings). The red sets also match the prose: the
inside-block mutant is block-only, the after-omissions mutants are
rest-of-chapter-only, and the AttributeError mutant is red in 11 cells × 3
oracles.

### B1 — where 12, 16 and 18 come from

All three constructions were run at 115, each in its own copy:

| Construction | Red | Red set |
|---|---|---|
| gate 26's B2 mutant, reproduced body-for-body: `if "sitemap" in summary and (summary.get("sitemap") or {}).get("found") is None: _para("- XML sitemap: present")` after the omissions block | **18** | `s-null`, `s-nowrapper`, `s-emptydict` × all six robots shapes |
| mixed state (`(_r is None) != (_s is None)`), same line, same placement | **16** | the 16 mixed cells |
| `_s_info = summary.get("sitemap"); if _s_info is not None and _s_info.get("found") is None` — present dict only | **12** | `s-null` and `s-emptydict` × six robots shapes |

12 is the third construction. It excludes `s-nowrapper` — the literal `None`
wrapper, which is the /scan-page arrival shape the six-shape grid was rebuilt
for and the shape §4.50's own paragraph is about. The published row is
"the same, worded …", and "the same" is the mixed-state mutation in the row
above; that mutant measures 16 with this wording, and gate 26's B2 mutant
measures 18. Neither is 12.

The defect is the one gate 26's B1 named: a figure attached to a neighbouring
mutant rather than to the one described. The suite is not weaker for it — the
suite reddens the mutant 18 times — the published number is simply not the
number for that mutation. It appears in three places that must move together:
the file docstring roster, §4.50's table, and LEARNINGS' figure list.

## (ii) A change wrong for the reader that passes all 115

The two ends of the caveats chapter are not in any oracle's window. `_HEADINGS`
splits the chapter at four headings and the last one, "What the scores mean",
"bounds the chapter and gets no list of its own" — so the text below it is
never compared, and the text above the first heading is never compared either
(`_chapter_blocks` starts at `text.index(_HEADINGS[0])`).

Four mutants, each 0 red of 115, each built in a copy:

| Probe | Placement | Wording | Red |
|---|---|---|---|
| P2b | immediately after `chapter_title("Scope, Method and Caveats")`, before "What this audit covered" | `- XML sitemap: present` (when the sitemap wrapper is unmeasured) | **0** |
| P1 | after the "What the scores mean" bullet list | `- XML sitemap: present` (same condition) | **0** |
| P3 | after the "What the scores mean" list | `- robots.txt: found` (duplicate of the true claim) | **0** |
| P4 | after the "What the scores mean" list | `- llms.txt: present` (third label) | **0** |

Rendered text, extracted from the generated PDF on the /scan-page summary
(`robots_txt` measured, `sitemap` the literal `None`):

```
P2b: ... Page 3/5 TalkingToad SEO Audit - 2026-12-02 Scope, Method and
     Caveats - XML sitemap: present What this audit covered - Pages
     crawled: 1 - Findings recorded: 0 - Crawl date: ...

P1:  ... Citability grade: how quotable a page is likely to be to an answer
     engine. - All of these are prioritisation aids. None of them forecasts
     rankings, traffic, enquiries or revenue. - XML sitemap: present
```

Both tell a single-page-scan reader the sitemap is *present* when nothing
measured it — the P31 false positive §4.50 exists to prevent, one placement
over. `_LINE` does not match "present", so the whole-document oracle is blind
to both; the block oracle's window starts at the covered heading, and the
rest-of-chapter oracle stops at "What the scores mean".

The sentences this falsifies:

- `docs/functional-specification.md:4802-4805` — "a **rest-of-chapter**
  comparison … so an injected bullet anywhere else in the caveats chapter is
  an extra element whatever it says".
- `docs/functional-specification.md:4844-4846` — "the window widened from the
  block to the whole chapter rather than described".
- `tests/test_report_discovery_lines_are_true.py:291-296` — "Pinned in full so
  a discovery claim injected ANYWHERE in the chapter outside the covered block
  shows up, in any wording and under any label".
- The commit message: "An injected bullet anywhere in the chapter is now an
  extra element whatever its label, wording or claim."

The class docstring at :464-467 is narrower and survives: "these two blocks are
pinned in full, so an injected bullet anywhere in them …". The comment above
the constants and §4.50 are the wider sentences.

A defender could say "the last heading bounds the chapter, so text below it is
outside the chapter". That does not save P2b, which sits between the chapter
title and the first heading, before any bound. And "What the scores mean" is
rendered by the same `_chapter_caveats_section` under the same
`chapter_title("Scope, Method and Caveats")`; the reader sees it as part of
the chapter.

## (iii) The sixteen figures

Above. Fifteen reproduce exactly and are the mutations the prose names; the
twelfth does not (18 for the named mutant, 16 for the reworded neighbour, 12
only for a narrower mutant). I did not accept any count on trust: each was
produced by running the stored gate-26 body against this file at HEAD.

## (iv) The six-round table

Each row's claim and its "what passed" were checked against the gate reports
and against the test file at the commit each round rejected:

| Round | Claim as published | Verified |
|---|---|---|
| 1 | per-label set tests catch an extra line; `llms.txt: found` passed all six | file at `93c62f2` collects **6**; gate 22 rejected exactly this sentence |
| 2 | general label pattern "closed over any label"; punctuation / third claim word / unrendered state passed | gate 23's three escapes; file at `c79cd8c`/`bd11eeb` |
| 3 | bullet enumeration over five chosen states; /scan-page (measured, not measured) was not among them | `bd11eeb` `_STATES` holds five joint states; gate 24 rejected it |
| 4 | 3×3 grid of values; literal-`None` wrapper passed | gate 25 N1; `2c610fa` `_R`/`_S` are value dicts |
| 5 | whole-document tests "cover a claim outside the block"; mixed state passed **all 17** | file at `2c610fa` collects **17**; gate 25's mutant re-run here: **17 passed** |
| 6 | whole-document oracle "sees a false claim wherever printed"; both B2 wordings passed **all 57** | file at `2fa9b20` collects **57**; gate 26's mutant re-run here: **57 passed** |

So the per-row history is accurate. Two bookkeeping inaccuracies:

- "Six rounds of review rejected six descriptions of this coverage" maps six
  rows onto five gates — rows 4 and 5 are both gate 25 — and none onto gate
  21, whose two findings were about the §4.49 fold, not this coverage.
- The test file's own module docstring still says "Five rounds … five
  descriptions" and lists five, ending at gate 25's finding. It omits the round
  this commit exists to close, and contradicts §4.50 and LEARNINGS in the same
  batch.

## (i) Other sentences wider than measured

Only B2. The covered-block sentence ("a bullet under any label, with any
punctuation, in any wording, inside that block") holds: the block comparison is
the complete list. The whole-document sentence ("a claim in that wording
wherever in the document it is printed") holds: it is a set over the whole
extracted text. The `_VOLATILE`, `" - "` and outside-chapter limits are stated
as limits and are true.

Three stale figures are narrower than measured rather than wider, and are
listed as N1–N3: "all 25 cells" (the grid is 36), "the four outside-the-block
rows" (three), "Five rounds" (six).

## Compliance

- **Code**: `report_generator.py` untouched since `93c62f2`;
  `git diff 93c62f2..HEAD -- api/` is `crawl.py` +2/−1, a comment citing
  §4.49 instead of the deleted pending snippet. No code change is asked for.
- **Micro-spec**: gate-driven fixes in a gate loop; the waiver applies. The
  §4.50 snippet was folded into the functional spec and deleted at `93c62f2`;
  no pending snippet is open for this change.
- **Protected files**: §4.50 is in the master (updated at completion);
  `docs/thresholds.md` unchanged — no numeric bound changed.
- **Issue codes**: no registry change; no `issue-codes.md` / `issueHelp.js`
  work. The `CLAUDE.md` P1–P32 → P1–P33 bump matches LEARNINGS' new P33 row.
- **WordPress / GUI**: no WP-touching and no frontend file in the range.
- **Static scan**: clean on added lines.
- **Pushes**: 14 commits unpushed — expected in the gate loop; nothing awaiting
  approval.

## State

REJECTED on B1 and B2, both claims, neither code. The suite is stronger than it
was at gate 26 and catches 15 of 16 published mutants at the published figures;
the sixteenth is red too, at a different number. The chapter-wide oracle closed
the hole gate 26 found for the two blocks it pins, and left the two ends of the
chapter open while the prose says it did not. Independent of those two fixes,
N1–N3 are stale figures in the same file and should move with the next touch.
Do not start the next item until this batch is re-gated.
