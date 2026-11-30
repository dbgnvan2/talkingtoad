"""Item 4.4 — an asset whose size nobody reported is not an asset within the limit.

Spec:  the Phase 8 confirmed-leads spec (folded 2026-11-30) §6.4
       docs/functional-specification.md §4.38

`check_asset` read `content-length` itself, coalesced a missing header to 0, and
then gated BOTH size limits on `size > 0`. So an asset served with
`Transfer-Encoding: chunked` and no length — the normal case for a CDN image —
passed the size check in silence however heavy it was. The same 0 reached the
page record, where Results.jsx prints "Size: 0 KB". Measured on one 8 MB image:

    Content-Length: 8388608   -> IMG_OVERSIZED, "Size: 8192 KB"
    chunked, no length        -> no finding at all, "Size: 0 KB"

`resolve_size` is now the single place the question is answered, called by both
the scoring path (`checkers.images.check_asset`) and the display path
(`parser.parse_page`), so the two cannot disagree about whether a size exists.
None means unknown; a caller must not turn it into 0.
"""
from __future__ import annotations

import httpx
import pytest
import respx

from api.crawler.checkers.images import check_asset
from api.crawler.fetcher import (
    FetchResult,
    SIZE_FROM_BODY,
    SIZE_FROM_HEADER,
    SIZE_UNREPORTED,
    fetch_page,
    header_content_length,
    resolve_size,
)
from api.crawler.parser import parse_page

IMG_URL = "https://example.com/hero.jpg"
PDF_URL = "https://example.com/report.pdf"
_EIGHT_MB = 8 * 1024 * 1024


def _codes(issues) -> set[str]:
    return {i.code for i in issues}


def _image(headers: dict[str, str] | None = None, **kw) -> FetchResult:
    return FetchResult(url=IMG_URL, final_url=IMG_URL, status_code=200,
                       content_type="image/jpeg", headers=headers or {}, **kw)


# ---------------------------------------------------------------------------
# The controls, written first: a measured size must still behave exactly as it
# did. If these fail, nothing below is worth reading.
# ---------------------------------------------------------------------------


class TestAMeasuredSizeStillDecidesTheSameWay:
    def test_a_declared_8mb_image_is_still_oversized(self):
        issues = check_asset(_image({"content-length": str(_EIGHT_MB)}))
        assert "IMG_OVERSIZED" in _codes(issues)

    def test_a_genuinely_small_image_still_passes(self):
        """Adversarial, and the acceptance criterion's last line: the fix must
        not turn every image into a note."""
        issues = check_asset(_image({"content-length": "40000"}))
        assert _codes(issues) == set()

    def test_the_jobs_own_limit_is_still_what_decides(self):
        small = _image({"content-length": str(300 * 1024)})
        assert "IMG_OVERSIZED" in _codes(check_asset(small, img_size_limit_kb=200))
        assert "IMG_OVERSIZED" not in _codes(check_asset(small, img_size_limit_kb=1024))

    def test_a_measured_empty_body_is_a_measurement_not_a_gap(self):
        """0 bytes, actually read. That is an answer: nothing is unreported."""
        r = FetchResult(url=PDF_URL, final_url=PDF_URL, status_code=200,
                        content_type="application/pdf", headers={},
                        response_size_bytes=0, response_size_source=SIZE_FROM_BODY)
        assert resolve_size(r) == (0, SIZE_FROM_BODY)
        assert _codes(check_asset(r)) == set()


# ---------------------------------------------------------------------------
# The defect.
# ---------------------------------------------------------------------------


class TestAnUnreportedSizeIsSaidOutLoud:
    def test_a_chunked_image_is_not_silently_passing(self):
        issues = check_asset(_image({"transfer-encoding": "chunked"}))
        assert "IMG_SIZE_UNREPORTED" in _codes(issues)

    def test_it_does_not_also_claim_the_image_is_oversized(self):
        """The note replaces the verdict; it must not invent one."""
        issues = check_asset(_image({}))
        assert _codes(issues) == {"IMG_SIZE_UNREPORTED"}

    def test_the_note_costs_the_site_nothing(self):
        from api.crawler.checkers.registry import _ISSUE_SCORING
        for code in ("IMG_SIZE_UNREPORTED", "PDF_SIZE_UNREPORTED"):
            impact, _effort = _ISSUE_SCORING[code]
            assert impact == 0, f"{code} moves the health score"

    def test_a_pdf_with_no_size_gets_its_own_note_in_its_own_category(self):
        from api.crawler.checkers.registry import _CATALOGUE
        r = FetchResult(url=PDF_URL, final_url=PDF_URL, status_code=200,
                        content_type="application/pdf", headers={})
        assert _codes(check_asset(r)) == {"PDF_SIZE_UNREPORTED"}
        assert _CATALOGUE["PDF_SIZE_UNREPORTED"].category == "crawlability"
        assert _CATALOGUE["IMG_SIZE_UNREPORTED"].category == "image"

    def test_the_note_records_why_there_is_no_number(self):
        issue = check_asset(_image({}))[0]
        assert issue.extra["size_source"] == SIZE_UNREPORTED

    def test_a_measured_finding_records_where_its_number_came_from(self):
        issue = check_asset(_image({"content-length": str(_EIGHT_MB)}))[0]
        assert issue.extra["size_source"] == SIZE_FROM_HEADER


class TestTheNoteOnlyFiresWhenThereWasSomethingToWeigh:
    @pytest.mark.parametrize("status", [404, 410, 403, 500, 503])
    def test_an_error_response_gets_no_size_note(self, status):
        """A 404 has no file to weigh, and its status is already its own
        finding. Saying "size not reported" there would be Phase 8 item 1's
        defect in miniature: a fetch failure dressed as a fact about the file."""
        r = FetchResult(url=IMG_URL, final_url=IMG_URL, status_code=status,
                        content_type="image/jpeg", headers={})
        assert _codes(check_asset(r)) == set()

    def test_html_is_still_none_of_this_checks_business(self):
        """check_asset runs on every rescan, HTML included (NH11d)."""
        r = FetchResult(url="https://example.com/", final_url="https://example.com/",
                        status_code=200, content_type="text/html", headers={})
        assert _codes(check_asset(r)) == set()

    def test_an_unknown_content_type_is_not_an_image(self):
        r = FetchResult(url="https://example.com/x.bin",
                        final_url="https://example.com/x.bin",
                        status_code=200, content_type="", headers={})
        assert _codes(check_asset(r)) == set()


# ---------------------------------------------------------------------------
# The rule itself, swept rather than sampled.
# ---------------------------------------------------------------------------


class TestTheResolverIsTheOnlyRule:
    @pytest.mark.parametrize("raw,expected", [
        ("0", 0), ("1", 1), ("8388608", _EIGHT_MB),
        ("abc", None), ("", None), ("-5", None), (None, None),
    ])
    def test_the_header_is_read_once_and_defensively(self, raw, expected):
        headers = {} if raw is None else {"content-length": raw}
        assert header_content_length(headers) == expected

    def test_a_capitalised_header_is_the_same_header(self):
        assert header_content_length({"Content-Length": "123"}) == 123

    def test_nothing_reported_resolves_to_none_never_zero(self):
        size, source = resolve_size(_image({}))
        assert size is None and source == SIZE_UNREPORTED
        assert size is not 0  # noqa: F632 — the point is the distinction itself

    def test_an_explicit_zero_length_is_an_answer(self):
        assert resolve_size(_image({"content-length": "0"})) == (0, SIZE_FROM_HEADER)

    def test_a_body_count_outranks_the_servers_claim(self):
        """A header is what the server says; a read body is what arrived. When
        they disagree the measurement wins — which is why the oversized-PDF
        fixtures in test_non_html_asset_checks.py had to start sending the bytes
        they declare."""
        r = FetchResult(url=PDF_URL, final_url=PDF_URL, status_code=200,
                        content_type="application/pdf",
                        headers={"content-length": str(_EIGHT_MB)},
                        response_size_bytes=400, response_size_source=SIZE_FROM_BODY)
        assert resolve_size(r) == (400, SIZE_FROM_BODY)

    def test_a_legacy_fetchresult_without_the_new_field_still_works(self):
        """Nothing constructs a FetchResult without `response_size_source` on
        the live paths, but dozens of tests do, and a fix that makes those read
        as unmeasured would be a silent behaviour change."""
        r = _image({"content-length": "300000"})
        assert r.response_size_source == SIZE_UNREPORTED
        assert resolve_size(r) == (300000, SIZE_FROM_HEADER)


# ---------------------------------------------------------------------------
# End to end: the fetcher stamps the provenance, and the page record carries it.
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch):
    monkeypatch.setattr("api.crawler.fetcher._RETRY_BACKOFF_S", 0)


def _chunked(response: httpx.Response) -> httpx.Response:
    """Strip the length httpx adds to every byte body.

    A chunked response genuinely has no ``content-length``, but
    ``httpx.Response(200, content=b"...")`` stamps one on from the body it was
    handed. A fixture built that way is a DECLARED response wearing the word
    "chunked", and the first draft of these tests failed for exactly that
    reason: it asserted "unreported" against a response that reported 3.
    """
    del response.headers["content-length"]
    response.headers["transfer-encoding"] = "chunked"
    return response


async def _fetch(url: str, response: httpx.Response) -> FetchResult:
    with respx.mock:
        respx.get(url).mock(return_value=response)
        async with httpx.AsyncClient() as client:
            return await fetch_page(url, client)


class TestTheFetcherSaysWhereTheNumberCameFrom:
    async def test_a_chunked_image_arrives_unreported(self):
        result = await _fetch(IMG_URL, _chunked(httpx.Response(
            200, content=b"\xff\xd8\xff", headers={"content-type": "image/jpeg"})))
        assert result.response_size_source == SIZE_UNREPORTED
        assert result.response_size_bytes == 0

    async def test_a_declared_image_arrives_as_the_servers_claim(self):
        result = await _fetch(IMG_URL, httpx.Response(
            200, content=b"\xff\xd8\xff",
            headers={"content-type": "image/jpeg",
                     "content-length": str(_EIGHT_MB)}))
        assert result.response_size_source == SIZE_FROM_HEADER
        assert result.response_size_bytes == _EIGHT_MB

    async def test_an_html_body_arrives_measured(self):
        result = await _fetch("https://example.com/", httpx.Response(
            200, text="<html><body>hi</body></html>",
            headers={"content-type": "text/html"}))
        assert result.response_size_source == SIZE_FROM_BODY
        assert result.response_size_bytes == len("<html><body>hi</body></html>")


class TestThePageRecordNeverPrintsAZeroItDidNotMeasure:
    async def test_a_chunked_image_page_record_says_unreported(self):
        result = await _fetch(IMG_URL, _chunked(httpx.Response(
            200, content=b"\xff\xd8\xff", headers={"content-type": "image/jpeg"})))
        page = parse_page(result, base_url="https://example.com/")
        assert page.response_size_source == SIZE_UNREPORTED

    async def test_a_declared_image_page_record_carries_the_real_number(self):
        """This is the "never 0 KB" half of the acceptance line: before the fix
        the page record for ANY image was 0, header or no header, because
        parse_page sized off `html` and `content`, neither of which an image
        has."""
        result = await _fetch(IMG_URL, httpx.Response(
            200, content=b"\xff\xd8\xff",
            headers={"content-type": "image/jpeg",
                     "content-length": str(_EIGHT_MB)}))
        page = parse_page(result, base_url="https://example.com/")
        assert page.response_size_bytes == _EIGHT_MB
        assert page.response_size_source == SIZE_FROM_HEADER

    async def test_an_html_page_record_is_still_measured_from_its_body(self):
        html = "<html><head><title>T</title></head><body><h1>H</h1></body></html>"
        result = await _fetch("https://example.com/", httpx.Response(
            200, text=html, headers={"content-type": "text/html"}))
        page = parse_page(result, base_url="https://example.com/")
        assert page.response_size_bytes == len(html.encode())
        assert page.response_size_source == SIZE_FROM_BODY


class TestTheStoreKeepsTheProvenance:
    async def test_a_saved_page_reads_back_with_its_source(self, tmp_path):
        from api.models.page import CrawledPage
        from api.services.sqlite_store import SQLiteJobStore
        from api.models.job import CrawlJob

        store = SQLiteJobStore(str(tmp_path / "t.db"))
        try:
            await store.init()
            job = CrawlJob(target_url="https://example.com/", status="complete")
            await store.create_job(job)
            await store.save_pages([CrawledPage(
                job_id=job.job_id, url=IMG_URL, status_code=200,
                response_size_bytes=0, response_size_source=SIZE_UNREPORTED)])
            pages = await store.get_pages(job.job_id)
            assert [p.response_size_source for p in pages] == [SIZE_UNREPORTED]
        finally:
            await store.close()

    async def test_a_row_written_before_the_column_reads_back_as_not_recorded(self, tmp_path):
        """None, not "unreported": a legacy row did not record a provenance,
        and claiming one would be the defect this fix is about (P12)."""
        from api.models.page import CrawledPage
        from api.services.sqlite_store import SQLiteJobStore
        from api.models.job import CrawlJob

        store = SQLiteJobStore(str(tmp_path / "t2.db"))
        try:
            await store.init()
            job = CrawlJob(target_url="https://example.com/", status="complete")
            await store.create_job(job)
            await store.save_pages([CrawledPage(
                job_id=job.job_id, url=IMG_URL, status_code=200)])
            await store._db.execute(
                "UPDATE crawled_pages SET response_size_source = NULL")
            await store._db.commit()
            pages = await store.get_pages(job.job_id)
            assert pages[0].response_size_source is None
        finally:
            await store.close()


# ---------------------------------------------------------------------------
# The API contract. CLAUDE.md: a field the frontend reads gets an integration
# test before the frontend code is written, and Results.jsx reads this one to
# decide between "Size: N KB", "(as reported)" and "not reported by the
# server". A provenance stored and then left out of the response would put the
# panel straight back to printing "0 KB".
# ---------------------------------------------------------------------------


class TestThePageIssuesEndpointReturnsTheProvenance:
    async def test_an_unreported_size_reaches_the_client(self, api_client,
                                                         auth_headers, test_store):
        from api.models.job import CrawlJob
        from api.models.page import CrawledPage

        job = CrawlJob(target_url="https://example.com/", status="complete")
        await test_store.create_job(job)
        await test_store.save_pages([CrawledPage(
            job_id=job.job_id, url=IMG_URL, status_code=200,
            response_size_bytes=0, response_size_source=SIZE_UNREPORTED)])

        r = await api_client.get(f"/api/crawl/{job.job_id}/pages/issues",
                                 params={"url": IMG_URL}, headers=auth_headers)
        assert r.status_code == 200
        page = r.json()["page_data"]
        assert page["response_size_source"] == SIZE_UNREPORTED
        assert page["response_size_bytes"] == 0

    async def test_a_measured_size_is_labelled_as_measured(self, api_client,
                                                           auth_headers, test_store):
        from api.models.job import CrawlJob
        from api.models.page import CrawledPage

        job = CrawlJob(target_url="https://example.com/", status="complete")
        await test_store.create_job(job)
        url = "https://example.com/a-page/"
        await test_store.save_pages([CrawledPage(
            job_id=job.job_id, url=url, status_code=200,
            response_size_bytes=4096, response_size_source=SIZE_FROM_BODY)])

        page = (await api_client.get(f"/api/crawl/{job.job_id}/pages/issues",
                                     params={"url": url},
                                     headers=auth_headers)).json()["page_data"]
        assert page["response_size_source"] == SIZE_FROM_BODY

    async def test_a_legacy_page_says_not_recorded(self, api_client, auth_headers,
                                                   test_store):
        """The key must be PRESENT and null, not absent: an absent key makes
        the UI fall back to its old unconditional "Size: N KB"."""
        from api.models.job import CrawlJob
        from api.models.page import CrawledPage

        job = CrawlJob(target_url="https://example.com/", status="complete")
        await test_store.create_job(job)
        url = "https://example.com/legacy/"
        await test_store.save_pages([CrawledPage(
            job_id=job.job_id, url=url, status_code=200)])
        await test_store._db.execute(
            "UPDATE crawled_pages SET response_size_source = NULL")
        await test_store._db.commit()

        page = (await api_client.get(f"/api/crawl/{job.job_id}/pages/issues",
                                     params={"url": url},
                                     headers=auth_headers)).json()["page_data"]
        assert "response_size_source" in page
        assert page["response_size_source"] is None
