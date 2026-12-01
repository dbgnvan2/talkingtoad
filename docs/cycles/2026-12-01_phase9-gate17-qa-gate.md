# Phase 9 Gate 17 — QA gate, `origin/main..HEAD` (4 commits; new since gate 16: `cfdcba8`)

**Range:** `4505785..HEAD` — `5941f9e` (the decomposition), `f454b33`, `b737b3a` (read by
gate 16), `cfdcba8` (this gate's review target)
**HEAD:** `cfdcba8` (`origin/main` = `4505785`, 4 ahead)
**Reviewer:** external QA gate. Read-only `git` in the live tree; every mutant built in a
`git archive cfdcba8` copy under `~/.hermes/cache/scratch/gate17/`; no tracked file written,
no `stash`/`reset`/`checkout`/`restore`/`clean`/`worktree` run. The tree was clean before the
gate and clean after it, with one untracked entry: this report.
**Verdict:** **REJECTED** — not on the code, which is a real improvement, and not on a count:
every published figure re-derives, and the four red-set figures re-derive exactly. It is
rejected on two sentences the fix publishes about itself. Both are universal claims about what
the new test enforces, and each has a one-edit counterexample that is green over the **whole
suite (6,689 passed)**. The invariant quantifies over integer *literals* in `set_font`; the
prose quantifies over *font sizes*. `chapter_title`'s own `size=18` is the first non-literal,
and it is the number the threshold argument rests on.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED
Range: 4505785..HEAD (4 commits); review target cfdcba8 (gate 16 read b737b3a)
Suite:    6690 passed, 3 skipped, 2 deselected, 22 warnings in 386.68s, EXIT 0
Frontend: 55 files / 427 tests passed, EXIT 0   (no frontend file is in the range)
Figures:  ALL CORRECT -- 31 / 38 / 13 = 235 over the 13 name-matched files; 638 / 1,806
          lines; excel 11 functions / 10 _sheet_* / 9 called, orchestrator 40 lines /
          15 direct statements, largest _sheet_summary 91; report 27 functions, 19
          _render_* / 18 called, 89 / 22; full fixture 19 pages / 15 of 16 chapters;
          golden 14 pages = 9 chapters + 5 detail chapters, 7 unreached (keys = derived);
          TODO header 34 = 34 items in its own section
Red sets: the four published figures re-derive EXACTLY -- blueprints 2, heading-on-existing-
          page 2, getattr dispatch 3, audit-guarded 2 (over test_pdf_section_builders.py
          alone). Each is invariant 1 + the 15..23 band test (+ page enumeration for the
          getattr one). A heading at 24pt reds 1, not 2.
Mutations: 17 built in git-archive copies; the four rebuilds red as published; 7 evasions
          GREEN, two of them green over the full suite.
Tree:     thresholds untouched, pending file deleted (5941f9e), no secrets (137 added lines
          outside docs/cycles, no hits), no tracked file modified by the gate.

BLOCKING
  B1  tests/test_pdf_section_builders.py:337-340 (and §4.48 l.4440-4445, and the commit
      message): "Every heading-sized font in report_generator.py is drawn by chapter_title
      ... so a chapter cannot exist without appearing there." False. `_heading_fonts`
      collects only `ast.Constant` ints, so ANY size passed as a name is invisible at ANY
      value: `_gate_pt = 16; set_font('helvetica','B',_gate_pt)` in
      _render_blueprints_section, new page + heading, is GREEN over the full suite
      (6,689 passed). A module-level `_gate_heading(pdf, text, size=18)` -- chapter_title's
      own signature -- called from the same section is GREEN over all 235 report tests.
      The docstring's "WHAT IT DOES NOT CATCH" names 14pt-and-below only; the real limit is
      "a literal int", which is a syntactic corner, not a numeric one.
  B2  Commit message: "a third test asserts that gap still exists so the threshold cannot
      quietly stop meaning what its docstring says." False. The band test builds its size
      set with the same `ast.Constant` filter, so chapter_title's 18 was never in it.
      `def chapter_title(self, title, size=18)` -> `size=12` reddens NOTHING: 235/235
      report tests green, full suite 6,689 passed. The one number the threshold is
      justified by can change without a red anywhere.

NOT BLOCKING (see file): N1 the 2s are half band-test; N2 "all of them used 16" is not in
the record; N3 "the excel module docstring" was the test module's; N4 TODO 34 is
section-local (59 unchecked in the file); N5 15/23 duplicated and not in thresholds.md;
N6 the cover exemption is unbounded but the golden text snapshot is the net; N7 owner map
attributes nested defs to the enclosing function (safe direction).

Do not implement any pending spec until the fix for B1-B2 is gated.
```

---

## Evidence (every row run in this gate)

| Check | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | `cfdcba8`, `b737b3a`, `f454b33`, `5941f9e` — 4 commits |
| Working tree | `git status --porcelain` | empty before; after the gate the only entry is `?? docs/cycles/2026-12-01_phase9-gate17-qa-gate.md` |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6690 passed, 3 skipped, 2 deselected, 22 warnings in 386.68s**, exit 0 |
| Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed**, 49.57s |
| Test counts | `pytest --collect-only -q` per file, 13 name-matched | excel builders **31**, pdf builders **38**, golden **13**; aggregate **235** |
| Line counts | `wc -l` on HEAD | excel **638**, report **1,806** |
| AST, excel | top-level `def`s | **11**; `_sheet_*` **10**; called from orchestrator **9**; `generate_excel_report` **40 lines / 15 direct statements**; largest `_sheet_summary` **91** |
| AST, report | same | **27**; `_render_*` **19**, called **18**; orchestrator **89 lines / 22 direct statements** |
| Literal font sizes | AST over every `set_font` | `[8, 9, 10, 11, 12, 13, 14, 24, 48]` — nothing in 15..23, as claimed |
| Full fixture | rendered, `_page_headings()` | **19 pages**, **15** of **16** chapters as page-leading lines |
| Golden fixture | rendered, `_page_headings()` | **14 pages**: 9 chapters + 5 detail chapters; **7** unreached; `_UNREACHED_CHAPTERS` keys **7**, derived **7** |
| TODO header | section count vs header | header `(34)`; **34** `- [ ]` items in that section. The file has **59** unchecked items overall |
| cfdcba8 changes no production code | `git show --stat cfdcba8` | gate-16 file, §4.48, 3 test files — no `api/` file |
| Static scan | `git diff -U0 cfdcba8^..cfdcba8 -- . ':(exclude)docs/cycles' \| grep '^+'` (**137** lines) → secrets / `os.system` / `shell=True` / `eval` / `exec` / `pickle` / SQL f-string | **no hits** |
| Thresholds | `git diff --name-only origin/main..HEAD -- docs/thresholds.md` | **0 files** |
| Pending spec | `git log --name-status origin/main..HEAD -- docs/pending/` | `5941f9e` `D 2026-11-30_phase9-decomposition.md` (folded) |

---

## Mutations

All in `git archive cfdcba8` copies. Each edit asserts the anchor occurs exactly once, is
present after the write, and that the module compiles; the working tree is never written.

### The four published figures, rebuilt (collected: `tests/test_pdf_section_builders.py` alone)

| # | Mutation | Red | Red set |
|---|---|---|---|
| P1 | page + 16pt heading drawn in `_render_blueprints_section` | **2** | `test_no_section_draws_its_own_heading`, `test_the_threshold_still_separates_headings_from_body_text` |
| P2 | P1 at **24pt** | **1** | `test_no_section_draws_its_own_heading` only |
| P3 | 16pt heading mid-page after the Systemic Defects chapter, `if prevalence:` | **2** | invariant + band |
| P4 | 16pt chapter in `_render_wp_audit_section` under `if audit.get('overlaps'):` (`[]`) | **2** | invariant + band |
| P5 | `getattr(pdf, "draw_gate_chapter")(job)`, method draws page + 16pt heading | **3** | invariant + band + `test_the_full_report_is_exactly_these_pages` |

**Verdict on the figures: exactly as published — 2, 2, 3, 2.** The composition matters and is
in N1 below: the invariant contributes 1 to each; the second red is the band test firing
because the mutant chose a size inside 15..23.

### Evasions of the new invariant

| # | Mutation | Collected | Red |
|---|---|---|---|
| A1 | `_gate_pt = 16; set_font('helvetica','B',_gate_pt)`; new page + heading in `_render_blueprints_section` | 38 / 235 / **full suite** | **0 / 0 / 0** — full suite **6689 passed, 4 skipped, 2 deselected, exit 0** |
| A2 | identical, size `18.0` (float) | 38 | **0** |
| A3 | identical, size `9 + 9` (computed) | 38 | **0** |
| A4 | 14pt ambient font: `set_font(...,14)` then a second `multi_cell` heading, no new `set_font` | 38 | **0** (the stated limit) |
| A5 | `chapter_title(self, title, size=18)` → `size=12` | 38 / 235 / **full suite** | **0 / 0 / 0** — full suite **6689 passed, exit 0** |
| A6 | `chapter_title("Dashboard Summary")` mid-page (existing title, no page break) | 38 | **0** |
| A11 | module-level `_gate_heading(pdf, text, size=18)` — chapter_title's own shape — called from `_render_blueprints_section` | 38 / 235 | **0 / 0** |

### The nets that do work, and the fixed N2

| # | Mutation | Collected | Red |
|---|---|---|---|
| A7 | 18pt second heading inside `_render_title_page` | 38 | 1 — the **band test**, not the invariant (the cover is exempt by design) |
| A8 | same at **24pt** inside the cover | 235 | 1 — `test_both_reports_match_the_golden_file` (the text snapshot; the invariant sees nothing) |
| A9 | `_CHAPTER_RENDERERS["Core Web Vitals"]` → `_render_vital_signs_section` (gate 16's M13) | 13 | **1** — `test_every_named_file_mentions_the_chapter_it_claims[Core Web Vitals]`. Gate 16's green mutant is now red: N2 is fixed |
| A10 | **new** literal title via `chapter_title(...)` mid-page (control) | 38 | 1 — `test_the_module_opens_no_chapter_the_list_does_not_name`. The `chapter_title` path is caught; only the avoidance paths are not |
| A12 | `_HEADING_PT = 15` → `14` (test file) | 38 | 1 — `test_no_section_draws_its_own_heading`. Confirms 14pt is in live use, so the docstring's stated reason for the floor is true |

The 4th skip in the archive copies is the `.git`-absent environmental skip: 6689 + 1 = 6690.

---

## Findings

### B1 — the invariant quantifies over literals; the sentence quantifies over sizes

`tests/test_pdf_section_builders.py:337-340`:

> This is a property of the module instead. Every heading-sized font in
> report_generator.py is drawn by `chapter_title`, which is the method the chapter-list
> test reads, so a chapter cannot exist without appearing there.

§4.48 (`docs/functional-specification.md:4440-4445`):

> Every `set_font` of 15pt or more in `report_generator.py` must sit in `_render_title_page`
> … so a chapter cannot be drawn without going through `chapter_title()`.

`_heading_fonts` (l.349-367) accepts an argument only if it is an `ast.Constant` whose value
`isinstance(..., int)` and `>= 15`. A size supplied as a name — a local, a parameter, a
module constant — is not a font size the test has any opinion about, at any value. So the
enforced property is "every `set_font` whose size is an **integer literal** of 15 or more
sits in `_render_title_page`", which is strictly narrower than both sentences.

Reproduced, both in `_render_blueprints_section` (the section no fixture renders):

```
A1  _gate_pt = 16
    pdf.set_font('helvetica', 'B', _gate_pt)
    pdf.multi_cell(W, 10, "Gate Seventeen Chapter")
    -> full suite: 6689 passed, 4 skipped, 2 deselected, exit 0

A11 def _gate_heading(pdf, text, size=18):          # chapter_title's own signature
        pdf.set_x(25.4); pdf.set_font('helvetica', 'B', size)
        pdf.multi_cell(W, 10, pdf.clean_text(text))
    called from _render_blueprints_section with a new page
    -> 235 passed, 0 failed (all 13 name-matched report files)
```

A11 is the one that matters, because it is not an exotic evasion: it is `chapter_title` with
a different name. `api/services/report_generator.py:92` is `def chapter_title(self, title,
size=18)` and l.95 is `self.set_font('helvetica', 'B', size)` — the module's only heading
helper is *itself* the shape the test cannot see. `_para` inside `_render_caveats_section`
(l.936-941, `size=10` default, called with `size=12`) is a second live example. Nothing
prevents a third, and copying the first is the obvious way to add a heading.

The docstring's admission is the wrong shape of admission: "WHAT IT DOES NOT CATCH. A heading
set at 14pt or below passes" tells a reader the limit is numeric. The limit is syntactic as
well, and the syntactic one has no floor.

### B2 — the number the threshold is justified by is not measured

Commit message, `cfdcba8`:

> 15 is not a guess: the module's direct font sizes run 8-14 and 24-48 with nothing in
> between, chapter_title's own size is 18, and a third test asserts that gap still exists
> so the threshold cannot quietly stop meaning what its docstring says.

The third test, `test_the_threshold_still_separates_headings_from_body_text` (l.387-406),
rebuilds the same literal-only set and asserts nothing in 15..23. `chapter_title`'s 18 is a
**default argument**, not a `set_font` literal, so it has never been in that set. The gap the
test guards is between 14 and 24 among direct literals; the size that makes 15 a separator is
a name in a different function.

```
A5  def chapter_title(self, title, size=18):  ->  size=12
    report tests (13 files): 235 passed, 0 failed
    full suite:              6689 passed, 4 skipped, 2 deselected, exit 0
```

Two of the three clauses above are true and re-derived (literal sizes
`[8,9,10,11,12,13,14,24,48]`; `chapter_title`'s default is 18). The third is false: the test
does not assert the gap that makes the threshold meaningful, so the threshold *can* quietly
stop meaning what its docstring says. With chapters at 12, a 14pt heading is not a corner
case — it is the same size as the chapters, and still passes.

The band test's own promise has the same shape: "If a legitimate 15-17pt sub-label ever
appears … this test is where that is noticed." A legitimate 15-17pt sub-label passed as a
parameter (as `_para` passes 12) is not noticed.

### What is genuinely fixed (checked, not assumed)

- Gate 16's B1 shape — a hand-drawn chapter in a section no fixture enumerates — is **red**
  at HEAD (P1/P2), where gate 16 measured it green at b737b3a.
- Gate 16's N1 — the `getattr` exclusion's justification. The docstring now says the
  exclusion covers the three `job`-attribute reads (the orchestrator has exactly three:
  l.1756, l.1785, l.1789) and names the test that covers dispatch. The `getattr` renderer
  shape still reds 3 (P5), so dispatch is covered in fact, not only in prose.
- Gate 16's N2 — `_CHAPTER_RENDERERS` checked on its own. Rebuilt: A9 reds exactly the one
  parametrised mention test, which was green at gate 16.
- Gate 16's B2 wording — §4.48 now names the membership ("the first mutant reddens one test
  (the enumeration) and the second reddens two (the enumeration and the call-list pin)"),
  and the memberships match gate 16's M11/M12.
- Gate 16's N3 — 10 `_sheet_*`, 9 called, `_sheet_image_details` nested. Re-derived.

---

## Non-blocking observations

**N1 — the four figures are right, their composition is not what a reader will infer.**
The invariant contributes exactly **1** red to each of P1, P3, P4, P5. The second red in P1,
P3 and P4 is `test_the_threshold_still_separates_headings_from_body_text`, which fires because
the mutant chose 16 — a size inside the 15..23 band — not because it is a chapter. P2 (24pt)
reds 1. So a heading at 24pt is caught once, not twice, and "reddens 2" should not be quoted
later as "caught by two independent checks".

**N2 — "all of them used 16" is a claim about work no artefact records.** Gate 16's file
records the mutant *shapes* and the recommendation "`B`, size >= 16"; it does not record the
sizes used. I rebuilt them at 16 and reproduced 2/2/3/2, so the sentence is consistent with
the record — but if the docstring is going to state the sizes of four mutants, the sizes
belong in the gate file that built them.

**N3 — misattribution in the commit message.** "the excel module docstring said 'an
orchestrator over nine builders'" — the string was in the **test** module's docstring
(`tests/test_excel_sheet_builders.py:6`); `api/services/excel_generator.py`'s docstring says
"one builder per sheet" and carries no count. Gate 16's N3 cited the right file. The fix
landed in the right place; only the description is wrong.

**N4 — the TODO header is section-local.** Header `(34)` equals the 34 `- [ ]` items in the
"Adjacent — found while fixing, deliberately not swept in" section, which is the right thing
to check. The file carries 59 unchecked items in total, so gate 16's phrasing "34 top-level
items (0 nested)" is not a fact about the file. Carried from gate 16; cfdcba8 did not touch
TODO.md.

**N5 — 15 and 23 live twice and nowhere canonical.** `_HEADING_PT = 15` (l.316) and the band
test hardcodes `15 <= s <= 23` (l.403). Raising `_HEADING_PT` would leave the band test
asserting a different band. Neither number is in `docs/thresholds.md`, which CLAUDE.md says
owns numeric bounds. The two constants want to be one, and the band wants to be
`_HEADING_PT .. chapter_title`'s size - 1.

**N6 — the cover exemption is unbounded, and its net is a text snapshot.** Anything inside
`_render_title_page` passes the invariant, at any size and any number of times (A7 at 18pt:
0 reds from the invariant). What catches a *new* cover heading is
`test_both_reports_match_the_golden_file` (A8 reds it). A second heading that reused text
already on the cover, at 24pt, would be invisible to both. Corner, stated so the exemption's
scope is not mistaken for "the title only".

**N7 — the owner map is lenient inside the cover.** `owner.setdefault(line, node.name)` over
a function's whole line range attributes a nested function's `set_font` to its enclosing def.
For a section that is the safe direction (still red); inside `_render_title_page` it extends
the exemption to any nested helper. Not a live hole; a note for whoever tightens B1.

**N8 — the module scoping is load-bearing.** The suite's own warnings name an existing
16pt heading outside this module: `api/routers/crawl.py:4208`,
`pdf.set_font('Arial', 'B', 16)`, in the AI-image PDF. It does not falsify the invariant,
which is scoped to `report_generator.py`, but an extension of the AST check across modules
would red on it today and needs that site declared first.

---

## Re-derived figures (all correct)

| Figure | Published | Re-derived |
|---|---|---|
| Test counts, the three files | 31 / 38 / 13 | 31 / 38 / 13 |
| Aggregate over the 13 name-matched files | 235 | 235 |
| Module line counts | 638 / 1,806 | 638 / 1,806 |
| Excel functions / builders / called | 11 / 10 / 9 | 11 / 10 / 9 |
| Excel orchestrator | 40 lines / 15 stmts | 40 / 15 (direct body statements) |
| Report module functions | 27 | 27 (19 `_render_*`, 18 called) |
| Report orchestrator | 89 lines / 22 stmts | 89 / 22 |
| Full fixture | 19 pages / 15 chapters | 19 / 15 of 16 |
| Golden fixture | 14 pages / 9 chapters / 5 detail / 7 unreached | 14 / 9 / 5 / 7 (keys = derived) |
| TODO header | 34 | 34 (items in its own section) |

---

## State

- Working tree clean before and after; the only new path is this report.
- No tracked file modified by the gate; no `git stash`, `restore`, `checkout`, `reset`,
  `clean`, or `worktree` was run.
- All 17 mutants live under `~/.hermes/cache/scratch/gate17/` (`base/` + `work/<name>/`),
  each a `git archive cfdcba8` copy.
- `docs/thresholds.md` untouched; the pending spec was folded and deleted at `5941f9e`.
- Verdict is binary and matches the evidence: the suite is green everywhere it was run, and
  the two blocking items are claims, each with a full-suite-green counterexample.
