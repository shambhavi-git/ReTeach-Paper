"""Analyse a paper: from a prepared plan to verified facts, claims and coverage.

This replaces the analysis pass the 2026-12-04 audit found broken
(docs/AUDIT-2026-12-04.md). Its rules, in the audit's order of importance:

  1. **Ids, never labels.** Every panel is ``F2:c`` (or ``F2:*`` for a figure
     taught whole). Claims link to panels by parsing the figure references in
     the very sentences they cite, so a claim can only be attached to a figure
     its own words point at.
  2. **Nothing unverified exists.** Everything a model says is entered into a
     :class:`~reteach.facts.FactBook`, which keeps it only with a real span, a
     verbatim quote and a grounded paraphrase. What fails is recorded in
     ``dropped``, never silently lost and never shown.
  3. **Coverage comes from the plan.** Every panel id in the plan ends with a
     status. A panel whose reading failed is "failed", not absent.
  4. **Shaped for small models.** Span ids and panel ids are offered as schema
     enums, so a model cannot cite what does not exist. Code does what code
     can: statistics, n, abbreviations and figure references are extracted
     without a model. Long sections are split into chunks, never truncated.

Nothing here writes prose for the reader. That is ``tutor.py``, and it can
only cite the facts this module produced.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Optional, Sequence

from .facts import Fact, FactBook, quote_in_order, _numbers
from .llm import Image, Task, Tier
from .model import Paper, SectionKind, Span
from .pipeline import PanelTask, WalkthroughPlan
from .verify import Evidence

Progress = Callable[[str, int, int, str], None]


def _quiet(stage: str, done: int, total: int, note: str) -> None:
    return None


# --- result types -------------------------------------------------------------


@dataclass
class ClaimRecord:
    id: str
    question: str
    statement: list[str]  # fact ids
    panel_ids: list[str] = field(default_factory=list)
    carrying_panel_ids: list[str] = field(default_factory=list)
    design: list[str] = field(default_factory=list)
    caveats: list[str] = field(default_factory=list)
    span_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass
class PanelRecord:
    id: str
    figure_key: str
    figure_label: Optional[str]
    label: str
    #: read | caption_only | refused | failed
    status: str = "caption_only"
    reason: str = ""
    claim_id: Optional[str] = None
    facts: list[str] = field(default_factory=list)
    located: bool = False

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass
class TermRecord:
    term: str
    long: str
    fact: str

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass
class PaperAnalysis:
    """Everything known about one paper, checked and serialisable.

    Teaching reads this and nothing else: no plan, no Paper. A stored analysis
    can therefore be taught again to any reader without re-reading the paper.
    """

    paper_id: str
    title: str
    book: FactBook
    claims: list[ClaimRecord] = field(default_factory=list)
    panels: dict[str, PanelRecord] = field(default_factory=dict)
    terms: list[TermRecord] = field(default_factory=list)
    triage: dict[str, list[str]] = field(default_factory=dict)
    central: Optional[str] = None
    problems: list[str] = field(default_factory=list)
    gaps: list[dict[str, str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    supplementary: list[dict[str, Any]] = field(default_factory=list)
    figure_order: list[str] = field(default_factory=list)
    figure_labels: dict[str, str] = field(default_factory=dict)

    def orphan_panel_ids(self) -> list[str]:
        return [pid for pid, p in self.panels.items() if p.claim_id is None]

    def to_dict(self) -> dict[str, Any]:
        return {
            "claims": [c.to_dict() for c in self.claims],
            "panels": {k: v.to_dict() for k, v in self.panels.items()},
            "terms": [t.to_dict() for t in self.terms],
            "triage": self.triage,
            "central": self.central,
            "dropped": [d.to_dict() for d in self.book.dropped],
        }


# --- prompts and schemas ------------------------------------------------------

SYSTEM = (
    "You extract statements from a scientific paper. You may only use the numbered "
    "sentences you are given. Every item you return must quote the paper word for word "
    "and name the sentence id it came from. Never add background knowledge, never guess "
    "numbers, never merge two sentences into one claim. If the sentences do not say "
    "something, return nothing for it."
)

_MAX_CHUNK_CHARS = 5200


def _tagged(spans: Iterable[Span]) -> str:
    return "\n".join(f"[{s.id}] {s.text}" for s in spans)


def _ask(client: Any, prompt: str, schema: dict, *, task: Task, images: Optional[Sequence[Image]] = None, max_tokens: int = 1500) -> Any:
    return client.complete_json(
        prompt,
        schema=schema,
        task=task,
        images=list(images) if images else None,
        system=SYSTEM,
        max_tokens=max_tokens,
    )


def _span_enum(spans: Iterable[Span]) -> list[str]:
    return [s.id for s in spans]


def _item_schema(span_ids: list[str], extra: Optional[dict] = None, required_extra: Sequence[str] = ()) -> dict:
    props: dict[str, Any] = {
        "text": {"type": "string", "minLength": 3},
        "quote": {"type": "string", "minLength": 8},
        "span_id": {"type": "string", "enum": span_ids},
    }
    props.update(extra or {})
    return {
        "type": "object",
        "properties": props,
        "required": ["text", "quote", "span_id", *required_extra],
    }


# --- deterministic extraction -------------------------------------------------


def _deterministic_panel_facts(book: FactBook, task: PanelTask, all_labels: Sequence[str]) -> list[str]:
    """Caption, n, statistics and test facts that need no model at all."""
    from .extract import assign_shared_caption, statistics_facts

    ids: list[str] = []
    about = task.id

    for span in task.caption_spans:
        fid = book.from_span(span.id, about=about, field="caption")
        if fid:
            ids.append(fid)

    # Shared-caption clauses go to the panels they name; clauses naming none are
    # figure-wide and are attached to the figure, never to a guessed panel.
    labels = [l for l in all_labels if l != "*"]
    for span in task.shared_spans:
        assigned = assign_shared_caption(span.text, labels)
        for key, clauses in assigned.items():
            target = about if key == task.panel_label else None
            figure_wide = key is None
            if not (target or figure_wide):
                continue
            about_id = about if target else f"{task.figure_key}:*"
            for clause in clauses:
                fid = book.from_span(span.id, about=about_id, field="statistics", text=clause)
                if fid and fid not in ids and target:
                    ids.append(fid)

    seen: set[tuple[str, str]] = set()
    for span in [*task.caption_spans, *task.body_spans]:
        for stat in statistics_facts(span.id, span.text):
            key = (stat.kind, stat.text.lower())
            if key in seen:
                continue
            seen.add(key)
            fid = book.from_span(
                span.id, about=about, field="n" if stat.kind == "n" else "statistics", text=stat.text
            )
            if fid and fid not in ids:
                ids.append(fid)
    return ids


# --- panel reading ------------------------------------------------------------

_PANEL_FIELDS = ["shows", "variable", "conditions", "direction"]


def _figure_read(
    client: Any,
    book: FactBook,
    tasks: list[PanelTask],
) -> dict[str, list[str]]:
    """Ask for what each panel of one figure shows, in one call.

    One call per figure (a handful of panels) instead of one per panel: the
    caption and the citing sentences are shared, so the prompt is read once.
    """
    out: dict[str, list[str]] = {t.id: [] for t in tasks}
    if not tasks:
        return out

    context: list[Span] = []
    seen: set[str] = set()
    for task in tasks:
        for span in [*task.caption_spans, *task.shared_spans, *task.body_spans]:
            if span.id not in seen:
                seen.add(span.id)
                context.append(span)
    if not context:
        return out

    panel_ids = [t.id for t in tasks]
    prompt = (
        "These are the numbered sentences from one figure's caption and from the paper's text "
        "about that figure:\n\n"
        f"{_tagged(context)}\n\n"
        "For each panel, list what the sentences say it shows: what is measured or shown "
        "('shows'), the variable on its axes ('variable'), the groups or conditions compared "
        "('conditions'), and the direction of any result ('direction'). Only include a field "
        "if a sentence states it. Return an empty list if nothing is stated.\n"
        f"Panels: {', '.join(panel_ids)}"
    )
    schema = {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "maxItems": 5 * len(tasks) + 2,
                "items": _item_schema(
                    _span_enum(context),
                    {
                        "panel_id": {"type": "string", "enum": panel_ids},
                        "field": {"type": "string", "enum": _PANEL_FIELDS},
                    },
                    required_extra=("panel_id", "field"),
                ),
            }
        },
        "required": ["items"],
    }
    raw = _ask(client, prompt, schema, task=Task.PANEL_READ, max_tokens=1800)
    for item in raw.get("items", []):
        fid = book.from_model(
            text=item["text"],
            quote=item["quote"],
            span_ids=[item["span_id"]],
            about=item["panel_id"],
            field=item["field"],
        )
        if fid and fid not in out[item["panel_id"]]:
            out[item["panel_id"]].append(fid)
    return out


def _crop(task: PanelTask, work: Path) -> Optional[Path]:
    """The panel's own pixels when it was located; None when it was not."""
    if not (task.located and task.bbox and task.image_path):
        return None
    try:
        from PIL import Image as PILImage

        with PILImage.open(task.image_path) as im:
            l, t, r, b = task.bbox
            pad = int(0.02 * max(im.size))
            box = (max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad))
            out = work / f"{re.sub(r'[^A-Za-z0-9]+', '_', task.id)}.png"
            im.crop(box).save(out)
            return out
    except Exception:  # noqa: BLE001
        return None


def _image_read(client: Any, book: FactBook, task: PanelTask, image_path: Path) -> list[str]:
    """What is printed in the panel and what kind of plot it is. No values."""
    prompt = (
        "This is one panel of a scientific figure. Do not interpret it. Report only: "
        "(1) the kind of plot or image (for example bar chart, line plot, microscopy image, "
        "schematic, heat map), and (2) the words printed in it: axis titles, units, group "
        "names, legend entries. Do not report any numbers you estimate."
    )
    schema = {
        "type": "object",
        "properties": {
            "plot_type": {"type": "string"},
            "printed_text": {"type": "array", "maxItems": 10, "items": {"type": "string"}},
        },
        "required": ["plot_type", "printed_text"],
    }
    raw = _ask(client, prompt, schema, task=Task.PANEL_READ, images=[Image.from_path(image_path, label=task.id)], max_tokens=400)
    ids: list[str] = []
    plot = str(raw.get("plot_type", "")).strip()
    if plot:
        fid = book.from_image(text=f"The panel looks like a {plot}.", about=task.id, field="plot_type")
        if fid:
            ids.append(fid)
    printed = [str(t).strip() for t in raw.get("printed_text", []) if str(t).strip()]
    if printed:
        fid = book.from_image(
            text="Text printed in the panel: " + "; ".join(printed) + ".", about=task.id, field="image_text"
        )
        if fid:
            ids.append(fid)
    return ids


# --- claims -------------------------------------------------------------------


def _chunks(paper: Paper) -> list[list[Span]]:
    """Results (or, failing that, the other body sections) in chunks of whole
    sentences, each short enough for a small model. Nothing is cut off."""
    kinds = [SectionKind.RESULTS]
    sections = [s for kind in kinds for s in paper.sections_of(kind)]
    chunks: list[list[Span]] = []
    for section in sections:
        current: list[Span] = []
        size = 0
        for span in section.spans:
            if current and size + len(span.text) > _MAX_CHUNK_CHARS:
                chunks.append(current)
                current, size = [], 0
            current.append(span)
            size += len(span.text) + 8
        if current:
            chunks.append(current)
    return chunks


def _extract_claims(
    client: Any,
    book: FactBook,
    chunk: list[Span],
    next_id: Callable[[], str],
) -> list[tuple[str, str, str]]:
    """(claim id, fact id, question) for each claim found in one chunk."""
    prompt = (
        "Here are consecutive numbered sentences from the Results of a paper:\n\n"
        f"{_tagged(chunk)}\n\n"
        "List the findings the authors report as results (not methods, not background). For "
        "each: 'question' is the short question the finding answers; 'text' states the finding; "
        "'quote' is the exact words of the sentence that state it; 'span_id' is that sentence's id. "
        "One finding per item, at most 6, in the order they appear."
    )
    schema = {
        "type": "object",
        "properties": {
            "claims": {
                "type": "array",
                "maxItems": 6,
                "items": _item_schema(_span_enum(chunk), {"question": {"type": "string", "minLength": 5}}, ("question",)),
            }
        },
        "required": ["claims"],
    }
    raw = _ask(client, prompt, schema, task=Task.ARGUMENT_MAP, max_tokens=1800)
    found: list[tuple[str, str, str]] = []
    for item in raw.get("claims", []):
        cid = next_id()
        fid = book.from_model(
            text=item["text"], quote=item["quote"], span_ids=[item["span_id"]], about=f"claim:{cid}", field="claim"
        )
        if not fid:
            continue
        question = item["question"].strip()
        # A question may not smuggle in numbers the finding does not contain.
        fact = book.facts[fid]
        if _numbers(question) - _numbers(fact.quote or fact.text):
            question = "What does the paper report here?"
        found.append((cid, fid, question))
    return found


def _panels_cited(paper_spans: dict[str, Span], span_ids: Iterable[str], known: dict[str, list[str]]) -> list[str]:
    from .refs import find_figure_refs, resolve

    refs = []
    for sid in span_ids:
        span = paper_spans.get(sid)
        if span:
            refs.extend(find_figure_refs(span.text))
    resolved, _unresolved = resolve(refs, known)
    return list(dict.fromkeys(resolved))


# --- the pass -----------------------------------------------------------------


def _image_policy() -> str:
    return os.environ.get("RETEACH_IMAGES", "panels").strip().lower()


def _cover_unclaimed(book: FactBook, analysis: PaperAnalysis, by_figure: dict, claimed: dict[str, str], next_id) -> None:
    """Full coverage: a figure whose panels no claim reached still gets taught,
    as its own step from its own caption. Never silently skipped."""
    for key in analysis.figure_order:
        left = [t.id for t in by_figure[key] if t.id in analysis.panels and t.id not in claimed]
        first = next((t for t in by_figure[key] if t.caption_spans), None)
        if not left or not first:
            continue
        cid = next_id()
        fid = book.from_span(first.caption_spans[0].id, about=f"claim:{cid}", field="claim")
        if not fid:
            continue
        analysis.claims.append(
            ClaimRecord(
                id=cid,
                question=f"What does {analysis.figure_labels[key]} show?",
                statement=[fid],
                panel_ids=left,
                carrying_panel_ids=left,
                span_ids=list(book.facts[fid].span_ids),
            )
        )
        for pid in left:
            claimed[pid] = cid


def analyse(
    plan: WalkthroughPlan,
    client: Any,
    *,
    progress: Progress = _quiet,
    work: Optional[Path] = None,
) -> PaperAnalysis:
    """Read the whole paper into a :class:`PaperAnalysis`. Never raises for one bad call."""
    paper = plan.paper
    book = FactBook(paper)
    spans = book.spans
    analysis = PaperAnalysis(paper_id=paper.id, title=paper.title, book=book)
    analysis.gaps = [{"kind": g.kind, "detail": g.detail} for g in paper.gaps]
    analysis.warnings = list(plan.warnings)
    analysis.supplementary = [
        {"label": s.label, "description": s.description, "available": s.available} for s in paper.supplementary
    ]
    work = work or Path(".")

    tasks = [p for ft in plan.figures for p in ft.panels]
    by_figure: dict[str, list[PanelTask]] = {}
    for task in tasks:
        by_figure.setdefault(task.figure_key, []).append(task)
        analysis.figure_labels[task.figure_key] = task.figure_label or task.figure_key
        if task.figure_key not in analysis.figure_order:
            analysis.figure_order.append(task.figure_key)
        analysis.panels[task.id] = PanelRecord(
            id=task.id,
            figure_key=task.figure_key,
            figure_label=task.figure_label,
            label=task.panel_label,
            located=task.located,
        )
    known = {
        key: [t.panel_label for t in ts if not t.whole_figure] for key, ts in by_figure.items()
    }

    def record_error(what: str, exc: BaseException) -> None:
        analysis.problems.append(f"{what}: {type(exc).__name__}: {exc}")

    # 1. Deterministic facts for every panel: captions, n, tests.
    progress("facts", 0, len(tasks), "collecting what the captions state")
    for task in tasks:
        labels = [t.panel_label for t in by_figure[task.figure_key]]
        analysis.panels[task.id].facts.extend(_deterministic_panel_facts(book, task, labels))

    # 2. What each figure's panels show, one call per few panels.
    figures = list(by_figure.items())
    batch = 5
    jobs = [(key, ts[i : i + batch]) for key, ts in figures for i in range(0, len(ts), batch)]
    for n, (key, ts) in enumerate(jobs, start=1):
        progress("panels", n - 1, len(jobs), f"reading {analysis.figure_labels.get(key, key)}")
        try:
            got = _figure_read(client, book, ts)
            for task in ts:
                rec = analysis.panels[task.id]
                for fid in got.get(task.id, []):
                    if fid not in rec.facts:
                        rec.facts.append(fid)
                rec.status = "read" if got.get(task.id) else "caption_only"
                if not got.get(task.id):
                    rec.reason = "the text and caption say nothing the reading could cite for this panel"
        except Exception as exc:  # noqa: BLE001 - one figure failing must not end the paper
            record_error(f"reading {analysis.figure_labels.get(key, key)}", exc)
            for task in ts:
                rec = analysis.panels[task.id]
                rec.status = "failed"
                rec.reason = f"the model could not read this figure ({type(exc).__name__})"
    progress("panels", len(jobs), len(jobs), "figures read")

    # 3. What is printed in each panel (image), within the image policy.
    policy = _image_policy()
    if policy != "none":
        image_tasks = [
            (t, _crop(t, work)) for t in tasks if policy == "all" or (t.located and t.bbox)
        ]
        image_tasks = [(t, p) for t, p in image_tasks if p is not None or (policy == "all" and t.image_path)]
        for n, (task, crop) in enumerate(image_tasks, start=1):
            progress("images", n - 1, len(image_tasks), f"looking at {task.id}")
            path = crop or Path(task.image_path or "")
            if not path.exists():
                continue
            try:
                for fid in _image_read(client, book, task, path):
                    analysis.panels[task.id].facts.append(fid)
            except Exception as exc:  # noqa: BLE001
                record_error(f"image of {task.id}", exc)

    # 4. Claims.
    progress("claims", 0, 1, "finding the paper's claims")
    counter = {"n": 0}

    def next_id() -> str:
        counter["n"] += 1
        return f"c{counter['n']}"

    raw_claims: list[tuple[str, str, str]] = []
    chunks = _chunks(paper)
    narrative_missing = any(g.kind == "missing_narrative" for g in paper.gaps) or not chunks
    if not narrative_missing:
        for n, chunk in enumerate(chunks, start=1):
            progress("claims", n - 1, len(chunks), f"claims, part {n} of {len(chunks)}")
            try:
                raw_claims.extend(_extract_claims(client, book, chunk, next_id))
            except Exception as exc:  # noqa: BLE001
                record_error(f"claims, part {n}", exc)
                analysis.gaps.append(
                    {"kind": "claims_part_failed", "detail": f"part {n} of the Results could not be read into claims"}
                )
    if not raw_claims:
        # No Results prose (or nothing extracted): one claim per figure, stated
        # by the figure's own caption title. Said so, never disguised.
        analysis.gaps.append(
            {
                "kind": "claims_from_captions",
                "detail": "The claims below are taken from figure captions, because no Results prose could be read.",
            }
        )
        for key in analysis.figure_order:
            first = next((t for t in by_figure[key] if t.caption_spans), None)
            if not first:
                continue
            cid = next_id()
            fid = book.from_span(first.caption_spans[0].id, about=f"claim:{cid}", field="claim")
            if fid:
                raw_claims.append((cid, fid, f"What does {analysis.figure_labels[key]} show?"))

    # 5. Link claims to panels through the figure references in their own sentences.
    claimed: dict[str, str] = {}
    for cid, fid, question in raw_claims:
        fact = book.facts[fid]
        carrying = _panels_cited(spans, fact.span_ids, known)
        if narrative_missing or not carrying:
            key_guess = next((k for k in analysis.figure_order if fid and spans[fact.span_ids[0]].figure_label == analysis.figure_labels.get(k)), None)
            if key_guess:
                carrying = [t.id for t in by_figure[key_guess]]
        carrying = [p for p in carrying if p in analysis.panels]
        # Supporting panels: cited in the sentences next to this claim's.
        neighbours: list[str] = []
        for sid in fact.span_ids:
            neighbours.extend(_neighbour_ids(paper, sid, 2))
        supporting = [p for p in _panels_cited(spans, neighbours, known) if p not in carrying and p in analysis.panels]
        record = ClaimRecord(
            id=cid,
            question=question,
            statement=[fid],
            panel_ids=[*carrying, *supporting],
            carrying_panel_ids=carrying,
            span_ids=list(fact.span_ids),
        )
        analysis.claims.append(record)
        for pid in record.panel_ids:
            claimed.setdefault(pid, cid)
    _cover_unclaimed(book, analysis, by_figure, claimed, next_id)
    for pid, cid in claimed.items():
        analysis.panels[pid].claim_id = cid
    progress("claims", 1, 1, "claims found")

    # 6. How each claim's experiment was done (Methods), and caveats.
    for n, claim in enumerate(analysis.claims, start=1):
        progress("design", n - 1, len(analysis.claims), f"methods for claim {n}")
        try:
            claim.design = _design(client, book, claim, tasks)
        except Exception as exc:  # noqa: BLE001
            record_error(f"methods for {claim.id}", exc)
        claim.caveats = _deterministic_caveats(book, claim, analysis)
    progress("design", len(analysis.claims), len(analysis.claims), "methods read")

    # 7. Triage and the central claim, from the abstract.
    progress("triage", 0, 1, "reading the abstract")
    try:
        _triage(client, book, paper, analysis)
    except Exception as exc:  # noqa: BLE001
        record_error("triage", exc)

    # 8. Terms the paper itself defines.
    _terms(book, paper, analysis)

    analysis.problems.extend(
        f"dropped ({d.field or 'fact'}): {d.problem}" for d in book.dropped[:20]
    )
    return analysis


def _neighbour_ids(paper: Paper, span_id: str, radius: int) -> list[str]:
    for section in paper.sections:
        ids = [s.id for s in section.spans]
        if span_id in ids:
            i = ids.index(span_id)
            return [ids[j] for j in range(max(0, i - radius), min(len(ids), i + radius + 1)) if ids[j] != span_id]
    return []


def _design(client: Any, book: FactBook, claim: ClaimRecord, tasks: list[PanelTask]) -> list[str]:
    by_id = {t.id: t for t in tasks}
    methods: dict[str, Span] = {}
    for pid in claim.carrying_panel_ids:
        task = by_id.get(pid)
        if task:
            for span in task.methods_spans:
                methods.setdefault(span.id, span)
    ordered = list(methods.values())[:18]
    if not ordered:
        return []
    prompt = (
        "These numbered sentences are from the Methods of a paper:\n\n"
        f"{_tagged(ordered)}\n\n"
        "The experiment of interest tested this finding:\n"
        f"{book.facts[claim.statement[0]].text}\n\n"
        "List, in order, up to 4 sentences that say how this experiment was done (animals or "
        "samples, manipulation, measurement). 'quote' is the exact words, 'span_id' its id."
    )
    schema = {
        "type": "object",
        "properties": {"steps": {"type": "array", "maxItems": 4, "items": _item_schema(_span_enum(ordered))}},
        "required": ["steps"],
    }
    raw = _ask(client, prompt, schema, task=Task.STEP_WRITEUP, max_tokens=900)
    out = []
    for item in raw.get("steps", []):
        fid = book.from_model(
            text=item["text"], quote=item["quote"], span_ids=[item["span_id"]], about=f"claim:{claim.id}", field="design"
        )
        if fid and fid not in out:
            out.append(fid)
    return out


def _deterministic_caveats(book: FactBook, claim: ClaimRecord, analysis: PaperAnalysis) -> list[str]:
    """What the text does not state, found by code: stated as absence, never guessed."""
    out: list[str] = []
    for pid in claim.carrying_panel_ids:
        rec = analysis.panels[pid]
        fields = {book.facts[f].field for f in rec.facts if f in book.facts}
        panel_part = "" if rec.label == "*" else rec.label
        label = f"{analysis.figure_labels.get(rec.figure_key, rec.figure_key)} {panel_part}".strip()
        if "n" not in fields:
            fid = book.assessment_from_facts(
                text=f"The sample size (n) for {label} is not stated in the caption or the text we hold.",
                reasoning="No 'n = …' statement was found in this panel's caption or citing sentences.",
                about=pid,
            )
            if fid:
                out.append(fid)
        if "statistics" not in fields:
            fid = book.assessment_from_facts(
                text=f"No statistical test is named for {label} in the caption or the text we hold.",
                reasoning="No test name or P value was found in this panel's caption or citing sentences.",
                about=pid,
            )
            if fid:
                out.append(fid)
    return list(dict.fromkeys(out))


def _triage(client: Any, book: FactBook, paper: Paper, analysis: PaperAnalysis) -> None:
    abstract = [s for sec in paper.sections_of(SectionKind.ABSTRACT) for s in sec.spans]
    intro = [s for sec in paper.sections_of(SectionKind.INTRO) for s in sec.spans][:8]
    spans = [*abstract, *intro]
    if not spans:
        return
    prompt = (
        "Numbered sentences from a paper's abstract and introduction:\n\n"
        f"{_tagged(spans)}\n\n"
        "Answer three things, each with the exact words that say it and the sentence id: "
        "'what' (what the authors set out to find out), 'why' (why it matters or what was missing), "
        "'how' (the approach they used). Leave a list empty if the sentences do not say."
    )
    schema = {
        "type": "object",
        "properties": {
            name: {"type": "array", "maxItems": 2, "items": _item_schema(_span_enum(spans))}
            for name in ("what", "why", "how")
        },
        "required": ["what", "why", "how"],
    }
    raw = _ask(client, prompt, schema, task=Task.ARGUMENT_MAP, max_tokens=900)
    for name in ("what", "why", "how"):
        ids = []
        for item in raw.get(name, []):
            fid = book.from_model(
                text=item["text"], quote=item["quote"], span_ids=[item["span_id"]], about="paper", field="triage"
            )
            if fid and fid not in ids:
                ids.append(fid)
        analysis.triage[name] = ids
    if abstract:
        # The central claim is an abstract sentence, chosen not written.
        pick_prompt = (
            "Which one numbered sentence states the paper's main finding?\n\n" + _tagged(abstract)
        )
        pick_schema = {
            "type": "object",
            "properties": {"span_id": {"type": "string", "enum": _span_enum(abstract)}},
            "required": ["span_id"],
        }
        pick = _ask(client, pick_prompt, pick_schema, task=Task.ARGUMENT_MAP, max_tokens=60)
        analysis.central = book.from_span(pick["span_id"], about="paper", field="claim")


def _terms(book: FactBook, paper: Paper, analysis: PaperAnalysis) -> None:
    from .extract import abbreviations

    texts = [(s.id, s.text) for sec in paper.sections for s in sec.spans]
    texts += [(s.id, s.text) for fig in paper.figures for s in fig.caption_spans]
    for ab in abbreviations(texts):
        fid = book.from_span(ab.span_id, about="paper", field="term", text=ab.quote)
        if fid:
            analysis.terms.append(TermRecord(term=ab.short, long=ab.long, fact=fid))
