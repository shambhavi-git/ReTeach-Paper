"""The fact boundary: what may reach a reader, and what may not.

Every case here is a failure the 2026-12-04 audit found or predicted for a
small model: a deleted "not", a swapped direction, an invented number, a
"background" label used to skip checks, a model that cites no span.
"""

from __future__ import annotations

import pytest

from reteach.facts import FactBook, grounded, quote_in_order
from reteach.model import Figure, Paper, Section, SectionKind, Span
from reteach.verify import Evidence

RESULT = "Knockout of p53 in male mice (n = 7) did not change survival, but reduced tumour size by 40% at day 14."
METHOD = "Mice were injected with 5 nl of virus into the left hippocampus."
CAPTION = "Survival curves for wild-type and knockout mice."


def paper() -> Paper:
    p = Paper(id="t", title="T")
    p.sections = [
        Section(SectionKind.RESULTS, "Results", [Span("s1", RESULT, SectionKind.RESULTS)]),
        Section(SectionKind.METHODS, "Methods", [Span("s2", METHOD, SectionKind.METHODS)]),
    ]
    p.figures = [Figure(label="Figure 1", caption_spans=[Span("s3", CAPTION, SectionKind.OTHER, "Figure 1")])]
    return p


@pytest.fixture
def book() -> FactBook:
    return FactBook(paper())


# --- quotes ---------------------------------------------------------------------


def test_a_quote_must_appear_in_order():
    assert quote_in_order("did not change survival", RESULT)
    assert not quote_in_order("survival change not did", RESULT)


def test_a_dropped_not_is_not_a_near_match():
    assert not quote_in_order("Knockout of p53 in male mice (n = 7) did change survival, but reduced tumour size", RESULT)


def test_typography_does_not_matter():
    assert quote_in_order("knockout of p53 in male mice", "Knockout of p53 in male mice (n = 7)")


# --- paraphrase grounding ---------------------------------------------------------


@pytest.mark.parametrize(
    "text, reason",
    [
        ("Knockout of p53 reduced tumour size by 50%.", "numbers"),
        ("Knockout of p53 changed survival.", "negation"),
        ("Knockout of p53 increased tumour size.", "direction"),
        ("Knockout of p53 reduced tumour size.", None),
    ],
)
def test_a_paraphrase_may_not_add_a_number_drop_a_negation_or_flip_direction(text, reason):
    quote = "reduced tumour size by 40% at day 14"
    if reason == "negation":
        quote = "did not change survival"
    ok, why = grounded(text, quote)
    if reason is None:
        assert ok, why
    else:
        assert not ok and reason in why


def test_scope_must_survive():
    ok, why = grounded("Knockout reduced tumour size.", "In male mice, knockout reduced tumour size.")
    assert not ok and "scope" in why


# --- the book ---------------------------------------------------------------------


def test_evidence_comes_from_the_spans_not_the_model(book):
    fid = book.from_model(
        text="Mice were injected with virus.", quote="injected with 5 nl of virus", span_ids=["s2"], about="F1:a", field="design"
    )
    assert book.facts[fid].evidence is Evidence.METHODS
    fid = book.from_model(text="Survival curves are shown.", quote="Survival curves for wild-type", span_ids=["s3"], about="F1:a", field="caption")
    assert book.facts[fid].evidence is Evidence.CAPTION
    fid = book.from_model(text="Tumours shrank.", quote="reduced tumour size by 40%", span_ids=["s1"], about="F1:a", field="shows")
    assert book.facts[fid].evidence is Evidence.BODY


def test_a_fact_with_no_span_is_dropped_and_recorded(book):
    assert book.from_model(text="x is true", quote="x is true", span_ids=[], about="paper", field="claim") is None
    assert "cites no span" in book.dropped[-1].problem


def test_a_nonexistent_span_is_dropped(book):
    assert book.from_model(text="a", quote="a quote here", span_ids=["s99"], about="paper", field="claim") is None
    assert "do not exist" in book.dropped[-1].problem


def test_a_fact_without_a_quote_is_dropped(book):
    assert book.from_model(text="Survival unchanged.", quote="", span_ids=["s1"], about="paper", field="claim") is None


def test_an_ungrounded_paraphrase_shows_the_papers_own_words_instead(book):
    fid = book.from_model(
        text="Knockout of p53 reduced tumour size by 90%.", quote="reduced tumour size by 40% at day 14",
        span_ids=["s1"], about="F1:a", field="shows",
    )
    fact = book.facts[fid]
    assert fact.verbatim and fact.text == "reduced tumour size by 40% at day 14"


def test_background_may_only_define_terms(book):
    assert book.background(text="p53 is a tumour suppressor.", about="paper", field="term")
    assert book.background(text="The result is robust.", about="paper", field="shows") is None
    assert "may not fill" in book.dropped[-1].problem


def test_an_assessment_needs_reasoning_and_a_target(book):
    assert book.assessment(text="n is small.", reasoning="", span_ids=["s1"], about="F1:a") is None
    assert book.assessment(text="n is small.", reasoning="n = 7", span_ids=[], about="F1:a") is None
    assert book.assessment(text="n is small.", reasoning="n = 7", span_ids=["s1"], about="F1:a")
    assert book.assessment(text="n is small.", reasoning="x", span_ids=["s1"], about="F1:a", field="shows") is None


def test_an_assessment_may_not_invent_a_number(book):
    assert book.assessment(text="Only 3 mice per group.", reasoning="small", span_ids=["s1"], about="F1:a") is None


def test_image_reads_are_labelled_and_limited(book):
    fid = book.from_image(text="The panel looks like a bar chart.", about="F1:a", field="plot_type")
    assert book.facts[fid].evidence is Evidence.IMAGE
    assert "figure image" in book.facts[fid].label
    assert book.from_image(text="Tumours shrank by 12%.", about="F1:a", field="direction") is None


def test_the_same_fact_is_stored_once(book):
    a = book.from_span("s1", about="F1:a", field="claim")
    b = book.from_span("s1", about="F1:a", field="claim")
    assert a == b and len(book.facts) == 1


def test_a_book_survives_a_round_trip_so_a_paper_can_be_taught_again(book):
    fid = book.from_span("s1", about="F1:a", field="claim")
    again = FactBook.restore(book.to_dict(), book.cited_spans())
    assert again.facts[fid].text == RESULT and again.facts[fid].evidence is Evidence.BODY
    assert again.from_span("s1", about="F1:a", field="claim") == fid


def test_a_closing_heading_without_the_word_discussion_is_still_the_discussion():
    from reteach.jats import classify_section

    assert classify_section("Future directions and conclusion") is SectionKind.DISCUSSION
    assert classify_section("Concluding remarks and conclusion") is SectionKind.DISCUSSION
    assert classify_section("Cell diversity") is SectionKind.OTHER
