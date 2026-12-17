"""Full coverage: every panel ends up in a step, even when the prose reached none."""

from __future__ import annotations

from types import SimpleNamespace

from reteach.facts import FactBook
from reteach.model import Figure, Paper, SectionKind, Span
from reteach.reader import PaperAnalysis, _cover_unclaimed


def test_panels_no_claim_reached_still_get_a_step_from_their_caption():
    p = Paper(id="t", title="T")
    p.figures = [
        Figure(label="Figure 1", caption_spans=[Span("s1", "Calcium responses in neurons.", SectionKind.OTHER, "Figure 1")]),
        Figure(label="Figure 2", caption_spans=[Span("s2", "Spike rates over days.", SectionKind.OTHER, "Figure 2")]),
    ]
    book = FactBook(p)
    analysis = PaperAnalysis(paper_id="t", title="T", book=book)
    analysis.figure_order = ["F1", "F2"]
    analysis.figure_labels = {"F1": "Figure 1", "F2": "Figure 2"}
    analysis.panels = {"F1:a": SimpleNamespace(claim_id=None), "F1:b": SimpleNamespace(claim_id=None), "F2:a": SimpleNamespace(claim_id=None)}
    by_figure = {
        "F1": [SimpleNamespace(id="F1:a", caption_spans=[p.figures[0].caption_spans[0]]), SimpleNamespace(id="F1:b", caption_spans=[])],
        "F2": [SimpleNamespace(id="F2:a", caption_spans=[p.figures[1].caption_spans[0]])],
    }
    claimed = {"F2:a": "c1"}  # Figure 2 already covered by a prose claim
    n = iter(range(2, 10))
    _cover_unclaimed(book, analysis, by_figure, claimed, lambda: f"c{next(n)}")
    assert [c.question for c in analysis.claims] == ["What does Figure 1 show?"]
    assert analysis.claims[0].panel_ids == ["F1:a", "F1:b"]
    assert claimed == {"F2:a": "c1", "F1:a": "c2", "F1:b": "c2"}
