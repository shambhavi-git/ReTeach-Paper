# ReTeach Paper: research synthesis

Written 2026-12-02. This combines all eight research streams into one set of decisions. The detailed reports it rests on:

| Stream | File |
|---|---|
| Neurobiology corpus | [neurobiology/REPORT.md](neurobiology/REPORT.md) |
| Bioinformatics corpus | [bioinformatics/REPORT.md](bioinformatics/REPORT.md) |
| Biotech corpus | [biotech/](biotech/): data, `figure_examples.md`, [SUPPLEMENT_AVAILABILITY.md](biotech/SUPPLEMENT_AVAILABILITY.md) |
| Figure taxonomy and 25 reading guides | [figure-guides/README.md](figure-guides/README.md) |
| Pipeline feasibility | [pipeline/REPORT.md](pipeline/REPORT.md) |
| Competitors (33 tools) and gaps | [market/COMPETITORS.md](market/COMPETITORS.md), [market/GAPS.md](market/GAPS.md) |
| Students, PhD students and postdocs | [market/PAIN_POINTS.md](market/PAIN_POINTS.md) |
| Senior researchers | [market/SENIOR_RESEARCHERS.md](market/SENIOR_RESEARCHERS.md) |

**Evidence base:** about 1,160 biology papers measured (409 neuro, 510 biotech, 243 bioinformatics), and 41 read figure by figure. Figure types were ranked across 6,517 captions, and access was tested on 800 DOIs.

## 1. Bottom line

1. **The core gap is real and nobody fills it.** Of 33 tools checked, none:
   - teaches each figure panel with its context assembled;
   - promises coverage of the whole paper, including supplements;
   - links statements about figures back to their source.

   The closest competitor is a frontier chatbot prompted well, and that has no coverage guarantee, no figure citations, no supplements and no retraction checks.
2. **The job is bigger than we assumed.** A typical paper has 31–42 main panels, with roughly as many again in the supplements, and mixes about 8 figure types. "Every panel" means 40–80 teaching units per paper, not 7.
3. **Captions leave out what readers need, so the tool has to supply it.**
   - Only a third of captions state n, the error measure and the statistical test together.
   - What n counts (cells, animals, sessions) changes from panel to panel.
   - 86% of neuroscience figures use an abbreviation the paper never defines.

   Filling these gaps *is* the product.
4. **Some critical information exists only in the image:** broken axes, colour legends that flip between panels, heatmap row order, and the animals' sex printed inside the picture. The tool has to look at each panel image closely. The caption is not enough.
5. **Access, not technology, is the biggest constraint.**
   - About 78% of papers have a legal free copy.
   - Only about 30% can have their figures redisplayed freely.
   - Top neuroscience journals are 0–14% open in machine-readable form.
   - Supplements are fetchable for about 2% of papers through the open API.

   So the **browser extension, using the reader's own institutional access, is core infrastructure**, not a later add-on.
6. **Trust decides whether anyone uses it.**
   - 64% of researchers worry about AI making things up.
   - Only 22% of researchers trust AI tools.
   - AI summaries over-generalise about 5× more often than human ones.

   Our "paper first, never assume" rule, statements linked to their source, and honest "we couldn't see this" messages are the strongest selling points we have.
7. **It's affordable.** Analysing a paper costs about $1.2–1.7, done once and shared by every reader, plus about $0.15–0.30 for each personalised version.

## 2. What the research changed in the plan

| Before | After the research |
|---|---|
| One walkthrough step per figure | One step per **claim**, grouping the panels that make the same point. About 15–25 steps for a typical paper, covering 40–80 panels |
| Supplements handled later | **Supplements are part of the core.** "Cited but unavailable" is the normal case and must be shown, never hidden |
| Read numbers off plots | **Never.** Numbers come from text, tables or source data only. Values read off an image are marked ≈ and called interpretation |
| Read the caption, then the image | **Read the image as the primary source.** A vision pass extracts axis ranges and breaks, legends, scale bars and text inside the image, then checks them against the caption |
| One reading guide per figure | **Reading guides per panel type, combined.** A typical figure has 3 types, for example optogenetics + patch clamp + behaviour |
| Statistics in the critique | **What n counts and an "n and spread" line on every quantitative panel.** Pseudoreplication is flagged |
| Assume the paper text is complete | **Detect missing narrative.** For about a third of open Nature and Science papers, the free version has no Results section. Say so, and switch to a walkthrough driven by the captions |
| Glossary as a nice extra | **Explain every abbreviation in every caption.** Include the ones authors never define (SEM, ANOVA, CA1), plus virus and mouse-line names |
| One template | **Templates by paper type:** experimental papers, tool papers, benchmark papers, and series of repeated figures taught once and then compared in a table |

## 3. USPs ranked by evidence

The founder has committed to building every item below. The evidence decides **what leads, and how each feature is shaped**, not whether it gets built.

### Lead with these (strongest evidence, nobody else does them)
1. **Panel-level figure teaching with context assembled.** Each panel gets its part of the caption, the sentences that cite it, the methods behind it and the reading guide for its type. Gap #1, supported by every corpus.
2. **Coverage guarantee including supplements.** Gap #2. Honest "cited but unavailable" states make it more credible, not less.
3. **Traceable, paper-first answers.** Every statement links to its source, numbers are marked exact or ≈, and web answers are only given when the user opts in. The trust evidence makes this the headline.
4. **Protocol reconstruction** through "as described previously" chains.
   - 90–96% of biology papers use these shortcuts.
   - A major cancer reproducibility project couldn't design protocols for any of 193 experiments from the papers alone.
   - No competitor does this.
   - We must be honest when a chain ends behind a paywall, or when the cited method differs from what this paper actually did.

### Build into the core walkthrough (evidence supports them most as part of every step)
5. **A reviewer's eye.** Critique taught inside each panel: what n counts, missing controls, scope ("in mice, n = 12, in vitro"). Not a separate report, and flags rather than verdicts. Automated verdicts agree with experts only weakly (κ 0.22–0.51).
6. **Experimental design diagram.** A timeline at the start of each step. The design schematic is in 80% of papers and should be taught before any data panel.
7. **Claims keep their scope.** Species, model system, n and conditions travel with every claim. This targets the main failure of AI summaries.
8. **"What this panel doesn't show."** The editing window not plotted, the gating chain not shown, the uncropped blot, the numbers at risk under a survival curve.

### Small but always present
9. **What happened after publication.** A compact badge: retracted, corrected, PubPeer discussion, preprint differs from the published version. It's cheap, and no reading tool integrates it. In one study, ChatGPT mentioned the retraction in 0 of 6,510 reports on retracted papers.

### Reasons to come back (committed; evidence is thin because people rarely write about these online, so we test them with real users)
10. **Journal-club mode,** built as a talking script that goes figure by figure, plus the likely questions. Generic slides are already available elsewhere.
11. **Remembers what you know.** A model of the techniques the reader has learned, which also makes "learning to read papers" fade as the reader improves.
12. **Ramping up in a new field.** Moderately supported. The space is crowded, so build it on our walkthrough, not as another reading-list tool.

### Audiences
13. **Undergraduates:** learning to read papers, and "you're not behind" framing (what's genuinely hard here, what experts skim, which 2–3 panels carry the conclusion).
14. **Senior researchers:** expert mode, the same analysis shown dense and concerns-first.
    - Experts mark which fields they know well.
    - "Outside my field" mode teaches only the unfamiliar method.
    - An integrity panel shows flags, never accusations.
    - Claim-to-citation checks.
    - **Never** accept unpublished manuscripts or grant applications, and never write reviews. NIH, NSF and most journals forbid it.

### Access
15. **AI built in, with no credits and no meter.** Pricing and credits are the most common complaint about competitors.
16. **Explanations in the reader's first language.** Researchers from low-English-proficiency countries spend about 91% more time reading.
17. **Accessibility as a by-product.** Each panel's teaching text doubles as alt text. Fewer than 3.2% of scholarly PDFs are accessible, and only 8 of 4,268 biotech figures had alt text.

## 4. Pipeline decisions (from the feasibility study and corpora)

- **Finding papers:**
  - Sources in order: OpenAlex/Unpaywall → PMC Cloud → NCBI OAI-PMH fallback (this recovered 491 papers) → bioRxiv API → the reader's own copy via the browser extension or upload → an email to the author.
  - Queue and retry requests, because sources rate-limit.
  - Record the licence for every paper.
- **Rights tiers:**
  - **A** (JATS XML + CC-BY/CC0): show figure crops and overlays.
  - **B and C** (restricted licence, or PDF only): store only our analysis and quotes, and draw the figures in the reader's browser from their own copy.
  - **D** (abstract only): say so.
- **Document structure:** JATS first. PDF fallback using GROBID and PyMuPDF/Docling. Captions break in every PDF parser, so check each figure–caption pair with a vision model.
- **Figure pixels:** always render from the PDF at 300 dpi. PMC images (650–800 px) are too small to read tick labels.
- **Splitting figures into panels:** the weakest step (a simple baseline got 4 of 20 right). The approach:
  - Read the panel letters with OCR and propose panel boxes.
  - Cross-check against three sources: the caption's letter set, sub-panel labels (A1/Ai/A′ appear in 42% of neuro figures) and the figure references in the text.
  - When confidence is low, teach the whole figure and point at regions.
- **Models:** Opus for the argument map, the reviewer pass and hard panels; Sonnet for most panel reads; Haiku for classifying citation roles.
- **Verification:**
  - Each statement cites a span ID.
  - Quotes must match the source exactly, or almost exactly (≥95%).
  - Paraphrases are checked with an entailment model.
  - Separate judges check scope, numbers and direction.
  - Anything that can't be traced is dropped.
  - Entailment checkers only reach 72–80% accuracy, so they flag rather than decide, and we calibrate on labelled statements.
- **Narration:** Azure or Polly with timing marks and a pronunciation dictionary for gene and protein names; Kokoro as a free option.

## 5. Stage plan with quality gates

Every stage passes its gate before the next one starts. The gates are concrete enough to measure.

| Stage | What gets built | Pass criteria |
|---|---|---|
| **0. Gold standard** | A hand-made walkthrough of **PMC10689238** (Nat Neurosci, brainstem vocalisation, difficulty 3/5). A second one on **PMC7754708** (difficulty 5/5) as a stress test. Lock the walkthrough format | Every main panel and every supplement panel the claims depend on is covered. Every statement is traceable. A biology-trained reader can explain the key figures afterwards. The founder signs off the format |
| **1a-i. Caption parsing** | Splitting captions into per-panel fragments | ≥90% correct. **Met: 90.5% over 8,702 figures** |
| **1a-ii. Ingest** | Finding papers, rights tiers, JATS parsing into the Paper model | No parse failures. **Met: 1,210 papers, 0 failures, 61.2% tier A** |
| **1a-iii. Panel location** | Locating each lettered panel in the figure image | ≥90% correct **when confident**, refusal rate reported honestly. **MET: 100% on the 27 of 40 it accepts (67.5%), 32.5% refusal, zero confidently wrong.** Geometry alone peaked at 12.5%; reading the panel letters reached 67.5% accepted. See [panel-testset/FINDINGS.md](panel-testset/FINDINGS.md) |
| **1b. Panel understanding** | Panel reads with assembled context, the vision pass, the "what n counts" line, abbreviation expansion | On **50–100 panels with readings written by PIs** (blots, microscopy, ephys, many conditions): the condition is correctly tied to the panel ≥95%; no numbers made up; the abbreviation explainer covers ≥95% of caption terms |
| **1c. Walkthrough, coverage and verification** | Argument map, claim-level steps, coverage map, verifier | On **20 papers across the 3 fields**: 100% of main panels accounted for; supplements handled honestly; under 1% of shipped statements untraceable on a labelled audit; walkthroughs match the stage 0 quality bar |
| **2. Personalisation** | Reading profile, "I didn't get this", learning to read papers, expert mode, "outside my field", first language | Re-explanations rated clearer *and* no longer than the original; experts rate expert mode worth their time |
| **3. Reviewer's eye and after publication** | Critique inside panels, integrity flags, retraction/PubPeer/version badge | Catches the known problems in a seeded test set; zero accusatory wording |
| **4. Protocol reconstruction and design diagrams** | Following "as described previously" chains, design timelines | Rebuilt protocols checked against the originals; paywalled links and differences between papers flagged every time |
| **5. Reasons to come back** | Journal-club mode, remembers what you know, ramping up in a new field, library and revision | Real users come back without being prompted |
| **6. Narration and access** | Watch and listen modes, dyslexia support, alt text | Tested with the people who need it |
| **7. Expert and lab features** | Keeping up, supervision, review-prep pack built only from published papers | Senior researchers rate it worth their time; compliant with funder and journal rules |
| **8. Writing and comparing** | Evidence cards → literature-review paragraphs, comparison matrix, browser extension at full scope | Every citation checked correct |

The **browser extension** is fully built in stage 8, but a minimal version (letting the reader supply their own copy) is needed from **stage 1a**. Without it, neuroscience flagship journals are unreachable.

## 6. Things only people can provide (and when)

| Need | Who | When |
|---|---|---|
| Review of the 25 figure guides, especially electrophysiology, structure and CRISPR screens | The founder's friends in neuro and biotech, about 10 min per guide | Before stage 1b |
| PI-written readings for 50–100 hard panels (the in-house benchmark) | 2–3 experienced researchers | Stage 1b |
| Legal view on showing figure overlays for NC, ND and unlicensed papers | A lawyer | Before any public launch |
| Reality checks on journal club and on trusting rebuilt protocols | 5–8 short user interviews | Stage 0, then stage 5 |
| Reddit and forum sentiment (automated fetching was blocked) | A browse by hand | Any time |

## 7. Main risks

1. **Splitting figures into panels** at the needed accuracy. Mitigation: measure on 50 labelled figures first, and fall back to whole-figure pointing.
2. **Reading hard panel types** (microscopy ≈50% model accuracy, conditions tied to the wrong panel). Mitigation: the in-house PI benchmark, routing hard panels to Opus, and showing uncertainty.
3. **Display rights and access** for top journals. Mitigation: the extension and reader-copy rendering from stage 1a, plus legal advice.
4. **Calibrating the verifier:** too strict and coverage collapses; too loose and things leak through. Mitigation: a labelled audit set and tracked metrics for each release.
5. **A frontier lab ships a "paper tutor" mode.** Mitigation: our depth on the things they lack: coverage, supplements, figure citations, reading guides, post-publication status and protocol chains.
