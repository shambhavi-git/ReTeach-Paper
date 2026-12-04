"""Tests for the reviewer's eye.

Same test philosophy as test_verify.py: reconstruct the failures that real
reviewers found in the hand-written gold standards and assert the module
catches them. The list is from goldstandard/reviews/README.md.

  1. "Male mice, n = 7" offered as an appraisal (a scope list, not alternatives)
  2. Two paired tests where a group x time interaction is the question
  3. P = 0.053 at n = 7 read as "the control group drifts upward"
  4. A critique arguing a panel contradicts the title, with no rebuttal
  5. "We cannot tell how the authors addressed this", with the Discussion in hand
  6. A format that could not distinguish "absent from the paper" from "not checked"
  7. The title's "targeted" resting on a supplement no main panel points at
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.model import (  # noqa: E402
    Figure,
    Paper,
    Section,
    SectionKind,
    Span,
    SupplementaryItem,
)
from reteach.review import (  # noqa: E402
    APPRAISAL_SCHEMA,
    APPRAISAL_SYSTEM,
    Alternative,
    Appraisal,
    Claim,
    ClaimAppraisal,
    ControlStatus,
    StatIssue,
    appraise,
    check_against_discussion,
    check_controls,
    checklist_pass,
    critique_statistics,
    discussion_mentions,
    find_load_bearing_supplements,
    load_guide,
    null_misread,
    parse_guide,
    supplement_references,
    to_statements,
    verdict_language,
)
from reteach.verify import Evidence, verify  # noqa: E402

GUIDES = ROOT / "research" / "figure-guides" / "guides"


# --- fakes -------------------------------------------------------------------


class FakeClient:
    """A ModelClient that replays canned replies. No network, ever.

    Matches llm.ModelClient.complete_json, including the schema and task the
    real client requires, so the tests exercise the call the product makes.
    """

    def __init__(self, *replies):
        self.replies = list(replies)
        self.prompts: list[str] = []
        self.systems: list[str] = []
        self.schemas: list[object] = []
        self.tasks: list[object] = []

    def complete_json(self, prompt: str, *, schema=None, task=None, system=None, **kwargs):
        self.prompts.append(prompt)
        self.systems.append(system)
        self.schemas.append(schema)
        self.tasks.append(task)
        return self.replies.pop(0) if self.replies else {"alternatives": []}


def alternatives(*items) -> dict:
    """The model's reply shape: (explanation, panels, rebuttal) per item."""
    return {
        "alternatives": [
            {
                "explanation": explanation,
                "discriminating_panels": list(panels),
                "rebuttal": rebuttal,
            }
            for explanation, panels, rebuttal in items
        ]
    }


def paper_with(
    *,
    results: str = "",
    methods: str = "",
    discussion: str = "",
    captions: tuple[str, ...] = (),
    supplementary: tuple[str, ...] = (),
) -> Paper:
    """A Paper holding one span per section, enough for these checks."""
    paper = Paper(id="test", licence="cc-by")
    for kind, text in (
        (SectionKind.RESULTS, results),
        (SectionKind.METHODS, methods),
        (SectionKind.DISCUSSION, discussion),
    ):
        if not text:
            continue
        spans = [
            Span(id=f"{kind.value}-{i}", text=sentence.strip(), section=kind)
            for i, sentence in enumerate(text.split(" || "))
            if sentence.strip()
        ]
        paper.sections.append(Section(kind=kind, title=kind.value.title(), spans=spans))
    for i, caption in enumerate(captions):
        paper.figures.append(
            Figure(
                label=f"Figure {i + 1}",
                caption_spans=[Span(id=f"cap-{i}", text=caption, figure_label=f"Figure {i + 1}")],
            )
        )
    for label in supplementary:
        paper.supplementary.append(SupplementaryItem(label=label))
    return paper


# --- 1. an appraisal is alternatives, not a scope list -----------------------


class TestAlternativesNotScopeList:
    """A PI was explicit: "male mice, n = 7" is not an appraisal."""

    def test_undiscriminated_alternatives_are_the_output(self):
        appraisal = ClaimAppraisal(
            claim="these neurons are necessary for calling",
            alternatives=[
                Alternative(
                    explanation="the virus damaged the nearby laryngeal motor neurons",
                    discriminating_panels=["Extended Data Fig. 3"],
                    rebuttal="the ablation was counted and Amb was spared",
                ),
                Alternative(
                    explanation="the construct acts without Cre",
                    rebuttal="the serotype and injection site argue against it",
                ),
            ],
        )
        assert [a.explanation for a in appraisal.undiscriminated] == [
            "the construct acts without Cre"
        ]
        assert len(appraisal.discriminated) == 1

    def test_each_alternative_maps_to_a_discriminating_panel(self):
        alt = Alternative(
            explanation="a general arousal deficit",
            discriminating_panels=["Fig. 2f"],
            rebuttal="social approach was unchanged",
        )
        assert alt.discriminated
        assert alt.discriminating_panels == ["Fig. 2f"]

    def test_model_is_asked_for_alternatives_and_discriminators(self):
        """The system prompt must ask for the right thing, not a summary."""
        lowered = APPRAISAL_SYSTEM.lower()
        assert "alternative" in lowered
        assert "tells it apart" in lowered or "discriminat" in lowered
        assert "never say the paper is flawed" in lowered

    def test_findings_are_produced_for_every_rebutted_alternative(self):
        appraisal = Appraisal(
            paper_id="p",
            claims=[
                ClaimAppraisal(
                    claim="stimulation moved the animal's position estimate",
                    alternatives=[
                        Alternative(
                            explanation="the light itself is a cue",
                            rebuttal="a no-opsin arm saw the same light",
                        )
                    ],
                )
            ],
        )
        findings = appraisal.findings()
        assert len(findings) == 1
        assert "the light itself is a cue" in findings[0]


# --- 2. statistical design, not statistical reporting ------------------------


class TestStatisticalDesign:
    def test_separate_paired_tests_where_an_interaction_is_the_question(self):
        """Restrepo: "the right analysis is a group x time interaction"."""
        paper = paper_with(
            methods="Pre and post values were compared with a paired two-tailed "
            "t-test within each group. || Normality was assumed.",
            captions=("Paired two-tailed t-test, Pre versus Post, n = 7 mice per group.",),
        )
        issues = {f.issue for f in critique_statistics(paper)}
        assert StatIssue.SEPARATE_TESTS_NOT_INTERACTION in issues

        finding = next(
            f
            for f in critique_statistics(paper)
            if f.issue is StatIssue.SEPARATE_TESTS_NOT_INTERACTION
        )
        assert "interaction" in finding.what_would_settle_it

    def test_an_interaction_test_silences_that_finding(self):
        paper = paper_with(
            methods="A paired t-test was used within groups, and a two-way ANOVA "
            "tested the group x time interaction before and after treatment."
        )
        issues = {f.issue for f in critique_statistics(paper)}
        assert StatIssue.SEPARATE_TESTS_NOT_INTERACTION not in issues

    def test_no_finding_reports_a_p_value(self):
        """"P = 0.018" is not a finding; the design is."""
        paper = paper_with(
            methods="Groups were compared before and after with paired t-tests "
            "(P = 0.018, P = 0.053, P = 0.0014) in male mice."
        )
        for finding in critique_statistics(paper):
            assert "0.018" not in finding.detail
            assert "0.053" not in finding.detail

    def test_multiple_comparisons_without_a_correction(self):
        paper = paper_with(
            methods="We ran t-tests for each comparison. || Four comparisons were "
            "made across the figure using unpaired t-tests. || Further t-tests "
            "compared the remaining conditions."
        )
        assert StatIssue.MULTIPLE_COMPARISONS in {
            f.issue for f in critique_statistics(paper)
        }

    def test_a_named_correction_silences_it(self):
        paper = paper_with(
            methods="We ran t-tests for each comparison, with Bonferroni correction "
            "across the four comparisons. || Further t-tests used the same "
            "correction. || Wilcoxon tests were corrected likewise."
        )
        assert StatIssue.MULTIPLE_COMPARISONS not in {
            f.issue for f in critique_statistics(paper)
        }

    def test_pseudoreplication_when_n_counts_cells(self):
        paper = paper_with(
            captions=("Quantification of spine density, n = 45 cells, ***P < 0.001.",)
        )
        findings = critique_statistics(paper)
        issues = {f.issue for f in findings}
        assert StatIssue.PSEUDOREPLICATION in issues
        finding = next(f for f in findings if f.issue is StatIssue.PSEUDOREPLICATION)
        assert "experimental unit" in finding.detail

    def test_both_levels_reported_silences_pseudoreplication(self):
        paper = paper_with(
            captions=("n = 45 cells from 3 mice per group, mean of per-animal means.",)
        )
        assert StatIssue.PSEUDOREPLICATION not in {
            f.issue for f in critique_statistics(paper)
        }

    def test_normality_assumed_but_not_tested(self):
        paper = paper_with(
            methods="Data were assumed to be normally distributed, but this was not "
            "formally tested. A two-tailed t-test was used."
        )
        findings = critique_statistics(paper)
        finding = next(f for f in findings if f.issue is StatIssue.NORMALITY_ASSUMED)
        assert "assumed rather than tested" in finding.detail
        assert "rank-based" in finding.what_would_settle_it

    def test_a_normality_test_silences_it(self):
        paper = paper_with(
            methods="Normality was assessed with the Shapiro-Wilk test before each "
            "t-test."
        )
        assert StatIssue.NORMALITY_ASSUMED not in {
            f.issue for f in critique_statistics(paper)
        }

    def test_blinding_and_exclusions_when_unstated(self):
        paper = paper_with(methods="Mice were injected and tested after 28 days.")
        issues = {f.issue for f in critique_statistics(paper)}
        assert StatIssue.BLINDING_UNSTATED in issues
        assert StatIssue.EXCLUSIONS_UNSTATED in issues

    def test_blinding_and_exclusions_when_stated(self):
        paper = paper_with(
            methods="All scoring was done blind to group. || Two mice were excluded "
            "from the analysis for missed injections, by criteria set in advance."
        )
        issues = {f.issue for f in critique_statistics(paper)}
        assert StatIssue.BLINDING_UNSTATED not in issues
        assert StatIssue.EXCLUSIONS_UNSTATED not in issues

    def test_regression_to_the_mean_with_a_wide_baseline(self):
        paper = paper_with(
            methods="Pre-treatment call counts ranged from 100 to 600 per session. || "
            "Pre and post were compared with a paired t-test."
        )
        assert StatIssue.REGRESSION_TO_MEAN in {
            f.issue for f in critique_statistics(paper)
        }

    def test_effect_size_without_its_denominator(self):
        paper = paper_with(
            methods="Band intensity was normalised to the control lane and expressed "
            "as fold change."
        )
        findings = critique_statistics(paper)
        finding = next(
            f for f in findings if f.issue is StatIssue.EFFECT_SIZE_DENOMINATOR
        )
        assert "denominator" in finding.detail


# --- 3. never convert a null into evidence -----------------------------------


class TestNullIsNotEvidence:
    """The exact sentence we shipped: P = 0.053 at n = 7 read as a drift."""

    def test_the_actual_failure_is_caught(self):
        assert null_misread(
            "the control group drifts upward over the same period (P = 0.053)"
        )

    def test_either_word_order(self):
        assert null_misread("P = 0.053, so the control group increases slightly")

    def test_trend_toward_significance(self):
        assert null_misread("the effect showed a trend toward significance")
        assert null_misread("the difference was marginally significant")

    def test_a_significant_result_is_not_flagged(self):
        assert null_misread("the groups differed (P = 0.0014)") is None

    def test_reporting_a_null_as_a_null_is_fine(self):
        assert (
            null_misread("the test did not distinguish the groups (P = 0.4)") is None
        )

    def test_such_a_statement_cannot_leave_the_module(self):
        appraisal = Appraisal(
            paper_id="p",
            claims=[
                ClaimAppraisal(
                    claim="ablation abolished calling",
                    alternatives=[
                        Alternative(
                            explanation="the control group drifts upward anyway "
                            "(P = 0.053)",
                            rebuttal="the ablated group fell to zero",
                        )
                    ],
                )
            ],
        )
        statements = to_statements(appraisal)
        assert statements == []
        assert any("non-significant" in s for s in appraisal.suppressed)

    def test_the_model_is_told_not_to_do_it(self):
        assert "non-significant result is never evidence" in APPRAISAL_SYSTEM

    def test_a_null_alternative_from_the_model_is_dropped(self):
        client = FakeClient(
            alternatives(
                (
                    "the controls drift upward anyway (P = 0.053)",
                    [],
                    "the effect is near-total",
                )
            )
        )
        appraisal = appraise(
            paper_with(results="Mice were tested."),
            [Claim(id="c1", statement="ablation abolished calling")],
            client,
        )
        assert appraisal.claims[0].alternatives == []
        assert any("non-significant" in s for s in appraisal.suppressed)


# --- 4. flags, never verdicts ------------------------------------------------


class TestFlagsNotVerdicts:
    """Kappa 0.22-0.51 against expert reviewers. We flag; we do not rule."""

    @pytest.mark.parametrize(
        "text",
        [
            "this paper is flawed",
            "the analysis is invalid",
            "the conclusion is wrong",
            "the statistics are p-hacked",
            "this result disproves the model",
        ],
    )
    def test_verdict_language_is_caught(self, text):
        assert verdict_language(text)

    @pytest.mark.parametrize(
        "text",
        [
            "Worth checking: whether n counts animals or cells",
            "A reviewer would ask for a Cre-negative arm",
            "We could not tell which unit the test used",
        ],
    )
    def test_flag_language_passes(self, text):
        assert verdict_language(text) is None

    def test_a_verdict_cannot_leave_the_module(self):
        appraisal = Appraisal(
            paper_id="p",
            statistics=[],
            claims=[
                ClaimAppraisal(
                    claim="c",
                    alternatives=[
                        Alternative(
                            explanation="the analysis is invalid",
                            rebuttal="the authors disagree",
                        )
                    ],
                )
            ],
        )
        assert to_statements(appraisal) == []
        assert any("verdict language" in s for s in appraisal.suppressed)

    def test_a_verdict_from_the_model_is_dropped(self):
        client = FakeClient(
            alternatives(("the whole experiment is bogus", [], "they would disagree"))
        )
        appraisal = appraise(
            paper_with(results="Mice were tested."),
            [Claim(id="c1", statement="c")],
            client,
        )
        assert appraisal.claims[0].alternatives == []

    def test_undiscriminated_findings_are_phrased_as_questions(self):
        appraisal = Appraisal(
            paper_id="p",
            claims=[
                ClaimAppraisal(
                    claim="the neurons issue the command moment to moment",
                    alternatives=[
                        Alternative(
                            explanation="a circuit that lost 90% of a cell type a "
                            "month ago has reorganised",
                            rebuttal="the optogenetic result acts in milliseconds",
                        )
                    ],
                )
            ],
        )
        finding = appraisal.findings()[0]
        assert finding.startswith("Worth checking")
        assert "nothing in the paper separates" in finding


# --- 5. every critique considers the obvious rebuttal ------------------------


class TestRebuttalRequired:
    """The place-cell critique argued against the title and missed that the
    panel is equally consistent with the authors' own account."""

    def test_an_alternative_without_a_rebuttal_is_not_shown(self):
        appraisal = Appraisal(
            paper_id="p",
            claims=[
                ClaimAppraisal(
                    claim="the title overclaims",
                    alternatives=[
                        Alternative(
                            explanation="panel J shows reward-zone licking falls",
                            discriminating_panels=["Fig. 2J"],
                        )
                    ],
                )
            ],
        )
        assert appraisal.findings() == []
        assert any("no rebuttal" in s for s in appraisal.suppressed)

    def test_a_half_raised_caveat_never_becomes_a_statement(self):
        appraisal = Appraisal(
            paper_id="p",
            claims=[
                ClaimAppraisal(
                    claim="c",
                    alternatives=[Alternative(explanation="sorting trap", rebuttal="")],
                )
            ],
        )
        assert to_statements(appraisal) == []

    def test_the_rebuttal_appears_in_the_finding(self):
        """The real rebuttal: licking less at the true zone is predicted."""
        appraisal = Appraisal(
            paper_id="p",
            claims=[
                ClaimAppraisal(
                    claim="stimulation moved the animal's position estimate",
                    alternatives=[
                        Alternative(
                            explanation="stimulation simply adds licking",
                            discriminating_panels=["Fig. 2J"],
                            rebuttal="if the mouse behaves as though already at the "
                            "reward, licking less at the true zone is predicted by "
                            "the authors' account",
                        )
                    ],
                )
            ],
        )
        finding = appraisal.findings()[0]
        assert "predicted by the authors' account" in finding

    def test_the_model_is_told_to_give_the_authors_side(self):
        assert "strongest answer the authors would give" in APPRAISAL_SYSTEM
        assert "one-sided objection" in APPRAISAL_SYSTEM.lower()

    def test_a_model_alternative_with_an_empty_rebuttal_is_dropped(self):
        client = FakeClient(alternatives(("the light is a cue", ["Fig. 2J"], "   ")))
        appraisal = appraise(
            paper_with(results="Mice were tested."),
            [Claim(id="c1", statement="c")],
            client,
        )
        assert appraisal.claims[0].alternatives == []
        assert any("half-raised caveat" in s for s in appraisal.suppressed)


# --- 6. read the Discussion before criticising -------------------------------


class TestReadTheDiscussionFirst:
    """Our critique said "we cannot tell how the authors addressed this" while
    the Discussion addressed it directly."""

    def test_the_discussion_is_searched(self):
        paper = paper_with(
            discussion="We validated by immunohistochemistry that C1V1 is "
            "predominantly expressed in excitatory pyramidal cells. || Mice were "
            "housed in groups."
        )
        hits = discussion_mentions(
            paper, "the opsin may not be restricted to excitatory pyramidal cells"
        )
        assert hits
        assert "immunohistochemistry" in hits[0][1]

    def test_an_addressed_alternative_is_attributed_to_the_authors(self):
        paper = paper_with(
            discussion="Some targeted cells might encode reward rather than place, "
            "and we estimate only one or two reward-coding neurons were activated."
        )
        appraisal = Appraisal(
            paper_id="p",
            claims=[
                ClaimAppraisal(
                    claim="place-cell activity is read out for behaviour",
                    alternatives=[
                        Alternative(
                            explanation="targeted cells might encode reward rather "
                            "than place",
                            rebuttal="the authors estimate only one or two such cells",
                        )
                    ],
                )
            ],
        )
        check_against_discussion(appraisal, paper)
        alt = appraisal.claims[0].alternatives[0]
        assert alt.addressed_by_authors
        assert alt.author_span_ids == ["discussion-0"]
        assert appraisal.findings()[0].startswith("The authors raise this themselves")

    def test_a_statistical_finding_the_authors_raise_is_attributed_to_them(self):
        paper = paper_with(
            methods="A paired t-test compared values before and after treatment.",
            discussion="We note that normality was assumed for these parametric "
            "tests and was not formally tested, which is a limitation.",
        )
        appraisal = Appraisal(paper_id="p", statistics=critique_statistics(paper))
        check_against_discussion(appraisal, paper)
        normality = next(
            f for f in appraisal.statistics if f.issue is StatIssue.NORMALITY_ASSUMED
        )
        assert normality.addressed_by_authors

    def test_an_unaddressed_point_stays_ours(self):
        paper = paper_with(discussion="The circuit is conserved across species.")
        appraisal = Appraisal(
            paper_id="p",
            claims=[
                ClaimAppraisal(
                    claim="c",
                    alternatives=[
                        Alternative(
                            explanation="the virus damaged nearby laryngeal "
                            "motor neurons",
                            rebuttal="the neighbouring region was counted",
                        )
                    ],
                )
            ],
        )
        check_against_discussion(appraisal, paper)
        assert appraisal.claims[0].alternatives[0].addressed_by_authors is None

    def test_a_missing_discussion_is_recorded_as_our_gap(self):
        paper = paper_with(results="Mice were tested.")
        appraisal = Appraisal(paper_id="p")
        check_against_discussion(appraisal, paper)
        assert any("our gap, not theirs" in n for n in appraisal.notes)

    def test_appraise_always_checks_the_discussion(self):
        paper = paper_with(
            results="Mice were tested.",
            discussion="We acknowledge that the construct could act without Cre "
            "recombinase in a small number of cells.",
        )
        client = FakeClient(
            alternatives(
                (
                    "the construct could act without Cre recombinase",
                    [],
                    "the serotype argues against it",
                )
            )
        )
        appraisal = appraise(
            paper, [Claim(id="c1", statement="ablation was specific")], client
        )
        assert appraisal.claims[0].alternatives[0].addressed_by_authors


# --- 7. the three-way control checklist --------------------------------------


class TestControlChecklist:
    """A PI's question was unscoreable because the format could not express
    "absent from the paper" versus "we did not look"."""

    def test_the_three_statuses_are_distinct(self):
        assert ControlStatus.PRESENT.is_about_the_paper
        assert ControlStatus.ABSENT_IN_PAPER.is_about_the_paper
        assert not ControlStatus.NOT_CHECKED.is_about_the_paper

    def test_a_table_style_guide_is_parsed(self):
        guide = parse_guide(GUIDES / "western_blot.md")
        assert guide.guide_id == "western_blot"
        assert len(guide.controls) >= 5
        joined = " ".join(guide.control_names).lower()
        assert "loading control" in joined

    def test_a_bullet_style_guide_is_parsed(self):
        """Half the guides use bullets, not a table. Both must be read."""
        guide = parse_guide(GUIDES / "bar_dot_plot.md")
        assert len(guide.controls) >= 4
        joined = " ".join(guide.control_names).lower()
        assert "littermate" in joined or "vehicle" in joined

    def test_every_shipped_guide_yields_controls(self):
        """A guide we cannot parse is a checklist we silently skip."""
        for path in sorted(GUIDES.glob("*.md")):
            guide = parse_guide(path)
            assert guide.controls, f"no controls parsed from {path.name}"

    def test_consequence_bullets_are_not_scored_as_controls(self):
        """bar_dot_plot ends its control list with "If any of these are
        absent, ...", which is a consequence, not a control. Scoring it
        produced "absent in paper: If any of these are absent"."""
        for path in sorted(GUIDES.glob("*.md")):
            for name in parse_guide(path).control_names:
                assert not name.lower().startswith(
                    ("if ", "when ", "without ", "otherwise")
                ), f"{path.name}: {name!r} is a consequence, not a control"

    def test_a_present_control_is_marked_present_with_its_span(self):
        guide = load_guide("western_blot", guides_dir=GUIDES)
        paper = paper_with(
            methods="Membranes were probed for GAPDH as a loading control on the "
            "same membrane, with molecular-weight markers shown."
        )
        checks = check_controls(paper, guide)
        loading = next(c for c in checks if "loading control" in c.control.lower())
        assert loading.status is ControlStatus.PRESENT
        assert loading.span_ids

    def test_a_control_the_paper_lacks_is_absent_not_unchecked(self):
        guide = load_guide("western_blot", guides_dir=GUIDES)
        paper = paper_with(methods="Lysates were run on a gel and transferred.")
        checks = check_controls(paper, guide)
        assert all(c.status is ControlStatus.ABSENT_IN_PAPER for c in checks)
        assert "we searched" in checks[0].describe()

    def test_with_nothing_to_search_everything_is_not_checked(self):
        guide = load_guide("western_blot", guides_dir=GUIDES)
        paper = paper_with(methods="Lysates were run on a gel.")
        checks = check_controls(paper, guide, checked=False)
        assert all(c.status is ControlStatus.NOT_CHECKED for c in checks)
        assert checks[0].describe().endswith("not checked")

    def test_what_we_searched_for_is_recorded(self):
        """"Not checked" has to be auditable, or it is just a shrug."""
        guide = load_guide("western_blot", guides_dir=GUIDES)
        paper = paper_with(methods="Lysates were run on a gel.")
        checks = check_controls(paper, guide)
        assert any(c.searched_for for c in checks)

    def test_a_panel_type_with_no_guide_is_recorded_not_skipped(self):
        checks, notes = checklist_pass(
            paper_with(methods="x"), ["no_such_type"], guides_dir=GUIDES
        )
        assert checks == []
        assert any("no reading guide" in n for n in notes)

    def test_the_checklist_recovers_what_our_critique_missed(self):
        """Restrepo found the guides contain, verbatim, our omissions."""
        guide = load_guide("bar_dot_plot", guides_dir=GUIDES)
        joined = " ".join(c.lower() for c in guide.control_names)
        assert "blinding" in joined
        assert "littermate" in joined

    def test_a_control_stated_in_the_papers_own_words_is_present(self):
        """The guide says "Blinding and randomisation statements"; the paper
        says "a blinded experimenter" and "mice were randomized". Matching the
        guide's phrasing called both absent in a paper that states both, which
        is a confident false claim about the paper."""
        guide = load_guide("bar_dot_plot", guides_dir=GUIDES)
        paper = paper_with(
            methods="All syllables were examined by a blinded experimenter. || "
            "Mice were randomized to ablation or control groups."
        )
        checks = check_controls(paper, guide)
        blinding = next(c for c in checks if "blinding" in c.control.lower())
        assert blinding.status is ControlStatus.PRESENT
        assert blinding.span_ids

    def test_two_separate_sentences_can_satisfy_one_control(self):
        """"Blinding and randomisation" is two things; papers state them apart."""
        guide = load_guide("bar_dot_plot", guides_dir=GUIDES)
        together = paper_with(
            methods="Scoring was blinded and treatment was randomized."
        )
        apart = paper_with(
            methods="Scoring was blinded. || Treatment was randomized."
        )
        for paper in (together, apart):
            blinding = next(
                c
                for c in check_controls(paper, guide)
                if "blinding" in c.control.lower()
            )
            assert blinding.status is ControlStatus.PRESENT

    def test_one_generic_word_does_not_tick_a_control(self):
        """A false tick is the error a reader called the most dangerous thing
        in either document, because the surrounding honesty trains trust."""
        guide = load_guide("bar_dot_plot", guides_dir=GUIDES)
        paper = paper_with(
            methods="Mice were randomized to cages for housing; no treatment "
            "groups were assigned."
        )
        blinding = next(
            c for c in check_controls(paper, guide) if "blinding" in c.control.lower()
        )
        assert blinding.status is ControlStatus.ABSENT_IN_PAPER

    def test_absent_and_unchecked_produce_different_statements(self):
        guide = load_guide("western_blot", guides_dir=GUIDES)
        paper = paper_with(methods="Lysates were run on a gel.")
        absent = Appraisal(paper_id="p", controls=check_controls(paper, guide))
        unchecked = Appraisal(
            paper_id="p", controls=check_controls(paper, guide, checked=False)
        )
        absent_text = " ".join(s.text for s in to_statements(absent))
        unchecked_text = " ".join(s.text for s in to_statements(unchecked))
        assert "did not find it in the text we hold" in absent_text
        assert "gap in our reading, not a statement about the paper" in unchecked_text


# --- 8. load-bearing supplements ---------------------------------------------


class TestLoadBearingSupplements:
    """The word "targeted" in a Cell title rested entirely on S1I-M, which no
    main panel points at."""

    @pytest.mark.parametrize(
        "text",
        [
            "precision of the aiming (Figure S1I)",
            "shown in Supplementary Figure 4",
            "see Extended Data Fig. 3",
            "quantified in Supplementary Table 2",
        ],
    )
    def test_supplementary_references_are_found(self, text):
        assert supplement_references(text)

    @pytest.mark.parametrize(
        "text",
        ["see Figures 1D", "as in Figures 1E and 2A", "Fig. 3C shows the effect"],
    )
    def test_a_plural_main_figure_is_not_a_supplement(self, text):
        """"Figures 1D" is a main panel. Reading the plural s as the S of "S1"
        reported a main panel as a hidden dependency, which is a false tick."""
        assert supplement_references(text) == []

    def test_a_real_supplement_beside_a_main_figure_is_still_found(self):
        """The same sentence that broke it: both references, scored correctly."""
        assert supplement_references("see Figures 1D and Figure S1I-M") == [
            "Figure S1I-M"
        ]

    def test_a_supplement_no_main_panel_points_at_is_flagged(self):
        paper = paper_with(
            results="The precision of the aiming is shown in Figure S1I-M. || "
            "Licking increased at the stimulation point.",
            captions=("Figure 2. Stimulation of reward place cells. Related to Figure 1.",),
            supplementary=("Figure S1",),
        )
        claim = Claim(
            id="c1",
            statement="stimulation was targeted to reward place cells",
            supporting_span_ids=["results-0"],
        )
        deps = find_load_bearing_supplements(paper, [claim])
        assert len(deps) == 1
        assert deps[0].hidden
        assert not deps[0].read_by_us

    def test_a_cross_referenced_supplement_is_not_flagged_as_hidden(self):
        paper = paper_with(
            results="Ablation efficiency is in Extended Data Fig. 3.",
            captions=("Figure 2. Ablation. See Extended Data Fig. 3 for counts.",),
        )
        claim = Claim(
            id="c1",
            statement="the ablation was selective",
            supporting_span_ids=["results-0"],
        )
        deps = find_load_bearing_supplements(paper, [claim])
        assert deps and deps[0].cross_referenced
        assert not deps[0].hidden

    def test_the_hidden_dependency_reaches_the_reader(self):
        appraisal = Appraisal(
            paper_id="p",
            supplements=find_load_bearing_supplements(
                paper_with(
                    results="The aiming precision is in Figure S1I.",
                    captions=("Figure 2. Stimulation.",),
                ),
                [
                    Claim(
                        id="c1",
                        statement="stimulation was targeted",
                        supporting_span_ids=["results-0"],
                    )
                ],
            ),
        )
        finding = appraisal.findings()[0]
        assert "no main-figure panel cross-references" in finding
        statements = to_statements(appraisal)
        assert statements and statements[0].evidence is Evidence.ASSESSMENT

    def test_an_available_supplement_is_marked_read(self):
        paper = paper_with(
            results="Counts are in Extended Data Fig. 3.",
            captions=("Figure 2.",),
        )
        paper.supplementary[:] = [
            SupplementaryItem(label="Extended Data Fig. 3", available=True)
        ]
        deps = find_load_bearing_supplements(
            paper, [Claim(id="c1", statement="c", supporting_span_ids=["results-0"])]
        )
        assert deps[0].read_by_us


# --- 9. output passes the verifier -------------------------------------------


class TestOutput:
    def test_every_statement_is_labelled_as_our_assessment(self):
        appraisal = Appraisal(
            paper_id="p",
            claims=[
                ClaimAppraisal(
                    claim="c",
                    claim_span_ids=["results-0"],
                    alternatives=[
                        Alternative(explanation="an arousal deficit", rebuttal="r")
                    ],
                )
            ],
            statistics=[],
        )
        statements = to_statements(appraisal)
        assert statements
        assert all(s.evidence is Evidence.ASSESSMENT for s in statements)

    def test_output_passes_the_verifier(self):
        paper = paper_with(
            results="Ablation abolished calling in male mice (n = 7).",
            methods="A paired two-tailed t-test compared values before and after "
            "treatment. All scoring was done blind to group, and two mice were "
            "excluded by criteria set in advance.",
        )
        appraisal = Appraisal(
            paper_id="test",
            claims=[
                ClaimAppraisal(
                    claim="these neurons are necessary for calling",
                    claim_span_ids=["results-0"],
                    alternatives=[
                        Alternative(
                            explanation="a laryngeal or respiratory deficit",
                            rebuttal="social approach was unchanged",
                        )
                    ],
                )
            ],
            statistics=critique_statistics(paper),
        )
        statements = to_statements(appraisal)
        assert statements
        result = verify(statements, paper)
        assert result.ok, result.summary()

    def test_assessments_are_not_dropped_for_scope_or_numbers(self):
        """ASSESSMENT is not is_from_paper, so those checks must not fire."""
        paper = paper_with(results="Ablation abolished calling in male mice (n = 7).")
        appraisal = Appraisal(
            paper_id="test",
            claims=[
                ClaimAppraisal(
                    claim="ablation abolished calling",
                    claim_span_ids=["results-0"],
                    alternatives=[
                        Alternative(
                            explanation="reorganisation over 28 days",
                            rebuttal="the optogenetic result acts in milliseconds",
                        )
                    ],
                )
            ],
        )
        result = verify(to_statements(appraisal), paper)
        assert result.ok
        assert not result.dropped


# --- 10. appraise() end to end -----------------------------------------------


class TestAppraiseEndToEnd:
    def test_the_full_pass_produces_all_four_parts(self):
        paper = paper_with(
            results="The precision of the aiming is in Figure S1I. || Licking "
            "increased at the stimulation point in n = 21 sessions.",
            methods="Values before and after were compared with a paired t-test.",
            discussion="We note the targeted cells might encode reward rather than "
            "place.",
            captions=("Figure 2. Stimulation of reward place cells.",),
        )
        client = FakeClient(
            alternatives(
                (
                    "the targeted cells might encode reward rather than place",
                    [],
                    "they estimate one or two such cells",
                ),
                (
                    "the light itself is the cue",
                    ["Fig. 2A"],
                    "a no-opsin arm saw the same light",
                ),
            )
        )
        appraisal = appraise(
            paper,
            [
                Claim(
                    id="c1",
                    statement="stimulation was targeted to reward place cells",
                    supporting_span_ids=["results-0"],
                )
            ],
            client,
            panel_types=["bar_dot_plot"],
            guides_dir=GUIDES,
        )

        assert len(appraisal.claims[0].alternatives) == 2
        assert appraisal.statistics
        assert appraisal.controls
        assert any(d.hidden for d in appraisal.supplements)
        assert appraisal.claims[0].alternatives[0].addressed_by_authors
        assert "alternatives nothing in the paper discriminates" in appraisal.summary()

    def test_the_client_is_given_the_appraisal_system_prompt(self):
        client = FakeClient()
        appraise(paper_with(results="x"), [Claim(id="c1", statement="c")], client)
        assert client.systems == [APPRAISAL_SYSTEM]
        assert client.schemas == [APPRAISAL_SCHEMA]
        assert client.tasks and client.tasks[0] is not None

    def test_a_plan_object_is_accepted_as_well_as_a_paper(self):
        paper = paper_with(results="Mice were tested.")

        class FakePlan:
            def __init__(self, paper):
                self.paper = paper
                self.figures = []

        appraisal = appraise(
            FakePlan(paper), [Claim(id="c1", statement="c")], FakeClient()
        )
        assert appraisal.paper_id == "test"

    def test_no_panel_types_is_recorded_as_our_gap(self):
        appraisal = appraise(
            paper_with(results="x"), [Claim(id="c1", statement="c")], FakeClient()
        )
        assert any("our gap, not the paper's" in n for n in appraisal.notes)

    def test_nothing_reaches_the_reader_unfiltered(self):
        """A model reply that breaks every rule produces no findings at all."""
        client = FakeClient(
            alternatives(
                ("this paper is flawed", [], "no"),
                ("the controls trend toward significance", [], "no"),
                ("a real alternative", [], ""),
            )
        )
        appraisal = appraise(
            paper_with(results="Mice were tested."),
            [Claim(id="c1", statement="c")],
            client,
        )
        assert appraisal.claims[0].alternatives == []
        assert len(appraisal.suppressed) == 3
