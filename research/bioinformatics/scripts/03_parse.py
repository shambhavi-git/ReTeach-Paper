"""Parse JATS XML into per-paper and per-figure metrics.

Run: python -I scripts/03_parse.py raw/search/candidates.json raw/xml <outdir>
Writes papers_raw.json, figures.csv (one row per figure), papers.csv (brief schema).
Everything here is MEASURED from XML except figure_types (keyword inference from
captions) and difficulty (a transparent formula, documented in REPORT.md).
"""
import csv, json, re, sys
from collections import Counter
from pathlib import Path
import copy
import xml.etree.ElementTree as ET

XLINK = "{http://www.w3.org/1999/xlink}"

def txt(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""

def words(s):
    return len(re.findall(r"[A-Za-z0-9][\w\-'.]*", s))

# ---------------------------------------------------------------- figure types
FIG_TYPES = [
    ("umap_tsne", r"\bumap\b|t-?sne|\btsne\b|force[- ]directed|\bphate\b|low-dimensional embedding|uniform manifold"),
    ("heatmap", r"heat ?map|clustermap|hierarchical(ly)? cluster|dendrogram"),
    ("volcano", r"volcano"),
    ("ma_plot", r"\bma[- ]plot|mean[- ]difference plot|log2 ?fold change versus|mean expression versus"),
    ("manhattan", r"manhattan"),
    ("qq_plot", r"\bq-?q[- ]plot|quantile[- ]quantile|\bqq\b"),
    ("locus_zoom", r"locuszoom|locus[- ]zoom|regional association|fine-?mapp|credible set|colocali[sz]ation"),
    ("roc_pr", r"\broc\b|receiver operating|\bauroc\b|\bauc\b|precision[- ]recall|\bauprc\b|\bpr curve"),
    ("benchmark", r"benchmark|compared (with|to) (other|existing|state-of-the-art)|competing methods|outperform|performance of (the )?(methods|tools)|runtime|run time|memory usage|f1[- ]score|adjusted rand|\bari\b|\bnmi\b|accuracy of"),
    ("genome_browser", r"genome browser|\bigv\b|ucsc|browser (view|track|snapshot|shot)|\btracks?\b|coverage (track|profile)|signal track"),
    ("phylo_tree", r"phylogen|maximum[- ]likelihood tree|\btree\b|clade"),
    ("seq_logo", r"sequence logo|\blogos?\b|position weight matri|\bpwm\b|motif logo"),
    ("schematic", r"schematic|overview of|workflow|pipeline|illustration|cartoon|framework|diagram|outline of|design of the|architecture"),
    ("structure", r"crystal structure|cryo-?em|alphafold|structure prediction|predicted structure|plddt|ribbon|cartoon representation|\bpdb\b|surface representation|tertiary structure|3d structure|protein structure|rmsd|tm-?score"),
    ("hic_contact", r"\bhi-?c\b|contact map|contact matri|\btad\b|\btads\b|chromatin interaction"),
    ("pca", r"principal component|\bpca\b|\bpc1\b|\bmds\b|multidimensional scaling"),
    ("trajectory", r"pseudotime|trajector|rna velocity|lineage tree|diffusion map"),
    ("spatial_map", r"spatial (map|transcriptom|distribution|plot|expression)|visium|merfish|slide-?seq|xenium|tissue section"),
    ("bar", r"bar ?(plot|chart|graph)s?|barplot|stacked bars?|bars (show|represent|indicate|denote)|bar heights?"),
    ("box_violin", r"box ?plot|boxplot|violin|whisker|interquartile"),
    ("scatter", r"scatter|correlation between|pearson|spearman|each (dot|point) represents"),
    ("dot_plot", r"dot ?plot|bubble (plot|chart)|dot size|size of (the )?(dot|circle)s?"),
    ("line_curve", r"line plot|curves?\b|as a function of"),
    ("venn_upset", r"venn|upset|overlap between"),
    ("network", r"network|graph of interactions|interaction graph|nodes? (represent|indicate)"),
    ("sankey", r"sankey|alluvial|river plot"),
    ("survival", r"kaplan|survival curve|hazard ratio"),
    ("enrichment", r"enrichment|gene ontology|\bgo terms?\b|\bgsea\b|kegg|pathway analysis"),
    ("circos_ideogram", r"circos|ideogram|karyotype|chromosome map"),
    ("density_hist", r"density plot|kernel density|distribution of|histogram|ridge ?plot|cumulative distribution|\bcdf\b"),
    ("microscopy", r"microscop|immunofluorescen|confocal|\bstaining\b|scale bar|\bh&e\b|\bfish\b"),
    ("western_gel", r"western blot|immunoblot|\bgel\b|electrophoresis"),
    ("sequence_alignment", r"multiple sequence alignment|aligned sequences|sequence alignment|\bmsa\b"),
    ("oncoplot", r"oncoprint|oncoplot|mutation landscape|waterfall plot"),
]
FIG_RE = [(n, re.compile(p, re.I)) for n, p in FIG_TYPES]

STAT_PATTERNS = {
    "p_value": r"\bp[- ]?(value)?s?\s*[<=>≤]|\bp[- ]values?\b|\bp-?val",
    "multiple_testing": r"\bfdr\b|false discovery|benjamini|bonferroni|adjusted p|p\.?adj|padj|q[- ]?values?|\bq\s*[<=]|\bholm\b|storey|family-?wise|multiple (testing|comparison|hypothesis)",
    "test_named": r"t-?test|wilcoxon|mann[- ]whitney|fisher'?s exact|hypergeometric|chi-?squared|χ2|kruskal|anova|permutation test|log-?rank|likelihood ratio|kolmogorov|binomial test|z-?test|linear mixed|regression",
    "n_reported": r"\bn\s*=\s*\d",
    "error_bars": r"error bars?|± ?s\.?[de]\.?m?|mean ± |standard (error|deviation)|confidence interval|\b95% ci|shaded (area|region|band)",
    "box_def": r"(centre|center|middle) line|box (limits|bounds|edges)|whiskers? (extend|indicate|show|represent)|interquartile",
    "stars": r"\*\s*p\s*<|\*\*\*|ns,? not significant|n\.s\.",
    "threshold": r"genome-?wide significan|5 ?× ?10|5e-?8|5 x 10",
}
STAT_RE = {k: re.compile(v, re.I) for k, v in STAT_PATTERNS.items()}

ABBR_DEF = re.compile(r"\(([A-Za-z][A-Za-z0-9\-/]{1,11})\)")

def is_abbr(tok):
    up = sum(1 for c in tok if c.isupper())
    return up >= 2 or (up >= 1 and any(c.isdigit() for c in tok) and len(tok) <= 8)

# ---------------------------------------------------------------- panels
LETTER = "abcdefghijklmnopqrstuvwxyz"

def panel_labels(cap_el):
    """Return (labels_set, method). Panel labels from bold tags first, then text patterns."""
    labels = set()
    method = None
    # 1. bold / italic single letters or ranges inside the caption
    for b in [x for x in cap_el.iter() if x.tag in ("bold", "b")]:
        t = "".join(b.itertext()).strip().strip("().:,;").strip()
        m = re.fullmatch(r"([A-Za-z])(\s*[-–—,&]\s*([A-Za-z]))*", t)
        if m and len(t) <= 9:
            letters = re.findall(r"[A-Za-z]", t)
            if re.search(r"[-–—]", t) and len(letters) == 2:
                a, z = letters[0].lower(), letters[1].lower()
                if a in LETTER and z in LETTER and LETTER.index(z) >= LETTER.index(a):
                    letters = list(LETTER[LETTER.index(a): LETTER.index(z) + 1])
            labels.update(l.lower() for l in letters)
            method = "bold"
    capt = txt(cap_el)
    # 2. parenthesised labels (a), (A), (a,b), (a–c), (A and B)
    if not labels:
        for m in re.finditer(r"\(([A-Za-z])((?:\s*(?:[-–—,]|and)\s*[A-Za-z])*)\)", capt):
            letters = re.findall(r"\b[A-Za-z]\b", m.group(0))
            if re.search(r"[-–—]", m.group(0)) and len(letters) == 2:
                a, z = letters[0].lower(), letters[1].lower()
                if LETTER.index(z) >= LETTER.index(a):
                    letters = list(LETTER[LETTER.index(a): LETTER.index(z) + 1])
            labels.update(l.lower() for l in letters)
        if labels:
            method = "paren"
    # 3. sentence-initial "A." / "a " / "A:" labels
    if not labels:
        for m in re.finditer(r"(?:^|[.;]\s+)([A-Ha-h])[.:)]\s+[A-Z]", capt):
            labels.add(m.group(1).lower())
        # bioRxiv-style "...divergence.C. Assessment" (no space after the previous sentence)
        for m in re.finditer(r"(?:^|[.;:]\s*)([A-L])\.\s*[A-Z]", capt):
            labels.add(m.group(1).lower())
        if len(labels) >= 2:
            method = "initial"
        else:
            labels = set()
    # sanity: drop isolated stray letters far beyond the run (e.g. "(x)" axis labels)
    if labels:
        idx = sorted(LETTER.index(l) for l in labels if l in LETTER)
        run = [idx[0]]
        for i in idx[1:]:
            if i - run[-1] <= 3:
                run.append(i)
            else:
                break
        labels = {LETTER[i] for i in run}
        # a real panel series starts at a (or b when a is a schematic mentioned without label)
        if run[0] > 1 or len(run) < 2:
            labels, method = set(), None
    return labels, method


def gap_info(labels):
    if not labels:
        return 0, 0
    idx = sorted(LETTER.index(l) for l in labels)
    n = idx[-1] + 1  # assume panels a..max
    missing = n - len(idx)
    return n, missing


SUPP_LABEL = re.compile(r"supplement|extended data|^fig(ure)?\.?\s*s\d|^s\d|additional file|appendix|figure s\d|^figure [a-z]?\d+[-–]figure supplement", re.I)


def classify_fig(label, parent_tags):
    if label and SUPP_LABEL.search(label):
        return "extended" if re.search(r"extended data", label, re.I) else "supp"
    if "app" in parent_tags or "supplementary-material" in parent_tags:
        return "supp"
    if label and re.search(r"figure supplement", label, re.I):
        return "supp"
    return "main"


def sec_titles(root):
    return [txt(s.find("title")) for s in root.iter("sec") if s.find("title") is not None]


def parse(path, meta):
    root = ET.parse(str(path)).getroot()
    for el in root.iter():
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    parent = {c: p for p in root.iter() for c in p}
    body = root.find(".//body")

    res = {"ftid": meta["ftid"], "doi": meta.get("doi"), "title": meta.get("title"),
           "journal": meta["journal_label"], "year": meta.get("year"),
           "article_type": root.get("article-type")}
    if body is None:
        res["no_body"] = True
        return res, []

    # ---- body text minus figures/tables
    body_copy = copy.deepcopy(body)
    bparent = {c: p for p in body_copy.iter() for c in p}
    for el in [e for e in body_copy.iter() if e.tag in ("fig", "table-wrap", "supplementary-material", "fig-group")]:
        pp = bparent.get(el)
        if pp is not None and el in list(pp):
            pp.remove(el)
    body_text = txt(body_copy)
    res["word_count"] = words(body_text)
    secs = sec_titles(body)
    res["section_titles"] = secs[:40]

    # methods text
    methods_words = 0
    for s in body.findall("sec"):
        tt = txt(s.find("title")).lower() if s.find("title") is not None else ""
        st = (s.get("sec-type") or "").lower()
        if ("method" in tt or "method" in st or "materials" in tt):
            methods_words += words(txt(s))
    res["methods_words"] = methods_words

    # ---- figures
    figs = []
    for fig in root.iter("fig"):
        label = txt(fig.find("label"))
        cap = fig.find("caption")
        if cap is None:
            cap = ET.Element("caption")
        cap_text = txt(cap)
        if not label:
            m = re.match(r"^(Supplementary )?(Fig(ure)?\.?\s*S?\d+)", cap_text)
            label = m.group(0) if m else ""
        ancestors, a = set(), parent.get(fig)
        while a is not None:
            ancestors.add(a.tag); a = parent.get(a)
        kind = classify_fig(label, ancestors)
        labs, method = panel_labels(cap)
        n_pan, missing = gap_info(labs)
        n_graphics = len(list(fig.iter("graphic")))
        types = [n for n, rx in FIG_RE if rx.search(cap_text)]
        stats = [k for k, rx in STAT_RE.items() if rx.search(cap_text)]
        figs.append({"ftid": meta["ftid"], "label": label, "kind": kind,
                     "caption_words": words(cap_text), "n_panels": n_pan or 1,
                     "panel_letters_found": len(labs), "panel_letters_missing": missing,
                     "panel_method": method or "none",
                     "positional_refs": len(re.findall(r"\b(top|bottom|upper|lower|left|right|middle|inset)\b", cap_text, re.I)), "n_graphics": n_graphics,
                     "types": "|".join(types), "stats": "|".join(stats),
                     "caption": cap_text[:4000]})
    main = [f for f in figs if f["kind"] == "main"]
    res["n_main_figs"] = len(main)
    res["n_panels_main"] = sum(f["n_panels"] for f in main)
    res["n_ext_figs_inline"] = sum(1 for f in figs if f["kind"] == "extended")
    res["n_supp_figs_inline"] = sum(1 for f in figs if f["kind"] == "supp")
    res["caption_words_avg"] = round(sum(f["caption_words"] for f in main) / len(main), 1) if main else None
    res["n_tables"] = len(list(body.iter("table-wrap")))

    full_text = txt(root)
    # supplementary figure count: highest supplementary figure number referenced anywhere
    nums = [int(x) for x in re.findall(r"(?:Supplementary|Suppl\.?|Additional file \d+:?)\s*Fig(?:ure|\.)?s?\.?\s*S?(\d{1,2})", full_text, re.I)]
    nums += [int(x) for x in re.findall(r"\bFig(?:ure|\.)?s?\.?\s*S(\d{1,2})\b", full_text)]
    nums += [int(x) for x in re.findall(r"\bFigure\s+\d+[-–—]figure supplement\s+(\d+)", full_text)]
    nums += [int(x) for x in re.findall(r"\bS(\d{1,2})\s+Fig", full_text)]  # PLOS style "S3 Fig"
    res["max_supp_fig_ref"] = max(nums) if nums else 0
    ext = [int(x) for x in re.findall(r"Extended Data Fig(?:ure|\.)?\s*(\d{1,2})", full_text, re.I)]
    res["max_ext_fig_ref"] = max(ext) if ext else 0
    st_nums = []
    for a, b in re.findall(r"Supplementary (?:Data|Tables?)\s*S?(\d{1,2})|\bTables?\s+S(\d{1,2})\b", full_text, re.I):
        st_nums.append(int(a or b))
    res["max_supp_table_ref"] = max(st_nums) if st_nums else 0
    res["n_supp_material_elems"] = len(list(root.iter("supplementary-material")))
    res["n_refs"] = len(list(root.iter("ref")))

    # how often body text references supp material
    res["supp_refs_in_text"] = len(re.findall(r"Supplementary (Fig|Table|Data|Note|Information|Material)|Additional file|Extended Data|\bFig(ure|\.)?\s*S\d|\bTable S\d|\bS\d{1,2}\s+(Fig|Table|Text|Data|File|Appendix)", body_text, re.I))
    res["main_fig_refs_in_text"] = len(re.findall(r"\bFig(?:ure|\.|s\.?|ures)?\s*\d", body_text))

    # ---- abbreviations
    defs = {}
    for m in ABBR_DEF.finditer(body_text):
        tok = m.group(1)
        if is_abbr(tok) and tok not in defs:
            defs[tok] = m.start()
    glossary = len(list(root.iter("def-item")))
    res["n_abbreviations"] = max(len(defs), glossary)
    res["n_abbr_glossary"] = glossary
    # abbreviation-like tokens used (all caps tokens >=2 chars) in body
    caps = Counter(re.findall(r"\b[A-Z][A-Z0-9\-]{1,10}[a-z]?\b", body_text))
    res["n_caps_tokens_unique"] = len(caps)
    res["n_caps_tokens_undefined"] = sum(1 for k in caps if k not in defs)
    # distance: for each defined abbr, words between definition and last use
    far = 0
    for tok, pos in defs.items():
        last = body_text.rfind(tok)
        if last - pos > 20000:  # ~3000 words
            far += 1
    res["n_abbr_used_far_from_def"] = far
    # abbreviations in main captions that are not defined inside that caption
    cap_undef = []
    for f in main:
        c = f["caption"]
        toks = set(re.findall(r"\b[A-Z][A-Z0-9\-]{1,10}\b", c))
        undefined = [t for t in toks if f"({t})" not in c and len(t) >= 2]
        cap_undef.append(len(undefined))
    res["caption_undefined_abbr_avg"] = round(sum(cap_undef) / len(cap_undef), 1) if cap_undef else None

    # ---- availability
    avail_txt = ""
    for s in root.iter("sec"):
        tt = txt(s.find("title")).lower() if s.find("title") is not None else ""
        st = (s.get("sec-type") or "").lower()
        if "availab" in tt or "availab" in st or "data access" in tt:
            avail_txt += " " + txt(s)
    for n in [x for x in root.iter() if x.tag in ("notes", "fn")]:
        t = txt(n)
        if re.search(r"(data|code|software) availab", t, re.I):
            avail_txt += " " + t
    res["has_data_avail"] = bool(re.search(r"data", avail_txt, re.I)) or bool(re.search(r"data availability", full_text, re.I))
    res["has_code_avail"] = bool(re.search(r"code availab|software availab|availability and implementation", full_text, re.I))
    res["github"] = bool(re.search(r"github\.com|gitlab|bitbucket", full_text, re.I))
    res["zenodo"] = bool(re.search(r"zenodo|figshare|dryad|osf\.io", full_text, re.I))
    res["geo_sra"] = bool(re.search(r"\bGSE\d{3,}|\bSR[APRX]\d{4,}|PRJNA\d+|E-MTAB-\d+|\bEGA[SD]\d+|dbGaP|phs\d{6}", full_text))
    res["source_data"] = bool(re.search(r"source data", full_text, re.I))
    res["docker_conda"] = bool(re.search(r"docker|singularity|conda|bioconda|pip install|cran|bioconductor", full_text, re.I))
    res["upon_request"] = bool(re.search(r"(upon|on) (reasonable )?request", avail_txt or full_text, re.I))

    # ---- stats in whole text
    res["text_mentions_fdr"] = bool(STAT_RE["multiple_testing"].search(full_text))
    res["text_mentions_pvalue"] = bool(STAT_RE["p_value"].search(full_text))
    return res, figs


def difficulty(r):
    """Transparent heuristic, 1-5. Documented in REPORT.md."""
    s = 0
    s += min(r.get("n_abbreviations", 0) / 25, 1.5)
    s += min(r.get("n_panels_main", 0) / 40, 1.0)
    s += min((r.get("supp_refs_in_text", 0)) / 40, 1.0)
    s += min((r.get("caption_undefined_abbr_avg") or 0) / 6, 1.0)
    s += 0.5 if r.get("word_count", 0) > 7000 else 0
    return max(1, min(5, round(1 + s * 4 / 5)))


def main(cands, xmldir, outdir):
    out = Path(outdir)
    meta = json.loads(Path(cands).read_text(encoding="utf-8"))
    allp, allf = [], []
    for m in meta:
        p = Path(xmldir) / f"{m['ftid']}.xml"
        if not p.exists():
            continue
        try:
            r, figs = parse(p, m)
        except Exception as e:
            print("PARSE FAIL", m["ftid"], e)
            continue
        if r.get("no_body"):
            print("no body", m["ftid"])
            continue
        if r.get("article_type") in ("news", "correction", "letter", "obituary", "discussion", "editorial") \
                or r.get("word_count", 0) < 800:
            print("excluded non-research", m["ftid"], r.get("article_type"), r.get("word_count"))
            continue
        r["figure_types_counter"] = dict(Counter(t for f in figs if f["kind"] == "main" for t in f["types"].split("|") if t))
        allp.append(r)
        allf.extend(figs)
    (out / "papers_raw.json").write_text(json.dumps(allp, indent=1), encoding="utf-8")
    with open(out / "figures.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(allf[0].keys()))
        w.writeheader(); w.writerows(allf)
    cols = ["id", "doi", "title", "journal", "year", "area", "open_access", "word_count", "n_main_figs",
            "n_panels_main", "n_supp_figs", "caption_words_avg", "n_abbreviations", "figure_types",
            "difficulty_1to5", "difficulty_notes"]
    with open(out / "papers.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in allp:
            supp = max(r["max_supp_fig_ref"], r["n_supp_figs_inline"]) + max(r["max_ext_fig_ref"], r["n_ext_figs_inline"])
            ft = sorted(r["figure_types_counter"].items(), key=lambda x: -x[1])
            notes = (f"heuristic: abbr={r['n_abbreviations']}, panels={r['n_panels_main']}, "
                     f"supp_refs={r['supp_refs_in_text']}, undefined_abbr_per_caption={r['caption_undefined_abbr_avg']}")
            w.writerow({"id": r["ftid"], "doi": r["doi"], "title": r["title"], "journal": r["journal"],
                        "year": r["year"], "area": "bioinformatics", "open_access": "Y",
                        "word_count": r["word_count"], "n_main_figs": r["n_main_figs"],
                        "n_panels_main": r["n_panels_main"], "n_supp_figs": supp if supp else "",
                        "caption_words_avg": r["caption_words_avg"], "n_abbreviations": r["n_abbreviations"],
                        "figure_types": ";".join(f"{k}:{v}" for k, v in ft),
                        "difficulty_1to5": difficulty(r), "difficulty_notes": notes})
    print("papers", len(allp), "figures", len(allf))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
