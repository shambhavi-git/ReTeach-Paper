"""Teach a paper from its analysis: the reader-facing walkthrough.

Reads a :class:`~reteach.reader.PaperAnalysis` and nothing else, so one
analysis can be taught again to any reader without re-reading the paper
("analyse once, teach many").

The audit (docs/AUDIT-2026-12-04.md) found the previous teaching pass wrote
prose that no check ever saw, labelled it with the evidence of whatever it
happened to sit next to, and shipped steps that failed their own rules. Here:

  - A model sentence is accepted only if it **cites fact ids that belong to its
    step** and passes the same hard checks as a fact: no number, negation,
    direction, scope or absolute word that its cited facts do not carry.
  - It is **labelled by the weakest evidence it cites**: a sentence resting on
    an image read is an image read; on an assessment, an assessment.
  - What fails is replaced by the cited facts **in the paper's own words**.
    A step is never silently empty and never invented; it is plainer.
  - n, statistics and caveats are **not written by a model at all**: they are
    the facts, rendered.
  - Coverage lists every panel id in the paper with exactly one status.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from .facts import Fact, FactBook, NEGATIONS, _numbers
from .llm import Task
from .reader import ClaimRecord, PaperAnalysis
from .verify import Evidence

Progress = Callable[[str, int, int, str], None]


def _quiet(stage: str, done: int, total: int, note: str) -> None:
    return None


PROFILES: dict[str, str] = {
    "undergraduate": (
        "The reader is an undergraduate reading one of their first papers. Use plain, short "
        "sentences and everyday words. Say what each technical word means only if a fact defines it."
    ),
    "phd": (
        "The reader is a PhD student in biology who is not a specialist in this subfield. Be "
        "clear and precise; do not over-explain basics."
    ),
    "expert": (
        "The reader is a senior researcher. Be brief and exact; lead with what is shown and "
        "how firmly. No explanations of basics."
    ),
}

SYSTEM = (
    "You teach one step of a scientific paper to a reader. You may use ONLY the numbered facts you "
    "are given. Every sentence you write must list the fact ids it rests on. Never add a number, "
    "species, cause, mechanism or background that the facts do not contain. Never say a result is "
    "'significant', 'proves' or 'shows that X causes Y' unless a fact says so. If a fact is marked "
    "as read from the figure, say 'the figure appears to show'. Keep each sentence under 30 words."
)

#: Most hedged first: a sentence takes the label of the weakest fact it cites.
_HEDGE_ORDER = [
    Evidence.BACKGROUND,
    Evidence.ASSESSMENT,
    Evidence.IMAGE,
    Evidence.SUPPLEMENT,
    Evidence.METHODS,
    Evidence.BODY,
    Evidence.CAPTION,
]


@dataclass
class Sentence:
    text: str
    facts: list[str] = field(default_factory=list)
    evidence: Evidence = Evidence.CAPTION
    label: str = ""
    approximate: bool = False
    #: "fact" (the paper's words), "taught" (model prose that passed checks), "analogy"
    kind: str = "fact"

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "facts": list(self.facts),
            "evidence": self.evidence.value,
            "label": self.label,
            "approximate": self.approximate,
            "kind": self.kind,
        }


def _weakest(book: FactBook, ids: list[str]) -> Evidence:
    kinds = {book.facts[i].evidence for i in ids if i in book.facts}
    for kind in _HEDGE_ORDER:
        if kind in kinds:
            return kind
    return Evidence.CAPTION


def _label(book: FactBook, ids: list[str], evidence: Evidence, kind: str) -> tuple[str, bool]:
    approx = any(book.facts[i].approximate for i in ids if i in book.facts)
    if kind == "analogy":
        return "analogy, not from the paper", False
    probe = next((book.facts[i] for i in ids if i in book.facts and book.facts[i].evidence is evidence), None)
    if probe is None:
        return evidence.value, approx
    return probe.label, approx


def fact_sentence(book: FactBook, fid: str) -> Sentence:
    fact = book.facts[fid]
    return Sentence(
        text=fact.text, facts=[fid], evidence=fact.evidence, label=fact.label,
        approximate=fact.approximate, kind="fact",
    )


def check_sentence(book: FactBook, allowed: set[str], text: str, ids: list[str], *, analogy: bool = False) -> tuple[Optional[Sentence], str]:
    """Accept a model sentence or say exactly why not."""
    text = (text or "").strip()
    ids = [i for i in dict.fromkeys(ids) if i]
    if not text:
        return None, "empty sentence"
    if not ids:
        return None, "cites no fact"
    stray = [i for i in ids if i not in allowed or i not in book.facts]
    if stray:
        return None, f"cites facts outside this step: {', '.join(stray)}"
    if analogy:
        if _numbers(text):
            return None, "an analogy may not contain numbers"
        evidence = Evidence.BACKGROUND
        return Sentence(text=text, facts=ids, evidence=evidence, label="analogy, not from the paper", kind="analogy"), ""
    source = " ".join(book.facts[i].quote or book.facts[i].text for i in ids)
    source += " " + " ".join(book.facts[i].text for i in ids)
    # Teaching may reword (plain language, other registers), so the word-overlap
    # test used for extraction does not apply; the hard checks do: no number,
    # negation, direction, scope or absolute that the cited facts lack.
    problem = _hard_checks(text, source)
    if problem:
        return None, problem
    evidence = _weakest(book, ids)
    label, approx = _label(book, ids, evidence, "taught")
    return Sentence(text=text, facts=ids, evidence=evidence, label=label, approximate=approx, kind="taught"), ""


def _hard_checks(text: str, source: str) -> Optional[str]:
    """The checks that must hold even when wording changes. None means they pass."""
    from .facts import _DOWN, _UP, ABSOLUTE_LANGUAGE, lost_scope

    if _numbers(text) - _numbers(source):
        return f"numbers not in the cited facts: {', '.join(sorted(_numbers(text) - _numbers(source)))}"
    if bool(NEGATIONS.search(text)) != bool(NEGATIONS.search(source)):
        return "negation differs from the cited facts"
    if (_UP.search(text) and not _UP.search(source) and _DOWN.search(source)) or (
        _DOWN.search(text) and not _DOWN.search(source) and _UP.search(source)
    ):
        return "direction differs from the cited facts"
    if lost_scope(text, [source]):
        return f"loses scope: {', '.join(sorted(lost_scope(text, [source])))}"
    if ABSOLUTE_LANGUAGE.search(text) and not ABSOLUTE_LANGUAGE.search(source):
        return "stronger language than the cited facts"
    return None


# --- the step -----------------------------------------------------------------

_PART_NAMES = ("why_it_follows", "design", "shows", "in_one_sentence")


def _sentence_schema(fact_ids: list[str]) -> dict:
    return {
        "type": "object",
        "properties": {
            "text": {"type": "string", "minLength": 3},
            "facts": {"type": "array", "minItems": 1, "maxItems": 4, "items": {"type": "string", "enum": fact_ids}},
        },
        "required": ["text", "facts"],
    }


def _step_schema(fact_ids: list[str], panel_ids: list[str], analogy: bool) -> dict:
    sent = _sentence_schema(fact_ids)
    props: dict[str, Any] = {
        "why_it_follows": {"type": "array", "maxItems": 2, "items": sent},
        "design": {"type": "array", "maxItems": 3, "items": sent},
        "shows": {"type": "array", "maxItems": 4, "items": sent},
        "in_one_sentence": {"type": "array", "maxItems": 1, "items": sent},
    }
    if panel_ids:
        props["callouts"] = {
            "type": "array",
            "maxItems": min(6, len(panel_ids)),
            "items": {
                "type": "object",
                "properties": {
                    "panel_id": {"type": "string", "enum": panel_ids},
                    "look": {"type": "array", "minItems": 1, "maxItems": 2, "items": sent},
                },
                "required": ["panel_id", "look"],
            },
        }
    if analogy:
        props["analogy"] = {"type": "array", "maxItems": 1, "items": sent}
    return {"type": "object", "properties": props, "required": list(props)}


def _fact_lines(book: FactBook, ids: list[str]) -> str:
    out = []
    for fid in ids:
        f = book.facts[fid]
        tag = {"image": " (read from the figure image, approximate)", "assessment": " (our assessment)"}.get(f.evidence.value, "")
        where = f" [{f.about}]" if f.about.startswith(("F", "E", "S", "U", "A")) and ":" in f.about else ""
        out.append(f"[{fid}]{where}{tag} {f.text}")
    return "\n".join(out)


@dataclass
class StepResult:
    data: dict[str, Any]
    problems: list[str]


def _teach_step(
    client: Any,
    analysis: PaperAnalysis,
    claim: ClaimRecord,
    number: int,
    total: int,
    profile: str,
) -> StepResult:
    book = analysis.book
    carrying = [p for p in claim.carrying_panel_ids if p in analysis.panels]
    shown = [p for p in claim.panel_ids if p in analysis.panels][:8]

    panel_facts: dict[str, list[str]] = {}
    for pid in shown:
        ids = [f for f in analysis.panels[pid].facts if f in book.facts]
        panel_facts[pid] = ids
    step_fact_ids: list[str] = []
    for fid in [*claim.statement, *claim.design, *[f for pid in shown for f in panel_facts[pid]], *claim.caveats]:
        if fid not in step_fact_ids:
            step_fact_ids.append(fid)

    problems: list[str] = []
    parts: dict[str, list[Sentence]] = {name: [] for name in _PART_NAMES}
    callouts: dict[str, list[Sentence]] = {}
    analogy: list[Sentence] = []
    status = "facts_only"

    if step_fact_ids:
        allowed = set(step_fact_ids)
        prompt = (
            f"{PROFILES.get(profile, PROFILES['phd'])}\n\n"
            f"Step {number} of {total}. The question this step answers: {claim.question}\n\n"
            f"Facts:\n{_fact_lines(book, step_fact_ids)}\n\n"
            "Write the step. 'why_it_follows': how this finding follows from what came before (only if a "
            "fact says so). 'design': what the authors did. 'callouts': for each figure panel that matters, "
            "one sentence telling the reader what to look at in that panel. 'shows': what the evidence shows. "
            "'in_one_sentence': the finding in one sentence. "
            + ("'analogy': one everyday analogy, no numbers. " if profile == "undergraduate" else "")
            + "Cite fact ids for every sentence."
        )
        schema = _step_schema(step_fact_ids, shown, analogy=profile == "undergraduate")
        try:
            raw = client.complete_json(prompt, schema=schema, task=Task.STEP_WRITEUP, system=SYSTEM, max_tokens=1800)
        except Exception as exc:  # noqa: BLE001 - the step falls back to facts
            raw = {}
            problems.append(f"the model could not write this step ({type(exc).__name__}); showing the paper's own words")
        for name in _PART_NAMES:
            for item in raw.get(name, []) or []:
                sentence, why = check_sentence(book, allowed, item.get("text", ""), item.get("facts", []))
                if sentence:
                    parts[name].append(sentence)
                else:
                    problems.append(f"dropped a sentence ({why}): {str(item.get('text', ''))[:80]}")
        for item in raw.get("callouts", []) or []:
            pid = item.get("panel_id")
            kept = []
            for s in item.get("look", []) or []:
                about_panel = [f for f in s.get("facts", []) if book.facts.get(f) and book.facts[f].about == pid]
                if not about_panel:
                    problems.append(f"dropped a callout sentence for {pid}: cites nothing about that panel")
                    continue
                sentence, why = check_sentence(book, allowed, s.get("text", ""), s.get("facts", []))
                if sentence:
                    kept.append(sentence)
                else:
                    problems.append(f"dropped a callout sentence for {pid} ({why})")
            if kept:
                callouts.setdefault(pid, []).extend(kept)
        for item in raw.get("analogy", []) or []:
            sentence, why = check_sentence(book, allowed, item.get("text", ""), item.get("facts", []), analogy=True)
            if sentence:
                analogy.append(sentence)
        if any(parts[n] for n in _PART_NAMES) or callouts:
            status = "taught"

    # Fallbacks in the paper's own words, so no part is empty or invented.
    if not parts["design"]:
        parts["design"] = [fact_sentence(book, f) for f in claim.design]
    if not parts["shows"]:
        parts["shows"] = [
            fact_sentence(book, f)
            for pid in carrying
            for f in panel_facts.get(pid, [])
            if book.facts[f].field in {"shows", "direction", "variable", "conditions"}
        ][:5]
    if not parts["in_one_sentence"]:
        parts["in_one_sentence"] = [fact_sentence(book, f) for f in claim.statement]
    for pid in shown:
        if pid not in callouts:
            captions = [f for f in panel_facts[pid] if book.facts[f].field == "caption"]
            if captions:
                callouts[pid] = [fact_sentence(book, captions[0])]
            elif panel_facts[pid]:
                callouts[pid] = [fact_sentence(book, panel_facts[pid][0])]

    stats_ids = [
        f for pid in shown for f in panel_facts[pid] if book.facts[f].field in {"n", "statistics"}
    ]
    n_and_stats = [fact_sentence(book, f) for f in dict.fromkeys(stats_ids)]
    caveats = [fact_sentence(book, f) for f in claim.caveats if f in book.facts]

    # Figures this step draws, with numbered callouts in reading order.
    figures: list[dict[str, Any]] = []
    n = 0
    for key in analysis.figure_order:
        in_fig = [pid for pid in shown if analysis.panels[pid].figure_key == key and pid in callouts]
        if not in_fig:
            continue
        entries = []
        for pid in in_fig:
            n += 1
            entries.append({"n": n, "panel_id": pid, "look": [s.to_dict() for s in callouts[pid]]})
        figures.append({"key": key, "label": analysis.figure_labels.get(key, key), "callouts": entries})

    return StepResult(
        data={
            "number": number,
            "total": total,
            "claim_id": claim.id,
            "question": claim.question,
            "question_facts": list(claim.statement),
            "status": status,
            "why_it_follows": [s.to_dict() for s in parts["why_it_follows"]],
            "design": [s.to_dict() for s in parts["design"]],
            "figures": figures,
            "shows": [s.to_dict() for s in parts["shows"]],
            "n_and_stats": [s.to_dict() for s in n_and_stats],
            "caveats": [s.to_dict() for s in caveats],
            "in_one_sentence": [s.to_dict() for s in parts["in_one_sentence"]],
            "analogy": [s.to_dict() for s in analogy],
            "panel_ids": shown,
            "problems": problems,
        },
        problems=problems,
    )


def _other_panels_claim(analysis: PaperAnalysis) -> Optional[ClaimRecord]:
    orphans = [pid for pid, p in analysis.panels.items() if p.claim_id is None]
    if not orphans:
        return None
    return ClaimRecord(
        id="other",
        question="What do the remaining figure panels show, which the paper's text does not discuss?",
        statement=[],
        panel_ids=orphans,
        carrying_panel_ids=orphans,
    )


# --- the whole walkthrough ------------------------------------------------------


def teach(
    analysis: PaperAnalysis,
    client: Any,
    profile: str = "phd",
    *,
    progress: Progress = _quiet,
    on_step: Optional[Callable[[list[dict[str, Any]]], None]] = None,
) -> dict[str, Any]:
    """Teach the analysed paper to one kind of reader. Returns the contract's `walkthrough`.

    ``on_step`` receives the steps finished so far after each one, so a reader
    can start on step 1 while the rest are still being written.
    """
    profile = profile if profile in PROFILES else "phd"
    book = analysis.book
    problems: list[str] = []

    # Triage: the paper's own words (what / why / how).
    triage = {
        name: [fact_sentence(book, f).to_dict() for f in analysis.triage.get(name, []) if f in book.facts]
        for name in ("what", "why", "how")
    }

    # Terms the paper defines itself, in its own words.
    need = [
        {"term": t.term, "explanation": [fact_sentence(book, t.fact).to_dict()]}
        for t in analysis.terms
        if t.fact in book.facts
    ][:12]

    claims = list(analysis.claims)
    other = _other_panels_claim(analysis)
    total = len(claims) + (1 if other else 0)
    steps: list[dict[str, Any]] = []
    for i, claim in enumerate(claims, start=1):
        progress("teaching", i - 1, total, f"step {i} of {total}")
        result = _teach_step(client, analysis, claim, i, total, profile)
        steps.append(result.data)
        problems.extend(f"step {i}: {p}" for p in result.problems)
        if on_step is not None:
            on_step(list(steps))
    if other:
        progress("teaching", len(claims), total, "the remaining panels")
        steps.append(_other_step(analysis, other, len(claims) + 1, total))
    progress("teaching", total, total, "done")

    coverage = _coverage(analysis, steps)

    assessment_ids: list[str] = []
    for claim in claims:
        for f in claim.caveats:
            if f in book.facts and f not in assessment_ids:
                assessment_ids.append(f)

    walkthrough = {
        "profile": profile,
        "triage": triage,
        "central": fact_sentence(book, analysis.central).to_dict() if analysis.central in book.facts else None,
        "need_to_know": need,
        "steps": steps,
        "coverage": coverage,
        "assessment": [fact_sentence(book, f).to_dict() for f in assessment_ids],
        "problems": problems,
    }
    walkthrough["markdown"] = render_markdown(analysis, walkthrough)
    return walkthrough


def _other_step(analysis: PaperAnalysis, claim: ClaimRecord, number: int, total: int) -> dict[str, Any]:
    book = analysis.book
    figures: list[dict[str, Any]] = []
    n = 0
    for key in analysis.figure_order:
        pids = [p for p in claim.panel_ids if analysis.panels[p].figure_key == key]
        entries = []
        for pid in pids:
            facts = [f for f in analysis.panels[pid].facts if f in book.facts]
            if not facts:
                continue
            n += 1
            entries.append({"n": n, "panel_id": pid, "look": [fact_sentence(book, f).to_dict() for f in facts[:3]]})
        if entries:
            figures.append({"key": key, "label": analysis.figure_labels.get(key, key), "callouts": entries})
    return {
        "number": number, "total": total, "claim_id": "other", "question": claim.question, "question_facts": [],
        "status": "facts_only", "why_it_follows": [], "design": [], "figures": figures, "shows": [],
        "n_and_stats": [], "caveats": [], "in_one_sentence": [], "analogy": [],
        "panel_ids": claim.panel_ids, "problems": [],
    }


def _coverage(analysis: PaperAnalysis, steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Exactly one status per panel in the plan. The denominator is the plan."""
    in_step: dict[str, int] = {}
    for step in steps:
        for fig in step["figures"]:
            for c in fig["callouts"]:
                in_step.setdefault(c["panel_id"], step["number"])
    out = []
    book = analysis.book
    for key in analysis.figure_order:
        for pid, rec in analysis.panels.items():
            if rec.figure_key != key:
                continue
            kinds = {book.facts[f].field for f in rec.facts if f in book.facts}
            substantive = bool(kinds & {"shows", "direction", "variable", "conditions", "plot_type", "image_text"})
            if rec.status == "failed":
                status, reason = "failed", rec.reason
            elif rec.claim_id is None:
                status, reason = "not_in_any_claim", "the paper's text does not discuss this panel; shown from its caption"
            elif pid not in in_step:
                status, reason = "read_not_taught", "read, but nothing could be taught that passed the checks"
            elif substantive:
                status, reason = "explained", ""
            else:
                status, reason = "caption_only", "only its caption and statistics are available"
            out.append({"panel_id": pid, "status": status, "step": in_step.get(pid), "reason": reason})
    return out


# --- plain text -----------------------------------------------------------------


def _s(sentences: list[dict[str, Any]]) -> str:
    return " ".join(
        f"{x['text']} _[{x['label']}]_" for x in sentences
    )


def render_markdown(analysis: PaperAnalysis, w: dict[str, Any]) -> str:
    lines = [f"# {analysis.title or analysis.paper_id}", ""]
    for gap in analysis.gaps:
        lines.append(f"> **Missing material:** {gap['detail']}")
    if analysis.gaps:
        lines.append("")
    for name, heading in (("what", "What this paper is about"), ("why", "Why it matters"), ("how", "How they did it")):
        if w["triage"].get(name):
            lines += [f"## {heading}", _s(w["triage"][name]), ""]
    if w["need_to_know"]:
        lines.append("## What you need to know first")
        for t in w["need_to_know"]:
            lines.append(f"- **{t['term']}**: {_s(t['explanation'])}")
        lines.append("")
    for step in w["steps"]:
        lines += [f"## Step {step['number']} of {step['total']}: {step['question']}", ""]
        for key, heading in (("why_it_follows", "Why this follows"), ("design", "What they did")):
            if step[key]:
                lines += [f"**{heading}.** {_s(step[key])}", ""]
        for fig in step["figures"]:
            lines.append(f"**{fig['label']}**")
            for c in fig["callouts"]:
                lines.append(f"- ({c['n']}) {c['panel_id']}: {_s(c['look'])}")
            lines.append("")
        for key, heading in (("shows", "What it shows"), ("n_and_stats", "Sample size and statistics"), ("caveats", "Caveats (our assessment)"), ("in_one_sentence", "In one sentence")):
            if step[key]:
                lines += [f"**{heading}.** {_s(step[key])}", ""]
    lines.append("## Coverage")
    for c in w["coverage"]:
        lines.append(f"- {c['panel_id']}: {c['status']}" + (f" (step {c['step']})" if c["step"] else "") + (f" — {c['reason']}" if c["reason"] else ""))
    explained = sum(1 for c in w["coverage"] if c["status"] == "explained")
    lines.append(f"\n{explained} of {len(w['coverage'])} panels explained.")
    return "\n".join(lines)


# --- "I didn't get this" ------------------------------------------------------------

EXPLAIN_SYSTEM = (
    "A reader did not understand part of a scientific paper. Explain the same content again, more "
    "simply, using ONLY the numbered facts given. Every sentence must list the fact ids it rests on. "
    "Never add a number, species, cause, mechanism or result the facts do not contain. You may add at "
    "most one analogy; mark it as an analogy, and an analogy may contain no numbers and no claims "
    "about the paper. At most 4 sentences, each under 25 words."
)


def explain(book: FactBook, fact_ids: list[str], client: Any, profile: str = "undergraduate") -> dict[str, Any]:
    """Re-explain the given facts more simply. Never adds content: each sentence
    passes the same checks as the walkthrough, and if none pass the reader gets
    the paper's own words with a plain note saying so."""
    ids = [f for f in dict.fromkeys(fact_ids) if f in book.facts][:8]
    if not ids:
        return {"sentences": [], "note": "There is nothing stored for this part to explain."}
    plain = [fact_sentence(book, f).to_dict() for f in ids]
    schema = {
        "type": "object",
        "properties": {
            "sentences": {
                "type": "array",
                "minItems": 1,
                "maxItems": 5,
                "items": {
                    "type": "object",
                    "properties": {
                        **_sentence_schema(ids)["properties"],
                        "analogy": {"type": "boolean"},
                    },
                    "required": ["text", "facts", "analogy"],
                },
            }
        },
        "required": ["sentences"],
    }
    level = PROFILES.get(profile, PROFILES["undergraduate"])
    prompt = f"{level}\n\nThe facts:\n{_fact_lines(book, ids)}\n\nExplain them again, more simply."
    try:
        raw = client.complete_json(prompt, schema=schema, task=Task.STEP_WRITEUP, system=EXPLAIN_SYSTEM, max_tokens=700)
    except Exception as exc:  # noqa: BLE001 - the reader still gets the paper's words
        return {"sentences": plain, "note": f"A simpler version could not be written just now ({type(exc).__name__}); here is what the paper says."}
    kept, analogies = [], 0
    for item in raw.get("sentences", []):
        analogy = bool(item.get("analogy")) and analogies == 0
        sentence, _why = check_sentence(book, set(ids), item.get("text", ""), item.get("facts", []), analogy=analogy)
        if sentence is not None:
            analogies += analogy
            kept.append(sentence.to_dict())
    if not kept:
        return {"sentences": plain, "note": "A simpler wording would have changed what the paper says, so here are its own words."}
    return {"sentences": kept, "note": ""}
