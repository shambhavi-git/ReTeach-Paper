---
id: roc_benchmark
name: ROC / PR curves and method benchmarks
family: omics
related: [bar_dot_plot, scatter_correlation, heatmap]
areas: [bioinformatics]
---

# ROC / PR curves and method benchmarks

## What it is
The standard evidence panel in computational-methods papers: "our tool is better". It comes in several forms, often side by side:
- **ROC curve** (receiver operating characteristic): true-positive rate (sensitivity, recall) against false-positive rate (1 − specificity) as the classifier's score threshold sweeps from strict to lenient. The diagonal is random guessing. Summarised by **AUROC** (0.5 = chance, 1 = perfect).
- **Precision–recall (PR) curve**: precision (of the things called positive, the fraction that are right) against recall. The chance baseline is a horizontal line at the **fraction of positives** in the data, not 0.5. Summarised by **AUPRC** or average precision.
- **Benchmark bar, dot or box plots**: a metric (AUROC, F1, accuracy, ARI for clustering, Pearson r for predictions, runtime, memory) per method, per dataset. Often a **heatmap or "funky" rank table** of methods × datasets, with the new method in bold or a highlighted colour.
- **Scaling plots**: runtime or memory against number of cells, reads or samples, on log–log axes.

## What question it answers
"Does this method recover known truth better than existing methods, on which kinds of data, and at what cost?" A well-designed benchmark also answers *when* the method fails. A poorly designed one answers only "on the datasets we chose, with the settings we chose, our method wins."

## How to read it, step by step
1. **Identify the ground truth.** What counts as a "positive": experimentally validated interactions, simulated data, held-out labels, curated annotations? Simulated truth favours methods whose assumptions match the simulator. Curated truth is incomplete, so "false positives" may be undiscovered true positives.
2. **Check the class balance.** If positives are rare (1 binding site per 1,000 windows, 1 pathogenic variant per 100), **ROC curves look flattering** because the huge number of true negatives keeps the false-positive rate low. The PR curve is the informative one in that case (Saito & Rehmsmeier 2015). Find the PR baseline (= prevalence) and judge AUPRC against it, not against 0.5.
3. **Find how training and test data were split.** This is where most inflated results come from. Splitting randomly by *rows* lets near-duplicates (homologous proteins, overlapping genomic windows, cells from the same patient, adjacent time points) fall on both sides. Good splits are by protein family or sequence-identity cluster, by chromosome, by patient or donor, by lab or batch, or by time (Kapoor & Narayanan 2023; Whalen et al. 2022).
4. **Look at the comparison methods.** Were competitors run with default parameters while the new method was tuned on the same data? Are recent strong baselines included, and simple ones (logistic regression, a nearest-neighbour or "predict the majority class" baseline, sequence-identity transfer)? A deep model that barely beats logistic regression is a different paper from one that beats AlphaFold.
5. **Look across datasets, not at the average.** Does the method win everywhere, or on the authors' own datasets only? Look for an independent or external test set, ideally from a different lab or technology.
6. **Look for uncertainty.** Are there error bars (cross-validation folds, bootstrap CIs, multiple random seeds)? Differences in AUROC of 0.01–0.02 are often within noise.
7. **Read the operating point.** For practical use, what matters is precision at a usable recall, or the false-positive rate at the threshold actually used, not the area under the whole curve.
8. **Check cost**: runtime, memory and hardware (GPU vs CPU) on the scaling plot. An improvement that needs 100× the compute is a trade-off, not a win.

## Required controls, and what's missing if they're absent
| Control | Why it matters | If it's absent |
|---|---|---|
| Truly held-out test set, never used for model selection or tuning | Measures generalisation | Performance is overestimated, sometimes dramatically (data leakage) |
| Split respecting dependence (homology, chromosome, patient, batch) | Prevents memorisation | The model may learn to recognise near-duplicates, not biology |
| Simple and strong baselines | Shows what the added complexity buys | Can't tell whether the method adds anything |
| Competitors run fairly (tuned or with recommended settings, same inputs) | Avoids the self-assessment trap | Developers' own benchmarks systematically favour their own method (Norel et al. 2011) |
| Multiple independent datasets, including external ones | Tests robustness across technologies and labs | Wins may be specific to one dataset's quirks |
| Negative controls (shuffled labels, scrambled sequences) | Shows performance collapses to chance when there's no signal | Leakage or artefacts can't be excluded |

## Statistics and n conventions
- **n is the number of independent test units**, which depends on the question: datasets for a general benchmark, proteins/patients/loci within a dataset. Thousands of correlated test examples from 3 patients are closer to n = 3 for "does it generalise to new patients".
- Report variability across CV folds, seeds or bootstrap resamples. AUROCs can be compared with DeLong's test on the same test set, and benchmark rankings across datasets with rank-based summaries.
- **Accuracy is misleading under imbalance.** 99% accuracy is trivial when 99% of examples are negative. Prefer balanced accuracy, MCC, F1 or AUPRC.
- Weber et al. (2019) and the DOME recommendations (Walsh et al. 2021) set out what a credible benchmark reports: data provenance and splits, optimisation, model availability, and evaluation metrics with uncertainty.

## Common pitfalls and overclaims
- **Data leakage**: preprocessing or feature selection done on the full dataset before splitting, near-duplicates across splits, or label information hiding in features (e.g. batch identity). Kapoor & Narayanan (2023) documented leakage across many fields applying ML.
- **ROC curves shown for heavily imbalanced problems** without PR curves.
- **The self-assessment trap.** The new method wins on every dataset its developers chose. Independent benchmarks often reorder rankings.
- **Tuning on the test set**, including choosing the "best" architecture or threshold after looking at test results.
- **Cherry-picked metrics.** Five metrics computed and the two the method wins on shown in the main figure.
- **"State of the art" by a margin smaller than the run-to-run variance.**
- **Simulated data designed with the same assumptions as the method.**
- **Overclaiming biological insight** from a predictor. High AUROC shows the features carry signal, not that the model learned the mechanism (feature-attribution maps are hypotheses too).

## Vocabulary to expand
ROC (receiver operating characteristic) · AUROC / AUC · sensitivity / recall / true-positive rate · specificity · false-positive rate · precision / positive predictive value · PR curve · AUPRC / average precision · prevalence / class imbalance · F1 score · MCC (Matthews correlation coefficient) · balanced accuracy · threshold / operating point · ground truth · training / validation / test set · cross-validation (k-fold) · data leakage · out-of-distribution · baseline · ablation · ARI (adjusted Rand index) · overfitting · hyperparameters.

## Example callout script
> ① This plot asks how well each tool separates real binding sites from non-sites. Up and left is better, and the dashed diagonal is guessing.
> ② The red curve, the new method, sits highest, with an area under the curve of 0.94 versus 0.89 for the next best.
> ③ But only about 1 in 50 regions is a real site, so this kind of plot flatters everyone. Panel B shows the fairer version, precision versus recall.
> ④ In panel B the gap is bigger and more meaningful: at 50% of sites found, the new method is right 70% of the time and the old one 45%. Guessing would be right 2% of the time (the dashed line).
> ⑤ The test chromosomes (8 and 9) were never used in training, so the method isn't just recognising regions it has already seen.
> ⑥ Panel C repeats this on four datasets from other labs. It wins on three and ties on one, which is a more honest picture than a single dataset.

## Plain-language one-liner
These plots score how well each tool finds the right answers without too many false alarms. Check what counted as "right", whether the test data was truly new to the tool, and whether rare positives make the scores look better than they are.

## Field notes from the corpus
From ReTeach Paper's own corpus reads (see ../bioinformatics/REPORT.md §2b).
- Metric direction and transforms vary. Some papers plot '1 − ASW batch' or rank sums where lower is better. Read each axis title before comparing.
- Composite scores hide choices: the weighting (e.g. 40/60 across tasks), how failed runs are scored, and rows not shown (scIB Fig 2a hides 55 rows).
- The PR baseline equals the positive rate, and it is often drawn as an unlabelled grey line. Single-point comparators may be letter-coded only in the caption (Fulco 2019 ABC model, Fig 3a).

## Sources
- Saito T, Rehmsmeier M (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLoS One* 10:e0118432. doi:10.1371/journal.pone.0118432
- Weber LM et al. (2019). Essential guidelines for computational method benchmarking. *Genome Biol* 20:125. doi:10.1186/s13059-019-1738-8
- Walsh I et al. (2021). DOME: recommendations for supervised machine learning validation in biology. *Nat Methods* 18:1122–1127. doi:10.1038/s41592-021-01205-4
- Kapoor S, Narayanan A (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns* 4:100804. doi:10.1016/j.patter.2023.100804
- Whalen S, Schreiber J, Noble WS, Pollard KS (2022). Navigating the pitfalls of applying machine learning in genomics. *Nat Rev Genet* 23:169–181. doi:10.1038/s41576-021-00434-9
- Norel R, Rice JJ, Stolovitzky G (2011). The self-assessment trap: can we all be better than average? *Mol Syst Biol* 7:537. doi:10.1038/msb.2011.70
- Greener JG, Kandathil SM, Moffat L, Jones DT (2022). A guide to machine learning for biologists. *Nat Rev Mol Cell Biol* 23:40–55. doi:10.1038/s41580-021-00407-0

## Real open-access example
- **Nat Commun 2026**, doi:10.1038/s41467-026-71196-3 (PMC13194984), **Fig. 1e**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13194984
- *What it shows (from the caption):* ROC curves of model performance on an exposure-classification task under a small-sample setting (n = 2,000).
- *Apply this guide:* Ask how train and test were split, what the class balance is (and so whether a PR curve is the better plot), and which baselines were run with tuned parameters.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
