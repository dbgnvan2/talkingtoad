"""Item 6 — a check that cannot see its subject reports a clean result.

Spec:  the Phase 8 confirmed-leads spec (folded 2026-11-30) §8
       docs/functional-specification.md §4.42

The four entity-value checks (`ENTITY_VALUE_PLACEHOLDER`,
`ENTITY_HOURS_DEFAULT`, `ENTITY_FIELD_EMPTY`, `ENTITY_NAP_INCOMPLETE`) read one
page: the homepage. The fallback to "any page carrying an entity node" was
written but could never run, because the homepage is always in `pages`, so
`candidates` was always `[homepage]`.

Two layouts therefore reported a clean bill of health:

  * the entity markup sits on `/about` and the homepage has none;
  * the ordinary WordPress + local-SEO layout — a tidy `Organization` on `/`
    and a broken `LocalBusiness` on `/contact` — where the homepage qualifies
    as the candidate and the broken node is never looked at.

What ships: every page whose entity nodes are the SITE'S OWN is inspected, the
findings are merged, and one site-scoped row per code names each contributing
page. Charging them per page would multiply one settings error across the whole
crawl (R5.1), so the row count does not change — only whether the subject is
found at all.

The adversarial half is the point of the ownership rule. Off the homepage a
node must identify itself as ours by host, through `url` or `@id`; a lone
unidentified node on a partners page is NOT claimed as the site's, because
attributing a third party's missing address to the operator is both noise and
unfixable. On the homepage a lone node is still ours, which is what the
shipped behaviour already assumed.
"""
from __future__ import annotations

import json

import pytest

from api.crawler.fetcher import FetchResult
from api.crawler.issue_checker import check_cross_page
from api.crawler.parser import parse_page

HOME_URL = "https://livingsystems.ca/"
ABOUT_URL = "https://livingsystems.ca/about/"
CONTACT_URL = "https://livingsystems.ca/contact/"
PARTNERS_URL = "https://livingsystems.ca/partners/"

ENTITY_CODES = {
    "ENTITY_VALUE_PLACEHOLDER",
    "ENTITY_HOURS_DEFAULT",
    "ENTITY_FIELD_EMPTY",
    "ENTITY_NAP_INCOMPLETE",
}

_SEVEN_DAYS = ["https://schema.org/" + d for d in (
    "Monday", "Tuesday", "Wednesday", "Thursday",
    "Friday", "Saturday", "Sunday")]

# A node broken in all four ways at once: a placeholder description, the plugin
# default hours, a field opened and left empty, and three absent identity
# fields.
BROKEN = {
    "@type": ["Organization", "Place"],
    "name": "Living Systems Counselling",
    "url": "https://livingsystems.ca/",
    "description": "site logo",
    "telephone": [],
    "openingHoursSpecification": [
        {"dayOfWeek": _SEVEN_DAYS, "opens": "09:00", "closes": "17:00"}],
}

# The same node with every one of those four faults repaired. The control.
COMPLETE = {
    "@type": ["Organization", "Place"],
    "name": "Living Systems Counselling Society",
    "url": "https://livingsystems.ca/",
    "logo": "https://livingsystems.ca/logo.png",
    "description": "A counselling society working with families across the region.",
    "telephone": "+1-604-555-0100",
    "email": "office@livingsystems.ca",
    "address": {
        "@type": "PostalAddress",
        "streetAddress": "12 Example Street",
        "addressLocality": "Vancouver",
        "addressRegion": "BC",
        "postalCode": "V5K 0A1",
        "addressCountry": "CA",
    },
}


def _fetch(url: str, html: str) -> FetchResult:
    return FetchResult(
        url=url, final_url=url, status_code=200, first_status_code=200,
        headers={"content-type": "text/html"}, html=html,
        content_type="text/html", response_size_bytes=len(html),
    )


def _page(url: str, graph: list[dict] | dict | None = None, *, head_extra: str = ""):
    """A page at *url* whose only JSON-LD is *graph*."""
    block = ""
    if graph is not None:
        body = json.dumps(graph if isinstance(graph, dict) else {"@graph": graph})
        block = f'<script type="application/ld+json">{body}</script>'
    html = (
        "<!DOCTYPE html><html lang='en'><head>"
        "<title>A Page With A Good Long Title Here</title>"
        '<meta name="description" content="A description long enough to pass '
        'the metadata checks here without trouble.">'
        f'<link rel="canonical" href="{url}">'
        f"{head_extra}{block}</head><body><h1>Page</h1>"
        "<p>Some words here for the body of the page.</p></body></html>"
    )
    return parse_page(_fetch(url, html), url, is_homepage=(url == HOME_URL))


def _issues(pages, start_url: str = HOME_URL):
    return check_cross_page(pages, start_url)


def _codes(pages, start_url: str = HOME_URL) -> set[str]:
    return {i.code for i in _issues(pages, start_url)}


def _entity_codes(pages, start_url: str = HOME_URL) -> set[str]:
    return _codes(pages, start_url) & ENTITY_CODES


def _issue(pages, code: str, start_url: str = HOME_URL):
    found = [i for i in _issues(pages, start_url) if i.code == code]
    assert len(found) == 1, (
        f"expected exactly one {code} row, got {len(found)} — a site fact "
        f"charged per page multiplies one settings error across the crawl")
    return found[0]


# ---------------------------------------------------------------------------
# The guard on the guard, first. Every parity assertion below is worthless if
# the broken node does not actually produce findings where the shipped code
# already looked.
# ---------------------------------------------------------------------------


class TestTheBrokenNodeIsReallyBroken:
    def test_on_the_homepage_all_four_codes_fire(self):
        pages = [_page(HOME_URL, [BROKEN]), _page(ABOUT_URL), _page(CONTACT_URL)]
        assert _entity_codes(pages) == ENTITY_CODES

    def test_the_complete_node_fires_none_of_them(self):
        pages = [_page(HOME_URL, [COMPLETE]), _page(ABOUT_URL), _page(CONTACT_URL)]
        assert _entity_codes(pages) == set()


# ---------------------------------------------------------------------------
# The defect.
# ---------------------------------------------------------------------------


class TestMarkupOffTheHomepageIsStillTheSitesMarkup:
    def test_the_only_entity_node_is_on_about(self):
        """The acceptance criterion: a site whose only entity markup is on
        /about reports the same findings as one with it on /."""
        on_about = [_page(HOME_URL), _page(ABOUT_URL, [BROKEN]), _page(CONTACT_URL)]
        on_home = [_page(HOME_URL, [BROKEN]), _page(ABOUT_URL), _page(CONTACT_URL)]
        assert _entity_codes(on_about) == _entity_codes(on_home) == ENTITY_CODES

    def test_the_row_points_at_the_page_that_carries_the_node(self):
        pages = [_page(HOME_URL), _page(ABOUT_URL, [BROKEN]), _page(CONTACT_URL)]
        issue = _issue(pages, "ENTITY_NAP_INCOMPLETE")
        assert issue.page_url == ABOUT_URL
        assert issue.extra["pages"] == [ABOUT_URL]

    def test_the_wordpress_local_seo_layout(self):
        """The worse case: a tidy Organization on / and a broken LocalBusiness
        on /contact. The homepage qualifies as the candidate, so the shipped
        code never looked at /contact — and SCHEMA_ORG_MISSING cannot rescue it
        either, because the homepage does carry schema."""
        broken_contact = dict(BROKEN, **{"@type": ["LocalBusiness"],
                                         "url": CONTACT_URL})
        pages = [_page(HOME_URL, [COMPLETE]),
                 _page(CONTACT_URL, [broken_contact]),
                 _page(ABOUT_URL)]
        codes = _entity_codes(pages)
        assert codes == ENTITY_CODES
        assert _issue(pages, "ENTITY_HOURS_DEFAULT").extra["pages"] == [CONTACT_URL]

    def test_findings_from_two_pages_merge_into_one_row_each(self):
        """A placeholder on /about and another on /contact are one finding
        about the site, not two."""
        about = dict(COMPLETE, description="site logo")
        contact = dict(COMPLETE, **{"@type": ["LocalBusiness"],
                                    "url": CONTACT_URL, "slogan": "tbd"})
        pages = [_page(HOME_URL, [COMPLETE]), _page(ABOUT_URL, [about]),
                 _page(CONTACT_URL, [contact])]
        issue = _issue(pages, "ENTITY_VALUE_PLACEHOLDER")
        assert issue.extra["pages"] == [ABOUT_URL, CONTACT_URL]
        values = {f["value"] for f in issue.extra["fields"]}
        assert {"site logo", "tbd"} <= values
        assert {f["page"] for f in issue.extra["fields"]} == {ABOUT_URL, CONTACT_URL}


class TestTheSameNodeOnEveryPageIsOneFinding:
    def test_a_theme_footer_node_does_not_multiply(self):
        """The node a theme prints into every page's footer is one settings
        error. Forty pages must not produce forty copies of it, nor forty
        entries inside the one row."""
        pages = [_page(HOME_URL, [BROKEN])] + [
            _page(f"https://livingsystems.ca/p{n}/", [BROKEN]) for n in range(6)]
        issue = _issue(pages, "ENTITY_FIELD_EMPTY")
        assert issue.extra["fields"] == [
            {"node": "Organization, Place", "field": "telephone", "page": HOME_URL}]
        assert issue.extra["fields_total"] == 1
        assert issue.extra["pages_total"] == 7
        assert issue.extra["pages"][0] == HOME_URL
        assert len(issue.extra["pages"]) <= 20


# ---------------------------------------------------------------------------
# Adversarial. Reaching more pages must not start reporting other people's
# gaps as the operator's — the behaviour the two direct-call tests in
# test_entity_values.py were written to protect.
# ---------------------------------------------------------------------------


class TestAThirdPartysNodeIsStillNotOurs:
    def test_a_partners_page_contributes_nothing(self):
        partners = [
            {"@type": "Organization", "name": "Partner A",
             "url": "https://partner-a.org/", "telephone": []},
            {"@type": "Organization", "name": "Partner B",
             "url": "https://partner-b.org/"},
            {"@type": ["Organization", "Place"], "name": "Partner C"},
        ]
        pages = [_page(HOME_URL), _page(PARTNERS_URL, partners), _page(ABOUT_URL)]
        assert _entity_codes(pages) == set()

    def test_a_lone_unidentified_node_off_the_homepage_is_not_claimed(self):
        """The sharp edge of reaching more pages. With exactly one node the
        shipped rule says "that node is us" — true of a homepage, false of a
        page that profiles a single partner. Off the homepage a node must
        identify itself by host, and a conservative miss is the right error:
        telling the operator to fix a stranger's address is worse than saying
        nothing."""
        lone = [{"@type": ["Organization", "Place"], "name": "A Single Partner",
                 "telephone": []}]
        pages = [_page(HOME_URL), _page(PARTNERS_URL, lone), _page(ABOUT_URL)]
        assert _entity_codes(pages) == set()

    def test_a_lone_node_on_the_homepage_is_still_ours(self):
        """Guards the guard above: the ownership rule must not quietly silence
        the homepage case the shipped behaviour already handled."""
        lone = dict(BROKEN)
        lone.pop("url")
        pages = [_page(HOME_URL, [lone]), _page(ABOUT_URL), _page(CONTACT_URL)]
        assert "ENTITY_FIELD_EMPTY" in _entity_codes(pages)

    def test_our_own_node_among_partners_is_checked(self):
        pages = [
            _page(HOME_URL),
            _page(PARTNERS_URL, [
                {"@type": "Organization", "name": "Partner A",
                 "url": "https://partner-a.org/", "telephone": []},
                dict(BROKEN, url=PARTNERS_URL),
            ]),
            _page(ABOUT_URL),
        ]
        issue = _issue(pages, "ENTITY_NAP_INCOMPLETE")
        assert issue.extra["pages"] == [PARTNERS_URL]
        assert not any("Partner" in f for f in issue.extra["missing_fields"])

    def test_an_id_only_self_reference_is_ours(self):
        """Yoast and RankMath identify the site's own node through `@id`
        (`https://site/#organization`) and may omit `url` entirely. A rule that
        reads only `url` would drop the most common real node there is."""
        ours = dict(BROKEN, **{"@id": "https://livingsystems.ca/#organization"})
        ours.pop("url")
        pages = [
            _page(HOME_URL),
            _page(ABOUT_URL, [
                {"@type": "Organization", "name": "Partner A",
                 "url": "https://partner-a.org/"},
                ours,
            ]),
            _page(CONTACT_URL),
        ]
        assert "ENTITY_FIELD_EMPTY" in _entity_codes(pages)

    def test_a_lone_node_with_a_wrong_url_is_still_ours_on_the_homepage(self):
        """Deliberately NOT tightened. A lone homepage node whose url names
        somewhere else is the site's own node carrying a wrong url, not a
        stranger's node — and dropping it would lose every finding on a site
        whose url field is the very thing that is wrong. The stricter rule
        applies only to the pages item 6 newly reaches."""
        ours = dict(BROKEN, url="https://old-domain.example/")
        pages = [_page(HOME_URL, [ours]), _page(ABOUT_URL), _page(CONTACT_URL)]
        assert _entity_codes(pages) == ENTITY_CODES

    def test_a_lone_foreign_node_off_the_homepage_is_not_ours(self):
        """The same node on an inner page: there the lone-node shortcut does
        not apply, so the host it names is the whole answer."""
        theirs = dict(BROKEN, url="https://partner-a.org/", name="Partner A")
        pages = [_page(HOME_URL), _page(PARTNERS_URL, [theirs]), _page(ABOUT_URL)]
        assert _entity_codes(pages) == set()


# ---------------------------------------------------------------------------
# No regression in what the shipped check already caught.
# ---------------------------------------------------------------------------


class TestTheHomepageIsStillScannedForPlaceholders:
    def test_a_website_node_placeholder_fires_with_no_entity_node_present(self):
        """`_check_placeholder_values` deliberately reads ANY node carrying
        those fields, including WebSite — livingsystems.ca leaks "site logo"
        through WebSite.description, which is what search engines read for the
        site entity. A homepage with no Organization node at all must not lose
        that."""
        pages = [
            _page(HOME_URL, [{"@type": "WebSite", "url": HOME_URL,
                              "description": "site logo"}]),
            _page(ABOUT_URL), _page(CONTACT_URL),
        ]
        assert "ENTITY_VALUE_PLACEHOLDER" in _entity_codes(pages)

    def test_a_website_node_on_an_inner_page_is_not_scanned(self):
        """The homepage is scanned whatever it carries; an inner page earns its
        scan by carrying the site's own entity node. Without that rule every
        page's theme-injected WebSite node becomes a finding source, including
        on pages whose only other markup is a third party's."""
        pages = [
            _page(HOME_URL),
            _page(PARTNERS_URL, [{"@type": "WebSite", "url": PARTNERS_URL,
                                  "description": "site logo"}]),
            _page(ABOUT_URL),
        ]
        assert _entity_codes(pages) == set()


class TestASiteWithNoMarkupAtAllSaysNothingHere:
    def test_no_entity_findings_without_any_schema(self):
        pages = [_page(HOME_URL), _page(ABOUT_URL), _page(CONTACT_URL)]
        assert _entity_codes(pages) == set()


class TestEveryRowNamesWhereToLook:
    @pytest.mark.parametrize("code", sorted(ENTITY_CODES))
    def test_the_extras_carry_the_contributing_pages(self, code):
        pages = [_page(HOME_URL), _page(ABOUT_URL, [BROKEN]), _page(CONTACT_URL)]
        extra = _issue(pages, code).extra
        assert extra["pages"] == [ABOUT_URL], code
        assert extra["pages_total"] == 1, code


# ---------------------------------------------------------------------------
# A location stored and never rendered is no disclosure at all (P25). The
# evidence lines are built server-side, so this is where "which page do I
# edit?" is either answered or lost.
# ---------------------------------------------------------------------------


class TestTheOperatorIsToldWhereToEdit:
    @staticmethod
    def _lines(pages, code: str):
        from api.services.issue_evidence import evidence_summary

        lines, _total, _rows = evidence_summary(code, _issue(pages, code).extra)
        return lines

    def test_the_contributing_page_is_named_in_the_evidence(self):
        pages = [_page(HOME_URL), _page(ABOUT_URL, [BROKEN]), _page(CONTACT_URL)]
        lines = self._lines(pages, "ENTITY_NAP_INCOMPLETE")
        assert any("Found on" in line for line in lines), lines
        assert any(ABOUT_URL in line for line in lines), lines

    def test_a_field_row_says_which_page_it_came_from(self):
        about = dict(COMPLETE, description="site logo")
        contact = dict(COMPLETE, **{"@type": ["LocalBusiness"],
                                    "url": CONTACT_URL, "slogan": "tbd"})
        pages = [_page(HOME_URL, [COMPLETE]), _page(ABOUT_URL, [about]),
                 _page(CONTACT_URL, [contact])]
        lines = self._lines(pages, "ENTITY_VALUE_PLACEHOLDER")
        joined = "\n".join(lines)
        assert "on /about/" in joined, joined
        assert "on /contact/" in joined, joined

    def test_a_capped_page_list_says_how_many_it_dropped(self):
        """`pages_total` is not decoration: the evidence builder reads
        `<key>_total` as the declared total for `<key>`, so a node on 25 pages
        must store 20 and, with the row cap at 10, print ten and say the other
        fifteen exist rather than presenting the visible rows as the whole set
        (P2/P9). A count printed as a line of its own would be noise; a count
        driving the disclosure is the point."""
        pages = [_page(HOME_URL, [BROKEN])] + [
            _page(f"https://livingsystems.ca/p{n}/", [BROKEN]) for n in range(24)]
        issue = _issue(pages, "ENTITY_FIELD_EMPTY")
        assert issue.extra["pages_total"] == 25
        assert len(issue.extra["pages"]) == 20
        lines = self._lines(pages, "ENTITY_FIELD_EMPTY")
        assert any("and 15 more" in line for line in lines), lines
        assert not any(line.strip().startswith("Pages total") for line in lines), lines


# ---------------------------------------------------------------------------
# Self-review before the commit. Two cases the implementation reaches that no
# test above constructs: a page record with no URL, and a third party's
# placeholder on a page we do scan.
# ---------------------------------------------------------------------------


class TestAPageRecordWithNoUrl:
    def test_it_does_not_take_the_whole_site_pass_down_with_it(self):
        """`pages[0]` on an empty list raises, and `_check_entity_values` is
        the last call in `check_cross_page` with nothing between it and the
        caller — so an IndexError here loses every site-wide finding, which is
        the item 4.2 failure this module was rewritten to stop having."""
        broken_page = _page(HOME_URL, [BROKEN])
        object.__setattr__(broken_page, "url", "")
        pages = [broken_page, _page(ABOUT_URL), _page(CONTACT_URL)]
        issues = _issues(pages)
        assert {i.code for i in issues} & ENTITY_CODES == ENTITY_CODES
        assert all(i.page_url == HOME_URL for i in issues
                   if i.code in ENTITY_CODES), (
            "a row with nowhere to point must fall back to the start URL")


class TestAThirdPartysPlaceholderOnAPageWeScan:
    def test_it_is_reported_and_that_is_deliberate(self):
        """`_check_placeholder_values` reads every schema object on a page it
        scans, third-party nodes included, because a placeholder in the
        operator's own markup is theirs to fix whoever it describes — the same
        reason it reads `WebSite` nodes. Recorded as a decision rather than
        left to be discovered: the NAP and hours checks are the ones that ask
        whose node it is, since a missing address is the owner's to supply and
        nobody else can."""
        pages = [
            _page(HOME_URL),
            _page(PARTNERS_URL, [
                dict(COMPLETE, url=PARTNERS_URL),
                {"@type": "Organization", "name": "Partner A",
                 "url": "https://partner-a.org/", "description": "tbd"},
            ]),
            _page(ABOUT_URL),
        ]
        codes = _entity_codes(pages)
        assert codes == {"ENTITY_VALUE_PLACEHOLDER"}, codes
        issue = _issue(pages, "ENTITY_VALUE_PLACEHOLDER")
        assert any(f["value"] == "tbd" for f in issue.extra["fields"])
