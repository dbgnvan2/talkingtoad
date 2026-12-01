# Phase 9 Gate 14 — QA gate, `4505785..HEAD` (1 commit)

**Range:** `5941f9e` (`4505785..HEAD`, one commit)
**HEAD:** `5941f9e168ddebc30543945e6e2cdd9bace790dc`
**Reviewer:** external QA gate. Read-only `git`; every mutation and probe run in a
`git archive` scratch copy under `~/.hermes/cache/scratch/gate14/`; no tracked file
touched — `git status --porcelain` empty before and after.
**Verdict:** **REJECTED** — the decomposition itself is behaviour-preserving and the
equivalence claim survives every attack I could build, but §4.48 publishes two line
counts measured with two different rulers inside one before/after table, plus a
coverage sentence that is false by two omissions. The commit message carries a third
stale figure.

The single most important result: **the output did not change.** I reproduced it
independently — 6 workbook fixtures, all 23 zip entries byte-identical; 7 PDF fixtures,
every page's text identical; the nine extracted bodies are verbatim AST slices of the
old function. The rejection is on the reporting, not the refactor.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED
Range: 4505785..HEAD (1 commit, 5941f9e)
Suite:    6674 passed, 3 skipped, 2 deselected, 22 warnings in 375.14s, EXIT 0
          (baseline 4505785: 6612 collected, 2 deselected -> 6610 selected;
           6607 passed, so "up 67 from 6607" is exact)
Frontend: 55 files / 427 tests passed, EXIT 0
Behaviour: independently reproduced as unchanged --
          xlsx: 6 fixtures, 23/10/21/16/22/21 zip entries, every entry byte-identical
          pdf : 7 fixtures, 24/4/16/23/22/22/4 pages, every page text-identical
          AST : 9/9 extracted bodies are verbatim, in-order, non-overlapping slices
          control: a one-cell mutant and a one-title mutant are both detected

BLOCKING
  B1  §4.48's line table mixes two rulers. Before column = wc -l (526 / 1,732),
      after column = the trailing-empty-line count (639 / 1,807). Both files end
      with a newline, so under ONE ruler the growth is 526 -> 638 and
      1,732 -> 1,806. Publish 638 and 1,806 (or rename both columns to the
      trailing-empty-line convention: 527 -> 639 and 1,733 -> 1,807 -- but
      every other figure in the repo is wc -l).
      The commit message repeats 639 and 1,807.
  B2  §4.48: "It reaches 12 of the report's sections and names the ones it does
      not." The golden fixture passes no `offsite` and no `wp_audit`, so Off-Site
      Authority and WordPress Configuration are not reached -- and neither is in
      the test module's "does NOT reach" list. Add both, or drop "names the ones
      it does not".
  B3  Commit message: "189 report tests". At HEAD the report test files collect
      219 (158 pre-existing + 31 + 30). 153 is correct as the pre-item baseline
      (measured at 2eb6d10^); 189 is 153 + 31 + 5, a count taken before
      test_pdf_section_builders.py existed. §4.48's own 31/30/5/153 are all right.

NOT BLOCKING (see file): N1 "no test had ever asserted the name" is false --
_XLSX_SHEETS in the golden test, present at 4505785, names "Ai Readiness1".
N2 excel orchestrator guard message describes 13 statements; the body is 15.
N3 the PDF rendered-order assertion is blind to a section inserted between two
listed headings (only the AST call-list test reddens).
N4 "the 14 already extracted" is a heading count: 10 pre-existing _render_*
functions, 9 of them called by the old orchestrator.
N5 the 5/7 mutation scripts are not in the repo, so their counts cannot be re-run.

Judgment: leaving the "Ai Readiness1" tab collision out of this commit was right.
Renaming it is an output change and would have failed this item's own acceptance
criterion; it is pre-existing, pinned by a test, and counted in TODO.md.

Do not implement any pending spec until these are fixed and the gate re-run.
```

---

## What I attacked, and what held

### 1. "No behaviour changed" — held, on both surfaces

I rebuilt the pre-refactor modules from `git show 4505785:…` under throwaway module
names and wrote my own fixtures (`probe2_equivalence.py`), not the commit's:

| Fixture | Workbook |
|---|---|
| `full` | **23** zip entries, **15** sheets, whole file byte-identical |
| `minimal` | 10 entries, identical |
| `images_no_summary` | 21 entries, identical |
| `filtered` | 16 entries, identical |
| `no_prevalence` | 22 entries, identical |
| `no_performance` | 21 entries, identical |

| Fixture | PDF |
|---|---|
| `full` | 24 pages, text identical |
| `minimal` | 4 pages |
| `filtered` | 16 pages |
| `images_no_summary` | 23 pages |
| `no_prevalence` | 22 pages |
| `no_performance` | 22 pages |
| `no_data` | 4 pages |

Only the generation date is normalised; the job id is fixed in the fixture, which is
stricter than the commit's "date and job id".

**The probe can fail.** A control mutated one cell title and one chapter title in
copies of the new modules: the workbook comparison reported a differing
`xl/worksheets/sheet1.xml` entry and the PDF comparison a differing page-2 text. A
probe that cannot go red would have made all thirteen greens worthless.

### 2. "The PDF extraction moved no code" — held, at statement level

`probe1b_statements.py` walks the old `generate_pdf_report` body and the nine new
functions:

- All nine bodies are **verbatim contiguous, in-order, non-overlapping slices** of
  the old body, at offsets +5, +34, +44, +139, +208, +267, +315, +431, +593.
- The old body has 88 statements after the docstring. Exactly **13 lie outside** the
  nine slices: the 3 setup lines, the 9 pre-existing section calls, and
  `return pdf.output()`.
- Text comparison (not just AST) confirms no re-indentation — the slice text matches
  character for character.

So `_all_issues` is the only renamed name, as claimed, and nothing was reflowed.

### 3. Free variables — no leak

A scope-aware scan of every module-level function in both files reports **zero**
names loaded but bound neither locally nor at module level. Run without binding
lambda parameters, the only hits are lambda/nested-function parameters (`rows`,
`title`, `blurb`, `colour`, `kv`…), which is exactly the artefact the commit
described. A renderer that silently read a module global where it used to read an
orchestrator local would have had to be a name that exists at module level; none is
read unbound.

### 4. The nesting claim — held, and the test is red against the wrong version

`_sheet_images` calls `_sheet_image_details`; the orchestrator does not. I built the
"obvious but wrong" version in a scratch copy (hoist the call, give it `if images:`)
and got **4 failed / 27 passed**:

```
TestTabOrderIsTheCallOrder::test_the_orchestrator_calls_its_builders_in_that_order
TestTabOrderIsTheCallOrder::test_image_details_is_not_called_by_the_orchestrator
TestImageDetailsStaysNestedInsideImages::test_image_details_is_absent_without_an_image_summary
TestImageDetailsStaysNestedInsideImages::test_image_details_is_absent_when_the_summary_counts_zero
```

And it is a real behaviour change, not a test-shape artefact: on the
`images_no_summary` fixture the hoisted version writes **22** zip entries and a
spurious `Image Details` sheet where the old module writes **21** and none. The
equivalence probe would have caught it too.

### 5. The unconditional sections — the list is complete

A clean job (no issues, no data) renders **4 pages**: cover, `Dashboard Summary`,
`AI Readiness: llms.txt Status`, `Scope, Method and Caveats` — with the disclaimer
on the last page, which has its own test. No fifth unconditional page-opening
section exists, so the E7.4 guard has no hole. Clean workbook: `Summary`,
`AI Readiness` only.

### 6. The two "still small" guards — honest, with one arithmetic slip

| Guard | Bound | Actual | Message says what to do |
|---|---|---|---|
| sheet builder | ≤ 120 | 91 (`_sheet_summary`) | "Split it or raise this bound deliberately" |
| PDF renderer | ≤ 200 | 184 (`_render_caveats_section`) | same |
| excel orchestrator | ≤ 16 | 15 | yes, but describes 13 (N2) |
| pdf orchestrator | ≤ 26 | 22 | "more than one per section plus setup" |

The bounds are stated as deliberate ceilings with the current sizes printed in the
failure message. They are test-local guards, not product thresholds, so leaving
`docs/thresholds.md` untouched is correct.

### 7. Mutation sample — 5 re-derived, 5 distinct red sets

Each applied to a fresh `git archive HEAD` copy, each asserted live (pattern count 1
and the AST/constant seen), then the three report test files run.

| # | Mutation | Result | Red set size |
|---|---|---|---|
| M1 | hoist `_sheet_image_details` into the orchestrator | 4 failed / 27 passed | 4 |
| M2 | swap `_sheet_performance` / `_sheet_priority_pages` calls | 2 failed / 64 passed | 2 |
| M3 | swap `_render_web_vitals_section` / `_render_offsite_section` calls | 1 failed / 65 passed | 1 |
| M4 | `if executive_summary:` → `if True:` | 2 failed / 64 passed | 2 |
| M5 | `ws_summary["A1"]` changed | 1 failed / 65 passed | 1 |

M3 and M5 are both size 1 but disjoint (AST call list vs golden snapshot), so "each
with a distinct red set" holds for the sample. M3 also shows the rendered-order
assertion did **not** redden — it only matches the 14 listed headings, so a section
inserted between two of them is invisible to it (N3). The AST call-list test is the
guard that actually holds.

I could not verify the commit's exact "5 workbook and 7 report" counts: the scripts
are not in the repo (N5).

---

## Blocking findings in detail

### B1 — the line table compares two different measurements

Both files end with a trailing newline at both refs, so there are two defensible
line counts for each, and they differ by one:

| File | At 4505785 | At HEAD | Published before | Published after |
|---|---|---|---|---|
| `excel_generator.py` | 526 newlines / 527 split | 638 / 639 | 526 (newlines) | **639 (split)** |
| `report_generator.py` | 1,732 / 1,733 | 1,806 / 1,807 | 1,732 (newlines) | **1,807 (split)** |

Three independent measures at HEAD agree on 638 and 1,806: `wc -l`, the byte newline
count, and `git show --numstat` arithmetic (526 − 349 + 461 = 638; 1,732 − 49 + 123 =
1,806). The before column is right under `wc -l`; the after column is right only
under the trailing-empty-line convention. The table therefore reports a growth of
113 and 75 lines where the growth under one ruler is 112 and 74 — and it invites the
next reader to compare two numbers that were not measured the same way. This is the
seventh consecutive gate to reject on a figure; it is the same class, not a new one.

### B2 — "names the ones it does not" is false by two

`_snapshot()` passes `executive_summary`, `image_summary`, `include_blueprints` and
`top_pages` — no `offsite`, no `wp_audit`. Rendering it produces 14 pages, none
opening `Off-Site Authority` or `WordPress Configuration`. The docstring's "does NOT
reach" list names Search Performance/Priority Pages, Systemic Defects/Web Vitals,
Page Blueprints and Image Details. Both omitted sections are covered elsewhere
(`tests/test_offsite.py`, `tests/test_wp_audit.py`), so nothing is unprotected — but
the sentence claims the omissions are *named*, and two are not.

### B3 — "189 report tests" is a mid-work count

Measured collections:

- at `2eb6d10^` (before the golden net): **153** in the ten report test files — the
  spec's "153 existing" is exactly right;
- at HEAD: **219** (158 pre-existing + 31 + 30), which is 31 + 30 + 5 + 153;
- 189 = 153 + 31 + 5, i.e. the count before `test_pdf_section_builders.py` existed.

`§4.48` publishes the four component counts correctly; only the commit message's
total is stale. Because the tests are green either way this is a reporting defect,
not a coverage one — but the commit message is the record a future reader trusts.

---

## Evidence (commands run in this gate)

| Claim | How measured | Result |
|---|---|---|
| Range / HEAD | `git log --oneline origin/main..HEAD` | one commit, `5941f9e` |
| Working tree untouched | `git status --porcelain` before / after | empty both times (only known untracked `__pycache__`, `api/.DS_Store`, `*.db`) |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6674 passed, 3 skipped, 2 deselected**, 22 warnings, 375.14s, **EXIT 0** |
| Suite baseline | `git archive 4505785`, `--collect-only -q` | **6612 collected, 2 deselected**; with 3 skips → 6607 passed, so the +67 is exact |
| Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed**, EXIT 0 |
| Report test files | collect-only over 13 files | **219** at HEAD; **153** at `2eb6d10^` |
| New test files | collect-only | `test_excel_sheet_builders.py` **31**, `test_pdf_section_builders.py` **30**, golden **5** — all match §4.48 |
| Spec-count test | collect-only | `test_spec_test_counts_are_real.py` **17**, matching the spec |
| Line counts | `wc -l`, newline byte count, numstat arithmetic, at both refs | 526→**638**, 1,732→**1,806** |
| Function counts | AST, module-level `FunctionDef` only | excel **11**, report **27** |
| Largest functions | AST span | `_sheet_summary` **91** (58–148), `_render_caveats_section` **184** (924–1107) |
| Orchestrator size | AST span + `len(body)` | excel **40 lines / 15 statements**; pdf **89 / 22** — match |
| Extraction is verbatim | statement-slice walk over old body | **9/9** verbatim, in-order, non-overlapping; **13** leftover statements = prologue + 9 calls + return |
| Workbook equivalence | own probe, old vs new, 6 fixtures | **23/10/21/16/22/21** entries, whole file byte-identical each time |
| PDF equivalence | own probe, 7 fixtures | **24/4/16/23/22/22/4** pages, page text identical |
| Probe can fail | mutated copies, same comparators | workbook + PDF both reported differences |
| Free names | scope-aware AST scan, both files | **0** with lambda params bound; only lambda/nested params without |
| Hoist mutation | `git archive` copy, run excel tests | **4 failed / 27 passed**; and 21→**22** zip entries on `images_no_summary` |
| Reorder mutations | copies, 3 report test files | M2 2 red, M3 1 red, M4 2 red, M5 1 red — all disjoint |
| Unconditional sections | render a clean job | 4 pages: cover, Dashboard, AI Readiness, Scope & Caveats + disclaimer |
| Guards | read the two test modules | 120/91, 200/184, 16/15, 26/22 |
| TODO adjacents | header vs checkbox items | **(32)**, **32** items; `test_todo_adjacent_count_is_real.py` green |
| Golden fixture | load `tests/fixtures/report_golden.json` | **14** pdf pages, **9** xlsx sheets; file added in `2eb6d10`, before the refactor |
| Static scan, added lines | `git show -U0 \| grep '^+' \| grep -inE "os.system\|shell=True\|eval(\|exec(\|pickle\|password\|secret\|api[_-]?key\|token\s*="` | **no hits** |
| Pending spec folded | `ls docs/pending \| grep phase9` | absent; §4.48 present in the master |
| Thresholds | `git show --name-only` | untouched (no product bounds changed) |
| `Ai Readiness1` is pre-existing | run old and new on the same fixture | present in **both**; not introduced here |

---

## Judgment on the deliberate non-fix

The `ai_readiness` category worksheet collides with the `AI Readiness` tab and
openpyxl names it `Ai Readiness1`. **Leaving it out of this commit was right:**

1. The item's acceptance criterion is that output does not change. Renaming a tab is
   an output change, and would have failed the very probe that found it.
2. It is pre-existing: the old module produces the same name, so it is not a
   regression of the split.
3. It is now pinned by `test_the_ai_readiness_category_tab_gets_a_digit_appended`,
   so a future rename fails loudly instead of drifting, and TODO.md carries it.
4. Rename-vs-merge is a product decision about a user-visible export; CLAUDE.md
   forbids changing how data is displayed without an explicit instruction.

The one thing I would improve: the TODO entry says "rename or merge" without saying
which is preferred, which hands the next person the same decision.

---

## Non-blocking observations

- **N1 — "no test had ever asserted the name" is false.** `tests/test_report_output_survives_refactor.py:78`
  lists `"Ai Readiness1"` in `_XLSX_SHEETS` and `:186` asserts every listed sheet is
  written; that file and list existed at `4505785` (added in `2eb6d10`). The
  defensible claim is that no test asserted it *as a defect*. TODO.md should say that.
- **N2 — the excel orchestrator's failure message miscounts its own body.** It says
  "a docstring, two assignments, nine calls and a return" (13) while the body is 15
  (`wb.remove(...)` and `wb.save(out)` are unmentioned) and the bound is 16. The next
  person adding one line hits the ceiling and is handed an arithmetic that does not
  add up.
- **N3 — the PDF rendered-order assertion is partial.** It extracts only headings in
  `_EXPECTED_ORDER`, so a section inserted between two listed ones leaves it green
  (M3). The AST call-list assertion catches it, which is what §4.48 describes; the
  test's own name implies more than it checks.
- **N4 — "the 14 already extracted" counts headings, not renderers.** At HEAD there
  are 19 `_render_*` functions: **9 new**, **10 pre-existing**, of which the old
  orchestrator already called **9** (`_render_issue_evidence` is a helper). 14 is the
  length of `_EXPECTED_ORDER`. True of the list, misleading as a function count.
- **N5 — the mutation scripts are not committed.** The 5/7 counts and their red sets
  cannot be re-run by the next gate; I re-derived a five-mutation sample instead.
  Committing them (as gate 13's robots harness was committed) would make the claim
  reproducible rather than re-derivable.

---

## State

- No tracked file in `/Users/davemini/ProjectsMini1/TalkingToad` was modified. Every
  mutation ran in `git archive` extracts under
  `~/.hermes/cache/scratch/gate14/` (`mut_hoist`, `m2_excel_reorder`,
  `m3_pdf_reorder`, `m4_pdf_guard`, `m5_excel_cell`, `prev`, `pre_golden`).
- `5941f9e` is still the only unpushed commit. The working tree is clean apart from
  the known untracked cache files.
- Probe scripts, for reuse: `probe1_extraction.py`, `probe1b_statements.py`,
  `probe2_equivalence.py`, `probe2c_control.py`, `probe3_freevars.py`,
  `probe4_mutations.py` in the scratch directory above.

---

**VERDICT: REJECTED**

The decomposition preserves behaviour and every structural claim about it is true.
It is rejected on §4.48's before/after line table, which compares 526 measured one
way with 639 measured another (and 1,732 with 1,807), on a coverage sentence that
claims it names every section the golden fixture does not reach when two are
unnamed, and on the commit message's stale "189 report tests". Fix the three
figures, re-run the gate, then push.
