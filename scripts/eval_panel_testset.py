"""Measure panel segmentation on the downloaded test set.

The caption gives the panel count; the image has to agree. Two numbers matter:

  recall     : how often we find the right number of regions
  calibration: when we report "usable", how often we are actually right

Calibration is the one that decides product behaviour. A segmenter that admits
defeat on hard layouts is useful; one that is confidently wrong is not.

Usage:
    python scripts/eval_panel_testset.py [--show N]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image  # noqa: E402

from reteach.panels import segment  # noqa: E402

TESTSET = ROOT / "research" / "panel-testset"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", type=int, default=0)
    args = ap.parse_args()

    index = TESTSET / "index.jsonl"
    if not index.exists():
        print("No test set. Run scripts/fetch_panel_testset.py first.")
        return 1

    Image.MAX_IMAGE_PIXELS = 200_000_000
    rows = [json.loads(line) for line in index.read_text(encoding="utf-8").splitlines() if line.strip()]

    exact = usable = usable_right = 0
    by_size: Counter[str] = Counter()
    by_size_right: Counter[str] = Counter()
    bucket = Counter()
    bucket_right = Counter()
    failures: list[str] = []

    for row in rows:
        path = TESTSET / "img" / row["image"]
        if not path.exists():
            continue
        try:
            with Image.open(path) as im:
                im.load()
                result = segment(im, row["labels"], row["caption_confidence"])
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{row['key']}: {type(exc).__name__}")
            continue

        want = row["n_labels"]
        got = len(result.regions)
        right = got == want
        exact += right

        size = "2-5" if want <= 5 else ("6-9" if want <= 9 else "10+")
        by_size[size] += 1
        by_size_right[size] += right

        key = "usable" if result.usable else "refused"
        bucket[key] += 1
        bucket_right[key] += right
        if result.usable:
            usable += 1
            usable_right += right

        if args.show and len(failures) < args.show and not right:
            failures.append(
                f"{row['key']} ({row['journal'][:18]}): want {want}, got {got}, "
                f"conf {result.confidence:.2f} | {result.notes[0] if result.notes else ''}"
            )

    total = sum(by_size.values())
    if not total:
        print("No images could be read.")
        return 1

    print(f"Figures evaluated: {total}\n")
    print(f"  region count matches caption : {exact}/{total} ({exact / total:.1%})")
    print(f"  reported usable              : {usable}/{total} ({usable / total:.1%})")
    if usable:
        print(f"  precision when usable        : {usable_right}/{usable} ({usable_right / usable:.1%})  <-- calibration")

    print("\nBy panel count:")
    for size in ("2-5", "6-9", "10+"):
        n = by_size[size]
        if n:
            print(f"  {size:5}: {by_size_right[size]}/{n} correct ({by_size_right[size] / n:.1%})")

    print("\nBy decision:")
    for key in ("usable", "refused"):
        n = bucket[key]
        if n:
            print(f"  {key:8}: {bucket_right[key]}/{n} would have been correct ({bucket_right[key] / n:.1%})")

    for line in failures[: args.show]:
        print("  ", line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
