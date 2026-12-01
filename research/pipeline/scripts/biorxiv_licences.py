"""Licence mix + JATS availability of recent bioRxiv preprints in PaperLens categories.
Run: python -E -P biorxiv_licences.py <out_json>
"""
import json, sys, time
from collections import Counter, defaultdict
import requests

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "PaperLens-research/0.1"}
CATS = {"neuroscience", "bioinformatics", "genomics", "molecular biology", "cell biology",
        "bioengineering", "synthetic biology", "systems biology", "biochemistry", "genetics"}
recs = []
for interval in ("2026-09-01/2026-09-14", "2025-09-01/2025-09-07"):
    cursor = 0
    while cursor < 1500:
        d = requests.get(f"https://api.biorxiv.org/details/biorxiv/{interval}/{cursor}", headers=UA, timeout=60).json()
        coll = d.get("collection", [])
        if not coll:
            break
        recs += coll
        cursor += len(coll)
        time.sleep(0.5)
print("records", len(recs))
# keep latest version per DOI, in our categories
latest = {}
for r in recs:
    if r.get("category", "").lower() in CATS:
        latest[r["doi"]] = r
print("in PaperLens categories (unique DOIs):", len(latest))
lic = Counter(r.get("license") for r in latest.values())
bycat = defaultdict(Counter)
for r in latest.values():
    bycat[r["category"].lower()][r.get("license")] += 1
jats = sum(1 for r in latest.values() if r.get("jatsxml"))
pub = sum(1 for r in latest.values() if r.get("published") not in (None, "", "NA"))
print("licences:", dict(lic.most_common()))
print("with jatsxml link:", jats, "of", len(latest))
print("already has journal DOI ('published'):", pub)
for c, v in sorted(bycat.items()):
    print(" ", c, sum(v.values()), dict(v.most_common()))
sample = next(iter(latest.values()))
print("example record keys:", list(sample.keys()))
print("example jatsxml:", sample.get("jatsxml"))
json.dump({"n": len(latest), "licences": dict(lic), "jats": jats, "published": pub,
           "by_category": {k: dict(v) for k, v in bycat.items()}}, open(sys.argv[1], "w"), indent=1)
