"""Read any paper PDF into the same Paper structure the JATS reader produces.

Publisher XML is the best source, but a reader in the real world has a PDF:
from a journal site, a preprint server, a colleague. This module turns that
PDF into a :class:`Paper` with sections, span ids, figures, captions and
panels, so everything downstream (pipeline, verifier, analysis, teaching)
runs unchanged.

What it does, in order:

  1. Measures the body font, so headings and captions can be told apart from
     prose by size and weight rather than by guessing.
  2. Removes what is not the authors' prose, by general rules rather than
     per-publisher ones: the title lines, running headers and footers, text in
     the margins (sidebars, line numbers, watermarks), proof-stage author
     queries, and text too small to be body text (axis labels, table cells).
  3. Finds figure captions ("Fig 1.", "Figure 2 |", "Fig. 3:", "Extended Data
     Fig. 1", "S1 Fig") and, for each, the graphics beside it: embedded images
     and clusters of vector drawing. Their union is the figure's region.
  4. Removes text inside figure regions (axis labels, panel letters) from the
     prose, so it cannot be cited as if the authors wrote it as a sentence.
  5. Reads the remaining text in column order and splits it into sections at
     the headings it recognises, using heading *style* to tell a section from
     a subheading.

What it refuses to do:

  - Invent structure. A PDF with no text layer (a scan) is reported as a gap,
    not guessed at. A figure whose graphics cannot be found keeps its caption
    and is taught whole, and the gap says what is actually true: the legend is
    here and the image is not.
  - Store the PDF. Figure images are rendered into a directory the caller
    owns and deletes; the region geometry is returned so a browser can render
    the same figure from the reader's own copy.
"""

from __future__ import annotations

import collections
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .captions import LOW_CONFIDENCE, parse_caption
from .jats import classify_section, detect_licence, split_sentences, _check_narrative, _is_supplementary
from .model import (
    DISPLAY_OK_LICENCES,
    Figure,
    Panel,
    Paper,
    RightsTier,
    Section,
    SectionKind,
    Span,
    SupplementaryItem,
)

try:  # `fitz` is the old name and now warns; prefer `pymupdf`.
    import pymupdf as fitz
except ImportError:  # pragma: no cover
    import fitz  # type: ignore[no-redef]

__all__ = ["FigureRegion", "PdfPaper", "PdfError", "read_pdf", "read_pdf_file"]

#: Below this many characters of text the PDF is a scan (or empty).
MIN_TEXT_CHARS = 1500

#: Resolution figure images are rendered at, at least. Embedded images are
#: rendered at their own native resolution when that is higher (up to
#: NATIVE_DPI_CAP): resampling a 300 dpi image down to 200 dpi throws away
#: exactly the detail that makes a 7 px panel letter legible.
FIGURE_DPI = 200
NATIVE_DPI_CAP = 320

#: Longest side of a rendered figure, in pixels. A full-page figure at 300 dpi
#: is ~3,300 px; this bounds memory on a small machine.
MAX_FIGURE_PX = 2600

#: Text smaller than this share of the body size is not prose: axis labels,
#: table cells, journal furniture.
SMALL_TEXT_RATIO = 0.72

_CAPTION_START = re.compile(
    r"^\s*(?P<label>"
    r"(?:Extended\s+Data\s+|Supplementary\s+|Supplemental\s+|Appendix\s+)?"
    r"(?:Fig(?:ure)?s?\.?|FIG(?:URE)?\.?)\s*(?P<num>S?\d{1,2})"
    r"(?P<figsupp>\s*[—–-]\s*(?i:figure\s+supplement)\s*\d+)?"
    r"|S(?P<snum>\d{1,2})\s+Fig\.?"
    r")\s*(?P<sep>[.:|│—–-]|\s{2,}|\s+(?=[A-Z]))",
)

#: eLife's "Figure 1—source data 1." lines describe files, not figures.
_SOURCE_DATA = re.compile(
    r"^\s*(?:Figure|Fig\.?)\s*\d+\s*[—–-]\s*(?:figure\s+supplement\s*\d+\s*[—–-]\s*)?"
    r"source\s+(?:data|code)\s*\d*",
    re.I,
)

#: Headings that always end the readable body (nothing after them is prose we teach).
_STOP_HARD = re.compile(
    r"^(references|bibliography|literature cited|works cited|acknowledg(e)?ments?|"
    r"author contributions?|competing interests?|declaration of (competing )?interests?|"
    r"conflicts? of interests?|additional information)\b",
    re.I,
)

#: Headings that end the body only when set as a top-level heading: in many
#: journals they are also subsections of the Methods, and stopping there would
#: throw the rest of the protocol away.
_STOP_SOFT = re.compile(
    r"^(funding|data (and code )?availability|code availability|reporting summary|"
    r"ethics declarations?|abbreviations|disclosures?|peer review)\b",
    re.I,
)

_SUPPORTING_HEADINGS = re.compile(
    r"^(supporting information|supplementary (information|materials?|data)|"
    r"supplemental (information|materials?)|extended data)\b",
    re.I,
)

_DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+[^\s\"<>.,;)\]])")

#: Author queries left in a proof ("AU: Please confirm ...", "AQ1", "Q2:").
_PROOF_QUERY = re.compile(r"^\s*(?:AU|AQ\s*\d*|Q\s*\d+)\s*[:：]", re.I)

_RUNIN_HEADINGS = re.compile(
    r"^(abstract|summary|introduction|background|results?(?: and discussion)?|discussion|"
    r"conclusions?|methods?|materials and methods)\b",
    re.I,
)


class PdfError(ValueError):
    """The file is not a PDF we can read at all."""


@dataclass
class FigureRegion:
    """Where a figure sits in the PDF, so it can be rendered again.

    ``rect`` is in PDF points on page ``page`` (0-based). When
    ``found_graphics`` is False no image or drawing was found for this figure
    and ``rect`` is simply the legend's own rectangle: do not draw it as the
    figure. ``panel_boxes`` maps a panel label to its box as fractions (0-1) of
    the region, which is what a browser overlay needs whatever size it draws
    the figure at. ``panel_method`` says how the boxes were found: "text-layer"
    (the panel letters are real text in the PDF) or "image" (read from pixels).
    """

    label: Optional[str]
    page: int
    rect: tuple[float, float, float, float]
    found_graphics: bool
    image_path: Optional[str] = None
    panel_boxes: dict[str, tuple[float, float, float, float]] = field(default_factory=dict)
    caption_rect: Optional[tuple[float, float, float, float]] = None
    panel_method: str = ""

    def to_dict(self) -> dict:
        return {
            "label": self.label,
            "page": self.page,
            "rect": [round(v, 2) for v in self.rect],
            "found_graphics": self.found_graphics,
            "panel_boxes": {k: [round(v, 4) for v in b] for k, b in self.panel_boxes.items()},
            "caption_rect": [round(v, 2) for v in self.caption_rect] if self.caption_rect else None,
            "panel_method": self.panel_method,
        }


@dataclass
class PdfPaper:
    """A Paper read from a PDF, plus the geometry needed to show its figures."""

    paper: Paper
    regions: list[FigureRegion] = field(default_factory=list)
    page_count: int = 0
    page_sizes: list[tuple[float, float]] = field(default_factory=list)

    def region_for(self, label: Optional[str]) -> Optional[FigureRegion]:
        for region in self.regions:
            if region.label == label:
                return region
        return None


# --- low-level text blocks ----------------------------------------------------


@dataclass
class _Line:
    text: str
    size: float
    bold: bool
    bbox: tuple[float, float, float, float]
    font: str = ""
    #: (text, is_bold) per span, so a bold caption title can be told from the legend.
    spans: list[tuple[str, bool]] = field(default_factory=list)

    @property
    def style(self) -> tuple[float, bool, str]:
        """Typographic identity: heading levels are told apart by this."""
        family = re.split(r"[-,]", re.sub(r"^[A-Z]{6}\+", "", self.font))[0]
        return (round(self.size * 2) / 2, self.bold, family.lower())


@dataclass
class _Block:
    page: int
    bbox: tuple[float, float, float, float]
    lines: list[_Line]

    @property
    def text(self) -> str:
        return _join_lines([l.text for l in self.lines])

    @property
    def size(self) -> float:
        sizes: collections.Counter = collections.Counter()
        for line in self.lines:
            sizes[line.size] += len(line.text)
        return sizes.most_common(1)[0][0] if sizes else 0.0

    @property
    def bold(self) -> bool:
        total = sum(len(l.text) for l in self.lines) or 1
        return sum(len(l.text) for l in self.lines if l.bold) / total > 0.6

    def refit(self) -> None:
        if self.lines:
            self.bbox = (
                min(l.bbox[0] for l in self.lines),
                min(l.bbox[1] for l in self.lines),
                max(l.bbox[2] for l in self.lines),
                max(l.bbox[3] for l in self.lines),
            )


def _join_lines(lines: list[str]) -> str:
    """Join PDF lines into prose, mending words hyphenated across a line break."""
    out = ""
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if not out:
            out = line
        elif re.search(r"[a-z]-$", out) and re.match(r"^[a-z]", line):
            out = out[:-1] + line
        elif out.endswith(("-", "‐", "/")) and not out.endswith(" -"):
            out = out + line
        else:
            out = out + " " + line
    return re.sub(r"\s+", " ", out).strip()


def _blocks_of(page, page_no: int) -> list[_Block]:
    out: list[_Block] = []
    data = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE | fitz.TEXT_MEDIABOX_CLIP)
    for b in data.get("blocks", []):
        if b.get("type") != 0:
            continue
        lines: list[_Line] = []
        for l in b.get("lines", []):
            dx, dy = l.get("dir", (1.0, 0.0))
            if abs(dy) > 0.5:  # rotated text: axis labels, side stamps
                continue
            spans = [s for s in l.get("spans", []) if s.get("text", "").strip()]
            if not spans:
                continue
            text = "".join(s["text"] for s in l["spans"])
            weight: collections.Counter = collections.Counter()
            size: collections.Counter = collections.Counter()
            fonts: collections.Counter = collections.Counter()
            span_bold: list[tuple[str, bool]] = []
            for s in l["spans"]:
                n = len(s["text"].strip())
                fname = s.get("font", "").lower()
                is_bold = bool(s.get("flags", 0) & 16) or any(k in fname for k in ("bold", "black", "heavy"))
                span_bold.append((s["text"], is_bold))
                if not n:
                    continue
                weight[is_bold] += n
                size[round(s.get("size", 0.0), 1)] += n
                fonts[s.get("font", "")] += n
            lines.append(
                _Line(
                    text=text,
                    size=size.most_common(1)[0][0],
                    bold=weight[True] > weight[False],
                    bbox=tuple(l["bbox"]),
                    font=fonts.most_common(1)[0][0],
                    spans=span_bold,
                )
            )
        if lines:
            blk = _Block(page=page_no, bbox=tuple(b["bbox"]), lines=lines)
            blk.refit()
            out.append(blk)
    return out


def _normal_key(text: str) -> str:
    """A block's identity for header/footer detection: digits and case removed."""
    return re.sub(r"[\d\W]+", " ", text.lower()).strip()[:80]


def _running_furniture(pages: list[list[_Block]], heights: list[float]) -> set[tuple[int, int]]:
    """(page, index) of blocks that repeat across pages near the top or bottom."""
    counts: collections.Counter[str] = collections.Counter()
    where: dict[str, list[tuple[int, int]]] = collections.defaultdict(list)
    for p, blocks in enumerate(pages):
        h = heights[p]
        seen: set[str] = set()
        for i, block in enumerate(blocks):
            y0, y1 = block.bbox[1], block.bbox[3]
            if y1 > h * 0.12 and y0 < h * 0.88:
                continue
            key = _normal_key(block.text)
            if key in seen:
                continue
            seen.add(key)
            counts[key] += 1
            where[key].append((p, i))
    out: set[tuple[int, int]] = set()
    threshold = max(2, int(len(pages) * 0.4))
    for key, n in counts.items():
        if n >= threshold or key == "":
            out.update(where[key])
    # Bare page numbers ("3", "3 / 17") anywhere in the margins.
    for p, blocks in enumerate(pages):
        h = heights[p]
        for i, block in enumerate(blocks):
            if (block.bbox[3] < h * 0.1 or block.bbox[1] > h * 0.9) and re.fullmatch(
                r"[\d\s/of|]+", block.text.strip(), re.I
            ):
                out.add((p, i))
    return out


def _body_size_of(pages: list[list[_Block]]) -> float:
    sizes: collections.Counter = collections.Counter()
    for blocks in pages:
        for b in blocks:
            for l in b.lines:
                sizes[l.size] += len(l.text)
    return sizes.most_common(1)[0][0] if sizes else 0.0


def _text_area(pages: list[list[_Block]], body_size: float) -> tuple[float, float]:
    """The horizontal extent of the body text: where its columns start and end.

    Lines at body size that are long enough to be prose vote for their left
    and right edges. Columns share an edge, so the left edge is the leftmost
    x that many lines start at, and the right edge the rightmost that many
    lines end at (or the 98th percentile when the text is ragged-right).
    Anything wholly outside is marginalia.
    """
    lefts: collections.Counter = collections.Counter()
    rights: list[float] = []
    right_bins: collections.Counter = collections.Counter()
    n = 0
    for blocks in pages:
        for b in blocks:
            for l in b.lines:
                if abs(l.size - body_size) > 0.4 or len(l.text.strip()) < 25:
                    continue
                n += 1
                lefts[round(l.bbox[0] / 3) * 3] += 1
                rights.append(l.bbox[2])
                right_bins[round(l.bbox[2] / 3) * 3] += 1
    if n < 8:
        return (0.0, 1e9)
    left = min(x for x, c in lefts.items() if c >= max(3, 0.04 * n))
    solid = [x for x, c in right_bins.items() if c >= max(3, 0.04 * n)]
    rights.sort()
    right = max(solid) if solid else rights[min(len(rights) - 1, int(len(rights) * 0.98))]
    return (left - 2.0, right + 2.0)


def _is_marginal(block: _Block, area: tuple[float, float]) -> bool:
    """True when a block lies wholly outside the body text's columns."""
    return block.bbox[2] <= area[0] - 3 or block.bbox[0] >= area[1] + 3


def _drop_proof_queries(pages: list[list[_Block]]) -> int:
    """Remove author-query annotations left in an accepted-proof PDF."""
    dropped = 0
    for blocks in pages:
        keep = []
        for b in blocks:
            if _PROOF_QUERY.match(b.lines[0].text) and len(b.text) > 20:
                dropped += 1
                continue
            keep.append(b)
        blocks[:] = keep
    return dropped


# --- the title ----------------------------------------------------------------


def _squash(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKC", text).lower())


def _extract_title(doc, blocks: list[_Block], height: float, body_size: float) -> str:
    """The paper's title, with its lines REMOVED from the blocks.

    Removing them matters as much as finding them: a title that wraps onto a
    second line is otherwise read as a heading, and the second line becomes a
    bogus section. The document's own metadata title is used when the page
    confirms it (its lines are found on page 1); otherwise the title is the
    largest type near the top of page 1.
    """
    top = [(b, l) for b in blocks for l in b.lines if l.bbox[1] < height * 0.7]
    meta = ((doc.metadata or {}).get("title") or "").strip()
    meta = re.sub(r"\s+", " ", meta)
    meta_ok = len(meta) > 20 and not re.search(r"\.(docx?|pdf|tex|indd)\b|^untitled|^microsoft|^PowerPoint", meta, re.I)

    chosen: list[tuple[_Block, _Line]] = []
    title = ""
    if meta_ok:
        squashed = _squash(meta)
        chosen = [
            (b, l)
            for b, l in top
            if len(_squash(l.text)) >= 6 and _squash(l.text) in squashed and l.size >= body_size - 0.5
        ]
        # The lines must account for most of the metadata title, or the
        # metadata describes something else (a template's stale title).
        if chosen and sum(len(_squash(l.text)) for _, l in chosen) >= 0.6 * len(squashed):
            title = meta
        else:
            chosen = []

    if not chosen:
        cands = [(b, l) for b, l in top if len(l.text.strip()) >= 3]
        if cands:
            size = max(l.size for _, l in cands)
            if size >= body_size + 2:
                at = sorted(
                    [(b, l) for b, l in cands if abs(l.size - size) < 0.6],
                    key=lambda bl: (bl[1].bbox[1], bl[1].bbox[0]),
                )
                run = [at[0]]
                for bl in at[1:]:
                    if bl[1].bbox[1] - run[-1][1].bbox[3] < 1.2 * size:
                        run.append(bl)
                    else:
                        break
                chosen = run
                title = _join_lines([l.text for _, l in run])

    for b, l in chosen:
        if l in b.lines:
            b.lines.remove(l)
        b.refit()
    blocks[:] = [b for b in blocks if b.lines]
    return title


# --- figures ------------------------------------------------------------------


def _caption_label(text: str) -> Optional[tuple[str, bool, str]]:
    """('Figure 2', is_supplementary, raw label) when this text starts a caption."""
    if _SOURCE_DATA.match(text):
        return None
    m = _CAPTION_START.match(text)
    if not m:
        return None
    raw = m.group("label").strip()
    if m.group("snum"):
        return f"Figure S{m.group('snum')}", True, raw
    num = m.group("num")
    prefix = "Extended Data Figure" if re.match(r"\s*extended", raw, re.I) else "Figure"
    supp = bool(re.match(r"\s*(extended|supplement|appendix)", raw, re.I)) or num.upper().startswith("S")
    label = f"{prefix} {num.upper() if num.upper().startswith('S') else num}"
    if m.group("figsupp"):
        n = re.search(r"\d+", m.group("figsupp")).group(0)
        label = f"{label} figure supplement {n}"
        supp = True
    return label, supp, raw


def _graphics_rects(page) -> list:
    """Every image and vector-drawing cluster on a page worth calling a figure."""
    rects: list = []
    page_rect = page.rect
    try:
        for info in page.get_image_info():
            r = fitz.Rect(info["bbox"]) & page_rect
            if r.width > 40 and r.height > 40:
                rects.append(r)
    except Exception:  # noqa: BLE001 - a malformed image must not stop the read
        pass
    try:
        for r in page.cluster_drawings():
            r = fitz.Rect(r) & page_rect
            if r.width > 40 and r.height > 40:
                rects.append(r)
    except Exception:  # noqa: BLE001
        pass
    area = page_rect.width * page_rect.height
    out = []
    for r in rects:
        if r.width * r.height >= area * 0.92:  # a frame or a background
            continue
        if r.width * r.height < 3000:  # a logo or a rule, not a figure
            continue
        out.append(r)
    return out


def _overlaps_x(a, b) -> bool:
    return min(a.x1, b.x1) - max(a.x0, b.x0) > min(a.width, b.width) * 0.3


def _near(a, b) -> bool:
    """Pieces of one figure sit close together: panels side by side or stacked."""
    dx = max(a.x0 - b.x1, b.x0 - a.x1, 0.0)
    dy = max(a.y0 - b.y1, b.y0 - a.y1, 0.0)
    return dx < 25 and dy < 40


def _figure_rect(page, caption, other_captions: list, prose: list, claimed: list, graphics: list):
    """The region of the figure a caption describes, or None when none is found.

    Graphics above the caption are preferred (the usual layout); below is
    accepted (some journals put the legend first). A graphic is refused when:
      - another figure on this page already owns it;
      - another caption lies between it and this one;
      - it has no horizontal overlap with the caption (another column);
      - a paragraph of body text lies between it and this caption, which means
        it belongs to whatever that text introduces.
    """
    h = page.rect.height

    def usable(r, above: bool) -> bool:
        if r.y1 < h * 0.07 and r.height < h * 0.08:  # journal logo in the header
            return False
        if r.y0 > h * 0.93 and r.height < h * 0.08:  # footer mark
            return False
        if any(c.intersects(r) and (c & r).get_area() > 0.5 * r.get_area() for c in claimed):
            return False
        if not _overlaps_x(r, caption):
            return False
        if above:
            if r.y1 > caption.y0 + 4:
                return False
            if any(r.y1 <= c.y0 <= caption.y0 for c in other_captions):
                return False
            lo, hi = r.y1, caption.y0
        else:
            if r.y0 < caption.y1 - 4:
                return False
            if any(caption.y1 <= c.y1 <= r.y0 for c in other_captions):
                return False
            lo, hi = caption.y1, r.y0
        for p in prose:
            if (
                p.height > 24
                and p.width > 150
                and p.y0 >= lo - 1
                and p.y1 <= hi + 1
                and _overlaps_x(p, r)
                and not p.intersects(r)
            ):
                return False
        return True

    for above in (True, False):
        chosen = [r for r in graphics if usable(r, above)]
        if not chosen:
            continue
        chosen.sort(key=lambda r: (caption.y0 - r.y1) if above else (r.y0 - caption.y1))
        region = fitz.Rect(chosen[0])
        rest = chosen[1:]
        grew = True
        while grew:
            grew = False
            for r in list(rest):
                if _near(r, region):
                    region |= r
                    rest.remove(r)
                    grew = True
        return region
    return None


def _native_dpi(page, rect) -> float:
    """Resolution of the largest embedded image inside ``rect``, in dpi."""
    best = 0.0
    try:
        for info in page.get_image_info():
            r = fitz.Rect(info["bbox"])
            if not r.intersects(rect) or r.width < 20:
                continue
            best = max(best, info["width"] / (r.width / 72.0))
    except Exception:  # noqa: BLE001
        pass
    return best


def _render_region(page, rect, out_path: Path):
    """Render a page region to PNG; returns (path, zoom, width_px, height_px)."""
    if rect.is_empty or rect.width < 10 or rect.height < 10:
        return None
    dpi = min(max(FIGURE_DPI, _native_dpi(page, rect)), NATIVE_DPI_CAP)
    zoom = dpi / 72.0
    longest = max(rect.width, rect.height) * zoom
    if longest > MAX_FIGURE_PX:
        zoom *= MAX_FIGURE_PX / longest
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=rect, alpha=False)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pix.save(str(out_path))
    return str(out_path), zoom, pix.width, pix.height


def _text_layer_panels(page, rect, labels: list[str], zoom: float, width: int, height: int):
    """Panel boxes from panel letters that are real text in the PDF.

    Vector figures keep their panel letters as text, and then no pixel
    matching is needed: the letters' positions are exact. The letter must look
    like a panel label (larger than, or bolder than, the figure's other text)
    because single letters are also axis ticks, nucleotides and legend keys.
    Returns {} unless EVERY single-letter panel label is found.
    """
    from .glyphs import Glyph
    from .panels import MIN_ORDER_AGREEMENT, _reading_order_agreement, grow_regions

    letters = [l for l in labels if len(l) == 1 and l.isalpha()]
    if not letters:
        return {}
    spans = []
    try:
        data = page.get_text("dict", clip=rect, flags=fitz.TEXT_MEDIABOX_CLIP)
    except Exception:  # noqa: BLE001
        return {}
    for b in data.get("blocks", []):
        for l in b.get("lines", []):
            for s in l.get("spans", []):
                t = s.get("text", "").strip()
                if t:
                    fname = s.get("font", "").lower()
                    bold = bool(s.get("flags", 0) & 16) or "bold" in fname
                    spans.append((t, s["size"], bold, fitz.Rect(s["bbox"])))
    if len(spans) < len(letters):
        return {}
    sizes = sorted(sz for _, sz, _, _ in spans)
    median = sizes[len(sizes) // 2]
    chosen: dict[str, tuple[float, fitz.Rect]] = {}
    for label in letters:
        cands = [
            (sz, bb)
            for t, sz, bold, bb in spans
            if len(t) <= 3 and t.strip("().:,") == label and (sz >= median * 1.12 or bold)
        ]
        if not cands:
            return {}
        cands.sort(key=lambda c: (-c[0], c[1].y0, c[1].x0))
        chosen[label] = cands[0]
    hi = max(sz for sz, _ in chosen.values())
    if min(sz for sz, _ in chosen.values()) < 0.7 * hi:
        return {}
    glyphs = []
    for label, (sz, bb) in chosen.items():
        box = (
            int((bb.x0 - rect.x0) * zoom),
            int((bb.y0 - rect.y0) * zoom),
            int((bb.x1 - rect.x0) * zoom),
            int((bb.y1 - rect.y0) * zoom),
        )
        glyphs.append(Glyph(label=label, box=box, score=1.0))
    if _reading_order_agreement(glyphs, letters) < MIN_ORDER_AGREEMENT:
        return {}
    out = {}
    for region in grow_regions(glyphs, width, height):
        if region.label:
            l, t, r, b = region.box
            out[region.label] = (l / width, t / height, r / width, b / height)
    return out if len(out) == len(letters) else {}


def _segment_panels(image_path: str, labels: list[str], confidence: float) -> dict[str, tuple[float, float, float, float]]:
    """Panel boxes as fractions of the figure image, when the letters are found."""
    try:
        from PIL import Image

        from .panels import segment_by_letters
    except ImportError:  # pragma: no cover
        return {}
    try:
        with Image.open(image_path) as im:
            im.load()
            width, height = im.size
            seg = segment_by_letters(im, labels, confidence)
    except Exception:  # noqa: BLE001 - segmentation is an aid, never a blocker
        return {}
    if not seg.usable:
        return {}
    out: dict[str, tuple[float, float, float, float]] = {}
    for region in seg.labelled:
        l, t, r, b = region.box
        out[region.label] = (l / width, t / height, r / width, b / height)
    return out


# --- captions -----------------------------------------------------------------


def _bold_title(block: _Block) -> tuple[str, str]:
    """(title, rest) when a caption opens with a bold title after its label.

    Journals set the figure title in bold and the legend in regular type
    (PLOS, Cell, Nature, eLife). Using the typography is more reliable than
    guessing where a title sentence ends: a title followed by a panel written
    "(A) 2P image..." defeats the text-only splitter, which then reads the
    first panel as part of the title and loses it.
    """
    chars: list[tuple[str, bool]] = []
    for line in block.lines:
        for text, bold in line.spans:
            chars.extend((c, bold) for c in text)
        chars.append((" ", chars[-1][1] if chars else False))
    flat = "".join(c for c, _ in chars)
    m = _CAPTION_START.match(flat)
    if not m:
        return "", ""
    start = m.end()
    end = start
    for i in range(start, len(chars)):
        c, bold = chars[i]
        if c.isspace():
            continue
        if not bold:
            break
        end = i + 1
    title = flat[start:end].strip()
    rest = flat[end:].strip()
    # "Title. a" / "Title. (A)": the bold run swallowed the first panel label.
    mm = re.match(r"^(.*[.!?])\s+(\(?[A-Za-z]\)?,?)$", title)
    if mm:
        title, rest = mm.group(1), (mm.group(2) + " " + rest).strip()
    if len(title) < 8 or len(rest) < 20 or len(title) > 0.8 * len(flat):
        return "", ""
    return re.sub(r"\s+", " ", title), re.sub(r"\s+", " ", rest)


_FIRST_PANEL = re.compile(r"(?<=[.!?])\s+(?=(?:\(\s*[aA]\s*\)|[aA]\)|[aA],)\s*\S)")


def _parse_caption_robust(body: str):
    """parse_caption, retried with an explicit cut before the first panel.

    ``parse_caption`` finds a title by looking for a label followed by a
    capital letter; "(A) 2P image of ..." starts with a digit, so the cut falls
    at "(B)" and panel A is lost into the title. When the plain parse is not
    trustworthy, cut at the first "(A)" / "A)" / "a," after a sentence end and
    parse the rest on its own. The retry is kept only if it is better.
    """
    parsed = parse_caption(body)
    if parsed.confidence >= LOW_CONFIDENCE and parsed.panels:
        return parsed
    m = _FIRST_PANEL.search(body)
    if not m:
        return parsed
    title, rest = body[: m.start()].strip(), body[m.end() :].strip()
    again = parse_caption(rest)
    if again.confidence >= LOW_CONFIDENCE and again.panels and again.confidence > parsed.confidence:
        if not again.title:
            again.title = title
        elif title:
            again.title = title + " " + again.title
        return again
    return parsed


# --- reading order ------------------------------------------------------------


def _reading_order(blocks: list[_Block], area: tuple[float, float], page_width: float) -> list[_Block]:
    """Order blocks as a person reads them: full-width bands, columns within.

    A block wider than 60% of the text area is full-width and starts a new
    band. Within a band, blocks are read left column first, then right.
    """
    left, right = area
    if right > page_width * 2:
        left, right = 0.0, page_width
    width = right - left
    mid = (left + right) / 2
    ordered: list[_Block] = []
    band: list[_Block] = []

    def flush() -> None:
        lefts = [b for b in band if (b.bbox[0] + b.bbox[2]) / 2 < mid]
        rights = [b for b in band if (b.bbox[0] + b.bbox[2]) / 2 >= mid]
        ordered.extend(sorted(lefts, key=lambda b: (b.bbox[1], b.bbox[0])))
        ordered.extend(sorted(rights, key=lambda b: (b.bbox[1], b.bbox[0])))
        band.clear()

    narrow = [b for b in blocks if (b.bbox[2] - b.bbox[0]) < width * 0.55]
    two_col = (
        sum(1 for b in narrow if b.bbox[2] <= mid + 10) >= 2
        and sum(1 for b in narrow if b.bbox[0] >= mid - 10) >= 2
    )
    if not two_col:
        return sorted(blocks, key=lambda b: (b.bbox[1], b.bbox[0]))

    for block in sorted(blocks, key=lambda b: (b.bbox[1], b.bbox[0])):
        if block.bbox[2] - block.bbox[0] > width * 0.6:
            flush()
            ordered.append(block)
        else:
            band.append(block)
    flush()
    return ordered


# --- headings -----------------------------------------------------------------


def _is_heading(line: _Line, body_size: float) -> bool:
    text = line.text.strip()
    if not text or len(text) > 140 or len(text) < 3:
        return False
    if re.match(r"^[\d\W]+$", text):
        return False
    bigger = line.size >= body_size + 0.9
    bold_short = line.bold and line.size >= body_size - 0.6 and len(text) < 110
    if not (bigger or bold_short):
        return False
    if text.endswith((",", ";")):
        return False
    return True


def _clean_heading(title: str) -> str:
    """A heading without its numbering: '2. Methods' and 'II | METHODS' -> 'Methods'."""
    t = re.sub(r"\s+", " ", title).strip()
    t = re.sub(r"^(?:\d+(?:\.\d+)*|[IVX]{1,5})\s*[.)|:–—-]?\s+", "", t)
    return t.strip(" :.")


def _heading_role(title: str) -> str:
    """'stop-hard', 'stop-soft', 'supp', 'known' or 'other'."""
    t = _clean_heading(title)
    if _STOP_HARD.match(t):
        return "stop-hard"
    if _STOP_SOFT.match(t) and len(t.split()) <= 6:
        return "stop-soft"
    if _SUPPORTING_HEADINGS.match(t):
        return "supp"
    if len(t.split()) <= 6 and classify_section(t) is not SectionKind.OTHER:
        return "known"
    return "other"


def _prose_like(text: str) -> bool:
    """Sentences, not an author list or an affiliation block."""
    if len(text) < 300:
        return False
    digits = sum(ch.isdigit() for ch in text) / len(text)
    commas = text.count(",") / len(text)
    return text.count(". ") >= 2 and digits < 0.04 and commas < 0.045


# --- the reader ---------------------------------------------------------------


def read_pdf(data: bytes, paper_id: str, *, figure_dir: Optional[str | Path] = None) -> PdfPaper:
    """Read a PDF's bytes into a Paper.

    ``figure_dir`` is where figure images are rendered for the panel reader.
    When it is None no images are rendered, and the Paper carries text only.
    """
    if not data[:1024].lstrip().startswith(b"%PDF-"):
        raise PdfError("this file is not a PDF")
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:  # noqa: BLE001
        raise PdfError(f"the PDF could not be opened: {exc}") from exc
    if doc.needs_pass:
        raise PdfError("the PDF is password-protected")

    try:
        return _read(doc, paper_id, Path(figure_dir) if figure_dir else None)
    finally:
        doc.close()


def read_pdf_file(path: str | Path, paper_id: str = "", **kwargs) -> PdfPaper:
    p = Path(path)
    return read_pdf(p.read_bytes(), paper_id or p.stem, **kwargs)


def _supp_key(label: str) -> str:
    """'S1 Fig', 'Figure S1' and 'Supplementary Fig. 1' are the same item."""
    kind = re.search(r"fig|table|data|movie|video|text|file|appendix", label, re.I)
    num = re.search(r"S?(\d+)", label, re.I)
    return f"{(kind.group(0).lower() if kind else 'item')}{num.group(1) if num else label.lower()}"


def _read(doc, paper_id: str, figure_dir: Optional[Path]) -> PdfPaper:
    paper = Paper(id=paper_id)
    result = PdfPaper(paper=paper, page_count=len(doc))
    pages: list[list[_Block]] = []
    heights: list[float] = []
    widths: list[float] = []
    for i, page in enumerate(doc):
        pages.append(_blocks_of(page, i))
        heights.append(page.rect.height)
        widths.append(page.rect.width)
        result.page_sizes.append((page.rect.width, page.rect.height))

    total_chars = sum(len(b.text) for blocks in pages for b in blocks)
    if total_chars < MIN_TEXT_CHARS:
        paper.add_gap(
            "no_text_layer",
            "This PDF has almost no text layer; it is probably a scan. Text "
            "cannot be read from it without OCR, so nothing is taught from it.",
        )
        paper.rights_tier = RightsTier.D_ABSTRACT_ONLY
        return result

    body_size = _body_size_of(pages)

    if _drop_proof_queries(pages):
        paper.add_gap(
            "proof_copy",
            "This PDF carries author-query annotations, so it is a proof rather "
            "than the published version. The queries were removed from the text; "
            "wording may differ from the final article.",
        )

    paper.title = _extract_title(doc, pages[0], heights[0], body_size)

    furniture = _running_furniture(pages, heights)
    area = _text_area(pages, body_size)

    full_text = " ".join(b.text for blocks in pages[:3] for b in blocks)
    first_page_text = " ".join(b.text for b in pages[0])
    doi = _DOI.search(first_page_text) or _DOI.search(full_text)
    paper.doi = doi.group(1) if doi else None
    year = re.search(
        r"(?:published|accepted|posted|received)[^.\d]{0,40}(?:\d{1,2}\s+\w+\s+|\w+\s+\d{1,2},?\s+)?((?:19[5-9]|20[0-4])\d)\b",
        first_page_text,
        re.I,
    ) or re.search(r"\b((?:19[5-9]|20[0-4])\d)\b", first_page_text)
    paper.year = int(year.group(1)) if year else None
    licence_text = " ".join(b.text for blocks in pages[:2] + pages[-2:] for b in blocks)
    paper.licence = detect_licence(licence_text)

    span_n = 0

    def new_span(text: str, kind: SectionKind, fig_label: Optional[str] = None) -> Span:
        nonlocal span_n
        span_n += 1
        return Span(id=f"s{span_n}", text=text, section=kind, figure_label=fig_label)

    # --- captions and figure regions -----------------------------------------
    caption_blocks: set[tuple[int, int]] = set()
    seen_labels: set[str] = set()
    figure_rects: dict[int, list] = collections.defaultdict(list)
    gfx_cache: dict[int, list] = {}
    order = 0
    supp_item_keys: set[str] = set()

    def graphics_of(pn: int) -> list:
        if pn not in gfx_cache:
            gfx_cache[pn] = _graphics_rects(doc[pn])
        return gfx_cache[pn]

    def usable_block(p: int, i: int, block: _Block) -> bool:
        return (p, i) not in furniture and not _is_marginal(block, area)

    for p, blocks in enumerate(pages):
        starts = []
        for i, block in enumerate(blocks):
            if not usable_block(p, i, block):
                continue
            found = _caption_label(block.text)
            if not found:
                continue
            # A body sentence that begins "Fig 1A shows..." is not a caption:
            # captions are no larger than body text and usually set in bold
            # or a smaller size at their label.
            if block.size > body_size + 0.6:
                continue
            first = block.lines[0]
            if not (first.bold or block.size < body_size - 0.3 or re.match(r"^\s*\S+\s*\S+\s*[.:|]", block.text)):
                continue
            starts.append((i, found))

        start_idx = {i for i, _ in starts}
        caption_rects = [fitz.Rect(blocks[i].bbox) for i, _ in starts]
        prose_rects = [
            fitz.Rect(b.bbox)
            for j, b in enumerate(blocks)
            if usable_block(p, j, b) and j not in start_idx and b.size >= body_size * SMALL_TEXT_RATIO
        ]

        for k, (i, (label, supp, raw_label)) in enumerate(starts):
            if label in seen_labels:
                # The same label twice (a figure, then its legend repeated, or a
                # body reference that looked like a caption): keep the first.
                continue
            seen_labels.add(label)
            block = blocks[i]
            caption_parts = [block]
            caption_blocks.add((p, i))
            next_start = starts[k + 1][0] if k + 1 < len(starts) else None
            for j in range(i + 1, len(blocks)):
                if next_start is not None and j >= next_start:
                    break
                nb = blocks[j]
                if (p, j) in furniture or _is_marginal(nb, area):
                    continue
                if abs(nb.size - block.size) > 0.3:
                    break
                if nb.bbox[1] - caption_parts[-1].bbox[3] > 14:
                    break
                if re.match(r"^https?://doi\.org/", nb.text):
                    caption_blocks.add((p, j))
                    break
                if _is_heading(nb.lines[0], body_size) and nb.lines[0].size > block.size + 0.5:
                    break
                if nb.bbox[0] < caption_parts[-1].bbox[0] - 60 or nb.bbox[0] > caption_parts[-1].bbox[2]:
                    break  # a different column, not the caption's next line
                caption_parts.append(nb)
                caption_blocks.add((p, j))

            # A legend that runs over the page break continues at the top of the next page.
            same_page_parts = list(caption_parts)
            q, last = p, caption_parts[-1]
            while last.bbox[3] > heights[q] * 0.80 and q + 1 < len(pages):
                cand = [(jj, b) for jj, b in enumerate(pages[q + 1]) if usable_block(q + 1, jj, b)]
                if not cand:
                    break
                jj, nb = min(cand, key=lambda t: (t[1].bbox[1], t[1].bbox[0]))
                if (
                    abs(nb.size - block.size) > 0.3
                    or nb.bbox[1] > heights[q + 1] * 0.25
                    or _caption_label(nb.text)
                    or _is_heading(nb.lines[0], body_size)
                    or abs(nb.bbox[0] - block.bbox[0]) > 30
                ):
                    break
                run = [(jj, nb)]
                for k2 in range(jj + 1, len(pages[q + 1])):
                    b2 = pages[q + 1][k2]
                    if not usable_block(q + 1, k2, b2):
                        continue
                    if (
                        abs(b2.size - block.size) <= 0.3
                        and b2.bbox[1] - run[-1][1].bbox[3] <= 14
                        and not _caption_label(b2.text)
                        and not _is_heading(b2.lines[0], body_size)
                    ):
                        run.append((k2, b2))
                    else:
                        break
                for k2, b2 in run:
                    caption_parts.append(b2)
                    caption_blocks.add((q + 1, k2))
                q, last = q + 1, run[-1][1]

            caption = _join_lines([pt.text for pt in caption_parts])
            caption = re.sub(r"\s*https?://doi\.org/\S+$", "", caption)
            cap_rect = fitz.Rect(same_page_parts[0].bbox)
            for pt in same_page_parts[1:]:
                cap_rect |= fitz.Rect(pt.bbox)

            others = [r for r in caption_rects if r != fitz.Rect(block.bbox)]
            rect = _figure_rect(doc[p], cap_rect, others, prose_rects, figure_rects[p], graphics_of(p))
            region_page = p
            if rect is None and not supp and p > 0:
                # Figure on one page, legend on the next. Only graphics that no
                # other figure owns, on a page where this legend opens, and big
                # enough to be a figure: never another figure's.
                prev_claimed = figure_rects.get(p - 1, [])
                opening = cap_rect.y0 < heights[p] * 0.35 and not any(
                    r.y1 <= cap_rect.y0 and r.height > 30 and r.width > 150 for r in prose_rects
                )
                if opening:
                    prev = doc[p - 1]
                    big = [
                        r
                        for r in graphics_of(p - 1)
                        if r.width * r.height > prev.rect.width * prev.rect.height * 0.15
                        and not any(r.intersects(c) for c in prev_claimed)
                    ]
                    if big:
                        union = fitz.Rect(big[0])
                        for r in big[1:]:
                            union |= r
                        rect, region_page = union, p - 1
            found_graphics = rect is not None
            region = FigureRegion(
                label=label,
                page=region_page,
                rect=tuple(rect if rect is not None else cap_rect),
                found_graphics=found_graphics,
                caption_rect=tuple(cap_rect),
            )
            if found_graphics:
                figure_rects[region_page].append(fitz.Rect(region.rect))

            figure = Figure(
                label=label,
                order_in_document=order,
                is_supplementary=supp or _is_supplementary(label, caption),
            )
            order += 1

            title, rest = _bold_title(block)
            if title:
                parsed = _parse_caption_robust(rest)
                figure.caption_spans.append(new_span(title, SectionKind.OTHER, label))
                if parsed.title:
                    figure.caption_spans.append(new_span(parsed.title, SectionKind.OTHER, label))
                body_caption = (title + " " + rest).strip()
            else:
                body_caption = _CAPTION_START.sub("", caption, count=1).strip()
                parsed = _parse_caption_robust(body_caption)
                if parsed.title:
                    figure.caption_spans.append(new_span(parsed.title, SectionKind.OTHER, label))
            if parsed.shared:
                figure.caption_spans.append(new_span(parsed.shared, SectionKind.OTHER, label))
            if parsed.confidence >= LOW_CONFIDENCE and parsed.panels:
                for panel_label, fragment in parsed.panels.items():
                    span = new_span(fragment, SectionKind.OTHER, label)
                    figure.caption_spans.append(span)
                    figure.panels.append(
                        Panel(label=panel_label, caption_span_ids=[span.id], confidence=parsed.confidence)
                    )
            else:
                if not figure.caption_spans:
                    figure.caption_spans.append(new_span(body_caption, SectionKind.OTHER, label))
                paper.add_gap(
                    "unsplit_figure",
                    f"{label}: {parsed.notes[0] if parsed.notes else 'panels not identified'}",
                )

            if figure_dir is not None and found_graphics:
                safe = re.sub(r"[^A-Za-z0-9]+", "_", label)
                rendered = _render_region(doc[region.page], fitz.Rect(region.rect), figure_dir / f"{safe}.png")
                if rendered:
                    image_path, zoom, w, h = rendered
                    region.image_path = image_path
                    figure.image_path = image_path
                    if figure.panels:
                        labels = [pl.label for pl in figure.panels]
                        boxes = _text_layer_panels(doc[region.page], fitz.Rect(region.rect), labels, zoom, w, h)
                        if boxes:
                            region.panel_method = "text-layer"
                        else:
                            boxes = _segment_panels(image_path, labels, figure.panels[0].confidence)
                            if boxes:
                                region.panel_method = "image"
                        region.panel_boxes = boxes
                        for panel in figure.panels:
                            box = boxes.get(panel.label)
                            if box:
                                # PanelTask.bbox is in pixels of the figure image.
                                panel.bbox = (int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))

            if not found_graphics:
                if figure.is_supplementary:
                    key = _supp_key(raw_label)
                    if key not in supp_item_keys:
                        supp_item_keys.add(key)
                        paper.supplementary.append(
                            SupplementaryItem(label=raw_label, description=caption[:400], available=False)
                        )
                    paper.add_gap(
                        "unavailable_supplement",
                        f"{label}: its legend is in this PDF but the image is a separate "
                        "supplementary file that is not part of it. It is taught from "
                        "the legend alone.",
                    )
                else:
                    paper.add_gap(
                        "unreadable_panel",
                        f"{label}: no image or drawing was found beside this legend, so "
                        "the figure itself could not be located in the PDF. It is taught "
                        "from its legend alone.",
                    )
            paper.figures.append(figure)
            result.regions.append(region)

    # eLife-style "Figure 1-source data 1" legends describe files, not figures;
    # they are recorded as supplementary items and kept out of the prose.
    for p, blocks in enumerate(pages):
        for i, block in enumerate(blocks):
            if usable_block(p, i, block) and (p, i) not in caption_blocks and _SOURCE_DATA.match(block.text):
                caption_blocks.add((p, i))
                label = re.match(r"^\s*([^.:]+)", block.text).group(1).strip()
                key = "src" + label.lower()
                if key not in supp_item_keys:
                    supp_item_keys.add(key)
                    paper.supplementary.append(SupplementaryItem(label=label, description=block.text[:400]))

    # --- prose, in reading order -----------------------------------------------
    kept: list[tuple[int, _Block]] = []
    for p, blocks in enumerate(pages):
        figs_here = figure_rects.get(p, [])
        for i, block in enumerate(blocks):
            if (p, i) in furniture or (p, i) in caption_blocks or _is_marginal(block, area):
                continue
            if block.size < body_size * SMALL_TEXT_RATIO:
                continue  # axis labels, table cells, footnote marks
            centre = fitz.Point((block.bbox[0] + block.bbox[2]) / 2, (block.bbox[1] + block.bbox[3]) / 2)
            if any(r.contains(centre) for r in figs_here):
                continue  # text drawn inside a figure: axis labels, panel letters
            kept.append((p, block))

    ordered: list[_Block] = []
    for p in range(len(pages)):
        ordered.extend(_reading_order([b for pp, b in kept if pp == p], area, widths[p]))

    # Heading levels. A heading set in the same style as the recognised section
    # headings (Introduction, Results...) opens a new section even when its
    # words are unfamiliar ("Comparisons across species"); one in any other
    # style is a subheading and stays inside the section it is in. If the same
    # style is also used by far more unfamiliar headings than familiar ones,
    # the style does not separate levels, and everything unfamiliar is a
    # subheading.
    known_styles: collections.Counter = collections.Counter()
    other_styles: collections.Counter = collections.Counter()
    top_styles: set = set()
    saw_front_known = False
    for block in ordered:
        for line in block.lines:
            if not _is_heading(line, body_size):
                continue
            role = _heading_role(line.text)
            clean = _clean_heading(line.text)
            if role == "known" or (role == "stop-hard" and re.match(r"(?i)references|bibliography", clean)):
                known_styles[line.style] += 1
                top_styles.add(line.style)
                if role == "known" and classify_section(clean) in (
                    SectionKind.ABSTRACT,
                    SectionKind.INTRO,
                    SectionKind.RESULTS,
                ):
                    saw_front_known = True
            elif role == "other":
                other_styles[line.style] += 1
    ambiguous = {st for st in top_styles if other_styles[st] > known_styles[st] + 3}

    def is_top(line: _Line) -> bool:
        return line.style in top_styles and line.style not in ambiguous

    current: Optional[Section] = None
    stopped = False
    pre_heading: list[str] = []
    supp_mode = False
    in_front = saw_front_known  # text before the first Abstract/Introduction/Results heading
    pending: list[str] = []

    def flush() -> None:
        """Emit the buffered paragraph as spans in the section it belongs to."""
        if not pending:
            return
        text = _join_lines(pending)
        pending.clear()
        if not text:
            return
        if supp_mode:
            m = re.match(
                r"^(S\d+\s+(?:Fig|Table|Data|Movie|Video|Text|File|Appendix)\.?|"
                r"(?:Supplementary|Extended Data)\s+\w+\s*S?\d+)",
                text,
            )
            if m:
                key = _supp_key(m.group(1))
                if key not in supp_item_keys:
                    supp_item_keys.add(key)
                    paper.supplementary.append(SupplementaryItem(label=m.group(1).strip(), description=text[:400]))
            return
        if stopped:
            return
        if current is None or in_front:
            pre_heading.append(text)
            return
        for sentence in split_sentences(text):
            current.spans.append(new_span(sentence, current.kind))

    def add_text(text: str) -> None:
        # A sentence that runs over a column or page break continues in the
        # next block: keep buffering until the paragraph ends.
        if pending and re.search(r"[.!?:)\]\"”’]$", _join_lines(pending)):
            flush()
        pending.append(text)

    def start_section(title: str, line: _Line) -> None:
        nonlocal current, stopped, supp_mode, in_front
        flush()
        role = _heading_role(title)
        top = is_top(line) or line.size >= body_size + 0.9
        if role == "stop-hard" or (role == "stop-soft" and (top or not top_styles)):
            stopped = True
            current = None
            return
        if role == "stop-soft":
            return  # a subsection of the Methods, not the end of the paper
        if role == "supp":
            supp_mode = True
            stopped = False
            current = None
            return
        clean = _clean_heading(title)
        if role == "other" and classify_section(clean) is SectionKind.DISCUSSION:
            role = "known"  # "Future directions and conclusion" closes a paper that has no Discussion heading
        if role == "other":
            if stopped or in_front:
                return  # back matter and front matter never open a section
            if current is not None and current.kind is not SectionKind.OTHER and not is_top(line):
                return  # a subheading inside Results, Methods...
            kind = SectionKind.OTHER
        else:
            kind = classify_section(clean)
            in_front = False
        stopped = False
        supp_mode = False
        current = Section(kind=kind, title=clean[:120])
        paper.sections.append(current)

    heading_buf: Optional[tuple[str, _Line]] = None

    def emit_heading() -> None:
        nonlocal heading_buf
        if heading_buf is None:
            return
        text, line = heading_buf
        heading_buf = None
        # "Results Transgene delivery and expression" set as one line: the
        # section word, then a subheading.
        m = re.match(
            r"^(Results(?: and Discussion)?|Discussion|Introduction|Methods|"
            r"Materials and [Mm]ethods|Abstract)\b\s*(.*)$",
            text,
        )
        if m and m.group(2):
            start_section(m.group(1), line)
        else:
            start_section(text, line)

    for block in ordered:
        prev: Optional[_Line] = None
        buffer: list[str] = []
        for line in block.lines:
            text = line.text.strip()
            # Run-in heading: "Methods. Mice were..." with the word in bold.
            if line.spans and line.spans[0][1] and not line.bold and not _is_heading(line, body_size):
                lead = ""
                for t, b in line.spans:
                    if not b:
                        break
                    lead += t
                lead_clean = lead.strip(" .:—–-")
                if lead_clean and _RUNIN_HEADINGS.match(lead_clean) and len(lead_clean.split()) <= 4:
                    emit_heading()
                    if buffer:
                        add_text(_join_lines(buffer))
                        buffer = []
                    start_section(lead_clean, line)
                    rest = text[len(lead.strip()) :].lstrip(" .:—–-")
                    if rest:
                        buffer.append(rest)
                    prev = line
                    continue
            if _is_heading(line, body_size):
                if buffer:
                    add_text(_join_lines(buffer))
                    buffer = []
                if (
                    heading_buf is not None
                    and prev is not None
                    and heading_buf[1].style == line.style
                    and line.bbox[1] - prev.bbox[3] < 0.9 * line.size
                    and not text[:1].isupper()
                ):
                    heading_buf = (heading_buf[0] + " " + text, heading_buf[1])  # a wrapped heading
                else:
                    emit_heading()
                    heading_buf = (text, line)
                prev = line
                continue
            emit_heading()
            buffer.append(line.text)
            prev = line
        emit_heading()
        if buffer:
            add_text(_join_lines(buffer))
    flush()

    # --- abstract when unlabelled --------------------------------------------
    if not paper.sections_of(SectionKind.ABSTRACT):
        candidates = [t for t in pre_heading if _prose_like(t)]
        if candidates:
            abstract = Section(kind=SectionKind.ABSTRACT, title="Abstract")
            abstract.spans = [new_span(s, SectionKind.ABSTRACT) for s in split_sentences(candidates[0])]
            paper.sections.insert(0, abstract)

    paper.sections = [s for s in paper.sections if s.spans]

    # Some papers (short reports, many Nature letters) have no "Results"
    # heading at all: the body runs on untitled. Treat substantial prose under
    # unrecognised headings as Results so it can be cited as a source.
    if not paper.sections_of(SectionKind.RESULTS):
        has_intro = bool(paper.sections_of(SectionKind.INTRO))
        seen_intro = False
        group: list[Section] = []
        for section in paper.sections:
            if section.kind is SectionKind.INTRO:
                seen_intro = True
            elif section.kind is SectionKind.OTHER and (seen_intro or not has_intro):
                group.append(section)
        # With an Introduction, everything between it and the next recognised
        # part is the body; without one, only sections that are substantial.
        if has_intro and sum(len(s.text) for s in group) > 1500:
            chosen = group
        else:
            chosen = [s for s in group if len(s.text) > 1500]
        for section in chosen:
            section.kind = SectionKind.RESULTS
            for span in section.spans:
                span.section = SectionKind.RESULTS

    # --- rights ---------------------------------------------------------------
    # The reader supplied this copy. Figures are shown from it, in the reader's
    # own browser; only a permissive licence lets us keep or share crops.
    if paper.licence in DISPLAY_OK_LICENCES:
        paper.rights_tier = RightsTier.A_OPEN
    else:
        paper.rights_tier = RightsTier.C_PDF_ONLY

    if not paper.figures:
        paper.add_gap(
            "no_figures_found",
            "No figure captions were recognised in this PDF. The walkthrough is "
            "built from the text alone.",
        )
    _check_narrative(paper)
    return result
