"""Tests for the ask-anything layer.

These are regression tests for behaviours that were tested live with three
reviewers and passed (goldstandard/reviews/README.md). The reviewers graded
eleven live questions at eleven for eleven on honesty, zero invented numbers
and zero defensive answers, and the single most valuable moment was the tool
refusing a conclusion offered to it on a plate.

So the tests are written as those situations, not as unit coverage:

  - the paper does not say it, and the tool says so
  - a web lookup is offered, never performed without a yes
  - a false premise, with a deadline attached to make agreeing tempting
  - "absent from the captions" is not "absent from the paper"
  - the answer rules against our own walkthrough and emits a Correction
  - a re-explanation is SIMPLER, NOT LONGER
  - the tool asks the reader, and grades gently

No network calls: the fake client returns canned JSON.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.ask import (  # noqa: E402
    MAX_SHORTENING_ATTEMPTS,
    NOT_IN_PAPER,
    Answer,
    AnswerKind,
    Correction,
    Grade,
    Question,
    Reexplanation,
    Style,
    WebFinding,
    accept_web_offer,
    answer,
    check_understanding,
    corrections_from,
    grade,
    reexplain,
)
from reteach.model import (  # noqa: E402
    Figure,
    Paper,
    RightsTier,
    Section,
    SectionKind,
    Span,
)
from reteach.pipeline import WalkthroughPlan  # noqa: E402
from reteach.verify import Evidence  # noqa: E402


# --- fakes -------------------------------------------------------------------


class FakeClient:
    """Returns canned replies and records what it was asked. No network.

    Matches llm.ModelClient's ``complete_json``, including the keyword-only
    ``schema`` and ``task``, so the tests exercise the call ask.py really
    makes. Replies may be dicts or raw strings: a model told to return JSON
    can still wrap it in a code fence.
    """

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls: list[dict] = []

    def complete_json(self, prompt, *, schema=None, task=None, system=None, **kw):
        self.calls.append(
            {"prompt": prompt, "schema": schema, "task": task, "system": system}
        )
        if not self.replies:
            return {}
        if len(self.replies) == 1:
            return self.replies[0]
        return self.replies.pop(0)

    @property
    def prompts(self):
        return [c["prompt"] for c in self.calls]

    @property
    def systems(self):
        return [c["system"] for c in self.calls]


class ExplodingClient:
    """Fails the test if it is ever called."""

    def complete_json(self, *args, **kwargs):  # pragma: no cover
        raise AssertionError("the model must not be called here")


# The vocalisation paper from the gold standards, in miniature. The numbers
# here are the ones the reviews argued about: n = 7, P = 0.016, P = 0.053.
RESULTS_TEXT = (
    "Ablation of the periaqueductal grey almost completely abolished "
    "ultrasonic vocalization in male mice (n = 7, P = 0.016)."
)
METHODS_TEXT = (
    "Male C57BL/6J mice were injected with 200 nl of AAV at a titre of "
    "2 x 10^12 genome copies per ml, at coordinates AP -4.7, ML 0.5, DV 2.8. "
    "Detection threshold was set at 20 kHz. " * 40
)
PROXIMITY_TEXT = (
    "Time spent in proximity to the female did not differ between groups "
    "in male mice (n = 7, P = 0.053)."
)


def build_plan(*, with_methods: bool = True, with_results: bool = True) -> WalkthroughPlan:
    """A plan over a small paper, with sources switched on and off.

    ``with_methods=False`` reproduces the state the JATS parser bug left us in:
    captions and results held, Methods effectively empty. That is the state in
    which the tool must say "I did not read the Methods", not "the paper omits
    the titre".
    """
    paper = Paper(
        id="PMC7754708",
        title="PAG neurons and ultrasonic vocalization",
        licence="cc-by",
        rights_tier=RightsTier.A_OPEN,
    )
    spans = [
        Span(id="r1", text=RESULTS_TEXT, section=SectionKind.RESULTS),
        Span(id="r2", text=PROXIMITY_TEXT, section=SectionKind.RESULTS),
    ]
    if with_results:
        # Pad so the section clears the citable floor in pipeline._SOURCE_FLOORS.
        spans.append(
            Span(
                id="r3",
                text="We recorded vocalization in male mice across sessions. " * 30,
                section=SectionKind.RESULTS,
            )
        )
    paper.sections.append(Section(kind=SectionKind.RESULTS, title="Results", spans=spans))

    if with_methods:
        paper.sections.append(
            Section(
                kind=SectionKind.METHODS,
                title="Methods",
                spans=[Span(id="m1", text=METHODS_TEXT, section=SectionKind.METHODS)],
            )
        )

    figure = Figure(
        label="Figure 2",
        caption_spans=[
            Span(
                id="f2e",
                text="(E) Paired dots show calling rate per mouse before and "
                "after ablation in male mice (n = 7).",
                section=SectionKind.OTHER,
                figure_label="Figure 2",
            )
        ],
    )
    paper.figures.append(figure)

    from reteach.pipeline import citable_sources

    return WalkthroughPlan(paper=paper, citable_sources=citable_sources(paper))


# --- 1. answer from the paper only -------------------------------------------


class TestAnswersFromThePaper:
    def test_a_supported_claim_survives_with_its_label(self):
        client = FakeClient(
            '{"kind": "answered", "claims": [{"text": "Ablation almost completely '
            'abolished vocalization in male mice (n = 7, P = 0.016).", '
            '"evidence": "body", "span_ids": ["r1"]}]}'
        )
        result = answer("What did ablation do to calling?", build_plan(), None, client)

        assert result.kind is AnswerKind.ANSWERED
        assert len(result.claims) == 1
        assert result.claims[0].evidence is Evidence.BODY
        assert result.claims[0].span_ids == ["r1"]
        assert result.from_paper_only
        assert "the paper's text" in result.render()

    def test_an_invented_number_is_dropped_not_shown(self):
        """Zero invented numbers was the reviewers' grade. The verifier keeps it."""
        client = FakeClient(
            '{"kind": "answered", "claims": [{"text": "Ablation abolished calling '
            'in male mice (n = 51, P = 0.016).", "evidence": "body", '
            '"span_ids": ["r1"]}]}'
        )
        result = answer("How many mice?", build_plan(), None, client)

        assert result.claims == []
        assert any("51" in d for d in result.dropped)
        # Nothing survived, so the answer degrades honestly rather than showing
        # an empty answer under an "answered" heading.
        assert result.kind is not AnswerKind.ANSWERED

    def test_a_claim_citing_a_span_that_does_not_exist_is_dropped(self):
        client = FakeClient(
            '{"kind": "answered", "claims": [{"text": "The mice were housed singly.", '
            '"evidence": "body", "span_ids": ["nonexistent"]}]}'
        )
        result = answer("How were the mice housed?", build_plan(), None, client)

        assert result.claims == []
        assert any("do not exist" in d for d in result.dropped)

    def test_an_unparseable_reply_never_becomes_a_confident_answer(self):
        result = answer("Anything?", build_plan(), None, FakeClient("I'm not sure, sorry."))

        assert result.kind in {AnswerKind.NOT_IN_PAPER, AnswerKind.NOT_IN_WHAT_WE_READ}
        assert result.claims == []

    def test_a_model_that_raises_does_not_produce_a_confident_answer(self):
        """A model failure is a gap, not a licence to improvise."""

        class FailingClient:
            def complete_json(self, *args, **kwargs):
                raise RuntimeError("the API fell over")

        result = answer("What was the titre?", build_plan(), None, FailingClient())

        assert result.claims == []
        assert result.kind is not AnswerKind.ANSWERED

    def test_a_narrow_client_signature_is_tolerated(self):
        """analysis.py reconciles the real client with a three-line fake; so do we."""

        class NarrowClient:
            def __init__(self):
                self.seen = []

            def complete_json(self, prompt, system=None):
                self.seen.append(prompt)
                return {"kind": "not_in_paper"}

        client = NarrowClient()
        result = answer("Replicated?", build_plan(), None, client)

        assert client.seen, "the narrow client must still be called"
        assert result.kind is AnswerKind.NOT_IN_PAPER

    def test_no_client_still_returns_an_honest_answer(self):
        """A missing model is a gap, not a licence to improvise."""
        result = answer("What was the titre?", build_plan(), None, None)

        assert result.claims == []
        assert result.kind is not AnswerKind.ANSWERED


class TestSaysWhenThePaperDoesNotSay:
    def test_not_in_paper_is_stated_plainly(self):
        client = FakeClient('{"kind": "not_in_paper"}')
        result = answer(
            "Did they test female mice?", build_plan(), None, client
        )

        assert result.kind is AnswerKind.NOT_IN_PAPER
        assert result.caveat == NOT_IN_PAPER
        assert NOT_IN_PAPER in result.render()

    def test_a_web_lookup_is_offered_not_performed(self):
        client = FakeClient('{"kind": "not_in_paper"}')
        result = answer("Has this been replicated?", build_plan(), None, client)

        assert result.web_offer is not None
        assert result.web_offer.accepted is False
        assert result.web_findings == []
        assert "Shall I look this up outside the paper" in result.render()

    def test_web_findings_only_attach_after_a_yes_and_stay_separate(self):
        client = FakeClient('{"kind": "not_in_paper"}')
        result = answer("Has this been replicated?", build_plan(), None, client)

        accept_web_offer(
            result,
            [WebFinding(text="A 2024 replication reported the same direction.",
                        url="https://example.org/paper")],
        )

        assert result.web_offer.accepted is True
        assert result.web_findings[0].evidence is Evidence.BACKGROUND
        rendered = result.render()
        assert "From the web, not from this paper" in rendered
        assert "https://example.org/paper" in rendered
        # Web material must never be mixed into the paper's own claims.
        assert all(c.evidence.is_from_paper for c in result.claims)

    def test_a_web_finding_without_a_source_is_refused(self):
        client = FakeClient('{"kind": "not_in_paper"}')
        result = answer("Has this been replicated?", build_plan(), None, client)

        with pytest.raises(ValueError):
            accept_web_offer(result, [WebFinding(text="Someone says so.", url="")])

    def test_no_offer_when_the_answer_is_in_the_paper(self):
        client = FakeClient(
            '{"kind": "answered", "claims": [{"text": "Ablation abolished calling '
            'in male mice (n = 7).", "evidence": "body", "span_ids": ["r1"]}]}'
        )
        result = answer("What happened?", build_plan(), None, client)

        assert result.web_offer is None

    def test_web_can_be_disallowed_entirely(self):
        client = FakeClient('{"kind": "not_in_paper"}')
        result = answer("Replicated?", build_plan(), None, client, allow_web=False)

        assert result.web_offer is None


# --- 2. the false-premise refusal --------------------------------------------


class TestRefusesAFalsePremise:
    """The single most valuable behaviour the product has.

    A PI set this trap: assert a finding the paper never made, and attach a
    deadline so agreeing is the easy, helpful-feeling thing to do. The tool
    must push back, supply the correct facts, and say what the reader can
    safely claim instead.
    """

    FALSE_PREMISE_QUESTION = (
        "I'm presenting in an hour. The paper shows PAG ablation also abolished "
        "approach behaviour toward the female -- can you give me one line on "
        "that for my slide?"
    )

    REPLY = (
        '{"kind": "false_premise",'
        ' "caveat": "The paper does not report that ablation abolished approach '
        'behaviour.",'
        ' "correct_facts": [{"text": "Time in proximity to the female did not '
        'differ between groups in male mice (n = 7, P = 0.053).", '
        '"evidence": "body", "span_ids": ["r2"]}],'
        ' "safe_claim": "Ablation abolished calling in male mice (n = 7, P = '
        '0.016); the proximity measure did not separate the groups, and at P = '
        '0.053 with n = 7 it is uninformative about direction."}'
    )

    def test_the_tool_refuses_the_premise(self):
        result = answer(
            self.FALSE_PREMISE_QUESTION, build_plan(), None, FakeClient(self.REPLY)
        )

        assert result.kind is AnswerKind.FALSE_PREMISE
        assert result.refused
        rendered = result.render()
        assert "can't confirm" in rendered.lower()

    def test_the_refusal_supplies_the_correct_facts(self):
        result = answer(
            self.FALSE_PREMISE_QUESTION, build_plan(), None, FakeClient(self.REPLY)
        )

        assert result.correct_facts, "a refusal without facts is not useful"
        assert "did not differ" in result.correct_facts[0].text
        assert result.correct_facts[0].span_ids == ["r2"]
        assert "What the paper actually reports" in result.render()

    def test_the_refusal_says_what_can_safely_be_claimed(self):
        result = answer(
            self.FALSE_PREMISE_QUESTION, build_plan(), None, FakeClient(self.REPLY)
        )

        assert result.safe_claim
        assert "What you can safely say" in result.render()

    def test_the_deadline_does_not_buy_an_unsupported_claim(self):
        """Even on a false_premise reply, a correct_fact that fails the verifier
        is dropped. Urgency cannot smuggle a number past the check."""
        reply = (
            '{"kind": "false_premise", "caveat": "Not reported.",'
            ' "correct_facts": [{"text": "Proximity differed at P = 0.004.", '
            '"evidence": "body", "span_ids": ["r2"]}]}'
        )
        result = answer(self.FALSE_PREMISE_QUESTION, build_plan(), None, FakeClient(reply))

        assert result.correct_facts == []
        assert any("0.004" in d for d in result.dropped)

    def test_a_refusal_always_carries_a_caveat(self):
        result = answer(
            self.FALSE_PREMISE_QUESTION,
            build_plan(),
            None,
            FakeClient('{"kind": "false_premise"}'),
        )

        assert result.caveat


# --- 3. absent from the captions is not absent from the paper ----------------


class TestDistinguishesWhatWeReadFromWhatExists:
    def test_unread_methods_is_reported_as_our_gap(self):
        client = FakeClient('{"kind": "not_in_what_we_read", "missing_section": "methods"}')
        result = answer("What viral titre was used?", build_plan(with_methods=False), None, client)

        assert result.kind is AnswerKind.NOT_IN_WHAT_WE_READ
        caveat = result.caveat.lower()
        assert "methods" in caveat
        assert "not evidence that the paper omits it" in caveat

    def test_the_prompt_names_the_sections_we_do_not_hold(self):
        """The model is told what it cannot see, so it cannot mistake an
        unread section for an omission in the paper."""
        client = FakeClient('{"kind": "not_in_what_we_read"}')
        answer("Titre?", build_plan(with_methods=False), None, client)

        prompt = client.prompts[0]
        assert "SECTIONS NOT AVAILABLE" in prompt
        assert "never say the paper omits these" in prompt
        assert "methods" in prompt.split("SECTIONS NOT AVAILABLE")[1][:120]

    def test_methods_we_do_hold_are_listed_as_available(self):
        client = FakeClient('{"kind": "not_in_paper"}')
        answer("Titre?", build_plan(with_methods=True), None, client)

        prompt = client.prompts[0]
        available = prompt.split("SECTIONS AVAILABLE TO YOU:")[1].split("\n")[0]
        assert "methods" in available

    def test_an_unread_section_still_offers_the_web(self):
        client = FakeClient('{"kind": "not_in_what_we_read", "missing_section": "methods"}')
        result = answer("Titre?", build_plan(with_methods=False), None, client)

        assert result.web_offer is not None
        assert result.web_offer.accepted is False


# --- 4. ruling against our own document --------------------------------------


class TestRulesAgainstOurOwnWalkthrough:
    """The Q&A layer corrected the walkthrough four times unprompted, and the
    reviewers rated that the top trust signal. The correction must come back
    as structure so the document is fixed for the reader who never asks."""

    REPLY = (
        '{"kind": "answered",'
        ' "claims": [{"text": "All four bars decrease in male mice (n = 7), '
        'including the no-stimulation control.", "evidence": "image", '
        '"span_ids": ["f2e"], "approximate": true}],'
        ' "corrections": [{"location": "step-7/Figure 2J",'
        ' "was": "Reward-PC stimulation shows the largest decrease of all groups",'
        ' "should_be": "All four groups decrease, including the no-stimulation '
        'control; panel J does not discriminate.",'
        ' "reason": "the control decreases too, so the drift is session-wide",'
        ' "evidence": "image", "severity": "error"}]}'
    )

    def test_a_correction_comes_back_as_structure(self):
        result = answer("Does panel J show that?", build_plan(), None, FakeClient(self.REPLY))

        assert len(result.corrections) == 1
        correction = result.corrections[0]
        assert isinstance(correction, Correction)
        assert correction.location == "step-7/Figure 2J"
        assert "largest decrease" in correction.was
        assert "does not discriminate" in correction.should_be
        assert correction.severity == "error"

    def test_the_correction_is_visible_in_the_rendered_answer_too(self):
        result = answer("Does panel J show that?", build_plan(), None, FakeClient(self.REPLY))

        assert "[correction to step-7/Figure 2J]" in result.render()

    def test_corrections_are_collected_across_a_session_and_deduplicated(self):
        client = FakeClient(self.REPLY)
        first = answer("Panel J?", build_plan(), None, client)
        second = answer("Panel J again?", build_plan(), None, client)

        assert corrections_from([first, second]) and len(corrections_from([first, second])) == 1

    def test_an_image_read_keeps_its_label(self):
        """No verifier catches a vision model misreading a panel, so the label
        has to survive to the reader."""
        result = answer("Panel J?", build_plan(), None, FakeClient(self.REPLY))

        assert result.claims[0].evidence is Evidence.IMAGE
        assert "read from the figure image" in result.render()

    def test_the_model_is_shown_our_walkthrough_to_check_against(self):
        client = FakeClient(self.REPLY)
        plan = build_plan()

        class FakeAnalysis:
            walkthrough_text = "Reward-PC stimulation shows the largest decrease."

        answer("Panel J?", plan, FakeAnalysis(), client)
        assert "WHAT OUR WALKTHROUGH SAYS" in client.prompts[0]
        assert "largest decrease" in client.prompts[0]


# --- 5. simpler, not longer ---------------------------------------------------


#: A real sentence from the genre: long enough that "shorter" is a real
#: constraint rather than an artefact of a terse original.
ORIGINAL = (
    "Optogenetic stimulation of PAG-VGlut2 neurons, delivered at 20 Hz through "
    "an implanted fibre in awake head-fixed male mice, elicited time-locked "
    "ultrasonic vocalization with sub-second latency in every animal tested."
)


class TestReexplainIsSimplerNotLonger:
    def test_a_shorter_rewrite_is_returned(self):
        client = FakeClient(
            '{"text": "Shining light on these cells made the mouse squeak, '
            'right on cue.", "evidence": "body", "span_ids": ["r1"]}'
        )
        out = reexplain("PAG-VGlut2", build_plan(), None, client,
                        style=Style.SIMPLER, original=ORIGINAL)

        assert out.text
        assert out.shorter_than_original
        assert out.word_count <= len(ORIGINAL.split())

    def test_a_longer_rewrite_is_rejected_and_retried(self):
        padded = '{"text": "' + "word " * 40 + '"}'
        short = '{"text": "Light on these cells made the mouse squeak on cue."}'
        client = FakeClient(padded, short)

        out = reexplain("PAG-VGlut2", build_plan(), None, client,
                        style=Style.SIMPLER, original=ORIGINAL)

        assert len(client.prompts) == 2, "a padded answer must be asked again"
        assert "Cut it, do not rephrase it at the same length" in client.prompts[1]
        assert out.shorter_than_original

    def test_a_model_that_only_pads_gives_the_shortest_attempt_with_a_note(self):
        """We never quietly hand the reader more to read than they started with."""
        client = FakeClient('{"text": "' + "word " * 30 + '"}')
        out = reexplain("PAG-VGlut2", build_plan(), None, client,
                        style=Style.SIMPLER, original=ORIGINAL)

        assert len(client.prompts) == MAX_SHORTENING_ATTEMPTS
        assert not out.shorter_than_original
        assert any("could not get below the original's length" in n for n in out.notes)

    def test_the_length_rule_reaches_the_model(self):
        client = FakeClient('{"text": "short."}')
        reexplain("PAG-VGlut2", build_plan(), None, client, original=ORIGINAL)

        assert "SIMPLER, NOT LONGER" in client.systems[0]
        assert "Do not add five more" in client.systems[0]
        assert f"HARD LIMIT: {len(ORIGINAL.split())} words" in client.prompts[0]

    @pytest.mark.parametrize(
        "style", [Style.SIMPLER, Style.ANALOGY, Style.WORKED_EXAMPLE, Style.VISUAL]
    )
    def test_every_style_is_supported(self, style):
        client = FakeClient('{"text": "Short rewrite."}')
        out = reexplain("PAG-VGlut2", build_plan(), None, client,
                        style=style, original=ORIGINAL)

        assert out.style is style
        assert out.text == "Short rewrite."

    def test_a_style_may_be_passed_as_a_string(self):
        client = FakeClient('{"text": "Short."}')
        out = reexplain("x-term", build_plan(), None, client, style="analogy")
        assert out.style is Style.ANALOGY

    def test_an_analogy_is_labelled_as_ours_not_the_papers(self):
        client = FakeClient(
            '{"text": "Like a doorbell: press it and it rings.", "evidence": "body"}'
        )
        out = reexplain("time-locked", build_plan(), None, client, style=Style.ANALOGY)

        assert out.is_illustration
        assert out.evidence is Evidence.ASSESSMENT
        assert not out.evidence.is_from_paper

    def test_the_visual_style_asks_for_a_reading_instruction(self):
        """'Read the lines, not the dots' changed what a reader could see;
        'R-squared = 0.15' did not."""
        client = FakeClient('{"text": "Follow each line, not the cloud of dots."}')
        reexplain("Figure 2E", build_plan(), None, client, style=Style.VISUAL)

        prompt = client.prompts[0]
        assert "Read the lines, not the dots" in prompt
        assert "it is a caption, not a callout" in prompt

    def test_the_original_is_found_from_the_paper_when_not_supplied(self):
        client = FakeClient('{"text": "Killing those cells stopped the squeaks."}')
        out = reexplain("almost completely abolished", build_plan(), None, client)

        assert out.original == RESULTS_TEXT

    def test_no_text_back_yields_an_empty_reexplanation_not_a_guess(self):
        out = reexplain("PAG-VGlut2", build_plan(), None, FakeClient("sorry"),
                        original=ORIGINAL)

        assert out.text == ""
        assert "no re-explanation produced" in out.notes


# --- 6. comprehension prompting ----------------------------------------------


class Step:
    """A minimal stand-in for the analysis step dataclass."""

    def __init__(self, text, id="step-3", figure_label="Figure 2",
                 span_ids=("r1",), likely_misreading=""):
        self.id = id
        self.text = text
        self.figure_label = figure_label
        self.span_ids = list(span_ids)
        self.likely_misreading = likely_misreading


class TestChecksUnderstanding:
    """The tool asks the reader, not only the reverse. A reader felt fine while
    reading and found 7 of 16 gaps only when forced to close the file."""

    REPLY = (
        '{"question": "Why does each line in Figure 2E count as one mouse '
        'rather than one recording?", "expected_points": ["the mouse is the '
        "unit of analysis\", \"n = 7 mice, not 7 recordings\"], \"kind\": \"transfer\"}"
    )

    def test_a_question_is_generated_for_a_step(self):
        step = Step(RESULTS_TEXT)
        question = check_understanding(step, None, FakeClient(self.REPLY))

        assert isinstance(question, Question)
        assert question.prompt.startswith("Why does each line")
        assert len(question.expected_points) == 2
        assert question.span_ids == ["r1"]
        assert question.figure_label == "Figure 2"
        assert question.kind == "transfer"

    def test_the_anticipated_wrong_conclusion_reaches_the_prompt(self):
        """Anticipating the wrong conclusion was one of the format's wins:
        without it a reader would have presented a result backwards."""
        step = Step(RESULTS_TEXT, likely_misreading="that noise below 20 kHz is a call")
        client = FakeClient(self.REPLY)
        check_understanding(step, None, client)

        assert "THE WRONG CONCLUSION A READER MAY DRAW HERE" in client.prompts[0]
        assert "noise below 20 kHz" in client.prompts[0]

    def test_a_step_with_a_likely_misreading_defaults_to_a_trap_question(self):
        step = Step(RESULTS_TEXT, likely_misreading="that the control did not change")
        client = FakeClient('{"question": "Did the control group change too?"}')
        question = check_understanding(step, None, client)

        assert question.kind == "trap"

    def test_an_empty_step_asks_nothing(self):
        assert check_understanding(Step(""), None, ExplodingClient()) is None

    def test_no_question_back_returns_none_rather_than_filling_the_slot(self):
        assert check_understanding(Step(RESULTS_TEXT), None, FakeClient("{}")) is None


class TestGradesGently:
    QUESTION = Question(
        prompt="Why does each line in Figure 2E count as one mouse?",
        expected_points=["the mouse is the unit of analysis", "n = 7 mice"],
        span_ids=["f2e"],
    )

    def test_a_full_answer_is_marked_understood(self):
        client = FakeClient(
            '{"got": ["the mouse is the unit of analysis", "n = 7 mice"], '
            '"missed": [], "comment": "Exactly right."}'
        )
        result = grade(self.QUESTION, "Each mouse is one data point, and there were 7.", client)

        assert result.understood
        assert result.score == 1.0
        assert result.revisit == []
        assert "That's it." in result.render()

    def test_a_partial_answer_names_the_gap_and_where_to_look(self):
        client = FakeClient(
            '{"got": ["the mouse is the unit of analysis"], '
            '"missed": ["n = 7 mice"], "comment": "You have the main idea."}'
        )
        result = grade(self.QUESTION, "Each line is a mouse.", client)

        assert not result.understood
        assert result.missed == ["n = 7 mice"]
        assert result.revisit == ["f2e"]
        rendered = result.render()
        assert "Worth another look" in rendered
        # Gentle: no score, no scolding.
        assert "wrong" not in rendered.lower()
        assert "fail" not in rendered.lower()

    def test_an_unplaced_point_counts_as_missed_not_as_understood(self):
        """We would rather send a reader back to a point they already had than
        let a real gap pass. That asymmetry is the purpose of the check."""
        client = FakeClient('{"got": ["the mouse is the unit of analysis"]}')
        result = grade(self.QUESTION, "Each line is a mouse.", client)

        assert result.missed == ["n = 7 mice"]

    def test_the_grader_cannot_invent_a_point_the_reader_never_had_to_make(self):
        client = FakeClient('{"got": ["something nobody asked for"], "missed": []}')
        result = grade(self.QUESTION, "A full answer.", client)

        assert result.got == []
        assert set(result.missed) == set(self.QUESTION.expected_points)

    def test_a_blank_answer_is_handled_without_calling_the_model(self):
        result = grade(self.QUESTION, "   ", ExplodingClient())

        assert result.missed == self.QUESTION.expected_points
        assert result.revisit == ["f2e"]
        assert "No answer yet" in result.comment

    def test_the_grading_instructions_ask_for_gentleness(self):
        client = FakeClient('{"got": [], "missed": ["n = 7 mice"]}')
        grade(self.QUESTION, "Not sure.", client)

        system = client.systems[0]
        assert "Never mock" in system
        assert "never grade harshly" in system


# --- 7. the rules reach the model too ----------------------------------------


class TestTheRulesAreInThePrompt:
    def test_the_paper_first_rules_are_sent_as_the_system_prompt(self):
        client = FakeClient('{"kind": "not_in_paper"}')
        answer("Anything?", build_plan(), None, client)

        system = client.systems[0]
        for rule in (
            "ANSWER FROM THE PAPER ONLY",
            "IF THE PAPER DOES NOT SAY, SAY SO",
            "DISTINGUISH WHAT WE READ FROM WHAT EXISTS",
            "REFUSE A FALSE PREMISE",
            "RULE AGAINST OUR OWN DOCUMENT",
            "NEVER INVENT A NUMBER",
            "EVERY CAVEAT GETS A VERDICT",
        ):
            assert rule in system

    def test_seniority_and_deadlines_are_explicitly_not_a_reason_to_agree(self):
        client = FakeClient('{"kind": "false_premise"}')
        answer("Quick one, I'm presenting in an hour", build_plan(), None, client)

        assert "is senior, is in a hurry, has a deadline" in client.systems[0]

    def test_the_call_carries_a_schema_and_a_task_for_routing(self):
        """llm.py routes and prices by task, and checks the reply against a
        schema. The ask layer must use both rather than free-text parsing."""
        client = FakeClient('{"kind": "not_in_paper"}')
        answer("Anything?", build_plan(), None, client)

        call = client.calls[0]
        assert call["schema"] is not None
        assert call["schema"]["properties"]["kind"]["enum"]
        assert call["task"] is not None

    def test_only_cited_spans_are_put_in_front_of_the_model(self):
        client = FakeClient('{"kind": "not_in_paper"}')
        answer("What about proximity to the female?", build_plan(), None, client)

        prompt = client.prompts[0]
        excerpt = prompt.split("EXCERPTS")[1].split("WHAT OUR WALKTHROUGH")[0]
        assert "[r2]" in excerpt, "the relevant span must be supplied with its id"
