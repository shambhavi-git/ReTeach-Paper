"""Tests for panel-letter detection.

Every rule here comes from a figure that was looked at directly. The figure is
named in each test, because a rule whose origin nobody can check is a rule
nobody can revise.

The figures used, all in research/panel-testset/img/:

  PMC10101647 pbio.3002070.g004  A-E down the left at x=5 and the right at
                                 x=477, letters 13 px tall against 7-8 px body
                                 text ("Day 1", "Control")
  PMC10514716 nihms-1928263-f0002 a bold "I" drawn as a solid 3 x 28 px bar
  PMC10615848 gr3                the word "GABA" offering a convincing but
                                 false "A" and "G"
  PMC10097595 Fig2 (Nat Neurosci) lowercase a-f, only 7 px tall
  PMC10284381 pbio.3002154.g002  all eight letters correct but the layout is
                                 not a grid
"""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.glyphs import (  # noqa: E402
    BAR_SCORE,
    Glyph,
    _is_a_bar,
    _looks_like_a_letter,
    connected_components,
    find_panel_letters,
    font_path,
    glyph_candidates,
    similarity,
    starts_a_line,
)

HAVE_FONT = font_path() is not None
needs_font = pytest.mark.skipif(HAVE_FONT is False, reason="no bold sans font on this host")


def blank(height: int, width: int) -> np.ndarray:
    return np.ones((height, width), dtype=np.float32)


def draw_letter(canvas: np.ndarray, text: str, left: int, top: int, size: int) -> None:
    """Draw real type onto a float canvas, so tests use the same glyph shapes."""
    from PIL import Image, ImageDraw, ImageFont

    image = Image.fromarray((canvas * 255).astype(np.uint8))
    font = ImageFont.truetype(font_path(), size)
    ImageDraw.Draw(image).text((left, top), text, font=font, fill=0)
    canvas[:, :] = np.asarray(image, dtype=np.float32) / 255.0


class TestConnectedComponents:
    def test_two_separate_blocks(self):
        mask = np.zeros((40, 100), dtype=bool)
        mask[5:15, 5:15] = True
        mask[5:15, 60:70] = True
        assert len(connected_components(mask)) == 2

    def test_diagonal_touch_counts_as_connected(self):
        """8-connectivity: antialiased type leaves diagonal bridges."""
        mask = np.zeros((10, 10), dtype=bool)
        mask[2, 2] = True
        mask[3, 3] = True
        assert len(connected_components(mask)) == 1

    def test_reports_the_bounding_box_and_pixel_count(self):
        mask = np.zeros((20, 20), dtype=bool)
        mask[4:9, 6:10] = True
        (left, top, right, bottom, pixels), = connected_components(mask)
        assert (left, top, right, bottom) == (6, 4, 10, 9)
        assert pixels == 20

    def test_empty_mask(self):
        assert connected_components(np.zeros((10, 10), dtype=bool)) == []

    def test_a_u_shape_is_one_component(self):
        """Rows that only meet lower down must still be merged."""
        mask = np.zeros((10, 10), dtype=bool)
        mask[2:8, 2] = True
        mask[2:8, 7] = True
        mask[7, 2:8] = True
        assert len(connected_components(mask)) == 1


class TestShapeFilter:
    def test_a_letter_sized_box_passes(self):
        assert _looks_like_a_letter(10, 13, 0.5, min_h=5, max_h=50)

    def test_a_wide_box_is_not_a_letter(self):
        """A rule or a colour bar is far wider than it is tall."""
        assert not _looks_like_a_letter(200, 6, 0.9, min_h=5, max_h=50)

    def test_a_solid_bar_passes_as_an_I(self):
        """PMC10514716 f0002 sets I as a solid 3 x 28 px rectangle."""
        assert _looks_like_a_letter(3, 28, 1.0, min_h=5, max_h=50)

    def test_a_solid_square_is_not_a_letter(self):
        """A filled marker or a swatch is solid but not narrow."""
        assert not _looks_like_a_letter(20, 20, 1.0, min_h=5, max_h=50)

    def test_too_short_is_rejected(self):
        assert not _looks_like_a_letter(6, 3, 0.5, min_h=5, max_h=50)


class TestBarRule:
    def test_the_f0002_bar(self):
        assert _is_a_bar(3, 28, 1.0)

    def test_a_thick_bar_is_not_an_I(self):
        assert not _is_a_bar(14, 28, 1.0)

    def test_a_hollow_narrow_box_is_not_a_bar(self):
        assert not _is_a_bar(3, 28, 0.4)

    def test_bar_score_sits_above_the_relaxed_bar(self):
        """A bar is accepted on shape, so its score must mean something."""
        from reteach.glyphs import RELAXED_SCORE, STRONG_SCORE

        assert RELAXED_SCORE < BAR_SCORE <= STRONG_SCORE + 0.05


class TestSimilarity:
    def test_identical_patches_score_one(self):
        patch = np.random.default_rng(0).random((16, 16)).astype(np.float32)
        assert similarity(patch, patch) == pytest.approx(1.0)

    def test_a_uniform_patch_scores_zero(self):
        """A solid bar has no shape, so correlation is undefined, not high.

        This is why PMC10514716 f0002 needed the bar rule: its "I" scored 0.0
        against every template including the real I.
        """
        flat = np.ones((16, 16), dtype=np.float32)
        other = np.random.default_rng(1).random((16, 16)).astype(np.float32)
        assert similarity(flat, other) == 0.0


class TestStartsALine:
    def test_a_lone_glyph_starts_a_line(self):
        assert starts_a_line((10, 10, 20, 23), [(10, 10, 20, 23)])

    def test_a_glyph_inside_a_word_does_not(self):
        """The "A" in "GABA" (PMC10615848 gr3) has a G immediately to its left."""
        letter_a = (24, 10, 34, 23)
        letter_g = (12, 10, 22, 23)
        assert not starts_a_line(letter_a, [letter_a, letter_g])

    def test_a_heading_to_the_right_is_allowed(self):
        """A panel letter is followed by its heading a few pixels later.

        Requiring space on both sides lost the real A in PMC10097595 Fig12.
        """
        letter = (4, 10, 14, 23)
        heading = (20, 10, 30, 23)
        assert starts_a_line(letter, [letter, heading])

    def test_a_glyph_on_another_line_does_not_block(self):
        letter = (24, 40, 34, 53)
        elsewhere = (12, 10, 22, 23)
        assert starts_a_line(letter, [letter, elsewhere])

    def test_a_much_smaller_neighbour_does_not_block(self):
        """Tick labels are far smaller than a panel letter and do not count."""
        letter = (24, 10, 40, 30)
        tick = (18, 18, 22, 24)
        assert starts_a_line(letter, [letter, tick])


@needs_font
class TestFindPanelLetters:
    def test_finds_letters_laid_out_like_g004(self):
        """The layout of PMC10101647 g004: A, B, C down the left, D, E right."""
        canvas = blank(520, 760)
        for text, left, top in [
            ("A", 4, 6), ("B", 5, 158), ("C", 5, 341),
            ("D", 477, 6), ("E", 477, 275),
        ]:
            draw_letter(canvas, text, left, top, 20)
        glyphs, notes = find_panel_letters(canvas, list("ABCDE"))
        assert {g.label for g in glyphs} == set("ABCDE")
        assert any("px tall" in n for n in notes)

    def test_body_text_does_not_become_a_panel_letter(self):
        """g004 sets "Day 1" and "Control" at 7-8 px beside a 13 px letter."""
        canvas = blank(300, 500)
        draw_letter(canvas, "A", 4, 6, 20)
        draw_letter(canvas, "Day 1", 30, 10, 10)
        draw_letter(canvas, "B", 4, 150, 20)
        glyphs, _ = find_panel_letters(canvas, list("AB"))
        assert {g.label for g in glyphs} == {"A", "B"}
        for glyph in glyphs:
            assert glyph.box[0] < 30, "a panel letter is at the left margin"

    def test_a_word_does_not_supply_false_letters(self):
        """"GABA" in PMC10615848 gr3 offered a convincing A and G."""
        canvas = blank(300, 500)
        draw_letter(canvas, "A", 4, 6, 20)
        draw_letter(canvas, "B", 4, 150, 20)
        draw_letter(canvas, "GABA", 200, 100, 20)
        glyphs, _ = find_panel_letters(canvas, list("AB"))
        located = {g.label: g.box for g in glyphs}
        assert set(located) == {"A", "B"}
        assert located["A"][0] < 30, "the A from GABA must not win"

    def test_a_solid_bar_is_read_as_I(self):
        """PMC10514716 f0002 draws its I as a 3 x 28 px rectangle."""
        canvas = blank(400, 400)
        draw_letter(canvas, "H", 4, 6, 30)
        canvas[106:134, 8:11] = 0.0  # a bold I as a solid bar
        glyphs, _ = find_panel_letters(canvas, ["H", "I"])
        assert "I" in {g.label for g in glyphs}

    def test_multi_character_labels_are_skipped_and_said_so(self):
        """Captions emit S1, M1 and "ii"; they are not letters in the image."""
        canvas = blank(300, 400)
        draw_letter(canvas, "A", 4, 6, 20)
        draw_letter(canvas, "B", 4, 150, 20)
        glyphs, notes = find_panel_letters(canvas, ["A", "S1", "B"])
        assert {g.label for g in glyphs} == {"A", "B"}
        assert any("S1" in n for n in notes)

    def test_no_labels_means_no_search(self):
        glyphs, notes = find_panel_letters(blank(100, 100), [])
        assert glyphs == []
        assert notes

    def test_a_blank_figure_finds_nothing(self):
        glyphs, notes = find_panel_letters(blank(200, 200), list("AB"))
        assert glyphs == []
        assert any("no letter-shaped marks" in n for n in notes)

    def test_only_the_caption_letters_are_looked_for(self):
        """Known targets, not free recognition: a Z in the figure is ignored."""
        canvas = blank(300, 400)
        draw_letter(canvas, "A", 4, 6, 20)
        draw_letter(canvas, "Z", 4, 150, 20)
        glyphs, _ = find_panel_letters(canvas, ["A"])
        assert {g.label for g in glyphs} == {"A"}


class TestGlyphCandidates:
    def test_a_full_width_rule_is_not_a_candidate(self):
        """Section-header rules split figures but are not letters."""
        canvas = blank(400, 400)
        canvas[200:203, :] = 0.0
        assert glyph_candidates(canvas) == []

    def test_a_huge_block_is_not_a_candidate(self):
        """A micrograph or a filled plot is far too tall to be a letter."""
        canvas = blank(400, 400)
        canvas[50:350, 50:350] = 0.2
        assert glyph_candidates(canvas) == []


class TestGlyph:
    def test_geometry(self):
        glyph = Glyph(label="A", box=(4, 9, 16, 22), score=0.94)
        assert glyph.width == 12
        assert glyph.height == 13
