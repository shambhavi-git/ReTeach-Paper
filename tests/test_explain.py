"""'I didn't get this': simpler words, never new content."""

from __future__ import annotations

from reteach.facts import FactBook
from reteach.llm import FakeClient
from reteach.model import Paper, Section, SectionKind, Span
from reteach.tutor import explain

RESULT = "Knockout of p53 in male mice (n = 7) reduced tumour size by 40% at day 14."


def book() -> tuple[FactBook, str]:
    p = Paper(id="t", title="T")
    p.sections = [Section(SectionKind.RESULTS, "Results", [Span("s1", RESULT, SectionKind.RESULTS)])]
    b = FactBook(p)
    return b, b.from_span("s1", about="F1:a", field="shows")


def test_a_faithful_simpler_wording_is_kept():
    b, fid = book()
    client = FakeClient({"Explain them again": {"sentences": [
        {"text": "Knocking out p53 in 7 male mice made tumours 40% smaller by day 14 (n = 7).", "facts": [fid], "analogy": False},
        {"text": "Think of p53 like a brake on a car.", "facts": [fid], "analogy": True},
    ]}})
    out = explain(b, [fid], client)
    assert out["note"] == ""
    assert [s["kind"] for s in out["sentences"]] == ["taught", "analogy"]
    assert out["sentences"][1]["label"] == "analogy, not from the paper"


def test_an_invented_number_is_refused_and_the_papers_words_are_shown():
    b, fid = book()
    client = FakeClient({"Explain them again": {"sentences": [
        {"text": "Tumours were 90% smaller in male mice.", "facts": [fid], "analogy": False},
    ]}})
    out = explain(b, [fid], client)
    assert "own words" in out["note"]
    assert out["sentences"][0]["text"] == RESULT


def test_a_model_failure_still_gives_the_paper_text():
    b, fid = book()
    out = explain(b, [fid], FakeClient({"Explain them again": RuntimeError("model down")}))
    assert out["sentences"][0]["text"] == RESULT and "could not be written" in out["note"]


def test_unknown_facts_get_nothing_invented():
    b, _ = book()
    assert explain(b, ["f999"], FakeClient({}))["sentences"] == []
