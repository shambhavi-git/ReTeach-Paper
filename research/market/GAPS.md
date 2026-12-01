# Gaps: what nobody does, or nobody does well

Compiled 2026-12-01 from [COMPETITORS.md](COMPETITORS.md). Section numbers such as §2 or §4.2 point to sections of that file. Pain-side evidence is in [SENIOR_RESEARCHERS.md](SENIOR_RESEARCHERS.md).

**How the gaps are ranked.** Three things decide each gap's position:
1. **Gap strength:** how completely the market misses it.
2. **Evidence that it matters:** benchmarks, accuracy studies and user pain.
3. **Durability:** how hard it is for a frontier assistant to copy with a prompt.

**Wording.** "Nobody" means none of the 33 tools and products profiled. Absence of evidence is weaker than evidence of absence; where we only searched lightly, the gap says so.

---

## Ranked gaps

### 1. Panel-level figure teaching, with each panel's context assembled (nobody)

**What exists.** Figure handling falls into four groups:
- **Text only:** Mendeley ("not tables, images, supplementary materials"), Semantic Reader, scite, ResearchPod, PaperRounds and, according to an independent test, NotebookLM in practice.
- **Shown but not explained:** Consensus, Scholarcy.
- **Whole figure explained:** SciSummary (every figure, automatically) and Explainpaper Pro.
- **Region the user crops:** Moonlight, SciSpace, Beaver, ARIA.

**What doesn't.** No tool:
- splits a compound figure into panels by itself;
- matches each panel to its caption fragment, the paragraphs that cite it and the methods behind it;
- reads it with a guide for its figure type (blot, UMAP, raster, survival curve).

**Evidence it matters.**
- Biology figure Q&A is the weakest skill measured: LAB-Bench FigQA 0.46 (Claude 3.5 Sonnet) and 0.29 (GPT-4o), against 0.77 for humans.
- Multi-panel images confuse models: MultipanelVQA, GPT-4o 78 against 99 for humans.
- Figure descriptions are unfaithful (MMSci FActScore 13–24) but improve as more paper context is added.
- MicroVQA: half of model errors are *perception* errors.
- The vendors' own docs list colour- or line-style-coded graphs, small text and counting as weaknesses. Biology figures are full of all three.
- Claude caps a PDF page image at about 1,568 visual tokens, so a 6-panel figure gets a fraction of that per panel.

**Durability: high.** It needs a pipeline: segmentation, crops at native resolution, caption parsing, and links from paragraphs and methods to each panel. A chat prompt can't reproduce that.
- **Watch:** panel detection research (FigEx2), and frontier models reaching human-level chart reading (Gemini 3 Pro on CharXiv). The raw-perception edge will shrink. The context-assembly edge will not.

### 2. A coverage guarantee, including supplements (nobody)

**What exists.**
- No product makes or displays any completeness promise.
- Tools admit gaps instead: SciSummary "may miss some elements", and Elicit "occasionally fails to extract… some tables".
- The supplements situation:
  - No tool reads supplements automatically.
  - Mendeley explicitly excludes them.
  - SciSummary needs a manual upload.
  - claude.ai stops looking at visuals above 100 pages, which a paper plus its supplement can exceed.

**Evidence it matters.**
- Lost in the Middle: accuracy on mid-context items falls *below the no-document baseline* (53.8% against 56.1%).
- MiddleSum and FABLES show systematic omission in long-document summaries.
- LAB-Bench SuppQA: 0.02–0.13 for models without retrieval, against 0.85 for humans. Content in supplements is effectively invisible to unaided models.
- Peters and Chin-Yee: compression drives overgeneralisation (OR 4.85).

**Durability: high, and cheap for us.** A ledger of panels found against panels explained is simple engineering. It is a visible trust signal a chat window structurally can't offer, because a chat window never knows what it skipped.

### 3. Source links for statements *about figures* (nobody; text grounding is commodity)

**What exists.**
- Text grounding is now table stakes: Elicit, Consensus, NotebookLM, Paperguide, Anara, Beaver, ChatPDF, PaperRounds and LeapSpace all have it.
- Figure grounding has no product:
  - Claude's Citations API "can't cite images in PDFs".
  - NotebookLM, in independent testing, "never [cites] the graphs or images".
  - Consensus links a displayed figure back to the full text, but makes no claims about it.

**Evidence it matters.**
- Grounding is the single biggest accuracy lever in the literature:
  - PaperQA2 reaches 85% precision.
  - NotebookLM hallucinates in 13% of outputs, against 40% for ungrounded ChatGPT and Gemini.
- That lever is missing exactly where models are weakest, on figures (gap 1).
- MuSciClaims and SPUR show models draw hallucinated conclusions from figures.

**Durability: medium-high.** We would link each claim to a panel region, plus the caption fragment and citing sentence, and mark values "exact" (from source data) or "approximate" (read off the plot). Nobody does the exact/approximate distinction.

### 4. Post-publication status inside the reading (partial: flags exist, nobody integrates them; PubPeer and preprint-vs-published done by nobody)

**What exists.**
- Retraction flags:
  - scite: references, plus editorial notices and corrections.
  - Zotero: library items, since 2019.
  - PaperRounds: in its digest.
  - LeapSpace: excludes retracted articles.
  - ResearchPal: claimed.
  - Elicit: excludes OpenAlex-retracted papers (claimed).
- PubPeer: only the separate PubPeer browser extension. No reading tool integrates it.
- Supporting/contradicting citations: scite (whose accuracy is disputed: F 0.0–0.58 in Bakker 2023) and Consensus Verify Citations.
- Preprint-vs-published differences: nobody.

**Evidence it matters.**
- Thelwall 2025: 0 of 6,510 ChatGPT reports on retracted or flagged papers mentioned the problem, and it endorsed retracted claims about two-thirds of the time.
- SciSpace and Consensus surfaced retracted papers without warning in library tests.
- General LLMs can't fix this from their weights; it needs live metadata.

**Durability: medium.** The data is public (Crossref, Retraction Watch, PubPeer API, bioRxiv–journal links), so anyone could add it. Nobody has combined it with *teaching*, though: "Fig. 4C is the panel PubPeer commenters question; here's why".

### 5. A step-by-step walkthrough of one paper, one step per experiment or claim (no product; prompt-only in general assistants; one research prototype)

**What exists.**
- **Generic tutoring modes:** ChatGPT Study mode, Claude Learning style, Gemini Guided Learning, NotebookLM learning tools.
  - Study mode is "custom system instructions" and "can be inconsistent across conversations".
  - It is not available in Projects.
  - None of these modes knows a paper's structure.
- **Whole-paper narrative:** alphaXiv Visual Blogs, for CS papers; a review says they are "confident while being slightly wrong".
- **Section summaries:** SciSpace, SciSummary.
- **Prototype:** InsightGUIDE (ICTAI 2025) does "guided critical reading", but there is no product and it does not mention figures.

**Evidence it matters.**
- The only published study of AI-assisted paper reading for students (Sambar 2024) covered title, abstract and introduction, with **no figures** and self-report outcomes.
- Nobody has evaluated teaching a whole biology paper. That is an open niche, and an evaluation opportunity for us.

**Durability: medium on its own.** A determined user can prompt it. Combined with gaps 1–3 it becomes high, because the walkthrough is only as good as the panel context and coverage underneath it.

### 6. Protocol reconstruction through "as described previously" chains (nobody found)

**What exists.**
- Elicit and Paperguide extraction columns take what the paper itself states.
- SciSpace BioMed Agent "interprets protocols" (claimed, no detail).
- Citation-following tools (scite, Consensus snowballing, Litmaps, Connected Papers, Semantic Reader cards) follow citations for *discovery* or *stance*, never to rebuild a method.

**Evidence it matters.**
- LAB-Bench ProtocolQA: 0.48–0.53 for models against 0.79 for humans.
- BioProBench: models are weak at deep protocol reasoning and at generating structured protocols.
- Reproducibility and method reuse rank #7 among senior researchers' pains (SENIOR_RESEARCHERS.md).

**Caveat.** We searched for this less directly than for figure tools. Treat it as "not found", not as "proven absent".

**Durability: high.** It means multi-hop retrieval across legally available full texts, with a different paper at each hop.

### 7. Teaching biology-specific critical appraisal, as opposed to issuing a verdict (weak everywhere)

**What exists.**
- PaperRounds' Evidence Check: clinical design, sample and follow-up.
- Consensus study-type filters and SciScore "rigor" labels, which a reviewer called "the most dubious" signal.
- NotebookLM's "Critique" audio.
- SciSummary explains p-values (claimed).
- None of them covers the things a biology reviewer checks:
  - missing controls (loading controls, isotype, sham);
  - what n counts (cells, animals or experiments);
  - pseudo-replication;
  - representative-image cherry-picking;
  - wrong tests for the design;
  - claims that go beyond the panel.

**Evidence it matters, and a warning.**
- LLM risk-of-bias calls agree only weakly with Cochrane reviewers: κ 0.22–0.51, about 41–51% overall agreement, missing about half of high-risk studies.
- So **verdicts are unsafe**. Showing the evidence and teaching the check is the defensible form.
- Critique of statistics and integrity ranks #3 among senior researchers' pains.

**Durability: medium-high**, through expert-written checklists per figure type (our reading guides).

### 8. Experimental-design diagram (a timeline per experiment) (nobody found)

**What exists.** Not seen in any profiled tool. Slide tools such as Paper2Slides and ChatSlide lay out content but don't model the experimental timeline.

**Evidence.** No benchmark or user study either way. This gap is real but its value is **untested**. It is a cheap visual differentiator if the pipeline already extracts methods per experiment (gap 6).

### 9. A memory of what *this* reader already knows, at the level of techniques (partial)

**What exists.**
- ChatGPT memory (with Study mode).
- NotebookLM quiz and flashcard progress.
- Scholarcy's 7 summary styles.
- Explainpaper's complexity slider.
- Semantic Reader's CiteSee personalises citations, not explanations.

**What doesn't.** Nobody tracks "has learned to read a gating strategy, so stop explaining it".

**Evidence.** Indirect only. Generalist memory is shallow and not organised by technique. Value is plausible but unmeasured.

### 10. Biology-first depth (thin market)

**What exists.**
- Most tools are general or CS-first: alphaXiv, Moonlight, Semantic Reader's skimming (limited to CS), Paper Digest.
- Biomedical ones lean clinical (PaperRounds, Consensus Medical) or agentic (SciSpace BioMed Agent, Edison, Claude Science).

**What doesn't.** No reading or teaching tool is built around bench-biology figure types.

**Evidence.** The benchmark gap is biggest on biology figures (LAB-Bench FigQA) and microscopy (MicroVQA perception errors). We found no published study of models reading Western blots at all.

### 11. Source data and re-plotting (nobody found; lightly searched)

**What exists.** Elicit Scale and Iris.ai *extract* numbers from figures for review tables. Nobody uses the journal's published source data to make values exact, or re-plots a bar chart as individual points to teach.

**Evidence.**
- Models read plotted values only approximately; the vendors' own docs say counting and spatial precision are approximate.
- MMSci's low caption factuality.

---

## Not gaps: features we would only be matching

| Capability | Already done well by | So |
|---|---|---|
| Text-level grounding and citations | Elicit, Consensus, NotebookLM, Paperguide, Anara, PaperRounds | Table stakes. Required, not a selling point. |
| Narration and podcasts | NotebookLM (4 formats plus video), ResearchPod, R Discovery (full-text, multilingual), SciSpace | Only "narrated walkthrough synced to the panel being discussed" is new. Plain narration is not. |
| Journal-club slides | PaperRounds (slides, speaker notes, handout), NotebookLM (PPTX), SciSpace Agent, ChatSlide, Paper2Slides | The open part is a **figure-by-figure talking script with likely questions and grounded answers**. Generic decks are taken. |
| Citation-graph discovery | Litmaps, Connected Papers, scite, Semantic Reader, Undermind | Don't build discovery. Follow citations only where the argument or method depends on them. |
| Multi-paper extraction tables | Elicit, Paperguide, Consensus | Out of scope for the core. |
| Translation and language choice | Most tools (30–75 languages) | Table stakes for accessibility. |
| Mobile | NotebookLM, ChatGPT, R Discovery, ResearchPod, PaperRounds, alphaXiv | Expected. The opening is **phone-first panel reading**, not mobile existing at all. |

---

## Close competitors to watch (honest flags)

1. **ChatGPT, Claude and Gemini with Study/Learning modes**, and **Claude Science**. They can be prompted into a panel-by-panel walkthrough today. They lack coverage, figure citations, panel crops, supplements and retraction awareness. A "paper tutor" feature from any frontier lab is the main existential risk.
2. **SciSummary.** Automatically explains *every* figure in the context of the paper. It is the nearest to our figure core, at whole-figure level and without a coverage promise.
3. **NotebookLM.** The best "teach many ways" stack (audio, video, slides, quizzes, mobile, free). It is weak on figures today, by independent test.
4. **PaperRounds.** Already sells journal-club slides, appraisal, retraction status and sentence-linked summaries. It has no figures and is clinical and abstract-level.
5. **Region explainers: Moonlight, SciSpace, Beaver, Explainpaper.** Manual panel-at-a-time explanation is possible with these.
6. **alphaXiv Visual Blogs.** A whole-paper narrative with figures; CS only.
7. **InsightGUIDE** (prototype). A "read like an expert" guided critical reading tool. Watch for a product.

---

## Implications for ReTeach Paper

Each gap is mapped below onto the USP candidates in [docs/USP.md](../../docs/USP.md).

**Core (build first). This is where the market is emptiest, and the evidence is strongest.**
- **Core 1, panel-level teaching** → gap 1, ranked #1.
  - Lead with *context assembly per panel*, not "our AI sees figures better". Frontier vision is closing in on human chart reading (CharXiv), but nobody assembles the caption fragment, the citing paragraphs, the methods and the figure-type guide for each panel.
  - Crop panels at native resolution to beat per-page image budgets.
  - **Source data** and **re-plotting** (gap 11) are unclaimed. Use them where a journal publishes data; it's a credibility signal no competitor has.
- **Core 2, coverage guarantee** → gap 2, ranked #2. This is the most *copy-resistant* promise for its cost.
  - Put "18/18 panels, including Supp. Fig. 4" on screen.
  - Supplements are the clearest daylight: Mendeley excludes them, nobody ingests them automatically, and models score 0.02–0.13 on SuppQA.
- **Core 3, verification** → gap 3. Text grounding is table stakes, so the differentiator must be **grounding statements about figures**: a panel region plus the caption or citing sentence, and **exact vs approximate** values. Claude's own citation system can't cite images.
- **Core 4, figure-type reading guides** → gaps 1, 7 and 10. These are expert content that powers panel teaching, appraisal and biology depth together.
- **Walkthrough format** → gap 5. Alone it can be prompted. With cores 1–3 underneath, it isn't. Nobody has evaluated whole-paper teaching, so **a small learning-outcome study would be a marketing asset of its own**.

**USP group A (pick one or two that compound the core).**
- **What happened after publication** → gap 4. **Strongly supported, and cheap.**
  - Retraction flags exist elsewhere, but not inside a reading or teaching flow.
  - PubPeer integration and preprint-vs-published diffs exist nowhere.
  - The Thelwall data (0 of 6,510) is a headline-ready proof that the baseline fails.
  - Recommend as **the first add-on**. Link PubPeer comments to the specific panel they question.
- **Reviewer's eye** → gap 7. Supported, *in the form of teaching checks with evidence*, not verdicts. Risk-of-bias κ 0.22–0.51 means automated verdicts would embarrass us. Builds directly on the reading guides.
- **Protocol reconstruction** → gap 6. Unclaimed and copy-resistant, with real bench pain (ProtocolQA 0.5 vs 0.79). It is also the most expensive: multi-hop full-text access. **Second add-on**, after a feasibility spike on how often "as described previously" chains end in an accessible open-access text.
- **Experimental-design diagram** → gap 8. Unclaimed, but its value is untested. Ship as part of the walkthrough once methods-per-experiment extraction exists. It shouldn't be sold as a headline.

**USP group B (retention).**
- **Journal-club mode.** *Partially taken* (PaperRounds, NotebookLM, SciSpace). Only worth building as the **figure-by-figure talking script plus likely questions with grounded answers**, an output of the core. Generic slides are not a differentiator.
- **Memory of what you know** → gap 9. A real but unproven gap. Nobody personalises by technique. Good retention, low urgency.
- **Ramping up on a new field and reading-to-writing.** These overlap with crowded categories: discovery tools (Litmaps, Undermind, Elicit) and miscitation checks (scite, Consensus Verify Citations, ResearchPal). **Deprioritise.**

**USP group C (access).**
- **The AI is built in.** This matters against the frontier baseline: claude.ai drops visuals above 100 pages, and ChatGPT may drop images from Projects. But every startup also hides the model, so it is not unique.
- **Narration.** Crowded. Differentiate only as *narration synced to the highlighted panel*.
- **Phone-first.** Matches the market and is expected. Panel-by-panel steps suit phones better than full-page PDFs do; nobody does phone-first figure reading.
- **Data and code links** (GEO, SRA, PDB). Not covered by the reading tools we profiled; Claude Science has database access for research. Lightly searched; probably a cheap win for bioinformatics readers.

**Positioning line the evidence supports:** "Every panel, every supplement, every claim traced, and you'll know if the paper's been questioned." Each part of it is backed by a measured weakness of the baseline: FigQA, SuppQA, figure citations, and the Thelwall retraction result. No competitor we profiled can say all of it.
