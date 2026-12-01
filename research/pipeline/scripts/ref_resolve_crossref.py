"""Resolve raw reference strings to DOIs with Crossref query.bibliographic and score against
the DOIs that JATS already carries (ground truth).
Run: python -E -P ref_resolve_crossref.py <papers_dir> <out_json> [per_paper=30]
"""
import json, random, re, sys, time
from pathlib import Path
import requests
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")
papers, outp = Path(sys.argv[1]), Path(sys.argv[2])
PER = int(sys.argv[3]) if len(sys.argv) > 3 else 30
UA = {"User-Agent": "PaperLens-research/0.1"}
XL = "{http://www.w3.org/1999/xlink}href"


def ref_string_and_doi(ref):
    doi = None
    for p in ref.iter("pub-id"):
        if p.get("pub-id-type") == "doi":
            doi = p.text
    for e in ref.iter("ext-link"):
        if e.get("ext-link-type") == "doi":
            doi = e.get(XL)
    # citation text without identifiers / google-scholar links
    parts = []
    for c in ref.iter("mixed-citation", "element-citation", "citation"):
        for el in c.iter():
            if el.tag in ("pub-id", "ext-link", "comment"):
                continue
            if el.text and el.tag not in ("pub-id", "ext-link"):
                parts.append(el.text)
            if el.tail and el is not c:
                parts.append(el.tail)
        break
    s = " ".join(" ".join(parts).split())
    s = re.sub(r"\b(doi|PMID|PMCID)\b.*$", "", s, flags=re.I)
    s = re.sub(r"10\.\d{4,9}/\S+", "", s)
    return s.strip(" ."), (doi or "").lower().strip()


results = []
for d in sorted(papers.iterdir()):
    x = d / "article.xml"
    if not x.exists():
        continue
    root = etree.parse(str(x), etree.XMLParser(recover=True)).getroot()
    refs = [ref_string_and_doi(r) for r in root.iter("ref")]
    refs = [r for r in refs if r[1] and len(r[0]) > 30]
    random.Random(3).shuffle(refs)
    for s, truth in refs[:PER]:
        r = requests.get("https://api.crossref.org/works", headers=UA, timeout=60,
                         params={"query.bibliographic": s, "rows": 2, "select": "DOI,score,title"})
        items = r.json()["message"]["items"] if r.ok else []
        top = items[0] if items else {}
        gap = (top.get("score", 0) - items[1].get("score", 0)) if len(items) > 1 else None
        results.append({"paper": d.name, "ref": s[:200], "truth": truth,
                        "pred": (top.get("DOI") or "").lower(), "score": top.get("score"), "gap": gap})
        time.sleep(1.05)  # public pool: 1 query/s
    print(d.name, "done", flush=True)

n = len(results)
correct = sum(r["pred"] == r["truth"] for r in results)
print(f"Top-1 DOI correct: {correct}/{n} = {correct/n:.1%}")
for thr in (40, 60, 80):
    acc = [r for r in results if (r["score"] or 0) >= thr]
    c = sum(r["pred"] == r["truth"] for r in acc)
    print(f"  score>={thr}: accepted {len(acc)}/{n} ({len(acc)/n:.0%}), precision {c}/{len(acc)} = {c/max(1,len(acc)):.1%}")
for r in results:
    if r["pred"] != r["truth"]:
        print("MISS", r["paper"], r["score"], r["truth"], "->", r["pred"], "|", r["ref"][:110])
json.dump(results, open(outp, "w", encoding="utf-8"), indent=1)
