"""Figure keys and figure-reference parsing.

Replaces the regex in ``pipeline._sentences_citing``. Rules:

  - A figure has a stable key: ``F2`` (main), ``ED3`` (Extended Data),
    ``S3`` (supplementary), ``A1`` (appendix), ``F1-FS2`` (eLife figure
    supplement), ``U4`` (unlabelled, 4th in document order).
  - A panel id is ``key:label`` (``F2:c``); a whole figure is ``key:*``.
  - ``find_figure_refs`` expands every reference in a sentence into one
    ``FigRef`` per (figure, panel). Ranges are expanded ("2a-d" -> a, b, c, d).
  - Anything not determinable is left out or returned as unresolved. Nothing
    is guessed: "Fig. 2 mice" is not a panel reference, "c-Fos" is not panel c,
    and "A1-B2" (not expandable without knowing the figure) yields its two
    endpoints only.

Case: panel labels are kept as written (``FigRef.panel``); ``FigRef.panel_norm``
and ``resolve`` compare case-insensitively.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Optional

DASHES = "‐‑‒–—―−-"
_D = "[" + re.escape(DASHES) + "]"

# --------------------------------------------------------------------------
# figure keys
# --------------------------------------------------------------------------

_K_ELIFE = re.compile(rf"fig(?:ure)?s?\.?\s*(\d+)\s*{_D}+\s*fig(?:ure)?\s*supplement\s*(\d+)")
_K_ED = re.compile(r"extended\s+data\s+fig(?:ure)?s?\.?\s*s?(\d+)")
_K_APP = re.compile(r"appendix\s+fig(?:ure)?s?\.?\s*(\d+)")
_K_SUPP = re.compile(r"supp(?:lementary|lemental|l?\.)\s*fig(?:ure)?s?\.?\s*s?(\d+)")
_K_SFIG = re.compile(r"(?:\bfig(?:ure)?s?\.?\s*s(\d+)|\bs(\d+)\s+fig(?:ure)?)")
_K_PLAIN = re.compile(r"\bfig(?:ure)?s?\.?\s*(\d+)")


def figure_key(label: Optional[str], order: int) -> str:
    """Stable key for a figure label. ``order`` is the 0-based document order."""
    fallback = f"U{order + 1}"
    if not label:
        return fallback
    t = unicodedata.normalize("NFKC", label).lower().strip()
    if not t:
        return fallback
    m = _K_ELIFE.search(t)
    if m:
        return f"F{int(m.group(1))}-FS{int(m.group(2))}"
    m = _K_ED.search(t)
    if m:
        return f"ED{int(m.group(1))}"
    m = _K_APP.search(t)
    if m:
        return f"A{int(m.group(1))}"
    m = _K_SUPP.search(t)
    if m:
        return f"S{int(m.group(1))}"
    m = _K_SFIG.search(t)
    if m:
        return f"S{int(m.group(1) or m.group(2))}"
    m = _K_PLAIN.search(t)
    if m:
        return f"F{int(m.group(1))}"
    return fallback


def panel_id(key: str, label: Optional[str]) -> str:
    """``F2:c``; whole figure (label None or "*") is ``F2:*``."""
    return f"{key}:{'*' if label in (None, '', '*') else label}"


# --------------------------------------------------------------------------
# panel labels
# --------------------------------------------------------------------------

_ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"]

_LABEL = re.compile(
    r"[A-Za-z](?:\d{1,2}|(?:viii|vii|vi|iv|ix|iii|ii|i|v|x)(?![A-Za-z0-9]))?(?![A-Za-z0-9])"
)
#: What may NOT follow a label: "c-Fos", "a-dependent", "e.g.", "i.e."
_BAD_NEXT = re.compile(
    rf"\s*{_D}\s*(?!(?:viii|vii|vi|iv|ix|iii|ii|v|x)(?![A-Za-z0-9]))[A-Za-z]{{2,}}|\.[A-Za-z]"
)
_NEXT_WORD = re.compile(r"\s+([A-Za-z]{2,})")
_RANGE_SEP = re.compile(rf"(?:\s*{_D}\s*|\s+(?:to|through)\s+)")
_LABEL_SEP = re.compile(r"\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+|\s*&\s*")
_BARE_DIGITS = re.compile(r"\d{1,2}(?![A-Za-z0-9])")


def _read_label(text: str, pos: int, article_rule: bool) -> Optional[tuple[str, int]]:
    m = _LABEL.match(text, pos)
    if not m:
        return None
    if _BAD_NEXT.match(text, m.end()):
        return None
    lab = m.group(0)
    if article_rule and lab in ("a", "A", "I"):
        w = _NEXT_WORD.match(text, m.end())
        if w and w.group(1).lower() not in ("and", "or", "to", "through"):
            return None  # the article "a mouse", not panel a
    return lab, m.end()


def _expand(a: str, b: str) -> list[str]:
    """Expand a range of labels; if it cannot be done unambiguously, the two ends."""
    la, lb = a.lower(), b.lower()
    if la in _ROMAN and lb in _ROMAN and (len(lb) > 1 or la == "i") and a.isupper() == b.isupper():
        i, j = _ROMAN.index(la), _ROMAN.index(lb)
        if i <= j:
            seq = _ROMAN[i : j + 1]
            return [s.upper() if a.isupper() else s for s in seq]
        return [a, b]
    ma = re.fullmatch(r"([A-Za-z])(\d+)", a)
    mb = re.fullmatch(r"([A-Za-z])?(\d+)", b)
    if ma and mb and (mb.group(1) is None or mb.group(1) == ma.group(1)):
        i, j = int(ma.group(2)), int(mb.group(2))
        if i <= j <= i + 30:
            return [f"{ma.group(1)}{k}" for k in range(i, j + 1)]
        return [a, b]
    if len(a) == 1 and len(b) == 1 and a.isalpha() and b.isalpha() and a.isupper() == b.isupper():
        if ord(a) <= ord(b):
            return [chr(c) for c in range(ord(a), ord(b) + 1)]
    return [a, b]


def parse_label_group(
    text: str, pos: int, adjacent_first: bool = False
) -> Optional[tuple[list[str], int]]:
    """Parse "a", "a-d", "a,b,e", "a and c", "A1-A3" starting at ``pos``.

    Returns (expanded labels, end offset) or None. ``adjacent_first`` means the
    first label is glued to a figure number ("2a"), which disables the
    article rule for it.
    """
    first = _read_label(text, pos, article_rule=not adjacent_first)
    if not first:
        return None
    labels: list[str] = []
    end = pos

    def take(lab: str, lab_end: int) -> int:
        r = _RANGE_SEP.match(text, lab_end)
        if r:
            nxt = _read_label(text, r.end(), article_rule=False)
            if nxt:
                labels.extend(_expand(lab, nxt[0]))
                return nxt[1]
            if re.search(r"\d", lab):
                d = _BARE_DIGITS.match(text, r.end())
                if d:
                    labels.extend(_expand(lab, d.group(0)))
                    return d.end()
        labels.append(lab)
        return lab_end

    end = take(*first)
    while True:
        s = _LABEL_SEP.match(text, end)
        if not s:
            break
        nxt = _read_label(text, s.end(), article_rule=True)
        if not nxt:
            break
        end = take(*nxt)
    # de-duplicate, keep order
    seen: set[str] = set()
    uniq = [x for x in labels if not (x in seen or seen.add(x))]
    return uniq, end


# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------


@dataclass
class FigRef:
    key: str
    panel: Optional[str]  # as written ("2A" -> "A"); None = the figure as a whole
    text: str  # the whole reference expression it came from, verbatim
    start: int
    end: int

    @property
    def panel_norm(self) -> Optional[str]:
        return self.panel.lower() if self.panel else None

    @property
    def id(self) -> str:
        return panel_id(self.key, self.panel)


_HEAD = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:(?P<ext>Extended\s+Data\s+)|(?P<supp>Supp(?:lementa(?:ry|l)|l?\.)\s*)|(?P<app>Appendix\s+))?"
    r"(?P<word>Fig(?:ures?|s)?)\.?\s*(?=(?-i:S)?\d)",
    re.I,
)
_S_FIG = re.compile(r"(?<![A-Za-z0-9])S(\d+)\s+(?i:Fig(?:ure)?s?)\b")
_NUM = re.compile(r"(?P<s>S)?(?P<n>\d+)(?!\d)")
_DECIMAL = re.compile(r"\.\d")
_ELIFE = re.compile(rf"\s*{_D}+\s*[Ff]igure\s+supplement\s+(\d+)(?!\d)")
_NRANGE = re.compile(rf"\s*{_D}\s*(\d+)(?![\dA-Za-z]|\.\d)")
_ITEM_SEP = re.compile(r"\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+|\s*&\s*")
_CLOSES = re.compile(r"\s*(?:[).,;:\]]|$)")
_SPACE = re.compile(r"[ \t ]+")
_PAREN_OPEN = re.compile(r"\s*\(\s*")
_PAREN_CLOSE = re.compile(r"\s*\)")


def _parse_item(
    text: str, pos: int, kind: str, allow_spaced: bool
) -> Optional[tuple[list[tuple[str, Optional[str]]], int, bool]]:
    """One figure number with its panels. Returns ([(key, panel)], end, bare)."""
    m = _NUM.match(text, pos)
    if not m or _DECIMAL.match(text, m.end()):
        return None
    n = int(m.group("n"))
    k = "S" if (m.group("s") and kind == "F") else kind
    cur = m.end()
    e = _ELIFE.match(text, cur) if k == "F" else None
    if e:
        key = f"F{n}-FS{int(e.group(1))}"
        cur = e.end()
    else:
        key = f"{k}{n}"
        r = _NRANGE.match(text, cur)
        if r and n < int(r.group(1)) <= n + 40:
            hi = int(r.group(1))
            return [(f"{k}{i}", None) for i in range(n, hi + 1)], r.end(), True

    g = parse_label_group(text, cur, adjacent_first=True)
    if g:
        return [(key, p) for p in g[0]], g[1], False
    if allow_spaced:
        ws = _SPACE.match(text, cur)
        if ws:
            g = parse_label_group(text, ws.end(), adjacent_first=False)
            if g:
                labels, gend = g
                first = labels[0]
                ok = re.fullmatch(r"[A-Za-z]\d{0,2}", first) is not None
                if ok and first.isupper() and len(labels) == 1 and not _CLOSES.match(text, gend):
                    ok = False  # "Figure 2 B shows" is too doubtful; "Figure 2 B)" is fine
                if ok:
                    return [(key, p) for p in labels], gend, False
        po = _PAREN_OPEN.match(text, cur)
        if po:
            g = parse_label_group(text, po.end(), adjacent_first=False)
            if g:
                pc = _PAREN_CLOSE.match(text, g[1])
                if pc:
                    return [(key, p) for p in g[0]], pc.end(), False
    return [(key, None)], cur, True


def find_figure_refs(text: str) -> list[FigRef]:
    """Every figure/panel reference in ``text``, ranges expanded, in text order."""
    out: list[FigRef] = []
    for hm in _HEAD.finditer(text):
        if hm.group("ext"):
            kind = "ED"
        elif hm.group("supp"):
            kind = "S"
        elif hm.group("app"):
            kind = "A"
        else:
            kind = "F"
        plural = hm.group("word").lower() in ("figs", "figures")
        items: list[tuple[str, Optional[str]]] = []
        cur = hm.end()
        end = cur
        first = True
        prev_bare = False
        while True:
            it = _parse_item(text, cur, kind, allow_spaced=first)
            if it is None:
                break
            got, iend, bare = it
            if not first and bare and not (plural or (prev_bare and _CLOSES.match(text, iend))):
                break  # "Fig. 2a, 3 mice": a number, not a figure
            items.extend(got)
            end = iend
            first = False
            prev_bare = bare
            sep = _ITEM_SEP.match(text, end)
            if not sep:
                break
            cur = sep.end()
        if items:
            expr = text[hm.start() : end]
            for key, p in items:
                out.append(FigRef(key, p, expr, hm.start(), end))
    for sm in _S_FIG.finditer(text):
        out.append(FigRef(f"S{int(sm.group(1))}", None, sm.group(0), sm.start(), sm.end()))
    out.sort(key=lambda r: (r.start, r.end))
    seen: set[tuple[str, Optional[str], int]] = set()
    uniq = []
    for r in out:
        sig = (r.key, r.panel, r.start)
        if sig not in seen:
            seen.add(sig)
            uniq.append(r)
    return uniq


def resolve(refs: list[FigRef], known: dict[str, list[str]]) -> tuple[list[str], list[FigRef]]:
    """Map references to panel ids, given each figure key's known panel labels.

    A reference with no panel resolves to ``key:*`` only (the whole figure);
    it is NOT expanded to every panel, because the author did not say which
    panels. Labels match case-insensitively and come back in the figure's own
    casing. Unknown figures and unknown labels are returned as unresolved, in
    order, never dropped. Ids are de-duplicated, in first-seen order.
    """
    ids: list[str] = []
    unresolved: list[FigRef] = []
    for r in refs:
        labels = known.get(r.key)
        if labels is None:
            unresolved.append(r)
            continue
        if r.panel is None:
            pid = panel_id(r.key, None)
        else:
            hit = r.panel if r.panel in labels else next(
                (lab for lab in labels if lab.lower() == r.panel.lower()), None
            )
            if hit is None:
                unresolved.append(r)
                continue
            pid = panel_id(r.key, hit)
        if pid not in ids:
            ids.append(pid)
    return ids, unresolved
