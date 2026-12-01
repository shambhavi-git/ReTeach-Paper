"""Dump one paper as plain text for deep reading: abstract, then each main figure's
caption followed by the body paragraphs that cite it, then section titles of methods.
Usage: python -I scripts/dump_paper.py PMC123 > raw/deep/PMC123.txt
"""
import sys as _sys
_sys.stdout.reconfigure(encoding="utf-8")
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))
from parse import text_of, words  # noqa: E402


def load(fid):
    raw = open(os.path.join(HERE, "raw", "xml", fid + ".xml"), encoding="utf-8", errors="replace").read()
    raw = re.sub(r"<!DOCTYPE[^>]*(?:\[[^\]]*\])?>", "", raw, count=1)
    raw = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)\w+;", " ", raw)
    root = ET.fromstring(raw)
    for el in root.iter():
        if isinstance(el.tag, str) and el.tag.startswith("{") and "MathML" not in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    return root


def main(fid, maxpara=6):
    root = load(fid)
    out = []
    out.append("TITLE: " + text_of(root.find(".//article-meta//article-title")))
    doi = root.find(".//article-meta/article-id[@pub-id-type='doi']")
    out.append("DOI: " + (doi.text if doi is not None else ""))
    out.append("JOURNAL: " + text_of(root.find(".//journal-meta//journal-title")))
    out.append("\nABSTRACT: " + text_of(root.find(".//article-meta/abstract")))
    body = root.find(".//body")
    paras = []
    for sec in body.iter("sec"):
        t = sec.findtext("title") or ""
        for p in sec.findall("p"):
            paras.append((t, p))
    secs = [s.findtext("title") for s in body.findall("sec")]
    out.append("\nTOP-LEVEL SECTIONS: " + " | ".join(str(s) for s in secs))
    figs = [f for f in root.iter("fig")]
    for f in figs:
        fid_ = f.get("id")
        label = text_of(f.find("label"))
        out.append("\n" + "=" * 80)
        out.append(f"{label}  [id={fid_}]  graphic={[g.get('{http://www.w3.org/1999/xlink}href') for g in f.iter('graphic')]}")
        out.append("CAPTION: " + text_of(f.find("caption")))
        if not re.search(r"\d", label or ""):
            continue
        num = re.search(r"(\d+)", label).group(1)
        cites = []
        for t, p in paras:
            pt = text_of(p)
            refs = [x for x in p.iter("xref") if x.get("rid") == fid_]
            if refs or re.search(rf"Fig(?:ure)?s?\.?\s*{num}(?![0-9])", pt):
                cites.append((t, pt))
        out.append(f"--- {len(cites)} paragraphs cite it ---")
        for t, pt in cites[:maxpara]:
            out.append(f"[{t}] {pt}")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1])
