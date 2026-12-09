# QA gate 15 — one home per measured figure (`78bedaa` only, the fourth amend)

Independent verification of the fifteenth pass. Scope, per instruction: **the last
commit of `origin/main..HEAD` only** — `78bedaa025406a23767bf173aa48b9637e66765b`,
the commit gate 14 reviewed as `6c07b39`, amended again. The amend was read as a
diff (`6c07b39..78bedaa`): the gate-14 report is added, and the guard file's two
docstrings are corrected. No other file changed. Earlier commits were read only
where a claim in this one depends on them.

The working tree was not mutated. Every mutant ran in a copy built with
`git ls-files -z | xargs -0 tar` into `~/.hermes/cache/scratch/gate15-copy`,
`git init`-ed there, with the guard file restored and `git status` empty after the
last mutant. The real tree's guard file was never edited.

---

## Verdict (paste into Claude Code)

```
VERDICT: REJECTED — 78bedaa (the amended gate-13/14 commit), fifteenth pass.
The two corrected sites are right, all eight mutant figures reproduce exactly,
and the code is untouched. One measurement sentence in the message has its
direction inverted, and the message cannot be amended after the push.

B1 BLOCKING (commit message, the paragraph summarising gate 13's findings):
   "two figures published from a measurement taken before the decimal rule
    existed, each six short"
   The two figures that message published were 36 (the deleted dash rule,
   actually 30) and 76 (the narrowed _is_dash, actually 70). Both are six too
   HIGH, not six short: 36 - 30 = +6 and 76 - 70 = +6. The correct counts are
   each six short OF the published figures; the published figures are six long.
   One word: "short" -> "long" (or "too high"). No code change.

Nothing else blocks. Verified, not taken on the claim:
  decimal example  the replacement is real: "0.2 fs".endswith("2 fs") is True,
                   the old rule returns True, the new rule False; and "0.42 fs"
                   does not end with "4.2 fs", so the point-free explanation is
                   true.
  two sites        docstring tests:109-116 and tests:708-717 both carry the
                   corrected example and the any-word / any-digit wording; the
                   digit-only vs widened difference is exactly that shape.
  eight figures    all eight re-measured against this tree, exact: 46 / 30 / 6 /
                   36 / 30 / 76 / 70 / 1; red sets distinguish the equal counts.
  guard / suite    201 passed; suite 7179 passed, 3 skipped, 2 deselected.
  scope            no api/ or frontend/ change anywhere in the fifteen commits.

Amend "each six short" -> "each six long" (or "each six too high"), do not touch
the code, and this range pushes. Do not implement any pending spec.
```

---

## What was gated

| Item | Value |
|---|---|
| Range | `origin/main..HEAD`, 15 commits; **gated: `78bedaa` only** |
| Amend delta | `6c07b39..78bedaa` = `docs/cycles/…gate14-qa-gate.md` (+249, new) and `tests/test_measured_figures_have_one_home.py` (+12/−4, docstrings only) |
| Commit diff | `8532dfb..78bedaa` = 6 files, +1134/−18 (CLAUDE.md, three gate reports, spec §4.54, guard file) |
| Subject | `fix(measurements): the rule that decides every comparison had no test` |
| Working tree | clean before; unchanged during; this file is the only addition (untracked) |
| Production code | none: `git diff --stat origin/main..HEAD -- api frontend` is empty |

## Evidence

Every row is a command run in this gate.

| # | Check | Command | Result |
|---|---|---|---|
| 1 | tree clean | `git status --porcelain` | empty |
| 2 | range size | `git log --oneline origin/main..HEAD \| wc -l` | **15** |
| 3 | amend delta | `git diff 6c07b39 HEAD --stat` | 2 files: gate-14 report +249, guard file +12/−4 |
| 4 | code unchanged by the amend | `git diff 6c07b39 HEAD -- tests/… \| grep '^[+-]'` | only docstring lines; the `_bounded_left` / `_is_dash` bodies are byte-identical |
| 5 | guard baseline | `./venv/bin/python -m pytest tests/test_measured_figures_have_one_home.py -q` | **201 passed** in 2.15s |
| 6 | repo suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider -q --tb=no` | **7179 passed, 3 skipped, 2 deselected, 22 warnings in 261.13s** |
| 7 | published test count | `grep -n "201 tests" docs/functional-specification.md` | §4.54:5600 `(201 tests)` |
| 8 | M1 `_bounded_left` → `return True` | mutant in the copy | **46 failed** — 29 dash + 13 longer-token + 3 digit-and-point + 1 false-red |
| 9 | M2 closed-dash block deleted | mutant | **30 failed** — 29 dash + 1 false-red |
| 10 | M3 decimal block deleted | mutant | **6 failed** — 3 longer-token + 3 digit-and-point |
| 11 | M4 both deleted | mutant | **36 failed** — 29 + 3 + 3 + 1 |
| 12 | M5 digit-initial exemption restored | mutant | **30 failed** — 29 dash + 1 false-red |
| 13 | M6 `_is_dash` = three forms (`-`, en, em) | mutant | **76 failed** — 50 separator + 25 dash + 1 category assertion |
| 14 | M7 `_is_dash` = five forms (the five code points of the six-string list) | mutant | **70 failed** — 46 separator + 23 dash + 1 category assertion |
| 15 | M8 `_is_dash` widened to the four excluded signs | mutant | **1 failed** — the category assertion |
| 16 | mutant liveness / restoration | assertions in the runner + `git -C copy status` | each mutation asserted present before the run; copy clean after; pristine rewritten |
| 17 | decimal-hole probe | direct calls | `"0.2 fs".endswith("2 fs")` **True**; `_bounded_left("0.","2 fs")` **False**; old rule **True**; `"0.42 fs".endswith("4.2 fs")` **False** |
| 18 | digit-restriction probes | direct calls | `("0.","three")` True; `("0.","fs")` True; `("7.","three")` True; `("1. ","three")` True; `("page.","2 fs")` True; `("1,","234 fs")` False |
| 19 | dash population | `unicodedata` sweep | **27 `Pd` + U+2212 = 28** — "twenty-eight" holds |
| 20 | three rows naming the caller | `docs/functional-specification.md:5488-5490` | leading digit / number word prefixed / any dash character, doubled, or non-breaking — all three credit `test_a_marker_sits_beside_the_value_it_names` |
| 21 | two-round mutation | `docs/functional-specification.md:5497` | `gates 10, 11` |
| 22 | universal claim | `docs/functional-specification.md:5531-5534` | "not every round, and one found nothing wrong with the guard's logic at all" |
| 23 | arithmetic of gate 13's finding | published 36/76 against measured 30/70 | **+6 and +6 — published six long, not six short** |
| 24 | static scan | added lines of `78bedaa`, `git show HEAD -U0` for secrets / `os.system` / `shell=True` / `eval(` / `exec(` / `pickle` / `subprocess` | no hits in code; the matches are the three gate reports quoting the scan |
| 25 | copy restored | `git -C ~/.hermes/cache/scratch/gate15-copy status --porcelain` | empty |

## Blocking finding

### B1 — the direction of the six

The message's summary of gate 13's finding says:

> two figures published from a measurement taken before the decimal rule existed,
> each six short

Gate 13's finding was that the previous message named **36** for the deleted
closed-dash rule and **76** for the narrowed `_is_dash`. The counts this commit
measures and publishes are **30** and **70**. The published figures were six
*above* the counts they named:

| Named mutation | Published then | Measured now | Difference |
|---|---|---|---|
| closed-dash rule deleted | 36 | **30** | +6 |
| `_is_dash` narrowed to five forms | 76 | **70** | +6 |

So the corrected counts are each six *short of* the published ones; the published
figures are six *long*. "each six short" says the reverse. It is one word in a
message that cannot be amended after the push, and it is a sentence about a
measurement in the commit whose subject is sentences about measurements. That is
the same class as gate 13's B1 and gate 14's B1, both of which blocked.

Fix, verified by the arithmetic above: **`each six short` → `each six long`**
(or "each six too high"). No code change, no test change.

## The three questions

### 1. The two corrected sites, and the message as a whole

**Both sites are now true.**

- The decimal example (message; `tests:109-116`) is the shape that exists:
  `"0.2 fs".endswith("2 fs")` is True, the pre-decimal rule returns True for
  prefix `"0."`, the current rule False. `"0.42 fs"` does not end with
  `"4.2 fs"`, so the point-free explanation of why the earlier rounds missed it
  is true.
- The digit-restriction sentence (`tests:708-717`) now says "a word glued
  straight onto a digit and a point". That is exactly the difference between the
  digit-only rule and the widened one: `("0.","three")` and `("7.","three")` are
  True today, would be False widened; `("1. ","three")` is True either way
  because the space is still in the prefix. The wording no longer says "number
  word" or "`0.`".

A line-by-line read of the message found no other false claim. Checked true:
`7,047 passed` (gate 12's historical baseline and mutant), "three rows named
that caller" (row 20), "twenty-eight" (row 19), "narrowing to the six was
green" (gate 12's 70-case guard, and gate 13 row 17), "the figure dash …
killed the last list" (U+2012 is `Pd`, absent from the six-string list),
"gates 10, 11" (row 21), "not every round" (row 22), the spaced-range sentence
(§4.54:5589-5590), the three-row table claim, "no canonical section carries a
marker", "201 tests", "7179 passed, 3 skipped, 2 deselected", and the CLAUDE.md
exception.

The one remaining false statement is B1, and it is in the message only — the
docstring does not repeat the "six short" claim.

### 2. The eight mutant figures after the amend

**All eight still hold, exactly, and the docstring edit changed none of them.**
Rows 8-16. The guard file's code is byte-identical to `6c07b39`; the amend
changed two docstrings and added the gate-14 report. Each mutation was asserted
live before its run and the copy was restored afterwards.

The red sets confirm the attribution rather than the integer:

- **30** is the closed-dash block deleted *or* the digit-initial exemption
  restored. The two sites are different but redden the same set, because both
  stop the rule on the same digit-initial shapes: 29 dash cases plus the one
  documented false red.
- **36** is both rules deleted: 29 dash + 3 longer-token + 3 digit-and-point +
  1 false red, as the message says.
- **70** is five forms; **76** is three forms. The extra six in 76 are the four
  separator-parametrized and two closed-dash cases for the two extra code points
  (U+2011, U+2212) that the five-form body still reads.
- **1** is the category assertion, whichever of the four excluded signs is added.

I did not find a third wrong figure among the eight.

### 3. Anything in the fifteen-commit range that blocks the push

**Yes: B1 above, and it is the only item.** It is in the last commit's message,
so the fix is a message amend, not a code change.

The earlier fourteen commits carry no unpushed blocker that this gate can see:
the range has no `api/` or `frontend/` change, the static scan is clean, the
suite is green at HEAD, and the gate 12/13/14 findings recorded in the committed
reports are either closed by later commits or already recorded as non-blocking.
The earlier gates' remaining notes (the one-sided decimal condition, the
unpinned `stem and` guards, the `docs/thresholds.md` process point, the
test-count enumeration) are unchanged and none of them is a false claim or a
live hole.

## Non-blocking

- **N1** "The rule now has cases, one per branch" still lists five items for a
  four-branch decision, and the list omits the decimal branch while naming the
  documented false red (a cost, not a branch). The sentence is immediately
  followed by the decimal paragraph, which softens it; gate 13's N4 stands.
- **N2** The "measurement taken before the decimal rule existed" half of B1's
  sentence is gate 13's "likeliest history", presented as fact. The arithmetic
  is certain; the history is an inference. If the amend is being made anyway,
  "the two figures were each six long" is both shorter and checkable.
- **N3** "narrowing the function to the six" is six *forms* covering five code
  points; gate 12/13/14 read it that way and the figure is right.
- **N4** "which no document writes" (`tests:715-717`) is true of marker/value
  pairs — the check only sees a spelling that follows a marker — but the repo
  does write digit-point-letter strings such as `6.x` and `v2.x` in prose. Not
  a false claim about the guard's reach; worth a qualifier if the sentence is
  touched again.
- **N5** §4.54:5524's "which outnumbered the code holes and outlasted them"
  remains an unverifiable count in a paragraph that disclaims such counts.
  Unchanged from gates 13 and 14; not blocking.

## Static scan

Added lines across `78bedaa`: no secrets, no `os.system`, no `shell=True`, no
`eval(`/`exec(`, no `pickle`, no `subprocess` in any code line. The matches are
the three gate reports in this commit quoting earlier scans. No production code
is touched anywhere in the fifteen-commit range.

## State

- `origin/main..HEAD` = 15 commits, **unpushed**; HEAD `78bedaa`.
- Working tree clean apart from this file (untracked; the commit under review is
  unchanged by this gate).
- Guard 201/201; suite 7179/3/2; amend delta confined to the gate-14 report and
  two docstrings.
- Copy at `~/.hermes/cache/scratch/gate15-copy`, clean after the last mutant; the
  runner is `~/.hermes/cache/scratch/gate15_mutants.py`.
- Verdict: **REJECTED** on one word in the message. The two corrected sites are
  right, eight of eight figures hold, and the code is untouched. Amend "six
  short" to "six long", and the range pushes.
