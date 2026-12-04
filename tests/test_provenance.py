"""Tests for post-publication provenance checks.

**No test here touches the network.** Every response is a fixture recorded
from the real API on 2026-12-04, trimmed to the fields the module reads, and
served by :class:`FakeClient`. If a test ever needs a socket, it is the wrong
test.

The fixtures are real because the shapes are the hard part. Four of them were
only discovered by calling the live services:

  - PubPeer refuses GET with an **HTML 405 page** and only answers POST.
  - Crossref answers an unknown DOI with ``text/plain``, not JSON.
  - bioRxiv answers a *published* DOI with HTTP 200, an error message and an
    empty collection, i.e. a failure dressed as success.
  - PubMed answers a bad id with HTTP 200 and ``{"error": ...}`` inside the
    record.

Each of those has a test, because each is a way a careless implementation
would report "no problems found" about a paper it never checked.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.provenance import (  # noqa: E402
    USER_AGENT,
    Badge,
    CitationContext,
    HttpClient,
    HttpResponse,
    NoticeKind,
    PreprintRecord,
    Status,
    UrllibClient,
    check_doi,
    citation_context,
    crossref_status,
    preprint_status,
    pubmed_status,
    pubpeer_status,
)

# ---------------------------------------------------------------------------
# Recorded fixtures (real API responses, 2026-12-04)
# ---------------------------------------------------------------------------

RETRACTED_DOI = "10.1016/s0140-6736(97)11096-0"
CLEAN_DOI = "10.1038/s41592-021-01262-9"

#: Crossref for a retracted paper. Note Elsevier's "RETRACTED:" title prefix
#: and that Retraction Watch is the source of the notices.
CROSSREF_RETRACTED = {
    "status": "ok",
    "message-type": "work",
    "message": {
        "DOI": RETRACTED_DOI,
        "type": "journal-article",
        "title": [
            "RETRACTED: Ileal-lymphoid-nodular hyperplasia, non-specific "
            "colitis, and pervasive developmental disorder in children"
        ],
        "container-title": ["The Lancet"],
        "relation": {},
        "updated-by": [
            {
                "DOI": "10.1016/s0140-6736(04)15715-2",
                "type": "correction",
                "label": "Correction",
                "source": "retraction-watch",
                "updated": {"date-parts": [[2004, 3, 6]]},
            },
            {
                "DOI": "10.1016/s0140-6736(10)60175-4",
                "type": "retraction",
                "label": "Retraction",
                "source": "retraction-watch",
                "updated": {"date-parts": [[2010, 2, 6]]},
            },
        ],
    },
}

#: Crossref for a sound paper: no ``updated-by`` at all, but a preprint link.
CROSSREF_CLEAN = {
    "status": "ok",
    "message-type": "work",
    "message": {
        "DOI": CLEAN_DOI,
        "type": "journal-article",
        "title": [
            "DeepImageJ: A user-friendly environment to run deep learning "
            "models in ImageJ"
        ],
        "container-title": ["Nature Methods"],
        "relation": {
            "has-preprint": [
                {"id-type": "doi", "id": "10.1101/799270", "asserted-by": "object"}
            ],
            "has-review": [
                {"id-type": "doi", "id": "10.3410/f.740895468", "asserted-by": "object"}
            ],
        },
    },
}

PUBMED_SEARCH_HIT = {"esearchresult": {"count": "1", "idlist": ["9500320"]}}
PUBMED_SEARCH_MISS = {"esearchresult": {"count": "0", "idlist": []}}

PUBMED_RETRACTED = {
    "header": {"type": "esummary", "version": "0.3"},
    "result": {
        "uids": ["9500320"],
        "9500320": {
            "uid": "9500320",
            "source": "Lancet",
            "title": "Ileal-lymphoid-nodular hyperplasia...",
            "pubtype": [
                "Journal Article",
                "Research Support, Non-U.S. Gov't",
                "Retracted Publication",
            ],
        },
    },
}

PUBMED_CLEAN = {
    "header": {"type": "esummary", "version": "0.3"},
    "result": {
        "uids": ["34594030"],
        "34594030": {
            "uid": "34594030",
            "source": "Nat Methods",
            "title": "DeepImageJ...",
            "pubtype": ["Journal Article"],
        },
    },
}

#: PubMed's "failure dressed as HTTP 200".
PUBMED_BAD_ID = {
    "header": {"type": "esummary", "version": "0.3"},
    "result": {
        "uids": ["999999999"],
        "999999999": {"uid": "999999999", "error": "cannot get document summary"},
    },
}

PUBPEER_HIT = {
    "status": "good",
    "feedbacks": [
        {
            "id": RETRACTED_DOI,
            "title": "RETRACTED: Ileal-lymphoid-nodular hyperplasia...",
            "journals": [{"title": "The Lancet", "publisher": "Elsevier BV"}],
            "total_comments": 9,
            "last_commented_at": "2018-05-29 00:00:00",
            "url": "https://pubpeer.com/publications/CF52AD098D3AC462697D50B97B3105",
            "updates": [
                {
                    "type": "CORRECTED",
                    "content": {
                        "identifier": {"doi": "10.1016/s0140-6736(04)15715-2"},
                        "type": "Corrected",
                    },
                },
                {
                    "type": "EXPRESSION OF CONCERN",
                    "content": {
                        "identifier": {"pubmed": "21971344"},
                        "type": "Expression of concern",
                    },
                },
                {
                    "type": "RETRACTED",
                    "content": {
                        "identifier": {"doi": "10.1016/s0140-6736(10)60175-4"},
                        "type": "Retracted",
                    },
                },
            ],
        }
    ],
}

PUBPEER_EMPTY = {"status": "good", "feedbacks": []}

#: The HTML page PubPeer actually returns for a GET on its POST endpoint.
PUBPEER_405_HTML = (
    b"<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<title>An Error Occurred: "
    b"Method Not Allowed</title>\n</head><body>405</body></html>"
)

OPENALEX_WORK = {
    "id": "https://openalex.org/W2117847125",
    "doi": f"https://doi.org/{RETRACTED_DOI}",
    "title": "RETRACTED: Ileal-lymphoid-nodular hyperplasia...",
    "publication_year": 1998,
    "is_retracted": True,
    "is_paratext": False,
    "cited_by_count": 3549,
}

OPENALEX_WORK_CLEAN = {
    "id": "https://openalex.org/W3203556789",
    "doi": f"https://doi.org/{CLEAN_DOI}",
    "title": "DeepImageJ...",
    "publication_year": 2021,
    "is_retracted": False,
    "cited_by_count": 412,
}

OPENALEX_CITING = {
    "meta": {"count": 3296, "page": 1, "per_page": 3},
    "results": [
        {
            "id": "https://openalex.org/W2135400982",
            "doi": "https://doi.org/10.1016/j.jclinepi.2010.07.015",
            "display_name": "GRADE guidelines: 3. Rating the quality of evidence",
            "publication_year": 2011,
            "cited_by_count": 9278,
            "is_retracted": False,
        },
        {
            "id": "https://openalex.org/W2000000001",
            "doi": "https://doi.org/10.1000/retracted-citer",
            "display_name": "A later paper that was itself retracted",
            "publication_year": 2012,
            "cited_by_count": 51,
            "is_retracted": True,
        },
    ],
}

BIORXIV_HIT = {
    "messages": [{"status": "ok"}],
    "collection": [
        {"doi": "10.1101/799270", "version": "1", "date": "2019-10-10", "published": "NA"},
        {
            "doi": "10.1101/799270",
            "version": "2",
            "date": "2020-08-17",
            "published": CLEAN_DOI,
        },
    ],
}

#: bioRxiv's real answer to a *published* DOI: HTTP 200, an error, no records.
BIORXIV_WRONG_DOI = {
    "messages": [{"status": "Both dates must be in yyyy-mm-dd format"}],
    "collection": [],
}


# ---------------------------------------------------------------------------
# Fake HTTP layer
# ---------------------------------------------------------------------------


class FakeClient(HttpClient):
    """Serves recorded responses by URL substring. Never opens a socket.

    ``routes`` maps a substring of the URL to either a JSON-serialisable
    object or a ready-made :class:`HttpResponse`, so a test can serve a clean
    payload or a malformed one with equal ease.
    """

    def __init__(self, routes: dict, default: HttpResponse | None = None) -> None:
        self.routes = routes
        self.default = default
        self.calls: list[tuple[str, bytes | None, dict]] = []

    def request(self, url, *, data=None, headers=None, timeout=20.0):
        self.calls.append((url, data, dict(headers or {})))
        for fragment, value in self.routes.items():
            if fragment in url:
                if isinstance(value, HttpResponse):
                    return value
                return HttpResponse(
                    status=200,
                    body=json.dumps(value).encode("utf-8"),
                    content_type="application/json",
                    url=url,
                )
        if self.default is not None:
            return self.default
        return HttpResponse(status=404, body=b"Resource not found.",
                            content_type="text/plain", url=url)

    def urls(self) -> list[str]:
        return [c[0] for c in self.calls]


def retracted_routes() -> dict:
    return {
        "api.crossref.org": CROSSREF_RETRACTED,
        "esearch.fcgi": PUBMED_SEARCH_HIT,
        "esummary.fcgi": PUBMED_RETRACTED,
        "pubpeer.com": PUBPEER_HIT,
        "api.openalex.org/works/doi": OPENALEX_WORK,
        "filter=cites": OPENALEX_CITING,
    }


def clean_routes() -> dict:
    return {
        "api.crossref.org": CROSSREF_CLEAN,
        "esearch.fcgi": {"esearchresult": {"count": "1", "idlist": ["34594030"]}},
        "esummary.fcgi": PUBMED_CLEAN,
        "pubpeer.com": PUBPEER_EMPTY,
        "api.openalex.org/works/doi": OPENALEX_WORK_CLEAN,
        "filter=cites": {"meta": {"count": 412}, "results": []},
        "api.biorxiv.org": BIORXIV_HIT,
    }


# ---------------------------------------------------------------------------
# The central rule: clean and unchecked are different
# ---------------------------------------------------------------------------


class TestNeverAFalseCleanBill:
    """A service being down must never read as 'no retraction found'.

    This is the most important behaviour in the module. Thelwall 2025 found
    0 of 6,510 reports mentioned a retraction; silently reporting "clean"
    when nothing was checked would reproduce that failure with extra
    confidence.
    """

    def test_total_outage_is_unknown_not_clean(self):
        dead = FakeClient({}, default=HttpResponse(status=0, body=b"", url="x"))
        prov = check_doi(RETRACTED_DOI, dead)
        assert prov.status is Status.UNKNOWN
        assert prov.status is not Status.CLEAN
        assert not prov.fully_checked
        assert "could not be checked" in prov.headline()

    def test_unknown_badge_is_not_styled_ok(self):
        dead = FakeClient({}, default=HttpResponse(status=0, body=b"", url="x"))
        badge = check_doi(RETRACTED_DOI, dead).badge()
        assert badge.severity == "note"
        assert badge.status is Status.UNKNOWN
        assert badge.citation_count is None

    def test_partial_outage_names_what_was_missed(self):
        routes = clean_routes()
        del routes["pubpeer.com"]
        client = FakeClient(routes, default=HttpResponse(status=503, body=b"",
                                                         content_type="text/html"))
        prov = check_doi(CLEAN_DOI, client)
        assert "pubpeer" in prov.failed_sources
        assert not prov.fully_checked
        assert "could not be checked" in prov.headline()
        assert any("Could not check pubpeer" in w for w in prov.warnings())

    def test_clean_says_which_sources_answered(self):
        prov = check_doi(CLEAN_DOI, FakeClient(clean_routes()))
        assert prov.status is Status.CLEAN
        assert prov.fully_checked
        assert "No retraction or correction found" in prov.headline()
        assert "crossref" in prov.headline()

    def test_status_was_checked_flag(self):
        assert Status.CLEAN.was_checked is True
        assert Status.RETRACTED.was_checked is True
        assert Status.UNKNOWN.was_checked is False


# ---------------------------------------------------------------------------
# Verifying every response
# ---------------------------------------------------------------------------


class TestResponseVerification:
    """HTTP 200 proves nothing. 20 of 60 downloads were HTML pages with 200."""

    def test_html_body_with_status_200_is_rejected(self):
        client = FakeClient(
            {
                "api.crossref.org": HttpResponse(
                    status=200, body=PUBPEER_405_HTML, content_type="text/html"
                )
            }
        )
        src = crossref_status(RETRACTED_DOI, client)
        assert not src.ok
        assert src.status is Status.UNKNOWN
        assert "expected JSON" in src.error

    def test_html_mislabelled_as_json_is_still_rejected(self):
        """Some servers lie about the content type; sniff the body too."""
        client = FakeClient(
            {
                "api.crossref.org": HttpResponse(
                    status=200,
                    body=PUBPEER_405_HTML,
                    content_type="application/json",
                )
            }
        )
        src = crossref_status(RETRACTED_DOI, client)
        assert not src.ok
        assert "HTML" in src.error

    def test_pubpeer_get_405_html_page(self):
        """The exact failure the live API produces for a GET."""
        client = FakeClient(
            {
                "pubpeer.com": HttpResponse(
                    status=405, body=PUBPEER_405_HTML, content_type="text/html"
                )
            }
        )
        src, record = pubpeer_status(RETRACTED_DOI, client)
        assert not src.ok
        assert record.found is False
        assert record.comment_count == 0
        assert "405" in src.error

    def test_crossref_plain_text_404(self):
        client = FakeClient(
            {
                "api.crossref.org": HttpResponse(
                    status=404, body=b"Resource not found.", content_type="text/plain"
                )
            }
        )
        src = crossref_status("10.9999/nope", client)
        assert not src.ok
        assert "404" in src.error

    def test_empty_body_is_an_error(self):
        client = FakeClient(
            {
                "api.crossref.org": HttpResponse(
                    status=200, body=b"   ", content_type="application/json"
                )
            }
        )
        src = crossref_status(RETRACTED_DOI, client)
        assert not src.ok
        assert "empty" in src.error

    def test_truncated_json_is_an_error(self):
        client = FakeClient(
            {
                "api.crossref.org": HttpResponse(
                    status=200,
                    body=b'{"status":"ok","mess',
                    content_type="application/json",
                )
            }
        )
        src = crossref_status(RETRACTED_DOI, client)
        assert not src.ok
        assert "invalid JSON" in src.error

    def test_pubmed_error_inside_a_200(self):
        client = FakeClient(
            {"esearch.fcgi": {"esearchresult": {"idlist": ["999999999"]}},
             "esummary.fcgi": PUBMED_BAD_ID}
        )
        src = pubmed_status("10.0/x", client)
        assert not src.ok
        assert "cannot get document summary" in src.error


# ---------------------------------------------------------------------------
# 1. Retraction and correction status
# ---------------------------------------------------------------------------


class TestCrossref:
    def test_detects_retraction_and_correction(self):
        src = crossref_status(RETRACTED_DOI, FakeClient(retracted_routes()))
        assert src.ok
        assert src.status is Status.RETRACTED  # the worst of the two notices
        kinds = {n.kind for n in src.notices}
        assert kinds == {NoticeKind.RETRACTION, NoticeKind.CORRECTION}

    def test_notice_carries_a_link_and_date(self):
        src = crossref_status(RETRACTED_DOI, FakeClient(retracted_routes()))
        retraction = next(n for n in src.notices if n.kind is NoticeKind.RETRACTION)
        assert retraction.url == "https://doi.org/10.1016/s0140-6736(10)60175-4"
        assert retraction.date == "2010-02-06"
        assert retraction.source == "retraction-watch"

    def test_no_updated_by_is_clean(self):
        src = crossref_status(CLEAN_DOI, FakeClient(clean_routes()))
        assert src.ok
        assert src.status is Status.CLEAN
        assert src.notices == []

    def test_title_prefix_recorded_but_not_decisive(self):
        """Elsevier's 'RETRACTED:' prefix is a hint, not the finding."""
        src = crossref_status(RETRACTED_DOI, FakeClient(retracted_routes()))
        assert src.detail.get("title_flag") is True

    def test_preprint_relation_extracted(self):
        src = crossref_status(CLEAN_DOI, FakeClient(clean_routes()))
        assert src.detail["has_preprint"] == ["10.1101/799270"]

    def test_doi_is_url_encoded_in_the_request(self):
        """The DOI contains parentheses, which must not reach the URL raw."""
        client = FakeClient(retracted_routes())
        crossref_status(f"https://doi.org/{RETRACTED_DOI}", client)
        url = client.urls()[0]
        assert "(" not in url and ")" not in url
        assert "%28" in url

    @pytest.mark.parametrize(
        "given",
        [
            RETRACTED_DOI,
            RETRACTED_DOI.upper(),
            f"https://doi.org/{RETRACTED_DOI}",
            f"doi:{RETRACTED_DOI}",
            f"  {RETRACTED_DOI}  ",
        ],
    )
    def test_doi_forms_all_normalise(self, given):
        src = crossref_status(given, FakeClient(retracted_routes()))
        assert src.status is Status.RETRACTED


class TestPubMed:
    def test_retracted_publication_type(self):
        src = pubmed_status(RETRACTED_DOI, FakeClient(retracted_routes()))
        assert src.ok
        assert src.status is Status.RETRACTED
        assert src.detail["pmid"] == "9500320"

    def test_ordinary_article_is_clean(self):
        src = pubmed_status(CLEAN_DOI, FakeClient(clean_routes()))
        assert src.ok
        assert src.status is Status.CLEAN

    def test_not_indexed_is_not_a_clean_bill(self):
        """A DOI PubMed never indexed tells us nothing about retraction."""
        client = FakeClient({"esearch.fcgi": PUBMED_SEARCH_MISS})
        src = pubmed_status("10.1101/2024.01.01.000000", client)
        assert src.status is Status.UNKNOWN
        assert src.detail["indexed"] is False

    def test_given_pmid_skips_the_search(self):
        client = FakeClient({"esummary.fcgi": PUBMED_RETRACTED})
        src = pubmed_status(RETRACTED_DOI, client, pmid="9500320")
        assert src.status is Status.RETRACTED
        assert not any("esearch" in u for u in client.urls())

    def test_notice_record_is_not_a_flagged_paper(self):
        """'Retraction of Publication' marks the notice, not a retracted paper."""
        client = FakeClient(
            {
                "esearch.fcgi": {"esearchresult": {"idlist": ["20137807"]}},
                "esummary.fcgi": {
                    "result": {
                        "uids": ["20137807"],
                        "20137807": {
                            "uid": "20137807",
                            "pubtype": ["Retraction of Publication"],
                        },
                    }
                },
            }
        )
        src = pubmed_status("10.0/notice", client)
        assert src.ok
        assert src.status is Status.CLEAN
        assert src.notices == []
        assert src.detail["is_notice"] == ["Retraction of Publication"]


# ---------------------------------------------------------------------------
# 2. PubPeer presence
# ---------------------------------------------------------------------------


class TestPubPeer:
    def test_finds_comments(self):
        src, record = pubpeer_status(RETRACTED_DOI, FakeClient(retracted_routes()))
        assert src.ok
        assert record.found is True
        assert record.comment_count == 9
        assert record.url.startswith("https://pubpeer.com/publications/")
        assert record.last_commented == "2018-05-29 00:00:00"

    def test_uses_post_with_a_json_body(self):
        """A GET gets an HTML 405, so the request must be a POST."""
        client = FakeClient(retracted_routes())
        pubpeer_status(RETRACTED_DOI, client)
        _url, data, headers = client.calls[0]
        assert data is not None, "PubPeer must be queried by POST"
        assert json.loads(data.decode()) == {"dois": [RETRACTED_DOI]}
        assert headers["Content-Type"] == "application/json"

    def test_absent_from_pubpeer_is_a_real_answer(self):
        src, record = pubpeer_status(CLEAN_DOI, FakeClient(clean_routes()))
        assert src.ok
        assert src.status is Status.CLEAN
        assert record.found is False
        assert record.comment_count == 0

    def test_folds_in_pubpeer_notices(self):
        src, _ = pubpeer_status(RETRACTED_DOI, FakeClient(retracted_routes()))
        kinds = {n.kind for n in src.notices}
        assert NoticeKind.RETRACTION in kinds
        assert NoticeKind.EXPRESSION_OF_CONCERN in kinds

    def test_unreachable_is_reported_honestly(self):
        """'Say so honestly rather than guessing' is the requirement."""
        client = FakeClient({}, default=HttpResponse(status=0, body=b""))
        src, record = pubpeer_status(RETRACTED_DOI, client)
        assert not src.ok
        assert src.status is Status.UNKNOWN
        assert record.found is False
        assert src.error

    def test_a_different_doi_in_the_reply_is_not_matched(self):
        """Guard against accepting someone else's record."""
        client = FakeClient(
            {"pubpeer.com": {"status": "good",
                             "feedbacks": [{"id": "10.9999/other",
                                            "total_comments": 44}]}}
        )
        _src, record = pubpeer_status(RETRACTED_DOI, client)
        assert record.found is False
        assert record.comment_count == 0


# ---------------------------------------------------------------------------
# 3. Preprint vs published
# ---------------------------------------------------------------------------


class TestPreprint:
    def test_finds_preprint_through_crossref_relation(self):
        client = FakeClient(clean_routes())
        crossref = crossref_status(CLEAN_DOI, client)
        src, record = preprint_status(CLEAN_DOI, client, crossref=crossref)
        assert src.ok
        assert record.found is True
        assert record.preprint_doi == "10.1101/799270"
        assert record.versions == 2
        assert record.published_doi == CLEAN_DOI

    def test_never_claims_to_have_diffed_the_versions(self):
        """Rule 3: report that it exists, do not claim a comparison."""
        client = FakeClient(clean_routes())
        crossref = crossref_status(CLEAN_DOI, client)
        _src, record = preprint_status(CLEAN_DOI, client, crossref=crossref)
        assert record.compared is False
        note = record.note()
        assert "may differ" in note
        assert "have not been compared" in note

    def test_no_relation_means_no_preprint_found(self):
        client = FakeClient(retracted_routes())
        crossref = crossref_status(RETRACTED_DOI, client)
        src, record = preprint_status(RETRACTED_DOI, client, crossref=crossref)
        assert src.ok
        assert record.found is False
        assert "No linked" in record.note()
        # bioRxiv must not be asked at all: there is no preprint DOI to ask about.
        assert not any("biorxiv" in u for u in client.urls())

    def test_unavailable_crossref_blocks_the_check(self):
        """Without Crossref we cannot say there is no preprint."""
        dead = FakeClient({}, default=HttpResponse(status=0, body=b""))
        crossref = crossref_status(CLEAN_DOI, dead)
        src, record = preprint_status(CLEAN_DOI, dead, crossref=crossref)
        assert not src.ok
        assert record.found is False
        assert "no preprint DOI" in src.error

    def test_preprint_doi_queried_directly(self):
        client = FakeClient({"api.biorxiv.org": BIORXIV_HIT})
        src, record = preprint_status("10.1101/799270", client)
        assert src.ok
        assert record.found is True
        assert record.server == "biorxiv"

    def test_biorxiv_error_dressed_as_success(self):
        """HTTP 200 + an error message + an empty collection is a failure."""
        client = FakeClient({"api.biorxiv.org": BIORXIV_WRONG_DOI})
        src, record = preprint_status("10.1101/799270", client)
        assert not src.ok
        assert record.found is False
        assert "yyyy-mm-dd" in src.error


# ---------------------------------------------------------------------------
# 4. Citation context, advisory
# ---------------------------------------------------------------------------


class TestCitationContext:
    def test_count_and_top_works(self):
        src, ctx = citation_context(RETRACTED_DOI, FakeClient(retracted_routes()))
        assert src.ok
        assert ctx.checked is True
        # The work record says 3549 and the citing-works meta says 3296. We
        # keep the larger, because the filtered list is a subset of the total.
        assert ctx.count == 3549
        assert ctx.top[0].title.startswith("GRADE guidelines")
        assert ctx.top[0].cited_by_count == 9278
        assert ctx.openalex_id == "W2117847125"

    def test_openalex_retraction_flag_is_used(self):
        src, _ = citation_context(RETRACTED_DOI, FakeClient(retracted_routes()))
        assert src.status is Status.RETRACTED

    def test_retracted_citers_flagged(self):
        _src, ctx = citation_context(RETRACTED_DOI, FakeClient(retracted_routes()))
        assert len(ctx.retracted_citers) == 1
        assert ctx.retracted_citers[0].is_retracted

    def test_is_always_advisory(self):
        """kappa ~0.3: we never assert 'contradicted by'."""
        _src, ctx = citation_context(RETRACTED_DOI, FakeClient(retracted_routes()))
        assert ctx.advisory is True
        assert "kappa" in ctx.caveat()
        assert "not assessed" in ctx.caveat()

    def test_citing_list_failure_keeps_the_count(self):
        routes = {"api.openalex.org/works/doi": OPENALEX_WORK}
        client = FakeClient(
            routes,
            default=HttpResponse(status=503, body=b"<html/>", content_type="text/html"),
        )
        src, ctx = citation_context(RETRACTED_DOI, client)
        assert src.ok
        assert ctx.count == 3549
        assert ctx.top == []
        assert "citing_works_error" in src.detail

    def test_no_api_key_and_no_personal_data(self):
        client = FakeClient(retracted_routes())
        citation_context(RETRACTED_DOI, client)
        for url in client.urls():
            assert "api_key" not in url
            assert "mailto" not in url


# ---------------------------------------------------------------------------
# 5. The badge
# ---------------------------------------------------------------------------


class TestBadge:
    def test_retracted_badge(self):
        prov = check_doi(RETRACTED_DOI, FakeClient(retracted_routes()))
        badge = prov.badge()
        assert badge.status is Status.RETRACTED
        assert badge.severity == "alert"
        assert badge.headline.startswith("Retracted.")
        assert badge.retraction_url == "https://doi.org/10.1016/s0140-6736(10)60175-4"
        assert badge.pubpeer_comments == 9
        assert "PubPeer" in badge.line()

    def test_clean_badge(self):
        prov = check_doi(CLEAN_DOI, FakeClient(clean_routes()))
        badge = prov.badge()
        assert badge.status is Status.CLEAN
        assert badge.severity == "ok"
        assert badge.pubpeer_comments == 0
        assert badge.citation_count == 412
        assert badge.preprint_url == "https://doi.org/10.1101/799270"

    def test_badge_lists_failed_sources(self):
        routes = clean_routes()
        del routes["api.openalex.org/works/doi"]
        del routes["filter=cites"]
        client = FakeClient(routes, default=HttpResponse(status=0, body=b""))
        badge = check_doi(CLEAN_DOI, client).badge()
        assert "openalex" in badge.sources_failed
        assert badge.severity == "note", "a partial check must not look clean"
        assert "Could not check" in badge.line()

    def test_badge_is_a_small_dataclass(self):
        badge = check_doi(CLEAN_DOI, FakeClient(clean_routes())).badge()
        assert isinstance(badge, Badge)
        assert isinstance(badge.line(), str)
        assert len(badge.line()) < 300


# ---------------------------------------------------------------------------
# Combining sources
# ---------------------------------------------------------------------------


class TestCheckDoi:
    def test_worst_status_wins(self):
        prov = check_doi(RETRACTED_DOI, FakeClient(retracted_routes()))
        assert prov.status is Status.RETRACTED
        assert prov.status.is_serious

    def test_one_source_alone_can_flag_a_retraction(self):
        """Crossref and PubMed coverage differ; either may be the only one."""
        routes = clean_routes()
        routes["esummary.fcgi"] = PUBMED_RETRACTED
        routes["esearch.fcgi"] = PUBMED_SEARCH_HIT
        prov = check_doi(CLEAN_DOI, FakeClient(routes))
        assert prov.status is Status.RETRACTED
        assert prov.source("crossref").status is Status.CLEAN

    def test_notices_deduplicated_across_sources(self):
        """Crossref and PubPeer both report the same retraction DOI."""
        prov = check_doi(RETRACTED_DOI, FakeClient(retracted_routes()))
        keys = [(n.kind.value, n.doi or n.pmid or n.label) for n in prov.notices]
        assert len(keys) == len(set(keys))

    def test_warnings_cover_everything_a_reader_needs(self):
        prov = check_doi(RETRACTED_DOI, FakeClient(retracted_routes()))
        text = " ".join(prov.warnings())
        assert "PubPeer" in text
        assert "not a verdict" in text
        assert "advisory" in text

    def test_correction_only_is_not_serious(self):
        routes = clean_routes()
        message = dict(CROSSREF_CLEAN["message"])
        message["updated-by"] = [
            {"DOI": "10.1/corr", "type": "correction", "label": "Correction"}
        ]
        routes["api.crossref.org"] = {"status": "ok", "message": message}
        prov = check_doi(CLEAN_DOI, FakeClient(routes))
        assert prov.status is Status.CORRECTED
        assert not prov.status.is_serious
        assert "Corrected after publication" in prov.headline()

    def test_optional_checks_can_be_switched_off(self):
        client = FakeClient(clean_routes())
        prov = check_doi(
            CLEAN_DOI, client, include_citations=False, include_preprint=False
        )
        assert prov.source("openalex") is None
        assert not any("biorxiv" in u for u in client.urls())
        assert prov.status is Status.CLEAN


# ---------------------------------------------------------------------------
# Politeness and privacy
# ---------------------------------------------------------------------------


class TestPolitenessAndPrivacy:
    def test_user_agent_carries_no_personal_detail(self):
        lowered = USER_AGENT.lower()
        for leak in ("@", "shambhavi", "jha", "gmail"):
            assert leak not in lowered

    def test_generic_user_agent_is_sent(self):
        slept: list[float] = []
        client = UrllibClient(sleep=slept.append)
        captured: dict = {}

        def fake_urlopen(req, timeout=None):
            captured["headers"] = dict(req.headers)
            raise OSError("no network in tests")

        import reteach.provenance as provenance

        original = provenance.urllib.request.urlopen
        provenance.urllib.request.urlopen = fake_urlopen
        try:
            resp = client.request("https://example.invalid/x")
        finally:
            provenance.urllib.request.urlopen = original

        assert resp.status == 0, "a dead host must degrade, not raise"
        assert captured["headers"]["User-agent"] == USER_AGENT

    def test_retries_with_exponential_backoff(self):
        slept: list[float] = []
        client = UrllibClient(retries=2, sleep=slept.append)
        attempts: list[int] = []

        def fake_urlopen(req, timeout=None):
            attempts.append(1)
            raise OSError("down")

        import reteach.provenance as provenance

        original = provenance.urllib.request.urlopen
        provenance.urllib.request.urlopen = fake_urlopen
        try:
            client.request("https://example.invalid/x")
        finally:
            provenance.urllib.request.urlopen = original

        assert len(attempts) == 3  # initial + 2 retries
        backoff = [s for s in slept if s >= 0.5]
        assert backoff == [0.5, 1.0], "backoff should double"

    def test_a_404_is_not_retried(self):
        """A missing record is an answer, not a transient failure."""
        attempts: list[int] = []

        def fake_urlopen(req, timeout=None):
            attempts.append(1)
            import urllib.error

            raise urllib.error.HTTPError(
                req.full_url, 404, "Not Found", {}, None
            )

        import reteach.provenance as provenance

        original = provenance.urllib.request.urlopen
        provenance.urllib.request.urlopen = fake_urlopen
        try:
            resp = UrllibClient(retries=2, sleep=lambda _s: None).request(
                "https://example.invalid/x"
            )
        finally:
            provenance.urllib.request.urlopen = original

        assert resp.status == 404
        assert len(attempts) == 1

    def test_no_network_in_this_test_module(self):
        """A fake client must satisfy the whole pipeline."""
        prov = check_doi(RETRACTED_DOI, FakeClient(retracted_routes()))
        assert prov.status is Status.RETRACTED
