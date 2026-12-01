---
id: structure_model
name: 3D structure rendering (crystal, cryo-EM, NMR, AlphaFold)
family: structural
children: [cryoem_validation]
related: [domain_architecture, co_ip_pulldown, binding_kinetics, sequence_alignment]
areas: [biotech, bioinformatics]
---

# 3D structure rendering (crystal, cryo-EM, NMR, AlphaFold)

## What it is
A picture of a macromolecule's atomic model. The model comes from X-ray crystallography, cryo-electron microscopy (cryo-EM), NMR or a prediction (AlphaFold, RoseTTAFold, docking, molecular dynamics). Typical panels:
- **An overall view**: cartoon/ribbon (helices as spirals, strands as arrows), coloured by chain, domain or rainbow N→C, sometimes a surface coloured by electrostatics or conservation.
- **A close-up of a site** (active site, ligand pocket, protein–protein interface): side chains as sticks, labelled residues (e.g. R245, E87), dashed lines for hydrogen bonds or salt bridges with distances in Å.
- **Density evidence**: cryo-EM map or crystallographic 2Fo–Fc mesh around the ligand or residues.
- **Validation panels**, usually in a supplement: data-collection and refinement statistics table, FSC curves, local-resolution maps, or for predictions, pLDDT colouring and PAE (predicted aligned error) heatmaps.

## What question it answers
"What does this molecule look like, and **how** does it work?" Which residues form the binding site, how two proteins dock, what conformational change a ligand causes, why a disease mutation disrupts function. A structure turns biochemical observations into a mechanism and makes precise, testable predictions about which residues matter.

## How to read it, step by step
1. **Identify the method and resolution** from the legend or the stats table. For crystal structures it's the resolution in Å with R-work/R-free. For cryo-EM it's the global resolution from FSC at 0.143. For predictions it's the confidence (pLDDT, PAE, ipTM). It sets how much detail you may believe.
   - ~1.5 to 2.5 Å: side chains, waters and ligand poses are reliable.
   - 3 to 4 Å: backbone and bulky side chains are reliable, small side chains and ligand orientations less so.
   - > 4.5 Å: domain placement only, so atomic-level claims are not supported (Wlodawer et al. 2008).
2. **Orient yourself in the overview.** Which chains are which (follow the colour key)? Where are the membrane, N- and C-termini, and the partner? Find the boxed region that gets the close-up.
3. **In the close-up, read the labelled residues and the interactions.** Distances of about 2.6 to 3.2 Å are good hydrogen bonds, and up to about 4 Å for salt bridges. Longer dashed "interactions" are a stretch.
4. **Look for the density.** Is the ligand or key side chain shown inside experimental density (mesh) at a stated contour level? A ligand drawn without density is a model choice, not an observation.
5. **For cryo-EM, check the local resolution of the region being discussed.** Flexible surface regions and interfaces are often much worse than the headline number (Henderson et al. 2012 task-force recommendations).
6. **For AlphaFold or other predictions, check the confidence colouring.** pLDDT > 90 is high, 70 to 90 good backbone, < 50 likely disordered. For complexes, check the PAE between chains (low = confident relative placement) and ipTM. A beautiful interface with high inter-chain PAE is a guess.
7. **Find the functional validation**: point mutations of interface or active-site residues tested by binding, activity or cell assays. This is where the structural claim becomes a biological one.
8. **Ask whether it's one conformation.** Crystals and cryo-EM classes capture states that may be stabilised by the construct, ligand, antibody fragment or lattice. Mechanistic movies drawn from two static states are interpretation.

## Required controls, and what's missing if they're absent
- **Validation statistics table**: resolution, completeness, R-work/R-free (the gap usually < ~0.05), Ramachandran outliers and clashscore for crystals; FSC curves, particle numbers, map-to-model FSC and B-factors for cryo-EM. Without it, quality can't be assessed. The wwPDB validation report is the standard (Gore et al. 2017).
- **Deposition codes (PDB/EMDB)** and, for predictions, the model files with confidence scores.
- **Experimental density for ligands and key side chains**, ideally an omit or unbiased map. Ligands modelled into weak density are a known source of erroneous structures.
- **Mutational validation** of the claimed interface or active site, with expression and folding controls for the mutants.
- **Construct disclosure**: truncations, fusions, stabilising mutations, nanobodies/Fabs and crystallisation conditions, any of which can bias conformation.
- **For predicted structures, experimental support** for any claim used as fact (Terwilliger et al. 2024: predictions are hypotheses).

## Statistics and n conventions
- A structure has no n in the usual sense. Its uncertainty is captured by resolution, R-free (crystals), FSC/local resolution (cryo-EM), ensemble RMSD (NMR) and pLDDT/PAE (predictions).
- **FSC 0.143 criterion** (Rosenthal & Henderson 2003) defines the "gold-standard" cryo-EM resolution from two independently refined half-maps. Check that half-maps were independent.
- **R-free** is computed on reflections held out of refinement (Brünger 1992). It guards against overfitting, so an R-free much larger than R-work is a warning.
- Molecular dynamics claims need replicate simulations and convergence measures (RMSD plateau, multiple seeds). One trajectory is an anecdote.
- Functional mutant assays come with ordinary biological n, as in the corresponding guide (`bar_dot_plot`, `binding_kinetics`).

## Common pitfalls and overclaims
- **"Structure reveals mechanism"** from a single static state.
- **Atomic claims at low resolution**: specific hydrogen bonds or water networks asserted from 3.5 to 4 Å maps.
- **Ligand poses not supported by density**, or shown without density at all.
- **AlphaFold models presented as experimental structures**, including low-confidence interfaces and disordered regions rendered as confident-looking loops.
- **Docking poses taken as binding modes** without experimental validation.
- **Cherry-picked view angles** that make an interface look extensive. Buried surface area (Å²) is the objective measure.
- **Crystal contacts mistaken for biological interfaces.** Use PISA or solution data (SEC-MALS, crosslinking) to decide.
- **Construct effects**: truncated or stabilised constructs extrapolated to the full-length protein in cells.

## Vocabulary to expand
Å (ångström, 0.1 nm) · resolution · X-ray crystallography · cryo-EM (single-particle) · NMR · electron density / Coulomb potential map · 2Fo–Fc / omit map · contour level (σ) · R-work / R-free · B-factor · FSC (Fourier shell correlation), 0.143 criterion · local resolution · half-maps · particles, 2D/3D classes · ribbon / cartoon / surface / stick representation · active site · interface · buried surface area · hydrogen bond / salt bridge · conformational change · apo / holo · AlphaFold · pLDDT · PAE (predicted aligned error) · ipTM · docking · molecular dynamics (MD) · PDB / EMDB · Ramachandran plot.

## Example callout script
> ① This is the protein's shape from cryo-EM, at 3.1 Å resolution. That's enough to see the backbone and most side chains, but not fine details like water molecules.
> ② The two colours are the two proteins: blue is the receptor, orange is the toxin binding it.
> ③ The box marks where they touch, enlarged on the right.
> ④ In the close-up, the orange arginine (R245) reaches into a pocket on the blue protein. The dashed lines are bonds about 2.9 Å long, a normal distance for real hydrogen bonds.
> ⑤ The grey mesh around R245 is the actual experimental signal, and it fits the side chain, so this contact was observed, not just modelled.
> ⑥ Panel E tests it: changing R245 to alanine drops binding about 50-fold. That's what turns the picture into evidence.

## Plain-language one-liner
A 3D picture of a molecule built from experimental data or a prediction. Check how sharp the data is (resolution or confidence) before trusting fine details, and look for experiments that test the contacts the picture suggests.

## Field notes from the corpus
From ReTeach Paper's own corpus reads (see ../bioinformatics/REPORT.md §2b).
- Colour conventions are set by each paper (e.g. blue = predicted, green = experimental in the AlphaFold paper). Metric directions differ: RMSD lower is better, while GDT and lDDT are higher-is-better on 0–100.

## Sources
- Wlodawer A, Minor W, Dauter Z, Jaskolski M (2008). Protein crystallography for non-crystallographers, or how to get the best (but not more) from published macromolecular structures. *FEBS J* 275:1–21. doi:10.1111/j.1742-4658.2007.06178.x
- Henderson R et al. (2012). Outcome of the first electron microscopy validation task force meeting. *Structure* 20:205–214. doi:10.1016/j.str.2011.12.014
- Rosenthal PB, Henderson R (2003). Optimal determination of particle orientation, absolute hand, and contrast loss in single-particle electron cryomicroscopy. *J Mol Biol* 333:721–745. doi:10.1016/j.jmb.2003.07.013
- Brünger AT (1992). Free R value: a novel statistical quantity for assessing the accuracy of crystal structures. *Nature* 355:472–475. doi:10.1038/355472a0
- Gore S et al. (2017). Validation of structures in the Protein Data Bank. *Structure* 25:1916–1927. doi:10.1016/j.str.2017.10.009
- Jumper J et al. (2021). Highly accurate protein structure prediction with AlphaFold. *Nature* 596:583–589. doi:10.1038/s41586-021-03819-2
- Terwilliger TC et al. (2024). AlphaFold predictions are valuable hypotheses and accelerate but do not replace experimental structure determination. *Nat Methods* 21:110–116. doi:10.1038/s41592-023-02087-4

## Real open-access example
- **eLife 2026**, doi:10.7554/eLife.104906 (PMC13290226), **Figure 2A**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13290226
- *What it shows (from the caption):* Cartoon representation of the AlphaFold-predicted structure of C-terminal residues 1485–1755 of CrIFT172, showing a U-box-like domain.
- *Apply this guide:* This is a prediction, not an experimental structure. Look for the pLDDT and PAE colouring before trusting the domain boundaries or the orientation of the interface. For an experimental contrast, see Mol Cell 2026, doi:10.1016/j.molcel.2026.06.032, Figure 3B (cryo-EM density map at 3.82 Å).
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
