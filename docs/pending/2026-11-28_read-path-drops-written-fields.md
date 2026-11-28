---
title: Read paths drop fields the write paths persist (N1, N2)
status: pending
created: 2026-11-28
author: Claude Opus 5
found_by: tests/test_store_roundtrip_contract.py (Phase 0.1)
parent_spec: docs/pending/2026-11-28_dashboard-accuracy-remediation.md
---

# Read paths drop fields the write paths persist

Found by Phase 0.1 on its first run, which is what Phase 0 is for. Neither
defect is in the approved remediation spec, so per that spec's scope rule
(§1, "Scope boundary") they are filed here for approval rather than folded in.

Both are the same class as the approved item 4.3 (`confidence_label`): a field
the product computes and stores, and the read path never returns. Both are
narrower in cause and easier to fix than 4.3, because in these cases the data
is already sitting correctly in the database.

---

## N1 — eight `CrawlJob` fields are written, then dropped on every read

**Severity: high.** This one silently zeroes a disclosure figure, which is the
failure mode the review called the worst direction for this tool.

`update_job` (`api/services/sqlite_store.py:374-428`) allowlists 32 fields and
writes them correctly. `_row_to_job` (`:2054-2094`) rebuilds the `CrawlJob` from
an **explicit keyword list** and omits eight of them. The omitted fields fall
back to the model's own defaults, so every consumer of `get_job`,
`list_recent_jobs`, `list_jobs_by_domain` and `active_jobs_for_domain` reads the
default instead of the stored value.

Verified by writing through `update_job` and comparing the raw column with the
value `get_job` returns:

| Field | Raw column in DB | Via `get_job` | Model default |
|---|---|---|---|
| `external_links_total` | `7` | `0` | `0` |
| `external_links_checked` | `7` | `0` | `0` |
| `phase` | `'crawling_pages'` | `'queued'` | `'queued'` |
| `robots_txt_found` | `1` | `None` | `None` |
| `robots_txt_rules` | `'["a"]'` | `None` | `None` |
| `sitemap_found` | `1` | `None` | `None` |
| `sitemap_url_found` | `'https://e.org/sm.xml'` | `None` | `None` |
| `sitemap_url_count` | `0` | `None` | `None` |

**What the user sees.** The external-link coverage disclosure reads **0 of 0**
on every job, however many links were checked — a disclosure the review
identified as one of the codebase's genuinely good habits, reporting nothing.
robots.txt and sitemap status never read as found. `phase` is permanently
`queued`, so any surface showing crawl phase shows the wrong one. Note that
`_run_single_page_scan` (`api/routers/crawl.py:2490`) writes
`robots_txt_found`/`robots_txt_rules` through this same path, so the single-page
scan records robots data the dashboard can never display.

**Why it survived.** Nothing asserted a job field across the store boundary.
The same defect was diagnosed for a *single* field and fixed in place —
`sqlite_store.py:2075-2079` carries a comment on `issue_emission_version`
reading "Without this the model DEFAULT wins and every job claims the CURRENT
stamp ... the column, the field and the write all shipped and the feature did
nothing (P12)". The author found this bug, named the pattern, fixed one
instance, and eight siblings in the same function still have it. That is the
parent review's central finding, reproduced exactly.

**Fix.** Read all eight in `_row_to_job`, with the JSON-decode treatment the
neighbouring blob fields already use for `robots_txt_rules`.

**Fix the class, not the instances.** An explicit keyword list that must
mirror a 32-name allowlist will drift again. Add a test asserting that every
field in `update_job`'s `_ALLOWED` set round-trips through `_row_to_job` —
`tests/test_store_roundtrip_contract.py` already reads that allowlist out of
the store rather than copying it, so the guard costs one assertion.

**Acceptance:**
- Each of the eight round-trips (already asserted by Phase 0.1 — eight red
  cases go green).
- A test that fails if a name is added to `update_job`'s allowlist and not to
  `_row_to_job`.
- The external-link coverage surface shows the real checked/total figures.

---

## N2 — image `caption` and `description` are saved into nothing

**Severity: medium.** User-visible: the value appears once and then disappears.

`api/routers/crawl.py:3637-3655` fetches WordPress Media Library metadata and
assigns it:

```python
image.alt = wp_alt
image.title = wp_title
image.caption = wp_caption
image.description = wp_description
```

and the same handler then calls `await store.save_images([image])`. But the
`images` table has **no `caption` and no `description` column** (`long_description`
is a different, GEO field), `save_images`' INSERT lists 31 columns and neither is
among them, and `_row_to_image` (`:2342-2374`) does not read them.

`alt` and `title` do persist. So of the four fields assigned together on
adjacent lines, two survive and two are discarded in silence.

**What the user sees.** The fetch endpoint returns the caption in its own
response (`crawl.py:3767` serialises `"caption": img.caption`), so it renders
once. On any later read it is `None`.

**Fix — decision required.** Two defensible answers, and this needs a product
call rather than a guess:

1. **Persist them.** Add `caption` and `description` columns, write and read
   them. Correct if the dashboard is meant to show WP caption/description
   as image metadata.
2. **Make them transient by design.** Drop both fields from `ImageInfo`, keep
   them in the fetch handler's local response only, and declare them in
   `_KNOWN_UNPERSISTED` with that reason.

*Recommendation: (1), persist them.* They are set on the same lines as `alt` and
`title`, which do persist; the asymmetry reads as an oversight rather than a
design. Option 2 is cheaper but leaves the fetch response showing a value no
other surface can ever show, which is its own small inconsistency.

**Acceptance:** whichever option is chosen, the two Phase 0.1 red cases must go
green — by persisting the fields, or by declaring them with a stated reason.
A silent skip is not an acceptable outcome for either.

---

## Not in scope here

The review's §8 leads remain unconfirmed and are Phase 8 of the parent spec.
Nothing in this document changes the catalogue, the GUI, or any numeric
threshold.
