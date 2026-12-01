"""Append the deep-read papers to papers.csv (measured columns from the parser) and overwrite
difficulty with the PI-style judgement from the deep read. Corpus rows that were deep-read get
their difficulty overwritten too. Judgement text is mine (estimated), marked 'DEEP-READ'.
Run: python -I scripts/08_merge_deep.py
"""
import csv, json
from pathlib import Path

J = {
 "PMC6964114": (3, "DEEP-READ: 21 main figs in a repeating UMAP/metric pair per dataset; reader must learn kBET, LISI (iLISI/cLISI), ASW, ARI and that axes are '1 - metric'; UMAP grids have 32 unlabelled sub-plots; p-values in text but none on figures; numbers live in Additional file tables S1-S7."),
 "PMC6927181": (4, "DEEP-READ: statistics-heavy (NB GLM, overdispersion, regularisation, Pearson residuals); Fig 3 a,b only interpretable against Fig 1 d,e; Fig 6d is an MA-style DE plot with chance band and 1% FDR."),
 "PMC8748196": (4, "DEEP-READ: 5 main figs but 9 Extended Data and 42 Supplementary Figs; 14 metrics aggregated 40/60 into a 'funky heatmap' (size+colour+rank) with '55 additional rows not shown'; method choice table (Fig 5a) encodes absence as blank."),
 "PMC6949130": (5, "DEEP-READ: Brief Communication, 2 figs, 281-word caption; proteomics-specific FDR estimation via two-species (human-maize) library where each plotted point is a decoy; caption warns tools' q-values are not comparable; boxplot whiskers are 1-99th percentile, not 1.5 IQR."),
 "PMC6853612": (3, "DEEP-READ: Cell Systems author manuscript (not OA licence but in PMC); 2 figs with 371/231-word captions; parameters pN, pK, pANN, BCMVN must be learned first; Wilcoxon tests use cells as n (n = 33,328) with BH correction."),
 "PMC6886585": (4, "DEEP-READ: CRISPRi-FlowFISH + ABC model; genome-browser arcs with -log10 p under elements; PR curve with letter-coded single-point comparators explained only in caption; test statistics delegated to Supplementary Table 3; Extended Data precede main figures in the XML."),
 "PMC5934326": (4, "DEEP-READ: GWAS meta-analysis (135,458 cases); Manhattan/QQ with lambda 1.318 vs lambda1000 1.002 needing polygenicity-vs-inflation explanation; panel letters absent from the author-manuscript image; LDSC, liability-scale GRS assumed; 23andMe data access-restricted."),
 "PMC8371605": (5, "DEEP-READ: AlphaFold2; metrics GDT, lDDT-Ca, r.m.s.d., TM-score; architecture diagrams with array shapes; algorithm lives in Supplementary Information (18 pointers from main text); structure overlays use blue=predicted, green=experimental."),
 "PMC6129281": (1, "DEEP-READ: Application note, 6 short figs (captions 37 words avg); QC curves and duplication plots; zero supplementary dependence."),
 "PMC10767809": (2, "DEEP-READ: NAR database update; sequence logos in bits; Fig 2D Gini coefficient drops after trimming although the caption says informative positions are 'concentrated', which a novice reads backwards."),
 "PMC6247931": (2, "DEEP-READ: one-figure application note; the figure is a screenshot of a live web app (time-scaled phylogeny, map, entropy track) with no colour legend visible; no support values on the tree."),
 "biorxiv_378125": (4, "DEEP-READ: cell2location preprint via bioRxiv JATS; Bayesian deconvolution; 268-323-word captions, sub-numbered steps (1)-(4) inside panel A; 'Plotted as in above'; abstract uses a Cyrillic 'c' in 'cell2location'; caption letters run into preceding sentence ('divergence.C.')."),
 "PPR232379": (3, "DEEP-READ: COVID-19 scRNA atlas preprint (1,462,702 cells); same caption mixes adjusted and unadjusted P < 0.05 across sibling panels; volcano uses cell-level Wilcoxon; copy-paste error ('BCR' in TCR panel); Supplementary Figs inline in preprint XML."),
 "PMC7745377": (3, "DEEP-READ: FAN-C Hi-C toolkit; Fig 3 has 15 panels A-O (uppercase in image, lowercase in caption); caption for 3d says 'same region as in a' but the region is panel b; 'Note the outlier on the far right' unexplained; gene labels in 3O are a few pixels high at PMC web resolution."),
}

base = Path(".")
rows = list(csv.DictReader(open(base / "papers.csv", encoding="utf-8")))
cols = list(rows[0].keys())
have = {r["id"] for r in rows}
for r in rows:
    if r["id"] in J:
        r["difficulty_1to5"], r["difficulty_notes"] = J[r["id"]]
deep = {r["id"]: r for r in csv.DictReader(open(base / "raw/deep/parsed/papers.csv", encoding="utf-8"))}
meta = {p["ftid"]: p for p in json.load(open(base / "raw/deep/parsed/papers_raw.json", encoding="utf-8"))}
for k, r in deep.items():
    if k in have:
        continue
    r["title"] = r["title"] or ""
    r["difficulty_1to5"], r["difficulty_notes"] = J.get(k, (r["difficulty_1to5"], r["difficulty_notes"]))
    if k == "PMC6853612":
        r["open_access"] = "N (author manuscript in PMC)"
    rows.append(r)
# fill titles for deep rows from XML
import xml.etree.ElementTree as ET
for r in rows:
    if not r["title"] and r["id"] in J:
        p = base / "raw/deep" / f"{r['id']}.xml"
        t = ET.parse(p).getroot()
        for el in t.iter():
            if isinstance(el.tag, str) and el.tag.endswith("article-title"):
                r["title"] = " ".join("".join(el.itertext()).split()); break
with open(base / "papers.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=cols)
    w.writeheader(); w.writerows(rows)
print(len(rows), "rows")
