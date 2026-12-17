"""Figure keys and figure-reference parsing."""

import pytest

from reteach.refs import FigRef, figure_key, find_figure_refs, panel_id, resolve


@pytest.mark.parametrize(
    "label,order,expected",
    [
        ("Figure 2", 0, "F2"),
        ("Fig. 2", 0, "F2"),
        ("FIG 2", 0, "F2"),
        ("Figure 2.", 0, "F2"),
        ("Extended Data Fig. 3", 0, "ED3"),
        ("Extended Data Figure 3", 0, "ED3"),
        ("Figure S3", 0, "S3"),
        ("Supplementary Figure 3", 0, "S3"),
        ("Supplementary Fig. S3", 0, "S3"),
        ("Fig. S3", 0, "S3"),
        ("S3 Fig", 0, "S3"),
        ("Supplemental Figure 3", 0, "S3"),
        ("Appendix Figure 1", 0, "A1"),
        ("Figure 1—figure supplement 2", 0, "F1-FS2"),
        ("Figure 1-figure supplement 2", 0, "F1-FS2"),
        (None, 3, "U4"),
        ("", 0, "U1"),
        ("Graphical abstract", 5, "U6"),
    ],
)
def test_figure_key(label, order, expected):
    assert figure_key(label, order) == expected


def test_main_and_extended_do_not_collide():
    assert figure_key("Fig. 2", 0) != figure_key("Extended Data Fig. 2", 1)
    assert figure_key("Fig. 2", 0) != figure_key("Fig. S2", 1)


def test_panel_id():
    assert panel_id("F2", "c") == "F2:c"
    assert panel_id("F2", None) == "F2:*"
    assert panel_id("ED1", "*") == "ED1:*"


def pairs(text):
    return [(r.key, r.panel) for r in find_figure_refs(text)]


@pytest.mark.parametrize(
    "text,expected",
    [
        ("see Fig. 2a", [("F2", "a")]),
        ("Fig 2A shows", [("F2", "A")]),
        ("Fig. 2a shows a mouse", [("F2", "a")]),
        ("Figure 2a–d", [("F2", p) for p in "abcd"]),
        ("Figure 2a-d", [("F2", p) for p in "abcd"]),
        ("Figure 2A–D", [("F2", p) for p in "ABCD"]),
        ("Fig. 2a to d", [("F2", p) for p in "abcd"]),
        ("Fig. 2a through c", [("F2", p) for p in "abc"]),
        ("Fig. 2a,b,e", [("F2", p) for p in "abe"]),
        ("Fig. 2a, b, and e", [("F2", p) for p in "abe"]),
        ("Figs. 2b and 3c", [("F2", "b"), ("F3", "c")]),
        ("Fig. 2a and c", [("F2", "a"), ("F2", "c")]),
        ("Figs. 2a, b and 3c, d", [("F2", "a"), ("F2", "b"), ("F3", "c"), ("F3", "d")]),
        ("(Fig. 1B, C; Fig. 2D)", [("F1", "B"), ("F1", "C"), ("F2", "D")]),
        ("Fig. 2 a–c", [("F2", p) for p in "abc"]),
        ("Fig. 2 (a–c)", [("F2", p) for p in "abc"]),
        ("Fig. 2(a)", [("F2", "a")]),
        ("Figure 2 shows", [("F2", None)]),
        ("Fig. 2.", [("F2", None)]),
        ("Fig. 2A, 2B", [("F2", "A"), ("F2", "B")]),
        ("Fig. 2a and Fig. 3b", [("F2", "a"), ("F3", "b")]),
        ("Extended Data Fig. 2b", [("ED2", "b")]),
        ("Extended Data Figure 2", [("ED2", None)]),
        ("Extended Data Figs. 1a and 3b", [("ED1", "a"), ("ED3", "b")]),
        ("Supplementary Fig. S3a", [("S3", "a")]),
        ("Supplementary Figure 3a", [("S3", "a")]),
        ("Supplemental Fig. 3a", [("S3", "a")]),
        ("Fig. S3a", [("S3", "a")]),
        ("Fig. S3", [("S3", None)]),
        ("as shown in S3 Fig.", [("S3", None)]),
        ("Appendix Figure 1b", [("A1", "b")]),
        ("Figure 1—figure supplement 2A", [("F1-FS2", "A")]),
        ("Figure 1—figure supplement 2", [("F1-FS2", None)]),
        ("Supplementary Figs. 4–6", [("S4", None), ("S5", None), ("S6", None)]),
        ("Figs. 2, 3 and 4", [("F2", None), ("F3", None), ("F4", None)]),
        ("Figs 2-3", [("F2", None), ("F3", None)]),
        ("Fig. 3a, inset", [("F3", "a")]),
        ("Fig. 2i–iv", [("F2", p) for p in ("i", "ii", "iii", "iv")]),
        ("Fig. 2A1–A3", [("F2", p) for p in ("A1", "A2", "A3")]),
        ("Fig. 2A1, A2", [("F2", "A1"), ("F2", "A2")]),
        ("Fig. 2A1–3", [("F2", p) for p in ("A1", "A2", "A3")]),
        ("Fig. 2A1–B2", [("F2", "A1"), ("F2", "B2")]),  # not expandable: ends only
        ("Fig. 2c–a", [("F2", "c"), ("F2", "a")]),  # reversed: ends only
    ],
)
def test_find_refs_positive(text, expected):
    assert pairs(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Table 2 shows the results",
        "Eq. 3 gives the rate",
        "the figure of merit was 3",
        "incubated for 24 h",
        "as reported previously [2]",
        "Refs. 2 and 3",
        "Supplementary Table 3",
        "Fig. 2.5 mm",
        "Config. 2 was used",
        "see Figure",
    ],
)
def test_find_refs_negative(text):
    assert find_figure_refs(text) == []


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Fig. 2a, 24 h later", [("F2", "a")]),
        ("Fig. 2a, 3 mice", [("F2", "a")]),
        ("Fig. 2a and a control", [("F2", "a")]),
        ("Fig. 2a, c-Fos cells", [("F2", "a")]),
        ("Fig. 2a, e.g. in mice", [("F2", "a")]),
        ("Figure 2 A mouse was", [("F2", None)]),
        ("Figure 2 mix", [("F2", None)]),
        ("Figure 2 in the paper", [("F2", None)]),
        ("Fig. 2 and 3 mice were", [("F2", None)]),
    ],
)
def test_find_refs_does_not_overreach(text, expected):
    assert pairs(text) == expected


def test_extended_data_never_matches_main_figure():
    refs = find_figure_refs("Extended Data Fig. 2b")
    assert [r.key for r in refs] == ["ED2"]


def test_refs_carry_text_and_offsets():
    text = "As in Fig. 2a–d, the effect held."
    refs = find_figure_refs(text)
    assert len(refs) == 4
    for r in refs:
        assert text[r.start : r.end] == r.text == "Fig. 2a–d"
    assert refs[0].start == text.index("Fig.")


def test_case_preserved_and_comparable():
    r = find_figure_refs("Fig 2A")[0]
    assert r.panel == "A"
    assert r.panel_norm == "a"
    assert r.id == "F2:A"
    assert find_figure_refs("Fig 2")[0].panel_norm is None


def test_refs_in_text_order():
    refs = find_figure_refs("Fig. 3b, then Extended Data Fig. 1a, then Fig. 2c")
    assert [(r.key, r.panel) for r in refs] == [("F3", "b"), ("ED1", "a"), ("F2", "c")]


def test_resolve_case_insensitive_and_known_casing():
    refs = find_figure_refs("Fig. 2a–c and Extended Data Fig. 1B")
    ids, unresolved = resolve(refs, {"F2": ["A", "B", "C"], "ED1": ["b"]})
    assert ids == ["F2:A", "F2:B", "F2:C", "ED1:b"]
    assert unresolved == []


def test_resolve_whole_figure_is_star_only():
    ids, un = resolve(find_figure_refs("Figure 2"), {"F2": ["a", "b"]})
    assert ids == ["F2:*"]
    assert un == []


def test_resolve_returns_unknowns_separately():
    refs = find_figure_refs("Fig. 2a, Fig. 2z, Fig. 9a and Extended Data Fig. 2a")
    ids, un = resolve(refs, {"F2": ["a", "b"]})
    assert ids == ["F2:a"]
    assert [(r.key, r.panel) for r in un] == [("F2", "z"), ("F9", "a"), ("ED2", "a")]


def test_resolve_dedupes_and_keeps_order():
    refs = find_figure_refs("Fig. 2b, Fig. 2a, Fig. 2b")
    ids, _ = resolve(refs, {"F2": ["a", "b"]})
    assert ids == ["F2:b", "F2:a"]


def test_resolve_figure_with_no_panels_cannot_resolve_panel_ref():
    refs = find_figure_refs("Fig. 2a")
    ids, un = resolve(refs, {"F2": []})
    assert ids == [] and len(un) == 1


def test_figref_is_dataclass():
    r = FigRef("F1", None, "Fig. 1", 0, 6)
    assert r.id == "F1:*"
