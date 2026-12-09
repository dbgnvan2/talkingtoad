# QA gate 8 — §4.54 measured figures have one home (`dc0d51b` only)

**Verdict: REJECTED (eighth pass).** Gate covers the last commit in
`origin/main..HEAD` — `dc0d51b` — with earlier commits re-read where a claim in
it depends on them. `origin/main..HEAD` is **ten** commits
(`2d1f6ed`, `cbac235`, `8c01042`, `88e632d`, `ec76a43`, `445e3bd`, `483e834`,
`0516bf8`, `9635d4e`, `dc0d51b`).

Suite at HEAD: **7011 passed, 3 skipped, 2 deselected in 259.52 s** — the figure
the commit message states. Guard file **33 passed / 33 collected**; frontend
**437 passed / 56 files**; tree clean. Three findings, all in what `dc0d51b`
wrote: one stale count it made stale, one documented cost that does not
reproduce, and one dash class closed for three characters of it.

## Paste-ready block for Claude Code

```
VERDICT: REJECTED (eighth pass). Gate covers dc0d51b only (last of 10 unpushed).
Suite: 7011 passed, 3 skipped, 2 deselected (259.52 s). Guard 33/33; vitest 437/56.
Verified: en dash, em dash and spaced hyphen compounds all redden (1 failed each on a
.git-keeping copy); the 20-30 s interval stays green; F1's two sentences are true; F3's
two code-hole entries are in the list; every Prompted-by attribution matches my reports.

B1 (prose, dc0d51b) spec:5500 "Six gates were needed, and the reports in docs/cycles/
   are the account of them" — at HEAD there are SEVEN reports for this item, and this
   commit adds the seventh (the gate-7 report) plus the gate-7 row. Seven lines later the
   same paragraph says "gates 3 through 7 each found the check narrower". The number was
   true at 9635d4e (six reports) and this commit made it false. Cost of the fix: one word.

B2 (prose, dc0d51b) _bounded_left's docstring states the false red as "and it reddens
   -- three [M:...]". On a copy, that text is GREEN: "--" is two hyphens, so the
   character before the dash is a hyphen, not a letter. The false red fires only for a
   single dash character ("reddens—seven", "reddens – seven" redden). The same doubled
   hyphen also lets a compound through: "twenty--seven" beside its marker is GREEN.
   The rule and the stated cost disagree in both directions.

B3 (code, dc0d51b) the dash class is three characters. "twenty‑seven" (U+2011 non-breaking
   hyphen) and "twenty‒seven" (U+2012 figure dash) are GREEN, as are U+2010, U+2212,
   U+2015, U+FE58 and U+FF0D. The enumeration "any of the three dashes" is true; the
   docstring's general sentence "A dash between two words joins them" is false of the
   class. One line fixes it: unicodedata.category(ch) == "Pd" (most of these are Pd),
   or narrow the sentence to the three characters if that is the intent.

Do not push origin/main..HEAD until B1-B3 are fixed; all three are text, one is one word,
one is one condition. Re-gate this commit afterwards.
```

---

## Evidence (every row is output seen in this gate)

| # | Command / probe | Result |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD \| wc -l` | **10**; `dc0d51b` last |
| 2 | `git show --stat HEAD` | 3 files, +334/−43: gate-7 report (new), `docs/functional-specification.md`, the guard |
| 3 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **7011 passed, 3 skipped, 2 deselected, 22 warnings in 259.52s** |
| 4 | guard file alone | **33 passed in 2.08s**; `--collect-only` → **33 tests collected** (matches spec:5573) |
| 5 | `cd frontend && npx vitest run` | **56 files, 437 tests passed** |
| 6 | §4.54 heading → line before `## 5. Fix capabilities` | **241** at HEAD; **239** at `9635d4e` (`git show 9635d4e:…` via awk) — commit message correct |
| 7 | mutation table rows, counted by script | **29** data rows: me 8, gate 1 4, gate 2 3, gate 3 4, gate 4 3, gate 5 3, gate 6 3, gate 7 1 |
| 8 | gate reports for this item in `docs/cycles/` | **7** (`…-qa-gate.md`, `-gate2` … `-gate7`) |
| 9 | `git status --porcelain` | empty at HEAD |
| 10 | added-line static scan (secret, `os.system`, `shell=True`, `eval/exec`, `pickle`, SQL f-string, curl) | no hits |
| 11 | `tests/test_spec_test_counts_are_real.py` | **22 passed** |
| 12 | copy mutations (below) | control 33 passed; en/em/spaced-hyphen compounds 1 failed each |
| 13 | `_bounded_left` direct probe table (below) | see §1 |
| 14 | `git diff --stat origin/main..HEAD -- api/ frontend/` | empty |

Copy used for the probes: `/Users/davemini/.hermes/cache/scratch/g8copy`,
made with `git ls-files -z | xargs -0 tar -cf - | tar -xf - -C …` then
`git init -q . && git add -A`. The working tree was never moved; no stash,
checkout, restore, reset, clean or worktree was run.

| Probe on the copy (`LEARNINGS.md`'s `reddens seven <!-- M:… -->`) | Result |
|---|---|
| control, unmutated | **33 passed** |
| `twenty–seven` (en dash) | **1 failed** |
| `twenty—seven` (em dash) | **1 failed** |
| `twenty - seven` (spaced hyphen) | **1 failed** |
| `twenty--seven` (doubled hyphen) | **33 passed — evades** |
| `twenty‑seven` (U+2011 non-breaking hyphen) | **33 passed — evades** |
| `twenty‒seven` (U+2012 figure dash) | **33 passed — evades** |
| `reddens—seven` (single em dash, clause-ending) | **1 failed — the documented false red** |
| `reddens – seven` (single spaced en dash) | **1 failed — the documented false red** |
| `reddens -- seven` (as the docstring writes it) | **33 passed — the stated example does not fire** |

---

## 1. `_bounded_left` as it stands — the questions in order

| Asked | Result |
|---|---|
| non-breaking hyphen / figure dash | **both escape**: `MATCH(green)` for U+2011 and U+2012, also U+2010, U+2212, U+2015, U+FE58, U+FF0D |
| dash preceded by a digit, letter-initial spelling | `MATCH(green)` — the documented range behaviour (`3–seven` is treated as "seven" standing alone) |
| dash preceded by punctuation | `MATCH(green)` — `(—three`, `word–(three`; the rule requires a letter immediately before the dash, so `reddens, – three` is green |
| spelling whose first character is non-alphanumeric | `MATCH(green)`; `spelling[:1].isalpha()` is False, so the dash branch never runs |
| prefix of only whitespace | `MATCH(green)` (`stem` empties, the guard short-circuits) |
| empty prefix | `MATCH(green)` — correct |
| second class of false red beyond the clause-ending dash | **not found.** The rule only fires on `[letter][one of -–—][spaces]` + an alpha-initial spelling; that is one shape. But the shape's boundary is narrower than the docstring says, see below |

What holds, verified by mutation: the three declared dash forms redden on a
compound prefix; the interval stays green (`20–30 s`, `20 - 30 s`); digits before
a spelling still redden (`110 s`); a spelling at the start of a region passes.
The Unicode classes the rule does not cover are the finding, not the shape.

## 2. Is the documented false red honest?

Half of it. A *single* dash preceding a number word does redden:
`reddens—seven` and `reddens – seven` each fail the guard. So the cost is real
and the direction ("fails loudly, a rewording clears it") is stated fairly.

As written, though, the example does not reproduce. The docstring's text is
"and it reddens -- three [M:...]" and `--` is two hyphens: the character before
the second hyphen is a hyphen, `root[-1].isalpha()` is False, and the copy is
green. The docstring chooses "--" for its dashes throughout, so a reader
following the example gets 33 passed, not a red. The trade is also stated as if
one-directional; the same doubled hyphen produces the opposite error, a compound
("twenty--seven") passing as its declared word. Both are one sentence to state
and one condition to fix.

## 3. F1, F2, F3 as written

- **F1 — true now.** Both spec sentences name `<!--` in Markdown and `[` or
  `#: [` in Python (5414-5416, 5562-5564); the test docstring already did
  (444-446). Five live Python markers are reached through `[` alone, so
  "markup" is the load-bearing half of the sentence. No "nothing else" survives.
- **F2 — true as written.** The per-round tally is gone; the Prompted-by column
  is the only place mutations are counted, and the four old numbers
  (3/4/2/3 against the column's 4/3/3/3) were three-of-four wrong, as stated.
- **F3 — true.** Both entries are in the code-hole list: "a duplicate-key guard
  blind to a duplicate inside one file" and "that same boundary closed for the
  ASCII hyphen only, so an en dash walked through it".
- **New claims introduced:** "gates 3 through 7 each found the check narrower
  than this section claimed" (true, and each of those five gates has such a
  finding), and "It happened three times, once per boundary the check gained"
  (imprecise: the first of the three was `8c01042`, the whitespace/case widening,
  not a boundary; the second was `483e834`'s ends-with check; the third is this
  commit's dash widening). The first is non-blocking; the count left false is B1.

## 4. The Prompted-by column after this commit's new row

Every attribution matches the seven reports. Spot-checked against each report's
findings rather than accepted from the column:

- gate 1 — line wrap (B2), deleted declaration and removed copy region (B3),
  retracted duplication figure in word form (B1's "nine figures" prose). ✓
- gate 2 — capitalised stale phrase (B3), unregistered declaration and deleted
  figure (evidence rows 21-23). ✓
- gate 3 — unkeyed `docs/thresholds.md` row and §4.37 copy (B3), zero-figure
  registration (N1), and the check's own file as a copy region (N8). The last
  two are non-blocking observations in that report, which is what "prompted"
  allows. ✓
- gate 4 — the three probes beside an intact marker (B4). ✓
- gate 5 — same-paragraph wrong copy and marker shifted to the far end (B3);
  one key in two declarations (its closing note, "nobody checks key
  uniqueness", in its answer to question 1). ✓
- gate 6 — same-file duplicate key (B4), leading digit and prefixed number word
  (B1). ✓
- gate 7 — the en-dash/em-dash/spaced-hyphen row (F4). ✓

Total 29 rows. The commit message says "Thirty mutations"; the table has 29 —
the same one-off as gate 7's "29 mutations / 28 rows". Commit messages are
exempt as snapshots, but this one is unpushed and amendable.

## 5. The length call

241 against 239 is measured correctly, and the growth is what it was said to
be: one mutation row (the gate-7 dash case) plus prose that had to get longer to
name three dash forms and a documented cost. That is not "still adding" in the
sense that matters — the section is not accumulating narrative for its own sake,
and trimming it is not the fix for anything found here. The two new counts in
the added prose are where the risk went: one is true, one was made false by the
same commit. Correcting "Six" to "Seven" costs a word, not a line.

---

## Non-blocking observations

- **"It happened three times, once per boundary the check gained"** (spec:5525)
  — three incidents is right (8c01042, 483e834, dc0d51b); only the second and
  third were boundary gains. The sentence would be exact as "once per widening
  of what 'beside' means".
- **"Thirty mutations"** in the commit message against 29 table rows — the third
  appearance of this off-by-one (gate 7 flagged 29 against 28). Amendable.
- **`_bounded_left`'s digit rule** buys a false green as well as a false red: a
  copy writing `3–seven` passes as `seven`. The docstring says a digit before a
  dash is a range, which is the intent; it does not say that this also admits a
  range whose right end is the declared word. Low materiality.
- **The spec sentence "only whitespace and the comment or markup syntax …may
  stand"** is a description of intent, not of `_SEPARATORS`, which also admits a
  bare `-`, `:`, `!` and `|`. All are punctuation a wrapper can leave behind; no
  live copy uses one outside a wrapper. Not a finding, but "may stand" is doing
  looser work than "exactly that set" in the test docstring claims.

## What this gate did verify

- The new mutation row is real: en dash, em dash and spaced hyphen compounds
  each redden; the interval form stays green; control green on a `.git`-keeping
  copy.
- F1 and F3 as stated, and all 29 Prompted-by attributions.
- Suite, guard collect count (33), frontend, §4.54 line count (241), static scan,
  clean tree, no `api/` or `frontend/` change.

## State

Working tree clean at `dc0d51b`; ten commits unpushed. No `docs/pending/` file
was added or deleted in the range; no new pending spec waits on this verdict.

**Would I block the push?** Yes. B1 is a false count in the section whose subject
is false counts, created by the commit that adds the seventh report — one word to
fix. B2 is a documented cost the code does not exhibit, in the same docstring
that exists to explain the code — one example and one evasion to state honestly,
or one condition to widen. B3 is the same class for the third round, and one
`unicodedata.category` check closes most of it. None needs a measurement; all
three are in `dc0d51b`, not earlier.
