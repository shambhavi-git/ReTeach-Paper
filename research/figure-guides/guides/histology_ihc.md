---
id: histology_ihc
name: Histology and immunohistochemistry (brightfield)
family: imaging
related: [fluorescence_microscopy, in_situ_hybridization, neuroanatomy_tracing, bar_dot_plot]
areas: [neurobiology, biotech]
---

# Histology and immunohistochemistry (brightfield)

## What it is
Thin sections of fixed tissue (paraffin or frozen, usually 4 to 40 µm), stained and imaged under transmitted light.
- **Histological stains** reveal general structure. H&E stains nuclei blue/purple and cytoplasm and matrix pink. Nissl or cresyl violet shows neuronal cell bodies. Masson's trichrome and Sirius red show collagen and fibrosis, Oil Red O shows lipid, PAS shows glycogen and mucins, and X-gal shows lacZ reporter activity in blue.
- **Immunohistochemistry (IHC)** uses an antibody with an enzyme-linked detection, most often **DAB (brown precipitate)** with a haematoxylin (blue) counterstain. Brown means "antigen here", and blue shows the nuclei of everything.

Figures typically show low-magnification overviews (whole section, a tumour, a brain region) with boxed regions enlarged at high magnification, arranged as condition × magnification, followed by a quantification panel (positive cells/mm², % area, H-score, lesion score).

## What question it answers
- **Tissue architecture and pathology**: is there a lesion, degeneration, fibrosis, inflammation, a tumour, a malformation?
- **Which cells express protein X, and where in the tissue** (cell type, layer, nucleus vs cytoplasm vs membrane)?
- **How many** positive cells, or how much positive area, between conditions?

Brightfield IHC is good at *where* and *in which cells*. It is poor at *how much*, because DAB intensity isn't linear with antigen amount.

## How to read it, step by step
1. **Identify the stain and its colour code.** For H&E, find what's pink and what's purple. For IHC, brown is the target and blue is the counterstain. Read the antibody name in the panel label.
2. **Orient using the low-magnification overview.** What tissue and region, and where's the boxed area? Use the scale bar: 1 mm is an organ overview, 50 µm is cells.
3. **Check that the regions match between conditions.** In brain especially, the same anatomical level (bregma coordinate) and sub-region must be compared. A hippocampal CA1 vs CA3 mismatch alone can produce a "difference".
4. **Look at the control section first.** Learn the normal pattern, including the expected background.
5. **Compare the manipulated section at the same magnification.** For IHC, ask whether the difference is in **how many cells are brown** (a count, robust) or **how dark the brown is** (intensity, weak evidence).
6. **Check the subcellular pattern.** Nuclear, cytoplasmic or membranous? It should fit the protein's known biology. A transcription factor with only cytoplasmic DAB is a specificity warning.
7. **Look at the background and edges.** Brown at tissue edges, in necrotic areas or in red blood cells (endogenous peroxidase) is artefact, not signal.
8. **Read the quantification and its method**: positive cells per area, % area above a threshold, pathologist score or H-score. Note who scored it and whether they were blinded.

## Required controls, and what's missing if they're absent
- **Antibody specificity**: a knockout or knockdown tissue negative control, or a peptide-blocking control, plus a positive control tissue with known expression. Without these, brown can be cross-reactivity (Uhlen et al. 2016; Bordeaux et al. 2010).
- **No-primary / isotype control section** run in parallel. This shows non-specific secondary and detection background.
- **Endogenous peroxidase/biotin blocking** (stated in the methods). Otherwise, red blood cells, macrophages and kidney or liver show false positives.
- **Matched processing**: same fixation time, antigen retrieval, antibody lot, incubation and DAB development time, ideally on the same slide or batch. Antigen retrieval and fixation strongly affect intensity.
- **Blinded scoring with predefined criteria**, and region selection rules decided in advance (Gibson-Corley et al. 2013). Without these, histopathology scores are vulnerable to expectation bias.
- **Systematic sampling** (every nth section across the region) for cell counts. Counting in "representative" sections gives biased numbers.

## Statistics and n conventions
- **n = animals or patients**, not sections or fields. Average several sections per animal and analyse per animal.
- **Semi-quantitative scores are ordinal** (0/1+/2+/3+, H-score 0 to 300 = Σ intensity × % cells). Analyse them with non-parametric tests, and report inter-observer agreement (kappa) where possible.
- **DAB is not stoichiometric.** It's an enzymatic precipitate that saturates and scatters light rather than absorbing it in a Beer–Lambert manner. Optical density or "% area" measurements are relative and threshold-dependent (Taylor & Levenson 2006). Prefer counts of positive cells for comparisons.
- **Cell counts in thick sections are biased** by cell size and section thickness. Design-based stereology (optical fractionator) gives unbiased total numbers, and profile counts per section don't (Schmitz & Hof 2005). Neurodegeneration claims ("30% neuron loss") should use stereology.
- Report the number of animals, sections per animal, fields per section, magnification, thresholding method and software.

## Common pitfalls and overclaims
- **Intensity read as amount.** "Stronger brown" is a weak claim unless staining was run in one batch and quantified with stated thresholds.
- **Mismatched regions or levels** between conditions.
- **Edge artefact, crush artefact and necrosis** mistaken for staining.
- **Unblinded pathology scoring**, or scoring by the person who knows the genotype.
- **Counting from the "best" field.**
- **Tissue shrinkage or swelling** after injury changing density measurements without any change in cell number.
- **Presenting H&E "inflammation" without quantification**, or without specific markers (CD45, Iba1, CD68).
- **Colour-deconvolution "quantification" of DAB** treated as precise. It's still threshold-dependent and non-linear.

## Vocabulary to expand
H&E (haematoxylin and eosin) · IHC (immunohistochemistry) · DAB (diaminobenzidine, the brown chromogen) · counterstain · Nissl / cresyl violet · Masson's trichrome · Sirius red · Oil Red O · X-gal · antigen retrieval (heat-induced, citrate/EDTA) · FFPE (formalin-fixed paraffin-embedded) · cryosection · chromogen · H-score · Allred score · % positive area · optical density · stereology / optical fractionator · bregma · section thickness · blinded pathologist · tissue microarray (TMA).

## Example callout script
> ① This is a brain section stained for a microglia marker. Brown means the marker is present, and blue just shows every cell's nucleus.
> ② The small overview on the left shows the whole hippocampus. The black box marks the area enlarged on the right.
> ③ Top row, control mice: the brown cells are small, with thin branches, evenly spaced. That's the resting state.
> ④ Bottom row, after injury: more brown cells, with larger, thicker bodies. Microglia look like this when activated.
> ⑤ The scale bar is 50 µm, so each brown cell body is about 10 µm across.
> ⑥ Panel C counts brown cells per mm² in 6 mice per group, scored by someone who didn't know the group. That count, not how dark the brown is, is the evidence.

## Plain-language one-liner
Slices of tissue are stained so that a specific protein shows up brown (or structures show up pink and purple). Compare the same region between groups and trust counts of stained cells more than how dark the colour looks.

## Sources
- Fedchenko N, Reifenrath J (2014). Different approaches for interpretation and reporting of immunohistochemistry analysis results in the bone tissue – a review. *Diagn Pathol* 9:221. doi:10.1186/s13000-014-0221-9
- Gibson-Corley KN, Olivier AK, Meyerholz DK (2013). Principles for valid histopathologic scoring in research. *Vet Pathol* 50:1007–1015. doi:10.1177/0300985813485099
- Taylor CR, Levenson RM (2006). Quantification of immunohistochemistry—issues concerning methods, utility and semiquantitative assessment II. *Histopathology* 49:411–424. doi:10.1111/j.1365-2559.2006.02513.x
- Schmitz C, Hof PR (2005). Design-based stereology in neuroscience. *Neuroscience* 130:813–831. doi:10.1016/j.neuroscience.2004.08.050
- Uhlen M et al. (2016). A proposal for validation of antibodies. *Nat Methods* 13:823–827. doi:10.1038/nmeth.3995
- Bordeaux J et al. (2010). Antibody validation. *BioTechniques* 48:197–209. doi:10.2144/000113382
- Percie du Sert N et al. (2020). The ARRIVE guidelines 2.0. *PLoS Biol* 18:e3000410. doi:10.1371/journal.pbio.3000410

## Real open-access example
- **Nat Commun 2026**, doi:10.1038/s41467-026-77294-6 (PMC13623927), **Fig. 2a–n**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13623927
- *What it shows (from the caption):* Representative haematoxylin and eosin (H&E) images of embryonic organs at E17.5 after congenital virus infection, compared with controls.
- *Apply this guide:* Match the anatomical level between infected and control sections before comparing them, and look for a blinded, scored quantification behind the word 'representative'.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
