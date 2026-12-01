---
id: dimred_embedding
name: UMAP / t-SNE embedding
family: omics
related: [pca_plot, marker_dotplot, trajectory_pseudotime, cluster_composition, spatial_omics_map]
areas: [bioinformatics, neurobiology, biotech]
---

# UMAP / t-SNE embedding

## What it is
A 2D picture of high-dimensional data, typically single-cell RNA-seq: each dot is one cell (or nucleus), placed so that cells with similar expression profiles across thousands of genes end up near each other. The axes ("UMAP1/UMAP2", "tSNE_1/tSNE_2") have **no units and no meaning**. Dots are coloured by cluster, by cell type, by sample or condition, or by the expression of one gene (a "feature plot", grey to purple). In neuroscience you'll also see embeddings of neurons from Patch-seq, of neural activity, or of behavioural syllables.

## What question it answers
"What kinds of cells (or states) are in this sample, and how do the conditions populate them?" It's an **atlas map**: an orientation device that shows the discrete groups found by clustering and where a gene or a condition falls among them.

It does **not** answer how far apart two clusters are, how big a population is relative to another (blob area is not proportion), or whether a continuum is real. Those need other analyses.

## How to read it, step by step
1. **Read the colour key first.** Is colour cluster, annotated cell type, sample, condition or gene expression? The same embedding is often shown 3 to 4 times with different colourings. Treat them as one map with different overlays.
2. **Find the annotation logic.** Cluster labels like "Excitatory L2/3" come from marker genes. Find the companion dot plot or heatmap (`marker_dotplot`) that justifies each label. A cluster without markers shown is an assertion.
3. **Ignore the axes, distances between islands, and blob sizes.** In t-SNE and UMAP, local neighbourhoods are preserved reasonably well. Global distances and densities are not (Kobak & Berens 2019; Chari & Pachter 2023).
4. **When colour is condition or sample, ask whether the groups intermix within cell types.** Good batch integration shows them intermixed. Islands made of one sample suggest a batch effect or a genuinely condition-specific state, and the paper has to show which.
5. **For feature plots** (one gene's expression): note the colour scale's maximum. Many plots order dots so expressing cells are drawn on top, which makes rare expression look widespread.
6. **For split embeddings (control | treatment side by side)**, compare the occupancy of each cluster. Then look for the *quantified* version (cell-type proportions per sample with replicates; see `cluster_composition`). Visual impressions of "this cluster expands" are unreliable.
7. **Check the cell count and sample count** in the legend: "52,341 nuclei from 6 mice". The number of mice or donors is what statistical claims rest on.

## Required controls, and what's missing if they're absent
- **QC filtering stated** (minimum genes, mitochondrial fraction, doublet removal). Without it, clusters of dying cells or doublets get annotated as "novel states".
- **Batch correction/integration method and a demonstration that it worked** (intermixing coloured by sample). Without it, condition differences may be batch differences, especially if each condition was a separate 10x run.
- **Biological replicates per condition** (≥ 2 to 3 donors or animals). One sample per condition means no claim about condition effects can be tested.
- **Robustness of clusters** to resolution parameter, number of PCs and random seed. Fine subclusters often don't survive re-analysis.
- **Orthogonal validation** of new cell types or states: in situ (smFISH, RNAscope), immunostaining or sorted-population qPCR.

## Statistics and n conventions
- **Cells are not independent replicates.** Differential expression or abundance between conditions must use per-sample aggregation (pseudobulk) or mixed models, with n = donors/animals (Squair et al. 2021, Heumos et al. 2023).
- Cluster-proportion changes should be tested with methods that account for compositional data and replicate variability (scCODA, propeller, Milo), not with chi-square on pooled cell counts.
- UMAP/t-SNE are visualisations. **Clustering is done on the k-nearest-neighbour graph in PCA space, not on the 2D coordinates.** Claims should be traceable to the graph and clustering, not to how the picture looks.
- Parameters that change the picture: perplexity (t-SNE), n_neighbors and min_dist (UMAP), the number of PCs, and initialisation. The same data can look strikingly different.

## Common pitfalls and overclaims
- **"Cluster A is closer to B, so they're related"**: inter-cluster distance in UMAP is not interpretable. Use PAGA, correlation of cluster centroids or lineage tracing.
- **"This population expands 3-fold"** from blob size. Blob area reflects local density and the layout, not proportion.
- **"A continuous trajectory connects X to Y"** from a bridge of cells. Bridges can be doublets, cycling cells or an artefact of the layout (see `trajectory_pseudotime`).
- **New cell types based on one cluster at high resolution** with markers that are only quantitatively different.
- **Overplotting.** The last-drawn group hides the others, so condition comparisons in overlaid embeddings are biased by drawing order.
- **Ambient RNA contamination** making a marker appear in every cell type, for example haemoglobin or neuronal genes in glia clusters.
- **Treating single-cell resolution as making n large.** 50,000 cells from 2 mice is n = 2 for any between-mouse comparison.

## Vocabulary to expand
UMAP (uniform manifold approximation and projection) · t-SNE (t-distributed stochastic neighbour embedding) · embedding · cluster (Leiden, Louvain) · resolution · kNN graph · PCA / PCs · highly variable genes · normalisation · integration / batch correction (Harmony, scVI, Seurat CCA/RPCA) · doublet · ambient RNA · UMI (unique molecular identifier) · nucleus vs cell (snRNA-seq vs scRNA-seq) · feature plot · marker gene · annotation · pseudobulk · cell-type proportion · PAGA.

## Example callout script
> ① Each dot is one cell, about 40,000 from 4 mice. Cells with similar active genes sit close together. The axes have no units, so ignore them.
> ② The colours are cell types the authors identified. The labels come from the marker genes in panel C, so that's where to check them.
> ③ In the right-hand copy, the same cells are coloured by condition: grey for control, orange for injury. Within most groups they're mixed, so the samples were combined fairly.
> ④ One group, labelled "reactive astrocytes", is almost entirely orange. That's the paper's claim: a state that appears after injury.
> ⑤ Don't judge "how much bigger" from the blob. Panel E counts the proportion per mouse, and that's the evidence.
> ⑥ How far apart two islands sit on this map means nothing, so it doesn't show which cell types are related.

## Plain-language one-liner
A map where every dot is a cell and similar cells huddle together. Use it to see which kinds of cells are present and where a gene or condition shows up, but not to measure distances or sizes.

## Field notes from the corpus
From ReTeach Paper's own corpus reads (see ../bioinformatics/REPORT.md §2b).
- Benchmark papers plot every embedding twice, coloured by batch (should look mixed) and by cell type (should look separated). Read both rows (Tran 2020, Genome Biol, doi:10.1186/s13059-019-1850-9, Figs 2–19).
- Visual mixing is only qualitative. The quantitative verdict is in the companion metric figures (ASW, LISI, kBET).
- What the embedding was computed on matters. Log-normalised data can show a sequencing-depth gradient within clusters (sctransform, Hafemeister & Satija 2019, Fig 6a).

## Sources
- Becht E et al. (2019). Dimensionality reduction for visualizing single-cell data using UMAP. *Nat Biotechnol* 37:38–44. doi:10.1038/nbt.4314
- Kobak D, Berens P (2019). The art of using t-SNE for single-cell transcriptomics. *Nat Commun* 10:5416. doi:10.1038/s41467-019-13056-x
- Chari T, Pachter L (2023). The specious art of single-cell genomics. *PLoS Comput Biol* 19:e1011288. doi:10.1371/journal.pcbi.1011288
- Luecken MD, Theis FJ (2019). Current best practices in single-cell RNA-seq analysis: a tutorial. *Mol Syst Biol* 15:e8746. doi:10.15252/msb.20188746
- Heumos L et al. (2023). Best practices for single-cell analysis across modalities. *Nat Rev Genet* 24:550–572. doi:10.1038/s41576-023-00586-w
- Squair JW et al. (2021). Confronting false discoveries in single-cell differential expression. *Nat Commun* 12:5692. doi:10.1038/s41467-021-25960-2

## Real open-access example
- **Nat Biotechnol 2023**, doi:10.1038/s41587-023-01747-2 (PMC10713453), **Fig. 3b, c**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC10713453
- *What it shows (from the caption):* UMAP embedding of metacells coloured by iPSC line (b), by annotated cell type (c, top) and by time point (c, bottom).
- *Apply this guide:* This is the 'same map, different overlays' pattern. Use panel b to check that lines intermix within cell types before reading panel c.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
