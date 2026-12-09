# QA gate 13 — one home per measured figure (`67013eb` only)

Independent verification of the thirteenth pass. Scope, per instruction: **the last
commit of `origin/main..HEAD` only** — `67013eb03aec81bc84ba1f416e5b417922efd787`,
4 files, +554/−17. Earlier commits were read only where a claim in this one depends
on them. The working tree was not mutated; every mutant ran in a copy built with
`git ls-files -z | xargs -0 tar` into `~/.hermes/cache/scratch/gate13-copy`,
`git init`-ed there, and the copy's guard file was restored and re-verified after
the last mutant (`201 passed`).

---

## Verdict (paste into Claude Code)

```
VERDICT: REJECTED — 67013eb, thirteenth pass. The code is right. The message's
numbers are not.

B1 BLOCKING (this commit, commit message). Two of the four published red counts
   belong to different mutants than the ones named, and they cannot be corrected
   after the push.
     "the deleted dash rule 36"        -> deleting the closed-dash block is 30.
                                          36 is deleting the decimal rule WITH it
                                          (30 + the 6 decimal cases).
     "a narrowed `_is_dash` 76"        -> five listed forms is 70. 76 is THREE
                                          forms ("-", en, em). Your own gloss —
                                          "narrowing _is_dash to five forms now
                                          fails 76" — is 70.
   Also: "The five mutants:" names four (46, 36, 30, 76). Either name the fifth
   or say four.
   Fix by amending: "return True 46, the closed-dash rule deleted 30 (36 if the
   decimal rule goes with it), the exemption restored 30, `_is_dash` narrowed to
   five forms 70 and to three forms 76." No code changes.

Nothing else blocks. Gate 12's B1-B5 are closed, and I verified each rather than
taking the claim:
  B1  closed — `return True` 46 red, closed-dash deleted 30, exemption restored 30.
  B2  closed — the hand-written-list diagnosis is now what the history shows.
  B3  closed — row 12 is `gate 2` again, and 8c01042 is where the row first appears.
  B4  closed — dash cases come from unicodedata; 3 forms 76 red, 5 forms 70 red.
  B5  closed — 8532dfb's message now says "eight fewer", and heading-to-heading is
      250 -> 242.

Non-blocking, in the file below: the decimal branch's inner condition is one-sided
(isalnum-on-stem and `if stem:` both survive, 0 red — a tightening, not a hole);
two `stem and` guards are unpinned (latent IndexError); the "digit-initial only"
rationale is unreachable through the only caller; two dash exclusions named in the
docstring are unpinned; row 5497 records one round for a two-round mutation.

Amend the message, do not touch the code, and this range pushes.
```

---

## What was gated

| Item | Value |
|---|---|
| Range | `origin/main..HEAD`, 15 commits; **gated: `67013eb` only** |
| Subject | `fix(measurements): the rule that decides every comparison had no test` |
| Files | `CLAUDE.md` (+8), `docs/cycles/…gate12-qa-gate.md` (+393), `docs/functional-specification.md` (+33/−7), `tests/test_measured_figures_have_one_home.py` (+130) |
| Working tree | clean before; unchanged during; this file is the only addition |

## Evidence

Every row is a command run in this gate.

| # | Check | Command | Result |
|---|---|---|---|
| 1 | tree clean | `git status --short` | empty |
| 2 | range size | `git log --oneline origin/main..HEAD \| wc -l` | 15 |
| 3 | repo suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider -q` | **7179 passed, 3 skipped, 2 deselected, 22 warnings in 261.26s** — the message's figure |
| 4 | guard collection | `pytest --collect-only` on the guard file | **201** — the message's figure |
| 5 | guard run | guard file, `-q` | **201 passed** in 2.2s |
| 6 | only importer | `grep -rn "_bounded_left\|_is_dash\|_strip_separators" --include=*.py` outside the file | **empty** — every mutant is confined to the guard file, so no full-suite row exists this gate |
| 7 | statement coverage | `sys.settrace` over the guard run, lines of `_bounded_left` | **every executable line 146-160 hit** — see N1 for why this is not branch coverage |
| 8 | M1 `_bounded_left` → `return True` | mutant, guard only | **46 failed** — named figure confirmed |
| 9 | M2 delete the closed-dash block | mutant | **30 failed** — message says 36 |
| 10 | M2b delete the decimal block **and** the dash block | mutant | **36 failed** |
| 11 | M3 restore `spelling[:1].isalpha() and` | mutant | **30 failed** — named figure confirmed |
| 12 | M4a `.isdigit()` → `.isalnum()` on the *spelling* | mutant | **3 failed** — caught |
| 13 | M4b `.isdigit()` → `.isalnum()` on the *stem* | mutant | **201 passed** — survives (N1) |
| 14 | M5 drop `,` from `".,"` | mutant | **2 failed** |
| 15 | M6 remove `stem and` in the decimal branch | mutant | **201 passed** — survives (N2) |
| 16 | M7 remove `stem and` in the dash branch | mutant | **201 passed** — survives (N2) |
| 17 | M8 `while` → single strip | mutant | **29 failed** |
| 18 | M9 delete the decimal rule | mutant | **6 failed** |
| 19 | M10 `if not prefix: return False` | mutant | **1 failed** |
| 20 | M11 `if stem and stem[-1].isdigit()` → `if stem:` | mutant | **201 passed** — survives (N1) |
| 21 | M12 dash stem `.isalnum()` → `.isdigit()` | mutant | **30 failed** |
| 22 | M13 `_is_dash` = five listed forms | mutant | **70 failed** — message says 76 |
| 23 | M14 `_is_dash` = three forms (`-`, en, em) | mutant | **76 failed** |
| 24 | M15 `_is_dash` without U+2212 | mutant | **4 failed** |
| 25 | M16 `_is_dash` = `Pd` or `Sm` | mutant | **1 failed** |
| 26 | M17 `_is_dash` widened to U+208B + U+02D7 | mutant | **201 passed** — survives (N4) |
| 27 | M18 dash branch moved before the alnum branch | mutant | **201 passed** — *equivalent*: the branches test disjoint characters, nothing is lost |
| 28 | probes | `_bounded_left` direct | `("1.","4.2 fs")` False · `("1. ","three")` True · `("the page.","4.2 fs")` True · `("see item 2.","4.2 fs")` False · `(".","4.2 fs")` True · `("—","4.2 fs")` True · `("twenty(—","three")` True |
| 29 | markers in canonical regions | parse both declarations, `_MARKER` over `canonical` | **0 and 0** — the §4.54 paragraph is true as it stands |
| 30 | row 12 first appears | `git log -S"a figure added to a declaration without registering it"` | **8c01042** (gate 2's fix) — cell `gate 2` is right |
| 31 | §4.54 length | heading to next heading | 53726cf **250**, 8532dfb **242**, HEAD **262**; 8532dfb's "eight fewer" holds |
| 32 | test-count breakdown | collected ids grouped | 81 gaps · 29 closed-dash · 29 spaced-dash · 16 figures · 13 + 9 + 3 branch cases · 21 others; dash-derived **116 of 201** — "the bulk" holds |
| 33 | table rows added | `git diff` hunk | **7**, not six |
| 34 | `_PD_DASHES` cost | import | 0.13s, 27 characters |
| 35 | live copy the spaced-dash docstring cites | `grep` in `tests/test_image_head_pass_keeps_its_partials.py` | present: `passing in isolation -- seven [M:image-head/reddened-at-120ms]` |
| 36 | static scan | added lines, `git show 67013eb -U0` for secrets/`os.system`/`shell=True`/`eval(`/`exec(`/`pickle`/`subprocess` | **no hits**; the matches are this batch's own reports quoting the scan and two test function names containing "values" |
| 37 | gate 11 ran the four drop mutants | `grep "backtick\|asterisk"` in the gate reports | **gate 11 only**, `:177` "M3–M6 delete each" (see N6) |

## Blocking finding

### B1 — two published red counts, and one of them is not the mutation named

The message's paragraph of measurements:

> The five mutants: `return True` fails 46 cases, the deleted dash rule 36, the
> restored exemption 30, a narrowed `_is_dash` 76.

At HEAD, against a 201-case guard file:

| Named mutant | Claimed | Measured | What actually produces the claimed figure |
|---|---|---|---|
| `return True` | 46 | **46** | — |
| deleted dash rule | 36 | **30** | 36 = deleting the decimal block too (rows 9-10) |
| restored exemption | 30 | **30** | — |
| `_is_dash` narrowed | 76 | **70** | 76 = narrowed to **three** forms, not five (rows 22-23) |

Both discrepancies are exactly 6 — the number of decimal-rule cases. 30 + 6 = 36 and
70 + 6 = 76. The likeliest history is that both were measured while the six new cases
were red in the baseline, before the decimal rule was written; the message then
published the pre-rule numbers beside a post-rule test count of 201.

That matters beyond arithmetic. The two figures are each a correct count *of a
different mutation*, which is the failure mode the repo's own gotcha list names:
"equal counts are not equal mutations … check the site and the red test set, not the
integer." Here the counts are unequal, so the mismatch is invisible to anyone who
does not rebuild the mutant.

It is blocking for one reason: this is the artefact the push makes permanent. Gate 12
blocked on B5 for a commit-message figure, and the correction was to amend. A pushed
message cannot be amended.

"Five mutants" names four. Either say four, or add the fifth — the decimal-point case
is the obvious candidate and would read "the decimal rule removed 6".

## The five questions

### 1. `_bounded_left`'s cases — exhaustive over its branches?

**Over the control flow, yes. Over the conditions inside the decimal branch, no.**
Statement coverage is 100% (row 7), and that is exactly why the gap is invisible: the
fall-through lines are reached by other cases, so a one-sided condition leaves no
uncovered line.

Five mutants survive (rows 13, 15, 16, 20, 26), and one of them is the mutation you
named:

- `.isdigit()` → `.isalnum()` **on the spelling** reddens 3 cases (the list-marker
  asymmetry is pinned). The same edit **on the stem** reddens nothing: `stem[-1]` is
  never tested where it is not a digit. `if stem and stem[-1].isdigit()` → `if stem:`
  is also green. Both make the rule stricter — `the page.4.2 fs` would read as a
  fragment of a number — so they are a false-red risk, not a detection hole.
- Removing `stem and` in either guard is green. Neither branch is reachable from the
  current cases, and a prefix of exactly `.` (`_bounded_left(".", "4.2 fs")` → True) or
  of dashes only (`_bounded_left("—", "4.2 fs")` → True) would raise `IndexError`
  instead. A latent crash on a shape nobody writes, so: worth a case, not a blocker.
- Stripping `,` from `".,"` reddens 2, `while` → single strip reddens 29, deleting the
  rule reddens 6, `return True` reddens 46. The loosening directions are all held.

**Reordering the branches is not a mutation at all** (row 27). The four guards test
disjoint properties of `prefix[-1]` — alnum, `"."`/`","`, dash — so no branch can
shadow another. Any reordering is equivalent, and a red count for it would be a test
of nothing.

So the honest sentence is: *one case per branch of the decision*, which is what the
message says, and the comment at tests:682 ("These cases are the rule itself, one per
branch") is true as written. What is missing is the false side of one condition, and
"one per branch" invites a reader to conclude there is none.

### 2. The decimal-point rule

**Right for what it does.** A declared figure is rejected when it is the tail of a
number (`0.`,`1,`,`10.` → False), accepted after a sentence-ending period
(`the page.` → True) and after a version-like value only when the stem is a digit
(`see item 2.` → False). No live copy reddens, and the false-red surface is the same
as the dash rule's: loud, immediate, and cleared by a space.

**"Digit-initial only" is correct as code and wrong as explanation.** The stated
reason — "`0.` before a number *word* is a numbered list item" — cannot be reached
through the caller. The prefix is `before[: len(before) - len(spelling)]`, and a list
marker's space sits *inside* that prefix, never stripped:

```
"1. three" before the marker  -> prefix "1. "  -> last char is a space -> True
```

That is branch 5, not the decimal rule. The restriction therefore changes behaviour on
exactly one shape — `0.` glued to a word, as in `0.three` — which is not a list item
and not prose anyone writes. The test pins that glued shape (`_bounded_left("0.",
"three") is True`, tests:713) and its docstring calls it a list item.

The code is not wrong; the cost of leaving it is that the one sentence explaining a
deliberate asymmetry explains something the caller cannot produce. Two honest options:
say what the restriction actually does (nothing reachable), or drop it and let
`0.three` read as a fragment — which also changes nothing reachable.

### 3. The dash cases — genuinely independent, or vacuity moved?

**Genuinely independent where it counts, with two hand-pinned edges left.**

- The inputs come from `unicodedata`, not from `_is_dash`, so narrowing the function
  reddens: three forms 76, five forms 70, minus-sign removed 4, `Pd`→`Pd|Sm` 1. That
  is real coverage of the direction B4 was about.
- `assert all(_is_dash(d) for d in _PD_DASHES)` is a **mirror, not evidence**: both
  sides compute `unicodedata.category(ch) == "Pd"`. It can only fail when the function
  changes — which is the job — but it proves nothing independent. The independence
  lives in the parametrized behavioural cases, which is the right place for it.
- Still hand-pinned: U+2212 (explicitly asserted, fine) and `"--"` (a two-character
  string, not a code point — fine, it exercises the strip loop).
- Unpinned: the docstring names four characters as outside the class (U+207B, U+208B,
  U+02D7, U+2043) and the test asserts two. Widening `_is_dash` to accept U+208B or
  U+02D7 leaves 201 green (row 26). If the exclusion matters, assert all four.

### 4. Every sentence this commit wrote, and the CLAUDE.md exception

**False:** the two red counts and the count of mutants, in the message (B1).

**False:** the list-marker rationale for the digit-initial restriction, in the code
docstring-equivalent and the test docstring (question 2). It is the commit's own
"sentence written the way the thing it corrected had been written" one level in.

**Checked and true:** "201 tests" and "7179 passed" (rows 3-4); "a tenth its size"
(0.42 against 4.2); "a range beside a point figure's marker now fails", for a closed
range on every dash the category reads (30 red on deletion, 76 on narrowing to three
forms); the rewritten separator diagnosis — the old cases were a hand-written list of
twelve and nothing was ever generated from `_SEPARATORS` (gate 12's `git log -S`
evidence, unchanged); the hole-list sentence about the left-boundary rule; the
canonical-marker paragraph (0 markers in either canonical region); row 12 = `gate 2`;
"eight fewer" in the parent message (250 → 242).

**Partially addressed, unchanged from gate 12:** "Correction after correction was
written the way the thing it corrected had been written, and the round after found it
false" replaces "Each correction … the next round", and keeps the claim gate 3
contradicted ("None is a defect in the guard's logic"). "outnumbered the code holes
and outlasted them" is still a count of the review a reader cannot check, in the
paragraph that promises the section makes no such claim. The message calls this one of
three prose corrections; it is a rewording.

**CLAUDE.md (lines 136-142) permits nothing beyond a marker.** Read against item 1:

- It covers *adding or correcting* a marker, on a figure *already stated*. A new
  figure is not covered; a rewording is not covered; moving a figure is not covered.
- It keeps the value on the completion step explicitly ("Changing the *value* beside a
  marker is a change to the number and stays on the completion step").
- "Correcting" a marker includes re-pointing its key. That is a change of ownership —
  but a wrong re-point reddens `test_a_marker_sits_beside_the_value_it_names`, so it is
  not a silent widening.
- One wording note: "a protected file" is the term item 1 uses for the two canonical
  files *and* for anything carrying `status: current` frontmatter. A marker inside a
  `status: current` document that is not a copy region would be decoration (§4.54's own
  paragraph), so the exception is harmless there, but "the two canonical files" would
  say what is meant.
- "flagged the same write five times running" is right: gates 4, 5, 6, 11, 12.

### 5. Still open from the twelve reports

| Item | Status |
|---|---|
| Gate 12 B1-B5 | **all closed**, each verified (verdict block) |
| Gate 6 N4 — marker in a canonical region unchecked | **closed as recorded** (§4.54:5561-5567, and 0 such markers, row 29) |
| Gate 5 N4 — row 12's attribution | **closed** — `gate 2` restored, and 8c01042 is the row's first appearance |
| N7 — `docs/thresholds.md` written in a fix commit | **open, sixth pass.** Process only. The new CLAUDE.md exception legalises the marker half, not the value half — which is what it should do |
| Gate 12 N4 — the two universal claims | **half-addressed**, see question 4 |
| Gate 12 N5 — the spaced range ("written closed") | **open.** §4.54:5514 still says the range was closed without the qualifier, while `test_a_spaced_dash_is_a_clause_dash_and_leaves_the_value_alone` now pins that a spaced range reads as the value |
| Gate 12 N1/N2/N3 — the separator summary, "Gate after gate", LEARNINGS:330 | **unchanged**, non-blocking |

## Non-blocking

- **N1** The decimal branch's inner condition is one-sided (rows 13, 20). Tightening
  only, so no wrong figure passes; the missing case is the false side of
  `stem[-1].isdigit()`.
- **N2** Two `stem and` guards unpinned (rows 15-16); removing either turns a documented
  prefix into `IndexError`. Latent, not live.
- **N3** The digit-initial rationale (question 2).
- **N4** Two of the four excluded dash characters are unpinned (row 26).
- **N5** `test_every_dash_the_rule_accepts_is_covered_by_the_cases`'s first assertion
  restates the function's definition; the behavioural parametrization carries the
  independence (question 3).
- **N6** §4.54:5497 records one round for a two-round mutation. Gate 10 showed the
  reverted widening (dash characters dropped) green; gate 11's M3–M6 showed four more
  characters dropped green *and* wrote the per-character cases the guard column names.
  The table's own precedent for this is `gates 7, 8` two rows up.
- **N7** §4.54:5495's "writing the cases above" is not a review round, in a column
  defined as one. `me` is the established value for this (rows 5482-5483).
- **N8** The test-count sentence (§4.54:5594) enumerates five parametrizations and omits
  the new `_bounded_left` ones — 25 of the 201 cases. "Most … are parametrized" is true
  (190 of 201); the list is not the reason.
- **N9** Seven table rows were added, not six (row 33). The extra is the separator row.

## Static scan

Added lines across `67013eb`: no secrets, no `os.system`, no `shell=True`, no
`eval(`/`exec(`, no `pickle`, no `subprocess`. The matches returned are this batch's own
gate reports quoting the scan and two test names containing "values". No production
code is touched anywhere in the fifteen-commit range (`api/`, `frontend/` unchanged;
the range's files are docs, `CLAUDE.md`, two declarations and two test files).

## State

- `origin/main..HEAD` = 15 commits, **unpushed**; HEAD `67013eb`.
- Working tree clean apart from this file.
- Repo suite 7179/3/2 at HEAD; guard 201/201; frontend untouched by this commit.
- Copy at `~/.hermes/cache/scratch/gate13-copy` holds a baseline commit; the guard file
  was restored after the last mutant and re-verified (`201 passed`).
- Verdict: **REJECTED** on the commit message alone. The code, the cases and the prose
  corrections are sound; the five gate-12 findings are genuinely answered. One amend,
  no code change, and the range pushes.
