# Gold standard 2 (stress test) — Step 2 of 5

> **Stage 0 stress test.** The first gold standard used a paper rated 3/5 for difficulty. This one is **5/5**: the hardest kind of paper in our corpus. It tests whether the format survives when the methods are exotic, the controls are buried in supplements, and the title claims more than the figure shows.
>
> **Paper:** Robinson et al., *Targeted Activation of Hippocampal Place Cells Drives Memory-Guided Spatial Behavior*, Cell 2020. DOI [10.1016/j.cell.2020.09.061](https://doi.org/10.1016/j.cell.2020.09.061). PMC7754708. **CC-BY 4.0**, so figures may be shown and annotated.
>
> **Reader profile:** a PhD student in biology, not a neuroscientist. Plain language, no assumed neuroscience.

---

## ⚠ What is missing from this paper's open version

**The Introduction and Discussion are empty, and the Results prose is missing.** The section headings are present, but the paragraphs beneath them have been replaced by figure-caption text. The entire open body is 2,600 words of captions and methods.

So everything below is built from the captions, the STAR Methods, the figures themselves and the abstract. **We have no access to the authors' own reasoning or their stated caveats.** That is a real limitation, and it affects the last section of this step especially, where we question the paper's framing. We cannot know whether the authors addressed that point in their Discussion.

---

## Where you are in the argument

| Step | Question | Status |
|---|---|---|
| 1 | Can we watch and control individual neurons in a live, behaving mouse? | done |
| **2** | **If we switch on the neurons for "the reward spot", does the mouse act as if it's there?** | **you are here** |
| 3 | What else changes: running, trial outcomes, drift over time? | next |
| 4 | How does the stimulation interact with the rest of the network? | |
| 5 | Does it leave a lasting mark on the brain's map? | |

**The question this step answers.** The hippocampus contains **place cells**: neurons that fire when the animal is at one particular spot. For 50 years this has been called the brain's map. But a map you can only watch is correlation. **Does the animal actually use it?**

This paper does something that was technically impossible until recently: it switches on *the specific handful of cells* that represent one location, while the animal runs somewhere else, and asks whether the animal behaves as if it were at that location.

---

## What you need to know first

Five things. This paper needs more background than most, and that itself is a fact about the paper.

**1. Place cells and the virtual track.** The mouse is head-fixed, running on a ball, watching a virtual corridor. At one point on the track, a **reward zone**, it gets a drink if it licks. A place cell that fires at the reward zone is called a **Reward-PC**; one that fires at the start of the track is a **Start-PC**.

**2. Calcium imaging, how they watch neurons.** Neurons are made to carry **GCaMP6f**, a protein that glows brighter when the cell is active. A microscope films the glow. The measure is **ΔF/F**: how much brighter than baseline, as a fraction. It is a proxy for activity, not a direct recording of it.

**3. Two-photon optogenetics, how they switch neurons on.** The same neurons carry **C1V1**, a light-sensitive protein that makes a cell fire. C1V1 responds to a different colour from the one that makes GCaMP glow, which is what lets the researchers watch and control at the same time.

**4. The hard part: "targeted" is never perfect.** Light scatters in tissue, so aiming at one cell inevitably excites some neighbours. **How precisely they can aim is the single most important technical question in this paper, and it is not in the main figures.** It is in Supplementary Figure S1, panels I–M.

**5. The n hierarchy, which matters all the way through.** This paper has four nested levels: **mice → sessions → cells → trials**. Different panels use different ones. Statistics computed across sessions are not the same strength as statistics across mice, because one mouse contributes several sessions and they are not independent. We flag the unit on each panel.

---

## What they did

```
Head-fixed mouse runs a virtual corridor
        │
        ├── Identify place cells by watching which fire where
        │
        ├── Pick a group to stimulate:
        │     Reward-PC  → cells that code the reward zone (the test)
        │     Start-PC   → cells that code the start (control: same method, wrong place)
        │     Non-PC     → cells that aren't place cells (control: wrong cells)
        │     No-stim    → nothing (control: baseline drift)
        │
        └── Fire the laser at a FIXED POINT on the track (100 cm),
            well before the reward zone (~165 cm)
                 │
                 └── Does the mouse lick where it shouldn't?
```

The logic: if the mouse *uses* place-cell activity to know where it is, then switching on "reward zone" cells should make it behave as if the reward is near, at the wrong place.

---

## The figure, taught

![Figure 2](gr2.jpg)

*Figure 2 from the paper (CC-BY 4.0). 12 panels, A–L.*

### Panel A: does the stimulation actually work?
Two heatmaps. Each row is one neuron (156 of them), colour is activity, horizontal is position on the track.

- ① **Top (baseline):** a clean diagonal. Neurons are sorted by where they fire, so each fires at a different spot. That is the place-cell map.
- ② **Bottom (during stimulation):** the same neurons, in the same order, with a bright vertical stripe where the laser fires.

> **A trap worth knowing, and it applies to every heatmap like this.** If you sort neurons by their peak *and* plot the same data you sorted on, you get a beautiful diagonal from pure noise. It proves nothing.
>
> Here the bottom panel **reuses the sort order from the top panel**, so it is a fair test. The top panel, read alone, has the circular problem. Supplementary Figure S1G does it properly, sorting on odd-numbered trials and plotting even ones. The main caption does not mention this.

### Panels B–F: the behavioural result and its controls
- ③ **Panel B:** licking on single trials, one row per trial. Red circles mark licks that failed the trial. In the stimulation epoch, licks appear at the stimulation point.
- ④ **Panel C:** average licking across the track. Both curves spike at the reward zone. The orange (stimulation) curve has an **extra bump at the stimulation point**.
- ⑤ **Panel D:** the same, shown as the *change* from baseline, so zero means no change. Orange (Reward-PC) rises after the dashed stimulation line. Blue (Start-PC) does not. **n = 7 mice.**
- ⑥ **Panel E:** one line per mouse, Start-PC versus Reward-PC. **P = 0.016, n = 7 mice.** This is the paper's cleanest comparison: the same animals, both conditions.
- ⑦ **Panel F:** the other two controls, Non-PC and no-stim, both flat and not significant.

**Why panel E carries the most weight:** it compares the same mice under two conditions that differ *only* in which cells were hit. Everything else, the surgery, the laser, the task, is identical.

### Panels G–I: how well does the effect track the stimulation?
Each dot is a **session**, not a mouse.
- ⑧ **Panel G:** more responsive target neurons, bigger lick change, but only for Reward-PC (**R² = 0.34**). Start-PC and Non-PC are flat (R² = 0.07, 0.09).
- ⑨ **Panel H:** the *total* number of stimulated neurons does not predict anything (R² = 0.015). Good: it means the effect depends on hitting the right cells, not on hitting many.
- ⑩ **Panel I:** stimulation efficacy versus lick change, **R² = 0.15**.

> **On the unit of analysis:** these correlations are computed across sessions, and one mouse contributes several sessions. Sessions from the same animal are not independent, so these R² values are weaker evidence than panel E's within-mouse comparison. The paper does not adjust for this.
>
> **On effect size:** R² = 0.34 means about a third of the variation is explained. That is a real relationship, not a tight one.

### Panels J–L: the part that complicates the headline
- ⑪ **Panel J:** change in licking **in the reward zone**. Reward-PC stimulation shows the **largest decrease** of all groups.
- ⑫ **Panel K:** trial outcomes. Reward-PC stimulation causes more "too many licks" failures; Start-PC causes more running overshoots.
- ⑬ **Panel L:** for Start-PC sessions, reward-zone licking drops further on overshoot trials.

---

## What this step shows, and what it doesn't

**Shows:**
- Stimulating reward-zone place cells **adds licking at the stimulation point**, roughly 65 cm before the real reward.
- The effect is specific: it needs **place cells** (not Non-PC), and the **right** place cells (not Start-PC).
- The comparison within the same mice is significant (**P = 0.016, n = 7**).
- It scales with how many target cells actually responded (R² = 0.34, across sessions).

**Numbers:** n = 7 mice for the main comparison, 6 for Non-PC, 9 for no-stim. Error bars are SEM. The caption gives only `*p<0.05, **p<0.01`, with the tests in STAR Methods.

### ⚠ Where the title goes further than the figure

The title says the stimulation **"Drives Memory-Guided Spatial Behavior"**. Read the panels carefully and a more careful statement emerges:

| What the title suggests | What Figure 2 shows |
|---|---|
| The mouse behaves as if it were at the reward zone | The mouse licks more at the **stimulation point**, and **less at the actual reward zone** (panel J) |
| The place-cell map is read out for navigation | Licking is **biased** toward where the laser fired |
| A memory is recalled | Trials fail more often (panel K) |

A sceptical reader would put it this way: **stimulation adds licking where the laser fires and takes it away from where the reward is.** Whether that is "recalling a place" or "injecting a signal that disrupts the normal read-out" is not settled by this figure. Panel J, which shows the decrease, is in the same figure as the increase, so the authors are not hiding it.

Step 5 of the paper is relevant here: after stimulation, the map itself shifts, so part of what we see may be the network being perturbed rather than a memory being used.

**We cannot tell you how the authors addressed this**, because the Discussion is not in the open version.

**Other limits:**
1. **The effect is small.** Under about 1 lick per second of change.
2. **Correlations are across sessions**, not independent mice.
3. **How precisely they can aim is not in this figure.** It is in Supplementary Figure S1I–M, and the claim "targeted" rests on it entirely.
4. **Whether only the intended cell type carries the light-sensitive protein** is in Supplementary Figure S4A–B.

---

## Supplementary material this step depends on

| Figure | Why it is needed |
|---|---|
| **S1I–M** | The physical and physiological precision of the aiming, and how many non-target neurons get hit. **The word "targeted" in the title depends on this.** Neither panel in Figure 2 references it. |
| **S1C** | The stimulation laser creates an artefact in the images, which had to be subtracted. The main caption does not mention it. |
| **S1D–F** | How many targeted cells actually responded, which is the x-axis of panel G. |
| **S1G** | The properly cross-validated version of panel A's heatmap. |
| **S4A–B** | That the light-sensitive protein sits only in excitatory neurons. |

> **Note on coverage:** none of these is cited from the Figure 2 panels they validate. A walkthrough that covered only the 12 main panels would teach the result without the evidence that it is specific at all. We pulled them in because the claim logically requires them.

---

## In one sentence

Switching on the few neurons that represent the reward zone makes a mouse lick in the wrong place, which is causal evidence that place-cell activity is read out for behaviour, though the same stimulation also *reduces* licking where the reward really is.

**→ Next step:** step 3 asks what else changed, including running behaviour and how the effect drifts over a session.

---

## Coverage for this step

| Item | Status |
|---|---|
| Fig. 2 panels A–L | ✅ 12 of 12 explained |
| Supp. Fig. S1C, D–F, G, I–M | ✅ included, because Fig. 2's claims depend on them |
| Supp. Fig. S4A–B | ✅ included |
| Statistical tests per panel | ⚠ caption gives only `*`/`**`; tests are in STAR Methods |
| Intro, Results prose, Discussion | ⚠ **not in the open version of the paper** |
| Authors' own caveats | ⚠ not available, see above |

---

## Sources for every claim above

| Claim | Source |
|---|---|
| Panel descriptions A–L; n = 7, 6, 9 mice; P = 0.016 | Fig. 2 caption |
| R² = 0.34, 0.07, 0.09, 0.015, 0.15 | **Read from the figure image**, panels G–I |
| Neurons ordered and normalised by baseline peak | Fig. 2 caption, panel A |
| Panel A bottom reuses the baseline sort order | Fig. 2 caption, panel A |
| S1G sorts on odd trials | Supp. Fig. S1 caption |
| Artefact subtraction | Supp. Fig. S1 caption, panel C |
| Reward-PC shows the largest reward-zone decrease | **Read from the figure image**, panel J |
| Stimulation at 100 cm, reward zone at about 165 cm | **Read from the figure image**, panels C–D axes |
| Effect under about 1 lick/s | **Read from the figure image**, panel D y-axis (approximate) |
| Place cells, GCaMP6f, C1V1, ΔF/F | Background knowledge, flagged in "What you need to know first" |
| The title overstates what Fig. 2 shows | **Our assessment**, from comparing the title with panel J |

Values read from plots are marked approximate. The paper does not publish per-figure source data.
