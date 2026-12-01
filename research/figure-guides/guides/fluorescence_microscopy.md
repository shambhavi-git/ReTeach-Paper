---
id: fluorescence_microscopy
name: Fluorescence / confocal microscopy (incl. immunofluorescence)
family: imaging
children: [colocalization, live_imaging, super_resolution]
related: [histology_ihc, in_situ_hybridization, neuroanatomy_tracing, bar_dot_plot]
areas: [neurobiology, biotech, bioinformatics]
---

# Fluorescence / confocal microscopy (incl. immunofluorescence)

## What it is
Images of cells or tissue in which specific molecules are made visible by fluorescent antibodies (immunofluorescence, IF), fluorescent proteins (GFP, tdTomato), or dyes (DAPI/Hoechst for DNA, phalloidin for actin, MitoTracker). Each **channel** is one fluorophore, shown in false colour, usually green, red/magenta and blue. A typical panel is a grid: **columns are channels plus a "Merge"**, **rows are conditions** (WT vs KO, vehicle vs drug). There's a scale bar, often a zoomed **inset**, and, in the best papers, a quantification panel next to it. It can be widefield, confocal (optical sections), spinning-disk, two-photon (deep tissue, in vivo) or light-sheet.

## What question it answers
- **Where** is a protein? Which cell type, which compartment (nucleus, membrane, synapse, mitochondria)?
- **How many** cells or structures are positive (cell counts, puncta, spines, cilia)?
- **How much** signal per cell or region? This is only semi-quantitative, and only under strict acquisition conditions.
- **What does the morphology look like** (neurite length, cell shape, organelle fragmentation)?

## How to read it, step by step
1. **Read the channel labels above the columns** and map each colour to a molecule. Don't assume green means the protein of interest. Note DAPI (all nuclei) as the reference for where cells are.
2. **Find the scale bar and the magnification.** Work out what you're looking at: a whole brain region (hundreds of µm), a cell (10 to 50 µm) or a synapse (< 1 µm). Insets are magnified views of the dashed box.
3. **Look at the control row first.** Learn what "normal" looks like for each channel before looking at the manipulated row.
4. **Compare one channel at a time between rows**, not the merges. Merged colours (yellow = red + green) are perceptually unreliable, and a stronger channel dominates.
5. **Check whether brightness and contrast look matched between conditions.** Backgrounds of similar darkness are a sign the settings were held constant. The methods should state identical acquisition and display settings.
6. **Read the inset.** It's the evidence for subcellular claims, so check it's from the shown cell and is representative.
7. **Ask "representative of what?"** One field of view is shown. Go to the quantification panel to see what was measured (intensity, count, area), per what unit (cell, field, animal), and the n.
8. **For localisation or colocalisation claims**, look for a line-scan intensity profile or a colocalisation coefficient (see `colocalization`), and for z-resolution. Widefield images cannot place two signals in the same structure.

## Required controls, and what's missing if they're absent
- **Antibody specificity**: staining is absent in knockout or knockdown tissue, or blocked by peptide pre-absorption. Without it, the "localisation" may be cross-reactivity, the single most common failure in IF (Uhlen et al. 2016).
- **Secondary-only / no-primary control**: shows the background from the secondary antibody.
- **Single-fluorophore controls for bleed-through** in multicolour imaging. Without them, "colocalisation" can be one dye leaking into the other channel.
- **Identical acquisition settings** (laser power, gain, exposure, pinhole) and **identical display scaling** across conditions being compared. Otherwise intensity comparisons are invalid (Lee & Kitaoka 2018; Jonkman et al. 2020).
- **Blinded quantification**, with stated criteria for selecting fields and cells. Otherwise, picking fields introduces bias.
- **Unsaturated images**: check the histogram or lookup table. Saturated pixels (pure white or flat colour) can't be quantified.

## Statistics and n conventions
- **n = animals, or independent cultures/coverslips from separate experiments**, not cells or fields of view. A common, legitimate design is "45 cells from 3 independent experiments": analyse with experiment-level means, a mixed model or a SuperPlot (Lord et al. 2020).
- Intensities are in arbitrary units. Compare them only within an imaging session with fixed settings, and ideally normalise to a within-image reference.
- State the image analysis pipeline: software (Fiji/ImageJ, CellProfiler, Imaris), thresholding method, ROI definition and background subtraction. Results can change with the threshold.
- Count-based measures (cells per mm², puncta per µm) need the sampling scheme: how many sections, at which positions, and whether counting was stereological or per-section.

## Common pitfalls and overclaims
- **Cherry-picked fields.** The representative image shows the most dramatic difference.
- **Non-linear adjustments** (gamma, local contrast) applied unequally across panels. Journals allow linear adjustments applied to the whole image and require them to be declared (Rossner & Yamada 2004).
- **"Colocalisation" from yellow pixels in a merge**, without quantification or sufficient optical resolution.
- **"Increased expression" from intensity** when what changed is the number of positive cells, cell size or tissue thickness.
- **Overinterpreting absence.** No signal can mean below the detection threshold, a masked epitope or fixation-sensitive antigens.
- **Bleed-through and autofluorescence** (lipofuscin in aged brain, red blood cells) mistaken for real signal.
- **Ignoring z.** A maximum-intensity projection merges structures from different depths, so apparent contacts or overlaps may be microns apart.
- **Duplicated or reused images** across conditions or figures, one of the most common image-integrity issues (Bik et al. 2016).

## Vocabulary to expand
immunofluorescence (IF) / immunocytochemistry (ICC) · primary / secondary antibody · fluorophore (Alexa Fluor 488, 568, 647) · channel · merge · DAPI / Hoechst (nuclear stain) · confocal · optical section · z-stack · maximum-intensity projection (MIP) · widefield · two-photon · objective (40×/1.3 NA oil) · numerical aperture · scale bar · inset · ROI (region of interest) · thresholding · arbitrary units (a.u.) · saturation · bleed-through / crosstalk · autofluorescence · puncta · Fiji/ImageJ.

## Example callout script
> ① Read the column titles first. Green is the synaptic protein PSD-95, magenta is MAP2, which outlines the dendrites, and blue (DAPI) marks cell nuclei. The last column overlays all three.
> ② Top row is control neurons, bottom row is neurons lacking the gene.
> ③ Look only at the green column. In control, green dots line the dendrites densely. In the knockout there are clearly fewer.
> ④ The dashed box is enlarged in the inset on the right, which makes the difference easier to see. The scale bar there is 5 µm, about the width of a thin dendrite segment.
> ⑤ The backgrounds look equally dark, which suggests the two images were taken and displayed with the same settings, as the methods also state.
> ⑥ Panel F counts the dots: about 40% fewer per 10 µm of dendrite, measured in 30 neurons from 3 independent cultures.

## Plain-language one-liner
Each colour lights up one molecule. Compare the same colour between the control row and the treated row, and use the quantification next to it, not the prettiest picture, as the evidence.

## Sources
- Lee JY, Kitaoka M (2018). A beginner's guide to rigor and reproducibility in fluorescence imaging experiments. *Mol Biol Cell* 29:1519–1525. doi:10.1091/mbc.E17-05-0276
- Jonkman J, Brown CM, Wright GD, Anderson KI, North AJ (2020). Tutorial: guidance for quantitative confocal microscopy. *Nat Protoc* 15:1585–1611. doi:10.1038/s41596-020-0313-9
- North AJ (2006). Seeing is believing? A beginners' guide to practical pitfalls in image acquisition. *J Cell Biol* 172:9–18. doi:10.1083/jcb.200507103
- Jambor H et al. (2021). Creating clear and informative image-based figures for scientific publications. *PLoS Biol* 19:e3001161. doi:10.1371/journal.pbio.3001161
- Senft RA et al. (2023). A biologist's guide to planning and performing quantitative bioimaging experiments. *PLoS Biol* 21:e3002167. doi:10.1371/journal.pbio.3002167
- Rossner M, Yamada KM (2004). What's in a picture? The temptation of image manipulation. *J Cell Biol* 166:11–15. doi:10.1083/jcb.200406019
- Uhlen M et al. (2016). A proposal for validation of antibodies. *Nat Methods* 13:823–827. doi:10.1038/nmeth.3995
- Lord SJ et al. (2020). SuperPlots. *J Cell Biol* 219:e202001064. doi:10.1083/jcb.202001064

## Real open-access example
- **Nat Neurosci 2021**, doi:10.1038/s41593-021-00923-4 (PMC8553627), **Fig. 1b, e**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC8553627
- *What it shows (from the caption):* Confocal immunofluorescence of cerebral organoid slices: CTIP2 (red), SOX9 (green) and MAP2 (grey), with and without DAPI. Panel e is 'representative of 3 biological replicates per group'. Panel b compares a single plane with an 8-plane projection.
- *Apply this guide:* Read the channels one at a time. Use panel b to see how a maximum projection merges structures from different depths.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
