"""Show why the caption parser refuses or disagrees, so the rules can be fixed.

Usage:
    python scripts/diagnose_captions.py --mode refused --n 12
    python scripts/diagnose_captions.py --mode diff --n 12
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.captions import LOW_CONFIDENCE, parse_caption  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
from eval_captions import CORPORA, iter_captions, load_reference_counts  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["refused", "diff"], default="refused")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--corpus", default="neurobiology")
    args = ap.parse_args()

    reference = load_reference_counts()
    shown = 0
    reasons: Counter[str] = Counter()

    for paper, label, caption in iter_captions(CORPORA[args.corpus]):
        parsed = parse_caption(caption)
        refused = parsed.confidence < LOW_CONFIDENCE or not parsed.panels

        if args.mode == "refused" and refused:
            reason = parsed.notes[0].split(";")[0].split("(")[0].strip() if parsed.notes else (
                f"low confidence {parsed.confidence:.2f} style={parsed.style} "
                f"panels={len(parsed.panels)}"
            )
            reasons[reason] += 1
            if shown < args.n:
                shown += 1
                print(f"\n--- {paper} {label} (conf {parsed.confidence:.2f}, {parsed.style})")
                print(f"    reason: {reason}")
                print(f"    labels: {parsed.labels[:14]}")
                print(f"    caption: {caption[:320]}")

        elif args.mode == "diff" and not refused:
            ref = reference.get((paper, (label or "").strip()))
            if ref and ref != len(parsed.panels):
                reasons[f"research={ref} ours={len(parsed.panels)}"] += 1
                if shown < args.n:
                    shown += 1
                    print(f"\n--- {paper} {label}: research={ref} ours={len(parsed.panels)}")
                    print(f"    labels: {parsed.labels[:16]}")
                    print(f"    caption: {caption[:320]}")

    print(f"\n{'=' * 60}\nMost common:")
    for reason, n in reasons.most_common(12):
        print(f"  {n:5}  {reason[:80]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
