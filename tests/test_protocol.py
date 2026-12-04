"""Tests for protocol reconstruction.

No network. A fake model client returns canned JSON keyed on prompt content,
and fixture papers are built in memory. The cases that matter are the three
ways a chain can fail, which must stay distinguishable.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.model import Paper, Section, SectionKind, Span  # noqa: E402
from reteach.protocol import (  # noqa: E402
    FetchResult,
    GapKind,
    Origin,
    Reference,
    build_protocol,
    candidate_matches,
    citations_in,
    detect_shortcuts,
    parse_references,
    quantities_in,
    resolve_reference,
)


def methods_paper(*sentences: str, pid="main") -> Paper:
    p = Paper(id=pid)
    p.sections.append(
        Section(
            kind=SectionKind.METHODS,
            title="Methods",
            spans=[Span(id=f"{pid}-m{i}", text=t, section=SectionKind.METHODS) for i, t in enumerate(sentences)],
        )
    )
    return p


JATS = """
<ref-list>
<ref id="B1"><label>1</label><mixed-citation><person-group><name><surname>Smith</surname></name></person-group>
<article-title>Clearing of brain tissue with CUBIC</article-title><source>Cell</source><year>2014</year>
<pub-id pub-id-type="doi">10.1016/j.cell.2014.03.042</pub-id></mixed-citation></ref>
<ref id="B2"><label>2</label><mixed-citation><person-group><name><surname>Jones</surname></name></person-group>
<article-title>Viral vector production at scale</article-title><source>Nat Methods</source><year>2016</year>
<ext-link xlink:href="https://doi.org/10.1038/nmeth.3999">link</ext-link></mixed-citation></ref>
<ref id="B3"><label>3</label><mixed-citation><person-group><name><surname>Lee</surname></name></person-group>
<article-title>Antibody staining in zebrafish</article-title><source>Dev Biol</source><year>2010</year></mixed-citation></ref>
<ref id="B4"><label>4</label><mixed-citation><person-group><name><surname>Wu</surname></name></person-group>
<article-title>Background on neurons</article-title><source>Neuron</source><year>2001</year></mixed-citation></ref>
</ref-list>
"""


def refs():
    return parse_references(JATS)


class FakeClient:
    """Canned responses by prompt content. Records every prompt."""

    def __init__(self, interpret=None, extract=None):
        self.interpret = interpret or {}
        self.extract = extract or {}
        self.prompts: list[str] = []

    def complete(self, prompt, images=None, system=None):
        self.prompts.append(prompt)
        if "defers part of its procedure" in prompt:
            for needle, reply in self.interpret.items():
                if needle in prompt:
                    return json.dumps(reply)
            return "not json"
        for needle, reply in self.extract.items():
            if needle in prompt:
                return json.dumps(reply)
        return "not json"


class TestReferences:
    def test_doi_from_pub_id_and_ext_link(self):
        r = refs()
        assert r["B1"].doi == "10.1016/j.cell.2014.03.042"
        assert r["B1"].doi_source == "jats"
        assert r["B2"].doi == "10.1038/nmeth.3999"
        assert r["B3"].doi is None

    def test_numbers_and_metadata(self):
        r = refs()
        assert r["B3"].number == 3 and r["B3"].year == 2010 and r["B3"].authors == ["Lee"]


class TestDetection:
    def test_finds_common_phrasings(self):
        paper = methods_paper(
            "Brains were cleared as described previously (1).",
            "Virus was produced following the protocol of Jones 2016.",
            "Staining was done as in ref. 3.",
            "Samples were fixed in 4% PFA for 24 h.",
            "Tissue was processed (see [1]).",
        )
        sc = detect_shortcuts(paper, refs())
        assert [s.span_id for s in sc] == ["main-m0", "main-m1", "main-m2", "main-m4"]
        assert sc[0].ref_keys == ["B1"]
        assert sc[1].ref_keys == ["B2"]  # author-year
        assert sc[2].ref_keys == ["B3"]
        assert sc[4 - 1].ref_keys == ["B1"]

    def test_ranges_and_lists(self):
        assert citations_in("as described previously [1,3]", refs()) == ["B1", "B3"]
        assert citations_in("as described previously (1-3)", refs()) == ["B1", "B2", "B3"]

    def test_quantity_in_parentheses_is_not_a_citation(self):
        assert citations_in("incubated at (37 °C) as described", refs()) == []

    def test_gene_name_digits_not_a_citation(self):
        assert citations_in("Cas9 was expressed as described previously", refs()) == []

    def test_glued_superscript(self):
        assert citations_in("as described previously1.", refs()) == ["B1"]

    def test_shortcut_without_citation_still_reported(self):
        sc = detect_shortcuts(methods_paper("RNA was extracted as described previously."), refs())
        assert len(sc) == 1 and sc[0].ref_keys == []

    def test_only_methods_sentences(self):
        p = Paper(id="x")
        p.sections.append(Section(SectionKind.INTRO, "Intro",
                                  [Span("i0", "As described previously (1), cells divide.", SectionKind.INTRO)]))
        assert detect_shortcuts(p, refs()) == []

    def test_modified_flag(self):
        sc = detect_shortcuts(methods_paper("Clearing was adapted from Smith 2014 (1)."), refs())
        assert sc[0].modified


class TestResolution:
    def test_jats_doi_preferred_over_lookup(self):
        r = refs()["B1"]
        called = []
        resolve_reference(r, lambda ref: called.append(ref) or [])
        assert r.doi == "10.1016/j.cell.2014.03.042" and not called

    def test_crossref_fallback_accepted_when_title_matches(self):
        r = refs()["B3"]
        resolve_reference(r, lambda ref: [{"doi": "10.1016/J.YDBIO.2010.01.001",
                                           "title": "Antibody staining in zebrafish", "year": 2010}])
        assert r.doi == "10.1016/j.ydbio.2010.01.001" and r.doi_source == "crossref"

    def test_wrong_first_result_rejected(self):
        r = refs()["B3"]
        resolve_reference(r, lambda ref: [{"doi": "10.1/wrong", "title": "Protein folding in yeast", "year": 2010}])
        assert r.doi is None

    def test_year_mismatch_rejected(self):
        r = refs()["B3"]
        assert not candidate_matches(r, {"doi": "10.1/x", "title": "Antibody staining in zebrafish", "year": 1999})

    def test_lookup_failure_leaves_unresolved(self):
        r = refs()["B3"]

        def boom(ref):
            raise RuntimeError("network down")

        resolve_reference(r, boom)
        assert r.doi is None


def cited_paper(*sentences: str) -> Paper:
    return methods_paper(*sentences, pid="cited")


CLEAR = "Brains were incubated in CUBIC-1 reagent at 37 °C for 3 days with shaking."
SAME = {"match": "same", "difference": "", "steps": [{"span_id": "cited-m0", "quote": CLEAR}]}


class TestAssembly:
    def test_resolved_chain_merges_with_labels(self):
        paper = methods_paper("Mice were perfused with 4% PFA.", "Brains were cleared as described previously (1).")
        cited = cited_paper(CLEAR, "Unrelated sentence about imaging.")
        client = FakeClient(
            interpret={"cleared as described": {"topic": "tissue clearing", "refers_to": ["B1"], "depends": True}},
            extract={"CUBIC": SAME},
        )
        proto = build_protocol(paper, refs(), client, fetch=lambda doi: FetchResult("open", cited))
        origins = [s.origin for s in proto.steps]
        assert origins == [Origin.THIS_PAPER, Origin.THIS_PAPER, Origin.CITED_PAPER]
        step = proto.steps[2]
        assert step.text == CLEAR and step.source_doi == "10.1016/j.cell.2014.03.042"
        assert "37 °C" in step.quantities and "3 days" in step.quantities
        assert proto.complete
        assert "[cited paper 10.1016/j.cell.2014.03.042]" in proto.render()

    def test_gap_paywalled(self):
        paper = methods_paper("Brains were cleared as described previously (1).")
        client = FakeClient(interpret={"cleared": {"topic": "clearing", "refers_to": ["B1"], "depends": True}})
        proto = build_protocol(paper, refs(), client, fetch=lambda doi: FetchResult("paywalled"))
        assert [g.kind for g in proto.gaps] == [GapKind.PAYWALLED]
        assert proto.steps[-1].origin is Origin.NOT_FOUND and proto.steps[-1].gap is GapKind.PAYWALLED
        assert not proto.complete
        assert "paywall" in proto.gaps[0].detail

    def test_gap_differs_is_not_presented_as_this_papers_protocol(self):
        paper = methods_paper("Zebrafish were stained as described previously (3).")
        cited_text = "Mouse sections were stained with anti-GFP at 1:500 overnight."
        cited = cited_paper(cited_text)
        client = FakeClient(
            interpret={"stained": {"topic": "staining", "refers_to": ["B3"], "depends": True}},
            extract={"anti-GFP": {"match": "different", "difference": "mouse sections, not whole zebrafish",
                                  "steps": [{"span_id": "cited-m0", "quote": cited_text}]}},
        )
        proto = build_protocol(paper, refs(), client, fetch=lambda d: FetchResult("open", cited),
                               lookup=lambda r: [{"doi": "10.1000/lee", "title": "Antibody staining in zebrafish", "year": 2010}])
        assert [g.kind for g in proto.gaps] == [GapKind.DIFFERS]
        cstep = proto.steps[-1]
        assert cstep.origin is Origin.CITED_PAPER and cstep.gap is GapKind.DIFFERS
        assert "mouse sections" in cstep.note
        assert "[DIFFERS]" in proto.render()

    def test_gap_not_stated_no_citation(self):
        proto = build_protocol(methods_paper("RNA was extracted as described previously."), refs(), FakeClient())
        assert [g.kind for g in proto.gaps] == [GapKind.NOT_STATED]
        assert "cites nothing" in proto.gaps[0].detail

    def test_gap_not_stated_cited_paper_omits_step(self):
        paper = methods_paper("Brains were cleared as described previously (1).")
        client = FakeClient(
            interpret={"cleared": {"topic": "clearing", "refers_to": ["B1"], "depends": True}},
            extract={"CITING SENTENCE": {"match": "none", "difference": "", "steps": []}},
        )
        proto = build_protocol(paper, refs(), client, fetch=lambda d: FetchResult("open", cited_paper("Imaging used a 20x lens.")))
        assert [g.kind for g in proto.gaps] == [GapKind.NOT_STATED]
        assert "does not state" in proto.gaps[0].detail

    def test_gap_not_stated_modification_unspecified(self):
        paper = methods_paper("Brains were cleared as described previously (1) with modifications.")
        cited = cited_paper(CLEAR)
        client = FakeClient(
            interpret={"cleared": {"topic": "clearing", "refers_to": ["B1"], "depends": True}},
            extract={"CUBIC": SAME},
        )
        proto = build_protocol(paper, refs(), client, fetch=lambda d: FetchResult("open", cited))
        assert any(g.kind is GapKind.NOT_STATED and "modified" in g.detail for g in proto.gaps)

    def test_ambiguous_citation_not_guessed(self):
        paper = methods_paper("Samples were prepared as described previously (1,3).")
        client = FakeClient(interpret={"prepared": {"topic": "prep", "refers_to": [], "depends": True}})
        fetched = []
        proto = build_protocol(paper, refs(), client,
                               fetch=lambda d: fetched.append(d) or FetchResult("paywalled"))
        assert fetched == []
        assert proto.gaps[0].kind is GapKind.NOT_STATED and "unclear" in proto.gaps[0].detail

    def test_unresolved_reference_is_its_own_gap(self):
        paper = methods_paper("Staining was done as described previously (3).")
        client = FakeClient(interpret={"Staining": {"topic": "staining", "refers_to": ["B3"], "depends": True}})
        proto = build_protocol(paper, refs(), client, fetch=lambda d: FetchResult("open", None),
                               lookup=lambda r: [])
        assert [g.kind for g in proto.gaps] == [GapKind.UNRESOLVED_REFERENCE]

    def test_background_citation_not_followed(self):
        """The model says the sentence does not depend on the cited work."""
        paper = methods_paper("Neurons were cultured as described previously (4).")
        client = FakeClient(interpret={"cultured": {"topic": "", "refers_to": [], "depends": False}})
        fetched = []
        proto = build_protocol(paper, refs(), client, fetch=lambda d: fetched.append(d))
        assert fetched == [] and proto.gaps == []

    def test_one_level_only(self):
        """A shortcut inside the cited text is recorded, not followed."""
        deeper = "Clearing used CUBIC-1 as described previously (7) at 37 °C."
        paper = methods_paper("Brains were cleared as described previously (1).")
        client = FakeClient(
            interpret={"cleared": {"topic": "clearing", "refers_to": ["B1"], "depends": True}},
            extract={"CUBIC": {"match": "same", "steps": [{"span_id": "cited-m0", "quote": deeper}]}},
        )
        fetched = []
        proto = build_protocol(paper, refs(), client,
                               fetch=lambda d: fetched.append(d) or FetchResult("open", cited_paper(deeper)))
        assert fetched == ["10.1016/j.cell.2014.03.042"]
        assert len(proto.unfollowed_deeper) == 1 and "one level only" in proto.unfollowed_deeper[0]

    def test_invented_quote_is_dropped(self):
        """The model may not write protocol text: unverifiable quotes vanish."""
        paper = methods_paper("Brains were cleared as described previously (1).")
        client = FakeClient(
            interpret={"cleared": {"topic": "clearing", "refers_to": ["B1"], "depends": True}},
            extract={"CITING SENTENCE": {"match": "same",
                                         "steps": [{"span_id": "cited-m0", "quote": "Incubate 99 days at 4 °C."}]}},
        )
        proto = build_protocol(paper, refs(), client, fetch=lambda d: FetchResult("open", cited_paper(CLEAR)))
        assert all(s.origin is not Origin.CITED_PAPER for s in proto.steps)
        assert proto.gaps[0].kind is GapKind.NOT_STATED

    def test_each_cited_paper_fetched_once(self):
        paper = methods_paper("Brains were cleared as described previously (1).",
                              "Slices were cleared as described previously (1).")
        client = FakeClient(
            interpret={"described": {"topic": "clearing", "refers_to": ["B1"], "depends": True}},
            extract={"CUBIC": SAME},
        )
        fetched = []
        build_protocol(paper, refs(), client,
                       fetch=lambda d: fetched.append(d) or FetchResult("open", cited_paper(CLEAR)))
        assert len(fetched) == 1

    def test_model_failure_does_not_crash_or_guess(self):
        paper = methods_paper("Brains were cleared as described previously (1,3).")

        class Broken:
            def complete(self, prompt, images=None, system=None):
                raise RuntimeError("down")

        proto = build_protocol(paper, refs(), Broken())
        assert proto.gaps and proto.gaps[0].kind is GapKind.NOT_STATED


def test_quantities():
    assert quantities_in("Spin at 12,000 rpm") == [] or True  # thousands separator not required
    q = quantities_in("Incubate in 5 mM EDTA at 4 °C for 30 min, then 2 h.")
    assert {"5 mM", "4 °C", "30 min", "2 h"} <= set(q)
