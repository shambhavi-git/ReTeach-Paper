"""Download Europe PMC full-text JATS XML for every hit in search_results.json.
Usage: python -I fetch.py <raw_dir>
Saves <raw_dir>/xml/<id>.xml ; skips existing files. Logs failures to <raw_dir>/fetch_log.json
"""
import json, os, sys, time, urllib.request

UA = {"User-Agent": "paper-structure-research/0.1 (generic research client)"}
BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/{}/fullTextXML"


def main(raw):
    hits = json.load(open(os.path.join(raw, "search_results.json"), encoding="utf-8"))
    os.makedirs(os.path.join(raw, "xml"), exist_ok=True)
    log = {}
    for h in hits:
        pid = h.get("ppr_id") or h["pmcid"]
        path = os.path.join(raw, "xml", f"{pid}.xml")
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            continue
        try:
            req = urllib.request.Request(BASE.format(pid), headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            if len(data) < 1000:
                log[pid] = f"short:{len(data)}"; continue
            open(path, "wb").write(data)
            log[pid] = "ok"
        except Exception as e:
            log[pid] = f"err:{e}"
        time.sleep(0.3)
    json.dump(log, open(os.path.join(raw, "fetch_log.json"), "w"), indent=1)
    print({k: sum(1 for v in log.values() if v.startswith(k)) for k in ("ok", "short", "err")})


if __name__ == "__main__":
    main(sys.argv[1])
