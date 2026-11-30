"""Phase 7 — three request/response contracts on which the UI and the API disagreed.

Spec: docs/pending/2026-11-28_dashboard-accuracy-remediation.md §9 (Phase 7),
      §10 (the endpoint contract table), §11.2 (page-size decision: the owner
      chose to raise the API cap rather than lower the UI request).

Each defect made a shipped feature do nothing, and all three survived for one
reason: `.catch(() => setData({ pages: [] }))` turns a 422 into an empty state,
which is pixel-identical to a site with nothing to report.

These tests read the FRONTEND source for the value it actually sends and the key
it actually reads, then assert the API agrees. A test that hardcodes both sides
of a contract stays green while either side drifts — which is how three of these
shipped at the same time.
"""

from __future__ import annotations

import ast
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

from api.models.issue import Issue
from api.models.job import CrawlJob
from api.models.page import CrawledPage

FRONTEND = Path(__file__).resolve().parent.parent / "frontend" / "src"
API_ROOT = Path(__file__).resolve().parent.parent / "api"

BASE = "https://example.com"


async def _job(store, job_id: str = "j1", pages: int = 1) -> None:
    await store.create_job(CrawlJob(
        job_id=job_id, target_url=BASE, status="complete", pages_crawled=pages,
        started_at=datetime.now(timezone.utc)))
    await store.save_pages([
        CrawledPage(job_id=job_id, url=f"{BASE}/p{i}", status_code=200,
                    title=f"t{i}", crawled_at=datetime.now(timezone.utc))
        for i in range(pages)
    ])
    await store.save_issues([
        Issue(job_id=job_id, page_url=f"{BASE}/p0", category="heading",
              severity="warning", issue_code="H1_MISSING", description="d",
              recommendation="fix", impact=4),
    ])


# ── 7.1  the page-size contract ───────────────────────────────────────────


def _requested_limit() -> int:
    """The limit `ByPagePanel` actually asks for, read from the JSX."""
    src = (FRONTEND / "components" / "ByPagePanel.jsx").read_text(encoding="utf-8")
    m = re.search(r"getPages\(\s*jobId\s*,\s*\{[^}]*?limit:\s*(\d+)", src)
    assert m, "ByPagePanel no longer requests an explicit limit — update this test"
    return int(m.group(1))


def _query_bound(func_name: str, param: str) -> int:
    """The `le=` bound on one Query parameter of one crawl route."""
    src = (API_ROOT / "routers" / "crawl.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name != func_name:
            continue
        for arg, default in zip(node.args.args[-len(node.args.defaults):],
                                node.args.defaults):
            if arg.arg != param or not isinstance(default, ast.Call):
                continue
            for kw in default.keywords:
                if kw.arg == "le":
                    return ast.literal_eval(kw.value)
    raise AssertionError(f"no le= bound found for {func_name}({param})")


class TestThePageSizeContract:
    """7.1 — the cap was 100, the panel asked for 200, every call 422'd."""

    def test_the_cap_admits_the_limit_the_ui_requests(self):
        """Structural half: the bound and the request are read from the real
        source on both sides, so this fails if either one moves."""
        assert _query_bound("get_pages", "limit") >= _requested_limit(), (
            f"GET /pages caps limit at le={_query_bound('get_pages', 'limit')} "
            f"while ByPagePanel requests {_requested_limit()} — every By Page "
            "call is a 422"
        )

    async def test_pages_endpoint_serves_the_limit_the_ui_requests(
            self, api_client, auth_headers, test_store):
        """Live half: the request the panel makes, against the real route."""
        await _job(test_store, pages=3)
        r = await api_client.get(
            f"/api/crawl/j1/pages?limit={_requested_limit()}", headers=auth_headers)
        assert r.status_code == 200, (
            f"the UI's own page size is rejected: {r.status_code} {r.text[:300]}"
        )
        body = r.json()
        assert body["pagination"]["limit"] == _requested_limit()
        assert len(body["pages"]) == 3

    async def test_a_limit_past_the_cap_is_still_refused(self):
        """Adversarial: raising the cap must not remove it. An unbounded limit
        is how a response size becomes a denial of service."""
        assert _query_bound("get_pages", "limit") < 100_000

    @pytest.mark.parametrize("limit", [0, -1])
    async def test_a_nonsense_limit_is_refused(
            self, api_client, auth_headers, test_store, limit):
        await _job(test_store)
        r = await api_client.get(f"/api/crawl/j1/pages?limit={limit}",
                                 headers=auth_headers)
        assert r.status_code == 422, f"limit={limit} was accepted"


# ── 7.2  the two mark-fixed payloads ──────────────────────────────────────


def _posted_fields(endpoint: str) -> set[str]:
    """The JSON body keys `api.js` sends to one endpoint."""
    src = (FRONTEND / "api.js").read_text(encoding="utf-8")
    i = src.index(f"'{endpoint}'")
    j = src.index("JSON.stringify({", i)
    k = src.index("}),", j)
    return set(re.findall(r"^\s*(\w+):", src[j:k], re.M))


def _required_fields(model) -> set[str]:
    return {n for n, f in model.model_fields.items() if f.is_required()}


class TestTheMarkFixedPayloads:
    """7.2 — `api.js` sent `broken_url` and `link_href`; the models require
    `target_url` and `anchor_href`. Both 422, so "Mark as fixed" did nothing."""

    @pytest.mark.parametrize("endpoint,model_name", [
        ("/api/fixes/mark-broken-link-fixed", "MarkBrokenLinkFixedRequest"),
        ("/api/fixes/mark-anchor-fixed", "MarkAnchorFixedRequest"),
    ])
    def test_the_ui_sends_every_field_the_model_requires(self, endpoint, model_name):
        from api.routers import link_router
        model = getattr(link_router, model_name)
        missing = _required_fields(model) - _posted_fields(endpoint)
        assert not missing, (
            f"api.js POSTs to {endpoint} without {sorted(missing)}, which "
            f"{model_name} requires — the request is a 422 before it reaches "
            f"the handler. It sends {sorted(_posted_fields(endpoint))}"
        )

    async def test_mark_broken_link_fixed_accepts_the_ui_payload(
            self, api_client, auth_headers, test_store):
        await _job(test_store)
        body = {k: "x" for k in _posted_fields("/api/fixes/mark-broken-link-fixed")}
        body["job_id"] = "j1"
        body["codes"] = ["BROKEN_LINK_404"]
        r = await api_client.post("/api/fixes/mark-broken-link-fixed",
                                  headers=auth_headers, json=body)
        assert r.status_code != 422, f"the UI payload is rejected: {r.text[:300]}"
        assert r.status_code == 200, r.text[:300]

    async def test_mark_anchor_fixed_accepts_the_ui_payload(
            self, api_client, auth_headers, test_store):
        await _job(test_store)
        body = {k: "x" for k in _posted_fields("/api/fixes/mark-anchor-fixed")}
        body["job_id"] = "j1"
        body["page_url"] = f"{BASE}/p0"
        r = await api_client.post("/api/fixes/mark-anchor-fixed",
                                  headers=auth_headers, json=body)
        # 404 is the honest answer here — there is no LINK_EMPTY_ANCHOR issue on
        # that page. What must not happen is 422: the body was understood.
        assert r.status_code != 422, f"the UI payload is rejected: {r.text[:300]}"
        assert r.json()["error"]["code"] == "ISSUE_NOT_FOUND", r.text[:300]


class TestOneContractHasOneModel:
    """The mechanism behind 7.2, not just the two instances.

    `fixes_shared.py` and `link_router.py` each defined `MarkAnchorFixedRequest`
    and `MarkBrokenLinkFixedRequest`. The router's own definition shadows the
    shared one, and the two had DIFFERENT field names — `link_href` in the dead
    copy, `anchor_href` in the live one. `api.js` was written against the dead
    copy. A duplicate model is not a style problem; it is a second answer to
    "what does this endpoint accept", and the frontend picked the wrong one.
    """

    def test_no_request_model_name_is_defined_twice_under_routers(self):
        by_name: dict[str, list[str]] = {}
        for path in sorted((API_ROOT / "routers").rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in tree.body:
                if not isinstance(node, ast.ClassDef):
                    continue
                if not any(isinstance(b, ast.Name) and b.id == "BaseModel"
                           for b in node.bases):
                    continue
                by_name.setdefault(node.name, []).append(
                    str(path.relative_to(API_ROOT.parent)))
        dupes = {n: files for n, files in by_name.items() if len(files) > 1}
        assert not dupes, (
            "the same request/response model name is defined in more than one "
            "router module. Whichever module the route imports wins, and the "
            "other is a second, silent answer to what the endpoint accepts: "
            f"{dupes}"
        )

    def test_the_scan_sees_the_models_at_all(self):
        """Without this the walk above could return nothing and read as a pass."""
        from api.routers import link_router
        assert _required_fields(link_router.MarkAnchorFixedRequest) == {
            "job_id", "page_url", "anchor_href"}


# ── 7.3  the orphaned-media response key ──────────────────────────────────


def _returned_keys(module: str, func: str) -> set[str]:
    """String keys of every dict this handler returns."""
    tree = ast.parse((API_ROOT / "routers" / module).read_text(encoding="utf-8"))
    keys: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name != func:
            continue
        for inner in ast.walk(node):
            if isinstance(inner, ast.Return) and isinstance(inner.value, ast.Dict):
                keys |= {k.value for k in inner.value.keys
                         if isinstance(k, ast.Constant) and isinstance(k.value, str)}
    assert keys, f"no dict return found in {module}:{func}"
    return keys


def _without_comments(src: str) -> str:
    """JS source with `//` and `/* */` comments removed.

    A test that reads code must not read prose about the code: the first
    version of this scan matched the key named in a comment explaining the
    defect, and reported the defect as still present.
    """
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


_ORPHAN_READERS = {
    "components/CategoryPanel.jsx": r"orphanedMedia\.([a-z_]+)",
    "components/ImageAnalysisPanel.jsx": r"orphanedMedia\.([a-z_]+)",
    "components/OrphanedImagesPanel.jsx": r"\bdata\.([a-z_]+)",
}


class TestTheOrphanedMediaKey:
    """7.3 — the endpoint returns `orphaned`; three panels read `orphaned_media`.

    Two of them call `.map` on it unguarded, so the tab throws as soon as a site
    actually has an orphan; the third is guarded with `|| []` and shows an empty
    list instead. Its stat tiles are worse: with the key undefined,
    `undefined + (count - 0) || count` renders the ORPHAN count under the label
    "Total WP Media", and "In Use" renders `0 - count` — a negative number.
    """

    @pytest.mark.parametrize("panel,pattern", sorted(_ORPHAN_READERS.items()))
    def test_every_key_the_panels_read_is_a_key_the_endpoint_returns(
            self, panel, pattern):
        served = _returned_keys("orphaned_media_router.py", "get_orphaned_media_endpoint")
        # `error` is set by the frontend's own catch, never by the endpoint.
        src = _without_comments((FRONTEND / panel).read_text(encoding="utf-8"))
        read = set(re.findall(pattern, src))
        unserved = read - served - {"error"}
        assert not unserved, (
            f"{panel} reads {sorted(unserved)} from the orphaned-media response; "
            f"the endpoint returns {sorted(served)}"
        )

    def test_the_list_key_is_read_by_every_panel_that_lists(self):
        """The other direction: the fix is not 'stop reading the list'."""
        for panel in _ORPHAN_READERS:
            src = _without_comments((FRONTEND / panel).read_text(encoding="utf-8"))
            assert ".orphaned" in src, f"{panel} no longer reads the orphan list"


# ── 8.5.1  the whole-list contract ────────────────────────────────────────
#
# Spec: §4.31 of docs/functional-specification.md
#
# CategoryPanel, AIReadinessPanel and SeverityPanel group every issue the
# response hands them and render a per-code count from that grouping. None of
# them paginates, so a response shorter than the total is not page 1 of several
# — it is group counts computed over a sample, shown beside a Summary tile that
# the server computed over the whole job. SeverityPanel requested exactly 100
# against a cap of le=100: sitting ON the bound, which is why a severity with
# more findings than that lost the rest with no pager to reach them.
#
# This section reuses `_query_bound` above rather than restating it (P13: one
# rule, one implementation), and reads the limit from the JSX on the other side,
# so neither half can drift away from the other again.


def _whole_list_limit() -> int:
    """`WHOLE_LIST_LIMIT` as `api.js` declares it."""
    src = (FRONTEND / "api.js").read_text(encoding="utf-8")
    m = re.search(r"export const WHOLE_LIST_LIMIT\s*=\s*(\d+)", src)
    assert m, "api.js no longer exports WHOLE_LIST_LIMIT — update this test"
    return int(m.group(1))


def _default_limit(func: str) -> int:
    """The default `limit` of one exported `api.js` fetch helper, which is what
    a caller passing no options actually sends (AIReadinessPanel, CategoryPanel).
    Resolves the constant rather than requiring a literal."""
    src = (FRONTEND / "api.js").read_text(encoding="utf-8")
    m = re.search(rf"export async function {func}\([^)]*?limit\s*=\s*([A-Za-z_$][\w$]*|\d+)",
                  src, re.S)
    assert m, f"no default limit found for {func}() — update this test"
    token = m.group(1)
    return int(token) if token.isdigit() else {
        "WHOLE_LIST_LIMIT": _whole_list_limit(),
    }[token]


# Every panel that groups the whole response and renders counts from it, with
# the fetch helper it calls. TopPriorityGroups is deliberately absent: it asks
# for `limit: 5` because it is a top-N list, not a count of a category.
_GROUPING_PANELS = {
    "components/SeverityPanel.jsx": "getResults",
    "components/CategoryPanel.jsx": "getResultsByCategory",
    "components/AIReadinessPanel.jsx": "getResultsByCategory",
}

_ROUTE_FOR_HELPER = {
    "getResults": "get_results",
    "getResultsByCategory": "get_results_by_category",
}


async def _job_with_issues(store, count: int, job_id: str = "jmany") -> None:
    await store.create_job(CrawlJob(
        job_id=job_id, target_url=BASE, status="complete", pages_crawled=count,
        started_at=datetime.now(timezone.utc)))
    await store.save_pages([
        CrawledPage(job_id=job_id, url=f"{BASE}/p{i}", status_code=200,
                    title=f"t{i}", crawled_at=datetime.now(timezone.utc))
        for i in range(count)
    ])
    await store.save_issues([
        Issue(job_id=job_id, page_url=f"{BASE}/p{i}", category="heading",
              severity="warning", issue_code="H1_MISSING", description="d",
              recommendation="fix", impact=4)
        for i in range(count)
    ])


class TestTheWholeListContract:
    """8.5.1 — a panel that counts without paginating must be given the lot."""

    @pytest.mark.parametrize("panel,helper", sorted(_GROUPING_PANELS.items()))
    def test_every_grouping_panel_asks_for_the_whole_list(self, panel, helper):
        """Structural: the panel sends either WHOLE_LIST_LIMIT or nothing (and
        the helper's own default is WHOLE_LIST_LIMIT). A numeric literal here
        is the defect — `limit: 100` is what shipped."""
        src = _without_comments((FRONTEND / panel).read_text(encoding="utf-8"))
        literals = [int(n) for n in re.findall(rf"{helper}\([^)]*?limit:\s*(\d+)", src, re.S)]
        assert not literals, (
            f"{panel} asks {helper} for limit={literals} — a sample. Its group "
            "counts would be computed over that sample and shown as the "
            f"category's totals. Pass WHOLE_LIST_LIMIT instead."
        )
        if f"limit: WHOLE_LIST_LIMIT" not in src:
            assert _default_limit(helper) == _whole_list_limit(), (
                f"{panel} passes no limit, so it inherits {helper}'s default of "
                f"{_default_limit(helper)} rather than the whole list"
            )

    @pytest.mark.parametrize("helper,route", sorted(_ROUTE_FOR_HELPER.items()))
    def test_the_cap_admits_the_whole_list_limit(self, helper, route):
        """Structural: both sides read from real source. This is the test that
        was missing — SeverityPanel's 100 against le=100 passed any check of
        'is the request accepted' while truncating every larger severity."""
        assert _query_bound(route, "limit") >= _whole_list_limit(), (
            f"{route} caps limit at le={_query_bound(route, 'limit')} while "
            f"{helper} asks for {_whole_list_limit()}"
        )

    async def test_the_results_route_serves_more_than_the_old_cap(
            self, api_client, auth_headers, test_store):
        """Live: 120 findings, the old cap was 100. The group counts a panel
        computes from this response must equal the total the response reports."""
        await _job_with_issues(test_store, 120)
        r = await api_client.get(
            f"/api/crawl/jmany/results?limit={_whole_list_limit()}", headers=auth_headers)
        assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
        body = r.json()
        assert body["pagination"]["total_issues"] == 120
        assert len(body["issues"]) == 120, (
            f"served {len(body['issues'])} of 120 — the panel would group that "
            "many and label it the severity's count"
        )

    async def test_the_category_route_serves_more_than_the_old_cap(
            self, api_client, auth_headers, test_store):
        await _job_with_issues(test_store, 120)
        r = await api_client.get(
            f"/api/crawl/jmany/results/heading?limit={_whole_list_limit()}",
            headers=auth_headers)
        assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
        body = r.json()
        assert body["pagination"]["total_issues"] == 120
        assert len(body["issues"]) == 120

    @pytest.mark.parametrize("route", sorted(_ROUTE_FOR_HELPER.values()))
    def test_raising_the_cap_did_not_remove_it(self, route):
        """Adversarial: an unbounded limit turns a response size into a denial
        of service. The fix is a higher bound, not no bound."""
        assert _query_bound(route, "limit") < 100_000

    @pytest.mark.parametrize("limit", [0, -1, 5001])
    async def test_a_limit_outside_the_bound_is_refused(
            self, api_client, auth_headers, test_store, limit):
        await _job_with_issues(test_store, 1)
        for path in ("results", "results/heading"):
            r = await api_client.get(f"/api/crawl/jmany/{path}?limit={limit}",
                                     headers=auth_headers)
            assert r.status_code == 422, f"{path}?limit={limit} was accepted"
