"""Item 3 — the template is not the page.

Spec:  the Phase 8 confirmed-leads spec (folded 2026-11-30) §5
       docs/functional-specification.md §4.41

`parse_page` had no single notion of "the main content". Three helpers deleted
chrome by MUTATING the shared soup partway through the one
``ParsedPage(...)`` expression, one word counter excluded chrome by tag name
only, and two extractors ignored chrome entirely. Four checks therefore
disagreed about the same page, and the four symptoms below are four faces of
that one gap.

Every test here runs through ``parse_page``. That is deliberate and it is the
point: every one of these four defects shipped under a suite that tested the
private helpers directly, on a fresh soup, one at a time. A helper tested
alone cannot show you that the helper three arguments earlier already deleted
half the document.
"""
from __future__ import annotations

import pytest

from api.crawler.fetcher import FetchResult
from api.crawler.issue_checker import check_page
from api.crawler.parser import parse_page

URL = "https://example.com/fees/"
BASE = "https://example.com/"


def _fetch(html: str, url: str = URL) -> FetchResult:
    return FetchResult(
        url=url, final_url=url, status_code=200,
        headers={"content-type": "text/html; charset=utf-8"},
        html=html, content=html.encode("utf-8"),
        content_type="text/html",
    )


def _parse(html: str, url: str = URL):
    return parse_page(_fetch(html, url), BASE)


def _codes(html: str, url: str = URL) -> list[str]:
    page = _parse(html, url)
    return [i.code for i in check_page(page)]


def _doc(body: str, *, head: str = "") -> str:
    """A page that satisfies the metadata checks, so the codes under test are
    the only ones that move."""
    return (
        "<!DOCTYPE html><html lang='en'><head>"
        "<title>Our Fees And What They Cover</title>"
        "<meta name='description' content='A description comfortably long "
        "enough to satisfy the metadata length checks without any trouble.'>"
        f"<link rel='canonical' href='{URL}'>{head}"
        f"</head><body>{body}</body></html>"
    )


# ===========================================================================
# §5.1 — decompose() mutated the live soup mid-construction
# ===========================================================================

_H1 = "Family Counselling Services"
_INTRO = (
    "<p>We welcome you warmly and offer a great many excellent options for "
    "every person who gets in touch with us today about anything at all.</p>"
    "<h2>Getting Started</h2><p>Reach out whenever you are ready.</p>"
)


class TestTheH1IsFoundWhereverItSits:
    """The acceptance criterion: H1 in `<header>` yields the same
    `query_coverage_weak` as H1 in `<main>`.

    Proven asymmetry before the fix, on the identical page:

        H1 in <main>   (control)  query_coverage_weak=True
        H1 in <header>            query_coverage_weak=False

    `h1_tags` stayed correct in both because `_extract_h1s` runs BEFORE the
    mutation and the check runs after. That asymmetry was the signature.
    """

    def test_h1_in_header_matches_h1_in_main(self):
        in_main = _parse(_doc(f"<main><h1>{_H1}</h1>{_INTRO}</main>"))
        in_header = _parse(_doc(f"<header><h1>{_H1}</h1></header><main>{_INTRO}</main>"))
        assert in_header.query_coverage_weak == in_main.query_coverage_weak

    def test_and_the_shared_verdict_is_the_right_one(self):
        """Guards the guard: two Falses would also be 'the same'. The H1 here
        names counselling services and the intro talks about nothing of the
        kind, so the honest answer is True in both placements."""
        in_main = _parse(_doc(f"<main><h1>{_H1}</h1>{_INTRO}</main>"))
        assert in_main.query_coverage_weak is True

    def test_h1_tags_was_never_the_broken_half(self):
        page = _parse(_doc(f"<header><h1>{_H1}</h1></header><main>{_INTRO}</main>"))
        assert page.h1_tags == [_H1]


class TestChromeContentSurvivesTheParse:
    """Collateral of §5.1: `blockquote_count` and `faq_blocks` are read AFTER
    the mutation, so they lost chrome content to an exclusion that was never
    designed for them.
    """

    def test_a_footer_blockquote_is_still_counted(self):
        page = _parse(_doc(
            "<main><h1>Fees</h1><p>Body text here.</p></main>"
            "<footer><blockquote>A testimonial.</blockquote></footer>"))
        assert page.blockquote_count == 1

    def test_a_footer_faq_keeps_its_questions(self):
        page = _parse(_doc(
            "<main><h1>Fees</h1><p>Body text here.</p></main>"
            "<footer><h3>FAQ</h3>"
            "<h4>What are your hours?</h4><p>Nine to five.</p>"
            "<h4>Where are you located?</h4><p>Downtown.</p>"
            "<h4>How do I book?</h4><p>Call us.</p>"
            "</footer>"))
        assert len(page.faq_blocks or []) >= 3

    def test_parsing_is_idempotent(self):
        """A mutating parse gives a different answer the second time only if
        the soup is reused; it is not. This pins the non-mutation itself:
        every field below is read after the old decompose sites."""
        html = _doc(f"<header><h1>{_H1}</h1></header><main>{_INTRO}</main>"
                    "<footer><blockquote>Quote.</blockquote></footer>")
        a, b = _parse(html), _parse(html)
        for field in ("word_count", "query_coverage_weak", "blockquote_count",
                      "cross_reference_count", "first_200_words"):
            assert getattr(a, field) == getattr(b, field), field


# ===========================================================================
# §5.2 — headings_outline included nav and footer headings
# ===========================================================================

_BODY_NO_QUESTIONS = (
    "<main><h1>Our Fees</h1>"
    "<h2>Session Rates</h2><p>Sessions are ninety dollars.</p>"
    "<h2>Sliding Scale</h2><p>We reserve spaces at reduced rates.</p>"
    "</main>"
)


class TestAFooterFaqWidgetIsNotThisPagesFaq:
    """Proven false positive: footer `<h3>FAQ</h3>` with no questions on the
    page fired FAQ_SCHEMA_MISSING.
    """

    def test_a_footer_faq_heading_alone_does_not_fire(self):
        codes = _codes(_doc(_BODY_NO_QUESTIONS + "<footer><h3>FAQ</h3></footer>"))
        assert "FAQ_SCHEMA_MISSING" not in codes

    def test_the_control_still_fires_in_the_content(self):
        """Adversarial: the fix must not silence a real FAQ section."""
        codes = _codes(_doc(
            "<main><h1>Our Fees</h1><h3>FAQ</h3>"
            "<p>Answers below.</p></main>"))
        assert "FAQ_SCHEMA_MISSING" in codes

    def test_a_real_footer_faq_reports_heading_and_questions_together(self):
        """The acceptance criterion: both, or neither. The compound defect
        reported "FAQ section with no FAQPage schema, question_count: 0" — a
        finding invented out of content that existed, because the heading was
        collected before the decompose and the questions after it.

        A footer FAQ with three real questions now fires on the question
        count, and the count it reports is the true one.
        """
        page = _parse(_doc(
            _BODY_NO_QUESTIONS +
            "<footer><h3>Frequently Asked Questions</h3>"
            "<h4>What are your hours?</h4><p>Nine to five.</p>"
            "<h4>Where are you located?</h4><p>Downtown.</p>"
            "<h4>How do I book?</h4><p>Call us.</p></footer>"))
        issues = [i for i in check_page(page) if i.code == "FAQ_SCHEMA_MISSING"]
        assert issues, "a real footer FAQ with no schema should still be reported"
        assert issues[0].extra["question_count"] >= 3


class TestANavHeadingDoesNotSatisfyAContentCheck:
    """Proven false negative, narrower than first reported: suppression needs
    the chrome heading to contain an interrogative word, so `<h2>Menu</h2>`
    always fired and `<h2>How can we help?</h2>` did not. Common as a footer
    widget title, so the effect is real.
    """

    _PLAIN = ("<main><h1>Our Fees</h1>"
              "<h2>Session Rates</h2><p>Ninety dollars per session.</p>"
              "</main>")

    def test_an_interrogative_nav_h2_no_longer_suppresses(self):
        codes = _codes(_doc(
            "<nav><h2>How can we help?</h2></nav>" + self._PLAIN))
        assert "CONVERSATIONAL_H2_MISSING" in codes

    def test_the_control_was_never_broken(self):
        codes = _codes(_doc("<nav><h2>Menu</h2></nav>" + self._PLAIN))
        assert "CONVERSATIONAL_H2_MISSING" in codes

    def test_a_real_interrogative_h2_still_suppresses(self):
        """Adversarial: the fix must not start firing on pages that do the
        right thing."""
        codes = _codes(_doc(
            "<main><h1>Our Fees</h1>"
            "<h2>What does a session cost?</h2><p>Ninety dollars.</p>"
            "</main>"))
        assert "CONVERSATIONAL_H2_MISSING" not in codes


class TestTheOutlineStillCarriesEveryHeading:
    """The control the spec asks for: a real nav heading is still AVAILABLE to
    checks that want it. The fix is a flag, not a deletion — an SEO audit of
    heading structure legitimately sees the whole document.
    """

    def test_chrome_headings_are_present_and_flagged(self):
        page = _parse(_doc(
            "<nav><h2>Main Menu</h2></nav>"
            "<main><h1>Our Fees</h1><h2>Rates</h2></main>"
            "<footer><h3>Contact</h3></footer>"))
        by_text = {h["text"]: h for h in page.headings_outline}
        assert set(by_text) == {"Main Menu", "Our Fees", "Rates", "Contact"}
        assert by_text["Main Menu"]["chrome"] is True
        assert by_text["Contact"]["chrome"] is True
        assert by_text["Our Fees"]["chrome"] is False
        assert by_text["Rates"]["chrome"] is False

    def test_a_heading_nested_deep_inside_chrome_is_still_chrome(self):
        page = _parse(_doc(
            "<footer><div class='widgets'><section><h3>Newsletter</h3>"
            "</section></div></footer><main><h1>Fees</h1></main>"))
        entry = next(h for h in page.headings_outline if h["text"] == "Newsletter")
        assert entry["chrome"] is True

    def test_a_div_named_footer_is_not_a_footer(self):
        """Adversarial: the scope is the element tree, not class names. A
        theme that wraps real content in <div class="footer-cta"> keeps it."""
        page = _parse(_doc(
            "<main><h1>Fees</h1><div class='footer-cta'><h2>Book Now</h2>"
            "</div></main>"))
        entry = next(h for h in page.headings_outline if h["text"] == "Book Now")
        assert entry["chrome"] is False

    def test_consumers_survive_an_entry_with_no_chrome_key(self):
        """Rows stored before this change, and the hand-built fixtures across
        the suite, carry no `chrome` key. A consumer doing `h["chrome"]`
        would KeyError on every one of them."""
        page = _parse(_doc(_BODY_NO_QUESTIONS))
        page.headings_outline = [{"level": 2, "text": "Session Rates"},
                                 {"level": 2}]
        check_page(page)  # must not raise


class TestAnArticlesOwnHeaderIsNotSiteChrome:
    """Found by self-review before this shipped, not by the spec.

    HTML5 scopes ``<header>`` and ``<footer>`` to their nearest sectioning
    ancestor, and ``<article><header><h1>Post Title</h1></header>`` is what
    WordPress emits for every post on the site. A blanket "is there a header
    ancestor?" test would therefore have deleted each post's own title block,
    byline and date from the word count and flagged its H1 as furniture — a
    false positive on the commonest markup on the web, introduced by the fix
    for the opposite problem.
    """

    _POST = (
        "<header><nav><a href='https://example.com/'>Home</a></nav></header>"
        "<main><article>"
        "<header><h1>Why We Changed Our Fees</h1>"
        "<p class='byline'>By the clinical team</p></header>"
        "<div class='entry-content'><h2>The short version</h2>"
        "<p>" + " ".join(["word"] * 100) + "</p></div>"
        "<footer class='entry-footer'><p>Filed under fees</p></footer>"
        "</article></main>"
        "<footer><p>Copyright notice and four hundred footer words.</p></footer>")

    def test_the_posts_own_h1_is_not_chrome(self):
        page = _parse(_doc(self._POST))
        entry = next(h for h in page.headings_outline
                     if h["text"] == "Why We Changed Our Fees")
        assert entry["chrome"] is False

    def test_the_site_header_still_is_chrome(self):
        """The control: the same tag name, one level up, with no sectioning
        element owning it."""
        page = _parse(_doc(self._POST))
        nav_link = next(l for l in page.links
                        if l.url == "https://example.com/")
        assert nav_link.in_chrome is True

    def test_the_posts_title_and_byline_are_counted(self):
        page = _parse(_doc(self._POST))
        # "Why We Changed Our Fees" (5) + "By the clinical team" (4)
        # + "The short version" (3) + 100 + "Filed under fees" (3) = 115
        assert page.word_count == 115

    def test_the_site_footer_is_still_excluded(self):
        with_site_footer = _parse(_doc(self._POST)).word_count
        without = _parse(_doc(
            self._POST.replace(
                "<footer><p>Copyright notice and four hundred footer words."
                "</p></footer>", ""))).word_count
        assert with_site_footer == without

    def test_a_section_scoped_header_is_content_too(self):
        page = _parse(_doc(
            "<main><section><header><h2>What does it cost?</h2></header>"
            "<p>Ninety dollars.</p></section></main>"))
        entry = next(h for h in page.headings_outline
                     if h["text"] == "What does it cost?")
        assert entry["chrome"] is False

    def test_an_article_inside_the_site_footer_is_still_footer(self):
        """Adversarial, the other way: scoping must not become an escape
        hatch. A footer widget wrapped in <article> is still in the footer."""
        page = _parse(_doc(
            "<main><h1>Fees</h1></main>"
            "<footer><article><header><h3>Latest post</h3></header>"
            "<p>Teaser text.</p></article></footer>"))
        entry = next(h for h in page.headings_outline
                     if h["text"] == "Latest post")
        assert entry["chrome"] is True

    def test_an_in_article_nav_is_chrome(self):
        """A table of contents is navigation wherever it sits."""
        page = _parse(_doc(
            "<main><article><h1>Fees</h1>"
            "<nav><h2>On this page</h2></nav>"
            "<p>Body text.</p></article></main>"))
        entry = next(h for h in page.headings_outline
                     if h["text"] == "On this page")
        assert entry["chrome"] is True


# ===========================================================================
# §5.3 — word count inflated by chrome, hidden elements and form options
# ===========================================================================

_FEES_CONTENT = "<main><h1>Our Fees</h1><p>" + " ".join(["word"] * 150) + "</p></main>"

_COOKIE_BANNER = (
    "<div style='display:none'><p>" + " ".join(["cookie"] * 60) + "</p></div>")
_MOBILE_MENU = (
    "<div aria-hidden='true'><p>" + " ".join(["menu"] * 60) + "</p></div>")
_NOSCRIPT = "<noscript><p>" + " ".join(["enable"] * 50) + "</p></noscript>"
_COUNTRIES = ("<select name='country'>"
              + "".join(f"<option>Country{n}</option>" for n in range(34))
              + "</select>")


class TestTheWordCountIsTheContentsWordCount:
    """Measured: a 152-word fees page carrying a display:none cookie banner,
    an aria-hidden mobile menu, a noscript block and a 34-option country
    select reported 455 words — 3.0x. THIN_CONTENT (`0 < wc < 300`) was
    therefore SUPPRESSED on a genuinely thin page, and eleven word-count
    gates fired against text that is not content.
    """

    def test_the_clean_page_reports_its_real_count(self):
        assert _parse(_doc(_FEES_CONTENT)).word_count == 152

    def test_the_same_page_with_chrome_reports_the_same_count(self):
        """The acceptance criterion: the 152-word page reports 152."""
        page = _parse(_doc(
            _FEES_CONTENT + _COOKIE_BANNER + _MOBILE_MENU + _NOSCRIPT + _COUNTRIES))
        assert page.word_count == 152

    @pytest.mark.parametrize("noise,name", [
        (_COOKIE_BANNER, "display:none"),
        (_MOBILE_MENU, "aria-hidden"),
        (_NOSCRIPT, "noscript"),
        (_COUNTRIES, "select options"),
    ])
    def test_each_kind_of_noise_alone(self, noise, name):
        assert _parse(_doc(_FEES_CONTENT + noise)).word_count == 152, name

    def test_visibility_hidden_counts_as_hidden(self):
        page = _parse(_doc(
            _FEES_CONTENT +
            "<div style='visibility:hidden'><p>" + " ".join(["x"] * 40) +
            "</p></div>"))
        assert page.word_count == 152

    def test_the_hidden_attribute_counts_as_hidden(self):
        page = _parse(_doc(
            _FEES_CONTENT + "<div hidden><p>" + " ".join(["x"] * 40) + "</p></div>"))
        assert page.word_count == 152

    def test_the_tag_name_set_still_works(self):
        """The control from the measurement: the identical menu wrapped in
        <nav> was already excluded, which is how we knew the tag-name set was
        not the broken part."""
        page = _parse(_doc(
            _FEES_CONTENT + "<nav><p>" + " ".join(["menu"] * 60) + "</p></nav>"))
        assert page.word_count == 152


class TestTheCountIsNotSimplyLowered:
    """Adversarial, in the direction the fix could overshoot. Subtracting too
    much is the same defect pointing the other way: a substantial page read as
    thin would put THIN_CONTENT on 300-word pages that are fine.
    """

    def test_a_genuinely_substantial_page_is_not_thinned(self):
        page = _parse(_doc(
            "<main><h1>Our Fees</h1><p>" + " ".join(["word"] * 450) +
            "</p></main>"))
        assert page.word_count == 452

    def test_a_decorative_icon_does_not_cost_its_paragraph(self):
        """`aria-hidden` on a decorative span inside a sentence is the single
        commonest use of the attribute on the web. Dropping the paragraph
        with it would silently delete real content."""
        page = _parse(_doc(
            "<main><h1>Our Fees</h1>"
            "<p>Call <span aria-hidden='true'>&#9742;</span> us today</p></main>"))
        assert page.word_count == 5  # "Our Fees" + "Call us today"

    def test_a_select_label_is_content_but_its_options_are_not(self):
        page = _parse(_doc(
            "<main><h1>Fees</h1><label>Choose your country</label>"
            + _COUNTRIES + "</main>"))
        assert page.word_count == 4


class TestThinContentIsNoLongerSuppressed:
    """The consequence the dashboard shows. This is the whole of §5.3 in one
    assertion: the reader is told their fees page is thin, which it is.
    """

    def test_the_inflated_page_is_now_reported_thin(self):
        codes = _codes(_doc(
            _FEES_CONTENT + _COOKIE_BANNER + _MOBILE_MENU + _NOSCRIPT + _COUNTRIES))
        assert "THIN_CONTENT" in codes

    def test_a_substantial_page_is_still_not_thin(self):
        codes = _codes(_doc(
            "<main><h1>Our Fees</h1><p>" + " ".join(["word"] * 450) +
            "</p></main>"))
        assert "THIN_CONTENT" not in codes


class TestAPageWhoseEveryWordIsChrome:
    """Not in the spec; created by the fix. A template that puts all its text
    inside nav/header/footer/aside would score zero content words, and zero
    silences eleven word-count gates while THIN_CONTENT's own `0 < wc` guard
    suppresses the twelfth. Silence across a dozen checks is the failure this
    phase exists to remove, so the page is counted with its chrome and the
    shortfall is logged.
    """

    _ALL_CHROME = _doc(
        "<header><h1>Our Fees</h1></header>"
        "<footer><p>" + " ".join(["word"] * 150) + "</p></footer>")

    def test_it_is_not_reported_as_zero_words(self):
        assert _parse(self._ALL_CHROME).word_count > 0

    def test_the_intro_text_agrees_with_the_count(self):
        """One definition per page. A fallback that moved only the word count
        would put the defect back in a new place: 152 words counted and no
        intro text to show for them."""
        page = _parse(self._ALL_CHROME)
        assert page.first_200_words
        assert len(page.first_200_words.split()) == page.word_count

    def test_a_page_with_content_does_not_take_the_fallback(self):
        """Adversarial: if the fallback triggered on ordinary pages it would
        undo §5.3 entirely. The fees page has content outside its chrome, so
        it must never reach it."""
        page = _parse(_doc(_FEES_CONTENT + _COOKIE_BANNER + _COUNTRIES))
        assert page.word_count == 152


def test_the_all_chrome_fallback_says_so_in_the_log(caplog):
    import logging
    html = _doc("<header><h1>Fees</h1></header>"
                "<footer><p>" + " ".join(["word"] * 150) + "</p></footer>")
    with caplog.at_level(logging.INFO, logger="api.crawler.parser"):
        _parse(html)
    records = [r for r in caplog.records if r.message == "content_scope_empty"]
    assert records, "a page counted with its chrome left no trace"
    assert records[-1].content_words == 0
    assert records[-1].words_including_chrome > 0


def test_an_ordinary_page_logs_no_fallback(caplog):
    import logging
    with caplog.at_level(logging.INFO, logger="api.crawler.parser"):
        _parse(_doc(_FEES_CONTENT))
    assert not [r for r in caplog.records if r.message == "content_scope_empty"]


# ===========================================================================
# §5.4 — footer links defeated two checks
# ===========================================================================

# EXTERNAL_CITATIONS_LOW is gated on `word_count >= 500`, so the fixture has
# to clear that bar for any of these assertions to mean anything — and it has
# to clear it on the CONTENT count, which item 3 just made smaller.
_SUBSTANTIAL = ("<main><h1>Our Approach</h1>"
                "<h2>What we do</h2><p>" + " ".join(["word"] * 520) +
                "</p></main>")
_SOCIAL_FOOTER = (
    "<footer>"
    "<a href='https://facebook.com/us'>Facebook</a>"
    "<a href='https://instagram.com/us'>Instagram</a>"
    "<a href='https://twitter.com/us'>Twitter</a>"
    "<a href='https://linkedin.com/company/us'>LinkedIn</a>"
    "</footer>")


class TestFooterIconsAreNotCitations:
    """Proven: the threshold is `ext_links == 0`, so ONE external link
    anywhere suppressed the code.

        WP page WITH footer Facebook link -> EXTERNAL_CITATIONS_LOW absent
        same page, link removed (control) -> EXTERNAL_CITATIONS_LOW present

    On a normal nonprofit WordPress site the code could not fire anywhere,
    while the dashboard's help text promised "its body text contains no links
    to sources outside your own domain".
    """

    def test_the_code_fires_when_the_only_external_links_are_in_the_footer(self):
        """The acceptance criterion."""
        codes = _codes(_doc(_SUBSTANTIAL + _SOCIAL_FOOTER))
        assert "EXTERNAL_CITATIONS_LOW" in codes

    def test_the_control_with_no_external_links_at_all(self):
        codes = _codes(_doc(_SUBSTANTIAL))
        assert "EXTERNAL_CITATIONS_LOW" in codes

    def test_a_page_with_genuine_body_citations_still_suppresses(self):
        """Adversarial, and the control the spec asks for. A page that cites
        its sources must not be told it has no citations."""
        codes = _codes(_doc(
            "<main><h1>Our Approach</h1><h2>What we do</h2>"
            "<p>Research from <a href='https://nih.gov/study'>the NIH</a> and "
            "<a href='https://who.int/report'>the WHO</a> informs this. "
            + " ".join(["word"] * 400) + "</p></main>" + _SOCIAL_FOOTER))
        assert "EXTERNAL_CITATIONS_LOW" not in codes

    def test_nav_links_are_chrome_too(self):
        codes = _codes(_doc(
            "<nav><a href='https://partner.org/'>Our partner</a></nav>"
            + _SUBSTANTIAL))
        assert "EXTERNAL_CITATIONS_LOW" in codes


class TestTheOrphanClaimThresholdIsNotInflated:
    """`ORPHAN_CLAIM_TECHNICAL` is graded — `max(0, len(claims) - ext_links)`
    — so a four-icon footer raised the effective threshold from 3 orphan
    claims to 7.
    """

    # ORPHAN_CLAIM_TECHNICAL needs a technical page (a /guide/ URL will do),
    # 300+ content words, and its claims inside `first_200_words`.
    _GUIDE = "https://example.com/guide/our-approach/"
    _CLAIMS = ("<p>Our method reduces waiting times for every new client. "
               "It improves outcomes across the whole first year of work. "
               "The approach supports families who come to us in crisis. "
               "Group work enables members to practise between sessions.</p>")

    def test_four_footer_icons_no_longer_pay_for_four_claims(self):
        """Before: orphan_count = max(0, 4 claims - 4 footer links) = 0, so a
        page making four unsourced claims was clean. The four icons are on
        every page of the site, so the code could not fire anywhere."""
        body = ("<main><h1>Our Approach</h1><h2>Results</h2>" + self._CLAIMS
                + "<p>" + " ".join(["word"] * 320) + "</p></main>")
        assert "ORPHAN_CLAIM_TECHNICAL" in _codes(
            _doc(body + _SOCIAL_FOOTER), self._GUIDE)

    def test_the_footer_made_the_difference(self):
        """Guards the guard: without this, the test above could be passing
        because the fixture never had enough claims to be suppressed."""
        body = ("<main><h1>Our Approach</h1><h2>Results</h2>" + self._CLAIMS
                + "<p>" + " ".join(["word"] * 320) + "</p></main>")
        assert "ORPHAN_CLAIM_TECHNICAL" in _codes(_doc(body), self._GUIDE)

    def test_real_body_citations_still_pay_for_claims(self):
        """Adversarial: a page that sources its claims in the body must still
        be credited for them."""
        body = ("<main><h1>Our Approach</h1><h2>Results</h2>"
                "<p>Our method reduces waiting times, per "
                "<a href='https://nih.gov/a'>the NIH</a>, "
                "<a href='https://who.int/b'>the WHO</a>, "
                "<a href='https://cochrane.org/c'>Cochrane</a> and "
                "<a href='https://bmj.com/d'>the BMJ</a>.</p>"
                + self._CLAIMS
                + "<p>" + " ".join(["word"] * 320) + "</p></main>")
        assert "ORPHAN_CLAIM_TECHNICAL" not in _codes(_doc(body), self._GUIDE)


class TestTheLinkFlagItself:
    def test_every_link_says_where_it_came_from(self):
        page = _parse(_doc(
            "<main><h1>Fees</h1>"
            "<a href='https://nih.gov/study'>a study</a></main>"
            + _SOCIAL_FOOTER))
        by_url = {l.url: l for l in page.links}
        assert by_url["https://nih.gov/study"].in_chrome is False
        assert by_url["https://facebook.com/us"].in_chrome is True

    def test_the_field_is_defaulted(self):
        """`ParsedLink("url", "text", False)` is constructed positionally in
        the suite; an undefaulted field would break every one of those."""
        from api.crawler.parser import ParsedLink
        assert ParsedLink("https://x.test/", "x", False).in_chrome is False

    def test_a_link_object_without_the_flag_is_treated_as_content(self):
        """Absent must mean "not chrome" — the pre-item-3 behaviour — rather
        than an AttributeError. Anything that reaches this counter without a
        scope keeps counting, which is the safe direction: it can only fail
        to fire the code, never fire it wrongly."""
        from types import SimpleNamespace

        from api.crawler.checkers.ai_readiness import _count_external_body_links
        link = SimpleNamespace(url="https://nih.gov/study", text="a study",
                               is_internal=False)
        assert not hasattr(link, "in_chrome")
        assert _count_external_body_links([link], URL) == 1

    def test_the_frontier_still_sees_chrome_links(self):
        """The control: nav links are how a crawler finds the rest of the
        site. Flagging them must not remove them from `page.links`."""
        page = _parse(_doc(
            "<nav><a href='https://example.com/about/'>About</a></nav>"
            "<main><h1>Fees</h1></main>"))
        assert any(l.url == "https://example.com/about/" and l.is_internal
                   for l in page.links)


# ---------------------------------------------------------------------------
# Carried from the item 3 QA gate (2026-11-30). The gate declared
# `parser.py:464` consistent with `page.word_count` under Q3 and Q4. True
# before the all-chrome fallback, false after it: the extractability check ran
# before the content scope existed, so on a page whose every word is chrome it
# was handed 0 while the page went on to report the wider count. A page could
# therefore report 92 words and "content is not in text form" together — a
# finding resting on a number the page does not report, which is the defect
# class item 3 exists to remove.
# ---------------------------------------------------------------------------


class TestEveryConsumerReadsTheSameWordCount:
    @staticmethod
    def _chrome_only(words: int) -> str:
        filler = " ".join(["community"] * words)
        return (f"<header><h1>Our Clinic</h1></header>"
                f"<footer><p>{filler}</p>"
                f"<img src='/x.jpg' alt='clinic'></footer>")

    def test_a_chrome_only_page_is_not_called_media_dominated(self):
        """92 words is well clear of the 50-word media gate. The page may be
        all template, and the fallback says so in the log, but it must not
        report a word count and a finding that contradict it."""
        page = _parse(_doc(self._chrome_only(90)))
        assert page.word_count > 50
        assert page.content_not_in_text_reason is None, (
            f"reported {page.word_count} words and "
            f"{page.content_not_in_text_reason!r} in the same breath")

    def test_a_genuinely_media_dominated_page_still_says_so(self):
        """The control. Narrowing the count must not silence the check it
        feeds: a page with a real body of eight words and an image is media
        dominated, and the fallback never fires because it has content."""
        page = _parse(_doc("<main><h1>Gallery</h1><p>Eight words of body text "
                           "live here</p><img src='/x.jpg' alt='g'></main>"))
        assert 0 < page.word_count < 50
        assert page.content_not_in_text_reason == "media_dominated"

    def test_the_embed_gate_reads_the_same_number_too(self):
        """`answer_in_embed` gates at 100 words on the same value."""
        body = self._chrome_only(140).replace(
            "<img src='/x.jpg' alt='clinic'>", "<iframe src='/v'></iframe>")
        page = _parse(_doc(body))
        assert page.word_count > 100
        assert page.content_not_in_text_reason is None

    def test_an_ordinary_page_is_unaffected(self):
        """Guards the guard: the fix must change only the fallback case."""
        page = _parse(_doc("<header><h1>Clinic</h1></header><main><p>"
                           + " ".join(["word"] * 60)
                           + "</p><img src='/x.jpg' alt='c'></main>"))
        assert page.word_count == 60
        assert page.content_not_in_text_reason is None
