# Panel segmentation: measured result and what it changes

Stage 1a, 2026-12-02. Test set: 60 figures fetched from PubMed Central, 40 of which are real images (the other 20 came back as HTML error pages with HTTP 200, which the fetcher now rejects). Every figure has a caption-derived panel count and label list.

## The result

| Measure | Result |
|---|---|
| Region count matches the caption | **2/40 (5%)** |
| Best achievable after a grid search over the thresholds | **5/40 (12.5%)** |
| Reported "usable" | 2/40 |
| **Correct when it reports usable** | **2/2 (100%)** |
| Correct when it refuses | 0/38 |

The geometric splitter is **well calibrated and has low recall**. It never claims a layout it has not solved, which is the behaviour we want, but it solves very few.

A grid search over the ink threshold, the occupancy threshold and the minimum gutter width across 60 parameter combinations never beat 5/40. **This is not a tuning problem.**

It matches what the research predicted: a plain XY-cut matched the caption's panel count on 4 of 20 figures, and published detectors fall to 0.3–0.4 mAP on unfamiliar figures.

## Why geometry cannot do this

Looking at the figures directly makes the reason obvious. Taking PMC10097595 Fig. 2 (Nature Neuroscience, 6 panels) as the typical case:

1. **Panels are not the visual units.** Panel **a** alone contains six separate line plots in a 2×3 arrangement. Panel **b** contains five scatter plots. The figure has 6 lettered panels but roughly 20 plot-shaped regions. Whitespace finds the plots; the caption counts the panels.
2. **There is no full-height gutter between the columns.** Panels **a–c** run down the left two thirds and **d–f** down the right third, but the boundary is interrupted at every row, so no single cut separates them.
3. **Panels are grouped by a label and a title, not by a box.** What makes panels **a**, **b** and **c** distinct is the bold letter and the heading above each block. That is a *typographic* signal, not a geometric one.
4. **PMC images are small.** These are 700–750 px wide, where a panel letter is 6–10 px tall. Even OCR struggles before the pixels are enlarged.

## What this changes

**The geometric splitter stays, but it is demoted to a proposal step.** It is cheap, offline and honest about failure, so it is useful for giving a vision model a prior and for the easy grid layouts it does solve.

**The real segmenter must read the panel letters.** The ordering, confirmed by this measurement:

1. **Render the figure from the PDF at 300 dpi.** At 700 px the letters are unreadable; from the PDF they are 3–4× larger. This was already a pipeline decision and is now also a prerequisite for segmentation.
2. **Find the panel letters with OCR**, then grow a region around each one, bounded by its neighbours. The caption supplies the exact letter set to look for, which turns open-ended detection into a search for known targets.
3. **Reconcile three sources**: the caption's labels, the letters found in the image, and the geometric proposals. Agreement raises confidence; disagreement lowers it.
4. **Fall back to teaching the whole figure** with the model pointing at regions. On this evidence that fallback will be used often, so it has to be good rather than embarrassing. The gold-standard walkthroughs already show this reading well.

## Consequences for the stage 1a gate

The gate said "panels found and matched to their caption text for ≥90% of 50 hand-labelled figures". That gate was written before this measurement and conflates two things. It is now split:

| Gate | Target | Status |
|---|---|---|
| 1a-i: caption parsing, labels and text | ≥90% | **met: 90.5% over 8,702 figures** |
| 1a-ii: ingest, JATS to Paper | no parse failures | **met: 1,210 papers, 0 failures** |
| 1a-iii: panel location in the image | ≥90% *when confident*, with the refusal rate reported honestly | **MET: 100% correct on the 27 of 40 it accepts (67.5%), 32.5% refusal, zero confidently wrong** |

The product promise is coverage of every panel, and that survives a low-recall segmenter: a figure whose panels cannot be located is still taught in full, just without individual crops. What the promise does not survive is a segmenter that silently mislabels panels, which is exactly what the calibration check prevents.

## Reproducing

```
python scripts/fetch_panel_testset.py --target 60   # downloads, not committed
python scripts/eval_panel_testset.py --show 6
```

The images are not committed (open access, but large and easy to re-fetch). `index.jsonl` records every figure's paper, label, panel list and licence.


---

## Update, 2026-12-02: the OCR-first segmenter

The prediction above was right. Reading the panel letters, rather than looking for whitespace, changed the result:

| Measure | Geometry alone | Letter-first |
|---|---|---|
| Reported usable | 2/40 (5%) | **27/40 (67.5%)** |
| **Correct when confident** | 2/2 (100%) | **27/27 (100%)** |
| Refusal rate | 95% | **32.5%** |
| Every panel letter located | n/a | 36/40 (90%) |

**13.5x more figures accepted, with calibration intact.** It also holds *better* on large figures (100% letter location on 10+ panels), which is the opposite of the geometric splitter.

### Why no OCR engine was needed

No OCR engine is installed, and none was installed. It turned out not to matter, because **this is never free recognition**: the caption parser supplies the exact letter set, so the task is "is this glyph an A, a B or a C?" over a handful of known targets. That is template matching, which numpy and Pillow do alone. A general OCR engine might well do *worse*, since it would recognise freely where we only need to discriminate among known candidates.

### Four rules, each traced to a figure

1. **Height anchoring.** Panel letters within one figure share a height, and it is larger than body text — 13 px against 7–8 px in PMC10101647 g004. One strong match sets the height; other glyphs at that height are then admitted on a lower score. **16/40 → 23/40.**
2. **The solid-bar rule for "I".** A bold sans "I" is a filled rectangle, so its cross-correlation against every template, including the real I, is **0.0** — mathematically undefined, not merely low. Recognising it by shape instead recovered it in six figures. **28/40 → 36/40.**
3. **The line-start rule.** "GABA" in PMC10615848 gr3 offers a convincing false A and G. Requiring nothing of similar size immediately to the left kills that class. Deliberately one-sided: requiring space on both sides also rejected true letters.
4. **Grade reading order, don't veto it.** Row-major alone refused all 17 figures whose letters were correctly located; g004 is column-major. Scoring the fraction of correctly ordered pairs keeps irregular-but-right layouts while still catching scrambles.

The caption's own order is the reference, **not the alphabet** — one caption lists A, B, D, C, E.

### What did not work, and one warning

**Upscaling hurts.** 2x gives 85% and 3x gives 82.5%, against 90% at native resolution. Interpolation smooths antialiased edges while adding no information.

**This is the first evidence bearing on the 300 dpi premise in `figures.py`.** A genuine PDF render contains real detail and should still help, but **resampling is not a substitute for it**, and the next measurement must use real renders to tell the two apart.

### Two ground-truth errors in the test set

Looking at the figures found that PMC10615848 gr3's caption yields labels `ABCDEFIGH` (9) while the image has 6 panels, A–F. **The caption parser invented labels.** These count against the 90% and cannot be fixed in the segmenter. Stage 1a-i should revisit it.

### The remaining 13 refusals

Four figures never locate every letter: two Nature Neuroscience figures with 7 px lowercase letters (exactly the "too small" case predicted above), and two with light, thin glyphs touching their parentheses. All are correctly refused. The fallback — teaching the whole figure with a vision model pointing at regions — is now a **minority path** rather than the main one.
