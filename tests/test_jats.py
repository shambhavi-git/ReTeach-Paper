"""Tests for the JATS reader, against the two gold-standard papers.

Both papers are in research/neurobiology/raw/xml/, which is not committed, so
these tests skip when the corpus is absent.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.jats import (  # noqa: E402
    classify_section,
    detect_licence,
    narrative_is_captions,
    read_jats,
    read_jats_file,
    rights_tier,
    split_sentences,
    strip_markup,
)
from reteach.model import RightsTier, SectionKind  # noqa: E402

XML_DIR = ROOT / "research" / "neurobiology" / "raw" / "xml"
VOCALISATION = XML_DIR / "PMC10689238.xml"  # gold standard 1, difficulty 3/5
PLACE_CELLS = XML_DIR / "PMC7754708.xml"  # gold standard 2, difficulty 5/5

needs_corpus = pytest.mark.skipif(
    not VOCALISATION.exists(), reason="research corpus not present"
)


class TestHelpers:
    def test_strip_markup_removes_maths(self):
        xml = "Rate was <inline-formula><mml:math>x</mml:math></inline-formula> high."
        assert strip_markup(xml) == "Rate was high."

    def test_strip_markup_decodes_entities(self):
        assert strip_markup("mean &#x000b1; s.d.") == "mean ± s.d."

    def test_split_sentences_keeps_figure_refs(self):
        text = "We tested this. See Fig. 3 for details. It worked."
        assert split_sentences(text) == [
            "We tested this.",
            "See Fig. 3 for details.",
            "It worked.",
        ]

    def test_split_sentences_keeps_et_al(self):
        text = "As Smith et al. showed. We agree."
        assert split_sentences(text) == ["As Smith et al. showed.", "We agree."]

    def test_classify_section(self):
        assert classify_section("Results") is SectionKind.RESULTS
        assert classify_section("STAR Methods") is SectionKind.METHODS
        assert classify_section("Online Methods") is SectionKind.METHODS
        assert classify_section("Acknowledgements") is SectionKind.OTHER


class TestLicence:
    def test_cc_by(self):
        xml = '<permissions><license xlink:href="https://creativecommons.org/licenses/by/4.0/"/></permissions>'
        assert detect_licence(xml) == "cc-by"

    def test_nc_nd_not_confused_with_by(self):
        xml = '<permissions><license xlink:href="http://creativecommons.org/licenses/by-nc-nd/4.0/"/></permissions>'
        assert detect_licence(xml) == "cc-by-nc-nd"

    def test_no_licence(self):
        assert detect_licence("<permissions>All rights reserved</permissions>") is None

    def test_tier_a_requires_display_ok_licence(self):
        assert rights_tier("cc-by", True) is RightsTier.A_OPEN
        assert rights_tier("cc-by-nc-nd", True) is RightsTier.B_RESTRICTED
        assert rights_tier(None, True) is RightsTier.B_RESTRICTED
        assert rights_tier("cc-by", False) is RightsTier.D_ABSTRACT_ONLY

    def test_only_tier_a_may_display(self):
        assert RightsTier.A_OPEN.may_display_figures
        assert not RightsTier.B_RESTRICTED.may_display_figures


class TestNarrativeDetection:
    def test_caption_text_under_a_heading_is_detected(self):
        caption = "a, Mice were injected with virus. b, Behaviour was recorded over time."
        assert narrative_is_captions(caption, caption) > 0.9

    def test_real_prose_is_not_flagged(self):
        results = (
            "We next asked whether these neurons are required for calling. "
            "Ablation reduced vocalisation to near zero in every animal tested."
        )
        captions = "a, Mice were injected with virus. b, Behaviour was recorded."
        assert narrative_is_captions(results, captions) < 0.2

    def test_empty_results_counts_as_missing(self):
        assert narrative_is_captions("", "some captions") == 1.0


class TestSmallDocument:
    XML = """<article>
      <front><journal-meta><journal-title>Test Journal</journal-title></journal-meta>
        <article-meta>
          <article-id pub-id-type="doi">10.1234/test</article-id>
          <article-title>A test paper</article-title>
          <pub-date><year>2024</year></pub-date>
          <permissions><license xlink:href="https://creativecommons.org/licenses/by/4.0/"/></permissions>
          <abstract><p>We did a thing and it worked well.</p></abstract>
        </article-meta></front>
      <body>
        <sec><title>Results</title>
          <p>We found that the treatment increased the response substantially.
             This was reproducible across every animal we tested in the study.</p></sec>
        <fig id="f1"><label>Fig. 1</label>
          <caption><p>A test figure.a, First panel showing the setup.
          b, Second panel showing the result.</p></caption>
          <graphic xlink:href="fig1.jpg"/></fig>
      </body>
    </article>"""

    def test_metadata(self):
        paper = read_jats(self.XML, "test")
        assert paper.title == "A test paper"
        assert paper.journal == "Test Journal"
        assert paper.doi == "10.1234/test"
        assert paper.year == 2024
        assert paper.licence == "cc-by"
        assert paper.rights_tier is RightsTier.A_OPEN

    def test_figure_and_panels(self):
        paper = read_jats(self.XML, "test")
        assert len(paper.figures) == 1
        fig = paper.figures[0]
        assert fig.label == "Fig. 1"
        assert fig.image_href == "fig1.jpg"
        assert [p.label for p in fig.panels] == ["a", "b"]

    def test_every_panel_cites_a_span(self):
        paper = read_jats(self.XML, "test")
        spans = paper.spans()
        for fig in paper.figures:
            for panel in fig.panels:
                assert panel.caption_span_ids
                for sid in panel.caption_span_ids:
                    assert sid in spans

    def test_real_prose_not_flagged_as_missing(self):
        paper = read_jats(self.XML, "test")
        kinds = {g.kind for g in paper.gaps}
        # Intro and Discussion are absent here, so those gaps are expected;
        # the Results prose is real and must not be flagged as caption text.
        narrative = [g for g in paper.gaps if g.kind == "missing_narrative"]
        assert not any("repeats the figure captions" in g.detail for g in narrative)
        assert "unlabelled_figure" not in kinds


@needs_corpus
class TestGoldStandardVocalisation:
    """PMC10689238, Nature Neuroscience 2023."""

    @pytest.fixture(scope="class")
    def paper(self):
        return read_jats_file(VOCALISATION)

    def test_metadata(self, paper):
        assert "brainstem circuit" in paper.title.lower()
        assert paper.journal == "Nature Neuroscience"
        assert paper.year == 2023
        assert paper.licence == "cc-by"
        assert paper.rights_tier is RightsTier.A_OPEN
        assert paper.rights_tier.may_display_figures

    def test_finds_all_figures(self, paper):
        # 6 main figures plus 6 Extended Data figures.
        assert len(paper.figures) >= 12
        assert len(paper.main_figures()) >= 6
        assert len(paper.supplementary_figures()) >= 6

    def test_figure_two_has_eight_panels(self, paper):
        """The gold-standard step covers Fig. 2 panels a-h."""
        fig2 = next(f for f in paper.main_figures() if f.label == "Fig. 2")
        assert [p.label for p in fig2.panels] == list("abcdefgh")

    def test_document_order_is_not_the_figure_number(self, paper):
        """The first figure element in the XML is Extended Data Fig. 1.

        It carries a label, but numbering figures by document order would still
        make it "Figure 1" and shift every later figure by one. The reader must
        key on the label and record the original order separately.
        """
        first = paper.figures[0]
        assert first.label == "Extended Data Fig. 1"
        assert first.is_supplementary
        assert first.order_in_document == 0
        fig1 = next(f for f in paper.main_figures() if f.label == "Fig. 1")
        assert fig1.order_in_document == 1  # second in the file, first in the paper

    def test_results_prose_is_present(self, paper):
        """This paper DOES have Results prose.

        The stage 0 note claimed otherwise, from a throwaway extract script
        that lost it. The real reader finds 11,352 characters with only 28%
        caption overlap, so the detector correctly stays quiet.
        """
        assert len(paper.section_text(SectionKind.RESULTS)) > 10000
        assert not any(
            "repeats the figure captions" in g.detail for g in paper.gaps
        )

    def test_empty_introduction_is_flagged(self, paper):
        """The Introduction really is missing from the open version."""
        assert any(
            g.kind == "missing_narrative" and "Introduction" in g.detail
            for g in paper.gaps
        )

    def test_supplementary_items_found(self, paper):
        labels = " ".join(s.label for s in paper.supplementary).lower()
        assert "source data" in labels or "video" in labels
        assert all(not s.available for s in paper.supplementary)


@needs_corpus
class TestGoldStandardPlaceCells:
    """PMC7754708, Cell 2020. The 5/5 difficulty stress test."""

    @pytest.fixture(scope="class")
    def paper(self):
        return read_jats_file(PLACE_CELLS)

    def test_metadata(self, paper):
        assert paper.journal == "Cell"
        assert paper.licence == "cc-by"

    def test_figure_two_has_twelve_panels(self, paper):
        fig2 = next(f for f in paper.main_figures() if f.label == "Figure 2")
        assert [p.label for p in fig2.panels] == list("ABCDEFGHIJKL")

    def test_supplementary_figures_separated(self, paper):
        """Cell interleaves Figure S1 with the main figures."""
        supp = {f.label for f in paper.supplementary_figures()}
        assert any(lab and lab.startswith("Figure S") for lab in supp)
        main = {f.label for f in paper.main_figures()}
        assert "Figure 2" in main
        assert not any(lab and "S" in lab.replace("Figure ", "") for lab in main if lab)

    def test_narrative_is_present_and_not_flagged(self, paper):
        """This paper DOES have real Results prose.

        The stage 0 note said otherwise. That was wrong: the throwaway script
        used to read the paper by hand missed the prose, while the real reader
        finds 12,988 characters of it with only 27% caption overlap. The
        detector must not cry wolf on a paper that is actually complete.
        """
        assert len(paper.section_text(SectionKind.RESULTS)) > 10000
        assert not any(
            g.kind == "missing_narrative" and "repeats the figure captions" in g.detail
            for g in paper.gaps
        )

    def test_introduction_and_discussion_present(self, paper):
        assert len(paper.section_text(SectionKind.INTRO)) > 2000
        assert len(paper.section_text(SectionKind.DISCUSSION)) > 1000
