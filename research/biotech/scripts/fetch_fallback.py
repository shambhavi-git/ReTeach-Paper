"""Fallback: fetch JATS from the NCBI PMC OAI-PMH service for PMC ids that Europe PMC fullTextXML did not serve.
Usage: python -I fetch_fallback.py <raw_dir>
Saves <raw_dir>/xml/<PMCID>.xml (the <article> element extracted from the OAI envelope). Logs to fetch_fallback_log.json.
"""
import json, os, re, sys, time, urllib.request

UA = {"User-Agent": "paper-structure-research/0.1 (generic research client)"}
OAI = "https://pmc.ncbi.nlm.nih.gov/api/oai/v1/mh/?verb=GetRecord&identifier=oai:pubmedcentral.nih.gov:{}&metadataPrefix=pmc"


def main(raw):
    hits = json.load(open(os.path.join(raw, "search_results.json"), encoding="utf-8"))
    log = {}
    for h in hits:
        pid = h.get("ppr_id") or h["pmcid"]
        if not pid.startswith("PMC"):
            continue
        path = os.path.join(raw, "xml", f"{pid}.xml")
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            continue
        try:
            req = urllib.request.Request(OAI.format(pid[3:]), headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read().decode("utf-8", "replace")
            m = re.search(r"<article[\s>].*</article>", data, re.S)
            if not m or "<body" not in m.group(0):
                log[pid] = "no-body"; continue
            open(path, "w", encoding="utf-8").write(m.group(0))
            log[pid] = "ok-oai"
        except Exception as e:
            log[pid] = f"err:{e}"
        time.sleep(0.4)
    json.dump(log, open(os.path.join(raw, "fetch_fallback_log.json"), "w"), indent=1)
    print({k: sum(1 for v in log.values() if v.startswith(k)) for k in ("ok", "no-body", "err")})


if __name__ == "__main__":
    main(sys.argv[1])
