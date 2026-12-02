"""Measure the JATS reader across the research corpora.

Reports what stage 1a needs to know:
  - how many papers parse at all
  - panels found per paper, against the research corpora's own counts
  - how often rights permit showing figures
  - how often the narrative is missing
  - which gaps are recorded

Usage:
    python scripts/eval_ingest.py [--limit N]
"""

from __future__ import annotations

import argparse
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.jats import read_jats_file  # noqa: E402
from reteach.model import RightsTier, SectionKind  # noqa: E402

CORPORA = {
    "neurobiology": ROOT / "research" / "neurobiology" / "raw" / "xml",
    "biotech": ROOT / "research" / "biotech" / "raw",
    "bioinformatics": ROOT / "research" / "bioinformatics" / "raw",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    grand = Counter()
    all_panels: list[int] = []

    for name, xml_dir in CORPORA.items():
        if not xml_dir.exists():
            continue
        files = sorted(xml_dir.rglob("*.xml"))
        if args.limit:
            files = files[: args.limit]
        if not files:
            continue

        tiers: Counter[str] = Counter()
        gap_kinds: Counter[str] = Counter()
        panels: list[int] = []
        figures: list[int] = []
        failed = 0
        no_results = 0
        no_figures = 0

        for path in files:
            try:
                paper = read_jats_file(path)
            except Exception as exc:  # noqa: BLE001 - we want the count, not a crash
                failed += 1
                if failed <= 3:
                    print(f"  ! {path.name}: {type(exc).__name__}: {exc}")
                continue

            tiers[paper.rights_tier.value] += 1
            for gap in paper.gaps:
                gap_kinds[gap.kind] += 1
            n_panels = paper.panel_count()
            panels.append(n_panels)
            all_panels.append(n_panels)
            figures.append(len(paper.main_figures()))
            if not paper.section_text(SectionKind.RESULTS):
                no_results += 1
            if not paper.figures:
                no_figures += 1

        total = len(files)
        grand["papers"] += total
        grand["failed"] += failed
        grand["displayable"] += tiers.get(RightsTier.A_OPEN.value, 0)

        print(f"\n=== {name} ({total} papers) ===")
        print(f"  parsed                 : {total - failed} ({(total - failed) / total:.1%})")
        if panels:
            print(f"  median main figures    : {statistics.median(figures):.0f}")
            print(f"  median main panels     : {statistics.median(panels):.0f}")
            print(f"  papers with 0 figures  : {no_figures} ({no_figures / total:.1%})")
            print(f"  papers with no Results : {no_results} ({no_results / total:.1%})")
        print("  rights: " + ", ".join(f"{t}={n}" for t, n in sorted(tiers.items())))
        print("  gaps recorded:")
        for kind, n in gap_kinds.most_common(8):
            print(f"    {n:6}  {kind}")

    if grand["papers"]:
        print(f"\n{'=' * 60}")
        print(f"papers              : {grand['papers']}")
        print(f"parse failures      : {grand['failed']}")
        print(
            f"figures displayable : {grand['displayable']} "
            f"({grand['displayable'] / grand['papers']:.1%} are tier A)"
        )
        if all_panels:
            print(f"median main panels  : {statistics.median(all_panels):.0f}")
            print(f"mean main panels    : {statistics.mean(all_panels):.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
