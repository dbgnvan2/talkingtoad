"""Phase 3 — six parser defects, each of which makes a real page look clean.

Every row was proven by EXECUTING `parse_page`, not by reading it. The measured
before-state, in order:

    <meta name="robots" content="none">            -> is_indexable: True
    <meta name="Description" content="...">        -> meta_description: None
    <link rel="Canonical" href="...">              -> canonical_url: None
    <base href="https://example.org/shop/">        -> links resolved against the
      + <a href="product/1">                          PAGE path, not the base
    Yoast @graph with datePublished/dateModified   -> both None
    a page with 301+ CTA elements                  -> NameError, page DROPPED

The shape they share: each is one branch away from code that is already right.
`_extract_schema_blocks` flattens `@graph` correctly fifteen hundred lines above
the two date extractors that do not. `_parse_robots_signals` lowercases the
directive and then substring-matches it. The cap at `_MAX_CTA_ELEMENTS` is
deliberate, announces itself per P9 — and the announcement was the line that
crashed.

Per CLAUDE.md, each row gets at least one adversarial case: an input that
produces a *correct-looking but wrong* answer, or that would make an
over-eager fix wrong in the other direction.
"""

from __future__ import annotations

import pytest

from api.crawler.fetcher import FetchResult
from api.crawler.parser import parse_page

BASE_SITE = "https://example.org"
PAGE = "https://example.org/landing/page"


def _parse(html: str, *, url: str = PAGE, headers: dict | None = None,
           is_homepage: bool = False):
    return parse_page(
        FetchResult(url=url, final_url=url, status_code=200,
                    headers=headers or {}, html=html, content_type="text/html"),
        BASE_SITE, is_homepage=is_homepage)


def _doc(head: str = "", body: str = "") -> str:
    return (f"<!doctype html><html><head><title>T</title>{head}</head>"
            f"<body>{body}</body></html>")


# ---------------------------------------------------------------------------
# 3.1 — `is_indexable` gates roughly thirty downstream checks
# ---------------------------------------------------------------------------


class TestRobotsDirectivesAreTokensNotSubstrings:
    @pytest.mark.parametrize("content", ["none", "NONE", " none ", "none, nofollow",
                                         "nofollow, none"])
    def test_content_none_is_not_indexable(self, content):
        """`none` is Google's documented equivalent of `noindex, nofollow` and
        contains no "noindex" substring. `"noindex" in content.lower()` read it
        as indexable, so a page the owner had explicitly excluded was audited
        as a normal indexable page — and `is_indexable` gates about thirty
        checks, so one missed token quietly disabled a third of the catalogue
        for that page while the dashboard showed it clean."""
        page = _parse(_doc(f'<meta name="robots" content="{content}">'))
        assert page.is_indexable is False, f"content={content!r} read as indexable"
        assert page.robots_source == "meta"

    @pytest.mark.parametrize("value", ["none", "NONE", "noindex", "googlebot: none"])
    def test_the_x_robots_tag_header_is_read_the_same_way(self, value):
        """P16 — the header path and the meta path are the same rule. Fixing
        one and not the other is how this class of defect recurs."""
        page = _parse(_doc(), headers={"x-robots-tag": value})
        assert page.is_indexable is False, f"header {value!r} read as indexable"
        assert page.robots_source == "header"

    @pytest.mark.parametrize("content", ["index, follow", "noarchive, nosnippet",
                                         "max-image-preview:large",
                                         "nonetheless-fake", "indexnone"])
    def test_a_directive_that_merely_resembles_one_does_not_block(self, content):
        """The adversarial case in the other direction. Matching tokens rather
        than substrings must not start reporting indexable pages as excluded:
        `nonetheless-fake` and `indexnone` contain `none` as a substring and
        forbid nothing."""
        page = _parse(_doc(f'<meta name="robots" content="{content}">'))
        assert page.is_indexable is True, f"content={content!r} wrongly blocked"

    def test_the_plain_noindex_case_still_works(self):
        """The control. A fix that broke this would be obvious; a fix that
        broke it silently is the reason it is pinned."""
        assert _parse(_doc('<meta name="robots" content="noindex, follow">')
                      ).is_indexable is False

    def test_no_robots_signal_leaves_the_page_indexable(self):
        page = _parse(_doc())
        assert page.is_indexable is True
        assert page.robots_directive is None


# ---------------------------------------------------------------------------
# 3.2 — HTML attribute names are not case-sensitive; the lookup was
# ---------------------------------------------------------------------------


class TestMetaNamesAreMatchedCaseInsensitively:
    @pytest.mark.parametrize("name", ["description", "Description", "DESCRIPTION",
                                      "DeScRiPtIoN"])
    def test_a_description_is_found_whatever_its_case(self, name):
        """`<meta name="Description">` — which several CMS themes emit —
        returned None, and the page was reported as missing a description it
        plainly had. A false finding costs the owner work on nothing."""
        page = _parse(_doc(f'<meta name="{name}" content="Real description here">'))
        assert page.meta_description == "Real description here"

    def test_a_page_with_no_description_still_reports_none(self):
        """The adversarial case: a lookup made permissive enough to match any
        case must not start matching any NAME."""
        page = _parse(_doc('<meta name="keywords" content="a, b">'))
        assert page.meta_description is None

    def test_an_empty_description_is_not_a_description(self):
        page = _parse(_doc('<meta name="Description" content="   ">'))
        assert page.meta_description is None


# ---------------------------------------------------------------------------
# 3.3 — rel is a token list, compared case-insensitively
# ---------------------------------------------------------------------------


class TestCanonicalRelIsMatchedCaseInsensitively:
    @pytest.mark.parametrize("rel", ["canonical", "Canonical", "CANONICAL",
                                     "canonical shortlink", "shortlink Canonical"])
    def test_a_canonical_is_found_whatever_its_case_or_position(self, rel):
        page = _parse(_doc(f'<link rel="{rel}" href="https://example.org/real">'))
        assert page.canonical_url == "https://example.org/real"

    @pytest.mark.parametrize("rel", ["canonicalize", "pseudo-canonical", "alternate"])
    def test_a_rel_that_merely_contains_the_word_is_not_a_canonical(self, rel):
        """The adversarial case. Case-folding the comparison must not turn it
        into a substring test — `rel="canonicalize"` declares no canonical, and
        inventing one would silently rewrite which URL the audit treats as
        authoritative."""
        page = _parse(_doc(f'<link rel="{rel}" href="https://example.org/other">'))
        assert page.canonical_url is None

    def test_a_relative_canonical_still_resolves(self):
        page = _parse(_doc('<link rel="Canonical" href="../real">'))
        assert page.canonical_url == "https://example.org/real"


# ---------------------------------------------------------------------------
# 3.4 — <base href>: no handling existed anywhere in api/ (grep: zero hits)
# ---------------------------------------------------------------------------


class TestBaseHrefRetargetsRelativeReferences:
    def test_links_and_images_resolve_against_an_absolute_base(self):
        """Proven before the fix: `https://example.org/landing/product/1` — a
        URL that does not exist. Every link, canonical and image on such a page
        was wrong, which both fabricates broken links and hides the real ones."""
        page = _parse(_doc(
            '<base href="https://example.org/shop/">',
            '<a href="product/1">p</a><img src="img/a.png" alt="a">'))
        assert [l.url for l in page.links] == ["https://example.org/shop/product/1"]
        assert page.image_urls == ["https://example.org/shop/img/a.png"]

    def test_a_relative_base_resolves_against_the_document_url_first(self):
        page = _parse(_doc('<base href="/shop/">', '<a href="product/1">p</a>'))
        assert [l.url for l in page.links] == ["https://example.org/shop/product/1"]

    def test_the_canonical_resolves_against_the_base_too(self):
        page = _parse(_doc(
            '<base href="https://example.org/shop/">'
            '<link rel="canonical" href="product/1">'))
        assert page.canonical_url == "https://example.org/shop/product/1"

    def test_srcset_candidates_resolve_against_the_base(self):
        page = _parse(_doc(
            '<base href="https://example.org/shop/">',
            '<img src="a.png" srcset="small.png 300w, large.png 800w" alt="a">'))
        urls = " ".join(page.image_urls or [])
        assert "https://example.org/shop/" in urls
        assert "/landing/" not in urls

    def test_an_empty_base_href_is_ignored(self):
        """Adversarial: `urljoin(page_url, "")` returns the page URL's own
        directory, so an empty base taken at face value silently changes
        resolution on every page that carries one."""
        page = _parse(_doc('<base href="  ">', '<a href="product/1">p</a>'))
        assert [l.url for l in page.links] == ["https://example.org/landing/product/1"]

    def test_only_the_first_base_counts(self):
        """Per the HTML spec. A later `<base>` is inert, and honouring the last
        one would resolve differently from every browser."""
        page = _parse(_doc(
            '<base href="https://example.org/first/">'
            '<base href="https://example.org/second/">',
            '<a href="p">p</a>'))
        assert [l.url for l in page.links] == ["https://example.org/first/p"]

    def test_no_base_leaves_resolution_exactly_as_it_was(self):
        page = _parse(_doc(body='<a href="product/1">p</a>'))
        assert [l.url for l in page.links] == ["https://example.org/landing/product/1"]

    def test_a_cross_domain_base_does_not_change_what_counts_as_internal(self):
        """The reason `base_href` is threaded separately rather than
        substituted for `page_url`. `page_url` also decides internal vs
        external and whether the page is https; a cross-domain `<base href>`
        must retarget resolution and change neither of those answers.
        """
        page = _parse(_doc(
            '<base href="https://cdn.example.net/assets/">',
            '<a href="thing">t</a><a href="https://example.org/local">l</a>'))
        by_url = {l.url: l for l in page.links}
        assert "https://cdn.example.net/assets/thing" in by_url, (
            "the base did not retarget resolution"
        )
        assert by_url["https://cdn.example.net/assets/thing"].is_internal is False
        assert by_url["https://example.org/local"].is_internal is True

    def test_a_cross_domain_base_does_not_change_the_mixed_content_verdict(self):
        """The same guard for the https check. An http page whose base is https
        must still be judged on its own scheme."""
        page = _parse(_doc(
            '<base href="https://cdn.example.net/a/">',
            '<img src="http://insecure.example.net/x.png" alt="x">'),
            url="https://example.org/landing/page")
        assert page.mixed_content_count >= 1


# ---------------------------------------------------------------------------
# 3.5 — one @graph flattening rule, two implementations (P13)
# ---------------------------------------------------------------------------


_YOAST = '''<script type="application/ld+json">
{"@context":"https://schema.org","@graph":[
 {"@type":"WebSite","@id":"https://example.org/#website","name":"S"},
 {"@type":"Article","@id":"https://example.org/landing/page/#article",
  "headline":"H","datePublished":"2024-03-01T10:00:00+00:00",
  "dateModified":"2024-05-02T11:00:00+00:00"}]}
</script>'''


class TestJsonLdDatesSeeInsideGraph:
    def test_a_stock_yoast_payload_yields_both_dates(self):
        """Measured before the fix: both None, while `schema_types` correctly
        reported `['Article']` from the SAME payload — because the flattening
        existed in this file and the date extractors did not use it. A page
        with dates was audited as a page with none, which is what drives the
        staleness findings."""
        page = _parse(_doc(_YOAST))
        assert "Article" in (page.schema_types or [])
        assert page.date_published == "2024-03-01T10:00:00+00:00"
        assert page.date_modified == "2024-05-02T11:00:00+00:00"

    def test_a_top_level_payload_still_works(self):
        """The control: the shape the old implementation did handle."""
        page = _parse(_doc('''<script type="application/ld+json">
        {"@type":"Article","datePublished":"2021-01-01","dateModified":"2021-02-02"}
        </script>'''))
        assert page.date_published == "2021-01-01"
        assert page.date_modified == "2021-02-02"

    def test_a_bare_list_payload_still_works(self):
        page = _parse(_doc('''<script type="application/ld+json">
        [{"@type":"WebPage"},{"@type":"Article","datePublished":"2022-03-03"}]
        </script>'''))
        assert page.date_published == "2022-03-03"

    def test_the_meta_fallback_still_applies_when_json_ld_has_no_dates(self):
        """Adversarial: a JSON-LD block with no date must not stop the meta
        fallback. Returning early on "there was JSON-LD" would lose the date on
        every page that has both."""
        page = _parse(_doc(
            '<script type="application/ld+json">{"@type":"WebSite"}</script>'
            '<meta property="article:published_time" content="2020-05-05">'))
        assert page.date_published == "2020-05-05"

    def test_json_ld_wins_over_meta_when_both_carry_a_date(self):
        page = _parse(_doc(
            _YOAST + '<meta property="article:published_time" content="1999-01-01">'))
        assert page.date_published == "2024-03-01T10:00:00+00:00"

    def test_malformed_json_ld_does_not_lose_the_page(self):
        page = _parse(_doc(
            '<script type="application/ld+json">{not json</script>'
            '<meta property="article:published_time" content="2020-05-05">'))
        assert page.date_published == "2020-05-05"


# ---------------------------------------------------------------------------
# 3.6 — a typo in a log line dropped the whole page from the crawl
# ---------------------------------------------------------------------------


class TestTheCtaCapDoesNotLoseThePage:
    def test_a_page_over_the_cta_cap_still_parses(self):
        """Proven before the fix: `NameError: name 'log' is not defined`. The
        module binds `logger`, and the cap's own P9 announcement — the line
        that exists to say what was dropped — named `log`.

        `engine.py` catches it, increments `pages_links_unread` and continues,
        so the page never reaches `all_pages`: a large page was dropped from
        the crawl, and the dashboard showed a smaller site rather than an
        error. The cap had no test, which is why a NameError on the cap path
        shipped.
        """
        from api.crawler.parser import _MAX_CTA_ELEMENTS

        body = "".join(f'<a href="/p{i}" class="btn">Go {i}</a>'
                       for i in range(_MAX_CTA_ELEMENTS + 50))
        page = _parse(_doc(body=body))
        assert page is not None
        assert page.title == "T", "the page was lost on the cap path"
        assert len(page.cta_elements or []) == _MAX_CTA_ELEMENTS, (
            "the cap no longer bounds the payload"
        )

    def test_the_cap_announces_what_it_dropped(self, caplog):
        """P9 — a cap on core input must say what it dropped. "300 CTAs" and
        "we stopped collecting at 300 of 350" are different facts."""
        import logging

        from api.crawler.parser import _MAX_CTA_ELEMENTS

        body = "".join(f'<a href="/p{i}" class="btn">Go {i}</a>'
                       for i in range(_MAX_CTA_ELEMENTS + 50))
        with caplog.at_level(logging.INFO, logger="api.crawler.parser"):
            _parse(_doc(body=body))
        assert any("cta_elements_capped" in r.message for r in caplog.records), (
            "the cap dropped elements silently"
        )

    def test_a_page_under_the_cap_announces_nothing(self, caplog):
        """The adversarial case: an announcement that always fires says
        nothing."""
        import logging

        with caplog.at_level(logging.INFO, logger="api.crawler.parser"):
            _parse(_doc(body='<a href="/p" class="btn">Go</a>'))
        assert not any("cta_elements_capped" in r.message for r in caplog.records)
