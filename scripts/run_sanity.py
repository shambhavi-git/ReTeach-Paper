"""Run the extraction sanity checks across the corpora.

Answers the question the professor's review raised: how often does extraction
fail silently? Two instances were found by human reviewers from downstream
symptoms. This measures the rate.

Usage:
    python scripts/run_sanity.py [--limit N] [--show N]
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.jats import read_jats  # noqa: E402
from reteach.sanity import check_paper  # noqa: E402

CORPORA = {
    "neurobiology": ROOT / "research" / "neurobiology" / "raw" / "xml",
    "biotech": ROOT / "research" / "biotech" / "raw",
    "bioinformatics": ROOT / "research" / "bioinformatics" / "raw",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--show", type=int, default=5)
    args = ap.parse_args()

    grand = Counter()
    failing: list[str] = []

    for name, xml_dir in CORPORA.items():
        if not xml_dir.exists():
            continue
        files = sorted(xml_dir.rglob("*.xml"))
        if args.limit:
            files = files[: args.limit]
        if not files:
            continue

        clean = 0
        with_errors = 0
        reasons: Counter[str] = Counter()

        for path in files:
            try:
                xml = path.read_text(encoding="utf-8", errors="replace")
                report = check_paper(read_jats(xml, path.stem), xml)
            except Exception as exc:  # noqa: BLE001
                reasons[f"crash: {type(exc).__name__}"] += 1
                with_errors += 1
                continue

            if report.errors:
                with_errors += 1
                for check in report.errors:
                    reasons[check.name] += 1
                if len(failing) < args.show:
                    failing.append(report.summary())
            elif report.ok:
                clean += 1

        total = len(files)
        grand["papers"] += total
        grand["errors"] += with_errors
        grand["clean"] += clean

        print(f"\n=== {name} ({total} papers) ===")
        print(f"  no issues at all      : {clean} ({clean / total:.1%})")
        print(f"  errors (do not cite)  : {with_errors} ({with_errors / total:.1%})")
        for reason, n in reasons.most_common(6):
            print(f"      {n:5}  {reason}")

    if grand["papers"]:
        total = grand["papers"]
        print(f"\n{'=' * 60}")
        print(f"papers checked        : {total}")
        print(f"clean                 : {grand['clean']} ({grand['clean'] / total:.1%})")
        print(f"with errors           : {grand['errors']} ({grand['errors'] / total:.1%})")
        print("\nAn error means a downstream document must not cite that source.")

    for line in failing:
        print(f"\n{line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
