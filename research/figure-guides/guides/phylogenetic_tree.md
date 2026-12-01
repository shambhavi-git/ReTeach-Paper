---
id: phylogenetic_tree
name: Phylogenetic / dendrogram tree
family: omics
related: [sequence_alignment, heatmap, sequence_logo]
areas: [bioinformatics]
---

# Phylogenetic / dendrogram tree

## What it is
A branching diagram of inferred relationships among sequences, genes, species, strains, viral isolates, tumour clones or cell lineages. **Tips (leaves)** are the sampled things. **Internal nodes** are inferred common ancestors. Branches connect them. It's drawn as a rectangular "phylogram", a radial or circular tree, or an unrooted star. Typical decorations:
- a **scale bar** ("0.1" = 0.1 substitutions per site) if branch lengths are meaningful
- **support values** at nodes (bootstrap %, ultrafast bootstrap, posterior probabilities)
- coloured clades, tip annotations (host, country, date, gene family) and heatmap strips beside the tips (presence/absence of genes, phenotypes)
- time-scaled trees with an x-axis in years (BEAST, TreeTime) for outbreak and dating studies

Clustering dendrograms on heatmaps look similar but aren't phylogenies. They show similarity under a distance metric, not ancestry (see `heatmap`).

## What question it answers
- "Which sequences share a more recent common ancestor?" (relatedness, gene family membership, orthology vs paralogy)
- "Where did this gene, strain or variant come from, and when?" (origin, transmission, horizontal transfer, dating)
- "Is a trait associated with a lineage?" (convergent evolution, a single origin vs multiple origins)

## How to read it, step by step
1. **Read the tree by nodes, not by tip order.** Relatedness is defined by the **most recent common ancestor**. Two tips are closer relatives if they join at a node closer to the tips. **Rotating any node** (swapping the two branches below it) changes nothing, so the vertical order of tips and the side a tip happens to be drawn on carry no meaning (Baum et al. 2005; Gregory 2008).
2. **Find the root.** Is the tree rooted, and how: with an outgroup, midpoint rooting, or a clock model? Unrooted trees cannot show which group is "ancestral" or the direction of change. Statements like "X diverged first" need a root you trust.
3. **Check whether branch lengths mean anything.** If there's a scale bar, horizontal length is the amount of change (or time, if time-scaled). If it's a **cladogram** (all tips aligned, no scale), only the branching order is meaningful.
4. **Read the support values** at the nodes the claim depends on. Rough conventions: standard bootstrap ≥ 70%, ultrafast bootstrap (UFBoot) ≥ 95%, posterior probability ≥ 0.95. Low support means that branch, and every story resting on it, is uncertain (Hoang et al. 2018).
5. **Identify the clade the paper is about** (often coloured) and check it's **monophyletic**: one ancestor and *all* its descendants, with no outsider tips nested inside.
6. **Find the inference method and data** in the legend or methods: the alignment (gene, protein, whole genome, concatenated core genes), the method (maximum likelihood with IQ-TREE/RAxML, Bayesian with MrBayes/BEAST, neighbour-joining), and the substitution model (chosen with ModelFinder or similar; Kalyaanamoorthy et al. 2017).
7. **Look for very long branches** grouping together. They may reflect long-branch attraction, an artefact rather than true relatedness. Also look for tips with suspiciously short branches to many others (contamination, recombinants).
8. **Then read the annotations** (host, date, trait strips) and ask whether the claimed pattern (e.g. "all resistant strains form one clade") is supported by the well-supported nodes.

## Required controls, and what's missing if they're absent
- **An outgroup**, or a stated rooting method. Without one, there's no direction of evolution and no "basal" claims.
- **Node support** (bootstrap, posterior). Without it, every branching is equally (un)certain.
- **Model selection** for ML/Bayesian trees. A mis-specified model can give confident wrong topologies.
- **Alignment quality and trimming** (which regions were removed, alignment method). Poor alignment of divergent sequences drives artefactual groupings.
- **Recombination screening** for viruses and bacteria (ClonalFrameML, Gubbins, RDP). Recombinant sequences violate the single-tree assumption.
- **Robustness to method or data subset** (alternative genes, removal of fast-evolving sites, a different method). Important clades should survive.

## Statistics and n conventions
- n is the number of sequences (tips) and **alignment length / informative sites**. A tree from a 300-bp fragment has far less resolution than one from whole genomes.
- **Bootstrap** values are the percentage of resampled-alignment trees containing that branch (Felsenstein 1985). They measure sampling variability, not the probability the clade is true. UFBoot values are on a different scale (≥ 95% is roughly comparable to standard ≥ 70%).
- **Bayesian posteriors** tend to be higher than bootstrap values for the same data, and can be overconfident under model mis-specification.
- Topology tests (AU, SH) compare alternative hypotheses formally. A paper arguing for a specific grouping against an established one should use them.
- Time-scaled trees need calibration (sampling dates, fossils) and report 95% HPD intervals on node ages.

## Common pitfalls and overclaims
- **Reading the tree as a ladder of progress** ("humans at the top, so most evolved"; "the tip on the left is the most primitive"). Every living tip is equally "modern" (Omland et al. 2008).
- **Tip adjacency read as relatedness.** Neighbouring tips can be distantly related.
- **"Basal" or "ancestral" for a living taxon**, or for a group on an unrooted or arbitrarily rooted tree.
- **Low-support nodes used for headline claims.**
- **Gene tree treated as species tree.** One gene's history can differ from the species' history because of incomplete lineage sorting, duplication-loss or horizontal transfer (Maddison 1997).
- **Long-branch attraction**: fast-evolving lineages grouping artefactually (Bergsten 2005).
- **Heatmap dendrograms read as evolution**, or phylogenies inferred from expression data treated as lineage histories.
- **Transmission direction inferred from a tree alone**, without sampling dates and dense sampling. Unsampled intermediates are the rule.

## Vocabulary to expand
tip / leaf · node / internal node · most recent common ancestor (MRCA) · branch length · substitutions per site · clade · monophyletic / paraphyletic / polyphyletic · sister group · outgroup · root / rooted / unrooted · midpoint rooting · cladogram vs phylogram · bootstrap support · ultrafast bootstrap (UFBoot) · posterior probability · maximum likelihood (ML) · Bayesian inference · neighbour-joining · substitution model (GTR, JTT, LG) · orthologue / paralogue · gene tree vs species tree · incomplete lineage sorting · long-branch attraction · molecular clock · time-scaled tree · polytomy.

## Example callout script
> ① Each name on the right is one virus sample. Lines join where two samples share an inferred common ancestor. Read relatedness from where lines meet, not from which names sit next to each other.
> ② The tree is rooted with the bat virus at the bottom (the outgroup), so evolution runs left to right.
> ③ The scale bar (0.01) is about one change per 100 letters of genome. Longer horizontal lines mean more change.
> ④ The red group, all the samples from the hospital outbreak, sits together on one branch. The 98 at its base means that grouping appeared in 98% of the resampled trees, so it's well supported.
> ⑤ Inside the red group the support numbers are low (40–60). The tree can't say who infected whom, only that they share a recent source.
> ⑥ Swapping any two branches around a meeting point would draw the same tree, so up and down mean nothing.

## Plain-language one-liner
A family tree of sequences. Two things are close relatives if their lines meet near the tips, the numbers at the forks say how sure the analysis is, and nothing on the tree is "more evolved" than anything else.

## Field notes from the corpus
From ReTeach Paper's own corpus reads (see ../bioinformatics/REPORT.md §2b).
- Interactive-viewer screenshots (Nextstrain-style) often have no legend, no support values and an assumed root. Check whether the x-axis is calendar time or substitutions per site.

## Sources
- Yang Z, Rannala B (2012). Molecular phylogenetics: principles and practice. *Nat Rev Genet* 13:303–314. doi:10.1038/nrg3186
- Baum DA, Smith SD, Donovan SSS (2005). The tree-thinking challenge. *Science* 310:979–980. doi:10.1126/science.1117727
- Gregory TR (2008). Understanding evolutionary trees. *Evo Edu Outreach* 1:121–137. doi:10.1007/s12052-008-0035-x
- Omland KE, Cook LG, Crisp MD (2008). Tree thinking for all biology: the problem with reading phylogenies as ladders of progress. *BioEssays* 30:854–867. doi:10.1002/bies.20794
- Felsenstein J (1985). Confidence limits on phylogenies: an approach using the bootstrap. *Evolution* 39:783–791. doi:10.1111/j.1558-5646.1985.tb00420.x
- Hoang DT, Chernomor O, von Haeseler A, Minh BQ, Vinh LS (2018). UFBoot2: improving the ultrafast bootstrap approximation. *Mol Biol Evol* 35:518–522. doi:10.1093/molbev/msx281
- Kalyaanamoorthy S, Minh BQ, Wong TKF, von Haeseler A, Jermiin LS (2017). ModelFinder: fast model selection for accurate phylogenetic estimates. *Nat Methods* 14:587–589. doi:10.1038/nmeth.4285
- Maddison WP (1997). Gene trees in species trees. *Syst Biol* 46:523–536. doi:10.1093/sysbio/46.3.523
- Bergsten J (2005). A review of long-branch attraction. *Cladistics* 21:163–193. doi:10.1111/j.1096-0031.2005.00059.x

## Real open-access example
- **PLoS Biol 2020**, doi:10.1371/journal.pbio.3001016 (PMC7751883), **Fig 1A**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC7751883
- *What it shows (from the caption):* Neighbour-joining tree of ACE2 proteins built in MEGA7, used to show that the SARS-CoV-2 binding site on ACE2 is highly variable across species.
- *Apply this guide:* Check the support values (bootstrap) and the rooting. Don't read the left-to-right tip order as 'more or less evolved'.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
