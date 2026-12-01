"""Add bioRxiv preprints that actually serve full-text XML from Europe PMC.

Older PPR records (roughly pre-2021) return HTTP 500 for fullTextXML, so we verify each id
before keeping it. Appends to search_results.json.
Usage: python -I search_preprints.py <raw_dir> <n_per_topic>
"""
import json, os, sys, time, urllib.parse, urllib.request

BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
FT = "https://www.ebi.ac.uk/europepmc/webservices/rest/{}/fullTextXML"
UA = {"User-Agent": "paper-structure-research/0.1 (generic research client)"}

TOPICS = {
    "crispr_editing": '(CRISPR OR "base editing" OR "prime editing" OR Cas9 OR Cas12)',
    "protein_engineering": '("protein engineering" OR "directed evolution" OR "protein design")',
    "antibodies": '(antibody OR nanobody OR "neutralizing antibodies")',
    "cell_gene_therapy": '("CAR T" OR "chimeric antigen receptor" OR AAV OR "gene therapy")',
    "synthetic_biology": '("synthetic biology" OR "genetic circuit" OR biosensor)',
    "signalling": '("signaling pathway" OR kinase OR "signal transduction")',
    "cancer_biology": '(tumour OR tumor OR cancer)',
    "immunology": '("T cell" OR macrophage OR "flow cytometry")',
}


def main(raw, per):
    per = int(per)
    hits = json.load(open(os.path.join(raw, "search_results.json"), encoding="utf-8"))
    seen = {h.get("ppr_id") or h["pmcid"] for h in hits}
    added = []
    for topic, tq in TOPICS.items():
        q = (f'(TITLE:{tq} OR ABSTRACT:{tq}) AND SRC:PPR AND PUBLISHER:"bioRxiv" '
             f'AND HAS_FT:Y AND PUB_YEAR:[2021 TO 2026]')
        params = {"query": q, "format": "json", "pageSize": "60", "resultType": "core"}
        try:
            with urllib.request.urlopen(urllib.request.Request(
                    BASE + "?" + urllib.parse.urlencode(params), headers=UA), timeout=90) as r:
                res = json.load(r)
        except Exception as e:
            print("ERR", topic, e, flush=True); continue
        n = 0
        for h in res.get("resultList", {}).get("result", []):
            if n >= per:
                break
            pid = h.get("id")
            if not pid or pid in seen:
                continue
            path = os.path.join(raw, "xml", f"{pid}.xml")
            try:
                with urllib.request.urlopen(urllib.request.Request(FT.format(pid), headers=UA), timeout=90) as fr:
                    data = fr.read()
            except Exception:
                time.sleep(0.3); continue
            if len(data) < 5000 or b"<body" not in data:
                time.sleep(0.3); continue
            open(path, "wb").write(data)
            seen.add(pid); n += 1
            added.append({
                "pmcid": pid, "ppr_id": pid, "pmid": None, "doi": h.get("doi"), "title": h.get("title"),
                "journal": "bioRxiv", "year": h.get("pubYear"), "isOpenAccess": h.get("isOpenAccess"),
                "inEPMC": h.get("inEPMC"), "citedByCount": h.get("citedByCount"),
                "pubTypes": (h.get("pubTypeList") or {}).get("pubType", []), "license": h.get("license"),
                "topic": topic, "source": "PPR", "hasSuppl": h.get("hasSuppl"), "pass": 3,
            })
            time.sleep(0.3)
        print("bioRxiv", topic, res.get("hitCount"), "kept", n, flush=True)
    json.dump(hits + added, open(os.path.join(raw, "search_results.json"), "w", encoding="utf-8"), indent=1)
    print("added", len(added), "total", len(hits) + len(added))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
