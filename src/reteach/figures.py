"""Get a figure image at a resolution the panel letters can actually be read at.

Measured on the corpora:

  PubMed Central figure images   650-800 px wide
  The same figure in the PDF     1,470-2,000 px (300 dpi)
  Publisher's own copy           up to ~1,950 px

At 700 px a panel letter is 6-10 px tall and axis tick labels are illegible,
which is why panel segmentation failed on the test set (see
research/panel-testset/FINDINGS.md). So the rule is:

    text and structure from JATS, pixels from a 300 dpi render of the PDF.

Rights are enforced here rather than left to the caller. A figure from a paper
that does not permit redistribution is never written to our cache; it is
rendered in the reader's own browser from the reader's own copy.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .model import Figure, Paper, RightsTier

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None  # type: ignore[assignment]

try:  # `fitz` is the old name and now warns; prefer `pymupdf`.
    import pymupdf as fitz
except ImportError:  # pragma: no cover
    try:
        import fitz  # type: ignore[no-redef]
    except ImportError:
        fitz = None  # type: ignore[assignment]


#: Render target. 300 dpi is the figure resolution journals typeset for.
RENDER_DPI = 300

#: A panel letter below this height in pixels cannot be read reliably by OCR
#: or by a vision model. Derived from the measured 6-10 px at 700 px width.
MIN_LETTER_PX = 14

#: Figures narrower than this are too small to segment into panels.
MIN_USABLE_WIDTH = 1200

#: Leading bytes of the image formats journals serve.
_IMAGE_MAGIC = (
    b"\xff\xd8\xff",  # jpeg
    b"\x89PNG\r\n",  # png
    b"GIF87a",
    b"GIF89a",
    b"RIFF",  # webp
    b"II*\x00",  # tiff
    b"MM\x00*",
)


def looks_like_image(data: bytes) -> bool:
    """True when these bytes are an image rather than an HTML error page.

    PMC answers a missing or restricted image with an HTML page and HTTP 200.
    One in three of our first test-set downloads was such a page saved as .jpg,
    which then failed much later and much more confusingly.
    """
    return len(data) >= 512 and data.startswith(_IMAGE_MAGIC)


@dataclass
class FigureImage:
    """A figure image we hold, with where it came from and whether it is usable."""

    path: Optional[Path]
    width: int = 0
    height: int = 0
    source: str = "none"  # pdf-render | publisher | pmc | reader-copy
    dpi: Optional[int] = None
    may_store: bool = False
    notes: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.notes is None:
            self.notes = []

    @property
    def usable_for_panels(self) -> bool:
        """True when panel letters are likely to be readable."""
        return self.width >= MIN_USABLE_WIDTH

    @property
    def estimated_letter_px(self) -> float:
        """Rough height of a panel letter, as a sanity check on resolution.

        Panel letters are typeset at roughly 1% of figure width in biology
        journals, measured across the corpus figures.
        """
        return self.width * 0.01


def may_cache_figures(paper: Paper) -> bool:
    """Whether we may store this paper's figure images at all.

    Only tier A (structured full text under CC-BY, CC0 or SA) allows us to keep
    and display crops and overlays. Everything else is analysed but not stored:
    the reader's own copy supplies the pixels.
    """
    return paper.rights_tier is RightsTier.A_OPEN


def cache_key(paper_id: str, figure_label: Optional[str], href: Optional[str]) -> str:
    """A stable filename for one figure of one paper."""
    raw = f"{paper_id}|{figure_label or ''}|{href or ''}"
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]
    safe = re.sub(r"[^A-Za-z0-9]+", "-", f"{paper_id}-{figure_label or 'fig'}").strip("-")
    return f"{safe[:60]}-{digest}"


def _figure_number(label: Optional[str]) -> Optional[int]:
    """The number in 'Fig. 3' or 'Figure 3', or None."""
    if not label:
        return None
    m = re.search(r"(\d+)", label)
    return int(m.group(1)) if m else None


def render_page(pdf_path: str | Path, page_index: int, dpi: int = RENDER_DPI):
    """Render one PDF page to a PIL image at the given dpi."""
    if fitz is None:  # pragma: no cover
        raise RuntimeError("PyMuPDF is required to render PDF pages")
    if Image is None:  # pragma: no cover
        raise RuntimeError("Pillow is required to render PDF pages")
    with fitz.open(str(pdf_path)) as doc:
        page = doc[page_index]
        pix = page.get_pixmap(dpi=dpi)
        mode = "RGBA" if pix.alpha else "RGB"
        return Image.frombytes(mode, (pix.width, pix.height), pix.samples)


def find_figure_page(pdf_path: str | Path, label: Optional[str]) -> Optional[int]:
    """Find the page whose text contains this figure's caption heading.

    Matches on the label as the publisher writes it, allowing for the variants
    seen in the corpora: "Fig. 1", "Fig 1", "Figure 1.", "Fig. 1 |".
    """
    if fitz is None or not label:  # pragma: no cover
        return None
    number = _figure_number(label)
    if number is None:
        return None
    pattern = re.compile(
        rf"\bfig(?:ure)?\.?\s*{number}\b\s*[|.:]?", re.IGNORECASE
    )
    with fitz.open(str(pdf_path)) as doc:
        for index, page in enumerate(doc):
            text = page.get_text("text")
            if pattern.search(text):
                return index
    return None


def extract_embedded(pdf_path: str | Path, page_index: int) -> list[tuple[int, int]]:
    """Sizes of the raster images embedded on a page, largest first.

    Used to tell a real figure raster from logos and icons, and to decide
    whether rendering is needed at all. eLife figures are vector drawings with
    no raster above 200k pixels, so the page must be rendered.
    """
    if fitz is None:  # pragma: no cover
        return []
    sizes: list[tuple[int, int]] = []
    with fitz.open(str(pdf_path)) as doc:
        for info in doc[page_index].get_images(full=True):
            width, height = info[2], info[3]
            if width * height > 50_000:  # ignore logos and rules
                sizes.append((width, height))
    return sorted(sizes, key=lambda wh: wh[0] * wh[1], reverse=True)


def figure_image_from_pdf(
    pdf_path: str | Path,
    figure: Figure,
    out_dir: str | Path,
    paper_id: str = "",
    dpi: int = RENDER_DPI,
) -> FigureImage:
    """Render the page carrying this figure, at a resolution panels need.

    We render the whole page rather than extracting the embedded raster,
    because a figure is often several images plus vector text, and because
    extraction loses the panel letters when they are drawn as text.
    """
    page = find_figure_page(pdf_path, figure.label)
    if page is None:
        return FigureImage(
            path=None,
            source="pdf-render",
            notes=[f"could not locate {figure.label or 'this figure'} in the PDF"],
        )

    image = render_page(pdf_path, page, dpi)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"{cache_key(paper_id, figure.label, figure.image_href)}.png"
    image.save(dest)

    result = FigureImage(
        path=dest,
        width=image.width,
        height=image.height,
        source="pdf-render",
        dpi=dpi,
        may_store=True,
    )
    if not result.usable_for_panels:
        result.notes.append(
            f"rendered at {image.width} px wide, below the {MIN_USABLE_WIDTH} px "
            "needed to read panel letters; panels may not be locatable"
        )
    return result


def load_cached_image(path: str | Path) -> FigureImage:
    """Open an image we already hold and report whether it is good enough."""
    if Image is None:  # pragma: no cover
        raise RuntimeError("Pillow is required")
    p = Path(path)
    with Image.open(p) as im:
        im.load()
        width, height = im.size
    result = FigureImage(path=p, width=width, height=height, source="pmc")
    if not result.usable_for_panels:
        result.notes.append(
            f"{width} px wide: too small to read panel letters "
            f"(a letter is about {result.estimated_letter_px:.0f} px). "
            "Render from the PDF instead."
        )
    return result


def plan_for(paper: Paper, figure: Figure, have_pdf: bool) -> str:
    """Describe how this figure's pixels should be obtained.

    Returns one of:
      render-pdf     : we hold a PDF and may store the result
      analyse-only   : rights forbid storing; the reader's copy supplies pixels
      fetch-publisher: no PDF yet, so fetch one
      unavailable    : nothing to show
    """
    if not may_cache_figures(paper):
        return "analyse-only"
    if have_pdf:
        return "render-pdf"
    if figure.image_href:
        return "fetch-publisher"
    return "unavailable"
