# Can supplementary files be fetched through Europe PMC? (measured)

Source: `scripts/supp_probe.py`. Raw output is in `raw/supp_probe.json` (local only, not committed).

We probed Europe PMC's `supplementaryFiles` endpoint for 60 papers from the biotech corpus:

| | Count |
|---|---|
| Papers probed | 60 |
| Returned HTTP 200 | 5 |
| Of those, archive had at least one non-empty file | 1 |
| Returned an empty or placeholder archive | 4 |
| **Papers that gave usable supplementary files** | **1 of 60 (about 2%)** |

The single usable archive held 15 non-empty files. File types across the five HTTP 200 responses: jpg 5, gif 5, pdf 2, docx 1, zip 1, xlsx 1.

**Why it matters.** Across the biotech corpus:
- 29.4% of main-figure captions point to supplementary material.
- 31.8% of all figure references in the text point to supplementary or Extended Data figures.
- A typical paper has 6 supplementary figures.

So roughly a third of the evidence a paper cites can't be reached through this API. One example, `10.1038/s41586-019-1711-4`, cites more than 20 supplementary figures, but the endpoint returns a 162-byte archive with one empty entry. That turns out to be the usual case, not an outlier.

**Implications for ReTeach Paper:**
- Treat **"cited but unavailable" as the default state** for supplementary material, not an edge case.
- The coverage map must say so plainly. It must not silently leave those panels out.
- Getting supplements will need publisher-specific routes, or the user's own institutional access through the browser extension. The Europe PMC API isn't enough.

**Caveat:** the probe covered 60 of 510 papers, so the 2% has sampling error. The direction is clear, though.
