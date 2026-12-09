---
status: current
last_reviewed: 2026-09-03
---
# TalkingToad — TODO (the live plan)

Four phases, agreed 2026-09-02 ("I want this to be a great app"). Per-sweep deferrals and the
completed-features ledger live in [`docs/TODO-ARCHIVE.md`](docs/TODO-ARCHIVE.md); items from
there that the plan schedules are restated below under their phase.

## ⚠️ CRITICAL CONSTRAINTS

**DO NOT IMPLEMENT URL CHANGES VIA WP API:** the WordPress REST API is not reliable for
operations that change URLs (slugs, permalinks, redirects). Any URL-related fix is manual.

**DO NOT AUTOMATE IMAGE LINK UPDATES IN POSTS/PAGES:** optimisation uploads a new file; the
user replaces the old image in the post by hand.

## Phase 1 — close the two holes that undercut trust

- [x] **Rate limits are real bounds** (2026-09-02). Limiter keyed on the bearer token's hash, not
  the client-controlled forwarded address; limit strings are constants; first 429 tests in the
  repo (`tests/test_rate_limits.py`).
- [x] **The rulebook no longer points at files that do not exist** (2026-09-02). `CLAUDE.md` and
  `LEARNINGS.md` carried their own rules and a pattern index.
- [x] **TODO.md is the live plan** (2026-09-02). Deferrals archived.

## Phase 2 — the education layer (V4)

- [x] **Style guide** — `docs/explanation-style-guide.md` (2026-09-02).
- [x] **Every issue code carries the seven-part explainer** — all 170, in
  `frontend/src/data/issueHelp.json` (authored) with the Python copy generated (2026-09-02).
- [x] **Completeness + substance guards** — `tests/test_issue_help_completeness.py` (2026-09-02).
- [x] **Rendered** in `IssueHelpPanel` and the PDF help box (2026-09-02).
- [x] **Retired confidence vocabulary gone**; `LEGACY_VOCABULARY` is empty (2026-09-02).
- [x] **Owner read-through** — done 2026-09-03. Owner: "I'm happy with the explanations." The V4 content pass is closed; the ~120 pre-2026-05 codes it was
  scoped to backfill were completed in Phase 2.
> **Panel explainers** for the non-issue features are Phase 7 below — verified
> 2026-09-03 that four of the six panels have none.

## Phase 3 — reliability of the happy path

- [x] **Playwright happy path** in CI (`frontend/e2e/happy-path.spec.js`, job `e2e`) — 2026-09-02.
- [x] **CI builds the Docker image** (job `docker`) — 2026-09-02.
- [x] **Concurrent-crawl politeness guard** — 409 `CRAWL_IN_PROGRESS_FOR_DOMAIN` — 2026-09-02.
- [x] **Four auth-only routes** have contract tests — 2026-09-02.
- [x] **Placeholder constraints** are real tests (`tests/test_scan_constraints.py`) — 2026-09-02.
- [x] **Persistent PDF export options** — 2026-09-02.

## Phase 4 — three features with real user value

- [x] **Striking-distance pages** (PB3; band 5–15, floor 50, per the original spec) — 2026-09-02.
- [x] **Compare card** with struck-through delta and reason — 2026-09-02.
- [x] **Re-check all pages in place** and the **WordPress audit** button — 2026-09-02.
- [x] **Fix Focus third state** `not_checked` — 2026-09-02.
## Phase 5 — the numbers on screen disagree with each other (4 — ALL DONE)

Every item here is a contradiction the operator can see: two figures about the same thing that
do not match. That is the most expensive kind of defect this app has, because it costs trust in
the figures that *are* right. Do these first.

- [x] **P5.1 — the inline fix path could not succeed for any code** (2026-09-03). The item as
  written was stale: `8d96b6d` (2026-08-10) had already put `TITLE_H1_MISMATCH` in the backend
  map and removed the parity exclusion. The conclusion was right and understated. `apply-one`
  handed `apply_fix` a record with no `field` and no `wp_post_id`, so **all ten** codes the panel
  offers returned `No fix spec for field ''`; and `/wp-value` returned `value` while both
  consumers read `current_value`, so the editor opened blank. Both suites were green throughout —
  no success-path pytest existed, and every vitest mock was written from the component, so it
  agreed with the component about a key the server never sent (P27). Fixed: the backend derives
  the field from `_CODE_TO_FIELD` and ignores any body `field`, resolves the post, and returns
  400 `CODE_NOT_FIXABLE` / 404 `POST_NOT_FOUND` / 400 `UNKNOWN_FIELD`; `wp-value` returns
  `current_value`; vitest mocks come from one fixture pinned to the live endpoint.
  `tests/test_inline_fix_contract.py` (14 tests), every guard verified red by deleting the code
  it guards.
  - [x] **P5.1b** (folded in on owner approval) — `NOT_IN_SITEMAP` and `JSON_LD_MISSING` never
    reached their one-click branch, because it was gated on a `predefinedValue` prop that
    `Results.jsx` (the only call site) never passed. `wp-value` now publishes
    `predefined_value` from `PREDEFINED_FIX_VALUES` and the panel switches mode on it;
    `apply_fix` fills a blank proposal from that constant **keyed on the field**, so it can
    never rescue a blank `seo_title` from the guard that stops an empty write clearing live
    content.
  - *Cold sweep found 8 further findings in the fix itself — all fixed and mutation-verified,
    logged in `LEARNINGS.md`.* The two worth remembering: the blank→constant substitution had
    been put in the **shared** `apply_fix`, which silently changed the batch path (a stored fix
    whose value an operator deliberately cleared would have started applying the default); and
    the predefined-value tests read `PREDEFINED_FIX_VALUES` for their oracle, so flipping
    `sitemap_include` to `"never"` — which would make the one-click fix *exclude* the page from
    the sitemap — left all 4997 tests green.
  - **Deliberately not fixed:** `FixInlinePanel.jsx`'s fallback description
    `` `This will set the value to "${predefined}"…` `` is unreachable today, because
    `PREDEFINED_DESCRIPTIONS` covers both fields that can produce a non-null `predefined_value`.
    Kept as the defensive default for a third predetermined field; it is not claimed as tested.
- [x] **P5.2 — stored counts beside a scored score** (2026-09-04). Five surfaces, not two, and the
  symptom was worse than "two figures disagree": a category **tile is a button**, and at
  `info_detail="key"` the `metadata` tile read **2** and opened an **empty list**. Measured, not
  inferred. The PDF was worse still — `get_pages_with_issue_counts` defaults to `"all"` and three
  of its four callers omitted the argument, so the per-page row reported `info_excluded: 0` on a
  job that excluded three rows: a disclosure field asserting the opposite of the truth rather than
  staying silent (P12/P24). Fixed: `by_category_scored` / `by_category_excluded` beside the stored
  `by_category` (reconciling per category); tiles render the scored count **with** a "+N not
  scored" line, because a bare 0 is what a clean category looks like (P31); every caller passes
  the level, pinned by a structural test; the PDF prints per-page `(+N excluded)` and
  `5 (2 scored)` for its total, the phrasing the Results panel already used (P16); Excel counts
  the scored map. One SQL predicate (`_kept_info_sql`) for every count query in the store.
  13 mutations verified red — including the two wrong fixes: redefining `by_category` as scored,
  and showing the scored count with no disclosure.
  - *Caught by mutation, not review:* the first version of the PDF test asserted the **count** and
    the store's disclosure field, so deleting the rendered "(+N excluded)" line left it green. It
    now seeds a second page whose per-page figures differ from the site total, so the assertion
    cannot be satisfied by the dashboard's line.
  - *Cold sweep found 7 more, all real, all fixed.* The serious one: `_kept_info_sql` — the SQL
    restatement of `info_row_excluded` — **omitted the Python's `impact >= 4` clause**, so the fix
    re-created the very defect it was closing for the 4,860 live rows that are `severity='info'`
    with impact ≥ 4. Its docstring claimed it mirrored the Python and cited a test that did not
    exist; there is now a grid test executing both through SQLite. The By Page half had shipped
    with the same hole on 2026-09-01. Also: a **sixth** surface (the PDF's own category table),
    found by grepping the field rather than re-reading this ticket; and passing the level into the
    advisor's membership check moved a `limit=50` window, so a URL that validated before the change
    400'd after — a P9 underneath (membership was answered over the top 50 pages of a 500-page
    crawl), now fixed and tested.
- [x] **P5.2b — `PHASE_1_CATEGORIES` contained `duplicate`** (closed 2026-09-05). Now derived:
  `frozenset(spec.category for spec in _CATALOGUE.values())`. Two parity tests assert both
  directions plus a third against a vacuously-empty derivation. Noted while doing it: because
  every emitted category is in the set, the CSV export's `phase` column is constant `"1"` —
  true before this change, and a contract question of its own (below).
- [x] **P5.3 — the filter agreed with the score and never said so** (2026-09-04). The premise was
  stale for the third item running: the store has filtered on the kept info count since
  2026-09-01. What it did instead was quieter and, by this repo's own rule, worse — at `key` a
  page with two findings **vanished from a filtered list** and the response carried no
  `info_detail`, no `hidden`, no count (P31). Three defects behind it: `/pages` was the one list
  endpoint with no `info_filtered` and no reveal override; `issue_counts.info_excluded` had been
  on every row since 2026-09-01 with **no component reading it** (P25), so a fully-excluded page
  rendered identically to a clean one; and `?min_severity=bogus` returned 200 meaning
  "everything" (P14). Fixed with `info_filtered {hidden, by_tier, info_detail, pages_hidden}`,
  the reveal-only `?info_detail=`, 422 `INVALID_SEVERITY`, and By Page / Top 10 disclosures.
  11 mutations verified red.
  - The structural test (no allowlist) also caught **`/page-priority`** rendering per-page
    `health_score` without naming the level — LEARNINGS open risk (1) arriving verbatim, now
    **CLOSED** there.
  - *First cycle gated by an external reviewer, and it earned it:* the gate caught me
    **overwriting `ByPagePanel.test.jsx`** and silently deleting its two E5/P8 citability tests
    (a green suite cannot tell you a test was removed — restored); a **contradiction inside my own
    approved spec** (§3.4 asked Top10Pages to disclose on `pages_hidden > 0`, which §3.1 of the
    same document fixes at 0 in exactly that case — reimplemented against `hidden` and the spec
    amended at the fold); and a **false claim in a commit message** ("recorded in TODO" for
    something never recorded — this bullet is that record).
- [x] **P5.3b — the unused `React` import** (closed 2026-09-05). The item named one file; the
  pattern was **23**, against 27 components that already shipped without it. Removed from all 23
  — the class, not the instance — verified by `vitest` (396 green) and a real `npm run build`.
- [x] **P5.4 — prevalence judged an old job by today's catalogue** (2026-09-04). `compute_prevalence`
  took `(code, url)` pairs, so the stored impact and severity were **discarded at the boundary**
  and everything was re-derived from `_CATALOGUE`/`derive_impact` while the lists, the counts and
  the health score used the stored value. Both recalibration directions measured; the upward one
  is worse — prevalence *names a code that appears in no list*, the "quick win you cannot find"
  that `_prevalence_for_display` was written to prevent. And it was **already firing on live
  data**: six §7-deleted codes hold 4,559 rows (`OG_IMAGE_MISSING` 1474, `OG_DESC_MISSING` 1188,
  `SCHEMA_MISSING` 1025, …) that the lists show, `by_severity` counts and the score charges, and
  prevalence dropped on `_CATALOGUE.get(code) is None`. **Decision: the stored value wins** — the
  principle `scoring_model_version` and `ISSUE_EMISSION_VERSION` already encode. 6 mutations
  verified red, plus one the gate ran itself.
  - *Superseded, not quietly flipped:* `test_e4_1b_unknown_code_ignored_not_crashed` asserted
    `prev == []` for an unknown code. That expectation **was** the defect; rewritten in place with
    the reason and the live row counts, keeping its "must not crash" half.
  - *One mutation survived the first pass:* `severity=spec.severity if spec else severity` —
    keeping the catalogue for known codes — passed all 28 tests, because the only severity
    assertion used a code the catalogue had *forgotten* and so exercised just the `else` branch.
    Test 4.5c now covers a known code whose stored severity differs.
- [x] **P5.4b — `_CATALOGUE[code].severity` was a hand-kept literal** (surfaced 2026-09-04 by the
  P5.4 spec §6, recorded here at the gate's request). Nothing pins it to
  `severity_from_impact(derive_impact(code))`; all 170 agree today by convention alone.
  `test_issue_help_completeness` pins *issueHelp* to the derived value, so the catalogue's own
  field is the third copy of one rule and the only untested one (P13, and LEARNINGS checklist 17).
  **Closed 2026-09-05:** `test_r5_severity.py` now pins all 170, with an adversarial half that
  fails if the comparison ever becomes the derivation against itself. `test_r5_severity.py`'s own
  docstring claimed such a parity test already existed — it did not, and the claim is corrected.

## Phase 6 — things the app knows and does not say (3 — ALL DONE)

Disclosure gaps. Each is a fact already computed and then dropped — the P25 shape this codebase
keeps hitting, and the reason four separate bugs this week were invisible until someone looked
in SQLite.

- [x] **P6.1 — a single-page scan scored 100 and called itself comparable** (2026-09-04). The
  item was right and stopped one step short. `checks_not_run` reached one UI — the Page Audit
  re-check banner, and even there only its *reason* sentence. Worse, `health_score_basis` did not
  omit the fact but **asserted the opposite**: `categories_unscored: []`, `comparable: true` on a
  job where 24 checks could not run, because it reasons about analysis *categories* and a
  single-page scan runs every category over one page. Measured consequence: a one-page scan
  reported a **+4 health improvement** against a ten-page crawl of the same site — the exact false
  comparison `comparable` exists to prevent. Fixed: `page_scope`/`pages_scored` on the basis, a
  fourth `/comparison` refusal, `checks_not_run` in the summary (absent — not `[]` — on a full
  crawl), and a Results banner with the count and names on demand. 11 mutations verified red,
  including the blanket "single-page never compares" ban, which passes the cross-scope test and
  silently kills the rescan before/after.
  - *The gate's non-blocking finding, fixed rather than commented:* the first implementation
    re-derived the code list inside `sqlite_store` and wrote a **differently worded** reason
    sentence, so one fact reached two surfaces in two phrasings. The registry's own comment beside
    `needs_full_crawl` already said "do not mirror the list anywhere else". Both now live in the
    registry, pinned by a behavioural test and a structural one.
- [x] **P6.2 — `rechecked` was a field no consumer read** (2026-09-04). Two fields share the
  name: `fix_focus.py`'s **string** `"not_checked"`, which `FixFocusPanel` genuinely renders,
  and the rescan response's **boolean** on issue rows, which nothing has ever read — that
  response reaches the UI through a banner rendering four *code lists*, never per-issue rows.
  It was also derivable on every row: carry-over is defined as "code in `needs_full_crawl`"
  and an unrunnable code can never be newly found, so the flag was a per-row copy of a
  code-level fact. Deleted, with its `docs/api.md` and functional-spec lines. A test asserted
  it *for* the missing consumer — its message read "so the panel cannot distinguish a
  re-checked finding from a carried-over one", a dependency that never held; it keeps the real
  assertion (presence) and loses the claim. 4 mutations verified red, including the
  `grep -r rechecked` sweep that would delete the live Fix Focus string.
- [ ] **P6.2b — the persistent Page Audit drawer cannot distinguish a carried-over finding
  from a re-checked one** (surfaced 2026-09-04 by P6.2; transcribed here at the gate's
  request). Measured: after a rescan, `/pages/issues` returns
  `H1_MISSING -> {'scored': True}` and `ORPHAN_PAGE -> {'scored': True}` — identical keys,
  though only one was re-evaluated. The re-check banner says so but is **transient**: dismiss
  it or reopen the drawer and the disclosure is gone. Deliberately NOT fixed in P6.2: the
  drawer also serves full-crawl jobs, where `needs_full_crawl` codes *were* checked, so "when
  was this row last evaluated, and by what kind of scan" is genuine per-row state stored
  nowhere. Adding it is a schema change to the `issues` table — the same reasoning
  `docs/TODO-ARCHIVE.md` applied to the Fix Focus third state. **Done when:** a finding the
  last scan could not evaluate is distinguishable in the drawer, or the decision not to store
  that is recorded with its reason.

- [x] **P6.3 — the performance ingest lost clicks and said it ingested them** (2026-09-04).
  Measured: one crawled page, three GSC rows (two folding onto it with 100 and 50 clicks, one
  matching nothing) → `ingested: 3`, the unmatched row stored under a key page-priority never
  reads, and the folded rows written as `(50, 500)` on a page that earned 150 and 1500. The
  sibling `/api/performance/ingest` already held unmatched URLs out — its comment states the
  exact reasoning the GSC path violated (P16) — but probing showed **the fold is wrong on both
  paths identically**, so one shared `fold_performance_rows` serves both. Arithmetic per field
  kind: counts add, rates recompute from the summed parts, position is impression-weighted, a
  field no source carried stays `None`. `/api/gsc/ingest` now returns `received`/`matched`/
  `ingested`/`unmatched_urls`/`invalid_urls`/`folded_urls`. 8 mutations verified red.
  - *The riskiest part was the read-merge, not the fold.* The bundle path's carry-forward for
    omitted sections ran per page, before folding, so a carried GA4 value would be summed once
    per folding URL (40 → 80, reproduced). It now runs once per folded row.
  - *Two pre-existing tests were passing **because** of the orphan write* — they seeded no
    crawled pages, so the test named "writes records to the ledger" was exercising the raw-URL
    fallback rather than the join it claims to test. Seeded, with the reason.
- [ ] **P6.3b — `gsc_ctr_mo` and `gsc_avg_position_mo` cannot express "no denominator"**
  (deferred 2026-09-04 from P6.3 §3.1; transcribed here at the gate's request). They are bare
  `float`s defaulting to `0.0`, and every consumer does arithmetic on them, so a fold with zero
  impressions writes `0.0` — "measured, and it was zero" — where `ga4_engagement_rate_mo`
  (`float | None`) can say `None`. Widening them is a contract change across the model, the
  ledger schema and the readers. Pinned meanwhile by
  `test_gsc_ctr_with_no_impressions_stays_zero_deliberately`, so it reads as a decision.
  **Done when:** the two fields can express "unmeasured", or the 0.0 is documented as the
  contract with its reason.
- [x] **P6.3c — the misfiled ledger rows are re-keyed** (closed 2026-09-05). **The deferral's
  premise was wrong and I never measured it.** "Invisible" was true; "rather than wrong" was not.
  Of 344 distinct ledger URLs, 242 were GSC data for pages that DO exist in the crawl, stored
  under the raw spelling — the app held that data and showed none of it.
  `scripts/migrate_rekey_performance_ledger.py` re-keys, never deletes, merges collisions through
  the shipped `fold_performance_rows`, and is dry-run by default. Applied: 395 rows onto 394 keys,
  9 merges, clicks and impressions conserved exactly, readable rows **60 → 445**.
  Two things the dry run caught that review had not: the target among several crawled spellings
  was being chosen by cursor order (it had picked a 3-job spelling over a 65-job one), and the
  hand-rolled merge took `gsc_top_queries` from one slice instead of folding them.

## Phase 7 — the V4 second half (1 — ALL DONE)

- [x] **P7.1 — panel explainers for the non-issue features** (2026-09-04). Verified by counting,
  not by trusting: `GEOReportPanel` 2, `GSCInsightsPanel` 1, and **zero** on the four named.
  The structural guard then found two the item had not listed — `PagePriorityPanel` and
  `FixFocusPanel` also hand-wrote the block. So there were **five** copies, and their labels had
  **already drifted** ("Why it matters" / "Good vs. bad" / "How to use it" in FixFocusPanel),
  which is a better argument for a shared component than the one the spec made. One home for the
  labels (`PanelExplainer.jsx`) and one for the copy (`panelHelp.json`), nine panels registered.
  The spec also had an error I corrected while implementing: it registered a `geo-report` panel
  that does not exist — `GEOReportPanel` has two distinct sub-tools (a GEO FAQ generator working
  from your settings, and an entity-schema factory), both different from `FaqSchemaModal`, which
  works only from answers already in the page HTML.
  - *The line that matters most:* batch optimisation uploads NEW files and your pages keep
    serving the old ones until you swap each by hand. Without it an operator watching a green
    progress bar reasonably concludes the site got faster. The vitest asserts that sentence.
  - *Gate finding acted on:* the id check ran one way only, so an entry no panel renders would
    have passed everything. Both directions now, mutation-verified.

## Phase 8 — engineering debt with no user symptom (4 — ALL DONE)

Real, worth doing, and nothing breaks tomorrow if they wait.

- [x] **P8.1 — a second writer silently un-did the first one's ticks** (2026-09-04). Measured:
  two panels each un-ticking a different item left `{'H1_MISSING': 'checked'}` — tab B's stale
  write restored what tab A had cleared. The likelier trigger needs one person: `verify-page`
  held the snapshot across a live re-crawl. Fixed with `store.mutate_fix_focus` (read-modify-write
  inside `BEGIN IMMEDIATE`) **and** by moving the rescan outside the lock — that half is about
  ordering, and a correct lock around a stale read still loses the tick.
  - *Gate finding, fixed:* `regenerate` still merged the copy it read at request start. My
    structural guard could not see it because the write lived inside the exempt builder, and the
    exemption's reason ("a first build has nothing to lose") does not cover a rebuild that merges
    state.
- [x] **P8.2 — the walk stopped at the first card, not the right one** (2026-09-04). Two anchors
  to one href split across nested cards reported **`[]`** — the finding disappeared. The choice
  was made by `break`, not by a rule. Now the container is the innermost card that *contains* the
  group, so `non_card_classes` — an editorial list the module says "the next theme will always
  defeat" — stops being what makes the check correct.
- [x] **P8.3 — one home for the page-size limit, and a pin chosen on evidence** (2026-09-04).
  The number had **four** homes, not two. `default_factory`, because `= _DEFAULT_PAGE_SIZE_LIMIT_KB`
  looks right and still bakes in a copy. `cryptography` 48→50.0.1, accepted on behaviour: a green
  suite plus a real Fernet round-trip, since the helpers no-op without a key. The gate verified it
  on a **fresh 3.11 venv from requirements.txt alone** — the leg that ships.
- [x] **P8.4 — the query was supplied, and thrown away** (2026-09-04). The bundle sent
  `top_queries`, the ingest reported them `deferred`, and striking distance showed
  `target_query=None` with a brief telling a nonprofit to target "its main search query" without
  naming one. Now persisted in the ledger (`gsc_top_queries`), folded by P6.3's arithmetic, read
  ahead of the scan-time seed, and no longer reported as deferred.
- [ ] **Three pre-existing eslint warnings** on files the 2026-09-05 sweep touched only at the
  import line — unused `hasIssues`, `originalScore`, `DEFAULT_SETTINGS`. Raised by the QA gate as
  non-blocking and verified identical at `origin/main`, so they predate the sweep and are not its
  doing. Not fixed with it: the sweep changed one line per file, and deleting live bindings is a
  different change needing its own look at whether each is genuinely dead.
- [ ] **The CSV export's `phase` column can only say `"1"`** (surfaced 2026-09-05 while deriving
  `PHASE_1_CATEGORIES`; pre-existing). `phase` is `"1" if issue.category in PHASE_1_CATEGORIES
  else "2"`, and every emitted category is in that set because Phase 2 (performance, mobile,
  schema) is unbuilt — so the column is a constant presented as a classification (P12). Left
  alone deliberately: removing or changing a column is a contract change for anything parsing the
  export, which is not a hygiene-sweep decision. **Done when:** the column is retired with a note
  in `docs/api.md`, or Phase 2 categories exist and it starts meaning something.
- [ ] **Performance Bundle PB4/PB5/PB7/PB9** remain after PB3 — separate bundle sections with
  their own contracts, explicitly out of P8.4's scope.
- [x] **The dimension-pass concurrency floor is pinned** (closed 2026-09-05). As arithmetic over
  the constants — `6 x floor(45/8)` = 30 against a cap of 150 — plus a test that reads the four
  values out of `docs/thresholds.md` and compares them to the live constants. No clock: a timing
  assertion is what turned CI intermittently red on 2026-09-03. The archive's "~33" was the
  unrounded `6 x 45/8`; the guaranteed floor is 30.
- [x] **P8.5 — CI had been red for every push, and nothing said so.** Closed 2026-09-05: all
  four jobs green, and `tests/test_declared_dependencies.py` now fails the build if `api/` or a
  test needs anything `requirements.txt` does not provide (it immediately found `pyyaml`, which
  was arriving only as a transitive of `uvicorn[standard]`). Found by the Phase 8 gate,
  2026-09-04. Two causes, one mine: `tests/test_performance_fold.py` (new in P6.3) patched
  `google.oauth2.credentials`, which is **not** in `requirements.txt`, so four tests failed on
  every CI run while passing locally. The rest were older: `tests/test_wp_domain_validation.py`
  patched `_CREDS_PATH` on two modules while six routers bind their own copy, so those tests
  passed only because a real `wp-credentials.json` sits in a dev machine's repo root. Both fixed;
  the suite now passes with that file removed.
  - **Verified after the fix (run 33933…):** `pytest 3.14 — development` ✅,
    `pytest 3.11 — ships` ✅, `docker build` ✅. Both test legs are green for the first time in
    this session's history.
  - **Still red, and NOT from this work: the `e2e` job has never passed since it was added**
    (`63ab034`, 2026-09-02). `npm ci` refuses because `frontend/package-lock.json` has no
    `esbuild` entry while CI resolves `vite@^5.2.0` to a build requiring `esbuild@0.28.2`;
    locally `esbuild@0.21.5` is installed and `npm install --package-lock-only` changes nothing,
    so the lock and the resolution disagree only in CI. Deliberately not fixed here: it needs a
    vite/esbuild version decision, and the build plus 396 vitest tests depend on the answer —
    not a change to make at the end of an unrelated phase. **Done when:** `npm ci` succeeds in
    CI and the e2e job runs.
  - **Done (2026-09-05):** `tests/test_declared_dependencies.py` checks the reverse direction —
    that the code needs only what `requirements.txt` declares, resolving "would this install in
    CI" through the dependency closure with declared extras honoured. It scans `patch("a.b.c")`
    strings as well as imports, because the outage arrived as a patch target. `api/` must declare
    its **module-level** imports (an ImportError at startup); a lazy import inside an
    optional feature, or a `try: import … except ImportError:` block, is allowed — that is how
    `gsc.py` and `js_renderer.py` are legitimately written. A test may use an undeclared package
    only if the same file skips on **that module name**; guarding a sibling is what let this
    through the first time. Verified by reproducing the original outage.
  - *It found one thing immediately:* `authority.py` imports `yaml` at module level and every
    provider of PyYAML in the tree is extras-gated — it arrived only through
    `uvicorn[standard]`. Now declared, for the reason the file already gives for pydantic.

## Adjacent — found while fixing, deliberately not swept in (48)

*Swept in since: the panel's unmeasured-robots.txt false negative, which this
section carried twice — as item 11, raised by gate 22 as note N2, and again as
item 44, raised by gate 30 as note N3. Gate 34 found the duplicate still open
and now false after item 44 was closed, so both are gone from the count. For `found: null` both discovery cards printed "No robots.txt found" /
"No sitemap found" — the same false negative section 4.50 removed from the PDF,
surviving on the frontend. Fixed 2026-12-03 in functional specification section
4.51: one shared `DiscoveryState` component renders a third state, "Not
recorded for this audit", for both cards. Raised by gate 30 as note N3 and
restated by gate 32; the explicit GUI instruction CLAUDE.md requires was given
on 2026-12-03. Recorded here rather than as an item, because this section
counts what was NOT swept in.*

Two are redundant imports with no behaviour attached. Flagged rather than
fixed, because a cleanup diff inside a correctness fix hides the fix.

- [ ] **`api/services/sqlite_store.py` imports from `datetime` twice** (lines 7 and 9; line 9 is
  a superset of line 7). Pre-existing, found while adding `before=` to `list_jobs_by_domain`
  (Phase 4.2).
- [ ] **`api/routers/crawl.py` has a function-local import block that re-imports module-level
  names** (`import json`, `from urllib.parse import urlparse`, inside the WP-data endpoint
  around line 3690). `json` became redundant when Phase 4.1 added it at module scope;
  `urlparse` already was. `Path` in the same block is *not* redundant — the module binds
  `Path as _PathLib` — which is why the block is left whole rather than half-cleaned.

- [ ] **The two branches file `BROKEN_LINK_*` against different pages.** For an internal
  HTML 4xx/5xx, `engine.py` leaves `page_url` as the dead URL and puts the linking pages
  in `extra.sources`. The asset branch, a few lines above, does the opposite: it sets
  `broken.page_url = all_sources[0]`. Both are defensible — the finding is *about* the
  dead URL, but it is *actionable* on the page carrying the anchor — and the dashboard
  therefore groups broken internal pages and broken internal assets under different page
  rows for the same kind of defect. Found while writing
  `tests/test_error_pages_are_not_content.py` (Phase 8 item 1): the test initially asserted
  the asset branch's behaviour for both. Deciding which is right changes how findings are
  grouped on screen, which CLAUDE.md reserves for the owner, so it is logged rather than
  picked.

- [ ] **Six site-root codes disagree with each other about `scope`.** `HTTPS_REDIRECT_MISSING`
  and `WWW_CANONICALIZATION` declare `scope="site"` in the registry; `SITEMAP_MISSING`,
  `LLMS_TXT_MISSING`, `AI_TXT_MISSING` and `FAVICON_MISSING` do not, although all six are
  emitted once per job against the start URL and none of them is about a particular page.
  Found while routing `SITEMAP_MISSING` through `make_issue` (Phase 8 item 5.2). Nothing reads
  `scope` on a path that changes a count today, so this is inconsistency rather than a live
  defect — but it is the kind that makes the next reader of the registry guess. Fixing it means
  deciding what `scope` is for and applying the answer to all six, which is a registry-semantics
  call, so it is logged rather than patched mid-item.

- [ ] **The Hermes QA gate stashes and drops the working tree.** During the Phase 8 item 1 gate
  (2026-11-29) the gate ran `git stash` to decide whether a test failure came from uncommitted
  work, its `git stash pop` then failed — the session was editing files concurrently — and it
  followed up with `git stash drop`, discarding every uncommitted change in the repo. Ten files
  of in-flight Item 5 work went with it. It was recovered in full from the unreachable stash
  commit (`git fsck --unreachable`, commit `2ec132e`, kept as branch `recovered-item5`), so
  nothing was lost, but the next run will do the same thing. Two cheap mitigations, neither
  applied yet: commit or stash deliberately before invoking the gate, and give the gate skill an
  explicit instruction never to mutate the working tree (it can read `git diff` without stashing).
  Worth noting the gate's *finding* was real — the uncommitted work did break
  `test_registry_flag_matches_cross_page_emitters`, and that is fixed in Item 5.2.

- [ ] **`create_job`'s INSERT is a fixed column list, and silently drops nine model fields**
  (`api/services/sqlite_store.py`). A `CrawlJob` constructed with `phase`, `orphan_detection`,
  `robots_txt_found`, `sitemap_found`, `sitemap_url_count`, `external_links_total`,
  `external_links_checked`, `executive_summary` or `llms_txt_custom` set comes back from the
  store with all nine at their defaults, with no error. `update_job`'s allowlist does persist
  them. **No production read path is affected today:** both callers
  (`api/routers/crawl.py:1229`, `:2383`) pass none of the nine on the model and write what they
  need through `update_job` immediately afterwards, each with a comment saying why. Found while
  building a fixture for the orphaned-media tiles (2026-11-29), where constructing the job
  fully formed produced a job with `orphan_detection=None` and sent the request past its
  coverage check. Left as it is: making the INSERT dynamic touches the store's hottest write
  path and belongs in its own micro-spec, and the silent-drop class is what §4.23 (N1/N2) is
  about — this is the write-side half of it.

<!-- Gate 9 non-blocking findings, APPROVED 2026-12-01. O1, O5 and O6 were -->
<!-- fixed in the batch after the push and are removed from this list; O2, O3 -->
<!-- and O4 remain because each needs a design decision rather than a line. -->


- [ ] **G9-O2: the red-set breakdown and the row labels are not compared to the
  harness.** The parity test checks ids and counts, so a label swap between two
  rows with the same count would pass, and §4.47's published red-set table is
  unchecked. Consistent with the published disclaimer, but it is the remaining
  way the table and the harness can disagree. Also §4.47's "checks this table"
  has an ambiguous referent — the table immediately above it is the breakdown,
  while the checks are of the counts table.

- [ ] **G9-O3: `test_the_specification_names_every_mutation_id` is weak.** It
  passes if the id appears anywhere in the document, including the table being
  checked, so it catches a rename and not a wrong reference. Accurately
  described in its own docstring; still worth narrowing to prose references.

- [ ] **G9-O4: `_red()` assumes pytest's short summary carries no " - reason"
  suffix.** True of the pinned pytest. A future version that appends one would
  fail loudly on recorded-set equality rather than silently, so there is no
  wrong-answer path — but the parse is version-coupled.



<!-- Adjacent, found while taking the robots-rule cap decision (2026-12-01) -->

- [ ] **Two tests assert wall-clock durations and fail under parallel load.**
  `tests/test_fix_focus_concurrency.py::TestVerifyRace::test_a_tick_made_during_a_verify_is_not_discarded`
  holds a 0.05s tick against a 0.15s patched rescan, and
  `tests/test_regex_performance.py::TestEmailRegexPerformance::test_af12_long_unbroken_token_is_linear[400000]`
  asserts an elapsed-time bound. Both pass in isolation and in an unloaded
  full run, and both have failed in QA-gate runs that were competing with
  `vitest` and a dozen mutant runs on the same machine. A timing assertion
  that depends on what else the machine is doing reports a defect that is not
  there, which is the same false-positive class the dashboard work is about —
  and it means "the suite is green" has to be qualified by what else was
  running. The fix is to assert the invariant rather than the clock (ordering
  for the first, input-size scaling ratio rather than absolute seconds for the
  second), or to mark them so they do not run under load. Found by the QA gate
  (gate 25 N3). Neither file is in this batch's range and neither failure is
  caused by it, so not swept in.


- [ ] **P31's one-line definition is narrower than every use of it.** The
  `LEARNINGS.md` pattern index defines P31 as "an absence-proof computed over a
  deliberately narrowed population", but the repo cites it throughout — spec
  §4.44's "This is **P31**, absence presented as measurement", and the rest of
  its 24 occurrences across `docs/functional-specification.md` (14),
  `api/routers/crawl.py` (6) and `api/services/report_generator.py` (4) at this
  revision, counted as literal `P31` substrings including the `P31/P24` and
  `P31 corollary` forms — for the broader shape: an absent or unmeasured value
  rendering as a real measurement or a clean result. An earlier revision of
  this item said "sixteen further sites", a figure the QA gate could not
  reproduce under any counting rule and nor can I; it is replaced by the
  measurement and the rule that produced it. Both this batch's sections use it that way too, following
  the usage rather than the index. The usage is the real vocabulary and the
  index line is stale, so the index should be widened to match rather than the
  citations narrowed; not done here because rewording a pattern definition
  changes how every entry citing it reads, which is a review of its own.

- [ ] **A resolved status claim in the spec has no sibling check.** The
  robots-cap fold rewrote the "not resolved here" paragraph in
  `docs/functional-specification.md` §4.45 and missed the identical paragraph
  in §4.46, so the canonical master stated both that the cap was gone and that
  it was live until the QA gate found it (B1, 2026-12-01). That is the
  stale-status defect (P6) the fold was written to remove, in the document
  that records the rule against it, and nothing mechanical would have caught
  it: `tests/test_spec_test_counts_are_real.py` checks published test counts
  and `tests/test_seam_figures_match_the_spec.py` checks the seam table, but
  no test reads a prose status claim. A check that a paragraph saying "not
  resolved here" or "not fixed here" has no duplicate elsewhere in the
  document would have caught this one; whether that generalises to status
  prose at large is the open question, and a test that matches a few phrasings
  would report a clean class it never looked at.

- [ ] **The Excel export carries no discovery lines at all.** robots.txt and
  sitemap status reach the PDF (wrongly, see above) and the panel, and are
  absent from the workbook. Whether they belong there is a P25 question about
  what the export should contain — every export surface showing what the job
  measured — rather than a correction of a false statement, so it needs its own
  decision and is not part of the truthiness fix.

<!-- Adjacent, found while decomposing the report generators (item 9.3, 2026-12-01) -->

- [ ] **The AI-readiness worksheet is named "Ai Readiness1".** The Excel export
  writes a dedicated "AI Readiness" tab (llms.txt status and proposed content)
  AND a per-category tab for `ai_readiness` issues. openpyxl de-duplicates the
  second name case-insensitively against the first, so the tab holding the
  AI-readiness issue rows is called **"Ai Readiness1"** — a reader hunting for
  those rows has to know to open a tab with a stray digit on it. Pre-existing
  and unrelated to the decomposition, which only made it visible: the
  old-versus-new equivalence probe printed the sheet list, and no test had ever
  asserted the name. Pinned as current behaviour by
  `test_the_ai_readiness_category_tab_gets_a_digit_appended` so that renaming
  it is a decision someone makes rather than a diff someone notices. The fix is
  a product decision, not a line: either rename the issue tab (e.g. "AI
  Readiness Issues") or merge the two, and either changes a tab name an
  operator may have bookmarked.


<!-- Gates 12 and 13 non-blocking findings, APPROVED 2026-12-01. Each is a -->
<!-- precision claim about wording rather than a defect in code or a test. -->


- [ ] **G13-O1: "this sentence has now published a wrong one twice" is true of
  the entry, not of the sentence.** The "four files" error was in the preceding
  bullet of the same `LEARNINGS.md` entry, not in the sentence the parenthesis
  sits in. The claim holds at the granularity a reader cares about and is wrong
  at the granularity the words use — which is the category this whole batch has
  been rejected on, so it is recorded rather than left.

- [ ] **G13-O2: the same sentence still publishes other counts.** Removing the
  test-module count made "no count is published here" true of that count, while
  "a fifth reader", "the fourth copy" and "all four" remain in the entry. None
  is measured. They are narrower than the one removed — each names a specific
  enumeration whose correctness was established by a `git grep` recorded in the
  entry itself — but "no count is published here" is a stronger sentence than
  the entry supports.

- [ ] **G13-O3: the invisible-form list omits `operator.attrgetter`.**
  `LEARNINGS.md` lists `getattr`, `vars` and `__dict__` as reads the AST walk
  cannot see. `tests/test_robots_bom_and_groups.py` also pins
  `operator.attrgetter("raw_text")` as invisible, so the test covers one form
  the prose does not name.

- [ ] **G13-O4: "a fifth reader cannot appear silently" is module-granular
  (gate 10 N1, unchanged by this batch).** The recorded set holds module paths,
  so a new module fails the comparison but a second `data.raw_text` read added
  inside an existing module changes no entry and is invisible. Safe, because
  the constructor holds the invariant — which is why the rule was moved there —
  but the word "reader" is looser than "module that reads it".

- [ ] **G12-O1: gate 12's own report publishes an undercount, and is committed.**
  `docs/cycles/2026-12-01_phase9-gate12-qa-gate.md` says "three modules at four
  sites" in its summary while its own finding lists ten lines. The module figure
  was right; the site figure is ten. Gate 13 settled it independently (three
  modules, ten `ast.Attribute` sites). The wrong figure survives only in the
  historical gate-12 record, which is left as written — a gate report is
  evidence of what that reviewer measured, and editing it would destroy that.
  `48bb563`'s commit message and the gate-13 report both say ten.


<!-- Adjacent, found while fixing item §4.54 (2026-12-08) -->

- [ ] **Nothing requires a proposal to be committed before it is folded.**
  `CLAUDE.md`'s specification-change rules say to save the micro-spec in
  `docs/pending/` and stop for approval, and the per-item completion step says
  to fold it and delete the file. Neither says to commit it. In practice it is
  always committed — 102 pending files in this repo's history, 75 since
  deleted, each added in one commit and removed in a later one, so the fold
  removes a proposal from the branch and never from history. §4.54 is the
  exception: its proposal was written and approved but never committed, so that
  item has no proposal in history and a QA gate read the gap as a skipped
  approval gate. Not fixed here, because the candidates (require the commit in
  `CLAUDE.md`, or have a test assert a folded section has a proposal commit
  behind it) are decisions about the workflow rather than defects in it.

<!-- Adjacent, found while fixing Phase 9 gate 5 (2026-11-30) -->

- [ ] **The functional specification's older published integers are still unchecked.**
  Two checks now cover part of this class. `tests/test_spec_test_counts_are_real.py`
  measures claims of the form `` `tests/<file>.py` ... N tests ``, and
  `tests/test_measured_figures_have_one_home.py` (§4.54, 2026-12-08) covers
  wall-clock timings, mutation red counts, and quoted code constants — but only
  for the items that have a `docs/measurements/*.yml` declaration, which today
  means §4.53 and §4.54. Every earlier section's "N cases", "N red", and line-range
  figures remain unread by any test, and three test counts were already wrong
  when the first check was run, so the base rate for this class is not low. The
  remaining scope is deliberately pull-based: an older section comes under the
  rule when it is next edited, because a retrofit sweep would mean re-measuring
  figures whose machines and code no longer exist, and an undeclared figure is
  honestly undeclared rather than wrongly pinned to a value nobody can
  reproduce. Line ranges stay outside both checks — they move with every edit
  and nothing authoritative measures them.

<!-- Adjacent, found while fixing Phase 8 item 2 (2026-11-29) -->

- [ ] **736 of 1,312 `links` rows store `is_broken=1` with `status_code IS NULL`** — a broken
  verdict with no HTTP evidence behind it (56.1% of the table). `check_skipped` is set on **0**
  rows despite 959 `EXTERNAL_LINK_SKIPPED` findings in `issues`, so the column exists and nothing
  writes it. And the table persists only broken links, so there is no denominator of checked
  external links anywhere in the store: `external_links_checked` on the job is the only count, and
  it increments for a link that produced no finding for any reason. Item 2 stops new silent rows
  being created; it does not give the stored ones their evidence back, and it does not add the
  denominator. Needs its own micro-spec — a schema question, not a checker fix.
- [ ] **The confidence taxonomy has no reachable "Measured" tier for an `ai_readiness` code.**
  A non-ai_readiness code publishes `BASIS_TIER[authority_for(code)["basis"]]`, so
  `basis: observation` reads "Measured". An `ai_readiness` code publishes
  `_AI_READINESS_CONFIDENCE[code]` instead, which is `_CALIBRATION[code][0]` — one of the three
  *inference* tiers — so "Measured" cannot be expressed there. The visible consequence shipped
  with item 2: `HTTPS_REDIRECT_UNVERIFIED` reads "Measured" while `LLMS_TXT_UNVERIFIED` and
  `AI_TXT_UNVERIFIED` read "Established", for the same kind of fact (we asked and got no answer).
  Setting `measured=True` to reach it is wrong — in that table the flag means the Aggarwal
  measured-effect lane and nothing else. Recorded in §4.32 rather than worked around.
- [ ] **`_check_external_link`'s return annotation is `FetchResult | None` and the body cannot
  return `None`** (`api/crawler/engine.py`). Every path returns a `FetchResult`; `fetch_page`
  returns one with `status_code=0` rather than `None` on failure. The annotation invites a
  `if result is None` branch that will never run, which is how a dead guard gets written next to
  a live one. One-line change, left out of a correctness diff.
- [ ] **`issue_for_status`'s docstring claims "Only standard HTTP 4xx/5xx codes (400–599) are
  considered broken"**, which is false of 4xx: it routes 404, 410, 503 and the 5xx range and
  returns `None` for the rest. The docstring is what made the silent 4xx range (item 2.3) read as
  deliberate for as long as it did. `external_link_issue` now carries the real rule for external
  links; `issue_for_status` keeps its narrower job and should say so.

<!-- Adjacent, found while fixing Phase 8 item 7 (2026-11-29) -->

- [ ] **The image-issue tally drops a malformed row without counting it**
  (`api/services/sqlite_store.py:1655-1661`). `get_image_stats` walks every
  non-NULL `issues` column and tallies the codes inside; a row whose JSON will
  not parse is skipped by `except (json.JSONDecodeError, TypeError): pass`, so
  the per-code counts come out low and nothing says by how much (P2/P9). Unlike
  the migration handlers fixed in item 7 this one cannot simply re-raise — one
  bad row must not take down the image panel — so the fix is a count of skipped
  rows surfaced beside the tally, which is a disclosure change and belongs with
  the §4.x disclosure family rather than in a migration fix. Found while
  sweeping `sqlite_store.py` for siblings of the swallowed `OperationalError`;
  the two handlers that remain in that module are this one and the
  `_migrate_image_score_nullability` block, which already logs and re-raises.

<!-- Adjacent, found while fixing Phase 8 item 4 (2026-11-29) -->

- [ ] **`is_overscaled` and the checker disagree about what "overscaled" means**
  (`api/models/image.py:111-115` vs `api/crawler/image_analyzer.py:283-285`).
  The checker compares `width / declared_width` against
  `cfg["overscale_ratio"]`, which is configurable and defaults to 2.0. The
  model property hardcodes `> 2.0`. So a job run with a stricter or looser
  ratio gets one answer from the finding and a different one from the property
  — one rule with two implementations (P13), and the second one is not
  reachable from any config. Nothing on the dashboard reads the property today,
  which is why this is a latent defect rather than a live one and why it was
  not swept into item 4: the fix is to delete the property or give it the
  threshold, and either is a behaviour decision about an unused surface rather
  than part of the disclosure work. The spec names it adjacent, not fixed.

<!-- Adjacent, found while extracting seam A (Phase 9 item 9.4, 2026-11-30) -->

- [ ] **Two different classes are named `Issue`, and their code field has two
  different names.** `api.crawler.checkers.registry.Issue` calls it `code`;
  `api.models.issue.Issue` (`api/models/issue.py:70`) calls it `issue_code`.
  The engine imports the registry one, so everything on the crawl path carries
  `.code`, while the persisted/API model carries `.issue_code`. Nothing is
  broken today — the conversion happens where the two meet — but the names
  collide on the most-handled object in the codebase, and the failure mode is
  silent: `getattr(issue, "issue_code", None)` against an engine issue returns
  `None` rather than raising, so a caller that guesses wrong gets an empty
  field instead of an error. Found by writing it wrong: the seam A equivalence
  test used `.issue_code` on engine issues and died with `AttributeError`,
  which is the good outcome only because the attribute was accessed directly.
  Not swept in because renaming either one touches every checker or every
  router, which is a change of its own with its own gate, not a line in a
  refactor commit.

<!-- Adjacent, reported by the Phase 9 QA gate (2026-11-30) -->

- [ ] **Five more result objects are built at more than one site with per-site
  field lists** — the P5 siblings of item 9.1, which fixed exactly this for
  `CrawlResult`. `FetchResult` (`api/crawler/fetcher.py` :352, :381, :451,
  :459, :478, :501 against the full construction at :430), `ParsedPage`
  (`api/crawler/parser.py:355` vs `:557`), `_PageCheckResult`
  (`api/routers/crawl.py:371` vs `:482`), `SitemapResult`
  (`api/crawler/sitemap.py` :151, :223, :331, :425, :441) and `CrawlJob`
  (`api/routers/crawl.py:1298` vs `:2461`). The generalisable rule item 9.1
  recorded applies to each: *a result object with more than one construction
  site has as many disclosure bugs as it has sites, minus one.* Whether any of
  them is a live defect depends on which fields each site omits and whether
  those fields are disclosure or findings — not yet measured. Each needs its
  own micro-spec; sweeping five of them into one diff is how a correctness fix
  becomes unreviewable.

- [ ] **The robots.txt rule list still has two implementations.** The cap half
  of this item was closed on 2026-12-01 (spec §4.49): the user chose "show
  all", `robots_rules = robots_rules[:10]` is deleted, and a rescan now shows
  every directive. What remains is the P13 half — `_preflight`
  (`api/crawler/engine.py`) and the inline copy in the single-page scan
  endpoint (`api/routers/crawl.py`) still build the same list from the same
  rule, independently. Their agreement is now asserted by a test
  (`tests/test_rescan_shows_every_robots_directive.py`, the parity case)
  rather than guaranteed by construction, which is weaker: a test holds the
  two in step, extracting the filter would make stepping out of line
  impossible. Not done here because it is a refactor of the scan endpoint, and
  the approved change was the cap decision.

<!-- Adjacent, found while verifying the Phase 9 gate-finding fixes (2026-11-30) -->

- [ ] **`ai_readiness.py` is a third independent robots.txt parser**
  (`api/services/ai_readiness.py:103-150`, found 2026-11-30 by the Phase 9
  gate 4). `_extract_all_agents` and `_extract_disallowed_paths` walk
  `RobotsData.raw_text` line by line and re-implement group tracking, after
  `RobotFileParser` and after `_parse_robots`'s own manual second pass. That
  duplication is why one shared input defect (an unstripped BOM) was reachable
  in four places and why counting the places by hand got it wrong twice. The
  BOM half is closed by the invariant in `RobotsData.__init__`
  (functional-specification 4.47), but the three already diverge on blank
  lines, and `_parse_robots` is the odd one out. Measured 2026-11-30 on
  `User-agent: GPTBot / Disallow: /a / <blank> / Disallow: /b / Crawl-delay:
  7`: `RobotFileParser` blocks `/b` for GPTBot, `_extract_disallowed_paths`
  also reports `/b` for gptbot, and `_parse_robots`'s manual pass returns
  `crawl_delay=None` because the blank ended the group. So one file's Disallow
  rules are honoured while its Crawl-delay is discarded, by two parsers inside
  the same function. That reframes the blank-line decision recorded in 4.46:
  it is not only "the conservative reading", it is inconsistent with the
  stdlib parser sitting beside it. Not fixed here: aligning them changes the
  politeness contract the crawler honours and the AI-readiness codes, so it
  needs its own micro-spec rather than riding a gate finding about a BOM.

- [ ] **75 of the 87 `docs/pending/` specs cited in the code no longer exist**
  (225 files cite one; audited 2026-11-30). The per-item completion workflow
  folds an approved micro-spec into `docs/functional-specification.md` and
  deletes the pending file, so every `# Spec: docs/pending/...` marker left in
  the source becomes a path that resolves to nothing. As provenance — which
  micro-spec authorised this code, and when — the marker still does its job,
  and that is plainly how the repo uses it. The cost is that a reader following
  one finds nothing, and there is no mechanical way to tell a marker whose spec
  was folded from one whose spec was lost: both are a missing file. The fix is
  a convention change (cite the folded section, or leave the pending file as a
  stub pointing at it) plus a guard test, applied across 225 files. Not done
  here: this batch added three such markers in the repo's own existing form,
  and changing the convention in the same commit that adds to it would make
  those three the only ones of their kind. The two citations in this batch that
  were live pointers rather than provenance — a test failure message and a
  test docstring telling a developer where to read the rationale — were
  repointed at section 4.46 instead.

- [ ] **`check_asset` runs on HTML rescans and silently does nothing**
  (`api/crawler/checkers/images.py`). Every branch is gated on an image or PDF
  content type, so an HTML rescan calls the function and gets `[]`. That is the
  right answer, but it is reached by falling off the end of three conditions
  rather than by saying "not an asset", and item 4.4 had to add a fourth
  condition to the same chain. A single early return on content type would make
  the next addition safe; left alone because touching the control flow of a
  function three checks already depend on is not worth doing inside a
  disclosure fix.

- [ ] **The site-scoped cross-page checks are all suppressed below three pages,
  entity VALUE checks included** (`api/crawler/checkers/cross_page.py:555-557`,
  `_MIN_PAGES_SITE_CHECKS`). The gate is sensible for the *consistency* checks
  it was written for — two pages cannot disagree about an entity name in a way
  worth reporting — but `_check_entity_values` is called after that early
  return, and E5.1–E5.4 are not consistency checks: a placeholder phone number
  or an empty address field is just as wrong on a two-page site. So a small
  site's contact details are never checked, and nothing says so. Found while
  building item 4.2's site-scope test, which reported "a broken entity config
  said nothing" on a two-page fixture — true, and nothing to do with the
  config. Not fixed here because moving the call past the gate changes which
  findings a small site gets, which is a behaviour change needing its own
  micro-spec, and because the honest interim is a disclosure that the checks
  were suppressed — the same shape as the rest of item 4.

- [ ] **Two locations missing the same field are reported as one.** `_check_nap`
  labels a node by its *type* string, not by any per-node identity, so two
  `LocalBusiness` nodes on one page each missing its own `address` both come
  back as the string `LocalBusiness.address`. Item 6's merge keys
  `ENTITY_NAP_INCOMPLETE` on that string, so the row reads "1 identity field
  absent" when two nodes lack it. Before item 6 the raw list was passed
  through, so the same site listed `LocalBusiness.address` twice — a row that
  looked duplicated but at least hinted at two. Neither says "two locations,
  both missing an address". The cause is the node label, not the merge: a key
  cannot distinguish nodes the labeller never distinguished. Found by
  re-checking the item 6 gate's Q3, which answered this question with a test
  name that does not exist (`test_dedupe_key_is_per_node`) and a mechanism that
  is not the code's. Not fixed in the item 6 batch, because the gate that
  approved it never saw a fix, and giving `_check_nap` a per-node identity
  changes what every `ENTITY_NAP_INCOMPLETE` row says — a behaviour change
  needing its own micro-spec.

- [ ] **An invisible BOM character sits inside a string literal in `engine.py`.**
  Line 728 (the llms.txt check) is `.lstrip("<U+FEFF>")` with the *actual* character in
  the source, not the `\ufeff` escape. It works, and it has worked since it shipped, but
  a reader sees `.lstrip("")` and the obvious tidy-up silently removes the strip. The
  robots fix added beside it (spec §4.45) uses the visible escape, so the two now differ
  in style within one function. One-character change; left alone because it is not part
  of this batch's diff and a correctness fix should not carry unrelated edits.

- [ ] **G14-O1: this item's mutation probes are not committed, so their counts
  can be re-derived but not re-run.** §4.48 publishes "five mutations of the
  workbook and seven of the report, each with a distinct red set", and the
  re-gate round added five more over the new completeness tests. Every one ran
  from a scratch script that is gone. The counts are therefore honest at the
  moment they were measured and unverifiable afterwards, which is the weaker
  half of the same class this phase keeps closing: a figure nothing can
  reproduce. `tests/tools/mutate_robots_bom.py` is the precedent for committing
  one. Not done here because adding tooling mid-gate-loop widens the diff the
  gate has to re-read, and the fix is a small module per probe rather than an
  edit.

- [ ] **G18-O2: the drawing-route coverage test is a list, not a derivation.**
  `test_the_observation_points_cover_every_drawing_route` exercises seven
  public fpdf2 routes -- `cell`, `multi_cell`, `write`, `text`, `write_html`,
  the text-region API and `table()` -- and proves the observer fires on each.
  That is stronger than the four-method list `write_html` walked past, because
  each route is run rather than asserted, but the set is still written down:
  gate 19 found `table()` missing from it, which the observer caught anyway.
  A route fpdf2 adds that bypasses both `_render_styled_text_line` and `text()`
  would be invisible until someone adds it here. Deriving the set from the
  library is not obviously possible -- no attribute marks a method as drawing
  text. Recorded as the residual rather than papered over, since the point of
  this round was that enumeration cannot be claimed complete.

  Two routes are known to be outside it and are declared, not merely missing:
  `free_text_annotation()` writes an annotation rather than page content, and
  `image()` of an image containing text is a picture to the PDF. Both are held
  by `test_the_routes_this_class_cannot_see_are_the_ones_declared`, which
  measures that each produces no fragment and that `report_generator.py` calls
  neither.

  *G18-O1, which this replaces, was wrong:* it said the output invariant sees
  only some sections and that five chapters stay unreached. Gate 19 measured
  that `_with_blueprints()` reaches all sixteen chapters in `_ALL_CHAPTERS`,
  and that the "five" came from reading `_UNREACHED_CHAPTERS` -- which
  describes the golden fixture in `test_report_output_survives_refactor.py`,
  not this class -- as if it described the output class. The coverage gap it
  recorded does not exist; the route gap above is the real one.

- [ ] **G20-O1: attribution is by frame name, so any sanctioned frame on the
  stack counts.** `TestNoHeadingIsDrawnOutsideChapterTitle` decides who drew a
  heading by walking 24 frames and looking for a name in `_SANCTIONED`. Gate 20
  measured the consequence: a running header drawn during a page break *inside*
  `chapter_title` is attributed to `chapter_title` -- recorded as
  `(18.0, 'R UNNING HEADER', ['chapter_title'])`. Not reachable in the shipped
  code, where the header is 8pt, and gate 20 found no way to exploit it (none
  of its callback, generator or deferred-render attacks landed: 20 heading
  draws, none unattributed, the sanctioned frame 5 frames up against a 24-frame
  walk). Left because the alternative -- attributing by object identity or an
  explicit marker set inside `chapter_title` -- is a change to production code
  for a hole nothing can currently reach, and this item exists so that the
  limit is known rather than discovered.

- [ ] **G20-O2: the chapter_title floor test cannot see a dict-spread size.**
  `test_the_heading_helper_still_draws_a_heading` reads positional and
  `kw.arg == "size"` arguments, so `chapter_title("x", **{"size": 12})` is
  invisible to it. The property itself is still protected -- gate 20 measured
  that the 12pt dict variant reddens
  `test_the_observer_sees_the_real_chapter_headings`, because a 12pt chapter
  stops being observed as a heading -- so this is a gap in which test owns the
  route, not in whether the route is caught. Left because the output class is
  the one that owns heading detection now and the floor test is the fast
  second net; closing it means teaching an AST test to evaluate a dict spread.

- [ ] **G18-N1: gate 18's statement-count note is not accepted, with the
  measurement.** The gate reported as non-blocking that `generate_excel_report`
  is "16 `ast.stmt` nodes including the docstring" against a bound of 15.
  Measured: `len(ast.parse(inspect.getsource(generate_excel_report)).body[0].body)`
  is **15** — docstring, two assignments, nine builder calls, the buffer
  assignment, `wb.save()` and the return, which is exactly the enumeration the
  assertion message gives. The bound is correct and the test is green; nothing
  was changed. Logged because a gate finding declined without a recorded
  measurement is indistinguishable from one quietly ignored.

- [ ] **G15-O1: the worksheet count is defended only by a set equality.**
  §4.48 says the golden fixture renders "9 worksheets". `_XLSX_SHEETS` asserts
  those nine names are present and `test_both_reports_match_the_golden_file`
  compares the whole snapshot, so a tenth sheet would be caught — but by the
  snapshot, not by anything that states the number. The PDF side now has a
  closed-world page enumeration (`test_the_full_report_is_exactly_these_pages`)
  and the workbook has no equivalent for the full fixture, only for the golden
  one. Raised by gate 15 as a note. Cheap to close; left because the workbook's
  tab order is already pinned by `_EXPECTED_TABS` in the builder file and the
  marginal gain is small.

  *G14-O2, which this replaces, is closed:* it said `_order()` does not pin
  where the computed detailed-issues chapter titles sit. The closed-world page
  enumeration added this round pins all 19 pages of the full fixture by their
  leading line, those three chapters included, and the golden snapshot pins the
  other five by text equality.
- [ ] **Gate 32's four wording notes, to apply at next touch of section 4.50.**
  The gate APPROVED the batch and classified all four as wording, not as a hole
  any oracle leaves open; they are recorded here rather than fixed because
  chdp's rule is that a fix the gate has never seen does not get pushed with an
  approved artifact. (N1) The spec's new citation reads
  `api/services/sqlite_store.py:812-816`; the function starts at 814 and the
  `return {}` is at 818, so the range is two lines short — the claim itself was
  probed and is true. (N2) Round 10's one-sentence summary names only the
  reachability claim, while the round table also names the phantom arm and the
  miscount; partial, not false. (N3) The class docstring's "all three were
  holes in the window rather than in the comparison" is true of that class's
  equality test, which was never the failing part, and reads awkwardly beside
  "round 6 found one in how it compared". (N4) Section 4.50 quotes
  `"XML sitemap: not found"` as the pre-fix string; no current surface emits
  that exact wording — the panel says "No sitemap found" and the PDF is now
  silent — so the quote describes the defect's shape rather than a rendered
  line. Carried forward from gate 31 as its O1 and unchanged by this round.

- [ ] **The key-absent discovery cases do not assert the positive text absent.**
  In `CategoryPanelDiscovery.test.jsx` the two `found: null` cases assert that
  both the negative AND the positive text are missing, while the two
  key-absent cases assert only the negative. A component that printed "Not
  recorded for this audit" *and* "Sitemap found" for `undefined` would pass
  those two cases. The shipped component is correct — the neutral arm returns
  before any positive can render — so this is test strength, not a defect, and
  it is the same asymmetry the file's own docstring warns about one case over.
  One line per case to close. Raised as W8 by the fourth gate on section 4.51
  (`docs/cycles/2026-12-03_panel-discovery-gate4-qa-gate.md`) after it had
  already approved the batch, so not swept into the approved artifact.

- [ ] **An SSRF refusal on a sitemap candidate is still reported as a finding.**
  Section 4.52 gates `SITEMAP_MISSING` and `sitemap_found` on
  `SitemapResult.reachable`, but `_fetch_and_resolve` returns `reached=True` for
  a refusal — deliberately, and its comment says why: `reachable` was built to
  answer "should we retry?", where a refusal is terminal because retrying
  refuses again. Section 4.52 uses it to answer "what may we report?", where a
  refusal established nothing. The two questions agree on every other branch.
  Closing it means a second, reporting-oriented field on `SitemapResult`;
  changing `reachable` itself would break the retryability consumer at
  `api/crawler/content_discovery.py:377`
  (`definitive_none = rest_outcome == "absent" and sitemap.reachable`), the
  only read of the field outside this change. (This cited
  `api/routers/crawl.py:1187` until the first gate on §4.52 pointed out that
  line is a docstring and reads nothing.) Found while implementing 4.52, which is why it is
  here and not in it: it was not the defect the spec named.

- [ ] **`check_ai_bot_access` is handed `None` and the crash is swallowed.**
  With `respect_robots=False`, `robots_data` is `None`, the function
  dereferences `.raw_text`, and the `AttributeError` is caught by the bare
  `except Exception` wrapped around the call in `api/crawler/engine.py`. So
  every AI-bot check silently disappears from the audit instead of declaring
  itself not run — the same class as section 4.52, one analysis over, and
  invisible because the except-arm logs at warning level and moves on. P9: a
  check that did not run must say so, not vanish.

- [ ] **`fetch_robots` logs `robots_txt_not_found` for a 503.** Section 4.52
  stopped this status reaching the dashboard as a negative, and added
  `definitely_absent` to the log line's `extra`, but the event *name* is still
  the same small lie one layer down. Nothing reads the name, so this is log
  hygiene rather than a product defect; renaming it was outside the approved
  spec.

- [ ] **Section 4.44's seam figures are keyed to absolute `engine.py` line
  numbers.** The published cut (991–1159), the region-sensitivity table, the
  `SEAMS` tuple in `tests/tools/measure_seams.py`, and the hardcoded low bound
  in `tests/test_seam_figures_match_the_spec.py` all name line offsets, so a
  change above the cut reddens up to three of those tests depending on where it
  lands and whether it adds lines — this batch's insertion reddened three, a
  single line six lines above the cut reddens two, the same line at the
  boundary one, and an in-place edit that adds none reddens none — and every
  one of them has to be
  re-anchored by hand — while every fact they state is unchanged. Section 4.52 is the second batch
  to do this (the batch between it and the first changed no `engine.py`). The apparatus should key off markers in the
  source (a comment sentinel, or the enclosing statement) rather than integers.

## Parked — needs a decision, not a fix (9)

<!-- Adjacent, found by the 2026-09-08 QA gate while reviewing the non-HTML
     asset fix; pre-existing, not caused by it, and not swept into it. -->


- [ ] **Does a malformed href deserve its own issue code? (LX3(a), raised 2026-10-07.)** The
  kcfamilysystems.org fix files an unbuildable URL as `EXTERNAL_LINK_SKIPPED` (impact 0):
  honest — we could not verify it — but the code's own help text explains itself as "the
  destination blocks automated checks ... answers automated requests differently from real
  visitors", which is not what happened. Nothing was ever sent. The underlying defect is a
  genuine editorial one the nonprofit should fix: an unclosed attribute quote on
  `/other-bowen-organizations/` swallowed 317 characters of surrounding markup into the href
  and corrupts that rendered list too. A `LINK_HREF_MALFORMED` code would name it, but a new
  code is the full registry path — `_CATALOGUE` + `_ISSUE_SCORING` + a confidence label +
  `authority.yaml` citation + `frontend/src/data/issueHelp.json` + generated
  `docs/issue-codes.md` + parity tests — and the confidence/citation choices are the
  Architect's, not a side effect of a bug fix. Two smaller alternatives recorded with the
  original analysis: reuse an existing code (rejected — invents a status we never received) or
  skip with a disclosed count. Analysis and the exact reproduction:
  `LEARNINGS.md` fix log 2026-10-07; behaviour as shipped: `docs/functional-specification.md`
  §4.3 (LX1–LX3).
- [ ] **A failed crawl tells the operator nothing.** `Progress.jsx:103` renders
  *"The crawl failed. Please try again."* and never the job's `error_message`. This is why the
  kcfamilysystems.org failure needed a SQLite query to diagnose — the reason existed only in
  the `crawl_jobs` row. Surfacing it is small, but it touches the GUI structure, which
  CLAUDE.md says needs an explicit instruction first. Flagged by the 2026-10-07 fix, not
  bundled into it.
- [ ] **An issue's evidence keys can be silently dropped by the per-page collapse.**
  `checkers/links.py::collapse` rebuilds `extra` as `{**(first.extra or {})}` — from the
  *first* member of the `(page, code)` group only — so any per-issue key (e.g.
  `not_checked_reason`, `status_code` on a skipped link) survives only when that issue happens
  to be first. Measured live: the malformed href's tag was lost because four other links on the
  page were also skipped. Merging as a union rather than taking the first is the obvious fix
  and changes shared scoring behaviour, so it needs its own review. Raised 2026-10-07; the
  shipped behaviour guarantees only that the offending href survives in `affected_targets`.
- [ ] **The 200 KB image limit is a literal in three places, and `thresholds.md` points at a
  line that has none of them.** Verified 2026-09-08: `registry.py:2614`
  (`_IMAGE_SIZE_LIMIT_KB`), `engine.py:280` (`CrawlSettings.img_size_limit_kb`) and
  `api/models/job.py:51` (the API model's `Field(default=200)`) each spell 200 independently,
  and `docs/thresholds.md:87` cites `engine.py:110`, which is Pillow's decompression-bomb
  ceiling and holds no such literal. The 2026-09-08 fix made `registry._IMAGE_SIZE_LIMIT_KB`
  the router path's fallback, so the doc is now stale about which definition is load-bearing as
  well as pointing at the wrong file. The sibling `page_size_limit_kb` already has the cure
  (one definition, live-linked from the doc). Cheap, but it moves a documented threshold, so it
  is its own change. Raised as NB-4 by the QA gate; the first version of this entry named
  `engine.py:110` as one of the three spellers, which the re-gate corrected.
- [ ] **Read PDF body text, or keep saying we do not.** As of 2026-09-08 a PDF is audited as an
  asset: internal Title and Subject (`DOCUMENT_PROPS_MISSING`), file size (`PDF_TOO_LARGE`) and
  URL hygiene. The body is never decoded, so `word_count` is NULL and every content, metadata
  and AI-readiness check is *skipped* — see §4.18 and §10.2. That is the honest behaviour and
  it is also a gap: on livingsystems.ca five policy documents, including the ones a prospective
  student is most likely to be sent, get no content assessment at all. `pypdf` is already a
  dependency and already reads these files' text in the test fixture. Doing it properly means
  deciding which checks a PDF's text should feed (readability? headings have no equivalent;
  thin content? a one-page form is not thin by mistake), and it moves finding counts and the
  health score on every site with documents — so it is a spec, not a patch.

- [ ] **Should `skip_wp_archives` still default to on?** Raised by the v2 audit decisions
  (2026-09-06): `LOW_INBOUND_LINKS` was deliberately left ungated on `archives_skipped`, on the
  reasoning that search engines see the archives whether or not this tool does, and a page linked
  only from archives really is weakly linked. That reasoning applies to the default itself, which
  currently hides those pages' outbound links from every crawl and is disclosed rather than fixed.
  Changing it moves finding counts on every existing site, so it needs a before/after on a real
  crawl and its own decision — not a clause in someone else's spec.
- [ ] **A post-hoc reconciliation between `IMG_MISSING_DIMENSIONS` and measured CLS.** The static
  proxy and `CWV_CLS_POOR` can disagree, and the only honest reconciliation retracts stored
  findings in the web-vitals persist path and moves the health score — a change to stored
  findings and scoring, so it needs its own spec rather than a clause in someone else's.
  For now the spec requires the explainer to say that the measured score is the authority
  where one exists.
- [ ] **Resolve-then-fetch TOCTOU in `is_ssrf_safe`.** Closing it needs IP pinning, which is a
  design change to every outbound call, not a patch. Recorded so it is a choice rather than an
  oversight.
- [ ] **Playwright render budget vs the per-request guard** — not measurable without Playwright
  in the loop, so there is nothing to test against today.

<!-- Adjacent issues found, not fixed. Surfaced by the 2026-11-28 dead-code sweep
     (B1/B2 of docs/pending/2026-11-28_dashboard-accuracy-remediation.md). B1's 22
     genuinely-dead functions were deleted in that batch; these 13 were not, because
     deleting them and wiring them up are both defensible and the code does not say
     which the owner wants. -->

- [ ] **13 functions reachable only from tests — delete, or wire up? (B2, raised 2026-11-28.)**
  Each has a real implementation and a real test, and no production caller. The sweep deleted
  the 22 functions that were dead with no argument either way; these 13 are a product-intent
  question, so they were left in place rather than silently deleted (a sweeping diff) or
  silently ignored. Each needs its own answer:
  - `supports_vision` (`api/services/ai_analyzer.py`) — **looks like it should gate the vision
    call.** Today image AI analysis is attempted regardless of whether the configured model can
    see; a model that cannot returns a parse failure, which Phase 5 of the remediation spec will
    surface as "could not analyse". Wiring this in would say "this model has no vision" instead.
  - `cleanup_expired_jobs` (`api/services/sqlite_store.py`) — **looks like it should be a retention
    job.** Nothing calls it, so no crawl is ever reaped; the local DB grows without bound. Either
    schedule it or drop the retention pretence.
  - `is_heuristic`, `all_codes`, `variant_count` (registry/normaliser) — introspection helpers.
    Plausibly useful to the V4 education layer; otherwise test scaffolding that should be inlined
    into the tests that use it.
  - `is_bot_current`, `get_deprecated_bots` (AI-bot config) — the deprecated-bot list is editorial
    config with no reader. Either the AI-readiness checker should consult it, or the list is stale
    and should go.
  - `get_batch`, `cleanup_old_batches` (`api/services/batch_optimizer.py`) — batch lifecycle with
    no endpoint. `cleanup_old_batches` is the same unbounded-growth question as above.
  - `get_cited_domains` (AI-readiness) — computed, never rendered (P25-shaped).
  - `extract_gps_coordinates` (`api/services/exif_injector.py`) — the read half of the GPS pair;
    only the write half is wired. A verification path would use it.
  - `bulk_optimize` (`api/services/wp_image_fixer.py`) — superseded by the Workflow A/B batch
    optimiser, or the missing bulk entry point. Check before deleting.
  - `suggest_seo_keyword` (`api/services/image_processor.py`) — feeds SEO renaming, which the UI
    does not expose.

<!-- Adjacent, found while fixing Phase 8 item 3 (2026-11-30) -->

<!-- Adjacent, found while fixing Phase 8 item 6 (2026-11-30) -->

- [ ] **`SCHEMA_ORG_MISSING` is still homepage-only, and that is deliberate —
  do not "fix" it to match item 6.** `api/crawler/checkers/metadata.py:34-48`
  fires when the homepage carries no Organization/LocalBusiness node, whatever
  `/about` holds. That remains the right advice (Google's guidance puts the
  node on the homepage), so item 6 did not touch it. The result is two
  findings about one site — "your homepage has no Organization schema" and
  the entity-value findings read off `/about` — which is correct and reads as
  contradictory. Worth a sentence in the help text rather than a code change.

- [ ] **`_host_claim` reads `url` and `@id` only.** `sameAs` can identify a
  node's owner too, and a node carrying only `sameAs` on an inner page is not
  attributed to the site. Accepted as a false negative in §4.42; raising it
  needs a decision about how much of a node's identity graph to trust, not a
  one-line change.

- [ ] **Site-scoped checks are still suppressed below three pages**
  (`_MIN_PAGES_SITE_CHECKS`, `cross_page.py:33`). Item 6 made the entity
  checks find their subject on any page; on a two-page site they still never
  run, and the panel is silent rather than saying the crawl was too small.
  Already recorded as an item 4 adjacent issue — restated here because item 6
  is the change that makes the gap visible.


- [ ] **Two definitions of "main content" now coexist** (`_content_root` vs
  `_main_content_ratio`, `api/crawler/parser.py`). Item 3 defines content as
  *everything that is not chrome* — an exclusion. `_main_content_ratio`, which
  feeds `AI_MAIN_CONTENT_LOW_RATIO`, defines it as *what is inside `<main>`,
  `[role=main]` or `<article>`* — an inclusion, returning None when no such
  element exists. The two disagree on the commonest case in the wild: a theme
  with no `<main>` landmark has a content scope under the first definition and
  none under the second. This is P13 in the shape item 3 was meant to remove,
  and it was not swept in because reconciling them changes which pages
  `AI_MAIN_CONTENT_LOW_RATIO` fires on, which is a scoring decision rather
  than a disclosure fix. The honest resolution is probably for the ratio to
  use the exclusion scope as its denominator and the landmark as its
  numerator, and to say so when the landmark is absent.

- [ ] **Five consumers can now ask whether a heading or link is chrome and do
  not.** `headings.py`'s heading-structure checks (a footer `<h3>` after a
  content `<h2>` can read as a skipped level), the statistics scan and
  `_has_numbered_steps` (`ai_readiness.py:353`, `:452`), `_count_vague_openers`
  (`parser.py`), `ANCHOR_TEXT_GENERIC` (`issue_checker.py:725` — a site-wide
  footer "Read more" is counted as this page's generic anchor text) and
  `classify_body_links` (`api/services/link_classifier.py:98`, whose name says
  body and which counts everything). None of these was *measured* wrong, and
  item 3's scope was the four symptoms that were, so switching them is a
  change to scoring rules nobody proved defective — a decision, not a fix.
  `ANCHOR_TEXT_GENERIC` is the most likely of the five to be a live false
  positive and the best candidate to measure first.

- [ ] **The chrome flag does not survive the WP heading-source response**
  (`api/services/wp_heading/sources.py:247-271`). The function re-emits
  `{"level", "text", **source_info}`, so the `chrome` key is dropped on the
  way to the heading panel. Harmless today because nothing in that panel reads
  it; it becomes a defect the moment the panel wants to distinguish a theme
  heading from a content one, which is exactly the question an operator asks
  when a heading they cannot find in the editor appears in the list.

- [ ] **The content scope is tag-name based, so a div-based theme gets no
  benefit from item 3.** `<div role="navigation">`, `role="banner"`,
  `role="contentinfo"` and `role="complementary"` are the ARIA equivalents of
  `nav`, `header`, `footer` and `aside`, and a page builder that emits divs
  with roles instead of the elements is still counted in full. The codebase
  already knows the pattern — `_has_landmark(soup, "nav", "navigation")` in
  `parser.py` checks the tag and the role together — so this is a small
  change, and it was left out of item 3 only because no case was measured and
  because `role="complementary"` on a genuine content aside would be the
  over-exclusion to watch for. Measure a div-based theme first, then widen
  `_is_chrome_region` to match `_has_landmark`.

- [ ] **`_CHROME_TAGS` and `_NON_CONTENT_TAGS` are classification tables in
  Python source** (`api/crawler/parser.py`). Global rule 9 puts editorial
  content — classification rules, vocabulary lists — in YAML or JSON rather
  than in code. These two sets are closer to HTML semantics than to editorial
  judgment, which is why they were left where `_EXCLUDED_TAGS` already was,
  but the `<select>` / `<option>` entry is a judgment call about whether a
  dropdown is prose, and the next addition will be too. Flagged as debt, not
  fixed, so the item did not grow a config-loading path.

<!-- Gate findings carried, not fixed — Phase 8 item 4 gate (2026-11-29, APPROVED) -->

- [ ] **f-string SQL in `api/services/sqlite_store.py`** — `_column_names` builds
  `f"PRAGMA table_info({table})"` and `_rename_column_once` builds
  `f"ALTER TABLE {table} RENAME COLUMN {old} TO {new}"`. Neither takes a value
  from a request: every caller passes a hardcoded literal (`"images"`,
  `"crawled_pages"`), and SQLite does not bind identifiers as parameters, so
  there is no parameterised form of either statement. Raised Low by the item 4
  gate as a style hazard rather than a live injection: the risk is a future
  caller passing a name that came from outside. The fix is an allowlist check
  on `table`/`old`/`new` against `_column_names`' own output before
  interpolating, which is a change to the migration path and belongs with the
  next piece of work that touches it, not with a disclosure item.

- [ ] **`docs/pending/2026-11-29_phase8-confirmed-leads.md` still exists after
  item 4 folded** — deliberate, and the gate agreed it was defensible. The file
  bundles seven items; 1, 5, 2, 7 and 4 are marked FOLDED in place while 3 and
  6 are still unbuilt. `CLAUDE.md`'s per-item completion rule says to delete the
  pending file, which assumes one file per item. Delete it when item 6 folds,
  not before — deleting it now would destroy the approved specification for the
  two items still to build.

## Dropped (and why)

- **TypeScript migration / CSS refactor of `Results.jsx`** — high cost, nothing user-visible.
- **Real-time crawl console** — the progress view answers the operator's question.
- **E5 "Originality lens" label** — the citability grade and near-duplicate codes cover it.
- **Multi-tenant** — parked by owner decision; see `docs/TODO-MULTITENANT.md`.

## Refuted, latent or already fixed — do not "fix" these

Carried out of `docs/pending/2026-11-29_phase8-confirmed-leads.md` §10 when that
spec was folded and deleted on 2026-11-30. Each of these was investigated during
the Phase 8 sweep and found NOT to be the defect it looked like. Kept so the next
reader does not re-open them, and so a "fix" for one is recognised as a
regression of a decision rather than an improvement.

| Lead | Finding |
|---|---|
| Pagination has no unique tiebreaker | **REFUTED as described.** 5,000 rows tied on the entire sort key page byte-identically to the unpaged order at every page size. The real defect in that area is OFFSET drift under a concurrent delete, which a tiebreaker would not fix. Worth adding as cheap determinism insurance; logged in TODO.md, not specified here. The existing test (`tests/test_job_store.py:279-293`) asserts only page lengths and would pass with duplicated or skipped rows. |
| `save_pages` inserts positionally over 40 columns | **CONFIRMED latent only, and already guarded.** Alignment is correct today on fresh and ALTER-migrated databases (40 placeholders, 40 physical columns, 40-wide tuple). Mutation-tested: shifting `_page_to_row` by one turns 37 cases in `tests/test_store_roundtrip_contract.py` red, because that test enumerates the model's fields by reflection. Naming the columns is hygiene — the module already states the rule for the ledger at `:2066-2067` — not a dashboard defect. |
| Eight `crawl_jobs` columns written and never read | **ALREADY FIXED** by `fd1c580` (N1/N2, §4.23). All eight round-trip; a reflective sweep of `update_job`'s 32-name allowlist against `_row_to_job` finds no remaining drop. The progress bar works end to end — store, `crawl.py:1499-1501`, and `Progress.jsx:74-85`. |
| Duplicate trailing-slash rows double-weight the health score | **ALREADY FIXED.** Migration `2be7583` with `tests/test_migrate_duplicate_origin_rows.py`; `docs/functional-specification.md:1298-1307` records it. Measured: 0 duplicate job/url groups across 16,752 page rows in 167 pre-ND3 jobs. One correction to the lead: it concerned the bare origin (`https://site.ca` vs `/`), not arbitrary `/page` vs `/page/`. Residual: the schema still lacks `UNIQUE(job_id, url)` and `page_norm_urls` lacks `DISTINCT`, so nothing structurally prevents recurrence — logged in TODO.md. Separately, the `issues` table still holds both spellings for 61 jobs / 718 page-groups, but scoring `RTRIM`s them and only 2 groups share a code under both spellings, so the score is unaffected. |

## Latent, from the §4.54 gate loop (2026-12-09)

Two findings a QA gate raised against `tests/test_measured_figures_have_one_home.py`
and classed as tightening-only: both would make `_bounded_left` stricter, neither
can let a wrong value through, so neither was fixed inside the gate loop. Recorded
here rather than left in a gate report nobody re-reads.

| Item | Finding |
|---|---|
| The decimal-point condition is one-sided | `_bounded_left` rejects a declared figure preceded by a digit-and-point (`0.` before `2 fs`). It does not look at what follows the match, so a declared `2 fs` inside `2 fs.5` would still pass if any document wrote that. Nothing does, and the right-hand `\b` in `_occurrences` already blocks the alphanumeric case. Changing it would only tighten. |
| `stem and stem[-1].isdigit()` is unpinned on the `stem` half | Mutating `if stem and stem[-1].isdigit():` to `if stem:` leaves all 201 cases green, as does `.isdigit()` → `.isalnum()` on that half. Both mutations only tighten the rule, so they are a false-red risk rather than a hole; removing the `stem and` guard entirely would `IndexError` on a prefix of exactly `.`. A case for each would pin the intent. |
