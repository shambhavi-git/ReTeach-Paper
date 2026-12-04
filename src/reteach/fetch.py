"""Getting a paper in, legally.

The source order is fixed by research/pipeline/REPORT.md section 9:

    OpenAlex / Unpaywall  ->  PMC Cloud  ->  NCBI OAI-PMH  ->  bioRxiv API
                          ->  the reader's own copy  ->  email the author

Four things this module exists to get right, each of them a measured problem
rather than a hypothetical one:

1. **Nothing is trusted to be what it claims.** PMC answers a missing or
   restricted file with an HTML error page and HTTP 200. Twenty of our first
   sixty test images were such pages saved as ``.jpg``; they failed much later
   and much more confusingly. Every download is checked against its expected
   kind before it is written, and a failed check is a failed fetch.

2. **Rate limits are normal, not exceptional.** Europe PMC returns 502 and 503
   under sustained use. Requests go through one queue with a minimum gap
   between them and bounded retries with backoff, so a run slows down instead
   of falling over.

3. **No personal details leave the machine.** The User-Agent names the tool
   and a contact URL, never the reader. Unpaywall wants an email address, so
   it is only called when the operator supplies one in the environment, and it
   is never read from the user's profile, git config or a paper.

4. **Figure pixels come from the PDF.** PMC's own figure copies are 650-800 px
   wide, where a panel letter is 6-10 px and unreadable. figures.py renders
   the PDF page at 300 dpi instead. This module therefore fetches the PDF and
   leaves rendering to figures.py; PMC images are a last resort and are marked
   as such.

Rights come out as a RightsTier, which decides whether we may ever show the
figures. Fetching a paper never raises on a network problem: it returns a
FetchResult that says what was tried and what failed, so the CLI can tell the
reader which door to try next.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from .figures import looks_like_image
from .jats import read_jats
from .model import Paper, RightsTier

__all__ = [
    "USER_AGENT",
    "FetchError",
    "Fetched",
    "FetchResult",
    "Source",
    "Identifier",
    "parse_identifier",
    "RateLimiter",
    "HttpClient",
    "PaperFetcher",
    "fetch_paper",
    "looks_like_xml",
    "looks_like_pdf",
    "verify_payload",
    "licence_from_pmc_code",
]


# --- identity -----------------------------------------------------------------

#: What we tell servers we are. A contact URL, never a person.
#:
#: Crossref's polite pool and Unpaywall both ask for a contact address. We give
#: the project's, not the reader's: the reader's name and email never appear in
#: a header, a query string or a payload. ``RETEACH_CONTACT`` lets an operator
#: running their own deployment substitute their own address knowingly.
#: The project's public home. A URL, not a person.
PROJECT_URL = "https://github.com/shambhavi-git/ReTeach-Paper"


def user_agent() -> str:
    """What we tell servers we are, built fresh so the contact can change.

    Computed rather than frozen at import so that an operator setting
    ``RETEACH_CONTACT`` mid-process is honoured, and so a test can prove the
    default carries no address.
    """
    contact = os.environ.get("RETEACH_CONTACT", "").strip()
    return f"ReTeachPaper/0.1 (+{PROJECT_URL}; {contact or 'contact via the repository'})"


#: The default, for callers that want to read it rather than call it.
USER_AGENT = user_agent()

#: Personal-looking things that must never reach a request, as a backstop for
#: the rule above. Checked by :func:`_assert_impersonal`.
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def _assert_impersonal(url: str, headers: dict[str, str]) -> None:
    """Fail loudly if a request carries an email address we did not sanction.

    The one legitimate email in an outgoing request is the operator-supplied
    Unpaywall address, which is passed explicitly and allowed here. Anything
    else is a bug that would leak the reader, so it stops the request rather
    than being silently stripped.
    """
    sanctioned = os.environ.get("RETEACH_CONTACT", "")
    haystack = url + " " + " ".join(headers.values())
    for found in _EMAIL_RE.findall(haystack):
        if sanctioned and found == sanctioned:
            continue
        raise FetchError(
            f"refusing to send a request carrying an email address ({found}); "
            "no personal details may leave this machine"
        )


# --- errors and results -------------------------------------------------------


class FetchError(Exception):
    """A fetch failed in a way the caller should see."""


class Source(str):
    """Where a thing came from. A str subclass so it prints plainly."""

    OPENALEX = "openalex"
    UNPAYWALL = "unpaywall"
    EUROPE_PMC = "europe-pmc"
    PMC_CLOUD = "pmc-cloud"
    OAI_PMH = "ncbi-oai-pmh"
    BIORXIV = "biorxiv"
    READER_COPY = "reader-copy"
    AUTHOR_EMAIL = "author-email"


@dataclass
class Fetched:
    """One verified payload, with where it came from."""

    data: bytes
    source: str
    url: str = ""
    kind: str = "bytes"  # xml | pdf | image | json | bytes

    @property
    def text(self) -> str:
        return self.data.decode("utf-8", errors="replace")


@dataclass
class FetchResult:
    """What we got for one paper, and everything we tried on the way.

    ``paper`` is None when no full text was obtained. ``attempts`` is kept even
    on success: when a reader asks why a figure cannot be shown, the answer is
    usually in here.
    """

    identifier: "Identifier"
    paper: Optional[Paper] = None
    xml: Optional[str] = None
    xml_source: Optional[str] = None
    pdf_path: Optional[Path] = None
    pdf_source: Optional[str] = None
    licence: Optional[str] = None
    rights_tier: RightsTier = RightsTier.D_ABSTRACT_ONLY
    attempts: list[tuple[str, str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.paper is not None

    def record(self, source: str, outcome: str) -> None:
        self.attempts.append((source, outcome))

    def summary(self) -> str:
        head = (
            f"{self.identifier.raw}: full text from {self.xml_source}"
            if self.ok
            else f"{self.identifier.raw}: no full text"
        )
        lines = [
            head,
            f"  licence : {self.licence or 'none stated'}"
            f"  (tier {self.rights_tier.value},"
            f" {'figures may be shown' if self.rights_tier.may_display_figures else 'analysis only'})",
            f"  pdf     : {self.pdf_path or 'not held'}"
            + (f" ({self.pdf_source})" if self.pdf_source else ""),
        ]
        for source, outcome in self.attempts:
            lines.append(f"  tried   : {source}: {outcome}")
        for note in self.notes:
            lines.append(f"  note    : {note}")
        if not self.ok:
            lines.append(NEXT_DOORS)
        return "\n".join(lines)


#: Shown when every legal automatic route has failed. The last two doors in the
#: source order are the reader's and cannot be walked through by a program.
NEXT_DOORS = (
    "  next    : no open copy was found. Legal options left:\n"
    "            - open your institution's copy and save the PDF, then run\n"
    "              reteach on that file;\n"
    "            - ask the corresponding author for a copy.\n"
    "            ReTeach Paper does not use Sci-Hub or other infringing sources."
)


# --- identifiers --------------------------------------------------------------

_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"'<>]+)", re.I)
_PMCID_RE = re.compile(r"\bPMC(\d{5,9})\b", re.I)
_PMID_RE = re.compile(r"\bpmid[:/ ]*(\d{6,9})\b", re.I)


@dataclass
class Identifier:
    """A DOI, a PMCID or a URL, normalised.

    We keep whichever forms we know: a DOI opens OpenAlex and Unpaywall, a
    PMCID opens Europe PMC and PMC Cloud, and the two are resolved to each
    other when possible. Europe PMC stores eLife DOIs unversioned
    (``10.7554/eLife.104896``) while OpenAlex stores them versioned
    (``10.7554/elife.104896.3``), which is why matching on PMCID is preferred
    whenever we hold one.
    """

    raw: str
    doi: Optional[str] = None
    pmcid: Optional[str] = None
    pmid: Optional[str] = None
    url: Optional[str] = None
    path: Optional[Path] = None

    @property
    def is_local(self) -> bool:
        return self.path is not None

    @property
    def unversioned_doi(self) -> Optional[str]:
        """The DOI with a trailing version segment removed, lowercased."""
        if not self.doi:
            return None
        return re.sub(r"\.\d+$", "", self.doi.lower())

    def __str__(self) -> str:
        return self.pmcid or self.doi or self.url or str(self.path) or self.raw


def parse_identifier(value: str) -> Identifier:
    """Work out what the user gave us: a local file, a DOI, a PMCID or a URL.

    A path that exists wins over everything, so a file literally named like a
    DOI still opens. Otherwise we pull every identifier we can out of the
    string: a PMC article URL carries a PMCID, a doi.org URL carries a DOI, and
    a bioRxiv URL carries both a DOI and nothing else useful.
    """
    value = value.strip().strip("<>").strip()
    ident = Identifier(raw=value)

    candidate = Path(value)
    try:
        if candidate.exists() and candidate.is_file():
            ident.path = candidate.resolve()
            return ident
    except OSError:  # pragma: no cover - exotic paths on Windows
        pass

    if value.lower().startswith(("http://", "https://")):
        ident.url = value

    pmc = _PMCID_RE.search(value)
    if pmc:
        ident.pmcid = f"PMC{pmc.group(1)}"

    doi = _DOI_RE.search(urllib.parse.unquote(value))
    if doi:
        ident.doi = doi.group(1).rstrip(".,;)")

    pmid = _PMID_RE.search(value)
    if pmid:
        ident.pmid = pmid.group(1)

    if not (ident.pmcid or ident.doi or ident.url or ident.path):
        raise FetchError(
            f"{value!r} is not a file I can open, a DOI, a PMCID or a URL"
        )
    return ident


# --- payload verification -----------------------------------------------------

#: Leading bytes of a PDF.
_PDF_MAGIC = b"%PDF-"

#: An HTML page masquerading as something else. PMC's error pages begin with a
#: doctype or an <html> tag, sometimes after a byte-order mark or whitespace.
_HTML_SIGNS = (b"<!doctype html", b"<html", b"<!DOCTYPE HTML")


def _looks_like_html(data: bytes) -> bool:
    head = data[:2048].lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    return any(head.startswith(sign.lower()) for sign in _HTML_SIGNS)


def looks_like_xml(data: bytes) -> bool:
    """True when these bytes are XML rather than an HTML error page.

    JATS from Europe PMC starts with an XML declaration, a doctype or the
    ``<article`` element itself. An HTML error page served with HTTP 200 and
    ``Content-Type: text/xml`` passes a naive check and fails here.
    """
    if len(data) < 64:
        return False
    head = data[:2048].lstrip(b"\xef\xbb\xbf \t\r\n")
    if _looks_like_html(data):
        return False
    if head.startswith(b"<?xml") or head.startswith(b"<!DOCTYPE") or head.startswith(b"<!doctype"):
        return b"<article" in data[:20000] or b"<OAI-PMH" in data[:20000] or head.startswith(b"<?xml")
    return head.startswith(b"<article") or head.startswith(b"<OAI-PMH")


def looks_like_pdf(data: bytes) -> bool:
    """True when these bytes are a PDF.

    The PMC and Europe PMC render endpoints answer scripts with HTML or 403,
    so a .pdf that is really a login page is the normal failure, not a rare one.
    """
    return len(data) >= 1024 and data[:1024].lstrip(b" \r\n\t").startswith(_PDF_MAGIC)


def _looks_like_json(data: bytes) -> bool:
    head = data[:512].lstrip()
    return bool(head) and head[:1] in (b"{", b"[")


#: kind -> (predicate, human name)
_VERIFIERS: dict[str, tuple[Callable[[bytes], bool], str]] = {
    "xml": (looks_like_xml, "XML"),
    "pdf": (looks_like_pdf, "a PDF"),
    "image": (looks_like_image, "an image"),
    "json": (_looks_like_json, "JSON"),
}


def verify_payload(data: bytes, kind: str, where: str = "") -> None:
    """Raise unless the bytes really are the kind of thing we asked for.

    This is the check that catches PMC's HTTP 200 HTML error pages. It runs
    before anything is written to disk, so a bad download never becomes a file
    that fails three stages later.
    """
    check = _VERIFIERS.get(kind)
    if check is None:
        return
    predicate, name = check
    if predicate(data):
        return
    detail = "an HTML page" if _looks_like_html(data) else f"{len(data)} bytes"
    raise FetchError(
        f"{where or 'download'} claimed to be {name} but is {detail}; discarded"
    )


# --- rate limiting and HTTP ---------------------------------------------------


class RateLimiter:
    """One queue, a minimum gap between requests, per host.

    Europe PMC allows roughly 10 requests a second and answers 502 or 503 when
    pushed harder for long. Crossref's public pool is 1/s. We keep well inside
    both rather than discovering the limit in production.
    """

    def __init__(self, min_interval: float = 0.25, clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.min_interval = min_interval
        self._clock = clock
        self._sleep = sleep
        self._last: dict[str, float] = {}
        self._lock = threading.Lock()

    def wait(self, host: str) -> None:
        with self._lock:
            now = self._clock()
            # The first request to a host is free: the gap is between requests,
            # not a toll on starting.
            previous = self._last.get(host)
            if previous is None:
                self._last[host] = now
                return
            earliest = previous + self.min_interval
            if now < earliest:
                self._sleep(earliest - now)
                now = self._clock()
            self._last[host] = now


#: Status codes worth trying again: rate limiting and the gateway errors Europe
#: PMC returns under sustained use.
RETRY_STATUS = frozenset({429, 500, 502, 503, 504})

#: How many times a single request is attempted before giving up.
MAX_TRIES = 4


class HttpClient:
    """A small, polite HTTP client: one queue, bounded retries, verified bytes.

    Deliberately built on urllib so the package has no hard dependency for its
    one network job, and so tests can replace exactly one method.
    """

    def __init__(
        self,
        *,
        limiter: Optional[RateLimiter] = None,
        timeout: float = 60.0,
        max_tries: int = MAX_TRIES,
        sleep: Callable[[float], None] = time.sleep,
        user_agent: Optional[str] = None,
    ) -> None:
        self.limiter = limiter or RateLimiter()
        self.timeout = timeout
        self.max_tries = max_tries
        self._sleep = sleep
        #: None means "ask at request time", so RETEACH_CONTACT is honoured.
        self._user_agent = user_agent

    @property
    def user_agent(self) -> str:
        return self._user_agent or user_agent()

    # -- the single seam tests replace ----------------------------------------
    def _open(self, url: str, headers: dict[str, str]) -> tuple[int, bytes]:
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return response.status, response.read()

    def get(
        self,
        url: str,
        *,
        kind: str = "bytes",
        params: Optional[dict[str, str]] = None,
        source: str = "",
    ) -> Fetched:
        """GET a URL, retrying transient failures, and verify what comes back.

        Raises FetchError on a permanent failure, on exhausted retries, or when
        the payload is not the kind of thing we asked for.
        """
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        headers = {"User-Agent": self.user_agent, "Accept": "*/*"}
        _assert_impersonal(url, headers)
        host = urllib.parse.urlsplit(url).netloc

        last = "no attempt made"
        for attempt in range(1, self.max_tries + 1):
            self.limiter.wait(host)
            try:
                status, data = self._open(url, headers)
            except urllib.error.HTTPError as exc:  # noqa: PERF203 - need the code
                status, data = exc.code, b""
                last = f"HTTP {exc.code}"
            except (urllib.error.URLError, OSError) as exc:
                status, data = 0, b""
                last = f"{type(exc).__name__}: {exc}"
            else:
                if 200 <= status < 300:
                    verify_payload(data, kind, where=url)
                    return Fetched(data=data, source=source or host, url=url, kind=kind)
                last = f"HTTP {status}"

            if status and status not in RETRY_STATUS:
                raise FetchError(f"{url}: {last}")
            if attempt < self.max_tries:
                # Exponential backoff: 0.5s, 1s, 2s. Enough for a Europe PMC
                # 503 under load, short enough not to wedge an interactive run.
                self._sleep(0.5 * (2 ** (attempt - 1)))

        raise FetchError(f"{url}: gave up after {self.max_tries} tries ({last})")


# --- licence mapping ----------------------------------------------------------

#: PMC Cloud's ``license_code`` to our normalised licence ids. PMC's
#: open-access subset counts ND as "commercial use allowed", so we map ND
#: variants through faithfully and let RightsTier refuse them.
_PMC_LICENCE_CODES = {
    "CC0": "cc0",
    "CC BY": "cc-by",
    "CC BY-SA": "cc-by-sa",
    "CC BY-NC": "cc-by-nc",
    "CC BY-NC-SA": "cc-by-nc-sa",
    "CC BY-ND": "cc-by-nd",
    "CC BY-NC-ND": "cc-by-nc-nd",
    "NO-CC CODE": None,
    "PUBLIC DOMAIN": "public-domain",
}


def licence_from_pmc_code(code: Optional[str]) -> Optional[str]:
    """Normalise a PMC Cloud licence code, or None when it states none."""
    if not code:
        return None
    return _PMC_LICENCE_CODES.get(code.strip().upper(), None)


# --- endpoints ----------------------------------------------------------------

OPENALEX = "https://api.openalex.org/works/doi:{doi}"
UNPAYWALL = "https://api.unpaywall.org/v2/{doi}"
EUROPE_PMC_XML = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
EUROPE_PMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
PMC_CLOUD = "https://pmc-oa-opendata.s3.amazonaws.com/"
OAI_PMH = "https://www.ncbi.nlm.nih.gov/pmc/oai/oai.cgi"
BIORXIV_DETAILS = "https://api.biorxiv.org/details/{server}/{doi}"


class PaperFetcher:
    """Walk the source order until a paper comes back, or every door is shut.

    Each source is a method returning True when it filled in the result. None
    of them raise on failure: a failure is recorded on the result and the next
    source is tried, because a reader needs to be told which doors were tried
    before being asked to supply their own copy.
    """

    def __init__(
        self,
        client: Optional[HttpClient] = None,
        *,
        cache_dir: Optional[Path] = None,
        unpaywall_email: Optional[str] = None,
    ) -> None:
        self.client = client or HttpClient()
        self.cache_dir = Path(cache_dir) if cache_dir else None
        # Unpaywall requires a contact address. We take it only from the
        # environment, set deliberately by whoever runs the tool, and never
        # from the reader's profile or the paper itself.
        self.unpaywall_email = unpaywall_email or os.environ.get("RETEACH_CONTACT")

    # -- public ---------------------------------------------------------------

    def fetch(self, value: str, *, want_pdf: bool = True) -> FetchResult:
        ident = parse_identifier(value)
        result = FetchResult(identifier=ident)

        if ident.is_local:
            self._from_local(ident.path, result)  # type: ignore[arg-type]
            return result

        self._resolve(ident, result)

        for step in (self._europe_pmc, self._pmc_cloud, self._oai_pmh, self._biorxiv):
            if result.xml:
                break
            try:
                step(ident, result)
            except FetchError as exc:
                result.record(step.__name__.strip("_"), str(exc))

        if result.xml:
            self._build_paper(result, ident)
            if want_pdf and not result.pdf_path:
                try:
                    self._pdf_from_pmc_cloud(ident, result)
                except FetchError as exc:
                    result.record(Source.PMC_CLOUD + "/pdf", str(exc))
            if not result.pdf_path:
                result.notes.append(
                    "no PDF held: figure images can only come from PMC's "
                    "650-800 px copies, which are too small to read panel "
                    "letters. Supply a PDF to render figures at 300 dpi."
                )
        return result

    # -- local ----------------------------------------------------------------

    def _from_local(self, path: Path, result: FetchResult) -> None:
        """Read the reader's own copy: the fifth door in the source order."""
        data = path.read_bytes()
        if looks_like_pdf(data):
            result.pdf_path = path
            result.pdf_source = Source.READER_COPY
            result.record(Source.READER_COPY, f"PDF: {path}")
            result.notes.append(
                "PDF only: no structured full text. Rights tier C, so figures "
                "are rendered from your copy and never stored."
            )
            result.rights_tier = RightsTier.C_PDF_ONLY
            return
        if looks_like_xml(data):
            result.xml = data.decode("utf-8", errors="replace")
            result.xml_source = Source.READER_COPY
            result.record(Source.READER_COPY, f"JATS XML: {path}")
            self._build_paper(result, Identifier(raw=str(path), path=path))
            return
        raise FetchError(f"{path}: not a PDF and not JATS XML")

    # -- resolution -----------------------------------------------------------

    def _resolve(self, ident: Identifier, result: FetchResult) -> None:
        """Fill in whatever identifiers and licence hints we can, cheaply.

        OpenAlex and Unpaywall agreed on is_oa and licence on all 196 DOIs we
        compared, so either is enough; we ask OpenAlex first because it also
        carries the PMCID, which is what the next three sources need.
        """
        if ident.pmcid or not ident.doi:
            return
        try:
            found = self.client.get(
                OPENALEX.format(doi=urllib.parse.quote(ident.doi, safe="")),
                kind="json",
                source=Source.OPENALEX,
            )
            payload = json.loads(found.text)
        except (FetchError, ValueError) as exc:
            result.record(Source.OPENALEX, str(exc))
        else:
            ids = payload.get("ids") or {}
            pmcid = _PMCID_RE.search(str(ids.get("pmcid") or ""))
            if pmcid:
                ident.pmcid = f"PMC{pmcid.group(1)}"
            oa = payload.get("best_oa_location") or payload.get("primary_location") or {}
            result.licence = result.licence or (oa.get("license") or None)
            result.record(
                Source.OPENALEX,
                f"pmcid={ident.pmcid or 'none'} licence={result.licence or 'none'}",
            )
            return

        if self.unpaywall_email:
            try:
                found = self.client.get(
                    UNPAYWALL.format(doi=urllib.parse.quote(ident.doi, safe="")),
                    kind="json",
                    params={"email": self.unpaywall_email},
                    source=Source.UNPAYWALL,
                )
                payload = json.loads(found.text)
            except (FetchError, ValueError) as exc:
                result.record(Source.UNPAYWALL, str(exc))
            else:
                best = payload.get("best_oa_location") or {}
                result.licence = result.licence or best.get("license")
                result.record(Source.UNPAYWALL, f"licence={result.licence or 'none'}")
        else:
            result.record(
                Source.UNPAYWALL,
                "skipped: needs a contact address, and we will not use the "
                "reader's. Set RETEACH_CONTACT to enable it.",
            )

    # -- sources --------------------------------------------------------------

    def _europe_pmc(self, ident: Identifier, result: FetchResult) -> None:
        """JATS from Europe PMC: the open-access subset only."""
        if not ident.pmcid and ident.doi:
            self._pmcid_from_europe_pmc(ident, result)
        if not ident.pmcid:
            result.record(Source.EUROPE_PMC, "no PMCID, so no full text here")
            return
        found = self.client.get(
            EUROPE_PMC_XML.format(pmcid=ident.pmcid), kind="xml", source=Source.EUROPE_PMC
        )
        result.xml = found.text
        result.xml_source = Source.EUROPE_PMC
        result.record(Source.EUROPE_PMC, f"JATS, {len(found.data):,} bytes")

    def _pmcid_from_europe_pmc(self, ident: Identifier, result: FetchResult) -> None:
        """Find the PMCID for a DOI.

        Searching by DOI misses eLife, whose Europe PMC records hold the
        unversioned DOI while OpenAlex holds the versioned one, so we try the
        unversioned form too.
        """
        for doi in filter(None, (ident.doi, ident.unversioned_doi)):
            try:
                found = self.client.get(
                    EUROPE_PMC_SEARCH,
                    kind="json",
                    params={"query": f'DOI:"{doi}"', "format": "json", "pageSize": "5"},
                    source=Source.EUROPE_PMC,
                )
                payload = json.loads(found.text)
            except (FetchError, ValueError):
                continue
            for hit in (payload.get("resultList") or {}).get("result") or []:
                if hit.get("pmcid"):
                    ident.pmcid = hit["pmcid"]
                    result.record(Source.EUROPE_PMC, f"resolved {doi} to {ident.pmcid}")
                    return

    def _pmc_cloud(self, ident: Identifier, result: FetchResult) -> None:
        """PMC Cloud (AWS Open Data): JATS, PDF, images and the licence JSON.

        This was the only route in the feasibility study that gave our scripts
        a PDF; the pmc.ncbi.nlm.nih.gov and europepmc.org render endpoints
        returned HTML or 403.
        """
        if not ident.pmcid:
            result.record(Source.PMC_CLOUD, "no PMCID")
            return
        keys = self._pmc_cloud_keys(ident.pmcid)
        if not keys:
            result.record(Source.PMC_CLOUD, "no files listed for this PMCID")
            return

        for key in keys:
            if key.endswith(".json"):
                try:
                    meta = json.loads(
                        self.client.get(PMC_CLOUD + key, kind="json", source=Source.PMC_CLOUD).text
                    )
                except (FetchError, ValueError):
                    continue
                code = licence_from_pmc_code(meta.get("license_code"))
                if code:
                    result.licence = result.licence or code
                if meta.get("is_retracted") in (True, "yes", "Y"):
                    result.notes.append(
                        "PMC marks this article as RETRACTED. Read it as a "
                        "record of what was claimed, not as evidence."
                    )
                if meta.get("is_manuscript") in (True, "yes", "Y"):
                    result.notes.append(
                        "author manuscript: the text may differ from the "
                        "published version and usually carries no CC licence."
                    )
                break

        for key in keys:
            if key.endswith(".xml") and not result.xml:
                found = self.client.get(PMC_CLOUD + key, kind="xml", source=Source.PMC_CLOUD)
                result.xml = found.text
                result.xml_source = Source.PMC_CLOUD
                result.record(Source.PMC_CLOUD, f"JATS, {len(found.data):,} bytes")
                break

    def _pdf_from_pmc_cloud(self, ident: Identifier, result: FetchResult) -> None:
        """Fetch the PDF, which is what figures.py renders panels from."""
        if not ident.pmcid or not self.cache_dir:
            return
        for key in self._pmc_cloud_keys(ident.pmcid):
            if not key.endswith(".pdf"):
                continue
            found = self.client.get(PMC_CLOUD + key, kind="pdf", source=Source.PMC_CLOUD)
            dest = Path(self.cache_dir) / ident.pmcid / "article.pdf"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(found.data)
            result.pdf_path = dest
            result.pdf_source = Source.PMC_CLOUD
            result.record(Source.PMC_CLOUD, f"PDF, {len(found.data):,} bytes")
            return

    def _pmc_cloud_keys(self, pmcid: str) -> list[str]:
        """List one article's files. The bucket answers an S3 list in XML."""
        try:
            listing = self.client.get(
                PMC_CLOUD,
                params={"list-type": "2", "prefix": f"{pmcid}."},
                source=Source.PMC_CLOUD,
            )
        except FetchError:
            return []
        return re.findall(r"<Key>([^<]+)</Key>", listing.text)

    def _oai_pmh(self, ident: Identifier, result: FetchResult) -> None:
        """NCBI's OAI-PMH service: the fallback when PMC Cloud has no XML.

        PMC retired its FTP and OA web service in August 2026, so this is the
        remaining NCBI-side route and is treated as a fallback, not a primary.
        """
        if not ident.pmcid:
            result.record(Source.OAI_PMH, "no PMCID")
            return
        found = self.client.get(
            OAI_PMH,
            kind="xml",
            params={
                "verb": "GetRecord",
                "identifier": f"oai:pubmedcentral.nih.gov:{ident.pmcid[3:]}",
                "metadataPrefix": "pmc",
            },
            source=Source.OAI_PMH,
        )
        if "<error" in found.text[:4000]:
            code = re.search(r'<error[^>]*code="([^"]+)"', found.text)
            raise FetchError(f"OAI-PMH error: {code.group(1) if code else 'unknown'}")
        result.xml = found.text
        result.xml_source = Source.OAI_PMH
        result.record(Source.OAI_PMH, f"JATS, {len(found.data):,} bytes")

    def _biorxiv(self, ident: Identifier, result: FetchResult) -> None:
        """bioRxiv/medRxiv: a preprint's JATS, via the details endpoint.

        Only 35% of bioRxiv preprints are CC-BY or CC0, so the licence here
        decides the tier as much as the format does. The PDF link returns 403
        to scripts, so we do not try it.
        """
        if not ident.doi:
            result.record(Source.BIORXIV, "no DOI")
            return
        for server in ("biorxiv", "medrxiv"):
            try:
                found = self.client.get(
                    BIORXIV_DETAILS.format(server=server, doi=ident.doi),
                    kind="json",
                    source=Source.BIORXIV,
                )
                payload = json.loads(found.text)
            except (FetchError, ValueError):
                continue
            records = payload.get("collection") or []
            if not records:
                continue
            record = records[-1]
            result.licence = result.licence or _normalise_biorxiv_licence(record.get("license"))
            jats = record.get("jatsxml")
            if not jats:
                result.record(Source.BIORXIV, f"{server}: no JATS link")
                continue
            xml = self.client.get(jats, kind="xml", source=Source.BIORXIV)
            result.xml = xml.text
            result.xml_source = Source.BIORXIV
            result.record(Source.BIORXIV, f"{server} preprint, {len(xml.data):,} bytes")
            result.notes.append(
                "this is a preprint: it has not been through peer review."
            )
            return
        result.record(Source.BIORXIV, "not found on bioRxiv or medRxiv")

    # -- assembly -------------------------------------------------------------

    def _build_paper(self, result: FetchResult, ident: Identifier) -> None:
        """Parse the XML into a Paper and settle the rights tier.

        The licence in the XML wins when it states one, because that is the
        publisher's own statement about this copy. An aggregator's licence
        field is only a fallback: PMC's subset counts ND as commercial-use-OK,
        which we must not inherit.
        """
        paper_id = ident.pmcid or ident.doi or str(ident)
        paper = read_jats(result.xml or "", paper_id)
        if not paper.licence and result.licence:
            paper.licence = _normalise_aggregator_licence(result.licence)
            from .jats import rights_tier as _tier

            paper.rights_tier = _tier(
                paper.licence, bool(paper.sections or paper.figures)
            )
        if ident.doi and not paper.doi:
            paper.doi = ident.doi
        result.paper = paper
        result.licence = paper.licence
        result.rights_tier = paper.rights_tier


_BIORXIV_LICENCES = {
    "cc_by": "cc-by",
    "cc_by_nc": "cc-by-nc",
    "cc_by_nd": "cc-by-nd",
    "cc_by_nc_nd": "cc-by-nc-nd",
    "cc_by_sa": "cc-by-sa",
    "cc_no": None,
    "cc0": "cc0",
}


def _normalise_biorxiv_licence(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    return _BIORXIV_LICENCES.get(value.strip().lower().replace("-", "_"))


def _normalise_aggregator_licence(value: Optional[str]) -> Optional[str]:
    """OpenAlex and Unpaywall spell licences as 'cc-by', 'cc0', 'public-domain'."""
    if not value:
        return None
    cleaned = value.strip().lower().replace(" ", "-").replace("_", "-")
    return cleaned or None


def fetch_paper(value: str, **kwargs) -> FetchResult:
    """Fetch one paper by DOI, PMCID, URL or local path."""
    fetcher_kwargs = {
        k: kwargs.pop(k) for k in ("cache_dir", "unpaywall_email") if k in kwargs
    }
    client = kwargs.pop("client", None)
    return PaperFetcher(client, **fetcher_kwargs).fetch(value, **kwargs)
