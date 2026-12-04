# ReTeach Paper: project context

Read this first in every session. It is the project's working memory.

## What this is
ReTeach Paper is the founder's personal project. It is separate from Derici & Co work, it does not live on OneDrive, and it pushes to the founder's personal GitHub, **shambhavi-git**. The repo is [shambhavi-git/ReTeach-Paper](https://github.com/shambhavi-git/ReTeach-Paper). Commit as `shambhavi-git <mail.shambhavijha@gmail.com>`, never with a work email or a noreply address.

The tool reads a scientific paper the way a senior researcher with 20+ years of experience would, then **teaches the whole paper** to the user, figures included. The user understands the paper without reading all 40 pages.

- It is **not** a summary tool.
- It is **not** "chat with your PDF". The founder rejected that framing firmly.
- Questions are a fallback, not the main way to use it.

## Current state
**[docs/STATE.md](docs/STATE.md) is the first thing to read after any break.** It holds what is built, what has never been done, the hosting decision, the open name question, and the decisions that must not be re-litigated.

## Where things are
- [docs/PRODUCT.md](docs/PRODUCT.md) is the product concept: principles, user experience, pipeline and build order. Keep it current.
- [docs/conversation-log.md](docs/conversation-log.md) is the founding conversation, word for word. Go back to it for the founder's exact intent.
- [research/](research/) holds the research on real biology papers: corpus data, figure taxonomy, difficulty analysis and tooling. [research/SYNTHESIS.md](research/SYNTHESIS.md) is the combined conclusion once it exists.

## Decisions so far
- **Domain:** biology first, especially neurobiology, biotech (molecular and cell biology, CRISPR, protein engineering, cell therapy) and bioinformatics (genomics, single-cell, computational).
- **Core experience:**
  - Triage: what, why, how, and whether it's relevant to the reader.
  - "What you need to know first."
  - A step-by-step walkthrough, one step per experiment or claim, with each figure panel annotated.
  - A coverage map showing every panel has been explained.
  - An expert assessment.
- **Keep:** evidence cards with ready-to-use citations, comparing papers side by side, following the citations the argument depends on (one level deep), "I didn't get this", reading profiles (dyslexia, plain language, analogies, first language), one-way narration, and a library with revision.
- **Rules:**
  - Simpler, not longer.
  - Full coverage, not compression.
  - Every statement traceable to the paper.
  - Understand once, teach many ways.
  - **Paper first, never assume.** Answers come only from the paper. If it doesn't say something, the tool tells the user so. The tool may offer a web lookup, but only with the user's yes, and the result is always labelled as web-sourced, cites its sources, and is kept separate from the paper's own content. This was a pain point the founder named with ChatGPT and other AIs, which assume things and present them as fact.
- **Committed USPs beyond the core** (see [docs/USP.md](docs/USP.md), section A):
  - Rebuilding the full protocol by following chains of "as described previously".
  - A diagram of the experimental design.
  - What happened after publication: retractions, corrections, PubPeer, and whether later work supported or contradicted it.
  - A reviewer's eye: critical appraisal of the paper.
- **Also committed:** journal-club mode, remembering what the reader already knows, and ramping up in a new field.
- **Audience:** everyone from undergraduates reading their first paper (learning the skill, finding sources, help with assignments without writing them) to PhD students, postdocs, and senior PIs with 15–20+ years of experience (expert mode). Being researched in research/market/.
- **Build philosophy:** build **everything**, step by step. Each stage must pass a quality gate before the next one starts, so nothing is mediocre. See the stage table in [docs/USP.md](docs/USP.md). Don't argue for cutting features. Argue for the sequence and the quality bar.
- **Getting papers:** legal sources only (open-access copies, PubMed Central, preprints, institutional access through a browser extension, emailing the author). We do not build on Sci-Hub.
- **Form factor:** not locked to a web app. Choose what suits the problem; the step-by-step format works on phones.

## How the founder wants to work
- Brainstorm as a real partner. Think like an experienced researcher, don't fall back on generic AI-tool patterns, and don't assume.
- Don't ask the founder for inputs you can get yourself, such as sample papers. Go and do the work.
- Save context into this repo so nothing is lost between sessions.

## Name
The product is **ReTeach Paper**, chosen on 2026-12-01. Its working names were PaperLens and then Research-pal.
- reteachpaper.com, .ai and .app were unregistered when we checked.
- Plain "ReTeach" belongs to other education companies: reteach.com in Berlin, reteach.app (an AI teaching assistant) and reteach.org.uk. Always use the full name "ReTeach Paper", never "ReTeach" alone.
- No formal trademark search has been done yet.

## Stage 0 (built, awaiting sign-off)
[goldstandard/README.md](goldstandard/README.md) holds the walkthrough format and both gold standards:
- **PMC10689238** (difficulty 3/5): step 3 in full, plus the step map for all 7 steps.
- **PMC7754708** (difficulty 5/5): step 2 in full, the stress test.

The 11-part step format is settled there. Both papers turned out to have **no Results prose in their open version**, so detecting that is a stage 1a requirement. Awaiting the founder's sign-off, then stage 1.
