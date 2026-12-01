"""Replace EXAMPLE_PLACEHOLDER in each guide with the chosen open-access example, and add corpus field notes.

Every example was chosen from the caption corpus (examples.jsonl / example_candidates.txt). The description
paraphrases only what the figure caption states; it was not checked against the image itself.
Usage: python -I fill_examples.py <guides_dir>
"""
import os
import sys

EX = {
    "western_blot": ("10.7554/eLife.112381", "PMC13716387", "Figure 4A, C", "eLife 2026",
        "Panel A is a Western blot with a Ponceau total-protein stain. Panel C is the densitometric quantification of n = 3 blots, shown as mean ± SD.",
        "Check that the Ponceau stain (total-protein normalisation) is on the same membrane, and that n = 3 means three independent lysates rather than three runs of one lysate."),
    "bar_dot_plot": ("10.1038/s41467-026-74904-1", "PMC13484472", "Fig. 5a", "Nat Commun 2026",
        "Representative images (left) with quantification (right) of PSVue+ PSD95 puncta in the thalamus after cortical injury or sham surgery. The caption reports ANOVA with asterisked p-values.",
        "Puncta are counted per image, but the experimental unit is the mouse. Check the legend for what n counts and whether points are images, cells or animals."),
    "fluorescence_microscopy": ("10.1038/s41593-021-00923-4", "PMC8553627", "Fig. 1b, e", "Nat Neurosci 2021",
        "Confocal immunofluorescence of cerebral organoid slices: CTIP2 (red), SOX9 (green) and MAP2 (grey), with and without DAPI. Panel e is 'representative of 3 biological replicates per group'. Panel b compares a single plane with an 8-plane projection.",
        "Read the channels one at a time. Use panel b to see how a maximum projection merges structures from different depths."),
    "histology_ihc": ("10.1038/s41467-026-77294-6", "PMC13623927", "Fig. 2a–n", "Nat Commun 2026",
        "Representative haematoxylin and eosin (H&E) images of embryonic organs at E17.5 after congenital virus infection, compared with controls.",
        "Match the anatomical level between infected and control sections before comparing them, and look for a blinded, scored quantification behind the word 'representative'."),
    "co_ip_pulldown": ("10.1038/s44318-026-00947-1", "PMC13774463", "Figure 2A (and Figure EV2B)", "EMBO J 2026",
        "Co-IP of endogenous USP28 with Golgiphagy receptors in HEK293T cells. EV2B maps the interaction with truncation mutants.",
        "Find the input lanes and the IgG (or empty-bead) control. Remember that a co-IP from lysate shows the proteins are in the same complex, not that they bind directly."),
    "qpcr": ("10.1016/j.celrep.2026.117994", "PMC13667912", "Figure 1C", "Cell Rep 2026",
        "Relative mRNA levels of IFNB, IFIT3 and ISG15 by qPCR in WT and FIS1-knockout cells after cGAMP treatment over time (n = 3, 2^−ΔΔCt).",
        "Check which reference gene was used and whether it was validated, and whether n = 3 is biological replicates. Read fold changes on a log scale."),
    "flow_cytometry": ("10.1038/s41467-026-78312-3", "PMC13646262", "Fig. 1C (gating) and Fig. 4F–H", "Nat Commun 2026",
        "Gating strategy for lymphoid progenitors and T-ALL blasts: lymphocytes, then singlets, then live cells, then CD45dim sCD3−, then CD7+. Fig. 4F–H phenotypes tumour-infiltrating T cells by flow cytometry after CAR-T injection (n = 5 mice per group).",
        "Trace each percentage back to its parent gate. Check that FMO or other negative controls set the gates."),
    "dose_response": ("10.1016/j.cell.2022.07.026", "PMC9789380", "Figure 3D", "Cell 2022",
        "Dose–response curve of the genetically encoded GRAB-HTR6 serotonin sensor expressed in HEK293T cells.",
        "Check that both plateaus are reached before trusting the EC50, and what n is: wells, coverslips or independent transfections."),
    "kaplan_meier": ("10.1038/s44318-026-00947-1", "PMC13774463", "Figure 5D, E", "EMBO J 2026",
        "Kaplan–Meier overall-survival curves for 86 patients stratified by USP28 (cut-off = 1.9) or TM9SF3 (cut-off = 1.1) expression.",
        "A good teaching case for the cut-off pitfall. Ask how the cut-offs of 1.9 and 1.1 were chosen and whether they were pre-specified. EV6 repeats the analysis in TCGA BRCA with a median cut-off (GEPIA), which is the fairer comparison."),
    "volcano_plot": ("10.1016/j.celrep.2026.117418", "PMC13366903", "Figure 4B–E", "Cell Rep 2026",
        "Volcano plots of differentially expressed genes for pairwise comparisons. The thresholds stated in the caption are log2FC > 1 or < −1 and p < 0.05.",
        "The caption gives p < 0.05, not an adjusted p. Check the methods for whether FDR correction was applied before counting 'DEGs'."),
    "heatmap": ("10.1016/j.molcel.2026.01.025", "PMC13068139", "Figure 6C", "Mol Cell 2026",
        "Heatmap of the top 229 differentially expressed genes, ranked by |LFC × −log10(p)|, from RNA-seq in K562 cells across five comparisons.",
        "These rows were selected because they differ, so a clean block pattern is expected (circular selection). Read the colour scale (z-score or LFC?) and look for replicate columns."),
    "dimred_embedding": ("10.1038/s41587-023-01747-2", "PMC10713453", "Fig. 3b, c", "Nat Biotechnol 2023",
        "UMAP embedding of metacells coloured by iPSC line (b), by annotated cell type (c, top) and by time point (c, bottom).",
        "This is the 'same map, different overlays' pattern. Use panel b to check that lines intermix within cell types before reading panel c."),
    "enrichment_plot": ("10.1038/s41467-026-71196-3", "PMC13194984", "Fig. 2d–f", "Nat Commun 2026",
        "Over-representation analyses against KEGG (d), Reactome (e), and GO and WikiPathways (f).",
        "Find the background gene set (universe) and the multiple-testing correction in the methods. Expect the same biology to appear several times under redundant term names."),
    "genome_browser_track": ("10.1016/j.celrep.2026.117960", "PMC13728430", "Figure 6D", "Cell Rep 2026",
        "Genome browser view of the QKI locus showing PAX3::FOXO1 occupancy, H3K27ac and representative pRPA32-S33 ChIP-seq tracks under control and perturbation.",
        "Check whether the paired tracks share a y-axis scale, and whether this single locus is backed by a genome-wide metaplot or heatmap."),
    "phylogenetic_tree": ("10.1371/journal.pbio.3001016", "PMC7751883", "Fig 1A", "PLoS Biol 2020",
        "Neighbour-joining tree of ACE2 proteins built in MEGA7, used to show that the SARS-CoV-2 binding site on ACE2 is highly variable across species.",
        "Check the support values (bootstrap) and the rooting. Don't read the left-to-right tip order as 'more or less evolved'."),
    "roc_benchmark": ("10.1038/s41467-026-71196-3", "PMC13194984", "Fig. 1e", "Nat Commun 2026",
        "ROC curves of model performance on an exposure-classification task under a small-sample setting (n = 2,000).",
        "Ask how train and test were split, what the class balance is (and so whether a PR curve is the better plot), and which baselines were run with tuned parameters."),
    "structure_model": ("10.7554/eLife.104906", "PMC13290226", "Figure 2A", "eLife 2026",
        "Cartoon representation of the AlphaFold-predicted structure of C-terminal residues 1485–1755 of CrIFT172, showing a U-box-like domain.",
        "This is a prediction, not an experimental structure. Look for the pLDDT and PAE colouring before trusting the domain boundaries or the orientation of the interface. For an experimental contrast, see Mol Cell 2026, doi:10.1016/j.molcel.2026.06.032, Figure 3B (cryo-EM density map at 3.82 Å)."),
    "crispr_screen": ("10.1016/j.celrep.2025.116361", "PMC12594101", "Figures 1 and 3D", "Cell Rep 2025",
        "A genome-wide Brunello sgRNA screen in mOrange knock-in reporter cells, FACS-sorted for activators and repressors of OCAB expression. Fig. 3D shows the top 25 activators ranked by RRA score.",
        "Check library coverage and sort-bin gates, how many guides per gene agree, and which hits were validated with individual sgRNAs."),
    "patch_clamp": ("10.1016/j.cell.2018.12.037", "PMC6424821", "Figure 6", "Cell 2019",
        "Whole-cell patch-clamp recordings of nucleus accumbens fast-spiking interneurons and medium spiny neurons during optogenetic stimulation of dCA1 ChR2-eYFP axons. EPSCs, EPSPs and IPSCs are reported.",
        "Read the scale bars (pA/mV and ms) instead of axes. Check cells per animal, and whether a short-latency response that TTX abolishes and TTX + 4-AP restores was shown before calling a connection monosynaptic."),
    "extracellular_spiking": ("10.1016/j.neuron.2025.09.012", "PMC7618225", "Figure 4", "Neuron 2025",
        "Dual-site tetrode ensemble recording of CA1 and CA3 principal cells, comparing firing responses to two classes of sharp-wave ripples (rasters and firing rates).",
        "Look for the unit isolation-quality metrics, how many units came from each animal, and whether the event classes were defined independently of the firing being compared."),
    "calcium_imaging": ("10.1016/j.cell.2023.03.025", "PMC10156177", "Figure 3", "Cell 2023",
        "In vivo two-photon calcium imaging (GCaMP) of Rbp4-Cre neurons, showing two phases of increased spontaneous activity. ROI-based traces are shown.",
        "Check how ROIs were defined, the neuropil correction, and whether 'active' neurons were selected on the same data later used to compare phases."),
    "behavior_assay": ("10.1016/j.neuron.2026.08.012", "PMC13592531", "Figures 4 and 6", "Neuron 2026",
        "Optogenetic activation of Drd2+ tail-of-striatum neurons drives freezing and avoidance without disrupting gross motor coordination (Fig. 4). Inhibition on interleaved trials of a discrimination task tests necessity (Fig. 6).",
        "This one does what the guide asks: it gives a motor control alongside the freezing result. Next, check the opsin-free (fluorophore-only) control group, blinding, and the n of mice per group."),
    "scatter_correlation": ("10.1371/journal.pbio.3004037", "PMC13638041", "Fig 5", "PLoS Biol 2026",
        "A scatter plot directly comparing age effects (partial R²) estimated in two independent developmental cohorts (HCPD and HBN), with Spearman correlation.",
        "Each point is a brain region, not a person, and neighbouring regions are not independent. Read the correlation as replication of a pattern, not as a test with n = number of regions."),
    "experimental_design_schematic": ("10.1523/JNEUROSCI.2121-25.2026", "PMC13783512", "Figure 6A", "J Neurosci 2026",
        "Schematic of the experimental timeline for chemogenetic inhibition of the hypothalamic orexin–mPFC pathway.",
        "Extract the timeline (virus, wait, CNO, test), the groups, and what is manipulated vs measured. Then check that the controls (DREADD-free + CNO) appear in the data panels."),
    "model_pathway_schematic": ("10.1038/s41467-026-77759-8", "PMC13680385", "Fig. 7i", "Nat Commun 2026",
        "A working model illustrating why histone ubiquitination, but not PAF15 ubiquitination, is critical for DNA maintenance methylation.",
        "Map each arrow to the panel that supports it, mark arrows that come only from prior literature, and flag any that are untested."),
}

FIELD_NOTES = {
    "dimred_embedding": [
        "Benchmark papers plot every embedding twice, coloured by batch (should look mixed) and by cell type (should look separated). Read both rows (Tran 2020, Genome Biol, doi:10.1186/s13059-019-1850-9, Figs 2–19).",
        "Visual mixing is only qualitative. The quantitative verdict is in the companion metric figures (ASW, LISI, kBET).",
        "What the embedding was computed on matters. Log-normalised data can show a sequencing-depth gradient within clusters (sctransform, Hafemeister & Satija 2019, Fig 6a).",
    ],
    "roc_benchmark": [
        "Metric direction and transforms vary. Some papers plot '1 − ASW batch' or rank sums where lower is better. Read each axis title before comparing.",
        "Composite scores hide choices: the weighting (e.g. 40/60 across tasks), how failed runs are scored, and rows not shown (scIB Fig 2a hides 55 rows).",
        "The PR baseline equals the positive rate, and it is often drawn as an unlabelled grey line. Single-point comparators may be letter-coded only in the caption (Fulco 2019 ABC model, Fig 3a).",
    ],
    "heatmap": [
        "The scaling (row z-score vs scaled to each gene's maximum), the distance and the linkage are usually given only in the methods, never on the figure.",
        "In the bioinformatics deep reads, the colour-bar midpoint and range were the most common missing piece needed to read the colours.",
    ],
    "volcano_plot": [
        "In single-cell papers, the unit of replication decides everything. Tests on individual cells produce towering −log10 p driven purely by the number of cells (COVID atlas Fig 5A in the bioinformatics deep reads).",
    ],
    "genome_browser_track": [
        "Gene-name labels on tracks are often only a few pixels high in the PMC image (FAN-C Fig 3O), so ReTeach Paper must read locus and gene labels from the caption or the source data, not by OCR.",
        "Arc tracks (enhancer–promoter links) encode direction and effect size in colour and width. Find the key before reading arcs (Fulco 2019 Figs 1–2).",
    ],
    "phylogenetic_tree": [
        "Interactive-viewer screenshots (Nextstrain-style) often have no legend, no support values and an assumed root. Check whether the x-axis is calendar time or substitutions per site.",
    ],
    "structure_model": [
        "Colour conventions are set by each paper (e.g. blue = predicted, green = experimental in the AlphaFold paper). Metric directions differ: RMSD lower is better, while GDT and lDDT are higher-is-better on 0–100.",
    ],
    "experimental_design_schematic": [
        "Schematics appear in about 76% of bioinformatics papers (bioinformatics corpus) and in 80% of papers across all three areas in this caption pass. They define the vocabulary for every later panel, so teach them first.",
    ],
    "bar_dot_plot": [
        "Box plots are the common alternative. Only about half of box-plot captions in the bioinformatics corpus define the box and whiskers (49.5%), and whisker definitions vary (DIA-NN uses the 1st–99th percentiles).",
    ],
}


def render(tid):
    doi, pmcid, panel, venue, what, apply = EX[tid]
    return (f"- **{venue}**, doi:{doi} ({pmcid}), **{panel}**. Open access via Europe PMC: "
            f"https://europepmc.org/article/PMC/{pmcid}\n"
            f"- *What it shows (from the caption):* {what}\n"
            f"- *Apply this guide:* {apply}\n"
            f"- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.")


gdir = sys.argv[1]
for fn in sorted(os.listdir(gdir)):
    tid = fn[:-3]
    p = os.path.join(gdir, fn)
    s = open(p, encoding="utf-8").read()
    if "EXAMPLE_PLACEHOLDER" in s:
        s = s.replace("EXAMPLE_PLACEHOLDER", render(tid))
    if tid in FIELD_NOTES and "## Field notes from the corpus" not in s:
        notes = "\n".join(f"- {n}" for n in FIELD_NOTES[tid])
        s = s.replace("\n## Sources", "\n## Field notes from the corpus\nFrom ReTeach Paper's own corpus reads (see ../bioinformatics/REPORT.md §2b).\n" + notes + "\n\n## Sources", 1)
    open(p, "w", encoding="utf-8").write(s)
    print(tid, "ok" if "EXAMPLE_PLACEHOLDER" not in s else "STILL PLACEHOLDER")
