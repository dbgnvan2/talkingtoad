# QA gate 10 — §4.54 measured figures have one home (`c5f424a` only)

**Verdict: REJECTED (tenth pass).** The gate covers the last commit of the twelve
in `origin/main..HEAD` — `c5f424a` — with earlier commits read wherever a claim in
it depends on them. The range is **twelve** commits (`2d1f6ed`, `cbac235`,
`8c01042`, `88e632d`, `ec76a43`, `445e3bd`, `483e834`, `0516bf8`, `9635d4e`,
`dc0d51b`, `241b472`, `c5f424a`). Working tree untouched; every mutant was built
in a copy under `/Users/davemini/.hermes/cache/scratch/gate10-copy/` made with
`git ls-files -z | xargs -0 tar` and `git init -q .`.

One of the five checks comes back clean: the wider separator set cannot hide a
wrong value (proved over 111,150 texts, and end-to-end). Gate 9's three findings
are closed as claimed, and the three non-blocking phrasings are corrected. The
other four checks each produce a finding — one code change with no test, the
canonical statement of the separator rule naming a smaller set than the code
applies, the E1 universal still standing in its second home, a sentence about
what gates re-measured that §4.53 gate 2 refutes, and a count of review rounds
repeated in three of the four files this pass was asked to clear.

## Paste-ready block for Claude Code

```
VERDICT: REJECTED (tenth pass). Gate covers c5f424a only (last of 12 unpushed).
Range origin/main..HEAD = 12 commits (2d1f6ed..c5f424a). Working tree untouched.
Suite 7011 passed / 3 skipped / 2 deselected in 257.09 s -- the message's figure.
Guard file 33/33. Frontend 437 / 56 files. Static scan of added lines: clean.
§4.54 = 247 lines (5334-5580 inclusive), as the message says.

GATE 9's FINDINGS, CLOSED AS CLAIMED:
B1  closed. test:496-498 now says "must not be a dash written closed against the previous
    word" and names _bounded_left as the owner. Probes agree with the code.
B2  closed. No ordinal range left in that paragraph.
E1  closed in §4.54, and true of every round including this one: duplication re-measured
    at 7b5568c = 11 figures / 33 pairs / 55 occurrences / 3 on all four (slowest-pass-ms,
    dependent-tests, runtime-before-s), min 2 surfaces per figure; constants _HEAD_BUDGET_S
    2.0, _HANG_S 30, _PRODUCTION_DEFAULT_S 10.0 as declared.
The three non-blocking phrasings are corrected: "of any kind _is_dash reads"; the four
    forms named outside the class (U+207B, U+208B, U+02D7, U+2043 -- all probed green);
    "several more" for the count of forms walked through the list version.

Q1 -- THE WIDENING CANNOT HIDE A WRONG VALUE. Over 111,150 constructed texts the only
    decision changes are 1,248 red->green, 0 green->red, 0 that remove a non-separator, and
    every red->green still ends with the declared spelling. The old strip set is a strict
    subset of the new (25 codepoints added, none lost). End-to-end: "13.5 ms" before a
    marker reddens with a space, an em dash or U+2011 between; "3.5 ms" with a dash before
    the marker is green, and that is the whole effect -- a correct value, a wider class of
    separator.

BLOCKING:
B1 (c5f424a, code) The widening has no test. Reverting _strip_separators to the pre-commit
    "- — –" set leaves the guard 33/33 green and the full suite 7010 passed / 4 skipped /
    0 failed -- identical to the unmutated control in the same copy. "_is_dash = ASCII
    hyphen only" is also 33/33 green, so the category the commit makes the single home has
    no test either. CLAUDE.md: "Never commit untested code." §4.54's mutation table has no
    row for this change.
B2 (sentence from 2d1f6ed, widened by c5f424a) §4.54:5414-5416 and :5568-5570 state the
    separator rule as "only whitespace and the comment or markup syntax ... may stand
    between them". The shipped code strips any dash in category Pd and U+2212, and the test
    docstring THIS COMMIT EDITED says so at :489 -- "_strip_separators is exactly that set,
    dashes included". Probed: "3.5 ms" + U+2011 (or an em dash) + marker = GREEN. The
    comment over _SEPARATORS (:152-157) says the same thing again -- "Not digits, not
    letters, not sentence punctuation". The canonical sentence is the one the code
    falsifies, in the commit whose subject is one definition of a dash.
B3 (from 2d1f6ed; this commit says no round count is left in §4.54) A count of review
    rounds IS left, and it is wrong about what the rounds found:
      §4.54:5382   "Three QA gates in a row rejected the §4.53 batch, none of them finding a
                   defect in its code:" -- and the table under it names TWO gates (2, 2, 3);
      test:11-14   "Three QA gates in a row rejected that batch over those copies, and none
                   of them found a defect in its code";
      LEARNINGS:330 "a measured figure with four owners, and three QA gates spent on the
                   copies";
      4.53-image-head-budget.yml:4-6 "three QA gates in a row rejected the batch over a
                   copy that disagreed with its siblings".
    §4.53 gate 1's verdict: "the fix is scoped to the two tests that were observed failing
    and one published count is wrong", B1 "The file still races its own budget, in six
    tests" -- a defect in its code, and not a copy. Three is right; the characterisation is
    wrong in all four homes.
B4 (0516bf8, the sentence E1 was raised against -- E1's second home) LEARNINGS.md:334 "The
    figures mostly held: every gate re-measured the duplication counts and the code
    constants and found none wrong." False of gate 5 (its own report: "§4.53 duplication
    figures were not re-measured by this gate"), gate 8 (no such row) and gate 9 (none).
    Gate 3's E1 named LEARNINGS.md:334 by line. E1 is fixed in §4.54 only. The line does
    carry a trailing clause added in ec76a43 -- "and a third gate was needed to catch this
    entry claiming they had been" -- but it sits after "No gate re-measured a wall-clock
    timing", does not retract the universal in the sentence before it, and is itself a
    count of rounds.
B5 (sentence from earlier, inside the paragraph c5f424a rewrote) §4.54:5524-5525 "No gate
    re-measured a wall-clock timing either, and none was asked to". §4.53 gate 2's B1:
    "Measured here on a git-archive copy with _HEAD_BUDGET_S = 10.0: the file takes
    42.73 s" -- which corrected the published 22.7 s (its superseded entries are in the
    4.53 declaration). A gate re-measured a declared wall-clock figure; that is how the
    wrong one was found. The same sentence is at LEARNINGS:334.
B6 (c5f424a) Two statements of where rounds are counted, in adjacent paragraphs, one of
    them edited here: §4.54:5490 "is the only place that is counted", §4.54:5501 "The
    reports in docs/cycles/ are the account of the review rounds, and are where they are
    counted".

Block the push on B1, B2 and B4. Fix B3, B5 and B6 in the same push: each is a one-line
correction and each is a false statement about the review record, which is what this
section exists to stop -- B3 in particular is the count the commit message says is gone.

Non-blocking: _occurrences' docstring (:252) cites test_a_declared_spelling_is_specific_
    enough..., which does not exist (4th round: gate 4 N3, gate 5 N2, gate 6 N2); "four
    times over" (:5523-5524) is an undeclared count (3rd round); "Two rounds were spent on
    this" (:89) and "unenforced for three gates" (:25) are round counts in the test file,
    outside the four files this pass was asked about; §4.54's dash sentence (5509-5511)
    gives a necessary condition only and omits the punctuation-neighbour gap the test file
    states; gate 5's N7 (docs/thresholds.md edited in a fix commit) is still open, not this
    commit.

Do not push origin/main..HEAD with B1, B2 or B4 open; B3, B5 and B6 are one-line corrections
that belong in the same commit. Re-gate c5f424a plus the fixes.
```

---

## The five checks, in the order asked

### 1. The `_strip_separators` change — can it hide a wrong value?

No, and this is provable rather than sampled.

* The old strip set (`" \t\n`*_|()[]{}<>!#:-—–"`) is a **strict subset** of the
  new one: enumerating all 1,114,112 codepoints, 25 are newly stripped and
  **none** the old set stripped is lost (`-`, `—`, `–` are all `Pd` and are
  reached through `_is_dash`). So the change is a pure widening.
* The check only reaches `_bounded_left` when `before.endswith(spelling)`.
  Widening strips only characters *after* that match, so the matched spelling and
  the prefix handed to `_bounded_left` are identical whenever the text was green
  before. Over 111,150 constructed texts (18 tokens, lengths 1-4, including
  dashes of both classes, the four non-dash forms, punctuation, combining marks,
  digits and words) there were **1,248 red→green, 0 green→red**, and **0** where
  the removed suffix contained anything but a separator or a dash. Every
  red→green text still ends with the declared spelling.
* End-to-end on a copy, through the real test: a wrong value does not slip
  through with a dash in front of its marker —
  `13.5 ms<!-- M -->` **1 failed**, `13.5 ms—<!-- -->` **1 failed**,
  `13.5 ms‑<!-- -->` (U+2011) **1 failed**.
  The correct value does: `3.5 ms‑<!-- -->` and `3.5 ms—<!-- -->` are **green**
  (they were red before — M8/M9 below). That is the change's only effect.
* "A value that ends in a dash" is the same case as that one: the stripped
  characters lie after the spelling, so the value the marker keys is unchanged.
* The one wrong value that does pass is pre-existing and unchanged by the
  widening: `1 3.5 ms` (a space or U+00A0 inside the number) is green, because
  the declared spelling is its suffix and `_bounded_left` accepts a space. It
  was green under the old set too.

### 2. Is any rule still stated twice, or in prose differently from the code?

Two, and they are the finding.

* **The separator rule has four statements and the canonical one is the smallest.**
  §4.54:5414-5416 ("only whitespace and the comment or markup syntax … may stand
  between them") and §4.54:5568-5570 ("once whitespace and the comment or markup
  syntax around it are stripped"); the comment over `_SEPARATORS`
  (test:152-157, "What may stand between a value and the marker … Not digits, not
  letters, not sentence punctuation"); `_strip_separators`' docstring (adds
  dashes); the test docstring this commit edited (test:489, "`_strip_separators`
  is exactly that set, **dashes included**"). The code strips `Pd` and U+2212.
  A dash is sentence punctuation and is not whitespace or markup, so the
  canonical sentence is false of the guard it describes. This is B2.
* **Where review rounds are counted** is said twice, in adjacent paragraphs, and
  the two disagree: §4.54:5490 "is the only place that is counted" and
  §4.54:5501 "The reports in `docs/cycles/` … are where they are counted". This
  is B6.

Checked and found consistent, for the record: the boundary rule is now stated
once and *pointed at* from the test docstring (`_bounded_left` owns it); the
dash class is stated once and pointed at from both call sites; "any number of
them, of any kind `_is_dash` reads" is true of all seven forms probed; the
punctuation-left-neighbour and spaced-compound gaps are stated where the code
implements them; `_REGISTERED`'s exact-not-floor rule matches the code; the
"two directions" rule matches the two tests.

### 3. Counts and ordinals of review rounds

`CLAUDE.md` is clean — no count or ordinal anywhere. The other three are not:

| File | What is there | True? |
|---|---|---|
| `docs/functional-specification.md` §4.54 | `:5382` "Three QA gates in a row … none of them finding a defect in its code", plus the `Gate` column (2, 2, 3) and the `Prompted by` column (gate 1 … gates 7, 8) | count of three is true; the characterisation is false of gate 1, and the table under the sentence names two gates |
| `LEARNINGS.md` | `:330` "three QA gates spent on the copies"; `:334` "gate 2 re-measured …"; "a third gate was needed" | false of gate 1 (not spent on the copies); the ordinals are a count of rounds |
| `docs/measurements/4.53-image-head-budget.yml` | `:4-6` "three QA gates in a row rejected the batch over a copy that disagreed with its siblings" | false of gate 1 |

The *self-referential* range gate 9's B2 was about ("gates 3 through 7") is gone, and the
defect it caused — a number that needs an edit every round — is fixed. What is
left is a count of §4.53's closed gate series, which will not drift, stated
wrongly in three places. That is B3, and it is why the commit's "No count of
review rounds is left in §4.54" is not literally true.

### 4. The E1 rewrite — true of every round, including this one?

Of §4.54, yes. The rounds whose evidence tables carry the duplication counts are
1, 2, 3 and 4; the constants are in gates 1 and 3 (gate 5's N5 noted gate 4's
table had no constants row). No round found either wrong. Every round that did
not re-measure them — 5 by its own statement, and 6, 7, 8, 9 — is excluded by
the new wording. This round re-measured both and found them right:

* **Duplication at `7b5568c`, declared method:** 11 figures, **33** figure-surface
  pairs, **55** raw occurrences, **3** on all four surfaces
  (`slowest-pass-ms`, `dependent-tests`, `runtime-before-s`), minimum 2 surfaces
  per figure. All four match the declaration and §4.54.
* **Constants:** `_HEAD_BUDGET_S` 2.0, `_HANG_S` 30, `_PRODUCTION_DEFAULT_S` 10.0,
  engine default 10.0 — as declared.

But the claim is not true of the *repo*. `LEARNINGS.md:334` still says "every
gate re-measured the duplication counts and the code constants and found none
wrong", which the new wording exists precisely to correct. Gate 3 named that line
when it raised E1; this commit fixed the other home. That is B4, and it is the
same one-fact-two-homes defect the item is about, committed inside the fix for
the item's own claim.

### 5. Prose in this commit that the code does not do

Verified true: "§4.54 is 247 lines" (5334-5580); the suite figure (7011 / 3 / 2);
"hyphen, non-breaking hyphen, minus sign and doubled hyphen all redden a compound
beside its marker" (1 failed each), "the spaced compound … stay green",
"a dash standing between value and marker stay green"; "the four non-dash minus
and bullet forms named as outside it" (all four green); "the gap list no longer
says 'two gaps'"; the `_bounded_left` pointer; "`_SEPARATORS` listed three dash
characters while `_is_dash` read a category" (that is the state before this
commit, and it is the state this commit ends).

Not true, all of it prose: "No count of review rounds is left in §4.54" (B3);
the canonical separator rule (B2); "No gate re-measured a wall-clock timing"
(B5); "the only place that is counted" (B6).

---

## Evidence

Every row is output seen in this gate. Copy = `/Users/davemini/.hermes/cache/scratch/gate10-copy`,
built from `git ls-files` + `git init -q .` + one commit.

| # | Command / probe | Result |
|---|---|---|
| 1 | `git log --oneline origin/main..HEAD`; `git status --short` | **12** commits, `c5f424a` last; tree clean; `git show --stat HEAD` = 3 files (+358/-22) |
| 2 | `./venv/bin/python -m pytest tests/ -q` (repo root) | **7011 passed, 3 skipped, 2 deselected in 257.09 s** — matches the message |
| 3 | guard file in the copy | **33 passed** |
| 4 | full suite, unmutated copy (`-rs`) | **7010 passed, 4 skipped**; the 4th skip is `test_seam_figures_match_the_spec` ("the pre-extraction commit 0136348^ is not in this clone"), a copy artefact |
| 5 | M1: `_strip_separators` reverted to `"-—–"` (copy), guard file | **33 passed** |
| 6 | M1, full suite (copy) | **7010 passed, 4 skipped, 0 failed** — identical to row 4; the change is unpinned |
| 7 | M4: `_is_dash` → `ch == "-"`, guard file | **33 passed** — the category has no test either |
| 8 | M2: strip nothing | 1 failed / 32 passed (the function is load-bearing) |
| 9 | M3: strip whitespace only | 1 failed / 32 passed |
| 10 | wrong value + space / em dash / U+2011 before marker | **1 failed** each — a dash does not hide a wrong value |
| 11 | correct value + em dash / U+2011 before marker | **33 passed** each — the widening's only effect |
| 12 | same wrong value with a leading digit and a dash separator | 1 failed (the left boundary still fires) |
| 13 | compound beside a marker: hyphen, U+2011, U+2212, doubled, fullwidth hyphen (`Pd`) | **1 failed** each |
| 14 | compound beside a marker: spaced `twenty - seven`, `twenty⁃seven` (U+2043), `twenty⁻seven` (U+207B), `twenty₋seven` (U+208B), `twenty˗seven` (U+02D7), combining mark, closed dash after `(` | **33 passed** each — matches the docstrings, gaps included |
| 15 | strip-set enumeration over all codepoints | 25 added, **0 lost** |
| 16 | decision-change enumeration, 111,150 texts | 1,248 red→green, **0 green→red**, 0 removing a non-separator |
| 17 | duplication re-measured at `7b5568c`, declared method | **11 / 33 / 55 / 3**; 3 on all four = `slowest-pass-ms`, `dependent-tests`, `runtime-before-s`; min 2 per figure |
| 18 | import the three constants + the engine default | 2.0 / 30 / 10.0 / 10.0 — as declared |
| 19 | `cd frontend && npx vitest run` | **437 passed / 56 files** |
| 20 | static scan of added lines (secret, `os.system`, `shell=True`, `eval/exec`, `pickle`, SQL f-string) | no hits (only the gate-9 report quoting the scan) |
| 21 | `awk` line count of §4.54 | **247** |
| 22 | text of §4.53 gate 1 / gate 2 / gate 3; §4.54 gates 5, 6, 9 | gate 1 rejected on a code defect + a published count; gate 2 measured 42.73 s at the 10 s budget; gate 3 raised E1 against `LEARNINGS.md:334` |
| 23 | `probe M10`: spaced compound with a dash before the marker | 33 passed (documented gap, not a regression) |
| 24 | `"1 3.5 ms"` (internal whitespace) before a marker | 33 passed — pre-existing, identical under the old strip set |

## Non-blocking observations

1. `_occurrences`' docstring names `test_a_declared_spelling_is_specific_enough...`,
   which is not in the file (it is `..._long_enough_to_be_worth_scanning_for`).
   Fourth round: gate 4 N3, gate 5 N2, gate 6 N2.
2. "four times over" (§4.54:5523-5524) is an undeclared count of failures. Third round
   (gate 5 N1, gate 6 N3).
3. "Two rounds were spent on this" (test:89) and "unenforced for three gates …
   across two of them" (test:25) are counts of review rounds in the test file —
   outside the four files this pass was asked about, and thematically the same
   class.
4. §4.54:5509-5511 "A dash is read as joining two words only when it is written
   closed" is a necessary condition only; the code also requires an alphanumeric
   before the dash run, so a dash closed against punctuation does not join. The
   test file states that gap; the canonical section does not. Incomplete rather
   than false.
5. Gate 5's N7 is still open: `docs/thresholds.md` was edited in a fix commit in
   this range, after the completion step, while the protected-file rule is
   written as though the completion step were the only write. Not this commit.
6. `docs/pending/` holds 15 older proposals and no new one for this work,
   which is correct under the QA-gate waiver: the fixes answer gate findings, and
   the item's own proposal was folded in `2d1f6ed`.

## State

Twelve commits unpushed on `main`. Nothing in `api/` or `frontend/` changed by
this commit; `docs/thresholds.md` and `docs/issue-codes.md` were not touched by
it. The suite is green at `c5f424a` and the change is behaviourally safe; what
fails is the standard this item sets for itself — a code change with no guard
written for it, and three statements about the review record that the review
record refutes.
