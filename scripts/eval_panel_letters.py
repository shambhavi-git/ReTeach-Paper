"""Measure the OCR-first panel segmenter on the downloaded test set.

The geometric splitter is measured by scripts/eval_panel_testset.py and peaks
at 5 of 40 figures. This script measures the segmenter that reads the panel
letters instead, and reports the three numbers the stage 1a-iii gate asks for:

  accuracy when confident : of the figures it accepts, how many it got right
  refusal rate            : how often it declines, reported honestly
  accuracy by panel count : where it works and where it does not

"Right" means every panel letter the caption lists was located in the image and
the located letters run in the caption's order. Labels the caption emits that
are not single letters (S1, M1, P8, "ii") are counted separately: they are
caption-parser artifacts or sub-panel callouts, not panels with a letter in the
image, so a segmenter cannot be marked down for not finding them.

Usage:
    python -E -P scripts/eval_panel_letters.py [--show N] [--geometry]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from reteach.glyphs import find_panel_letters  # noqa: E402
from reteach.panels import segment, segment_by_letters  # noqa: E402

TESTSET = ROOT / "research" / "panel-testset"


def letter_labels(labels) -> list[str]:
    return [l for l in labels if len(l) == 1 and l.isalpha()]


def bucket_for(count: int) -> str:
    return "2-5" if count <= 5 else ("6-9" if count <= 9 else "10+")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", type=int, default=0, help="print this many failures")
    ap.add_argument("--geometry", action="store_true", help="also run the old splitter")
    args = ap.parse_args()

    index = TESTSET / "index.jsonl"
    if not index.exists():
        print("No test set. Run scripts/fetch_panel_testset.py first.")
        return 1

    Image.MAX_IMAGE_PIXELS = 200_000_000
    rows = [
        json.loads(line)
        for line in index.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    total = 0
    located_all = 0
    confident = 0
    confident_right = 0
    confident_wrong: list[str] = []
    by_bucket: Counter[str] = Counter()
    by_bucket_right: Counter[str] = Counter()
    by_bucket_confident: Counter[str] = Counter()
    by_bucket_confident_right: Counter[str] = Counter()
    geometry_right = 0
    artifact_figures = 0
    detail: list[str] = []

    for row in rows:
        path = TESTSET / "img" / row["image"]
        if not path.exists():
            continue
        total += 1
        with Image.open(path) as im:
            im.load()
            gray = np.asarray(im.convert("L"), dtype=np.float32) / 255.0
            result = segment_by_letters(im, row["labels"], row["caption_confidence"])
            glyphs, _ = find_panel_letters(gray, row["labels"])
            if args.geometry:
                old = segment(im, row["labels"], row["caption_confidence"])
                geometry_right += len(old.regions) == row["n_labels"]

        wanted = letter_labels(row["labels"])
        if len(wanted) < len(row["labels"]):
            artifact_figures += 1
        found = {g.label for g in glyphs}
        right = set(wanted) == found and len(wanted) > 0

        bucket = bucket_for(row["n_labels"])
        by_bucket[bucket] += 1
        by_bucket_right[bucket] += right
        located_all += right

        if result.usable:
            confident += 1
            by_bucket_confident[bucket] += 1
            confident_right += right
            by_bucket_confident_right[bucket] += right
            if not right:
                confident_wrong.append(
                    f"{row['key']}: accepted but missed {sorted(set(wanted) - found)}"
                )
        if not right:
            missing = sorted(set(wanted) - found)
            detail.append(
                f"{row['key'][:44]:44} want={''.join(wanted)[:16]:16} "
                f"missing={''.join(missing)[:10]:10} conf={result.confidence:.2f}"
            )

    if not total:
        print("No images could be read.")
        return 1

    refused = total - confident
    print(f"Figures evaluated: {total}")
    print(f"  (of these, {artifact_figures} have a caption label that is not a letter)\n")

    print("Letter location")
    print(f"  every panel letter located   : {located_all}/{total} ({located_all / total:.1%})")

    print("\nSegmenter decision")
    print(f"  reported usable              : {confident}/{total} ({confident / total:.1%})")
    print(f"  refused                      : {refused}/{total} ({refused / total:.1%})  <-- refusal rate")
    if confident:
        rate = confident_right / confident
        print(f"  correct WHEN CONFIDENT       : {confident_right}/{confident} ({rate:.1%})  <-- the gate")
    for line in confident_wrong:
        print(f"      CONFIDENTLY WRONG: {line}")

    print("\nBy panel count (every letter located):")
    for bucket in ("2-5", "6-9", "10+"):
        n = by_bucket[bucket]
        if not n:
            continue
        c = by_bucket_confident[bucket]
        cr = by_bucket_confident_right[bucket]
        acc = f"{cr}/{c} ({cr / c:.0%})" if c else "n/a"
        print(
            f"  {bucket:5}: {by_bucket_right[bucket]}/{n} located "
            f"({by_bucket_right[bucket] / n:.0%}); confident {c}/{n}, correct when confident {acc}"
        )

    if args.geometry:
        print(
            f"\nFor comparison, the geometric splitter: "
            f"{geometry_right}/{total} ({geometry_right / total:.1%}) region counts match"
        )

    if args.show:
        print("\nFigures with a letter we could not locate:")
        for line in detail[: args.show]:
            print("  ", line)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
