---
id: model_pathway_schematic
name: Mechanistic model / pathway schematic
family: schematics
related: [experimental_design_schematic, network_graph, enrichment_plot]
areas: [neurobiology, biotech, bioinformatics]
---

# Mechanistic model / pathway schematic

## What it is
A drawn summary of **how the authors think the system works**. Proteins appear as shapes, cells as outlines, and membranes and organelles as cartoons. They're connected by arrows (activation, movement, conversion), blunt-ended "T" bars (inhibition), dashed lines (indirect or hypothetical), and P or Ub circles for modifications. It usually sits in the **last panel of the last figure**, or as a graphical abstract, often split into "control" and "mutant/disease" states. Pathway schematics also appear *early*, to introduce known biology before the paper's experiments.

## What question it answers
"What is the proposed mechanism linking the manipulation to the outcome?" It compresses the paper's argument into one picture. It is the panel most likely to be remembered, cited and copied into reviews, and the panel **least constrained by data**.

## How to read it, step by step
1. **Decide whether it's background or conclusion.** An early schematic of known biology sets the scene. A final "working model" is the authors' claim. The same visual language is used for both.
2. **Find the legend's arrow conventions.** Solid vs dashed, arrow vs blunt end, colours for "this study" vs "previous work". Many schematics have no legend, so infer cautiously and say so.
3. **Enumerate every arrow and node.** Make a list: "A → B (activation)", "B ⊣ C (inhibition)", "C moves to nucleus".
4. **For each arrow, ask: shown here, cited, or speculated?**
   - **Shown here**: map it to a specific figure panel ("A → B: Fig. 3D, phospho-B lost in A-KO").
   - **Cited**: established by earlier work (check the reference; see PRODUCT.md "Following citations").
   - **Speculative**: no evidence in the paper or its citations. Often the most interesting arrow, and the one that should be dashed.
   This step is the core of ReTeach Paper's traceability principle: **every arrow should be traced to a panel or a citation, or flagged.**
5. **For each "shown here" arrow, ask what kind of evidence supports it.**
   - *Correlation*: they co-vary, or are co-expressed.
   - *Necessity*: loss of A reduces B.
   - *Sufficiency*: gain of A increases B.
   - *Direct interaction*: binding with purified proteins, or a structure.
   - *Epistasis*: B rescues the loss of A.
   An arrow drawn as direct ("A phosphorylates B") often rests on necessity data only, which is equally consistent with an indirect route.
6. **Check the context.** In which cell type, species, condition and time does the model apply? Schematics are drawn context-free ("a cell") even when the data came from one cell line under one stimulus.
7. **Look for what's missing.** Parallel pathways, feedback loops, and known regulators the authors didn't test. A clean linear chain is almost always a simplification.
8. **Compare the model's claims with the strength of the evidence in the expert assessment.** Which links are solid, which are suggestive, and which are overclaimed?

## Required controls, and what's missing if they're absent
A schematic has no controls of its own. Its integrity depends on the data behind each element:
- **Each causal arrow should have a perturbation experiment** (loss and ideally gain of function) and appropriate controls in the data figures. Without them, the arrow is correlational.
- **"Direct" arrows need direct-interaction evidence**: in vitro reconstitution with purified components, binding assays, structural data, or a kinase assay with recombinant proteins. Without it, draw "→ … →" or dashed.
- **Epistasis or rescue experiments** to order steps in a pathway (A acts upstream of B). Without them, the order is assumed.
- **Visual distinction between this paper's findings and prior or hypothetical links** (colour, dashed lines, a legend). Without it, readers can't tell the evidence from the story.

## Statistics and n conventions
- No statistics appear in the schematic. Every arrow inherits the n, effect size and statistical strength of the panels behind it.
- A model built from several weak, separately significant results is weaker than any single link. If each link has a reasonable chance of being a false positive or irreproducible, the probability that the *whole chain* is right falls with each added link.
- In-vivo, in-vitro and cell-line results are often combined into one model. Note which links were tested in which system.

## Common pitfalls and overclaims
- **Arrows without data**: links that appear only in the model, never in a figure.
- **Indirect effects drawn as direct.** Knockout data showing "loss of A reduces B" is drawn as "A activates B".
- **Correlation drawn as causation**: co-expression or co-localisation turned into an arrow.
- **Literature links presented as findings**, with no visual distinction.
- **Over-generalisation**: a mechanism from HEK293 cells or one mouse line drawn as "the" mechanism in neurons, or in humans.
- **Missing feedback and redundancy.** Linear cartoons exaggerate how much one node controls the output (cf. Lazebnik 2002 on how informal biological diagrams hide quantitative behaviour).
- **Ambiguous symbols.** The same arrow means binding, activation, translocation and transcription in different parts of one figure. Standardised notation (SBGN; Le Novère et al. 2009) exists but is rarely used.
- **The model reused in later papers and reviews as established fact**, which is why citation checking matters.

## Vocabulary to expand
working model · graphical abstract · upstream / downstream · activation (→) · inhibition (⊣) · direct vs indirect · phosphorylation (P) · ubiquitination (Ub) · translocation · feedback / feed-forward loop · necessity vs sufficiency · epistasis · rescue · effector · scaffold · ligand / receptor · second messenger · signalling cascade · SBGN (Systems Biology Graphical Notation).

## Example callout script
> ① This is the authors' summary of the whole paper: a proposed mechanism, not new data. We'll check each arrow against the evidence.
> ② Left side, healthy neurons: activity lets calcium in, which switches on the enzyme CaMKII. That arrow is textbook biology, cited, not tested here.
> ③ CaMKII → the protein SYN-X. This is the paper's key claim, shown in Fig. 3: blocking CaMKII reduces SYN-X phosphorylation. That shows CaMKII is needed, not that it acts on SYN-X directly. The in-vitro kinase assay in Fig. 3F supports a direct link.
> ④ SYN-X → more synaptic vesicles released. Shown in Fig. 4 with recordings in SYN-X knockout slices.
> ⑤ The dashed arrow to "memory consolidation" is a hypothesis. The behaviour in Fig. 6 is consistent with it but doesn't test this specific step.
> ⑥ Right side, disease mutation: the red X blocks step ③. Fig. 5 supports it, but only in cultured cells, not in animals.

## Plain-language one-liner
The authors' story drawn as a diagram. Check each arrow: was it shown in this paper, borrowed from earlier work, or a guess?

## Sources
- Le Novère N et al. (2009). The Systems Biology Graphical Notation. *Nat Biotechnol* 27:735–741. doi:10.1038/nbt.1558
- Lazebnik Y (2002). Can a biologist fix a radio? Or, what I learned while studying apoptosis. *Cancer Cell* 2:179–182. doi:10.1016/S1535-6108(02)00133-2
- Jambor H et al. (2021). Creating clear and informative image-based figures for scientific publications. *PLoS Biol* 19:e3001161. doi:10.1371/journal.pbio.3001161
- Macleod M et al. (2021). The MDAR framework for transparent reporting in the life sciences. *PNAS* 118:e2103238118. doi:10.1073/pnas.2103238118

## Real open-access example
- **Nat Commun 2026**, doi:10.1038/s41467-026-77759-8 (PMC13680385), **Fig. 7i**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13680385
- *What it shows (from the caption):* A working model illustrating why histone ubiquitination, but not PAF15 ubiquitination, is critical for DNA maintenance methylation.
- *Apply this guide:* Map each arrow to the panel that supports it, mark arrows that come only from prior literature, and flag any that are untested.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
