---
id: experimental_design_schematic
name: Experimental design / workflow schematic
family: schematics
related: [model_pathway_schematic, behavior_assay, domain_architecture]
areas: [neurobiology, biotech, bioinformatics]
---

# Experimental design / workflow schematic

## What it is
A drawn diagram, usually panel A of a figure, that shows **what was done** before the data panels show what was found. Typical forms:
- **Timeline**: a horizontal bar with day or week marks and icons for each step ("AAV injection → 3 weeks → tamoxifen → behaviour on days 21–25 → perfusion").
- **Procedure cartoon**: a mouse with a fibre implant over a brain region, a dish of cells receiving a drug, a CAR-T cell being infused, a guide library being transduced.
- **Group layout**: boxes or icons for each arm (WT/KO × vehicle/drug) and sometimes the n per group.
- **Computational pipeline / workflow**: boxes and arrows from raw data through processing steps to outputs, common in bioinformatics.
- **Construct and strategy diagrams** (viral vectors, alleles, guide positions) sit at the border with `domain_architecture`.

These panels carry no data, but they are the reader's **key to every later panel**. Students most often skip them, and that's why they get lost.

## What question it answers
"What exactly was manipulated, in whom, when, and what was measured?" It defines the independent variables (what the experimenter changed), the dependent variables (what was read out), the timing, and the comparison groups. ReTeach Paper uses it to build the "what they did" sentence for each walkthrough step.

## How to read it, step by step
1. **Name the subject or system.** Mouse line (and Cre driver), cell line, organoid, patient cohort, dataset. Check the legend for strain, sex and age, which schematics usually omit.
2. **Separate the manipulation from the measurement.** Mark each icon as either *something done to the system* (injection, drug, knockout, stimulation, training) or *something read out* (imaging, recording, behaviour test, sequencing). Draw the arrow from cause to effect.
3. **Read the timeline numerically.** How long between manipulation and measurement? Viral expression typically needs weeks, tamoxifen recombination days to weeks, and drug effects depend on half-life. A readout "3 days after" vs "3 months after" changes the interpretation (acute vs compensated).
4. **List the groups and find the control for each manipulation.** Vehicle, sham surgery, control virus (e.g. a fluorophore-only AAV), littermates, non-targeting guide. If a schematic shows only the experimental arm, find the control in the legend or methods.
5. **Find what a single data point will be.** One animal? One cell? One sequencing library? This determines n for every downstream panel.
6. **Note the repeated measures.** The same animals tested across days, the same cells imaged before and after drug. These require paired or repeated-measures statistics later.
7. **For computational workflows, trace the data provenance.** What enters (raw reads, public datasets, which version)? What filtering happens (QC thresholds)? Where do training and test data split (see `roc_benchmark`)? What is the final output that the figures report?
8. **Map each later panel back to a point on the schematic.** "Fig. 2C is the behaviour on day 22. Fig. 2E is the histology after perfusion." If a panel can't be placed on the schematic, the design is incompletely described.

## Required controls, and what's missing if they're absent
A schematic is not itself evidence, so the "controls" are what it should *show* or what you should check it against:
- **The control arm drawn with the same timeline.** Otherwise controls may not have had matched surgery, handling or time.
- **Randomisation, blinding and allocation** (ARRIVE 2.0). Schematics almost never show them. Look in the methods.
- **Batch structure**: whether conditions were processed together or on different days or sequencing runs. A schematic that shows "Control → Seq run 1" and "Treated → Seq run 2" reveals a confound (Leek et al. 2010).
- **Exclusion steps** (animals with missed injections, cells failing QC), drawn or stated. Missing them hides post-hoc selection.
- **Validation of the manipulation** (expression check, knockdown efficiency, fibre placement), with a place on the timeline.

## Statistics and n conventions
- The schematic defines the **experimental unit**: whatever receives the manipulation independently (the animal injected, the dish treated, the patient enrolled). Every later n should be counted in those units.
- **Within-subject designs** (before/after, crossover, ON/OFF light epochs in the same animal) need paired analyses and gain power. **Between-subject designs** need more animals.
- **Factorial designs** (genotype × treatment) imply that the key test is often an interaction, not two separate comparisons (see `bar_dot_plot`).
- Check that the timeline matches the sample sizes in the legends. Attrition between steps (e.g. 12 mice injected, 8 analysed) should be reported.

## Common pitfalls and overclaims
- **Schematics show the ideal, not the reality**: the protocol as planned, not exclusions, failed injections or re-run batches.
- **Missing controls hidden by visual simplicity.** One mouse icon stands for "mice". Are there controls with sham surgery?
- **Implied causality from arrows.** A workflow arrow from "manipulation" to "phenotype" is a plan, not a finding.
- **Cartoon anatomy**: injection sites drawn precisely in the cartoon but with substantial spread in reality. Look for the actual histology of placement.
- **Compressed time axes** making a 6-week gap look like a short interval.
- **Confounded order**: all animals tested in condition A then B, so learning, fatigue or habituation masquerade as treatment effects unless counterbalanced.
- **Computational pipelines that loop back**: parameters tuned on the evaluation data, visible only if the arrows are drawn honestly.

## Vocabulary to expand
experimental unit · independent / dependent variable · between-subject / within-subject · factorial design · counterbalancing · randomisation · blinding (allocation concealment) · vehicle / sham · littermate control · Cre-lox / Cre driver · tamoxifen-inducible (CreERT2) · AAV (adeno-associated virus) · stereotaxic injection · fibre / cannula implant · perfusion · washout · baseline · acute vs chronic · pipeline · QC (quality control) · train / test split.

## Example callout script
> ① This timeline is the key to the whole figure, so read it left to right before any data.
> ② Day 0: a virus carrying a light-activated silencer is injected into the amygdala. Control mice get a virus carrying only a fluorescent tag, so both groups have the same surgery.
> ③ Three weeks to day 21 is waiting time for the virus to make the protein.
> ④ Day 21 is training: a tone followed by a mild shock. The yellow lightning bolt shows the light is on during the tone, so neurons are silenced only during learning.
> ⑤ Day 22 is the memory test, with no light. Panel B shows this test. Each dot there is one mouse.
> ⑥ After testing, the brains are checked for virus spread and fibre position (panel D). Mice with misplaced fibres were excluded, and the legend says 2 were.

## Plain-language one-liner
The recipe card for the experiment. It says who got what, when, and what was measured, so read it first and use it to place every later panel.

## Field notes from the corpus
From ReTeach Paper's own corpus reads (see ../bioinformatics/REPORT.md §2b).
- Schematics appear in about 76% of bioinformatics papers (bioinformatics corpus) and in 80% of papers across all three areas in this caption pass. They define the vocabulary for every later panel, so teach them first.

## Sources
- Percie du Sert N et al. (2020). The ARRIVE guidelines 2.0: updated guidelines for reporting animal research. *PLoS Biol* 18:e3000410. doi:10.1371/journal.pbio.3000410
- Macleod M et al. (2021). The MDAR (Materials Design Analysis Reporting) framework for transparent reporting in the life sciences. *PNAS* 118:e2103238118. doi:10.1073/pnas.2103238118
- Leek JT et al. (2010). Tackling the widespread and critical impact of batch effects in high-throughput data. *Nat Rev Genet* 11:733–739. doi:10.1038/nrg2825
- Jambor H et al. (2021). Creating clear and informative image-based figures for scientific publications. *PLoS Biol* 19:e3001161. doi:10.1371/journal.pbio.3001161
- Lazic SE (2010). The problem of pseudoreplication in neuroscientific studies: is it affecting your analysis? *BMC Neurosci* 11:5. doi:10.1186/1471-2202-11-5

## Real open-access example
- **J Neurosci 2026**, doi:10.1523/JNEUROSCI.2121-25.2026 (PMC13783512), **Figure 6A**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13783512
- *What it shows (from the caption):* Schematic of the experimental timeline for chemogenetic inhibition of the hypothalamic orexin–mPFC pathway.
- *Apply this guide:* Extract the timeline (virus, wait, CNO, test), the groups, and what is manipulated vs measured. Then check that the controls (DREADD-free + CNO) appear in the data panels.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
