---
id: flow_cytometry
name: Flow cytometry (gating, dot plots, histograms)
family: cell_mol_assays
related: [bar_dot_plot, viability_proliferation]
areas: [biotech]
---

# Flow cytometry (gating, dot plots, histograms)

## What it is
Cells in suspension flow one at a time past lasers. For each cell, the instrument records light scatter (FSC ≈ size, SSC ≈ granularity or complexity) and fluorescence in several channels, from antibodies, dyes or reporters. A paper shows:
- **2D dot, density or contour plots**, where each dot is one cell, with axes in fluorescence intensity on a log or biexponential scale. Boxes or polygons drawn on them are **gates**, labelled with the % of the parent population inside.
- **A gating strategy**: a chain of plots (often in a supplement) going from all events to cells, to single cells, to live cells, to the population of interest.
- **Histograms** of one channel, overlaid between conditions, often with an isotype or FMO control as a shaded grey curve.
- **Summary bar or dot plots** of % positive or MFI across samples.

Spectral cytometry, mass cytometry (CyTOF) and FACS sorting use the same reading logic. High-parameter data is also shown as UMAP or t-SNE (see `dimred_embedding`).

## What question it answers
"What fraction of cells carries marker X (and Y), and how much of it?" It's the standard readout for immune phenotyping, CAR-T transduction efficiency and exhaustion, apoptosis (annexin V/PI), cell cycle (DNA content), proliferation (dye dilution), reporter expression and sorting purity.

## How to read it, step by step
1. **Read the axes: which marker and fluorochrome is on each** (e.g., "CD8 BV421")? Note the scale. Biexponential or logicle scales show zero and negative values, so a population "below zero" is normal after compensation.
2. **Find the parent gate.** The % in a gate is relative to its parent, not to all cells. "60% CD69+" of CD8+ T cells of live singlets is different from 60% of everything. Trace the chain upward, usually in the gating strategy figure.
3. **Check where the gate line sits relative to the negative control.** It should be set on an FMO, an isotype, unstained or a biologically negative population, and the gate should be identical between conditions.
4. **Compare the same gate across conditions side by side.** Look at the shape of the cloud, not only the number. Is it a distinct positive population (bimodal) or a smear shifting across an arbitrary line? The latter makes "% positive" very sensitive to where the gate was drawn.
5. **For histograms, compare peak position (intensity) and shape**, and check whether the y-axis is normalised to mode (% of max), which hides absolute cell numbers.
6. **Look at event counts** (sometimes printed in the corner). A % from 200 events in a rare-population gate is noisy.
7. **Go to the quantification panel.** What is n (mice, donors, independent cultures), and are the representative plots consistent with the means?

## Required controls, and what's missing if they're absent
| Control | Purpose | If it's absent |
|---|---|---|
| Single-stained compensation controls | Correct spillover between fluorochromes | Spillover creates false double-positives and diagonal "smears" (Roederer 2001) |
| **FMO (fluorescence-minus-one)** | Positions gates in multicolour panels by showing spread from all other dyes | Gates for dim markers are arbitrary. Cossarizza et al. guidelines prefer FMOs to isotypes for gating |
| Isotype control | Estimates non-specific Fc binding. Debated, and not sufficient for gating | Usually fine to omit if FMO and Fc block are present |
| Viability dye | Dead cells bind antibodies non-specifically | "Positive" populations may be dead cells |
| Doublet discrimination (FSC-A vs FSC-H) | Excludes two cells counted as one | False double-positives (e.g., T cell–B cell conjugates looking CD3+CD19+) |
| Biological negative or positive control | Validates staining (unstimulated vs PMA/ionomycin, untransduced T cells) | No anchor for what "positive" means |
| Counting beads / absolute counts | Converts % to number of cells | "% increase" may be a decrease of other cells |

## Statistics and n conventions
- **n = independent biological samples** (mice, donors, independent transductions). Events or cells are not n.
- Percentages are bounded and often skewed. With n ≥ 5 per group, non-parametric tests or logit transformation are appropriate. Report the parent population for every %.
- MFI (median fluorescence intensity) is in arbitrary units that depend on instrument settings. Compare MFI only within one experiment and instrument setting, or normalise to a reference. Geometric mean and median are used, and the arithmetic mean is inappropriate for log data.
- MIFlowCyt asks for instrument, reagent, gating and data-analysis reporting, and FlowRepository deposition is increasingly expected.

## Common pitfalls and overclaims
- **% positive vs absolute number confusion.** If total CD45+ cells halve, a constant number of Tregs appears as a doubling in %.
- **Gates moved between conditions**, or drawn to cut through a continuous population.
- **Representative plot chosen from the extreme sample.**
- **"Marker+" claims from shifts of a few percent within the negative population's spread.**
- **Ignoring autofluorescence**, which is high in macrophages, tumour cells and tissue-derived cells, and creates false-positive dim populations.
- **Phenotype read as function.** PD-1+ is often called "exhausted", but PD-1 is also an activation marker. Exhaustion claims need co-markers (TIM-3, TOX) and functional assays.
- **CAR-T transduction efficiency reported without untransduced controls** stained with the same detection reagent.

## Vocabulary to expand
FSC / SSC (forward / side scatter) · event · gate · parent population · singlets (FSC-A vs FSC-H) · live/dead dye · fluorochrome (FITC, PE, APC, BV421…) · compensation · spillover · spectral unmixing · FMO (fluorescence-minus-one) · isotype control · MFI (median fluorescence intensity) · biexponential/logicle scale · quadrant · histogram (% of max) · FACS (fluorescence-activated cell sorting) · CyTOF (mass cytometry) · annexin V / PI · CFSE/CTV dilution · Fc block · CD markers (cluster of differentiation).

## Example callout script
> ① Each dot is a single cell. Left to right is the amount of CD8, and bottom to top is the amount of the activation marker CD69.
> ② These cells were already filtered to live, single T cells. The gating strategy in Supplementary Fig. 2 shows how.
> ③ The gate line is set using the "FMO" control on the far left: cells stained with everything except CD69. Anything above that line counts as CD69-positive.
> ④ Control on the left: 8% of CD8 cells are in the top-right box. Treated on the right: 46%.
> ⑤ The upper cloud is clearly separate from the lower one, so the result doesn't depend on exactly where the line was drawn.
> ⑥ The bar plot in panel D shows the same measurement in 6 mice per group. The representative plots match the average.

## Plain-language one-liner
Each dot is one cell measured for two markers. Boxes count what share of cells is "positive", so check which control set the box and what larger group the percentage is out of.

## Sources
- Cossarizza A et al. (2019). Guidelines for the use of flow cytometry and cell sorting in immunological studies (second edition). *Eur J Immunol* 49:1457–1973. doi:10.1002/eji.201970107
- Lee JA et al. (2008). MIFlowCyt: the minimum information about a flow cytometry experiment. *Cytometry A* 73:926–930. doi:10.1002/cyto.a.20623
- Roederer M (2001). Spectral compensation for flow cytometry: visualization artifacts, limitations, and caveats. *Cytometry* 45:194–205. doi:10.1002/1097-0320(20011101)45:3<194::AID-CYTO1163>3.0.CO;2-C
- Maecker HT, Trotter J (2006). Flow cytometry controls, instrument setup, and the determination of positivity. *Cytometry A* 69:1037–1042. doi:10.1002/cyto.a.20333

## Real open-access example
- **Nat Commun 2026**, doi:10.1038/s41467-026-78312-3 (PMC13646262), **Fig. 1C (gating) and Fig. 4F–H**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13646262
- *What it shows (from the caption):* Gating strategy for lymphoid progenitors and T-ALL blasts: lymphocytes, then singlets, then live cells, then CD45dim sCD3−, then CD7+. Fig. 4F–H phenotypes tumour-infiltrating T cells by flow cytometry after CAR-T injection (n = 5 mice per group).
- *Apply this guide:* Trace each percentage back to its parent gate. Check that FMO or other negative controls set the gates.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
