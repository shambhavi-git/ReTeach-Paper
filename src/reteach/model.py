"""Core data model for ReTeach Paper.

A Paper is the single structure everything downstream reads. It is built once
per paper by the ingest stage and then cached.

Design rules, from research/SYNTHESIS.md:
  - Every piece of text keeps a span id so claims can be traced back to it.
  - Rights are tracked per paper and decide whether figures may be displayed.
  - Anything we could not get is recorded explicitly, never silently dropped.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class RightsTier(str, Enum):
    """What we are allowed to do with a paper's figures.

    See research/pipeline/REPORT.md section 1.3. Only tier A permits us to
    store and display crops and overlays of the published figures.
    """

    A_OPEN = "A"  # structured full text + CC-BY/CC0/SA: crops and overlays allowed
    B_RESTRICTED = "B"  # structured full text, restricted licence: analysis only
    C_PDF_ONLY = "C"  # PDF only: analysis only, render from the reader's copy
    D_ABSTRACT_ONLY = "D"  # no full text at all

    @property
    def may_display_figures(self) -> bool:
        return self is RightsTier.A_OPEN


#: Licences that let us show modified figures (crops, overlays, callouts).
DISPLAY_OK_LICENCES = frozenset({"cc-by", "cc-by-sa", "cc0", "public-domain"})


class SectionKind(str, Enum):
    ABSTRACT = "abstract"
    INTRO = "introduction"
    RESULTS = "results"
    DISCUSSION = "discussion"
    METHODS = "methods"
    OTHER = "other"


@dataclass
class Span:
    """One sentence or caption fragment, addressable by id.

    Every statement the tool shows must cite at least one span id. The verifier
    drops anything it cannot trace back to one.
    """

    id: str
    text: str
    section: SectionKind = SectionKind.OTHER
    figure_label: Optional[str] = None  # set when the span is part of a caption


@dataclass
class Panel:
    """One lettered panel within a figure.

    ``caption_span_ids`` are the caption fragments describing this panel.
    ``body_span_ids`` are the sentences elsewhere in the paper that cite it.
    ``bbox`` is filled in later by panel segmentation, in pixels on the figure
    image; it stays None while we have not located the panel in the image.
    """

    label: str  # "a", "b", "A1", "Ai" ...
    caption_span_ids: list[str] = field(default_factory=list)
    body_span_ids: list[str] = field(default_factory=list)
    bbox: Optional[tuple[int, int, int, int]] = None
    confidence: float = 0.0


@dataclass
class Figure:
    """A figure, its caption, its image and its panels.

    ``label`` may be None: 17% of neurobiology papers contain a figure element
    with no label, so we keep the figure rather than dropping it, and never
    infer the number from document order.
    """

    label: Optional[str]
    caption_spans: list[Span] = field(default_factory=list)
    panels: list[Panel] = field(default_factory=list)
    image_href: Optional[str] = None
    image_path: Optional[str] = None
    is_supplementary: bool = False
    order_in_document: int = 0
    #: Stable opaque id ("F2", "ED2", "S3", "U4"); see refs.figure_key. Every
    #: panel id is built from it ("F2:c"), so nothing downstream ever matches
    #: figures by a normalised label: the audit found "Extended Data Fig. 2a"
    #: and "Fig. 2a" colliding that way.
    key: str = ""

    @property
    def caption_text(self) -> str:
        return " ".join(s.text for s in self.caption_spans)


@dataclass
class Section:
    kind: SectionKind
    title: str
    spans: list[Span] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(s.text for s in self.spans)


@dataclass
class SupplementaryItem:
    """Supplementary material the paper declares.

    ``available`` stays False until we actually hold the file. Across our
    biotech sample only about 2% of papers yielded any retrievable
    supplementary file, so "cited but unavailable" is the normal state and has
    to be shown to the reader rather than hidden.
    """

    label: str
    description: str = ""
    available: bool = False
    local_path: Optional[str] = None


@dataclass
class Gap:
    """Something we could not get, to be shown to the reader with a warning.

    ``kind`` is one of: missing_narrative (no Results prose), missing_framing (empty Introduction or Discussion), unavailable_supplement,
    unreadable_panel, missing_colour_scale, no_source_data, restricted_rights.
    """

    kind: str
    detail: str


@dataclass
class Paper:
    id: str  # PMCID, DOI or a local id
    title: str = ""
    journal: str = ""
    year: Optional[int] = None
    doi: Optional[str] = None
    #: (family, given) per author, in the order the paper lists them. Needed
    #: for citations: without it every exported reference reads "anon".
    authors: list[tuple[str, str]] = field(default_factory=list)
    licence: Optional[str] = None
    rights_tier: RightsTier = RightsTier.D_ABSTRACT_ONLY
    sections: list[Section] = field(default_factory=list)
    figures: list[Figure] = field(default_factory=list)
    supplementary: list[SupplementaryItem] = field(default_factory=list)
    gaps: list[Gap] = field(default_factory=list)

    # ---- convenience lookups -------------------------------------------------

    def spans(self) -> dict[str, Span]:
        """Every span in the paper, keyed by id, captions included."""
        out: dict[str, Span] = {}
        for sec in self.sections:
            for sp in sec.spans:
                out[sp.id] = sp
        for fig in self.figures:
            for sp in fig.caption_spans:
                out[sp.id] = sp
        return out

    def main_figures(self) -> list[Figure]:
        return [f for f in self.figures if not f.is_supplementary]

    def supplementary_figures(self) -> list[Figure]:
        return [f for f in self.figures if f.is_supplementary]

    def panel_count(self, supplementary: bool = False) -> int:
        figs = self.supplementary_figures() if supplementary else self.main_figures()
        return sum(len(f.panels) for f in figs)

    def sections_of(self, kind: SectionKind) -> list[Section]:
        """Every section of this kind, in document order.

        Papers routinely split one logical part across several sections: the
        vocalisation gold-standard paper has "Main" plus six sub-headings, all
        of which are Results. Callers that want the whole part must use this,
        not ``section``.
        """
        return [s for s in self.sections if s.kind is kind]

    def section_text(self, kind: SectionKind) -> str:
        """All the text of this kind, joined."""
        return " ".join(s.text for s in self.sections_of(kind))

    def section(self, kind: SectionKind) -> Optional[Section]:
        """The first section of this kind, or None."""
        sections = self.sections_of(kind)
        return sections[0] if sections else None

    def add_gap(self, kind: str, detail: str) -> None:
        self.gaps.append(Gap(kind=kind, detail=detail))
