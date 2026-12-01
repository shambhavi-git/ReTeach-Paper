# Bioinformatics and computational biology papers: what ReTeach Paper has to handle

**Scope:** genomics, single-cell and spatial omics, transcriptomics, proteomics, GWAS, structure prediction, and methods or tool papers.
**Date:** 2026-12-01.
**How numbers are labelled:**
- **measured:** parsed from the XML
- **estimated:** keyword inference or a heuristic
- **judged:** the agent's reading as a PI

**Data files** (in this folder):

| File | Contents |
|---|---|
| `papers.csv` | 255 rows: the corpus plus papers only read in depth |
| `figures.csv` | One row per figure, with caption, panel letters, inferred types and statistics flags |
| `analysis.json`, `extra.json` | Aggregate numbers used in this report |
| `scripts/01_search.py` … `08_merge_deep.py` | The pipeline that produced everything here |
| `raw/` | Downloaded files; not committed |

## Summary: top 10 findings

1. **Papers are dense and getting denser.**
   - A typical paper (median): 7,310 words, 5 main figures, 21 panels, 4 panels per figure, and 158 caption words per figure.
   - A quarter of captions run over 250 words.
   - Comparing 2018–20 with 2024–26:
     - Panels per paper rose from 14 to 25.
     - Papers containing a UMAP or t-SNE plot rose from 23% to 46%.
2. **Figures arrive as one image per figure, never one per panel.**
   - None of the 1,189 main figures has separate panel images.
   - 20% of captions have no panel letters at all, rising to 52% in *Bioinformatics*.
   - 48% of captions describe panels by position ("top", "left").
3. **Captions and images disagree in ways only a careful reader notices.**
   - Letter case differs between caption and image.
   - Cross-references point to the wrong panel.
   - Errors from copied text (a T-cell receptor panel labelled "BCR").
   - Adjusted and unadjusted P-values mixed across sibling panels.
4. **Supplements carry much of the argument.**
   - A paper typically has 29 references to supplements, against 31 to main figures.
   - 32.5% of papers cite supplements more often than main figures.
   - In 97.2% of papers, the supplementary figures are not in the XML.
   - 62% of papers ship spreadsheet or zip supplements holding the numbers behind the plots.
5. **Statistics are under-reported in captions.**
   - 25.9% of captions give P-values. Of those:
     - 60% name the test.
     - 36.7% mention correction for multiple testing.
     - 44% give n.
   - Only about 5% say whether n counts cells or donors.
6. **Benchmark papers bring their own metric vocabulary.**
   - Each uses 4–14 metrics.
   - Each metric has its own direction (higher or lower is better) and its own way of being combined into a score.
7. **Most jargon is never defined.**
   - A typical paper defines 18 abbreviations but never defines 70 other capitalised terms (gene, cell-type and tool names).
   - 6 of the defined abbreviations are reused thousands of words after their definition.
8. **Figure types** (inferred from keywords, about 77% precision).
   - Most common: schematics (76% of papers), heatmaps (47%), UMAP/t-SNE (35%), enrichment plots (35%).
   - A typical figure mixes 2 plot types, so classification has to happen per panel.
9. **Open access is lowest in the flagship methods journals.**
   - Nature Biotechnology 16%, Cell Systems 12%, Nature Methods 24%, Nature Genetics 36%.
   - Genome Biology, Nature Communications and PLoS Comput Biol: about 99%.
10. **The open sources have practical limits.**
    - PubMed Central (PMC) images are 650–800 px wide, while the publisher's copy is about 1,950 px.
    - Europe PMC full text took about 30 s per paper; NCBI's batch fetch returned 20 papers in about 5 s.
    - Code and data links: GitHub 78%, GEO/SRA 56%, "available on request" 17%.

## 0. Method

**Search**
- Europe PMC REST, stratified by 13 journals × 3 time periods (2018–20, 2021–23, 2024–26).
- Open-access full text only, reviews excluded, with a topic filter for broad journals.
- Result: 260 candidate papers.

**Full text**
- **Published papers:** NCBI E-utilities `efetch db=pmc`, batched 20 per call.
  - Europe PMC's per-article `fullTextXML` averaged about 30 s per paper that day, and parallel requests failed.
- **Preprints:** the bioRxiv API (`details` → `jatsxml`) returned 27 of 30 (two 404s, one 403).

**Parsing**
- JATS → `papers_raw.json` and `figures.csv`.
- 15 non-research items removed (news, corrections, obituaries, an award notice).
- **Final corpus:** 243 papers, 1,189 main figures, and 338 Extended Data figures that appear inside the XML.

**Corpus composition**
- **By journal:** Genome Biology 23, NAR 24, Bioinformatics 23, Nature Methods 24, Cell Systems 16, Nature Genetics 24, Genome Research 17, Nature Communications 18, PLoS Comput Biol 17, Nature Biotechnology 14, Genome Medicine 11, Cell Genomics 4, bioRxiv 28.
- **By period:** 75 from 2018–20, 86 from 2021–23, 82 from 2024–26.

**Open-access share:** hit counts from Europe PMC, by journal.

**Deep reads:** 14 papers. For each, captions, the body sentences that cite each figure, the availability and statistics sections, and 9 figure images pulled from PMC.

**Caveats**
- Papers were selected by Europe PMC relevance within each stratum, not randomly.
- Paywalled Nature-family journals are represented only by their open-access or author-manuscript papers.
- **Figure types come from caption keywords.** A spot check of 30 random (figure, type) pairs found:
  - 23 correct or plausible.
  - 3 wrong:
    - "distribution of" read as a histogram
    - "curve" on a phylogeny
    - Hi-C "contact enrichment" read as gene-set enrichment
  - 4 that couldn't be checked from the caption.
- Treat the figure-type percentages as ±20% relative.

## 1. Anatomy (measured, n = 243)

| Metric | Median | IQR | Notes |
|---|---|---|---|
| Body words (excluding captions and tables) | 7,310 | 4,743–9,535 | range 945–20,903 |
| Methods words | 2,733 | 1,321–3,988 | 30 papers keep Methods outside the body |
| Main figures | 5 | 4–6 | max 11 |
| Panels in main figures per paper | 21 | 11–32 | max 71 |
| Panels per main figure | 4 | 2–6 | 7.8% have ≥10; max 19 |
| Caption words per main figure | 158 | 95–249 | 24.6% over 250; 4.0% under 20; max 759 |
| Abbreviations defined "(ABC)" | 18 | 11–29 | max 76 |
| Capitalised terms never defined | 70 | 41–117 | includes gene symbols |
| Defined abbreviations reused >~3,000 words after definition | 6 | 2–11 | |
| Undefined capitalised terms per caption | 4.2 | 2.2–6.4 | |
| Highest supplementary figure number referenced | 7 | 0–12 | max 40 (scIB has 42) |
| References to supplements in body text | 29 | 9–50 | ≥10 in 74.9% of papers |
| References | 62 | 42–84 | |
| Display formulas | 0 | | ≥10 in 10.3% of papers |

**Per journal (medians)**

| Journal | n | words | main figs | panels/paper | panels/fig | caption words | abbr | max supp fig | supp refs | GitHub % | figs without letters % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Nature Biotechnology | 14 | 10695 | 5 | 26.5 | 6 | 224.5 | 28 | 11.5 | 52 | 85.7 | 4.8 |
| Nature Methods | 24 | 8292 | 4.5 | 26.5 | 6 | 216 | 18 | 9.5 | 31 | 91.7 | 5.8 |
| Genome Research | 17 | 7152 | 6 | 29 | 5 | 157 | 12 | 9 | 29 | 70.6 | 9.9 |
| Nature Communications | 18 | 8175 | 6 | 27 | 5 | 181 | 28 | 11 | 32 | 88.9 | 10.6 |
| bioRxiv | 28 | 6114 | 6 | 26 | 5 | 155 | 21.5 | 5.5 | 15 | 64.3 | 21.9 |
| Cell Genomics | 4 | 12314 | 6.5 | 20.5 | 4 | 176.5 | 35.5 | 22 | 57 | 100 | 34.6 |
| Cell Systems | 16 | 9623 | 6 | 29 | 4 | 208.5 | 19 | 7 | 28 | 81.2 | 10.9 |
| Nature Genetics | 24 | 7433 | 5 | 23 | 4 | 224.5 | 26 | 10 | 59 | 100 | 10.9 |
| Genome Medicine | 11 | 7092 | 4 | 16 | 3.5 | 143.5 | 25 | 10 | 38 | 72.7 | 22.9 |
| PLoS Comput Biol | 17 | 5091 | 4 | 8 | 3.5 | 81 | 16 | 4 | 10 | 82.4 | 32.3 |
| Genome Biology | 23 | 11353 | 5 | 17 | 3 | 157.5 | 24 | 10 | 48 | 78.3 | 22.5 |
| NAR | 24 | 4899 | 4 | 13.5 | 3 | 102 | 14.5 | 2 | 5 | 45.8 | 34.4 |
| Bioinformatics | 23 | 4468 | 5 | 9 | 1 | 76 | 8 | 0 | 5 | 78.3 | 52.5 |

**Two kinds of paper**
- **Tool, database and application-note papers** (Bioinformatics, NAR, PLoS CB): short, with few panels.
- **Flagship methods and genomics papers** (Nature Methods, Nature Biotechnology, Nature Genetics, Nature Communications, Cell Systems):
  - 5–6 panels per figure.
  - Captions over 200 words.
  - 30–60 references to supplements.

**Trend** (2018–20 → 2021–23 → 2024–26)

| Measure | 2018–20 | 2021–23 | 2024–26 |
|---|---|---|---|
| Median words | 5,875 | 7,496 | 7,953 |
| Panels per paper | 14 | 22 | 25 |
| Panels per figure | 3 | 4 | 5 |
| Papers with UMAP/t-SNE | 22.7% | 34.9% | 46.3% |
| Papers linking GitHub | 69.3% | 80.2% | 84.1% |

## 2. Figure types

### 2a. How common each type is (estimated)

| Type | % of main figures | % of papers |
|---|---|---|
| Schematic / pipeline / architecture | 33.3 | 76.1 |
| Heatmap | 17.8 | 46.9 |
| Box / violin | 16.7 | 39.9 |
| Scatter | 16.3 | 42.8 |
| Density / histogram | 16.2 | 46.5 |
| Bar | 16.2 | 42.8 |
| UMAP / t-SNE | 15.4 | 35.0 |
| Enrichment | 14.3 | 35.0 |
| Spatial map | 14.3 | 24.3 |
| Microscopy / histology | 12.2 | 25.5 |
| Line | 9.6 | 27.6 |
| Network | 7.6 | 23.0 |
| Benchmark | 7.4 | 24.7 |
| Genome browser track | 6.4 | 18.5 |
| Dot plot | 5.9 | 18.1 |
| Hi-C map | 5.0 | 8.6 |
| Venn / UpSet | 4.4 | 16.5 |
| Phylogenetic tree | 4.0 | 11.5 |
| PCA | 3.5 | 11.5 |
| ROC / PR | 3.5 | 12.8 |
| Trajectory | 3.4 | 11.5 |
| Locus zoom / fine-mapping | 2.8 | 9.5 |
| Manhattan | 2.1 | 7.4 |
| Circos | 2.0 | 6.6 |
| Volcano | 1.7 | 7.4 |
| Survival | 1.3 | 3.7 |
| Western | 1.2 | 4.5 |
| Structure | 0.8 | 3.3 |
| Sankey | 0.6 | 2.5 |
| QQ | 0.3 | 1.6 |
| Sequence logo | 0.3 | 1.6 |

- A figure typically contains 2 types (IQR 1–4, max 10), so classification has to be per panel.
- 13.7% of figures match no keyword: their captions describe the result rather than the plot. Their type has to be read from the image.

### 2b. What a reader must know for each type (judged, from the deep reads)

#### UMAP / t-SNE (Tran Figs 2–19; scIB Fig 2b,c; COVID atlas Figs 1, 4, 6)
- The axes have no units. Distances between clusters, cluster sizes and positions mean nothing; only the local neighbourhood matters.
- The colouring defines the claim. Tran plots each embedding twice:
  - coloured by batch, which should look mixed;
  - coloured by cell type, which should look separated.

  Read both rows.
- What the embedding was computed on matters. In sctransform Fig 6a, log-normalised data shows a sequencing-depth gradient within clusters.
- Visual mixing is only qualitative. The actual numbers are in companion metric figures.

#### Benchmark metric plots (Tran Figs 3–21; scIB Figs 2a, 3, 4)
- **Direction and transform of each metric.** Tran plots "1 − ASW batch" and "1 − cLISI".
- **How scores are combined:**
  - scIB weights 40/60 after rescaling each task to the same range.
  - Tran uses rank sums, where lower is better.
- **How failed runs are scored.** scIB gives them the unintegrated rank.
- **Hidden rows.** scIB says "55 additional rows not shown"; the full table is in Supp. Fig. 2.
- **Repeated captions.** Tran repeats an identical caption across 9 dataset-specific figures.
- **Comparable FDRs.** DIA-NN Fig 2 warns that the false discovery rates other tools report about themselves may not be comparable.

#### Heatmaps (scIB ED Fig 9; COVID Figs 6c, 7c; FAN-C Fig 4c,d)
- What scaling was applied (row z-score, or normalised to each gene's maximum). Comparisons are valid only within a row.
- Whether the ordering comes from clustering or was imposed, and which distance and linkage were used. This is usually only in the methods.
- The colour-bar midpoint and range.

#### Dot plots (cell2location Figs 3B, 3D, 4D)
- Dot size = fraction of cells expressing the gene.
- Colour = expression, scaled per gene.
- The reader has to be told which channel means which.

#### Volcano plots (COVID Fig 5A)
- Which way the log2 fold change runs.
- Whether the y-axis shows raw or adjusted P.
- The threshold lines and the test used.
- **Above all, the unit of replication.** Tests run on individual cells give huge significance driven purely by the number of cells.

#### MA / mean-difference plots (sctransform Fig 6d,e)
- Genes with low counts scatter widely by chance. The grey band shows chance variation at 1% FDR.
- The design is deliberate: identical cells, with one group down-sampled to 50%. Every "differentially expressed gene" is therefore a false positive.

#### Manhattan plots (Wray Fig 1c)
- −log10 P plotted against genome position.
- The 5×10⁻⁸ genome-wide significance line is a field convention, stated in only 1.6% of captions.
- Peaks are loci, not genes. Linking a peak to a gene needs fine-mapping, which is usually in the supplements.
- The y-axis is often truncated (Wray's starts at 3).

#### QQ plots (Wray Fig 1b; ABC ED Fig 2d)
- Departure from the diagonal can mean real polygenic signal or inflation.
- Wray shows λ = 1.318 alongside λ1000 = 1.002. The reader needs to know that λ grows with sample size, and that LD score regression intercepts separate signal from inflation.
- Axes are often capped (10⁻¹² in Wray, 10⁻²⁰ in ABC).

#### ROC / PR curves (ABC Figs 3a, 4b, ED 3; DoubletFinder Fig 1D)
- The PR baseline equals the positive rate (an unlabelled grey line in ABC).
- ABC's single-point comparators are letter-coded (G, T, J, D, L, P, H, E) and explained only in the caption.
- Check whether the curve was measured on the training data or held-out data.
- Panels refer to each other ("red dot in a").

#### Genome browser tracks and arcs (ABC Figs 1b,c and 2a,b; FAN-C Fig 3I–O)
- Read the coordinates, the scale bar and the track types (DHS, H3K27ac, CTCF, insulation, directionality).
- Arc colour and width encode the direction and size of the effect.
- Check whether tracks share a y-scale.
- Labels are tiny. FAN-C 3O's gene names are a few pixels high in the 729-px PMC image.

#### Hi-C maps (FAN-C Figs 3, 4)
- Bin size, normalisation (KR or ICE) and transform (observed/expected, log2).
- Signal decaying away from the diagonal is expected.
- The features to look for are TADs, loops and compartments. Saddle and aggregate plots are averages.

#### Phylogenetic trees (Nextstrain Fig 1)
- Whether the x-axis is calendar time or substitutions per site.
- Colour shows a trait. In the screenshot there is no legend, only a "Country" dropdown.
- No branch support values are shown, and the rooting is assumed.

#### Sequence logos (JASPAR 2024 Fig 2)
- Letter height = information content in bits (max 2 for DNA).
- Matrix versions change when the motif is trimmed (MA0148.4 → .5).
- **Easy to misread:** in Fig 2D, the Gini coefficient falls after trimming, yet the caption says informative positions become "concentrated".

#### Structure renderings (AlphaFold Figs 1b–d, 5b)
- The colour convention is set per paper (here, blue = predicted, green = experimental).
- Metric directions:
  - r.m.s.d. in Å: lower is better.
  - GDT and lDDT-Cα, on 0–100: higher is better.
  - TM-score.
- Note what's excluded ("four residues… B-factor outliers not depicted").

#### Schematics (76% of papers)
- They define the vocabulary for every later panel, so teach them first.
- They often encode details defined only in the methods:
  - tensor shapes (AlphaFold's s × r × c)
  - numbered steps (cell2location's (1)–(4))

#### Spatial maps (cell2location Figs 2–4)
- Colour shows abundance estimated by the model, not a measurement.
- Note which tissue section is shown ("a better representative section").
- Insets refer back to other panels.

#### Proteomics identification curves (DIA-NN Fig 1b)
- The FDR on the x-axis is itself estimated, using a two-species (human–maize) library in which each maize hit counts as a false hit.
- Understanding target–decoy logic is a prerequisite.

#### Box plots
- Whisker definitions vary. DIA-NN's whiskers run from the 1st to the 99th percentile.
- Only 49.5% of box-plot captions define the box.

## 3. Statistics in captions (measured, 1,189 main captions)

| Caption contains | % |
|---|---|
| P-value | 25.9 |
| Named test | 20.9 |
| n reported | 18.7 |
| Error bars or CI defined | 14.6 |
| A multiple-testing term | 13.2 |
| Box defined | 8.2 |
| Significance stars | 7.1 |
| Genome-wide threshold | 2.5 |

**Captions that give P-values**
- 60.1% name the test.
- 36.7% mention correction for multiple testing.
- 44.1% give n.

**Other figures**
- 49.5% of box and violin figures define the box.
- 35.5% of bar and line figures define the error bars.

**What n counts**
- Only 1.8% of captions say n counts cells or spots, and 3.2% that it counts donors, mice or patients.
- Examples where n is cells:
  - DoubletFinder's Wilcoxon test uses n = 33,328 cells.
  - The COVID atlas volcano plot is based on tests on individual cells.

**Statistics mentioned anywhere in the full text** (% of papers)

| Term | % |
|---|---|
| FDR | 39.1 |
| Effect size or odds ratio | 32.9 |
| Confidence interval | 25.1 |
| Permutation | 18.9 |
| Bonferroni | 18.1 |
| Cross-validation | 14.8 |
| Bootstrap | 12.8 |
| Benjamini–Hochberg (by name) | 8.2 |
| 5×10⁻⁸ | 8.2 |
| q-value / Storey | 6.6 |

**Patterns**
- **Statistics pushed into supplements.** ABC's Extended Data captions say the P-values, test statistics, confidence intervals, effect sizes and degrees of freedom are in Supplementary Table 3.
- **Inconsistency within one caption.** The COVID atlas Fig 2 uses adjusted P in panel A and unadjusted P in B–C.
- **No uncertainty on benchmark figures.** Tran plots point estimates while its text quotes p = 0.015 and p < 0.001. AlphaFold and scIB do show bootstrap CIs or SE.

## 4. Code, data and supplements (measured, % of 243 papers)

**Availability**

| Item | % of papers |
|---|---|
| Data availability statement | 84.4 |
| GitHub link | 78.2 |
| Docker, Conda, Bioconductor or CRAN | 59.3 |
| GEO, SRA, ArrayExpress, EGA or dbGaP accession | 55.6 |
| Code availability statement | 54.7 |
| Zenodo, figshare or OSF | 44.9 |
| "Source data" | 30.5 |
| "Available upon request" | 16.9 |

**Supplements**
- Typical ratio of references to supplements versus main figures: 0.7 (IQR 0.5–1.3). 32.5% of papers cite supplements more often than main figures.
- **97.2% of papers that cite supplementary figures don't include them in the XML.** The exceptions are Nature Extended Data and some bioRxiv XML.
- File types across the 260 downloaded XML files: xlsx 614, pdf 344, docx 112, zip 43, tif 32, txt 27, xls 23, mp4 23.
- 62% of papers have tabular or zip supplements.

**Restricted access**
- Wray 2018 needs 23andMe data, available only under an agreement.
- DoubletFinder, ABC and Wray are PMC author manuscripts with no open-access licence.

## 5. What makes these papers hard

1. **Unnamed panels.**
   - 20.2% of figures have no panel letters in the caption (52.5% in Bioinformatics, 34% in NAR).
   - 47.9% of all captions locate panels by position. That includes 26.2% of the figures with no letters.
   - Tran's UMAP figures have 32 unlabelled sub-plots each.
   - Wray's figure image has no letters at all.
2. **Captions that don't match the image.**
   - Letter case differs (Tran Fig 3, FAN-C Fig 3).
   - FAN-C Fig 3d says "same region as in a" when the region is in b.
   - The COVID atlas Fig 3D says "BCR" on a T-cell panel.
   - Formal gaps in letters are rare (2.1%), so most errors are in meaning, not formatting.
3. **Metric vocabulary.** Benchmark papers use 4–14 metrics, each with its own direction and way of combining scores.
4. **Unexplained names.** A typical paper defines 18 abbreviations but leaves 70 capitalised terms undefined (genes, cell types, tools). That's about 4.2 undefined terms per caption, and 6 defined abbreviations reused far from their definition.
5. **Hidden or inconsistent statistics** (§3).
6. **Algorithms live in the supplements.**
   - AlphaFold has 18 pointers to its Supplementary Methods.
   - scIB has 42 supplementary figures.
   - DIA-NN is a Brief Communication with 2 figures and a 281-word caption.
7. **Assumed modelling knowledge:**
   - negative binomial GLMs
   - regularisation
   - Bayesian deconvolution
   - target–decoy FDR
   - LD score regression
   - heritability on the liability scale

**Difficulty scores in `papers.csv`**
- Corpus rows use a transparent heuristic, the `difficulty()` function in `03_parse.py`. These are estimates.
  - Distribution: score 1 = 17 papers, 2 = 54, 3 = 60, 4 = 76, 5 = 36.
- The 14 deep-read rows carry a PI-style judgement, marked DEEP-READ.
  - Easiest: fastp (1).
  - Hardest: DIA-NN and AlphaFold (5).

## 6. Machine-readability

**Open access by journal** (Europe PMC, 2018–2026)

| Journal | % open access | % with full text in Europe PMC |
|---|---|---|
| Genome Biology | 99.9 | 99.9 |
| Genome Medicine | 99.8 | 99.8 |
| BMC Bioinformatics | 99.8 | 99.8 |
| Nature Communications | 99.7 | 99.7 |
| PLoS Comput Biol | 99.4 | 99.4 |
| NAR | 95.9 | 98.0 |
| Cell Genomics | 94.8 | 96.6 |
| Genome Research | 87.5 | 89.2 |
| Bioinformatics | 62.8 | 74.4 |
| Briefings in Bioinformatics | 56.9 | 63.7 |
| Nature Genetics | 36.4 | 52.1 |
| Nature Methods | 24.1 | 35.8 |
| Nature Biotechnology | 16.4 | 25.0 |
| Cell Systems | 11.6 | 49.1 |

- The Nature and Cell counts include non-research items, so the true open-access share of research articles is somewhat higher.
- cell2location (Nature Biotechnology 2022) has no PMC copy, but its bioRxiv XML was available.

**What JATS XML reliably gives**
- Sections, figure labels and full captions.
- Extended Data inside the XML.
- Availability statements, references and supplement links.
- Panel letters, from bold tags in 57% of captions and "(a)"-style patterns in 23%.

**Where JATS breaks**
- Every figure is a single composite image. 83 figures have two image elements, which in the cases checked were jpg and gif copies of the same image.
- Author-manuscript XML puts Extended Data before the main figures (ABC).
- bioRxiv XML runs panel letters into the previous sentence ("divergence.C."), so parsing failed on cell2location Fig 2.
- 0.9% of captions contain raw LaTeX.
- Encoding errors ("Pearson�s").
- A Cyrillic "с" inside "сell2location" in one abstract.
- Label variants: "Fig. 1", "Fig. 1 |", "Figure 1.", "Fig 4", "Fig. 9:".
- Supplementary figures are missing.

**Images**
- PMC serves JPEGs 646–800 px wide (9 checked, 47–238 KB), via `pmc.ncbi.nlm.nih.gov/articles/instance/<id>/bin/<file>`, which redirects to a CDN.
- Europe PMC image URLs returned 403 to scripts.
- Springer's PNG of the same Tran figure was 1946×1453 px.

**APIs**
- Europe PMC `fullTextXML`: about 30 s per article, and parallel requests failed.
- NCBI `efetch`: 20 articles in about 5 s.
- bioRxiv API: fast.

## 7. Implications for ReTeach Paper

1. **Find panels in the image itself.**
   - Detect panel boundaries and letters with a vision step, then match them to the caption.
   - Allow for case differences, letter ranges, "top/bottom" descriptions and numbered sub-steps.
   - The coverage map should count the actual sub-plots, not just the caption's letters.
2. **Use high-resolution images.** Prefer the publisher's or PDF images (about 2.5× larger) over PMC's ~750 px.
3. **Treat supplements as core inputs.**
   - Parse supplementary PDFs and Word files.
   - Read the spreadsheets that hold benchmark results and the numbers behind differential-expression results.
   - In this field, "Supp. Fig. X included because Fig. Y depends on it" is the norm.
4. **Order the reading guides by how common and how hard each figure type is:**
   - Schematics (76% of papers)
   - Heatmaps (47%)
   - UMAP (35%, rising to 46%)
   - Box and violin plots, including the unit of replication
   - Benchmark-metric plots
   - Enrichment plots, dot plots and spatial maps
   - Then the decisive genomics types: Manhattan, QQ, locus zoom, browser tracks, Hi-C, sequence logos, trees, structures

   §2b is the first draft of each guide.
5. **Give each paper a metric glossary** in "What you need to know first", covering each metric's definition, range, which direction is better, and how scores are combined. Annotate every axis with its direction.
6. **Add a statistics check to the reviewer pass.** For each panel, record:
   - the test
   - n, and what n counts
   - whether P is adjusted
   - the threshold

   Flag missing items, sibling panels that disagree, and P-values that appear only in the text.
7. **Check captions against images,** including cross-references ("same region as in a") and errors from copied text.
8. **Explain unfamiliar names.**
   - Look up genes and cell types (HGNC, Cell Ontology).
   - Add a one-line card for each software tool.
   - Re-expand abbreviations at every step.
9. **Fetch papers from sources in this order:** NCBI efetch batch → Europe PMC → bioRxiv API → the publisher, through the browser extension.
   - Normalise Unicode, strip LaTeX, and handle every figure-label variant.
   - Expect Nature Methods, Nature Biotechnology and Cell Systems papers to be closed 50–75% of the time. Preprints fill the gap.
10. **Use separate walkthrough templates for different kinds of paper.**
    - **Tool notes** (typically 9 panels and 76-word captions): what it does, how it's evaluated, when to use it.
    - **Flagship benchmark papers:** metric glossary → benchmark design → results per dataset → recommendation.
    - **Repeated figure series** (like Tran's 9 identical captions): teach once, then show a comparison table. This keeps it simpler, not longer, while still covering everything.
11. **Link code and data.** 78% of papers link GitHub and 56% link GEO/SRA, so each figure's evidence card can point to its repository and dataset accession.

## Appendix: papers read in depth

`raw/deep/digest_*.txt` holds the captions and the sentences citing each figure.

1. **Tran 2020, Genome Biol, 10.1186/s13059-019-1850-9.** A benchmark of batch-correction methods.
   - 21 main figures in 9 pairs:
     - a UMAP grid of 14 methods × 2 colourings, with 32 unlabelled sub-plots;
     - a metric figure with panels a–d (ASW, ARI, LISI, kBET).
   - Captions are templated. Letters are uppercase in the image and lowercase in the caption.
   - Fig 3D has 14 lines in similar colours that are hard to tell apart.
   - P-values appear only in the text.
   - Fig 20 is a simulated differential-expression test (F-score box plots). Fig 21 shows rank sums as ridgelines, plus memory and runtime.
2. **Hafemeister & Satija 2019, Genome Biol (sctransform).**
   - 6 figures.
   - Fig 3a,b are defined only as "analogous to Fig 1d,e".
   - Fig 5 shows per-gene residual maps under 3 error models.
   - Fig 6d,e are MA-type differential-expression plots with a chance band at 1% FDR.
3. **Luecken 2022, Nat Methods (scIB).**
   - 5 main, 9 Extended Data and 42 supplementary figures; 14 metrics.
   - Fig 2a is a "funky heatmap" combining size, colour rank and bars, with 55 rows hidden.
   - Fig 5a is a criteria table where a blank cell means "cross" except in three rows.
4. **Demichev 2020, Nat Methods (DIA-NN).**
   - 2 figures.
   - The FDR on the axis is estimated using a two-species library, where each maize hit counts as false.
   - Whiskers run from the 1st to the 99th percentile.
   - The n values in captions are in the thousands of peptides.
5. **McGinnis 2019, Cell Syst (DoubletFinder; author manuscript).**
   - 2 figures with 371- and 231-word captions.
   - Parameters pN, pK, pANN and BCMVN.
   - Wilcoxon test with BH correction, where n is cells.
6. **Fulco 2019, Nat Genet (ABC model).**
   - Genome browser views from CRISPRi-FlowFISH, with −log10 P under each element.
   - A PR curve with letter-coded single-point comparators.
   - A calculation cartoon (Fig 3b) in arbitrary units.
   - Statistics are in Supp. Table 3. Extended Data figures come before the main figures in the XML.
7. **Wray 2018, Nat Genet (major depression GWAS).**
   - Fig 1 combines three plots, with no panel letters in the image:
     - a plot of cohorts accumulating;
     - a QQ plot (λ = 1.318; λ1000 = 1.002; capped at 10⁻¹²);
     - a Manhattan plot.
   - Also: a genetic risk score on the liability scale, LDSC enrichment, and a GTM pathway map (Fig 4) that needs its own explanation.
   - Data restricted by 23andMe.
8. **Jumper 2021, Nature (AlphaFold).**
   - Bootstrap CIs on the CASP14 results.
   - Overlaid structures.
   - Architecture diagrams with tensor shapes.
   - Ablations and recycling trajectories.
   - 18 pointers to the Supplementary Methods.
9. **Chen 2018, Bioinformatics (fastp).** An easy paper: 6 small figures with 37-word captions, covering the workflow, an adapter-seed cartoon, base-content curves and a duplication plot.
10. **JASPAR 2024, NAR.**
    - Sequence logos in bits, before and after trimming.
    - A histogram of trimmed positions.
    - A Gini density plot whose direction is counter-intuitive.
    - A graphical abstract counted as a figure.
11. **Hadfield 2018, Bioinformatics (Nextstrain).** One figure: a web-app screenshot with a time-scaled tree, a transmission map and an entropy track. No legend and no branch support values.
12. **Kleshchevnikov 2020, bioRxiv (cell2location; the Nature Biotechnology version has no PMC copy).**
    - Captions of 268–323 words, with numbered sub-steps and "plotted as in above".
    - Spatial density maps, dot plots and smFISH validation.
    - A Cyrillic look-alike letter in the abstract.
13. **bioRxiv PPR232379 (COVID-19 single-cell atlas, 1,462,702 cells).**
    - Adjusted and unadjusted P mixed across panels.
    - A volcano plot based on tests on individual cells.
    - A BCR/TCR error from copied text.
    - Supplementary figures included inline (Figure S1, …).
14. **Kruse 2020, Genome Biol (FAN-C, Hi-C).**
    - Fig 3 has 15 panels, A–O. The caption for 3d points to the wrong panel.
    - "Note the outlier on the far right" is never explained.
    - Gene labels are unreadable at PMC resolution.
