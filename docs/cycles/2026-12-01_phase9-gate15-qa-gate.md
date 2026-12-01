# Phase 9 Gate 15 — QA gate, `origin/main..HEAD` (2 commits)

**Range:** `4505785..HEAD` — `5941f9e` (the decomposition) + `f454b33` (the fix for gate 14)
**HEAD:** `f454b3312f5e3fc80d384f0fb25619f05c7f40b9`
**Reviewer:** external QA gate. Read-only `git` in the live tree; every mutant built with
`git archive` into a fresh copy under `~/.hermes/cache/scratch/g15/`; no tracked file
written, `git status --porcelain` empty before and after.
**Verdict:** **REJECTED** — every figure gate 14 rejected is now correct, and every figure
this round published re-derives exactly. The rejection is on a *new* claim: the mapping
that replaced gate 14's prose list has a derived left column and a hand-written right
column, and one of the right-column values names a file that does not contain the thing
it is said to cover. That is the tenth gate-15-shaped claim: a measurement on one side,
prose on the other.

The single most important result: **the refactor still holds.** All six figure groups
re-derive (638/1,806, 11/27 module functions, 40/15 and 89/22, 31/34/6 and 224, 9 of 16
chapters + 5 detail chapters, 7 unreached), the cross-module list is one object, and the
suite is green at 6,679 passed. Nothing here reopens gate 14's equivalence finding.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED
Range: 4505785..HEAD (2 commits, 5941f9e + f454b33)
Suite:    6679 passed, 3 skipped, 2 deselected, 22 warnings in 386.93s, EXIT 0
          (baseline 5941f9e: 6674 / 3 / 2 -> +5, the five tests this round added)
Frontend: 55 files / 427 tests passed, EXIT 0   (no frontend file is in the range)
Figures:  all re-derived and CORRECT --
          lines 526 / 1,732 -> 638 / 1,806 (wc -l; both end in a newline, so
          len(split("\n")) gives 639 / 1,807, which is the ruler the draft used)
          module functions 1 -> 11 and 18 -> 27; largest 517 -> _sheet_summary 91,
          _render_caveats_section 184
          orchestrators generate_excel_report 40 lines / 15 stmts,
          generate_pdf_report 89 lines / 22 stmts
          tests 31 / 34 / 6 + 153 = 224 across the 13 name-matched files
          chapters 9 of 16 reached + 5 detail chapters = 14 pages; 7 unreached
Mutations: 13 built in git-archive copies; 11 red with distinct sets; 2 GREEN (N1)
Tree:     thresholds untouched, pending file deleted, TODO 32 -> 34, no secrets,
          working tree untouched by the gate

BLOCKING
  B1  The coverage claim is half-derived. Spec §4.48 l.4357 and the golden
      module's docstring both say the seven unreached chapters are named "with
      the test that covers each". `_UNREACHED_CHAPTERS["Core Web Vitals"]` is
      "tests/test_performance_report.py", and that file contains no occurrence
      of "vital" (case-insensitive) or "web_vitals" at all. The keys are
      measured (`set(_UNREACHED_CHAPTERS) == measured`); the values are read by
      nothing, so a value can say anything. The chapter IS opened by the order
      fixture in tests/test_pdf_section_builders.py (job.web_vitals) -- name
      that, or name the test that covers its body, or delete the second column.
  B2  tests/test_report_output_survives_refactor.py l.209: "named four of the
      seven unreached chapters". It named FIVE -- Search Performance, Priority
      Pages, Systemic Defects, Web Vitals (= Core Web Vitals) and Page
      Blueprints (= Proposed Page Copy) -- in four bullets, plus Image Details,
      which is not one of the seven. The two omissions the sentence relies on
      (Off-Site Authority, WordPress Configuration) are right; the count is not,
      and the sentence is the justification for the redesign.
  B3  Same docstring, l.30: "Image Details is a worksheet rather than a chapter
      and is covered by tests/test_excel_generator.py." False twice. Page 12 of
      tests/fixtures/report_golden.json is headed "Image Details" and this very
      file's l.235-239 asserts it among the five detail chapters the fixture
      reaches. tests/test_excel_generator.py has zero occurrences of "Image
      Details"; the workbook sheet is covered by tests/test_excel_sheet_builders.py
      (l.57, 199-216, 342).

NOT BLOCKING (see file): N1 the completeness check is scoped to two shapes -- a
positional string literal in a `chapter_title(...)` call, and calls whose name
starts with `_render_`. Two mutants that use shapes the module already contains
(heading via set_font+multi_cell as the cover does; a renderer not named
`_render_*`) add a whole new chapter and the full suite exits 0. N2 the published
mutation counts (1, 2 and 1) reproduce only with the PDF builder file collected
alone; over both new files they are 2, 3 and 1. N3 the excel guard permits 16
statements while its message enumerates fifteen. N4 "9 worksheets" is defended
only by the golden set equality. N5 G14-O1/O2 carried correctly.

Do not implement any pending spec until the fix for B1-B3 is gated.
```

---

## Evidence (every row run in this gate)

| Check | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | `f454b33`, `5941f9e` |
| Working tree | `git status --porcelain` | empty, before and after |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider -q` | **6679 passed, 3 skipped, 2 deselected, 22 warnings in 386.93s**, exit 0 |
| Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed** |
| Line counts, before | `git show 5941f9e^:<f> \| wc -l` | excel **526**, pdf **1,732** |
| Line counts, after | `git show HEAD:<f> \| wc -l` | excel **638**, pdf **1,806** |
| The discarded ruler | `len(src.split("\n"))` on HEAD | **639 / 1,807**; both files end in `\n` — §4.48's explanation is exact |
| Excel AST | top-level `def`s, span | before 1 function / 517 lines; after **11** functions, largest `_sheet_summary` **91**; `generate_excel_report` **40 lines / 15 stmts** |
| PDF AST | same | before 18 top-level (10 `_render_*`), `generate_pdf_report` **623**; after **27** functions, largest `_render_caveats_section` **184**, 19 `_render_*`, orchestrator **89 lines / 22 stmts**, **18** `_render_*` calls |
| Test counts | `pytest --collect-only -q` over the 13 files matching report/excel/pdf | **224** total; excel builders **31**, pdf builders **34**, golden **6**, other ten files **153** |
| Chapter coverage | rendered the golden fixture, `_page_headings()` | 14 pages; **9** in `_ALL_CHAPTERS`, **5** detail chapters, **7** unreached — set equals `_UNREACHED_CHAPTERS` keys |
| Cross-module import | `G._ALL_CHAPTERS is P._ALL_CHAPTERS` | **True**; one `sys.modules` entry; golden file alone 6 passed; both orders 40 passed |
| Static scan | `git diff -U0 \| grep '^+'` (2,141 lines) → secrets/os.system/shell=True/eval/exec/pickle/SQL-f-string | **no hits** |
| Thresholds | `git diff --name-only origin/main..HEAD -- docs/thresholds.md` | **0 files** |
| Pending spec | `git diff --name-status -- docs/pending/` | `D 2026-11-30_phase9-decomposition.md` (folded) |
| TODO header | `git show <rev>:TODO.md \| grep "not swept in"` | 31 @4505785 → 32 @5941f9e → **34 @HEAD** ("32 -> 34" is right) |

---

## Mutations (each in a `git archive` copy; the anchor asserted present exactly once before editing)

PDF builder + golden file collected, unless the row says otherwise.

| # | Mutation | Red tests |
|---|---|---|
| M1 | drop `"Off-Site Authority"` from `_ALL_CHAPTERS` | 2: `test_the_module_opens_no_chapter_the_list_does_not_name`, `test_the_unreached_list_is_exactly_what_the_fixture_misses` — **1** if the PDF file is run alone |
| M2 | add `"Site Hygiene Detail"` to `_ALL_CHAPTERS` | 3: `test_the_list_names_no_chapter_the_module_cannot_open`, `test_a_full_report_presents_the_sections_in_order`, unreached-derived — **2** PDF-file-alone |
| M3 | real new chapter in `report_generator.py`, literal title, called unconditionally | 5: orchestrator call list, module-opens-no-chapter, golden match, page count, unreached-derived |
| M4 | one title made computed (`"Off-Site " + "Authority"`) | 2: `test_the_detailed_issues_chapter_titles_are_the_only_dynamic_ones`, `test_the_list_names_no_chapter_the_module_cannot_open` |
| M5 | drop `"Off-Site Authority"` from `_UNREACHED_CHAPTERS` | 1: unreached-derived |
| M6 | add `"Dashboard Summary"` (reached) to `_UNREACHED_CHAPTERS` | 1: unreached-derived |
| M7 | new chapter via `chapter_title(title="…")` (keyword, not positional) | 4 — but **none of them is a completeness test** (orchestrator call list, golden match, page count, unreached-derived) |
| M8 | new chapter, heading via `set_font`+`multi_cell` (cover style), new `_render_*` call | 4 — same set; the AST completeness tests stay green |
| M9 | rename a chapter title | 3: order, list-names, module-opens-no-chapter |
| M10 | swap two renderer calls | 2: both order tests |
| M13 | declare `"WordPress Configuration"` in `_FIXTURE_OMITS` | 1: `test_a_declared_omission_really_is_omitted` |
| **M11** | new chapter rendered inside `_render_systemic_defects_section`, heading via `set_font`+`multi_cell`, guarded on `prevalence` | **FULL SUITE GREEN — 6678 passed, 4 skipped, exit 0** |
| **M12** | new top-level renderer named `_site_hygiene_section` (no `_render_` prefix), called from the orchestrator, heading via `multi_cell`, guarded on `prevalence` | **FULL SUITE GREEN — 6678 passed, 4 skipped, exit 0** |

The extra skip in M11/M12 is environmental, not the mutant: a `git archive` copy has no
`.git`, so `tests/test_seam_figures_match_the_spec.py:146` skips ("0136348^ is not in
this clone"). 6678 + 1 = 6679, so every test that can run in the copy ran and passed.

M7 and M8 are the interesting pair: the three `TestTheChapterListIsComplete` assertions
stay green, and the mutant is caught only because it happens to add a page the golden
fixture sees or a `_render_`-prefixed call. M11 and M12 remove those two accidents.

---

## Findings

### B1 — the right-hand column of `_UNREACHED_CHAPTERS` is prose, and one value is false

`tests/test_report_output_survives_refactor.py:87-95`:

```
"Search Performance": "tests/test_performance_report.py::TestRenderedExports",
"Core Web Vitals": "tests/test_performance_report.py",
```

Measured:

```
$ grep -in "vital" tests/test_performance_report.py
$ grep -c "web_vitals" tests/test_performance_report.py
0
$ grep -rn "Core Web Vitals" tests/*.py
tests/test_pdf_section_builders.py:85:    "Core Web Vitals",
tests/test_report_output_survives_refactor.py:89:    "Core Web Vitals": "tests/test_performance_report.py",
tests/test_report_roadmap.py:107:  (inside the caveats disclosure list)
```

The chapter is opened by the order fixture in `tests/test_pdf_section_builders.py`
(`_everything()` sets `job.web_vitals`). `tests/test_performance_report.py` never
mentions it. The docstring's "with the test that does cover each" and §4.48 l.4357's
"with the test that covers each" are therefore false as written.

The structure is the one this programme keeps closing: `test_the_unreached_list_is_exactly_what_the_fixture_misses`
compares `measured == set(_UNREACHED_CHAPTERS)` — **keys only**. The values were rewritten
by hand in this commit and checked by nothing. Deriving the left column and leaving the
right column as free text is half a derivation; the sentence that introduces it claims
the whole.

### B2 — "four of the seven" is five

Old docstring at `5941f9e` (verbatim, `git show 5941f9e:tests/test_report_output_survives_refactor.py`):

```
  * Search Performance and Priority Pages
  * Systemic Defects / Prevalence and Web Vitals
  * Page Blueprints
  * Image Details
```

Mapped onto today's seven unreached chapters: Search Performance ✓, Priority Pages ✓,
Systemic Defects ✓, Web Vitals = Core Web Vitals ✓, Page Blueprints = Proposed Page
Copy ✓ — **five**. Unnamed: Off-Site Authority, WordPress Configuration — two, as the
sentence says. Image Details is a sixth section named in the old list that is not one of
the seven at all. Four bullets, five chapters.

### B3 — "Image Details is a worksheet rather than a chapter"

```
$ python -c "... _page_headings(golden fixture) ..."
['TalkingToad', 'Executive Summary', ..., 'Image Details', 'Metadata Details', 'Scope, Method and Caveats']
$ grep -c "Image Details" tests/test_excel_generator.py
0
```

Page 12 of the golden snapshot opens a chapter headed "Image Details", and this file's
own assertion at l.235-239 lists it in the five detail chapters the fixture reaches. The
workbook's "Image Details" sheet exists too — covered by
`tests/test_excel_sheet_builders.py` (l.57 tab order, l.199-216 the nested guard,
l.342 reads the sheet), not by `test_excel_generator.py`, which is about the AI Readiness
confidence column. Both clauses are wrong, and the sentence exists to explain an absence.

---

## Non-blocking

**N1 — the completeness guarantee is scoped to two shapes.** `_literal_chapter_titles()`
sees only `chapter_title(<positional Constant str>)`; the orchestrator check sees only
calls whose name starts with `_render_`. The module already contains a chapter heading
drawn without `chapter_title()` — the cover's `set_font` + `cell` at `_render_title_page`
— and `_ALL_CHAPTERS` already carries that page under the exemption `- {"TalkingToad"}`.
M11 and M12 add a real chapter using shapes the codebase already uses and the whole
suite exits 0. The spec's "So the list is now checked against the code" is true; "the
list is complete" is true only for chapters that call `chapter_title` positionally.
Cheapest closure: assert in `TestTheChapterListIsComplete` that every `add_page()`
preceded by a heading-sized `set_font` is accompanied by a `chapter_title` call, or
invert it — make the cover use `chapter_title` too.

**N2 — the published mutation counts have an unstated membership.** Commit `f454b33`
says the first three mutations "each turn a distinct set red (1, 2 and 1 tests)". They
reproduce exactly when `tests/test_pdf_section_builders.py` is collected alone; over
both new test files the same mutations give 2, 3 and 1. The sets are distinct either
way. Third appearance in this batch of an aggregate without its membership — the thing
§4.48's own 224 paragraph was written to fix.

**N3 — the excel guard permits one more statement than it describes.**
`tests/test_excel_sheet_builders.py:389` asserts `len(body) <= 16`; the message says
"It is meant to be … a docstring, two assignments, nine builder calls, the buffer
assignment, wb.save() and a return -- fifteen". A sixteenth statement passes silently
and makes the message false. (The PDF equivalent, `<= 26` against a body of 22, is a
bound rather than a described figure.)

**N4 — "9 worksheets" is the weaker half of the coverage pair.** `14 PDF pages` has its
own `== 14` assertion; `9 worksheets` is only defended indirectly, by
`test_both_reports_match_the_golden_file`'s sheet-set equality — which a deliberate
regeneration updates. `test_the_fixture_still_writes_every_named_sheet` is a subset
check and would pass with a tenth sheet present.

**N5 — G14-O1 and G14-O2 are carried correctly.** TODO.md 32 → 34, both entries present,
the wording matches the state (probes still uncommitted; `_order()` still blind to the
position of the computed detail chapters). This gate's mutation table is a re-derivation,
not a re-run of the batch's own probes — it confirms the *claims* about red sets, not
that the batch's script reproduced them.

**N6 — unpushed.** `git log origin/main..HEAD` is the two commits under review. Expected
at a gate; noted so the next reader does not mistake it for a missing push.

---

## What this gate did not verify

- The old-versus-new equivalence probe itself (§4.48 item 2). The numbers (23 zip
  entries at 15 sheets; 24/21/22/23/22/4 pages) are internally consistent — a 9-sheet
  workbook has 17 zip entries, 8 fixed + 1 per sheet, so 15 sheets gives 23 — but the
  probe is not committed (G14-O1). Gate 14 reproduced it at `5941f9e`; nothing in
  `f454b33` changed production code, so it was not re-run here.
- The behaviour of the Off-Site Authority and WordPress Configuration bodies. Their
  presence in the order fixture is measured; their content is `tests/test_offsite.py` and
  `tests/test_wp_audit.py`, which this gate ran under the full suite but did not audit.

## State

Working tree untouched (`git status --porcelain` empty before and after). All mutants
live under `~/.hermes/cache/scratch/g15/muts/` in copies made with `git archive`. No
commit, no push, no reset, no checkout, no stash.
