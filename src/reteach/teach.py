"""The teaching pass: turn checked analysis into a walkthrough a human reads.

Everything before this module is extraction and checking. This module is the
only one that writes prose, and it is the cheap half of the system.

    prepare(paper)  ->  WalkthroughPlan        pipeline.py, offline, deterministic
    analyse(plan)   ->  PaperAnalysis          analysis.py, expensive, ONCE per paper
    teach(analysis) ->  Walkthrough            here, cheap, ONCE PER READER PROFILE

The split is a hard rule, not an optimisation. The research says the expensive
reading happens once and the teaching layer is a re-render, so **nothing here
may touch the paper**. ``write_walkthrough`` is handed a ``PaperAnalysis`` and a
``ReaderProfile`` and may read no other source; ``_assert_analysis_only`` makes
that structural rather than aspirational. A profile change must cost one
re-render, never a re-read.

Why the prompts look the way they do
------------------------------------
Three readers sat comprehension exams on the hand-written gold standards
(goldstandard/reviews/README.md). Their findings were measured, not opinions,
and each one is enforced twice here: once as an instruction in the prompt, and
once as a check in ``check_step`` that runs on what the model returned. A rule
that lives only in a prompt is a hope.

  1. A callout must teach HOW TO LOOK. "Read the lines, not the dots" changed
     what a reader could see; "R2 = 0.15" did not. Test: if the callout still
     makes sense with the image deleted, it is a caption, not a callout.
  2. Say which panels carry the argument BEFORE walking through them all.
  3. Every caveat needs a verdict: flaw, or not a flaw. A reader spent a whole
     walkthrough suspicious of a panel that was fine.
  4. Define every term at first use. Readers listed: SEM, two-tailed,
     overshoot, epoch, efficacy, excitatory, cross-validated.
  5. Ask the reader a question BEFORE revealing the caveats. A reader felt fine
     while reading and only found her gaps when forced to articulate them.
  6. Separate "this limits what you can conclude" (a caveat) from "our
     extraction fell short" (a footer). Reader warnings are not plumbing notes.
  7. A hard idea gets five sentences and a concrete example, or a skippable
     box. Never three dense lines.
  8. Supplementary material is "named, not read" unless it was actually read.
     A false tick nearly sent a reader into a seminar believing a central claim
     had been verified on her behalf.

Dependencies built in parallel
------------------------------
``llm.ModelClient`` and the ``analysis`` dataclasses are being written by other
agents at the same time as this file. Both are imported if present and
otherwise defined here as minimal structural stand-ins, so this module and its
tests run standalone. The stand-ins are Protocols and plain dataclasses with
exactly the attributes used below; when the real modules land, the imports take
over and nothing else changes. See ``USING_STUBS``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, replace
from typing import Any, Iterable, Optional, Protocol, Sequence, runtime_checkable

from .verify import Evidence, Statement, label_for

# --- interfaces shared with modules being built in parallel ------------------

USING_STUBS: set[str] = set()

try:  # pragma: no cover - exercised once the parallel agent lands llm.py
    from .llm import ModelClient  # type: ignore
except ImportError:
    USING_STUBS.add("llm.ModelClient")

    @runtime_checkable
    class ModelClient(Protocol):  # type: ignore[no-redef]
        """The one thing this module needs from a language model.

        Minimal stand-in for ``reteach.llm.ModelClient``. Any object with a
        ``complete`` taking a system prompt and a user prompt and returning the
        text satisfies it, including the fake client in the tests.
        """

        def complete(
            self,
            prompt: str,
            *,
            system: str = "",
            max_tokens: int = 2000,
            temperature: float = 0.0,
        ) -> str: ...


#: ``analysis.py`` is being written in parallel and has landed with a different
#: shape from what the teaching layer consumes: its ``Claim`` carries
#: ``statement``/``panel_refs`` and its ``PanelReading`` wraps every value in a
#: sourced ``Field``. Those are the right shapes for an *analysis* object. They
#: are not the shape a teaching pass wants, so this module keeps its own
#: teaching-side view and the two are joined by an adapter rather than by
#: pretending they are the same class. The adapter is ``from_analysis`` below;
#: it is the single place to change when the analysis module settles.
try:  # pragma: no cover - taken once analysis.py exports the teaching view
    from .analysis import (  # type: ignore
        Caveat,
        Claim,
        PanelReading,
        PaperAnalysis,
        Term,
    )
except ImportError:
    USING_STUBS.add("analysis")

    @dataclass
    class PanelReading:  # type: ignore[no-redef]
        """What the analysis pass concluded about one panel.

        ``carries_argument`` is what rule 2 renders: the panels that do the
        work are named before the walk-through of all of them. ``read_from``
        is the provenance label that reaches the reader.
        """

        figure_label: Optional[str]
        panel_label: str
        what_it_shows: str = ""
        how_to_read_it: str = ""
        values: list[str] = field(default_factory=list)
        carries_argument: bool = False
        duplicate_of: Optional[str] = None
        span_ids: list[str] = field(default_factory=list)
        read_from: Evidence = Evidence.CAPTION
        approximate: bool = False
        unreadable: str = ""

    @dataclass
    class Caveat:  # type: ignore[no-redef]
        """A limitation, with the verdict rule 3 demands.

        ``verdict`` is "flaw", "not_a_flaw" or "open". ``is_extraction_gap``
        separates rule 6's two kinds: a limit on what the reader may conclude
        from the paper, versus a shortfall in our own extraction.
        """

        text: str
        verdict: str = "open"
        reasoning: str = ""
        is_extraction_gap: bool = False
        span_ids: list[str] = field(default_factory=list)

    @dataclass
    class Term:  # type: ignore[no-redef]
        """A term that must be defined at first use (rule 4)."""

        term: str
        definition: str = ""
        hard: bool = False
        example: str = ""

    @dataclass
    class Claim:  # type: ignore[no-redef]
        """One step of the argument. Claims are the unit, not figures."""

        id: str = ""
        question: str = ""
        claim: str = ""
        follows_from: str = ""
        design: str = ""
        design_diagram: str = ""
        panels: list[str] = field(default_factory=list)
        shows: list[str] = field(default_factory=list)
        caveats: list[Caveat] = field(default_factory=list)
        terms: list[Term] = field(default_factory=list)
        statistics: str = ""
        n_description: str = ""
        supplements: list[Any] = field(default_factory=list)
        one_sentence: str = ""
        span_ids: list[str] = field(default_factory=list)
        figure_label: Optional[str] = None
        figure_image: Optional[str] = None

    @dataclass
    class PaperAnalysis:  # type: ignore[no-redef]
        """Everything the expensive pass learned. The ONLY input to teaching."""

        paper_id: str = ""
        title: str = ""
        citation: str = ""
        licence: Optional[str] = None
        may_display_figures: bool = False
        triage: dict[str, str] = field(default_factory=dict)
        prerequisites: list[Term] = field(default_factory=list)
        claims: list[Claim] = field(default_factory=list)
        panel_readings: list[PanelReading] = field(default_factory=list)
        supplements: list[Any] = field(default_factory=list)
        coverage: dict[str, Any] = field(default_factory=dict)
        gaps: list[Any] = field(default_factory=list)
        statements: list[Statement] = field(default_factory=list)
        warnings: list[str] = field(default_factory=list)


# --- the reader --------------------------------------------------------------

#: Background levels, in the order the research names them.
LEVELS = ("undergraduate", "phd", "expert")

#: Terms three readers named as undefined. Any of these appearing in a step
#: without a definition is a rule-4 failure, checked rather than trusted.
ALWAYS_DEFINE = (
    "SEM", "two-tailed", "one-tailed", "overshoot", "epoch", "efficacy",
    "excitatory", "inhibitory", "cross-validated", "cross-validation",
    "paired t-test", "unpaired", "bootstrap", "ΔF/F", "z-score", "z-scored",
    "FDR", "post hoc", "ANOVA", "effect size", "confidence interval",
)


@dataclass(frozen=True)
class ReaderProfile:
    """Who is being taught. The only thing that varies between renders.

    The analysis is paid for once; this is what makes it worth re-rendering.
    Everything here changes wording, depth and framing — never which claims
    exist, which panels carry the argument, or what the evidence is. If a
    profile could change those, the profile would be doing analysis.
    """

    level: str = "phd"  # undergraduate | phd | expert
    plain_language: bool = True
    analogies: bool = True
    first_language: str = "English"
    #: Terms this reader has already been taught, across papers. Rule 4 applies
    #: at first use *for this reader*, so a returning expert is not re-taught.
    known_terms: frozenset[str] = frozenset()
    #: A hard idea becomes a skippable box instead of five sentences inline.
    prefers_boxes: bool = False

    def __post_init__(self) -> None:
        if self.level not in LEVELS:
            raise ValueError(f"level must be one of {LEVELS}, got {self.level!r}")

    @property
    def is_expert(self) -> bool:
        return self.level == "expert"

    @property
    def needs_plain_language(self) -> bool:
        return self.plain_language or self.level == "undergraduate"

    @property
    def second_language(self) -> bool:
        return self.first_language.strip().lower() != "english"

    def knows(self, term: str) -> bool:
        lowered = {t.strip().lower() for t in self.known_terms}
        return term.strip().lower() in lowered

    def cache_key(self) -> str:
        """Identity of a render, so the same profile is not paid for twice."""
        return "|".join(
            [
                self.level,
                f"plain={int(self.plain_language)}",
                f"analogies={int(self.analogies)}",
                f"lang={self.first_language.strip().lower()}",
                f"boxes={int(self.prefers_boxes)}",
                f"known={','.join(sorted(t.lower() for t in self.known_terms))}",
            ]
        )

    def describe(self) -> str:
        """The profile as the prompt and the document header state it."""
        bits = {
            "undergraduate": "an undergraduate reading one of their first papers",
            "phd": "a PhD student in biology who is not a specialist in this subfield",
            "expert": "a senior researcher with 15+ years in the field",
        }[self.level]
        extra = []
        if self.needs_plain_language:
            extra.append("plain language")
        if self.analogies:
            extra.append("analogies allowed")
        else:
            extra.append("no analogies")
        if self.second_language:
            extra.append(f"first language {self.first_language}: short sentences, no idiom")
        if self.prefers_boxes:
            extra.append("hard ideas in skippable boxes")
        return f"{bits}. {', '.join(extra)}."


#: Profiles the product ships with, so a reader picks rather than configures.
PRESETS: dict[str, ReaderProfile] = {
    "undergraduate": ReaderProfile(level="undergraduate", plain_language=True, analogies=True),
    "phd": ReaderProfile(level="phd", plain_language=True, analogies=True),
    "expert": ReaderProfile(level="expert", plain_language=False, analogies=False),
}


# --- what a teaching pass produces -------------------------------------------

@dataclass
class Callout:
    """One numbered ①②③ mark keyed to the prose.

    ``instruction`` is the load-bearing field and the reason this is not a
    caption: it must tell the reader how to look. ``teaches_looking`` is set by
    ``check_step`` and is what the quality gate reads.
    """

    number: int
    panel_label: str
    instruction: str
    evidence: Evidence = Evidence.CAPTION
    span_ids: list[str] = field(default_factory=list)
    approximate: bool = False
    teaches_looking: bool = True

    @property
    def marker(self) -> str:
        return circled(self.number)


@dataclass
class Step:
    """One walkthrough step, in the 11-part format."""

    number: int
    total: int
    claim_id: str = ""
    question: str = ""
    why_it_follows: str = ""
    missing_material: list[str] = field(default_factory=list)   # part 1
    where_you_are: list[tuple[int, str]] = field(default_factory=list)  # part 2
    carrying_panels: list[str] = field(default_factory=list)    # rule 2
    supporting_panels: list[str] = field(default_factory=list)
    need_to_know: list[Term] = field(default_factory=list)      # part 4
    design: str = ""                                            # part 5
    design_diagram: str = ""
    figure_image: Optional[str] = None                          # part 6
    figure_label: Optional[str] = None
    callouts: list[Callout] = field(default_factory=list)
    panel_prose: list[tuple[str, str]] = field(default_factory=list)
    shows: list[str] = field(default_factory=list)              # part 7
    n_description: str = ""
    statistics: str = ""
    questions_for_reader: list[str] = field(default_factory=list)  # rule 5
    caveats: list[Caveat] = field(default_factory=list)
    extraction_gaps: list[Caveat] = field(default_factory=list)  # rule 6 footer
    supplements: list[dict[str, str]] = field(default_factory=list)  # part 8
    one_sentence: str = ""                                      # part 9
    next_hook: str = ""
    coverage: list[tuple[str, str]] = field(default_factory=list)  # part 10
    statements: list[Statement] = field(default_factory=list)   # part 11
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


@dataclass
class Walkthrough:
    """A whole paper, taught to one reader."""

    paper_id: str = ""
    title: str = ""
    citation: str = ""
    profile: ReaderProfile = field(default_factory=ReaderProfile)
    rebuild_note: str = ""
    triage: dict[str, str] = field(default_factory=dict)
    prerequisites: list[Term] = field(default_factory=list)
    steps: list[Step] = field(default_factory=list)
    coverage: list[tuple[str, str]] = field(default_factory=list)
    statements: list[Statement] = field(default_factory=list)
    extraction_gaps: list[Caveat] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems and all(s.ok for s in self.steps)

    def quality_report(self) -> str:
        if self.ok:
            return f"{len(self.steps)} steps, all reader-testing rules satisfied"
        lines = [f"{len(self.steps)} steps, {len(self.all_problems())} problems"]
        lines.extend(f"  {p}" for p in self.all_problems())
        return "\n".join(lines)

    def all_problems(self) -> list[str]:
        out = list(self.problems)
        for step in self.steps:
            out.extend(f"step {step.number}: {p}" for p in step.problems)
        return out


# --- rule enforcement --------------------------------------------------------

CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"


def circled(n: int) -> str:
    """①②③… for a callout number; falls back to (n) past twenty."""
    return CIRCLED[n - 1] if 1 <= n <= len(CIRCLED) else f"({n})"


#: Rule 1. A callout earns its place only if it directs the eye. These are the
#: verbs and framings that do: they tell the reader where to look, what to
#: compare, what to ignore, or what they would otherwise wrongly conclude.
_LOOKING_CUES = re.compile(
    r"\b(look|looking|read|reading|compare|comparing|follow|following|trace|"
    r"tracing|ignore|ignoring|count|counting|scan|scanning|notice|note that|"
    r"start at|start with|move|work along|run your eye|focus on|check|"
    r"watch|don't (?:read|count|be)|do not (?:read|count)|rather than|"
    r"not the|instead of|left to right|bottom to top|top to bottom|"
    r"each (?:line|dot|point|bar|row|column|trace|panel) is|"
    r"one (?:line|dot|point|bar|row|column|trace) (?:is|per)|"
    r"would (?:otherwise )?(?:look|seem|read)|"
    r"this is not|that is not|is empty|is blank)\b",
    re.I,
)

#: Rule 1's negative test, mechanised. A callout that is only a value and a
#: unit still makes sense with the image deleted, so it is a caption.
_ONLY_A_VALUE = re.compile(
    r"^[^a-zA-Z]*(?:[A-Za-zΔ²]{0,12}\s*[=<>≈~]\s*)?[-+]?\d[\d.,]*\s*"
    r"(?:%|ms|s|mm|nl|kHz|Hz|mV|µm|um|n|SD|SEM)?\.?$"
)


def teaches_how_to_look(instruction: str) -> bool:
    """Rule 1: would this callout still make sense with the image deleted?

    If it would, it is a caption. We approximate the reader's test with two
    signals: it must contain a looking cue, and it must not be only a value.
    The check is deliberately conservative — it rejects bare numbers outright,
    because a bare number is exactly the failure that was measured.
    """
    text = instruction.strip()
    if not text:
        return False
    if _ONLY_A_VALUE.match(text):
        return False
    return bool(_LOOKING_CUES.search(text))


#: Rule 3. Verdicts a caveat may carry. "open" is allowed only when the step
#: says what would settle it, which ``check_step`` enforces.
VERDICTS = {"flaw", "not_a_flaw", "open"}

VERDICT_LABEL = {
    "flaw": "**Verdict: a flaw.**",
    "not_a_flaw": "**Verdict: not a flaw.**",
    "open": "**Verdict: open.**",
}

#: Rule 8. How a supplement's status is written. Anything not actually read
#: says so in the words a reader cannot mistake for a tick.
SUPPLEMENT_STATUS = {
    "read": "✅ read in full",
    "caption_only": "⚠ caption read, item not seen",
    "named": "⚠ **named, not read**",
    "not_retrieved": "⚠ not retrieved",
}


def supplement_status(item: Any) -> str:
    """Rule 8: never a tick for something we only listed.

    ``available`` on its own is not enough: holding a file is not reading it.
    Only an explicit ``read`` flag earns the tick.
    """
    status = getattr(item, "status", None)
    if status in SUPPLEMENT_STATUS:
        return status
    if getattr(item, "read", False):
        return "read"
    if getattr(item, "caption_read", False):
        return "caption_only"
    if getattr(item, "available", False):
        # Held but not read. The reviews are explicit that this is the
        # dangerous case: a false tick trained a reader to trust the ticks.
        return "named"
    return "named"


def _hard_term_ok(term: Term, profile: ReaderProfile) -> bool:
    """Rule 7: a hard idea gets five sentences and an example, or a box."""
    if not getattr(term, "hard", False):
        return bool(getattr(term, "definition", "").strip())
    definition = getattr(term, "definition", "") or ""
    example = getattr(term, "example", "") or ""
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", definition.strip()) if s.strip()]
    if profile.prefers_boxes:
        return bool(definition.strip()) and bool(example.strip())
    return len(sentences) >= 5 and bool(example.strip())


def undefined_terms(text: str, defined: Iterable[str], profile: ReaderProfile) -> list[str]:
    """Rule 4: terms used in the prose that were never defined for this reader.

    Checked against the list three readers actually produced, so the rule is
    measured rather than guessed at.
    """
    known = {d.strip().lower() for d in defined}
    out: list[str] = []
    for term in ALWAYS_DEFINE:
        lowered = term.lower()
        if lowered in known or profile.knows(term):
            continue
        pattern = re.compile(rf"(?<![\w-]){re.escape(term)}(?![\w-])", re.I)
        if pattern.search(text) and term not in out:
            out.append(term)
    return out


def check_step(step: Step, profile: ReaderProfile) -> list[str]:
    """Run every reader-testing rule against a finished step.

    This is the half of the enforcement that does not depend on the model
    having obeyed its instructions. ``write_step`` calls it, and the problems
    it returns are what stops a step shipping.
    """
    problems: list[str] = []

    # Rule 2: carrying panels named before the walk-through.
    walked = {c.panel_label for c in step.callouts} | {p for p, _ in step.panel_prose}
    if walked and not step.carrying_panels:
        problems.append(
            "rule 2: walks through panels without first saying which carry the argument"
        )
    unknown = [p for p in step.carrying_panels if walked and p not in walked]
    if unknown:
        problems.append(
            f"rule 2: names panel(s) {', '.join(unknown)} as carrying the argument "
            "but never walks through them"
        )

    # Rule 1: callouts teach how to look.
    for callout in step.callouts:
        callout.teaches_looking = teaches_how_to_look(callout.instruction)
        if not callout.teaches_looking:
            problems.append(
                f"rule 1: callout {callout.marker} on panel {callout.panel_label} "
                f"is a caption, not a callout: {callout.instruction[:60]!r}"
            )
        if callout.approximate and not _APPROX_MARK.search(callout.instruction):
            problems.append(
                f"rule 1/verify: callout {callout.marker} reads a value off the image "
                "but is not marked approximate"
            )

    # Rule 3: every caveat carries a verdict.
    for caveat in step.caveats:
        verdict = getattr(caveat, "verdict", "open")
        if verdict not in VERDICTS:
            problems.append(f"rule 3: caveat has no verdict: {caveat.text[:60]!r}")
        elif verdict == "open" and not (getattr(caveat, "reasoning", "") or "").strip():
            problems.append(
                "rule 3: caveat left open without saying what would settle it: "
                f"{caveat.text[:60]!r}"
            )

    # Rule 5: questions come before the caveats.
    if step.caveats and not step.questions_for_reader:
        problems.append("rule 5: caveats revealed without first asking the reader a question")

    # Rule 6: extraction shortfalls are not caveats.
    for caveat in step.caveats:
        if getattr(caveat, "is_extraction_gap", False):
            problems.append(
                "rule 6: an extraction shortfall is listed as a caveat about the "
                f"science: {caveat.text[:60]!r}"
            )

    # Rule 4: every term defined at first use.
    defined = [t.term for t in step.need_to_know]
    body = step.prose_for_term_check()
    missing = undefined_terms(body, defined, profile)
    if missing:
        problems.append(f"rule 4: terms used but never defined: {', '.join(missing)}")

    # Rule 7: hard ideas get room.
    for term in step.need_to_know:
        if not _hard_term_ok(term, profile):
            problems.append(
                f"rule 7: hard idea {term.term!r} is compressed; it needs five "
                "sentences and a concrete example, or a skippable box"
            )

    # Rule 8: no false ticks on supplementary material.
    for item in step.supplements:
        if item.get("status") not in SUPPLEMENT_STATUS:
            problems.append(f"rule 8: supplement {item.get('label', '?')} has no read status")

    # Part 11: a provenance row for every statement, which is the feature both
    # the PhD and the PI called the most valuable in the format.
    if step.statements:
        for statement in step.statements:
            if statement.evidence.is_from_paper and not statement.span_ids:
                problems.append(
                    f"provenance: {statement.text[:50]!r} is attributed to the "
                    f"{statement.evidence.value} but cites no span"
                )
    return problems


_APPROX_MARK = re.compile(r"(≈|~|about|around|approximately|roughly)", re.I)


def _prose_for_term_check(self: Step) -> str:
    """All reader-facing prose in a step, for the rule-4 sweep."""
    parts = [
        self.question,
        self.why_it_follows,
        self.design,
        self.n_description,
        self.statistics,
        self.one_sentence,
        self.next_hook,
        *(c.instruction for c in self.callouts),
        *(text for _, text in self.panel_prose),
        *self.shows,
        *(c.text for c in self.caveats),
        *self.questions_for_reader,
    ]
    return "\n".join(p for p in parts if p)


Step.prose_for_term_check = _prose_for_term_check  # type: ignore[attr-defined]


# --- prompts -----------------------------------------------------------------

#: The rules, stated to the model in the same words they were measured in.
#: Kept as one constant so the prompt and the checker cannot drift apart.
RULES_PROMPT = """\
These rules come from three readers who sat comprehension exams on earlier
drafts. They are measurements, not preferences. Each is also checked in code
after you answer, and a step that fails is rejected rather than softened.

1. CALLOUTS TEACH HOW TO LOOK. A callout directs the eye: where to start, what
   to compare, what to ignore, what one line or dot represents, or what the
   reader would otherwise wrongly conclude. "Read the lines, not the dots"
   changed what a reader could see. "R2 = 0.15" did not. Test every callout:
   if it still makes sense with the image deleted, it is a caption. Rewrite it.
2. SAY WHICH PANELS CARRY THE ARGUMENT FIRST. Before walking through the
   panels, name the two or three that decide the claim and say the rest
   support them, so the reader spends attention correctly.
3. EVERY CAVEAT GETS A VERDICT: a flaw, or not a flaw. A half-raised caveat is
   worse than none: one reader spent a whole walkthrough suspicious of a panel
   that was fine, because a doubt was raised and never resolved. If you cannot
   settle it, say so AND say what would settle it.
4. DEFINE EVERY TERM AT FIRST USE. Readers named these as undefined: SEM,
   two-tailed, overshoot, epoch, efficacy, excitatory, cross-validated. If you
   use a term of this kind, define it where it first appears.
5. ASK THE READER A QUESTION BEFORE THE CAVEATS. One reader felt fine while
   reading and found her gaps only when forced to articulate them. Open the
   "what this doesn't show" section with 2-3 questions a supervisor would ask.
6. SEPARATE TWO KINDS OF WARNING. "This limits what you can conclude" is a
   caveat about the science. "We could not fetch this file" is our shortfall
   and belongs in a footer. Never mix them.
7. A HARD IDEA GETS FIVE SENTENCES AND A CONCRETE EXAMPLE, or a clearly
   skippable box. Never three dense lines.
8. SUPPLEMENTARY MATERIAL IS "named, not read" UNLESS IT WAS ACTUALLY READ. A
   false tick nearly sent a reader into a seminar believing a central claim had
   been verified for her. Holding a file is not reading it.

Provenance, above all: every statement carries where it came from - caption,
the paper's text, Methods, read from the figure image, supplementary material,
background knowledge, or our assessment. Values read off a plot are marked
approximate. Two reviewers called this table the most valuable thing in the
format, because it is how they caught real errors. Never invent a number, and
never state something the analysis does not contain.
"""


def system_prompt(profile: ReaderProfile) -> str:
    """The teaching voice, adapted to the reader. The rules never vary."""
    lines = [
        "You are teaching a scientific paper to one reader, the way a senior "
        "researcher with 20+ years of experience would teach it at a bench.",
        "You are not summarising. You teach the whole step, figure panels "
        "included, so the reader understands it without reading the paper.",
        "",
        f"YOUR READER: {profile.describe()}",
    ]
    if profile.level == "undergraduate":
        lines.append(
            "They may be reading one of their first papers. Assume no lab "
            "experience. Explain why a control exists, not only that it does."
        )
    elif profile.level == "phd":
        lines.append(
            "They know how experiments work but not this subfield. Skip general "
            "research literacy; explain the subfield's methods and conventions."
        )
    else:
        lines.append(
            "They are an expert. Do not explain standard methods or basic "
            "statistics. Spend the space on design choices, the n hierarchy, "
            "confounds and what a reviewer would ask. Be concise and technical."
        )
    if profile.needs_plain_language:
        lines.append("Use plain language. Short sentences. No unexplained jargon.")
    if profile.analogies:
        lines.append(
            "Analogies are welcome where they carry real structure, and must be "
            "labelled as analogies, never as the paper's own account."
        )
    else:
        lines.append("No analogies. Say the thing directly.")
    if profile.second_language:
        lines.append(
            f"Their first language is {profile.first_language}. Avoid idiom, "
            "phrasal verbs and long subordinate clauses. Keep terms in English "
            "and define them."
        )
    if profile.prefers_boxes:
        lines.append("Put hard ideas in clearly marked, skippable boxes.")
    lines += ["", RULES_PROMPT, "", "Answer with JSON only. No prose outside the JSON."]
    return "\n".join(lines)


_STEP_SCHEMA = """\
{
  "why_it_follows": "one or two sentences: why this question follows from the previous step",
  "carrying_panels": ["panel labels that decide the claim"],
  "supporting_panels": ["the rest"],
  "need_to_know": [{"term": "...", "definition": "...", "hard": false, "example": ""}],
  "design": "what they did, and the design choices that matter",
  "callouts": [{"panel": "c", "instruction": "how to look at this panel"}],
  "panel_prose": [{"panel": "c", "text": "the panel taught"}],
  "shows": ["what this step establishes"],
  "questions_for_reader": ["2-3 questions, asked BEFORE the caveats"],
  "one_sentence": "the step in one sentence",
  "next_hook": "one line leading into the next step"
}"""


def build_step_prompt(
    claim: Claim,
    panel_readings: Sequence[PanelReading],
    plan: Any,
    profile: ReaderProfile,
) -> str:
    """Everything the model may use for one step, and nothing else.

    The analysis is quoted verbatim into the prompt, so the model composes
    rather than recalls. ``plan`` is accepted for the signature the pipeline
    expects; only its coverage facts are used, never the paper.
    """
    carrying = [p.panel_label for p in panel_readings if p.carries_argument]
    lines = [
        f"STEP {claim.id or ''}: {claim.question}".strip(),
        f"THE CLAIM: {claim.claim}",
        "",
        "PANELS, as the analysis read them. Use only what is here.",
    ]
    for reading in panel_readings:
        mark = " [CARRIES THE ARGUMENT]" if reading.carries_argument else ""
        duplicate = (
            f" [SAME DATA AS PANEL {reading.duplicate_of}: tell the reader not to "
            "double-count]"
            if reading.duplicate_of
            else ""
        )
        lines.append(
            f"- Panel {reading.panel_label}{mark}{duplicate}: {reading.what_it_shows}"
        )
        if reading.how_to_read_it:
            lines.append(f"    how to read it: {reading.how_to_read_it}")
        if reading.values:
            lines.append(f"    values: {'; '.join(reading.values)}")
        lines.append(f"    source: {label_for(reading.read_from)}")
        if reading.unreadable:
            lines.append(f"    could not be read: {reading.unreadable}")
    if carrying:
        lines.append("")
        lines.append(
            f"Rule 2: panels {', '.join(carrying)} carry the argument. Say so before "
            "walking through the panels."
        )
    if claim.design:
        lines += ["", f"DESIGN, from the analysis: {claim.design}"]
    if claim.statistics:
        lines.append(f"STATISTICS: {claim.statistics}")
    if claim.n_description:
        lines.append(f"N: {claim.n_description}")
    if claim.terms:
        lines += ["", "TERMS THIS STEP ASSUMES (rule 4 applies to each):"]
        for term in claim.terms:
            if profile.knows(term.term):
                lines.append(f"- {term.term}: this reader already knows it; do not re-teach")
            else:
                hard = " [HARD IDEA: rule 7 applies]" if getattr(term, "hard", False) else ""
                lines.append(f"- {term.term}{hard}: {term.definition}")
    if claim.caveats:
        lines += ["", "CAVEATS, each already carrying a verdict (rule 3):"]
        for caveat in claim.caveats:
            if getattr(caveat, "is_extraction_gap", False):
                continue
            lines.append(
                f"- [{getattr(caveat, 'verdict', 'open')}] {caveat.text}"
                + (f" ({caveat.reasoning})" if getattr(caveat, "reasoning", "") else "")
            )
    lines += [
        "",
        "Write this step. Return JSON of exactly this shape:",
        _STEP_SCHEMA,
    ]
    return "\n".join(lines)


def _parse_json(text: str) -> dict[str, Any]:
    """Read the model's JSON, tolerating a fenced block around it."""
    stripped = text.strip()
    fence = re.search(r"```(?:json)?\s*(.+?)```", stripped, re.S)
    if fence:
        stripped = fence.group(1).strip()
    try:
        value = json.loads(stripped)
    except json.JSONDecodeError:
        start, end = stripped.find("{"), stripped.rfind("}")
        if start < 0 or end <= start:
            return {}
        try:
            value = json.loads(stripped[start : end + 1])
        except json.JSONDecodeError:
            return {}
    return value if isinstance(value, dict) else {}


# --- writing one step --------------------------------------------------------

def _assert_analysis_only(*sources: Any) -> None:
    """Refuse to teach from anything but the analysis.

    The cheap-re-render rule is only real if it cannot be broken by accident,
    and the obvious accident is a Paper reaching this module. If one does, the
    teaching layer has started re-reading the paper per profile.
    """
    for source in sources:
        if source is None:
            continue
        if type(source).__name__ == "Paper" or hasattr(source, "sections"):
            raise TypeError(
                "teaching must depend only on the analysis: a Paper reached the "
                "teaching layer, which would make every reader profile a re-read"
            )


def write_step(
    claim: Claim,
    panel_readings: Sequence[PanelReading],
    plan: Any,
    client: ModelClient,
    profile: ReaderProfile,
    *,
    number: int = 1,
    total: int = 1,
    step_titles: Sequence[tuple[int, str]] = (),
    missing_material: Sequence[str] = (),
) -> Step:
    """Write one walkthrough step, in the 11-part format.

    The model composes parts 3-9 from the analysis. Parts 1, 2, 10 and 11 -
    the missing-material warning, the position in the argument, the coverage
    table and the provenance table - are assembled here from the analysis
    rather than generated, because they are exactly the parts a model should
    never be free to invent. The reviews showed a false tick is the most
    dangerous thing in the document.

    Returns the step with ``problems`` filled in by ``check_step``. A failing
    step is returned, not raised: the caller decides whether to re-render,
    and the problems are the feedback for doing so.
    """
    _assert_analysis_only(plan)

    readings = list(panel_readings)
    prompt = build_step_prompt(claim, readings, plan, profile)
    raw = client.complete(prompt, system=system_prompt(profile), max_tokens=3000)
    data = _parse_json(raw)

    step = Step(
        number=number,
        total=total,
        claim_id=claim.id,
        question=claim.question,
        why_it_follows=str(data.get("why_it_follows") or claim.follows_from or ""),
        missing_material=list(missing_material),
        where_you_are=list(step_titles),
        design=str(data.get("design") or claim.design or ""),
        design_diagram=claim.design_diagram,
        figure_label=claim.figure_label,
        figure_image=claim.figure_image,
        n_description=claim.n_description,
        statistics=claim.statistics,
        one_sentence=str(data.get("one_sentence") or claim.one_sentence or ""),
        next_hook=str(data.get("next_hook") or ""),
    )

    # Rule 2. The analysis decides which panels carry the argument; the model
    # may only phrase it. Letting the model choose would move judgement into
    # the cheap layer, where it is re-rolled for every reader.
    analysis_carrying = [r.panel_label for r in readings if r.carries_argument]
    step.carrying_panels = analysis_carrying or [
        str(p) for p in (data.get("carrying_panels") or [])
    ]
    step.supporting_panels = [
        r.panel_label for r in readings if r.panel_label not in step.carrying_panels
    ]

    # Part 4, with rule 4 and rule 7. Terms the reader already knows are
    # dropped: "first use" is per reader, which is what the profile is for.
    model_terms = {
        str(t.get("term", "")).strip().lower(): t
        for t in (data.get("need_to_know") or [])
        if isinstance(t, dict)
    }
    for term in claim.terms:
        if profile.knows(term.term):
            continue
        written = model_terms.get(term.term.strip().lower())
        if written:
            term = replace(
                term,
                definition=str(written.get("definition") or term.definition),
                example=str(written.get("example") or getattr(term, "example", "")),
            )
        step.need_to_know.append(term)

    # Part 6. Callouts are numbered here so the markers and the prose cannot
    # disagree, and each is bound to the panel reading it rests on.
    by_panel = {r.panel_label: r for r in readings}
    for raw_callout in data.get("callouts") or []:
        if not isinstance(raw_callout, dict):
            continue
        panel = str(raw_callout.get("panel", "")).strip()
        instruction = str(raw_callout.get("instruction", "")).strip()
        if not instruction:
            continue
        reading = by_panel.get(panel)
        step.callouts.append(
            Callout(
                number=len(step.callouts) + 1,
                panel_label=panel,
                instruction=instruction,
                evidence=reading.read_from if reading else Evidence.CAPTION,
                span_ids=list(reading.span_ids) if reading else [],
                approximate=bool(reading.approximate) if reading else False,
            )
        )

    for entry in data.get("panel_prose") or []:
        if isinstance(entry, dict) and entry.get("text"):
            step.panel_prose.append((str(entry.get("panel", "")), str(entry["text"])))

    # Panels that show the same data twice, so the reader does not double-count.
    for reading in readings:
        if reading.duplicate_of:
            step.shows.append(
                f"Panels {reading.panel_label} and {reading.duplicate_of} are the same "
                "measurements shown twice. Don't double-count them as two results."
            )

    step.shows.extend(str(s) for s in (data.get("shows") or []) if str(s).strip())
    step.shows.extend(s for s in claim.shows if s not in step.shows)

    # Rule 5: questions precede the caveats, so they are collected first and
    # rendered first. A step with caveats and no questions fails check_step.
    step.questions_for_reader = [
        str(q) for q in (data.get("questions_for_reader") or []) if str(q).strip()
    ]

    # Rule 6: the split is made here, from the analysis's own flag, so a
    # shortfall of ours can never be presented as a limit of the science.
    for caveat in claim.caveats:
        if getattr(caveat, "is_extraction_gap", False):
            step.extraction_gaps.append(caveat)
        else:
            step.caveats.append(caveat)

    # Part 8, with rule 8.
    for item in claim.supplements:
        step.supplements.append(
            {
                "label": getattr(item, "label", str(item)),
                "contributes": getattr(item, "description", "")
                or getattr(item, "contributes", ""),
                "status": supplement_status(item),
            }
        )

    step.coverage = _step_coverage(step, readings)
    step.statements = _step_statements(step, claim, readings)
    step.problems = check_step(step, profile)
    return step


def _step_coverage(step: Step, readings: Sequence[PanelReading]) -> list[tuple[str, str]]:
    """Part 10. Assembled from facts, never written by the model."""
    rows: list[tuple[str, str]] = []
    explained = [r for r in readings if not r.unreadable]
    if readings:
        label = f"{step.figure_label} panels" if step.figure_label else "Panels"
        rows.append((label, f"✅ {len(explained)} of {len(readings)} explained"))
    for reading in readings:
        if reading.unreadable:
            rows.append((f"Panel {reading.panel_label}", f"⚠ {reading.unreadable}"))
    for item in step.supplements:
        rows.append((item["label"], SUPPLEMENT_STATUS[item["status"]]))
    for gap in step.extraction_gaps:
        rows.append((gap.text, "⚠ our extraction fell short; see the footer"))
    return rows


def _step_statements(
    step: Step, claim: Claim, readings: Sequence[PanelReading]
) -> list[Statement]:
    """Part 11. One provenance row per claim the step makes.

    Both the PhD and the PI reviewer called this the single most valuable
    feature: it is how the panel-J error was caught. The row for an image read
    must say so, because that label is what made a reviewer go and check.
    """
    out: list[Statement] = []
    if claim.claim:
        out.append(
            Statement(
                text=claim.claim,
                evidence=Evidence.BODY if claim.span_ids else Evidence.ASSESSMENT,
                span_ids=list(claim.span_ids),
            )
        )
    for reading in readings:
        if not reading.what_it_shows:
            continue
        out.append(
            Statement(
                text=f"Panel {reading.panel_label}: {reading.what_it_shows}",
                evidence=reading.read_from,
                span_ids=list(reading.span_ids),
                approximate=reading.approximate,
            )
        )
    for callout in step.callouts:
        out.append(
            Statement(
                text=f"{callout.marker} {callout.instruction}",
                evidence=callout.evidence,
                span_ids=list(callout.span_ids),
                approximate=callout.approximate,
            )
        )
    for term in step.need_to_know:
        out.append(
            Statement(
                text=f"{term.term}: {term.definition}",
                evidence=Evidence.BACKGROUND,
            )
        )
    for caveat in step.caveats:
        out.append(
            Statement(
                text=caveat.text,
                evidence=Evidence.ASSESSMENT
                if not getattr(caveat, "span_ids", None)
                else Evidence.BODY,
                span_ids=list(getattr(caveat, "span_ids", []) or []),
            )
        )
    return out


# --- writing the whole thing -------------------------------------------------

def write_walkthrough(
    plan: Any,
    analysis: PaperAnalysis,
    client: ModelClient,
    profile: ReaderProfile,
) -> Walkthrough:
    """Teach a whole paper to one reader: triage, prerequisites, steps, tables.

    This is the per-profile render. It reads ``analysis`` and nothing else, so
    a second reader costs one more pass over structure that is already paid
    for. ``plan`` is accepted because the pipeline hands it over, and is used
    only for coverage facts the analysis did not carry.
    """
    _assert_analysis_only(plan)

    walkthrough = Walkthrough(
        paper_id=analysis.paper_id,
        title=analysis.title,
        citation=analysis.citation,
        profile=profile,
        triage=dict(analysis.triage),
    )

    # Part 1, hoisted to the top of the document as well as each step: a
    # missing-material warning is shown first, never buried. The reviews were
    # blunt that a correction living in a third file is a governance failure.
    missing = [str(w) for w in analysis.warnings]
    missing += [
        getattr(g, "detail", str(g))
        for g in analysis.gaps
        if getattr(g, "kind", "") in {"missing_narrative", "restricted_rights"}
    ]
    if plan is not None:
        missing += [str(w) for w in getattr(plan, "warnings", []) if str(w) not in missing]

    # Rule 4 across the document: a prerequisite taught up front counts as the
    # first use, so steps do not repeat it.
    taught: set[str] = set()
    for term in analysis.prerequisites:
        if profile.knows(term.term):
            continue
        walkthrough.prerequisites.append(term)
        taught.add(term.term.strip().lower())

    step_titles = [(i + 1, c.question) for i, c in enumerate(analysis.claims)]
    readings_by_claim = _readings_by_claim(analysis)

    render_profile = (
        profile
        if not taught
        else replace(profile, known_terms=frozenset(set(profile.known_terms) | taught))
    )

    for index, claim in enumerate(analysis.claims, start=1):
        step = write_step(
            claim,
            readings_by_claim.get(claim.id, []),
            plan,
            client,
            render_profile,
            number=index,
            total=len(analysis.claims),
            step_titles=step_titles,
            missing_material=missing if index == 1 else [],
        )
        walkthrough.steps.append(step)
        # Terms stay taught for the rest of the document.
        newly = {t.term.strip().lower() for t in step.need_to_know}
        if newly - set(render_profile.known_terms):
            render_profile = replace(
                render_profile,
                known_terms=frozenset(set(render_profile.known_terms) | newly),
            )

    walkthrough.coverage = _document_coverage(analysis, walkthrough)
    walkthrough.statements = [s for step in walkthrough.steps for s in step.statements]
    walkthrough.extraction_gaps = [g for step in walkthrough.steps for g in step.extraction_gaps]

    if not analysis.may_display_figures:
        walkthrough.problems.append(
            "figures may not be shown under this licence; the walkthrough "
            "teaches from the reader's own copy"
        )
    if not walkthrough.steps:
        walkthrough.problems.append("the analysis contains no claims to teach")
    return walkthrough


def _readings_by_claim(analysis: PaperAnalysis) -> dict[str, list[PanelReading]]:
    """Group panel readings by the claim that uses them."""
    by_label = {
        (r.figure_label, r.panel_label): r for r in analysis.panel_readings
    }
    by_panel_only = {r.panel_label: r for r in analysis.panel_readings}
    out: dict[str, list[PanelReading]] = {}
    for claim in analysis.claims:
        readings: list[PanelReading] = []
        for label in claim.panels:
            reading = by_label.get((claim.figure_label, label)) or by_panel_only.get(label)
            if reading is not None:
                readings.append(reading)
        out[claim.id] = readings
    return out


def _document_coverage(
    analysis: PaperAnalysis, walkthrough: Walkthrough
) -> list[tuple[str, str]]:
    """The whole-paper coverage map: every panel accounted for, or marked ⚠."""
    rows: list[tuple[str, str]] = []
    total = len(analysis.panel_readings)
    taught = {
        c.panel_label
        for step in walkthrough.steps
        for c in step.callouts
    } | {
        panel
        for step in walkthrough.steps
        for panel, _ in step.panel_prose
    }
    covered = sum(1 for r in analysis.panel_readings if r.panel_label in taught)
    if total:
        mark = "✅" if covered == total else "⚠"
        rows.append(("Panels explained", f"{mark} {covered} of {total}"))
    for key, value in (analysis.coverage or {}).items():
        rows.append((key.replace("_", " "), str(value)))
    for item in analysis.supplements:
        rows.append(
            (getattr(item, "label", str(item)), SUPPLEMENT_STATUS[supplement_status(item)])
        )
    for gap in analysis.gaps:
        rows.append((getattr(gap, "kind", "gap").replace("_", " "), f"⚠ {getattr(gap, 'detail', gap)}"))
    return rows


# --- markdown ----------------------------------------------------------------

def _table(headers: Sequence[str], rows: Iterable[Sequence[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(cell).replace("|", "\\|") for cell in row) + " |")
    return "\n".join(out)


def render_step(step: Step) -> str:
    """One step as Markdown, in the 11 parts and in that order."""
    out: list[str] = []

    # 1. Missing material, first and never buried.
    for warning in step.missing_material:
        out.append(f"> ⚠ **Before you read on.** {warning}\n")

    out.append(f"## Step {step.number} of {step.total} — {step.question}\n")

    # 2. Where you are in the argument.
    if step.where_you_are:
        rows = []
        for number, title in step.where_you_are:
            if number == step.number:
                rows.append((f"**{number}**", f"**{title}**", "**you are here**"))
            else:
                rows.append((str(number), title, "done" if number < step.number else ""))
        out.append("### Where you are in the argument\n")
        out.append(_table(("Step", "Question", "Status"), rows) + "\n")

    # 3. The question, and why it follows.
    if step.why_it_follows:
        out.append(f"**The question this step answers.** {step.why_it_follows}\n")

    # Rule 2: which panels carry the argument, before walking through them.
    if step.carrying_panels:
        carrying = ", ".join(step.carrying_panels)
        line = (
            f"**Panel{'s' if len(step.carrying_panels) > 1 else ''} {carrying} "
            f"carr{'y' if len(step.carrying_panels) > 1 else 'ies'} this step.**"
        )
        if step.supporting_panels:
            many = len(step.supporting_panels) > 1
            them = "them" if len(step.carrying_panels) > 1 else "it"
            line += (
                f" Panel{'s' if many else ''} {', '.join(step.supporting_panels)} "
                f"support{'' if many else 's'} {them}. "
                "Spend your attention accordingly."
            )
        out.append(line + "\n")

    # 4. What you need to know first.
    if step.need_to_know:
        out.append("### What you need to know first\n")
        for index, term in enumerate(step.need_to_know, start=1):
            if getattr(term, "hard", False):
                out.append(
                    f"<details>\n<summary><strong>{index}. {term.term}</strong> "
                    "— the hard idea in this step, safe to skip if you know it"
                    f"</summary>\n\n{term.definition}\n"
                )
                if getattr(term, "example", ""):
                    out.append(f"\n*Concretely:* {term.example}\n")
                out.append("</details>\n")
            else:
                out.append(f"**{index}. {term.term}.** {term.definition}\n")

    # 5. What they did.
    if step.design or step.design_diagram:
        out.append("### What they did\n")
        if step.design:
            out.append(step.design + "\n")
        if step.design_diagram:
            out.append("```\n" + step.design_diagram.strip("\n") + "\n```\n")

    # 6. The figure, taught.
    if step.figure_image or step.callouts or step.panel_prose:
        out.append("### The figure, taught\n")
        if step.figure_image:
            label = step.figure_label or "Figure"
            out.append(f"![{label}]({step.figure_image})\n")
            out.append(f"*{label} from the paper.*\n")
        by_panel: dict[str, list[Callout]] = {}
        for callout in step.callouts:
            by_panel.setdefault(callout.panel_label, []).append(callout)
        seen: set[str] = set()
        for panel, text in step.panel_prose:
            out.append(f"#### Panel {panel}\n" if panel else "")
            out.append(text + "\n")
            for callout in by_panel.get(panel, []):
                out.append(f"- {callout.marker} {callout.instruction}\n")
            seen.add(panel)
        for panel, callouts in by_panel.items():
            if panel in seen:
                continue
            out.append(f"#### Panel {panel}\n")
            for callout in callouts:
                out.append(f"- {callout.marker} {callout.instruction}\n")

    # 7. What this shows, and what it doesn't.
    out.append("### What this step shows, and what it doesn't\n")
    if step.questions_for_reader:
        # Rule 5: the questions come first, before anything is revealed.
        out.append(
            "**Before reading on, try answering these yourself.** They are the "
            "questions a supervisor would ask.\n"
        )
        for index, question in enumerate(step.questions_for_reader, start=1):
            out.append(f"{index}. {question}\n")
    if step.shows:
        out.append("\n<details>\n<summary>What the paper shows</summary>\n")
        for item in step.shows:
            out.append(f"\n- {item}")
        if step.n_description:
            out.append(f"\n\n**Numbers:** {step.n_description}")
        if step.statistics:
            out.append(f"\n\n**Statistics:** {step.statistics}")
        out.append("\n</details>\n")
    if step.caveats:
        out.append("\n<details>\n<summary>What it doesn't show — the caveats</summary>\n")
        for index, caveat in enumerate(step.caveats, start=1):
            verdict = VERDICT_LABEL.get(getattr(caveat, "verdict", "open"), VERDICT_LABEL["open"])
            reasoning = getattr(caveat, "reasoning", "")
            # Rule 3: the verdict is attached to the caveat, not left implied.
            line = f"\n{index}. {caveat.text} {verdict}"
            if reasoning:
                line += f" {reasoning}"
            out.append(line)
        out.append("\n</details>\n")

    # 8. Supplementary material this step depends on.
    if step.supplements:
        out.append("\n### Supplementary material this step depends on\n")
        out.append(
            _table(
                ("Item", "What it contributes", "Did we read it?"),
                [
                    (s["label"], s["contributes"], SUPPLEMENT_STATUS[s["status"]])
                    for s in step.supplements
                ],
            )
            + "\n"
        )

    # 9. In one sentence.
    if step.one_sentence:
        out.append("\n### In one sentence\n")
        out.append(step.one_sentence + "\n")
    if step.next_hook:
        out.append(f"**→ Next:** {step.next_hook}\n")

    # 10. Coverage.
    if step.coverage:
        out.append("\n### Coverage for this step\n")
        out.append(_table(("Item", "Status"), step.coverage) + "\n")

    # 11. A source for every claim.
    if step.statements:
        out.append("\n### Sources for every claim\n")
        out.append(render_provenance_table(step.statements) + "\n")

    # Rule 6: our shortfalls are a footer, kept away from the science.
    if step.extraction_gaps:
        out.append("\n---\n")
        out.append(
            "\n*Where our own extraction fell short — this is about the tool, "
            "not about the paper:*\n"
        )
        for gap in step.extraction_gaps:
            out.append(f"- {gap.text}\n")

    return "\n".join(out)


def render_provenance_table(statements: Sequence[Statement]) -> str:
    """Part 11, the feature two reviewers called the most valuable.

    "It is the thing that makes an AI reading tool auditable by a
    professional." Every row says where the claim came from, in words that
    cannot be mistaken — especially "read from the figure image", which is the
    label that made a reviewer go and check, and find a real error.
    """
    rows = []
    for statement in statements:
        source = label_for(statement.evidence)
        if statement.approximate:
            source += " (approximate)"
        if statement.evidence.needs_hedging:
            source = f"**{source}**"
        rows.append((statement.text.strip().replace("\n", " "), source))
    return _table(("Claim", "Source"), rows)


def render_walkthrough(walkthrough: Walkthrough) -> str:
    """The whole document, shaped like the gold standard."""
    out: list[str] = [f"# {walkthrough.title or walkthrough.paper_id}\n"]

    header = []
    if walkthrough.citation:
        header.append(f"**Paper:** {walkthrough.citation}")
    header.append(f"**Reader profile:** {walkthrough.profile.describe()}")
    out.append("> " + "\n>\n> ".join(header) + "\n")

    # Part 1 at document level: shown first, never buried in a third file.
    first_warnings = walkthrough.steps[0].missing_material if walkthrough.steps else []
    for warning in first_warnings:
        out.append(f"> ⚠ **Missing material.** {warning}\n")
    for problem in walkthrough.problems:
        out.append(f"> ⚠ {problem}\n")

    if walkthrough.triage:
        out.append("---\n\n## Triage\n")
        for key, value in walkthrough.triage.items():
            out.append(f"- **{key.replace('_', ' ').capitalize()}:** {value}")
        out.append("")

    if walkthrough.prerequisites:
        out.append("\n## What you need to know first\n")
        for index, term in enumerate(walkthrough.prerequisites, start=1):
            if getattr(term, "hard", False):
                out.append(
                    f"<details>\n<summary><strong>{index}. {term.term}</strong> "
                    f"— skip if you know it</summary>\n\n{term.definition}\n"
                )
                if getattr(term, "example", ""):
                    out.append(f"\n*Concretely:* {term.example}\n")
                out.append("</details>\n")
            else:
                out.append(f"**{index}. {term.term}.** {term.definition}\n")

    for step in walkthrough.steps:
        out.append("\n---\n")
        out.append(render_step(step))

    if walkthrough.coverage:
        out.append("\n---\n\n## Coverage for the whole paper\n")
        out.append(_table(("Item", "Status"), walkthrough.coverage) + "\n")

    if walkthrough.statements:
        out.append("\n## Sources for every claim\n")
        out.append(render_provenance_table(walkthrough.statements) + "\n")

    if walkthrough.extraction_gaps:
        out.append("\n---\n")
        out.append(
            "\n*Where our own extraction fell short — about the tool, not the "
            "paper:*\n"
        )
        for gap in walkthrough.extraction_gaps:
            out.append(f"- {gap.text}\n")

    return "\n".join(out)


def teach(
    plan: Any,
    analysis: PaperAnalysis,
    client: ModelClient,
    profile: Optional[ReaderProfile] = None,
) -> tuple[Walkthrough, str]:
    """The pipeline's ``teach(plan) -> Walkthrough`` step, plus its Markdown."""
    profile = profile or PRESETS["phd"]
    walkthrough = write_walkthrough(plan, analysis, client, profile)
    return walkthrough, render_walkthrough(walkthrough)


# --- adapter from the analysis module ----------------------------------------

def _field_text(value: Any) -> str:
    """A ``Field``'s value, or a plain string, or nothing.

    ``analysis.Field`` wraps every value with its provenance. That is right for
    analysis and wrong for prose, so the text is unwrapped here and the
    provenance is carried separately into the statements table.
    """
    if value is None:
        return ""
    if hasattr(value, "value"):
        return "" if getattr(value, "missing", False) else str(value.value)
    return str(value)


def _field_evidence(value: Any, default: Evidence = Evidence.CAPTION) -> Evidence:
    return getattr(value, "evidence", default) or default


def from_analysis(
    argument_map: Any,
    panel_readings: Sequence[Any],
    *,
    paper_id: str = "",
    title: str = "",
    citation: str = "",
    may_display_figures: bool = False,
    triage: Optional[dict[str, str]] = None,
    prerequisites: Sequence[Any] = (),
    supplements: Sequence[Any] = (),
    coverage: Optional[dict[str, Any]] = None,
    gaps: Sequence[Any] = (),
    warnings: Sequence[str] = (),
) -> PaperAnalysis:
    """Build the teaching view from ``analysis.ArgumentMap`` + ``PanelReading``.

    The analysis module models a reading as fields each carrying provenance;
    the teaching layer wants sentences plus one provenance label per sentence.
    This is the one place that translation happens, so when the analysis module
    settles, only this function moves.

    ``orphan_panels`` on the argument map become coverage holes, not silence:
    a panel no claim mentions is reported, never dropped.
    """
    readings: list[PanelReading] = []
    carrying: set[str] = set()
    for source in panel_readings:
        shows = getattr(source, "shows", None)
        values = [
            _field_text(v)
            for v in getattr(source, "values", [])
            if _field_text(v)
        ]
        axes = _field_text(getattr(source, "axes", None))
        evidence = _field_evidence(shows)
        readings.append(
            PanelReading(
                figure_label=getattr(source, "figure_label", None),
                panel_label=getattr(source, "panel_label", ""),
                what_it_shows=_field_text(shows),
                how_to_read_it=axes,
                values=values,
                carries_argument=getattr(source, "confidence", "low") == "high",
                span_ids=list(getattr(shows, "span_ids", []) or []),
                read_from=evidence,
                approximate=bool(getattr(shows, "approximate", False)),
                unreadable=getattr(source, "refusal_reason", "")
                if getattr(source, "refused", False)
                else "",
            )
        )
        if readings[-1].carries_argument:
            carrying.add(readings[-1].panel_label)

    claims: list[Claim] = []
    for source in getattr(argument_map, "claims", []):
        panels = [_panel_letter(ref) for ref in getattr(source, "panel_refs", [])]
        claims.append(
            Claim(
                id=getattr(source, "id", ""),
                question=getattr(source, "question", ""),
                claim=getattr(source, "statement", ""),
                panels=[p for p in panels if p],
                span_ids=list(getattr(source, "supporting_span_ids", []) or []),
                supplements=list(getattr(source, "supplements_needed", []) or []),
            )
        )

    document_coverage = dict(coverage or {})
    orphans = list(getattr(argument_map, "orphan_panels", []) or [])
    if orphans:
        document_coverage["panels covered by no claim"] = f"⚠ {', '.join(orphans)}"

    return PaperAnalysis(
        paper_id=paper_id or getattr(argument_map, "paper_id", ""),
        title=title,
        citation=citation,
        may_display_figures=may_display_figures,
        triage=dict(triage or {}),
        prerequisites=list(prerequisites),
        claims=claims,
        panel_readings=readings,
        supplements=list(supplements),
        coverage=document_coverage,
        gaps=list(gaps),
        warnings=list(warnings),
    )


def _panel_letter(ref: str) -> str:
    """"Fig. 2c" -> "c". Returns "" for a reference with no panel letter."""
    match = re.search(r"(?:fig(?:ure)?s?\.?\s*)?[sS]?\d+\s*([A-Za-z](?:\d|[ivx]+)?)\s*$", str(ref))
    return match.group(1) if match else ""
