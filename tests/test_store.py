"""Tests for persistence: the cache, the library, knowledge and revision.

The three tests that matter are the ones that protect a decision we would not
notice breaking:

  - the rights check, because storing a figure we may not show is a licence
    breach that nothing downstream would complain about;
  - cache invalidation, because serving the output of a superseded pipeline
    looks exactly like serving the right answer;
  - the knowledge model, because its failure mode is silence: a reader never
    gets an explanation they needed.
"""

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.model import (  # noqa: E402
    Figure,
    Panel,
    Paper,
    RightsTier,
    Section,
    SectionKind,
    Span,
    SupplementaryItem,
)
from reteach.store import (  # noqa: E402
    DEFAULT_KNOWN_AFTER,
    MIGRATIONS,
    REVISION_INTERVALS_DAYS,
    SCHEMA_VERSION,
    Concept,
    RightsError,
    Store,
    next_interval,
    paper_from_json,
    paper_to_json,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def store(tmp_path):
    with Store(tmp_path / "reteach.db", image_dir=tmp_path / "figures") as s:
        yield s


def make_paper(paper_id="PMC10689238", tier=RightsTier.A_OPEN) -> Paper:
    spans = [
        Span("s1", "Place cells remapped after the environment changed.", SectionKind.RESULTS),
        Span("s2", "Cells were recorded with tetrodes in CA1.", SectionKind.METHODS),
    ]
    caption = [Span("c1", "Figure 1. Remapping across environments.", SectionKind.OTHER, "1")]
    fig = Figure(
        label="1",
        caption_spans=caption,
        panels=[Panel(label="a", caption_span_ids=["c1"], bbox=(0, 0, 10, 10), confidence=0.9)],
        image_path="/tmp/fig1.png",
        order_in_document=1,
    )
    paper = Paper(
        id=paper_id,
        title="Remapping in hippocampal place cells",
        journal="Nature Neuroscience",
        year=2023,
        doi="10.1000/abc123",
        licence="cc-by",
        rights_tier=tier,
        sections=[Section(SectionKind.RESULTS, "Results", spans[:1]),
                  Section(SectionKind.METHODS, "Methods", spans[1:])],
        figures=[fig],
        supplementary=[SupplementaryItem("Table S1", "Unit counts", available=False)],
    )
    paper.add_gap("unavailable_supplement", "Table S1 was named but not retrievable.")
    return paper


WALKTHROUGH = {
    "steps": [
        {"id": "step1", "title": "Recording setup", "claim": "CA1 units were recorded with tetrodes.",
         "span_ids": ["s2"]},
        {"id": "step2", "title": "Remapping", "claim": "Place fields remapped across environments.",
         "span_ids": ["s1"]},
    ]
}


# ---------------------------------------------------------------------------
# Migrations
# ---------------------------------------------------------------------------


def test_fresh_database_is_at_current_schema_version(store):
    assert store.schema_version == SCHEMA_VERSION
    assert len(MIGRATIONS) == SCHEMA_VERSION


def test_migrate_is_idempotent(tmp_path):
    path = tmp_path / "a.db"
    with Store(path) as s:
        s.put_analysis(make_paper(), {"ok": True})
    with Store(path) as s:
        assert s.migrate() == SCHEMA_VERSION
        assert s.get_analysis("PMC10689238") is not None


def test_a_newer_schema_is_refused_not_downgraded(tmp_path):
    path = tmp_path / "future.db"
    with Store(path) as s:
        s.db.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 7}")
        s.db.commit()
    with pytest.raises(RuntimeError, match="newer"):
        Store(path)


# ---------------------------------------------------------------------------
# The rights check
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "tier", [RightsTier.B_RESTRICTED, RightsTier.C_PDF_ONLY, RightsTier.D_ABSTRACT_ONLY]
)
def test_figure_crops_are_refused_for_every_tier_but_A(store, tier, tmp_path):
    paper = make_paper(tier=tier)
    with pytest.raises(RightsError) as exc:
        store.put_panel_image(paper, "1", "a", b"\x89PNG not really")
    assert tier.value in str(exc.value)
    # And nothing reached the disk or the index.
    assert store.get_panel_image_path(paper.id, "1", "a") is None
    assert list((tmp_path / "figures").glob("*")) == []


def test_tier_A_crops_are_stored_and_findable(store):
    paper = make_paper(tier=RightsTier.A_OPEN)
    path = store.put_panel_image(paper, "1", "a", b"PNGBYTES")
    assert Path(path).read_bytes() == b"PNGBYTES"
    assert store.get_panel_image_path(paper.id, "1", "a") == path


def test_forget_paper_images_removes_files_and_rows(store):
    paper = make_paper()
    path = store.put_panel_image(paper, "1", "a", b"PNGBYTES")
    assert store.forget_paper_images(paper.id) == 1
    assert not Path(path).exists()
    assert store.get_panel_image_path(paper.id, "1", "a") is None


def test_the_gate_is_the_model_property_not_a_tier_list(store):
    """If may_display_figures ever widens, this test widens with it."""
    for tier in RightsTier:
        paper = make_paper(tier=tier)
        if tier.may_display_figures:
            assert store.put_panel_image(paper, "1", "x", b"B")
        else:
            with pytest.raises(RightsError):
                store.put_panel_image(paper, "1", "x", b"B")


# ---------------------------------------------------------------------------
# The shared analysis cache
# ---------------------------------------------------------------------------


def test_analysis_round_trips_the_whole_paper(store):
    paper = make_paper()
    store.put_analysis(paper, {"central_claim": "Place cells remap.", "cost": 140})
    got_paper, got_analysis = store.get_analysis(paper.id)
    assert got_analysis["central_claim"] == "Place cells remap."
    assert got_paper.id == paper.id
    assert got_paper.rights_tier is RightsTier.A_OPEN
    assert got_paper.doi == "10.1000/abc123"
    assert got_paper.section_text(SectionKind.METHODS) == paper.section_text(SectionKind.METHODS)
    assert got_paper.main_figures()[0].panels[0].bbox == (0, 0, 10, 10)
    assert got_paper.panel_count() == 1
    assert [g.kind for g in got_paper.gaps] == ["unavailable_supplement"]
    assert got_paper.supplementary[0].label == "Table S1"


def test_paper_json_round_trip_is_lossless_for_spans(store):
    paper = make_paper()
    again = paper_from_json(paper_to_json(paper))
    assert set(again.spans()) == set(paper.spans())
    assert again.spans()["s1"].section is SectionKind.RESULTS
    assert again.figures[0].caption_spans[0].figure_label == "1"


def test_a_version_bump_invalidates_the_cache(tmp_path):
    paper = make_paper()
    with Store(tmp_path / "db.sqlite", analysis_version="1") as s:
        s.put_analysis(paper, {"central_claim": "old pipeline"})
        assert s.has_analysis(paper.id)

    # Same database, new pipeline version: the old row must not be served.
    with Store(tmp_path / "db.sqlite", analysis_version="2") as s:
        assert s.get_analysis(paper.id) is None
        assert s.has_analysis(paper.id) is False
        # but it is still reachable deliberately, for comparing versions
        assert s.get_analysis(paper.id, version="1")[1]["central_claim"] == "old pipeline"
        assert s.analysis_versions(paper.id) == ["1"]
        s.put_analysis(paper, {"central_claim": "new pipeline"})
        assert s.get_analysis(paper.id)[1]["central_claim"] == "new pipeline"
        assert sorted(s.analysis_versions(paper.id)) == ["1", "2"]


def test_panel_readings_are_invalidated_by_the_same_bump(tmp_path):
    paper = make_paper()
    with Store(tmp_path / "db.sqlite", analysis_version="1") as s:
        s.put_analysis(paper, {})
        s.put_panel_reading(paper.id, "1", "a", {"reads": "a rate map"})
        assert s.get_panel_reading(paper.id, "1", "a")["reads"] == "a rate map"
    with Store(tmp_path / "db.sqlite", analysis_version="2") as s:
        assert s.get_panel_reading(paper.id, "1", "a") is None
        assert s.panel_readings(paper.id) == {}
        assert s.panel_readings(paper.id, version="1") == {("1", "a"): {"reads": "a rate map"}}


def test_re_running_the_same_version_replaces_rather_than_duplicates(store):
    paper = make_paper()
    store.put_analysis(paper, {"v": 1})
    store.put_analysis(paper, {"v": 2})
    assert store.get_analysis(paper.id)[1] == {"v": 2}
    assert store.analysis_versions(paper.id) == [store.analysis_version]


def test_the_analysis_is_shared_across_readers(store):
    """The economics: one analysis, many readers, one row."""
    paper = make_paper()
    store.put_analysis(paper, {"central_claim": "Place cells remap."}, cost_cents=150)
    for reader in ("ananya", "ben", "chi"):
        store.add_to_library(reader, paper, walkthrough=WALKTHROUGH)
        assert store.get_analysis(paper.id)[1]["central_claim"] == "Place cells remap."
    rows = store.db.execute("SELECT COUNT(*) AS n FROM analysis").fetchone()["n"]
    assert rows == 1


def test_drop_analysis_version_clears_its_panel_readings(tmp_path):
    paper = make_paper()
    with Store(tmp_path / "db.sqlite", analysis_version="1") as s:
        s.put_analysis(paper, {})
        s.put_panel_reading(paper.id, "1", "a", {"x": 1})
        assert s.drop_analysis_version("1") == 1
        assert s.get_analysis(paper.id) is None
        assert s.get_panel_reading(paper.id, "1", "a") is None


# ---------------------------------------------------------------------------
# The library
# ---------------------------------------------------------------------------


def test_library_stores_metadata_and_walkthrough_but_no_pdf(store):
    paper = make_paper()
    entry = store.add_to_library("ananya", paper, authors=["Jha, S.", "Roy, A."],
                                 walkthrough=WALKTHROUGH)
    assert entry.doi == "10.1000/abc123"
    assert entry.title == "Remapping in hippocampal place cells"
    assert entry.authors == ["Jha, S.", "Roy, A."]
    assert entry.walkthrough["steps"][0]["claim"].startswith("CA1 units")
    assert entry.finished is False

    columns = {r[1] for r in store.db.execute("PRAGMA table_info(library)")}
    assert not {c for c in columns if "pdf" in c or "blob" in c or "fulltext" in c}


def test_notes_and_highlights_survive_a_re_teach(store):
    paper = make_paper()
    store.add_to_library("ananya", paper, walkthrough=WALKTHROUGH)
    store.add_note("ananya", paper.id, "Check the tetrode drift controls.")
    store.add_highlight("ananya", paper.id, "Place fields remapped across environments.")
    store.add_to_library("ananya", paper, walkthrough={"steps": [{"id": "s", "claim": "redone"}]})
    entry = store.get_library_entry("ananya", paper.id)
    assert entry.notes == ["Check the tetrode drift controls."]
    assert entry.highlights == ["Place fields remapped across environments."]
    assert entry.walkthrough["steps"][0]["claim"] == "redone"


def test_libraries_are_per_reader(store):
    paper = make_paper()
    store.add_to_library("ananya", paper, walkthrough=WALKTHROUGH)
    assert [e.paper_id for e in store.library("ananya")] == [paper.id]
    assert store.library("ben") == []


def test_notes_on_a_paper_not_in_the_library_raise(store):
    with pytest.raises(KeyError):
        store.add_note("ananya", "PMC000", "note")
    with pytest.raises(KeyError):
        store.mark_finished("ananya", "PMC000")


def test_removing_a_paper_removes_its_cards(store):
    paper = make_paper()
    store.add_to_library("ananya", paper, walkthrough=WALKTHROUGH)
    store.schedule_cards("ananya", paper.id, [{"id": "q1", "prompt": "What remapped?"}])
    store.remove_from_library("ananya", paper.id)
    assert store.get_library_entry("ananya", paper.id) is None
    assert store.due_cards("ananya", on=date.today() + timedelta(days=365)) == []


# ---------------------------------------------------------------------------
# The knowledge model
# ---------------------------------------------------------------------------


def test_knows_is_false_until_the_threshold_is_reached(store):
    gate = Concept("figure_type", "flow cytometry gating")
    assert store.knows("ananya", gate) is False
    store.record_explained("ananya", [gate], paper_id="P1")
    assert store.knows("ananya", gate) is False  # one paper is not knowing it
    store.record_explained("ananya", [gate], paper_id="P2")
    assert store.knows("ananya", gate) is True
    assert store.exposure("ananya", gate).papers == ["P1", "P2"]


def test_three_gates_in_one_paper_count_once(store):
    """Seeing it three times in one figure is one encounter with the idea."""
    gate = ("figure_type", "flow cytometry gating")
    for _ in range(3):
        store.record_explained("ananya", [gate], paper_id="P1")
    assert store.exposure("ananya", gate).times == 1
    assert store.knows("ananya", gate) is False


def test_concept_names_are_normalised(store):
    store.record_explained("ananya", [("Technique", "Flow  Cytometry")], paper_id="P1")
    store.record_explained("ananya", [("technique", "flow cytometry")], paper_id="P2")
    assert store.knows("ananya", "FLOW CYTOMETRY") is True
    assert store.exposure("ananya", "flow cytometry").times == 2


def test_kinds_are_separate_namespaces(store):
    store.record_explained("ananya", [("figure_type", "heatmap")], paper_id="P1")
    store.record_explained("ananya", [("figure_type", "heatmap")], paper_id="P2")
    assert store.knows("ananya", ("figure_type", "heatmap")) is True
    assert store.knows("ananya", ("technique", "heatmap")) is False


def test_knowledge_is_per_reader(store):
    gate = ("figure_type", "gating strategy")
    store.record_explained("ananya", [gate], paper_id="P1")
    store.record_explained("ananya", [gate], paper_id="P2")
    assert store.knows("ananya", gate) is True
    assert store.knows("ben", gate) is False


def test_i_didnt_get_this_overrides_the_count(store):
    gate = ("figure_type", "gating strategy")
    store.record_explained("ananya", [gate], paper_id="P1")
    store.record_explained("ananya", [gate], paper_id="P2")
    assert store.knows("ananya", gate) is True
    store.record_confusion("ananya", gate)
    assert store.knows("ananya", gate) is False
    assert store.exposure("ananya", gate).confused is True
    # Teaching it again clears the flag.
    store.record_explained("ananya", [gate], paper_id="P3")
    assert store.knows("ananya", gate) is True


def test_confusion_on_a_never_seen_concept_is_recorded(store):
    store.record_confusion("ananya", ("stat", "two-way anova"))
    exp = store.exposure("ananya", ("stat", "two-way anova"))
    assert exp.times == 0 and exp.confused is True
    assert store.knows("ananya", ("stat", "two-way anova")) is False


def test_unknown_of_is_what_still_needs_explaining(store):
    needed = [
        ("technique", "patch clamp"),
        ("figure_type", "raster plot"),
        ("stat", "bonferroni correction"),
    ]
    for paper in ("P1", "P2"):
        store.record_explained("ananya", needed[:1], paper_id=paper)
    todo = store.unknown_of("ananya", needed)
    assert [c.name for c in todo] == ["raster plot", "bonferroni correction"]
    assert [c.name for c in store.known_concepts("ananya")] == ["patch clamp"]
    assert store.known_concepts("ananya", kind="figure_type") == []


def test_a_stricter_threshold_can_be_demanded(store):
    c = ("technique", "crispr knock-in")
    for paper in ("P1", "P2"):
        store.record_explained("ananya", [c], paper_id=paper)
    assert store.knows("ananya", c) is True
    assert store.knows("ananya", c, times=3) is False
    assert DEFAULT_KNOWN_AFTER == 2


def test_an_explanation_outside_a_paper_always_counts(store):
    c = ("term", "allele frequency")
    store.record_explained("ananya", [c])
    store.record_explained("ananya", [c])
    assert store.knows("ananya", c) is True


def test_knowledge_survives_reopening_the_database(tmp_path):
    c = ("figure_type", "volcano plot")
    with Store(tmp_path / "k.db") as s:
        s.record_explained("ananya", [c], paper_id="P1")
        s.record_explained("ananya", [c], paper_id="P2")
    with Store(tmp_path / "k.db") as s:
        assert s.knows("ananya", c) is True


# ---------------------------------------------------------------------------
# Revision
# ---------------------------------------------------------------------------


def test_revision_gathers_claims_highlights_and_notes(store):
    paper = make_paper()
    store.add_to_library("ananya", paper, walkthrough=WALKTHROUGH)
    store.add_highlight("ananya", paper.id, "Place fields remapped across environments.")
    store.add_note("ananya", paper.id, "Compare with Muller & Kubie.")
    store.mark_finished("ananya", paper.id)

    rev = store.revision("ananya", paper.id)
    assert rev.title == paper.title
    assert [c["text"] for c in rev.claims] == [
        "CA1 units were recorded with tetrodes.",
        "Place fields remapped across environments.",
    ]
    assert rev.claims[0]["span_ids"] == ["s2"]  # still traceable
    assert rev.highlights == ["Place fields remapped across environments."]
    assert rev.notes == ["Compare with Muller & Kubie."]
    assert rev.is_empty is False


def test_revision_caps_the_claims_so_it_stays_two_minutes(store):
    paper = make_paper()
    many = {"steps": [{"id": f"s{i}", "claim": f"claim {i}"} for i in range(20)]}
    store.add_to_library("ananya", paper, walkthrough=many)
    assert len(store.revision("ananya", paper.id).claims) == 5
    assert len(store.revision("ananya", paper.id, max_claims=2).claims) == 2


def test_revision_of_a_paper_not_in_the_library_raises(store):
    with pytest.raises(KeyError):
        store.revision("ananya", "PMC000")


def test_cards_start_on_the_first_interval(store):
    paper = make_paper()
    store.add_to_library("ananya", paper, walkthrough=WALKTHROUGH)
    start = date(2026, 12, 4)
    cards = store.schedule_cards(
        "ananya",
        paper.id,
        [{"id": "q1", "prompt": "What remapped?", "answer": "Place fields.", "span_ids": ["s1"]}],
        start=start,
    )
    assert cards[0].due_on == (start + timedelta(days=REVISION_INTERVALS_DAYS[0])).isoformat()
    assert cards[0].rung == 0
    assert cards[0].span_ids == ["s1"]
    assert store.due_cards("ananya", on=start) == []
    assert len(store.due_cards("ananya", on=start + timedelta(days=1))) == 1


def test_correct_recall_climbs_the_ladder_and_a_lapse_drops_to_the_bottom(store):
    paper = make_paper()
    store.add_to_library("ananya", paper, walkthrough=WALKTHROUGH)
    day = date(2026, 12, 4)
    store.schedule_cards("ananya", paper.id, [{"id": "q1", "prompt": "?"}], start=day)

    for rung, interval in enumerate(REVISION_INTERVALS_DAYS[1:], start=1):
        card = store.review("ananya", paper.id, "q1", correct=True, on=day)
        assert card.rung == rung
        assert card.due_on == (day + timedelta(days=interval)).isoformat()

    # The ladder has a top; it does not run off the end.
    top = store.review("ananya", paper.id, "q1", correct=True, on=day)
    assert top.rung == len(REVISION_INTERVALS_DAYS) - 1

    lapsed = store.review("ananya", paper.id, "q1", correct=False, on=day)
    assert lapsed.rung == 0 and lapsed.lapses == 1
    assert lapsed.due_on == (day + timedelta(days=REVISION_INTERVALS_DAYS[0])).isoformat()


def test_rescheduling_does_not_reset_progress(store):
    paper = make_paper()
    store.add_to_library("ananya", paper, walkthrough=WALKTHROUGH)
    day = date(2026, 12, 4)
    store.schedule_cards("ananya", paper.id, [{"id": "q1", "prompt": "?"}], start=day)
    store.review("ananya", paper.id, "q1", correct=True, on=day)
    again = store.schedule_cards("ananya", paper.id, [{"id": "q1", "prompt": "?"}], start=day)
    assert again[0].rung == 1


def test_due_cards_lead_with_what_keeps_slipping(store):
    paper = make_paper()
    store.add_to_library("ananya", paper, walkthrough=WALKTHROUGH)
    day = date(2026, 12, 4)
    store.schedule_cards(
        "ananya", paper.id, [{"id": "q1", "prompt": "a"}, {"id": "q2", "prompt": "b"}], start=day
    )
    store.review("ananya", paper.id, "q2", correct=False, on=day)
    store.review("ananya", paper.id, "q2", correct=False, on=day)
    due = store.due_cards("ananya", on=day + timedelta(days=30))
    assert [c.card_id for c in due] == ["q2", "q1"]
    assert due[0].lapses == 2


def test_papers_to_revise_only_lists_finished_papers(store):
    paper = make_paper()
    other = make_paper(paper_id="PMC7754708")
    day = date(2026, 12, 4)
    for p in (paper, other):
        store.add_to_library("ananya", p, walkthrough=WALKTHROUGH)
        store.schedule_cards("ananya", p.id, [{"id": "q1", "prompt": "?"}], start=day)
    store.mark_finished("ananya", paper.id)
    later = day + timedelta(days=30)
    assert store.papers_to_revise("ananya", on=later) == [paper.id]
    assert store.papers_to_revise("ananya", on=day) == []


def test_revision_reports_which_cards_are_due(store):
    paper = make_paper()
    store.add_to_library("ananya", paper, walkthrough=WALKTHROUGH)
    day = date(2026, 12, 4)
    store.schedule_cards(
        "ananya", paper.id, [{"id": "q1", "prompt": "a"}, {"id": "q2", "prompt": "b"}], start=day
    )
    store.review("ananya", paper.id, "q1", correct=True, on=day)  # pushed out 3 days
    rev = store.revision("ananya", paper.id, on=day + timedelta(days=1))
    assert len(rev.cards) == 2
    assert [c.card_id for c in rev.due_cards] == ["q2"]


def test_next_interval_clamps_at_both_ends():
    assert next_interval(-5) == REVISION_INTERVALS_DAYS[0]
    assert next_interval(0) == REVISION_INTERVALS_DAYS[0]
    assert next_interval(999) == REVISION_INTERVALS_DAYS[-1]


def test_reviewing_an_unknown_card_raises(store):
    with pytest.raises(KeyError):
        store.review("ananya", "PMC000", "q1", correct=True)
