"""Phase 6 — a URL taken from remote content is fetched only through the guard.

Spec: docs/pending/2026-11-28_dashboard-accuracy-remediation.md §8 (Phase 6)

Three defects of one shape, and the shape is what the tests are built around:
the guard is at the front door and the raw `client.get()` is round the back.

6.1  `utility.py` built a bare `httpx.AsyncClient()` for `/robots` and
     `/sitemap` while `make_ssrf_guarded_client()` already existed. Both
     endpoints call `is_ssrf_safe(url)` on the URL the user supplied and then
     fetch it with `follow_redirects=True`, so a public host answering 302
     `http://169.254.169.254/latest/meta-data/` was followed. CLAUDE.md's
     Security Defaults require the check at the start **and on every redirect
     hop**; this had only the start. `engine.py` and `crawl.py` used
     `make_client()` on the same two helpers, which is the same hole on the
     main crawl path.

6.2  Child sitemap URLs were never checked at all. `<loc>` inside a
     `<sitemapindex>` is remote content under the target site's control, and
     `_fetch_and_resolve` recursed straight into it. A site needed no redirect
     trick: it could simply name an internal address as a child sitemap.

6.3  That recursion had no visited set and no depth cap, so a sitemap index
     naming itself recursed until the interpreter stopped it — each level a
     real network fetch.

The fix is in two layers, and both are asserted:

  * the call sites pass a guarded client, which covers redirect hops; and
  * `robots.py`/`sitemap.py` check each URL themselves before the raw get, so
     the guarantee does not depend on which client a future caller hands them.

The class guard is the last test: a bare `httpx.AsyncClient(` anywhere in
`api/` must be on an allowlist that states why it is safe. The two call sites
were only today's violations.
"""

import ast
import inspect
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
import respx

from api.crawler import robots as robots_mod
from api.crawler import sitemap as sitemap_mod
from api.crawler.robots import fetch_robots
from api.crawler.sitemap import fetch_sitemap_recursive

SITE = "https://example.org"
INTERNAL = "http://169.254.169.254/latest/meta-data/"

API_ROOT = Path(__file__).resolve().parent.parent / "api"

# A bare client is fine when the request target is a FIXED endpoint the caller
# controls, or when every request goes through `fetch_page`, which runs the
# per-hop check itself. Each entry states which, because "it is probably fine"
# is how the three defects above shipped.
_UNGUARDED_CLIENT_ALLOWLIST: dict[str, str] = {
    "api/crawler/fetcher.py":
        "defines make_client, make_ssrf_guarded_client and "
        "make_ssrf_guarded_sync_client; the factories themselves, and "
        "fetch_page enforces the per-hop check for crawl traffic",
    "api/services/web_vitals.py":
        "requests the CrUX/PSI endpoints from config; the audited URL travels "
        "as a query parameter and is never the request target",
    "api/services/providers/gemini.py":
        "fixed Google Generative Language endpoint",
    "api/services/providers/openai.py":
        "fixed OpenAI endpoint",
    "api/services/wp_client.py":
        "the authenticated WordPress REST base, domain-validated by every "
        "caller (_validate_wp_domain_for_job / _for_url)",
    "api/services/ai_analyzer.py":
        "image download; is_ssrf_safe is checked immediately before and the "
        "client does not follow redirects, so there is no unchecked hop",
    "api/services/wp_image_fixer.py":
        "same as ai_analyzer: checked immediately before, no redirects "
        "followed",
}


_CLIENT_ATTRS = ("AsyncClient", "Client")


def _bare_client_files() -> dict[str, list[int]]:
    """Every `httpx.AsyncClient(...)` / `httpx.Client(...)` under api/, by file.

    The first version of this walk matched ``AsyncClient`` only. It passed, and
    it passed over the one synchronous client in the repo — the advisor's page
    fetch, with the identical check-then-follow defect. A guard that can only
    see one of the two ways to build a client does not cover the class, so both
    names are matched here.
    """
    found: dict[str, list[int]] = {}
    for path in sorted(API_ROOT.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            if (isinstance(f, ast.Attribute) and f.attr in _CLIENT_ATTRS
                    and isinstance(f.value, ast.Name) and f.value.id == "httpx"):
                rel = str(path.relative_to(API_ROOT.parent))
                found.setdefault(rel, []).append(node.lineno)
    return found


class TestTheClassGuard:
    """The test that is the fix. A new unguarded client has to be justified."""

    def test_the_scan_finds_the_known_constructions(self):
        """If the AST walk returned nothing, every assertion below would pass
        over an empty mapping and this file would assert nothing (P26)."""
        found = _bare_client_files()
        assert "api/crawler/fetcher.py" in found, (
            f"the AST walk did not even find the factories: {sorted(found)}"
        )

    def test_the_scan_sees_synchronous_clients_too(self):
        """The reason the advisor went unnoticed. `httpx.Client(` lives in
        fetcher.py (the sync factory) and nowhere else; if the walk stops
        matching that name, this fails rather than reporting a clean class."""
        src = (API_ROOT / "crawler" / "fetcher.py").read_text(encoding="utf-8")
        sync_lines = [i for i, line in enumerate(src.splitlines(), 1)
                      if "httpx.Client(" in line]
        assert sync_lines, "fetcher.py no longer builds a sync client"
        found = _bare_client_files().get("api/crawler/fetcher.py", [])
        assert set(sync_lines) <= set(found), (
            "the AST walk missed a synchronous httpx.Client construction at "
            f"lines {sorted(set(sync_lines) - set(found))} — this is exactly "
            "the blind spot that let the advisor ship unguarded"
        )

    def test_no_unexplained_http_client_in_api(self):
        found = _bare_client_files()
        unexplained = {f: lines for f, lines in found.items()
                       if f not in _UNGUARDED_CLIENT_ALLOWLIST}
        assert not unexplained, (
            "an httpx client (sync or async) is constructed outside the "
            "guarded factories in files with no stated reason. Either use "
            "make_ssrf_guarded_client / make_ssrf_guarded_sync_client or add "
            "the file to _UNGUARDED_CLIENT_ALLOWLIST with the reason it is "
            f"safe: {unexplained}"
        )

    def test_the_allowlist_has_no_stale_entries(self):
        """An entry for a file that no longer builds a client reads as coverage
        of something that is not there, and hides the next real one."""
        found = _bare_client_files()
        stale = sorted(set(_UNGUARDED_CLIENT_ALLOWLIST) - set(found))
        assert not stale, f"allowlisted but no longer constructs a client: {stale}"

    @pytest.mark.parametrize("module,func", [
        ("api/routers/utility.py", "robots_check"),
        ("api/routers/utility.py", "sitemap_check"),
    ])
    def test_the_utility_endpoints_use_the_guarded_factory(self, module, func):
        from api.routers import utility
        src = inspect.getsource(getattr(utility, func))
        assert "make_ssrf_guarded_client" in src, (
            f"{func} fetches a user-supplied URL with a client that does not "
            "check redirect hops"
        )


class TestRobotsRefusesAnInternalTarget:
    """Layer two: the module guards itself, whatever client it is handed."""

    async def test_an_internal_robots_url_is_not_fetched(self):
        calls = []

        async def _record(request):
            calls.append(str(request.url))
            return httpx.Response(200, text="User-agent: *")

        with respx.mock(assert_all_called=False) as mock:
            mock.route().mock(side_effect=_record)
            with patch.object(robots_mod, "is_ssrf_safe", return_value=False):
                async with httpx.AsyncClient() as bare:
                    data = await fetch_robots("http://127.0.0.1:8000/x", bare)

        assert calls == [], f"the guard let the request through: {calls}"
        # And it degrades the way an unreachable robots.txt already does —
        # permissive, not a fabricated finding.
        assert data.raw_text is None
        assert data.sitemap_urls == []


class TestChildSitemapUrlsAreChecked:
    async def test_a_child_naming_an_internal_address_is_refused(self):
        index = (
            '<?xml version="1.0"?>'
            '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f'<sitemap><loc>{INTERNAL}</loc></sitemap>'
            f'<sitemap><loc>{SITE}/good-sitemap.xml</loc></sitemap>'
            '</sitemapindex>'
        )
        child = (
            '<?xml version="1.0"?>'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f'<url><loc>{SITE}/page-one</loc></url>'
            '</urlset>'
        )
        fetched: list[str] = []

        def _safe(url: str) -> bool:
            return "169.254.169.254" not in url

        with respx.mock(assert_all_called=False) as mock:
            def _handler(request):
                fetched.append(str(request.url))
                u = str(request.url)
                if u.endswith("/sitemap.xml"):
                    return httpx.Response(200, text=index)
                if u.endswith("/good-sitemap.xml"):
                    return httpx.Response(200, text=child)
                return httpx.Response(200, text="should never be fetched")

            mock.route().mock(side_effect=_handler)
            with patch.object(sitemap_mod, "is_ssrf_safe", side_effect=_safe):
                async with httpx.AsyncClient() as bare:
                    result = await fetch_sitemap_recursive(SITE, bare)

        assert INTERNAL not in fetched, (
            f"an internal address named by remote content was fetched: {fetched}"
        )
        # The good child still resolves: refusing one sibling must not discard
        # the sitemap (P2 — surface the drop, do not drop the lot).
        assert f"{SITE}/page-one" in result.urls
        assert result.found is True


class TestTheRecursionTerminates:
    async def test_a_self_referencing_index_does_not_recurse_forever(self):
        """Without a visited set this recursed until the interpreter stopped
        it, one network fetch per level. The assertion is on the fetch COUNT,
        because "it returned" is also true of a run that fetched 900 times."""
        self_url = f"{SITE}/sitemap.xml"
        index = (
            '<?xml version="1.0"?>'
            '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f'<sitemap><loc>{self_url}</loc></sitemap>'
            '</sitemapindex>'
        )
        fetched: list[str] = []

        with respx.mock(assert_all_called=False) as mock:
            def _handler(request):
                fetched.append(str(request.url))
                return httpx.Response(200, text=index)
            mock.route().mock(side_effect=_handler)
            async with httpx.AsyncClient() as bare:
                await fetch_sitemap_recursive(SITE, bare)

        assert len(fetched) <= 3, (
            f"a self-referencing sitemap index was fetched {len(fetched)} times"
        )

    async def test_a_mutual_cycle_between_two_indexes_terminates(self):
        a, b = f"{SITE}/sitemap.xml", f"{SITE}/b.xml"

        def _idx(target):
            return ('<?xml version="1.0"?><sitemapindex '
                    'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    f'<sitemap><loc>{target}</loc></sitemap></sitemapindex>')

        fetched: list[str] = []
        with respx.mock(assert_all_called=False) as mock:
            def _handler(request):
                u = str(request.url)
                fetched.append(u)
                return httpx.Response(200, text=_idx(b if u == a else a))
            mock.route().mock(side_effect=_handler)
            async with httpx.AsyncClient() as bare:
                await fetch_sitemap_recursive(SITE, bare)

        assert len(fetched) <= 4, f"mutual cycle fetched {len(fetched)} times"

    async def test_a_deep_chain_is_bounded(self):
        """Distinct URLs at every level, so a visited set alone does not stop
        it — this is what the depth cap is for."""
        fetched: list[str] = []

        with respx.mock(assert_all_called=False) as mock:
            def _handler(request):
                u = str(request.url)
                fetched.append(u)
                n = len(fetched)
                return httpx.Response(200, text=(
                    '<?xml version="1.0"?><sitemapindex '
                    'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    f'<sitemap><loc>{SITE}/level-{n}.xml</loc></sitemap>'
                    '</sitemapindex>'))
            mock.route().mock(side_effect=_handler)
            async with httpx.AsyncClient() as bare:
                await fetch_sitemap_recursive(SITE, bare)

        assert len(fetched) <= 12, (
            f"an unbounded chain of distinct indexes fetched {len(fetched)} times"
        )

    async def test_a_normal_index_still_resolves_every_child(self):
        """The adversarial direction for a cap: a cap set too low, or a visited
        set keyed wrongly, would silently drop real children — which is the
        failure this product is least able to notice."""
        children = [f"{SITE}/child-{i}.xml" for i in range(5)]
        index = ('<?xml version="1.0"?><sitemapindex '
                 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                 + "".join(f"<sitemap><loc>{c}</loc></sitemap>" for c in children)
                 + "</sitemapindex>")

        with respx.mock(assert_all_called=False) as mock:
            def _handler(request):
                u = str(request.url)
                if u.endswith("/sitemap.xml"):
                    return httpx.Response(200, text=index)
                i = u.rsplit("child-", 1)[1].split(".")[0]
                return httpx.Response(200, text=(
                    '<?xml version="1.0"?><urlset '
                    'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    f'<url><loc>{SITE}/page-{i}</loc></url></urlset>'))
            mock.route().mock(side_effect=_handler)
            async with httpx.AsyncClient() as bare:
                result = await fetch_sitemap_recursive(SITE, bare)

        assert sorted(result.urls) == sorted(
            f"{SITE}/page-{i}" for i in range(5)), result.urls


class TestTheAdvisorRefusesARedirectHop:
    """6.4 — the sibling the first class test could not see.

    `/api/ai/advisor` takes a URL from the request body. `_fetch_page` checked
    `is_ssrf_safe` on that URL and then fetched it with
    `follow_redirects=True`, so a public host answering
    `302 Location: http://169.254.169.254/...` was followed and its body
    returned to the caller. Identical in shape to 6.1, in a synchronous client,
    which is why `_bare_client_files()` had to grow.
    """

    def test_fetch_page_uses_the_guarded_factory(self):
        from api.services import advisor as advisor_mod
        src = inspect.getsource(advisor_mod._fetch_page)
        assert "make_ssrf_guarded_sync_client" in src, (
            "_fetch_page fetches a user-supplied URL with a client that does "
            "not check redirect hops"
        )

    def test_a_redirect_to_an_internal_address_is_not_followed(self):
        from api.crawler import fetcher as fetcher_mod
        from api.services import advisor as advisor_mod

        public = f"{SITE}/page"

        def _safe(url: str) -> bool:
            return "169.254.169.254" not in str(url)

        with respx.mock(assert_all_called=False) as mock:
            def _handler(request):
                if "169.254.169.254" in str(request.url):
                    return httpx.Response(200, text="INTERNAL SECRET")
                return httpx.Response(302, headers={"location": INTERNAL})

            mock.route().mock(side_effect=_handler)
            # The front door passes: the URL the user supplied is public.
            with patch.object(advisor_mod, "is_ssrf_safe", return_value=True), \
                    patch.object(fetcher_mod, "is_ssrf_safe", side_effect=_safe):
                with pytest.raises(RuntimeError) as exc:
                    advisor_mod._fetch_page(public)

        assert "SSRF_BLOCKED" in str(exc.value), str(exc.value)
        requested = [str(c.request.url) for c in mock.calls]
        assert not any("169.254.169.254" in u for u in requested), (
            f"the internal address was fetched anyway: {requested}"
        )

    def test_a_plain_public_page_still_comes_back(self):
        """The control case. A guard that refuses everything is not a guard."""
        from api.crawler import fetcher as fetcher_mod
        from api.services import advisor as advisor_mod

        with respx.mock(assert_all_called=False) as mock:
            mock.route().mock(return_value=httpx.Response(200, text="<html>ok</html>"))
            with patch.object(advisor_mod, "is_ssrf_safe", return_value=True), \
                    patch.object(fetcher_mod, "is_ssrf_safe", return_value=True):
                html = advisor_mod._fetch_page(f"{SITE}/page")

        assert html == "<html>ok</html>"
