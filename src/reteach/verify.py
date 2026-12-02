"""Check that every statement we show can be traced to something we read.

This is the rule the whole product rests on: if we cannot trace it, we do not
show it. The gold-standard reviews proved why it needs to be code rather than
a convention. Three failures got through a hand-written document:

  - a claim sourced to "Methods" when 792 characters of Methods were held
  - a figure read that missed three of four bars in the panel
  - a critique asserting the Discussion was unavailable when it was not

The first and third are mechanically checkable, and this module checks them.
The second is not: no verifier catches a vision model misreading an image, so
image-derived claims are labelled rather than trusted, and their label must
survive into the output.

Design follows research/pipeline/REPORT.md section 5:
  - every statement carries the span ids it rests on
  - a quotation must match its span exactly, or almost exactly
  - a paraphrase is checked for scope: species, n, conditions, direction
  - anything untraceable is dropped, not softened
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Optional, Sequence

from .model import Paper, SectionKind, Span


class Evidence(str, Enum):
    """Where a statement came from. This label must reach the reader."""

    CAPTION = "caption"
    BODY = "body"  # results, introduction, discussion
    METHODS = "methods"
    IMAGE = "image"  # read off the figure by a vision model
    SUPPLEMENT = "supplement"
    BACKGROUND = "background"  # general knowledge, not from this paper
    ASSESSMENT = "assessment"  # our judgement, not the paper's claim

    @property
    def is_from_paper(self) -> bool:
        return self in {
            Evidence.CAPTION,
            Evidence.BODY,
            Evidence.METHODS,
            Evidence.SUPPLEMENT,
        }

    @property
    def needs_hedging(self) -> bool:
        """Image reads and our own judgements must never look like paper facts."""
        return self in {Evidence.IMAGE, Evidence.ASSESSMENT, Evidence.BACKGROUND}


@dataclass
class Statement:
    """One thing the walkthrough says, with what it rests on."""

    text: str
    evidence: Evidence
    span_ids: list[str] = field(default_factory=list)
    quote: Optional[str] = None  # verbatim text that must appear in a span
    #: Numbers read off a plot must be marked approximate.
    approximate: bool = False


@dataclass
class Finding:
    statement: str
    problem: str
    severity: str = "drop"  # drop | hedge | warn


@dataclass
class VerificationResult:
    kept: list[Statement] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)

    @property
    def dropped(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "drop"]

    @property
    def ok(self) -> bool:
        return not self.dropped

    def summary(self) -> str:
        if self.ok and not self.findings:
            return f"{len(self.kept)} statements, all traceable"
        lines = [f"{len(self.kept)} kept, {len(self.dropped)} dropped"]
        for finding in self.findings:
            lines.append(f"  [{finding.severity}] {finding.problem}: {finding.statement[:70]}")
        return "\n".join(lines)


# --- quote matching ----------------------------------------------------------

_PUNCT = re.compile(r"[‘’“”‐-―]")


def normalise_quote(text: str) -> str:
    """Make quotes comparable without changing their meaning.

    Journals vary in dashes, quote marks and spacing; a quotation that differs
    only in typography is still the paper's own words.
    """
    text = unicodedata.normalize("NFKC", text)
    text = _PUNCT.sub(lambda m: "'" if m.group(0) in "‘’" else
                      ('"' if m.group(0) in "“”" else "-"), text)
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


def quote_matches(quote: str, span_text: str, threshold: float = 0.95) -> bool:
    """Is this quotation really in that span?

    Exact match after normalisation, or a near match that tolerates a dropped
    word. We do not accept paraphrase here: a quotation is a promise that these
    are the paper's words.
    """
    q, s = normalise_quote(quote), normalise_quote(span_text)
    if not q:
        return False
    if q in s:
        return True
    # Allow a near match on word overlap, for quotes that drop a stray word.
    q_words = q.split()
    if len(q_words) < 4:
        return False
    s_words = set(s.split())
    hits = sum(1 for w in q_words if w in s_words)
    return hits / len(q_words) >= threshold


# --- scope checking ----------------------------------------------------------

#: Scope qualifiers that must not be lost when summarising. Dropping these is
#: how AI summaries over-generalise, measured at about 5x the human rate.
SCOPE_PATTERNS: dict[str, re.Pattern[str]] = {
    "species": re.compile(r"\b(mice|mouse|rat|rats|human|humans|monkey|macaque|zebrafish|drosophila|c\. elegans)\b", re.I),
    "sex": re.compile(r"\b(male|female)\b", re.I),
    "model_system": re.compile(r"\b(in vitro|in vivo|ex vivo|slice|culture[sd]?|anaesthetis?zed|awake|head-fixed)\b", re.I),
    "n": re.compile(r"\bn\s*=\s*\d+", re.I),
}


def scope_in(text: str) -> set[str]:
    """Which scope qualifiers this text carries."""
    return {name for name, pattern in SCOPE_PATTERNS.items() if pattern.search(text)}


def lost_scope(statement: str, sources: Iterable[str]) -> set[str]:
    """Scope qualifiers present in the source but missing from our statement.

    This is the check for the failure the pain-point research identified as
    the biggest in AI summaries: "ablation abolished calling" when the source
    says "in male mice, n = 7".
    """
    source_scope: set[str] = set()
    for text in sources:
        source_scope |= scope_in(text)
    return source_scope - scope_in(statement)


# --- number checking ---------------------------------------------------------

_NUMBER = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)?)\s*(%|ms|s\b|mm|nl|kHz|Hz|mice|animals|cells|sessions|neurons)?")


def numbers_in(text: str) -> set[str]:
    """Numeric tokens, normalised, for checking a statement against its source."""
    out: set[str] = set()
    for match in _NUMBER.finditer(text):
        value = match.group(1).replace(",", "")
        try:
            out.add(f"{float(value):g}")
        except ValueError:
            continue
    return out


def unsupported_numbers(statement: str, sources: Iterable[str]) -> set[str]:
    """Numbers in our statement that appear in none of its sources.

    A number nobody wrote down is the most damaging thing we can show. One
    reviewer reported being given "3 samples" by an AI tool when the paper
    said 51, with no way to tell.
    """
    source_numbers: set[str] = set()
    for text in sources:
        source_numbers |= numbers_in(text)
    return numbers_in(statement) - source_numbers


# --- the verifier ------------------------------------------------------------

#: Words that signal a claim stronger than evidence usually supports.
ABSOLUTE_LANGUAGE = re.compile(
    r"\b(proves?|proven|demonstrates? conclusively|cannot possibly|always|never|"
    r"simply cannot|definitively|unambiguously|entirely rules? out)\b",
    re.I,
)


def verify(
    statements: Sequence[Statement],
    paper: Paper,
    *,
    claimed_sources: Sequence[SectionKind] = (),
) -> VerificationResult:
    """Check every statement, keeping only what we can stand behind.

    ``claimed_sources`` are the sections a document says it was built from.
    Both gold standards claimed the Methods while holding 792 characters of
    it, so that claim is checked here too.
    """
    result = VerificationResult()
    spans = paper.spans()

    # A document may not claim a source it does not hold enough of.
    from .sanity import assert_sources_readable  # local import avoids a cycle

    for problem in assert_sources_readable(paper, list(claimed_sources)):
        result.findings.append(
            Finding(statement="(document sourcing)", problem=problem, severity="drop")
        )

    for statement in statements:
        sources: list[str] = []
        missing = [sid for sid in statement.span_ids if sid not in spans]

        if missing:
            result.findings.append(
                Finding(
                    statement=statement.text,
                    problem=f"cites span(s) that do not exist: {', '.join(missing)}",
                    severity="drop",
                )
            )
            continue

        sources = [spans[sid].text for sid in statement.span_ids]

        # A statement attributed to the paper must cite something.
        if statement.evidence.is_from_paper and not statement.span_ids:
            result.findings.append(
                Finding(
                    statement=statement.text,
                    problem=f"attributed to the {statement.evidence.value} but cites no span",
                    severity="drop",
                )
            )
            continue

        # A quotation must really be a quotation.
        if statement.quote:
            if not any(quote_matches(statement.quote, text) for text in sources):
                result.findings.append(
                    Finding(
                        statement=statement.text,
                        problem="quotation does not appear in the cited span",
                        severity="drop",
                    )
                )
                continue

        # Numbers must come from somewhere, unless read off an image and
        # marked approximate.
        if statement.evidence is not Evidence.IMAGE:
            invented = unsupported_numbers(statement.text, sources)
            if invented and statement.evidence.is_from_paper:
                result.findings.append(
                    Finding(
                        statement=statement.text,
                        problem=f"numbers not found in the cited source: {', '.join(sorted(invented))}",
                        severity="drop",
                    )
                )
                continue
        elif not statement.approximate and numbers_in(statement.text):
            result.findings.append(
                Finding(
                    statement=statement.text,
                    problem="a value read off a figure must be marked approximate",
                    severity="hedge",
                )
            )

        # Scope must survive into the statement.
        if statement.evidence.is_from_paper:
            dropped = lost_scope(statement.text, sources)
            if dropped:
                result.findings.append(
                    Finding(
                        statement=statement.text,
                        problem=f"loses scope from the source: {', '.join(sorted(dropped))}",
                        severity="hedge",
                    )
                )

        # Absolute language needs evidence that can carry it.
        if ABSOLUTE_LANGUAGE.search(statement.text):
            result.findings.append(
                Finding(
                    statement=statement.text,
                    problem="absolute language; soften or justify",
                    severity="hedge",
                )
            )

        result.kept.append(statement)

    return result


def label_for(evidence: Evidence) -> str:
    """How a statement's provenance is shown to the reader.

    The reviews found this table to be the product's most valuable feature:
    both the professor and the PhD student used it to catch real errors. So
    the labels must be unambiguous, especially for image reads.
    """
    return {
        Evidence.CAPTION: "figure caption",
        Evidence.BODY: "the paper's text",
        Evidence.METHODS: "Methods",
        Evidence.IMAGE: "read from the figure image",
        Evidence.SUPPLEMENT: "supplementary material",
        Evidence.BACKGROUND: "background knowledge, not from this paper",
        Evidence.ASSESSMENT: "our assessment",
    }[evidence]
