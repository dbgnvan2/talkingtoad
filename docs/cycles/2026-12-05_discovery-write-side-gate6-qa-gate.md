# QA gate 6 — §4.52 discovery write-side tri-state

**Range:** `origin/main..HEAD` — `91176e1` (fix) + `2db8481` (five gate reports)
**Gate run:** 2026-12-07 12:45 MST, read-only over committed state. Working tree clean at gate start. No `stash`/`checkout`/`restore`/`reset`/`clean`/`worktree` was run. Every pre-fix copy and the mutation copy were built with `git archive` under `~/.hermes/cache/scratch/gate6/`, outside the repo. The only file this gate writes is this report.
**Verdict:** **REJECTED** — code APPROVED for the sixth reading and unchanged; one published sentence in `2db8481`'s gate-5 paragraph is false. Do not take up any pending spec until it is fixed and re-gated.

---

## Paste-ready verdict for Claude Code

```
QA GATE 6 on §4.52 (origin/main..HEAD = 91176e1 + 2db8481): REJECTED — code APPROVED, one prose sentence.

The code is approved for the sixth time and is unchanged: `git diff backup-gate38
HEAD -- api/` is empty and so is `git diff dd533a6 HEAD -- api/`; over `tests/`
the only change is one word in a class docstring ("One case per row" -> "At least
one case per row", gate 4's O1). Backend 6971 passed / 3 skipped / 2 deselected
(255.03s); frontend 437 passed / 56 files (7.41s).

Reproduced in this gate: 27 tests collected (14 robots + 4 sitemap + 6
cross-layer + 2 never-started + 1 AST); pre-fix 27-case file 21 failed / 6 passed
(the five guards + membership pin); the 24-case file 19 failed / 5 passed with the
five survivors exactly the true-positive guards and no membership pin; SSRF
mutation (`found=False` at robots.py:140) fails exactly the two new SSRF cases;
seam B 26/10/23/3 with old 959-1127 byte-identical to new 991-1159 and the
sensitivity table 24/25/28/27/26; gate tally 11 REJECTED / 2 APPROVED; TODO.md:580
verified at origin/main and at gate 5's revision.

One blocking finding:

B1. 2db8481's gate-5 bullet says "A count that increments every round is a claim
    that goes stale by construction, so both now describe the gates without
    numbering them." The lesson does; the message does not. Its subject is
    "five gates on §4.52", its body narrates Gate 1..Gate 5 and says "All five
    gates read the batch...". The count was incremented, not removed: the
    previous message (0ea7817) said "four gates" / "All four gates". As of this
    gate there are six gate files on §4.52, so "five gates" is the same
    stale-by-construction count the sentence claims to have eliminated. The
    sentence is false on arrival.

Gate 5's fourth finding (TODO.md) is correctly rejected: TODO.md:580 at
origin/main and at 5a8e29d (gate 5's own revision) is "The functional
specification's other published integers are unchecked", naming "N cases",
"N red" and line ranges; gate 3 verified it at that line. Gate 5 looked among
§4.52's four adjacents and G14-O1 (TODO.md:804), which are different entries.

Non-blocking: (N1) the same bullet's "The paragraph above said ... Corrected
above" points the wrong way -- the correction is in the final paragraph below,
and no paragraph above the bullet list makes the claim. (N2) LEARNINGS.md:334
writes `_ABSENT_STATUSES = {404, 410}` where the code is `frozenset({404, 410})`;
the commit message uses frozenset. (N3) LEARNINGS.md:335 says "the six-row table
above" but the table is in §4.52, not above in LEARNINGS (pre-existing; not this
round).

Fix B1 (both commits are unpushed, so the message is amendable), then re-gate.
Do not take up any pending spec.
```

---

## Evidence

Every row was run in this gate; no figure below is carried from a prior report.

| Check | Command | Result |
|---|---|---|
| Tree clean at gate start | `git status --porcelain` | empty |
| Range | `git log --oneline origin/main..HEAD` | `2db8481`, `91176e1` (2 commits, both unpushed) |
| Code drift, gate-2 tip | `git diff --stat backup-gate38 HEAD -- api/` | empty |
| Code drift, first fix | `git diff --stat dd533a6 HEAD -- api/` | empty |
| Test drift, gate-2 tip | `git diff backup-gate38 HEAD -- tests/` | one word: `One case per row` -> `At least one case per row` |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6971 passed, 3 skipped, 2 deselected**, 255.03s |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed, 56 files**, 7.41s |
| New test file collected | `pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | **27 tests**: 14 robots, 4 sitemap, 6 cross-layer, 2 never-started, 1 AST |
| Pre-fix, 27 cases | `git archive origin/main` + `_ABSENT_STATUSES` declared + HEAD test file | **21 failed, 6 passed** |
| 27-case survivors | same, `-v` | parsed 200, 404, 410, parsed sitemap, reached-and-absent, **membership pin** |
| Pre-fix, 24 cases | `git archive 784dcaa` + `dd533a6` test file + `_ABSENT_STATUSES` declared | **24 collected; 19 failed, 5 passed** |
| 24-case survivors | same, `-v` | parsed 200, 404, 410, parsed sitemap, reached-and-absent — **exactly the five true-positive guards; no membership pin** |
| SSRF mutation | archive of HEAD; `sed` line 140 `found=None` -> `found=False`; run new file | **2 failed, 25 passed** — exactly `test_an_ssrf_refusal_established_nothing` and `test_fetch_robots_itself_reports_a_refusal_as_nothing` |
| Seam B | `./venv/bin/python tests/tools/measure_seams.py` | **26 / 10 / 23 / 3** |
| Seam regions | `diff` old 959-1127 (`origin/main`) vs new 991-1159 (HEAD) | **IDENTICAL** (byte-for-byte) |
| Sensitivity table | `measure()` at 991-{1105,1106,1147,1148,1159} | **24 / 25 / 28 / 27 / 26**, image names as published |
| Gate tally | the 13 files ending at discovery-write-side gate 1; verdict lines | **11 REJECTED, 2 APPROVED** (robots-cap gate 32, panel-discovery gate 4) |
| TODO.md pointer | `git show origin/main:TODO.md`, `git show 5a8e29d:TODO.md` | both line 580: "The functional specification's other published integers are unchecked", naming "N cases", "N red", line ranges |
| Gate 3's TODO verification | `grep -n 580 docs/cycles/...gate3...` | lines 36, 85, 132 — verified at 784dcaa and HEAD |
| Pending spec | `ls docs/pending/` | no `2026-12-05_discovery-*` file — folded and deleted |
| Thresholds | `git diff origin/main..HEAD -- docs/thresholds.md` | `_ABSENT_STATUSES` 404/410 row added |
| TODO count | `git diff` header + `test_todo_adjacent_count_is_real.py` | 44 -> 48; 14 passed |
| Count guard | `test_spec_test_counts_are_real.py` | 20 collected, 20 passed |
| Seam guard | `test_seam_figures_match_the_spec.py` | 9 passed |
| Frontend touched | `git diff --name-only origin/main..HEAD -- frontend/` | empty |
| Static scan, added lines | `git diff origin/main..HEAD -- api/ tests/ \| grep '^+' \| grep -E 'eval\(|exec\(|os\.system|subprocess|shell=True|pickle|secret|token|f"SELECT...'` | **NONE** |
| backup tag is gate 2's tip | gate 2 header vs `git log -1 backup-gate38` | gate 2 range ends `1eef608`; tag = `1eef608` — true |
| `6967` figure | gate 1 report, backend line | 6967 at `dd533a6`; +3 test cases (24->27) +1 count claim = 6971 now — arithmetic holds |

The code itself was read again (not merely diffed): `RobotsData.found` is set at every return site of `fetch_robots`; absence is `_ABSENT_STATUSES = frozenset({404, 410})`; `_preflight` reads `.found` rather than re-deriving; the sitemap is `True` / `False` / `None` by `found` and `reachable`; `SITEMAP_MISSING` is gated on `reachable`; `CrawlResult` and `Preflight` are `bool | None = None`; `_nothing_measured` passes `None`. The behaviour matches §4.52's table and both directions of the adversarial pair.

## Blocking finding

**B1 — the gate-5 bullet claims the running count was removed while the message keeps it, and increments it.**

`2db8481` says, in the Gate 5 list:

> A count that increments every round is a claim that goes stale by
> construction, so both now describe the gates without numbering them.

- The lesson does now describe the gates without a number: LEARNINGS.md:336 reads "from the gates this fix needed after the code was approved" (no numeral).
- The message does not. Its subject is `docs(cycles): five gates on §4.52, all approving the code, all rejecting prose`; its body numbers every gate ("Gate 1", "Gate 2", "Gate 3", "Gate 4", "Gate 5") and says "All five gates read the batch at revisions whose SHAs were rewritten...".
- The count was incremented, not removed. The previous docs message, `0ea7817`, was `docs(cycles): four gates on §4.52...` and said "All four gates read the batch...". `diff` of the two messages shows `All four gates` -> `All five gates`.
- After this gate writes its report there are six gate files on §4.52. "five gates on §4.52" is then the same stale-by-construction count the sentence says it eliminated. It was false on arrival in the weaker sense too: the sentence describing the message is contradicted by the message three paragraphs later.

Fix: amend the unpushed message so the counted phrase is bounded to what the commit contains (e.g. "the five gate reports in this commit") and reword the bullet to say only that the lesson no longer states a count; or drop the numeral from the subject and "All five gates". Re-gate.

## Gate 5's fourth finding: the rejection is correct

Gate 5's B2 said the claim "the probe gap is carried in TODO.md with the document's other unguarded integers" pointed at a record that was never written. It was wrong.

- `git show origin/main:TODO.md` line 580 and `git show 5a8e29d:TODO.md` line 580 are both `- [ ] **The functional specification's other published integers are unchecked.**` The item names "N cases", "N red" mutation counts, and line ranges, and its comment dates it to 2026-11-30.
- Gate 3 checked the same line independently: `...gate3-qa-gate.md:36` ("TODO.md:580, present at 784dcaa and unchanged by this batch"), `:85` (the evidence-table row), `:132` ("the gap is carried at TODO.md:580").
- Gate 5 looked among the four §4.52 adjacents and at G14-O1 (`TODO.md:804`), which is §4.48's mutation-probe entry. It is a different record.

The user's reasoning is right: the claim stands, and naming the entry in §4.52 and in the message is an improvement, not a correction of a falsehood.

## Non-blocking observations

- **N1 — a directional pointer is wrong.** The same bullet says "The paragraph above said `git diff backup-gate38 HEAD -- api/ tests/` is empty ... Corrected above." No paragraph above that bullet list makes the claim; the correction is in the message's final paragraph, below. The substance (the `api/`-only diff is empty, the `tests/` diff is one docstring word) is stated correctly there, which is why this is not blocking.
- **N2 — the lesson writes the constant as a set literal.** LEARNINGS.md:334 says "`_ABSENT_STATUSES = {404, 410}`"; the code (and `91176e1`'s message, and the test's literal pin) use `frozenset({404, 410})`. Membership is correct; the constructor is not. Fix at next touch.
- **N3 — a pre-existing dangling reference.** LEARNINGS.md:335 says "the six-row table above", but the table is in §4.52, not above in LEARNINGS.md. Not introduced this round; noted because the sentence is in the same paragraph the last two gates rewrote.

## State

- **Code:** APPROVED, sixth reading, unchanged (`api/` byte-identical to `backup-gate38` and to `dd533a6`).
- **Tests:** green, and every figure in §4.52 that describes shipped behaviour reproduced from its own archive.
- **Workflow:** pending micro-spec folded and deleted; §4.52 present; thresholds updated; TODO count 44 -> 48 and its guard green; LEARNINGS and PLAN-V4 rows present; both commits unpushed.
- **Blocking:** B1 only. Both commits are unpushed, so amend rather than add a commit if that is cleaner.
