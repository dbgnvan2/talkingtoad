# Phase 9 Gate 20 — QA gate, `origin/main..HEAD` (7 commits; new since gate 19: `8ff6f14`)

**Range:** `4505785..HEAD` — `5941f9e` (the decomposition), `f454b33`, `b737b3a`, `cfdcba8`,
`4d1cde7`, `e911d31` (read by gates 14–19), `8ff6f14` (this gate's review target)
**HEAD:** `8ff6f14` (`origin/main` = `4505785`, 7 ahead)
**Reviewer:** external QA gate. Read-only `git` in the live tree; every mutant built in
`git archive HEAD` copies under `~/.hermes/cache/scratch/gate20/`; no tracked file written, no
`stash`/`reset`/`checkout`/`restore`/`clean`/`worktree` run. The tree was clean before the gate
and clean after it; this report is the only untracked file.
**Verdict:** **APPROVED** — no code or test change required.

Gate 19's two blocking findings are fixed and the fixes hold. The cover is now a closed list of
`(size, text)` pairs compared as a list, and gate 19's own break — a third 24pt heading reusing
the font already set — reddens `test_the_cover_draws_exactly_these_two_headings`. The attribution
half is tested in both directions, so the "fake the attribution" evasion is gone. All sixteen
named mutants redden at least one test and the 9pt control reddens none; every published count
re-derives. Production code is byte-identical to `5941f9e` (`git diff 5941f9e..HEAD -- api/` is
empty), so the behaviour-preservation result gates 14–19 reproduced still stands.

Three findings remain, all of the same shape — a sentence one clause wider than its mechanism —
and one mechanism limit worth recording. None is a code or test defect: the mechanism cannot be
made to see an unexecuted branch, and the paragraph's own first clause already says so. They are
listed NOT BLOCKING with the exact replacement text, so the next documentation touch can apply
them without another cycle. A seventh round of prose edits is not what this invariant needs.

---

## Paste-ready block for Claude Code

```
VERDICT: APPROVED
Range: 4505785..HEAD (7 commits); review target 8ff6f14 (gate 19 read e911d31)
Suite:    6707 passed, 3 skipped, 2 deselected, 22 warnings in 598.43s, EXIT 0
Frontend: 55 files / 427 tests passed, EXIT 0   (no frontend file in the range)
Code:     api/ is byte-identical to 5941f9e -- no production change in six commits
Counts:   ALL RE-DERIVE -- 13 name-matched files / 252 aggregate; excel 31 / pdf 55 / golden 13;
          153 remainder; wc -l 638 and 1,806 (526 / 1,732 before); _sheet_summary 91,
          _render_caveats_section 184; 11 and 27 module functions; generate_excel_report 40
          lines / 15 statements, generate_pdf_report 89 / 22; adjacent 36 items under a heading
          that says 36, down from 37 because G18-O1 was folded into G18-O2.
Mutants:  16/16 named in spec 4521-4537 rebuilt; each reddens 2-8 tests; the 9pt body-font
          control reddens 0 of 252. Gate 19's cover break is caught (2 red, incl. the list).
          Built in a git-archive copy; the archive copy's seam test skips (no git history),
          which accounts for 6706+4 instead of 6707+3 on the full-suite mutant run.

NOT BLOCKING (documentation; apply at next touch, no re-gate needed):
  N1  spec 4515-4517: the "what the output class does not catch" list is closed over two
      items; a third exists -- a chapter drawn inside a branch no fixture takes. Measured:
      add_page + write_html("<h1>") behind `total_images > 100` in _render_image_health_section
      passes the full suite (6706 passed, 4 skipped, 0 failed).
  N2  spec 4476-4478: "measures ... that report_generator.py calls neither" is a source
      SUBSTRING check (test:855). `getattr(pdf, "image")(...)` in the module leaves the test
      green (252 passed). The underlying fact -- no call today -- is true.
  N3  spec 4521-4537: the `**{"size": 18}` row is caught by the chapter-list test and by the
      section body inheriting 18pt, not by the chapter_title floor test, which still cannot see
      a dict-spread size. The 12pt variant is caught: chapter_title("Systemic Defects",
      **{"size": 12}) reddens test_the_observer_sees_the_real_chapter_headings.

CONFIRMED, all of gate 19's claims re-measured:
  - B1 fixed: a third 24pt cover heading reusing the font already set is now red.
  - N1 fixed: attribution is tested in both directions; a constant "sanctioned" or "stray"
    answer fails one of the two asserts.
  - The exclusions are real for the case that matters: a PIL-rendered 900x200 PNG carrying
    "Installation Summary" at 96pt yields ZERO fragments and extracts as "" through pypdf;
    free_text_annotation() likewise.
  - TODO G18-O1 is withdrawn, G18-O2 correct, adjacent heading (36) matches 36 checkbox items.

Do not implement any pending spec until approved. Nothing to revert; nothing to re-run.
```

---

## Evidence

Every row is a command run in this gate. Suite and frontend were run in the live tree; mutants
and probes in `~/.hermes/cache/scratch/gate20/{,attacks,old}/`, each restored byte-identically
after use (sha256 checked).

| # | Check | Command | Result |
|---|---|---|---|
| 1 | Working tree | `git status --short` | empty before and after; only this file added |
| 2 | Range | `git rev-list --count origin/main..HEAD` | **7**; base `4505785` |
| 3 | Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6707 passed, 3 skipped, 2 deselected, 22 warnings in 598.43s**, exit 0 |
| 4 | Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed**, exit 0 |
| 5 | Production code | `git diff 5941f9e..HEAD --stat -- api/` | **empty** — no production change in six commits |
| 6 | Static scan, added lines | `git diff origin/main..HEAD -- '*.py'` piped to a pattern set (`os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, `subprocess`, key/secret patterns) | **no matches** |
| 7 | Name-matched test files | `ls tests/ \| grep -Ei "report\|excel\|pdf"` | **13** |
| 8 | Aggregate | per-file `--collect-only` over those 13 | **252** (excel 31, pdf 55, golden 13, remainder 153) |
| 9 | "Report tests 248 -> 252" | `git archive e911d31` copy, same three files collected | **95** at e911d31 vs **99** at HEAD = 51/55 on `test_pdf_section_builders.py` |
| 10 | Line counts | `wc -l` | `excel_generator.py` **638**, `report_generator.py` **1,806**; at `4505785`: **526** and **1,732** |
| 11 | Function sizes | AST over both modules | 11 and **27** top-level functions; `_sheet_summary` **91**, `_render_caveats_section` **184**; `generate_excel_report` **40 lines / 15 statements**; `generate_pdf_report` **89 / 22**; before: **517** and **623** |
| 12 | Adjacent count | checkbox items between `## Adjacent` and the next `##` in `TODO.md` | **36**; heading says **36**; `git diff e911d31..8ff6f14 -- TODO.md` deletes G18-O1 and folds it into G18-O2 (37→36) |
| 13 | Chapter list | import `_ALL_CHAPTERS`, `_FIXTURE_OMITS`, `_EXPECTED_ORDER` | **16**, 1, **15**; `_UNREACHED_CHAPTERS` has **7**; golden fixture opens **9** chapters + **5** detail chapters |
| 14 | Full-report page pin | `test_the_full_report_is_exactly_these_pages` body | **19** named pages, matching spec 4422 |
| 15 | "Tenth pre-existing renderer" | AST over `4505785:report_generator.py` | **9** `_render_*` called at top level + `_render_issue_evidence` called from the detail section = **10** |
| 16 | Mutants 1–16 | `gate20/mutants.py`: each edit applied once (anchor count asserted), 13 name-matched files run, module restored (sha256) | **16/16 red**, 2–8 tests each; control (9pt body font) **0 red, 252 passed** |
| 17 | Observation depth | instrumented render of `_with_blueprints()` | **20** heading draws, **0** unattributed; **max 5 frames** from draw to the sanctioned frame, walk budget **24** |
| 18 | Exclusion (a), real image | PIL 900×200 PNG with "Installation Summary" at Helvetica 96pt via `pdf.image()`; and `free_text_annotation()` | **0 fragments** at ≥15pt; pypdf extracts `''` for both |
| 19 | Exclusion (b), evasion | `getattr(pdf, "image")(...)` + `_pic = pdf.image` added to `report_generator.py` | **252 passed** — the substring check (test:855) does not see it |
| 20 | Hidden branch | `add_page()` + `write_html("<h1>Hidden Chapter</h1>")` under `total_images > 100` (fixtures carry 40 and 4) in `_render_image_health_section`; AST asserted the new node is live | 13 name-matched files: **252 passed**; full suite in the copy: **6706 passed, 4 skipped, 0 failed** |
| 21 | Skip-count difference | `-rs` on the seam test in both trees | repo: **35 passed**; archive copy: **34 passed, 1 skipped** — `test_seam_figures_match_the_spec.py:146` skips when the pre-extraction commit is not in the clone. Accounts for 6706+4 vs 6707+3; not caused by the mutant |
| 22 | Deferred draw | 18pt `header()` + page break forced inside `chapter_title`'s `multi_cell` | the header's draw is recorded as `(18.0, 'R UNNING HEADER', ['chapter_title'])` — attributed to the frame that did not draw it |

---

## The six attacks, in the order asked

### 1. Break the output invariant again

The cover is a closed list now, so the attack moved to attribution. Results:

- **Callback/lambda into `chapter_title` or `_render_title_page`** — neither takes a callback, and
  neither calls anything supplied by the caller. A mutant would have to add such a hook, and a
  draw made through a hook *is* made inside the sanctioned frame; that is the definition the
  mechanism implements. No evasion found.
- **Generator/coroutine resumed inside one of them** — same answer: the resume happens inside the
  frame, so the draw is inside it. Nothing in the module yields across a sanctioned frame.
- **Deferred draws.** Measured, not assumed: every one of the 20 heading-sized draws in
  `_with_blueprints()` has its sanctioned frame 5 frames up, against a 24-frame walk — 19 frames
  of headroom, and no draw occurs at `output()` time in fpdf2 2.8.7 for the routes in use. The one
  deferral that exists is fpdf2's automatic page break: fpdf2 calls `add_page()` from inside
  `multi_cell`, which calls the module's `header()` **while `chapter_title` is on the stack**.
  Measured directly (row 22): a header drawing at 18pt is attributed to `chapter_title`. It is
  not reachable in the shipped code — `header()` sets 8pt, and the static class fails closed on
  any ≥15pt or unanalysable size in a non-sanctioned function — and the same mutant would draw at
  the section's own size on every section-initiated break, where attribution is the section and
  the test reddens. Recorded as a mechanism limit, not a defect.
- **A heading whose text matches a `_COVER_HEADINGS` entry drawn elsewhere.** It passes the
  coverage-by-attribution filters, and where the golden fixture renders the section the golden
  snapshot reddens. In a section the golden fixture does not render it passes; the heading is
  drawn through `chapter_title` at chapter size, which is exactly the sanctioned shape, so this is
  a duplicate title rather than an invariant break. Not a finding.
- **A heading at exactly 48.0 or 24.0 inside the cover.** Caught: `_COVER_HEADINGS` is compared as
  a list, not filtered by text. Gate 19's own break (24pt, reused font) reddens it.
- **Recursion deeper than 24 frames.** A deeper stack moves the sanctioned frame *further* from
  the draw, which the walk would miss — a false positive (stray) rather than a hole. Real draws
  sit at 5.

**The one break that still works** is not in attribution: it is a branch no fixture takes
(finding N1). It is a fixture-coverage limit, not an attribution hole.

### 2. Is the attribution test satisfiable by a broken mechanism?

No. Both answers are asserted, so a mechanism that always answers "sanctioned" fails the stray
assert and one that always answers "stray" fails the first. A constant set, a record that ignores
its `functions` argument, and a patched point that never fires all fail. The depth is also
constrained from below: real draws sit 5 frames above their sanctioned frame, so a one-frame (or
four-frame) `_calling_functions` attributes nothing and `test_the_observer_sees_the_real_chapter_headings`
reddens. The test is two-sided and the mechanism it tests is the one described.

### 3. The declared exclusions

**(a) is true for the case that matters.** A 900×200 PIL PNG with "Installation Summary" rendered
at 96pt produces zero fragments and extracts as `""`; `free_text_annotation()` likewise. To the
PDF the first is a picture, and the second is an annotation dictionary; neither has a text
fragment, and pypdf recovers neither. The 1×1 PNG in the shipped test is weaker evidence than the
claim, but the claim is true.

**(b) is not checked the way the sentence says.** `test_the_routes_this_class_cannot_see_are_the_ones_declared`
asserts `f".{route}(" not in source` (test:855). `getattr(pdf, "image")(...)` and
`_pic = pdf.image; _pic(...)` both call `image()` and both leave the test green (row 19). The
fact it states — `report_generator.py` calls neither today — is true (no occurrence of the
substring, and no alias either). Finding N2.

### 4. Every sentence in §4.48

Re-derived, not read: table line counts and function sizes (row 10, 11), the before/after ruling
(`wc -l`, one ruler), `generate_*_report` statement counts, the 13/31/55/153/252 counts, the
history chain (`189, 219, 224, 232, 235, 238, 248, 252` — differences 5/8/3/3/10/4 match the
prose), 19 pages, 16 chapters, 7 unreached, 9+5, seven routes, the tenth pre-existing renderer,
"thirteen against twelve named" in the first draft (twelve are named in `e911d31`'s version:
name-passed, helper, default 12, positional 12, `set_font_size`, `font_size_pt`,
`+=`, `local_context`, `write_html`, cover literal, cover constant, `_para` — twelve), and the
adjacent count.

**The sixth sentence** is at **4515-4517**:

> What the output class does not catch is a heading below `_HEADING_PT`, since 14pt is in live use
> for sub-labels, and the two zero-fragment routes declared above.

It reads as a closed residual list. A third residual exists: **a heading — or a whole chapter —
inside a branch no fixture takes**. Measured (row 20): an `add_page()` + `write_html("<h1>")`
chapter behind `total_images > 100` in `_render_image_health_section` renders nothing, changes no
page, and passes the full suite. This is gate 16's defect shape with one extra condition, and it
is the case the paragraph's own first clause ("sees only what a fixture renders") describes but
the residual list omits.

Suggested replacement, no re-gate needed:

```
What the output class does not catch is a heading below `_HEADING_PT`, since 14pt is in
live use for sub-labels; the two zero-fragment routes declared above; and anything behind
a branch no fixture takes -- the class reads output, and an unexecuted branch produces
none. `_with_blueprints()` closes the chapter-level gap, not the branch-level one.
```

The exclusions paragraph (4476-4478) is finding N2; the sixteen-mutant list's `**{"size": 18}`
attribution is finding N3. The count of named items in that list is **16**, matching its heading.

### 5. Published counts

All re-derived, all correct: 31 / 55 / 13, aggregate **252** over the 13 name-matched files,
**153** remainder, `wc -l` **638** and **1,806** (526 / 1,732 before), adjacent **36**. The
adjacent count did move down by one for the stated reason — `git diff e911d31..8ff6f14 -- TODO.md`
deletes G18-O1 and folds its content into G18-O2, whose text now carries the correction and the
real residual.

### 6. The batch as a whole

The code is sound and has been since `5941f9e`; this commit is tests and documentation only. The
invariant catches sixteen mutants with a clean control, the cover's exemption is bounded by what
it draws, and the attribution is honest in both directions. What remains is three sentences and
one stated mechanism limit. **APPROVED.**

---

## Non-blocking observations

1. **N1 — residual list is closed over two items (spec 4515-4517).** Replacement above. Evidence:
   row 20.
2. **N2 — "calls neither" is a substring (spec 4476-4478, test 855).** Either say "names neither
   in its source" or check calls; today the sentence claims a measurement the mechanism does not
   make. Evidence: row 19.
3. **N3 — the `**{"size": 18}` row's catch is incidental (spec 4521-4537).** It reddens the
   chapter-list test (unlisted title) and both observer tests (the section body inherits 18pt
   because `chapter_title` leaves the font set), not the chapter_title floor test — which reads
   `kw.arg == "size"` and cannot see a dict spread. The property is still protected: the 12pt
   variant reddens `test_the_observer_sees_the_real_chapter_headings`. If the row is kept, say
   which test caught it; if the floor test is meant to own the route, it needs a `**` case.
4. **Mechanism limit — attribution is by frame name, and any sanctioned frame on the stack
   counts.** A running header drawn during a page break inside `chapter_title` is attributed to
   `chapter_title` (row 22). Not reachable in the shipped code; recording it because gate 19 did
   not test deferral and it is the one place the mechanism is looser than "the function that drew
   it".
5. `docs/thresholds.md` correctly untouched: `_HEADING_PT = 15` is a test constant, not a
   product bound; no product threshold moved in this batch.

## State

- Working tree clean; no tracked file modified; mutants and probes confined to
  `~/.hermes/cache/scratch/gate20/` and restored byte-for-byte after each build.
- `docs/pending/2026-11-30_phase9-decomposition.md` is deleted and its content is folded into
  §4.48 — completion workflow satisfied for this item.
- `TODO.md`: G18-O1 withdrawn with the correction, G18-O2 updated to seven routes with the two
  declared exclusions, adjacent heading 36 = 36 items.
- Seven commits remain unpushed on `main`; that is the batch awaiting this verdict, not a
  violation.
