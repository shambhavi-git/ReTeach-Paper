"""Single source of truth for the ReTeach Paper biology figure/panel taxonomy.

`python -I taxonomy_src.py <out.json>` writes taxonomy.json.  The caption classifier
(classify_captions.py) and the pipeline both read taxonomy.json, never this file.

Each node:
  id            stable snake_case id
  name          human name
  parent        parent id (None for top-level families)
  areas         which of neuro / biotech / bioinf it is typical of
  caption_cues  case-insensitive regexes run on caption text (a panel segment or whole caption)
  image_cues    what a vision model should look for in the panel image itself
  guide         relative path of the reading guide, or None
"""
import json
import sys

N, B, I = "neurobiology", "biotech", "bioinformatics"
ALL = [N, B, I]

T = []


def node(id, name, parent, areas, caption_cues, image_cues, guide=False, aliases=()):
    T.append({
        "id": id, "name": name, "parent": parent, "areas": areas,
        "aliases": list(aliases),
        "caption_cues": caption_cues, "image_cues": image_cues,
        "guide": f"guides/{id}.md" if guide else None,
    })


# ---------------------------------------------------------------- families (level 0)
node("imaging", "Imaging (microscopy and macroscopic)", None, ALL, [], ["photograph-like panel, scale bar, false-colour channels"])
node("gels_blots", "Gels and blots", None, [B, N], [], ["horizontal bands in vertical lanes, molecular-weight markers"])
node("quant_plots", "Quantitative plots (generic)", None, ALL, [], ["axes with numeric scale, points/bars/lines"])
node("cell_mol_assays", "Cell and molecular assays", None, [B, N], [], [])
node("neuro_phys_behav", "Neurophysiology and behaviour", None, [N], [], [])
node("omics", "Omics and computational", None, [I, B, N], [], [])
node("structural", "Structural biology", None, [B, I], [], [])
node("schematics", "Schematics and diagrams", None, ALL, [], ["drawn shapes, arrows, icons, no data axes"])

# ---------------------------------------------------------------- imaging
node("fluorescence_microscopy", "Fluorescence / confocal microscopy (incl. immunofluorescence)", "imaging", ALL,
     [r"immunofluoresc", r"\bconfocal\b", r"immunostain", r"\bstained (for|with)\b", r"\bDAPI\b", r"Hoechst",
      r"fluorescen\w* (image|micrograph)", r"representative (confocal |fluorescen\w* )?images?", r"\bIF\b staining",
      r"micrograph", r"\bmerge[d]?\b", r"two-photon (image|microscop)", r"immunolab", r"co-?stain",
      r"\b(EGFP|GFP|YFP|tdTomato|mCherry)\+? (cells|neurons|signal|expression|fluorescence)"],
     ["black background with coloured channels (green/red/magenta/blue)", "merge panel", "scale bar", "channel labels above columns"],
     guide=True, aliases=["IF", "ICC", "confocal"])
node("colocalization", "Co-localization analysis", "fluorescence_microscopy", [B, N],
     [r"co-?locali[sz]", r"Pearson'?s? (correlation )?coefficient", r"Manders", r"line ?scan", r"intensity profile"],
     ["overlap channels with yellow/white merge, line-scan intensity plot, scatter of channel intensities"],
     guide=False)
node("live_imaging", "Live-cell / time-lapse imaging", "fluorescence_microscopy", [B, N],
     [r"time-?lapse", r"live[- ]cell imaging", r"live imaging", r"\bstills?\b", r"movie s?\d", r"video s?\d"],
     ["sequence of frames with timestamps (min:sec)"])
node("kymograph", "Kymograph", "live_imaging", [B, N], [r"kymograph"], ["image with distance on x and time on y, diagonal streaks"])
node("super_resolution", "Super-resolution / expansion microscopy", "fluorescence_microscopy", [B, N],
     [r"\bSTED\b", r"\bSTORM\b", r"\bPALM\b", r"\bSIM\b imag", r"super-?resolution", r"expansion microscopy", r"\bExM\b"],
     ["very fine puncta, scale bar in nm or <1 um"])
node("histology_ihc", "Histology and immunohistochemistry (brightfield)", "imaging", [N, B],
     [r"\bH&E\b", r"hematoxylin", r"haematoxylin", r"eosin", r"immunohistochem", r"\bIHC\b", r"Nissl", r"Masson",
      r"\bDAB\b", r"histolog", r"Golgi stain", r"Sirius red", r"Oil Red O", r"X-?gal"],
     ["brightfield, pink/purple or brown on light background, tissue sections"],
     guide=True)
node("in_situ_hybridization", "In situ hybridization (ISH, smFISH, RNAscope, HCR)", "imaging", [N, B],
     [r"in situ hybridi[sz]ation", r"\bISH\b", r"smFISH", r"RNAscope", r"\bFISH\b", r"\bHCR\b", r"MERFISH"],
     ["puncta (dots) per cell, or tissue-wide expression pattern"])
node("electron_microscopy", "Electron microscopy (TEM/SEM, immuno-EM)", "imaging", [B, N],
     [r"electron micro", r"\bTEM\b", r"\bSEM (image|micrograph)", r"scanning electron", r"ultrastruct", r"immuno-?gold", r"\bEM\b (image|micrograph)", r"serial[- ]section"],
     ["greyscale, membranes/organelles, scale bar in nm"])
node("neuroanatomy_tracing", "Neuroanatomical tracing and whole-brain imaging", "imaging", [N],
     [r"\btracing\b", r"retrograde", r"anterograde", r"\bCTB\b", r"rabies", r"(axonal|efferent|afferent) projections?", r"projection (neurons?|targets?|patterns?|sites?)", r"cleared", r"iDISCO", r"CLARITY",
      r"light-?sheet", r"atlas registration", r"coronal section", r"sagittal section", r"injection site", r"virus expression"],
     ["coronal brain sections with atlas outlines, injection site, fluorescent axons"])
node("macroscopic_imaging", "Macroscopic / in vivo imaging (gross, bioluminescence, MRI)", "imaging", [B, N],
     [r"\bIVIS\b", r"bioluminescen\w* imag", r"gross (morpholog|image|appearance)", r"photograph", r"\bMRI\b", r"\bfMRI\b", r"\bPET\b", r"\bCT\b scan"],
     ["whole animal/organ photographs, radiance colour scale, MRI slices"])
node("embryo_organism_imaging", "Whole-organism imaging (embryo, zebrafish, worm, fly, plant)", "imaging", [B, N],
     [r"embryo", r"zebrafish", r"larva", r"C\.? elegans", r"Drosophila", r"Arabidopsis", r"seedling", r"organoid"],
     ["whole organism outline, lateral/dorsal views"])

# ---------------------------------------------------------------- gels and blots
node("western_blot", "Western blot / immunoblot", "gels_blots", [B, N],
     [r"western", r"immunoblot", r"\bWB\b", r"\bblot(s|ted|ting)?\b", r"GAPDH", r"\bactin\b.*(loading|control)", r"tubulin.*loading",
      r"loading control", r"Ponceau", r"\bkDa\b"],
     ["rows of dark bands; antibody names on left; kDa markers; lanes labelled +/- across top"],
     guide=True, aliases=["WB", "immunoblot"])
node("co_ip_pulldown", "Co-immunoprecipitation / pull-down", "western_blot", [B],
     [r"co-?immunoprecipit", r"\bco-?IP\b", r"\bIP\b", r"pull-?down", r"\bGST\b", r"immunoprecipitat", r"\bIP:", r"\bIP\b[^.]{0,40}\b(IB|WB|immunoblot)", r"\bIB:"],
     ["blot blocks labelled Input / IP:X / IB:Y; IgG control lane"],
     guide=True)
node("nucleic_acid_gel", "Nucleic-acid gel (agarose/PAGE, PCR, Northern, Southern, EMSA)", "gels_blots", [B, I],
     [r"agarose", r"\bgel\b", r"\bPAGE\b", r"Northern", r"Southern", r"\bEMSA\b", r"gel shift", r"genotyping PCR", r"T7E1", r"Surveyor"],
     ["bands with bp ladder; ethidium/SYBR inverted greyscale"])
node("protein_gel_stain", "Protein gel stain (Coomassie, silver, in-gel fluorescence)", "gels_blots", [B],
     [r"Coomassie", r"silver stain", r"SDS-PAGE", r"in-gel fluorescence", r"size-?exclusion"],
     ["blue bands; purification fractions"])

# ---------------------------------------------------------------- generic quantitative plots
node("bar_dot_plot", "Bar / dot plot of group means with statistics", "quant_plots", ALL,
     [r"mean ?(±|\+/-|\+-) ?(s\.?e\.?m|s\.?d|SEM|SD)", r"\bSEM\b", r"\bs\.e\.m\.", r"error bars?", r"bar (graph|plot|chart)",
      r"\bquantification\b", r"quantified", r"unpaired", r"paired t", r"t-?test", r"ANOVA", r"Mann[- ]Whitney", r"Wilcoxon",
      r"\*+ ?p ?<", r"p ?< ?0\.0", r"\bn ?= ?\d", r"individual (data )?points", r"each dot", r"each (point|circle|symbol) represents"],
     ["bars or point clouds per group, asterisks or p-values above brackets, error bars"],
     guide=True, aliases=["column graph", "dot plot (stats)", "superplot"])
node("box_violin_plot", "Box / violin plot (distribution comparison)", "quant_plots", ALL,
     [r"box ?(and[- ]whisker )?plots?", r"whiskers?", r"violin", r"interquartile", r"\bIQR\b", r"median"],
     ["boxes with median line and whiskers, or mirrored density shapes"],
     guide=False)
node("line_timecourse", "Line plot / time course", "quant_plots", ALL,
     [r"time[- ]course", r"over time", r"\bkinetics\b", r"time points?", r"growth curve", r"across (days|sessions|trials)"],
     ["x-axis time, connected points with error bands"])
node("scatter_correlation", "Scatter plot / correlation / regression", "quant_plots", ALL,
     [r"scatter ?plot", r"correlat", r"Pearson", r"Spearman", r"\bR\s?2\b|R²|r2 ?=", r"linear regression", r"regression line", r"\br ?= ?-?0?\.\d"],
     ["cloud of points, fitted line, r/rho/R2 annotation"],
     guide=True)
node("cumulative_distribution", "Cumulative distribution (CDF) plot", "quant_plots", [N],
     [r"cumulative (probability|distribution|fraction|frequency)", r"\bCDF\b", r"Kolmogorov"],
     ["sigmoid curves rising 0 to 1, often inset bar plot"])
node("histogram_density", "Histogram / density distribution", "quant_plots", ALL,
     [r"histogram", r"density plot", r"kernel density", r"frequency distribution"],
     ["binned bars along a continuous axis"])
node("dose_response", "Dose-response / concentration-response curve", "quant_plots", [B, N],
     [r"dose[- ]response", r"concentration[- ]response", r"\bIC ?50\b", r"\bEC ?50\b", r"\bKd\b", r"Hill (coefficient|slope|fit)",
      r"titration", r"increasing (concentration|dose)s?", r"sigmoid"],
     ["log-scaled x-axis of concentration, sigmoidal fits, IC50/EC50 marked"],
     guide=True)
node("kaplan_meier", "Survival / Kaplan-Meier curve", "quant_plots", [B, I],
     [r"Kaplan", r"survival (curve|analysis|probability|plot|rate|of (mice|patients|animals))", r"log-?rank", r"Mantel", r"hazard ratio", r"(?-i:Cox) (proportional|regression|model)", r"overall survival|progression-free"],
     ["step-function curves falling from 100%, tick marks for censoring, number-at-risk table"],
     guide=True)
node("forest_plot", "Forest plot (effect sizes with CIs)", "quant_plots", [I, B],
     [r"forest plot", r"odds ratios?", r"hazard ratios? .*95%", r"meta-analys"],
     ["vertical line of no effect; horizontal CI bars per row"])
node("stacked_composition", "Stacked bar / pie / composition (proportions)", "quant_plots", ALL,
     [r"stacked (bar|column|area)", r"pie chart", r"\bcomposition\b", r"donut"],
     ["bars summing to 100% split by colour"])

# ---------------------------------------------------------------- cell and molecular assays
node("flow_cytometry", "Flow cytometry (gating, dot plots, histograms)", "cell_mol_assays", [B],
     [r"flow cytometr", r"\bFACS\b", r"gating", r"\bgated\b", r"\bMFI\b", r"cytometr", r"sorted cells", r"CD\d+\+"],
     ["2D density/contour plots with gate boxes and % labels; fluorochrome-labelled log axes; overlaid histograms"],
     guide=True, aliases=["FACS"])
node("qpcr", "RT-qPCR relative expression", "cell_mol_assays", [B, N],
     [r"qPCR", r"RT-?PCR", r"quantitative PCR", r"real-time PCR", r"relative (mRNA|expression)", r"fold change.*mRNA", r"ΔΔ ?C[Tt]|ddCt|2\^?-ΔΔ"],
     ["bars of 'relative mRNA' normalised to 1 in control"],
     guide=True)
node("reporter_assay", "Reporter assay (luciferase, GFP reporter)", "cell_mol_assays", [B],
     [r"luciferase", r"reporter assay", r"reporter activity", r"dual-?luciferase", r"\bRLU\b", r"promoter activity"],
     ["bars of relative luciferase units"])
node("immunoassay_elisa", "ELISA / cytokine / immunoassay", "cell_mol_assays", [B],
     [r"\bELISA\b", r"cytokine", r"Luminex", r"multiplex", r"\bMSD\b", r"AlphaLISA"], ["concentration bars, pg/ml"])
node("viability_proliferation", "Cell viability / proliferation / cytotoxicity", "cell_mol_assays", [B],
     [r"viabilit", r"proliferat", r"\bMTT\b", r"CellTiter", r"\bEdU\b", r"\bBrdU\b", r"Ki-?67", r"colony formation", r"clonogenic",
      r"killing", r"cytotoxic", r"apoptos", r"TUNEL", r"annexin", r"cleaved caspase"],
     ["growth or % viability curves, colony plates"])
node("migration_invasion", "Migration / invasion / wound healing", "cell_mol_assays", [B],
     [r"wound[- ]healing", r"scratch assay", r"transwell", r"invasion assay", r"migration assay", r"chemotaxis"],
     ["scratch images at 0/24 h, transwell membranes"])
node("in_vivo_tumor_growth", "In vivo tumour growth / xenograft", "cell_mol_assays", [B],
     [r"tumou?r (growth|volume|burden)", r"xenograft", r"syngeneic", r"\bPDX\b"],
     ["tumour volume (mm3) vs days, spaghetti plots per mouse"])
node("binding_kinetics", "Binding / biophysical assay (SPR, BLI, ITC, MST, FP)", "cell_mol_assays", [B],
     [r"\bSPR\b", r"surface plasmon", r"bio-?layer", r"\bBLI\b", r"\bITC\b", r"isothermal titration", r"\bMST\b", r"fluorescence polarization",
      r"\bkon\b|\bkoff\b|association rate|dissociation constant|\bKD\b", r"thermal shift", r"\bDSF\b", r"circular dichroism"],
     ["sensorgrams (response units vs time), ITC thermograms"])
node("enzyme_activity", "Enzyme activity / kinetics", "cell_mol_assays", [B],
     [r"Michaelis", r"\bKm\b", r"\bkcat\b", r"\bVmax\b", r"enzym\w* activity", r"in vitro (kinase|ubiquitination|cleavage) assay"],
     ["rate vs substrate hyperbolae"])
node("mass_spec", "Mass spectrometry / proteomics plots", "cell_mol_assays", [B, I],
     [r"mass spectrometr", r"\bLC-?MS", r"\bMS/MS\b", r"proteomic", r"\bTMT\b", r"\bSILAC\b", r"phosphoproteom", r"spectrum", r"peptide"],
     ["m/z spectra, or volcano/heatmaps of protein abundance"])
node("crispr_editing_outcome", "Genome-editing outcome (indel %, editing efficiency, off-target)", "cell_mol_assays", [B],
     [r"indel", r"editing efficienc", r"base edit", r"prime edit", r"off-?target", r"\bGUIDE-seq\b", r"CRISPResso", r"knock-?in efficienc",
      r"\bHDR\b", r"\bNHEJ\b", r"\bpegRNA\b", r"editing (outcome|rate|frequenc)", r"allele frequenc"],
     ["% editing per site/guide, allele tables with deletions aligned"],
     guide=False)
node("crispr_screen", "Pooled CRISPR / genetic screen ranking", "cell_mol_assays", [B, I],
     [r"\bscreens?\b", r"MAGeCK", r"\bBAGEL\b", r"gene score", r"sgRNA (enrichment|depletion)", r"essentiality", r"\bhits?\b"],
     ["rank-ordered genes with highlighted hits; log fold change vs rank"],
     guide=True)

# ---------------------------------------------------------------- neurophysiology and behaviour
node("patch_clamp", "Patch-clamp / intracellular electrophysiology traces", "neuro_phys_behav", [N],
     [r"patch[- ]clamp", r"whole-?cell", r"\bEPSC", r"\bIPSC", r"\bEPSP", r"\bIPSP", r"mEPSC|sEPSC|mIPSC|sIPSC", r"action potential",
      r"current[- ]clamp", r"voltage[- ]clamp", r"\bLTP\b", r"\bLTD\b", r"paired-?pulse", r"input resistance", r"rheobase", r"\bfEPSP"],
     ["voltage/current traces with scale bars (mV, pA, ms) instead of axes; stimulus step below"],
     guide=True, aliases=["ephys", "slice electrophysiology"])
node("extracellular_spiking", "Extracellular units: rasters and PSTHs", "neuro_phys_behav", [N],
     [r"raster", r"\bPSTH\b", r"peri-?stimulus", r"firing rate", r"single[- ]unit", r"spike", r"Neuropixels", r"tetrode", r"silicon probe"],
     ["rows of tick marks per trial aligned to event (time 0), histogram of firing rate below"],
     guide=True)
node("calcium_imaging", "Calcium imaging (ΔF/F traces, ROI maps)", "neuro_phys_behav", [N],
     [r"calcium imaging", r"Ca2\+ imaging", r"GCaMP", r"ΔF/F|dF/F|DF/F", r"two-photon", r"\bROIs?\b", r"miniscope", r"jRGECO"],
     ["mean-image FOV with ROI outlines; stacked ΔF/F traces; trial-aligned heatmaps"],
     guide=True)
node("fiber_photometry", "Fiber photometry", "neuro_phys_behav", [N],
     [r"photometry", r"\bdLight\b|\bGRAB\b|\biGluSnFR\b|GRAB-", r"z-?scored? (ΔF/F|fluorescence)", r"isosbestic"],
     ["event-aligned mean trace with shaded SEM, trial heatmap above"])
node("field_potential_eeg", "LFP / EEG / oscillations / spectrogram", "neuro_phys_behav", [N],
     [r"\bLFP\b", r"local field", r"\bEEG\b", r"\bECoG\b", r"spectrogram", r"power spectr", r"theta|gamma oscill|ripple|spindle", r"coherence"],
     ["frequency-time colour maps, power vs frequency on log axes"])
node("opto_chemogenetic", "Opto-/chemogenetic manipulation result", "neuro_phys_behav", [N],
     [r"optogenet", r"ChR2", r"\bArch(T)?\b", r"\bNpHR\b", r"halorhodopsin", r"DREADD", r"\bCNO\b", r"hM3Dq|hM4Di", r"light[- ]on|laser (on|off)", r"photoinhibit|photostimul"],
     ["blue/yellow bars marking light epochs; ON vs OFF comparisons"])
node("behavior_assay", "Behavioural assay results", "neuro_phys_behav", [N],
     [r"behavio", r"open field", r"elevated plus", r"water maze", r"fear condition", r"freezing", r"rotarod", r"licks?", r"lever press",
      r"choice (task|behavio|accuracy|probability)", r"two-alternative|\b2AFC\b|go/no-?go", r"learning curve", r"novel object", r"social interaction", r"place preference", r"head-?fixed"],
     ["task schematic + % correct across sessions, or occupancy heatmaps/track plots"],
     guide=True)
node("tuning_maps", "Tuning curves / receptive fields / place maps", "neuro_phys_behav", [N],
     [r"tuning", r"receptive field", r"place (cell|field)", r"grid cell", r"orientation selectiv", r"direction selectiv", r"rate map"],
     ["response vs stimulus parameter; colour rate maps of arena"])
node("population_decoding", "Population dynamics / decoding / dimensionality reduction of neural data", "neuro_phys_behav", [N],
     [r"decod", r"population (activity|dynamics|vector)", r"neural trajector", r"\bSVM\b", r"classifier accuracy", r"manifold", r"dimensionality"],
     ["low-D trajectories in PC space; decoding accuracy vs time with chance line"])

# ---------------------------------------------------------------- omics and computational
node("heatmap", "Heatmap (expression / clustered matrix)", "omics", ALL,
     [r"heat ?maps?", r"z-?score", r"hierarchical(ly)? cluster", r"clustered", r"colou?r (scale|bar|key) (indicates|represents)"],
     ["grid of coloured cells, colour bar, dendrograms on edges, row/column annotations"],
     guide=True)
node("correlation_matrix", "Correlation / similarity matrix", "heatmap", [I],
     [r"correlation matrix", r"similarity matrix", r"pairwise correlation", r"Jaccard", r"distance matrix"],
     ["symmetric square heatmap, diagonal = 1"])
node("volcano_plot", "Volcano plot", "omics", [I, B],
     [r"volcano"], ["V-shaped point cloud, x = log2 fold change, y = -log10 p, coloured significant points with gene labels"],
     guide=True)
node("ma_plot", "MA plot / mean-difference plot", "omics", [I],
     [r"\bMA[- ]plot", r"mean[- ]difference plot", r"log2 ?fold change.*(mean|average) expression"], ["x = mean expression, y = log fold change"])
node("dimred_embedding", "UMAP / t-SNE embedding", "omics", [I, N, B],
     [r"\bUMAP\b", r"t-?SNE", r"\btSNE\b", r"embedding", r"force-?directed"],
     ["blobs of coloured points without meaningful axis units, cluster labels"],
     guide=True)
node("pca_plot", "PCA / MDS ordination", "omics", [I, B],
     [r"\bPCA\b", r"principal component", r"\bPC1\b", r"\bMDS\b", r"multidimensional scaling", r"PCoA"],
     ["axes labelled PC1 (x%) / PC2 (y%); samples as points"],
     guide=False)
node("marker_dotplot", "Single-cell marker dot plot / feature plot", "omics", [I],
     [r"dot ?plot", r"feature plot", r"marker genes?", r"percent(age)? (of cells )?expressing", r"fraction of cells expressing", r"cluster markers"],
     ["grid of dots: size = % cells expressing, colour = mean expression"])
node("cluster_composition", "Cell-type composition / differential abundance", "omics", [I],
     [r"cell[- ]type (proportion|composition|abundance)", r"differential abundance", r"milo|scCODA|propeller"],
     ["stacked bars of cell-type fractions per sample/condition"])
node("trajectory_pseudotime", "Trajectory / pseudotime / RNA velocity", "omics", [I],
     [r"pseudo-?time", r"trajector", r"RNA velocity", r"scVelo", r"Monocle", r"lineage", r"diffusion map", r"CellRank"],
     ["embedding with arrows/curves; gene expression vs pseudotime"])
node("enrichment_plot", "Gene-set / pathway enrichment plot", "omics", [I, B, N],
     [r"\bGO\b", r"gene ontology", r"\bKEGG\b", r"\bGSEA\b", r"enrich(ment|ed) (analysis|terms?|pathways?|score)", r"Reactome",
      r"over-?representation", r"normali[sz]ed enrichment score|\bNES\b", r"Hallmark"],
     ["horizontal bars or dots of term names vs -log10 FDR; GSEA running-sum curve with barcode"],
     guide=True)
node("genome_browser_track", "Genome browser tracks (ChIP/ATAC/RNA coverage)", "omics", [I, B],
     [r"genome browser", r"\bIGV\b", r"UCSC", r"\btracks?\b", r"ChIP-?seq", r"ATAC-?seq", r"CUT&(RUN|Tag)", r"coverage track", r"signal track",
      r"bigwig", r"read density", r"signal at the .* locus"],
     ["stacked horizontal signal tracks over a genomic coordinate, gene model at bottom"],
     guide=True)
node("metaplot_profile", "Aggregate profile / metaplot / tornado plot", "genome_browser_track", [I],
     [r"meta-?(gene|plot|profile)", r"aggregate (plot|profile)", r"average (profile|signal)", r"\bTSS\b", r"tornado", r"centered on (peak|summit)"],
     ["average signal vs distance from feature; per-region heatmap stacked below"])
node("hic_contact_map", "Hi-C / chromatin contact map", "omics", [I],
     [r"Hi-?C\b", r"contact (map|matri|frequenc)", r"\bTADs?\b", r"Micro-?C", r"A/B compartment", r"chromatin loop"],
     ["triangular/square red heatmap along the diagonal"])
node("manhattan_plot", "Manhattan / QQ plot (GWAS, QTL)", "omics", [I],
     [r"Manhattan", r"\bGWAS\b", r"Q-?Q plot", r"quantile-quantile", r"\beQTL\b|\bQTL\b", r"genome-wide significan", r"5 ?[x×] ?10\s?-\s?8"],
     ["chromosomes along x as alternating colours, -log10 p towers, dashed threshold line"])
node("venn_upset", "Venn / UpSet overlap diagram", "omics", ALL,
     [r"Venn", r"UpSet", r"overlap (between|of)", r"intersection"], ["overlapping circles with counts; UpSet matrix of dots"])
node("sequence_logo", "Sequence logo / motif", "omics", [I, B],
     [r"sequence logo", r"\blogo\b", r"\bmotif", r"position weight matrix|\bPWM\b", r"\bMEME\b|HOMER"],
     ["stacked letters with height in bits"],
     guide=False)
node("sequence_alignment", "Multiple sequence alignment", "omics", [I, B],
     [r"alignment", r"aligned sequences", r"conserv(ed|ation) (residues|across)", r"Clustal|MUSCLE|MAFFT|ESPript"],
     ["rows of residue letters with coloured columns"])
node("phylogenetic_tree", "Phylogenetic / dendrogram tree", "omics", [I],
     [r"phylogen", r"maximum[- ]likelihood tree", r"bootstrap", r"\bclade", r"neighbo(u)?r-?joining", r"Bayesian (tree|phylog)", r"cladogram"],
     ["branching tree with tip labels, scale bar in substitutions/site, node support values"],
     guide=True)
node("network_graph", "Network graph (PPI, GRN, co-expression)", "omics", [I, B],
     [r"(interaction|regulatory|co-?expression|protein|signaling|gene) networks?", r"interactome", r"\bSTRING\b", r"Cytoscape", r"\bnodes?\b", r"\bhub genes?\b"],
     ["nodes and edges, node size/colour encode values"])
node("roc_benchmark", "ROC / PR curves and method benchmarks", "omics", [I],
     [r"\bROC\b", r"\bAUC\b|\bAUROC\b|\bAUPRC\b", r"precision[- ]recall", r"F1[- ]score", r"benchmark", r"accuracy", r"sensitivity and specificity",
      r"cross-?validation", r"outperform", r"state-of-the-art"],
     ["curves from (0,0) to (1,1) with diagonal; grouped bars of metrics per method/dataset"],
     guide=True)
node("spatial_omics_map", "Spatial transcriptomics / spatial omics map", "omics", [I, N],
     [r"spatial transcriptom", r"Visium", r"Slide-?seq", r"MERFISH", r"Xenium", r"\bspatial(ly)? resolved", r"CosMx", r"Stereo-?seq"],
     ["tissue outline coloured by spots/cells by cluster or gene"])
node("genomic_circos_karyogram", "Circos / karyogram / genome-wide variant landscape", "omics", [I],
     [r"[Cc]ircos", r"karyogram", r"copy[- ]number", r"\bCNV\b", r"structural variant", r"mutational signature", r"oncoprint", r"oncoplot"],
     ["circular genome plot or chromosome ideograms; oncoprint grid"])
node("sankey_alluvial", "Sankey / alluvial flow", "omics", [I], [r"Sankey", r"alluvial", r"river plot"], ["ribbons flowing between columns"])

# ---------------------------------------------------------------- structural
node("structure_model", "3D structure rendering (crystal, cryo-EM, NMR, AlphaFold)", "structural", [B, I],
     [r"crystal structure", r"cryo-?EM", r"cryo-?electron", r"\bstructure of\b", r"ribbon", r"cartoon representation", r"surface representation",
      r"AlphaFold", r"\bpLDDT\b", r"\bPAE\b", r"density map", r"\bÅ\b|angstrom", r"PDB", r"docking", r"molecular dynamics", r"\bRMSD\b"],
     ["ribbon/cartoon/surface rendering of a macromolecule, residue labels, dashed H-bonds, density mesh"],
     guide=True)
node("cryoem_validation", "Cryo-EM processing and validation (FSC, local resolution, 2D classes)", "structure_model", [B],
     [r"\bFSC\b", r"Fourier shell", r"local resolution", r"2D class", r"particle", r"gold-?standard", r"angular distribution"],
     ["FSC curves crossing 0.143; rainbow local-resolution maps; 2D class average gallery"])
node("domain_architecture", "Domain / construct architecture diagram", "structural", [B, I],
     [r"domain (architecture|organi[sz]ation|structure)", r"schematic of (the )?(protein|construct)", r"schematic of (the )?constructs?", r"truncation",
      r"plasmid", r"vector map", r"targeting strategy", r"knock-?in allele", r"\bexons?\b"],
     ["horizontal bars with coloured domains and residue numbers; plasmid maps; allele diagrams"])

# ---------------------------------------------------------------- schematics
node("experimental_design_schematic", "Experimental design / workflow schematic", "schematics", ALL,
     [r"schemati[cs]", r"experimental (design|paradigm|timeline|strategy|setup|scheme)", r"workflow", r"overview", r"pipeline", r"timeline",
      r"illustration", r"cartoon", r"diagram", r"strategy"],
     ["icons of mice/dishes/cells, arrows, timeline bars with day labels"],
     guide=True)
node("model_pathway_schematic", "Mechanistic model / pathway schematic", "schematics", ALL,
     [r"(proposed|working|summary|graphical|schematic|mechanistic|hypothetical) model", r"model (depicting|illustrating|summari[sz]ing|of how)", r"pathway (schematic|diagram|model)", r"schematic of (the )?(proposed )?mechanism", r"BioRender"],
     ["arrows and blunt arrows between proteins, membrane drawings, last panel of last figure"],
     guide=True)

# Closest guide for types without their own guide (the pipeline shows it as "read like ...").
FALLBACK = {
    "live_imaging": "fluorescence_microscopy", "kymograph": "fluorescence_microscopy", "super_resolution": "fluorescence_microscopy",
    "colocalization": "fluorescence_microscopy", "in_situ_hybridization": "fluorescence_microscopy",
    "electron_microscopy": "fluorescence_microscopy", "neuroanatomy_tracing": "fluorescence_microscopy",
    "macroscopic_imaging": "histology_ihc", "embryo_organism_imaging": "fluorescence_microscopy",
    "nucleic_acid_gel": "western_blot", "protein_gel_stain": "western_blot",
    "box_violin_plot": "bar_dot_plot", "line_timecourse": "bar_dot_plot", "cumulative_distribution": "bar_dot_plot",
    "histogram_density": "bar_dot_plot", "forest_plot": "kaplan_meier", "stacked_composition": "bar_dot_plot",
    "reporter_assay": "qpcr", "immunoassay_elisa": "bar_dot_plot", "viability_proliferation": "dose_response",
    "migration_invasion": "fluorescence_microscopy", "in_vivo_tumor_growth": "kaplan_meier", "binding_kinetics": "dose_response",
    "enzyme_activity": "dose_response", "mass_spec": "volcano_plot", "crispr_editing_outcome": "crispr_screen",
    "fiber_photometry": "calcium_imaging", "field_potential_eeg": "extracellular_spiking", "opto_chemogenetic": "behavior_assay",
    "tuning_maps": "extracellular_spiking", "population_decoding": "extracellular_spiking",
    "correlation_matrix": "heatmap", "ma_plot": "volcano_plot", "pca_plot": "dimred_embedding", "marker_dotplot": "dimred_embedding",
    "cluster_composition": "dimred_embedding", "trajectory_pseudotime": "dimred_embedding", "metaplot_profile": "genome_browser_track",
    "hic_contact_map": "heatmap", "manhattan_plot": "volcano_plot", "venn_upset": "enrichment_plot", "sequence_logo": "phylogenetic_tree",
    "sequence_alignment": "phylogenetic_tree", "network_graph": "model_pathway_schematic", "spatial_omics_map": "dimred_embedding",
    "genomic_circos_karyogram": "genome_browser_track", "sankey_alluvial": "experimental_design_schematic",
    "cryoem_validation": "structure_model", "domain_architecture": "experimental_design_schematic",
}


def check():
    import os
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    for n in T:
        if n["guide"]:
            assert os.path.exists(os.path.join(here, n["guide"])), "missing guide " + n["guide"]
    ids = [n["id"] for n in T]
    assert len(ids) == len(set(ids)), "duplicate ids"
    for n in T:
        assert n["parent"] is None or n["parent"] in ids, n["id"]


if __name__ == "__main__":
    check()
    for n in T:
        if n["parent"] is not None and not n["guide"]:
            fb = FALLBACK.get(n["id"])
            assert fb, "no fallback for " + n["id"]
            n["fallback_guide"] = f"guides/{fb}.md"
        else:
            n["fallback_guide"] = None
    # merge measured caption frequencies (from classify_captions.py) if present, as priors for the pipeline
    import csv
    import os
    fpath = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "frequency.csv")
    freq = {}
    if os.path.exists(fpath):
        freq = {r["id"]: r for r in csv.DictReader(open(fpath, encoding="utf-8"))}
    for n in T:
        r = freq.get(n["id"])
        n["frequency"] = None if not r else {
            k: float(v) for k, v in r.items() if k.startswith("pct_")}
    leaves = [n for n in T if n["parent"] is not None]
    doc = {
        "version": "0.1",
        "generated_by": "research/figure-guides/scripts/taxonomy_src.py",
        "notes": ("caption_cues are case-insensitive Python regexes, run per caption segment. They are recall-oriented: "
                  "a hit means 'consider this type', not a final label. The pipeline should combine caption cues with "
                  "image_cues from a vision model and the panel letter mapping. Families have parent=null."),
        "n_nodes": len(T), "n_types_excluding_families": len(leaves),
        "nodes": T,
    }
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2, ensure_ascii=False)
    print(len(T), "nodes;", len(leaves), "types;", sum(1 for n in T if n["guide"]), "with guides")
