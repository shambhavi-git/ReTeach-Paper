# Figure examples from the deep reads (biotech / molecular & cell biology)

Each entry is a real panel from a paper read figure by figure. "What a reader must know" is written
as the reading guide PaperLens would need in order to teach that panel honestly.

All quotations are from the Europe PMC JATS full text of the paper named. Panel letters follow the
paper's own lettering.

---

## 1. Western blot / immunoblot

### 1a. Quantified blot where the quantification uses a *different exposure* of the same blot
**Branon et al. 2018, "Efficient proximity labeling in living cells and organisms with TurboID and miniTurbo", Nat Biotechnol, PMC6126969 — Fig. 2a,b**

> "(b) Quantitation of experiment in (a). For shorter timepoints (-biotin and 10 min), we used a
> longer-exposure image of the same blot, shown in Supplementary Figure 6a; for longer timepoints
> (1, 6, 18 hr), we used a shorter-exposure image of the blot in (a), shown in Supplementary Figure 6b."

The bar chart in 2b is therefore **not** a quantification of the image printed in 2a. It is a
composite across two exposures, both living in the supplement. A reader who quantifies what they see
in 2a will not reproduce 2b.

Also in the same figure: "Quantitation excludes self-biotinylation band" (Fig. 1g) — the asterisked
band visible in the image is deliberately removed from the number. And normalisation is
"Sum intensity of each lane is divided by the sum intensity of the ligase expression band; ratios are
normalized to that of BioID/18 hours, which is set to 1.0" — so every value is relative to one
condition that is fixed at 1 by definition and carries no error of its own.

**What a reader must know to read a Western blot correctly**
- A blot image is **not** quantitative. Film and CCD response saturate; a band that looks twice as dark
  is not twice as much protein. Only the accompanying quantification (if any) is a measurement, and
  only if it comes from unsaturated exposures.
- Which lane is the **loading control** (GAPDH, actin, tubulin, vinculin) and whether it is flat across
  lanes. If the loading control itself varies, the experimental lanes cannot be compared.
- What the signal is normalised **to**, and which condition was set to 1. A condition fixed at 1.0
  has no error bar by construction, so "significance" against it is often meaningless.
- How many times the blot was repeated, and whether the printed image is one representative or the
  one that was quantified.
- Whether the lanes shown are contiguous on the original membrane or spliced; that is only visible in
  the uncropped source image.
- Molecular weight markers, and whether the band is at the expected size. See 1b.

### 1b. Antibody specificity proven by genetic knockout, and uncropped blots as source data
**Donovan et al. 2018, "Thalidomide promotes degradation of SALL4…", eLife, PMC6156078 — Fig. 2 and Fig. 2—figure supplement 1J,K**

> "(J) To validate the specificity of the antibody used, we transfected Kelly or HEK293T cells with a
> plasmid expressing mCherry, Cas9, and one of three guide RNAs … targeting the SALL4 gene … for
> sgRNA1 and sgRNA2 a loss of the specific bands for SALL4 was observed in accordance with the
> antibody being specific for SALL4. sgRNA3 had no effect, which is likely to be because of an
> ineffective sgRNA."

And the figure carries a labelled source-data item:

> "Figure 2—source data 1. Uncropped immunoblots. (A−J) Uncropped western blots with the corresponding
> main or supplementary figure numbers shown. GAPDH loading control is presented with each plot.
> Size markers (kDa) are indicated. Cyan boxes highlight the cropped segment presented in main or
> supplementary figures. SALL4 is expressed in two isoforms, which we observe at 150 and 100 kDa
> apparent molecular weights."

This is the best-practice case: the reader can see what was cropped away, the antibody is validated
against a genetic null, and the two-band pattern is explained in advance so a reader does not call it
a non-specific band.

**Teaching point:** the two bands are the *expected* result here, not contamination. Without the
caption's isoform sentence, a trained reader would flag the blot as dirty. This is exactly the kind
of sentence that must be surfaced next to the image rather than left at the end of a long caption.

---

## 2. Gels (electrophoresis, EMSA, cleavage assays)

**Anzalone et al. 2019, "Search-and-replace genome editing without double-strand breaks or donor DNA", Nature, PMC6907074 — Fig. 1d,e and Extended Data Fig. 1a**

> "(d) In vitro primer extension assays with 5'-extended pegRNAs, pre-nicked dsDNA substrates
> containing 5'-Cy5 labeled PAM strands, dCas9, and a commercial M-MLV RT variant … After 1 hour,
> reactions were analyzed by denaturing PAGE, visualizing Cy5 fluorescence."
> "Images in (d-f) are representative of n=2 independent replicates. For gel source data, see
> Supplementary Figure 1."

Extended Data Fig. 1a is an EMSA: "Electrophoretic mobility shift assays with dCas9, 5'-extended
pegRNAs and 5'-Cy5-labeled DNA substrates."

**What a reader must know**
- What is **labelled** and therefore what is actually visible. Here only the Cy5-labelled PAM strand
  is seen; the other strand, the protein and the RNA are invisible on this gel.
- Denaturing vs native: a denaturing gel reports length; a native gel (EMSA) reports binding, i.e. a
  shift up means a complex formed, not that more material is present.
- n=2 for a landmark figure is a feasibility demonstration, not a measurement. The paper is honest
  about this, and a walkthrough should say so rather than imply the mechanism was quantified here.
- "Gel source data" lives in the supplement; the main-text image is cropped.

---

## 3. Flow cytometry and gating

**Klichinsky et al. 2021, "Human chimeric antigen receptor macrophages for cancer immunotherapy", Nat Biotechnol, PMC7883632 — Fig. 1e,f,g,i**

> "(e) Representative FACS plot of CD46 expression on primary human macrophages (blue) or isotype
> control (red). This graph is representative of n = 10 human donors."
> "(g) CAR expression on macrophages derived from n = 10 human donors 48 h after Ad5f35-CAR transduction."
> "(i) FACS-based phagocytosis of HER2− (MDA-468) or HER2+ (SKOV3) target tumor cells by UTD or CAR-M.
> Statistical significance was calculated with one-way ANOVA with multiple comparisons, and data
> represent n = 3 technical replicates (representative of at least three individual experiments)."

And from Chen et al. 2018, Nat Biotechnol, PMC6126969 — Fig. 1c (yeast display sort):

> "The y-axis shows biotinylation extent, and the x-axis quantifies ligase expression level … Percentage
> of cells in upper right quadrant (Q2/(Q2+Q4)) shown in top right of each graph."

**What a reader must know**
- The **isotype or unstained control** defines where "positive" begins. Panel 1e shows it explicitly
  (red); many papers do not, and then the gate is an assertion.
- A quadrant percentage is only interpretable with the gate's provenance: here the number quoted is
  Q2/(Q2+Q4), i.e. a *ratio within the expressing population*, not a percentage of all cells. Reading
  it as "% of cells" would be wrong.
- Gating hierarchy (live → singlets → lineage → marker) usually appears only in a supplementary
  figure. The main panel is the last gate in a chain the reader cannot see.
- "Representative of n = 10 donors" means the plot is one donor; the donor-to-donor spread is in 1g.
  The two panels must be taught together, not separately.
- "n = 3 technical replicates (representative of at least three individual experiments)" — the n used
  for the ANOVA is technical, i.e. the same cells split three ways. That is pseudoreplication for a
  claim about donors or about biology; the honest n is the number of independent experiments.

---

## 4. Dose–response curves

**Donovan et al. 2018, eLife, PMC6156078 — Fig. 2A–D**

> "(A) H9 hESC were treated with increasing concentrations of thalidomide, lenalidomide, pomalidomide,
> or DMSO as a control. Following 24 h of incubation, SALL4 and GAPDH protein levels were assessed by
> western blot analysis."
> "(C) Kelly cells were treated with increasing concentrations of thalidomide and co-treated with 5 µM
> bortezomib, 5 µM MLN4924, 0.5 µM MLN7243, or DMSO as a control."
> "(D) Parental Kelly cells or two independent pools of CRBN-/- Kelly cells were treated with increasing
> concentrations of thalidomide."

**What a reader must know**
- The **vehicle control** (here DMSO) anchors the top of the curve; without it the dose axis has no zero.
- A dose–response read out by Western blot is a *series of blots*, not a fitted curve. There is no
  IC50 here, and claiming one would overstate the data.
- Panels C and D are the mechanistic controls, not repeats: C shows the effect disappears when the
  proteasome/neddylation/ubiquitination machinery is blocked; D shows it disappears in CRBN knockout.
  A dose–response alone shows correlation with dose; these two panels are what make it causal.
- For fitted curves elsewhere in the corpus, the reader needs: how many points define the plateau,
  whether the top and bottom were fitted or fixed, and whether the x-axis is log.

**Richter et al. 2020, Nat Biotechnol, PMC7357821 — Fig. 2d (kinetics, not dose)**

> "The data were fit to a single exponential equation to extract apparent first-order deamination rate
> constants … Data are represented as the mean±s.d. from three independent experiments."
> Text: "kapp of deoxyadenosine deamination is 590-fold higher for ABE8e than for ABE7.10
> (0.59±0.034 min−1 for ABE8e versus 0.0010±0.00030 min−1 for ABE7.10)".

The headline "590-fold" is a ratio of two fitted constants, each with its own error. A reader should
know that the fold-change inherits both errors and that the slow enzyme's constant (0.0010 min−1) is
the less well-determined of the two.

---

## 5. Editing-efficiency plots (CRISPR / base & prime editing)

**Richter et al. 2020, Nat Biotechnol, PMC7357821 — Fig. 2e,f,g; Fig. 3a,b,e; Fig. 4a,b**

> "(e) Base editing in HEK293T cells by SpABE7.10 versus SpABE8e … for the two nucleotides with the
> highest editing efficiency within each protospacer … For editing across the entire protospacer for
> each site and indel frequencies, see Supplementary Figs. 4-6."

This is the single most important caption sentence in the paper for an honest reading: the main figure
shows only **the best two positions**, and both the full editing window and the indel (byproduct)
frequencies are in the supplement.

> "(a) DNA off-target analysis comparing ABE7.10 plasmid delivery, ABE8e plasmid delivery, and ABE8e
> RNP delivery at site 5 (HBG), site 6 (VEGFA3), and EMX1. Editing efficiencies and
> on-target:off-target editing ratios are shown."
> Text: "We observed an increase in editing at six of the nine off-target sites when comparing ABE8e to
> ABE7.10, but the ratio of on-target to off-target editing was comparable at all but two sites."

**Anzalone et al. 2019, Nature, PMC6907074 — Fig. 2a,b and Fig. 4**

> "Editing efficiencies reflect sequencing reads that contain the intended edit and do not contain
> indels among all treated cells, with no sorting. Values and error bars reflect mean±s.d. of n=3
> independent biological replicates."

**What a reader must know**
- **The denominator.** "Among all treated cells, with no sorting" is a much harder number than
  "% of sorted/GFP-positive cells". The same experiment can read 5% or 40% depending on this choice,
  and papers vary. This sentence must be surfaced with the panel.
- **Intended edit vs indels.** A high "editing" bar is only good news if the byproduct rate is low.
  Prime editing reports them together; many base-editing figures put indels in the supplement.
- **Which position in the protospacer.** Base editors have a window; quoting the best position
  flatters the editor. "The two nucleotides with the highest editing efficiency" is a selection.
- **Assay sensitivity.** T7E1 (used in PMC6401248, Fig. 1a) saturates and under-reports high editing;
  amplicon deep sequencing is quantitative. They are not interchangeable, and T7E1 numbers should not
  be compared with sequencing numbers across papers.
- **On-target:off-target ratio** is the right summary statistic, not off-target alone — an editor that
  edits everything more will look worse on raw off-target and identical on ratio.
- **Delivery format matters:** in Fig. 3a, plasmid vs RNP delivery of the *same* editor changes
  off-target editing by up to 1,300-fold. Delivery is part of the result, not a method detail.

---

## 6. Survival curves (Kaplan–Meier)

**Klichinsky et al. 2021, Nat Biotechnol, PMC7883632 — Fig. 2c,h**

> "(c) Kaplan-Meier survival curve (median survival, 88.5 d (CAR) versus 63 d (Empty), P = 0.0047).
> Statistical significance was calculated using the log-rank Mantel-Cox test with df = 2."

**Rafiq et al. 2018, Nat Biotechnol, PMC6126939 — Fig. 2d,f**

> "(d) C57BL/6 mice were injected i.p. with ID8 tumor cells and treated with CAR-T cells, 250 μg
> RMP1–14 mAb or a combination of both 7 days later … (*p=0.004 by Log-rank Mantel-Cox Test, with a
> 95% Confidence Interval (CI) of 0.4 to 0.9). Data shown is from 2 independent experiments."
> "(f) … Long term surviving mice in the 4H11m28mZ/RMP1–14 T cell cohort were re-challenged with a
> second inoculation of ID8 cells and compared to naïve untreated ID8-innoculated mice."

**What a reader must know**
- A survival curve needs the **number at risk** per arm, which is almost never printed on the panel.
  Late separations resting on two or three animals look dramatic and mean little.
- **df = 2** in the CAR-M caption signals the log-rank test compared *three* arms, not the two whose
  medians are quoted. The quoted p-value is for the global test, so claiming it for the CAR-vs-Empty
  pair is a (very common) slip.
- What the endpoint actually is — death, or a humane endpoint such as tumour size or weight loss.
  This lives in Methods and changes what "survival" means.
- Re-challenge experiments (Fig. 2f) compare survivors against naïve mice. The survivors are a
  selected population — they already survived once — so this shows memory, not efficacy.

---

## 7. Microscopy and its quantification

**Klichinsky et al. 2021, Nat Biotechnol, PMC7883632 — Fig. 2d,e**

> "(d) Lungs from mice with metastatic disease were assessed with dual immunohistochemical analysis
> (tumor: anti-GFP, brown; macrophage detection: anti-human CD68, red). Each panel shows low (left),
> medium (middle) and high (right) power view. The experiment was performed once."
> "(e) Quantification of GFP+ tumor cells in n = 5 random ×20 high-power fields per slice, with two
> slices per mouse and two mice per group. Analysis was done by an observer who was blinded to
> treatment group allocation. Data are presented as the mean, with statistical significance calculated
> using multiple two-sided t-tests."

This pair is the model case for teaching microscopy quantification:
- The image (d) is **n = 1 experiment**. The paper says so.
- The quantification (e) has a clear sampling hierarchy: 5 fields → 2 slices → 2 mice → per group.
  The true biological n is **2 mice**, not 20 fields. Statistics run on fields treat fields as
  independent, which they are not.
- Blinding is stated for this panel only — worth surfacing, because it is rare (and here, honest).
- "multiple two-sided t-tests" with no correction named.

**What a reader must know generally**
- Scale bar and magnification; only 14% of main-figure captions in the corpus mention a scale bar.
- What each colour is, and whether brightness/contrast was adjusted identically across conditions.
- Whether the image shown is representative, and of how many fields/animals.
- The sampling hierarchy behind any quantification, and which level the statistics used.

---

## 8. Mechanism schematics

**Anzalone et al. 2019, Nature, PMC6907074 — Fig. 1b,c; Fig. 3a**

> "(c) The PE:pegRNA complex binds the target DNA and nicks the PAM-containing strand. The resulting
> 3' end hybridizes to the primer-binding site, then primes reverse transcription of new DNA containing
> the desired edit using the RT template of the pegRNA. Equilibration between the edited 3' flap and the
> unedited 5' flap, cellular 5' flap cleavage and ligation, and DNA repair results in stably edited DNA."
> "(a) Overview of prime editing by PE3. After initial synthesis of the edited strand, 5' flap excision
> leaves behind a DNA heteroduplex … Mismatch repair resolves the heteroduplex to give either edited or
> non-edited products. Nicking the non-edited strand favors repair of that strand…"

**Richter et al. 2020, Nat Biotechnol, PMC7357821 — Fig. 1a,b,c (PACE selection circuit)**

> "(b) The selection circuit in PANCE or PACE … Plasmid P1 (purple) contains gene III driven by a T7
> promoter and an sgRNA … Plasmid P3 (green) expresses a T7 RNAP that contains two stop codons that can
> be corrected to arginine and glutamine upon adenine base editing; this editing event drives expression
> of gene III."

**What a reader must know**
- A schematic is a **hypothesis or a design**, not evidence. Fig. 1c of the prime editing paper is the
  proposed mechanism; the evidence that it happens is in Figs. 1d–f and 2.
- Which arrows in the schematic are supported by a panel in *this* paper and which are imported from
  prior work. This mapping is exactly what a walkthrough should make explicit, and it is never
  written down in the paper.
- For selection/screen schematics (PACE), the reader must understand the **coupling**: what makes the
  desired activity necessary for survival. Everything downstream is only as good as that link.
  Here, base editing → stop codon repair → T7 RNAP → gene III → infectious phage.

---

## 9. Where the claim really lives: main figure vs supplement

**Richter et al. 2020, PMC7357821, Fig. 2e caption:** "For editing across the entire protospacer for
each site and indel frequencies, see Supplementary Figs. 4-6." — the safety-relevant half of the
result is not in the main figure.

**Branon et al. 2018, PMC6126969, text:** "We found that R118S is ~2-fold more active than R118G under
identical conditions (Supplementary Figure 1, Supplementary 2 for all full blot images,
Supplementary Note 1), and hence we selected this mutant rather than BioID as our starting template
for evolution." — the choice of starting template, which determines the whole evolution campaign,
rests entirely on supplementary data.

**Kleinstiver et al. 2019, PMC6401248, Fig. 1d:** "P values in Supplementary Table 8" — the figure
shows asterisks; the actual p-values are in a supplementary table.

**Rafiq et al. 2018, PMC6126939, Fig. 2b and 3c,f,g:** every Western blot panel in the paper points to
a Supplementary Figure for the full blot ("Fig. 2b, Supplementary Fig. 2"; "Fig. 3c and Supplementary
Fig. 4a"; "Fig. 3f and Supplementary Fig. 4b"; "Fig. 3g and Supplementary Fig. 4c").

Measured across the deep-read papers, the share of result-bearing sentences that cite **only**
supplementary material (never a main figure) ranged from 8% to 77%.

---

## 10. Caption-to-panel mapping failures (machine-readability)

**Mariathasan et al. 2018, "TGFβ attenuates tumour response to PD-L1 blockade…", Nature, PMC6028240 — Fig. 1**

The caption as served in the JATS runs panels together and truncates mid-sentence:

> "c, CD8+ Teff signature quartiles (Q1: lowe are significantly associated with overall survival
> (likelihood ratio test p = 0.0092). d–e, TMB is positively associated with response to atezolizumab
> … f–g, There is a significant association between DDR mutation status and (f) response … and (g) TMB"

Here panel c's text is cut off ("Q1: lowe"), and d–e, f–g, h–i are delivered as merged blocks. A
naive splitter produces panels that do not line up with the image. This paper also has **no Results
section at all** in the open full text — only Methods, Extended Data and Supplementary Material.

**Abudayyeh et al. 2018, "Transcriptome Engineering with RNA-Targeting Type VI-D CRISPR Effectors", Cell, PMC5910255 / Gootenberg et al. 2018, Science, PMC5961727**

Cell/Science captions run labels together with no space: "…orthogonal collateral activity of Class 2
enzymesA) Schematic of assay…B) Collateral activity of LwaCas13a…". The first panel letter is glued
to the last word of the title, so a delimiter-based parser misses panel A entirely and then, if it
requires the run to start at "a", discards the whole figure.

---

## 11. Screen-ranking plots (pooled CRISPR screens)

**Doench lab 2018, "Optimized libraries for CRISPR-Cas9 genetic screens with multiple modalities", Nat Commun, PMC6303322 — Fig. 1a–h, Fig. 2b,c**

> "a Area under the curve analysis of cell viability screens for core essential (solid line),
> non-essential (dashed line), and non-targeting (dotted line) gene sets in the Brunello and GeCKOv2
> library screened in A375 cells."
> "f Subsampling analysis calculating the ROC-AUC of n sgRNAs per gene in three different libraries.
> Error bars represent s.d. calculated from different iterations of library sampling."
> "b … Two-tailed Welch's t-test was used to compare the distributions within each bin and p-values are
> indicated. The number of sgRNAs in each comparison is shown at the bottom."
> "c … Error bars represent the range of two or three biological replicates for screens with the
> original and modified tracrRNA, respectively."

**What a reader must know**
- A screen plot has **no meaning without its control gene sets**. Here everything rests on 1,580
  gold-standard essential and 927 non-essential genes plus non-targeting guides. The "performance" of
  a library is defined as separation between these sets, not as biological discovery.
- **Non-targeting guides are not a neutral control** in a cutting screen — they do not cut at all,
  whereas a guide targeting a safe locus still inflicts a double-strand break. Both appear in this
  figure and they behave differently.
- The unit of replication slides between panels: sgRNAs (Fig. 2b, n shown at the bottom), iterations
  of a random subsample (Fig. 1f, which is resampling error, **not** experimental error), and
  biological replicates (Fig. 2c, n = 2 or 3). Error bars in 1f and 2c mean entirely different things.
- "Error bars represent the range" with n=2 is a range of two points, not a spread.
- Gene-level scores average over guides; a gene can look like a hit on one guide and nothing on the
  other three. The per-guide data is almost always supplementary.

---

## 12. Yeast-display titrations, deep mutational scanning heatmaps

**Starr et al. 2020, "Deep Mutational Scanning of SARS-CoV-2 Receptor Binding Domain…", Cell, PMC7418704 — Fig. 1C,D, Fig. 4, Fig. S2**

> "(C) Yeast displaying the indicated RBD were incubated with varying concentrations of human ACE2, and
> binding was measured via flow cytometry. Binding constants are reported as KD,app from the illustrated
> titration curve fits."
> Text: "We measure KD,app = 3.9 × 10−11 M for the SARS-CoV-2 RBD (Figure 1C), which is tighter than
> affinities reported for monomeric ACE2 … **due to avidity effects caused by our use of native dimeric
> ACE2**."
> "(D) Comparison of yeast-display binding with previous measurements of the capacity of viral particles
> to enter ACE2-expressing cells … reported by Letko et al. (2020) in arbitrary luciferase units"
> Fig. S2: "(A, B) Representative sorting gates used to select cells for expression (A) and binding (B)
> FACS experiments."

**What a reader must know**
- **KD,app is apparent, not thermodynamic.** The subscript matters: dimeric ligand on a multivalent
  surface produces avidity, and the number is roughly an order of magnitude tighter than the true
  monomeric affinity. The paper says this in the text, not in the caption. A reader who lifts
  "3.9 × 10−11 M" out of Fig. 1C and compares it with a published SPR KD will be wrong.
- A **mutational-scanning heatmap** is a matrix of effects relative to wild-type, usually
  Δlog10(KD,app) or Δlog(expression). The colour scale's zero point is wild-type, not "no binding".
  Missing cells (mutations not sampled) look identical to neutral ones unless the figure marks them.
- Panel D compares this paper's measurement against another paper's luciferase units — a
  **cross-study, cross-assay correlation**, which supports rank order and nothing quantitative.
- The FACS gates that define the whole selection are in Fig. S2A,B. The entire dataset's meaning
  depends on a supplementary panel.

---

## 13. Pre-amplified detection assays (limit-of-detection claims)

**Gootenberg et al. 2018, "Multiplexed and portable nucleic acid detection platform with Cas13, Cas12a, and Csm6", Science, PMC5961727 — Fig. 1D, Fig. 2B,C**

> "D) Comparison of collateral activity and pre-amplification enhanced collateral activity (SHERLOCK)
> of LwaCas13a, PsmCas13b, and AsCas12a. The dotted line denotes 2e9 (aM), the limit of AsCas12a
> sensitivity without preamplification. Values represent mean +/− S.E.M."
> Text: "preamplification with recombinase polymerase amplification (RPA) enabled single-molecule
> detection at 2aM"
> "B) Quantitation of P. aeroginosa synthetic DNA at various RPA primer concentrations."
> Text: "SHERLOCK relies on an exponential pre-amplification, which saturates quickly and hinders
> accurate quantitation, but we observed that more dilute primer concentrations increased both raw
> signal and quantitative accuracy."

**What a reader must know**
- The sensitivity headline (2 aM) is the sensitivity **of the assay including RPA pre-amplification**,
  not of the Cas enzyme. Fig. 1D shows both, nine orders of magnitude apart. Quoting the lower number
  as "Cas12a detects 2 aM" is the standard misreading.
- Exponential pre-amplification **destroys quantitation** by saturating; the paper addresses this in
  Fig. 2B by diluting primers. So "detection" and "quantitation" have different limits in the same
  paper.
- "Values represent mean +/− S.E.M." appears on nearly every panel with **no n stated anywhere in the
  caption**. The replicate count must be hunted in the supplement.
- The y-axis is fluorescence in arbitrary units; comparisons are only valid within a panel, since
  different reporters and channels have different baselines.

---

## 14. Per-panel replicate counts buried in one run-on sentence

**Watson et al. 2021, "Metabolic support of tumour-infiltrating regulatory T cells by lactic acid", Nature, PMC7990682 — Fig. 1a–g**

> "Results are representative of five (b), three (a,c,e, and g) or two (d,f) independent experiments.
> (*p< 0.05, **p <0.01, ***p < 0.001 ****p<0.0001) by unpaired two-tailed t test (a,b,d,f,g) or
> two-way ANOVA with Sidak's multiple comparisons test (c,e). Data are mean values of biological
> replicates ±SEM."

One sentence carries three different mappings — replicate count per panel, statistical test per panel,
and significance thresholds — all keyed by letter. Panel (d) and (f) rest on **two** experiments;
panel (b) on five. A reader scanning the figure sees identical-looking asterisks on both.

This is the single most common structure in the corpus for statistics reporting, and it is exactly
what a walkthrough must unpack: when the reader is looking at panel d, they need "n = 2 independent
experiments, unpaired two-tailed t-test" attached to *that* panel, not a letter-keyed sentence 300
words away.

Note also panel (e): "Flow cytogram depicting ex vivo 2NBDG uptake … **Representative plots gated on
CD4+ cells**" — the gate is stated, but the gating that produced CD4+ cells (live → singlet →
lymphocyte → CD4) is in Extended Data Fig. 1a,b.

---

## 15. Single-letter panel references that collide with ordinary prose

Across the corpus the most frequent parsing hazard is that panel letters are ordinary English words
and symbols. Examples seen while reading:

- "a, General PACE overview for base editor evolution37,38. **E. coli** host cells contain a
  plasmid-based genetic circuit…" (PMC7357821, Fig. 1) — "E." reads as panel E.
- "…**U,** untransfected. **S,** BirA-R118S." (PMC6126969, Fig. 1f) — legend keys that look exactly
  like panel labels.
- "c, CD8+ Teff signature quartiles (Q1: **lowe** are significantly associated with overall survival"
  (PMC6028240, Fig. 1) — caption truncated mid-word in the delivered XML, so panel c's text is lost
  and d–e, f–g, h–i arrive as merged blocks.
- "…enzymes**A)** Schematic of assay…" (PMC5961727, Fig. 1) — Science/Cell run the first panel label
  onto the last word of the title with no delimiter.

A panel segmenter that trusts letter-plus-punctuation will over-segment captions (legend keys,
species abbreviations) and under-segment others (run-together labels). Measured on this corpus, after
three rounds of rule improvement, 16.0% of main figures still yield no panel letters at all, and
50 figures yield a letter run with internal gaps.
