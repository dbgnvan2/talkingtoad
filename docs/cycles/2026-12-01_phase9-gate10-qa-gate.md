# Phase 9 gate 10 — independent QA gate (2026-12-01)

**VERDICT: REJECTED**

Range reviewed: `origin/main..HEAD` = one commit, `5a67617`
("docs: the F2 overclaim had a second home, which is this batch's own lesson").
Working tree was clean before and after; every mutation was run in a
`git archive` copy at `/Users/davemini/.hermes/cache/scratch/tt-gate10`, never
in the repo.

---

## Paste-ready block for Claude Code

> **Gate 10: REJECTED.** One commit, `5a67617`; five files, no production code.
> The five corrections it advertises are individually true (evidence below):
> PLAN-V4.0's sentence matches the `ast.Attribute` walk and names the
> `getattr`/`__dict__` blind spot; the harness docstring's restore claim holds
> (sha256 identical before/after); §4.47's M7 referent is right; the parity
> floor's new message is accurate for both failure causes; TODO is 26 = 26 with
> exactly O1/O5/O6 removed and O2/O3/O4 retained.
>
> **Blocking: the F2 overclaim still has two homes.**
>
> 1. `tests/test_robots_bom_and_groups.py:401-403` still says
>    *"so a fifth cannot appear without a test saying so."* A new module that
>    reads `getattr(data, "raw_text")` leaves
>    `test_the_consumer_list_is_complete` green (measured: 1 passed); a module
>    with ordinary `data.raw_text` fails as designed (`appeared: …`). The same
>    is true of `data.__dict__["raw_text"]`.
> 2. `LEARNINGS.md:333` still says *"compared against a recorded set so a fifth
>    reader cannot appear silently."* Same false universal.
>
> Fix both as prose, mirroring the corrected §4.47: a new consumer *module*
> written the ordinary way is caught; `getattr`/`vars`/`__dict__` readers are
> invisible to the walk and are BOM-safe because `RobotsData.__init__` holds the
> invariant. No production code and no test logic need to change. Re-gate after.
>
> Do not implement the next pending spec until this is approved.

---

## Evidence (all commands run in this gate)

| Check | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | 1 commit: `5a67617 docs: the F2 overclaim had a second home…` |
| Changed files | `git diff --name-only origin/main..HEAD` | `PLAN-V4.0.md`, `TODO.md`, `docs/functional-specification.md`, `tests/test_mutation_table_matches_the_harness.py`, `tests/tools/mutate_robots_bom.py`; no `api/`, no `frontend/src/` |
| Working tree | `git status --porcelain` before / after | empty before; empty after (this gate file is the only new file) |
| Full suite | `./venv/bin/python -m pytest tests/ -q --strict-markers -p no:cacheprovider --tb=short` | `6606 passed, 3 skipped, 2 deselected, 22 warnings in 284.60s`; exit 0 |
| Frontend | `cd frontend && npx vitest run` | `Test Files 55 passed (55)`; `Tests 427 passed (427)`; exit 0 |
| Parity file count | `pytest tests/test_mutation_table_matches_the_harness.py --collect-only -q` | `12 tests collected` |
| Mutation harness | scratch `git archive HEAD`; `./venv/bin/python tests/tools/mutate_robots_bom.py` | M6=8, M7=2, M8=18, M9=11, M10=2, M11=2; exit 0 |
| Restore proof | `shasum -a 256 api/crawler/robots.py` before/after in scratch | `785bac44…b951ee` identical both times |
| V4 sentence, walk predicate | read `_modules_reading_raw_text` / `test_the_consumer_list_is_complete` | `isinstance(node, ast.Attribute) and node.attr == "raw_text"` — nothing else |
| V4 sentence, getattr | scratch module `getattr(data, "raw_text")` + the test | **1 passed** — invisible, as the sentence says |
| V4 sentence, `__dict__` | scratch module `data.__dict__["raw_text"]` + the test | **1 passed** — invisible |
| V4 sentence, control | scratch module `data.raw_text` + the test | **1 failed** — `appeared: ['api/services/_gate10_ordinary_reader.py']` |
| V4 reason vs type | `api/crawler/robots.py:25-70` | `RobotsData.__init__` strips a leading BOM with `removeprefix`; docstring states `raw_text` is clean by construction and no consumer needs to strip |
| §4.47 M7 referent | `docs/functional-specification.md:4253`, `4284-4291`; grep double-BOM in tests | M7 = "`lstrip` instead of `removeprefix`, both sites", count 2; only two double-BOM fixtures exist (`test_robots_bom_and_groups.py:163` and `:360`), exactly the two named tests |
| Floor message, removed row | scratch: delete the `M11` row from the spec, run the floor | fails with `parsed only 5 … Parsed ids: ['M6','M7','M8','M9','M10']` — names the legitimate-removal cause |
| Floor message, broken `_ROW` | scratch: replace `_ROW` with `^NEVERMATCH$`, run the floor | fails with `parsed only 0 … Parsed ids: []` — names the `_ROW` cause |
| TODO count | header vs `^- \[ \]` under `## Adjacent` | header `(26)`, 26 items |
| TODO G9 set | `git grep -n 'G9-O[0-9]' -- TODO.md` | only O2 (line 428), O3 (436), O4 (441); O1/O5/O6 absent from the diff |
| Static scan | added `*.py` lines vs secrets / `os.system` / `shell=True` / `eval` / `exec` / `pickle` / `subprocess` | 0 hits |
| F2 grep, whole repo | `git grep -n -E "cannot appear|appear unnoticed|appear silently|without a test saying|fifth consumer|fifth reader"` excluding `docs/cycles/` and `frontend/dist/` | corrected copies at `docs/functional-specification.md:4217` and `PLAN-V4.0.md:159`; **uncorrected copies at `tests/test_robots_bom_and_groups.py:403` and `LEARNINGS.md:333`** |

`docs/cycles/*.md` is not counted: those files quote the rejected claim as part
of the gate record, and §4.47 itself describes that directory as a cycle record,
not canonical. `LEARNINGS.md` is different — CLAUDE.md makes it the live review
checklist, and it is written in the present tense.

---

## Blocking findings

### B1 — the F2 claim survives in the test that implements the guard

`tests/test_robots_bom_and_groups.py:401-403`:

> ```python
> # Every module under api/ that reads `RobotsData.raw_text`. The point of
> # recording this is that the fourth consumer was missed twice by reading
> # the code, so a fifth cannot appear without a test saying so.
> _KNOWN_CONSUMERS = {
> ```

This is the sentence gate 5 rejected as F2, in the file whose behaviour it
describes. It is false in exactly the way the corrected §4.47 now admits.
Measured in the scratch archive:

- a new `api/services/_gate10_getattr_reader.py` containing
  `return getattr(data, "raw_text")` → `test_the_consumer_list_is_complete`
  **passes** (`1 passed`). A fifth reader appeared with no test saying so.
- a new `api/services/_gate10_dict_reader.py` containing
  `return data.__dict__["raw_text"]` → also **passes**.
- control: a new `api/services/_gate10_ordinary_reader.py` containing
  `return data.raw_text` → **fails**, `appeared:
  ['api/services/_gate10_ordinary_reader.py']`.

The corrected paragraph in `docs/functional-specification.md:4215-4223` and
the corrected V4 sentence at `PLAN-V4.0.md:159` both say this properly:
ordinary attribute access is caught, `getattr`/`vars`/`__dict__` are invisible,
and safety comes from construction rather than from the list. The comment above
`_KNOWN_CONSUMERS` did not receive the same correction.

**Why it blocks.** The commit's whole purpose is to remove the F2 overclaim
from its second home. Two files still carry the unqualified form, and one of
them is the test that the new sentence is about — a reader checking the claim
would land on the comment that contradicts it. This is the batch's own lesson
(a rule fixed in two places and not a third) recurring for the second time.

**Fix (prose only).** Add the qualifier to the comment, mirroring §4.47: a new
*module* written the ordinary way is caught; a `getattr`/`vars`/`__dict__`
reader is invisible to the walk but BOM-safe via `RobotsData.__init__`.

### B2 — the F2 claim survives in LEARNINGS.md

`LEARNINGS.md:333` (fix-log entry for 2026-11-30):

> …an AST walk listing every module that reads `raw_text`, compared against a
> recorded set so a fifth reader cannot appear silently…

Same false universal: a fifth module using `getattr`/`__dict__` does appear
silently, as measured under B1. The entry is a live document that CLAUDE.md
directs readers to before checker/fetch/scoring work, so the overclaim is not
confined to a historical cycle record.

**Fix (prose only).** Same qualification; or state plainly that the walk is a
notification for ordinary attribute access and the invariant lives in the type.

---

## Non-blocking observations

**N1 — the walk is module-granular, which the V4 word "readers" slightly
overstates.** `_KNOWN_CONSUMERS` is a set of module paths. A second
`data.raw_text` read added inside an existing consumer module (say, another
function in `api/services/ai_readiness.py`) changes no set entry, so even an
ordinary attribute read can appear unnoticed. The spec's word "consumer"
matches the module-level list and is accurate; the V4 sentence's "lists the
readers" invites the wider reading. Tightening "readers" to "modules that read
it" would close it. Safe either way because of the constructor invariant.

**N2 — "every exit path including a crash" is true for Python exceptions, not
for a hard kill.** The restore is in `finally` and the harness reads `original`
once (line 132) and writes it back on every exception path; measured
byte-identical (sha256). A SIGKILL/OOM kill cannot run `finally`. The docstring
does not promise otherwise in so many words, so this is a precision note only.
The script's `print("restored byte-identical")` matches the measured result,
though the assert itself is text equality.

**N3 — TODO's O4 reason is the weakest of the three.** O4 (pytest summary
format coupling) could plausibly be fixed with a bounded parse change, whereas
O2 (label/red-set parity) and O3 (prose-reference narrowing) genuinely need a
design decision. The stated reason is defensible because O4 fails loudly rather
than silently; not a reason to reject.

**N4 — cosmetic.** TODO.md has two blank-line gaps where the three items were
removed, and the corrected V4 sentence is a long em-dash run-on. Style only.

---

## What this gate did not cover

- Integration-marked tests were deselected by `pytest.ini`, as CI does.
- No live LLM, WordPress or frontend-runtime path was exercised; the commit
  touches none.
- The mutation harness was run only in the scratch archive. The repo's
  `api/crawler/robots.py` was never written to.

---

## State

- `docs/cycles/2026-12-01_phase9-gate10-qa-gate.md` — this file (the only new
  file from this gate).
- Repo working tree: clean apart from this gate file; no tracked file changed.
- Verdict: **REJECTED** (B1, B2). The five advertised corrections are otherwise
  accurate and need no rework.
