"""Caption-keyword frequency pass for the figure taxonomy.

Usage:
    python -I classify_captions.py <taxonomy.json> <captions.jsonl> <out_dir> [extra_captions.jsonl ...]

Outputs in <out_dir>:
    frequency.csv        per type: % main figures, % panel segments, % papers (overall and by area)
    examples.jsonl       per type: candidate example figures (DOI + label + matched cues), best first
    segments_sample.txt  random sample of segment->type assignments for manual precision checks

Method: each caption is split into panel segments at panel markers "(A)", "(A,B)", "A,", "a," and so on.
Every segment is matched against every type's caption_cues regexes. A figure "contains" a type if any
segment hits. This is a recall-oriented keyword heuristic, so treat the result as an estimate.
"""
import collections
import csv
import json
import random
import re
import sys

PANEL_SPLIT = [
    re.compile(r"(?:^|(?<=[.;:]\s)|(?<=\s))\(([A-Z])(?:\s?[-–,]\s?[A-Z])*\)\s"),   # (A) (A-C) (A,B)
    re.compile(r"(?:^|(?<=[.;]\s))([a-z])(?:\s?[-–]\s?[a-z])?[,.]\s"),            # a, ... / a-c, ...
    re.compile(r"(?:^|(?<=[.;]\s))([A-Z])(?:\s?[-–]\s?[A-Z])?[,.]\s(?=[A-Z(])"),    # A. Western ...
]


def segments(caption):
    best = [caption]
    for rx in PANEL_SPLIT:
        idx = [m.start() for m in rx.finditer(caption)]
        if len(idx) >= 2:
            parts = [caption[: idx[0]]] + [caption[a:b] for a, b in zip(idx, idx[1:] + [len(caption)])]
            parts = [p for p in parts if len(p.strip()) > 3]
            if len(parts) > len(best):
                best = parts
    return best


def main(tax_path, caps_path, out, *extra):
    tax = json.load(open(tax_path, encoding="utf-8"))
    types = [n for n in tax["nodes"] if n["parent"] is not None and n["caption_cues"]]
    rx = {t["id"]: [re.compile(c, re.I) for c in t["caption_cues"]] for t in types}

    caps = [json.loads(l) for p in (caps_path, *extra) for l in open(p, encoding="utf-8")]
    seen = set()
    uniq = []
    for c in caps:
        k = (c["pmcid"], c["label"], c["caption"][:80])
        if k not in seen:
            seen.add(k)
            uniq.append(c)
    caps = uniq
    main_caps = [c for c in caps if not c["supp"]]

    fig_hits = collections.Counter()
    seg_hits = collections.Counter()
    paper_hits = collections.defaultdict(set)
    area_fig = collections.defaultdict(collections.Counter)
    area_nfig = collections.Counter()
    examples = collections.defaultdict(list)
    sample = []
    n_seg = 0
    papers = set()
    area_papers = collections.defaultdict(set)
    area_paper_hits = collections.defaultdict(lambda: collections.defaultdict(set))
    for c in main_caps:
        papers.add(c["pmcid"])
        area_papers[c["area"]].add(c["pmcid"])
        area_nfig[c["area"]] += 1
        segs = segments(c["caption"])
        n_seg += len(segs)
        found = {}
        for s in segs:
            s_found = []
            for tid, rs in rx.items():
                m = [r.pattern for r in rs if r.search(s)]
                if m:
                    seg_hits[tid] += 1
                    s_found.append(tid)
                    found.setdefault(tid, set()).update(m)
            if random.random() < 0.02:
                sample.append((s[:220], s_found))
        for tid, cues in found.items():
            fig_hits[tid] += 1
            area_fig[c["area"]][tid] += 1
            paper_hits[tid].add(c["pmcid"])
            area_paper_hits[c["area"]][tid].add(c["pmcid"])
            examples[tid].append({"doi": c.get("doi"), "pmcid": c["pmcid"], "label": c["label"],
                                  "journal": c.get("journal"), "year": c.get("year"), "n_cues": len(cues),
                                  "cues": sorted(cues), "fig_title": (c.get("title") or "")[:160],
                                  "paper_title": (c.get("paper_title") or "")[:160]})

    nf, npap = len(main_caps), len(papers)
    rows = []
    for t in types:
        tid = t["id"]
        row = {"id": tid, "name": t["name"], "parent": t["parent"], "has_guide": bool(t["guide"]),
               "pct_main_figs": round(100 * fig_hits[tid] / nf, 1),
               "pct_segments": round(100 * seg_hits[tid] / n_seg, 1),
               "pct_papers": round(100 * len(paper_hits[tid]) / npap, 1)}
        for a in sorted(area_nfig):
            row[f"pct_papers_{a}"] = round(100 * len(area_paper_hits[a][tid]) / max(1, len(area_papers[a])), 1)
        rows.append(row)
    rows.sort(key=lambda r: -r["pct_main_figs"])
    with open(f"{out}/frequency.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(f"{out}/examples.jsonl", "w", encoding="utf-8") as f:
        for tid, ex in examples.items():
            ex.sort(key=lambda e: -e["n_cues"])
            f.write(json.dumps({"id": tid, "examples": ex[:15]}) + "\n")
    with open(f"{out}/segments_sample.txt", "w", encoding="utf-8") as f:
        for s, found in sample:
            f.write(f"{found}\t{s}\n")
    print(f"captions(all)={len(caps)} main_figs={nf} supp_figs={len(caps)-nf} papers={npap} segments={n_seg}")
    print({a: (len(area_papers[a]), area_nfig[a]) for a in area_nfig})
    for r in rows:
        print(f"{r['pct_main_figs']:5.1f}% figs {r['pct_segments']:5.1f}% segs {r['pct_papers']:5.1f}% papers  {r['id']}")


if __name__ == "__main__":
    main(*sys.argv[1:])
