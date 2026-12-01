---
id: co_ip_pulldown
name: Co-immunoprecipitation / pull-down
family: gels_blots
parent: western_blot
related: [western_blot, binding_kinetics, mass_spec, structure_model]
areas: [biotech, neurobiology]
---

# Co-immunoprecipitation / pull-down

## What it is
A Western blot whose lanes come from a fishing experiment. An antibody against protein A (immunoprecipitation, IP), or a tagged bait (GST, His, Strep, FLAG, HA, biotinylated peptide: a "pull-down"), is used to capture A from a lysate or a purified mix. Whatever is captured is then blotted (immunoblot, IB) for protein B. The figure is almost always **two stacked blocks**:
- **Input** (or "lysate", "WCL" = whole-cell lysate): a small fraction (typically 1 to 10%) of the starting material, showing A and B were there to begin with.
- **IP: A** (or "Pull-down: GST-A"): what came down, blotted for B (the co-precipitated partner) and for A (the bait itself).

Lanes are typically IgG control | IP, or empty-vector/GST-alone | bait, often across mutants or treatments. The labels "IP:" and "IB:" (or "WB:") on the left tell you which antibody captured and which detected.

## What question it answers
"Are A and B **in the same complex**?" And, with mutants or treatments: "Which region or residue of A is needed?" and "Does the interaction change with stimulus, phosphorylation or drug?"

It does **not** show that A and B bind **directly**. A co-IP from a lysate captures complexes, so B may come down via C. A pull-down with **purified recombinant proteins** can show direct binding, but not affinity. That needs `binding_kinetics`: SPR, ITC, BLI. It also doesn't show where in the cell the interaction happens.

## How to read it, step by step
1. **Decode the left-hand labels.** For each strip, which antibody pulled down (IP) and which detected (IB)? Write it out: "IP FLAG-A, blot for endogenous B".
2. **Check the Input block first.** Are A and B present at similar levels in all lanes? If B is higher in the input of one lane, more B in that IP lane means nothing. Mutants that don't express well give "loss of interaction" artefacts.
3. **Check the bait in the IP block.** Was A pulled down equally in every lane? Co-IP'd B must be read relative to IP'd A, not in isolation.
4. **Find the negative-control lane** (IgG isotype, beads alone, GST alone, empty vector, or an A-knockout lysate). B must be absent or much weaker there. Any B in the control lane is background binding, so subtract it in your head.
5. **Now read B in the IP lanes.** Present vs absent, or a graded change? Compare the B/A ratio between conditions.
6. **Look for the reciprocal IP** (IP B, blot A). A pair that only works one way is weaker evidence, though epitope masking can legitimately block one direction.
7. **Check molecular weight against antibody chains.** Denatured IgG gives a heavy chain at about 50 kDa and a light chain at about 25 kDa that light up with anti-mouse or anti-rabbit secondaries. A "co-IP'd" band at 50 or 25 kDa in the IP lanes is suspicious unless the authors used light-chain-specific secondaries, conformation-specific secondaries, or crosslinked beads.
8. **Read whether the proteins are endogenous or overexpressed.** "FLAG-A + HA-B co-transfected in HEK293T" is the weakest version. "Endogenous A and B from mouse brain" is the strongest.

## Required controls, and what's missing if they're absent
| Control | Why it matters | If it's absent |
|---|---|---|
| Input lanes for both proteins | Shows equal starting amounts | "Reduced interaction" may be reduced expression |
| IgG / beads-only / GST-alone / empty-tag lane | Measures non-specific sticking | Any band could be background. Abundant or sticky proteins (tubulin, HSPs, ribosomal proteins) come down with everything |
| IP efficiency (bait blotted in IP lanes) | Normalises the pull | Changes in B can't be interpreted |
| Specificity of the IP antibody (KO/KD lysate as IP control) | Proves the IP captured A | B might be pulled by cross-reactivity |
| Reciprocal IP | Independent confirmation | One-directional evidence |
| Endogenous-level demonstration | Overexpression drives non-physiological complexes, mislocalised proteins and aggregation | The interaction may not happen at native stoichiometry |
| Nuclease (benzonase/DNase/RNase) treatment, when nucleic-acid-binding proteins are involved | DNA/RNA can bridge two proteins | "Interaction" may be both proteins sitting on the same nucleic acid |
| Purified-protein pull-down | Tests directness | Only "same complex" can be claimed |

## Statistics and n conventions
- Most co-IP figures are **qualitative**: a representative blot "from 3 independent experiments". That's acceptable for presence or absence. For a claim of "50% reduced binding", there should be quantification of (co-IP'd B / IP'd A) normalised to input, with n = independent experiments.
- The same densitometry caveats as `western_blot` apply (linear range, saturation), and they're worse here, because IP lanes are often much stronger than input lanes and exposed differently.
- The percentage of input loaded matters. If 2% input is loaded and the co-IP'd band is as strong as input, about 2% of B is in the complex. That's a useful sanity check that papers rarely spell out.

## Common pitfalls and overclaims
- **"A binds B"** from a co-IP in lysate. The defensible phrasing is "A and B associate" or "are in a complex".
- **Overexpression in HEK293T** as the sole evidence. Two overexpressed proteins, especially aggregation-prone or highly charged ones, can co-IP non-specifically.
- **Mutants that "abolish" binding but also misfold or don't express**, visible in the input block.
- **Heavy and light IgG chains** read as co-IP'd proteins.
- **Detergent dependence.** Harsh buffers (RIPA, SDS) disrupt weak complexes, and gentle ones (NP-40, digitonin) keep large non-specific aggregates. The buffer should be stated, and conclusions about "weak" or "lost" binding depend on it.
- **Post-lysis association.** Proteins from different compartments that never meet in the cell can bind after lysis. In vivo crosslinking or proximity methods (BioID, APEX, PLA) address this.
- **Different exposures** for input and IP blocks presented as one image without saying so.

## Vocabulary to expand
IP (immunoprecipitation) · co-IP · IB / WB (immunoblot) · input / WCL (whole-cell lysate) · bait / prey · pull-down · GST / His / FLAG / HA / Myc / Strep tags · beads (Protein A/G, agarose, magnetic) · IgG control · heavy chain (~50 kDa) / light chain (~25 kDa) · reciprocal IP · endogenous vs overexpressed · lysis buffer (RIPA, NP-40, Triton X-100, digitonin) · crosslinking · direct vs indirect interaction · BioID / TurboID / APEX (proximity labelling) · PLA (proximity ligation assay) · IP–MS.

## Example callout script
> ① The left side tells you the recipe: "IP: FLAG" means the FLAG-tagged protein A was pulled out. "IB: B" means the blot was then probed for protein B.
> ② Bottom block, Input: B is equally present in all four lanes before any pulling, so the starting material is matched.
> ③ Lane 1 is the control, with beads and no FLAG-A. No B comes down, so B doesn't stick to the beads by itself.
> ④ Lane 2, wild-type FLAG-A: B comes down clearly. They're in the same complex.
> ⑤ Lane 3, FLAG-A with the mutated binding motif: the FLAG strip shows the mutant was pulled down just as well, but B is gone. That region is needed for the association.
> ⑥ Caveat: these are overexpressed proteins in HEK cells, so this shows they *can* associate, not that they bind directly or do so in neurons. Panel E with endogenous proteins from brain is the stronger evidence.

## Plain-language one-liner
They fished out protein A and checked whether protein B came along on the hook. Check the "input" (both were in the pond), the empty-hook control (B doesn't come along by itself), and whether the proteins were made in natural amounts.

## Sources
- Phizicky EM, Fields S (1995). Protein-protein interactions: methods for detection and analysis. *Microbiol Rev* 59:94–123. doi:10.1128/mr.59.1.94-123.1995
- Uhlen M et al. (2016). A proposal for validation of antibodies. *Nat Methods* 13:823–827. doi:10.1038/nmeth.3995
- Bordeaux J et al. (2010). Antibody validation. *BioTechniques* 48:197–209. doi:10.2144/000113382
- Janes KA (2015). An analysis of critical factors for quantitative immunoblotting. *Sci Signal* 8:rs2. doi:10.1126/scisignal.2005966
- Journal guidance: Nature Portfolio and Cell Press image-integrity policies (input and IP exposures must be declared; uncropped blots in source data).

## Real open-access example
- **EMBO J 2026**, doi:10.1038/s44318-026-00947-1 (PMC13774463), **Figure 2A (and Figure EV2B)**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13774463
- *What it shows (from the caption):* Co-IP of endogenous USP28 with Golgiphagy receptors in HEK293T cells. EV2B maps the interaction with truncation mutants.
- *Apply this guide:* Find the input lanes and the IgG (or empty-bead) control. Remember that a co-IP from lysate shows the proteins are in the same complex, not that they bind directly.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
