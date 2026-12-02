# QA Gate 28 — robots-rule cap / report discovery lines (2026-12-02)

**Verdict: REJECTED.** Code approved and unchanged. Gate 27's B2 is closed — all
four of its escape probes now redden, and 20 of the 21 republished mutant figures
are exactly the mutation each line names. The twenty-first is not: the row
published at 16 measures 6. And the limits paragraph rewritten this round is still
a closed enumeration with a fifth entry missing.

Range: `origin/main..HEAD`, 16 commits, `ee758ef..9b23199`. Tree clean, 16 unpushed.

No working tree was mutated: every mutant was run in `git archive` copies
(`g28copy` at HEAD, `g28old` at `e1732de`) under
`/Users/davemini/.hermes/cache/scratch/`.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — do not take up the next item.

Range: origin/main..HEAD, 16 commits, ee758ef..9b23199 (HEAD 9b23199).
Code: APPROVED. report_generator.py and crawl.py are unchanged since 93c62f2 /
ee758ef and correct. Gate 27's B2 is closed: the chapter is pinned as one text
from its title to the end of the document, and all four of gate 27's probes now
redden (18 / 18 / 6 / 36 of 115). Gate 27's B1 is closed: the "XML sitemap:
present, any unmeasured sitemap wrapper" row measures 18, and the narrower
`summary.get("sitemap") is not None` variant measures 12, exactly as the prose
now says. Suite 6834 passed / 3 skipped / 2 deselected, exit 0; frontend
427/427; 115 tests collected in tests/test_report_discovery_lines_are_true.py.

B1 — one figure is still not the mutation its line names. In the file docstring,
  §4.50's table and LEARNINGS, row: "a claim after the omissions block
  contradicting the block above it | 16 of 115". Measured at HEAD in a `git
  archive HEAD` copy, with the body that name has had since gate 26
  (docs/cycles/2026-12-02_robots-cap-gate26-qa-gate.md:168-178):

      if (summary.get("robots_txt") or {}).get("found") is False:
          _para("- robots.txt (checked): found")      # after the omissions block

  it reddens 6 of 115, not 16 — the six r-notfound cells, all sitemap shapes.
  16 is the cell count of the two rows above it (the 16 exactly-one-measured
  cells), i.e. a cell count published in the red column. Twenty of the 21 rows
  reproduce exactly; this is the only one that does not.
  Fix: republish 6 for this row, or name the body that reddens 16 and say which
  mutation it is (the exactly-one-measured one is already row 11).

B2 — the limits list rewritten this round is still not closed. §4.50 says "The
  limits that are left are stated as limits in the class docstrings" and lists
  four; the class docstring says "What is still outside every oracle in this
  file: a discovery claim printed BEFORE the caveats chapter, in wording `_LINE`'s
  two labels and two claim words do not match." A fifth exists, measured at
  0 of 115 each: a false discovery claim emitted on any of the five caveats
  branches the grid never renders — `performance` ("Data sources"), a measured
  `web_vitals`, a present `wp_audit`, `offsite`, and `limits`. Demonstrated end
  to end: on a job with performance data the pinned region already differs from
  `_OUTSIDE` by an entire "Data sources" block (measured on the unmutated code),
  and with `_para("- XML sitemap: present")` added under `if performance:` a
  performance job's PDF prints "- XML sitemap: present" for an unmeasured
  sitemap while 115/115 pass.
  Fix: either state that limit in §4.50 and the class docstring, or add a
  rich-job cell (performance + web_vitals + wp_audit + offsite + limits) with
  its own pinned string — the single `_OUTSIDE` string cannot cover both.

Non-blocking:
  N1  the commit message's "Four figures moved with the wider window (28, 28,
      18, 16 from 24, 24, 12, 6)" is not supported: measured at e1732de with
      e1732de's own 115-test file, those four bodies gave 28, 28, 18, 6. Two
      render INSIDE the covered block / the omissions block, which the new
      window cannot see at all. Do not carry that sentence into the spec.
  N2  a claim appended to the page footer is caught (20 of 36 cells); in the
      other 16 fpdf clips the added text so nothing renders. Not a hole.
  N3  a duplicate of a TRUE claim printed before the chapter title is 0 of 115
      (whole-document oracle is a set; chapter window starts at the title).
      Same class as B2; harmless today because nothing emits before the chapter.
```

---

## 1. Range, tree, scope

| Item | Value |
|---|---|
| Commits | 16 (`ee758ef..9b23199`) |
| Files changed | 16: `report_generator.py` (+20/−6), `crawl.py` (+9/−1), 2 test files, spec (+319/−12), LEARNINGS, TODO, PLAN-V4.0, CLAUDE.md, 7 gate files |
| Working tree | clean (`git status --short` empty) before and after this gate |
| Frontend files in range | 0 |

## 2. Evidence — commands run in this gate

| Check | Command | Result |
|---|---|---|
| Full suite | `./venv/bin/python -m pytest tests/ -q -p no:cacheprovider` | **6834 passed, 3 skipped, 2 deselected**, 349.18s, exit 0 |
| Target file | `pytest tests/test_report_discovery_lines_are_true.py --collect-only` | **115 tests collected** |
| §4.49 file | `pytest tests/test_rescan_shows_every_robots_directive.py --collect-only` | **8 tests collected** |
| Frontend | `cd frontend && npx vitest run` | **427 passed / 55 files** |
| Lint | changed-file list | no `.js/.jsx` in range; eslint not applicable |
| Static scan | added lines, `*.py` of the range | no `os.system`, `shell=True`, `eval`, `exec`, `pickle`, no secret literal |
| No test added/removed | `git show 9b23199 -- tests/...` | 0 added, 0 removed `def test_` |
| Tree untouched | `git status --short` after all mutation runs | empty |

## 3. Gate 27's four escape probes (B2 of gate 27) — all now red

The probes are gate 27's own bodies (`docs/cycles/2026-12-02_robots-cap-gate27-qa-gate.md:168-182`),
rebuilt in the `git archive HEAD` copy and run against the 115-test file.

| Probe | Placement | Red at HEAD | Published |
|---|---|---|---|
| P2b | after `chapter_title("Scope, Method and Caveats")`, before the covered heading; `- XML sitemap: present` when the sitemap wrapper is unmeasured | **18** | 18 ✓ |
| P1 | after the "What the scores mean" list; same line, same condition | **18** | 18 ✓ |
| P3 | after the scores list; `- robots.txt: found` when robots is measured found (duplicate of a true claim) | **6** | 6 ✓ |
| P4 | after the scores list; `- llms.txt: present` (third label) | **36** | 36 ✓ |

Gate 27 measured all four at 0/115. The mechanism change closes them.

## 4. Gate 27's B1 — republished figure and its narrower sibling

| Body | Published | Measured |
|---|---|---|
| `"sitemap" in summary and (summary.get("sitemap") or {}).get("found") is None` → `- XML sitemap: present` after the omissions block | 18 | **18** ✓ (3 sitemap shapes × 6 robots shapes) |
| `summary.get("sitemap") is not None and (...).get("found") is None` (narrower; green on literal `None`) | 12 | **12** ✓ |

The row now names the wider body, and the 12 is correctly attributed to the
narrower one. B1 of gate 27 is closed.

## 5. The 21 published mutants, re-measured one by one

Every row of §4.50's table (and the identical rosters in the file docstring and
LEARNINGS) rebuilt as its own body in the copy, run at the 115-test scope.

| # | Mutation (abbreviated) | Published | Measured |
|---|---|---|---|
| 1 | pre-fix code restored verbatim | 58 | **58** ✓ |
| 2 | field read, wrapper guarded | 42 | **42** ✓ |
| 3 | loop collapsed, both labels report the robots fact | 37 | **37** ✓ |
| 4 | third line `llms.txt: found`, unconditional | 36 | **36** ✓ |
| 5 | every discovery line emitted twice | 20 | **20** ✓ |
| 6 | third label carrying punctuation | 36 | **36** ✓ |
| 7 | third line `llms.txt: present` | 36 | **36** ✓ |
| 8 | third line only when robots.txt unmeasured | 24 | **24** ✓ |
| 9 | either fact measured emits both lines | 32 | **32** ✓ |
| 10 | extra claim INSIDE the covered block, exactly-one cells | 28 | **28** ✓ |
| 11 | same claim AFTER the omissions block, same 16 cells | 28 | **28** ✓ |
| 12 | "XML sitemap: present", any unmeasured sitemap wrapper | 18 | **18** ✓ |
| 13 | claim after the omissions block contradicting the block above it | 16 | **6** ✗ |
| 14 | `None` wrapper, present or absent, read as "not found" | 41 | **41** ✓ |
| 15 | guard dropped altogether | 67 | **67** ✓ |
| 16 | only a present literal-`None` wrapper read as "not found" | 22 | **22** ✓ |
| 17 | `summary.get(key, {})` → AttributeError into a 500 | 33 | **33** ✓ |
| 18 | false claim between the chapter title and the covered heading | 18 | **18** ✓ |
| 19 | same, below the scores list | 18 | **18** ✓ |
| 20 | duplicate of a TRUE claim below that list | 6 | **6** ✓ |
| 21 | third label below that list | 36 | **36** ✓ |

**20 of 21 reproduce exactly. Row 13 does not.**

Row 13's red set is measurable and specific — the six `r-notfound+s-*` cells:

```
FAILED ...test_the_rest_of_the_chapter_is_unchanged[r-notfound+s-found]
FAILED ...test_the_rest_of_the_chapter_is_unchanged[r-notfound+s-notfound]
FAILED ...test_the_rest_of_the_chapter_is_unchanged[r-notfound+s-null]
FAILED ...test_the_rest_of_the_chapter_is_unchanged[r-notfound+s-nowrapper]
FAILED ...test_the_rest_of_the_chapter_is_unchanged[r-notfound+s-nokey]
FAILED ...test_the_rest_of_the_chapter_is_unchanged[r-notfound+s-emptydict]
```

### Where 16 comes from

16 is not a red count for any mutant; it is the number of exactly-one-measured
cells, which is the subject of rows 10 and 11 ("the 16 cells where exactly one of
the two facts is measured"). A body built to that condition — a claim printed
when exactly one fact is measured — does redden 16, but that is row 11's
mutation, not row 13's. Row 13's name ("after the omissions block, contradicting
the block above it") is the round-6 `robots.txt (checked): found` mutant, whose
own render gate 26 published:

```
... robots.txt: not found ... (block) ... - robots.txt (checked): found ... (after the omissions list)
```

### The "moved with the wider window" explanation does not hold

Measured at `e1732de` with its own 115-test file:

| Body | At e1732de | At HEAD | Commit says it moved from |
|---|---|---|---|
| row 10 (inside the covered block) | **28** | 28 | 24 |
| row 11 (after the omissions block) | **28** | 28 | 24 |
| row 12 (XML sitemap: present) | **18** | 18 | 12 |
| row 13 (contradicting claim) | **6** | 6 | 6 |

Rows 10 and 11 render inside the covered block and inside the omissions block.
The new chapter oracle replaces the covered block's contents with a marker, so it
cannot see row 10 at all, and the omissions block was pinned in the previous
oracle, so neither figure could move. Three of the four "old" figures were already
wrong; the fourth did not move and its new figure is the wrong one.

## 6. §4.49 — the cap figures

Spot-checked five of the six rows in §4.49's table, in the HEAD copy:

| Mutation | Published | Measured |
|---|---|---|
| cap restored on the rescan path | 5 of 8 | **5** ✓ |
| both implementations capped | 4 of 8 | **4** ✓ |
| `_preflight` capped alone | 2 of 8 | **2** ✓ |
| rescan filter keeping every line | 6 of 8 | **6** ✓ |
| both filters keeping every line | 5 of 8 | **5** ✓ |

(The sixth, "cap moved downstream into `get_summary`", was not re-run.)

## 7. New escape probes against the one-text pin

All built in the HEAD copy, all run at 115 tests.

| Probe | Placement | Red |
|---|---|---|
| E1 | `- XML sitemap: present` under `if performance:` (Data sources) | **0** |
| E2 | `- robots.txt: found` under the measured-`web_vitals` branch | **0** |
| E3 | `- llms.txt: present` under `if offsite:` | **0** |
| E4 | `- llms.txt: present` under `if limits:` | **0** |
| E5 | unmatched claim printed before the chapter title (stated limit) | 0 (as stated) |
| E6 | duplicate of a TRUE claim before the chapter title | **0** (not stated) |
| E7 | matched (`found`/`not found`) claim before the chapter title | 27 (caught by `_LINE`) |
| E8 | non-bullet claim inside the covered block | 36 (block oracle) |
| E9 | claim appended to every page footer | 20 |

E1-E4 are B2. On unmutated code, a performance job's chapter region already
differs from `_OUTSIDE`; the pin is one rendering, and the grid never renders
those five branches:

```
region == _OUTSIDE : False
contains 'Data sources': True
DATA SOURCES SLICE: ... any page excluded by robots.txt. Data sources - Traffic
figures: Search Console + GA4, covering 2026-11-01..2026-11-30. ...
```

With E1 applied the same performance job prints the false claim, and the suite is
115 passed:

```
DATA SOURCES SLICE: ... any page excluded by robots.txt. - XML sitemap: present
Data sources - Traffic figures: ...
TESTS: 115 passed in 7.70s
```

E6 is the same class but harmless today: `_LINE` is a set and the chapter window
starts at the title, so a repeat of a true claim before the chapter is outside
every oracle — a second limit the sentence does not name. The sentence's
justification, "nothing emits discovery facts earlier in the document", is true
of the current code (`grep -n "robots\|Sitemap" report_generator.py` finds only
the caveat lines).

E9 is not a hole: in the 20 red cells the appended claim is rendered and caught;
in the other 16 fpdf clips the added footer text, and the raw extracted text
contains no occurrence, so nothing reaches a reader.

## 8. Workflow compliance

| Rule | State |
|---|---|
| Micro-spec then fold | §4.49 and §4.50 are in `docs/functional-specification.md` |
| Pending file deleted | `docs/pending/2026-12-01_report-discovery-truthiness.md` deleted in 93c62f2; nothing left in `docs/pending/` for either section |
| `thresholds.md` | unchanged; no numeric bound added, and `grep -i robots` finds no entry (the deleted 10 was never recorded — §4.49 says so itself) |
| Issue codes / `issueHelp.js` | no new code, no change; parity unaffected |
| LEARNINGS / TODO / PLAN-V4.0 | P33 added; two entries; adjacent count 38→43 with entries; both V4 rows added |
| Tests for new behaviour | 115-test oracle + 8-test cap file, both in the suite |
| Unpushed | 16 commits, all this batch (same state gate 27 recorded) |

## 9. Non-blocking observations

1. **N1 — the "four figures moved" sentence is unsupported** (§5 above). The
   numbers the spec publishes at HEAD are right for rows 10-12; the explanation
   is not, and the commit message should not be the provenance quoted later.
2. **N2 — E9 / footer clipping.** Recorded so a later round does not re-derive
   it: appending text to the page footer is caught only where fpdf renders it.
3. **N3 — the class docstring's "inside a block or between two of them"** reads,
   on a careless pass, as including the covered block, which the marker removes.
   The preceding clause names the marker, so the sentence is defensible; the
   covered block is covered by the block oracle either way.
4. **N4 — "Seven rounds … seven descriptions"** is qualified in place ("a round
   here is one rejected description, not one gate"). I traced the seven items to
   gates 23-27 with one gate raising two; no contradiction found.
5. **N5 — E6.** A duplicate of a true claim before the chapter is 0/115. It
   cannot arise from the current code; if B2 is fixed by stating limits, state
   this one with it.

## 10. State

- Code: **approved**, no change requested.
- Tests: **approved** — mechanism sound, 20/21 figures exact, all four gate-27
  probes red.
- Claims: **rejected** on two counts (B1 figure, B2 limit).
- Next action: republish row 13 at 6 (or name the 16-red body), and close the
  limits list; then re-gate. No pending spec to be implemented from this batch
  until it is approved.
