"""Score PDF-parser outputs against JATS XML (ground truth) for the test papers.
Run: python -E -P eval_parsers.py <papers_dir> <parsed_dir>
Metrics per (tool, paper):
  body_recall    share of 300 random 6-word shingles from JATS <body> paragraphs (math, sup/sub and numbers removed) found in parser text
  cap_start      share of figure captions whose first 10 words are found
  cap_full       share of captions whose first AND last 10 words are found (caption not truncated)
  cap_intact     share of captions found as one contiguous run (start..end within 1.3x caption length)
"""
import json, random, re, sys
from pathlib import Path
from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")
papers, parsed = Path(sys.argv[1]), Path(sys.argv[2])


def norm(s):
    s = s.replace("­", "").replace("ﬁ", "fi").replace("ﬂ", "fl")
    s = re.sub(r"-\s*\n\s*", "", s)  # de-hyphenate line breaks
    # drop pure-number tokens (citation superscripts, panel/stat numbers) and glue sub/superscripts
    return " ".join(w for w in re.findall(r"[a-z0-9]+", s.lower()) if not w.isdigit())


def itxt(el):
    return " ".join("".join(el.itertext()).split())


def load_truth(xml):
    root = etree.parse(str(xml), etree.XMLParser(recover=True, huge_tree=True)).getroot()
    body = root.find(".//body")
    for el in list(root.iter("{*}math", "tex-math", "inline-formula", "disp-formula", "sup", "sub")):
        tail = el.tail
        par = el.getparent()
        if par is not None:
            prev = el.getprevious()
            if tail:
                if prev is not None:
                    prev.tail = (prev.tail or "") + " " + tail
                else:
                    par.text = (par.text or "") + " " + tail
            par.remove(el)
    paras = []
    for p in body.iter("p"):
        if any(a.tag in ("caption", "fig", "table-wrap") for a in p.iterancestors()):
            continue
        paras.append(norm(itxt(p)))
    caps = []
    for f in root.iter("fig"):
        c = f.find("caption")
        if c is not None:
            t = norm(itxt(c))
            if len(t.split()) >= 12:
                caps.append((itxt(f.find("label")) if f.find("label") is not None else f.get("id"), t))
    return paras, caps


def shingles(paras, k=6, n=300, seed=1):
    pool = []
    for p in paras:
        w = p.split()
        for i in range(0, max(0, len(w) - k), k):
            pool.append(" ".join(w[i:i + k]))
    random.Random(seed).shuffle(pool)
    return pool[:n]


def score(text, paras, caps):
    t = norm(text)
    sh = shingles(paras)
    body = sum(s in t for s in sh) / len(sh) if sh else 0
    cs = cf = ci = 0
    for _lab, c in caps:
        w = c.split()
        a, b = " ".join(w[:10]), " ".join(w[-10:])
        ia, ib = t.find(a), t.rfind(b)
        cs += ia >= 0
        cf += ia >= 0 and ib >= 0
        ci += ia >= 0 and ib >= ia and (ib - ia) <= 1.3 * len(c)
    n = len(caps) or 1
    return round(body, 3), round(cs / n, 2), round(cf / n, 2), round(ci / n, 2)


rows = []
for d in sorted(papers.iterdir()):
    if not (d / "article.xml").exists():
        continue
    paras, caps = load_truth(d / "article.xml")
    for tool_dir in sorted(p for p in parsed.iterdir() if p.is_dir()):
        out = None
        for cand in (tool_dir / f"{d.name}.md", tool_dir / f"{d.name}.txt", tool_dir / d.name / f"{d.name}.md"):
            if cand.exists():
                out = cand
                break
        if out is None:
            hits = list((tool_dir / d.name).glob("*.md")) if (tool_dir / d.name).exists() else []
            out = hits[0] if hits else None
        if out is None:
            continue
        b, cs, cf, ci = score(out.read_text(encoding="utf-8", errors="ignore"), paras, caps)
        rows.append({"tool": tool_dir.name, "paper": d.name, "body_recall": b, "cap_start": cs,
                     "cap_full": cf, "cap_intact": ci, "n_caps": len(caps)})
print("| tool | paper | body recall | caption start found | caption end found | caption contiguous | n captions |")
print("|---|---|---|---|---|---|---|")
for r in rows:
    print(f"| {r['tool']} | {r['paper']} | {r['body_recall']} | {r['cap_start']} | {r['cap_full']} | {r['cap_intact']} | {r['n_caps']} |")
json.dump(rows, open(parsed / "eval.json", "w"), indent=1)
