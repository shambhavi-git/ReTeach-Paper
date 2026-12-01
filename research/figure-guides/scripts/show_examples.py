"""Print candidate example figures for guided types, with caption context, for manual selection.

Usage: python -I show_examples.py <taxonomy.json> <examples.jsonl> <captions.jsonl>... > candidates.txt
For each type with a guide: the top candidates (main figures with a DOI), and the caption sentence(s)
containing the strongest cue, so a human can confirm the figure really shows that panel type.
"""
import json
import re
import sys

tax = json.load(open(sys.argv[1], encoding="utf-8"))
guided = {n["id"]: n for n in tax["nodes"] if n["guide"]}
ex = {json.loads(l)["id"]: json.loads(l)["examples"] for l in open(sys.argv[2], encoding="utf-8")}
caps = {}
for p in sys.argv[3:]:
    for l in open(p, encoding="utf-8"):
        c = json.loads(l)
        caps[(c["pmcid"], c["label"])] = c
for tid, node in guided.items():
    print(f"\n===== {tid}")
    shown = 0
    for e in ex.get(tid, []):
        if not e.get("doi"):
            continue
        c = caps.get((e["pmcid"], e["label"]))
        if not c:
            continue
        sents = re.split(r"(?<=[.;])\s+", c["caption"])
        hits = [s for s in sents if any(re.search(cue, s, re.I) for cue in e["cues"])]
        print(f"- {e['doi']} | {e['pmcid']} | {e['label']} | {c.get('journal')} {c.get('year')} | cues={e['cues']}")
        print(f"  TITLE: {c.get('title','')[:150]}")
        for s in hits[:3]:
            print(f"  > {s[:260]}")
        shown += 1
        if shown >= 4:
            break
