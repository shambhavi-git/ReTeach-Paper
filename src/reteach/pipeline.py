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
from .model import Figure, Paper, RightsTier, SectionKind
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

    @property
    def ready(self) -> bool:
        """Enough context to attempt a reading."""
        return bool(self.caption_fragment or self.body_sentences)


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


def _sentences_citing(paper: Paper, figure_label: Optional[str], panel: str) -> list[str]:
    """Body sentences that mention this panel, e.g. "Fig. 2c" or "Figure 2C".

    These are what let a model read a panel in the authors' own terms rather
    than guessing from pixels.
    """
    if not figure_label:
        return []
    import re

    number = re.search(r"\d+", figure_label)
    if not number:
        return []
    n = number.group(0)
    supp = "s" if "extended" in figure_label.lower() or "supplement" in figure_label.lower() else ""
    pattern = re.compile(
        rf"\bfig(?:ure)?s?\.?\s*{supp}{n}\s*[a-z]?\s*[,–-]?\s*{re.escape(panel)}\b",
        re.I,
    )
    loose = re.compile(rf"\bfig(?:ure)?s?\.?\s*{supp}{n}[a-z,–\s-]*\b{re.escape(panel)}\b", re.I)

    out: list[str] = []
    for kind in (SectionKind.RESULTS, SectionKind.DISCUSSION):
        for section in paper.sections_of(kind):
            for span in section.spans:
                if pattern.search(span.text) or loose.search(span.text):
                    out.append(span.text)
    return out


def _methods_excerpt(paper: Paper, keywords: Sequence[str], limit: int = 1200) -> str:
    """The part of Methods most relevant to a panel, by keyword.

    A whole Methods section is too long to attach to every panel, and most of
    it is irrelevant to any one. This picks the paragraph that matters.
    """
    text = paper.section_text(SectionKind.METHODS)
    if not text or not keywords:
        return ""
    lowered = text.lower()
    best_at = -1
    for keyword in keywords:
        at = lowered.find(keyword.lower())
        if at >= 0 and (best_at < 0 or at < best_at):
            best_at = at
    if best_at < 0:
        return ""
    start = max(0, best_at - 200)
    return text[start : start + limit]


def _panel_keywords(caption_fragment: str) -> list[str]:
    """Technique words worth looking up in Methods."""
    import re

    vocabulary = (
        "immunostain", "smFISH", "optogenetic", "patch", "EMG", "calcium",
        "injection", "AAV", "virus", "behaviou", "behavio", "recording",
        "imaging", "stimulation", "ablation", "flow cytometry", "western",
        "qPCR", "sequencing", "microscopy", "spectrogram", "sonogram",
    )
    found = [w for w in vocabulary if re.search(re.escape(w), caption_fragment, re.I)]
    return found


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
    for figure in paper.figures:
        task = FigureTask(figure=figure)

        if not figure.panels:
            task.whole_figure = True
            task.notes.append("no panels identified from the caption")

        if segment_figures and figure.image_path:
            task.segmentation = _segment(figure)
            if task.segmentation and not task.segmentation.usable:
                task.whole_figure = True
                task.notes.extend(task.segmentation.notes)

        shared = " ".join(
            s.text for s in figure.caption_spans if s.id not in
            {sid for p in figure.panels for sid in p.caption_span_ids}
        )

        for panel in figure.panels:
            fragment = " ".join(
                paper.spans()[sid].text
                for sid in panel.caption_span_ids
                if sid in paper.spans()
            )
            located = bool(panel.bbox)
            task.panels.append(
                PanelTask(
                    figure_label=figure.label,
                    panel_label=panel.label,
                    caption_fragment=fragment,
                    shared_caption=shared,
                    body_sentences=_sentences_citing(paper, figure.label, panel.label),
                    methods_excerpt=_methods_excerpt(paper, _panel_keywords(fragment)),
                    span_ids=list(panel.caption_span_ids),
                    image_path=figure.image_path,
                    bbox=panel.bbox,
                    located=located,
                )
            )

        plan.figures.append(task)

    return plan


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
