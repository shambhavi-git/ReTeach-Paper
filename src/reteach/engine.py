"""Run one paper end to end: PDF bytes in, a renderable walkthrough out.

The single entry point the web app calls. The result follows
docs/RESULT-CONTRACT.md (version 2).

    read_pdf  ->  prepare  ->  analyse (verified facts)  ->  teach

Properties that matter more than speed:

  - **Nothing is lost silently.** A stage that fails is recorded in
    ``problems``; every panel in the plan ends with a coverage status. A
    failure never becomes an empty but normal-looking walkthrough.
  - **Resumable for free.** Every model call goes through the client's
    content-addressed cache, so a crash, a restart or a different reader
    profile replays finished calls instantly and pays only for what is new.
  - **The PDF is not kept.** Figure images are rendered into a temporary
    directory for the model and deleted when the run ends. The result carries
    figure geometry so the reader's own browser draws figures from its copy.
"""

from __future__ import annotations

import dataclasses
import enum
import shutil
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any, Callable, Optional

from .model import Paper
from .pdf import PdfPaper, read_pdf
from .pipeline import prepare

#: Bump when the shape of the result changes, so stored results are rebuilt.
RESULT_VERSION = 2

Progress = Callable[[str, int, int, str], None]


def _no_progress(stage: str, done: int, total: int, note: str) -> None:
    return None


def jsonable(value: Any) -> Any:
    """Convert dataclasses, enums, tuples, sets and paths to JSON types."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: jsonable(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, enum.Enum):
        return value.value
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted(jsonable(v) for v in value)
    if isinstance(value, Path):
        return str(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def paper_summary(paper: Paper) -> dict[str, Any]:
    return {
        "id": paper.id,
        "title": paper.title,
        "journal": paper.journal,
        "year": paper.year,
        "doi": paper.doi,
        "authors": [list(a) for a in paper.authors],
        "licence": paper.licence,
        "rights_tier": paper.rights_tier.value,
        "may_display_figures": paper.rights_tier.may_display_figures,
        "sections": [{"kind": s.kind.value, "title": s.title, "chars": len(s.text)} for s in paper.sections],
        "gaps": [{"kind": g.kind, "detail": g.detail} for g in paper.gaps],
        "supplementary": [jsonable(item) for item in paper.supplementary],
    }


def figure_entries(pdf: PdfPaper) -> list[dict[str, Any]]:
    """Per figure: key, caption, panels (with boxes) and where to draw it."""
    spans = pdf.paper.spans()
    out = []
    for figure in pdf.paper.figures:
        region = pdf.region_for(figure.label)
        out.append(
            {
                "key": figure.key,
                "label": figure.label,
                "supplementary": figure.is_supplementary,
                "caption": figure.caption_text,
                "region": region.to_dict() if region else None,
                "panels": [
                    {
                        "id": f"{figure.key}:{p.label}",
                        "label": p.label,
                        "caption": " ".join(spans[s].text for s in p.caption_span_ids if s in spans),
                        "box": list(region.panel_boxes[p.label]) if region and p.label in region.panel_boxes else None,
                    }
                    for p in figure.panels
                ]
                or [
                    {
                        "id": f"{figure.key}:*",
                        "label": "*",
                        "caption": figure.caption_text,
                        "box": None,
                    }
                ],
            }
        )
    return out


def _caption_sentence(text: str) -> dict[str, Any]:
    return {"text": text, "facts": [], "evidence": "caption", "label": "figure caption", "approximate": False, "kind": "fact"}


def preview_steps(figures: list[dict[str, Any]], skip: frozenset[str] = frozenset()) -> list[dict[str, Any]]:
    """One step per figure, built from its own caption with no model.

    Shown within seconds of an upload while the full teaching is written.
    Every sentence is the caption, verbatim, labelled as such; nothing here is
    explanation, so nothing here can be wrong beyond the PDF's own text.
    """
    steps = []
    todo = [f for f in figures if f["key"] not in skip]
    for n, fig in enumerate(todo, start=1):
        callouts = [
            {"n": i, "panel_id": panel["id"], "look": [_caption_sentence(panel["caption"])] if panel.get("caption") else []}
            for i, panel in enumerate(fig.get("panels", []), start=1)
        ]
        steps.append(
            {
                "number": n,
                "total": len(todo),
                "claim_id": None,
                "question": f"{fig['label']}: what its caption says",
                "status": "preview",
                "why_it_follows": [],
                "design": [],
                "figures": [{"key": fig["key"], "label": fig["label"], "callouts": callouts}],
                "shows": [],
                "n_and_stats": [],
                "caveats": [],
                "in_one_sentence": [],
                "problems": [],
            }
        )
    return steps


def _working(result: dict[str, Any], taught: list[dict[str, Any]], planned: int) -> dict[str, Any]:
    """A snapshot for the reader while the run continues: taught steps first,
    then caption previews for figures no taught step has reached yet."""
    reached = frozenset(f["key"] for step in taught for f in step.get("figures", []))
    rest = preview_steps(result.get("figures", []), reached)
    steps = [dict(step) for step in taught] + rest
    for n, step in enumerate(steps, start=1):
        step["number"], step["total"] = n, len(steps)
    snap = dict(result)
    snap["status"] = "working"
    snap["walkthrough"] = {
        "profile": result.get("profile"),
        "triage": {},
        "central": None,
        "need_to_know": [],
        "steps": steps,
        "coverage": [],
        "assessment": [],
        "markdown": "",
        "problems": [],
        "taught": len(taught),
        "planned": planned,
    }
    return snap


def run_pdf(
    data: bytes,
    paper_id: str,
    client: Any,
    *,
    profile: str = "phd",
    progress: Progress = _no_progress,
    keep_dir: Optional[Path] = None,
    on_partial: Optional[Callable[[dict[str, Any]], None]] = None,
) -> dict[str, Any]:
    """Read, analyse and teach one PDF. Never raises for a bad paper or model.

    ``on_partial`` receives snapshots with status ``working``: caption
    previews seconds after reading, then each taught step as it is finished.

    Returns the contract's top-level object. ``keep_dir`` keeps rendered
    figure images (debugging); by default they die with the temp directory.
    """
    from . import reader, tutor

    started = time.monotonic()
    result: dict[str, Any] = {
        "version": RESULT_VERSION,
        "paper_id": paper_id,
        "status": "done",
        "profile": profile,
        "paper": {},
        "figures": [],
        "spans": {},
        "facts": {},
        "analysis": {},
        "walkthrough": {},
        "problems": [],
        "usage": {},
        "seconds": 0.0,
    }
    work = Path(keep_dir) if keep_dir else Path(tempfile.mkdtemp(prefix="reteach-"))
    try:
        progress("reading", 0, 1, "reading the PDF")
        pdf = read_pdf(data, paper_id, figure_dir=work / "figures")
        paper = pdf.paper
        result["title"] = paper.title
        result["paper"] = paper_summary(paper)
        progress("planning", 0, 1, "checking what the paper contains")
        plan = prepare(paper)
        result["figures"] = figure_entries(pdf)
        result["plan"] = {
            "blockers": list(plan.blockers),
            "warnings": list(plan.warnings),
            "citable_sources": [s.value for s in plan.citable_sources],
            "panel_count": plan.panel_count,
        }
        if not plan.can_proceed:
            result["status"] = "blocked"
            result["problems"].extend(plan.blockers)
            return result

        def share(taught: list[dict[str, Any]], planned: int) -> None:
            if on_partial is None:
                return
            try:
                on_partial(_working(result, taught, planned))
            except Exception:  # noqa: BLE001 - a failed snapshot must not stop the run
                pass

        share([], 0)
        analysis = reader.analyse(plan, client, progress=progress, work=work)
        result["analysis"] = analysis.to_dict()
        result["facts"] = analysis.book.to_dict()
        result["problems"].extend(analysis.problems)

        walkthrough = tutor.teach(
            analysis, client, profile, progress=progress, on_step=lambda steps: share(steps, len(analysis.claims))
        )
        result["walkthrough"] = walkthrough
        result["problems"].extend(walkthrough.get("problems", []))
        result["spans"] = analysis.book.cited_spans()
        if any(p.status == "failed" for p in analysis.panels.values()):
            result["status"] = "partial"
        progress("done", 1, 1, "finished")
        return result
    except Exception as exc:  # noqa: BLE001 - reported, never raised
        result["status"] = "failed"
        result["problems"].append(f"{type(exc).__name__}: {exc}")
        result["problems"].append(traceback.format_exc(limit=4))
        return result
    finally:
        ledger = getattr(client, "ledger", None)
        if ledger is not None:
            result["usage"] = {
                "calls": ledger.calls,
                "cached_calls": ledger.cached_calls,
                "input_tokens": ledger.input_tokens,
                "output_tokens": ledger.output_tokens,
            }
        result["seconds"] = round(time.monotonic() - started, 1)
        if not keep_dir:
            shutil.rmtree(work, ignore_errors=True)


def analysis_from_result(result: dict[str, Any]):
    """Rebuild the analysis from a stored result, for teaching another reader.

    Needs no PDF and no model: the stored facts were verified when made and
    teaching reads nothing else.
    """
    from .facts import FactBook
    from .reader import ClaimRecord, PanelRecord, PaperAnalysis, TermRecord

    stored = result.get("analysis") or {}
    book = FactBook.restore(result.get("facts", {}), result.get("spans", {}))
    figures = result.get("figures", [])
    paper = result.get("paper", {})
    analysis = PaperAnalysis(paper_id=result.get("paper_id", ""), title=paper.get("title", ""), book=book)
    analysis.claims = [ClaimRecord(**c) for c in stored.get("claims", [])]
    analysis.panels = {k: PanelRecord(**v) for k, v in stored.get("panels", {}).items()}
    analysis.terms = [TermRecord(**t) for t in stored.get("terms", [])]
    analysis.triage = {k: list(v) for k, v in stored.get("triage", {}).items()}
    analysis.central = stored.get("central")
    analysis.gaps = list(paper.get("gaps", []))
    analysis.warnings = list(result.get("plan", {}).get("warnings", []))
    analysis.supplementary = list(paper.get("supplementary", []))
    analysis.figure_order = [f["key"] for f in figures]
    analysis.figure_labels = {f["key"]: f.get("label") or f["key"] for f in figures}
    return analysis


def reteach(result: dict[str, Any], client: Any, profile: str, *, progress: Progress = _no_progress) -> dict[str, Any]:
    """The same analysis, taught to another kind of reader. No PDF needed."""
    from . import tutor

    analysis = analysis_from_result(result)
    out = dict(result)
    out["profile"] = profile
    started = time.monotonic()
    out["walkthrough"] = tutor.teach(analysis, client, profile, progress=progress)
    out["problems"] = [p for p in result.get("problems", []) if not str(p).startswith("step ")]
    out["problems"].extend(out["walkthrough"].get("problems", []))
    out["seconds"] = round(time.monotonic() - started, 1)
    return out
