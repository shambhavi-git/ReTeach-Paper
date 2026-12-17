"""Find the panel letters in a figure image.

Geometry cannot segment biology figures: a 60-point grid search over the
whitespace splitter never beat 5 of 40 real figures
(research/panel-testset/FINDINGS.md). Panels are grouped by a bold letter and a
heading, not by a gutter, so the letter is the thing to find.

No OCR engine is installed in this environment (no tesseract binary, no
pytesseract, easyocr, paddleocr, rapidocr or opencv; PyMuPDF 2.0 is present but
its ``get_textpage_ocr`` needs tesseract). That turns out to matter less than it
sounds, because we are never doing free recognition: the caption parser hands us
the exact letter set, so the task is "is this glyph an A, a B or a C?" over a
handful of known targets. That is a template match, which numpy and Pillow can
do on their own.

How it works:

1. **Threshold and label.** Dark pixels, two-pass connected components. Each
   component is a glyph candidate with a bounding box.
2. **Filter by shape.** Panel letters are roughly as tall as they are wide and
   occupy a sane share of their box. The one exception is a bold "I", which is a
   solid bar; it is kept explicitly (seen in PMC10615848 gr3/gr4, PMC10354834
   f0002, PMC10514716 f0002/f0006, where the generic filter dropped it).
3. **Match against the caption's letters only.** Reference glyphs are rendered
   from a bold sans font, which is what these journals typeset panel letters in.
   Both cases are tried, because captions say "(a)" where the image prints "A"
   (PMC10097595, Nature Neuroscience).
4. **Anchor on height.** Within one figure all panel letters share a height, and
   they are taller than the body text around them: in PMC10101647 g004 the
   letters are 13 px while "Day 1" and "Control" are 7-8 px. So a glyph that
   matches strongly sets the height, and every other glyph at that height is
   then admitted on a much lower score. Without this step the true C, E and B in
   g004, elife-86842 fig5 and f0005 all scored 0.69-0.78 and were lost under a
   flat 0.80 bar.
5. **Fall back to the left margin.** Some journals set panel letters light and
   thin rather than bold (eLife 86842 fig3), so no glyph reaches the strong bar.
   There we look instead for a column of glyphs down the left margin, which is
   where panel letters live, and accept a weaker score from them.

Everything here reports what it is unsure about. A letter we could not find is
named, not guessed at.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence

import numpy as np

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover
    Image = ImageDraw = ImageFont = None  # type: ignore[assignment]


#: Ink is darker than this (0 = black, 1 = white).
INK_LEVEL = 0.55

#: A glyph this similar to its template is trusted on its own and sets the
#: height all the other panel letters are expected to share.
STRONG_SCORE = 0.86

#: Once the height is known, a glyph at that height needs only this much.
RELAXED_SCORE = 0.62

#: In the left-margin fallback there is no strong anchor, so the bar sits
#: between the two: high enough to exclude noise, low enough for thin type.
MARGIN_SCORE = 0.70

#: Panel letters sit within this share of the figure width from the left edge
#: of their panel. Used only by the fallback.
MARGIN_FRACTION = 0.12

#: Height band, as a share of the anchor height, that counts as "the same size".
HEIGHT_TOLERANCE = 0.22

#: A solid upright bar cannot be template-matched (correlation is undefined),
#: so it is scored on shape alone. This is the confidence that carries.
BAR_SCORE = 0.88

#: Shape limits for a letter-like component, as a share of figure height.
MIN_GLYPH_HEIGHT_FRAC = 0.004
MAX_GLYPH_HEIGHT_FRAC = 0.10
MIN_GLYPH_PX = 5

#: Fonts to render reference glyphs from, in order of preference. These are
#: bold sans faces; biology journals set panel letters in Helvetica or Arial.
FONT_CANDIDATES = (
    str(Path(__file__).parent / "fonts" / "DejaVuSans-Bold.ttf"),  # shipped, so every deployment has one
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/calibrib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
)

#: Size the reference glyph is rendered at before both sides are normalised.
TEMPLATE_SIZE = 48

#: Side of the square both glyph and template are resampled to for comparison.
PATCH_SIDE = 16


@dataclass
class Glyph:
    """One detected panel letter."""

    label: str
    box: tuple[int, int, int, int]  # left, top, right, bottom
    score: float
    at_anchor_height: bool = False

    @property
    def height(self) -> int:
        return self.box[3] - self.box[1]

    @property
    def width(self) -> int:
        return self.box[2] - self.box[0]


def font_path() -> Optional[str]:
    """The first bold sans font we can render reference glyphs from."""
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return None


_TEMPLATES: dict[tuple[str, str], np.ndarray] = {}


def _render_template(text: str, path: str) -> Optional[np.ndarray]:
    """A normalised patch of ``text`` set in the given font."""
    if ImageFont is None:  # pragma: no cover
        return None
    key = (text, path)
    if key in _TEMPLATES:
        return _TEMPLATES[key]
    font = ImageFont.truetype(path, TEMPLATE_SIZE)
    canvas = Image.new("L", (TEMPLATE_SIZE * 3, TEMPLATE_SIZE * 3), 255)
    ImageDraw.Draw(canvas).text(
        (TEMPLATE_SIZE // 2, TEMPLATE_SIZE // 2), text, font=font, fill=0
    )
    ink = 255 - np.asarray(canvas)
    rows, cols = np.nonzero(ink > 100)
    if rows.size == 0:  # pragma: no cover - a glyph the font cannot draw
        return None
    crop = ink[rows.min() : rows.max() + 1, cols.min() : cols.max() + 1]
    patch = _to_patch(crop)
    _TEMPLATES[key] = patch
    return patch


def _to_patch(array: np.ndarray) -> np.ndarray:
    """Resample an ink array to a fixed square in 0..1, where 1 is ink."""
    if array.dtype == bool:
        array = array.astype(np.uint8) * 255
    image = Image.fromarray(array.astype(np.uint8))
    image = image.resize((PATCH_SIDE, PATCH_SIDE), Image.BILINEAR)
    return np.asarray(image, dtype=np.float32) / 255.0


def similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Normalised cross-correlation of two patches, in -1..1."""
    a = a - a.mean()
    b = b - b.mean()
    denominator = float(np.sqrt((a * a).sum() * (b * b).sum()))
    if denominator <= 0:
        return 0.0
    return float((a * b).sum() / denominator)


def connected_components(mask: np.ndarray) -> list[tuple[int, int, int, int, int]]:
    """8-connected components of a boolean mask.

    Returns (left, top, right, bottom, pixel_count) per component. Written as a
    run-length two-pass union-find rather than per-pixel, because the figures
    rendered from PDFs at 300 dpi reach 1,500 x 2,100 px and a per-pixel loop
    takes minutes there.
    """
    height, width = mask.shape
    runs_per_row: list[list[tuple[int, int]]] = []
    for y in range(height):
        row = mask[y]
        if not row.any():
            runs_per_row.append([])
            continue
        edges = np.diff(row.astype(np.int8))
        starts = (np.flatnonzero(edges == 1) + 1).tolist()
        ends = (np.flatnonzero(edges == -1) + 1).tolist()
        if row[0]:
            starts.insert(0, 0)
        if row[-1]:
            ends.append(width)
        runs_per_row.append(list(zip(starts, ends)))

    parent = [0]

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    next_label = 1
    labels_per_row: list[list[int]] = []
    previous_runs: list[tuple[int, int]] = []
    previous_labels: list[int] = []
    for y in range(height):
        runs = runs_per_row[y]
        current: list[int] = []
        for start, end in runs:
            # 8-connectivity: a run touches the row above if it overlaps when
            # widened by one pixel on each side.
            touching = [
                label
                for (prev_start, prev_end), label in zip(previous_runs, previous_labels)
                if prev_start < end + 1 and start - 1 < prev_end
            ]
            if touching:
                smallest = min(touching)
                current.append(smallest)
                for label in touching:
                    union(smallest, label)
            else:
                parent.append(next_label)
                current.append(next_label)
                next_label += 1
        labels_per_row.append(current)
        previous_runs, previous_labels = runs, current

    boxes: dict[int, list[int]] = {}
    for y in range(height):
        for (start, end), label in zip(runs_per_row[y], labels_per_row[y]):
            root = find(label)
            box = boxes.get(root)
            if box is None:
                boxes[root] = [start, y, end, y + 1, end - start]
            else:
                box[0] = min(box[0], start)
                box[1] = min(box[1], y)
                box[2] = max(box[2], end)
                box[3] = max(box[3], y + 1)
                box[4] += end - start
    return [tuple(b) for b in boxes.values()]  # type: ignore[misc]


def _looks_like_a_letter(
    width: int, height: int, fill: float, min_h: float, max_h: float
) -> bool:
    """Shape test for a glyph candidate.

    The fill ceiling has an exception for a solid bar: a bold "I" is a filled
    rectangle with fill near 1.0, and dropping it cost us the letter I in six
    figures (PMC10615848 gr3 and gr4, PMC10354834 f0002, PMC10514716 f0002 and
    f0006, PMC10284381 g001).
    """
    if height < min_h or height > max_h:
        return False
    if width < 2 or width > height * 1.8:
        return False
    if fill < 0.2:
        return False
    if fill <= 0.92:
        return True
    # Near-solid: only a narrow upright bar, which is what a bold I is.
    return width <= max(3, height * 0.45)


def glyph_candidates(gray: np.ndarray) -> list[tuple[int, int, int, int, float]]:
    """Letter-shaped components: (left, top, right, bottom, fill)."""
    height = gray.shape[0]
    min_h = max(MIN_GLYPH_PX, height * MIN_GLYPH_HEIGHT_FRAC)
    max_h = height * MAX_GLYPH_HEIGHT_FRAC
    mask = gray < INK_LEVEL
    out = []
    for left, top, right, bottom, pixels in connected_components(mask):
        box_w, box_h = right - left, bottom - top
        fill = pixels / float(box_w * box_h)
        if _looks_like_a_letter(box_w, box_h, fill, min_h, max_h):
            out.append((left, top, right, bottom, fill))
    return out


def _score_candidates(
    gray: np.ndarray,
    candidates: Sequence[tuple[int, int, int, int, float]],
    labels: Sequence[str],
    path: str,
) -> list[tuple[tuple[int, int, int, int], dict[str, float]]]:
    """For each candidate, how well it matches each expected label."""
    templates: dict[str, list[np.ndarray]] = {}
    for label in set(labels):
        # Multi-character labels ("S1", "ii") are not single glyphs; the caption
        # parser emits them for inset or supplementary callouts. Skip them
        # rather than match them against a letter.
        if len(label) != 1 or not label.isalpha():
            continue
        for variant in {label, label.swapcase()}:
            patch = _render_template(variant, path)
            if patch is not None:
                templates.setdefault(label, []).append(patch)
    if not templates:
        return []

    mask = gray < INK_LEVEL
    scored = []
    for left, top, right, bottom, fill in candidates:
        patch = _to_patch(mask[top:bottom, left:right])
        if patch.std() == 0:
            # A solid rectangle carries no shape at all, so cross-correlation
            # is zero against every template by definition. The only letter it
            # can be is a bar, and in practice it is a bold sans "I": that is
            # exactly the component at (206, 24)-(209, 52) in PMC10514716
            # f0002, 3 px by 28 px, which this branch recovers and the plain
            # template match lost in six figures.
            scores = {label: 0.0 for label in templates}
            if "I" in templates and _is_a_bar(right - left, bottom - top, fill):
                scores["I"] = BAR_SCORE
            scored.append(((left, top, right, bottom), scores))
            continue
        scores = {
            label: max(similarity(patch, t) for t in variants)
            for label, variants in templates.items()
        }
        # Same reasoning for a bar that is not perfectly uniform after
        # resampling: its correlation is meaningless, so judge it on shape.
        if "I" in templates and _is_a_bar(right - left, bottom - top, fill):
            scores["I"] = max(scores.get("I", 0.0), BAR_SCORE)
        scored.append(((left, top, right, bottom), scores))
    return scored


def _is_a_bar(width: int, height: int, fill: float) -> bool:
    """True when a component is a solid upright bar, i.e. a bold sans I."""
    return fill >= 0.9 and width <= max(3, height * 0.3) and height >= MIN_GLYPH_PX


def starts_a_line(
    box: tuple[int, int, int, int],
    others: Sequence[tuple[int, int, int, int]],
) -> bool:
    """True when nothing of similar size sits immediately to this glyph's left.

    A panel letter begins its line: it is the first mark of its block, with the
    heading to its right. A letter *inside* a word has a neighbour a fraction of
    a letter-width to its left, which is how "GABA" in PMC10615848 gr3 offered a
    convincing "A" and "G" that are not panels at all.

    The test is deliberately one-sided. Requiring space on *both* sides also
    rejects true panel letters, because a heading often starts only a few pixels
    after the letter: it cost us the real A in PMC10097595 Fig12 and all three
    letters in eLife 86842 fig2-figsupp2 before the rule was narrowed.
    """
    left, top, right, bottom = box
    height = bottom - top
    gap = max(3.0, height * 1.2)
    for other in others:
        if other == box:
            continue
        other_height = other[3] - other[1]
        if not (0.6 * height <= other_height <= 1.6 * height):
            continue
        overlap = min(bottom, other[3]) - max(top, other[1])
        if overlap < height * 0.5:
            continue  # not on the same line
        if 0 <= left - other[2] <= gap:
            return False
    return True


def _assign(
    scored: Sequence[tuple[tuple[int, int, int, int], dict[str, float]]],
    labels: Sequence[str],
    anchor_height: float,
    strong_bar: float,
    relaxed_bar: float,
) -> list[Glyph]:
    """One glyph per label, preferring glyphs at the anchor height."""
    tolerance = max(2.0, anchor_height * HEIGHT_TOLERANCE)
    all_boxes = [box for box, _ in scored]
    offers: list[tuple[bool, float, str, tuple[int, int, int, int]]] = []
    for box, scores in scored:
        glyph_height = box[3] - box[1]
        at_height = abs(glyph_height - anchor_height) <= tolerance
        if at_height and not starts_a_line(box, all_boxes):
            continue
        bar = relaxed_bar if at_height else strong_bar
        for label, score in scores.items():
            if label in labels and score >= bar:
                offers.append((at_height, score, label, box))

    # Greedy: the best offer wins its label and its box, which is enough here
    # because the per-label scores are far apart once the height filter has run.
    offers.sort(key=lambda o: (not o[0], -o[1]))
    taken_labels: set[str] = set()
    taken_boxes: set[tuple[int, int, int, int]] = set()
    chosen: list[Glyph] = []
    for at_height, score, label, box in offers:
        if label in taken_labels or box in taken_boxes:
            continue
        taken_labels.add(label)
        taken_boxes.add(box)
        chosen.append(Glyph(label=label, box=box, score=score, at_anchor_height=at_height))
    chosen.sort(key=lambda g: labels.index(g.label))
    return chosen


def find_panel_letters(
    gray: np.ndarray, expected_labels: Sequence[str]
) -> tuple[list[Glyph], list[str]]:
    """Locate the caption's panel letters in the image.

    Returns the glyphs found and notes explaining what happened. Labels that
    could not be found are simply absent; the caller decides what that means.
    """
    labels = list(expected_labels)
    notes: list[str] = []
    if not labels:
        return [], ["no caption labels to look for"]

    path = font_path()
    if path is None:  # pragma: no cover - depends on the host
        return [], [
            "no bold sans font available to render reference glyphs, so panel "
            "letters cannot be matched"
        ]

    single = [l for l in labels if len(l) == 1 and l.isalpha()]
    if len(single) < len(labels):
        skipped = [l for l in labels if l not in single]
        notes.append(
            f"{', '.join(skipped)} is not a single letter, so it is not looked "
            "for in the image"
        )
    if not single:
        return [], notes + ["none of the caption labels is a single letter"]

    candidates = glyph_candidates(gray)
    if not candidates:
        return [], notes + ["no letter-shaped marks found in the image"]
    scored = _score_candidates(gray, candidates, single, path)
    if not scored:
        return [], notes + ["no reference glyphs could be rendered"]

    # Anchors: glyphs that match a caption letter strongly on their own.
    anchors = [
        (box, max(scores.items(), key=lambda kv: kv[1]))
        for box, scores in scored
    ]
    all_boxes = [box for box, _ in scored]
    strong_any = [
        box
        for box, (label, score) in anchors
        if score >= STRONG_SCORE
        and label in single
        # A bar scores by shape, not by match, so it must not set the height:
        # any thin tick or rule in the figure would then pass for a panel
        # letter. It cost us the anchor in PMC10284381 g003, where a 5 px bar
        # replaced the real 18 px one.
        and not _is_a_bar(box[2] - box[0], box[3] - box[1], 1.0)
    ]
    # Prefer anchors that stand alone, because a letter inside a word gives a
    # body-text height and drags every other glyph down with it. Fall back to
    # all strong matches if isolation leaves none.
    strong = [b for b in strong_any if starts_a_line(b, all_boxes)] or strong_any
    if strong:
        heights = sorted(b[3] - b[1] for b in strong)
        anchor_height = float(heights[len(heights) // 2])
        notes.append(f"panel letters are about {anchor_height:.0f} px tall")
        glyphs = _assign(scored, single, anchor_height, STRONG_SCORE, RELAXED_SCORE)
        return glyphs, notes

    # Fallback for journals that set panel letters light rather than bold
    # (eLife 86842 fig3): no glyph is strong, so use position instead. Panel
    # letters sit at the left of their panel, so look for a column of glyphs
    # near the left edge and let those set the height.
    width = gray.shape[1]
    margin = width * MARGIN_FRACTION
    near_left = [
        (box, scores)
        for box, scores in scored
        if box[0] <= margin and max(scores.values()) >= MARGIN_SCORE
    ]
    if not near_left:
        return [], notes + ["no glyph matched a caption label confidently"]
    heights = sorted(b[3] - b[1] for b, _ in near_left)
    anchor_height = float(heights[len(heights) // 2])
    notes.append(
        f"no bold panel letter found; using the left margin, where letters are "
        f"about {anchor_height:.0f} px tall"
    )
    glyphs = _assign(scored, single, anchor_height, MARGIN_SCORE, MARGIN_SCORE)
    return glyphs, notes
