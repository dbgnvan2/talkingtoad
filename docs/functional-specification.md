---
status: current
last_reviewed: 2026-07-06
---
# TalkingToad — Functional Specification

> **Status:** v2.6.0 (rock-solid baseline). Reflects shipped behaviour on
> `main` as of 2026-06-01.
> **Audience:** Independent QA reviewer / external verifier. You should
> not need to read the source code to use this document.
> **Purpose:** Describe what TalkingToad does in terms of observable
> behaviour, with acceptance criteria. Use this as a checklist when
> verifying the running application matches its specification.
>
> **Companion docs:**
> - `CLAUDE.md` — implementation conventions and tech stack
> - `architecture.md` — system architecture and data flow
> - `api.md` — API endpoint reference
> - `thresholds.md` — canonical table of every numeric threshold (acceptance criteria here cite these)
> - `issue-codes.md` — every issue code, auto-generated from `_CATALOGUE`
> - `deployment-railway.md` — production deployment
> - `PLAN-V3.0.md` — roadmap for features not shipped today

---

## Table of contents

1. [Purpose and scope](#1-purpose-and-scope)
2. [Core user journeys](#2-core-user-journeys)
3. [Feature catalogue](#3-feature-catalogue)
4. [Audit capabilities](#4-audit-capabilities)
5. [Fix capabilities](#5-fix-capabilities)
6. [AI capabilities](#6-ai-capabilities)
7. [Reporting and export](#7-reporting-and-export)
8. [Non-functional requirements](#8-non-functional-requirements)
9. [Verification matrix](#9-verification-matrix)
10. [Known limitations](#10-known-limitations)

---

## 1. Purpose and scope

### 1.1 What TalkingToad does

TalkingToad is a web-based SEO auditing and remediation tool. It crawls a
target website, identifies SEO issues (broken links, missing metadata,
heading problems, image issues, AI-readiness gaps, etc.), and — for
WordPress sites — applies one-click fixes directly via the WP REST API.

### 1.2 Target users

- **Nonprofit staff** managing WordPress sites without dedicated dev
  support (primary)
- **SEO consultants** who audit client sites and want fixable findings
- **AI-readiness practitioners** evaluating how well a site is set up
  to be cited by AI search engines (Google AI Overviews, ChatGPT,
  Perplexity, etc.)

### 1.3 In scope

- Crawling and per-page issue detection
- Cross-page duplicate detection
- WordPress fix application (titles, meta, headings, images, links)
- Image optimization (resize, WebP, GPS EXIF, SEO filename)
- AI-assisted analysis and rewrite suggestions
- PDF, Excel, and CSV reports
- AI-readiness audit (GEO — Generative Engine Optimization)
- **GSC performance integration and Authority Matrix**

### 1.4 Out of scope (today)

- Server log analysis (no admin access to target sites)
- Live AI engine query testing ("does ChatGPT cite this page?")
- Headless browser DOM analysis beyond the optional JS-renderer service
- AI-engine-specific user-agent crawling (only declared bot table is
  used, not actual bot impersonation)
- Multi-tenant / multi-customer (Identity model and strict isolation are deferred until paid-customer launch)

### 1.5 Deployment model

- **Frontend:** Vercel-hosted React SPA, port 5173 in dev
- **Backend:** Railway-hosted FastAPI container, port 8000 in dev
- **Local dev:** `./talkingtoad.sh server` + `./talkingtoad.sh frontend`
  in separate terminals
- **Data store:** SQLite everywhere — a local file in development, a
  Railway-mounted volume in production

---

## 2. Core user journeys

Each journey lists numbered steps, the observable outcome at each step,
and acceptance criteria for the journey as a whole.

### Journey A — Run an SEO audit on a website

**Goal:** User wants a complete SEO report for `https://example.org`.

**Steps:**
1. User loads http://localhost:5173/ (or the deployed Vercel URL).
2. User enters `https://example.org` in the URL field.
3. (Optional) User adjusts max-pages (default 500), crawl delay (default
   500 ms), and/or supplies a sitemap URL override.
4. User clicks "Start Crawl".
5. **Observable:** browser navigates to `/progress/<job_id>` and shows a
   live progress indicator (pages crawled, current URL).
6. **Observable:** when the crawl completes, browser navigates to
   `/results/<job_id>` and shows the Summary tab.
7. Summary tab shows: total issues, issue counts by severity
   (critical/warning/info), issue counts by category, health score.

**Acceptance criteria:**
- The crawl respects robots.txt — disallowed paths are not fetched.
- Sitemap is auto-discovered and URLs from it are included if not
  already linked from the homepage.
- Crawl finishes within a bounded time (default `MAX_PAGES_PER_CRAWL = 500`).
- Every page returns one of: a HTTP status code, an issue, or both.
- **Page Health = `max(0, 100 − deduction)`**; **Site Health = mean of page scores**. Computed by
  the single shared function `job_store_base.compute_impact_health`, used by **both** the SQLite
  (dev) and Redis (prod) stores so the two cannot diverge (the pre-v1.5 density model survives only
  as its internal fallback). *(Audit 2026-07-03, Path A.)* **(R5.0)** The two former raw-uncapped-sum
  paths in `crawl.py` and `citations.py` now route through this same canonical capped-and-suppressed
  function, so all three health-score paths agree
  (`tests/test_scoring_paths_unified.py::test_all_health_paths_agree`).
- **Deduction = per-category caps + page-fatal bypass** *(audit R3 structural fix):* after cluster
  suppression, each category's charged impact is capped at **20** so correlated minor issues (and
  per-occurrence codes like many `BROKEN_LINK_*` on one page) can't stack a page to 0; **page-fatal
  codes bypass the cap** and are charged in full so a genuinely dead page still scores low. Fatal
  codes: `NOINDEX_META`, `NOINDEX_HEADER`, `ROBOTS_BLOCKED`, `PAGE_TIMEOUT`, `HTTP_PAGE`,
  `HTTPS_REDIRECT_MISSING`, `REDIRECT_LOOP`, `LOGIN_REDIRECT`.
- **Cluster suppression (R4):** when a parent code and its correlated children
  are present on the same page, only the parent is charged to the score, so one
  root cause is not double-counted. Suppressed issues remain fully visible in the
  issue list/counts — suppression is scoring-only. Rules:
  `SCHEMA_MISSING` ⊳ {`JSON_LD_MISSING`, `SCHEMA_ORG_MISSING`};
  `TITLE_META_DUPLICATE_PAIR` ⊳ {`TITLE_DUPLICATE`, `META_DESC_DUPLICATE`};
  `RAW_HTML_JS_DEPENDENT` ⊳ {`AI_CONTENT_NOT_IN_TEXT`, `CONTENT_NOT_EXTRACTABLE_NO_TEXT`, `CONTACT_INFO_NOT_IN_HTML`};
  `THIN_CONTENT` ⊳ {`CONTENT_THIN`}. **(R5.2)** The suppression clusters were extended per the R5
  spec (including the three former "merge" clusters — answer-first, chunk, social — re-cast as
  suppress-children so no code is deleted); see §4.0.1 for the full R5 scoring behavior.
- The Summary tab loads within 2 seconds of crawl completion.

### Journey A2 — Re-run a past scan (Rescan, 2026-09-01)

**Goal:** User has fixed things and wants to check whether they cleared,
without re-entering the URL and re-selecting every setting from memory.

**Steps:**
1. On the home page, the **Recent crawls** list shows each past scan.
2. Each **finished** scan (`complete` / `failed` / `cancelled`) carries a
   **Rescan** button immediately left of *View Results*. A **running** scan
   shows *View Progress* only — there is nothing to re-run yet.
3. User clicks **Rescan**.
4. **Observable:** the button reads "Starting…" and is disabled — that row
   only; the other rows stay usable.
5. **Observable:** browser navigates to `/progress/<new_job_id>` (or straight
   to `/results/<new_job_id>` when the source was a single-page scan, which
   runs synchronously).

**Behaviour:** `POST /api/crawl/{job_id}/rescan` loads the source job,
re-validates its URL, and re-launches it with the settings it was originally
run with — max pages, crawl delay, image size limit, analysis toggles, the
suppress-H1 list and banner rule, any partial content-type scope, and the
stored GSC priority seed (so a GSC-ordered scan keeps its ordering without the
user re-uploading the file).

**Acceptance criteria:**
- A rescan creates a **new** job and never mutates the source one. The previous
  scan is what `/{job_id}/comparison` measures the new one against, so a re-run
  under different settings would produce a health-score delta that reads as site
  improvement but is partly a change of measuring instrument.
- A **single-page** scan rescans as a single page. `/scan-page` records
  `single_page=True` in its settings from 2026-09-01; jobs created before that
  are recognised by the `orphan_detection.status == "skipped_single_page"`
  marker `/scan-page` has always written. Without both arms, a one-page audit
  rescans as a full-site crawl of up to 500 pages — returning a well-formed 202
  while doing it.
- A single-page rescan runs **unauthenticated**. Whether the original was an
  authenticated draft scan is not recorded on the job.
- The stored URL is re-validated through `is_ssrf_safe()` on every rescan. SSRF
  safety is a property of *now*: a stored URL is caller-supplied input that has
  been sitting in a database, and the host may have been re-pointed since.
- A partial (`content_scope.mode == "types"`) scan **re-resolves** its URL
  allowlist against the live site, so a rescan picks up pages added since; it
  returns 422 `SCOPE_EMPTY` if the selection now resolves to nothing.
- Rescanning a `queued` or `running` job returns 409 `CRAWL_IN_PROGRESS`; an
  unknown job returns 404 `JOB_NOT_FOUND`.
- `/start` and `/{job_id}/rescan` share **one** launch path (`_launch_crawl`)
  and the **same** `CRAWL_START_LIMIT` rate limit. A second unrated doorway into
  the crawl launcher is a bypass of an existing control, not a new feature —
  enforced by `test_architecture_constraints::
  test_every_crawl_launching_endpoint_is_rate_limited`.
- A failed rescan shows an inline error on that row, does not navigate, and does
  not reload the list — it must not look like it consumed the scan it came from.

### Journey B — Review and triage issues

**Compared with the previous scan (Phase 4 U4.2, 2026-09-02).** The Summary tab shows a
`ComparisonCard` when an earlier completed scan of the same site exists: health then → now with
the delta, issues then → now, critical and warning deltas. When the two scans are not the same
measurement — different `info_detail`, or either was a partial analysis — the delta is struck
through and the reason printed; a bare delta is never shown.

**Goal:** User wants to understand and prioritize the issues found.

**Steps:**
1. From the Summary tab, user clicks an issue category (e.g. "Metadata").
2. **Observable:** the category panel lists every issue of that
   category, grouped by issue code, with the affected URL list.
3. User clicks an individual issue.
4. **Observable:** inline panel expands showing: severity badge,
   description, recommendation, "Why it matters" link to help text,
   confidence label (for ai_readiness issues), and a link to the live
   page.
5. User navigates to the "By Page" view.
6. **Observable:** every crawled page is listed with its total issue
   count, broken down by severity.

**Acceptance criteria:**
- Every issue shown has a help-text entry in `issueHelp.js` that matches
  its code (enforced by `test_architecture_constraints::TestIssueCodeParity`).
- ai_readiness issues display a confidence pill labelled
  "Established", "Reasonable proxy", or "Heuristic" per the spec
  taxonomy. This confidence is also serialized into the API response.
- Clicking a URL in any category tab navigates to the By Page view for
  that URL.
- The detail panel shows all issues for the page grouped by category.

### Journey C — Apply WordPress fixes

**Goal:** User has a WordPress site with auditable issues; wants to fix
them via the app.

**Pre-conditions:**
- A `wp-credentials.json` file exists at the project root with valid
  WP login credentials (`site_url`, `login_url`, `username`, `password`).
- The credentials' `site_url` domain matches the crawl job's target
  domain (cross-site protection).
- The WP site is reachable.

**Steps:**
1. From the Results page, user opens the "Fix Manager" tab.
2. User clicks "Generate Fixes".
3. **Observable:** for each fixable issue, the app proposes a value
   (e.g. trimmed title, suggested meta description) and presents it
   inline. The user reviews each suggestion.
4. User adjusts proposed values where needed (inline editing).
5. User clicks "Apply All Approved Fixes".
6. **Observable:** for each fix, the WP REST API is called; success or
   failure is shown per-fix.
7. The affected pages are auto-rescanned to reflect post-fix state.

**Acceptance criteria:**
- The app refuses to write an empty string to a text field (data-loss
  guard — see verified Defect #5 in docs-review-response).
- Domain mismatch (creds for `othersite.com`, crawl targets
  `example.com`) returns 403 DOMAIN_MISMATCH on every WP-touching
  endpoint.
- Re-running "Generate Fixes" idempotently regenerates proposals
  without duplicating them.
- Health score updates live after fixes are applied.

### Journey D — Optimize an image

**Goal:** User has an oversized image (>200 KB) flagged in the audit.

**Steps:**
1. From the Image Analysis tab, user clicks "Optimize" next to an
   oversized image.
2. **Observable:** a preview modal shows: original size/dimensions,
   estimated optimized size, target dimensions, projected savings %.
3. User confirms optimization with chosen settings (target width,
   apply GPS metadata, optional SEO keyword for filename, optional
   GEO AI-generated metadata).
4. **Observable:** the app downloads the original, optimizes to WebP,
   uploads the new file to WordPress as a separate media item.
5. **Observable:** both files now exist in WP media library; user is
   reminded to manually update post references to the new file.

**Acceptance criteria:**
- The original WP image is not modified or deleted.
- The new file is WebP format and ≤200 KB if the original was larger.
- GPS EXIF coordinates are injected per the configured GEO settings.
- The image URL is rejected with `SSRF_BLOCKED` if it resolves to a
  private/internal IP (M0.6.7).

### Journey E — Export an audit report

**Goal:** User wants to share findings with a non-technical stakeholder.

**Steps:**
1. From the Results page, user clicks "Export PDF".
2. **Observable:** a save-dialog opens (via the File System Access API
   on supporting browsers, or a regular download fallback).
3. User selects "Include Help Text" / "Summary Only" / "Include AI
   Executive Summary" options.
4. User saves the PDF.
5. **Observable:** PDF contains a cover page, executive summary (if
   selected), issue listings grouped by category with severity colour
   coding, a "What to Do Next" prioritized checklist, and per-page
   issue breakdowns.

**Acceptance criteria:**
- PDF filename includes the audited domain (e.g.
  `TalkingToad-Audit-example.com.pdf`).
- Critical issues appear in red, warnings in amber, info in blue.
- AI-readiness issues include a colour-coded evidence-tier line ("Established", "Reasonable proxy", "Heuristic") based on the `confidence_label`.
- Health score appears prominently on the cover page.
- The full URL is shown for every flagged page (not truncated).
- A category page break is inserted before each issue title to avoid
  orphaning help text.
- Excel export (alternate to PDF) produces a tabbed workbook with one
  sheet per category, including a Confidence column for AI-readiness issues.

### Journey F — Run AI-assisted content advisor

**Goal:** User wants AI feedback on a page's content quality for AI
search retrieval.

**Pre-conditions:** Configured AI provider credentials (handled dynamically via the backend `AIRouter`).

**Steps:**
1. From the Results page, user opens the GEO Report panel.
2. User selects one or more pages to analyze.
3. User clicks "Generate Report". (Optionally provides a `GeoConfig` payload via settings to validate authoritative entity representations.)
4. **Observable:** the AI advisor returns a structured analysis covering
   six properties: source fidelity, factual grounding,
   self-containment, structural fitness, authority signals, honest
   placeholder use.
5. (Optional) User clicks "Generate Rewrite Prompt" → "Apply Rewrite"
   to receive a faithful rewritten version.

**Acceptance criteria:**
- Every finding cites specific page text (no findings without evidence).
- The advisor does not score or rank — it provides qualitative findings only.
- The rewriter is a single LLM call with low temperature (0.2) and no variants.
- The rewriter and critic calls use the `AIRouter` for multi-provider routing and token usage tracking.
- If a `GeoConfig` is injected, the advisor prompt strictly validates findings against the specified authoritative entities.
- AI token and cost usage is logged to the `ai_usage` table asynchronously.

### Journey G — Connect GSC and analyze performance

**Goal:** User wants to see which high-traffic pages are structurally vulnerable.

**Steps:**
1. User opens the "Settings" or "Integrations" panel.
2. User clicks "Connect Google Search Console".
3. **Observable:** Browser redirects to Google OAuth consent; user approves access.
4. User returns to TalkingToad; browser shows "Connected" status.
5. User navigates to the "Results" page for a crawl.
6. **Observable:** A "GSC Insights" panel is available (or GSC columns appear in the By Page view).
7. User filters/sorts by "Vulnerable Stars".
8. **Observable:** The app lists pages with high impressions/clicks but critical structural issues.

**Acceptance criteria:**
- GSC tokens are stored encrypted and never exposed in logs or UI.
- Clicks, impressions, CTR, and position data are mapped correctly to the crawled URLs.
- The "Review for Improvements" badge appears on pages meeting the staleness or decay criteria.
- Disconnecting GSC successfully removes the encrypted tokens.

---

## 3. Feature catalogue

High-level inventory. Each row maps to detailed sections later.

| Feature | Capability | Status | Detail section |
|---|---|---|---|
| Async crawl engine | Crawls up to 500 pages with rate limiting + robots.txt respect | ✅ Shipped | §4 |
| Scan content-type scoping | Partial scan by Pages / Posts / category / Custom Post Types via REST or typed sitemaps | ✅ Shipped | §4.9 |
| 174 issue codes | 174 SEO and AI-readiness issue checks | ✅ Shipped | §4 |
| Cross-page duplicate detection | Title / meta / title+meta duplicates across pages | ✅ Shipped | §4 |
| Confidence labelling | All 60 AI-readiness codes labelled Established/Reasonable-proxy/Heuristic | ✅ Shipped | §4.6 |
| GSC OAuth integration | OAuth flow to pull performance metrics (clicks/impressions) | ✅ Shipped | §4.8 |
| Performance Ledger | Per-page GSC metrics and technical improvement lifecycle tracking | ✅ Shipped | §4.8 |
| Refresh Trigger | Automated "Review for Improvements" flags (staleness, traffic decay) | ✅ Shipped | §4.8 |
| Authority Matrix | Correlation of HealthScore with GSC performance metrics | ✅ Shipped | §4.8 |
| Title fix manager | Generate + apply title/meta fixes via WP REST | ✅ Shipped | §5.1 |
| Heading fix manager | Find / change-level / change-text / bulk-replace / to-bold | ✅ Shipped | §5.2 |
| Image metadata fix | Update alt / title / caption / description | ✅ Shipped | §5.3 |
| Image optimization (single) | Workflow A: download → WebP → re-upload as new file | ✅ Shipped | §5.4 |
| Image optimization (upload) | Workflow B: upload local file → optimize → push to WP | ✅ Shipped | §5.4 |
| Batch image optimization | Parallel processing with pause/resume/cancel | ✅ Shipped | §5.5 |
| Orphaned media detection | Find WP media not referenced on any crawled page | ✅ Shipped | §5.6 |
| Broken-link verification | Re-check broken links and auto-clear fixed ones | ✅ Shipped | §5.7 |
| Link replacement | Swap one URL for another in a WP post's content | ✅ Shipped | §5.7 |
| Mark-fixed actions | Mark issues / anchors / broken-links as fixed | ✅ Shipped | §5.8 |
| Generic inline fix dispatcher | `apply-one` for any fixable issue from the inline panel | ✅ Shipped | §5.9 |
| WP value lookup | Read current WP field value for inline comparison | ✅ Shipped | §5.9 |
| Content Quality Advisor | Structured AI critique with 6 evaluation properties | ✅ Shipped | §6.1 |
| Content Rewriter | Single LLM call rewrite with low temperature | ✅ Shipped | §6.2 |
| Image AI analysis (basic) | Vision-model alt-text suggestion + accuracy scores | ✅ Shipped | §6.3 |
| Image AI analysis (GEO) | Geographic + topic entity-rich alt text and long description | ✅ Shipped | §6.3 |
| Executive summary (AI) | Plain-language 3–5 sentence narrative for PDF report | ✅ Shipped | §6.4 |
| PDF & Excel reports | 8.5×11 audit report with AI evidence tiers and CSV/Excel exports | ✅ Shipped | §7.1 |
| Verified links | Mark external URLs as known-good to suppress `EXTERNAL_LINK_SKIPPED` | ✅ Shipped | §5.10 |
| Suppressed issue codes | Globally exclude specific codes from health-score calc | ✅ Shipped | §8.4 |
| Exempt anchor URLs | Exclude specific anchor hrefs from `LINK_EMPTY_ANCHOR` flagging | ✅ Shipped | §8.4 |
| Ignored image patterns | Substring patterns to exclude theme SVGs from image checks | ✅ Shipped | §8.4 |
| llms.txt validation | Detect presence and validate `/llms.txt` at site root | ✅ Shipped | §4.6 |
| llms.txt generation | Curated `/llms.txt` from high-value crawled pages | ✅ Shipped | §5.11 |
| AI bot reference table | Robots.txt audit for GPTBot / ClaudeBot / etc. | ✅ Shipped | §4.6 |
| Schema typing per page | JSON-LD type match for inferred page type | ✅ Shipped | §4.6 |
| Citation ingestion endpoint | Receive per-URL AI citation data from sibling tool | ✅ Shipped | §6.5 |
| Multi-provider AI routing | AIRouter singleton handling text and vision endpoints | ✅ Shipped | §6.6 |
| Token usage tracking | Aggregation API `GET /api/ai/usage/stats` | ✅ Shipped | §6.6 |
| Schema-visible-content check | `SCHEMA_VISIBLE_MISMATCH` alignment check | ✅ Shipped | §4.6 |
| Content freshness suite | `CONTENT_DATE_STALE_VISIBLE`, `CONTENT_STAT_OUTDATED` | ✅ Shipped | §4.6 |
| AI-preview controls | `AI_PREVIEW_SUPPRESSED`, `AI_PREVIEW_BLOCKED_AT_BOT` | ✅ Shipped | §4.6 |
| AI content textuality | `AI_CONTENT_NOT_IN_TEXT` check for embedded content | ✅ Shipped | §4.6 |
| Visual companion nudge | `AI_NO_VISUAL_COMPANION` missing images diagnostic | ✅ Shipped | §4.6 |
| Main content ratio | `AI_MAIN_CONTENT_LOW_RATIO` structural flag | ✅ Shipped | §4.6 |
| Positional answerability | `GEO_SUMMARY_BURIED` checks position of first content node | ✅ Shipped | §4.6 |
| Complexity-Moat FAQ Gen | `POST /api/ai/geo-faq` JSON-LD generator | ✅ Shipped | §5.12 |
| Entity Schema Factory | `POST /api/geo/entity-schema` JSON-LD generator | ✅ Shipped | §5.12 |
| Multi-page GEO report | Generate GEO report across selected pages | 🟡 On feature/multi-page-geo branch | §10 |
| GSC OAuth integration | Pull AI Overview / AI Mode performance data | ✅ Shipped | §4.8 |
| Multi-tenant Identity | Multi-tenant customer credentials and logical isolation | ❌ Deferred | §10 |

---

## 4. Audit capabilities

The crawler emits **174 distinct issue codes** organised into 13
categories. Each code has: impact (0–10), effort (0–5), fixability
(`wp_fixable` / `content_edit` / `developer_needed`), and a confidence label.

**Scoring calibration (R3, 2026-07-03 — Model B, triangulated from two independent
expert reviews + audit).** Impact is **derived**, not hand-set:
`impact = matrix(confidence, effect_size)` where confidence ∈ {Heuristic, Reasonable
proxy, Established} (+ an Aggarwal "measured" lane) and effect_size ∈ {none, small,
moderate, large}; the 10-tier is reserved for documented page-removal
(`NOINDEX_META/HEADER`, `REDIRECT_LOOP`). A small documented override set adjudicates
the inter-reviewer divergences. The calibration record and `derive_impact()` live in
`registry.py`; `test_r3_calibration.py` asserts `_ISSUE_SCORING == derive_impact`.
- **Severity is derived from impact** (single source of truth — no drift):
  `impact ≥ 8 → critical`, `4–7 → warning`, `≤3 → info`.
- **Priority rank** `(impact × 10) − (effort × 6)` (effort weighted so real quick wins
  surface within an impact tier); plus a derived **`quick_win`** flag
  (`impact ≥ 4 AND effort ≤ 1`) for the UI's quick-wins list.

### 4.0 Audit engine architecture (Cycle K, v2.6 M9.1)

The single canonical list lives in
`api/crawler/checkers/registry.py` under `_CATALOGUE`, with scoring in
`_ISSUE_SCORING` and confidence labels in `_AI_READINESS_CONFIDENCE`. The
top-level module `api/crawler/issue_checker.py` is now a **thin facade**
that re-exports every historically importable name and orchestrates the
per-page checks across a `checkers/` package.

`docs/issue-codes.md` is **auto-generated** from `_CATALOGUE` by
`scripts/generate_issue_codes_doc.py`; the CI parity test fails if the generated file
drifts from the registry.

The `checkers/` package contains the following modules:

| Module | Responsibility |
|---|---|
| `registry.py` | Issue dataclasses, `_CATALOGUE`, `_ISSUE_SCORING`, `_AI_READINESS_CONFIDENCE`, `_STOP_WORDS`, size constants, `make_issue()` factory. |
| `metadata.py` | Canonical tag validation (`CANONICAL_*`). |
| `headings.py` | H1 presence, multiple H1s, empty headings, level skips. |
| `links.py` | Broken-link status mapping, redirect classification, auto-redirect heuristics. |
| `images.py` | Per-asset file-size limits (`IMG_OVERSIZED`, `PDF_TOO_LARGE`). |
| `security.py` | HTTP-page, mixed content, HSTS, unsafe cross-origin. |
| `crawlability.py` | `NOINDEX_*`, long-paragraph signal, post-crawl AMP HEAD result mapping. |
| `url_structure.py` | URL hygiene — length, casing, embedded spaces, underscores. |
| `ai_readiness.py` | `_run_geo_checks` + every GEO regex/counter helper (statistics, citations, quotations, orphan claims, answer signal, numbered steps). |
| `cross_page.py` | Post-crawl `TITLE_DUPLICATE`, `META_DESC_DUPLICATE`, `CANONICAL_MISSING`, `ORPHAN_PAGE` (gated on `link_graph_complete` — see §4.4). |
| `semantic_html.py` | Agent-readiness WP3 — `NON_SEMANTIC_BUTTON`, `INTERACTIVE_NO_ACCESSIBLE_NAME`, `LANDMARK_MAIN_MISSING`, `LANDMARK_NAV_MISSING`. |
| `__init__.py` | Package docstring. |

Agent-readiness WP4 (`PLACEHOLDER_LINK`, `WRONG_PLACEHOLDER_LINK`) lives in
`links.py`, WP2 (`JS_DEPENDENT_NAVIGATION`) in `crawlability.py`, and WP5
(`SCHEMA_ORG_MISSING`, `CONTACT_INFO_NOT_IN_HTML`) in `metadata.py`. The
underlying signals are pre-computed on `ParsedPage` at parse time.

### 4.0.1 Scoring model R5 (2026-07-06)

The R5 scoring change (`scoring_model_version = "2026-07-06-r5"`) finished the safe remainder of the
external scoring spec on top of the R3/R4 calibration. It changes **how the health score is computed**.
The proposed cap increase to 25 remains declined (category cap stays **20**).

**§7 code merges/deletions (2026-07-22, owner re-opened).** Previously declined; now applied where the
codes share one detection pipeline: `SCHEMA_MISSING` **deleted** (duplicate of `JSON_LD_MISSING`, now the
sole schema-family parent); `TITLE_META_DUPLICATE_PAIR` **deleted** (`TITLE_DUPLICATE` and
`META_DESC_DUPLICATE` now each charge independently); `OG_TITLE_MISSING` + `OG_DESC_MISSING` +
`OG_IMAGE_MISSING` + `TWITTER_CARD_MISSING` **merged → `SOCIAL_PREVIEW_METADATA_MISSING`** (one row listing
the missing tags in `extra.missing_tags`). Net catalogue 157 → **152**. The **answer-first**
(`CENTRAL_CLAIM_BURIED`, `FIRST_VIEWPORT_NO_ANSWER`, `GEO_SUMMARY_BURIED`) and **chunk**
(`CHUNKS_NOT_SELF_CONTAINED`, `SECTION_CROSS_REFERENCES`, `SECTION_VAGUE_OPENER`) families are
**deliberately kept as suppress-children, not merged**: `CENTRAL_CLAIM_BURIED` / `CHUNKS_NOT_SELF_CONTAINED`
are emitted by the on-demand LLM path (`geo_llm.py`) while their would-be merge-mates are crawl-static
checks — merging would conflate an LLM verdict with a static heuristic under one code. Suppress-children
already delivers the no-double-count outcome across both pipelines.

**§2 per-target occurrence counting** — see R5.7 below.

- **R5.0 — Unified page-health computation.** There is now a single capped-and-suppressed deduction path.
  The two former raw-uncapped-sum paths in `crawl.py` and `citations.py` route through
  `job_store_base.compute_impact_health`, so the summary endpoint, the citations endpoint, and the
  function itself all return the same score for a given page.
  → `tests/test_scoring_paths_unified.py::test_all_health_paths_agree`
- **R5.1 — Site-scope.** `_IssueSpec` gains a `scope: page|site` field (default `page`). The TLS /
  site-config codes `HTTP_PAGE`, `HTTPS_REDIRECT_MISSING`, `MIXED_CONTENT`, `MISSING_HSTS`,
  `WWW_CANONICALIZATION` are `scope="site"`: a site-scoped finding deducts **once per site** (worst-affected
  representative page), never repeatedly across every page. `scope` is serialized in `_issue_dict()`.
  → `tests/test_site_scope.py::test_site_codes_declared_site_scope`,
  `::test_site_scope_single_deduction`, `::test_page_issues_include_scope`
- **R5.2 — Extended suppression clusters.** The R5 spec's clusters were ported into the suppression map
  (scoring-only; children stay visible and contribute 0 when the parent is present). The three former
  "merge" clusters (answer-first, chunk, social) are implemented as suppress-children — one existing
  parent elected, siblings → 0 — so no code is deleted. No cluster suppresses a `security` or `redirect`
  code. → `tests/test_r5_clusters.py::test_cluster_<name>_suppresses_children`,
  `::test_clusters_never_touch_security_redirect`
- **R5.3 — Noindex scope-reduction.** When `NOINDEX_META`/`NOINDEX_HEADER` fires on a page, all other
  page-scoped codes on that page contribute 0 **except** the `security` and `redirect` categories (and the
  noindex code itself) — a noindexed page is not penalised for content issues no one will index.
  → `tests/test_r5_clusters.py::test_noindex_scope_reduction`
- **R5.4 — Quick Wins.** The `quick_win` flag (`impact ≥ 4 AND effort ≤ 1`) is serialized in
  `_issue_dict()`, and the results/summary endpoint exposes a Quick-Wins list independent of priority
  ordering. → `tests/test_quick_wins.py::test_issue_dict_includes_quick_win`,
  `::test_summary_exposes_quick_wins_list`. *(Surfacing Quick Wins as the default landing view is a GUI
  change deferred pending explicit owner sign-off.)*
- **R5.5 — Severity derived at runtime.** `make_issue` derives severity via `severity_from_impact(impact)`
  rather than copying the stored `_IssueSpec.severity` literal, so severity can never drift from impact.
  → `tests/test_r5_severity.py::test_make_issue_severity_is_derived`
- **R5.6 — Scoring-model version stamp.** `CrawlJob` carries `scoring_model_version` (`"2026-07-06-r5"`),
  stamped on every saved audit and exposed in the summary response; audits predating the field read as
  `null`. → `tests/test_scoring_version.py::test_audit_carries_scoring_model_version`,
  `::test_summary_exposes_scoring_model_version`
- **R5.7 — Per-target occurrence counting (external §2, 2026-07-22).** Previously declined; now applied.
  The per-target codes `BROKEN_LINK_404/410/503/5XX`, `EXTERNAL_LINK_TIMEOUT`, `REDIRECT_301/302` were
  emitted once per offending link (many rows per source page, each deducting full impact — the old
  "5 × impact" distortion). `collapse_per_target_occurrences` (`api/crawler/checkers/links.py`) now
  collapses them to **one row per (page, code)** carrying `extra.occurrences` and `extra.occurrence_urls`,
  and **bakes an occurrence multiplier** `min(1 + 0.25·(n−1), 2.0)` into that row's `impact` (1→1.0,
  2→1.25, 5→2.0, 20→2.0). Because the multiplier is baked into the stored impact, every downstream scorer
  (both stores) applies §2 unchanged; the per-category cap still bounds independent problems on top.
  Old audits (per-link rows) keep their prior scores and are distinguished by `scoring_model_version`.
  → `tests/test_per_target_occurrences.py`

**Deploy note.** Site-scoping the TLS codes and the noindex reduction mean multi-page HTTP-site and
noindexed-page scores **rise once** under R5. A before/after crawl (per the R3 precedent) is the manual
deploy gate; monotonicity is preserved (`test_agent_score_monotonic_non_increasing` stays green).

### 4.0.2 Info tiers and the `info_detail` scan setting (2026-09-01)

127 of the 174 catalogue codes are `info` (73%), and the band is not flat: severity is
derived from impact (`severity_from_impact`: ≥8 critical · 4–7 warning · ≤3 info), and the
info band spans impact 0–3. The owner asked for the info codes to be graded and for a scan
to choose how much info it shows — **and for that choice to move the health score**.

**Tiers (derived, not authored).** `registry.info_tier(impact)` grades an info row from its
impact: **high / Key** = impact 3 (9 codes: `IMG_ALT_MISSING`, `BROKEN_LINK_5XX`,
`CONTENT_UNSTRUCTURED`, `QUOTATIONS_MISSING`, …), **medium / Notable** = impact 2 (61 codes:
`META_DESC_MISSING`, `BROKEN_LINK_404`, `FAQ_SCHEMA_MISSING`, …), **low** = impact 0–1
(53 codes: `TITLE_TOO_SHORT`, `LLMS_TXT_MISSING`, `REDIRECT_TRAILING_SLASH`, …). No
`_IssueSpec` field, no hand list: a recalibration moves a code's tier with it. `Issue.info_tier`
is a computed field over the **stored** impact, so an audit crawled before a recalibration keeps
the tier it was scored under (P8). `docs/issue-codes.md` renders a **Tier** for every info code.
→ `tests/test_info_tiers.py::TestTierDefinition` (total over the band, monotonic, 9/61/53 snapshot).

**The setting.** `CrawlSettings.info_detail` ∈ `all` (default) · `notable` (impact ≥ 2) ·
`key` (impact 3) · `none` (no info row). It names the **scope of the audit**: which info tiers are
*shown* and which are *charged to the score*. Detection and storage are unchanged — every finding is
still found and stored — so the excluded rows can always be revealed, and a scan at a different
level never needs a recrawl to be explained. Chosen in Advanced settings on the home page, stamped on
the job, inherited by Rescan (Journey A2). `all` is byte-identical to the model before the setting
existed → `test_score_at_all_is_identical_to_before`.

**One predicate, both sides.** `registry.info_row_excluded(impact, level)` is the single rule.
The score applies it in `job_store_base.info_detail_rows` in the **same slot as job-level
`suppressed_codes`** — before site-scope election, R4 cluster suppression and the category cap — so
an excluded low-tier cluster parent cannot go on silencing children that are still charged
(`test_excluded_parent_does_not_silence_a_charged_child`), and an excluded site-scoped code is not
elected anywhere. `compute_impact_health`, `compute_page_health`, `compute_citability_grade`, the
Agent Health score, the By-Page grade and the page-priority queue all take the job's level, so no
per-page number disagrees with the site number. The lists apply the same predicate through
`api/services/info_tier_filter.py` on `/results`, `/results/{category}`, `/pages/issues`, the
prevalence rows and every export. Measured on livingsystems.ca (46–48 pages): all 83–84 ·
notable 87–88 · key 96 · none 97 — the Notable tier is where most of the score lives, and `key` is
nearly `none`. Tightening the level never lowers the score
(`test_score_never_decreases_as_the_level_tightens`); `none` keeps every warning.

**Why the score follows the setting when the domain filter (F1) does not.** F1 is a
presentational rule the operator can add and remove in seconds, so it must not move the grade.
`info_detail` is chosen once, at scan time, is stamped on the job, and is *named beside every number
it changed* — it is a declared scope, not a hidden filter. The controls that keep it honest:

1. **Disclosure everywhere.** The summary carries `info_detail`, `info_by_tier`, `info_scored`,
   `info_excluded` with `info_scored + info_excluded == by_severity.info` always; every list
   response carries `info_filtered: {hidden, by_tier, info_detail}`; every issue carries `info_tier`
   and `scored`. `by_severity` and `total_issues` are the **stored** counts and never move.
2. **The score is a property of the scan, not the view.** `?info_detail=all` on the list endpoints
   is **reveal-only** — it can loosen the job's level, never tighten it (`resolve_info_detail`), and
   never changes the score. Revealed rows carry `scored: false` and render dimmed with "not counted in
   the health score". The Results page shows the level under the score ("scored at Notable and key
   only · 98 info notices excluded"), the Info card shows the scored count with the excluded count
   beneath it (and stays clickable when everything was excluded — the reveal lives behind it),
   "Total Issues" reads "found · N scored", info badges read "info · Key / Notable / Low", and each
   category tab, the info severity view and the Page Audit drawer carry a "Show excluded info" toggle
   or note. By Page's `issue_counts` count the kept rows with `info_excluded` beside them, so a page
   is never listed as "5 issues" whose drawer shows one. The `AI_HIGH_VALUE_UNCITED` health gate and
   the CSV (`info_tier` column) follow the level too.

   **A count beside a score shows the population the score charged (P5.2, 2026-09-04).** A category
   tile is a *button*: its number is a promise about the list it opens, and that list is filtered by
   the level. Tiles therefore render `by_category_scored`, with a muted "+N not scored" line
   wherever `by_category_excluded` is non-zero — the count and its caveat ship together, because at
   `info_detail="none"` a tile showing a bare `0` is indistinguishable from a clean category (P31),
   which is the same failure the "not checked" line exists to prevent, arriving by another route.
   Before this, tiles read `by_category` (every stored row) and a `metadata` tile could read **2**
   and open an **empty list**.

   The same rule binds every caller of `get_pages_with_issue_counts`: the level is passed at every
   call site, pinned by a structural test, because the parameter defaults to `"all"` and three of
   the four callers had omitted it. On those paths the row came back `info_excluded: 0` for a job
   that excluded rows — a disclosure field asserting the opposite of the truth, which is worse than
   having none (P12/P24). The PDF's per-page rows print `N Info` from the kept count and append
   `(+N excluded)`; its "Total Issues Found" reads `5 (2 scored)`; its own "Issues by Category"
   table and the Excel category sheet count the scored map and print `0 (2 not scored)` where the
   level emptied a category. The phrasing throughout is the one the Results panel has used since
   the setting shipped.

   **A list narrowed by the level says so, and can be widened (P5.3, 2026-09-04).** `/pages`
   returns `info_filtered: {hidden, by_tier, info_detail, pages_hidden}` like its three siblings,
   and accepts the same reveal-only `?info_detail=`. `pages_hidden` is the field only this
   endpoint needs: on `/results` the level removes *rows* and the shorter list is itself visible;
   on `/pages` it can remove a whole **page** from the page list, and a page that is not listed
   leaves no other trace. It counts pages that **changed qualification** for the request's
   `min_severity` — not pages that merely lost a row, which are still listed — and is 0 whenever
   `min_severity` is unset. `hidden`/`by_tier` are job-wide (`get_info_excluded_report`), because
   summing the returned rows would miss the rows on the pages the level removed.

   By Page renders `issue_counts.info_excluded` as a muted `+N not scored` chip, so a page whose
   findings were all excluded is not pixel-identical to a clean one, and states the level above
   the table. "Top 10 Pages to Fix" filters on the scored counts, so such a page is not listed at
   all; it carries the same sentence driven by **`hidden`**, not `pages_hidden` — that component
   fetches without `min_severity`, where `pages_hidden` is 0 by the contract above. An
   unrecognised `min_severity` is **422 `INVALID_SEVERITY`**: the store's rank table maps an
   unknown value to a rank that admits every severity, so an unvalidated typo meant "everything"
   rather than "no match" (P14).

   `/page-priority` states `info_detail` beside its rows for the same reason: every `health_score`
   and `citability_grade` in them is computed at the job's level.

   **Prevalence reads the stored finding, not today's catalogue (P5.4, 2026-09-04).**
   `compute_prevalence` takes `(code, url, impact, severity, category)` — the last three read
   from the row — and `Prevalence` carries `impact`, so `_prevalence_for_display` applies
   `info_row_excluded` to the same value the lists use. It previously took `(code, url)` pairs
   and re-derived everything from `_CATALOGUE`/`derive_impact`, so after any recalibration an old
   job's prevalence table and its own issue list disagreed by a code — in the upward direction by
   *naming a code that appears in no list*, which is the "quick win you cannot find" that
   `_prevalence_for_display` was written to prevent.

   **A code the catalogue has forgotten keeps its row.** Prevalence used to skip anything
   `_CATALOGUE.get(code)` returned `None` for; a code deleted in the §7 merge still has stored
   rows that the lists show, `by_severity` counts and the health score charges, so dropping it
   made the two tables disagree on live data (six such codes, 4,559 rows). Only a code the
   catalogue *knows* can be declared site-scoped — an unknown code has page URLs, which is what
   page-scoped means. Where one job holds two impacts for a code (a rescan under a newer model),
   the **maximum** wins: prevalence escalates, so it must never demote a code below a value some
   row in that job actually carries.

   `human_description` and `category` still come from the catalogue: they are labels, not
   judgements, so improved wording reaches an old report, while a stale impact would be an
   arithmetic error. Where the catalogue has forgotten the code it can supply neither, and the
   stored values are the only honest source. The choice of the stored value over the derived one
   is the same principle `scoring_model_version` and `ISSUE_EMISSION_VERSION` encode: an old job
   is not restated under today's rules.

   `registry.info_row_excluded` remains **the** predicate: the score
   (`job_store_base.info_detail_rows`), the lists, the exports and `_info_tier_counts` all call it.
   `sqlite_store._kept_info_sql` is its SQL restatement for the two count queries that aggregate in
   the database rather than in Python, and the two are pinned against each other over the whole
   (impact × level) grid by `TestSqlPredicateMirrorsThePython`, executed through SQLite rather than
   string-compared. That test exists because the restatement was **not** a mirror: it omitted
   `info_row_excluded`'s opening `if impact >= 4: return False` — a row in the warning/critical band
   is never excluded, whatever the level — so for a `severity='info'` row at impact ≥ 4 (there are
   thousands: `CONVERSATIONAL_H2_MISSING`, `NOT_IN_SITEMAP`, `SCHEMA_MISSING`) a tile at `none` read
   0 while the list it opened had 1, and By Page had reported "0 issues (1 excluded)" for a page the
   score charged since the setting shipped. A predicate restated in a second language needs a test
   that runs both, not a docstring that says they agree.
3. **Exports say it.** PDF and Excel carry "Scored at info detail 'notable': N info notices (…)
   excluded from this audit and from its health score by the scan setting" through the same caveat
   channel as F1; CSV is filtered the same way.
4. **Comparison is guarded.** `/comparison` returns `comparable: false` with
   `reason: "info_detail differs (notable vs all)"` when the two jobs were scanned at different
   levels; the delta is still returned. (No frontend consumer of `/comparison` exists today; the flag
   is there for when one does.)

→ `tests/test_info_tiers.py`, `tests/test_info_tiers_integration.py`,
`frontend/src/components/__tests__/InfoDetail.test.jsx`,
`frontend/src/pages/__tests__/Home.infoDetail.test.jsx`. Thresholds: `docs/thresholds.md`
"Info tiers".

### 4.1 Metadata category

Title, meta description, OG tags, canonical, favicon. Notable codes:
- `TITLE_MISSING` (critical) — page has no `<title>` tag
- `TITLE_TOO_LONG` (warning) — title >60 chars
- `TITLE_DUPLICATE` (warning) — same title on ≥2 pages. Pages that set
  `rel=canonical` to a *different* URL (e.g. paginated archive pages 2/3 that
  canonical → page 1) are excluded from duplicate grouping — they have
  self-declared as a secondary view and are not flagged (nor listed in another
  page's `duplicate_urls`). Same exclusion applies to `META_DESC_DUPLICATE` and
  `TITLE_META_DUPLICATE_PAIR`.
- `META_DESC_MISSING`, `META_DESC_TOO_LONG`
- `OG_TITLE_MISSING`, `OG_DESC_MISSING`, `OG_IMAGE_MISSING`
- `TWITTER_CARD_MISSING`
- `CANONICAL_MISSING` — only fires when (a) page has query string, OR
  (b) page is a near-duplicate, OR (c) canonical points externally
- `TITLE_H1_MISMATCH` — title and H1 differ significantly

### 4.2 Heading category

H1 / hierarchy / banner-suppression handling. Notable codes:
- `H1_MISSING` (critical) — no H1 found on the page
- `H1_MULTIPLE` — more than one H1 (excluding banner-detected ones)
- `HEADING_SKIP` — heading hierarchy skips a level (h2 → h4)
- `HEADING_EMPTY` — heading tag with no text
- `CONVERSATIONAL_H2_MISSING` — no question-shaped H2 headings (AI-readiness)

The banner-suppression logic detects theme-injected banner H1s
via CSS classes and excludes them from `H1_MULTIPLE` calculations.

### 4.3 Broken-link / redirect category

External link checking, redirect chain detection, login redirects.
- `BROKEN_LINK_404` (critical), `_410`, `_5XX`, `_503`
- `REDIRECT_LOOP` (critical), `_CHAIN`, `_301`, `_302`
- `EXTERNAL_LINK_TIMEOUT`, `EXTERNAL_LINK_SKIPPED`
- `LINK_EMPTY_ANCHOR` — `<a>` tag with no link text and no `aria-label`

**Politeness when verifying somebody else's host (EL1–EL4, 2026-09-03).**
`crawl_delay_ms` — robots-aware — governs how gently the crawler treats the site
being audited, and governed nothing at all about the third-party hosts it fires
HEAD requests at to verify that site's outbound links. External checks ran behind
one global semaphore of 10 with **no per-host bound**, so ten links to one host
meant ten simultaneous connections to a stranger's server — a footprint we would
not accept pointed at us, whatever it does to our findings. Now:

- **one request per host at a time** (`_EXT_PER_HOST_CONCURRENCY`), with the
  global cap of 10 unchanged, so links to *different* hosts still go in parallel;
- **0.25 s between checks to the same host** (`_EXT_PER_HOST_DELAY_S`) — free on
  a site whose links are spread across many hosts, decisive on a repeated one;
- **429 is retryable** (`fetcher._RETRYABLE_STATUSES`) and `Retry-After` is
  honoured in both RFC 9110 forms, **capped at 5 s** so a hostile header cannot
  stall a crawl. 429 is the canonical rate-limit response and LEARNINGS' review
  checklist names it first among retryable failures; the retry set was 5xx only,
  on the reasoning that 4xx is deterministic;
- **a rate limit that survives the retries is reported as unverified, never as
  fine.** `issue_for_status` returns `None` for 429, so a throttled link used to
  produce no finding at all and was counted as verified and working — "we could
  not check" rendered as "checked, it works" (P2). It now emits
  `EXTERNAL_LINK_TIMEOUT` (impact 1, info, documented in `authority.yaml` as
  "recorded as unverified, not as broken") carrying the real `status_code: 429`.

This was found while investigating a batch of `BROKEN_LINK_503` findings and is
**not** their cause — those destinations block automated clients; see the
bot-block handling below. Both are recorded so neither is mistaken for the other.
→ `tests/test_external_link_politeness.py`

**A URL the fetcher cannot build must not be able to abort a crawl (LX1–LX3, 2026-10-07).**
`kcfamilysystems.org` could not be scanned at all. Two jobs reached
`checking_external_links` having crawled 109 pages, then died with
`Invalid non-printable ASCII character in URL, '\n' at position 80.` and were
written as `failed`; `crawled_pages` held **zero rows for both**, so the whole
audit was discarded after it had already succeeded.

- **LX1 — the fetcher must never raise on a URL it cannot build.**
  `httpx.InvalidURL` subclasses bare `Exception`: not `HTTPError`, not
  `RequestError`. `fetch_page` caught only `TooManyRedirects` and `RequestError`,
  so the error left the module and surfaced in the job-failure handler.
  `fetch_page` now also handles `InvalidURL`, `StreamError` and `HTTPError`,
  returning the same `FetchResult(status_code=0, error=...)` shape every caller
  already handles, so the contract holds for callers not yet written.
  `tests/test_unfetchable_url_does_not_abort_crawl.py` asserts the whole of
  httpx's exported exception taxonomy against the handlers actually present in
  the shipped function (read with `ast`), so a future httpx release adding a
  sibling fails the suite rather than reopening the hole.
- **LX2 — no single third-party link may abort a job.** Every other `fetch_page`
  call site in the engine already carried a guard (the page loop, the HTTPS/WWW/
  llms.txt probes, the AMP loop); the external-link phase — the only one that
  fetches up to `_EXTERNAL_LINK_CAP_PER_JOB` third-party URLs — was the one
  without. It now degrades a single link to "not verified" and continues, guarded
  on `Exception` rather than on the type that bit us, so the *next* unanticipated
  failure from a third-party host costs one link instead of the audit.
- **LX3 — an unattempted request is not a slow destination.** An unbuildable URL
  arrives with `status_code = 0`, where it used to fall into
  `EXTERNAL_LINK_TIMEOUT` and be described as *"did not respond — destination may
  be slow or unavailable"*. No request was sent, so that is a claim about a third
  party we never asked (P14 — the same mislabel R0.4 removed from
  `PAGE_TIMEOUT`). It is filed as `EXTERNAL_LINK_SKIPPED` (impact 0, so the site
  is not charged for a link the tool could not check) carrying the offending href.
  The href is truncated and flattened by `_display_href` before it reaches any
  finding, log line or PDF: the live value is 317 characters of swallowed markup
  with embedded newlines, which corrupts the layout of every surface that renders
  it raw.
- **Verified end to end on the live site:** 109 pages, 1754 findings, 217 external
  links checked, `cancelled == False`, and **0 `EXTERNAL_LINK_TIMEOUT` findings
  site-wide**. Two mutations, each red on the named test: disabling the
  `InvalidURL` handler turns six red, disabling the per-link guard turns exactly
  one red (the case that raises a novel `RuntimeError` rather than the type that
  caused the incident).
- **Not remotely triggerable.** A server cannot inject this through a redirect
  `Location` containing a control character: httpcore rejects it at the wire
  (`illegal header line`), which arrives as `httpx.RemoteProtocolError`, a
  `RequestError` that was already handled. The defect needs malformed markup on
  the audited site's own page.
- **Known limitation.** The per-page collapse in `checkers/links.py` rebuilds an
  issue's `extra` from the *first* member of its `(page, code)` group, so a
  per-issue key such as `not_checked_reason` survives only when that issue is
  first. When several links on one page are unverified, the malformed one does not
  carry its own reason tag — what is guaranteed, and tested, is that its href
  remains in `affected_targets`.
→ `tests/test_unfetchable_url_does_not_abort_crawl.py`.

**A destination that blocks bots is unverified, not broken (BB1–BB4, 2026-09-03).**
A scan produced 9 `BROKEN_LINK_503` findings, all resolving to `amazon.ca` — 7
directly, 2 via a shortener's own `www` hop. Amazon answers automated clients
with 503; every link worked for a human. Two faults:

- **The skip list was matched against the link as written, never where it lands.**
  `_BOT_BLOCKING_DOMAINS` is consulted *before* the request, so a URL shortener
  hid the destination entirely. The decision now also consults `final_url`, which
  `fetch_page` has always returned.
- **The engine contradicted the citation stored against its own code.**
  `authority.yaml` records RFC 9110 §15.6.4 for `BROKEN_LINK_503`: *a transient
  condition, not a broken destination*. For an **external** host the tool cannot
  distinguish "temporarily down" from "blocking us" — both mean *we could not
  verify* — so an external 503 surviving the retries is now
  `EXTERNAL_LINK_SKIPPED` (**impact 0**: the tool learned nothing and must not
  charge the site for it). **Internal 503s keep `BROKEN_LINK_503`** — we are
  already crawling that server, so "it blocks bots" is not the explanation.

Scoped deliberately: only 503, plus 429 (a rate limit means the same thing — we
could not verify — and is filed with it rather than under "slow link", whose help
text says the destination did not answer). An external **404 or 410 stays a
finding even from a listed host**, because a deleted page is a definite answer
and calling it unverified would drop it to impact 0. A success stays a success:
the `>= 400` guard means a listed host reached through a redirect that answers
200 is reported as verified, not skipped — a *direct* link to a listed host is
never requested at all, which is what listing one means.

An external **403, 401 or 999** is also unverified (BL1, 2026-09-03). These
produced **no finding at all** — `issue_for_status` maps 404, 410, 503 and 5xx and
returns `None` for the rest — so a Cloudflare or Akamai bot wall, which answers
403, was counted as a verified working link. The decision this needed, made
explicitly: a 403 is genuinely ambiguous, a bot wall (works for a visitor) or a
real permission gate (works for nobody anonymous), and we cannot distinguish
them. "Unverified, here is the status, open it yourself" is true under both
readings; "broken" is false under one and "fine" is false under the other.
Silence was the worst of the three, because it asserted the link was fine. The
set lives in `engine._UNVERIFIABLE_STATUSES`. **Internal 401/403 is unchanged
and out of scope** — a crawler blocked from the site's own page is a different
question, and no evidence has been gathered on it.

Reclassified rows stay in `PER_TARGET_CODES`, so many unverified links on one
page collapse to a single row. Without that, moving them out of `BROKEN_LINK_503`
would have turned 10 findings into 10 stored rows, and `by_category.broken_link`
is the figure rendered under the label **"Broken Links"** — a page of 50 Amazon
links would have shown 50 "broken links" immediately after the change made to
stop calling them broken (P16).

**Amazon is deliberately NOT in the skip list.** Adding it was the first attempt
and made things worse: the list means "do not even ask", so Amazon links stopped
being checked at all and a genuinely dead product link would never be caught
again. The list is for hosts where asking is pointless (LinkedIn's 999,
Facebook's login wall); everything else is covered by the 503 rule, which needs
no list and cannot go stale. `EXTERNAL_LINK_SKIPPED`'s wording is
destination-neutral accordingly, and its evidence names the host and status that
produced it.
→ `tests/test_bot_blocked_destinations.py`

**A status is reported whatever the content type (D1, 2026-09-03).** The crawl
branches on `is_html` / `is_asset`, and a response with **no `content-type`
header** fell to the "unknown binary" arm where no checks run — so a bare 503 or
500 from a misconfigured server, the case where the status matters most, was
crawled, stored and reported as nothing (P2). The branch still decides which
*content* checks run; it no longer decides whether the *status* is heard.

**Comparability across a change in what we emit (D5, 2026-09-03).**
`ISSUE_EMISSION_VERSION` is stamped on every job beside `scoring_model_version`,
and `/comparison` declares two jobs **not comparable** when the stamps differ,
naming the reason. The two questions are distinct: the scoring model is *how we
score*, the emission version is *what we produce*. ND1 (one row per cluster
member) and BB3 (external 503s out of `broken_link`) both moved row counts for
reasons that are not the site, and `comparable` knew only about `info_detail` and
partial analysis. A **missing** stamp is never read as equal — every job crawled
before this existed has NULL, and treating that as "same as mine" is how a silent
false comparison happens (P12). Bump the constant whenever a change alters which
rows a crawl produces for an unchanged site.

- `ANCHOR_TEXT_GENERIC` — anchor text is "click here", "read more", etc.

### 4.4 Crawlability category

- `ROBOTS_BLOCKED` (critical) — page blocked by robots.txt but still reachable
- `NOINDEX_META`, `NOINDEX_HEADER` — distinguishes meta-set noindex from header-set
- `THIN_CONTENT` — fewer than 300 words; suppressed for noindex pages
- `ORPHAN_PAGE` — no internal link points to this page. Emitted **only when the
  crawl covered the whole site**: it is an absence-proof, and an inbound link
  living on a page the crawl never fetched is indistinguishable from no link at
  all. A content-type partial scan, a `max_pages` truncation, or a cancellation
  suppresses the check entirely rather than reporting every scoped-out linking
  page's targets as orphans. The reason is recorded on the job as
  `orphan_detection` — `{status, pages_analysed, pages_out_of_scope,
  archives_skipped, pages_links_unread}`, with `status` one of `complete`,
  `skipped_partial_scan`, `skipped_truncated`, `skipped_cancelled`,
  `skipped_single_page`, `skipped_failed`, `not_run`. It is returned in the
  crawl summary and rendered as its own state by the Orphaned Pages panel, the
  Results tile, the PDF caveats section and the Excel summary. A suppressed
  check yields zero orphans, so no surface may read zero as "none found", and
  any unrecognised status must be treated as "did not run". Even a `complete`
  crawl discloses two residual gaps: `archives_skipped` (WordPress archives are
  skipped before their outbound links are read) and `pages_links_unread` (pages
  that timed out, hit a login wall, or failed to parse). Link discovery reads
  every crawled page, not only those passing the HTML filter. The same gate and
  the same coverage record govern `GET /api/fixes/orphaned-media/{job_id}`,
  which is the identical absence-proof over the same page set.
  `orphan_detection` is `None` on audits crawled before this field existed.
- `HIGH_CRAWL_DEPTH` — page is >4 clicks from the homepage

### 4.5 Security and URL structure

- `HTTP_PAGE` — page served over HTTP (not HTTPS)
- `MIXED_CONTENT` — HTTPS page loads HTTP resources
- `MISSING_HSTS` — site doesn't send Strict-Transport-Security
- `UNSAFE_CROSS_ORIGIN_LINK` — `target="_blank"` without rel=noopener
- `WWW_CANONICALIZATION` — both www and non-www resolve without redirecting
- `URL_UPPERCASE`, `URL_HAS_SPACES`, `URL_HAS_UNDERSCORES`, `URL_TOO_LONG`

### 4.6 AI-readiness category (60 codes)

All ai_readiness codes carry a confidence label per the spec:

- **Established** (9 codes) — robots.txt / AI bot directives, plus direct markup validation:
  - `SCHEMA_VISIBLE_MISMATCH` — A value declared in JSON-LD structured data does not appear in the page's visible text. The author/publisher-node guard (`_is_author_publisher_node`, `api/services/schema_typing.py`) excludes structural nodes — including the WordPress SEO-plugin byline `Person` node (`/schema/person/<hash>` `@id`) — so a legitimate author graph-node does not fire the check site-wide (V2 false-positive fix, 2026-07-06). → adversarial + true-positive-preserved tests.

    **Both sides are decoded before comparison (SV1, 2026-09-03).** The two
    strings arrive through different decoders: visible text comes from
    `soup.get_text()`, so entities are already resolved, while the schema value
    comes from inside `<script type="application/ld+json">` — script content is
    **raw text**, and an HTML parser does not decode entities there. Yoast writes
    `&#8217;`, so the JSON string literally held `don&#8217;t` while the page
    showed `don’t`, and the check reported text identical to a reader as missing.
    Every one of the 98 `Article.headline` findings in the development store
    carried an entity — a 100% false-positive rate on a check with **impact 6**
    and `Established` confidence citing Google's markup-must-match rule.
    The **schema value only** is decoded (`_normalize_schema_value`); the visible
    side is not. `soup.get_text()` has already resolved entities, so a literal
    `&#8217;` surviving into the visible text means the source was
    double-encoded and a visitor genuinely sees `don&#8217;t` on screen —
    markup declaring `don’t` then really does differ from what the page shows,
    and must still be flagged. This does not loosen the check: the only strings
    it newly matches differ solely by encoding, and a value whose words are
    genuinely absent still fails (asserted directly, and `&#038;` must not start
    matching the word "and"). Deliberately **not** widened further — decoding
    the visible side, or folding typographic quotes and dashes to ASCII, cleared
    no additional case in evidence, and every widening of an impact-6 check is a
    chance to hide a real mismatch. The first version of this fix decoded both
    sides and was narrowed by the cold sweep.

    The premise the fix rests on — script content is raw text, body text is
    decoded — is asserted against a real parser
    (`TestTheParserBoundaryThisFixRestsOn`), not merely stated here: every other
    test in the file hands the function two pre-built strings and so cannot tell
    whether the boundary behaves as claimed. The reported value is decoded for display too
    (SV2): the raw string put markup in a client report and could not be matched
    against what the operator sees in the WordPress editor, and the 120-character
    display budget was being spent on `&#8217;`.
    → `tests/test_schema_visible_mismatch.py::TestHtmlEntitiesInTheSchemaValue`,
    `::TestTheReportedValueIsReadable`.
  - `AI_PREVIEW_SUPPRESSED` — X-Robots-Tag suppresses search/AI previews (`nosnippet` or `max-snippet:0`).
  - `AI_PREVIEW_BLOCKED_AT_BOT` — X-Robots-Tag directive specifically blocks an AI crawler (e.g. GPTBot).
  - `AI_CITED_PAGE` — Page has ingested AI citation count > 0 (informational positive signal).
  - Also includes legacy established codes: `AI_BOT_SEARCH_BLOCKED`, `AI_BOT_TRAINING_DISALLOWED`, `AI_BOT_USER_FETCH_BLOCKED`, `AI_BOT_DEPRECATED_DIRECTIVE`, `AI_BOT_BLANKET_DISALLOW`.

- **Reasonable proxy** (21 codes) — schema typing, JSON-LD extraction, date metadata, cloaking detection, plus:
  - `AI_CONTENT_NOT_IN_TEXT` — Key content is carried by images/video or locked inside an embed (iframe/PDF) that AI systems cannot read as text.
  - `CONTENT_DATE_STALE_VISIBLE` — The visible date shown on the page is old enough that the content reads as stale for its page type (cadence aware).
  - `AI_NO_VISUAL_COMPANION` — A substantial text page (article/service/FAQ) has no images or video to support its content (info nudge).
  - `AI_HIGH_VALUE_UNCITED` — Page is structurally healthy but has zero ingested AI citations.

- **Heuristic** (30 codes) — llms.txt, passage-quality, content-thinness micro-checks, plus:
  - `GEO_SUMMARY_BURIED` — Positional answerability auditor: the first substantive content node under an H2 or H3 is pushed down by non-content blocks (images, embeds, wrapper divs).
  - `AI_MAIN_CONTENT_LOW_RATIO` — The main content is less than 40% of the page's visible text (navigation, sidebar, or footer dominate).
  - `CONTENT_STAT_OUTDATED` — The page states an old year (≥24 months old) in a way that reads as current, with no mention of the present year.

**Improvements & Logic Highlights:**
- Schema blocks (`schema_blocks`) accurately flatten `@graph` nesting, with comprehensive handling for malformed JSON and arrays of objects at the root.
- Passage heuristics (e.g. `PARA_TOO_LONG`) explicitly strip structural chrome (`script`, `style`, `nav`, `header`, `footer`, `aside`) before counting to eliminate boilerplate false positives.
- `STATISTICS_COUNT_LOW` and `QUOTATIONS_MISSING` evaluate occurrences over a generous 1500-word window, preventing false penalties on longer articles.
- `LLMS_TXT_INVALID` validity follows the **llmstxt.org spec**, not stricter invented rules: after stripping a leading UTF-8 BOM, a file is `INVALID` only when it has **no Markdown H1 `# Title`** (soft-404 / non-Markdown body). A summary, section links, and link count are all optional — there is **no blockquote requirement, no minimum-URL requirement, and no 20-URL cap** — and no `text/plain` MIME requirement (see §4.6 fetcher note). This clears false flags on standard Yoast-generated files. A missing file is `LLMS_TXT_MISSING`; a soft-404 body still flags. → `docs/thresholds.md`, regenerated `docs/issue-codes.md`.
- **Fetcher body decoding.** `fetch_page` (`api/crawler/fetcher.py`) decodes non-HTML `text/*` bodies into `FetchResult.text` (size-bounded), so `text/plain` files such as `/llms.txt` are validated against real content rather than an empty body (2026-07-06 P2/P3 fix).

### 4.7 Other categories

- **Duplicate** — cross-page title/meta_desc detection
- **Sitemap** — `SITEMAP_MISSING`, `NOT_IN_SITEMAP`
- **Image** — oversized (>200 KB), oversized intrinsic (>2× rendered), missing alt text
- **Performance** — page size limit (default 300 KB), excessive external scripts

### 4.8 Performance & Authority Audit (GSC Integration)

TalkingToad integrates with Google Search Console (GSC) to correlate structural health with real-world search performance. This "reality-check layer" helps prioritise SEO fixes based on impact.

- **GSC Data Ingest:** An OAuth-based service (`GSCClient`) that fetches per-page performance metrics: clicks, impressions, CTR, and average position. Supports exponential backoff and 12-hour caching.
  - **One pull covers one whole calendar month (2026-11-28).** `POST /api/gsc/ingest`
    takes an optional `period` (`YYYY-MM`); omitted, it is the most recent month
    Search Console has finished settling (`GSC_SETTLE_LAG_DAYS`, `docs/thresholds.md`).
    The response discloses `coverage_start`, `coverage_end` and `period_settled`,
    and the ingest banner names the month it covered.
    *Why:* the Performance Ledger is `PRIMARY KEY (url, period)`, so the period
    label is not a caption — it decides which row a pull overwrites. The ingest
    previously queried a rolling 30-day window ending today and labelled it with
    the clock's month, which filed part of one month under another month's key
    and let a second pull in the same month overwrite the first. Both ingest
    paths now mean the same thing by `period`: the month the data covers. A
    malformed or future `period` is a 400 and writes nothing.
- **Authority Matrix:** Correlation of per-page HealthScore with GSC performance metrics categorises pages into a 2x2 matrix:
  - **Vulnerable Stars:** High performance / Low HealthScore. Top priority for structural remediation.
  - **Hidden Gems:** Low performance / High HealthScore. Structurally sound but potentially mismatched for search intent.
- **Performance Ledger:** A persistent record (`PerformanceRecord`) of per-page metrics over time, including lifecycle dates:
  - `page_created_at`: Discovery date.
  - `last_technical_improvement_at`: Set when a WP fix is applied or page is re-scanned with an improved score.
- **Refresh Triggers:** Automated "Review for Improvements" flags based on:
  - **Staleness:** >180 days since the last technical improvement.
  - **Traffic Decay:** >20% drop in clicks compared to the 3-month average.

**Performance Bundle ingestion (2026-08-06, Phase 1 — PB1/PB2/PB6/PB8).** In
addition to the in-app OAuth `GSCClient`, the same Performance Ledger can be fed
by a **source-agnostic `PerformanceBundle` (v1)** pushed from a sibling reporting
app that already owns GSC/GA4/GTM OAuth — so TalkingToad gains GA4 (sessions,
engagement, **conversions**, AI-referral) and GSC index-state per URL **without
adding any Google OAuth or unparking the multi-tenant identity model** (Option A;
`docs/TODO-MULTITENANT.md`). TalkingToad owns *consumption*; the sibling app owns
*acquisition*. The existing `/api/gsc/ingest` is just one producer of the same ledger.

- **Contract:** one bundle = one site + one `period` (YYYY-MM). Every field except
  `bundle_version`, `site_url`, `generated_at`, `period`, and `pages[].url` is
  optional; **absence means "unknown", never zero** (P2) — GA4 fields on
  `PerformanceRecord` are nullable and never coerced to 0.
- **Endpoint:** `POST /api/performance/ingest?job_id=…` (`api/routers/performance.py`,
  `require_auth`). **PB6 domain guard:** `bundle.site_url` must be the same site as
  the job's `target_url` (`is_same_domain`) or the call returns 403 `DOMAIN_MISMATCH`
  with zero rows written (a scheme/host-less `site_url` is a distinct 400
  `INVALID_SITE_URL`). Returns `{ingested, sources, period, unmatched_urls,
  invalid_urls, stale, deferred}`.
- **One join key (P11):** a matched row is stored under the **crawled page's** URL —
  the same key the page-priority consumer reads by — so a bundle/crawl difference of
  only a trailing slash / `www` / scheme still lands on the right row (storage, diff,
  and lookup share one key). Bundle URLs matching no crawled page are **held out** in
  `unmatched_urls`, not persisted under an orphan key; unparseable URLs go to
  `invalid_urls` without aborting the ingest (P2).
- **Merge (P8):** a bundle is authoritative only for the fields it carries — the
  router read-merges and the store COALESCE-merges so a GA4-only bundle never zeroes
  prior GSC and a GSC-only producer never wipes GA4. Re-ingest updates, never
  duplicates. A row that carries fields forward from an older bundle is stamped with
  the **oldest** contributing source's date, so freshness is never over-reported.
- **`deferred`** (query-level / site-level payloads accepted but persisted in a later
  phase) is surfaced, not dropped (P2).
- **Freshness (PB8):** `source_generated_at` is stored; `is_stale()`
  (`performance_freshness.py`, default 35-day window) drives a staleness signal so
  bundle-derived numbers are never shown as current when old.
- **Not yet (Phase 2/3):** striking-distance→rewriter (PB3), coverage/cross-signal
  diff (PB7), conversion-weighted priority (PB4), index reconciliation (PB5), GTM-audit
  surface (PB9). Spec: `docs/pending/2026-08-06_performance-bundle-ingestion.md`.

### 4.9 Agent-readiness checks (Phase 1)

A coherent set of checks describing how findable, parseable, and operable a
site is to AI crawlers (citation agents) and basic task-executing agents.
Phase 1 reuses shipped codes where they already cover the intent and adds
task-side codes for the gaps.

**New categories:** `rendering`, `semantic_html` (joining `ai_readiness`).

| Code | Category | Scope | Fires when |
|---|---|---|---|
| `JS_DEPENDENT_NAVIGATION` | rendering | per page | A navigation region exists but contains no usable links in the raw HTML (menu built client-side). In-page `#section` anchors count as links and do not fire. |
| `NON_SEMANTIC_BUTTON` | semantic_html | per page | A `<div>`/`<span>` is used as a clickable control (inline `onclick`, or button class + `tabindex`) without an interactive ARIA role. |
| `INTERACTIVE_NO_ACCESSIBLE_NAME` | semantic_html | per page | A `<button>` or text-style form field has no accessible name (text, `aria-label`, `title`, `<label>`, or placeholder). |
| `LANDMARK_MAIN_MISSING` | semantic_html | per page | No `<main>` / `role="main"` landmark. |
| `LANDMARK_NAV_MISSING` | semantic_html | homepage | No `<nav>` / `role="navigation"` landmark. |
| `PLACEHOLDER_LINK` | broken_link | per page | A navigational CTA's href is `#` / `javascript:void(0)`. JS toggles (accordions/tabs) and in-page anchors are excluded. |
| `WRONG_PLACEHOLDER_LINK` | broken_link | per page | A link points at a placeholder domain (example.com, localhost, a bare search-engine homepage). |
| `SCHEMA_ORG_MISSING` | ai_readiness | homepage | Homepage has no Organization/LocalBusiness JSON-LD. Confidence: Reasonable proxy. |
| `CONTACT_INFO_NOT_IN_HTML` | ai_readiness | homepage | Homepage exposes no machine-readable contact info (mailto/tel link, email, or phone in text). Confidence: Heuristic. |

**Reused (not duplicated):** AI-crawler access is the shipped `AI_BOT_*`
family (`check_ai_bot_access`, job-level — GPTBot/ClaudeBot/PerplexityBot/
Google-Extended, blanket-disallow, Allow overrides, 5xx/404). JS-content
absence is `RAW_HTML_JS_DEPENDENT`; FAQ-schema gap is `FAQ_SCHEMA_MISSING`;
content date is `DATE_PUBLISHED_MISSING`.

**FAQ detection (accordion-aware + AI-visibility, 2026-07-04).** FAQ questions
are extracted at parse time by `_extract_faq_blocks` (`parser.py` → `page.faq_blocks`)
from native `<details>/<summary>`, Elementor nested accordions
(`.e-n-accordion-item-title-text`), legacy toggle/tab widgets, and `<h?>` headings —
any title ending in `?`, deduped by normalized text (Elementor emits mobile+desktop
copies). This fixed a silent false-negative where `FAQ_SCHEMA_MISSING` only counted
`<h?>` questions and missed accordion FAQs with no literal "FAQ" heading; its `extra`
now reports an accurate `question_count` + per-container `sources` (was a misleading
`question_headings: 0`). Because the crawler reads raw HTML with no JS — exactly what a
non-rendering AI crawler sees — a new check **`FAQ_ANSWERS_NOT_IN_HTML`** (ai_readiness,
impact 4) fires when FAQ question titles are present but ≥ 2 (and ≥ 50%) of their answer
bodies are absent from source (< 40 chars), i.e. JS-injected on click and invisible to
AI. It is cluster-suppressed under `RAW_HTML_JS_DEPENDENT` when the whole page is a JS
shell (same root cause). Per the never-fabricate rule, it only reports absence.

#### Agent Health score

A second headline number alongside the SEO Health Score, surfaced in the
Results summary (`SummaryPanel`), the PDF report, and the Excel export. It
reuses the v1.5 Health-Score model — Page = `max(0, 100 − Σ impact)`, Site =
mean of page scores — but restricts the impact sum to **agent-relevant**
issues: categories `ai_readiness` / `rendering` / `semantic_html` plus the
two placeholder-link codes. Serialised as `summary.agent_health_score` (int
0–100) and `summary.agent_readiness.breakdown[]` (per-category counts and
impact). More failing agent checks never raise the score (monotonic
non-increasing).

### 4.10 Citation source parsing (R6, engine step 7b)

Real citations are extracted from each parsed page by `build_page_citations`
(`issue_checker.py`): an external body link to a non-social source, with the
anchor text captured as context (a bare-URL link becomes an orphan citation)
and the attribution style (`footnote` / `inline` / `mixed` / `none`) inferred
from the visible text. Post-crawl, `check_source_accessibility`
(`api/services/citation_model.py`, capped at 30 URLs) probes the cited source
URLs, and `citation_source_issues` emits **`CITATIONS_SOURCES_INACCESSIBLE`**
for pages whose cited sources cannot be reached. Per the never-fabricate rule
only real, parsed citations are considered. → `tests/test_r6_citations.py`

### 4.11 JS-render / cloaking checks (R7, engine step 7c, Playwright-gated)

`js_render_issues` (`issue_checker.py`) maps a `JSRenderResult` from the
optional Playwright renderer to issues, gated on `HAS_PLAYWRIGHT`: the step is
silently skipped when Playwright is absent and emits nothing on a render error
(a failed render is never reported as a finding). It can fire
**`JS_RENDERED_CONTENT_DIFFERS`** (significant content only appears after JS
runs), **`CONTENT_CLOAKING_DETECTED`** (rendered topic diverges from raw HTML),
and **`UA_CONTENT_DIFFERS`** (content served to AI-crawler user agents differs
from the rendered page). → `tests/test_r7_js_render.py`

### 4.12 GEO-LLM checks (R8, `POST /api/ai/geo-llm-checks`)

Opt-in, LLM-driven GEO checks for a single page (one LLM call). The endpoint
re-fetches and parses the page for its body text (the store does not persist
it), then `classify_geo_llm`/`parse_geo_verdict` (`api/services/geo_llm.py`)
classify it. `geo_llm_issues` maps the verdict to three codes —
**`CENTRAL_CLAIM_BURIED`**, **`CHUNKS_NOT_SELF_CONTAINED`**, and
**`PROMOTIONAL_CONTENT_INTERRUPTS`**. A failed or refused LLM response yields an
empty verdict, never a spurious finding (P14); pages under 200 words are
short-circuited with a `note`. Request `{page_url, job_id?}` → `{verdict,
issues: [{code, severity, priority_rank}]}`. → `tests/test_r8_geo_llm.py`

### 4.9 Scan content-type scoping (partial scan)

Lets the user restrict a crawl to a chosen subset of content types instead of
the whole site. Flow: enter a URL → choose **Full** (the existing whole-site
crawl, unchanged) or **Partial** → the app reads the site to discover its
content types → the user ticks one or more (Pages, Posts, Custom Post Types,
and/or Posts-by-category) → the crawl runs scoped to exactly that selection.

**Why an authoritative allowlist, not a URL guess.** A URL string cannot
distinguish a Page from a Post — WordPress permalinks are configurable, so
`/about/` (Page) and `/our-recap/` (Post) are structurally identical. Scope is
therefore an explicit URL set built from an authoritative source, never a
pattern match applied mid-crawl. `tests/test_crawl_scope.py::test_pages_only_excludes_lookalike_post`
is the adversarial guard: a Post whose permalink mimics a Page is excluded under
a Pages-only scope (P7).

**Discovery — `POST /api/crawl/discover-scope`** (`api/crawler/content_discovery.py`).
Read-only, no credentials, degrades across tiers and returns
`{is_wordpress, discovery_tier, types[], categories[], category_scope_supported, retryable, notes}`:
- **`rest`** — `/wp-json/` responds → enumerate public content types via
  `/wp/v2/types` (built-in non-content types excluded, all public CPTs kept) and
  categories via `/wp/v2/categories`; per-type counts from `X-WP-Total`.
  Category-by-post scoping supported here.
- **`sitemap`** — no REST but a typed `<sitemapindex>` exists → classify by child
  sitemap filename (`page-sitemap.xml`, `wp-sitemap-posts-post-1.xml`, etc. —
  Yoast/Rank Math and WP-core conventions). Pages/Posts/CPT scoping works;
  `category_scope_supported=false` (category sitemaps list archives, not member
  posts).
- **`none`** — the site was **reached** and definitively exposes neither REST nor
  a typed sitemap → only a full crawl is offered, with a note explaining why.
  `retryable=false`.
- **`unreachable`** (CLN0/SD, 2026-08-07) — the probes could **not reach** the
  site (network error, timeout, or 5xx after retries), so REST/typed-sitemap
  absence is *unproven*. Returns `retryable=true` with a "usually temporary — try
  again" note instead of the definitive dead-end; the frontend renders a **Try
  again** affordance rather than stripping the scoping option. A transient failure
  on *either* the REST probe (`_probe_wp_rest` → `"rest"`/`"absent"`/`"unreachable"`)
  or the sitemap tier (`SitemapResult.reachable`) yields this outcome — absence is
  only "none" when REST was definitively absent **and** the sitemap tier reached
  the site (P1/P2). All positive/definitive payloads carry `retryable=false`.

**Resolution + enforcement.** `POST /api/crawl/start` accepts
`settings.content_scope = {mode, type_keys[], category_ids[]}`. When
`mode="types"`, the server resolves the selection to a normalised, same-domain
URL allowlist (`resolve_scope_urls`) — REST collections per type / per category,
or classified sitemap URLs in the sitemap tier. An empty selection returns 422
`INVALID_SCOPE`; a selection that resolves to nothing returns 422 `SCOPE_EMPTY`
(never a silent full crawl — P2/P6). The engine
(`api/crawler/engine.py`) visits only allowlisted URLs plus the start URL
(always crawled so the homepage/summary resolves), filtering at both the
sitemap-seed and link-follow sites; distinct out-of-scope URLs are counted
(`CrawlResult.scope_skipped`) rather than dropped silently. `mode="full"` (the
default) reproduces the prior whole-site crawl byte-for-byte
(`tests/test_crawl_scope.py::test_full_mode_crawls_everything`).

**Security & robustness.** Discovery/resolution use an SSRF-guarded httpx client
(`make_ssrf_guarded_client`) that re-checks every request and redirect hop —
extending `fetch_page`'s per-hop SSRF guarantee to these auxiliary fetches
(P5). `_get_json` retries transient failures (network/5xx) with backoff, and
paginated collection reads use `X-WP-TotalPages` so a mid-pagination failure is
surfaced as a truncation note (returned as `scope_notes` on `/start`), never
mistaken for the end of the collection (P1/P9). The resolved allowlist is
computed server-side and never trusted from the client.
→ `tests/test_content_discovery.py`, `tests/test_crawl_scope.py`,
`tests/test_discover_scope_integration.py`,
`frontend/src/pages/__tests__/Home.scope.test.jsx`

### 4.10 "Search Everywhere" GEO — brand-entity + body-uniqueness (P1)

First phase of the GEO/AI-citability initiative (`PLAN-SEARCH-EVERYWHERE.md`,
derived from the "Search Everywhere Optimization" review). Five cross-page
`ai_readiness` codes, all detected post-crawl in
`api/crawler/checkers/cross_page.py` — crawl-only, no new external calls, no WP
calls. ⚠︎ Scores are provisional pending the R3→R5 refactor (`R5-REWORK`).

**Brand-entity consistency** (the technical underpinning of "be recognised by
name" — so AI reliably attributes content to one entity):
- `ENTITY_NAME_INCONSISTENT` (site) — the Organization name in JSON-LD differs
  across pages *after* casing + legal-suffix normalisation. Normalisation is the
  false-positive guard: "Living Systems Counselling Society" and "Living Systems
  Counselling" are one entity, not flagged. Emits one site-scoped issue listing
  the variants.
- `ENTITY_SAMEAS_MISSING` (page) — an Organization/Person block has no `sameAs`
  links to authoritative profiles (Wikipedia/Wikidata/socials). Does not fire on
  pages with no entity block.
- `AUTHOR_IDENTITY_INCONSISTENT` (site) — one author name under differing URLs
  (or vice-versa) across article schema. Heuristic tier (two real people can
  share a name).

**Body uniqueness** (find the thin, generic pages most exposed to AI
absorption). One shared pass shingles each page's lead content
(`first_1500_words`, 5-word n-grams), then computes a **site-wide boilerplate
set** = shingles appearing on ≥ max(3, 20% of eligible) pages:
- `NEAR_DUPLICATE_BODY` (site) — pages whose content-shingle Jaccard ≥ 0.80
  *after boilerplate removal* (nav/footer stripped — the false-positive guard).
  Clustered via union-find; exact all-pairs Jaccard ≤ 400 eligible pages, MinHash
  prefilter above (announced in logs, P9). **The finding is emitted on every
  member of a cluster** (ND1, 2026-09-02): each row carries
  `extra.near_identical_to` — the *other* members, never the page itself. The
  cluster is `near_identical_to` plus the row's own `page_url`; **`members` is no
  longer stored** (D3, 2026-09-03), because repeating the whole cluster on every
  row is O(N²) — ~5,000 urls for a 50-page cluster, serialised uncapped — and the
  ND1 spec kept it on a rationale ("the score's representative election reads
  it") that a later sweep disproved: the election never reads `extra`. Rows
  written *before* ND1 carry only `members` and still render, under "Pages in
  this duplicate group"; where both keys are present `members` is superseded so
  the same list is not printed twice (`issue_evidence.py`). Until then the check emitted one row, on the
  sorted-first member: the other pages' own Page Audit said nothing, and no
  surface named the page a flagged page duplicated — the partners were computed
  and never rendered (P25). The code stays **site-scoped**, so R5.1's
  representative election still charges the health score **once per cluster**;
  only the stored row count rises, which is the truth (each of those pages has
  the problem). `tests/test_site_scope.py` pins that the score is unchanged by
  the extra rows. Two consequences, both declared rather than incidental:
  **(a)** each member's own **per-page** health now reflects the duplication
  (`compute_page_health` scores a page from its own rows and has no job context
  to apply R5.1), so the other members enter the Page Priority queue and the
  striking-distance list — which is the point: five of six doorway pages used to
  be invisible. **(b)** the R5.1 representative election breaks impact ties by
  the **lowest URL**; it used to take the first page in `crawled_pages` order
  (crawl order, no `ORDER BY`), so the elected page depended on how many pages
  carried the code, and where the new representative sat at its category cap the
  deduction was absorbed and the site score *rose* with nothing changed on the
  site. The tiebreak is now a function of the affected pages alone.
- `BOILERPLATE_RATIO_HIGH` (page) — ≥ 60% of a page's shingles are the shared
  template — mostly boilerplate, low citability.

A prerequisite for the above: **the bare origin is the root** (ND3, 2026-09-02).
`normalise_url` maps an *empty* path to `/`, so `https://site.ca` and
`https://site.ca/` are one page in the crawl queue, in storage, and in every
cross-page check. Previously only a trailing slash on a non-empty path was
stripped and an empty path was left alone, so a scan seeded at the bare origin
crawled the home page twice and this check reported it as a near-duplicate of
**itself** on every scan of that site — 19 of the 37 `NEAR_DUPLICATE_BODY` rows
in the development database were that one artifact.
→ `tests/test_normaliser.py::TestBareOriginCrawlsAsOnePage` (drives the real
engine: asserting the normaliser against itself could not catch the consequence).

**Collapsing the rows already stored (LR, 2026-09-03).**
`scripts/migrate_collapse_duplicate_origin_rows.py` re-points a pre-ND3 job's
bare-origin issues, links and images at the slashed row and deletes the bare
`crawled_pages` row. It matters because `_compute_v15_health_score` merges the
two rows' issues under `RTRIM(page_url,'/')` while counting the page **twice** in
the denominator, so the home page is double-weighted at a merged deduction: 71
jobs affected in the development store, **24 with a score wrong by up to 3 points**, and
all 71 showing the home page twice in By Page. Dry run is the default; `--apply`
backs the database up first and refuses to proceed if the backup cannot be
written; a second run is a no-op.

**Collapsing the pages is only half of it.** The first version moved the rows and
left the findings that existed *because* the page was duplicated — 19 home pages
still reported as near-duplicates of themselves, citing a URL the job no longer
contained (cold sweep). For those codes the evidence **is** the finding. The
script therefore also: re-points URLs stored inside `issues.extra`; deletes a
cross-page duplicate finding that, after the collapse, names **no page other than
the one it sits on**; and de-duplicates issue rows that are byte-identical after
the move (~490 surplus rows, created by re-pointing both spellings onto one URL).

Two rules that had to be got right, because both delete rows:
- **Self-referential, not "fewer than two partners".** Counting distinct partners
  and deleting anything under two would have removed **553 rows** on the real
  database — every legitimate two-page duplicate, whose `duplicate_urls` holds
  exactly one entry. The correct test is whether the finding names any page other
  than its own, which deletes **73**.
- **Identical, not same-code.** Only rows with the same code *and* the same
  evidence are collapsed. Plenty of codes legitimately repeat on a page (one per
  image, one per link) and de-duplicating by code alone would delete real
  findings.

It also covers `fixes` and `fixed_issues`, which the first version missed —
`sqlite_store.py`'s job-expiry list is the authoritative enumeration and was not
consulted. `fixes` carries `UNIQUE(job_id, page_url, field)`, so a plain UPDATE
raises `IntegrityError` and, inside one transaction, aborts the whole migration:
the losing row is dropped instead.

Applied to the development store: 71 pages collapsed, 1016 rows re-pointed, 24
health scores corrected, 73 false findings removed, ~490 duplicate rows
de-duplicated. Identical-duplicate rows site-wide finished **below** the
pre-migration baseline (278 vs 284). It does **not** rewrite stored `health_score`
columns — the score is recomputed from rows on read, so collapsing the rows fixes
it, and writing a derived value would create a second source of truth.
→ `tests/test_migrate_duplicate_origin_rows.py`

Jobs crawled **before** ND3 keep whatever spelling they stored — 43 home pages
under the bare form alone, and 71 jobs holding both forms as separate rows with
different findings. `/rescan-url` and `/page-details` therefore resolve a page by
the **caller's own spelling first** (`_lookup_crawled_page`), then the normalised
form, then the other trailing-slash spelling. The frontend passes the url
straight from the page list, so the exact match is by construction the row the
operator is looking at: normalising first made the endpoints answer for — and
rewrite — the twin row on those 71 jobs, with `/pages/issues` (which does not
normalise) reloading the untouched original so the button looked inert.

All thresholds are config (env-overridable, `docs/thresholds.md`); old crawls
missing `schema_blocks`/`first_1500_words` degrade to no findings, never a crash
(P8); site-scoped checks skip sites under 3 pages. Adversarial guards written
first (P10): `test_entity_consistency.py::test_e1_2_normalised_no_false_positive`,
`test_near_duplicate_body.py::test_e2_2_boilerplate_excluded`.
→ `tests/test_entity_consistency.py`, `tests/test_near_duplicate_body.py`,
`tests/test_p1_serialization.py`

**P2 — schema completeness + author E-E-A-T** (`api/crawler/checkers/ai_readiness.py`).
All three are **page-type-gated on the relevant schema `@type` being present** —
they flag *incomplete* markup, never *absent* markup, so pages without the schema
stay silent (P7, no false positives at scale):
- `HOWTO_SCHEMA_INCOMPLETE` (page) — a `HowTo` block with no `step` list.
- `PRODUCT_REVIEW_SCHEMA_MISSING` (page) — a `Product` block with neither
  `review` nor `aggregateRating`.
- `AUTHOR_CREDENTIALS_MISSING` (page) — an article's author `Person` schema is
  bare (name only, no jobTitle/description/sameAs/url). A plain text byline with
  no author schema does **not** fire (that is `AUTHOR_BYLINE_MISSING`'s remit and
  would otherwise flood every blog post). `@graph` is descended.
→ `tests/test_schema_completeness_eeat.py`

**P3 — citability grade** (`api/services/job_store_base.py::compute_citability_grade`).
A per-page 0–100 GEO/AI-citability lens: cluster suppression applied first (so
co-firing signals aren't double-counted), then `100 − Σ(impact of charged
ai_readiness rows)`. Unlike overall page health it does **not** apply the
per-category cap (ai_readiness *is* the whole score here). A pure rollup of
already-emitted signals — no new detection. Returned as `citability_grade` per
page on both `GET /api/crawl/{job_id}/page-priority` and
`GET /api/crawl/{job_id}/pages`, and surfaced in the UI (owner-approved) as a
colour-graded badge (`CitabilityBadge`, green ≥ 70 / amber ≥ 40 / red) — a column
on the Page Priority work queue (`PagePriorityPanel`) and on the By-Page view
(`ByPagePanel`). → `tests/test_citability_grade.py`,
`tests/test_api.py::TestGetPages::test_pages_includes_citability_grade`,
`frontend/.../PagePriorityPanel.test.jsx`, `frontend/.../ByPagePanel.test.jsx`

---

### 4.13 Analytics & Measurement category (2026-08-06)

A crawl-time category answering *"is your measurement working, and is your traffic
attributable?"* — decided entirely from page HTML, with **no GSC/GA4/GTM API,
OAuth, or per-site credentials** (distinct from §4.8, which consumes the GSC API).
Tag signatures/vocabulary live in `api/crawler/analytics_patterns.py` (config, not
code); per-page checks in `api/crawler/checkers/analytics.py`, the site-level check
in `checkers/cross_page.py`. Surfaced via a dedicated "Analytics & Measurement"
analysis toggle (default on). Detection is **markup-only** — a pass means the tag is
present on the page, not that it fires.

| Code | Scope | Sev | Fires when |
|---|---|---|---|
| `ANALYTICS_TAG_MISSING` | per page | warning | No current measurement tag on the page — GA4 (`G-…`), the unified **Google tag** (`GT-…`, 2026-08-08), or GTM (`GTM-…`). A Google Ads-only (`AW-…`/`DC-…`) page still counts as untagged (`require_id` gate). |
| `ANALYTICS_TAG_DUPLICATE` | per page | warning | GA4 configured in two+ separate `<script>` blocks, or a direct GA4 tag co-existing with a GTM container (double-count risk). Ads/Floodlight gtag calls are excluded (no `G-` id). |
| `ANALYTICS_ID_INCONSISTENT` | site | info | GA4/GTM measurement IDs differ across pages, or the tag is present on some pages and absent on others. Attributed to the first offending page. |
| `CONSENT_MODE_MISSING` | per page | info | A tag is present but no Google Consent Mode v2 signal (`gtag('consent',…)`) is detected. Suppressed when `ANALYTICS_TAG_MISSING` fires. Advisory (EU/UK). |
| `SELF_REFERENCING_UTM` | per page | info | An internal link carries `utm_*` (blank/upper-case included) or a click-id (`gclid`, `fbclid`, …), restarting the GA4 session source. External links excluded. |
| `OUTBOUND_LINK_UNTRACKABLE` | per page | info | An external image/icon link has no text, `aria-label`, `title`, or image `alt` — GA4's outbound-click event records an empty `link_text`. |
| `CTA_TRACKING_MISSING` | per page | info | The page **uses a click-tracking marker convention** (≥1 CTA carries a `track-`/`track_` (or `data-track*`/inline `gtag(`) marker — detected on the button **or an ancestor wrapper**, since page builders put the class on the widget and listeners use `closest()`), but a **conversion CTA** (button text matching donate/book/contact/register/counselling/intake/consultation/…) is **missing** it. Fires only with a measurement tag present; silent when no convention is detected (GTM-only sites — GTM click triggers aren't visible in HTML) or when every conversion CTA is tracked. Markup-only, advisory. (MI7, 2026-08-09) |

Scoring is derived through the R5/R3 calibration model (`_CALIBRATION` →
`_IMPACT_MATRIX`): tag-missing/duplicate → impact 4 (warning, quick wins), the rest
→ impact 1–2 (info). → `tests/test_analytics_checks.py`, `tests/test_parser_analytics.py`.

**Recognised measurement tags** (`api/crawler/analytics_patterns.py`, editorial
config): GA4 `G-…`, the unified Google tag `GT-…` (`google_tag` — Google's newer
default; added 2026-08-08 after a false `ANALYTICS_TAG_MISSING` on a `GT-`-tagged
site), GTM `GTM-…`, and legacy UA `UA-…` (recorded but never satisfies MI1). GA4
and the Google tag are the *direct* measurement tags for the MI2 duplicate check;
Google Ads `AW-…`/Floodlight `DC-…` gtag calls are excluded via the `require_id`
gate. Detection is markup-only — a JS-injected tag absent from the raw HTML is not
seen (by design).

Micro-spec: `docs/pending/2026-08-06_measurement-integrity-checks.md` (folded in on
completion, 2026-08-06).

### 4.14 Technical-debt cleanup batch (2026-08-08, CLN0–CLN8)

A batch of correctness/robustness cleanups (micro-spec
`docs/pending/2026-08-08_debt-cleanup-batch.md`, folded in on completion). The
user-facing behaviour change is CLN0 (scope-discovery retryable outcome, §4.9).
The rest are internal but affect documented invariants:

- **CLN2 — single source of truth for the category list.** The category set +
  labels + order live once in `registry.CATEGORY_DISPLAY`, projected to
  `frontend/src/data/categories.generated.json` (imported by Results.jsx /
  SummaryPanel.jsx via `scripts/generate_categories_json.py`) and read directly by
  the PDF report. A parity test requires `CATEGORY_DISPLAY`'s key set to equal the
  `_CATALOGUE` category set (no missing, no dead) — replacing the former
  hand-mirrored lists that had silently dropped categories from surfaces.
- **CLN3 — analysis-toggle completeness.** Every issue category is reachable via
  some `_ANALYSIS_CATEGORY_MAP` group or the always-emitted `security`; a partial
  `enabled_analyses` can no longer silently exclude `image`/`rendering`/
  `semantic_html` (enforced by `tests/test_engine_analysis_map.py`).
- **CLN4 — one performance-ledger join key.** `api/services/perf_join.py:match_key`
  (www/scheme/trailing-slash tolerant) is used by BOTH `/api/gsc/ingest` and the
  Performance Bundle ingest, and GSC rows are stored under the crawled-page key
  (what the page-priority consumer reads) with `source_generated_at` stamped —
  fixing GSC rows that previously landed under an orphan key.
- Also: CLN1 (dropped the dead `duplicate` category tile), CLN5 (per-page
  citability/health honour user-suppressed codes), CLN6 (`TITLE_H1_MISMATCH` is
  genuinely WP-fixable), CLN7 (`/pages` scopes its citability issue-load to the
  shown URLs), CLN8 (internal broken-page `occurrence_urls` populated).

### 4.15 Crawl-fidelity fixes and new checks (E1–E2, E5–E6, 2026-08-29)

Folded from the E-series micro-specs, written after comparing a TalkingToad
report for livingsystems.ca against an independent Semrush + GSC + GA4 +
WordPress audit of the same site. Both agreed on the nine internal 4xx targets,
the multiple-H1 count and the duplicate-description count; the items below are
where TalkingToad was wrong or silent.

**E1 — lazy-loaded image extraction.** `_extract_image_data`,
`_extract_image_urls` and `_find_img_missing_alt_srcs` required a literal `src`
and skipped `data:` placeholders, so on any lazy-loading site (Smush, Elementor,
WP Rocket) the parser saw **no images at all**: 9 of 9 on one live page, 11 of 11
on the homepage, 13 images stored across a 272-page crawl behind a "97% Image
Health" score. All three now resolve through `_resolve_img_src`
(`src` → `data-src` / `data-lazy-src` / `data-original` / `data-lazy` /
`data-echo` → `srcset` / `data-srcset`). The empty URL list no longer silences a
non-zero `img_missing_alt_count` (P2/P13) — the homepage has 10 of 11 images
without alt text and TalkingToad reported `IMG_ALT_MISSING` on 1 page of 272.
The per-job image cap is `TT_IMAGE_URL_CAP_PER_JOB` and its effect is disclosed
via `images_seen_total` / `images_collected` on the job.
→ `tests/test_parser_lazy_images.py`, `tests/test_image_cap_disclosure.py`,
real fixtures in `tests/fixtures/lazy_images/`.

**IM1 — pixel dimensions are measured, not inferred.** The scan was HEAD-only,
so no image had a width, a height or a content hash, and four checks —
`IMG_OVERSCALED`, `IMG_NO_SRCSET`, `IMG_DUPLICATE_CONTENT`, `IMG_SLOW_LOAD` —
had no data and did not fire in 156 jobs, while every image stored a technical
score of 0. A dimension pass now downloads images after the HEAD pass and reads
width/height/format with Pillow plus an MD5 content hash. Any failure measures
**nothing** rather than guessing: an unmeasured image is *not checked*, never
*clean* (P31), and `images_measured` / `images_measurable` carry the shortfall
the way `images_collected` / `images_seen_total` carry the image cap.

The pass is bounded by a **total byte budget** (`TT_IMAGE_DIMENSION_TOTAL_BYTES`,
48 MB) with a per-image skip (`TT_IMAGE_DIMENSION_MAX_BYTES`, 12 MB), a count
cap (250) and time budgets (45 s overall, 8 s per image) — **not** by a minimum
image size. A 100 KB floor was the first design and was wrong: the only two
overscaled images on the reference site are 30 KB and 9 KB, so the floor skipped
both and left `IMG_OVERSCALED` dead on exactly the cases it exists to catch
(P9). Overscaling is a ratio of intrinsic to display width and has no lower
bound in bytes. On the reference site the pass measures 32 of 34 images for
1.7 MB and `IMG_OVERSCALED` and `IMG_NO_SRCSET` now fire on the two images an
independent probe identified.
→ `tests/test_image_dimensions.py`, § IM1 above.

**V1 — every scored code declares what it rests on.** TalkingToad scores 174
codes and stated all of them in one voice, so a user could not tell a finding
backed by a W3C success criterion from one resting on a number we chose. Worse,
several checks cite a real source for the *subject* while firing on a
*threshold* that source does not publish: Google documents the title link and
publishes no length limit, so our 60 characters read as Google's rule.

`api/crawler/checkers/data/authority.yaml` now records, for each of the 174
codes, one of three bases:

| Basis | Meaning | Required fields | Count |
|---|---|---|---|
| `citation` | a published source states the claim | source, source_type, url, claim | 107 |
| `heuristic` | no source states it; this is our judgement | rationale saying what we believe and what it is not | 57 |
| `observation` | a fact measured during this crawl, not a claim about the world | method, saying what was measured and what it does not establish | 6 |

`threshold_note` is required on any citation whose check fires on a number the
cited source does not publish, and `docs/issue-codes.md` renders it under
**What the source does not say**. `source_type` is vendor / standard /
research / industry, which keeps a research finding from being read as vendor
confirmation — the one published GEO study backs several signals no engine
operator has confirmed, and those stay `Heuristic`.

Every cited URL was fetched, not asserted: `scripts/verify_authority_urls.py`
records the status of all 56 in `data/url_verification.yaml`, and a test fails
on any citation not recorded as 200. Three URLs in the first draft were
plausible and did not exist.

The record reconciles with the AI-readiness confidence label in both
directions: a code labelled `Established` must carry a vendor or standards
citation, and one labelled `Heuristic` may not cite a vendor without a
threshold_note. That check found `ENTITY_HOURS_DEFAULT` labelled `Established`
for an inference nobody has confirmed; relabelling it `Heuristic` dropped its
impact 6 → 2 and its severity warning → info, because `derive_impact` reads the
confidence tier. A finding we cannot support now costs a site less.
→ `tests/test_authority.py`, `api/crawler/checkers/authority.py`.

**V1.1 — the confidence label is derived, not duplicated.** The label existed in
three places: an `_IssueSpec.confidence_label` override field, the
`_AI_READINESS_CONFIDENCE` dict, and `_CALIBRATION[code][0]`, which is what
`derive_impact` actually scores from. `make_issue` read `spec.confidence_label
or dict`, so the override won silently and had drifted on two codes — the API
and `docs/issue-codes.md` published different labels for the same finding. The
override field and all seven of its uses are gone, and
`_AI_READINESS_CONFIDENCE` is now derived from `_CALIBRATION` rather than
maintained beside it, so the two cannot disagree.
→ `tests/test_confidence_single_source.py`.

**E1 — an error page is not content, on every path that can reach it.** A scoped
scan reported an unpublished post's URL as a regular page carrying
`NOINDEX_META`, `UNSAFE_CROSS_ORIGIN_LINK` and `CONSENT_MODE_MISSING`. The URL
returns 404, and every finding described WordPress's **404 template** — the
"unsafe cross-origin links" were the site footer's social icons, and the
`noindex` was the 404 template's own, which is correct for a 404. All of them
charged the health score for a page that does not exist.

`run_crawl` had always guarded this. `_fetch_and_check_page` — the rescan and
single-page path behind `scan_single_page` and the per-page rescan button —
guarded only `status_code == 0` (a network failure) and then ran `check_page`
unconditionally, so the same URL was audited or not depending on which button
reached it. It now returns the `BROKEN_LINK_*` finding alone for any response
`>= 400`, matching the crawl. The repo already pinned the two paths to agree on
*broken links*; nothing had pinned them to agree on *the page itself*.
→ `tests/test_error_pages_not_audited.py`.

**D1 — scanning a draft on purpose.** An unpublished page returns 404 to anyone
not signed in, so auditing one before publication needs an authenticated fetch:
`POST /api/crawl/scan-page?url=…&authenticated=true`. It reuses the existing
`WPClient` cookie login and copies the session cookies onto an SSRF-guarded
client, so the fetch keeps start-and-every-hop protection.
`_validate_wp_domain_for_url` is mandatory — the credentials belong to one site
and must never be sent to another.

Single page only, and deliberately not available for a whole-site crawl: the
architecture test forbids WP API calls during a scan, and a site-wide
authenticated crawl would audit content no search engine can see, silently
changing what the health score means.

The response says what the scan was — `authenticated_scan: true`,
`visibility: "not-public"`, and a caveat that the findings are pre-publication
advice rather than a measurement of live SEO. `ORPHAN_PAGE`, `NOT_IN_SITEMAP`
and `NOINDEX_META` are suppressed and listed as suppressed: a draft has no
inbound links, is not in the sitemap, and WordPress marks preview output
noindex, so reporting them would be noise the owner must learn to ignore.
→ `tests/test_draft_scanning.py`.

**D2 — a single-page scan declares the checks it could not run.**
`_fetch_and_check_page`, behind `POST /api/crawl/scan-page` and the per-page
rescan, never calls `check_cross_page` and passes `sitemap_urls=None` to
`check_page`. **Fourteen codes are therefore unreachable on that path**, and a
scan returning few or no findings was indistinguishable from a page that had
passed them. Only one of the fourteen — `ORPHAN_PAGE` — was disclosed, by the
2026-08-29 `orphan_detection: skipped_single_page` record; the other thirteen
sat behind the same uncalled function and said nothing.

`/scan-page` and the rescan response now carry `checks_not_run` (sorted) and
`checks_not_run_reason`. The list is **derived** from the registry's
`needs_full_crawl` flag on `_IssueSpec` — never mirrored in the router, which
would recreate the hand-mirrored enumeration the disclosure exists to prevent.

`needs_full_crawl` means *this code can only be produced by a full crawl*, which
is deliberately not the same claim as "the check needs several pages": some
entity checks read a single page and are listed only because of where they are
wired. It is also distinct from `scope`, which governs how a finding is charged
once found rather than whether it can be found.

Membership is computed as cross-page emitters **minus any code another checker
on the single-page path can also raise**, plus `NOT_IN_SITEMAP`. That subtraction
is load-bearing: `CANONICAL_MISSING` is emitted by both `cross_page.py` and
`metadata.py`, and `metadata.py` does run on this path, so declaring it un-run
would send the operator to run a full crawl for a check already performed. A
false disclosure is worse than a missing one.

`checks_not_run` and the draft scan's `suppressed_codes` stay separate: *not run
because of the code path* and *suppressed because pre-publication* are different
claims, and merging them would let one justify the other.

**Rendered as of D5 (2026-09-01).** The Page Audit panel names carried-over
codes under `checks_not_run_reason` after a re-check. The paragraph this
replaces recorded the field as un-rendered, which was the correct thing to
record at the time and the reason D5 exists.
→ `tests/test_single_page_scan_discloses_inert_checks.py`.

**D3 — the app must import on the Python and dependency set it ships on.** The
suite passed on the dev interpreter (3.14) while `api.main` could not import at
all on the pinned one (`Dockerfile`: `python:3.11-slim`), for two independent
reasons.

`api/routers/advisor.py` annotated `store: SQLiteJobStore` without importing the
name. Annotations evaluate at def-time before Python 3.14; PEP 649 made them
lazy in 3.14, so the dev box sees nothing and 3.11 raises `NameError` at import.
Same class as the 2026-08-13 production bug, whose fix added
`test_checker_modules_import_before_any_def` — scoped to *checker* modules, so
routers were never covered.

`api/services/gsc_client.py` imported `google-*` at module level while those
packages are in neither `requirements.txt` nor the `Dockerfile`, so an optional
feature's missing library stopped the whole application from starting. **GSC is
opt-in and local-only** (owner's decision, 2026-08-31): the libraries are
deliberately not shipped. `gsc_client` now imports them lazily and
`_require_gsc_configured()` returns the same 503 for an absent library as for an
absent setting, making the module's stated promise — *"TalkingToad behaves
exactly as before"* — true for both. `pydantic` is now declared explicitly
rather than relied on transitively through FastAPI.

Guarded by `tests/test_shipping_runtime_imports.py`, which is **static AST, not
an import sweep**: a sweep passes on 3.14 and is blind to the entire annotation
class, so it would have certified this app healthy on the morning it could not
boot. All 124 modules now import under 3.11 with pinned requirements.

**Closed by D4.** The 28 remaining failures were one class: `requirements.txt`
pinned `fastapi~=0.115.0` while development ran 0.136, and under 0.115
`from __future__ import annotations` left `background_tasks: BackgroundTasks`
an unresolvable string, so FastAPI treated it as a required query parameter and
`POST /api/crawl/start` returned 422.
→ `tests/test_shipping_runtime_imports.py`.

**D4 — the declared environment is the tested environment, and CI runs both.**
`requirements.txt` and the working venv were two descriptions of one contract
with nothing comparing them: **14 of 18 pins were violated**. The 14 are
realigned to the versions the code is developed against (notably fastapi
0.115→0.136, Pillow 10→12, pypdf 4→6, pytest 8→9, pytest-asyncio 0.23→1.3); the
five that already passed are untouched, since a bulk regenerate would have
loosened `python-multipart~=0.0.9` to `~=0.0.0`.

`tests/test_declared_environment.py` fails when the installed set stops
satisfying the file, so upgrading a package without updating its pin is red on
the developer's own machine rather than in production.

`.github/workflows/tests.yml` runs the suite on a matrix of **3.11** (the
Dockerfile pin — what ships) and **3.14** (development), installing
`requirements.txt` and nothing else, which is the resolution the Docker build
performs. A separate step asserts `import api.main`, and a final step fails the
run if fewer than 3,000 tests are collected — a collection failure exits 0 and
is otherwise indistinguishable from a pass.

Verified: exit 0 on both interpreters (3,442 collected on 3.14; 3,422 on 3.11,
the difference being the GSC tests, which skip without the optional google-*
packages). The workflow's execution on GitHub Actions is unverified until the
first push — every command it runs was verified locally on both interpreters,
but no runner was available here.
→ `tests/test_declared_environment.py`, `.github/workflows/tests.yml`.

**D5 — a re-check reports what it checked, and cannot clear what it did not.**
The ↻ control on the Page Audit panel re-fetches the live page with cache
bypass and re-runs the checkers. It had two defects, one silent and one wrong.

*Silent:* `handleRefresh` discarded the entire response — counts, resolved
codes, `checks_not_run`, and the E1.2 `caveat` explaining that a blocked page
had not been checked at all. Failures reached `console.error` only. A re-check
that cleared a finding, one that changed nothing, and one that failed outright
all rendered identically, which is exactly how the control was reported: *"it
just reloads."* The button's own label said **"Refresh page data"**.

*Wrong:* `resolved_codes` was `old_codes - new_codes` with no gate, and
`delete_issues_for_url` deletes every row for the URL. The codes flagged
`needs_full_crawl` cannot be produced on this path — so each was deleted,
dropped from the results list and the health score, and written to the
fixed-issues ledger as resolved, **on the strength of a check that never ran**.
Measured against the endpoint: a page carrying `TITLE_DUPLICATE` and
`ORPHAN_PAGE` returned both in `resolved_codes` *and* both in `checks_not_run`
— one payload making two incompatible claims, three lines apart.

This is E1.2's reasoning applied to a second case. E1.2 gated on the **fetch**
telling us nothing; nothing gated on the **check** not running, which fails on
a perfectly successful 200. The registry knew, computed the answer, and
serialised it, and the function ignored it: **a disclosure is not a control.**

The gate reads `needs_full_crawl` off the registry — never a list in the router
(P19). Such findings are now *carried over*: re-saved after the delete, so they
stay in the store, the results list and the score; returned in `by_category`;
named in `carried_over_codes`; and never resolved or ledgered. (Until 2026-09-04
each row also carried a per-row `rechecked` boolean. No consumer read it — the
banner distinguishes the two from `carried_over_codes`, and this response's
per-issue rows are never rendered — and it was derivable regardless, carry-over
being defined as "code in `needs_full_crawl`". Removed in P6.2; a test fails if
a doc states it as contract again while the API does not send it.) The response also gains `still_present_codes` and `newly_found_codes`,
sharing vocabulary with `/fix-focus/verify-page` so two surfaces do not describe
one event in two dialects. `resolved`/`added` remain row-count deltas and are a
different claim from the code sets — three `IMG_ALT_MISSING` rows reduced to one
is `resolved: 2` with `resolved_codes: []`.

**A page that is GONE is not a page that was repaired — and not a page that was
carried over either.** `_rescan_is_conclusive` treats 404/410 as conclusive
precisely because the page's old findings no longer apply, so the carry-over is
skipped there and those codes resolve normally. Without that exception an
unpublished page kept `ORPHAN_PAGE` and `TITLE_DUPLICATE` charging its health
score indefinitely, clearable only by a full crawl, and the panel printed "Not
re-checked: Orphan page" beside a 404 — which also partly undid E1, whose rule
is that an error page is not content. 403/429 still carry over: there the fetch
taught us nothing, which is a different fact from "the page is gone".

**Accepted trade-off, recorded rather than hidden:** carrying a finding over can
leave one standing that a full crawl would now clear. That is the recoverable
error. A silent false clearance is not: it is acted on, and the ledger write
survives re-running. The panel names what it did not check and points to the
full crawl.

The panel now renders the outcome above the page detail — resolved / still
present / newly found, the `caveat` verbatim when the page was unreadable, and a
red banner plus a toast on failure. A re-check that resolved nothing must not
render as success; the post-WP-fix auto-rescan reports through the same banner.
The label is now **"Re-check this page"**.
→ `tests/test_rescan_reports_what_it_checked.py`,
`frontend/src/pages/__tests__/PageAuditRecheck.test.jsx`.

**D6 — the Page Audit names the offending items, and can read the page live.**
A finding that says *"25 external links open in a new tab without
rel=noopener"* names the page and not the links, which leaves the operator to
re-audit the page by hand — most of the work the tool exists to save.

The evidence was never missing. `security.py` records the actual hrefs,
`issue_evidence.py` renders them, and `_issue_dict` attaches `evidence` /
`evidence_total` to **every** issue including on `/page-issues`. `CategoryPanel`
has rendered it since 2026-08-29 through an `IssueEvidence` component.
**`IssueCard` — the Page Audit panel — rendered none of it**, hand-rolling ~14
per-code `extra` lookups instead; `unsafe_links`, `mixed_content_items` and
`internal_nofollow_links` were never among them. The renderer existed, was
correct, was used elsewhere in the same app, and the second screen was never
connected to it.

Third instance of one class — `images_measured` (2026-08-30), `checks_not_run`
(D5), `evidence` (here): the backend computes the honest answer and a surface
renders none of it. No backend test could see this one, because every EV test
asserts the payload and the payload was right the whole time.

`IssueEvidence` now lives in a shared module and the Page Audit renders it under
a per-issue **Details** disclosure. Where a hand-rolled block already lists the
same `extra` keys in richer form, it wins and the generic block is suppressed —
keyed on the render conditions, not on a list of codes.

**Two bounds, measured.** A page with 25 unsafe links: 25 parsed, **20** kept in
`extra` (scattered literal slices across the checkers), **10** rendered
(`EVIDENCE_ROW_CAP`). `evidence_total` correctly reported 25 throughout, so the
disclosure was honest — it simply reached no screen.

`GET /{job_id}/page-details?url=…[&code=…]` answers *"which ones, right now"*.
It reuses `_fetch_and_check_page` — one hardened SSRF-guarded fetch path, no
second crawler — lifts the **render** cap so every captured row is returned, and
**writes nothing**. It is the only read-only path through that function, and a
test snapshots the store either side to keep it so.

It does **not** lift the capture cap. That is not achievable generically: capture
truncation is scattered `[:3]`/`[:5]`/`[:10]`/`[:20]` slices, and `extra` keys do
not match `ParsedPage` field names (`unsafe_links` vs
`unsafe_cross_origin_links`), so reaching the full list needs the per-code table
`issue_evidence.py` exists to avoid (P19). Uncapping one code while its siblings
silently stop at 10 under the same heading would be worse than a stated bound, so
the bound is uniform and `truncated_at_capture` declares it.

`evidence_basis` (`"page"` | `"items"`) separates the two ways an evidence list
can be empty, which look identical on the wire and mean opposite things: the 30
`PAGE_IS_THE_EVIDENCE` codes have nothing to name, and everything else has
nothing *recorded*. An empty box would read as *nothing wrong here* for both.
Derived server-side; a 30-code copy in JS would go stale on the next addition.

**A blocked page returns stored items, labelled `source: "stored"` with a
caveat** — never blended with live. Third application of the E1.2/D5 rule:
answering *"what is on my page now"* with crawl-time data because the fetch
failed is the same false positive in a fresh coat.

`evidence_lines()` now takes `row_cap` as a parameter. `evidence_for_excel` had
been swapping a module global; under an async endpoint that global is shared by
concurrent requests, so one caller lifting it could uncap another's render or
truncate one mid-flight. A parameter cannot race.

Rate limited at `DETAILS_LIMIT` (60/hour) — it fetches the live page per click.
(Until 2026-09-02 that limit was not a bound, because the limiter keyed on the
client-supplied `X-Forwarded-For`; it now keys on the bearer token — §8.1.)

**External links are not re-checked here.** `_fetch_and_check_page` takes
`check_external_links`, and this endpoint passes `False`. Left on, one click
cost up to `_EXTERNAL_LINK_CAP_PER_PAGE` (50) outbound requests to third-party
hosts, and the panel calls the endpoint once per issue code — eight open
findings meant eight page fetches and up to 400 external requests, to answer a
question the parse already holds.

**"Not evaluated" is a first-class answer.** A code that was *not checked* must
never be reported by omission, because the panel renders an absent code as
"this finding is no longer on the page" — a green all-clear. Three cases produce
it: the page is gone (404/410), the code needs a full crawl, or it is a link
code this endpoint deliberately skips. Each travels as an entry with
`evaluated: false` and a reason. This is the E1.2/D5 rule reaching its third
door, and the reason the rule is now stated as *absence is never a pass* rather
than as a per-branch fix.

**Row counts are rows.** `evidence_summary()` returns `(lines, total, rendered)`
because `lines` also holds one heading per key and an "… and N more" line, so
`total > len(lines)` under-reports truncation by exactly that overhead — at the
default cap of 10 an issue with 11 or 12 captured rows compared equal to its own
total and looked complete, and the button offering the rest never appeared.
`items_shown` / `evidence_rows` carry the true rendered-row count to every
consumer.

**The suppression rule tests content, not presence.** A hand-rolled block in
`IssueCard` suppresses the generic one only when its `extra` key has rows: `[]`
is truthy in JavaScript, so a presence test hid the details for
`IMG_ALT_MISSING` when the crawler emitted `img_missing_alt_srcs: []` — exactly
the case where reading the page live is the answer — and for a sitemap-only
broken link. `img_missing_alt_srcs` was also removed from the list entirely: it
has no in-card block, only a panel that renders after the operator clicks Fix.

**The shared fetch path now refuses redirects before following them.**
`_fetch_and_check_page` used `make_client()`, which follows a hop and lets
`fetch_page` reject it afterwards — so a public host 302-ing to
`169.254.169.254` had that request issued. It now uses
`make_ssrf_guarded_client()`, which validates the `Location` header first, as
CLAUDE.md's "blocked at start *and* on every redirect hop" requires. This fixes
`/rescan-url` and `/scan-page` as well; the defect was inherited, not introduced.
→ `tests/test_page_details_endpoint.py`,
`frontend/src/pages/__tests__/PageAuditEvidence.test.jsx`.

**F1 — per-domain issue filter.** For one site, hide selected issue codes and/or
every finding of a given severity, so the results list shows what that site's
operator cares about. Three properties define it:

1. **It hides, it does not delete.** Checks still run and every finding is still
   stored; the filter applies at read time in `/results` and
   `/results/{category}`. Toggling a code back on needs no re-crawl.
2. **It never changes the health score.** The score is computed by the store
   from the unfiltered set. This is the whole reason the rules live in
   `domain_issue_filters` and not in `suppressed_issue_codes`, which feeds
   `compute_impact_health()` and changes scoring *by design*. (Contrast the
   `info_detail` scan setting, §4.0.2, which **does** move the score — chosen
   once at scan time, stamped on the job, and named beside every number it changes.) One table meaning
   two things depending on whether a column is NULL is how the two get confused
   and a presentational filter starts moving someone's grade.
3. **It always declares what it removed.** Every filtered response carries
   `filtered: {domain, hidden, by_rule}`. **127 of the 174 catalogue codes are
   `info`**, so the severity rule hides roughly 72% of findings — a list that
   simply came back shorter would read as a cleaner site (P31/P24).

Rules are `{domain, issue_code}` or `{domain, severity}`, exactly one of the
two. Domains are normalised (`normalise_filter_domain`: lowercase, strip scheme,
port, credentials and a leading `www.`) so `https://WWW.Example.COM:443/` and
`example.com` cannot address two rule sets that each look empty. Unknown codes
are rejected with 404 and unknown severities with 422 — a rule that can never
fire is indistinguishable, to the operator, from one that fires and finds
nothing. A stale rule naming a since-deleted code is **inert**, never a
wildcard.

`GET|POST|DELETE /api/domain-filters`, behind `require_auth` like every other
utility route.

**UI:** `CategoryPanel.jsx` — a **Filter out** control on each code group, and
an amber disclosure above the list naming every active rule with its count and
a one-click *show again*. The disclosure renders **above** the empty/non-empty
branch, so a filter that hides everything still explains itself rather than
producing a bare "No issues found in this category."

**The exports match the screen.** The owner's decision: *"I want the ability to
send a report of what shows on the screen — not something different."* All four
export paths (`/export/csv`, `/export/csv/{category}`, `/export/pdf`,
`/export/excel`) apply the same rules through the same engine —
`filter_issue_models()` and `apply_domain_filter()` share `_partition()`, so the
list and the report cannot come to describe different sites.

A filtered report **says so**. `filter_caveat_note()` renders one sentence into
the PDF's *Limits reached during this crawl* section and cell `D6` of the Excel
Summary sheet, naming each rule and its count. That is provenance, not different
content: the person who opens a forwarded report is usually not the operator who
set the filter, and with 127 of 174 codes at `info` a filtered report can omit
most findings while looking complete. The note is absent when nothing was
hidden, so it stays a signal.

**Still not applied to** the health score or the summary counts.
→ `tests/test_domain_issue_filter.py`,
  `frontend/src/components/__tests__/CategoryPanelFilter.test.jsx`.

**E2 — broken-link source attribution.** `external_targets_seen` and
`discovered_from.setdefault` retained only the first page linking to each broken
target, so 120 broken internal links reported as 10. `external_target_sources`
and `discovered_from_all` now retain every source while the target is still
fetched once; `discovered_from` keeps its depth/parent semantics untouched (P12).
Issues carry `occurrences`, `occurrence_urls` and the uncapped
`occurrence_urls_total`, capped by `TT_BROKEN_LINK_SOURCE_CAP` and disclosed on
every surface. `collapse_per_target_occurrences` sums members' own occurrence
counts rather than resetting to `len(group)`. `CrawlResult.broken_link_sources`
is now `list[BrokenLinkRef]`: `link_type` is derived (a same-host 404 was always
stored "external") and `status_code` is persisted, so a transient 503 stays
distinguishable from a permanent 404 (P1). A P22 guard test forbids the legacy
3-tuple unpack. → `tests/test_broken_link_attribution.py`.

**E5 — entity value checks.** `SCHEMA_ORG_MISSING` only asked whether the node
exists. Four site-scoped codes now ask whether what it says is true:
`ENTITY_HOURS_DEFAULT`, `ENTITY_NAP_INCOMPLETE`, `ENTITY_FIELD_EMPTY`,
`ENTITY_VALUE_PLACEHOLDER`. Verified against the live homepage, which a
third-party tool rated "100% markup health": `description: "site logo"`,
`telephone: []`, seven-day 09:00–17:00 default hours, and a node typed `Place`
with no address. Placeholder vocabularies and default-value patterns live in
`api/config/entity_values.json`. `_self_entity_nodes` restricts NAP checking to
nodes whose `url` shares the page host, so a partners or funders page is not
flagged for third-party gaps (P7). All four are `developer_needed` — they are
SEO-plugin settings, and the WordPress-safety constraint forbids writing them.
→ `tests/test_entity_values.py`.

**E6 — stacked overlay links.** `LINK_EMPTY_ANCHOR` correctly excludes any anchor
with an accessible name from any source, so it cannot see a card emitting an
overlay link, a title link and an image link to one destination. The new
`LINK_STACKED_DUPLICATE` (category `metadata`) groups 2+ anchors resolving to the
same href inside one card container; card-class patterns live in
`api/config/link_patterns.json`. The container requirement is load-bearing: a
header logo link plus a "Home" link point at `/` on nearly every site.
`LINK_STACKED_DUPLICATE` cluster-suppresses `LINK_EMPTY_ANCHOR` so one template
defect is charged once. `docs/issue-codes.md` records that TalkingToad measures
accessible **name**, not visible text — a third-party tool reporting a much
higher "links without anchor text" count is measuring something else.
→ `tests/test_stacked_links.py`.

**E6.1 — what counts as a card (2026-09-01).** Owner-reported: *"this link is
duplicated, supposedly, but I can't find it."* They were right. `_is_card_container`
matched card-class patterns as **substrings**, and `"entry"` matched WordPress's
`hentry` — which `post_class()` puts on the wrapper of essentially every
WordPress page. `<main>` therefore qualified as a card, every anchor on the page
landed in one bucket, and E6 degenerated into *"any URL linked twice anywhere on
the page"*: the precise failure the container requirement exists to prevent.
**28 of 31 findings (90%) on livingsystems.ca were false**, and because
containers are de-duplicated, a page-level match also **suppressed** the genuine
card-level groups inside it.

Three guards now decide what a card is, structural ones first because class
patterns are editorial strings the next theme will always defeat:

1. **Never the page's main content region** — `<main>`, `<body>`, `<html>`, or
   `role="main"`, whatever classes they carry.
2. **Bounded** — at most `max_card_links` navigational links, and less than
   `max_card_text_fraction` of the page's body text. The text-share guard applies
   only above `min_page_text_for_fraction`: below that there is no surrounding
   page for a card to be half of, and a one-card stub is legitimately most of its
   own text.
3. **Token-boundary class matching** — a pattern matches a class that equals it,
   or starts with it followed by `-` or `_`. `entry` matches `entry-card`, never
   `hentry`; `elementor-post` matches `elementor-post__card`, never the
   `elementor-posts` grid. Page-level classes that legitimately survive this
   (`entry-content`, `entry-title`, `site-main`, …) are listed in
   `non_card_classes`.

`<article>` counts as a card only when the page holds **2 or more** of them: on a
listing it is a card, on a single-post template it wraps the whole post. The
text-share guard likewise stands down when the page holds several card
candidates — that is a listing, and no one of them is the page.

`non_card_classes` carries card **inner elements** as well as page wrappers. A
cold review found that `wp-block-post` matches `wp-block-post-title`
token-bounded, so the upward walk halted at a card's own title block: the
default WordPress block theme — the most common card grid on the web — reported
**zero** stacked links, and the Elementor Posts widget reported each defect
twice with two different counts. The same review found the bare `entry` pattern
was never safe: every WordPress `entry-*` wrapper class is page-level, so it is
replaced by the specific `entry-card` / `entry-item`. `hentry` is deliberately
**not** denied — it sits on the query-loop item as well as the single-post
wrapper, and denying it would trade the original false positives for false
negatives on the check's most common shape.

Evidence now names the container each group was grouped by (`container_tag` /
`container_class`). Both fields were stored from the day E6 shipped and rendered
nowhere, so the only way to see that `<main>` was being called a card was to open
the SQLite database by hand — which is how the defect survived a user report.
→ `tests/test_stacked_links.py`, `tests/test_stacked_links_config.py`,
`tests/test_issue_evidence.py::TestStackedLinkContainerIsNamed`.

### 4.16 Issue evidence — WHICH element is wrong (EV, 2026-08-29)

Owner-reported: *"you report issues like 'Unsafe External Link' but you don't
provide the link, so it's not easy to find and fix."* Two independent faults.

**Three checks counted without capturing.** `UNSAFE_CROSS_ORIGIN_LINK`,
`MIXED_CONTENT` and `INTERNAL_NOFOLLOW` stored only a count, while their siblings
`IMG_ALT_MISSING` and `LINK_EMPTY_ANCHOR` had always returned an evidence list
(P5). `_find_unsafe_cross_origin`, `_find_mixed_content` and
`_find_internal_nofollow` now return the offending elements and the `_count_*`
helpers are `len()` of those, so a count cannot drift from its evidence.
Mixed-content rows carry `severity: active|passive` — a blocked `<script>` and an
auto-upgraded `<img>` are different problems.

**The report rendered no evidence at all.** Most codes already carried it —
`ANCHOR_TEXT_GENERIC` the anchor text and href, `SEMANTIC_DENSITY_LOW` a written
diagnosis, `SCHEMA_VISIBLE_MISMATCH` the exact off-page value — and the PDF showed
only affected page URLs. On the real 2,137-issue job, **34 codes** were carrying
usable evidence the report discarded (P25).

`api/services/issue_evidence.py` renders any code's `extra` from the ~15 recurring
shapes it actually uses, enumerated from a real job. A per-code formatter table was
rejected: 167 entries, and it would silently omit the next code added. Pure
measurements are skipped (the description states them); unknown keys are skipped
rather than dumped, because raw JSON in a client report is worse than nothing.
Surfaced as **"What to look for:"** in the PDF and a matching Excel column that is
genuinely uncapped, since the PDF points the reader there.

`PAGE_IS_THE_EVIDENCE` records the codes whose fix is "edit this page" with no
sub-element to name. A test asserts every entry is a real code and that every
high-volume code renders evidence — so a silent finding is a decision, not an
oversight.

**One implementation, server-side.** `_issue_dict` — the single serialiser all
seven list endpoints use — ships the rendered lines as `evidence` /
`evidence_total`, so the Results category panel, the By-Page view, the PDF and the
Excel export cannot disagree. A JS port of a 15-shape renderer was rejected: a
second implementation in another language is a drift waiting to happen (P19),
and the category panel's `IssueEvidence` component only formats what the server
already rendered. On job 05cd2496 that is 1,212 of 2,137 issues across 34 codes.

**Exempt anchors reach the evidence too.** `_apply_exempt_anchors` previously
rewrote only the description, leaving the raw hrefs in `extra`. Harmless while
nothing rendered them — the moment `evidence` did, the UI would have shown the
very anchors the user exempted. It now filters `extra` and recomputes the
evidence for the issues it modifies.
→ `tests/test_issue_evidence.py` (61 tests), `frontend`:
`CategoryPanelFocus.test.jsx`.

**Existing crawls:** the renderer works on stored data immediately; the three
capture fixes need a re-crawl, because those hrefs were never written.

**Configuration.** E4–E7 introduced `api/config/*.json` with a loader
(`api.config.load_config`) that validates required keys and raises at import on
a malformed file, so editorial content lives outside Python source (rule 9) and a
broken config fails loudly rather than silently defaulting (P2).

---

### 4.17 The education layer — every code teaches (Phase 2, 2026-09-02)

TalkingToad's readers are nonprofit staff. A flagged code with a one-line tooltip teaches
nothing; a code with a short, honest explanation turns the tool into a coach. This is the V4
plan (`PLAN-V4.0.md`) delivered for all 174 codes.

**One authored source.** `frontend/src/data/issueHelp.json` holds every explanation;
`issueHelp.js` is a thin loader with unchanged exports; `api/services/issue_help_data.py` is
GENERATED from the JSON by `scripts/generate_issue_help_py.py` and `tests/test_issue_help_sync.py`
fails when it drifts (the file used to be a hand-copied 90-entry subset that the PDF printed
while the screen showed the full set — P13).

**Seven fields, in reading order** (`docs/explanation-style-guide.md`): `mission_impact` (one
sentence in the nonprofit's own terms) · `definition` · `impact` · `good_vs_bad {good, bad}`
(two concrete examples, never adjectives) · `how_it_can_mislead` (opens "Evidence tier: X." and
names a false positive or negative and a correct-looking-but-wrong result) · `fix` (names the
WordPress control) · `confidence`. The tier vocabulary is fixed: AI-readiness codes carry the
API's label (`_AI_READINESS_CONFIDENCE`); every other code's tier is derived from
`authority.yaml` (citation → Established, observation → Measured, heuristic → Heuristic). The
retired `Mechanistic / Empirical / Conventional` set is gone and `LEGACY_VOCABULARY` is empty.

**Guards** (`tests/test_issue_help_completeness.py`): every catalogue code has an entry and
vice versa; every field non-empty; category and severity match the registry; confidence
equals the derived tier; the caveat opens with the same tier; and a substance predicate rejects
a vacuous caveat ("Results may vary", "It only looks at HTML") — asserted against three
adversarial strings. Every number quoted was checked against `docs/thresholds.md` or the
checker constant by a cold review; seven entries that had invented precision the checker
does not have (a "150-word window" for an LLM judgement, "more than half of sections", a link
rule described as "same organisation" when it is a URL-pattern match) were rewritten to say
what actually runs, and `authority.yaml`'s matching phantom number was corrected with them.

**Surfaces.** `IssueHelpPanel` renders all seven parts with the tier as a badge. The PDF's
help box prints WHY IT MATTERS TO YOU, WHAT IT IS, IMPACT, GOOD vs BAD, HOW THIS CAN MISLEAD,
HOW TO FIX under each issue type, so the client's printed copy teaches the same way the screen
does. `clean_text` now transliterates typography (em dash, ellipsis, arrow, curly quotes)
before the Latin-1 encode — the authored copy carries 500+ em dashes and every one printed as
`?` until the sweep caught it.

### 4.18 Non-HTML responses are audited as assets, on every path (2026-09-08)

Reported by the owner: *"The code reported six pages as blank, but they're PDFs,
and they are not blank at all."* Job `52a5aa00` (livingsystems.ca) carried six
`CONTENT_NOT_EXTRACTABLE_NO_TEXT` findings — "Page has no visible text" — on
four policy PDFs, one URL that 301s to a PDF, and `/locations.kml`. Every one of
those documents is full of text. TalkingToad does not decode a PDF body into
words, so `word_count` is NULL and `assess_extractability()` read that as "no
text content". Alongside them came the rest of the HTML suite —
`TITLE_MISSING`, `H1_MISSING`, `META_DESC_MISSING`, `LANG_MISSING`,
`MISSING_VIEWPORT_META`, `CANONICAL_SELF_MISSING`,
`SOCIAL_PREVIEW_METADATA_MISSING`, `ANALYTICS_TAG_MISSING`, `JSON_LD_MISSING`,
`PAGE_SIZE_LARGE`: **59 false findings of the 63 on those six URLs.**

**The rule.** A response that declares itself as something other than HTML gets
the checks that apply to an asset — file size (`check_asset`: `PDF_TOO_LARGE`,
`IMG_OVERSIZED`, against the job's own `img_size_limit_kb`), URL hygiene
(`check_url_structure`) and, for a PDF, `DOCUMENT_PROPS_MISSING` — and no HTML
check, **whichever path reached it**. The independent gate on the first half of
this change observed that the sentence over-promised: the router path had gained
the URL checks and not the size checks, so a re-check of an oversized PDF still
dropped `PDF_TOO_LARGE` — the same disagreement, one check over. Both now run on
both paths, and `tests/test_non_html_asset_checks.py` asserts the whole finding
set is identical between a crawl and a re-check of the same URL. The predicate is
`issue_checker.is_non_html_response(page)`: true when the Content-Type is not
HTML, or when there was no Content-Type *and* no HTML body was parsed. An HTML
content type keeps the full suite even when the body turns out to be empty, so
a genuinely text-free HTML page still reports
`CONTENT_NOT_EXTRACTABLE_NO_TEXT`; an unset content type on a record that does
carry parsed HTML also keeps it, so the gate can only ever remove checks from a
response that was not HTML.

**Why it took a button press to appear.** `run_crawl` had always branched on the
content type, and a crawl of the same site 30 minutes earlier reported those six
URLs correctly. `_fetch_and_check_page` — the shared path behind Rescan,
**Re-check all pages**, single-page scan and page-details — had no such branch,
so `POST /{job_id}/recheck-all` walked all 150 stored URLs through the HTML
suite and rewrote the six. The gate now lives in `check_page` itself rather than
in one caller's branch, which is the only place that covers surfaces not yet
written (P16).

**Two findings at the same seam, fixed in the same change.**

- The rescan path never ran `check_url_structure`, and `URL_UPPERCASE` is not
  `needs_full_crawl`, so the re-check **deleted four real `URL_UPPERCASE`
  findings and an `INTERNAL_REDIRECT_301` and wrote them to the fixed-issues
  ledger as RESOLVED** at 2026-09-08 03:50 — checks recorded as fixes without
  ever being run (P1/P6). The URLs still carry capitals. Every path that audits
  a URL now runs the URL-structure checks.
- `DOCUMENT_PROPS_MISSING` had **never fired on a real crawl**: it lives inside
  `check_page`, which the engine's asset branch did not call. 0 occurrences on
  crawl-only job `7b28539b`; 4 on `52a5aa00`, and only after the re-check. The
  August AF5 fix made the parser compute `pdf_metadata` before its non-HTML
  early return *so that this code could fire*, and its test asserted it by
  calling `check_page` directly — one layer below the crawl that never called it
  (P16). The engine's asset branch now calls `check_page`, whose gate returns
  only the asset-appropriate findings. The check also keys on the parsed PDF
  metadata rather than on a `.pdf` URL suffix, so the WordPress attachment URL
  that 301s to a PDF without an extension is no longer skipped (4 findings for
  5 PDFs).

**Not changed.** TalkingToad still does not extract PDF body text; a check that
cannot see the text must not report on it. PDF text extraction is recorded in
`TODO.md` as a feature. Affected stored jobs are corrected by re-running the
re-check, not by editing the database.

→ `tests/test_non_html_asset_checks.py` (18 cases: the checker, the router
boundary, and the crawl, plus the dual-path agreement assertion).

### 4.19 Parser fidelity — six silent drops (2026-11-28)

Each of these made a real page look clean, and each was proven by executing
`parse_page` rather than by reading it.

| Input | Was reported as | Now |
|---|---|---|
| `<meta name="robots" content="none">` | indexable | not indexable |
| `X-Robots-Tag: none` | indexable | not indexable |
| `<meta name="Description" content="…">` | missing description | the description |
| `<link rel="Canonical" href="…">` | no canonical | the canonical |
| `<base href="https://example.org/shop/">` + `href="product/1"` | `…/landing/product/1` | `…/shop/product/1` |
| Yoast `@graph` with `datePublished` / `dateModified` | no dates | both dates |
| a page with 301+ CTA elements | **dropped from the crawl** | audited, cap announced |

- **Robots directives are a token list, not a substring haystack.** `none` is
  Google's documented equivalent of `noindex, nofollow` and contains no
  "noindex" substring. `is_indexable` gates roughly thirty downstream checks, so
  one missed token silently disabled a third of the catalogue for that page.
  Both the meta tag and the `X-Robots-Tag` header use the one rule.
- **HTML attribute names are case-insensitive.** `<meta name="Description">`
  and `<link rel="Canonical">` are valid and several CMS themes emit them. The
  comparisons fold case but still match whole tokens: `rel="canonicalize"`
  declares no canonical, and `content="indexnone"` forbids nothing.
- **`<base href>` retargets every relative reference on the page.** Resolved
  once per page and threaded to each extractor as `base_href`, kept distinct
  from `page_url`, which continues to decide internal-vs-external and whether
  the page is https — a cross-domain `<base href>` changes resolution and
  neither of those. Only the first `<base>` counts, per the HTML spec, and an
  empty href is ignored.
- **JSON-LD dates see inside `@graph`.** `_extract_schema_blocks` already
  flattened Yoast-style `@graph` arrays; the two date extractors walked the raw
  JSON-LD and saw only top-level dicts. They now share one `_jsonld_field`
  helper, and the `<meta>` fallback still applies when JSON-LD carries no date.
- **The CTA cap no longer crashes.** `_MAX_CTA_ELEMENTS = 300` is deliberate and
  announces what it dropped (P9) — and the announcement named `log` where the
  module binds `logger`. `engine.py` caught the `NameError`, incremented
  `pages_links_unread` and continued, so the page never reached `all_pages`: a
  large page was dropped from the crawl by a typo in a log line, and the owner
  saw a smaller site rather than an error.

**Effect on existing scans.** A page carrying `content="none"`, or a page with a
`<base href>`, will produce different findings from before — fewer in the first
case (the checks the owner's own directive excludes), different URLs in the
second. Re-run the scan; stored findings are not rewritten in place.

→ `tests/test_parser_silent_drops.py` (49 cases, including an over-match guard
per fix and a mutation check per fix).

### 4.20 Scan-status honesty — a scan that learned nothing is not a finished scan (2026-11-28)

Three defects, one subject: the job record, and the dashboard built from it,
stated things the crawl had not established.

**A single-page scan of an unreadable page now fails, with a reason.**
`_fetch_and_check_page` has always computed `page_unreadable` for the 4xx
statuses that carry no finding of their own — 401, 403, 405, 429, 451 — and both
sibling paths gate on `_rescan_is_conclusive`. `_run_single_page_scan` consulted
neither, and set `status="complete", pages_crawled=1` unconditionally. A
Cloudflare block or a rate limit was therefore stored as a successfully scanned
page with zero issues, and zero issues is what a perfect page looks like. 429 is
the worst of them, because it is transient: a temporary block became a permanent
clean result (P1).

Such a scan now records `status="failed"`, `pages_crawled=0`, and an
`error_message` naming the status and whether re-running helps — a 401 needs
credentials, a 403 needs the firewall opened, a 429 needs a wait. 404 and 410
remain **conclusive**: "this page does not exist" is an answer, and a true one,
so those scans still complete and still produce their `BROKEN_LINK_4XX`
finding.

The reason is also no longer discarded on the way to the reader. The
fetch-failure path wrote `error_message="Fetch/parse failed"` over a message
that already said "Page timed out after 30s — the site may be slow", and
`Progress.jsx` printed "The crawl failed. Please try again." over whatever was
stored. Both now carry the specific reason; the generic sentence survives only
as the fallback for a job that failed before any reason was recorded. On the
home page, a failed single-page scan shows its reason in the error slot beside
the URL box instead of opening a Results dashboard that would report zero issues
for a page nobody read.

**The comparison baseline is the previous scan.** `/comparison` asked for the
newest two jobs for the domain and took whichever was not the one being viewed,
with no ordering predicate at all. Open the older of two scans and the *newer*
one became the baseline, which inverts the sign of every delta: a site that got
worse read as improved. `list_jobs_by_domain` now takes an optional `before`,
and the endpoint asks for the newest completed job strictly older than
`job.started_at`. The first scan of a domain correctly has no baseline rather
than being compared against its own future.

**`confidence_label` reaches the reader.** The registry produced it, the router
carried it, and it was written to a column that did not exist — no column, no
write in `_issue_to_row`, no read in `_row_to_issue`. Every consumer therefore
received `None`, so `report_generator.py`'s "Evidence: <tier>" line had never
once been printed and `excel_generator.py`'s Confidence column was always blank
(P25). It is now persisted, nullable with no default: `None` means "no tier was
recorded", which is what every row written before this change honestly is, and a
column default would have made each of them claim a tier nobody measured (P12).

**Effect on existing data.** Jobs already stored as `complete` for an
unreadable page are not rewritten; re-scan to get the honest status. Issues
stored before this change carry `confidence_label = NULL` and print no evidence
line, which is correct — the tier was not recorded for them.

→ `tests/test_scan_status_honesty.py` (33 cases),
`frontend/src/pages/__tests__/ScanFailureIsVisible.test.jsx` (6 cases). Each of
the five fixes was mutation-checked: reverting it turns 2–8 of these red.

### 4.21 AI image analysis — a failure returns no scores (2026-11-28)

`analyze_image_with_ai` had five exits, and four of them returned numbers for
an analysis that had not happened:

| Exit | Returned | Was rendered as |
|---|---|---|
| `SSRF_BLOCKED` | accuracy 0, quality 0, semantic 0 | Accuracy: 0/100 |
| `IMAGE_FETCH_FAILED` | accuracy 0, quality 0, semantic 0 | Accuracy: 0/100 |
| `NO_API_KEY` | accuracy 0, quality 0, semantic 0 | Accuracy: 0/100 |
| `AI_ANALYSIS_ERROR` | accuracy 0, quality 0, semantic 0 | Accuracy: 0/100 |
| `AI_RESPONSE_PARSE_ERROR` | accuracy 50, quality 50, semantic 50 | Accuracy: 50/100 |

None carried a failure flag. `AI_RESPONSE_PARSE_ERROR` appears exactly once in
the repo — at its own creation site — and is not in `_CATALOGUE`, so nothing
ever rendered it as a finding; the three 50s rendered instead. The GEO sibling
in the same module had the contract right from the start (`success: False` plus
a reason), which is the recurring shape: the defect is one branch away from code
that is already correct.

**The contract.** Every failure now returns `{"success": False, "error": <reason
in plain words>, "issues": [<code>]}` and **no score keys at all** — not nulls,
so a caller reading `analysis["accuracy_score"]` fails loudly rather than
quietly filing a finding against a number nobody produced. `suggested_alt` is
absent too: it used to echo the image's existing alt text back, which the panel
printed in a green "Suggested Alt Text" box above an "Apply to WordPress"
button, offering to write the current value back as a model's recommendation.

**What the failure used to write.** `POST /{job_id}/images/analyze-ai` read the
component scores back unconditionally and filed a finding on `score < 70`. Every
one of the five failures therefore wrote `IMG_ALT_INACCURATE` **and**
`IMG_ALT_LOW_QUALITY` onto the stored image and overwrote its
`semantic_score` — so a missing API key produced two accessibility findings
about a photograph nobody had looked at. The endpoint now returns the stated
failure with `updated_scores: null` and leaves the stored image untouched: the
dashboard keeps whatever was last measured, which is the honest answer to "we
could not analyse it this time".

**`semantic_score` is the mean of the components present.** It was
`(data.get("accuracy_score", 0) + data.get("quality_score", 0)) // 2`, so a
well-formed reply omitting both fields scored 0 — a fabricated worst case, as
undisclosed as the fabricated middling one. It is now the mean over the
components the model actually returned, `None` when it returned neither, by the
same rule §4.22 applies to the image score. Booleans and strings are not
counted: `isinstance(True, int)` is true in Python, so `"accuracy_score": true`
would otherwise have averaged to 1/100.

**The surfaces.** Both AI panels read `success`. A failure renders the reason,
says that nothing about the image was changed, offers the raw model reply behind
a disclosure for anyone debugging it, and shows no scores, no suggestion and no
Apply button. A score the model simply omitted renders "not returned" rather
than a bare `/100`, which read as a missing digit instead of missing data.

→ `tests/test_ai_analysis_no_fabrication.py` (23 cases, including a source-level
guard so a sixth failure path that fabricates scores turns red on its own),
`tests/test_not_measured_vs_measured_clean.py`,
`frontend/src/components/__tests__/AiAnalysisFailureIsVisible.test.jsx`.

### 4.22 Image scores — unmeasured is not 100 (2026-11-28)

Out of order in this list because it was the remediation programme's first
phase; §4.19–§4.21 are later phases of the same programme and reference the rule
set here.

An HTML-only scan measures one of the four image axes. The other three were
stored as **100.0**, because the columns were declared
`REAL NOT NULL DEFAULT 100.0` and `_row_to_image` read them with `or 100.0`, so
a site nobody had examined that closely was reported as flawless on performance,
semantics and technical quality. `INSERT OR REPLACE` substitutes a column's
DEFAULT for a bound NULL, which is why the fix had to change the schema and not
only the model.

| | Before | Now |
|---|---|---|
| Column | `REAL NOT NULL DEFAULT 100.0` | nullable `REAL` |
| Read | `row["x"] or 100.0` | `row.get("x")` |
| Model | `float = 100.0` | `float | None = None` |
| Empty `AVG()` | `0` | `None` |
| Overall | mean over four axes, placeholders included | weighted mean over the axes **measured**, renormalised by their weight |
| Bar | `Math.round(null)` → a red 0 | a "not measured" row |

The placeholder was load-bearing in the worst way: `semantic = 100` carried an
unconditional 0.20 weight, so it floored every image's overall score upward. The
worst representable image scored **23.0** before and **3.8** after, and
monotonicity now holds across the range (100 → 94.4 → 63.1 → 3.8): more faults
always produce a lower score, which was not true while a fifth of the weight was
a constant.

`null >= 80` is false and `Math.round(null)` is 0 in JavaScript, so the bar
renders the not-measured state itself rather than letting either coercion decide
what the reader sees.

**Effect on existing data.** Rows written before the migration carried 100.0 in
those three columns and are indistinguishable from a real 100, so the migration
does not try to guess; re-scan to get honest values. New rows store `None` until
something measures them.

→ `tests/test_not_measured_vs_measured_clean.py`, and the monotonicity and
worst-case figures above are asserted, not quoted.

### 4.23 A stored field is a readable field (N1, N2, 2026-11-29)

Ten fields were written correctly to SQLite and thrown away on the way back.
`update_job` allowlists 32 names and writes each one; `_row_to_job` rebuilt the
`CrawlJob` from a hand-written keyword list that named 24 of them. The other
eight fell back to the **model's own default**, so every consumer of `get_job`,
`list_recent_jobs`, `list_jobs_by_domain` and `active_jobs_for_domain` read a
default where a measured value was sitting in the row.

| Field | In the row | What every read returned |
|---|---|---|
| `external_links_total` / `external_links_checked` | the real counts | `0` |
| `phase` | e.g. `crawling_pages` | `queued`, always |
| `robots_txt_found` / `robots_txt_rules` | found, with rules | `None` |
| `sitemap_found` / `sitemap_url_found` / `sitemap_url_count` | discovered | `None` |

The external-link disclosure — reporting how many of a page's outbound links
were actually checked, one of the product's more honest habits — read **0 of 0**
on every job no matter how many were checked.

**The same value was dropped twice, in sequence.** `GET /crawl/{job_id}/status`
did not serialise `phase`, `external_links_checked` or `external_links_total`
either, and `Progress.jsx` gates two live panels on them: the external-link
counter and the image-analysis notice. Neither panel had ever rendered. Fixing
only the store would have left the screen exactly as blank, and a test for
either half alone would have reported a repair the user could not see.

`robots_txt_found` and the sitemap fields reach the dashboard through a separate
direct query inside `get_summary`, which is why robots and sitemap status showed
up there while `job.robots_txt_found` was `None` — a correct contract next door
to a broken one, the pattern this programme keeps finding.

**Nullability is preserved.** `robots_txt_found` is `bool | None` over an
INTEGER column, and `None` means "never looked", which is a different statement
from `False`, "looked, and absent". The read converts 0/1 to a bool and leaves
NULL alone.

**N2 — WordPress caption and description.** The Media Library fetch assigns
`alt`, `title`, `caption` and `description` on four adjacent lines and saves the
image. Two of the four had no column, no placeholder in the INSERT and no read,
so the caption appeared once in the fetch endpoint's own response and was `None`
on every later read. Per the approved decision they are now persisted —
nullable, without a default, because a WP caption the user deliberately left
empty must not read back as never-fetched.

**Fix the class, not the instance.** The eight were siblings of a ninth that had
already been diagnosed and fixed in place: `issue_emission_version` carries a
comment in the same function naming the pattern. So the guard is structural —
every name in `update_job`'s allowlist must appear as a keyword in
`_row_to_job`, with the allowlist read out of the store rather than copied — and
fails the day a 33rd name is added without a read. For the image table, the
named columns, the placeholder count and the width of the tuple `_image_to_row`
returns are asserted to agree, which is the arithmetic that N2 got wrong.

→ `tests/test_read_path_keeps_written_fields.py` (19 cases),
`tests/test_store_roundtrip_contract.py` (the ten red cases that found this),
`frontend/src/pages/__tests__/ProgressPhasePanels.test.jsx`.

### 4.24 The guard at the front door and the fetch round the back (2026-11-29)

Every outbound fetch is required to pass `is_ssrf_safe()` **at the start and on
every redirect hop**. Two modules did neither reliably.

`robots.py` and `sitemap.py` are the only two places in the crawler that issue a
raw `client.get(..., follow_redirects=True)` rather than going through
`fetch_page`, which runs the per-hop check itself. Their safety therefore
depended entirely on which client the caller passed — and four of the callers
passed one with no guard at all: `/robots` and `/sitemap` in `utility.py` built a
bare `httpx.AsyncClient()`, while `engine.py` (**the main crawl path**) and the
single-page scan in `crawl.py` used `make_client()`. `make_ssrf_guarded_client()`
already existed. The URL the user typed was checked; the 302 it answered with
was followed.

**Child sitemap URLs were not checked at all**, which is worse than the redirect
case and was not in the spec. A `<loc>` inside a `<sitemapindex>` is content
chosen by the site being audited, and the resolver recursed straight into it, so
a hostile site needed no redirect trick: it could name an internal address as a
child sitemap and have it fetched.

**The guard now sits in two layers, and both are asserted.**

| Layer | What it covers |
|---|---|
| `make_ssrf_guarded_client()` at the four call sites | every redirect hop, which a URL check before the request cannot see |
| `is_ssrf_safe()` inside `robots.py` / `sitemap.py` | the request URL itself, whatever client a future caller hands in — which is how this shipped |

A refusal degrades the way an unreachable robots.txt already did: permissive,
recording nothing. It is never rendered as something robots.txt said.

**Recursion is bounded two ways, because one is not enough.** A sitemap index
that names itself, or two that name each other, recursed with no visited set and
no cap — one real network fetch per level until the interpreter stopped it. A
visited set (shared across all candidates, since `/sitemap.xml` and a robots.txt
`Sitemap:` directive routinely name the same file) stops a cycle; it cannot stop
an index that names a **fresh** URL at every level, which is what
`_MAX_SITEMAP_DEPTH = 6` is for. Children left unresolved — refused, cycled or
capped — are counted and logged, because a short URL set must not read as a
complete one.

**The class test is the fix.** Every `httpx` client construction under `api/`
must be a guarded factory or sit in an allowlist that states why it is safe — a
fixed provider endpoint (CrUX/PSI, Gemini, OpenAI, the authenticated WP REST
base) or a URL checked immediately before with redirects not followed. The test
also fails on a stale allowlist entry, so the list cannot come to cover a file
that no longer builds a client. The two call sites the review found were only
that day's violations.

**The class test found one more, by being wrong first.** As written it matched
`httpx.AsyncClient` only, so it reported a clean class while walking past the
one *synchronous* client in the repo: `advisor.py:_fetch_page`, which backs
`/api/ai/advisor` and takes its URL from the request body. It checked
`is_ssrf_safe()` on that URL and then fetched it with `follow_redirects=True` —
the same defect, in the one shape the guard could not see. A guard that covers
one of the two ways to build a client does not cover the class, so the widened
walk (`AsyncClient` **and** `Client`), a synchronous twin factory
`make_ssrf_guarded_sync_client()`, and the advisor's use of it land in the same
change. The sync hooks call `is_ssrf_safe()` directly rather than through
`asyncio.to_thread`: there is no event loop to protect, and this path fetches
one page per request, not one per image. A separate test asserts the walk still
sees synchronous constructions, so narrowing it again fails rather than
reporting a clean sweep.

→ `tests/test_ssrf_guard_class.py` (15 cases; eight landed red for the async
holes, three more for the advisor). `docs/thresholds.md` carries the depth bound.

### 4.25 Three dead UI contracts, and the mechanism that hid them (2026-11-29)

Three request/response mismatches, each of which made a shipped feature do
nothing. None was a crash, and that is the point: every one of them rendered as
a plausible, reassuring empty result.

| # | The disagreement | What the operator saw |
|---|---|---|
| 7.1 | `GET /{job_id}/pages` capped `limit` at 100; `ByPagePanel` requested 200 | **"No crawled pages" on the By Page tab, for every job ever scanned** |
| 7.2 | `api.js` sent `broken_url` and `link_href`; the models require `target_url` and `anchor_href` | "Mark as fixed" did nothing, with no error |
| 7.3 | the orphaned-media endpoint returns `orphaned`; three panels read `orphaned_media` | an empty orphan list, a mislabelled count, and a **negative** "In Use" figure |

**7.1 — the cap is raised to 200, on the owner's decision** (§11.2 of the
remediation spec offered both directions; the recommendation was to lower the UI
request and page through, and the owner chose to raise the cap: the By Page tab
is a whole-site overview and paging it defeats its purpose). The bound itself
stays — it is what keeps a response size bounded — and the test asserts
`cap >= the limit the JSX actually asks for`, read from both sources, so neither
side can drift from the other again.

**7.2 — the frontend moves, and the reason it was wrong is deleted with it.**
`fixes_shared.py` and `link_router.py` each defined `MarkAnchorFixedRequest`,
`MarkBrokenLinkFixedRequest` and `MarkIssueFixedRequest`. The router's own
definitions win; the shared copies were imported by nothing — and named their
fields **differently** (`link_href` against `anchor_href`, an extra required
`source_url`, `issue_code` against `issue_codes`). `api.js` had been written
against the dead copy. A duplicate request model is not untidiness; it is a
second, silent answer to "what does this endpoint accept", and the frontend
picked the wrong one. All six dead models are removed, and a test fails if any
request/response model name is ever defined twice under `api/routers/`.

**7.3 — the panels read the key that is served.** Two called `.map` on it
unguarded, so the tab threw as soon as a site actually had an orphan; the third
was guarded with `|| []` and showed an empty list instead. Its stat tiles were
worse than empty: correcting the key does not make them true, and `CLAUDE.md`
reserves changes to how data is displayed for the owner, so Phase 7 stopped at
the key and the tiles were raised separately — §4.26.

**The mechanism, which matters more than the three instances.** All three
survived because `.catch(() => setData({ pages: [] }))` renders a rejected
request as a result — and an empty result is what a clean site looks like. A UI
that cannot tell "nothing to report" from "the request was refused" will hide
the next one of these exactly as well. Four panels that fabricated an empty data
set on failure — By Page, Category, Severity and AI-Readiness — now render
`PanelError`, which states that the request failed, shows the server's reason,
and makes no claim about the site. `CLAUDE.md`'s React rule already required
this ("explicit loading/error states for every API call"); "no data" is not one.

Two summary widgets (`Top10Pages`, `TopPriorityGroups`) return `null` on
failure. They are left as they are: a widget that disappears asserts nothing
false, where a panel announcing an empty crawl does.

→ `tests/test_dead_ui_contracts.py` (15 cases; 10 landed red) and
`frontend/src/components/__tests__/DeadUiContracts.test.jsx` (5 cases; 3 red).
The backend tests read the **frontend** source for the limit it sends and the
keys it reads, then assert the API agrees — a test that hardcodes both sides of
a contract stays green while either side drifts, which is how three of these
shipped at once. Two existing frontend tests had done exactly that: one asserted
`broken_url`, pinning the defect in place, and the other checked only the
response, so it never saw the wrong field name at all.

### 4.26 A stat tile never computes a number from a field that is absent (2026-11-29)

The Orphaned Images tab renders three tiles — **Total WP Media**, **Orphaned**,
**In Use**. Only the middle one was real.

```jsx
Total WP Media: {data.orphaned?.length + (data.count - (data.orphaned?.length || 0)) || data.count}
Orphaned:       {data.count}
In Use:         {(data.orphaned?.length + (data.count - (data.orphaned?.length || 0)) || 0) - data.count}
```

`GET /api/fixes/orphaned-media/{job_id}` returned `{orphaned, count, coverage}`.
No library total was in it, so the first expression reduced to
`len + (count - len)` = `count`, and the third to `0`. A site with 400 media
files and 7 orphans read **"Total WP Media 7 / Orphaned 7 / In Use 0"**: the
operator is told their media library holds exactly as many images as are unused,
and that none are in use. Before §4.25 corrected the list key it was worse — the
arithmetic ran on `undefined` and **In Use** rendered a negative number.

This is **P31**, absence presented as measurement, and the arithmetic is what
made it invisible: an expression long enough to look like a calculation is read
as one, where a blank would have been questioned.

**The number was already in hand.** `find_orphaned_media()` opens with
`wp_media = await wp.list_media()` and then discards everything but the orphans.
It now returns an `OrphanedMediaResult(orphaned, total_media)` — a named pair, so
neither the field nor the reason it exists can be lost at the one call site — and
the endpoint serves `{orphaned, count, total_media, coverage}`. The tiles read
`total_media` and `total_media - count`.

**Where the total is not knowable, it is not computed.** The partial-coverage
path returns before contacting WordPress, so it has no total and omits the field
rather than sending `0`; an empty library returns `total_media=0`, which *is* a
measurement. A response carrying no `total_media` renders an em dash and "not
reported by this scan" — the same disclosure rule the unmeasured AI scores
follow in §4.21.

> **A tile never computes a number from a field that is absent.** The rule is
> wider than this defect: any derived display value whose inputs are optional
> must check for them, and show absence as absence.

→ `tests/test_orphaned_media_router.py::TestTheLibraryTotal` (4 cases) and
`frontend/src/components/__tests__/DeadUiContracts.test.jsx` (2 further cases).
The adversarial one is `test_total_media_is_not_the_orphan_count`: the defect's
signature is `total == count`, which a fixture of 7 orphans in a 7-item library
cannot tell apart from a correct answer, so the fixture is 400 and 7.

### 4.27 An error page is not content (Phase 8 item 1, 2026-11-29)

A page that answered 4xx or 5xx was fed into the cross-page duplicate checks and
compared against the site's real pages.

The intent was never in doubt. `engine.py` states it at the HTML branch — *"Skip
SEO checks on 4xx/5xx pages — they are error pages, not real content"* — and
that line sits **47 lines after** the `all_pages.append(page)` that put the page
into the comparison population. A themed 404 carries a title, a meta description
and an H1, so it satisfied the `title is not None or meta_description is not
None or h1_tags` filter and entered the duplicate grouping like any other page.

Seven dead internal links therefore produced, for that one defect:

```
BROKEN_LINK_404      x 7
TITLE_DUPLICATE      x 7   <- invented
META_DESC_DUPLICATE  x 7   <- invented
CANONICAL_MISSING    x 7   <- invented
```

with `duplicate_urls` on each row citing the six other nonexistent URLs as the
pages it duplicates. **Measured in the project database before the fix: 158
`TITLE_DUPLICATE` rows sitting on a page the crawl itself recorded as 4xx, across
29 jobs.** `META_DESC_DUPLICATE` and `CANONICAL_MISSING` reproduce in a live
crawl but had no stored rows, so the realised exposure was the title duplicates.

**The same fix was already one layer down.** The asset branch received it in D1:
*"ten broken `<img>` tags returning the same error page would hash identically
and fabricate `IMG_DUPLICATE_CONTENT` on nine of them"*. The page-level
duplicate checks never did — one rule, two implementations, and the wrong one
shipped (P13).

**One definition, two call sites.** `is_comparable_content(page)` in
`api/crawler/checkers/cross_page.py` is the only statement of the rule. The
engine filters its content-assessment population with it — the `html_pages`
list, which feeds the cross-page pass, citation-source accessibility, the
JS-render checks and the orphan-coverage count — and `check_cross_page` applies
it again to whatever it is handed, so a direct caller cannot reintroduce the
defect.

One consequence is deliberate: `orphan_detection.pages_analysed` is
`len(html_pages)`, so it no longer counts error pages. That field already
documented itself as "the population the check actually reasons over", and an
error page contributes no images and no content to reason over, so the
disclosure the Orphaned Images tab renders from it became narrower and truer in
the same change.

**What is withheld is assessment, not the page.** `all_pages` is unchanged: the
URL was reached, the row is stored, and `BROKEN_LINK_404` still reports what it
answered. Nor are the error page's anchors dropped — `link_source_pages` is
resolved *before* the content filter, because a 404 page's nav is real markup
and removing it from the link graph would manufacture an `ORPHAN_PAGE` on every
page reachable only through it. That would trade one false positive for another.

> **A page that failed is evidence about that URL, not evidence about the site.**
> Every check that compares pages to each other, or reasons about what the site
> contains, draws from pages that answered.

→ `tests/test_error_pages_are_not_content.py` (9 cases), all driving `run_crawl`
rather than the checker directly — the defect survived a 5946-test suite because
every cross-page fixture in it is status 200. Two adversarial partners, because
the cheap way to pass the headline test is to stop reporting duplicates:
`TestRealDuplicatesAreStillReported` (two live pages sharing a title still
report it) and `TestWithholdingAssessmentDoesNotManufactureAnOrphan` (a page
linked only from the 404 page is still not an orphan). Mutating
`is_comparable_content` to `return True` turns 4 of the 9 red and leaves both
partners green.

### 4.28 A finding the catalogue does not price is a finding with no weight (Phase 8 item 5.2, 2026-11-29)

`SITEMAP_MISSING` was the one finding in the engine built by hand:

```python
all_issues.append(Issue(code="SITEMAP_MISSING", page_url=..., severity="warning", ...))
```

Every other finding goes through `make_issue()`, which reads the registry. The
hand-built row therefore carried none of what the registry holds, and the gap was
wider than "no impact score":

| Field | `make_issue("SITEMAP_MISSING")` | the hand-built row |
|---|---|---|
| `impact` | 15 | **0** |
| `effort` | `"medium"` | unset |
| `priority_rank` | from the catalogue | unset |
| display label | `"No XML sitemap found"` | the raw code |

Impact 0 is the consequential one. The health score weights by impact, so a site
with no sitemap scored exactly as a site with one, and the Top Priority list —
which sorts by `priority_rank` — could not place the finding at all. The row was
present in the issue list, so every test that asked "is `SITEMAP_MISSING`
reported?" was green.

**Why `_DEAD_CODE_ALLOWLIST` hid it.** `tests/test_class1_invariants.py` checks
that every catalogued code is reachable and that its impact matches the
catalogue. `SITEMAP_MISSING` was on the allowlist, so the one test that compares
a finding's stored impact against the registry skipped the one code whose impact
was wrong. The entry is removed; the comment in its place records that the
exemption is what let impact 0 ship.

**The fix is the factory, and a guard that there is only one.**
`tests/test_issue_construction_contract.py` is an AST walk over `api/crawler/`
that fails on any direct `Issue(...)` construction. It resolves `Issue` **by
import**, not by name: `api/models/issue.Issue` is the stored Pydantic row and is
constructed legitimately in three routers and the store, while the registry's
`Issue` is the finding the catalogue prices. Only `registry.py` may construct the
latter, because that module *is* the factory.

→ `tests/test_issue_construction_contract.py` (10 cases): `TestNoFindingIsHandBuilt`
(4, including a test that the walk can see a construction at all, and one
asserting the three Pydantic call sites are **not** flagged — a guard that
exempts the files it exists to watch is worse than no guard) and
`TestSitemapMissingIsScored` (6, pinning impact, effort, priority_rank and the
label against the registry rather than against literals). Reverting to the
hand-built row turns 6 of the 10 red.

### 4.29 One missing canonical, charged once (Phase 8 item 5.4, 2026-11-29)

A page with no `<link rel="canonical">` at all, which also had a query string or
a near-duplicate, was charged twice: `CANONICAL_MISSING` and
`CANONICAL_SELF_MISSING`. The second code means "the canonical present on this
page does not point at the page itself" — a statement about a tag that is not
there. Two findings, two impact scores, one defect, and the fix for both is the
same single line of HTML.

The author's intent is in the code: the self-reference check carries a comment
saying it should not fire where the canonical is absent. The guard it describes
was never completed, so the suppression now happens where the two findings meet
rather than inside either checker:

```python
def drop_superseded_canonical(issues):
    superseded = {i.page_url for i in issues if i.code == "CANONICAL_MISSING"}
    return [i for i in issues
            if not (i.code == "CANONICAL_SELF_MISSING" and i.page_url in superseded)]
```

Retraction, not scoring suppression. `_CLUSTER_SUPPRESSION` in
`job_store_base.py` would have stopped the double **score** while leaving two
rows on the dashboard telling the user to fix two things. The acceptance
criterion is one finding, so the row goes.

→ `tests/test_canonical_charged_once.py` (5 cases): `TestTheNearDuplicateCondition`
(3, including a premise test that `CANONICAL_MISSING` really does fire on the
fixture — without it the headline test passes on a crawl that produced neither
code) and `TestTheSelfReferenceCheckStillWorks` (2, a page whose canonical
points elsewhere is still charged `CANONICAL_SELF_MISSING`, because the cheap way
to pass the headline test is to delete the check). Neutering the retraction turns
3 of the 5 red.

### 4.30 A filtered total counts the rows that survived the filter (Phase 8 item 5.3, 2026-11-29)

`_paginate_filtered` has a fast path: when no filter can remove anything, it
pushes `LIMIT`/`OFFSET` into SQL and takes the count from the database. The
condition tested `not rules and level == "all"` — but exempt anchors are a third
filter, applied after the slice by `_apply_exempt_anchors`, which drops a
`LINK_EMPTY_ANCHOR` row whose every href the user has exempted. So the fast path
served a page whose rows had been filtered and a `total_issues` that had not.

**Measured before the fix:** 8 exempt URLs configured, `domain_issue_filters`
empty (which is why the first two conditions were both satisfied), job
`ccbee229` advertising 230 findings over 5 pages against a true 198 over 4, and
64 jobs in the project database with both a live pager and `LINK_EMPTY_ANCHOR`
rows.

The fix adds the missing clause — `and not exempt_urls` — so a job with
exemptions takes the filter-then-count path. SQL pagination is kept for the
common case, where no exemptions exist and the counts cannot disagree.

→ `tests/test_exempt_anchor_count_matches_rows.py` (5 cases), driving the real
HTTP endpoint rather than the helper: `TestTheTotalAgreesWithTheRows` (3) and
`TestNothingChangesWithoutExemptions` (2, the control — the fast path must still
be taken when nothing can be removed, or the fix is a performance regression
dressed as a correctness fix). Reverting the condition turns 2 of the 5 red.

### 4.31 A panel that counts without paginating is given the whole list (Phase 8 item 5.1, 2026-11-29)

`CategoryPanel`, `AIReadinessPanel` and `SeverityPanel` each group every issue
the response hands them by code, and render a per-code count and an
affected-page list from that grouping. **None of them paginates.** So a response
shorter than the total is not "page 1 of several" — it is group counts computed
over a sample, presented as the category's totals, beside a Summary tile the
server computed over the whole job. The findings past the limit were unreachable,
there being no pager to reach them.

`SeverityPanel` requested `limit: 100` against `GET /results`, capped at
`le=100`. **Sitting exactly on the bound**, the request always succeeded, so no
error ever surfaced — unlike the Phase 7 defect next door, where `limit: 200`
against the same cap 422'd every call. The per-category route had allowed
`le=5000` all along: one bound, two values, and the panels that shared the
grouping behaviour did not share the limit.

**Resolution.** Per §11.2 of the remediation spec the owner chose to raise the
API bound rather than lower the UI request, so:

- `WHOLE_LIST_LIMIT = 5000` is exported from `frontend/src/api.js` and is the
  default limit of `getResultsByCategory` and the explicit limit `SeverityPanel`
  sends. One constant, so the two routes cannot drift apart again.
- `GET /results` is raised from `le=100` to `le=5000`, matching the per-category
  route. The bound **stays**: an unbounded limit is a response-size denial of
  service.
- `TopPriorityGroups` keeps `limit: 5`. It is a top-N list, not a count of a
  category, and is deliberately excluded from the guard below.
- `<TruncationNotice>` renders in all three panels when
  `pagination.total_issues` exceeds the number of rows served. The new limit
  makes that unreachable rather than impossible, and the same reasoning applies
  as to the image and external-link caps: announce what was dropped (P2/P9). It
  renders nothing in the normal case, and nothing at all when the total is
  absent rather than 0 (P31).

`Results.jsx` is unaffected: it calls `getResults(jobId)` only for
`res.summary`, which the server computes over the whole job. That is why the
Summary tile was right while the panel beside it was not.

→ `tests/test_dead_ui_contracts.py::TestTheWholeListContract` (12 cases) extends
the Phase 7 cap-parity mechanism rather than restating it (P13): `_query_bound`
AST-reads each route's `le=`, and the limit is read from the JSX on the other
side, so neither half can move without the other. It fails on a numeric `limit:`
literal in any grouping panel, serves 120 findings past the old cap of 100
through both real routes, and keeps the adversarial partners — the bound still
exists, and limits of 0, -1 and 5001 are still refused.

→ `frontend/src/components/__tests__/WholeListCounts.test.jsx` (8 cases). Its
fetch mock **honours the requested limit**, because a fixture that returns the
whole list regardless of what was asked for would pass on a panel requesting a
sample — the test-design failure that let the defect ship. The headline case
asserts the group counts sum to the total the response reports; mutating the
panel back to `limit: 100` turns 3 of the 8 red.

### 4.32 A probe that got no answer is not a finding about the site (Phase 8 item 2.1, 2026-11-29)

`fetch_page` returns `status_code=0` with `error` set when a request fails,
rather than raising — the `FetchResult` docstring says so, and
`tests/test_crawl_engine.py::test_fetch_returns_error_on_network_failure` pins
it. The three site-root probes in `run_crawl` were each wrapped in
`except Exception: pass`, so the handler could never fire for a timeout, and 0
flowed into conditions written for a real HTTP status.

Measured on a healthy mocked site with one probe failing:

| probe | before | the finding's weight |
|---|---|---|
| HTTP root times out | `HTTPS_REDIRECT_MISSING`, `redirected_to` = the http:// URL we asked for | impact 6, effort 2 — priority_rank 48, the heaviest site-root finding in the catalogue |
| `/llms.txt` times out | `LLMS_TXT_MISSING`, `status_code: 0` | impact 1 |
| `/ai.txt` times out | `AI_TXT_MISSING`, `status_code: 0` | impact 1 |

The HTTPS case is the one that reaches a reader: it told the owner to configure
a redirect that already worked, near the top of the fix list. On a failed
request `final_url` is the URL we asked for, echoed back, so
`redirects_to_https` was False for want of an answer rather than because of one.

The project database agrees. Of 39 `LLMS_TXT_MISSING` rows, 2 carry
`status_code: 0`; of 62 `AI_TXT_MISSING` rows, 2 carry 0 and one carries 400. Of
the four `HTTPS_REDIRECT_MISSING` rows, the three that carry evidence all have a
`redirected_to` byte-identical to their `http_url` — the echo — and **none
carries a status at all**, so those rows could not be told apart after the fact.

The adjacent WWW canonicalization check is the contrast that shows this was not
deliberate: it gates on `status_code == 200` and stays silent on a timeout.

**Behaviour.** Each probe gates on a conclusive answer, and a non-answer is
recorded as a note rather than a defect:

- **The file probes** (`/llms.txt`, `/ai.txt`) ask "does this file exist?", and
  that question has exactly two answers: a 2xx (it does) or a 404/410 (it does
  not — RFC 9110 §15.5.5 and §15.5.11). Everything else, 0 included, is
  inconclusive: a 403 is a refusal, a 500 is the server failing, a 400 is our
  request being rejected. The rule is `engine._probe_is_conclusive`, and the
  statuses that establish absence are `engine._PROBE_ABSENT_STATUSES`.
- **The HTTPS redirect probe** asks a different question — did this address
  redirect? — and gates on `status_code != 0`, because any real HTTP answer
  carries an observed `final_url` and a failed request carries none. A 500 from
  the http root is an answer: it did not redirect, and we saw that it did not.
- `HTTPS_REDIRECT_MISSING` now records the `status_code` it observed, closing
  the auditability gap the four database rows exposed.

**Three new codes**, each in its probe's own category so the reader finds the
note where the check they expected would have been, all at impact 0 (effort
bucket `none`), because a non-answer must not move the health score in either
direction — replacing a false defect with a cheap defect is not a fix:

| code | category | scope |
|---|---|---|
| `HTTPS_REDIRECT_UNVERIFIED` | security | site |
| `LLMS_TXT_UNVERIFIED` | ai_readiness | page |
| `AI_TXT_UNVERIFIED` | ai_readiness | page |

All three carry `needs_full_crawl=True`, matching their siblings: the probes run
only in `run_crawl`, so a single-page scan declares them in `checks_not_run`.

**A known inconsistency, recorded rather than worked around.** The tier these
codes publish is not uniform. A non-ai_readiness code takes its confidence label
from its authority basis, so `HTTPS_REDIRECT_UNVERIFIED` reads "Measured"
(basis: observation) — the aptest label of the three. An ai_readiness code takes
its label from `_CALIBRATION` instead, and the impact matrix's keys are the three
inference tiers, so "Measured" is unreachable and the two file-probe codes
publish "Established". Reaching it would mean setting `measured=True`, which in
that table means the Aggarwal measured-effect lane and nothing else. Logged in
`TODO.md`.

**The `except Exception: pass` blocks stay.** They are unreachable in production
— `fetch_page` is contracted not to let an exception out — but respx raises
`AllMockedAssertionError`, an `AssertionError` that `fetch_page` does not catch,
for an unmocked host, and dozens of engine tests mock only robots.txt,
sitemap.xml and the homepage. Narrowing them would make those tests emit three
site-root findings they never asked for. Each now carries a comment saying so,
and `tests/test_probe_non_answer_is_not_a_verdict.py` registers every probe URL
for the same reason: an unregistered URL reads as "no finding" and would make a
broken probe look fixed.

**Tests.** `tests/test_probe_non_answer_is_not_a_verdict.py` — 50 cases. The
control is written first (a well-configured site root produces nothing, so a
fixture error cannot pass the rest). Then: a timing-out and a redirect-looping
HTTP root; every inconclusive status against both file probes; 404 and 410 still
reported as missing on both; a soft-404 body still reported invalid; the
conclusiveness rule swept over the status space in both directions, including
the two weaker fixes a reader reaches for first (`status != 0`, and 2xx-only);
all three probes failing at once; and one failing probe not silencing the next.
Mutation-tested: reverting the HTTPS gate, weakening the rule either way, and
dropping the status from the evidence each turn the headline tests red while the
controls stay green.

### 4.33 A method refusal is not a verdict about the destination (Phase 8 item 2.2, 2026-11-29)

`_check_external_link` issued a HEAD and retried with GET on 405 alone.
Measured against a destination that always answers 200 to GET:

```
HEAD 405 -> 200 (fallback used)    HEAD 404 -> 404 (no fallback)
HEAD 501 -> 501 (no fallback)      HEAD 500 -> 500 (no fallback)
full crawl: HEAD 501 -> BROKEN_LINK_5XX ; HEAD 404 -> BROKEN_LINK_404
```

501 is the status that mattered. RFC 9110 §15.6.2 defines it as the server not
implementing the method, so the clearest possible "use GET instead" produced a
broken-link finding the owner acts on by editing a working link out of a page —
from the same destination that returned a correct 200 when it happened to say
405 instead.

**Behaviour.** The retry fires on `links.METHOD_REFUSED_STATUSES` —
`{405, 406, 415, 501}`. 405 and 501 are about the method; 406 and 415 are
content-negotiation refusals a GET with different headers can get past. If the
GET retry is refused too, the destination is reported as unverified rather than
broken: we never learned anything about it, and filing BROKEN_LINK_5XX for a 501
that survived a retry would be the original defect wearing a retry.

### 4.34 No external-link status is silently reported as working (Phase 8 item 2.3, 2026-11-29)

`issue_for_status` routes 404, 410, 503 and the 5xx range, and returns `None` for
everything else — so every 4xx outside `{404, 410}` that the engine's earlier
branches did not catch produced no finding and no `links` row.
`external_links_checked` is incremented either way, so the scan asserted the
link had been checked and was fine. Proven end-to-end, all HTTP mocked:

```
404 -> BROKEN_LINK_404        403 -> EXTERNAL_LINK_SKIPPED
410 -> BROKEN_LINK_410        429 -> EXTERNAL_LINK_SKIPPED
400, 402, 405, 406, 407, 408, 409, 415, 451 -> no finding, no links-table row
```

The full silent set was every 4xx outside `{404, 410, 401, 403, 429}`.

**And the decision had two implementations.** `api/routers/crawl.py` runs its own
external-link pass for `/scan-page` and the rescan button, with no unverifiable
branch and no 429 branch at all — it called `issue_for_status` directly. So a
rescan reported *nothing* for an external 401, 403, 429 or 999 while a full crawl
of the same page reported `EXTERNAL_LINK_SKIPPED`: one link, two answers,
depending on which button the reader pressed.

**Behaviour.** One function, `links.external_link_issue`, is the only place an
external link's final status becomes a finding or does not, and both paths call
it. `issue_for_status` is left alone deliberately: it answers a different
question — "is the page I just fetched an error page?" — and four other call
sites depend on its answer, including `page_unreadable` in the scan router,
computed as `not err_issues`. Widening it would make a 451 page read as readable
content and undo Phase 8 item 1.

| status | outcome | why |
|---|---|---|
| < 400 | nothing | a real answer, and not an error |
| 404, 410 | `BROKEN_LINK_404` / `_410` | the target is named absent |
| `EXTERNAL_UNVERIFIABLE_STATUSES` | `EXTERNAL_LINK_SKIPPED`, impact 0 | the refusal is about us, not the target |
| 500–599 | `BROKEN_LINK_5XX` / `_503` | unchanged |
| remaining 4xx | `BROKEN_LINK_4XX` (new) | a visitor clicking this does not get the page |
| 0 | nothing | left to the engine's timeout branch, which has the error text |

`EXTERNAL_UNVERIFIABLE_STATUSES` is `{401, 403, 407, 408, 429, 451, 503, 999}`
plus `METHOD_REFUSED_STATUSES`. It replaces `engine._UNVERIFIABLE_STATUSES`,
which held four of those and lived in a second module from the routing that
needed it. New members: **407**, a proxy demanding credentials from us, nothing
to do with the link; **408**, the server timing out waiting for our request —
the same family as 429 and 503, and retryable rather than terminal (P1); **451**,
withheld for legal reasons, which is region-specific by definition, so silence
asserts "works for everyone" and that is exactly the claim the status denies.
404 and 410 stay out: a deleted page is a definite answer even from a host that
blocks us, and calling it unverified would drop it to impact 0.

**`BROKEN_LINK_4XX`** is scored `(2, 2)` — with `BROKEN_LINK_404`, not with
`5XX`: both are a definite refusal of the page, where a 5xx may be a server
having a bad minute. Broken outbound links are not a ranking factor, which is
why the impact is low; the cost is to the reader, and a nonprofit's outbound
links are usually the ones that matter most.

The engine's `else` arm replaces the routing function's `extra` with
`_broken_link_extra(...)`, so the status is put back after that assignment. It
matters most for the two codes that do not carry the status in their name: in
the project database 120 of 500 `BROKEN_LINK_404` rows and 287 of 301
`BROKEN_LINK_5XX` rows have no `extra` at all, so a finding said a link was
refused and declined to say how.

**Tests.** `tests/test_external_link_status_is_never_silent.py` — 119 cases. The
class guard is `test_no_error_status_anywhere_in_the_range_routes_to_nothing`,
which sweeps 400–451, 460, 499, 500, 503, 520, 599 and 999 against the rule
itself: every behavioural case names a status somebody thought of, and that one
covers the space. Its mirror asserts a 2xx/3xx still routes to nothing, so a
rule that emits for everything is not mistaken for a fix. `TestBothPathsAgree`
drives the real `/scan-page` handler and the full crawl over the same statuses
and asserts the same code from both — without it this fix would have landed on
one path and left the other contradicting it. Mutation-tested: reverting the GET
retry to 405, dropping the 4xx arm, shrinking the unverifiable set back to four,
restoring the router's `issue_for_status` call, and removing 404's exemption from
the unverifiable override each turn tests red.

### 4.35 Two spellings of one query string are one page (Phase 8 item 7.2, 2026-11-29)

`normalise_url` is the crawler's page-identity function. The `visited` set
(`engine.py`), the link queue, the sitemap set and orphan detection all key on
its output, so whatever it treats as two pages is two pages everywhere at once.

Its docstring promised step 4, *"Rebuild **sorted**, stable query string from
surviving params"*. Sixteen lines below, the code's own comment said
*"preserve order of remaining params"*, and the code followed the comment:

```
https://s.ca/p?a=1&b=2  ->  https://s.ca/p?a=1&b=2
https://s.ca/p?b=2&a=1  ->  https://s.ca/p?b=2&a=1   same? False
```

Two statements of one contract, sixteen lines apart, and the reader has no way
to know which one the code implements. Neither the v1.4 product spec
(`docs/specs/core-crawler/v1.4-nonprofit-crawler.md` §2.7) nor anything else
asked for sorting — it asks only that non-tracking parameters be preserved,
which sorting does — so the docstring asserted a step that was never
implemented and never required.

**Consequence.** A site that emits both spellings — hand-written links beside
generated ones, a faceted widget, a sitemap built by a different code path —
gets one page audited twice: fetched twice, counted twice in `pages_crawled`,
reported as a duplicate title and description of itself, possibly reported as a
sitemap gap or an orphan, and taking two slots against `QUERY_VARIANT_CAP = 50`.

**Behaviour (decision 2 at approval: sort).** The surviving parameters are
sorted **by name** after the tracking strip, so `?a=1&b=2` and `?b=2&a=1`
normalise to one URL and the docstring is true. The sort is by key only and
`sorted` is stable, so repeated keys keep their relative order: `?tag=b&tag=a`
stays `tag=b&tag=a`. A repeated key is often an array whose order carries
meaning, and sorting by (key, value) would rewrite what the page said.

Page identity changes for URLs that carry two or more query parameters in a
non-sorted order. Nothing else moves: a single parameter, no parameters, a
different value (`?page=2` vs `?page=3`), a subset (`?a=1` vs `?a=1&b=2`) and
the key/value distinction (`?a=b` vs `?b=a`) are all unchanged, and each has a
test saying so — a canonicaliser that collapses too much is worse than one that
collapses too little, because the pages it merges go unaudited and the
dashboard does not say so.

**Tests.** `tests/test_query_order_is_one_page.py` — 18 cases. The engine-level
half is the half that matters: asserting the normaliser against itself cannot
catch the consequence, which is the lesson ND3 (§4.10) taught. A homepage links
both spellings of a search page; the crawl must produce three pages not four,
`pages_crawled` must read 3, no duplicate-content finding may name the search
page, and `CANONICAL_MISSING` — which is correct for a page carrying a query
string — must appear exactly once, which is itself the proof that one page was
seen. Two further tests pin the contract to one statement: the docstring must
still say "sorted", and the module must contain no comment claiming order is
preserved. Mutation-tested: dropping the sort turns 9 cases red, and sorting by
(key, value) instead of by key turns the repeated-key case red.

### 4.36 A failed migration is not a successful startup (Phase 8 item 7.1, 2026-11-29)

`SQLiteJobStore._migrate` adds the columns introduced after the initial schema —
60-odd of them across five tables — and it did so inside five identical
handlers:

```python
except aiosqlite.OperationalError:
    # Column already exists        (three of the five; the other two say "likely")
    pass
```

The comment is the defect in both spellings. `OperationalError` also carries
`database is locked`, `attempt to write a readonly database`,
`database or disk is full`, `disk I/O error` and `no such table`.

**Proven** — a real `init()` against an existing pre-migration database whose
file is read-only:

```
init() SUCCEEDED.  crawl_jobs columns 11; has 'phase'? False
first reader -> OperationalError: no such column: phase
```

All 26 `crawl_jobs` migrations and every page, issue, image and ledger
migration failed, every failure was swallowed, and `init()` logged
`job_store_init`. The store came up with 11 of 37 columns and then returned 500
on essentially every request, with the logs naming the reader rather than the
startup that caused it. The real cost is diagnosis: nothing in the record says
the schema was never applied.

Before this fix the locked-database case failed loudly only by accident — the
unguarded `PRAGMA table_info(images)` in `_migrate_image_score_nullability`
hits the same lock and propagates. Reordering or wrapping that one call would
have silenced the lock case too.

**Behaviour.** One rule, `_is_duplicate_column_error`: a `duplicate column
name` message means the migration is already applied and is ignored, which is
what makes `_migrate` idempotent. Every other message means the migration did
not happen, so it is logged with the table, the column, its type and the
database path — the next reader's `no such column: phase` is otherwise the only
clue anyone gets — and re-raised, so `init()` fails rather than handing out a
store whose schema the rest of the process does not have.

The five handlers are now one call, `_add_column`. Five copies of one rule were
five chances to fix four of them (P13), and an AST test fails on any new
`OperationalError` handler in that module whose body swallows without
classifying the message — so a sixth migration loop cannot bring the old shape
back.

**The idempotence case is the control, and it is why the fix is not "fail if
the file is not writable".** On an already-migrated read-only database every
ALTER raises, and the store must still start: the *reason* the statement failed
is the only thing that distinguishes "already done" from "could not be done".
A store that refused to start there would be a worse defect than the one being
fixed.

**Tests.** `tests/test_migration_failure_is_not_success.py` — 21 cases, the
controls written first (a second and third `init()` on the same database
succeed; a migrated database opened read-only starts and answers a read).
Then: `init()` raises on a read-only pre-migration database; no half-migrated
store is ever handed out; the helper ignores a duplicate column and raises for
a missing table; and the classification rule is swept over the messages the
exception class actually carries, each asserted fatal by name. Mutation-tested:
restoring the swallow turns 4 red, re-raising even on a duplicate column turns
the 3 controls red, loosening the match to `column` or to `name` turns the
sweep red, and adding a sixth loop with the old shape turns the AST guard red.

One test-hygiene fix came out of that mutation run and is recorded here because
it is a trap for the next person: `aiosqlite` runs each connection on a
non-daemon thread, so a store left open by a raising `init()` keeps the
interpreter alive and the run **hangs instead of failing**. The helper closes
in a `finally` (P30). A control test that hangs rather than failing is a
control test nobody can read.

### 4.37 A capped, failed or unmeasured pass reports what it did not do (Phase 8 item 4.1/4.3, 2026-11-29)

Three places in the crawl did work, fell short, and reported the shortfall as
if it were the answer.

**The log adapter, first, because it hid the other two.**
`logging.LoggerAdapter.process` does `kwargs["extra"] = self.extra` — it
REPLACES the call site's payload with the adapter's own. The crawl logs through
`_MergingLogAdapter(logger, {"job_id": job_id})`, and before the fix every
structured disclosure in the engine arrived with the message and `job_id` and
nothing else. Verified on 3.14.7 for `image_cap_reached`,
`image_dimensions_measured`, `external_link_cap_reached` and
`external_check_exception`. Those lines are the last place a dropped count can
be recovered once the UI has rendered a total, so a discarded `extra` is P25 —
computed and never rendered — applied to logs.

The stdlib's fix is `merge_extra=True`, which arrives in **Python 3.13**; the
`Dockerfile` pins **3.11**, so passing it would raise `TypeError` in the image
that ships while passing on the 3.14 interpreter development runs. Hence a
subclass that overrides `process` and merges, with the call site's keys winning
a collision. `tests/test_disclosure_survives_the_log.py` holds the stdlib's
discarding behaviour as a control, so if a future release starts merging by
default the subclass can be removed rather than left as a fix for a bug that no
longer exists.

**4.1 — the image HEAD metadata pass.** One `asyncio.wait_for` around one
unbounded `asyncio.gather`. On expiry asyncio cancels every child, so one slow
image host emptied the metadata cache for every image in the job:

```
all hosts fast   file_size x3 = 3145728   IMG_OVERSIZED 3
one slow host    file_size x3 = None      IMG_OVERSIZED 0
```

Three genuinely oversized images disappeared because of a fourth, unrelated
one. The dimension pass sixty lines below already did this correctly, and its
own comment named this anti-pattern as removed *there* — one rule with two
implementations and only one of them fixed (P13). The pass now matches it:
bounded concurrency (`TT_IMAGE_HEAD_CONCURRENCY`, 10), a wall-clock budget
(`TT_IMAGE_HEAD_BUDGET_S`, 10 s <!-- M:image-head/production-default-s --> —
previously a bare `10.0` inline, P4),
everything that finished KEPT, and the shortfall counted and logged
(`attempted`, `answered`, `sized`, `timed_out`, `errored`) rather than inferred
from an empty cache.

The fix's reach is narrower than it first appears, and the tests say so
explicitly: the dimension pass downloads every candidate and records the bytes
it read, so for images it fetches the size survives either way. The HEAD cache
is the only size source for images past the dimension pass's count cap (150) or
byte budget — which on a photo-heavy site is most of them.

**4.3 — the external-link caps.** Two caps bound the phase: 50 distinct targets
per page and 500 per job. Both are reasonable; neither was reported. The job
kept `external_links_total`, which was the capped number, and the progress bar
and results panel both labelled it "checked". A site with 900 outbound links and
300 broken ones past the cap showed a complete external-link audit. The
per-page cap left no trace at all — the dropped target was not counted, not
logged, not queued.

**Behaviour.** `external_links_seen_total` (every distinct external target
found) travels beside `external_links_total` (what the phase will check), and
`external_links_dropped` is their difference, through `CrawlResult`, the job
record, the status endpoint and the progress UI, which states the shortfall
under the bar whenever it is non-zero. Both new job columns are nullable, so a
job crawled before this change reads back as "not recorded" rather than
claiming nothing was dropped.

**`external_links_total` deliberately stays the number the phase will actually
check**, so the bar still completes when the work completes. The acceptance
criterion asked that the bar not read 100%; a bar that can never fill is a
second defect, not a fix, and the guarantee behind the criterion — that 100%
must never be read as "all links checked" — is met by stating seen and checked
as two different numbers beside it. A cancelled crawl reports `checked 0 of N
seen`, never `0 of 0`, which would read as a site with no outbound links.

### 4.38 An asset whose size nobody reported is not an asset within the limit (Phase 8 item 4.4, 2026-11-29)

`check_asset` read `content-length` itself, coalesced a missing header to 0, and
then gated both size limits on `size > 0`. An asset served with
`Transfer-Encoding: chunked` and no length — the normal case for a CDN image —
passed the size check in silence however heavy it was, and the same 0 reached
the page record, where the UI printed "Size: 0 KB". Measured on one 8 MB image:

```
Content-Length: 8388608   -> IMG_OVERSIZED, "Size: 8192 KB"
chunked, no length        -> no finding at all, "Size: 0 KB"
```

**Behaviour.** `fetcher.resolve_size` is the single place the question is
answered, called by both the scoring path (`checkers.images.check_asset`) and
the display path (`parser.parse_page`), so the two cannot disagree about whether
a size exists (P13). It returns `(bytes | None, source)` where source is
`body`, `header` or `unreported`:

- a measured body outranks the header, because a header is the server's claim
  and the body is what arrived;
- an explicit `content-length: 0` is an answer, and so is a body that was read
  and really was empty;
- junk, negative and absent headers resolve to `None`, which a caller must not
  turn into 0.

An unreported size on a delivered image or PDF emits `IMG_SIZE_UNREPORTED` or
`PDF_SIZE_UNREPORTED`, both impact 0 — a note about our own gap must not move
the site's score in either direction. The note is gated on a 2xx status: a 404
has no file to weigh and its status is already its own finding, so reporting
"size not reported" there would be Phase 8 item 1's defect in miniature.

Every size finding now carries `size_source` in `extra`, so a reader can tell a
measured number from a declared one after the fact. `CrawledPage` gained
`response_size_source`, nullable: a page stored before this change did not
record a provenance, and claiming one would be the same defect (P12).
`response_size_bytes` stays a non-nullable int because the `crawled_pages`
column is `NOT NULL DEFAULT 0` and SQLite cannot relax that on an existing
database — writing None would raise `IntegrityError` on every upgraded DB.

Two existing oversized-PDF tests had to start sending the bytes they declare:
their fixtures served a 400-byte body under an 11 MB `content-length`, which the
old code believed and the new code does not.

### 4.39 An image whose display width nobody declared is not a well-sized image (Phase 8 item 4.5, 2026-11-29)

`IMG_OVERSCALED` needs two numbers: the file's intrinsic width, measured by the
dimension pass, and the width the page declares for it. The second came from a
field called `rendered_width`, which is a claim a static crawler cannot make —
there is no layout engine here, so no rendered width exists to read. It is the
`width` HTML attribute, which most modern markup does not carry: a responsive
theme sizes images in CSS, and `width="100%"` parses to None. For every such
image the check could not run and produced exactly what a correctly sized image
produces:

```
2000px file in a 400px column, width="100%"  ->  no finding
400px file in a 400px column, width="400"    ->  no finding
```

**Behaviour.** The field is `declared_width` / `declared_height` — what the HTML
says. A one-time `ALTER TABLE ... RENAME COLUMN` migrates the `images` table,
guarded so it runs once and raises rather than swallowing a real failure (§4.36).
Images whose intrinsic width WAS measured but which declare no display width
get one `IMG_OVERSCALE_UNCHECKED` note **per page**, impact 0, carrying
`images_unchecked` (the true total) and up to `_UNCHECKED_URL_SAMPLE` (10)
example URLs.

Per page rather than per image because on a photo-heavy site the per-image form
would be hundreds of impact-0 rows, and the reader's question is whether this
page's image sizing was checked. The sample is bounded; the count is not — ten
URLs beside the number 10 would read as ten images rather than forty.

Images whose intrinsic width was never measured are excluded: that gap is
already disclosed by `images_measured` / `images_measurable` on the job record,
and counting it here as well would report one gap in two places and make the
numbers disagree.

**No rendered width is computed.** A static crawler cannot know one, and
inventing one would be a worse defect than the silence. The fix is honest naming
plus disclosure.

### 4.40 A check that crashed is not a check that passed (Phase 8 item 4.2, 2026-11-29)

Fourteen `except Exception` handlers across `issue_checker.py`,
`checkers/ai_readiness.py` and `checkers/cross_page.py` keep one broken checker
from taking down a crawl, which is right. Six of them only logged, two did not
even do that, and in every case the dashboard afterwards was indistinguishable
from one where the check had run and found nothing:

```
schema typing raises   ->  no schema findings  ->  "schema is fine"
_entity_cfg() raises   ->  no E5.1-E5.4 rows   ->  "contact details are fine"
```

The last is the worst of them: a bad entity config removes four checks from the
whole site, and the entity panel then shows no findings, which reads as contact
details that are all correct. A check that could not run is not a clean result
(P31), and a log line nobody reads is not a disclosure (P2/P9).

**Behaviour.** `checkers/incomplete.py` is the one place a failed check is
recorded, so the two scopes have one implementation rather than two (P13):
`collecting()` opens a scope around an entry point, `record(check, exc)` names
a check that did not finish, and `drain()` returns the names deduplicated and
in the order they first failed. `check_page` emits `CHECKS_INCOMPLETE` per page
and `check_cross_page` emits `SITE_CHECKS_INCOMPLETE` for the site, anchored on
the start URL — both impact 0, one row however many checks broke, with the
names in `extra["checks"]`.

A `ContextVar` rather than a parameter: the recording sites sit up to three
calls deep inside functions whose signatures are part of the checker API, and
threading a collector through them would be a wider change than the fix. It is
correct under asyncio because a context is per task and the checkers themselves
never await, so two pages cannot interleave inside one scope. `drain()` outside
a scope returns `[]`, which means "nothing failed OR nobody was listening" — a
caller must not read it as proof that a scope ran clean.

**The two reasons a check can be missing stay apart.** The API returns
`checks_not_run` (this scope cannot perform the check — a single-page scan has
no site graph — plus any that failed at runtime, which is what the acceptance
criterion asks for) and `checks_failed_this_run` separately. One combined list
would make a crashed checker and a scope limit look identical, which is the
shape rejected in Phase 8 item 2.

`SITE_CHECKS_INCOMPLETE` is deliberately **not** flagged `needs_full_crawl`.
That flag drives the single-page scan's list of site facts it did not
establish, and a note about our own code crashing is not one of them — listing
it would invite the operator to run a full crawl to find out whether we
crashed.


### 4.41 The template is not the page (Phase 8 item 3, 2026-11-30)

`parse_page` had no single notion of "the main content", and four checks
therefore disagreed about the same page. Three helpers removed chrome by
calling `decompose()` on the **shared** soup, one word counter removed it by
tag name only, and two extractors ignored it altogether. The four symptoms
below were four faces of that one gap.

**One content scope per parse.** `_content_root(soup)` returns a *detached*
copy of `<body>` with the chrome regions (see below),
the never-content tags (`script`, `style`, `noscript`, `template`, `select`,
`option`) and markup-hidden subtrees removed. `parse_page` builds it once and
hands it to every helper that means "the main content", so the word count, the
intro text, the cross-reference count and the query-coverage check cannot
disagree, and none of them has to mutate the soup the later extractors are
still reading. `_count_long_paragraphs` has used the non-mutating `find_parent`
approach since Cycle W and documented the hazard in its own docstring; its
three siblings decomposed instead, which is P13 — one rule with two
implementations, the correct one unused by the code that needed it.

**Why the mutation was invisible.** `parse_page` builds its result in a single
`ParsedPage(...)` expression, and Python evaluates keyword arguments left to
right. `h1_tags` and `headings_outline` are read before the first `decompose()`
call; `faq_blocks`, `blockquote_count`, `cross_reference_count` and
`query_coverage_weak` after it. On the identical page, moving the H1 from
`<main>` to `<header>` turned `query_coverage_weak` from True to False while
`h1_tags` stayed correct in both. That asymmetry was the signature.

**What counts as a chrome region.** `nav` and `aside` are chrome wherever
they sit: an in-article table of contents is navigation, and an in-article
`<aside>` is by definition tangential to the content around it. `header` and
`footer` are chrome only when **no sectioning element owns them** — HTML5
scopes those two to their nearest `article`, `section` or `main` ancestor, and
`<article><header><h1>Post Title</h1></header>` is what WordPress emits for
every post on a site. A blanket "is there a header ancestor?" test would
therefore have deleted each post's own title block, byline and date from its
word count and flagged its H1 as furniture — a false positive on the
commonest markup on the web, introduced by the fix for the opposite problem.
It is scoping, not an escape hatch: a footer widget wrapped in `<article>` is
still in the footer, because the rule looks at what owns the `header` or
`footer`, not at what the region contains.

**Headings and links say where they came from.** Each `headings_outline` entry
now carries `chrome: bool`, and `ParsedLink` carries `in_chrome: bool`
(defaulted, because the suite constructs it positionally). The flag is a
**label, not a deletion**: nav and footer headings remain in the outline and
chrome links remain in `page.links`, because an audit of heading structure
legitimately sees the whole document and the frontier needs nav links to find
the rest of the site. Consumers read the heading flag with `.get("chrome")` —
`headings_outline` is stored as an opaque JSON blob, so rows written before
this change, and the hand-built fixtures across the suite, do not carry the
key.

**Four symptoms, each measured against a control differing only in the one
element:**

| Was | Now |
|---|---|
| A footer `<h3>FAQ</h3>` on a page with no questions fired `FAQ_SCHEMA_MISSING` | The FAQ heading signal is content only |
| A footer `<h2>Where to find us</h2>` suppressed `CONVERSATIONAL_H2_MISSING` | The H2 signal is content only |
| A 152-word fees page carrying a `display:none` cookie banner, an `aria-hidden` mobile menu, a `<noscript>` block and a 34-option country `<select>` reported 455 words — 3.0x — so `THIN_CONTENT` was suppressed and eleven word-count gates fired against text that is not content | It reports 152 |
| One Facebook icon in a site-wide footer suppressed `EXTERNAL_CITATIONS_LOW` on every page, and four icons raised `ORPHAN_CLAIM_TECHNICAL`'s effective threshold from 3 orphan claims to 7 | Body links are body links |

The third and fourth rows compounded with the first: a footer FAQ kept its
heading (collected before the `decompose`) and lost its questions (collected
after), so the dashboard reported *"FAQ section with no FAQPage schema,
question_count: 0"* — a defect invented out of content that existed. A real
footer FAQ now fires on its true question count, and a footer FAQ heading with
no questions anywhere fires nothing.

**What `_is_hidden` can and cannot see.** Three signals only: the `hidden`
attribute, `aria-hidden="true"`, and `display:none` / `visibility:hidden` in an
**inline** `style`. A rule in a stylesheet is invisible to a static crawler, so
a class-based `display:none` still counts as content. That is a stated limit,
not a claim. Hidden subtrees are removed from the outside in, so a hidden
wrapper takes its children with it — but `aria-hidden` on a decorative span
inside a sentence, which is the commonest use of the attribute on the web,
costs that sentence only the span.

**A page whose every word is chrome.** Not in the approved spec; created by the
fix. A template that puts all its text inside `nav` / `header` / `footer` /
`aside` would score zero content words, and zero silences eleven word-count
gates while `THIN_CONTENT`'s own `0 < wc` guard suppresses the twelfth —
silence across a dozen checks, which is the failure this phase exists to
remove (P2/P9). Such a page is therefore counted **with** its chrome and the
shortfall is logged as `content_scope_empty` with both numbers. The wider
scope becomes that page's content scope, so the word count, the intro text and
the query-coverage check still agree with each other; a fallback that moved
only the word count would put the defect back in a new place. This cannot mask
the 152-word case, which has its content outside the chrome and so never
reaches the fallback.

**Deliberately not changed in this item.** Only the consumers whose defect was
measured were switched to the content scope. Heading-structure checks, the
statistics scan, `_has_numbered_steps`, `_count_vague_openers` and
`ANCHOR_TEXT_GENERIC` can all now ask, and none of them was shown to be wrong;
changing a scoring rule that nobody proved defective is a separate decision,
recorded in `TODO.md`. The `_BANNER_CLASSES` theme-injected-H1 heuristic stays
as it is — it keys on class names *inside* content, which a chrome flag does
not supersede.


### 4.42 A check that cannot see its subject reports a clean result (Phase 8 item 6, 2026-11-30)

The four entity-value checks — `ENTITY_VALUE_PLACEHOLDER`,
`ENTITY_HOURS_DEFAULT`, `ENTITY_FIELD_EMPTY`, `ENTITY_NAP_INCOMPLETE` — read one
page. The code that chose it reads as though it reads more:

```python
candidates = [p for p in pages if p.url.rstrip("/") == start_key]
if not candidates:
    candidates = [p for p in pages if any(True for _ in _entity_nodes(p))]
```

The second line can never run. The homepage is always in `pages`, so
`candidates` is always `[homepage]`, and the fallback that would have found the
node elsewhere is dead code that made the narrowing invisible to a reader.

Two ordinary layouts therefore produced no findings at all:

* **The markup sits on `/about`.** An `Organization` node with a placeholder
  description, an empty `telephone`, default hours and no address reported
  nothing. Moving the identical node onto the homepage fired all four codes.
* **The WordPress plus local-SEO layout**, which is worse. A tidy
  `Organization` on `/` and a broken `LocalBusiness` on `/contact`: the
  homepage qualifies as the candidate, so `/contact` is never opened.
  `SCHEMA_ORG_MISSING` cannot rescue it either, because the homepage does carry
  schema and that check is homepage-gated too.

Nothing on the dashboard distinguished either case from a site whose contact
details are correct. "No node here" and "the node is complete" rendered
identically, which is the shape this whole phase exists to remove (P31).

**What ships.** Every page whose entity nodes are the site's own is inspected,
the findings are merged, and one site-scoped row per code names the pages that
produced it. The row count does not change: these are site facts, and charging
them per page would multiply one settings error across the whole crawl (R5.1).
What changes is whether the subject is found at all.

* **The homepage is inspected whatever it carries**, including when it holds no
  entity node. The placeholder scan deliberately reads any node with those
  fields, `WebSite` included — livingsystems.ca leaks "site logo" through
  `WebSite.description`, which is what search engines read for the site entity.
* **An inner page earns its scan** by carrying the site's own entity node. That
  is what keeps a partners page from contributing a third party's gaps, and it
  keeps a theme-injected `WebSite` node on every inner page from becoming a
  finding source.
* **The scan order is the homepage, then by URL**, one entry per URL. The first
  page to produce a finding is the page the row points at, and a crawl's page
  order is not a promise.
* **An identical finding seen again records its page and nothing else.** The
  misconfigured node a theme prints into every footer is one settings error; on
  seven pages it is one row with one field entry and seven pages named.

**Ownership, and the line that was not crossed.** Attributing someone else's
node to the operator is a confident wrong answer, and unfixable besides, so the
rule that decides whose a node is got stricter only where the fix newly reaches:

| Where | Nodes | Rule |
|---|---|---|
| Homepage | one | It is ours, whatever host its `url` names. A lone homepage node pointing elsewhere is the site's own node carrying a wrong url, not a stranger's — and dropping it would lose every finding on a site whose `url` field is the very thing that is wrong. This is the shipped behaviour, kept. |
| Homepage | several | Only nodes identifying our host. |
| Inner page | any number | Only nodes identifying our host. A page profiling a single partner has exactly the shape of a lone unidentified node, and silence there is an incomplete answer where the alternative is a wrong one. |

A node identifies itself through `url` **or** `@id`. Reading only `url` would
have missed the most common real node there is: Yoast and RankMath identify the
site's own node as `https://site/#organization` and may carry no `url` at all.

**The cost of the stricter rule, stated.** An entity node on an inner page that
names no host anywhere is not attributed to the site, so a hand-written
`/about` node with neither `url` nor `@id` is still not inspected. That is a
false negative, chosen over the false positive of charging an operator for a
partner's missing address. A node that omits `url` is in any case already
reported by `ENTITY_NAP_INCOMPLETE` wherever it is inspected, since `url` is a
required identity field.

**Where to edit, on the screen.** Each row carries `pages` (up to
`TT_ENTITY_PAGES_LISTED`, default 20) and `pages_total`, and each field entry
carries the `page` it came from. All three are rendered: `pages` as "Found on",
and each field row as `Organization.telephone (on /contact/)`. A location
stored and never rendered is no disclosure at all (P25), and the evidence
builder reads `pages_total` as the declared total for `pages`, so a node on 25
pages says the pages it does not list exist (P2/P9).

**Whose placeholder, and whose address.** The three checks that ask whose node
it is are the ones whose finding only the owner can act on: a missing address,
an empty field, default hours. The placeholder scan does not ask, and reads
every schema object on a page it scans — a third party's `description: "tbd"`
included — because a placeholder in the operator's own markup is theirs to fix
whoever it describes. That is the same reason it reads `WebSite` nodes, and it
is a decision rather than an oversight.

**A page record with no URL costs one row's precision, not the pass.** The
entity checks are the last call in `check_cross_page`, with nothing between
them and the caller, so an `IndexError` on an empty page list would lose every
site-wide finding — the §4.40 failure this module exists to stop having. A row
whose contributing page carried no URL is charged to the crawl's start URL
instead.

**Also fixed here, carried from the item 3 QA gate.** The all-chrome fallback
added in §4.41 left one consumer reading the pre-fallback count.
`detect_content_not_in_text` ran before the content scope was built, so it
recomputed the narrow scope and was handed `0` on exactly the pages the
fallback rescues. A page with a 92-word footer, an `<h1>` in its `<header>` and
one image reported `word_count=92` and `content_not_in_text_reason =
"media_dominated"` together — a finding resting on a number the page does not
report. The scope is now built before its first consumer and passed in, which
also removes a duplicate `deepcopy` of the body. One page, one word count, for
every check that reads it.

### 4.43 A crawl that stopped early still says what it had seen (Phase 9 item 9.1, 2026-11-30)

`CrawlResult` carries 23 fields, and 16 of them are *disclosure* — this crawl's
account of its own coverage — rather than findings. `run_crawl` can leave by
three exits, and each one used to name its own subset of those fields; the rest
took the dataclass default.

For a disclosure field a default is not a blank. It is a confident zero:

| Field | Default | What a reader takes it to mean |
|---|---|---|
| `images_seen_total` = 0, `images_collected` = 0 | both 0 | the site has no images |
| `analysis_coverage` = `{}` | empty | nothing can say which checks were on |
| `scope_skipped` = 0 | 0 | *"0 when no scoping is active"* — its own docstring |

A crawl **cancelled** after two pages carrying two images reported
`images_seen_total=0`. The router persists these numbers onto the job and sets
its status to `cancelled`, so the figure reached the dashboard. The field's own
docstring forbids exactly this (P9, rule 6: *"every surface must say 'analysed
N of M' rather than implying full coverage"*), and the cancelled exit said so
itself, three lines above, for external links:

> Item 4.3: a cancelled crawl checked NO external links, so the honest pair is
> "checked 0 of N seen" — not 0 of 0, which would read as a site with no
> outbound links.

Item 4.3 applied that rule to external links at that exit and left the image
pair, `analysis_coverage` and `scope_skipped` defaulting. Nothing failed,
because no test asserted the cancelled path's disclosure.

**What ships.** One assembly point. `run_crawl` builds its result in a single
nested `_finish`, which names every field once, so an exit cannot omit one.
Three properties make it work:

1. **Counts are derived from the live collections, not from snapshot
   counters.** `images_seen_total=len(image_targets_seen)`,
   `scope_skipped=len(scope_skipped_urls)`,
   `external_links_seen_total=len(external_targets_seen)`. An exit taken
   part-way through therefore reports what had been seen by then.
2. **Every disclosure name is bound to a not-measured value before the first
   exit can be taken**, so the phases below overwrite rather than introduce
   them. The model is `orphan_detection`, which has always defaulted to a
   stated not-run value instead of to a clean result (P31).
3. **An exit overrides only what it knows better** — in practice only
   `cancelled` and `orphan_detection`.

`sitemap_coverage` is the case that shows why (1) is not a detail. Giving it a
not-measured starting value means choosing between two untruths: the dataclass
default says `declared: 0` — no sitemap at all — while a starting value of
`{declared: N, crawled: 0}` says the crawl reached none of the N declared URLs,
which is equally false once it has fetched two of them. Neither is a
measurement. So it is computed at the exit instead, by `_sitemap_coverage`,
from the pages fetched so far: a crawl cancelled after reaching two of three
declared URLs reports "crawled 2 of 3". One implementation, called once per
exit, so the normal path and the cancelled path cannot drift apart (P13) — the
normal path previously carried its own inline copy.

A cancelled crawl now reports "N seen, 0 checked", which is both true and
distinguishable from a site with nothing to check. It does not carry a separate
reason field: the job's own status is already `cancelled` and is persisted
beside these numbers.

**The third exit.** The early abort — taken when the start URL will not
normalise, before robots.txt, the sitemap or any page is looked at — is handled
by `_nothing_measured`, which states every field rather than relying on a
default. It is **not reachable through the HTTP API**, because
`_normalise_and_validate_target` returns 422 on an unusable URL first; it
exists for direct callers, which is the reason to name the fields there. A bool
has no third value, so `robots_txt_found=False` on that path still cannot say
"never looked"; the signal a caller has is `pages_crawled == 0`.

**Accepted limit.** `images_collected=0` on a cancelled crawl is
indistinguishable, from that field alone, from a crawl that collected none of
the images it saw. `images_measured` / `images_measurable` and the job status
separate the two, and adding a fourth image counter to remove the ambiguity
would cost more than it buys.

**Tests.** `tests/test_crawl_result_discloses_what_it_measured.py` (26 tests):
13 over the three exits, 13 over the field list and the completeness guard. The field list comes from reflection over the dataclass,
not a hand-written list, so a field added later is covered the day it is added
and must be classified as payload or disclosure before the suite passes. The
harness asserts each exit was actually reached, because every assertion about a
path is worthless if the path was not taken: an early draft of the scoped case
drained its queue and took the *normal* exit while appearing to test
cancellation.

**The guard is bidirectional, and it is written once (added 2026-11-30 after
two Phase 9 QA gates).** `_finish` already refused a keyword that is not a
`CrawlResult` field. The completeness check now also refuses to *omit* one. The
first gate found that the "unknown keyword" assert alone left the dangerous
direction open: add a 24th field, classify it in the test above, and an exit
that never names it would report it at its default while all sixteen tests
passed. Classifying a field is not the same as naming it.

The second gate found the first fix in the wrong place. It lived inside
`_finish`, but `_finish` is not the only construction site — `_nothing_measured`
builds a `CrawlResult` on the early-abort path without going anywhere near it,
so a 24th field still defaulted silently there. One rule with two
implementations is how the first fix missed half the problem (`LEARNINGS.md`
P13). The check is therefore a single module-level `_complete(fields)` that
**both** sites route through:

- `_nothing_measured` → `CrawlResult(**_complete(dict(...)))`
- `_finish` → `CrawlResult(**_complete(fields))`

`_complete` raises `AssertionError` explicitly rather than using the `assert`
statement, because `assert` is stripped under `python -O` and a completeness
guard that vanishes under an optimisation flag is not a guard. (Nothing in this
repo runs with `-O`; the explicit raise is so that staying true does not depend
on that.) Because every construction site calls it, the guard runs on every
crawl and the suite cannot go green with a field an exit path has forgotten.
Measured in the working tree of the commit that carries this paragraph:
adding a 24th field and classifying it fails **14 of the 26 cases pytest
collects** from the file, where the same mutation against the single-site guard
fails 11. The fourth gate (F8) corrected the sentence that followed: "the
three newly-caught ones" is a net figure, and stating it as a set of three
tests made it sound like a subset relation it is not. The real set difference,
re-derived by diffing the failing test IDs under both variants:

- **Four tests** are newly caught, all on the early-abort path the first fix
  could not reach: `TestACrawlThatNeverStartedSaysSo`'s three cases plus
  `TestTheHarnessReallyReachesEachPath::`
  `test_the_early_abort_path_returns_without_crawling`.
- **One test** fails under the single-site variant and not under the
  both-sites one:
  `TestEveryConstructionSiteIsGuarded::test_every_site_routes_through_the_completeness_guard`,
  which is doing its job — it exists to fail when a construction site bypasses
  the guard, so a variant where one does is exactly when it should.

So 14 = 11 + 4 - 1, and "three" is the arithmetic rather than a list of tests.
The numbers were right and the sentence around them implied the wrong set,
which is the same failure the third gate found six times. An earlier revision gave this as "14 of the file's 22 tests,
where the single-site guard failed 10". The 14 was right, but 22 was the count
at a later commit than the one the sentence named — at `49b3d84` the file held
21 — and the 10 was measured against a different test count again. Found by the
third Phase 9 QA gate (R2). The mutation is described here precisely enough to
re-run: add a field with a default to `CrawlResult`, add its name to
`_DISCLOSURE`, and run the file.

**A third construction site cannot bypass it quietly.**
`TestEveryConstructionSiteIsGuarded` walks the AST of every module under
`api/`, finds each call that constructs a `CrawlResult`, and asserts its fields
come through `_complete()`. It inspects the syntax tree rather than the source
text because a build site no test exercises is exactly the one behaviour cannot
see — and because the first version of this test was a per-line substring grep
that the third QA gate evaded three ways: a comment mentioning `_complete()`
satisfied it, an alias (`_FACTORY = CrawlResult`) was invisible to it, and a
correctly guarded call split across two lines failed it. All three were
replayed against the AST version: the first two are now caught, the third
passes. A separate test refuses every syntax that binds `CrawlResult` to a
second name — plain assignment, annotated assignment, a walrus, and
`import ... as` — which is the one evasion a call-site walk cannot see. The
first version checked `ast.Assign` alone, so the other three bound the class
and still passed; the third QA gate demonstrated all three (R1). Because no
module under `api/` aliases the class today, the real repo cannot tell a
complete walk from a narrow one, so each shape is also asserted directly
against a synthetic module.

Scope is every module under `api/`, not just `engine.py`. Today both sites are
in `engine.py`, but a result built in a router or a service would default its
disclosure fields just as quietly, and "both sites are in one file" is a fact
about today rather than a property of the design. `tests/` is excluded on
purpose: `tests/test_crawl_engine.py` builds a bare all-defaults `CrawlResult`
to assert that no surface renders a default as a measurement.

Three further tests exercise `_complete` directly — a missing field, an unknown
field, and a complete dict that must pass, so the first two cannot be satisfied
by any exception at all.

### 4.44 The preflight is one function, and the queue setup is deliberately not (Phase 9 item 9.4, 2026-11-30)

`run_crawl` was 1,715 lines. The first 200 of them were the preflight: robots
and sitemap discovery, the HTTP→HTTPS redirect check, www canonicalisation,
llms.txt, ai.txt, AI-bot access, and the missing-sitemap finding — every check
that happens once per job before the first page is fetched. That block is now
`_preflight()`, a module-level function returning a `Preflight` record, and
`run_crawl` is **1,544 lines as of commit `4b9089c`**. The figure has moved
four times since the extraction and is given here as a sequence, measured by
AST at each commit, because an explanation that merely arrives at the right
number is worth nothing to a reader trying to re-derive it:

| Commit | `run_crawl` | Why |
|---|---|---|
| `a2a5065` | 1,535 | the extraction itself |
| `f74795a` | 1,548 | +13, the first completeness guard, written inside `_finish` |
| `49b3d84` | 1,538 | −10, the same check hoisted into a module-level `_complete` that lives *outside* `run_crawl` |
| `4b9089c` | 1,544 | +6, the message shim's comment, left in place to explain why deleting it changes no behaviour |

(Documentation-only commits — `fead42c`, `bf086e6`, `e236ec4` — do not move it,
and are omitted rather than listed as unchanged rows.)

An earlier version of this paragraph said "1,535 plus the three the guard added
inside `_finish`". There was never a 1,535 + 3; that arithmetic was invented to
justify a number taken from a later measurement, and the third QA gate caught
it. This is the fourth wrong figure for this one function, which is why it is
now stated per commit.

**Why this seam and not the one below it.** The choice was measured, not
estimated, and the measurement is a committed script —
`tests/tools/measure_seams.py` — so a reader can re-derive every figure below
instead of trusting it. It takes the pre-extraction file from git (`0136348^`)
and the current one from the working tree, and runs with no arguments:

    ./venv/bin/python tests/tools/measure_seams.py

Three earlier revisions of this section published integers without the rule
that produced them, and each was corrected by a later gate. The script exists
so that cannot happen a fourth time, and
`tests/test_seam_figures_match_the_spec.py` asserts that the table below still
equals the script's output — so the figures drift into a red test rather than
into a reader's hands. When `engine.py` changes above seam B's cut they will
move, and that test is the reminder to re-measure.

| Seam | Region | Crossing | Read by `_finish` | Written below | Handover-safe |
|---|---|---|---|---|---|
| A — preflight and discovery | 631–831, pre-extraction file | 14 | 8 | 4 | **10** |
| B — queue and budget setup | 991–1159, `engine.py` as it stands | 26 | 10 | 23 | **3** |

**The rule these numbers come from**, because without it they are not
reproducible:

- A name **crosses** a seam when its *first* binding in `run_crawl`'s own scope
  falls inside the region, and some statement below the region reads it. "Own
  scope" excludes bindings made inside nested definitions, which are a
  different scope and not the caller's to hand over. Comprehension targets and
  module-level constants are excluded. Reads below the region count wherever
  they occur, including inside a nested definition, because a closure reading a
  name is a real dependency. That last clause is live for seam A, where both
  `_in_scope` and `_finish` sit below the cut, and all but inert for seam B,
  where `_in_scope` (991–992) sits above the cut and `_finish` (1079–1131)
  begins above it and overruns it by four lines. Calling both "above" the cut
  was a contradiction two sentences later, caught by the fourth gate (F6):
  `_finish` straddles. The clause is still all but inert for seam B, because
  the four lines below the cut contain no read that is not also made above it.
  An earlier revision carried the clause without saying so at all, which made
  it read as load-bearing for both seams.
- **Read by `_finish`** counts reads anywhere in `_finish`'s body, independent
  of the cut, which is why that column means the same thing for both seams.
- A crossing name is **handover-safe** when nothing below the region writes it:
  not rebound, not mutated through `append`/`extend`/`add`/`update`/
  `setdefault`/`pop`/`clear`, and not assigned through a subscript. Only a
  handover-safe name can be returned in a record; the rest have to stay in the
  caller's scope, because the code below the cut keeps writing them.

**The crossing and `_finish` integers move with the cut, and earlier
measurements said so differently.** Published figures for seam B have been 26
and 28 crossing, and 10, 11 and 12 read by `_finish`, depending on where the
boundary falls by a statement or two and on whether comprehension targets
count. A previous revision claimed the "twelve" was stable under every
combination tried; under the rule above it is **10**, so that stability claim
was wrong and is withdrawn.

The fourth gate (F3) corrected the explanation that followed it. An earlier
revision said `images_measured` and `images_measurable` are "bound below this
cut", which is wrong in both directions: they are bound at 1105–1106 and read
at 1148–1149, so both the binding and the read sit *inside* the published
991–1159 region and neither name crosses it at all. Measured with the script,
varying only the region's end:

| Region | Crossing | of which `images_measur*` |
|---|---|---|
| 991–1105 | 24 | `images_measured` |
| 991–1106 | 25 | both |
| 991–1147 | 28 | both |
| 991–1148 | 27 | `images_measurable` |
| 991–1159 (published) | 26 | neither |

So the pair crosses only for a region ending between 1106 and 1147, and that
band is where the historical "28 crossing" figure came from. The published cut
is past the read, which is why the count settles at 26.

Every line number in seam B's row and in the table above is an offset into
`engine.py` as it stands, so a change ABOVE the cut moves all of them without
changing a single fact they state. §4.52 added 32 lines above it and did exactly
that; the figures were re-measured, not recomputed by arithmetic, and came back
identical. That this is the second batch to re-anchor them is
recorded in `TODO.md` as adjacent: the apparatus should key off markers in the
source rather than absolute lines.

**The handover-safe column is what actually decided it, and it is not close.**
Of seam A's 14 crossing values, 10 are never written below the cut, so a record
can carry them across the boundary — which is exactly what `Preflight` is. Of
seam B's 26, only 3 are: `_IMAGE_URL_CAP_PER_JOB` (a local read once from the
environment), `scope_urls` and `variant_tracker`. The other 23 are the queue,
the visited set, the depth map and the disclosure accumulators, every one of
them still being written by the page loop below the cut. A `QueueState` record
could not hand those over; `run_crawl` would have to keep mutating the
returned object, which is a shared-mutable-state seam rather than a function
boundary.

An earlier revision of this section said seam A was worth extracting "because
none of its crossing values is disclosure state". That is false: 8 of the 14
are read by `_finish`, and five of those eight (`_robots_found`,
`_robots_rules`, `_sitemap_found`, `_sitemap_url_found`, `_sitemap_url_count`)
are disclosure fields. The third QA gate caught it (R6). What distinguishes the
two seams is not whether disclosure state crosses — it crosses both — but
whether the crossing values are *finished* at the boundary. Seam A's are: they
are computed once, before the first page is fetched, and only read afterwards.
Seam B's are not.

**What the Preflight record actually carries.** Of seam A's 10 handover-safe
names, 8 became `Preflight` fields. `host` was dead (below) and
`hsts_checked_hosts` belongs to the crawl rather than the preflight, so it is
created next to its first use. `Preflight`'s other two fields, `crawl_delay_s`
and `issues`, are computed inside `_preflight` rather than inherited from the
old block. That accounting is checkable against the dataclass, which is the
point of stating it.

Seam A was extracted. **Seam B was not, and should not be.** The Phase 9 spec
rated it "pure initialisation, no output state, no risk"; the measurement
contradicts all three. Under the rule and cut stated above, the ten values
`_finish` reads are `all_images`, `broken_link_sources`, `external_checked`,
`external_dropped_job_cap`, `external_dropped_page_cap`,
`external_targets_seen`, `image_targets_seen`, `orphan_detection`,
`scope_skipped_urls` and `skip_reasons`. Drawing the region to include the
image-budget initialisation adds `images_measured` and `images_measurable`,
which is where the figure of twelve came from.

(Three earlier drafts of this list were wrong in different ways, each caught by
a later gate. The first named `truncated_by_max_pages`, which crosses the seam
but which `_finish` does not read, and omitted `broken_link_sources`,
`images_measured` and `images_measurable`, which it does — Phase 9 QA gate, Q8.
The second asserted the count of twelve was stable under every cut; it is not.
The third paired seam B's pre-extraction line range with counts taken from the
current file, and stated seam A's `_finish` column as 0 when it is 8 — gate 3,
R6. The figures are now produced by a script that is committed beside them.)
A function boundary there would put distance between where the disclosure
accumulators are created and where they are reported, which is what item 9.1
had just finished removing. The extraction's one likely failure mode is
dropping a disclosure field, and that is P2/P9 — the defect class this phase
exists to close.

Across the whole region there is no cut point that is naturally cheap. An
earlier revision asserted a monotonically rising "cost curve", which the fourth
gate rejected (F6) as naming a quantity this section never defines and never
measured — the script reports four counts per cut, not a cost. What is measured
is the table above: the crossing count moves between 24 and 28 as the boundary
moves by fifty lines, and the handover-safe share never approaches seam A's.
Seam A is worth its 14 crossing values because 10 of them are finished at the
boundary; seam B is not worth its 26 because only 3 are. That is the whole
argument, and it rests on the two ratios rather than on a curve.

**Two corrections to the spec's reasoning, recorded because they were wrong in
print.** The spec expected seam A to let the early-abort path report what
discovery had found. It cannot, and does not need to: that path fires when
`normalise_url` rejects the target URL, before any network call, so nothing has
been discovered and `_nothing_measured` saying so is the correct answer. And
the spec counted seam A's crossing values at "seven loose locals"; the measured
figure is fourteen, of which four — `all_pages`, `all_issues`,
`favicon_emitted`, `hsts_checked_hosts` — were only initialised inside the
block because that is where the code sat. They now belong to the crawl, created
next to their first use, and `_preflight` returns its findings rather than
appending to a list the caller also owns.

**A dead binding the work surfaced.** `host` was computed in the www
canonicalisation check and read nowhere afterwards: every later use of the name
is inside `_check_one_unguarded`, which rebinds it per external target
(`host = _host_of(ext["target_url"])`). The outer binding had been dead since
before the seam existed. It is not a field of `Preflight`. A mutation test
found it — returning `host=""` changed no output at all — which is the whole
argument for mutation-testing an equivalence net.

**Acceptance, and how it was proved.** `tests/test_preflight_extraction_changed_nothing.py`
crawls the fixture site and compares the resulting `CrawlResult` field-for-field
against `tests/fixtures/crawl_result_before_seam_a.json` — values generated by
running the *pre-extraction* `engine.py` against the same fixture, so the
comparison is against real prior output rather than against the new code's own
behaviour. The field list comes from `dataclasses.fields`, so a twenty-fourth
field is compared the day it is added. Three further tests keep the comparison
from going hollow: the golden's keys must match `CrawlResult`'s fields, the
fixture crawl must actually have measured something (≥3 pages, non-empty issues,
a sitemap read, images seen), and at least one of the preflight's own site-root
findings must be present. Four mutations were applied; three were caught and the
fourth is the dead `host` described above.


### 4.45 The robots.txt rules shown to the reader are directives only (Phase 9 gate D4, 2026-11-30)

`_preflight` reports the site's robots.txt back to the dashboard as
`robots_rules`, a list of lines. Comments and blank lines are filtered out,
because a comment presented as a directive is a statement about the user's site
that is not true — the reader would see `# Added by Yoast SEO` listed among the
rules governing their crawl.

**A leading UTF-8 BOM defeats the obvious filter.** `U+FEFF` is a format
character, not whitespace, so `"\ufeff# comment".strip()` returns the BOM and
the `#` is no longer the first character: the comment is kept and shown as a
directive. A BOM is legal in robots.txt and some generators emit one. The
filter therefore strips a leading BOM from the file before splitting it, which
also prevents the BOM surviving inside a genuine first directive and rendering
as a stray glyph in front of it.

The llms.txt check a hundred lines earlier in the same function already did
this, with a comment naming the generators that emit one. The robots filter
performed the identical `#` test without it — the same rule applied in one
place and not its sibling, which is `LEARNINGS.md` P5.

**Tests.** `tests/test_robots_rules_are_rules.py` (11 tests) calls `_preflight`
directly — possible only because item 9.4 made it a module-level function; the
filter had no test for as long as it was unreachable without running a whole
crawl. The fixture carries a comment, an indented comment, a bare `#`, blank
and whitespace-only lines, a directive with trailing whitespace, one with a
leading tab, a 335-character directive, a directive with no colon at all, the
same directive twice, and a directive with a trailing comment, because each
universal-property assertion ("no kept line is a comment") is also true of an
empty list. Every such test asserts a non-empty result first.

Nine mutations are recorded as caught: deleting the filter, dropping either
half of its condition, `strip()` to `lstrip()`, a silent `stripped[:200]`
truncation, removing the BOM strip, deduplicating the kept lines, filtering out
lines with no `":"`, and a `stripped[:300]` truncation. The last three were
named by the second QA gate as surviving, and an earlier revision of this
section claimed the crawl-delay test closed them; it did not, and nothing else
did either — the fixture had no duplicate directive, no colon-less line, and a
directive of 253 characters that a 300-character cut leaves untouched. Found by
the third Phase 9 QA gate (R4). Each of the three now has a fixture line and,
for the first two, a named test that says in its failure message what the
reader would have lost.

**The divergence this section recorded is closed.** `api/routers/crawl.py`
filtered the same list again with its own implementation and truncated it to
ten directives, so a site with forty rules showed all forty after a crawl and
ten after a rescan. The product decision that paragraph was waiting on was
taken on 2026-12-01 — show all — and the cap is gone. Section 4.49 records it,
including the part this paragraph had not noticed: the panel labels the list
with its own length, so the dashboard was not truncating a list, it was
stating a false count.

### 4.46 A robots.txt with a UTF-8 BOM is obeyed, and a comment does not end a group (2026-11-30)

Section 4.45 fixed a BOM defect in what the dashboard *shows*. This one is the
same root cause in what the crawler *does*, in a different file, and it is the
more serious of the two: it made the crawler disregard a site owner's stated
wishes.

**The defect.** `api/crawler/robots.py:_parse_robots()` reads each directive
with `field, _, value = stripped.partition(":")`. A leading UTF-8 BOM survives
`.strip()` — `U+FEFF` is a format character, not whitespace — so on the first
line the field name parses as `\ufeffuser-agent` and matches nothing.
`RobotFileParser` never sees a `User-agent` line, builds no group, and
`can_fetch()` then returns True for every path. Measured 2026-11-30 with
`CRAWLER_AGENT = NonprofitCrawler`:

| robots.txt | `/wp-admin/` blocked | crawl-delay | sitemaps |
|---|---|---|---|
| `User-agent: *`, `Disallow: /wp-admin/`, `Crawl-delay: 2`, `Sitemap: …` | yes | 2.0 | 1 |
| byte-identical, with a leading BOM | **no** | **None** | 1 |

Two outward-facing consequences. We fetched pages the site disallowed, while
reporting that robots.txt had been checked — checked, and found empty. And we
ignored the requested `Crawl-delay`, so we hit the site faster than it asked.
`Sitemap:` kept working because it is read regardless of group, which is why
the failure was invisible in the one field a reader was most likely to notice.

**A second defect in the same function.** The manual second pass — needed
because `RobotFileParser` does not expose `Crawl-delay` or `Sitemap` — cleared
its group state on any blank *or comment* line, and `Crawl-delay` is only read
while that state is set. So this ordinary file lost its delay:

```
User-agent: *
Disallow: /wp-admin/
# Please crawl gently
Crawl-delay: 10
```

A comment is not a record separator: only a `User-agent` line starts a new
group, in both the original robots.txt convention and Google's current
specification. The fix skips comments without touching the group state.

**The example above had a blank line in it until the fourth gate (F4).** With
one, it still parses to `crawl_delay=None` after this fix, because a blank line
*is* treated as a separator and that is deliberately unchanged — so the file
printed as the demonstration of the fix did not demonstrate it. Measured
2026-11-30: as printed, `None`; with the blank line removed, `10.0`.

That is worth stating rather than quietly correcting, because it is the real
remaining limitation and the shape a site owner is most likely to write:

```
User-agent: *
Disallow: /wp-admin/

# Please crawl gently
Crawl-delay: 10
```

This file's delay is still not read. The group ended at the blank line, so
`Crawl-delay: 10` belongs to no agent. Under the 1994 convention that is
correct and under Google's current specification it is not;
`test_a_blank_line_still_ends_the_group` pins the current reading so that
changing it is a decision somebody makes on purpose.

What §4.46 did not say, and §4.47's measurement showed, is that the decision is
not merely conservative — it is inconsistent with the parser beside it.
Measured 2026-11-30 on `User-agent: GPTBot / Disallow: /a / <blank> /
Disallow: /b / Crawl-delay: 7`: `RobotFileParser` blocks `/b` for GPTBot, so
the Disallow survives the blank line, while the manual pass in the same
function discards the Crawl-delay because of it. One file, two readings, one
politeness contract honoured and one dropped. Changing it is still a behaviour
decision and still out of scope for a gate finding, but it is carried in
`TODO.md` as an inconsistency rather than as a convention choice.

**The blank-line case is deliberately unchanged.** The 1994 convention
separated records with blank lines, and treating one as a separator is the
conservative reading; Google's specification ignores them. Changing that is a
behaviour choice rather than a defect, so it is out of scope and
`test_a_blank_line_still_ends_the_group` pins the current reading — a test that
exists to fail when somebody makes that choice, so it is made deliberately.

**Where the strip goes, and why not a replace.** Once, at the top of
`_parse_robots`, before either pass: `text = text.lstrip("\ufeff")`. A BOM is
only a BOM as the first bytes of a file. A `U+FEFF` anywhere else is a
zero-width no-break space the author put there on purpose, so
`text.replace("\ufeff", "")` would pass the three obvious tests and silently
corrupt a rule. That is the acceptance criterion the mutation gate exists for,
and it is the shape a careless fix would take.

**The third site — and the claim that there were only three, which was
false.** `api/routers/crawl.py`, the single-page rescan path, filters the same
text with its own copy of the display rule and also had no BOM strip, so a
BOM'd comment was shown there as one of the site's directives. This revision
fixed it and then said that with `_preflight` (§4.45) and `_parse_robots`, "that
is all three places this rule is applied — P5, fix the class rather than the
instance".

There was a fourth. `api/services/ai_readiness.py` reads the same
`RobotsData.raw_text` through two line walkers of its own and kept parsing it
unstripped, so a BOM'd robots.txt still disarmed every AI-bot check. The fourth
Phase 9 QA gate found it. §4.47 records the defect, why enumerating consumers
by hand failed twice in a row, and the invariant that replaced the enumeration.

An earlier revision of the micro-spec for this work claimed the rescan filter
also lacked `.strip()`, so an indented comment would leak there too. That was
false — the loop does `line = line.strip()` before testing for `#`, and
measurement confirmed an indented comment is correctly skipped. The claim was
written from memory of the `_preflight` defect rather than from the code, and
it survived into an approved spec. It is recorded because the pattern matters
more than the detail: a sibling defect inferred from a family resemblance still
has to be measured before it is written down.

**Tests.** `tests/test_robots_bom_and_groups.py` (15 tests) at that revision. Criteria 1–3
assert the BOM'd file blocks the same paths, keeps the same delay and yields
the same sitemaps as the byte-identical clean file, with the clean fixture
asserted to block something first — otherwise "same blocked set" is satisfied
by two empty lists. Criterion 5 is the adversarial case above. Criteria 7–8
cover the comment fix and its opposite risk: never resetting the group, so
another agent's `Crawl-delay: 99` leaks into ours. Criterion 6 drives the real
`/scan-page` endpoint with a mocked robots.txt rather than re-implementing the
filter, because a test that copies the loop asserts only that the copy agrees
with itself.

Five mutations were measured as caught **at commit `1784070`**, the revision
this section describes: removing the strip from `_parse_robots` (3 red),
restoring the comment-as-separator behaviour (2 red), removing the strip from
the rescan path (1 red), `replace` instead of `lstrip` (1 red, the adversarial
criterion), and `lstrip("\ufeffU")` — a plausible typo that eats the `U` of
`User-agent` (7 red).

One of those five no longer exists: mutation three, whose site §4.47 deleted
from `api/routers/crawl.py` — that file now contains no `U+FEFF` at all.
Mutations four and five are still writable, and §4.47's table measures both:
mutation five is **M8** (18 red) and mutation four is **M11**, the parse-site
substitution, 2 red. Mutation four is not M7 and not M10. All three redden two
tests and no two of them redden the same pair; §4.47 lists the pairs. The
adversarial criterion named above, `test_a_non_leading_feff_is_not_stripped`,
is red under M11 and green under both of the others, which is the check that
settles the attribution. What changed
between the revisions is the count, not the expressibility: the test file grew
from 15 tests to 31 and the primitive became `removeprefix`. This paragraph is
kept because it is the evidence for the fix as it was reviewed, not a current
measurement.

**Closed on 2026-12-01.** The rescan path truncated the rule list to ten with
nothing saying how many were dropped, so a site with forty directives showed
forty after a crawl and ten after a rescan (P13 plus P2/P9). The product
decision was taken on 2026-12-01 — show all — and `robots_rules[:10]` is
deleted. Section 4.49 records the change, including the count label this
paragraph did not mention; the remaining P13 item is the extraction of the
shared filter, carried in `TODO.md`.

This paragraph is the reason section 4.49 exists as a correction rather than an
addition. The fold rewrote the identical paragraph in section 4.45 and missed
this copy, so for the length of one commit the canonical master stated both
that the cap was gone and that it was live — the same stale-status defect
(P6) that the commit was written to remove, in the document that records the
rule against it. Found by the QA gate, not by the fold.

A second adjacent, found while folding this spec: the three `# Spec:
docs/pending/...` markers this change adds to the source cite a file the
completion step deletes, as 75 of the 87 pending specs cited across 225 files
already do. That is how the repo uses the marker — provenance, not a live
pointer — so the three were left in that form and the class is recorded in
`TODO.md` rather than changed here. The two citations in this batch that were
live pointers were repointed at this section.


### 4.47 The BOM rule belongs to the type, not to each reader (2026-11-30)

§4.45 and §4.46 stripped a BOM at each place that read `RobotsData.raw_text`,
and §4.46 stated that those were every such place. The fourth Phase 9 QA gate
found another. This section records where the invariant now lives and what
measures it. Why two rounds of counting consumers by hand came up short both
times is in `docs/cycles/2026-11-30_robots-bom-enumeration.md`, which is a
cycle record and not part of this specification.

**The defect.** `api/services/ai_readiness.py` reads `RobotsData.raw_text`
through two walkers of its own, `_extract_all_agents` (line 109) and
`_extract_disallowed_paths` (line 130). Both test
`line.lower().startswith("user-agent:")` after `.strip()`, which does not
remove `U+FEFF`, so a BOM on the first line loses the file's first group.
`fetch_robots` stored `response.text` unmodified and `_parse_robots` stripped
only its own local copy, so nothing upstream protected this reader. Measured
2026-11-30 with `check_ai_bot_access`:

| robots.txt | reported |
|---|---|
| `User-agent: *`, `Disallow: /` | `AI_BOT_BLANKET_DISALLOW` |
| byte-identical, with a leading BOM | `AI_BOT_NO_AI_DIRECTIVES`, `AI_BOT_TABLE_STALE` |
| `User-agent: GPTBot`, `Disallow: /` | `AI_BOT_TRAINING_DISALLOWED` |
| byte-identical, with a leading BOM | `AI_BOT_NO_AI_DIRECTIVES`, `AI_BOT_TABLE_STALE` |

Both directions are wrong on the dashboard at once. The site's actual state —
every AI bot disallowed — disappears, and in its place the reader is told the
site publishes no AI directives at all: the most severe state reported as the
most benign. The extra `AI_BOT_TABLE_STALE` is a second-order effect rather
than a BOM symptom: `check_ai_bot_access` returns early on a blanket disallow,
so losing that branch lets the roster-freshness check downstream run and append
its own warning. The gate reported the first row; the spurious second code was
found while reproducing it.

**The fix.** `RobotsData.__init__` now removes a leading
BOM, so `raw_text` is BOM-free for every reader by construction, present and
future, and the class docstring states that as the field's contract. The two
consumer-level strips added in §4.45 and §4.46 are removed: they could no
longer fire, and a strip that cannot fire says stripping is the reader's job,
which is precisely the belief that let the fourth consumer survive.
`_parse_robots` keeps its own strip, because it is reachable directly with
arbitrary text and so inherits nothing.

**`removeprefix`, not `lstrip`.** Both strips changed primitive. `lstrip` takes
a character *set*, so it removes a run of BOMs — a second `U+FEFF` is content,
by the same argument that protects an interior one — and it admits the typo
`lstrip("\ufeffU")`, which eats the `U` of `User-agent` and which §4.46
recorded as mutation M5 only because a test caught it. `removeprefix` takes a
string, so neither failure is expressible. A mutation that a primitive makes
impossible is worth more than a mutation a test catches.

**Tests.** `tests/test_robots_bom_and_groups.py` (32 tests), 16 of them in
three new classes. `TestTheAiReadinessChecksSeeThroughABom` asserts the clean fixture
produces the specific expected code before comparing it with the BOM'd one, so
"the two agree" cannot be satisfied by two equally wrong sets.
`TestTheBomRuleLivesInOnePlace` covers the constructor contract (one BOM, not a
run; an interior `U+FEFF` kept; `None` stays `None`), the same thing end to end
through `fetch_robots`, and two guards against the failure that caused this
section:

- `test_the_consumer_list_is_complete` walks `api/` by AST for *attribute*
  reads of `.raw_text` and compares the set of modules against a recorded list,
  so a fifth consumer written the ordinary way cannot appear without a red test
  naming it. The walk sees `ast.Attribute` and nothing else, so
  `getattr(data, "raw_text")`, `vars(data)["raw_text"]` and
  `data.__dict__["raw_text"]` are invisible to it. Those reads are still
  BOM-free, because the invariant is held at construction rather than by this
  list — which is the reason for moving it there. The list is a notification
  that a new reader exists, not the thing that makes a new reader safe.
- `test_the_walk_cannot_see_indirect_reads` pins that limit as a fact rather
  than a caveat: an ordinary attribute read is seen, and `getattr`, `vars`,
  `__dict__` and `operator.attrgetter` access are not. It calls
  `_reads_raw_text`, the same predicate the walk itself uses, which is what
  makes it a pin — the first version re-implemented the predicate inline, so
  widening the walk left the test green and it checked only its own copy
  (P13, and a shape `LEARNINGS.md` had already recorded). Verified by
  widening the predicate in an archive copy: the test now goes red.
  The tenth QA gate found the overstated version of this claim still live in
  two further files after it had been corrected here and in `PLAN-V4.0.md`.
  `git grep` finds every copy of such a claim in one command; reading for them
  found two of four, twice.
- `test_no_consumer_re_implements_the_strip` fails if any consumer mentions
  `raw_text` and `ufeff` on the same line — one rule, one place.

**Published test counts are measured.** Every claim in this document of the
form `` `tests/<file>.py` ... N tests `` — parenthesised or after a dash — is
checked against `pytest --collect-only` by
`tests/test_spec_test_counts_are_real.py` (22 tests). That file's own count is
self-referential and rises by one with every count claim added to this
document, because the check is parametrized over the claims it finds: adding a
`(N tests)` anywhere here turns the count published for this file red too. That
is a feature — a new claim cannot be added without the editor noticing this
paragraph — but it is worth knowing before reading the failure as unrelated
drift. A claim about an earlier
revision must say "at that revision"; which claims may do so is recorded in the
test by `(file, count)` pair, so the marker cannot be moved onto a live claim.
The rule covers test counts in that form and nothing else: this document also
publishes "N cases" and "N red" figures that no test reads. What the check
found already wrong when it was first run is in the cycle record.

Recorded consumers at this revision: `api/crawler/engine.py`,
`api/crawler/robots.py`, `api/routers/crawl.py`, `api/routers/utility.py`,
`api/services/ai_readiness.py`.

A third class, pinned: `TestTheThreeParsersDisagreeAboutBlankLines` records
that the three robots.txt parsers do not agree, which §4.46 implied they did.

**Mutations, measured 2026-11-30 and re-runnable.** These six are the only
claims in this section no test can check, because checking them means breaking
the code deliberately, so they are produced by a committed script —
`./venv/bin/python tests/tools/mutate_robots_bom.py` — which compares what it
measures against the figures below and restores the file byte-identical.

| Mutation | Tests red |
|---|---|
| M6 — the `__init__` invariant removed, `_parse_robots` left intact | 8 |
| M7 — `lstrip` instead of `removeprefix`, both sites | 2 |
| M8 — `lstrip("\ufeffU")`, the typo that eats the `U` of `User-agent` | 18 |
| M9 — `strip()`, the wrong primitive entirely | 11 |
| M10 — `replace` at the constructor site alone | 2 |
| M11 — `replace` at the parse site alone (§4.46's mutation four) | 2 |

The first is the one that matters: removing the invariant while leaving the
parser's own strip in place is exactly the state §4.46 shipped, and it now
fails eight tests instead of none.

**Three rows show 2 and they are three different mutations.** M7, M10 and M11
each redden two tests, at three sites, in three different pairs:

| | Red tests |
|---|---|
| M7 — `lstrip`, both sites | `a_second_leading_u_feff_is_kept_as_content`, `only_one_bom_is_taken_at_the_front` |
| M10 — `replace`, constructor | `the_constructor_leaves_an_interior_u_feff_alone`, `only_one_bom_is_taken_at_the_front` |
| M11 — `replace`, parse site | `a_non_leading_feff_is_not_stripped`, `a_second_leading_u_feff_is_kept_as_content` |

No two of them share both tests. §4.46 cited its mutation four as M7's row and
then as M10's, each time because the count matched; it is M11, and the
adversarial criterion §4.46 names — `a_non_leading_feff_is_not_stripped` — is
red only there. The harness therefore records a red *set* for each of these
three and fails if any two mutations redden the same tests, because a count is
not an identity.

`tests/test_mutation_table_matches_the_harness.py` (12 tests) checks this table
against that list: every published row is a mutation the script runs, every
mutation the script runs has a row, the counts agree, and any mutation sharing
a count with another must record a red set. Both conditions that allowed the
misattribution are now red by default — M11 had no row at all to be cited, and
M7 recorded no set that would have distinguished it. What this test does *not*
check is §4.46's prose: a sentence naming the wrong row is still only caught by
a reader. The attribution is given above as a measurement
(`a_non_leading_feff_is_not_stripped` is red under M11 alone) so that a reader
has something to run.

M7's count of 2 is small because only two tests distinguish a run of BOMs from
a single one, which is the whole behavioural difference between `lstrip` and
`removeprefix`. (This sentence said "the second" until the ninth gate noted
that the three-row paragraph above had left it without an antecedent.)

The script asserts each pattern is present before mutating it, and builds the
six-character text `\ufeff` from `chr(92)` rather than writing it. Both are
defences against a silent no-op reading as a test gap; the failure that
prompted them is in `LEARNINGS.md` (fix log, 2026-11-30) and the cycle
record.

**Not resolved here.** `ai_readiness.py` still parses robots.txt itself rather
than using the parsed `RobotsData`, so a fifth divergence between the three
implementations remains possible — this fix removes one shared input defect,
not the duplication that let it reach four places. Carried in `TODO.md`.

### 4.48 The report generators are a list of sections (Phase 9 item 9.3, 2026-12-01)

`generate_pdf_report` was 623 lines and `generate_excel_report` was 517: 1,140
lines in two functions, the last item of Phase 9 and the whole of B5. Both are
now orchestrators over one function per section, and **no behaviour changed** —
that was the acceptance criterion the item was specified against, not a
by-product of it.

| | Before | After | Largest function |
|---|---|---|---|
| `excel_generator.py` | 526 lines, one 517-line function | 638 lines, 11 module functions | `_sheet_summary`, 91 |
| `report_generator.py` | 1,732 lines, `generate_pdf_report` 623 | 1,806 lines, 27 module functions | `_render_caveats_section`, 184 |

Every line figure in the table is `wc -l`. The first draft published 639 and
1,807 for the after column, which is `len(src.split("\n"))` -- one higher on a
file that ends in a newline, as both of these do. Two rulers in one before/after
comparison inflate the growth by a line each; gate 14 rejected the batch over
it.

`generate_excel_report` is 40 lines and 15 statements; `generate_pdf_report` is
89 lines and 22. Both files grew, by roughly the size of the docstrings and
signatures the split added. Line count was never the point: the two functions
were each a single scope in which every section's locals were visible to every
other section, which is how a variable leaked out of the checklist loop and
rendered the wrong issue's evidence in the detailed-issues section (§4.21).

**The PDF extraction moved no code.** Each of the nine remaining inline
sections sat at one indentation level inside the function, so each became a
module function with its body copied line for line and not re-indented. One
name had to change: the body reads `_all_issues`, so the parameter is called
`_all_issues` rather than `all_issues`. Nothing else differs, which is why the
equivalence check below could be total rather than representative.

**Three ways the output was checked, because "the tests pass" was not enough.**

1. `tests/test_report_output_survives_refactor.py` (13 tests) pinned the
   rendered text of 14 PDF pages and 9 worksheets to a golden snapshot BEFORE
   a line was moved. It opens 9 of the report's 16 chapters plus the 5
   per-category chapters of the detailed-issues section. The 7 it does not
   open are named in `_UNREACHED_CHAPTERS` with the test that covers each, and
   that mapping is **derived, not written**: the test renders the fixture,
   subtracts the chapters it opened from the full chapter list, and fails if
   the mapping and the measurement disagree either way. The first draft of this
   paragraph claimed the file "names the ones it does not" while two unreached
   chapters -- Off-Site Authority and WordPress Configuration -- went unnamed
   in its docstring. Gate 14 found it. A prose list of what code does not do is
   E7.4 one level up: absence presented as a measurement.

   **Then gate 15 found the replacement half-measured.** The mapping's keys are
   derived; its values -- the file covering each unreached chapter -- were typed
   by hand and read by nothing, and one was false: Core Web Vitals pointed at
   `tests/test_performance_report.py`, which contains no occurrence of "vital".
   Replacing a prose list with a dict is not the same as measuring it. The
   values are now checked too, for the one thing a file can cheaply prove: the
   named file exists and mentions either the chapter or its renderer. That is
   deliberately weak -- a mention is not an assertion -- and the test says so
   rather than letting the reader infer coverage from the check's existence.
2. An old-versus-new probe compared the pre-refactor module, loaded from a
   backup copy, against the live one. For the workbook, **all 23 entries of
   the xlsx zip were byte-identical** under a fixture reaching all 15 sheets.
   For the PDF, the extracted text of every page matched across six fixtures —
   24, 21, 22, 23, 22 and 4 pages — with only the generation date and the job
   id normalised away.
3. Mutation probes against the two new test files: five mutations of the
   workbook and seven of the report, each with a distinct red set, each
   asserting its pattern was present before changing anything and verifying
   the module was restored byte-identically afterwards.

**What a per-section split can break without changing any section.** Both new
test files exist for the two properties the golden snapshot cannot see:

- **Order is the call order.** openpyxl appends each `create_sheet` and fpdf
  appends each page, so the sequence of calls *is* the order of tabs and
  chapters. Both files record the expected order and assert the call list by
  AST, so a reorder is diagnosed and not merely detected. The PDF's list
  covers the nine sections extracted before this item as well as the nine new
  ones: the order of the document is one decision, and splitting the check
  across "the old sections" and "the new ones" is how a reorder gets through.
  (The module holds a tenth pre-existing renderer, `_render_issue_evidence`,
  which the orchestrator does not call -- the detailed-issues section does.)

  **The list itself was incomplete, and nothing could see that.** `_EXPECTED_ORDER`
  named 14 chapters; the module opens 16. Off-Site Authority and Proposed Page
  Copy were absent, so a reorder involving either would have passed, and the
  "full report" fixture passed no `offsite` data and never opened that chapter
  at all. Found while fixing gate 14's coverage finding, which is the same
  defect in a second place. The fixture now supplies Search Console link data,
  and `TestTheChapterListIsComplete` compares the list against every
  `chapter_title()` literal in the module by AST, in both directions, with a
  third test pinning that exactly one chapter title is computed rather than
  literal -- a second computed title would be a chapter neither direction can
  see.

  **Two mutants walked through all of that, and gate 15 built them.** The AST
  checks read `chapter_title()` calls and the orchestrator's call list, so they
  test the module's conventions rather than its output. A renderer named
  `_site_hygiene_section` instead of `_render_*` was invisible, because the
  call-list test filtered on that prefix -- it pins every bare-name call now,
  with `getattr` the one named exclusion. A chapter rendered *inside* an
  existing renderer, headed with `set_font` + `multi_cell` as the cover page is
  and guarded on data the golden fixture does not supply, was invisible to all
  three AST checks AND to the rendered-order assertion, which ignores a
  page-leading line it does not recognise. Nothing was red while the report
  grew a chapter. The fix is the one check none of these were: a closed-world
  pin, `test_the_full_report_is_exactly_these_pages`, enumerating all 19 pages
  of the full fixture. Over the three report test files, the first mutant
  reddens one test (the enumeration) and the second reddens two (the
  enumeration and the call-list pin), because both are guarded on prevalence
  and the full fixture supplies it. The first draft of this sentence said "each
  reddens exactly one", which was true of one of them and was a red-set size
  published without saying what was collected -- the error gate 15 had already
  named one commit earlier.

  **And that was still not the invariant.** Gate 16 found the combination that
  evades all four checks: a page and a heading drawn by hand inside
  `_render_blueprints_section`, the one section no fixture here enumerates,
  because blueprints need a human-approved draft. The full suite stayed green
  while the report grew a chapter. Two thinner versions of the same idea -- a
  chapter behind `audit["overlaps"]`, and a heading drawn on an existing page
  rather than a new one -- also passed. Every check up to that point was
  satisfiable by a chapter that avoided it, and answering each with another
  fixture was the wrong shape of answer: a fixture only sees what it renders.
  `TestEveryChapterGoesThroughChapterTitle` was the property instead -- and the
  next three gates were all spent discovering that it was the same mistake one
  level up, four times over.

  **Four rounds of the same error.** Gate 17 found that the class collected
  integer literals from `set_font` calls while its prose claimed to cover font
  sizes, so any size passed as a name was invisible at any value: `_gate_pt =
  16` drew a chapter with the full suite green, and so did a module-level
  helper with `size=18` in its signature -- the shape of `chapter_title` itself.
  The band test rebuilt the same literal-only set, so `chapter_title`'s own
  default was never in it and moving it from 18 to 12 left everything green.
  The response was a resolver over size *expressions*, failing closed on
  anything it could not work out. While writing that, two more routes turned up
  -- `set_font_size()` and the settable `font_size` / `font_size_pt` properties
  -- and the scan was widened to three. Gate 18 then produced a fourth
  (`local_context(font_size=...)`), a fifth (`write_html`, which picks 24pt for
  `<h1>` itself), a size inside a dict that the argument filter dropped, and a
  heading composed across two sub-threshold statements with `+=`. Each one drew
  a real chapter with the whole suite green.

  **The conclusion that stopped the loop.** A static scan over sizing syntax
  cannot be completed, because the library offers unboundedly many ways to
  reach a large font and a new version may add more. Four rounds were spent
  enumerating routes; the fourth was the one that showed enumeration is the
  wrong move. So the invariant is now asserted about the **output** instead:
  `TestNoHeadingIsDrawnOutsideChapterTitle` renders the report with fpdf2's
  drawing points observed, reads the size off each text fragment as it is
  drawn, and requires any fragment at `_HEADING_PT` or above to have come
  through `chapter_title` or the cover. How the size was set is not consulted,
  so every route above arrives as one number on one fragment. That is bounded,
  not universal, and the first draft of this sentence said "any route added
  later": gate 19 named two that put visible text on a page with no fragment at
  all -- `free_text_annotation()`, which writes an annotation rather than page
  content, and `image()` of an image that already contains text, which to the
  PDF is a picture and which no reading of fpdf2's text machinery will ever
  see. Both are declared as exclusions by
  `test_the_routes_this_class_cannot_see_are_the_ones_declared`, which measures
  that each produces no fragment today -- gate 20 confirmed it for the case
  that matters, a 900x200 PNG carrying text at 96pt, which yields zero
  fragments and extracts as the empty string -- and that neither route is
  *named* in `report_generator.py`'s source. That second half is a substring
  check, not a call graph: `getattr(pdf, "image")(...)` would pass it. The
  underlying fact is true today, and the sentence now says what the mechanism
  does rather than what it would have to do. The observation points are `_render_styled_text_line` -- the
  fragment renderer that `cell`, `multi_cell`, `write`, `write_html` and the
  text-region API all funnel into -- and `text()`, the one low-level call that
  does not. The size is read per fragment rather than off the document because
  `write_html("<h1>")` leaves `font_size_pt` at 12 while the fragment carries
  24: reading the document would have missed precisely that case.

  Two tests keep that mechanism honest.
  `test_the_observation_points_cover_every_drawing_route` exercises seven
  public drawing routes -- `cell`, `multi_cell`, `write`, `text`, `write_html`,
  the text-region API and `table()` -- and requires the observer to fire on
  each, so a future fpdf2 that changes how one of them draws reddens a test
  instead of silently blinding the invariant. The previous version asserted its
  four-method list was complete and `write_html` walked past it; the version
  before this one ran six and omitted `table()`, which the observer does catch
  but which nothing here was running.
  `test_the_observer_sees_the_real_chapter_headings` requires every chapter in
  `_ALL_CHAPTERS` to be observed, because the rest of the class asserts an
  absence and an absence from a broken observer is P31.

  The static class is kept as a cheap second net over the routes it does
  recognise, with two fail-open holes gate 18 found closed: the cover bound
  treated an unresolvable size as 0, so a module-constant 20pt second cover
  heading passed it, and the `chapter_title` floor read keyword sizes only, so
  `chapter_title("...", 12)` drew a 12pt chapter past it. It no longer claims
  to cover font sizes in general -- that claim belongs to the output class.

  **Coverage, measured rather than implied.** The output class sees only what a
  fixture renders, and with `_with_blueprints()` what it renders is every
  chapter the orchestrator opens: all sixteen in `_ALL_CHAPTERS`, which
  `test_the_observer_sees_the_real_chapter_headings` asserts by name. Page
  Blueprints needs an approved draft *and* `include_blueprints=True`, which is
  why gates 16, 17 and 18 all chose it to hide a chapter in, and why it needed
  its own fixture. An earlier draft of this paragraph said the chapters still
  unreached were enumerated in
  `tests/test_report_output_survives_refactor.py`; that enumeration
  (`_UNREACHED_CHAPTERS`) is about the golden fixture in that file and says
  nothing about this class, which reaches all sixteen. What the output class
  does not catch is a heading below `_HEADING_PT`, since 14pt is in live use
  for sub-labels; the two zero-fragment routes declared above; and a chapter
  drawn inside a branch no fixture takes. Gate 20 measured that third case --
  `add_page()` plus `write_html("<h1>")` behind `total_images > 100` in
  `_render_image_health_section` passes the full suite -- and it is a limit of
  fixture coverage rather than of the observer: the observer would see that
  heading the moment a fixture took the branch. The earlier draft of this
  sentence closed the list over the first two, which is the same shape of error
  as the claims gates 17 to 19 rejected, in the paragraph written to correct
  them.
  `_FIXTURE_OMITS` continues to declare what `_everything()` does not open,
  falsified by a test rather than left as a gap.

  **Sixteen mutants, and no red-set sizes published.** Every route above was
  rebuilt against the shipped tests: name-passed 16pt; a `_gate_heading(size=18)`
  helper; `chapter_title` defaulted to 12; `chapter_title` called positionally
  with 12; `set_font_size(18)` alone and again with a draw; `font_size_pt = 18`;
  `font_size_pt` composed with `+=`; `local_context(font_size_pt=18)`;
  `write_html("<h1>")`; a size passed as `**{"size": 18}`, which the
  `chapter_title` floor test cannot see -- it reads `kw.arg == "size"` -- and
  which is caught instead by the chapter-list test and by both observer tests,
  since the section body inherits the 18pt `chapter_title` leaves set; a
  `table()` heading
  at 20pt; a second cover heading at 20pt as a literal and again as a module
  constant; a third cover heading at 24pt reusing the font already set, which
  is gate 19's break; and `_para`'s default raised to 16. The count in the
  first draft of this sentence was thirteen against twelve named -- the error
  this paragraph goes on to describe, in the paragraph describing it. Each reddens at least one test, each is attributable to the
  test that owns it, and a 9pt body font added in the same place reddens
  nothing. The per-mutant red-set *sizes* are deliberately not published here.
  Gates 15, 16, 17 and 18 each found a defect in one: unscoped, miscomposed, or
  measured over one file and read as the suite. The counts were never the claim
  worth making -- that each mutant is caught and the control is not, is -- so
  the brittle half is dropped rather than corrected a fifth time.

- **Which sections are unconditional.** Title, Dashboard Summary, AI Readiness
  and Scope & Caveats render for every job, including a clean one with no
  issues. A section acquiring a guard by accident is E7.4 — a missing section
  read as a pass — which is the defect class this programme exists to remove.

**A guard where the nesting is load-bearing.** In the original workbook code
the "Image Details" sheet was created *inside* the Images guard, so a job with
an image list and no image summary got neither sheet. The obvious
decomposition gives each builder its own guard and calls both from the
orchestrator, which silently adds a sheet in that case.
`_sheet_images` therefore calls `_sheet_image_details` itself, and
`test_image_details_is_absent_without_an_image_summary` is red against the
other version.

**The caveats section names what it omitted, and that broke the first draft of
the test.** Three assertions in `tests/test_pdf_section_builders.py` failed on
first run, correctly: they asserted a heading was absent from the document,
and Scope & Caveats states "Systemic Defects and Site Hygiene were omitted:
prevalence could not be computed for this crawl". The heading appears in prose
exactly when the section is absent. Substring matching cannot tell a rendered
section from a disclosed omission, so the tests match the first line of a
page, and
`test_an_omitted_section_is_named_in_the_caveats` now asserts both halves —
the chapter is gone AND the disclosure is there. The disclosure was already
correct; nothing tested it from this direction.

**Tests.** `tests/test_excel_sheet_builders.py` (31 tests),
`tests/test_pdf_section_builders.py` (55 tests),
`tests/test_report_output_survives_refactor.py` (13 tests), plus the 153
existing report tests that were green before and after.

The report-test total is 252 at this item's completion, where "report tests"
means the 13 files under `tests/` whose names contain `report`, `excel` or
`pdf` -- stated because an aggregate with no stated membership cannot be
re-derived. Its history is the history of this item's reporting: 189 in the
first commit's message, taken before the PDF builder file existed; 219 as gate
14 measured it; 224 after the five tests that closed gate 14's coverage
finding; 232 after the eight that closed gate 15's; 235 after the three that
closed gate 16's; 238 after the three that closed gate 17's and the route gap found
alongside them; 248 after the ten that closed gate 18's, which is where the
invariant stopped being a scan of the source and became a reading of the
output; 252 after the four that closed gate 19's, which bounded the cover by
what it draws rather than by what it sets.

**Adjacent, found and not fixed.** The golden snapshot surfaced it rather than
a reader: generating it at `2eb6d10` wrote the tab name down, before any line
was moved and before the equivalence probe ran. The per-category worksheet for
`ai_readiness` collides with the "AI Readiness" tab, so openpyxl renames it
**"Ai Readiness1"** and a reader
hunting for those rows has to know to open a tab with a stray digit on it.
Pre-existing, unrelated to the split, pinned by
`test_the_ai_readiness_category_tab_gets_a_digit_appended` so that fixing it is
a decision rather than a diff, and carried in `TODO.md`.

**B4 is closed as specified.** §4.44 recorded seams G, B and A: G shipped as
§4.43, A shipped, and B was measured and dropped because 12 of the 26 values
crossing its boundary are fields the result assembly discloses, so extracting
it would have undone §4.43. Seams C, D and E remain out of scope for the
reason §4.44 gives — they carry mutable disclosure state across their
boundaries, and the refactor's risk profile there is this programme's
objective inverted.

### 4.49 A rescan shows every robots.txt directive (2026-12-01)

`robots_txt_rules` is the site's robots.txt as the dashboard shows it back to
the reader: every non-blank, non-comment line of the file, in file order. It is
built from that one rule by two independent implementations — `_preflight`
(`api/crawler/engine.py`) on the full-crawl path, and an inline copy in the
single-page scan endpoint (`api/routers/crawl.py`) on the rescan path. Both
write `crawl_jobs.robots_txt_rules`; `get_summary` returns it as
`summary["robots_txt"]["rules"]`; `CategoryPanel.jsx` renders it.

The scan copy ended with `robots_rules = robots_rules[:10]`. `_preflight` has
never capped it. So a robots.txt with forty directives was shown in full after
a crawl and as ten after a rescan of a single page on the same site: one rule
with two implementations (P13) and a cap on core input that did not announce
what it dropped (P2/P9).

**The cap was stating a false count, not truncating a list.** The panel's
disclosure control reads `{rules.length} rules`. That string is a count of the
site's directives, not a "first ten" marker, so after a rescan of a
forty-directive file the dashboard read "10 rules" — a measurement the reader
has no way to question, about a fact they would check nowhere else. That makes
it P31, a truncated list presented as a measurement, and not only a silent
drop. Sections 4.45 and 4.46 carried this as a known divergence for a day and
described it as thirty missing rules with nothing saying so; the count label is
the part that reading the engine code could not reveal.

**Resolution: show all.** The slice is deleted and nothing else changes. The
alternative considered was keeping ten and labelling it "10 of 40", and it was
rejected on cost rather than on principle:

* The full-crawl path already stored and rendered every directive, uncapped, so
  deleting the slice introduces no field, no storage shape and no UI change. It
  makes the rescan do what the crawl already did.
* The panel's `<pre>` is `max-h-48 overflow-y-auto` and always was, so a long
  list has always been built to scroll. The cap bought nothing.
* A labelled cap needs a total carried beside the list and set correctly at
  **both** construction sites, plus the panel label and the PDF. `TODO.md`
  already carries the finding that a result object of this shape has as many
  disclosure bugs as it has construction sites, minus one; the labelled option
  adds a disclosure field to exactly that shape.
* Removing the cap makes the printed count true by construction, rather than
  true as long as two writers both remember a second field.

**The fix is forward-only.** A job written by a rescan before this change
still stores a list capped at ten, and the panel prints the length of the
stored list, so those rows still state "10 rules" as a count. There is no
backfill and nothing on the row marks the list as capped, so "true by
construction" above is true of rows written after this commit and not of the
history. Re-running the scan is the only way to correct a stored row. Raised
by the QA gate (N3), which is where a reader auditing old jobs against the new
claim would otherwise have landed.

No numeric bound is added, so `docs/thresholds.md` is unchanged. The ten was
never recorded there, which is part of the defect rather than incidental to it
(the repo's rule 8, config not magic constants): a cap nobody wrote down is a
cap nobody reviewed, and this one survived every gate that read the robots
filter because it lived in the other implementation.

**Tests.** `tests/test_rescan_shows_every_robots_directive.py` (8 tests) drives
the real endpoint and reads the list back through `get_summary`, which is what
the panel renders, rather than off the endpoint's return value. The fixture is
forty directives, because the cap was ten and a fixture *of* ten passes with or
without the slice; one test asserts that property of the fixture itself so a
later edit cannot shrink it below what it exists to catch.

Parity between the two implementations is asserted directly: the same
robots.txt through `_preflight` and through `scan_single_page` must produce the
same list, element for element. A second test measures each side against the
file as well, because two implementations that agree can agree on the wrong
answer — that one fails when a cap is added to `_preflight` as well, even
though the parity test above stays green. Four of the eight tests fail in that
state, and two fail when only `_preflight` is capped; both figures were
measured rather than assumed. An earlier revision of this paragraph called the
second test "the only test that fails" in that state, which contradicted the
four-of-eight figure eight lines below it. Found by the QA gate (B2).

Six mutations are recorded as caught, with the red set measured at this file's
scope and the mutation **site** named, because the same mutation applied to the
other implementation reddens a different set:

| Mutation | Red |
|---|---|
| the cap restored on the rescan path | 5 of 8 |
| both implementations capped | 4 of 8 (parity green) |
| `_preflight` capped alone | 2 of 8 (parity and "neither") |
| the rescan filter keeping every line | 6 of 8 (vacuity guard among them) |
| both filters keeping every line | 5 of 8 (parity green) |
| the cap moved downstream into `get_summary` | 5 of 8 |

The last is the figure that makes good the decision to read the list back
through `get_summary` rather than off the endpoint's response. The two
"parity green" rows are why the suite does not rely on the parity test alone.
The first revision of this table published four rows without naming which
implementation each mutation was applied to, which left two of the figures
reproducible only by guessing the site; the QA gate measured the missing two
(N1, and the `_preflight`-alone row).

**Not fixed here.** The two implementations still exist, and after this change
their agreement is held by a test rather than guaranteed by construction.
Extracting the shared filter is the real close of P13 and is a refactor of the
scan endpoint rather than the cap decision that was approved; it is carried in
`TODO.md`.

### 4.50 The report says what the summary says about robots.txt and the sitemap (2026-12-01)

The PDF's "What this audit covered" list reports whether the site has a
robots.txt and an XML sitemap. It built those two lines as

```python
robots = summary.get("robots_txt")
if robots is not None:
    covered.append(f"robots.txt: {'found' if robots else 'not found'}")
```

`robots` is not a boolean. `SQLiteJobStore.get_summary` builds it as
`{"found": ..., "rules": [...]}`, and a dict with keys is always truthy, so the
`'not found'` branch was unreachable. Measured against a summary whose `found`
is `False` on both facts, the chapter printed "robots.txt: found" and "XML
sitemap: found".

**Two wrong claims, in the chapter whose stated job is to say what the audit
covered.** A site with neither file was told it had both, while
`CategoryPanel.jsx` rendered "No robots.txt found" from the same summary — the
report contradicting the dashboard about a fact about the reader's own site,
which is worse than a silent drop because the operator may be reading the PDF
to a board. And an audit crawled before the column existed, where `found` is
`None`, had "not measured" reported as "found" (P31). The `if ... is not None`
guard above the expression was written for exactly that case and was defeated
by the same error, because the thing it tested for `None` was the wrapper and
not the value. Of the two, the sitemap claim is the more consequential: a
nonprofit told its sitemap was found has no reason to go and create one.

**Why no test caught it.** `_summary()` in
`tests/test_pdf_section_builders.py` sets neither key, so `summary.get(...)`
returns `None`, the guard short-circuits and the lines never render in any of
that file's 55 cases. The branch was not under-tested, it was unreached — the
same lesson the Phase 9 gate-16 round produced about the output invariant: a
fixture only sees what it renders.

**The fix.** Both labels go through one expression, which reads the field
rather than the wrapper and keeps "not measured" distinct from "not found":

```python
for _label, _info in (("robots.txt", summary.get("robots_txt")),
                      ("XML sitemap", summary.get("sitemap"))):
    _found = (_info or {}).get("found")
    if _found is not None:
        covered.append(f"{_label}: {'found' if _found else 'not found'}")
```

`_found is None` emits no line at all, which is what the original guard was
reaching for: a fact nobody recorded says nothing rather than guessing. One
expression for both labels means the next discovery fact added here cannot
acquire the same bug independently (P5).

**Tests.** `tests/test_report_discovery_lines_are_true.py` (223 tests) asserts
against text extracted from the generated PDF rather than the `covered` list,
which is a local — the claim being guarded is what the reader sees. There are
three oracles and one generated grid of cells, and every oracle runs over all
of it:

- a **whole-document** comparison of the set of `(label, claim)` pairs for
  these two labels, which sees a claim in that wording wherever in the document
  it is printed;
- a **covered-block** comparison of the complete bullet list of "What this
  audit covered", which sees a bullet under any label, with any punctuation, in
  any wording, inside that block;
- a **rest-of-chapter** comparison that pins the caveats chapter as a single
  string — the chapter title to the end of the document, with the covered
  block's own bullets replaced by a marker and page footers removed, those
  being the only parts a cell may legitimately move — so text inserted,
  removed or appended anywhere else in it changes the string whatever it says;
- the **grid**: the cross product of the six shapes each fact's wrapper can
  arrive in and the two job shapes, so 72 cells per oracle. `get_summary`
  produces three wrapper shapes on its normal path (a dict whose `found` is
  `True`, `False` or `None`) and the literal `None` on a fault path, when the
  discovery `SELECT` raises `aiosqlite.DatabaseError` and the wrapper keeps the
  `None` it was initialised to while both keys are written anyway. The
  key-missing shape it also produces: `get_summary` returns a bare `{}` for a
  job id it cannot find (`api/services/sqlite_store.py:812-816`), and in that
  summary both keys are absent. An empty dict in one key's place is the one
  shape no store path emits; it is included because this function takes a plain
  dict from any caller, and because the fixture of every other report test
  omits both keys. The grid therefore covers what the store emits as well as
  what the function can be called with. The **job**
  shapes are "plain", the chapter a job with no optional data produces — the
  `/scan-page` shape this section exists for — and "rich", which turns on the
  blocks a job's data switches on: performance data, an image summary,
  prevalence rows, off-site data, measured `web_vitals`, a present `wp_audit`,
  a filter note, and the three coverage notes nested inside the Limits block
  (orphan, sitemap and analysis), which gate 29 found rendered in neither
  shape. The rich shape adds the Limits and Data sources blocks, swaps all
  three conditional "did not check" caveats for their measured wording, and
  removes the omissions block, so each shape has its own pinned string.

Six named whole-document cases and one guard that the bullet extractor finds
the block at all complete the 223. Each shape carries the bullet it should
produce as a literal typed in the test file, and a cell's expected list is
those literals concatenated, so no oracle restates the rule under test. A wrong
literal reddens on the unmutated code, which is how the table was checked.

**Ten rounds of review rejected ten descriptions of this coverage, and no
code.** The code has been correct since the one-expression fix. A round here is
one rejected description, not one gate: one gate raised two of them, and other
gates in the same sequence rejected figures rather than descriptions. The
sequence is recorded because the shape repeated every time — an oracle narrower
than the sentence above it, where the sentence was written in good faith
immediately after closing the previous hole:

| Round | The claim | What passed anyway |
|---|---|---|
| 1 | the per-label set tests catch an unexpected extra line | a set deduplicates, and the pattern names two labels, so `llms.txt: found` passed all six |
| 2 | a general label pattern over the document is "closed over any label" | punctuation outside the label class; a claim word outside the two allowed; a line emitted only in an unrendered state |
| 3 | bullet enumeration "across the states these two facts can take" | the five states were chosen, and `/scan-page` produces (measured, not measured), which was not among them |
| 4 | the 3×3 grid of **values** leaves no sample | a wrapper can arrive as the literal `None`, not only as a dict whose `found` is `None`; one mutant read it as "not found", another raised AttributeError into a 500 |
| 5 | "the whole-document tests are what cover a claim outside the block" | those six render no mixed state, so a claim printed after the block when exactly one fact was measured passed all 17 tests |
| 6 | the whole-document oracle "sees a false claim wherever in the document it is printed" | it is a pattern over two labels and two claim words, so "XML sitemap: present" and "robots.txt (checked): found" printed after the omissions block passed all 57 tests |
| 7 | the two pinned blocks mean "an injected bullet anywhere else in the chapter is an extra element whatever it says" | a list of blocks reaches neither end of the chapter: four mutants printing a false claim above the covered heading, or below the "What the scores mean" list that was only a bound, passed all 115 tests |
| 8 | the chapter pinned as one text is "the whole region, so an insertion anywhere in it changes the string" | one string is one rendering. Every cell rendered the same job, so every conditional branch of the chapter was in the same state in all 36 cells, and four mutants emitting a false claim under `if performance:`, a measured `web_vitals`, `offsite` or `if limits:` passed all 115 tests |
| 9 | the two job shapes mean "a claim conditional on any single branch is rendered in one of the two" | the conditions nest. Three coverage notes are each their own `if` INSIDE the Limits block, and a claim appended under one of them rendered in neither shape — three more mutants at 0 of 223. The same sentence also mis-stated the omissions block, which is rendered in "plain" and absent in "rich", the opposite way round from every other branch |
| 10 | the arms neither shape reaches are "stated as limits, and none is reachable from a correct implementation" | all three are reachable, and gate 30 rendered each through the real `generate_pdf_report`: `crawl.py:3468` sets `performance_failed` whenever the priority read raises, fresh priority data takes the not-stale arm, and a job predating the `scoring_model_version` column takes the absent arm. Declaring a hole is not declaring it harmless — the sentence told a maintainer not to close the three most reachable states in the chapter. It also counted a combination across conditions as a fourth arm, which its own preceding clause excluded, and named one that is not in the function |

Round 3's premise is worth keeping in view, because it is the product's shape
and not a test artefact: `_run_single_page_scan` writes the robots.txt columns
and never touches the sitemap ones, `get_summary` maps the untouched column to
`None`, and `export_pdf_report` accepts that job like any other. A
`/scan-page` reader can therefore be told "XML sitemap: not found" about a
fact nothing ever measured — this section's own defect one level out (P31).

What moved the sequence forward each time was not a better sentence but
removing the choice: one generated grid over arrival shapes, every oracle over
all of it, the window widened from the block to the chapter and then from a
list of the chapter's blocks to the chapter as one pinned text — no gap between
blocks and no far end for a later edit to fall past — and finally the job shape
made part of the cell, because a pinned text is a pinned *rendering* and the
grid had only ever rendered one.
The limits that are left are stated as limits in the class docstrings, and the
list is meant to be complete:

- a discovery claim printed **before** the caveats chapter, either in wording
  the two-label pattern does not match, or duplicating a claim the chapter
  already makes truthfully, since that oracle is a set. Nothing emits discovery
  facts earlier in the document, and a third discovery fact would be added to
  the covered block;
- a claim emitted only on an **arm** of a condition that neither job shape
  takes. Two shapes fix two values per condition, which covers every arm of a
  plain `if` — including the omissions block, which is rendered in "plain" and
  absent in "rich", the opposite way round from the rest — but not a third
  state and not a combination across conditions. **Three** such arms are
  measured at 0 of 223, and all three are reachable from a correct
  implementation: gate 30 rendered each one through the real
  `generate_pdf_report` from a state the product writes, so a false claim
  planted in any of them reaches every reader in that state with the file
  green. They are `if performance_failed:`, which `api/routers/crawl.py:3468`
  sets whenever the priority read raises and `report_generator.py:1014`
  branches on; the not-stale arm of Data sources, which any job with fresh
  priority data takes (`api/services/page_priority.py:366`); and the
  absent-`scoring_model_version` arm of the covered block, which a job written
  before that column existed takes (`api/models/job.py:118-120`). Closing them
  costs one more pinned string per job shape added. An earlier draft of this
  list named `if performance and not offsite:` as a fourth arm; it is not a
  branch of the function, and a combination across conditions is the case the
  sentence above already excludes. No instance of that case is known, and the
  pairs these conditions can form are not enumerated;
- the values of the `Crawl date` and `Scoring model` bullets, which `_VOLATILE`
  reduces to their labels, and the page footers and run date inside the pinned
  region, which `_FOOTER` strips because an added line may move them;
- a bullet value in the covered block containing the `" - "` separator the
  extracted text splits that block on, which nothing it renders does.

The first draft of the file asserted `"robots.txt" not in text` for the cases
that should emit nothing, and failed on the fixed code for a reason unrelated
to the defect: the caveats prose says "any page excluded by robots.txt" and the
category table has a "Sitemap" row. A whole-document `not in` assertion over a
common word tests the document rather than the claim.

Twenty-eight mutations are recorded as caught — every mutant any of the ten
rounds produced. Each figure was produced by running that mutant against this
file in a `git archive HEAD` copy, at the file's present 223-test scope, in one
pass:

| Mutation | Red |
|---|---|
| the pre-fix code restored verbatim | 112 of 223 |
| the field read but the **wrapper** guarded | 82 of 223 |
| the loop collapsed, both labels reporting the robots.txt fact | 73 of 223 |
| a third discovery line (`llms.txt: found`) emitted unconditionally | 72 of 223 |
| every discovery line emitted twice | 40 of 223 |
| a third line whose label carries punctuation | 72 of 223 |
| a third line claiming in other words (`llms.txt: present`) | 72 of 223 |
| a third line emitted only when robots.txt is unmeasured | 48 of 223 |
| either fact measured emits both lines | 64 of 223 |
| an extra claim **inside** the covered block, in the cells where exactly one of the two facts is measured | 56 of 223 |
| the same claim **after** the omissions block, same wording, same cells | 56 of 223 |
| the same, worded "XML sitemap: present", on any unmeasured sitemap wrapper | 36 of 223 |
| a claim after the omissions block contradicting the block above it | 12 of 223 |
| a `None` **wrapper**, present or absent, read as "not found" | 81 of 223 |
| the guard dropped altogether: every shape emits a line, every unmeasured fact reads "not found" | 131 of 223 |
| only a present literal-`None` wrapper read as "not found" | 44 of 223 |
| `summary.get(key, {})`, raising AttributeError into a 500 | 66 of 223 |
| a false claim printed between the chapter title and the covered heading | 36 of 223 |
| the same, printed below the "What the scores mean" list | 36 of 223 |
| a duplicate of a **true** claim printed below that list | 12 of 223 |
| a third label printed below that list | 72 of 223 |
| a false claim inside the Data sources block (`if performance:`) | 36 of 223 |
| a false claim on the measured-`web_vitals` branch | 66 of 223 |
| a false claim on the `offsite` branch | 36 of 223 |
| a false claim inside the Limits block (`if limits:`) | 36 of 223 |
| a false claim under `if _orphan_note:` | 36 of 223 |
| a false claim under `if _sitemap_note:` | 36 of 223 |
| a false claim under `if _analysis_note:` | 36 of 223 |

The last three rows are round 9's escape probes — the conditions nested inside
the Limits block, each coverage note its own `if` — and the four above them are
round 8's, one for each kind of block the job shape switches. The four before
those are round 7's, green across all 115 before the window reached the
chapter's ends, and round 6's two were green across all 57 one level further
in. Six of the ten rounds found a hole in what the oracle was
pointed at; rounds 1, 2 and 6 found one in how it compared — a set
deduplicates, and a pattern over two labels and two claim words does not match
a third wording — and round 10 found no oracle hole at all, but a false claim
about how reachable the three unrendered arms are.

**Four rounds have now been rejected over these figures rather than over the
oracle, and the four lessons are the whole of what a figure here means.**
Moving a denominator to a new scope and carrying the numerators over is not a
re-measurement. A figure has to be attached to the mutation that produced it:
round 6 found two rows describing one mutation and reporting a neighbour's
number, and round 8 found a third — "a claim after the omissions block
contradicting the block above it", published at 16 when the body that
contradicts the block reddens 6 at that scope, 16 being the cell count of the
two rows above it. A row must also name the body that was run and not a
narrower one: the row published at 12 of 115 for "the same, worded 'XML
sitemap: present'" described a variant guarded on `summary.get("sitemap") is
not None`, which is green on exactly the literal-`None` wrapper the
`/scan-page` path produces — the shape this section exists for. And a figure
does not respond to a window the mutation was never visible to: round 7's
commit message said four figures "moved with the wider window", and
re-measuring those bodies at the previous commit gives the same numbers. What
moves a figure is the cell count — the job axis doubled every row that was
already red, and turned four 0s into 36s and a 66 — or a corrected body. Nor
does fixture data move one: round 9's enriched rich job closed three escapes
and left all 25 earlier figures unchanged.

**Adjacent, not in this change.** The Excel export carries no discovery lines
at all. Whether robots.txt and sitemap status belongs on an export surface that
currently omits it is a P25 question about what the workbook should contain,
not a correction of a false statement, and it is carried in `TODO.md`.

### 4.51 The panel says what was recorded about robots.txt and the sitemap (2026-12-03)

Section 4.50 removed a false negative from the PDF and left the same one on the
panel. Gate 30 said so as note N3, gate 32 restated it, and it was carried as
`TODO.md` adjacent 44 because changing an existing screen needs an explicit
instruction. That instruction was given on 2026-12-03.

**The defect.** `api/services/sqlite_store.py:898-906` keeps three states per
discovery fact, deliberately:

```python
"found": bool(row[0]) if row[0] is not None else None,
```

`None` means the fact was never recorded, and four paths produce it. A row
written before the discovery columns existed reads `NULL`, because the
migration adds the two `found` columns as `INTEGER` with no default
(`sqlite_store.py:197` and `:199`) —
the case section 4.50 names. `create_job` omits them, so a new job reads `NULL`
until a crawl writes them. `/scan-page` writes only the robots pair, so
`sitemap_found` stays `NULL` on a single-page rescan — a `/start` audit with
`single_page` is not affected, since `_preflight` fetches the sitemap anyway
and `crawl.py:937` writes whatever the preflight established. (That was "a
bool" when this section was written; §4.52 widened it, so the same line can now
write `None` when the sitemap could not be reached — which is the correct value
and which this card already renders. Corrected after the first gate on §4.52
flagged the stale sentence.) And `api/routers/crawl.py:2581` sets
`robots_found` to `None` when `/scan-page`'s own robots fetch raises. The API
sends all four to the frontend as JSON `null`. `frontend/src/components/CategoryPanel.jsx` collapsed
those three states into two, once per card:

```jsx
{data.summary.sitemap.found ? (/* "Sitemap found" */) : (/* "No sitemap found" */)}
{data.summary.robots_txt.found ? (/* "robots.txt found" */) : (/* "No robots.txt found" */)}
```

`null` is falsy, so an unmeasured fact rendered as a measured negative. The
reader was told their site has no sitemap, in the panel whose purpose is to
tell them what to fix, on the basis of nothing. It is **not** P33, whose index
row is a truth test on a container rather than on the field it holds: here the
field itself was read. It is the same false claim as section 4.50's, one level
in, because only two of the field's three states were handled. For `null` the
two surfaces therefore disagreed — the PDF printed no
line, the panel printed the negative — which is the contradiction between those
same two surfaces that section 4.50 existed to remove.

**The change.** A single `DiscoveryState` component renders both cards, with
three states instead of two.

| `found` | Indicator | Text |
|---|---|---|
| truthy | green `✓` | "Sitemap found" / "robots.txt found", with the detail lines as before |
| exactly `false` | red `✗` / yellow `!` | "No sitemap found" / "No robots.txt found" |
| `null`, absent, or any other falsy value | grey `–` | "Not recorded for this audit" |

One component for both cards, because this repo has shipped the one-rule-two-
implementations failure before (P13) and a later edit must not be able to fix
one card and leave the other. Anything falsy that is not exactly `false` lands
on "not recorded", so an unexpected value fails toward claiming nothing rather
than toward a claim.

**Why a third state and not silence.** The PDF omits the line entirely for
`null`, and that is right there: its covered list is prose bullets, where a
missing bullet is invisible and asserts nothing. The panel is a labelled card
whose heading renders whenever the wrapper exists, so a heading with no body
reads as a broken panel and hiding the card would tell the reader the check
does not exist. The neutral state is the only option that neither asserts a
negative nor looks like a fault, and it answers the question the reader would
otherwise have to guess. The two surfaces now render differently and claim the
same thing: nothing was recorded, so nothing is asserted.

**Tests.** `frontend/src/components/__tests__/CategoryPanelDiscovery.test.jsx`
covers both facts across four arrival shapes — `true`, `false`, `null`, and the
key absent. The `null` and key-absent cases are the adversarial ones and fail
on the pre-fix component; each asserts that the negative text is **absent**,
not merely that the new text is present, because a component printing both
would pass the weaker assertion. Further cases pin that the fix costs none of
the `true` branch's detail: the sitemap URL and count still render, and the
robots.txt disclosure still reports the true rule count — the count section
4.49 stopped capping. No test count is published for this file,
because `tests/test_spec_test_counts_are_real.py` checks published counts only
for backend `tests/*.py` claims, so a test count here would be guarded by
nothing.

**Limits.** When the discovery `SELECT` raises, the store leaves the whole
wrapper `None` and the card is already suppressed by its
`data.summary?.sitemap &&` guard, so that path renders no claim and is
unchanged. The Excel export still carries no discovery lines, which remains the
separate P25 question recorded in `TODO.md`. `CategoryPanel.jsx` held exactly
two two-way ternaries on a tri-state summary field, both of them these; the
scan for others was run on 2026-12-03 and found none.

### 4.52 The crawl stores what it established about robots.txt and the sitemap (2026-12-05)

Sections 4.50 and 4.51 taught the two renderers that a discovery fact can be
`None`: the PDF stopped printing "robots.txt: not found" for a fact the store
never recorded, and both discovery cards stopped printing "No sitemap found" for
one. Both are read-side repairs. Neither reaches the write side, where
`api/crawler/engine.py` flattened every outcome of discovery into a two-valued
bool before the store saw it. The renderers were handed `False` and printed a
finding, faithfully.

`api/crawler/engine.py` said so itself, in `_nothing_measured`:

> Not "checked and absent": never looked at. There is no third value for a bool,
> so the honest signal a caller has is `pages_crawled == 0`.

There was a third value throughout. `api/models/job.py` types both fields
`bool | None`, the two SQLite columns are `INTEGER` with no default
(`api/services/sqlite_store.py:197`, `:199`), the read path preserves all three
states (`:2250-2255`), and `/scan-page` already wrote `None` on a robots fetch
failure (`api/routers/crawl.py:2581`). The single-page path got this right. The
full crawl never adopted it.

**robots.txt.** `_robots_found` was `robots_data is not None and
robots_data.raw_text is not None` — a crawl-permission question ("have we rules
to apply?") standing in for a reporting question ("does this site have a
robots.txt?"). Four of six outcomes answered the second one wrongly.

| What happened | Stored before | Stored now |
|---|---|---|
| 200, parsed | `True` | `True` |
| 404 / 410 (`_ABSENT_STATUSES`) | `False` | `False` — a real finding |
| `respect_robots=False`, never fetched | `False` | `None` |
| SSRF refusal | `False` | `None` |
| Transport error — timeout, DNS, connection refused | `False` | `None` |
| Any other non-200 — 5xx, 429, 403, 401 | `False` | `None` |

`RobotsData` now carries `found: bool | None`, set at each return site of
`fetch_robots`, and the engine reads it rather than re-deriving the rule. The
absence rule is deliberately narrow: only a status that asserts the file does
not exist counts as absence. A 403 means we were refused, which is not the same
claim. `raw_text` keeps its old meaning, so `check_ai_bot_access` and
`_effective_delay` are untouched.

**The sitemap, where the defect reached the issue list.** `SitemapResult` has
carried `reachable` since SD2.3 — `False` when every candidate raised a network
error or a retryable 5xx — and `_sitemap_found = sitemap_result.found` discarded
it. So `found=False` covered both "reached the site, it has no sitemap" and
"could not reach the site at all", and the second one also emitted
`SITEMAP_MISSING`, scored at `(2, 2)`. An unreachable site did not merely get a
wrong line on a card: it got a fabricated finding in the list the user works
from. Where the start URL is itself among the crawled pages, it lost
health-score points for a sitemap nobody looked at: `compute_impact_health`
averages over `page_norm_urls` and the `SITEMAP_MISSING` row is written against
`normalised_start`, so the deduction lands only when those two meet. A crawl
that reached no pages scores the same before and after, since that function
returns early on an empty page list. The issue is a claim about the site,
so it now needs the same evidence the card does:
`if sitemap_result.missing_issue and sitemap_result.reachable`.

**Why `None` is the dataclass default.** `CrawlResult.robots_txt_found` and
`sitemap_found` default to `None`, not `False`: a field nobody assigned has
established nothing. `_nothing_measured` passes `None` explicitly, which is the
third value its own comment asked for.

**Two call sites deliberately unchanged.** The robots rules filter and
`_sitemap_url_found` are truthiness tests whose else-arms are already correct
for `None` — no rules, no source URL. Widening the input cannot reach a wrong
branch there. Both are pinned by test, because "it happens to be falsy" is the
kind of safety that lasts until someone inverts a condition.

**Tests.** `tests/test_discovery_writes_what_it_measured.py` (27 tests) — at least one case per row
of the table above, plus the sitemap's three states, `_nothing_measured`, the
dataclass defaults, a literal pin on `_ABSENT_STATUSES`'s membership, and an
AST check that every `RobotsData(...)` under `api/` names `found` (test helpers that only exercise parsing legitimately omit it, so
the rule is scoped to `api/`). The adversarial pair is `SITEMAP_MISSING`:
unreachable must emit nothing, and reached-and-absent must still emit, because a
fix that suppressed the issue unconditionally would delete a real finding from
every site that genuinely has no sitemap and still pass a test that checked only
the first half. Against the pre-fix tree — `origin/main` with
`_ABSENT_STATUSES` declared, without which the module will not import — the
file fails **21 of its 27 cases and passes 6**. Five of the six are the
true-positive guards that must pass in both directions: a parsed 200, a 404, a
410, a parsed sitemap, and reached-and-absent still emitting `SITEMAP_MISSING`.
The sixth is the membership pin, which passes only because the probe has to
declare the constant to make the import work, so it says nothing about pre-fix
behaviour. The 27 cases are 14 robots outcomes, 4 sitemap, 6 cross-layer
agreement, 2 for the crawl that never started, and the AST construction-site
check.

The SSRF-refusal row shipped to the first gate on §4.52 with no case at all,
while this paragraph claimed every row was covered: `tests/test_ssrf_guard_class.py`
exercises that branch but asserts only `raw_text` and `sitemap_urls`, so
flipping that return site to `found=False` left both suites green — on one of
the four outcomes this section exists to fix. Two cases now pin it, at
`fetch_robots` and through `CrawlResult`, and the mutation was run to confirm
both fail on it.

The 27-test count is published as a backticked test-file path followed by the
count and the word "tests" — the form `tests/test_spec_test_counts_are_real.py`
parses — so that test re-measures it and it cannot drift. The probe figures — 21 failed, 6 passed — are guarded by nothing: that
test reads published *test counts* only, and its docstring names the three
forms it does not read: "N cases", "N red", and line ranges. An earlier
version of this paragraph claimed the probe figure was guarded, on the
reasoning that a file name and a number appeared together; it was written as
"27 cases", which the pattern does
not match, and the guard's parametrised count did not move when the sentence
was added. Stated plainly here because the second gate on this section found
exactly that shape: a probe figure measured on a 24-case version of this file,
still published after the file had grown to 27.

The remaining gap — a probe measurement nothing re-runs — is carried in
TODO.md under "The functional specification's other published integers are
unchecked", which names the three forms nothing reads: "N cases", "N red", and
line ranges. The fifth gate on this section reported that entry missing, having
looked only among the §4.52 adjacents; it is a general entry, not a per-section
one, and the third gate verified it. It is cited by title because this batch
keeps adding adjacents above it: four line numbers were published for it, each
measured correctly and each false at the revision that carried it.

**Limits.**

- **An SSRF refusal on a sitemap candidate still reports a finding.**
  `_fetch_and_resolve` returns `reached=True` for a refusal, deliberately:
  `reachable` was built to answer "should we retry?", where a refusal is
  terminal. This section uses it to answer "what may we report?", where a
  refusal established nothing. The two questions agree on every branch except
  that one. Correcting it means a second field on `SitemapResult`, because
  changing `reachable` would break the retryability consumer that reads it;
  recorded in `TODO.md`, not swept in here.
- `fetch_robots` still logs the event name `robots_txt_not_found` for a 503. The
  log line now carries `definitely_absent`, but the name is the same small lie
  one layer down. Out of scope; recorded.
- `check_ai_bot_access` receives `None` when `respect_robots=False`, and the
  resulting `AttributeError` is swallowed by a bare `except Exception`, so the
  AI-bot checks vanish without declaring themselves not run. Pre-existing and
  adjacent; recorded.
- The Excel export still carries no discovery lines (P25), as in 4.51, and it
  does not read either field: `api/services/excel_generator.py` mentions neither
  `robots_txt_found` nor `sitemap_found`, and its only sitemap text is
  `sitemap_coverage_note(job)` over `job.sitemap_coverage`. So it inherits
  nothing from this change, correct or otherwise — stated that way after the
  first gate on §4.52 found the earlier claim that it "inherits the corrected
  value" to be false, and contradicted by the clause in front of it.
- The one consumer of `SitemapResult.reachable` outside this change is
  `api/crawler/content_discovery.py:377`.
- **Suppressing `SITEMAP_MISSING` also removes it from the job's prevalence
  table and its Site Hygiene figure.** That follows from deleting a finding
  rather than from anything specific to this change — a fabricated issue
  counted toward both — but it means an unreachable site's hygiene figure moves
  when this fix lands, and the move is correct. Stated so the next reader does
  not go looking for a second cause.

### 4.53 The image-HEAD tests no longer race their own budget (2026-12-07)

**Scope: test precondition only.** No crawl behaviour, issue code or production
threshold changes. The production budget stays `TT_IMAGE_HEAD_BUDGET_S`, 10 s
(`docs/thresholds.md`).

**The defect.** `tests/test_image_head_pass_keeps_its_partials.py` patched the
image-HEAD wall-clock budget to `0.1` for the whole module, with an autouse
fixture whose docstring said "the behaviour under test is what happens when the
budget expires, not how long it is". That reading was wrong about the file.
`_IMAGE_HEAD_BUDGET_S` is a real `asyncio.wait` timeout, so on expiry the
pending HEADs are cancelled and their sizes come back `None` — and **eight** of
the file's tests depend on that metadata arriving: four assert the three
well-behaved sizes directly, one the oversized count derived from them, one the
fourth image's own size, and two the pass's own `answered`/`sized` counts. One
of the eight, `test_the_pass_reports_what_it_attempted_and_answered`, asserts
both halves at once — the slow host's HEAD is cancelled while the other three
survive, which is the behaviour the file exists to pin. So the same number had
to be small enough to expire and large enough for the good requests to finish,
and 0.1 s was not reliably the second. It failed once
in four full-suite runs on 2026-11-30 and three times in ten during the §4.52
batch, always `[None, None, None]`, and never in 43 targeted runs.

**Measured, not chosen.** Instrumenting the `asyncio.wait` call over a full
suite run recorded every completing HEAD pass between **3.5 ms and 33 ms**, the
33 ms being the 150-image case, and the expiring passes at the budget exactly.
The old value left a 3× margin over the real work, so an event-loop stall of
about 70 ms was enough to cancel it. The budget is now **2.0 s**: 60× the
slowest measured pass, a fifth of the production default, and `_HANG_S` (the
unanswering host's sleep, 30 s) stays far above it so expiry still happens.

**One budget, not two.** The first version of this fix gave only the two
tests that had been *observed* failing a larger budget and left the module
default at 0.1 s. The gate rejected it: six other tests depended on the same
racing value, including
`TestTheShortfallIsRecorded::test_a_healthy_pass_reports_a_full_house`, which
asserts `attempted == answered == 4` and `timed_out == 0`. With all of them
moved there was nothing left that needed the small value, since the expiry
cases expire on `_HANG_S` exceeding the budget rather than on the budget being
tiny — so the per-class mechanism was removed along with it.

**The budget is tolerant up to itself and strict past it**, measured by
delaying the mocked responses:

| Delay on the three good HEADs | Result |
|---|---|
| 120 ms (the disturbance that reddened seven tests before this change) | 15 passed |
| 1.5 s | 15 passed |
| 2.5 s (past the budget) | 7 failed |

**Three bounds on the number, and one pin that it reaches the engine.** The
first draft of the guard asserted `engine._IMAGE_HEAD_BUDGET_S ==
_HEAD_BUDGET_S` **and nothing else**, which stays true whatever the constant
becomes; a mutation raising it left the file green and merely slow.
`TestTheBudgetIsNeitherRacedNorInert` now bounds the number three ways — a
floor, a ceiling, and the margin against `_HANG_S` — and keeps that equality as
what it actually is: not a bound, but the only assertion that fails when the
fixture stops reaching the engine. The ceiling reads the shipped default off
`api.crawler.engine` rather than repeating `10.0`, so `docs/thresholds.md`
keeps owning that number. Each mutation is caught by exactly the guard written
for it:

| Mutation | Fails |
|---|---|
| budget back to 0.1 s | `test_the_budget_is_far_above_the_work_it_times` |
| budget raised to the production 10 s | `test_the_budget_still_expires_before_the_slow_host_answers`, `test_the_budget_stays_below_the_production_default` |
| the engine's shipped default lowered to 1 s | `test_the_budget_stays_below_the_production_default` |
| fixture applies nothing | `test_the_fixture_applies_the_module_budget` |

**Behavioural sensitivity is unchanged.** Restoring the all-or-nothing
`wait_for(gather(...))` shape reddens the same three cases as before —
`test_a_hanging_host_leaves_the_other_sizes_intact`,
`test_a_hanging_host_does_not_hide_three_oversized_images`,
`test_the_pass_reports_what_it_attempted_and_answered`. Making the HEAD pass
contribute no metadata at all reddens all eight completion-dependent cases, so
they still detect a pass that stops completing. The narrower mutation that
keeps the cache entry and nulls only `file_size` reddens seven of the eight:
`test_a_healthy_pass_reports_a_full_house` asserts the attempted and answered
counts rather than a size.

**The cost, stated.** The four partial-result cases each wait the budget out, so
the file runs in 10.7 s against 3.1 s before. That is the price of the margin,
and it is why the budget is 2.0 s and not the production 10 s: measured on a
copy with the budget at 10 s, the file takes **42.8 s**, and two of the guards
above fail there, so that extreme is a red run and not merely a slow one.

**Why a test's precondition is worth a spec section.** "The suite is green" is
the precondition for every push and the first line of every QA gate report. A
case that fails on a quarter of full-suite runs makes that statement
unverifiable: a green run stops being evidence and a red one costs a cycle to
diagnose. It cost one on §4.52, where four gates independently confirmed the
batch could not reach it.

**Tests.** `tests/test_image_head_pass_keeps_its_partials.py` (15 tests), up
from 11: three bounds on the budget plus a pin that the fixture applies it, and
the fixture simplified to one value.

### 4.54 A measured figure has one home, and a copy of one carries its key (2026-12-08)

**Scope: documentation mechanism and its test.** No crawl behaviour, issue code
or production threshold changes.

**Provenance.** Proposed in `docs/pending/2026-12-08_measured-figures-one-home.md`
(option A, one home per figure, with the marker-plus-parity-test mechanism as the
narrow escape hatch), approved 2026-12-08, folded here, and the pending file
deleted — step 1 of the per-item completion workflow in `CLAUDE.md`. The gate
on `2d1f6ed` read the empty `docs/pending/` and this section's first appearance
in one commit as a skipped approval gate, and withdrew that on the second pass
as an inference the artefacts do not settle either way.

What they do settle is narrower, and it is mine: this proposal was never
committed. Of 102 pending files in this repo's history, 75 have been deleted,
and each was added in one commit and removed in a later one — so the fold step
removes a proposal from the branch and never from history, and the usual record
exists for every completed item but this one. The first version of this
paragraph asserted the opposite, that the completion step destroys the
evidence, and the same claim went into `TODO.md` as an adjacent finding about
the workflow. Both were wrong about a mechanism `git log` answers in one
command, which is the measurement-shaped mistake this whole section is about,
made about the section itself for the second time. `TODO.md` now records the
real gap: nothing requires a proposal to be committed before it is folded.

**The defect.** A figure that was *measured* — a timing, a mutation's red count,
the size of a dependency set — was written out in prose in every document that
described the change it belonged to. Counted for §4.53 at commit `7b5568c`
across the four surfaces that describe it — its section here, its test file, its
`LEARNINGS.md` entry and its `PLAN-V4.0.md` row — every one of 11 figures was
restated outside the section that owns it. Across all four surfaces, the
canonical one included, they were stated 33 times in 55 occurrences, and
3 of the 11 appeared on all four surfaces at once. (The two counts differ
because a document may state the same figure more than once; the gap is the part
a surface count hides.) Nothing read any of them,
so a copy that disagreed with its siblings was found only by a human reading all
four side by side. The method is in
`docs/measurements/4.54-measured-figures-one-home.yml`, which also records that
the first draft of this paragraph had the figure count and the of-which count
wrong, published no occurrence count at all, got the 33 right, and was half
right on the surfaces: it gave them as a range rather than a number, and the
lower end of that range was right while the upper counted the exempt
`docs/pending/` proposal as a surface. The draft's own wording is quoted in the
declaration, which is exempt; reprinting it here reddens the suite, as it did
when this sentence first tried to. It was written from memory of the counting rather than from a
re-run of it, which is the same failure one paragraph up, committed by the
section describing it.

That is what happened. Gate after gate rejected the §4.53 batch over its
copies:

| Gate | Finding | Copies carrying the wrong value |
|---|---|---|
| 2 | a runtime figure from an earlier draft's budget published as the figure for the production one | 3 |
| 2 | "four bounds on the number" where one of the four was a fixture-wiring pin | 4 |
| 3 | a dependency-set count that belonged to a superseded draft | 5 |

The values were corrected each time. The reason four documents could disagree
was not.

**Why the existing check did not cover it.**
`tests/test_spec_test_counts_are_real.py` enforces the right rule for one claim
form — a published test count is either measured by a test or it is not
published — and its docstring scopes itself out of the document's other
integers. `TODO.md` carried the gap and named the blocker: a decision per claim
form about what the authoritative measurement is. This item is that decision,
and the answer differs by class:

| Class | Decision |
|---|---|
| A test count | Re-collected live by the existing check. Unchanged, and deliberately not declared twice. |
| A constant in code | Declared with a `code:` path and compared against the imported value. |
| A wall-clock timing | Declared, not re-measured. Asserting on the clock is the flake generator §4.53 exists to remove. |
| A mutation's red count | Declared, not re-measured. Re-running mutations in CI costs minutes per claim. |

**The mechanism.** `docs/measurements/<item>.yml` declares each figure with its
value, the spelling it takes in prose, how it was measured, when, and on what
machine. One region is the figure's canonical home — the spec section — and the
declaration also names the regions that may restate it: the test file, the
fix-log entry, the V4 explainer row. A restated figure carries its key,
`M:<key>`, immediately after the number. `_strip_separators` is the one
definition of what may stand between them: whitespace, the comment or markup
syntax the marker itself is written in (`<!--` in Markdown, `[` or `#: [` in
Python), and dash punctuation, which a document uses to set a marker off from
the value it follows.

The marker carries the identity rather than the spelling, and that is the point.
A check that hunts figure-shaped strings and compares what it captures is the
shape of `_CLAIM` in the older check, whose docstring records the cost: *"A
parity check that reads one of two spellings reports a clean class it never
looked at."* Here a rephrasing cannot hide a copy: the marker still names the
figure, and `test_a_marker_sits_beside_the_value_it_names` requires the declared
spelling to be what the marker follows, so a rewritten value reddens rather than
disappearing. Removing the marker instead is what the presence check catches.
Identity also settles the case of two figures
sharing a spelling: §4.53 has two red counts that are both "seven", and an
occurrence is satisfied by a marker for any figure spelled that way, with the
marker saying which.

**The regions are bounded, and that is not a loophole.** The documents that
describe an item here are a known, small set, so the marker checks run inside
declared regions; scanning a 6,000-line specification for a bare `10 s` would
report a figure belonging to some other item's timeout. The one check that runs
repo-wide is the superseded-value scan, which is how an *unmarked* stale copy
is caught. Its strings have to mean one thing, and nothing establishes that they
do: the test over them is a length floor, named for what it is, and breadth is
caught instead by the scan going red on a file nobody meant the first time a
spelling is declared. Two spellings were narrowed or dropped exactly that way,
and the declaration records both.

**Exemptions, each a record rather than a claim.** `docs/cycles/` quotes gate
reports verbatim, `docs/pending/` holds proposals the fold supersedes,
`docs/legacy_changelog.md` is history, `docs/measurements/` states the values —
correcting any of them would falsify the record. A pushed commit message is the
same class and cannot be edited at all.

**Mutations.** Each on a copy of the tree that keeps `.git`, each caught by the
guard written for it. The copy must keep it: the repo-wide scan reads
`git ls-files`, so in a `git archive` copy this file's repo-wide tests fail at
the control with "not a git repository" — a loud failure rather than a silent
pass, but not a usable control. How many fail is deliberately not published:
the count is one case per figure carrying a superseded spelling, so it moves
whenever a declaration gains or loses one, and the first version of this
paragraph had already carried a count across the change that invalidated it —
the same defect as §4.53's, committed inside the section fixing it.

| Mutation | Guard that catches it on its own | Prompted by |
|---|---|---|
| a superseded value reinstated in a governed file | `test_no_governed_file_states_a_superseded_value` | me |
| a marker removed from a copy | `test_a_copy_outside_the_canonical_section_carries_its_key` | me |
| the code constant changed under its declaration | `test_a_declared_code_figure_matches_the_code` | me |
| a figure stated nowhere in its canonical section | `test_a_declared_figure_appears_in_its_canonical_section` | me |
| a region anchor broken | every check that resolves that region, the anchor assertion first | me |
| the declaration emptied | `test_the_declaration_parses` | me |
| a superseded value wrapped across a line | `test_no_governed_file_states_a_superseded_value` | gate 1 |
| a declaration file deleted | `test_every_declaration_is_registered_at_its_size`, `test_the_declaration_parses` | gate 1 |
| a copy region removed from a declaration | `test_every_declaration_is_registered_at_its_size` | gate 1 |
| the retracted duplication figure written back in word form | `test_no_governed_file_states_a_superseded_value` | gate 1 |
| a stale phrase written back with its first letter capitalised | `test_no_governed_file_states_a_superseded_value` | gate 2 |
| a figure added to a declaration without registering it | `test_every_declaration_is_registered_at_its_size`, `test_the_declaration_parses`, and the figure's own canonical-section case | gate 2 |
| a figure deleted from a declaration | `test_every_declaration_is_registered_at_its_size`, `test_the_declaration_parses` | gate 2 |
| the key removed from the `docs/thresholds.md` row | `test_a_copy_outside_the_canonical_section_carries_its_key` | gate 3 |
| the key removed from the §4.37 copy | `test_a_copy_outside_the_canonical_section_carries_its_key` | gate 3 |
| a figure quoted in the check's own file | `test_a_copy_outside_the_canonical_section_carries_its_key` | gate 3 |
| a declaration registered at zero figures | `test_every_declaration_is_registered_at_its_size` | gate 3 |
| the §4.37 copy's value changed beside its intact marker | `test_a_marker_sits_beside_the_value_it_names` | gate 4 |
| the `docs/thresholds.md` row's value changed beside its intact marker | `test_a_marker_sits_beside_the_value_it_names` | gate 4 |
| a copy's value rewritten in words beside its intact marker | `test_a_marker_sits_beside_the_value_it_names` | gate 4 |
| a second, drifted copy of one figure beside its own marker, within one window of a correct copy | `test_a_marker_sits_beside_the_value_it_names` | me |
| the engine's production default changed with every document left alone | `test_a_declared_code_figure_matches_the_code` | me |
| a wrong value beside an intact marker with a correct one in the same paragraph | `test_a_marker_sits_beside_the_value_it_names` | gate 5 |
| a marker shifted off its value to the far end of its paragraph | `test_a_marker_sits_beside_the_value_it_names` | gate 5 |
| one key declared in two declarations | `test_no_key_is_declared_twice` | gate 5 |
| one key declared twice inside one declaration, which `yaml.safe_load` hides | `test_no_key_is_declared_twice` | gate 6 |
| a copy's value given a leading digit, so the declared spelling is its suffix | `test_a_marker_sits_beside_the_value_it_names` | gate 6 |
| a copy's number word prefixed, so the declared word is its suffix | `test_a_marker_sits_beside_the_value_it_names` | gate 6 |
| the same prefix written with any dash character, doubled, or non-breaking | `test_a_marker_sits_beside_the_value_it_names` | gates 7, 8 |
| a copy stating a range whose top is the declared point value | the `_bounded_left` cases | gate 8 |
| `_bounded_left` replaced with `return True` | the `_bounded_left` cases | gate 12 |
| its closed-dash rule deleted | the `_bounded_left` cases | gate 12 |
| its digit-initial exemption restored | the `_bounded_left` cases | gate 12 |
| a declared figure preceded by a decimal point, so it is a fragment of a longer number | `test_a_value_that_ends_a_longer_token_is_not_the_declared_one` | writing the cases above |
| `_is_dash` narrowed from the category to a list of forms | `test_every_dash_the_rule_accepts_is_covered_by_the_cases` | gate 12 |
| a character dropped from the separator set | `test_the_separator_set_is_pinned` and that character's own case | gates 10, 11 |

The right-hand column records which round of review prompted each mutation. The
middle column names the guard written for it, not the whole red set — cases
parametrized over a declaration redden with it, so several of these fail more
than the named test, and those counts are not published because they move with
every declaration edit.

The reports in `docs/cycles/` are the account of the review; what belongs here
is the pattern, and the pattern is two kinds of finding.

Holes in the mechanism, each closed by changing the code: a literal scan a line
wrap evaded, a registry of floors that let a deletion pass, a case-sensitive
scan, a marker check that never read a value, then a window that read the wrong
one, then a match with no left boundary, so a copy stating a multiple of its
declared figure read as correct, then a duplicate-key guard blind to a duplicate
inside one file, then that boundary closed for three dash characters where
Unicode has a category of them, then a range accepted as the point value at the
top of it, then a widening of the separator set that no test held in
place, then a hand-written list of gap forms standing in for the set, which
omitted four characters the set strips, and then the left-boundary rule itself,
which no test exercised at all: its only caller reads live copies, every live
copy satisfies it, and replacing its body with `return True` left the whole
suite green. The mutation probes that found its earlier holes all ran through
edited copies in the tree, which is evidence about the code and not a test of
it. Nothing the crawler ships was involved in any of them.

False sentences about the mechanism, which outnumbered the code holes and
outlasted them. Figures written from memory of a measurement rather than a
re-run of it. Counts of the review itself, which go stale by the next round and
were copied into four files before anyone noticed. Claims of completeness —
"no count is left anywhere" — asserted without running the search that would
have settled them. Correction after correction was written the way the thing
it corrected had been written, and the round after found it false — not every
round, and one found nothing wrong with the guard's logic at all, but often
enough that the pattern is the point; that is this item's own subject turned on
the item, and it is the reason this section now
states the rule, the mechanism and the table, and makes no claim about its own
history that a reader cannot check from what is in front of them.

The control run is green, and it was not at first: the check governs the file
that implements it, so a figure quoted in that file's own docstring reddens the
unmutated probe. That has happened each time the check was widened and the
docstring explaining the widening reached for a real figure to illustrate it.

**What this does not cover,** so a green run is not read for more than it says.
Three things, and it is silent on all of them.

A false *description* — one gate's finding was a sentence calling a wiring pin a
bound on a number. Nothing here reads prose for meaning, and a declaration
cannot make a sentence true.

A copy in a file no declaration names as a copy region: the marker checks run
inside declared regions only, so a figure restated in some fourth document is
unchecked unless the value it states is one a declaration has registered as
superseded, which the repo-wide scan does catch. `_REGISTERED` keeps a region
from being *removed* silently; it cannot know about a document nobody declared.
Two such copies were live when this item was first written, and the rule in
`CLAUDE.md` claimed they could not be: the production image-HEAD budget stood in
`docs/thresholds.md`'s row for it and again in §4.37, outside every declared
region, suite green. A gate produced them as a counterexample to the rule the
batch was shipping. Both are now declared regions carrying the key, and
`docs/thresholds.md` keeps ownership of the threshold — the marker ties its row
to the declaration compared against the code, it does not move the number's
home.

A marker written *inside* a canonical section is not checked against the value
it follows: the adjacency check walks declared copy regions, and the canonical
section is where a figure lives rather than a copy of it. No canonical section
carries a marker today, so nothing is unguarded in the repo as it stands, but a
marker added inside one would be decoration. A gate raised this twice; it is
recorded here rather than fixed because the fix would be a second traversal
guarding nothing that exists.

`tests/test_measured_figures_have_one_home.py` was the third such file: tracked,
so the superseded scan read it, but named by no declaration, so a current
spelling could sit in its docstring unmarked, and two did. Declaring the file a
copy region of both declarations is the fix. It quotes no figure today, and that
is a test rather than a resolution.

Whether a figure is *true*: wall-clock figures and mutation red counts are
declared, not re-measured. What the check guards is agreement — between a
declaration and the code it names, and between a declaration and every copy of
it, in both directions: a declared value standing without its marker, and a
marker standing without its declared value. Until gate 4 only the first of those
two directions existed, so a copy whose number had drifted simply stopped
matching the declared spelling and was never looked at; a wrong value beside an
intact marker was green. `test_a_marker_sits_beside_the_value_it_names` is the
second direction: the text a marker follows, once `_strip_separators` has
removed the whitespace, markup and dashes around it, must end with that figure's declared
spelling, bounded at both ends. A dash is read as joining what stands either
side of it only when it is written closed, as a compound number and a range
both are; written with spaces it is a clause dash, and a range written
`2.5 — 4.2` is not caught. Spacing is the only signal available, and the
stricter rule reddened a correct copy. Adjacency rather than proximity, and every
narrowing of what "beside" and "ends with" mean is a row in the table above. A
wrong measurement, consistently copied, still passes — that is the one thing no
amount of agreement can catch.

**Scope held deliberately narrow.** §4.53 is retrofitted as the worked example.
The specification's older sections come under the rule when they are next
edited; `TODO.md` records that rather than claiming the class closed.

**Tests.** `tests/test_measured_figures_have_one_home.py` (201 tests). Most of its cases are parametrized rather than written one by one — per declared figure, per figure carrying superseded spellings (every stale spelling that figure has is checked in the one case, not one case each), per figure that mirrors a code constant, per form that may stand between a value and its marker, and per dash character Unicode puts in the dash-punctuation category, which is where the bulk of the count comes from. Declaring a further item's figures adds cases to this file rather than needing new ones written.

## 5. Fix capabilities

Fixes are organised into routers; all WP-touching endpoints validate domain credentials.

### 5.1 Title fixes (`title_router.py`)
- `GET /api/fixes/predefined-codes`
- `POST /api/fixes/bulk-trim-titles`
- `POST /api/fixes/trim-title-one`

### 5.2 Heading fixes (`heading_router.py`, 6 endpoints)
- `GET /find-heading`
- `GET /analyze-heading-sources`
- `POST /change-heading-level`
- `POST /change-heading-text`
- `POST /bulk-replace-heading`
- `POST /heading-to-bold`

### 5.3 Image metadata fix (`image_router.py`)
- `GET /image-info`
- `POST /update-image-meta`
- `POST /refresh-image-from-wp`

### 5.4 Image optimization — single
Workflow A (WP existing) and Workflow B (upload local). Generates WebP formats with optional SEO keywords and GPS EXIF metadata.

### 5.5 Batch image optimization (`batch_optimizer_router.py`)
Parallel batch processing with status polling and cancel/resume capabilities.

### 5.6 Orphaned media (`orphaned_media_router.py`)
Identifies WP media library entries not referenced on any crawled page.

### 5.7 Broken-link verification & replacement (`link_router.py`)
Re-checks broken targets and auto-clears resolved issues.

### 5.8 Mark-fixed actions
Clear target URLs, surgical anchor removal, and issue resolution marking.

### 5.9 Generic inline fix
Generic single-fix dispatcher (`/apply-one`) for any fixable issue code, plus the
current-value lookup (`/wp-value`) that fills its editor. Both are called only by
`FixInlinePanel.jsx`; the contract between them is pinned by
`tests/test_inline_fix_contract.py` (P5.1, 2026-09-03).

**Field resolution is the backend's.** `apply-one` takes `{job_id, page_url, issue_code,
proposed_value}` and derives the field from `wp_shared._CODE_TO_FIELD`. It deliberately
ignores any `field` in the request body: accepting one would let a stale client bundle
write the wrong Yoast/Rank Math meta key. The **read** side is not symmetrical — the panel
still puts its own `CODE_TO_FIELD[code]` in the `/wp-value?field=` query string — so
`test_inline_fix_field_VALUES_match_the_backend_map` compares the mapped *fields*, not
just the code set. Without it, a frontend entry of `META_DESC_TOO_LONG: 'og_description'`
would show the social-share text in the editor and write it into the meta description,
silently. A code outside the map is
refused **400 `CODE_NOT_FIXABLE`** before any WordPress call; a page URL that resolves to
no post is **404 `POST_NOT_FOUND`**. The endpoint resolves the post itself and hands
`apply_fix` a complete record (`field`, `wp_post_id`, `wp_post_type`, `proposed_value`) —
`apply_fix` refuses a record missing either of the first two, so until 2026-09-03 the
endpoint built a record that could never apply and every inline fix returned
`success: false, error: "No fix spec for field ''"`.

**`/wp-value` returns `{page_url, field, current_value, predefined_value}`.** The value
key is `current_value` — the name the concept carries in `Fix.current_value`, the `fixes`
table column and `FixManager.jsx`. It was previously `value`, which no consumer read, so
the editor opened blank and the `TITLE_TOO_LONG` auto-proposal had nothing to trim. A
field outside `_FIELD_SPECS` is **400 `UNKNOWN_FIELD`** rather than a null value, so a bad
field name cannot be mistaken for an empty one.

**One-click fixes.** `predefined_value` is non-null only for the fields whose value is
predetermined rather than typed (`PREDEFINED_FIX_VALUES` — `sitemap_include`,
`schema_article_type`, reached by `NOT_IN_SITEMAP` and `JSON_LD_MISSING`). The panel
switches to its one-click branch on that key. Previously the branch was reachable only
through a `predefinedValue` prop that the sole call site (`Results.jsx`) never passed, so
those two codes opened an empty textarea and then failed `apply_fix`'s empty-value guard.
`apply-one` fills a blank proposal from `PREDEFINED_FIX_VALUES` **keyed on the field**, so
the substitution can never rescue a blank `seo_title` or `meta_description` — writing an
empty string to a free-text field would silently clear live content, and that guard
stands. The substitution lives in the **endpoint**, not in the shared `apply_fix`: that
function is also the batch path (`fix_manager_router` applies stored rows whose
`proposed_value` an operator can clear via `PATCH /api/fixes/{fix_id}`), and there a blank
must keep meaning "do not apply" rather than silently reverting to the default.

The vitest mocks for `/wp-value` are built from one fixture
(`frontend/src/test/wpValueResponse.js`) whose key set is pinned to the live endpoint by
`test_the_vitest_fixture_matches_the_endpoint`. Before this, each vitest case hand-wrote
its own mock from the component, so seven green tests asserted the shape of a response the
server did not send (LEARNINGS P27).

> **A single-page scan declares its scope (P6.1, 2026-09-04).** `/scan-page` creates a real job
> and sends the caller to `/results/{job_id}`, so a one-page audit renders on the same panel as a
> full crawl — and scored 100 with nothing saying that the 25 codes carrying `needs_full_crawl`
> could not run. `health_score_basis` did not merely omit that: it asserted `categories_unscored:
> []` and `comparable: true`, because it reasons about analysis *categories* and a single-page
> scan runs every category over one page.
>
> The basis now carries `page_scope` (`single_page` | `site`) and `pages_scored`. `comparable`
> keeps its existing meaning — the category sets match — and `/comparison` reads the new fields
> for a fourth refusal beside `info_detail`, the emission version and the category basis: scopes
> differ, or both are single-page of different URLs. **Two scans of the same page stay
> comparable** — that is the rescan before/after, the one comparison this scope supports, and a
> blanket ban would have broken it. Without the guard a one-page scan reported a **+4 improvement**
> against a ten-page crawl of the same site.
>
> `get_summary` carries `checks_not_run` and `checks_not_run_reason` **only for a single-page
> job**: `[]` on a full crawl would be one more field claiming nothing was skipped, the failure
> this repo has hit twice (`info_excluded: 0`, `categories_unscored: []`). Both come from
> `registry.checks_a_single_page_scan_cannot_run()` and `registry.CHECKS_NOT_RUN_REASON` — one
> home beside the flag they derive from, after the independent gate found the first
> implementation had re-derived the list and re-worded the sentence inside the store. Results
> states the count and names the codes behind a disclosure.

> **The performance ingest holds out what it could not join, and folds what it can (P6.3,
> 2026-09-04).** `match_key` deliberately folds www/scheme/trailing-slash, so a GSC domain
> property routinely resolves several source URLs onto one crawled page. Both ingest paths wrote
> those as separate records under one storage key, and the ledger's `ON CONFLICT` overwrites the
> GSC columns — so a page that earned 150 clicks stored 50. `/api/gsc/ingest` additionally
> persisted URLs matching no crawled page under their raw form, a key page-priority never reads,
> and counted them in `ingested`, so a wholly failed join returned the same shape as a perfect
> one.
>
> `perf_join.fold_performance_rows` is the one implementation, used by both paths. **Counts add**
> (two URL variants are two slices of one page's traffic); **rates are recomputed from the summed
> parts, never averaged** (averaging weights a 10-impression row equally with a 10,000-impression
> one); **average position is impression-weighted** (an unweighted mean says a page ranking 5th
> for its main query and 90th for one stray impression averages 47.5); **a field no source
> carried stays `None`**, so "unmeasured" is not written as 0.
>
> `ga4_engagement_rate_mo` is `float | None` and reports `None` when its denominator is zero.
> `gsc_ctr_mo` and `gsc_avg_position_mo` are bare floats that every consumer does arithmetic on,
> so they keep `0.0` in that case; widening them is a contract change (TODO P6.3b), and a test
> pins the current value so it reads as a decision rather than an oversight.
>
> `/api/gsc/ingest` returns the shape its sibling already returned: `received` (URLs the API
> gave), `matched` (of those, URLs resolving to a crawled page), `ingested` (ledger rows
> written — fewer than `matched` when URLs fold), `unmatched_urls`, `invalid_urls`, and
> `folded_urls` (storage key → the URLs that collapsed onto it, only where more than one did; a
> fold of one is not a fold). Unmatched rows are held out, not stored.
>
> **The rows written under raw URLs before this change were re-keyed (2026-09-05).** They were
> deferred as *"invisible rather than wrong"*, and that reasoning was never measured. Measured,
> it was half true: of 344 distinct ledger URLs, 37 were already on the crawled-page key, 65
> genuinely matched no crawled page, and **242 were GSC data for pages that exist in the crawl**,
> stored under the raw spelling while the pages were keyed without the trailing slash. Striking
> distance, page-priority and the Authority Matrix all look rows up by the crawled page's exact
> URL, so the app held that data and showed none of it — invisible, and wrong.
>
> `scripts/migrate_rekey_performance_ledger.py` re-points each recoverable row onto the
> crawled-page key. It **never deletes**: a row is re-keyed or left alone. The 65 unmatched rows
> are left alone — nothing establishes which page they belong to, and inventing a key is a
> fabrication. Where a re-key lands on an occupied `(url, period)` the rows **merge** through
> `fold_performance_rows`, the same implementation the ingest paths use, because two rows for one
> page in one period are two slices of it. `created_at` is settled as the earliest of the merged
> rows (a first-seen date) and `last_technical_improvement_at` as the latest.
>
> Where several crawled spellings share a `match_key` — three such keys in the development store
> — the target is **the spelling the most crawled pages use**, ties broken shortest-then-
> lexicographic. The first implementation took whichever spelling the cursor yielded last, and
> the dry run's sample is what exposed it: it had chosen `https://www.livingsystems.ca` (3 jobs)
> over `https://livingsystems.ca/` (65 jobs, and the form ND3/LR canonicalised to), which would
> have sent the home page's performance data to the spelling almost nothing reads.
>
> The script is **dry-run by default**, prints its counts and a sample before writing, backs the
> database up before `--apply` and refuses to proceed if the backup fails, and is idempotent.
> Applied to the development store: 395 rows re-keyed onto 394 keys, 9 merges, clicks and
> impressions conserved exactly (968 / 128,097), and ledger rows a consumer can read rose from
> **60 to 445**.
>
> The bundle path's read-merge — a bundle is authoritative only for the sections it carries (P8)
> — runs **after** the fold, once per folded row. Running it per page, as it did, would carry a
> stored value forward onto each folding URL and then sum it once per URL: 40 sessions became 80.

> **Phase 8 — engineering debt with no user symptom (2026-09-04).** Four changes with no
> visible defect, and each turned out to have one underneath.
>
> **Fix Focus writes are transactional.** Every mutation was load → change in memory →
> `update_job(fix_focus=whole_snapshot)`, so the blob was the unit of the write and the whole
> blob was what got lost: two panels un-ticking different items left one restored.
> `store.mutate_fix_focus` does the read-modify-write inside `BEGIN IMMEDIATE`, handing the
> mutation the *current* snapshot. `verify-page` re-crawls **before** taking the lock, and
> `regenerate` merges inside it — a rebuild that carries ticks forward has something to lose,
> unlike a first build.
>
> **A stacked-link group is reported from the innermost card that contains it**, not the
> innermost card the ancestor walk reached first. Containers are visited deepest-first and an
> ancestor is skipped for an href a descendant claimed, which also stops the double-report by
> rule rather than by the `non_card_classes` list.
>
> **`page_size_limit_kb` has one home.** The engine's default resolves from
> `registry._DEFAULT_PAGE_SIZE_LIMIT_KB` through a `default_factory` — a plain default argument
> is evaluated once at import and is still a copy — and the two docs that quote 300 are pinned
> to the constant by a test. `cryptography` moved 48 → 50.0.1 on evidence: a green suite plus a
> Fernet encrypt/decrypt through the real credential path, verified on a fresh 3.11 install.
>
> **The ledger stores the queries it is given.** `performance_ledger.gsc_top_queries` holds
> `{query, impressions}` from a bundle's `top_queries`, folded by the same rule as every other
> count (impressions per query add). Striking distance reads the ledger first and the scan-time
> priority seed second, so a job that ingested performance data but uploaded no CSV can now name
> a target query; `deferred` no longer claims those queries were dropped.

> **The deferral sweep — three hand-kept copies, retired (2026-09-05).** Each was a list
> maintained beside the thing it described, agreeing with it by convention alone.
>
> **`PHASE_1_CATEGORIES` is derived from the catalogue**, not hand-kept. It carried `duplicate`
> long after CLN1 established no checker emits it, so `get_summary` seeded a per-category counter
> that could only ever report 0. Two tests assert both directions — no member without a code, no
> code without a member — plus a third naming categories the product has always emitted, because
> an empty derivation would satisfy both parity assertions for the worst possible reason. The
> CSV export's `phase` column is constant `"1"` (Phase 2 is unbuilt), which was true before this
> change and is recorded in TODO rather than fixed inside a hygiene sweep.
>
> **Every catalogue `severity` literal is pinned to `severity_from_impact(derive_impact(code))`.**
> `make_issue` derives severity at runtime, and the existing parity test pins the *frontend* help
> entry, so all but one of the stored literals (169 of the 170 codes there were
> at the time) were unchecked and a drifted one would have been silent.
>
> **The image dimension pass's measurable floor is asserted as arithmetic**, not by a clock:
> `CONCURRENCY x floor(BUDGET_S / TIMEOUT_S)` = 30 against a cap of 150, so the pass is designed
> to fall short and `images_measured` / `images_measurable` are load-bearing. A test reads the
> four values out of `docs/thresholds.md` and compares them to the live constants, so neither the
> numbers nor the prose can move alone. Timing assertions were deliberately avoided — one turned
> CI intermittently red two days earlier.
>
> **The unused `React` import** left by the automatic JSX transform was removed from 23 files.
> 27 components already shipped without it.

### 5.10 Verified links (`/api/verified-links`)
Mark external URLs as known-good to bypass bot-blocking skipped lists.

### 5.11 llms.txt generation
Generate or retrieve curated `/llms.txt` content from crawl data.

### 5.11b Panel explainers (V4, P7.1 — 2026-09-04)

Every major non-issue tool carries the same five-part explainer the 174 issue codes carry:
**what it is · why it's useful · good vs bad · how it can mislead · how to use**. The labels
live once in `frontend/src/components/PanelExplainer.jsx`; the copy lives once in
`frontend/src/data/panelHelp.json`, keyed by panel id. Nine panels are registered.

The component takes the **copy, not the affordance** — how a panel reveals help is a per-panel
judgement (`GSCInsightsPanel` renders immediately because it is a connect-first screen with
nothing else on it; the modals hide behind "What is this?" so they do not bury the result the
user opened them for), while what it says is a contract.

Before this there were **five** hand-written copies in two forms, and their labels had already
diverged — `FixFocusPanel` said "Why it matters" / "Good vs. bad" / "How to use it" where the
others said "Why it's useful" / "Good vs bad" / "How to use". Four tools that change a
nonprofit's site (`FaqSchemaModal`, `GeoSettingsModal`, `ImageAnalysisPanel`,
`BatchOptimizePanel`) had none at all.

`tests/test_panel_help_completeness.py` pins: all five parts present and non-trivial; the
`misleading` field has substance (a paired adversarial test proves the substance check can
reject, so it is a guard rather than a green light); `misleading` is not a restatement of
`what`; no file outside `PanelExplainer.jsx` spells the labels; and rendered ids and registered
ids are the **same set** in both directions — an unrenderable id renders blank silently, and an
unrendered entry is copy nobody will read. The vitest additionally asserts the specific
batch-optimisation sentence, not merely that an explainer rendered.

Two migrated entries (`geo-faq`, `entity-schema`) had their `misleading` field **sharpened
rather than copied verbatim**: the pre-existing inline wording would not have passed the new
substance check, so rewriting it was a condition of the migration being honest rather than a
change of meaning.

### 5.12 Schema Generation & Suggestions
**Generate-and-suggest features (No direct WP mutation):**
- **FAQ Generator (`POST /api/ai/geo-faq`):** Produces Schema.org `FAQPage` JSON-LD to capture long-tail, high-intent queries. Uses a hybrid engine with a deterministic template default and an opt-in `AIRouter` enrichment mode. Enforces a ≥6-word rule for all generated queries.
- **Entity Schema Factory (`POST /api/geo/entity-schema`):** Deterministically constructs a nested `Organization -> Service -> FAQPage` JSON-LD block linking the organisation to its authoritative entity via `sameAs` (e.g. Wikipedia URL sourced from `GeoConfig`).
- **Page FAQ Schema Generator (`POST /api/ai/faq-schema`):** Generates ready-to-paste Schema.org `FAQPage` JSON-LD for a single crawled page from its actual on-page Q&A. `generate_faqpage_schema` (`api/services/faq_schema_generator.py`) builds the schema only from answers present in the HTML — the page is re-fetched (SSRF-safe) and re-extracted via `_extract_faq_blocks` because answer text is not persisted in the crawl. Copy/export only; never writes to WordPress; refuses (`refused: true`) rather than fabricating when answers are JS-only. Request `{job_id, page_url}` → `{jsonld, question_count, refused, reason}`. → `tests/test_faq_schema_generator.py`

---

## 6. AI capabilities

All AI provider calls execute strictly through the centralized **`AIRouter` singleton** (`api/services/ai_router.py`), ensuring unified identity-based key resolution, usage tracking, and multi-provider fallback.

### 6.1 Content Quality Advisor (`/api/ai/advisor`)

Routes via `AIRouter.call_text` to evaluate a page across 6 properties:
1. Source Fidelity
2. Factual Grounding
3. Self-Containment
4. Structural Fitness
5. Authority Signals
6. Honest Placeholder Use

**Acceptance criteria:**
- Every finding cites specific page text.
- No scoring, qualitative findings only.
- Returns a markdown report rendered deterministically from the JSON response.
- **Entity Validation:** If a `GeoConfig` is injected into the payload, an `ENTITY VALIDATION CONTEXT` block automatically prepends to the LLM system prompt. The LLM validates `org_name`, `primary_location`, `location_pool`, and `topic_entities` against the page content.

### 6.2 Content Rewriter (`/api/ai/rewriter`, `/api/ai/rewrite-url`)

Takes `content` + `prompt`, returns one rewrite via a single `AIRouter.call_text` execution with temperature 0.2.

### 6.3 Image AI analysis

- `POST /api/ai/image/analyze-geo` — GEO-optimized alt-text + long description using `AIRouter.call_vision`. Securely fetches image bytes internally using an SSRF-safe client.
- `POST /api/ai/image/apply-geo-metadata` — applies GEO metadata to WP.

### 6.4 Executive summary (`GET /api/crawl/{id}/executive-summary`)

3–5 sentence plain-language narrative for the PDF report.

### 6.5 Citation ingestion (`POST /api/jobs/{job_id}/ai-citations`)

Receiving endpoint for a sibling tool that produces per-URL AI citation data. Normalizes URLs to safely match crawler outputs, records `ai_citation_count_30d` and `ai_citation_engines` directly to `CrawledPage` models. Powers the `AI_CITED_PAGE` and `AI_HIGH_VALUE_UNCITED` heuristics.

### 6.6 Token usage tracking & Aggregation (`/api/ai/usage/stats`)

- **Persistence:** Every successful or failed AIRouter call is reliably tracked via the async `UsageLogger`, which records task types, execution status, input/output tokens, and cost estimates to the `ai_usage` SQLite table.
- **Pricing Service:** `PriceLookup` (`api/services/ai_pricing.py`) computes execution costs deterministically using `decimal.Decimal` per 1M-token pricing tables, protecting upstream drivers from float inaccuracy.
- **Aggregation API:** `GET /api/ai/stats` provides time-bounded (max 90-day) usage summaries, aggregating total spend, call successes vs. failures, and detailed provider/model breakdowns.

### 6.7 Issue-aware AI Suggestion (`/api/ai/analyze` — `issue_advisor` type)

Per-issue AI text suggestion button in the Page Audit. Only appears on issue codes where AI can write improved text (26 codes: title, meta, OG, headings, alt text, anchors, thin content, schema, and select AI-readiness codes).

**Analysis type:** `issue_advisor` — added to `PROMPT_LIBRARY` in `api/services/ai_analyzer.py`. Takes `issue_code`, `issue_description`, and `extra_context` (image URL, current alt, link URL, H2 list, H1 topic — forwarded from issue `extra` fields). Returns `{suggested_text, why, where_to_apply}` JSON.

**Eligibility set:** `_AI_TEXT_SUGGESTION_CODES` in `api/routers/ai.py` — 26 codes. Requests with out-of-scope codes are rejected immediately with an error response.

**Frontend:** `AI_TEXT_SUGGESTION_CODES` set in `Results.jsx` gates the `✨ AI Suggestion` button per issue card. On response, renders three labelled fields (Suggested text + Copy, Why, Where to apply) instead of a raw blob.

**AI Readiness codes included:** `SCHEMA_ORG_MISSING`, `CONVERSATIONAL_H2_MISSING`, `QUERY_COVERAGE_WEAK`. `CITATIONS_MISSING_SUBSTANTIAL_CONTENT` is excluded (AI cannot invent real citations).

### 6.8 Contextual help icons — Page Audit

Every section header and every issue card in the Page Audit panel shows a visible `?` icon.

**Section-level help:** `CollapsibleSection` accepts a `helpContent` prop `{what, why, how}`. A `?` button after the section title toggles an inline blue panel. Content lives in `frontend/src/data/sectionHelp.js` (four entries: `page_metadata`, `headings_structure`, `issues_found`, `ai_recommendations`). `AIRecommendationsPanel` has its own inline `?` button using the same pattern.

**Issue-level help:** `?` button added to the IssueCard header row (between Fix button and `···`), always visible when help content exists for the code. Clicking toggles `showHelp` — same state used by the "Show Help" action in `···`. Source content: `issueHelp.js` (140 entries, unchanged).

### 6.9 Page-priority work queue (`GET /api/crawl/{job_id}/page-priority`)

Ranks a job's crawled pages into a prioritised work queue by the Authority
Matrix (§4.8): Vulnerable Stars first, then Traffic Decay / Staleness, then
worst-health, with Hidden Gems surfaced as opportunities. Per-page health is
computed via the canonical capped-and-suppressed model (`compute_page_health`,
R5.0) rather than a raw impact sum. `refresh_trigger.rank_pages` performs the
ordering, and `evaluate_refresh` produces each page's review flag; the queue
works with **or without** GSC data — a page with no Performance Ledger records
is ranked by health alone. Returns `{pages: [{url, health_score, gsc,
review_flag: {flagged, reasons}}], total}`, where `gsc` carries
`{clicks, impressions, ctr, position, conversions}` (conversions `None` when
unknown). → `tests/test_page_priority.py`

**Within-bucket ordering (PW, 2026-08-14).** The Authority-Matrix bucket is the primary key
(needs-work-first). WITHIN a bucket, pages are ordered by descending **clicks**, then descending
**conversions** (tiebreak), then worst health, then url — the full key is
`(bucket, −clicks, −conversions, health, url)`. Clicks lead (PW-D1): a high-click page is
high-value whether a journey entry point or an underperformer. With no GSC data every traffic key
is `(0, 0)`, so the order collapses to the prior health-only ordering — unchanged for non-GSC
scans. Conversions come from `ga4_conversions_mo` (the GSC upload's `inquiries`, §6.12);
`None`→`0` for the sort only (the stored/displayed value keeps `None`). Surfaced as a **Conv.**
column in the panel. → `tests/test_refresh_trigger.py::TestRankPagesPW`,
`tests/test_crawl_router_contracts.py::TestPagePriorityConversions`, `frontend`:
`PagePriorityPanel.test.jsx`. *(Spec: supersedes pending `2026-08-14_traffic-conversion-weighted-priority.md`.)*

**Frontend — Hide control.** The Page Priority panel's loaded-state action is a **Hide**
button that collapses and clears the ranked table; re-opening the panel re-ranks from the
current crawl. (It replaced a misleading "Refresh" button that only re-displayed the same
crawl's numbers without re-scanning.) → `frontend`: `PagePriority.test.jsx` "Hide collapses".

### 6.9b Striking-distance pages (PB3, Phase 4 U4.1, 2026-09-02)

`GET /api/crawl/{job_id}/striking-distance` (`api/services/striking_distance.py`) lists the
crawled pages whose latest Performance Ledger row ranks inside the band (5–15) with at least the
impressions floor (50) — config in `api/config/striking_distance.json`, recorded in
`docs/thresholds.md`. Each row carries position, impressions, clicks, the page's health score
(at the job's `info_detail`), `target_query` from the job's stored GSC priority seed (the
ledger holds no queries; `null` rather than invented), and a one-sentence `rewrite_brief` for
the Content Rewriter. `basis` says why a list is empty (no ledger vs nothing in band — P31).
Surface: `StrikingDistancePanel` on the Summary tab with **Open page** (the Page Audit, where
the rewriter lives) and **Copy brief**. No auto-rewrite. → `tests/test_striking_distance.py`.

### 6.9c Re-check all pages in place (Phase 4 U4.3)

`POST /api/crawl/{job_id}/recheck-all` re-fetches every stored page of a finished job through
`rescan_url` — the one hardened single-page path — sequentially, honouring `crawl_delay_ms`, as a
background task; `GET …/recheck-all/status` reports progress from an in-process table (lost on
restart by design; each page's findings are written as it goes). 409 while the job or another
re-check runs. Distinct from Rescan (Journey A2): Rescan is a new crawl comparable to the old
one; re-check updates this job without discovering new pages. The politeness guard works both
ways: a re-check refuses while a crawl of the host runs, and `/start` / `/rescan` refuse while
a re-check of the host runs. Surface: **Re-check all pages** in the Results header, polling
every 2 s and refreshing the summary (and the compare card and striking-distance list, keyed on
the score) when done.
→ `tests/test_recheck_all.py`.

### 6.10 AI-error contract (P14) and Connections panel

**Error contract.** `analyze_with_ai` (`api/services/ai_analyzer.py`) and `geo_llm._call_llm`
**raise a typed `AIAnalysisError`** on any provider failure (auth error, API error, missing
prompt-context key) — they never return an error-sentinel string as content. Every caller
catches it and routes to its error channel: `/api/ai/analyze` → 503, `/page-advisor` /
`/site-advisor` → `{error}` field, and the `crawl.py` executive-summary path skips (never caches
the error onto the job). The former `str.startswith` sentinel checks and
`geo_llm._is_ai_error`/`_ERROR_PREFIXES` were deleted. → `tests/test_ai_test_endpoint.py`,
adversarial "provider error never appears as content" tests. *(Spec:
`docs/pending/OLD/2026-07-06_p14-ai-error-contract.md`.)*

**Connections panel.** A `ConnectionsPanel` modal (opened from the Results header, alongside
Display Settings / GEO) lets the operator verify the two external integrations without leaving
the results view. No new endpoints were added; both reuse existing bearer-auth GET routes.

- **Test LLM — `GET /api/ai/test`.** Runs a real round-trip against the configured provider.
  Response contract: `{success: bool, message: str}` plus `{sample}` on success. The former
  `api_key_read` diagnostic field was **dropped** from the response. → `tests/test_ai_test_endpoint.py`.
- **Test GSC — `GET /api/gsc/status`.** Reports connection state. Response contract:
  `{connected: bool, properties: [...], configured: bool}`. `configured: true` is returned on all
  three 200 paths (no-creds, success, except-fallback); the `_require_gsc_configured()` 503 path
  (GSC env not configured) maps to `configured: false` on the client, so the panel distinguishes
  configured-but-unlinked (shows **Connect**) from genuinely-not-configured (quiet empty state).
  GSC is linked **app-wide, one-time** via the OAuth `Connect` flow (§4.8). →
  `tests/test_gsc_integration.py::TestGscStatus::test_status_response_contract_fields`.
  *(Spec: `docs/pending/OLD/2026-07-06_connections-panel.md`,
  `docs/pending/OLD/2026-07-06_ui-and-detection-fixes.md`.)*

### 6.11 Fix Focus — curated priority-fix checklist (2026-08-13)

A finite, tickable worklist distinct from the read-only Top-10-Pages / Top-Priority summaries.
Built from the job's **already-stored** issues (no re-crawl), split into two focuses — **SEO**
and **AI/GEO** — grouped by page and capped at **10 pages per focus**, ordered by summed
`priority_rank`. It is **saved with the crawl** (a `fix_focus` JSON blob on the job, mirroring
`geo_report`) so it returns without re-scanning, and each page can be re-scanned to verify.

- **Bucketing (FF1).** `focus_bucket(category, code)` (`registry.py`) is the single source of
  truth: GEO = `AGENT_READINESS_CATEGORIES` (`ai_readiness`, `rendering`, `semantic_html`) ∪
  `AGENT_READINESS_EXTRA_CODES` (`PLACEHOLDER_LINK`, `WRONG_PLACEHOLDER_LINK`); SEO is the
  complement. `job_store_base` **imports** the same set (Agent Health and Fix Focus can't drift —
  `test_ff1c_focus_bucket_single_source`).
- **Selection (FF2).** Only page-scoped issues at or above `FIX_FOCUS_MIN_IMPACT` (4, warning+);
  deduped by `(page_url, issue_code)`; the 10-page cap announces the drop
  (`pages_total`/`pages_shown`/`items_hidden` — no silent truncation).
- **Persistence (FF3).** The snapshot is frozen on first `GET` and persisted; each item carries a
  `status ∈ {open, checked, verified, still_present}`. `update_job` now JSON-encodes dict blobs on
  **both** SQLite and Redis (previously Redis `str()`-repr'd a dict — a latent bug fixed here).
- **Endpoints (FF4/FF5).** `GET /api/crawl/{id}/fix-focus` (generate+persist),
  `POST …/fix-focus/check` (reversible toggle), `POST …/fix-focus/regenerate` (rebuild,
  preserving checked/verified state for surviving items), `POST …/fix-focus/verify-page` (reuses
  the existing `rescan-url` path — one hardened fetch — then reconciles from the **absolute**
  current issue set: a code still seen → `still_present`, otherwise → `verified`; new codes →
  `newly_found`, surfaced but not injected into the frozen list). A page returning HTTP ≥ 400 is
  **not** reconciled (`reconciled:false`) so an erroring page never false-verifies.
- **Frontend.** A **Fix Focus** tab in Results renders both focuses with checkboxes, a per-page
  **Verify** button, and **Regenerate**; toggle/verify failures surface in the panel's error
  state. Fix Focus is **also** surfaced on the **Summary** dashboard, in a responsive row
  immediately after the Top 5 Priority Fixes panel, beside a **Fix Focus Items Help** panel
  (`FixFocusItemsHelp.jsx`) — a deduped glossary that explains each DISTINCT issue code on the
  list exactly once (across SEO+GEO and across pages). Each entry is **titled with the same
  label the checklist shows** (`human_description`) so it lines up with its checklist item, with
  the "what it is" + fix body from `issueHelp.js` keyed by code (title falls back to the
  `issueHelp` title, then the code); the list is ordered **A–Z** by that label for quick lookup.
  → `tests/test_fix_focus.py`,
  `tests/test_crawl_router_contracts.py::TestFixFocusEndpoints`, `frontend`:
  `FixFocusPanel.test.jsx`, `FixFocusItemsHelp.test.jsx`. *(Spec: this section supersedes the
  pending micro-specs `2026-08-13_fix-focus-checklist.md` and `2026-08-13_fix-focus-summary-and-help.md`.)*

**Third state (Phase 4 U4.5, 2026-09-02).** `apply_verify` takes `unchecked_codes` — the
re-scan's `carried_over_codes` (the `needs_full_crawl` set) — and marks those items
`not_checked`: neither verified nor still present, because the single-page path never looked.
Before this the snapshot wrote `still_present` for codes it had not evaluated (D5 sweep
finding). A tick the user made survives (`checked` is their claim, not the scan's; the item
carries `rechecked: "not_checked"` beside it) and Regenerate preserves it. The panel shows
"not re-checked" in amber. → `tests/test_fix_focus.py::test_u45_*`.

### 6.12 GSC priority upload — seed the crawl + rank by Search Console (2026-08-14)

An **optional, user-uploaded** hand-off from the sibling GSC reporting app. On the scan-start
screen the user may attach that app's `priority_pages.json`; the browser reads and JSON-parses it
and embeds the object in the `POST /api/crawl/start` body as `gsc_priority` (the hosted server
never reads the user's disk). No file → a normal scan, unchanged. **ONE file drives both flows.**

- **Contract (reconciled to the real produced file).** Per page: `url` (absolute), `clicks`,
  `impressions`, `avg_position`, `inquiries`, `top_queries[]` (strings); top level `generated_for`,
  `site` (bare host). `api/services/gsc_priority.py::parse_priority_upload` domain-guards each URL
  against the scan target (`is_same_domain`), holds out off-domain/blank rows and **announces
  "seeded N of M"** (P2), coerces stringy numbers, rejects a file another tool stamped
  (`generated_for` ≠ "talkingtoad") or one with no in-domain page (422 `INVALID_PRIORITY_FILE`).
  `inquiries` is **nullable** → `ga4_conversions_mo` (absent ≠ measured zero, P2).
- **(ii) crawl seed.** The ranked `pages[].url` list is passed to the engine as `priority_urls`
  and **fronted in the frontier right after the homepage, before sitemap URLs** — advisory:
  same-domain, in-scope, deduped, subject to the identical robots/SSRF/`max_pages` guards as any
  URL; `single_page` skips it. A seed ≥ `max_pages` would silently restrict the crawl, so `/start`
  emits a loud scope note (D-N1: seed **orders**, never restricts).
- **(i) ranking.** After the crawl, `build_ledger_records` joins the seed's per-page metrics onto
  crawled pages (same `match_key`/`build_crawled_key_map` as `/api/performance/ingest`) → the
  Performance Ledger (`clicks`, `impressions`, `ctr` derived, `avg_position`→`position`,
  `inquiries`→`ga4_conversions_mo`), stamped from upload time (D-N4). Page Priority then ranks with
  Search Console data. The seed persists as a `priority_seed` job blob (SQLite + Redis).
- **Deferred (v1 out of scope):** the rich `PerformanceBundle` (GA4 sessions, `conversions_by_event`,
  URL-Inspection `index_state`, GTM) — the GSC app doesn't pull those; TT reads the flat file it
  already emits, so v1 needs **no GSC-app code**. → `tests/test_priority_upload.py`,
  `tests/test_priority_upload_ledger.py`, `tests/test_crawl_priority_seed.py`, `frontend`:
  `api.test.js`. *(Spec: supersedes pending `2026-08-14_gsc-performance-handoff-plan.md`.)*

---

## 7. Reporting and export

### 7.1 PDF audit (`GET /api/crawl/{id}/export/pdf`)

Letter (8.5×11), fpdf2-generated. Sections, in order:
- Cover page with domain, health score, summary counts
- (Optional) AI executive summary
- Dashboard Summary — Health, Agent Health, and **Site Hygiene** (§7.5) when prevalence was computed, with the distinction between them printed beneath
- **Search Performance** and **Priority Pages** (§7.4) — only when the Performance Ledger holds data for the domain
- Top 10 most-affected pages — ordered by the §6.9 work queue when ledger data exists, by issue count otherwise, with a subtitle naming which
- **Systemic Defects** (§7.5) — only when a defect crosses the systemic tier
- **Remediation Roadmap** (§7.6) — owner, phase, effort and a countable "done when" per finding
- "What to Do Next" checklist — prevalence-ordered when available
- llms.txt status, Image Health (omitted when no images were collected), category sections with help text and evidence tiers
- **Scope, Method and Caveats** (§7.7) — always rendered

**Acceptance criteria:**
- AI-readiness issues display a colour-coded evidence-tier pill (Established/Reasonable proxy/Heuristic) below the issue title, powered by the issue's `confidence_label`.
- Critical issues appear in red, warnings in amber, info in blue.
- Every section that is omitted for lack of data is **named in Caveats** (§7.7). A missing section must never read as a passed check. → `tests/test_report_roadmap.py::TestOmissionsAreDisclosed`

### 7.2 Excel export (`GET /api/crawl/{id}/export/excel`)

openpyxl-generated tabbed workbook:
- Summary tab, Pages tab, Citations tab
- **Performance**, **Priority Pages**, **Prevalence** and **Roadmap** tabs, mirroring the PDF sections and uncapped where the PDF is capped
- One tab per issue category
- The "AI Readiness" sheet features an explicit **Confidence** column mapping to the AI-readiness taxonomy.

### 7.4 Search Performance and Priority Pages (E3, 2026-08-29)

`api/services/page_priority.py` holds **one** assembly used by the
`/page-priority` endpoint, the PDF and the Excel export, so the ranking cannot
exist for one surface and be absent from another (P25). Before this, the ranking
was reachable only from the API and the GUI panel while the client-facing PDF
sorted "Top 10 Pages to Fix First" by raw issue count.

- `build_page_priority(store, job_id)` — the §6.9 Authority-Matrix queue.
- `build_performance_summary(store, job_id)` — site totals (impressions, clicks,
  CTR, GA4 sessions, conversions, AI-referral sessions), the top 15 pages by
  impressions **joined to each page's health score**, and a "seen but not
  clicked" list (above-median impressions, below-average CTR). Returns `None`
  when the ledger holds nothing, so the caller omits the section and records the
  omission rather than rendering zeros that read as "no traffic".
- **Freshness (P6):** age is derived from the data's own reporting period, or
  from the producer's `source_generated_at` when supplied — never from
  `recorded_at`, which the store stamps at write time, so a three-month-old
  bundle re-imported today would otherwise read as fresh. Clamped at 0, because
  the current month's period-end is in the future.
- **The join key (`ledger_key`).** Crawled URLs and ledger URLs disagree on
  trailing slashes — the crawler normalises them away, the ledger stores what
  Search Console reported, which on WordPress carries one. An exact match joined
  **11 of 272** pages on livingsystems.ca, lost the site's biggest page entirely,
  and reported 3,717 impressions instead of 27,284. Both sides now go through
  `ledger_key` (trailing slash, `www.`, and host case ignored; path case
  preserved), and the domain candidates are collected from **every** crawled
  host, not from `pages[0]`. A join that matches nothing, or under
  `TT_PERF_JOIN_WARN_RATIO`, logs a warning — "no ledger row for this page" and
  "the key didn't match" otherwise produce identical output (P19 + P2).
- **Unknown is not zero (P2).** GA4 totals sum only pages that reported a value
  and each carries its own `*_pages_with_data` denominator; the report prints
  "not measured" rather than 0. A page with no measured CTR is never listed as
  an underperformer.

→ `tests/test_performance_report.py`, fixture `tests/fixtures/performance/livingsystems_ledger.json` (a real 555-row export).

### 7.4b Core Web Vitals (D2, 2026-08-29)

`api/services/web_vitals.py`, surfaced by `POST /api/crawl/{id}/web-vitals` —
**opt-in, post-scan, never inside the crawl** (guarded by
`tests/test_web_vitals.py::test_d2_1b_scan_never_calls_web_vitals_apis`). The
binding CrUX/PSI constraint is 100 queries per 100 seconds, so a whole-site sweep
would add minutes to every run for data that only matters where traffic is. Scope
is the top N of the §6.9 priority queue (`default_top_n` 10, hard max 25).

**Why this does not cross the producer line.** The Performance Bundle contract
says "TalkingToad does not do OAuth to Google — the producer owns acquisition."
That rule is about *account-scoped* data: reading a Search Console property needs
the owner's authorisation. CrUX and PSI are API-key gated and callable for any
public URL without touching an account — a different class.

**Field and lab are never conflated.** CrUX field data (75th percentile across
real Chrome users, 28-day window) is the **only** source that raises a finding.
PSI lab data is one synthetic run and is diagnostic context only; every rendered
row states which it is. Google is discontinuing CrUX field data *inside* the PSI
response, so field data comes from the CrUX API directly. Lighthouse has no INP
audit, and Total Blocking Time is deliberately **not** mapped onto `inp_ms`.

Three codes, field-only, category `rendering`, `Established` confidence:
`CWV_LCP_POOR` (>4.0s), `CWV_INP_POOR` (>500ms), `CWV_CLS_POOR` (>0.25) —
Google's own "poor" boundaries, in `api/config/web_vitals.json`. Only the poor
band fires; "needs improvement" is reported as a number, because flagging two
thirds of the web is noise.

Findings are **persisted** so they reach the report, the summary and the health
score. A re-run clears the job's prior CWV rows first: the measurement is a
snapshot of a rolling window, so the newest run replaces the older one and a page
that improves loses its finding rather than keeping a stale negative (P8/P1).

A 429 is **retryable, never a terminal "no data"** — quota exhaustion on page 8
of 10 must not make pages 9 and 10 look fine. A page with no CrUX record is
reported "not measured", never "good". The API key is env-only and is **scrubbed**
from every error string: Google takes it as a query parameter, so an httpx
transport error carries it into the log and the 502 body without that.

No key → the section is omitted and named in Caveats, and the E7 "Core Web Vitals
not checked" line becomes conditional on whether the collection actually ran.

**Fixture caveat (P19/P20):** the checked-in CrUX/PSI payloads are **constructed
from the documented contracts, not recorded** — no key was available and the
shared keyless PSI pool returned 429. The parsers degrade to "not measured" on an
unrecognised shape, and `TestLiveApiContract` runs against the real API as soon as
`TT_PSI_API_KEY` is set. See `tests/fixtures/web_vitals/README.md`.
→ `tests/test_web_vitals.py` (43 tests).

### 7.5 Site prevalence and Site Hygiene (E4, 2026-08-29)

`api/services/prevalence.py` measures how much of the **indexable** estate each
code touches, as a second lens beside per-page severity.

**Scoring is not affected.** `_ISSUE_SCORING`, `_CATEGORY_IMPACT_CAP`,
`compute_page_health`, `compute_impact_health`, the R3/R5 calibration and every
`_IssueSpec.severity` are unchanged, and `tests/test_prevalence.py::TestScoringUnchanged`
asserts health is byte-identical.

- Denominator is indexable pages (crawled minus noindex/robots-blocked), so a
  large noindex'd archive cannot dilute a share.
- Site-scoped and job-level codes get no entry — a share for a once-per-job code
  would read as a 0.4% problem.
- Tiers need **both** a share and a page count (§thresholds).
- **Site Hygiene** = the percentage of indexable pages carrying **no** systemic
  defect, reported *alongside* Health with both meanings stated. Health is
  per-page quality averaged; Hygiene is breadth.

  A weighted penalty sum (`100 − Σ(tier weight × share)`) was tried first and
  discarded: on livingsystems.ca nine systemic defects produced a penalty of 135
  and the score clamped to 0, which distinguishes nothing from a site with
  twenty. The coverage measure is bounded by construction, needs no arbitrary
  per-tier weight, is monotonic, and states itself in one sentence — on that
  site it reads 34, i.e. 178 of 271 indexable pages carry at least one systemic
  defect, alongside a Health score of 89. That pair is the honest description:
  individually decent pages, all sharing the same template problems.
- **`always_systemic` bypasses the share gate** (broken links are a template fix
  however few pages show them), so a systemic code can have a small footprint.
  No surface quotes a threshold percentage; each states its actual footprint.

Surfaced on `GET /api/crawl/{id}/results` (`summary.prevalence`,
`summary.systemic_count`, `summary.site_hygiene_score`), in the Results summary
panel, and as PDF/Excel sections. → `tests/test_prevalence.py`,
`frontend`: `SystemicDefects.test.jsx`.

### 7.6 Remediation Roadmap (E7, 2026-08-29)

`api/services/remediation.py` groups deduplicated findings into three phases —
Stabilise (0–30d), Repair priority pages (31–60d), Expand (61–90d) — each row
carrying **Owner**, **Impact**, **Effort**, **pages affected** and a **"done
when"**. Phase membership is derived, not decorative: Phase 1 because the defect
is systemic (§7.5), Phase 2 because it lands on a top-quartile page of the §7.4
queue. With neither data source available the section says so rather than
implying a phasing it did not apply.

Every "done when" is written to be **re-crawl assertable** ("a re-crawl reports
0 indexable pages with a missing description"), with a countable fallback for
codes carrying no override — being verifiable by re-running the tool is the one
thing TalkingToad offers that a consultant's PDF cannot.
Owners and phase labels live in `api/config/remediation_owners.json`.

`build_roadmap` returns `(items, weighted, totals)` — `totals` is the **pre-cap**
count per phase, so the PDF can print "Showing the top 12 of 40". Returning only
the capped list made that disclosure impossible (rule 6). The Excel Roadmap sheet
is called uncapped, because both the PDF and the Results issue card point the
reader there for the full list.
→ `tests/test_report_roadmap.py`.

### 7.10 Off-site authority (D1, 2026-08-29)

`api/services/offsite.py`, fed by a new `links` section on the Performance
Bundle's `site` object (`api/routers/performance.py`).

**A vendor backlink index was declined.** Semrush/Ahrefs/Moz are a recurring cost
with a per-customer key, and a per-customer key is the parked multi-tenant work
(`docs/TODO-MULTITENANT.md`). But "we cannot buy the third-party estimate" was
never the same as "off-site is out of reach": Search Console reports referring
domains, top linking sites and top linked pages for free, inside the OAuth scope
the producer app already holds. So this is a **contract extension, not an
integration** — no new vendor, no new key, no multi-tenant prerequisite.

**The join is worth more than the number**, and these three need both halves:

- **External links pointing at broken pages.** Another site links to a URL that
  404s: the link exists and its value is being discarded, and a one-hop redirect
  recovers it. Neither a backlink tool nor an analytics export can find this
  alone — it needs the crawl's broken-link set. A broken target is reported once,
  not also as earned authority; "fix the redirect" is a different action from
  "improve the page".
- **Earned authority on pages with fixable problems.** Real incoming links AND a
  low health score: the hard part is already done. A single stray link does not
  qualify (`TT_OFFSITE_MIN_INCOMING`).
- **Linked pages the site does not link to internally.** Authority that is not
  circulating.

The join uses the same `ledger_key` as E3 — an exact match silently lost 96% of
the Performance Ledger before that fix, and repeating it here would be the same
bug in a new place (P5). `pages_in_report` vs `pages_matched` makes a join failure
visible rather than silent.

Absent section → `build_offsite` returns `None`, the report omits the section, and
the E7 caveat becomes precise: Search Console link data IS included when supplied;
third-party authority scores, full backlink graphs and directory-listing
consistency are not, and it says why. → `tests/test_offsite.py` (21 tests).

**Producer dependency:** TalkingToad's half is complete and the contract accepts
the section today. The data arrives once the sibling reporting app adds the GSC
links call. → also `docs/pending/2026-08-11_performance-bundle-producer-contract.md`.

### 7.9 Page blueprints (D4, 2026-08-29)

`api/services/blueprints.py`, surfaced by `POST /api/ai/blueprints/{job_id}`
(+ `/approve`, `/reject`). Drafts a title, meta description, H1 and answer-first
lead for one page, grounded in that page's own text.

**Built as a tool with a review gate, not as a report section.** Two independent
gates guard the export: the draft must be **approved by a person**, and the
caller must pass `include_blueprints=true` — which defaults to **off**. Reasoning
recorded because it is the shape of the whole item: the report is otherwise a
record of observations where every line traces to something measured, and
generated prose makes it partly a record and partly a draft with no way for the
reader to tell which. The site this was built against is a counselling charity,
where invented copy could imply a clinical outcome or soften crisis-resource
language. The external audit that inspired this required human review of its own
drafts before publication.

**The grounding check is the feature**, and it has two tiers:

- **Verbatim floor, never relaxed.** Proper nouns, numbers, dates and money in
  the draft must appear in the source page. A capitalised word in
  sentence-initial position is dropped from a candidate first — flagging "Explore
  Bowen family systems…" marks every faithful draft unverified, and a gate that
  fires on everything is one the operator learns to click through. The trade-off
  costs the leading word of a sentence-initial name and is asserted not to cost
  recall on a fabricated one.
- **Topical overlap** on the paraphrased lead, plus a marker list for fabricated
  **stances** ("clinically proven", "accredited by") that carry no proper noun and
  no number — the class P20 says a concrete-specific gold set always misses.

An `unverified` draft is **shown with its unsupported claims listed** and cannot
be approved until a human clears them; it is never silently discarded, because
the operator needs to see what the model tried to assert. A provider failure
raises (P14) — an error message must never become draft copy. Every call routes
through `AIRouter`, so usage and cost stay centralised, and nothing in the path
touches WordPress. → `tests/test_blueprints.py` (27 tests).

### 7.8 WordPress configuration audit (D3, 2026-08-29)

**Run from the app (Phase 4 U4.4, 2026-09-02).** `WpAuditPanel` on the Summary tab posts to
`/api/wp-audit/{job_id}` and renders plugins total / active / inactive, pending updates, inactive
plugins, **WordPress Site Health rows (a `critical` styled distinctly from a `recommended`,
since `parse_site_health` preserves the status precisely so the two can be told apart), plugin
overlaps (the responsibility and the plugins claiming it) and inactive themes** (AP1–AP3,
2026-09-03 — all three had always been in the payload and reached only the PDF, so the audit's
most actionable output was invisible in the app, P25/P16), and the `not_inspected` boundary;
each block renders only when it has content, because a heading over an empty list reads as
"checked, all clear" and Site Health can simply fail to load. → `WpAuditPanel.test.jsx`, which
did not exist: the panel is the only consumer of this payload and nothing asserted it rendered
any of it. `NO_CREDENTIALS`, `DOMAIN_MISMATCH` and
`WP_AUTH_FAILED` render their message. The result is stored on the job so the PDF prints it.
Until this the route had no caller. → `tests/test_wp_audit.py::TestPanelContract`.

`api/services/wp_audit.py`, surfaced by `POST /api/wp-audit/{job_id}`.
**Read-only, opt-in, post-scan.** It reports the operational facts no crawler can
reach — inactive plugins, pending updates, two plugins claiming the same job,
and WordPress's own Site Health recommendations.

**It cannot write, and that is enforced.**
`tests/test_wp_audit.py::TestReadOnly` asserts the module and its router contain
no `post(` / `patch(` / `put(` / `delete(` call, and a behavioural test confirms
the client saw nothing but reads. This holds admin credentials to a live client
site; intent is not a property.

**It is not part of the crawl.** `engine.py`'s constraint — the scan uses HTML
and HEAD requests only, never the WordPress API — is untouched and still enforced.
That constraint is what keeps the crawl fast and keeps TalkingToad working on
non-WordPress sites.

Order of operations: domain validation → capability probe → plugin read. A
capability failure returns 403 with a named code rather than an empty audit,
because "we could not look" must never render as "nothing to report" (P2).
Themes and Site Health are best-effort — absent on some installs, and their
absence degrades the report rather than failing it.

**The REST route an audit call actually goes to (WA1–WA3, 2026-09-02).**
`WPClient.get(endpoint)` joins `{site_url}/wp-json/wp/v2/` to *endpoint*, and all
four call sites in `wp_audit.py` passed a path that already carried the
namespace — so every request went to `/wp-json/wp/v2//wp/v2/…` and 404ed. The
audit shipped 2026-09-02 and **never returned a report against a real site**.
Three rules now hold:

- **One spelling, enforced.** Endpoints are `wp/v2`-relative (`plugins`,
  `themes`, `users/me?context=edit`), and `get`/`post`/`patch`/`delete` strip a
  leading `/` and a redundant `wp/v2/` prefix, so both spellings issue the same
  request. Writing a REST route with its namespace is the natural thing to do;
  the client no longer punishes it.
- **A namespace that is not `wp/v2`.** `WPClient.get_route(route)` addresses any
  route under `/wp-json/`. Site Health lives in `wp-site-health/v1` and `get()`
  hard-codes `wp/v2`, so it was unreachable by *any* endpoint string — a
  structural fault, not a typo, hidden behind a best-effort `except`.
  `parse_site_health` also reads the shape WordPress actually sends: a
  single-test route returns one result object, not the grouped
  `{recommended, critical}` form it was written for. An **explicit** pass
  (`good`/`passed`/`ok`) is dropped; a *missing* status is WordPress asserting
  nothing and is reported, not silently discarded. And a Site Health read that
  did not happen — a security plugin or managed host blocking the namespace, as
  most do — is recorded in `not_inspected`, because the old best-effort
  `try/except` left a blocked read byte-identical to a passing one in the client
  report. The audit reads **one** of WordPress's ~20 Site Health tests, and
  `NOT_INSPECTED` says so (P31).
- **The capability probe cannot pass on a 404.** It checked
  `status_code in (401, 403)`; a 404 is neither, so the broken route sailed
  through and the audit continued as though the account had been verified. Any
  non-200 now raises and names the status — a 404 means the route is wrong or
  REST is disabled, which is not a permissions answer (P2).

→ `tests/test_wp_client_routes.py` (a real `WPClient` over a mocked transport,
asserting the exact URL — the stub in `tests/test_wp_audit.py` was keyed by the
same wrong strings the code passed, so it could only ever agree with it),
`tests/test_wp_audit.py::TestTheAuditAgainstARealClient`.

### 7.8a WordPress connection check (WA5, 2026-09-02)

`GET /api/wp/connection` — auth required, read-only, two calls: `users/me`, then
a one-row `plugins` probe. The
Connections panel tested the AI provider and Google Search Console; nothing
tested WordPress, so the first sign of a stale credential was a failed fix or a
502 from the audit. When livingsystems.ca moved its login page, every WordPress
feature broke at once and nothing in the app could say why.

It answers **200 with a state**, never an HTTP error, because *not configured*,
*credentials rejected* and *logged in but under-privileged* are three different
problems with three different fixes: `configured`, `authenticated`, `site_url`,
`user_id`, `roles`, `capabilities`, `can_run_fixes`, `can_run_wp_audit`,
`message`. `can_run_fixes` (edit_posts + edit_pages + upload_files) is separate
from `can_run_wp_audit` (manage_options) because an editor authenticates
perfectly well, runs every title/heading/image fix, and still cannot list
plugins — one green tick for both would send the operator to a button that 403s.

**It clears the session cache before running.** `WPClient.login()` returns early
on a cache hit — restoring a cookie and a nonce, never touching the password —
and that cache lives 10 hours. Without the bypass, an operator who had changed
their WordPress password would click Test connection and be told *"Connected.
This account can run the fixes and the configuration audit"* on the strength of
a cookie (P6). Every other caller wants that cache; a connection **test** must
do the round trip it claims to.

A 200 is not by itself an answer either: a cache interstitial, a WAF challenge
or a maintenance page all answer 200 with HTML, and parsing that to `{}` made
every capability read False and produced a specific, wrong, actionable verdict
about the account — in the green box. A body that is not a user object (no `id`)
is reported as "nothing was verified", the same rule WA3 applies to the audit.

`can_run_wp_audit` is **probed, not inferred** (D4, 2026-09-03): the endpoint
asks for one plugin and reports what WordPress answered. `users/me` returns
`allcaps` — the raw role map, unfiltered by `map_meta_cap` — so a role plugin or
a multisite subsite filtering `activate_plugins` produced a green tick and then a
403 from the button it had just promised (P6). A 200 alone is not a yes: the body
must be a JSON list, because a cache interstitial or WAF challenge answers 200
with HTML and the probe *overrides* the capability map, so accepting one would
turn a correct "no" into a wrong "yes". The old inference —
`activate_plugins`, falling back to `manage_options`, an explicit `false` never
overridden — remains only for an install where the probe could not be made. The
probe is issued with `expect_denial`, so its 403 (the normal answer for an
editor) does not invalidate the session or log as a rejected credential.

Domain safety: the endpoint takes no address, so with no `job_id` it can only
ever contact the site named in the credentials file. An optional `job_id` is
domain-validated, so it cannot be used to confirm credentials while looking at
another site's crawl. Rate-limited (`WP_CONNECTION_LIMIT`, 30/hour) like the
other request amplifiers. Any message forwarded from the client is scrubbed of
the stored password before it reaches the browser.
→ `tests/test_wp_connection_endpoint.py`, `ConnectionsPanel.test.jsx`.

**The login error names what it saw (WA4).** `WPClient.login` raised "Login
failed — no wordpress_logged_in cookie received. Check username and password"
for every failure. On livingsystems.ca the password was correct: the site had
moved its login page, and the stored pretty URL 302s to
`wp-login.php?sgs-token=…` — httpx replays a 302 on a POST as a GET, so the
credentials were dropped in flight and never reached WordPress. The message sent
the reader to the one thing that was not wrong (P14). It now names the URL it
posted to, states when the request was redirected and where to, quotes
WordPress's own `login_error` when present, and lists the causes it cannot
distinguish (wrong password, wrong login URL, a redirecting login URL,
two-factor/CAPTCHA) rather than asserting one. The quote is taken from the
whole `#login_error` element: the first extractor stopped at the first closing
tag, so against WordPress 6.x markup
(`<div id="login_error"><p><strong>Error:</strong> The password you entered …`)
it yielded `"Error:"` and dropped the reason — covered by a single flat fixture
written from the extractor's own expectations, which is the P32 lesson again.
The tests now use markup captured from a real WordPress 6.x login screen.

Plugin-overlap detection collapses free/premium pairs of one product first
(`families` in `api/config/wp_plugin_advice.json`): flagging Yoast against Yoast
Premium, or Duplicator against Duplicator Pro, is noise that would make the whole
section easy to dismiss (P7). Only **active** plugins can overlap.

**The boundary is declared in the output.** "Duplicator is active but has never
taken a backup" needs Duplicator's own tables; there is no generic REST surface
for plugin-internal state, and a bespoke probe per plugin is open-ended. The
report lists what it did **not** inspect, and the E7 "CMS and plugin
configuration not checked" caveat flips to a precise statement of that boundary
once the audit has run. → `tests/test_wp_audit.py` (43 tests).

### 7.7 Scope, Method and Caveats (E7, 2026-08-29)

Always rendered, including on a clean site. Records what was covered; **every
cap that actually bit**, with both numbers; **every section omitted, by name**;
the data sources and periods behind any performance figures; and what the audit
did **not** check — off-site authority, Core Web Vitals, server logs, CMS/plugin
configuration, WCAG conformance, and anything behind a login. Closes with what
each score means and the statement that none of them forecasts rankings,
traffic or revenue. A cap that did not bite is not mentioned.
→ `tests/test_report_roadmap.py::TestOmissionsAreDisclosed`.

### 7.3 CSV export

- `GET /api/crawl/{id}/export/csv` — full CSV (all issues)

---

## 8. Non-functional requirements

### 8.1 Security

- **Bearer token auth** strictly enforced on every single `/api/*` endpoint (including all AI routers and GSC).
- **Production-environment fail-closed:** app refuses to start if deployed and `AUTH_TOKEN` is empty.
- **SSRF protection:** `is_ssrf_safe()` blocks RFC1918, loopback, and link-local.
- **AIRouter Isolation:** Drivers do not contain explicit arithmetic; modules cannot bypass `AIRouter` bounds.
- **Encrypted Secrets:** OAuth tokens (GSC) and AI credentials are encrypted at rest using Fernet.

**Rate limits are bounds (Phase 1, 2026-09-02).** `api/services/rate_limiter.py` keys every
slowapi limit on the SHA-256 of the bearer token (`rate_limit_key`), falling back to the direct
one shared anonymous bucket when no token is presented (an address fallback would be
the bypass in a different costume: behind `--proxy-headers` uvicorn rewrites `request.client`
from the same header). Before this, the container's
`--forwarded-allow-ips=*` made the key the first client-supplied `X-Forwarded-For` entry, so a
token holder rotating that header got a fresh bucket per request and no limit ever fired. The
limit strings are constants (10 crawl starts, 30 exports, 60 AI analyses, 60 live page-details
per hour); `RATE_LIMIT_ENABLED` controls only `limiter.enabled`, which is how
`tests/test_rate_limits.py` switches the limiter on at runtime and observes a real 429 — the
first in the suite. A 429 carries the spec error shape (`error.code = RATE_LIMITED`) and a
`Retry-After` header. The token itself is never a storage key or a log line.

### 8.2 Performance

- Async crawl engine with concurrent fetches.
- Crawl delay configurable per job.
- `UsageLogger` utilizes an async task queue and lifespan `await_pending()` hooks so that telemetry database writes never stall critical LLM responses.
- Batch upserts for the Performance Ledger to ensure high-throughput writes.

### 8.3 Reliability

**Phase 3 (2026-09-02) — the happy path is proven, not assumed.**

- **End to end in a browser.** `frontend/e2e/happy-path.spec.js` (Playwright, CI job `e2e`)
  types the golden fixture site's URL, starts a crawl, waits through Progress to Results,
  checks a health score and a non-zero finding count, opens PDF Report and asserts the
  export response is a real PDF of non-trivial size. `frontend/playwright.config.js` starts
  the fixture site (`tests/golden_site/server.py --port 8765`), uvicorn in dev mode and Vite.
  `TT_ALLOW_LOCAL_TARGETS=1` admits loopback in `is_ssrf_safe` — loopback only, never the
  private ranges, and inert under any production marker (`tests/test_local_targets_flag.py`).
- **The image that ships is built.** CI job `docker` builds the Dockerfile and imports the
  app inside it; the pytest legs install `requirements.txt` only and copy nothing, so this
  is the one place a forgotten `COPY` or the Playwright layer fails.
- **One crawl per domain.** `_launch_crawl` refuses a second queued/running crawl of the same
  host (409 `CRAWL_IN_PROGRESS_FOR_DOMAIN`), on both doorways, so the politeness delay is
  never halved against a nonprofit's server (`tests/test_concurrent_crawl_guard.py`). A crawl
  cannot outlive its process: at startup every queued/running row is marked failed with the
  reason (`fail_orphaned_jobs`), and `/cancel` writes the cancellation directly when no live
  engine holds the cancel event — before this, a restart left the row `running`, the domain
  blocked, and cancel answered "cancelled" without writing anything
  (`tests/test_orphaned_jobs.py`). Production detection is one function, `api.env.is_production`,
  shared by the app and the fetcher's loopback flag.
- **The scan's architecture rules have tests, not placeholders**
  (`tests/test_scan_constraints.py`): every image is HEADed before any body pass and the body
  pass is bounded by `_IMAGE_DIMENSION_MAX_COUNT`; a scan never reaches image optimisation or
  the WP client; GEO endpoints refuse without configuration and make no AI call;
  `LLMS_TXT_MISSING` is emitted once at the start URL and not at all for a valid file.
- **Every route has a behavioural test** — the four that had only the 401 matrix
  (`tests/test_auth_only_routes_contracts.py`); `_AUTH_ONLY_COVERAGE` is empty.
- **PDF export options persist** per browser (`talkingtoad_pdf_opts`, defaults on corruption).


- **Test suite:** Over 1380 passing tests on `main` as of v2.6.0 baseline.
- Parity tests enforce structural synchronization among the `_CATALOGUE`, numeric scores, `issueHelp.js` metadata, and dynamically generated documentation (`issue-codes.md`).
- Contract coverage for `AIRouter` fallback configurations and multi-provider models.

### 8.4 Configurability

- **Suppressed codes:** global setting to exclude specific codes from health-score.
- **Exempt anchor URLs:** specific hrefs that should not trigger `LINK_EMPTY_ANCHOR`.
- **Ignored image patterns:** substring patterns to exclude theme images.

### 8.5 Deployment

- Backend container (Railway, Fly.io, Render, or self-hosted Docker).
- Frontend on Vercel; proxies `/api/*` to backend.
- SQLite everywhere (Railway-mounted volume in production).
- Health check endpoint returns `{"status": "ok", "version": "2.6.0"}`.

### 8.6 Stabilization & adversarial hardening (Cycles J-U, v2.6 M9.1)

Consolidated 19 vulnerabilities across the audit engine into robust regression-guards. Defenses standard across the codebase include:
- None-tolerant dict reads.
- Case-insensitive semantic equality.
- Whitespace-tolerant parsing.
- Self-link filtering in cross-page graphs.

---

## 9. Verification matrix

For each major feature, the test file(s) that prove it works:

| Feature | Primary test file(s) | Coverage notes |
|---|---|---|
| URL normalization | `tests/test_normaliser.py` | Trailing slash, bare origin = root (ND3), fragments, UTM stripping |
| robots.txt parsing | `tests/test_robots.py` | Disallow rules, wildcards, crawl-delay |
| Sitemap discovery | `tests/test_sitemap.py` | Standard, index, gzip |
| HTML parsing | `tests/test_parser.py` | Extractors, no-mutation invariant |
| Page-level issue checks | `tests/test_issue_checker.py` | 140+ codes; per-issue trigger conditions |
| Crawl engine flow | `tests/test_crawl_engine.py` | Domain boundary, external link caps |
| Job store | `tests/test_job_store.py`, `test_redis_job_store.py` | CRUD, pagination |
| API contract (core) | `tests/test_api.py` | Health, start, results |
| API contract (fixes) | `tests/test_title_router.py`, `test_heading_router.py`, `test_image_router.py`, `test_batch_optimizer.py`, `test_link_router.py` | Auth, validation, WP safeguards |
| Advisor service | `tests/test_advisor.py`, `test_advisor_routing.py`, `test_advisor_geo_injection.py` | Report rendering, GeoConfig LLM prompt injection |
| AIRouter & Pricing | `tests/test_ai_router.py`, `test_ai_pricing.py` | Singleton fallback, auth mapping, float safety |
| AI Usage Aggregation | `tests/test_usage_aggregation.py`, `test_usage_logger.py` | Token/cost math, isolation, time boundaries |
| GSC Integration | `tests/test_gsc_integration.py` | OAuth flow, API ingest, data mapping |
| Performance Ledger | `tests/test_performance_ledger.py` | Model persistence, batch upsert, lifecycle dates |
| Refresh Trigger | `tests/test_refresh_trigger.py` | Staleness and traffic decay algorithms |
| Schema Generators | `tests/test_geo_faq.py`, `test_geo_schema_integration.py` | Deterministic Schema.org builders, AI-enrichment filters |
| SSRF guards | `tests/test_fetcher.py` | 50 adversarial tests: private IPs, IPv6 mapped |
| WP fixer | `tests/test_wp_fixer.py` | Gutenberg blocks, post discovery |
| Architecture parity | `tests/test_architecture_constraints.py` | issueHelp.js ↔ _CATALOGUE; confidence labels |
| Production safety | `tests/test_production_safety.py` | _is_production detection; fail-closed |

To run the full suite locally:

```bash
./talkingtoad.sh test
```

---

## 10. Known limitations

Features either not shipped, partially working, or with documented caveats.

### 10.1 In-flight work (uncommitted on a feature branch)

- **Multi-page GEO report** — On `feature/multi-page-geo` branch.
  Frontend selects multiple pages, calls
  `GET /api/ai/geo-report/pages` (exists) and
  `POST /api/ai/geo-report` (exists, multi-page payload supported).
  Branch contains additional UI work to render results.

### 10.2 Functional but with caveats

- **AI Bot reference table is a snapshot.** Vendor user agents change.
  Table is reviewed every 6 months.
- **llms.txt has no confirmed retrieval effect.** Labelled **Heuristic** confidence.
- **PDF non-Latin character rendering.** Current Latin-1 encoding
  mangles Chinese, Arabic, Hebrew, etc. Planned upgrade to DejaVu in v3.0.
- **Batch optimizer state is in-memory.** Pauses/resumes survive within
  one backend process but not across restarts.
- **CONTENT_CLOAKING_DETECTED requires Playwright.** Silently skipped if missing.
- **STATISTICS_COUNT_LOW** and **QUOTATIONS_MISSING** evaluate a bounded 1500-word window to prevent unbounded over-counting from long footers or appendices.
- **PDF and other non-HTML documents are audited as assets, not as pages.** TalkingToad reads a PDF's internal Title and Subject and its file size; it does **not** decode the body into text. So a PDF is checked for `DOCUMENT_PROPS_MISSING`, `PDF_TOO_LARGE` and URL hygiene, and every content, metadata and markup check is skipped rather than answered from an absence (§4.18). A PDF's readability to an AI system is therefore *not evaluated*, which is not the same as passing.

### 10.3 Planned for v4.0 & Deferred Infrastructure

- **Multi-tenant Identity Model:** Currently, the system runs safely as a single-tenant deployment for nonprofits using a universal `SYSTEM_CONTEXT_ID`. Per-customer billing, session JWTs, and tenant logical isolation are explicitly **deferred** until a paid-customer launch is imminent.
- **Frontend infrastructure**: toast notification system to replace
  ~54 `alert()` calls; accessibility baseline; code-splitting for
  heavy modals.

---

## Document maintenance

- **Owner:** the development team is the canonical author; this doc is
  updated whenever shipped behaviour changes.
- **Review cadence:** at every release (each `v2.x` increment or v3.0
  release should include a doc review).
- **Source-of-truth precedence:** when this doc and code disagree, the
  code wins — file a discrepancy issue. Acceptance criteria here that
  the code violates are bugs.
- **Related docs:** see `docs/README.md` for the full documentation
  index.

*Last updated: 2026-06-01. Reflects `main` at tag `v2.6.0`.*
