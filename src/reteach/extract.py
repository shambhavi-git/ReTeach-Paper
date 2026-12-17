"""Deterministic extraction from paper text. No model is involved.

Everything returned carries the exact text it was read from, so a verifier can
check it against the span it came from.

  abbreviations()        Schwartz-Hearst abbreviation definitions
  statistics_facts()     n, P values, tests, summary statistics, replicates
  assign_shared_caption() which panels a figure-wide caption clause names
  number_tokens()        (number, unit) pairs for strict number verification
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Iterable, Optional

from .refs import DASHES, parse_label_group

_D = "[" + re.escape(DASHES) + "]"

# --------------------------------------------------------------------------
# number words
# --------------------------------------------------------------------------

_ONES = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
         "eighty": 80, "ninety": 90}
_WORD_NUM = {**_ONES, **_TENS, "hundred": 100}
_WORD_ALT = "|".join(
    sorted(
        [f"{t}[- ](?:one|two|three|four|five|six|seven|eight|nine)" for t in _TENS]
        + list(_WORD_NUM),
        key=len,
        reverse=True,
    )
)


def words_to_int(s: str) -> Optional[int]:
    """"seven" -> 7, "twenty-one" -> 21, "one hundred" is not handled (None)."""
    s = s.strip().lower().replace(" ", "-")
    if s in _WORD_NUM:
        return _WORD_NUM[s]
    a, _, b = s.partition("-")
    if a in _TENS and b in _ONES and 1 <= _ONES[b] <= 9:
        return _TENS[a] + _ONES[b]
    return None


def _num_value(s: str) -> str:
    """Normalise a matched number (digits or word) to a digit string."""
    s = s.strip()
    if re.fullmatch(r"[A-Za-z][A-Za-z -]*", s):
        v = words_to_int(s)
        return str(v) if v is not None else s
    s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)
    s = re.sub(rf"\s*{_D}\s*", "-", s)
    if s.startswith("."):
        s = "0" + s
    return s


# --------------------------------------------------------------------------
# abbreviations (Schwartz & Hearst 2003)
# --------------------------------------------------------------------------


@dataclass
class Abbreviation:
    short: str
    long: str
    span_id: str
    quote: str  # verbatim substring containing the definition


def _is_valid_short(s: str) -> bool:
    if not (2 <= len(s) <= 10):
        return False
    if len(s.split()) > 2:
        return False
    if not s[0].isalnum():
        return False
    if not any(c.isalpha() for c in s):
        return False
    # Real abbreviations carry a capital ("mRNA", "kDa", "LAMP1"); this keeps
    # "(see)" or "(mice)" from being read as definitions.
    return any(c.isupper() for c in s)


def _best_long_form(short: str, long: str) -> Optional[str]:
    """Schwartz-Hearst: match short-form characters right to left in ``long``."""
    s_i = len(short) - 1
    l_i = len(long) - 1
    while s_i >= 0:
        c = short[s_i].lower()
        if not c.isalnum():
            s_i -= 1
            continue
        while l_i >= 0 and (
            long[l_i].lower() != c or (s_i == 0 and l_i > 0 and long[l_i - 1].isalnum())
        ):
            l_i -= 1
        if l_i < 0:
            return None
        l_i -= 1
        s_i -= 1
    l_i = long.rfind(" ", 0, l_i + 1) + 1
    return long[l_i:]


_SENT_CUT = re.compile(r"[;:]\s|[.!?]\s+(?=[A-Z])")


def _window(text: str, end: int, max_words: int) -> tuple[int, str]:
    """The (start, text) of up to ``max_words`` words before ``end``, within one sentence."""
    pre = text[:end].rstrip()
    cut = 0
    for m in _SENT_CUT.finditer(pre):
        cut = m.end()
    words = list(re.finditer(r"\S+", pre[cut:]))
    words = words[-max_words:]
    if not words:
        return end, ""
    start = cut + words[0].start()
    return start, pre[start:]


def _max_words(short: str) -> int:
    n = sum(1 for c in short if c.isalnum())
    return min(n + 5, n * 2)


def _try_pair(short: str, long_text: str) -> Optional[str]:
    long_text = long_text.strip()
    if not long_text or not _is_valid_short(short):
        return None
    best = _best_long_form(short, long_text)
    if not best:
        return None
    n_words = len(best.split())
    if n_words > _max_words(short) or len(best) <= len(short):
        return None
    if best.strip().lower() == short.lower():
        return None
    return best


def _abbrevs_in(text: str) -> list[tuple[str, str, str]]:
    """(short, long, quote) in order of appearance."""
    out: list[tuple[str, str, str]] = []
    for m in re.finditer(r"\(([^()]{2,120})\)", text):
        inner = m.group(1).strip()
        open_i = m.start()
        # Case A: long form (SHORT)
        short = re.split(r"[,;]", inner)[0].strip()
        if _is_valid_short(short):
            start, win = _window(text, open_i, _max_words(short))
            best = _try_pair(short, win)
            if best:
                long_start = start + win.rfind(best) if best in win else start
                out.append((short, best, text[long_start : m.end()]))
                continue
        # Case B: SHORT (long form)
        before = text[:open_i].rstrip()
        tok = re.search(r"([^\s(]+)$", before)
        if tok:
            short_b = tok.group(1).strip(".,;:")
            if _is_valid_short(short_b) and len(inner.split()) >= 2:
                best = _try_pair(short_b, inner)
                if best and len(best.split()) <= _max_words(short_b):
                    out.append((short_b, best, text[tok.start(1) : m.end()]))
    return out


def abbreviations(texts: Iterable[tuple[str, str]]) -> list[Abbreviation]:
    """Abbreviation definitions from (span_id, text) pairs. First definition wins."""
    seen: dict[str, Abbreviation] = {}
    for span_id, text in texts:
        text = unicodedata.normalize("NFKC", text)
        for short, long, quote in _abbrevs_in(text):
            if short not in seen:
                seen[short] = Abbreviation(short, long, span_id, quote)
    return list(seen.values())


# --------------------------------------------------------------------------
# statistics
# --------------------------------------------------------------------------


@dataclass
class StatFact:
    kind: str  # "n" | "p" | "test" | "summary" | "replicates"
    text: str  # exact matched text
    span_id: str
    value: Optional[str] = None
    unit: Optional[str] = None


_UNITS = (
    r"mice|mouse|animals?|rats?|cells?|neurons?|slices?|sessions?|experiments?|"
    r"replicates?|samples?|patients?|subjects?|participants?|cultures?|embryos?|"
    r"larvae|fish|flies|worms|organoids?|images?|fields?|sections?|recordings?|"
    r"trials?|dishes|wells|coverslips?|plates?|litters?|pups|monkeys?|"
    r"individuals?|cohorts?|donors?|clones?|spines?|dendrites?|axons?|"
    r"synapses|puncta|eggs?|oocytes?|hemispheres?|brains?|tumou?rs?|"
    r"groups?|batches|repeats?|biopsies|lines"
)
_NUMBER = (
    rf"(?:\d{{1,3}}(?:,\d{{3}})+|\d+)(?:\s*{_D}\s*(?:\d{{1,3}}(?:,\d{{3}})+|\d+))?|{_WORD_ALT}"
)
_ADJ = (
    r"(?:independent|biological|technical|individual|different|separate|total|"
    r"male|female|adult|wild-type|WT|control|transfected|young|aged|distinct|"
    r"cultured|primary|animal|mouse|rat|human|brain|acute|hippocampal|cortical)"
)
_N_RE = re.compile(
    rf"(?<![A-Za-z0-9])[nN]\s*=\s*(?P<num>{_NUMBER})"
    rf"(?:\s+(?:{_ADJ}\s+){{0,2}}(?P<unit>{_UNITS}|per\s+(?:group|condition|genotype|treatment|animal|mouse)))?"
    rf"(?P<tail>\s+(?:from|in|across|obtained from|derived from)\s+(?P<num2>{_NUMBER})\s+"
    rf"(?:{_ADJ}\s+){{0,2}}(?P<unit2>{_UNITS}))?",
    re.I,
)
_BARE_N_RE = re.compile(
    rf"(?<=\bfrom )(?P<num>{_NUMBER})\s+(?:{_ADJ}\s+){{0,2}}(?P<unit>{_UNITS})\b|"
    rf"(?<=\bof )(?P<num_b>{_NUMBER})\s+(?:{_ADJ}\s+){{0,2}}(?P<unit_b>{_UNITS})\b|"
    rf"(?<=\bin )(?P<num_c>{_NUMBER})\s+(?:{_ADJ}\s+){{0,2}}(?P<unit_c>{_UNITS})\b|"
    rf"(?<=\bacross )(?P<num_d>{_NUMBER})\s+(?:{_ADJ}\s+){{0,2}}(?P<unit_d>{_UNITS})\b|"
    rf"(?<=\busing )(?P<num_e>{_NUMBER})\s+(?:{_ADJ}\s+){{0,2}}(?P<unit_e>{_UNITS})\b",
    re.I,
)
_P_RE = re.compile(
    r"(?<![A-Za-z0-9])(?P<stars>\*{1,4}\s*)?[Pp](?:[\s-]*values?)?\s*"
    r"(?P<op><=|>=|≤|≥|<|>|=|≈|~)\s*"
    r"(?P<val>(?:\d*\.\d+|\d+)(?:\s*(?:[×x]\s*10\s*[−–-]?\s*\d+|e[−-]?\d+))?)",
)
_SIG_RE = re.compile(r"(?<![A-Za-z0-9])\*{1,4}\s*P\b")  # stars alone are not facts

_TEST_PATTERNS = [
    r"(?:(?:(?:one|two)[- ]tailed|(?:un)?paired|Student['’]?s|Welch['’]?s|"
    r"two-sample|one-sample)[,]?\s+){0,3}t[- ]?tests?",
    r"(?:(?:(?:one|two|three)[- ]way|\(?repeated[- ]measures\)?|RM|mixed[- ]effects?|"
    r"nested|Welch['’]?s)[,]?\s+){0,3}ANOVAs?",
    rf"Mann{_D}+Whitney(?:\s+U)?(?:\s+tests?)?",
    r"Wilcoxon(?:\s+(?:signed[- ]rank|rank[- ]sum|matched[- ]pairs))?(?:\s+tests?)?",
    rf"Kruskal{_D}+Wallis(?:\s+(?:H\s+)?tests?)?",
    r"(?:χ\s*2|χ²|chi[- ]?squared?)(?:\s+tests?)?",
    r"Fisher['’]?s\s+exact(?:\s+tests?)?",
    r"(?:Tukey|Bonferroni|[ŠS]id[aá]k|Dunnett|Holm|Dunn)(?:['’]s)?(?:-corrected)?"
    r"(?:\s+(?:HSD|multiple[- ]comparisons?|post[- ]?hoc|correction|tests?))*",
    rf"Kolmogorov{_D}+Smirnov(?:\s+tests?)?",
    r"(?:Pearson|Spearman)(?:['’]s)?(?:\s+(?:rank[- ])?(?:correlations?|coefficients?|r))?",
    r"(?:generali[sz]ed\s+)?linear\s+mixed[- ](?:effects?\s+)?model(?:s|ing)?",
    r"permutation\s+tests?",
    r"bootstrap(?:ped|ping)?(?:\s+(?:tests?|resampling|confidence\s+intervals?))?",
]
_TEST_RE = re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(_TEST_PATTERNS) + r")(?![A-Za-z0-9])", re.I)

_ERR = (
    r"s\.?\s?e\.?\s?m\.?|SEM|SD|s\.?\s?d\.?|SE|s\.?\s?e\.?|"
    r"standard\s+(?:error(?:\s+of\s+the\s+mean)?|deviation)|95\s?%\s*CI|CI"
)
_SUMMARY_RE = re.compile(
    rf"(?<![A-Za-z0-9])(?:mean\s*[±+]\s*(?P<err>{_ERR})(?![A-Za-z0-9])|"
    rf"median\s*(?:\(\s*(?P<spread>IQR|interquartile\s+range|range|[Qq]1\s*{_D}\s*[Qq]3)\s*\))?|"
    rf"error\s+bars?\s+(?:show|represent|indicate|denote|are|display)s?\s+(?:the\s+)?"
    rf"(?:mean\s*[±]\s*)?(?P<err2>{_ERR})(?![A-Za-z0-9]))",
    re.I,
)
_REP_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:(?P<kind>biological|technical|independent)\s+"
    r"(?:biological\s+)?(?P<noun>replicates?|experiments?|repeats?|cultures?|trials?)|"
    r"(?P<tri>triplicates?|duplicates?|quadruplicates?))(?![A-Za-z0-9])",
    re.I,
)


def _norm_unit(u: Optional[str]) -> Optional[str]:
    return re.sub(r"\s+", " ", u.lower()) if u else None


def _err_code(e: str) -> str:
    e = re.sub(r"[\s.]", "", e.lower())
    if e in ("sem", "se", "standarderror", "standarderrorofthemean"):
        return "sem" if e != "se" else "se"
    if e in ("sd", "standarddeviation"):
        return "sd"
    if e in ("95%ci", "ci"):
        return "ci"
    return e


def statistics_facts(span_id: str, text: str) -> list[StatFact]:
    """Deterministic statistics candidates, each with its exact matched text."""
    text = unicodedata.normalize("NFKC", text)
    facts: list[StatFact] = []
    taken: list[tuple[int, int]] = []

    for m in _N_RE.finditer(text):
        end = m.end("unit") if m.group("unit") and not m.group("tail") else m.end()
        if not m.group("unit") and not m.group("tail"):
            end = m.end("num")
        full = text[m.start() : end]
        unit = _norm_unit(m.group("unit"))
        facts.append(StatFact("n", full, span_id, _num_value(m.group("num")), unit))
        if m.group("tail"):
            sub = text[m.start("num2") : m.end("unit2")]
            facts.append(
                StatFact("n", sub, span_id, _num_value(m.group("num2")), _norm_unit(m.group("unit2")))
            )
        taken.append((m.start(), end))

    for m in _BARE_N_RE.finditer(text):
        g = m.lastgroup or ""
        suffix = g[g.index("_") :] if "_" in g else ""
        num = m.group("num" + suffix)
        unit = m.group("unit" + suffix)
        start = m.start("num" + suffix)
        if any(a <= start < b for a, b in taken):
            continue
        facts.append(StatFact("n", text[start : m.end()], span_id, _num_value(num), _norm_unit(unit)))

    for m in _P_RE.finditer(text):
        val = re.sub(r"\s+", "", m.group("val"))
        facts.append(
            StatFact("p", m.group(0).strip(), span_id, f"{m.group('op')}{val}", None)
        )

    spans: list[tuple[int, int]] = []
    for m in _TEST_RE.finditer(text):
        spans.append((m.start(), m.end()))
    # drop matches contained in longer ones
    for a, b in spans:
        if any(c <= a and b <= d and (c, d) != (a, b) for c, d in spans):
            continue
        facts.append(StatFact("test", text[a:b].strip(), span_id, None, None))

    for m in _SUMMARY_RE.finditer(text):
        t = m.group(0).strip()
        err = m.group("err") or m.group("err2")
        if err:
            value = "mean±" + _err_code(err) if m.group("err") else _err_code(err)
        else:
            sp = m.group("spread")
            value = "median" + (f"({re.sub(r'[^a-z0-9]', '', sp.lower())})" if sp else "")
        facts.append(StatFact("summary", t, span_id, value, None))

    for m in _REP_RE.finditer(text):
        if m.group("tri"):
            facts.append(StatFact("replicates", m.group(0), span_id, m.group("tri").lower(), None))
        else:
            facts.append(
                StatFact(
                    "replicates", m.group(0), span_id, m.group("kind").lower(),
                    _norm_unit(m.group("noun")),
                )
            )
    return facts


# --------------------------------------------------------------------------
# shared captions
# --------------------------------------------------------------------------

_NO_SPLIT_BEFORE = re.compile(
    r"(?:\b(?:Fig|Figs|Figure|vs|e\.g|i\.e|et al|approx|ca|Supp|Suppl|No|Eq|cf)\.|\bal\.)$"
)
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\[])")
_CLAUSE_SPLIT = re.compile(r";\s*|,\s*(?:and\s+)?(?=(?:for|in)\s)|\s+and\s+(?=for\s)", re.I)
_CUE = re.compile(
    r"(?<![A-Za-z0-9])(?:in|for|of|on|at|between|from|panels?|plots?|graphs?|data)\s+", re.I
)
_LEAD = re.compile(r"\s*\(?\s*")


def _sentences(text: str) -> list[str]:
    parts: list[str] = []
    buf = ""
    for piece in _SENT_SPLIT.split(text.strip()):
        if buf and _NO_SPLIT_BEFORE.search(buf):
            buf = f"{buf} {piece}"
            continue
        if buf:
            parts.append(buf)
        buf = piece
    if buf:
        parts.append(buf)
    return [p.strip() for p in parts if p.strip()]


def _mentions(clause: str, known: dict[str, str]) -> list[list[str]]:
    """Groups of known panel labels named in a clause (each group = one mention)."""
    groups: list[tuple[int, int, list[str]]] = []

    def add(start: int, end: int, labels: list[str]) -> None:
        got = [known[x.lower()] for x in labels if x.lower() in known]
        if got:
            groups.append((start, end, got))

    # leading "(c, d) ..." / "c, d: ..." / "b-e, ..."
    lead = _LEAD.match(clause)
    g = parse_label_group(clause, lead.end(), adjacent_first=False)
    if g and re.match(r"\s*(?:\)|:|,)", clause[g[1] :]):
        add(0, g[1], g[0])
    # cue words: "in c-e", "for b and c", "panels a, b"
    for cm in _CUE.finditer(clause):
        g = parse_label_group(clause, cm.end(), adjacent_first=False)
        if g:
            add(cm.start(), g[1], g[0])
    # parenthesised groups anywhere: "(c, d)"
    for pm in re.finditer(r"\(\s*", clause):
        g = parse_label_group(clause, pm.end(), adjacent_first=False)
        if g and re.match(r"\s*\)", clause[g[1] :]):
            add(pm.start(), g[1], g[0])
    # merge overlapping mentions (the leading group is also a paren group)
    groups.sort()
    merged: list[tuple[int, int, list[str]]] = []
    for s, e, lab in groups:
        if merged and s < merged[-1][1]:
            continue
        merged.append((s, e, lab))
    return [lab for _, _, lab in merged]


def assign_shared_caption(
    shared_text: str, panel_labels: list[str]
) -> dict[Optional[str], list[str]]:
    """Assign each clause of a figure's shared caption to the panels it names.

    A clause naming panels ("(c, d) Two-tailed t-test.", "Statistics in c-e:
    one-way ANOVA", "For b and c, n = 5 mice") goes under each named label
    (as written in ``panel_labels``). A clause naming no panel goes under
    ``None``: figure-wide, panel assignment not stated. A clause naming
    several separate groups ("n = 5 (b) and n = 3 (c)") cannot be divided
    reliably, so it also goes under ``None``. Clause text is verbatim.
    """
    known = {lab.lower(): lab for lab in panel_labels}
    out: dict[Optional[str], list[str]] = {}

    def put(key: Optional[str], clause: str) -> None:
        bucket = out.setdefault(key, [])
        if clause not in bucket:
            bucket.append(clause)

    text = re.sub(r"\s+", " ", (shared_text or "")).strip()
    for sentence in _sentences(text):
        for clause in _CLAUSE_SPLIT.split(sentence):
            clause = clause.strip()
            if not clause:
                continue
            groups = _mentions(clause, known)
            if len(groups) == 1:
                for lab in groups[0]:
                    put(lab, clause)
            else:
                put(None, clause)
    return out


# --------------------------------------------------------------------------
# number tokens
# --------------------------------------------------------------------------

_PLURALS = {
    "mice": "mouse", "larvae": "larva", "flies": "fly", "dishes": "dish",
    "batches": "batch", "biopsies": "biopsy", "synapses": "synapse",
    "hours": "h", "hrs": "h", "hr": "h", "min": "min", "mins": "min",
    "minutes": "min", "seconds": "s", "sec": "s", "secs": "s", "days": "day",
}
_NUM_TOKEN = re.compile(
    rf"(?<![\w.])(?:(?P<dig>(?:\d{{1,3}}(?:,\d{{3}})+|\d+)(?:\.\d+)?|\.\d+)|(?P<word>(?:{_WORD_ALT})(?!-)))(?![\w]|\.\d)"
    rf"(?:\s*{_D}\s*(?P<dig2>(?:\d{{1,3}}(?:,\d{{3}})+|\d+)(?:\.\d+)?)(?![\w]))?",
    re.I,
)
_AFTER = re.compile(r"\s*(?:(?P<sym>%|°\s?[CF]?)|(?P<word>[A-Za-zµμ]+(?:/[A-Za-z]+)?))")
_BEFORE_N = re.compile(r"(?<![A-Za-z0-9])[nN]\s*=\s*$")
_BEFORE_P = re.compile(r"(?<![A-Za-z0-9])[Pp](?:[\s-]*values?)?\s*(?:<=|>=|≤|≥|<|>|=|≈|~)\s*$")
_BEFORE_R = re.compile(r"(?<![A-Za-z0-9])[rR]\s*=\s*$")
_SKIP_AFTER = {"and", "or", "to", "of", "in", "the", "a", "an", "was", "were", "is", "are",
               "for", "with", "from", "by", "at", "on", "as", "that", "which", "than"}


def _singular(w: str) -> str:
    w = w.lower()
    if w in _PLURALS:
        return _PLURALS[w]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss") and not w.endswith("us"):
        return w[:-1]
    return w


def number_tokens(text: str) -> list[tuple[str, str]]:
    """(normalised number, context keyword) for each number in ``text``.

    The context is the unit or noun right after the number ("7 mice" ->
    ("7", "mouse"), "24 h" -> ("24", "h"), "50%" -> ("50", "%")), else the
    statistic it belongs to ("n = 7" -> ("7", "n"), "P < 0.05" -> ("0.05",
    "p")), else "". A verifier can then require that a claim's "n = 7 mice"
    matches a source number 7 with the same context, not "7 weeks". Number
    words zero to ninety-nine and "hundred" become digits; a number word
    glued to a hyphen ("two-tailed", "one-way") is not a count and is skipped,
    and a bare "one" is only taken when a unit follows.
    """
    text = unicodedata.normalize("NFKC", text)
    out: list[tuple[str, str]] = []
    for m in _NUM_TOKEN.finditer(text):
        raw = m.group("dig") or m.group("word")
        if m.group("word") and m.group("word").lower() == "one":
            nxt = _AFTER.match(text, m.end())
            w = (nxt.group("word") or "").lower() if nxt else ""
            if not (w and re.fullmatch(_UNITS, w, re.I)):
                continue
        if m.group("word") and text[m.end() : m.end() + 1] == "-":
            continue
        first = _num_value(raw)
        nums = [first]
        if m.group("dig2"):
            nums.append(_num_value(m.group("dig2")))
        ctx = ""
        a = _AFTER.match(text, m.end())
        if a:
            if a.group("sym"):
                ctx = re.sub(r"\s", "", a.group("sym"))
            else:
                w = a.group("word")
                if w.lower() not in _SKIP_AFTER:
                    ctx = _singular(w)
        if not ctx:
            before = text[: m.start()]
            if _BEFORE_N.search(before):
                ctx = "n"
            elif _BEFORE_P.search(before):
                ctx = "p"
            elif _BEFORE_R.search(before):
                ctx = "r"
        for n in nums:
            out.append((n, ctx))
    return out
