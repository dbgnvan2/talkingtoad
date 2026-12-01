# Phase 9 Gate 18 — QA gate, `origin/main..HEAD` (5 commits; new since gate 17: `4d1cde7`)

**Range:** `4505785..HEAD` — `5941f9e` (the decomposition), `f454b33`, `b737b3a`, `cfdcba8`
(read by gates 14–17), `4d1cde7` (this gate's review target)
**HEAD:** `4d1cde7` (`origin/main` = `4505785`, 5 ahead)
**Reviewer:** external QA gate. Read-only `git` in the live tree; every mutant built in a
`git archive HEAD` copy under `~/.hermes/cache/scratch/gate18/`; no tracked file written, no
`stash`/`reset`/`checkout`/`restore`/`clean`/`worktree` run. The tree was clean before the gate
and clean after it, with one untracked entry: this report.
**Verdict:** **REJECTED** — the resolver is a genuine improvement and six of the eight published
red sets re-derive over the whole suite, but the sentence the commit is built around is still
wider than its mechanism. "An unresolved size is a failure" is true of sizing expressions the
scan *recognises*; a sizing it does not recognise yields no expression at all and passes. Two
such forms put a chapter in the report with the full suite green (**6,692 passed, 4 skipped,
exit 0** in the archive copy): `pdf.local_context(font_size=…)` — a route fpdf2 documents in
the docstring of the method the scan ignores — and a `**{"size": …}` keyword. A third,
`write_html` headings, is green over all 41 builder tests (the heading sits in the same
unreached section). Two more claims fail on their own mechanism: the cover bound treats
"unresolvable" as 0, and the `chapter_title` call-site floor reads keywords only, so the drift
gate 17 found is still reachable from the call site.

---

## Paste-ready block for Claude Code

```
VERDICT: REJECTED
Range: 4505785..HEAD (5 commits); review target 4d1cde7 (gate 17 read cfdcba8)
Suite:    6693 passed, 3 skipped, 2 deselected, 22 warnings in 413.91s, EXIT 0
Frontend: 55 files / 427 tests passed, EXIT 0   (no frontend file in the range)
Figures:  ALL CORRECT -- 41 pdf / 31 excel / 13 golden = 238 over the 13 name-matched
          files (38 -> 41 in the pdf file; 235 before); 638 / 1,806 lines by wc -l
          (526 / 1,732 before); excel 11 module functions (10 _sheet_*, 9 called),
          largest _sheet_summary 91; orchestrator 40 lines / 15 executable stmts;
          report 27 (26 def + 1 async def), 19 _render_* / 18 called, largest
          _render_caveats_section 184; orchestrator 89 / 22; golden 14 pages =
          9 chapters + 5 detail, 9 worksheets, 7 unreached / 7 derived.
Red sets: six of eight re-derive at BOTH scopes (name-16 1, helper-18 2, ct-12 1,
          control 0, set_font_size 2, font_size_pt 2). Two do not: cover-20 is 1
          over test_pdf_section_builders.py alone and 2 over the suite (adds the
          golden snapshot); _para-16 is 3 and 7 (adds golden, page count, unreached
          list, and test_domain_issue_filter.py::test_pdf_export_reflects_the_filter).
          Published as "1, 2, 1, 1, 3 and 0" with no scope, in the paragraph that
          names unscoped red sets as the gate-15/16 error.
Mutations: 18 built in git-archive copies. 4 evasions GREEN over the full suite
          (6,692 passed, exit 0); 1 more green over the builder file (write_html);
          1 more (cover, unresolvable size) red only on the golden snapshot.
Tree:     clean before and after; no tracked file modified; thresholds untouched;
          pending file deleted in 5941f9e; 1,944 added lines outside docs/cycles,
          no secrets / os.system / eval / exec / pickle / SQL f-string.

BLOCKING
  B1  tests/test_pdf_section_builders.py:343-365, spec 4452-4461 & 4491-4494.
      "Resolves every set_font size expression ... an unresolved size is a failure
      ... so a chapter cannot be drawn without chapter_title()" is false. A sizing
      that yields no expression is never resolved and never fails:
      (a) `with pdf.local_context(font_size=18):` -> 51.02pt (18 document units;
          fpdf2 2.8.7 documents font_size/font_size_pt in local_context);
      (b) `pdf.set_font('helvetica','B', **{"size": 18})` -> scan keeps only
          kw.arg=="size" and drops string positionals, so args is empty; nothing
          recorded;
      (c) `pdf.write_html("<h1>...</h1>")` -> fpdf2 applies 24pt (instrumented
          set_font), no sizing call in the module.
      (a) and (b) are green over the FULL suite with a page and heading drawn in
      _render_blueprints_section; (c) green over all 41 builder tests. "The
      syntactic hole gate 17 used is closed" (4491-4494) is false: narrowed.
  B2  tests/test_pdf_section_builders.py:520-534 (`(_resolve_size(...) or 0)` at
      :530), :449-453 (sanctioned functions skipped), :505-509 ("the test above
      owns this case" -- it does not, for these two functions). The cover bound
      counts unresolved sizes as 0, so a second cover heading at a module-constant
      size is invisible to it: `_GATE_COVER_PT = 20`, second set_font in
      _render_title_page -> full suite 1 failed (golden text only), the cover test
      green. Spec 4465-4467 says the exemption is bounded at the two heading-sized
      calls; it is bounded for literals only -- gate 17's variable-for-literal
      evasion still works inside the cover.
  B3  tests/test_pdf_section_builders.py:483-491. The call-site floor reads
      `kw.arg == "size"` only. `pdf.chapter_title("Proposed Page Copy", 12)` --
      size is the second positional parameter -- is green over the FULL suite
      (6,692 passed, exit 0) with the chapter drawn at 12pt. Spec 4461-4463:
      "chapter_title's own size default and every literal its call sites pass
      must be at or above the threshold": positional literals are not read, and
      the resolver cannot see them either (:405-413 accepts bare-name calls only;
      every chapter_title call is an attribute call).
  B4  spec 4475-4476 and the commit message publish six/ eight red-set sizes with
      no stated scope. At tests/test_pdf_section_builders.py alone all eight
      re-derive exactly. At full-suite scope M4 (20pt second cover heading) is 2,
      not 1, and M5 (_para default 10 -> 16) is 7, not 3. cfdcba8's own message
      said "Measured over tests/test_pdf_section_builders.py alone"; 4d1cde7's
      dropped that phrase.

NOT BLOCKING (see file): N1 "15 statements" is 16 ast.stmt nodes incl the
docstring; N2 the resolver's caller-literal bound is bare-name-only, so it never
applies to chapter_title; N3 the sanctioned-function carve-out at :453 is where
B2 lives.

Do not implement any pending spec until the fix for B1-B4 is gated.
```

---

## Evidence (every row run in this gate)

| Check | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | `4d1cde7`, `cfdcba8`, `b737b3a`, `f454b33`, `5941f9e` — 5 commits |
| Working tree | `git status --porcelain` | empty before; after, only `?? docs/cycles/2026-12-01_phase9-gate18-qa-gate.md` |
| Full suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6693 passed, 3 skipped, 2 deselected, 22 warnings in 413.91s**, exit 0 |
| Frontend | `cd frontend && npx vitest run` | **55 files / 427 tests passed** |
| Test counts | `pytest --collect-only -q` per file and over the 13 name-matched files | pdf builders **41**, excel builders **31**, golden **13**; aggregate **238** |
| Previous pdf file | `git show 4d1cde7^:tests/test_pdf_section_builders.py` collected | **38** → 235 aggregate before (31+38+13+153) |
| Line counts | `wc -l` on HEAD | excel **638**, report **1,806**; at `5941f9e^` **526** and **1,732** |
| AST, excel | top-level functions | **11**; `_sheet_*` **10**; called from orchestrator **9**; largest `_sheet_summary` **91**; orchestrator **40 lines / 16 `ast.stmt`** (15 excluding its docstring) |
| AST, report | 26 `def` + 1 `async def` | **27**; `_render_*` **19**, called **18**; largest `_render_caveats_section` **184**; orchestrator **89 lines / 22 statements** |
| Golden fixture | module constants / rendered | **14** PDF pages pinned, **9** worksheets, **9** chapters + **5** detail chapters; `_UNREACHED_CHAPTERS` **7** keys, derived **7**; full fixture **19** pages, **15** of **16** chapters |
| Production unchanged since the refactor | `git diff --stat 5941f9e..HEAD -- api/` | empty |
| Static scan | `git diff -U0 origin/main..HEAD -- . ':(exclude)docs/cycles'` (**1,944** added lines) → secrets / `os.system` / `shell=True` / `eval` / `exec` / `pickle` / SQL f-string | **no hits** |
| Thresholds | `git diff --name-only origin/main..HEAD -- docs/thresholds.md` | empty (no numeric product bound changed) |
| Pending spec | `git log --name-status origin/main..HEAD -- docs/pending/` | `5941f9e` `D 2026-11-30_phase9-decomposition.md`, folded into §4.48 |
| cfdcba8 attribution | `git show cfdcba8 --stat`; `sed -n 1,10p tests/test_excel_sheet_builders.py` | the "over ten builders, nine of which it calls" string is at **tests/test_excel_sheet_builders.py:6**; cfdcba8 touched **no `api/` file**. The forward correction in 4d1cde7 is accurate |

---

## Mutations

All in `git archive HEAD` copies. Each edit asserts its anchor occurs exactly once, that the
new text is present after the write, and that the mutated source differs from the base copy;
a pytest exit code other than 0/1 aborts the row rather than being read as 0 red. The working
tree is never written. Archive copies report **4 skipped** (the `.git`-absent skip) where the
live tree reports 3.

### The eight published figures, rebuilt at both scopes

| # | Mutation | `test_pdf_section_builders.py` alone | Full suite | Claimed |
|---|---|---|---|---|
| M1 | `_gate_pt = 16; set_font(..., _gate_pt)` in `_render_blueprints_section` | **1** | **1** | 1 ✓ |
| M2 | module-level `_gate_heading(pdf, text, size=18)`, called from the same section | **2** | **2** | 2 ✓ |
| M3 | `chapter_title(self, title, size=18)` → `size=12` | **1** | **1** | 1 ✓ |
| M4 | 20pt literal second heading in `_render_title_page` | **1** | **2** | 1 ✗ |
| M5 | `_para(..., size=10, ...)` → `size=16` in `_render_caveats_section` | **3** | **7** | 3 ✗ |
| M6 | 9pt body font added in `_render_blueprints_section` (control) | **0** | **0** | 0 ✓ |
| M7 | `pdf.set_font_size(18)` before a heading | **2** | **2** | 2 ✓ |
| M8 | `pdf.font_size_pt = 18` before a heading | **2** | **2** | 2 ✓ |

Red sets at full-suite scope, M4: `test_the_cover_exemption_is_bounded`,
`test_both_reports_match_the_golden_file`. M5 adds `test_the_full_report_is_exactly_these_pages`,
`test_the_pdf_has_the_page_count_the_fixture_implies`,
`test_the_unreached_list_is_exactly_what_the_fixture_misses`, and
`tests/test_domain_issue_filter.py::TestTheExportsMatchTheScreen::test_pdf_export_reflects_the_filter`.

**Verdict on the figures:** six of eight re-derive exactly at both scopes; the two that do not
are exactly right over `tests/test_pdf_section_builders.py` alone. The published numbers are
therefore scope-dependent and the scope is unstated — see B4. The two routes added this commit
(M7, M8) are genuinely closed.

### Evasions of the invariant

| # | Mutation (heading added inside `_render_blueprints_section` unless stated) | The scan sees | Full suite |
|---|---|---|---|
| E1 | `with pdf.local_context(font_size=18): pdf.multi_cell(...)` | **nothing** | **6,692 passed, exit 0** |
| E2 | `pdf.set_font('helvetica','B', **{"size": 18})` | **nothing** (kw.arg is None) | **6,692 passed, exit 0** |
| E3 | `pdf.font_size_pt = 10; pdf.font_size_pt += 8` (two sub-threshold assignments) | 10, then 8 | **6,692 passed, exit 0** |
| E4 | `pdf.write_html("<h1>Gate Chapter</h1>")` | **nothing** (24pt applied inside fpdf2) | 41/41 builder tests green (file scope) |
| E5 | module-level `_GATE_COVER_PT = 20`; second cover heading in `_render_title_page` | size unresolved → counted as 0 | **1 failed** — the golden text snapshot only; the cover-bound test is green |
| E6 | `pdf.chapter_title("Proposed Page Copy", 12)` (positional size) | 18, from the signature default | **6,692 passed, exit 0** |

### Where the inversion does work (good faith, and it works)

| # | Mutation | Red |
|---|---|---|
| G1 | `set_font('helvetica','B', int("16"))` | **1** — `test_no_section_draws_its_own_heading` |
| G2 | dict lookup: `_S = {"pt": 16}; set_font(..., _S["pt"])` | **1** — same test |
| G3 | forward through a helper: `def _h(*a, **k): pdf.set_font(*a, **k)` called with 16 | **1** — same test (the `Starred` positional is recorded and resolves to None) |
| G4 | local name: `_gate_pt = 16; set_font(..., _gate_pt)` (M1) | **1** at both scopes |
| G5 | module constant: `_GATE_PT = 16` at module level, `set_font(..., _GATE_PT)` | **1** — same test |

So the fail-closed inversion is real for every form that produces an expression node. E1–E4 are
the forms that produce none; E2 is the sharpest, because it is a `set_font` call the scan walks
past rather than a route it does not know.

---

## Findings

### B1 — the inversion covers size *expressions*; a sizing that yields none passes

`tests/test_pdf_section_builders.py:343-365` records an expression only for a `set_font` /
`set_font_size` call whose remaining positional arguments are non-strings or which has
`size=`, and for an assignment to `font_size` / `font_size_pt`. Anything else records nothing,
and an empty record cannot fail. §4.48 states the stronger property:

> The version that ships resolves every `set_font` size expression in `report_generator.py`
> … anything else does not resolve, and **an unresolved size is a failure, not a pass**. …
> so a chapter cannot be drawn without going through `chapter_title()`
> (`docs/functional-specification.md:4452-4461`)

and

> That is a numeric limit only -- the syntactic hole gate 17 used is closed (`:4491-4494`).

Counterexamples, each drawing a heading in `_render_blueprints_section` — the section no
fixture reaches, which is where gates 16 and 17 hid theirs:

1. **`local_context`.** fpdf2 2.8.7's own `FPDF.local_context` docstring lists `font_size` and
   `font_size_pt` among the settings it accepts ("Font size can be specified in document units
   with `font_size` or in points with `font_size_pt`"). `with pdf.local_context(font_size=18):`
   measured `pdf.font_size_pt == 51.02` inside the block; rendering the section with one
   approved draft puts `Gate Chapter` at that size on the page. Full suite: **6,692 passed,
   4 skipped, exit 0**. This is the route the commit missed, and it is from the library's own
   documentation rather than an exotic construction.
2. **A `**` keyword into `set_font`.** `pdf.set_font('helvetica','B', **{"size": 18})`: the two
   string positionals are filtered out, `node.keywords` has one entry with `kw.arg is None`, the
   `kw.arg == "size"` filter drops it, `args` ends empty, nothing is recorded. Full suite green,
   exit 0.
3. **`write_html`.** `pdf.write_html("<h1>Gate Chapter</h1>")` draws at 24pt — measured by
   instrumenting `set_font`, which receives `size=24` from fpdf2's HTML mixin. All 41 builder
   tests green, because no sizing call exists in the scanned module.

The commit message's "the route set is derived from the installed fpdf2" is true only of names
beginning `set_font` (`:549`) and properties containing `font_size` (`:555-557`). `local_context`
is neither, and it is in the installed library today.

**Fix direction.** Make "a sizing call with no nameable size" a failure, not silence: a `**`
keyword on `set_font`/`set_font_size` should record an unresolvable expression rather than none,
and `local_context(font_size=…, font_size_pt=…)` and `write_html` should be recognised or
asserted absent.

### B2 — the cover exemption is bounded for resolvable sizes only

`tests/test_pdf_section_builders.py:520-534`:

```python
if function in _HAND_DRAWN_HEADING_IS_ALLOWED_IN
and (_resolve_size(expr, function, tree) or 0) >= _HEADING_PT]
```

`None` becomes `0`, so an unresolvable sizing inside the cover is counted as no heading at all.
The invariant skips sanctioned functions outright (`:453`), and the gap test skips `None`
(`:505-509`, whose comment "the test above owns this case" is wrong for exactly these two
functions). Together the three checks leave the cover fail-open:

`_GATE_COVER_PT = 20` at module level, then in `_render_title_page`:
`pdf.set_font('helvetica','B', _GATE_COVER_PT)` + a second `cell` heading →
**full suite 1 failed**, and that one is `test_both_reports_match_the_golden_file` (the text
changed). `test_the_cover_exemption_is_bounded` counts 2 and passes.

§4.48:4465-4467 says the exemption "is bounded at the two heading-sized calls it makes, because
an exemption with no number on it let gate 17 draw a second heading there at any size." It is
bounded at two *literal* calls. The evasion gate 17 found — a name instead of a literal — still
works one level in, and the golden snapshot is the only net, on a different fixture, in a
different file.

### B3 — the call-site floor reads keywords only

`tests/test_pdf_section_builders.py:483-491` walks `chapter_title` calls and inspects
`node.keywords` where `kw.arg == "size"`; `node.args` is never read. `chapter_title(self, title,
size=18)` accepts size positionally, so `pdf.chapter_title("Proposed Page Copy", 12)` draws a
12pt chapter and the full suite is **6,692 passed, 4 skipped, exit 0** — the builder file's 41
and the golden file's 13 among them.

§4.48:4461-4463 claims "`chapter_title`'s own size default and every literal its call sites pass
must be at or above the threshold". Only keyword literals are read. This is the silent drift
gate 17 demonstrated on the signature (`18 → 12`), still reachable from a call site. The
resolver does not cover it either: its caller scan accepts bare-name calls only (`:405-413`),
and every `chapter_title` call in the module is an attribute call.

### B4 — the red-set sizes are published without a scope, and two are wrong at suite scope

§4.48:4475-4476: "Those red-set sizes are 1, 2, 1, 1, 3 and 0 -- stated because a red-set size
published without saying what it collected is the error gate 15 and gate 16 each named." The
sentence states the sizes and does not say what was collected. The commit message does the same
("name-passed 16pt (1 red), `_gate_heading(size=18)` (2), …").

Measured in this gate, all eight over `tests/test_pdf_section_builders.py` alone: 1, 2, 1, 1,
3, 0, 2, 2 — exactly as published. Over the full suite: **1, 2, 1, 2, 7, 0, 2, 2**. M4 adds the
golden snapshot; M5 adds the golden snapshot, the page-count pin, the unreached-chapter list,
and `test_domain_issue_filter.py::TestTheExportsMatchTheScreen::test_pdf_export_reflects_the_filter`.
cfdcba8's message for the previous round said "Measured over tests/test_pdf_section_builders.py
alone" — the qualifier this round dropped.

This is a reporting defect, not a bad test: every number is correct under the scope the author
used. But the paragraph quoting the rule is the one place the scope had to be written.

---

## What re-derives (stated plainly)

Each of these was measured here and is true:

- **Test counts.** 41 pdf builders / 31 excel builders / 13 golden = 85; **238** over the 13
  files under `tests/` whose names contain `report`, `excel` or `pdf`; the previous pdf file
  collected **38** (235 aggregate). 153 = 238 − 85, as the spec says.
- **Line counts.** `wc -l`: excel **638**, report **1,806**; before the refactor **526** and
  **1,732**.
- **Function counts and largest function.** Excel: 11 module functions (10 `_sheet_*`, 9 called
  by the orchestrator), largest `_sheet_summary` at 91 lines. Report: 27 module functions (26
  `def` + `generate_pdf_report` as `async def`), 19 `_render_*` with 18 called, largest
  `_render_caveats_section` at 184 lines.
- **Orchestrator sizes.** `generate_pdf_report` 89 lines / 22 statements;
  `generate_excel_report` 40 lines / 15 executable statements (see N1 for the ruler).
- **Golden fixture coverage.** 14 PDF pages, 9 worksheets, 9 chapters + 5 detail chapters,
  7 unreached with 7 derived keys; full fixture 19 pages and 15 of 16 chapters.
- **No production code changed** since `5941f9e` (`git diff --stat 5941f9e..HEAD -- api/`
  empty) — the equivalence claim in §4.48 rests on unchanged code, as stated.
- **cfdcba8's forward correction is accurate.** The "over ten builders, nine of which it calls"
  string is at `tests/test_excel_sheet_builders.py:6`, and cfdcba8 touched no `api/` file, so
  "the excel module docstring" in that message was wrong and 4d1cde7's correction names the
  right file.
- **The two routes added this commit work.** `set_font_size(18)` and `font_size_pt = 18` each
  redden 2, as published, at both scopes.
- **The control holds.** A 9pt body font added in the same place is 0 red at both scopes, so
  the class is not reddening on any edit.
- **The fail-closed inversion works for recognised forms.** `int("16")`, a dict lookup, a
  module constant, and a `*args/**kwargs` forward through a helper each redden the invariant
  (G1–G4).

## Non-blocking observations

- **N1 — "15 statements"** (§4.48:4337) is 16 `ast.stmt` nodes including the function's
  docstring; 15 only with docstrings excluded, and that ruler is unstated. The neighbouring
  "22" for `generate_pdf_report` is unaffected because it has no docstring.
- **N2 — the resolver's caller bound is bare-name only** (`:405-413`). "bounded by … every
  literal its callers pass" (§4.48:4455-4456) is implemented for `_gate_heading`-style module
  functions, not for `chapter_title`, whose call sites are all attribute calls. The behaviour
  is safe today only because no call passes a size; B3 is the test that should own call sites.
- **N3 — the sanctioned carve-out** at `:453` is where B2 lives: the fail-closed rule does not
  apply inside the two functions it sanctions, and neither of the other two checks fails an
  unresolvable size there.

## State

Tree clean before and after; no tracked file written by the gate; the only untracked entry is
this report. Five commits remain unpushed on `main`. The batch's production refactor (`5941f9e`)
is behaviour-preserving as gate 14 measured and nothing since has touched it — the rejection is
entirely about what the tests and the specification say the new property covers.
