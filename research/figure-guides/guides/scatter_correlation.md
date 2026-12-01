---
id: scatter_correlation
name: Scatter plot / correlation / regression
family: quant_plots
related: [bar_dot_plot, pca_plot, correlation_matrix, roc_benchmark]
areas: [neurobiology, biotech, bioinformatics]
---

# Scatter plot / correlation / regression

## What it is
Two continuous measurements plotted against each other, one point per observation: an animal, cell, gene, patient, sample or method. A fitted line (linear regression, sometimes with a shaded 95% confidence band) and a statistic (Pearson r, Spearman ρ, R², slope, p) are often added. Common biology uses:
- **Biological association**: behaviour score vs neuronal activity, protein level vs tumour size.
- **Reproducibility**: replicate 1 vs replicate 2, screen A vs screen B, log2FC in RNA-seq vs qPCR.
- **Method agreement or validation**: predicted vs measured, new tool vs gold standard.
- **Genome-scale comparisons**: log2FC in condition A vs B for every gene, often with quadrants highlighted.

## What question it answers
"Do these two quantities go up and down together, how tightly, and with what slope?" For replicate and validation plots: "Does this measurement reproduce, or agree with an established method?"

It does **not** establish that one causes the other, and a correlation coefficient doesn't tell you whether two methods *agree* (they can correlate perfectly and still differ by a factor of 2).

## How to read it, step by step
1. **Read both axes**: units, and whether they're log-scaled. Log axes make multiplicative relationships look linear and compress outliers. Note which variable is on x (conventionally the predictor or reference).
2. **Identify what one point is.** Then check whether the points are independent. Points from the same animal, cell or gene family, or repeated measures across time, violate the independence assumption behind the p-value.
3. **Look at the cloud before the number.** Is the relationship linear, curved, or a cloud with one far-off point? Anscombe (1973) showed four datasets with nearly identical r and regression lines but completely different shapes.
4. **Find influential points** (high leverage): an extreme point at the end of the x-range can create a "correlation" on its own. Mentally cover it and ask whether the trend survives.
5. **Read the statistic correctly.** r is between −1 and 1. R² is the fraction of variance explained, so r = 0.5 means R² = 0.25, i.e. 75% of the variance is unexplained. Spearman ρ uses ranks and is robust to outliers and non-linearity. p only says the correlation isn't zero, and with genome-scale n, a tiny r is "significant".
6. **Check for hidden groups.** Are points coloured by condition, batch, sex or experiment? A correlation across groups can reverse within each group (Simpson's paradox). Two separate clusters connected by a line give a strong r without any within-group relationship.
7. **For agreement or validation plots**, look for the identity line (y = x), not just the fit. Points systematically above or below it mean bias, and a slope ≠ 1 means proportional disagreement. A Bland–Altman plot (difference vs mean) is the right tool for agreement.
8. **Ask how the points were selected.** Correlations between "responsive" neurons' activity and behaviour, after selecting neurons for correlating with behaviour, are circular.

## Required controls, and what's missing if they're absent
- **A null or shuffled distribution** for correlations computed among many variables (neurons, genes). Many tests will produce some large r by chance.
- **Covariates measured** (age, sex, batch, cell size, sequencing depth) and partialled out. Two variables both driven by a third (e.g., overall activity level, library size) will correlate.
- **A held-out or independent dataset** for predictive claims ("X predicts Y"). In-sample fit always overestimates prediction.
- **For replicate scatter plots, truly independent replicates** (separate biological samples processed separately). Technical replicates correlate almost perfectly and say little about reproducibility.
- **The identity line, with bias estimates** for method-agreement claims.

## Statistics and n conventions
- **n = independent observations.** For cells nested in animals, the correlation should be computed at the animal level or modelled hierarchically (Aarts et al. 2014). Otherwise p is inflated.
- **Pearson r** assumes a linear relationship and is sensitive to outliers. **Spearman ρ** assumes a monotonic relationship. Report which one, and n, and preferably a 95% CI for r. With n = 10, the 95% CI around r = 0.6 spans roughly from near 0 to about 0.9.
- **Regression slope vs correlation**: the slope answers "how much Y changes per unit X", and r answers "how tightly". Ordinary least squares assumes X is measured without error, and when both variables are noisy, the slope is biased toward 0 (regression dilution).
- **Multiple correlations** (gene–gene, neuron–behaviour matrices) need FDR correction.
- **Regression to the mean**: if subjects are selected for extreme baseline values, their follow-up values move toward the mean regardless of treatment. Plots of change vs baseline show a spurious negative correlation (Barnett et al. 2005).

## Common pitfalls and overclaims
- **Correlation read as causation** ("activity in region X drives behaviour Y"), especially when both co-vary with arousal or movement (Altman & Krzywinski 2015).
- **Outlier-driven correlations**: one or two points at the extreme create the whole effect.
- **Restricted range**: sampling only part of the x-range weakens r, so the absence of correlation in a narrow range doesn't mean no relationship.
- **Ecological fallacy**: correlations across group means (e.g., across brain regions or species) read as applying to individuals.
- **"High correlation = good agreement"** in method comparisons.
- **Pseudoreplication**: hundreds of cells from 3 animals plotted as independent points with p = 10⁻²⁰.
- **Part–whole correlations**: correlating X with X + Y, or a ratio with its own denominator, produces correlation by construction.
- **Spurious genome-wide correlations** driven by expression level or GC content, when variables share a common technical factor.

## Vocabulary to expand
Pearson r · Spearman ρ (rho) · Kendall τ · R² (coefficient of determination) · slope · intercept · linear regression · 95% confidence band vs prediction band · residual · outlier · leverage / influential point · identity line (y = x) · Bland–Altman plot · partial correlation · covariate / confounder · Simpson's paradox · regression to the mean · regression dilution · log scale · restricted range · cross-validation / held-out data.

## Example callout script
> ① Each dot is one mouse. Left to right is how active the neurons were (average response), and bottom to top is how well the mouse performed the task.
> ② The dots rise from lower left to upper right. More activity goes with better performance, with r = 0.62 across 14 mice.
> ③ Squaring it, about 38% of the differences in performance line up with activity. Most of the variation comes from something else.
> ④ Cover the top-right dot with a finger. The rest still trend upward, but more weakly. One mouse is doing a lot of the work here.
> ⑤ Open and filled dots are the two sexes, and the trend appears in both, which is reassuring.
> ⑥ This shows the two go together, not that the activity causes the better performance. Panel G tests that by silencing the neurons.

## Plain-language one-liner
Each dot is one sample measured two ways. If the dots line up, the two measures move together, but look for single dots pulling the line, and remember that moving together doesn't mean one causes the other.

## Sources
- Altman N, Krzywinski M (2015). Association, correlation and causation. *Nat Methods* 12:899–900. doi:10.1038/nmeth.3587
- Anscombe FJ (1973). Graphs in statistical analysis. *Am Stat* 27:17–21. doi:10.1080/00031305.1973.10478966
- Bland JM, Altman DG (1986). Statistical methods for assessing agreement between two methods of clinical measurement. *Lancet* 327:307–310. doi:10.1016/S0140-6736(86)90837-8
- Barnett AG, van der Pols JC, Dobson AJ (2005). Regression to the mean: what it is and how to deal with it. *Int J Epidemiol* 34:215–220. doi:10.1093/ije/dyh299
- Aarts E et al. (2014). A solution to dependency: using multilevel analysis to accommodate nested data. *Nat Neurosci* 17:491–496. doi:10.1038/nn.3648
- Makin TR, Orban de Xivry JJ (2019). Ten common statistical mistakes to watch out for when writing or reviewing a manuscript. *eLife* 8:e48175. doi:10.7554/eLife.48175
- Kriegeskorte N et al. (2009). Circular analysis in systems neuroscience: the dangers of double dipping. *Nat Neurosci* 12:535–540. doi:10.1038/nn.2303

## Real open-access example
- **PLoS Biol 2026**, doi:10.1371/journal.pbio.3004037 (PMC13638041), **Fig 5**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13638041
- *What it shows (from the caption):* A scatter plot directly comparing age effects (partial R²) estimated in two independent developmental cohorts (HCPD and HBN), with Spearman correlation.
- *Apply this guide:* Each point is a brain region, not a person, and neighbouring regions are not independent. Read the correlation as replication of a pattern, not as a test with n = number of regions.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
