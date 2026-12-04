"""Tests for the two analysis passes.

The constraints under test are the measured failures, not the happy path:

  - a panel is never read from its image alone
  - numbers read off a plot are marked approximate, and a P value or an n
    read off a plot is withdrawn entirely
  - the reading says what n counts, and flags it when n is below the animal
  - panel references the model invents are dropped, and panels no claim
    mentions are reported as coverage holes
  - the output survives verify.verify()

A fake client with canned responses stands in for the model. No network.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.analysis import (  # noqa: E402
    _TASK_HARD_PANEL,
    _TASK_PANEL_READ,
    ANALYSIS_SYSTEM,
    ARGUMENT_MAP_PROMPT,
    PANEL_READING_PROMPT,
    ArgumentMap,
    Claim,
    Field,
    PanelReading,
    _normalise_ref,
    map_argument,
    not_stated,
    panel_refs_in_plan,
    read_panel,
    read_panels,
    verify_reading,
)
from reteach.model import (  # noqa: E402
    Figure,
    Panel,
    Paper,
    RightsTier,
    Section,
    SectionKind,
    Span,
)
from reteach.pipeline import FigureTask, PanelTask, WalkthroughPlan  # noqa: E402
from reteach.verify import Evidence  # noqa: E402


# --- the fake client ---------------------------------------------------------


class FakeClient:
    """Returns canned responses and records what it was asked.

    Matches llm.ModelClient's signature, including the keyword-only ``schema``
    and ``task``, so the tests exercise the call analysis.py really makes.

    ``responses`` may hold parsed objects or raw strings; ``read_panel`` and
    ``map_argument`` must cope with both, since a model asked for JSON can
    still return a code fence.
    """

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def complete(self, prompt, *, task=None, images=None, system=None, **kw):
        self.calls.append(
            {"prompt": prompt, "images": images, "system": system, "task": task}
        )
        return self.responses.pop(0) if self.responses else ""

    def complete_json(self, prompt, *, schema=None, task=None, images=None,
                      system=None, **kw):
        self.calls.append(
            {
                "prompt": prompt,
                "images": images,
                "system": system,
                "task": task,
                "schema": schema,
            }
        )
        if not self.responses:
            return {}
        return self.responses.pop(0)

    @property
    def last_prompt(self):
        return self.calls[-1]["prompt"]


class NarrowClient:
    """A client that knows nothing of schemas or tasks.

    analysis.py must still work with one, so that a test double, or a future
    simpler client, does not have to implement llm.py's whole surface.
    """

    def __init__(self, response):
        self.response = response
        self.calls = 0

    def complete_json(self, prompt, images=None, system=None):
        self.calls += 1
        return self.response


# --- fixtures ----------------------------------------------------------------


def make_paper() -> Paper:
    """A small stand-in for the vocalisation gold standard."""
    paper = Paper(
        id="PMC10689238",
        title="A brainstem circuit for phonation and volume control in mice",
        licence="cc-by",
        rights_tier=RightsTier.A_OPEN,
    )
    paper.sections.append(
        Section(
            kind=SectionKind.ABSTRACT,
            title="Abstract",
            spans=[
                Span(
                    id="abs1",
                    text=(
                        "About 160 Nts neurons in RAm are necessary and sufficient "
                        "for vocalisation in male mice."
                    ),
                    section=SectionKind.ABSTRACT,
                )
            ],
        )
    )
    # Long enough to clear pipeline._SOURCE_FLOORS, so that a test asserting a
    # reading passes verification is testing the reading, not the fixture.
    padding = (
        " Calls were recorded for 5 min with an oestrus female present and "
        "detected automatically, then checked by a blinded experimenter. "
    ) * 6
    paper.sections.append(
        Section(
            kind=SectionKind.RESULTS,
            title="Results",
            spans=[
                Span(
                    id="r1",
                    text=(
                        "Ablation of RAm Nts neurons abolished social calls in male "
                        "mice (n = 7 per group, P = 0.0014; Fig. 2c,d)." + padding
                    ),
                    section=SectionKind.RESULTS,
                ),
                Span(
                    id="r2",
                    text=(
                        "Social interaction time was unchanged in male mice "
                        "(n = 7 per group; Fig. 2e)." + padding
                    ),
                    section=SectionKind.RESULTS,
                ),
            ],
        )
    )
    paper.sections.append(
        Section(
            kind=SectionKind.METHODS,
            title="Methods",
            spans=[
                Span(
                    id="m1",
                    text=(
                        "Adult male Nts-Cre mice, 6-8 weeks old, received 500-700 nl "
                        "of AAV8 per side. Mice were randomised to ablation or control."
                    ),
                    section=SectionKind.METHODS,
                )
            ],
        )
    )
    figure = Figure(
        label="Fig. 2",
        caption_spans=[
            Span(
                id="f2c",
                text="c, Syllables produced before and after ablation. n = 7 mice per group, P = 0.018.",
                section=SectionKind.OTHER,
                figure_label="Fig. 2",
            ),
            Span(
                id="f2e",
                text="e, Social interaction time. n = 7 mice per group, not significant.",
                section=SectionKind.OTHER,
                figure_label="Fig. 2",
            ),
        ],
        panels=[
            Panel(label="c", caption_span_ids=["f2c"]),
            Panel(label="e", caption_span_ids=["f2e"]),
        ],
        image_path="fig2.jpg",
    )
    paper.figures.append(figure)
    return paper


def make_plan(paper: Paper | None = None) -> WalkthroughPlan:
    paper = paper or make_paper()
    plan = WalkthroughPlan(paper=paper)
    task = FigureTask(figure=paper.figures[0])
    results_spans = [
        s for section in paper.sections_of(SectionKind.RESULTS) for s in section.spans
    ]
    for panel in paper.figures[0].panels:
        fragment = paper.spans()[panel.caption_span_ids[0]].text
        task.panels.append(
            PanelTask(
                figure_label="Fig. 2",
                panel_label=panel.label,
                caption_fragment=fragment,
                shared_caption="Fig. 2 | Ablation of RAm Nts neurons.",
                body_sentences=[
                    s.text
                    for s in results_spans
                    if f"Fig. 2{panel.label}" in s.text or f",{panel.label};" in s.text
                ],
                methods_excerpt=paper.section_text(SectionKind.METHODS),
                span_ids=list(panel.caption_span_ids),
                image_path="fig2.jpg",
                located=True,
            )
        )
    plan.figures.append(task)
    plan.citable_sources = [SectionKind.RESULTS, SectionKind.METHODS]
    return plan


def panel_json(**overrides) -> dict:
    """A well-formed panel reading, overridable field by field."""
    base = {
        "shows": {
            "value": "Syllables produced by each mouse before and after ablation",
            "evidence": "caption",
            "span_ids": ["f2c"],
        },
        "variable": {
            "value": "number of syllables produced",
            "evidence": "caption",
            "span_ids": ["f2c"],
        },
        "axes": {
            "value": "x: Pre and Post; y: syllable count; one line per mouse",
            "evidence": "image",
            "approximate": False,
        },
        "conditions": [
            {"value": "GFP control", "evidence": "caption", "span_ids": ["f2c"]},
            {"value": "Casp3 ablation", "evidence": "caption", "span_ids": ["f2c"]},
        ],
        "n": {"value": "n = 7 per group", "evidence": "caption", "span_ids": ["f2c"]},
        "n_counts": {"value": "mice", "evidence": "caption", "span_ids": ["f2c"]},
        "statistical_test": {
            "value": "paired two-tailed t-test, P = 0.018",
            "evidence": "caption",
            "span_ids": ["f2c"],
        },
        "direction": {
            "value": "every ablated mouse fell to near zero in male mice, n = 7",
            "evidence": "body",
            "span_ids": ["r1"],
        },
        "values": [],
        "caveats": [
            {
                "value": "Panel d is the same data as the Post points here, redrawn",
                "evidence": "assessment",
            }
        ],
        "confidence": "high",
        "confidence_reason": "caption states the comparison and the P value",
    }
    base.update(overrides)
    return base


# --- prompts -----------------------------------------------------------------


class TestPrompts:
    """The prompts are the product; the constraints must be in them."""

    def test_system_prompt_forbids_assuming(self):
        assert "NEVER ASSUME" in ANALYSIS_SYSTEM
        assert "does not state" in ANALYSIS_SYSTEM or "does not say" in ANALYSIS_SYSTEM

    def test_system_prompt_requires_a_source_per_statement(self):
        for label in ("caption", "body", "methods", "image", "background", "assessment"):
            assert label in ANALYSIS_SYSTEM

    def test_system_prompt_bans_numbers_from_pictures(self):
        assert "NUMBERS COME FROM TEXT" in ANALYSIS_SYSTEM
        assert "approximate" in ANALYSIS_SYSTEM

    def test_system_prompt_keeps_scope(self):
        assert "SCOPE SURVIVES" in ANALYSIS_SYSTEM

    def test_argument_prompt_asks_for_claims_not_figures(self):
        assert "one step per CLAIM" in ARGUMENT_MAP_PROMPT
        assert "46 panels" in ARGUMENT_MAP_PROMPT

    def test_argument_prompt_demands_full_coverage(self):
        assert "EVERY PANEL IN THE LIST MUST APPEAR UNDER EXACTLY ONE CLAIM" in ARGUMENT_MAP_PROMPT

    def test_argument_prompt_forbids_invented_refs(self):
        assert "USE ONLY PANEL REFERENCES FROM THE LIST" in ARGUMENT_MAP_PROMPT

    def test_panel_prompt_puts_text_before_image(self):
        assert "READ THE TEXT FIRST, THEN LOOK AT THE IMAGE" in PANEL_READING_PROMPT
        assert "8% and 57%" in PANEL_READING_PROMPT

    def test_panel_prompt_demands_what_n_counts(self):
        assert "WHAT ONE UNIT OF n IS" in PANEL_READING_PROMPT
        assert "21 sessions from 7 mice" in PANEL_READING_PROMPT

    def test_panel_prompt_requires_only_in_image_facts(self):
        assert "ONLY in the image" in PANEL_READING_PROMPT
        assert "Nts-Cre male" in PANEL_READING_PROMPT


# --- the argument map --------------------------------------------------------


class TestArgumentMap:
    def test_builds_claims_with_panels(self):
        client = FakeClient(
            {
                "central_claim": "RAm Nts neurons are necessary and sufficient for vocalisation",
                "central_claim_evidence": "body",
                "central_claim_span_ids": ["abs1"],
                "claims": [
                    {
                        "id": "c1",
                        "statement": "Removing them abolishes vocalisation, and nothing else",
                        "question": "Are these neurons necessary?",
                        "kind": "necessity",
                        "panel_refs": ["Fig. 2c", "Fig. 2e"],
                        "supporting_span_ids": ["r1", "r2"],
                        "depends_on": [],
                        "supplements_needed": ["Extended Data Fig. 3"],
                    }
                ],
            }
        )
        amap = map_argument(make_plan(), client)
        assert amap.step_count == 1
        assert amap.claims[0].kind == "necessity"
        assert amap.claims[0].panel_count == 2
        assert amap.claims[0].supplements_needed == ["Extended Data Fig. 3"]
        assert amap.central_claim_span_ids == ["abs1"]

    def test_every_panel_covered_means_no_orphans(self):
        client = FakeClient(
            {"claims": [{"id": "c1", "statement": "x", "panel_refs": ["Fig. 2c", "Fig. 2e"]}]}
        )
        amap = map_argument(make_plan(), client)
        assert amap.covers_every_panel
        assert amap.orphan_panels == []

    def test_uncovered_panel_is_reported_not_hidden(self):
        """A panel no claim mentions is a hole in the coverage map."""
        client = FakeClient(
            {"claims": [{"id": "c1", "statement": "x", "panel_refs": ["Fig. 2c"]}]}
        )
        amap = map_argument(make_plan(), client)
        assert not amap.covers_every_panel
        assert amap.orphan_panels == ["Fig. 2e"]

    def test_invented_panel_reference_is_dropped(self):
        """The model may not cite a panel the reader cannot find."""
        client = FakeClient(
            {
                "claims": [
                    {"id": "c1", "statement": "x", "panel_refs": ["Fig. 2c", "Fig. 2i"]}
                ]
            }
        )
        amap = map_argument(make_plan(), client)
        assert amap.unknown_panel_refs == ["Fig. 2i"]
        assert amap.claims[0].panel_refs == ["Fig. 2c"]

    def test_panel_claimed_twice_is_kept_once(self):
        """Double-counted evidence is the failure the gold standard named."""
        client = FakeClient(
            {
                "claims": [
                    {"id": "c1", "statement": "x", "panel_refs": ["Fig. 2c"]},
                    {"id": "c2", "statement": "y", "panel_refs": ["Fig. 2c", "Fig. 2e"]},
                ]
            }
        )
        amap = map_argument(make_plan(), client)
        assert amap.claims[0].panel_refs == ["Fig. 2c"]
        assert amap.claims[1].panel_refs == ["Fig. 2e"]
        assert any("more than one step" in n for n in amap.notes)

    def test_reference_spelling_does_not_matter(self):
        client = FakeClient(
            {"claims": [{"id": "c1", "statement": "x", "panel_refs": ["figure 2C", "fig 2 e"]}]}
        )
        amap = map_argument(make_plan(), client)
        assert amap.covers_every_panel
        # Normalised back to the plan's own spelling.
        assert amap.claims[0].panel_refs == ["Fig. 2c", "Fig. 2e"]

    def test_claim_lookup_by_panel(self):
        client = FakeClient(
            {"claims": [{"id": "c1", "statement": "Necessity", "panel_refs": ["Fig. 2c"]}]}
        )
        amap = map_argument(make_plan(), client)
        assert amap.claim_for("Figure 2C").statement == "Necessity"
        assert amap.claim_for("Fig. 2e") is None

    def test_json_as_a_string_is_parsed(self):
        client = FakeClient(
            "```json\n" + json.dumps({"claims": [{"id": "c1", "statement": "x", "panel_refs": []}]}) + "\n```"
        )
        amap = map_argument(make_plan(), client)
        assert amap.step_count == 1

    def test_unusable_response_leaves_everything_uncovered(self):
        """A broken response must not look like a successful empty paper."""
        client = FakeClient("not json at all")
        amap = map_argument(make_plan(), client)
        assert amap.orphan_panels == ["Fig. 2c", "Fig. 2e"]
        assert amap.notes

    def test_prompt_carries_the_span_ids_and_panels(self):
        client = FakeClient({"claims": []})
        map_argument(make_plan(), client)
        prompt = client.last_prompt
        assert "[r1]" in prompt
        assert "- Fig. 2c:" in prompt

    def test_missing_results_is_stated_in_the_prompt(self):
        paper = make_paper()
        paper.sections = [s for s in paper.sections if s.kind is not SectionKind.RESULTS]
        client = FakeClient({"claims": []})
        map_argument(make_plan(paper), client)
        assert "RESULTS: NOT AVAILABLE" in client.last_prompt

    def test_panel_refs_in_plan(self):
        assert panel_refs_in_plan(make_plan()) == ["Fig. 2c", "Fig. 2e"]

    def test_normalise_ref(self):
        assert _normalise_ref("Fig. 2c") == _normalise_ref("Figure 2C") == "2c"


# --- panel reading -----------------------------------------------------------


class TestPanelReading:
    def test_reads_every_field(self):
        plan = make_plan()
        client = FakeClient(panel_json())
        reading = read_panel(plan.figures[0].panels[0], client)
        assert not reading.refused
        assert reading.n.value == "n = 7 per group"
        assert reading.n_counts.value == "mice"
        assert reading.confidence == "high"
        assert reading.missing_fields() == []
        assert reading.grounded

    def test_refuses_a_panel_with_no_text(self):
        """A panel is NEVER read from its image alone."""
        task = PanelTask(
            figure_label="Fig. 2",
            panel_label="c",
            caption_fragment="",
            body_sentences=[],
            image_path="fig2.jpg",
        )
        client = FakeClient(panel_json())
        reading = read_panel(task, client)
        assert reading.refused
        assert "image alone" in reading.refusal_reason
        assert client.calls == []  # the model was never asked

    def test_image_is_passed_only_when_wanted(self, tmp_path):
        image = tmp_path / "fig2.png"
        image.write_bytes(b"\x89PNG\r\n\x1a\n")
        plan = make_plan()
        task = plan.figures[0].panels[0]
        task.image_path = str(image)

        client = FakeClient(panel_json(), panel_json())
        read_panel(task, client)
        assert client.calls[-1]["images"] and len(client.calls[-1]["images"]) == 1

        read_panel(task, client, use_image=False)
        assert client.calls[-1]["images"] is None

    def test_an_unreadable_image_degrades_to_text_only(self):
        """A missing file must not stop the run; it drops to the safe mode."""
        plan = make_plan()
        task = plan.figures[0].panels[0]
        task.image_path = "does/not/exist.png"
        client = FakeClient(panel_json())
        reading = read_panel(task, client)
        assert not reading.refused
        assert client.calls[-1]["images"] is None

    def test_the_right_task_is_requested(self, tmp_path):
        """An unlocated panel is the hard case and goes to the strong tier."""
        image = tmp_path / "fig2.png"
        image.write_bytes(b"\x89PNG\r\n\x1a\n")
        plan = make_plan()
        task = plan.figures[0].panels[0]
        task.image_path = str(image)

        client = FakeClient(panel_json(), panel_json())
        read_panel(task, client)
        assert client.calls[-1]["task"] == _TASK_PANEL_READ

        task.located = False
        read_panel(task, client)
        assert client.calls[-1]["task"] == _TASK_HARD_PANEL

    def test_a_schema_is_sent(self):
        plan = make_plan()
        client = FakeClient(panel_json())
        read_panel(plan.figures[0].panels[0], client)
        schema = client.calls[-1]["schema"]
        assert "n_counts" in schema["required"]

    def test_a_client_without_schema_or_task_still_works(self):
        reading = read_panel(
            make_plan().figures[0].panels[0], NarrowClient(panel_json())
        )
        assert not reading.refused
        assert reading.n_counts.value == "mice"

    def test_prompt_says_the_panel_could_not_be_located(self):
        plan = make_plan()
        task = plan.figures[0].panels[0]
        task.located = False
        client = FakeClient(panel_json())
        read_panel(task, client)
        assert "could not locate panel c" in client.last_prompt

    def test_prompt_warns_when_the_body_never_cites_the_panel(self):
        task = PanelTask(
            figure_label="Fig. 2",
            panel_label="b",
            caption_fragment="b, Timeline.",
            body_sentences=[],
        )
        client = FakeClient(panel_json())
        read_panel(task, client)
        assert "none found" in client.last_prompt
        assert "Lower your confidence" in client.last_prompt

    def test_prompt_forbids_describing_methods_from_memory(self):
        task = PanelTask(
            figure_label="Fig. 2",
            panel_label="b",
            caption_fragment="b, Timeline.",
            methods_excerpt="",
        )
        client = FakeClient(panel_json())
        read_panel(task, client)
        assert "Do not describe the technique from general knowledge" in client.last_prompt

    def test_missing_field_becomes_not_stated_not_empty(self):
        """Silence is reported, never rendered as a blank."""
        data = panel_json()
        del data["statistical_test"]
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert reading.statistical_test.missing
        assert "not stated in the paper" in reading.statistical_test.value
        assert "statistical_test" in reading.missing_fields()

    def test_paper_sourced_field_defaults_to_the_panels_own_spans(self):
        """A field with no span cited would be dropped by the verifier."""
        data = panel_json(shows={"value": "A paired plot", "evidence": "caption"})
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert reading.shows.span_ids == ["f2c"]

    def test_bad_json_does_not_raise(self):
        client = FakeClient("<<garbage>>")
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert reading.refused


class TestNumbersFromImages:
    def test_image_number_is_marked_approximate_and_tilded(self):
        data = panel_json(
            values=[{"value": "620 syllables in the control group", "evidence": "image"}]
        )
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        value = reading.values[0]
        assert value.approximate
        assert value.value.startswith("~")

    def test_image_field_without_numbers_is_left_alone(self):
        data = panel_json(
            axes={"value": "no colour bar on this panel", "evidence": "image"}
        )
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert not reading.axes.approximate
        assert reading.axes.value == "no colour bar on this panel"

    def test_a_p_value_read_off_a_picture_is_withdrawn(self):
        """A P value is always written down; one taken off a plot is a guess."""
        data = panel_json(
            statistical_test={"value": "t-test, P = 0.018", "evidence": "image"}
        )
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert "withdrawn" in reading.statistical_test.value
        assert reading.statistical_test.missing

    def test_an_n_read_off_a_picture_is_withdrawn(self):
        data = panel_json(n={"value": "n = 7 points counted", "evidence": "image"})
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert "withdrawn" in reading.n.value
        assert reading.n.missing

    def test_image_only_fields_are_listed(self):
        data = panel_json(
            axes={"value": "genotype Nts-Cre male printed on the schematic", "evidence": "image"}
        )
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert reading.image_only_fields == ["axes"]


class TestWhatNCounts:
    def test_animals_are_independent_samples(self):
        client = FakeClient(panel_json())
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert reading.pseudoreplication_risk is None

    @pytest.mark.parametrize("unit", ["cells", "sessions", "trials", "fields of view", "neurons"])
    def test_subsample_units_raise_pseudoreplication(self, unit):
        data = panel_json(
            n={"value": "n = 21", "evidence": "caption", "span_ids": ["f2c"]},
            n_counts={"value": unit, "evidence": "caption", "span_ids": ["f2c"]},
        )
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        risk = reading.pseudoreplication_risk
        assert risk and "below the" in risk

    def test_sessions_from_mice_is_still_flagged(self):
        """21 sessions from 7 mice: the gold standard's own n-hierarchy case."""
        data = panel_json(
            n={"value": "n = 21", "evidence": "caption", "span_ids": ["f2c"]},
            n_counts={
                "value": "21 sessions from 7 mice; the test treats sessions as independent",
                "evidence": "caption",
                "span_ids": ["f2c"],
            },
        )
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert reading.pseudoreplication_risk is not None

    def test_n_without_a_unit_is_filled_in_as_not_stated(self):
        data = panel_json()
        del data["n_counts"]
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert reading.n_counts.missing
        assert "never says what one unit of n is" in reading.n_counts.value
        assert "cannot be checked" in reading.pseudoreplication_risk

    def test_unknown_unit_is_not_falsely_cleared(self):
        data = panel_json(n_counts={"value": "samples", "evidence": "caption", "span_ids": ["f2c"]})
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert reading.pseudoreplication_risk is None  # not a known subsample unit


# --- the verifier gate -------------------------------------------------------


class TestVerifierGate:
    def test_a_good_reading_passes_verify(self):
        plan = make_plan()
        client = FakeClient(panel_json())
        reading = read_panel(plan.figures[0].panels[0], client)
        result = verify_reading(reading, plan.paper, claimed_sources=[SectionKind.RESULTS])
        assert result.ok, result.verification.summary()
        assert result.verification.kept

    def test_an_invented_number_is_dropped(self):
        """A number nobody wrote down is the most damaging thing we can show."""
        plan = make_plan()
        data = panel_json(
            direction={
                "value": "calling fell by 97% in male mice, n = 7",
                "evidence": "body",
                "span_ids": ["r1"],
            }
        )
        client = FakeClient(data)
        reading = read_panel(plan.figures[0].panels[0], client)
        result = verify_reading(reading, plan.paper)
        assert not result.ok
        assert any("97" in f.problem for f in result.verification.dropped)

    def test_a_number_from_the_wrong_span_is_dropped(self):
        """"5 min" is in the body, but this field cites only the caption."""
        plan = make_plan()
        data = panel_json(
            variable={
                "value": "number of syllables in a 5 min trial",
                "evidence": "caption",
                "span_ids": ["f2c"],
            }
        )
        client = FakeClient(data)
        reading = read_panel(plan.figures[0].panels[0], client)
        result = verify_reading(reading, plan.paper)
        assert not result.ok

    def test_a_cited_span_that_does_not_exist_is_dropped(self):
        plan = make_plan()
        data = panel_json(
            shows={"value": "Something", "evidence": "caption", "span_ids": ["nope"]}
        )
        client = FakeClient(data)
        reading = read_panel(plan.figures[0].panels[0], client)
        result = verify_reading(reading, plan.paper)
        assert not result.ok

    def test_an_image_value_marked_approximate_is_not_hedged_again(self):
        """verify() hedges unmarked image numbers; ours are already marked."""
        plan = make_plan()
        data = panel_json(
            values=[{"value": "620 syllables", "evidence": "image"}]
        )
        client = FakeClient(data)
        reading = read_panel(plan.figures[0].panels[0], client)
        result = verify_reading(reading, plan.paper)
        assert not any(
            "marked approximate" in f.problem for f in result.verification.findings
        )

    def test_claiming_methods_we_do_not_hold_is_caught(self):
        """The gold standards claimed Methods while holding 792 characters."""
        plan = make_plan()
        client = FakeClient(panel_json())
        reading = read_panel(plan.figures[0].panels[0], client)
        result = verify_reading(reading, plan.paper, claimed_sources=[SectionKind.METHODS])
        assert not result.ok

    def test_statements_cover_lists_as_well_as_fields(self):
        plan = make_plan()
        client = FakeClient(panel_json())
        reading = read_panel(plan.figures[0].panels[0], client)
        texts = [s.text for s in reading.statements()]
        assert "GFP control" in texts
        assert any("same data as the Post points" in t for t in texts)


# --- small pieces ------------------------------------------------------------


class TestFieldAndHelpers:
    def test_not_stated_is_not_stated(self):
        f = not_stated("no test reported")
        assert not f.stated
        assert "no test reported" in f.value

    def test_field_becomes_a_statement(self):
        f = Field(value="n = 7 mice", evidence=Evidence.CAPTION, span_ids=["f2c"])
        statement = f.as_statement()
        assert statement.span_ids == ["f2c"]
        assert statement.evidence is Evidence.CAPTION

    def test_refused_reading_summarises_honestly(self):
        reading = PanelReading(figure_label="Fig. 2", panel_label="c", refused=True,
                               refusal_reason="no text")
        assert "not read" in reading.summary()

    def test_reading_summary_shows_the_risk(self):
        data = panel_json(
            n_counts={"value": "cells", "evidence": "caption", "span_ids": ["f2c"]}
        )
        client = FakeClient(data)
        reading = read_panel(make_plan().figures[0].panels[0], client)
        assert "⚠" in reading.summary()

    def test_read_panels_walks_the_whole_plan(self):
        plan = make_plan()
        client = FakeClient(panel_json(), panel_json())
        readings = read_panels(plan, client)
        assert [r.panel_label for r in readings] == ["c", "e"]

    def test_argument_map_summary_names_holes(self):
        amap = ArgumentMap(
            paper_id="x",
            claims=[Claim(id="c1", statement="A claim", panel_refs=["Fig. 2c"])],
            orphan_panels=["Fig. 2e"],
        )
        assert "UNCOVERED: Fig. 2e" in amap.summary()
