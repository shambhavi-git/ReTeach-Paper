---
id: heatmap
name: Heatmap (expression / clustered matrix)
family: omics
children: [correlation_matrix]
related: [volcano_plot, enrichment_plot, calcium_imaging, marker_dotplot]
areas: [bioinformatics, biotech, neurobiology]
---

# Heatmap (expression / clustered matrix)

## What it is
A matrix drawn as coloured tiles. Usually **rows are features** (genes, proteins, neurons, motifs) and **columns are samples** (replicates, conditions, time points, cells), or the reverse. Colour encodes a value, most often a **row-scaled z-score** of expression: blue/low to red/high, relative to that row's own mean. Dendrograms on the edges show hierarchical clustering. Annotation bars above the columns show condition, genotype or batch. In neuroscience, a very common variant is the **trial or neuron heatmap**: each row is a neuron's (or trial's) activity over time, sorted by response latency (see `calcium_imaging`).

## What question it answers
"Which features behave similarly across samples, and do the samples group by the variable of interest?" It shows **patterns of co-variation**: modules of genes going up together, consistency across replicates, and time-ordered programs. It is a pattern display, not a test.

## How to read it, step by step
1. **Read the colour bar.** What quantity is it (z-score, log2FC, log CPM, ΔF/F)? Is the scale symmetric around 0 (diverging, centred) or 0-to-max (sequential)? Where is it clipped (e.g. −2 to 2)? Values beyond the clip look identical.
2. **Find out whether rows are z-scored.** If they are, **you can't compare colours between rows.** A red tile for gene A and one for gene B only say both are above their own averages. The absolute expression may differ 1,000-fold.
3. **Read the column annotation bar** to see which columns are which condition. Then check that the replicates of each condition look alike, which shows within-group consistency.
4. **Check how the columns are ordered.** If they're ordered by clustering and the conditions separate cleanly, that's a strong result. If they're ordered by hand by condition, the separation is imposed, not discovered.
5. **Look at the row selection.** How were the genes chosen: the top 50 DEGs, a hand-picked pathway, all genes? A heatmap of genes *selected because they differ* between groups will always show the groups differing. That's circular, and it doesn't validate anything.
6. **Find the row clusters (modules)** and their labels. What links the genes in each block (an enrichment term, a time-of-peak)? The enrichment panel nearby should support any label.
7. **Look for outlier columns**, such as one replicate with the opposite pattern, and for batch structure, where columns cluster by the annotation for batch or sex rather than condition.

## Required controls, and what's missing if they're absent
- **Biological replicates shown as separate columns**, not averaged into one column per condition. Averages hide variability and make every pattern look clean.
- **A stated feature-selection criterion** and, ideally, the same genes shown in an independent dataset or held-out samples. Otherwise the separation is circular.
- **Clustering method and distance metric stated** (Euclidean vs 1 − Pearson, complete vs average linkage). Different choices give different trees.
- **Batch annotation shown** when samples were processed in batches. Otherwise, clusters may be batches.

## Statistics and n conventions
- The heatmap itself carries no p-values. Its statistical backing is the differential test used to select rows (FDR-corrected) and the n of biological samples per group.
- Clustering always produces clusters, even from noise. Dendrogram structure needs support (bootstrap such as pvclust, cluster stability, or consistency across datasets) before modules are called "programs".
- Z-scores are computed across the columns shown, so adding or removing a condition changes every colour.
- For neural-activity heatmaps, sorting neurons by peak time **on the same trials** that are displayed creates a spurious diagonal "sequence" from noise. Sort on half the trials and display the other half (cross-validated sorting).

## Common pitfalls and overclaims
- **Circular selection**: "these genes separate KO from WT" when they were chosen as DEGs between KO and WT.
- **Cross-row colour comparisons** under z-scoring.
- **Rainbow or red–green colour maps.** Rainbow colour maps are perceptually non-uniform, so they invent boundaries, and red–green maps are unreadable for about 8% of men. Diverging maps are for centred data only (Gehlenborg & Wong 2012).
- **A clipped colour scale hiding extreme values**, or a tiny range making noise look like a pattern.
- **Averaged columns presented as if they were the data.**
- **Modules named after one enriched term** without showing the enrichment statistics.
- **Diagonal "sequences" in neural heatmaps** from non-cross-validated sorting.

## Vocabulary to expand
z-score (row-scaled) · log2FC · CPM/TPM (counts / transcripts per million) · hierarchical clustering · dendrogram · linkage (complete, average, Ward) · distance metric (Euclidean, correlation) · k-means · module / gene program · colour bar / colour map (diverging, sequential, viridis) · annotation track · DEG · clipping · cross-validated sorting.

## Example callout script
> ① Each row is one gene, and each column is one mouse. The coloured strip on top tells you which group each mouse is in: grey for control, purple for mutant.
> ② Red means a gene is higher than its own average across these mice, and blue means lower. It doesn't tell you a gene is highly expressed overall.
> ③ The mice were grouped by the computer (see the tree on top), and the purple and grey columns split cleanly, so the mutant has a consistent effect.
> ④ But note these 200 genes were chosen because they differ between the groups, so a clean split is expected here. The independent evidence is the replication in panel F.
> ⑤ The genes fall into two blocks: the top block is up in mutants and the bottom block is down. Panel E shows the top block is enriched for inflammation genes.
> ⑥ One mutant (column 7) looks paler than the others, so the effect varies between animals.

## Plain-language one-liner
A colour grid where rows are genes and columns are samples. Look for blocks of colour that line up with the groups, and remember the colours usually compare each gene only with itself.

## Field notes from the corpus
From ReTeach Paper's own corpus reads (see ../bioinformatics/REPORT.md §2b).
- The scaling (row z-score vs scaled to each gene's maximum), the distance and the linkage are usually given only in the methods, never on the figure.
- In the bioinformatics deep reads, the colour-bar midpoint and range were the most common missing piece needed to read the colours.

## Sources
- Gehlenborg N, Wong B (2012). Points of view: Heat maps. *Nat Methods* 9:213. doi:10.1038/nmeth.1902
- Wilkinson L, Friendly M (2009). The history of the cluster heat map. *Am Stat* 63:179–184. doi:10.1198/tas.2009.0033
- Crameri F, Shephard GE, Heron PJ (2020). The misuse of colour in science communication. *Nat Commun* 11:5444. doi:10.1038/s41467-020-19160-7
- Kriegeskorte N, Simmons WK, Bellgowan PSF, Baker CI (2009). Circular analysis in systems neuroscience: the dangers of double dipping. *Nat Neurosci* 12:535–540. doi:10.1038/nn.2303
- Suzuki R, Shimodaira H (2006). Pvclust: an R package for assessing the uncertainty in hierarchical clustering. *Bioinformatics* 22:1540–1542. doi:10.1093/bioinformatics/btl117

## Real open-access example
- **Mol Cell 2026**, doi:10.1016/j.molcel.2026.01.025 (PMC13068139), **Figure 6C**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13068139
- *What it shows (from the caption):* Heatmap of the top 229 differentially expressed genes, ranked by |LFC × −log10(p)|, from RNA-seq in K562 cells across five comparisons.
- *Apply this guide:* These rows were selected because they differ, so a clean block pattern is expected (circular selection). Read the colour scale (z-score or LFC?) and look for replicate columns.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
