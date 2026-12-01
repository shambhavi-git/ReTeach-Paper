"""Summarise research/pipeline/raw/oa_sample.csv into tables (printed as Markdown).
Run: python -E -P oa_analyze.py <oa_sample.csv>
"""
import csv, sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))

DISPLAY_OK = {"cc-by", "cc0", "public-domain", "cc-by-sa"}


def lic_bucket(l):
    l = (l or "").lower()
    if not l:
        return "none/unknown"
    if l in ("cc-by", "cc0", "public-domain", "cc-by-sa"):
        return "cc-by/cc0/sa"
    if l.startswith("cc-by-nc") or l == "cc-by-nd":
        return "cc-by-nc/nd"
    return "publisher-specific"


def pct(n, d):
    return f"{100*n/d:.0f}%" if d else "-"


def stats(rs):
    n = len(rs)
    oa = sum(r["is_oa"] == "True" for r in rs)
    pmc = sum(bool(r["epmc_pmcid"] or r["pmcid_openalex"]) for r in rs)
    jats = sum(r["epmc_isOA"] == "Y" for r in rs)  # Europe PMC OA subset -> fullTextXML available
    disp = sum((r["best_license"] or "").lower() in DISPLAY_OK for r in rs)
    epmc_disp = sum(r["epmc_isOA"] == "Y" and (r["epmc_license"] or "").lower().replace(" ", "-") in DISPLAY_OK for r in rs)
    return n, oa, pmc, jats, disp, epmc_disp


def table(groups, title):
    print(f"\n### {title}\n")
    print("| group | n | OA (OpenAlex) | in PMC/EPMC | JATS full text (EPMC OA subset) | best-OA licence CC-BY/CC0 | JATS + CC-BY/CC0 |")
    print("|---|---|---|---|---|---|---|")
    for g, rs in groups:
        n, oa, pmc, jats, disp, ed = stats(rs)
        print(f"| {g} | {n} | {pct(oa,n)} | {pct(pmc,n)} | {pct(jats,n)} | {pct(disp,n)} | {pct(ed,n)} |")


rand = [r for r in rows if r["stratum"] == "random"]
jour = [r for r in rows if r["stratum"] == "journal"]
by_area = defaultdict(list)
for r in rand:
    by_area[r["area"]].append(r)
table([(a, by_area[a]) for a in sorted(by_area)] + [("ALL random", rand), ("key journals", jour), ("ALL", rows)],
      "Open-access availability by stratum (2024-01 to 2026-10)")

by_year = defaultdict(list)
for r in rows:
    by_year[r["year"]].append(r)
table([(y, by_year[y]) for y in sorted(by_year)], "By publication year (all strata)")

by_j = defaultdict(list)
for r in jour:
    by_j[r["journal"]].append(r)
table([(j, by_j[j]) for j in sorted(by_j, key=lambda x: str(x))], "Key journals (n≈15 each, biology topics only for multidisciplinary titles)")

for name, rs in (("random", rand), ("key journals", jour)):
    print(f"\n### oa_status distribution ({name}, n={len(rs)})\n")
    c = Counter(r["oa_status"] or "?" for r in rs)
    print(" | ".join(f"{k}: {v} ({pct(v,len(rs))})" for k, v in c.most_common()))
    print(f"\n### best-OA licence buckets among OA papers ({name})\n")
    oars = [r for r in rs if r["is_oa"] == "True"]
    c = Counter(lic_bucket(r["best_license"]) for r in oars)
    print(" | ".join(f"{k}: {v} ({pct(v,len(oars))})" for k, v in c.most_common()))
    c = Counter((r["best_license"] or "none") for r in oars)
    print("\nraw licence strings:", dict(c.most_common(12)))
    c = Counter((r["best_version"] or "none") for r in oars)
    print("best OA version:", dict(c.most_common()))

# Unpaywall vs OpenAlex agreement
both = [r for r in rows if r["upw_is_oa"] in ("True", "False")]
agree = sum(r["upw_is_oa"] == r["is_oa"] for r in both)
lic_agree = sum((r["upw_license"] or "") == (r["best_license"] or "") for r in both)
print(f"\n### Unpaywall cross-check: {len(both)} DOIs; is_oa agreement {pct(agree,len(both))}; best-licence string agreement {pct(lic_agree,len(both))}")
c = Counter((r["upw_host_type"] or "none") for r in both if r["upw_is_oa"] == "True")
print("Unpaywall best host_type among OA:", dict(c))

# Publishers in random sample
print("\n### Top publishers, random sample\n")
c = Counter(r["publisher"] or "?" for r in rand)
print(dict(c.most_common(12)))
c = Counter(r["journal"] or "?" for r in rand)
print("\nTop journals random:", dict(c.most_common(10)))
