"""Classic baseline: split compound figures into panels with recursive XY-cut on whitespace,
then compare the number of pieces to the number of panel letters in the JATS caption.
Run: python -E -P panel_xycut.py <papers_dir> <out_dir>
Writes overlay PNGs (boxes drawn) so failures can be inspected by eye.
"""
import json, re, string, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")
papers, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
XL = "{http://www.w3.org/1999/xlink}href"


def caption_letters(cap):
    """Distinct top-level panel letters mentioned in bold in the caption (ranges expanded)."""
    letters = set()
    for b in cap.iter("bold"):
        t = "".join(b.itertext()).strip("().,:; ")
        m = re.fullmatch(r"([A-Za-z])\s*[–\-–]\s*([A-Za-z])", t)
        if m:
            a, z = m.group(1).lower(), m.group(2).lower()
            letters |= set(string.ascii_lowercase[string.ascii_lowercase.index(a):string.ascii_lowercase.index(z) + 1])
        elif re.fullmatch(r"[A-Za-z](?:[ivx]{1,3})?", t):
            letters.add(t[0].lower())
    return letters


def xycut(mask, x0, y0, depth, boxes, min_gap):
    """mask: True where ink. Recursively cut along empty rows/cols."""
    h, w = mask.shape
    if h < 20 or w < 20 or depth > 6:
        boxes.append((x0, y0, x0 + w, y0 + h)); return
    for axis in (0, 1):  # 0: horizontal cuts (rows), 1: vertical cuts (cols)
        prof = mask.any(axis=1 - axis) if axis == 0 else mask.any(axis=0)
        empty = ~prof
        # find runs of empty lines >= min_gap, not at borders
        segs, start = [], None
        for i, e in enumerate(empty):
            if e and start is None:
                start = i
            if (not e or i == len(empty) - 1) and start is not None:
                end = i if not e else i + 1
                if start > 0 and end < len(empty) and end - start >= min_gap:
                    segs.append((start, end))
                start = None
        if segs:
            cuts = [0] + [ (s + e) // 2 for s, e in segs ] + [len(empty)]
            for a, b in zip(cuts, cuts[1:]):
                sub = mask[a:b, :] if axis == 0 else mask[:, a:b]
                # trim
                rows, cols = np.where(sub.any(axis=1))[0], np.where(sub.any(axis=0))[0]
                if len(rows) == 0:
                    continue
                sub2 = sub[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
                nx = x0 + (cols[0] if axis == 0 else a + cols[0])
                ny = y0 + (a + rows[0] if axis == 0 else rows[0])
                xycut(sub2, nx, ny, depth + 1, boxes, min_gap)
            return
    boxes.append((x0, y0, x0 + w, y0 + h))


rows = []
for d in sorted(papers.iterdir()):
    x = d / "article.xml"
    if not x.exists():
        continue
    root = etree.parse(str(x), etree.XMLParser(recover=True)).getroot()
    for f in root.iter("fig"):
        g, cap = f.find("graphic"), f.find("caption")
        if g is None or cap is None:
            continue
        stem = Path(g.get(XL)).stem
        imgs = [p for p in d.glob(stem + ".*") if p.suffix.lower() in (".jpg", ".png", ".gif")]
        if not imgs:
            continue
        im = Image.open(imgs[0]).convert("L")
        a = np.asarray(im)
        mask = a < 235
        W, H = im.size
        boxes = []
        xycut(mask, 0, 0, 0, boxes, min_gap=max(3, int(0.008 * min(W, H))))
        # drop tiny fragments (labels, stray text) < 1.5% of figure area
        panels = [b for b in boxes if (b[2] - b[0]) * (b[3] - b[1]) > 0.015 * W * H]
        letters = caption_letters(cap)
        lab = "".join(f.find("label").itertext()) if f.find("label") is not None else stem
        rows.append({"paper": d.name, "figure": lab, "px": f"{W}x{H}", "caption_panels": len(letters),
                     "xycut_raw": len(boxes), "xycut_panels": len(panels)})
        ov = im.convert("RGB"); dr = ImageDraw.Draw(ov)
        for b in panels:
            dr.rectangle(b, outline=(255, 0, 0), width=2)
        ov.save(out / f"{d.name}_{stem}_xycut.png")

print("| paper | figure | px | panels per caption | XY-cut raw boxes | XY-cut boxes >1.5% area | verdict |")
print("|---|---|---|---|---|---|---|")
exact = 0
for r in rows:
    v = "match" if r["xycut_panels"] == r["caption_panels"] else ("under" if r["xycut_panels"] < r["caption_panels"] else "over")
    exact += v == "match"
    r["verdict"] = v
    print(f"| {r['paper']} | {r['figure']} | {r['px']} | {r['caption_panels']} | {r['xycut_raw']} | {r['xycut_panels']} | {v} |")
print(f"\nexact count match: {exact}/{len(rows)}")
json.dump(rows, open(out / "xycut_results.json", "w"), indent=1)
