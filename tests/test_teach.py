"""Tests for the teaching pass.

The tests that matter are not "does it produce Markdown". They are the eight
rules three readers produced by sitting comprehension exams on the hand-written
gold standards (goldstandard/reviews/README.md). Each rule is tested twice:
that a compliant step passes, and that the specific failure the readers found
is caught.

No network: the client is a fake that returns a canned JSON answer, and it also
records what it was asked, so the prompt-side half of each rule is testable
too.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.teach import (  # noqa: E402
    ALWAYS_DEFINE,
    PRESETS,
    RULES_PROMPT,
    SUPPLEMENT_STATUS,
    Callout,
    Caveat,
    Claim,
    PanelReading,
    PaperAnalysis,
    ReaderProfile,
    Step,
    Term,
    build_step_prompt,
    check_step,
    circled,
    from_analysis,
    render_provenance_table,
    render_step,
    render_walkthrough,
    supplement_status,
    system_prompt,
    teach,
    teaches_how_to_look,
    undefined_terms,
    write_step,
    write_walkthrough,
)
from reteach.verify import Evidence, Statement  # noqa: E402


# --- the fake client ---------------------------------------------------------

class FakeClient:
    """Returns a canned answer and remembers every prompt it was given."""

    def __init__(self, answer=None, answers=None):
        self.answer = answer if answer is not None else dict(GOOD_ANSWER)
        self.answers = list(answers) if answers else None
        self.calls: list[dict] = []

    def complete(self, prompt, *, system="", max_tokens=2000, temperature=0.0):
        self.calls.append({"prompt": prompt, "system": system})
        if self.answers:
            value = self.answers.pop(0)
        else:
            value = self.answer
        return value if isinstance(value, str) else json.dumps(value)

    @property
    def last_prompt(self) -> str:
        return self.calls[-1]["prompt"]

    @property
    def last_system(self) -> str:
        return self.calls[-1]["system"]


GOOD_ANSWER = {
    "why_it_follows": "Step 2 showed the neurons switch on during calling; "
    "switching on is not the same as being required.",
    "design": "Kill the Nts neurons in RAm, then test whether the mouse still "
    "calls to a female.",
    "need_to_know": [
        {
            "term": "SEM",
            "definition": "The standard error of the mean: how far the average "
            "of this sample is likely to sit from the true average.",
        }
    ],
    "callouts": [
        {"panel": "c", "instruction": "Read the lines, not the dots: each line is one mouse, measured twice."},
        {"panel": "e", "instruction": "Compare the two groups' slopes; ignore the absolute heights."},
    ],
    "panel_prose": [
        {"panel": "c", "text": "Every ablated line falls to near zero."},
        {"panel": "e", "text": "Social interaction time is unchanged in both groups."},
    ],
    "shows": ["Removing the neurons abolishes social calls in male mice, n = 7 per group."],
    "questions_for_reader": [
        "What would you want to see before believing the ablation was specific?",
        "What could explain 'no calls' other than 'the command neurons are gone'?",
    ],
    "one_sentence": "These neurons are necessary for calling.",
    "next_hook": "Necessity is half an argument; step 4 asks the other half.",
}


# --- fixtures ----------------------------------------------------------------

def reading(label, *, carries=False, **kwargs):
    return PanelReading(
        figure_label="Fig. 2",
        panel_label=label,
        what_it_shows=kwargs.pop("what_it_shows", f"panel {label}"),
        how_to_read_it=kwargs.pop("how_to_read_it", ""),
        carries_argument=carries,
        span_ids=kwargs.pop("span_ids", ["cap-1"]),
        **kwargs,
    )


def claim(**kwargs):
    base = dict(
        id="step3",
        question="If you remove these neurons, does the mouse stop vocalising?",
        claim="Removing RAm Nts neurons abolishes vocalisation in male mice, n = 7.",
        design="Ablate, then re-test at 28 days.",
        panels=["c", "e"],
        statistics="Paired t-tests within groups; a group comparison between.",
        n_description="n = 7 mice per group; n counts animals.",
        span_ids=["body-1"],
        figure_label="Fig. 2",
        caveats=[
            Caveat(
                text="Permanent removal over 28 days cannot separate moment-to-moment "
                "command from circuit reorganisation.",
                verdict="flaw",
                reasoning="Step 4's optogenetics does not resolve it either.",
            )
        ],
        terms=[Term(term="SEM", definition="The standard error of the mean.")],
        supplements=[],
        one_sentence="These neurons are necessary for calling.",
    )
    base.update(kwargs)
    return Claim(**base)


def readings_for(claim_obj, carrying=("c",)):
    return [reading(p, carries=p in carrying) for p in claim_obj.panels]


def written_step(client=None, claim_obj=None, carrying=("c",), profile=None, **kwargs):
    claim_obj = claim_obj or claim()
    return write_step(
        claim_obj,
        readings_for(claim_obj, carrying),
        None,
        client or FakeClient(),
        profile or PRESETS["phd"],
        number=3,
        total=7,
        step_titles=[(i, f"question {i}") for i in range(1, 8)],
        **kwargs,
    )


# --- ReaderProfile -----------------------------------------------------------

def test_profile_rejects_an_unknown_level():
    with pytest.raises(ValueError):
        ReaderProfile(level="postdoc-ish")


def test_profile_cache_key_differs_per_render_and_matches_itself():
    a = ReaderProfile(level="phd", analogies=True)
    b = ReaderProfile(level="phd", analogies=False)
    assert a.cache_key() != b.cache_key()
    assert a.cache_key() == ReaderProfile(level="phd", analogies=True).cache_key()


def test_profile_shapes_the_system_prompt_but_never_the_rules():
    under = system_prompt(PRESETS["undergraduate"])
    expert = system_prompt(PRESETS["expert"])
    assert "first papers" in under
    assert "Do not explain standard methods" in expert
    assert "No analogies" in expert
    # The rules are measurements and must be identical for every reader.
    assert RULES_PROMPT in under and RULES_PROMPT in expert


def test_second_language_profile_asks_for_no_idiom():
    profile = ReaderProfile(level="phd", first_language="Hindi")
    assert profile.second_language
    assert "idiom" in system_prompt(profile)


def test_known_terms_are_not_retaught():
    profile = ReaderProfile(level="expert", known_terms=frozenset({"sem"}))
    assert profile.knows("SEM")
    step = written_step(profile=profile)
    assert [t.term for t in step.need_to_know] == []


def test_teaching_never_re_reads_the_paper():
    """The expensive pass runs once; a profile change must not reach a Paper."""
    from reteach.model import Paper

    with pytest.raises(TypeError):
        write_step(claim(), [], Paper(id="x"), FakeClient(), PRESETS["phd"])


# --- rule 1: callouts teach how to look --------------------------------------

@pytest.mark.parametrize(
    "text",
    [
        "Read the lines, not the dots.",
        "Each line is one mouse, measured twice.",
        "Compare the right-hand group with the left; ignore the absolute heights.",
        "That band is empty — this is not a dead microphone.",
        "Follow one row from left to right before comparing rows.",
    ],
)
def test_callouts_that_teach_looking_pass(text):
    assert teaches_how_to_look(text)


@pytest.mark.parametrize(
    "text",
    [
        "R2 = 0.15",
        "P = 0.0014.",
        "620 syllables",
        "The control group had 7 mice.",  # true, but a caption
        "",
    ],
)
def test_callouts_that_are_captions_fail(text):
    assert not teaches_how_to_look(text)


def test_a_caption_callout_is_rejected_by_check_step():
    client = FakeClient(
        {**GOOD_ANSWER, "callouts": [{"panel": "c", "instruction": "R2 = 0.15"}]}
    )
    step = written_step(client)
    assert any("rule 1" in p for p in step.problems)
    assert not step.callouts[0].teaches_looking


def test_image_read_values_must_be_marked_approximate():
    claim_obj = claim()
    step = write_step(
        claim_obj,
        [reading("c", carries=True, read_from=Evidence.IMAGE, approximate=True)],
        None,
        FakeClient(
            {
                **GOOD_ANSWER,
                "callouts": [
                    {"panel": "c", "instruction": "Read the lines: each line falls to 620."}
                ],
            }
        ),
        PRESETS["phd"],
    )
    assert any("approximate" in p for p in step.problems)


def test_the_rule_reaches_the_prompt_too():
    client = FakeClient()
    written_step(client)
    assert "Read the lines, not the dots" in client.last_system
    assert "it still makes sense with the image deleted" in client.last_system


# --- rule 2: carrying panels named first -------------------------------------

def test_carrying_panels_come_from_the_analysis_not_the_model():
    client = FakeClient({**GOOD_ANSWER, "carrying_panels": ["e"]})
    step = written_step(client, carrying=("c",))
    assert step.carrying_panels == ["c"]
    assert step.supporting_panels == ["e"]


def test_carrying_panels_are_rendered_before_the_panel_walkthrough():
    markdown = render_step(written_step())
    carries_at = markdown.index("carries this step")
    figure_at = markdown.index("The figure, taught")
    assert carries_at < figure_at


def test_walking_panels_without_naming_the_carriers_is_caught():
    step = written_step(carrying=())
    assert any("rule 2" in p for p in step.problems)


def test_naming_a_carrier_never_walked_through_is_caught():
    step = Step(number=1, total=1, carrying_panels=["z"])
    step.panel_prose = [("c", "taught")]
    assert any("rule 2" in p and "z" in p for p in check_step(step, PRESETS["phd"]))


# --- rule 3: every caveat gets a verdict -------------------------------------

def test_a_caveat_without_a_verdict_is_caught():
    bad = claim(caveats=[Caveat(text="The sorting might be circular.", verdict="")])
    step = written_step(claim_obj=bad)
    assert any("rule 3" in p for p in step.problems)


def test_an_open_caveat_must_say_what_would_settle_it():
    unsettled = claim(caveats=[Caveat(text="Viral spread is unquantified.", verdict="open")])
    assert any("rule 3" in p for p in written_step(claim_obj=unsettled).problems)

    settled = claim(
        caveats=[
            Caveat(
                text="Viral spread is unquantified.",
                verdict="open",
                reasoning="Extended Data Fig. 3's spread quantification would settle it.",
            )
        ]
    )
    assert not any("rule 3" in p for p in written_step(claim_obj=settled).problems)


def test_the_verdict_is_rendered_with_the_caveat():
    not_a_flaw = claim(
        caveats=[
            Caveat(
                text="Panel d repeats panel c's data.",
                verdict="not_a_flaw",
                reasoning="This is a standard convention, used correctly here.",
            )
        ]
    )
    markdown = render_step(written_step(claim_obj=not_a_flaw))
    assert "**Verdict: not a flaw.**" in markdown
    assert "used correctly here" in markdown


# --- rule 4: define every term at first use ----------------------------------

def test_the_terms_readers_named_are_the_ones_checked():
    for term in ("SEM", "two-tailed", "overshoot", "epoch", "efficacy",
                 "excitatory", "cross-validated"):
        assert term in ALWAYS_DEFINE


def test_an_undefined_term_in_the_prose_is_caught():
    bad = claim(
        statistics="Values are mean ± SEM, two-tailed.",
        terms=[],
    )
    step = written_step(client=FakeClient({**GOOD_ANSWER, "need_to_know": []}),
                        claim_obj=bad)
    problem = next(p for p in step.problems if "rule 4" in p)
    assert "SEM" in problem and "two-tailed" in problem


def test_a_real_statistics_line_is_swept_for_undefined_terms():
    """The gold standard's own stats line uses two of the terms readers listed."""
    stats = claim(
        statistics="Paired two-tailed t-test for Pre versus Post, unpaired for the groups.",
        terms=[],
    )
    step = written_step(client=FakeClient({**GOOD_ANSWER, "need_to_know": []}), claim_obj=stats)
    problem = next(p for p in step.problems if "rule 4" in p)
    assert "two-tailed" in problem and "unpaired" in problem


def test_defining_the_term_clears_it():
    assert undefined_terms("mean ± SEM", ["SEM"], PRESETS["phd"]) == []


def test_a_term_taught_in_the_prerequisites_is_not_repeated_in_a_step():
    analysis = whole_analysis()
    analysis.prerequisites = [Term(term="SEM", definition="Standard error of the mean.")]
    walkthrough = write_walkthrough(None, analysis, FakeClient(), PRESETS["phd"])
    assert [t.term for t in walkthrough.steps[0].need_to_know] == []
    assert not any("rule 4" in p for p in walkthrough.all_problems())


# --- rule 5: ask a question before the caveats -------------------------------

def test_caveats_without_a_question_first_are_caught():
    client = FakeClient({**GOOD_ANSWER, "questions_for_reader": []})
    step = written_step(client)
    assert any("rule 5" in p for p in step.problems)


def test_the_questions_are_rendered_before_the_caveats():
    markdown = render_step(written_step())
    assert markdown.index("try answering these yourself") < markdown.index("the caveats")


# --- rule 6: our shortfalls are not the paper's limits -----------------------

def test_an_extraction_gap_is_split_out_of_the_caveats():
    mixed = claim(
        caveats=[
            Caveat(text="Male mice only.", verdict="flaw"),
            Caveat(
                text="We could not fetch Source Data Fig. 2.",
                verdict="flaw",
                is_extraction_gap=True,
            ),
        ]
    )
    step = written_step(claim_obj=mixed)
    assert [c.text for c in step.caveats] == ["Male mice only."]
    assert len(step.extraction_gaps) == 1
    assert not any("rule 6" in p for p in step.problems)


def test_an_extraction_gap_left_among_the_caveats_is_caught():
    step = Step(number=1, total=1)
    step.caveats = [Caveat(text="We could not fetch it.", verdict="flaw", is_extraction_gap=True)]
    step.questions_for_reader = ["What would settle this?"]
    assert any("rule 6" in p for p in check_step(step, PRESETS["phd"]))


def test_the_gap_is_rendered_in_a_footer_about_the_tool():
    mixed = claim(
        caveats=[
            Caveat(text="We could not fetch Source Data.", verdict="flaw", is_extraction_gap=True)
        ]
    )
    markdown = render_step(written_step(claim_obj=mixed))
    footer_at = markdown.index("our own extraction fell short")
    assert "not about the paper" in markdown
    assert footer_at > markdown.index("What this step shows")


# --- rule 7: hard ideas get room ---------------------------------------------

def test_a_hard_idea_in_three_dense_lines_is_caught():
    dense = claim(
        terms=[
            Term(
                term="Cre-dependent targeting",
                definition="A virus delivers a locked gene. Cre unlocks it. Only "
                "Nts neurons make Cre.",
                hard=True,
            )
        ]
    )
    step = written_step(claim_obj=dense)
    assert any("rule 7" in p for p in step.problems)


def test_five_sentences_and_an_example_satisfy_rule_seven():
    roomy = claim(
        terms=[
            Term(
                term="Cre-dependent targeting",
                definition="One. Two. Three. Four. Five sentences here.",
                hard=True,
                example="Only Nts neurons carry the scissors, so only they unlock it.",
            )
        ]
    )
    assert not any("rule 7" in p for p in written_step(claim_obj=roomy).problems)


def test_a_box_reader_gets_a_box_instead_of_five_sentences():
    profile = ReaderProfile(level="undergraduate", prefers_boxes=True)
    boxed = claim(
        terms=[
            Term(
                term="Caspase ablation",
                definition="It triggers the cell's own self-destruct programme.",
                hard=True,
                example="It takes weeks, which is why the retest is 28 days later.",
            )
        ]
    )
    step = written_step(claim_obj=boxed, profile=profile)
    assert not any("rule 7" in p for p in step.problems)
    markdown = render_step(step)
    assert "<details>" in markdown and "safe to skip" in markdown


# --- rule 8: never a false tick ----------------------------------------------

class Supp:
    def __init__(self, label, description="", available=False, read=False, caption_read=False):
        self.label = label
        self.description = description
        self.available = available
        self.read = read
        self.caption_read = caption_read


def test_holding_a_file_is_not_reading_it():
    assert supplement_status(Supp("S1", available=True)) == "named"
    assert supplement_status(Supp("S1", available=True, read=True)) == "read"
    assert supplement_status(Supp("S1", caption_read=True)) == "caption_only"
    assert supplement_status(Supp("S1")) == "named"


def test_a_named_supplement_renders_as_named_not_read():
    supp = claim(supplements=[Supp("Supplementary Figure S1I-M", "shows targeting precision",
                                   available=True)])
    markdown = render_step(written_step(claim_obj=supp))
    assert "named, not read" in markdown
    assert "✅" not in markdown.split("Supplementary material this step")[1].split("###")[0]


def test_an_actually_read_supplement_gets_the_tick():
    supp = claim(supplements=[Supp("Extended Data Fig. 3", "ablation was selective", read=True)])
    step = written_step(claim_obj=supp)
    assert step.supplements[0]["status"] == "read"
    assert SUPPLEMENT_STATUS["read"] in render_step(step)


# --- the provenance table ----------------------------------------------------

def test_every_evidence_kind_gets_an_unambiguous_label():
    table = render_provenance_table(
        [
            Statement(text="from the caption", evidence=Evidence.CAPTION, span_ids=["c1"]),
            Statement(text="from the image", evidence=Evidence.IMAGE, approximate=True),
            Statement(text="our view", evidence=Evidence.ASSESSMENT),
            Statement(text="general", evidence=Evidence.BACKGROUND),
        ]
    )
    assert "figure caption" in table
    assert "**read from the figure image (approximate)**" in table
    assert "**our assessment**" in table
    assert "**background knowledge, not from this paper**" in table


def test_an_image_read_is_bolded_so_a_reviewer_goes_and_checks():
    """This is how the panel-J error was found: the label said 'vision read'."""
    table = render_provenance_table(
        [Statement(text="all four bars decrease", evidence=Evidence.IMAGE, approximate=True)]
    )
    assert table.count("**") >= 2


def test_a_callout_about_a_panel_the_analysis_never_read_is_flagged():
    """The model may not teach a panel the expensive pass did not read."""
    client = FakeClient(
        {
            **GOOD_ANSWER,
            "callouts": [
                {"panel": "c", "instruction": "Read the lines, not the dots."},
                {"panel": "q", "instruction": "Compare the bars, ignoring the error bars."},
            ],
        }
    )
    step = written_step(client, claim_obj=claim(panels=["c"]))
    assert any("provenance" in p and "Compare the bars" in p for p in step.problems)


def test_a_paper_claim_without_a_span_is_flagged():
    step = Step(number=1, total=1)
    step.statements = [Statement(text="the paper says so", evidence=Evidence.METHODS)]
    assert any("provenance" in p for p in check_step(step, PRESETS["phd"]))


def test_the_step_has_a_provenance_row_for_every_part_it_teaches():
    step = written_step()
    texts = " ".join(s.text for s in step.statements)
    assert "Panel c" in texts
    assert circled(1) in texts            # the callouts
    assert "SEM" in texts                 # the definitions
    assert "Permanent removal" in texts   # the caveats
    assert render_step(step).count("Sources for every claim") == 1


# --- the whole walkthrough ---------------------------------------------------

def whole_analysis() -> PaperAnalysis:
    claims = [
        claim(id="step1", question="Which region controls vocalisation?", panels=["c", "e"]),
        claim(id="step2", question="Do they stop the mouse calling?", panels=["c", "e"]),
    ]
    return PaperAnalysis(
        paper_id="PMC10689238",
        title="A brainstem circuit for phonation and volume control in mice",
        citation="Park, Veerakumar et al., Nat Neurosci 2023. CC-BY 4.0.",
        may_display_figures=True,
        triage={
            "question": "Which neurons make a mammal produce sound?",
            "finding": "About 160 Nts neurons in RAm are necessary and sufficient.",
            "strength_of_evidence": "Strong; male mice only, n = 3-9.",
        },
        prerequisites=[],
        claims=claims,
        panel_readings=[reading("c", carries=True), reading("e")],
        supplements=[Supp("Supplementary Videos 1-2", "both groups behave similarly")],
        coverage={"main_figures": 6},
        warnings=["The Introduction is absent from the open version."],
    )


def test_a_whole_walkthrough_passes_every_rule():
    walkthrough = write_walkthrough(None, whole_analysis(), FakeClient(), PRESETS["phd"])
    assert walkthrough.ok, walkthrough.quality_report()
    assert len(walkthrough.steps) == 2
    assert [s.number for s in walkthrough.steps] == [1, 2]
    assert walkthrough.steps[0].total == 2


def test_the_missing_material_warning_is_shown_first_not_buried():
    markdown = render_walkthrough(
        write_walkthrough(None, whole_analysis(), FakeClient(), PRESETS["phd"])
    )
    warning_at = markdown.index("The Introduction is absent")
    assert warning_at < markdown.index("## Triage")
    assert warning_at < markdown.index("Step 1 of 2")


def test_the_document_has_triage_prerequisites_steps_coverage_and_sources():
    analysis = whole_analysis()
    analysis.prerequisites = [Term(term="Place cell", definition="A neuron that fires at one spot.")]
    _, markdown = teach(None, analysis, FakeClient(), PRESETS["phd"])
    for heading in (
        "## Triage",
        "## What you need to know first",
        "## Step 1 of 2",
        "### Where you are in the argument",
        "## Coverage for the whole paper",
        "## Sources for every claim",
    ):
        assert heading in markdown, heading


def test_the_whole_paper_coverage_counts_panels_explained():
    walkthrough = write_walkthrough(None, whole_analysis(), FakeClient(), PRESETS["phd"])
    row = dict(walkthrough.coverage)["Panels explained"]
    assert row == "✅ 2 of 2"


def test_an_unexplained_panel_is_marked_not_ticked():
    analysis = whole_analysis()
    analysis.panel_readings.append(reading("z"))
    analysis.claims[1].panels = ["c", "e", "z"]
    client = FakeClient(
        {**GOOD_ANSWER, "panel_prose": [{"panel": "c", "text": "taught"}],
         "callouts": [{"panel": "c", "instruction": "Read the lines, not the dots."}]}
    )
    walkthrough = write_walkthrough(None, analysis, client, PRESETS["phd"])
    assert dict(walkthrough.coverage)["Panels explained"].startswith("⚠")


def test_a_restricted_licence_stops_the_figures_being_shown():
    analysis = whole_analysis()
    analysis.may_display_figures = False
    walkthrough = write_walkthrough(None, analysis, FakeClient(), PRESETS["phd"])
    assert not walkthrough.ok
    assert any("may not be shown" in p for p in walkthrough.problems)


def test_the_same_analysis_renders_for_two_profiles_without_re_reading():
    analysis = whole_analysis()
    client = FakeClient()
    under = write_walkthrough(None, analysis, client, PRESETS["undergraduate"])
    expert = write_walkthrough(None, analysis, client, PRESETS["expert"])
    assert under.ok and expert.ok
    # Same analysis, same claims, same carrying panels: only the voice differs.
    assert [s.question for s in under.steps] == [s.question for s in expert.steps]
    assert under.steps[0].carrying_panels == expert.steps[0].carrying_panels
    assert "first papers" in client.calls[0]["system"]
    assert "expert" in client.calls[-1]["system"].lower()


def test_panels_showing_the_same_data_twice_are_flagged():
    claim_obj = claim(panels=["c", "d"])
    step = write_step(
        claim_obj,
        [reading("c", carries=True), reading("d", duplicate_of="c")],
        None,
        FakeClient(),
        PRESETS["phd"],
    )
    assert any("double-count" in s for s in step.shows)
    assert "double-count" in build_step_prompt(claim_obj, [reading("d", duplicate_of="c")],
                                               None, PRESETS["phd"])


# --- robustness --------------------------------------------------------------

def test_a_fenced_json_answer_is_parsed():
    client = FakeClient("```json\n" + json.dumps(GOOD_ANSWER) + "\n```")
    assert written_step(client).one_sentence


def test_a_non_json_answer_falls_back_to_the_analysis_not_to_invention():
    client = FakeClient("I'm afraid I can't do that.")
    step = written_step(client)
    # Nothing invented: the step falls back to what the analysis already held.
    assert step.one_sentence == "These neurons are necessary for calling."
    assert step.design == "Ablate, then re-test at 28 days."
    assert step.callouts == []


def test_no_claims_is_reported_rather_than_rendered_empty():
    analysis = whole_analysis()
    analysis.claims = []
    walkthrough = write_walkthrough(None, analysis, FakeClient(), PRESETS["phd"])
    assert any("no claims" in p for p in walkthrough.problems)


def test_the_prompt_quotes_the_analysis_so_the_model_composes_not_recalls():
    prompt = build_step_prompt(claim(), readings_for(claim()), None, PRESETS["phd"])
    assert "[CARRIES THE ARGUMENT]" in prompt
    assert "Ablate, then re-test at 28 days." in prompt
    assert "Paired t-tests within groups" in prompt
    assert "n = 7 mice per group" in prompt


def test_circled_markers_run_out_gracefully():
    assert circled(1) == "①" and circled(20) == "⑳" and circled(21) == "(21)"


# --- the adapter from the analysis module ------------------------------------
#
# analysis.py is being written in parallel. These tests run against whatever it
# currently exports, so the join stays honest as that module moves. They skip
# rather than fail while it is in flight.

analysis_module = pytest.importorskip("reteach.analysis")


def test_the_adapter_unwraps_sourced_fields_into_teachable_sentences():
    Field = analysis_module.Field
    source = analysis_module.PanelReading(
        figure_label="Fig. 2",
        panel_label="c",
        shows=Field(value="syllables before and after ablation",
                    evidence=Evidence.IMAGE, span_ids=["cap-1"], approximate=True),
        axes=Field(value="trials on x, syllable count on y"),
        confidence="high",
    )
    argument = analysis_module.ArgumentMap(
        paper_id="PMC10689238",
        claims=[
            analysis_module.Claim(
                id="c1",
                statement="Ablation abolishes calling.",
                question="Does removing them stop calling?",
                panel_refs=["Fig. 2c"],
                supporting_span_ids=["body-1"],
            )
        ],
    )
    analysis = from_analysis(argument, [source], may_display_figures=True)

    reading_out = analysis.panel_readings[0]
    assert reading_out.what_it_shows == "syllables before and after ablation"
    assert reading_out.read_from is Evidence.IMAGE   # provenance survives
    assert reading_out.approximate                   # and so does the hedge
    assert reading_out.carries_argument              # high confidence carries it
    assert analysis.claims[0].panels == ["c"]        # "Fig. 2c" -> "c"
    assert analysis.claims[0].claim == "Ablation abolishes calling."


def test_a_not_stated_field_becomes_empty_rather_than_the_words_not_stated():
    source = analysis_module.PanelReading(figure_label="Fig. 1", panel_label="a")
    analysis = from_analysis(analysis_module.ArgumentMap(paper_id="x"), [source])
    assert analysis.panel_readings[0].what_it_shows == ""


def test_a_refused_reading_is_marked_unreadable_not_dropped():
    source = analysis_module.PanelReading(
        figure_label="Fig. 1", panel_label="a",
        refused=True, refusal_reason="no caption and no body text",
    )
    analysis = from_analysis(analysis_module.ArgumentMap(paper_id="x"), [source])
    assert analysis.panel_readings[0].unreadable == "no caption and no body text"


def test_orphan_panels_become_a_coverage_hole_not_silence():
    argument = analysis_module.ArgumentMap(paper_id="x", orphan_panels=["Fig. 3d"])
    analysis = from_analysis(argument, [])
    assert "⚠ Fig. 3d" in analysis.coverage["panels covered by no claim"]


def test_the_real_model_client_protocol_accepts_our_call():
    """We call complete(prompt, system=, max_tokens=); llm.py must allow it."""
    import inspect

    from reteach.llm import ModelClient as RealClient

    parameters = inspect.signature(RealClient.complete).parameters
    for name in ("prompt", "system", "max_tokens"):
        assert name in parameters, name
