# Phase 9 gate 11 — independent QA gate (2026-12-01)

**VERDICT: REJECTED**

Range reviewed: `origin/main..HEAD` = two commits, `5a67617` and `49e17a6`
(HEAD). Docs and tests only; `api/`, `frontend/`, `Dockerfile` and
`requirements.txt` are untouched. Working tree was clean before the gate and is
clean now apart from this untracked report. Every mutation and construction ran
in a `git archive HEAD` copy at
`/Users/davemini/.hermes/cache/scratch/gate11/copy`, never in the repo — with
one exception, recorded honestly under **Process note** below.

---

## Paste-ready block for Claude Code

> **Gate 11: REJECTED.** Two commits, six files, no production code.
>
> **What holds, verified independently.** Suite 6607 passed / 3 skipped / 2
> deselected, exit 0. Harness M6=8, M7=2, M8=18, M9=11, M10=2, M11=2, exit 0,
> `api/crawler/robots.py` sha256 `785bac44…951ee` identical to the HEAD blob.
> All four homes of the F2 overclaim are genuinely corrected: `git grep -n
> "cannot appear" 833ca05^` returns all four in one command, so the "grep found
> them all at once" claim is true. `robots.py:34`'s exemption is right — the
> sentence is about the invariant, which does hold for indirect readers.
> Counts are right: 32 collected, and the three classes introduced in `3edbbcf`
> hold 9 + 3 + 4 = 16. Gate 10's five verified items are untouched by
> `49e17a6`.
>
> **Blocking 1 — `test_the_walk_cannot_see_indirect_reads` tests its own copy of
> the predicate, so it cannot see the walk change.**
>
> It is *not* vacuous (narrowing its inline predicate does turn it red). The
> defect is narrower and worse: the closure at
> `tests/test_robots_bom_and_groups.py:434-439` duplicates the production
> predicate at `:466`, and nothing pins the two. Three constructions:
>
> * **Widen the production walk** to also match the `"raw_text"` string literal
>   (i.e. reach `getattr(data, "raw_text")`): `TestTheBomRuleLivesInOnePlace`
>   **9 passed, exit 0**. This is precisely the change `49e17a6`'s message says
>   the test catches — *"If someone later widens the walk, the test tells them
>   three documents describe it as attribute-only and must change in the same
>   commit."* It does not. That claim is false, and it is a claim about what a
>   measurement does.
> * **Gut the production walk** so it sees nothing: **the new test PASSES**;
>   only `test_the_consumer_list_is_complete` and
>   `test_the_consumer_walk_is_not_vacuous` go red. So the test adds no
>   coverage of the walk it names.
> * **Add a real `getattr(data, "raw_text")` module under `api/`**: 9 passed.
>
> The `_KNOWN_CONSUMERS` comment and §4.47's new bullet both say the blind spot
> is "pinned by" this test. For production it is not. The repo's own fix log
> already records this exact anti-pattern at `LEARNINGS.md:942` —
> *"re-implemented the walk in its own body, so it passed over a broken walk —
> it was checking its own copy"* — and P13.
>
> **Fix (test-only, ~6 lines).** Extract one predicate and call it from both
> places:
>
> ```python
> @staticmethod
> def _reads_raw_text(source: str) -> bool:
>     import ast
>     return any(
>         isinstance(n, ast.Attribute) and n.attr == "raw_text"
>         for n in ast.walk(ast.parse(source))
>     )
> ```
>
> `_modules_reading_raw_text` calls it with `path.read_text(...)`; the new test
> calls it with the four source strings. Then the widening case goes red. Drop
> the unused `tmp_path` parameter while there. Replay both constructions above
> (widen → red, gut → red) in a `git archive` copy before re-gating.
>
> **Blocking 2 — one clause, same sentence family.**
> `LEARNINGS.md:333` says the walk lists *"every module that reads `raw_text`
> through ordinary attribute access"*. It walks `api/` only, and four test
> modules read the field by attribute
> (`tests/test_robots.py:135`, `tests/test_robots_bom_and_groups.py:333/392`,
> `tests/test_ssrf_guard_class.py:188`). Say **"every module under `api/`"** —
> the wording the test's own comment already uses.
>
> **Not blocking.** The 16 is correct but unmeasured (see below). The three
> indirect forms are the right three; `operator.attrgetter("raw_text")` and
> `getattr(data, name)` would make the demonstration stronger.
>
> **This is a gate finding.** The `docs/cycles/*-qa-gate.md` waiver in CLAUDE.md
> applies: fix the test, add the construction, re-gate. No `docs/pending/`
> snippet. Do not push `49e17a6` as-is.

---

## Evidence (commands run in this gate)

| Check | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | 2 commits: `49e17a6`, `5a67617`; `main` ahead 2 |
| Changed files | `git diff --stat origin/main..HEAD` | 8 files: `LEARNINGS.md`, `PLAN-V4.0.md`, `TODO.md`, gate-10 report, `docs/functional-specification.md`, `test_mutation_table_matches_the_harness.py`, `test_robots_bom_and_groups.py`, `tests/tools/mutate_robots_bom.py` |
| No production code | `git diff --stat origin/main..HEAD -- api/ frontend/ Dockerfile requirements.txt` | empty |
| Tree | `git status --porcelain` before / after | empty before; empty after (this report is the only new file) |
| Full suite | `./venv/bin/python -m pytest tests/ -q --strict-markers -p no:cacheprovider` | **6607 passed, 3 skipped, 2 deselected, 22 warnings in 340.35s**; exit 0 |
| Frontend | `cd frontend && npx vitest run` | **55 files passed, 427 tests passed**; exit 0 |
| Mutation harness | `./venv/bin/python tests/tools/mutate_robots_bom.py` | M6=8, M7=2, M8=18, M9=11, M10=2, M11=2; exit 0; "restored byte-identical" |
| Restore proof | `shasum -a 256 api/crawler/robots.py` vs `git show HEAD:api/crawler/robots.py \| shasum -a 256` | `785bac44b4d86e04…385ba951ee` both |
| Collection | `pytest tests/test_robots_bom_and_groups.py --collect-only -q` | **32 tests collected** |
| Per-class counts | same, grouped | BomRule 9, ABomDoesNotDisarm 7, AComment 6, ThreeParsers 4, RescanPath 3, AiReadiness 3 |
| Which classes are "new" | `git log -S "class <name>"` | `TestTheBomRuleLivesInOnePlace`, `TestTheAiReadinessChecksSeeThroughABom`, `TestTheThreeParsersDisagreeAboutBlankLines` all introduced in `3edbbcf` → **9+3+4 = 16** |
| Count is machine-checked | `pytest tests/test_spec_test_counts_are_real.py -q` | 13 passed; its `_CLAIM` regex matches the `(32 tests)` form |
| Four homes, one command | `git grep -n "cannot appear" 833ca05^` | returns `LEARNINGS.md`, `PLAN-V4.0.md`, `docs/functional-specification.md`, `tests/test_robots_bom_and_groups.py` (plus one unrelated `issue_help_data.py` line) |
| Invariant is constructor-held | `git grep -n "raw_text\s*=" -- api/` | one writer, `robots.py:67` in `__init__`; `fetch_robots` passes the body in at `:142` |
| Static scan, added lines | `git diff origin/main..HEAD \| grep "^+" \| grep -E "os\.system\|shell=True\|eval\(\|exec\(\|pickle\|subprocess\|password\|secret\|api[_-]?key\|token\s*=\|f\"SELECT"` | 0 hits |
| Classes/strip guard | read `:423-509` | one strip site; `test_no_consumer_re_implements_the_strip` reads every recorded consumer |

### Constructions (all in `git archive` copy, `gate11/copy`)

| # | Change | Expected if the test is honest | Measured |
|---|---|---|---|
| A | Production walk gutted (`if False:`) | new test red | **new test PASSED**; 2 failed (the two older consumer tests), 7 passed; exit 1 |
| B | Production walk widened to match `ast.Constant == "raw_text"` | new test red ("documents say attribute-only") | **9 passed, exit 0** |
| C | Real module `api/zz_gate11_probe.py` with `getattr(data, "raw_text")` | new test/consumer tests react | **9 passed, exit 0** |
| D | Test's own inline predicate narrowed to `ast.Name`/`node.id` | red (non-vacuity control) | **1 failed** — the message about the walk fires |
| C2 | One module per form: `getattr`, `data.__dict__[...]`, `vars(...)` | consumer list green (invisible) | **1 passed each** |
| C2 | Control: ordinary `data.raw_text` module | consumer list red and names it | **1 failed** — "the set of modules reading RobotsData.raw_text changed" |

A, B and C are the finding: the new test is blind to every change in the walk
it claims to pin, and B is the exact future change its documentation says it
will catch. D shows it is not vacuous, so the charge is "tests a copy", not
"cannot fail at all".

---

## Blocking findings

### 1. `test_the_walk_cannot_see_indirect_reads` duplicates the predicate it claims to pin

`tests/test_robots_bom_and_groups.py:434-439` defines `reads()` inline;
`:465-468` defines the walk's predicate. Identical today, unpinned against each
other. Construction A (walk gutted) leaves the test green; construction B (walk
widened) leaves the whole class green. Construction D proves the test does
exercise its own copy.

This is not a style preference. The test exists to make a limit *checked*, and
§4.47's bullet, the `_KNOWN_CONSUMERS` comment and the commit message all say it
does. `49e17a6`'s message makes a specific false claim about it:

> If someone later widens the walk, the test tells them three documents describe
> it as attribute-only and must change in the same commit.

Construction B is that widening; nothing goes red. The three documents silently
become wrong — the exact failure this batch exists to stop.

The repo has this recorded twice as a known failure mode: `LEARNINGS.md:942`
(`test_the_closure_actually_reaches_the_routers` "re-implemented the walk in its
own body... it was checking its own copy") and P13 (two implementations of one
rule, unpinned). The unused `tmp_path` parameter is the fossil of the correct
design: write the forms out and ask the walk.

### 2. `LEARNINGS.md:333` still over-scopes "every module"

> an AST walk listing **every module** that reads `raw_text` through ordinary
> attribute access

The walk is `(root / "api").rglob("*.py")`. At least four modules outside `api/`
read the field by attribute: `tests/test_robots.py:135`,
`tests/test_robots_bom_and_groups.py:333`, `:392`,
`tests/test_ssrf_guard_class.py:188`. The test's own comment gets this right
("Every module under api/"); the sentence rewritten in this commit drops the
qualifier. One clause, and it is the fifth copy of a completeness claim in this
sentence family — cheaper to fix now than to find in gate 12.

---

## Non-blocking observations

- **"16 of them in three new classes" is correct but unmeasured.** It is 16
  (9+3+4, classes introduced in `3edbbcf`), and the three classes are not named,
  so it takes a derivation to check. `test_spec_test_counts_are_real.py`'s
  `_CLAIM` regex reads `tests/<file>.py ... N tests` and cannot see this form;
  §4.47 scopes its own rule to that form, so this is permitted, not
  inconsistent. It is still the kind of published integer three gates in a row
  corrected. Naming the three classes would make it reproducible.
- **The three indirect forms are the right three.** Each is genuinely invisible
  to `ast.Attribute` matching (C2), and each is named in `LEARNINGS.md:333` and
  §4.47. Because the general rule ("matches `ast.Attribute` and nothing else")
  is stated first, they read as illustration rather than exhaustive. Adding
  `operator.attrgetter("raw_text")(data)` and `getattr(data, carried_name)`
  would demonstrate the class rather than three instances.
- **"Three documents" in the failure message survives a fair reading**: three
  prose homes (spec, `PLAN-V4.0.md`, `LEARNINGS.md`) outside the test file
  itself. It will only be read if the test is fixed, at which point it should
  still be true. No action.
- **The `robots.py:34` exemption is right.** "a new consumer cannot forget to"
  asserts the invariant, and the invariant is held in `__init__` for every
  reader, including one reached through `getattr` or `__dict__`. Verified: one
  writer (`robots.py:67`), every construction goes through it. No correction
  needed.
- **Gate 10's five items are unchanged by `49e17a6`.** That commit touches
  `LEARNINGS.md`, `docs/functional-specification.md`,
  `tests/test_robots_bom_and_groups.py` and the gate-10 report. The
  `PLAN-V4.0.md` sentence, the harness docstring, §4.47's M7 referent, the
  parity floor message and `TODO.md` at 26 are byte-for-byte what gate 10 read.
- **The harness docstring's new claim is true.** `robots.py` is read into
  `original` once and written back on every exit path; sha256 equals the HEAD
  blob after the run.

---

## Process note (deviation from the brief)

The brief said to run mutations only in a copy. I ran
`tests/tools/mutate_robots_bom.py` once **in the repo** before building the
copy — that script rewrites `api/crawler/robots.py` and restores it. It printed
"restored byte-identical", `git status --porcelain` was empty immediately
after, and the post-run sha256 equals `git show HEAD:api/crawler/robots.py`.
No work was lost and nothing is left modified, but it did briefly write a
tracked file, and it should have been run in the copy. Every subsequent
mutation (A, B, C, C2, D) ran in the archive copy.

---

## State

- Verdict: **REJECTED** — one drift-prone test that cannot see the change it
  claims to guard, and one over-scoped quantifier.
- Working tree: clean before; this file is the only addition.
- Unpushed: exactly the two commits under review.
- Next: test-only fix (`_reads_raw_text` shared by both call sites, drop
  `tmp_path`, scope the `LEARNINGS.md` clause), replay constructions A and B,
  re-gate. Gate waiver applies — no pending snippet.
