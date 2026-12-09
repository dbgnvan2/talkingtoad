# QA gate 9 — §4.54 measured figures have one home (`241b472` only)

**Verdict: REJECTED (ninth pass).** Gate covers the last commit in
`origin/main..HEAD` — `241b472` — with earlier commits read where a claim in it
depends on them. The range is **eleven** commits (`2d1f6ed`, `cbac235`,
`8c01042`, `88e632d`, `ec76a43`, `445e3bd`, `483e834`, `0516bf8`, `9635d4e`,
`dc0d51b`, `241b472`).

Suite at HEAD: **7011 passed, 3 skipped, 2 deselected in 259.87 s** — the figure
the commit message states. Guard file **33 collected / 33 passed**; copy control
green; frontend **437 passed / 56 files**; tree clean; no `api/` or `frontend/`
change. Gate 8's three findings are closed as claimed: every dash form it named
reddens, the doubled hyphen reddens, the spaced compound passes, the closed
clause dash reddens, and the strict rule reddens exactly one live copy — the one
the commit message names, and it is correct.

Two prose findings remain, both created by this commit: a rule summary in the
test file that the shipped rule falsifies, and the round range in §4.54, which
this commit extended past. One earlier false universal in the range should be
fixed in the same pass.

## Paste-ready block for Claude Code

```
VERDICT: REJECTED (ninth pass). Gate covers 241b472 only (last of 11 unpushed).
Range origin/main..HEAD = 11 commits (2d1f6ed..241b472). Tree untouched.
Suite: 7011 passed, 3 skipped, 2 deselected (259.87 s). Guard 33/33; vitest 437/56.
Verified: all seven forms gate 8 named redden (1 failed each on a .git-keeping copy);
doubled hyphen reddens; spaced compound stays green; the closed clause dash reddens (the
one false red); interval and digit-initial forms stay green; mixed dash runs redden. The
strict rule reddens exactly ONE live copy -- tests/test_image_head_pass_keeps_its_partials.py
:352-356, "passing in isolation -- seven [M:image-head/reddened-at-120ms]", which is
correct (declared 7, spelling seven) -- so B2's account holds. §4.54 = 244 lines; mutation
table 29 rows (me 8, gate 1 4, gate 2 3, gate 3 4, gate 4 3, gate 5 3, gate 6 3, gates 7/8 1);
every Prompted-by attribution matches its report.

B1 (prose, 241b472) tests/test_measured_figures_have_one_home.py:474-475, in
   test_a_marker_sits_beside_the_value_it_names's docstring: "The character before the
   spelling must not be alphanumeric, and must not be a hyphen where the spelling begins
   with a letter". False of the rule this commit ships: a hyphen directly before the
   spelling is accepted when spaced. "twenty -seven" beside its marker is GREEN (33 passed
   on the copy); so is "twenty- seven". The old rule rejected both; _bounded_left's own
   docstring at 118-120 states this gap, so the file now states two rules and the code
   follows one. Fix: "must not be a dash written closed against the previous word".

B2 (prose, 241b472) §4.54:5493 "What the column shows is that gates 3 through 7 each found
   the check narrower". This commit edited the last row to "gates 7, 8"; gate 8 found the
   same narrowness (its B3), and 5507-5508 lists gate 8's hole as the last one. The clause
   is true of 3-7; as the sentence that says what the column shows it is one round short,
   and "the rows added in those rounds are what closed the gap" no longer accounts for the
   closure -- gate 8 added no row, it amended this one. Gate 8's B1 remedy was that a
   count of review rounds is "not published here at all"; an ordinal range needs the same
   edit every round, and this commit is the demonstration. One character: 7 -> 8, or say
   the last round amended a row rather than adding one.

Earlier in the range, not this commit:
E1 (prose, 0516bf8) §4.54:5515 "Each gate re-measured the duplication counts and the code
   constants and found them right". Gate 5's report says "§4.53 duplication figures were not
   re-measured by this gate"; gate 8's evidence table contains no duplication re-measurement
   either. False of two of eight rounds, and it was false when written (0516bf8 follows
   gate 5). One clause: name the rounds that did. I would fix this before the push too.

Non-blocking: "leaves two gaps" (test:118) does not count a closed dash whose left neighbour
   is not alphanumeric -- "twenty(—seven" and "twentý—seven" (combining mark) are green on
   the copy; "Any number of dashes of any kind" (test:109) is false of U+02D7, U+207B,
   U+208B and U+2043, which pass; "four others" (test:92) reads as five against gate 8's
   list, but the next clause accounts for U+2212 separately, so the six Pd forms plus it
   are the seven the message claims.

Do not push origin/main..HEAD until B1 and B2 are fixed and E1 is fixed or declared.
Re-gate 241b472 afterwards.
```

---

## Evidence (every row is output seen in this gate)

| # | Command / probe | Result |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD` | **11** commits; `241b472` last; `git rev-parse HEAD` = `241b472a…` |
| 2 | `git show --stat HEAD` | 3 files, +267/−27: gate-8 report (new, 215 lines), `docs/functional-specification.md`, the guard |
| 3 | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **7011 passed, 3 skipped, 2 deselected, 22 warnings in 259.87s** |
| 4 | guard file alone, `--collect-only` / control run on the copy | **33 collected**; **33 passed in 2.03s** |
| 5 | `cd frontend && npx vitest run` | **56 files, 437 tests passed** |
| 6 | §4.54 heading → line before `## 5. Fix capabilities` | **244** — the commit message's figure |
| 7 | mutation table rows, counted by script | **29**: me 8, gate 1 4, gate 2 3, gate 3 4, gate 4 3, gate 5 3, gate 6 3, gates 7/8 1 |
| 8 | `git diff --stat HEAD~1..HEAD -- api/ frontend/` | empty |
| 9 | added-line static scan (secret, `os.system`, `shell=True`, `eval/exec`, `pickle`, SQL f-string, curl) | no hits |
| 10 | `git status --porcelain` | empty |
| 11 | `_bounded_left` / `_is_dash` direct probe (below) | see §1 |
| 12 | copy mutations (below) | control 33 passed; every closed form 1 failed; spaced green; strict rule 1 failed |
| 13 | strict-rule mutation, failure text | **1 failed** — `tests/test_image_head_pass_keeps_its_partials.py: M:image-head/reddened-at-120ms does not follow 'seven' -- …passing in isolation -- seven<marker>` |
| 14 | each of the seven forms gate 8 named, beside a live marker | 1 failed each (U+2010, U+2011, U+2012, U+2015, U+2212, U+FE58, U+FF0D) |
| 15 | `git log origin/main..HEAD -- tests/test_image_head_pass_keeps_its_partials.py` | one commit, `2d1f6ed`, which added the `M:` marker to the sentence; the `-- seven` shape predates it, and `241b472` does not touch the file |

Copy used for every mutation: `/Users/davemini/.hermes/cache/scratch/g9copy`,
made with `git ls-files -z | xargs -0 tar -cf - | tar -xf - -C …` then
`git init -q . && git add -A`. The working tree was never moved; no stash,
checkout, restore, reset, clean or worktree was run. Each mutation was applied
to `LEARNINGS.md`'s live `seven <!-- M:image-head/reddened-at-2500ms -->`
marker and reverted in the copy.

| Probe on the copy | Result |
|---|---|
| control, unmutated | **33 passed** |
| `twenty–seven` (en) / `twenty—seven` (em) / `twenty-seven` | **1 failed** each |
| `twenty--seven` (doubled) | **1 failed** |
| `twenty‑seven` U+2011, `twenty‒seven` U+2012, `twenty‐seven` U+2010 | **1 failed** each |
| `twenty―seven` U+2015, `twenty−seven` U+2212, `twenty﹘seven` U+FE58, `twenty－seven` U+FF0D | **1 failed** each |
| `twenty - seven` (spaced compound) | **33 passed** — the stated gap |
| `twenty -seven`, `twenty- seven` | **33 passed** — the gap, one side spaced |
| `reddens—seven` (closed clause dash) | **1 failed** — the stated false red |
| `twentý—seven` (combining mark before the dash) | **33 passed** — unstated hole |
| `twenty⁻seven` U+207B, `twenty˗seven` U+02D7, `twenty⁃seven` U+2043 | **33 passed** — outside Pd, unstated |
| strict rule installed in the copy (letter somewhere before the dash, spacing skipped) | **1 failed** — only the image-head copy |

---

## 1. `_bounded_left` and `_is_dash` as they stand

The class is exactly category `Pd` plus U+2212, and every closed form of it is
read as a compound. Direct probe (prefix = text immediately before the
spelling):

| Character | Cat. | `_is_dash` | `twenty<ch>seven` |
|---|---|---|---|
| U+002D, U+2010–U+2015, U+FE58, U+FE63, U+FF0D, U+2E3A, U+2E3B, U+301C, U+3030, U+30A0, U+058A, U+1806, U+2E17, U+2E1A, U+2E40 | Pd | True | **rejected** |
| U+2212 MINUS SIGN | Sm | True | **rejected** |
| U+2043 HYPHEN BULLET | Po | False | **passes** |
| U+02D7 MODIFIER LETTER MINUS SIGN | Sk | False | **passes** |
| U+207B SUPERSCRIPT MINUS, U+208B SUBSCRIPT MINUS | Sm | False | **passes** |
| U+00AD SOFT HYPHEN, U+200B ZWSP, U+00A0 NBSP | Cf/Zs | False | **passes** |
| U+30FC PROLONGED SOUND MARK (ideographic/kana) | Lm | False | **rejected** — but because `isalnum()` is true of Lm, not because it is a dash |

| Asked | Result |
|---|---|
| fullwidth | U+FF0D is Pd — **covered** |
| modifier | U+02D7 — **passes**; a non-Pd minus is not in the class |
| combining | prefix ending in U+0301 then a closed dash — **passes**; the dash-run strip leaves the combining mark, which is not alphanumeric |
| ideographic | U+30FC rejects for the alnum reason; U+3000 is a space, so it lands in the spacing gap |
| spelling whose first character is non-alphanumeric | the dash branch never runs (`spelling[:1].isalpha()` is False) — **passes**; no declared spelling starts with a non-alphanumeric character, and a digit-initial one is the documented interval case |
| digit-dash, letter-initial spelling | `3-three` — **rejected** |
| interval, digit-initial spelling | `20-30 s` — **passes** |
| mixed dash run | `twenty‑‒--seven` — **rejected** |
| empty prefix / whitespace-only | **passes** — correct |
| second class of false red beyond the closed clause dash | none found: the rule can only fire on `[alnum][dash-run]` + a letter-initial spelling |

The two stated gaps both reproduce: a spaced compound passes (`twenty - three`,
and each one-sided spacing too), and a closed clause dash reddens. The claim
"leaves two gaps" is true of the spacing trade and **false of the rule**: a
closed dash whose left neighbour is punctuation or a combining mark passes
(`twenty(—seven`, `twentý—seven`). Not reachable from a declared spelling in
prose — the prefixes are number words — so it is an observation, not a blocker.

"A dash of any kind" is likewise loose: the non-Pd dash-likes above pass.
`_is_dash`'s own docstring defines the class precisely and calls U+2212 "the
one a document is likeliest to paste in", so the boundary is deliberate and
stated; only the general sentence overstates it.

## 2. The spacing trade

**The strict rule's false red reproduces exactly as described.** Installed in
the copy, a rule that strips trailing whitespace and dashes and then requires
an alphanumeric reddens **one** case:

```
tests/test_image_head_pass_keeps_its_partials.py: M:image-head/reddened-at-120ms
does not follow 'seven' -- …while passing in isolation -- seven<marker>
```

The live copy is at `tests/test_image_head_pass_keeps_its_partials.py:352-356`:
"…go back to failing intermittently in full-suite runs while passing in
isolation -- seven [M:image-head/reddened-at-120ms] of them under the 120 ms
stall…". It ends a clause with `--` and then states a declared figure (the
declaration's value is 7, spelling `seven`), and it is **correct**. So the
commit message's account is accurate, including that this is why spacing is
the signal: a rule that reads any dash with a letter somewhere before it cannot
tell the clause dash from a compound, and a rule that reads closedness can.

**A spaced compound is not a form the repo writes.** A grep over `*.md`,
`*.py`, `*.js`, `*.jsx`, `*.txt` (excluding `docs/cycles/`, the legacy
changelog and pending proposals) for a number word, a spaced dash and a number
word returns exactly one hit: the docstring's own invented example at
`tests/test_measured_figures_have_one_home.py:119`. Every spaced dash in the
governed files is a clause dash or a subtraction expression. The commit's
"had to be constructed to find" is fair.

The one place the claim is outrun is §1's third hole, and one clause of the
test file's docstring (B1), which still states the old, stricter rule.

## 3. B1's removal, and the `gates 3 through 7` sentence

- **No cardinal count of review rounds remains** in §4.54, in
  `docs/measurements/*.yml`, or in `LEARNINGS.md`'s §4.54 entry. The entry's
  "three QA gates spent on the copies" is the closed history of the §4.53
  batch (gates 1–3), not this loop, and cannot increment; `PLAN-V4.0.md`'s
  "rejected twice more" is the same closed history. `docs/cycles/` counts the
  rounds, as the section now says.
- **One ordinal range remains** — §4.54:5493, "gates 3 through 7 each found the
  check narrower" — and this commit made it one round short by writing
  "gates 7, 8" into the table row it summarises. The clause is literally true
  of gates 3–7, and gate 8 did find the same narrowness (its B3, the dash
  class), which the paragraph at 5507-5508 lists as the last hole. As a
  statement of "what the column shows" it is now incomplete, and its second
  clause ("the rows added in those rounds are what closed the gap") no longer
  covers the closure, because gate 8 added no row — it amended the one this
  commit edited. This is B2.

## 4. The Prompted-by column

All 29 rows, checked against each report rather than accepted from the column:

- **me (8)** — no report claimed; fine.
- **gate 1 (4)** — the wrapped superseded value and the retracted figure in
  word form (its B1/B2); the deleted declaration and the removed copy region
  (its B3, reproduced by gate 2's probe rows 12 and the copy-region probe). ✓
- **gate 2 (3)** — the capitalised stale phrase (its B3); the unregistered
  figure (its closing observation, "`_REGISTERED` pins floors, so it drifts
  upward"); the deleted figure (its B3's other direction / probe row 23). ✓
- **gate 3 (4)** — the unkeyed `docs/thresholds.md` row and §4.37 copy (B3);
  the check's own file as a copy region (N8); the declaration registered at
  zero figures (N1). ✓
- **gate 4 (3)** — the three probes beside an intact marker (its B4). ✓
- **gate 5 (3)** — the same-paragraph wrong copy and the shifted marker (B3);
  one key in two declarations (its closing note on key uniqueness). ✓
- **gate 6 (3)** — the same-file duplicate key (B4); the leading digit and the
  prefixed number word (B1). ✓
- **gates 7, 8 (1)** — gate 7's en/em/spaced-hyphen probe (its F4) prompted the
  row; gate 8's B2/B3 prompted the doubling, the non-breaking form and the
  category-wide class. The row's text now says "any dash character, doubled, or
  non-breaking" and no longer claims the spaced form, which is correct — spaced
  now passes. ✓

The per-round counts therefore remain 29 rows, and the only row whose
attribution changed is the last.

## 5. Prose in this commit the code does not do

- **B1** — the boundary summary at test:474-475. The code accepts a hyphen
  directly before the spelling when it is spaced; the sentence says it must
  not. The sibling docstring at 118-120 states the real rule.
- **B2** — §4.54:5493's round range. True of 3–7, short by the round this
  commit added, in the paragraph whose subject is that the column is where
  rounds are counted.
- **Verified true:** "_is_dash now reads category Pd, plus U+2212" (§1); "All
  seven forms the gate named redden" (14); "a dash joins two words when it is
  written closed" and "dashes directly against the spelling, an alphanumeric
  directly against the dashes" (§1, and `twenty`, `3-three`, `20-30 s` all
  behave as stated); "the false red … a closed clause dash" (`reddens—seven`
  reddens, `reddens — seven` clears); "a spaced compound passes"; "a digit-dash
  form reddens"; "an interval before a digit-initial spelling stays green";
  "the check caught me a fourth time" (gate 8's report names three earlier
  incidents — `8c01042`, `483e834`, `dc0d51b` — so this is the fourth);
  "§4.54 is 244 lines" (6); "Suite: 7011 passed, 3 skipped, 2 deselected" (3).
- **`_is_dash`'s "four others"** (test:92) reads as five against gate 8's list
  (U+2010, U+2212, U+2015, U+FE58, U+FF0D), but the following sentence accounts
  for U+2212 separately, making six Pd forms plus it the seven the commit
  message claims. Counted the author's way, it is right; noted only because a
  reader counting the gate's list gets five.

---

## Non-blocking observations

- **"leaves two gaps"** (test:118) is a closed enumeration of the spacing
  trade's gaps, and the only two of them; the rule has a third hole for a
  closed dash whose left neighbour is not alphanumeric. Demonstrated on the
  copy but not reachable from any declared spelling in prose.
- **"Any number of dashes of any kind"** (test:109) is false of U+02D7,
  U+207B, U+208B and U+2043, all of which pass. "Any number of dashes that
  `_is_dash` calls a dash" would be exact; the next docstring defines it.
- **"four others"** (test:92) as above.
- **The strict-rule probe also showed why an unguarded "strip trailing
  whitespace, then any alnum" version is not the strict rule**: it reddens six
  correct copies, including ones with no dash at all ("…requests that eight").
  The claim is about the version that requires a dash, and that one reddens
  one copy — which is the version the docstring should be read as describing.
- **E1** (§4.54:5515, from `0516bf8`) is the only false statement this gate
  found outside this commit: "Each gate re-measured the duplication counts and
  the code constants and found them right". Gate 5's report says explicitly it
  did not; gate 8's evidence table shows no such measurement. Fix it with B1/B2.

## What this gate did verify

- Every form gate 8 named reddens, the doubled and mixed runs redden, the
  spaced forms pass, the closed clause dash reddens, and the interval stays
  green — all on a `.git`-keeping copy with a green control.
- The strict rule's account: exactly one live copy, correctly identified and
  correct in content.
- §4.54's length (244), the mutation table's 29 rows and every Prompted-by
  attribution.
- Suite, guard count, frontend, static scan, clean tree, no `api/` or
  `frontend/` change.

## State

Working tree clean at `241b472` apart from this untracked gate report; eleven
commits unpushed. No `docs/pending/`
file was added or deleted in the range; nothing waits on this verdict but the
two prose fixes.

**Would I block the push?** Yes, on B1 and B2 together — both are in
`241b472`, both are text, both are one edit (one clause in the test docstring,
one character in §4.54). B1's practical reach is small: no copy in the repo
writes a one-sided-spaced hyphen, so the code's behaviour on real documents is
unchanged either way. It blocks because it is a statement of the rule that the
code contradicts, in the file that owns the rule, forty lines from the sentence
that states it correctly — the defect class §4.54 exists to stop. E1 is in
`0516bf8` but should be fixed in the same pass, because the push carries it and
it is false of two of the section's eight rounds.
