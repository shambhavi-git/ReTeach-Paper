"""Measure panel segmentation against real figure images.

The caption tells us how many panels a figure has. The image has to say where
they are. This script runs the segmenter over every figure image the research
agents downloaded and reports how often the geometry agrees.

Agreement with the caption count is a proxy, not ground truth: a figure can
have the right number of boxes in the wrong places. What matters for stage 1a
is that the segmenter is *calibrated* -- when it reports high confidence it
should be right, and when the layout defeats it, it should say so.

Usage:
    python scripts/eval_panels.py [--limit N] [--show N]
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image  # noqa: E402

from reteach.jats import read_jats_file  # noqa: E402
from reteach.panels import segment  # noqa: E402

CORPORA = {
    "neurobiology": (
        ROOT / "research" / "neurobiology" / "raw" / "xml",
        ROOT / "research" / "neurobiology" / "raw" / "img",
    ),
    "figure-guides": (
        ROOT / "research" / "figure-guides" / "raw",
        ROOT / "research" / "figure-guides" / "raw",
    ),
}


def find_image(img_root: Path, paper_id: str, href: str | None) -> Path | None:
    """Locate the downloaded image for a figure."""
    if not href:
        return None
    stem = Path(href).stem
    for folder in (img_root / paper_id, img_root):
        if not folder.exists():
            continue
        for ext in (".jpg", ".jpeg", ".png", ".gif", ".webp", ""):
            candidate = folder / f"{stem}{ext}"
            if candidate.is_file():
                return candidate
        matches = list(folder.glob(f"{stem}.*"))
        if matches:
            return matches[0]
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="papers per corpus")
    ap.add_argument("--show", type=int, default=0, help="print N examples")
    args = ap.parse_args()

    Image.MAX_IMAGE_PIXELS = 200_000_000
    totals = Counter()
    shown = 0
    bucket_right = Counter()
    bucket_total = Counter()

    for name, (xml_dir, img_dir) in CORPORA.items():
        if not xml_dir.exists() or not img_dir.exists():
            continue
        files = sorted(xml_dir.rglob("*.xml"))
        if args.limit:
            files = files[: args.limit]

        checked = exact = usable = usable_right = 0

        for path in files:
            try:
                paper = read_jats_file(path)
            except Exception:  # noqa: BLE001
                continue
            for figure in paper.figures:
                if len(figure.panels) < 2:
                    continue
                image_path = find_image(img_dir, path.stem, figure.image_href)
                if image_path is None:
                    continue
                try:
                    with Image.open(image_path) as im:
                        im.load()
                        labels = [p.label for p in figure.panels]
                        result = segment(im, labels, figure.panels[0].confidence)
                except Exception:  # noqa: BLE001
                    continue

                checked += 1
                right = len(result.regions) == len(labels)
                exact += right
                bucket = "high" if result.confidence >= 0.5 else "low"
                bucket_total[bucket] += 1
                bucket_right[bucket] += right
                if result.usable:
                    usable += 1
                    usable_right += right

                if shown < args.show and not right:
                    shown += 1
                    print(
                        f"\n  {path.stem} {figure.label}: {len(labels)} labels, "
                        f"{len(result.regions)} regions, conf {result.confidence:.2f}"
                    )
                    for note in result.notes:
                        print(f"    - {note}")

        if not checked:
            continue
        totals["checked"] += checked
        totals["exact"] += exact
        totals["usable"] += usable
        totals["usable_right"] += usable_right

        print(f"\n=== {name} ===")
        print(f"  figures with >=2 panels and an image : {checked}")
        print(f"  region count matches caption         : {exact} ({exact / checked:.1%})")
        print(f"  reported usable                      : {usable} ({usable / checked:.1%})")
        if usable:
            print(f"  of those, correct                    : {usable_right}/{usable} ({usable_right / usable:.1%})")

    if totals["checked"]:
        print(f"\n{'=' * 60}")
        c = totals["checked"]
        print(f"figures checked        : {c}")
        print(f"count matches caption  : {totals['exact']} ({totals['exact'] / c:.1%})")
        print(f"reported usable        : {totals['usable']} ({totals['usable'] / c:.1%})")
        if totals["usable"]:
            print(
                f"  precision when usable: {totals['usable_right']}/{totals['usable']} "
                f"({totals['usable_right'] / totals['usable']:.1%})   <-- calibration"
            )
        print("\nCalibration by confidence bucket:")
        for bucket in ("high", "low"):
            n = bucket_total[bucket]
            if n:
                print(f"  {bucket:5}: {bucket_right[bucket]}/{n} correct ({bucket_right[bucket] / n:.1%})")
    else:
        print("No figure images found. The raw/ folders are not committed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
