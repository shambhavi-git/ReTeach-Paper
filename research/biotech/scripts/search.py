"""Search Europe PMC for biotech / molecular & cell biology research papers with full text in Europe PMC.

Writes research/biotech/raw/search_results.json (list of hit dicts, deduplicated).
Usage: python -I search.py <out_dir>
"""
import json, sys, time, urllib.parse, urllib.request

BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
UA = {"User-Agent": "paper-structure-research/0.1 (generic research client)"}

TOPICS = {
    "crispr_editing": '(CRISPR OR "base editing" OR "prime editing" OR Cas9 OR Cas12 OR "gene editing")',
    "protein_engineering": '("protein engineering" OR "directed evolution" OR "protein design" OR "de novo designed")',
    "antibodies": '(antibody OR nanobody OR "monoclonal antibodies" OR "neutralizing antibodies")',
    "cell_gene_therapy": '("CAR T" OR "CAR-T" OR "chimeric antigen receptor" OR AAV OR "gene therapy")',
    "synthetic_biology": '("synthetic biology" OR "genetic circuit" OR "synthetic circuit" OR biosensor)',
    "signalling": '("signaling pathway" OR "signalling" OR kinase OR mTOR OR "Wnt" OR "NF-kB")',
    "cancer_biology": '(tumor OR cancer) AND (mouse OR xenograft OR "cell line")',
    "immunology": '("T cell" OR macrophage OR "flow cytometry" OR "B cell") AND (mice OR mouse)',
}

JOURNALS = {
    "Cell": 'JOURNAL:"Cell"',
    "Nat Biotechnol": 'JOURNAL:"Nat Biotechnol"',
    "Nature": 'JOURNAL:"Nature"',
    "Science": 'JOURNAL:"Science"',
    "eLife": 'JOURNAL:"eLife"',
    "Nucleic Acids Res": 'JOURNAL:"Nucleic Acids Res"',
    "PLoS Biol": 'JOURNAL:"PLoS Biol"',
    "Nat Commun": 'JOURNAL:"Nat Commun"',
    "Cell Rep": 'JOURNAL:"Cell Rep"',
}

PER_CELL = 4  # papers per topic x journal
SORT = "CITED desc"
import os
if os.environ.get("PL_PASS") == "2":
    SORT = ""; PER_CELL = 3



def query(q, page_size=25):
    params = {"query": q, "format": "json", "pageSize": str(page_size), "resultType": "core", "sort": SORT}
    url = BASE + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)


def keep(hit):
    pts = [p.lower() for p in (hit.get("pubTypeList") or {}).get("pubType", [])]
    title = (hit.get("title") or "").lower()
    if any("review" in p for p in pts) or "review" in title.split(":")[0]:
        return False
    if any(p in ("editorial", "comment", "news", "letter", "erratum", "published erratum", "retraction of publication") for p in pts):
        return False
    if title.startswith(("correction", "author correction", "erratum", "retraction")):
        return False
    return bool(hit.get("pmcid"))


def slim(hit, topic, journal):
    return {
        "pmcid": hit.get("pmcid"), "pmid": hit.get("pmid"), "doi": hit.get("doi"),
        "title": hit.get("title"), "journal": (hit.get("journalInfo") or {}).get("journal", {}).get("medlineAbbreviation") or journal,
        "year": hit.get("pubYear"), "isOpenAccess": hit.get("isOpenAccess"), "inEPMC": hit.get("inEPMC"),
        "citedByCount": hit.get("citedByCount"), "pubTypes": (hit.get("pubTypeList") or {}).get("pubType", []),
        "license": hit.get("license"), "topic": topic, "source": hit.get("source"),
        "hasSuppl": hit.get("hasSuppl"),
    }


def main(out_dir):
    seen, out = set(), []
    prev = []
    if not SORT:
        prev = json.load(open(f"{out_dir}/search_results.json", encoding="utf-8"))
        seen = {p["pmcid"] for p in prev} | {p.get("ppr_id") for p in prev if p.get("ppr_id")}
    for topic, tq in TOPICS.items():
        for jname, jq in JOURNALS.items():
            tq2 = tq if SORT else "(TITLE:" + tq + " OR ABSTRACT:" + tq + ")"
            q = f'{tq2} AND {jq} AND IN_EPMC:Y AND PUB_YEAR:[2018 TO 2026] AND SRC:MED NOT PUB_TYPE:"review"'
            try:
                res = query(q)
            except Exception as e:
                print("ERR", topic, jname, e); continue
            hits = res.get("resultList", {}).get("result", [])
            n = 0
            for h in hits:
                if n >= PER_CELL: break
                if keep(h) and h["pmcid"] not in seen:
                    seen.add(h["pmcid"]); out.append(slim(h, topic, jname)); n += 1
            print(topic, jname, res.get("hitCount"), "kept", n, flush=True)
            time.sleep(0.4)
    # bioRxiv preprints with full text in Europe PMC
    for topic, tq in TOPICS.items():
        tq2 = tq if SORT else "(TITLE:" + tq + " OR ABSTRACT:" + tq + ")"
        q = f'{tq2} AND SRC:PPR AND PUBLISHER:"bioRxiv" AND HAS_FT:Y AND PUB_YEAR:[2019 TO 2026]'
        try:
            res = query(q, 40)
        except Exception as e:
            print("ERR ppr", topic, e); continue
        n = 0
        for h in res.get("resultList", {}).get("result", []):
            if n >= 5: break
            ft = (h.get("fullTextIdList") or {}).get("fullTextId", [])
            pid = h.get("id")
            if pid in seen: continue
            if not ft: continue
            seen.add(pid)
            d = slim(h, topic, "bioRxiv"); d["pmcid"] = ft[0]; d["ppr_id"] = pid; d["journal"] = "bioRxiv"
            out.append(d); n += 1
        print("bioRxiv", topic, res.get("hitCount"), "kept", n, flush=True)
        time.sleep(0.4)
    for d in out: d["pass"] = 2 if not SORT else 1
    with open(f"{out_dir}/search_results.json", "w", encoding="utf-8") as f:
        json.dump(prev + out, f, indent=1)
    print("TOTAL", len(out))


if __name__ == "__main__":
    main(sys.argv[1])
