---
id: kaplan_meier
name: Survival / Kaplan–Meier curve
family: quant_plots
related: [forest_plot, in_vivo_tumor_growth]
areas: [biotech, bioinformatics]
---

# Survival / Kaplan–Meier curve

## What it is
A step-function plot of the estimated fraction of subjects who have **not yet had an event**, over time. The event can be death, tumour reaching a size limit, relapse, seizure onset or loss of a motor milestone. It starts at 100% (or 1.0) at time 0, and each downward step is one or more events. Small vertical **tick marks** are *censored* subjects: they left observation without the event (study ended, lost to follow-up, sacrificed for histology), and they count as "still event-free" up to that tick and are then removed from the denominator. It appears in mouse tumour-model and CAR-T papers, in neurodegeneration models (survival of SOD1 mice) and in bioinformatics papers that stratify TCGA patients by gene expression.

## What question it answers
"Do subjects in group A remain event-free longer than in group B?" Usually it's treatment vs control, or high vs low expression of a gene. It answers a time-to-event question and properly uses the information from subjects whose follow-up ended early.

## How to read it, step by step
1. **Read the y-axis (what the event is) and the x-axis units** (days post-injection, months from diagnosis). "Survival" in a mouse tumour model usually means "time until a humane endpoint", not natural death.
2. **Identify the groups by colour** and find the control curve.
3. **Look at the median survival.** Read across from 50% on the y-axis to where each curve crosses it, then down to the x-axis. If a curve never drops below 50%, the median is "not reached".
4. **Compare the shapes, not just the end points.** Curves that separate early and stay apart suggest a sustained effect. Curves that converge late suggest a delay rather than a cure. Curves that cross violate the proportional-hazards assumption and make a single hazard ratio misleading.
5. **Look at the tail.** At late times very few subjects remain, so each step is huge and the estimate is unreliable. A **number-at-risk table** under the x-axis tells you how many subjects remain at each time. Many papers omit it (Morris et al. 2019 recommend including it).
6. **Look at the censoring ticks.** Many early ticks in one group mean informative loss, for example animals removed for unrelated reasons, which can bias the curve.
7. **Read the statistic.** Usually a log-rank p, sometimes a hazard ratio (HR) with a 95% CI from a Cox model. HR = 0.5 means the event rate in that group is half the control's at any given time.
8. **Check n per group** in the legend or on the plot. Mouse KM curves with 5 animals per group are common, and a single death moves the curve by 20%.

## Required controls, and what's missing if they're absent
- **A concurrent control group** treated identically: vehicle, non-targeting CAR, isotype antibody or mock-transduced T cells. Historical controls confound treatment with time and batch.
- **Randomisation to group after tumour establishment**, with tumour sizes balanced at the start (ARRIVE 2.0), and **blinded endpoint assessment** when the endpoint is a judgement such as body-condition score or tumour measurement.
- **Pre-defined humane endpoints**, so that "death" is defined the same way in every group.
- **For patient-stratification curves** (high vs low expression of gene X in TCGA): a pre-specified cut-off (median, or a validated threshold), not the "optimal" cut-off picked to minimise p. Also adjustment for known prognostic covariates such as stage, age and grade in a multivariable Cox model, and validation in an independent cohort.
- If these are absent, a separation may reflect group imbalance at baseline, endpoint subjectivity, or a cut-off chosen after seeing the data.

## Statistics and n conventions
- **n = subjects** (animals, patients). The informative quantity is the **number of events**, not n. A trial with 100 patients and 5 deaths has little power.
- **Log-rank test**: compares the whole curves and is most powerful under proportional hazards. **Gehan–Breslow–Wilcoxon**: weights early events more. **Cox regression**: gives an HR, allows covariates, and assumes proportional hazards.
- Multiple groups need pairwise log-rank tests with correction (for example Bonferroni), or a global test followed by pairwise ones.
- **The KM estimate's confidence band widens dramatically in the tail.** Medians are reported with 95% CIs in clinical work, rarely in mouse work.
- Censoring is assumed *non-informative*: the reason for censoring is unrelated to the risk of the event. In mouse studies, censoring animals that were "sick for other reasons" breaks this.

## Common pitfalls and overclaims
- **"Optimal cut-point" stratification** (cut-off chosen to minimise the p-value) in TCGA/KM-plotter analyses inflates false positives dramatically. It is very common in bioinformatics papers.
- **Prognostic read as causal.** "High gene X predicts poor survival" does not mean X drives progression. It often tracks proliferation, immune infiltrate or stage.
- **Over-reading the tail**: "50% long-term survivors" when it's 2 mice of 4 remaining.
- **Crossing curves summarised with one HR or log-rank p.**
- **"Cure" claims** from curves that are flat at the end of a short follow-up.
- **Median survival extension presented without absolute numbers.** "Doubled survival" from 10 to 20 days is different from 1 to 2 years.
- **Immortal-time bias** in clinical analyses, where group membership is defined by something that happens after time 0, for example "patients who responded".

## Vocabulary to expand
event · censoring (right-censored) · time-to-event · median survival (not reached) · number at risk · log-rank (Mantel–Cox) test · Gehan–Breslow–Wilcoxon · hazard · hazard ratio (HR) · Cox proportional-hazards model · proportional-hazards assumption · overall survival (OS) · progression-free survival (PFS) · disease-free survival (DFS) · humane endpoint · multivariable · TCGA (The Cancer Genome Atlas).

## Example callout script
> ① Every mouse starts at the top: 100% alive. Each step down is a mouse reaching the endpoint, here a tumour above 1,500 mm³.
> ② The black line is control T cells, and all those mice reached the endpoint by about day 30.
> ③ The red line is the engineered CAR-T cells. By day 30 it's still at 80%, and it stays flat to day 60.
> ④ The small ticks on the red line are mice still healthy when the experiment ended. They're counted as survivors up to that point, not as deaths.
> ⑤ Read the median: control crosses 50% around day 22, and the red curve never does ("not reached").
> ⑥ The log-rank p = 0.001 compares the whole curves. Note there are 8 mice per group, so each step is 12.5%.

## Plain-language one-liner
The line shows what share of subjects are still fine as time passes. The higher and longer a line stays up, the better that group did, but always check how many subjects are left at the right-hand end.

## Sources
- Rich JT et al. (2010). A practical guide to understanding Kaplan–Meier curves. *Otolaryngol Head Neck Surg* 143:331–336. doi:10.1016/j.otohns.2010.05.007
- Morris TP, Jarvis CI, Cragg W, Phillips PPJ, Choodari-Oskooei B, Sydes MR (2019). Proposals on Kaplan–Meier plots in medical research and a survey of stakeholder views: KMunicate. *BMJ Open* 9:e030215. doi:10.1136/bmjopen-2019-030215
- Bland JM, Altman DG (2004). The logrank test. *BMJ* 328:1073. doi:10.1136/bmj.328.7447.1073
- Altman DG, Lausen B, Sauerbrei W, Schumacher M (1994). Dangers of using "optimal" cutpoints in the evaluation of prognostic factors. *J Natl Cancer Inst* 86:829–835. doi:10.1093/jnci/86.11.829
- Percie du Sert N et al. (2020). The ARRIVE guidelines 2.0. *PLoS Biol* 18:e3000410. doi:10.1371/journal.pbio.3000410

## Real open-access example
- **EMBO J 2026**, doi:10.1038/s44318-026-00947-1 (PMC13774463), **Figure 5D, E**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13774463
- *What it shows (from the caption):* Kaplan–Meier overall-survival curves for 86 patients stratified by USP28 (cut-off = 1.9) or TM9SF3 (cut-off = 1.1) expression.
- *Apply this guide:* A good teaching case for the cut-off pitfall. Ask how the cut-offs of 1.9 and 1.1 were chosen and whether they were pre-specified. EV6 repeats the analysis in TCGA BRCA with a median cut-off (GEPIA), which is the fairer comparison.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
