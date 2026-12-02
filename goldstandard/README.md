# Stage 0: the gold standard

Hand-made walkthroughs that fix the format and the quality bar before any pipeline is built. They are the target output, and stage 1's job is to reproduce this quality automatically.

| Paper | Difficulty | What it tests | Files |
|---|---|---|---|
| **PMC10689238** — brainstem circuit for mouse vocalisation (Nat Neurosci 2023) | 3/5 | The standard case: a clean ablate-measure-control argument with one field-specific figure type | [WALKTHROUGH.md](PMC10689238/WALKTHROUGH.md) (step 3 in full), [STEP_MAP.md](PMC10689238/STEP_MAP.md) (all 7 steps) |
| **PMC7754708** — targeted place-cell activation (Cell 2020) | 5/5 | The hard case: exotic methods, 12-panel figures, decisive controls buried in supplements, and a title that overstates the result | [WALKTHROUGH.md](PMC7754708/WALKTHROUGH.md) (step 2 in full) |

Both papers are CC-BY 4.0, so their figures may be shown and annotated.

## The format, as settled by these two

Every step contains, in this order:

1. **A missing-material warning**, when the open version is incomplete. Shown first, never buried.
2. **Where you are in the argument** — a table of all steps with the current one marked.
3. **The question this step answers**, and why it follows from the previous step.
4. **What you need to know first** — only the concepts this step assumes, 4–5 items.
5. **What they did** — the design as a diagram, plus the design choices that matter.
6. **The figure, taught** — the real figure with numbered callouts ①②③ keyed to the prose, panel by panel.
7. **What this step shows, and what it doesn't** — including n, what n counts, and the statistical tests.
8. **Supplementary material this step depends on**, with why each item is needed.
9. **In one sentence**, leading into the next step.
10. **Coverage table**, with ⚠ for everything we could not see or fetch.
11. **A source for every claim**, marked as caption, image, methods, background knowledge, or our own assessment.

## What the stress test proved

The format held at 5/5 difficulty. Four things it got right that a summary could not:

1. **It caught a mismatch between the title and the figure.** The paper is titled "Drives Memory-Guided Spatial Behavior". Panel J of the same figure shows that stimulation *reduces* licking in the real reward zone. The walkthrough shows both and tells the reader the honest version. This is the reviewer's-eye USP working on a real paper.
2. **It caught a circular analysis.** Panel A sorts neurons by their peak and then plots the same data, which produces a convincing diagonal even from noise. The properly cross-validated version is in a supplementary figure, and the main caption never says so.
3. **It pulled in the controls that the paper never cross-references.** The word "targeted" in the title rests entirely on Supplementary Figure S1I–M, which no main panel points to. A main-panels-only walkthrough would teach the result without the evidence that it is specific.
4. **It tracked the n hierarchy.** Panel E compares 7 mice; panels G–I correlate across sessions, where one mouse contributes several. The walkthrough says which is stronger and why.

## What both papers proved about the pipeline

**The "missing narrative" problem is real, but it was overstated here.**

> **Correction, made in stage 1a.** The walkthroughs above say both papers lack Results prose. That was wrong, and it came from a throwaway extract script that lost the text. The real JATS reader finds full Results prose in **both** papers: 11,352 characters in PMC10689238 and 12,988 in PMC7754708, each with only about 28% caption overlap. What *is* genuinely missing is PMC10689238's Introduction. The ⚠ notices in the two walkthroughs overstate the gap and should be narrowed when those files are next revised.
>
> The lesson is the one the product is built on: **measure, don't assume.** A hand-written script that silently drops text produces exactly the kind of confident, wrong claim we are building the tool to avoid.

The problem is still real at scale. Measured across 1,210 papers with the real reader: **19.5% of biotech papers and 33.1% of bioinformatics papers have no Results section at all.** Detecting it is a stage 1a requirement, and the check is now implemented: it compares the text under a Results heading against the figure captions and records a gap when they overlap.

Other confirmed lessons, listed in [PMC10689238/STEP_MAP.md](PMC10689238/STEP_MAP.md):
- Figure elements placed before Figure 1 break any pipeline that numbers by document order. In PMC10689238 the first element is Extended Data Fig. 1, which *does* carry a label; the danger is ordering, not the missing label. (144 papers in the corpora do have unlabelled figures.)
- Facts that exist only inside the image (`Nts^Cre male`) are invisible to a caption-only pipeline, and can be the difference between a general claim and a male-only one.
- Panels that show the same data twice must be flagged, so readers don't double-count the evidence.
- One step naturally covers 8–12 panels. Claims, not figures, are the right unit.

## Open: the founder's sign-off

Judge [PMC10689238/WALKTHROUGH.md](PMC10689238/WALKTHROUGH.md) as a reader who hasn't read the paper:
- Did it teach the experiment, or only describe it?
- Is the length right?
- Do the ⚠ honesty markers build trust or undermine it?
- What should change in the format?

Once signed off, this becomes the specification for stage 1.
