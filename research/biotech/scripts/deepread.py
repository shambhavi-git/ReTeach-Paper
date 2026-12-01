"""Dump one paper's figure-by-figure material for a careful human read.

Usage: python -I deepread.py <raw_dir>/xml/<ID>.xml [--text]
Prints: metadata, section list, per-figure caption with panel split, the Results sentences that cite
each figure, statistics/n markers, supplementary references, and data-availability lines.
"""
import re, sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def strip_ns(root):
    for el in root.iter():
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    return root


def text(el):
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip() if el is not None else ""


def split_panels(cap):
    """Split a caption into (panel_label, panel_text) chunks."""
    parts = re.split(r"(?=\((?:[A-Za-z])(?:\s*(?:[-–—,]|and|to)\s*[A-Za-z])*\)[\s,:.])|(?<=[\.\;])\s+(?=[A-Za-z][,\.]\s)", cap)
    out = []
    for p in parts:
        m = re.match(r"\(?([A-Za-z])(?:\s*[-–—]\s*([A-Za-z]))?\)?[\s,:.]", p)
        out.append(((m.group(0).strip() if m else ""), p.strip()))
    return [o for o in out if o[1]]


def main(path, want_text=False):
    root = strip_ns(ET.fromstring(open(path, "rb").read()))
    front, body, back = root.find(".//front"), root.find(".//body"), root.find(".//back")
    print("=" * 100)
    print("TITLE:", text(front.find(".//article-title")))
    print("JOURNAL:", text(front.find(".//journal-title")), "| YEAR:",
          text(front.find(".//pub-date/year")), "| TYPE:", root.get("article-type"))
    for aid in front.iter("article-id"):
        print("  id", aid.get("pub-id-type"), text(aid))
    print("ABSTRACT:", text(front.find(".//abstract"))[:2500])
    print("-" * 100)
    print("SECTIONS:")
    for s in (body.findall("sec") if body is not None else []):
        sub = [text(x.find("title")) for x in s.findall("sec")]
        print("  *", text(s.find("title")), ("| sub:" + "; ".join(filter(None, sub)) if any(sub) else ""))

    # map fig id -> citing sentences in body
    sentences = []
    if body is not None:
        for p in body.iter("p"):
            t = text(p)
            for sent in re.split(r"(?<=[\.\?\!])\s+(?=[A-Z(])", t):
                sentences.append(sent)
    figs = list(root.iter("fig"))
    print("-" * 100)
    print(f"FIGURES: {len(figs)}")
    for f in figs:
        label = text(f.find("label"))
        cap = f.find("caption")
        title = text(cap.find("title")) if cap is not None else ""
        full = text(cap)
        print("\n" + "=" * 90)
        print("FIG:", label, "| id:", f.get("id"))
        print("TITLE:", title)
        print("CAPTION (%d words):" % len(re.findall(r"\w+", full)))
        for lab, chunk in split_panels(full):
            print(f"   [{lab or '-'}] {chunk}")
        # citing sentences
        key = re.sub(r"[^\w]", "", label).lower()
        num = re.search(r"\d+", label)
        pat = None
        if num:
            n = num.group(0)
            if re.search(r"supp|^s", key) or re.search(r"\bS\d", label):
                pat = re.compile(rf"(Supplementary Fig\w*\.? ?{n}\b|Fig\w*\.? ?S{n}\b|Extended Data Fig\w*\.? ?{n}\b|figure supplement {n}\b)", re.I)
            else:
                pat = re.compile(rf"Fig\w*\.? ?{n}[A-Za-z–\-,\s]*", re.I)
        if pat:
            cits = [s for s in sentences if pat.search(s)]
            print(f"CITED IN TEXT ({len(cits)} sentences):")
            for s in cits[:14]:
                print("   >", s[:600])
    # data availability & methods tail
    print("\n" + "-" * 100)
    raw = open(path, encoding="utf-8", errors="replace").read()
    for kw in ("Data availability", "Code availability", "Source data", "Statistics", "Statistical analysis",
               "Quantification and statistical analysis", "Reporting summary"):
        for m in re.finditer(re.escape(kw), raw, re.I):
            seg = re.sub(r"<[^>]+>", " ", raw[m.start():m.start() + 1400])
            seg = re.sub(r"\s+", " ", seg)
            print(f"[{kw}] {seg[:900]}")
            break
    sm = list(root.iter("supplementary-material"))
    print(f"SUPPLEMENTARY OBJECTS: {len(sm)}")
    for s in sm[:40]:
        print("   -", text(s)[:220])
    if want_text and body is not None:
        print("-" * 100); print("BODY TEXT:")
        for s in body.findall("sec"):
            print("\n###", text(s.find("title")))
            for p in s.iter("p"):
                print(text(p))


if __name__ == "__main__":
    main(sys.argv[1], "--text" in sys.argv)
