"""Collect open-access neurobiology papers from Europe PMC.

Step 1: per journal and year, search Europe PMC for OA research articles with
neuro terms, record hit counts (OA vs all) and candidate IDs.
Step 2: download full-text JATS XML into raw/xml/.

Run: python -I scripts/collect.py  (from research/neurobiology)
"""
import json
import math
import os
import time
import urllib.parse
import urllib.request

BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
UA = {"User-Agent": "paper-structure-research/0.1 (generic script)"}
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(HERE, "raw")
XML = os.path.join(RAW, "xml")
os.makedirs(XML, exist_ok=True)

NEURO_TERMS = ("neuron OR neurons OR neuronal OR brain OR cortex OR cortical OR hippocampus "
               "OR hippocampal OR synaptic OR synapse OR synapses OR axon OR axons OR dopamine OR "
               "neural OR striatum OR thalamus OR amygdala OR cerebellum OR neurodegeneration OR "
               "Alzheimer OR Parkinson OR glia OR microglia OR astrocytes OR interneurons")
NEURO = f"(TITLE:({NEURO_TERMS}) OR ABSTRACT:({NEURO_TERMS}))"
NOT_REVIEW = 'NOT PUB_TYPE:"review" NOT PUB_TYPE:"editorial" NOT PUB_TYPE:"comment"'

# journal query fragment, quota, whether to add neuro filter
JOURNALS = [
    ('JOURNAL:"Neuron"', "Neuron", 36, False),
    ('JOURNAL:"Nat Neurosci"', "Nat Neurosci", 36, False),
    ('JOURNAL:"J Neurosci"', "J Neurosci", 36, False),
    ('JOURNAL:"eLife"', "eLife", 36, True),
    ('JOURNAL:"Cell"', "Cell", 18, True),
    ('JOURNAL:"Nat Commun"', "Nat Commun", 18, True),
    ('JOURNAL:"Cell Rep"', "Cell Rep", 14, True),
    ('JOURNAL:"Curr Biol"', "Curr Biol", 10, True),
    ('JOURNAL:"PLoS Biol"', "PLoS Biol", 10, True),
    ('JOURNAL:"eNeuro"', "eNeuro", 10, False),
    ('SRC:PPR AND PUBLISHER:"bioRxiv" AND HAS_FT:y', "bioRxiv", 36, True),
]
YEARS = list(range(2018, 2027))


def get(url, tries=3):
    """Fetch with curl (urllib was ~20 s/request on this machine, likely IPv6 fallback)."""
    import subprocess
    err = None
    for i in range(tries):
        r = subprocess.run(["curl", "-s", "-4", "--max-time", "60", "-A", UA["User-Agent"], url],
                           capture_output=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout
        err = RuntimeError(f"curl rc={r.returncode}")
        time.sleep(2 + 3 * i)
    raise err


def search(query, page_size=25, result_type="lite"):
    url = BASE + "search?" + urllib.parse.urlencode(
        {"query": query, "format": "json", "pageSize": page_size, "resultType": result_type})
    d = json.loads(get(url))
    time.sleep(0.4)
    return d


def search_one(job):
    frag, name, quota, neuro, y = job
    per_year = math.ceil(quota / len(YEARS)) + 2  # oversample to allow filtering
    base = f"{frag} AND PUB_YEAR:{y}"
    if neuro:
        base += f" AND {NEURO}"
    q_all = f"{base} {NOT_REVIEW}"
    q_oa = q_all if name == "bioRxiv" else f"{base} AND OPEN_ACCESS:y {NOT_REVIEW}"
    try:
        n_all = search(q_all, 1)["hitCount"]
        d = search(q_oa, per_year)
    except Exception as e:
        print("FAIL", name, y, e, flush=True)
        return None, []
    cands = []
    for r in d["resultList"]["result"]:
        pid = r.get("pmcid") or (r["id"] if r.get("source") == "PPR" else None)
        if not pid:
            continue
        cands.append({"fid": pid, "journal": name, "year": y, "doi": r.get("doi", ""),
                      "title": r.get("title", ""), "pmid": r.get("pmid", ""), "source": r.get("source")})
    print(name, y, n_all, d["hitCount"], len(cands), flush=True)
    return {"journal": name, "year": y, "neuro_filter": neuro, "hits_all": n_all, "hits_oa": d["hitCount"]}, cands


def fetch_one(c):
    path = os.path.join(XML, c["fid"] + ".xml")
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return 1
    try:
        data = get(BASE + c["fid"] + "/fullTextXML")
    except Exception as e:
        print("noxml", c["fid"], e, flush=True)
        return 0
    if len(data) < 1000 or not data.lstrip().startswith(b"<"):
        return 0
    open(path, "wb").write(data)
    time.sleep(0.3)
    return 1


def main():
    from concurrent.futures import ThreadPoolExecutor
    cpath = os.path.join(RAW, "search", "candidates.json")
    if not os.path.exists(cpath):
        jobs = [(f, n, q, nf, y) for f, n, q, nf in JOURNALS for y in YEARS]
        with ThreadPoolExecutor(4) as ex:
            res = list(ex.map(search_one, jobs))
        counts = [r[0] for r in res if r[0]]
        cands = [c for r in res for c in r[1]]
        json.dump(counts, open(os.path.join(RAW, "search", "hit_counts.json"), "w"), indent=1)
        json.dump(cands, open(cpath, "w"), indent=1)
    cands = json.load(open(cpath))
    deep = set(open(os.path.join(RAW, 'search', 'deep_ids.txt')).read().split()) if os.path.exists(os.path.join(RAW, 'search', 'deep_ids.txt')) else set()
    cands.sort(key=lambda c: c['fid'] not in deep)  # deep-read picks first
    # full-text endpoint answered in ~20 s per request; 10 workers is still <1 req/s
    with ThreadPoolExecutor(10) as ex:
        ok = sum(ex.map(fetch_one, cands))
    print("downloaded", ok, "of", len(cands), flush=True)


if __name__ == "__main__":
    main()
