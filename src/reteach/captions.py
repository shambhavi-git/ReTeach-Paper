"""Split a figure caption into its per-panel fragments.

This is the hardest text step in ingest, and every rule here comes from a
failure measured on real papers (see research/neurobiology/REPORT.md section
5.3 and research/biotech/REPORT.md section 5.3).

Five label styles cover the corpus:

  bold          <bold>a</bold>, Caption text...     (Nature, Cell)
  parenthesised (A) Caption text...                 (eLife, PLoS)
  sentence-start a, Caption text...                 (J Neurosci house style)
  bare          a Caption text. b Caption text.     (bold letters, markup stripped)
  panel word    Panels A-C: Caption text...

Known traps this module must survive:

  - sub-panel labels: ``A1``, ``Ai``, ``A'``, ``B1-B2``   (42% of neuro figures)
  - ranges and groups: ``b-e``, ``c-f, k, l``, ``A, G``
  - italic single letters that are statistics, not panels: n, p, r, t
  - legend keys shaped like labels: ``U, untransfected. S, BirA-R118S.``
  - species abbreviations: ``E. coli`` parsing as panel ``E``
  - labels glued to the preceding word: ``...enzymesA) Schematic...``

  - back-references: ``Raster plot as in (B)`` is text, not a new panel B
  - hyphenated notation: ``(I-E and E-I)`` is synapse types, not a range

Rules that keep the parse honest:

  - A label opens a panel only at a caption or sentence boundary, glued to the
    previous word, or (``loose``) after a plain word when it is exactly the next
    letter in the run. After "as in", "from", "see", "and" ... it never does.
  - Ranges expand only when both ends are the same case and ascending.
  - Labels must run A, B, C ... A skipped, repeated or out-of-order label puts
    confidence below ``LOW_CONFIDENCE``.
  - No character is ever dropped: whatever is not a panel fragment is in
    ``title`` or ``shared``. When confidence is low, ``title`` is empty and
    ``shared`` holds the whole caption (``panels`` is then only tentative), so a
    caller that ignores low-confidence panels still has every word.

When the parse is doubtful we say so rather than guessing: the caller shows
low confidence to the reader and falls back to teaching the whole figure.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field

#: Single letters that appear as statistical symbols as well as panel labels.
#: A fragment introduced by one of these is only moved to the shared text when
#: the letter is NOT part of the figure's own alphabetical run. Panels d and f
#: are ordinary panels in most figures, and both routinely carry a P value, so
#: membership here must never by itself demote a panel.
AMBIGUOUS_LETTERS = frozenset("nprtzFPRTN")

#: Species abbreviations whose leading letter looks like a panel label.
SPECIES_PREFIX = re.compile(
    r"\b(?:E|S|C|D|B|M|H|A|T|P|L|N|R|V|X|Y)\.\s*(?:coli|cerevisiae|elegans|"
    r"melanogaster|subtilis|musculus|sapiens|thaliana|aureus|pombe|rerio|"
    r"tropicalis|laevis|typhimurium|pneumoniae|albicans|niger)\b",
    re.IGNORECASE,
)

#: Dashes used in ranges, including the unicode ones journals favour.
DASHES = "‐‑‒–—―-"
_DASH_CLASS = "[" + re.escape(DASHES) + "]"

#: A panel label: a letter, optionally with a sub-panel suffix.
#: Matches a, A, b2, Aii, C'
_LABEL = r"[A-Za-z](?:[0-9]{1,2}|[ivx]{1,3}|['′])?"

#: One label, or a range/group of them: "a", "b-e", "A, G", "c-f, k, l",
#: "A and B", "A, B and C". Cell Press writes groups out in words.
#:
#: A label may never follow a digit or a dash: "28-d social isolation" would
#: otherwise swallow the real panel d, and "5-min trial" would start a group.
#: A letter IS allowed before it, because Science and Cell deliver labels glued
#: to the previous word ("...orthogonal enzymesA) Schematic...").
_JOIN = rf"(?:\s*,\s*|{_DASH_CLASS}|\s+and\s+|\s*,\s*and\s+|\s+to\s+)"
_LABEL_GROUP = rf"(?<![0-9{re.escape(DASHES)}]){_LABEL}(?:{_JOIN}{_LABEL})*"


PATTERNS: dict[str, re.Pattern[str]] = {
    # (A) or (A-C) or (a, b)
    "paren": re.compile(rf"\((?P<labels>{_LABEL_GROUP})\)\s*"),
    # A) possibly glued to the previous word: "...enzymesA) Schematic"
    # Must be followed by a capital or a bracket, so ordinary bracketed asides
    # such as "(left)" or "(top 20 trials)" are not read as labels.
    "paren_half": re.compile(
        rf"(?<!\()(?P<labels>{_LABEL_GROUP})\)\s+(?=[A-Z(])"
    ),
    # "a, Caption..." at the start of the body or after a sentence end.
    # The label may also be glued to the previous sentence ("...mice.b, Next"),
    # which is what the delivered XML looks like once bold markup is stripped.
    "sentence": re.compile(
        rf"(?:^|(?<=[.;:])\s{{0,2}})(?P<labels>{_LABEL_GROUP}),\s+"
    ),
    # "a Text. b Text." : bold letters followed directly by a capitalised word.
    # One label only; needs two or more hits to count (see _find_markers).
    "bare": re.compile(
        rf"(?:^|(?<=[.!?])\s{{0,2}})(?P<labels>(?<![\w{re.escape(DASHES)}]){_LABEL})"
        r"\s+(?=[A-Z][a-z])"
    ),
    # "Panels A-C: text" / "Panel B: text"
    "panel_word": re.compile(
        rf"(?:^|(?<=[.!?;])\s{{0,2}})Panels?\s+(?P<labels>{_LABEL_GROUP})\s*:\s*"
    ),
}

#: Words after which a label is a reference to a panel, never a new panel.
REFERENCE_WORDS = frozenset(
    "as in from of to and or with see compare compared comparing similar shown "
    "than vs versus between by for on at also relative using per panel panels "
    "fig figs figure figures table tables left right top bottom upper lower "
    "middle inset insets same like unlike versus except including excluding "
    "within across after before during into onto via under over".split()
)

#: Abbreviations whose full stop is not a sentence end.
_ABBREVIATIONS = frozenset("fig figs vs al cf approx no ca eg ie etc".split())


@dataclass
class CaptionParse:
    """The result of splitting one caption."""

    title: str = ""
    #: Text that applies to the whole figure (n, statistics, scale bars).
    #: At low confidence this is the WHOLE caption.
    shared: str = ""
    #: label -> the caption text describing that panel.
    panels: dict[str, str] = field(default_factory=dict)
    #: 0.0-1.0. Below ``LOW_CONFIDENCE`` the caller teaches the whole figure.
    confidence: float = 0.0
    style: str = "none"
    notes: list[str] = field(default_factory=list)

    @property
    def labels(self) -> list[str]:
        return list(self.panels)


LOW_CONFIDENCE = 0.5

#: Caption sentences that describe the whole figure rather than one panel.
_SHARED_CUES = re.compile(
    r"\b(?:data (?:are|is) (?:shown|presented)|mean\s*[±+]|error bars?|"
    r"scale bars?|\*+\s*P|P\s*<|n\s*=\s*\d+\s*(?:mice|animals|cells|biological)|"
    r"two-tailed|one-way|two-way|ANOVA|t-test|significant|source data)\b",
    re.IGNORECASE,
)


def normalise(text: str) -> str:
    """Tidy unicode and whitespace without changing the wording.

    Journals mix unicode dashes, non-breaking spaces and look-alike letters;
    one corpus paper had a Cyrillic 'c' inside a tool name.
    """
    text = unicodedata.normalize("NFKC", text)
    text = text.replace(" ", " ")
    return re.sub(r"\s+", " ", text).strip()


def _split_group(group: str) -> list[str]:
    group = re.sub(r"\s*,?\s+and\s+", ",", group.strip())
    return [p for p in re.split(r"\s*,\s*", group.strip()) if p]


_RANGE = re.compile(rf"^({_LABEL})\s*(?:{_DASH_CLASS}|\s+to\s+)\s*({_LABEL})$")


def _simple_range(part: str) -> tuple[str, str] | None:
    """(start, end) when ``part`` is a range of two bare single letters."""
    m = _RANGE.match(part)
    if m and len(m.group(1)) == 1 and len(m.group(2)) == 1:
        return m.group(1), m.group(2)
    return None


def _ascending(start: str, end: str) -> bool:
    return ord(start) < ord(end) and start.islower() == end.islower()


def _group_is_valid(group: str) -> bool:
    """False when a hyphenated pair cannot be a panel range.

    "I-E" and "E-I" in "(I-E and E-I)" are synapse types. A descending, equal
    or mixed-case pair proves the whole parenthesis is notation, not labels.
    """
    for part in _split_group(group):
        rng = _RANGE.match(part)
        if not rng:
            continue
        start, end = rng.group(1), rng.group(2)
        if len(start) == 1 and len(end) == 1:
            if not _ascending(start, end):
                return False
        elif start[0].lower() != end[0].lower() and not _ascending(start[0], end[0]):
            return False
    return True


def expand_labels(group: str) -> list[str]:
    """Expand a label group into individual labels.

    Only an ascending range of two same-case single letters is expanded;
    anything else ("B1-B2", "a-C", "I-E") stays as the two ends as written.

    >>> expand_labels("b-e")
    ['b', 'c', 'd', 'e']
    >>> expand_labels("A, G")
    ['A', 'G']
    >>> expand_labels("c-f, k, l")
    ['c', 'd', 'e', 'f', 'k', 'l']
    >>> expand_labels("I-E")
    ['I', 'E']
    """
    out: list[str] = []
    for part in _split_group(group):
        rng = _RANGE.match(part)
        if rng:
            start, end = rng.group(1), rng.group(2)
            if len(start) == 1 and len(end) == 1 and _ascending(start, end):
                out.extend(chr(c) for c in range(ord(start), ord(end) + 1))
                continue
            out.extend([start, end])
        else:
            out.append(part)
    return out


def _mask_traps(text: str) -> str:
    """Blank out stretches that would otherwise parse as labels.

    Replaces them with spaces so every character offset stays valid.
    """
    masked = text
    for m in SPECIES_PREFIX.finditer(text):
        masked = masked[: m.start()] + " " * (m.end() - m.start()) + masked[m.end() :]
    return masked


def _is_plausible_run(labels: list[str]) -> bool:
    """True when the labels look like a panel sequence rather than noise.

    A real figure starts at 'a' or 'A' and mostly runs in order. Legend keys
    such as "U, untransfected. S, BirA-R118S." do neither.

    Sub-panels repeat their parent letter (B1, B2), so we compare the distinct
    letters in order of first appearance rather than every label.
    """
    if not labels:
        return False
    firsts = [lab[0] for lab in labels]
    if firsts[0] not in "aA":
        return False
    seen: list[str] = []
    for ch in firsts:
        if ch not in seen:
            seen.append(ch)
    if len(seen) == 1:
        return True
    in_order = sum(1 for x, y in zip(seen, seen[1:]) if ord(y.lower()) > ord(x.lower()))
    return in_order / (len(seen) - 1) >= 0.7


@dataclass
class _Marker:
    start: int
    end: int
    group: str
    labels: list[str]
    strict: bool


def _context(text: str, pos: int, style: str, rejected_ends: set[int]) -> str | None:
    """Classify where a bracketed label sits: 'strict', 'loose' or None.

    strict: caption start, sentence end, ``;``/``:``/``,`` list separator, or
            glued to the previous word (how bold markup looks once stripped).
    loose:  after a plain word. Only acceptable if it is the next letter in the
            run (checked by the caller).
    None:   a back-reference ("as in (B)", "from (C)", "(left)").
    """
    j = pos
    while j > 0 and text[j - 1] == " ":
        j -= 1
    gap = pos - j
    if j == 0:
        return "strict"
    prev = text[j - 1]
    if prev in ".!?":
        if prev == ".":
            m = re.search(r"([A-Za-z]+)\.$", text[:j])
            if m and m.group(1).lower() in _ABBREVIATIONS:
                return None
        return "strict"
    if prev in ";:":
        return "strict"
    if prev == ",":
        return None if (j - 1) in rejected_ends else "strict"
    if gap == 0:
        if style == "paren_half" and not (prev.islower() or prev in ")]"):
            return None  # "MAP2) Neurons" must not yield a label P2
        return "strict" if (prev.isalnum() or prev in ")]") else None
    words = re.findall(r"[A-Za-z]+", text[max(0, j - 40) : j])
    if words and words[-1].lower() in REFERENCE_WORDS:
        return None
    return "loose"


def _find_markers(style: str, body: str, masked: str) -> list[_Marker]:
    pattern = PATTERNS[style]
    found: list[_Marker] = []
    rejected_ends: set[int] = set()
    contextual = style in ("paren", "paren_half")
    for m in pattern.finditer(masked):
        group = m.group("labels")
        pos = m.start() if style == "paren" else m.start("labels")
        if not _group_is_valid(group):
            rejected_ends.add(m.end("labels") + (1 if style == "paren" else 0))
            continue
        strict = True
        if contextual:
            ctx = _context(masked, pos, style, rejected_ends)
            if ctx is None:
                rejected_ends.add(m.end("labels") + (1 if style == "paren" else 0))
                continue
            strict = ctx == "strict"
            # "Figure 3(A and B) Activity": glued after a digit is a label only
            # when capitalised text follows, else it is "see Fig. 3(B), where".
            if pos > 0 and masked[pos - 1].isdigit() and not re.match(
                r"\s*[A-Z(]", masked[m.end() :]
            ):
                continue
        found.append(_Marker(m.start(), m.end(), group, expand_labels(group), strict))

    # Loose markers count only when they continue the run exactly (same letter
    # for sub-panels, or the next one), and never open it.
    kept: list[_Marker] = []
    last: str | None = None
    for mk in found:
        first = mk.labels[0][0].lower() if mk.labels else ""
        if not mk.strict:
            ok = last is not None and (
                first == last or ord(first) == ord(last) + 1
            )
            if not ok:
                continue
        kept.append(mk)
        last = mk.labels[-1][0].lower() if mk.labels else last
    if style == "bare" and len({lab for mk in kept for lab in mk.labels}) < 2:
        return []
    return kept


def _sequence_problems(labels: list[str]) -> dict[str, list[str]]:
    """Describe how the label sequence departs from a, b, c ..."""
    problems: dict[str, list[str]] = {}
    dups = sorted(lab for lab, n in Counter(labels).items() if n > 1)
    if dups:
        problems["duplicate"] = dups
    runs: list[str] = []
    for lab in labels:
        ch = lab[0].lower()
        if not runs or runs[-1] != ch:
            runs.append(ch)
    order = [f"{x}->{y}" for x, y in zip(runs, runs[1:]) if ord(y) < ord(x)]
    gaps = [f"{x}->{y}" for x, y in zip(runs, runs[1:]) if ord(y) > ord(x) + 1]
    if order:
        problems["out_of_order"] = order
    if gaps:
        problems["gap"] = gaps
    if len({lab[0].isupper() for lab in labels}) > 1:
        problems["mixed_case"] = ["upper and lower case labels in one caption"]
    return problems


def _whole(text: str, style: str, confidence: float, notes: list[str],
           panels: dict[str, str] | None = None) -> CaptionParse:
    """A parse the caller should not trust: the whole caption goes in ``shared``."""
    return CaptionParse(
        title="", shared=text, panels=panels or {}, confidence=confidence,
        style=style, notes=notes,
    )


def parse_caption(caption: str) -> CaptionParse:
    """Split a caption into title, shared text and per-panel fragments."""
    body = normalise(caption)
    if not body:
        return CaptionParse(notes=["empty caption"])
    masked = _mask_traps(body)

    # Try every style and keep the one that yields the best-formed panel run,
    # not simply the most matches. Quality is judged on the run, so noise in
    # one style cannot beat the correct one by count alone.
    candidates: list[tuple[float, str, list[_Marker]]] = []
    for style in PATTERNS:
        hits = _find_markers(style, body, masked)
        if not hits:
            continue
        labels = [lab for mk in hits for lab in mk.labels]
        quality = len(labels) * (1.0 if _is_plausible_run(labels) else 0.15)
        if style in ("paren", "panel_word"):
            quality *= 1.15  # least ambiguous styles
        candidates.append((quality, style, hits))

    if not candidates:
        return CaptionParse(
            title="",
            shared=body,
            confidence=0.0,
            style="none",
            notes=["no panel labels found; teach the whole figure"],
        )

    _, style, hits = max(candidates, key=lambda c: c[0])
    all_labels = [lab for mk in hits for lab in mk.labels]

    # Reject a parse that looks like legend keys rather than panels.
    if not _is_plausible_run(all_labels):
        return _whole(
            body, style, 0.2,
            ["labels do not form a plausible panel run "
             f"({', '.join(all_labels[:8])}); teach the whole figure"],
        )

    # Text before the first label belongs to no panel: it is the title.
    title = body[: hits[0].start].strip()

    fragments: list[tuple[list[str], str]] = []
    for i, mk in enumerate(hits):
        stop = hits[i + 1].start if i + 1 < len(hits) else len(body)
        fragments.append((mk.labels, body[mk.end : stop].strip()))

    # Letters that continue the figure's own alphabetical run are panels, even
    # when they are also statistical symbols (d, f, n and t are all common
    # panel letters). Only a letter that breaks the run can be statistics.
    expected = {chr(c) for c in range(ord("a"), ord("a") + len(fragments) + 2)}
    expected |= {ch.upper() for ch in expected}

    panels: dict[str, str] = {}
    shared_bits: list[str] = []
    for labels, fragment in fragments:
        is_stat_symbol = (
            len(labels) == 1
            and labels[0] in AMBIGUOUS_LETTERS
            and labels[0] not in expected
            and _SHARED_CUES.search(fragment)
        )
        if is_stat_symbol:
            shared_bits.append(fragment)
            continue
        for lab in labels:
            panels[lab] = (panels.get(lab, "") + " " + fragment).strip()

    # Trailing statistics sentences apply to the whole figure.
    if panels:
        last = list(panels)[-1]
        sentences = re.split(r"(?<=[.])\s+", panels[last])
        keep: list[str] = []
        for i, sent in enumerate(sentences):
            if i > 0 and _SHARED_CUES.search(sent):
                shared_bits.extend(sentences[i:])
                break
            keep.append(sent)
        panels[last] = " ".join(keep).strip()

    confidence, notes = _assess(all_labels, panels, style)
    if confidence < LOW_CONFIDENCE:
        # Keep every word reachable for a caller that ignores the panels.
        return _whole(body, style, confidence, notes, panels)

    return CaptionParse(
        title=title,
        shared=" ".join(shared_bits).strip(),
        panels=panels,
        confidence=confidence,
        style=style,
        notes=notes,
    )


def _assess(labels: list[str], panels: dict[str, str], style: str) -> tuple[float, list[str]]:
    """How much to trust this parse (0 to 1), and why not."""
    if not panels:
        return 0.0, ["no panels"]
    problems = _sequence_problems(labels)
    notes: list[str] = []
    if "gap" in problems:
        notes.append(f"gap in the label sequence: {', '.join(labels)}")
    if "out_of_order" in problems:
        notes.append(f"labels out of order ({', '.join(problems['out_of_order'])}): {', '.join(labels)}")
    if "duplicate" in problems:
        notes.append(f"repeated label(s) {', '.join(problems['duplicate'])}: {', '.join(labels)}")
    if "mixed_case" in problems:
        notes.append("upper and lower case panel labels are mixed")

    score = 0.45
    if labels and labels[0][0] in "aA":
        score += 0.2
    if not problems:
        score += 0.15
    # Panels with no text of their own usually mean a bad split.
    empty = sum(1 for v in panels.values() if len(v) < 10)
    score -= 0.1 * min(empty, 3)
    if style in ("paren", "panel_word"):  # the least ambiguous styles
        score += 0.1
    if len(panels) >= 2:
        score += 0.1
    score = min(score, 0.95)  # a heuristic parse is never certain
    if "duplicate" in problems or "out_of_order" in problems:
        score = min(score, 0.3)
    if "gap" in problems or "mixed_case" in problems:
        score = min(score, 0.4)
    return max(0.0, score), notes
