"""Download JATS XML + PDF for a handful of CC-BY OA papers from Europe PMC / PMC.
Run: python -E -P fetch_test_papers.py <repo_root>
Saves to research/pipeline/raw/papers/<PMCID>/{article.xml, article.pdf}
"""
import re, sys, time
from pathlib import Path
import requests

ROOT = Path(sys.argv[1])
OUT = ROOT / "research/pipeline/raw/papers"
UA = {"User-Agent": "PaperLens-research/0.1 (open-access feasibility study)"}
PAPERS = ["PMC11293866", "PMC13728146", "PMC12775124", "PMC12683811"]

for pmc in PAPERS:
    d = OUT / pmc
    d.mkdir(parents=True, exist_ok=True)
    x = requests.get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML", headers=UA, timeout=60)
    print(pmc, "xml", x.status_code, len(x.content))
    if x.ok:
        (d / "article.xml").write_bytes(x.content)
    # PMC Cloud (AWS Open Data, no login): per-article PDF + figure images
    S3 = "https://pmc-oa-opendata.s3.amazonaws.com/"
    lst = requests.get(S3, params={"list-type": "2", "prefix": pmc + "."}, headers=UA, timeout=60).text
    keys = re.findall(r"<Key>([^<]+)</Key>", lst)
    print("   s3 keys:", len(keys))
    for k in keys:
        if k.endswith((".pdf", ".json", ".jpg", ".png", ".gif", ".tif")):
            r = requests.get(S3 + k, headers=UA, timeout=120)
            if r.ok:
                (d / k.split("/")[-1]).write_bytes(r.content)
            time.sleep(0.2)
    time.sleep(1)
