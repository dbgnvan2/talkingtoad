# QA gate 5 — §4.52 discovery write-side tri-state

**Range:** `origin/main..HEAD` = `5a8e29d` (fix) + `0ea7817` (four gate reports)
**Gate run:** 2026-12-07 12:32 MST, from `/Users/davemini/ProjectsMini1/TalkingToad`
**Verdict:** **REJECTED** — code APPROVED and unchanged across five readings; four published claims do not survive measurement. Documentation only; no code change and no new test needed for B1-B4.

---

## Paste-ready block for Claude Code

```
QA GATE 5 on §4.52 (origin/main..HEAD = 5a8e29d + 0ea7817): REJECTED — code APPROVED, prose only.

The code is approved for the fifth time and is unchanged: `git diff backup-gate38
HEAD -- api/` is empty, `git diff dd533a6 HEAD -- api/` is empty. Backend 6971
passed / 3 skipped / 2 deselected in 245.97s; frontend 437 passed / 56 files.
Every figure in §4.52 that describes the shipped behaviour reproduces: 27 tests
collected, partition 14+4+6+2+1, pre-fix 21 failed / 6 passed (five guards +
membership pin), seam B 26/10/23/3 with old 959-1127 byte-identical to new
991-1159, gate tally 11 REJECTED / 2 APPROVED.

Four blocking findings, all prose:

B1. LEARNINGS.md:336 (and both commit messages) file "exactly the five guards"
    under "an enumeration that was short the day it was written". It was not
    short; it was right. Measured here: `784dcaa` + `dd533a6`'s 24-case test
    file + `_ABSENT_STATUSES` declared gives 19 failed / 5 passed — 19+5 = 24,
    one run, and `dd533a6`'s own §4.52 published "fails 19 of 24 and passes
    exactly the five true-positive guards". Gate 4's evidence table
    (...-gate4-qa-gate.md:140) marks this exact example "Yes — true of an
    earlier version". It is the same 24-case measurement as "19 of 24", i.e.
    shape one, not shape two. As written the paragraph asserts the one thing it
    was told not to assert: that five was wrong for the 24-case file. It also
    contradicts its own definition of shape two ("no earlier version to blame
    and nothing to re-measure") — the earlier version is named one clause above.

B2. §4.52:5194 (and 5a8e29d's message) say the 21/6 probe gap "is carried in
    TODO.md with the document's other unguarded integers". No such entry
    exists. TODO.md's four §4.52 adjacents are the SSRF-refusal reporting
    branch, `check_ai_bot_access`, the `robots_txt_not_found` log name and the
    seam apparatus (count 44 -> 48). The only unguarded-integer entry is
    G14-O1 (TODO.md:804), which is §4.48's mutation probes and names different
    figures. A pointer to a record that was never written.

B3. 0ea7817 says "`git diff backup-gate38 HEAD -- api/ tests/` is empty". It is
    not: one word in the test class docstring, "One case per row" -> "At least
    one case per row" (the fix for gate 4's O1). `git diff backup-gate38 HEAD
    -- api/` alone is empty; the command as published is not.

B4. LEARNINGS.md:336 says "the three gates this fix needed after the code was
    approved". Four gates rejected this batch (gate 1, 2, 3, 4 — all committed,
    all REJECTED), and 5a8e29d's own message says "four gates rejected the batch
    anyway". The number is the pre-gate-4 count: gate 4 quoted the same sentence
    from `e664f84` as "three gates" when three gate files existed. If the intent
    was "the three gates after gate 1 approved the code", the sentence has to
    say so; as published it counts the gates the fix needed.

Non-blocking: §4.52:5190's "the gate before this one" now reads as gate 4 at
HEAD (gate 2 found that shape); the LEARNINGS title's "wherever the crawl also
reached a page" is looser than the spec's "the start URL is itself among the
crawled pages" (true in the case it describes; the body carries the spec's
clause verbatim); `_ABSENT_STATUSES` is a frozenset in code and written as a set
literal in the messages.

Do not implement the next pending spec until this batch is approved.
```

---

## What was checked

Read-only throughout. No `git stash/checkout/restore/reset/clean`, no worktree. Pre-fix trees were
built with `git archive <ref> | tar -x` into `$S` outside the repo.

| Claim | Command | Result |
|---|---|---|
| Range | `git log --oneline origin/main..HEAD` | `0ea7817`, `5a8e29d` — two commits, both unpushed |
| Code unchanged since gate 2 | `git diff backup-gate38 HEAD -- api/` / `-- api/ tests/` | api/ **empty**; api/+tests/ **13 lines** — one docstring word (B3) |
| Code unchanged since `dd533a6` | `git diff dd533a6 HEAD -- api/` | empty |
| Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | **6971 passed, 3 skipped, 2 deselected** in 245.97s — matches the message |
| Frontend suite | `cd frontend && npx vitest run` | **437 passed / 56 files** — matches; no frontend file in the range |
| New test file size | `pytest tests/test_discovery_writes_what_it_measured.py --collect-only -q` | **27 collected** |
| Test partition | same, by class | robots 14, sitemap 4, cross-layer 6, never-started 2, AST 1 = **27** |
| Pre-fix figure | `784dcaa` archive + HEAD's test file + `_ABSENT_STATUSES` appended | **21 failed, 6 passed** |
| Which six pass | same, `-v` | parsed 200, 404, 410, parsed sitemap, reached-and-absent, **membership pin** — the five guards + the pin, exactly as §4.52 says |
| 24-case figure's provenance | `784dcaa` archive + `dd533a6`'s test file + constant | **19 failed, 5 passed** (24 collected) — the "19 of 24" and "five guards" are one run (B1) |
| Test-count guard | `_claims()` executed in-process | 17 claims; `('test_discovery_writes_what_it_measured.py', 27)` present; `test_spec_test_counts_are_real.py` collects **20** |
| Guard's unread forms | `tests/test_spec_test_counts_are_real.py` docstring | names three: "N cases", "N red", line ranges — as §4.52:5187 says |
| Seam B figures | `./venv/bin/python tests/tools/measure_seams.py` | B = crossing 26 / read-by-finish 10 / written-below 23 / handover-safe 3, spec row `991-1159` |
| Seam re-anchor | `git show 784dcaa:api/crawler/engine.py \| sed -n '959,1127p'` vs `sed -n '991,1159p'` | `diff` empty, both 169 lines — byte-identical |
| "second batch" | spec's published cut across revisions | 835-949 -> 959-1127 at `3edbbcf` -> 991-1159 here; no `engine.py` commit between `3edbbcf` and HEAD — the parenthetical is true |
| robots storage | `git diff 784dcaa 5a8e29d -- api/crawler/robots.py` | `found=True` on a parsed 200, `False` only for `_ABSENT_STATUSES = frozenset({404, 410})`, `None` for SSRF, transport and every other non-200; all four return sites name it |
| Engine reads it | `engine.py:627` | `_robots_found = robots_data.found if robots_data is not None else None` — `respect_robots=False` stores `None` |
| Sitemap tri-state + issue gate | `engine.py:645-651`, `:826` | `True`/`False`/`None` from `found`/`reachable`; `SITEMAP_MISSING` now `and sitemap_result.reachable` |
| `SITEMAP_MISSING` scoring | `checkers/registry.py:242` | `(2, 2)` — as published |
| Health-score condition | `job_store_base.py:339-370` | averages over `page_norm_urls`; `if not page_norm_urls: return 100, 0` — the spec's condition and the LEARNINGS body both hold |
| Prevalence / Site Hygiene | `api/services/prevalence.py` | both derive from issue rows; suppressing the issue removes the row — Limits bullet correct |
| Spec's `file:line` refs | `sqlite_store.py` / `crawl.py` / `job.py` | `:197`, `:199` INTEGER no default; `:2250-2255` tri-state read; `/scan-page` `None` at `crawl.py:2581`; `job.py:97,99` `bool \| None` — all true |
| Reachability consumer | `grep -rn "\.reachable" api/` | only `content_discovery.py:377` outside this change |
| Adjacent: swallowed AI-bot crash | `engine.py:600-604`, `:771-776` | `robots_data` stays `None` when `respect_robots=False`; `except Exception` around the call — Limits bullet correct |
| Adjacent: refusal reported | `sitemap.py:375-380` | refusal returns `(None, True)` -> `reachable=True` -> `SITEMAP_MISSING` still emitted — Limits bullet correct |
| Gate tally | verdicts of the 13 files to gate 1 | **11 REJECTED, 2 APPROVED** (robots-cap 32, panel-discovery 4) — matches |
| "all eleven say code approved" | gate 3 report, line 38 | confirmed |
| TODO adjacent count | `git diff 784dcaa 5a8e29d -- TODO.md` | `(44)` -> `(48)`, four §4.52 bullets added |
| Static scan, added lines | `git diff 784dcaa HEAD` filtered for `os.system`, `shell=True`, `eval(`, `exec(`, `pickle`, credentials | **no matches** |

---

## Findings

### Blocking

**B1 — "exactly the five guards" is filed under the shape it does not belong to.**
`LEARNINGS.md:336` now splits the rejected claims into a **stale measurement** ("19 of 24" was
measured on a 24-case version and left in place after the file grew to 27) and **enumerations that
were short the day they were written**, and puts "exactly the five guards" in the second list:
"'exactly the five guards' counted five survivors where six survive."

Measured in this gate, on a `784dcaa` archive: `dd533a6`'s 24-case test file with
`_ABSENT_STATUSES` declared gives **19 failed / 5 passed**. `19 + 5 = 24` — the two figures are a
single run over the one artefact. `dd533a6`'s own §4.52 published "the file fails 19 of 24 and
passes exactly the five true-positive guards", which is what that run says. Gate 4's evidence table
(`2026-12-05_discovery-write-side-gate4-qa-gate.md:140`) marks this exact example **"Yes — true of
an earlier version"**, and gate 4 named only "one case per row" and "exactly these forms" as never
having been true. So five was not short; it was exactly right, on the file it was taken from, and
the re-wording at `44b906e` ("its first 24 cases") is what made the sentence false — shape one.

The misplacement also contradicts the paragraph's own definition of shape two: "there is no earlier
version to blame and nothing to re-measure", while the earlier version is named in the sentence
immediately above and can be re-measured (this gate did).

Same error in both commit messages: `5a8e29d` ("'exactly the five guards' where six survive") and
`0ea7817` (same sentence). Fix: move the example into the stale-measurement list with "19 of 24"
and say the two are halves of one 24-case run, or state which writing was short.

**B2 — the probe gap is said to be carried in TODO.md; it is not there.**
§4.52:5194 says "The remaining gap — a probe measurement nothing re-runs — is carried in TODO.md
with the document's other unguarded integers", and `5a8e29d`'s message says the same. `TODO.md`
has four §4.52 adjacents (SSRF-refusal reporting branch, `check_ai_bot_access`, the
`robots_txt_not_found` name, the seam apparatus) and no entry for the 21/6 probe. The nearest
neighbour, `G14-O1` (`TODO.md:804`), is §4.48's mutation probes and publishes different figures.
This is the same class as gate 1's wrong `file:line` citation: a pointer to a record the reader
cannot find.

**B3 — `git diff backup-gate38 HEAD -- api/ tests/` is not empty.**
`0ea7817`'s last paragraph publishes that command with the output "is empty". It emits a 13-line
diff: `tests/test_discovery_writes_what_it_measured.py` line 104, "One case per row" -> "At least
one case per row" — the fix for gate 4's O1, made in the same round that wrote the sentence.
`-- api/` on its own is empty (verified), as is `dd533a6..HEAD -- api/`. Fix: name `api/` only, or
say "one docstring word in tests/".

**B4 — "the three gates this fix needed" is a three-gate count in a four-gate batch.**
`LEARNINGS.md:336`. Four gates rejected this batch — `2026-12-05_discovery-write-side-qa-gate.md`
and `-gate2/3/4-qa-gate.md`, all `VERDICT: REJECTED` — and `5a8e29d`'s own message says "four gates
rejected the batch anyway, every one of them on a published sentence". The number did not move when
gate 4 was added: gate 4 quotes the same sentence from `e664f84` as "three gates" at a point when
three gate files existed. If the intended reading is "the three gates after gate 1's approval",
the sentence needs that qualifier; as written it counts the gates the fix needed, which is four.

### Non-blocking

- **N1.** §4.52:5190's "the gate before this one found exactly that shape" now reads as gate 4 at
  HEAD; the gate that found the 24-case probe figure was gate 2. It was true in the round that
  wrote it (gate 3's round) and gate 4 interpreted it that way (its §2). A self-reference that
  drifts with every gate — worth replacing with the gate's name when next touched.
- **N2.** The LEARNINGS title now reads "charged the health score for it wherever the crawl also
  reached a page"; the spec and the entry's body say "the start URL is itself among the crawled
  pages". In the case the entry describes (sitemap discovery failed, page crawl succeeded) the
  start URL was necessarily fetched, so the title is true there; it is not the spec's clause.
- **N3.** `_ABSENT_STATUSES = {404, 410}` in the messages and `frozenset({404, 410})` in code. The
  membership is the claim; the container is cosmetic.
- **N4.** Both commits are unpushed. Expected while the batch is unapproved — noted so the push
  step is not mistaken for done.

---

## State

- Code, tests, thresholds, registry, seam apparatus: approved. Nothing in `api/` has changed since
  gate 2; nothing at all since `dd533a6`.
- Prose: four blocking findings, all in files already edited this round (`LEARNINGS.md`, §4.52,
  and the two commit messages). None requires a test.
- This is the fifth gate on a batch whose code was approved at the first reading, and the fifth
  rejection on prose. Every finding is a status claim about an artifact: a count of gates, a count
  of survivors, a pointer to a TODO entry, and the output of a published command. Three of the four
  are figures that were true at an earlier revision and were not re-counted in the round that
  changed the artifact — the first shape the entry itself names.
