"""Measure the caption parser against real papers.

Captions are read straight from the JATS XML the research agents downloaded.
The agents' own throwaway parsers recorded a panel count per figure in
figures.jsonl; this script re-parses the caption text with the real parser in
src/reteach/captions.py and compares the two independent attempts.

Agreement is a sanity check, not ground truth: both parsers can be wrong on the
same figure, and the research pass is known to miscount sub-panels. What
matters for stage 1a is the share of figures we parse confidently and the share
we correctly refuse.

Usage:
    python scripts/eval_captions.py [--limit N] [--show-disagreements N]
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.captions import LOW_CONFIDENCE, parse_caption  # noqa: E402

CORPORA = {
    "neurobiology": ROOT / "research" / "neurobiology" / "raw" / "xml",
    "biotech": ROOT / "research" / "biotech" / "raw",
    "bioinformatics": ROOT / "research" / "bioinformatics" / "raw",
}

FIG_RE = re.compile(r"<fig\b(?![^>]*\bfig-type=\"(?:table|scheme)\")(.*?)</fig>", re.S)
LABEL_RE = re.compile(r"<label>(.*?)</label>", re.S)
CAPTION_RE = re.compile(r"<caption>(.*?)</caption>", re.S)
TAG_RE = re.compile(r"<[^>]+>")


def strip_tags(xml: str) -> str:
    """Remove markup but keep the text, including bold label runs."""
    text = re.sub(r"<(?:inline-formula|disp-formula)\b.*?</(?:inline-formula|disp-formula)>", " ", xml, flags=re.S)
    text = TAG_RE.sub("", text)
    text = unicodedata.normalize("NFKC", text)
    for entity, char in (("&#x000a0;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">")):
        text = text.replace(entity, char)
    text = re.sub(r"&#x([0-9a-fA-F]+);", lambda m: chr(int(m.group(1), 16)), text)
    return re.sub(r"\s+", " ", text).strip()


def iter_captions(xml_dir: Path, limit: int | None = None):
    """Yield (paper_id, label, caption_text) for every figure found."""
    if not xml_dir.exists():
        return
    files = sorted(xml_dir.rglob("*.xml"))
    if limit:
        files = files[:limit]
    for path in files:
        try:
            xml = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for block in FIG_RE.findall(xml):
            cap = CAPTION_RE.search(block)
            if not cap:
                continue
            text = strip_tags(cap.group(1))
            if len(text) < 20:
                continue
            lab = LABEL_RE.search(block)
            yield path.stem, strip_tags(lab.group(1)) if lab else None, text


def load_reference_counts() -> dict[tuple[str, str], int]:
    """(paper, label) -> panel count, as recorded by the research pass."""
    path = ROOT / "research" / "neurobiology" / "raw" / "figures.jsonl"
    out: dict[tuple[str, str], int] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        paper, label, n = row.get("paper"), row.get("label"), row.get("n_panels")
        if paper and label and isinstance(n, int):
            out[(str(paper), str(label).strip())] = n
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="papers per corpus")
    ap.add_argument("--show-disagreements", type=int, default=0)
    args = ap.parse_args()

    reference = load_reference_counts()
    disagreements: list[str] = []
    grand = Counter()

    for name, xml_dir in CORPORA.items():
        rows = list(iter_captions(xml_dir, args.limit))
        if not rows:
            print(f"{name}: no XML found at {xml_dir}")
            continue

        confident = refused = unlabelled = 0
        counts: list[int] = []
        styles: Counter[str] = Counter()
        compared = agree = 0

        for paper, label, caption in rows:
            parsed = parse_caption(caption)
            styles[parsed.style] += 1
            if label is None:
                unlabelled += 1
            if parsed.confidence >= LOW_CONFIDENCE and parsed.panels:
                confident += 1
                counts.append(len(parsed.panels))
            else:
                refused += 1

            ref = reference.get((paper, (label or "").strip()))
            if ref and parsed.panels:
                compared += 1
                if ref == len(parsed.panels):
                    agree += 1
                elif len(disagreements) < args.show_disagreements:
                    disagreements.append(
                        f"{paper} {label}: research={ref} ours={len(parsed.panels)} "
                        f"({','.join(parsed.labels[:12])})"
                    )

        total = len(rows)
        grand["total"] += total
        grand["confident"] += confident
        grand["refused"] += refused
        grand["compared"] += compared
        grand["agree"] += agree

        print(f"\n=== {name} ===")
        print(f"  figures with a caption : {total}")
        print(f"  parsed confidently     : {confident} ({confident / total:.1%})")
        print(f"  refused (whole figure) : {refused} ({refused / total:.1%})")
        print(f"  figure elements w/o label: {unlabelled} ({unlabelled / total:.1%})")
        if counts:
            print(f"  median panels found    : {statistics.median(counts):.0f}")
        if compared:
            print(f"  agrees with research   : {agree}/{compared} ({agree / compared:.1%})")
        print("  styles: " + ", ".join(f"{s}={n}" for s, n in styles.most_common()))

    if grand["total"]:
        print(f"\n{'=' * 60}")
        print(f"TOTAL figures          : {grand['total']}")
        print(f"parsed confidently     : {grand['confident']} ({grand['confident'] / grand['total']:.1%})")
        print(f"refused                : {grand['refused']} ({grand['refused'] / grand['total']:.1%})")
        if grand["compared"]:
            print(
                f"agreement w/ research  : {grand['agree']}/{grand['compared']} "
                f"({grand['agree'] / grand['compared']:.1%})"
            )

    for line in disagreements:
        print("  DIFF", line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
