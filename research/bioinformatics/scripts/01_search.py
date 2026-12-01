"""Search Europe PMC for open-access bioinformatics / computational biology papers.

Stratified by journal and year bucket. Writes raw/search/candidates.json.
Run: python -I scripts/01_search.py <outdir>
"""
import json, sys, time, urllib.parse, urllib.request
from pathlib import Path

BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
UA = {"User-Agent": "paper-structure-research/0.1 (generic client)"}

TOPIC = ('(genome OR genomic OR genomics OR "single-cell" OR "single cell" OR transcriptome OR '
         'transcriptomic OR proteomics OR GWAS OR "genome-wide association" OR sequencing OR '
         '"structure prediction" OR "spatial transcriptomics" OR bioinformatics OR "deep learning")')

# (label, journal query, needs topic filter, per bucket)
JOURNALS = [
    ("Genome Biology", 'JOURNAL:"Genome Biol"', False, 8),
    ("Nucleic Acids Research", 'JOURNAL:"Nucleic Acids Res"', True, 8),
    ("Bioinformatics", 'JOURNAL:"Bioinformatics"', False, 8),
    ("Nature Methods", 'JOURNAL:"Nat Methods"', True, 8),
    ("Cell Systems", 'JOURNAL:"Cell Syst"', False, 7),
    ("Nature Genetics", 'JOURNAL:"Nat Genet"', False, 8),
    ("Genome Research", 'JOURNAL:"Genome Res"', False, 6),
    ("Nature Communications", 'JOURNAL:"Nat Commun"', True, 6),
    ("PLoS Computational Biology", 'JOURNAL:"PLoS Comput Biol"', True, 6),
    ("Nature Biotechnology", 'JOURNAL:"Nat Biotechnol"', True, 5),
    ("Genome Medicine", 'JOURNAL:"Genome Med"', False, 4),
    ("Cell Genomics", 'JOURNAL:"Cell Genom"', False, 4),
    ("bioRxiv", 'SRC:PPR AND PUBLISHER:"bioRxiv"', True, 10),
]
BUCKETS = ["[2018 TO 2020]", "[2021 TO 2023]", "[2024 TO 2026]"]


def search(q, n):
    params = {"query": q, "format": "json", "pageSize": str(n), "resultType": "core"}
    url = BASE + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main(outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    seen, rows = set(), []
    for label, jq, topic, per in JOURNALS:
        for b in BUCKETS:
            q = f"{jq} AND PUB_YEAR:{b} AND HAS_FT:Y AND OPEN_ACCESS:Y"
            if label == "bioRxiv":
                q = f"{jq} AND PUB_YEAR:{b} AND HAS_FT:Y"
            if topic:
                q += f" AND {TOPIC}"
            q += ' NOT PUB_TYPE:"review" NOT PUB_TYPE:"Review"'
            try:
                data = search(q, per * 2)
            except Exception as e:
                print("ERR", label, b, e)
                continue
            got = 0
            for r in data.get("resultList", {}).get("result", []):
                ftid = r.get("pmcid") or (r.get("fullTextIdList") or {}).get("fullTextId", [None])[0]
                if not ftid or ftid in seen:
                    continue
                title = (r.get("title") or "").lower()
                if any(w in title for w in ("correction", "erratum", "retraction", "editorial")):
                    continue
                seen.add(ftid)
                rows.append({
                    "ftid": ftid, "doi": r.get("doi"), "title": r.get("title"),
                    "journal_label": label,
                    "journal": (r.get("journalInfo") or {}).get("journal", {}).get("title") or r.get("bookOrReportDetails", {}).get("publisher"),
                    "year": r.get("pubYear"), "pubtypes": (r.get("pubTypeList") or {}).get("pubType"),
                    "isOpenAccess": r.get("isOpenAccess"), "source": r.get("source"),
                    "citedBy": r.get("citedByCount"),
                })
                got += 1
                if got >= per:
                    break
            print(label, b, data.get("hitCount"), "->", got)
            time.sleep(0.4)
    (out / "candidates.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print("total", len(rows))


if __name__ == "__main__":
    main(sys.argv[1])
