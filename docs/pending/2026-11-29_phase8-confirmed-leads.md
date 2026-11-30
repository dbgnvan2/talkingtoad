---
status: pending
date: 2026-11-29
phase: 8 of docs/pending/2026-11-28_dashboard-accuracy-remediation.md
---

# Phase 8 — the review's §8 leads, confirmed

## 1. What this is

§13 of the approved remediation spec defines Phase 8 as:

> the review's §8 leads — confirm each before fixing; any that survives
> confirmation gets its own `docs/pending/` entry

`CODE-REVIEW-2026-11-28.md` §8 carries **21** leads reported by other reviewers
and never independently verified. All 21 have now been checked against the code
at `b5f5848`, by executing the real functions rather than reading them, and
where possible measured against this project's own `talkingtoad.db`.

| Outcome | Count |
|---|---|
| CONFIRMED — live defect | 17 |
| CONFIRMED — latent only, and already guarded by a test | 1 |
| REFUTED | 1 |
| ALREADY FIXED by an earlier phase | 2 |

**Why this is one file and not 20.** The spec says each surviving lead gets its
own entry. 17 confirmations do not sort into 17 independent fixes: they sort
into **seven mechanisms**, and several leads share one root cause and one fix
(the four chrome-scope leads are one missing concept, not four bugs). Seventeen
files would also mean seventeen approvals before any work could start. This file
therefore follows the shape of the parent remediation spec — numbered items,
each with its own site, proof, fix and acceptance criteria — so it can be
approved whole, or item by item, or rejected per item. Say the word and it will
be split.

**Nothing in this file is implemented.** Per `CLAUDE.md`, no source changes
until approval.

## 2. Three findings the programme never assigned to any phase

Found while reading the review for this phase. §3.4, §4.8 and §4.9 of the review
carry **no** VERIFIED/PROVEN marker and appear in no phase of the remediation
spec, so they would have fallen through the entire programme. All three confirm,
and they are folded in below as items 5.3, 5.4 and 6.2.

## 3. Item 1 — error pages are audited as content (false positives, highest volume)

> **FOLDED 2026-11-29.** Implemented, tested and merged into §4.27 of
> `docs/functional-specification.md`. Kept here only so the remaining items keep
> their numbering; this file is deleted when the last of the seven folds in.

**Site:** `api/crawler/engine.py:866` (the `all_pages.append(page)` that runs
before the status branch), `api/crawler/checkers/cross_page.py:101-103` (the only
status filter, redirects only).

**Proven.** `engine.py:913` states the intent — *"Skip SEO checks on 4xx/5xx
pages — they are error pages, not real content"* — and sits **47 lines after**
the append that puts the page into the cross-page population. A themed 404 has a
title, a meta description and an H1, so it passes the `html_pages` filter at
`engine.py:1763` and enters the duplicate comparison. A crawl of a site with 7
dead internal links emits, for that one defect:

```
BROKEN_LINK_404      x 7
TITLE_DUPLICATE      x 7   <- invented
META_DESC_DUPLICATE  x 7   <- invented
CANONICAL_MISSING    x 7   <- invented
```

with `duplicate_urls` on each row citing the six other nonexistent URLs as the
pages it duplicates.

**Measured in `talkingtoad.db`:** 158 `TITLE_DUPLICATE` rows sit on a page the
crawl recorded as 4xx, across 29 jobs; 198 4xx page rows are stored across 39
jobs. `META_DESC_DUPLICATE` and `CANONICAL_MISSING` have 0 stored rows on 4xx
pages — they fire in a live crawl but have not historically, so the mechanism is
proven while the realised exposure is the title duplicates.

**The project already fixed this class one layer down.** `engine.py:1976`:
*"ten broken `<img>` tags returning the same error page would hash identically
and fabricate IMG_DUPLICATE_CONTENT on nine of them"*, with the guard at
`engine.py:902-907`. The page-level duplicate checks never received it.

**Fix.** Exclude 4xx/5xx pages from the cross-page population at the point they
enter it, not 47 lines later. One filter, applied where the asset branch already
applies its own.

**Acceptance.** A crawl with 7 dead internal links and a themed 404 emits 7
`BROKEN_LINK_404` and **zero** duplicate-content findings. Adversarial case: a
site with genuinely duplicate titles on two 200-status pages still reports
`TITLE_DUPLICATE`, so the filter cannot be a blanket off-switch.

## 4. Item 2 — a non-answer is treated as an answer about the destination (P1)

> **FOLDED 2026-11-29.** All three sub-items implemented, tested and merged into
> §4.32 (4.1), §4.33 (4.2) and §4.34 (4.3) of
> `docs/functional-specification.md`; the four status sets are in
> `docs/thresholds.md`. Four new codes:
> `HTTPS_REDIRECT_UNVERIFIED`, `LLMS_TXT_UNVERIFIED`, `AI_TXT_UNVERIFIED`
> (impact 0) and `BROKEN_LINK_4XX` (impact 2). Kept here only so the remaining
> items keep their numbering; this file is deleted when the last of the seven
> folds in.

Three leads, one rule: a request that failed, or that was refused for a reason
having nothing to do with the target, must not become a permanent finding about
the target.

### 4.1 Site-root probes turn a timeout into a site defect

**Site:** `api/crawler/engine.py:516-529` (HTTPS), `:552-580` (llms.txt),
`:593-601` (ai.txt). `fetch_page` returns `status_code=0` on timeout rather than
raising (`api/crawler/fetcher.py:370-377`, and the dataclass docstring at
`:201` says so), so the `except Exception: pass` on each probe can never fire
and the probe reads `0` as a verdict.

**Proven**, healthy mocked site as control, one probe timing out:

```
healthy (control)   -> site-root issues: none
http root times out -> ['HTTPS_REDIRECT_MISSING']  extra={'redirected_to': 'http://example.com/'}
llms.txt times out  -> ['LLMS_TXT_MISSING']        extra={'status_code': 0}
ai.txt times out    -> ['AI_TXT_MISSING']          extra={'status_code': 0}
```

`HTTPS_REDIRECT_MISSING` is a warning at `(6, 2)` — the heaviest of the three —
and it tells the owner to fix a redirect that already works. The adjacent WWW
check is the contrast that shows this is not deliberate: it gates on
`status_code == 200` (`engine.py:542`) and stays silent on a timeout.

**Fix.** Each probe gates on a conclusive response. A failed probe records a
retryable state, not a defect.

### 4.2 External links verified by HEAD only

**Site:** `api/crawler/engine.py:2109-2116`. The GET fallback fires on 405 and
nothing else.

**Proven**, destination always answering 200 to GET:

```
HEAD 405 -> 200 (fallback used)    HEAD 404 -> 404 (no fallback)
HEAD 501 -> 501 (no fallback)      HEAD 500 -> 500 (no fallback)
full crawl: HEAD 501 -> BROKEN_LINK_5XX ; HEAD 404 -> BROKEN_LINK_404
```

501 matters most: RFC 9110 names it as the response for an unimplemented method,
so the status that most clearly means "HEAD is unsupported here" produces a
broken-link finding the owner acts on by editing the page. 404/410 are
deliberately excluded from the unverifiable path (`engine.py:1273-1276`) as
"definite answers" — right for a GET, wrong for an unsupported HEAD.

**Fix.** Retry with GET on any status that can mean "this method is not
supported" before recording a verdict.

### 4.3 Non-404 4xx external links are recorded as working

**Site:** `api/crawler/checkers/links.py:166-182`, the `return None` at `:182`.

Commit `740db31` already routed 401/403/503/999 and 429 to
`EXTERNAL_LINK_SKIPPED` at impact 0. The rest still fall through to silence.
**Proven** end-to-end, all HTTP mocked:

```
404 -> BROKEN_LINK_404        403 -> EXTERNAL_LINK_SKIPPED
410 -> BROKEN_LINK_410        429 -> EXTERNAL_LINK_SKIPPED
400, 402, 405, 406, 407, 408, 409, 415, 451 -> no finding, no links-table row
```

`external_links_checked` is incremented either way, so the scan asserts the link
was checked and is fine. Full silent set: any 4xx outside `{404, 410, 401, 403,
429}` — 400, 402, 405, 406, 407, 408, 409, 412, 415, 418, 421, 422, 423, 425,
426, 428, 431, 451.

**Fix, per status class.** 405/406/415 → retry with GET (item 4.2), then
`EXTERNAL_LINK_SKIPPED`. 408 → retryable, same family as 429/503. 407, 451 →
`EXTERNAL_LINK_SKIPPED`, because silence asserts "works for everyone", which is
false. 400, 402, 409, 412, 421-431 → a real finding; a visitor clicking these
does not get the page.

**Acceptance (all of item 2).** One adversarial test per status class asserting
the *wrong* result is gone: a timing-out probe emits no site defect; a
HEAD-501/GET-200 destination is not reported broken; each silent 4xx produces
either a finding or an explicit skip, never silence. A control case per item
keeps the real defect reported.

## 5. Item 3 — chrome is counted as content (one missing concept, four leads)

> **FOLDED 2026-11-30.** All four leads implemented, tested and merged into
> `docs/functional-specification.md` §4.41. Tests:
> `tests/test_chrome_is_not_content.py` (46 assertions, all through
> `parse_page`). Adjacent issues found and NOT fixed are recorded in
> `TODO.md`, including a fifth definition of "main content" in
> `_main_content_ratio` that still disagrees with this one. This file is kept
> because item 6 (§8) is still unbuilt; it goes when item 6 folds.


`parse_page` has no single notion of "the main content". Three helpers delete
chrome by mutating the shared soup; one word counter excludes chrome by tag name
only; two extractors ignore chrome entirely. The four leads below are four
symptoms of that one gap.

### 5.1 `decompose()` mutates the live soup mid-construction

**Site:** mutators at `api/crawler/parser.py:2550`, `:2617`, `:2668`; call sites
inside the single `ParsedPage(...)` expression at `:550-552`, `:553`, `:558`,
`:581`.

**Proven** — identical page, H1 moved from `<main>` to `<header>`:

```
H1 in <header>          query_coverage_weak=False   h1=['Family Counselling Services']
H1 in <main> (control)  query_coverage_weak=True    h1=['Family Counselling Services']
FAQ in <footer>         faq_blocks=[]   headings=[(1,'Our Fees'), (3,'FAQ')]
```

`h1_tags` stays correct because `_extract_h1s` runs at `:493`, before the
mutation; the check runs after. That asymmetry is the signature. Collateral:
`blockquote_count` and `faq_blocks` lose chrome content with no exclusion ever
designed for them.

`_count_long_paragraphs` (`:2622`) already has a non-mutating `find_parent`
implementation, a docstring naming this exact hazard, and a contract test
(`tests/test_geo_static_checks.py:703`). This is P13: the correct
implementation is in the same file, unused by its three siblings.

### 5.2 `headings_outline` includes nav and footer headings

**Site:** `api/crawler/parser.py:699`, consumed at
`api/crawler/checkers/ai_readiness.py:283` and
`api/crawler/issue_checker.py:753`.

**Proven**, each case against a control differing only by the chrome heading:

```
footer <h3>FAQ</h3>, no questions on page -> FAQ_SCHEMA_MISSING FIRES (false positive)
nav <h2>How can we help?</h2>             -> CONVERSATIONAL_H2_MISSING silent (false negative)
```

**Correction to the reported framing:** a chrome `<h2>` does not suppress
`CONVERSATIONAL_H2_MISSING` in general. Suppression needs the chrome heading to
contain an interrogative word (`issue_checker.py:754-762`), so
`<h2>Menu</h2>` still fires and `<h2>Where to find us</h2>` does not. Common as
a footer widget title, so the effect is real but narrower than reported.

**5.1 and 5.2 compound.** A footer FAQ keeps its heading (collected at `:495`,
before the decompose) and loses its questions (`faq_blocks` at `:581`, after), so
the dashboard reports "FAQ section with no FAQPage schema, question_count: 0" —
a defect invented out of content that exists.

### 5.3 Word count is inflated by chrome, hidden elements and form options

**Site:** `api/crawler/parser.py:1155` — `_EXCLUDED_TAGS` is
`{nav, header, footer, aside, script, style}`, a tag-name set with no entry for
`noscript`, `option`/`select`/`template` and no notion of CSS or ARIA
visibility.

**Measured.** A realistic thin page — `<h1>Our Fees</h1>` plus 150 words, true
count **152** — carrying a `display:none` cookie banner, an `aria-hidden` mobile
menu, a `<noscript>` block and a `<select>` of 34 countries:

```
clean page       word_count=152
same + chrome    word_count=455     (3.0x)
control: the identical menu wrapped in <nav> -> 152  (the tag-name set works)
```

Both directions at once. `THIN_CONTENT` (`issue_checker.py:550`, `0 < wc < 300`)
is **suppressed** — a 152-word fees page reads as 455 and passes, and chrome
alone clears the 300 threshold on many themes. Meanwhile 11 `word_count` gates
fire against text that is not content (`issue_checker.py:106`, `:754`, `:765`,
`:878`; `ai_readiness.py:76`, `:110`, `:118`, `:125`, `:160`, `:179`, `:315`),
with `FIRST_VIEWPORT_NO_ANSWER`, `CITATIONS_MISSING_SUBSTANTIAL_CONTENT` and
`CONVERSATIONAL_H2_MISSING` observed firing. The inflation is per-template, so
it is a near-constant offset on every page of the site.

### 5.4 Footer links defeat two checks

**Site:** `api/crawler/checkers/ai_readiness.py:355-371`
(`_count_external_body_links`), consumed at `:90-91` and `:398-400`. Root cause
upstream at `api/crawler/parser.py:821`, which collects every `<a href>` in the
document; `ParsedLink` carries no nav/footer/main flag, so the data needed to
honour the function's own docstring — *"not navigation/footer heuristic"* —
does not exist.

**Proven.** The threshold is `ext_links == 0`, so **one** external link anywhere
suppresses the code:

```
WP page WITH footer Facebook link -> EXTERNAL_CITATIONS_LOW absent
same page, link removed (control)  -> EXTERNAL_CITATIONS_LOW present
```

`ORPHAN_CLAIM_TECHNICAL` is graded rather than binary —
`max(0, len(claims) - ext_links)` — so a four-icon footer raises the effective
threshold from 3 orphan claims to 7. On a normal nonprofit WordPress site
neither code can fire, and the dashboard's own help text makes the promise it
breaks (`api/services/issue_help_data.py:833`: *"its body text contains no
links to sources outside your own domain"*).

**Fix (all of item 3).** One content-scope helper, non-mutating, used by every
extractor that means "the main content": `_count_long_paragraphs`'s
`find_parent` approach generalised. `headings_outline` and `page.links` carry a
flag saying whether each item came from chrome, so consumers choose rather than
guess. The word counter excludes `noscript`/`option`/`template` and
`display:none` / `aria-hidden` subtrees. No extractor mutates the shared soup.

**Acceptance.** Every test runs through `parse_page`, not on a private helper
with a fresh soup — that test design is why all four shipped. H1 in `<header>`
yields the same `query_coverage_weak` as H1 in `<main>`; a footer FAQ yields
either both the heading and the questions or neither; the 152-word page reports
152; `EXTERNAL_CITATIONS_LOW` fires on a page whose only external links are in
the footer. Controls: a real nav heading is still available to checks that want
it, and a page with genuine body citations still suppresses the code.

## 6. Item 4 — work that was capped, dropped or never measured is reported as done

> **FOLDED 2026-11-29.** All five sub-items implemented, tested and merged into
> `docs/functional-specification.md`: §4.37 (6.1 and 6.3, plus the
> `LoggerAdapter` fix the other disclosures depended on), §4.38 (6.4), §4.39
> (6.5) and §4.40 (6.2). Five new impact-0 codes:
> `IMG_SIZE_UNREPORTED`, `PDF_SIZE_UNREPORTED`, `IMG_OVERSCALE_UNCHECKED`,
> `CHECKS_INCOMPLETE`, `SITE_CHECKS_INCOMPLETE`. Three new bounds in
> `docs/thresholds.md` (`TT_IMAGE_HEAD_BUDGET_S`,
> `TT_IMAGE_HEAD_CONCURRENCY`, `_UNCHECKED_URL_SAMPLE`).
>
> Two readings of the acceptance criteria are recorded in §4.37 because they
> went against the literal wording: `external_links_total` stays the number the
> phase will actually check, so the progress bar still completes (the
> "does not read 100%" requirement is met by stating seen and checked as two
> numbers beside it), and no rendered width is computed for 6.5 because a
> static crawler cannot know one. Three adjacent issues are in `TODO.md`, not
> fixed. Kept here only so the remaining items keep their numbering; this file
> is deleted when the last of the seven folds in.

### 6.1 One slow image host empties the whole HEAD metadata cache

**Site:** `api/crawler/engine.py:1440-1452` — one `asyncio.wait_for` around one
unbounded `asyncio.gather`. On expiry every child is cancelled and
`head_metadata_cache` stays empty for all images.

**Proven.** Three genuinely 3 MB images on a well-behaved host, plus one
unrelated image on a slow host:

```
control: all hosts fast     file_size_bytes: 3145728 x3   IMG_OVERSIZED: 3
one slow image host          file_size_bytes: None x3      IMG_OVERSIZED: 0
```

Three real oversized images become invisible because of a fourth, unrelated one.
The dimension pass ~60 lines below uses `asyncio.wait` plus a semaphore and
keeps partial results, with a comment at `engine.py:1526-1531` naming this exact
anti-pattern as removed there — P13 again. The emptied cache also defeats the
dimension pass's own byte budgeting (`:1486-1497`), which reads HEAD sizes.
Nothing in the job record or UI says the pass failed; the only trace is a
`print`.

### 6.2 Checks that swallow their exceptions are reported as checks that ran

**Site:** 14 bare `except Exception` handlers in the checker layer — 6 in
`api/crawler/issue_checker.py`, 7 in `api/crawler/checkers/cross_page.py`, 1 in
`api/crawler/checkers/ai_readiness.py`. The review named seven; the real count
is 14.

`checks_not_run` is populated only by `_checks_a_single_page_scan_cannot_run()`
(`api/routers/crawl.py:1930`, `:2071`, `:2298`), so there is no path by which a
runtime check failure reaches the reader. One malformed JSON-LD block removes
codes from the audit and the page still renders as fully assessed. Confirmed
structurally; **not** measured for how often it fires in production.

### 6.3 External-link caps drop links with no count

**Site:** `api/crawler/engine.py:1036-1046` (per-page cap, 50 targets), `:1062`
(`external_total = min(len(queue), _EXTERNAL_LINK_CAP_PER_JOB)`), `:1081-1082`
(per-job cap, 500). Rendered at `frontend/src/pages/Progress.jsx:80`.

**Proven**, 12 links with the caps lowered:

```
job cap 5 : progress (checked,total)=(5,5)  dropped=7  log=['external_link_cap_reached']  issues naming the cap=[]
page cap 5: progress (checked,total)=(5,5)  dropped=7  log=[]  <- per-page cap logs nothing
```

A 2,000-link site is audited on a 25% sample behind a full progress bar. The
in-repo standard is right next door: the image cap counts every distinct URL seen
and carries `images_seen_total` / `images_collected` to the job record and the
API (`engine.py:417-418`, `api/models/job.py:127-133`,
`api/routers/crawl.py:870-871`) — `CLAUDE.md` rule 6.

**Adjacent, found while proving 6.3, not part of any lead:** `log` in
`run_crawl` is a `LoggerAdapter` built without `merge_extra=True`
(`engine.py:466`), so `LoggerAdapter.process` replaces `kwargs["extra"]` and
**every** `extra={...}` payload logged through it is discarded. Verified on
Python 3.14.7: `image_cap_reached`, `image_dimensions_measured`,
`external_link_cap_reached` and `external_check_exception` reach the log with
the message and `job_id` only. That removes the one place a dropped count could
still have been read.

### 6.4 A missing `Content-Length` is reported as a measured size

**Site:** `api/crawler/checkers/images.py:41-58`. `size > 0` does double duty as
"under the limit" and "not measured", so a missing header, a garbage header and
a genuinely small file all take the same silent exit.

**Proven**, the same 8 MB body both times:

```
Content-Length: 8388608     findings=['IMG_OVERSIZED']
chunked, no Content-Length  findings=NONE
```

Worse than silence: `frontend/src/pages/Results.jsx:856` guards on `!= null` and
the value is the integer `0`, so the 8 MB hero image is displayed as
**"Size: 0 KB"** with no findings — an affirmative false measurement. For a PDF
the true size is already in hand and discarded: `fetcher.py:331` sets
`result_size = len(raw)` on the real downloaded bytes, which `check_asset`
ignores in favour of the absent header. For an image the body is deliberately
never read (`fetcher.py:328`), so that one needs a disclosure, not a
measurement.

The precedent is three doors down: `api/models/job.py:132-140`
(`images_measured` / `images_measurable`),
`api/crawler/image_analyzer.py:564-580` (*"Renormalising rather than treating an
unmeasured component as 0"*), `engine.py:1595-1597` (`data_source: html_only`).
`check_asset` participates in none of it, and no `*_SIZE_UNKNOWN` code exists in
the registry.

### 6.5 `rendered_width` is the HTML attribute, not a rendered size

**Site:** `api/crawler/parser.py:1907`, `api/models/image.py:29`, consumed at
`api/crawler/image_analyzer.py:274-276`.

**Correction to the reported framing:** the check **can** fire, and does in
production (`engine.py:84-87` records two such images on livingsystems.ca). It
fires when `width` is an integer more than 2x smaller than the file — a
hand-written `width="400"` on a big file, or a theme hardcoding `width="150"`.
**Proven:**

```
WP full-size insert            rendered_width=2000 intrinsic=2000 ratio=1.0  no finding
2000px file in a 400px column  rendered_width=2000 intrinsic=2000 ratio=1.0  no finding
no width attribute             rendered_width=None                           no finding
width="100%"                   rendered_width=None                           no finding
hand-written width="400"       rendered_width=400  intrinsic=2000 ratio=5.0  FIRES
```

So the substantive point holds: the three ways WordPress actually produces an
overscaled image are all invisible, and cases 2 and 3 produce no finding *and*
no "not measured" record. A static crawler cannot resolve CSS scaling without a
layout engine, so the achievable fix is honest naming plus disclosure, not a
computed rendered width. `srcset_candidates` and `sizes` are already collected
(`parser.py:1911`) and unused by this check; `sizes` is the closest available
proxy for intended display width.

**Adjacent, not fixed:** `api/models/image.py:103-104` holds a second copy of
the same comparison with `2.0` hardcoded instead of read from
`overscale_ratio` — a magic constant duplicating config.

**Fix (all of item 4).** Every capped, failed or unmeasured pass reports what it
did not do, through the disclosure path the image cap already uses: partial
results kept rather than discarded (6.1), failed check names on the page record
(6.2), a seen-total beside every checked-total (6.3), an explicit
"size not reported" state distinct from "within the limit" (6.4), and
`rendered_width` renamed to what it is with an unmeasured state of its own
(6.5). Fix the `LoggerAdapter` so the disclosures that are logged survive.

**Acceptance.** One slow host leaves the other images' sizes intact; a swallowed
check appears in `checks_not_run`; a capped job reports seen and checked as
different numbers and the progress bar does not read 100%; an 8 MB chunked image
is never "0 KB" and never silently passing; a `width`-less image is "not
measured", not "fine". Adversarial: a genuinely small image still passes
silently, and a genuinely complete crawl still reports 100%.

## 7. Item 5 — counts on screen disagree with the data behind them

> **FOLDED 2026-11-29.** All four sub-items implemented, tested and merged into
> §4.28 (`SITEMAP_MISSING` priced by the catalogue), §4.29 (one canonical finding
> per page), §4.30 (a filtered total counts the rows that survived the filter)
> and §4.31 (a panel that counts without paginating is given the whole list) of
> `docs/functional-specification.md`, with the new API page-size bounds in
> `docs/thresholds.md`. One consequence beyond the spec: with the engine emitting
> `SITEMAP_MISSING` through `make_issue`, the single-page disclosure guard can
> see it, and the registry now marks it `needs_full_crawl=True` — a one-page scan
> had been omitting the sitemap check from its own list of checks it did not run.
> Kept here only so the remaining items keep their numbering.

### 7.1 Category tabs count from a 50-row slice (review §3.4)

**Site:** `frontend/src/components/CategoryPanel.jsx:32` (`revealOpts` carries
only `infoDetail`, so `api.js`'s default `limit = 50` applies), `:59`, and `:133`
(group counts derived from `data.issues`).

The endpoint serves the true total at `api/routers/crawl.py:1635`
(`pagination.total_issues`) and accepts `limit` up to 5000. The panel never reads
it. On a site with 400 metadata issues the Summary tile says 400 while the tab's
group counts sum to 50, and issues 51+ are unreachable. `IssueTable.jsx:32`
reads the field correctly — the right contract is next door and unused (P13).
Same shape in `AIReadinessPanel.jsx` (limit 50) and `SeverityPanel.jsx`
(limit 100, at its cap).

### 7.2 `SITEMAP_MISSING` is counted but costs nothing (review §4.8)

**Site:** `api/crawler/engine.py:605-614` hand-builds the `Issue` instead of
calling `make_issue`, so it stores `impact=0` (the model default,
`api/models/issue.py:73`) and `page_url=None`, against the registry's declared
`(2, 2)`.

**Measured.** Both consequences:

- the health-score query filters `page_url IS NOT NULL`
  (`api/services/job_store_base.py:494`), so a missing sitemap never moves the
  score;
- `info_tier` is derived from the stored impact by design
  (`api/models/issue.py:100-110`). `info_tier(0)` is `low`, `info_tier(2)` is
  `medium`, and `info_row_excluded(0, 'notable')` is `True` where
  `info_row_excluded(2, 'notable')` is `False` — so the finding is hidden at
  `notable` purely because of the hand-built row.

**Fix.** Use `make_issue`. Add the architecture test the review proposes: every
issue reaching `save_issues` has an impact matching `_ISSUE_SCORING[code]`.

### 7.3 Exempt-anchor filtering removes rows but not counts

**Site:** `_paginate_filtered`, `api/routers/crawl.py:567-617`. Branch A
(`:596-605`) returns the pre-filter `COUNT(*)` and applies
`_apply_exempt_anchors` to an **already-sliced** page — the mistake the
function's own docstring warns about at `:577-583` (*"Filtering the
already-sliced page produced: empty pages behind a live pager"*). Branch B
(`:611-617`) fetches all, filters, then slices, and returns `len(kept)`.

**Proven**, same 60 findings and exempt list, differing only in whether a domain
rule exists:

```
BRANCH A (no domain rules, level=all)  page 1 rows=0   total reported=60  pages=2
BRANCH B (one domain rule exists)      page 1 rows=10  total reported=10  pages=1
```

**Measured in `talkingtoad.db`:** 8 exempt anchor URLs are configured and
**zero** rows exist in `domain_issue_filters`, so every job at the default
`info_detail="all"` takes branch A. Three jobs are miscounted today
(`ccbee229` says 230 over 5 pages against a true 198 over 4; `003a4125` 148
against 140; `19e02557` 105 over 3 against 100 over 2), and 64 jobs have both a
live pager and `LINK_EMPTY_ANCHOR` rows.

**Fix.** Branch A collapses into branch B's shape, or stops special-casing the
no-rules case entirely. Branch B is the correct one.

### 7.4 `CANONICAL_MISSING` and `CANONICAL_SELF_MISSING` double-charge one page

**Site:** the guard at `api/crawler/issue_checker.py:480-484` inspects `issues` —
the per-page list inside `check_page`. The near-duplicate emission of
`CANONICAL_MISSING` comes from `check_cross_page`
(`api/crawler/checkers/cross_page.py:179-186`), which runs after the crawl and
has no access to that list. The guard can only catch the query-string condition
(`api/crawler/checkers/metadata.py:80`); for the near-duplicate condition it is
structurally blind, and its comment asserts the opposite.

**Measured:** 14 pages in `talkingtoad.db` carry both codes. One `<link
rel="canonical">` fixes both; the page is charged 8 points and shown two rows.
`_CLUSTER_SUPPRESSION` (`api/services/job_store_base.py:56-139`) has 13 parent
keys, none canonical-related.

**Fix.** Suppress the pair where both the per-page and cross-page emissions can
see each other — a `_CLUSTER_SUPPRESSION` entry, which is the mechanism that
already exists for exactly this.

**Acceptance (all of item 5).** The category tab's group counts sum to the
Summary tile's figure on a 400-issue site, or say "showing X of Y"; a job with a
missing sitemap has a lower health score than the same job with one, and the
finding is visible at `info_detail=notable`; a job with exempt anchors reports
the same total in the pager, the list and the export; a near-duplicate page with
no canonical tag produces exactly one canonical finding. Adversarial: a page
genuinely missing both a canonical tag *and* a self-reference for unrelated
reasons is not over-suppressed.

## 8. Item 6 — a check that cannot see its subject reports a clean result

### 8.1 Entity value checks inspect the homepage only

**Site:** `api/crawler/checkers/cross_page.py:680-687`. The fallback to "any
page carrying an entity node" is unreachable, because the homepage is always in
`pages`, so `candidates` is always `[homepage]`.

**Four codes:** `ENTITY_VALUE_PLACEHOLDER`, `ENTITY_HOURS_DEFAULT`,
`ENTITY_FIELD_EMPTY` (info, impact 2), `ENTITY_NAP_INCOMPLETE` (warning,
impact 6). All declared `scope="site"`.

**Proven:**

```
Organization JSON-LD on /about, homepage has none -> NO issues (clean bill of health)
identical node moved onto the homepage            -> all four codes fire
```

The ordinary WordPress + local-SEO layout is worse: a clean `Organization` on
`/` and a broken `LocalBusiness` on `/contact` (placeholder description,
`telephone: []`, no address, fake 7x09:00-17:00 hours) produces **nothing**, and
`SCHEMA_ORG_MISSING` cannot rescue it because the homepage does carry schema
(`metadata.py:34-41` is homepage-gated too).

**Per code, is homepage-only defensible?** `ENTITY_NAP_INCOMPLETE` and
`ENTITY_FIELD_EMPTY` — partly: Google's guidance does put `Organization` markup
on the homepage, so it is the right primary target, but "no node here" renders
identically to "the node is complete". `ENTITY_HOURS_DEFAULT` — no:
`openingHoursSpecification` is a `LocalBusiness` property that lives on a
contact or location page, and the code is near-dead in production (3 rows across
3 jobs in 191 jobs). `ENTITY_VALUE_PLACEHOLDER` — no: `_check_placeholder_values`
already scans every schema object on the chosen page, so the one-page
restriction is an arbitrary narrowing.

**The test suite proves the intent.** `tests/test_entity_values.py` has 30+
green tests; every end-to-end one places the node on `HOME_URL`. Two
(`:205-228`) construct a page at `/partners/` and call `_check_nap` **directly**,
asserting behaviour the live wiring can never reach — the same pattern the
codebase already documents at `engine.py:969-976`.

**Fix.** Reach the fallback that already exists, or emit an honest "no entity
node found on the homepage" finding. `ENTITY_VALUE_PLACEHOLDER` and
`ENTITY_HOURS_DEFAULT` run wherever their subject is.

**Acceptance.** A site whose only entity markup is on `/about` reports the same
findings as one with it on `/`. Adversarial: a third party's `LocalBusiness`
node on a partners page is still not reported as the site's own — the behaviour
the two direct-call tests were written to protect.

## 9. Item 7 — the data layer's stated contract is not what it does

> **FOLDED 2026-11-29.** Both sub-items implemented, tested and merged into
> §4.36 (9.1) and §4.35 (9.2) of `docs/functional-specification.md`. Decision 2
> at approval resolved 9.2 to **sort**. No new numeric bounds, so
> `docs/thresholds.md` is unchanged. Kept here only so the remaining items keep
> their numbering; this file is deleted when the last of the seven folds in.

### 9.1 Migrations swallow every `OperationalError`

**Site:** five handlers — `api/services/sqlite_store.py:112`, `:154`, `:177`,
`:199`, `:221`:

```python
except aiosqlite.OperationalError:
    # Column likely already exists   (three of the five say "Column already exists")
    pass
```

The comment is the bug, in both spellings: two say "likely", and three assert it
outright. That class also carries `database is locked`,
`attempt to write a readonly database`, `database or disk is full`,
`disk I/O error` and `no such table`.

**Proven** — real `init()` against an existing pre-migration database on a
read-only file and directory:

```
init() SUCCEEDED.  crawl_jobs columns 11; has 'phase'? False
first reader -> OperationalError: no such column: phase
```

All 26 `crawl_jobs` migrations and every page/issue/image/ledger migration
failed, were swallowed, and `init()` logged success. The store comes up with 11
of 37 columns and then 500s on essentially every request, with logs pointing at
the reader rather than the startup that caused it.

The locked-database case currently fails loudly only **by accident**: the
unguarded `PRAGMA table_info(images)` inside `_migrate_image_score_nullability`
(`:266`) hits the same lock and propagates. Reorder or wrap that call and the
lock case goes silent too.

**Plausibility.** Railway runs one uvicorn worker, so a second writer is close to
theoretical; the read-only and disk-full paths are the realistic ones. Low
frequency, high blast radius, and the real cost is diagnosis.

**Fix.** Re-raise unless the message says the column already exists.

### 9.2 `normalise_url`'s docstring claims sorting the code does not do

**Site:** `api/crawler/normaliser.py:59` — *"Rebuild **sorted**, stable query
string from surviving params"* — against `:75` — *"Strip tracking params;
**preserve order** of remaining params"*. The two statements of the contract
contradict each other sixteen lines apart, and the code follows the second.

**Proven:**

```
https://s.ca/p?a=1&b=2  ->  https://s.ca/p?a=1&b=2
https://s.ca/p?b=2&a=1  ->  https://s.ca/p?b=2&a=1   same? False
```

**Which is wrong: the docstring.** `docs/specs/core-crawler/v1.4-nonprofit-crawler.md:107-112`
lists the normalisation rules and never asks for sorting — it says "preserve all
other query parameters". So the spec is silent, the code follows the spec, and
the docstring asserts a step never implemented and never required.

**Consequence if a site emits both orders.** `normalise_url` is the crawler's
page-identity function (the `visited` set at `engine.py:852`, the link queue at
`:655`/`:998`, the sitemap set at `:492`, orphan detection at `:2072`/`:2081`).
Two spellings become two pages: fetched twice, counted twice in `pages_crawled`,
reported as duplicate titles and descriptions of each other, possibly reported
as a sitemap gap or an orphan, and each consuming a slot against
`QUERY_VARIANT_CAP = 50`. Uncommon but not exotic — hand-written links beside
generated ones, faceted widgets, a sitemap built by a different code path.

**Decision needed.** Either sort (and the docstring becomes true, at the cost of
changing page identity for existing jobs) or do not sort (and the docstring is
corrected). **Recommendation: sort.** It is what the docstring already promises
readers, it removes a class of invented duplicate-content findings, and the
identity change affects only URLs carrying 2+ query parameters in a non-sorted
order.

**Acceptance.** `?a=1&b=2` and `?b=2&a=1` resolve to one page and produce no
duplicate-content finding; whichever way the decision goes, the docstring, the
inline comment and the spec agree. A failed migration raises rather than
logging success, and a duplicate-column error still passes. Adversarial: a
genuinely distinct query variant is still crawled as its own page.

## 10. Refuted, latent and already fixed — do not "fix" these

| Lead | Finding |
|---|---|
| Pagination has no unique tiebreaker | **REFUTED as described.** 5,000 rows tied on the entire sort key page byte-identically to the unpaged order at every page size. The real defect in that area is OFFSET drift under a concurrent delete, which a tiebreaker would not fix. Worth adding as cheap determinism insurance; logged in TODO.md, not specified here. The existing test (`tests/test_job_store.py:279-293`) asserts only page lengths and would pass with duplicated or skipped rows. |
| `save_pages` inserts positionally over 40 columns | **CONFIRMED latent only, and already guarded.** Alignment is correct today on fresh and ALTER-migrated databases (40 placeholders, 40 physical columns, 40-wide tuple). Mutation-tested: shifting `_page_to_row` by one turns 37 cases in `tests/test_store_roundtrip_contract.py` red, because that test enumerates the model's fields by reflection. Naming the columns is hygiene — the module already states the rule for the ledger at `:2066-2067` — not a dashboard defect. |
| Eight `crawl_jobs` columns written and never read | **ALREADY FIXED** by `fd1c580` (N1/N2, §4.23). All eight round-trip; a reflective sweep of `update_job`'s 32-name allowlist against `_row_to_job` finds no remaining drop. The progress bar works end to end — store, `crawl.py:1499-1501`, and `Progress.jsx:74-85`. |
| Duplicate trailing-slash rows double-weight the health score | **ALREADY FIXED.** Migration `2be7583` with `tests/test_migrate_duplicate_origin_rows.py`; `docs/functional-specification.md:1298-1307` records it. Measured: 0 duplicate job/url groups across 16,752 page rows in 167 pre-ND3 jobs. One correction to the lead: it concerned the bare origin (`https://site.ca` vs `/`), not arbitrary `/page` vs `/page/`. Residual: the schema still lacks `UNIQUE(job_id, url)` and `page_norm_urls` lacks `DISTINCT`, so nothing structurally prevents recurrence — logged in TODO.md. Separately, the `issues` table still holds both spellings for 61 jobs / 718 page-groups, but scoring `RTRIM`s them and only 2 groups share a code under both spellings, so the score is unaffected. |

## 11. What the 17 confirmations have in common

Worth recording, because it predicts where the next one will be.

**Eleven of them sit next door to the correct implementation.** The asset branch
already filters error pages (item 1). The WWW probe already gates on a
conclusive status (4.1). `_count_long_paragraphs` already avoids mutating the
soup, with a test (5.1). The dimension pass already keeps partial results, with a
comment naming the anti-pattern it removed (6.1). The image cap already counts
and discloses what it dropped (6.3). The image score already renormalises over
measured components (6.4). `IssueTable` already reads `pagination.total_issues`
(7.1). Branch B of `_paginate_filtered` already filters before slicing (7.3).
`_CLUSTER_SUPPRESSION` already exists for double-charged pairs (7.4). This is
P13 as the dominant pattern of the whole phase: one rule, two implementations,
and the wrong one is the one that shipped.

**Every one of them is green.** The suite is 5946 passed / 0 failed with all 17
live. Four distinct test-design failures explain it:

1. **Testing the helper, not the path.** Every parser test calls a private
   function on a fresh soup; every entity test puts the node on the homepage;
   two entity tests call `_check_nap` directly on a `/partners/` page the live
   wiring can never hand it.
2. **Supplying the derived value as an input.** Every `IMG_OVERSIZED` test
   hand-builds `ImageInfo(width=2000, rendered_width=400)`, proving the
   arithmetic and saying nothing about whether `rendered_width` ever carries a
   meaningful value.
3. **Asserting presence, never the number.** The word-count tests assert the
   four tags that *are* excluded; the pagination test asserts page lengths; the
   cap tests assert the cap holds.
4. **Pinning the defect as the contract.** `tests/test_issue_checker.py:1796`
   `test_zero_content_length_no_issue` asserts exactly the behaviour item 6.4
   calls wrong, and would have to be rewritten rather than extended. This is
   the Phase 7 pattern (P26) a third time.

## 12. Execution order

```
Item 1  error pages out of cross-page checks        1 filter, highest measured exposure
Item 5  counts that disagree with their data        4 fixes, all small, all visible
Item 2  a non-answer is not an answer               3 fixes, one rule
Item 7  data-layer contracts                        2 fixes, one needs a decision (9.2)
Item 4  capped/unmeasured disclosure                5 fixes, one shared mechanism
Item 3  chrome vs content                           1 concept, 4 symptoms, largest change
Item 6  checks that cannot see their subject        2 fixes
```

Item 1 first: one filter, 158 measured false findings. Item 3 last: it is the
largest and it touches `parse_page`, which everything else reads.

Per `CLAUDE.md` each item ends with its own completion step — folded into
`docs/functional-specification.md`, new bounds into `docs/thresholds.md`, a
`LEARNINGS.md` fix-log entry, `PLAN-V4.0.md` where behaviour is user-facing,
the gate, then `git push origin main`. This file is deleted when the last item
folds in.

## 13. Decisions needed at approval

1. **Grouping.** Approve this as one file of seven items, or split into seven
   `docs/pending/` entries (§1 says why it is one).
2. **Item 9.2** — sort query parameters, or correct the docstring? Recommendation:
   sort.
3. **Item 3 scope.** The content-scope helper changes what `word_count` reports
   on every page, which moves `THIN_CONTENT` and 11 gated checks. That is a
   correction, but it will change scores on existing sites. Confirm that is
   wanted before it is built.
4. **Item 6.2 breadth.** 14 swallowed handlers. Disclose all 14, or only the
   subset that removes whole codes from the audit?
5. **Review items outside §8.** §3.4, §4.8 and §4.9 are folded in as 7.1, 7.2
   and 6.2. Confirm they belong in this phase rather than their own.
