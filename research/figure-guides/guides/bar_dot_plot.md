---
id: bar_dot_plot
name: Bar / dot plot of group means with statistics
family: quant_plots
related: [box_violin_plot, qpcr, scatter_correlation]
areas: [neurobiology, biotech, bioinformatics]
---

# Bar / dot plot of group means with statistics

## What it is
The workhorse quantification panel. A summary value (usually the mean) is drawn per group as a bar, a horizontal line or a point. Error bars and, in better papers, the individual data points are overlaid. Significance brackets with asterisks or p-values join the groups being compared. Nearly every Western blot, microscopy and behaviour panel in biology is followed by one of these. It is the panel type a reader meets most often and misreads most often.

Variants: the classic bar ± SEM, the "dot plot" or "strip plot" (all points plus a mean line), the **SuperPlot** (cells as small dots coloured by experiment, with experiment means as large dots; Lord et al. 2020), before–after or paired plots (lines connecting the same animal or cell), and estimation plots (mean difference with a 95% CI on a second axis).

## What question it answers
"Is the typical value of this measurement different between conditions, and by how much?" It is a comparison of **central tendency** across a small number of discrete groups. It cannot show distribution shape unless the points are plotted, or time dependence, and on its own it doesn't show the size of the effect relative to the biological variability.

## How to read it, step by step
1. **Read the y-axis label and units before anything else.** Is it raw ("spines per 10 µm"), normalised ("% of control", "fold change"), or a derived index? Normalised axes hide baseline variance and the absolute size of the effect.
2. **Check where the y-axis starts.** Bars must start at zero, because bar length encodes magnitude. A truncated axis on a bar chart exaggerates the difference. Dot plots may legitimately start elsewhere.
3. **Identify the control group** (often the leftmost, grey, white or labelled WT/vehicle/scrambled) and the group that carries the claim. Compare those two first and ignore the other bars for now.
4. **Look at the individual points, if shown.** How many are there? Do they overlap heavily between groups? Is the effect driven by one or two outliers? Are the points clustered, which would suggest they come from a few animals or cultures? Are there gaps that suggest exclusions?
5. **Find out what n is.** Read the legend: "n = 45 cells from 3 mice" is n = 3 biologically, not 45 (see Statistics). Check whether n is the same as in the representative images.
6. **Identify the error bar.** SEM, SD or 95% CI? SEM shrinks with √n and makes groups look more separated. As a rule of thumb (Cumming et al. 2007), with n ≥ 10, SEM bars that overlap mean p > 0.05, but non-overlapping SEM bars do **not** imply p < 0.05. 95% CI bars that overlap by less than about half an arm length roughly correspond to p ≈ 0.05.
7. **Read the bracket, the stars and the test.** Which pairs were compared? What test, and was it corrected for multiple comparisons? An ANOVA followed by a post-hoc test is the standard for three or more groups. Several t-tests across many groups inflate false positives.
8. **Estimate the effect size yourself**: "the knockout is about 40% lower", and compare it with the spread of the points. Then decide whether the size matters biologically, separately from p.

## Required controls, and what's missing if they're absent
- **The appropriate control group in the same plot**, processed in parallel and with the same n type. A "control" taken from a different experiment or batch confounds treatment with batch.
- **Vehicle or sham**, not untreated, when the treatment involves a solvent, injection, surgery or viral vector. Otherwise the effect may be the handling.
- **For genetic manipulations, littermate controls** for mice, and a non-targeting guide or scrambled siRNA for knockdowns. A rescue group is the strongest specificity control.
- **Blinding and randomisation statements** (ARRIVE 2.0 items 4 and 5) for anything scored by a person, such as counting cells or scoring behaviour.
- **If any of these are absent**, the bar compares more than one variable at once, and the claim "X causes Y" downgrades to "X is associated with Y under these conditions".

## Statistics and n conventions
- **The experimental unit is the thing that was independently randomised to treatment.** That's the animal, the culture or the transfection, not the cell, slice, synapse or field of view. Treating cells as n is **pseudoreplication**. In one issue of *Nature Neuroscience*, Lazic (2010) found it confirmed in 12% of papers and suspected in a further 36%, where reporting was too thin to tell. It inflates false positives dramatically when cells from the same animal are correlated. The fixes are averaging per animal, a mixed-effects/multilevel model (Aarts et al. 2014), or a SuperPlot that shows both levels.
- **n = 3** is common in cell biology. With n = 3 you can't check normality, and a single outlier dominates. A significant result at n = 3 says little about the effect size. Low power also means significant findings are likely to overestimate the effect (Button et al. 2013).
- **Normalising every control to 1** (fold change) removes control variance. Testing "is the treated group different from 1" with a one-sample t-test, or comparing against a column of exact 1s, is common and wrong. Use log ratios and paired tests.
- **"Significant vs not significant" is not a test of difference.** If WT shows a significant drug effect and KO does not, that does not mean the drug effect differs between genotypes. That requires an interaction test such as a two-way ANOVA genotype × drug term. Nieuwenhuis et al. (2011) found this error in about half of the eligible neuroscience papers in top journals (Gelman & Stern 2006).
- **What the legend should state**: n and what it is, the test, whether it was one- or two-sided, the correction for multiple comparisons, the summary statistic and error bar type, and exact p-values where possible (MDAR, Nature reporting summary, Cell STAR Methods "Quantification and statistical analysis").

## Common pitfalls and overclaims
- **Bars hide the data** (Weissgerber et al. 2015). Very different distributions (bimodal, outlier-driven, unequal n) can produce identical bar ± SEM. Prefer papers that show the points, and say so when they don't.
- **SEM used to make variability look small.** SEM is the precision of the mean, not the spread of the data. To picture the data, use SD ≈ SEM × √n.
- **"Trend toward significance"** (p = 0.06 to 0.1) presented as a weak positive result.
- **A p-value read as the probability that the hypothesis is true**, or "p < 0.001, so the effect is large". p mixes effect size with n.
- **Cherry-picked comparisons**: asterisks shown only on the pairs that worked, among many possible pairs.
- **Inconsistent n** across panels of the same experiment, which suggests exclusions without stated criteria.
- **Overclaiming the mechanism**: a significant change in one readout is presented as "X is required for Y", when it only shows X affects one measure of Y under one condition.

## Vocabulary to expand
mean · median · SD (standard deviation: spread of the data) · SEM (standard error of the mean: precision of the mean) · 95% CI (confidence interval) · n · biological vs technical replicate · experimental unit · pseudoreplication · t-test (unpaired/paired, Welch) · ANOVA (one-way, two-way, repeated measures) · post-hoc test (Tukey, Sidak, Dunnett, Bonferroni) · Mann–Whitney / Wilcoxon (rank-based, non-parametric) · interaction · mixed-effects model · ns (not significant) · \*p < 0.05, \*\*p < 0.01, \*\*\*p < 0.001, \*\*\*\*p < 0.0001 (the star code varies by journal, so check the legend) · effect size (Cohen's d) · fold change · % of control · SuperPlot.

## Example callout script
> ① The y-axis is "dendritic spines per 10 µm". These are real counts, not percentages, so you can read the size directly.
> ② The grey bar on the left is the control: littermate mice with the normal gene. The orange bar is the knockout.
> ③ Each small dot is one neuron, and the colour shows which mouse it came from. There are 3 mice per group.
> ④ The knockout bar is about 30% lower: roughly 8 spines versus 11.
> ⑤ The three stars mean p < 0.001, but check the legend. The test used neurons as n (about 40 per group). Using the 3 mice as n, the evidence is much weaker. The big coloured dots, one per mouse, still separate, which is reassuring.
> ⑥ Error bars are SEM, which looks tighter than the real spread. The dots themselves show the knockout and control distributions overlap a lot.

## Plain-language one-liner
Each bar is the average for one group. Compare the bars that differ by just one thing, look at the dots to see how much individual samples vary, and check what "n" counts before trusting the stars.

## Field notes from the corpus
From ReTeach Paper's own corpus reads (see ../bioinformatics/REPORT.md §2b).
- Box plots are the common alternative. Only about half of box-plot captions in the bioinformatics corpus define the box and whiskers (49.5%), and whisker definitions vary (DIA-NN uses the 1st–99th percentiles).

## Sources
- Weissgerber TL, Milic NM, Winham SJ, Garovic VD (2015). Beyond bar and line graphs: time for a new data presentation paradigm. *PLoS Biol* 13:e1002128. doi:10.1371/journal.pbio.1002128
- Lord SJ, Velle KB, Mullins RD, Fritz-Laylin LK (2020). SuperPlots: communicating reproducibility and variability in cell biology. *J Cell Biol* 219:e202001064. doi:10.1083/jcb.202001064
- Cumming G, Fidler F, Vaux DL (2007). Error bars in experimental biology. *J Cell Biol* 177:7–11. doi:10.1083/jcb.200611141
- Lazic SE (2010). The problem of pseudoreplication in neuroscientific studies: is it affecting your analysis? *BMC Neurosci* 11:5. doi:10.1186/1471-2202-11-5
- Aarts E, Verhage M, Veenvliet JV, Dolan CV, van der Sluis S (2014). A solution to dependency: using multilevel analysis to accommodate nested data. *Nat Neurosci* 17:491–496. doi:10.1038/nn.3648
- Nieuwenhuis S, Forstmann BU, Wagenmakers EJ (2011). Erroneous analyses of interactions in neuroscience: a problem of significance. *Nat Neurosci* 14:1105–1107. doi:10.1038/nn.2886
- Gelman A, Stern H (2006). The difference between "significant" and "not significant" is not itself statistically significant. *Am Stat* 60:328–331. doi:10.1198/000313006X152649
- Button KS et al. (2013). Power failure: why small sample size undermines the reliability of neuroscience. *Nat Rev Neurosci* 14:365–376. doi:10.1038/nrn3475
- Percie du Sert N et al. (2020). The ARRIVE guidelines 2.0. *PLoS Biol* 18:e3000410. doi:10.1371/journal.pbio.3000410
- Makin TR, Orban de Xivry JJ (2019). Ten common statistical mistakes to watch out for when writing or reviewing a manuscript. *eLife* 8:e48175. doi:10.7554/eLife.48175

## Real open-access example
- **Nat Commun 2026**, doi:10.1038/s41467-026-74904-1 (PMC13484472), **Fig. 5a**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13484472
- *What it shows (from the caption):* Representative images (left) with quantification (right) of PSVue+ PSD95 puncta in the thalamus after cortical injury or sham surgery. The caption reports ANOVA with asterisked p-values.
- *Apply this guide:* Puncta are counted per image, but the experimental unit is the mouse. Check the legend for what n counts and whether points are images, cells or animals.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
