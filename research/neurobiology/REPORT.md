# Neurobiology: what real papers look like

Research for **ReTeach Paper**. Area: neurobiology, covering cellular and molecular neuroscience, circuits, systems, electrophysiology, imaging, behaviour and neurodegeneration.

Unless the text says "estimated", every number below is **measured** from data pulled through the Europe PMC REST API and its full-text JATS XML. Files:
- Scripts: `scripts/`
- Raw data: `raw/` (not committed)
- One row per paper: `papers.csv` and `papers_extended.csv`
- One row per figure: `raw/figures.jsonl`

## Summary: the 10 most important findings
1. **A typical paper has 42 main panels** (IQR 27–58, max 123): 7 main figures with 6 panels each. 21% of figures have 10 or more panels. Covering every panel means explaining 40–80 things.
2. **Supplements are as big as the main paper.** The typical ratio of supplementary to main figures is 1.0. 37 of 40 Nat Neurosci and 38 of 49 Neuron papers have at least as many supplementary figures as main ones, against 8 of 54 in J Neurosci.
3. **Abbreviations go unexplained.** 86% of figures contain a caption abbreviation that is defined nowhere in the paper. A typical caption has 7 abbreviations, and 32% of figures have 10 or more.
4. **Only 33% of captions state n, the error measure and the statistical test together.**
5. **What n counts changes from panel to panel:** cells, animals, axon regions, sessions, synaptic profiles or cell pairs.
6. **Figures combine several types.** A typical figure contains 3 types, and 90% of papers use at least one neuroscience-specific method.
7. **The flagship neuroscience journals are the least open.** Open-access share: Neuron 11%, Curr Biol 12%, J Neurosci 14%, Cell 15%.
8. **Panel letters can be read automatically for 93% of figures.** Failures cluster in short-caption society journals. 42% of figures use sub-panel labels (A1, Ai, A′), and 17% of papers have a figure with no label at all.
9. **Source data is rare.** Only 9% of papers attach data files for each figure, and 31 of those 37 are eLife.
10. **Experts find papers harder than any automatic estimate.** What makes a paper hard is in the images and in what the captions leave out.

**Biggest implication:** the tool has to read the panel images, not just the captions. Several things can't be seen in the XML text and cause the most dangerous misreadings:
- broken axes
- different axis maxima across sub-panels
- arrow legends that flip between panels
- the order of heatmap rows
- missing colour bars
- information that exists only inside the image, such as animal sex or brain coordinates

## 1. The corpus

**409 open-access neurobiology research papers from 2018–2026, with 2,672 main figures parsed.**

How the corpus was built:
- **Search:** Europe PMC, queried per journal and per year (`scripts/collect.py`).
- **Download:** full-text JATS XML for 426 of 480 candidates.
- **Parsing:** `scripts/parse.py`.
- **Removed:** 16 corrections, 1 commentary and 1 article with no figure that could be parsed.
- **Filtering:** general-interest journals (eLife, Cell, Nat Commun, Cell Rep, Curr Biol, PLoS Biol, bioRxiv) were filtered for neuroscience by title and abstract. Dedicated neuroscience journals (Neuron, Nat Neurosci, J Neurosci, eNeuro) were taken unfiltered.

| Journal | Papers | Typical body words | Typical main figs | Typical panels/paper | Typical panels/fig | Typical supp figs | Typical caption words | Abbreviations per 1,000 words |
|---|---|---|---|---|---|---|---|---|
| Neuron | 49 | 12,487 | 7 | 46 | 7.0 | 7 | 259 | 42.3 |
| Cell | 36 | 13,008 | 7 | 51 | 7.7 | 7 | 267 | 45.7 |
| Nat Neurosci | 40 | 9,802 | 7 | 40 | 6.0 | 10 | 259 | 44.1 |
| Nat Commun | 36 | 9,680 | 6 | 49 | 8.0 | 9 | 278 | 49.1 |
| eLife | 54 | 9,623 | 6 | 37 | 6.2 | 6 | 243 | 43.5 |
| Cell Rep | 28 | 8,556 | 7 | 56 | 8.1 | 6 | 225 | 54.3 |
| PLoS Biol | 35 | 8,738 | 7 | 44 | 6.7 | 7 | 244 | 47.0 |
| Curr Biol | 34 | 7,958 | 7 | 40 | 7.0 | 6 | 268 | 33.5 |
| J Neurosci | 54 | 8,542 | 6 | 28 | 4.5 | 5 | 170 | 33.5 |
| eNeuro | 35 | 7,914 | 6 | 28 | 3.6 | 4 | 138 | 32.2 |
| bioRxiv | 8 | 7,430 | 6 | 54 | 8.3 | 7 | 262 | 27.5 |

"Typical" means the median.

- Papers are spread evenly across years (43–51 per year).
- 66 of the 409 are author manuscripts deposited for NIH or Europe PMC, not publisher XML.
- **bioRxiv is under-represented.** Europe PMC's `fullTextXML` endpoint returned HTTP 500 for most preprint IDs, so only 8 of 48 bioRxiv candidates gave usable XML. Preprints need the bioRxiv API directly.

## 2. Anatomy: how big is a neuroscience paper?

Medians across the 409 papers:

| Quantity | Median | IQR | Range |
|---|---|---|---|
| Body words (excluding figures and tables) | 9,394 | 7,670–12,170 | 1,500–26,292 |
| Methods words | 3,125 | 2,125–4,440 | 0–14,211 |
| Methods as a share of the body | 34% | 26–42% | 0–69% |
| Main figures | 7 | 5–7 | 1–14 |
| **Total panels per paper** | **42** | **27–58** | **1–123** |
| Panels per main figure | 6.6 | 4.5–8.5 | 1–17 |
| Supplementary figures | 7 | 5–9 | 0–39 |
| Caption words per figure (paper average) | 242 | 184–300 | 29–551 |
| Abbreviations defined | 28 | 18–41 | 2–119 |
| References | 74 | 59–97 | 15–212 |

Per figure (n = 2,672): a typical figure has **6 panels** (IQR 4–9) and a **227-word caption** (IQR 154–314, max 962).

**What this means for the product:** a typical neurobiology paper has about 42 main panels, plus roughly as many again in the supplement. "Every figure panel included" means explaining 40–80 things, not 7.
- A quarter of papers have 58 or more main panels. The largest has 123.
- **21% of figures have 10 or more panels.** 103 figures have 15 or more, and the most is 26 (Neuron, PMC7736621 Fig 7, panels A–Z).

**Supplements are about as big as the main paper.**
- The typical ratio of supplementary to main figures is **1.0** (IQR 0.8–1.4, max 6).
- Journals differ sharply: 37 of 40 Nat Neurosci papers and 38 of 49 Neuron papers have at least as many supplementary figures as main ones, against 8 of 54 in J Neurosci.

## 3. Figure types in neurobiology

Each caption was classified with keywords and could get several types (`FIG_TYPES` in `scripts/parse.py`). The classification was checked by eye on the 12 papers read in depth. Bold rows are the neuroscience-specific types.

| Figure type | Figures | % of figures | % of papers |
|---|---|---|---|
| Bar/dot plot with statistics | 2,007 | 75% | 95% |
| Microscopy / immunohistochemistry | 1,201 | 45% | 74% |
| Schematic / experimental design | 921 | 34% | 81% |
| Time-course traces | 736 | 28% | 63% |
| **Behaviour paradigm or readout** | 627 | 23% | 53% |
| **Tracing / anatomy** | 495 | 19% | 52% |
| **Patch clamp / slice electrophysiology** | 398 | 15% | 36% |
| Heatmap | 353 | 13% | 40% |
| Single-cell omics | 316 | 12% | 35% |
| **Recorded spiking (extracellular units)** | 271 | 10% | 25% |
| **LFP / oscillation / spectral** | 248 | 9% | 21% |
| Dimensionality reduction / decoding | 242 | 9% | 27% |
| **Optogenetics** | 203 | 8% | 20% |
| **Calcium imaging / photometry** | 176 | 7% | 17% |
| Dose–response / pharmacology | 167 | 6% | 19% |
| Human neuroimaging | 152 | 6% | 15% |
| Survival / disease progression | 130 | 5% | 12% |
| Computational model | 126 | 5% | 14% |
| Electron microscopy | 123 | 5% | 14% |
| Western blot / biochemistry | 118 | 4% | 16% |
| **Raster / PSTH** | 104 | 4% | 16% |
| Cumulative distribution | 79 | 3% | 12% |
| **Chemogenetics (DREADDs)** | 54 | 2% | 6% |
| **Connectivity / circuit diagram** | 44 | 2% | 9% |
| Structure rendering | 20 | 1% | 3% |

**Figures combine several types.**
- A typical figure contains **3 types** (IQR 2–5, max 10).
- Only 8% of figures combine three or more neuroscience-specific methods. But **370 of 409 papers (90%) use at least one**, a typical paper uses **2**, and 100 papers use 5 or more.

The neuroscience-specific pairs that most often appear in the same figure:

| Pair | Figures |
|---|---|
| Behaviour + recorded spiking | 95 |
| Behaviour + tracing/anatomy | 89 |
| Optogenetics + patch clamp | 85 |
| Optogenetics + tracing/anatomy | 82 |
| Patch clamp + tracing/anatomy | 82 |
| Behaviour + calcium imaging | 79 |
| Behaviour + optogenetics | 75 |
| Recorded spiking + LFP | 74 |

This sets neuroscience apart from fields like biochemistry: **one figure often pairs a circuit manipulation with an anatomy check and a behavioural readout.** So reading guides can't be one per figure. They have to be combined panel by panel.

Neuroscience-specific figures are also bigger and wordier than average. Typical panels and caption words per figure:

| Type | Panels | Caption words |
|---|---|---|
| Optogenetics | 8 | 311 |
| Chemogenetics | 9 | 309 |
| Raster/PSTH | 7 | 298 |
| Calcium imaging | 8 | 278 |
| Patch clamp | 8 | 281 |
| All figures | 6 | 227 |

## 4. What makes a neuroscience paper hard

### 4.1 Captions don't define their own abbreviations

- A typical caption has **7 abbreviations** (IQR 3–11, max 38). **32% of figures have 10 or more.**
- **86% of figures contain at least one caption abbreviation that is never defined anywhere in the paper.**
- In a typical paper, 90% of caption abbreviations are not defined in the caption itself.

The abbreviations most often left undefined, with counts across the corpus:
- **Statistics:** SEM (747), ANOVA (463), SD (107), CI (36)
- **Brain regions and cell types:** CA1 (144), GABAergic (50), PV (26), CA3 (26), PN (21)
- **Markers and stains:** GFP (115), DAPI (88), NeuN (30), GFAP (24), PSD95 (23), EGFP (21)
- **Electrophysiology:** EPSC (45), LFP (25), mEPSC (24), AMPA (20)
- **Genotypes:** KO (40), WT (37)
- **Other:** STAR (72), mRNA (62), ROI(s) (47), GCaMP6s (36), UMAP (28)

**This is the cheapest high-value feature:** a glossary that explains *every* abbreviation in a caption, including the ones authors assume everyone knows (SEM, ANOVA, CA1, DAPI).

The deep reads show the problem is worse than the counts suggest. The hardest terms aren't abbreviations at all, but virus and genotype names:
- `AAV2-EF1a-fDIO-ChR2-EYFP` in `Vgat-ires-FlpO;Vglut2-ires-Cre` mice (PMC12696621 Fig 3A)
- genotype labels like `PS19-E4-S/S` versus `PS19-E4-R/S` (PMC10689245 Fig 1)

### 4.2 Captions leave out the statistics needed to judge the figure

Across 2,672 figures, the caption mentions:

| Element | Share of figures |
|---|---|
| Any n | 56% |
| Any error measure (SEM/SD/CI/IQR) | 60% |
| Any named statistical test | 58% |
| Any p-value or significance marker | 56% |
| **All three: n, error measure and test** | **33%** |

Two-thirds of neuroscience figures can't be judged from their caption alone. Journals vary widely:

| Journal | States n | Names the test | Refers to the supplement |
|---|---|---|---|
| Nat Commun | 83% | 76% | 17% |
| Nat Neurosci | 76% | 73% | 27% |
| Cell Rep | 64% | 62% | 25% |
| Curr Biol | 64% | 64% | 64% |
| Cell | 59% | 63% | 57% |
| PLoS Biol | 58% | 54% | 5% |
| Neuron | 56% | 53% | 24% |
| eLife | 54% | 59% | 12% |
| bioRxiv | 44% | 71% | 22% |
| J Neurosci | 35% | 47% | 10% |
| eNeuro | 31% | 32% | 19% |

- J Neurosci and eNeuro have the shortest captions (typically 170 and 138 words) and the least statistical detail. A pipeline tuned on Nature-journal captions will quietly do worst on these society journals.
- Human neuroimaging figures are the worst of all: only **22%** state n.

### 4.3 It's often unclear what n counts, and it's often not animals

These cases come from the deep reads, not the automatic pass. What n counts changes from panel to panel, sometimes within one caption:
- **PMC7724145** (J Neurosci, RIM/Munc13): electron-microscopy n is **synaptic profiles/cultures** (`153/3`), and electrophysiology n is **cells/cultures** (`41/5`), in the same figure.
- **PMC6884697** (Nat Neurosci, amygdala): one caption has `n=17 cells per group, 4 mice`, `n=4 mice`, `n=3 mice` and `n=3 slices from a single mouse`.
- **PMC7616703** (Neuron, dentate spikes): a t-test on **7,310 cell pairs from 4 mice** (`t(7308)`), while the behaviour claim rests on **10–12 sessions in 3–4 mice**.
- **PMC11095940** (eLife, dopamine axons): n = 162 **axon regions**. These are branches, not neurons, and one neuron can contribute several.

A reader who sees "n = 162" and thinks "162 animals" will over-trust nearly every neuroscience paper. **Detecting pseudoreplication (counting the same animal many times as if each were independent) should be a main output of the pipeline, not a footnote.**

### 4.4 Panels depend on material that isn't in the figure

- **24% of figures refer to a supplementary figure** in their caption (Curr Biol 64%, Cell 57%, Nat Neurosci 27%, J Neurosci 10%).
- **6% point to the Methods.** This undercounts badly: the deep reads found panels relying on the methods without saying so far more often. Examples:
  - PMC7754708: how specific the stimulation is
  - PMC11095940: the check for motion artefacts
  - PMC7723404: the cross-correlogram criteria

  All of these are in the supplements or methods, with no pointer from the caption.
- A typical paper has **4 supplementary files** (IQR 1–10, max 78). 64 papers have none attached.

**Example: PMC7754708** (Cell 2020, stimulating place cells with light while imaging them):
- The main claim depends on **Figure S1I–M** (optical and physiological precision, and off-target neurons hit for each target) and **Figure S4A–B** (the opsin is only in excitatory neurons).
- Neither is referenced from the panel it supports.
- A walkthrough covering only the 46 main panels would teach the result without its controls.

### 4.5 Conventions that exist only in the image

The deep reads found a category of problems that the text never mentions:
- **Broken y-axes.** PMC7724145 Fig 3D and 3F jump from 0.3 to 0.5 and from 0.2 to 0.5. A reader who misses the break estimates the knockout at about 10% of control instead of about 3–12%.
- **Breaks on both axes of a scatter plot.** PMC11095940 Fig 2J cuts off at `<-20` and `>60`, piling extreme values onto the edges.
- **Different axis maxima across sub-panels of one figure.** PMC6884697's paired-recording scatter runs to 2,000 pA in "Basal" but 4,000 pA in "Fear" and "Extinction". Comparing absolute values across panels is invalid; only the within-pair ratio means anything.
- **Arrow legends that flip between panels.** PMC12696621 Fig 6 uses white for starter cells and yellow for input cells in panel C, then the reverse in panel E.
- **How heatmap rows are sorted.**
  - PMC7754708 Fig 2A sorts both heatmaps by the *baseline* peak, which is correct; its supplement sorts on odd-numbered trials.
  - PMC7616703 Fig 1G sorts its maps by the order of another measure.
  - Sorting rows by the same data you then plot creates a neat diagonal even from pure noise. Whether the sort was done on separate data decides whether the panel means anything.
- **Information that exists only in the pixels.** PMC10689238 Fig 2A shows `Nts^Cre male` inside the image; the animals' sex appears nowhere in the caption.
- **Missing colour bars.** PMC10689238 Fig 2G–H spectrograms have no scale for power.

None of this can be recovered from the XML. The panel image has to be read.

### 4.6 How difficult papers are

**Heuristic score** (`difficulty_1to5` in `papers.csv`; an estimate, deliberately crude). It adds a point for each of:
- more than 40 abbreviations per 1,000 words
- 7 or more panels per figure
- at least 1.5 times as many supplementary figures as main ones
- more than 60% of caption abbreviations undefined

Across 409 papers: score 1 = 6 papers, 2 = 115, 3 = 154, 4 = 110, 5 = 24.

**Expert scores** for the 12 papers read in depth (marked `expert deep read` in `papers.csv`): score 3 = 1 paper, 4 = 6, 5 = 5.

The experts consistently rate papers *harder* than the heuristic. The heuristic can't see conventions that exist only in images, problems with what n counts, or reliance on supplements.

## 5. Machine-readability

### What works
- **Captions and figure labels come out of the XML cleanly.** All 2,672 main figures had an image element.
- **Panel letters can be found for 93% of figures** (178 of 2,672 gave none). Three caption styles cover the corpus:

  | Style | Example | Figures |
  |---|---|---|
  | Bold letters | `<bold>A</bold>` | 156 bold only |
  | Bracketed letters | `(A)` / `(A-C)` | 668 |
  | Letter at the start of a sentence (J Neurosci style) | `A, ` | — |
  | Bold + bracketed | | 989 |
  | Bold + start of sentence | | 442 |
  | All three | | 286 |
  | None | | 115 |

- **Statistical tests, p-values and n** can be extracted with simple patterns when they're present.
- **Figure images** can be downloaded from `https://pmc.ncbi.nlm.nih.gov/articles/instance/<numeric PMCID>/bin/<graphic-filename>`. The `europepmc.org/articles/.../bin/...` path returns 403 or 520.

### Where it breaks
1. **Panel parsing fails most where captions are shortest.** Failures by journal:

   | Journal | Failed / total | Rate |
   |---|---|---|
   | J Neurosci | 52/373 | 14% |
   | eNeuro | 31/242 | 13% |
   | Nat Neurosci | 32/249 | 13% |
   | PLoS Biol | 17/242 | 7% |
   | Neuron | 15/324 | 5% |
   | eLife | 11/340 | 3% |
   | Nat Commun | 2/236 | 1% |

2. **42% of figures use sub-panel labels** (`A1`, `Ai`, `A'`, `B1/B2`) that a simple A–Z parser flattens or misses. For example, PMC7723404 Fig 3 runs `A, B1, B2, C1, C2, D`.
3. **Single italic letters are statistical symbols, not panels.** An early version of the parser read italic `n`, `p`, `r` and `t` as panel labels and inflated panel counts (a false spike of 103 figures with exactly 16 panels). Fixed by accepting only bold or small-caps letters, and requiring `n`, `p`, `r` and `t` to fall in sequence with neighbouring letters.
4. **17% of papers (69 of 409) have a figure element with no label.** PMC10689238's opening anatomy diagram is one. Numbering figures by their order in the document then shifts every figure after it.
5. **Figures can appear out of order in the XML.** PMC12696621 orders them 1, 2, **4**, 3, 5, 6.
6. **Supplementary figures are handled inconsistently.**
   - Only 96 of 409 papers include supplementary figures as proper figure elements.
   - For 250, the count had to be inferred from mentions in the text (`Figure S3`, `Extended Data Fig. 2`, `S1 Fig`, `Figure 2—figure supplement 1`). 63 gave nothing.
   - **eLife is the exception:** it ships every figure supplement as its own element with a full caption and image. PMC11095940 has 13 supplements across 4 main figures, all machine-readable.
   - Cell Press and Nature usually attach one PDF (`Document S1. Figures S1-S10 and Tables S1-S7`), which can't be parsed from the XML.
7. **Inline maths (MathML) breaks up caption text.** It has to be stripped out, or word counts and abbreviation detection go wrong.
8. **Author manuscripts (66 papers) are rougher than publisher XML.** They lack licence information, name images differently and sometimes miss labels.

### Open access and source data

Measured from Europe PMC counts for 2018–2026 (open-access papers versus all papers, filtered for neuroscience where noted):

| Journal | All papers | Open access | Open-access share |
|---|---|---|---|
| eLife | 4,746 | 4,737 | 100% |
| Nat Commun | 8,798 | 8,779 | 100% |
| PLoS Biol | 1,068 | 1,062 | 99% |
| eNeuro | 2,828 | 2,780 | 98% |
| Cell Rep | 3,666 | 1,648 | 45% |
| Nat Neurosci | 2,131 | 815 | 38% |
| Cell | 848 | 129 | 15% |
| J Neurosci | 6,648 | 925 | 14% |
| Curr Biol | 1,947 | 228 | 12% |
| **Neuron** | **2,551** | **268** | **11%** |

**The flagship neuroscience journals are the least open.** Only 11% of Neuron and 14% of J Neurosci papers in Europe PMC are open access, against about 100% for eLife and Nat Commun. A product for neuroscientists will constantly meet papers it can't fetch. That makes the browser extension (using the reader's own institutional access) in `docs/PRODUCT.md` essential for this field, not optional.

**Source data and data availability:**
- **Only 37 of 409 papers (9%) attach data files for each figure, and 31 of those 37 are eLife.** Neuron, Cell, Nat Commun, Cell Rep, Curr Biol, J Neurosci and eNeuro contributed **none** in this sample. Nature Neuroscience links per-figure "Source data" in the caption text (PMC10689245 Fig 1 ends with one), but not as an attachment the XML exposes.
- **305 papers (75%) have a data-availability statement.**
- **116 (28%) say data are available "on request".** These cluster in Cell (22/36), Nat Commun (20/36), Neuron (17/49) and Cell Rep (17/28), against 2/54 for eLife and 3/54 for J Neurosci.
- **142 papers (35%) name a repository.** GitHub 64, GEO 43, Zenodo 30, figshare 11, OSF 10, Mendeley 6, Dryad 5, DANDI 3, OpenNeuro 2, CRCNS 1, BIL 1. Neuroscience-specific archives (DANDI, CRCNS, BIL, OpenNeuro, EBRAINS) appear in **under 2%** of papers.
- **173 papers (42%) have a STAR Methods Key Resources Table.** It's a reliable structured list of reagents, strains, viruses and software.

## 6. What a reader must know for each figure type

Taken from the 12 deep reads in `deep_reads/`. These are the starting points for the neuroscience reading guides.

**Patch clamp / voltage clamp traces** (15% of figures). The reader needs to know:
- the holding voltage and why it was chosen (−70 mV isolates excitatory currents; 0 mV isolates inhibitory ones)
- the sign convention: inward current is drawn downward
- whether the number is peak amplitude or total charge
- where the stimulus artefact is
- for light-triggered (ChR2) currents, whether the light was strong enough to activate everything
- whether recordings were paired within the same brain slice

Examples:
- PMC6884697 pairs CRF+ and CRF− cells in the same slice because absolute current size varies several-fold with how much virus is expressed, so only the ratio is meaningful.
- PMC12712896 Fig 6E records at both 0 mV and −70 mV to separate inhibition from excitation, but never says why.

**Raster plots and PSTHs** (4% of figures, but 16% of papers). The reader needs to know:
- what time zero is aligned to
- whether each row is one trial or one event
- that the raster and the PSTH show the same data at two levels of detail
- the bin width and any smoothing. PMC7610668 smooths with a 50 ms Gaussian, which blurs exactly the transition the paper is timing.
- whether firing rates are z-scored, and against what baseline
- how trials are sorted

**Spike cross-correlograms** (a special case of recorded spiking). The reader needs to know:
- time zero is when the reference cell fires
- a narrow 1–3 ms peak means a direct (monosynaptic) connection
- they're built from spontaneous activity, so stimulus-driven co-firing doesn't fake a connection
- "efficacy" is the percentage of reference spikes followed by a spike in the target cell
- a flat correlogram doesn't prove there's no connection

Example: in PMC7723404 the paper's entire connectivity measure is this, and the caption never defines it.

**LFP and current source density (CSD)** (9%). The reader needs to know:
- CSD is the second spatial derivative of the LFP
- red and blue mean sink and source (net inward and outward current)
- the depth of the sink identifies which layer receives the input
- scale bars can differ between channels

Examples:
- PMC7723404 Fig 3B1/B2 shows the same alignment with different sink depths, and that difference *is* the result.
- PMC7616703 Fig 2A uses CSD profiles to define two types of dentate spike that every later panel relies on.

**Calcium imaging and photometry** (7%). The reader needs to know:
- which time window serves as the baseline for ΔF/F
- whether traces are z-scored
- whether each trace is a cell, an axon region or a bulk fibre signal
- what controls for motion artefacts were used
- for heatmaps, how rows are sorted and whether that was done on separate data

**Fluorescence lifetime photometry needs its own guide.** PMC12712896 plots the change in lifetime in picoseconds, not ΔF/F. Lifetime doesn't depend on how much sensor is expressed, which is exactly what allows comparisons between animals. No caption in that paper says so.

**Optogenetics** (8%). The reader needs to know:
- which opsin and which wavelength
- whether light hit cell bodies or axon terminals (stimulating terminals can fire backwards and recruit side branches)
- the light power and pulse pattern
- the control group (no opsin, a fluorophore-only virus, the same surgery)
- whether the stimulation is within the normal physiological range

Examples:
- PMC12712896 Fig 4B calibrates light-triggered dopamine release against release triggered by footshock. This is the model control that other papers leave out.
- PMC7616703 compares "Sync" and "Delay" conditions, delivering identical light at different times. That's the cleanest possible timing control.

**Chemogenetics** (2%). The reader needs to know:
- hM3Dq excites cells; hM4Di inhibits them
- the drug CNO breaks down into clozapine, which has its own effects, so control animals need CNO with a control virus
- whether there's a positive control showing the manipulation worked (PMC12712896 Fig 5B uses feeding)

**Tracing and anatomy** (19%). The reader needs to know:
- whether the tracer runs forward along axons (anterograde) or backward (retrograde)
- for monosynaptic rabies tracing, what "starter cells" (TVA + RG + rabies) and "input cells" (rabies only) mean, and that the method maps *inputs* to the starter cells
- that the injection site was checked and how far the virus spread
- alignment to a brain atlas and the bregma coordinate
- the scale bar
- that a single representative section is shown

Example: PMC12696621 Fig 5B argues that cells were successfully removed because mCherry is *absent*. Absence in an image is easy to produce just by under-exposing it, and it's shown only once.

**Behaviour** (23%). The reader needs to know:
- the logic of the task, and what the control condition controls for
- the unit of analysis: trials, sessions or animals
- whether the same animals were compared with themselves or different groups were compared
- how well animals performed the task
- the rules for excluding data

Examples:
- PMC7615379 throws out trials after 3 NoGos in a row and reports 64.9% average accuracy.
- In PMC10689238, unchanged social-interaction time is what shows the animals "can't vocalise" rather than "are sick". It deserves as much weight as the main result.

**Connectivity and circuit diagrams** (2%). The reader needs to know these are *models*, not data, even when drawn inside a data figure (PMC12696621 Fig 6B). A teaching tool must mark schematic panels clearly. 34% of figures contain a schematic, and PMC7610668 Fig 2 is an entire figure of simulated neurons that looks exactly like its data figures.

**Spectrograms** (in behaviour and vocalisation studies). The reader needs to know:
- the frequency axis, and that mouse ultrasonic calls sit at 50–100 kHz, out of human hearing
- that colour shows power, often with no colour bar
- how to tell structured calls apart from broadband cage noise

Example: in PMC10689238 Fig 2G–H the animal whose neurons were removed still shows low-frequency noise. Without that knowledge, the panel looks like a failed recording.

**Population geometry and decoding** (9%). The reader needs to know:
- what a "subspace" or "axis" is
- the order in which axes were made independent of each other
- whether projections use held-out data
- the cross-validation scheme
- that "pseudo-populations" pooled across sessions lose the correlations between neurons

Example: PMC7610668 Fig 4 pushes three essential points into Supplementary notes 4.2 and 10.

## 7. Implications for ReTeach Paper

**1. Plan the walkthrough for about 42 main panels, not 7 figures.**
- A typical paper has 42 main panels (IQR 27–58, max 123) and 7 supplementary figures.
- For neuroscience, the coverage map in `docs/PRODUCT.md` should expect something closer to "40/40 panels covered" than "18/18", with room for the long tail.
- Full coverage is the expensive promise, and this data shows how expensive.

**2. Explain every abbreviation in every caption, starting with the ones authors never define.**
- 86% of figures contain a caption abbreviation defined nowhere in the paper, and a typical caption has 7.
- Start from the measured list (SEM, ANOVA, CA1, GFP, DAPI, EPSC, GCaMP6s, LFP, PV, GFAP and so on).
- Add parsing for virus names (`AAV<serotype>-<promoter>-<recombinase dependence>-<payload>`) and Cre/Flp mouse-line names.
- This is cheap, measurable and feeds directly into "What you need to know first".

**3. Treat supplements as part of the paper, not an appendix.**
- Supplements are typically as big as the main paper. 24% of captions mention a supplement, and the deep reads found far more unstated dependence.
- The coverage map should routinely show "Supp. Fig. S1 included because Fig. 1 depends on it".
- Ingest needs two paths:
  - eLife, where supplements are proper figure elements
  - Cell and Nature, where they're one PDF that needs its own parsing

**4. Statistics and n are the pipeline's job, not just text to extract.**
- Only 33% of captions state n, the error measure and the test together.
- What n counts changes panel by panel: cells, animals, axon regions, sessions, synaptic profiles, cell pairs.
- The "what it shows and what it doesn't" step should show **what n counts at each level** for every panel, and flag pseudoreplication when the statistical unit is smaller than the animal.
- This is real expert behaviour that the tool can do better than a hurried reader.

**5. Read the panel images, not just the captions.**
- Several things are invisible in the XML:
  - broken axes
  - different axis maxima across sub-panels
  - arrow legends that flip between panels
  - missing colour bars
  - row sort order in heatmaps
  - information only in the image (animal sex, brain coordinates, genotype)
- The pipeline's panel reading must include a vision step whose explicit job is to extract axis ranges and breaks, which colour means what, scale bars and text in the image, and check them against the caption.
- Several of the most dangerous misreadings in this corpus can *only* be caught this way.

**6. Write reading guides per panel type and combine them, rather than one per figure.**
- A typical figure contains 3 types, and neuroscience figures often pair a manipulation, an anatomy check and a behavioural readout. For example: optogenetics + patch clamp in 85 figures, behaviour + tracing in 89, behaviour + recorded spiking in 95.
- Guides written for whole figures won't fit most neuroscience figures.
- The advantage described in `docs/PRODUCT.md` should be a library of about 25 panel-type guides that the walkthrough combines for each panel.

**7. Write these neuroscience guides first, in order of how common they are:**
- bar/dot plots with statistics (75% of figures)
- microscopy/IHC (45%)
- schematics (34%), including "this panel is a model, not data"
- time-course traces (28%)
- behaviour (23%)
- tracing/anatomy (19%)
- patch clamp (15%)
- heatmaps (13%)
- recorded spiking (10%)
- LFP/CSD (9%)
- decoding/dimensionality reduction (9%)
- optogenetics (8%)
- calcium imaging and photometry (7%)

Raster/PSTH plots, chemogenetics and circuit diagrams are rare but hard, so they belong in the first batch too.

**8. Parse panel letters in all three caption styles, including sub-panels.**
- Support bold letters, bracketed `(A)`/`(A-C)`, and `A, ` at the start of a sentence (J Neurosci).
- Handle `A1`, `Ai`, `A'` and `B1–B2` (42% of figures).
- Ignore single italic letters, which are statistical symbols.
- Never number figures by their order in the document: 17% of papers have an unlabelled figure element, and some journals list figures out of order.
- Expect failures to cluster in short-caption society journals (J Neurosci 14%, eNeuro 13%).

**9. Plan for a field that is mostly closed.**
- Open-access shares: Neuron 11%, J Neurosci 14%, Curr Biol 12%, Cell 15%.
- For neuroscience, the browser extension (using the reader's institutional access) and the email to the author aren't nice-to-haves. They're the main way to get the journals users care about most.
- On the other hand, eLife, Nat Commun, PLoS Biol and eNeuro are 98–100% open access. eLife also has machine-readable supplements and real source data. These are the right papers for building and testing the pipeline.

**10. Source data is rare, so don't design around it.**
- Only 9% of papers attach per-figure source data, and 84% of those are eLife. 28% say data are available "on request".
- Any feature that promises to re-plot or re-analyse the underlying data will only work for a small, eLife-like minority.
- The Key Resources Tables in 42% of papers are a better structured source for reagents, strains and software.

**11. Build the gold-standard walkthrough on a mid-difficulty circuit paper, not a flagship one.**
- The deep reads gave 5 out of 5 to the papers combining light stimulation with imaging, population dynamics and many methods. In those, the key controls sit in supplements and supplementary notes.
- **PMC10689238** (Nat Neurosci, brainstem control of vocalisation, 3 out of 5) is a better first target for settling the format:
  - the classic logic of removing neurons, measuring the effect and controlling for side effects
  - a clean specificity control
  - one genuinely field-specific panel type (the spectrogram)
- Then stress-test it on a 5-out-of-5 paper such as **PMC7754708**.

**12. Expect expert difficulty to exceed any automatic estimate.**
- The heuristic put most papers at 2–3. The 12 expert deep reads put the same kind of papers at 4–5.
- Difficulty lives in conventions and in what the caption *leaves out*, which no text-only measure can see.
- Any difficulty signal shown to users should be calibrated against expert reads, not caption statistics.

## Appendix: files

| File | Contents |
|---|---|
| `papers.csv` | 409 rows in the brief's columns. `difficulty_1to5` is the heuristic, except 12 rows marked `expert deep read`. |
| `papers_extended.csv` | 409 rows of extra measured columns: methods words, references, supplementary sources, data repositories, abbreviation density, panel-parse failures |
| `raw/figures.jsonl` | 2,672 rows, one per main figure: panel count and how it was parsed, caption length, inferred types, statistics flags, caption abbreviations, references to supplements and methods |
| `raw/summary.txt` | Full aggregate output of `scripts/analyze.py` |
| `raw/search/hit_counts.json` | Open-access share by journal and year |
| `deep_reads/` | 12 figure-by-figure expert notes: PMC7723404, PMC7724145, PMC7754708, PMC7616703, PMC12712896, PMC7615379, PMC12696621, PMC11095940, PMC10689245, PMC7610668, PMC10689238, PMC6884697 |
| `scripts/` | `collect.py`, `parse.py`, `analyze.py`, `dump_paper.py` |

### Known limitations
- **Figure types come from caption keywords,** so they measure what captions *say*, not what panels show. They were checked by eye only on the 12 deep-read papers.
  - "Behaviour" and "bar/dot plot with statistics" are the broadest labels and the most likely to be over-counted.
  - "Schematic" is over-counted because the word appears in many combined captions.
- **Panel counts come from captions.**
  - Unlabelled figures count as 1 panel, which under-counts unlabelled grids.
  - Sub-panels (`A1`, `Ai`) are counted under their parent letter, which under-counts the true number of things to teach. The deep reads suggest by 30–100% for papers like PMC12712896.
- **Supplementary figure counts** were inferred from mentions in the text for 250 of 409 papers, so they're a lower bound.
- **Preprints are barely covered.** The bioRxiv set is only 8 papers because Europe PMC's preprint full-text endpoint failed.
- **Open-access shares** use Europe PMC's `OPEN_ACCESS:y` flag. It tracks deposited open-access full text, not every licence variant.
- **`word_count`** excludes figure captions, tables and references.
