# Phase 9 Gate 16 — QA gate, `origin/main..HEAD` (3 commits)

**Range:** `4505785..HEAD` — `5941f9e` (the decomposition), `f454b33` (gate 14's fix),
`b737b3a` (gate 15's fix)
**HEAD:** `b737b3a` (`origin/main` = `4505785`, 3 ahead)
**Reviewer:** external QA gate. Read-only `git` in the live tree; every mutant built in a
`git archive` copy under `~/.hermes/cache/scratch/gate16/`; no tracked file written. The
tree was clean before the gate and clean after it, with one untracked entry: this report.
**Verdict:** **REJECTED** — on two claims, not on the code. Gate 15's three findings are
fixed and every published figure re-derives. But the sentence that presents the page
enumeration as closing the blueprints hole is false: a whole chapter added inside
`_render_blueprints_section`, the one chapter the full fixture deliberately omits, leaves
the **full suite green (6,686 passed)**. And §4.48's "Each mutant now reddens exactly one
test" is true of M11 and false of M12, which reddens two.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED
Range: 4505785..HEAD (3 commits, 5941f9e + f454b33 + b737b3a)
Suite:    6687 passed, 3 skipped, 2 deselected, 22 warnings in 556.74s, EXIT 0
          (baseline f454b33: 6679 / 3 / 2, gate 15's figure, not re-run here; the +8 is
          re-derived from collection: 31/34/6 = 71 at f454b33, 31/35/13 = 79 at HEAD)
Frontend: 55 files / 427 tests passed, EXIT 0   (no frontend file is in the range)
Figures:  all re-derived and CORRECT -- 31 / 35 / 13 and 232 over the 13 name-matched
          files (224 at f454b33); 638 / 1,806 lines (wc -l; 639 / 1,807 with
          len(split("\n"))); 11 / 27 module functions, largest 91 / 184; orchestrators
          40 lines / 15 stmts and 89 / 22; golden fixture 14 pages = 9 of 16 chapters
          + 5 detail chapters, 7 unreached = the mapping's keys; full fixture 19 pages,
          15 chapters; TODO header 34 against 34 top-level items (0 nested)
Mutations: 9 built in git-archive copies; 5 red, 4 GREEN (B1, N1)
Tree:     thresholds untouched, pending file deleted, no secrets, no tracked file
          modified by the gate (this report is the only new path)

BLOCKING
  B1  §4.48 l.4423-4425 says Page Blueprints' absence from the fixture is "declared in
      _FIXTURE_OMITS and falsified by a test rather than left as a gap". The
      falsification test checks only that the declared chapter does not render in the
      full fixture. A page + chapter drawn inside _render_blueprints_section -- the
      section no fixture enumerates -- is GREEN over the whole suite: 6686 passed,
      4 skipped, exit 0. The gap is real and it is the one chapter the fixture chose
      not to cover. Same shape as M11, one branch deeper.
  B2  §4.48 l.4423: "Each mutant now reddens exactly one test." M11 does (1: the page
      enumeration). M12 does not -- 2: the call-list pin AND the page enumeration,
      because M12's guard is `prevalence` and the full fixture supplies it. The
      figure is membership-dependent, which is the defect gate 15's N2 named.

NOT BLOCKING (see file): N1 the getattr exclusion is justified by a false
generalisation and the call-list pin cannot see a getattr call; N2 _CHAPTER_RENDERERS
is a hand-typed map read only as an OR fallback -- a bogus renderer name passes;
N3 "an orchestrator over nine builders" where the module holds ten; N4 the 1-vs-2
mutation membership correction re-derives exactly; N5 G15-O1 carried correctly.

Do not implement any pending spec until the fix for B1-B2 is gated.
```

---

## Evidence (every row run in this gate)

| Check | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | `b737b3a`, `f454b33`, `5941f9e` |
| Working tree | `git status --porcelain` | empty before; after the gate the only entry is `?? docs/cycles/2026-12-01_phase9-gate16-qa-gate.md` |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider -q` | **6687 passed, 3 skipped, 2 deselected, 22 warnings in 556.74s**, exit 0 |
| Frontend | `npx vitest run --root frontend` | **55 files / 427 tests passed** |
| Test counts | `pytest --collect-only -q` per file | excel builders **31**, pdf builders **35**, golden **13**; **79** together |
| Baseline | same, in a `git archive f454b33` copy | **224** over the 13 name-matched files; 31 / 34 / 6 = 71 |
| Line counts, before | `git show origin/main:<f> \| wc -l` | excel **526**, pdf **1,732** |
| Line counts, after | `wc -l` on HEAD | excel **638**, pdf **1,806** |
| The discarded ruler | `len(src.split("\n"))` on HEAD | **639 / 1,807** — §4.48's explanation is exact |
| AST, excel | top-level `def`s, spans | **11** functions; `generate_excel_report` **40 lines / 15 statements**; largest `_sheet_summary` **91** |
| AST, pdf | same | **27** functions; orchestrator **89 lines / 22 statements**; largest `_render_caveats_section` **184**; **19** `_render_*` defs, **18** called by the orchestrator, `_render_issue_evidence` called at `report_generator.py:1679` |
| Golden fixture | rendered, `_page_headings()` | 14 pages, 9 sheets; **9 of 16** chapters + **5** detail chapters; **7** unreached, set-equal to `_UNREACHED_CHAPTERS` keys |
| Full fixture | rendered, `_page_headings()` | **19** pages, **15** chapters |
| TODO header | `grep "not swept in ("` at 3 revs; `grep -c "^- \[ \]"` | 5941f9e **32** -> f454b33 **34** -> HEAD **34**; **34** top-level items, **0** nested |
| b737b3a adds no production code | `git show --stat b737b3a` | TODO.md, §4.48, gate-15 file, 3 test files |
| Static scan | `git diff -U0 origin/main..HEAD -- . ':(exclude)docs/cycles' \| grep '^+'` (1,629 lines) → secrets/os.system/shell=True/eval/exec/pickle/SQL-f-string | **no hits** (the two hits in the raw diff are gate 14/15 markdown quoting this scan) |
| Thresholds | `git diff --name-only origin/main..HEAD -- docs/thresholds.md` | **0 files** |
| Pending spec | `git diff --name-status -- docs/pending/` | `D 2026-11-30_phase9-decomposition.md` (folded) |

---

## Mutations (each in a `git archive` copy; the anchor asserted present exactly once,
the mutated text asserted present after the write, the module compiled, and the file
restored byte-identically afterwards)

| # | Mutation | Collected | Red tests |
|---|---|---|---|
| M1 | new page + chapter drawn inside `_render_blueprints_section` (heading via `set_font`+`multi_cell`, no `chapter_title`) | **full suite** | **GREEN — 6686 passed, 4 skipped, 2 deselected, exit 0** (the 4th skip is the `.git`-absent environmental skip; 6686 + 1 = 6687) |
| M2 | chapter inside `_render_wp_audit_section` under `if audit.get("overlaps"):` — the full fixture supplies `overlaps: []` | wp_audit + both new files | **GREEN — 91 passed** |
| M3 | heading drawn mid-page (no `add_page`) after the Systemic Defects chapter title, guarded on prevalence | both new files | **GREEN — 48 passed** |
| M4 | orchestrator call via `getattr(pdf, "draw_gate_chapter")(job)`, method draws a page + heading | both new files | 4: page enumeration, golden match, page count, unreached-derived — **none of them the call-list pin** |
| M5 | renderer bound to a local (`_extra = _render_…`) then called `_extra(pdf)` | both new files | 2: the call-list pin + page enumeration |
| **M11** | rebuilt gate 15's: chapter inside `_render_systemic_defects_section`, `set_font`+`multi_cell`, guarded on `prevalence`, page added | 6 report/builder files | f454b33: **GREEN — 177 passed, exit 0** · HEAD: **1** — `test_the_full_report_is_exactly_these_pages` |
| **M12** | rebuilt gate 15's: top-level `_site_hygiene_section`, heading via `multi_cell`, guarded on `prevalence`, called from the orchestrator | 6 report/builder files | f454b33: **GREEN — 177 passed, exit 0** · HEAD: **2** — the call-list pin + the page enumeration (the same 2 with `add_page` removed) |
| M13 | `_CHAPTER_RENDERERS["Core Web Vitals"]` -> `"_render_vital_signs_section"` (no such function) | golden file | **GREEN — 7 passed** (the seven mention tests) |
| M14 | drop `"Off-Site Authority"` from `_ALL_CHAPTERS` (re-derives the published membership correction) | pdf alone / both | **1** red alone, **2** over both — `b737b3a`'s correction re-derives exactly |

M11 and M12 are re-derived independently, as asked. Both reproduce gate 15's result at
`f454b33` (green) and both redden at HEAD; M11's red set is one test and M12's is two.
My M11/M12 at `f454b33` were run over the six report/builder test files, not the full
suite — gate 15's full-suite figure (6,678 / 4) is not re-run here.

---

## Findings

### B1 — the closed-world pin is closed over one fixture, and the omitted chapter is the hole

§4.48, lines 4423-4425:

> Page Blueprints stays out of the fixture because it needs a human-approved draft, and
> that omission is declared in `_FIXTURE_OMITS` and falsified by a test rather than left
> as a gap.

`test_a_declared_omission_really_is_omitted` renders the full fixture and asserts that
`"Proposed Page Copy"` is not the first line of any page. That is a claim about the
omission. It says nothing about what renders when the section *is* reached, and
`_render_blueprints_section` is the one chapter no fixture in this repository enumerates
— the golden fixture passes no blueprints, the full fixture passes none, and
`tests/test_blueprints.py` asserts substrings of the text, never the set of pages.

M1 draws a page and a chapter inside that section. The **full suite is green**:

```
[M1] applied, 1806 -> 1815 lines
[M1] exit=0
6686 passed, 4 skipped, 2 deselected, 22 warnings in 518.38s
```

Every check misses it for its own reason: no `chapter_title()` call, so
`TestTheChapterListIsComplete` cannot see it; the orchestrator is unchanged, so the
call-list pin cannot; the full fixture never opens the section, so the page enumeration
cannot; the golden fixture never passes blueprints, so the snapshot cannot; and
`test_blueprints.py` asserts what is present, not what else is present.

M2 and M3 are the same defect with a shorter shadow: a chapter behind a branch no fixture
satisfies (`audit["overlaps"]`, 91 passed) and a chapter heading drawn on an existing page
rather than a new one (48 passed). So the enumeration catches M11 because M11 added a
*page* and because the full fixture happens to supply the data M11 was guarded on. Neither
of those is the property the paragraph claims.

**Cheapest closure, and it is the one gate 15 proposed as N1's remedy:** invert the check.
Walk the module for every heading-sized `set_font` (`B`, size >= 16) and require the next
drawing call to be a `chapter_title()` — the cover is the one exemption, already named.
That is a property of the code, not of one fixture. A page-set enumeration of the full
fixture should stay as the second net, not as the first.

### B2 — "Each mutant now reddens exactly one test" is true of one and false of the other

§4.48, line 4423, in the same paragraph:

> Each mutant now reddens exactly one test.

Rebuilt as described (both guarded on `prevalence`, both adding a page):

```
M11 @ HEAD: 1 failed, 184 passed
  test_the_full_report_is_exactly_these_pages
M12 @ HEAD: 2 failed, 183 passed
  test_the_full_report_is_exactly_these_pages
  test_the_orchestrator_calls_its_renderers_in_that_order
```

The reason is the guard. Gate 15 chose `prevalence` because the *golden* fixture does not
supply it; the *full* fixture does, so the chapter renders and the enumeration sees it —
and M12 is also a bare-name orchestrator call, so the call-list pin sees it too. The same
2-test set appears with `add_page` removed, so it is not the page break.

A published count whose value depends on which fixture the mutant was written against is
the defect this batch has now corrected four times (189/219/224/232; 1,2,1 vs 2,3,1; 14
vs 16 chapters; nine vs ten renderers). The sentence needs its membership ("M11 one
test, M12 two, over the full suite"), or it needs to go.

---

## Non-blocking

**N1 — the `getattr` exclusion is justified by a false generalisation.**
`test_the_orchestrator_calls_its_renderers_in_that_order`'s docstring: "`getattr` is
excluded because it reads an attribute rather than drawing anything". M4 calls
`getattr(pdf, "draw_gate_chapter")(job)` where that method draws a page and a heading, and
the call-list pin stays **green** — the four tests that redden are the document-level ones.
Behind a guard the fixture does not satisfy it is invisible entirely (M2's shape). The
exclusion is defensible for the two `getattr(job, …)` reads that exist today; as a rule it
is not true, and the docstring states it as one.

**N2 — `_CHAPTER_RENDERERS` is a second hand-typed mapping read by nothing.**
The mention test accepts `chapter in body or renderer in body`. Every one of the seven
files contains the chapter string, so the OR short-circuits and the renderer column is
never falsified: replacing `_render_web_vitals_section` with a nonexistent
`_render_vital_signs_section` leaves all seven tests green. The column is dead weight
unless the check is made to require both, or a test asserts each named renderer exists in
`report_generator.py`. (The chapter half is sound: all seven values match an assertion on
a real render, not a docstring or comment — checked individually below.)

**N3 — "an orchestrator over nine builders" while the module holds ten.**
`tests/test_excel_sheet_builders.py` l.5-6. The module has ten `_sheet_*` functions; nine
are called from the orchestrator and `_sheet_image_details` is called by `_sheet_images`
(the nesting the same file's own docstring is about). The PDF docstring accounts for its
tenth renderer explicitly ("the module has a tenth pre-existing renderer…"); the excel one
does not, and the guard's message says "nine builder calls", which is right about calls and
reads as right about builders. This is the count that took two gate rounds to settle on
the PDF side.

**N4 — the membership correction re-derives exactly.** `b737b3a` says the red sets "hold
only when the PDF builder file is collected alone". M14: 1 red alone, 2 over both. Correct.

**N5 — G15-O1 is carried correctly.** TODO.md 34 -> 34, G14-O2 closed in place by the page
enumeration, G15-O1 names the workbook's missing closed-world equivalent. The 34 header
matches 34 top-level items with no nested `- [ ]` inflating it.

**N6 — unpushed.** `origin/main..HEAD` is the three commits under review; expected at a
gate.

---

## Item 2 — are the seven values passing on a docstring or a comment?

No. Each was grepped in its named file and each match is an assertion on a rendered
document, not a comment or a docstring:

| Chapter | File | Where the match is |
|---|---|---|
| Search Performance | `test_performance_report.py` | l.315 `assert "Search Performance" in text`, on `generate_pdf_report(..., performance=perf)` |
| Core Web Vitals | `test_pdf_section_builders.py` | l.85 the `_ALL_CHAPTERS` literal; l.384 the page-enumeration assertion; l.344 the call-list entry |
| Off-Site Authority | `test_offsite.py` | l.240 positive on a real render, l.250 negative without links |
| Priority Pages | `test_performance_report.py` | l.316 on the same render as Search Performance |
| Systemic Defects | `test_report_roadmap.py` | l.339 on a render with computed prevalence |
| Proposed Page Copy | `test_blueprints.py` | l.108 positive with approval + opt-in; l.93/101 assert both gates hold |
| WordPress Configuration | `test_wp_audit.py` | l.347 positive with an audit; l.315 negative without one |

`tests/test_performance_report.py` contains no occurrence of "vital" (0, case-insensitive).
`tests/test_web_vitals.py` names "Core Web Vitals" only in its line-1 docstring, as the
commit says. The gap is N2's renderer column, not the chapter column.

---

## What this gate did not verify

- The old-versus-new equivalence probe (§4.48 item 2: 23 zip entries, 24/21/22/23/22/4
  pages). It is still not committed (G14-O1), and no production code changed in
  `f454b33` or `b737b3a`, so it was not re-run.
- The bodies of the Off-Site Authority and WordPress Configuration chapters. Their
  presence is measured; `tests/test_offsite.py` and `tests/test_wp_audit.py` ran under the
  full suite but were not audited line by line.
- Gate 15's full-suite M11/M12 figures at `f454b33` (6,678 / 4). My reproductions were
  scoped to the six report/builder test files; the green result agrees but was measured
  over a smaller collection.

## State

Working tree untouched: `git status --porcelain` was empty before the gate, and after it
the only entry is `?? docs/cycles/2026-12-01_phase9-gate16-qa-gate.md` — this report.
No tracked file was modified. All mutants live under `~/.hermes/cache/scratch/gate16/` in
copies made with `git archive`; `g15repro/` is the `f454b33` copy. No commit, no push, no
reset, no checkout, no stash, no worktree, no clean.
