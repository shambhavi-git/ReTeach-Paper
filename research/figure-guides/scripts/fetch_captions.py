"""Fetch open-access biology papers from Europe PMC and extract figure captions.

Usage (run from anywhere, with -I):
    python -I fetch_captions.py <out_dir>

Writes:
    <out_dir>/xml/<PMCID>.xml        raw JATS full text (untrusted data)
    <out_dir>/papers.jsonl           one line per paper (metadata)
    <out_dir>/captions.jsonl         one line per figure (main + supplementary)

Sampling design: for each area (neurobiology, biotech, bioinformatics) we query a
fixed list of journals x topic terms, restricted to open-access, full-text-available
research articles from 2018-2026, and take the first N hits per query (Europe PMC
relevance order). This is a convenience sample, not a random sample: frequencies
are estimates of what a ReTeach Paper user will meet, not population statistics.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
UA = {"User-Agent": "research-script/0.1 (caption survey)"}
PER_QUERY = 8

AREAS = {
    "neurobiology": {
        "journals": ["Neuron", "J Neurosci", "eLife", "Nat Commun", "Cell Rep", "PLoS Biol", "Curr Biol"],
        "topic": '(neuron* OR neural OR hippocamp* OR cortex OR synap* OR "spinal cord" OR dopamine)',
    },
    "biotech": {
        "journals": ["Nat Commun", "Nucleic Acids Res", "Cell Rep", "eLife", "Mol Cell", "Nat Biotechnol", "EMBO J"],
        "topic": '(CRISPR OR "protein engineering" OR "CAR T" OR "gene editing" OR signaling OR "cell cycle" OR autophagy OR ubiquitin)',
    },
    "bioinformatics": {
        "journals": ["Genome Biol", "Nucleic Acids Res", "Bioinformatics", "PLoS Comput Biol", "Nat Commun", "Genome Res", "BMC Bioinformatics"],
        "topic": '("single-cell" OR "RNA-seq" OR genomic* OR "deep learning" OR phylogen* OR "spatial transcriptomics" OR GWAS)',
    },
}


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                print("  FAIL", url[:120], e, file=sys.stderr)
                return None
            time.sleep(2 + 2 * i)


def search(query, n):
    params = {"query": query, "format": "json", "pageSize": str(n), "resultType": "core"}
    raw = get(BASE + "search?" + urllib.parse.urlencode(params))
    if not raw:
        return []
    return json.loads(raw).get("resultList", {}).get("result", [])


def text_of(el):
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip() if el is not None else ""


def extract_figs(xml_bytes):
    root = ET.fromstring(xml_bytes)
    figs = []
    # main figures live in <body>; supplementary in <back>/<floats-group>/<sec sec-type=supplementary>
    body = root.find(".//body")
    body_ids = set()
    if body is not None:
        for f in body.iter("fig"):
            body_ids.add(id(f))
    for f in root.iter("fig"):
        label = text_of(f.find("label"))
        cap = f.find("caption")
        title = text_of(cap.find("title")) if cap is not None else ""
        caption = text_of(cap)
        is_supp = bool(re.search(r"supp|extended|figure s\d|fig\. ?s\d|appendix|source data", label, re.I)) or bool(
            re.match(r"^(s\d|figure s)", label, re.I))
        figs.append({"label": label, "title": title, "caption": caption, "supp": is_supp,
                     "in_body": id(f) in body_ids})
    # supplementary-material captions (often "Figure S1. ..." inside a single block) count separately
    supp_blocks = []
    for s in root.iter("supplementary-material"):
        supp_blocks.append(text_of(s.find("caption")) or text_of(s))
    return figs, supp_blocks


def download(out, pmcid):
    path = os.path.join(out, "xml", pmcid + ".xml")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    xml = get(f"{BASE}{pmcid}/fullTextXML")
    time.sleep(0.3)
    if xml:
        open(path, "wb").write(xml)


def main(out):
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(os.path.join(out, "xml"), exist_ok=True)
    seen = set()
    # phase 1: searches (sequential, polite)
    plan = []
    for area, spec in AREAS.items():
        for j in spec["journals"]:
            q = (f'JOURNAL:"{j}" AND {spec["topic"]} AND OPEN_ACCESS:y AND HAS_FT:y '
                 f'AND PUB_YEAR:[2018 TO 2026] AND PUB_TYPE:"research-article"')
            hits = [h for h in search(q, PER_QUERY + 4) if h.get("pmcid")]
            time.sleep(0.5)
            plan.append((area, j, hits))
            print(f"search {area} {j}: {len(hits)} hits", flush=True)
    # phase 2: downloads (4 workers)
    ids = sorted({h["pmcid"] for _, _, hs in plan for h in hs})
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, _ in enumerate(ex.map(lambda p: download(out, p), ids)):
            if i % 20 == 0:
                print(f"downloaded {i}/{len(ids)}", flush=True)
    papers_f = open(os.path.join(out, "papers.jsonl"), "w", encoding="utf-8")
    caps_f = open(os.path.join(out, "captions.jsonl"), "w", encoding="utf-8")
    for area, j, hits in plan:
        if True:
            taken = 0
            for h in hits:
                pmcid = h.get("pmcid")
                if not pmcid or pmcid in seen:
                    continue
                path = os.path.join(out, "xml", pmcid + ".xml")
                if not os.path.exists(path):
                    continue
                xml = open(path, "rb").read()
                try:
                    figs, supp_blocks = extract_figs(xml)
                except ET.ParseError:
                    continue
                if not figs:
                    continue
                seen.add(pmcid)
                taken += 1
                papers_f.write(json.dumps({
                    "pmcid": pmcid, "doi": h.get("doi"), "title": h.get("title"),
                    "journal": h.get("journalInfo", {}).get("journal", {}).get("medlineAbbreviation")
                    or h.get("journalTitle"),
                    "year": h.get("pubYear"), "area": area, "n_figs": len(figs),
                    "n_supp_blocks": len(supp_blocks)}) + "\n")
                for f in figs:
                    caps_f.write(json.dumps({"pmcid": pmcid, "doi": h.get("doi"), "area": area,
                                             "journal": h.get("journalTitle"), "year": h.get("pubYear"),
                                             "paper_title": h.get("title"),
                                             **f}) + "\n")
                if taken >= PER_QUERY:
                    break
            print(f"{area:15s} {j:20s} took {taken}", flush=True)
    papers_f.close()
    caps_f.close()
    print("papers:", len(seen))


def from_dir(xml_dir, area, out_path):
    """Extract captions from an existing directory of JATS XML (e.g. another agent's corpus)."""
    n = 0
    with open(out_path, "w", encoding="utf-8") as out:
        for fn in sorted(os.listdir(xml_dir)):
            if not fn.endswith(".xml"):
                continue
            raw = open(os.path.join(xml_dir, fn), "rb").read()
            try:
                root = ET.fromstring(raw)
                figs, _ = extract_figs(raw)
            except ET.ParseError:
                continue
            doi = root.find(".//article-meta/article-id[@pub-id-type='doi']")
            jt = root.find(".//journal-meta//journal-title")
            yr = root.find(".//article-meta/pub-date/year")
            title = root.find(".//article-meta//article-title")
            pmcid = fn[:-4]
            for f in figs:
                out.write(json.dumps({"pmcid": pmcid, "doi": text_of(doi) or None, "area": area,
                                      "journal": text_of(jt), "year": text_of(yr),
                                      "paper_title": text_of(title), **f}) + "\n")
            n += 1
    print("papers:", n)


if __name__ == "__main__":
    if sys.argv[1] == "--from-dir":
        from_dir(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main(sys.argv[1])
