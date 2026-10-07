# Micro-spec: A malformed href must not be able to abort a crawl

**Date:** 2026-10-07
**Status:** PENDING OWNER APPROVAL — no source code touched until this is reviewed.
**Spec IDs:** LX1 (the fetcher must not raise on a URL it cannot build), LX2 (one
external link cannot abort a job), LX3 (a malformed href is reported as the site defect
it is, not as a timeout).
**Extends:** `api/crawler/fetcher.py` (`fetch_page` exception taxonomy),
`api/crawler/engine.py` §5 external-link phase, `api/crawler/checkers/` (one new code,
only if LX3 is approved).
**Relates to:** `LEARNINGS.md` P14 (an error reported to the user as a different kind of
error), P2 (a partial failure that leaves no trace), P16 (a capability added at one front
end only).

---

## Problem & context

`https://www.kcfamilysystems.org/` cannot be scanned. The job reaches the
`checking_external_links` phase, then dies:

| job_id | status | phase | pages_crawled | error_message |
|---|---|---|---|---|
| `19df1922-8090-48c1-9c9e-2e9a69fad523` | failed | checking_external_links | 109 | `Invalid non-printable ASCII character in URL, '\n' at position 80.` |
| `aa9d05d1-6a12-4903-8e02-d62be80e0861` | failed | checking_external_links | 109 | `Invalid non-printable ASCII character in URL, '\n' at position 80.` |

The page crawl itself **succeeds** (109 pages, sitemap declares 33). Every finding from
those 109 pages is discarded: `crawled_pages` holds 0 rows for both jobs, because the run
dies before the persist step. A whole-site audit is lost to one character on one page.

Reproduced end-to-end on 2026-10-07 by running `run_crawl()` directly against the site
with `engine._check_external_link` wrapped to log the URL (script retained in
`~/.hermes/cache/scratch/kc_probe.py`).

### The chain, each link verified

1. **Source defect.** `https://www.kcfamilysystems.org/other-bowen-organizations/`
   contains an unclosed attribute quote:

   ```html
   <li><a href="http://www.csnsf.org/borderprograms>http://www.csnsf.org/borderprograms</a></li>
   ```

   The `"` after `borderprograms` is missing, so the attribute value swallows every
   character up to the next `"` in the document — 317 chars of markup, `\n` and `\t`
   included.

2. **Parser keeps it.** `parser.py:_extract_links` does `tag["href"].strip()`; `strip()`
   removes only *leading/trailing* whitespace, so the interior `\n` survives. `urljoin`
   then **preserves** it: for a cross-scheme href (`http://` on an `https://` page)
   `urljoin` takes its `scheme != bscheme` early return and hands back the raw string
   unparsed. Verified:

   | base | href | `urljoin` result |
   |---|---|---|
   | `https://…` | `https://x.com/…\n…` | control char **cleaned** (`urlunsplit` on parsed components) |
   | `https://…` | `http://x.com/…\n…` | control char **preserved** (raw early return) |

   This is why exactly one link site-wide is affected: an `https://` href on this
   `https://` site is cleaned by `urljoin` before anything sees it, and the only
   malformed href on the site happens to be an `http://` one. A full sweep of all 33
   sitemap URLs found exactly 1 unfetchable href.

3. **Routed external.** `is_same_domain()` returns False → the URL enters the
   external-link queue, not the crawl frontier. The 109-page crawl therefore completes
   normally.

4. **Fetcher raises.** `_check_external_link` → `fetch_page` → `client.stream()` →
   `httpx.URL()` → `httpx.InvalidURL`.

5. **Nobody catches it.** `httpx.InvalidURL` subclasses **bare `Exception`** — verified:
   `InvalidURL.__mro__ == (InvalidURL, Exception, BaseException, object)`, and
   `issubclass(httpx.InvalidURL, httpx.HTTPError) is False`. `fetch_page` catches only
   `httpx.TooManyRedirects` (fetcher.py:366) and `httpx.RequestError` (fetcher.py:370).
   Neither matches.

6. **Abort.** The exception escapes `_check_external_link`, escapes `_check_one`,
   propagates out of `asyncio.as_completed` (engine.py:1124) and out of `run_crawl`.
   `routers/crawl.py:831` catches it and writes `status="failed"` — the job row above.

---

## Root cause — two independent defects

**D1 — `fetch_page` has an exception hole.**
Its contract is "never raise; return a `FetchResult` with `status_code=0` and an
`error`". That contract holds for `TooManyRedirects` and every `RequestError`, but not
for `InvalidURL`, whose only crime is that httpx chose to parent it directly on
`Exception` rather than on `HTTPError`. Any URL that reaches `fetch_page` unbuildable
crosses the whole module and lands in whatever `except Exception` is furthest up — here,
the job-failure handler.

**D2 — the external-link phase has no per-link guard, and the crawl loop does.**
The main crawl loop is already hardened (engine.py:766–770):

```python
try:
    result = await fetch_page(url, client)
except Exception as exc:
    log.warning("fetch_exception", extra={"url": url, "error": str(exc)})
    continue
```

The external phase checks up to `_EXTERNAL_LINK_CAP_PER_JOB` (500) third-party URLs with
no equivalent guard on `_check_one`. One bad URL out of 500 aborts the job and discards
the entire audit. This is the P16 shape: the same protection exists on one path and not
its sibling, so the sibling is where the failure lands.

---

## Verified **not** a vector

A remote server cannot trigger this by returning a redirect `Location` containing a
control character. Tested with a raw-socket server on 2026-10-07: `httpcore`/`h11`
rejects the header at the wire (`illegal header line`), which surfaces as a
`httpx.RemoteProtocolError` — a `RequestError` — and `fetch_page` catches it, returning
`status_code=0`. The defect is therefore **not** remotely weaponisable against an
arbitrary crawl target; it requires malformed markup on the audited site's own page.
Severity: data loss on the affected site, not a general denial of service.

---

## Proposed change

**LX1 — `fetch_page` must never raise on an unbuildable URL.**
Add `except httpx.InvalidURL` alongside the existing handlers (fetcher.py:366–377),
returning `FetchResult(url=url, final_url=url, status_code=0, error=f"INVALID_URL: {exc}")`.
Not retryable — the URL will never become valid. The guard goes at the deepest layer so
every caller (`engine`, `advisor`, `link_router`, `sitemap`, WP helpers) inherits it, per
the CLAUDE.md rule that a guarantee belongs in the one place it is enforced.

**LX2 — one external link cannot abort a job.**
Wrap the body of `_check_one` (engine.py:1092–1120) so a per-link failure degrades to
"not verified" for that link and the run continues, mirroring engine.py:766–770. Log at
`warning` with the URL. This is the defence that survives the *next* unanticipated
exception type, not just this one.

**LX3 — report it honestly (needs an owner decision; see Open questions).**
After LX1, the malformed link would arrive at the issue-emission code as
`status_code=0`, where it currently falls into the `EXTERNAL_LINK_TIMEOUT` branch
(engine.py:1163) and is described as *"did not respond — destination may be slow or
unavailable"*. That is false: we never sent a request. It is exactly P14, and the same
mislabel the repo already fixed for `PAGE_TIMEOUT` (R0.4, `_classify_fetch_error`).

Three options, in preference order:

- **(a) New code `LINK_HREF_MALFORMED`** *(recommended)*. Fires when an href as written
  cannot be turned into a URL — control characters, or an href so long it has plainly
  swallowed surrounding markup. It is a genuine editorial defect on the audited page
  (here: an unclosed quote that also corrupts the rendered list), the nonprofit can fix
  it, and it is currently invisible to them. Costs the full registry path per CLAUDE.md:
  `_CATALOGUE` + `_ISSUE_SCORING` + `frontend/src/data/issueHelp.js` + `docs/issue-codes.md`
  + parity tests. Needs a confidence label and the `authority.yaml` citation reviewed by
  the Architect before coding.
- **(b) Reuse `BROKEN_LINK_404`** — rejected: we did not receive a 404, and inventing one
  is the same class of lie as (o) above.
- **(c) Skip it silently and log only** *(fallback if (a) is too heavy for this cycle)*.
  Acceptable **only** with a disclosed count: the run must state "N links not checked"
  rather than presenting an unqualified all-clear. Bare silence is the P2 shape.

---

## Tests required

| Test | Asserts |
|---|---|
| `test_fetch_page_returns_result_for_unbuildable_url` | `fetch_page("http://x.com/a\nb", client)` returns `status_code == 0`, `error` starting `INVALID_URL`, and **does not raise**. Written against the real failure string. |
| `test_fetch_page_never_raises_invalid_url` | Adversarial: iterate `\n`, `\r`, `\t`, and a 10 000-char URL; assert no exception for any (the P10 "risky fix tested first" rule). |
| `test_external_phase_survives_one_bad_target` | Engine-level, using the recorded `other-bowen-organizations` href: a crawl whose external queue contains one unbuildable target reaches `phase == "complete"` with `crawled_pages > 0`. |
| `test_external_phase_guard_is_per_link` | Monkeypatch `_check_external_link` to raise a novel exception (not `InvalidURL`) for one target; assert the other N−1 results still land. Proves LX2 generalises past the type that motivated it. |
| `test_issue_for_unbuildable_href_not_timeout` | LX3 only: an unbuildable href emits `LINK_HREF_MALFORMED` (or the approved alternative) and **never** `EXTERNAL_LINK_TIMEOUT` / `EXTERNAL_LINK_SKIPPED`. |

Regression fixture: the raw 317-char `csnsf.org/borderprograms` href, verbatim, as a
string constant in the test — not a paraphrase (P27: a test that cannot fail against the
defect it names).

---

## Out of scope

- The WordPress-side repair of the unclosed quote on `other-bowen-organizations`. That is
  content, not code, and touches no WP API path.
- Normalising control characters out of hrefs in the parser. Tempting, but it would
  *hide* the markup defect and make LX3 unimplementable. The parser should keep reporting
  what the HTML actually says; the reporting layer decides what it means.
- Surfacing `error_message` in the UI. `Progress.jsx:103` shows only "The crawl failed.
  Please try again." — the operator gets no reason for the failure, which is why this
  took a DB query to find. Worth a separate small spec; flagged, not bundled.

## Open questions for the owner

1. **LX3 — (a), (b) or (c)?** A new issue code is a registry + scoring + frontend-help +
   docs change and per CLAUDE.md should go through the Architect for the confidence label
   and citation. (c) ships this cycle with a disclosure count and no new code.
2. **Should an `http://` href on an `https://` site be a finding in its own right?**
   Mixing schemes is what let this control character through `urljoin` at all, and it is
   independently bad practice (insecure link on a secure page). No code covers it today.
   Out of scope here — noting it because the mechanism that made this bug reachable is
   itself worth a check.
