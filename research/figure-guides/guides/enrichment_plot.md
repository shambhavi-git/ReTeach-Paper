---
id: enrichment_plot
name: Gene-set / pathway enrichment plot
family: omics
related: [volcano_plot, heatmap, network_graph, crispr_screen]
areas: [bioinformatics, biotech, neurobiology]
---

# Gene-set / pathway enrichment plot

## What it is
A panel that translates a list of genes (or proteins or metabolites) into named biological categories: Gene Ontology (GO) terms, KEGG or Reactome pathways, MSigDB Hallmark sets, cell-type markers. It comes in two families:
- **Over-representation analysis (ORA)**: take a *list* of hits (e.g. 400 up-regulated genes) and ask which categories are over-represented compared with a background. It's drawn as horizontal bars or dots: term names on the y-axis, −log10(FDR) or "gene ratio" on the x-axis, dot size = number of genes, colour = adjusted p.
- **Gene set enrichment analysis (GSEA)**: take *all* genes ranked by a statistic (e.g. log2FC) and ask whether a set's members are concentrated at the top or bottom. It's drawn as the classic **running-sum plot**: a green enrichment-score curve peaking early or late, a **barcode** of vertical ticks showing where set members fall in the ranking, and a ranked-metric strip below. It's summarised by the **NES** (normalised enrichment score) and FDR q.

Variants include enrichment maps (networks of overlapping terms), chord or cnet plots linking genes to terms, and bubble grids comparing several contrasts.

## What question it answers
"What kinds of biology does this gene list point to?" It turns hundreds of gene names into a handful of interpretable themes, such as "interferon response" or "synaptic vesicle cycle". It is **hypothesis-generating**: it says which categories are statistically over-represented, not that those processes are functionally altered.

## How to read it, step by step
1. **Find out which gene list went in.** Up-regulated, down-regulated, or both combined? From which comparison and with which thresholds? Combining up and down hides direction. ORA on "all DEGs" can't tell you whether a pathway is activated or suppressed.
2. **Identify the method (ORA or GSEA) and the database** (GO Biological Process / Molecular Function / Cellular Component, KEGG, Reactome, Hallmark) and its version.
3. **For ORA, find the background ("universe").** It should be the genes actually *detected* in the experiment, not the whole genome. Using all ~20,000 genes as background inflates enrichment for anything tissue-specific. A brain dataset will be "enriched" for synaptic terms just because brain genes were the only ones detectable (Timmons et al. 2015).
4. **Read the x-axis metric**: −log10(FDR) (confidence), gene ratio (fraction of the list in the term), or fold enrichment (observed/expected). Large terms reach tiny p-values with modest enrichment, while small terms can show huge fold enrichment from 3 genes.
5. **Check how many genes support each term** (dot size or count). A term "driven" by 4 genes is fragile, so look at which genes they are.
6. **Look for redundancy.** GO is a hierarchy, so "immune response", "immune system process", "defense response" and "response to virus" are largely the *same genes* counted repeatedly. Ten significant terms may be one signal. Prefer papers that collapse redundancy (REVIGO, simplifyEnrichment, enrichment maps).
7. **For GSEA, read the sign of the NES against the ranking direction.** A positive NES means the set is concentrated at the top of the ranked list, so you need to know whether the top is "up in KO" or "up in WT". Then look at the barcode: are the ticks tightly bunched at one end, or is the curve driven by a leading edge of a few genes?
8. **Ask how the terms shown were chosen.** "Top 10 by FDR" is honest. "Selected terms" means the authors curated what fits the story, so check the full table, usually in the supplement.

## Required controls, and what's missing if they're absent
- **An appropriate background universe** (expressed/detected genes, or all genes on the array or panel). Without it, enrichment reflects the tissue, not the perturbation.
- **Multiple-testing correction across all terms tested** (thousands of GO terms). Raw p < 0.05 across 10,000 terms guarantees hundreds of false hits.
- **Separate analyses for up- and down-regulated genes**, or a rank-based method that keeps direction.
- **Correction for selection bias in RNA-seq ORA.** Long and highly expressed genes are more likely to be called DE, so terms rich in long genes (neuronal, extracellular-matrix) are over-called. goseq corrects for gene length (Young et al. 2010).
- **Orthogonal validation** that the process is altered: a functional assay, protein-level data or a targeted readout. Without it, "pathway X is activated" is an annotation-level inference.

## Statistics and n conventions
- ORA uses a hypergeometric/Fisher's exact test per term. It treats genes as independent, which they aren't (co-regulated genes cluster in the same terms), so p-values are anti-conservative.
- **GSEA's phenotype permutation** (permuting sample labels) is preferred when n ≥ ~7 per group. **Gene-set permutation** (used with few samples or pre-ranked lists) ignores gene–gene correlation and is more liberal (Subramanian et al. 2005).
- The default GSEA significance threshold is FDR q < 0.25, which is permissive and intended for hypothesis generation. Many papers report it without saying so.
- **The n behind the enrichment is the n of the upstream differential analysis.** An enrichment built on DEGs from n = 2 per group inherits all that uncertainty.
- Reporting standards (Wijesooriya et al. 2022): name the tool and version, the database and version, the background, the correction method, and provide the full results table.

## Common pitfalls and overclaims
- **Storytelling from term names.** "Axon guidance" enriched in a T-cell dataset usually reflects semaphorins/plexins/integrins with immune roles, not axons. Always check the genes.
- **Wrong or missing background.** In a screen of 186 open-access articles, 95% of over-representation analyses either didn't use an appropriate background or didn't describe it, and 43% of analyses lacked multiple-testing correction (Wijesooriya et al. 2022).
- **"Pathway activated"** from ORA of an unsigned list. ORA can't show direction or activity.
- **Redundant terms counted as independent evidence** ("8 of the top 10 terms are immune").
- **Huge generic terms** ("cellular process", "metabolism") reported as findings.
- **Enrichment of a set that shares genes with the perturbation itself**, for example knocking out a ribosomal protein and finding "ribosome" enriched.
- **Gene length and expression bias** producing neuronal/ECM enrichments in any RNA-seq list.
- **Leading-edge genes over-interpreted.** A positive NES can be driven by a few extreme genes rather than a coordinated shift.

## Vocabulary to expand
gene set · Gene Ontology (GO: Biological Process / Molecular Function / Cellular Component) · KEGG · Reactome · MSigDB / Hallmark · over-representation analysis (ORA) · hypergeometric / Fisher's exact test · background / universe · gene ratio · fold enrichment · GSEA (gene set enrichment analysis) · ranked list · enrichment score (ES) · NES (normalised enrichment score) · leading edge · FDR q-value · term redundancy · REVIGO · enrichment map · clusterProfiler / g:Profiler / DAVID / Enrichr.

## Example callout script
> ① Each row is a group of genes known to work together, such as "response to interferon". The authors asked which groups are unusually common among the 380 genes that went *up* in infected cells.
> ② The bar length is the statistical confidence after correcting for testing thousands of groups. Further right is more confident.
> ③ The dot size is how many of the 380 genes belong to that group. The top term contains 42 of them.
> ④ Notice the top five rows are all versions of "immune/antiviral response". They largely share the same genes, so this is one signal, not five.
> ⑤ The comparison set was the 12,000 genes detected in these cells, not the whole genome, which is the correct choice.
> ⑥ This shows which kinds of genes changed, not that the antiviral machinery works better. Panel G tests that directly with a virus-replication assay.

## Plain-language one-liner
It sorts the changed genes into known job categories and shows which categories turn up more than chance would predict. It hints at what biology is involved but doesn't prove it.

## Sources
- Subramanian A et al. (2005). Gene set enrichment analysis: a knowledge-based approach for interpreting genome-wide expression profiles. *PNAS* 102:15545–15550. doi:10.1073/pnas.0506580102
- Reimand J et al. (2019). Pathway enrichment analysis and visualization of omics data using g:Profiler, GSEA, Cytoscape and EnrichmentMap. *Nat Protoc* 14:482–517. doi:10.1038/s41596-018-0103-9
- Timmons JA, Szkop KJ, Gallagher IJ (2015). Multiple sources of bias confound functional enrichment analysis of global -omics data. *Genome Biol* 16:186. doi:10.1186/s13059-015-0761-7
- Wijesooriya K, Jadaan SA, Perera KL, Kaur T, Ziemann M (2022). Urgent need for consistent standards in functional enrichment analysis. *PLoS Comput Biol* 18:e1009935. doi:10.1371/journal.pcbi.1009935
- Young MD, Wakefield MJ, Smyth GK, Oshlack A (2010). Gene ontology analysis for RNA-seq: accounting for selection bias. *Genome Biol* 11:R14. doi:10.1186/gb-2010-11-2-r14
- Huang DW, Sherman BT, Lempicki RA (2009). Bioinformatics enrichment tools: paths toward the comprehensive functional analysis of large gene lists. *Nucleic Acids Res* 37:1–13. doi:10.1093/nar/gkn923

## Real open-access example
- **Nat Commun 2026**, doi:10.1038/s41467-026-71196-3 (PMC13194984), **Fig. 2d–f**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13194984
- *What it shows (from the caption):* Over-representation analyses against KEGG (d), Reactome (e), and GO and WikiPathways (f).
- *Apply this guide:* Find the background gene set (universe) and the multiple-testing correction in the methods. Expect the same biology to appear several times under redundant term names.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
