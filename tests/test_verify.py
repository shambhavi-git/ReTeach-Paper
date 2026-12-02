"""Tests for the traceability verifier.

The test that matters: reconstruct the actual failures that got through the
hand-written gold standards and assert the verifier catches them. If it does
not catch the errors we already made, it will not catch the ones we have not
made yet.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.model import Paper, Section, SectionKind, Span  # noqa: E402
from reteach.verify import (  # noqa: E402
    Evidence,
    Statement,
    label_for,
    lost_scope,
    normalise_quote,
    numbers_in,
    quote_matches,
    scope_in,
    unsupported_numbers,
    verify,
)


def paper_with_spans(**spans: str) -> Paper:
    """A Paper holding the given spans, keyed by id."""
    paper = Paper(id="test", licence="cc-by")
    section = Section(
        kind=SectionKind.RESULTS,
        title="Results",
        spans=[Span(id=sid, text=text, section=SectionKind.RESULTS) for sid, text in spans.items()],
    )
    paper.sections.append(section)
    return paper


class TestQuoteMatching:
    def test_exact_quote_passes(self):
        assert quote_matches("the knockout abolished calling", "We found the knockout abolished calling entirely.")

    def test_typographic_differences_tolerated(self):
        """Journals vary in dashes and quote marks; the words are the same."""
        assert quote_matches("a well‐controlled study", "This was a well-controlled study.")

    def test_paraphrase_is_rejected(self):
        """A quotation promises these are the paper's words."""
        assert not quote_matches(
            "the treatment stopped vocalisation completely",
            "Ablation almost completely abolished vocalization.",
        )

    def test_empty_quote_rejected(self):
        assert not quote_matches("", "anything")

    def test_normalise_is_case_insensitive(self):
        assert normalise_quote("The Knockout") == normalise_quote("the knockout")


class TestNumbers:
    def test_finds_numbers(self):
        assert numbers_in("n = 7 mice, P = 0.018") == {"7", "0.018"}

    def test_thousands_separator(self):
        assert "11352" in numbers_in("11,352 characters")

    def test_invented_number_is_detected(self):
        """The failure mode a reviewer reported: an AI said 3 samples; the paper said 51."""
        invented = unsupported_numbers("the study used 3 samples", ["The study used 51 samples."])
        assert "3" in invented

    def test_supported_number_passes(self):
        assert unsupported_numbers("n = 7 mice", ["Data from n = 7 mice per group."]) == set()


class TestScope:
    def test_detects_scope_qualifiers(self):
        found = scope_in("In male mice, n = 7, in vivo")
        assert {"species", "sex", "n", "model_system"} <= found

    def test_lost_scope_is_reported(self):
        """The biggest failure in AI summaries: dropping species, sex and n."""
        lost = lost_scope(
            "Ablation abolished calling.",
            ["In male mice (n = 7), ablation abolished calling."],
        )
        assert {"species", "sex", "n"} <= lost

    def test_scope_kept_is_not_reported(self):
        assert lost_scope(
            "In male mice (n = 7), ablation abolished calling.",
            ["In male mice (n = 7), ablation abolished calling."],
        ) == set()


class TestTheRealFailures:
    """The three failures that got through the hand-written gold standards."""

    def test_catches_a_source_claimed_but_not_held(self):
        """Both walkthroughs said "built from the methods" holding 792 chars."""
        paper = paper_with_spans(s1="Mice were housed at Stanford.")
        paper.sections.append(
            Section(kind=SectionKind.METHODS, title="Methods",
                    spans=[Span(id="m1", text="Mice were housed." * 3, section=SectionKind.METHODS)])
        )
        result = verify([], paper, claimed_sources=[SectionKind.METHODS])
        assert not result.ok
        assert any("too little" in f.problem for f in result.dropped)

    def test_catches_a_citation_to_a_span_that_does_not_exist(self):
        """A dangling source id means the claim rests on nothing."""
        paper = paper_with_spans(s1="Ablation abolished calling.")
        statement = Statement(
            text="Ablation abolished calling.",
            evidence=Evidence.BODY,
            span_ids=["s-missing"],
        )
        result = verify([statement], paper)
        assert not result.ok
        assert "do not exist" in result.dropped[0].problem

    def test_catches_absolute_language(self):
        """"It simply cannot call" went out unhedged and was wrong."""
        paper = paper_with_spans(s1="Ablation abolished calling in male mice (n = 7).")
        statement = Statement(
            text="The mouse simply cannot call.",
            evidence=Evidence.ASSESSMENT,
            span_ids=["s1"],
        )
        result = verify([statement], paper)
        assert any(f.severity == "hedge" and "absolute" in f.problem for f in result.findings)

    def test_image_values_must_be_marked_approximate(self):
        """Values read off a plot are estimates, and must say so."""
        paper = paper_with_spans(s1="Total syllables produced after treatment.")
        statement = Statement(
            text="The control group produced 620 syllables.",
            evidence=Evidence.IMAGE,
            span_ids=["s1"],
            approximate=False,
        )
        result = verify([statement], paper)
        assert any("approximate" in f.problem for f in result.findings)

    def test_approximate_image_value_is_accepted(self):
        paper = paper_with_spans(s1="Total syllables produced after treatment.")
        statement = Statement(
            text="The control group produced about 620 syllables.",
            evidence=Evidence.IMAGE,
            span_ids=["s1"],
            approximate=True,
        )
        result = verify([statement], paper)
        assert result.kept and result.ok


class TestWellFormedStatements:
    def test_a_good_statement_survives(self):
        paper = paper_with_spans(
            s1="In male mice (n = 7 per group), ablation abolished vocalisation (P = 0.0014)."
        )
        statement = Statement(
            text="In male mice (n = 7 per group), ablation abolished vocalisation (P = 0.0014).",
            evidence=Evidence.BODY,
            span_ids=["s1"],
            quote="ablation abolished vocalisation",
        )
        result = verify([statement], paper)
        assert result.ok, result.summary()
        assert result.kept == [statement]

    def test_a_false_quotation_is_dropped(self):
        paper = paper_with_spans(s1="Ablation almost completely abolished vocalization.")
        statement = Statement(
            text="The paper says calling stopped entirely.",
            evidence=Evidence.BODY,
            span_ids=["s1"],
            quote="calling stopped entirely",
        )
        result = verify([statement], paper)
        assert not result.ok
        assert "quotation" in result.dropped[0].problem


class TestEvidenceLabels:
    def test_paper_sources_are_distinguished_from_judgement(self):
        assert Evidence.CAPTION.is_from_paper
        assert Evidence.METHODS.is_from_paper
        assert not Evidence.ASSESSMENT.is_from_paper
        assert not Evidence.BACKGROUND.is_from_paper

    def test_image_and_assessment_need_hedging(self):
        assert Evidence.IMAGE.needs_hedging
        assert Evidence.ASSESSMENT.needs_hedging
        assert not Evidence.CAPTION.needs_hedging

    @pytest.mark.parametrize("evidence", list(Evidence))
    def test_every_evidence_kind_has_a_reader_facing_label(self, evidence):
        """Two reviewers caught real errors using these labels.

        Labels read as part of a sentence ("from the figure caption"), so they
        are lower case except where the word is a section name.
        """
        label = label_for(evidence)
        assert label
        assert label[0].islower() or label.startswith("Methods")

    def test_image_label_is_unambiguous(self):
        """A reviewer found a vision error because this label said so."""
        assert "figure image" in label_for(Evidence.IMAGE)
