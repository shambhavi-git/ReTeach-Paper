"""Catch silent extraction failures before they become confident claims.

Two extraction bugs reached the gold standards, and both were found by human
reviewers from downstream symptoms rather than by testing the extractor:

  1. Results prose reported as missing when 11,352 characters were present.
  2. Methods truncated from 14,264 characters to 792, because JATS nests
     sections and a non-nesting regex stopped at the first closing tag.

Both are the same shape: an extractor returns far less text than the document
holds, nothing notices, and a downstream document then cites a source it never
actually read. The provenance table was reporting an *intent* ("Methods"), not
a fact, and a reader has no way to see the difference.

A character-count ratio check per section would have caught both in seconds.
This module is that check. It is deliberately crude: it compares what we
extracted against the raw document and flags implausible ratios. It cannot
tell whether the text is *correct*, only whether a plausible amount of it
arrived.

Run it on every ingest. A warning here is not fatal, but a claim built on a
section that failed this check must not be presented as sourced.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from .model import Paper, SectionKind

#: Below this share of the raw body text, extraction is suspect.
#: A full-text paper's body sections should account for most of the prose.
MIN_BODY_RATIO = 0.40

#: A named section holding less than this is almost certainly truncated,
#: unless the document genuinely lacks it.
MIN_SECTION_CHARS = 1000

#: Methods sections are long. Anything shorter than this in a paper that has
#: a Methods heading means the nesting was not followed.
MIN_METHODS_CHARS = 2000

#: Sections we expect to find in a research paper with full text.
EXPECTED = (SectionKind.RESULTS, SectionKind.METHODS)


@dataclass
class Check:
    """One sanity check and its outcome."""

    name: str
    passed: bool
    detail: str
    severity: str = "warning"  # warning | error


@dataclass
class SanityReport:
    paper_id: str
    checks: list[Check] = field(default_factory=list)

    @property
    def failures(self) -> list[Check]:
        return [c for c in self.checks if not c.passed]

    @property
    def errors(self) -> list[Check]:
        return [c for c in self.failures if c.severity == "error"]

    @property
    def ok(self) -> bool:
        return not self.failures

    def add(self, name: str, passed: bool, detail: str, severity: str = "warning") -> None:
        self.checks.append(Check(name, passed, detail, severity))

    def summary(self) -> str:
        if self.ok:
            return f"{self.paper_id}: all {len(self.checks)} checks passed"
        lines = [f"{self.paper_id}: {len(self.failures)} of {len(self.checks)} checks failed"]
        for check in self.failures:
            lines.append(f"  [{check.severity}] {check.name}: {check.detail}")
        return "\n".join(lines)


def _raw_body_chars(xml: str) -> int:
    """Characters of prose in the raw <body>, ignoring markup and captions.

    This is the denominator: roughly how much text the document actually has,
    independent of how our section parser walked it.
    """
    body = re.search(r"<body>(.*?)</body>", xml, re.S)
    if not body:
        return 0
    text = body.group(1)
    # Captions are extracted separately, so exclude them from the comparison.
    text = re.sub(r"<fig\b.*?</fig>", " ", text, flags=re.S)
    text = re.sub(r"<table-wrap\b.*?</table-wrap>", " ", text, flags=re.S)
    paragraphs = re.findall(r"<p\b[^>]*>(.*?)</p>", text, re.S)
    stripped = [re.sub(r"<[^>]+>", "", p) for p in paragraphs]
    return sum(len(s.strip()) for s in stripped)


def check_paper(paper: Paper, xml: Optional[str] = None) -> SanityReport:
    """Run every sanity check on an ingested paper.

    Pass the raw XML to enable the ratio checks, which are the ones that would
    have caught both known bugs.
    """
    report = SanityReport(paper_id=paper.id)

    # --- extraction completeness ---------------------------------------------
    if xml:
        raw = _raw_body_chars(xml)
        got = sum(len(s.text) for s in paper.sections if s.kind is not SectionKind.ABSTRACT)
        if raw > 2000:
            ratio = got / raw
            report.add(
                "body-extraction-ratio",
                ratio >= MIN_BODY_RATIO,
                f"extracted {got:,} of about {raw:,} characters of body prose "
                f"({ratio:.0%}); below {MIN_BODY_RATIO:.0%} suggests a parser "
                "stopped early",
                severity="error",
            )

        # A heading present in the raw XML but nearly empty after extraction is
        # the exact signature of the nested-section bug.
        for kind, floor in ((SectionKind.METHODS, MIN_METHODS_CHARS),
                            (SectionKind.RESULTS, MIN_SECTION_CHARS)):
            heading = re.search(
                rf"<title>[^<]*{kind.value}[^<]*</title>", xml, re.I
            )
            got_chars = len(paper.section_text(kind))
            if heading and got_chars < floor:
                report.add(
                    f"{kind.value}-truncated",
                    False,
                    f"the document has a {kind.value.title()} heading but only "
                    f"{got_chars:,} characters were extracted (expected at least "
                    f"{floor:,}). Do not cite {kind.value} as a source.",
                    severity="error",
                )
            elif heading:
                report.add(
                    f"{kind.value}-present",
                    True,
                    f"{got_chars:,} characters extracted",
                )

    # --- figures and panels ---------------------------------------------------
    figures = paper.figures
    report.add(
        "figures-found",
        bool(figures),
        f"{len(figures)} figures ({len(paper.main_figures())} main)",
        severity="error" if not figures else "warning",
    )

    if figures:
        no_caption = [f for f in figures if not f.caption_text]
        report.add(
            "figures-have-captions",
            not no_caption,
            f"{len(no_caption)} figures have no caption text"
            if no_caption
            else "every figure has a caption",
        )

        unsplit = [f for f in paper.main_figures() if not f.panels]
        report.add(
            "panels-identified",
            len(unsplit) <= len(paper.main_figures()) / 2,
            f"{len(unsplit)} of {len(paper.main_figures())} main figures have "
            "no panels identified",
        )

    # --- provenance -----------------------------------------------------------
    # Every panel must point at a caption span that exists. A dangling id means
    # a claim could be attributed to a source that was never stored.
    spans = paper.spans()
    dangling = [
        (fig.label, panel.label, span_id)
        for fig in figures
        for panel in fig.panels
        for span_id in panel.caption_span_ids
        if span_id not in spans
    ]
    report.add(
        "panel-spans-resolve",
        not dangling,
        f"{len(dangling)} panels cite a span id that does not exist"
        if dangling
        else f"all panel citations resolve ({len(spans)} spans)",
        severity="error" if dangling else "warning",
    )

    # --- rights ---------------------------------------------------------------
    report.add(
        "licence-known",
        paper.licence is not None,
        f"licence: {paper.licence}" if paper.licence else
        "no licence stated; figures may not be redisplayed",
    )

    return report


def assert_sources_readable(paper: Paper, claimed: list[SectionKind]) -> list[str]:
    """Which claimed sources hold too little text to have actually been read.

    Call this before writing any document that says "built from the methods".
    Both gold standards made that claim while holding 792 characters of
    Methods, and nothing checked.
    """
    problems: list[str] = []
    for kind in claimed:
        text = paper.section_text(kind)
        floor = MIN_METHODS_CHARS if kind is SectionKind.METHODS else MIN_SECTION_CHARS
        if len(text) < floor:
            problems.append(
                f"{kind.value}: only {len(text):,} characters held, "
                f"too little to cite as a source"
            )
    return problems
