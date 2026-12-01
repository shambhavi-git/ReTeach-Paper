"""Baseline: PyMuPDF4LLM (rule-based + layout) on each test PDF, plus raw image inventory.
Run: python -E -P parse_pymupdf.py <papers_dir> <out_dir>
"""
import json, sys, time
from pathlib import Path
import pymupdf, pymupdf4llm

sys.stdout.reconfigure(encoding="utf-8")
papers, out = Path(sys.argv[1]), Path(sys.argv[2]) / "pymupdf4llm"
out.mkdir(parents=True, exist_ok=True)
timing = {}
for d in sorted(papers.iterdir()):
    pdfs = list(d.glob("PMC*.pdf"))
    if not pdfs:
        continue
    t = time.time()
    md = pymupdf4llm.to_markdown(str(pdfs[0]))
    (out / f"{d.name}.md").write_text(md, encoding="utf-8")
    doc = pymupdf.open(pdfs[0])
    imgs = []
    for pno, page in enumerate(doc):
        for info in page.get_image_info(xrefs=True):
            w, h = info["width"], info["height"]
            bb = info["bbox"]
            # effective DPI of embedded raster as placed on the page
            dpi = round(w / ((bb[2] - bb[0]) / 72), 0) if bb[2] > bb[0] else None
            imgs.append({"page": pno + 1, "px": [w, h], "eff_dpi": dpi})
    big = [i for i in imgs if i["px"][0] * i["px"][1] > 200_000]
    timing[d.name] = {"seconds": round(time.time() - t, 1), "pages": len(doc),
                      "embedded_images": len(imgs), "big_images": len(big),
                      "big_image_dpi": sorted(i["eff_dpi"] for i in big if i["eff_dpi"])}
    print(d.name, timing[d.name], flush=True)
(out / "timing.json").write_text(json.dumps(timing, indent=1))
