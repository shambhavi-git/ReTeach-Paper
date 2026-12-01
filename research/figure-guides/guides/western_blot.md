---
id: western_blot
name: Western blot / immunoblot
family: gels_blots
children: [co_ip_pulldown]
areas: [biotech, neurobiology]
caption_frequency: see ../README.md
---

# Western blot / immunoblot

## What it is
Proteins from a lysate are separated by size on an SDS-PAGE gel, transferred to a membrane, and detected with an antibody. Each horizontal strip is one antibody on one membrane region. Each vertical lane is one sample. The band's position estimates molecular weight (kDa), and its darkness is a *semi*-quantitative readout of how much of that epitope is present. The figure almost always shows a cropped strip per antibody, stacked vertically, with the conditions labelled above the lanes as a +/- grid.

## What question it answers
- **Is protein X present, and at roughly the expected size?** (expression, knockout validation, transfection)
- **Does the amount of X (or its modified form) change between conditions?** (phospho-site, cleavage product, degradation over time, ubiquitin smear)
- **Is X in this fraction?** (subcellular fractionation, membrane vs cytosol, input vs IP; see `co_ip_pulldown`)

It does **not** answer "how much protein, in absolute terms", or "where in the cell", or "is it active" (unless a phospho-specific or activity-state antibody is used, and then only for that site).

## How to read it, step by step
1. **Read the lane grid first, before looking at any band.** The +/- rows above the lanes define the experiment. Work out which lane is the baseline (untreated, WT, empty vector, siControl) and which single variable changes between adjacent lanes. If two variables change between lanes, note it now.
2. **Find the loading control strip** (GAPDH, β-actin, α-tubulin, vinculin, histone H3, total protein stain). Are its bands equal across lanes? If not, every comparison above it has to be read relative to it.
3. **Look at the target strip and compare only the lanes the claim is about.** Usually it's control lane vs manipulated lane. Ask whether the difference is obvious to the eye or only visible in the bar chart.
4. **Check the molecular-weight markers** on the side. Is the band at the predicted size? Phospho-proteins, glycoproteins and ubiquitinated species run higher. Cleavage products run lower. A band at the "wrong" size needs an explanation.
5. **For phospho or modified forms, find the matching total-protein strip.** The claim should be phospho/total, not phospho/GAPDH. If total X also changes, then "increased phosphorylation" may just be "more X".
6. **For a knockout or knockdown, check whether the band really disappears** and whether a residual band or a truncated product remains. Check the same antibody in a rescue lane if there is one.
7. **Look for splice marks or white gaps between lanes.** These show lanes were rearranged or come from different parts of the gel, which is legitimate only if declared. Then check the quantification panel. What is n, and is it biological replicates or the same lysate re-run?
8. **Read the bar chart last**, as a summary of n independent blots, never as a substitute for the image.

## Required controls, and what's missing if they're absent
| Control | Why it matters | If it's absent |
|---|---|---|
| Loading control on the **same membrane** (housekeeping protein or, better, total-protein stain) | Normalises for unequal loading and transfer | Differences can't be attributed to biology. Housekeeping proteins themselves change with many treatments (e.g., differentiation, hypoxia, cell size), and total-protein normalisation is now preferred by several journals (Pillai-Kastoori et al. 2020). |
| Total-protein strip for every phospho-/modified form | Separates modification from abundance | "Activation" claims are unsupported |
| Antibody specificity control: KO/KD lane, peptide block, or overexpression | Proves the band is the protein | The band could be cross-reactivity, especially if the antibody detects several bands and the figure crops to one (Uhlen et al. 2016's five validation "pillars") |
| Molecular-weight marker shown | Lets the reader check band identity | Cropped strips with no marker can't be checked |
| Positive control lysate (known expressor or stimulated sample) | Shows the assay can detect the target | Negative results ("no X in neurons") are uninterpretable |
| Uncropped full blots (often in Source Data or supplement) | Shows no hidden bands and no selective cropping | Required by Nature, Cell Press, eLife, EMBO and JBC; absence is a yellow flag |
| Linear-range evidence (dilution series) | Densitometry is only proportional to amount within the linear range of detection | Saturated bands (flat, "burned" black) compress fold changes; ECL film saturates easily (Janes 2015) |

## Statistics and n conventions
- **n should be independent biological replicates**: separate cultures, separate animals, or separate transfections on different days. Re-loading the same lysate on three gels is a technical replicate, n = 1.
- Typical papers show **one representative blot plus quantification from n = 3 to 4**. Ask "representative of what?" and check whether the representative image matches the mean effect size.
- Quantification is usually target/loading-control, normalised to control lane = 1. Normalising every blot's control to exactly 1 **removes control-group variance**, so a t-test against a column of 1.0s is inflated. A ratio paired test or a test on log-ratios is more appropriate.
- Western densitometry is **semi-quantitative**. Fold changes > ~3 are rarely accurate without a standard curve, and small changes (< 1.3×) are within typical blot-to-blot noise.
- Expect the legend to state: n per group, what n is, the test, and whether bars are mean ± SEM or SD. MDAR and the Nature reporting summary require this.

## Common pitfalls and overclaims
- **"Representative" blot with a bigger effect than the quantification.** The image is chosen, so the bar chart over n blots is the evidence.
- **Saturated loading-control bands.** GAPDH and actin are so abundant that they often saturate at loads where the target is linear, so "equal loading" looks equal even when it isn't.
- **Spliced lanes without dividing lines.** This is a journal-policy violation and one of the most common image-integrity problems. Bik et al. (2016) visually screened 20,621 papers and found 3.8% contained problematic image duplication. Western blot panels were among the most frequently affected, and at least half of the cases suggested deliberate manipulation.
- **Reused loading controls**: the same β-actin strip appearing under two different targets from different gels.
- **Changing protein level read as changing activity.** A rise in phospho-X/GAPDH could be a rise in total X.
- **"Loss of band = knockout".** Antibodies against N-terminal epitopes miss truncated proteins from CRISPR alleles with downstream re-initiation, and in-frame indels may keep the epitope while killing function.
- **Over-reading absence.** No band can mean low abundance below the detection limit, an epitope masked by a modification, or poor transfer of very large (>250 kDa) or small (<15 kDa) proteins.
- **Molecular weight taken literally.** Apparent MW in SDS-PAGE routinely differs from the predicted one by 10 to 20%.

## Vocabulary to expand
SDS-PAGE (sodium dodecyl sulfate polyacrylamide gel electrophoresis) · kDa (kilodalton, the size unit) · lysate · IB (immunoblot) · ECL (enhanced chemiluminescence, the light-producing detection) · densitometry · loading control · housekeeping protein · total-protein stain (Ponceau S, REVERT, stain-free) · phospho-specific antibody (p-X, e.g. p-ERK1/2 T202/Y204) · cleaved caspase-3 (an apoptosis marker band) · ubiquitin smear · MG132 (proteasome inhibitor) · cycloheximide chase (a protein half-life assay) · lane, strip, band · exposure · saturation · uncropped blot / source data.

## Example callout script
> ① Start at the top: the + and − signs tell you which lanes got the drug. Lanes 1 and 2 are untreated, lanes 3 and 4 are treated.
> ② The bottom strip is GAPDH, the loading control. All four bands are about equal, so the same amount of protein went into each lane.
> ③ Now the strip labelled p-ERK. In the untreated lanes it's faint. In the treated lanes it's much darker. That's the claim: the drug switches on ERK.
> ④ Just below is total ERK, and it doesn't change. So the drug isn't making more ERK, it's activating the ERK that's already there.
> ⑤ The numbers on the left (kDa) confirm the band sits near 42/44 kDa, where ERK1/2 should be.
> ⑥ The bar chart on the right averages n = 3 independent experiments: about a 4-fold increase. Treat the image as an illustration and the bar chart as the evidence.

## Plain-language one-liner
Each column is a sample and each dark band is one protein. Compare how dark the band is between columns, and use the "loading control" row to check it's a fair comparison.

## Sources
- Janes KA (2015). An analysis of critical factors for quantitative immunoblotting. *Sci Signal* 8:rs2. doi:10.1126/scisignal.2005966
- Pillai-Kastoori L, Schutz-Geschwender AR, Harford JA (2020). A systematic approach to quantitative Western blot analysis. *Anal Biochem* 593:113608. doi:10.1016/j.ab.2020.113608
- Taylor SC, Posch A (2014). The design of a quantitative western blot experiment. *Biomed Res Int* 2014:361590. doi:10.1155/2014/361590
- Uhlen M et al. (2016). A proposal for validation of antibodies. *Nat Methods* 13:823–827. doi:10.1038/nmeth.3995
- Bik EM, Casadevall A, Fang FC (2016). The prevalence of inappropriate image duplication in biomedical research publications. *mBio* 7:e00809-16. doi:10.1128/mBio.00809-16
- Rossner M, Yamada KM (2004). What's in a picture? The temptation of image manipulation. *J Cell Biol* 166:11–15. doi:10.1083/jcb.200406019
- Macleod M et al. (2021). The MDAR framework for transparent reporting in the life sciences. *PNAS* 118:e2103238118. doi:10.1073/pnas.2103238118
- Journal policies: Nature Portfolio "Image integrity and standards" and Cell Press "Figure guidelines / image integrity" (uncropped blots required in source data).

## Real open-access example
- **eLife 2026**, doi:10.7554/eLife.112381 (PMC13716387), **Figure 4A, C**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13716387
- *What it shows (from the caption):* Panel A is a Western blot with a Ponceau total-protein stain. Panel C is the densitometric quantification of n = 3 blots, shown as mean ± SD.
- *Apply this guide:* Check that the Ponceau stain (total-protein normalisation) is on the same membrane, and that n = 3 means three independent lysates rather than three runs of one lysate.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
