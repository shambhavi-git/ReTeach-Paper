"""Read a publisher's JATS XML into a Paper.

JATS is the structured format publishers deposit with PubMed Central. When it
exists it is far better than parsing a PDF: sections, captions, figure links
and reference DOIs are all explicit.

What this module must survive, every item measured on real papers:

  - figure elements with no label, placed before Figure 1 (17% of neuro papers)
  - figures listed out of order, so document order is never the figure number
  - supplementary figures interleaved with main ones
  - inline maths that fragments caption text
  - reference DOIs stored in two different ways by different publishers
  - Results sections whose prose has been replaced by caption text

That last one is the important one. In both gold-standard papers the open
version had section headings with no real prose underneath. We detect it and
record a Gap, so the reader is told rather than served a thin walkthrough.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Iterable, Optional

from .captions import LOW_CONFIDENCE, parse_caption
from .model import (
    DISPLAY_OK_LICENCES,
    Figure,
    Panel,
    Paper,
    RightsTier,
    Section,
    SectionKind,
    Span,
    SupplementaryItem,
)

# --- small XML helpers -------------------------------------------------------
# JATS in the wild is often not well-formed enough for a strict parser, and we
# only need a handful of elements, so we work on the text directly.

_TAG = re.compile(r"<[^>]+>")
_FORMULA = re.compile(
    r"<(inline-formula|disp-formula|mml:math)\b.*?</\1>", re.S | re.I
)
_COMMENT = re.compile(r"<!--.*?-->", re.S)


def _entities(text: str) -> str:
    text = re.sub(r"&#x([0-9a-fA-F]+);", lambda m: chr(int(m.group(1), 16)), text)
    text = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), text)
    for entity, char in (
        ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"),
        ("&quot;", '"'), ("&apos;", "'"), ("&nbsp;", " "),
    ):
        text = text.replace(entity, char)
    return text


def strip_markup(xml: str) -> str:
    """Plain text from an XML fragment, with maths removed and spacing tidied."""
    text = _COMMENT.sub(" ", xml)
    text = _FORMULA.sub(" ", text)
    text = _TAG.sub("", text)
    text = _entities(text)
    text = unicodedata.normalize("NFKC", text).replace(" ", " ")
    return re.sub(r"\s+", " ", text).strip()


def _first(pattern: str, xml: str, flags: int = re.S) -> Optional[str]:
    m = re.search(pattern, xml, flags)
    return m.group(1) if m else None


def _blocks(tag: str, xml: str) -> Iterable[str]:
    """Yield the inner XML of each <tag>...</tag>, nesting not supported.

    Safe for leaf elements such as <p> and <label>. For <sec>, which nests,
    use :func:`top_level_sections`.
    """
    for m in re.finditer(rf"<{tag}\b[^>]*>(.*?)</{tag}>", xml, re.S):
        yield m.group(1)


def top_level_sections(xml: str) -> list[str]:
    """Inner XML of each outermost <sec>, with its subsections kept inside.

    JATS nests sections, and a non-nesting regex stops at the first closing
    tag, so an outer section ends up holding only the text before its first
    subsection. Methods suffer most: "Methods" contains "AAV injection",
    "Behaviour" and so on, each holding the paragraphs. Reading only the outer
    level loses almost all of it, which is how both gold-standard walkthroughs
    came to claim the Methods as a source while having nothing from them.

    This walks the tags and tracks depth, so each outermost section is
    returned whole.
    """
    out: list[str] = []
    depth = 0
    start = 0
    for m in re.finditer(r"<sec\b[^>]*>|</sec\s*>", xml, re.S):
        if m.group(0).startswith("</"):
            depth -= 1
            if depth == 0:
                out.append(xml[start : m.start()])
        else:
            if depth == 0:
                start = m.end()
            depth += 1
    return out


def split_sentences(text: str) -> list[str]:
    """Split prose into sentences, keeping common abbreviations intact.

    Protects "Fig. 3", "et al.", "e.g.", "approx. 5 mm" and similar, which
    otherwise produce fragments that cannot be cited cleanly.
    """
    guarded = re.sub(
        r"\b(Fig|Figs|Suppl|Supp|Eq|Eqs|Ref|Refs|et al|e\.g|i\.e|cf|vs|approx|"
        r"Dr|Prof|No|min|sec|hr|wk|mo|yr|vol|ca)\.",
        lambda m: m.group(0).replace(".", "\u0001"),
        text,
    )
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z(“\"'\d])", guarded)
    return [p.replace("\u0001", ".").strip() for p in parts if p.strip()]


# --- section classification --------------------------------------------------

_SECTION_PATTERNS: list[tuple[SectionKind, re.Pattern[str]]] = [
    (SectionKind.ABSTRACT, re.compile(r"^abstract|^summary$", re.I)),
    (SectionKind.INTRO, re.compile(r"^(introduction|background)\b", re.I)),
    (SectionKind.METHODS, re.compile(
        r"^(methods?|materials|star\s*.?\s*methods|experimental|"
        r"online methods|method details)\b", re.I)),
    (SectionKind.RESULTS, re.compile(r"^(results?|main)\b", re.I)),
    (SectionKind.DISCUSSION, re.compile(r"^(discussion|conclusions?|future directions)\b|\bconclusions?$", re.I)),
]


def extract_authors(front: str) -> list[tuple[str, str]]:
    """(family, given) for each author, in the order the paper lists them.

    Only `contrib-type="author"` is taken: editors and reviewers appear in the
    same structure and must not become citation authors. A `<collab>` (a
    consortium) is kept with an empty given name.
    """
    authors: list[tuple[str, str]] = []
    for m in re.finditer(r"<contrib\b([^>]*)>(.*?)</contrib>", front, re.S):
        attrs, body = m.group(1), m.group(2)
        if 'contrib-type="author"' not in attrs and "contrib-type" in attrs:
            continue
        collab = _first(r"<collab[^>]*>(.*?)</collab>", body)
        if collab:
            authors.append((strip_markup(collab), ""))
            continue
        family = _first(r"<surname[^>]*>(.*?)</surname>", body)
        given = _first(r"<given-names[^>]*>(.*?)</given-names>", body)
        if family:
            authors.append((strip_markup(family), strip_markup(given) if given else ""))
    return authors


def classify_section(title: str) -> SectionKind:
    for kind, pattern in _SECTION_PATTERNS:
        if pattern.search(title.strip()):
            return kind
    return SectionKind.OTHER


# --- licence and rights ------------------------------------------------------

_LICENCE_URLS = [
    (re.compile(r"creativecommons\.org/publicdomain/zero", re.I), "cc0"),
    (re.compile(r"creativecommons\.org/licenses/by-nc-nd", re.I), "cc-by-nc-nd"),
    (re.compile(r"creativecommons\.org/licenses/by-nc-sa", re.I), "cc-by-nc-sa"),
    (re.compile(r"creativecommons\.org/licenses/by-nc", re.I), "cc-by-nc"),
    (re.compile(r"creativecommons\.org/licenses/by-nd", re.I), "cc-by-nd"),
    (re.compile(r"creativecommons\.org/licenses/by-sa", re.I), "cc-by-sa"),
    (re.compile(r"creativecommons\.org/licenses/by", re.I), "cc-by"),
]


def detect_licence(xml: str) -> Optional[str]:
    """Return a normalised licence id, or None when the paper states none.

    About 24% of free-to-read biotech papers carry no licence statement at all,
    which matters: with no licence we may not redisplay the figures.
    """
    block = _first(r"<permissions>(.*?)</permissions>", xml) or xml[:40000]
    for pattern, name in _LICENCE_URLS:
        if pattern.search(block):
            return name
    text = strip_markup(block).lower()
    for pattern, name in _LICENCE_URLS:
        if pattern.search(text):
            return name
    if "creative commons attribution" in text:
        return "cc-by-nc" if "noncommercial" in text or "non-commercial" in text else "cc-by"
    return None


def rights_tier(licence: Optional[str], has_full_text: bool) -> RightsTier:
    if not has_full_text:
        return RightsTier.D_ABSTRACT_ONLY
    if licence in DISPLAY_OK_LICENCES:
        return RightsTier.A_OPEN
    return RightsTier.B_RESTRICTED


# --- missing narrative detection ---------------------------------------------

#: Below this share of distinctive prose, a Results section is caption text.
NARRATIVE_OVERLAP_LIMIT = 0.6


def _shingles(text: str, size: int = 8) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    if len(words) < size:
        return {" ".join(words)} if words else set()
    return {" ".join(words[i : i + size]) for i in range(len(words) - size + 1)}


def narrative_is_captions(results_text: str, caption_text: str) -> float:
    """Share of the Results text that also appears in the figure captions.

    Publishers deposit author manuscripts whose Results prose is missing; the
    captions are repeated under the headings instead. A high overlap means the
    paper has no real narrative in its open version.
    """
    body = _shingles(results_text)
    if not body:
        return 1.0
    caps = _shingles(caption_text)
    if not caps:
        return 0.0
    return len(body & caps) / len(body)


# --- the reader --------------------------------------------------------------

_SUPP_LABEL = re.compile(
    r"^\s*(?:extended\s+data|supplementary|supplemental|supporting|fig(?:ure)?\s*s\d)",
    re.I,
)


def _is_supplementary(label: Optional[str], caption: str) -> bool:
    if label and _SUPP_LABEL.search(label):
        return True
    if label and re.match(r"^\s*(?:fig(?:ure)?\.?\s*)?S\d", label, re.I):
        return True
    return bool(re.match(r"^\s*(?:extended data|supplementary figure)", caption, re.I))


def _figure_blocks(xml: str) -> list[tuple[str, str]]:
    """(attributes, inner xml) for each <fig>, excluding tables and schemes."""
    out = []
    for m in re.finditer(r"<fig\b([^>]*)>(.*?)</fig>", xml, re.S):
        attrs = m.group(1)
        if re.search(r'fig-type="(?:table|scheme)"', attrs, re.I):
            continue
        out.append((attrs, m.group(2)))
    return out


def read_jats(xml: str, paper_id: str = "") -> Paper:
    """Build a Paper from JATS XML."""
    paper = Paper(id=paper_id)

    front = _first(r"<front>(.*?)</front>", xml) or xml[:60000]
    title_xml = _first(r"<article-title[^>]*>(.*?)</article-title>", front)
    paper.title = strip_markup(title_xml) if title_xml else ""
    journal_xml = _first(r"<journal-title[^>]*>(.*?)</journal-title>", front)
    paper.journal = strip_markup(journal_xml) if journal_xml else ""
    paper.doi = _first(r'<article-id[^>]*pub-id-type="doi"[^>]*>(.*?)</article-id>', front)
    if paper.doi:
        paper.doi = strip_markup(paper.doi)
    year = _first(r"<pub-date[^>]*>.*?<year>(\d{4})</year>", front)
    paper.year = int(year) if year else None
    paper.licence = detect_licence(xml)
    paper.authors = extract_authors(front)

    span_n = 0

    def new_span(text: str, kind: SectionKind, fig_label: Optional[str] = None) -> Span:
        nonlocal span_n
        span_n += 1
        return Span(id=f"s{span_n}", text=text, section=kind, figure_label=fig_label)

    # --- figures -------------------------------------------------------------
    # Document order is recorded but never used as the figure number: 17% of
    # neuro papers contain an unlabelled figure, and some journals serialise
    # Extended Data before Figure 1.
    for order, (_attrs, block) in enumerate(_figure_blocks(xml)):
        label_xml = _first(r"<label>(.*?)</label>", block)
        label = strip_markup(label_xml) if label_xml else None
        caption_xml = _first(r"<caption>(.*?)</caption>", block)
        caption = strip_markup(caption_xml) if caption_xml else ""
        href = _first(r'xlink:href="([^"]+)"', block)

        figure = Figure(
            label=label,
            image_href=href,
            order_in_document=order,
            is_supplementary=_is_supplementary(label, caption),
        )

        parsed = parse_caption(caption)
        if parsed.title:
            figure.caption_spans.append(new_span(parsed.title, SectionKind.OTHER, label))
        if parsed.shared:
            figure.caption_spans.append(new_span(parsed.shared, SectionKind.OTHER, label))

        if parsed.confidence >= LOW_CONFIDENCE and parsed.panels:
            for panel_label, fragment in parsed.panels.items():
                span = new_span(fragment, SectionKind.OTHER, label)
                figure.caption_spans.append(span)
                figure.panels.append(
                    Panel(
                        label=panel_label,
                        caption_span_ids=[span.id],
                        confidence=parsed.confidence,
                    )
                )
        elif caption:
            # Keep the caption whole; the walkthrough teaches the figure as one.
            if not parsed.title and not parsed.shared:
                figure.caption_spans.append(new_span(caption, SectionKind.OTHER, label))
            note = parsed.notes[0] if parsed.notes else "panels not identified"
            paper.add_gap(
                "unsplit_figure",
                f"{label or f'figure #{order + 1}'}: {note}",
            )

        if label is None:
            paper.add_gap(
                "unlabelled_figure",
                f"A figure at position {order + 1} has no label; "
                "it is kept but cannot be numbered.",
            )
        paper.figures.append(figure)

    # --- sections ------------------------------------------------------------
    abstract_xml = _first(r"<abstract[^>]*>(.*?)</abstract>", xml)
    if abstract_xml:
        text = strip_markup(abstract_xml)
        paper.sections.append(
            Section(
                kind=SectionKind.ABSTRACT,
                title="Abstract",
                spans=[new_span(s, SectionKind.ABSTRACT) for s in split_sentences(text)],
            )
        )

    body = _first(r"<body>(.*?)</body>", xml) or ""
    for sec_xml in top_level_sections(body):
        title_text = _first(r"<title>(.*?)</title>", sec_xml)
        title = strip_markup(title_text) if title_text else ""
        kind = classify_section(title)
        # Paragraphs from this section AND every subsection beneath it.
        # Methods are nested ("Methods" > "AAV injection" > <p>), so reading
        # only the outer level silently loses the injection volumes,
        # coordinates and thresholds that make a protocol reproducible.
        paragraphs = [strip_markup(p) for p in _blocks("p", sec_xml)]
        text = " ".join(p for p in paragraphs if p)
        if not text:
            continue
        paper.sections.append(
            Section(
                kind=kind,
                title=title or kind.value.title(),
                spans=[new_span(s, kind) for s in split_sentences(text)],
            )
        )

    # --- supplementary material ---------------------------------------------
    for block in _blocks("supplementary-material", xml):
        label_xml = _first(r"<label>(.*?)</label>", block)
        text = strip_markup(block)
        label = strip_markup(label_xml) if label_xml else (text[:60] or "Supplementary item")
        paper.supplementary.append(
            SupplementaryItem(label=label, description=text[:400], available=False)
        )
    # The same items are sometimes listed twice in one file.
    seen: set[str] = set()
    unique: list[SupplementaryItem] = []
    for item in paper.supplementary:
        key = item.label.lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)
    paper.supplementary = unique

    # --- rights --------------------------------------------------------------
    has_body = any(
        s.kind in (SectionKind.RESULTS, SectionKind.METHODS, SectionKind.INTRO)
        for s in paper.sections
    )
    paper.rights_tier = rights_tier(paper.licence, has_body or bool(paper.figures))
    if paper.licence is None:
        paper.add_gap(
            "restricted_rights",
            "The paper states no licence, so its figures may not be redisplayed. "
            "Figures will be rendered from the reader's own copy.",
        )

    # --- missing narrative ---------------------------------------------------
    _check_narrative(paper)
    return paper


def _check_narrative(paper: Paper) -> None:
    """Record a Gap when the Results prose is missing or is caption text."""
    captions = " ".join(f.caption_text for f in paper.figures)
    results = [s for s in paper.sections if s.kind is SectionKind.RESULTS]

    if not results:
        if paper.figures:
            paper.add_gap(
                "missing_narrative",
                "This paper's open version has no Results section. The "
                "walkthrough is built from the figures, captions and methods.",
            )
        return

    text = " ".join(s.text for s in results)
    overlap = narrative_is_captions(text, captions)
    if overlap >= NARRATIVE_OVERLAP_LIMIT:
        paper.add_gap(
            "missing_narrative",
            f"The Results headings are present but {overlap:.0%} of the text "
            "under them repeats the figure captions, so this paper's open "
            "version has no Results prose. The walkthrough is built from the "
            "figures, captions and methods.",
        )

    for kind, name in ((SectionKind.INTRO, "Introduction"), (SectionKind.DISCUSSION, "Discussion")):
        if len(paper.section_text(kind)) < 200:
            paper.add_gap(
                "missing_framing",
                f"The {name} is empty in this paper's open version, so the "
                "authors' own framing and caveats are not available.",
            )


def read_jats_file(path: str | Path, paper_id: str = "") -> Paper:
    p = Path(path)
    return read_jats(p.read_text(encoding="utf-8", errors="replace"), paper_id or p.stem)
