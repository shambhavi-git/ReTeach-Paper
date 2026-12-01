"""Run Docling on each test PDF. Run with the Docling venv:
   <venv311>/Scripts/python -E -P parse_docling.py <papers_dir> <out_dir>
Writes <out_dir>/docling/<PMC>.md, figure PNGs, and timing.json
"""
import json, sys, time
from pathlib import Path
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling_core.types.doc import PictureItem

papers, out = Path(sys.argv[1]), Path(sys.argv[2]) / "docling"
out.mkdir(parents=True, exist_ok=True)
opts = PdfPipelineOptions()
opts.generate_picture_images = True
opts.images_scale = 2.0  # ~144 dpi crops
opts.do_ocr = False  # born-digital PDFs
conv = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
timing = {}
for d in sorted(papers.iterdir()):
    pdfs = [p for p in d.glob("PMC*.pdf")]
    if not pdfs:
        continue
    t = time.time()
    res = conv.convert(str(pdfs[0]))
    doc = res.document
    (out / f"{d.name}.md").write_text(doc.export_to_markdown(), encoding="utf-8")
    n = 0
    figdir = out / d.name
    figdir.mkdir(exist_ok=True)
    caps = []
    for el, _lvl in doc.iterate_items():
        if isinstance(el, PictureItem):
            n += 1
            img = el.get_image(doc)
            if img:
                img.save(figdir / f"pic{n:02d}.png")
            caps.append({"n": n, "caption": el.caption_text(doc)[:300],
                         "size": list(img.size) if img else None,
                         "page": el.prov[0].page_no if el.prov else None})
    (figdir / "pictures.json").write_text(json.dumps(caps, indent=1), encoding="utf-8")
    timing[d.name] = {"seconds": round(time.time() - t, 1), "pictures": n,
                      "pages": len(doc.pages), "tables": len(doc.tables)}
    print(d.name, timing[d.name], flush=True)
(out / "timing.json").write_text(json.dumps(timing, indent=1))
