"""Fetch preprint JATS from bioRxiv (api.biorxiv.org -> jatsxml link) for candidates whose
Europe PMC full text is missing. Saves as raw/xml/<PPR id>.xml (source noted in raw/biorxiv_source.json).
Run: python -I scripts/02d_fetch_biorxiv.py raw/search/candidates.json raw/xml
"""
import json, sys, time, urllib.request
from pathlib import Path

UA = {"User-Agent": "paper-structure-research/0.1 (generic client)"}
cands = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
out = Path(sys.argv[2])
log = {}
for c in cands:
    if not c["ftid"].startswith("PPR"):
        continue
    f = out / f"{c['ftid']}.xml"
    if f.exists() and f.stat().st_size > 2000:
        continue
    try:
        with urllib.request.urlopen(urllib.request.Request(
                f"https://api.biorxiv.org/details/biorxiv/{c['doi']}", headers=UA), timeout=60) as r:
            coll = json.load(r).get("collection", [])
        if not coll:
            log[c["ftid"]] = "not found"; continue
        url = coll[-1]["jatsxml"]
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
            data = r.read()
        f.write_bytes(data)
        log[c["ftid"]] = url
        print(c["ftid"], len(data))
    except Exception as e:
        log[c["ftid"]] = f"error {e}"
        print("ERR", c["ftid"], e)
    time.sleep(0.5)
(out.parent / "biorxiv_source.json").write_text(json.dumps(log, indent=1))
