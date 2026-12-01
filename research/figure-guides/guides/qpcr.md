---
id: qpcr
name: RT-qPCR relative expression
family: cell_mol_assays
related: [bar_dot_plot, western_blot, volcano_plot]
areas: [biotech, neurobiology]
---

# RT-qPCR relative expression

## What it is
RNA is reverse-transcribed to cDNA, and a specific target is amplified with fluorescence measured each cycle. The **Ct (or Cq)** is the cycle at which the signal crosses a threshold. More starting template means an earlier crossing, so a lower Ct. Each cycle is roughly a doubling, so **1 Ct ≈ 2-fold**. Papers almost never show amplification curves. They show a **bar or dot plot of "relative mRNA expression"**, with control set to 1, computed by the **2^−ΔΔCt** method: target Ct minus reference-gene Ct (ΔCt), relative to the control group (ΔΔCt). Variants include absolute copy numbers from a standard curve, % of input (ChIP-qPCR), and genomic DNA qPCR (copy number, vector genomes).

## What question it answers
"Does the mRNA level of gene X change between conditions?" It's typically used to validate RNA-seq hits, confirm a knockdown or overexpression, or measure a handful of marker genes. It measures **transcript abundance only**, not protein, not activity, and not which cells changed in a mixed tissue.

## How to read it, step by step
1. **Read the y-axis**: "relative mRNA" or "fold change", normalised to which group (= 1) and to which reference gene(s)? The legend or methods should name them (e.g. *Gapdh*, *Actb*, *Rplp0*, *18S*, or the geometric mean of several).
2. **Check the axis scale.** Fold changes are ratios and belong on a **log scale**. On a linear axis a 4-fold increase looks huge, and a 4-fold decrease (0.25) looks small, though they're symmetric.
3. **Look at the control group's spread.** If every control point sits exactly at 1.0, each experiment was normalised to its own control. The control variance has been erased, and the statistics are inflated.
4. **Compare the target bar to control and estimate the fold change.** Changes under about 1.5-fold are within the noise of many qPCR set-ups, especially for low-abundance targets.
5. **Check the n type.** Independent biological samples (animals, cultures) or technical triplicate wells? Technical replicates measure pipetting, not biology.
6. **For knockdown validation, check the remaining level** (e.g. "80% knockdown") and whether the primers sit in a region that would detect a truncated or NMD-escaping transcript.
7. **Ask whether a protein-level confirmation exists.** mRNA and protein often don't change in proportion.

## Required controls, and what's missing if they're absent
| Control | Why it matters | If it's absent |
|---|---|---|
| **Validated reference genes**, stable across *these* conditions (ideally ≥ 2, geNorm/NormFinder) | ΔΔCt assumes the reference doesn't change | If treatment changes *Gapdh*, every fold change is wrong. Vandesompele et al. 2002 showed single-reference normalisation can be badly off |
| **Primer efficiency** (standard curve, 90 to 110%) and a single melt-curve peak | ΔΔCt assumes about 100% efficiency for both target and reference | Efficiency differences distort fold changes, increasingly so at large ΔCt |
| **No-RT control** | Detects genomic DNA contamination | Signal may be gDNA, especially for single-exon genes or primers that don't span introns |
| **NTC (no-template control)** | Detects contamination and primer-dimers | Late Cts may be artefacts |
| **RNA quality/quantity** (RIN, A260/280, equal input) | Degraded RNA biases 3′ vs 5′ amplicons | Differences may reflect RNA quality |
| Primer sequences, amplicon size, Cq values reported | Reproducibility (MIQE) | Results can't be assessed or reproduced |

## Statistics and n conventions
- **n = biological replicates.** Technical triplicate wells are averaged first and are never n.
- **Do statistics on ΔCt (log scale) values**, not on 2^−ΔΔCt fold changes. ΔCt is approximately normal, and fold changes are skewed.
- **Ct > 35** (and often > 32 for low-input samples) is near the single-molecule and stochastic range. Those values are unreliable, and "detected" vs "not detected" calls there are weak.
- Report the raw Cq ranges for target and reference. A target at Ct 34 is near the limit and noisy, while one at Ct 22 is robust.
- MIQE (Bustin et al. 2009) is the reporting standard. Most papers fall short. Taylor et al. (2019) give a practical checklist.

## Common pitfalls and overclaims
- **Unvalidated single reference gene**, especially *Gapdh* or *Actb* in metabolic, hypoxia, proliferation or differentiation experiments, where these genes change.
- **Controls all set to 1** and then tested against the treated group with a t-test.
- **Technical replicates presented as n.**
- **Fold changes on a linear axis** making decreases look trivial.
- **"Gene X is upregulated" from 1.3-fold changes** at Ct 33.
- **mRNA read as protein or function.**
- **Bulk-tissue qPCR interpreted cell-type specifically.** A change may be a shift in cell composition (more microglia) rather than per-cell expression.
- **Knockdown "validated" by qPCR alone** when the primers detect a transcript that is made but not translated, or the reverse.

## Vocabulary to expand
RT-qPCR (reverse-transcription quantitative PCR) · Ct / Cq (threshold / quantification cycle) · ΔCt, ΔΔCt, 2^−ΔΔCt (Livak method) · reference / housekeeping gene · primer efficiency · standard curve · melt curve · SYBR Green vs TaqMan probe · no-RT control · NTC (no-template control) · gDNA contamination · RIN (RNA integrity number) · technical vs biological replicate · MIQE · geNorm / NormFinder · fold change · log2 scale.

## Example callout script
> ① The y-axis is how much of the gene's message (mRNA) there is, relative to control, which is set to 1.
> ② Each value was first adjusted against two "reference" genes that the authors checked don't change with treatment. This corrects for small differences in how much RNA went in.
> ③ Control dots spread around 1 (from 0.8 to 1.3). That's good, because it means the control's natural variation was kept.
> ④ The treated bar is around 4, so about 4 times more mRNA. On this log axis that's the same distance above 1 as a quarter would be below it.
> ⑤ Each dot is one mouse (n = 6). The three repeat wells per mouse were averaged first.
> ⑥ This shows the gene's message goes up. Fig. 3B checks whether the protein goes up too.

## Plain-language one-liner
This measures how much of a gene's message is in the sample compared with control. Check which "reference" genes it was scaled against, that each dot is a separate animal or culture, and that the change is big enough to trust.

## Sources
- Bustin SA et al. (2009). The MIQE guidelines: minimum information for publication of quantitative real-time PCR experiments. *Clin Chem* 55:611–622. doi:10.1373/clinchem.2008.112797
- Livak KJ, Schmittgen TD (2001). Analysis of relative gene expression data using real-time quantitative PCR and the 2^−ΔΔCT method. *Methods* 25:402–408. doi:10.1006/meth.2001.1262
- Vandesompele J et al. (2002). Accurate normalization of real-time quantitative RT-PCR data by geometric averaging of multiple internal control genes. *Genome Biol* 3:research0034. doi:10.1186/gb-2002-3-7-research0034
- Taylor SC, Nadeau K, Abbasi M, Lachance C, Nguyen M, Fenrich J (2019). The ultimate qPCR experiment: producing publication quality, reproducible data the first time. *Trends Biotechnol* 37:761–774. doi:10.1016/j.tibtech.2018.12.002

## Real open-access example
- **Cell Rep 2026**, doi:10.1016/j.celrep.2026.117994 (PMC13667912), **Figure 1C**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13667912
- *What it shows (from the caption):* Relative mRNA levels of IFNB, IFIT3 and ISG15 by qPCR in WT and FIS1-knockout cells after cGAMP treatment over time (n = 3, 2^−ΔΔCt).
- *Apply this guide:* Check which reference gene was used and whether it was validated, and whether n = 3 is biological replicates. Read fold changes on a log scale.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
