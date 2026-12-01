---
id: crispr_screen
name: Pooled CRISPR / genetic screen ranking
family: cell_mol_assays
related: [crispr_editing_outcome, volcano_plot, enrichment_plot, viability_proliferation]
areas: [biotech, bioinformatics]
---

# Pooled CRISPR / genetic screen ranking

## What it is
A population of cells is transduced with a library of thousands of guide RNAs (sgRNAs), typically 3 to 10 per gene for 1,000 to 20,000 genes, at **low MOI**, so most cells get one guide. The cells are then put under a selection: proliferation over time, a drug, sorting on a fluorescent reporter, or in vivo tumour growth. Guide abundance is counted by sequencing before and after. The core figures are:
- **A rank plot**: genes ordered by score (e.g. MAGeCK RRA score, log2 fold change, BAGEL Bayes factor, CRISPR score) on the x-axis, with hits labelled at the tails.
- **A volcano-style plot**: gene-level log2FC vs −log10(p or FDR).
- **Guide-level plots**: the individual sgRNAs for a top gene, as dots or lines, showing they agree.
- **A comparison scatter**: gene scores in condition A vs B (e.g. drug vs vehicle), with hits off the diagonal.
- **QC panels**: read-count distributions, replicate correlation, and separation of essential vs non-essential gene controls (ROC/PR or density plots).

Variants include knockout (Cas9), CRISPRi (dCas9-KRAB), CRISPRa, base-editor tiling screens, and single-cell readout screens (Perturb-seq).

## What question it answers
"Which genes, when perturbed, change the phenotype under this selection?" Negative selection (dropout) finds genes needed for fitness or survival under the condition. Positive selection (enrichment) finds genes whose loss confers resistance or an advantage. It's a **hypothesis-generating** experiment, and the deliverable is a ranked list.

## How to read it, step by step
1. **Establish the selection and comparison.** What was compared to what: final vs plasmid or day 0 (fitness), drug vs DMSO at the same time point (drug-specific), sorted high vs low bins (reporter)? The comparison defines what a "hit" means.
2. **Check the direction.** Negative scores usually mean depleted (dropout). Confirm with the axis label.
3. **Look at the QC before the hits.**
   - Library representation: the coverage, meaning cells per guide, should be maintained at about 200 to 500× or more.
   - Replicate correlation of gene scores.
   - Whether known core-essential genes (ribosomal, proteasome, RNA polymerase) separate from non-essential ones. If essential genes don't drop out in a fitness screen, the screen didn't work.
4. **Read the ranked list's tails.** How many genes pass the FDR threshold? Are the top hits biologically coherent (members of one complex or pathway)? Coherence is a strong sign of a real signal.
5. **For the highlighted hit, check the guide-level data.** Do most of its sgRNAs agree, or is the gene score driven by one guide? One-guide hits are often off-target or artefacts.
6. **In drug screens, separate drug-specific hits from general fitness genes.** A gene that drops out in both drug and DMSO arms is a fitness gene, not a drug modifier.
7. **Find the validation figure**: individual knockouts with 2+ independent guides, ideally a rescue with a guide-resistant cDNA, and a different cell line or model.

## Required controls, and what's missing if they're absent
| Control | Why it matters | If it's absent |
|---|---|---|
| Non-targeting and safe-targeting guides | Null distribution. Safe-targeting (cutting non-genic sites) controls for DNA-damage toxicity, which non-targeting doesn't | p-values and hit calls lack a proper null |
| Core-essential / non-essential reference genes (e.g. the Hart et al. gold-standard sets) | Shows the screen's dynamic range | Unknown sensitivity. Negative results are uninterpretable |
| Coverage and low MOI stated (~0.3) | Prevents bottlenecking and multiple guides per cell | Random drift masquerades as selection |
| Early reference sample (plasmid/day 0) sequenced | Baseline guide abundances | Fold changes uncertain |
| Biological replicate screens (independent transductions) | Reproducibility | Single-replicate rankings are noisy |
| Copy-number correction in cancer lines (CERES, CRISPRcleanR) | Guides targeting amplified regions kill cells through multiple DNA breaks, independent of gene function (Aguirre et al. 2016; Munoz et al. 2016) | Amplified-region genes appear as false "essential" hits |
| Arrayed validation with independent guides + rescue | Confirms gene-level causality | A hit is a candidate, not a finding |

## Statistics and n conventions
- n = independent screen replicates (often 2 to 3), **not** guides. Guides are pseudo-replicates of a gene, aggregated by a gene-level statistic: MAGeCK robust rank aggregation, BAGEL Bayes factors, or mean/median guide LFC with a permutation null.
- Expect FDR control (Benjamini–Hochberg or a permutation-based q). The legend should state the threshold and the number of hits.
- Screen performance is often summarised by recall of reference essentials at a fixed false-discovery rate, or by precision–recall AUC.
- Effect sizes (log2FC) depend on duration (population doublings), selection strength and coverage, so they're comparable within a screen, not across screens.

## Common pitfalls and overclaims
- **Ranking ≠ validation.** "Gene X is required for Y" from a screen hit alone is an overclaim.
- **Hits driven by a single guide.**
- **Copy-number and DNA-damage artefacts** in cancer cell lines, and **p53-dependent toxicity** of Cas9 cutting in p53-wild-type cells, which biases against detecting some hits.
- **Bottlenecking** (too few cells per guide at transduction or passaging, or in vivo) creating random "hits". This is especially severe in in-vivo screens with few founder cells per tumour.
- **Fitness confounding in drug screens.** Strong fitness genes drop out regardless of drug.
- **Library coverage claims ignoring incomplete knockout.** In-frame indels and inefficient guides cause false negatives, so "not a hit" ≠ "not involved".
- **Cherry-picking a mid-ranked gene** that fits the story while ignoring stronger hits.
- **Over-generalising from one cell line.** Essentiality is highly context-dependent (Hart et al. 2015).

## Vocabulary to expand
sgRNA / guide · library (Brunello, GeCKO, TKOv3) · pooled vs arrayed screen · MOI (multiplicity of infection) · coverage / representation · negative selection (dropout) / positive selection (enrichment) · essential gene · fitness gene · log2 fold change · MAGeCK (RRA, MLE) · BAGEL (Bayes factor) · CERES / Chronos · DepMap · non-targeting / safe-targeting control · CRISPRi / CRISPRa · Perturb-seq · population doublings · bottleneck · hit · validation · rescue.

## Example callout script
> ① Every dot is one gene, about 19,000, ranked from most depleted (left) to most enriched (right) after 14 days of drug treatment compared with DMSO.
> ② The grey cloud in the middle is genes that didn't matter. The non-targeting controls fall here too, which is the "no effect" reference.
> ③ On the left tail, the red dots are genes whose loss makes cells *more* sensitive to the drug. Three are subunits of the same complex, which is a good sign the result is real.
> ④ Panel C zooms in on the top gene: all 4 of its guides are depleted, not just one.
> ⑤ QC in Supplementary Fig. 1: essential genes like ribosomal proteins dropped out strongly in both arms, so the screen had the power to detect real effects.
> ⑥ This is a candidate list. Fig. 3 knocks out the top gene with two separate guides and adds it back, and that's where causality is tested.

## Plain-language one-liner
They switched off thousands of genes at once, one per cell, and counted which cells thrived or died under the treatment. The genes at the extreme ends of the ranking are candidates, and they need individual follow-up.

## Sources
- Li W et al. (2014). MAGeCK enables robust identification of essential genes from genome-scale CRISPR/Cas9 knockout screens. *Genome Biol* 15:554. doi:10.1186/s13059-014-0554-4
- Hart T et al. (2015). High-resolution CRISPR screens reveal fitness genes and genotype-specific cancer liabilities. *Cell* 163:1515–1526. doi:10.1016/j.cell.2015.11.015
- Hart T, Moffat J (2016). BAGEL: a computational framework for identifying essential genes from pooled library screens. *BMC Bioinformatics* 17:164. doi:10.1186/s12859-016-1015-8
- Doench JG (2018). Am I ready for CRISPR? A user's guide to genetic screens. *Nat Rev Genet* 19:67–80. doi:10.1038/nrg.2017.97
- Aguirre AJ et al. (2016). Genomic copy number dictates a gene-independent cell response to CRISPR/Cas9 targeting. *Cancer Discov* 6:914–929. doi:10.1158/2159-8290.CD-16-0154
- Munoz DM et al. (2016). CRISPR screens provide a comprehensive assessment of cancer vulnerabilities but generate false-positive hits for highly amplified genomic regions. *Cancer Discov* 6:900–913. doi:10.1158/2159-8290.CD-16-0178
- Meyers RM et al. (2017). Computational correction of copy number effect improves specificity of CRISPR–Cas9 essentiality screens in cancer cells (CERES). *Nat Genet* 49:1779–1784. doi:10.1038/ng.3984
- Bock C et al. (2022). High-content CRISPR screening. *Nat Rev Methods Primers* 2:8. doi:10.1038/s43586-021-00093-4

## Real open-access example
- **Cell Rep 2025**, doi:10.1016/j.celrep.2025.116361 (PMC12594101), **Figures 1 and 3D**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC12594101
- *What it shows (from the caption):* A genome-wide Brunello sgRNA screen in mOrange knock-in reporter cells, FACS-sorted for activators and repressors of OCAB expression. Fig. 3D shows the top 25 activators ranked by RRA score.
- *Apply this guide:* Check library coverage and sort-bin gates, how many guides per gene agree, and which hits were validated with individual sgRNAs.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
