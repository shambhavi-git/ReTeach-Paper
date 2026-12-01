"""Build a compact reading digest of one JATS paper for deep reading.
For each figure: label, caption, and the body sentences that cite it.
Run: python -I scripts/05_digest.py <xml> <out.txt>
"""
import re, sys
import xml.etree.ElementTree as ET


def txt(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


root = ET.parse(sys.argv[1]).getroot()
for el in root.iter():
    if isinstance(el.tag, str) and "}" in el.tag:
        el.tag = el.tag.split("}", 1)[1]
out = []
title = root.find(".//article-title")
out.append("TITLE: " + txt(title))
ab = root.find(".//abstract")
out.append("ABSTRACT: " + txt(ab)[:1800])
body = root.find(".//body")
paras = []
for sec in body.iter("sec"):
    t = txt(sec.find("title"))
    for p in sec.findall("p"):
        paras.append((t, txt(p)))
for p in body.findall("p"):
    paras.append(("", txt(p)))
out.append("SECTIONS: " + " | ".join(dict.fromkeys(t for t, _ in paras)))
sents = []
for t, p in paras:
    for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", p):
        sents.append((t, s))
for fig in root.iter("fig"):
    lab = txt(fig.find("label"))
    cap = txt(fig.find("caption"))
    out.append(f"\n=== {lab} ===\nCAPTION ({len(cap.split())} words): {cap[:3500]}")
    m = re.search(r"(\d+)", lab)
    if m and not re.search(r"supp|extended|S\d", lab, re.I):
        n = m.group(1)
        rx = re.compile(rf"\bFig(?:ure|\.|s\.?|ures)?\s*{n}(?![0-9])")
        hits = [f"[{t[:30]}] {s[:400]}" for t, s in sents if rx.search(s)]
        out.append(f"CITED IN TEXT ({len(hits)} sentences):")
        out.extend("  - " + h for h in hits[:8])
# availability / stats
for sec in root.iter("sec"):
    t = txt(sec.find("title")).lower()
    if any(k in t for k in ("availab", "statistic", "reporting summary", "data access")):
        out.append(f"\n## SECTION {t}: {txt(sec)[:1500]}")
for n in root.iter():
    if n.tag in ("notes", "fn-group"):
        s = txt(n)
        if re.search(r"availab", s, re.I):
            out.append("\n## NOTE: " + s[:1200])
sm = list(root.iter("supplementary-material"))
out.append(f"\nSUPPLEMENTARY MATERIAL ELEMENTS: {len(sm)}")
for s in sm[:25]:
    out.append("  * " + (txt(s.find("label")) + " " + txt(s.find("caption")))[:250])
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(out))
print(len("\n".join(out).split()), "words")
