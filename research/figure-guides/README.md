# Figure-type reading guides, v0.1 (ReTeach Paper)

This is the first version of the "moat" in [../../docs/PRODUCT.md](../../docs/PRODUCT.md): a library that tells ReTeach Paper how a 20-year PI reads each kind of biology figure panel. It covers what to look at first, what to compare, which controls must be there, what n means, and where authors overclaim.

## What's here
| File | What it is |
|---|---|
| [taxonomy.json](taxonomy.json) | Machine-readable taxonomy for the pipeline: **82 nodes = 8 families + 74 panel types**. Each node has `id`, `name`, `parent`, `areas`, `aliases`, `caption_cues` (regexes), `image_cues` (what a vision model should look for), `guide` (path or null), `fallback_guide` (closest guide for types without one) and `frequency` (measured caption priors, below). |
| [guides/](guides/) | **25 reading guides**, each with: What it is · What question it answers · How to read it, step by step · Required controls · Statistics and n · Pitfalls and overclaims · Vocabulary · Example callout script (①②③) · Plain-language one-liner · Sources · Real open-access example. Eight guides also have "Field notes from the corpus" drawn from [../bioinformatics/REPORT.md](../bioinformatics/REPORT.md) §2b. |
| [frequency.csv](frequency.csv) | Frequency of each type in the caption pass (overall and by area). |
| [examples.jsonl](examples.jsonl), [example_candidates.txt](example_candidates.txt) | Candidate example figures per type, with the caption sentences that matched. |
| [doi_check.tsv](doi_check.tsv) | All 126 DOIs cited in the guides, each resolved against Europe PMC or Crossref with the returned title. **126/126 resolve to the intended paper.** |
| [segments_sample.txt](segments_sample.txt) | A random 2% sample of caption segments and the types assigned to them, for checking precision by hand. |
| `scripts/` | `fetch_captions.py` (Europe PMC search and download of JATS full text, caption extraction; `--from-dir` reuses other agents' XML) · `taxonomy_src.py` (single source of truth that builds taxonomy.json and checks that every guide and fallback exists) · `classify_captions.py` (the frequency pass) · `show_examples.py` · `fill_examples.py` · `verify_dois.py` · `verify_refs.py` |
| `raw/` | Untrusted downloaded data: `xml/` (168 JATS files), `captions.jsonl`, `papers.jsonl`, and `external/` (captions extracted from the neurobiology, biotech and bioinformatics agents' XML). |

To regenerate: `python -I scripts/classify_captions.py taxonomy.json raw/captions.jsonl . raw/external/*.jsonl`, then `python -I scripts/taxonomy_src.py taxonomy.json`. The second step merges frequency.csv into the JSON.

## Method (caption-keyword pass)
- **Corpus (measured):** 6,517 figure captions (5,178 main and 1,339 supplementary/Extended Data) from **827 open-access papers**:
  - **168 papers I fetched myself:** Europe PMC, `OPEN_ACCESS:y AND HAS_FT:y`, research articles from 2018–2026. That's 8 papers per journal × topic query, across 21 journal/area queries: Neuron, J Neurosci, eLife, Nat Commun, Cell Rep, PLoS Biol, Curr Biol, NAR, Mol Cell, Nat Biotechnol, EMBO J, Genome Biol, Bioinformatics, PLoS Comput Biol, Genome Res and BMC Bioinformatics.
  - **659 papers from the other agents:** their downloaded JATS files, read with `fetch_captions.py --from-dir`, as follows.

    | Agent | XML files | Papers with main-figure captions |
    |---|---|---|
    | neurobiology | 426 | — |
    | biotech | 284 | only 77 (the rest had no `<fig>` elements) |
    | bioinformatics | 259 | — |

    Duplicates were removed.
- **By area, main figures (measured):**

  | Area | Papers | Main figures |
  |---|---|---|
  | Neurobiology | 454 | 3,145 |
  | Bioinformatics | 296 | 1,488 |
  | Biotech | 77 | 545 |
- **Classification:**
  - Each caption is split into panel segments at "(A)", "A,", "a," and similar markers: 18,195 segments.
  - Every segment is matched against each type's `caption_cues`.
  - A figure contains a type if any segment matches.
  - Overall figures are not area-weighted, so they lean towards neurobiology. **Use the per-area columns** when the area matters.
- **Precision (estimated):** I read random hits by hand and iterated the cues three times. False hits I found and removed:
  - "SEM" (standard error) firing electron microscopy
  - "Cox" matching COX proteins and firing Kaplan–Meier
  - "projection" (maximum projection) firing tracing
  - "pathway" (pathway enrichment) firing model schematics
  - bare "input" firing co-IP
  - "network" (neural network) firing network graphs

  After these fixes, sampled precision looks roughly 70–90% for specific types (volcano, Kaplan–Meier, UMAP, flow, Western, patch clamp). It is lower, around 60–70%, for generic ones: `scatter_correlation` (any "correlated"), `roc_benchmark` (any "accuracy"), `bar_dot_plot` (any statistics statement). Treat the numbers as **ranks and orders of magnitude, not exact prevalences**.
- **Known biases:**
  - Captions only: types that captions rarely name are undercounted. That includes generic microscopy ("images of…"), line plots and model figures. The model/pathway schematic is undercounted after its cues were tightened.
  - My 168 papers are mostly from 2025–2026, because Europe PMC's relevance sort favours recent papers.
  - Biotech is thin (77 papers with captions).
  - Supplementary figures are excluded from the percentages.

## Frequency ranking (all 74 types)
`% main figs` = share of 5,178 main-figure captions that mention the type. `% papers` = share of 827 papers with at least one such main figure. The neuro / biotech / bioinf column gives % of papers within each area.

| # | Type (id) | Family | % main figs | % papers | % papers neuro / biotech / bioinf | Guide |
|---|---|---|---|---|---|---|
| 1 | Bar / dot plot of group means with statistics (`bar_dot_plot`) | quant_plots | 59.9 | 84.0 | 94.5 / 96.1 / 64.9 | [guide](guides/bar_dot_plot.md) |
| 2 | Experimental design / workflow schematic (`experimental_design_schematic`) | schematics | 33.2 | 80.0 | 83.0 / 77.9 / 76.0 | [guide](guides/experimental_design_schematic.md) |
| 3 | Fluorescence / confocal microscopy (incl. immunofluorescence) (`fluorescence_microscopy`) | imaging | 22.7 | 45.1 | 60.1 / 64.9 / 16.9 | [guide](guides/fluorescence_microscopy.md) |
| 4 | Scatter plot / correlation / regression (`scatter_correlation`) | quant_plots | 17.4 | 52.5 | 54.4 / 41.6 / 52.4 | [guide](guides/scatter_correlation.md) |
| 5 | Box / violin plot (distribution comparison) (`box_violin_plot`) | quant_plots | 15.5 | 42.9 | 40.3 / 46.8 / 45.9 | → bar_dot_plot |
| 6 | Heatmap (expression / clustered matrix) (`heatmap`) | omics | 12.0 | 40.0 | 31.9 / 45.5 / 51.0 | [guide](guides/heatmap.md) |
| 7 | Line plot / time course (`line_timecourse`) | quant_plots | 9.3 | 30.0 | 40.3 / 37.7 / 12.2 | → bar_dot_plot |
| 8 | Extracellular units: rasters and PSTHs (`extracellular_spiking`) | neuro_phys_behav | 7.8 | 18.7 | 31.5 / 1.3 / 3.7 | [guide](guides/extracellular_spiking.md) |
| 9 | Patch-clamp / intracellular electrophysiology traces (`patch_clamp`) | neuro_phys_behav | 7.7 | 19.3 | 31.5 / 14.3 / 2.0 | [guide](guides/patch_clamp.md) |
| 10 | Behavioural assay results (`behavior_assay`) | neuro_phys_behav | 7.3 | 21.8 | 37.0 / 2.6 / 3.4 | [guide](guides/behavior_assay.md) |
| 11 | UMAP / t-SNE embedding (`dimred_embedding`) | omics | 6.7 | 20.3 | 10.6 / 9.1 / 38.2 | [guide](guides/dimred_embedding.md) |
| 12 | Neuroanatomical tracing and whole-brain imaging (`neuroanatomy_tracing`) | imaging | 6.5 | 20.3 | 31.5 / 9.1 / 6.1 | → fluorescence_microscopy |
| 13 | Whole-organism imaging (embryo, zebrafish, worm, fly, plant) (`embryo_organism_imaging`) | imaging | 6.3 | 15.7 | 16.1 / 18.2 / 14.5 | → fluorescence_microscopy |
| 14 | Histogram / density distribution (`histogram_density`) | quant_plots | 6.2 | 23.8 | 31.1 / 14.3 / 15.2 | → bar_dot_plot |
| 15 | ROC / PR curves and method benchmarks (`roc_benchmark`) | omics | 6.2 | 21.5 | 16.5 / 9.1 / 32.4 | [guide](guides/roc_benchmark.md) |
| 16 | Calcium imaging (ΔF/F traces, ROI maps) (`calcium_imaging`) | neuro_phys_behav | 6.0 | 16.8 | 27.5 / 5.2 / 3.4 | [guide](guides/calcium_imaging.md) |
| 17 | Gene-set / pathway enrichment plot (`enrichment_plot`) | omics | 5.9 | 22.4 | 14.3 / 40.3 / 30.1 | [guide](guides/enrichment_plot.md) |
| 18 | Western blot / immunoblot (`western_blot`) | gels_blots | 5.6 | 13.9 | 13.2 / 57.1 / 3.7 | [guide](guides/western_blot.md) |
| 19 | LFP / EEG / oscillations / spectrogram (`field_potential_eeg`) | neuro_phys_behav | 5.3 | 12.1 | 20.0 / 0.0 / 3.0 | → extracellular_spiking |
| 20 | Opto-/chemogenetic manipulation result (`opto_chemogenetic`) | neuro_phys_behav | 5.0 | 12.3 | 20.5 / 0.0 / 3.0 | → behavior_assay |
| 21 | Single-cell marker dot plot / feature plot (`marker_dotplot`) | omics | 4.9 | 16.3 | 9.0 / 14.3 / 28.0 | → dimred_embedding |
| 22 | Co-localization analysis (`colocalization`) | fluorescence_microscopy | 4.7 | 18.7 | 19.4 / 24.7 / 16.2 | → fluorescence_microscopy |
| 23 | Histology and immunohistochemistry (brightfield) (`histology_ihc`) | imaging | 4.7 | 16.9 | 17.6 / 9.1 / 17.9 | [guide](guides/histology_ihc.md) |
| 24 | Flow cytometry (gating, dot plots, histograms) (`flow_cytometry`) | cell_mol_assays | 4.3 | 14.8 | 11.2 / 39.0 / 13.9 | [guide](guides/flow_cytometry.md) |
| 25 | Genome browser tracks (ChIP/ATAC/RNA coverage) (`genome_browser_track`) | omics | 4.3 | 15.4 | 9.9 / 16.9 / 23.3 | [guide](guides/genome_browser_track.md) |
| 26 | Population dynamics / decoding / dimensionality reduction of neural data (`population_decoding`) | neuro_phys_behav | 4.2 | 14.3 | 14.8 / 3.9 / 16.2 | → extracellular_spiking |
| 27 | Venn / UpSet overlap diagram (`venn_upset`) | omics | 4.2 | 18.1 | 16.5 / 18.2 / 20.6 | → enrichment_plot |
| 28 | Trajectory / pseudotime / RNA velocity (`trajectory_pseudotime`) | omics | 4.1 | 15.4 | 14.3 / 11.7 / 17.9 | → dimred_embedding |
| 29 | Spatial transcriptomics / spatial omics map (`spatial_omics_map`) | omics | 4.1 | 10.8 | 1.1 / 0.0 / 28.4 | → dimred_embedding |
| 30 | In situ hybridization (ISH, smFISH, RNAscope, HCR) (`in_situ_hybridization`) | imaging | 3.8 | 12.3 | 13.9 / 3.9 / 12.2 | → fluorescence_microscopy |
| 31 | Cell viability / proliferation / cytotoxicity (`viability_proliferation`) | cell_mol_assays | 3.6 | 10.9 | 7.7 / 40.3 / 8.1 | → dose_response |
| 32 | Mass spectrometry / proteomics plots (`mass_spec`) | cell_mol_assays | 3.5 | 12.9 | 13.0 / 27.3 / 9.1 | → volcano_plot |
| 33 | Hi-C / chromatin contact map (`hic_contact_map`) | omics | 3.5 | 11.4 | 10.4 / 6.5 / 14.2 | → heatmap |
| 34 | Stacked bar / pie / composition (proportions) (`stacked_composition`) | quant_plots | 3.4 | 13.3 | 8.6 / 16.9 / 19.6 | → bar_dot_plot |
| 35 | Network graph (PPI, GRN, co-expression) (`network_graph`) | omics | 3.4 | 14.4 | 9.9 / 20.8 / 19.6 | → model_pathway_schematic |
| 36 | Domain / construct architecture diagram (`domain_architecture`) | structural | 3.2 | 10.6 | 7.5 / 36.4 / 8.8 | → experimental_design_schematic |
| 37 | Mechanistic model / pathway schematic (`model_pathway_schematic`) | schematics | 3.1 | 10.5 | 8.1 / 22.1 / 11.1 | [guide](guides/model_pathway_schematic.md) |
| 38 | Multiple sequence alignment (`sequence_alignment`) | omics | 3.0 | 11.4 | 9.9 / 9.1 / 14.2 | → phylogenetic_tree |
| 39 | RT-qPCR relative expression (`qpcr`) | cell_mol_assays | 2.9 | 9.7 | 8.1 / 32.5 / 6.1 | [guide](guides/qpcr.md) |
| 40 | Phylogenetic / dendrogram tree (`phylogenetic_tree`) | omics | 2.7 | 9.3 | 8.1 / 10.4 / 10.8 | [guide](guides/phylogenetic_tree.md) |
| 41 | Live-cell / time-lapse imaging (`live_imaging`) | fluorescence_microscopy | 2.5 | 8.3 | 11.7 / 11.7 / 2.4 | → fluorescence_microscopy |
| 42 | PCA / MDS ordination (`pca_plot`) | omics | 2.4 | 10.5 | 10.4 / 10.4 / 10.8 | → dimred_embedding |
| 43 | Manhattan / QQ plot (GWAS, QTL) (`manhattan_plot`) | omics | 2.4 | 7.4 | 0.9 / 2.6 / 18.6 | → volcano_plot |
| 44 | 3D structure rendering (crystal, cryo-EM, NMR, AlphaFold) (`structure_model`) | structural | 2.4 | 10.9 | 9.7 / 20.8 / 10.1 | [guide](guides/structure_model.md) |
| 45 | Cumulative distribution (CDF) plot (`cumulative_distribution`) | quant_plots | 2.3 | 9.4 | 14.3 / 2.6 / 3.7 | → bar_dot_plot |
| 46 | Co-immunoprecipitation / pull-down (`co_ip_pulldown`) | western_blot | 2.0 | 6.9 | 6.4 / 32.5 / 1.0 | [guide](guides/co_ip_pulldown.md) |
| 47 | Tuning curves / receptive fields / place maps (`tuning_maps`) | neuro_phys_behav | 2.0 | 6.8 | 9.5 / 5.2 / 3.0 | → extracellular_spiking |
| 48 | Volcano plot (`volcano_plot`) | omics | 1.9 | 9.2 | 7.5 / 20.8 / 8.8 | [guide](guides/volcano_plot.md) |
| 49 | Sequence logo / motif (`sequence_logo`) | omics | 1.9 | 8.5 | 6.6 / 14.3 / 9.8 | → phylogenetic_tree |
| 50 | Electron microscopy (TEM/SEM, immuno-EM) (`electron_microscopy`) | imaging | 1.8 | 6.4 | 10.1 / 7.8 / 0.3 | → fluorescence_microscopy |
| 51 | Pooled CRISPR / genetic screen ranking (`crispr_screen`) | cell_mol_assays | 1.8 | 8.0 | 7.3 / 19.5 / 6.1 | [guide](guides/crispr_screen.md) |
| 52 | Dose-response / concentration-response curve (`dose_response`) | quant_plots | 1.7 | 5.9 | 6.4 / 16.9 / 2.4 | [guide](guides/dose_response.md) |
| 53 | Genome-editing outcome (indel %, editing efficiency, off-target) (`crispr_editing_outcome`) | cell_mol_assays | 1.7 | 5.4 | 0.4 / 22.1 / 8.8 | → crispr_screen |
| 54 | ELISA / cytokine / immunoassay (`immunoassay_elisa`) | cell_mol_assays | 1.4 | 6.2 | 4.6 / 22.1 / 4.4 | → bar_dot_plot |
| 55 | Macroscopic / in vivo imaging (gross, bioluminescence, MRI) (`macroscopic_imaging`) | imaging | 1.2 | 5.3 | 7.0 / 7.8 / 2.0 | → histology_ihc |
| 56 | Cell-type composition / differential abundance (`cluster_composition`) | omics | 1.2 | 4.1 | 1.3 / 2.6 / 8.8 | → dimred_embedding |
| 57 | Survival / Kaplan-Meier curve (`kaplan_meier`) | quant_plots | 1.1 | 4.0 | 1.5 / 18.2 / 4.1 | [guide](guides/kaplan_meier.md) |
| 58 | Forest plot (effect sizes with CIs) (`forest_plot`) | quant_plots | 1.1 | 4.1 | 1.5 / 6.5 / 7.4 | → kaplan_meier |
| 59 | Aggregate profile / metaplot / tornado plot (`metaplot_profile`) | genome_browser_track | 1.1 | 4.2 | 1.5 / 7.8 / 7.4 | → genome_browser_track |
| 60 | Circos / karyogram / genome-wide variant landscape (`genomic_circos_karyogram`) | omics | 1.1 | 4.5 | 1.5 / 6.5 / 8.4 | → genome_browser_track |
| 61 | Correlation / similarity matrix (`correlation_matrix`) | heatmap | 1.0 | 4.6 | 5.1 / 1.3 / 4.7 | → heatmap |
| 62 | Nucleic-acid gel (agarose/PAGE, PCR, Northern, Southern, EMSA) (`nucleic_acid_gel`) | gels_blots | 0.9 | 5.0 | 1.5 / 19.5 / 6.4 | → western_blot |
| 63 | Reporter assay (luciferase, GFP reporter) (`reporter_assay`) | cell_mol_assays | 0.8 | 2.1 | 0.9 / 7.8 / 2.4 | → qpcr |
| 64 | Binding / biophysical assay (SPR, BLI, ITC, MST, FP) (`binding_kinetics`) | cell_mol_assays | 0.8 | 3.0 | 3.1 / 10.4 / 1.0 | → dose_response |
| 65 | Super-resolution / expansion microscopy (`super_resolution`) | fluorescence_microscopy | 0.6 | 2.1 | 2.0 / 2.6 / 2.0 | → fluorescence_microscopy |
| 66 | Cryo-EM processing and validation (FSC, local resolution, 2D classes) (`cryoem_validation`) | structure_model | 0.6 | 2.4 | 2.6 / 3.9 / 1.7 | → structure_model |
| 67 | Kymograph (`kymograph`) | live_imaging | 0.5 | 1.6 | 2.9 / 0.0 / 0.0 | → fluorescence_microscopy |
| 68 | In vivo tumour growth / xenograft (`in_vivo_tumor_growth`) | cell_mol_assays | 0.5 | 1.6 | 0.0 / 13.0 / 1.0 | → kaplan_meier |
| 69 | Fiber photometry (`fiber_photometry`) | neuro_phys_behav | 0.5 | 2.3 | 4.2 / 0.0 / 0.0 | → calcium_imaging |
| 70 | Sankey / alluvial flow (`sankey_alluvial`) | omics | 0.3 | 1.6 | 0.7 / 2.6 / 2.7 | → experimental_design_schematic |
| 71 | Protein gel stain (Coomassie, silver, in-gel fluorescence) (`protein_gel_stain`) | gels_blots | 0.2 | 0.8 | 0.0 / 9.1 / 0.0 | → western_blot |
| 72 | Migration / invasion / wound healing (`migration_invasion`) | cell_mol_assays | 0.2 | 1.0 | 0.9 / 3.9 / 0.3 | → fluorescence_microscopy |
| 73 | Enzyme activity / kinetics (`enzyme_activity`) | cell_mol_assays | 0.2 | 0.8 | 0.2 / 3.9 / 1.0 | → dose_response |
| 74 | MA plot / mean-difference plot (`ma_plot`) | omics | 0.1 | 0.5 | 0.2 / 2.6 / 0.3 | → volcano_plot |

### Cross-check against the bioinformatics agent (independent labels, 243 papers)
Its own caption labels (`../bioinformatics/papers.csv`, % of papers) agree with the ranking:
- schematic 76% (here 76.0%)
- heatmap 47% (51.0%)
- bar 43% and box/violin 40% (45.9%)
- UMAP/t-SNE 35% (38.2%)
- enrichment 35% (30.1%)
- benchmark 25% plus ROC/PR 13% (32.4% combined)
- genome browser 19% (23.3%)
- volcano 7% (6.8% of bioinf papers here)
- survival 4%

## Why these 25 guides
I didn't pick by raw frequency alone. The choice weighs **frequency × how much a non-expert misreads it × the PRODUCT.md must-haves** (Western blot, volcano, Kaplan–Meier, flow gating, dose–response, UMAP/t-SNE, heatmap, microscopy, pathway schematics). It is balanced across the three areas.

**Group comparisons and generic plots**
- bar/dot plot (#1)
- scatter/correlation (#4)
- heatmap (#6)
- dose–response
- Kaplan–Meier

**Imaging**
- fluorescence microscopy (#3)
- histology/IHC

**Gels and blots, and other assays**
- Western blot
- co-IP/pull-down
- qPCR
- flow cytometry
- CRISPR screen

**Neurophysiology and behaviour**
- extracellular spiking
- patch clamp
- behaviour
- calcium imaging

**Omics and computational**
- volcano
- UMAP/t-SNE
- enrichment
- genome browser
- ROC/benchmark
- phylogenetic tree

**Structure**
- structure model

**Schematics**
- experimental design (#2)
- model/pathway

**Frequent types without their own guide yet**, each routed through `fallback_guide`:
- box/violin plot (#5): the bar/dot plot guide covers its statistics.
- tracing, line/time course, embryo imaging, histogram, LFP/EEG, opto/chemogenetics, Hi-C, marker dot plot, colocalisation.

These are the first candidates for v0.2. Colocalisation, LFP/oscillations, Hi-C and the single-cell marker dot plot should come first, because each has its own specific misreadings.

## How the guides were made, and what is checked
- Each guide is grounded in methods papers, reporting guidelines (ARRIVE 2.0, MDAR, MIQE, MIFlowCyt, ENCODE), and statistics guidance (Weissgerber, Lazic, Cumming, Makin & Orban de Xivry, and others).
- **Every cited DOI was resolved by machine** ([doi_check.tsv](doi_check.tsv)).
- Numbers attributed to a source were checked against its abstract, or else stated qualitatively. Examples: Lazic 2010 found pseudoreplication confirmed in 12% and suspected in a further 36%. Bik 2016 found problematic duplication in 3.8% of 20,621 papers. Wijesooriya 2022's figures are quoted in the enrichment guide.
- **Examples:** each guide has a real open-access figure (DOI, PMCID, panel) taken from the corpus. Its description paraphrases **the caption only, and nobody has yet checked the image against the guide**. Several were chosen because they show a pitfall the guide teaches: the Kaplan–Meier example uses expression cut-offs of 1.9 and 1.1, the volcano example uses unadjusted p < 0.05, and the heatmap example uses rows selected as DEGs.
- 9 guides were written in this session's main thread (Western blot, bar/dot, volcano, Kaplan–Meier, UMAP, flow, dose–response, heatmap, fluorescence microscopy). 16 were written by three parallel sub-agents from the same template and source list.
- **Not yet done:** review by a domain expert, especially electrophysiology, structure and CRISPR screens.

## Implications for the pipeline
1. **Use caption cues to set candidates and image cues to decide.** Captions name the assay (e.g., "Western blot", "UMAP"), but often not the plot form. A panel needs both a caption hit and a vision check against `image_cues`.
2. **One panel often has two types.** Measured: 55% of caption segments that hit any type hit two or more (7,265 of 13,183). Some of that is cue noise, but much is real, e.g. image plus quantification, or schematic plus traces. The walkthrough should teach the image with its type's guide, then the quantification with `bar_dot_plot`.
3. **The bar/dot plot guide is the most reused guide.** It sits behind 60% of main figures, and its n and pseudoreplication logic carries into microscopy, ephys, calcium imaging and behaviour. That logic belongs in the verifier as a shared check: "what is n, and is it the experimental unit?"
4. **Schematics come first.** They are in 80% of papers and define the vocabulary for later panels, so the walkthrough should teach the design schematic before any data panel. It should then map every model-schematic arrow back to a panel, to honour the "everything traceable" principle.
5. **Use the per-area priors.** Western blots are in 57% of biotech papers but 4% of bioinformatics papers. Spiking, patch clamp and behaviour are each in roughly 30–37% of neuro papers. Spatial maps are in 28% of bioinformatics papers.
