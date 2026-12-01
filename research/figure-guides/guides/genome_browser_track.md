---
id: genome_browser_track
name: Genome browser tracks (ChIP/ATAC/RNA coverage)
family: omics
children: [metaplot_profile]
related: [heatmap, hic_contact_map, crispr_editing_outcome]
areas: [bioinformatics, biotech]
---

# Genome browser tracks (ChIP/ATAC/RNA coverage)

## What it is
A screenshot-style panel from IGV, the UCSC Genome Browser, pyGenomeTracks or similar. A **genomic coordinate runs left to right** (e.g. "chr7:27,100,000–27,250,000, hg38"), and **stacked horizontal tracks** show the sequencing signal over that window: read coverage from ChIP-seq (a transcription factor or histone mark), CUT&RUN/CUT&Tag, ATAC-seq (open chromatin), RNA-seq (transcription, sometimes split by strand), bisulfite (methylation) or conservation. Each track has its own y-axis range, usually printed in brackets at the top left ("[0–45]"). At the bottom sits the **gene model**: exons as thick blocks, introns as thin lines with arrowheads showing strand. Peak calls may appear as small bars under a track, and highlighted vertical boxes mark the region the authors want you to look at (an enhancer, a deleted element, a promoter).

## What question it answers
"At this specific locus, is there signal (binding, accessibility, transcription) in condition A, and does it change in condition B?" It's the **anecdote**: one or a few loci chosen to illustrate a genome-wide claim, or to show the direct evidence for a single regulatory element that the rest of the paper manipulates.

It does not, on its own, show that the change is general, reproducible or significant. That requires genome-wide metaplots, heatmaps and differential peak statistics (`metaplot_profile`, `heatmap`).

## How to read it, step by step
1. **Read the coordinates, the window size and the genome build.** 5 kb (one promoter) and 2 Mb (a whole TAD with many genes) are very different stories. hg19 vs hg38 or mm10 vs mm39 matters if you want to look the locus up yourself.
2. **Find the gene model and its strand.** Where is the transcription start site (TSS)? Is the highlighted element at the promoter, in an intron, or 50 kb away in an intergenic region? Which genes are nearby? "Enhancer of gene X" is often just "the nearest gene".
3. **Read each track's label** (assay, target, condition, replicate) **and its y-axis range.** This is the single most important step. If the tracks are **autoscaled**, each has its own maximum, so a track with tiny noise is stretched to look as tall as a real peak. Comparisons between conditions are only valid when tracks are **group-scaled to the same range**. Look for identical bracketed ranges.
4. **Find the control track**: input DNA, IgG or a no-antibody sample for ChIP and CUT&RUN, a knockout of the target for TF binding, or a no-Tn5/naked-DNA control for ATAC. A "peak" that also appears in input is open chromatin, copy number or a mappability artefact, not binding.
5. **Compare the condition tracks at the highlighted region**, then look at the flanks. Is the signal change local (the peak shrinks) or global (the entire track is lower, which suggests a normalisation or depth difference)?
6. **Check for replicates.** Are both replicates shown, or one "representative" or merged track? Merged tracks hide disagreement between replicates.
7. **Look at what normalisation the y-axis is in** (raw counts, CPM/RPM, RPKM/RPGC, fold-over-input, spike-in-normalised). If a mark is globally lost (e.g. after a histone-methyltransferase inhibitor), only spike-in normalisation can show it. Read-depth normalisation will re-inflate the remaining signal (Orlando et al. 2014).
8. **Then go to the genome-wide panel.** Does the metaplot or the differential-peak count show the same thing at thousands of sites? If the paper offers only browser shots, the general claim is unsupported.

## Required controls, and what's missing if they're absent
| Control | Why it matters | If it's absent |
|---|---|---|
| Input / IgG / no-antibody track at the same locus | Separates real enrichment from open chromatin, copy number and sonication bias | "Binding" can't be distinguished from background (Landt et al. 2012) |
| Antibody validation (KO/degron of the target, or a second antibody) | Proves the peaks belong to the target | Cross-reactive or "hyper-ChIPable" sites appear as peaks |
| ≥ 2 biological replicates, shown or with reproducibility statistics (IDR) | ENCODE standard for calling reproducible peaks | A single track may be noise |
| Same y-axis range across compared tracks | Makes visual comparison valid | Autoscaling invents or hides differences |
| Spike-in or other global normalisation when global changes are expected | Detects global loss or gain | Global effects are normalised away, or local effects are exaggerated |
| Blacklist filtering | Removes artefact-prone regions (satellite repeats, rDNA, high-signal regions) | Some of the most dramatic-looking "peaks" in the genome are artefacts (Amemiya et al. 2019) |
| Mappability / repeat annotation track | Shows regions where short reads can't map uniquely | Apparent "loss of signal" may just be unmappable sequence |

## Statistics and n conventions
- A browser track has **no statistics**. It is one locus from one or two samples.
- **n = biological replicates** (independent cultures, animals, donors). Peak calling (MACS2/3, SEACR) gives per-peak p/q-values. Differential binding (DiffBind, csaw, DESeq2 on peak counts) needs replicates per condition.
- Genome-wide support comes from **metaplots/heatmaps around a set of regions** (e.g. ±3 kb of all TSSs or all peaks), which should be **defined independently** of the comparison shown. Otherwise the selection is circular.
- The legend should state: the build, normalisation, smoothing/bin size, whether tracks are merged or individual replicates, and the y-axis scaling.

## Common pitfalls and overclaims
- **Cherry-picked loci.** Authors choose the cleanest example from thousands. Ask what fraction of sites behave this way.
- **Autoscaled tracks** making a 3-read bump look identical to a 300-read peak, or hiding a real decrease.
- **Global normalisation artefacts** read as locus-specific biology, in both directions.
- **"Bound" read as "regulated".** Binding at a locus doesn't show the factor controls that gene. That needs perturbation (deletion of the element, CRISPRi, degron) plus expression readout.
- **"Enhancer for gene X" by proximity.** Enhancers often skip the nearest gene. Contact data (Hi-C, Micro-C, HiChIP) or CRISPRi tiling are the evidence.
- **Peaks called on one replicate, or peak calls shown without the underlying signal.** Thresholded calls exaggerate presence versus absence.
- **Copy-number differences** between cell lines (common in cancer lines) produce "differential binding" across an amplified region.
- **Strand ignored** in RNA-seq tracks, making antisense or neighbouring-gene transcription look like the gene of interest.

## Vocabulary to expand
ChIP-seq (chromatin immunoprecipitation sequencing) · CUT&RUN / CUT&Tag · ATAC-seq (assay for transposase-accessible chromatin) · input / IgG control · peak · peak calling (MACS2) · IDR (irreproducible discovery rate) · coverage / signal track · bigWig · CPM / RPM / RPKM / RPGC (normalised read counts) · spike-in normalisation · fold-over-input · autoscale / group autoscale · genome build (hg38, mm10) · TSS (transcription start site) · promoter / enhancer · H3K27ac, H3K4me3, H3K27me3 (histone marks) · blacklist · mappability · gene model · strand.

## Example callout script
> ① Left to right is a 60 kb stretch of chromosome 8 in the human genome (hg38). The gene MYC is drawn at the bottom, pointing right.
> ② Each grey or coloured row is one experiment. The number in brackets is that row's height scale, and all rows here use the same scale, 0–50, so you can compare their heights directly.
> ③ The top row is the "input" control. It's flat, so any bump below it is real enrichment, not background.
> ④ The orange rows are the enhancer mark H3K27ac in two replicates of control cells. A tall peak sits about 20 kb upstream of MYC, in the shaded box.
> ⑤ The purple rows are the same mark after the drug, and the peak is almost gone in both replicates. That's the claim: the drug shuts off this enhancer.
> ⑥ This is one locus. Panel D averages 3,200 enhancers genome-wide and shows the same drop, which is the general evidence.

## Plain-language one-liner
A strip of DNA laid out left to right, with each row showing where an experiment found signal. Compare rows only when they share the same height scale and have a control row, and remember this is one hand-picked spot.

## Field notes from the corpus
From ReTeach Paper's own corpus reads (see ../bioinformatics/REPORT.md §2b).
- Gene-name labels on tracks are often only a few pixels high in the PMC image (FAN-C Fig 3O), so ReTeach Paper must read locus and gene labels from the caption or the source data, not by OCR.
- Arc tracks (enhancer–promoter links) encode direction and effect size in colour and width. Find the key before reading arcs (Fulco 2019 Figs 1–2).

## Sources
- Landt SG et al. (2012). ChIP-seq guidelines and practices of the ENCODE and modENCODE consortia. *Genome Res* 22:1813–1831. doi:10.1101/gr.136184.111
- Robinson JT et al. (2011). Integrative genomics viewer. *Nat Biotechnol* 29:24–26. doi:10.1038/nbt.1754
- Amemiya HM, Kundaje A, Boyle AP (2019). The ENCODE Blacklist: identification of problematic regions of the genome. *Sci Rep* 9:9354. doi:10.1038/s41598-019-45839-z
- Orlando DA et al. (2014). Quantitative ChIP-Seq normalization reveals global modulation of the epigenome. *Cell Rep* 9:1163–1170. doi:10.1016/j.celrep.2014.10.018
- Ramírez F et al. (2016). deepTools2: a next generation web server for deep-sequencing data analysis. *Nucleic Acids Res* 44:W160–W165. doi:10.1093/nar/gkw257
- Kent WJ et al. (2002). The human genome browser at UCSC. *Genome Res* 12:996–1006. doi:10.1101/gr.229102

## Real open-access example
- **Cell Rep 2026**, doi:10.1016/j.celrep.2026.117960 (PMC13728430), **Figure 6D**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13728430
- *What it shows (from the caption):* Genome browser view of the QKI locus showing PAX3::FOXO1 occupancy, H3K27ac and representative pRPA32-S33 ChIP-seq tracks under control and perturbation.
- *Apply this guide:* Check whether the paired tracks share a y-axis scale, and whether this single locus is backed by a genome-wide metaplot or heatmap.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
