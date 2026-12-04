"""The two analysis passes: argument map, and panel reading.

``pipeline.prepare`` ends with a ``WalkthroughPlan``: a paper, checked, with
one ``PanelTask`` per panel carrying its caption fragment, the body sentences
that cite it, and the relevant Methods. This module is the first stage that
calls a model, and it produces *structure*, never prose:

    map_argument(plan, client)   -> ArgumentMap    (claims, and panels per claim)
    read_panel(task, client, …)  -> PanelReading   (one panel, field by field)

Prose comes later. Writing the teaching text is a separate pass, and keeping
it separate is what lets every sentence in the eventual walkthrough be traced
back to a field here, which carries an ``Evidence`` label and span ids.

Why these two passes, in this shape
-----------------------------------

**The argument map exists because steps are claims, not figures.** The
gold-standard step map is explicit: a 46-panel paper becomes 7 steps, and one
step naturally covers 8-12 panels. Grouping by figure would produce six
shapeless steps; grouping by claim produces "removing them abolishes
vocalisation, and nothing else", which is a thing a reader can hold.

**Panel reading is structured because the failures were structured.** The
reviews of the hand-written gold standards found a misread panel (three of
four bars missed), a claim sourced to Methods we did not hold, and values read
off bar heights presented as if measured. Each has a field here, and each
field carries its own evidence label, so the verifier can act on it one
statement at a time rather than on a paragraph.

Three constraints are enforced in the prompts below, and each is a measured
failure rather than a style preference:

1. **A panel is never read from its image alone.** Models attach results to
   the wrong panel between 8% and 57% of the time when given only pixels. The
   caption fragment, the body sentences and the Methods excerpt are the fix,
   so ``read_panel`` refuses a task that has neither caption nor body text.
2. **Numbers come from text, tables or source data only.** A value taken off a
   plot is marked ``~`` and labelled ``Evidence.IMAGE`` with
   ``approximate=True``, which is exactly what ``verify.verify`` checks.
3. **The reading states what n counts.** "n = 21" means something very
   different for sessions than for mice, and conflating them is
   pseudoreplication. Detecting it is a committed USP, so ``n_counts`` is a
   required field and ``PanelReading.pseudoreplication_risk`` reads it.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Iterable, Optional, Protocol, Sequence, runtime_checkable

from .model import Paper, SectionKind
from .pipeline import PanelTask, WalkthroughPlan
from .verify import Evidence, Statement, VerificationResult, verify

# --- the model interface -----------------------------------------------------
#
# ``src/reteach/llm.py`` owns the real client. We import it when it exists and
# fall back to a structurally identical Protocol when it does not, so this
# module is testable on its own and does not break if llm.py is absent.
#
# The real client takes ``task``, ``schema`` and ``Image`` objects; a minimal
# fake in a test does not have to. :func:`_ask` reconciles the two, so a test
# client stays three lines long and the real one is still called correctly.

_HAVE_LLM = True
try:  # pragma: no cover - the fallback path only runs without llm.py
    from .llm import Image, ModelClient, Task  # type: ignore[attr-defined]
except Exception:  # noqa: BLE001 - ImportError, or llm.py absent
    _HAVE_LLM = False
    Image = None  # type: ignore[assignment]
    Task = None  # type: ignore[assignment]

    @runtime_checkable
    class ModelClient(Protocol):  # type: ignore[no-redef]
        """The slice of the client this module uses.

        A text completion and a JSON variant. Everything else the real client
        offers (routing, caching, a cost ledger) is its own business.
        """

        def complete(
            self,
            prompt: str,
            images: Optional[Sequence[Any]] = None,
            system: Optional[str] = None,
        ) -> str: ...

        def complete_json(
            self,
            prompt: str,
            images: Optional[Sequence[Any]] = None,
            system: Optional[str] = None,
        ) -> Any: ...


#: Which job each call is, so the client can route and price it. llm.py puts
#: the argument map and hard panels on the strong tier and ordinary panel
#: reads on the mid tier; plain strings work when llm.py is absent.
_TASK_ARGUMENT_MAP: Any = Task.ARGUMENT_MAP if _HAVE_LLM else "argument_map"
_TASK_PANEL_READ: Any = Task.PANEL_READ if _HAVE_LLM else "panel_read"
_TASK_HARD_PANEL: Any = Task.HARD_PANEL if _HAVE_LLM else "hard_panel"


def _images_for(paths: Sequence[str], label: str) -> Optional[list[Any]]:
    """Turn figure paths into whatever the client accepts.

    The real client wants ``Image`` objects holding bytes, so a crop made in
    memory needs no temporary file. Without llm.py, paths are passed through.
    A file we cannot read is dropped rather than raised: a missing image
    degrades the reading to text-only, which is the safe direction.
    """
    out: list[Any] = []
    for path in paths:
        if _HAVE_LLM:
            try:
                out.append(Image.from_path(path, label=label))
            except OSError:
                continue
        else:
            out.append(path)
    return out or None


def _ask(
    client: ModelClient,
    prompt: str,
    *,
    system: str,
    schema: Any,
    task: str,
    images: Optional[Sequence[Any]] = None,
) -> Any:
    """Call ``complete_json``, tolerating a client with a narrower signature.

    The real client requires ``schema`` and takes ``task`` for routing and
    cost accounting. A test double need implement neither. Rather than make
    every caller care, we try the full call and fall back once on TypeError.
    """
    kwargs: dict[str, Any] = {"images": images, "system": system}
    try:
        return client.complete_json(prompt, schema=schema, task=task, **kwargs)
    except TypeError:
        return client.complete_json(prompt, **kwargs)


# =============================================================================
# Dataclasses
# =============================================================================


@dataclass
class Field:
    """One field of a reading, with where it came from.

    Every field is this shape, not a bare string, because the reviews showed
    the provenance table was the product's most valuable feature: two of three
    readers used it to catch real errors. A field with no label is a field the
    verifier cannot check and the reader cannot trust.
    """

    value: str
    evidence: Evidence = Evidence.CAPTION
    span_ids: list[str] = field(default_factory=list)
    quote: Optional[str] = None
    #: True for anything read off a plot rather than written down.
    approximate: bool = False
    #: Set when the paper does not say. The value then reads "not stated".
    missing: bool = False

    @property
    def stated(self) -> bool:
        return bool(self.value.strip()) and not self.missing

    def as_statement(self, prefix: str = "") -> Statement:
        """The verifier's view of this field."""
        return Statement(
            text=f"{prefix}{self.value}" if prefix else self.value,
            evidence=self.evidence,
            span_ids=list(self.span_ids),
            quote=self.quote,
            approximate=self.approximate,
        )


def not_stated(what: str = "", evidence: Evidence = Evidence.CAPTION) -> Field:
    """The field we show when the paper does not say.

    "Paper first, never assume": the absence of a fact is itself a fact we
    report, and it must never be filled in from general knowledge.
    """
    return Field(
        value=f"not stated in the paper{f' ({what})' if what else ''}",
        evidence=evidence,
        missing=True,
    )


@dataclass
class Claim:
    """One claim in the paper's argument: a step in the eventual walkthrough.

    ``panel_refs`` are "Fig. 2c"-style references, resolved against the plan by
    :func:`resolve_panels`. ``depends_on`` is the claim this one follows from,
    which is what gives the walkthrough its "why this comes next".
    """

    id: str
    #: The claim as a sentence a reader can hold, not a figure title.
    statement: str
    #: The question this step answers, in the reader's words.
    question: str = ""
    panel_refs: list[str] = field(default_factory=list)
    supporting_span_ids: list[str] = field(default_factory=list)
    #: Claim ids this one rests on. Usually the previous step.
    depends_on: list[str] = field(default_factory=list)
    #: Supplementary items the claim needs, e.g. "Extended Data Fig. 3".
    supplements_needed: list[str] = field(default_factory=list)
    #: necessity | sufficiency | correlation | mechanism | anatomy | background
    kind: str = "other"
    evidence: Evidence = Evidence.BODY

    @property
    def panel_count(self) -> int:
        return len(self.panel_refs)


@dataclass
class ArgumentMap:
    """The paper's argument as structure: what it claims, and on what.

    This is the object that turns 46 panels into 7 steps. It is deliberately
    not prose: the walkthrough writer consumes it, and so does the coverage
    check, which needs to know that every panel landed on some claim.
    """

    paper_id: str
    central_claim: str = ""
    central_claim_evidence: Evidence = Evidence.BODY
    central_claim_span_ids: list[str] = field(default_factory=list)
    claims: list[Claim] = field(default_factory=list)
    #: Panels mentioned by no claim. These are the coverage holes.
    orphan_panels: list[str] = field(default_factory=list)
    #: Panel refs the model invented, which match no panel in the plan.
    unknown_panel_refs: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def step_count(self) -> int:
        return len(self.claims)

    @property
    def covers_every_panel(self) -> bool:
        return not self.orphan_panels

    def claim_for(self, panel_ref: str) -> Optional[Claim]:
        key = _normalise_ref(panel_ref)
        for claim in self.claims:
            if key in {_normalise_ref(r) for r in claim.panel_refs}:
                return claim
        return None

    def summary(self) -> str:
        lines = [f"{self.paper_id}: {self.step_count} steps"]
        if self.central_claim:
            lines.append(f"  central claim: {self.central_claim[:80]}")
        for claim in self.claims:
            lines.append(
                f"  [{claim.id}] {claim.statement[:60]}"
                f"  ({claim.panel_count} panels, {claim.kind})"
            )
        if self.orphan_panels:
            lines.append(f"  UNCOVERED: {', '.join(self.orphan_panels)}")
        if self.unknown_panel_refs:
            lines.append(f"  invented refs dropped: {', '.join(self.unknown_panel_refs)}")
        return "\n".join(lines)


@dataclass
class PanelReading:
    """One panel, read field by field, every field sourced.

    The fields follow what the gold standard actually tells a reader about a
    panel: what it shows, what is plotted against what, what is being compared,
    how many of what, which test, which way the effect goes, and what the panel
    cannot settle.
    """

    figure_label: Optional[str]
    panel_label: str

    shows: Field = field(default_factory=lambda: not_stated())
    variable: Field = field(default_factory=lambda: not_stated())
    axes: Field = field(default_factory=lambda: not_stated())
    conditions: list[Field] = field(default_factory=list)
    n: Field = field(default_factory=lambda: not_stated())
    #: What one unit of n is: cells, animals, sessions, slices, fields of view.
    n_counts: Field = field(default_factory=lambda: not_stated())
    statistical_test: Field = field(default_factory=lambda: not_stated())
    direction: Field = field(default_factory=lambda: not_stated())
    values: list[Field] = field(default_factory=list)
    caveats: list[Field] = field(default_factory=list)
    #: low | medium | high, with a reason. Never a bare number.
    confidence: str = "low"
    confidence_reason: str = ""
    #: Set when the task had no caption and no body text, so we refused to read.
    refused: bool = False
    refusal_reason: str = ""

    # ---- derived checks ------------------------------------------------------

    @property
    def panel_ref(self) -> str:
        return f"{self.figure_label or 'Figure'}{self.panel_label}"

    @property
    def grounded(self) -> bool:
        """Did anything here come from the text, rather than only the image?

        A reading that is image-only is exactly the failure mode the research
        measured, so it is visible as a property rather than buried.
        """
        return any(
            f.evidence.is_from_paper and f.stated
            for f in self._all_fields()
        )

    @property
    def image_only_fields(self) -> list[str]:
        return [
            name
            for name, f in self._named_fields()
            if f.evidence is Evidence.IMAGE and f.stated
        ]

    @property
    def pseudoreplication_risk(self) -> Optional[str]:
        """A warning when n counts something below the animal.

        The gold standard's own stress test turned on this: panel E compares 7
        mice, panels G-I correlate 21 sessions from the same 7 mice. Saying
        which is stronger is a judgement a summary never makes.
        """
        if not self.n_counts.stated:
            return (
                "the panel does not say what n counts, so whether these are "
                "independent samples cannot be checked"
            )
        unit = self.n_counts.value.lower()
        # The subsample test comes first on purpose. "21 sessions from 7 mice"
        # names both units, and it is the dangerous case, not the safe one:
        # the hierarchy is exactly what the gold standard's stress test turned
        # on. Checking for "mice" first would clear it.
        if _SUBSAMPLE_UNITS.search(unit):
            return (
                f"n counts {self.n_counts.value.strip()}, which is below the "
                "animal: several can come from one subject, so these may not "
                "be independent samples"
            )
        if _SUBJECT_UNITS.search(unit):
            return None
        return None

    def statements(self) -> list[Statement]:
        """Every field as a verifiable statement, for ``verify.verify``."""
        out: list[Statement] = []
        for name, f in self._named_fields():
            if f.stated:
                out.append(f.as_statement())
        for f in self.conditions + self.values + self.caveats:
            if f.stated:
                out.append(f.as_statement())
        return out

    def _named_fields(self) -> list[tuple[str, Field]]:
        return [
            ("shows", self.shows),
            ("variable", self.variable),
            ("axes", self.axes),
            ("n", self.n),
            ("n_counts", self.n_counts),
            ("statistical_test", self.statistical_test),
            ("direction", self.direction),
        ]

    def _all_fields(self) -> list[Field]:
        return [f for _, f in self._named_fields()] + self.conditions + self.values + self.caveats

    def missing_fields(self) -> list[str]:
        """Required fields the paper did not supply, for the coverage table."""
        return [name for name, f in self._named_fields() if not f.stated]

    def summary(self) -> str:
        if self.refused:
            return f"{self.panel_ref}: not read ({self.refusal_reason})"
        lines = [f"{self.panel_ref}: {self.shows.value[:70]}"]
        lines.append(f"  n       : {self.n.value} counting {self.n_counts.value}")
        lines.append(f"  test    : {self.statistical_test.value}")
        lines.append(f"  effect  : {self.direction.value}")
        lines.append(f"  confidence: {self.confidence} ({self.confidence_reason})")
        risk = self.pseudoreplication_risk
        if risk:
            lines.append(f"  ⚠ {risk}")
        if self.image_only_fields:
            lines.append(f"  read from the image: {', '.join(self.image_only_fields)}")
        return "\n".join(lines)


#: n units that are whole subjects: these are the independent samples.
_SUBJECT_UNITS = re.compile(
    r"\b(mice|mouse|animals?|rats?|subjects?|participants?|patients?|"
    r"humans?|donors?|monkeys?|macaques?|litters?|biological replicates?)\b",
    re.I,
)
#: n units that sit below the subject: several per animal, so not independent.
_SUBSAMPLE_UNITS = re.compile(
    r"\b(cells?|neurons?|sessions?|trials?|slices?|fields? of view|rois?|"
    r"synapses?|spines?|axons?|boutons?|recordings?|trees?|images?|trees|"
    r"wells?|technical replicates?|measurements?|events?|syllables?|bouts?)\b",
    re.I,
)


@dataclass
class PanelReadingResult:
    """A reading plus what the verifier made of it."""

    reading: PanelReading
    verification: Optional[VerificationResult] = None

    @property
    def ok(self) -> bool:
        return self.verification is None or self.verification.ok


# =============================================================================
# Prompts
#
# These are the product. Each rule below is traceable to a measured failure,
# and the comment says which, so nobody softens one later without knowing the
# cost.
# =============================================================================

ANALYSIS_SYSTEM = """\
You are reading a scientific paper the way a researcher with twenty years in \
the field reads one: slowly, sceptically, and with the methods open beside the \
figures. You are not summarising. You are working out exactly what was done \
and exactly what it shows, so that it can be taught to someone else.

Four rules govern everything you output. They are absolute.

1. PAPER FIRST, NEVER ASSUME. Every statement comes from the text you were \
given. If the paper does not say something, say that it does not say it. Do \
not fill a gap with what is usually true in this field, what the method \
normally involves, or what the result probably was. A confident wrong answer \
is worse than "the paper does not state this", because the reader cannot tell \
the difference.

2. EVERY STATEMENT CARRIES ITS SOURCE. Each field you return names where it \
came from: "caption", "body", "methods", "image", "supplement", "background" \
or "assessment". "caption", "body", "methods" and "supplement" mean the paper \
said it, and you must give the span ids you read it in. "image" means you read \
it off the picture. "background" means it is general knowledge, not this \
paper. "assessment" means it is your judgement, and you must give the \
reasoning.

3. NUMBERS COME FROM TEXT, TABLES OR SOURCE DATA. Never from a picture. If a \
value appears in the caption, the body or the methods, quote it exactly. If \
you can only see it as a bar height or a point on an axis, write it with a \
leading "~", label it "image", and set "approximate" to true. Do not convert \
an approximate reading into a precise-looking number, and do not report a \
P value, an n, or a percentage from a picture at all: those are always written \
down somewhere, and if you cannot find them written down, say so.

4. SCOPE SURVIVES. Species, sex, age, in vivo or in vitro, awake or \
anaesthetised, and n travel with the claim. "Ablation abolished calling" is \
wrong when the source says "in male mice, n = 7". Carry the qualifiers.

Return only JSON, matching the schema you are given. No commentary around it.\
"""


ARGUMENT_MAP_PROMPT = """\
Below is a paper: its title, abstract, and the text of its Results and \
Discussion, followed by a list of every figure panel with its caption \
fragment.

Your task is to recover the ARGUMENT, not the layout.

A paper is a chain of claims. Each claim is one thing the authors are asking \
you to believe, and each is supported by evidence that usually spans several \
panels and sometimes several figures. Your job is to find those claims and \
say which panels support which.

This matters because the walkthrough has one step per CLAIM, not one per \
figure. A paper with 46 panels across 6 figures becomes 7 steps, because the \
8 panels of one figure together make one point: "removing these neurons \
abolishes vocalisation, and nothing else". Six steps named after six figures \
would teach the reader nothing.

How to find the claims:

- Read the Results headings and the topic sentences. Authors usually signal \
  each claim in the first sentence of a Results paragraph.
- Ask of each block of panels: what would the reader have to accept after \
  seeing these? That sentence is the claim.
- Claims come in recognisable kinds. Name the kind:
  "necessity" (remove it and the thing stops), "sufficiency" (add it and the \
  thing happens), "correlation" (they vary together), "mechanism" (here is \
  how), "anatomy" (here is what is where), "background" (setting up).
- A claim is a sentence with a subject and a verb, in the reader's language. \
  "Removing them abolishes vocalisation, and nothing else" is a claim. \
  "Figure 2" is not. "Ablation experiments" is not.
- Say what each claim DEPENDS ON. Papers argue in order: necessity before \
  sufficiency, anatomy before function. The dependency is what lets the \
  walkthrough say why this step follows the last one.
- Name any supplementary item a claim actually needs. Not everything cited: \
  the ones without which the claim could be explained away. If a control that \
  rules out the obvious alternative sits in a supplement, name it.

Hard constraints:

- EVERY PANEL IN THE LIST MUST APPEAR UNDER EXACTLY ONE CLAIM. A panel you \
  leave out is a hole in the coverage map, and a panel under two claims makes \
  the reader count the same evidence twice. If a panel genuinely only sets up \
  the design, attach it to the claim it sets up.
- USE ONLY PANEL REFERENCES FROM THE LIST BELOW, spelled as they are spelled \
  there. Do not invent "Fig. 2i" because a figure "should" have one.
- Between 4 and 10 claims for a full research paper. If you have more than 12 \
  you are mapping figures, not arguments. If you have 2 you are summarising.
- The central claim is what the paper as a whole asks the reader to believe. \
  It is usually a reassembly of the abstract's last sentences. Give the span \
  ids you took it from.

{paper_block}

PANELS AVAILABLE (use these references exactly):
{panel_block}

Return JSON:
{{
  "central_claim": "one sentence",
  "central_claim_evidence": "body" | "caption" | "assessment",
  "central_claim_span_ids": ["..."],
  "claims": [
    {{
      "id": "c1",
      "statement": "one sentence a reader can hold",
      "question": "the question this step answers, in the reader's words",
      "kind": "necessity|sufficiency|correlation|mechanism|anatomy|background",
      "panel_refs": ["Fig. 2a", "Fig. 2b"],
      "supporting_span_ids": ["..."],
      "depends_on": ["c1"],
      "supplements_needed": ["Extended Data Fig. 3"]
    }}
  ],
  "notes": ["anything you could not resolve"]
}}\
"""


PANEL_READING_PROMPT = """\
Read ONE panel: {panel_ref}.

You are given, in this order: the caption fragment for this panel, the shared \
caption text for the whole figure, the sentences in the body that cite this \
panel, and the part of the Methods that describes the technique. The image \
may also be attached.

READ THE TEXT FIRST, THEN LOOK AT THE IMAGE.

This order is not a preference. When a panel is read from its image alone, \
results get attached to the wrong panel between 8% and 57% of the time: the \
model sees a bar chart, finds a bar chart elsewhere in its reasoning, and \
describes that one. The caption fragment tells you which panel this is. The \
body sentences tell you what the authors concluded from it. The methods tell \
you what was actually done. The image tells you only what the text left out.

So:
- If the caption and body say what the panel shows, that is what it shows, \
  even if the picture looks like something else to you. If the picture \
  genuinely contradicts the text, say so in a caveat labelled "assessment"; \
  do not quietly pick one.
- If the caption fragment does not mention this panel letter, say so in a \
  caveat and lower your confidence. Do not guess from position.
- Facts that exist ONLY in the image are valuable and must be reported, \
  labelled "image": an axis label, a genotype printed on a schematic, a \
  missing colour bar, the shape of the effect. In the gold-standard paper the \
  words "Nts-Cre male" appear only inside panel a, and they are the \
  difference between a general claim and a male-only one.

Fill every field. Where the paper does not say, set "missing": true and say \
what is not stated. Never leave a field out and never invent a plausible value.

FIELD BY FIELD:

- "shows": what this panel is, in one sentence, in plain language. Not the \
  caption reworded: what a reader needs to understand before they look.
- "variable": what is being measured. The quantity, with its unit.
- "axes": what is on each axis, including the units and, for a plot where one \
  line is one subject, what one line or one point represents. If there is no \
  colour scale on an image panel, say so here: the reader cannot judge \
  magnitude without one.
- "conditions": the groups being compared, one entry each, with what makes \
  them different. Include the control, and say what the control controls for.
- "n": the sample size, exactly as written in the paper. If it is not written \
  anywhere in the text you were given, set "missing": true. Do not count \
  points in the picture to get it.
- "n_counts": WHAT ONE UNIT OF n IS. Animals, cells, sessions, trials, \
  slices, fields of view, wells, biological replicates. This is required and \
  it is the single most important field here, because "n = 21" means one \
  thing for 21 mice and another for 21 sessions from 7 mice. If the paper \
  does not say, set "missing": true and say so plainly — do not assume it is \
  animals. If the paper says both, say both and which is the test's unit: \
  "21 sessions from 7 mice; the test treats sessions as independent".
- "statistical_test": the named test, plus whether it is paired, plus the \
  comparison it makes. If a P value is given, quote it exactly from the text. \
  If no test is reported, say so: many panels are descriptive, and claiming a \
  test for one is a fabrication.
- "direction": which way the effect goes and roughly how big, in the paper's \
  own terms. "Every ablated mouse fell to near zero" is a direction. \
  "A significant difference was observed" is not.
- "values": specific numbers worth showing. Each one carries its source. \
  Written in the text → "caption", "body" or "methods", with span ids and the \
  exact figure. Visible only as a bar height → "image", value prefixed with \
  "~", "approximate": true. If you cannot source a number either way, leave \
  it out entirely.
- "caveats": what this panel does NOT settle. Be specific and be useful. \
  Good: "this is the same data as panel c, redrawn as group means — one \
  result shown twice, not two". "The control shows the animal still \
  approaches; it cannot exclude a problem downstream of the brain region." \
  "No colour bar, so absolute loudness cannot be read." Flag it when a \
  non-significant result is being treated as evidence of a direction. Label a \
  caveat "assessment" when it is your judgement rather than the paper's own \
  statement, and give the reasoning inside the text.
- "confidence": "high" only when the caption or body states what the panel \
  shows and the numbers are written down. "medium" when you had the text but \
  had to interpret. "low" when the caption fragment was thin, the panel was \
  not cited in the body, or you were working mostly from the image. Always \
  give "confidence_reason", naming what you had and what you lacked.

CONTEXT FOR THIS PANEL
{context_block}

Return JSON with every key:
{{
  "shows":   {{"value": "...", "evidence": "caption|body|methods|image|assessment", "span_ids": [], "quote": null, "approximate": false, "missing": false}},
  "variable": {{...}},
  "axes": {{...}},
  "conditions": [{{...}}],
  "n": {{...}},
  "n_counts": {{...}},
  "statistical_test": {{...}},
  "direction": {{...}},
  "values": [{{...}}],
  "caveats": [{{...}}],
  "confidence": "low|medium|high",
  "confidence_reason": "..."
}}\
"""


# =============================================================================
# Schemas
#
# The client validates the model's JSON against these before we see it, so a
# missing "n_counts" is a schema error rather than a silently absent field.
# =============================================================================

_FIELD_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "value": {"type": "string"},
        "evidence": {
            "type": "string",
            "enum": [e.value for e in Evidence],
        },
        "span_ids": {"type": "array", "items": {"type": "string"}},
        "quote": {"type": ["string", "null"]},
        "approximate": {"type": "boolean"},
        "missing": {"type": "boolean"},
    },
    "required": ["value", "evidence"],
}

ARGUMENT_MAP_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "central_claim": {"type": "string"},
        "central_claim_evidence": {"type": "string"},
        "central_claim_span_ids": {"type": "array", "items": {"type": "string"}},
        "claims": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "statement": {"type": "string"},
                    "question": {"type": "string"},
                    "kind": {
                        "type": "string",
                        "enum": [
                            "necessity",
                            "sufficiency",
                            "correlation",
                            "mechanism",
                            "anatomy",
                            "background",
                            "other",
                        ],
                    },
                    "panel_refs": {"type": "array", "items": {"type": "string"}},
                    "supporting_span_ids": {"type": "array", "items": {"type": "string"}},
                    "depends_on": {"type": "array", "items": {"type": "string"}},
                    "supplements_needed": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["id", "statement", "panel_refs"],
            },
        },
        "notes": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["central_claim", "claims"],
}

PANEL_READING_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "shows": _FIELD_SCHEMA,
        "variable": _FIELD_SCHEMA,
        "axes": _FIELD_SCHEMA,
        "conditions": {"type": "array", "items": _FIELD_SCHEMA},
        "n": _FIELD_SCHEMA,
        "n_counts": _FIELD_SCHEMA,
        "statistical_test": _FIELD_SCHEMA,
        "direction": _FIELD_SCHEMA,
        "values": {"type": "array", "items": _FIELD_SCHEMA},
        "caveats": {"type": "array", "items": _FIELD_SCHEMA},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
        "confidence_reason": {"type": "string"},
    },
    # n_counts is required at the schema level, not merely asked for in the
    # prompt: pseudoreplication detection is a committed feature and a reading
    # without it is incomplete, not merely thin.
    "required": [
        "shows",
        "variable",
        "n",
        "n_counts",
        "statistical_test",
        "direction",
        "confidence",
    ],
}


# =============================================================================
# Argument map
# =============================================================================

_MAX_SECTION_CHARS = 24000


def _paper_block(plan: WalkthroughPlan) -> str:
    paper = plan.paper
    parts = [f"TITLE: {paper.title}"]
    for kind, label in (
        (SectionKind.ABSTRACT, "ABSTRACT"),
        (SectionKind.RESULTS, "RESULTS"),
        (SectionKind.DISCUSSION, "DISCUSSION"),
    ):
        text = _spans_with_ids(paper, kind)
        if text:
            parts.append(f"{label}:\n{text[:_MAX_SECTION_CHARS]}")
        else:
            # Stated, not hidden: the model must know it is working without
            # this section, so it does not invent the narrative it expects.
            parts.append(f"{label}: NOT AVAILABLE in the version we hold.")
    return "\n\n".join(parts)


def _spans_with_ids(paper: Paper, kind: SectionKind) -> str:
    """Section text with span ids inline, so claims can cite them."""
    lines = []
    for section in paper.sections_of(kind):
        for span in section.spans:
            lines.append(f"[{span.id}] {span.text}")
    return "\n".join(lines)


def _panel_block(plan: WalkthroughPlan) -> str:
    lines = []
    for task in plan.figures:
        label = task.figure.label or "(unlabelled figure)"
        if task.whole_figure and not task.panels:
            lines.append(f"- {label} (whole figure; no panels identified): "
                         f"{task.figure.caption_text[:200]}")
            continue
        for panel in task.panels:
            fragment = (panel.caption_fragment or "(no caption fragment)")[:200]
            lines.append(f"- {label}{panel.panel_label}: {fragment}")
    return "\n".join(lines)


def panel_refs_in_plan(plan: WalkthroughPlan) -> list[str]:
    """Every panel reference the model is allowed to use, as spelled."""
    refs = []
    for task in plan.figures:
        label = task.figure.label or "(unlabelled figure)"
        if task.whole_figure and not task.panels:
            refs.append(label)
        for panel in task.panels:
            refs.append(f"{label}{panel.panel_label}")
    return refs


def _normalise_ref(ref: str) -> str:
    """Compare panel references without caring about punctuation or case.

    "Fig. 2c", "Figure 2C" and "fig 2 c" are the same panel; a map that
    treated them as different would report false coverage holes.
    """
    text = re.sub(r"\b(fig(?:ure)?s?|extended data|supplementary|suppl?)\b", " ", ref, flags=re.I)
    return re.sub(r"[^a-z0-9]", "", text.lower())


def map_argument(
    plan: WalkthroughPlan,
    client: ModelClient,
    *,
    system: str = ANALYSIS_SYSTEM,
) -> ArgumentMap:
    """Recover the paper's argument as claims, with panels attached.

    The result is checked, not trusted: panel references that match no panel in
    the plan are dropped into ``unknown_panel_refs``, and panels no claim
    mentions are listed in ``orphan_panels``. Both are coverage facts the
    reader is entitled to see.
    """
    out = ArgumentMap(paper_id=plan.paper.id)

    prompt = ARGUMENT_MAP_PROMPT.format(
        paper_block=_paper_block(plan),
        panel_block=_panel_block(plan) or "(no panels identified)",
    )
    raw = _as_json(
        _ask(
            client,
            prompt,
            system=system,
            schema=ARGUMENT_MAP_SCHEMA,
            task=_TASK_ARGUMENT_MAP,
        )
    )
    if not isinstance(raw, dict):
        out.notes.append("the model did not return an object; no argument map")
        out.orphan_panels = panel_refs_in_plan(plan)
        return out

    out.central_claim = str(raw.get("central_claim", "") or "")
    out.central_claim_evidence = _evidence(raw.get("central_claim_evidence"), Evidence.BODY)
    out.central_claim_span_ids = _str_list(raw.get("central_claim_span_ids"))

    known = {_normalise_ref(r): r for r in panel_refs_in_plan(plan)}
    seen: set[str] = set()

    for index, item in enumerate(raw.get("claims") or []):
        if not isinstance(item, dict):
            continue
        statement = str(item.get("statement", "") or "").strip()
        if not statement:
            continue
        refs: list[str] = []
        for ref in _str_list(item.get("panel_refs")):
            key = _normalise_ref(ref)
            if key not in known:
                # Never silently keep an invented reference: it would show up
                # in the walkthrough as a panel the reader cannot find.
                out.unknown_panel_refs.append(ref)
                continue
            if key in seen:
                out.notes.append(
                    f"{known[key]} claimed by more than one step; kept with the first"
                )
                continue
            seen.add(key)
            refs.append(known[key])
        out.claims.append(
            Claim(
                id=str(item.get("id") or f"c{index + 1}"),
                statement=statement,
                question=str(item.get("question", "") or ""),
                kind=str(item.get("kind", "other") or "other"),
                panel_refs=refs,
                supporting_span_ids=_str_list(item.get("supporting_span_ids")),
                depends_on=_str_list(item.get("depends_on")),
                supplements_needed=_str_list(item.get("supplements_needed")),
            )
        )

    out.orphan_panels = [ref for key, ref in known.items() if key not in seen]
    out.notes.extend(str(n) for n in (raw.get("notes") or []) if n)
    return out


# =============================================================================
# Panel reading
# =============================================================================

#: A panel with neither caption nor body text cannot be read safely, because
#: the only remaining source is the image, which is the failure mode.
REFUSAL_NO_TEXT = (
    "no caption fragment and no body sentence for this panel; reading it from "
    "the image alone attaches results to the wrong panel 8-57% of the time, so "
    "we teach the figure whole instead"
)


def _context_block(task: PanelTask) -> str:
    parts = [
        f"FIGURE: {task.figure_label or '(unlabelled)'}",
        f"PANEL: {task.panel_label}",
        f"CAPTION FRAGMENT FOR THIS PANEL (span ids {', '.join(task.span_ids) or 'none'}):\n"
        f"{task.caption_fragment or '(none)'}",
    ]
    parts.append(
        "SHARED CAPTION TEXT FOR THE WHOLE FIGURE:\n"
        f"{task.shared_caption or '(none)'}"
    )
    if task.body_sentences:
        parts.append(
            "SENTENCES IN THE BODY THAT CITE THIS PANEL:\n"
            + "\n".join(f"- {s}" for s in task.body_sentences)
        )
    else:
        parts.append(
            "SENTENCES IN THE BODY THAT CITE THIS PANEL: none found. The body "
            "never refers to this panel, so you are working from the caption "
            "and the image. Lower your confidence accordingly."
        )
    if task.methods_excerpt:
        parts.append(f"RELEVANT METHODS:\n{task.methods_excerpt}")
    else:
        parts.append(
            "RELEVANT METHODS: none matched. Do not describe the technique "
            "from general knowledge; say the paper does not state it."
        )
    if task.image_path and task.located:
        parts.append(
            f"IMAGE: attached, cropped to this panel at {task.bbox}. "
            "Use it only for what the text does not say."
        )
    elif task.image_path:
        parts.append(
            "IMAGE: attached, but it is the WHOLE figure and we could not "
            f"locate panel {task.panel_label} within it. Do not guess which "
            "part of the image is this panel. Report only what the text says, "
            "and say in a caveat that the panel could not be located."
        )
    else:
        parts.append("IMAGE: not available. Work from the text alone.")
    return "\n\n".join(parts)


def read_panel(
    task: PanelTask,
    client: ModelClient,
    *,
    system: str = ANALYSIS_SYSTEM,
    use_image: bool = True,
) -> PanelReading:
    """Read one panel into structure, or refuse.

    ``use_image`` exists so a run can be made text-only, which is the right
    setting when the licence forbids processing the figure or when the image
    resolution is too low to read.
    """
    reading = PanelReading(figure_label=task.figure_label, panel_label=task.panel_label)

    if not task.ready:
        reading.refused = True
        reading.refusal_reason = REFUSAL_NO_TEXT
        reading.confidence = "low"
        reading.confidence_reason = REFUSAL_NO_TEXT
        return reading

    panel_ref = f"{task.figure_label or 'Figure'}{task.panel_label}"
    images = (
        _images_for([task.image_path], panel_ref)
        if (use_image and task.image_path)
        else None
    )
    prompt = PANEL_READING_PROMPT.format(
        panel_ref=panel_ref,
        context_block=_context_block(task),
    )
    # A panel we could not locate in the image is harder, not easier: the
    # model has to reason about which part of a crowded figure it is looking
    # at, which is precisely where misattribution happens. Route it up.
    raw = _as_json(
        _ask(
            client,
            prompt,
            system=system,
            schema=PANEL_READING_SCHEMA,
            task=_TASK_HARD_PANEL if (images and not task.located) else _TASK_PANEL_READ,
            images=images,
        )
    )
    if not isinstance(raw, dict):
        reading.refused = True
        reading.refusal_reason = "the model did not return an object"
        return reading

    default_span_ids = list(task.span_ids)
    reading.shows = _field(raw.get("shows"), default_span_ids)
    reading.variable = _field(raw.get("variable"), default_span_ids)
    reading.axes = _field(raw.get("axes"), default_span_ids)
    reading.conditions = _field_list(raw.get("conditions"), default_span_ids)
    reading.n = _field(raw.get("n"), default_span_ids)
    reading.n_counts = _field(raw.get("n_counts"), default_span_ids)
    reading.statistical_test = _field(raw.get("statistical_test"), default_span_ids)
    reading.direction = _field(raw.get("direction"), default_span_ids)
    reading.values = _field_list(raw.get("values"), default_span_ids)
    reading.caveats = _field_list(raw.get("caveats"), [])

    reading.confidence = _confidence(raw.get("confidence"))
    reading.confidence_reason = str(raw.get("confidence_reason", "") or "")

    _enforce_image_rules(reading)
    _enforce_n_counts(reading)
    return reading


def _enforce_image_rules(reading: PanelReading) -> None:
    """Belt and braces on top of the prompt.

    The prompt tells the model to mark image-derived numbers approximate. A
    prompt is not a guarantee, so the same rule is applied in code: anything
    labelled IMAGE that carries a number is marked approximate and prefixed
    with "~" if it is not already hedged. Without this the verifier would
    raise a "hedge" finding on output we could have fixed ourselves.
    """
    from .verify import numbers_in

    for f in reading._all_fields():
        if f.evidence is not Evidence.IMAGE or not f.stated:
            continue
        if not numbers_in(f.value):
            continue
        f.approximate = True
        if "~" not in f.value and "approx" not in f.value.lower():
            f.value = f"~{f.value.lstrip()}"
        # A P value or an n read off a picture is not a reading, it is a
        # guess: the paper always writes these down somewhere.
        if _HARD_NUMBER.search(f.value):
            f.value = (
                f"{f.value} [withdrawn: a P value or sample size cannot be read "
                "from a figure; it was not found written in the text]"
            )
            f.missing = True


#: Quantities that are never legitimately read off a picture.
_HARD_NUMBER = re.compile(r"\b(p\s*[=<>]|n\s*=|p-?value)", re.I)


def _enforce_n_counts(reading: PanelReading) -> None:
    """A stated n with no stated unit is incomplete, and must say so."""
    if reading.n.stated and not reading.n_counts.stated:
        reading.n_counts = not_stated(
            "the paper gives n but never says what one unit of n is",
            evidence=reading.n.evidence,
        )


def read_panels(
    plan: WalkthroughPlan,
    client: ModelClient,
    *,
    system: str = ANALYSIS_SYSTEM,
    use_image: bool = True,
) -> list[PanelReading]:
    """Read every panel in the plan, in order."""
    return [
        read_panel(panel, client, system=system, use_image=use_image)
        for task in plan.figures
        for panel in task.panels
    ]


def verify_reading(
    reading: PanelReading,
    paper: Paper,
    *,
    claimed_sources: Sequence[SectionKind] = (),
) -> PanelReadingResult:
    """Run a reading through the traceability verifier.

    This is the gate the whole module is designed for: if a reading does not
    survive ``verify.verify``, it does not reach the reader.
    """
    return PanelReadingResult(
        reading=reading,
        verification=verify(
            reading.statements(), paper, claimed_sources=list(claimed_sources)
        ),
    )


# =============================================================================
# Parsing helpers
#
# A model's JSON is untrusted input. These coerce it into the dataclasses
# without ever raising, because one malformed panel must not stop a run.
# =============================================================================


def _as_json(value: Any) -> Any:
    """Accept parsed JSON, or a string of JSON, or JSON in a code fence."""
    if isinstance(value, (dict, list)):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except (ValueError, TypeError):
                return None
        return None


def _evidence(value: Any, default: Evidence) -> Evidence:
    try:
        return Evidence(str(value).strip().lower())
    except (ValueError, AttributeError):
        return default


def _str_list(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if not isinstance(value, Iterable):
        return []
    return [str(v) for v in value if v not in (None, "")]


def _confidence(value: Any) -> str:
    text = str(value or "").strip().lower()
    return text if text in {"low", "medium", "high"} else "low"


def _field(value: Any, default_span_ids: Sequence[str]) -> Field:
    """One field from the model's JSON, defaulting safely.

    An absent field becomes "not stated" rather than an empty string, because
    an empty string reads as "nothing to say" and the truth is "the paper does
    not say", which the reader must be told.
    """
    if isinstance(value, str):
        value = {"value": value}
    if not isinstance(value, dict):
        return not_stated()
    text = str(value.get("value", "") or "").strip()
    missing = bool(value.get("missing")) or not text
    evidence = _evidence(value.get("evidence"), Evidence.CAPTION)
    span_ids = _str_list(value.get("span_ids"))
    if evidence.is_from_paper and not span_ids:
        # A field attributed to the paper with no span cited would be dropped
        # by the verifier. Default to the panel's own caption spans, which are
        # what the model was shown.
        span_ids = list(default_span_ids)
    if missing:
        return not_stated(text, evidence=evidence)
    return Field(
        value=text,
        evidence=evidence,
        span_ids=span_ids,
        quote=(str(value["quote"]) if value.get("quote") else None),
        approximate=bool(value.get("approximate")),
    )


def _field_list(value: Any, default_span_ids: Sequence[str]) -> list[Field]:
    if value in (None, ""):
        return []
    if isinstance(value, (str, dict)):
        value = [value]
    if not isinstance(value, Iterable):
        return []
    out = []
    for item in value:
        f = _field(item, default_span_ids)
        if f.value.strip():
            out.append(f)
    return out
