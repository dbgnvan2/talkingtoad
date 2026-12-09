# QA gate 6 — §4.54 measured figures have one home (`0516bf8` only)

**Verdict: REJECTED (sixth pass).** Range `origin/main..HEAD` is **eight** commits
(`2d1f6ed`, `cbac235`, `8c01042`, `88e632d`, `ec76a43`, `445e3bd`, `483e834`,
`0516bf8`) — the ask says nine. This gate covers `0516bf8` and its claims only;
everything earlier was re-read where a claim in `0516bf8` depends on it.

Suite at HEAD: **7012 passed, 3 skipped, 2 deselected in 256.88 s**. Guard file
**34 passed / 34 collected**, and green on a `.git`-keeping copy. The new
adjacency check closes gate 5's two probes and then fails eight probes of its
own: it matches a **suffix**, not the value. Five of the eight were caught by
the version `0516bf8` replaced.

## Paste-ready block for Claude Code

```
VERDICT: REJECTED (sixth pass). Gate covers 0516bf8 only.
Range origin/main..HEAD = 8 commits (2d1f6ed..0516bf8), not 9.
Suite: 7012 passed, 3 skipped, 2 deselected (256.88 s). Guard: 34/34; control green.
Do not implement the next pending item until B1, B2, B4 are fixed and this gate re-reads.

B1 (code, 0516bf8) test_a_marker_sits_beside_the_value_it_names matches a suffix.
   `before.endswith(spelling)` has no left boundary, so a wrong value that contains the
   declared spelling at its end passes. At HEAD: thresholds row `10 s` -> `110 s` 34 passed;
   §4.37 `10 s` -> `110 s` 34 passed; `3.5 ms` -> `13.5 ms` 34 passed; `33 ms` -> `133 ms`
   34 passed; `seven` -> `twenty-seven` 34 passed; `eight` -> `twenty-eight` 34 passed;
   `eight` -> `freight` 34 passed; `3 of the 11` -> `13 of the 11` 34 passed. Control
   `10 s` -> `12 s` 1 failed. At 483e834 the same probes redden for `110 s` (both sites),
   `13.5 ms`, `freight` and `13 of the 11` — the new check is weaker than the one it replaced.
   Fix: require a left boundary. Alnum is not enough for the word spellings — `\bseven$`
   still matches `twenty-seven`, which is why the parent missed it too; for a spelling
   beginning with a letter, a preceding `-` must also reject.

B2 (prose, 0516bf8) spec 5421-5424 and docstring 37-42: "a rephrasing cannot hide a copy /
   a rewritten value reddens" is false for `seven` -> `twenty-seven`, green at 483e834 and at
   HEAD. True again once B1 has the hyphen case; until then narrow it.

B3 (prose, 0516bf8) docstring 369-370: "Nothing separates a marker from its value in this
   repo but a space, so nothing needs to." All 29 markers in the declared copy regions are
   wrapped — 17 behind `<!--`, 12 behind `[` / `#: [` — which is why `_SEPARATORS` exists
   six lines above it. Say "nothing but whitespace and the markup the marker is written in".

B4 (test, 0516bf8) test_no_key_is_declared_twice covers two declarations, not two blocks in
   one file. A duplicate key inside one YAML file is collapsed by `safe_load`, so the count
   does not move and the test cannot see it: 34 passed, with the later block silently winning.
   Count keys in the raw text, or load with a duplicate-rejecting loader.

B5 (prose, earlier: row 2d1f6ed, sentence ec76a43) §4.54:5498 "The red counts are deliberately
   not published" is contradicted by its own table at 5464 ("13 of this file's tests"), which
   is a red count and moves: breaking §4.53's canonical anchor reddens 13 at 17 figures and
   14 with one figure added. Name the exception, or take the count out of the table.

B6 (prose, 0516bf8) §4.54:5503-5508 "not one was in its code" is not supportable. Four
   blocking findings in the five reports were closed by changing what the code does (gate 1
   B2/B3, gate 2 B3, gate 4 B4); the section itself says the mechanism's central claim was
   "unimplemented for four commits"; and B1 and B4 in this gate are findings in the code of
   the guard 0516bf8 shipped. "each was closed with the mutation that found it" also
   contradicts the paragraph's own note that a mutation can answer a finding a round later
   (gate 3 found its two live copies by grep, not by a mutation).
```

---

## Evidence (every row is output seen in this gate)

| # | Probe | Result |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD`, `git rev-list --count origin/main..HEAD` | 8 commits, `2d1f6ed..0516bf8` |
| 2 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **7012 passed, 3 skipped, 2 deselected, 22 warnings in 256.88 s** |
| 3 | `pytest tests/test_measured_figures_have_one_home.py -q` | **34 passed** |
| 4 | `pytest tests/test_spec_test_counts_are_real.py -k measured_figures` | **1 passed** (the published 34 is pinned live) |
| 5 | `.git`-keeping copy (`git ls-files -z` → tar → `git init -q . && git add -A`), unmodified | **34 passed** (control) |
| 6 | gate 5 A: thresholds row `10 s` → `12 s`, marker intact | **1 failed** |
| 7 | gate 5 D: §4.37 marker moved to the far end of its paragraph | **1 failed** |
| 8 | marker at the very start of a copy region (nothing before it) | **1 failed** |
| 9 | marker deleted from the thresholds row | **1 failed** — `test_a_copy_outside_the_canonical_section_carries_its_key` |
| 10 | **B1** thresholds `10 s` → `110 s` | **34 passed** |
| 11 | **B1** §4.37 `10 s` → `110 s` | **34 passed** |
| 12 | **B1** `3.5 ms` → `13.5 ms` beside `M:image-head/fastest-pass-ms` | **34 passed** |
| 13 | **B1** `33 ms` → `133 ms` beside `M:image-head/slowest-pass-ms` | **34 passed** |
| 14 | **B1** `seven` → `twenty-seven` beside `M:image-head/reddened-at-120ms` | **34 passed** |
| 15 | **B1** `eight` → `twenty-eight` beside `M:image-head/dependent-tests` | **34 passed** |
| 16 | **B1** `eight` → `freight` (no boundary at all) | **34 passed** |
| 17 | **B1** `3 of the 11` → `13 of the 11` in the PLAN-V4.0 row | **34 passed** |
| 18 | wrong value after another figure's value plus stripped syntax (`33 ms - 3.5 ms` before the `slowest` marker) | **1 failed** (correct) |
| 19 | same probes 10, 11, 12, 16, 17 at `483e834` (the version replaced) | **1 failed** each — `110 s` ×2, `13.5 ms`, `freight`, `13 of the 11` |
| 20 | same probes 13, 14, 15 at `483e834` | **33 passed** — a second correct `33 ms` sat in the window (gate 5's B3), `\b` matches inside `twenty-seven`/`twenty-eight` |
| 21 | **B4** duplicate key inside one declaration (full block, different value) | **34 passed**; `yaml` reports 6 keys, the later block's value; `_REGISTERED` expects 6 |
| 22 | cross-file duplicate key in the 4.54 declaration | **4 failed**, incl. `test_no_key_is_declared_twice` |
| 23 | **B5** break §4.53 canonical `start` anchor, 17 figures | **13 failed** — the declared `one-home/anchor-break-red` |
| 24 | **B5** same, after adding one figure to the 4.53 declaration and registering it | **14 failed** — the published 13 moves with a declaration edit |
| 25 | **B5** count of `13 of this file's tests` in the spec | one site, the table row at 5464 |
| 26 | §4.54 line count, heading to the line before `## 5.` | `483e834` **242**, `0516bf8` **241** |
| 27 | mutation table | 25 rows; **17** prompted by a gate, **8** by the author — "mostly gates" holds |
| 28 | markers in declared copy regions, deduplicated by path + offset | **29**: 17 behind `<!--`, 12 behind `[` |
| 29 | added-line static scan (secret, `os.system`, `shell=True`, `eval/exec`, `pickle`, SQL f-string) | one hit, the gate-5 report's own sentence describing the scan — benign |
| 30 | changed file set | `CLAUDE.md`, `LEARNINGS.md`, the gate-5 report, spec, one test; **no** `api/` or `frontend/` change |
| 31 | `git status --porcelain` before and after every probe | empty |

All mutations ran on two copies under `~/.hermes/cache/scratch/` — `g6tree`
(`git ls-files` → tar, keeps `.git`) and `parent483` (`git archive 483e834` +
`git init`) — never on the working tree. No `git stash/checkout/restore/reset/
clean/worktree` was run.

---

## Blocking findings

### B1 — the new adjacency check matches a suffix, so a wrong value beside an intact marker is green

`tests/test_measured_figures_have_one_home.py:383`:

```python
before = text[:m.start()].rstrip(_SEPARATORS).casefold()
if not before.endswith(spelling):
```

There is no left boundary. `before` is the whole text before the marker; `endswith`
asks only whether it *finishes* with the spelling, so any value that contains the
spelling at its end passes. Rows 10-17: `110 s`, `13.5 ms`, `133 ms`,
`twenty-seven`, `twenty-eight`, `freight`, `13 of the 11` all pass beside their
markers, 34/34 green. Row 9 and 6 show the check still catches a value that does
not end that way.

This is a **regression**, not merely an unclosed hole. Rows 19-20 run the same
probes at `483e834`, the version `0516bf8` replaced: five of the eight redden
there. The old check asked `_occurrences` for the spelling, and `_occurrences`
puts `\b` at both ends (`:175-178`); `endswith` has no equivalent. A drift from
`10 s` to `110 s`, or `3.5 ms` to `13.5 ms`, was caught until this commit.

So the two sentences that justify the fix are false as shipped:

- docstring 359-363: "A changed value, a rephrased value and a deleted value all
  remove that spelling from that position and redden here." They do not, when
  the changed value keeps the spelling at its end.
- §4.54:5553-5562: the second direction is "a marker standing without its
  declared value". `13.5 ms <!-- M:image-head/fastest-pass-ms -->` is a marker
  standing without its declared value and it stays green.

**Fix.** A left boundary, applied to the text before `rstrip` (a stripped
separator must not become the boundary):

- the character immediately before the spelling, if any, must not be alphanumeric;
- for a spelling that begins with a letter, a preceding `-` must reject too —
  `twenty-seven` is the case a plain `\b` lets through, which is why the parent
  missed rows 14 and 15 as well. The word spellings (`seven`, `eight`) are the
  declared red counts, and a spelled count is the one figure a reader rewrites
  as a word.
- Pin rows 10-17 as tests, not just rows 6 and 7. The probe that found gate 5's
  defect is now in the suite's blind spot.

### B2 — "a rephrasing cannot hide a copy" is still false, at both sites the commit rewrote

§4.54:5421-5424 and the docstring at 37-42 now both say the marker test requires
the declared spelling to be what the marker follows, and conclude that "a
rephrasing cannot hide a copy — it reddens there". Row 14 shows a rephrasing
(`seven` → `twenty-seven`) that hides the change at both `483e834` and HEAD.

The replacement sentence is narrower than the one it replaced, and it names the
right guard — that half is true, and the same sentence correctly names the
presence check for marker removal (row 9). What is not yet true is the guarantee.
B1's fix, with the hyphen rule, makes it true for every spelling the repo
declares; until then the sentence has to say "a rewritten value that no longer
ends with the declared spelling".

### B3 — "Nothing separates a marker from its value in this repo but a space"

Docstring 369-370, in the paragraph added by this commit:

> Nothing separates a marker from its value in this repo but a space, so nothing
> needs to.

Row 28: all 29 markers in declared copy regions are wrapped — 17 behind `<!--`,
12 behind `[` / `#: [`. The `_SEPARATORS` comment six lines above (`:85-91`)
exists because those are what sits between value and marker, so the sentence
contradicts its own justification. It is a wording fix:

> Nothing but whitespace and the markup a marker is written in separates it from
> its value, so nothing needs to.

### B4 — `test_no_key_is_declared_twice` does not cover the same file twice

The test at `:325-342` iterates `_figures()`, which is the **parsed** mapping.
A key written twice inside one declaration is collapsed by `yaml.safe_load`
before the test sees it, so the second block wins silently and the figure count
does not move — which is also the only thing `_REGISTERED` would notice. Row 21:
a duplicated `one-home/anchor-break-red` block with a different value and
spelling gives **34 passed**, six keys, the later block's value. Row 22 shows the
cross-file case the test does catch.

The docstring scopes itself to "a key declared in two files", so the code matches
the docstring; the name claims more. The same-file duplicate is the plausible
authoring error (copy-paste when adding a figure), and its effect is a figure
block that exists in the file and is read by nothing.

**Fix.** Count `M:`-independent keys in the raw text — e.g. parse the
`figures:` block's top-level keys line by line, or load with a
`yaml.SafeLoader` subclass that raises on a duplicate mapping key — and keep the
cross-file assertion.

### B5 — earlier in the range: "The red counts are deliberately not published" while one is published and moves

§4.54:5496-5500 says, of the mutation table's middle column:

> The middle column names the guard written for each mutation, not the whole red
> set … The red counts are deliberately not published for the reason given above
> — they move with every declaration edit.

Its own row at 5464:

> | a region anchor broken | **13 of this file's tests**, the anchor assertion first | me |

That is a red count in the column that is said to hold guards. It is also
declared (`one-home/anchor-break-red`), and rows 23-24 show it moves exactly as
the sentence predicts: 13 at 17 figures, 14 with one figure added. Nothing
re-measures it, and a stale 13 still satisfies
`test_a_declared_figure_appears_in_its_canonical_section`, because the section
would still contain the string.

This is gate 5's B1 shape at a second site, and gate 5's report contributed to it
by writing "The only surviving number is the seven" (`gate5-qa-gate.md:233`)
after reading this table. Provenance: the row entered in `2d1f6ed`, the sentence
in `ec76a43` — both earlier in the range, neither touched by `0516bf8`.

**Fix.** One clause: "The red counts *for the individual mutations* are
deliberately not published; the anchor count is declared as
`one-home/anchor-break-red`." Or take the count out of the table cell and let
the named guard carry the row.

### B6 — "not one was in its code" does not describe what the five reports found

§4.54:5502-5508:

> Every finding was in the mechanism or in a sentence about it, and not one was in
> its code. The mechanism's holes were real — a literal scan a line wrap evaded, a
> registry of floors that let a deletion pass, a case-sensitive scan, a marker
> check that never read a value, then a window that read the wrong one — and each
> was closed with the mutation that found it …

The five holes listed are all in what the code did, and each was closed by
changing it: `_squash` on both sides of the scan, exact `_REGISTERED` sizes,
case folding, reading the value, adjacency. The reports do not draw a line on
which those are "the mechanism" and not "its code". Concretely, four blocking
findings were findings about code: gate 1's B2 (the scan was a literal match over
raw text), gate 1's B3 (`_REGISTERED` pinned floors, so a deletion passed),
gate 2's B3 (the comparison was case-sensitive), gate 4's B4 (the check read only
whether a marker was present). §4.54's own account elsewhere agrees: "the
mechanism's central claim, unimplemented for four commits". And this gate adds
two more code findings (B1, B4).

The clause reads as absolution of an implementation that was rewritten every
round, which is the flattering direction. What the reports support is narrower:

> Every finding was a reach claim or a prose claim: the code did what it was
> built to do, and the sentence describing it promised more. Closing them changed
> the code four times.

The second half — "each was closed with the mutation that found it" — also
overstates the record. It contradicts the paragraph's own explanation of the
"Prompted by" column ("a finding and the mutation answering it sometimes landed
a round apart"), and gate 3's two live unkeyed copies were found by a `grep` over
tracked files, not by a mutation; the mutation that appears in rows 14-15 was
written afterwards. "Each was closed by a guard, and the table names the round
that prompted it" is true.

---

## What holds (so the next pass does not re-litigate it)

- Suite green at HEAD: **7012 passed, 3 skipped, 2 deselected in 256.88 s** — the
  commit message's figure, re-run.
- Guard file **34 passed**, control green on a `.git`-keeping copy; the published
  34 is pinned live by `test_spec_test_counts_are_real.py` and passes. §4.54 is
  **241** lines against **242** at `483e834`, measured with one convention on
  both revisions.
- **Gate 5's probes are closed.** A (wrong value beside the marker) and D (marker
  moved to the end of its paragraph) both redden (rows 6-7), and a marker at the
  start of a region reddens (row 8). The occurrence-consumption machinery is gone
  and its replacement is shorter, as the commit says.
- **B2's second half is true.** Removing a marker is caught by
  `test_a_copy_outside_the_canonical_section_carries_its_key` (row 9), and both
  files now say so in the same sentence that names the marker test.
- **B1 of gate 5 is closed.** The `.git`-less paragraph states no count, and the
  paragraph explaining the correction ("this section stated how many of its tests
  fail … two `superseded:` entries of my own had raised the real number") carries
  no number either. Both were read in full.
- **The table's new rows reproduce.** Rows 23-25: gate 5's two probes redden the
  marker test, and the cross-file duplicate reddens four tests including the new
  one. The column rename to "Prompted by" is honest about gate 5's own
  finding-and-mutation landing apart.
- **"Mostly gates" is true**: 17 of 25 rows gate-prompted, 8 by the author.
- **LEARNINGS.md's tally is gone** (gate 5 N3), replaced by "the table records
  which round prompted each one, and no tally of them is published here or
  there".
- The `12 s` that gate 5's N6 found beside a live marker in §4.54 is gone.
- No `api/` or `frontend/` change, so vitest and eslint are out of scope; the
  added-line static scan is clean; the working tree is clean before and after.

---

## Answers to the six questions, in order

**1. `_SEPARATORS`.** The class is not what lets a wrong value through — it
contains no digit and no letter, so it cannot hide a different figure. The
missing left boundary does. Eight probes pass a wrong value beside an intact
marker; five of them were caught by the version replaced. Of the ask's two
examples, `10 s` inside `110 s` holds and is the live one; `seven` inside
`eleven` does not — `eleven` does not contain `seven` — but `twenty-seven`,
`seventy-seven` and `one hundred and seven` do, and `freight` shows the same for
`eight`. The class does matter in one way: it strips `-`, so `twenty-seven`
survives even a `\b`-style fix, and anyone fixing B1 with `\b` alone will ship
the word case back. It is too generous only in that `|` and `)` let a marker in
a neighbouring table cell or bracket satisfy the check — that is the same loose
bind as a space, not a new hole.

**2. The three replaced sentences.** B1's is now true: no red count remains in
either paragraph. B2's is true about which guard catches a rephrasing and which
catches a removal, and still false about the rephrasing itself (B2). The
condensed paragraph is true on "mostly gates" and false on "not one was in its
code" (B6), and it carries a new sentence that is false on its face: "Nothing
separates a marker from its value in this repo but a space" (B3). The residual
"Each gate re-measured the duplication counts and the code constants" is looser
than gates 4 and 5's evidence tables, but gate 5's N5 asked only for
"independently" to go, so this is not counted against this pass.

**3. `test_no_key_is_declared_twice`.** Across declarations it holds: a key
injected into the other declaration reddens it (row 22), and `_figures()` yields
`(declaration file, key, body)` for every figure of every `*.yml` in
`docs/measurements/`, which is what the docstring describes. Inside one
declaration it does not: `safe_load` collapses a duplicate before the test sees
it (row 21), so the name promises a uniqueness that is unchecked for the case
most likely to occur.

**4. The condensed paragraph.** It describes four of the five rounds accurately,
and it describes the *pattern* the reports show — the mechanism's reach was
always wider in prose than in code — but it flatters on one clause and
overstates on another. "Not one was in its code" is not what the reports say
(four findings were about what the code did, and each fix changed it), and "each
was closed with the mutation that found it" contradicts the column rename in the
same paragraph. "Mostly gates" is exact.

**5. The figures.** Line count: 242 → 241, confirmed on both revisions with the
same convention. Test count: 34, confirmed by collection and pinned live by
`test_spec_test_counts_are_real.py`, which passes. The ask's "nine commits" is
eight. The commit message's "twenty-five mutations" matches the table's 25 rows,
and I re-ran three of them.

**6. Provenance of the rejection.** B1, B2, B3, B4 and B6 are in `0516bf8`. B5 is
earlier in the range (`2d1f6ed` row, `ec76a43` sentence) and I would block on it
now: it is gate 5's B1 shape at a second site, and the count it publishes moves.
Nothing else in the range is something I would newly block on.

---

## Non-blocking observations

- **N1.** "Each gate re-measured the duplication counts and the code constants"
  (:5510) is not shown in gates 4 and 5: their evidence tables contain no
  re-measurement row and no constants row, only green guard runs. Gate 5's N5
  said the substance held and asked for the adverb; the adverb is gone. Recorded
  so a seventh pass does not re-open it as new.
- **N2.** `_occurrences`' docstring at `:171` still cites
  `test_a_declared_spelling_is_specific_enough...`; the test is
  `test_a_declared_spelling_is_long_enough_to_be_worth_scanning_for`. Gate 4's
  N3 and gate 5's N2, third round, unchanged.
- **N3.** "four times over" (:5515) is still an undeclared count — gate 4's N2
  and gate 5's N1 said "fix or drop". It is defensible (three duplication figures
  plus the red count, matching `LEARNINGS.md`'s independent "three of its own
  four"), but no declaration enumerates the four.
- **N4.** A marker inside a *canonical* region is checked for naming a declared
  figure, not for the value it follows. Gate 5's N6 instance is gone; nothing
  prevents a new one.
- **N5.** Gate 5's N7 (a `docs/thresholds.md` write in a fix commit, against the
  protected-file rule's wording) is unchanged and untouched by this commit.
- **N6.** The two declarations both name `tests/test_measured_figures_have_one_home.py`
  as a copy region. That is harmless — no figure is quoted there — but it means a
  figure quoted there would be checked twice, once per declaration's spellings.

---

## State

- Verdict written: `docs/cycles/2026-12-09_measured-figures-one-home-gate6-qa-gate.md`
- Working tree clean before and after (`git status --porcelain` empty, row 31).
- Probes ran on `~/.hermes/cache/scratch/g6tree` (HEAD, `.git` kept) and
  `~/.hermes/cache/scratch/parent483` (`483e834`). No read-write git command
  touched the repo.
- Nothing was pushed. Everything already committed in the range is untouched.
