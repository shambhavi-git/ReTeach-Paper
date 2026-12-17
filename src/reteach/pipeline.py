"""Run one paper from file to a prepared walkthrough.

Everything before this module turns a published paper into checked structure:
sections, figures, panels, spans, rights, and a verifier that drops anything
untraceable. This module joins those pieces into one callable, so a paper can
go in and a walkthrough plan can come out.

What this module does NOT do is call a language model. That is deliberate.
The stages are separated so the expensive, non-deterministic part has a
narrow, testable interface:

    prepare(paper)  ->  WalkthroughPlan     (pure, offline, deterministic)
    teach(plan)     ->  Walkthrough         (needs a model; not here yet)

Everything the model will be asked to do is assembled and checked first. If
the preparation is wrong, no amount of model quality rescues it, and the
gold-standard reviews showed exactly that: the errors that reached readers
were missing Methods, a misread panel and an unchecked assumption, not bad
prose.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Sequence

from .jats import read_jats, read_jats_file
from .model import Figure, Paper, RightsTier, SectionKind, Span
from .panels import Segmentation
from .sanity import SanityReport, check_paper
from .verify import Evidence


@dataclass
class PanelTask:
    """Everything the model needs to read one panel, assembled offline.

    The research is explicit that a panel must never be read from its image
    alone: accuracy rises when the caption fragment, the sentences citing the
    panel and the methods are supplied with it. This is that bundle.
    """

    figure_label: Optional[str]
    panel_label: str
    caption_fragment: str
    shared_caption: str = ""
    body_sentences: list[str] = field(default_factory=list)
    methods_excerpt: str = ""
    span_ids: list[str] = field(default_factory=list)
    image_path: Optional[str] = None
    bbox: Optional[tuple[int, int, int, int]] = None
    #: False when we could not locate the panel, so the whole figure is taught.
    located: bool = False
    #: Stable ids: "F2" and "F2:c"; a figure taught whole is "F2:*".
    figure_key: str = ""
    id: str = ""
    #: The same context as above, as spans, so a model can cite it by id.
    caption_spans: list[Span] = field(default_factory=list)
    shared_spans: list[Span] = field(default_factory=list)
    body_spans: list[Span] = field(default_factory=list)
    methods_spans: list[Span] = field(default_factory=list)

    @property
    def whole_figure(self) -> bool:
        return self.panel_label == "*"

    @property
    def ready(self) -> bool:
        """Enough context to attempt a reading."""
        return bool(self.caption_fragment or self.body_sentences or self.caption_spans or self.body_spans)


@dataclass
class FigureTask:
    figure: Figure
    panels: list[PanelTask] = field(default_factory=list)
    segmentation: Optional[Segmentation] = None
    #: True when panels could not be located and the figure is taught whole.
    whole_figure: bool = False
    notes: list[str] = field(default_factory=list)


@dataclass
class WalkthroughPlan:
    """A paper, checked and assembled, ready for the teaching pass."""

    paper: Paper
    figures: list[FigureTask] = field(default_factory=list)
    sanity: Optional[SanityReport] = None
    #: Sections we hold enough of to cite as a source.
    citable_sources: list[SectionKind] = field(default_factory=list)
    blockers: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def can_proceed(self) -> bool:
        """False when a walkthrough would mislead rather than merely omit."""
        return not self.blockers

    @property
    def panel_count(self) -> int:
        return sum(len(f.panels) for f in self.figures)

    @property
    def located_count(self) -> int:
        return sum(1 for f in self.figures for p in f.panels if p.located)

    def coverage(self) -> dict[str, object]:
        """What the reader will be told about completeness."""
        return {
            "main_figures": len(self.paper.main_figures()),
            "supplementary_figures": len(self.paper.supplementary_figures()),
            "panels": self.panel_count,
            "panels_located_in_image": self.located_count,
            "figures_taught_whole": sum(1 for f in self.figures if f.whole_figure),
            "supplementary_items_named_not_read": len(self.paper.supplementary),
            "citable_sources": [s.value for s in self.citable_sources],
            "gaps": [{"kind": g.kind, "detail": g.detail} for g in self.paper.gaps],
        }

    def summary(self) -> str:
        lines = [
            f"{self.paper.title[:70]}",
            f"  rights        : tier {self.paper.rights_tier.value}"
            f" ({'figures may be shown' if self.paper.rights_tier.may_display_figures else 'analysis only'})",
            f"  sources usable: {', '.join(s.value for s in self.citable_sources) or 'none'}",
            f"  figures       : {len(self.paper.main_figures())} main,"
            f" {len(self.paper.supplementary_figures())} supplementary",
            f"  panels        : {self.panel_count} ({self.located_count} located in the image)",
        ]
        for blocker in self.blockers:
            lines.append(f"  BLOCKED       : {blocker}")
        for warning in self.warnings:
            lines.append(f"  warning       : {warning}")
        return "\n".join(lines)


#: Methods shorter than this cannot be cited; see sanity.MIN_METHODS_CHARS.
_SOURCE_FLOORS = {
    SectionKind.METHODS: 2000,
    SectionKind.RESULTS: 1000,
    SectionKind.DISCUSSION: 500,
    SectionKind.INTRO: 500,
}


def citable_sources(paper: Paper) -> list[SectionKind]:
    """Sections we hold enough of to honestly claim as a source.

    Both gold standards claimed "built from the methods" while holding 792
    characters of Methods. This is the check that makes that impossible.
    """
    return [
        kind
        for kind, floor in _SOURCE_FLOORS.items()
        if len(paper.section_text(kind)) >= floor
    ]


def prepare(
    paper: Paper,
    *,
    xml: Optional[str] = None,
    segment_figures: bool = False,
    image_dir: Optional[Path] = None,
) -> WalkthroughPlan:
    """Assemble and check everything a walkthrough needs, offline.

    ``segment_figures`` locates panels in the figure images when the images
    are available. It is off by default so the plan can be built without them.
    """
    plan = WalkthroughPlan(paper=paper)
    plan.sanity = check_paper(paper, xml)
    plan.citable_sources = citable_sources(paper)

    # --- blockers: conditions under which a walkthrough would mislead --------
    for check in plan.sanity.errors:
        plan.blockers.append(f"{check.name}: {check.detail}")

    if paper.rights_tier is RightsTier.D_ABSTRACT_ONLY:
        plan.blockers.append(
            "only the abstract is available; there is nothing to teach"
        )

    if SectionKind.RESULTS not in plan.citable_sources:
        plan.warnings.append(
            "no Results prose: the walkthrough will be built from captions, "
            "methods and figures, and must say so"
        )
    if SectionKind.METHODS not in plan.citable_sources:
        plan.warnings.append(
            "no usable Methods: do not claim methods as a source, and expect "
            "no protocol detail"
        )
    if not paper.rights_tier.may_display_figures:
        plan.warnings.append(
            f"licence {paper.licence or 'unstated'}: figures may not be shown; "
            "render from the reader's own copy"
        )

    # --- per figure ----------------------------------------------------------
    from .refs import figure_key

    keys_seen: set[str] = set()
    for order, figure in enumerate(paper.figures):
        if not figure.key:
            figure.key = figure_key(figure.label, order)
        # Two figures must never share a key; a duplicate label is kept apart.
        while figure.key in keys_seen:
            figure.key = f"{figure.key}~{order + 1}"
        keys_seen.add(figure.key)

    citing = _citing_spans(paper)
    spans = paper.spans()

    for figure in paper.figures:
        task = FigureTask(figure=figure)

        if not figure.panels:
            task.whole_figure = True
            task.notes.append("no panels identified from the caption; the figure is read whole")

        if segment_figures and figure.image_path:
            task.segmentation = _segment(figure)
            if task.segmentation and task.segmentation.usable:
                boxes = {r.label: r.box for r in task.segmentation.labelled}
                for panel in figure.panels:
                    if panel.bbox is None and panel.label in boxes:
                        panel.bbox = tuple(boxes[panel.label])
            elif task.segmentation:
                task.notes.extend(task.segmentation.notes)

        panel_span_ids = {sid for p in figure.panels for sid in p.caption_span_ids}
        shared_spans = [s for s in figure.caption_spans if s.id not in panel_span_ids]
        shared = " ".join(s.text for s in shared_spans)

        if task.whole_figure:
            caption_spans = list(figure.caption_spans)
            body = citing.get((figure.key, "*"), [])
            task.panels.append(
                _panel_task(paper, figure, "*", caption_spans, [], body, image_bbox=None)
            )
        for panel in figure.panels:
            caption_spans = [spans[sid] for sid in panel.caption_span_ids if sid in spans]
            body = _merge(citing.get((figure.key, panel.label.lower()), []), citing.get((figure.key, "*"), []))
            task.panels.append(
                _panel_task(paper, figure, panel.label, caption_spans, shared_spans, body, image_bbox=panel.bbox)
            )

        plan.figures.append(task)

    return plan



def _merge(first: list[Span], second: list[Span]) -> list[Span]:
    seen: set[str] = set()
    out: list[Span] = []
    for span in first + second:
        if span.id not in seen:
            seen.add(span.id)
            out.append(span)
    return out


def _citing_spans(paper: Paper) -> dict[tuple[str, str], list[Span]]:
    """(figure key, panel label lower-case or "*") -> body spans that cite it.

    Uses the reference parser, so "Fig. 2a–d" cites b and c, and "Extended
    Data Fig. 2b" never cites main Figure 2. A reference to a whole figure
    ("Figure 2") is filed under "*" and offered to every panel of it.
    """
    from .refs import find_figure_refs

    keys = {f.key for f in paper.figures}
    out: dict[tuple[str, str], list[Span]] = {}
    for section in paper.sections:
        if section.kind not in (SectionKind.RESULTS, SectionKind.DISCUSSION, SectionKind.OTHER, SectionKind.ABSTRACT):
            continue
        for span in section.spans:
            for ref in find_figure_refs(span.text):
                if ref.key not in keys:
                    continue
                key = (ref.key, (ref.panel or "*").lower())
                bucket = out.setdefault(key, [])
                if not bucket or bucket[-1].id != span.id:
                    if span not in bucket:
                        bucket.append(span)
    return out


_METHOD_VOCAB = (
    "immunostain", "immunohisto", "smfish", "fish", "optogenetic", "patch", "clamp", "emg", "calcium",
    "imaging", "injection", "aav", "virus", "viral", "behavio", "recording", "stimulation", "ablation",
    "flow cytometry", "western", "blot", "qpcr", "pcr", "sequencing", "rna-seq", "microscop", "confocal",
    "two-photon", "electrophysiolog", "transfect", "knockout", "knockdown", "crispr", "sgrna", "antibod",
    "culture", "staining", "elisa", "mass spectrometry", "statistic", "quantif", "analysis",
)


def _methods_spans(paper: Paper, context: str, limit_chars: int = 2400) -> list[Span]:
    """The Methods sentences most relevant to a panel, with their neighbours.

    Scored by shared technique words and shared content words with the panel's
    caption and citing sentences; whole sentences only, in document order, so
    every line can be cited by id. Replaces a blind 1,200-character slice that
    started mid-word and often described a different experiment.
    """
    import re

    methods = [s for sec in paper.sections_of(SectionKind.METHODS) for s in sec.spans]
    if not methods or not context.strip():
        return []
    ctx = context.lower()
    techniques = [w for w in _METHOD_VOCAB if w in ctx]
    words = {w for w in re.findall(r"[a-z][a-z0-9-]{3,}", ctx)}
    scored = []
    for i, span in enumerate(methods):
        low = span.text.lower()
        score = 3 * sum(1 for t in techniques if t in low)
        score += len(words & set(re.findall(r"[a-z][a-z0-9-]{3,}", low))) * 0.5
        if score > 0:
            scored.append((score, i))
    if not scored:
        return []
    scored.sort(reverse=True)
    chosen: set[int] = set()
    total = 0
    for _score, i in scored:
        for j in (i - 1, i, i + 1):
            if 0 <= j < len(methods) and j not in chosen:
                if total + len(methods[j].text) > limit_chars:
                    continue
                chosen.add(j)
                total += len(methods[j].text)
        if total >= limit_chars:
            break
    return [methods[i] for i in sorted(chosen)]


def _panel_task(
    paper: Paper,
    figure: Figure,
    label: str,
    caption_spans: list[Span],
    shared_spans: list[Span],
    body: list[Span],
    *,
    image_bbox: Optional[tuple[int, int, int, int]],
) -> PanelTask:
    fragment = " ".join(s.text for s in caption_spans)
    context = " ".join([fragment] + [s.text for s in body])
    methods = _methods_spans(paper, context)
    return PanelTask(
        figure_label=figure.label,
        panel_label=label,
        caption_fragment=fragment,
        shared_caption=" ".join(s.text for s in shared_spans),
        body_sentences=[s.text for s in body],
        methods_excerpt=" ".join(s.text for s in methods),
        span_ids=[s.id for s in caption_spans],
        image_path=figure.image_path,
        bbox=image_bbox,
        located=bool(image_bbox),
        figure_key=figure.key,
        id=f"{figure.key}:{label}",
        caption_spans=caption_spans,
        shared_spans=shared_spans,
        body_spans=body,
        methods_spans=methods,
    )


def _segment(figure: Figure) -> Optional[Segmentation]:
    """Locate panels in a figure image, if the image is available."""
    try:
        from PIL import Image

        from .panels import segment_by_letters
    except ImportError:  # pragma: no cover
        return None
    if not figure.image_path:
        return None
    try:
        with Image.open(figure.image_path) as im:
            im.load()
            labels = [p.label for p in figure.panels]
            confidence = figure.panels[0].confidence if figure.panels else 0.0
            return segment_by_letters(im, labels, confidence)
    except Exception:  # noqa: BLE001 - a bad image must not stop the run
        return None


def prepare_file(path: str | Path, **kwargs) -> WalkthroughPlan:
    """Read a JATS file and prepare it."""
    p = Path(path)
    xml = p.read_text(encoding="utf-8", errors="replace")
    return prepare(read_jats(xml, p.stem), xml=xml, **kwargs)


#: What the teaching pass will be told about each evidence kind.
TEACHING_RULES = {
    Evidence.CAPTION: "state as the paper's own words",
    Evidence.BODY: "state as the paper's own words",
    Evidence.METHODS: "state as the paper's own words",
    Evidence.IMAGE: "mark as read from the figure; values approximate",
    Evidence.SUPPLEMENT: "say whether we read it or only named it",
    Evidence.BACKGROUND: "mark as background, not from this paper",
    Evidence.ASSESSMENT: "mark as our assessment, and give the reasoning",
}
