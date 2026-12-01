"""Extra caption-level and text-level measurements -> extra.json
Run: python -I scripts/07_extra.py <dir> <xmldir>
"""
import csv, json, re, sys
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8")
d = Path(sys.argv[1]); xd = Path(sys.argv[2])
P = json.loads((d / "papers_raw.json").read_text(encoding="utf-8"))
keep = {p["ftid"] for p in P}
M = [f for f in csv.DictReader(open(d / "figures.csv", encoding="utf-8")) if f["ftid"] in keep and f["kind"] == "main"]
N = len(M)
pct = lambda a, b: round(100 * a / b, 1) if b else None
o = {}
cap = lambda f: f["caption"]
checks = {
    "refers_methods": r"\bmethods?\b|online methods|star methods",
    "refers_supplement": r"supplementary|additional file|extended data|\bS\d+ (fig|table)|\bfig(ure)?\.? ?S\d",
    "refers_other_main_fig": r"\b(as|same as|similar to|analogous to) (in |to )?(fig|panel)|\bfig(ure|\.)? ?\d+[a-z]?\b",
    "same_as_panel": r"\bsame as\b|\bas in\b|as above|as described (in|for) (panel|\()",
    "colour_semantics": r"colou?r(ed|s)? (by|indicates?|represents?|denotes?|corresponds?)|\b(red|blue|green|orange|purple|grey|gray)\b",
    "log_scale": r"\blog ?(2|10)?\b|log-?scale|log-transformed|-log10|−log10",
    "zscore_scaled": r"z-?score|scaled|normali[sz]ed",
    "latex_or_math_markup": r"\\documentclass|\\usepackage|\\begin\{",
    "n_cells": r"\bn\s*=\s*[\d,]+\s*(cells|nuclei|spots|beads)",
    "n_bio_units": r"\bn\s*=\s*[\d,]+\s*(mice|animals|donors|patients|individuals|samples|biological replicates|independent|subjects|participants)",
    "gws_threshold": r"5\s*[×x]\s*10\s*[-−–]\s*8|5e-?8|genome-wide significance",
}
for k, rx in checks.items():
    r = re.compile(rx, re.I)
    o["pct_main_caps_" + k] = pct(sum(1 for f in M if r.search(cap(f))), N)

# multiple-testing vocabulary across full texts
mt = {"benjamini_hochberg": r"benjamini|\bBH\b", "bonferroni": r"bonferroni", "q_value_storey": r"q-?values?|storey",
      "fdr_any": r"\bFDR\b|false discovery", "permutation": r"permutation", "gws_5e8": r"5\s*[×x]\s*10\s*[-−–]\s*8|5e-?8",
      "bootstrap": r"bootstrap", "cross_validation": r"cross-?validation", "effect_size": r"effect size|odds ratio|hazard ratio|cohen", "confidence_interval": r"confidence interval|\b95% CI"}
cnt = Counter()
pseudorep = 0
for p in P:
    t = (xd / f"{p['ftid']}.xml").read_text(encoding="utf-8", errors="replace")
    t = re.sub(r"<[^>]+>", " ", t)
    for k, rx in mt.items():
        if re.search(rx, t, re.I if k != "benjamini_hochberg" else 0):
            cnt[k] += 1
o["pct_papers_text_terms"] = {k: pct(v, len(P)) for k, v in cnt.most_common()}

# mathematical density: formulas per paper
fcount = []
for p in P:
    t = (xd / f"{p['ftid']}.xml").read_text(encoding="utf-8", errors="replace")
    fcount.append(len(re.findall(r"<disp-formula", t)))
fcount.sort()
o["disp_formula_median"] = fcount[len(fcount) // 2]
o["pct_papers_ge10_disp_formulas"] = pct(sum(1 for x in fcount if x >= 10), len(fcount))

# word-level caption: abbreviation share
o["n_main"] = N
(d / "extra.json").write_text(json.dumps(o, indent=1), encoding="utf-8")
print(json.dumps(o, indent=1))
