"""Tests for caption parsing.

Every case here is taken from a real paper in research/, named in the test.
These are the traps that break naive parsers.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reteach.captions import (  # noqa: E402
    LOW_CONFIDENCE,
    expand_labels,
    normalise,
    parse_caption,
)


class TestExpandLabels:
    def test_single(self):
        assert expand_labels("a") == ["a"]

    def test_range(self):
        assert expand_labels("b-e") == ["b", "c", "d", "e"]

    def test_unicode_en_dash(self):
        assert expand_labels("j–n") == ["j", "k", "l", "m", "n"]

    def test_group(self):
        assert expand_labels("A, G") == ["A", "G"]

    def test_mixed_range_and_group(self):
        assert expand_labels("c-f, k, l") == ["c", "d", "e", "f", "k", "l"]

    def test_subpanel_range_not_expanded(self):
        # B1-B2 must stay as written; we cannot assume what lies between.
        assert expand_labels("B1-B2") == ["B1", "B2"]

    def test_case_mismatch_not_expanded(self):
        assert expand_labels("a-C") == ["a", "C"]


class TestNormalise:
    def test_collapses_whitespace(self):
        assert normalise("a,  b\n c") == "a, b c"

    def test_non_breaking_space(self):
        assert normalise("n = 3") == "n = 3"


class TestRealCaptions:
    def test_nature_neuroscience_fig2(self):
        """PMC10689238 Fig. 2, the first gold-standard paper.

        Nature style: a title sentence, then "a, ... b, ..." panels, then a
        trailing statistics sentence that belongs to the whole figure.
        """
        caption = (
            "Effect of RAm Nts neuron ablation on social vocalizations."
            "a, RAm Nts neurons were ablated by injecting Cre-dependent AAV "
            "encoding GFP in adult male NtsCre mice. "
            "b, Experimental paradigm. Female-induced vocalizations were recorded. "
            "c, Syllables produced during 5-min female encounters (n = 7 mice per group). "
            "d, Total syllables produced after GFP or Casp3 expression. "
            "e, Social interaction time during 5-min female encounters. "
            "f, Social interaction time after GFP or Casp3 expression. "
            "g, Sonogram of female-induced ultrasonic vocalizations by control mouse. "
            "h, Sonogram of vocalizations emitted by an NtsCre mouse after Casp3. "
            "Data are shown as mean ± s.d. *P < 0.05, **P < 0.01 and NS, "
            "not significant, by paired two-tailed t-test."
        )
        parsed = parse_caption(caption)
        assert parsed.labels == list("abcdefgh")
        assert parsed.confidence > LOW_CONFIDENCE
        assert "ablated by injecting" in parsed.panels["a"]
        assert "Sonogram" in parsed.panels["g"]
        # The statistics sentence is shared, not part of panel h.
        assert "two-tailed t-test" in parsed.shared
        assert "two-tailed t-test" not in parsed.panels["h"]
        assert parsed.title.startswith("Effect of RAm")

    def test_cell_fig2_parenthesised(self):
        """PMC7754708 Fig. 2, the stress-test paper. Cell uses "(A)"."""
        caption = (
            "Targeted Stimulation of Reward-Zone Place Cells Drives Behavior"
            "(A) Place cell population average across virtual space."
            "(B) Raster plot of licking across space from the baseline epoch."
            "(C) Average lick-rate distribution across space."
            "(D) Change in lick rate from baseline across space (n = 7 mice)."
        )
        parsed = parse_caption(caption)
        assert parsed.labels == ["A", "B", "C", "D"]
        assert parsed.confidence > LOW_CONFIDENCE
        assert "Raster plot" in parsed.panels["B"]

    def test_range_label_expands(self):
        """PMC10689238 Fig. 1 uses "j-n" for five panels at once."""
        caption = (
            "Nts marks a vocalization-activated RAm subpopulation."
            "a, Caudal brainstem sagittal section. "
            "b, Left, number of Nts+ neurons in RAm. "
            "j–n, Experimental scheme as in c-i except in neonatal mice."
        )
        parsed = parse_caption(caption)
        for lab in "jklmn":
            assert lab in parsed.panels, f"missing {lab}"
            assert "neonatal" in parsed.panels[lab]


class TestTraps:
    def test_species_abbreviation_not_a_label(self):
        """Richter 2020, Nat Biotechnol: "E. coli" must not parse as panel E."""
        caption = (
            "PACE overview."
            "a, General PACE overview showing E. coli host cells in a lagoon. "
            "b, Selection circuit."
        )
        parsed = parse_caption(caption)
        assert "E" not in parsed.labels
        assert parsed.labels == ["a", "b"]

    def test_legend_keys_rejected(self):
        """Branon 2018, Nat Biotechnol Fig. 1f.

        "U, untransfected. S, BirA-R118S." are legend keys shaped exactly like
        panel labels. They do not start at 'a', so the parse is rejected and we
        fall back to teaching the whole figure.
        """
        caption = "Quantification of labelling. U, untransfected. S, BirA-R118S."
        parsed = parse_caption(caption)
        assert parsed.confidence < LOW_CONFIDENCE
        assert parsed.notes

    def test_label_glued_to_previous_word(self):
        """Gootenberg 2018, Science: "...enzymesA) Schematic..." with no space."""
        caption = (
            "SHERLOCKv2 uses orthogonal enzymesA) Schematic of the assay. "
            "B) Quantification of signal."
        )
        parsed = parse_caption(caption)
        assert "A" in parsed.labels and "B" in parsed.labels
        assert "Schematic" in parsed.panels["A"]

    def test_no_labels_at_all(self):
        """20% of bioinformatics captions never letter their panels."""
        caption = (
            "Overview of the pipeline. Reads are aligned, filtered and counted, "
            "then normalised across samples."
        )
        parsed = parse_caption(caption)
        assert parsed.panels == {}
        assert parsed.confidence == 0.0
        assert parsed.shared

    def test_empty_caption(self):
        assert parse_caption("").confidence == 0.0

    def test_gap_in_sequence_is_noted(self):
        """99 figures in the biotech corpus produced a-b-d style gaps."""
        caption = "A title. a, First panel text here. b, Second panel. d, Fourth panel."
        parsed = parse_caption(caption)
        assert any("gap" in n for n in parsed.notes)


class TestSubPanels:
    def test_subpanel_labels_kept(self):
        """PMC7723404 Fig. 3 is "A, B1, B2, C1, C2, D".

        42% of neurobiology figures use sub-panel labels like this.
        """
        caption = (
            "Cross-correlogram analysis."
            "A, Experimental setup diagram. "
            "B1, Raw trace from the first channel. "
            "B2, Filtered trace from the same channel. "
            "C1, Spike raster aligned to stimulus. "
            "C2, Peristimulus time histogram. "
            "D, Summary across animals."
        )
        parsed = parse_caption(caption)
        assert "B1" in parsed.labels and "B2" in parsed.labels
        assert "Filtered trace" in parsed.panels["B2"]


# ---------------------------------------------------------------------------
# Regression corpus (synthetic, short): the PMC10615848 Fig. 3 defect and the
# styles the parser must handle. Every case also passes the no-loss invariant.
# ---------------------------------------------------------------------------
import re  # noqa: E402
from collections import Counter  # noqa: E402

import pytest  # noqa: E402

DEFECT = (
    "Network responses at each synapse type. "
    "(A) Schematic of the circuit with two synapse classes (I-E and E-I). "
    "(B) Raster plot of spikes during stimulation. "
    "(C) Population rate over time. "
    "(D) Raster plot as in (B) but with inhibition removed. "
    "(E) Fragment from (C) shown at higher gain. "
    "(F) Mean rate across seeds. (G) Weight distribution. (H) Summary."
)

CASES = {
    "defect": DEFECT,
    "paren": "Title here. (A) First text. (B) Second text. (C) Third text.",
    "comma": "Title sentence here.A, first text. B, second text. C, third text.",
    "bare": "Title sentence here. a Alpha text goes here. b Beta text goes here.",
    "range": "(a\u2013c) Three similar traces recorded in cortex. (d) Summary of everything.",
    "panels_word": "Panels A\u2013C: three similar traces. Panels D: summary of it all.",
    "half_paren": "A) First thing happened here B) Second thing happened here C) Third.",
    "position_only": "Raster (top) and histogram (bottom) of the spikes recorded.",
    "numbered": "Steps of the protocol. 1. Dissect the brain. 2. Section the tissue.",
    "title_only": "Overview of the pipeline and its three stages.",
    "leading_text": "Intro words without a title shape. (A) First panel text. (B) Second one.",
    "legend_keys": "Quantification. U, untransfected. S, BirA-R118S.",
    "gap": "A title. a, First panel text here. b, Second panel. d, Fourth panel.",
    "dupes": "(A) First text. (B) Second text. (B) Again second. (C) Third.",
    "ooo": "(A) First text. (B) Second text. (D) Fourth text. (C) Third text. (E) Fifth text.",
}


def _words(text: str) -> Counter:
    return Counter(w.lower() for w in re.findall(r"[A-Za-z]{4,}", text))


@pytest.mark.parametrize("name", list(CASES))
def test_no_caption_text_is_lost(name):
    """Every word of the input ends up in title, shared or a panel."""
    caption = CASES[name]
    parsed = parse_caption(caption)
    out = " ".join([parsed.title, parsed.shared, *parsed.panels.values()])
    # "Panel(s)" is part of the label token itself, so it is consumed by design.
    missing = _words(re.sub(r"Panels?", "", normalise(caption))) - _words(out)
    assert not missing, f"lost: {dict(missing)}"


class TestDefectRegression:
    def test_synapse_notation_is_not_a_range(self):
        assert expand_labels("I-E") == ["I", "E"]
        # E-I alone IS an ascending range; the guard is that the group
        # "I-E and E-I" contains a descending pair, so no marker is made at all.
        assert expand_labels("E-I") == list("EFGHI")
        parsed = parse_caption(DEFECT)
        assert parsed.labels == list("ABCDEFGH")  # no spurious I
        assert parsed.confidence > LOW_CONFIDENCE

    def test_back_references_stay_inside_their_panel(self):
        parsed = parse_caption(DEFECT)
        assert "as in (B)" in parsed.panels["D"]
        assert "from (C)" in parsed.panels["E"]
        assert "inhibition removed" in parsed.panels["D"]
        assert "(I-E and E-I)" in parsed.panels["A"]

    def test_title_kept(self):
        assert parse_caption(DEFECT).title.startswith("Network responses")

    def test_chained_back_references(self):
        caption = "(A) Baseline traces. (B) Same as in (A), (C) and (D) for later days. (C) Late."
        parsed = parse_caption(caption)
        assert parsed.labels == ["A", "B", "C"]
        assert "(C) and (D)" in parsed.panels["B"]

    def test_invalid_group_marker_rejected(self):
        assert parse_caption("(A) Neurons of type (I-E and E-I) connect. (B) Rates.").labels == ["A", "B"]

    def test_text_before_first_label_is_kept(self):
        parsed = parse_caption(CASES["leading_text"])
        assert parsed.title == "Intro words without a title shape."
        assert parsed.labels == ["A", "B"]


class TestConfidenceReflectsReality:
    def test_clean_run_is_confident_but_not_certain(self):
        parsed = parse_caption(CASES["paren"])
        assert LOW_CONFIDENCE < parsed.confidence < 1.0

    def test_duplicate_label_is_low_confidence(self):
        parsed = parse_caption(CASES["dupes"])
        assert parsed.confidence < LOW_CONFIDENCE
        assert any("repeated" in n for n in parsed.notes)

    def test_out_of_order_is_low_confidence(self):
        parsed = parse_caption(CASES["ooo"])
        assert parsed.confidence < LOW_CONFIDENCE
        assert any("out of order" in n for n in parsed.notes)

    def test_gap_is_low_confidence_and_caption_reachable(self):
        parsed = parse_caption(CASES["gap"])
        assert parsed.confidence < LOW_CONFIDENCE
        # Callers ignore low-confidence panels; the whole text must be in shared.
        assert "Fourth panel" in parsed.shared and parsed.title == ""


class TestStyles:
    def test_parenthesised(self):
        parsed = parse_caption(CASES["paren"])
        assert parsed.labels == list("ABC") and parsed.style == "paren"
        assert parsed.title == "Title here."

    def test_comma_style(self):
        parsed = parse_caption(CASES["comma"])
        assert parsed.labels == list("ABC")
        assert parsed.panels["B"].startswith("second")

    def test_bare_bold_letters(self):
        parsed = parse_caption(CASES["bare"])
        assert parsed.labels == ["a", "b"] and parsed.style == "bare"
        assert parsed.panels["b"].startswith("Beta")
        assert parsed.title == "Title sentence here."

    def test_bare_single_hit_is_not_panels(self):
        assert parse_caption("A Comparison of methods for sorting cells.").panels == {}

    def test_paren_range(self):
        parsed = parse_caption(CASES["range"])
        assert parsed.labels == list("abcd")
        assert "similar traces" in parsed.panels["b"]

    def test_panels_word_range(self):
        parsed = parse_caption("Panels A\u2013C: three similar traces. Panel D: the summary.")
        assert parsed.labels == list("ABCD")
        assert parsed.style == "panel_word"

    def test_half_paren_without_sentence_ends(self):
        parsed = parse_caption(CASES["half_paren"])
        assert parsed.labels == list("ABC")
        assert parsed.panels["B"].startswith("Second thing")

    def test_position_words_invent_nothing(self):
        parsed = parse_caption(CASES["position_only"])
        assert parsed.panels == {} and parsed.shared

    def test_numbered_steps_are_not_panels(self):
        assert parse_caption(CASES["numbered"]).panels == {}

    def test_title_only(self):
        parsed = parse_caption(CASES["title_only"])
        assert parsed.panels == {} and parsed.confidence == 0.0
        assert parsed.shared == CASES["title_only"]

    def test_subpanel_ranges_and_figure_reference_glue(self):
        # Cell title running into "(A and B)" after "Figure 3".
        parsed = parse_caption(
            "Activity related to Figure 3(A and B) Place cells fire. (C) Licking."
        )
        assert parsed.labels == ["A", "B", "C"]
        assert parsed.title.endswith("Figure 3")

    def test_in_text_figure_reference_not_a_label(self):
        parsed = parse_caption("(A) Setup, see Fig. 2(B), where it is shown. (B) Result.")
        assert parsed.labels == ["A", "B"]
        assert "Fig. 2(B)" in parsed.panels["A"]

    def test_protein_name_not_a_label(self):
        parsed = parse_caption("(A) Staining for (MAP2) Neurons were counted. (B) Rate.")
        assert "P2" not in parsed.labels


class TestGroupValidity:
    @pytest.mark.parametrize("group", ["I-E", "E-A", "A-A", "a-C"])
    def test_non_ranges_are_not_expanded(self, group):
        assert len(expand_labels(group)) == 2

    def test_ascending_range_expands(self):
        assert expand_labels("A\u2013D") == list("ABCD")
