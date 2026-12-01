"""Count, per journal, all Europe PMC records 2018-2026 vs. those with open-access full text.
Run: python -I scripts/04_oa_share.py raw/search/oa_share.json
"""
import json, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "paper-structure-research/0.1 (generic client)"}
J = ["Genome Biol", "Nucleic Acids Res", "Bioinformatics", "Nat Methods", "Cell Syst", "Nat Genet",
     "Genome Res", "PLoS Comput Biol", "Nat Biotechnol", "Genome Med", "Cell Genom", "Nat Commun",
     "Brief Bioinform", "BMC Bioinformatics"]


def hits(q):
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
        {"query": q, "format": "json", "pageSize": "1", "resultType": "idlist"})
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)["hitCount"]


out = {}
for j in J:
    base = f'JOURNAL:"{j}" AND PUB_YEAR:[2018 TO 2026] AND SRC:MED NOT PUB_TYPE:"review"'
    tot = hits(base)
    oa = hits(base + " AND OPEN_ACCESS:Y")
    ft = hits(base + " AND HAS_FT:Y")
    out[j] = {"all": tot, "open_access": oa, "has_fulltext_epmc": ft,
              "oa_pct": round(100 * oa / tot, 1) if tot else None,
              "ft_pct": round(100 * ft / tot, 1) if tot else None}
    print(j, out[j])
    time.sleep(0.4)
open(sys.argv[1], "w").write(json.dumps(out, indent=1))
