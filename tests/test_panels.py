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
