"""Locate each lettered panel inside a figure image.

This is the weakest link in the pipeline. A plain whitespace split (XY-cut)
matched the caption's panel count on only 4 of 20 real figures in our research,
and published detectors fall from about 0.87 mAP on familiar figures to 0.3-0.4
on unfamiliar ones.

So this module is deliberately not a detector that always answers. It is a
*reconciler*: it proposes regions from the image, checks them against the panel
letters the caption gives us, and reports a confidence. When the two disagree,
the caller teaches the whole figure and points at regions instead of pretending
to have found panels.

Why a geometric approach is still worth having:
  - it is free, runs offline and gives a strong prior for the vision model
  - most multi-panel biology figures really are laid out on a grid of gutters
  - its failures are predictable, so they can be detected rather than hidden

Known failure modes, all seen in the corpora and all detected here:
  - staggered rows with no full-width gutter (DCAF10 Figs 4-5: 2 boxes, 13 panels)
  - section header bars, which split a figure into bands that are not panels
  - shared legends and colour bars, which read as extra panels
  - paired sub-plots inside one lettered panel (eLife Fig 1: 19 boxes, 11 letters)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional, Sequence

if TYPE_CHECKING:  # pragma: no cover
    from .glyphs import Glyph

try:  # Pillow is required for real images, but the maths is testable without it.
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None  # type: ignore[assignment]

import numpy as np

#: A region smaller than this share of the figure is furniture, not a panel.
MIN_REGION_AREA = 0.004

#: Rows/columns at least this white are treated as background.
WHITE_THRESHOLD = 0.985

#: A gutter narrower than this share of the figure does not separate panels.
MIN_GUTTER = 0.012

#: Below this, the caller must not rely on the boxes.
LOW_CONFIDENCE = 0.5

#: Share of adjacent letter pairs that must run in the caption's order before
#: the located letters are believed to be the panel letters. Below it, the
#: match is scrambled rather than merely irregular.
MIN_ORDER_AGREEMENT = 0.8


@dataclass
class Region:
    """A candidate panel box in pixels: (left, top, right, bottom)."""

    box: tuple[int, int, int, int]
    label: Optional[str] = None

    @property
    def width(self) -> int:
        return self.box[2] - self.box[0]

    @property
    def height(self) -> int:
        return self.box[3] - self.box[1]

    @property
    def area(self) -> int:
        return self.width * self.height


@dataclass
class Segmentation:
    """The result of trying to find panels in one figure image."""

    regions: list[Region] = field(default_factory=list)
    confidence: float = 0.0
    method: str = "none"
    notes: list[str] = field(default_factory=list)
    expected_labels: list[str] = field(default_factory=list)

    @property
    def usable(self) -> bool:
        """True when the caller may rely on the boxes.

        False means: teach the whole figure and let the model point at regions.
        """
        return self.confidence >= LOW_CONFIDENCE and bool(self.regions)

    @property
    def labelled(self) -> list[Region]:
        return [r for r in self.regions if r.label]


def to_gray(image) -> np.ndarray:
    """Greyscale array in 0..1, where 1 is white."""
    if hasattr(image, "convert"):
        arr = np.asarray(image.convert("L"), dtype=np.float32) / 255.0
    else:
        arr = np.asarray(image, dtype=np.float32)
        if arr.ndim == 3:
            arr = arr.mean(axis=2)
        if arr.max() > 1.0:
            arr = arr / 255.0
    return arr


def _background_value(gray: np.ndarray) -> float:
    """Most figures are white-on-white, but some are drawn on grey or black."""
    border = np.concatenate(
        [gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]]
    )
    return float(np.median(border))


def _blank_runs(occupied: np.ndarray, min_run: int) -> list[tuple[int, int]]:
    """Index ranges where ``occupied`` is False for at least ``min_run``."""
    runs: list[tuple[int, int]] = []
    start: Optional[int] = None
    for i, filled in enumerate(occupied):
        if not filled and start is None:
            start = i
        elif filled and start is not None:
            if i - start >= min_run:
                runs.append((start, i))
            start = None
    if start is not None and len(occupied) - start >= min_run:
        runs.append((start, len(occupied)))
    return runs


def _split_axis(gray: np.ndarray, axis: int, background: float) -> list[tuple[int, int]]:
    """Split along one axis at background gutters. Returns index ranges."""
    ink = np.abs(gray - background) > (1.0 - WHITE_THRESHOLD)
    profile = ink.mean(axis=1 - axis)
    occupied = profile > 0.002
    length = len(occupied)
    min_gutter = max(3, int(length * MIN_GUTTER))

    gutters = _blank_runs(occupied, min_gutter)
    bounds: list[tuple[int, int]] = []
    cursor = 0
    for start, end in gutters:
        if start > cursor:
            bounds.append((cursor, start))
        cursor = end
    if cursor < length:
        bounds.append((cursor, length))
    return [(a, b) for a, b in bounds if b - a > length * 0.03]


def xy_cut(gray: np.ndarray, depth: int = 3) -> list[tuple[int, int, int, int]]:
    """Recursively split a figure at background gutters.

    The classic approach, kept because it is cheap and its failures are
    predictable. It is a *proposal* step, never the final answer.
    """
    background = _background_value(gray)
    height, width = gray.shape
    boxes: list[tuple[int, int, int, int]] = []

    def recurse(left: int, top: int, right: int, bottom: int, level: int) -> None:
        tile = gray[top:bottom, left:right]
        if tile.size == 0:
            return
        if level >= depth:
            boxes.append((left, top, right, bottom))
            return

        rows = _split_axis(tile, 0, background)
        cols = _split_axis(tile, 1, background)
        # Split on whichever axis actually divides the tile.
        if len(rows) > 1:
            for a, b in rows:
                recurse(left, top + a, right, top + b, level + 1)
        elif len(cols) > 1:
            for a, b in cols:
                recurse(left + a, top, left + b, bottom, level + 1)
        else:
            boxes.append((left, top, right, bottom))

    recurse(0, 0, width, height, 0)

    total = float(height * width)
    kept: list[tuple[int, int, int, int]] = []
    for box in boxes:
        left, top, right, bottom = box
        if (right - left) * (bottom - top) / total < MIN_REGION_AREA:
            continue
        # A region with no ink is background, not a panel. Without this an
        # empty figure returns one whole-image "panel".
        tile = gray[top:bottom, left:right]
        if tile.size == 0 or not (np.abs(tile - background) > (1.0 - WHITE_THRESHOLD)).any():
            continue
        kept.append(box)
    return kept


def _grid_shape(count: int) -> Optional[tuple[int, int]]:
    """A plausible rows x columns layout for ``count`` panels, if one exists."""
    for cols in range(1, 7):
        rows = -(-count // cols)
        if rows * cols == count and rows <= 8:
            return rows, cols
    return None


def segment(
    image,
    expected_labels: Sequence[str] = (),
    caption_confidence: float = 0.0,
) -> Segmentation:
    """Find panel regions in a figure image and reconcile them with the caption.

    ``expected_labels`` comes from the caption parser. It is the ground truth
    for *how many* panels exist and what they are called; the image only has to
    say *where* they are. When the two disagree we lower the confidence rather
    than forcing a match.
    """
    gray = to_gray(image)
    expected = list(expected_labels)
    notes: list[str] = []

    boxes = xy_cut(gray)
    regions = [Region(box=b) for b in boxes]

    if not expected:
        return Segmentation(
            regions=regions,
            confidence=0.0,
            method="xy-cut",
            notes=["no panel labels from the caption, so regions cannot be named"],
            expected_labels=expected,
        )

    if not regions:
        return Segmentation(
            confidence=0.0,
            method="xy-cut",
            notes=["no regions found in the image"],
            expected_labels=expected,
        )

    found, want = len(regions), len(expected)
    confidence = 0.0

    if found == want:
        confidence = 0.75
        notes.append(f"{found} regions match {want} caption labels")
    elif found < want:
        # The classic failure: staggered rows with no full-width gutter.
        confidence = 0.2
        notes.append(
            f"found {found} regions for {want} labels; panels are probably "
            "merged (staggered layout or no clear gutter)"
        )
    else:
        # Extra regions are usually legends, colour bars or sub-plots.
        ratio = want / found
        confidence = 0.35 if ratio >= 0.6 else 0.15
        notes.append(
            f"found {found} regions for {want} labels; the extra regions are "
            "probably legends, colour bars or sub-plots within a panel"
        )

    if confidence >= 0.5:
        _assign_labels(regions, expected)
        shape = _grid_shape(want)
        if shape:
            notes.append(f"laid out as {shape[0]} x {shape[1]}")

    # The caption's own confidence caps ours: labels we do not trust cannot
    # make the geometry trustworthy.
    if caption_confidence:
        confidence = min(confidence, caption_confidence)

    return Segmentation(
        regions=regions,
        confidence=confidence,
        method="xy-cut",
        notes=notes,
        expected_labels=expected,
    )


def _assign_labels(regions: list[Region], labels: Sequence[str]) -> None:
    """Name regions in reading order: top to bottom, then left to right.

    Rows are grouped by vertical overlap rather than exact top edge, because
    panels in a row are rarely aligned to the pixel.
    """
    if not regions:
        return
    heights = [r.height for r in regions]
    tolerance = max(8, int(np.median(heights) * 0.4))

    ordered = sorted(regions, key=lambda r: (r.box[1], r.box[0]))
    rows: list[list[Region]] = []
    for region in ordered:
        placed = False
        for row in rows:
            if abs(row[0].box[1] - region.box[1]) <= tolerance:
                row.append(region)
                placed = True
                break
        if not placed:
            rows.append([region])

    flat = [r for row in rows for r in sorted(row, key=lambda r: r.box[0])]
    for region, label in zip(flat, labels):
        region.label = label


def grow_regions(
    glyphs: Sequence["Glyph"], width: int, height: int
) -> list[Region]:
    """Turn located panel letters into panel boxes.

    A panel letter marks the top-left corner of its panel, so each panel runs
    from its letter rightwards until the next letter on the same row, and
    downwards until the first letter of the next row. That is the rule the
    figures themselves follow: in PMC10101647 g004 the letters A, B, C sit at
    x=5 down the left and D, E at x=477 down the right, and the panels are
    exactly the blocks those letters open.

    Rows are grouped by the letters' vertical positions rather than by
    whitespace, which is the whole point: the gutters in these figures do not
    line up (FINDINGS.md), but the letters do.
    """
    if not glyphs:
        return []

    marks = sorted(glyphs, key=lambda g: (g.box[1], g.box[0]))
    # Group into rows by top edge. The tolerance is generous because a panel
    # letter sits at the top of its panel, and panels in a row differ in height.
    tolerance = max(8, int(np.median([g.height for g in marks]) * 2.0))
    rows: list[list["Glyph"]] = []
    for mark in marks:
        for row in rows:
            if abs(row[0].box[1] - mark.box[1]) <= tolerance:
                row.append(mark)
                break
        else:
            rows.append([mark])
    for row in rows:
        row.sort(key=lambda g: g.box[0])

    regions: list[Region] = []
    for index, row in enumerate(rows):
        # The row ends where the next row's letters begin.
        if index + 1 < len(rows):
            bottom = min(g.box[1] for g in rows[index + 1])
        else:
            bottom = height
        top = min(g.box[1] for g in row)
        for position, mark in enumerate(row):
            left = mark.box[0]
            right = row[position + 1].box[0] if position + 1 < len(row) else width
            if right - left < 4 or bottom - top < 4:
                continue
            regions.append(
                Region(box=(max(0, left), max(0, top), min(width, right), min(height, bottom)),
                       label=mark.label)
            )
    return regions


def _letters_in_reading_order(glyphs: Sequence["Glyph"], labels: Sequence[str]) -> bool:
    """True when the located letters lie in a consistent reading order.

    If our matches put B above A, or scatter the letters at random, we have
    matched the wrong marks and must not be trusted. But "reading order" has
    two forms in real figures and both are common, so both are accepted:

      row-major    : across each row, then down (PMC10284381 g001)
      column-major : down each column, then across (PMC10101647 g004, where
                     A, B, C run down the left at x=5 and D, E down the right
                     at x=477)

    Checking only row-major refused all 17 figures whose letters were located
    correctly, which is how this bug was found.

    The caption's own order is the reference, not the alphabet, because captions
    do depart from it: PMC10615848 gr5 lists A, B, D, C, E.
    """
    order = {label: i for i, label in enumerate(labels)}
    placed = [g for g in glyphs if g.label in order]
    if len(placed) < 2:
        return True
    unit = max(1.0, float(np.median([g.height for g in placed])) * 2.0)

    row_major = sorted(placed, key=lambda g: (round(g.box[1] / unit), g.box[0]))
    column_major = sorted(placed, key=lambda g: (round(g.box[0] / unit), g.box[1]))
    for arrangement in (row_major, column_major):
        sequence = [order[g.label] for g in arrangement]
        if sequence == sorted(sequence):
            return True
    return False


def _reading_order_agreement(glyphs: Sequence["Glyph"], labels: Sequence[str]) -> float:
    """How much of the caption's order the located letters respect, in 0..1.

    The strict check above is a veto, and on real figures it vetoes too much:
    PMC10284381 g002 has all eight letters located exactly right, but panel E
    opens a new block below F and G, so neither pure reading direction holds.
    Refusing that figure throws away a correct answer.

    So the ordering is scored instead of judged. The fraction of adjacent pairs
    that run the right way is a good measure: a layout that is merely irregular
    keeps most pairs, while a scrambled match (a stray tick mark read as "I"
    inside panel A, as in PMC10514716 f0002) breaks many.
    """
    order = {label: i for i, label in enumerate(labels)}
    placed = [g for g in glyphs if g.label in order]
    if len(placed) < 2:
        return 1.0
    unit = max(1.0, float(np.median([g.height for g in placed])) * 2.0)

    best = 0.0
    for key in (
        lambda g: (round(g.box[1] / unit), g.box[0]),
        lambda g: (round(g.box[0] / unit), g.box[1]),
    ):
        sequence = [order[g.label] for g in sorted(placed, key=key)]
        pairs = len(sequence) - 1
        kept = sum(1 for a, b in zip(sequence, sequence[1:]) if a < b)
        best = max(best, kept / pairs)
    return best


def segment_by_letters(
    image,
    expected_labels: Sequence[str] = (),
    caption_confidence: float = 0.0,
) -> Segmentation:
    """Locate panels by finding their letters, then growing regions around them.

    This is the segmenter the measurement called for: geometry alone peaked at
    5 of 40 real figures and a 60-point grid search never beat it, because
    panels are grouped by a bold letter and a heading rather than by whitespace
    (research/panel-testset/FINDINGS.md).

    Three sources are reconciled, as SYNTHESIS.md section 4 sets out:

      1. the caption's label set, which says how many panels there are;
      2. the letters found in the image, which say where they are;
      3. the geometric proposals from ``xy_cut``, which neither decides nor
         vetoes but does raise confidence when it agrees.

    The calibration contract is unchanged: when the three disagree, confidence
    falls below ``LOW_CONFIDENCE`` and the caller teaches the whole figure.
    """
    from .glyphs import find_panel_letters  # local: keeps panels importable alone

    gray = to_gray(image)
    height, width = gray.shape
    expected = list(expected_labels)
    notes: list[str] = []

    if not expected:
        return Segmentation(
            regions=[Region(box=b) for b in xy_cut(gray)],
            confidence=0.0,
            method="letters",
            notes=["no panel labels from the caption, so regions cannot be named"],
            expected_labels=expected,
        )

    glyphs, glyph_notes = find_panel_letters(gray, expected)
    notes.extend(glyph_notes)

    # Labels the caption gives that are not single letters (S1, M1, ii) are
    # caption-parser artifacts or sub-panel callouts, not panels we can locate.
    letter_labels = [l for l in expected if len(l) == 1 and l.isalpha()]
    found = {g.label for g in glyphs}
    missing = [l for l in letter_labels if l not in found]

    if not glyphs:
        return Segmentation(
            regions=[Region(box=b) for b in xy_cut(gray)],
            confidence=0.0,
            method="letters",
            notes=notes + ["no panel letters could be read, so panels are not located"],
            expected_labels=expected,
        )

    regions = grow_regions(glyphs, width, height)

    confidence = 0.0
    if missing:
        notes.append(
            f"found {len(found)} of {len(letter_labels)} panel letters; "
            f"{', '.join(missing)} could not be located"
        )
    elif _reading_order_agreement(glyphs, letter_labels) < MIN_ORDER_AGREEMENT:
        notes.append(
            "the letters found do not run in the caption's order, so they are "
            "probably not the panel letters"
        )
    else:
        confidence = 0.8
        notes.append(f"all {len(letter_labels)} panel letters located")
        if not _letters_in_reading_order(glyphs, letter_labels):
            # Located but laid out irregularly: the crops are still right, the
            # grid story is not. Worth saying, not worth refusing over.
            confidence = 0.7
            notes.append(
                "the panels are not on a simple grid, so the regions follow the "
                "letters rather than a row-and-column layout"
            )
        if len(letter_labels) < len(expected):
            extra = [l for l in expected if l not in letter_labels]
            confidence = 0.65
            notes.append(
                f"{', '.join(extra)} is not a panel letter in the image, so that "
                "part of the caption is not covered by a region"
            )
        # The geometric proposal is a third opinion. Agreement on the count is
        # weak evidence that the layout really is what we think it is.
        proposals = xy_cut(gray)
        if len(proposals) == len(regions):
            confidence = min(0.9, confidence + 0.1)
            notes.append("the whitespace split agrees on the number of panels")

        # The weakest glyph drags the whole figure down: one bad letter means
        # one wrong crop, and a wrong crop is worse than no crop.
        weakest = min(g.score for g in glyphs)
        if weakest < 0.7:
            confidence = min(confidence, 0.45)
            notes.append(
                f"the weakest letter match scored {weakest:.2f}, which is too "
                "low to rely on"
            )

    if caption_confidence:
        confidence = min(confidence, caption_confidence)

    return Segmentation(
        regions=regions,
        confidence=confidence,
        method="letters",
        notes=notes,
        expected_labels=expected,
    )


def crop(image, region: Region, pad: int = 4):
    """Crop a region, with a little padding so axis labels are not clipped."""
    if Image is None:  # pragma: no cover
        raise RuntimeError("Pillow is required to crop images")
    left, top, right, bottom = region.box
    width, height = image.size
    return image.crop(
        (
            max(0, left - pad),
            max(0, top - pad),
            min(width, right + pad),
            min(height, bottom + pad),
        )
    )
