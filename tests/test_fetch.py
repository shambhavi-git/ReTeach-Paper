"""Tests for getting a paper in, legally.

Nothing here touches the network. HttpClient has exactly one seam, ``_open``,
and every test replaces it with a canned routing table, so what is being tested
is our logic: the source order, the payload checks, the retries and the rights.

The checks that matter most are the ones that correspond to a bug we actually
hit. Twenty of our first sixty test images were HTML error pages served with
HTTP 200 and saved as .jpg, so the first tests here feed exactly such a page to
each verifier and assert it is refused.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach import fetch  # noqa: E402
from reteach.fetch import (  # noqa: E402
    USER_AGENT,
    _EMAIL_RE,
    FetchError,
    HttpClient,
    Identifier,
    PaperFetcher,
    RateLimiter,
    licence_from_pmc_code,
    looks_like_pdf,
    looks_like_xml,
    parse_identifier,
    user_agent,
    verify_payload,
)
from reteach.model import RightsTier  # noqa: E402

XML_DIR = ROOT / "research" / "neurobiology" / "raw" / "xml"
VOCALISATION = XML_DIR / "PMC10689238.xml"

needs_corpus = pytest.mark.skipif(
    not VOCALISATION.exists(), reason="research corpus not present"
)


# --- fixtures -----------------------------------------------------------------

#: What PMC actually returns for a missing or restricted file: an HTML page,
#: HTTP 200, and whatever content type was asked for.
PMC_ERROR_PAGE = (
    b"<!DOCTYPE html>\n<html lang=\"en\"><head><title>Error</title></head>"
    b"<body><h1>The requested article is not available.</h1>"
    + b"<p>padding</p>" * 80
    + b"</body></html>"
)

MINIMAL_JATS = b"""<?xml version="1.0"?>
<article xmlns:xlink="http://www.w3.org/1999/xlink">
<front><journal-meta><journal-title>Test Journal</journal-title></journal-meta>
<article-meta>
<article-id pub-id-type="doi">10.1234/test.2026.1</article-id>
<title-group><article-title>A small test paper</article-title></title-group>
<pub-date><year>2026</year></pub-date>
<permissions><license xlink:href="https://creativecommons.org/licenses/by/4.0/">
<license-p>This is an open access article under CC BY.</license-p></license></permissions>
</article-meta></front>
<body><sec><title>Results</title><p>%s</p></sec>
<sec><title>Methods</title><p>%s</p></sec></body>
</article>
""" % (b"We measured a thing and it moved. " * 60, b"Mice were used. " * 200)

MINIMAL_PDF = b"%PDF-1.7\n" + b"0" * 4000 + b"\n%%EOF"

TINY_JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 2000


class FakeHttp(HttpClient):
    """An HttpClient with the one network call replaced by a routing table.

    ``routes`` maps a substring of the URL to either a ``(status, bytes)``
    pair or a list of them, consumed in order, which is how retry behaviour is
    tested. Every requested URL is recorded so the source order can be
    asserted.
    """

    def __init__(self, routes, **kwargs):
        kwargs.setdefault("sleep", lambda _s: None)
        kwargs.setdefault("limiter", RateLimiter(min_interval=0.0, sleep=lambda _s: None))
        super().__init__(**kwargs)
        self.routes = routes
        self.requested: list[str] = []
        self.headers_seen: list[dict] = []

    def _open(self, url, headers):
        self.requested.append(url)
        self.headers_seen.append(dict(headers))
        for fragment, response in self.routes.items():
            if fragment in url:
                if isinstance(response, list):
                    return response.pop(0) if len(response) > 1 else response[0]
                return response
        return (404, b"")


# --- payload verification -----------------------------------------------------


def test_html_error_page_is_not_xml():
    """The exact PMC failure: HTTP 200, HTML body, asked for XML."""
    assert not looks_like_xml(PMC_ERROR_PAGE)


def test_html_error_page_is_not_an_image():
    """20 of our first 60 test images were this page saved as .jpg."""
    from reteach.figures import looks_like_image

    assert not looks_like_image(PMC_ERROR_PAGE)


def test_html_error_page_is_not_a_pdf():
    assert not looks_like_pdf(PMC_ERROR_PAGE)


def test_real_payloads_pass_their_verifier():
    assert looks_like_xml(MINIMAL_JATS)
    assert looks_like_pdf(MINIMAL_PDF)
    from reteach.figures import looks_like_image

    assert looks_like_image(TINY_JPEG)


def test_verify_payload_names_the_html_page():
    with pytest.raises(FetchError) as exc:
        verify_payload(PMC_ERROR_PAGE, "xml", where="the fullTextXML endpoint")
    assert "HTML page" in str(exc.value)
    assert "fullTextXML" in str(exc.value)


def test_truncated_payload_is_refused():
    """A 40-byte 'XML' is a truncated transfer, not a paper."""
    assert not looks_like_xml(b"<?xml version='1.0'?><article/>")


def test_bad_download_is_never_returned():
    client = FakeHttp({"fullTextXML": (200, PMC_ERROR_PAGE)})
    with pytest.raises(FetchError):
        client.get("https://example.org/PMC1/fullTextXML", kind="xml")


# --- politeness ---------------------------------------------------------------


def test_user_agent_carries_no_personal_details(monkeypatch):
    """The reader's name and email must never leave the machine.

    The public repository URL is fine: it identifies the project, which is the
    whole point of a polite User-Agent. What must not appear is an address or
    anything else that identifies the person running the tool.
    """
    monkeypatch.delenv("RETEACH_CONTACT", raising=False)
    agent = user_agent()
    assert "ReTeachPaper" in agent
    assert not _EMAIL_RE.search(agent), "an email address reached the User-Agent"
    lowered = agent.lower()
    for personal in ("mail.shambhavijha", "gmail", "derici", "onedrive"):
        assert personal not in lowered


def test_an_operator_contact_is_used_when_deliberately_set(monkeypatch):
    """An operator running their own deployment may name themselves."""
    monkeypatch.setenv("RETEACH_CONTACT", "ops@example.org")
    assert "ops@example.org" in user_agent()


def test_every_request_sends_the_polite_user_agent():
    client = FakeHttp({"anything": (200, MINIMAL_JATS)})
    client.get("https://example.org/anything", kind="xml")
    assert client.headers_seen[0]["User-Agent"] == USER_AGENT


def test_a_request_carrying_an_email_is_refused(monkeypatch):
    """A backstop: if an address ever reaches a URL, the request stops."""
    monkeypatch.delenv("RETEACH_CONTACT", raising=False)
    client = FakeHttp({"x": (200, MINIMAL_JATS)})
    with pytest.raises(FetchError) as exc:
        client.get("https://example.org/x?email=someone@example.com", kind="xml")
    assert "personal details" in str(exc.value)
    assert client.requested == []


def test_unpaywall_is_skipped_without_an_operator_address(monkeypatch):
    """Unpaywall needs an email. We do not have one to give, so we skip it."""
    monkeypatch.delenv("RETEACH_CONTACT", raising=False)
    client = FakeHttp({"api.openalex.org": (404, b"")})
    fetcher = PaperFetcher(client)
    result = fetcher.fetch("10.1234/test.2026.1")
    skipped = [o for s, o in result.attempts if s == "unpaywall"]
    assert skipped and "RETEACH_CONTACT" in skipped[0]
    assert not any("api.unpaywall.org" in u for u in client.requested)


# --- queueing and retries -----------------------------------------------------


def test_rate_limiter_keeps_a_gap_between_requests():
    now = [0.0]
    slept: list[float] = []

    def clock():
        return now[0]

    def sleep(seconds):
        slept.append(seconds)
        now[0] += seconds

    limiter = RateLimiter(min_interval=0.1, clock=clock, sleep=sleep)
    limiter.wait("example.org")
    limiter.wait("example.org")
    assert slept == [pytest.approx(0.1)]


def test_rate_limiter_is_per_host():
    now = [0.0]
    slept: list[float] = []
    limiter = RateLimiter(
        min_interval=0.1, clock=lambda: now[0], sleep=lambda s: slept.append(s)
    )
    limiter.wait("a.example.org")
    limiter.wait("b.example.org")
    assert slept == []


def test_503_is_retried_then_succeeds():
    """Europe PMC returns 502/503 under sustained use. That is normal."""
    slept: list[float] = []
    client = FakeHttp(
        {"fullTextXML": [(503, b""), (503, b""), (200, MINIMAL_JATS)]},
        sleep=slept.append,
    )
    got = client.get("https://www.ebi.ac.uk/x/fullTextXML", kind="xml")
    assert got.data == MINIMAL_JATS
    assert slept == [0.5, 1.0]  # backoff, not a tight loop


def test_retries_are_bounded():
    client = FakeHttp({"fullTextXML": (503, b"")}, max_tries=3)
    with pytest.raises(FetchError) as exc:
        client.get("https://www.ebi.ac.uk/x/fullTextXML", kind="xml")
    assert "gave up after 3 tries" in str(exc.value)
    assert len(client.requested) == 3


def test_404_is_not_retried():
    """A permanent failure must not burn the retry budget."""
    client = FakeHttp({"fullTextXML": (404, b"")})
    with pytest.raises(FetchError):
        client.get("https://www.ebi.ac.uk/x/fullTextXML", kind="xml")
    assert len(client.requested) == 1


# --- identifiers --------------------------------------------------------------


@pytest.mark.parametrize(
    "value,doi,pmcid",
    [
        ("10.1038/s41586-023-06713-1", "10.1038/s41586-023-06713-1", None),
        ("doi:10.1038/s41586-023-06713-1", "10.1038/s41586-023-06713-1", None),
        ("https://doi.org/10.1234/abc.def", "10.1234/abc.def", None),
        ("PMC10689238", None, "PMC10689238"),
        ("pmc10689238", None, "PMC10689238"),
        (
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC10689238/",
            None,
            "PMC10689238",
        ),
    ],
)
def test_parse_identifier(value, doi, pmcid):
    ident = parse_identifier(value)
    assert ident.doi == doi
    assert ident.pmcid == pmcid


def test_elife_versioned_doi_keeps_an_unversioned_form():
    """OpenAlex stores 10.7554/elife.104896.3; Europe PMC stores .104896."""
    ident = parse_identifier("10.7554/elife.104896.3")
    assert ident.unversioned_doi == "10.7554/elife.104896"


def test_a_local_file_wins_over_identifier_parsing(tmp_path):
    path = tmp_path / "10.1234-paper.xml"
    path.write_bytes(MINIMAL_JATS)
    ident = parse_identifier(str(path))
    assert ident.is_local
    assert ident.path == path.resolve()


def test_nonsense_is_refused():
    with pytest.raises(FetchError):
        parse_identifier("not a paper")


# --- the source order ---------------------------------------------------------


def test_europe_pmc_is_tried_before_pmc_cloud():
    client = FakeHttp(
        {
            "api.openalex.org": (
                200,
                json.dumps({"ids": {"pmcid": "PMC10689238"}}).encode(),
            ),
            "fullTextXML": (200, MINIMAL_JATS),
        }
    )
    result = PaperFetcher(client).fetch("10.1234/test.2026.1")
    assert result.ok
    assert result.xml_source == "europe-pmc"
    assert not any("pmc-oa-opendata" in u for u in client.requested)


def test_pmc_cloud_takes_over_when_europe_pmc_has_nothing():
    listing = b"<ListBucketResult><Key>PMC10689238.1/meta.json</Key>" \
              b"<Key>PMC10689238.1/article.xml</Key></ListBucketResult>"
    client = FakeHttp(
        {
            "api.openalex.org": (
                200,
                json.dumps({"ids": {"pmcid": "PMC10689238"}}).encode(),
            ),
            "fullTextXML": (404, b""),
            "list-type": (200, listing),
            "meta.json": (200, json.dumps({"license_code": "CC BY"}).encode()),
            "article.xml": (200, MINIMAL_JATS),
        }
    )
    result = PaperFetcher(client).fetch("10.1234/test.2026.1")
    assert result.ok
    assert result.xml_source == "pmc-cloud"


def test_oai_pmh_is_the_fallback_after_pmc_cloud():
    client = FakeHttp(
        {
            "api.openalex.org": (
                200,
                json.dumps({"ids": {"pmcid": "PMC10689238"}}).encode(),
            ),
            "fullTextXML": (404, b""),
            "list-type": (200, b"<ListBucketResult></ListBucketResult>"),
            "oai.cgi": (200, MINIMAL_JATS),
        }
    )
    result = PaperFetcher(client).fetch("10.1234/test.2026.1")
    assert result.ok
    assert result.xml_source == "ncbi-oai-pmh"


def test_oai_pmh_error_document_is_not_mistaken_for_a_paper():
    """OAI-PMH reports 'no record' as a 200 with an <error> element."""
    error_doc = (
        b"<?xml version='1.0'?><OAI-PMH><responseDate>2026</responseDate>"
        b'<error code="idDoesNotExist">no such record</error>' + b" " * 200 + b"</OAI-PMH>"
    )
    client = FakeHttp(
        {
            "api.openalex.org": (
                200,
                json.dumps({"ids": {"pmcid": "PMC9999999"}}).encode(),
            ),
            "fullTextXML": (404, b""),
            "list-type": (200, b"<ListBucketResult></ListBucketResult>"),
            "oai.cgi": (200, error_doc),
            "api.biorxiv.org": (404, b""),
        }
    )
    result = PaperFetcher(client).fetch("10.1234/test.2026.1")
    assert not result.ok
    assert any("idDoesNotExist" in outcome for _s, outcome in result.attempts)


def test_biorxiv_is_last_and_says_it_is_a_preprint():
    details = json.dumps(
        {
            "collection": [
                {
                    "license": "cc_by",
                    "jatsxml": "https://www.biorxiv.org/content/early/x.source.xml",
                }
            ]
        }
    ).encode()
    client = FakeHttp(
        {
            "api.openalex.org": (404, b""),
            "europepmc": (404, b""),
            "list-type": (200, b"<ListBucketResult></ListBucketResult>"),
            "oai.cgi": (404, b""),
            "api.biorxiv.org": (200, details),
            "biorxiv.org/content": (200, MINIMAL_JATS),
        }
    )
    result = PaperFetcher(client).fetch("10.1101/2026.09.01.000001")
    assert result.ok
    assert result.xml_source == "biorxiv"
    assert any("peer review" in note for note in result.notes)


def test_every_door_shut_explains_the_legal_options():
    client = FakeHttp({})
    result = PaperFetcher(client).fetch("10.1234/nowhere")
    assert not result.ok
    summary = result.summary()
    assert "ask the corresponding author" in summary
    assert "Sci-Hub" in summary  # named only to say we do not use it
    assert "institution" in summary


# --- rights -------------------------------------------------------------------


def test_cc_by_is_tier_a():
    client = FakeHttp(
        {
            "api.openalex.org": (200, json.dumps({"ids": {"pmcid": "PMC1234567"}}).encode()),
            "fullTextXML": (200, MINIMAL_JATS),
        }
    )
    result = PaperFetcher(client).fetch("10.1234/test.2026.1")
    assert result.licence == "cc-by"
    assert result.rights_tier is RightsTier.A_OPEN
    assert result.rights_tier.may_display_figures


def test_nd_from_pmc_is_not_promoted_to_tier_a():
    """PMC's subset counts ND as commercial-use-OK. We must not inherit that."""
    no_licence_jats = MINIMAL_JATS.replace(
        b"<permissions><license xlink:href=\"https://creativecommons.org/licenses/by/4.0/\">"
        b"\n<license-p>This is an open access article under CC BY.</license-p></license></permissions>",
        b"",
    )
    listing = b"<ListBucketResult><Key>PMC1234567.1/meta.json</Key><Key>PMC1234567.1/article.xml</Key></ListBucketResult>"
    client = FakeHttp(
        {
            "api.openalex.org": (200, json.dumps({"ids": {"pmcid": "PMC1234567"}}).encode()),
            "fullTextXML": (404, b""),
            "list-type": (200, listing),
            "meta.json": (200, json.dumps({"license_code": "CC BY-ND"}).encode()),
            "article.xml": (200, no_licence_jats),
        }
    )
    result = PaperFetcher(client).fetch("10.1234/test.2026.1")
    assert result.licence == "cc-by-nd"
    assert result.rights_tier is RightsTier.B_RESTRICTED
    assert not result.rights_tier.may_display_figures


@pytest.mark.parametrize(
    "code,expected",
    [
        ("CC BY", "cc-by"),
        ("CC0", "cc0"),
        ("CC BY-NC-ND", "cc-by-nc-nd"),
        ("NO-CC CODE", None),
        (None, None),
        ("something unheard of", None),
    ],
)
def test_pmc_licence_codes(code, expected):
    assert licence_from_pmc_code(code) == expected


def test_a_retraction_is_reported():
    listing = b"<ListBucketResult><Key>PMC1234567.1/meta.json</Key><Key>PMC1234567.1/article.xml</Key></ListBucketResult>"
    client = FakeHttp(
        {
            "api.openalex.org": (200, json.dumps({"ids": {"pmcid": "PMC1234567"}}).encode()),
            "fullTextXML": (404, b""),
            "list-type": (200, listing),
            "meta.json": (
                200,
                json.dumps({"license_code": "CC BY", "is_retracted": True}).encode(),
            ),
            "article.xml": (200, MINIMAL_JATS),
        }
    )
    result = PaperFetcher(client).fetch("10.1234/test.2026.1")
    assert any("RETRACTED" in note for note in result.notes)


# --- figure pixels ------------------------------------------------------------


def test_the_pdf_is_fetched_and_verified(tmp_path):
    listing = (
        b"<ListBucketResult><Key>PMC1234567.1/article.xml</Key>"
        b"<Key>PMC1234567.1/article.pdf</Key></ListBucketResult>"
    )
    client = FakeHttp(
        {
            "api.openalex.org": (200, json.dumps({"ids": {"pmcid": "PMC1234567"}}).encode()),
            "fullTextXML": (200, MINIMAL_JATS),
            "list-type": (200, listing),
            "article.pdf": (200, MINIMAL_PDF),
        }
    )
    result = PaperFetcher(client, cache_dir=tmp_path).fetch("10.1234/test.2026.1")
    assert result.pdf_path is not None
    assert result.pdf_path.read_bytes() == MINIMAL_PDF


def test_a_pdf_endpoint_serving_html_leaves_no_file(tmp_path):
    """The PMC and europepmc render endpoints answer scripts with HTML or 403."""
    listing = (
        b"<ListBucketResult><Key>PMC1234567.1/article.xml</Key>"
        b"<Key>PMC1234567.1/article.pdf</Key></ListBucketResult>"
    )
    client = FakeHttp(
        {
            "api.openalex.org": (200, json.dumps({"ids": {"pmcid": "PMC1234567"}}).encode()),
            "fullTextXML": (200, MINIMAL_JATS),
            "list-type": (200, listing),
            "article.pdf": (200, PMC_ERROR_PAGE),
        }
    )
    result = PaperFetcher(client, cache_dir=tmp_path).fetch("10.1234/test.2026.1")
    assert result.pdf_path is None
    assert not list(tmp_path.rglob("*.pdf"))


def test_no_pdf_warns_that_pmc_images_cannot_show_panel_letters():
    client = FakeHttp(
        {
            "api.openalex.org": (200, json.dumps({"ids": {"pmcid": "PMC1234567"}}).encode()),
            "fullTextXML": (200, MINIMAL_JATS),
        }
    )
    result = PaperFetcher(client).fetch("10.1234/test.2026.1")
    joined = " ".join(result.notes)
    assert "650-800" in joined and "300 dpi" in joined


# --- the reader's own copy ----------------------------------------------------


def test_a_local_pdf_is_tier_c(tmp_path):
    path = tmp_path / "mine.pdf"
    path.write_bytes(MINIMAL_PDF)
    result = PaperFetcher(FakeHttp({})).fetch(str(path))
    assert result.rights_tier is RightsTier.C_PDF_ONLY
    assert result.pdf_source == "reader-copy"
    assert any("never stored" in note for note in result.notes)


def test_a_local_jats_file_needs_no_network(tmp_path):
    path = tmp_path / "mine.xml"
    path.write_bytes(MINIMAL_JATS)
    client = FakeHttp({})
    result = PaperFetcher(client).fetch(str(path))
    assert result.ok
    assert result.paper.title == "A small test paper"
    assert client.requested == []


@needs_corpus
def test_a_real_corpus_paper_reads_offline():
    client = FakeHttp({})
    result = PaperFetcher(client).fetch(str(VOCALISATION))
    assert result.ok
    assert result.rights_tier is RightsTier.A_OPEN
    assert result.paper.main_figures()
    assert client.requested == []


def test_a_local_file_that_is_neither_is_refused(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("some notes about a paper", encoding="utf-8")
    with pytest.raises(FetchError):
        PaperFetcher(FakeHttp({})).fetch(str(path))


# --- no accidental network ----------------------------------------------------


def test_nothing_in_this_module_opens_a_socket_by_default(monkeypatch):
    """A guard: HttpClient must be the only door, and tests must close it."""

    def forbidden(*_a, **_kw):
        raise AssertionError("a test tried to use the network")

    monkeypatch.setattr(fetch.urllib.request, "urlopen", forbidden)
    client = FakeHttp({"x": (200, MINIMAL_JATS)})
    assert client.get("https://example.org/x", kind="xml").data == MINIMAL_JATS
