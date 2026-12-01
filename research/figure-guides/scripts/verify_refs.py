"""Look up candidate references in Europe PMC by title and print the best hit (title, journal, year, DOI).

Usage: python -I verify_refs.py <refs.tsv> <out.tsv>
refs.tsv: key<TAB>title query (exact-ish title words)
"""
import json
import sys
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "research-script/0.1 (reference check)"}


def search(q):
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
        {"query": f'TITLE:"{q}"', "format": "json", "pageSize": "3", "resultType": "lite"})
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.loads(r.read())["resultList"]["result"]


out = open(sys.argv[2], "w", encoding="utf-8")
for line in open(sys.argv[1], encoding="utf-8"):
    if not line.strip() or line.startswith("#"):
        continue
    key, q = line.rstrip("\n").split("\t")
    try:
        hits = search(q)
    except Exception as e:  # noqa: BLE001
        hits = []
        print(key, "ERR", e)
    if hits:
        h = hits[0]
        row = [key, "OK", h.get("title", ""), h.get("authorString", "")[:60], h.get("journalTitle", ""),
               h.get("pubYear", ""), h.get("doi", ""), h.get("pmcid", "")]
    else:
        row = [key, "NOT_FOUND", q, "", "", "", "", ""]
    out.write("\t".join(row) + "\n")
    print("\t".join(row[:2] + [row[2][:70], row[4][:25], row[5], row[6]]), flush=True)
    time.sleep(0.3)
