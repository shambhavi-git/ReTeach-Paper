"""Verified facts: the only thing allowed to reach a reader.

The 2026-12-04 audit (docs/AUDIT-2026-12-04.md) found that model-written text
reached the walkthrough without ever passing the verifier, and that the
verifier itself could be walked past: a "background" label skipped every
check, a quote with "not" deleted still matched, and a model that cited no
span was quietly given the caption's spans.

This module closes that by making verification a type boundary. A ``Fact``
exists in a ``FactBook`` only if it passed ``check``; teaching may only cite
fact ids. The rules:

  - **Evidence comes from the spans, not from the model.** A fact citing a
    Methods sentence is labelled Methods whatever the model said.
  - **A paper fact needs a verbatim quote, in order.** Not a bag of words: the
    quote must appear contiguously (typography aside), and negation and
    direction words must match exactly.
  - **The reader sees the model's paraphrase only when it is grounded.** It
    must carry no number, negation or direction the quote lacks, keep the
    quote's scope (species, n, sex, preparation) and share most of its content
    words. Otherwise the reader is shown the paper's own words instead. That
    is a transformation, never a loss: the quote is the more accurate text.
  - **Labels that skip checks are rationed.** Background is allowed only for
    defining a term the paper does not define; assessment only for caveats
    and appraisal, and it must give its reasoning and point at what it judges.
    Image reads are always marked as read from the figure.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Iterable, Optional, Sequence

from .model import Paper, SectionKind, Span
from .verify import ABSOLUTE_LANGUAGE, Evidence, label_for, lost_scope, normalise_quote

__all__ = [
    "Fact",
    "FactBook",
    "Dropped",
    "evidence_for_spans",
    "quote_in_order",
    "grounded",
    "NEGATIONS",
]

#: Fields an assessment may fill. Anything else labelled "assessment" is a
#: model trying to state a fact without a source.
ASSESSMENT_FIELDS = frozenset({"caveat", "assessment", "relevance"})
#: Fields a background (non-paper) statement may fill.
BACKGROUND_FIELDS = frozenset({"term", "analogy"})
#: Fields that may be read off the image.
IMAGE_FIELDS = frozenset({"image_text", "plot_type", "shows"})

NEGATIONS = re.compile(
    r"\b(not|no|never|without|neither|nor|none|absent|absence|lack(?:s|ed|ing)?|"
    r"fail(?:s|ed)? to|unchanged|did ?n[o']t|does ?n[o']t|was ?n[o']t|were ?n[o']t|"
    r"cannot|insignificant|non-?significant|n\.s\.)\b",
    re.I,
)
_UP = re.compile(r"\b(increas\w*|higher|elevat\w*|enhanc\w*|rais\w*|rise|rose|gain\w*|more|greater|larger|up-?regulat\w*|potentiat\w*|activat\w*|promot\w*)\b", re.I)
_DOWN = re.compile(r"\b(decreas\w*|lower|reduc\w*|diminish\w*|declin\w*|fell|fall\w*|loss|lost|less|fewer|smaller|down-?regulat\w*|suppress\w*|inhibit\w*|abolish\w*|impair\w*|attenuat\w*|block\w*)\b", re.I)

_STOP = frozenset(
    "a an the of in on at to for and or but with by from as is are was were be been being this that these "
    "those it its their there which who whom whose than then into onto over under after before during while "
    "we our they them he she his her also both each either such can could may might will would should".split()
)


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", normalise_quote(text))


def _content(text: str) -> set[str]:
    return {w for w in _words(text) if w not in _STOP and len(w) > 2}


def _numbers(text: str) -> set[str]:
    try:
        from .extract import number_tokens  # richer: number words, context
    except ImportError:  # pragma: no cover - extract.py optional during build
        number_tokens = None  # type: ignore[assignment]
    if number_tokens is not None:
        try:
            return {n for n, _ in number_tokens(text)}
        except Exception:  # noqa: BLE001
            pass
    out = set()
    for m in re.finditer(r"(?<![\w.])(\d+(?:[.,]\d+)?)", text):
        try:
            out.add(f"{float(m.group(1).replace(',', '')):g}")
        except ValueError:
            continue
    return out


def quote_in_order(quote: str, source: str, threshold: float = 0.92) -> bool:
    """Is ``quote`` a contiguous passage of ``source``, typography aside?

    Exact substring after normalisation passes. Otherwise the best-matching
    window of the same length must reach ``threshold`` similarity *and* carry
    exactly the same negation and direction words, so a dropped "not" or a
    swapped "increased" never passes as a near match.
    """
    q, s = normalise_quote(quote), normalise_quote(source)
    if len(q) < 8:
        return False
    if q in s:
        return True
    qw, sw = q.split(), s.split()
    if len(qw) < 5 or len(sw) < len(qw):
        return False
    best = 0.0
    best_window = ""
    n = len(qw)
    for i in range(0, len(sw) - n + 1):
        window = " ".join(sw[i : i + n])
        ratio = SequenceMatcher(None, q, window, autojunk=False).ratio()
        if ratio > best:
            best, best_window = ratio, window
    if best < threshold:
        return False
    return _polarity(q) == _polarity(best_window)


def _polarity(text: str) -> tuple[tuple[str, ...], bool, bool]:
    negs = tuple(sorted(m.group(0).lower().replace(" ", "") for m in NEGATIONS.finditer(text)))
    return negs, bool(_UP.search(text)), bool(_DOWN.search(text))


def grounded(text: str, quote: str) -> tuple[bool, str]:
    """Whether a paraphrase may be shown in place of its quote; why not if not."""
    if not text.strip():
        return False, "empty paraphrase"
    extra_numbers = _numbers(text) - _numbers(quote)
    if extra_numbers:
        return False, f"numbers not in the source: {', '.join(sorted(extra_numbers))}"
    if bool(NEGATIONS.search(text)) != bool(NEGATIONS.search(quote)):
        return False, "negation differs from the source"
    t_up, t_down = bool(_UP.search(text)), bool(_DOWN.search(text))
    q_up, q_down = bool(_UP.search(quote)), bool(_DOWN.search(quote))
    if (t_up and not q_up and q_down) or (t_down and not q_down and q_up):
        return False, "direction differs from the source"
    if lost_scope(text, [quote]):
        return False, f"loses scope from the source: {', '.join(sorted(lost_scope(text, [quote])))}"
    if ABSOLUTE_LANGUAGE.search(text) and not ABSOLUTE_LANGUAGE.search(quote):
        return False, "stronger language than the source"
    content = _content(text)
    if content:
        overlap = len(content & _content(quote)) / len(content)
        if overlap < 0.5:
            return False, "paraphrase shares too few words with the source"
    return True, ""


def evidence_for_spans(spans: Sequence[Span]) -> Evidence:
    """The evidence label a set of spans supports, decided by where they are.

    The weakest-claimed wins: a fact resting on a caption and a Results
    sentence is labelled as the Results text, because that is where a reader
    would check it; one resting only on Methods is Methods.
    """
    kinds = {s.section for s in spans}
    if any(s.figure_label is not None for s in spans) and kinds <= {SectionKind.OTHER}:
        return Evidence.CAPTION
    if kinds and kinds <= {SectionKind.METHODS}:
        return Evidence.METHODS
    non_caption = [s for s in spans if s.figure_label is None]
    if non_caption:
        if all(s.section is SectionKind.METHODS for s in non_caption):
            return Evidence.METHODS
        return Evidence.BODY
    return Evidence.CAPTION


@dataclass
class Fact:
    id: str
    text: str
    evidence: Evidence
    span_ids: list[str] = field(default_factory=list)
    quote: Optional[str] = None
    approximate: bool = False
    about: str = "paper"
    field: str = ""
    reasoning: str = ""
    #: True when the reader is shown the quote because the paraphrase failed.
    verbatim: bool = False

    @property
    def label(self) -> str:
        text = label_for(self.evidence)
        if self.evidence is Evidence.IMAGE and self.approximate:
            text += " (approximate)"
        if self.field == "analogy":
            text = "analogy, not from the paper"
        return text

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "text": self.text,
            "evidence": self.evidence.value,
            "label": self.label,
            "span_ids": list(self.span_ids),
            "quote": self.quote,
            "approximate": self.approximate,
            "about": self.about,
            "field": self.field,
            "reasoning": self.reasoning,
            "verbatim": self.verbatim,
        }


@dataclass
class Dropped:
    text: str
    problem: str
    about: str = ""
    field: str = ""

    def to_dict(self) -> dict:
        return {"text": self.text, "problem": self.problem, "about": self.about, "field": self.field}


class FactBook:
    """Every fact a paper's analysis may use, each one checked on entry."""

    def __init__(self, paper: Optional[Paper] = None, spans: Optional[dict[str, Span]] = None):
        self.paper = paper
        self.spans: dict[str, Span] = paper.spans() if paper is not None else dict(spans or {})
        self.facts: dict[str, Fact] = {}
        self.dropped: list[Dropped] = []
        self._n = 0
        self._seen: dict[tuple[str, str, str], str] = {}

    def __contains__(self, fact_id: str) -> bool:
        return fact_id in self.facts

    def get(self, fact_id: str) -> Optional[Fact]:
        return self.facts.get(fact_id)

    def about(self, target: str) -> list[Fact]:
        return [f for f in self.facts.values() if f.about == target]

    def _drop(self, text: str, problem: str, about: str, field_name: str) -> None:
        self.dropped.append(Dropped(text=text, problem=problem, about=about, field=field_name))

    def _store(self, fact: Fact) -> str:
        key = (fact.about, fact.field, normalise_quote(fact.text))
        if key in self._seen:
            return self._seen[key]
        self._n += 1
        fact.id = f"f{self._n}"
        self.facts[fact.id] = fact
        self._seen[key] = fact.id
        return fact.id

    # --- entry points -----------------------------------------------------------

    def from_span(self, span_id: str, *, about: str, field: str, text: Optional[str] = None) -> Optional[str]:
        """A fact that *is* a span (or an exact part of one): no model involved."""
        span = self.spans.get(span_id)
        if span is None:
            self._drop(text or span_id, f"span {span_id} does not exist", about, field)
            return None
        quote = text if text is not None else span.text
        if not quote_in_order(quote, span.text) and normalise_quote(quote) not in normalise_quote(span.text):
            self._drop(quote, "extracted text is not in its span", about, field)
            return None
        return self._store(
            Fact(id="", text=quote, evidence=evidence_for_spans([span]), span_ids=[span_id],
                 quote=quote, about=about, field=field, verbatim=True)
        )

    def from_model(
        self,
        *,
        text: str,
        quote: Optional[str],
        span_ids: Iterable[str],
        about: str,
        field: str,
    ) -> Optional[str]:
        """A paper fact the model extracted: quote checked, paraphrase grounded."""
        text = (text or "").strip()
        quote = (quote or "").strip()
        ids = [s for s in dict.fromkeys(span_ids or []) if s]
        missing = [s for s in ids if s not in self.spans]
        if missing:
            self._drop(text, f"cites span(s) that do not exist: {', '.join(missing)}", about, field)
            return None
        if not ids:
            self._drop(text, "cites no span of the paper", about, field)
            return None
        if not quote:
            self._drop(text, "gives no verbatim quote from the paper", about, field)
            return None
        spans = [self.spans[s] for s in ids]
        holder = next((s for s in spans if quote_in_order(quote, s.text)), None)
        if holder is None:
            joined = " ".join(s.text for s in spans)
            if not quote_in_order(quote, joined):
                self._drop(text or quote, "quotation does not appear in the cited span", about, field)
                return None
            holder_spans = spans
        else:
            holder_spans = [holder]
        ok, _why = grounded(text, quote) if text else (False, "no paraphrase")
        shown = text if ok else quote
        return self._store(
            Fact(
                id="",
                text=shown,
                evidence=evidence_for_spans(holder_spans),
                span_ids=[s.id for s in holder_spans],
                quote=quote,
                about=about,
                field=field,
                verbatim=not ok,
            )
        )

    def from_image(self, *, text: str, about: str, field: str) -> Optional[str]:
        """Something read off the figure image. Always labelled; never a paper fact."""
        text = (text or "").strip()
        if field not in IMAGE_FIELDS:
            self._drop(text, f"'{field}' may not be read from the image", about, field)
            return None
        if not text:
            return None
        return self._store(
            Fact(id="", text=text, evidence=Evidence.IMAGE, about=about, field=field,
                 approximate=bool(_numbers(text)) or field == "shows")
        )

    def assessment(self, *, text: str, reasoning: str, span_ids: Iterable[str], about: str, field: str = "caveat") -> Optional[str]:
        """Our judgement about the paper: must say why and point at what it judges."""
        text = (text or "").strip()
        ids = [s for s in dict.fromkeys(span_ids or []) if s]
        if field not in ASSESSMENT_FIELDS:
            self._drop(text, f"an assessment may not fill '{field}'", about, field)
            return None
        if not reasoning.strip():
            self._drop(text, "an assessment must give its reasoning", about, field)
            return None
        missing = [s for s in ids if s not in self.spans]
        if missing or not ids:
            self._drop(text, "an assessment must point at the sentences it judges", about, field)
            return None
        sources = " ".join(self.spans[s].text for s in ids)
        invented = _numbers(text) - _numbers(sources)
        if invented:
            self._drop(text, f"numbers not in the judged sentences: {', '.join(sorted(invented))}", about, field)
            return None
        return self._store(
            Fact(id="", text=text, evidence=Evidence.ASSESSMENT, span_ids=ids, about=about,
                 field=field, reasoning=reasoning.strip())
        )

    def assessment_from_facts(self, *, text: str, reasoning: str, about: str, field: str = "caveat") -> Optional[str]:
        """A deterministic judgement made by code (e.g. "n is not stated")."""
        return self._store(
            Fact(id="", text=text, evidence=Evidence.ASSESSMENT, about=about, field=field, reasoning=reasoning)
        )

    def background(self, *, text: str, about: str, field: str = "term") -> Optional[str]:
        """General knowledge the paper does not state, e.g. a term's definition."""
        text = (text or "").strip()
        if field not in BACKGROUND_FIELDS:
            self._drop(text, f"background may not fill '{field}'", about, field)
            return None
        if not text:
            return None
        return self._store(Fact(id="", text=text, evidence=Evidence.BACKGROUND, about=about, field=field))

    @classmethod
    def restore(cls, facts: dict[str, dict], spans: Optional[dict[str, dict]] = None) -> "FactBook":
        """Rebuild a book from its stored JSON, so a paper can be taught again
        without re-reading it. Stored facts were verified when first made."""
        book = cls(None, {
            sid: Span(id=sid, text=s.get("text", ""), section=SectionKind(s.get("section", "other")),
                      figure_label=s.get("figure"))
            for sid, s in (spans or {}).items()
        })
        for fid, d in facts.items():
            book.facts[fid] = Fact(
                id=fid, text=d["text"], evidence=Evidence(d["evidence"]), span_ids=list(d.get("span_ids", [])),
                quote=d.get("quote"), approximate=bool(d.get("approximate")), about=d.get("about", "paper"),
                field=d.get("field", ""), reasoning=d.get("reasoning", ""), verbatim=bool(d.get("verbatim")),
            )
        book._n = max((int(f[1:]) for f in book.facts if f[1:].isdigit()), default=0)
        for fid, fact in book.facts.items():
            book._seen[(fact.about, fact.field, normalise_quote(fact.text))] = fid
        return book

    # --- output -----------------------------------------------------------------

    def to_dict(self) -> dict:
        return {fid: f.to_dict() for fid, f in self.facts.items()}

    def cited_spans(self) -> dict[str, dict]:
        out: dict[str, dict] = {}
        for fact in self.facts.values():
            for sid in fact.span_ids:
                span = self.spans.get(sid)
                if span is not None:
                    out[sid] = {"text": span.text, "section": span.section.value, "figure": span.figure_label}
        return out


def normalise(text: str) -> str:
    return unicodedata.normalize("NFKC", text)
