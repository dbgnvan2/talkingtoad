"""
ImageInfo data model for the Image Intelligence Engine (v1.9image).

Represents a single image discovered during a crawl, with metadata
for accessibility, performance, and semantic analysis.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass
class ImageInfo:
    """Data model for a crawled image with full analysis metadata."""

    # ── Core identifiers ────────────────────────────────────────────────────
    url: str  # Fully resolved image URL
    page_url: str  # Page where the image was found
    job_id: str  # Parent crawl job

    # ── HTML-level metadata (from parser) ───────────────────────────────────
    alt: str | None = None  # alt attribute (None = missing, "" = empty/decorative)
    title: str | None = None  # title attribute
    caption: str | None = None  # WordPress caption (fetched from WP Media Library)
    description: str | None = None  # WordPress description (fetched from WP Media Library)
    filename: str = ""  # Extracted from URL path
    # Item 4.5 (2026-11-29) — named `rendered_width` / `rendered_height` until
    # now, which claimed a layout measurement. It is only the `width` / `height`
    # HTML ATTRIBUTE, absent on most modern markup (responsive themes size
    # images in CSS, and `width="100%"` parses to None). A static crawler has no
    # layout engine, so the displayed width is NOT knowable here — hence the
    # honest name. None means "the page declared no display width", which is
    # why IMG_OVERSCALED cannot be evaluated for that image; it is NOT evidence
    # that the image is correctly sized (P31).
    # Spec:  docs/functional-specification.md §4.39
    # Tests: tests/test_overscale_coverage_is_declared.py
    declared_width: int | None = None  # from the width HTML attribute
    declared_height: int | None = None  # from the height HTML attribute
    is_lazy_loaded: bool = False  # loading="lazy"
    has_srcset: bool = False  # srcset attribute present
    srcset_candidates: list[str] = field(default_factory=list)  # URLs from srcset
    is_decorative: bool = False  # Detected as decorative (role=presentation, aria-hidden, etc.)
    surrounding_text: str = ""  # Text context around the image (±200 chars)

    # ── Fetched metadata (from GET request) ─────────────────────────────────
    format: str = "unknown"  # jpeg, png, webp, avif, svg, gif, unknown
    width: int | None = None  # Intrinsic width (from Pillow)
    height: int | None = None  # Intrinsic height (from Pillow)
    file_size_bytes: int | None = None  # Actual file size
    load_time_ms: int | None = None  # Time to fetch image
    http_status: int = 0  # HTTP response status
    content_hash: str | None = None  # MD5 hash for duplicate detection

    # ── Computed scores (0-100), or None for "not measured" ─────────────────
    # None is a first-class value here, not an oversight. These defaulted to
    # 100.0, so an image nobody scored claimed a perfect score, and the column
    # behind them was NOT NULL DEFAULT 100.0, so a deliberate None was written
    # to the database as 100.0 as well. Remediation spec 2026-11-28, item 1.2.
    # Every consumer must handle None — see ScoreBar in ImageAnalysisPanel.jsx,
    # which renders "not measured" rather than a zero-width bar.
    performance_score: float | None = None
    accessibility_score: float | None = None
    semantic_score: float | None = None
    technical_score: float | None = None
    overall_score: float | None = None

    # ── Issue tracking ──────────────────────────────────────────────────────
    issues: list[str] = field(default_factory=list)  # Issue codes flagged for this image

    # ── Analysis metadata ───────────────────────────────────────────────────
    data_source: str = "html_only"  # html_only, crawl_meta, or full_fetch

    # ── GEO AI Analysis (v1.9geo) ───────────────────────────────────────────
    long_description: str | None = None  # GEO-optimized long description (150-300 words)
    geo_entities_detected: list[str] = field(default_factory=list)  # Entities found in metadata
    geo_location_used: str | None = None  # Geographic location used in metadata
    ai_analysis_metadata: dict[str, Any] | None = None  # Full AI analysis response

    def to_dict(self) -> dict[str, Any]:
        """Convert to dict for JSON serialization."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ImageInfo":
        """Reconstruct from dict."""
        # Handle list fields that may be stored as None
        data = data.copy()
        if data.get("srcset_candidates") is None:
            data["srcset_candidates"] = []
        if data.get("issues") is None:
            data["issues"] = []
        return cls(**data)

    @property
    def bpp(self) -> float | None:
        """Calculate Bytes Per Pixel (compression efficiency metric)."""
        if self.file_size_bytes and self.width and self.height:
            pixels = self.width * self.height
            if pixels > 0:
                return self.file_size_bytes / pixels
        return None

    @property
    def is_oversized(self) -> bool:
        """Check if image file size exceeds typical threshold (200KB)."""
        return self.file_size_bytes is not None and self.file_size_bytes > 200 * 1024

    @property
    def is_overscaled(self) -> bool:
        """Check if intrinsic size is >2x rendered size."""
        if self.width and self.declared_width and self.declared_width > 0:
            return self.width / self.declared_width > 2.0
        return False

    @property
    def size_kb(self) -> float | None:
        """File size in KB."""
        if self.file_size_bytes is not None:
            return round(self.file_size_bytes / 1024, 1)
        return None

    @property
    def dimensions(self) -> str:
        """Intrinsic dimensions as WxH string."""
        if self.width and self.height:
            return f"{self.width}x{self.height}"
        return "unknown"

    @property
    def rendered_dimensions(self) -> str:
        """Rendered dimensions as WxH string."""
        if self.declared_width and self.declared_height:
            return f"{self.declared_width}x{self.declared_height}"
        return "unknown"
