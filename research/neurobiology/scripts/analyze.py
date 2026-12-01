"""Aggregate statistics for REPORT.md. Run: python -I scripts/analyze.py > raw/summary.txt"""
import sys as _sys
_sys.stdout.reconfigure(encoding="utf-8")
import csv
import json
import os
import statistics as st
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = list(csv.DictReader(open(os.path.join(HERE, "papers.csv"), encoding="utf-8")))
E = {r["id"]: r for r in csv.DictReader(open(os.path.join(HERE, "papers_extended.csv"), encoding="utf-8"))}
F = [json.loads(l) for l in open(os.path.join(HERE, "raw", "figures.jsonl"), encoding="utf-8")]
H = json.load(open(os.path.join(HERE, "raw", "search", "hit_counts.json")))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def desc(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return "n=0"
    q = st.quantiles(vals, n=4) if len(vals) > 1 else [vals[0]] * 3
    return f"n={len(vals)} median={st.median(vals):.1f} IQR={q[0]:.1f}-{q[2]:.1f} min={min(vals):.0f} max={max(vals):.0f} mean={st.mean(vals):.1f}"


print("=== corpus ===")
print("papers", len(P), "main figures", len(F))
jc = Counter(p["journal"] for p in P)
print("by journal", dict(jc))
print("by year", dict(sorted(Counter(p["year"] for p in P).items())))
print("author manuscripts", sum(E[p["id"]]["author_manuscript"] == "True" for p in P))

print("\n=== OA share from search hit counts (2018-2026, neuro filter where noted) ===")
agg = defaultdict(lambda: [0, 0, None])
for h in H:
    a = agg[h["journal"]]
    a[0] += h["hits_all"]; a[1] += h["hits_oa"]; a[2] = h["neuro_filter"]
for j, (al, oa, nf) in agg.items():
    print(f"{j:14s} all={al:6d} oa={oa:6d} share={oa / al if al else 0:.0%} neuro_filter={nf}")

print("\n=== anatomy (overall) ===")
for col in ["word_count", "n_main_figs", "n_panels_main", "n_supp_figs", "caption_words_avg", "n_abbreviations"]:
    print(col, desc([num(p[col]) for p in P]))
for col in ["methods_words", "main_text_words", "n_refs", "acronyms_used_2plus", "acronym_tokens_per_1000w", "caption_acr_undef_rate", "n_supp_material_files"]:
    print(col, desc([num(E[p["id"]][col]) for p in P]))
ppf = [num(p["n_panels_main"]) / num(p["n_main_figs"]) for p in P if num(p["n_panels_main"]) and num(p["n_main_figs"])]
print("panels per main fig (paper mean)", desc(ppf))
print("total panels per paper", desc([num(p["n_panels_main"]) for p in P]))
mw = [num(E[p["id"]]["methods_words"]) / num(p["word_count"]) for p in P if num(p["word_count"]) and num(E[p["id"]]["methods_words"]) is not None]
print("methods share of body words", desc([m * 100 for m in mw]))

print("\n=== anatomy by journal (medians) ===")
print(f"{'journal':14s} n  words methods mainfig panels/paper panels/fig supp capw abbr acr/1000w undefcap")
for j in jc:
    ps = [p for p in P if p["journal"] == j]
    def med(col, src="p"):
        vals = [num((p if src == "p" else E[p["id"]])[col]) for p in ps]
        vals = [v for v in vals if v is not None]
        return st.median(vals) if vals else float("nan")
    pp = [num(p["n_panels_main"]) / num(p["n_main_figs"]) for p in ps if num(p["n_panels_main"]) and num(p["n_main_figs"])]
    print(f"{j:14s} {len(ps):2d} {med('word_count'):6.0f} {med('methods_words','e'):6.0f} {med('n_main_figs'):4.0f} {med('n_panels_main'):6.0f} {st.median(pp) if pp else 0:6.1f} {med('n_supp_figs'):4.0f} {med('caption_words_avg'):5.0f} {med('n_abbreviations'):4.0f} {med('acronym_tokens_per_1000w','e'):6.1f} {med('caption_acr_undef_rate','e'):5.2f}")

print("\n=== figures ===")
print("panels per figure (unlabelled=1)", desc([f["n_panels_eff"] for f in F]))
print("panels per figure (labelled only)", desc([f["n_panels"] for f in F if f["n_panels"]]))
print("panel count histogram", sorted(Counter(f["n_panels_eff"] for f in F).items()))
print("caption words per figure", desc([f["caption_words"] for f in F]))
print("panel parse failure (0 labels found)", sum(f["n_panels"] == 0 for f in F), "of", len(F))
pf_j = defaultdict(lambda: [0, 0])
for f in F:
    pf_j[f["journal"]][0] += f["n_panels"] == 0; pf_j[f["journal"]][1] += 1
print("parse failures by journal", {j: f"{a}/{b}" for j, (a, b) in pf_j.items()})
print("panel label method", Counter(f["panel_method"] for f in F).most_common())
big = sum(f["n_panels"] >= 10 for f in F)
print("figures with >=10 panels", big, f"{big / len(F):.0%}")
print("figures with sub-panel notation (A1, Ai, A')", sum(f["subpanels"] > 0 for f in F), f"{sum(f['subpanels'] > 0 for f in F) / len(F):.0%}")
print("figure has graphic", sum(f["graphic"] for f in F))
for k in ["has_n", "has_err", "has_test", "has_p", "refs_methods", "refs_supp"]:
    c = sum(f[k] for f in F)
    print(f"{k}: {c}/{len(F)} = {c / len(F):.0%}")
print("caption states n AND error AND test", sum(f["has_n"] and f["has_err"] and f["has_test"] for f in F) / len(F))
stats_j = defaultdict(lambda: Counter())
for f in F:
    s = stats_j[f["journal"]]; s["n"] += 1
    for k in ["has_n", "has_err", "has_test", "has_p", "refs_supp"]:
        s[k] += f[k]
print("stats reporting by journal:")
for j, s in stats_j.items():
    print(f"  {j:14s} " + " ".join(f"{k}={s[k] / s['n']:.0%}" for k in ["has_n", "has_err", "has_test", "has_p", "refs_supp"]))
print("caption acronyms per figure", desc([f["cap_acronyms"] for f in F]))
nd = Counter()
for f in F:
    nd.update(f["cap_acr_never_defined"])
print("figures with >=1 caption acronym never defined anywhere in paper", sum(bool(f["cap_acr_never_defined"]) for f in F) / len(F))
print("most common never-defined caption acronyms", nd.most_common(40))

print("\n=== figure types (share of main figures / share of papers) ===")
tc = Counter(t for f in F for t in f["types"])
papers_with = defaultdict(set)
for f in F:
    for t in f["types"]:
        papers_with[t].add(f["paper"])
for t, c in tc.most_common():
    print(f"{t:30s} figs={c:4d} ({c / len(F):.0%}) papers={len(papers_with[t]):3d} ({len(papers_with[t]) / len(P):.0%})")
print("types per figure", desc([len(f["types"]) for f in F]))
neuro_core = ["patch_clamp_ephys", "extracellular_units", "raster_psth", "lfp_oscillation", "calcium_imaging", "optogenetics", "chemogenetics", "behaviour", "tracing_anatomy"]
print("figures combining >=3 neuro-specific modalities", sum(len(set(f["types"]) & set(neuro_core)) >= 3 for f in F) / len(F))
pair = Counter()
for f in F:
    ts = sorted(set(f["types"]) & set(neuro_core))
    for i in range(len(ts)):
        for k in range(i + 1, len(ts)):
            pair[(ts[i], ts[k])] += 1
print("top co-occurring neuro modalities in same figure", pair.most_common(12))

print("\n=== supplementary / source data / availability ===")
print("supp source", Counter(E[p["id"]]["supp_source"] for p in P))
print("has source data files", sum(E[p["id"]]["has_source_data"] == "True" for p in P))
print("DAS present", sum(E[p["id"]]["das_present"] == "True" for p in P))
print("DAS 'on request'", sum(E[p["id"]]["das_on_request"] == "True" for p in P))
rp = Counter(r for p in P for r in E[p["id"]]["das_repos"].split(";") if r)
print("repos named in DAS", rp.most_common())
print("papers with >=1 repo in DAS", sum(bool(E[p["id"]]["das_repos"]) for p in P))
print("key resources table", sum(E[p["id"]]["key_resources_table"] == "True" for p in P))
sd_j = defaultdict(Counter)
for p in P:
    e = E[p["id"]]; s = sd_j[p["journal"]]; s["n"] += 1
    s["src"] += e["has_source_data"] == "True"; s["repo"] += bool(e["das_repos"]); s["req"] += e["das_on_request"] == "True"
    s["supp_ge_main"] += (num(p["n_supp_figs"]) or 0) >= (num(p["n_main_figs"]) or 99)
for j, s in sd_j.items():
    print(f"  {j:14s} n={s['n']} source_data={s['src']} repo={s['repo']} on_request={s['req']} supp>=main={s['supp_ge_main']}")
r = [num(p["n_supp_figs"]) / num(p["n_main_figs"]) for p in P if num(p["n_supp_figs"]) is not None and num(p["n_main_figs"])]
print("supp/main ratio", desc(r))

print("\n=== heuristic difficulty ===")
print(Counter(p["difficulty_1to5"] for p in P))
