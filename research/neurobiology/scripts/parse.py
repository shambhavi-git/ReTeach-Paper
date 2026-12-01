"""Parse Europe PMC JATS XML for neurobiology papers.

Outputs (in research/neurobiology/):
  papers.csv            brief-mandated columns
  papers_extended.csv   extra measured columns
  raw/figures.jsonl     one record per figure (labels, panels, types, stats flags)

Run: python -I scripts/parse.py
Everything here is measured from XML text with regexes; see REPORT.md for the
known failure modes (panel parsing, supp counts, abbreviation detection).
"""
import sys as _sys
_sys.stdout.reconfigure(encoding="utf-8")
import csv
import glob
import json
import os
import re
from collections import Counter

import copy
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XML = os.path.join(HERE, "raw", "xml")
CANDS = os.path.join(HERE, "raw", "search", "candidates.json")

MML = "{http://www.w3.org/1998/Math/MathML}"
XLINK = "{http://www.w3.org/1999/xlink}"

# ---------------------------------------------------------------- figure types
# Keyword rules applied to the lower-cased caption (title + text). Multi-label.
FIG_TYPES = [
    ("patch_clamp_ephys", r"whole[- ]cell|patch[- ]clamp|current[- ]clamp|voltage[- ]clamp|\bm?[ei]psc|\bs[ei]psc|\bepsp|\bipsp|action potential|rheobase|input resistance|holding potential|f[- ]?i curve|paired[- ]pulse|\bppr\b|fepsp|\bltp\b|\bltd\b|slice recording|perforated patch|cell[- ]attached|membrane potential"),
    ("extracellular_units", r"single[- ]unit|(?:isolated|sorted|putative|recorded|responsive) units|spike sort|neuropixels|tetrode|silicon probe|firing rate|spiking|spike train|multi[- ]?unit|juxtacellular|place cells?|grid cells?|head[- ]direction"),
    ("raster_psth", r"raster|psth|peri[- ]?stimulus time|peri[- ]?event|spike density|time histogram"),
    ("lfp_oscillation", r"\blfp\b|local field potential|oscillation|theta|gamma (?:power|oscillation|band)|ripple|spectrogram|power spectr|coherence|\beeg\b|\becog\b|spindle"),
    ("calcium_imaging", r"gcamp|calcium imaging|ca2\+ imaging|ca\(2\+\) imaging|δf/f|Δf/f|df/f|\bdf/f0|two[- ]photon imaging|2p imaging|miniscope|fiber photometry|fibre photometry|photometry|jrgeco|rcamp|grab[- ]?da|dlight|iglusnf|voltage imaging|widefield imaging|wide[- ]field imaging"),
    ("optogenetics", r"optogenetic|channelrhodopsin|\bchr2\b|chrimson|chronos|archt|\barch\b|halorhodopsin|nphr|stgtacr|gtacr|photoinhibition|photostimulation|light[- ]?(?:on|off) trials|laser (?:on|off|stimulation)|blue light|473[- ]?nm|590[- ]?nm|soma[- ]?targeted opsin"),
    ("chemogenetics", r"dreadd|\bcno\b|clozapine|hm3dq|hm4di|deschloroclozapine|\bdcz\b|psam"),
    ("behaviour", r"behavio|maze|freezing|open field|licking|\blicks?\b|lever press|rotarod|nose[- ]?poke|go/no[- ]?go|reaction time|choice|discrimination task|conditioning|fear|reward|morris water|novel object|social interaction|forced swim|tail suspension|sucrose preference|grooming|locomotion|running speed|psychometric|trial(?:s)? |task performance|hit rate|false alarm|whisk|pupil|head[- ]fixed|virtual reality|self[- ]administration|place preference"),
    ("tracing_anatomy", r"tracing|tracer|retrograde|anterograde|rabies|\bctb\b|cholera toxin|injection site|projection(?:s)? (?:to|from)|axonal projection|monosynaptic|starter cells|fluorogold|\baav\b|viral injection|coronal section|sagittal section|atlas|allen (?:ccf|brain)|registered to|terminal fields?|whole[- ]brain|clearing|idisco|clarity|light[- ]sheet|reconstruction of (?:the )?(?:axon|dendrit|neuron)|morpholog"),
    ("microscopy_ihc", r"immunostain|immunohisto|immunofluoresc|immunolabel|confocal|scale bars?|stained|staining|\bdapi\b|fluorescence image|representative image|micrograph|in situ hybridi|smfish|rnascope|fish\b|labeled with|antibod|\bihc\b"),
    ("electron_microscopy", r"electron micro|\bem\b|\btem\b|\bsem image|serial[- ]section|connectom|cryo[- ]?et|ultrastruct|synaptic vesicles? (?:were|density)|fib[- ]sem|sbem"),
    ("connectivity_circuit_diagram", r"circuit diagram|circuit model|wiring diagram|connectivity (?:diagram|matrix|map)|schematic of (?:the )?(?:circuit|connectiv|pathway)|summary (?:schematic|model|diagram)|proposed model|working model|model of how"),
    ("schematic_design", r"schematic|experimental (?:design|timeline|paradigm|setup|protocol)|timeline|illustration|cartoon|diagram|strategy|paradigm"),
    ("bar_dot_stats", r"mean ?± ?s\.?e\.?m|mean ?± ?s\.?d|\bsem\b|s\.e\.m\.|error bars?|bar graphs?|\bbars\b|box ?plots?|violin|each dot|individual (?:animals|mice|cells|points|data points)|dots represent|circles represent|lines connect|paired|p ?[<=>] ?0?\.\d|\*p|\*\*|n\.s\.|\bns\b"),
    ("time_course_traces", r"traces?|time course|over time|averaged? (?:response|trace)|example (?:trace|recording)|kymograph"),
    ("heatmap", r"heat ?map|heatmap|color[- ]?coded|colour[- ]?coded|colormap|colour ?map|color scale|colour scale|correlation matrix|matrix"),
    ("dim_reduction_decoding", r"\bpca\b|principal component|umap|t-?sne|decod|classifier|svm|dimensionality|neural trajector|state space|manifold|demixed|\bcca\b|linear discriminant|population vector|tuning curve|\bglm\b|encoding model"),
    ("single_cell_omics", r"single[- ]cell rna|scrna|snrna|single[- ]nucleus|transcriptom|\bclusters?\b|marker genes|patch[- ]seq|spatial transcriptom|merfish|differentially expressed|\bdeg\b|gene ontology|\bgo terms?|rna[- ]seq|volcano"),
    ("western_biochem", r"western blot|immunoblot|\bblot\b|co-?immunoprecip|\bco-?ip\b|pull[- ]?down|elisa|mass spectrometr|proteomic|densitometr"),
    ("human_neuroimaging", r"\bfmri\b|bold (?:signal|response|activity)|\bmri\b|\bmeg\b|\bpet\b|voxel|diffusion tensor|tractograph|brain[- ]wide (?:activation|maps?)|participants|subjects performed|patients"),
    ("computational_model", r"model(?:ed|led)? (?:neurons?|network|simulation)|simulat|network model|computational model|rnn\b|recurrent neural|spiking network|biophysical model|reinforcement learning model|drift[- ]diffusion|fitted model|model fit|model prediction"),
    ("dose_response_pharm", r"dose[- ]response|concentration[- ]response|\bec50\b|\bic50\b|bath[- ]appli|wash[- ]?in|antagonist|agonist|\bttx\b|picrotoxin|\bnbqx\b|\bapv\b|\bcnqx\b|gabazine|bicuculline"),
    ("survival_disease_progression", r"survival|kaplan|disease progression|plaques?|amyloid|\btau\b|α-synuclein|alpha-synuclein|neurodegenerat|neuronal loss|\bsod1\b|huntingtin|lewy"),
    ("structure_rendering", r"cryo-?em structure|crystal structure|structural model|ribbon|alphafold|binding pocket|molecular dynamics"),
    ("cumulative_distribution", r"cumulative (?:distribution|probability|fraction)|\bcdf\b"),
]
FIG_TYPES = [(k, re.compile(v, re.I)) for k, v in FIG_TYPES]

STAT_N = re.compile(r"\bn\s*=\s*\d|\bN\s*=\s*\d|\d+\s+(?:mice|rats|animals|cells|neurons|slices|sessions|flies|fish|monkeys|participants|subjects|brains|units|recordings|hemispheres)\b", re.I)
STAT_ERR = re.compile(r"s\.?e\.?m\.?|\bsem\b|standard error|s\.d\.|\bsd\b|standard deviation|95% ?c\.?i|confidence interval|interquartile|\biqr\b|box ?plot|whiskers|median", re.I)
STAT_TEST = re.compile(r"t-?test|anova|wilcoxon|mann[–-]whitney|kruskal|permutation|bootstrap|mixed[- ]effects?|linear mixed|\blme\b|\bglmm?\b|chi[- ]?squared?|χ2|fisher|kolmogorov|friedman|tukey|bonferroni|holm|šidák|sidak|dunn|dunnett|benjamini|false discovery|\bfdr\b|rank[- ]sum|signed[- ]rank|regression|pearson|spearman|log[- ]rank|statistic", re.I)
STAT_P = re.compile(r"\bp\s*[<=>≤]\s*0?\.\d|\*p|\*{1,4}\s*p|p-?value|n\.s\.|\bns\b|not significant", re.I)
SUBPANEL = re.compile(r"\b[A-Za-z](?:[1-9]|i{1,3}|iv|v)\b(?=[,)\s.:])|\b[A-Za-z][′']")

ACR = re.compile(r"(?<![\w-])([A-Za-z0-9]*[A-Z][A-Za-z0-9]*[A-Z0-9][A-Za-z0-9\-/]*)(?![\w-])")
ROMAN = re.compile(r"^(?:I|II|III|IV|V|VI|VII|VIII|IX|X|XI|XII)$")
PAREN_ACR = re.compile(r"\(([A-Za-z0-9\-/αβγδ]{2,12})(?:[;,)]| or )")


def is_acronym(tok):
    if ROMAN.match(tok):
        return False
    if len(tok) < 2 or len(tok) > 14:
        return False
    caps = sum(c.isupper() for c in tok)
    return caps >= 2 and not tok.isdigit()


def text_of(el):
    if el is None:
        return ""
    parts = []

    def walk(e):
        tag = e.tag if isinstance(e.tag, str) else ""
        if tag.startswith(MML) or tag in ("tex-math",):
            parts.append(" ")
            if e.tail:
                parts.append(e.tail)
            return
        if e.text:
            parts.append(e.text)
        for c in e:
            walk(c)
        if e.tail:
            parts.append(e.tail)

    walk(el)
    # tail of the element itself should not be counted
    if el.tail:
        parts.pop()
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def words(s):
    return len(re.findall(r"[A-Za-z0-9α-ωΑ-Ω][\w\-′'.±/%]*", s))


LETTERS = "abcdefghijklmnopqrstuvwxyz"


def expand(spec):
    """'A–C, E' -> {a,b,c,e}"""
    out = set()
    spec = spec.replace("and", ",").replace("&", ",")
    for part in re.split(r"[,;]", spec):
        part = part.strip().strip("()[]").strip()
        m = re.match(r"^([A-Za-z])\s*[-–—]\s*([A-Za-z])$", part)
        if m:
            a, b = m.group(1).lower(), m.group(2).lower()
            if a <= b and LETTERS.index(b) - LETTERS.index(a) < 20:
                out.update(LETTERS[LETTERS.index(a):LETTERS.index(b) + 1])
            continue
        m = re.match(r"^([A-Za-z])(?:[0-9]{1,2}|i{1,3}|iv|v|vi|[′'])?$", part)
        if m:
            out.add(m.group(1).lower())
    return out


LBL = r"[A-Za-z](?:[0-9]{1,2}|[′'])?"
LBLSPEC = rf"{LBL}(?:\s*(?:[-–—,]|and|&)\s*{LBL})*"
PAREN_PANEL = re.compile(rf"\(({LBLSPEC})\)")
START_PANEL = re.compile(rf"(?:^|[.;:]\s+|\)\s+)({LBLSPEC})[,.:]\s+(?=[A-Z(\[0-9])")


def parse_panels(cap_el, cap_text):
    letters = set()
    method = Counter()
    # 1. bold / italic labels inside caption
    # italic single letters are mostly stats symbols (p, n, t, r), so only bold/small-caps count
    for b in [x for x in cap_el.iter() if x.tag in ("bold", "sc")]:
        t = (b.text or "").strip().rstrip(".,:)").lstrip("(").strip()
        if re.fullmatch(LBLSPEC, t or "-"):
            s = expand(t)
            if s:
                letters |= s
                method["bold"] += 1
    # 2. parenthesised labels, e.g. (A), (B–D)
    for m in PAREN_PANEL.finditer(cap_text):
        spec = m.group(1)
        if spec.lower() in ("a",) and False:
            continue
        s = expand(spec)
        if s:
            letters |= s
            method["paren"] += 1
    # 3. sentence-start labels, e.g. "A, Example trace." (J Neurosci style)
    for m in START_PANEL.finditer(cap_text):
        spec = m.group(1)
        if spec in ("A",) and not re.match(r"A[,:.]", cap_text[m.start(1):m.start(1) + 2]):
            continue
        s = expand(spec)
        if s:
            letters |= s
            method["start"] += 1
    if not letters:
        return 0, "none", ""
    # require contiguity from 'a'; trailing isolated letters are likely noise
    idx = sorted(LETTERS.index(c) for c in letters)
    # walk up from the first label, tolerating a gap of one missing letter
    # (e.g. a panel only mentioned in a range we failed to expand); stop at larger gaps
    n = 0
    last = -1
    for i in idx:
        gap_ok = 1 if LETTERS[i] in "nprt" else 2  # n, p, r, t: often stats symbols, require strict contiguity
        if i - last <= gap_ok:
            last = i
        else:
            break
    n = last + 1
    kept = "".join(c for c in sorted(letters) if LETTERS.index(c) <= last)
    return n, "+".join(sorted(method)), kept


def classify_types(t):
    return [k for k, rx in FIG_TYPES if rx.search(t)]


SUPP_LABEL = re.compile(r"supplement|supplementary|extended data|appendix|fig(?:ure)?\.?\s*s\d|figure s\d|\bs\d+\b|source data|video|movie", re.I)


def fig_number(label):
    m = re.search(r"(\d+)", label or "")
    return int(m.group(1)) if m else None


def supp_from_text(text):
    found = {}
    pats = {
        "S": r"Fig(?:ure)?s?\.?\s*S(\d+)",
        "PLoS": r"\bS(\d+)\s+Fig\b",
        "Supp": r"Supplementa(?:ry|l)\s+Fig(?:ure)?s?\.?\s*S?(\d+)",
        "ED": r"Extended\s+Data\s+Fig(?:ure)?s?\.?\s*(\d+)",
        "eLife": r"Figure\s+\d+\s*[—–-]\s*figure\s+supplement\s+\d+",
    }
    for k, p in pats.items():
        if k == "eLife":
            found[k] = len(set(re.findall(r"Figure\s+(\d+)\s*[—–-]\s*figure\s+supplement\s+(\d+)", text)))
            continue
        nums = [int(x) for x in re.findall(p, text)]
        # ranges like "Figures S1–S10" / "Extended Data Figs. 2–5"
        for a, b in re.findall(p.replace(r"(\d+)", r"(\d+)\s*[–-]\s*S?(\d+)"), text):
            nums += [int(a), int(b)]
        found[k] = max([n for n in nums if n < 40] or [0])
    return found


REPOS = {
    "DANDI": r"dandi", "figshare": r"figshare", "Zenodo": r"zenodo", "GitHub": r"github",
    "Dryad": r"dryad", "OSF": r"\bosf\b|osf\.io", "CRCNS": r"crcns", "GEO": r"\bgeo\b|gse\d+",
    "Mendeley": r"mendeley data", "OpenNeuro": r"openneuro", "BIL": r"brain image library",
    "NeuroMorpho": r"neuromorpho", "DABI/other": r"\bdabi\b|ebrains|g-node|gin\.g-node",
}
ON_REQUEST = re.compile(r"(?:upon|on) (?:reasonable )?request|from the (?:corresponding|lead) (?:author|contact)", re.I)


def parse_file(path, meta):
    raw = open(path, encoding="utf-8", errors="replace").read()
    raw = re.sub(r"<!DOCTYPE[^>]*(?:\[[^\]]*\])?>", "", raw, count=1)
    raw = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)\w+;", " ", raw)
    root = ET.fromstring(raw)
    parent = {c: p for p in root.iter() for c in p}
    # strip namespaces for simpler tags except mml
    for el in root.iter():
        if isinstance(el.tag, str) and el.tag.startswith("{") and not el.tag.startswith(MML):
            el.tag = el.tag.split("}", 1)[1]

    art_type = root.get("article-type", "")
    title = text_of(root.find(".//article-meta//article-title")) or meta.get("title", "")
    doi_el = root.find(".//article-meta/article-id[@pub-id-type='doi']")
    doi = (doi_el.text or "").strip() if doi_el is not None else meta.get("doi", "")
    jt = text_of(root.find(".//journal-meta//journal-title")) or meta["journal"]
    is_author_ms = bool(root.find(".//journal-id[@journal-id-type='pmc-domain']") is not None and
                        "nihpa" in (root.findtext(".//journal-id[@journal-id-type='pmc-domain']") or ""))
    lic = root.find(".//permissions/license")
    license_type = (lic.get("license-type") or lic.get(XLINK + "href") or "") if lic is not None else ""

    body = root.find(".//body")
    back = root.find(".//back")
    abstract = root.find(".//article-meta/abstract")

    # ---- figures (anywhere)
    figs = []
    for f in root.iter("fig"):
        label = text_of(f.find("label"))
        cap = f.find("caption")
        cap_text = text_of(cap) if cap is not None else ""
        anc = []
        a = parent.get(f)
        while a is not None:
            anc.append(a); a = parent.get(a)
        in_supp = any(a.tag in ("supplementary-material", "app") for a in anc)
        pf = parent.get(f)
        child = f.get("specific-use") == "child-fig" or (pf is not None and pf.tag == "fig-group" and list(pf).index(f) > 0)
        is_supp = in_supp or child or bool(SUPP_LABEL.search(label)) or (not label and bool(SUPP_LABEL.search(cap_text[:60])))
        has_graphic = f.find(".//graphic") is not None
        figs.append(dict(label=label, cap=cap, cap_text=cap_text, supp=is_supp, graphic=has_graphic, id=f.get("id")))

    main = [f for f in figs if not f["supp"] and f["label"] and re.search(r"fig", f["label"], re.I)]
    unl = [f for f in figs if not f["supp"] and not f["label"]]
    # main fig count = distinct numbers
    nums = {fig_number(f["label"]) for f in main if fig_number(f["label"]) is not None}
    n_main = len(nums) if nums else (len(main) or None)
    supp_figs_xml = [f for f in figs if f["supp"] and not re.search(r"video|movie|source data", f["label"], re.I)]

    # ---- body text, sections
    def sec_is_methods(sec):
        st = (sec.get("sec-type") or "").lower()
        t = (sec.findtext("title") or "").lower()
        return ("method" in st or "materials" in st or re.search(r"method|materials|experimental procedures|star\b|resource availability", t) is not None)

    body_words = methods_words = 0
    methods_text = []
    main_text_parts = []
    if body is not None:
        b2 = copy.deepcopy(body)
        p2 = {c: p for p in b2.iter() for c in p}
        for tag in ("fig-group", "fig", "table-wrap", "supplementary-material"):
            for e in list(b2.iter(tag)):
                if e in p2 and e in list(p2[e]):
                    p2[e].remove(e)
        for sec in b2.findall("sec"):
            t = text_of(sec)
            w = words(t)
            body_words += w
            if sec_is_methods(sec):
                methods_words += w
                methods_text.append(t)
            else:
                main_text_parts.append(t)
        # loose paragraphs directly in body (letters / short formats)
        for p in b2.findall("p"):
            t = text_of(p)
            body_words += words(t)
            main_text_parts.append(t)
    # methods sometimes in back (Nature "Methods" online section is in body; some in back/sec)
    if back is not None:
        for sec in back.findall(".//sec"):
            if sec_is_methods(sec) and parent.get(sec) is back:
                t = text_of(sec)
                methods_words += words(t)
                body_words += words(t)
                methods_text.append(t)
    main_text = " ".join(main_text_parts)
    abstract_text = text_of(abstract)
    full_text = text_of(root)

    # ---- abbreviations
    all_text_for_abbr = abstract_text + " " + main_text + " " + " ".join(methods_text) + " " + " ".join(f["cap_text"] for f in figs)
    defined = {}
    for m in PAREN_ACR.finditer(all_text_for_abbr):
        tok = m.group(1)
        if is_acronym(tok) and not re.fullmatch(r"[A-Z]\d?", tok):
            defined.setdefault(tok, m.start())
    glossary = root.findall(".//glossary//def-item")
    for g in glossary:
        tok = text_of(g.find("term"))
        if tok:
            defined.setdefault(tok, -1)
    tokens = [t for t in ACR.findall(abstract_text + " " + main_text) if is_acronym(t)]
    tok_counts = Counter(tokens)
    acr_used = {t for t, c in tok_counts.items() if c >= 2}
    mt_words = words(abstract_text + " " + main_text) or 1

    # ---- references
    n_refs = len(root.findall(".//ref-list/ref"))

    # ---- supp counts
    supp_mat = root.findall(".//supplementary-material")
    supp_labels = " ".join(text_of(s.find("label")) + " " + text_of(s.find("caption")) for s in supp_mat)
    st = supp_from_text(full_text + " " + supp_labels)
    supp_text_max = max(st["S"], st["Supp"], st["ED"], st["eLife"], st["PLoS"])
    n_supp = max(len(supp_figs_xml), supp_text_max)
    supp_source = "xml_fig" if len(supp_figs_xml) >= supp_text_max and supp_figs_xml else ("text_refs" if supp_text_max else "")
    has_source_data = bool(re.search(r"source data", supp_labels + " " + " ".join(f["label"] for f in figs), re.I))
    das_el = None
    for sec in root.iter("sec"):
        if re.search(r"data (?:and code )?availab|availability of data|code availab|resource availab|data sharing", (sec.findtext("title") or ""), re.I) or "data-availability" in (sec.get("sec-type") or ""):
            das_el = sec
            break
    if das_el is None:
        for n in [x for x in root.iter() if x.tag in ("notes", "fn")]:
            if re.search(r"data availab|data-availability", (n.get("notes-type") or "") + (n.findtext("title") or "") + (n.get("fn-type") or ""), re.I):
                das_el = n
                break
    das = text_of(das_el) if das_el is not None else ""
    repos = [k for k, p in REPOS.items() if re.search(p, das, re.I)]
    on_request = bool(ON_REQUEST.search(das))
    key_resources = bool(re.search(r"key resources table", full_text, re.I))

    # ---- figure-level analysis (main figures only)
    fig_records = []
    total_panels = 0
    parse_fail = 0
    types_counter = Counter()
    cap_words = []
    undefined_rates = []
    for f in main:
        n_p, method, letters = parse_panels(f["cap"], f["cap_text"]) if f["cap"] is not None else (0, "none", "")
        if n_p == 0:
            parse_fail += 1
        total_panels += max(n_p, 1)  # unlabelled figure = 1 panel (single image or unlabelled grid)
        cw = words(f["cap_text"])
        cap_words.append(cw)
        types = classify_types(f["cap_text"])
        types_counter.update(types)
        cap_acr = {t for t in ACR.findall(f["cap_text"]) if is_acronym(t)}
        cap_defined = {m.group(1) for m in PAREN_ACR.finditer(f["cap_text"])}
        undefined_in_cap = cap_acr - cap_defined
        never_defined = {a for a in cap_acr if a not in defined}
        if cap_acr:
            undefined_rates.append(len(undefined_in_cap) / len(cap_acr))
        refs_methods = bool(re.search(r"see (?:the )?(?:star )?methods|see materials|described in methods|\(methods\)|methods section", f["cap_text"], re.I))
        refs_supp = bool(re.search(r"figure s\d|fig\. ?s\d|supplementary|extended data|figure supplement", f["cap_text"], re.I))
        fig_records.append(dict(
            paper=meta["fid"], journal=meta["journal"], label=f["label"], n_panels=n_p, n_panels_eff=max(n_p, 1), panel_method=method,
            letters=letters, caption_words=cw, types=types,
            has_n=bool(STAT_N.search(f["cap_text"])), has_err=bool(STAT_ERR.search(f["cap_text"])),
            has_test=bool(STAT_TEST.search(f["cap_text"])), has_p=bool(STAT_P.search(f["cap_text"])),
            subpanels=len(SUBPANEL.findall(f["cap_text"])),
            cap_acronyms=len(cap_acr), cap_acr_undef_in_cap=len(undefined_in_cap),
            cap_acr_never_defined=sorted(never_defined)[:30],
            refs_methods=refs_methods, refs_supp=refs_supp, graphic=f["graphic"],
        ))

    paper_types = sorted(types_counter, key=lambda k: -types_counter[k])
    n_def = len(defined)
    acr_density = 1000 * sum(tok_counts[t] for t in acr_used) / mt_words
    panels_per_fig = total_panels / n_main if n_main else 0
    undef_rate = sum(undefined_rates) / len(undefined_rates) if undefined_rates else 0

    # heuristic difficulty (estimated, documented in REPORT)
    score = 1
    notes = []
    if acr_density > 40:
        score += 1; notes.append(f"acronym density {acr_density:.0f}/1000w")
    if panels_per_fig >= 7:
        score += 1; notes.append(f"{panels_per_fig:.1f} panels/fig")
    if n_main and n_supp >= 1.5 * n_main:
        score += 1; notes.append(f"supp:main figs {n_supp}:{n_main}")
    if undef_rate > 0.6:
        score += 1; notes.append(f"{undef_rate:.0%} caption acronyms undefined in caption")
    if n_main is None or n_main == 0:
        score = None
        notes = ["no main figures parsed"]

    row = dict(
        id=meta["fid"], doi=doi, title=title[:300], journal=meta["journal"], year=meta["year"],
        area="neurobiology", open_access="yes", word_count=body_words or "",
        n_main_figs=n_main if n_main is not None else "", n_panels_main=total_panels if main else "",
        n_supp_figs=n_supp if (n_supp or supp_figs_xml or supp_mat) else "",
        caption_words_avg=round(sum(cap_words) / len(cap_words), 1) if cap_words else "",
        n_abbreviations=n_def, figure_types=";".join(paper_types),
        difficulty_1to5=min(score, 5) if score else "",
        difficulty_notes=("heuristic: " + "; ".join(notes)) if notes else "heuristic: no flags",
    )
    ext = dict(
        id=meta["fid"], article_type=art_type, journal_xml=jt, author_manuscript=is_author_ms, license=license_type[:60],
        methods_words=methods_words, main_text_words=words(main_text), abstract_words=words(abstract_text),
        n_refs=n_refs, n_figs_xml_total=len(figs), n_main_fig_elements=len(main), n_unlabelled_figs=len(unl),
        n_supp_fig_elements=len(supp_figs_xml), supp_source=supp_source,
        supp_refs_S=st["S"], supp_refs_Supp=st["Supp"], supp_refs_ED=st["ED"], supp_refs_eLife=st["eLife"], supp_refs_PLoS=st["PLoS"],
        n_supp_material_files=len(supp_mat), has_source_data=has_source_data,
        das_present=bool(das), das_repos=";".join(repos), das_on_request=on_request, key_resources_table=key_resources,
        acronyms_used_2plus=len(acr_used), acronym_tokens_per_1000w=round(acr_density, 1),
        caption_acr_undef_rate=round(undef_rate, 3), panel_parse_failures=parse_fail,
        figs_with_graphic=sum(f["graphic"] for f in main),
    )
    return row, ext, fig_records


# manual exclusions: off-topic hits of the title/abstract neuro filter (checked by title)
EXCLUDE = {"PPR73089"}  # VIDHOP viral host prediction ("neural network" match)


def main():
    cands = {c["fid"]: c for c in json.load(open(CANDS))}
    rows, exts, figs = [], [], []
    seen_doi = set()
    for path in sorted(glob.glob(os.path.join(XML, "*.xml"))):
        fid = os.path.basename(path)[:-4]
        meta = cands.get(fid)
        if not meta:
            continue
        try:
            row, ext, fr = parse_file(path, meta)
        except Exception as e:
            print("parse error", fid, e)
            continue
        # keep research articles / preprints only
        if ext["article_type"] not in ("research-article", "preprint", "article", "brief-report", "rapid-communication", "report", ""):
            print("skip type", fid, ext["article_type"])
            continue
        if not row["n_main_figs"]:
            print("skip nofig", fid, meta["journal"])
            continue
        if fid in EXCLUDE:
            print("skip off-topic", fid)
            continue
        d = (row["doi"] or "").lower()
        if d and d in seen_doi:
            continue
        seen_doi.add(d)
        rows.append(row); exts.append(ext); figs.extend(fr)
    cols = ["id", "doi", "title", "journal", "year", "area", "open_access", "word_count", "n_main_figs",
            "n_panels_main", "n_supp_figs", "caption_words_avg", "n_abbreviations", "figure_types",
            "difficulty_1to5", "difficulty_notes"]
    with open(os.path.join(HERE, "papers.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader(); w.writerows(rows)
    with open(os.path.join(HERE, "papers_extended.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(exts[0].keys()))
        w.writeheader(); w.writerows(exts)
    with open(os.path.join(HERE, "raw", "figures.jsonl"), "w", encoding="utf-8") as fh:
        for r in figs:
            fh.write(json.dumps(r) + "\n")
    print("papers", len(rows), "figures", len(figs))


if __name__ == "__main__":
    main()
