---
status: draft-future
created: 2026-05-31
scheduled: no
depends_on: v3.0 (issue catalogue + issueHelp.js + report generator stable)
references_readonly: [docs/functional-specification.md, docs/thresholds.md]
---

# TalkingToad v4.0 — Full Feature Explanation Layer

> **Status: future / draft. Not scheduled.** This file exists to *save the idea*
> while it's fresh. Do not implement until v3.0 features have shipped and the user
> explicitly schedules v4. Editable (not `status: current`).

## The idea (one sentence)

Every feature and every issue code should ship with a **plain-language, educational
explanation** — *what it is, why it's useful, what good vs. bad looks like, and how
it can mislead* — so a non-technical nonprofit user understands not just *that* something
is flagged, but *why it matters and what to do*.

## Why this is worth a milestone

TalkingToad's audience is **nonprofit staff, not SEO professionals.** The product's
real value isn't the list of issues — it's making the user *understand their site well
enough to act*. A flagged code with a one-line tooltip teaches nothing; a flagged code
with a short, honest explanation turns the tool into a coach.

The trigger for this spec: during GA1 development, the explanation of
`GEO_SUMMARY_BURIED` (what "answer buried" means, why AI citation depends on it, how a
good section differs from a bad one, and how the check itself could be wrong) was judged
**exactly the level of teaching every feature should provide.** That explanation is
preserved below as the gold-standard template.

---

## The explanation template (derived from the GA1 worked example)

Every feature/issue code's help content should answer these, in this order, in
accessible language (target: an intelligent reader with **no SEO background**):

1. **What it is** — what the check/feature looks at, in one or two plain sentences.
2. **Why it's useful / what's at stake** — the real-world consequence (e.g. "AI engines
   skim for an answer; if it's buried, your page is less likely to be cited").
3. **What it measures** — the mechanism, demystified (no jargon, or jargon defined inline).
4. **Good vs. bad — concrete** — a small comparison (table or 2–3 examples) showing a
   passing case beside a failing case. Show, don't just assert.
5. **How it can mislead** — the honest caveat: false positives/negatives, the evidence
   tier ("Established" / "Reasonable proxy" / "Heuristic"), and *what a correct-looking-
   but-wrong result would look like*. This is the trust-builder.
6. **How to fix** — the concrete action the user takes.

> This **extends** the existing `issueHelp.js` shape (`title`, `definition`, `impact`,
> `fix`, `confidence`) rather than replacing it — fields 4 and 5 (concrete good/bad +
> "how it can mislead") are the new, higher bar.

---

## Gold-standard worked example — `GEO_SUMMARY_BURIED` (verbatim, preserve)

*(This is the explanation that prompted the spec. Use it as the quality bar and the
template's reference implementation.)*

**What it is.** In the citation era, AI engines (ChatGPT, Google AI Overviews, Perplexity)
skim a page and lift a short *answer* to quote or summarize. This check flags pages where
the key answer under a heading isn't easy to find — prompting the user to move the answer up.

**Why it's useful.** If the answer to "what is this section about" isn't immediately under
the heading, the page is less likely to get cited by an AI engine — and skimming humans
miss it too.

**What it measures.** Under each `H2`/`H3`, the first real content (a paragraph, list, or
table) should lead the section. If it's pushed below images, media, or preamble, the answer
is "buried."

**Good vs. bad — concrete.**

| Section shape | Verdict |
|---|---|
| Heading, then the answer paragraph leads → 4 more paragraphs follow | ✅ Not buried (length is fine; the answer leads) |
| Heading, then hero image + video + figure, *then* the answer | ❌ Buried (answer pushed to depth 4) |
| FAQ answer pushed down under an `H3` | ❌ Buried (and the old version missed this) |

**How it can mislead.** Evidence tier: **Heuristic** — no AI vendor has confirmed exact
ranking behaviour, so treat it as a nudge, not a verdict. A *correct-looking-but-wrong*
result would be flagging a perfectly good, content-rich section just for being long — which
the earlier count-based version actually did, and the positional fix removed.

**How to fix.** Reorder each `H2`/`H3` section so the core answer leads in 1–2 sentences,
with supporting detail following. Avoid front-loading sections with hero images or preamble.

---

## Additional worked examples (shipped 2026-05-31)

These are the explainers actually shipped with the GEO Authority cycles (GA3, GA4) and
the first M3 audit code (M3.1). They prove the V4 standard is **already being applied
per-cycle** — every new feature now ships its explainer. Two shapes are represented:
*tools* (GA3/GA4 — a card the user operates) and *audit codes* (M3.1 — a diagnostic
`issueHelp.js` entry). Use whichever shape matches the thing being explained.

> **Running tally — every code/feature shipped this run carries a full V4 explainer**
> (`confidence` + `definition` + `impact` + `fix` + `good_vs_bad` + `how_it_can_mislead`),
> verified during review. So the eventual v4 content pass is **already done for these**;
> the remaining work is backfilling the ~120 OLDER codes that predate the standard.
>
> | Cycle | Code(s) / feature | V4 explainer shipped |
> |---|---|---|
> | M3.1 | `SCHEMA_VISIBLE_MISMATCH` | ✅ (the field-shape template) |
> | M3.2 | `AI_CONTENT_NOT_IN_TEXT` | ✅ |
> | M3.3 | `AI_PREVIEW_SUPPRESSED`, `AI_PREVIEW_BLOCKED_AT_BOT` | ✅ |
> | M3.4 | `AI_NO_VISUAL_COMPANION` | ✅ |
> | M3.5 | `AI_MAIN_CONTENT_LOW_RATIO` | ✅ |
> | M4.1 | `CONTENT_DATE_STALE_VISIBLE` | ✅ |
> | M4.2 | `CONTENT_STAT_OUTDATED` | ✅ |
> | M5 | `AI_CITED_PAGE`, `AI_HIGH_VALUE_UNCITED` | ✅ |
> | M7 | (reporting — surfaces the confidence tiers in PDF/Excel, which is V4's "how it can mislead" made visible) | ✅ |
> | GA3 | FAQ Schema Generator (tool) | ✅ |
> | GA4 | Entity Schema Factory (tool) | ✅ |
> | M6 | GSC Performance-Health loop (tool: Authority Matrix + Review-for-Improvements flag) | ✅ (GSCInsightsPanel 5-part explainer shipped in M6.4) |
> | Agent-readiness P1 | `JS_DEPENDENT_NAVIGATION`, `NON_SEMANTIC_BUTTON`, `LANDMARK_MAIN_MISSING`, `LANDMARK_NAV_MISSING`, `INTERACTIVE_NO_ACCESSIBLE_NAME`, `PLACEHOLDER_LINK`, `WRONG_PLACEHOLDER_LINK`, `SCHEMA_ORG_MISSING`, `CONTACT_INFO_NOT_IN_HTML` | ✅ (all 9 ship full 6-part explainers in issueHelp.js) |
> | R5 (scoring model `2026-07-06-r5`) | *No new codes* — scoring-behavior change: unified page-health path (R5.0), `scope: page\|site` + site-scoped single deduction (R5.1), extended suppression clusters + noindex scope-reduction (R5.2/R5.3), Quick-Wins list + `quick_win`/`scope` serialized (R5.4), runtime-derived severity (R5.5), `scoring_model_version` stamp (R5.6). No V4 explainer needed (existing codes keep their explainers; the "how it can mislead" surface is the before/after crawl deploy gate). See functional-specification §4.0.1. | n/a (no new code) |
> | V-series (deploy-gate validation, 2026-07-06) | *No new codes.* V1 closed R3.4 (blanket-robots suppression parent confirmed + tested). V2 fixed a `SCHEMA_VISIBLE_MISMATCH` **false positive** (WP SEO-plugin author-byline `Person` graph node — detector fix in `schema_typing.py`, weight unchanged). V3 real full-crawl before/after: site health **73 → 88 (+15)**, severity shifted warning→info (validates the R3 calibration on live data). V4 GSC Authority-Matrix tooling built + unit-tested; live run blocked-on-connection (owner connects GSC). Spec: `docs/pending/2026-07-06_deploy-gate-validation.md`; artifacts under `docs/review/2026-07-06_*`. | n/a (no new code) |
> | Analytics & Measurement (2026-08-06) | New `analytics` category — `ANALYTICS_TAG_MISSING`, `ANALYTICS_TAG_DUPLICATE`, `ANALYTICS_ID_INCONSISTENT`, `CONSENT_MODE_MISSING`, `SELF_REFERENCING_UTM`, `OUTBOUND_LINK_UNTRACKABLE` (no-API, crawl-time). Spec folded into functional-specification §4.13. | ✅ (all 6 ship full 6-part explainers in issueHelp.js, `mission_impact` + definition/impact/fix) |
> | Fix Focus (2026-08-13) | *No new codes* — new workflow feature: curated priority-fix checklist (SEO + AI/GEO), grouped-by-page, per-page verify. Spec folded into functional-specification §6.11. | ✅ (`FixFocusPanel` ships a 5-part V4 help block: what / why / good-vs-bad / how-it-can-mislead / how-to-use) |
> | E-series (report + crawl fidelity, 2026-08-29) | 5 new codes — `ENTITY_HOURS_DEFAULT`, `ENTITY_NAP_INCOMPLETE`, `ENTITY_FIELD_EMPTY`, `ENTITY_VALUE_PLACEHOLDER` (E5), `LINK_STACKED_DUPLICATE` (E6). Plus report/crawl work with no new codes: E1 lazy-loaded image extraction, E2 broken-link source attribution, E3 performance data in exports, E4 site prevalence + Site Hygiene, E7 remediation roadmap + Scope & Caveats. Specs folded into functional-specification §4.15 and §7.4–7.7. | ✅ (all 5 ship full 6-part explainers in issueHelp.js) |
> | E4/E7 report surfaces (2026-08-29) | *No new codes* — but the **Scope, Method and Caveats** section is V4's "how it can mislead" applied to the report as a whole: it names every cap that bit, every section omitted for lack of data, and everything the audit did not check. The Site Hygiene figure ships with its formula and its distinction from Health printed beside it, so a reader cannot mistake breadth for quality. | ✅ (report-level explainer, always rendered) |
> | D-series (deferred items from the external-audit comparison, 2026-08-29) | 3 new codes — `CWV_LCP_POOR`, `CWV_INP_POOR`, `CWV_CLS_POOR` (D2). Plus three capabilities with no new codes: D1 off-site authority joined to the crawl, D3 read-only WordPress configuration audit, D4 page blueprints behind a review gate. Specs folded into functional-specification §7.4b, §7.8, §7.9, §7.10. | ✅ (all 3 CWV codes ship full 6-part explainers; each explainer's "how it can mislead" carries the field-vs-lab distinction and the 28-day window, which is the single thing a reader could most easily misread) |
> | D2/D4 honesty surfaces (2026-08-29) | *No new codes* — but two V4-shaped guarantees. Core Web Vitals rows state FIELD or LAB on every line, because a synthetic run presented as real-user experience is the clearest "how it can mislead" case in the product. Page blueprints render only after human approval and are labelled as drafts needing review, so generated copy can never be mistaken for a measurement. | ✅ (surface-level explainers, always rendered) |
> | O-series (orphan-detection coverage, 2026-08-29) | *No new codes* — but a V4-shaped honesty surface on an existing one. `ORPHAN_PAGE` is now suppressed when the crawl did not cover the whole site, and the Orphaned Pages panel renders **why** instead of a zero: a partial scan's zero orphans is "not checked", not "none found". This is "how it can mislead" applied to the *absence* of a finding — the case a reader is least equipped to question, because nothing is on screen to doubt. The `ORPHAN_PAGE` caveat also now names the ways a link can be real but unseen (JavaScript, query-driven listings, skipped WordPress archives, pages that failed to fetch). | ✅ for the panel/tile/PDF/Excel disclosures, which always render when coverage was short. ⚠️ the code's new `how_it_can_mislead` field in `issueHelp.js` is **data only** — no component reads that field yet, here or on the ~30 pre-existing entries that carry it. Wiring it is v4 content-pass work. |
> | IM1 (image dimensions, 2026-08-30) | *No new codes* — but four existing ones stop being silently dead: `IMG_OVERSCALED`, `IMG_NO_SRCSET`, `IMG_DUPLICATE_CONTENT`, `IMG_SLOW_LOAD` had no pixel data and could not fire in 156 jobs. `images_measured` / `images_measurable` disclose the shortfall, so an unmeasured image renders as *not checked*, never *clean*. | ✅ (disclosure surface; the four codes' own explainers are v4 content-pass work) |
> | **V1 — evidence basis (2026-08-30)** | *No new codes* — and the most V4-shaped change in the product so far. Every one of the 170 codes now declares whether it rests on a published source (107), on TalkingToad's own judgement (57), or on a measurement made during the crawl (6). `docs/issue-codes.md` renders each basis, and a citation whose check fires on a number the source does not publish must carry **What the source does not say**. This *is* "how it can mislead", written once per code and enforced by tests rather than by good intentions — and it settles the question the v4 content pass would otherwise have had to answer 170 times: what may this explainer claim? | ✅ (all 170 codes; rendered in the generated docs. The v4 content pass should treat `authority.yaml` as the source for each explainer's confidence/mislead sections rather than re-deriving them.) |
> | **D5 — the re-check reports what it checked (2026-09-01)** | *No new codes* — a V4 honesty surface on an **action** rather than on a finding, and the first one prompted by a user saying the feature "doesn't seem to do anything". The Page Audit re-check discarded its whole response, so success, no-change and outright failure all rendered identically; a page blocked by Cloudflare (returned as HTTP 200 with a caveat) looked like a plain reload. Worse, it *resolved* the 24 `needs_full_crawl` codes it had simultaneously declared it could not run — deleting them, dropping them from the health score, and ledgering them as fixed. Those findings are now carried over unchecked and **named as not re-checked**, and the panel states resolved / still present / newly found. "How it can mislead" applied to a verification step: the operator's question is *did my fix land*, and the honest answer is sometimes *this screen cannot tell you — run a full crawl*. | ✅ (action-level explainer, always rendered; the carried-over block names the codes and the reason. The 24 codes' own `how_it_can_mislead` entries remain v4 content-pass work.) |

> | **D6 — the Page Audit names the offending items (2026-09-01)** | *No new codes* — V4's **good vs bad, concrete** applied to the operator's own page. "25 external links open in a new tab without rel=noopener" is a diagnosis; *these twenty-five links, by anchor text and href* is something a nonprofit staffer can act on without knowing what `rel=noopener` means. The evidence had existed since 2026-08-29 and reached one screen only. Now on both, plus a live "Get full details" read that stores nothing — and, in the V4 spirit, it states what it still cannot show (`truncated_at_capture`) and distinguishes "nothing to list" from "nothing recorded" (`evidence_basis`), so a short list never reads as a complete one and an empty one never reads as clean. | ✅ (rendered on every issue; the per-code explainers for these codes remain v4 content-pass work) |

> | **E6.1 — what counts as a card (2026-09-01)** | *No new codes* — a V4 **"how it can mislead"** failure caught in the wild, on a check that already had an explainer. `LINK_STACKED_DUPLICATE` said *"2 links in one card"* while grouping by `<main>`, so 90% of its output on a real site described something that did not exist. The user's report was *"I can't find it"* — the correct response to a confident, specific, false claim, and the hardest kind for a reader to challenge, because the finding named a real URL on a real page. The fix is structural (a card is never the page's content region, is bounded in links and text, and matches classes on token boundaries), and the V4-shaped part is that the evidence now **names the container it grouped by**: a reader can see *what the tool called a card* and disagree with it. | ✅ (evidence-level explainer, always rendered; the code's own 6-part entry was already shipped with E6) |
> | **Phase 4 — four user-value features (2026-09-02)** | *No new codes* — striking-distance pages (with `basis` saying why an empty list is empty, and `null` rather than an invented query), a compare card that strikes an incomparable delta through with the reason, re-check-all in place (explicitly distinguished from Rescan in the button's own title), a WordPress audit that can finally be run from the app, and Fix Focus's third state `not_checked`. The V4 thread: every one of these could have shown a clean number for something it did not measure, and each says so instead. | ✅ (each surface explains its scope inline; no per-code explainer involved) |
> | **Phase 2 — the education layer shipped (2026-09-02)** | *No new codes* — **the v4 content pass itself, for all 170 codes.** Every entry now carries the seven parts in reading order, the caveat opens with its evidence tier and names a correct-looking-but-wrong result, and a substance guard rejects a vacuous one. Two lessons worth keeping: (1) a cold factual review found the only defects clustered in the three LLM-judged GEO checks, where the copy had invented statically-verifiable precision ("150 words", "more than half") that no constant backs — an explainer must describe the check that ran, and a language-model judgement must be called one; (2) the PDF printed every em dash in the new copy as `?`, so "teaches offline" was false until the cleaner transliterated. Backfilling the ~120 older codes, which this plan expected to be the bulk of the work, is done. | ✅ (all 170; `tests/test_issue_help_completeness.py` is the parity/lint test acceptance criterion 2 asked for) |
> | **ND1–ND3 — a duplicate names its partners (2026-09-02)** | *No new codes* — a V4 **"how it can mislead"** correction on an existing one, and the second finding this month whose evidence was rendered under the name of the variable holding it. `NEAR_DUPLICATE_BODY` appeared on one page per group, and its evidence line read "Members:" followed by a list that included *the page you were looking at* — a set where the reader needed a relationship, which taken literally says the page duplicates itself. On livingsystems.ca it often literally did: the bare origin and its slashed twin normalised to two URLs, so 19 of the 37 near-duplicate rows in the dev database were the home page against itself. Now every page in a group carries the finding and names the others under **"Near-identical to"**, and the origin is the root. The explainer's caveat says what the reader will otherwise mis-count: four rows for a group of four pages is four pages sharing one problem, not four problems — and it costs the health score once. | ✅ (`how_it_can_mislead` updated; the row-count/score distinction is stated where a reader would otherwise infer it wrongly) |
> | **WA1–WA5 — the WordPress audit, and a way to see the connection (2026-09-02)** | *No new codes* — a V4 honesty surface on an **integration**. The configuration audit had shipped a day earlier asking for REST routes that do not exist; every call 404ed and no user ever saw a report. Its capability probe accepted a 404 as a pass, so the audit believed it had verified an account it had not, and Site Health parsed every real WordPress payload to nothing. The V4-shaped part is the new **WordPress row in Connections**: it distinguishes *not configured* from *credentials rejected* from *logged in but under-privileged* — an editor can run every fix and still cannot list plugins, and one green tick for both would send the operator to a button that 403s. And the login error now names the URL it posted to, whether it was redirected, and the four causes it cannot tell apart, instead of asserting "check your password" at someone whose password was correct. | ✅ (integration-level explainer, always rendered; each state carries its own remedy) |
> | **SV1–SV2 — a finding that was wrong every time it fired (2026-09-03)** | *No new codes* — a V4 **"how it can mislead"** case caught in the wild on an existing one, and the most expensive kind: `SCHEMA_VISIBLE_MISMATCH` carries impact 6 and cites Google, so a false positive both deducts heavily and tells a nonprofit they may be penalised. It compared a JSON-LD value that still held `&#8217;` against visible text where the entity had already been decoded, and reported text identical to a reader as missing from the page. 98 of 98 headline findings were that artifact. The V4-shaped part is what the report now shows: the value is decoded before display, so the operator sees the words they would see in the WordPress editor instead of `Emotions don&#8217;t take a vacation` — a finding you cannot match against your own page is one you cannot act on or disagree with. | ✅ (the code's own six-part explainer was already shipped; this fixes what the evidence line renders) |
> | **P7.1 — panel explainers (2026-09-04)** | *No new codes* — the V4 five-part shape applied to **tools** rather than findings, which is the half of the education layer that was still missing. Nine panels now carry what it is · why it's useful · good vs bad · how it can mislead · how to use, from one component and one data file. The four that had nothing are the ones that CHANGE a nonprofit's site, and their caveats are the point: a FAQ-schema refusal usually means JavaScript-only answers Google cannot see either; GEO settings are unverified inputs that reach every generated alt text and EXIF field; the image score measures metadata and weight, not whether the picture is any good; and batch optimisation uploads new files while your pages keep serving the old ones until you swap them by hand. That last one is "how it can mislead" at its most literal — the tool finishes successfully and the site is unchanged. | ✅ (9 panels; substance enforced by a test that is itself proved able to reject a vapid caveat) |
> | **Dashboard-accuracy remediation, Phases 1–3 (2026-11-28)** | *No new codes* — the V4 standard applied to the **absence of a measurement**, which is the one thing every surface in the product had been rendering as a number. Three cycles, one lesson. (1) An HTML-only scan measures image accessibility and nothing else, and the dashboard showed the three unmeasured axes as **100/100** — a site nobody had looked at that closely, reported as flawless. Unmeasured is now `null` end to end: the column, the model, the weighted average (renormalised over what was measured), the PDF and the bar, which says "not measured" rather than drawing a red zero, because `null >= 80` is false and `Math.round(null)` is 0. (2) The GSC ingest said "Performance data ingested successfully" and named no month, while every figure beneath it is per-month and the pull was a rolling window labelled with the clock's month — it now names the month, the exact days, and says plainly when Search Console has not finished settling them. (3) Six parser defects, each of which made a real page look clean: a page the owner had excluded with `content="none"` was audited as indexable, a page with a description was reported as missing one, and a page with 301+ CTA elements was **dropped from the crawl** by a typo in the log line whose whole purpose was to announce what it dropped. The V4 thread: in all three the product was not failing — it was answering confidently, and the confident wrong answer is the one the reader acts on. | ✅ (not-measured states explained where they render; `docs/thresholds.md` carries the new `GSC_SETTLE_LAG_DAYS` bound and §4.19 the parser-fidelity table) |
> | **Dashboard-accuracy remediation, Phase 4 (2026-11-28)** | *No new codes* — the V4 standard applied to **why a scan produced no findings**, which until now the product could not distinguish from a clean page. A single-page scan of a Cloudflare-blocked, login-walled or rate-limited URL came back `complete` with zero issues; the operator had no way to tell that from a page that passed. It now fails, and the failure says which of those happened and whether re-running helps — a 401 needs credentials, a 403 needs the firewall opened, a 429 needs a wait, and those three remedies have nothing to do with each other, so "please try again" (what the page said before) was wrong advice in two cases out of three. 404 stays a finding, because "this page does not exist" is an answer. The second half is the same lesson applied to **comparison**: the baseline was "the other recent scan" rather than "the scan before this one", so opening an older report showed every delta with its sign inverted — a site that had got worse read as improved, which is the one direction of error an operator will never question. And `confidence_label`, the evidence tier the V4 content pass writes for every AI-readiness finding, turned out never to have been persisted: the PDF's "Evidence:" line had not printed once in production. | ✅ (reasons rendered on Progress and on the home page; §4.20 carries the per-status copy and the conclusive/inconclusive rule) |
> | **Dashboard-accuracy remediation, Phase 5 (2026-11-28)** | *No new codes* — the V4 standard applied to **what an AI feature says when the AI did not answer**. Four of the five exits from the image analyser returned scores anyway: three zeros for a blocked URL, a failed download, a missing API key or a provider error, and three 50s when the model's reply would not parse. The 50s were the more dangerous half, because 50/100 is exactly what a mediocre photograph would score. But the zeros did the real damage: the endpoint filed a finding on any score under 70, so every one of those failures wrote two accessibility findings and a score onto the image — a nonprofit with no API key configured got told its photographs had inaccurate alt text. A failure now says so, in words, says that nothing about the image was changed, offers the raw model reply to anyone debugging it, and shows no score, no suggestion and no Apply button — that button had been offering to write the image's own existing alt text back to WordPress as a model's recommendation. | ✅ (the failure states its reason on both AI surfaces; §4.21 carries the five exits and the mean-of-what-was-measured rule) |
> | **Dashboard-accuracy remediation, N1/N2 — a stored field is a readable field (2026-11-29)** | *No new codes* — the V4 standard applied to **a disclosure that disclosed nothing**. The external-link panel exists to tell the operator how many of a page's outbound links were actually checked, which is exactly the honesty V4 is about: say what you measured and what you did not. It read **0 of 0** on every job, and the "Checking external links" and "Analyzing images" panels had never appeared at all. The value was correct in the database and was thrown away twice on the way to the screen — once by a read path that enumerated 24 of 32 fields by hand, and again by a status endpoint that did not serialise the three fields the panel reads. Also fixed: WordPress caption and description, assigned on the same four lines as alt and title and then saved into columns that did not exist, so the caption appeared once and was gone on the next read. The V4 thread: a product that explains itself has to be able to read back what it recorded, and eight of these eight were siblings of a ninth the author had already found, named and fixed alone — so the guards here are structural, and fail on the next one rather than on this one. | ✅ (the two live panels now render; §4.23 carries the ten fields and the two class guards) |
> | **Dashboard-accuracy remediation, Phase 6 — SSRF and the sitemap path (2026-11-29)** | *No new codes* — the V4 standard applied to the product's own safety claim. The docs say every fetch is checked before it leaves and again on every redirect; for robots.txt and the sitemap that was true of the first request only, and child sitemap URLs — addresses chosen by the site being audited — were fetched with no check at all. A sitemap index naming itself recursed until the interpreter stopped it. Nothing here is visible on a dashboard, which is the point worth explaining: the operator is pointing this tool at a site they do not control, and "we only fetch what we checked" is a promise the tool makes on their behalf. It is now enforced in two places — at the client, which sees redirects, and inside the two modules that issue raw fetches, which keeps the promise whatever caller arrives next — and a test refuses any new unguarded HTTP client that does not say in writing why it is safe. That test then earned its own worked example: it matched async clients only, reported a clean class, and missed the one synchronous client in the codebase — the AI advisor's page fetch, with the identical defect. The lesson is the one worth teaching with it: a rule enforced by a test is enforced only as widely as the test can see, so the test's own reach needs checking. | ✅ (§4.24 carries the two layers, the bounded recursion and the advisor sibling; docs/thresholds.md carries the depth bound) |
> | **Dashboard-accuracy remediation, Phase 7 — three dead UI contracts (2026-11-29)** | *No new codes* — the V4 standard applied to **what an empty panel means**. Three shipped features had never worked: the By Page tab reported "no crawled pages" for every job, "Mark as fixed" did nothing, and the orphaned-images tab showed an empty list with a negative count of images in use. None of them crashed. Each was a request the server rejected, and each panel drew that rejection as a result — and an empty result looks exactly like a clean site, which is good news. That is the thing worth explaining to an operator: this tool's job is to tell you what to fix, so the most dangerous answer it can give is a confident, calm nothing. Four panels now distinguish "your site has nothing to report" from "we never got an answer", and say which. The tests that guard it read the frontend's own source for what it sends and asserts the API agrees, because the two frontend tests covering these calls were green throughout — one of them had written the bug down as the contract. | ✅ (§4.25 carries the three contracts, the duplicate-model cause and the mechanism) |
> | **Dashboard-accuracy remediation — the orphaned-media stat tiles (2026-11-29)** | *No new codes* — the V4 standard applied to a **number on screen that was never measured**. Two of the three tiles on the Orphaned Images tab were computed from the orphan list alone, which cannot yield the size of a media library by any arithmetic: a site with 400 images and 7 unused ones was told "Total WP Media 7 / Orphaned 7 / In Use 0". The expression was long enough to look like a calculation, and that is what hid it — a blank would have been questioned, where a number that arrives with arithmetic attached reads as having been worked out. This is the example to teach the rule with: a tile never computes a number from a field that is absent, and where the figure genuinely cannot be known — a partial scan never contacts the media library — the honest output is an em dash and the words "not reported by this scan", not a plausible zero. | ✅ (§4.26 carries the reduction, the named-pair return and the absence rule) |
> | **Dashboard-accuracy remediation, Phase 8 item 1 — an error page is not content (2026-11-29)** | *No new codes* — the V4 standard applied to **what a broken link costs on the dashboard**. A page that answered 404 was compared against the site's real pages, so seven dead internal links produced seven broken-link findings plus twenty-one invented ones: duplicate titles, duplicate descriptions and missing canonical tags, each citing the six other nonexistent URLs as the pages it duplicates. 158 such rows are in this project's own database across 29 jobs. The lesson an operator needs is what to do with the report: fix the seven links and the other twenty-one findings vanish, because they were never about the site. The lesson for the tool is where a guard belongs — the rule "error pages are not real content" was written down, in a comment, 47 lines after the line that put the error page into the comparison. | ✅ (§4.27 carries the 47-line gap, the one-definition fix and the link-graph exception) |
> | **Dashboard-accuracy remediation, Phase 8 item 5 — four counts that disagreed with their own data (2026-11-29)** | *No new codes* — the V4 standard applied to **a count the operator is asked to trust**. A severity tab grouped the first 100 findings and labelled the result "N Affected Pages", next to a Summary tile that had counted the whole job; a site with no XML sitemap scored exactly as a site with one, because that one finding was built by hand and never priced by the catalogue; a job with exempt anchors advertised 230 findings over 5 pages while holding 198 over 4; and a page missing its canonical tag was charged twice for the same missing line of HTML. The lesson an operator needs is that a number on this dashboard is either the whole population or says what it is a part of — nothing in between. The lesson for the tool is that three of the four had a correct implementation of the same rule a few lines away, and the fourth had a comment claiming a completeness the guard could not have. | ✅ (§4.28 the unpriced finding, §4.29 charged once, §4.30 the filtered total, §4.31 the whole list) |
> | **Dashboard-accuracy remediation, Phase 8 item 2 — a check has three outcomes, not two (2026-11-29)** | **Four new codes** — `HTTPS_REDIRECT_UNVERIFIED`, `LLMS_TXT_UNVERIFIED`, `AI_TXT_UNVERIFIED` (all impact 0) and `BROKEN_LINK_4XX` (impact 2). Three site-root probes compared a status to 200, but a failed request returns status 0, so a timeout against the http:// address told the owner to configure an HTTPS redirect that already worked — the heaviest site-root finding in the catalogue, filed because we never got an answer. Meanwhile every 4xx outside 404, 410 and the bot-blocked family produced no finding at all while the link counted as checked, and a 501 from a destination that serves GET perfectly well was reported broken. The lesson an operator needs is the difference between the three new codes and the findings they replace: **unverified means we could not reach it, and that is not a defect on your site** — it is worth zero on the score and it is in the panel where the check you expected would have been. The lesson for the tool is that a check written with two branches puts its non-answers in whichever branch happens to be the `else`, and one test that sweeps the status space finds what a test per remembered status cannot. | ✅ (§4.32 the probes and the known tier inconsistency, §4.33 the method refusal, §4.34 the silent range; four issueHelp entries, each naming its false positive and false negative; docs/thresholds.md carries the four status sets) |
> | **Dashboard-accuracy remediation, Phase 8 item 7 — the data layer's stated contract (2026-11-29)** | *No new codes* — the V4 standard applied to **two comments that were the only statement of a rule**. `normalise_url`'s docstring promised a sorted query string; its own comment sixteen lines down promised the opposite, and the code followed the comment, so a site that spells one query string two ways got one page audited twice — fetched twice, counted twice in the page total, and reported as a duplicate of itself. The query parameters are sorted by name now (stable, so a repeated key keeps its order), and the lesson an operator needs is narrow and worth saying: `?a=1&b=2` and `?b=2&a=1` are one page, while `?page=2` and `?page=3` are two, and a canonicaliser that merged those would hide pages from the audit without saying so. The second half has no dashboard surface at all, which is why it belongs here: 60-odd schema migrations ran inside handlers that swallowed every database error as "the column already exists", so a read-only database came up with 11 of 37 columns and reported a successful startup. Nothing the operator sees is wrong — the app simply 500s, and the logs blame the reader rather than the startup. The lesson for the tool is the generalizable one: a handler that names the error it expects gives every other error in that class the expected one's recovery. | ✅ (§4.35 the identity function and what stays distinct, §4.36 the migration rule, the idempotence control and the non-daemon-thread trap) |
> | **Dashboard-accuracy remediation, Phase 8 item 4 — a pass that fell short says so (2026-11-29)** | **Five new codes** — `IMG_SIZE_UNREPORTED`, `PDF_SIZE_UNREPORTED`, `IMG_OVERSCALE_UNCHECKED`, `CHECKS_INCOMPLETE` and `SITE_CHECKS_INCOMPLETE`, all impact 0. Five separate places did work, could not finish it, and rendered the shortfall as a clean result: one slow image host emptied the size cache for *every* image in the job, so three genuinely oversized images produced no finding because of a fourth, unrelated one; a crashed checker left a page indistinguishable from a page that passed, and a bad entity config removed four contact-detail checks from the whole site while the panel read as all-correct; two external-link caps dropped links the UI counted as "checked"; a chunked image with no `content-length` passed the size limit in silence and showed "Size: 0 KB"; and an image with no declared display width produced exactly what a correctly sized image produces. The lesson an operator needs is the difference between these five notes and silence: **a note worth zero on your score is us telling you what we could not check, and the right response to most of them is to look rather than to fix.** "847 external links found, 500 checked" is a number an operator can act on; "847 checked" was not. The lesson for the tool is the one the mutation run taught: the first version of the slow-host test passed with the broken code restored, because the dimension pass downloads images anyway and was filling the gap — **before trusting a test of a partial-results fix, mutate the fix away and check the test notices.** | ✅ (§4.37 the log adapter that discarded every disclosure, the HEAD pass and the external caps; §4.38 the single size resolver and why a measured body outranks the header; §4.39 `declared_width` and why no rendered width is computed; §4.40 the one collector feeding both scopes, and why scope limits and runtime failures stay apart) |
> | **Dashboard-accuracy remediation, Phase 8 item 3 — the template is not the page (2026-11-30)** | *No new codes* — four existing codes stopped being wrong. The crawler had no single answer to "which part of this page is the content?", so four checks answered it differently about the same page: three helpers deleted the nav, header and footer out of the shared document partway through building the result, which meant everything read after them saw a different page from everything read before them; the word counter removed chrome by tag name but counted a hidden cookie banner, a `<noscript>` block and all 34 options of a country dropdown; and the citation check counted a footer Facebook icon as a source. The numbers an operator can see: a 152-word fees page reported 455 words and therefore was never flagged as thin, a footer FAQ widget was reported as "FAQ section with no schema, question_count: 0" on a page with no questions at all, and `EXTERNAL_CITATIONS_LOW` could not fire anywhere on a site whose footer has four social icons. The lesson an operator needs is why a word count is a judgement and not a fact: **we count what we believe is your content, and the boundary is a guess from your markup** — so the page says where it drew the line, and a theme that puts everything inside its footer is counted with the footer and said so rather than scored as empty. The lesson for the tool is the sharper one: every one of these four shipped under tests that called the helpers directly, one at a time, on a fresh copy of the page — **a unit test on a fresh input cannot see state the pipeline has already destroyed**, and the fix for a mutation bug is to test the pipeline. | ✅ (§4.41 the one content scope, why left-to-right argument evaluation was the hidden mechanism, the chrome flag as a label rather than a deletion, what `_is_hidden` cannot see, and the all-chrome fallback) |
> | **Dashboard-accuracy remediation, Phase 8 item 6 — a check that cannot see its subject reports a clean result (2026-11-30)** | *No new codes* — four existing contact-detail checks stopped looking at one page only. The checks that read your `Organization` markup — placeholder text, the plugin's default opening hours, a field left empty, missing name/address/phone — only ever opened your home page. Put that markup on `/about` instead, which is perfectly ordinary, and every one of them reported nothing: not "we could not find your details", but the same blank space a site with correct details gets. The common WordPress arrangement is worse again — a tidy company block on the home page and a broken business block on `/contact` — because the home page looked fine, so `/contact` was never opened. The lesson an operator needs is the one this whole phase keeps teaching, in its plainest form: **a blank space means we looked and found nothing wrong; it must never mean we did not look.** Now every page carrying your own markup is read, the findings are merged into one row each so a footer block repeated on forty pages is one settings error and not forty, and each row names the pages to edit. The lesson for the tool is about the fallback that was supposed to handle exactly this: it was written, it read correctly, and it could never run, because the condition above it was always true — **unreachable code that describes the behaviour you want is worse than no code, because it answers the next reader's question wrongly.** | ✅ (§4.42 which pages are inspected and why the home page is always one of them, the ownership table and why the stricter rule applies only to the newly reached pages, the false negative that choice accepts, and where the row tells you to edit) |
> | **Dashboard-accuracy remediation, Phase 9 item 9.1 — a crawl that stopped early still says what it had seen (2026-11-30)** | *No new codes* — a cancelled scan stopped hiding its own coverage. Stop a scan after it has read a few pages and the result used to say it had seen **zero images**, when it had just found two on every page it opened. Nothing was broken in the counting; the number was simply never filled in, and an empty count does not arrive on screen as empty — it arrives as nought. "0 images found" is a statement about your site. "We stopped before looking at your images" is a statement about the scan, and only one of them was true. The same gap left the scan unable to say which checks had been switched on, and reported no pages skipped on a scan that had already skipped one. What an operator needs from this is the rule in its sharpest form: **a number is a claim.** A blank you never filled in still shows up as a measurement, so a cancelled scan now says "saw two, checked none" — which is both true and impossible to mistake for a site with nothing to check. The lesson for the tool is about where results get built: the same correction had been made at this very spot a day earlier for outbound links, three lines above the image counts, and was not carried across to them. **A result built in more than one place has as many of these bugs as it has places, minus one.** It is now built in exactly one. | ✅ (§4.43 why a default is a confident zero rather than a blank, the three properties that make one assembly point work, the exit that the API cannot reach and why it is still named, and the one ambiguity left on purpose) |
> | **Info tiers + `info_detail` (2026-09-01)** | *No new codes* — the info band (123 of 170 codes) is now graded Key / Notable / Low from the impact each code already carries, and a scan chooses which tiers it shows **and scores**. The V4-shaped part is the discipline around a score that the operator can legitimately raise: the level is printed under the number, the Info card shows scored beside excluded, revealed rows are dimmed as "not counted", exports carry the caveat, and two scans at different levels are declared not comparable. It is "how it can mislead" applied to a *setting* — the first case where the misleading artifact would be one the user chose on purpose, which is exactly when a reader stops questioning it. | ✅ (setting-level explainer on the home page and under the score; the tier label rides on every info badge) |
> | **Rescan (2026-09-01)** | *No new codes* — a V4 explainer attached to an **action**, like D5. Re-running a scan by hand meant re-selecting every setting from memory, which quietly produced the most misleading artifact the product can make: a before/after health-score delta where part of the change is a change in *what was measured*, not in the site. The Rescan button reuses the original job's settings precisely so the comparison means what a reader will assume it means, and the user guide says so in those words. The single-page arm is the same lesson in miniature — a one-page audit that silently rescanned as a 500-page crawl would have been a "successful" 202 describing a different thing entirely. | ✅ (user-guide explainer covering what is reused and why comparability depends on it) |
>
> **Takeaway for the v4 content pass:** newer codes are the proof-of-concept; scope the
> pass as "bring the ~120 pre-2026-05 codes up to the M3.1 entry shape," not "write all
> from scratch."
>
> **And one shape the tally did not have until D5:** every row above explains a
> *finding*. D5 explains an *action* — what a button did, what it could not do, and
> what its silence meant. Verification controls need V4 treatment as much as codes do,
> because a control that reports nothing is read as a control that found nothing.

### GA3 — FAQ Schema Generator (a *tool*)
- **What it is:** generates ready-to-paste FAQ schema (JSON-LD) built from your
  organisation's topics and locations.
- **Why it's useful:** long-tail FAQ questions are exactly what AI engines and search
  match against; structured FAQ markup makes your answers eligible for rich results and
  AI citation.
- **Good vs bad:** a 6+-word specific question ("What should I expect from grief
  counselling in Vancouver?") vs a short head term ("counselling") everyone competes for
  and AI can't anchor to.
- **How it can mislead:** the tool generates *anchors*, not verified answers — you must
  write accurate answers; schema for content you can't honestly answer can hurt trust.
- **How to use:** paste the JSON-LD into the page, then replace the draft answers with real ones.

### GA4 — Authoritative Entity Schema Factory (a *tool*)
- **What it is:** builds JSON-LD that tells search and AI engines who your organisation
  is, what services it offers, and which authoritative entity (Wikipedia/Wikidata page)
  it corresponds to.
- **Why it's useful:** a `sameAs` link to an authoritative entity is a strong
  disambiguation signal — it helps AI engines confidently identify and cite your org.
- **Good vs bad:** linking to your real Wikipedia/Wikidata entity vs leaving it blank
  (no disambiguation) or pointing at an unrelated page (actively misleading).
- **How it can mislead:** schema must match what's visibly on your page and be truthful;
  claiming services or an identity you can't back up can hurt trust and eligibility.
- **How to use:** set your entity URL in GEO settings, generate, paste the JSON-LD into the page.

### M3.1 — `SCHEMA_VISIBLE_MISMATCH` (an *audit code* — the issueHelp.js shape)
This is the **first `issueHelp.js` entry shipped with the new `good_vs_bad` and
`how_it_can_mislead` fields** — i.e. the concrete template for the eventual content pass
over all ~132 codes. Verbatim:
- **What it is (`definition`):** one or more values declared in this page's JSON-LD
  (headline, name, FAQ answer, address) do not appear anywhere in the visible text.
  Google explicitly requires markup content to also be visible.
- **Why it matters (`impact`):** *Evidence tier: Established.* Mismatched structured data
  risks losing rich-result eligibility and may be viewed as deceptive by AI search
  systems — directly affecting whether the page is cited.
- **Good vs bad (`good_vs_bad`):** Good — JSON-LD headline "Grief Counselling Services"
  and the H1 reads the same. Bad — JSON-LD says "Best Therapy in Vancouver" but no such
  text appears: invisible keyword stuffing in markup.
- **How it can mislead (`how_it_can_mislead`):** a page can have valid JSON-LD that passes
  syntax validators yet declares content the user never sees; this catches that specific
  gap. It does *not* flag missing fields — only present fields whose values are absent.
- **How to fix (`fix`):** add the declared value to the visible content, or update the
  structured data to match what's shown (check your SEO plugin's schema settings).

> **Implication for the content pass:** the `issueHelp.js` schema already tolerates the
> richer `good_vs_bad` / `how_it_can_mislead` fields (parity tests pass). So the v4 content
> pass can adopt M3.1's entry as the literal field template and extend codes incrementally.

---

## Scope (when scheduled)

### In scope
- A **content pass** over all ~132 issue codes: bring each `issueHelp.js` entry up to the
  6-part template, especially fields 4 (good/bad) and 5 (how it can mislead).
- The same for **non-issue features** (FAQ generator, schema factory, GEO report, image
  optimization, etc.) — a short "what it is / what it's useful for" for each major panel.
- **Surfacing:** an expandable "Learn more" / "Why this matters" affordance in the UI
  wherever a code or feature appears (extends existing help tooltips — no nav restructure).
- **Reports:** the PDF/Excel exports include the explanation (or a condensed form) so the
  audit is self-teaching offline.
- **Honesty guard:** the "how it can mislead" + evidence-tier field is **mandatory** — a
  help entry without it is incomplete (candidate for a parity/lint test).

### Out of scope (v4)
- Video/interactive tutorials.
- Per-customer/localized explanation variants.
- AI-generated explanations (these should be human-reviewed canonical copy, not generated
  per request).

## Possible acceptance criteria (draft — refine when scheduled)
1. Every issue code in `_CATALOGUE` has an `issueHelp.js` entry covering all 6 template parts.
2. Every entry has a non-empty evidence-tier + "how it can mislead" field (enforced by a
   parity test alongside the existing catalogue↔help checks).
3. Each major UI panel has a one-paragraph "what it is / why it's useful" explainer.
4. PDF export renders the explanation layer for every flagged code.
5. A documented **style guide** for explanation copy (reading level, no-jargon rule,
   the show-don't-assert rule for good/bad examples).

## Notes for the future author
- This is **content + light UI**, not deep engineering — most of the work is careful writing
  at the right reading level, plus a help-completeness parity test and a render surface.
- The GA1 example above is the bar. If a new explanation isn't as clear as that one, it isn't done.
- Keep it honest: the "how it can mislead" field is what separates a coach from a black box.

---

*Created 2026-05-31 from the GA1 / `GEO_SUMMARY_BURIED` explanation, judged the model for
how every TalkingToad feature should teach the user. Save for future work; not scheduled.*
