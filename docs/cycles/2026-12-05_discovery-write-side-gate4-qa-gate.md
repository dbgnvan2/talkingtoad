# QA gate (fourth) — discovery write side (§4.52)

**Range:** `origin/main..HEAD` — `e664f84` (the amended fix) and `32fb114` (the three gate
reports). Tree clean at gate start; `origin/main` = `784dcaa`.
**Gate run:** 2026-12-07, read-only over committed state. No `stash`/`checkout`/`restore`/
`reset`/`clean`/`worktree` was run. The pre-fix probe was built from a `git archive` copy under
`~/.hermes/cache/scratch/gate4/`, outside the repo. The only file this gate writes is this
report.

---

## Paste-ready verdict for Claude Code

```
VERDICT: REJECTED — code APPROVED and unchanged across four readings; two published
claims in LEARNINGS.md are false, and e664f84's message repeats one of them. The
gate-2 and gate-3 fixes themselves are correct.

Range: origin/main..HEAD — e664f84 + 32fb114.
Suites: backend 6971 passed / 3 skipped / 2 deselected (254.10s);
        frontend 437 passed / 56 files (7.77s); eslint src --quiet exit 0.
        All three exactly as published.
Code drift since gate 2: none. `git diff backup-gate38 HEAD -- api/ tests/` is empty;
       `git diff dd533a6 HEAD -- api/` is empty. Only LEARNINGS.md, the spec and the
       gate reports moved.

Verified, and fixed where they were wrong:
  - Gate 2's B1 is closed: 21 failed / 6 passed reproduced from a 784dcaa archive
    (the five guards plus the membership pin); without `_ABSENT_STATUSES` the test
    module gives 1 collection error and 0 collected.
  - Gate 3's B1 is closed in the spec: "the gate before this one" is true of gate 2
    only; gate 1's F1/F2/F3 were not that shape.
  - Gate 3's B2 is closed: the docstring at tests/test_spec_test_counts_are_real.py:
    30-33 names three forms ("N cases", "N red", line ranges); the spec now names three.
  - The fixed point holds: the 27-test claim parses, and the guard collects/passes 20.
  - "The 27-case figure was guarded" appears in no revision of the spec in
    origin/main..HEAD, and in no commit reachable from --all.

Two claims to fix, then re-gate. Do not take up any pending spec.

B1. LEARNINGS.md:336 (the Pattern line): "Each was an enumeration or a measurement that
    had been true of an earlier version of the thing it described" is false for two of
    the four examples it lists.
      - "one case per row" was never true: the SSRF-refusal row had no case when the test
        file was first written (the file's own docstring, line 109, says so; gate 1 F1
        says "NO case"; the dd533a6->HEAD diff adds cases and deletes no test case), so
        no row "lost its case".
      - "exactly these forms" was false on arrival: the docstring has named three forms
        since the scope sentence first appeared at 833ca05; no revision named two.
    This also contradicts the spec's corrected "the gate before this one found exactly
    that shape" (one gate), and e664f84 repeats the overbreadth: "three gates ...
    every one of them on a published sentence: an enumeration or a measurement that
    had been true of an earlier version of the thing it described." Rewrite the umbrella
    so it separates stale figures from enumerations that were short when written, and
    correct "before a row lost its case".

B2. LEARNINGS.md:330-331: "the crawl invented a missing sitemap for sites it could not
    reach, and charged the health score for it" and "an unreachable site got a
    fabricated task in the list the user works from and lost points for it" are
    unconditioned. §4.52:5131-5139 (canonical, corrected by gate 1's N5) says the
    deduction lands only where the start URL is among the crawled pages, and a crawl
    that reached no pages scores the same before and after. The entry repeats the exact
    sentence the spec fixed. Add the condition to the title and the body.

Non-blocking: O1-O4 below. The shipped code is correct on every point this gate was
asked to attack, and has not changed since the first reading.
```

---

## Evidence (every row from a command run in this gate)

| Check | Command | Result |
|---|---|---|
| Range / tree | `git status --short`, `git log --oneline origin/main..HEAD` | clean; `e664f84`, `32fb114`; `origin/main` = `784dcaa` |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6971 passed, 3 skipped, 2 deselected** in 254.10s — matches |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed / 56 files** in 7.77s — matches; no frontend file in the range |
| Lint gate | `npx eslint src --ext .js,.jsx --quiet` | exit 0 — matches |
| Code drift vs gate 2 | `git diff --name-status backup-gate38 HEAD` | `M LEARNINGS.md`, `A` gate2 report, `A` gate3 report, `M docs/functional-specification.md` — **no `api/`, no `tests/`** |
| Code drift vs gate 1 | `git diff --stat dd533a6 HEAD -- api/` | empty — the shipped code has not moved |
| Pre-fix probe | `git archive 784dcaa \| tar -x` into `$S/pre`; HEAD's test file copied in; `_ABSENT_STATUSES = frozenset({404, 410})` appended; focused run | **21 failed, 6 passed** in 4.41s — the published figure, independently reproduced |
| The six survivors | same run, `-rA` | `test_a_parsed_200_is_found`; `...[404]`, `...[410]`; `test_the_absence_set_is_exactly_the_two_statuses_that_assert_absence`; `test_a_parsed_sitemap_is_found`; `test_reached_and_absent_is_a_finding` — five guards + the membership pin |
| Probe integrity | `git archive 784dcaa` into `$S/pre2` with the constant absent; `--collect-only` | **1 ImportError, 0 collected** — "without which the module will not import" is true |
| Case count / split | `pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | **27 collected**: 14 robots, 4 sitemap, 6 cross-layer, 2 never-started, 1 AST = 27 |
| Guard's fixed point | `pytest tests/test_spec_test_counts_are_real.py -q`; `--collect-only` | **20 collected, 20 passed**; param id includes `test_discovery_writes_what_it_measured.py-27` |
| Gate tally | `ls -t docs/cycles/*.md` for the 13 files up to gate 1; `grep -m1 -oE "VERDICT: *[A-Z]+"` | **11 REJECTED, 2 APPROVED** (approvals: panel-discovery gate 4, robots-cap gate 32) — matches `32fb114` |
| "None on shipped code" | verdict blocks of the 11 rejections | every one says code APPROVED / documentation only / no code change; nothing in `api/` — true |
| Gate 1's "one case per row" | `git show dd533a6:tests/test_discovery_writes_what_it_measured.py` | class docstring line 107: "One case per row of the §4.52 robots table."; **0** matches for `ssrf`/`SSRF` in the file; no SSRF case exists |
| Gate 1's row had no case | HEAD test docstring line 109; gate 1 F1 | "The SSRF-refusal row had no case when this file was first written"; gate 1: "Row 4 (SSRF refusal -> None) has NO case" |
| No case was removed | `git diff dd533a6 e664f84 -- tests/test_discovery_writes_what_it_measured.py` | **84 insertions, 5 deletions**, all deletions docstring text; the two SSRF cases are added |
| Gate 2's "19 of 24" | `git show dd533a6:docs/functional-specification.md`; `44b906e` spec | dd533a6: "fails 19 of 24" on the 24-case file; 44b906e: "fails 19 of its first 24 cases" on the 27-case file — the 24-case measurement carried onto 27 |
| Gate 2's "exactly five" | `44b906e` spec; gate 2 B1 | 24-case file: 19 failed / 5 passed (five guards); 27-case file: six passes (five guards + membership pin) |
| Gate 3's "exactly these forms" | `tests/test_spec_test_counts_are_real.py:30-33`; history of that file | docstring names **three** forms — "N cases", "N red", line ranges — first appearing at `833ca05`; `3edbbcf` has no scope sentence. No revision named two |
| The 27-case guarded claim | `git rev-list --all` over `docs/functional-specification.md`; grep each revision for `27 cases.*guard` / `27-case figure` | **no revision contains it**; "27 cases" occurs only in `e664f84`/`32fb114`, inside the sentence that says the claim was false |
| Health-score claim | `LEARNINGS.md:330-331` vs `docs/functional-specification.md:5131-5139`; gate 1 N5 | LEARNINGS: "charged the health score" / "an unreachable site ... lost points" unconditionally; spec: deduction only where the start URL is among crawled pages, zero-page crawl scores the same |
| Seam offset history | `git log --all -S "959, 1127" -- tests/tools/measure_seams.py`; `git log --all -S "991, 1159" -- ...` | offsets created at `7853dab` (959/1127), changed only at `e664f84`/`44b906e` (991/1159); the panel batch (`ce68c57`/`784dcaa`) changed no `engine.py` |
| Seam B figures | `./venv/bin/python tests/tools/measure_seams.py` | `B - queue and budget setup 26 10 23 3` — matches |
| Workflow | pending dir, spec, thresholds, LEARNINGS, PLAN-V4, TODO | `docs/pending/` has no 2026-12-05 file (folded + deleted); §4.52 present; `thresholds.md` gained `_ABSENT_STATUSES`; LEARNINGS and PLAN-V4 rows added; TODO adjacent count 44 -> 48 |
| Static scan (added lines) | `git diff HEAD~2 HEAD -- api/ tests/ \| grep '^+' \| grep -Ei 'api[_-]?key\|secret\|token\|password\|os\.system\|shell=True\|eval\(\|exec\(\|pickle\|f"SELECT'` | no matches |

---

## What this gate attacked

### 1. Gate 2's blocking finding (PASS, reproduced from nothing)

The corrected figure is in both places: §4.52 says "the file fails **21 of its 27 cases and
passes 6**", and `e664f84` says "fails 21 of its 27 tests and passes 6". A `git archive` of
`784dcaa` with HEAD's test file and the constant appended gives exactly **21 failed / 6 passed**;
the six are the five true-positive guards plus the membership pin. Removing the constant stops
collection with one `ImportError` and 0 tests, so the paragraph's caveat is real. The 27-case
inventory partitions 14 + 4 + 6 + 2 + 1 = 27, measured by collection. **PASS.**

### 2. Gate 3's two blocking findings (PASS in the spec)

- **B1.** §4.52 now says "the gate before this one found exactly that shape: a probe figure
  measured on a 24-case version of this file, still published after the file had grown to 27."
  That is gate 2's B1 (19/5 measured on the 24-case file, carried onto the 27-case file). Gate 1
  found a missing case, a wrong citation and a false inheritance claim — none of that shape. One
  is the right count. **True of gate 2 and only gate 2.**
- **B2.** §4.52 now says the docstring "names the three forms it does not read: 'N cases', 'N
  red', and line ranges." `tests/test_spec_test_counts_are_real.py:30-33` says exactly that.
  **PASS.**

The problem is that the same round's LEARNINGS entry does not carry the same correction. See
B1/B2 below.

### 3. The LEARNINGS "narrower or wider" lesson (the entry exists, but its examples overreach)

The Pattern line records the lesson the messages point at: "a published figure is a status claim
about an artifact (P6), and the sentence most likely to be wrong is the one written in good faith
immediately after closing the previous hole." That sentence is present. The supporting sentence
— "Each was an enumeration or a measurement that had been true of an earlier version of the thing
it described" — is not true of all four examples:

| Example | Was it true of an earlier version? | Evidence |
|---|---|---|
| "one case per row" | **No** — false when first published | dd533a6's test file has no SSRF case at all (0 matches); its class docstring already said "One case per row"; HEAD's docstring says the row "had no case when this file was first written"; gate 1 F1 says "NO case"; the fix adds cases and deletes none. No row "lost its case". |
| "19 of 24" | **Yes** | dd533a6's spec used 19 of 24 on the 24-case file; 44b906e carried it onto the 27-case file. |
| "exactly the five guards" | **Yes** | the 24-case file had 19 failed / 5 passed (the five guards); the 27-case file had six passes. |
| "exactly these forms" | **No** — false on arrival | the docstring has named three forms since the scope sentence first appeared at 833ca05; no revision named two. The two-form sentence was written after that and was wrong when written. |

The overbreadth is repeated in `e664f84`: "three gates ... every one of them on a published
sentence: an enumeration or a measurement that had been true of an earlier version of the thing
it described." Gate 1's F2 (wrong `file:line`) and F3 (false Excel inheritance) are not
enumerations or measurements of an earlier version; gate 3's B1 (a count of three where one) and
B2 (a two-form enumeration where the docstring names three) were false on arrival.

This matters because the spec fixed the count to **one** gate and the LEARNINGS entry says
**every** rejection was that shape. The two artifacts disagree, and the gate record supports the
spec, not the entry.

### 4. The health-score claim in the same entry (the N5 sentence came back)

§4.52:5131-5139 is precise: the fabricated `SITEMAP_MISSING` reached the issue list, but the
health-score deduction "lands only when" the start URL is among the crawled pages; "a crawl that
reached no pages scores the same before and after." Gate 1's N5 corrected the earlier overbroad
sentence, and the spec now carries the condition.

The LEARNINGS entry added this round reverts to the overbroad form: its title says "the crawl
invented a missing sitemap for sites it could not reach, and charged the health score for it",
and the body says "an unreachable site got a fabricated task ... and lost points for it." For a
site the crawl could not reach at all (no pages), the health score is 100/0 before and after, so
"charged the health score" is false. The entry repeats the exact sentence the spec fixed.

### 5. The "27-case figure was guarded" absolution (PASS)

`32fb114` says the earlier draft claim "never reached a commit ... so it appears in no revision
of this history." Searched every commit reachable from `--all` that touches the spec: no revision
contains "27 cases ... guard" or "27-case figure". The only "27 cases" strings in the range are
in the paragraph that says the claim *was* false. **PASS** — the message now says so explicitly,
and the claim is absent from every published revision.

### 6. The commit-message tally (PASS)

The thirteen most recent gate files up to and including gate 1 are: gate 1 + panel-discovery
gates 4/3/2/1 + robots-cap gates 32..25. Verdicts: **11 REJECTED, 2 APPROVED** (panel-discovery
gate 4 and robots-cap gate 32). All eleven rejection verdict blocks say the code was approved and
only documentation was at issue. **PASS.**

---

## Findings

### Blocking

**B1 — the LEARNINGS Pattern line's four-instance enumeration is wider than its own record.**
`LEARNINGS.md:336` says "Each was an enumeration or a measurement that had been true of an
earlier version of the thing it described." Two of the four were never true of an earlier
version:
- "one case per row" was false at the file's first writing. The SSRF-refusal row had no case
  (dd533a6: 0 SSRF matches; the class docstring already said "One case per row"; HEAD's docstring
  line 109 says "had no case when this file was first written"; gate 1 F1 says "NO case"). The
  dd533a6->HEAD diff adds the two SSRF cases and deletes no test case, so no row "lost its case."
- "exactly these forms" was false when written. The docstring has named three forms since the
  scope sentence first appeared at 833ca05; 3edbbcf has no scope sentence; no revision named two.

The same overbreadth appears in `e664f84`: "three gates ... every one of them on a published
sentence: an enumeration or a measurement that had been true of an earlier version of the thing
it described." Gate 1's F2/F3 and gate 3's B1/B2 were not stale-true claims.

This is the same defect class the paragraph exists to record: an enumeration that outran the
artifact. It also contradicts the spec's corrected "the gate before this one" (one gate) — the
spec and LEARNINGS now disagree about how many rejections were of that shape.

**B2 — the LEARNINGS entry's health-score claim is unconditioned.**
`LEARNINGS.md:330-331` says the crawl "charged the health score" for "sites it could not reach"
and that "an unreachable site ... lost points for it." §4.52:5131-5139 (canonical, and corrected
by gate 1 N5) says the deduction lands only where the start URL is among the crawled pages, and
a crawl that reached no pages scores the same before and after. The entry repeats the exact
overbroad sentence the spec fixed. For the zero-page case the title and body are false.

### Non-blocking

- **O1.** The spec and the test class docstring still say "one case per row" (§4.52:5154;
  `tests/test_discovery_writes_what_it_measured.py:107`). The SSRF row now has **two** cases
  (`test_an_ssrf_refusal_established_nothing` and
  `test_fetch_robots_itself_reports_a_refusal_as_nothing`), so the literal count is no longer
  one. The coverage claim is true; say "every row has at least one case" at the next touch.
- **O2.** "Second consecutive batch to re-anchor" (§4.44:3852; `TODO.md:962`; `e664f84`). The
  seam offsets were created at `7853dab` (959/1127) and changed only in this batch
  (`e664f84`/`44b906e`, 991/1159). The panel batch between (`ce68c57`/`784dcaa`) changed no
  `engine.py`, and the robots-cap batch did not change the seam offsets. "Second batch" is
  supported; "consecutive" is not. Drop the word or name the earlier batch.
- **O3.** Gate 3's O3 remains: §4.52:5181 describes the guard's form as `tests/<name>.py`, which
  the regex does not match (it needs a real file name); the document's actual claim at §4.52:5154
  does. Cosmetic, in a paragraph about patterns.
- **O4.** Gate 1 raised six non-blocking notes (N1-N6); `32fb114` says "Five non-blocking notes
  were fixed rather than carried." Five is a true count of N1-N5, but N6 (the prevalence / Site
  Hygiene consequence of removing the issue) is neither fixed nor recorded. The sixth is
  unaccounted for; say which was left and why.

---

## State

- The shipped code is correct on every point this gate was asked to attack, unchanged since the
  first reading (`backup-gate38..HEAD` moves documents only; `dd533a6..HEAD -- api/` is empty),
  and both suites reproduce their published figures exactly. The pre-fix 21/6 figure was
  reproduced from an archive, not re-read.
- Gate 2's B1 and both of gate 3's blocking findings are fixed in the spec, and the "27-case
  figure was guarded" claim is absent from every published revision.
- Two published claims in LEARNINGS.md are false, one of them repeated in `e664f84`'s message:
  the four-instance "each was true of an earlier version" overreach (two examples were never
  true) and the unconditioned health-score sentence (the spec's N5 correction was not carried
  into the entry). Under the standing precedent for this class — code approved, prose rejected
  — the verdict is **REJECTED**.
- Working tree untouched apart from this report; all probe work happened in
  `~/.hermes/cache/scratch/gate4/`.
