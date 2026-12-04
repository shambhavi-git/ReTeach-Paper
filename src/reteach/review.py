"""The reviewer's eye: flags worth checking, never verdicts.

This is the module the gold-standard reviews were hardest on, and every rule
here is a repair of a specific failure that three readers found in critiques
written by hand, with unlimited time and no pipeline.

What a critique is, and is not
------------------------------
A PI reviewer was explicit that a *scope list* is not an appraisal. "Male
mice, n = 7" tells a reader nothing they could not read off the legend. An
appraisal enumerates the **alternative explanations** for a claim, says which
**panel discriminates** each one, and names the ones that **nothing in the
paper discriminates**. The last group is the whole value of the exercise.

Likewise a statistics critique is about **design**, not reporting. "They ran
two paired tests instead of a group x time interaction" is a finding. "P =
0.018" is a number, and the verifier already handles numbers.

The five failures this module is built around
---------------------------------------------
1. **One-sided scepticism.** The place-cell critique argued a panel
   contradicted the paper's title and never noticed the panel is equally
   consistent with the authors' own account. So every alternative carries a
   ``rebuttal`` and no finding is emitted without one.
2. **Criticising without reading the Discussion.** A critique said "we cannot
   tell how the authors addressed this" when the Discussion was in hand and
   addressed it directly. So :func:`appraise` searches the Discussion for
   every concern it raises and downgrades the ones the authors already make.
3. **Converting a null into evidence.** A control group was said to "drift
   upward" from P = 0.053 at n = 7. So :func:`null_misread` is a check, not
   advice, and such a statement cannot leave this module.
4. **A format that could not say "absent".** A PI's question was unscoreable
   because the output could not distinguish "the paper does not have this
   control" from "we did not look". So :class:`ControlStatus` has three
   values and ``NOT_CHECKED`` is the default.
5. **Verdicts from weak agreement.** Automated appraisal agrees with expert
   reviewers only weakly (kappa 0.22-0.51). So the output type is a *flag*
   with a reason, and :func:`to_statements` refuses verdict language before
   the verifier ever sees it.

Everything leaves here as :class:`~reteach.verify.Statement` with
``Evidence.ASSESSMENT``, so our judgements can never be confused with the
paper's claims.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Iterable, Optional, Protocol, Sequence, runtime_checkable

from .model import Paper, SectionKind
from .verify import Evidence, Statement

# --- interfaces owned by llm.py and analysis.py -----------------------------
# Both are imported, with a structural fallback so this module still imports,
# tests and runs if either is absent.

try:  # pragma: no cover - the real client
    from .llm import ModelClient, Task  # type: ignore

    _TASK_REVIEWER_PASS: Any = Task.REVIEWER_PASS
except ImportError:  # pragma: no cover

    @runtime_checkable
    class ModelClient(Protocol):  # type: ignore[no-redef]
        """The part of the model interface this module uses."""

        def complete_json(self, prompt: str, **kwargs: Any) -> Any:
            ...

    _TASK_REVIEWER_PASS = "reviewer_pass"


try:  # pragma: no cover - the real claim
    from .analysis import ArgumentMap, Claim  # type: ignore
except ImportError:  # pragma: no cover
    ArgumentMap = None  # type: ignore[assignment]

    @dataclass
    class Claim:  # type: ignore[no-redef]
        """Mirrors analysis.Claim for standalone use."""

        id: str = ""
        statement: str = ""
        question: str = ""
        panel_refs: list[str] = field(default_factory=list)
        supporting_span_ids: list[str] = field(default_factory=list)
        depends_on: list[str] = field(default_factory=list)
        supplements_needed: list[str] = field(default_factory=list)
        kind: str = "other"


# --- the three-way control status -------------------------------------------


class ControlStatus(str, Enum):
    """Whether a guide's required control is in the paper.

    The middle and last values are the point. A PI reported that his question
    could not be scored because the format collapsed "the paper does not
    contain this" into "we did not look for it". They are completely different
    statements: the first is about the paper, the second about us.
    """

    PRESENT = "present"
    ABSENT_IN_PAPER = "absent in paper"
    NOT_CHECKED = "not checked"

    @property
    def is_about_the_paper(self) -> bool:
        """True when this says something about the paper rather than about us."""
        return self is not ControlStatus.NOT_CHECKED


@dataclass
class ControlCheck:
    """One row of a figure guide's control table, checked against the paper."""

    control: str
    status: ControlStatus = ControlStatus.NOT_CHECKED
    why_it_matters: str = ""
    if_absent: str = ""
    #: Spans that showed the control is present, or showed we searched.
    span_ids: list[str] = field(default_factory=list)
    #: What we searched for, so "not checked" can be audited.
    searched_for: list[str] = field(default_factory=list)
    guide_id: str = ""

    def describe(self) -> str:
        if self.status is ControlStatus.PRESENT:
            return f"{self.control}: present in the paper"
        if self.status is ControlStatus.ABSENT_IN_PAPER:
            return f"{self.control}: we searched the text we hold and did not find it"
        return f"{self.control}: not checked"


# --- alternatives and the evidence that discriminates them ------------------


@dataclass
class Alternative:
    """One rival explanation for a claim, and what would tell it apart.

    ``rebuttal`` is required in spirit and enforced in
    :meth:`Appraisal.findings`: an alternative with no stated rebuttal is a
    half-raised caveat, which a reader review found to be worse than no caveat
    at all, because it leaves an actively wrong belief behind a feeling of
    appropriate caution.
    """

    explanation: str
    #: Panels that distinguish this alternative from the paper's reading.
    discriminating_panels: list[str] = field(default_factory=list)
    #: Spans supporting the discrimination, or the authors' own treatment.
    span_ids: list[str] = field(default_factory=list)
    #: The strongest answer an author would give. Never optional in practice.
    rebuttal: str = ""
    #: Set when the Discussion raises this itself; holds the authors' words.
    addressed_by_authors: Optional[str] = None
    author_span_ids: list[str] = field(default_factory=list)

    @property
    def discriminated(self) -> bool:
        return bool(self.discriminating_panels)

    @property
    def has_rebuttal(self) -> bool:
        return bool(self.rebuttal.strip())


@dataclass
class ClaimAppraisal:
    """Alternatives for one claim, mapped to what discriminates them."""

    claim: str
    claim_span_ids: list[str] = field(default_factory=list)
    alternatives: list[Alternative] = field(default_factory=list)

    @property
    def undiscriminated(self) -> list[Alternative]:
        """Alternatives nothing in the paper tells apart.

        This list is the appraisal. Everything else is bookkeeping.
        """
        return [a for a in self.alternatives if not a.discriminated]

    @property
    def discriminated(self) -> list[Alternative]:
        return [a for a in self.alternatives if a.discriminated]


# --- statistical design -----------------------------------------------------


class StatIssue(str, Enum):
    """Design problems worth raising. Each is a question, not a verdict."""

    SEPARATE_TESTS_NOT_INTERACTION = "separate tests instead of an interaction"
    MULTIPLE_COMPARISONS = "multiple comparisons without correction"
    PSEUDOREPLICATION = "n may not be the experimental unit"
    NORMALITY_ASSUMED = "normality assumed, not tested"
    BLINDING_UNSTATED = "blinding not stated"
    EXCLUSIONS_UNSTATED = "exclusions not stated"
    REGRESSION_TO_MEAN = "regression to the mean not addressed"
    EFFECT_SIZE_DENOMINATOR = "effect size without its denominator"
    TEST_CHOICE = "test choice for this data type"
    NULL_AS_EVIDENCE = "a non-significant result read as a direction"


@dataclass
class StatFinding:
    """One statistical *design* observation.

    ``what_would_settle_it`` keeps this a flag rather than a verdict: it says
    what analysis or statement would answer the question, which is what a
    reviewer writes and what an author can act on.
    """

    issue: StatIssue
    detail: str
    span_ids: list[str] = field(default_factory=list)
    what_would_settle_it: str = ""
    addressed_by_authors: Optional[str] = None
    author_span_ids: list[str] = field(default_factory=list)


# --- supplements ------------------------------------------------------------


@dataclass
class SupplementDependency:
    """A main claim that rests on supplementary material.

    ``cross_referenced`` is the interesting field. In the place-cell paper the
    word "targeted" in the title rested entirely on Supplementary Fig. S1I-M,
    and S1's own caption says "Related to Figure 1", so a reader following the
    paper's pointers would never reach it. A reader review called that the best
    thing in the file, and it is a mechanical check.
    """

    label: str
    supports: str
    claim_span_ids: list[str] = field(default_factory=list)
    cross_referenced: bool = True
    read_by_us: bool = False
    load_bearing: bool = True

    @property
    def hidden(self) -> bool:
        """Load-bearing and not pointed to from the main text."""
        return self.load_bearing and not self.cross_referenced


# --- the appraisal ----------------------------------------------------------


@dataclass
class Appraisal:
    """Everything the reviewer's eye produced for one paper.

    Nothing here is a conclusion about the paper's quality. Every item is
    phrased as something worth checking, with the reason attached, because
    automated appraisal agrees with expert reviewers only weakly.
    """

    paper_id: str
    claims: list[ClaimAppraisal] = field(default_factory=list)
    statistics: list[StatFinding] = field(default_factory=list)
    controls: list[ControlCheck] = field(default_factory=list)
    supplements: list[SupplementDependency] = field(default_factory=list)
    #: Things we refused to say, and why. Shown to developers, not readers.
    suppressed: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    # -- the parts a reader sees ---------------------------------------------

    def findings(self) -> list[str]:
        """Flags, in reader-facing words.

        An alternative with no rebuttal is dropped here rather than shown. A
        half-raised caveat was found to be worse than none: it leaves the
        reader with a wrong belief and a feeling of due caution.
        """
        out: list[str] = []
        for appraisal in self.claims:
            for alt in appraisal.alternatives:
                if not alt.has_rebuttal:
                    self.suppressed.append(
                        f"alternative with no rebuttal considered: {alt.explanation}"
                    )
                    continue
                out.append(_phrase_alternative(appraisal, alt))
        for finding in self.statistics:
            out.append(_phrase_stat(finding))
        for dep in self.supplements:
            if dep.hidden:
                out.append(
                    f"Worth checking: {dep.supports} rests on {dep.label}, which no "
                    f"main-figure panel cross-references, so a reader following the "
                    f"paper's own pointers would not reach it."
                )
        return out

    def unchecked_controls(self) -> list[ControlCheck]:
        return [c for c in self.controls if c.status is ControlStatus.NOT_CHECKED]

    def absent_controls(self) -> list[ControlCheck]:
        return [c for c in self.controls if c.status is ControlStatus.ABSENT_IN_PAPER]

    def summary(self) -> str:
        undis = sum(len(c.undiscriminated) for c in self.claims)
        return (
            f"{self.paper_id}: {len(self.claims)} claims appraised, "
            f"{undis} alternatives nothing in the paper discriminates; "
            f"{len(self.statistics)} statistical design questions; "
            f"{len(self.absent_controls())} controls absent and "
            f"{len(self.unchecked_controls())} not checked; "
            f"{sum(1 for d in self.supplements if d.hidden)} load-bearing "
            f"supplements with no cross-reference"
        )


# --- language rules ---------------------------------------------------------

#: Words that turn a flag into a verdict. Banned in anything we emit.
VERDICT_LANGUAGE = re.compile(
    r"\b(flawed|fatally|invalid|invalidates?|wrong|bogus|junk|unsound|"
    r"p-?hack(?:ed|ing)?|fraud(?:ulent)?|should be retracted|"
    r"the (?:paper|study|result|finding)s? (?:is|are) (?:not |un)?reliable|"
    r"this (?:does not|doesn't) (?:hold|work)|cannot be believed|"
    r"disproves?|refutes?)\b",
    re.I,
)

#: Hedges that make a finding a question rather than a ruling.
_FLAG_OPENERS = (
    "worth checking",
    "a reviewer would ask",
    "one thing to check",
    "we could not tell",
)

#: Reading a non-significant result as a direction. The exact error we made.
_NULL_DIRECTION = re.compile(
    r"\b(?:p|P)\s*[=≈]\s*0?\.(?:0[5-9]|[1-9])\d*\b[^.]{0,120}?"
    r"\b(?:drift(?:s|ed|ing)?|trend(?:s|ed|ing)?|increas\w+|decreas\w+|"
    r"rise[sn]?|fall[sn]?|upward|downward|toward)\b"
    r"|\b(?:drift(?:s|ed|ing)?|trend(?:s|ed|ing)?|increas\w+|decreas\w+|"
    r"rise[sn]?|fall[sn]?|upward|downward)\b[^.]{0,120}?"
    r"\b(?:p|P)\s*[=≈]\s*0?\.(?:0[5-9]|[1-9])\d*\b",
    re.I,
)

#: "Trending toward significance" and friends, with no number attached.
_TREND_TOWARD = re.compile(
    r"\btrend(?:s|ed|ing)?\s+(?:toward|towards)\s+significan\w+"
    r"|\b(?:approach\w+|near(?:ly|ing)?)\s+significan\w+"
    r"|\bmarginally significant\b",
    re.I,
)


def null_misread(text: str) -> Optional[str]:
    """Is this statement reading a non-significant result as a direction?

    We wrote "the control group drifts upward" from P = 0.053 at n = 7. A
    non-significant result is not evidence of direction, and this is the check
    that stops it leaving the module rather than advice that it should not.
    """
    if _TREND_TOWARD.search(text):
        return (
            "describes a non-significant result as a trend toward significance; "
            "a p-value above the threshold is not evidence of direction"
        )
    if _NULL_DIRECTION.search(text):
        return (
            "reads a direction out of a non-significant result; the test did not "
            "distinguish this from no change"
        )
    return None


def verdict_language(text: str) -> Optional[str]:
    """Is this a ruling rather than a flag?"""
    match = VERDICT_LANGUAGE.search(text)
    if match:
        return (
            f"verdict language {match.group(0)!r}; automated appraisal agrees with "
            "expert reviewers only weakly, so we flag and explain rather than rule"
        )
    return None


def _as_flag(text: str) -> str:
    """Make sure a finding reads as a question worth asking."""
    lowered = text.lstrip().lower()
    if any(lowered.startswith(opener) for opener in _FLAG_OPENERS):
        return text
    return f"Worth checking: {text[0].lower()}{text[1:]}" if text else text


def _phrase_alternative(appraisal: ClaimAppraisal, alt: Alternative) -> str:
    claim = appraisal.claim.rstrip(".")
    if alt.addressed_by_authors:
        return (
            f"The authors raise this themselves: {alt.explanation} could also explain "
            f'"{claim}". Their Discussion answers it: {alt.addressed_by_authors}'
        )
    if alt.discriminated:
        panels = ", ".join(alt.discriminating_panels)
        return (
            f'Alternative to "{claim}": {alt.explanation}. '
            f"Panel {panels} tells the two apart. "
            f"Against that alternative: {alt.rebuttal}"
        )
    return _as_flag(
        f'nothing in the paper separates "{claim}" from {alt.explanation.rstrip(".")}. '
        f"The authors' side of it: {alt.rebuttal}"
    )


def _sentence(text: str) -> str:
    """Capitalise a fragment so two of them read as two sentences."""
    text = text.strip()
    return f"{text[0].upper()}{text[1:]}" if text else text


def _phrase_stat(finding: StatFinding) -> str:
    if finding.addressed_by_authors:
        return (
            f"The authors raise this themselves: {finding.detail.rstrip('.')}. "
            f"They write: {finding.addressed_by_authors}"
        )
    text = _as_flag(finding.detail)
    if finding.what_would_settle_it:
        text = f"{text.rstrip('.')}. {_sentence(finding.what_would_settle_it)}"
    return text


# --- reading the Discussion before criticising ------------------------------

_STOPWORDS = frozenset(
    """a an and are as at be because been but by can could did do does for from had has
    have how if in into is it its may might more most no not of on or our over same she
    so some such than that the their them then there these they this those to under
    very was we were what when where which while who why will with would you your
    between during both each few other than once only own too s t""".split()
)


def _content_words(text: str) -> set[str]:
    return {
        w
        for w in re.findall(r"[a-z][a-z0-9-]{2,}", text.lower())
        if w not in _STOPWORDS
    }


def discussion_mentions(
    paper: Paper, concern: str, *, threshold: float = 0.34
) -> list[tuple[str, str]]:
    """Discussion sentences that already raise this concern.

    Returns ``(span_id, text)`` pairs. A critique that says "we cannot tell how
    the authors addressed this" while the Discussion addresses it directly is
    the failure this exists to prevent, so this is called on every concern
    before it is emitted, not when someone remembers to.
    """
    words = _content_words(concern)
    if not words:
        return []
    hits: list[tuple[float, str, str]] = []
    for section in paper.sections_of(SectionKind.DISCUSSION):
        for span in section.spans:
            overlap = words & _content_words(span.text)
            if not overlap:
                continue
            score = len(overlap) / len(words)
            if score >= threshold:
                hits.append((score, span.id, span.text))
    hits.sort(key=lambda h: -h[0])
    return [(span_id, text) for _, span_id, text in hits]


def check_against_discussion(appraisal: Appraisal, paper: Paper) -> Appraisal:
    """Mark every concern the authors raise first.

    Mutates and returns ``appraisal``. Nothing is deleted: a concern the
    authors raise is still worth showing, but it must be shown as *theirs*.
    """
    if not paper.sections_of(SectionKind.DISCUSSION):
        appraisal.notes.append(
            "no Discussion section was extracted, so we cannot say whether the "
            "authors address these points; this is our gap, not theirs"
        )
        return appraisal

    for claim_appraisal in appraisal.claims:
        for alt in claim_appraisal.alternatives:
            if alt.addressed_by_authors:
                continue
            hits = discussion_mentions(paper, alt.explanation)
            if hits:
                span_id, text = hits[0]
                alt.addressed_by_authors = text
                alt.author_span_ids = [span_id]

    for finding in appraisal.statistics:
        if finding.addressed_by_authors:
            continue
        # Match on the issue's own words, not our long explanation of it. Our
        # ``detail`` is a paragraph, and a paragraph's content words dilute the
        # overlap until a Discussion that names the limitation directly scores
        # below threshold. That dilution is exactly how we came to write "we
        # cannot tell how the authors addressed this" with the answer in hand.
        hits = discussion_mentions(paper, _STAT_CUES.get(finding.issue, finding.detail))
        if hits:
            span_id, text = hits[0]
            finding.addressed_by_authors = text
            finding.author_span_ids = [span_id]

    return appraisal


#: The words a Discussion would use to raise each issue itself. Short on
#: purpose: these are matched against Discussion sentences, and a long phrase
#: never matches.
_STAT_CUES: dict[StatIssue, str] = {
    StatIssue.SEPARATE_TESTS_NOT_INTERACTION: "interaction between group and time",
    StatIssue.MULTIPLE_COMPARISONS: "correction for multiple comparisons",
    StatIssue.PSEUDOREPLICATION: "experimental unit nested cells animals",
    StatIssue.NORMALITY_ASSUMED: "normality assumed tested",
    StatIssue.BLINDING_UNSTATED: "blinded to group",
    StatIssue.EXCLUSIONS_UNSTATED: "excluded from the analysis",
    StatIssue.REGRESSION_TO_MEAN: "regression to the mean",
    StatIssue.EFFECT_SIZE_DENOMINATOR: "normalised to control variance",
    StatIssue.TEST_CHOICE: "choice of statistical test",
    StatIssue.NULL_AS_EVIDENCE: "non-significant result",
}


# --- statistical design critique --------------------------------------------

_PAIRED_TEST = re.compile(r"\bpaired (?:two-?tailed |one-?tailed )?t-?tests?\b", re.I)
_INTERACTION = re.compile(
    r"\b(interaction|two-?way anova|repeated[ -]measures anova|mixed[ -]effects?|"
    r"mixed[ -]model|linear mixed)\b",
    re.I,
)
_GROUPS_AND_TIME = re.compile(
    r"\b(pre|before|baseline)\b[^.]{0,200}?\b(post|after)\b", re.I
)
_MULTIPLE_TESTS = re.compile(
    r"\b(t-?tests?|comparisons?|wilcoxon|mann-?whitney)\b", re.I
)
_CORRECTION = re.compile(
    r"\b(bonferroni|holm|sidak|s[ií]d[áa]k|tukey|dunnett|dunn|benjamini|"
    r"false discovery|fdr|corrected for multiple|multiple[- ]comparisons? "
    r"correction)\b",
    re.I,
)
_NESTED_N = re.compile(
    r"\bn\s*=\s*\d+\s*(cells?|neurons?|slices?|synapses?|sections?|fields?|"
    r"rois?|images?|sessions?|trials?|puncta|spines?)\b",
    re.I,
)
_PER_ANIMAL = re.compile(
    r"\bfrom\s+\d+\s+(mice|mouse|animals?|rats?|donors?|cultures?|"
    r"preparations?|subjects?)\b",
    re.I,
)
_NORMALITY_TESTED = re.compile(
    r"\b(shapiro|kolmogorov|d'?agostino|anderson-?darling|lilliefors|"
    r"normality (?:was )?(?:tested|assessed|checked))\b",
    re.I,
)
_NORMALITY_ASSUMED = re.compile(
    r"\bnormal(?:ity|ly distributed)\b[^.]{0,80}\b(assum\w+|not (?:formally )?tested)\b"
    r"|\bassum\w+[^.]{0,40}\bnormal(?:ity|ly distributed)\b",
    re.I,
)
_PARAMETRIC = re.compile(r"\b(t-?test|anova|pearson)\b", re.I)
_BLINDING = re.compile(
    r"\bblind(?:ed|ing)?\b|\bmasked to (?:group|condition|treatment)\b", re.I
)
_EXCLUSIONS = re.compile(
    r"\b(exclu\w+|excluded from (?:the )?analysis|inclusion criteri\w+|"
    r"removed from (?:the )?analysis)\b",
    re.I,
)
_NORMALISED_TO_ONE = re.compile(
    r"\bnormali[sz]ed to (?:the )?(?:control|vehicle|untreated|wt|baseline)\b"
    r"|\bfold[- ]change\b|\b% of control\b|\brelative to control\b",
    re.I,
)

#: Extreme baselines plus a floor, which is where regression to the mean bites.
_WIDE_BASELINE = re.compile(
    r"\b(?:ranged?|spread|varied|from)\s+(?:about\s+)?\d+\s*(?:to|-|–)\s*\d+\b", re.I
)


def _n_units(text: str) -> list[str]:
    return [m.group(1).lower() for m in _NESTED_N.finditer(text)]


def critique_statistics(
    paper: Paper,
    *,
    extra_text: Iterable[tuple[str, str]] = (),
) -> list[StatFinding]:
    """Statistical *design* questions, from Methods, captions and Results.

    ``extra_text`` is ``(span_id, text)`` for anything outside the sections,
    typically figure captions, which is where the test is usually named.

    Everything here is phrased as what a reviewer would ask and what would
    settle it. None of it is a ruling, and none of it reports a p-value: the
    reviews were explicit that "P = 0.018" is not a finding.
    """
    pieces: list[tuple[str, str]] = list(extra_text)
    for kind in (SectionKind.METHODS, SectionKind.RESULTS):
        for section in paper.sections_of(kind):
            for span in section.spans:
                pieces.append((span.id, span.text))
    for figure in paper.figures:
        for span in figure.caption_spans:
            pieces.append((span.id, span.text))

    joined = " ".join(text for _, text in pieces)
    findings: list[StatFinding] = []

    def spans_matching(pattern: re.Pattern[str]) -> list[str]:
        return [sid for sid, text in pieces if pattern.search(text)]

    # 1. Separate tests where an interaction is the question. The single most
    #    common inferential error in the field, and the one our own critique
    #    missed: "significant here, not significant there" is not a difference.
    if _PAIRED_TEST.search(joined) and not _INTERACTION.search(joined):
        if _GROUPS_AND_TIME.search(joined):
            findings.append(
                StatFinding(
                    issue=StatIssue.SEPARATE_TESTS_NOT_INTERACTION,
                    detail=(
                        "the design compares two groups before and after, but the "
                        "tests reported are separate paired tests within each group. "
                        "A significant change in one group and a non-significant "
                        "change in the other is not a difference between groups"
                    ),
                    span_ids=spans_matching(_PAIRED_TEST)[:3],
                    what_would_settle_it=(
                        "a group x time interaction term, from a two-way or "
                        "repeated-measures ANOVA or a mixed model, would test the "
                        "claim directly"
                    ),
                )
            )

    # 2. Many tests, no correction named.
    comparisons = len(_MULTIPLE_TESTS.findall(joined))
    if comparisons >= 3 and not _CORRECTION.search(joined):
        findings.append(
            StatFinding(
                issue=StatIssue.MULTIPLE_COMPARISONS,
                detail=(
                    f"the text names about {comparisons} separate tests or "
                    "comparisons and no correction for multiple comparisons"
                ),
                span_ids=spans_matching(_MULTIPLE_TESTS)[:3],
                what_would_settle_it=(
                    "naming the correction used, or the family of tests it was "
                    "applied over, would settle whether any borderline result "
                    "survives it"
                ),
            )
        )

    # 3. What n counts. Pseudoreplication is confirmed in 12% of Nature
    #    Neuroscience papers and suspected in a further 36% (Lazic 2010).
    units = _n_units(joined)
    if units and not _PER_ANIMAL.search(joined) and not _INTERACTION.search(joined):
        findings.append(
            StatFinding(
                issue=StatIssue.PSEUDOREPLICATION,
                detail=(
                    f"n is reported in {units[0]}, and the text we hold does not say "
                    "how many animals, cultures or preparations those came from. The "
                    "experimental unit is whatever was independently assigned to the "
                    "condition"
                ),
                span_ids=spans_matching(_NESTED_N)[:3],
                what_would_settle_it=(
                    "stating both levels, or averaging per animal, or a mixed-effects "
                    "model, would show whether the comparison has the power it appears "
                    "to have"
                ),
            )
        )

    # 4. Normality assumed rather than tested, under a parametric test.
    if _PARAMETRIC.search(joined) and not _NORMALITY_TESTED.search(joined):
        detail = (
            "a parametric test is used and the text we hold does not report a "
            "normality check"
        )
        if _NORMALITY_ASSUMED.search(joined):
            detail = (
                "the paper states that normality was assumed rather than tested, "
                "while using a parametric test"
            )
        findings.append(
            StatFinding(
                issue=StatIssue.NORMALITY_ASSUMED,
                detail=detail,
                span_ids=spans_matching(_NORMALITY_ASSUMED)[:3]
                or spans_matching(_PARAMETRIC)[:3],
                what_would_settle_it=(
                    "a rank-based test is the conservative check: if it gives the "
                    "same answer, the assumption did not carry the result"
                ),
            )
        )

    # 5 and 6. Blinding and exclusions. ARRIVE 2.0 items 3 and 4.
    if not _BLINDING.search(joined):
        findings.append(
            StatFinding(
                issue=StatIssue.BLINDING_UNSTATED,
                detail=(
                    "the text we hold does not say whether measurement or scoring "
                    "was done blind to group"
                ),
                what_would_settle_it=(
                    "a blinding statement, or a note that the readout is automated "
                    "and needs none, would close this"
                ),
            )
        )
    if not _EXCLUSIONS.search(joined):
        findings.append(
            StatFinding(
                issue=StatIssue.EXCLUSIONS_UNSTATED,
                detail=(
                    "the text we hold states no exclusion criteria and no excluded "
                    "samples"
                ),
                what_would_settle_it=(
                    "stating criteria set in advance, and how many samples met them, "
                    "would rule out selection after the fact"
                ),
            )
        )

    # 7. Regression to the mean, where a wide baseline meets a floor.
    if _WIDE_BASELINE.search(joined) and _PAIRED_TEST.search(joined):
        findings.append(
            StatFinding(
                issue=StatIssue.REGRESSION_TO_MEAN,
                detail=(
                    "baseline values are widely spread and the comparison is "
                    "before against after, so some movement toward the middle is "
                    "expected by chance alone"
                ),
                span_ids=spans_matching(_WIDE_BASELINE)[:2],
                what_would_settle_it=(
                    "a control group measured over the same interval separates "
                    "regression to the mean from the treatment"
                ),
            )
        )

    # 8. Effect size whose denominator was removed by normalisation.
    if _NORMALISED_TO_ONE.search(joined):
        findings.append(
            StatFinding(
                issue=StatIssue.EFFECT_SIZE_DENOMINATOR,
                detail=(
                    "values are normalised to the control, which sets the control's "
                    "variance to zero, so the reported effect has no denominator a "
                    "reader can see"
                ),
                span_ids=spans_matching(_NORMALISED_TO_ONE)[:2],
                what_would_settle_it=(
                    "the raw values, or a test on log ratios, would show the spread "
                    "the effect has to clear"
                ),
            )
        )

    return findings


# --- figure-guide checklist pass --------------------------------------------

#: Where the expert control tables live.
GUIDES_DIR = Path(__file__).resolve().parents[2] / "research" / "figure-guides" / "guides"

_GUIDE_SECTION = re.compile(r"^## Required controls.*?$", re.M)
_NEXT_SECTION = re.compile(r"^## ", re.M)
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_FRONT_ID = re.compile(r"^---\s*\nid:\s*(\S+)", re.M)

#: Bullets in the control sections that state a *consequence* rather than name
#: a control, e.g. bar_dot_plot's closing "If any of these are absent, ...".
#: Scoring one as a control produces "absent in paper: If any of these are
#: absent", which is noise in the place a reader is meant to trust most.
_NOT_A_CONTROL = re.compile(
    r"^(if\b|when\b|without\b|otherwise\b|note\b|in (?:general|practice)\b|"
    r"absent (?:these|this)\b)",
    re.I,
)


@dataclass
class FigureGuide:
    """One expert reading guide, parsed down to its control table."""

    guide_id: str
    path: Path
    controls: list[tuple[str, str, str]] = field(default_factory=list)

    @property
    def control_names(self) -> list[str]:
        return [name for name, _, _ in self.controls]


def _strip_markdown(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = text.replace("**", "").replace("`", "")
    return re.sub(r"\s+", " ", text).strip()


def parse_guide(path: Path) -> FigureGuide:
    """Read a guide's "Required controls" section.

    The 25 guides use two layouts for the same information: a markdown table
    with "Control | Why it matters | If it's absent", and a bulleted list whose
    first bold phrase is the control. Both are parsed, because a PI reviewer
    found these tables contain, verbatim, most of what our hand-written
    critiques missed, and leaving half of them unread would be the same failure
    in a new place.
    """
    text = path.read_text(encoding="utf-8")
    guide_id_match = _FRONT_ID.search(text)
    guide = FigureGuide(
        guide_id=guide_id_match.group(1) if guide_id_match else path.stem, path=path
    )

    header = _GUIDE_SECTION.search(text)
    if not header:
        return guide
    rest = text[header.end() :]
    nxt = _NEXT_SECTION.search(rest)
    body = rest[: nxt.start()] if nxt else rest

    for line in body.splitlines():
        line = line.strip()
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 2:
                continue
            if set(cells[0]) <= set("-: ") or cells[0].lower() == "control":
                continue
            name = _strip_markdown(cells[0])
            why = _strip_markdown(cells[1]) if len(cells) > 1 else ""
            absent = _strip_markdown(cells[2]) if len(cells) > 2 else ""
            if name:
                guide.controls.append((name, why, absent))
        elif line.startswith("- "):
            item = line[2:]
            bold = _BOLD.search(item)
            name = _strip_markdown(bold.group(1)) if bold else _strip_markdown(item)
            # The bulleted guides put "why" and "if absent" in one sentence
            # after the bold phrase; keep it whole rather than guess a split.
            remainder = _strip_markdown(item[bold.end() :]) if bold else ""
            if name and not _NOT_A_CONTROL.match(name):
                guide.controls.append((name, remainder.lstrip(" ,.;:"), ""))

    return guide


def load_guide(guide_id: str, *, guides_dir: Optional[Path] = None) -> Optional[FigureGuide]:
    """Load one guide by id, or None if there is none for this panel type."""
    directory = guides_dir or GUIDES_DIR
    path = directory / f"{guide_id}.md"
    if not path.is_file():
        return None
    return parse_guide(path)


#: Words that must not be used as evidence a control is present: they are too
#: common to mean anything on their own.
_WEAK_CUE = frozenset(
    {
        "control",
        "controls",
        "same",
        "shown",
        "used",
        "stated",
        "every",
        "appropriate",
        "parallel",
        "group",
        "groups",
        "plot",
        "data",
        "type",
        "experiment",
        "evidence",
        "statements",
        "criteria",
        "test",
        "tests",
    }
)

#: Stems, not phrases. A guide writes "Blinding and randomisation statements";
#: a paper writes "examined by a blinded experimenter" and "mice were
#: randomized to ablation or control groups". Matching the guide's phrase
#: marked both absent in a paper that states both, which is a false claim
#: about the paper and the same class of error as a false tick.
_CUE_STEM = re.compile(r"[a-z][a-z0-9]{3,}")

#: Spelling and word-form variation we must cross, or a control is called
#: absent over a letter. Keys are stems from the guides.
_STEM_ALIASES: dict[str, tuple[str, ...]] = {
    "blind": ("blind", "masked"),
    "blinded": ("blind", "masked"),
    "blinding": ("blind", "masked"),
    "randomisation": ("randomi",),
    "randomised": ("randomi",),
    "randomization": ("randomi",),
    "exclusion": ("exclu",),
    "exclusions": ("exclu",),
    "excluded": ("exclu",),
    "histological": ("histolog",),
    "histology": ("histolog",),
    "littermate": ("littermate",),
    "littermates": ("littermate",),
    "normalisation": ("normali",),
    "normalization": ("normali",),
    "vehicle": ("vehicle", "saline", "sham"),
    "sham": ("sham", "vehicle"),
    "replicates": ("replicate",),
    "replicate": ("replicate",),
    "counterbalancing": ("counterbalanc",),
    "specificity": ("specific",),
    "validation": ("validat",),
    "verification": ("verif",),
    "quantification": ("quantif",),
}


def _stems(text: str) -> list[str]:
    """Searchable stems for a phrase, aliases expanded."""
    out: list[str] = []
    for word in _CUE_STEM.findall(text.lower()):
        if word in _STOPWORDS or word in _WEAK_CUE:
            continue
        out.extend(_STEM_ALIASES.get(word, (word[:7] if len(word) > 8 else word,)))
    return list(dict.fromkeys(out))


def _cues_for(control_name: str) -> list[str]:
    """Searchable stems for one control's name.

    Both directions of error are dangerous here, in different ways. A false
    "present" is a tick the reader trusts and should not: a reader said a
    false tick was "the single most dangerous thing in either document". A
    false "absent" is worse in a different way, because it is a confident
    claim about the paper that is simply untrue, and this module's whole
    promise is that "absent in paper" means the paper.

    So a control counts as present when a *distinctive* part of its name is
    found, matched by stem rather than by the guide's exact phrasing.
    """
    cues: list[str] = []
    for chunk in re.split(r"[(),/;]|\bor\b|\band\b", control_name):
        phrase = _strip_markdown(chunk).strip().lower()
        phrase = re.sub(r"^(a|an|the|for)\s+", "", phrase)
        cues.extend(_stems(phrase))
    return list(dict.fromkeys(cues))


def check_controls(
    paper: Paper,
    guide: FigureGuide,
    *,
    searchable: Optional[Sequence[tuple[str, str]]] = None,
    checked: bool = True,
) -> list[ControlCheck]:
    """Score a guide's control table against the paper, three ways.

    ``checked=False`` returns every row as ``NOT_CHECKED``. That is the honest
    output when we hold no searchable text for this paper, and it is the
    distinction a PI said his question was unscoreable without: "absent from
    the paper" is a statement about the paper, "not checked" is a statement
    about us, and the format must be able to say either.
    """
    if searchable is None:
        pieces: list[tuple[str, str]] = []
        for kind in (SectionKind.METHODS, SectionKind.RESULTS, SectionKind.DISCUSSION):
            for section in paper.sections_of(kind):
                for span in section.spans:
                    pieces.append((span.id, span.text))
        for figure in paper.figures:
            for span in figure.caption_spans:
                pieces.append((span.id, span.text))
        searchable = pieces

    out: list[ControlCheck] = []
    for name, why, if_absent in guide.controls:
        cues = _cues_for(name)
        check = ControlCheck(
            control=name,
            why_it_matters=why,
            if_absent=if_absent,
            searched_for=cues,
            guide_id=guide.guide_id,
        )
        if not checked or not searchable or not cues:
            # No text to search, or nothing specific enough to search for.
            # Either way this is about us, not the paper.
            out.append(check)
            continue

        # Score per stem across the whole paper, not per span. A control named
        # "Blinding and randomisation statements" is two separate things, and
        # a paper states them in two separate Methods sentences: requiring
        # both in one span marked it absent in a paper that has both, which is
        # a false claim about the paper.
        #
        # Then require more than one stem overall, because a single generic
        # word would tick a control the paper does not have, and a false tick
        # is the error a reader called the most dangerous thing in the file.
        found: dict[str, list[str]] = {}
        for span_id, text in searchable:
            lowered = text.lower()
            for cue in cues:
                if cue in lowered:
                    found.setdefault(cue, []).append(span_id)

        needed = 1 if len(cues) == 1 else 2
        if len(found) >= needed:
            check.status = ControlStatus.PRESENT
            check.span_ids = list(
                dict.fromkeys(sid for sids in found.values() for sid in sids)
            )[:3]
        else:
            check.status = ControlStatus.ABSENT_IN_PAPER
        out.append(check)
    return out


def checklist_pass(
    paper: Paper,
    panel_types: Sequence[str],
    *,
    guides_dir: Optional[Path] = None,
    checked: bool = True,
) -> tuple[list[ControlCheck], list[str]]:
    """Run the control checklist for every panel type present.

    Returns the checks and a list of notes about panel types with no guide, so
    "we have no checklist for this panel type" is recorded rather than passing
    silently as nothing to check.
    """
    checks: list[ControlCheck] = []
    notes: list[str] = []
    for guide_id in dict.fromkeys(panel_types):
        guide = load_guide(guide_id, guides_dir=guides_dir)
        if guide is None:
            notes.append(
                f"no reading guide for panel type {guide_id!r}; its controls were "
                "not checked"
            )
            continue
        if not guide.controls:
            notes.append(f"guide {guide_id!r} has no control table to check against")
            continue
        checks.extend(check_controls(paper, guide, checked=checked))
    return checks, notes


# --- load-bearing supplements -----------------------------------------------

#: Supplementary references. The "Fig. S1" form needs care: the ``s`` must be
#: the supplement marker attached to the number, not the plural ``s`` of
#: "Figures 1D". Getting that wrong flagged a main panel as a hidden
#: supplement *and* missed the real one in the same sentence, which is a false
#: tick, the failure a reader called the most dangerous thing in either file.
_SUPP_REF = re.compile(
    r"\b(?:"
    r"extended data\s+fig(?:ure)?s?\.?\s*|"
    r"supplementary\s+(?:fig(?:ure)?s?\.?|(?:data\s+)?tables?|videos?|movies?)\s*|"
    r"supp(?:l)?\.?\s*(?:fig(?:ure)?s?\.?|tables?)\s*|"
    r"fig(?:ure)?s?\.?\s*(?=s\d)|"
    r"(?<![a-z])"  # bare "S1I-M", not the tail of a word
    r")"
    r"(s?[0-9]+[a-z]?(?:\s*[-–,]\s*[a-z]?[0-9]*[a-z]?)*)",
    re.I,
)

#: A reference is supplementary only if the label itself is marked, or the
#: phrase named a supplement explicitly. This is what stops "Figures 1D".
_SUPP_PHRASE = re.compile(r"\b(?:supp|extended data)", re.I)
_SUPP_LABEL = re.compile(r"^s\s*\d", re.I)


def supplement_references(text: str) -> list[str]:
    """Supplementary labels cited in a piece of text.

    Only references that are actually supplementary: either the phrase says so
    ("Supplementary Figure 4", "Extended Data Fig. 3") or the label carries the
    S prefix ("Fig. S1I-M"). A plural "Figures 1D" is a main-figure reference
    and must not be returned, or a main panel is reported as a hidden
    dependency.
    """
    out: list[str] = []
    for match in _SUPP_REF.finditer(text):
        whole = re.sub(r"\s+", " ", match.group(0)).strip()
        label = match.group(1).strip()
        if not (_SUPP_PHRASE.search(whole) or _SUPP_LABEL.match(label)):
            continue
        out.append(whole)
    return out


def _normalise_supp_label(label: str) -> str:
    """Reduce a supplementary label to a comparable key, e.g. "s1" or "ed3"."""
    lowered = label.lower()
    number = re.search(r"(\d+)", lowered)
    if not number:
        return re.sub(r"[^a-z0-9]", "", lowered)
    n = number.group(1)
    if "extended" in lowered:
        return f"ed{n}"
    if re.search(r"table", lowered):
        return f"t{n}"
    if re.search(r"video|movie", lowered):
        return f"v{n}"
    return f"s{n}"


def find_load_bearing_supplements(
    paper: Paper, claims: Sequence[Claim]
) -> list[SupplementDependency]:
    """Which supplementary items a main claim rests on, cross-referenced or not.

    The check that matters is the second half. In the place-cell paper the
    word "targeted" in a Cell title rested entirely on Supplementary Fig.
    S1I-M, whose own caption says "Related to Figure 1", so no main panel
    points at it. A reader following the paper's own pointers never reaches
    the evidence for the title.
    """
    spans = paper.spans()

    # What the main figure captions point at: the paper's own pointers.
    cross_referenced: set[str] = set()
    for figure in paper.main_figures():
        for label in supplement_references(figure.caption_text):
            cross_referenced.add(_normalise_supp_label(label))

    out: list[SupplementDependency] = []
    seen: set[tuple[str, str]] = set()
    available = {
        _normalise_supp_label(item.label): item for item in paper.supplementary
    }

    for claim in claims:
        statement = _claim_text(claim)
        span_ids = _claim_spans(claim)
        texts = [spans[sid].text for sid in span_ids if sid in spans]
        texts.append(statement)
        # ``supplements_needed`` is the analysis stage's own list; a claim that
        # names one there depends on it just as surely as one that cites it in
        # prose, and that list is often where the dependency is most explicit.
        texts.extend(_claim_field(claim, "supplements_needed", []))
        for text in texts:
            for label in supplement_references(text):
                key = _normalise_supp_label(label)
                dedupe = (statement, key)
                if dedupe in seen:
                    continue
                seen.add(dedupe)
                item = available.get(key)
                out.append(
                    SupplementDependency(
                        label=label,
                        supports=statement,
                        claim_span_ids=list(span_ids),
                        cross_referenced=key in cross_referenced,
                        read_by_us=bool(item and item.available),
                        load_bearing=True,
                    )
                )
    return out


def _claim_field(claim: Any, name: str, default: Any) -> Any:
    """Read a field from a Claim without depending on its exact shape."""
    value = getattr(claim, name, default)
    return default if value is None else value


def _claim_text(claim: Any) -> str:
    """The claim as a sentence. ``analysis.Claim`` calls this ``statement``."""
    return str(_claim_field(claim, "statement", "") or _claim_field(claim, "text", ""))


def _claim_spans(claim: Any) -> list[str]:
    """The spans the claim rests on, under either field name."""
    return list(
        _claim_field(claim, "supporting_span_ids", None)
        or _claim_field(claim, "span_ids", [])
    )


# --- the model pass ---------------------------------------------------------

APPRAISAL_SYSTEM = """\
You are a senior researcher appraising one claim in a paper, for a reader who
has not read it.

You produce alternatives, not verdicts. For the claim given:
  - list the rival explanations that would produce the same result
  - for each, name the panel or result in THIS paper that tells it apart from
    the authors' reading, or leave the list empty if nothing in the paper does
  - for each, state the strongest answer the authors would give

Rules, each from a real failure:
  - Never say the paper is flawed, wrong, invalid or unreliable. Say what is
    worth checking and why.
  - Every alternative needs the authors' side of it: the strongest answer the
    authors would give. A one-sided objection is as much a failure as
    credulity, and an alternative with no rebuttal will be discarded.
  - A non-significant result is never evidence of a direction. Do not say a
    group "trends" or "drifts" from a p-value above threshold.
  - Use only this paper. If the paper does not say something, say that it does
    not say it.
  - Statistical findings are about design, not reporting. "Two paired tests
    where a group x time interaction is the question" is a finding. A p-value
    is not.

Return only JSON, matching the schema you are given. No commentary around it.\
"""

APPRAISAL_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "alternatives": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "explanation": {
                        "type": "string",
                        "description": "a rival explanation for the same result",
                    },
                    "discriminating_panels": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "panels in THIS paper that tell it apart; "
                        "empty if nothing in the paper does",
                    },
                    "span_ids": {"type": "array", "items": {"type": "string"}},
                    "rebuttal": {
                        "type": "string",
                        "description": "the strongest answer the authors would give; "
                        "required",
                    },
                },
                "required": ["explanation", "rebuttal"],
            },
        }
    },
    "required": ["alternatives"],
}

_NO_PANEL = frozenset({"none", "nothing", "n/a", "na", "-", "", "no panel"})


def _as_json(value: Any) -> Any:
    """Accept parsed JSON, a JSON string, or JSON in a code fence.

    A model's output is untrusted input; this never raises, because one
    unparseable claim must not stop a run.
    """
    if isinstance(value, (dict, list)):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except (ValueError, TypeError):
                return None
        return None


def _str_list(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if not isinstance(value, (list, tuple)):
        return []
    return [str(v).strip() for v in value if str(v or "").strip()]


def _parse_alternatives(reply: Any) -> list[Alternative]:
    """Turn the model's JSON into alternatives, tolerating a bad reply."""
    raw = _as_json(reply)
    if isinstance(raw, list):
        raw = {"alternatives": raw}
    if not isinstance(raw, dict):
        return []
    out: list[Alternative] = []
    for item in raw.get("alternatives") or []:
        if not isinstance(item, dict):
            continue
        explanation = str(item.get("explanation", "") or "").strip()
        if not explanation:
            continue
        panels = [
            p
            for p in _str_list(item.get("discriminating_panels"))
            if p.lower() not in _NO_PANEL
        ]
        out.append(
            Alternative(
                explanation=explanation,
                discriminating_panels=panels,
                span_ids=_str_list(item.get("span_ids")),
                rebuttal=str(item.get("rebuttal", "") or "").strip(),
            )
        )
    return out


def _ask(client: ModelClient, prompt: str, *, system: str) -> Any:
    """Call ``complete_json``, tolerating a client with a narrower signature.

    The real client requires ``schema`` and takes ``task`` for routing and
    cost accounting. A test double need implement neither.
    """
    try:
        return client.complete_json(
            prompt,
            schema=APPRAISAL_SCHEMA,
            task=_TASK_REVIEWER_PASS,
            system=system,
        )
    except TypeError:
        return client.complete_json(prompt, system=system)


def _claim_prompt(claim: Any, paper: Paper) -> str:
    spans = paper.spans()
    evidence = "\n".join(
        f"- [{sid}] {spans[sid].text}" for sid in _claim_spans(claim) if sid in spans
    )
    panels = ", ".join(_claim_field(claim, "panel_refs", [])) or "not stated"
    return (
        f"Claim: {_claim_text(claim)}\n"
        f"Panels cited for it: {panels}\n"
        f"Evidence spans:\n{evidence or '- none held'}\n"
    )


def appraise(
    plan: Any,
    analysis: Any,
    client: ModelClient,
    *,
    guides_dir: Optional[Path] = None,
    panel_types: Optional[Sequence[str]] = None,
) -> Appraisal:
    """Appraise a prepared paper: alternatives, statistics, controls, supplements.

    ``plan`` is a :class:`~reteach.pipeline.WalkthroughPlan`; ``analysis`` is
    the :class:`~reteach.analysis.ArgumentMap` (or a bare list of claims).
    Both are read through small accessors so this module does not break when a
    field is added beside it.

    The order is deliberate. Alternatives are produced first, then every
    concern is checked against the Discussion, then the output is filtered for
    language we have proved we get wrong. Nothing is emitted that has not been
    through all three.
    """
    paper: Paper = getattr(plan, "paper", plan)
    appraisal = Appraisal(paper_id=getattr(paper, "id", "unknown"))

    claims = list(_claim_field(analysis, "claims", []) or [])
    if not claims and isinstance(analysis, (list, tuple)):
        claims = list(analysis)

    # --- 1. alternatives, per claim -----------------------------------------
    for claim in claims:
        reply = _ask(client, _claim_prompt(claim, paper), system=APPRAISAL_SYSTEM)
        alternatives = _parse_alternatives(reply)

        kept: list[Alternative] = []
        for alt in alternatives:
            problem = null_misread(alt.explanation) or verdict_language(alt.explanation)
            if problem:
                appraisal.suppressed.append(
                    f"dropped an alternative: {problem} -- {alt.explanation[:80]}"
                )
                continue
            if not alt.has_rebuttal:
                appraisal.suppressed.append(
                    "dropped an alternative with no rebuttal, which would leave a "
                    f"half-raised caveat: {alt.explanation[:80]}"
                )
                continue
            kept.append(alt)

        appraisal.claims.append(
            ClaimAppraisal(
                claim=_claim_text(claim),
                claim_span_ids=_claim_spans(claim),
                alternatives=kept,
            )
        )

    # --- 2. statistical design ----------------------------------------------
    appraisal.statistics = critique_statistics(paper)

    # --- 3. figure-guide control checklist ----------------------------------
    types = list(panel_types or _panel_types_from(plan))
    if types:
        checks, notes = checklist_pass(paper, types, guides_dir=guides_dir)
        appraisal.controls.extend(checks)
        appraisal.notes.extend(notes)
    else:
        appraisal.notes.append(
            "no panel types were identified, so no figure-guide control checklist "
            "was run; this is our gap, not the paper's"
        )

    # --- 4. load-bearing supplements ----------------------------------------
    appraisal.supplements = find_load_bearing_supplements(paper, claims)

    # --- 5. read the Discussion before criticising --------------------------
    check_against_discussion(appraisal, paper)

    return appraisal


def _panel_types_from(plan: Any) -> list[str]:
    """Panel types the plan identified, if it carries any."""
    types: list[str] = []
    for figure_task in getattr(plan, "figures", []) or []:
        for panel_task in getattr(figure_task, "panels", []) or []:
            for name in ("guide_id", "panel_type", "type_id"):
                value = getattr(panel_task, name, None)
                if value:
                    types.append(value)
                    break
    return types


# --- output -----------------------------------------------------------------


def to_statements(appraisal: Appraisal) -> list[Statement]:
    """Turn an appraisal into statements the verifier can check.

    Every one is ``Evidence.ASSESSMENT``: our judgement, never the paper's
    claim. Anything carrying verdict language or a null read as a direction is
    refused here rather than hedged, because this module's whole premise is
    that we agree with expert reviewers only weakly.
    """
    out: list[Statement] = []

    def emit(text: str, span_ids: Sequence[str]) -> None:
        problem = verdict_language(text) or null_misread(text)
        if problem:
            appraisal.suppressed.append(f"refused to emit: {problem} -- {text[:80]}")
            return
        out.append(
            Statement(text=text, evidence=Evidence.ASSESSMENT, span_ids=list(span_ids))
        )

    for claim_appraisal in appraisal.claims:
        for alt in claim_appraisal.alternatives:
            if not alt.has_rebuttal:
                continue
            emit(
                _phrase_alternative(claim_appraisal, alt),
                list(claim_appraisal.claim_span_ids)
                + alt.span_ids
                + alt.author_span_ids,
            )

    for finding in appraisal.statistics:
        emit(_phrase_stat(finding), finding.span_ids + finding.author_span_ids)

    for check in appraisal.controls:
        if check.status is ControlStatus.ABSENT_IN_PAPER:
            text = (
                f"Worth checking: the {check.guide_id.replace('_', ' ')} reading guide "
                f"expects {check.control.lower()}, and we did not find it in the text "
                f"we hold."
            )
            if check.if_absent:
                text += f" If it is genuinely absent: {check.if_absent}"
            emit(text, [])
        elif check.status is ControlStatus.NOT_CHECKED:
            emit(
                f"We did not check whether this paper has {check.control.lower()}, "
                f"which the {check.guide_id.replace('_', ' ')} guide expects. This is "
                f"a gap in our reading, not a statement about the paper.",
                [],
            )

    for dep in appraisal.supplements:
        if dep.hidden:
            emit(
                f"Worth checking: \"{dep.supports.rstrip('.')}\" rests on {dep.label}, "
                f"which no main figure caption cross-references, so a reader following "
                f"the paper's own pointers would not reach it."
                + ("" if dep.read_by_us else " We have not read it."),
                list(dep.claim_span_ids),
            )

    return out
