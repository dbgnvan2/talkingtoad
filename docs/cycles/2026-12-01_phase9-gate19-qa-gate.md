# Phase 9 Gate 19 — QA gate, `origin/main..HEAD` (6 commits; new since gate 18: `e911d31`)

**Range:** `4505785..HEAD` — `5941f9e` (the decomposition), `f454b33`, `b737b3a`, `cfdcba8`,
`4d1cde7` (read by gates 14–18), `e911d31` (this gate's review target)
**HEAD:** `e911d31` (`origin/main` = `4505785`, 6 ahead)
**Reviewer:** external QA gate. Read-only `git` in the live tree; every mutant built in a
`git archive HEAD` copy under `~/.hermes/cache/scratch/gate19/variants/`; no tracked file
written, no `stash`/`reset`/`checkout`/`restore`/`clean`/`worktree` run. The tree was clean
before the gate and clean after it; this report is the only untracked file.
**Verdict:** **REJECTED** — the inversion of the check is real and the commit's central claim
holds, including the one this gate was asked to re-measure (G18-N1: 15 is correct). But the output
invariant's one exemption is not bounded by anything the invariant owns, and a heading at
chapter size can be drawn on the cover with the **full suite green** (6,702 passed, 4 skipped,
exit 0). Two sentences in §4.48 still assert completeness the mechanism does not provide: the
"any route added later" clause, and a coverage paragraph that points at an enumeration
measuring a different fixture.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED
Range: 4505785..HEAD (6 commits); review target e911d31 (gate 18 read 4d1cde7)
Suite:    6703 passed, 3 skipped, 2 deselected, 22 warnings in 801.30s, EXIT 0
Frontend: 55 files / 427 tests passed, EXIT 0   (no frontend file in the range)
Counts:   ALL RE-DERIVE -- pdf 51 / excel 31 / golden 13; aggregate 248 over the 13
          name-matched files; wc -l 638 and 1,806 (526 / 1,732 before); adjacent 37.
          G18-N1 CONFIRMED: generate_excel_report is 15 statements. The author is right.
Routes:   Gate 18's four are now caught (write_html 24pt, local_context 51.02pt, a **
          dict size, a composed +=) plus positional chapter_title(…,12), a 12pt
          chapter_title default, a 20pt cover constant, a 16pt _para and a 20pt
          table() heading. Every mutant named (fourteen builds -- the cover heading is
          named both as a literal and as a module constant) plus the **{"size":...}
          dict route redden >=1 test; the 9pt body-font control reddens 0.

BLOCKING
  B1  The cover exemption is not bounded. api/services/report_generator.py:1110-1139,
      tests/test_pdf_section_builders.py:342, :547-569, :779-786, spec 4465-4468 & 4487-4492.
      A 24pt "Installation Summary" cell added to _render_title_page, reusing the 24pt
      font already set for "SEO Audit Report" (no new sizing call), renders on page 1
      and passes the FULL suite: 6702 passed, 4 skipped, exit 0 in a git-archive copy.
      It is recorded by the observer as (24.0, 'Installation Summary', sanctioned=True),
      so the invariant passes it by design. The two bounds that exist do not count it:
      _COVER_HEADING_FONTS counts font-size-SETTING CALLS (this draw adds none), and
      test_the_cover_is_the_only_hand_drawn_heading counts draws whose text is one of
      two literals. Unguarded, the only test that reddens is the golden page-1 snapshot
      (1 failed, test_both_reports_match_the_golden_file) -- a different net, on a
      different fixture, and it is defeated by any guard the golden fixture does not
      satisfy (demonstrated with a per-job datum; note _render_title_page's own
      `if job.settings.prepared_by:` is exactly such a branch and no fixture sets it).
      "The cover is bounded" / "the cover bound … [is] closed" is therefore false. Decide
      the design: if the cover may draw any number of headings, delete the two bound
      tests and the claim; if it may not, count DRAWS (fragments), not calls or strings.
  B2  §4.48 still publishes completeness claims the mechanism does not provide.
      (a) :4469 "every route above, and any route added later, arrives as one number on
          one fragment" -- false for a route that draws no fragment. Measured: a
          PIL-rendered "Installation Summary" via pdf.image() and a
          pdf.free_text_annotation() each put visible text on the page with ZERO
          fragments; the observer records nothing and pypdf extracts ""; 64 passed over
          builder+golden with the image on the COVER, unguarded. TODO G18-O2, written in
          the same commit, says the opposite of this sentence.
      (b) :4478-4480 "exercises all six public drawing routes" -- table() is a seventh
          public text route: a 20pt table heading reaches the observer (6 fragments) and
          reddens the invariant, but the coverage test never runs it. The observer covers
          table; the test's written list does not. (Confirms G18-O2, not a blindness.)
      (c) :4494-4502 (and the class docstring at tests/test_pdf_section_builders.py:705-706)
          "the chapters still unreached are enumerated and attributed … in
          tests/test_report_output_survives_refactor.py". Measured: the output class's
          own fixtures reach 15/16 (_everything) and 16/16 (_with_blueprints) chapters;
          the seven in _UNREACHED_CHAPTERS are all reached by _with_blueprints. "Still
          unreached" is zero for this class, and the list being cited measures the GOLDEN
          fixture. Stated in a paragraph headed "Coverage, stated rather than implied",
          it points the reader at an enumeration of something else.

NOT BLOCKING (see file)
  N1 The "sees the real chapter headings" test does forbid a blind observer (wrong class,
     firing on nothing, empty text all redden it). It does not guard the attribution
     half: _calling_functions returning {"chapter_title"} plus a write_html stray is
     64 passed. Add a negative control inside the test.
  N2 Seventh route named: table(). Non-fragment routes named: image(), free_text_annotation().
  N3 TODO G18-O1 says "five chapters still unreached by any fixture here"; measured 7 by
     the golden fixture and 0 by the builder fixtures. Five is not reproducible.
  N4 A plain set_font(..., 14.99) literal IS caught (a float constant is "unresolvable"
     to the static resolver). 14.99 is uncaught only via a route the static scan cannot
     read, e.g. local_context(font_size_pt=14.99) -- measured green, as admitted.

Do not implement any pending spec until B1-B2 are gated.
```

---

## Evidence (every row run in this gate)

| Check | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | `e911d31`, `4d1cde7`, `cfdcba8`, `b737b3a`, `f454b33`, `5941f9e` — 6 |
| Working tree | `git status --porcelain` | empty before; after, only this report |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6703 passed, 3 skipped, 2 deselected, 22 warnings in 801.30s**, exit 0 |
| Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed**, exit 0 |
| Test counts | `--collect-only -q` per file, and over the 13 name-matched files | pdf builders **51**, excel builders **31**, golden **13**; aggregate **248** (4+2+31+3+26+5+51+50+3+1+13+36+23) |
| Line counts | `wc -l` at HEAD and at `5941f9e^` | **638** / **1,806**; before **526** / **1,732** |
| Adjacent count | checklist items between `## Adjacent` and the next `##` | **37** (heading says 37) |
| Production unchanged | `git diff --stat 5941f9e..HEAD -- api/` | empty |
| Static scan | added lines `origin/main..HEAD` minus docs/cycles (**2,182**) for secrets / `os.system` / `shell=True` / `eval` / `exec` / `pickle` / SQL f-string | no hits |
| Thresholds / pending | `git diff --name-only origin/main..HEAD -- docs/thresholds.md docs/pending/` | thresholds untouched; pending file deleted in `5941f9e` |
| Chapter coverage of the class's own fixtures | `_headings_drawn(_everything())` / `(_with_blueprints())` | 15/16 chapters (misses Proposed Page Copy) / **16/16** |
| `_UNREACHED_CHAPTERS` vs those fixtures | set intersection with the observed titles | all **7** reached by `_with_blueprints()` |
| `write_html` document state | `fpdf 2.8.7`: `font_size_pt` before/after `write_html("<h1>Gate</h1>")` | 12 → **12**; the fragment carries 24 — the spec's rationale is true |
| Text-emission points | grep of installed fpdf2 | text operators emitted only at `fpdf.py:3430` (`text()`) and `:4089` (`_render_styled_text_line`); every other text route funnels through the latter |
| G18-N1 | `len(ast.parse(inspect.getsource(generate_excel_report)).body[0].body)` | **15**; `ast.walk` over the same tree is 16 because it counts the `FunctionDef` node itself |

---

## B1 — the cover is the one sanctioned region, and nothing bounds what it draws

`_render_title_page` is exempt by name (`_SANCTIONED`), and every fragment it draws is
accepted however many there are and however large. The two tests that exist to bound it measure
the wrong noun:

- `tests/test_pdf_section_builders.py:547-569` (`_COVER_HEADING_FONTS = 2` at :342) counts
  *font-size-setting expressions* inside the function. A draw that reuses the font already set
  adds none, so the count stays 2.
- `tests/test_pdf_section_builders.py:779-786` counts *draws whose text is exactly*
  `"TalkingToad"` or `"SEO Audit Report"`. New text is not counted.

Mutant (archive copy, one edit after the "SEO Audit Report" cell in
`api/services/report_generator.py:1123`):

```python
    if job.llms_txt_custom:
        pdf.cell(W, 15, "Installation Summary", align='C', new_x="LMARGIN", new_y="NEXT")
```

Measured: page 1 extracts as `['TalkingToad', 'SEO Audit Report', 'Installation Summary',
'Prepared for: …', …]`; `_headings_drawn(_everything())` contains
`(24.0, 'Installation Summary', True)`. **Full suite in the copy: 6702 passed, 4 skipped,
2 deselected, exit 0** (the live tree reports 6703/3 — the archive lacks `.git`, so its one
git-dependent test skips). Both cover tests are green: the static count is still 2, and the
draw test still sees exactly the two literals.

Without the `if`, the same draw is caught by exactly one test,
`test_both_reports_match_the_golden_file` ("PDF page 1 changed") — not by either invariant.
That net is a text snapshot of a different fixture (the golden `CrawlJob(target_url=TARGET)`),
and it is blind to any cover text behind a branch that fixture does not take. The cover already
has one such branch (`if job.settings and job.settings.prepared_by:` at
`report_generator.py:1134`, which no fixture in this suite satisfies), so the conditional form
is the realistic one.

This is the same finding as gate 18's B2, one level on: gate 18 showed an *unresolvable size*
was counted as 0 and the fix made it count; it still counts calls, not drawings. A heading
drawn with a call that already exists is uncounted.

**Fix direction.** Either drop the exemption's bound tests and say the cover may draw freely
(then delete "bounded" from the spec), or bound it on the page: count fragments at
`_HEADING_PT` or above recorded inside `_render_title_page`, and assert the exact set of their
texts, not a count of font calls or two literals.

---

## B2 — three completeness claims in §4.48 that the mechanism does not support

### (a) "any route added later arrives as one number on one fragment" (:4469)

True of every route that draws a text fragment; false as written. Two public fpdf2 methods put
visible text on a page with no fragment at all, measured here:

| Route | Observer sees | `pypdf` text |
|---|---|---|
| `pdf.image(Pillow image with "Installation Summary")` | `[]` fragments | `''` |
| `pdf.free_text_annotation(text="Installation Summary", …)` | `[]` fragments | `''` (a `/FreeText` annotation, which viewers render) |

Placed on the cover unguarded, both are **64 passed** over
`tests/test_pdf_section_builders.py` + `tests/test_report_output_survives_refactor.py`
(the golden snapshot included). The claim appears three times in this commit — spec :4469,
the helper's docstring at :674-675 ("all arrive here as one number on one fragment"), and the
class docstring at :700 ("A heading is caught by what it looks like on the page, whatever drew
it") — and both docstrings are false for either of these routes. TODO G18-O2, added by this
same commit, states the correct
version: "A route fpdf2 adds that bypasses both `_render_styled_text_line` and `text()` would be
invisible until someone adds it here." The spec sentence should say that, or say "every route
that draws a text fragment".

### (b) "exercises all six public drawing routes" (:4478-4480)

`pdf.table()` is a seventh public route that draws text. Measured: a
`headings_style=FontFace(emphasis="BOLD", size_pt=20)` table inside
`_render_blueprints_section` is observed (two fragments, 20pt each) and reddens
`test_every_heading_on_the_page_came_through_chapter_title[_with_blueprints]` — the observer
covers it. The coverage test does not run it, so the test name
(`…cover_every_drawing_route`), which is the file's statement of what is covered, is false.
This is the recorded residual, exactly as the author says; the fix is one more parametrize
entry (`table`) and, if desired, a comment naming the non-fragment routes as out of scope
rather than covered.

### (c) The coverage paragraph (:4494-4502, and the class docstring at :705-706)

> The output class sees only what a fixture renders. `_with_blueprints()` was added for the one
> section no other fixture reaches … and the chapters still unreached are enumerated and
> attributed to their own test files in `tests/test_report_output_survives_refactor.py`.
> What neither class catches is a heading set below `_HEADING_PT` …

The sentence in the middle cannot be about this class. Measured in this gate:

- `_headings_drawn(_everything())` sees 15 of the 16 chapters (Proposed Page Copy is the one
  `_FIXTURE_OMITS` declares); `_with_blueprints()` sees **16 of 16**.
- All **seven** entries of `_UNREACHED_CHAPTERS` are rendered by `_with_blueprints()`.

So "the chapters still unreached" is the empty set for the output class. The seven belong to
the *golden* fixture, in the other file. A paragraph headed "Coverage, stated rather than
implied" that cites an enumeration of a different fixture's gaps is not stating this class's
coverage; the class's actual gap — a heading behind a branch no fixture takes — is the one
TODO G18-O1 records and nothing enumerates. Add the qualifier ("the seven chapters the golden
fixture does not open"), or replace the clause with the gap that is actually this class's.

The final sentence ("What neither class catches is a heading set below `_HEADING_PT`") reads as
exhaustive. It is not: neither class catches a cover draw beyond the counted two (B1), and the
static class does not catch a heading in an unrendered branch if it is drawn through an
unrecognised route.

---

## What I attacked and what held, in the order requested

### 1. Break the OUTPUT invariant

Done, via the cover (B1): a 24pt text heading on page 1, full suite green. What did **not**
break, and is worth stating:

- **Both observation points are the right ones for text in fpdf2 2.8.7.** The only two places
  the library emits text-showing operators are `fpdf.py:3430` (`text()`) and `:4089`
  (`_render_styled_text_line`). `cell`, `multi_cell`, `write`, `write_html`, text regions and
  `table()` all reach the second. A seventh text route does not exist to find.
- **The per-fragment read is necessary and correct.** `write_html("<h1>")` leaves
  `font_size_pt` at 12; the fragment carries 24. Measured. Reading the document would have
  missed gate 18's mutant; the author's stated reason is true.
- **Deferred rendering is caught.** The observer is installed around the whole
  `generate_pdf_report(...)` call, `pdf.output()` included (`_headings_drawn` :680-684), so a
  flush during output is observed. At flush time there is no `chapter_title` frame on the stack,
  so a deferred draw is recorded *unsanctioned* — a false red, not a false green. The dangerous
  direction does not exist here.
- **The 24-frame walk can only produce false reds.** Measured: the walk collects 13–14
  distinct function names at the real report's draw points (max over 39 draws under
  `_with_blueprints()`), against a budget of 24. A chapter drawn through a deeper chain would be
  flagged, which the author would see; depth is not an evasion route.
- **14.99pt.** `local_context(font_size_pt=14.99)` is green, as admitted. But a plain
  `set_font('helvetica','B',14.99)` literal is **red**: `_resolve_size` accepts only `int`
  constants, so a float is "unresolvable" and the static class fails it. The admission is
  narrower than the sentence implies — the number is uncaught only where the static scan is
  already blind.
- **Gate 18's four routes are genuinely closed.** Rebuilt: `write_html("<h1>")` → 1 red
  (24.0pt fragment); `local_context(font_size=18)` → 1 red (51.02pt);
  `set_font(..., **{"size": 18})` → 1 red; `font_size_pt = 10; += 8` → 1 red. Also rebuilt:
  `set_font_size(18)`, `font_size_pt = 18`, `local_context(font_size_pt=18)`, name-passed 16pt,
  `_gate_heading(size=18)`, `chapter_title` default 12, positional `chapter_title(…, 12)`,
  20pt cover literal, 20pt cover module constant, `_para` default 16 — all red; 9pt control 0.
  That is fourteen builds covering every route the commit names plus the `**{"size": …}` dict
  route it counts among the thirteen but omits from the list; each re-derived here.

### 2. Is there a seventh public drawing route?

Yes: **`table()`** (`tests/test_pdf_section_builders.py:711-712`). It reaches the observer but
is absent from the coverage test's six. Two further routes put content on the page with no
fragment at all — `image()` and `free_text_annotation()` — and are invisible to both the
observer and the snapshot. Naming the first closes G18-O2; the other two are the reason B2(a)
should not say "any route".

### 3. Can the observer be broken while `test_the_observer_sees_the_real_chapter_headings` stays green?

For the three breakages named in the question, no — each reddens it (measured in archive copies):

| Break | Builder file |
|---|---|
| `_OBSERVED = ()` — nothing patched, the observer fires on nothing | 8 failed, incl. `test_the_observer_sees_the_real_chapter_headings` |
| every text recorded as `""` — the observer is blind to what was drawn | 2 failed, incl. the same test |
| a watched name that no longer exists on `FPDF` (the owner lookup at :658-661 misses) | 10 failed, incl. the same test — the assert fires before any draw |

But the test guards only the *recording* half. The **judgement** half is unguarded:
`_calling_functions` returning `{"chapter_title"}` (so `functions & _SANCTIONED` is always
truthy) plus gate 18's `write_html("<h1>")` stray is **64 passed** over the two report files,
with the 24pt fragment recorded as sanctioned. The test cannot distinguish "attribution works"
from "attribution always says yes". A two-line negative control fixes it: inside the test,
draw a stray at 18pt on a bare `FPDF` through the observed points and assert it is recorded
**unsanctioned**, and draw one chapter through `chapter_title` and assert it is recorded
sanctioned. (N1.)

### 4. §4.48 sentences, checked one by one

| Line | Sentence | Verdict |
|---|---|---|
| 4460-4464 | "A static scan over sizing syntax cannot be completed …" | true |
| 4464-4468 | "renders the report with fpdf2's drawing points observed, reads the size off each text fragment … requires any fragment at `_HEADING_PT` or above to have come through `chapter_title` or the cover" | true, except that the `text()` observation reads `self.font_size_pt` off the document, not a fragment (N4) |
| 4468 | "How the size was set is not consulted" | true |
| 4469 | "every route above, and any route added later, arrives as one number on one fragment" | **false** as written (B2a) |
| 4470-4473 | "`_render_styled_text_line` … `cell`, `multi_cell`, `write`, `write_html` and the text-region API all funnel into … and `text()`, the one low-level call that does not" | true for fpdf2 2.8.7 text emission |
| 4473-4475 | "`write_html("<h1>")` leaves `font_size_pt` at 12 while the fragment carries 24" | **true, measured** |
| 4478-4480 | "exercises all six public drawing routes" | the six are exercised; "every drawing route" is false (B2b) |
| 4483-4485 | "requires every chapter in `_ALL_CHAPTERS` to be observed" | true, and it is; it does not cover attribution (N1) |
| 4487-4492 | "two fail-open holes gate 18 found closed … the cover bound treated an unresolvable size as 0" | those two are closed (cover-constant mutant reddens the static test); the bound still does not bound (B1) |
| 4494-4502 (and class docstring 705-706) | coverage paragraph | **false/misattributed** (B2c) |
| 4505-4511 | "Thirteen mutants … Every route above was rebuilt … [list]" | the count is 13 and all 13 redden, but the list names **twelve** (it omits the `**{"size": …}` dict route named at 4456) (N5) |

### 5. Published counts

All re-derive, at HEAD:

- `tests/test_pdf_section_builders.py` **51**, `tests/test_excel_sheet_builders.py` **31**,
  `tests/test_report_output_survives_refactor.py` **13**.
- **248** over the 13 `tests/test_*.py` files whose names contain report / excel / pdf
  (51 + 31 + 13 + 4 + 2 + 3 + 26 + 5 + 50 + 3 + 1 + 36 + 23). "The 13 files" is exact for test
  modules; a literal filename match under `tests/` also catches `tests/golden_site/report.py`
  and `tests/fixtures/report_golden.json`, which are not tests.
- `wc -l`: **638** (`excel_generator.py`) and **1,806** (`report_generator.py`); at `5941f9e^`
  **526** and **1,732**.
- Adjacent: **37** checkbox items between `## Adjacent` and the next `##` heading, matching the
  heading's `(37)`.
- "238 → 248" and "41 → 51" in the commit message are consistent with gate 18's 238/41.

### 6. G18-N1 — the author is right, and I was wrong

`len(ast.parse(inspect.getsource(generate_excel_report)).body[0].body) == 15`: docstring, two
assignments, nine builder calls, the buffer assignment, `wb.save()`, `return`. Gate 18's "16"
came from `sum(isinstance(n, ast.stmt) for n in ast.walk(tree))`, which counts the enclosing
`FunctionDef` node as a statement. Same tree, different ruler, and the 15 matches the assertion
message's enumeration exactly. The TODO entry records the measurement, which is what the entry
should do. No change needed.

---

## On dropping the red-set sizes

The decision is defensible and I would not reverse it. What is published now — "each reddens at
least one test, each attributable, the control reddens nothing" — is an existential claim over
tests, and I verified every instance of it here. Nothing in the drop makes the claim
unverifiable; the counts were unverifiable because they were scope-dependent, and a scope-free
integer was the defect, not the measurement.

What is genuinely lost is *breadth* as a regression signal: a red set that narrows from 3 to 1
after a test is weakened still satisfies "reddens at least one", so the published integers never
caught that either. If they come back, publish them with the pytest invocation that produced
them and derive them mechanically; do not type them.

The residual in that paragraph is the list, not the numbers: "Every route above was rebuilt:"
names twelve of the thirteen. That is the same hand-list-versus-measurement shape the batch has
been fighting, in the sentence that announces the measurements.

---

## Also checked, and true (stated plainly)

- `grep -n` of the installed fpdf2: text operators are emitted only in `text()` and
  `_render_styled_text_line`; the observer's two points are complete for text. The commit's
  central technical claim — that the size can be read at draw time whatever set it — holds for
  every text route I could construct.
- The static class's positional read (`node.args[1]`) now catches `chapter_title("…", 12)`;
  rebuilt, 2 red.
- The static class's cover bound now treats an unresolvable size as heading-sized; the
  module-constant 20pt cover mutant reddens `test_the_cover_exemption_is_bounded`.
- `_with_blueprints()` does open Proposed Page Copy and reaches every chapter; the class's
  fixtures are sufficient for every chapter, which is why B2c is a documentation defect rather
  than a coverage defect.
- Production code is unchanged since `5941f9e` (`git diff --stat 5941f9e..HEAD -- api/` empty),
  so the behaviour-equivalence claim rests on unchanged code as stated.
- Pending spec deleted in `5941f9e`; `docs/thresholds.md` untouched; no secrets, `os.system`,
  `shell=True`, `eval`, `exec`, `pickle` or SQL f-string in 2,182 added non-cycle lines.
- Frontend untouched (no file in range); vitest 55/427 green.

## Non-blocking observations

- **N1 — the observer's judgement is untested.** See §3. One in-test negative control closes it.
- **N2 — route list.** `table()` is the seventh text route; `image()` and
  `free_text_annotation()` are non-fragment routes. The first belongs in the parametrize list;
  the others belong in a stated exclusion.
- **N3 — TODO G18-O1's "five chapters still unreached by any fixture here"** is not
  reproducible: the golden fixture leaves seven, and the builder fixtures leave none. If the
  intent was "five detail chapters", those are rendered too. Worth correcting while it is
  adjacent, since the same sentence is the one B2c leans on.
- **N4 — "reads the size off each text fragment"**: true for the styled path, not for `text()`,
  which reads `self.font_size_pt`. Wording only.
- **N5 — the thirteen-mutant list names twelve** (no `**{"size": …}` entry). The count is right;
  the enumeration is short by one.
- **N6 — LEARNINGS.md was not touched by this batch.** The rule is "after fixing any real bug,
  add a Fix-log entry"; five gates' findings were fixed here without one. Consistent with the
  rest of the batch, so recorded rather than charged.

## State

Tree clean before and after; no tracked file written by the gate; the only untracked entry is
this report. Six commits remain unpushed on `main`. The production refactor is unchanged and
behaviour-preserving; the rejection is about the output invariant's one exemption and two
sentences in the passage that describes it.

**VERDICT: REJECTED**
