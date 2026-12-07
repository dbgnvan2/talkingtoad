# QA gate 7 — §4.52 discovery write-side tri-state

**Range:** `origin/main..HEAD` — `c177cfb` (fix) + `6afa470` (six gate reports), both unpushed.
**Gate run:** 2026-12-07 13:05 MST, read-only over committed state. Working tree clean at gate start. No `stash`/`checkout`/`restore`/`reset`/`clean`/`worktree` was run. Every pre-fix copy and the mutation copy were built with `git archive` under `~/.hermes/cache/scratch/gate7/`, outside the repo. The only file this gate writes is this report.
**Verdict:** **REJECTED** — code APPROVED for the seventh reading and unchanged; one published line number in `6afa470`'s gate-5 paragraph is false at the tip it describes. Documentation only.

---

## Paste-ready verdict for Claude Code

```
QA GATE 7 on §4.52 (origin/main..HEAD = c177cfb + 6afa470): REJECTED — code APPROVED,
one false locator in the commit message.

The code is approved for the seventh time and is unchanged: `git diff backup-gate38 HEAD
-- api/` is empty and so is `git diff dd533a6 HEAD -- api/`; over `tests/` the only change
since gate 2's tip is one word in a class docstring ("One case per row" -> "At least one
case per row", gate 4's O1). Backend 6971 passed / 3 skipped / 2 deselected (245.74s);
frontend 437 passed / 56 files (6.57s); build lint gate exit 0.

Reproduced in this gate: 27 tests collected (14 robots + 4 sitemap + 6 cross-layer + 2
never-started + 1 AST); pre-fix 27-case file 21 failed / 6 passed (five guards + membership
pin); the 24-case file 24 collected, 19 failed / 5 passed, survivors exactly the five
true-positive guards, no membership pin; SSRF mutation (`found=False` at robots.py:140) 2
failed / 25 passed, exactly the two new SSRF cases; seam B 26/10/23/3 with old 959-1127
byte-identical to new 991-1159 (169 lines) and the sensitivity table 24/25/28/27/26; the
gate tally 11 REJECTED / 2 APPROVED over the thirteen files ending at gate 1, all eleven
rejection blocks saying code approved.

The no-total requirement is met: the subject line counts nothing, the body has no gate sum,
LEARNINGS.md says "from the gates this fix needed" with no numeral, and §4.52 carries no
gate total. Both surviving numerals are quotations of the corrected claims ("the lesson
said ..." / "its subject line still read ..."). Gate 6's three notes are fixed, and its
agreement on gate 5's fourth finding is recorded.

One blocking finding:

B1. 6afa470's gate-5 paragraph says "The entry is TODO.md:580, 'The functional
    specification's other published integers are unchecked'". At HEAD that line is the new
    image-HEAD flake adjacent; this round inserted 19 lines above the integers entry, which
    is now TODO.md:599. It was 580 at origin/main and at 5a8e29d (gate 5's revision), and
    the gate-6 sentence correctly scopes 580 to those revisions. The unscoped locator is
    false at the commit it belongs to, and the same paragraph's "both places now name the
    entry" is false for the message half.

Fix B1 (both commits are unpushed, so the message is amendable): cite the entry by title
with both line numbers — "TODO.md:580 at origin/main, 599 at this commit" — then re-gate.
Do not take up any pending spec.
```

---

## What the round asked this gate to check

| Claim under test | Check | Result |
|---|---|---|
| No running gate total in either message | `git log -1 --format=%B` on both commits; grep for numerals next to "gate(s)" | **PASS** — subject is "the gates on §4.52 — each approved the code and rejected prose"; body has a paragraph per gate and no sum; every numeral beside "gate" is an ordinal ("the fourth gate", "gate 2's", "gate 6") |
| No running total in LEARNINGS.md | `grep -n "gates" LEARNINGS.md` (2026-12-05 entry, line 336) | **PASS** — "from the gates this fix needed after the code was approved", no numeral |
| No running total in §4.52 | read §4.52 (functional-specification.md:5084-5232) | **PASS** — no gate total anywhere in the section |
| "the three gates this fix needed" is a quotation | message gate-5 bullet | **PASS** — inside quote marks, introduced by "The lesson said", beside "while four had rejected it" |
| "five gates" is a quotation | message gate-6 paragraph | **PASS** — inside quote marks, introduced by "its subject line still read" |
| The thirteen-file tally is fixed, not running | enumerate `docs/cycles` window; `grep -m1 -oE "VERDICT: *[A-Z]+"` over the 13 files | **PASS** — 13 files = gate 1 + panel-discovery 1-4 + robots-cap 25-32; **11 REJECTED, 2 APPROVED** (robots-cap gate 32, panel-discovery gate 4). Matches gates 3, 4 and 5 |
| All eleven rejections approved the code | `grep -iE "code (is )?approved|documentation only"` in each of the 11 | **PASS** — every one says code approved / documentation only |
| Gate 6 N1 fixed ("Corrected above" -> below) | message closing paragraph | **PASS** — "Corrected in the closing paragraph below", and the closing paragraph carries the correction |
| Gate 6 N2 fixed (frozenset) | `LEARNINGS.md:334` | **PASS** — `_ABSENT_STATUSES = frozenset({404, 410})` |
| Gate 6 N3 fixed ("six-row table above") | `LEARNINGS.md:335` | **PASS** — "the six-row table in §4.52" |
| Gate 6's agreement on gate 5's finding recorded | message gate-5 and gate-6 paragraphs | **PASS** — "The fourth finding does not hold" and "It agreed that gate 5's fourth finding does not hold, citing TODO.md:580 at both origin/main and gate 5's own revision" |

---

## Evidence

Every row was run in this gate; no figure is carried from a prior report.

| Check | Command | Result |
|---|---|---|
| Tree clean at gate start | `git status --porcelain` | empty (0 lines) |
| Range | `git log --oneline origin/main..HEAD` | `6afa470`, `c177cfb` — 2 commits, both unpushed |
| Code drift, gate-2 tip | `git diff --stat backup-gate38 HEAD -- api/` | empty |
| Code drift, first fix | `git diff --stat dd533a6 HEAD -- api/` | empty |
| Test drift, gate-2 tip | `git diff backup-gate38 HEAD -- tests/` | one word: `One case per row` -> `At least one case per row` |
| Backup tag is gate 2's tip | gate 2 header vs `git log -1 backup-gate38` | `1eef608` — true |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6971 passed, 3 skipped, 2 deselected**, 245.74s |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed, 56 files**, 6.57s |
| Build lint gate | `cd frontend && npx eslint src --ext .js,.jsx --quiet` | exit **0** (the build's lint step; `vite build` not run, to avoid writing `dist/`) |
| New test file collected | `pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | **27 tests**: 14 robots, 4 sitemap, 6 cross-layer, 2 never-started, 1 AST |
| Pre-fix, 27 cases | `git archive origin/main` to `gate7/pre27` + `_ABSENT_STATUSES` declared + HEAD test file | **21 failed, 6 passed** |
| 27-case survivors | same, `-v` | parsed 200, 404, 410, **membership pin**, parsed sitemap, reached-and-absent — the five guards plus the pin |
| Pre-fix, 24 cases | `git archive 784dcaa` + `dd533a6` test file + constant declared | **24 collected; 19 failed, 5 passed** |
| 24-case survivors | same, `-v` | parsed 200, 404, 410, parsed sitemap, reached-and-absent — exactly the five guards, **no membership pin** |
| SSRF mutation | `git archive HEAD`; `found=None` -> `found=False` at robots.py:140 only (other two sites asserted unchanged); run new file | **2 failed, 25 passed** — exactly `test_an_ssrf_refusal_established_nothing` and `test_fetch_robots_itself_reports_a_refusal_as_nothing` |
| Seam B | `./venv/bin/python tests/tools/measure_seams.py` | **26 / 10 / 23 / 3**, handover-safe `_IMAGE_URL_CAP_PER_JOB`, `scope_urls`, `variant_tracker` |
| Seam regions | `git show origin/main:api/crawler/engine.py` lines 959-1127 vs HEAD lines 991-1159 | **IDENTICAL**, 169 lines each |
| Line shift | `git diff --numstat origin/main..HEAD -- api/crawler/engine.py`; hunk headers | 44/12 = **+32 net**, last hunk at old line 880 — all additions above seam B's cut |
| Sensitivity table | `measure(src, 991, hi)` for hi in {1105,1106,1147,1148,1159} | **24 / 25 / 28 / 27 / 26**, images `{measured}`, `{both}`, `{both}`, `{measurable}`, `{}` — matches §4.44 |
| §4.44 body anchors | `grep -n "images_measured\|images_measurable" engine.py` | bound at 1105-1106, read at 1148-1149 — as published |
| Gate tally | the 13 files ending at discovery-write-side gate 1; verdict lines | **11 REJECTED, 2 APPROVED** (robots-cap gate 32, panel-discovery gate 4) |
| Code citations | `sed -n` at each cited line | `models/job.py:97,99` `bool \| None`; `sqlite_store.py:197,199` `INTEGER` no default; `:2250-2255` three-state read; `crawl.py:2581` `robots_found = None`; `content_discovery.py:377` the only outside read of `reachable`; `crawl.py:1187` is a docstring |
| Scoring | `grep -n "SITEMAP_MISSING" api/crawler/checkers/registry.py`; `job_store_base.py:369` | `(2, 2)`; `if not page_norm_urls: return 100, 0` |
| TODO pointer at origin/main / gate 5's revision | `git show origin/main:TODO.md` \| `sed -n 580p`; same for `5a8e29d` | both: "- [ ] **The functional specification's other published integers are unchecked.**" |
| TODO pointer at HEAD | `sed -n '580p' TODO.md`; `grep -n "other published integers" TODO.md` | 580 is the new image-flake adjacent; the integers entry is at **599** |
| TODO count | `TODO.md` header; `pytest tests/test_todo_adjacent_count_is_real.py tests/test_spec_test_counts_are_real.py -q` | header **(49)**; five new adjacents; 34 passed |
| Count guard measures the 27 | `pytest tests/test_spec_test_counts_are_real.py --collect-only -q \| grep discovery_writes` | id `test_discovery_writes_what_it_measured.py-27` |
| Pending spec | `ls docs/pending/` | no `2026-12-05_discovery-*` file — folded and deleted |
| Thresholds | `git diff origin/main..HEAD -- docs/thresholds.md` | `_ABSENT_STATUSES` 404/410 row added |
| Issue-code parity | `git diff --name-only origin/main..HEAD -- docs/issue-codes.md frontend/src/data/issueHelp.js api/crawler/checkers/registry.py` | empty — no code changed, no parity change needed |
| Frontend touched | `git diff --name-only origin/main..HEAD -- frontend/` | empty |
| Static scan, added lines | `git diff origin/main..HEAD -- api/ tests/ \| grep '^+' \| grep -E 'eval\(|exec\(|os\.system|subprocess|shell=True|pickle|secret|token|password\|f"SELECT'` | **NONE** |
| Flake test on this run | part of the backend suite | passed — `test_three_oversized_images_are_measured_and_flagged` green |

The code was read again, not merely diffed: `found: bool | None` is set at every return of `fetch_robots` (SSRF `None`, transport `None`, non-200 `False` only for 404/410 else `None`, 200 `True`); `_preflight` reads `.found`; the sitemap is `True` / `False` / `None` by `found` and `reachable`; `SITEMAP_MISSING` is gated on `reachable`; `CrawlResult` fields default to `None`; `_nothing_measured` passes `None`. Behaviour matches §4.52's table and both directions of the adversarial pair.

## Blocking finding

**B1 — the message's TODO locator is false at HEAD, moved by this round's own insertion.**

`6afa470`, gate-5 paragraph:

> The entry is TODO.md:580, "The functional specification's other published
> integers are unchecked", which names "N cases", "N red" and line ranges --
> general, not per-section, present since before this batch, and verified at
> that line by gate 3.

- It was true when written: `git show origin/main:TODO.md | sed -n 580p` and `git show 5a8e29d:TODO.md | sed -n 580p` are both the integers entry. `5a8e29d` is gate 5's own revision, so the gate-6 sentence — "citing TODO.md:580 at both `origin/main` and gate 5's own revision" — remains true because it is explicitly scoped.
- It is false at `HEAD`, the commit the sentence belongs to. `sed -n '580p' TODO.md` is the first line of the new image-HEAD flake adjacent:

  ```
  - [ ] **`test_three_oversized_images_are_measured_and_flagged` asserts a healthy
  ```

  `grep -n "other published integers" TODO.md` gives **599**. The flake entry this round added is 19 lines, all above the integers entry.
- The same paragraph's closing clause — "both places now name the entry so the next reader does not have to find it" — is therefore half false: §4.52 names it by title (still correct), the message names a wrong line.
- This is the class the batch's own lesson is about (a published figure is a status claim about an artifact) and the class gate 1 rejected (`crawl.py:1187`): a present-tense citation a reader will check at the tip and find wrong.

Fix: "TODO.md:580 at origin/main, 599 at this commit" (or drop the number and keep the title). Amend the unpushed message, then re-gate.

## Non-blocking observations

- **N1 — "no sum anywhere" is wider than its meaning.** The new gate-5 bullet ends "…and no sum anywhere." The same message publishes sums 25 lines later: "eleven verdicts are REJECTED and two APPROVED" and, in gate 1's paragraph, "six non-blocking notes. Five were fixed". The intended scope is a gate total, which genuinely is gone; say "no gate total anywhere". Not blocking: the clause it belongs to makes the intent legible.
- **N2 — "None as the default" is true of `CrawlResult`, not `Preflight`.** The work commit and `LEARNINGS.md:334` say "`CrawlResult` and `Preflight` widen to `bool | None` with `None` as the default". `Preflight` has no defaults — its fields are required and its single construction site passes both (`engine.py:564-575`, `:831`). §4.52 correctly scopes the default to `CrawlResult` ("Why `None` is the dataclass default"). Suggest the same split in the two prose copies.
- **N3 — the TODO adjacent entry names four artefacts and claims "five places".** "The published cut (991–1159), the region-sensitivity table, the `SEAMS` tuple …, and the hardcoded low bound …" is four; "requires re-anchoring five places by hand" is five. The fifth is presumably the spec's body sentence, which the list does not name. Name it or drop the count — this round's own lesson is that a sentence containing a number is a claim about a set.
- **N4 — §4.52's "the third gate verified it at the same line" is now unmoored.** The section names the entry by title only, so it is still findable, but "the same line" no longer points at 580. With B1 fixed, prefer "at the line gate 3 used, which this batch moved" or omit the clause.

## The image-HEAD flake (raised by the user, not by a gate)

**This batch cannot cause it.** The failing case is `tests/test_image_head_pass_keeps_its_partials.py:186`, and its only input is a 100 ms wall-clock budget: the module's autouse fixture sets `engine._IMAGE_HEAD_BUDGET_S = 0.1` (line 93) and the healthy-run case requires four respx-mocked HEADs to finish inside it (`engine.py:1982`, `asyncio.wait(..., timeout=...)`). `[None, None, None]` is exactly "the budget expired before any of the four tasks completed" — the same cancellation the module's other classes deliberately provoke. The diff touches none of that: `api/` changes are confined to `CrawlResult`/`Preflight` typing and `_preflight`'s discovery values, both above the image pass and invisible to it, and the new test file does not monkeypatch the budget or the concurrency. The batch's only influence is a few seconds of extra suite runtime, which changes the odds of a scheduler stall, not the cause.

**The suite cannot be called *reliably* green with that test as written.** A failure once in seven full-suite runs is a ~14% flake; any gate can land on it and be forced to re-run a suite whose code is approved. It passed in this gate's run (6971 passed), so this gate reports the suite green; the honest statement is "green on this run, unreliable as a signal". Recording it as TODO adjacent 49 rather than sweeping it is the right call for this batch — raising the healthy-run case's budget is a decision about that file's cancellation cases — but it should be fixed before it costs another gate cycle.

## State

- **Code:** APPROVED, seventh reading, unchanged (`api/` byte-identical to `backup-gate38` and to `dd533a6`).
- **Tests:** green on this run; every figure in §4.52 and the messages that describes shipped behaviour reproduced from its own archive or measured here.
- **Workflow:** pending micro-spec folded and deleted; §4.52 present; thresholds row added; TODO count 49 with its guard green; LEARNINGS and PLAN-V4 rows present; registry/issueHelp untouched; both commits unpushed.
- **Blocking:** B1 only (commit-message locator). Documentation only; no code change and no new test needed.
