"""Aggregate corpus statistics from papers_raw.json and figures.csv -> analysis.json + printed tables.
Run: python -I scripts/06_analyze.py <dir containing papers_raw.json, figures.csv>
"""
import csv, json, statistics as st, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
d = Path(sys.argv[1])
P = json.loads((d / "papers_raw.json").read_text(encoding="utf-8"))
keep = {p["ftid"] for p in P}
F = [f for f in csv.DictReader(open(d / "figures.csv", encoding="utf-8")) if f["ftid"] in keep]
M = [f for f in F if f["kind"] == "main"]
out = {}


def q(vals):
    vals = sorted(v for v in vals if v is not None)
    if not vals:
        return None
    qs = st.quantiles(vals, n=4) if len(vals) > 1 else [vals[0]] * 3
    return {"n": len(vals), "median": round(st.median(vals), 1), "q1": round(qs[0], 1), "q3": round(qs[2], 1),
            "mean": round(st.mean(vals), 1), "min": vals[0], "max": vals[-1]}


def pct(n, d):
    return round(100 * n / d, 1) if d else None


out["n_papers"] = len(P)
out["n_main_figs"] = len(M)
out["n_ext_figs_inline"] = sum(1 for f in F if f["kind"] == "extended")
out["by_journal_n"] = Counter(p["journal"] for p in P)
out["article_types"] = Counter(p["article_type"] for p in P)

for key in ["word_count", "methods_words", "n_main_figs", "n_panels_main", "caption_words_avg", "n_abbreviations",
            "n_caps_tokens_unique", "n_caps_tokens_undefined", "n_abbr_used_far_from_def", "caption_undefined_abbr_avg",
            "max_supp_fig_ref", "max_ext_fig_ref", "max_supp_table_ref", "supp_refs_in_text", "main_fig_refs_in_text",
            "n_refs", "n_tables", "n_supp_material_elems"]:
    out[key] = q([p.get(key) for p in P])

# panels per figure
out["panels_per_main_fig"] = q([int(f["n_panels"]) for f in M])
out["caption_words_per_main_fig"] = q([int(f["caption_words"]) for f in M])
out["panel_method"] = Counter(f["panel_method"] for f in M)
out["pct_main_figs_no_letters"] = pct(sum(1 for f in M if f["panel_method"] == "none"), len(M))
out["pct_main_figs_gap_in_letters"] = pct(sum(1 for f in M if int(f["panel_letters_missing"]) > 0), len(M))
out["pct_main_figs_positional_words"] = pct(sum(1 for f in M if int(f["positional_refs"]) > 0), len(M))
out["pct_no_letter_figs_with_positional"] = pct(sum(1 for f in M if f["panel_method"] == "none" and int(f["positional_refs"]) > 0),
                                                 sum(1 for f in M if f["panel_method"] == "none"))
out["pct_main_figs_ge10_panels"] = pct(sum(1 for f in M if int(f["n_panels"]) >= 10), len(M))
out["pct_main_caption_lt20_words"] = pct(sum(1 for f in M if int(f["caption_words"]) < 20), len(M))
out["pct_main_caption_gt250_words"] = pct(sum(1 for f in M if int(f["caption_words"]) > 250), len(M))
out["graphics_per_fig"] = Counter(int(f["n_graphics"]) for f in M)

# figure types
tc_fig = Counter(t for f in M for t in f["types"].split("|") if t)
papers_with = defaultdict(set)
for f in M:
    for t in f["types"].split("|"):
        if t:
            papers_with[t].add(f["ftid"])
out["fig_types"] = {t: {"pct_main_figs": pct(c, len(M)), "pct_papers": pct(len(papers_with[t]), len(P))}
                    for t, c in tc_fig.most_common()}
out["pct_main_figs_no_type"] = pct(sum(1 for f in M if not f["types"]), len(M))
out["types_per_fig"] = q([len([t for t in f["types"].split("|") if t]) for f in M])

# stats in captions
sc = Counter(s for f in M for s in f["stats"].split("|") if s)
out["caption_stats_pct_main_figs"] = {k: pct(v, len(M)) for k, v in sc.most_common()}
pv = [f for f in M if "p_value" in f["stats"] or "stars" in f["stats"]]
out["of_figs_with_p_pct_naming_test"] = pct(sum(1 for f in pv if "test_named" in f["stats"]), len(pv))
out["of_figs_with_p_pct_mentioning_mt"] = pct(sum(1 for f in pv if "multiple_testing" in f["stats"]), len(pv))
out["of_figs_with_p_pct_reporting_n"] = pct(sum(1 for f in pv if "n_reported" in f["stats"]), len(pv))
bx = [f for f in M if "box_violin" in f["types"]]
out["of_boxplot_figs_pct_defining_box"] = pct(sum(1 for f in bx if "box_def" in f["stats"]), len(bx))
eb = [f for f in M if "bar" in f["types"] or "line_curve" in f["types"]]
out["of_bar_line_figs_pct_defining_error"] = pct(sum(1 for f in eb if "error_bars" in f["stats"]), len(eb))
out["pct_papers_text_mention_fdr"] = pct(sum(1 for p in P if p["text_mentions_fdr"]), len(P))

# availability
for k in ["has_data_avail", "has_code_avail", "github", "zenodo", "geo_sra", "source_data", "docker_conda", "upon_request"]:
    out["pct_" + k] = pct(sum(1 for p in P if p.get(k)), len(P))
out["pct_papers_supp_refs_ge10"] = pct(sum(1 for p in P if p["supp_refs_in_text"] >= 10), len(P))
out["supp_to_main_ref_ratio"] = q([p["supp_refs_in_text"] / p["main_fig_refs_in_text"] for p in P if p["main_fig_refs_in_text"]])
out["pct_papers_more_supp_than_main_refs"] = pct(sum(1 for p in P if p["supp_refs_in_text"] > p["main_fig_refs_in_text"]), len(P))
out["pct_supp_figs_not_in_xml"] = pct(sum(1 for p in P if p["max_supp_fig_ref"] > 0 and p["n_supp_figs_inline"] == 0), sum(1 for p in P if p["max_supp_fig_ref"] > 0))

# per journal
pj = {}
for j in sorted(set(p["journal"] for p in P)):
    pp = [p for p in P if p["journal"] == j]
    ids = {p["ftid"] for p in pp}
    mm = [f for f in M if f["ftid"] in ids]
    pj[j] = {"n": len(pp),
             "words_med": st.median([p["word_count"] for p in pp]),
             "main_figs_med": st.median([p["n_main_figs"] for p in pp]),
             "panels_med": st.median([p["n_panels_main"] for p in pp]),
             "panels_per_fig_med": st.median([int(f["n_panels"]) for f in mm]) if mm else None,
             "cap_words_med": st.median([int(f["caption_words"]) for f in mm]) if mm else None,
             "abbr_med": st.median([p["n_abbreviations"] for p in pp]),
             "supp_fig_max_med": st.median([max(p["max_supp_fig_ref"], p["max_ext_fig_ref"]) for p in pp]),
             "supp_refs_med": st.median([p["supp_refs_in_text"] for p in pp]),
             "pct_github": pct(sum(1 for p in pp if p["github"]), len(pp)),
             "pct_no_letter_figs": pct(sum(1 for f in mm if f["panel_method"] == "none"), len(mm)),
             }
out["per_journal"] = pj

# by year bucket
yb = {}
for lo, hi in [(2018, 2020), (2021, 2023), (2024, 2026)]:
    pp = [p for p in P if p["year"] and lo <= int(p["year"]) <= hi]
    ids = {p["ftid"] for p in pp}
    mm = [f for f in M if f["ftid"] in ids]
    yb[f"{lo}-{hi}"] = {"n": len(pp), "words_med": st.median([p["word_count"] for p in pp]),
                        "panels_per_fig_med": st.median([int(f["n_panels"]) for f in mm]),
                        "panels_per_paper_med": st.median([p["n_panels_main"] for p in pp]),
                        "supp_fig_max_med": st.median([max(p["max_supp_fig_ref"], p["max_ext_fig_ref"]) for p in pp]),
                        "pct_github": pct(sum(1 for p in pp if p["github"]), len(pp)),
                        "umap_pct_papers": pct(len({f['ftid'] for f in mm if 'umap_tsne' in f['types']}), len(pp))}
out["by_year"] = yb

# difficulty dist (from papers.csv)
pc = list(csv.DictReader(open(d / "papers.csv", encoding="utf-8")))
out["difficulty_dist"] = Counter(r["difficulty_1to5"] for r in pc)

(d / "analysis.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
print(json.dumps(out, indent=1, default=str))
