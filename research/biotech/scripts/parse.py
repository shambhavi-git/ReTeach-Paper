"""Parse Europe PMC JATS XML into paper-level and figure-level metrics.

Usage: python -I parse.py <raw_dir> <out_dir>
Outputs: <out_dir>/papers.csv, <out_dir>/figures.csv, <out_dir>/corpus_stats.json
All numbers are measured from the XML by the rules below; difficulty_1to5 is a transparent computed score
(see difficulty()) and is labelled as computed in difficulty_notes.
"""
import csv, json, os, re, statistics, sys
import xml.etree.ElementTree as ET

# ---------------------------------------------------------------- helpers

def text(el):
    return "".join(el.itertext()) if el is not None else ""


def words(s):
    return len(re.findall(r"\b[\w'’\-]+\b", s))


def strip_ns(root):
    for el in root.iter():
        if isinstance(el.tag, str) and "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    return root

# ---------------------------------------------------------------- figure-type lexicon (caption keywords)
FIG_TYPES = {
    "western_blot": r"western|immunoblot|\bWB\b|immunoprecipitat|co-?IP\b|pull-?down",
    "gel_electrophoresis": r"agarose|\bgel\b|SDS-PAGE|native PAGE|Coomassie|T7E1|T7 endonuclease|Surveyor|EMSA|electrophoretic mobility|Southern blot|Northern blot|autoradiograph|silver stain",
    "flow_cytometry": r"flow cytometr|\bFACS\b|gating|gated|\bMFI\b|mean fluorescence intensity|cytometr",
    "dose_response": r"dose[- ]response|\bIC50\b|\bEC50\b|\bIC 50\b|\bEC 50\b|\bKD\b|\bK[dD]\b|titration|binding curve|concentration[- ]dependent|dose[- ]dependent|\bKi\b",
    "editing_efficiency": r"editing efficienc|indel|% editing|percent editing|base editing|prime editing|\bHDR\b|homology[- ]directed|\bNHEJ\b|on-target|off-target|amplicon sequenc|CRISPResso|knock-?in efficienc|cleavage efficienc|editing (frequenc|rate|outcome)",
    "survival_curve": r"survival|Kaplan|Kaplan[- ]Meier|log-?rank",
    "tumor_growth": r"tumou?r (volume|growth|burden)|xenograft|bioluminescen|\bIVIS\b",
    "microscopy": r"microscop|confocal|immunofluorescen|immunostain|scale bars?|\bstained|staining|\bIHC\b|immunohistochem|H&E|hematoxylin|haematoxylin|live[- ]cell imag|time-?lapse|\bFISH\b|\bTEM\b|electron micrograph|super-resolution|STORM|PALM",
    "microscopy_quant": r"(quantif\w+ of|quantified|per cell|per field|puncta|colocali[sz]ation|Pearson|intensity)",
    "bar_dot_stats": r"mean ?± ?s\.?e\.?m|mean ?± ?s\.?d|\bSEM\b|\bS\.E\.M\b|\bs\.e\.m\b|\bSD\b|\bs\.d\.\b|error bars|\bP ?[<=]|\bp ?[<=]|t[- ]test|ANOVA|Mann[- ]Whitney|Wilcoxon|Tukey|Bonferroni|Dunnett|Sidak|Šídák|two-tailed|unpaired|paired",
    "schematic": r"schematic|cartoon|diagram|illustrat|proposed model|working model|model (for|of) (the )?(mechanism|how)|workflow|overview of the|graphical",
    "heatmap": r"heat ?map|clustered|hierarchical clustering",
    "umap_tsne": r"UMAP|t-?SNE|tSNE|single[- ]cell|scRNA",
    "volcano_ma": r"volcano|MA plot|log2 ?fold|log2FC|fold change|differentially expressed|\bDEGs?\b",
    "structure": r"cryo-?EM|crystal structure|structure of|ribbon|density map|\bÅ\b|angstrom|AlphaFold|Rosetta|PDB|electron density|molecular dynamics|surface representation",
    "genome_tracks": r"genome browser|\bIGV\b|ChIP-?seq|ATAC-?seq|CUT&|browser tracks?|signal tracks?|tracks? (show|of)|reads? (density|coverage)|coverage tracks?",
    "sequence_alignment_logo": r"alignment|sequence logo|\blogo\b|motif|chromatogram|Sanger",
    "qpcr_expression": r"qPCR|RT-qPCR|qRT-PCR|real-time PCR|mRNA (level|expression)|relative expression",
    "elisa_cytokine": r"ELISA|cytokine|Luminex|ELISpot|IFN-?γ|IFNγ|IL-\d",
    "screen_ranking": r"CRISPR(i|a|-Cas9)? screens?|genetic screens?|genome-wide screens?|pooled screens?|knockout screens?|sgRNA (enrichment|abundance|depletion)|MAGeCK|screen hits|gene-level|guide-level|BAGEL|CERES|Chronos|dependency score",
    "luciferase_reporter": r"luciferase|reporter assay|dual-?luciferase|GFP reporter",
    "phylogeny": r"phylogen|phylogenetic tree|maximum[- ]likelihood tree|neighbou?r[- ]joining",
    "time_course": r"time[- ]course|kinetics|over time|hours? post|days? post",
    "scatter_correlation": r"correlation|scatter ?plot|Spearman|Pearson's|\bR2\b|R\^2|\br ?= ?-?0?\.\d",
    "gsea_pathway": r"GSEA|gene set enrichment|pathway enrichment|\bGO\b|gene ontology|KEGG",
    "mass_spec_proteomics": r"mass spectrometr|proteomic|LC-MS|\bTMT\b|SILAC|phosphoproteom|MS/MS",
    "animal_phenotype": r"body weight|mice were|mouse model|\bNSG\b|C57BL|per mouse|mice per group|littermates",
}
FIG_RX = {k: re.compile(v, re.I if k not in ("dose_response",) else 0) for k, v in FIG_TYPES.items()}
# case-insensitive for dose-response except Kd/Ki tokens
FIG_RX["dose_response"] = re.compile(r"(?i:dose[- ]response|IC50|EC50|IC 50|EC 50|titration|binding curve|concentration[- ]dependent|dose[- ]dependent)|\bK[dD]\b|\bKi\b")

STAT_N = re.compile(r"\bn ?= ?\d|\bn ?≥|\(n ?=|biological replicates|independent experiments|technical replicates|replicates", re.I)
STAT_ERR = re.compile(r"mean ?± ?|± ?s\.?e\.?m|± ?s\.?d|error bars|\bSEM\b|\bs\.e\.m|\bSD\b|\bs\.d\.|95% CI|confidence interval|median", re.I)
STAT_TEST = re.compile(r"t[- ]test|ANOVA|Mann[- ]Whitney|Wilcoxon|Tukey|Bonferroni|Dunnett|Sidak|Šídák|log-?rank|Fisher|chi-?square|Kruskal|Holm|Benjamini|FDR|two-sided|two-tailed|Student", re.I)
STAT_P = re.compile(r"\bP ?[<=>≤]|\bp ?[<=>≤]|\*{1,4} ?[Pp]|\bns\b|n\.s\.|not significant|P values?", re.I)
REPRESENTATIVE = re.compile(r"representative", re.I)
SUPP_REF = re.compile(r"Supplementa\w* (Fig|Table|Data|Video|Movie|Note|Information)|Fig(ure)?\.? ?S\d|Extended Data|Table S\d|Data S\d|Appendix|figure supplement|source data", re.I)
METHODS_REF = re.compile(r"see (the )?Methods|STAR ?Methods|Materials and Methods|described in Methods|see Methods", re.I)

ACRO = re.compile(r"\b(?=[A-Za-z0-9\-]*[A-Z][A-Za-z0-9\-]*[A-Z0-9])[A-Za-z][A-Za-z0-9\-]{1,9}\b")
DEF_PAREN = re.compile(r"\(([A-Za-z][A-Za-z0-9\-/]{1,10})(?:s)?\)")
COMMON_NOT_ABBR = {"DNA", "RNA", "PCR", "USA", "UK", "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII", "OK", "CA", "MA", "NY", "MO", "GE", "ID"}


def panel_labels(cap_xml, cap_text):
    """Return sorted list of panel letters found in a caption.
    Sources: <bold>a</bold>, (A), (A–C), A, / a, at sentence start, 'a–c,' ranges."""
    letters = set()
    def add_range(a, b):
        a, b = a.lower(), b.lower()
        if a <= b and ord(b) - ord(a) < 15:
            for c in range(ord(a), ord(b) + 1):
                letters.add(chr(c))
    for m in re.finditer(r"<bold>\s*\(?([A-Za-z])\)?\s*(?:[–\-—,]|and|to)?\s*\(?([A-Za-z])?\)?\s*[\.,:)]?\s*</bold>", cap_xml):
        if m.group(2):
            add_range(m.group(1), m.group(2))
        else:
            letters.add(m.group(1).lower())
    for m in re.finditer(r"\(([A-Za-z])(?:\s*(?:[–\-—]|to)\s*([A-Za-z]))?\)", cap_text):
        a, b = m.group(1), m.group(2)
        # avoid "(i)" roman numerals being read as panel i when there are no other letters near
        if b:
            add_range(a, b)
        else:
            letters.add(a.lower())
    for m in re.finditer(r"\(([A-Za-z])(?:,\s*([A-Za-z]))+\)", cap_text):
        for g in re.findall(r"[A-Za-z]", m.group(0)):
            letters.add(g.lower())
    for m in re.finditer(r"(?:^|[\.;]\s*)([a-zA-Z])(?:[–\-]([a-zA-Z]))?[,\.:]\s", cap_text):
        if m.group(2):
            add_range(m.group(1), m.group(2))
        else:
            letters.add(m.group(1).lower())
    # 'a)' / 'A)' style with closing paren only (common in Nat Commun, bioRxiv, Science).
    # Allow no whitespace after the paren: Cell/Science run panels together ("A) foo.B) bar").
    for m in re.finditer(r"(?:^|[\s\.;,)])([a-zA-Z])(?:\s*[-–—]\s*([a-zA-Z]))?\)\s*", cap_text):
        if m.group(2):
            add_range(m.group(1), m.group(2))
        else:
            letters.add(m.group(1).lower())
    # A caption's first panel letter is often glued to the title ("...enzymesA) Schematic"),
    # which no delimiter-based rule can see. If b,c,... were found, infer the missing 'a'.
    if letters and "a" not in letters and "b" in letters:
        letters.add("a")
    # keep only plausible contiguous run starting at 'a'
    if not letters or "a" not in letters:
        return [], False
    seq = sorted(l for l in letters if "a" <= l <= "z")
    # trim outliers beyond a gap of >3 letters
    out = []
    for l in seq:
        if out and ord(l) - ord(out[-1]) > 3:
            break
        out.append(l)
    gaps = len(out) != (ord(out[-1]) - ord("a") + 1)
    return out, gaps


def fig_type_hits(cap):
    return [k for k, rx in FIG_RX.items() if rx.search(cap)]


def classify_fig(el, in_supp_section):
    label = text(el.find("label")).strip()
    fid = el.get("id", "")
    lab = label.lower()
    if in_supp_section or re.search(r"\bS\d|supplement|extended data|appendix|figure \d+—figure supplement", lab) or re.search(r"(^|[^a-z])s\d+$|fig-?s\d|figs\d|supp", fid.lower()):
        if "extended data" in lab:
            return "extended"
        return "supp"
    return "main"


RESOURCE_RX = re.compile(
    r"(database|web ?server|webserver|web ?tool|web ?resource|web toolbox|knowledgebase|"
    r"data ?portal|atlas|catalog(ue)?|browser|repository|toolkit|"
    r"homology modell?ing|predicting the impact|\d{4} update|update \d{4}|"
    r"^[A-Za-z][\w\-]*\d(\.\d+)?:)", re.I)


def is_resource(title, m):
    """Database / web-server / resource papers have a different anatomy from experimental papers."""
    t = title or ""
    if RESOURCE_RX.search(t):
        return True
    # very short, few panels, no supplement: typical of a web-server note
    if m["body_words"] < 4500 and m["n_panels_main"] <= 6 and m["supp_total"] == 0:
        return True
    return False


def difficulty(m):
    """Computed difficulty 1-5 from measurable proxies (not a human judgement)."""
    s = 0.0
    s += min(m["n_panels_main"] / 60.0, 1.5)              # panel load
    s += min(m["abbr_per_1000w"] / 10.0, 1.5)              # jargon density
    s += 0.5 if m["supp_total"] >= 10 else 0               # supplement dependency
    s += min(m["caption_words_avg"] / 250.0, 1.0)          # caption density
    s += 0.5 if m["n_fig_types_distinct"] >= 10 else 0     # method breadth
    return max(1, min(5, round(1 + s)))


def parse_one(path, meta):
    raw = open(path, "rb").read()
    if b"<!ENTITY" in raw:
        raise ValueError("entity declarations refused")
    root = strip_ns(ET.fromstring(raw))
    body = root.find(".//body")
    back = root.find(".//back")
    front = root.find(".//front")
    raw_s = raw.decode("utf-8", "replace")

    # article type
    art_type = root.get("article-type", "")

    # supplementary sections in body/back
    supp_secs = []
    for sec in root.iter("sec"):
        t = text(sec.find("title")).lower()
        if any(k in t for k in ("supplementa", "extended data", "appendix", "supporting information")):
            supp_secs.append(sec)
    supp_ids = set()
    for sec in supp_secs:
        for f in sec.iter("fig"):
            supp_ids.add(id(f))
    for app in root.iter("app"):
        for f in app.iter("fig"):
            supp_ids.add(id(f))

    figs = []
    for f in root.iter("fig"):
        kind = classify_fig(f, id(f) in supp_ids)
        cap_el = f.find("caption")
        cap_xml = ET.tostring(cap_el, encoding="unicode") if cap_el is not None else ""
        cap_xml = re.sub(r"<(/?)(\w+)[^>]*>", lambda mm: f"<{mm.group(1)}{mm.group(2)}>", cap_xml)
        title = text(cap_el.find("title")) if cap_el is not None else ""
        cap = text(cap_el) if cap_el is not None else ""
        cap = re.sub(r"\s+", " ", cap).strip()
        letters, gaps = panel_labels(cap_xml, cap)
        figs.append({
            "fig_id": f.get("id", ""), "label": text(f.find("label")).strip(), "kind": kind,
            "caption_words": words(cap), "title_words": words(title),
            "panels": len(letters), "panel_letters": "".join(letters), "panel_gaps": gaps,
            "types": fig_type_hits(cap), "has_n": bool(STAT_N.search(cap)), "has_err": bool(STAT_ERR.search(cap)),
            "has_test": bool(STAT_TEST.search(cap)), "has_p": bool(STAT_P.search(cap)),
            "representative": bool(REPRESENTATIVE.search(cap)), "supp_ref": bool(SUPP_REF.search(cap)),
            "methods_ref": bool(METHODS_REF.search(cap)), "has_graphic": f.find("graphic") is not None,
            "caption": cap,
        })
    # nested sub-figures (fig-group) count
    n_fig_groups = len(list(root.iter("fig-group")))

    # body text, excluding figs/tables
    body_words = 0
    body_txt = ""
    if body is not None:
        parts = []
        for p in body.iter("p"):
            # skip paragraphs that are inside captions / tables
            parts.append(text(p))
        cap_txt = " ".join(text(f.find("caption")) for f in body.iter("fig") if f.find("caption") is not None)
        tw_txt = " ".join(text(t) for t in body.iter("table-wrap"))
        body_txt = " ".join(parts)
        body_words = max(0, words(body_txt) - words(cap_txt) - words(tw_txt))
    abstract = text(front.find(".//abstract")) if front is not None else ""

    # sections
    sec_titles = [text(s.find("title")).strip() for s in (body.findall("sec") if body is not None else [])]
    methods_in_body = any(re.search(r"method|experimental procedures|materials", t, re.I) for t in sec_titles)
    star_methods = bool(re.search(r"STAR\s*★?\s*Methods|KEY RESOURCES TABLE|Key resources table", raw_s, re.I))

    # supplementary material objects
    supp_mat = list(root.iter("supplementary-material"))
    supp_media = [s for s in supp_mat]
    n_media = len(list(root.iter("media")))

    # abbreviations
    glossary = root.find(".//glossary")
    gl_defs = []
    if glossary is not None:
        for d in glossary.iter("def-item"):
            gl_defs.append(text(d.find("term")).strip())
    defs = {}
    full_txt = (abstract + " " + body_txt)
    for m in DEF_PAREN.finditer(full_txt):
        tok = m.group(1)
        if sum(c.isupper() for c in tok) >= 2 and not tok.isdigit() and tok not in COMMON_NOT_ABBR and not re.fullmatch(r"[A-Z]\d*", tok):
            defs.setdefault(tok.rstrip("s") if tok.endswith("s") and tok[:-1].isupper() else tok, m.start())
    acro_uses = {}
    for m in ACRO.finditer(full_txt):
        tok = m.group(0)
        if sum(c.isupper() for c in tok) >= 2 and tok not in COMMON_NOT_ABBR:
            acro_uses.setdefault(tok, []).append(m.start())
    n_acro_unique = len(acro_uses)
    acro_tokens_total = sum(len(v) for v in acro_uses.values())
    # abbreviations defined and used >1000 words (approx chars*~6) after definition
    far = 0
    for tok, pos in defs.items():
        uses = acro_uses.get(tok, [])
        if any(u - pos > 6000 for u in uses):
            far += 1
    # abbreviations used in captions but not defined in that caption nor in glossary
    cap_undef = []
    main_caps = [f["caption"] for f in figs if f["kind"] == "main"]
    for c in main_caps:
        toks = {t for t in ACRO.findall(c) if sum(ch.isupper() for ch in t) >= 2 and t not in COMMON_NOT_ABBR}
        local = set(re.findall(r"\(([A-Za-z][A-Za-z0-9\-/]{1,10})\)", c))
        cap_undef.append(len([t for t in toks if t not in local]))

    # references
    n_refs = len(list(root.iter("ref")))
    # data / source-data / code availability
    has_source_data = bool(re.search(r"source data", raw_s, re.I))
    has_data_avail = bool(re.search(r"data availability|data and code availability|data and software availability|accession", raw_s, re.I))
    geo = len(set(re.findall(r"\bGSE\d{4,}", raw_s)))
    pdb = bool(re.search(r"\bPDB\b|EMD-\d+|EMDB", raw_s))
    has_code = bool(re.search(r"github\.com|zenodo|code availability", raw_s, re.I))
    # within-text figure references
    xrefs_fig = len([x for x in root.iter("xref") if x.get("ref-type") == "fig"])
    # in-text references to supplementary figures (text mentions)
    supp_mentions = len(re.findall(r"(Supplementary Fig(?:ure)?s?\.? ?\d|Fig(?:ure)?s?\.? ?S\d|Extended Data Fig(?:ure)?s?\.? ?\d|figure supplement \d)", body_txt, re.I))
    main_mentions = len(re.findall(r"\bFig(?:ure)?s?\.? ?\d", body_txt))

    main = [f for f in figs if f["kind"] == "main"]
    supp = [f for f in figs if f["kind"] in ("supp",)]
    ext = [f for f in figs if f["kind"] == "extended"]
    # eLife figure supplements count as supp
    types_main = {}
    for f in main:
        for t in f["types"]:
            types_main[t] = types_main.get(t, 0) + 1
    cap_avg = round(statistics.mean([f["caption_words"] for f in main]), 1) if main else None
    m = {
        "body_words": body_words, "n_main": len(main), "n_supp_figs_inline": len(supp), "n_extended": len(ext),
        "n_supp_files": len(supp_media), "n_media": n_media,
        "n_panels_main": sum(f["panels"] for f in main),
        "caption_words_avg": cap_avg or 0,
        "abbr_defined": len(defs), "glossary_terms": len(gl_defs), "acro_unique": n_acro_unique,
        "abbr_per_1000w": (acro_tokens_total / body_words * 1000) if body_words else 0,
        "abbr_far": far, "cap_undef_mean": round(statistics.mean(cap_undef), 1) if cap_undef else None,
        "n_refs": n_refs, "has_source_data": has_source_data, "has_data_avail": has_data_avail, "geo_series": geo,
        "pdb_emdb": pdb, "has_code": has_code, "xrefs_fig": xrefs_fig, "supp_mentions": supp_mentions,
        "main_mentions": main_mentions, "methods_in_body": methods_in_body, "star_methods": star_methods,
        "art_type": art_type, "n_fig_groups": n_fig_groups,
        "supp_total": len(supp) + len(ext) + (len(supp_media) if not supp and not ext else 0),
        "n_fig_types_distinct": len(types_main), "types_main": types_main,
        "main_panels_zero": sum(1 for f in main if f["panels"] == 0),
        "main_panel_gaps": sum(1 for f in main if f["panel_gaps"]),
        "acro_tokens_total": acro_tokens_total,
    }
    return m, figs


def main(raw, out):
    hits = json.load(open(os.path.join(raw, "search_results.json"), encoding="utf-8"))
    rows, figrows, details = [], [], []
    for i, h in enumerate(hits):
        pid = h.get("ppr_id") or h["pmcid"]
        path = os.path.join(raw, "xml", f"{pid}.xml")
        if not os.path.exists(path):
            continue
        try:
            m, figs = parse_one(path, h)
        except Exception as e:
            print("parse fail", pid, e); continue
        if m["n_main"] == 0 and m["body_words"] < 1500:
            # not a full research article (no figures / short) -> skip, but record
            details.append({"id": pid, "skipped": "no figs/short", **{k: m[k] for k in ("body_words", "n_main")}})
            continue
        res = is_resource(h.get("title"), m)
        d = difficulty(m)
        notes = (f"computed: panels={m['n_panels_main']}, acronym tokens/1000w={m['abbr_per_1000w']:.1f}, "
                 f"supp figs={m['supp_total']}, caption avg={m['caption_words_avg']}w, fig types={m['n_fig_types_distinct']}"
                 + ("; RESOURCE/database paper, not an experimental study" if res else ""))
        supp_n = m["n_supp_figs_inline"] + m["n_extended"]
        rows.append({
            "id": pid, "doi": h.get("doi") or "", "title": h.get("title") or "", "journal": h.get("journal") or "",
            "year": h.get("year") or "", "area": f"biotech/{h['topic']}",
            "open_access": "Y" if h.get("isOpenAccess") == "Y" else ("N (free full text in EPMC)" if h.get("isOpenAccess") == "N" else ""),
            "word_count": m["body_words"] or "", "n_main_figs": m["n_main"], "n_panels_main": m["n_panels_main"],
            "n_supp_figs": supp_n if supp_n else "",
            "caption_words_avg": m["caption_words_avg"], "n_abbreviations": m["abbr_defined"],
            "figure_types": ";".join(sorted(m["types_main"], key=lambda k: -m["types_main"][k])),
            "difficulty_1to5": d, "difficulty_notes": notes,
        })
        details.append({"id": pid, "is_resource": res, "topic": h["topic"], "journal": h.get("journal"), "year": h.get("year"),
                        "doi": h.get("doi"), "isOA": h.get("isOpenAccess"), "license": h.get("license"), **m})
        for f in figs:
            figrows.append({"paper": pid, "journal": h.get("journal"), "topic": h["topic"], **{k: (";".join(v) if isinstance(v, list) else v) for k, v in f.items() if k != "caption"}, "caption": f["caption"]})
    cols = ["id", "doi", "title", "journal", "year", "area", "open_access", "word_count", "n_main_figs", "n_panels_main",
            "n_supp_figs", "caption_words_avg", "n_abbreviations", "figure_types", "difficulty_1to5", "difficulty_notes"]
    with open(os.path.join(out, "papers.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
    if figrows:
        with open(os.path.join(out, "figures.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(figrows[0].keys())); w.writeheader(); w.writerows(figrows)
    json.dump(details, open(os.path.join(out, "paper_details.json"), "w", encoding="utf-8"), indent=1)
    print("papers", len(rows), "figures", len(figrows))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
