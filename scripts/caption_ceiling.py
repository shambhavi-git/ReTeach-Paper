"""How many captions CAN be parsed at all?

Our corpora found that a fifth of captions never letter their panels (52% in
the journal *Bioinformatics*). Those captions are not parser failures: the
right behaviour is to refuse and teach the whole figure.

This script separates the two populations so the stage 1a gate is measured
against what is achievable, not against 100%:

    labelled    : the caption contains >= 2 distinct label markers
    unlabelled  : it does not, so refusing is correct

Usage:
    python scripts/caption_ceiling.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from reteach.captions import LOW_CONFIDENCE, parse_caption  # noqa: E402
from eval_captions import CORPORA, iter_captions  # noqa: E402

#: Any plausible panel-label marker: "a," / "(A)" / "A)" at a sentence start.
MARKER = re.compile(
    r"(?:^|[.;:)]\s{0,2}|\(|\s)([A-Za-z])(?:[0-9ivx'′]{0,2})\s*[,)]\s"
)


def distinct_markers(caption: str) -> set[str]:
    return {m.upper() for m in MARKER.findall(caption)}


def main() -> int:
    grand = {"labelled": 0, "lab_ok": 0, "unlabelled": 0, "unlab_refused": 0}

    for name, xml_dir in CORPORA.items():
        rows = list(iter_captions(xml_dir))
        if not rows:
            continue
        labelled = lab_ok = unlabelled = unlab_refused = 0

        for _paper, _label, caption in rows:
            parsed = parse_caption(caption)
            ok = parsed.confidence >= LOW_CONFIDENCE and bool(parsed.panels)
            if len(distinct_markers(caption)) >= 2:
                labelled += 1
                lab_ok += ok
            else:
                unlabelled += 1
                unlab_refused += not ok

        grand["labelled"] += labelled
        grand["lab_ok"] += lab_ok
        grand["unlabelled"] += unlabelled
        grand["unlab_refused"] += unlab_refused

        total = len(rows)
        print(f"\n=== {name} ({total} figures) ===")
        print(f"  captions WITH labels   : {labelled} ({labelled / total:.1%} of figures)")
        if labelled:
            print(f"    we parse them        : {lab_ok}/{labelled} ({lab_ok / labelled:.1%})  <-- the real score")
        print(f"  captions WITHOUT labels: {unlabelled} ({unlabelled / total:.1%} of figures)")
        if unlabelled:
            print(
                f"    we correctly refuse  : {unlab_refused}/{unlabelled} "
                f"({unlab_refused / unlabelled:.1%})"
            )

    print(f"\n{'=' * 64}")
    lab, ok = grand["labelled"], grand["lab_ok"]
    unl, ref = grand["unlabelled"], grand["unlab_refused"]
    print(f"Labelled captions parsed   : {ok}/{lab} ({ok / lab:.1%})" if lab else "")
    print(f"Unlabelled correctly refused: {ref}/{unl} ({ref / unl:.1%})" if unl else "")
    total = lab + unl
    correct = ok + ref
    print(f"Correct behaviour overall  : {correct}/{total} ({correct / total:.1%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
