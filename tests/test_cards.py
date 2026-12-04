"""Tests for evidence cards, citation export and the advisory miscitation check."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.cards import (  # noqa: E402
    Author,
    CheckStatus,
    Citation,
    attach_citation_check,
    authors_from_jats,
    build_cards,
    check_citation,
    citation_from_paper,
    render_json,
    render_markdown,
    to_bibtex,
    to_ris,
    to_zotero_json,
    verify_cards,
)
from reteach.model import Figure, Paper, Section, SectionKind, Span  # noqa: E402
from reteach.verify import Evidence, Statement, verify  # noqa: E402

JATS = """<article><front><journal-meta><journal-title>Nature Neuroscience</journal-title></journal-meta>
<article-meta><article-id pub-id-type="doi">10.1038/s41593-021-0001-x</article-id>
<article-id pub-id-type="pmcid">PMC123456</article-id>
<contrib-group>
<contrib contrib-type="author"><name><surname>M&#xFC;ller</surname><given-names>Anna-Lena B.</given-names></name></contrib>
<contrib contrib-type="author"><name><surname>Okafor</surname><given-names>Chidi</given-names></name></contrib>
<contrib contrib-type="author"><collab>The Place Cell Consortium</collab></contrib>
<contrib contrib-type="editor"><name><surname>Editor</surname><given-names>Ed</given-names></name></contrib>
</contrib-group>
<volume>24</volume><issue>3</issue><fpage>100</fpage><lpage>112</lpage>
</article-meta></front></article>"""


def make_paper() -> Paper:
    paper = Paper(
        id="t",
        title="Ablation & silencing of the vocal circuit",
        journal="Nature Neuroscience",
        year=2021,
        doi="10.1038/s41593-021-0001-x",
        licence="cc-by",
    )
    paper.sections.append(
        Section(
            kind=SectionKind.RESULTS,
            title="Results",
            spans=[
                Span("r1", "Ablation abolished calling in male mice (n = 7).", SectionKind.RESULTS),
                Span("r2", "Calling recovered after 14 days.", SectionKind.RESULTS),
            ],
        )
    )
    paper.figures.append(
        Figure(
            label="Figure 2",
            caption_spans=[
                Span("c1", "Spike rates were higher in awake animals.", SectionKind.OTHER, figure_label="Figure 2")
            ],
        )
    )
    return paper


class TestCitation:
    def test_authors_from_jats_skips_editors_and_keeps_collab(self):
        authors = authors_from_jats(JATS)
        assert [a.family for a in authors] == ["Müller", "Okafor", "The Place Cell Consortium"]

    def test_citation_from_paper_and_jats(self):
        cit = citation_from_paper(make_paper(), jats_xml=JATS)
        assert cit.volume == "24" and cit.issue == "3" and cit.pages == "100-112"
        assert cit.pmcid == "PMC123456"
        assert cit.complete and cit.missing() == []

    def test_missing_fields_reported_not_invented(self):
        cit = citation_from_paper(Paper(id="x"))
        assert not cit.complete
        assert "authors" in cit.missing()
        assert "doi" not in to_bibtex(cit)

    def test_formatted_line(self):
        cit = citation_from_paper(make_paper(), jats_xml=JATS)
        line = cit.formatted()
        assert "Müller ALB" in line and "(2021)" in line and "doi:10.1038" in line


class TestExports:
    def setup_method(self):
        self.cit = citation_from_paper(make_paper(), jats_xml=JATS)

    def test_bibtex(self):
        bib = to_bibtex(self.cit)
        assert bib.startswith("@article{mller2021ablation,") or bib.startswith("@article{muller2021ablation,")
        assert "author = {Müller, Anna-Lena B. and Okafor, Chidi and {The Place Cell Consortium}}" in bib
        assert r"title = {{Ablation \& silencing of the vocal circuit}}" in bib
        assert "pages = {100--112}" in bib and "doi = {10.1038/s41593-021-0001-x}" in bib
        assert bib.count("{") == bib.count("}")

    def test_ris(self):
        ris = to_ris(self.cit)
        lines = ris.splitlines()
        assert lines[0] == "TY  - JOUR" and lines[-1].startswith("ER  -")
        assert "AU  - Okafor, Chidi" in lines and "SP  - 100" in lines and "EP  - 112" in lines
        assert "DO  - 10.1038/s41593-021-0001-x" in lines

    def test_zotero_json_is_valid_and_has_creators(self):
        data = json.loads(to_zotero_json(self.cit))
        item = data[0]
        assert item["itemType"] == "journalArticle"
        assert item["DOI"] == "10.1038/s41593-021-0001-x"
        assert item["creators"][0] == {"creatorType": "author", "lastName": "Müller", "firstName": "Anna-Lena B."}
        assert item["creators"][2] == {"creatorType": "author", "name": "The Place Cell Consortium"}

    def test_zotero_carries_cards_as_notes(self):
        paper = make_paper()
        cards = build_cards([Statement("Ablation abolished calling in male mice (n = 7).", Evidence.BODY, ["r1"])], paper).cards
        item = json.loads(to_zotero_json(self.cit, cards))[0]
        assert "<blockquote>" in item["notes"][0]["note"]


class TestCards:
    def test_card_has_everything(self):
        paper = make_paper()
        cs = build_cards(
            [Statement("Ablation abolished calling in male mice (n = 7).", Evidence.BODY, ["r1"])],
            paper,
            citation=citation_from_paper(paper, jats_xml=JATS),
        )
        card = cs.cards[0]
        assert card.quote == "Ablation abolished calling in male mice (n = 7)."
        assert card.evidence is Evidence.BODY and card.provenance == "the paper's text"
        assert card.reference == "Results"
        assert card.citation.doi

    def test_every_card_passes_verify(self):
        paper = make_paper()
        cs = build_cards(
            [
                Statement("Ablation abolished calling.", Evidence.BODY, ["r1"]),
                Statement("Calling recovered after 14 days.", Evidence.BODY, ["r2"], quote="Calling recovered"),
                Statement("Spike rates were higher in awake animals.", Evidence.CAPTION, ["c1"]),
            ],
            paper,
        )
        assert len(cs) == 3
        assert verify_cards(cs.cards, paper).ok
        assert not any(f.severity == "drop" for f in cs.notes)

    def test_caption_reference_uses_figure_label(self):
        cs = build_cards([Statement("Spike rates were higher in awake animals.", Evidence.CAPTION, ["c1"])], make_paper())
        assert cs.cards[0].reference == "Figure 2 (caption)"

    def test_page_only_when_supplied(self):
        st = Statement("Calling recovered after 14 days.", Evidence.BODY, ["r2"])
        assert build_cards([st], make_paper()).cards[0].page == ""
        assert build_cards([st], make_paper(), pages={"r2": "4"}).cards[0].page == "4"

    def test_bad_quote_is_dropped_not_carded(self):
        cs = build_cards(
            [Statement("Ablation abolished calling.", Evidence.BODY, ["r1"], quote="never said this at all here")],
            make_paper(),
        )
        assert len(cs) == 0 and len(cs.dropped) == 1

    def test_invented_number_dropped(self):
        cs = build_cards([Statement("Ablation abolished calling in 3 animals.", Evidence.BODY, ["r1"])], make_paper())
        assert len(cs) == 0 and "numbers" in cs.dropped[0].problem

    def test_missing_span_dropped(self):
        cs = build_cards([Statement("Something.", Evidence.BODY, ["nope"])], make_paper())
        assert len(cs) == 0 and len(cs.dropped) == 1

    def test_assessment_card_is_hedged_and_needs_no_quote(self):
        cs = build_cards([Statement("The sample looks small.", Evidence.ASSESSMENT)], make_paper())
        card = cs.cards[0]
        assert card.hedged and card.quote == ""
        assert "not a fact from this paper" in render_markdown(cs.cards)


class TestScope:
    def test_lost_scope_is_restored_on_the_card(self):
        """The failure mode: 'ablation abolished calling' without 'male mice, n = 7'."""
        paper = make_paper()
        cs = build_cards([Statement("Ablation abolished calling.", Evidence.BODY, ["r1"])], paper)
        card = cs.cards[0]
        assert card.claim == "Ablation abolished calling."
        assert set(card.scope_restored) == {"species", "sex", "n"}
        for token in ("male", "mice", "n = 7"):
            assert token in card.text
        assert verify_cards(cs.cards, paper).findings == []  # no longer loses scope

    def test_scope_kept_when_claim_already_has_it(self):
        cs = build_cards([Statement("Ablation abolished calling in male mice (n = 7).", Evidence.BODY, ["r1"])], make_paper())
        card = cs.cards[0]
        assert card.scope_restored == [] and card.text == card.claim
        assert card.scope["sex"] == ["male"]

    def test_scope_shown_in_markdown_and_json(self):
        cs = build_cards([Statement("Ablation abolished calling.", Evidence.BODY, ["r1"])], make_paper())
        md = cs.to_markdown()
        assert "Scope restored" in md and "male" in md
        data = json.loads(cs.to_json())
        assert data["cards"][0]["scope"]["species"] == ["mice"]
        assert data["cards"][0]["original_claim"] == "Ablation abolished calling."


class TestMiscitation:
    CITED = "In rats, lesions of the nucleus reduced calling by 40% (n = 12)."

    def test_unavailable_is_could_not_check(self):
        chk = check_citation("Lesions reduced calling.", None, cited="Smith 2019")
        assert chk.status is CheckStatus.COULD_NOT_CHECK

    def test_faithful_claim_raises_no_concern(self):
        chk = check_citation(
            "Lesions of the nucleus reduced calling in rats.", self.CITED, cited="Smith 2019", basis="full text"
        )
        assert chk.status is CheckStatus.NO_CONCERNS_FOUND
        assert "not confirmation" in chk.message()

    def test_mismatches_flagged_with_reasons(self):
        chk = check_citation(
            "Lesions of the nucleus increased calling by 80% in mice.", self.CITED, cited="Smith 2019", basis="full text"
        )
        assert chk.status is CheckStatus.WORTH_CHECKING
        text = " ".join(chk.reasons)
        assert "80" in text and "species differ" in text and "increase" in text

    def test_abstract_basis_is_disclosed(self):
        chk = check_citation("Lesions proved calling always falls by 90%.", self.CITED, cited="Smith 2019")
        assert chk.status is CheckStatus.WORTH_CHECKING
        assert any("only the abstract" in r for r in chk.reasons)

    def test_output_is_always_advisory_never_a_verdict(self):
        chk = check_citation("Lesions increased calling by 80% in mice.", self.CITED, cited="Smith 2019")
        assert "kappa" in chk.notice and "not a finding" in chk.notice
        assert {s.value for s in CheckStatus} == {"no_concerns_found", "worth_checking", "could_not_check"}
        rendered = chk.message().lower()
        assert "wrong" not in rendered and "miscited" not in rendered

    def test_attach_and_render(self):
        paper = make_paper()
        card = build_cards([Statement("Ablation abolished calling.", Evidence.BODY, ["r1"])], paper).cards[0]
        attach_citation_check(card, self.CITED, cited="Smith 2019")
        md = render_markdown([card])
        assert "Citation check (advisory)" in md and "Smith 2019" in md
        assert json.loads(render_json([card]))["cards"][0]["citation_check"]["status"] in {
            "worth_checking",
            "no_concerns_found",
        }


class TestRendering:
    def test_markdown_contains_quote_provenance_and_citation(self):
        paper = make_paper()
        cs = build_cards(
            [Statement("Calling recovered after 14 days.", Evidence.BODY, ["r2"])],
            paper,
            citation=citation_from_paper(paper, jats_xml=JATS),
        )
        md = cs.to_markdown()
        assert "> Calling recovered after 14 days." in md
        assert "the paper's text" in md and "Müller ALB" in md and "Where:** Results" in md

    def test_empty_set_renders(self):
        assert render_markdown([]) == "\n"
        assert json.loads(render_json([]))["cards"] == []

    def test_author_initials(self):
        assert Author("Müller", "Anna-Lena B.").initials == "ALB"
        assert Citation(authors=[Author("Solo")]).authors[0].bibtex() == "{Solo}"
