"""Deterministic extraction: abbreviations, statistics, shared captions, numbers."""

import pytest

from reteach.extract import (
    abbreviations,
    assign_shared_caption,
    number_tokens,
    statistics_facts,
    words_to_int,
)


# ---------------------------------------------------------------- abbreviations
def abbr(*texts):
    got = abbreviations([(f"s{i}", t) for i, t in enumerate(texts)])
    return {a.short: a for a in got}


@pytest.mark.parametrize(
    "text,short,long",
    [
        ("Lysosome-associated membrane protein 1 (LAMP1) was imaged.", "LAMP1",
         "Lysosome-associated membrane protein 1"),
        ("We used CRISPR interference (CRISPRi) to repress genes.", "CRISPRi", "CRISPR interference"),
        ("single-cell RNA sequencing (scRNA-seq) was done", "scRNA-seq", "single-cell RNA sequencing"),
        ("We recorded long-term potentiation (LTP) in slices.", "LTP", "long-term potentiation"),
        ("Error bars show SEM (standard error of the mean).", "SEM", "standard error of the mean"),
        ("LAMP1 (lysosome-associated membrane protein 1) marks lysosomes.", "LAMP1",
         "lysosome-associated membrane protein 1"),
        ("the ventral tegmental area (VTA) projects", "VTA", "ventral tegmental area"),
        ("a green fluorescent protein (GFP)-tagged construct", "GFP", "green fluorescent protein"),
    ],
)
def test_abbreviation_definitions(text, short, long):
    got = abbr(text)
    assert short in got
    assert got[short].long == long
    assert got[short].quote in text
    assert got[short].span_id == "s0"


def test_quote_is_verbatim_and_contains_definition():
    text = "Earlier we saw this. Lysosome-associated membrane protein 1 (LAMP1) was imaged."
    a = abbr(text)["LAMP1"]
    assert a.quote == "Lysosome-associated membrane protein 1 (LAMP1)"
    assert a.quote in text


def test_first_definition_wins_and_keeps_span():
    got = abbr("long term potentiation (LTP) here.", "late-phase long term potentiation (LTP) there")
    assert got["LTP"].span_id == "s0"
    assert got["LTP"].long == "long term potentiation"


@pytest.mark.parametrize(
    "text",
    [
        "Mice (n = 7 mice) were fed.",  # statistics, not an abbreviation
        "as shown (see Fig. 2) in the text",
        "the cat (KO) was",  # no long form matches before
        "P < 0.05 (Student's t-test)",
        "temperature (37 C)",
        "values (mean) were",
        "a treatment (see below) was",
        "we did it (A)",
    ],
)
def test_abbreviation_negatives(text):
    assert abbreviations([("s", text)]) == []


def test_abbreviation_stays_in_its_sentence():
    # The initials must come from words in the same sentence.
    text = "Different animals were housed. We then ran (RNA) assays."
    assert "RNA" not in abbr(text)


# ------------------------------------------------------------------ statistics
def facts(text, kind=None):
    return [f for f in statistics_facts("s9", text) if kind is None or f.kind == kind]


@pytest.mark.parametrize(
    "text,matched,value,unit",
    [
        ("n = 7 mice", "n = 7 mice", "7", "mice"),
        ("(n=7 mice)", "n=7 mice", "7", "mice"),
        ("n = 3 independent experiments", "n = 3 independent experiments", "3", "experiments"),
        ("N = 5.", "N = 5", "5", None),
        ("n = seven mice", "n = seven mice", "7", "mice"),
        ("n = twenty-one neurons", "n = twenty-one neurons", "21", "neurons"),
        ("n = 1,200 cells", "n = 1,200 cells", "1200", "cells"),
        ("n = 6 per group", "n = 6 per group", "6", "per group"),
        ("n = 8 slices", "n = 8 slices", "8", "slices"),
        ("n = 14 sessions", "n = 14 sessions", "14", "sessions"),
        ("n = 3–5 mice", "n = 3–5 mice", "3-5", "mice"),
    ],
)
def test_n_statements(text, matched, value, unit):
    got = facts(text, "n")
    assert got, text
    f = got[0]
    assert (f.text, f.value, f.unit) == (matched, value, unit)
    assert f.span_id == "s9"
    assert f.text in text


def test_n_cells_from_mice_gives_both_counts():
    got = facts("n = 12 cells from 4 mice", "n")
    assert [(f.text, f.value, f.unit) for f in got] == [
        ("n = 12 cells from 4 mice", "12", "cells"),
        ("4 mice", "4", "mice"),
    ]


def test_bare_count_with_preposition():
    got = facts("Data were recorded from seven mice.", "n")
    assert [(f.text, f.value, f.unit) for f in got] == [("seven mice", "7", "mice")]


@pytest.mark.parametrize(
    "text",
    ["Mice were housed for 7 weeks.", "a total of 24 h later", "n.s. between groups", "Fig. 2n"],
)
def test_no_n_facts(text):
    assert facts(text, "n") == []


@pytest.mark.parametrize(
    "text,matched,value",
    [
        ("P < 0.05", "P < 0.05", "<0.05"),
        ("p = 0.003", "p = 0.003", "=0.003"),
        ("****P < 0.0001", "****P < 0.0001", "<0.0001"),
        ("*P<0.05", "*P<0.05", "<0.05"),
        ("P value < 0.01", "P value < 0.01", "<0.01"),
        ("p ≤ 0.001", "p ≤ 0.001", "≤0.001"),
        ("P = 1.2 × 10−4", "P = 1.2 × 10−4", "=1.2×10−4"),
    ],
)
def test_p_values(text, matched, value):
    got = facts(text, "p")
    assert [(f.text, f.value) for f in got] == [(matched, value)]


@pytest.mark.parametrize("text", ["P2 mice", "Pearson r = 0.5", "p53 levels", "Rap = 3", "P was high"])
def test_no_p_facts(text):
    assert facts(text, "p") == []


@pytest.mark.parametrize(
    "text,expected",
    [
        ("unpaired two-tailed t-test", "unpaired two-tailed t-test"),
        ("a paired t-test was used", "paired t-test"),
        ("Student's t-test", "Student's t-test"),
        ("one-way ANOVA", "one-way ANOVA"),
        ("two-way repeated-measures ANOVA", "two-way repeated-measures ANOVA"),
        ("repeated-measures two-way ANOVA", "repeated-measures two-way ANOVA"),
        ("two-way ANOVA with Tukey's post hoc test", "two-way ANOVA"),
        ("Mann–Whitney U test", "Mann–Whitney U test"),
        ("Mann-Whitney test", "Mann-Whitney test"),
        ("Wilcoxon signed-rank test", "Wilcoxon signed-rank test"),
        ("Kruskal–Wallis test", "Kruskal–Wallis test"),
        ("chi-square test", "chi-square test"),
        ("Fisher's exact test", "Fisher's exact test"),
        ("Bonferroni correction", "Bonferroni correction"),
        ("Sidak's multiple comparisons test", "Sidak's multiple comparisons test"),
        ("Dunnett's post hoc test", "Dunnett's post hoc test"),
        ("Kolmogorov–Smirnov test", "Kolmogorov–Smirnov test"),
        ("Pearson correlation", "Pearson correlation"),
        ("Spearman's rank correlation", "Spearman's rank correlation"),
        ("a linear mixed model", "linear mixed model"),
        ("a permutation test", "permutation test"),
        ("bootstrap resampling", "bootstrap resampling"),
    ],
)
def test_test_names(text, expected):
    got = [f.text for f in facts(text, "test")]
    assert expected in got, got


def test_test_names_are_not_double_counted():
    got = [f.text for f in facts("two-way ANOVA", "test")]
    assert got == ["two-way ANOVA"]


@pytest.mark.parametrize(
    "text,matched,value",
    [
        ("mean ± s.e.m.", "mean ± s.e.m.", "mean±sem"),
        ("Data are mean ± SD", "mean ± SD", "mean±sd"),
        ("mean ± SEM", "mean ± SEM", "mean±sem"),
        ("median", "median", "median"),
        ("median (IQR)", "median (IQR)", "median(iqr)"),
        ("Error bars represent s.e.m.", "Error bars represent s.e.m.", "sem"),
    ],
)
def test_summary(text, matched, value):
    got = facts(text, "summary")
    assert (got[0].text, got[0].value) == (matched, value)


@pytest.mark.parametrize(
    "text,matched,value,unit",
    [
        ("three biological replicates", "biological replicates", "biological", "replicates"),
        ("technical replicates", "technical replicates", "technical", "replicates"),
        ("independent experiments", "independent experiments", "independent", "experiments"),
        ("in triplicate", "triplicate", "triplicate", None),
    ],
)
def test_replicates(text, matched, value, unit):
    got = facts(text, "replicates")
    assert [(f.text, f.value, f.unit) for f in got] == [(matched, value, unit)]


def test_stat_kinds_are_the_declared_set():
    text = ("Data are mean ± s.e.m.; n = 7 mice; two-way ANOVA with Tukey's post hoc test, "
            "****P < 0.0001; three independent experiments.")
    assert {f.kind for f in facts(text)} == {"n", "p", "test", "summary", "replicates"}


# ------------------------------------------------------------- shared captions
@pytest.mark.parametrize(
    "shared,expected",
    [
        ("(c, d) Two-tailed t-test.",
         {"c": ["(c, d) Two-tailed t-test."], "d": ["(c, d) Two-tailed t-test."]}),
        ("Statistics in c–e: one-way ANOVA",
         {x: ["Statistics in c–e: one-way ANOVA"] for x in "cde"}),
        ("For b and c, n = 5 mice", {x: ["For b and c, n = 5 mice"] for x in "bc"}),
        ("Data are mean ± s.e.m.", {None: ["Data are mean ± s.e.m."]}),
        ("Scale bars, 10 µm.", {None: ["Scale bars, 10 µm."]}),
        ("Statistics for panels a and b: Mann–Whitney.",
         {x: ["Statistics for panels a and b: Mann–Whitney."] for x in "ab"}),
        ("b, unpaired t-test.", {"b": ["b, unpaired t-test."]}),
    ],
)
def test_assign_shared_caption_single(shared, expected):
    assert assign_shared_caption(shared, list("abcde")) == expected


def test_assign_shared_caption_mixed():
    got = assign_shared_caption(
        "Data are mean ± s.e.m. (c, d) Two-tailed t-test. Statistics in e: one-way ANOVA.",
        list("abcde"),
    )
    assert got[None] == ["Data are mean ± s.e.m."]
    assert got["c"] == got["d"] == ["(c, d) Two-tailed t-test."]
    assert got["e"] == ["Statistics in e: one-way ANOVA."]
    assert "a" not in got and "b" not in got


def test_assign_semicolon_clauses_split_by_panel():
    got = assign_shared_caption("For b and c, n = 5 mice; for d, n = 3 mice.", list("abcde"))
    assert got["b"] == got["c"] == ["For b and c, n = 5 mice"]
    assert got["d"] == ["for d, n = 3 mice."]


def test_assign_ambiguous_clause_goes_to_none():
    got = assign_shared_caption("n = 5 mice (b) and n = 3 mice (c).", list("abc"))
    assert list(got) == [None]


def test_assign_ignores_article_and_unknown_labels():
    got = assign_shared_caption("Recorded in a mouse. Statistics in z.", list("abc"))
    assert list(got) == [None]


def test_assign_keeps_known_label_casing_and_empty_input():
    got = assign_shared_caption("(a, b) t-test.", ["A", "B", "C"])
    assert set(got) == {"A", "B"}
    assert assign_shared_caption("", ["a"]) == {}


def test_assign_does_not_split_on_fig_abbreviation():
    got = assign_shared_caption("See Fig. 2 for the design. (b) Paired t-test.", list("abc"))
    assert got[None] == ["See Fig. 2 for the design."]
    assert got["b"] == ["(b) Paired t-test."]


# --------------------------------------------------------------- number tokens
@pytest.mark.parametrize(
    "text,expected",
    [
        ("n = 7 mice", [("7", "mouse")]),
        ("n = 7 weeks", [("7", "week")]),
        ("n = 7", [("7", "n")]),
        ("P < 0.05", [("0.05", "p")]),
        ("P = .003", [("0.003", "p")]),
        ("seven mice", [("7", "mouse")]),
        ("twenty-one days", [("21", "day")]),
        ("1,000 cells", [("1000", "cell")]),
        ("24 h", [("24", "h")]),
        ("50%", [("50", "%")]),
        ("3–5 mice", [("3", "mouse"), ("5", "mouse")]),
        ("a two-tailed test", []),
        ("one-way ANOVA", []),
        ("LAMP1 and GCaMP6f", []),
        ("one mouse", [("1", "mouse")]),
        ("one of the mice", []),
    ],
)
def test_number_tokens(text, expected):
    assert number_tokens(text) == expected


def test_n_mice_does_not_match_weeks():
    claim = number_tokens("n = 7 mice")
    assert claim == number_tokens("7 mice")
    assert claim != number_tokens("7 weeks")


def test_mice_and_mouse_normalise_together():
    assert number_tokens("2 mice") == number_tokens("2 mouse")


@pytest.mark.parametrize(
    "word,value",
    [("zero", 0), ("seven", 7), ("twenty", 20), ("thirty-two", 32), ("hundred", 100), ("Eleven", 11)],
)
def test_words_to_int(word, value):
    assert words_to_int(word) == value


def test_words_to_int_unknown():
    assert words_to_int("several") is None
