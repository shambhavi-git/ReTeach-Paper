# ReTeach Paper: product concept

Living document. Last updated 2026-12-01.

## The one-line idea
The tool reads a scientific paper as a senior researcher would, then teaches it to you step by step, figures included. You understand the whole paper without reading all 40 pages. This is not a summary and not a chat with a PDF.

## Principles
1. **Full coverage, not compression.** Every main claim and figure panel is covered, and the tool shows that coverage.
2. **The paper is an argument.** We rebuild it as question → experiment → evidence → conclusion, in the order a reader needs.
3. **Simpler, not longer.** Plain language at about the same length as the original. We rewrite sentences; we don't add to them.
4. **Everything is traceable.** Each statement links to its source in the paper. Facts we can't trace are not shown.
5. **Paper first, never assume.** Every answer comes from the paper itself, and from the papers it cites where we have them. If the paper doesn't say something, we tell the user plainly. We never fill the gap with guesses.
   - **Web answers are opt-in.** When the paper can't answer, we ask: *"The paper doesn't cover this. Do you want me to look it up on the web?"* We search only after the user says yes.
   - **Web answers are labelled.** They are kept visually separate from paper content, cite their sources, and prefer peer-reviewed papers, then preprints, then reputable reference sites.
   - We never silently blend web knowledge into what the paper says.
6. **Understand once, teach many ways.** The expensive analysis of a paper is done once and cached. Personalisation is a cheap layer on top.

## The user experience

### 1. Get the paper
- Paste a DOI or link, upload a PDF, or click the browser extension on a publisher's page.
- Full text is found through legal channels: the publisher's open-access version, PubMed Central or Europe PMC, preprint servers (arXiv, bioRxiv, medRxiv), Unpaywall, CORE, university repositories, and authors' own uploads. Paywalled papers work through the user's institutional access via the browser extension.
- If no full text is available, the tool says so and offers a one-click email requesting the paper from the corresponding author.
- We do not build on shadow libraries such as Sci-Hub.

### 2. Triage
The question, why it matters, the approach, the key finding, how strong the evidence is, and how relevant the paper is to the user's own topic.

### 3. What you need to know first
Only the concepts this paper assumes and this reader doesn't already know, based on their profile.

### 4. The walkthrough: one step per experiment or claim
- The question at this point, and why it follows from the previous step.
- What they did, as the method in plain words.
- **The figure, taught.** The original panel is shown with annotations on top: full names for abbreviations, numbered "where to look" callouts, and the matching part of the caption beside it.
- **Background from the cited work.** When a step depends on a cited paper, we explain what that paper showed and why it matters here (see "Following citations" below).
- What it shows and what it doesn't: controls, n, statistics, caveats.
- A one-sentence takeaway that leads into the next step.

### 5. Coverage map
For example: "18/18 panels covered. Supp. Fig. 4 included because Fig. 3 depends on it."

### 6. Expert assessment
What's solid, what's only suggestive, what's overclaimed, and what's missing.

### 7. "I didn't get this"
The user points at a word, sentence, panel or step. The tool re-explains it a different way (simpler words, an analogy, or a visual) without making it longer. Free-form questions are also available, but they are a fallback, not the main way to use the tool.

### 8. Narration
One-way narration, not a conversation. There are two modes:
- **Watch:** narration plays while the matching callouts on the figure highlight in sync, like a lecturer with a pointer.
- **Listen only:** a script written for the ear, where figures are described in words ("the knockout bar drops to about a third of control"). Meant for commuting.

### 9. Evidence cards and citations
Every claim comes with its exact quote, page number, and a ready-to-use citation. Exports to Zotero and BibTeX.

### 10. Library and revision
- Each user has a library of papers they've read. We store the metadata (DOI, title, authors), their walkthrough, and their notes. We don't store the PDF.
- **Revise:** a 2-minute recap of the important parts, the user's own highlights, and optional quick recall prompts at spaced intervals.

### 11. Comparing papers (later)
A matrix that compares methods, models, sample sizes and findings across papers in the library. This is for writing review papers.

## Following citations
A paper cites 50 to 150 others, and following all of them is slow and mostly noise. We follow only the **load-bearing** ones:
- Each citation is classified by its role: background, method borrowed, result being built on, or result being contradicted.
- We fetch and read the relevant part of the cited papers that the argument actually depends on. We go one level deep only.
- We explain why that citation matters at this step of the argument.
- **Citation check:** we flag places where the paper describes a cited result differently from what the cited paper says. This is common, and a reviewer would want to know.
- If a cited paper isn't openly available, we work from its abstract and say so.

## Reading profile (personalisation)
Set once and editable at any time. It shapes how the tool teaches, not what the tool understands.
- **Background:** field, career stage, techniques already known.
- **Language level:** from expert to plain language.
- **Style:** analogies to real-life situations, visual-first, or straight facts.
- **Accessibility:**
  - Dyslexia-friendly mode: readable font, spacing, short sentences, and narration on by default.
  - Larger text.
  - Read-along highlighting.
- **Language:** explanations in the user's first language, with technical terms kept in English. This matters for the many researchers who don't speak English natively.

## How it works
1. **Ingest:** find the full text, then parse sections, figures, panels, captions, references and supplementary material.
2. **Argument map:** the central claim and sub-claims, and which panels support which claim.
3. **Deep read of each panel:** combine the high-resolution panel image, the caption, the results text that cites it, the methods, and any source data. Apply the reading guide for that figure type.
4. **Citation pass:** classify each citation's role, then read the load-bearing citations.
5. **Reviewer and verifier pass:** critique the science, then check every explanation against the source and drop anything we can't trace.
6. **Teaching pass:** turn the cached analysis into the walkthrough and narration script for each reader profile.

Steps 1 to 5 run once per paper. Step 6 runs for each user.

### Reading guides for figure types (the moat)
A curated library, written by domain experts, covering how to read each figure type: Western blot, volcano plot, Kaplan–Meier curve, flow-cytometry gating, dose–response curve, UMAP or t-SNE, heatmap, microscopy, and pathway schematics. Each guide says what to compare, which controls are needed, and the common pitfalls.

## Build order
1. **The gold-standard walkthrough.** Make one walkthrough by hand for a paper the founder knows well, to fix the format and quality bar.
2. **The core pipeline:** ingest, argument map, panel deep reads, verifier, and walkthrough, tested on about 20 papers from real users.
3. Reading profile and "I didn't get this".
4. Narration.
5. Library and revision.
6. Following citations.
7. Browser extension.
8. Comparing papers.

If step 2 isn't excellent, nothing after it matters.

## Decided
- **First domain: biology.** Specifically neurobiology, biotech (molecular and cell biology, CRISPR, protein engineering, cell therapy) and bioinformatics (genomics, single-cell, computational). The founder came from biology, and their friends work in these areas.
- **The gold standard is built from research, not from a founder-supplied paper.** We study a large set of real papers ourselves; see [../research/](../research/).

## Open questions
- First users: PhD students and postdocs, or industry researchers.
- Side project, free tool, or business.
