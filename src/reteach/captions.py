"""Split a figure caption into its per-panel fragments.

This is the hardest text step in ingest, and every rule here comes from a
failure measured on real papers (see research/neurobiology/REPORT.md section
5.3 and research/biotech/REPORT.md section 5.3).

Three label styles cover the corpus:

  bold          <bold>a</bold>, Caption text...     (Nature, Cell)
  parenthesised (A) Caption text...                 (eLife, PLoS)
  sentence-start a, Caption text...                 (J Neurosci house style)

Known traps this module must survive:

  - sub-panel labels: ``A1``, ``Ai``, ``A'``, ``B1-B2``   (42% of neuro figures)
  - ranges and groups: ``b-e``, ``c-f, k, l``, ``A, G``
  - italic single letters that are statistics, not panels: n, p, r, t
  - legend keys shaped like labels: ``U, untransfected. S, BirA-R118S.``
  - species abbreviations: ``E. coli`` parsing as panel ``E``
  - labels glued to the preceding word: ``...enzymesA) Schematic...``

When the parse is doubtful we say so rather than guessing: the caller shows
low confidence to the reader and falls back to teaching the whole figure.
"""

from __future__ import annotations

import re
import unicodedata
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
    # The label group must not be preceded by a word character or a dash:
    # "28-d social isolation" would otherwise consume the real panel d.
    "sentence": re.compile(
        rf"(?:^|(?<=[.;:])\s{{0,2}})(?P<labels>{_LABEL_GROUP}),\s+"
    ),
}


@dataclass
class CaptionParse:
    """The result of splitting one caption."""

    title: str = ""
    #: Text that applies to the whole figure (n, statistics, scale bars).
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
    text = text.replace(" ", " ")
    return re.sub(r"\s+", " ", text).strip()


def expand_labels(group: str) -> list[str]:
    """Expand a label group into individual labels.

    >>> expand_labels("b-e")
    ['b', 'c', 'd', 'e']
    >>> expand_labels("A, G")
    ['A', 'G']
    >>> expand_labels("c-f, k, l")
    ['c', 'd', 'e', 'f', 'k', 'l']
    """
    out: list[str] = []
    # "A and B" / "A, B and C" are written out in words by some journals.
    group = re.sub(r"\s*,?\s+and\s+", ",", group.strip())
    for part in re.split(r"\s*,\s*", group.strip()):
        rng = re.match(rf"^({_LABEL})\s*(?:{_DASH_CLASS}|\s+to\s+)\s*({_LABEL})$", part)
        if rng:
            start, end = rng.group(1), rng.group(2)
            # Only expand a simple single-letter range; A1-A4 stays as written.
            if len(start) == 1 and len(end) == 1 and start.isalpha() and end.isalpha():
                if ord(start) <= ord(end) and start.islower() == end.islower():
                    out.extend(chr(c) for c in range(ord(start), ord(end) + 1))
                    continue
            out.extend([start, end])
        elif part:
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


def _split_title(text: str) -> tuple[str, str]:
    """Separate a leading title sentence from the rest of the caption.

    Nature and Cell captions open with a title sentence that belongs to no
    panel. In the delivered XML the title usually runs straight into the first
    label with no space at all ("...vocalizations.a, RAm Nts neurons..." or
    "...Behavior(A) Place cell..."), because the markup that separated them was
    stripped. So we cut at the first point where a panel label begins, not at
    the first sentence end.
    """
    if re.match(rf"^\(?{_LABEL_GROUP}[,)]", text):
        return "", text  # the caption opens with a label; no title

    group = _LABEL_GROUP
    candidates = [
        # "...vocalizations.a, RAm Nts..." — label after a sentence end.
        rf"(?<=[.!?])\s*(?={group},\s)",
        # "...Behavior(A) Place cell..." — bracketed label, glued or spaced.
        rf"(?=\({group}\)\s*[A-Z(])",
        # "...orthogonal enzymesA) Schematic..." — half-bracket glued to a word.
        rf"(?<=[a-z])(?={group}\)\s)",
    ]
    # Cut at the EARLIEST label, so the title can never swallow the first
    # panels. Cell captions open "...related to Figure 3(A and B) Activity...",
    # where cutting at a later label would lose panels A and B entirely.
    starts = [
        m.start()
        for m in (re.search(p, text) for p in candidates)
        if m is not None and 10 <= m.start() <= 300
    ]
    if starts:
        cut = min(starts)
        return text[:cut].strip(), text[cut:].strip()
    return "", text


def parse_caption(caption: str) -> CaptionParse:
    """Split a caption into title, shared text and per-panel fragments."""
    text = normalise(caption)
    if not text:
        return CaptionParse(notes=["empty caption"])

    title, body = _split_title(text)
    masked = _mask_traps(body)

    # Try every style and keep the one that yields the best-formed panel run,
    # not simply the most matches. `paren_half` in particular fires on ordinary
    # bracketed text inside a caption ("(left)", "(top 20 trials)"), so judging
    # by count alone lets noise beat the correct style.
    candidates: list[tuple[float, str, list[tuple[int, int, str]]]] = []
    for style, pattern in PATTERNS.items():
        hits = [
            (m.start(), m.end(), m.group("labels"))
            for m in pattern.finditer(masked)
        ]
        if not hits:
            continue
        labels = [lab for _, _, g in hits for lab in expand_labels(g)]
        quality = len(labels) * (1.0 if _is_plausible_run(labels) else 0.15)
        if style == "paren":
            quality *= 1.15  # least ambiguous style
        candidates.append((quality, style, hits))

    if not candidates:
        return CaptionParse(
            title=title,
            shared=body,
            confidence=0.0,
            style="none",
            notes=["no panel labels found; teach the whole figure"],
        )

    _, style, hits = max(candidates, key=lambda c: c[0])
    if not hits:
        return CaptionParse(
            title=title,
            shared=body,
            confidence=0.0,
            style="none",
            notes=["no panel labels found; teach the whole figure"],
        )

    # Cut the caption at each label and keep the text up to the next one.
    fragments: list[tuple[list[str], str]] = []
    for i, (start, end, group) in enumerate(hits):
        stop = hits[i + 1][0] if i + 1 < len(hits) else len(body)
        fragments.append((expand_labels(group), body[end:stop].strip()))

    all_labels = [lab for labels, _ in fragments for lab in labels]
    notes: list[str] = []

    # Reject a parse that looks like legend keys rather than panels.
    if not _is_plausible_run(all_labels):
        return CaptionParse(
            title=title,
            shared=body,
            confidence=0.2,
            style=style,
            notes=[
                "labels do not form a plausible panel run "
                f"({', '.join(all_labels[:8])}); teach the whole figure"
            ],
        )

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

    confidence = _score(all_labels, panels, style)
    if _has_gaps(all_labels):
        notes.append(f"gap in the label sequence: {', '.join(all_labels)}")

    return CaptionParse(
        title=title,
        shared=" ".join(shared_bits).strip(),
        panels=panels,
        confidence=confidence,
        style=style,
        notes=notes,
    )


def _has_gaps(labels: list[str]) -> bool:
    """True when the first letters skip one, e.g. a, b, d."""
    firsts = sorted({lab[0].lower() for lab in labels if lab[:1].isalpha()})
    if len(firsts) < 2:
        return False
    return ord(firsts[-1]) - ord(firsts[0]) + 1 != len(firsts)


def _score(labels: list[str], panels: dict[str, str], style: str) -> float:
    """How much to trust this parse, from 0 to 1."""
    if not panels:
        return 0.0
    score = 0.45
    if labels and labels[0][0] in "aA":
        score += 0.2
    if not _has_gaps(labels):
        score += 0.15
    # Panels with no text of their own usually mean a bad split.
    empty = sum(1 for v in panels.values() if len(v) < 10)
    score -= 0.1 * min(empty, 3)
    if style == "paren":  # the least ambiguous style
        score += 0.1
    if len(panels) >= 2:
        score += 0.1
    return max(0.0, min(1.0, score))
