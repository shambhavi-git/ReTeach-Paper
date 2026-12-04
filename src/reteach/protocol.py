"""Rebuild the full experimental protocol by following "as described previously".

Between 90 and 96 percent of biology papers use methods shortcuts ("as
described previously (23)"), and a large cancer reproducibility project could
not design protocols for any of 193 experiments from the papers alone. This
module follows those shortcuts one level and assembles a merged protocol in
which every step says where it came from.

Honesty is the point. A reconstructed protocol presented as complete when it is
not is worse than none, so three failures are kept distinct (``GapKind``):

  PAYWALLED   the chain ends where we cannot read the cited paper
  DIFFERS     the cited paper describes something other than what this paper did
  NOT_STATED  nobody states it: no citation, ambiguous citation, a modification
              whose details are not given, or the cited paper omits the step

plus UNRESOLVED_REFERENCE when the shortcut cites something we cannot identify.

Design rules:
  - One level only. A cited paper's own shortcuts are recorded, never followed.
  - Only Methods shortcuts that point at a procedure are followed, never
    background citations.
  - Every step text is a verbatim quotation, checked against the source span.
    The model decides what refers to what; it never writes protocol text.
  - No network access here. Reference lookup and paper fetching are injected.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from enum import Enum
from typing import Callable, Iterable, Optional, Protocol as TypingProtocol, Sequence

from .jats import strip_markup
from .model import Paper, SectionKind, Span
from .verify import normalise_quote, quote_matches


# --------------------------------------------------------------------------
# Model client (stub Protocol; the real one lives in llm.py)
# --------------------------------------------------------------------------

try:  # pragma: no cover - depends on the parallel build
    from .llm import ModelClient  # type: ignore
except Exception:  # pragma: no cover

    class ModelClient(TypingProtocol):  # type: ignore[no-redef]
        def complete(self, prompt: str, images=None, system: Optional[str] = None) -> str: ...


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------


class GapKind(str, Enum):
    PAYWALLED = "paywalled"
    DIFFERS = "differs"
    NOT_STATED = "not_stated"
    UNRESOLVED_REFERENCE = "unresolved_reference"


class Origin(str, Enum):
    THIS_PAPER = "this_paper"
    CITED_PAPER = "cited_paper"
    NOT_FOUND = "not_found"


@dataclass
class Reference:
    key: str  # xml id, e.g. "B23"
    number: Optional[int] = None  # position in the list, 1-based
    doi: Optional[str] = None
    doi_source: Optional[str] = None  # "jats" | "crossref"
    title: str = ""
    authors: list[str] = field(default_factory=list)  # surnames
    year: Optional[int] = None
    journal: str = ""
    raw: str = ""


@dataclass
class Shortcut:
    span_id: str
    sentence: str
    phrase: str
    kind: str  # "described" | "modified" | "see"
    ref_keys: list[str] = field(default_factory=list)
    modified: bool = False
    #: set by the interpreter step
    topic: str = ""
    followed_keys: list[str] = field(default_factory=list)
    ambiguous: bool = False


@dataclass
class ProtocolGap:
    kind: GapKind
    detail: str
    span_id: Optional[str] = None
    ref_key: Optional[str] = None
    doi: Optional[str] = None


@dataclass
class ProtocolStep:
    text: str  # verbatim quotation ("" for a gap placeholder)
    origin: Origin
    span_id: Optional[str] = None
    source_doi: Optional[str] = None
    source_ref: Optional[str] = None  # reference key
    topic: str = ""
    quantities: list[str] = field(default_factory=list)
    gap: Optional[GapKind] = None
    note: str = ""

    @property
    def label(self) -> str:
        if self.origin is Origin.THIS_PAPER:
            return "this paper"
        if self.origin is Origin.CITED_PAPER:
            return f"cited paper {self.source_doi or self.source_ref or ''}".strip()
        return "not found"


@dataclass
class FetchResult:
    """What a paper source returns. ``status``: "open", "paywalled", "not_found"."""

    status: str
    paper: Optional[Paper] = None


@dataclass
class Protocol:
    steps: list[ProtocolStep] = field(default_factory=list)
    gaps: list[ProtocolGap] = field(default_factory=list)
    shortcuts: list[Shortcut] = field(default_factory=list)
    references: dict[str, Reference] = field(default_factory=dict)
    #: shortcuts inside cited papers, recorded but not followed (one level only)
    unfollowed_deeper: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return not self.gaps

    def gaps_of(self, kind: GapKind) -> list[ProtocolGap]:
        return [g for g in self.gaps if g.kind is kind]

    def render(self) -> str:
        """Plain-text protocol, every line labelled with where it came from."""
        lines = []
        for st in self.steps:
            tag = f"[{st.label}]"
            if st.gap:
                tag += f" [{st.gap.value.upper()}]"
            body = st.text or "(step missing)"
            lines.append(f"{tag} {body}" + (f"  ({st.note})" if st.note else ""))
        if self.complete:
            lines.append("No gaps detected.")
        else:
            lines.append("INCOMPLETE: " + "; ".join(f"{g.kind.value}: {g.detail}" for g in self.gaps))
        return "\n".join(lines)


# --------------------------------------------------------------------------
# 0. Parse the reference list from JATS
# --------------------------------------------------------------------------

_DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"<>]+", re.I)


def clean_doi(text: str) -> Optional[str]:
    m = _DOI_RE.search(text or "")
    if not m:
        return None
    return m.group(0).rstrip(".,;)]").lower()


def _grab(pattern: str, text: str) -> str:
    m = re.search(pattern, text, re.S)
    return m.group(1) if m else ""


def parse_references(xml: str) -> dict[str, Reference]:
    """Reference list from JATS, keyed by xml id, DOIs taken from any of the
    ways publishers store them (pub-id, ext-link, or plain text)."""
    out: dict[str, Reference] = {}
    for i, m in enumerate(re.finditer(r"<ref(?=[\s>])([^>]*)>(.*?)</ref>", xml, re.S), start=1):
        attrs, body = m.group(1), m.group(2)
        key = _grab(r'\bid="([^"]+)"', attrs) or f"ref{i}"
        doi = None
        pm = re.search(r'<pub-id[^>]*pub-id-type="doi"[^>]*>(.*?)</pub-id>', body, re.S)
        if pm:
            doi = clean_doi(strip_markup(pm.group(1)))
        if not doi:
            doi = clean_doi(body.replace("%2F", "/"))
        title = strip_markup(_grab(r"<article-title[^>]*>(.*?)</article-title>", body))
        year = _grab(r"<year[^>]*>(\d{4})", body)
        label = strip_markup(_grab(r"<label>(.*?)</label>", body)).strip("[]().")
        out[key] = Reference(
            key=key,
            number=int(label) if label.isdigit() else i,
            doi=doi,
            doi_source="jats" if doi else None,
            title=title,
            authors=[strip_markup(s) for s in re.findall(r"<surname[^>]*>(.*?)</surname>", body, re.S)],
            year=int(year) if year else None,
            journal=strip_markup(_grab(r"<source[^>]*>(.*?)</source>", body)),
            raw=strip_markup(body),
        )
    return out


# --------------------------------------------------------------------------
# 1. Detect shortcuts
# --------------------------------------------------------------------------

_PHRASES: list[tuple[str, str]] = [
    (r"as\s+(?:previously\s+)?(?:described|reported|published|detailed|outlined|performed|established|"
     r"documented)(?:\s+(?:previously|before|elsewhere|earlier|in|by|for))?", "described"),
    (r"(?:described|reported|published|detailed|performed)\s+(?:previously|before|elsewhere|earlier)", "described"),
    (r"as\s+(?:in|per)\s+ref(?:s|erences?)?\b\.?", "described"),
    (r"(?:following|per|using|according\s+to)\s+(?:the\s+|a\s+|our\s+)?(?:previously\s+published\s+)?"
     r"(?:protocol|method|procedure|approach|technique)s?\b", "described"),
    (r"(?:modified|adapted|derived)\s+from", "modified"),
    (r"with\s+(?:minor\s+|slight\s+|some\s+)?modifications?", "modified"),
    (r"\(\s*see\s+(?:refs?\.?\s*)?[\[\d]", "see"),
    (r"\bsee\s+(?:refs?\.?\s*)?[\[\d]", "see"),
]
_PHRASE_RES = [(re.compile(p, re.I), k) for p, k in _PHRASES]

_NUM_LIST = r"\d{1,3}(?:\s*[,;]\s*\d{1,3}|\s*[-–—]\s*\d{1,3})*"
_MARKERS = [
    re.compile(r"\[\s*(" + _NUM_LIST + r")\s*\]"),
    re.compile(r"\(\s*(?:see\s+)?(?:refs?\.?\s*)?(" + _NUM_LIST + r")\s*\)", re.I),
    re.compile(r"\brefs?(?:erences?)?\.?\s*(" + _NUM_LIST + r")", re.I),
    # superscript numbers flattened onto the phrase: "described previously23"
    re.compile(r"(?<=previously)(" + _NUM_LIST + r")(?=[\s.,;)]|$)|(?<=described)(" + _NUM_LIST + r")(?=[\s.,;)]|$)"),
]
_AUTHOR_YEAR = re.compile(
    r"\b([A-Z][A-Za-zÀ-ſ'\-]+)(?:\s+et\s+al\.?|\s+and\s+[A-Z][A-Za-z'\-]+|\s*&\s*[A-Z][A-Za-z'\-]+)?"
    r",?\s*((?:19|20)\d{2})[a-z]?\b"
)
_UNIT_AFTER = re.compile(r"^\s*(?:°|%|mm|µ|μ|mg|ml|ul|nm|min|h\b|s\b|kda|rpm|x\b|×)", re.I)


def _expand_numbers(spec: str) -> list[int]:
    nums: list[int] = []
    for part in re.split(r"[,;]", spec):
        part = part.strip()
        rng = re.split(r"\s*[-–—]\s*", part)
        if len(rng) == 2 and rng[0].isdigit() and rng[1].isdigit():
            a, b = int(rng[0]), int(rng[1])
            if 0 < a <= b and b - a < 50:
                nums.extend(range(a, b + 1))
        elif part.isdigit():
            nums.append(int(part))
    return nums


def citations_in(sentence: str, references: dict[str, Reference]) -> list[str]:
    """Reference keys cited in a sentence, in order, no duplicates."""
    by_number = {r.number: r.key for r in references.values() if r.number is not None}
    found: list[str] = []

    def add(key: Optional[str]) -> None:
        if key and key not in found:
            found.append(key)

    for rx in _MARKERS:
        for m in rx.finditer(sentence):
            if _UNIT_AFTER.match(sentence[m.end():m.end() + 8]):
                continue
            for n in _expand_numbers(next(g for g in m.groups() if g)):
                add(by_number.get(n))
    for m in _AUTHOR_YEAR.finditer(sentence):
        sur, year = m.group(1).lower(), int(m.group(2))
        for r in references.values():
            if r.year == year and r.authors and r.authors[0].lower() == sur:
                add(r.key)
    return found


def _first_phrase(text: str) -> Optional[tuple[str, str]]:
    best = None
    for rx, kind in _PHRASE_RES:
        m = rx.search(text)
        if m and (best is None or m.start() < best[2]):
            best = (m.group(0), kind, m.start())
    return (best[0], best[1]) if best else None


def detect_shortcuts(paper: Paper, references: dict[str, Reference]) -> list[Shortcut]:
    """Every Methods sentence that defers to another source, linked to the
    references it cites. A shortcut with no resolvable citation is still
    returned (with empty ``ref_keys``) because "as described previously" with
    nothing behind it is itself a finding."""
    out: list[Shortcut] = []
    for sec in paper.sections_of(SectionKind.METHODS):
        for sp in sec.spans:
            hit = _first_phrase(sp.text)
            if hit is None:
                continue
            phrase, kind = hit
            out.append(
                Shortcut(
                    span_id=sp.id,
                    sentence=sp.text,
                    phrase=phrase,
                    kind=kind,
                    ref_keys=citations_in(sp.text, references),
                    modified=kind == "modified" or bool(re.search(r"\bmodif|\badapt", sp.text, re.I)),
                )
            )
    return out


# --------------------------------------------------------------------------
# 2. Resolve references to DOIs
# --------------------------------------------------------------------------

#: A lookup takes a Reference and returns candidates, best first:
#: [{"doi": ..., "title": ..., "year": ...}, ...]
Lookup = Callable[[Reference], Sequence[dict]]


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", normalise_quote(text))


def candidate_matches(ref: Reference, cand: dict, threshold: float = 0.85) -> bool:
    """Accept a Crossref candidate only if its title really is the reference's
    and the year agrees. The first result is right about 96 percent of the
    time, so about one in twenty five would otherwise be a wrong paper
    presented as the source."""
    ctitle = _tokens(cand.get("title") or "")
    if not ctitle or not cand.get("doi"):
        return False
    cyear = cand.get("year")
    if ref.year and cyear and abs(int(cyear) - ref.year) > 1:
        return False
    if ref.title:
        a, b = " ".join(_tokens(ref.title)), " ".join(ctitle)
        return SequenceMatcher(None, a, b).ratio() >= threshold
    hay = set(_tokens(ref.raw))
    return bool(hay) and sum(t in hay for t in ctitle) / len(ctitle) >= threshold


def resolve_reference(ref: Reference, lookup: Optional[Lookup] = None) -> Reference:
    """Fill ``ref.doi``. JATS DOIs win; otherwise the first lookup candidate
    that survives ``candidate_matches``. Leaves ``doi`` None if none does."""
    if ref.doi:
        ref.doi_source = ref.doi_source or "jats"
        return ref
    if lookup is None:
        return ref
    try:
        cands = list(lookup(ref) or [])
    except Exception:
        return ref
    for cand in cands[:3]:
        if candidate_matches(ref, cand):
            ref.doi = clean_doi(cand["doi"])
            ref.doi_source = "crossref"
            break
    return ref


def crossref_lookup(ref: Reference, timeout: float = 10.0) -> list[dict]:  # pragma: no cover - network
    """Default Crossref bibliographic lookup. Not used in tests."""
    import urllib.parse
    import urllib.request

    q = urllib.parse.urlencode({"query.bibliographic": ref.raw or ref.title, "rows": 3})
    req = urllib.request.Request(
        f"https://api.crossref.org/works?{q}", headers={"User-Agent": "reteach-paper/0.1"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        items = json.load(resp)["message"]["items"]
    out = []
    for it in items:
        year = ((it.get("issued") or {}).get("date-parts") or [[None]])[0][0]
        out.append({"doi": it.get("DOI"), "title": (it.get("title") or [""])[0], "year": year})
    return out


# --------------------------------------------------------------------------
# Model calls
# --------------------------------------------------------------------------

_SYSTEM = (
    "You are a careful methods reader. Answer only from the text provided. "
    "Never fill gaps from general knowledge. Reply with JSON only."
)


def parse_json(text: str) -> Optional[dict]:
    """Tolerant JSON extraction: plain, fenced, or surrounded by prose."""
    if not text:
        return None
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    inner = text[text.find("{"): text.rfind("}") + 1] if "{" in text else ""
    for cand in (text, inner):
        try:
            val = json.loads(cand)
            return val if isinstance(val, dict) else None
        except (ValueError, TypeError):
            continue
    return None


def _safe_complete(client: ModelClient, prompt: str) -> str:
    try:
        return client.complete(prompt, images=None, system=_SYSTEM) or ""
    except Exception:
        return ""


def interpret_shortcut(client: ModelClient, sc: Shortcut, refs: dict[str, Reference]) -> None:
    """Ask the model what the shortcut defers to and which cited paper holds it.

    Sets ``topic``, ``followed_keys`` and ``ambiguous``. If the model gives
    nothing usable, only an unambiguous single citation is followed.
    """
    cands = [refs[k] for k in sc.ref_keys if k in refs]
    listing = "\n".join(f"- {r.key}: {r.title or r.raw[:160]}" for r in cands) or "(none)"
    prompt = (
        "A Methods sentence defers part of its procedure to earlier work.\n"
        f"SENTENCE: {sc.sentence}\n"
        f"CITED REFERENCES:\n{listing}\n\n"
        'Return JSON: {"topic": short name of the procedure deferred, '
        '"refers_to": [reference keys that actually describe that procedure], '
        '"depends": true if the sentence relies on the cited work for procedural detail '
        "(false for background citations)}. Choose only from the listed keys."
    )
    data = parse_json(_safe_complete(client, prompt))
    if data is None:
        sc.followed_keys = [c.key for c in cands] if len(cands) == 1 else []
        sc.ambiguous = len(cands) > 1
        return
    sc.topic = str(data.get("topic") or "").strip()
    if data.get("depends") is False:
        sc.followed_keys = []
        return
    chosen = [k for k in (data.get("refers_to") or []) if k in sc.ref_keys]
    if not chosen and len(cands) == 1:
        chosen = [cands[0].key]
    sc.followed_keys = chosen
    sc.ambiguous = bool(cands) and not chosen


def _methods_spans(paper: Paper) -> list[Span]:
    return [sp for sec in paper.sections_of(SectionKind.METHODS) for sp in sec.spans]


def extract_from_cited(
    client: ModelClient, sc: Shortcut, cited: Paper
) -> tuple[str, str, list[tuple[Span, str]]]:
    """Ask the model for the cited paper's text on the deferred procedure.

    Returns (match, difference, [(span, quote)]); match is "same", "partial",
    "different" or "none". Quotes are verified against the cited paper's own
    spans; anything not found verbatim is dropped.
    """
    spans = _methods_spans(cited)
    if not spans:
        return "none", "the cited paper has no Methods section we could read", []
    body = "\n".join(f"[{sp.id}] {sp.text}" for sp in spans)
    prompt = (
        "This paper's Methods defer a procedure to a cited paper.\n"
        f"CITING SENTENCE: {sc.sentence}\n"
        f"PROCEDURE: {sc.topic or '(unspecified)'}\n\n"
        f"CITED PAPER METHODS (span ids in brackets):\n{body}\n\n"
        'Return JSON: {"match": "same" | "partial" | "different" | "none", '
        '"difference": what differs, if anything, "steps": [{"span_id": id, '
        '"quote": exact words copied from that span}]}. '
        '"different" means the cited paper describes another procedure, organism or '
        'system than the one the citing sentence uses; "none" means the cited text does '
        "not contain this procedure. Quote exactly, never paraphrase."
    )
    data = parse_json(_safe_complete(client, prompt))
    if data is None:
        return "none", "the model returned nothing usable", []
    match = str(data.get("match") or "none").lower()
    if match not in {"same", "partial", "different", "none"}:
        match = "none"
    by_id = {sp.id: sp for sp in spans}
    kept: list[tuple[Span, str]] = []
    for item in data.get("steps") or []:
        if not isinstance(item, dict):
            continue
        quote = str(item.get("quote") or "").strip()
        if not quote:
            continue
        sp = by_id.get(str(item.get("span_id")))
        if sp is None or not quote_matches(quote, sp.text):
            sp = next((s for s in spans if quote_matches(quote, s.text)), None)
        if sp is not None:
            kept.append((sp, quote))
    if match != "none" and not kept:
        match = "none"
    return match, str(data.get("difference") or "").strip(), kept


# --------------------------------------------------------------------------
# Quantities
# --------------------------------------------------------------------------

_QTY = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:°\s?C|%|mM|µM|μM|nM|pM|M\b|mg/ml|µg/ml|μg/ml|ng/ml|mg|µg|μg|ng|ml|mL|µl|μl|µL|μL|"
    r"rpm|×\s?g|x\s?g|min(?:utes?)?|h(?:ours?|rs?)?\b|s(?:ec(?:onds?)?)?\b|days?|weeks?|kDa|bp|nm|µm|μm|mm)",
    re.I,
)


def quantities_in(text: str) -> list[str]:
    """Concentrations, temperatures, timings and speeds mentioned in a step."""
    return [m.group(0).strip() for m in _QTY.finditer(text)]


# --------------------------------------------------------------------------
# 3-5. Follow one level and assemble
# --------------------------------------------------------------------------

#: Fetches a cited paper by DOI.
Fetcher = Callable[[str], FetchResult]


def build_protocol(
    paper: Paper,
    references: dict[str, Reference],
    client: ModelClient,
    fetch: Optional[Fetcher] = None,
    lookup: Optional[Lookup] = None,
    max_followed: int = 12,
) -> Protocol:
    """Merged protocol for one paper.

    Steps come out in Methods order. After each sentence that defers to a
    cited paper, the cited paper's quoted steps follow (labelled), or a
    labelled gap step takes their place. Nothing is inferred.
    """
    shortcuts = detect_shortcuts(paper, references)
    proto = Protocol(shortcuts=shortcuts, references=references)
    by_span = {sc.span_id: sc for sc in shortcuts}
    cache: dict[str, FetchResult] = {}  # one fetch per cited paper
    budget = max_followed

    for sp in _methods_spans(paper):
        proto.steps.append(
            ProtocolStep(text=sp.text, origin=Origin.THIS_PAPER, span_id=sp.id,
                         quantities=quantities_in(sp.text))
        )
        sc = by_span.get(sp.id)
        if sc is None:
            continue

        if not sc.ref_keys:
            _gap(proto, sc, GapKind.NOT_STATED,
                 f"'{sc.phrase}' defers to earlier work but cites nothing, so the source is unknown")
            continue

        interpret_shortcut(client, sc, references)
        if not sc.followed_keys:
            if sc.ambiguous:
                _gap(proto, sc, GapKind.NOT_STATED,
                     f"'{sc.phrase}' cites {len(sc.ref_keys)} references and which one holds the "
                     "procedure is unclear, so none was followed")
            continue  # background citation: not a protocol dependency

        for key in sc.followed_keys:
            ref = resolve_reference(references[key], lookup)
            if budget <= 0:
                _gap(proto, sc, GapKind.NOT_STATED,
                     "follow limit reached; this citation was not followed", ref)
                continue
            budget -= 1
            _follow(proto, sc, ref, client, fetch, cache)

        if sc.modified:
            _gap(proto, sc, GapKind.NOT_STATED,
                 "the authors say they modified the cited procedure; any change not written in "
                 "their own sentence is not stated anywhere")
    return proto


def _gap(proto: Protocol, sc: Shortcut, kind: GapKind, detail: str, ref: Optional[Reference] = None) -> None:
    proto.gaps.append(
        ProtocolGap(kind=kind, detail=detail, span_id=sc.span_id,
                    ref_key=ref.key if ref else None, doi=ref.doi if ref else None)
    )
    proto.steps.append(
        ProtocolStep(text="", origin=Origin.NOT_FOUND, span_id=sc.span_id, topic=sc.topic,
                     source_doi=ref.doi if ref else None, source_ref=ref.key if ref else None,
                     gap=kind, note=detail)
    )


def _follow(proto: Protocol, sc: Shortcut, ref: Reference, client: ModelClient,
            fetch: Optional[Fetcher], cache: dict[str, FetchResult]) -> None:
    if not ref.doi:
        _gap(proto, sc, GapKind.UNRESOLVED_REFERENCE,
             f"could not identify a DOI for reference {ref.key} ({(ref.title or ref.raw)[:80]})", ref)
        return
    if fetch is None:
        _gap(proto, sc, GapKind.PAYWALLED, f"no paper source configured; {ref.doi} not read", ref)
        return
    if ref.doi not in cache:
        try:
            cache[ref.doi] = fetch(ref.doi)
        except Exception:
            cache[ref.doi] = FetchResult(status="not_found")
    res = cache[ref.doi]
    if res.status != "open" or res.paper is None:
        why = "behind a paywall" if res.status == "paywalled" else "no open full text found"
        _gap(proto, sc, GapKind.PAYWALLED,
             f"the chain ends at {ref.doi}: {why}, so this step cannot be read", ref)
        return

    match, difference, kept = extract_from_cited(client, sc, res.paper)
    if match == "none":
        _gap(proto, sc, GapKind.NOT_STATED,
             f"{ref.doi} was read but does not state this procedure"
             + (f" ({difference})" if difference else "")
             + "; it may be in a supplement or in work it cites in turn", ref)
        _note_deeper(proto, res.paper, kept, ref)
        return

    gap = GapKind.DIFFERS if match == "different" else None
    for sp, quote in kept:
        if gap:
            note = difference or "the cited paper describes something different"
        elif match == "partial" and difference:
            note = f"partial match: {difference}"
        else:
            note = ""
        proto.steps.append(
            ProtocolStep(text=quote, origin=Origin.CITED_PAPER, span_id=sp.id, source_doi=ref.doi,
                         source_ref=ref.key, topic=sc.topic, quantities=quantities_in(quote),
                         gap=gap, note=note)
        )
    if gap:
        proto.gaps.append(ProtocolGap(
            kind=GapKind.DIFFERS,
            detail=f"{ref.doi} describes something different from this paper"
                   + (f": {difference}" if difference else "")
                   + "; its text is shown for context and is not this paper's protocol",
            span_id=sc.span_id, ref_key=ref.key, doi=ref.doi))
    elif match == "partial":
        proto.gaps.append(ProtocolGap(
            kind=GapKind.NOT_STATED,
            detail=f"{ref.doi} covers only part of this procedure"
                   + (f": {difference}" if difference else ""),
            span_id=sc.span_id, ref_key=ref.key, doi=ref.doi))
    _note_deeper(proto, res.paper, kept, ref)


def _note_deeper(proto: Protocol, cited: Paper, kept: Iterable[tuple[Span, str]], ref: Reference) -> None:
    """Record, without following, shortcuts inside the cited text we used."""
    used = {sp.id for sp, _ in kept}
    for sp in _methods_spans(cited):
        if (not used or sp.id in used) and _first_phrase(sp.text):
            proto.unfollowed_deeper.append(
                f"{ref.doi}: '{sp.text[:120]}' defers again; not followed (one level only)"
            )
