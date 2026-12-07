# QA gate (third) — discovery write side (§4.52)

**Range:** `origin/main..HEAD` — `c7ab62b` (the amended fix) and `d81f63d` (the two gate
reports). Tree clean at gate start; `origin/main` = `784dcaa`.
**Gate run:** 2026-12-05, read-only over committed state. No `stash`/`checkout`/`restore`/
`reset`/`clean`/`worktree` was run. The pre-fix probe and the import probe were built from
`git archive` copies under `~/.hermes/cache/scratch/gate3/`, outside the repo. The only file
this gate writes is this report.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — code APPROVED and unchanged across three readings; two published
claims in the paragraph added this round are false. The gate-2 finding itself is fixed
and independently reproduced.

Range: origin/main..HEAD — c7ab62b + d81f63d.
Suites: backend 6971 passed / 3 skipped / 2 deselected (251.89s);
        frontend 437 passed / 56 files (7.27s); eslint src --quiet exit 0.
        All three exactly as published.
Code drift since gate 2: none. `git diff --name-status backup-gate38 HEAD` = the two gate
       reports + docs/functional-specification.md; api/ and tests/ byte-identical.
       `git diff dd533a6 HEAD -- api/` is empty (only the test file moved, gate 1's F1).

Verified, and fixed where they were wrong:
  - Gate 2's B1 is closed. In a copy of 784dcaa with HEAD's test file and
    `_ABSENT_STATUSES` declared (without it the module does not import — measured:
    1 collection error, 0 collected), the file gives 21 failed / 6 passed. The six are
    the five true-positive guards plus the membership pin, as both places now say.
  - The fixed point holds: the 27-test claim parses, is parametrised as
    `test_discovery_writes_what_it_measured.py-27`, and the guard collects 20 (self-claim
    19 at 784dcaa -> 20 now). 20 passed.
  - "The probe figures are guarded by nothing" is true, and the gap is carried at
    TODO.md:580, present at 784dcaa and unchanged by this batch.
  - The message tally is exact: the thirteen most recent gate files to gate 1 on this
    section hold 11 REJECTED and 2 APPROVED, and all eleven rejection reports say the
    code was approved / documentation only.

Two sentences to fix, then re-gate. Do not take up any pending spec.

B1. §4.52 (docs/functional-specification.md:5189-5190): "three consecutive gates on this
    section found a sentence that was true of an earlier version of the file."
    One did. Two gate files on §4.52 exist before this one; gate 1 found a table row with
    no case (false of the 24-case file too — the SSRF case is what gate 1 added), a wrong
    citation, and a false claim about excel_generator.py; gate 2 found the 19-of-24 figure
    carried onto the 27-case file. Counting this gate does not help: nothing it found is
    "true of an earlier version of the file". Either say "the gate before this one", or
    name gate 2's finding.

B2. §4.52:5183-5185: "its docstring says so of exactly these forms, 'N cases' and 'N red'."
    tests/test_spec_test_counts_are_real.py:30-33 names three: "N cases", "N red", line
    ranges. "Exactly these forms" is an enumeration short by one — the same shape as gate
    2's "exactly the five true-positive guards", which had six. Drop "exactly" or add
    "and line ranges".

Non-blocking: O1-O3 below. The shipped behaviour is correct on every point this gate was
asked to attack, and has not changed since the first reading.
```

---

## Evidence (every row from a command run in this gate)

| Check | Command | Result |
|---|---|---|
| Range / tree | `git status --short`, `git log --oneline origin/main..HEAD` | clean; `c7ab62b`, `d81f63d`; `origin/main` = `784dcaa` |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6971 passed, 3 skipped, 2 deselected** in 251.89s — matches |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed / 56 files** in 7.27s — matches; no frontend file in the range |
| Lint gate | `npx eslint src --ext .js,.jsx --quiet` | exit 0 — matches |
| Code drift vs gate 2 | `git diff --name-status backup-gate38 HEAD` | `A` gate2 report, `M` functional-specification.md — **no `api/`, no `tests/`** |
| Code drift vs gate 1 | `git diff --stat dd533a6 HEAD -- api/ tests/` | only `tests/test_discovery_writes_what_it_measured.py` (+84/−5); `api/` empty |
| Pre-fix probe | `git archive 784dcaa \| tar -x` into `$S/pre`; HEAD's test file copied in; `_ABSENT_STATUSES = frozenset({404, 410})` appended; focused run | **21 failed, 6 passed** in 4.43s — the published figure, independently reproduced |
| The six survivors | same run, `-rA` | `test_a_parsed_200_is_found`; `test_the_server_saying_it_does_not_exist_is_a_finding[404]`, `[410]`; `test_the_absence_set_is_exactly_the_two_statuses_that_assert_absence`; `test_a_parsed_sitemap_is_found`; `test_reached_and_absent_is_a_finding` — five guards + the membership pin |
| Probe integrity | `diff <(git show 784dcaa:api/crawler/robots.py) $S/pre/api/crawler/robots.py` | the only difference is the appended constant (244a245,249) |
| Import without the constant | `$S/pre2` = same copy, constant stripped; `--collect-only` | **1 error, 0 tests collected** — "without which the module will not import" is true |
| The pin is literal | `tests/test_discovery_writes_what_it_measured.py:163` | `assert _ABSENT_STATUSES == frozenset({404, 410})` — it passes only because the probe declares exactly that |
| Case count / split | `pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | **27 collected**: 14 robots, 4 sitemap, 6 cross-layer, 2 never-started, 1 AST = 27 |
| Guard's fixed point | `pytest tests/test_spec_test_counts_are_real.py -q`; `--collect-only` | **20 collected, 20 passed**; param ids include `test_discovery_writes_what_it_measured.py-27` |
| Self-claim history | `git show 784dcaa:docs/functional-specification.md \| grep test_spec_test_counts_are_real.py` vs HEAD | `(19 tests)` at 784dcaa → `(20 tests)` at HEAD |
| Claims parsed | regex from the guard applied to the spec | 17 live parametrised claims + 3 non-parametrised tests = 20 collected; the 27-claim is one of them |
| Gate tally | `grep -m1 -oE "VERDICT: *[A-Z]+"` over the 13 most recent gate files to gate 1 on this section | **11 REJECTED, 2 APPROVED** (approvals: robots-cap gate 32, panel-discovery gate 4) — matches `d81f63d` |
| "None on shipped code" | verdict blocks of the 11 rejections | every one says code APPROVED / documentation only / nothing in `api/` — true |
| TODO pointer | `git show 784dcaa:TODO.md \| grep -n "other published integers"`; HEAD | line 580 in both — the gap is carried by an item this batch did not have to add |
| The docstring's own list | `tests/test_spec_test_counts_are_real.py:30-33` | "does not extend to ... 'N cases', 'N red', line ranges" — **three** forms |
| Gate 1's findings | `docs/cycles/2026-12-05_discovery-write-side-qa-gate.md` | F1 uncovered row, F2 wrong file:line, F3 Excel claim — none "true of an earlier version of the file" |
| Gate 2's finding | `docs/cycles/2026-12-05_discovery-write-side-gate2-qa-gate.md` | B1: the 24-case file's 19/5 carried onto the 27-case file — the one instance |
| Gate files on §4.52 | `ls docs/cycles \| grep -i discovery` | two, both 2026-12-05, plus four panel-discovery files on §4.51 |
| Seam B | `./venv/bin/python tests/tools/measure_seams.py` | `B - queue and budget setup 26 10 23 3` — matches |
| Seam offset | `git diff --numstat 784dcaa c7ab62b -- api/crawler/engine.py` | 44 / 12 = **+32 net**, matching "the 32 lines added above seam B's cut" |
| Static scan (added lines) | `git show c7ab62b -- api/ tests/ \| grep '^+' \| grep -Ei 'api[_-]?key\|secret\|token\|password\|os.system\|shell=True\|eval(\|exec(\|pickle\|f"SELECT'` | no matches |

---

## What this gate attacked

### 1. Gate 2's blocking finding (PASS, reproduced from nothing)

The claim now appears in both places in the same shape: §4.52:5162-5164 — "Against the
pre-fix tree — `origin/main` with `_ABSENT_STATUSES` declared, without which the module will
not import — the file fails **21 of its 27 cases and passes 6**" — and `c7ab62b`'s message —
"the file fails 21 of its 27 tests and passes 6".

Reproduced without reading either: a `git archive` of `784dcaa`, HEAD's test file, and the
constant appended at the end of `robots.py` (verified by `diff` to be the only change) gives
exactly 21 failed / 6 passed. The six are the five guards plus the membership pin; the pin
asserts `_ABSENT_STATUSES == frozenset({404, 410})` and therefore passes because the probe
declared that value, which is what the sentence says. The import caveat is real: with the
constant absent, collection stops with one error and zero tests, so the pre-fix tree "fails
21 of 27" only in the sense the paragraph states.

The 27-case inventory also partitions: 14 + 4 + 6 + 2 + 1 = 27, measured by collection.

### 2. The fixed point behind the `(27 tests)` form (PASS)

`tests/test_spec_test_counts_are_real.py` collects **20** and passes 20; one of its
parametrised ids is `test_discovery_writes_what_it_measured.py-27`, so the §4.52 count is
genuinely re-measured rather than merely published in a nearby format. The document's
self-claim for the guard moved `(19 tests)` → `(20 tests)` in this batch, which is the
arithmetic the module docstring predicts: one claim added, one collected case added. Nothing
else in the document broke — all 20 claims match what pytest collects.

The format sentence is slightly self-undermining (O3): the literal string `tests/<name>.py`
in it does not match the regex, which needs a real file name; the document's actual claim
does. No count depends on the placeholder.

### 3. "Guarded by nothing", and the TODO pointer (PASS)

Nothing in the suite re-runs the pre-fix probe, and the guard's pattern cannot match "fails
21 of its 27 cases" — it requires `tests/<file>.py` within 40 characters of `N tests`, and
the probe sentence has neither. The gap is carried at `TODO.md:580`, an item present at
`784dcaa` and untouched here: "The functional specification's other published integers are
unchecked ... 'N cases', 'N red' mutation counts, and line ranges, none of which any test
reads." The probe figure is an "N cases" claim, so the pointer lands.

### 4. The commit messages, read as published claims (one wrong)

`d81f63d`'s tally reproduces exactly over the window it names — thirteen files, eleven
REJECTED, two APPROVED — and the claim that no rejection was ever on shipped code holds in
all eleven verdict blocks. Its statement that "the batch they approved is the code in the
commit below this one, unchanged" is true: `backup-gate38..HEAD` moves two documents only.

`c7ab62b`'s figures all reproduce: 27 tests with the 14/4/6/2/1 split, 21/6 pre-fix,
6971/3/2 backend, 437/56 frontend, lint exit 0, seam B 26/10/23/3, +32 net above the cut,
and the guard collecting 20.

Two new sentences are false, both B1/B2 above, both in the paragraph this round added.

---

## Findings

### Blocking

**B1 — "three consecutive gates on this section found a sentence that was true of an earlier
version of the file" (§4.52:5189-5190) counts three where the record shows one.**

Two gate files on §4.52 exist before this one, both committed and both readable:

- gate 1 (`2026-12-05_discovery-write-side-qa-gate.md`): F1 the SSRF table row had no case —
  a sentence that was false of the file *as shipped*, and of the 24-case version too, since
  the SSRF cases are what gate 1 added; F2 a wrong `file:line`; F3 a false claim about
  `excel_generator.py`. None is a sentence true of an earlier version of the file.
- gate 2 (`...-gate2-qa-gate.md`): B1 — the 19-of-24 figure measured on the 24-case file and
  carried onto the 27-case one. This is the one instance.

Including this gate does not supply the other two: nothing found here is of that shape. The
sentence was also written before this gate ran, so as published it asserts a finding that had
not happened. "The gate before this one found …" is true; if the intent was to name the
class rather than count instances, name gate 2's figure.

**B2 — "its docstring says so of exactly these forms, 'N cases' and 'N red'" (§4.52:5183-5185)
is an enumeration short by one, with the word "exactly" on it.**

`tests/test_spec_test_counts_are_real.py:30-33` says the check "does not extend to the
document's other integers — 'N cases', 'N red', line ranges — which nothing here reads."
Three forms, not two. The substance survives (the probe figure is an "N cases" figure and is
unguarded), but the sentence states the docstring's scope as a closed pair.

This is the same construction gate 2 rejected: "passes exactly the five true-positive guards"
was wrong because there were six. A closed enumeration that is one short is the recurring
failure this paragraph exists to record, and it is in the paragraph's own text.

### Non-blocking

- **O1.** `d81f63d`: "The recurring failure is a sentence narrower or wider than what it
  describes ... recorded in LEARNINGS.md under the 2026-12-05 entry." The entry records two
  concrete findings — an uncovered row in the six-row table, and a tautology dressed as a
  guard — and its pattern line is P1 plus "fixing every display of a value is not the same as
  fixing the value". It does not state the narrower/wider lesson. Either quote what the entry
  says or drop "recorded in".
- **O2.** `d81f63d`: "the paragraph next to it claimed the 27-case figure was guarded by
  `tests/test_spec_test_counts_are_real.py`." No committed revision of that paragraph says
  that. At `dd533a6` and at `1eef608` (gate 2's tree) it says the opposite: "A test count is
  not published here, for the reason given in 4.51." If the claim describes an uncommitted
  draft — which "found here rather than by a gate" suggests — the message should say so,
  because a reader who checks will find the opposite sentence and no way to tell.
- **O3.** §4.52:5181-5182: "published in the form `tests/<name>.py` (27 tests)". The
  placeholder form is not what the guard matches; the document's actual claim is. Cosmetic,
  but it is a sentence about a pattern, in a paragraph about patterns.

---

## State

- The code is correct on every point, unchanged since the first reading (`dd533a6..HEAD`
  moves only the test file; `backup-gate38..HEAD` moves only documents), and all three suites
  reproduce their published figures.
- Gate 2's B1 is closed by a figure this gate reproduced from an archive, not by re-reading
  it, and the fixed point it exposed (27 parsed, guard 20) holds.
- Two sentences added this round are false: a three-gate count that the gate record does not
  support, and an "exactly" enumeration of the guard's docstring that omits its third form.
  Under the standing precedent for this class — code approved, prose rejected — the verdict
  is **REJECTED**.
- Working tree untouched apart from this report; every probe ran in
  `~/.hermes/cache/scratch/gate3/`.
