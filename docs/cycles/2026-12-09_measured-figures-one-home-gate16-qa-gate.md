# QA gate 16 — one home per measured figure (`d952a85` only, the fifth amend)

Independent verification of the sixteenth pass. Scope, per instruction:
**the last commit of `origin/main..HEAD` only** — `d952a859c846c660e7cd6c4afe0fc56f08a43a9a`,
the commit gate 15 reviewed as `78bedaa`, amended once more. Confirmation only:
gate 15 found one blocking defect, one word in the commit message, and this pass
answers whether that word is now right and whether committing gate 15's own
report introduced anything. Earlier commits were read only where a claim in the
last one depends on them.

The working tree was not mutated. Every mutant ran in a copy built with
`git ls-files -z | xargs -0 tar` into `~/.hermes/cache/scratch/gate16-copy`,
`git init`-ed there, with the guard file restored and `git status` empty after
the last mutant. The real tree's guard file was never edited.

---

## Verdict (paste into Claude Code)

```
VERDICT: APPROVED — d952a85, sixteenth pass. Push the fifteen commits.

The one word is right. "each six too high" is true of both figures: 36 - 30 = +6
and 76 - 70 = +6, so the published counts were above the measured ones, not
below. It is one of the two words gate 15 offered. The sentence now reads true
in the direction that was wrong.

Committing the gate-15 report introduced nothing. The commit's tree differs from
78bedaa by exactly one added file, docs/cycles/...gate15-qa-gate.md, and the
message by exactly one line. docs/cycles/ is exempt from the only repo-wide scan
(test_no_governed_file_states_a_superseded_value) in BOTH declarations, and the
exemption is load-bearing rather than incidental: the committed reports do quote
superseded spellings -- "22.7 s", "six tests here depend", "reddened six tests
before" -- so without the exemption the suite would redden. With it, an
independent re-implementation of the scan over every tracked .md/.py/.yml/.yaml
returns 0 non-exempt hits, and the suite is green.

Nothing else in the range blocks. Verified, not taken on the claim:
  tree diff        78bedaa..d952a85 = A docs/cycles/...gate15-qa-gate.md, nothing else
  message diff     one line: line 43 "short," -> "too high,"
  eight figures    all eight re-measured against this tree in a fresh copy:
                   46 / 30 / 6 / 36 / 30 / 76 / 70 / 1 — exact
  guard            201 collected, 201 passed
  suite            7179 passed, 3 skipped, 2 deselected (266.46s)
  frontend         437 passed, 56 files
  scope            no api/ or frontend/ change anywhere in the fifteen commits
  static scan      added lines: two hits, `import subprocess` and
                   `subprocess.run(["git","ls-files"])` in the guard file

Non-blocking only: gate 15's N2 still stands (the "measurement taken before the
decimal rule existed" half is a likeliest-history inference stated as fact; the
arithmetic beside it is certain), and gate 15's N1 (the "one per branch" list).

Do not implement the next pending item until its own micro-spec is approved.
```

---

## What was gated

| Item | Value |
|---|---|
| Range | `origin/main..HEAD`, 15 commits; **gated: `d952a85` only** |
| Supersedes | `78bedaa025406a23767bf173aa48b9637e66765b` (gate 15's HEAD), still present as an object |
| Amend delta | `78bedaa..d952a85` = **one file added** (`docs/cycles/…gate15-qa-gate.md`, +230) and **one message line changed** |
| Commit diff vs parent | `8532dfb..d952a85` = 7 files, +1364/−18 (CLAUDE.md, four gate reports, spec §4.54, guard file) |
| Subject | `fix(measurements): the rule that decides every comparison had no test` |
| Working tree | clean before; unchanged during; this file is the only addition |
| Production code | none: `git diff --stat origin/main..HEAD -- api frontend` is empty |
| Reports committed | 15 of 15 for this item, `git ls-files docs/cycles/ \| grep -c measured-figures` = 15 |

## Evidence

Every row is a command run in this gate.

| # | Check | Command | Result |
|---|---|---|---|
| 1 | tree clean | `git status --porcelain` | empty |
| 2 | range size | `git log --oneline origin/main..HEAD \| wc -l` | **15** |
| 3 | pre-amend object exists | `git cat-file -t 78bedaa` | `commit` |
| 4 | tree delta of the amend | `git diff --name-status 78bedaa HEAD` | **A docs/cycles/…gate15-qa-gate.md** — one line, nothing else |
| 5 | message delta of the amend | `diff <(git log -1 --format=%B 78bedaa) <(git log -1 --format=%B HEAD)` | one changed line: `short,` → `too high,` |
| 6 | no code moved by the amend | `git diff 78bedaa HEAD -- api frontend tests CLAUDE.md docs/measurements docs/functional-specification.md` | **empty** |
| 7 | the arithmetic | published 36/76 against measured 30/70 | **+6 and +6 — published six too high** |
| 8 | guard baseline | `pytest tests/test_measured_figures_have_one_home.py -q` in the copy | **201 passed** in 2.27s |
| 9 | guard collection | `pytest --collect-only` at HEAD | **201 tests collected** |
| 10 | repo suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider -q --tb=short` | **7179 passed, 3 skipped, 2 deselected, 22 warnings in 266.46s** |
| 11 | frontend | `cd frontend && npx vitest run` | **437 passed, 56 files**, 7.66s |
| 12 | M1 `_bounded_left` → `return True` | mutant in the copy | **46 failed** |
| 13 | M2 closed-dash block deleted | mutant | **30 failed** |
| 14 | M3 decimal block deleted | mutant | **6 failed** |
| 15 | M4 both blocks deleted | mutant | **36 failed** |
| 16 | M5 digit-initial exemption restored | mutant | **30 failed** |
| 17 | M6 `_is_dash` = three forms | mutant | **76 failed** |
| 18 | M7 `_is_dash` = five forms | mutant | **70 failed** |
| 19 | M8 `_is_dash` widened to the four excluded signs | mutant | **1 failed** |
| 20 | mutant liveness / restore | assertion in the runner + `git -C copy status --porcelain` | each mutation asserted present (or the deleted block asserted absent) before its run; copy **clean** after |
| 21 | dash population | `unicodedata` sweep | **27 `Pd` + U+2212 = 28** — "twenty-eight" holds |
| 22 | the three rows naming the caller | `docs/functional-specification.md:5488-5490` | leading digit / number word prefixed / any dash character — all three credit `test_a_marker_sits_beside_the_value_it_names` |
| 23 | `docs/cycles/` exempt, both declarations | `exempt:` in `4.53-…yml` and `4.54-…yml` | `- docs/cycles/          # external QA gate reports, quoted verbatim` in **both** |
| 24 | exemption is load-bearing | `grep` the reports for declared superseded spellings | **hits**: `22.7 s`, `six tests here depend`, `reddened six tests before` — the reports are exactly what the exemption exists for |
| 25 | independent scan, non-exempt hits | re-implemented `_governed_files` + squashed/casefolded match over both declarations | **0 hits in each** |
| 26 | the only other text scan is spec-scoped | `grep -n "read_text\|SPEC =" tests/test_spec_test_counts_are_real.py` | reads `docs/functional-specification.md` only — reports are invisible to it |
| 27 | spaced-range sentence present | `grep "written with spaces" docs/functional-specification.md` | §4.54:5589-5590 |
| 28 | "gates 10, 11" row | `git log -S "gates 10, 11"` | added by `d952a85`; row +/−2 now credits two rounds |
| 29 | universal claim qualified | §4.54:5531-5534 | "not every round, and one found nothing wrong with the guard's logic at all" |
| 30 | `docs/thresholds.md` change in range | `git diff origin/main..HEAD -- docs/thresholds.md` | **+1/−1**, a `M:image-head/production-default-s` marker only — the CLAUDE.md exception added in this same commit legalises exactly that |
| 31 | static scan, added lines of the range | `git diff origin/main..HEAD -U0 -- '*.py' '*.js' '*.jsx' '*.sh' '*.yml' '*.yaml'` for secrets / `os.system` / `shell=True` / `eval(` / `exec(` / `pickle` / `subprocess` | **two hits**, both benign: `import subprocess` and `subprocess.run(["git", "ls-files"])` in the guard file |
| 32 | scope | `git diff --name-only origin/main..HEAD -- api frontend docs/issue-codes.md tests/test_architecture_constraints.py` | **empty** |
| 33 | copy restored | `git -C ~/.hermes/cache/scratch/gate16-copy status --porcelain` | empty |

## The three questions

### 1. Is the word right, and does the sentence now read true?

**Yes.**

Gate 13 measured the two mutations this commit's message names and found the
published figures were the wrong *mutation's* counts:

| Named mutation | Published then | Measured at HEAD | Signed difference |
|---|---|---|---|
| closed-dash rule deleted | 36 | **30** | **+6** |
| `_is_dash` narrowed | 76 | **70** | **+6** |

Both published values sit above the measured ones. "each six short" said the
opposite; "each six too high" says what the arithmetic says, and it is one of the
two words gate 15 offered (`long`, or `too high`). Rows 12-19 above re-measure
all eight counts in the message against this tree, and each is exact, so the
sentence's comparison is being made against the numbers the code actually
produces rather than a carried-over list.

### 2. Did committing the gate-15 report introduce anything?

**No, and the exemption it relies on is real.**

Three separate ways a newly tracked `.md` under `docs/cycles/` could have reddened
the suite, each checked:

1. **The repo-wide superseded-value scan.** It is the only check in the repo that
   reads every tracked text file. `docs/cycles/` appears in the `exempt:` list of
   **both** declarations (row 23), and `_governed_files` drops a path whose prefix
   matches. This is not a loophole papering over a clean file: the committed
   reports *do* quote superseded spellings (row 24), so the exemption is doing the
   work and is the reason they are allowed to. An independent re-implementation of
   the scan over both declarations returns zero non-exempt hits (row 25).
2. **The test-count check.** `tests/test_spec_test_counts_are_real.py` reads
   `docs/functional-specification.md` and nothing else (row 26), so the reports'
   "201 passed" / "7179 passed" lines are outside its scope by construction.
3. **The suite itself.** 7179 passed, 3 skipped, 2 deselected (row 10) — the same
   figure the message publishes, with the report committed and tracked.

The report is also a historical record of a state that no longer exists
(`78bedaa`, verdict REJECTED). That is what a gate report is; it is accurate
about the commit it gated, and the amend it asked for is the one under review
here.

### 3. Does anything in the fifteen commits block the push?

**No.**

- The code the last commit ships is byte-identical to the tree gate 15 measured
  (row 6), and all eight counts reproduced (rows 12-19) in a fresh copy.
- No production code is touched anywhere in the range (row 32), so the frontend,
  auth matrix, issue-code parity and endpoint-coverage guards have nothing to
  disagree with; the frontend suite is green anyway (row 11).
- The one `docs/thresholds.md` edit in the range is a marker, not a value, and
  the CLAUDE.md exception added in this commit covers precisely that write (row
  30), which closes gate 13's N7 process point rather than reopening it.
- The remaining prose corrections gate 13 and 14 asked for are present: the
  spaced-range limitation (§4.54:5589), the two-round attribution (row 28), and
  the qualified universal claim (row 29).
- Static scan clean (row 31); the range is unpushed and contains nothing but this
  item's fix, its reports and its documentation.

## Non-blocking

- **N1** Gate 15's N2 stands. "two figures published from a measurement taken
  before the decimal rule existed" presents gate 13's "likeliest history" as
  fact. The arithmetic ("each six too high") is certain whether or not that
  history is; the clause is an inference. If the sentence is ever touched again,
  "the two figures were each six long" is shorter and checkable.
- **N2** Gate 15's N1 stands. "The rule now has cases, one per branch" lists five
  items for a four-branch decision and includes the documented false red, which
  is a cost rather than a branch. The decimal paragraph immediately below
  softens it.
- **N3** The committed gate-15 report names `78bedaa` as HEAD throughout. That is
  correct for the run it records; a reader arriving after this push should read
  it as history, not as a description of `main`.
- **N4** `TODO.md`'s adjacent count moved from 47 to 48 with the new §4.54 item.
  No test reads that count; noting it only because it is a number.

## Static scan

Added lines across the whole range: no secrets, no `os.system`, no `shell=True`,
no `eval(`/`exec(`, no `pickle`. `subprocess` appears twice, both in the guard
file's `_governed_files`, where it shells `git ls-files` to enumerate tracked
files — the intended mechanism, not an escape.

## State

- `origin/main..HEAD` = 15 commits, **unpushed**; HEAD `d952a85`.
- Working tree clean apart from this file, which is the only addition.
- Guard 201/201; suite 7179/3/2; frontend 437/56; amend delta one file and one
  message line.
- Copy at `~/.hermes/cache/scratch/gate16-copy`, clean after the last mutant; the
  runner is `~/.hermes/cache/scratch/gate16_mutants.py`.
- Verdict: **APPROVED**. Nothing blocks the push.
