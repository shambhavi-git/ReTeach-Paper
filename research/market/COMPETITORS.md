# Competitors: feature comparison for ReTeach Paper

Compiled 2026-12-01. This file feeds [docs/USP.md](../../docs/USP.md). The gap analysis built on it is in [GAPS.md](GAPS.md).

## How to read this file

**Method.**
- Four research passes, run in parallel, read official docs, help centres, changelogs, pricing pages, app-store listings, independent reviews and published papers.
- Nothing is filled in from memory.
- Where a site refused automated fetching, the cell says so.
  - Refused: scispace.com/pricing, scholarcy.com, connectedpapers.com, the MSKCC library blog, and parts of alphaxiv.org and docs.themoonlight.io.

**Labels.**
- **V (verified):** read on an official page, or in a primary independent source. The URL is in that tool's profile in section 3.
- **C (claimed):** vendor marketing we could not confirm, a search snippet, or a third-party description.
- **U (unknown):** no evidence either way. Treat it as "probably not a feature".
- **—** means the tool clearly does not do this: it is outside the product's scope, and the docs describe what the product does without it.

**Caveats.**
- Prices are USD, as shown in late 2026. Several pricing pages contradict their own discount maths.
- App-store dates show no year.
- Help-centre pages for ChatGPT and SciSpace exist in conflicting cached versions. We used the live version.

**Figure understanding scale.**
- **none:** text only.
- **whole:** the figure image is shown or explained as one unit.
- **region:** the user crops or clicks part of a figure on demand.
- **panel:** the tool itself splits a figure into panels and handles each one.

**No tool reaches "panel".**

---

## 1. The matrix

Read this in two halves. The first covers how papers get in, figures, grounding and coverage. The second covers appraisal, follow-through, access and price.

### 1a. Reading and figures

| Tool | How papers get in | Figure understanding | Supplements | Grounded to source | Whole paper or compressed |
|---|---|---|---|---|---|
| **ChatGPT** (incl. Study mode) | Upload in chat, projects, GPTs [V] | Whole page image when attached in chat. Images "may not be included" in project or GPT files [V] | U | Deep research cites the web [C]. No page-level citation into PDFs [U] | Whatever is prompted. No guarantee |
| **Claude** (incl. Learning style, Claude Science) | Upload; API [V] | Whole page image, capped at about 1,568 visual tokens per page. Visuals only for PDFs of 100 pages or fewer in the app [V] | U | Citations API cites PDF *text* by page. "Can't cite images in PDFs" [V] | Whatever is prompted |
| **Gemini** (incl. Guided Learning) | Upload, 10 files per prompt [V] | Whole page image at about 2 MP (288 DPI) through the API [V]. In the app, image handling is undocumented [V] | U | U in the app | Whatever is prompted |
| **NotebookLM** | PDF, web, YouTube, Drive, EPUB [V] | Google says it reads "text, images and graphs" [C]. An independent test found figures dropped and never cited [V] | U | Strong inline citations to text [V] | Compressed (Q&A, overviews) |
| **SciSpace** | Upload, a 270M-paper index, Chrome extension, iOS [V] | Region: "snip and explain" tables, maths and figures [C] | U | "Citations from specific sections" [V as claim] | Compressed: a "section-wise summary" [C] |
| **Explainpaper** | Upload, Zotero [V] | Whole: Pro lets you "click graphs, figures… to get explanations" [V] | U | Outlines link to pages [V] | On-demand highlights plus summaries |
| **Moonlight** | Chrome and Edge extension, upload [V] | Region: hover a figure for a description; Ctrl+drag to crop part of it [C, docs snippet] | U | "Smart citation" [C] | On demand |
| **alphaXiv** | Swap arxiv→alphaxiv in the URL; extension; iOS upload [V] | Whole: an "AI Visual Blog" with figures placed inline [V] | U | Points to sections [C] | Narrative retelling, 1,500–2,500 words [C] |
| **Semantic Reader / Asta** | arXiv papers on Semantic Scholar [V] | none [V] | — | Asta: claims link to citations [V] | Skim highlights, TLDRs |
| **Elicit** | Search, PDF bulk upload, Zotero [V] | Data extraction from figures, on the Scale plan only [V] | U | Sentence-level quotes [V] | Multi-paper extraction and synthesis |
| **Consensus** | Search 220M papers, upload, Zotero [V] | Whole: figures *displayed* in answers (Sep 2026), not explained [V] | U | Verbatim quote plus section [V] | Compressed |
| **scite** | Search, extension, Zotero, PDF for Reference Check [V] | none [V] | — | Citing sentence shown [V] | Neither: citation context |
| **Scholarcy** | Import, browser extensions [V] | Whole: figures and captions *extracted*, not explained [V] | U | Partial: sidebar jumps to section [V] | Compressed into flashcards [V] |
| **SciSummary** | Upload, search [V] | Whole: every figure extracted and explained "in the context of the paper" [V] | Only by manual upload [V] | Claims sources traced [C] | Compressed into section summaries |
| **R Discovery** | Feed, search, Chat PDF [V] | U | U | U | Compressed, plus full-text read-aloud [V] |
| **Paper Digest** | Own index, Academic Reader [V] | U | U | Literature Matrix links every value [V] | Digests |
| **Iris.ai** | Enterprise, demo only [V] | Extracts values from graphs into a schema [V, 2022] | U | U | Extraction |
| **ChatPDF** | PDF, Word, PowerPoint [V] | Not mentioned [U] | U | Clickable passage citations [V] | Q&A, summaries |
| **Humata** | Upload [V] | none (OCR on Team plan only) [V] | U | U | Q&A |
| **Anara** (ex-Unriddle) | Upload, Zotero and Mendeley sync, iOS [V] | "Figure/image understanding" in its plan table [V], plans unclear | U | Passage-level highlight [V] | Q&A, compare |
| **Paperpal** | Upload; its own repository [C] | U | U | U | Writing-first |
| **Petal** | Upload into a cloud library [V] | U (a user reports it is weak on tables) [C] | U | "Fully sourced" [C] | Q&A, multi-doc table |
| **Paperguide** | Search, DOI, upload, Zotero [V] | "Figure Extraction" on paid plans [V]; method U | U | Click a claim to reach the exact sentence [V] | Q&A, synthesis |
| **Undermind** | Agentic search [V] | "Reads full texts and figures" [C, third party] | U | Report citations [C] | Search reports |
| **Litmaps** | DOI, search, BibTeX, Zotero [V] | none | — | — | — (citation maps) |
| **Connected Papers** | Seed paper [V] | none | — | — | — (citation graph) |
| **ResearchPod** (iOS) | Share sheet, arXiv/PubMed search, PDF, scan [V] | none mentioned | U | Q&A cites page numbers [V] | Compressed into a 2-minute podcast [V] |
| **PaperRounds** (iOS) | PubMed, legal open-access full text, Zotero [V] | none mentioned | U | Each summary field linked to a sentence [V] | Compressed into PICO |
| **ResearchPal** (researchpal.co) | Search, upload, DOI/PMID, Zotero [V] | "Figures, Tables and Equation Explanation" listed [C] | U | Page references [C] | Compressed "Paper insights" |
| **JournalJams** | **Not found.** Nearest is journalclubai.com, waitlist only (narrated summaries) [V] | — | — | — | — |
| **Kudu** | **No paper tool exists.** Kudu is a UCLA AI *course textbook* platform [V] | — | — | — | — |
| **Zotero plugins** (Beaver, ARIA, zotero-gpt, papersgpt, Zotero MCP) | Zotero library [V] | Region: Beaver "select… a figure" [V]; ARIA draws a box sent to GPT-4V [V]; Zotero MCP returns page images [V]; others none | U | Beaver links to highlighted passage [V] | Q&A |
| **Mendeley Reading Assistant** | Mendeley library [V] | **none: "only uses text… not tables, images, supplementary materials"** [V] | **No** [V] | Snippet highlight [V] | Q&A |
| **ScienceDirect AI / LeapSpace** | Elsevier content [V] | Not mentioned | U | Trust Cards show the exact passage [V] | Q&A, Compare Experiments [C] |

### 1b. Appraisal, follow-through, access and price

| Tool | Critical appraisal | Citation following | Methods / protocol extraction | Retraction / PubPeer | Personalisation | Narration | Mobile | Journal club / teaching | Price (USD) | Field |
|---|---|---|---|---|---|---|---|---|---|---|
| **ChatGPT** | If prompted | Deep research (web) [C] | If prompted | **None. 0 of 6,510 ChatGPT reports on retracted papers mentioned the retraction** (Thelwall 2025) [V, as reported] | Memory; Study mode personalises [V] | Voice mode [C] | iOS, Android [V] | Study mode: Socratic quizzes and flashcards, prompt-based, "inconsistent"; not available in Projects [V] | Free; Go $8; Plus $20; Pro $100/$200 [C] | General |
| **Claude** | If prompted. Claude Science reviewer agent "checks citations and calculations" [V] | If prompted | If prompted | U | Memory [V] | Voice [V] | Yes; Claude Science is macOS/Linux only [V] | Learning style (Socratic) [C] | Free; Pro $20; Max $100; Ultra $200 [V] | General; Science is life-science leaning |
| **Gemini** | If prompted | U | If prompted | U | U | Voice [C] | Yes | Guided Learning: questions, quizzes, flashcards [V/C] | AI Pro $19.99; Ultra $99.99 [V] | General |
| **NotebookLM** | "Critique" audio format [V] | — | U | — | Overviews steer by audience and goal; quiz progress saved [V] | **Audio Overviews (Deep Dive, Brief, Critique, Debate), Video and Cinematic Video Overviews** [V] | iOS, Android [V] | **Slide decks with PPTX export, mind maps, flashcards, quizzes** [V] | Free; more with Google AI plans [V] | General |
| **SciSpace** | U | Related papers [C] | iOS says it pulls methods [C]. **BioMed Agent "interprets protocols"** [C] | **Surfaced retracted papers without warning** (independent tests) [V] | 75+ languages [C] | Podcast, under 5 min [V] | iOS app, rated 2.6 [V] | Agent slides and posters (Advanced plan) [C] | Free; $20; $90; $200 per month [C] | General plus biomed |
| **Explainpaper** | U | U | U | U | Beginner-to-expert level; 50+ languages [C] | U | U | U | Free; Pro $16 [V] | General |
| **Moonlight** | U | Reference search [C] | U | U | Translation [V] | U | U | Team plans | Free 3 papers/week; $12; $59 [V] | General, CS-heavy |
| **alphaXiv** | Human comments only [C] | Reference preview [V] | U | U | Feed [V] | Video reported [C] | iOS [V] | Comment threads | Free; Pro price U | CS/ML |
| **Semantic Reader / Asta** | Asta: disagreements across papers [V] | **Citation cards with TLDRs inline** [V] | Method skim highlights [V] | U | CiteSee personalised citations [V] | — | "Best on full-size screen" [V] | Hypothesis annotations | Free [V] | CS (Reader); broad (Asta) |
| **Elicit** | None documented (custom column possible) | U | **Custom extraction columns, 20–40** [V] | Excludes OpenAlex-retracted papers [C] | U | — | U | — | Free; Pro $49; Scale $229 [V] | Evidence synthesis |
| **Consensus** | Study-type filters; SciScore "rigor" labels [V/C] | **Snowballing, reverse citation, Verify Citations** [V] | Study Snapshot (population, methods, n) [V] | **Returned a retracted paper with no flag** (MSKCC test) [C] | 31 languages [V] | U | Android, iOS [V/C] | U | Free; Pro about $15–20; Deep about $65 [C] | General, medical lean |
| **scite** | Supporting vs contrasting citations [V] | **Core feature** [V] | — | **Retractions, editorial notices, corrections on references** [V]. PubPeer U | U | — | U | — | Basic $12; Pro $40 (annual) [V] | General |
| **Scholarcy** | Comparison with prior work [V] | Cited-paper summaries; scite data [V] | U | Indirect, via scite [V] | 7 summary styles [V] | U | U | U | Free; $4.99; $9.99 [C] | General |
| **SciSummary** | Explains p-values, CIs, effect sizes [C] | U | Methods section summary | U | U | U | U | U | $12.50/mo, annual [V] | General |
| **R Discovery** | U | U | U | U | Interest feed [V] | **Full-text read-aloud in chosen language** [V] (user says translation missing) | iOS, Android [V] | U | About $69–144/year [V] | General |
| **Paper Digest** | Claim Verification [V] | U | U | U | Topic tracking [V] | 2-minute video explainers (trending papers only) [V] | U | U | $10.99/mo [V] | CS-leaning, plus bio |
| **Iris.ai** | U | U | Schema extraction [V] | U | U | U | U | U | Demo only [V] | Industrial R&D |
| **ChatPDF / Humata / Petal / Paperpal / Anara** | — | — | — | — | Anara: none; others U | — | ChatPDF and Anara apps [V] | ChatPDF: flashcards, slides [V] | ChatPDF free 2/day; Humata $9.99; Anara $10–20 [V]; Paperpal $25 [C] | General |
| **Paperguide** | Systematic-review screening [V] | U | Extraction columns 5–50 [V] | U | U | U | U | U | $8–39.50 [V] | Academic plus pharma |
| **Undermind** | U | Yes, in search [V] | U | U | U | — | U | — | Free; Pro $16 [V] | General |
| **Litmaps / Connected Papers** | — | **Core feature** [V] | — | — | — | — | U | — | Litmaps Pro $10 [V]; Connected Papers free 5 graphs/month [V] | General |
| **ResearchPod** | Limitations mentioned in episodes [V] | U | U | U | For You feed | **Core: two-host podcast, audiobook mode, CarPlay** [V] | **iOS only** [V] | Shared collections | Free; $9.99–59.99 in-app [V] | General |
| **PaperRounds** | **"Evidence Check": design, sample, follow-up, "points to watch"** [V] | U | PICO only [V] | **Yes: digest shows retraction status** [V] | Topic digest; 30 languages [V] | — | **iOS** [V] | **Journal-club slides with speaker notes, one-page handout, compare 2–4 papers, flashcards** [V] | $4.99/week; $99.99/year; student $49.99 [V] | Clinical/biomed |
| **ResearchPal** | Limitations; Claim Check [C] | Citation map [C] | Paper insights [C] | **"Check My Citations" flags retracted/fake** [C] | U | U | U | U | Free; $99/yr; $359/yr [V] | General |
| **Zotero (+ plugins)** | — | — | — | **Built-in retraction flags since 2019 (Retraction Watch)** [V]. Zotero MCP adds scite alerts [V] | — | — | — | — | Free; Beaver $10–20 [V] | General |
| **Mendeley / ScienceDirect AI** | — | — | Compare Experiments [C] | **LeapSpace excludes retracted articles** [V] | — | — | — | — | Institutional | Elsevier content |
| **PubPeer extension / Clear Skies Papermill Alarm** (integrity, flag-only) | — | — | — | **PubPeer comments and retraction flags in browser** [C]; papermill signals [C] | — | — | — | — | Free | General |

**Counts across the 33 rows, using the strict definition.**
- **Panel-level figures:** 0.
- **Uses supplements automatically:** 0. Mendeley explicitly excludes them.
- **Coverage guarantee:** 0.
- **Step-by-step single-paper walkthrough:** 0 commercial. One research prototype, InsightGUIDE.
- **PubPeer in-product:** 0 reading tools. Only the separate PubPeer extension.
- **Retraction flag inside a reading or teaching tool:** PaperRounds (abstract-level) and, as a claim, ResearchPal.
- **Journal-club output:** PaperRounds, NotebookLM and SciSpace Agent (slides), plus ChatPDF slides. None is grounded at figure level.

---

## 2. Tools that come close to our core (read this honestly)

Our core is panel-level figure teaching, a coverage guarantee, and a step-by-step walkthrough. Ranked by threat:

1. **Plain frontier assistants: ChatGPT, Claude and Gemini with Study mode, Learning style or Guided Learning.**
   - These are the real baseline. A user can upload a paper and say "walk me through every figure panel by panel", and all three will try. All three see page images.
   - What they lack:
     - They promise nothing about coverage.
     - Study mode is "custom system instructions" and its "behavior can be inconsistent across conversations" (OpenAI).
     - Figures are seen at page resolution. Claude caps a PDF page at about 1,568 visual tokens.
     - Figure content cannot be cited. Claude "can't cite images in PDFs".
     - In claude.ai, visuals are dropped above 100 pages, which a paper with long supplements can exceed.
     - In ChatGPT, images may be dropped from project files.
     - No retraction awareness.
   - **Biggest threat:** if a frontier lab ships a "paper tutor" mode with page-region citations, our core is copyable. **Claude Science** (beta, June 2026) is the nearest incumbent move. It has literature sub-agents and a reviewer agent that checks citations and flags figures that don't match their code. But it is a research workbench, not a teacher of one paper.
2. **SciSummary.** The only tool that *automatically* extracts **every** figure and explains each "in the context of the paper", using the surrounding text and study aims.
   - That is roughly whole-figure teaching with implicit coverage of main figures.
   - It is not panel-level and makes no coverage promise; it says it "may miss some elements".
   - Supplements are by manual upload only. There is no walkthrough, appraisal or retraction check.
   - It is small, but the concept overlaps the most.
3. **NotebookLM.** It is the strongest at "teach many ways": Audio Overviews including Critique and Debate, Video and Cinematic Video Overviews, slides with PPTX export, quizzes, and saved progress. It is free and mobile.
   - It compresses rather than covers.
   - Its figure handling is disputed: Google claims images and graphs are understood, but an independent test found figures dropped.
   - If Google fixes figures, it is a strong substitute for the narration and journal-club parts of our plan.
4. **PaperRounds** (iOS, launched in 2026). This is the clearest overlap with our *peripheral* features:
   - Journal-club slides with speaker notes and a handout.
   - "Evidence Check" appraisal.
   - Retraction status.
   - Every summary field linked to a source sentence.
   - It does nothing with figures, works at PICO/abstract level, and is aimed at clinicians. It shows the journal-club and retraction ideas are already being sold, at $99.99 a year.
5. **Region explainers: Moonlight, SciSpace, Explainpaper Pro, Beaver, ARIA.**
   - A user can crop one panel and ask about it. That gives panel-level explanation by hand, one panel at a time, with no context assembly and no coverage.
6. **alphaXiv AI Visual Blogs.** A narrative retelling of the whole paper with figures inline. It is the closest to a "walkthrough" in feel.
   - It is CS/arXiv-focused, works at whole-figure level, and a review says it is "confident while being slightly wrong".
7. **Research prototypes** (no product yet, but they show where academia is heading):
   - **InsightGUIDE** (arXiv 2509.20493, ICTAI 2025): "an Opinionated AI Assistant for Guided Critical Reading". It encodes an expert's reading method as a "map" of the paper. Conceptually the closest to "read like a PI". It does not mention figures.
   - **Ai2 Paper Plain:** medical papers for lay readers.
   - **FigEx2 / BioSci-Fig-Cap** (arXiv 2601.08026): panel detection and captioning for compound scientific figures. This is a *technique* competitors could adopt, and one we can use.
   - **SourceData (EMBO):** curated panel-by-panel figure annotation in biology. It shows panel-level structure can be done, by human curation.
8. **Biology research agents:** Edison Scientific's PaperQA3 / Edison Literature (Feb 2026), which appears to use figures, and SciSpace BioMed Agent ("interprets protocols"). These are adjacent: they answer questions across many papers rather than teaching one.

**Verdict.**
- **Nobody does all three parts of the core.**
- **Panel-level figure teaching with supplements has no product competitor.**
- **The coverage guarantee has no competitor at all.**
- **A step-by-step walkthrough of one paper exists only as a prompt pattern in general assistants and as a research prototype.**
- The defensibility does not come from the idea, which anyone can prompt. It comes from execution that a prompt cannot reproduce:
  - panel segmentation at native resolution;
  - assembling each panel's caption fragment, citing paragraphs and methods;
  - a coverage ledger;
  - source links for figure statements;
  - outside metadata (retractions, PubPeer, source data).

---

## 3. Short profiles, with sources

### General assistants

**ChatGPT (OpenAI)**
- Direct chat attachments: "ChatGPT can analyze both text and images in PDFs, including charts and diagrams."
- Files saved as project or GPT knowledge: "Embedded images may not be included automatically."
- Older versions of the FAQ limited visual PDF retrieval to Enterprise.
- Limits: 512 MB and 2M tokens per file.
- API: detail levels low, high and original. Documented vision limits include small text, rotation, "graphs… where line styles… or colors carry meaning", spatial localisation, approximate counts and medical images.
- Study mode (29 Jul 2025): Socratic questions, quizzes and flashcards. It is custom system instructions that "can be inconsistent". Not available in Projects or custom GPTs.
- Sources:
  - https://help.openai.com/en/articles/8555545-file-uploads-faq
  - https://help.openai.com/en/articles/10416312-visual-retrieval-with-pdfs-faq
  - https://developers.openai.com/api/docs/guides/pdf-files
  - https://developers.openai.com/api/docs/guides/images-vision
  - https://openai.com/index/chatgpt-study-mode/
  - https://help.openai.com/en/articles/11780217
  - https://chatgpt.com/pricing

**Claude (Anthropic)**
- API: each PDF page is sent as an image plus extracted text, with page images capped at 1,568 visual tokens. Up to 600 pages (100 below a 1M context).
- Vision limits: hallucination on small images (under 200 px) and rotated images, approximate spatial reasoning, approximate counting.
- Citations API: text only.
- claude.ai: visual analysis only for PDFs of 100 pages or fewer. Project files are text-only unless they are "multimodal PDFs".
- Learning and Explanatory styles (Aug 2025).
- Claude Science (beta, 30 Jun 2026): 60+ databases, literature sub-agents, a reviewer agent that checks citations and figure–code consistency.
- Sources:
  - https://platform.claude.com/docs/en/build-with-claude/pdf-support
  - https://platform.claude.com/docs/en/build-with-claude/vision
  - https://platform.claude.com/docs/en/build-with-claude/citations
  - https://support.claude.com/en/articles/8241126-upload-files-to-claude
  - https://claude.com/pricing
  - https://anthropic.com/news/claude-science-ai-workbench
  - https://www.engadget.com/ai/anthropic-brings-claudes-learning-mode-to-regular-users-and-devs-170018471/

**Gemini (Google)**
- API: each page is rendered at about 2 MP (288 DPI) plus text. 1,000 pages and 50 MB per file. About 560 tokens per page by default on Gemini 3 and 4.
- App: 10 files of 100 MB each. No documented page limit, and no statement on whether images in PDFs are analysed.
- Guided Learning: attach files, practice questions with hints, OpenStax integration.
- Sources:
  - https://aistudio.google.com/docs/document-processing
  - https://support.google.com/gemini/answer/14903178
  - https://support.google.com/gemini/answer/16448384
  - https://one.google.com/intl/en_us/about/google-ai-plans/

### Paper-reading and explainer tools

**NotebookLM**
- Strong text grounding.
- Audio Overviews in four formats, Video and Cinematic Video Overviews, slides with PPTX export, flashcards and quizzes with saved progress. Mobile apps since May 2025.
- Figures: Google says it understands "text, images and graphs". Android Authority (Oct 2025) found PDFs become text and graphs are never cited.
- Sources:
  - https://workspaceupdates.googleblog.com/2026/03/new-ways-to-customize-and-interact-with-your-content-in-NotebookLM.html
  - https://workspaceupdates.googleblog.com/2025/04/updates-to-sources-for-NotebookLM-and-NotebookLMPlus.html
  - https://www.androidauthority.com/notebooklm-lacks-crucial-feature-3603778/
  - https://9to5google.com/2025/09/02/notebooklm-audio-overview-debate/
  - https://support.google.com/notebooklm/answer/16213268

**SciSpace (Typeset)**
- Chat with PDF, Copilot "snip and explain", section-wise summaries, a podcast under 5 minutes, Agent (Aug 2025) with slides and posters, BioMed Agent (Dec 2025).
- Independent library tests surfaced retracted papers without a warning.
- Sources:
  - https://scispace.com/chat-pdf
  - https://scispace.com/help/en/articles/10712333-how-to-use-podcasts-in-scispace
  - https://apps.apple.com/app/scispace/id6742434138
  - https://www.producthunt.com/p/typeset/scispace-biomed-agent
  - https://www.zemith.com/en/learn/scispace-pricing (pricing, C)
  - https://www.jmir.org/2026/1/e88766/PDF (retraction test)

**Explainpaper**
- Highlight to explain. Pro adds click-to-explain on figures, outlines with page links, and complexity levels.
- A review warns that explanations "may be fluent but inaccurate".
- Sources:
  - https://explainpaper.com/pricing
  - https://www.educatorstechnology.com/2026/10/explainpaper-review.html

**Moonlight**
- Browser-extension reader. Hover a figure for a caption-style explanation; crop part of an image to ask about it; "infographic explanation" with a weekly quota.
- Sources:
  - https://www.themoonlight.io/en/pricing
  - https://www.themoonlight.io/llms.txt
  - https://docs.themoonlight.io/articles/0764566-explanation (C)

**alphaXiv**
- arXiv overlay, AI Visual Blogs, an assistant, comments, an extension (about 30k users), and an iOS app.
- Sources:
  - https://chromewebstore.google.com/detail/alphaxiv-understand-resea/liihfcjialakefgidmaadhajjikbjjab
  - https://apps.apple.com/us/app/alphaxiv/id6782411985
  - https://www.toolcenter.ai/en/articles/alphaxiv-review-2026 (C)

**Semantic Reader / Asta (Ai2)**
- Inline citation cards with TLDRs.
- Skimming highlights (Goal, Method, Result), limited to CS arXiv papers.
- Definitions on demand.
- Asta (Aug 2025): literature agents.
- Sources:
  - https://www.semanticscholar.org/product/semantic-reader
  - https://allenai.org/blog/asta
  - https://openreader.semanticscholar.org/

**ResearchPod** (Koda Labs, iOS)
- Papers become about 2-minute two-host podcasts or audiobook narration, with transcripts and CarPlay.
- Q&A cites page numbers. No figures.
- Source: https://apps.apple.com/us/app/id6751007088

**PaperRounds** (iOS, 2026)
- PubMed reader with PICO summaries, each field linked to a sentence.
- Evidence Check, retraction status, journal-club slides with speaker notes, and a handout.
- Source: https://apps.apple.com/us/app/-/id6770879078

**ResearchPal** (researchpal.co)
- Search, upload, paper insights, Claim Check, Check My Citations (retracted or fake), citation map. Figure explanation is claimed.
- Sources:
  - https://researchpal.co
  - https://researchpal.co/pricing

**JournalJams**
- No such product found after repeated searches. The name collides with the EM Cases "Journal Jam" podcast, which humans run.
- The nearest product is journalclubai.com, waitlist only, offering AI-narrated summaries and "Paper Radio".
- Ask the founder for a link if it is a specific product.
- Source: https://www.journalclubai.com/

**Kudu**
- No research-paper tool by this name. kudu.ai is a domain for sale.
- "Kudu" is a UCLA AI course-textbook platform (Kusenko), where students' questions are answered only from instructor materials.
- Relevant as a "teach from sources" pattern only.
- Source: https://techcrunch.com/2024/12/08/ucla-offers-comp-lit-course-developed-by-ai

### Search, synthesis and citation tools

**Elicit**
- Research Agent (relaunched Aug 2026). Its Find, Extract and Chat tools were merged into the agent in Sep 2026.
- Sentence-level supporting quotes.
- Figure data extraction on the Scale plan only. Methods extraction columns.
- Sources:
  - https://elicit.com/pricing
  - https://support.elicit.com/en/articles/14758168-extracting-data-from-a-table-or-figure-within-a-paper-in-column-answers
  - https://elicit.com/blog/introducing-elicit-research-agent

**Consensus**
- Figures displayed in answers (24 Sep 2026).
- Verify Citations, citation snowballing, Study Snapshot, Medical mode, Android app.
- A library test found it returned a retracted paper with no flag.
- Sources:
  - https://consensus.app/home/fall-field-notes/
  - https://consensus.app/home/blog/consensus-product-feature-updates/
  - https://aarontay.substack.com/p/a-2025-deep-dive-of-consensus-promises

**scite** (Research Solutions)
- Smart Citations (supporting, contrasting or mentioning).
- Reference Check flags retracted references, editorial notices and corrections.
- Accuracy dispute: Bakker et al. 2023 reported classification F-measures of 0.0–0.58; scite rebutted it.
- Sources:
  - https://scite.ai/features
  - https://scite.ai/pricing
  - https://journals.iupui.edu/index.php/hypothesis/article/view/26528

**Scholarcy**
- Flashcard summaries in 7 styles. Extracts figures and captions, with no explanation. Cited-paper summaries.
- Source: https://help.scholarcy.com/guide/supercharge-your-reading

**SciSummary**
- Automatically extracts all figures and tables and explains each in context. Missed figures can be uploaded by hand.
- Sources:
  - https://scisummary.com/how-to-use/figures
  - https://scisummary.com/

**R Discovery** (Cactus)
- Mobile-first feed. Full-text audio, word for word or summarised, in a chosen language.
- Sources:
  - https://apps.apple.com/us/app/r-discovery-academic-research/id1508182175
  - https://researcher.life/blog/article/your-research-your-way-r-discovery-adds-multilingual-full-text-audio-for-research-papers/

**Paper Digest**
- Digests, Literature Matrix with source links, Claim Verification, video explainers of trending papers.
- Sources:
  - https://www.paperdigest.org/
  - https://www.paperdigest.org/frequently-asked-questions/

**Iris.ai**
- Pivoted to enterprise R&D (demo only). Schema extraction from text, tables and graphs.
- Sources:
  - https://iris.ai/
  - https://iris.ai/blog/faq-about-the-researcher-workspace

**Litmaps / Connected Papers**
- Citation-graph discovery only.
- Sources:
  - https://www.litmaps.com/pricing
  - https://libguides.lmu.edu/AIresearchtools/CP

**Petal, Humata, ChatPDF, Anara, Paperpal, Paperguide, Undermind**
- Chat-with-documents and search tools. They differ mainly in citation precision (Paperguide and Anara are best) and price. None teaches figures.
- Sources:
  - https://www.petal.org/
  - https://www.humata.ai/pricing
  - https://www.chatpdf.com/
  - https://anara.com/pricing
  - https://paperguide.ai/pricing/
  - https://www.undermind.ai/pricing

### Reference managers, publishers and integrity tools

**Zotero and plugins**
- Zotero has flagged retracted items since 2019 and warns when you cite one.
- Beaver: select a figure and ask; citations open the highlighted passage; $10–20.
- ARIA: box-select a region and send it to GPT-4V.
- Zotero MCP: lets Claude or ChatGPT read your library and page images, with optional scite retraction alerts.
- Sources:
  - https://www.zotero.org/blog/retracted-item-notifications/
  - https://beaverapp.ai/
  - https://github.com/lifan0127/ai-research-assistant
  - https://github.com/54yyyu/zotero-mcp
  - https://github.com/MuiseDestiny/zotero-gpt
  - https://github.com/papersgpt/papersgpt-for-zotero

**Mendeley Reading Assistant**
- Explicitly text-only: no tables, images or supplementary material.
- Source: https://www.elsevier.support/mendeley/answer/mendeley-ai-reading-assistant-frequently-asked-questions

**ScienceDirect AI / LeapSpace**
- Trust Cards show the exact passage. Retracted articles are excluded.
- Source: https://www.elsevier.com/products/sciencedirect/sciencedirect-ai

**Nature Research Assistant** (beta)
- For authors: manuscript feedback, flags overstated claims [C].
- Source: https://researchassistant.nature.com/terms

**PubPeer extension and Clear Skies Papermill Alarm**
- Both flag only; neither explains anything.
- Sources:
  - https://addons.mozilla.org/en-US/firefox/addon/pubpeer/
  - https://chromewebstore.google.com/detail/the-papermill-alarm/oogchdfgkbcfjljgojjjjoikljdggcfb

**Paper-to-slides tools**
- Tools: ChatSlide, Grabstract "AI Journal Club Generator", HKU Paper2Slides, Paper2Poster.
- They produce slide layouts, without teaching or appraisal.
- Sources:
  - https://www.chatslide.ai/pages/research-paper-to-slides
  - https://github.com/HKUDS/Paper2Slides
  - https://github.com/Paper2Poster/Paper2Poster

---

## 4. Published evidence: how well AI reads scientific figures and papers

Numbers are as reported in each source. Items marked [SECONDARY] come from abstracts or search summaries, not full text.

### 4.1 Figure and chart benchmarks

| Benchmark | Source | Headline result |
|---|---|---|
| **CharXiv** (2,323 real arXiv charts) | Wang et al., NeurIPS 2024. https://arxiv.org/abs/2406.18521 | Reasoning questions: GPT-4o **47.1%**, best open model 29.2%, **human 80.5%**. Small changes to chart or question cut performance by up to **34.5%**. Google says Gemini 3 Pro now beats the human baseline (81.4% per model-card copies [SECONDARY]) ([blog](https://blog.google/technology/developers/gemini-3-pro-vision/)). |
| **SciFIBench** (figure-to-caption matching, 2,000 questions) | Roberts et al., NeurIPS 2024. https://arxiv.org/abs/2405.08807 | CS subset, figure-to-caption: GPT-4o **75.4**, Gemini 1.5 Pro 74.0, Claude 3 Opus 59.8; **human 86.4**. |
| **MMSci** (Nature Communications figures, 72 fields) | Li et al. 2024. https://arxiv.org/abs/2407.04903 | Multiple-choice: Claude 3.5 Sonnet 80.2, GPT-4o 79.6, PhD experts 69.5. **But caption factuality (FActScore) is GPT-4o 13.2 from the figure alone, 18.9 with the abstract, 24.1 with the full article.** Models pick answers well but describe figures unfaithfully, and context helps. |
| **SPIQA** (Q&A on figures and tables in CS papers) | Pramanick et al., NeurIPS 2024. https://arxiv.org/abs/2407.09413 | GPT-4o L3Score 64.0 on test-A, falling to about 36–50 on the harder splits. |
| **MultipanelVQA** | Fan et al., ACL 2024. https://arxiv.org/abs/2401.15847 | Multi-panel images: **human 99.0**, GPT-4o **78.2**, GPT-4V 66.0. On the hardest question type, GPT-4o scores 49–62.5. **Direct evidence that multi-panel layouts confuse models.** |
| **ChartMimic** | Yang et al., ICLR 2025. https://arxiv.org/abs/2406.09961 | Chart-to-code: GPT-4o 82.2. |
| **MMMU** | Yue et al., CVPR 2024. https://arxiv.org/abs/2311.16502 | GPT-4V 56%; GPT-5 84.2% (vendor claim, https://openai.com/index/introducing-gpt-5/). |
| **MuSciClaims** | IJCNLP 2025. https://aclanthology.org/2025.ijcnlp-long.175.pdf | Most models are poor at verifying a claim against the figure that supports it. |
| **SPUR** (1,084 expert-curated multi-panel experimental images) | 2026. https://arxiv.org/abs/2604.27604 | Multimodal models "struggle with visual trends, leading to hallucinated conclusions". |

### 4.2 Biology-specific benchmarks

| Benchmark | Source | Headline result |
|---|---|---|
| **LAB-Bench** (FutureHouse) | Laurent et al. 2024. https://arxiv.org/abs/2407.10362 | Scores shown as human / Claude 3.5 Sonnet / GPT-4o: **FigQA 0.77 / 0.46 / 0.29**; ProtocolQA 0.79 / 0.48 / 0.53; TableQA 0.84 / 0.83 / 0.71; **SuppQA 0.85 / 0.02 / 0.13** (no retrieval). |
| **LABBench2** | Laurent et al. 2026. https://arxiv.org/abs/2604.09554 | Harder, more realistic tasks: accuracy falls **26–46%** relative to LAB-Bench. 2026 Claude FigQA figures of about 88–91% appear on aggregator sites only [UNVERIFIED]. |
| **MicroVQA** (microscopy) | Burgess et al., CVPR 2025. https://arxiv.org/abs/2503.13399 | o1 52.8%, Claude 3.5 Sonnet 51.7%, GPT-4o 45.6%; experts 50.3%. **50% of errors are perception errors.** |
| **BioProBench** (protocols) | Liu et al. 2025. https://arxiv.org/abs/2505.07889 | Good on surface tasks, weak on deep reasoning and on generating structured protocols. |
| Western blot reading by GPT-4V | none found | No published study. An open evidence gap. |

### 4.3 Summary accuracy and hallucination

- **Peters and Chin-Yee 2025** (*R Soc Open Sci*, https://arxiv.org/abs/2504.00025).
  - 4,900 summaries from 10 LLMs.
  - Overgeneralisation in **26–73%** of cases for several models, "even when explicitly prompted for accuracy".
  - LLM summaries were **4.85×** more likely than human summaries to generalise broadly (95% CI 3.06–7.70).
  - Newer models were worse.
- **PaperQA2** (https://arxiv.org/abs/2409.13740). Retrieval-grounded question answering reaches **85.2% precision**, against 73.8% for experts. Cited-but-unsupported statements: **13.5%**, against 24.9% in Wikipedia.
- **NotebookLM vs ChatGPT vs Gemini** (Hagar et al. 2025, https://arxiv.org/abs/2509.25498).
  - At least one hallucination in **13%** of NotebookLM outputs, against **40%** each for ChatGPT and Gemini.
  - Most errors were interpretive overconfidence.
  - Not a science corpus.
- **BBC/EBU 2025** (https://www.ebu.ch/news/2025/10/...). **45%** of AI-assistant news answers had a significant issue; 31% had sourcing problems.
- **Elicit evaluations.**
  - Lau and Golder 2025, *Cochrane ESM*: search sensitivity **39.5%**, against 94.5% for conventional searching.
  - Bianchi et al. 2025: intervention effects only **partially equal** to the human extraction in 95% of cases.
  - Lagisz et al. 2026, *RSM*: about 90% agreement on extracted values, but only **46%** on supporting quotes.
- **Konet et al. 2024** (*RSM*). Claude 2 extracted data at **96.3%** accuracy.
- **Teaching paper reading with AI.** Only a small self-report pilot (Sambar et al. 2024, bioRxiv), covering title, abstract and introduction only, **no figures**. No controlled study of learning outcomes exists.

### 4.4 Citations and retractions

- **Walters and Wilder 2023** (*Sci Rep*). **55%** of GPT-3.5 references and **18%** of GPT-4 references were fabricated.
- **Bhattacharyya 2023** (*Cureus*). **47%** of references fabricated; only 7% authentic and accurate.
- **OpenScholar / ScholarQABench 2024** (https://arxiv.org/abs/2411.14199). GPT-4o "hallucinates citations **78 to 90%** of the time" without retrieval.
- **Thelwall et al. 2025** (*Learned Publishing*, DOI 10.1002/leap.2018) [SECONDARY].
  - **0 of 6,510** ChatGPT evaluations of retracted or flagged papers mentioned the retraction.
  - It endorsed claims from retracted papers about **two-thirds** of the time.
- Independent library tests (MSKCC; JMIR 2026) found that **SciSpace and Consensus surfaced retracted papers without a warning**.

### 4.5 Critical appraisal (risk of bias)

LLM risk-of-bias judgements agree only fairly to moderately with Cochrane reviewers.

| Study | Model | Agreement with experts |
|---|---|---|
| Eisele-Metzger 2025, *RSM* | Claude 2 | κ = 0.22; 41% overall |
| Taneri 2025, *Cochrane ESM* | GPT-4o | κ = 0.51; sensitivity for high-risk studies 53% |
| Rose 2025, *Cochrane ESM* | GPT-4o | 50.7% |
| Lai 2024, *JAMA Netw Open* | ChatGPT; Claude | 84.5%; 89.5% (an easier reference standard) |

### 4.6 Long-document coverage

- **Lost in the Middle** (Liu et al., TACL, https://arxiv.org/abs/2307.03172).
  - Accuracy is 75.8% when the relevant item is first and 53.8% when it is in the middle.
  - That middle score is **below the 56.1% the model gets with no documents at all**.
- **MiddleSum** (Ravaut et al., ACL 2024) confirms that summaries under-use the middle of the input.
- **FABLES** (Kim et al., COLM 2024) finds systematic omissions and over-emphasis on the end.
- Methods, middle figures and supplements are where a single "explain this paper" prompt loses content.

### What the evidence says, in one paragraph
- **Figures are where models are weakest.**
  - Biology FigQA: 0.46 at best, against 0.77 for humans (2024).
  - Multi-panel images: 78 against 99.
  - Figure descriptions are largely unfaithful (FActScore 13–24).
- **Summaries overgeneralise.** Peters and Chin-Yee found an odds ratio of 4.85 against human summaries.
- **Middles get dropped.**
- **Ungrounded models invent citations and ignore retractions.**
- **Grounding fixes much of this:**
  - PaperQA2 reaches 85% precision.
  - NotebookLM hallucinates in 13% of outputs, against 40% for ungrounded assistants.
  - MMSci captions become more factual as more paper context is added.
- **Frontier models are closing the raw chart-reading gap.** On CharXiv, Gemini 3 Pro reports roughly human-level scores. A pure "we read figures better" claim will erode, so the durable advantage is *structure*: panel-level context assembly, a coverage ledger, source links and outside metadata.
