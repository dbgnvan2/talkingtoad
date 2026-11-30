"""Link / redirect helpers: broken-link status mapping, redirect classification,
and the auto-redirect heuristics (trailing-slash, case-normalise).

Extracted from api/crawler/issue_checker.py in v2.6 M9.1 (Cycle K).
Zero-logic move — function bodies are byte-identical to the originals.
"""

import os
from collections import OrderedDict

from api.crawler.normaliser import is_same_domain

from api.crawler.checkers.registry import Issue, make_issue, _ISSUE_SCORING

# ── §2 per-target occurrence counting ────────────────────────────────────────
# These codes are emitted once per offending LINK (many per source page). §2
# collapses them to ONE row per (page, code) carrying the occurrence count, and
# deducts impact once times an occurrence multiplier — instead of the old
# unbounded "impact × number of links". Spec: talkingtoad-scoring-change-spec.md#2.
PER_TARGET_CODES: frozenset[str] = frozenset({
    "BROKEN_LINK_404", "BROKEN_LINK_410", "BROKEN_LINK_503", "BROKEN_LINK_5XX",
    "EXTERNAL_LINK_TIMEOUT", "REDIRECT_301", "REDIRECT_302",
    # BB3 (2026-09-03): an external 503 is now reported here instead of as
    # BROKEN_LINK_503. Without this entry the reclassification silently moved
    # those rows OUT of the collapse — 10 links on a page went from 1 stored row
    # to 10, and `by_category.broken_link` is the figure rendered under the
    # label "Broken Links" in SummaryPanel and the PDF. A page of 50 Amazon
    # links would have shown 50 "broken links" immediately after the change made
    # to stop calling them broken (P16).
    "EXTERNAL_LINK_SKIPPED",
})
_OCC_STEP = float(os.getenv("TT_OCCURRENCE_STEP", "0.25"))
_OCC_CEIL = float(os.getenv("TT_OCCURRENCE_CEIL", "2.0"))
# E2.2 — how many linking pages to carry in the evidence list. The uncapped
# total always travels with it (`occurrence_urls_total`) so a capped list is
# disclosed rather than passed off as complete (rule 6). Mirrors
# engine._BROKEN_LINK_SOURCE_CAP; both read the same env var.
_SOURCE_LIST_CAP = int(os.getenv("TT_BROKEN_LINK_SOURCE_CAP", "50"))


def occurrence_multiplier(n: int) -> float:
    """Occurrence multiplier for a per-target code with *n* occurrences:
    ``min(1 + 0.25·(n−1), 2.0)`` — 1→1.0, 2→1.25, 5→2.0, 20→2.0 (§2)."""
    return min(1.0 + _OCC_STEP * (max(1, n) - 1), _OCC_CEIL)


def collapse_per_target_occurrences(issues: list[Issue]) -> list[Issue]:
    """Collapse per-target issues (broken links, redirects) to one row per
    (page_url, code), summing occurrences and baking the occurrence multiplier
    into that row's ``impact`` (so every downstream scorer, which reads the
    stored impact, applies §2 without further change). Non-per-target issues
    pass through untouched. Order: pass-through issues first, then collapsed."""
    grouped: "OrderedDict[tuple[str, str], list[Issue]]" = OrderedDict()
    passthrough: list[Issue] = []
    for iss in issues:
        if iss.code in PER_TARGET_CODES:
            grouped.setdefault((iss.page_url, iss.code), []).append(iss)
        else:
            passthrough.append(iss)

    collapsed: list[Issue] = []
    for (page_url, code), group in grouped.items():
        first = group[0]
        # Evidence URL for the occurrence list: `target_url` for broken/timeout
        # links, `redirect_to` for redirect codes, or `source_url` for an
        # internal broken PAGE (the page itself 4xx/5xx; source_url is where it
        # was linked from). CLN8: include source_url so those rows aren't left
        # with an empty occurrence_urls.
        def _evidence(x):
            return x.get("target_url") or x.get("redirect_to") or x.get("source_url")

        # E2.2 — `occurrences` is the SCORING count: how many offending links
        # this page carries. Each member contributes its own (1 by default), so
        # this sums to len(group) exactly as it did pre-E2. It is deliberately
        # NOT the site-wide linking-page count — see `_broken_link_extra`.
        n = sum(int((g.extra or {}).get("occurrences", 1)) for g in group)

        # Source pages the operator must edit. Union across the group, order
        # preserved, deduped. Falls back to the legacy target/redirect evidence
        # for issues that carry no source list (redirect codes, older callers).
        #
        # `sources_total` is summed from the members' OWN pre-cap totals, never
        # recomputed from `source_urls` — that list is already truncated to
        # _SOURCE_LIST_CAP, so recomputing collapsed "showing 50 of 200" to
        # "50 of 50" and made the disclosure in every surface unreachable (P9).
        source_urls: list[str] = []
        seen_sources: set[str] = set()
        has_source_lists = False
        sources_total = 0
        for g in group:
            extra = g.extra or {}
            if "occurrence_urls_total" in extra:
                has_source_lists = True
                sources_total += int(extra.get("occurrence_urls_total") or 0)
                for u in extra.get("occurrence_urls") or []:
                    if u and u not in seen_sources:
                        seen_sources.add(u)
                        source_urls.append(u)
        if not has_source_lists:
            for g in group:
                u = _evidence(g.extra) if g.extra else None
                if u and u not in seen_sources:
                    seen_sources.add(u)
                    source_urls.append(u)
            sources_total = len(source_urls)
        else:
            # A union can only shrink the count (dedupe across members); it can
            # never legitimately exceed the summed pre-cap totals.
            sources_total = max(sources_total, len(source_urls))

        # The distinct broken destinations in this group — kept alongside the
        # source list so "which links" and "which pages" are both answerable.
        targets = []
        for g in group:
            t = _evidence(g.extra) if g.extra else None
            if t and t not in targets:
                targets.append(t)

        merged = {**(first.extra or {})}
        merged["occurrences"] = n
        merged["occurrence_urls"] = source_urls[:_SOURCE_LIST_CAP]
        merged["occurrence_urls_total"] = sources_total
        if targets:
            merged["affected_targets"] = targets[:_SOURCE_LIST_CAP]
            merged["affected_targets_total"] = len(targets)
        first.extra = merged

        if n > 1:
            base_impact, effort = _ISSUE_SCORING[code]
            first.impact = round(base_impact * occurrence_multiplier(n))
            first.priority_rank = first.impact * 10 - effort * 6
            first.quick_win = first.impact >= 4 and effort <= 1
            first.description = (
                f"{n} links from this page are affected ({code}); "
                f"deduction charged once × occurrence factor."
            )
        collapsed.append(first)
    return passthrough + collapsed


def check_placeholder_links(page, issues: list[Issue]) -> None:
    """Emit PLACEHOLDER_LINK / WRONG_PLACEHOLDER_LINK (Agent-readiness WP4).

    Reads the ``page.placeholder_links`` list pre-computed by the parser. Each
    entry has a ``kind`` of ``"placeholder"`` (dead CTA: ``#`` /
    ``javascript:void(0)``) or ``"wrong_domain"`` (example.com / localhost /
    stray search-engine homepage). One issue is emitted per kind that occurs.
    """
    entries = getattr(page, "placeholder_links", None) or []
    if not entries:
        return
    dead = [e for e in entries if e.get("kind") == "placeholder"]
    wrong = [e for e in entries if e.get("kind") == "wrong_domain"]
    if dead:
        issues.append(make_issue(
            "PLACEHOLDER_LINK", page.url,
            extra={"count": len(dead), "examples": dead[:5]},
        ))
    if wrong:
        issues.append(make_issue(
            "WRONG_PLACEHOLDER_LINK", page.url,
            extra={"count": len(wrong), "examples": wrong[:5]},
        ))


# Item 2.2 — statuses that can mean "this server does not support HEAD",
# which is a fact about our request and not about the destination. 405 is the
# plain case; 501 is the one that mattered most, because RFC 9110 §15.6.2 names
# it for a method the server does not implement, so the clearest possible "use
# GET instead" was being filed as BROKEN_LINK_5XX. 406/415 are content
# negotiation refusals that a GET with different headers can get past.
METHOD_REFUSED_STATUSES: frozenset[int] = frozenset({405, 406, 415, 501})

# Item 2.3 — an EXTERNAL destination's statuses whose honest reading is "we
# could not verify this", not "this is broken". Each is ambiguous the same way:
# the link may work perfectly for a visitor and be refused to us.
#   401/403 — a bot wall (Cloudflare, Akamai) or a real permission gate; we
#             cannot tell, and silence asserts the link is fine, which is the
#             worst of the three possible answers
#   407     — a proxy demanded credentials from US. Nothing to do with the link
#   408     — the server timed out waiting for our request; same family as 429
#             and 503, and retryable rather than terminal (P1)
#   429     — a rate limit. It answered instantly and told us to slow down
#   451     — withheld for legal reasons, which is region-specific by
#             definition: silence here asserts "works for everyone", and that
#             is exactly the claim the status denies
#   503     — RFC 9110 §15.6.4 calls it temporary, and it is what most bot
#             walls send
#   999     — LinkedIn's non-standard anti-bot response
# Plus METHOD_REFUSED_STATUSES: if a GET retry still refuses the method, we
# never learned anything about the destination.
# 404/410 are deliberately absent: a deleted page is a definite answer even
# from a host that blocks us, and calling it unverified drops it to impact 0.
EXTERNAL_UNVERIFIABLE_STATUSES: frozenset[int] = (
    frozenset({401, 403, 407, 408, 429, 451, 503, 999}) | METHOD_REFUSED_STATUSES
)


def external_link_issue(status_code: int, url: str, *,
                        unverifiable: bool = False) -> Issue | None:
    """The one place an EXTERNAL link's final status becomes a finding, or not.

    Item 2.3. ``issue_for_status`` below answers a different question — "is this
    page I just fetched an error page?" — and four other call sites depend on
    its answer, including ``page_unreadable`` in the scan router, which is
    computed as ``not err_issues``. Widening it would make a 451 page read as
    readable content, so the external-link rule lives here instead.

    Args:
        status_code: the FINAL status, after :func:`_check_external_link`'s GET
            retry — so a 405 reaching here means GET was refused too.
        url: the destination, for the finding's evidence.
        unverifiable: True when the caller knows the destination refuses
            automated checks for a reason the status does not carry (the
            engine's bot-blocking-domain list, matched against ``final_url``).
    """
    if status_code < 400 and status_code != 0:
        return None                      # a real answer, and not an error
    if status_code in (404, 410):
        return issue_for_status(status_code, url)
    if unverifiable or status_code in EXTERNAL_UNVERIFIABLE_STATUSES:
        return make_issue("EXTERNAL_LINK_SKIPPED", url,
                          extra={"status_code": status_code})
    if 500 <= status_code <= 599:
        return issue_for_status(status_code, url)
    if 400 <= status_code < 500:
        # Item 2.3. These were silent: 400, 402, 409, 412, 421-428, 431 and the
        # rest of the 4xx space. A visitor clicking one of them does not get the
        # page, so it is a finding, not a note.
        return make_issue("BROKEN_LINK_4XX", url, extra={"status_code": status_code})
    return None                          # 0, or a non-standard code we cannot read


def issue_for_status(status_code: int, url: str) -> Issue | None:
    """Return a broken-link issue if *status_code* indicates a broken link, else None.

    Only standard HTTP 4xx/5xx codes (400–599) are considered broken.
    Non-standard codes such as LinkedIn's 999 anti-bot response are ignored.
    503 is treated as a warning (not critical) because it is commonly returned by
    bot-protection layers and CDNs even when the page loads fine for real visitors.
    """
    if status_code == 404:
        return make_issue("BROKEN_LINK_404", url, extra={"status_code": status_code})
    if status_code == 410:
        return make_issue("BROKEN_LINK_410", url, extra={"status_code": status_code})
    if status_code == 503:
        return make_issue("BROKEN_LINK_503", url, extra={"status_code": status_code})
    if 500 <= status_code <= 599:
        return make_issue("BROKEN_LINK_5XX", url, extra={"status_code": status_code})
    return None


def _is_trailing_slash_only(url: str, final_url: str) -> bool:
    """Return True if the only difference between *url* and *final_url* is a trailing slash."""
    return url.rstrip("/") == final_url.rstrip("/")


def _is_case_normalise_only(url: str, final_url: str) -> bool:
    """Return True if the only difference is URL path casing (server auto-lowercase)."""
    from urllib.parse import urlparse as _urlparse
    u, f = _urlparse(url), _urlparse(final_url)
    return (
        u.scheme == f.scheme
        and u.netloc.lower() == f.netloc.lower()
        and u.path.lower() == f.path.lower()
        and u.query == f.query
        and u.path != f.path          # path IS different (otherwise no redirect)
    )


def issues_for_redirect(
    url: str,
    first_status: int,
    redirect_chain: list[str],
    final_url: str | None = None,
    base_url: str | None = None,
) -> list[Issue]:
    """Return redirect issues for a URL that redirected.

    Args:
        url: The original URL that was fetched.
        first_status: HTTP status code of the first response in the chain.
        redirect_chain: Intermediate URLs (not including the final destination).
        final_url: The URL after all redirects have been followed (used to detect
            auto-corrected redirects like trailing-slash and case normalisation).
        base_url: The crawl start URL — used to distinguish internal from external
            301 redirects. If provided and the URL is internal, INTERNAL_REDIRECT_301
            is emitted instead of the generic REDIRECT_301.
    """
    result: list[Issue] = []

    # Count "real" intermediates by filtering out any chain entry that is
    # equal to the final URL. This collapses two conventions that exist
    # in the test suite and the wild (chain == [final_url] for a single
    # direct redirect vs. chain == [real_intermediates...] for true
    # multi-hop) into a single notion: how many hops happened beyond the
    # direct A → final redirect?
    #
    # The original `<= 1` gate on the forgiveness branch was too permissive:
    # it admitted both 0-intermediate (direct A → A/) and 1-real-intermediate
    # (A → B → A/) chains. The latter is a genuine multi-hop redirect that
    # should NOT be classified as a harmless trailing-slash fix.
    #
    # The original REDIRECT_CHAIN gate (`len(redirect_chain) > 1`) had the
    # mirror image of the same bug — it missed real 2-hop chains where the
    # chain happens to have only one intermediate entry (because the
    # convention varies). Using `real_intermediates >= 1` aligns both gates
    # to the same definition of "real chain".
    #
    # (QA Cycle R V1.)
    #
    # Also exclude any hop equal to the ORIGINAL url: some clients report the
    # request URL itself as the first entry of redirect_chain, which made a plain
    # `url → url/` trailing-slash redirect look like a real intermediate hop. That
    # blocked the auto-correction branch below and fired INTERNAL_REDIRECT_301 +
    # REDIRECT_CHAIN (−2 −2) on ~every WordPress page. A hop matching the origin
    # (ignoring a trailing slash) is not a real detour. (Firing-rate triage
    # 2026-07-04, verified on livingsystems.ca.)
    real_intermediates = [
        h for h in redirect_chain
        if h != final_url and h.rstrip("/") != url.rstrip("/")
    ]

    # Detect whether the redirect is one that CMSes and servers handle automatically,
    # so we can flag it as informational rather than actionable. Only applies
    # when there are NO real intermediate hops — a chain that detours through
    # another URL on the way to a trailing-slash final URL is NOT a harmless
    # auto-correction.
    if final_url and first_status == 301 and len(real_intermediates) == 0:
        if _is_trailing_slash_only(url, final_url):
            result.append(make_issue("REDIRECT_TRAILING_SLASH", url,
                                     extra={"from": url, "to": final_url}))
            return result
        if _is_case_normalise_only(url, final_url):
            result.append(make_issue("REDIRECT_CASE_NORMALISE", url,
                                     extra={"from": url, "to": final_url}))
            return result

    if first_status == 301:
        if base_url and is_same_domain(url, base_url):
            issue = make_issue("INTERNAL_REDIRECT_301", url)
        else:
            issue = make_issue("REDIRECT_301", url)
        issue.extra = {"redirect_to": final_url or (redirect_chain[0] if redirect_chain else None)}
        result.append(issue)
    elif first_status == 302:
        issue = make_issue("REDIRECT_302", url)
        issue.extra = {"redirect_to": final_url or (redirect_chain[0] if redirect_chain else None)}
        result.append(issue)

    if len(real_intermediates) >= 1:
        issue = make_issue("REDIRECT_CHAIN", url)
        # Build full chain: original → intermediates → final
        full_chain = [url] + redirect_chain + ([final_url] if final_url else [])
        issue.extra = {"chain": full_chain, "hops": len(real_intermediates)}
        result.append(issue)

    return result
