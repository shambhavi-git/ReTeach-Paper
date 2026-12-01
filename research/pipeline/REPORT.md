# Ingest and understanding pipeline: technical feasibility

Research area: `pipeline`. Written 2026-12-01. Scripts are in `scripts/`. Raw data is in `raw/` (not committed, untrusted) and was downloaded by the scripts.

**How to read this report.** Each finding is labelled by where it came from:
- **[M] Measured:** we pulled data or ran a tool ourselves.
- **[L] Literature or vendor source:** from two literature-review sub-agents; points they flagged as uncertain are marked [U].
- **[E] Estimate.**

## 0. Bottom line

1. **Legal full text exists for about 78–80% of recent biology papers [M].**
   - Only about 42–48% come as JATS XML.
   - Only about 30–34% are JATS *and* CC-BY/CC0, which is what we need to display figures freely.
   - Neuroscience is weakest: the Cell Press neuro journals and J Neurosci gave 0% JATS in the open-access subset.
   - So we need tiers: the full experience for JATS + CC-BY; teaching only, with figures linked or shown from the user's own copy; and user-supplied PDFs.
2. **Use JATS first with a PDF fallback, but always take figure pixels from the PDF [M].**
   - JATS gives exact sections, captions, cross-references and reference DOIs.
   - PMC serves figure JPGs at only about 670–800 px wide. The PDFs embed rasters of about 1,470–2,000 px (300 dpi).
   - At PMC size, tick labels are illegible.
3. **PDF parsers recover body text well but break captions [M].**
   - Body recall was 0.88–0.99.
   - Marker spliced body text into 5 of 7 captions.
   - Docling attached body paragraphs as captions for 2 of 7 figures.
   - PyMuPDF4LLM kept captions in one piece for only 40–100% of figures, depending on the paper.
4. **Splitting figures into panels is the hardest unsolved step.**
   - Classic whitespace splitting (XY-cut) matched the caption's panel count on 4 of 20 real figures [M].
   - Fine-tuned detectors reach about 0.87 mAP@0.5 on figures like the ones they were trained on, but only about 0.37 mAP on real ImageCLEF figures [L].
   - Bounding boxes from a VLM that hasn't been fine-tuned are worse [L].
5. **Frontier multimodal models read isolated charts at roughly human level [L], but they still fail in three ways:**
   - They attach the wrong condition to a panel: in CrossPanel, 8–57% of answers marked *correct* contain factual errors.
   - They fail on microscopy about half the time.
   - They read exact values poorly.
   - So teach trends from the image, and take numbers only from the text, tables or source data.
6. **Turning references into DOIs works well enough [M].**
   - Crossref `query.bibliographic` got 115 of 120 right (95.8%) on the first result. All 5 misses were another version of the same work.
   - Classifying why a paper is cited reaches about 80–89 macro-F1 on SciCite [L]. That's good for ranking which citations matter, not for presenting verdicts.
7. **Cost [E]:** about $1.5–3.5 per paper, run once, at list prices; roughly half with the Batch API. About $0.15–0.30 per reader profile. Narration costs $0.05–6 per paper depending on the TTS option.

## 1. Getting full text legally

### 1.1 Sources

**Unpaywall**
- Returns OA status, best OA URL, licence and version. Free with an email address.
- OpenAlex's OA fields come from the same data: on 196 DOIs they agreed 100% on `is_oa` and on licence [M].
- Gives locations only, no text. Returns 404 for some non-Crossref DOIs [M].

**Europe PMC REST**
- Search, plus JATS via `/{PMCID}/fullTextXML` (open-access subset only), `/supplementaryFiles`, `/references` and `/citations`. About 10 requests/s.
- Searching by DOI misses eLife. OpenAlex stores versioned DOIs (`10.7554/elife.104896.3`) while Europe PMC stores `10.7554/eLife.104896`. We fixed 19 rows by matching on PMCID instead [M].

**PMC Cloud (AWS Open Data, `pmc-oa-opendata`)**
- One folder per article (`PMCxxxx.N/`) with the XML, plain text, PDF, figure images, supplements and a JSON file. The JSON includes `license_code`, `is_manuscript`, `is_retracted` and the media URLs [M].
- Free, no login, works over HTTPS or S3.
- This was the only route that gave our scripts PDFs. The `pmc.ncbi.nlm.nih.gov/.../pdf/` and `europepmc.org` render endpoints returned HTML or 403 [M].
- PMC retired its FTP and OA web service in August 2026 [L].

**bioRxiv/medRxiv API**
- The `details` endpoint gives the licence, a JATS link and the DOI of the published version [M].
- Bulk access is through a requester-pays S3 bucket of MECA bundles.
- The JATS link works after a redirect (200, 272 KB). The PDF link returns 403 to scripts [M].

**CORE API v3**
- Covers green open-access copies in repositories. Not tested (the site returned 403). Commercial use needs a paid plan [U].

**OpenAlex**
- Gives metadata, OA status, licence, `referenced_works` and PMCID.
- An API key has been required since February 2026. Without one, an IP gets about $0.10/day, at about $0.0001 per list call [M]. A free key gives $1/day; paid plans cost $5k–20k a year [L].
- An OR across different filter fields returns HTTP 400 [M].

**Crossref**
- Metadata, licence and text-mining links, and bibliographic matching.
- Rate limits: 1 query/s public, 3/s in the polite pool (with `mailto`), 150/s on Plus. Licence metadata is often missing [L].

### 1.2 Measured open-access share (800 DOIs, 2024-01 to 2026-10) [M]

**Method:**
- **Random sample (500), seeded, by OpenAlex primary topic:**
  - Neuro: Cellular & Molecular Neuroscience plus Cognitive Neuroscience (150).
  - Biotech: Cell Biology plus Biotechnology (150), and the CRISPR topic (50).
  - Bioinformatics: topics for single-cell, genomic networks, machine learning in bioinformatics, phylogenomics and gene regulation (150).
- **Key journals (300):** 15 articles from each of 20 journals.
- **Checks:** every DOI was looked up in Europe PMC (in PMC? in the open-access subset, meaning JATS is available? licence?). Every 4th DOI was also checked in Unpaywall.

| Group | n | Any legal OA copy | In PMC | JATS (EPMC OA subset) | Best licence CC-BY/CC0 | JATS + CC-BY/CC0 |
|---|---|---|---|---|---|---|
| Bioinformatics | 150 | 86% | 62% | 59% | 61% | **45%** |
| Biotech | 200 | 75% | 44% | 38% | 38% | **22%** |
| Neuro | 150 | 74% | 39% | 30% | 50% | **27%** |
| All random | 500 | 78% | 48% | 42% | 48% | **30%** |
| Key journals | 300 | 82% | 63% | 48% | 43% | **34%** |

- **By year,** JATS availability is flat: 45% (2024), 43% (2025), 44% (2026).
- **OA routes, random sample:** gold 36%, hybrid 19%, diamond 12%, green 8%, bronze 3%, closed 22%.
- **Licences among OA papers:** CC-BY/CC0/SA 62%, NC or ND variants 23%, no licence 14%.

**Key journals** (n = 15 each, so roughly ±25 percentage points):

| Journal | Any OA | JATS | JATS + CC-BY | Note |
|---|---|---|---|---|
| eLife | 100% | 100% | 100% | |
| Bioinformatics | 100% | 100% | 100% | |
| PLoS Comput Biol | 100% | 93% | 93% | |
| Genome Biology | 100% | 93% | 80% | |
| Nature Communications | 100% | 100% | 53% | |
| Nature | 73% | 60% | 40% | |
| Nature Neuroscience | 53% | 40% | 40% | |
| NAR | 100% | 100% | 33% | |
| Science Advances | 100% | 100% | 33% | |
| Cell Reports | 100% | 40% | 0% | |
| Science | 67% | 20% | 20% | |
| Molecular Cell | 93% | 13% | 13% | |
| Cell | 73% | 7% | 7% | |
| Nature Methods | 33% | 20% | 13% | |
| Nature Biotechnology | 47% | 7% | 7% | |
| Neuron | 60% | 0% | 0% | |
| Current Biology | 80% | 0% | 0% | |
| Cell Systems | 87% | 0% | 0% | |
| J Neurosci | 100% | 0% | 0% | All in PMC, but none in the open-access subset |

**bioRxiv preprints:** 1,586 in our categories (1–14 Sep 2026 and 1–7 Sep 2025). All have a JATS link.
- Licences: CC-BY 34%, CC0 1.5%, CC-BY-NC-ND 29%, no reuse 21%, CC-BY-NC 11%, CC-BY-ND 4%.
- Neuroscience preprints are no better: 32% CC-BY.

**What this means:** access is not the main blocker. Format is (less than half are JATS), and so are display rights (about a third) and the gap for neuro and Cell Press journals. The browser extension and PDF upload are core features, not extras.

### 1.3 Licences [L; not legal advice]

| Licence | Show crops and overlays | Store our own explanations | Commercial use |
|---|---|---|---|
| CC-BY / CC0 / SA | Yes, with attribution and "changes made" | Yes | Yes |
| CC-BY-NC(-SA) | Only in a non-commercial context | Yes | No |
| ND variants | Unmodified only, so crops and overlays are risky | Commentary is fine | ND: yes; NC-ND: no |
| No licence, bronze, NIH author manuscripts, Elsevier user licence | No: link out, or render from the user's own copy | Text and data mining for analysis only; our own words plus short quotes | No |

- PMC's open-access subset counts ND as "commercial use allowed", so we must filter ND out ourselves.
- NIH's zero-embargo policy (from 1 July 2025) adds many readable author manuscripts that carry no CC licence.
- Text and data mining exceptions cover analysis, not redistributing figures.
- Images inside OA papers can carry their own terms: every Nat Commun schematic we saw was "Created in BioRender" [M].

**Rule:**
- Store the licence for every paper.
- Render crops and overlays only for CC-BY, CC0 and SA.
- For all other papers, store only our analysis and quotes, and render figures in the user's browser from their own copy. This fits the "we don't store the PDF" principle.

## 2. Structure extraction

### 2.1 What JATS gives [M], 4 CC-BY papers

| Paper | Body words | Figures | References (with DOI) | Body citations to refs / figs | Supplements |
|---|---|---|---|---|---|
| eLife PMC11293866 (neuro) | 8,779 | 5 main + 3 figure supplements + 1 | 47 (45) | 62 / 72 | |
| Genome Biol PMC12683811 (ctSVG) | 7,404 | 5 | 44 (33) | 54 / 38 | |
| Nat Commun PMC12775124 (DCAF10) | 7,035 | 7 | 55 (54) | 78 / 55 | 8 "Supplementary Data" xlsx |
| Nat Commun PMC13728146 (Vstm2b) | 19,160 | 10 | 78 (78) | 134 / 77 | "Source data" xlsx with 115 sheets |

**What JATS gives exactly:**
- the section tree
- links from the text to every figure and reference, so "which sentences discuss Fig 3D" is a simple lookup
- each figure bound to its caption and image
- the licence
- reference DOIs and PMIDs

**What it lacks:**
- **Panel geometry.** No JATS file contains panel boxes.
- **A clean panel structure in captions.** Panel letters come with complications:
  - ranges such as "b–e" and "c–f, k, l"
  - repeats, e.g. Genome Biol Fig 1 runs `a, c, a, b, c…`
  - pairings such as "A, G" and "B, H"
- **Consistent encoding.** Reference DOIs were in `<pub-id>` in eLife but in `<ext-link ext-link-type="doi">` in Nat Commun. A naive parser found 0 of 78 DOIs in the second.

### 2.2 PDF parsers [M]

**Setup:**
- Tools: PyMuPDF4LLM 2.0, Docling (CPU, no OCR) and Marker (CPU, one paper only).
- Not run: GROBID (its public demo server stayed asleep, and we only have JDK 8 while it needs 21) and MinerU.
- Scoring against each paper's JATS:
  - *Body recall:* the share of 300 random 6-word fragments from the JATS body that appear in the parser output. Math, sub- and superscripts and digits are stripped first.
  - *Caption in one piece:* the caption appears as one unbroken run.

| Tool | Paper | Body recall | Caption start | Caption end | Caption in one piece | CPU time |
|---|---|---|---|---|---|---|
| PyMuPDF4LLM | eLife | 0.99 | 1.0 | 1.0 | 0.75 | about 20 s |
| PyMuPDF4LLM | Genome Biol | 0.96 | 1.0 | 1.0 | 1.0 | about 20 s |
| PyMuPDF4LLM | DCAF10 | 0.88 | 1.0 | 1.0 | 0.71 | 23 s |
| PyMuPDF4LLM | Vstm2b | 0.93 | 1.0 | 1.0 | 0.40 | 35 s |
| Docling | eLife | 0.98 | 1.0 | 0.88 | 0.62 | 182 s |
| Docling | Genome Biol | 0.97 | 0.60 | 0.60 | 0.60 | 41 s |
| Docling | DCAF10 | 0.90 | 0.86 | 0.86 | 0.86 | 54 s |
| Docling | Vstm2b | 0.96 | 0.90 | 0.90 | 0.80 | 69 s |
| Marker | DCAF10 | 0.89 | 1.0 | 1.0 | 0.29 | 140 s |

**What worked:**
- Body text came through for all tools (0.88–0.99). Most misses are artefacts: genotype superscripts like Lyn^WT, ligatures and hyphenation.
- Docling found every main figure, and on eLife it paired all 5 with the right caption.
- Nat Commun and Genome Biol figures are single 300-dpi images, 1,470–2,000 px wide.

**What broke:**
- **Captions mixed with body text where a caption crosses a column or page.** Marker produced "…significant Nt**the lack of binding in our experiments (Figs. 1e; 2d…)**" and only 2 of its 7 captions were in one piece. PyMuPDF4LLM managed 4 of 10 on Vstm2b.
- **Docling caption matching:**
  - DCAF10 Figs 2 and 4 got body paragraphs as captions, and Fig 6 got none.
  - Genome Biol was missing 2 of 5 captions.
  - It saved the eLife running-header logo as a "picture" on all 19 pages: 21 junk pictures against 5 real figures.
  - It did not detect eLife figure supplements.
- **eLife figures are vector graphics** (no raster over 200k px), so the page has to be rendered. One Nat Commun PDF, by contrast, has 111 image fragments.
- **Speed on CPU:** 40–180 s per paper, which is fine for a pipeline that runs once per paper.

**Licences:**
- PyMuPDF: AGPL or commercial.
- Docling: MIT [U].
- Marker: model weights are free only below $5M revenue or funding, and never for competitors.
- GROBID: Apache-2.0.

### 2.3 Resolution [M]

| Source | Typical width |
|---|---|
| PMC/JATS figure images | 667–800 px (newer ones are webp) |
| PDF images | 1,470–2,000 px |
| Docling crops at 2× | about 1,050 px |

- In `raw/resolution_demo/`, DCAF10 Fig 5d from the PMC JPG is 185×181 px and its y-axis ticks are unreadable. The 300-dpi page render is crisp.
- **Rule:** take text and structure from JATS, and pixels from a 300-dpi render of the PDF.

### 2.4 Other parsers [L]

- **GROBID 0.9.1:** references F1 87–90 and callout linking about 84 on bioRxiv, but figure titles only about 48. About 1 s per PDF. Use it as the fallback for references, callouts and sections only.
- **OmniDocBench v1.5:** PaddleOCR-VL 92.9–94.5 (Apache-2.0), MinerU2.5 90.7, dots.ocr 88.4.
- **olmOCR-Bench:** Chandra 83.1, olmOCR 2 82.4 (Apache-2.0, about $200 per million pages), Marker 76.1, Mistral OCR 72.0 (API, about $2–4 per 1,000 pages).
- **Frontier LLMs reading PDF pages:** Claude uses about 1.5–3k tokens per page; Gemini about 258 tokens per page. Good for understanding, not for coordinates.
- **Older figure extractors:** Nougat is CC-BY-NC and superseded. DeepFigures scores about 0.81 F1 on PubMed. PDFFigures2 is tuned for computer-science papers.

## 3. Splitting figures into panels

### 3.1 Baseline [M]

- XY-cut on 20 JATS figure images matched the caption's panel count exactly on 4 of 20 (over-split 9, under-split 7).
- Why it fails:
  - **Staggered rows with no full-width gaps:** DCAF10 Figs 4 and 5 came out as 1–2 boxes for 11–13 panels.
  - **Section header bars and paired sub-plots inside one lettered panel:** eLife Fig 1 gave 19 boxes for 11 letters.
  - **Shared legends.**
  - **Unlabelled figure supplements.**
- At 700 px wide, panel letters and tick labels are only about 6–10 px tall.

### 3.2 Literature [L]

- **ImageCLEF 2016** (about 8.4k figures):
  - Open-PMC's DAB-DETR scores 36.9 mAP / 73.6 F1 on real figures, despite 98.6 mAP on synthetic ones.
  - Qwen2.5-VL-32B without fine-tuning scores 30.1 / 68.1.
- **MedICaT:** 217k images, 75% of them multi-panel. Panel detection 79.3 mAP; caption alignment F1 67.5–71.9 (90.8 with perfect inputs).
- **FigEx2 / BioSci-Fig-Cap (2026):**
  - 7.2k figures, 38k pairs. 0.728 mAP@0.5:0.95 (0.871 @0.5) on its own data, about 0.29 on MedICaT.
  - Qwen3-VL-8B without fine-tuning scores 0.439 / 0.578.
- **Large training sets:** PMC-OA (1.6M panels), Open-PMC-18M, BIOMEDICA (24M).
- **EMBO SourceData:** 68k experiments annotated at panel level, on Hugging Face.
- **Approaches that start from the panel letters** (EXSCLAIM!, YOLO-OCR) work when the letters are present.
- No benchmark covers insets, shared axes, unlabelled panels or nested panels (Ai/Aii).

### 3.3 Splitting the caption

**Evidence [L, M]:**
- An LLM copying out each panel's part of the caption was 94% correct on a 1,000-sample audit; most errors were missing parts [L].
- In 13% of cases a panel simply shares the full caption [L].
- Regex rules break across journal styles: eLife "(A)", Nature "a, b–e", Cell "(A–C)", groupings like "A, G", and letters repeated in shared text [M].

**Recommendation:**
1. Have an LLM return JSON that splits the caption into a title, a shared preamble (n, statistics, error bars, scale bars) and the exact text for each panel.
2. Check that each panel's text appears in the caption exactly as written.
3. Cross-check the caption's letters against the letters OCR finds in the image and against the figure references in the body text (e.g. "Fig. 3D").
4. If they disagree, teach the whole figure, with the model pointing at regions.

## 4. How well multimodal LLMs understand figures [L]

**Benchmarks:**
- **LAB-Bench FigQA:** humans 0.77; Claude 3.5 Sonnet 0.46; GPT-4o 0.29. Late-2026 frontier models are reported at about 0.78–0.89 [U].
- **FigQA2 (2026):** best model about 0.66 given the image, 0.64 given the PDF. Finding the right panel is a bottleneck, and ReTeach Paper avoids it by giving the model the panel directly.
- **CharXiv:** humans 80.5; 2026 frontier models about 80–84 [U].
- **ChartQAPro:** Claude 3.5 scores 55.8 here, against 90.5 on ChartQA.
- **ChartMuseum:** humans 93, best model 63.
- **MicroVQA (microscopy):** about 51–53, roughly equal to human experts at 50. Half of the model's errors are perception errors.
- **SPIQA:** the caption adds about 2 points, the full text up to 8, chain-of-thought 2–7.
- **MMSci:** factual precision of generated captions rises from 13 to 24 when the full article is given.
- **CrossPanel (Nov 2026):**
  - 8.4–56.6% of answers marked *correct* contain factual errors.
  - Verified hints about objects and conditions added 22.8 points; image tiles alone barely helped.
- **Mismatches between figure and text:** models mention the mismatch 60.6% of the time but diagnose it only 3.3%.
- No public benchmark covers blots, gels or ephys traces.

**How models fail:**
- small text after downsampling
- matching legend entries to data series (28–34% of chart errors)
- reading exact values (6–28%)
- log scales and counting
- significance stars and error bars
- attaching a result to the wrong panel or condition
- answering from prior knowledge instead of the image
- making things up when the image is missing

**Image size limits:**

| Model | Limit |
|---|---|
| Claude | long edge up to 2,576 px, about 4.8k tokens |
| GPT-5.x | up to 6,000 px in "original" mode |
| Gemini 3 | up to 2,240 tokens |

A 12-panel figure sent whole leaves each panel at about 400–600 px, so crop.

**Practice:**
1. Send the 300-dpi crop plus a thumbnail of the whole figure with the panel outlined.
2. Add the panel's part of the caption, the shared preamble, the body sentences that cite the panel, Methods, and the reading guide for that figure type.
3. Add the text OCR finds in the crop (axes, ticks, legend) [U: not tested in published work].
4. Use structured output: panel, variable/axis, units, conditions and colours, n, test, direction, caveats.
5. Take numbers only from the text, tables or source data. Mark values read off the image with ≈.
6. Have a verifier check which condition belongs to which panel.

## 5. Grounding and verification [L]

**Tools and evidence:**
- **Anthropic Citations** returns `cited_text` with character offsets for text documents. Feed it plain text built from the JATS, with sentence IDs.
- **Fact-checking models:** MiniCheck-7B about 77 balanced accuracy, HHEM-2.1 about 72. AttributionBench judges reach only about 80, so checkers should flag, not decide.
- **SciFact-Open:** systems lose more than 15 F1 compared with the closed setting.
- **Over-generalising:** LLM summaries of science over-generalise about 5× more than humans do. Prompts asking the model to "be accurate" made it worse. Claude did best, and temperature 0 helped.

**Design:**
1. Build an index of spans: sentences, parts of captions, table cells, source-data cells and references.
2. The generator cites span IDs and quotes word for word.
3. Normalise quotes, then require an exact match or rapidfuzz ≥95; otherwise reject and regenerate.
4. Split paraphrases into single claims and check each one against the cited span ±1 sentence.
5. Run judges for:
   - scope: species, model system, in vitro vs in vivo, sex (e.g. Vstm2b effects differ by sex)
   - hedging and tense
   - direction of effect
   - numbers
6. Label anything inferred only from the image as "interpretation".
7. Calibrate on about 200 labelled statements per release, and track how many unsupported statements get through.

## 6. Citations

### 6.1 Finding DOIs for references [M]

- **From JATS:** 45/47, 33/44, 54/55 and 78/78 references already carry DOIs.
- **Crossref test:** 120 reference strings with identifiers stripped. 115/120 = 95.8% right on the first result; at score ≥80, 92% are accepted at 96.4% precision.
- **The 5 misses were all another version of the same work:**
  - a bioRxiv preprint instead of the journal article
  - a Research Square preprint, twice (one of these reference answers is a self-citation to GitHub/Zenodo)
  - a ResearchHub mirror instead of AlphaFold 3
  - an eLife figure DOI (`.021`) instead of the article
- **Fix:** group versions of the same work (Crossref `relation`, OpenAlex merging, stripping suffixes) and prefer the published version.
- **Alternatives [L]:** OpenAlex `referenced_works`, Europe PMC `/references`, Semantic Scholar (contexts, intents, isInfluential, at 1 request/s), GROBID consolidation.

### 6.2 Why a paper is cited [L]

**Datasets:** SciCite (3 classes, 11k), ACL-ARC (6 classes), MultiCite (12.6k, multi-sentence, multi-label).

**Macro-F1:**

| System | SciCite | ACL-ARC |
|---|---|---|
| Qwen2.5-14B few-shot | 80.4 | 65.6 |
| Qwen2.5-14B fine-tuned | 86.8 | 68.5 |
| CiteFusion | 89.6 | 76.2 |

- **scite.ai:** about 93% of citations come out as "mentioning", and an independent study found its supporting/contrasting labels weak.

**Approach:**
- Classify each citation with the LLM, using the paragraph and section type: a citation in Methods means a borrowed method; Results plus "consistent with" means a result being built on.
- Rank by role × number of mentions × position in the argument map.
- Fetch the top 5–10 cited papers. Use the abstract when no full text is available, and say so.

**Miscitation:**
- About 25% of biomedical citations have quotation errors (about 12% major), with no improvement over time.
- Experts agree on these labels only weakly (κ 0.31), so keep the check advisory.

## 7. Source data [M + L]

- **Nature journals:** one xlsx with a sheet per panel, plus uncropped blots.
  - PMC13728146 has 115 sheets ("Fig. 1E", "Fig. 2B"…), 14.7 MB.
  - PMC12775124 had none in its PMC copy, so availability varies by article [M].
  - Found via JATS `<supplementary-material>`, PMC Cloud and Europe PMC `/supplementaryFiles`.
- **eLife:** "Figure N—source data N" files nested in `<fig>` [L]. Our test paper had none [M].
- **EMBO:** SourceData in BioStudies, plus SmartFigures and the Hugging Face dataset [L].
- **Cell Press:** STAR Methods, with data in Mendeley Data or GEO [L].
- **PLOS:** a data statement, with data in S-files [L].
- **Science, J Neurosci, bioRxiv:** no standard for per-figure data.

**Use:** exact n and values, checking the model's reading of the image, and flagging inconsistencies. Map sheet names to panels with a regex. We haven't measured how common source data is; our guess is a minority of papers, mostly Nature, eLife and EMBO [E].

## 8. Text-to-speech [L]

Needs: word or character timestamps to sync the callouts, and a pronunciation dictionary for gene and protein names.

| Option | Price per million characters | Timing | Pronunciation and other notes |
|---|---|---|---|
| ElevenLabs | about $50–100 | Character timestamps and forced alignment | Dictionaries; most natural voice |
| Azure Neural | about $15 (HD about $30) [U] | WordBoundary events | Full SSML, IPA and lexicons; 140+ languages |
| Amazon Polly | Neural $16, Generative $30 | Speech marks | SSML and lexicons |
| Google Chirp 3 HD | about $30 | Marks likely unsupported [U] | |
| OpenAI gpt-4o-mini-tts | about $0.015/min (priced by time) | None (needs alignment) | |
| Cartesia | | [U] | |
| Kokoro-82M (open, Apache-2.0) | about $0 on CPU | Add WhisperX or MFA alignment | |

- Avoid F5-TTS and XTTS-v2, whose weights are non-commercial.
- **Per paper:** a script of 50–70k characters costs about $3–7 with ElevenLabs, about $1 with Azure or Polly, and under $0.05 with Kokoro. Cache by paper × profile × language.
- **First version:** Azure or Polly with marks and a lexicon; ElevenLabs as premium; Kokoro for a free tier.

## 9. Recommended architecture for the first version

1. **Find the paper and check rights:**
   - OpenAlex (with a key) and Unpaywall, then PMCID, then the PMC Cloud JSON.
   - Then bioRxiv JATS, then CORE or a repository, then the user's own copy via the extension or upload, then an email to the author.
   - Output: tier A, B, C or D.
2. **Document builder:**
   - JATS path: lxml gives sections, sentence IDs, cross-references, references with DOIs, captions, supplements and the licence.
   - PDF path: GROBID for references, callouts and sections; PyMuPDF or Docling for text and figure regions; a VLM checks each figure–caption pair.
   - Figures are rendered from the PDF at 300 dpi, which also handles vector figures.
3. **Panel splitter:** PaddleOCR reads the panel letters; VLM or DETR boxes propose panels; the caption parser supplies the expected letters; JATS cross-references act as a check. If confidence is low, fall back to teaching the whole figure with the model pointing at regions.
4. **Argument map:** one Opus 5.5 call, with the full text in a cached prefix.
5. **Deep read of each panel,** with the inputs listed in §4. Sonnet 5.5 by default; hard panels (microscopy, blots with many conditions) go to Opus.
6. **Citation pass:** Haiku 5.5 classifies citation roles, then references are resolved and fetched, then the advisory citation check runs.
7. **Reviewer and verifier,** as in §5. Produces the coverage map.
   - Steps 1–7 run once per paper, through the Batch API with prompt caching.
8. **Teaching pass:** one per reader profile, Sonnet 5.5.
9. **TTS** with timing marks, synced to the callouts.

**Storage:** the paper's JSON, our analysis, quotes with span IDs, and the licence. Figure crops are stored only for tier A. For tiers B and C, figures are rendered in the user's browser.

**Cost** (about 60 panels, 25k text tokens; list prices per million tokens: Opus 5.5 $4/$20, Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50):

| Step | Cost (list) |
|---|---|
| Caption parsing | $0.15 |
| Argument map | $0.25 |
| Panel reads | $1.2–1.8 |
| Citations | $0.15 |
| Reviewer | $0.30 |
| Verifier | $0.3–0.6 |
| **Once per paper** | **about $2.3–3.3 list, about $1.2–1.7 with Batch** |
| Teaching pass per profile | $0.15–0.30 |
| Narration | $0.05 / about $1 / $3–6 |

Compute for GROBID, OCR and rendering is negligible.

## 10. Highest-risk unknowns

1. **Display rights for the journals our users read:**
   - 30–34% JATS + CC-BY overall.
   - 0–7% JATS for Neuron, Cell, Current Biology, Cell Systems and J Neurosci.
   - Neuro users are the worst served.
   - Needs a legal opinion on overlays for NC, ND and unlicensed papers, plus an early extension or upload path.
2. **Splitting figures into panels:**
   - Our baseline got 4 of 20 right.
   - The literature reports about 0.87 mAP on familiar figure types and 0.3–0.4 on unfamiliar ones.
   - Label about 50 figures and measure the combined approach first.
3. **Reading hard panel types** (blots, microscopy, ephys, many conditions):
   - No public benchmark exists.
   - Microscopy scores about 50%.
   - CrossPanel shows answers attached to the wrong condition.
   - Build a set of 50–100 panels with readings written by PIs. This doubles as the gold standard.
4. **Tuning the verifier:**
   - Fact-checkers score only about 72–80, and models over-generalise.
   - Too strict and coverage collapses; too lax and wrong claims get through.
5. **Tier C (PDF only):**
   - Every parser broke captions.
   - Vector figures need rendering.
   - Cell Press and Elsevier layouts are untested.
6. **Fragile access routes:**
   - 403s on PDF endpoints.
   - OpenAlex keys and budgets.
   - PMC retiring services.
   - Needs adapters and monitoring.
7. **Credibility of the citation check:** experts agree only weakly (κ about 0.3), so it stays advisory.
8. **Source data:** how common it is and how its sheets are laid out are unknown.

## 11. Files and caveats

**Scripts** (all in `research/pipeline/scripts/`):

| Script | Purpose |
|---|---|
| `oa_sample.py` | OA sample of 800 DOIs |
| `oa_fix_pmcid.py` | Re-match on PMCID |
| `oa_analyze.py` | Writes `raw/oa_analysis.md` |
| `biorxiv_licences.py` | bioRxiv licence mix |
| `fetch_test_papers.py` | Downloads the 4 test papers |
| `jats_inspect.py` | What JATS gives |
| `parse_pymupdf.py` | PyMuPDF4LLM run |
| `parse_docling.py` | Docling run |
| `eval_parsers.py` | Parser scoring |
| `panel_xycut.py` | XY-cut baseline |
| `ref_resolve_crossref.py` | Reference-to-DOI test |

- Marker was run from the command line: `marker_single <pdf> --output_dir raw/parsed/marker --disable_multiprocessing`.
- The scripts run with Python 3.14 using `-E -P`, because `-I` hides the user site-packages where `requests` is installed.
- Docling and Marker ran in temporary Python 3.11 virtual environments, which need recreating to rerun the tests.

**Raw data** in `raw/`: `oa_*`, `papers/<PMCID>/`, `parsed/<tool>/`, `xycut/` overlays, `resolution_demo/`, `ref_resolve_crossref.json`, `biorxiv_licences.json`.

**Caveats:**
- GROBID and MinerU were not run.
- The parser tests cover only 4 born-digital CC-BY PDFs (Marker on 1).
- Journal rates are based on n = 15 each.
- "JATS" means the Europe PMC open-access subset.
- Prices are late-2026 list prices.
