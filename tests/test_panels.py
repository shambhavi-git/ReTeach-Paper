"""Tests for panel segmentation.

The behaviour that matters is calibration: the segmenter must never claim a
layout it has not solved. Measured on 40 real figures it is correct 2/2 of the
times it reports "usable", and refuses the other 38. These tests pin that
behaviour down with synthetic layouts whose answers are known exactly.
"""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.panels import (  # noqa: E402
    LOW_CONFIDENCE,
    Region,
    _assign_labels,
    segment,
    to_gray,
    xy_cut,
)


def grid_figure(rows: int, cols: int, cell: int = 60, gutter: int = 20) -> np.ndarray:
    """A white figure with a grid of grey blocks, like a tidy multi-panel figure."""
    height = rows * cell + (rows + 1) * gutter
    width = cols * cell + (cols + 1) * gutter
    img = np.ones((height, width), dtype=np.float32)
    for r in range(rows):
        for c in range(cols):
            top = gutter + r * (cell + gutter)
            left = gutter + c * (cell + gutter)
            img[top : top + cell, left : left + cell] = 0.25
    return img


class TestXYCut:
    def test_finds_a_two_by_two_grid(self):
        assert len(xy_cut(grid_figure(2, 2))) == 4

    def test_finds_a_three_by_three_grid(self):
        assert len(xy_cut(grid_figure(3, 3))) == 9

    def test_single_block(self):
        assert len(xy_cut(grid_figure(1, 1))) == 1

    def test_blank_image_yields_nothing(self):
        assert xy_cut(np.ones((200, 200), dtype=np.float32)) == []

    def test_dark_background_is_handled(self):
        """Some figures are drawn on black; the background is found, not assumed."""
        img = np.zeros((200, 440), dtype=np.float32)
        img[40:160, 40:160] = 0.9
        img[40:160, 280:400] = 0.9
        assert len(xy_cut(img)) == 2


class TestToGray:
    def test_scales_bytes_to_unit_range(self):
        arr = to_gray(np.full((4, 4), 255, dtype=np.uint8))
        assert arr.max() <= 1.0 and arr.min() >= 0.0

    def test_averages_colour_channels(self):
        arr = to_gray(np.zeros((4, 4, 3), dtype=np.uint8))
        assert arr.shape == (4, 4)


class TestSegmentCalibration:
    """The core contract: never be confidently wrong."""

    def test_matching_count_is_usable(self):
        result = segment(grid_figure(2, 2), ["a", "b", "c", "d"], caption_confidence=0.9)
        assert result.usable
        assert len(result.regions) == 4
        assert [r.label for r in result.regions if r.label] == ["a", "b", "c", "d"]

    def test_too_few_regions_refuses(self):
        """Staggered layouts merge panels. We must notice, not guess."""
        result = segment(grid_figure(1, 2), list("abcdefgh"), caption_confidence=0.9)
        assert not result.usable
        assert result.confidence < LOW_CONFIDENCE
        assert any("merged" in n for n in result.notes)

    def test_too_many_regions_refuses(self):
        """Sub-plots and legends inflate the count."""
        result = segment(grid_figure(4, 4), ["a", "b"], caption_confidence=0.9)
        assert not result.usable
        assert any("legends" in n or "sub-plots" in n for n in result.notes)

    def test_no_labels_means_no_confidence(self):
        """Without caption labels there is nothing to reconcile against."""
        result = segment(grid_figure(2, 2), [], caption_confidence=0.0)
        assert not result.usable
        assert result.confidence == 0.0
        assert result.regions  # regions still offered as a prior

    def test_caption_confidence_caps_geometry(self):
        """Labels we do not trust cannot make the geometry trustworthy."""
        result = segment(grid_figure(2, 2), ["a", "b", "c", "d"], caption_confidence=0.3)
        assert result.confidence <= 0.3
        assert not result.usable

    def test_unlabelled_regions_are_not_claimed(self):
        result = segment(grid_figure(1, 2), list("abcdefgh"), caption_confidence=0.9)
        assert result.labelled == []


class TestLabelAssignment:
    def test_reading_order_is_rows_then_columns(self):
        regions = [
            Region(box=(0, 0, 50, 50)),  # top-left
            Region(box=(60, 0, 110, 50)),  # top-right
            Region(box=(0, 60, 50, 110)),  # bottom-left
            Region(box=(60, 60, 110, 110)),  # bottom-right
        ]
        _assign_labels(regions, ["a", "b", "c", "d"])
        assert [r.label for r in regions] == ["a", "b", "c", "d"]

    def test_rows_tolerate_misalignment(self):
        """Panels in a row are rarely aligned to the pixel."""
        regions = [
            Region(box=(0, 2, 50, 52)),
            Region(box=(60, 0, 110, 50)),
            Region(box=(0, 60, 50, 110)),
        ]
        _assign_labels(regions, ["a", "b", "c"])
        assert [r.label for r in regions] == ["a", "b", "c"]

    def test_more_regions_than_labels_leaves_extras_unnamed(self):
        regions = [Region(box=(i * 60, 0, i * 60 + 50, 50)) for i in range(4)]
        _assign_labels(regions, ["a", "b"])
        assert [r.label for r in regions] == ["a", "b", None, None]


class TestRegion:
    def test_geometry(self):
        region = Region(box=(10, 20, 60, 80))
        assert region.width == 50
        assert region.height == 60
        assert region.area == 3000


@pytest.mark.parametrize("rows,cols", [(2, 3), (3, 2), (2, 4), (4, 2)])
def test_common_layouts_are_found(rows, cols):
    labels = [chr(ord("a") + i) for i in range(rows * cols)]
    result = segment(grid_figure(rows, cols), labels, caption_confidence=0.9)
    assert result.usable, f"{rows}x{cols} grid should segment"
    assert len(result.regions) == rows * cols


# ---------------------------------------------------------------------------
# The OCR-first segmenter (stage 1a-iii).
#
# Geometry peaked at 5 of 40 real figures and a 60-point grid search never beat
# it, because panels are grouped by a bold letter and a heading rather than by
# whitespace (research/panel-testset/FINDINGS.md). These tests cover the
# segmenter that reads the letters instead. As above, the contract is
# calibration: on the 40-figure test set it is correct 27/27 of the times it
# reports "usable", and refuses the other 13.
# ---------------------------------------------------------------------------

from reteach.glyphs import Glyph, font_path  # noqa: E402
from reteach.panels import (  # noqa: E402
    MIN_ORDER_AGREEMENT,
    _letters_in_reading_order,
    _reading_order_agreement,
    grow_regions,
    segment_by_letters,
)

HAVE_FONT = font_path() is not None
needs_font = pytest.mark.skipif(not HAVE_FONT, reason="no bold sans font on this host")


def lettered_figure(positions, size: int = 20, shape=(520, 760)) -> np.ndarray:
    """A white figure with real type drawn at the given (letter, x, y)."""
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("L", (shape[1], shape[0]), 255)
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(font_path(), size)
    for text, left, top in positions:
        draw.text((left, top), text, font=font, fill=0)
    return np.asarray(image, dtype=np.float32) / 255.0


#: The layout of PMC10101647 pbio.3002070.g004: A, B, C down the left column
#: at x=5 and D, E down the right at x=477. Five panels, read column-major.
G004 = [("A", 4, 6), ("B", 5, 158), ("C", 5, 341), ("D", 477, 6), ("E", 477, 275)]


class TestGrowRegions:
    def test_a_letter_opens_a_panel_that_runs_to_the_next_letter(self):
        glyphs = [
            Glyph(label="A", box=(10, 10, 22, 23), score=0.9),
            Glyph(label="B", box=(400, 10, 412, 23), score=0.9),
        ]
        regions = grow_regions(glyphs, width=800, height=300)
        assert [r.label for r in regions] == ["A", "B"]
        assert regions[0].box[2] == 400, "A stops where B begins"
        assert regions[1].box[2] == 800, "B runs to the figure edge"

    def test_a_row_ends_where_the_next_row_begins(self):
        glyphs = [
            Glyph(label="A", box=(10, 10, 22, 23), score=0.9),
            Glyph(label="B", box=(10, 200, 22, 213), score=0.9),
        ]
        regions = grow_regions(glyphs, width=400, height=400)
        assert regions[0].box[3] == 200, "A stops where the next row begins"
        assert regions[1].box[3] == 400

    def test_every_region_is_named(self):
        """An unnamed crop is useless: the reader cannot be told what it is."""
        glyphs = [
            Glyph(label=c, box=(i * 100, 10, i * 100 + 12, 23), score=0.9)
            for i, c in enumerate("ABC")
        ]
        regions = grow_regions(glyphs, width=400, height=200)
        assert all(r.label for r in regions)

    def test_no_letters_means_no_regions(self):
        assert grow_regions([], 400, 400) == []

    def test_regions_stay_inside_the_figure(self):
        glyphs = [Glyph(label="A", box=(10, 10, 22, 23), score=0.9)]
        left, top, right, bottom = grow_regions(glyphs, 300, 200)[0].box
        assert 0 <= left < right <= 300
        assert 0 <= top < bottom <= 200


class TestReadingOrder:
    def test_row_major_is_accepted(self):
        glyphs = [
            Glyph(label="A", box=(10, 10, 22, 23), score=0.9),
            Glyph(label="B", box=(300, 10, 312, 23), score=0.9),
            Glyph(label="C", box=(10, 200, 22, 213), score=0.9),
        ]
        assert _letters_in_reading_order(glyphs, list("ABC"))

    def test_column_major_is_accepted(self):
        """PMC10101647 g004 runs A, B, C down the left before D, E on the right."""
        glyphs = [
            Glyph(label="A", box=(4, 6, 16, 19), score=0.9),
            Glyph(label="B", box=(5, 158, 17, 171), score=0.9),
            Glyph(label="C", box=(5, 341, 17, 354), score=0.9),
            Glyph(label="D", box=(477, 6, 489, 19), score=0.9),
            Glyph(label="E", box=(477, 275, 489, 288), score=0.9),
        ]
        assert _letters_in_reading_order(glyphs, list("ABCDE"))

    def test_a_scrambled_match_is_rejected(self):
        glyphs = [
            Glyph(label="B", box=(10, 10, 22, 23), score=0.9),
            Glyph(label="A", box=(10, 200, 22, 213), score=0.9),
        ]
        assert not _letters_in_reading_order(glyphs, list("AB"))

    def test_the_caption_order_is_the_reference_not_the_alphabet(self):
        """The caption of PMC10615848 gr5 lists its panels A, B, D, C, E."""
        glyphs = [
            Glyph(label="A", box=(10, 10, 22, 23), score=0.9),
            Glyph(label="B", box=(300, 10, 312, 23), score=0.9),
            Glyph(label="D", box=(10, 200, 22, 213), score=0.9),
            Glyph(label="C", box=(300, 200, 312, 213), score=0.9),
        ]
        assert _letters_in_reading_order(glyphs, ["A", "B", "D", "C"])

    def test_agreement_is_one_for_a_clean_layout(self):
        glyphs = [
            Glyph(label="A", box=(10, 10, 22, 23), score=0.9),
            Glyph(label="B", box=(300, 10, 312, 23), score=0.9),
        ]
        assert _reading_order_agreement(glyphs, list("AB")) == 1.0

    def test_an_irregular_layout_keeps_most_pairs(self):
        """PMC10284381 g002: all eight letters right, but panel E opens a new
        block below F and G, so neither pure reading direction holds."""
        glyphs = [
            Glyph(label=c, box=(x, y, x + 12, y + 24), score=0.9)
            for c, x, y in [
                ("A", 0, 2), ("B", 677, 5), ("C", 2, 351), ("D", 258, 349),
                ("E", 3, 649), ("F", 426, 380), ("G", 657, 378), ("H", 677, 667),
            ]
        ]
        assert _reading_order_agreement(glyphs, list("ABCDEFGH")) >= MIN_ORDER_AGREEMENT
        assert not _letters_in_reading_order(glyphs, list("ABCDEFGH"))

    def test_a_reversed_match_scores_below_the_bar(self):
        glyphs = [
            Glyph(label=c, box=(10, y, 22, y + 13), score=0.9)
            for c, y in [("D", 10), ("C", 100), ("B", 200), ("A", 300)]
        ]
        assert _reading_order_agreement(glyphs, list("ABCD")) < MIN_ORDER_AGREEMENT


@needs_font
class TestSegmentByLetters:
    """The calibration contract again, for the segmenter that reads letters."""

    def test_the_g004_layout_is_solved(self):
        """PMC10101647 g004, which the whitespace splitter could not divide."""
        result = segment_by_letters(lettered_figure(G004), list("ABCDE"), 1.0)
        assert result.usable
        assert {r.label for r in result.regions} == set("ABCDE")

    def test_a_missing_letter_refuses(self):
        """Half a figure is not a figure: locate every panel or none."""
        result = segment_by_letters(lettered_figure(G004), list("ABCDEF"), 1.0)
        assert not result.usable
        assert any("could not be located" in n for n in result.notes)

    def test_no_letters_at_all_refuses_and_says_so(self):
        blank = np.ones((400, 400), dtype=np.float32)
        result = segment_by_letters(blank, list("AB"), 1.0)
        assert not result.usable
        assert result.confidence == 0.0
        assert any("not located" in n or "no panel letters" in n for n in result.notes)

    def test_no_caption_labels_means_no_confidence(self):
        result = segment_by_letters(lettered_figure(G004), [], 0.0)
        assert not result.usable
        assert result.confidence == 0.0

    def test_caption_confidence_caps_ours(self):
        """Labels we do not trust cannot make the letters trustworthy."""
        result = segment_by_letters(lettered_figure(G004), list("ABCDE"), 0.3)
        assert result.confidence <= 0.3
        assert not result.usable

    def test_a_caption_label_that_is_not_a_letter_lowers_confidence(self):
        """The caption of PMC10409279 g001 emits S1, which is not in the image."""
        result = segment_by_letters(
            lettered_figure(G004), ["A", "S1", "B", "C", "D", "E"], 1.0
        )
        assert any("S1" in n for n in result.notes)
        assert result.confidence < 0.8

    def test_every_accepted_region_carries_a_label(self):
        result = segment_by_letters(lettered_figure(G004), list("ABCDE"), 1.0)
        assert result.usable
        assert all(r.label for r in result.regions)

    def test_it_never_claims_more_panels_than_the_caption(self):
        result = segment_by_letters(lettered_figure(G004), list("ABCDE"), 1.0)
        assert len(result.labelled) <= 5
