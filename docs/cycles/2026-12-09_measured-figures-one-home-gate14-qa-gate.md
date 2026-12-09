# QA gate 14 — one home per measured figure (`6c07b39` only, the amended commit)

Independent verification of the fourteenth pass. Scope, per instruction: **the last
commit of `origin/main..HEAD` only** — `6c07b39d58901d5dea4b12232a94973159b5d831`,
5 files, +881/−18. This is gate 13's commit amended; the pre-amend object still
exists in the clone, so the amend was read as a diff (`67013eb..6c07b39`, 4 files,
+336/−10 — three of them the corrections, the fourth this batch's gate-13 report).
Earlier commits were read only where a claim in this one depends on them. The
working tree was not mutated; every mutant ran in a copy built with
`git ls-files -z | xargs -0 tar` into `~/.hermes/cache/scratch/gate14-copy`, and the
copy's guard file was restored and re-verified after the last mutant (`201 passed`).

---

## Verdict (paste into Claude Code)

```
VERDICT: REJECTED — 6c07b39 (amended gate-13 commit), fourteenth pass. All eight
mutant figures are now correct, the seven prose corrections are real, and the
code is untouched and right. One sentence is still false, and it is in the
message as well as the docstring.

B1 BLOCKING (this commit — commit message and tests:109-112 docstring).
   "a decimal point is not a boundary, so a declared `4.2 fs` matched inside a
   value a tenth its size."
   A tenth of 4.2 is 0.42, and `0.42 fs` does not end with `4.2 fs`, so the
   check never matched there and no decimal rule was needed for it. The rule
   fires on a DIGIT-AND-POINT glued to the spelling: the case the guard pins is
   prefix "0." + "4.2 fs" = "0.4.2 fs". The ten-factor shape that really does
   match needs a spelling with no point in it: declared `2 fs` inside `0.2 fs`
   (endswith True; old rule True; new rule False). Verified both ways in the
   copy. The mechanism is right; the example is impossible.
   Fix (two sentences, no behaviour change): replace the example with a
   digit-only one — "a declared `2 fs` matched inside `0.2 fs`, a value a tenth
   its size" — in the message and in the `_bounded_left` docstring, then re-run
   the guard file.

Nothing else blocks. Verified, not taken on the claim:
  eight figures  all eight re-measured against this tree, all exact (46 / 30 / 6
                 / 36 / 30 / 76 / 70 / 1) — the two wrong ones are fixed and the
                 six added ones are right.
  five mutants  gone; the paragraph says eight and lists eight.
  list marker   the prefix really does keep the space (`_squash` collapses, it
                 does not remove; `_strip_separators` strips only the tail), so
                 a list item reaches the default return, and the restriction's
                 only reachable effect is a word glued to a digit and a point.
  U+208B/U+02D7 asserted; widening to either now reddens 1 (was 201 green).
  row 5497      `gates 10, 11`; 8c01042-style precedent `gates 7, 8`.
  universal     now names the round that contradicts it.
  spaced range  stated in §4.54, and true: prefix "2.5 — " returns True.
  CLAUDE.md     "one of the two canonical files above" — matches item 1's terms.

Do not push until B1 is amended. Do not implement any pending spec.
```

---

## What was gated

| Item | Value |
|---|---|
| Range | `origin/main..HEAD`, 15 commits; **gated: `6c07b39` only** |
| Amend delta | `67013eb..6c07b39` = `CLAUDE.md` (+2/−1), gate-13 report (+315, new), `docs/functional-specification.md` (+10/−4), `tests/test_measured_figures_have_one_home.py` (+9/−5) |
| Subject | `fix(measurements): the rule that decides every comparison had no test` |
| Working tree | clean before; unchanged during; this file is the only addition (untracked) |
| Range file set | 24 files: 13 gate reports, 2 declarations, 2 tests, spec, thresholds, CLAUDE.md, LEARNINGS.md, TODO.md, PLAN-V4.0.md — **no `api/` or `frontend/`** (so vitest/eslint are out of scope) |

## Evidence

Every row is a command run in this gate.

| # | Check | Command | Result |
|---|---|---|---|
| 1 | tree clean | `git status --short` | empty |
| 2 | range size | `git log --oneline origin/main..HEAD \| wc -l` | 15 |
| 3 | amend delta | `git diff 67013eb HEAD --stat` | 4 files, +336/−10; the code paths are byte-identical to the rejected object |
| 4 | repo suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider -q` | **7179 passed, 3 skipped, 2 deselected, 22 warnings in 262.76s** — the message's figure |
| 5 | guard baseline | guard file, `-q` | **201 passed** in 2.31s |
| 6 | figure published | `grep -n "201" docs/functional-specification.md` | §4.54:5600 `(201 tests)` |
| 7 | M1 `_bounded_left` → `return True` | mutant | **46 failed** — as published |
| 8 | M2 closed-dash block deleted | mutant | **30 failed** — as published |
| 9 | M3 decimal block deleted | mutant | **6 failed** — as published |
| 10 | M4 both deleted | mutant | **36 failed** — as published |
| 11 | M5 exemption restored (`spelling[:1].isalpha() and` on the dash condition) | mutant | **30 failed** — as published |
| 12 | M6 `_is_dash` = three forms (`-`, en, em) | mutant | **76 failed** — as published |
| 13 | M7 `_is_dash` = five forms (the five code points of the old six-string list) | mutant | **70 failed** — as published |
| 14 | M8 `_is_dash` widened to U+207B/U+208B/U+02D7 | mutant | **1 failed** — as published |
| 15 | M8b widened to only U+207B + U+02D7 (the wording's "superscript and modifier") | mutant | **1 failed** — the figure does not depend on which of the three is added |
| 16 | dash population | `unicodedata` sweep | **27 `Pd` + U+2212 = 28** — "twenty-eight" holds |
| 17 | narrowing to the six *was* green | gate-12 report §B4 (`M11x`, `70 passed`) | confirmed, and U+2012 FIGURE DASH is in the category but not in the six-string list |
| 18 | list-marker prefix | read caller at tests:515-529 + `_squash`:219 | `_squash` collapses whitespace (`\s+`→`" "`), never removes it; `_strip_separators` strips the tail only → prefix for `1. three` is `"1. "` |
| 19 | digit restriction reachability | direct probes | `("1. ","three")` True (space, fall-through); `("0.","three")` True; `("7.","three")` True; `("0.","fs")` True — the restriction is inert for the first, active but unwritten for the others |
| 20 | the "tenth" claim | direct probes | `"0.42 fs".endswith("4.2 fs")` → **False**; `_bounded_left("0.","4.2 fs")` is False only because the composed text is **`"0.4.2 fs"`**; `"0.2 fs".endswith("2 fs")` → **True**, old rule True, new rule False |
| 21 | three rows naming the caller | `8532dfb:docs/functional-specification.md` table | exactly three left-boundary rows (`leading digit`, `prefixed word`, `any dash character, doubled, or non-breaking`), all crediting `test_a_marker_sits_beside_the_value_it_names`, which gate 12's M16 passed green |
| 22 | 7,047 | gate-12 report rows 7 and 15 | **7047 passed, 4 skipped** at that tree's baseline and under the `return True` mutant |
| 23 | markers in canonical sections | marker scan of both canonical files | 3 occurrences, none canonical: `:443/` is a URL, `:3201` sits in **§4.37**, a declared copy region; `thresholds.md:307` is the declared copy |
| 24 | CLAUDE.md exception | `git diff 67013eb HEAD -- CLAUDE.md` | "one of the two canonical files above"; item 1 names exactly two |
| 25 | "on the gate's recommendation" | `grep "CLAUDE.md" docs/cycles/…gate11…` | gate 11 §4: "the practice is the better one … so the rule should be widened rather than the write reverted" — the attribution is right |
| 26 | static scan | added lines, `git show 6c07b39 -U0` for secrets/`os.system`/`shell=True`/`eval(`/`exec(`/`pickle`/`subprocess` | no hits; the matches are this batch's own gate reports quoting the scan |

## Blocking finding

### B1 — the example that could not have happened

Two sites, same sentence:

> a decimal point is not a boundary, so a declared `4.2 fs` matched inside a value
> a tenth its size

(commit message, paragraph 3; `tests/test_measured_figures_have_one_home.py:109-112`).

The check compares with `before.endswith(spelling)` before `_bounded_left` is even
consulted. A tenth of 4.2 is 0.42, and `"0.42 fs".endswith("4.2 fs")` is **False** —
so that copy was never a match, the marker would have been reported as not following
its value, and the decimal rule was not needed for it.

What the rule actually catches is a point or comma *glued between digits*:

| Shape | endswith | old rule | new rule |
|---|---|---|---|
| `"0.42 fs"` (the claimed tenth) | **False** — never matched | n/a | n/a |
| `"0.4.2 fs"` (prefix `"0."`) | True | True | False — caught |
| `"10.4.2 fs"` (prefix `"10."`) | True | True | False — caught |
| `"0.2 fs"` (declared `2 fs`) | True | **True — the real hole** | False — caught |

The mechanism is sound and worth the branch. The published example is the same
defect one level further out: a figure related to a measurement's *arithmetic*
rather than to a string the code can produce. 0.2 is a tenth of 2 and the strings
line up; 0.42 is a tenth of 4.2 and they do not.

Suggested replacement, verified in the copy (old rule True, new rule False, and the
composed text is a real token):

> a decimal point is not a boundary, so a declared `2 fs` matched inside `0.2 fs`,
> a value a tenth its size

Blocking because the message cannot be amended after the push, and because this is
the commit whose own paragraph says getting exactly this wrong "is what this item
is about". Code change: none. Docstring + message, one amend.

## The four questions

### 1. The eight mutant figures

**All eight are reproducible against this tree, exactly.** Rows 7-15. The two that
were wrong in the rejected object are now right in the sense that matters: 30 is
the closed-dash rule alone and 36 is both rules, 70 is five forms and 76 is three.
The six newly printed figures (decimal 6, both 36, five forms 70, widened 1, and
the rest) were each rebuilt rather than trusted. The widening figure is 1 whichever
of the three excluded signs is added, so the message's narrower phrasing
("superscript and modifier") does not change the number — it merely omits the
subscript, which is the third character the amended paragraph is about.

I did not find a third wrong figure among the eight.

### 2. The digit restriction, against what the caller can produce

**True in substance.** The caller computes `before[: len(before) - len(spelling)]`
over `_strip_separators(_squash(text))`; `_squash` collapses runs of whitespace to
one space and `_strip_separators` removes only the tail, so a numbered list item
arrives as prefix `"1. "` and the alnum/dot/dash branches all fail. The fall-through
return gives True. Widening the condition to non-digit spellings could only change
a word glued straight onto a digit plus a point or comma, which no document here
writes. So the account of *why the rule is kept* is now the account of what it does.

Two over-narrowings inside the sentence, neither of which changes its conclusion:

- "the only case … is a **number word** glued" — it is any word. `_bounded_left("0.",
  "fs")` is True today and would be False widened (row 19); "fs" is not a number word.
- "glued straight onto `0.`" — any digit. `("7.", "three")` is the same case.

And "the default branch" is the fall-through `return True`, not a named branch. All
three are the kind of shorthand this file elsewhere avoids; none is a claim about a
measurement.

### 3. New false claims in the amended prose

**B1** (above) is the one, and it is in both the message and the docstring.

**"Gate 13's findings, all in my own prose"** (message) is loose, not false enough to
block: five of the six findings are sentences, the sixth (two characters named in a
docstring and unasserted) was fixed by adding an assertion, so the amend's own diff
contains test code. "None was in the production code" is what is meant and what is
true — but the sentence as written excludes the fix that sits beside it.

Checked and true: `7,047 passed` (gate 12's baseline and mutant, rows 7 and 15);
"three rows … named that caller" (row 21 — the three left-boundary rows, all green
under gate 12's M16); "twenty-eight" (row 16); "narrowing the function to the six
was green" (row 17, gate 12's M11x); "reopening the range hole for the figure dash"
(U+2012 is `Pd`, absent from the six-string list, and named in `_is_dash`'s docstring
as what killed the three-character list); the spaced-range sentence (§4.54 states it,
and prefix `"2.5 — "` returns True, so the top of that range does read as the value);
"no canonical section carries a marker" (row 23); "on the gate's recommendation"
(row 25); "201 tests" (rows 5-6); the CLAUDE.md wording (row 24).

Still unchecked-by-the-reader, unchanged from gate 13 and not blocking: "which
outnumbered the code holes and outlasted them" (§4.54:5525) is a count of the review
in the paragraph that promises the section makes no such claim; "five rounds of this
batch were spent narrowing" is consistent with the five commits that touched the rule
(9635d4e, dc0d51b, 241b472, c5f424a, 8532dfb) but is not a figure anyone can re-run.

### 4. Still open from the thirteen reports

| Item | Status |
|---|---|
| Gate 13 B1 — the two figures and "five mutants" | **closed** — rows 7-15, and the paragraph now lists eight |
| Gate 13 N3 — the list-marker rationale | **closed** — the docstring now says the space is in the prefix and the restriction buys nothing |
| Gate 13 N4 — two excluded dash characters unasserted | **closed** — asserted; widening reddens 1 (rows 14-15) |
| Gate 13 N6 — two-round mutation credited to one | **closed** — `gates 10, 11` |
| Gate 12 N4 — the universal claim | **closed** — "not every round, and one found nothing wrong with the guard's logic at all" |
| Gate 12 N5 / gate 13 §5 — the spaced range | **closed** — stated in §4.54 |
| Gate 13 N1 — decimal condition one-sided | **open, unchanged.** `if stem and stem[-1].isdigit()` → `if stem:` is green; tightening only, so no wrong figure passes. Not blocking |
| Gate 13 N2 — two `stem and` guards unpinned | **open, unchanged.** Removing either turns a documented prefix into `IndexError`. Latent, not live. Not blocking |
| N7 — `docs/thresholds.md` written in a fix commit | **open in form, legal in substance.** The marker half is now sanctioned by CLAUDE.md; no bound was ever changed. Not blocking |
| Gate 13 N8/N9 — the test-count enumeration, seven rows vs six | **open, cosmetic.** Not blocking |

Nothing in that list would stop a push on its own; B1 is the only blocker.

## Non-blocking

- **N1** The over-narrowings in the digit-restriction paragraph (question 2).
- **N2** "all in my own prose" vs the assertion the same amend adds (question 3).
- **N3** §4.54:5525's "outnumbered the code holes" — unverifiable and self-refuting in
  a paragraph that disclaims such counts.
- **N4** "one per branch" still lists five cases for a four-branch decision, one of
  which is a cost rather than a branch. Gate 13's note stands; the sentence is now
  immediately followed by the decimal branch it omits, which softens it.
- **N5** The `_bounded_left` docstring carries three parenthetical notes about inventing
  figures where one would do (109-144).

## Static scan

Added lines across `6c07b39`: no secrets, no `os.system`, no `shell=True`, no
`eval(`/`exec(`, no `pickle`, no `subprocess`. The four matches are the gate reports
in this range quoting the scan. No production code is touched anywhere in the
fifteen-commit range (`api/`, `frontend/` unchanged).

## State

- `origin/main..HEAD` = 15 commits, **unpushed**; HEAD `6c07b39`.
- Working tree clean apart from this file (untracked; not committed, so the commit
  under review is unchanged by this gate).
- Repo suite 7179/3/2 at HEAD; guard 201/201; amend delta confined to three
  correction files plus the gate-13 report.
- Copy at `~/.hermes/cache/scratch/gate14-copy` holds a baseline commit; the guard
  file was restored after the last mutant and re-verified (`201 passed`).
- Verdict: **REJECTED** on one sentence. Eight of eight figures right, seven of seven
  gate-13 corrections real, the code untouched. Amend the message and the docstring
  with an example the strings can produce, and this range pushes.
