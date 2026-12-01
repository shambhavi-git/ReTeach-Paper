"""Measure open-access share of recent biology papers (neuro, biotech, bioinformatics).

Step 1: pull samples from OpenAlex (random per area + targeted per key journal).
Step 2: check each DOI in Europe PMC (in PMC? OA subset with JATS XML? licence).
Step 3: check a subset in Unpaywall.

Outputs (research/pipeline/raw/):
  oa_openalex_<stratum>.json   raw OpenAlex responses
  oa_sample.csv                one row per DOI with merged fields
Run:  python -I oa_sample.py <repo_root>
"""
import csv, json, sys, time, urllib.parse
from pathlib import Path
import requests

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
RAW = ROOT / "research" / "pipeline" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "PaperLens-research/0.1 (open-access feasibility study)"}
OA = "https://api.openalex.org/works"
DATE = "from_publication_date:2024-01-01,to_publication_date:2026-10-31,type:article,has_doi:true"
SELECT = ("id,doi,title,publication_year,primary_location,open_access,best_oa_location,"
          "ids,primary_topic,locations_count")

RANDOM_STRATA = {
    # area: extra OpenAlex filter
    "neuro": "primary_topic.subfield.id:2804|2805",
    "biotech": "primary_topic.subfield.id:1307|1305",
    "biotech_crispr": "primary_topic.id:T10878",
    "bioinfo": "primary_topic.id:T11289|T10887|T12254|T10015|T10621",
}
# Key journals by ISSN (targeted stratum: what PaperLens users actually read)
JOURNALS = {
    "Cell": "0092-8674", "Neuron": "0896-6273", "Nature Neuroscience": "1097-6256",
    "eLife": "2050-084X", "J Neurosci": "0270-6474", "Nucleic Acids Res": "0305-1048",
    "Bioinformatics": "1367-4803", "Genome Biology": "1474-760X",
    "Nature Biotechnology": "1087-0156", "Nature Methods": "1548-7091",
    "Nature Communications": "2041-1723", "Cell Reports": "2211-1247",
    "PLoS Comput Biol": "1553-734X", "Nature": "0028-0836", "Science": "0036-8075",
    "Molecular Cell": "1097-2765", "Nature Genetics": "1061-4036",
    "Cell Systems": "2405-4712", "Neuron-like: Current Biology": "0960-9822",
    "Science Advances": "2375-2548",
}
BIO_FIELDS = "primary_topic.field.id:13|28"  # Biochem/Genetics/MolBio, Neuroscience


def get(url, params=None, tries=3):
    for i in range(tries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=60)
            if r.status_code == 200:
                return r.json()
            print("HTTP", r.status_code, r.url[:150], r.text[:200])
        except Exception as e:  # noqa
            print("ERR", e)
        time.sleep(2 * (i + 1))
    return None


def openalex(filter_, n, seed, tag):
    params = {"filter": filter_, "sample": n, "seed": seed, "per_page": min(n, 200), "select": SELECT}
    d = get(OA, params)
    (RAW / f"oa_openalex_{tag}.json").write_text(json.dumps(d), encoding="utf-8")
    time.sleep(0.3)
    return (d or {}).get("results", [])


def flatten(w, area, stratum):
    pl = w.get("primary_location") or {}
    src = pl.get("source") or {}
    best = w.get("best_oa_location") or {}
    oa = w.get("open_access") or {}
    ids = w.get("ids") or {}
    pt = w.get("primary_topic") or {}
    return {
        "doi": (w.get("doi") or "").replace("https://doi.org/", "").lower(),
        "title": (w.get("title") or "")[:200],
        "year": w.get("publication_year"),
        "journal": src.get("display_name"),
        "publisher": src.get("host_organization_name"),
        "area": area, "stratum": stratum,
        "subfield": (pt.get("subfield") or {}).get("display_name"),
        "is_oa": oa.get("is_oa"), "oa_status": oa.get("oa_status"),
        "any_repo_fulltext": oa.get("any_repository_has_fulltext"),
        "best_license": best.get("license"), "best_version": best.get("version"),
        "best_pdf_url": best.get("pdf_url"),
        "best_host": ((best.get("source") or {}).get("display_name")),
        "pmcid_openalex": (ids.get("pmcid") or "").split("/")[-1],
    }


def epmc_check(rows):
    """Batch DOIs into Europe PMC queries; record PMC/OA-subset/licence."""
    base = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
    dois = [r["doi"] for r in rows if r["doi"]]
    found = {}
    for i in range(0, len(dois), 25):
        chunk = dois[i:i + 25]
        q = " OR ".join(f'DOI:"{d}"' for d in chunk)
        d = get(base, {"query": q, "format": "json", "resultType": "core", "pageSize": 100})
        for res in ((d or {}).get("resultList") or {}).get("result", []):
            doi = (res.get("doi") or "").lower()
            if doi in found and found[doi].get("epmc_pmcid"):
                continue
            ft = (res.get("fullTextUrlList") or {}).get("fullTextUrl", [])
            found[doi] = {
                "epmc_source": res.get("source"),
                "epmc_pmcid": res.get("pmcid") or "",
                "epmc_isOA": res.get("isOpenAccess"),
                "epmc_inPMC": res.get("inPMC"), "epmc_inEPMC": res.get("inEPMC"),
                "epmc_hasPDF": res.get("hasPDF"),
                "epmc_license": res.get("license") or "",
                "epmc_hasSuppl": res.get("hasSuppl"),
                "epmc_n_fulltext_links": len(ft),
            }
        time.sleep(0.4)
    for r in rows:
        r.update(found.get(r["doi"], {"epmc_source": "", "epmc_pmcid": "", "epmc_isOA": "",
                                      "epmc_inPMC": "", "epmc_inEPMC": "", "epmc_hasPDF": "",
                                      "epmc_license": "", "epmc_hasSuppl": "", "epmc_n_fulltext_links": ""}))


def unpaywall_check(rows, n=120, email="research-bot@example.org"):
    out = {}
    for r in rows[:n]:
        d = get(f"https://api.unpaywall.org/v2/{urllib.parse.quote(r['doi'])}", {"email": email}, tries=1)
        if d is None:
            continue
        best = d.get("best_oa_location") or {}
        out[r["doi"]] = {"upw_is_oa": d.get("is_oa"), "upw_oa_status": d.get("oa_status"),
                         "upw_license": best.get("license"), "upw_version": best.get("version"),
                         "upw_host_type": best.get("host_type")}
        time.sleep(0.15)
    for r in rows:
        r.update(out.get(r["doi"], {"upw_is_oa": "", "upw_oa_status": "", "upw_license": "",
                                    "upw_version": "", "upw_host_type": ""}))
    return len(out)


def main():
    rows, seen = [], set()
    for area, f in RANDOM_STRATA.items():
        for w in openalex(f"{DATE},{f}", 50 if area == "biotech_crispr" else 150, 42, f"random_{area}"):
            r = flatten(w, area.split("_")[0], "random")
            if r["doi"] and r["doi"] not in seen:
                seen.add(r["doi"]); rows.append(r)
    for name, issn in JOURNALS.items():
        f = f"{DATE},primary_location.source.issn:{issn}"
        if name in ("Nature", "Science", "Nature Communications", "Science Advances", "Cell Reports"):
            f += "," + BIO_FIELDS
        for w in openalex(f, 15, 7, "journal_" + name.replace(" ", "_").replace(":", "")):
            r = flatten(w, "mixed", "journal")
            if r["doi"] and r["doi"] not in seen:
                seen.add(r["doi"]); rows.append(r)
    print("OpenAlex rows:", len(rows))
    epmc_check(rows)
    # Unpaywall on a spread subset (every 4th row) to cross-check OpenAlex
    sub = rows[::4]
    n = unpaywall_check(sub, n=len(sub))
    for r in rows:
        r.setdefault("upw_is_oa", ""); r.setdefault("upw_oa_status", ""); r.setdefault("upw_license", "")
        r.setdefault("upw_version", ""); r.setdefault("upw_host_type", "")
    print("Unpaywall checked:", n)
    with open(RAW / "oa_sample.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print("wrote", RAW / "oa_sample.csv")


if __name__ == "__main__":
    main()
