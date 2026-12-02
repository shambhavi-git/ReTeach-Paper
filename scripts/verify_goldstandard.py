"""Run the verifier against real claims from the gold-standard walkthrough.

A verifier that only passes its own unit tests proves nothing. This takes
statements actually made in goldstandard/PMC10689238/WALKTHROUGH.md, together
with the spans they cite, and checks them against the real paper.

It also includes the three claims that were WRONG in the first version, to
confirm the verifier would have stopped them.

Usage:
    python -E -P scripts/verify_goldstandard.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.jats import read_jats_file  # noqa: E402
from reteach.model import SectionKind  # noqa: E402
from reteach.verify import Evidence, Statement, label_for, verify  # noqa: E402

PAPER = ROOT / "research" / "neurobiology" / "raw" / "xml" / "PMC10689238.xml"


def find_span(paper, needle: str) -> str | None:
    """The id of a span containing this text, or None."""
    for span_id, span in paper.spans().items():
        if needle.lower() in span.text.lower():
            return span_id
    return None


def main() -> int:
    if not PAPER.exists():
        print("Paper XML not present; run from a checkout with research/ populated.")
        return 1

    paper = read_jats_file(PAPER)
    print(f"Paper: {paper.title}")
    print(f"Spans available: {len(paper.spans())}\n")

    # Real claims from the rebuilt walkthrough, with the span each rests on.
    anchors = {
        "ablation": "ablated nearly all",
        "aav8": "serotype 8",
        "coords": "caudal to lambda",
        "blinding": "blinded experimenter",
        "normality": "assumed to be normal",
        "social": "same amount of time interacting",
    }
    found = {name: find_span(paper, text) for name, text in anchors.items()}
    for name, span_id in found.items():
        print(f"  {name:12} -> {span_id or 'NOT FOUND'}")
    print()

    good: list[Statement] = []
    if found["ablation"]:
        good.append(Statement(
            text="The approach ablated nearly all (~90%) RAm Nts neurons.",
            evidence=Evidence.BODY,
            span_ids=[found["ablation"]],
            quote="ablated nearly all",
        ))
    if found["aav8"]:
        good.append(Statement(
            text="AAV serotype 8 was used because it transduces interneurons but has poor tropism for motor neurons.",
            evidence=Evidence.BODY,
            span_ids=[found["aav8"]],
            quote="poor tropism for motor neurons",
        ))
    if found["normality"]:
        good.append(Statement(
            text="The paper states that data distribution was assumed to be normal, but this was not formally tested.",
            evidence=Evidence.METHODS,
            span_ids=[found["normality"]],
            quote="not formally tested",
        ))

    # The three claims that were wrong in the first version.
    bad: list[Statement] = []
    if found["social"]:
        bad.append(Statement(
            text="The mouse simply cannot call.",
            evidence=Evidence.ASSESSMENT,
            span_ids=[found["social"]],
        ))
        bad.append(Statement(
            text="Ablation abolished calling.",  # drops species, sex and n
            evidence=Evidence.BODY,
            span_ids=[found["social"]],
        ))
    if found["ablation"]:
        bad.append(Statement(
            text="The approach ablated exactly 94% of RAm Nts neurons.",  # invented
            evidence=Evidence.BODY,
            span_ids=[found["ablation"]],
        ))
    bad.append(Statement(
        text="The Discussion is not available in the open version.",
        evidence=Evidence.BODY,
        span_ids=["s-nonexistent"],
    ))

    print("=" * 64)
    print("WELL-FORMED CLAIMS FROM THE REBUILT WALKTHROUGH")
    print("=" * 64)
    result = verify(good, paper, claimed_sources=[SectionKind.METHODS, SectionKind.RESULTS])
    print(result.summary())
    for statement in result.kept:
        print(f"  kept [{label_for(statement.evidence)}]: {statement.text[:72]}")

    print(f"\n{'=' * 64}")
    print("CLAIMS THAT WERE WRONG IN THE FIRST VERSION")
    print("=" * 64)
    bad_result = verify(bad, paper)
    print(bad_result.summary())

    caught = len(bad_result.findings)
    print(f"\nThe verifier flagged {caught} of {len(bad)} known-bad claims.")
    return 0 if caught >= len(bad) else 1


if __name__ == "__main__":
    raise SystemExit(main())
