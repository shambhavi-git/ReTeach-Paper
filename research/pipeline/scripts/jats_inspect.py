"""Inspect what JATS XML gives us for each test paper.
Run: python -E -P jats_inspect.py <papers_dir>
Prints JSON summary per paper and writes <papers_dir>/<PMC>/jats_summary.json
"""
import json, re, sys
from pathlib import Path
from lxml import etree

PANEL_RE = re.compile(r"\((?:[A-Za-z](?:[ivx]{1,3})?(?:[–\-,–][A-Za-z])*)\)|(?:^|[.;]\s+)([A-Za-z])[,.)]\s")


def text(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def bold_panel_labels(caption):
    """Panel labels marked as <bold>A</bold> or (A) in the caption."""
    labels = []
    for b in caption.iter("bold"):
        t = text(b).strip("().,: ")
        if re.fullmatch(r"[A-Za-z](?:[ivx]{1,3})?|[A-Za-z][–\-–][A-Za-z]", t):
            labels.append(t)
    cap = text(caption)
    paren = re.findall(r"\(([a-zA-Z](?:[ivx]{1,3})?(?:\s*[–\-,–]\s*[a-zA-Z])*)\)", cap)
    return labels, paren


def main(pdir):
    sys.stdout.reconfigure(encoding="utf-8")
    out = []
    for d in sorted(Path(pdir).iterdir()):
        x = d / "article.xml"
        if not x.exists():
            continue
        root = etree.parse(str(x), etree.XMLParser(recover=True, huge_tree=True)).getroot()
        body = root.find(".//body")
        lic = root.find(".//license")
        lic_href = lic.get("{http://www.w3.org/1999/xlink}href") if lic is not None else None
        figs = []
        for f in root.iter("fig"):
            cap = f.find("caption")
            labels, paren = bold_panel_labels(cap) if cap is not None else ([], [])
            graphic = f.find("graphic")
            figs.append({
                "id": f.get("id"), "label": text(f.find("label")),
                "is_supp_fig": "supplement" in (f.get("specific-use") or "") or "S" in text(f.find("label"))[:8],
                "caption_words": len(text(cap).split()) if cap is not None else 0,
                "bold_labels": labels, "paren_labels": paren[:30],
                "graphic": graphic.get("{http://www.w3.org/1999/xlink}href") if graphic is not None else None,
                "source_data": [text(s.find("label")) or s.get("id") for s in f.iter("supplementary-material")],
            })
        xref_fig = [x.get("rid") for x in root.iter("xref") if x.get("ref-type") == "fig"]
        xref_bibr = [x for x in root.iter("xref") if x.get("ref-type") == "bibr"]
        refs = list(root.iter("ref"))
        refs_doi = sum(1 for r in refs if r.find(".//pub-id[@pub-id-type='doi']") is not None
                       or r.find(".//ext-link[@ext-link-type='doi']") is not None)
        refs_pmid = sum(1 for r in refs if r.find(".//pub-id[@pub-id-type='pmid']") is not None
                        or r.find(".//ext-link[@ext-link-type='pmid']") is not None)
        supp = list(root.iter("supplementary-material"))
        secs = [text(s.find("title")) for s in (body.findall("sec") if body is not None else [])]
        tables = list(root.iter("table-wrap"))
        abbrev = root.findall(".//def-item")
        summary = {
            "pmcid": d.name,
            "title": text(root.find(".//article-title"))[:120],
            "journal": text(root.find(".//journal-title")),
            "license": lic_href or text(lic)[:80],
            "body_words": len(text(body).split()) if body is not None else 0,
            "top_sections": secs,
            "n_fig_elements": len(figs),
            "n_tables": len(tables),
            "n_supp_material": len(supp),
            "supp_labels": [text(s.find("label")) or (s.find("media").get("{http://www.w3.org/1999/xlink}href") if s.find("media") is not None else "") for s in supp][:40],
            "n_refs": len(refs), "refs_with_doi": refs_doi, "refs_with_pmid": refs_pmid,
            "n_bibr_xrefs": len(xref_bibr), "n_fig_xrefs": len(xref_fig),
            "fig_xref_targets": sorted(set(xref_fig))[:50],
            "n_def_items(abbrev glossary)": len(abbrev),
            "figures": figs,
        }
        (d / "jats_summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
        out.append(summary)
    for s in out:
        print(json.dumps({k: v for k, v in s.items() if k != "figures"}, ensure_ascii=False))
        for f in s["figures"]:
            print("   ", f["label"], f["id"], "capw", f["caption_words"], "bold", f["bold_labels"][:14],
                  "paren", f["paren_labels"][:8], "srcdata", f["source_data"][:4])


if __name__ == "__main__":
    main(sys.argv[1])
