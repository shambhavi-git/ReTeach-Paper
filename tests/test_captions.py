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
