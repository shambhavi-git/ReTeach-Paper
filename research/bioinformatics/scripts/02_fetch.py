"""Fetch Europe PMC full-text JATS XML for each candidate.
Run: python -I scripts/02_fetch.py raw/search/candidates.json raw/xml
"""
import json, sys, time, urllib.request
from pathlib import Path

UA = {"User-Agent": "paper-structure-research/0.1 (generic client)"}


def main(cands, outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    rows = json.loads(Path(cands).read_text(encoding="utf-8"))
    ok = fail = 0
    for r in rows:
        f = out / f"{r['ftid']}.xml"
        if f.exists() and f.stat().st_size > 2000:
            ok += 1
            continue
        url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{r['ftid']}/fullTextXML"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as resp:
                data = resp.read()
            f.write_bytes(data)
            ok += 1
        except Exception as e:
            print("FAIL", r["ftid"], e)
            fail += 1
        time.sleep(0.3)
    print("ok", ok, "fail", fail)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
