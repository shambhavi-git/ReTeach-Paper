"""Fetch PMC JATS via NCBI E-utilities efetch in batches (much faster than per-article Europe PMC).
Splits the <pmc-articleset> into one file per article. Skips existing files.
Run: python -I scripts/02c_fetch_ncbi.py <ids file or candidates.json> <outdir>
"""
import json, re, sys, time, urllib.request
from pathlib import Path

UA = {"User-Agent": "paper-structure-research/0.1 (generic client)"}
src, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
if src.endswith(".json"):
    ids = [r["ftid"] for r in json.loads(Path(src).read_text(encoding="utf-8"))]
else:
    ids = [l.strip() for l in open(src) if l.strip()]
todo = [i for i in ids if i.startswith("PMC") and not ((out / f"{i}.xml").exists() and (out / f"{i}.xml").stat().st_size > 2000)]
print("todo", len(todo))
for k in range(0, len(todo), 20):
    batch = todo[k:k + 20]
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=" + ",".join(b[3:] for b in batch)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
            data = r.read().decode("utf-8", errors="replace")
    except Exception as e:
        print("ERR batch", k, e)
        continue
    arts = re.findall(r"<article\b.*?</article>", data, re.S)
    for a in arts:
        m = re.search(r'<article-id pub-id-type="(?:pmc|pmcid)"[^>]*>(?:PMC)?(\d+)</article-id>', a)
        if not m:
            continue
        (out / f"PMC{m.group(1)}.xml").write_text(a, encoding="utf-8")
    print(k, "got", len(arts), "of", len(batch))
    time.sleep(0.5)
