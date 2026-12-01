---
id: volcano_plot
name: Volcano plot
family: omics
related: [ma_plot, heatmap, enrichment_plot, mass_spec]
areas: [bioinformatics, biotech]
---

# Volcano plot

## What it is
A scatter plot of a whole-genome (or whole-proteome) differential test. Each point is one gene, protein, metabolite, peptide or guide RNA. The **x-axis is effect size**, usually log2 fold change (log2FC) between two conditions: left means lower in the treated/mutant group, right means higher. The **y-axis is significance**, as −log10(p) or −log10(adjusted p), so higher means more significant. The cloud looks like an erupting volcano. Points passing both a fold-change cut-off (vertical dashed lines) and a significance cut-off (horizontal dashed line) are coloured, usually red for up and blue for down, and a handful are labelled by name.

## What question it answers
"Across thousands of features measured at once, which ones changed between condition A and B, in which direction, by how much, and how confidently?" It shows the **shape of the whole response**: a few strong hits, a broad shift, or nothing. It also places the authors' favourite genes within that response.

It doesn't show expression level (a highly significant gene may be barely expressed; see `ma_plot`), consistency across individual samples (see `heatmap`), or which biological processes are involved (see `enrichment_plot`).

## How to read it, step by step
1. **Read the axis titles and the legend to fix the direction of the comparison.** "log2FC (KO/WT)" means right = higher in KO. Many papers never say which group is the numerator. If the legend doesn't say, flag it.
2. **Check whether y is the raw p or the adjusted p (FDR, padj, q).** With raw p and about 20,000 genes, roughly 1,000 points would pass p < 0.05 by chance alone.
3. **Find the threshold lines** and read their values. Common ones are |log2FC| > 1 (2-fold) and padj < 0.05. Thresholds are arbitrary, so ask whether the conclusions hold if they shift.
4. **Look at the overall shape.**
   - Symmetric with a few outliers: a targeted effect.
   - Strongly lopsided, with most hits on one side: global repression or activation, or a normalisation problem.
   - A tall narrow column near x = 0: many tiny but "significant" changes, typical of very high n or very deep sequencing.
   - Nothing above the line: no detectable change, which is not proof of no change.
5. **Count the hits.** The legend or the coloured counts ("312 up, 98 down") give the scale of the response. Compare it with the number of features tested.
6. **Find the labelled genes.** Are they the most significant points, or hand-picked to fit the story? Points labelled near the threshold edge are weaker than they look.
7. **Look for the manipulated gene itself.** In a knockout or knockdown it should sit far left, which is an internal positive control. In an overexpression it should sit far right.
8. **Check the edges.** Points piled at a flat ceiling usually mean the p-value hit numerical zero and was capped. Points with huge |log2FC| but modest significance are usually low-count genes with unstable ratios.

## Required controls, and what's missing if they're absent
- **Biological replicates per group (≥ 3), with the replicate structure stated.** Without replicates there's no valid p-value, and the y-axis is meaningless.
- **Multiple-testing correction** (Benjamini–Hochberg FDR is standard). Without it, the significance threshold isn't credible.
- **Sample-level QC shown elsewhere** (a PCA or sample-correlation heatmap). It shows the groups separate on the expected variable and not on batch. A volcano can't reveal a batch confound.
- **For single-cell data, a pseudobulk or mixed-model test.** Treating each cell as a replicate produces thousands of false positives (Squair et al. 2021), and the volcano then looks spectacular for the wrong reason.
- **An independent validation** (qPCR, Western blot, a second cohort) for the genes the story rests on.

## Statistics and n conventions
- **n is the number of independent biological samples per group** (animals, patients, independent cultures), never cells or reads.
- The test is usually a negative-binomial GLM (DESeq2, edgeR) or limma-voom for RNA-seq, moderated t-tests (limma) for proteomics or arrays, and MAGeCK-style statistics for CRISPR screens.
- **Fold changes are often shrunk** (DESeq2 lfcShrink, apeglm), which pulls noisy low-count genes towards 0. The legend should say whether they are.
- The x-axis is log2: 1 = 2-fold, 2 = 4-fold, 0.58 ≈ 1.5-fold. The y-axis is −log10: 2 means p = 0.01, 10 means p = 1e-10.
- A gene can have a tiny p and a small fold change (high n, low noise) or a large fold change and a non-significant p (noisy, low counts). The two cut-offs are there to filter both extremes.

## Common pitfalls and overclaims
- **"Significant" read as "biologically important".** A 1.2-fold change with padj = 1e-30 may be real but trivial.
- **Labelling only the genes that fit the narrative.** Ask what the top 10 by significance are. They are often more informative than the labelled ones.
- **Raw p-values on the y-axis with a p < 0.05 line.** This is common in proteomics figures and essentially uncorrected.
- **Cells treated as replicates in scRNA-seq** (pseudoreplication at genome scale). Squair et al. 2021 showed that single-cell-level tests systematically prefer highly expressed genes and produce false discoveries, and that pseudobulk methods perform better.
- **Hits away from zero read as a "signature" without checking that it replicates** in an independent cohort or a held-out set.
- **Absence of a hit read as absence of an effect.** Low-expressed genes are underpowered.
- **The direction confused.** If "down in KO" is plotted on the right because the ratio was WT/KO, every downstream interpretation flips.

## Vocabulary to expand
log2 fold change (log2FC) · −log10(p) · p-value vs adjusted p (padj, FDR, q-value) · Benjamini–Hochberg · differentially expressed genes (DEGs) · DESeq2 / edgeR / limma · shrinkage (lfcShrink, apeglm) · pseudobulk · counts per million (CPM) · base mean · up-regulated/down-regulated · threshold / cut-off · numerator vs denominator (reference level).

## Example callout script
> ① Each dot is one gene, about 18,000 in total. Further right means higher in the knockout. Further left means lower.
> ② Height is how confident the test is. Every 1 unit up is 10 times more confident. The dashed horizontal line is the cut-off after correcting for testing thousands of genes at once.
> ③ Red dots on the right are 412 genes significantly up in the knockout. Blue dots on the left are 87 genes down. So the main effect is genes switching *on*.
> ④ The isolated dot far left at the top is the knocked-out gene itself. Seeing it there confirms the knockout worked.
> ⑤ The authors labelled five genes on the right. Three are among the most extreme points, and two sit just over the line, so they're weaker.
> ⑥ Most red dots sit between 1 and 2 on the x-axis, which means 2- to 4-fold changes. These are moderate changes, not switches.

## Plain-language one-liner
Every dot is a gene. Further left or right means a bigger change, higher means more certain, and the coloured dots in the top corners are the confident, sizeable changes the paper builds on.

## Field notes from the corpus
From ReTeach Paper's own corpus reads (see ../bioinformatics/REPORT.md §2b).
- In single-cell papers, the unit of replication decides everything. Tests on individual cells produce towering −log10 p driven purely by the number of cells (COVID atlas Fig 5A in the bioinformatics deep reads).

## Sources
- Li W (2012). Volcano plots in analyzing differential expressions with mRNA microarrays. *J Bioinform Comput Biol* 10:1231003. doi:10.1142/S0219720012310038
- Love MI, Huber W, Anders S (2014). Moderated estimation of fold change and dispersion for RNA-seq data with DESeq2. *Genome Biol* 15:550. doi:10.1186/s13059-014-0550-8
- Benjamini Y, Hochberg Y (1995). Controlling the false discovery rate: a practical and powerful approach to multiple testing. *J R Stat Soc B* 57:289–300. doi:10.1111/j.2517-6161.1995.tb02031.x
- Squair JW et al. (2021). Confronting false discoveries in single-cell differential expression. *Nat Commun* 12:5692. doi:10.1038/s41467-021-25960-2
- Zhu A, Ibrahim JG, Love MI (2019). Heavy-tailed prior distributions for sequence count data: removing the noise and preserving large differences (apeglm). *Bioinformatics* 35:2084–2092. doi:10.1093/bioinformatics/bty895

## Real open-access example
- **Cell Rep 2026**, doi:10.1016/j.celrep.2026.117418 (PMC13366903), **Figure 4B–E**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13366903
- *What it shows (from the caption):* Volcano plots of differentially expressed genes for pairwise comparisons. The thresholds stated in the caption are log2FC > 1 or < −1 and p < 0.05.
- *Apply this guide:* The caption gives p < 0.05, not an adjusted p. Check the methods for whether FDR correction was applied before counting 'DEGs'.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
