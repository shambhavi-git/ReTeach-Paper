"""Check every DOI cited in the guides resolves to a real record (Europe PMC, then Crossref fallback).

Usage: python -I verify_dois.py <guides_dir> <out.tsv>
Output columns: doi, source(EPMC|CROSSREF|NOT_FOUND), title, year, files citing it
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "research-script/0.1 (doi check)"}
DOI_RX = re.compile(r"doi:\s?(10\.\d{4,9}/(?:\([^\s()]*\)|[^\s()\]])+)", re.I)  # allows (..) inside DOIs


def fetch(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return json.loads(r.read())
    except Exception:  # noqa: BLE001
        return None


def check(doi):
    d = fetch("https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
        {"query": f'DOI:"{doi}"', "format": "json", "resultType": "lite"}))
    hits = (d or {}).get("resultList", {}).get("result", [])
    if hits:
        return "EPMC", hits[0].get("title", ""), hits[0].get("pubYear", "")
    time.sleep(0.3)
    d = fetch("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/"))
    if d and d.get("message"):
        m = d["message"]
        yr = (m.get("issued", {}).get("date-parts") or [[""]])[0][0]
        return "CROSSREF", (m.get("title") or [""])[0], str(yr)
    return "NOT_FOUND", "", ""


cites = {}
for fn in sorted(os.listdir(sys.argv[1])):
    if fn.endswith(".md"):
        for m in DOI_RX.finditer(open(os.path.join(sys.argv[1], fn), encoding="utf-8").read()):
            doi = m.group(1).rstrip(".,;")
            cites.setdefault(doi, set()).add(fn)

with ThreadPoolExecutor(max_workers=4) as ex:
    results = dict(zip(cites, ex.map(check, cites)))

with open(sys.argv[2], "w", encoding="utf-8") as out:
    out.write("doi\tsource\ttitle\tyear\tcited_in\n")
    for doi, (src, title, yr) in sorted(results.items(), key=lambda kv: kv[1][0] != "NOT_FOUND"):
        out.write(f"{doi}\t{src}\t{title}\t{yr}\t{','.join(sorted(cites[doi]))}\n")
n_bad = sum(1 for v in results.values() if v[0] == "NOT_FOUND")
print(f"{len(results)} DOIs checked, {n_bad} not found")
