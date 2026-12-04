# ReTeach Paper: what makes it different (USP work)

Living document, started 2026-12-01. Evidence for the gaps is collected in [../research/market/](../research/market/).

## The honest starting point
The idea of AI explaining papers is not new. Existing tools include Explainpaper, SciSpace, Elicit, NotebookLM, ResearchPod, JournalJams, PaperRounds and Semantic Reader. **The real competitor is plain Claude, ChatGPT or Gemini with the paper uploaded.** Every USP has to beat that baseline, not just the startups.

Our bet is that these tools work on the *text*, while the evidence in biology lives in the *figures*, the *supplements*, the *methods chain* and *what happened after publication*. Nobody pulls those together and teaches them completely.

## The core (already planned), made stronger
1. **Teaching at the level of each panel.** Annotated callouts on the real figure. Combine the image, the matching piece of the caption, the paragraphs that cite the panel, the methods behind it, and the reading guide for that figure type.
   - *Stronger:* use **source data** where journals publish it, so values are exact and not read off the plot. Where it helps, **re-plot the data** more clearly, for example showing individual points instead of a bar chart that hides the spread.
2. **A coverage guarantee.** "18/18 panels explained, including Supp. Fig. 4 because Fig. 3 depends on it."
   - *Stronger:* include the supplements. Key controls often live there, and nobody reads them.
3. **Verification.** Every statement links to its source, and anything that can't be traced is dropped. Numbers from source data are marked exact; numbers read off a plot are marked approximate.
4. **Reading guides for biology figure types.** Expert knowledge, slow for others to copy.

## New USP candidates

### A. Things no tool does well: committed by the founder on 2026-12-01
All four are **confirmed as part of the product**. The research still checks how well competitors cover each one, which shapes *how* we build them, not *whether* we do.
- **Reconstructing the full protocol.** Methods say "as described previously [23]", and [23] says the same about [41]. The tool follows that chain and rebuilds the complete protocol: reagents, concentrations, timings and equipment. This is a real pain for anyone at the bench, and it uses the citation-following we already planned.
- **A diagram of the experimental design.** The tool draws each experiment as a timeline: "mice → AAV injection in the hippocampus → wait 4 weeks → behaviour → perfusion → imaging." Papers rarely show this clearly, and it's what makes methods click.
- **What happened after publication.**
  - Has the paper been **retracted or corrected**? (Crossref, Retraction Watch)
  - Is it being **questioned on PubPeer**?
  - Have later papers **supported or contradicted** it?
  - How does the **preprint differ from the published version**?

  No summary tool tells you this, and it's what decides whether you can cite the paper safely.
- **A reviewer's eye (critical appraisal).** Missing controls, n and how it's counted, wrong statistical tests, overclaimed conclusions, confounders. This teaches people *how to read critically*, a skill PhD students are expected to have but are rarely taught.

### B. Reasons people come back: committed by the founder on 2026-12-01
- **Journal-club mode.** "I'm presenting this paper on Friday." The tool produces a slide outline, a figure-by-figure talking script, and the likely questions with answers. This is a weekly, high-stress task for PhD students and postdocs, and a natural first moment for someone to try the tool.
- **A memory of what you know.** The tool tracks which techniques and concepts you've already learned. Once you've learned how to read a gating strategy, it stops explaining it. Each paper gets faster to read, and the tool feels like it knows you, which generic chatbots don't.
- **Ramping up on a new field.** For example, "I'm rotating into a neuro lab." The tool gives a reading path from foundational papers to current ones, with a map of what you need to know first.
- **From reading to writing.** Evidence cards become paragraphs for a literature review, with correct citations and a check that each claim matches what the cited paper actually says. This prevents miscitation.

### C. Access
- **The AI is built in.** The user never picks a model or needs a Claude, ChatGPT or Gemini subscription. Behind the scenes, we use the best model for each job: a strong reasoning model for analysis, a vision model for figures, and a cheaper model for re-explanations. Each paper is analysed once, cached and shared across users, which keeps a free tool affordable.
- Dyslexia support, narration, explanations in the user's first language, and phone-first reading (already planned).
- **Links to data and code.** The tool links GEO, SRA and PDB entries and code repositories, and explains whether the data can be reused. This matters a lot to bioinformatics readers.

### D. Lab and social features (later)
- **Shared lab walkthroughs.** The PI or a senior lab member adds notes, and the walkthrough becomes the lab's shared reading of a paper.

### E. Senior researchers (professors and PIs with 15–20+ years of experience)
The founder wants experts to use it too, not just students. Evidence is being collected in research/market/SENIOR_RESEARCHERS.md. Our first hypotheses:
- **Expert mode.** Experts don't want to be "taught" the basics. Expert mode is dense, puts the critique first, and focuses on what's new: what this paper adds beyond prior work, what's actually new and what's restated. Same engine, different output.
- **What changed since what you already know.** "You know the 2019 model. This paper changes X and leaves Y untouched." Built from the PI's own papers and library.
- **Reading outside their own field.** A neuro PI facing a single-cell or structural paper is a student again for that one paper, which is exactly the walkthrough's strength. This happens constantly on grant panels and interdisciplinary projects.
- **Integrity and problem checks.**
  - Duplicated or manipulated images.
  - Statistical inconsistencies.
  - Overclaiming.
  - Citations that don't support the claim.
  - Retraction and PubPeer status.

  Specialist tools exist for parts of this, and none puts it into the reading flow.
- **Supervision.** Share a walkthrough with a student and see which steps they struggled with. A journal-club pack the PI can hand out. Turning a paper into lecture material.
- **Keeping up.** "These 30 new papers in your area this month: the 3 that actually change something, and why."
- **Constraint:** **unpublished manuscripts** under peer review must not go into AI tools (NIH bans it, and many journals restrict it). Any review-assist feature must work on published papers only, or process everything locally. We need to research this properly before building anything here.

### F. Undergraduates reading their first papers
This comes from the founder's own experience. As an undergraduate, professors simply started asking them to read papers, with no guidance, and it was boring and tedious. Students deserve real help getting started.
- **Learning to read a paper:** the first walkthroughs also teach the *skill*. What an abstract is for, why methods come before results, how to read a figure, and what a control is. This gradually fades as the "remembers what you know" profile shows the student has learned it.
- **Finding sources:** "I need 5 good sources on X for my assignment." The tool suggests credible, relevant papers, says why each one is relevant, and explains which ones are reviews and which are primary research.
- **Assignments, the right way:** understanding papers, building a reading list, evidence cards with correct citations, and help structuring their own argument. The tool **helps students learn, it doesn't write the assignment for them**. That keeps it on the right side of academic integrity, and it's how professors and universities can endorse it rather than ban it.
- This links up with **section E**: a professor can share a walkthrough with a class.

## How we build it: step by step, every stage excellent
We build **everything** in the stages below. Each stage is **finished to a high bar before the next one starts**, so nothing ships mediocre. A stage is done only when it passes its **quality gate**: a measurable test on real papers and real users. A stage that doesn't pass gets more work, not a release.

**The quality gates are now finalised in [../research/SYNTHESIS.md](../research/SYNTHESIS.md) §5.** The table below is the original outline.

| Stage | What we build | Quality gate (outline) |
|---|---|---|
| 0. Gold standard | A walkthrough of one real paper made by hand, plus the figure reading guides | Judged complete and correct by an expert |
| 1. Core engine | Ingest, panel-level figure understanding, coverage map, verification, walkthrough | On about 20 test papers: every panel covered, close to zero untraceable claims, and readers can explain the key figures afterwards |
| 2. Reading profile and "I didn't get this" | Including the undergraduate "learning to read papers" layer and expert mode | Re-explanations are rated clearer and no longer than the original |
| 3. Reviewer's eye and post-publication context | Critical appraisal, retractions, PubPeer, later papers that support or contradict it | Catches known problems in a seeded test set |
| 4. Protocol reconstruction and experimental design diagram | Following "as described previously" chains | Rebuilt protocols checked against the originals |
| 5. Reasons to come back | Journal-club mode, remembering what you know, ramping up in a new field, library and revision | Real users come back without being prompted |
| 6. Narration and access | Watch and listen modes, dyslexia support, first language, mobile | Tested with users who need them |
| 7. Expert and lab features | What's new, integrity checks, supervision, keeping up, finding sources | Senior researchers rate it worth their time |
| 8. Writing and comparing | Evidence cards to literature-review paragraphs, comparison matrix, browser extension | Citations checked correct |

The order follows dependencies. Every later feature reuses the core engine's understanding of the paper. That's why stage 1 must be excellent: if it is, every feature built on it is excellent too.

---

## Parked ideas (founder, 2026-12-04)

Recorded so they are not lost. **Not being built now.**

### Video walkthroughs for visual learners
Upload a paper, get the whole thing as a video.

**Why it may be strong.** It extends the committed narration feature rather than replacing it: the walkthrough already has a step order, panel crops, numbered callouts and a narration script. A video is those four things on a timeline. It would be the most *shareable* artefact the product makes — a student sends a link to a labmate, and that is how tools spread in labs.

**Why it is deliberately later.** Video is the hardest format to correct. Our own reviews found three errors in two hand-written walkthroughs; a text page can carry a correction banner the same day, while a rendered video cannot, and a wrong video keeps circulating. Build it only once the walkthrough itself is trustworthy, and render from the *stored analysis* so a corrected analysis re-renders the video.

**If built, the cheap version first:** stills plus synced narration plus highlight animation on the existing panel crops, which is slideshow rendering rather than video generation. No generated imagery: every frame must be the paper's own figure, or we lose the traceability that is the product's main asset.

**Open question for user testing:** do students want to *watch* a paper, or to *work through* it? Watching is passive, and the comprehension testing in [../goldstandard/reviews/](../goldstandard/reviews/) found that readers who felt fine while reading had large gaps they had not noticed. Video may make that worse, not better. Worth asking before building.

### Deployment for minimal cost
See [DEPLOYMENT.md](DEPLOYMENT.md).
