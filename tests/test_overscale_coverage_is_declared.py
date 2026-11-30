"""Item 4.5 — an image whose display width nobody declared is not a well-sized image.

Spec:  the Phase 8 confirmed-leads spec (folded 2026-11-30) §6.5
       docs/functional-specification.md §4.39

IMG_OVERSCALED needs two numbers: the file's intrinsic width (measured by the
dimension pass) and the width the page declares for it. The second comes from
the ``width`` HTML attribute, which most modern markup does not carry — a
responsive theme sizes images in CSS, and ``width="100%"`` parses to None. For
every such image the check could not run, and produced exactly what a correctly
sized image produces: nothing.

    2000px file in a 400px column, width="100%"  ->  no finding
    400px file in a 400px column, width="400"    ->  no finding

The field was called ``rendered_width``, which is a claim a static crawler
cannot make: there is no layout engine here, so no rendered width exists to
read. It is now ``declared_width`` — what the HTML says — and the images it is
missing on get a per-page note saying the check did not run on them.

Deliberately NOT fixed by this item: no rendered width is computed. The crawler
cannot know one, and inventing one would be a worse defect than the silence.
"""
from __future__ import annotations

import pytest

from api.crawler.image_analyzer import _UNCHECKED_URL_SAMPLE, analyze_batch
from api.models.image import ImageInfo

PAGE = "https://example.com/gallery/"
OTHER = "https://example.com/about/"


def _img(url: str, *, page: str = PAGE, width: int | None = 2000,
         declared: int | None = None, **kw) -> ImageInfo:
    return ImageInfo(url=url, page_url=page, job_id="j1", width=width,
                     declared_width=declared, **kw)


def _codes(issues) -> list[str]:
    return [i.code for i in issues]


def _note(issues, page: str = PAGE):
    found = [i for i in issues
             if i.code == "IMG_OVERSCALE_UNCHECKED" and i.page_url == page]
    assert len(found) <= 1, f"more than one note for {page}"
    return found[0] if found else None


# ---------------------------------------------------------------------------
# Controls first: the check that CAN run must behave exactly as it did.
# ---------------------------------------------------------------------------


class TestTheCheckThatCanRunStillRuns:
    def test_a_declared_overscaled_image_is_still_flagged(self):
        _imgs, issues = analyze_batch([_img("https://example.com/big.jpg",
                                            width=2000, declared=400)],
                                      job_id="j1")
        assert "IMG_OVERSCALED" in _codes(issues)

    def test_a_declared_well_sized_image_is_still_clean(self):
        """Adversarial: the note must not fire on the case the check handles."""
        _imgs, issues = analyze_batch([_img("https://example.com/right.jpg",
                                            width=400, declared=400)],
                                      job_id="j1")
        assert "IMG_OVERSCALED" not in _codes(issues)
        assert _note(issues) is None

    def test_the_ratio_is_still_the_configured_one(self):
        imgs = [_img("https://example.com/x.jpg", width=600, declared=400)]
        strict = analyze_batch(imgs, config={"overscale_ratio": 1.2}, job_id="j1")[1]
        loose = analyze_batch(imgs, config={"overscale_ratio": 4.0}, job_id="j1")[1]
        assert "IMG_OVERSCALED" in _codes(strict)
        assert "IMG_OVERSCALED" not in _codes(loose)


# ---------------------------------------------------------------------------
# The defect.
# ---------------------------------------------------------------------------


class TestAnUncheckedImageIsNotAPassingImage:
    def test_a_measured_image_with_no_declared_width_is_reported(self):
        _imgs, issues = analyze_batch([_img("https://example.com/hero.jpg",
                                            width=2000, declared=None)],
                                      job_id="j1")
        assert _note(issues) is not None

    def test_a_width_of_100_percent_is_no_declared_width(self):
        """The real-world case: `width="100%"` parses to None, which read as
        "correctly sized" for every responsive theme on the internet."""
        _imgs, issues = analyze_batch([_img("https://example.com/resp.jpg",
                                            width=3000, declared=None)],
                                      job_id="j1")
        note = _note(issues)
        assert note is not None and note.extra["images_unchecked"] == 1

    def test_the_note_names_the_images_it_covers(self):
        urls = [f"https://example.com/p{n}.jpg" for n in range(3)]
        _imgs, issues = analyze_batch([_img(u) for u in urls], job_id="j1")
        note = _note(issues)
        assert sorted(note.extra["image_urls"]) == sorted(urls)
        assert note.extra["images_unchecked"] == 3

    def test_the_note_costs_the_site_nothing(self):
        from api.crawler.checkers.registry import _ISSUE_SCORING
        assert _ISSUE_SCORING["IMG_OVERSCALE_UNCHECKED"][0] == 0


class TestOnePerPageNotOnePerImage:
    def test_forty_unchecked_images_are_one_row_not_forty(self):
        """On a photo-heavy site the per-image form would bury the dashboard in
        impact-0 rows. The reader's question is whether THIS PAGE's image
        sizing was checked."""
        imgs = [_img(f"https://example.com/p{n}.jpg") for n in range(40)]
        _out, issues = analyze_batch(imgs, job_id="j1")
        assert _codes(issues).count("IMG_OVERSCALE_UNCHECKED") == 1

    def test_the_true_total_survives_the_url_cap(self):
        """The sample is bounded; the count must not be. A reader who sees ten
        URLs and the number 10 would conclude ten images, not forty."""
        imgs = [_img(f"https://example.com/p{n}.jpg") for n in range(40)]
        note = _note(analyze_batch(imgs, job_id="j1")[1])
        assert len(note.extra["image_urls"]) == _UNCHECKED_URL_SAMPLE
        assert note.extra["images_unchecked"] == 40
        assert note.extra["sample_of"] == 40

    def test_two_pages_get_their_own_notes(self):
        imgs = [_img("https://example.com/a.jpg", page=PAGE),
                _img("https://example.com/b.jpg", page=OTHER)]
        _out, issues = analyze_batch(imgs, job_id="j1")
        assert _note(issues, PAGE) is not None
        assert _note(issues, OTHER) is not None

    def test_a_page_with_every_width_declared_gets_no_note(self):
        imgs = [_img("https://example.com/a.jpg", page=PAGE, declared=400),
                _img("https://example.com/b.jpg", page=OTHER, declared=None)]
        _out, issues = analyze_batch(imgs, job_id="j1")
        assert _note(issues, PAGE) is None
        assert _note(issues, OTHER) is not None


class TestOneGapIsNotReportedTwice:
    def test_an_unmeasured_image_is_not_counted_here(self):
        """An image whose intrinsic width was never measured is already
        disclosed by images_measured / images_measurable on the job record.
        Counting it here as well would report one gap in two places and make
        the numbers disagree."""
        _imgs, issues = analyze_batch([_img("https://example.com/unmeasured.jpg",
                                            width=None, declared=None)],
                                      job_id="j1")
        assert _note(issues) is None

    def test_a_page_with_no_url_is_skipped(self):
        """An issue has to hang somewhere a reader can click. A note anchored
        on "" would render as a finding about a page that does not exist."""
        _imgs, issues = analyze_batch([_img("https://example.com/x.jpg", page="")],
                                      job_id="j1")
        assert "IMG_OVERSCALE_UNCHECKED" not in _codes(issues)


# ---------------------------------------------------------------------------
# The rename itself.
# ---------------------------------------------------------------------------


class TestTheFieldSaysWhatItIs:
    def test_the_model_has_no_rendered_width(self):
        """A static crawler has no layout engine, so `rendered_width` was a
        claim it could not make. The name is the fix (P12)."""
        assert not hasattr(ImageInfo(url="u", page_url="p", job_id="j"),
                           "rendered_width")
        assert not hasattr(ImageInfo(url="u", page_url="p", job_id="j"),
                           "rendered_height")

    def test_no_declared_width_is_not_evidence_of_correct_sizing(self):
        """The property's own answer for an unknown display width is False,
        which is what a correctly sized image also returns. That is why the
        note exists: False here means "not evaluated", not "fine"."""
        img = _img("https://example.com/x.jpg", width=4000, declared=None)
        assert img.is_overscaled is False

    @pytest.mark.parametrize("declared", [0, None])
    def test_a_useless_declared_width_cannot_produce_a_verdict(self, declared):
        img = _img("https://example.com/x.jpg", width=4000, declared=declared)
        assert img.is_overscaled is False
