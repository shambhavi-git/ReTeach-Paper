"""Second pass: rows where the DOI lookup in Europe PMC failed but OpenAlex knows a PMCID
(e.g. eLife version DOIs '10.7554/elife.104896.3' vs EPMC's '10.7554/eLife.104896').
Re-query Europe PMC by PMCID and fill epmc_* fields; adds column epmc_matched_by.
Run: python -E -P oa_fix_pmcid.py <oa_sample.csv>
"""
import csv, sys, time
import requests

UA = {"User-Agent": "PaperLens-research/0.1"}
p = sys.argv[1]
rows = list(csv.DictReader(open(p, encoding="utf-8")))
todo = [r for r in rows if not r["epmc_pmcid"] and r["pmcid_openalex"]]
print("rows to re-check by PMCID:", len(todo))
for r in rows:
    r["epmc_matched_by"] = "doi" if r["epmc_pmcid"] or r["epmc_source"] else ""
for i in range(0, len(todo), 20):
    chunk = todo[i:i + 20]
    ids = []
    for r in chunk:
        pm = r["pmcid_openalex"]
        ids.append(pm if pm.upper().startswith("PMC") else "PMC" + pm)
    q = " OR ".join(f"PMCID:{x}" for x in ids)
    d = requests.get("https://www.ebi.ac.uk/europepmc/webservices/rest/search", headers=UA, timeout=60,
                     params={"query": q, "format": "json", "resultType": "core", "pageSize": 100}).json()
    by = {res.get("pmcid"): res for res in d.get("resultList", {}).get("result", [])}
    for r, pm in zip(chunk, ids):
        res = by.get(pm)
        if res:
            r.update({"epmc_source": res.get("source"), "epmc_pmcid": pm, "epmc_isOA": res.get("isOpenAccess"),
                      "epmc_inPMC": res.get("inPMC"), "epmc_inEPMC": res.get("inEPMC"),
                      "epmc_hasPDF": res.get("hasPDF"), "epmc_license": res.get("license") or "",
                      "epmc_hasSuppl": res.get("hasSuppl"), "epmc_matched_by": "pmcid"})
    time.sleep(0.4)
print("fixed:", sum(r["epmc_matched_by"] == "pmcid" for r in rows))
with open(p, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
