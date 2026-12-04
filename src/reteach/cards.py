"""Evidence cards and citation export: how reading turns into writing.

Every step of a walkthrough is already a claim, the evidence for it and a
source. A card is that triple made portable: the claim, the exact quote that
supports it, where it sits in the paper, how we know it (the evidence label)
and the full citation, so a reader can paste it into their own writing.

Three rules shape the design:

  - Every card must pass ``verify.verify()``. Cards are built *through* the
    verifier; a statement it drops never becomes a card.
  - A card carries the scope of its claim (species, sex, n, model system).
    When a claim drops scope that its source states, the scope is restored
    on the card rather than left out. "Ablation abolished calling" must not
    travel without "in male mice, n = 7".
  - The miscitation check is ADVISORY. Human agreement on miscitation labels
    is only kappa ~0.31, so the output is "worth checking, here is why",
    never "this citation is wrong". There is deliberately no verdict field
    that says a citation is wrong or right.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping, Optional, Sequence

from .jats import strip_markup
from .model import Paper, SectionKind, Span
from .verify import (
    ABSOLUTE_LANGUAGE,
    SCOPE_PATTERNS,
    Evidence,
    Finding,
    Statement,
    label_for,
    lost_scope,
    normalise_quote,
    numbers_in,
    scope_in,
    verify,
)

# --- citation ----------------------------------------------------------------


@dataclass
class Author:
    family: str
    given: str = ""

    @property
    def initials(self) -> str:
        parts = re.split(r"[\s.\-]+", self.given.strip())
        return "".join(p[0].upper() for p in parts if p)

    def display(self) -> str:
        return f"{self.family} {self.initials}".strip()

    def bibtex(self) -> str:
        return f"{self.family}, {self.given}" if self.given else f"{{{self.family}}}"


@dataclass
class Citation:
    """The paper's own metadata, in a form every reference manager accepts.

    Nothing here is guessed: fields we could not read stay empty and are
    omitted from exports rather than invented.
    """

    title: str = ""
    authors: list[Author] = field(default_factory=list)
    journal: str = ""
    year: Optional[int] = None
    doi: Optional[str] = None
    volume: str = ""
    issue: str = ""
    pages: str = ""
    pmcid: str = ""

    @property
    def url(self) -> str:
        return f"https://doi.org/{self.doi}" if self.doi else ""

    @property
    def complete(self) -> bool:
        return bool(self.title and self.authors and self.year and (self.journal or self.doi))

    def missing(self) -> list[str]:
        out = []
        if not self.title:
            out.append("title")
        if not self.authors:
            out.append("authors")
        if not self.year:
            out.append("year")
        if not self.journal:
            out.append("journal")
        if not self.doi:
            out.append("doi")
        return out

    def key(self) -> str:
        """A BibTeX key like ``smith2021place``."""
        family = self.authors[0].family if self.authors else "anon"
        family = unicodedata.normalize("NFKD", family).encode("ascii", "ignore").decode()
        family = re.sub(r"[^A-Za-z]", "", family).lower() or "anon"
        word = ""
        for w in re.findall(r"[A-Za-z]+", self.title):
            if w.lower() not in {"a", "an", "the", "of", "on", "in", "and", "for"}:
                word = w.lower()
                break
        return f"{family}{self.year or ''}{word}"

    def formatted(self) -> str:
        """A readable reference line (not a house style; export for that)."""
        names = [a.display() for a in self.authors]
        if len(names) > 6:
            names = names[:6] + ["et al."]
        bits = [", ".join(names) + "." if names else "", f"{self.title.rstrip('.')}." if self.title else ""]
        venue = self.journal
        if self.year:
            venue = f"{venue} ({self.year})" if venue else f"({self.year})"
        if self.volume:
            venue += f" {self.volume}"
            if self.issue:
                venue += f"({self.issue})"
        if self.pages:
            venue += f":{self.pages}"
        if venue:
            bits.append(venue + ".")
        if self.doi:
            bits.append(f"doi:{self.doi}")
        return " ".join(b for b in bits if b)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "authors": [{"family": a.family, "given": a.given} for a in self.authors],
            "journal": self.journal,
            "year": self.year,
            "doi": self.doi,
            "volume": self.volume,
            "issue": self.issue,
            "pages": self.pages,
            "pmcid": self.pmcid,
        }


def _tag(tag: str, xml: str) -> str:
    m = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", xml, re.S)
    return strip_markup(m.group(1)) if m else ""


def authors_from_jats(xml: str) -> list[Author]:
    """Author names from JATS ``<contrib>`` elements; editors are skipped."""
    out: list[Author] = []
    for m in re.finditer(r"<contrib\b([^>]*)>(.*?)</contrib>", xml, re.S):
        attrs, body = m.group(1), m.group(2)
        if "contrib-type" in attrs and 'contrib-type="author"' not in attrs:
            continue
        family = _tag("surname", body)
        if family:
            out.append(Author(family=family, given=_tag("given-names", body)))
        else:
            collab = _tag("collab", body)
            if collab:
                out.append(Author(family=collab))
    return out


def citation_from_paper(
    paper: Paper, *, authors: Sequence[Author] = (), jats_xml: Optional[str] = None
) -> Citation:
    """Build the record from the Paper's own metadata.

    ``Paper`` does not hold authors, so pass the JATS (``jats_xml``) or a list
    of ``authors``. Volume, issue, pages and PMCID are read from the JATS when
    given. Missing fields stay empty.
    """
    cit = Citation(
        title=paper.title,
        authors=list(authors),
        journal=paper.journal,
        year=paper.year,
        doi=paper.doi,
    )
    if jats_xml:
        front_m = re.search(r"<front\b.*?</front>", jats_xml, re.S)
        front = front_m.group(0) if front_m else jats_xml
        if not cit.authors:
            cit.authors = authors_from_jats(front)
        cit.volume = _tag("volume", front)
        cit.issue = _tag("issue", front)
        fpage, lpage = _tag("fpage", front), _tag("lpage", front)
        cit.pages = f"{fpage}-{lpage}" if fpage and lpage else (fpage or _tag("elocation-id", front))
        pm = re.search(r'<article-id[^>]*pub-id-type="(?:pmcid|pmc)"[^>]*>(.*?)</article-id>', front, re.S)
        if pm:
            cit.pmcid = strip_markup(pm.group(1))
    return cit


# --- scope -------------------------------------------------------------------


def scope_details(sources: Sequence[str]) -> dict[str, list[str]]:
    """The scope qualifiers the sources actually state, by category."""
    out: dict[str, list[str]] = {}
    for name, pattern in SCOPE_PATTERNS.items():
        seen: list[str] = []
        for text in sources:
            for m in pattern.finditer(text):
                token = re.sub(r"\s+", " ", m.group(0)).strip()
                if token.lower() not in (s.lower() for s in seen):
                    seen.append(token)
        if seen:
            out[name] = seen
    return out


def scope_text(scope: Mapping[str, Sequence[str]]) -> str:
    return ", ".join(tok for toks in scope.values() for tok in toks)


# --- cards -------------------------------------------------------------------


@dataclass
class EvidenceCard:
    claim: str  # as the walkthrough said it
    evidence: Evidence
    quote: str = ""  # the exact supporting words
    span_ids: list[str] = field(default_factory=list)
    reference: str = ""  # "Results", "Figure 2 (caption)" ...
    page: str = ""  # only when a page map was supplied; never guessed
    citation: Citation = field(default_factory=Citation)
    #: Scope the source states, by category. Travels with the claim.
    scope: dict[str, list[str]] = field(default_factory=dict)
    #: Scope categories the original claim had dropped (restored in ``text``).
    scope_restored: list[str] = field(default_factory=list)
    #: The claim as it must be quoted, with any lost scope put back.
    text: str = ""
    approximate: bool = False
    #: Advisory only. See ``CitationCheck``.
    citation_check: Optional["CitationCheck"] = None

    @property
    def provenance(self) -> str:
        return label_for(self.evidence)

    @property
    def hedged(self) -> bool:
        return self.evidence.needs_hedging

    def statement(self) -> Statement:
        """The card as the verifier sees it."""
        return Statement(
            text=self.text or self.claim,
            evidence=self.evidence,
            span_ids=list(self.span_ids),
            quote=self.quote or None,
            approximate=self.approximate,
        )

    def to_dict(self) -> dict:
        d = {
            "claim": self.text or self.claim,
            "original_claim": self.claim,
            "quote": self.quote,
            "reference": self.reference,
            "page": self.page,
            "evidence": self.evidence.value,
            "provenance": self.provenance,
            "from_paper": self.evidence.is_from_paper,
            "hedged": self.hedged,
            "approximate": self.approximate,
            "span_ids": list(self.span_ids),
            "scope": {k: list(v) for k, v in self.scope.items()},
            "scope_restored": list(self.scope_restored),
            "citation": self.citation.to_dict(),
            "citation_text": self.citation.formatted(),
        }
        if self.citation_check is not None:
            d["citation_check"] = self.citation_check.to_dict()
        return d


@dataclass
class CardSet:
    cards: list[EvidenceCard] = field(default_factory=list)
    #: Statements the verifier refused. They are not cards and are listed so
    #: the caller can see what was lost, never silently.
    dropped: list[Finding] = field(default_factory=list)
    #: Non-fatal verifier notes (hedges, absolute language).
    notes: list[Finding] = field(default_factory=list)
    citation: Citation = field(default_factory=Citation)

    def __len__(self) -> int:
        return len(self.cards)

    def to_markdown(self) -> str:
        return render_markdown(self.cards, citation=self.citation)

    def to_json(self, indent: int = 2) -> str:
        return render_json(self.cards, citation=self.citation, indent=indent)


def _reference_for(span: Optional[Span], paper: Paper) -> str:
    if span is None:
        return ""
    if span.figure_label:
        return f"{span.figure_label} (caption)"
    title = ""
    for sec in paper.sections:
        if any(s.id == span.id for s in sec.spans):
            title = sec.title
            break
    kind = span.section.value.title()
    return f"{kind} ({title})" if title and title.lower() != span.section.value else kind


def _best_quote(claim: str, texts: Sequence[str]) -> str:
    """The cited span that shares the most words with the claim, verbatim."""
    words = set(re.findall(r"[a-z0-9]+", claim.lower()))
    best, best_score = "", -1
    for t in texts:
        score = len(words & set(re.findall(r"[a-z0-9]+", t.lower())))
        if score > best_score:
            best, best_score = t, score
    return best.strip()


def build_cards(
    statements: Sequence[Statement],
    paper: Paper,
    *,
    citation: Optional[Citation] = None,
    pages: Optional[Mapping[str, str]] = None,
    claimed_sources: Sequence[SectionKind] = (),
) -> CardSet:
    """Turn walkthrough statements into evidence cards, through the verifier.

    - A statement with no ``quote`` gets the cited span that best matches the
      claim, verbatim, as its quote.
    - If the claim drops scope its sources state, the scope is appended to the
      card's text and recorded in ``scope_restored``.
    - Every card is verified; anything dropped is reported in ``dropped``.
    """
    citation = citation or citation_from_paper(paper)
    pages = pages or {}
    spans = paper.spans()
    out = CardSet(citation=citation)

    for st in statements:
        span_objs = [spans[sid] for sid in st.span_ids if sid in spans]
        texts = [s.text for s in span_objs]
        from_paper = st.evidence.is_from_paper
        quote = st.quote or (_best_quote(st.text, texts) if texts and from_paper else "")
        # Scope comes from the span carrying the quote, falling back to all.
        qn = normalise_quote(quote) if quote else ""
        quote_span = next((s for s in span_objs if qn and qn in normalise_quote(s.text)), None)
        scope_sources = [quote_span.text] if quote_span else texts
        scope = scope_details(scope_sources) if from_paper else {}
        lost = sorted(lost_scope(st.text, scope_sources)) if from_paper else []
        text = st.text
        if lost:
            restored = scope_text({k: v for k, v in scope.items() if k in lost})
            text = f"{st.text.rstrip()} (scope stated in the source: {restored})"
        first = quote_span or (span_objs[0] if span_objs else None)
        card = EvidenceCard(
            claim=st.text,
            evidence=st.evidence,
            quote=quote,
            span_ids=list(st.span_ids),
            reference=_reference_for(first, paper),
            page=pages.get(first.id, "") if first else "",
            citation=citation,
            scope=scope,
            scope_restored=lost,
            text=text,
            approximate=st.approximate,
        )
        result = verify([card.statement()], paper, claimed_sources=claimed_sources)
        if result.kept:
            out.cards.append(card)
        out.dropped.extend(result.dropped)
        out.notes.extend(f for f in result.findings if f.severity != "drop")
    return out


def verify_cards(cards: Sequence[EvidenceCard], paper: Paper):
    """Run the verifier over finished cards. Returns the VerificationResult."""
    return verify([c.statement() for c in cards], paper)


# --- advisory miscitation check ---------------------------------------------

ADVISORY_NOTICE = (
    "Advisory only. Human reviewers agree on miscitation labels only modestly "
    "(kappa about 0.31), so this flags places worth checking against the cited "
    "paper. It is not a finding that the citation is wrong."
)


class CheckStatus(str, Enum):
    #: Deliberately not "supported": absence of a flag proves nothing.
    NO_CONCERNS_FOUND = "no_concerns_found"
    WORTH_CHECKING = "worth_checking"
    COULD_NOT_CHECK = "could_not_check"


@dataclass
class CitationCheck:
    cited: str  # who is cited, as the paper cites them
    status: CheckStatus
    reasons: list[str] = field(default_factory=list)
    #: "full text", "abstract" or "unavailable": how much we could read.
    basis: str = "unavailable"
    notice: str = ADVISORY_NOTICE

    def to_dict(self) -> dict:
        return {
            "cited": self.cited,
            "status": self.status.value,
            "reasons": list(self.reasons),
            "basis": self.basis,
            "notice": self.notice,
        }

    def message(self) -> str:
        if self.status is CheckStatus.COULD_NOT_CHECK:
            return f"Could not check this against {self.cited}: " + "; ".join(self.reasons)
        if self.status is CheckStatus.WORTH_CHECKING:
            return f"Worth checking against {self.cited}: " + "; ".join(self.reasons)
        return f"No concerns found against {self.cited} (this is not confirmation)."


_STOP = frozenset(
    "a an the of and or in on at to for with by from as is are was were be been this that these those it its "
    "we our their they which who than then there here also can could may might not no into over after before "
    "between during using used use has have had did does do but however thus study results shown show showed".split()
)
_UP = re.compile(
    r"\b(increas\w*|higher|enhanc\w*|elevat\w*|upregulat\w*|up-regulat\w*|promot\w*|activat\w*|induc\w*|improv\w*)\b",
    re.I,
)
_DOWN = re.compile(
    r"\b(decreas\w*|reduc\w*|lower\w*|abolish\w*|suppress\w*|inhibit\w*|downregulat\w*|down-regulat\w*|"
    r"impair\w*|attenuat\w*|diminish\w*)\b",
    re.I,
)
_NEG = re.compile(r"\b(no|not|neither|nor|without|failed to|did not|does not|unchanged|no significant)\b", re.I)
_NULL_RESULT = re.compile(r"\b(no significant|did not|failed to|no effect|not significantly)\b", re.I)


def _content_stems(text: str) -> set[str]:
    return {w[:5] for w in re.findall(r"[a-z][a-z\-]{2,}", text.lower()) if w not in _STOP}


def check_citation(
    claim: str,
    cited_text: Optional[str],
    *,
    cited: str,
    basis: str = "abstract",
) -> CitationCheck:
    """Advise whether a claim attributed to another paper is worth checking.

    ``claim`` is what this paper says the cited work found. ``cited_text`` is
    what we could read of the cited work (``basis`` says how much: "abstract"
    or "full text"). Every reason is phrased as something to look at, never
    as a verdict.
    """
    if not cited_text or not cited_text.strip() or basis == "unavailable":
        return CitationCheck(
            cited=cited,
            status=CheckStatus.COULD_NOT_CHECK,
            reasons=["the cited paper's text is not available to us"],
            basis="unavailable",
        )

    reasons: list[str] = []

    unmatched = numbers_in(claim) - numbers_in(cited_text)
    if unmatched:
        reasons.append(
            f"the claim gives number(s) {', '.join(sorted(unmatched))} that do not appear in the cited {basis}"
        )

    for cat in sorted(scope_in(claim) - scope_in(cited_text)):
        if cat == "n":
            continue  # sample sizes are covered by the number check
        reasons.append(f"the claim states {cat.replace('_', ' ')} that the cited {basis} does not mention")
    cs = {m.group(0).lower() for m in SCOPE_PATTERNS["species"].finditer(claim)}
    ds = {m.group(0).lower() for m in SCOPE_PATTERNS["species"].finditer(cited_text)}
    if cs and ds and not (cs & ds):
        reasons.append(f"species differ: claim says {', '.join(sorted(cs))}, cited {basis} says {', '.join(sorted(ds))}")

    claim_up, claim_down = bool(_UP.search(claim)), bool(_DOWN.search(claim))
    cited_up, cited_down = bool(_UP.search(cited_text)), bool(_DOWN.search(cited_text))
    if claim_up and not claim_down and cited_down and not cited_up:
        reasons.append("the claim describes an increase where the cited text describes a decrease")
    if claim_down and not claim_up and cited_up and not cited_down:
        reasons.append("the claim describes a decrease where the cited text describes an increase")

    claim_neg = bool(_NEG.search(claim))
    if claim_neg and not _NEG.search(cited_text):
        reasons.append("the claim reports a null or negative result; the cited text contains no negation")
    elif not claim_neg and _NULL_RESULT.search(cited_text):
        reasons.append("the cited text reports a null or negative result somewhere; the claim does not")

    if ABSOLUTE_LANGUAGE.search(claim) and not ABSOLUTE_LANGUAGE.search(cited_text):
        reasons.append("the claim uses absolute language the cited text does not")

    cstems = _content_stems(claim)
    if len(cstems) >= 4:
        overlap = len(cstems & _content_stems(cited_text)) / len(cstems)
        if overlap < 0.35:
            reasons.append(
                f"little vocabulary in common with the cited {basis} ({overlap:.0%} of the claim's key terms)"
            )

    if not reasons:
        return CitationCheck(cited=cited, status=CheckStatus.NO_CONCERNS_FOUND, basis=basis)
    if basis == "abstract":
        reasons.append("only the abstract was read, so detail may sit in the full text")
    return CitationCheck(cited=cited, status=CheckStatus.WORTH_CHECKING, reasons=reasons, basis=basis)


def attach_citation_check(
    card: EvidenceCard, cited_text: Optional[str], *, cited: str, basis: str = "abstract"
) -> CitationCheck:
    """Check a card whose claim is attributed to another paper."""
    card.citation_check = check_citation(card.text or card.claim, cited_text, cited=cited, basis=basis)
    return card.citation_check


# --- citation export ---------------------------------------------------------

_BIBTEX_ESCAPES = {"&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_"}


def _bib_escape(text: str) -> str:
    return "".join(_BIBTEX_ESCAPES.get(c, c) for c in text)


def to_bibtex(citation: Citation, key: Optional[str] = None) -> str:
    """A BibTeX ``@article`` entry. Empty fields are omitted, not invented."""
    fields: list[tuple[str, str]] = []
    if citation.authors:
        fields.append(("author", " and ".join(_bib_escape(a.bibtex()) for a in citation.authors)))
    if citation.title:
        # Double braces keep the title's capitalisation as published.
        fields.append(("title", "{" + _bib_escape(citation.title) + "}"))
    if citation.journal:
        fields.append(("journal", _bib_escape(citation.journal)))
    if citation.year:
        fields.append(("year", str(citation.year)))
    if citation.volume:
        fields.append(("volume", citation.volume))
    if citation.issue:
        fields.append(("number", citation.issue))
    if citation.pages:
        fields.append(("pages", citation.pages.replace("-", "--")))
    if citation.doi:
        fields.append(("doi", citation.doi))
        fields.append(("url", citation.url))
    lines = [f"@article{{{key or citation.key()},"]
    lines += [f"  {name} = {{{value}}}," for name, value in fields]
    lines.append("}")
    return "\n".join(lines) + "\n"


def to_ris(citation: Citation) -> str:
    """A RIS record (TY JOUR)."""
    lines = ["TY  - JOUR"]
    for a in citation.authors:
        lines.append(f"AU  - {a.family}, {a.given}" if a.given else f"AU  - {a.family}")
    if citation.title:
        lines.append(f"TI  - {citation.title}")
    if citation.journal:
        lines.append(f"JO  - {citation.journal}")
    if citation.year:
        lines.append(f"PY  - {citation.year}")
    if citation.volume:
        lines.append(f"VL  - {citation.volume}")
    if citation.issue:
        lines.append(f"IS  - {citation.issue}")
    if citation.pages:
        parts = citation.pages.split("-", 1)
        lines.append(f"SP  - {parts[0]}")
        if len(parts) > 1:
            lines.append(f"EP  - {parts[1]}")
    if citation.doi:
        lines.append(f"DO  - {citation.doi}")
        lines.append(f"UR  - {citation.url}")
    if citation.pmcid:
        lines.append(f"AN  - {citation.pmcid}")
    lines.append("ER  - ")
    return "\n".join(lines) + "\n"


def _html(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def zotero_item(citation: Citation, notes: Sequence[str] = ()) -> dict:
    """One Zotero ``journalArticle`` item, in Zotero's own JSON schema."""
    item: dict = {
        "itemType": "journalArticle",
        "title": citation.title,
        "creators": [
            (
                {"creatorType": "author", "lastName": a.family, "firstName": a.given}
                if a.given
                else {"creatorType": "author", "name": a.family}
            )
            for a in citation.authors
        ],
        "publicationTitle": citation.journal,
        "date": str(citation.year) if citation.year else "",
        "volume": citation.volume,
        "issue": citation.issue,
        "pages": citation.pages,
        "DOI": citation.doi or "",
        "url": citation.url,
        "extra": f"PMCID: {citation.pmcid}" if citation.pmcid else "",
        "tags": [],
    }
    if notes:
        item["notes"] = [{"itemType": "note", "note": n} for n in notes]
    return item


def to_zotero_json(citation: Citation, cards: Sequence[EvidenceCard] = (), indent: int = 2) -> str:
    """Zotero-compatible JSON (a list of items). Cards become child notes."""
    notes = []
    for c in cards:
        where = ", ".join(x for x in (c.reference, f"p. {c.page}" if c.page else "") if x)
        body = f"<p>{_html(c.text or c.claim)}</p>"
        if c.quote:
            body += f"<blockquote>{_html(c.quote)}</blockquote>"
        body += f"<p><em>{_html(c.provenance)}{'; ' + _html(where) if where else ''}</em></p>"
        notes.append(body)
    return json.dumps([zotero_item(citation, notes)], indent=indent, ensure_ascii=False)


# --- rendering ---------------------------------------------------------------


def render_markdown(cards: Sequence[EvidenceCard], *, citation: Optional[Citation] = None) -> str:
    """Cards as Markdown. Provenance and hedging are always visible."""
    lines: list[str] = []
    if citation is None and cards:
        citation = cards[0].citation
    if citation is not None and (citation.title or citation.authors):
        lines += [f"# Evidence cards: {citation.title}", "", f"Source: {citation.formatted()}", ""]
    for i, c in enumerate(cards, 1):
        lines += [f"## Card {i}", "", f"**Claim:** {c.text or c.claim}", ""]
        if c.quote:
            lines += [f"> {c.quote}", ""]
        where = c.reference + (f", p. {c.page}" if c.page else "")
        lines.append(f"- **Where:** {where or 'not located'}")
        lines.append(f"- **How we know:** {c.provenance}")
        if c.hedged:
            lines.append("- **Caution:** not a fact from this paper; do not cite it as one.")
        if c.approximate:
            lines.append("- **Note:** values read off a figure are approximate.")
        if c.scope:
            lines.append(f"- **Scope:** {scope_text(c.scope)}")
        if c.scope_restored:
            lines.append(
                f"- **Scope restored:** the original wording left out {', '.join(c.scope_restored).replace('_', ' ')}"
            )
        if c.citation_check is not None:
            lines.append(f"- **Citation check (advisory):** {c.citation_check.message()}")
            lines.append(f"  - _{c.citation_check.notice}_")
        lines += [f"- **Cite:** {c.citation.formatted()}", ""]
    return "\n".join(lines).rstrip() + "\n"


def render_json(cards: Sequence[EvidenceCard], *, citation: Optional[Citation] = None, indent: int = 2) -> str:
    if citation is None and cards:
        citation = cards[0].citation
    doc = {
        "citation": citation.to_dict() if citation else None,
        "cards": [c.to_dict() for c in cards],
    }
    return json.dumps(doc, indent=indent, ensure_ascii=False)
