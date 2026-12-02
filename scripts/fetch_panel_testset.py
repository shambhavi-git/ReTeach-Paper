"""Download a figure-image test set for panel segmentation.

Stage 1a's gate needs about 50 hand-checkable figures with known panel counts.
The corpora kept their XML but only a few dozen images, so this fetches images
for figures whose captions parse confidently.

Only open-access PubMed Central content is fetched, and only images already
referenced by XML we hold. Files land in a dedicated folder and are never
committed.

Usage:
    python scripts/fetch_panel_testset.py --target 60
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.jats import read_jats_file  # noqa: E402

OUT = ROOT / "research" / "panel-testset"
IMG = OUT / "img"
INDEX = OUT / "index.jsonl"

XML_DIRS = [
    ROOT / "research" / "neurobiology" / "raw" / "xml",
    ROOT / "research" / "biotech" / "raw",
    ROOT / "research" / "bioinformatics" / "raw",
    ROOT / "research" / "figure-guides" / "raw" / "xml",
]

# PMC serves figure images from a stable path keyed on the numeric PMCID.
URL = "https://pmc.ncbi.nlm.nih.gov/articles/instance/{pmcid}/bin/{filename}"
HEADERS = {"User-Agent": "reteach-paper-research/0.1 (figure layout evaluation)"}


#: Leading bytes of the image formats journals actually serve.
_MAGIC = (
    b"\xff\xd8\xff",  # jpeg
    b"\x89PNG\r\n",  # png
    b"GIF87a",
    b"GIF89a",
    b"RIFF",  # webp
    b"II*\x00",  # tiff
    b"MM\x00*",
)


def fetch(url: str, dest: Path) -> bool:
    """Download one image, refusing anything that is not image bytes.

    PMC answers a missing or restricted image with an HTML page and HTTP 200.
    Saving that as .jpg produces a file that only fails much later, so the
    check belongs here.
    """
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
        return False
    if len(data) < 2000 or not data.startswith(_MAGIC):
        return False
    dest.write_bytes(data)
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=60, help="figures to collect")
    ap.add_argument("--min-panels", type=int, default=3)
    ap.add_argument("--delay", type=float, default=0.7, help="seconds between requests")
    args = ap.parse_args()

    IMG.mkdir(parents=True, exist_ok=True)
    have = {p.stem for p in IMG.glob("*.*")}
    rows: list[dict] = []
    if INDEX.exists():
        rows = [json.loads(line) for line in INDEX.read_text(encoding="utf-8").splitlines() if line.strip()]

    collected = len(rows)
    print(f"Starting with {collected} figures already indexed.")

    for xml_dir in XML_DIRS:
        if collected >= args.target or not xml_dir.exists():
            continue
        for path in sorted(xml_dir.rglob("*.xml")):
            if collected >= args.target:
                break
            pmcid = path.stem
            if not pmcid.upper().startswith("PMC"):
                continue
            numeric = pmcid[3:]
            try:
                paper = read_jats_file(path)
            except Exception:  # noqa: BLE001
                continue
            if paper.rights_tier.value != "A":
                continue  # only fetch images we are allowed to store

            for figure in paper.figures:
                if collected >= args.target:
                    break
                if len(figure.panels) < args.min_panels or not figure.image_href:
                    continue
                if figure.panels[0].confidence < 0.7:
                    continue

                key = f"{pmcid}_{Path(figure.image_href).stem}"
                if key in have:
                    continue
                suffix = Path(figure.image_href).suffix or ".jpg"
                dest = IMG / f"{key}{suffix}"
                if not fetch(URL.format(pmcid=numeric, filename=figure.image_href), dest):
                    time.sleep(args.delay)
                    continue

                rows.append(
                    {
                        "key": key,
                        "paper": pmcid,
                        "figure": figure.label,
                        "image": dest.name,
                        "labels": [p.label for p in figure.panels],
                        "n_labels": len(figure.panels),
                        "caption_confidence": figure.panels[0].confidence,
                        "journal": paper.journal,
                        "licence": paper.licence,
                    }
                )
                have.add(key)
                collected += 1
                print(f"  [{collected}/{args.target}] {key}: {len(figure.panels)} panels")
                time.sleep(args.delay)

    INDEX.write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8"
    )
    print(f"\nIndexed {len(rows)} figures in {INDEX}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
