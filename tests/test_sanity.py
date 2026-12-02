"""Tests for the extraction sanity checks.

The point of these checks is to catch the two bugs that reached the gold
standards. So the first test reintroduces the exact nested-section bug and
asserts the check fires. If it does not, the check is decoration.
"""

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.jats import read_jats, read_jats_file  # noqa: E402
from reteach.model import Figure, Panel, Paper, Section, SectionKind, Span  # noqa: E402
from reteach.sanity import (  # noqa: E402
    MIN_METHODS_CHARS,
    assert_sources_readable,
    check_paper,
)

XML_DIR = ROOT / "research" / "neurobiology" / "raw" / "xml"
VOCALISATION = XML_DIR / "PMC10689238.xml"

needs_corpus = pytest.mark.skipif(
    not VOCALISATION.exists(), reason="research corpus not present"
)


def paper_with(**sections: str) -> Paper:
    """A Paper holding the given section text, for testing the checks alone."""
    paper = Paper(id="test", licence="cc-by")
    for name, text in sections.items():
        kind = SectionKind(name)
        paper.sections.append(
            Section(kind=kind, title=name.title(), spans=[Span(id=f"s-{name}", text=text, section=kind)])
        )
    return paper


class TestSourcesReadable:
    """The check that should have blocked 'built from the methods'."""

    def test_rejects_truncated_methods(self):
        paper = paper_with(methods="Mice were housed at Stanford." * 5)
        problems = assert_sources_readable(paper, [SectionKind.METHODS])
        assert problems and "too little" in problems[0]

    def test_accepts_real_methods(self):
        paper = paper_with(methods="x" * (MIN_METHODS_CHARS + 1))
        assert assert_sources_readable(paper, [SectionKind.METHODS]) == []

    def test_missing_section_is_a_problem(self):
        assert assert_sources_readable(paper_with(), [SectionKind.METHODS])


@needs_corpus
class TestAgainstTheRealBugs:
    """Reintroduce each bug and prove the check catches it."""

    @pytest.fixture(scope="class")
    def xml(self):
        return VOCALISATION.read_text(encoding="utf-8", errors="replace")

    def test_healthy_paper_passes(self, xml):
        report = check_paper(read_jats(xml, "PMC10689238"), xml)
        assert not report.errors, report.summary()

    def test_catches_the_nested_section_bug(self, xml, monkeypatch):
        """The exact bug: a non-nesting regex truncating Methods.

        Before the fix this paper yielded 792 characters of Methods instead of
        14,264, and nothing noticed. With the check in place it must fail
        loudly, naming Methods.
        """
        import reteach.jats as jats

        def broken_top_level_sections(body: str) -> list[str]:
            # The original, non-nesting implementation.
            return re.findall(r"<sec\b[^>]*>(.*?)</sec>", body, re.S)

        monkeypatch.setattr(jats, "top_level_sections", broken_top_level_sections)
        paper = jats.read_jats(xml, "PMC10689238")

        assert len(paper.section_text(SectionKind.METHODS)) < MIN_METHODS_CHARS, (
            "the bug was not reintroduced, so this test proves nothing"
        )
        report = check_paper(paper, xml)
        assert report.errors, "the sanity check missed the nested-section bug"
        assert any("methods" in c.name for c in report.errors), report.summary()

    def test_catches_a_section_that_vanishes_entirely(self, xml):
        """The other bug's shape: text present in the document, absent after parsing."""
        paper = read_jats(xml, "PMC10689238")
        paper.sections = [s for s in paper.sections if s.kind is not SectionKind.RESULTS]
        report = check_paper(paper, xml)
        assert report.errors
        assert any("results" in c.name or "ratio" in c.name for c in report.errors)


@needs_corpus
class TestProvenance:
    def test_dangling_span_is_an_error(self):
        """A claim must never cite a source id that does not exist."""
        paper = read_jats_file(VOCALISATION)
        figure = next(f for f in paper.main_figures() if f.panels)
        figure.panels[0].caption_span_ids = ["s-does-not-exist"]
        report = check_paper(paper)
        assert report.errors
        assert any(c.name == "panel-spans-resolve" for c in report.errors)

    def test_real_paper_has_resolving_spans(self):
        report = check_paper(read_jats_file(VOCALISATION))
        resolve = next(c for c in report.checks if c.name == "panel-spans-resolve")
        assert resolve.passed, resolve.detail


class TestReportShape:
    def test_summary_reads_cleanly_when_passing(self):
        paper = paper_with(results="x" * 3000, methods="y" * 3000)
        paper.figures.append(
            Figure(
                label="Fig. 1",
                caption_spans=[Span(id="c1", text="A caption.")],
                panels=[Panel(label="a", caption_span_ids=["c1"])],
            )
        )
        report = check_paper(paper)
        assert report.ok, report.summary()
        assert "passed" in report.summary()

    def test_a_paper_with_no_figures_is_an_error(self):
        """Every research paper we teach has figures. None means extraction failed."""
        report = check_paper(paper_with(results="x" * 3000))
        assert any(c.name == "figures-found" and not c.passed for c in report.errors)

    def test_no_licence_is_flagged(self):
        paper = paper_with(results="x" * 3000)
        paper.licence = None
        report = check_paper(paper)
        assert any(c.name == "licence-known" and not c.passed for c in report.checks)
