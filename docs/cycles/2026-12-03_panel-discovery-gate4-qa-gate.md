# QA Gate 36 — panel discovery states, fourth gate (2026-12-03)

**Verdict: APPROVED.** The component, its tests, its rendering, the four-path
producer account and the workflow are verified. No blocking finding. The
remaining findings are wording/imprecision in the newly written commit messages
and docs, plus the pre-existing items the earlier gates already carried; none
changes a rendered claim about a crawled site.

Range: `13845b6..HEAD`, two commits — `ce68c57` (the fix, the folded spec and
the register updates) and `abc94bd` (the three prior gate reports). The four
earlier SHAs (`7c4ac7c`, `aa26e11`, `36f892a`, `cc1ba47`) and the pre-amend
`9db370f` are dangling and not in the range; the three reports are byte-identical
to their first commits (`fc47b1dd…`, `2f69f4e0…`, `bf6d4904…`).

Working tree clean at start (`git status --porcelain` empty). No stash,
checkout, restore, reset, clean or worktree was run; no tracked file was
touched. The only writes were this file and throwaway probes under
`/Users/davemini/.hermes/cache/scratch/tt-gate36/`.

---

## Paste-ready verdict for Claude Code

```
VERDICT: APPROVED.

Range 13845b6..HEAD: ce68c57 (fix + section 4.51 + registers), abc94bd (the
three gate reports). Backend 6942 passed / 3 skipped / 2 deselected; frontend
437 passed across 56 files; ESLint clean on both changed files; TODO header
43 = 43 items and both count checkers green (33 passed).

The four-path producer list is complete and measured: a pre-column row
(migration sqlite_store.py:197-201), create_job, /scan-page's robots-only
write, and crawl.py:2581. A raised discovery SELECT yields null wrappers, not
found: null. N1 (rescan carve-out), N2 (line 2581) and N3 (not P33) are all
correct as now written.

The component is unchanged in executable code since gate 33 (0 non-comment
lines; only the docstring changed). The tests remain adversarial: the shipped
file against the real pre-fix component is 4 red / 6 green, and seven
independent mutants red at 4/2/4/1/1/3/3 with the expected test names.

No blocking finding and no code change needed. Wording/imprecision at next
touch, none of it changing a claim about a crawled site:

W1. abc94bd "section 4.51 contradicted itself eight lines apart" is wrong: at
    7c4ac7c the false sentence was at 4999 and the Limits paragraph at 5054
    (55 lines); at cc1ba47, 4998-5002 and 5058. The contradiction itself is
    real; the distance is not eight lines.
W2. abc94bd "both cards across ... undefined / 0 and the wrapper-absent case"
    overstates gate 1's probe: robots was probed at true/false/null/absent;
    undefined/0 were sitemap rows, and wrapper-absent is a summary-level
    render. The shared component and the test file cover the behaviour.
W3. abc94bd "byte-identical across all three readings" is true of non-comment
    lines, not file bytes: the component docstring changed (hash 67ca6101…
    to b63c05e9…). The same sentence says only comments changed.
W4. "sitemap_found stays NULL on a single-page rescan" is true but narrower
    than the mechanism: an initial /scan-page audit also leaves it NULL. The
    preceding clause names /scan-page, so nothing is false.
W5. "the migration adds them as INTEGER ... (197-201)" includes two TEXT
    columns (robots_txt_rules 198, sitemap_url_found 200). The found columns
    are 197 and 199; the claim is about those.
W6. "only the string 'false', unreachable because the store casts with bool()"
    — bool('false') is True, so the cast would not sanitise a stored text
    value; the string is unreachable because no writer stores text.
W7. "when /scan-page's own robots fetch raises" — the except at 2579-2581
    also covers check_ai_bot_access and rule parsing; the null path is the
    same line either way.
W8. Test-strength, not shipped behaviour: the two key-absent cases assert the
    negative text absent but not the positive (unlike the null cases, which
    assert both). A component printing "Not recorded" AND "Sitemap found" for
    undefined would pass the two key-absent cases; the shipped neutral arm
    returns before any positive, so the component is correct.

Carried, pre-existing and outside this batch, as gates 22/33/35 left them: the
dangling docs/pending pointers in both docstrings; found=true with url_count 0
printing "0 URLs in sitemap"; a full-crawl robots transport error (and
respect_robots=False) storing False rather than None, so a full crawl can still
print "No robots.txt found" for a fact it did not measure; P5 used in a sense
its index row does not give.

No new dashboard disagreement with a crawled site; the change removes one. Do
not implement any pending spec until it is approved. The batch is approved to
push; commit this gate file with it.
```

---

## 1. Evidence

Every row was produced by a command or probe run in this gate.

| # | Check | Command | Result |
|---|---|---|---|
| 1 | Working tree clean at start | `git status --porcelain` | empty |
| 2 | Cycle range | `git log --oneline origin/main..HEAD` | 2 commits: `abc94bd`, `ce68c57` |
| 3 | Cycle files | `git diff --name-status 13845b6..HEAD` | 9 files, +1269/−70: 3 registers, 3 gate reports, section 4.51, `CategoryPanel.jsx`, new `CategoryPanelDiscovery.test.jsx` |
| 4 | Backend suite | `./venv/bin/python -m pytest tests/ -p no:cacheprovider --tb=short -q` | `6942 passed, 3 skipped, 2 deselected, 22 warnings in 241.91s` |
| 5 | Frontend suite | `cd frontend && npx vitest run` | `Test Files 56 passed (56)` · `Tests 437 passed (437)` |
| 6 | Lint changed files | `npx eslint src/components/CategoryPanel.jsx src/components/__tests__/CategoryPanelDiscovery.test.jsx` | exit 0, no output |
| 7 | TODO arithmetic | parsed `## Adjacent` section at HEAD | header `(43)`, 43 checkbox items |
| 8 | Count checkers | `pytest tests/test_todo_adjacent_count_is_real.py tests/test_spec_test_counts_are_real.py -q` | `33 passed` |
| 9 | Producer — create_job | probe 1: `create_job` then `get_summary` | `robots_txt={'found': None, 'rules': []}` · `sitemap={'found': None, 'url': None, 'url_count': 0}` |
| 10 | Producer — /scan-page shape | probe 2: `update_job(robots_txt_found=False, robots_txt_rules=[])` | `robots_txt={'found': False, …}` · `sitemap={'found': None, …}` |
| 11 | Producer — robots raise | probe 3: `update_job(robots_txt_found=None)` | `robots_txt={'found': None, …}` · `sitemap={'found': None, …}` |
| 12 | Producer — pre-column row | probe 7: base `SCHEMA` → `INSERT` → `init()` migration | `robots_txt={'found': None, …}` · `sitemap={'found': None, …}` |
| 13 | Measured values survive | probes 4/5: `sitemap_found=0` then `=1` with url/count | `False` / `True` with `url` and `url_count` 12 intact |
| 14 | Raised discovery SELECT | probe 6: rename both found columns, then `get_summary` | `robots_txt=None`, `sitemap=None`, no `found` key — wrapper null, card suppressed |
| 15 | Line citation | `nl -ba api/routers/crawl.py` 2553-2586 | `2581` is `robots_found = None`; `2580` is the warning |
| 16 | Migration type | `nl -ba api/services/sqlite_store.py` 194-203 | 197 `robots_txt_found INTEGER`; 198 `robots_txt_rules TEXT`; 199 `sitemap_found INTEGER`; 200 `sitemap_url_found TEXT`; 201 `sitemap_url_count INTEGER` |
| 17 | Single summary builder | `get_summary` definition/callers | one definition at `sqlite_store.py:814`; callers `crawl.py` ×7 and `ai.py:260` |
| 18 | Single-page carve-out | `nl -ba api/routers/crawl.py` 930-939; `engine.py` 594-604 | `/start` persists `sitemap_found=result.sitemap_found` at 937; `_preflight` fetches the sitemap regardless of `single_page` |
| 19 | Component vs gate 33 | `git diff 9db370f..HEAD -- CategoryPanel.jsx` filtered for non-comment lines | `0`; the file hash changed only in its docstring |
| 20 | Test file vs gate 33 | same diff on the test file | 1 hunk, +8/−3, `0` non-comment lines; the test bodies are unchanged |
| 21 | Pre-fix control | shipped test file against `13845b6:CategoryPanel.jsx` | `4 failed | 6 passed (10)`; the four are sitemap null, sitemap key-absent, robots null, robots key-absent |
| 22 | Mutants M2–M8 | scratch copies, anchor count asserted live before each run | M2 4 red, M3 2, M4 4, M5 1, M6 1, M7 3, M8 3, each with the expected test names |
| 23 | Gate-report hashes | `git hash-object` and `git ls-tree` at `aa26e11`, `36f892a`, `cc1ba47`, HEAD | gate 33 `fc47b1dd…` at all; gate 34 `2f69f4e0…` from `36f892a`; gate 35 `bf6d4904…` at HEAD |
| 24 | Current docs search | `git grep` for `2580`, `every single-page audit`, `three paths` outside `docs/cycles/` | none; only `single-page rescan` and the four-path wording |
| 25 | Pending dir | `git ls-tree --name-only HEAD docs/pending/` | 15 `.md`, `.gitkeep`, `OLD/`; no panel-discovery snippet |
| 26 | Static scan | added lines grep for secrets, `eval`/`exec`, `os.system`, `shell=True`, `pickle`, `dangerouslySetInnerHTML` | no code hits; only gate-report prose |
| 27 | Author identity | `git log -6 --format='%h %an <%ae>'`; `git config --get user.name` | `Your Name <you@example.com>` repo-wide — pre-existing, not this batch |

---

## 2. The four-path producer list

Measured, not inferred.

1. **Pre-column row.** The base `crawl_jobs` schema in
   `api/services/job_store_base.py:625-637` has no discovery columns; the
   migration adds them at `sqlite_store.py:197-201` with no default. A row
   inserted before the migration read `(None, None)` (row 12).
2. **`create_job`** inserts 13 columns and none of the five discovery columns
   (`sqlite_store.py:365-390`), so a new job's first `get_summary` has
   `found: null` for both facts (row 9).
3. **`/scan-page`** writes only `robots_txt_found` and `robots_txt_rules` at
   completion (`crawl.py:2707`); `sitemap_found` stays NULL on a rescan (row
   10). The initial `/scan-page` audit takes the same path; the sentence in
   section 4.51 names the rescan because that is the shape the UI calls it.
4. **`crawl.py:2581`** sets `robots_found = None` in the `/scan-page` except
   (rows of 2553-2586; row 11).

The raised discovery SELECT is **not** one of them: with the columns renamed,
`get_summary` returns `robots_txt=None`, `sitemap=None` and no `found` key
(row 14), so `data.summary?.x &&` suppresses the card. No fifth writer exists:
`git grep` finds the discovery fields only in `create_job`, `update_job`,
`get_summary`, the engine's full-crawl `CrawlResult` and the two `/scan-page`
updates; `api/services/redis_store.py` is absent, and `get_summary` has one
definition.

The `INTEGER` citation (W5) and the "single-page rescan" phrasing (W4) are the
only imprecisions; neither changes which rows are NULL.

---

## 3. N1, N2, N3

- **N1** — "sitemap_found stays NULL on a single-page rescan" is true. A
  `/start` audit with `single_page` is not affected: it runs the engine,
  `_preflight` fetches the sitemap regardless of `single_page`
  (`engine.py:594-604`), and `crawl.py:937` persists a bool. Correct as
  written; it does not say "only a rescan", and the preceding clause names
  `/scan-page`.
- **N2** — `crawl.py:2581` is `robots_found = None`; 2580 is the
  `logger.warning`. Verified at HEAD.
- **N3** — Section 4.51 now says "It is **not** P33" and explains the
  distinction (the index row is a truth test on a container, not the field).
  LEARNINGS and the P33 index row agree. No current document calls this P33.

---

## 4. Commit-message claims

Substantive claims verified true: three approvals + three documentation
rejections; the fix's two-way ternaries; the shared three-arm component; the
pre-fix 4-red/6-green result; the seven mutants and their red counts; the two
null producers gate 1 added; the raised-SELECT correction; the TODO duplicate
and 43-item count; the 15 pending files; the frontend 437/56, ESLint and
backend 6942/3/2 figures; the four earlier commits and the recommit reason.

Not literally true, all wording:

- **"eight lines apart"** (W1) — the false sentence and the Limits paragraph
  were ~55 lines apart at `7c4ac7c` (4999 vs 5054) and ~56 at `cc1ba47`
  (4998-5002 vs 5058), not eight. The section did contradict itself.
- **"both cards across ... undefined / 0 and the wrapper-absent case"** (W2)
  — gate 1's matrix probed robots at true/false/null/absent; undefined and 0
  were sitemap rows, and wrapper-absent is a whole-summary state. The shared
  component is what makes the behaviour identical, and the test file covers
  the four arrival shapes on both cards.
- **"byte-identical"** (W3) — true of non-comment lines; the component
  docstring changed at `cc1ba47`/HEAD.
- **"as INTEGER" over 197-201** (W5) — two of the five are TEXT.
- **"when the robots fetch raises"** (W7) — the except also covers the AI-bot
  check and rule parsing.
- **"only the string 'false' ... because bool()"** (W6) — the cast turns a
  stored text `'false'` into `True`, not into a rejection; no writer stores
  text, which is the actual reason it is unreachable.

---

## 5. Component and tests

The component's executable code is unchanged since gate 33: `git diff
9db370f..HEAD` filtered for non-comment lines is empty. The test file's bodies
are unchanged; only its header comment changed.

Adversarial evidence re-measured in this gate:

- Pre-fix control: 4 failed / 6 passed, exactly the null and key-absent cases
  on both cards.
- M2 (neutral arm also prints `missingText`): 4 red — both null cases and the
  key-absent cases.
- M3 (`found === false && !missingText`): 2 red — both false cases.
- M4 (`found !== false`): 4 red — null/key-absent take the found arm.
- M5 (delete sitemap URL + count): 1 red — the true-branch detail test.
- M6 (robots count capped at 10): 1 red — the 40-rule count test.
- M7 (sitemap hardcodes `found={true}`): 3 red — false, null, absent.
- M8 (robots `found !== null`): 3 red — false, null, absent.

Every mutation asserted its anchor count before running and every run reported
a live edit, so no row is a no-op. The only test-strength note is W8.

---

## 6. Workflow and safety

- Micro-spec: folded into `docs/functional-specification.md` §4.51; the
  pending snippet is absent from every commit in the range and from
  `docs/pending/` (15 unrelated `.md` remain). The dangling docstring
  pointers are carried, as gates 30/33/35 left them.
- `docs/thresholds.md`, `docs/issue-codes.md`, `registry.py` and
  `issueHelp.js` are untouched — no numeric bound or issue code changed.
- TODO: both duplicate entries removed, header 43 = 43, note names item 11 /
  gate 22 N2 and item 44 / gate 30 N3. LEARNINGS has the fix log; PLAN-V4.0
  has the worked-examples row.
- Tests: new frontend file; backend suite green; no WP, auth, SSRF or GUI
  structure change. The GUI content change is the explicitly instructed one.
- Static scan: no secrets, no `eval`/`exec`, no `os.system`/`shell=True`, no
  `pickle`, no raw HTML injection.

---

## 7. Non-blocking findings

| # | Finding | Class |
|---|---|---|
| W1 | "eight lines apart" is false; ~55 lines | wording |
| W2 | probe-coverage cross-product overstated | wording |
| W3 | "byte-identical" is non-comment, not file bytes | wording |
| W4 | "rescan" narrower than the /scan-page mechanism | wording |
| W5 | 197-201 range includes TEXT columns | wording |
| W6 | `bool('false')` reasoning | wording |
| W7 | except breadth | wording |
| W8 | key-absent cases do not assert the positive text absent | test-strength, not shipped behaviour |
| C1 | dangling `docs/pending/...` pointers in both docstrings | carried, pre-existing |
| C2 | `found: true` + `url_count: 0` prints "0 URLs in sitemap" | carried, pre-existing |
| C3 | full-crawl robots transport error (and `respect_robots=False`) stores False, so a full crawl can still say "No robots.txt found" for an unmeasured fact | carried, pre-existing — a real defect, but not introduced and outside this batch |
| C4 | P5 used in a sense its index row does not give | carried, pre-existing |
| C5 | commit author `Your Name <you@example.com>` repo-wide | hygiene, pre-existing |

C3 is the only real product defect in this list. It is not a producer of
`found: null` (it is a false, not a null), it predates the batch, and all three
earlier gates left it outside scope; the panel's new neutral state does not
worsen it.

---

## 8. State

- Tracked tree: unchanged; the only new path is this gate file, which is
  untracked until committed.
- No stash, checkout, restore, reset, clean or worktree; all probes ran on
  `git archive` copies under
  `/Users/davemini/.hermes/cache/scratch/tt-gate36/`.
- The batch is APPROVED for push. Do not implement any pending spec until it
  is approved. No next item should be taken up until this gate file is
  committed with the batch.
