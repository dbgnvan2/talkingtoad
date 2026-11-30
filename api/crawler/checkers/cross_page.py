"""Cross-page duplicate and orphan detection — run after the crawl finishes.

Extracted from api/crawler/issue_checker.py in v2.6 M9.1 (Cycle K).
Zero-logic move — function body is byte-identical to the original
check_cross_page() (which already carries Cycle J's whitespace-strip fix).
"""

import logging
import math
import os
import re
import zlib
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

from api.crawler.normaliser import normalise_url
from api.crawler.parser import ParsedPage

from api.crawler.checkers import incomplete
from api.crawler.checkers.registry import Issue, make_issue

# ── "Search Everywhere" GEO — brand-entity + body-uniqueness config (P1) ─────
# Config, not magic constants (P4): overridable via env, monkeypatchable in
# tests. Numeric bounds mirrored in docs/thresholds.md.
# ⚠︎R5-REWORK: scoring provisional pending the R3→R5 refactor (see
# PLAN-SEARCH-EVERYWHERE.md), but these are detection thresholds, not scores.
_SHINGLE_SIZE = int(os.getenv("TT_SHINGLE_SIZE", "5"))            # word n-gram size
_MIN_WORDS_FOR_DUP = int(os.getenv("TT_MIN_WORDS_FOR_DUP", "150"))  # skip short pages
_NEAR_DUP_JACCARD = float(os.getenv("TT_NEAR_DUP_JACCARD", "0.80"))
_BOILERPLATE_RATIO = float(os.getenv("TT_BOILERPLATE_RATIO", "0.60"))
_MIN_PAGES_SITE_CHECKS = int(os.getenv("TT_MIN_PAGES_SITE_CHECKS", "3"))
# How many contributing pages a site-scoped entity row lists by name. The
# total is always stated alongside, so the cap discloses what it drops (P9).
_ENTITY_PAGES_LISTED = int(os.getenv("TT_ENTITY_PAGES_LISTED", "20"))
# Above this eligible-page count, use MinHash prefilter instead of all-pairs
# exact Jaccard (keeps large crawls fast); at/below it, compare exactly (P9 —
# the cap is announced, not silent, via the log below).
_NEARDUP_EXACT_MAX = int(os.getenv("TT_NEARDUP_EXACT_MAX", "400"))
_MINHASH_PERM = max(1, int(os.getenv("TT_MINHASH_PERM", "128")))  # >=1: guards /0
# Shingle doc-frequency fraction above which a shingle is site-wide boilerplate.
_BOILERPLATE_DOC_FRACTION = float(os.getenv("TT_BOILERPLATE_DOC_FRACTION", "0.20"))
# MinHash prefilter slack below the Jaccard threshold (candidates are then
# confirmed with exact Jaccard, so this only guards against false negatives).
_MINHASH_MARGIN = float(os.getenv("TT_MINHASH_MARGIN", "0.15"))

# Legal-suffix / stop tokens stripped before comparing organisation names so a
# casing/suffix-only difference is NOT a false "inconsistent" (adversarial P7).
_ENTITY_LEGAL_SUFFIXES: frozenset[str] = frozenset(
    (os.getenv("TT_ENTITY_LEGAL_SUFFIXES", "")
     or "inc,inc.,llc,ltd,ltd.,co,co.,corp,corp.,company,society,foundation,"
        "association,trust,charity,cooperative,coop,group,the").split(",")
)

_WORD_RE = re.compile(r"[a-z0-9]+")
_MERSENNE_PRIME = (1 << 61) - 1


def is_comparable_content(page: ParsedPage) -> bool:
    """True when this page's CONTENT may be assessed against other pages.

    An error page is not content. A themed 404 carries a title, a meta
    description and an H1, so it satisfies every "looks like a real page"
    filter the crawler applies — and then gets compared against the real
    pages, which is how one dead internal link turned into a duplicate-content
    finding on seven nonexistent URLs.

    This is the ONE definition of that rule. The engine filters its
    content-assessment population with it (api/crawler/engine.py, the
    ``html_pages`` list), and ``check_cross_page`` applies it again to whatever
    it is handed, so no caller can bypass it — the per-page HTML branch had
    this guard from the start and the cross-page pass simply never received it.

    Spec: §4.27 of docs/functional-specification.md
    """
    return page.status_code < 400


def drop_superseded_canonical(issues: list[Issue]) -> list[Issue]:
    """Drop CANONICAL_SELF_MISSING on any page that also has CANONICAL_MISSING.

    `check_page` already refuses to emit the self-reference code when the
    stronger one has fired: *"Only emit if CANONICAL_MISSING hasn't already
    fired — that issue is more specific and actionable; emitting both on the
    same page is redundant."* That guard inspects the per-page issue list, so it
    can only see the query-string emission in `metadata.py`. The near-duplicate
    emission comes from `check_cross_page`, which runs after the whole crawl and
    is invisible to it — the guard is not weak there, it is structurally blind,
    and its comment asserts a completeness it cannot have.

    So a near-duplicate page carrying no canonical tag collected both codes:
    impact 6 plus impact 2 for one missing tag, and two rows telling the
    operator to add the same `<link rel="canonical">`. Measured: 14 pages in the
    project database carry both.

    This is the same rule as the guard, applied in the other direction —
    retraction instead of refusal — because the two emissions happen at
    different times and only the later one can see both. Run it once over the
    complete issue list.

    Spec: §4.29 of docs/functional-specification.md
    """
    superseded = {i.page_url for i in issues if i.code == "CANONICAL_MISSING"}
    if not superseded:
        return issues
    return [i for i in issues
            if not (i.code == "CANONICAL_SELF_MISSING" and i.page_url in superseded)]


def check_cross_page(*args, **kwargs) -> list[Issue]:
    """Run the site-wide checks, and say which of them did not finish.

    Item 4.2 (2026-11-29). The checks live in :func:`_check_cross_page_checks`,
    whose signature is the real one. This wrapper opens the recording scope
    around them: seven `except Exception` handlers in this module drop a URL, a
    page or an entire check — `_entity_cfg()` failing removes E5.1–E5.4 for the
    whole site, and `_self_entity_nodes` returning `[]` leaves those checks
    with no subject — and every one of them left a dashboard that looked
    checked and clean. They now travel as ``SITE_CHECKS_INCOMPLETE`` (impact 0).

    Spec:  docs/functional-specification.md §4.40
    Tests: tests/test_a_failed_check_is_not_a_clean_result.py
    """
    with incomplete.collecting():
        issues = _check_cross_page_checks(*args, **kwargs)
        failed = incomplete.drain()
    if failed:
        pages = args[0] if args else kwargs.get("pages") or []
        start_url = (args[1] if len(args) > 1 else kwargs.get("start_url")) or None
        # A site-scoped finding still needs a URL to hang on; the site root is
        # the one every surface already groups site findings under.
        anchor = start_url or next((p.url for p in pages if p.url), None)
        if anchor:
            note = make_issue("SITE_CHECKS_INCOMPLETE", anchor)
            note.extra = {"checks": failed, "count": len(failed)}
            issues.append(note)
    return issues


def _check_cross_page_checks(pages: list[ParsedPage], start_url: str | None = None,
                             link_graph_complete: bool = True,
                             link_source_pages: list[ParsedPage] | None = None) -> list[Issue]:
    """Run duplicate-detection checks across all crawled pages.

    Detects:
    - TITLE_DUPLICATE: same title on multiple pages
    - META_DESC_DUPLICATE: same meta description on multiple pages
    - CANONICAL_MISSING (near-duplicate condition): same title+meta_desc, no canonical
    - ORPHAN_PAGE: page has no internal links pointing to it

    Args:
        pages: All crawled HTML pages.
        start_url: Normalised start URL of the crawl (homepage — excluded from orphan check).
        link_graph_complete: True when the crawl visited the whole site, so an
            absent inbound link really means "nothing links here". False when a
            partial scan, a page-budget truncation, or a cancellation left part
            of the site unfetched — then ORPHAN_PAGE is not emitted at all,
            because a link living on an unfetched page is indistinguishable
            from no link (P31). Defaults to True so existing callers are
            unchanged; only the engine, which knows what it narrowed, sets it
            False. The caller must report the suppression — a suppressed check
            renders as "0 orphans", which reads as a clean bill of health.
        link_source_pages: every page whose outbound links should count towards
            discoverability. Defaults to *pages*. The caller passes a WIDER set
            when *pages* has been filtered: `pages` is normally `html_pages`
            (title/meta/h1 present), but a page failing that filter still
            carries real anchors, and dropping it from the link graph
            manufactures orphans on an otherwise complete crawl. Candidates are
            still drawn from *pages* — only the links come from here.

    Error pages (>=400) are dropped from *pages* on entry — see
    :func:`is_comparable_content`. They are NOT dropped from
    *link_source_pages*: a 404 page's nav anchors are real anchors, and
    removing them from the link graph would manufacture orphans.

    Returns a flat list of issues (one per affected URL, not per pair).
    """
    issues: list[Issue] = []

    # The link graph is resolved BEFORE the content filter, so an error page
    # still contributes the links it carries while contributing no content.
    if link_source_pages is None:
        link_source_pages = list(pages)
    # One filter, covering every check below — duplicates, near-duplicates,
    # orphans and the entity checks alike. Applied here rather than only in the
    # engine so that a direct caller cannot reintroduce the defect.
    pages = [p for p in pages if is_comparable_content(p)]

    # Build lookup maps — skip redirect pages (3xx status or has redirect_url).
    # The grouping key is .casefold()ed so semantically-identical titles
    # like "About Us" / "ABOUT US" / "about us" bucket together (search
    # engines treat them as duplicate content). We preserve the *first*
    # observed original casing so the issue extra still reports the
    # human-meaningful string. Each map stores: key -> (original, [urls]).
    title_map: dict[str, tuple[str, list[str]]] = {}
    desc_map: dict[str, tuple[str, list[str]]] = {}
    pair_map: dict[tuple[str, str], tuple[tuple[str, str], list[str]]] = {}

    for page in pages:
        # Skip redirects — they shouldn't be flagged as duplicates
        if page.redirect_url or (300 <= page.status_code < 400):
            continue

        # Skip pages that declare a DIFFERENT canonical URL — they have
        # explicitly announced themselves as a secondary view of another
        # page (e.g. paginated archive pages /list/2/, /list/3/ that
        # canonical → /list/). Flagging such a page as a duplicate of the
        # very page it canonicals to is a false positive. A page whose
        # canonical is None, or self-referencing, stays in the grouping
        # (the CANONICAL_MISSING near-duplicate path is unchanged).
        if page.canonical_url is not None:
            try:
                if normalise_url(page.canonical_url) != normalise_url(page.url):
                    continue
            except Exception as exc:
                # If either URL can't be normalised, fall through and keep
                # the page in the grouping rather than silently dropping it.
                # Item 4.2: keeping it is the safe choice but not a neutral
                # one — a secondary view we could not recognise can group as a
                # TITLE_DUPLICATE of the page it canonicals to.
                incomplete.record("duplicate_grouping_canonical", exc,
                                  url=page.url)

        # Normalise both sides: a whitespace-only title is functionally
        # empty and must NOT bucket-up with other whitespace-only titles
        # as TITLE_DUPLICATE (`bool("   ")` is True — the original
        # `if t:` admitted them and inflated the issue count with garbage).
        # We also strip outer whitespace so "My Page" and "My Page " group
        # together — accidental trailing whitespace is a real duplicate.
        t_orig = (page.title or "").strip()
        d_orig = (page.meta_description or "").strip()
        t_key = t_orig.casefold()
        d_key = d_orig.casefold()

        if t_key:
            if t_key not in title_map:
                title_map[t_key] = (t_orig, [])
            title_map[t_key][1].append(page.url)
        if d_key:
            if d_key not in desc_map:
                desc_map[d_key] = (d_orig, [])
            desc_map[d_key][1].append(page.url)
        if t_key and d_key:
            pair_key = (t_key, d_key)
            if pair_key not in pair_map:
                pair_map[pair_key] = ((t_orig, d_orig), [])
            pair_map[pair_key][1].append(page.url)

    # TITLE_DUPLICATE
    for _t_key, (title, urls) in title_map.items():
        if len(urls) > 1:
            for url in urls:
                other_urls = [u for u in urls if u != url]
                issue = make_issue("TITLE_DUPLICATE", url)
                issue.extra = {
                    "title": title,  # The actual duplicated title (first observed casing)
                    "duplicate_urls": other_urls,  # Other pages with same title
                }
                issues.append(issue)

    # META_DESC_DUPLICATE
    for _d_key, (desc, urls) in desc_map.items():
        if len(urls) > 1:
            for url in urls:
                other_urls = [u for u in urls if u != url]
                issue = make_issue("META_DESC_DUPLICATE", url)
                issue.extra = {
                    "description": desc,  # The actual duplicated description (first observed casing)
                    "duplicate_urls": other_urls,  # Other pages with same description
                }
                issues.append(issue)

    # CANONICAL_MISSING (near-duplicate condition). §7: TITLE_META_DUPLICATE_PAIR
    # was deleted — it fired exactly when TITLE_DUPLICATE and META_DESC_DUPLICATE
    # both fired (triple-counting one condition). We still collect the pair URLs
    # here to drive the CANONICAL_MISSING near-duplicate check below.
    duplicate_urls: set[str] = set()
    for _pair_key, (_pair, urls) in pair_map.items():
        if len(urls) > 1:
            duplicate_urls.update(urls)

    # CANONICAL_MISSING — near-duplicate condition (spec §3.1.2 condition 2)
    page_by_url = {p.url: p for p in pages}
    for url in duplicate_urls:
        page = page_by_url.get(url)
        if page and page.canonical_url is None and not urlparse(url).query:
            # No query string (that's condition 1, already emitted in check_page)
            # and no canonical → emit CANONICAL_MISSING for near-duplicate condition
            issues.append(make_issue("CANONICAL_MISSING", url))

    # ORPHAN_PAGE — pages with no internal links pointing to them.
    # Sound only over a COMPLETE link graph: the inbound link that would clear a
    # page may live on a page this crawl never fetched, and "not observed" is
    # not "does not exist" (P31). A partial scan is the worst case — it flags
    # MORE pages, not fewer, because every out-of-scope linking page is
    # invisible. The caller owns reporting the suppression: a skipped check
    # yields zero orphans, which every surface renders as a clean bill of
    # health unless it is told otherwise.
    if link_graph_complete:
        # link_source_pages was resolved on entry, before the content filter,
        # so it still carries the error pages' anchors.
        issues.extend(_check_orphan_pages(pages, start_url, link_source_pages))

    # ── "Search Everywhere" GEO — brand-entity + body-uniqueness (P1) ────────
    # Only non-redirect pages participate (same filter as duplicate detection).
    live_pages = [p for p in pages
                  if not (p.redirect_url or (300 <= p.status_code < 400))]
    issues.extend(_check_entity_consistency(live_pages, start_url))
    issues.extend(_check_body_uniqueness(live_pages))

    # ── Analytics & Measurement — inconsistent tag ID across the site (MI3) ──
    issues.extend(_check_analytics_consistency(live_pages))

    return issues


def _check_orphan_pages(pages: list[ParsedPage], start_url: str | None,
                        link_source_pages: list[ParsedPage]) -> list[Issue]:
    """Flag crawled pages that no OTHER crawled page links to.

    Purpose: surface pages reachable only by sitemap or direct URL.
    Spec:    docs/functional-specification.md §4.4 (ORPHAN_PAGE)
    Tests:   tests/test_issue_checker.py::TestOrphanPage

    Callers must only run this over a complete link graph — see
    ``check_cross_page``'s ``link_graph_complete``.

    A page linking to itself does NOT make it discoverable; only links from
    OTHER pages do. The pre-fix code added every internal link to the
    discovered bucket, so a genuinely orphan page with a self-link (a "Back to
    top" anchor, a logo link to the current URL, etc.) silently evaded
    detection.
    """
    issues: list[Issue] = []

    linked_urls: set[str] = set()
    for page in link_source_pages:
        try:
            page_norm = normalise_url(page.url)
        except Exception as exc:
            # Item 4.2: with page_norm None, this page's self-links are no
            # longer recognised as self-links.
            incomplete.record("orphan_detection", exc, url=page.url)
            page_norm = None

        for link in page.links:
            if link.is_internal:
                try:
                    link_norm = normalise_url(link.url)
                except Exception as exc:
                    # Item 4.2: a dropped link can MANUFACTURE an ORPHAN_PAGE —
                    # the page it pointed at then looks unlinked.
                    incomplete.record("orphan_detection", exc, url=link.url)
                    continue
                # Drop self-links — a page linking to itself does not
                # make it discoverable.
                if link_norm and link_norm != page_norm:
                    linked_urls.add(link_norm)

    for page in pages:
        try:
            norm = normalise_url(page.url)
        except Exception as exc:
            # Item 4.2: this page is dropped from the orphan check entirely,
            # so it can never be reported as an orphan (P31).
            incomplete.record("orphan_detection", exc, url=page.url)
            continue
        if norm == start_url:
            continue  # homepage is always the entry point
        if norm not in linked_urls:
            issues.append(make_issue("ORPHAN_PAGE", page.url,
                                     extra={"title": page.title,
                                            # R2.x #4: link discovery is raw-HTML only,
                                            # and WP archive pages are skipped before
                                            # their outbound links are ever read.
                                            "caveat": "Internal links are discovered from raw HTML; "
                                            "pages linked only via JavaScript, query-driven "
                                            "listings (e.g. loop grids), or a skipped WordPress "
                                            "archive may be false positives."}))

    return issues


def _check_analytics_consistency(pages: list[ParsedPage]) -> list[Issue]:
    """MI3 — flag when the site's GA4/GTM measurement IDs are not uniform, or
    the tag is present on some pages and absent on others.

    Only meaningful with 2+ crawled pages. Site-scoped: emitted once, on the
    first affected page (the scoring layer charges site-scoped codes once
    site-wide). HTML pages only — non-HTML/redirect pages are already excluded
    from ``live_pages`` by the caller.

    Spec:  docs/pending/2026-08-06_measurement-integrity-checks.md (MI3)
    Tests: tests/test_analytics_checks.py::test_mi3_inconsistent_ids_cross_page
    """
    from api.crawler.analytics_patterns import CURRENT_TAG_TYPES

    if len(pages) < 2:
        return []

    # Per page: the set of current (GA4/GTM) measurement IDs it carries.
    per_page_ids: list[tuple[str, frozenset]] = []
    for p in pages:
        ids = {
            t["id"] for t in (getattr(p, "analytics_tags", None) or [])
            if t.get("type") in CURRENT_TAG_TYPES and t.get("id")
        }
        per_page_ids.append((p.url, frozenset(ids)))

    tagged = [(url, ids) for url, ids in per_page_ids if ids]
    if not tagged:
        return []  # no tags anywhere → that's MI1 per-page territory, not MI3

    # The canonical site-wide ID set = union across pages that HAVE a tag.
    all_ids = frozenset().union(*(ids for _url, ids in tagged))

    # Inconsistent if any page's ID set differs from the site-wide set — that
    # covers both "different ID here" and "no tag here while others have one".
    # Attribute the issue to the first ACTUALLY-offending page (whose id set
    # differs), not pages[0] which may itself be consistent. Site-scoped, so
    # it's charged once site-wide regardless — but the displayed URL should
    # point at a real offender.
    offender = next((url for url, ids in per_page_ids if ids != all_ids), None)
    if offender is None:
        return []

    return [make_issue(
        "ANALYTICS_ID_INCONSISTENT", offender,
        extra={"measurement_ids": sorted(all_ids),
               "pages_with_tag": len(tagged),
               "pages_total": len(per_page_ids)})]


# ── Schema / JSON-LD entity helpers ─────────────────────────────────────────

def _iter_schema_objects(blocks):
    """Yield every JSON-LD object in *blocks*, flattening ``@graph`` and lists."""
    if not blocks:
        return
    stack = list(blocks)
    while stack:
        obj = stack.pop()
        if isinstance(obj, list):
            stack.extend(obj)
            continue
        if not isinstance(obj, dict):
            continue
        graph = obj.get("@graph")
        if isinstance(graph, list):
            stack.extend(graph)
        yield obj


def _types_of(obj) -> set[str]:
    t = obj.get("@type")
    if isinstance(t, list):
        return {str(x) for x in t}
    if t is None:
        return set()
    return {str(t)}


def _normalise_org_name(name: str) -> str:
    """Casefold, collapse whitespace, drop legal suffixes — so 'Acme Society',
    'Acme' and 'ACME  society' collapse to one key (adversarial guard, P7)."""
    tokens = _WORD_RE.findall((name or "").casefold())
    kept = [tok for tok in tokens if tok not in _ENTITY_LEGAL_SUFFIXES]
    if kept:
        return " ".join(kept)
    # All tokens were legal/generic suffixes (e.g. "The Trust" vs "Trust"):
    # drop only the generic article so both spellings collapse to one key.
    residual = [tok for tok in tokens if tok != "the"]
    return " ".join(residual or tokens)


_ORG_TYPES = {"Organization", "LocalBusiness", "NGO", "Corporation"}


def _org_names(page) -> list[str]:
    """*Self-identity* organisation names a page attributes its content to.

    Only publisher/provider names (always the content owner) plus a top-level
    Organization node **when the page has exactly one** — a page listing several
    Organization nodes (partners, funders, a member directory) is a third-party
    context, not a second name for this site, so we take none of them (P7: avoids
    a partners page falsely tripping ENTITY_NAME_INCONSISTENT)."""
    names: list[str] = []
    org_names: list[str] = []
    for obj in _iter_schema_objects(getattr(page, "schema_blocks", None)):
        if _types_of(obj) & _ORG_TYPES:
            n = obj.get("name")
            if isinstance(n, str) and n.strip():
                org_names.append(n.strip())
        for key in ("publisher", "provider"):
            sub = obj.get(key)
            if isinstance(sub, dict):
                n = sub.get("name")
                if isinstance(n, str) and n.strip():
                    names.append(n.strip())  # publisher/provider = self by definition
    if len(org_names) == 1:
        names.append(org_names[0])
    return names


def _authors(page) -> list[tuple[str, str]]:
    """(name, url) author identities from Article-family JSON-LD."""
    out: list[tuple[str, str]] = []
    for obj in _iter_schema_objects(getattr(page, "schema_blocks", None)):
        if not (_types_of(obj) & {"Article", "BlogPosting", "NewsArticle", "TechArticle"}):
            continue
        author = obj.get("author")
        cands = author if isinstance(author, list) else [author]
        for a in cands:
            if isinstance(a, dict):
                name = a.get("name")
                url = a.get("url") or a.get("@id") or ""
                if isinstance(name, str) and name.strip():
                    out.append((name.strip(), str(url).strip()))
    return out


def _check_entity_consistency(pages, start_url) -> list[Issue]:
    issues: list[Issue] = []

    # ENTITY_SAMEAS_MISSING (page) — runs regardless of site size.
    #
    # AF1: emit only when NO entity node carries sameAs. The pre-fix code flagged
    # when ANY node lacked it, so a page whose Organization is fully linked
    # (Facebook/LinkedIn/Instagram) was still flagged because WordPress/Yoast
    # appends an author `Person` node — which is not expected to carry sameAs.
    # That flagged 74 of 256 pages on livingsystems.ca while the site's own
    # entity linkage was complete, and the finding's text ("No sameAs Entity
    # Links") stated the opposite of the truth.
    # Spec:  docs/pending/2026-08-30_audit-fixes.md#AF1
    # Tests: tests/test_entity_sameas.py
    _ENTITY_TYPES = {"Organization", "LocalBusiness", "NGO", "Corporation", "Person"}
    for page in pages:
        examined: list[str] = []
        with_sameas = 0
        for obj in _iter_schema_objects(getattr(page, "schema_blocks", None)):
            types = _types_of(obj) & _ENTITY_TYPES
            if not types:
                continue
            examined.extend(sorted(types))
            same = obj.get("sameAs")
            if bool(same) and (not isinstance(same, (list, str)) or len(same) > 0):
                with_sameas += 1
        if examined and with_sameas == 0:
            issues.append(make_issue(
                "ENTITY_SAMEAS_MISSING", page.url,
                extra={
                    # AF1: the pre-fix finding carried an empty extra, so a reader
                    # had no way to see which node was at fault.
                    "entity_types_examined": sorted(set(examined)),
                    "entity_nodes": len(examined),
                    "nodes_with_sameas": with_sameas,
                }))

    # Site-scoped checks need enough pages to be meaningful.
    if len(pages) < _MIN_PAGES_SITE_CHECKS:
        return issues

    # ENTITY_NAME_INCONSISTENT (site) — group by normalised name.
    name_variants: dict[str, dict] = {}  # norm -> {"name": firstOriginal, "urls": [...]}
    for page in pages:
        for original in _org_names(page):
            key = _normalise_org_name(original)
            if not key:
                continue
            v = name_variants.setdefault(key, {"name": original, "urls": []})
            v["urls"].append(page.url)
    if len(name_variants) > 1:
        rep = start_url or pages[0].url
        variants = [{"name": v["name"], "urls": sorted(set(v["urls"]))}
                    for v in name_variants.values()]
        issues.append(make_issue("ENTITY_NAME_INCONSISTENT", rep,
                                 extra={"variants": variants}))

    # AUTHOR_IDENTITY_INCONSISTENT (site) — same name → multiple urls, or vice-versa.
    name_to_urls: dict[str, set[str]] = {}
    url_to_names: dict[str, set[str]] = {}
    for page in pages:
        for name, url in _authors(page):
            nkey = " ".join(_WORD_RE.findall(name.casefold()))
            if not nkey:
                continue
            name_to_urls.setdefault(nkey, set())
            if url:
                name_to_urls[nkey].add(url)
                url_to_names.setdefault(url, set()).add(nkey)
    conflicts = [n for n, urls in name_to_urls.items() if len(urls) > 1]
    conflicts += [u for u, names in url_to_names.items() if len(names) > 1]
    if conflicts:
        rep = start_url or pages[0].url
        issues.append(make_issue("AUTHOR_IDENTITY_INCONSISTENT", rep,
                                 extra={"name_to_urls": {n: sorted(u) for n, u in name_to_urls.items()
                                                         if len(u) > 1}}))

    issues.extend(_check_entity_values(pages, start_url))
    return issues


# ---------------------------------------------------------------------------
# E5 — Organization / LocalBusiness VALUE checks
#
# SCHEMA_ORG_MISSING only asks whether the node exists. Nothing asked whether
# what it says is true, complete, or non-default. Verified on livingsystems.ca
# on 2026-08-29, a site a third-party tool rated "100% markup health":
#
#   WebSite.description       "site logo"          <- placeholder in schema
#   Organization.legalName    inconsistent casing
#   Organization.description  contains "afforadble"
#   telephone                 []                   <- present but empty
#   openingHoursSpecification 7 days 09:00-17:00   <- plugin default, published
#   @type ["Organization","Place"] with no address at all
#
# Spec:  docs/pending/2026-08-29_E5-entity-value-checks.md
# Tests: tests/test_entity_values.py
# ---------------------------------------------------------------------------

_ENTITY_CFG_KEYS = (
    "placeholder_values", "placeholder_fields", "min_description_words",
    "default_hours", "nap_required_fields", "address_subfields",
    "premises_types", "organization_types",
)


def _entity_cfg() -> dict:
    from api.config import load_config

    return load_config("entity_values", required_keys=_ENTITY_CFG_KEYS)


def _is_empty_value(value) -> bool:
    """True when a field is PRESENT but carries nothing.

    Distinct from absent: an empty ``telephone: []`` means someone opened the
    field and did not fill it, so the fix is a settings edit rather than a
    decision. Letting an empty value flow through as if it were content is the
    P14 shape.
    """
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, tuple, set, dict)):
        return len(value) == 0
    return False


def _entity_nodes(page):
    """Yield (node, types) for every Organization/LocalBusiness/Place node."""
    cfg = _entity_cfg()
    wanted = set(cfg["premises_types"]) | set(cfg["organization_types"])
    for obj in _iter_schema_objects(getattr(page, "schema_blocks", None)):
        types = _types_of(obj)
        if types & wanted:
            yield obj, types


def _check_placeholder_values(page, cfg) -> list[dict]:
    """Fields whose value is a known placeholder or too short to be real."""
    placeholders = {str(v).strip().casefold() for v in cfg["placeholder_values"]}
    fields = cfg["placeholder_fields"]
    min_words = int(cfg["min_description_words"])
    found: list[dict] = []

    # Placeholder checks apply to ANY node carrying these fields, including
    # WebSite — livingsystems.ca leaks "site logo" through WebSite.description,
    # which is what search engines read for the site entity.
    for obj in _iter_schema_objects(getattr(page, "schema_blocks", None)):
        node_type = ", ".join(sorted(_types_of(obj))) or "Thing"
        for field in fields:
            value = obj.get(field)
            if not isinstance(value, str):
                continue
            stripped = value.strip()
            if not stripped:
                continue
            if stripped.casefold() in placeholders:
                found.append({"node": node_type, "field": field, "value": stripped,
                              "reason": "known placeholder"})
            elif field == "description" and len(stripped.split()) < min_words:
                found.append({"node": node_type, "field": field, "value": stripped,
                              "reason": f"under {min_words} words"})
    return found


def _check_default_hours(page, cfg, *, nodes=None) -> list[dict]:
    """openingHoursSpecification that is the plugin default for every day.

    *nodes* is the already-determined set of nodes to inspect — the site's own,
    when the caller has worked out which those are. Omitted, the helper reads
    every entity node on the page, which is what a direct caller holding only a
    page can know.
    """
    default = cfg["default_hours"]
    want_days = int(default["days"])
    found: list[dict] = []
    for obj, _types in (nodes if nodes is not None else _entity_nodes(page)):
        spec = obj.get("openingHoursSpecification")
        entries = spec if isinstance(spec, list) else ([spec] if isinstance(spec, dict) else [])
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            days = entry.get("dayOfWeek")
            days = days if isinstance(days, list) else ([days] if days else [])
            opens = str(entry.get("opens") or "").strip()
            closes = str(entry.get("closes") or "").strip()
            if (len(days) >= want_days
                    and opens == default["opens"]
                    and closes == default["closes"]):
                found.append({"days": len(days), "opens": opens, "closes": closes})
    return found


def _host_of(value) -> str | None:
    """The bare host a schema identifier points at, or None if it names none."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        netloc = urlparse(value.strip()).netloc
    except Exception:
        return None
    return netloc.replace("www.", "").casefold() or None


def _host_claim(obj) -> str | None:
    """The host this node identifies itself with, or None when it names none.

    ``@id`` counts as well as ``url``: Yoast and RankMath identify the site's
    own node as ``https://site/#organization`` and may carry no ``url`` field at
    all, so a rule reading only ``url`` would fail to recognise the most common
    real node there is.
    """
    return _host_of(obj.get("url")) or _host_of(obj.get("@id"))


def _self_entity_nodes(page, *, site_host: str | None = None,
                       lone_node_is_ours: bool = True) -> list[tuple[dict, set[str]]]:
    """The entity nodes that describe THIS site, not third parties.

    A page listing several Organization nodes (partners, funders, a member
    directory) is a third-party context — telling the operator that a partner's
    address is missing would be noise and, worse, unfixable. Mirrors the
    reasoning already applied in ``_org_names`` (P7).

    With several nodes, keep only those identifying our host. With exactly one,
    whether that node is ours is the caller's call. On the homepage it is, even
    when its ``url`` names somewhere else: that is the site's own node carrying
    a wrong url, not a stranger's — which is the behaviour shipped before item
    6 and the behaviour this keeps. Off the homepage it is not, because a page
    profiling a single partner has exactly that shape, and charging the
    operator for a stranger's missing address is a confident wrong answer where
    silence is merely an incomplete one.

    *site_host* is the crawl's own host; omitted, the page's host stands in.
    """
    nodes = list(_entity_nodes(page))
    if not nodes:
        return []
    host = site_host
    if not host:
        try:
            host = urlparse(page.url).netloc.replace("www.", "").casefold()
        except Exception as exc:
            # Item 4.2: returning [] leaves E5.1-E5.4 with no entity node to
            # inspect, which is not the same as finding nothing wrong.
            incomplete.record("entity_node_ownership", exc, url=page.url)
            return []
    if lone_node_is_ours and len(nodes) == 1:
        return nodes
    owned = []
    for obj, types in nodes:
        try:
            claim = _host_claim(obj)
        except Exception as exc:
            incomplete.record("entity_node_ownership", exc, url=page.url)
            continue
        if claim == host:
            owned.append((obj, types))
    return owned


def _check_nap(page, cfg, *, nodes=None) -> tuple[list[str], list[dict]]:
    """Return (missing_fields, empty_fields) for the page's own entity nodes.

    *nodes* is the already-determined set of the site's own nodes; omitted, the
    helper works them out from the page alone.
    """
    premises_types = set(cfg["premises_types"])
    required = cfg["nap_required_fields"]
    address_subfields = cfg["address_subfields"]

    missing: list[str] = []
    empty: list[dict] = []

    for obj, types in (nodes if nodes is not None else _self_entity_nodes(page)):
        node_type = ", ".join(sorted(types))
        is_premises = bool(types & premises_types)
        wanted = list(required["organization"])
        if is_premises:
            wanted += list(required["premises"])

        for field in wanted:
            if field not in obj:
                missing.append(f"{node_type}.{field}")
            elif _is_empty_value(obj[field]):
                empty.append({"node": node_type, "field": field})

        # An address that exists but is hollow is as unusable as none at all.
        address = obj.get("address")
        if is_premises and isinstance(address, dict):
            for sub in address_subfields:
                if sub not in address:
                    missing.append(f"{node_type}.address.{sub}")
                elif _is_empty_value(address[sub]):
                    empty.append({"node": node_type, "field": f"address.{sub}"})

    return missing, empty


class _MergedFindings:
    """One code's findings across the crawl, deduped, with their pages.

    The same misconfigured node printed into every page's footer is one
    settings error, so an identical finding seen again adds its page to the
    record and nothing else. ``pages`` keeps every page that produced the
    finding, duplicate or not, because "it is on seven pages" is the part an
    operator needs in order to tell a template fault from a one-page typo.
    """

    __slots__ = ("items", "pages", "_keys")

    def __init__(self) -> None:
        self.items: list = []
        self.pages: list[str] = []
        self._keys: set = set()

    def add(self, key, item, url: str | None) -> None:
        if url and url not in self.pages:
            self.pages.append(url)
        if key in self._keys:
            return
        self._keys.add(key)
        self.items.append(item)

    def __bool__(self) -> bool:
        return bool(self.items)

    def extras(self) -> dict:
        return {"pages": self.pages[:_ENTITY_PAGES_LISTED],
                "pages_total": len(self.pages)}

    def anchor(self, fallback: str) -> str:
        """The URL to charge the row to.

        ``pages`` is empty when a contributing page carried no URL at all — a
        page the store should never produce, but `pages[0]` on it would raise
        inside ``check_cross_page`` and take every site-wide finding down with
        it, which is the item 4.2 failure this module exists to stop having.
        """
        return self.pages[0] if self.pages else fallback

    def on_more_than_one_page(self) -> str:
        return f" (on {len(self.pages)} pages)" if len(self.pages) > 1 else ""


def _entity_scan_order(pages, start_key: str) -> list:
    """The pages to inspect, homepage first and then by URL, one per URL.

    Deterministic order matters because the first page to produce a finding is
    the one the row points at, and a crawl's page order is not a promise.
    """
    seen: set[str] = set()
    unique = []
    for page in pages:
        url = getattr(page, "url", None) or ""
        if url in seen:
            continue
        seen.add(url)
        unique.append(page)
    unique.sort(key=lambda p: ((getattr(p, "url", None) or "").rstrip("/") != start_key,
                               getattr(p, "url", None) or ""))
    return unique


def _check_entity_values(pages, start_url) -> list[Issue]:
    """Site-scoped value checks over the entity graph (E5.1-E5.4).

    Emitted once per code, at the first page carrying the node at fault. These
    are site facts, not page facts: charging them per page would multiply one
    settings error across the whole crawl (R5.1).

    Item 6: every page whose entity nodes are the site's own is inspected, not
    only the homepage. The fallback this replaces -- "the homepage, or failing
    that any page with an entity node" -- could never run, because the homepage
    is always in ``pages``. A site whose markup sat on ``/about``, and the
    ordinary WordPress layout with a tidy ``Organization`` on ``/`` and a broken
    ``LocalBusiness`` on ``/contact``, both reported a clean bill of health.

    The homepage is inspected whatever it carries, because the placeholder scan
    reads ``WebSite`` nodes too and that is what search engines read for the
    site entity. An inner page earns its scan by carrying the site's own entity
    node, which is what keeps a partners page from contributing a third party's
    gaps.
    """
    if not pages:
        return []
    try:
        cfg = _entity_cfg()
    except Exception as exc:  # noqa: BLE001 — a bad config must not kill a crawl
        logger.warning("entity_values_config_unavailable", exc_info=True)
        # Item 4.2: this removes E5.1-E5.4 from the whole site. Silently, until
        # now: the panel showed no entity-value findings, which reads as a site
        # whose contact details are all correct.
        incomplete.record("entity_value_checks", exc)
        return []

    start_key = (start_url or "").rstrip("/")
    site_host = _host_of(start_url) or ""

    # Charged to the crawl's own start URL when a contributing page carried no
    # URL of its own, so a malformed page record costs one row's precision
    # rather than the whole site-wide pass.
    _anchor_fallback = start_url or (getattr(pages[0], "url", None) or "")

    placeholders = _MergedFindings()
    hours = _MergedFindings()
    empty = _MergedFindings()
    missing = _MergedFindings()

    for page in _entity_scan_order(pages, start_key):
        url = getattr(page, "url", None) or ""
        is_home = url.rstrip("/") == start_key
        nodes = _self_entity_nodes(page, site_host=site_host,
                                   lone_node_is_ours=is_home)
        if not (is_home or nodes):
            continue

        for found in _check_placeholder_values(page, cfg):
            placeholders.add(
                (found["node"], found["field"], found["value"], found["reason"]),
                dict(found, page=url), url)

        for entry in _check_default_hours(page, cfg, nodes=nodes):
            hours.add((entry["days"], entry["opens"], entry["closes"]),
                      dict(entry, page=url), url)

        page_missing, page_empty = _check_nap(page, cfg, nodes=nodes)
        for field in page_empty:
            empty.add((field["node"], field["field"]), dict(field, page=url), url)
        for name in page_missing:
            missing.add(name, name, url)

    issues: list[Issue] = []

    if placeholders:
        issues.append(make_issue(
            "ENTITY_VALUE_PLACEHOLDER", placeholders.anchor(_anchor_fallback),
            extra={"fields": placeholders.items[:20],
                   "fields_total": len(placeholders.items),
                   **placeholders.extras()},
        ))
        listed = ", ".join(f'{f["node"]}.{f["field"]} = "{f["value"]}"'
                           for f in placeholders.items[:3])
        issues[-1].description = (
            f"Placeholder value published in structured data: {listed}"
            f"{placeholders.on_more_than_one_page()}")

    if hours:
        first = hours.items[0]
        issues.append(make_issue(
            "ENTITY_HOURS_DEFAULT", hours.anchor(_anchor_fallback),
            extra={"entries": hours.items[:5],
                   "opens": first["opens"], "closes": first["closes"],
                   **hours.extras()},
        ))
        issues[-1].description = (
            f"Opening hours are published as {first['opens']}-{first['closes']} on all "
            f"{first['days']} days — the plugin default, not verified hours"
            f"{hours.on_more_than_one_page()}")

    if empty:
        issues.append(make_issue(
            "ENTITY_FIELD_EMPTY", empty.anchor(_anchor_fallback),
            extra={"fields": empty.items[:20],
                   "fields_total": len(empty.items),
                   **empty.extras()},
        ))
        listed = ", ".join(f'{f["node"]}.{f["field"]}' for f in empty.items[:3])
        issues[-1].description = (
            f"Entity fields are present but empty: {listed}"
            f"{empty.on_more_than_one_page()}")

    if missing:
        issues.append(make_issue(
            "ENTITY_NAP_INCOMPLETE", missing.anchor(_anchor_fallback),
            extra={"missing_fields": missing.items[:20],
                   "missing_fields_total": len(missing.items),
                   **missing.extras()},
        ))
        issues[-1].description = (
            f"{len(missing.items)} identity field"
            f"{'s' if len(missing.items) != 1 else ''} absent from "
            f"structured data: {', '.join(missing.items[:3])}"
            f"{missing.on_more_than_one_page()}")

    return issues


# ── Body near-duplicate + boilerplate helpers ───────────────────────────────

def _lead_text(page) -> str | None:
    return (getattr(page, "first_1500_words", None)
            or getattr(page, "first_600_words", None)
            or getattr(page, "first_200_words", None))


def _shingles(text: str) -> frozenset[int]:
    """Hashed word n-gram set (crc32 → deterministic across processes)."""
    words = _WORD_RE.findall(text.lower())
    k = _SHINGLE_SIZE
    if len(words) < k:
        # Too few words for a k-gram — fall back to the single bag so identical
        # short texts still match, but they're gated out earlier by min-words.
        return frozenset({zlib.crc32(" ".join(words).encode())}) if words else frozenset()
    return frozenset(
        zlib.crc32(" ".join(words[i:i + k]).encode())
        for i in range(len(words) - k + 1)
    )


def _jaccard(a: frozenset[int], b: frozenset[int]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    return inter / (len(a) + len(b) - inter)


def _minhash_perms(count: int) -> list[tuple[int, int]]:
    """Deterministic, low-correlation (a, b) coefficients for MinHash hashes.

    Derived from a multiplicative hash of the index (not a linear a=2i+1/b=7i+3,
    whose hashes are correlated and inflate estimate variance)."""
    perms = []
    for i in range(count):
        a = ((i * 2654435761) ^ 0x9E3779B1) | 1          # odd, coprime to 2
        b = ((i + 1) * 40503) ^ 0x85EBCA77
        perms.append((a % _MERSENNE_PRIME, b % _MERSENNE_PRIME))
    return perms


def _minhash(shingles: frozenset[int], perms: list[tuple[int, int]]) -> tuple[int, ...]:
    if not shingles:
        return tuple(_MERSENNE_PRIME for _ in perms)
    sig = []
    for a, b in perms:
        sig.append(min(((a * s + b) % _MERSENNE_PRIME) for s in shingles))
    return tuple(sig)


def _check_body_uniqueness(pages) -> list[Issue]:
    issues: list[Issue] = []
    if len(pages) < _MIN_PAGES_SITE_CHECKS:
        return issues

    # Eligible pages: enough words to judge.
    eligible = []
    for page in pages:
        text = _lead_text(page)
        if not text:
            continue
        if len(_WORD_RE.findall(text.lower())) < _MIN_WORDS_FOR_DUP:
            continue
        eligible.append((page.url, _shingles(text)))
    if len(eligible) < 2:
        return issues

    # Boilerplate = shingles occurring on >= max(3, fraction × eligible) pages.
    # NOTE: this is used ONLY for BOILERPLATE_RATIO_HIGH, never for near-dup.
    # first_1500_words already excludes nav/header/footer/aside (parser strips
    # them), so "boilerplate" here is repeated *main-body* template (shared
    # intros/CTAs). It must NOT be subtracted before near-dup: a cluster of
    # duplicate pages pushes its own shared content over the doc-freq threshold,
    # which would erase exactly the duplication we exist to catch (monotonicity
    # inversion). Near-dup therefore compares the RAW shingle sets `sh`.
    from collections import Counter
    doc_freq: Counter = Counter()
    for _url, sh in eligible:
        doc_freq.update(sh)
    boilerplate_min = max(3, math.ceil(_BOILERPLATE_DOC_FRACTION * len(eligible)))
    boilerplate = frozenset(s for s, c in doc_freq.items() if c >= boilerplate_min)

    # BOILERPLATE_RATIO_HIGH (page) — share of a page that is site-wide template.
    for url, sh in eligible:
        if sh:
            ratio = len(sh & boilerplate) / len(sh)
            if ratio >= _BOILERPLATE_RATIO:
                issues.append(make_issue("BOILERPLATE_RATIO_HIGH", url,
                                         extra={"boilerplate_ratio": round(ratio, 3)}))

    # NEAR_DUPLICATE_BODY (site) — cluster by RAW-shingle Jaccard (see note above).
    raw_sets: list[tuple[str, frozenset[int]]] = eligible
    pairs: list[tuple[int, int]] = []
    n = len(raw_sets)
    if n > _NEARDUP_EXACT_MAX:
        # MinHash prefilter for large crawls (announced, not silent — P9).
        logger.info("near_dup_minhash_prefilter",
                    extra={"pages": n, "exact_max": _NEARDUP_EXACT_MAX})
        perms = _minhash_perms(_MINHASH_PERM)
        sigs = [_minhash(sh, perms) for _u, sh in raw_sets]
        for i in range(n):
            for j in range(i + 1, n):
                est = sum(1 for a, b in zip(sigs[i], sigs[j]) if a == b) / _MINHASH_PERM
                if est >= _NEAR_DUP_JACCARD - _MINHASH_MARGIN:
                    pairs.append((i, j))
    else:
        pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]

    # Union-find over confirmed (exact-Jaccard) near-duplicate pairs.
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    linked = False
    for i, j in pairs:
        if _jaccard(raw_sets[i][1], raw_sets[j][1]) >= _NEAR_DUP_JACCARD:
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[ri] = rj
                linked = True

    if linked:
        clusters: dict[int, list[str]] = {}
        for idx in range(n):
            clusters.setdefault(find(idx), []).append(raw_sets[idx][0])
        for members in clusters.values():
            if len(members) > 1:
                members = sorted(members)
                # ND1 (2026-09-02): one row per MEMBER, not one per cluster.
                # The single row on ``members[0]`` said nothing on the other
                # pages' own Page Audit, and named no partner anywhere — so the
                # finding reported "this page duplicates something" and left the
                # operator to find what. `near_identical_to` is the other
                # members; `members` stays the whole cluster (the score's
                # representative election and the existing tests read it).
                #
                # The code remains site-scoped, so the health score is still
                # charged ONCE per cluster (R5.1) — only the stored row count
                # rises, which is the truth: each of these pages has the problem.
                # Tests: tests/test_near_duplicate_body.py, tests/test_site_scope.py
                for url in members:
                    # D3 (2026-09-03): `members` is no longer stored. It repeated
                    # the whole cluster on every row — O(N^2) across a cluster,
                    # ~5,000 urls for a 50-page one, serialised uncapped by
                    # `_issue_dict` — and `near_identical_to` plus this row's own
                    # `page_url` reconstructs it exactly. The ND1 spec kept it
                    # "for the score's representative election and existing
                    # tests"; the cold sweep established the election never reads
                    # `extra`, so the rationale was wrong. The renderer's
                    # supersede rule stays: rows written before ND1 carry only
                    # `members` and are all a client has for those jobs.
                    issues.append(make_issue(
                        "NEAR_DUPLICATE_BODY", url,
                        extra={"near_identical_to": [m for m in members if m != url]}))
    return issues
