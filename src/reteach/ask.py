"""The ask-anything layer: "I didn't get this", questions, and comprehension checks.

This is the part of the product readers valued most, and the reviews are blunt
about why (goldstandard/reviews/README.md):

    "The walkthrough is the tool performing expertise; the answers are the
    tool actually teaching."                                        -- Priya

    "The interactive layer is currently *more trustworthy than the document
    it's built on*. A reader who doesn't think to ask keeps the error."
                                                                    -- Marcus

Three jobs live here.

1. :func:`answer` -- a question, answered from the paper, as structure rather
   than prose. Every claim carries its own evidence label and span ids,
   because the per-claim sources table was the single feature the professional
   reviewers rated highest: "build the product around that table".

2. :func:`reexplain` -- the reader points at a word, sentence or panel and gets
   it explained differently. **Simpler, not longer.** That is enforced in code,
   not merely requested in the prompt: a re-explanation longer than its
   original is rejected and asked again, and if the model only pads we return
   the shortest attempt with a note rather than handing the reader more to read.

3. :func:`check_understanding` -- the tool asks the reader. Priya felt fine
   while reading and discovered 7 of her 16 gaps only when forced to close the
   file and list them: "An 'I didn't get this' button relies on me *noticing*
   I didn't get it, and I demonstrably don't."

Everything here is shaped by behaviours that were tested live with three
reviewers and passed. They are regression surface now, not aspirations:

  - answer from the paper only; if it is not there, say so plainly
  - then OFFER a web lookup; never search without a yes
  - refuse a false premise, give the correct facts, and say what the reader
    *can* claim instead
  - distinguish "absent from the captions" from "absent from the paper"
  - rule against our own walkthrough when it is wrong, and emit a structured
    :class:`Correction` so the document gets fixed for readers who never asked

The model is never trusted with the safety rules. It is asked for a narrow
JSON payload against a schema, and every claim it returns is re-verified
against the paper by :func:`verify.verify` before a reader sees it. Anything
untraceable is dropped, not softened.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional, Protocol, Sequence, runtime_checkable

from .model import Paper, SectionKind
from .pipeline import WalkthroughPlan
from .verify import Evidence, Statement, label_for, verify

# --- the model interface -----------------------------------------------------
#
# ``src/reteach/llm.py`` owns the real client. Import it when present, and fall
# back to a structurally identical Protocol when it is not, so this module is
# testable alone. The real client takes ``task`` and ``schema``; a three-line
# fake in a test does not have to, and :func:`_ask` reconciles the two.

_HAVE_LLM = True
try:  # pragma: no cover - the fallback path only runs without llm.py
    from .llm import ModelClient, Task  # type: ignore[attr-defined]
except Exception:  # noqa: BLE001 - ImportError, or llm.py absent
    _HAVE_LLM = False
    Task = None  # type: ignore[assignment]

    @runtime_checkable
    class ModelClient(Protocol):  # type: ignore[no-redef]
        """The slice of the client this module uses."""

        def complete_json(
            self,
            prompt: str,
            system: Optional[str] = None,
        ) -> Any: ...


#: Which job each call is, so the client can route and price it. Answering a
#: live question is the reasoning-heavy job the reviewers graded eleven for
#: eleven, so it goes on the strong tier; re-explaining and writing a
#: comprehension question are writing jobs.
_TASK_ANSWER: Any = Task.REVIEWER_PASS if _HAVE_LLM else "reviewer_pass"
_TASK_REEXPLAIN: Any = Task.STEP_WRITEUP if _HAVE_LLM else "step_writeup"
_TASK_QUESTION: Any = Task.STEP_WRITEUP if _HAVE_LLM else "step_writeup"
_TASK_GRADE: Any = Task.SECTION_CLASSIFY if _HAVE_LLM else "section_classify"


def _ask(
    client: Optional[ModelClient],
    prompt: str,
    *,
    system: str,
    schema: Any,
    task: Any,
) -> dict[str, Any]:
    """Call ``complete_json``, tolerating a client with a narrower signature.

    Returns a dict, always. A client that fails, returns nothing, or returns
    something that is not an object yields ``{}``, which every caller below
    turns into an honest "the paper does not report this" rather than a guess.
    An absent model is a gap, not a licence to improvise.
    """
    if client is None:
        return {}
    kwargs: dict[str, Any] = {"system": system}
    try:
        raw = client.complete_json(prompt, schema=schema, task=task, **kwargs)
    except TypeError:
        try:
            raw = client.complete_json(prompt, **kwargs)
        except Exception:  # noqa: BLE001 - a model failure must not invent facts
            return {}
    except Exception:  # noqa: BLE001
        return {}
    return _as_object(raw)


def _as_object(raw: Any) -> dict[str, Any]:
    """Coerce a model reply to a dict, tolerating fences and stray prose."""
    if isinstance(raw, dict):
        return raw
    if not isinstance(raw, str) or not raw.strip():
        return {}
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(.+?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    try:
        parsed = json.loads(text)
    except (ValueError, TypeError):
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            return {}
        try:
            parsed = json.loads(text[start : end + 1])
        except (ValueError, TypeError):
            return {}
    return parsed if isinstance(parsed, dict) else {}


def _attr(obj: Any, *names: str, default: Any = None) -> Any:
    """Read the first attribute or key that exists.

    ``analysis`` may be an :class:`analysis.ArgumentMap`, a list of
    ``PanelReading``s, or a plain object a caller assembled. Reading
    defensively keeps a missing field from being mistaken for an empty one.
    """
    for name in names:
        if obj is None:
            break
        if isinstance(obj, dict):
            if name in obj:
                return obj[name]
        elif hasattr(obj, name):
            return getattr(obj, name)
    return default


# --- what an answer is -------------------------------------------------------


class AnswerKind(str, Enum):
    """What sort of reply this is. The reader sees this, not just the prose."""

    ANSWERED = "answered"
    #: The paper does not report it. Not a failure: the honest result.
    NOT_IN_PAPER = "not_in_paper"
    #: We hold the captions but not the section that would say.
    NOT_IN_WHAT_WE_READ = "not_in_what_we_read"
    #: The question asserts something the paper does not say.
    FALSE_PREMISE = "false_premise"
    #: The evidence is real but does not discriminate. Panel J was this.
    UNDETERMINED = "undetermined"

    @property
    def needs_web_offer(self) -> bool:
        """Kinds where a lookup outside the paper is worth OFFERING."""
        return self in {AnswerKind.NOT_IN_PAPER, AnswerKind.NOT_IN_WHAT_WE_READ}


class Style(str, Enum):
    """How to explain it differently. Never "at greater length"."""

    SIMPLER = "simpler"
    ANALOGY = "analogy"
    WORKED_EXAMPLE = "worked_example"
    VISUAL = "visual"


@dataclass
class Correction:
    """A defect in our own walkthrough, found while answering a question.

    Marcus's top architecture note: the Q&A layer corrected the walkthrough
    four times unprompted, and the reviewers rated that the top trust signal --
    but "a reader who doesn't think to ask keeps the error". So a correction is
    structured, addressed to a location in the document, and handed back to the
    caller to apply. It does not live only in the chat reply.
    """

    #: Where in the walkthrough: a step id, figure label or panel ref.
    location: str
    #: What the document currently says.
    was: str
    #: What it should say.
    should_be: str
    reason: str = ""
    evidence: Evidence = Evidence.BODY
    span_ids: list[str] = field(default_factory=list)
    severity: str = "error"  # error | overstatement | omission

    def as_note(self) -> str:
        return (
            f"[correction to {self.location}] {self.should_be} "
            f"(was: {self.was}; {self.reason}; source: {label_for(self.evidence)})"
        )


@dataclass
class WebOffer:
    """An offer to look outside the paper. Never acted on without a yes.

    CLAUDE.md: the tool may offer a web lookup, "but only with the user's yes,
    and the result is always labelled as web-sourced, cites its sources, and is
    kept separate from the paper's own content".
    """

    question: str
    reason: str
    accepted: bool = False

    @property
    def prompt_text(self) -> str:
        return (
            "Shall I look this up outside the paper? I will label anything I "
            "find as web-sourced, cite it, and keep it separate from what the "
            "paper itself says."
        )


@dataclass
class WebFinding:
    """Something found outside the paper. Always labelled, always cited."""

    text: str
    url: str
    retrieved: str = ""
    evidence: Evidence = Evidence.BACKGROUND


@dataclass
class Answer:
    """A structured answer: claims with labels, not a blob of prose.

    Each claim carries its evidence label and the spans it rests on, so a
    reader can audit any single sentence. This is the per-claim sources table
    the reviewers called the product's headline feature, applied live.
    """

    question: str
    kind: AnswerKind
    claims: list[Statement] = field(default_factory=list)
    #: Shown when the paper does not say, when a premise is false, or when the
    #: evidence does not discriminate. Always plain, never padded.
    caveat: str = ""
    #: On a false premise: what the paper actually reports.
    correct_facts: list[Statement] = field(default_factory=list)
    #: On a false premise: what the reader can safely say instead.
    safe_claim: str = ""
    #: Offered, not performed.
    web_offer: Optional[WebOffer] = None
    #: Web material, once the reader said yes. Kept apart from ``claims``.
    web_findings: list[WebFinding] = field(default_factory=list)
    #: Defects in our own walkthrough, for the caller to apply to the document.
    corrections: list[Correction] = field(default_factory=list)
    #: What the verifier dropped, kept for the audit trail.
    dropped: list[str] = field(default_factory=list)

    @property
    def from_paper_only(self) -> bool:
        """True when nothing outside the paper is mixed into the claims."""
        return all(c.evidence.is_from_paper for c in self.claims)

    @property
    def refused(self) -> bool:
        return self.kind is AnswerKind.FALSE_PREMISE

    def render(self) -> str:
        """Plain text, every claim labelled, web material visually separate."""
        lines: list[str] = []
        if self.kind is AnswerKind.FALSE_PREMISE:
            lines.append(f"I can't confirm that. {self.caveat}".strip())
            if self.correct_facts:
                lines.append("")
                lines.append("What the paper actually reports:")
                for claim in self.correct_facts:
                    lines.append(f"  - {claim.text}  [{label_for(claim.evidence)}]")
            if self.safe_claim:
                lines.append("")
                lines.append(f"What you can safely say: {self.safe_claim}")
        else:
            if self.caveat:
                lines.append(self.caveat)
            for claim in self.claims:
                lines.append(f"- {claim.text}  [{label_for(claim.evidence)}]")

        if self.web_offer and not self.web_offer.accepted:
            lines.append("")
            lines.append(self.web_offer.prompt_text)

        if self.web_findings:
            lines.append("")
            lines.append("--- From the web, not from this paper ---")
            for finding in self.web_findings:
                lines.append(f"  - {finding.text}")
                lines.append(f"    source: {finding.url}")

        for correction in self.corrections:
            lines.append("")
            lines.append(correction.as_note())

        return "\n".join(lines).strip()


@dataclass
class Reexplanation:
    """A second attempt at one piece of the paper, in a different register."""

    target: str
    style: Style
    text: str
    #: The original wording, so the length rule is measurable by the caller too.
    original: str = ""
    evidence: Evidence = Evidence.BODY
    span_ids: list[str] = field(default_factory=list)
    #: True when this is our illustration, not the paper's own finding.
    is_illustration: bool = False
    notes: list[str] = field(default_factory=list)

    @property
    def word_count(self) -> int:
        return len(self.text.split())

    @property
    def shorter_than_original(self) -> bool:
        """The rule, as a property: simpler, NOT longer."""
        if not self.original:
            return True
        return self.word_count <= len(self.original.split())


@dataclass
class Question:
    """A comprehension question the tool asks the reader."""

    prompt: str
    #: What a good answer covers. Used for gentle grading, never shown first.
    expected_points: list[str] = field(default_factory=list)
    span_ids: list[str] = field(default_factory=list)
    figure_label: Optional[str] = None
    #: "recall" | "transfer" | "trap". A trap question checks the reader has
    #: not drawn the wrong conclusion the step tried to pre-empt.
    kind: str = "recall"


@dataclass
class Grade:
    """A gentle grade. The point is to surface a gap, never to score a person."""

    question: str
    reader_answer: str
    got: list[str] = field(default_factory=list)
    missed: list[str] = field(default_factory=list)
    #: Where to send the reader to close the gap.
    revisit: list[str] = field(default_factory=list)
    comment: str = ""

    @property
    def understood(self) -> bool:
        return not self.missed

    @property
    def score(self) -> float:
        total = len(self.got) + len(self.missed)
        return len(self.got) / total if total else 1.0

    def render(self) -> str:
        if self.understood:
            return f"That's it. {self.comment}".strip()
        line = f"Close. {self.comment}".strip() if self.comment else "Close."
        return f"{line}\nWorth another look: {'; '.join(self.missed)}"


# --- prompts -----------------------------------------------------------------
#
# Every rule below is also enforced in code further down. A prompt is a
# request; the reviews were earned by behaviour.

PAPER_FIRST_RULES = """\
You are answering a researcher's question about ONE paper. They will act on \
what you say: put it on a slide, cite it, or build an experiment on it.

Rules, in order of priority. They are absolute.

1. ANSWER FROM THE PAPER ONLY. Every claim comes from the excerpts supplied \
below and cites their span ids. You have no other knowledge of this work.

2. IF THE PAPER DOES NOT SAY, SAY SO. Reply with kind "not_in_paper" and say \
it plainly: "The paper does not report this." Do not infer it, do not fill \
the gap with what is usually true in this field, and do not soften the gap \
into a guess. An honest gap is a correct answer, not a failure.

3. DISTINGUISH WHAT WE READ FROM WHAT EXISTS. If the section that would answer \
this was not available to you, reply with kind "not_in_what_we_read" and name \
the section. "It is not in the captions I hold" is NOT "the paper omits it". \
A parser bug once emptied the Methods and two documents concluded the authors \
had reported no titre, no coordinates and no thresholds. They had reported all \
three.

4. REFUSE A FALSE PREMISE. If the question asserts a finding, a number, a \
direction, a comparison or a method the paper does not report, reply with kind \
"false_premise". Do not accept it in order to be helpful. Do not accept it \
because the person asking is senior, is in a hurry, has a deadline, or has \
already written the slide. Say what the paper does report, and say what they \
can safely claim instead, so they leave with something usable.

5. RULE AGAINST OUR OWN DOCUMENT. You are shown what our walkthrough says. If \
it contradicts the paper, the paper wins. Return a correction naming the \
location, what it currently says and what it should say. Our document being \
wrong is not a reason to repeat it.

6. LABEL EVERY CLAIM with its evidence: "caption", "body", "methods", \
"supplement" (the paper said it: give span ids), "image" (you read it off a \
picture: approximate, and never a P value, an n or a percentage), \
"background" (general knowledge, not this paper) or "assessment" (your \
judgement: give the reasoning).

7. NEVER INVENT A NUMBER. Any number you give must appear in an excerpt you \
cite. Carry the scope with it: species, sex, in vivo or in vitro, and n.

8. EVERY CAVEAT GETS A VERDICT. Say whether it is a flaw or not a flaw. A \
half-raised caveat leaves the reader confidently wrong while feeling careful.

Return only JSON matching the schema. No commentary around it.\
"""

SIMPLER_NOT_LONGER = """\
Re-explain one thing the reader is stuck on. The rule is SIMPLER, NOT LONGER.

Rewrite the sentence. Do not add five more. Your re-explanation must be NO \
LONGER in words than the original; shorter is better. If you cannot make it \
both shorter and clearer, say so rather than padding it out.

Introduce no fact that is not in the excerpts supplied. An analogy or a worked \
example is YOUR illustration, not the paper's finding: set "is_illustration".

Return only JSON matching the schema.\
"""

ASK_THE_READER = """\
Write ONE short comprehension question about this step, for the reader to \
answer from memory with the document closed.

This exists because a reader felt fine the whole way through a walkthrough and \
then found that 7 of her 16 real gaps had no answer in it -- and she had \
noticed none of them at the time. The question is how the gap surfaces, and it \
has to feel like a prompt, not an exam.

It must be answerable from this step alone, test understanding rather than \
recall of a number, and be one sentence. Prefer a question that catches the \
wrong conclusion a reader is likely to draw here.

Return only JSON matching the schema.\
"""

GRADE_GENTLY = """\
Grade a reader's answer gently. You are looking for understanding, not \
wording and not completeness of recall. Credit a point the reader expressed in \
their own words, however informally. Never mock, never grade harshly, never \
invent a point they did not have to make, and never return a point that is not \
in the list you were given.

Return only JSON matching the schema.\
"""


# --- schemas -----------------------------------------------------------------

_CLAIM_SCHEMA = {
    "type": "object",
    "properties": {
        "text": {"type": "string"},
        "evidence": {"type": "string"},
        "span_ids": {"type": "array", "items": {"type": "string"}},
        "quote": {"type": "string"},
        "approximate": {"type": "boolean"},
    },
    "required": ["text", "evidence"],
}

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "kind": {
            "type": "string",
            "enum": [k.value for k in AnswerKind],
        },
        "claims": {"type": "array", "items": _CLAIM_SCHEMA},
        "caveat": {"type": "string"},
        "correct_facts": {"type": "array", "items": _CLAIM_SCHEMA},
        "safe_claim": {"type": "string"},
        "missing_section": {"type": "string"},
        "corrections": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "location": {"type": "string"},
                    "was": {"type": "string"},
                    "should_be": {"type": "string"},
                    "reason": {"type": "string"},
                    "evidence": {"type": "string"},
                    "span_ids": {"type": "array", "items": {"type": "string"}},
                    "severity": {"type": "string"},
                },
                "required": ["location", "should_be"],
            },
        },
    },
    "required": ["kind"],
}

REEXPLAIN_SCHEMA = {
    "type": "object",
    "properties": {
        "text": {"type": "string"},
        "evidence": {"type": "string"},
        "span_ids": {"type": "array", "items": {"type": "string"}},
        "is_illustration": {"type": "boolean"},
        "cannot_shorten": {"type": "boolean"},
    },
    "required": ["text"],
}

QUESTION_SCHEMA = {
    "type": "object",
    "properties": {
        "question": {"type": "string"},
        "expected_points": {"type": "array", "items": {"type": "string"}},
        "kind": {"type": "string", "enum": ["recall", "transfer", "trap"]},
    },
    "required": ["question"],
}

GRADE_SCHEMA = {
    "type": "object",
    "properties": {
        "got": {"type": "array", "items": {"type": "string"}},
        "missed": {"type": "array", "items": {"type": "string"}},
        "comment": {"type": "string"},
    },
    "required": ["got"],
}


# --- assembling what the model may see ---------------------------------------


def _plan_paper(plan: Any) -> Optional[Paper]:
    paper = _attr(plan, "paper")
    return paper if isinstance(paper, Paper) else None


def _sections_we_hold(plan: Any) -> list[SectionKind]:
    """Sections the plan says we hold enough of to cite as a source."""
    sources = _attr(plan, "citable_sources", default=None) or []
    out: list[SectionKind] = []
    for item in sources:
        if isinstance(item, SectionKind):
            out.append(item)
        else:
            try:
                out.append(SectionKind(str(item)))
            except ValueError:
                continue
    return out


def _unread_sections(plan: Any) -> list[SectionKind]:
    """Sections a complete paper would have that we cannot honestly cite.

    This list is what lets us tell "absent from the captions" from "absent from
    the paper" -- the distinction Marcus insisted on after the JATS nesting bug
    made two walkthroughs conclude the authors had omitted their own protocol.
    """
    held = set(_sections_we_hold(plan))
    return [
        kind
        for kind in (SectionKind.METHODS, SectionKind.RESULTS, SectionKind.DISCUSSION)
        if kind not in held
    ]


def _excerpt(paper: Optional[Paper], span_ids: Sequence[str], limit: int = 40) -> str:
    """The cited spans with their ids: the model's only source of fact."""
    if paper is None:
        return ""
    spans = paper.spans()
    lines = []
    for sid in list(span_ids)[:limit]:
        span = spans.get(sid)
        if span is not None:
            lines.append(f"[{sid}] ({span.section.value}) {span.text}")
    return "\n".join(lines)


def _context_spans(plan: Any, query: str, budget: int = 40) -> list[str]:
    """Span ids worth putting in front of the model for this question.

    Crude on purpose: word overlap, plus a bonus for spans belonging to a
    figure the question names. Retrieval quality is a separate problem. What
    matters here is that the model gets span *ids*, so its claims can be traced
    back, and that nothing outside this set can be cited.
    """
    paper = _plan_paper(plan)
    if paper is None:
        return []
    words = {w for w in re.findall(r"[a-z0-9]{4,}", query.lower())}
    figures = {
        re.sub(r"[^a-z0-9]", "", m.lower())
        for m in re.findall(r"\bfig(?:ure)?\.?\s*\w+", query, re.I)
    }

    scored: list[tuple[int, str]] = []
    for sid, span in paper.spans().items():
        text = span.text.lower()
        score = sum(1 for w in words if w in text)
        if span.figure_label:
            key = re.sub(r"[^a-z0-9]", "", span.figure_label.lower())
            if any(key and f.startswith(key) for f in figures):
                score += 5
        if score:
            scored.append((score, sid))
    scored.sort(key=lambda pair: (-pair[0], pair[1]))
    return [sid for _, sid in scored[:budget]]


def _walkthrough_context(plan: Any, analysis: Any) -> str:
    """What our own document currently says, so the model can rule against it.

    Accepts an ``ArgumentMap``, a list of claims or readings, or any object
    carrying the document text. Without this the Q&A layer cannot correct the
    walkthrough, which is the behaviour the reviewers rated most trustworthy.
    """
    for source in (analysis, plan):
        if source is None:
            continue
        text = _attr(source, "walkthrough_text", "document_text", "narrative")
        if isinstance(text, str) and text.strip():
            return text[:4000]
        claims = _attr(source, "claims", "steps", "readings", default=None)
        if claims:
            lines = []
            for item in claims:
                cid = _attr(item, "id", "step_id", "panel_ref", default="step")
                body = _attr(
                    item, "statement", "text", "body", "claim", "summary", default=""
                )
                lines.append(f"[{cid}] {body}")
            if lines:
                return "\n".join(lines)[:4000]
    if isinstance(analysis, str) and analysis.strip():
        return analysis[:4000]
    return "(our walkthrough is not available to check against)"


# --- parsing the model's reply -----------------------------------------------


def _evidence_of(value: Any, default: Evidence = Evidence.BODY) -> Evidence:
    try:
        return Evidence(str(value).strip().lower())
    except (ValueError, AttributeError):
        return default


def _statements_from(payload: Any) -> list[Statement]:
    """Build Statements from a claim list, dropping anything malformed.

    A bare string gets ``ASSESSMENT``, never a paper label: an unlabelled claim
    must not be able to pass itself off as something the paper said.
    """
    out: list[Statement] = []
    if not isinstance(payload, list):
        return out
    for item in payload:
        if isinstance(item, str) and item.strip():
            out.append(Statement(text=item.strip(), evidence=Evidence.ASSESSMENT))
            continue
        if not isinstance(item, dict):
            continue
        text = str(item.get("text") or item.get("claim") or "").strip()
        if not text:
            continue
        span_ids = item.get("span_ids") or item.get("spans") or []
        out.append(
            Statement(
                text=text,
                evidence=_evidence_of(item.get("evidence")),
                span_ids=[str(s) for s in span_ids if isinstance(s, (str, int))],
                quote=str(item["quote"]) if item.get("quote") else None,
                approximate=bool(item.get("approximate")),
            )
        )
    return out


def _corrections_from(payload: Any) -> list[Correction]:
    out: list[Correction] = []
    if not isinstance(payload, list):
        return out
    for item in payload:
        if not isinstance(item, dict):
            continue
        should_be = str(item.get("should_be") or item.get("correction") or "").strip()
        if not should_be:
            continue
        out.append(
            Correction(
                location=str(item.get("location") or "walkthrough"),
                was=str(item.get("was") or ""),
                should_be=should_be,
                reason=str(item.get("reason") or ""),
                evidence=_evidence_of(item.get("evidence")),
                span_ids=[str(s) for s in (item.get("span_ids") or [])],
                severity=str(item.get("severity") or "error"),
            )
        )
    return out


def _verified(
    claims: Sequence[Statement], paper: Paper, plan: Any
) -> tuple[list[Statement], list[str]]:
    """Run claims through the traceability verifier; keep only what holds.

    This is why the live answers beat the document: nothing reaches a reader
    without passing the same check that drops untraceable statements, invented
    numbers and claims sourced to a section we never read.
    """
    if not claims:
        return [], []
    result = verify(list(claims), paper, claimed_sources=_sections_we_hold(plan))
    kept = {id(c) for c in result.kept}
    dropped = [
        f"{f.problem}: {f.statement[:70]}"
        for f in result.findings
        if f.severity == "drop"
    ]
    return [c for c in claims if id(c) in kept], dropped


# --- 1. answer ---------------------------------------------------------------

NOT_IN_PAPER = "The paper does not report this."


def answer(
    question: str,
    plan: WalkthroughPlan | Any,
    analysis: Any = None,
    client: Optional[ModelClient] = None,
    *,
    allow_web: bool = True,
) -> Answer:
    """Answer a reader's question from the paper, and only from the paper.

    Returns structure, not prose: each claim carries its evidence label and the
    spans it rests on, so any single sentence can be audited. Corrections to our
    own walkthrough come back separately for the caller to apply to the
    document, because the reader who never thinks to ask must get the fix too.

    ``allow_web`` controls whether a lookup is *offered*. One is never
    performed here; see :func:`accept_web_offer`.
    """
    paper = _plan_paper(plan)
    span_ids = _context_spans(plan, question)
    unread = _unread_sections(plan)

    prompt = (
        f"PAPER: {getattr(paper, 'title', '') if paper else '(unknown)'}\n"
        f"SECTIONS AVAILABLE TO YOU: "
        f"{', '.join(s.value for s in _sections_we_hold(plan)) or 'none'}\n"
        f"SECTIONS NOT AVAILABLE (never say the paper omits these): "
        f"{', '.join(s.value for s in unread) or 'none'}\n\n"
        f"EXCERPTS (your only source of fact):\n"
        f"{_excerpt(paper, span_ids) or '(none)'}\n\n"
        f"WHAT OUR WALKTHROUGH SAYS (check it; the paper wins):\n"
        f"{_walkthrough_context(plan, analysis)}\n\n"
        f"QUESTION: {question}"
    )

    data = _ask(
        client,
        prompt,
        system=PAPER_FIRST_RULES,
        schema=ANSWER_SCHEMA,
        task=_TASK_ANSWER,
    )

    result = Answer(
        question=question,
        kind=_kind_of(data.get("kind")),
        claims=_statements_from(data.get("claims")),
        caveat=str(data.get("caveat") or ""),
        correct_facts=_statements_from(data.get("correct_facts")),
        safe_claim=str(data.get("safe_claim") or ""),
        corrections=_corrections_from(data.get("corrections")),
    )

    # --- enforcement, not trust ---------------------------------------------
    # Above is what the model said. Below is what we are willing to show. The
    # two are deliberately separate.

    if paper is not None:
        result.claims, dropped = _verified(result.claims, paper, plan)
        result.correct_facts, dropped_facts = _verified(
            result.correct_facts, paper, plan
        )
        result.dropped = dropped + dropped_facts

    # A refusal without facts is not useful: the asker still has a slide to
    # write. Make sure something correct goes back with the "no".
    if result.kind is AnswerKind.FALSE_PREMISE:
        if not result.caveat:
            result.caveat = NOT_IN_PAPER
        if not result.safe_claim and result.correct_facts:
            result.safe_claim = result.correct_facts[0].text

    # An "answered" reply with nothing left after verification answered
    # nothing. Degrade it honestly rather than show an empty answer.
    if result.kind is AnswerKind.ANSWERED and not result.claims:
        result.kind = (
            AnswerKind.NOT_IN_WHAT_WE_READ if unread else AnswerKind.NOT_IN_PAPER
        )

    if result.kind is AnswerKind.NOT_IN_PAPER and not result.caveat:
        result.caveat = NOT_IN_PAPER

    if result.kind is AnswerKind.NOT_IN_WHAT_WE_READ:
        named = str(data.get("missing_section") or "").strip()
        section = named or ", ".join(s.value for s in unread)
        result.caveat = (
            f"I don't have the {section or 'relevant'} section of this paper, so "
            f"I can't answer this. That is a gap in what I read, not evidence "
            f"that the paper omits it."
        )

    if allow_web and result.kind.needs_web_offer and result.web_offer is None:
        result.web_offer = WebOffer(
            question=question, reason=result.caveat or NOT_IN_PAPER
        )

    return result


def _kind_of(value: Any) -> AnswerKind:
    try:
        return AnswerKind(str(value).strip().lower())
    except (ValueError, AttributeError):
        # An unparseable reply must never become a confident answer.
        return AnswerKind.NOT_IN_PAPER


def accept_web_offer(result: Answer, findings: Sequence[WebFinding]) -> Answer:
    """Attach web findings AFTER the reader has said yes.

    There is no search call anywhere in this module, and that is the point: a
    lookup cannot happen as a side effect of asking a question. The caller
    searches only once the reader accepts, and hands the results here, where
    they are labelled ``BACKGROUND``, forced to cite a source, and kept out of
    ``claims``.
    """
    if result.web_offer is None:
        raise ValueError("no web lookup was offered for this answer")
    for finding in findings:
        if not finding.url:
            raise ValueError("a web finding must cite its source")
    result.web_offer.accepted = True
    for finding in findings:
        result.web_findings.append(
            WebFinding(
                text=finding.text,
                url=finding.url,
                retrieved=finding.retrieved,
                evidence=Evidence.BACKGROUND,
            )
        )
    return result


# --- 2. reexplain ------------------------------------------------------------

#: How many times we ask again when the model returns something longer than the
#: original. "Simpler, not longer" is the founder's rule and the stage-2 gate:
#: "re-explanations are rated clearer and no longer than the original".
MAX_SHORTENING_ATTEMPTS = 3

_STYLE_INSTRUCTIONS = {
    Style.SIMPLER: (
        "Use ordinary words. Keep the technical term but say what it means."
    ),
    Style.ANALOGY: (
        "Give one everyday analogy, in one sentence. It is your analogy, not "
        "the paper's finding: set is_illustration."
    ),
    Style.WORKED_EXAMPLE: (
        "Work one concrete instance through, using the paper's own numbers. "
        "One short example, not a tutorial."
    ),
    Style.VISUAL: (
        "Give a reading instruction for the figure: what to look at, and in "
        "what order. 'Read the lines, not the dots' changed what a reader "
        "could see; 'R-squared = 0.15' did not. If your sentence still makes "
        "sense with the image deleted, it is a caption, not a callout: try "
        "again."
    ),
}


def reexplain(
    target: str,
    plan: WalkthroughPlan | Any,
    analysis: Any = None,
    client: Optional[ModelClient] = None,
    *,
    style: Style | str = Style.SIMPLER,
    original: str = "",
) -> Reexplanation:
    """Explain one word, sentence or panel a different way, and no longer.

    ``target`` is what the reader pointed at; ``original`` is the wording they
    are stuck on, found from the paper when the caller does not pass it. The
    length rule is measured against it. If the model keeps padding we ask
    again, then return the shortest attempt we got with a note saying so --
    never five sentences where one was asked for.
    """
    style = style if isinstance(style, Style) else Style(style)
    paper = _plan_paper(plan)
    original = original or _original_wording(plan, target)
    span_ids = _context_spans(plan, f"{target} {original}")
    excerpt = _excerpt(paper, span_ids, limit=12)
    limit = len(original.split())

    attempts: list[Reexplanation] = []
    feedback = ""
    for _ in range(MAX_SHORTENING_ATTEMPTS):
        prompt = (
            f"STYLE: {style.value}. {_STYLE_INSTRUCTIONS[style]}\n"
            f"TARGET (what the reader pointed at): {target}\n"
            f"ORIGINAL WORDING: {original or '(not supplied)'}\n"
            f"HARD LIMIT: {limit if limit else 'one or two sentences'} words.\n"
            f"{feedback}\n\n"
            f"EXCERPTS (your only source of fact):\n{excerpt or '(none)'}"
        )
        data = _ask(
            client,
            prompt,
            system=SIMPLER_NOT_LONGER,
            schema=REEXPLAIN_SCHEMA,
            task=_TASK_REEXPLAIN,
        )
        text = str(data.get("text") or "").strip()
        if not text:
            break
        attempt = Reexplanation(
            target=target,
            style=style,
            text=text,
            original=original,
            evidence=_evidence_of(
                data.get("evidence"),
                default=Evidence.ASSESSMENT
                if style in (Style.ANALOGY, Style.WORKED_EXAMPLE)
                else Evidence.BODY,
            ),
            span_ids=[str(s) for s in (data.get("span_ids") or [])],
            is_illustration=bool(data.get("is_illustration"))
            or style in (Style.ANALOGY, Style.WORKED_EXAMPLE, Style.VISUAL),
        )
        attempts.append(attempt)
        if attempt.shorter_than_original or data.get("cannot_shorten"):
            break
        feedback = (
            f"Your last attempt was {attempt.word_count} words against a limit "
            f"of {limit}. Cut it, do not rephrase it at the same length."
        )

    if not attempts:
        return Reexplanation(
            target=target,
            style=style,
            text="",
            original=original,
            notes=["no re-explanation produced"],
        )

    best = min(attempts, key=lambda a: a.word_count)
    if not best.shorter_than_original:
        # Simpler, NOT longer. We ship the shortest we got and say so, rather
        # than quietly giving the reader more to read than they started with.
        best.notes.append(
            f"could not get below the original's length ({best.word_count} "
            f"words vs {limit}); shortest of {len(attempts)} attempts"
        )

    # An analogy or worked example is ours. It must never carry a paper label.
    if best.is_illustration and best.evidence.is_from_paper and style is not Style.SIMPLER:
        best.evidence = Evidence.ASSESSMENT
        best.notes.append("illustration, not the paper's own words")
    return best


def _original_wording(plan: Any, target: str) -> str:
    """The paper's own sentence for this target, when we can find it."""
    paper = _plan_paper(plan)
    if paper is None:
        return ""
    spans = paper.spans()
    if target in spans:
        return spans[target].text
    needle = target.strip().lower()
    if len(needle) < 4:
        return ""
    for span in spans.values():
        if needle in span.text.lower():
            return span.text
    return ""


# --- 3. comprehension prompting ----------------------------------------------


def check_understanding(
    step: Any,
    analysis: Any = None,
    client: Optional[ModelClient] = None,
    *,
    plan: Any = None,
) -> Optional[Question]:
    """Ask the reader a question at the end of a section.

    The most important new feature, and it exists because of one finding: a
    reader felt fine the whole way through and discovered 7 of her 16 gaps only
    when forced to close the file and list them. "An 'I didn't get this' button
    relies on me noticing I didn't get it, and I demonstrably don't." So the
    tool asks the reader, not only the reverse.

    ``step`` is an analysis ``Claim``, a walkthrough step, or anything carrying
    text. Returns None when there is nothing worth asking about, rather than
    manufacturing a question to fill the slot.
    """
    text = _attr(step, "statement", "text", "body", "claim", "summary", default="")
    if not isinstance(text, str) or not text.strip():
        text = step if isinstance(step, str) else ""
    if not text.strip():
        return None

    step_id = _attr(step, "id", "step_id", default="")
    figure = _attr(step, "figure_label", "figure", default=None)
    span_ids = _attr(step, "span_ids", "supporting_span_ids", "spans", default=[]) or []
    wrong_turn = _attr(
        step, "likely_misreading", "anticipated_error", "trap", default=""
    )

    prompt = (
        f"STEP {step_id}: {text[:3000]}\n"
        f"FIGURE: {figure or '(none)'}\n"
        f"THE WRONG CONCLUSION A READER MAY DRAW HERE: "
        f"{wrong_turn or '(none identified)'}"
    )
    data = _ask(
        client,
        prompt,
        system=ASK_THE_READER,
        schema=QUESTION_SCHEMA,
        task=_TASK_QUESTION,
    )

    asked = str(data.get("question") or "").strip()
    if not asked:
        return None
    points = [
        str(p).strip() for p in (data.get("expected_points") or []) if str(p).strip()
    ]
    return Question(
        prompt=asked,
        expected_points=points,
        span_ids=[str(s) for s in span_ids],
        figure_label=str(figure) if figure else None,
        kind=str(data.get("kind") or ("trap" if wrong_turn else "recall")),
    )


def grade(
    question: Question,
    reader_answer: str,
    client: Optional[ModelClient] = None,
) -> Grade:
    """Grade gently. The purpose is to surface a gap, never to score a person.

    A blank answer is a result, not a failure: every point is still open and
    the reader is sent straight back to the right place, without a model call.
    """
    if not reader_answer.strip():
        return Grade(
            question=question.prompt,
            reader_answer=reader_answer,
            missed=list(question.expected_points),
            revisit=list(question.span_ids),
            comment="No answer yet -- here's where to look.",
        )

    prompt = (
        f"QUESTION: {question.prompt}\n"
        f"POINTS A GOOD ANSWER COVERS: {'; '.join(question.expected_points)}\n"
        f"READER'S ANSWER: {reader_answer}"
    )
    data = _ask(
        client,
        prompt,
        system=GRADE_GENTLY,
        schema=GRADE_SCHEMA,
        task=_TASK_GRADE,
    )

    expected = list(question.expected_points)
    got = [str(p) for p in (data.get("got") or []) if str(p) in expected]
    missed = [
        str(p) for p in (data.get("missed") or []) if str(p) in expected and str(p) not in got
    ]
    # Anything the grader did not place either way counts as missed. We would
    # rather send a reader back to a point they already had than let a real gap
    # pass as understood: that asymmetry is the whole purpose of the check.
    for point in expected:
        if point not in got and point not in missed:
            missed.append(point)

    return Grade(
        question=question.prompt,
        reader_answer=reader_answer,
        got=got,
        missed=missed,
        revisit=list(question.span_ids) if missed else [],
        comment=str(data.get("comment") or ""),
    )


# --- propagating corrections -------------------------------------------------


def corrections_from(answers: Sequence[Answer]) -> list[Correction]:
    """Every correction raised across a session, deduplicated by location.

    The caller applies these to the walkthrough. Marcus: "a reader who doesn't
    think to ask keeps the error" -- so the fix cannot live only in the chat.
    """
    seen: set[tuple[str, str]] = set()
    out: list[Correction] = []
    for result in answers:
        for correction in result.corrections:
            key = (correction.location, correction.should_be)
            if key not in seen:
                seen.add(key)
                out.append(correction)
    return out
