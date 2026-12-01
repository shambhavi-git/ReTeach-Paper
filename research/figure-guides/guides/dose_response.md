---
id: dose_response
name: Dose–response / concentration–response curve
family: quant_plots
related: [binding_kinetics, viability_proliferation, enzyme_activity]
areas: [biotech, neurobiology]
---

# Dose–response / concentration–response curve

## What it is
A plot of a response (inhibition, activation, viability, current amplitude, reporter signal, binding) against the **concentration or dose** of an agent, with concentration on a **logarithmic x-axis**. On that axis most pharmacological responses trace a sigmoid. A four-parameter logistic ("Hill") fit is drawn through the points and summarised by:
- **EC50 / IC50**: the concentration giving half of the maximal effect, i.e. potency.
- **Emax / top and bottom plateaus**: efficacy.
- **Hill slope (nH)**: steepness.

Binding saturation curves (Kd), enzyme Michaelis–Menten curves (Km) and antibody titrations (EC50 from ELISA) are close cousins.

## What question it answers
- "How potent is this compound, antibody, ligand or editor dose?" (EC50/IC50)
- "How efficacious is it at saturation, full or partial?" (Emax)
- "Does a mutation or second drug shift the curve?" A rightward shift means lower potency, as in competitive antagonism or a resistance mutation. A lowered plateau means reduced efficacy, as in non-competitive inhibition or partial agonism.

## How to read it, step by step
1. **Read the x-axis**: units (nM, µM, mg/kg, MOI), log scale, and the tested range. Does the range span the full curve, with clear plateaus at both ends? If the top isn't reached, the EC50 is extrapolated and unreliable (Sebaugh 2011).
2. **Read the y-axis normalisation.** "% of control" or "% of maximal response" means someone chose what 0% and 100% are, typically vehicle and a reference compound. Free-floating vs constrained top and bottom changes the EC50.
3. **Look at the individual points and error bars around the steep part.** The EC50 is only as good as the data in the middle of the curve. Two points on the slope is the bare minimum.
4. **Compare curves by horizontal shift first** (potency, read along x at 50%), **then by vertical difference** (efficacy, the plateau heights). Report shifts as fold changes in EC50. One log unit is 10-fold.
5. **Look at the Hill slope**: about 1 is consistent with simple 1:1 binding. Steep slopes (> 2) suggest cooperativity, aggregation or a threshold readout such as cell death. Shallow slopes suggest heterogeneity or multiple sites.
6. **Find the reported values with uncertainty**: EC50 (95% CI), or pEC50 ± SEM across independent experiments. A single EC50 with no error estimate is one curve.
7. **Check the time point** for cell-based assays. IC50s for viability depend strongly on assay duration (72 h vs 24 h) and on cell density.

## Required controls, and what's missing if they're absent
- **Vehicle at the highest solvent concentration** (DMSO typically ≤ 0.1 to 0.5%). Otherwise, top-dose toxicity may be solvent.
- **A reference compound** (a known agonist or inhibitor) on the same plate, so that potency is relative to a benchmark and the assay window is validated.
- **Specificity controls**: an inactive enantiomer or analogue, a target-knockout or resistant-mutant cell line, and a counter-screen against unrelated targets. A curve shows the compound does something, not that it acts through the claimed target.
- **Cytotoxicity counter-assay** for inhibition readouts. Reporter or signalling "inhibition" at high doses often reflects dead cells.
- **Solubility and aggregation checks** at high concentrations. Colloidal aggregators produce steep, artefactual inhibition curves.

## Statistics and n conventions
- **n = independent experiments** (separate days or cell passages), each producing its own fitted curve. Technical replicate wells are averaged within an experiment. Many figures show the mean of triplicate wells from one experiment, which is n = 1.
- **EC50s are log-normally distributed.** Average pEC50 (−log10 EC50) or log EC50 and report the mean ± SEM or a 95% CI, then back-transform (Neubig et al. 2003).
- To compare two curves, use an extra-sum-of-squares F test on a shared vs separate EC50, or compare pEC50s across independent experiments. Do not t-test single-dose points along the curve.
- Report the model (3- or 4-parameter logistic, constrained or not), the software, and how 0% and 100% were defined.

## Common pitfalls and overclaims
- **EC50 reported from curves without an upper plateau.** It's extrapolated, and potency is often overstated.
- **Relative vs absolute IC50 confused.** The relative IC50 is the midpoint of the fitted curve. The absolute IC50 is the concentration giving 50% of control. They diverge when the curve doesn't reach 0%.
- **"More potent" claimed from overlapping CIs**, or from a less than 3-fold difference in cell assays where day-to-day variation is often 2- to 3-fold.
- **Potency confused with efficacy.** A low EC50 doesn't mean a strong maximal effect.
- **In-vitro IC50 extrapolated to in-vivo dosing** without exposure data (plasma or brain concentrations, protein binding).
- **Selectivity claimed without testing related targets** at the same concentrations.
- **Hill slope over-interpreted as a binding stoichiometry.**

## Vocabulary to expand
EC50 / IC50 (half-maximal effective / inhibitory concentration) · pEC50 / pIC50 (−log10 of it, so higher means more potent) · Emax (maximal effect, efficacy) · potency vs efficacy · Hill slope / coefficient (nH) · four-parameter logistic (4PL) · Kd (dissociation constant) · Ki (inhibition constant, Cheng–Prusoff) · Km / Vmax · full / partial agonist · antagonist (competitive, non-competitive) · Schild shift · therapeutic window · GI50 · AUC (dose-response area) · MOI (multiplicity of infection) · vehicle.

## Example callout script
> ① The x-axis is drug concentration on a log scale. Each step is 10 times more drug, from 1 nM to 10 µM.
> ② The y-axis is cell survival as a % of untreated cells. 100% means no effect, 0% means all cells dead.
> ③ The black curve is the parental cell line. It falls steeply around 50 nM, and that midpoint is the IC50.
> ④ The red curve is the line with the resistance mutation. It has the same shape, shifted about 2 log units right. You need roughly 100 times more drug to get the same effect.
> ⑤ Both curves flatten at the bottom, so the full effect was captured and the IC50s are trustworthy.
> ⑥ The table in panel D gives IC50s from 3 independent experiments, with 95% confidence intervals that don't overlap.

## Plain-language one-liner
More drug goes to the right. The point where the curve is halfway down shows how strong the drug is, and a curve that shifts right means you need more of it to get the same effect.

## Sources
- Sebaugh JL (2011). Guidelines for accurate EC50/IC50 estimation. *Pharm Stat* 10:128–134. doi:10.1002/pst.426
- Neubig RR, Spedding M, Kenakin T, Christopoulos A (2003). International Union of Pharmacology Committee on Receptor Nomenclature and Drug Classification. XXXVIII. Update on terms and symbols in quantitative pharmacology. *Pharmacol Rev* 55:597–606. doi:10.1124/pr.55.4.4
- Ritz C, Baty F, Streibig JC, Gerhard D (2015). Dose-response analysis using R. *PLoS One* 10:e0146021. doi:10.1371/journal.pone.0146021
- Hafner M, Niepel M, Chung M, Sorger PK (2016). Growth rate inhibition metrics correct for confounders in measuring sensitivity to cancer drugs. *Nat Methods* 13:521–527. doi:10.1038/nmeth.3853
- Motulsky H, Christopoulos A (2004). *Fitting Models to Biological Data Using Linear and Nonlinear Regression.* Oxford University Press. (Also the GraphPad Curve Fitting Guide.)

## Real open-access example
- **Cell 2022**, doi:10.1016/j.cell.2022.07.026 (PMC9789380), **Figure 3D**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC9789380
- *What it shows (from the caption):* Dose–response curve of the genetically encoded GRAB-HTR6 serotonin sensor expressed in HEK293T cells.
- *Apply this guide:* Check that both plateaus are reached before trusting the EC50, and what n is: wells, coverslips or independent transfections.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
