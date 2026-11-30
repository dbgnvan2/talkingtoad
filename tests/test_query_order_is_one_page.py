"""Two spellings of one query string are one page.

Phase 8 item 7.2 (the Phase 8 confirmed-leads spec (folded 2026-11-30) §9.2,
decision 2 at approval: **sort**).

``normalise_url``'s docstring promised step 4, "Rebuild **sorted**, stable
query string from surviving params", and sixteen lines below it an inline
comment said "preserve order of remaining params". The code followed the
comment, so `?a=1&b=2` and `?b=2&a=1` were two pages: fetched twice, counted
twice in ``pages_crawled``, reported as duplicate titles and descriptions of
each other, and each consuming a slot against ``QUERY_VARIANT_CAP``.

``normalise_url`` is the crawler's page-identity function — the ``visited``
set, the link queue, the sitemap set and orphan detection all key on it — so
the engine-level tests here are the ones that matter. Asserting the normaliser
against itself cannot catch the consequence (the lesson from ND3).
"""

import pytest

from api.crawler.normaliser import normalise_url


class TestTheRuleIsStatedOnce:
    """The drift that caused this was a docstring and a comment disagreeing."""

    def test_the_docstring_promises_sorting(self):
        assert "sorted" in normalise_url.__doc__.lower(), (
            "the docstring no longer states the ordering rule")

    def test_no_comment_claims_order_is_preserved(self):
        import inspect

        import api.crawler.normaliser as mod

        source = inspect.getsource(mod)
        assert "preserve order" not in source.lower(), (
            "a comment still claims the order of surviving params is preserved; "
            "it is sorted. Two statements of one contract is how this started.")


class TestTwoSpellingsNormaliseToOne:
    def test_the_two_orders_of_two_params_agree(self):
        a = normalise_url("https://example.com/p?a=1&b=2")
        b = normalise_url("https://example.com/p?b=2&a=1")
        assert a == b, f"{a} != {b}"
        assert a == "https://example.com/p?a=1&b=2"

    def test_three_params_in_any_order_agree(self):
        import itertools

        params = [("q", "dogs"), ("sort", "date"), ("page", "2")]
        results = {
            normalise_url(
                "https://example.com/search?"
                + "&".join(f"{k}={v}" for k, v in perm))
            for perm in itertools.permutations(params)
        }
        assert len(results) == 1, f"six orderings produced {len(results)} URLs: {results}"
        assert results.pop() == "https://example.com/search?page=2&q=dogs&sort=date"

    def test_sorting_survives_tracking_param_removal(self):
        """The strip runs first, so the sort must see the surviving set."""
        a = normalise_url("https://example.com/p?b=2&utm_source=x&a=1")
        b = normalise_url("https://example.com/p?a=1&b=2&gclid=y")
        assert a == b == "https://example.com/p?a=1&b=2"

    def test_repeated_keys_keep_their_relative_order(self):
        """A repeated key is often an array, where order carries meaning.

        The sort is by key only and stable, so `?tag=b&tag=a` keeps `b` first.
        Sorting by (key, value) would rewrite the caller's list.
        """
        assert normalise_url("https://example.com/p?tag=b&tag=a") == \
            "https://example.com/p?tag=b&tag=a"
        assert normalise_url("https://example.com/p?z=1&tag=b&tag=a") == \
            "https://example.com/p?tag=b&tag=a&z=1"


class TestADistinctVariantIsStillItsOwnPage:
    """The adversarial half. A canonicaliser that collapses too much is worse
    than one that collapses too little: pages would go unaudited and the
    dashboard would not say so."""

    def test_different_values_stay_different(self):
        assert normalise_url("https://example.com/p?page=2") != \
            normalise_url("https://example.com/p?page=3")

    def test_a_subset_is_not_the_same_page(self):
        assert normalise_url("https://example.com/p?a=1") != \
            normalise_url("https://example.com/p?a=1&b=2")

    def test_the_key_and_the_value_are_not_interchangeable(self):
        assert normalise_url("https://example.com/p?a=b") != \
            normalise_url("https://example.com/p?b=a")

    @pytest.mark.parametrize("url", [
        "https://example.com/",
        "https://example.com/about",
        "https://example.com/p?only=one",
        "https://example.com/p?a=",
    ])
    def test_urls_with_nothing_to_sort_are_untouched(self, url):
        assert normalise_url(url) == url

    def test_the_other_normalisation_rules_still_hold(self):
        assert normalise_url("HTTPS://Example.COM/About/?b=2&a=1#frag") == \
            "https://example.com/About?a=1&b=2"
        assert normalise_url("https://example.com") == "https://example.com/"


class TestTheCrawlerSeesOnePage:
    """Driven through the real engine: the identity function is only
    interesting where identity is used."""

    BASE = "https://example.com"
    _ALLOW_ALL = "User-agent: *\nAllow: /\n"
    # The two spellings a real site produces: one hand-written in the nav, one
    # generated by a faceted widget that happens to emit its params the other
    # way round.
    SORTED = "/search?q=dogs&sort=date"
    UNSORTED = "/search?sort=date&q=dogs"

    @staticmethod
    def _body(topic: str) -> str:
        """~170 distinct words — clears the 150-word near-duplicate gate."""
        return " ".join(f"{topic}{i}" for i in range(170))

    def _page(self, topic: str) -> str:
        return (
            "<!DOCTYPE html><html lang='en'><head>"
            f"<title>{topic.title()} Page With A Good Long Title Here</title>"
            # Distinct per page: a shared description would produce a genuine
            # META_DESC_DUPLICATE and the assertions below could not tell it
            # apart from the invented one they are looking for.
            f'<meta name="description" content="The {topic} page of this site, '
            f'described at a length that passes the checks.">'
            "</head><body><nav>"
            f'<a href="/">Home</a> <a href="/about.html">About</a> '
            f'<a href="{self.SORTED}">Search</a> <a href="{self.UNSORTED}">Search again</a>'
            f"</nav><main><h1>{topic.title()}</h1><p>{self._body(topic)}</p></main></body></html>"
        )

    def _mock_site(self, mock):
        import httpx

        mock.get(f"{self.BASE}/robots.txt").mock(
            return_value=httpx.Response(200, text=self._ALLOW_ALL))
        for path, topic in {"/": "welcome", "/about.html": "about"}.items():
            mock.get(f"{self.BASE}{path}").mock(return_value=httpx.Response(
                200, text=self._page(topic), headers={"content-type": "text/html"}))
        # BOTH spellings answer, with the same page — so before the fix the
        # crawler got two pages rather than a 404, which is the defect.
        for path in (self.SORTED, self.UNSORTED):
            mock.get(f"{self.BASE}{path}").mock(return_value=httpx.Response(
                200, text=self._page("search"), headers={"content-type": "text/html"}))
        mock.route(host="example.com").mock(return_value=httpx.Response(404))

    async def _crawl(self, job_id: str):
        import respx
        from api.crawler.engine import CrawlSettings, run_crawl

        with respx.mock:
            self._mock_site(respx.mock)
            return await run_crawl(job_id, self.BASE,
                                   CrawlSettings(crawl_delay_ms=0, max_pages=10))

    async def test_the_search_page_is_crawled_once(self):
        res = await self._crawl("job-query-order")
        urls = sorted(p.url for p in res.pages)
        assert urls == [
            "https://example.com/",
            "https://example.com/about.html",
            "https://example.com/search?q=dogs&sort=date",
        ], f"the search page was crawled under two spellings: {urls}"

    async def test_pages_crawled_counts_it_once(self):
        res = await self._crawl("job-query-order-count")
        assert res.pages_crawled == 3, (
            f"pages_crawled is {res.pages_crawled}; the dashboard would report "
            "a page that does not exist")

    async def test_it_is_not_a_duplicate_of_itself(self):
        res = await self._crawl("job-query-order-dup")
        invented = [i.code for i in res.issues if i.code in {
            "TITLE_DUPLICATE", "META_DESC_DUPLICATE", "NEAR_DUPLICATE_BODY",
        }]
        assert not invented, (
            f"the search page is reported as a duplicate of itself: {invented}")

    async def test_the_query_string_page_is_charged_once(self):
        """`CANONICAL_MISSING` is scoped to pages carrying a query string, so
        the search page earns exactly one — and exactly one is also the proof
        that the crawler saw one page rather than two."""
        res = await self._crawl("job-query-order-canonical")
        rows = [i for i in res.issues if i.code == "CANONICAL_MISSING"]
        assert len(rows) == 1, (
            f"{len(rows)} CANONICAL_MISSING rows: {[i.page_url for i in rows]}")
        assert rows[0].page_url == "https://example.com/search?q=dogs&sort=date"
