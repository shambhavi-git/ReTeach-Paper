"""What happened to this paper after it was published.

A paper is not a fixed object. It gets retracted, corrected, flagged with an
expression of concern, questioned on PubPeer, and contradicted by later work.
None of that is in the PDF, and a reader who only has the PDF cannot see it.

The evidence that this matters is the strongest in the whole USP document:
Thelwall 2025 found that **0 of 6,510** ChatGPT reports on retracted or
flagged papers mentioned the problem, and the model endorsed retracted claims
about two-thirds of the time. A general model cannot fix this from its
weights, because the weights were frozen before the retraction. It needs live
metadata, which is what this module fetches.

Design rules, and why each one is here
--------------------------------------

**1. Three states, never two.** ``RETRACTED``, ``CLEAN`` and ``UNKNOWN`` are
distinct, and ``UNKNOWN`` is the default. "We checked Crossref and it lists no
retraction" and "Crossref did not answer" are different facts, and the second
must never be rendered as the first. A false clean bill of health is worse
than no check at all: it converts the reader's uncertainty into misplaced
confidence. Every source therefore records its own :class:`SourceStatus`, and
the combined :class:`Provenance` is only ``checked`` when a source actually
answered.

**2. Every response is verified.** Earlier in this project 20 of 60 downloads
were HTML error pages saved as images, all with HTTP 200. The same failure is
waiting here: PubPeer answers a GET on its POST endpoint with an HTML 405, and
Crossref answers an unknown DOI with ``text/plain``. So :func:`_get_json`
checks the status, the content type and the parse, and treats anything else as
a failure to check, not as an absence of findings.

**3. Citation context is advisory.** Human agreement on whether a citation
contradicts the cited paper is only kappa ~0.3 (GAPS.md gap 4; scite's own
F-scores run 0.0-0.58). So this module reports *that* a paper is cited and by
whom, and never asserts "contradicted by". The flag it does raise is about the
citing paper's own retraction status, which is a fact, not a judgement.

**4. No personal details leave this machine.** The User-Agent is generic. We
do not send the user's name or email, and we do not register an API key even
where a service invites us to, because that would require their address.

Sources used, all public, all free, none requiring a key:
  - Crossref           ``update-to`` / ``updated-by`` / ``relation``
  - PubMed (E-utils)   publication types, e.g. "Retracted Publication"
  - PubPeer            comment counts, by POST (GET is refused)
  - bioRxiv/medRxiv    preprint versions and the published DOI link
  - OpenAlex           ``is_retracted`` and citing works

Usage::

    prov = check_doi("10.1016/S0140-6736(97)11096-0")
    print(prov.badge().line())
    # Retracted. 9 PubPeer comments. 3549 citations.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

__all__ = [
    "Status",
    "SourceStatus",
    "Notice",
    "NoticeKind",
    "PubPeerRecord",
    "PreprintRecord",
    "CitingWork",
    "CitationContext",
    "Provenance",
    "Badge",
    "HttpResponse",
    "HttpClient",
    "UrllibClient",
    "check_doi",
    "crossref_status",
    "pubmed_status",
    "pubpeer_status",
    "preprint_status",
    "citation_context",
]


# --------------------------------------------------------------------------
# Status vocabulary
# --------------------------------------------------------------------------


class Status(str, Enum):
    """The headline post-publication state of a paper.

    ``UNKNOWN`` is the default and is never an optimistic guess. It means we
    could not establish the state, which is a different thing from having
    established that the paper is fine.
    """

    RETRACTED = "retracted"
    WITHDRAWN = "withdrawn"
    CONCERN = "expression_of_concern"
    CORRECTED = "corrected"
    CLEAN = "no_notices_found"
    UNKNOWN = "could_not_check"

    @property
    def is_serious(self) -> bool:
        """Should this stop a reader from citing the paper as it stands?"""
        return self in {Status.RETRACTED, Status.WITHDRAWN, Status.CONCERN}

    @property
    def was_checked(self) -> bool:
        """False only for :attr:`UNKNOWN`."""
        return self is not Status.UNKNOWN


#: Ranked worst-first. Used to combine what several sources say.
_SEVERITY = {
    Status.RETRACTED: 5,
    Status.WITHDRAWN: 4,
    Status.CONCERN: 3,
    Status.CORRECTED: 2,
    Status.CLEAN: 1,
    Status.UNKNOWN: 0,
}


class NoticeKind(str, Enum):
    """The kind of editorial notice attached to a paper."""

    RETRACTION = "retraction"
    WITHDRAWAL = "withdrawal"
    EXPRESSION_OF_CONCERN = "expression_of_concern"
    CORRECTION = "correction"
    OTHER = "other"

    @property
    def status(self) -> Status:
        return {
            NoticeKind.RETRACTION: Status.RETRACTED,
            NoticeKind.WITHDRAWAL: Status.WITHDRAWN,
            NoticeKind.EXPRESSION_OF_CONCERN: Status.CONCERN,
            NoticeKind.CORRECTION: Status.CORRECTED,
            NoticeKind.OTHER: Status.CLEAN,
        }[self]


def _classify_notice(label: str) -> NoticeKind:
    """Map a free-text notice label onto a :class:`NoticeKind`.

    Crossref, PubMed and PubPeer all use different wording for the same thing
    ("retraction", "Retracted Publication", "RETRACTED"), so the matching is
    deliberately loose and case-insensitive.
    """
    text = (label or "").lower()
    # Order matters: "retracted and republished" is still a retraction, and
    # "expression of concern" must not be caught by the "concern" of a
    # correction notice.
    if "retract" in text:
        return NoticeKind.RETRACTION
    if "withdraw" in text:
        return NoticeKind.WITHDRAWAL
    if "concern" in text:
        return NoticeKind.EXPRESSION_OF_CONCERN
    if "correct" in text or "erratum" in text or "errata" in text:
        return NoticeKind.CORRECTION
    return NoticeKind.OTHER


@dataclass
class Notice:
    """One editorial notice: a retraction, correction or concern.

    ``doi`` points at the notice itself, which is what a reader should go and
    read. It is None when the source gave us only a PubMed id.
    """

    kind: NoticeKind
    label: str = ""
    doi: Optional[str] = None
    pmid: Optional[str] = None
    date: str = ""
    source: str = ""

    @property
    def url(self) -> Optional[str]:
        if self.doi:
            return f"https://doi.org/{self.doi}"
        if self.pmid:
            return f"https://pubmed.ncbi.nlm.nih.gov/{self.pmid}/"
        return None


@dataclass
class SourceStatus:
    """What one external source told us, and whether it answered at all.

    ``ok`` False means the source did not answer, or answered with something
    that was not usable JSON. In that case ``status`` stays
    :attr:`Status.UNKNOWN` and ``error`` says what went wrong. This is the
    distinction the whole module is built around.
    """

    name: str
    ok: bool = False
    status: Status = Status.UNKNOWN
    notices: list[Notice] = field(default_factory=list)
    error: str = ""
    url: str = ""
    #: Raw-ish detail worth showing a reader, e.g. the PubMed publication types.
    detail: dict[str, Any] = field(default_factory=dict)

    @property
    def checked(self) -> bool:
        return self.ok and self.status.was_checked


# --------------------------------------------------------------------------
# HTTP layer: small, injectable, and suspicious of everything
# --------------------------------------------------------------------------


@dataclass
class HttpResponse:
    status: int
    body: bytes
    content_type: str = ""
    url: str = ""


class HttpClient:
    """The interface the checks use. Tests supply a fake one.

    Keeping this abstract is what lets every test run offline. Nothing in this
    module creates a socket except :class:`UrllibClient`.
    """

    def request(
        self,
        url: str,
        *,
        data: Optional[bytes] = None,
        headers: Optional[dict[str, str]] = None,
        timeout: float = 20.0,
    ) -> HttpResponse:  # pragma: no cover - interface
        raise NotImplementedError


#: Generic and honest. It names the tool and its purpose, and nothing about
#: the person running it. Several of these APIs ask automated clients for a
#: contact address; we do not send one, because it is the user's, not ours.
USER_AGENT = "ReTeachPaper/0.1 (scholarly metadata lookup)"

#: Seconds between calls to the same host. Politeness, not a rate limiter we
#: are forced into: Crossref's public pool and E-utils both ask for restraint.
DEFAULT_DELAY = 0.34

#: Status codes worth trying again. 429 and 5xx are transient; 404 is not.
_RETRY_CODES = frozenset({408, 425, 429, 500, 502, 503, 504})


class UrllibClient(HttpClient):
    """The real client: stdlib only, polite, with backoff.

    It sleeps between requests to the same host and retries transient failures
    with exponential backoff. It never retries a 404, because a missing record
    is an answer.
    """

    def __init__(
        self,
        delay: float = DEFAULT_DELAY,
        retries: int = 2,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.delay = delay
        self.retries = retries
        self._sleep = sleep
        self._last_call: dict[str, float] = {}

    def _wait(self, url: str) -> None:
        host = urllib.parse.urlsplit(url).netloc
        last = self._last_call.get(host)
        now = time.monotonic()
        if last is not None:
            gap = self.delay - (now - last)
            if gap > 0:
                self._sleep(gap)
        self._last_call[host] = time.monotonic()

    def request(
        self,
        url: str,
        *,
        data: Optional[bytes] = None,
        headers: Optional[dict[str, str]] = None,
        timeout: float = 20.0,
    ) -> HttpResponse:
        hdrs = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if headers:
            hdrs.update(headers)

        last_error = ""
        for attempt in range(self.retries + 1):
            self._wait(url)
            req = urllib.request.Request(url, data=data, headers=hdrs)
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    return HttpResponse(
                        status=resp.status,
                        body=resp.read(),
                        content_type=resp.headers.get("Content-Type", ""),
                        url=resp.url,
                    )
            except urllib.error.HTTPError as exc:
                body = b""
                try:
                    body = exc.read()
                except Exception:  # noqa: BLE001 - body is best-effort
                    pass
                if exc.code not in _RETRY_CODES or attempt == self.retries:
                    return HttpResponse(
                        status=exc.code,
                        body=body,
                        content_type=exc.headers.get("Content-Type", "")
                        if exc.headers
                        else "",
                        url=url,
                    )
                last_error = f"HTTP {exc.code}"
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt == self.retries:
                    break
            # Exponential backoff: 0.5s, 1s, 2s ...
            self._sleep(0.5 * (2**attempt))

        return HttpResponse(status=0, body=b"", content_type="", url=url)


def _get_json(
    client: HttpClient,
    url: str,
    *,
    data: Optional[bytes] = None,
    headers: Optional[dict[str, str]] = None,
) -> tuple[Optional[Any], str]:
    """Fetch and parse JSON, or explain why not.

    Returns ``(payload, error)``. Exactly one is meaningful: a payload with an
    empty error, or None with an error string.

    This is the guard the project learned the hard way. Three things are
    checked, because all three have actually happened to us or to these APIs:

    1. **The status code.** A 404 from Crossref means "no such DOI".
    2. **The content type.** PubPeer answers a GET with an HTML 405 page and
       Crossref answers a bad DOI with ``text/plain``. An HTML body is an
       error page however encouraging its status line looks.
    3. **The parse.** A truncated or empty body must fail loudly here rather
       than silently become an empty result set.
    """
    try:
        resp = client.request(url, data=data, headers=headers)
    except Exception as exc:  # noqa: BLE001 - a client must never raise upward
        return None, f"request failed: {type(exc).__name__}"

    if resp.status == 0:
        return None, "no response (network error or timeout)"
    if resp.status == 404:
        return None, "not found (HTTP 404)"
    if resp.status != 200:
        return None, f"HTTP {resp.status}"

    ctype = (resp.content_type or "").lower()
    if ctype and "json" not in ctype:
        # The 20-of-60 bug: a 200 that is really an error page.
        return None, f"expected JSON, got {ctype.split(';')[0].strip() or 'unknown'}"

    body = resp.body or b""
    if not body.strip():
        return None, "empty response body"
    # Belt and braces: some servers mislabel HTML as JSON.
    if body.lstrip()[:1] in (b"<",):
        return None, "expected JSON, got an HTML/XML document"

    try:
        return json.loads(body.decode("utf-8", errors="replace")), ""
    except (ValueError, UnicodeDecodeError) as exc:
        return None, f"invalid JSON: {exc}"


def _normalise_doi(doi: str) -> str:
    """Strip any URL or ``doi:`` prefix and lowercase.

    Crossref and OpenAlex both return DOIs lowercased, and readers paste them
    in every imaginable form, so comparisons have to normalise first.
    """
    text = (doi or "").strip()
    for prefix in (
        "https://doi.org/",
        "http://doi.org/",
        "https://dx.doi.org/",
        "http://dx.doi.org/",
        "doi:",
    ):
        if text.lower().startswith(prefix):
            text = text[len(prefix) :]
            break
    return text.strip().lower()


# --------------------------------------------------------------------------
# 1. Crossref: retractions and corrections
# --------------------------------------------------------------------------

CROSSREF_URL = "https://api.crossref.org/works/{doi}"


def crossref_status(doi: str, client: HttpClient) -> SourceStatus:
    """Retraction and correction notices from Crossref.

    Crossref expresses this through two reciprocal fields:

    - ``updated-by``: notices that point *at* this paper. A retracted paper
      carries ``{"type": "retraction", "DOI": ...}`` here. This is the one we
      care about, and much of it is contributed by Retraction Watch.
    - ``update-to``: set on the *notice itself*, pointing back at the paper it
      retracts. We read it so that handing this function a retraction notice's
      DOI does not look like a clean paper.

    Absence of ``updated-by`` is reported as :attr:`Status.CLEAN`, which here
    means strictly "Crossref lists no notice", not "this paper is sound".
    Crossref's retraction coverage is known to be incomplete (SENIOR_
    RESEARCHERS.md section 2), which is exactly why we ask PubMed too.
    """
    norm = _normalise_doi(doi)
    url = CROSSREF_URL.format(doi=urllib.parse.quote(norm, safe=""))
    source = SourceStatus(name="crossref", url=url)

    payload, error = _get_json(client, url)
    if payload is None:
        source.error = error
        return source
    if not isinstance(payload, dict) or payload.get("status") != "ok":
        source.error = "unexpected Crossref payload"
        return source

    message = payload.get("message")
    if not isinstance(message, dict):
        source.error = "Crossref returned no work record"
        return source

    source.ok = True

    for entry in message.get("updated-by") or []:
        if not isinstance(entry, dict):
            continue
        label = entry.get("type") or entry.get("label") or ""
        source.notices.append(
            Notice(
                kind=_classify_notice(label),
                label=entry.get("label") or label,
                doi=_normalise_doi(entry.get("DOI") or "") or None,
                date=_date_parts(entry.get("updated")),
                source=entry.get("source") or "crossref",
            )
        )

    # This record may itself *be* a notice.
    for entry in message.get("update-to") or []:
        if not isinstance(entry, dict):
            continue
        label = entry.get("type") or entry.get("label") or ""
        kind = _classify_notice(label)
        source.detail.setdefault("is_notice_for", []).append(
            {"kind": kind.value, "doi": _normalise_doi(entry.get("DOI") or "")}
        )

    title = message.get("title") or []
    if title and isinstance(title, list):
        source.detail["title"] = str(title[0])
    if message.get("type"):
        source.detail["type"] = message["type"]

    # The only place a published DOI is linked to its preprint. bioRxiv's own
    # API cannot do this lookup, so it has to be carried from here.
    source.detail["has_preprint"] = check_crossref_preprint_relation(message)

    # Some publishers signal it only in the title, e.g. Elsevier's
    # "RETRACTED: ...". Worth recording, but not enough on its own to
    # declare a retraction, so it stays in detail.
    heading = str(source.detail.get("title", "")).lower()
    if heading.startswith("retracted") or heading.startswith("withdrawn"):
        source.detail["title_flag"] = True

    source.status = _worst([n.kind.status for n in source.notices]) or Status.CLEAN
    return source


def _date_parts(value: Any) -> str:
    """Render Crossref's ``date-parts`` as ``YYYY-MM-DD``, as far as it goes."""
    if not isinstance(value, dict):
        return ""
    parts = value.get("date-parts")
    if not (isinstance(parts, list) and parts and isinstance(parts[0], list)):
        return ""
    nums = [p for p in parts[0] if isinstance(p, int)]
    return "-".join(f"{n:02d}" if i else str(n) for i, n in enumerate(nums))


def _worst(statuses: list[Status]) -> Optional[Status]:
    """The most serious status in the list, or None if the list is empty."""
    real = [s for s in statuses if s is not Status.UNKNOWN]
    if not real:
        return None
    return max(real, key=lambda s: _SEVERITY[s])


# --------------------------------------------------------------------------
# 2. PubMed: publication types
# --------------------------------------------------------------------------

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

#: PubMed marks the *retracted paper* with this type, and the notice itself
#: with "Retraction of Publication". We must not confuse the two.
_PUBTYPE_MAP = {
    "retracted publication": NoticeKind.RETRACTION,
    "withdrawn publication": NoticeKind.WITHDRAWAL,
    "expression of concern": NoticeKind.EXPRESSION_OF_CONCERN,
    "corrected and republished article": NoticeKind.CORRECTION,
    "published erratum": NoticeKind.CORRECTION,
}

#: Types that mean "this record is the notice", not "this record was flagged".
_NOTICE_TYPES = {
    "retraction of publication",
    "expression of concern",
}


def pubmed_status(
    doi: str, client: HttpClient, pmid: Optional[str] = None
) -> SourceStatus:
    """Retraction status from PubMed's publication types.

    PubMed is a useful second opinion because its coverage of retractions
    differs from Crossref's; neither is complete, and a paper flagged in only
    one of them is common.

    Two calls: ``esearch`` to turn the DOI into a PMID (skipped when the
    caller already has one), then ``esummary`` for the publication types.
    """
    source = SourceStatus(name="pubmed")

    if not pmid:
        norm = _normalise_doi(doi)
        term = urllib.parse.quote(f"{norm}[doi]", safe="")
        search_url = f"{EUTILS}/esearch.fcgi?db=pubmed&term={term}&retmode=json"
        source.url = search_url
        payload, error = _get_json(client, search_url)
        if payload is None:
            source.error = error
            return source
        result = payload.get("esearchresult") if isinstance(payload, dict) else None
        ids = result.get("idlist") if isinstance(result, dict) else None
        if not ids:
            # A real answer: PubMed does not index this DOI. That is not a
            # retraction check, so the status stays UNKNOWN rather than CLEAN.
            source.ok = True
            source.error = "not indexed in PubMed"
            source.detail["indexed"] = False
            return source
        pmid = str(ids[0])

    source.detail["pmid"] = pmid
    summary_url = f"{EUTILS}/esummary.fcgi?db=pubmed&id={urllib.parse.quote(pmid)}&retmode=json"
    source.url = summary_url
    payload, error = _get_json(client, summary_url)
    if payload is None:
        source.error = error
        return source

    result = payload.get("result") if isinstance(payload, dict) else None
    record = result.get(pmid) if isinstance(result, dict) else None
    if not isinstance(record, dict) or record.get("error"):
        source.error = str(record.get("error")) if isinstance(record, dict) else (
            "no summary record"
        )
        return source

    source.ok = True
    pubtypes = [str(t) for t in (record.get("pubtype") or [])]
    source.detail["pubtypes"] = pubtypes
    if record.get("title"):
        source.detail["title"] = record["title"]

    for raw in pubtypes:
        low = raw.strip().lower()
        if low in _NOTICE_TYPES:
            source.detail.setdefault("is_notice", []).append(raw)
            continue
        kind = _PUBTYPE_MAP.get(low)
        if kind:
            source.notices.append(
                Notice(kind=kind, label=raw, pmid=pmid, source="pubmed")
            )

    source.status = _worst([n.kind.status for n in source.notices]) or Status.CLEAN
    return source


# --------------------------------------------------------------------------
# 3. PubPeer
# --------------------------------------------------------------------------

#: PubPeer's public lookup. It is POST-only: a GET returns an HTML 405 page,
#: which is precisely the trap ``_get_json`` exists to catch.
PUBPEER_URL = "https://pubpeer.com/v3/publications"


@dataclass
class PubPeerRecord:
    """What PubPeer holds for a paper.

    ``comment_count`` is the number of comments, not a verdict. PubPeer threads
    range from a typo to a documented image duplication, so the product must
    link to the thread and let the reader read it, never summarise it as
    "questioned".
    """

    found: bool = False
    comment_count: int = 0
    url: Optional[str] = None
    last_commented: str = ""
    title: str = ""


def pubpeer_status(doi: str, client: HttpClient) -> tuple[SourceStatus, PubPeerRecord]:
    """Whether PubPeer holds comments on this paper.

    The endpoint is unofficial and undocumented, and it may stop working or
    start requiring a key. When it does, this returns ``ok=False`` with the
    reason, and the badge says "could not check PubPeer" rather than implying
    silence means no comments. Guessing here would be the worst failure mode:
    PubPeer is where image-duplication problems surface years before any
    retraction notice appears.

    PubPeer also echoes the editorial notices it knows about, which we fold in
    as a third opinion alongside Crossref and PubMed.
    """
    norm = _normalise_doi(doi)
    source = SourceStatus(name="pubpeer", url=PUBPEER_URL)
    record = PubPeerRecord()

    body = json.dumps({"dois": [norm]}).encode("utf-8")
    payload, error = _get_json(
        client,
        PUBPEER_URL,
        data=body,
        headers={"Content-Type": "application/json"},
    )
    if payload is None:
        source.error = error
        return source, record

    if not isinstance(payload, dict) or "feedbacks" not in payload:
        source.error = "unexpected PubPeer payload"
        return source, record

    source.ok = True
    feedbacks = payload.get("feedbacks") or []
    match = None
    for entry in feedbacks:
        if isinstance(entry, dict) and _normalise_doi(str(entry.get("id", ""))) == norm:
            match = entry
            break

    if match is None:
        # A genuine answer: PubPeer has no record of this DOI.
        source.status = Status.CLEAN
        source.detail["comments"] = 0
        return source, record

    record.found = True
    record.comment_count = int(match.get("total_comments") or 0)
    record.url = match.get("url") or None
    record.last_commented = str(match.get("last_commented_at") or "")
    record.title = str(match.get("title") or "")
    source.detail["comments"] = record.comment_count

    for update in match.get("updates") or []:
        if not isinstance(update, dict):
            continue
        label = str(update.get("type") or "")
        content = update.get("content") if isinstance(update.get("content"), dict) else {}
        ident = content.get("identifier") if isinstance(content.get("identifier"), dict) else {}
        source.notices.append(
            Notice(
                kind=_classify_notice(label),
                label=label.title(),
                doi=_normalise_doi(str(ident.get("doi") or "")) or None,
                pmid=str(ident.get("pubmed")) if ident.get("pubmed") else None,
                source="pubpeer",
            )
        )

    source.status = _worst([n.kind.status for n in source.notices]) or Status.CLEAN
    return source, record


# --------------------------------------------------------------------------
# 4. Preprint
# --------------------------------------------------------------------------

BIORXIV_URL = "https://api.biorxiv.org/details/{server}/{doi}"


@dataclass
class PreprintRecord:
    """A linked preprint, if one exists.

    **This does not diff the two versions.** We report that a preprint exists,
    how many versions it had, and that the published paper may differ from it.
    Claiming a diff we have not computed would break the project's "paper
    first, never assume" rule, and the comparison is genuinely hard: the
    preprint's figures are often renumbered and its text reflowed.

    ``versions`` above 1 is the useful signal on its own: it means the authors
    revised the preprint in public, and those revisions are readable.
    """

    found: bool = False
    preprint_doi: Optional[str] = None
    server: str = ""
    versions: int = 0
    latest_date: str = ""
    published_doi: Optional[str] = None
    #: Always False. Present so no caller can mistake this for a diff.
    compared: bool = False

    @property
    def url(self) -> Optional[str]:
        return f"https://doi.org/{self.preprint_doi}" if self.preprint_doi else None

    def note(self) -> str:
        """The honest sentence to show a reader."""
        if not self.found:
            return "No linked bioRxiv or medRxiv preprint found."
        versions = (
            f" in {self.versions} versions" if self.versions > 1 else ""
        )
        return (
            f"A preprint exists{versions} ({self.preprint_doi}). "
            "The published version may differ; the two have not been compared."
        )


def preprint_status(
    doi: str, client: HttpClient, crossref: Optional[SourceStatus] = None
) -> tuple[SourceStatus, PreprintRecord]:
    """Find a bioRxiv/medRxiv preprint for a published DOI.

    The route matters. bioRxiv's ``details`` endpoint only accepts *preprint*
    DOIs: handed a journal DOI it answers HTTP 200 with
    ``{"messages": [{"status": "Both dates must be in yyyy-mm-dd format"}],
    "collection": []}``, an error dressed as success. So we get the preprint
    DOI from Crossref's ``relation.has-preprint`` first, and only then ask
    bioRxiv for its version history.

    When the input DOI is itself a ``10.1101/...`` preprint we query it
    directly and read the ``published`` field, which points the other way.
    """
    norm = _normalise_doi(doi)
    source = SourceStatus(name="preprint")
    record = PreprintRecord()

    preprint_doi: Optional[str] = None
    if norm.startswith("10.1101/"):
        preprint_doi = norm
    elif crossref is not None and crossref.ok:
        relation = crossref.detail.get("has_preprint") or []
        for candidate in relation:
            candidate = _normalise_doi(str(candidate))
            if candidate:
                preprint_doi = candidate
                break

    if not preprint_doi:
        # Nothing to look up. We did establish that Crossref declares no
        # preprint relation, but only if Crossref actually answered.
        if crossref is not None and crossref.ok:
            source.ok = True
            source.status = Status.CLEAN
            source.detail["has_preprint"] = False
        else:
            source.error = "no preprint DOI available to check"
        return source, record

    record.preprint_doi = preprint_doi

    for server in ("biorxiv", "medrxiv"):
        url = BIORXIV_URL.format(
            server=server, doi=urllib.parse.quote(preprint_doi, safe="/")
        )
        source.url = url
        payload, error = _get_json(client, url)
        if payload is None:
            source.error = error
            continue

        collection = payload.get("collection") if isinstance(payload, dict) else None
        if not collection:
            # The "error dressed as success" case, or simply the wrong server.
            messages = payload.get("messages") if isinstance(payload, dict) else None
            note = ""
            if isinstance(messages, list) and messages and isinstance(messages[0], dict):
                note = str(messages[0].get("status") or "")
            source.error = note or "no preprint record returned"
            continue

        latest = collection[-1]
        source.ok = True
        source.error = ""
        record.found = True
        record.server = server
        try:
            record.versions = max(
                int(item.get("version", 1))
                for item in collection
                if isinstance(item, dict)
            )
        except (TypeError, ValueError):
            record.versions = len(collection)
        if isinstance(latest, dict):
            record.latest_date = str(latest.get("date") or "")
            published = str(latest.get("published") or "").strip()
            if published and published.lower() not in {"na", "n/a"}:
                record.published_doi = _normalise_doi(published)
        source.status = Status.CLEAN
        source.detail.update(
            {
                "preprint_doi": preprint_doi,
                "server": server,
                "versions": record.versions,
                "compared": False,
            }
        )
        return source, record

    return source, record


# --------------------------------------------------------------------------
# 5. OpenAlex: citation context (advisory)
# --------------------------------------------------------------------------

OPENALEX_WORK = "https://api.openalex.org/works/doi:{doi}"
OPENALEX_CITING = (
    "https://api.openalex.org/works"
    "?filter=cites:{work_id}&sort=cited_by_count:desc&per-page={n}"
    "&select=id,doi,display_name,publication_year,cited_by_count,is_retracted"
)


@dataclass
class CitingWork:
    """One later paper that cites this one."""

    title: str
    doi: Optional[str] = None
    year: Optional[int] = None
    cited_by_count: int = 0
    is_retracted: bool = False

    @property
    def url(self) -> Optional[str]:
        return f"https://doi.org/{self.doi}" if self.doi else None


@dataclass
class CitationContext:
    """How often and by whom this paper is cited.

    **Advisory by design.** GAPS.md section 4 records that human agreement on
    whether a citation contradicts its source is only kappa ~0.3, and that
    scite's stance classifier scores F 0.0-0.58. So this holds counts and the
    most-cited citing works, and :attr:`advisory` is always True. It must never
    be rendered as "contradicted by N papers".

    ``retracted_citers`` is the one hard signal: citing papers that have
    themselves been retracted. That is a fact from OpenAlex's
    ``is_retracted``, not a stance judgement, and it is worth a reader's
    attention when the literature building on a paper is collapsing.
    """

    checked: bool = False
    count: int = 0
    top: list[CitingWork] = field(default_factory=list)
    retracted_citers: list[CitingWork] = field(default_factory=list)
    openalex_id: Optional[str] = None
    #: True always. Kept as a field so it is visible in serialised output.
    advisory: bool = True

    def caveat(self) -> str:
        return (
            "Citation counts are from OpenAlex. Whether a citing paper agrees "
            "with this one is not assessed: human raters agree only weakly "
            "(kappa ~0.3) on that judgement, so it is not automated here."
        )


def citation_context(
    doi: str, client: HttpClient, top_n: int = 5
) -> tuple[SourceStatus, CitationContext]:
    """Citation counts and the most-cited citing works, from OpenAlex.

    Two calls: the work record (for its id, count and ``is_retracted``), then
    the citing works sorted by their own citation count.

    OpenAlex invites unkeyed clients to register an API key by POSTing the
    user's email address. We deliberately do not: the key would be bought with
    the user's personal data, and the unkeyed path works.
    """
    norm = _normalise_doi(doi)
    url = OPENALEX_WORK.format(doi=urllib.parse.quote(norm, safe="/"))
    source = SourceStatus(name="openalex", url=url)
    context = CitationContext()

    payload, error = _get_json(client, url)
    if payload is None:
        source.error = error
        return source, context
    if not isinstance(payload, dict) or not payload.get("id"):
        source.error = "unexpected OpenAlex payload"
        return source, context

    source.ok = True
    context.checked = True
    work_id = str(payload["id"]).rsplit("/", 1)[-1]
    context.openalex_id = work_id
    context.count = int(payload.get("cited_by_count") or 0)

    if payload.get("is_retracted"):
        source.notices.append(
            Notice(
                kind=NoticeKind.RETRACTION,
                label="OpenAlex flags this work as retracted",
                source="openalex",
            )
        )
    source.status = _worst([n.kind.status for n in source.notices]) or Status.CLEAN
    source.detail["cited_by_count"] = context.count

    if top_n <= 0 or context.count == 0:
        return source, context

    citing_url = OPENALEX_CITING.format(work_id=work_id, n=max(1, min(top_n, 50)))
    citing, citing_error = _get_json(client, citing_url)
    if citing is None:
        # The headline count is still good; only the list is missing.
        source.detail["citing_works_error"] = citing_error
        return source, context

    results = citing.get("results") if isinstance(citing, dict) else None
    for item in results or []:
        if not isinstance(item, dict):
            continue
        work = CitingWork(
            title=str(item.get("display_name") or "").strip(),
            doi=_normalise_doi(str(item.get("doi") or "")) or None,
            year=item.get("publication_year")
            if isinstance(item.get("publication_year"), int)
            else None,
            cited_by_count=int(item.get("cited_by_count") or 0),
            is_retracted=bool(item.get("is_retracted")),
        )
        context.top.append(work)
        if work.is_retracted:
            context.retracted_citers.append(work)

    meta = citing.get("meta") if isinstance(citing, dict) else None
    if isinstance(meta, dict) and isinstance(meta.get("count"), int):
        context.count = max(context.count, meta["count"])

    return source, context


# --------------------------------------------------------------------------
# The badge and the combined result
# --------------------------------------------------------------------------


@dataclass
class Badge:
    """The compact thing shown at the top of a walkthrough.

    Small on purpose. A reader opening a paper needs one line before they
    start reading, and the detail belongs further down. The one rule it must
    keep is that an unchecked status looks different from a clean one.
    """

    status: Status
    headline: str
    retraction_url: Optional[str] = None
    pubpeer_url: Optional[str] = None
    pubpeer_comments: int = 0
    preprint_url: Optional[str] = None
    citation_count: Optional[int] = None
    sources_checked: list[str] = field(default_factory=list)
    sources_failed: list[str] = field(default_factory=list)

    @property
    def severity(self) -> str:
        """``alert``, ``note`` or ``ok``, for styling. Never a score."""
        if self.status.is_serious:
            return "alert"
        if self.status is Status.UNKNOWN or self.sources_failed:
            return "note"
        return "ok"

    def line(self) -> str:
        """One sentence, suitable for a phone screen."""
        parts = [self.headline]
        if self.pubpeer_comments:
            parts.append(f"{self.pubpeer_comments} PubPeer comments.")
        if self.citation_count is not None:
            parts.append(f"{self.citation_count:,} citations.")
        if self.sources_failed:
            parts.append(f"Could not check: {', '.join(self.sources_failed)}.")
        return " ".join(parts)


@dataclass
class Provenance:
    """Everything we found out about a paper after its publication."""

    doi: str
    status: Status = Status.UNKNOWN
    notices: list[Notice] = field(default_factory=list)
    sources: list[SourceStatus] = field(default_factory=list)
    pubpeer: PubPeerRecord = field(default_factory=PubPeerRecord)
    preprint: PreprintRecord = field(default_factory=PreprintRecord)
    citations: CitationContext = field(default_factory=CitationContext)

    # ---- source bookkeeping -------------------------------------------------

    def source(self, name: str) -> Optional[SourceStatus]:
        for src in self.sources:
            if src.name == name:
                return src
        return None

    @property
    def checked_sources(self) -> list[str]:
        return [s.name for s in self.sources if s.ok]

    @property
    def failed_sources(self) -> list[str]:
        return [s.name for s in self.sources if not s.ok]

    @property
    def fully_checked(self) -> bool:
        """True only when every source we asked actually answered."""
        return bool(self.sources) and not self.failed_sources

    @property
    def retraction_notices(self) -> list[Notice]:
        return [
            n
            for n in self.notices
            if n.kind
            in {
                NoticeKind.RETRACTION,
                NoticeKind.WITHDRAWAL,
                NoticeKind.EXPRESSION_OF_CONCERN,
            }
        ]

    # ---- presentation -------------------------------------------------------

    def headline(self) -> str:
        """The sentence that goes at the top, phrased to match what we know.

        The wording distinguishes three things a reader must be able to tell
        apart: a notice exists; nothing was found by sources that answered;
        and nothing could be checked at all.
        """
        if self.status is Status.RETRACTED:
            return "Retracted. Do not cite this paper's findings as they stand."
        if self.status is Status.WITHDRAWN:
            return "Withdrawn by its authors or publisher."
        if self.status is Status.CONCERN:
            return "An expression of concern has been issued about this paper."
        if self.status is Status.CORRECTED:
            return "Corrected after publication. Read the correction notice."
        if self.status is Status.CLEAN:
            names = ", ".join(self.checked_sources) or "no sources"
            if self.failed_sources:
                return (
                    f"No retraction or correction found in {names}, "
                    f"but {', '.join(self.failed_sources)} could not be checked."
                )
            return f"No retraction or correction found ({names} checked)."
        return "Post-publication status could not be checked."

    def badge(self) -> Badge:
        """The compact badge for the top of a walkthrough."""
        notice = next(iter(self.retraction_notices), None) or next(
            iter(self.notices), None
        )
        return Badge(
            status=self.status,
            headline=self.headline(),
            retraction_url=notice.url if notice else None,
            pubpeer_url=self.pubpeer.url,
            pubpeer_comments=self.pubpeer.comment_count,
            preprint_url=self.preprint.url,
            citation_count=self.citations.count if self.citations.checked else None,
            sources_checked=self.checked_sources,
            sources_failed=self.failed_sources,
        )

    def warnings(self) -> list[str]:
        """Everything a reader should be told before they trust the paper."""
        out: list[str] = []
        for notice in self.retraction_notices:
            label = notice.label or notice.kind.value.replace("_", " ")
            where = f" ({notice.url})" if notice.url else ""
            out.append(f"{label}{where}")
        if self.pubpeer.found and self.pubpeer.comment_count:
            out.append(
                f"{self.pubpeer.comment_count} comments on PubPeer"
                f" ({self.pubpeer.url}). Read the thread; a comment is not a verdict."
            )
        if self.preprint.found:
            out.append(self.preprint.note())
        if self.citations.retracted_citers:
            out.append(
                f"{len(self.citations.retracted_citers)} of the citing papers "
                "retrieved have themselves been retracted (advisory)."
            )
        for src in self.sources:
            if not src.ok:
                out.append(f"Could not check {src.name}: {src.error}")
        return out


def check_doi(
    doi: str,
    client: Optional[HttpClient] = None,
    *,
    top_n: int = 5,
    include_citations: bool = True,
    include_preprint: bool = True,
) -> Provenance:
    """Run every post-publication check for one DOI.

    Each source is independent: one being down degrades the result rather than
    failing it, and the badge then says which source could not be reached.

    The combined ``status`` is the most serious thing any source that answered
    reported. It stays :attr:`Status.UNKNOWN` unless at least one source
    actually answered, so a total outage can never read as a clean paper.
    """
    client = client or UrllibClient()
    prov = Provenance(doi=_normalise_doi(doi))

    # Crossref first: it is the only source that links a published DOI to its
    # preprint, and the preprint check below reads that relation from it.
    crossref = crossref_status(prov.doi, client)
    prov.sources.append(crossref)

    pubmed = pubmed_status(prov.doi, client)
    prov.sources.append(pubmed)

    pubpeer_src, pubpeer_record = pubpeer_status(prov.doi, client)
    prov.sources.append(pubpeer_src)
    prov.pubpeer = pubpeer_record

    if include_citations:
        oa_src, citations = citation_context(prov.doi, client, top_n=top_n)
        prov.sources.append(oa_src)
        prov.citations = citations

    if include_preprint:
        pre_src, preprint = preprint_status(prov.doi, client, crossref=crossref)
        prov.sources.append(pre_src)
        prov.preprint = preprint

    # Collect notices, de-duplicated by (kind, doi or pmid or label).
    seen: set[tuple[str, str]] = set()
    for src in prov.sources:
        for notice in src.notices:
            key = (notice.kind.value, notice.doi or notice.pmid or notice.label)
            if key in seen:
                continue
            seen.add(key)
            prov.notices.append(notice)

    # The status is the worst any *answering* source reported. Sources that
    # failed contribute nothing, which is why they cannot create a false clean.
    reported = [s.status for s in prov.sources if s.ok and s.status.was_checked]
    prov.status = _worst(reported) or Status.UNKNOWN
    return prov


def check_crossref_preprint_relation(message: dict[str, Any]) -> list[str]:
    """Preprint DOIs declared by a Crossref work record.

    Split out because :func:`crossref_status` keeps its own payload private and
    the preprint check needs this one field.
    """
    relation = message.get("relation")
    if not isinstance(relation, dict):
        return []
    out: list[str] = []
    for entry in relation.get("has-preprint") or []:
        if isinstance(entry, dict) and entry.get("id"):
            out.append(_normalise_doi(str(entry["id"])))
    return out
